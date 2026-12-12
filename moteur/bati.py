"""CE QUI APPARTIENT AU BÂTI : une seule règle pour tout Atelya (mission « base architecturale » de NT, 9/12/2026).

POURQUOI : trois règles différentes disaient ce qui est fixe et elles se contredisaient (la réparation des collisions, le
rangement des meubles, la base vide). Résultat mesuré sur app-004 (essai n36, photo 06) : l'évier, élément fixe de la cuisine,
était le PREMIER objet retiré quand une collision restait, avant n'importe quel meuble mobile ; et la base vide n'avait ni
cuisine ni salle de bains alors qu'elles font partie du logement.

Le BÂTI, c'est ce qui appartient physiquement au logement et que l'atelier des meubles ne remplacera pas : cheminées,
radiateurs, cuisine (meubles bas et hauts, colonnes, îlot, évier, plaque, four, hotte, réfrigérateur, électroménager),
salle de bains (lavabo, baignoire, douche, WC), rosaces, murets et caissons, placards et niches lus comme encastrés.
Les MEUBLES MOBILES (canapé, lit, table, chaise, commode, tableau, lampe, tapis…) sont posés comme meubles de base et seront
remplacés à la main. Les luminaires (applique, plafonnier, suspension) restent du côté des meubles : NT les choisira.
"""
from __future__ import annotations

# Les sortes toujours bâties (le champ « bati » d'un meuble l'impose aussi pour un placard ou une niche lus encastrés).
CATEGORIES_BATI = frozenset({
    "cheminee", "radiateur", "rosace", "muret", "caisson",
    "meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine", "ilot",
    "evier", "plaque", "four", "hotte", "refrigerateur", "electromenager",
    "lavabo", "baignoire", "douche", "wc", "porte_de_placard",
})
MOTS_ENCASTRE = ("niche", "encastr", "intégr", "integr", "bâti", "bati ")


# LA BASE (NT, 10/12/2026 au soir : « arrête de meubler, aussi dans la salle de bain, les cuisines ; on s'entraîne vraiment
# sur la base, qui est sol, mur, plafond, fenêtre, porte ») : de tout ce qui est rangé avec les meubles, la chaîne ne pose plus
# que ce qui fait partie d'un mur ou d'un plafond. Les rideaux, eux, sont rangés avec leur fenêtre. Et les CHEMINÉES (NT, le
# même soir : « je rajouterais à cela les cheminées, que tu peux laisser »).
CATEGORIES_DE_LA_BASE = frozenset({"muret", "rosace", "cheminee"})
# LES PLACARDS BÂTIS (NT, 12/12/2026, après son regard sur la base : « je suis d'accord pour […] mettre les placards bâtis et
# les portes de placard dans la base, mais à condition que ça soit bien maîtrisé »). Un placard bâti (la lecture le dit :
# moteur.meubles_photos.placard_bati) est de la base ; il n'y RESTE que s'il est bien maîtrisé (placards_bien_maitrises).
PLACARD_AU_MUR_M = 0.08  # son dos est à moins de cela de la face d'un mur
PLACARD_DE_TRAVERS = 5.0  # degrés : et parallèle à ce mur à mieux que cela
DEVANT_UNE_BAIE_M = 0.60  # ce qu'une porte ou une fenêtre garde de libre devant elle, de chaque côté de son mur
ENTAME_MM = 5.0  # comme le contrôle des collisions : au-delà de 5 mm, deux choses se touchent


def est_un_placard_bati(m: dict) -> bool:
    return m.get("categorie") == "placard" and m.get("bati") is True


def est_une_porte_de_placard(m: dict) -> bool:
    """Une porte de placard à fleur de mur, lue sur une photo là où le plan n'a ni porte ni placard (moteur/equipements.py)."""
    return m.get("categorie") == "porte_de_placard"


def est_a_maitriser(m: dict) -> bool:
    """Ce qui n'entre dans la base que « bien maîtrisé » (NT, 12/12/2026) : placards bâtis et portes de placard."""
    return est_un_placard_bati(m) or est_une_porte_de_placard(m)


def est_de_la_base(m: dict) -> bool:
    """Vrai si cet élément rangé avec les meubles est de la base : un muret (un mur), une rosace (le plafond), une cheminée,
    un placard bâti ou une porte de placard (12/12/2026)."""
    return m.get("categorie") in CATEGORIES_DE_LA_BASE or est_a_maitriser(m)


def defaut_d_un_placard_bati(m: dict, logement: dict) -> str | None:
    """Ce qui empêche ce placard bâti d'être « bien maîtrisé » (None : rien) : il n'est pas dans une pièce, son dos ne
    s'appuie sur aucun mur, ou il passe devant une porte ou une fenêtre."""
    import math

    import numpy as np

    from moteur import collisions

    if not collisions.dans_une_piece(m, logement.get("pieces", [])):
        return "hors de toute pièce"
    a = math.radians(float(m.get("face", 0.0)))
    f = np.array([math.cos(a), math.sin(a)])
    largeur, profondeur = float(m["dimensions"][0]), float(m["dimensions"][1])
    dos = np.asarray(m["position"], float)[:2] - f * profondeur / 2
    murs = {mur["id"]: mur for mur in logement.get("murs", []) if mur.get("id")}
    appuye = False
    for mur in logement.get("murs", []):
        m0, m1 = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
        longueur = float(np.linalg.norm(m1 - m0))
        if longueur < 1e-6:
            continue
        d = (m1 - m0) / longueur
        if abs(float(d @ f)) > math.sin(math.radians(PLACARD_DE_TRAVERS)):
            continue  # ce mur n'est pas parallèle au placard
        le_long = float((dos - m0) @ d)
        ecart = abs(float((dos - m0) @ np.array([-d[1], d[0]]))) - float(mur.get("epaisseur", 0.2)) / 2
        if -0.05 <= le_long <= longueur + 0.05 and ecart <= PLACARD_AU_MUR_M:
            appuye = True
            break
    if not appuye:
        return "son dos ne s'appuie sur aucun mur"
    emprise = collisions.rect_du_meuble(m)
    for o in logement.get("ouvertures", []):
        mur = murs.get(o.get("mur"))
        if mur is None:
            continue
        m0, m1 = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
        longueur = float(np.linalg.norm(m1 - m0))
        if longueur < 1e-6:
            continue
        d = (m1 - m0) / longueur
        milieu = m0 + d * (float(o["position"]) + float(o["largeur"]) / 2)
        zone = collisions.Rect(milieu, d, np.array([-d[1], d[0]]), float(o["largeur"]) / 2,
                               float(mur.get("epaisseur", 0.2)) / 2 + DEVANT_UNE_BAIE_M)
        touche = collisions.penetration(emprise, zone)
        if touche is not None and touche[0] * 1000.0 > ENTAME_MM:
            return f"il passe devant {'la porte' if o.get('type') == 'porte' else 'la fenêtre'} {o.get('id')}"
    return None


def placards_bien_maitrises(logement: dict) -> list[tuple[str, str]]:
    """Retire du logement (champ « meubles », EN PLACE) chaque placard bâti et chaque porte de placard qui n'est pas bien
    maîtrisé, et renvoie [(identifiant, raison)]. Bien maîtrisé : dans une pièce, dos contre un mur, devant aucune porte ni
    fenêtre (defaut_d_un_placard_bati), et ZÉRO COLLISION avec un mur, un rideau ou le reste de la base
    (moteur.collisions.mesurer). Un placard douteux n'est pas déplacé ni rogné : il n'est pas posé (« rien en cas de doute »)."""
    from moteur import collisions

    ecartes: list[tuple[str, str]] = []
    for m in [x for x in logement.get("meubles", []) if est_a_maitriser(x)]:
        raison = defaut_d_un_placard_bati(m, logement)
        if raison is not None:
            ecartes.append((m["id"], raison))
            logement["meubles"] = [x for x in logement["meubles"] if x is not m]
    while True:
        placards = {x["id"] for x in logement.get("meubles", []) if est_a_maitriser(x)}
        heurt = next((c for c in collisions.mesurer(logement) if c["a"] in placards or c["b"] in placards), None)
        if heurt is None:
            return ecartes
        ident = heurt["a"] if heurt["a"] in placards else heurt["b"]
        autre = heurt["b"] if ident == heurt["a"] else heurt["a"]
        ecartes.append((ident, "hors de toute pièce" if heurt["type"] == "dehors"
                        else f"il touche {autre} ({heurt['type']}, {heurt['profondeur_cm']} cm)"))
        logement["meubles"] = [x for x in logement["meubles"] if x.get("id") != ident]


def est_bati(m: dict) -> bool:
    """Vrai si ce meuble fait partie du bâti. Un champ « bati » écrit (vrai ou faux) l'emporte sur la sorte."""
    if m.get("bati") is not None:
        return bool(m["bati"])
    c = m.get("categorie")
    if c in CATEGORIES_BATI:
        return True
    if c == "etagere_murale":  # une étagère accrochée est un meuble ; une niche dans le mur est du bâti
        texte = str(m.get("description") or "").lower()
        return any(mot in texte for mot in MOTS_ENCASTRE)
    return False
