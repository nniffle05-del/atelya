r"""LE DESSIN DE CHAQUE PORTE DANS LA MAQUETTE, d'après les photos (26/12/2026).

Pourquoi. Décision de NT, 26/12/2026 (« Oui » à la façon 1) : Atelya dessine chaque porte d'après la photo du client, comme il le fait
pour les fenêtres (moteur/dessin_fenetres.py) ; la porte garde sa place, sa taille et son sens ; une porte qu'aucune photo ne
montre prend le style des autres portes du logement, et c'est dit (« supposé »). Avant, toutes les portes de tous les logements
étaient la même planche plate, et la porte d'entrée était gris foncé partout, alors que les trois que l'on voit sont claires.

Moyen. La lecture des photos (moteur/portes_photos.py) donne une fiche par porte et par photo. Ici :
  - chaque fiche est comptée des GONDS vers la poignée et du bas vers le haut, en parts du battant (`d_une_photo`) ;
  - le dessin est rangé : une vraie porte est régulière (bords alignés, marges égales, panneaux de même hauteur), la lecture se fait à
    un ou deux centièmes près, et des panneaux de travers d'un centimètre se verraient (`ranger`) ;
  - la couleur est MESURÉE à côté d'un mur blanc de la même photo (moteur/murs_photos.albedo), et tenue près du mot de la lecture : un
    battant ouvert ne reçoit pas la même lumière que le mur, sa clarté seule ne dit rien ; un blanc reste le blanc des portes ;
  - plusieurs photos de la même porte sont accordées : chaque chose vient de la photo qui la montre le mieux (`accorder`) ;
  - ce qu'aucune photo ne dit d'une porte vient d'abord de celle dite « comme » elle, puis du STYLE du logement (ce que montrent le
    plus de ses portes intérieures : `style`), puis d'une porte courante. La vitre d'une porte n'est pas prêtée aux autres.
Le résultat est le champ `dessin_porte` de l'ouverture (moteur/logement.DessinPorte), que moteur/habillage.portes_du_plan construit :
statut « estime » (battant vu), « ajoute » (supposé). Un dessin choisi par une personne (« mesure ») n'est jamais touché. Les portes
de PLACARD restent comme avant (chantier 84).
La lecture dit aussi, souvent, de quel côté sont les gonds et vers où la porte s'ouvre : le champ `sens` est rempli s'il ne l'était
pas, sauf si le battant ainsi ouvert barrait un passage (même règle que moteur/sens_des_portes.py), ou si la perspective de ses quatre
coins dément la lecture (`sens_retenu`) : c'est alors un doute, à relire.

    appliquer(logement, lecture, fiche des photos placées, image) → (logement, ce qui a été posé)
Dans la chaîne : étape « baies » (outils/atelya/de_l_ecran_au_film.py) ; à la main : outils/lecture_photos/poser_portes_lues.py.
"""
from __future__ import annotations

import copy
import math
import statistics

import numpy as np

from moteur import habillage, murs_photos
from moteur.camera_photo import camera_depuis_dict
from moteur.logement import DessinPorte, Logement
from moteur.portes_photos import COMME_LA_PORTE, COULEURS, VITREES, completer_les_coins, rayon

VERSION = "0.1.0"
PRES_EN_LARGEUR = 0.035  # parts : deux bords de panneaux plus proches que cela sont le même alignement
PRES_EN_HAUTEUR = 0.02
MARGES_EGALES = 0.06  # parts : deux montants dont la largeur diffère de moins ont la même (un bord du battant est souvent caché)
MEME_HAUTEUR = 0.03  # parts : des panneaux dont les hauteurs diffèrent de moins sont tous de la même
MONTANT_MIN_M = 0.085  # m : ce qu'il reste au moins entre un panneau et le bord du battant (la rosace de la poignée y tient)
PETIT_BOIS_M = 0.022  # m : largeur d'un petit bois
COUPE = 0.6  # ce que vaut la vue d'un battant coupé par le bord de la photo, à côté d'une vue entière de la même taille
POIGNEE_ENTRE = (0.36, 0.64)  # parts : la hauteur d'une poignée lue hors de là est une erreur de lecture (1 m du sol à la place)
DEUX_BATTANTS_DES = 1.20  # m : une porte jamais vue plus large que cela a deux battants
CLARTE_TENUE = 1.3  # la clarté mesurée d'une porte ne s'écarte pas plus que cela de celle du mot de la lecture
TEINTE_TENUE = 1.5  # … et sa teinte (rapport d'une couleur à l'autre) non plus, sinon c'est un reflet : la couleur du mot
AU_PIED_DU_MUR_M = 0.40  # m : un appareil plus près du plan du mur ne dit pas de quel côté il est (photo prise sur le seuil)
# La perspective d'un battant (`sens_retenu`) : ce que valent ses quatre coins, et ce qu'il faut pour la croire
COIN_RAD = 0.006  # radians : un coin est lu à 4 ou 5 pixels près sur une photo de 1206 pixels de large
APPAREIL_M = 0.25  # m : l'appareil d'une photo est placé à cela près (les deux bouts du battant glissent alors ensemble)
BOUT_CACHE = 2.0  # le bout caché d'un battant est calculé : deux fois moins sûr
SUR = 9.0  # écart (au carré, en erreurs de lecture) entre la meilleure façon de placer le battant et la suivante : 3 fois l'erreur
ACCORD = 20.0  # au-delà, même la meilleure façon ne va pas : coins ou appareil faux, la perspective ne dit rien
PALES = ("creme", "beige", "gris_tres_clair", "gris_clair")  # ce qu'a l'air d'être une porte blanche à l'ombre ou sous une lampe
BLANC_A_L_OMBRE = 0.04  # le blanc d'à côté est à l'ombre comme la porte (56 sur 255 au moins) : murs_photos.BLANC_MIN n'est pas fait pour elle
CLARTE = np.array([0.2126, 0.7152, 0.0722])

FEUILLE_PLATE = {"panneaux": [], "rainures_debout": [], "rainures_couchees": []}
# ce qu'on pose quand ni la porte, ni aucune autre du logement n'est vue : la porte de logement la plus courante
PORTE_COURANTE = {"battants": 1, "feuille": FEUILLE_PLATE, "couleur": ("blanc_casse", None), "matiere": "peinture", "finition": "satinee",
                  "poignee": {"genre": "bequille", "couleur": "metal"}, "serrures": [], "encadrement": {"genre": "plat"}}
PORTE_D_ENTREE = {**PORTE_COURANTE, "poignee": {"genre": "bequille_plaque", "couleur": "metal"}, "judas": 0.72}
CHAMPS = ("battants", "feuille", "couleur", "matiere", "finition", "poignee", "serrures", "judas", "encadrement", "imposte")
EN_HAUTEUR = ("poignee", "serrures", "judas", "imposte")  # une hauteur se lit mieux sur un battant vu en entier
MOTS = {"feuille": "battant", "couleur": "couleur", "poignee": "poignée", "encadrement": "encadrement"}  # ceux dont on dit la provenance
SUPPOSE = "supposé"  # le début de la provenance de ce qu'aucune photo ne dit de cette porte
COURANTE = f"{SUPPOSE}, porte courante"


# ------------------------------------------------------------------------------------------------------- ce que dit une photo


def d_une_photo(f: dict, image=None) -> dict:
    """Ce qu'UNE photo dit d'une porte (`f` : une fiche de moteur/portes_photos.py ; `image` : la photo, RGB), en parts du battant, des
    gonds vers la poignée et du bas vers le haut : {champ de CHAMPS: valeur, "comme", "qualite"}. Un champ absent n'est pas vu."""
    a_droite = f.get("gonds") == "droite"

    def en_largeur(x0: float, x1: float) -> tuple[float, float]:
        return (1 - x1 / 100, 1 - x0 / 100) if a_droite else (x0 / 100, x1 / 100)

    vu: dict = {k: f[k] for k in ("battants", "matiere", "finition", "comme") if f.get(k) is not None}
    if f.get("coins"):
        vu.setdefault("battants", 1)
        c = f["coins"]
        aire = 0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])))
    else:
        aire = 1.0
    # (les coins cachés d'un battant coupé sont calculés d'après l'appareil, dont la focale n'est connue qu'à quelques centièmes)
    vu["entier"] = not f.get("coupee")
    vu["qualite"] = math.sqrt(aire) * float(f.get("confiance", 1.0)) * (1.0 if vu["entier"] else COUPE)
    if f.get("panneaux") is not None or f.get("rainures"):
        vu["feuille"] = _feuille(f, en_largeur)
    if f.get("couleur"):
        ici, blanc = f.get("couleur_ici"), f.get("blanc_ici")
        vu["couleur"] = (f["couleur"], murs_photos.albedo(image, ici, blanc, BLANC_A_L_OMBRE) if image is not None and ici and blanc else None)
    if f.get("poignee"):
        p = {k: f["poignee"][k] for k in ("genre", "couleur") if f["poignee"].get(k)}
        if f["poignee"].get("y") is not None and POIGNEE_ENTRE[0] <= 1 - f["poignee"]["y"] / 100 <= POIGNEE_ENTRE[1]:
            p["hauteur"] = 1 - f["poignee"]["y"] / 100
        vu["poignee"] = p
    if f.get("serrures") is not None:
        vu["serrures"] = [1 - y / 100 for y in f["serrures"]]
    if f.get("judas") is not None:
        vu["judas"] = 1 - f["judas"] / 100
    if f.get("encadrement"):
        e = {k: v for k, v in f["encadrement"].items() if v is not None}
        vu["encadrement"] = {**e, **({"largeur": e["largeur"] / 100} if "largeur" in e else {})}
    if f.get("imposte"):
        vu["imposte"] = {"part": f["imposte"]["haut"] / 100, "carreaux": f["imposte"].get("carreaux") or 1}
    return vu


def _feuille(f: dict, en_largeur) -> dict:
    """Le dessin du battant : ses panneaux (rangés), ou ses rainures ; ni l'un ni l'autre : une porte plate."""
    r = f.get("rainures")
    if r:
        places = [p / 100 for p in r["places"]] if r.get("places") else [i / (r["nombre"] + 1) for i in range(1, r["nombre"] + 1)]
        if r["sens"] == "debout":
            return {**FEUILLE_PLATE, "rainures_debout": sorted(en_largeur(100 * p, 100 * p)[0] for p in places)}
        return {**FEUILLE_PLATE, "rainures_couchees": sorted(1 - p for p in places)}
    panneaux = []
    for p in f.get("panneaux") or []:
        x0, y0, x1, y1 = p["boite"]
        debut, fin = en_largeur(x0, x1)
        panneaux.append({"debut": debut, "fin": fin, "bas": 1 - y1 / 100, "haut": 1 - y0 / 100, "genre": p["genre"],
                         "carreaux": tuple(p.get("carreaux") or (1, 1)), "cintre": (p.get("cintre") or 0) / 100,
                         **({"moulure": p["moulure"] / 100} if p.get("moulure") else {})})
    return {**FEUILLE_PLATE, "panneaux": ranger(panneaux)}


def _aligner(valeurs: list[float], pres: float) -> dict[float, float]:
    """Chaque valeur → la moyenne de celles qui sont sur le même alignement qu'elle."""
    groupes: list[list[float]] = []
    for v in sorted(set(valeurs)):
        if groupes and v - groupes[-1][0] <= pres:
            groupes[-1].append(v)
        else:
            groupes.append([v])
    return {v: statistics.mean(g) for g in groupes for v in g}


def ranger(panneaux: list[dict]) -> list[dict]:
    """Les panneaux lus à un ou deux centièmes près, remis en ordre comme sur une vraie porte : bords alignés, marges égales à gauche et
    à droite, panneaux de même hauteur régulièrement espacés, la même moulure autour de tous ceux d'une sorte. Ce qui n'est pas régulier
    de plus que cela est laissé tel quel."""
    if not panneaux:
        return []
    debuts, fins = (_aligner([p[k] for p in panneaux], PRES_EN_LARGEUR) for k in ("debut", "fin"))
    for d in set(debuts.values()):  # la marge du côté des gonds et celle du côté de la poignée
        en_face = min(set(fins.values()), key=lambda f: abs(1 - f - d))
        if abs(1 - en_face - d) <= MARGES_EGALES:
            m = (d + 1 - en_face) / 2
            debuts = {k: m if v == d else v for k, v in debuts.items()}
            fins = {k: 1 - m if v == en_face else v for k, v in fins.items()}
    bas, hauts = (_aligner([p[k] for p in panneaux], PRES_EN_HAUTEUR) for k in ("bas", "haut"))
    rangs = sorted({(bas[p["bas"]], hauts[p["haut"]]) for p in panneaux})
    regle = {r: r for r in rangs}
    tailles, ecarts = [h - b for b, h in rangs], [b - h for (_, h), (b, _) in zip(rangs, rangs[1:])]
    if len(rangs) > 1 and min(ecarts) > 0 and max(tailles) - min(tailles) <= MEME_HAUTEUR and max(ecarts) - min(ecarts) <= MEME_HAUTEUR:
        taille, pas = statistics.mean(tailles), statistics.mean(tailles) + statistics.mean(ecarts)
        regle = {r: (rangs[0][0] + i * pas, rangs[0][0] + i * pas + taille) for i, r in enumerate(rangs)}
    moulures = {g: statistics.mean(v) for g in {p["genre"] for p in panneaux}
                if (v := [p["moulure"] for p in panneaux if p["genre"] == g and p.get("moulure")])}
    sortie = []
    for p in panneaux:
        b, h = regle[(bas[p["bas"]], hauts[p["haut"]])]
        sortie.append({**p, "debut": debuts[p["debut"]], "fin": fins[p["fin"]], "bas": b, "haut": h,
                       **({"moulure": moulures[p["genre"]]} if p["genre"] in moulures else {})})
    return sorted(sortie, key=lambda p: (p["bas"], p["debut"]))


# ------------------------------------------------------------------------------------------------ accorder, et le style du logement


def signature(feuille: dict) -> tuple:
    """Ce qui fait que deux battants sont du même modèle : le nombre et la sorte de leurs panneaux, ou de leurs rainures."""
    return (tuple((p["genre"], p["carreaux"]) for p in feuille["panneaux"]), len(feuille["rainures_debout"]), len(feuille["rainures_couchees"]))


def _la_plus_vue(vues: list[tuple[str, dict]]) -> tuple[dict, str]:
    """Le dessin de battant que le plus de photos montrent (à égalité : la mieux vue), ses mesures (les médianes, sur les vues entières
    s'il y en a), et ces photos."""
    groupes: dict[tuple, list[tuple[str, dict]]] = {}
    for photo, v in vues:
        groupes.setdefault(signature(v["feuille"]), []).append((photo, v))
    pareilles = max(groupes.values(), key=lambda g: (len(g), max(v["qualite"] for _, v in g)))
    modele = max((v for _, v in pareilles), key=lambda v: v["qualite"])["feuille"]
    dessins = [v["feuille"] for _, v in pareilles if v["entier"]] or [v["feuille"] for _, v in pareilles]
    return ({"panneaux": [{**p, **{k: statistics.median(d["panneaux"][i][k] for d in dessins) for k in ("debut", "fin", "bas", "haut", "cintre")}}
                          for i, p in enumerate(modele["panneaux"])],
             **{k: [statistics.median(d[k][i] for d in dessins) for i in range(len(modele[k]))] for k in ("rainures_debout", "rainures_couchees")}},
            ", ".join(sorted(photo for photo, _ in pareilles)))


def accorder(vues: list[tuple[str, dict]]) -> dict:
    """La même porte vue par plusieurs photos [(photo, d_une_photo)] réduite à UNE fiche : le battant que le plus de photos montrent,
    et chaque autre chose d'après la photo qui la montre le mieux. "d_ou" : {champ: les photos qui l'ont dit}."""
    vues = sorted(vues, key=lambda v: -v[1]["qualite"])
    sortie: dict = {"qualite": vues[0][1]["qualite"], "d_ou": {}}
    for champ in (*CHAMPS, "comme"):
        disent = [(photo, v) for photo, v in vues if v.get(champ) is not None]
        if not disent:
            continue
        if champ in EN_HAUTEUR:
            disent.sort(key=lambda d: not d[1]["entier"])
        sortie[champ] = disent[0][1][champ]
        sortie["d_ou"][champ] = disent[0][0]
    if "feuille" in sortie:
        sortie["feuille"], sortie["d_ou"]["feuille"] = _la_plus_vue([(photo, v) for photo, v in vues if v.get("feuille") is not None])
    battants = [v["battants"] for _, v in vues if v.get("battants")]
    if battants:  # un battant vu sur une photo l'emporte sur « aucun battant » d'une autre
        sortie["battants"] = battants[0]
    if "couleur" in sortie:  # le mot de la meilleure photo, et la médiane de ce que mesurent celles qui disent le même
        mot = sortie["couleur"][0]
        mesures = [v["couleur"][1] for _, v in vues if v.get("couleur") and v["couleur"][0] == mot and v["couleur"][1] is not None]
        sortie["couleur"] = (mot, np.median(np.array(mesures), axis=0) if mesures else None)
    if "encadrement" in sortie:  # sa largeur ne se lit que sur une porte fermée, parfois sur une autre photo que sa forme
        for _, v in vues:
            sortie["encadrement"] = {**(v.get("encadrement") or {}), **sortie["encadrement"]}
    return sortie


def style(vues: dict[str, dict], roles: dict[str, str]) -> dict:
    """Le STYLE des portes d'un logement (une fiche, comme `accorder`) : pour chaque chose, ce que montrent le plus de ses portes
    intérieures (à égalité : la mieux vue). Une vitre devient un panneau plein : une chambre ou des toilettes n'ont pas la porte vitrée
    du séjour."""
    vues = {i: v for i, v in vues.items() if roles.get(i) == "interieure" and v.get("battants") != 0}
    sortie: dict = {"d_ou": {}}
    for champ, sorte in (("feuille", signature), ("couleur", lambda c: c[0]), ("matiere", str), ("finition", str),
                         ("poignee", lambda p: (p.get("genre"), p.get("couleur"))), ("encadrement", lambda e: (e.get("genre"), e.get("couleur")))):
        groupes: dict = {}
        for i, v in vues.items():
            if v.get(champ) is not None:
                groupes.setdefault(sorte(v[champ]), []).append(i)
        if not groupes:
            continue
        pareilles = max(groupes.values(), key=lambda g: (len(g), max(vues[i]["qualite"] for i in g)))
        modele = vues[max(pareilles, key=lambda i: vues[i]["qualite"])]
        sortie[champ], sortie["d_ou"][champ] = modele[champ], f"{SUPPOSE} comme {', '.join(sorted(pareilles))}"
        if champ == "feuille":
            sortie["feuille"] = {**modele["feuille"], "panneaux": [
                {**p, "genre": "creux", "carreaux": (1, 1)} if p["genre"] in VITREES else p for p in modele["feuille"]["panneaux"]]}
            if modele.get("serrures") is not None:
                sortie["serrures"], sortie["d_ou"]["serrures"] = modele["serrures"], sortie["d_ou"]["feuille"]
    return sortie


# ------------------------------------------------------------------------------------------------------- la couleur posée


def couleur_posee(mot: str | None, albedo=None) -> tuple[list[int] | None, str | None]:
    """(la couleur d'écran d'une porte, ou None pour le blanc cassé des portes ; un doute, ou None). La TEINTE est celle que mesure la
    photo, la CLARTÉ aussi, mais tenue à CLARTE_TENUE près de celle du mot ; une teinte trop loin du mot est un reflet."""
    dite = COULEURS.get(mot or "blanc")
    if dite is None or albedo is None:
        return list(dite) if dite is not None else None, None
    if mot in PALES and murs_photos.est_blanc(albedo):
        return None, f"dite « {mot} », aussi claire et de la même teinte que le blanc qui la touche : blanc cassé"
    mot_, vu = murs_photos.lineaire(np.array(dite, float)), np.maximum(np.asarray(albedo, float), 1e-4)
    clarte = float(vu @ CLARTE) / float(mot_ @ CLARTE)
    ecart = float(np.max(np.abs(np.log(vu / clarte / mot_))))
    if ecart > math.log(TEINTE_TENUE):
        return list(dite), f"dite « {mot} », la photo mesure une autre teinte ({murs_photos.ecran(vu)}) : la couleur du mot est posée"
    return murs_photos.ecran(np.minimum(vu / clarte * min(max(clarte, 1 / CLARTE_TENUE), CLARTE_TENUE), murs_photos.ALBEDO_MAX)), None


# ------------------------------------------------------------------------------------------------------- le dessin d'une porte


def roles_des_portes(logement: Logement) -> dict[str, str]:
    """Chaque porte du logement : « entree » (elle donne dehors), « placard » ou « interieure »."""
    murs = {m.id: m for m in logement.murs}
    return {o.id: "placard" if habillage._placard_derriere(o, murs[o.mur], logement) is not None
            else "entree" if habillage._donne_dehors(o, murs[o.mur], logement) else "interieure"
            for o in logement.ouvertures if o.type == "porte"}


def taille_du_battant(o: dict, battants: int) -> tuple[float, float]:
    """(largeur, hauteur) d'un battant de cette porte, en mètres."""
    p = habillage.BATI_PORTE + habillage.JEU_BATTANT
    return (float(o["largeur"]) - 2 * p) / max(1, battants), float(o["hauteur"]) - p


def dessiner(o: dict, fiches: list[dict]) -> tuple[dict, dict[str, str], list[str]]:
    """Le champ `dessin_porte` d'une ouverture. `fiches` : de la plus sûre à la plus supposée ; chaque champ est pris dans la première
    qui le dit. Rend (le dessin, sans sa provenance ; {champ: d'où il vient} ; les doutes)."""
    choix, vient = {}, {}
    for champ in CHAMPS:
        for fiche in fiches:
            if fiche.get(champ) is not None:
                choix[champ], vient[champ] = fiche[champ], fiche["d_ou"][champ] if isinstance(fiche["d_ou"], dict) else fiche["d_ou"]
                break
    if choix["battants"] == 0:  # un passage : ni battant, ni poignée ; un encadrement seulement s'il est vu
        vu = not vient["encadrement"].startswith(SUPPOSE)
        return ({"battants": 0, "encadrement": _encadrement(choix["encadrement"], None)[0] if vu else {"genre": "aucun"}},
                {"feuille": vient["battants"], **({"encadrement": vient["encadrement"]} if vu else {})}, [])
    couleur, doute = couleur_posee(*choix["couleur"])
    encadrement, doute_e = _encadrement(choix["encadrement"], couleur)
    largeur, hauteur = taille_du_battant(o, choix["battants"])
    dessin = {"battants": choix["battants"], "matiere": choix["matiere"], "finition": choix["finition"], "encadrement": encadrement,
              "poignee": {k: round(v, 4) if k == "hauteur" else v for k, v in choix["poignee"].items()},
              "serrures": [round(min(max(s, 0.05), 0.95), 4) for s in choix["serrures"]],
              "panneaux": [q for q in (_panneau(p, largeur, hauteur) for p in choix["feuille"]["panneaux"]) if q is not None],
              **{k: [round(v, 4) for v in choix["feuille"][k]] for k in ("rainures_debout", "rainures_couchees")}}
    if couleur is not None:
        dessin["couleur"] = couleur
    if choix.get("judas") is not None:
        dessin["judas"] = round(min(max(choix["judas"], 0.5), 0.9), 4)
    if choix.get("imposte") is not None:
        n, m = choix["imposte"]["carreaux"], PETIT_BOIS_M / float(o["largeur"]) / 2
        dessin["imposte"] = {"bas": round(1 / (1 + choix["imposte"]["part"]), 4), "montants": [[round(i / n - m, 4), round(i / n + m, 4)] for i in range(1, n)]}
    return dessin, vient, [d for d in (doute, doute_e) if d]


def _encadrement(e: dict, couleur_de_la_porte) -> tuple[dict, str | None]:
    couleur, doute = (couleur_de_la_porte, None) if e.get("couleur") == COMME_LA_PORTE else couleur_posee(e.get("couleur"))
    return {"genre": e.get("genre", "plat"), **({"largeur": round(e["largeur"], 4)} if e.get("largeur") else {}),
            **({"couleur": couleur} if couleur is not None else {})}, doute


def _panneau(p: dict, largeur: float, hauteur: float) -> dict | None:
    """Un panneau au format du logement (PanneauPorte), à l'écart du bord du battant, les petits bois de sa vitre répartis ; None s'il
    n'en reste rien."""
    marge = MONTANT_MIN_M / largeur
    debut, fin = max(p["debut"], marge), min(p["fin"], 1 - marge)
    bas, haut = max(p["bas"], 0.0), min(p["haut"], 1.0)
    if (fin - debut) * largeur < 0.05 or (haut - bas) * hauteur < 0.05:
        return None
    colonnes, rangs = p["carreaux"] if p["genre"] in VITREES else (1, 1)

    def barres(a: float, b: float, n: int, demi: float) -> list[list[float]]:
        return [[round(a + (b - a) * i / n - demi, 4), round(a + (b - a) * i / n + demi, 4)] for i in range(1, n)]

    return {"debut": round(debut, 4), "fin": round(fin, 4), "bas": round(bas, 4), "haut": round(haut, 4), "genre": p["genre"],
            "montants": barres(debut, fin, colonnes, PETIT_BOIS_M / largeur / 2), "traverses": barres(bas, haut, rangs, PETIT_BOIS_M / hauteur / 2),
            "cintre": round(min(p["cintre"], haut - bas), 4), **({"moulure": round(p["moulure"], 4)} if p.get("moulure") else {})}


# ------------------------------------------------------------------------------------------------------- le sens d'ouverture


def sens_lu(f: dict, o: dict, logement: dict, cam) -> dict | None:
    """Les gonds et le côté d'ouverture que dit une fiche, dans le sens du MUR : {"charniere", "ouvre_vers"} ; None si elle n'en dit
    pas assez, ou si l'appareil est trop près du plan du mur pour savoir de quel côté il est. Vu de la gauche d'un mur, son début est
    à droite."""
    accroche = f.get("accrochee") if f.get("ouverte") else f.get("gonds")
    if accroche is None or f.get("s_ouvre") is None:
        return None
    m = next(m for m in logement["murs"] if m["id"] == o["mur"])
    a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
    t = (b - a) / np.linalg.norm(b - a)
    ecart = float((np.asarray(cam[:2], float) - a) @ np.array([-t[1], t[0]]))
    if abs(ecart) < AU_PIED_DU_MUR_M:
        return None
    de_gauche = ecart > 0
    return {"charniere": "debut" if (accroche == "droite") == de_gauche else "fin",
            "ouvre_vers": "gauche" if (f["s_ouvre"] == "vers_nous") == de_gauche else "droite"}


def _deux_bouts(f: dict, taille: tuple[float, float], cam) -> list[tuple[np.ndarray, np.ndarray]] | None:
    """Le battant de la fiche vu de DESSUS, dans le repère du logement : [(place, incertitude)] de son bout gauche et de son bout droit,
    tels que la photo les montre. Son haut et son bas sont à une hauteur connue : plus ils montent ou descendent, plus il est près."""
    coins = completer_les_coins(f["coins"], f.get("coupee"), taille[0] / taille[1], cam)
    c, s = math.cos(math.radians(cam[3])), math.sin(math.radians(cam[3]))
    au_plan, bouts = np.array([[s, c], [-c, s]]), []  # (à droite, devant) de l'appareil → le plan
    for cote, haut, bas in (("gauche", coins[0], coins[3]), ("droite", coins[1], coins[2])):
        places, poids = [], []
        for pixel, z in ((haut, taille[1]), (bas, 0.0)):
            (direction, montee), dz = rayon(pixel, cam), z - float(cam[2])
            if abs(dz) > 0.15 and dz * montee > 0:
                places.append(au_plan @ direction * dz / montee)
                poids.append(dz * dz)
        if not places:
            return None
        r = np.average(places, axis=0, weights=poids)
        distance = float(np.linalg.norm(r))
        en_travers = COIN_RAD * distance * (BOUT_CACHE if cote in (f.get("coupee") or []) else 1.0)
        au_loin = en_travers * distance / math.sqrt(sum(poids))  # (sa distance est bien moins sûre que sa direction)
        u = np.outer(r, r) / distance**2
        bouts.append((np.asarray(cam[:2], float) + r, au_loin**2 * u + en_travers**2 * (np.eye(2) - u)))
    return bouts


def _facons(f: dict, o: dict, logement: dict, cam) -> dict[tuple[str, str] | None, tuple[float, int]]:
    """Chaque façon de placer ce battant dans son passage, fermé (None) ou ouvert (charniere, ouvre_vers), et à quel point ses coins la
    démentent : {façon: (écart, au carré, en erreurs de lecture ; angle d'ouverture en degrés)}. {} si les coins ne disent rien."""
    battants = f.get("battants") or 1
    taille = taille_du_battant(o, battants)
    bouts = _deux_bouts(f, taille, cam)
    if bouts is None:
        return {}
    m = next(m for m in logement["murs"] if m["id"] == o["mur"])
    a, b, ici = np.asarray(m["debut"], float), np.asarray(m["fin"], float), np.asarray(cam[:2], float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])
    (gauche, sur_g), (droite, sur_d) = bouts
    ensemble = APPAREIL_M**2 * np.eye(2)
    poids = np.linalg.inv(np.block([[sur_g + ensemble, ensemble], [ensemble, sur_d + ensemble]]))

    def ecart(p: np.ndarray, q: np.ndarray) -> float:
        (px, py), (qx, qy) = p - ici, q - ici
        e = np.concatenate([gauche - p, droite - q] if px * qy - py * qx < 0 else [gauche - q, droite - p])
        return float(e @ poids @ e)

    jeu = habillage.BATI_PORTE + habillage.JEU_BATTANT
    debut, fin = float(o["position"]) + jeu, float(o["position"]) + float(o["largeur"]) - jeu
    facons = {None: (min(ecart(a + t * s, a + t * (s + taille[0])) for s in {debut, fin - taille[0]}), 0)}
    for charniere, s, ferme in (("debut", debut, t), ("fin", fin, -t)):
        for ouvre_vers, vers in (("gauche", n), ("droite", -n)):
            gond = a + t * s + vers * float(m["epaisseur"]) / 2
            facons[(charniere, ouvre_vers)] = min(
                (ecart(gond, gond + taille[0] * (ferme * math.cos(math.radians(d)) + vers * math.sin(math.radians(d)))), d) for d in range(15, 181, 5))
    return facons


def sens_retenu(f: dict, o: dict, logement: dict, cam) -> tuple[dict | None, str | None]:
    """(le sens que cette photo donne à la porte, un doute) : ce que dit la lecture (`sens_lu`), contrôlé par la PERSPECTIVE du battant. Une
    porte grande ouverte dans l'autre pièce se lit facilement « fermée » (chambre d'app-004, 26/12/2026 : la maquette l'ouvrait dans le
    séjour, sa poignée du mauvais côté), mais ses quatre coins, eux, ne sont pas ceux d'une porte fermée. Démentie par ses propres coins,
    la lecture ne donne pas de sens et c'est dit ; quand elle n'en dit pas, il vient des coins, s'ils ne laissent aucun doute."""
    dit = sens_lu(f, o, logement, cam)
    facons = _facons(f, o, logement, cam) if f.get("coins") else {}
    if not facons:
        return dit, None
    mieux = min(facons, key=lambda k: facons[k][0])
    ecart, angle = facons[mieux]
    if ecart > ACCORD:
        return dit, "ses coins ne sont ceux de cette porte ni fermée ni ouverte : est-elle cachée en partie (« coupee »), ou la photo mal placée ?"
    if f.get("ouverte"):
        siennes = [(dit["charniere"], dit["ouvre_vers"])] if dit else [k for k in facons if k is not None]
    else:
        siennes = [None] if "ouverte" in f else list(facons)
    if min(facons[k][0] for k in siennes) - ecart >= SUR:
        lue = "fermée" if not f.get("ouverte") else "ouverte autrement" if mieux is not None else "ouverte"
        return None, f"lue {lue}, mais ses coins sont ceux d'un battant {_en_place(mieux, angle, o, logement, cam)} : à relire"
    if dit or mieux is None or min(e for k, (e, _) in facons.items() if k != mieux) - ecart < SUR:
        return dit, None
    return {"charniere": mieux[0], "ouvre_vers": mieux[1]}, None


def _en_place(facon: tuple[str, str] | None, angle: int, o: dict, logement: dict, cam) -> str:
    """Un battant ainsi placé, dit comme la photo le montre : « ouvert de 90° dans Chambre, accroché à droite du passage »."""
    if facon is None:
        return "fermé"
    from moteur.cinema.navigation import _cotes

    (gauche, droite), a, _, n, _ = _cotes(logement, o)
    piece = gauche if facon[1] == "gauche" else droite
    de_gauche = float((np.asarray(cam[:2], float) - a) @ n) > 0
    return f"ouvert de {angle}° vers {piece['nom'] if piece else 'dehors'}, accroché à {'droite' if (facon[0] == 'debut') == de_gauche else 'gauche'} du passage"


def _poser_les_sens(logement: dict, voix: dict[str, list[tuple[float, str, dict]]], journal) -> list[str]:
    """Écrit le `sens` des portes que les photos disent (la mieux vue d'abord), sans toucher à un sens déjà dit ni barrer un passage."""
    poses: list[str] = []
    if not voix:
        return poses
    from moteur import sens_des_portes

    for o in logement["ouvertures"]:
        if o["id"] not in voix or (o.get("dessin_porte") or {}).get("battants") == 0:
            continue
        _, photo, sens = max(voix[o["id"]], key=lambda v: v[0])
        if o.get("sens"):
            if dict(o["sens"]) != sens:
                journal(f"{o['id']} : sens déjà dit ({o['sens']}), {photo} dirait {sens} : rien changé")
        elif sens_des_portes._barre_un_passage(logement, o, sens["ouvre_vers"] == "gauche", sens["charniere"] == "debut"):
            journal(f"{o['id']} : {photo} montre ses gonds, mais le battant ainsi ouvert barrerait un passage : sens non posé")
        else:
            o["sens"] = sens
            poses.append(o["id"])
    return poses


# ------------------------------------------------------------------------------------------------------- tout le logement


def appliquer(logement: dict, lecture: dict | None = None, fiche: dict | None = None, image=None, journal=None) -> tuple[dict, list[dict]]:
    """Le logement avec le dessin de TOUTES ses portes (sauf celles de placard), et la liste de ce qui a été posé. `lecture` :
    portes.json (moteur/portes_photos.py ; None : aucune porte lue, toutes supposées) ; `fiche` : celle des photos placées (le sens des
    portes) ; `image(photo)` : la photo, en RGB (la couleur des portes)."""
    logement, journal = copy.deepcopy(logement), journal or (lambda *_: None)
    portes = {o["id"]: o for o in logement.get("ouvertures", []) if o.get("type") == "porte"}
    roles = roles_des_portes(Logement.model_validate(logement))
    par_porte: dict[str, list[tuple[str, dict]]] = {}
    voix: dict[str, list[tuple[float, str, dict]]] = {}
    a_relire: dict[str, list[str]] = {}
    images: dict[str, object] = {}
    for photo, fiches in sorted(((lecture or {}).get("photos") or {}).items()):
        for f in fiches:
            if f.get("vue") == "non" or f["porte"] not in portes:
                continue
            if roles[f["porte"]] == "placard":
                journal(f"{f['porte']} : lue sur {photo}, mais c'est une porte de placard : elle reste comme avant (chantier 84)")
                continue
            if image is not None and f.get("couleur_ici") and photo not in images:
                images[photo] = image(photo)
                if images[photo] is None:
                    journal(f"{photo} : photo introuvable : la couleur de ses portes est celle que dit la lecture, pas une mesure")
            vu = d_une_photo(f, images.get(photo))
            par_porte.setdefault(f["porte"], []).append((photo, vu))
            camera = ((fiche or {}).get("cameras") or {}).get(photo)
            if camera:
                sens, doute = sens_retenu(f, portes[f["porte"]], logement, camera_depuis_dict(camera["camera"]))
                if doute:
                    a_relire.setdefault(f["porte"], []).append(f"{photo}, {doute}")
                if sens:
                    voix.setdefault(f["porte"], []).append((vu["qualite"], photo, sens))
    vues = {i: accorder(v) for i, v in par_porte.items()}
    commun = style(vues, roles)
    poses = []
    for ident, o in portes.items():
        ancien = o.get("dessin_porte") or {}
        if roles[ident] == "placard" or ancien.get("statut") == "mesure":
            continue
        fiches = [vues[ident]] if ident in vues else []
        if fiches and vues[ident].get("comme") in vues:
            fiches.append({**vues[vues[ident]["comme"]], "d_ou": f"comme {vues[ident]['comme']}"})
        fiches += [commun, {**(PORTE_D_ENTREE if roles[ident] == "entree" else PORTE_COURANTE), "d_ou": COURANTE,
                            "battants": 2 if float(o["largeur"]) >= DEUX_BATTANTS_DES else 1}]
        if ancien.get("imposte"):  # (la chaîne reprise : la hauteur de l'ouverture compte déjà la partie vitrée)
            o["hauteur"] = round(float(o["hauteur"]) * ancien["imposte"]["bas"], 3)
        dessin, vient, doutes = dessiner(o, fiches)
        doutes += a_relire.get(ident, [])
        source, du_battant = en_source(vient), vient["feuille"]
        dessin.update(statut="ajoute" if du_battant.startswith(SUPPOSE) else "estime", source=source,
                      confiance=0.2 if du_battant == COURANTE else 0.4 if du_battant.startswith(SUPPOSE) else 0.6 if du_battant.startswith("comme ") else 0.8)
        if "imposte" in dessin:
            o["hauteur"] = round(min(float(o["hauteur"]) / dessin["imposte"]["bas"], float(logement.get("hauteur_sous_plafond", 2.5)) - 0.05), 3)
        o["dessin_porte"] = DessinPorte.model_validate(dessin).model_dump(mode="json", exclude_none=True)
        poses.append({"porte": ident, "role": roles[ident], "statut": dessin["statut"], "dessin": en_mots(o["dessin_porte"]), "source": source,
                      "doutes": doutes})
        journal(f"{ident} : {poses[-1]['dessin']} ({source})" + "".join(f" ; DOUTE : {d}" for d in doutes))
    for ident in _poser_les_sens(logement, voix, journal):
        journal(f"{ident} : gonds au {'début' if portes[ident]['sens']['charniere'] == 'debut' else 'bout'} de la porte, ouverte vers la "
                f"{portes[ident]['sens']['ouvre_vers']} du mur (vu sur les photos)")
    return logement, poses


def en_source(vient: dict[str, str]) -> str:
    """D'où vient le dessin d'une porte : « photo-03 » ; ou « battant : photo-03 ; couleur, poignée : supposé comme O4 »."""
    par_origine: dict[str, list[str]] = {}
    for champ, d_ou in vient.items():
        if champ in MOTS:
            par_origine.setdefault(d_ou, []).append(MOTS[champ])
    return next(iter(par_origine)) if len(par_origine) == 1 else " ; ".join(f"{', '.join(champs)} : {d}" for d, champs in par_origine.items())


def en_mots(d: dict) -> str:
    """Le dessin d'une porte en quelques mots, pour le journal et les planches."""
    if d["battants"] == 0:
        return "passage sans porte" + (", encadré" if d["encadrement"]["genre"] != "aucun" else "")
    n = len(d["panneaux"])
    genres = sorted({p["genre"] for p in d["panneaux"]})
    battant = f"{n} panneau{'x' if n > 1 else ''} ({', '.join(genres)})" if n else \
        f"{len(d['rainures_debout'] or d['rainures_couchees'])} rainures" if d["rainures_debout"] or d["rainures_couchees"] else "plate"
    couleur = "rgb({}, {}, {})".format(*d["couleur"]) if d.get("couleur") else "blanc cassé"
    return ("deux battants, " if d["battants"] == 2 else "") + f"{battant}, {couleur}, {d['matiere']} {d['finition']}, poignée " \
        f"{d['poignee']['genre']} {d['poignee']['couleur']}" + (f", {len(d['serrures'])} serrure(s)" if d["serrures"] else "") \
        + (", judas" if d.get("judas") else "") + (", imposte" if d.get("imposte") else "") + f", encadrement {d['encadrement']['genre']}"
