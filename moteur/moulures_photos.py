r"""LES MOULURES LUES SUR LES PHOTOS : ce qu'on demande à la lecture, son contrôle, et ce qu'elle change au logement (26/12/2026).

Pourquoi. Décision de NT, 26/12/2026 : « dessine les moulures d'après les photos ». La lecture dit la FORME (le profil trait par trait, le
motif), Atelya garde la géométrie : les images préparées par outils/lecture_photos/preparer_moulures.py montrent l'angle du mur et du
plafond DÉPLIÉ, avec une règle en centimètres. Dans cette vue, chaque arête d'une moulure est une ligne droite, couchée, à la même place
d'un bout à l'autre du mur : la bande du bout (la médiane de toute la longueur) les montre sans le grain de la photo.

Format « moulures-photos/0.1 » : {"format": …, "pieces": {"sejour_1": {"corniche": {…}, "plinthes": {…}, "moulures": [{…}]}}}. Chaque
chose a les champs du logement (moteur/logement.py : Corniche, Plinthes, Cimaise, Cadres, Lambris, CadrePlafond, Caissons, Rosace, Encadrement,
Pilastre, Ornement), sans « statut » ni « source », et en plus :
    photos      les photos où on la voit ; confiance (0 à 1) ; note (texte libre)
    coupe       les images « …-angle-… » où la coupe a été lue : ses tailles valent alors mieux que celles d'une bande (voir preparer_moulures)
Une pièce ou un champ absent : pas vu. {"choix": "aucune"} : vu, il n'y en a pas.

    controler(lecture, logement) → ses défauts ;  appliquer(logement, lecture) → (logement, ce qui a été posé)
"""
from __future__ import annotations

import copy

from pydantic import TypeAdapter, ValidationError

from moteur import habillage
from moteur.logement import Corniche, MoulurePosee, Plinthes
from moteur.moulures import BAGUETTES, CORNICHES, MOTIFS, PLINTHES, ROSACES
from moteur.ornements import ORNEMENTS

VERSION = "0.2.0"
FORMAT = "moulures-photos/0.1"
DE_LA_LECTURE = ("photos", "note", "confiance", "coupe")  # ce que la lecture dit en plus des champs du logement


def consigne() -> str:
    return (
        "Les images d'UNE pièce. À lire EN PREMIER, « …-haut-angle-… » (corniche) et « …-bas-angle-… » (plinthe) : LA COUPE de la moulure, là où deux murs "
        "se rencontrent. La photo y est redressée sur le plan qui partage cet angle : chaque ligne d'une moitié de la moulure y fait un COUDE pour "
        "rejoindre la même ligne de l'autre moitié ; les coudes, reliés de haut en bas, SONT la coupe, dans ses vraies proportions (règles en centimètres ; de gauche à "
        "droite, du mur vers la pièce ; un point jaune tous les 5 cm). Un angle saillant (un conduit de cheminée) la montre mieux encore : c'est le bord de "
        "ce qu'on voit. Relever chaque coude (x, y), du mur au plafond ; un trait : « long » = l'écart des y, « avance » = l'écart des x. L'appareil est mal "
        "placé de quelques centimètres : toute la coupe est décalée d'un bloc ; et un angle qui n'est pas tout à fait à la place du plan la montre plus grande ou plus "
        "petite d'un bloc : ses proportions restent vraies. Dire alors « coupe » : la liste de ces images. "
        "« …-haut » : l'angle du mur et du plafond, déplié : le trait rouge est l'angle lui-même (le plus souvent caché "
        "derrière la corniche), au-dessous le mur, au-dessus le plafond, gradués en centimètres depuis cet angle. Là où la moulure commence "
        "sur le mur, la règle du mur dit sa « hauteur » ; là où elle finit sur le plafond, celle du plafond dit son « avancee ». Entre les deux on "
        "voit ses bandes, claires et sombres ; à droite, la même chose moyennée sur toute la longueur, sans le grain de la photo, telle quelle puis "
        "au contraste renforcé : c'est là qu'on compte les arêtes. La place de l'appareil est approchée : tout peut être décalé d'un ou deux "
        "centimètres (le même décalage pour toute la photo) ; comparer plusieurs photos. « …-bas » : la même chose au pied du mur (la plinthe). "
        "« …-murs » : chaque mur vu de face, gradué en mètres (cadres, cimaise, pilastres, encadrements). « …-plafond » : le plafond vu de face (rosace, cadre, "
        "caissons), en mètres dans le repère du plan. « …-luminaire » : autour de chaque luminaire, de près : la photo telle quelle, puis redressée (une "
        "rosace en relief y paraît un peu décalée, à l'opposé de l'appareil). Pour chaque pièce, dire seulement ce qui se voit :\n"
        "- corniche : « choix » : « aucune » (angle vif), « simple » (une bande ou une gorge unie), « moulure » (plusieurs ressauts, une frise) ; et "
        "« profil » : « hauteur » et « avancee » en mètres, et sa forme : « traits », la liste de ses traits du MUR (en bas) au PLAFOND, chacun "
        "{\"forme\", \"long\" : de combien il monte (négatif : il REDESCEND ; une baguette qui pend du plafond au bout d'une gorge : la gorge monte jusqu'au "
        "plafond, puis le dedans de la baguette redescend, puis son dehors remonte), \"avance\" : de combien il s'écarte du mur}, dans une unité quelconque (des "
        "millimètres, par exemple : la taille vraie est donnée par hauteur et avancee) ; le dernier trait finit au plafond. Formes : « droit » (long = 0 : le dessous plat d'un ressaut ; avance = 0 : une "
        "bande debout ; les deux : un biseau), « creux » (quart de rond qui rentre), « bombe » (quart de rond qui dépasse), « doucine » (un S : bombé "
        "contre le mur, creux à son bord), « talon » (le S inverse), « boudin » (demi-rond qui dépasse), « scotie » (demi-rond creusé). Un ressaut "
        "ordinaire : un droit couché, puis un droit debout. Si l'on voit seulement qu'elle est moulurée, « famille » à la place des traits : "
        f"{', '.join(CORNICHES)}.\n"
        "- Une coupe lue dans un angle garde ses proportions : les soigner ; seule sa taille d'ensemble est ensuite mesurée le long des murs (« "
        "preparer_moulures.py mesurer »). Sans aucun angle lisible, la SUITE des traits compte plus que leurs "
        "tailles : elles seront mesurées ensuite sur les photos (« preparer_moulures.py mesurer »), mais les PROPORTIONS doivent être à peu près bonnes : le long "
        "d'un mur, un bandeau haut suivi d'une petite gorge et un bandeau bas suivi d'une grande gorge se ressemblent. Lire alors la bande au contraste "
        "renforcé de bas en haut. Vue d'en bas, une face debout est claire, un dessous plat est une ligne sombre et franche, une "
        "gorge va du sombre (en haut, sous ce qui la couvre) au clair (en bas) : trois lignes sombres régulières sont donc deux filets en escalier, et "
        "un large bandeau clair sous le plafond est un droit debout, pas un filet. N'oublier aucune ligne.\n"
        "- motif : sur le trait qui le porte (ou sur le profil d'une famille), quand un dessin se répète le long de la moulure : « genre » : "
        f"{', '.join(MOTIFS)} ; « pas » : d'un motif au suivant, en mètres (en compter dix). Un motif qui ne ressemble à aucun : « dessin » : UN pas, en "
        "lignes de chiffres du haut vers le bas et de gauche à droite, 0 au fond, 9 le plus en relief, une colonne tous les 3 à 5 mm. Les images « …-motifs » et "
        "« motifs », à côté des noms des images : ce qu'Atelya a trouvé qui se répète, où, son pas mesuré (le reprendre), la photo de près, la moyenne "
        "de tous les motifs (bien plus nette qu'un seul) et un dessin proposé : clair = en relief. Reconnaître un genre sur la moyenne ; sinon reprendre le "
        "dessin proposé, corrigé à l'œil. Rien n'a été trouvé et l'on voit une frise : la dire quand même.\n"
        "- plinthes : « choix » : « bois » (peinte ou non), « carrelage », « aucune » ; « profil » : « hauteur », « avancee » (1 à 2 cm), et ses « traits » "
        f"du MUR (en haut) au SOL, ou « famille » : {', '.join(PLINTHES)} ; « couleur » [r, v, b] si elle n'est pas blanche.\n"
        "- moulures : une liste ; « sorte » : « cimaise » (moulure couchée sur le mur : « bas », sa hauteur depuis le sol ; « profil »), « cadres » (des "
        "rectangles de moulure sur les murs : « bas », « haut », « largeur » ou « largeurs » (leur rythme), « ecart », « marge », « coins » : droits, "
        "rentrants, creux ou arrondis ; « profil » : du dehors du cadre vers le dedans), « lambris » (lames de bois : « bas », « haut », « pas »), "
        "« cadre_plafond » (« retrait » des murs), « caissons » (« colonnes », « rangs », « poutre »), « rosace » (« centre » [x, y] du plan, « diametre », "
        f"« epaisseur », « famille » : {', '.join(ROSACES)}, ou « rangs » du bord vers le centre : « largeur », « forme », « monte », « motif », « nombre » ; "
        "« …-rosace » la montre déroulée autour de son centre, du bord (en haut) au centre, un tour de gauche à droite : ses anneaux y sont des lignes "
        "droites, ses feuilles se comptent ; « rosace », à côté des noms des images, dit ce qu'Atelya y mesure : centre, diamètre, épaisseur, et chaque "
        "anneau, de combien il descend, combien de motifs il porte à peu près : les compter à l'œil, et regarder s'il reste un anneau pâle au-dessus du bord), "
        "« encadrement » (autour des fenêtres : « bas » : sol, appui ou tour ; « profil » du dehors vers la fenêtre ; « ouvertures » si ce n'est pas "
        "toutes), « pilastre » (montant plat en relief : « places », des points du plan au pied du mur ; « largeur », « avancee », « socle », "
        "« chapiteau », « cannelures » : leur nombre), « ornement » (une pièce de staff seule : « sur » : mur ou plafond ; « places » ; « bas » au mur ; "
        f"« largeur », « hauteur » ; « genre » : {', '.join(ORNEMENTS)}, ou « dessin » en lignes de chiffres comme un motif). "
        f"Le profil d'une cimaise, d'un cadre ou d'un encadrement : « traits », ou « famille » : {', '.join(BAGUETTES)}. Si seul un mur en porte : « de » "
        "et « a », deux points du plan à ses bouts.\n"
        "- photos : où on la voit ; confiance : 0 à 1. Ne rien inventer : un reflet, une ombre, une tringle, un câble ne sont pas des moulures."
    )


def _sans_les_mots_de_la_lecture(d: dict) -> dict:
    return {**{k: v for k, v in d.items() if k not in DE_LA_LECTURE}, "statut": "estime", "source": _source(d), "confiance": d.get("confiance", 0.7)}


def _source(d: dict) -> str:
    return f"photos ({', '.join(d['photos'])})" if d.get("photos") else "photos"


def controler(lecture: dict, logement: dict) -> list[str]:
    """Les défauts d'une lecture des moulures (liste vide = bonne)."""
    defauts = [] if lecture.get("format") == FORMAT else [f"format {lecture.get('format')!r} au lieu de {FORMAT!r}"]
    connues = {p["id"] for p in logement["pieces"]}
    formes = {"corniche": TypeAdapter(Corniche), "plinthes": TypeAdapter(Plinthes)}
    for piece, dit in (lecture.get("pieces") or {}).items():
        if piece not in connues:
            defauts.append(f"{piece} : pièce inconnue du logement")
        if autres := sorted(set(dit) - {*formes, "moulures", "note"}):
            defauts.append(f"{piece} : champ(s) inconnu(s) : {', '.join(autres)}")
        a_voir = [(f"{piece}, {champ}", forme, dit[champ]) for champ, forme in formes.items() if dit.get(champ)]
        a_voir += [(f"{piece}, moulure {k}", TypeAdapter(MoulurePosee), m) for k, m in enumerate(dit.get("moulures") or [], start=1)]
        for nom, forme, valeur in a_voir:
            try:
                forme.validate_python(_sans_les_mots_de_la_lecture(valeur))
            except ValidationError as e:
                defauts += [f"{nom} : {'.'.join(str(x) for x in d['loc']) or 'forme'} : {d['msg']}" for d in e.errors()]
    return defauts


def appliquer(logement: dict, lecture: dict, journal=lambda *_: None) -> tuple[dict, list[dict]]:
    """Le logement avec les moulures lues. Une corniche ou une plinthe choisie par une personne (« mesure ») n'est jamais remplacée. Le
    PROFIL vu dans une pièce sert aux autres pièces du logement qui ont la même sorte de corniche ou de plinthe sans que leur profil se voie
    (dans un appartement, elles sont du même bois et du même plâtre) : c'est dit, « supposé »."""
    logement, poses = copy.deepcopy(logement), []
    lues = lecture.get("pieces") or {}
    for piece in logement["pieces"]:
        dit = lues.get(piece["id"]) or {}
        for champ in ("corniche", "plinthes"):
            if dit.get(champ) and (piece.get(champ) or {}).get("statut") != "mesure":
                piece[champ] = _sans_les_mots_de_la_lecture(dit[champ])
                poses.append({"piece": piece["id"], "quoi": champ, "choix": piece[champ]["choix"], "statut": "estime", "source": piece[champ]["source"]})
        if "moulures" in dit:
            piece["moulures"] = ([m for m in piece.get("moulures") or [] if m.get("statut") == "mesure"]
                                 + [_sans_les_mots_de_la_lecture(m) for m in dit["moulures"]])
            poses += [{"piece": piece["id"], "quoi": m["sorte"], "statut": "estime", "source": _source(m)} for m in dit["moulures"]]
    for champ in ("corniche", "plinthes"):
        vues: dict[str, tuple[float, dict, dict]] = {}  # choix → (confiance, pièce, ce qui y est posé), la mieux vue
        for piece in logement["pieces"]:
            f = piece.get(champ) or {}
            if f.get("profil") and f["confiance"] > vues.get(f["choix"], (-1.0,))[0]:
                vues[f["choix"]] = (f["confiance"], piece, f)
        for piece in logement["pieces"]:
            f = piece.get(champ) or ({"statut": "ajoute", "source": habillage.REGLE_PAR_DEFAUT, "confiance": 0.5} if champ == "plinthes" else {})
            if champ == "plinthes" and f["source"].startswith(habillage.REGLE_PAR_DEFAUT):  # (jamais vues : elles vont avec le sol)
                f = {**f, "choix": habillage.plinthes_par_defaut(piece.get("nom", ""), (piece.get("sol") or {}).get("matiere"))}
            if f.get("profil") or f.get("choix") not in vues or f.get("statut") == "mesure":
                continue
            _, modele, vue = vues[f["choix"]]
            source = f"{f['source']} ; profil supposé, comme {modele.get('nom') or modele['id']}"
            piece[champ] = {**f, "profil": copy.deepcopy(vue["profil"]), "source": source,
                            **({"couleur": vue["couleur"]} if vue.get("couleur") and not f.get("couleur") else {})}
            poses.append({"piece": piece["id"], "quoi": champ, "choix": f["choix"], "statut": "ajoute", "source": source})
    for p in poses:
        journal(f"{p['quoi']} de {p['piece']}{' : ' + p['choix'] if p.get('choix') else ''} ({p['source']})")
    return logement, poses
