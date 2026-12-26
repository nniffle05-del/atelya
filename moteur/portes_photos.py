r"""LE DESSIN DE CHAQUE PORTE LU SUR LES PHOTOS : ce qu'on demande à la lecture, et son contrôle (26/12/2026).

Pourquoi. Décision de NT, 26/12/2026 : Atelya dessine chaque porte d'après la photo du client (panneaux, vitre, couleur, poignée,
encadrement) ; elle garde la place et la taille du plan. Comme pour les fenêtres (moteur/vitrages.py) : la LECTURE dit ce que
c'est, Atelya garde la géométrie. Elle se fait en deux fois, sur des images préparées par outils/lecture_photos/preparer_portes.py :
  1. LE TOUR, sur la photo agrandie (règle en pixels de la photo) : quelle porte du plan c'est, les quatre coins de son battant,
     de quel côté sont ses gonds, comment elle s'ouvre, sa couleur (un point du battant, un point de mur blanc tout près) ;
  2. LE DESSIN, sur le battant REDRESSÉ, vu de face (règle de 0 à 100 en largeur et en hauteur) : panneaux, vitres, rainures,
     poignée, serrures, judas, encadrement. Une porte est presque toujours vue de biais : sur la photo même, ses moulures
     seraient lues de travers.
Un champ absent veut dire « pas vu » (Atelya prend alors ce que montrent les autres photos, puis les autres portes du logement :
moteur/dessin_portes.py) ; une liste vide veut dire « vu : il n'y en a pas » (« panneaux » : [] = une porte plate) ; « panneaux » : null,
« regardé, et illisible même redressé » (sinon la seconde lecture de cette porte serait redemandée : `a_redresser`).

Format « portes-photos/0.1 » : {"format": …, "photos": {"photo-03": [une fiche par porte vue], "photo-04": []}} (une photo lue où
aucune porte ne se voit : une liste vide). Une fiche :
    porte       l'identifiant de la porte sur le plan ; vue : « non » si la photo ne la montre pas (rien d'autre à dire)
    battants    1, 2, ou 0 : un passage où l'on ne voit NI battant NI charnière
    coins       haut-gauche, haut-droit, bas-droit, bas-gauche du battant (d'UN battant s'il y en a deux : celui de la poignée), pixels
    coupee      [« droite »] … : le côté où le battant n'est pas vu en entier (completer_les_coins calcule alors ses vrais coins)
    gonds       « gauche » ou « droite » : le bord du battant qui porte les gonds, tel qu'on le voit (à l'opposé de la poignée)
    ouverte     vrai si le battant est ouvert ; accrochee : alors, le côté du PASSAGE où il est accroché
    s_ouvre     « vers_nous » ou « de_l_autre_cote » : le côté du mur où va le battant
    couleur     un mot de COULEURS ; couleur_ici, blanc_ici : [x, y] sur le battant, et sur un mur blanc voisin ; matiere ; finition
    panneaux    [{"boite": [x0, y0, x1, y1], "genre": …, "moulure": …, "carreaux": [colonnes, rangs], "cintre": …}], en centièmes, y vers le BAS
    rainures    {"sens": « debout » ou « couchees », "nombre": n} ou {…, "places": […]}
    poignee     {"genre", "couleur", "y"} ; serrures : [y, …] ; judas : y
    encadrement {"genre", "largeur", "couleur"} ; imposte : {"haut", "carreaux"} (la partie vitrée au-dessus de la porte)
    comme       l'identifiant d'une autre porte, visiblement du même modèle ; confiance (0 à 1) ; note (texte libre)
"""
from __future__ import annotations

import math
from typing import get_args

import numpy as np

from moteur.logement import DessinPorte, EncadrementPorte, PanneauPorte, PoigneePorte

VERSION = "0.1.0"
FORMAT = "portes-photos/0.1"


def _choix(modele, champ: str) -> tuple:
    return get_args(modele.model_fields[champ].annotation)


GENRES_DE_PANNEAU, POIGNEES, METAUX = _choix(PanneauPorte, "genre"), _choix(PoigneePorte, "genre"), _choix(PoigneePorte, "couleur")
ENCADREMENTS, MATIERES, FINITIONS = _choix(EncadrementPorte, "genre"), _choix(DessinPorte, "matiere"), _choix(DessinPorte, "finition")
VITREES = ("vitre", "vitre_depolie")
COTES = ("gauche", "droite")
BORDS = (*COTES, "haut", "bas")
OUVERTURES = ("vers_nous", "de_l_autre_cote")
COMME_LA_PORTE = "comme_la_porte"  # la couleur d'un encadrement peint comme sa porte

# Le mot de la lecture → la couleur d'écran posée quand la photo ne permet pas de la mesurer (None : le blanc cassé des portes
# d'Atelya : un blanc se dit, il ne se mesure pas, un battant ouvert est toujours plus sombre ou plus clair que le mur d'à côté).
COULEURS: dict[str, tuple[int, int, int] | None] = {
    "blanc": None, "blanc_casse": None, "creme": (236, 226, 203), "beige": (212, 196, 170), "gris_tres_clair": (222, 222, 220),
    "gris_clair": (196, 197, 196), "gris_moyen": (146, 148, 149), "gris_fonce": (88, 91, 94), "anthracite": (56, 60, 65),
    "noir": (30, 30, 31), "taupe": (150, 137, 124), "brun": (98, 70, 52), "bleu_clair": (168, 190, 205), "bleu_fonce": (44, 66, 92),
    "vert_clair": (176, 193, 172), "vert_fonce": (52, 77, 62), "jaune": (226, 190, 90), "rouge": (146, 44, 38), "rose": (222, 184, 178),
    "bois_clair": (201, 168, 126), "bois_moyen": (157, 112, 72), "bois_rouge": (124, 66, 43), "bois_fonce": (88, 58, 40),
}
CHAMPS = {"porte", "vue", "battants", "coins", "coupee", "gonds", "ouverte", "accrochee", "s_ouvre", "couleur", "couleur_ici", "blanc_ici",
          "matiere", "finition", "panneaux", "rainures", "poignee", "serrures", "judas", "encadrement", "imposte", "comme", "confiance", "note"}


# -------------------------------------------------------------------------------------------- ce qu'on demande à la lecture


def consigne_du_tour() -> str:
    """La première lecture, sur la photo : quelle porte, où est son battant, de quelle couleur."""
    return (
        "Les images d'une photo : la photo entière, avec un petit plan qui dit d'où elle est prise et le nom de chaque porte, puis "
        "une image agrandie autour de chaque porte que la photo peut montrer, avec une règle graduée (les nombres sont des pixels de la "
        "photo entière). La place de l'appareil est approchée : le trait d'une porte peut tomber à côté d'elle, ou sur une autre ; se "
        "fier à ce que l'on voit et au plan. Pour chaque porte du plan que la photo montre, même au fond d'un couloir, rendre une fiche "
        "(fermée et de face, une porte se lit bien mieux qu'ouverte : ne pas en oublier) :\n"
        "- porte : son identifiant sur le plan. Une porte que l'on ne voit pas n'est pas dite (ou « vue » : « non »).\n"
        "- battants : 1 ; 2 pour une porte à deux battants ; 0 seulement pour un passage où l'on voit bien les deux bords de "
        "l'ouverture sans battant ni charnière (un battant ouvert, rabattu derrière un mur, laisse voir ses charnières).\n"
        "- coins : les quatre coins du BATTANT (la planche qui tourne, sans son encadrement), ouvert ou fermé, dans l'ordre "
        "haut-gauche, haut-droit, bas-droit, bas-gauche. À deux battants : un seul, celui de la poignée. Si l'on ne voit que "
        "l'encadrement, ne pas dire de coins.\n"
        "- coupee : si le battant n'est pas vu en entier d'UN côté (il sort de la photo, ou passe derrière quelque chose) : [ce "
        "côté] (« gauche », « droite », « haut » ou « bas »), et mettre les deux coins de ce côté au dernier endroit où l'on voit ses "
        "bords. S'il est caché de plusieurs côtés : estimer ces coins en prolongeant ses bords, sans dire « coupee ».\n"
        "- gonds : « gauche » ou « droite » : le bord du battant qui porte les gonds, tel qu'on le voit sur l'image (la poignée est à "
        "l'opposé). Chercher les charnières sur ses deux bords : deux ou trois petits cylindres ou plaquettes, l'un au-dessus de l'autre. Ne "
        "rien dire si l'on ne voit ni poignée ni charnière.\n"
        "- ouverte : true si le battant est ouvert ou entrouvert. Grande ouverte dans L'AUTRE pièce, une porte ressemble à une porte "
        "fermée ; ce qui la trahit : ses lignes couchées (son haut, ses panneaux) ne filent pas comme celles de son mur (la plinthe, le haut "
        "de l'encadrement), un de ses montants passe derrière l'encadrement, on voit l'épaisseur du mur à côté d'elle, des charnières dans "
        "le jour, ou sur elle la lumière de l'autre pièce. Alors, accrochee : le côté du PASSAGE (« gauche » ou « droite », vu de la photo) "
        "où il est accroché.\n"
        "- s_ouvre : « vers_nous » si la porte s'ouvre du côté de l'appareil, sinon « de_l_autre_cote ». Ouverte : le côté du mur où est son "
        "battant. Fermée : ses charnières ne se voient que du côté où elle s'ouvre.\n"
        f"- couleur : un de ces mots : {', '.join(COULEURS)}. Une porte blanche à l'ombre, ou sous une lampe, est beige ou grise sur la "
        "photo : la comparer au mur qui la TOUCHE, dans la même ombre ; aussi claire et de la même teinte qu'un mur blanc, elle est « blanc » "
        "ou « blanc_casse ». couleur_ici : un point [x, y] du battant, sur une partie plate, sans reflet ni ombre portée. blanc_ici : un point "
        "[x, y] du blanc LE PLUS PROCHE du battant et éclairé COMME LUI, dans la même pièce (mur, encadrement, autre porte blanche du même "
        "couloir) : à l'ombre si le battant est à l'ombre ; jamais brûlé, ni vu à travers une porte ouverte ; rien s'il n'y en a pas.\n"
        f"- matiere : {' ou '.join(MATIERES)} (bois : on voit ses veines). finition : {', '.join(FINITIONS)}.\n"
        "- encadrement : {\"genre\"} : « aucun », « plat » ou « moulure » (des creux et des bosses sur sa largeur), et « couleur » s'il n'est "
        f"pas blanc (un des mots ci-dessus, ou « {COMME_LA_PORTE} »).\n"
        "- comme : si la porte est trop mal vue (loin, de biais, cachée) mais visiblement du même modèle qu'une autre : l'identifiant de "
        "cette autre porte.\n"
        "- confiance : de 0 à 1. Ne rien inventer : ce qui ne se voit pas ne se dit pas. Une porte de PLACARD n'est pas lue ici."
    )


def consigne_du_dessin() -> str:
    """La seconde lecture, sur le battant redressé : son dessin."""
    return (
        "Chaque image montre le battant d'UNE porte redressé, comme vu de face, deux fois : tel quel, et au contraste renforcé (une "
        "moulure blanche sur une porte blanche ne se voit que là). La règle va de 0 à 100 en largeur (0 = le bord gauche du battant sur "
        "l'image) et de 0 à 100 en hauteur (0 = le HAUT du battant, 100 = le bas). Compléter la fiche de cette porte :\n"
        "- panneaux : un par panneau : « boite » [x0, y0, x1, y1], le tour EXTÉRIEUR de sa moulure ; [] pour une porte plate. « genre » : "
        "« creux » (panneau plat en retrait, une marche nette : UNE seule ligne d'ombre autour), « plate_bande » (en retrait, le centre "
        "remonte en pente), « grand_cadre » (grosse moulure ancienne qui dépasse du battant : PLUSIEURS lignes claires et sombres côte à côte "
        "autour du panneau, qui se voient même de loin ; dans le doute, sur une porte ancienne à grands panneaux, c'est elle), « baguette » "
        "(fine moulure rapportée sur une porte plate), « vitre » ou « vitre_depolie ». Une vitre à petits bois : UNE boîte pour toute la "
        "vitre, et « carreaux » [colonnes, rangs]. Un haut arrondi : « cintre », la montée de l'arc. « moulure » : la largeur de sa moulure "
        "(tout ce qui monte et descend entre le plat du battant et le plat du panneau), lue sur un de ses côtés DEBOUT dans la règle des "
        "largeurs (6 si elle va de 14 à 20) ; rien si elle ne se voit pas nettement. "
        "Un panneau coupé par le bord de la photo, ou caché, se dit entier : les portes sont presque toujours symétriques. Un logo, un texte "
        "ou un reflet qui traverse la photo ne sépare pas deux panneaux. null si le dessin ne se lit pas, même ainsi.\n"
        "- rainures : une porte plate à fines rainures, ou faite de lames (souvent celle de l'entrée) : des lignes fines d'un bout à "
        "l'autre du battant, même pâles, à chercher au contraste renforcé : {\"sens\" : « debout » ou « couchees », \"nombre\"} ; « places » si "
        "elles ne sont pas régulières. Pas de panneaux en même temps.\n"
        f"- poignee : « genre » : {', '.join(POIGNEES)} (bequille : une rosace ronde ou carrée ; bequille_plaque : une longue plaque) ; "
        f"« couleur » : {', '.join(METAUX)} (metal : chrome, inox, aluminium) ; « y » : la hauteur de son axe.\n"
        "- serrures : la hauteur y de chaque rosette de clé, de verrou ou de condamnation séparée de la poignée ([] : aucune). judas : la "
        "hauteur y de l'œil d'une porte d'entrée.\n"
        "- encadrement : « largeur » : ce que l'on voit de l'encadrement à côté du battant, dans la même règle (12 s'il va de 100 à 112) ; "
        "seulement sur une porte FERMÉE.\n"
        "- imposte : une partie vitrée au-dessus de la porte, dans le même encadrement : « haut » : de combien elle monte au-dessus du "
        "battant, dans la règle des hauteurs (25 si elle va de 0 à −25), « carreaux » : combien côte à côte.\n"
        "Ne rien inventer : une poignée que l'on ne voit pas n'est pas dite. Un reflet, une ombre, un vêtement accroché ne sont pas "
        "des panneaux."
    )


# --------------------------------------------------------------------------------------------------------- le contrôle


def _nombre(v, bas: float, haut: float) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and bas <= v <= haut


def _point(v) -> bool:
    return isinstance(v, (list, tuple)) and len(v) == 2 and all(_nombre(c, -1e5, 1e5) for c in v)


def controler(lecture: dict, tailles: dict[str, tuple[int, int]] | None = None, portes: set[str] | None = None) -> list[str]:
    """Les défauts d'une lecture des portes (liste vide = bonne). `tailles` : {photo: (largeur, hauteur)} ; `portes` : celles du plan."""
    defauts = []
    if lecture.get("format") != FORMAT:
        defauts.append(f"format {lecture.get('format')!r} au lieu de {FORMAT!r}")
    for photo, fiches in (lecture.get("photos") or {}).items():
        dites = [f.get("porte") for f in fiches]
        for porte in {p for p in dites if dites.count(p) > 1}:
            defauts.append(f"{photo} {porte} : dite {dites.count(porte)} fois sur la même photo")
        for f in fiches:
            defauts += [f"{photo} {f.get('porte')} : {d}" for d in _defauts(f, (tailles or {}).get(photo), portes)]
    return defauts


def a_redresser(f: dict) -> bool:
    """La seconde lecture de cette fiche reste-t-elle à faire ? Son battant a ses coins, son dessin n'a pas été regardé."""
    return bool(f.get("coins")) and f.get("vue") != "non" and "panneaux" not in f and not f.get("rainures")


def _defauts(f: dict, taille: tuple[int, int] | None, portes: set[str] | None) -> list[str]:
    d = []

    def parmi(valeur, permis, nom: str) -> None:
        if valeur is not None and valeur not in permis:
            d.append(f"« {nom} » {valeur!r} (attendu : {', '.join(str(p) for p in permis)})")

    if not f.get("porte"):
        d.append("fiche sans « porte »")
    elif portes is not None and f["porte"] not in portes:
        d.append("porte inconnue du plan")
    if inconnus := sorted(set(f) - CHAMPS):
        d.append(f"champ(s) inconnu(s) : {', '.join(inconnus)}")
    parmi(f.get("vue"), ("oui", "non"), "vue")
    for nom, permis in (("battants", (0, 1, 2)), ("gonds", COTES), ("accrochee", COTES), ("s_ouvre", OUVERTURES), ("couleur", COULEURS),
                        ("matiere", MATIERES), ("finition", FINITIONS)):
        parmi(f.get(nom), permis, nom)
    if "ouverte" in f and not isinstance(f["ouverte"], bool):
        d.append(f"« ouverte » {f['ouverte']!r} (attendu : true ou false)")
    if f.get("ouverte") is True and f.get("s_ouvre") and not f.get("accrochee"):
        d.append("porte ouverte sans « accrochee » : on ne sait pas de quel côté du passage sont ses gonds")
    if "comme" in f and (not isinstance(f["comme"], str) or f["comme"] == f.get("porte") or portes is not None and f["comme"] not in portes):
        d.append(f"« comme » {f['comme']!r} (attendu : une autre porte du plan)")
    if "confiance" in f and not _nombre(f["confiance"], 0, 1):
        d.append(f"« confiance » {f['confiance']!r} (attendu : 0 à 1)")
    for nom in ("couleur_ici", "blanc_ici"):
        if f.get(nom) is not None and not (_point(f[nom]) and (taille is None or 0 <= f[nom][0] < taille[0] and 0 <= f[nom][1] < taille[1])):
            d.append(f"« {nom} » {f[nom]} : attendu un point [x, y] de la photo")
    d += _defauts_des_coins(f, taille)
    d += _defauts_du_dessin(f, parmi)
    return d


def _defauts_des_coins(f: dict, taille: tuple[int, int] | None) -> list[str]:
    coins, coupee = f.get("coins"), f.get("coupee")
    d = []
    if coupee is not None and not (isinstance(coupee, list) and len(coupee) == 1 and coupee[0] in BORDS):
        d.append(f"« coupee » {coupee!r} : attendu un seul côté ([{', '.join(BORDS)}]) ; de plusieurs côtés : estimer les coins")
    if coins is None:
        return [*d, *(["dessin du battant sans ses « coins »"] if (f.get("panneaux") or f.get("rainures")) and f.get("vue") != "non" else [])]
    if not (isinstance(coins, list) and len(coins) == 4 and all(_point(c) for c in coins)):
        return [*d, "« coins » : il faut 4 points [x, y]"]
    hg, hd, bd, bg = coins
    if not (hg[0] < hd[0] and bg[0] < bd[0] and hg[1] < bg[1] and hd[1] < bd[1]):
        d.append("« coins » dans le désordre (haut-gauche, haut-droit, bas-droit, bas-gauche)")
    elif max(hd[0] - hg[0], bd[0] - bg[0]) < 8 or max(bg[1] - hg[1], bd[1] - hd[1]) < 40:
        d.append("« coins » : battant minuscule sur la photo, rien ne s'y lit (dire « comme », ou seulement son encadrement)")
    if taille and any(not (-taille[0] <= x <= 2 * taille[0] and -taille[1] <= y <= 2 * taille[1]) for x, y in coins):
        d.append("« coins » : un coin est très loin hors de la photo")
    if f.get("battants") == 0:
        d.append("un passage sans porte (battants : 0) n'a pas de « coins »")
    return d


def _defauts_du_dessin(f: dict, parmi) -> list[str]:
    d = []
    panneaux = f.get("panneaux")
    if panneaux is not None and not isinstance(panneaux, list):
        d.append("« panneaux » : attendu une liste")
        panneaux = None
    boites = []
    for i, p in enumerate(panneaux or [], start=1):
        b = p.get("boite")
        if not (isinstance(b, (list, tuple)) and len(b) == 4 and all(_nombre(v, 0, 100) for v in b) and b[0] < b[2] and b[1] < b[3]):
            d.append(f"panneau {i} : « boite » {b} : attendu [x0, y0, x1, y1], de 0 à 100, y vers le bas")
        else:
            if any(min(b[2], c[2]) - max(b[0], c[0]) > 1.5 and min(b[3], c[3]) - max(b[1], c[1]) > 1.5 for c in boites):
                d.append(f"panneau {i} : il en recouvre un autre")
            boites.append(b)
        parmi(p.get("genre", ""), GENRES_DE_PANNEAU, f"genre du panneau {i}")
        c = p.get("carreaux")
        if c is not None and not (isinstance(c, (list, tuple)) and len(c) == 2 and all(isinstance(n, int) and 1 <= n <= 8 for n in c)):
            d.append(f"panneau {i} : « carreaux » {c} : attendu [colonnes, rangs]")
        elif c is not None and p.get("genre") not in VITREES:
            d.append(f"panneau {i} : des « carreaux » sur un panneau qui n'est pas une vitre")
        if p.get("cintre") is not None and not _nombre(p["cintre"], 0, 50):
            d.append(f"panneau {i} : « cintre » {p['cintre']!r}")
        if p.get("moulure") is not None and not _nombre(p["moulure"], 0.5, 15):
            d.append(f"panneau {i} : « moulure » {p['moulure']!r} (attendu : 0,5 à 15, en largeur)")
    r = f.get("rainures")
    if r:
        parmi(r.get("sens", ""), ("debout", "couchees"), "sens des rainures")
        places = r.get("places")
        if not (isinstance(r.get("nombre"), int) and 1 <= r["nombre"] <= 30 or isinstance(places, list) and 1 <= len(places) <= 30
                and all(_nombre(v, 0, 100) for v in places)):
            d.append("« rainures » : attendu « nombre » (1 à 30) ou « places » (0 à 100)")
        if panneaux:
            d.append("des « rainures » et des « panneaux » sur la même porte")
    poignee = f.get("poignee")
    if poignee is not None:
        parmi(poignee.get("genre", ""), POIGNEES, "genre de poignée")
        parmi(poignee.get("couleur"), METAUX, "couleur de la poignée")
        if poignee.get("y") is not None and not _nombre(poignee["y"], 0, 100):
            d.append(f"« poignee » : hauteur {poignee['y']!r}")
    if f.get("serrures") is not None and not (isinstance(f["serrures"], list) and len(f["serrures"]) <= 4 and all(_nombre(v, 0, 100) for v in f["serrures"])):
        d.append("« serrures » : attendu une liste de hauteurs (0 à 100)")
    if f.get("judas") is not None and not _nombre(f["judas"], 0, 100):
        d.append(f"« judas » {f['judas']!r} : attendu une hauteur (0 à 100)")
    e = f.get("encadrement")
    if e is not None:
        parmi(e.get("genre"), ENCADREMENTS, "genre d'encadrement")
        parmi(e.get("couleur"), (*COULEURS, COMME_LA_PORTE), "couleur de l'encadrement")
        if e.get("largeur") is not None and not _nombre(e["largeur"], 1, 45):
            d.append(f"« encadrement » : largeur {e['largeur']!r} (attendu : 1 à 45)")
    i = f.get("imposte")
    if i is not None and not (_nombre(i.get("haut"), 5, 80) and (i.get("carreaux") is None or isinstance(i["carreaux"], int) and 1 <= i["carreaux"] <= 8)):
        d.append("« imposte » : attendu « haut » (5 à 80) et « carreaux » (1 à 8)")
    return d


# ------------------------------------------------------------------------------------- les vrais coins d'un battant coupé


def rayon(p, cam) -> tuple[np.ndarray, float]:
    """(la direction à plat, la montée) du regard qui passe par ce pixel, dans le repère de l'appareil : à droite, devant (celui de
    camera_photo.projeter)."""
    tangage, f, u0, v0 = (float(c) for c in cam[4:])
    ct, st = math.cos(math.radians(tangage)), math.sin(math.radians(tangage))
    a, b = (p[0] - u0) / f, (v0 - p[1]) / f
    return np.array([a, ct - b * st]), b * ct + st


def completer_les_coins(coins, coupee, proportion: float, cam) -> list[list[float]]:
    """Les quatre coins du battant ENTIER, en pixels (hors de la photo s'il le faut). Un battant est souvent coupé par le bord de la
    photo ; son panneau du milieu, redressé sur les coins vus, serait étiré. Sa forme est connue (`proportion` = largeur /
    hauteur, d'après le plan), et l'appareil aussi (`cam`, moteur/camera_photo.py : focale, tangage, centre) : de deux coins vus et de
    la direction de ses bords, la perspective donne les deux autres. Les coins tels quels quand rien n'est coupé."""
    if not coupee or cam is None:
        return [[float(x), float(y)] for x, y in coins]
    tangage, f, u0, v0 = (float(c) for c in cam[4:])
    ct, st = math.cos(math.radians(tangage)), math.sin(math.radians(tangage))

    def pixel(xy: np.ndarray, h: float) -> list[float]:
        devant, haut = xy[1] * ct + h * st, h * ct - xy[1] * st
        return [u0 + f * float(xy[0]) / devant, v0 - f * haut / devant]

    hg, hd, bd, bg = coins
    cote = coupee[0]
    if cote in COTES:
        (haut_vu, bas_vu), (haut_coupe, bas_coupe) = ((hg, bg), (hd, bd)) if cote == "droite" else ((hd, bd), (hg, bg))
        (d1, h1), (d2, h2) = rayon(haut_vu, cam), rayon(bas_vu, cam)
        pied = d1 / np.linalg.norm(d1)  # le bord vu, posé à une distance de 1 : le reste s'en déduit à la même échelle
        z_haut, z_bas = h1 / np.linalg.norm(d1), h2 / np.linalg.norm(d2)
        direction = np.zeros(2)
        for p, z in ((haut_coupe, z_haut), (bas_coupe, z_bas)):  # le bord du haut et celui du bas, chacun pesé par sa hauteur
            d, h = rayon(p, cam)
            if abs(z) > 0.02 and h * z > 0:
                direction += abs(z) * (d * (z / h) - pied)
        if z_haut - z_bas < 1e-3 or np.linalg.norm(direction) < 1e-6:
            return [[float(x), float(y)] for x, y in coins]
        bout = pied + direction / np.linalg.norm(direction) * proportion * (z_haut - z_bas)
        if bout[1] * ct + min(z_haut * st, z_bas * st) < 0.05:
            return [[float(x), float(y)] for x, y in coins]  # (le bord manquant serait derrière l'appareil)
        haut_calcule, bas_calcule = pixel(bout, z_haut), pixel(bout, z_bas)
        sortie = [hg, haut_calcule, bas_calcule, bg] if cote == "droite" else [haut_calcule, hd, bd, bas_calcule]
    else:
        (g, d) = (hg, hd) if cote == "bas" else (bg, bd)
        (d1, h1), (d2, h2) = rayon(g, cam), rayon(d, cam)
        pg, z = d1 / np.linalg.norm(d1), h1 / np.linalg.norm(d1)
        if abs(z) < 0.02 or h2 * z <= 0:
            return [[float(x), float(y)] for x, y in coins]  # (un bord à la hauteur de l'œil ne dit pas sa distance)
        pd = d2 * (z / h2)
        autre = z + (-1 if cote == "bas" else 1) * float(np.linalg.norm(pd - pg)) / proportion
        a, b = pixel(pg, autre), pixel(pd, autre)
        sortie = [hg, hd, b, a] if cote == "bas" else [a, b, bd, bg]
    return [[round(float(x), 1), round(float(y), 1)] for x, y in sortie]
