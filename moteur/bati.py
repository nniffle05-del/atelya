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
    "lavabo", "baignoire", "douche", "wc",
})
MOTS_ENCASTRE = ("niche", "encastr", "intégr", "integr", "bâti", "bati ")


# LA BASE (NT, 10/12/2026 au soir : « arrête de meubler, aussi dans la salle de bain, les cuisines ; on s'entraîne vraiment
# sur la base, qui est sol, mur, plafond, fenêtre, porte ») : de tout ce qui est rangé avec les meubles, la chaîne ne pose plus
# que ce qui fait partie d'un mur ou d'un plafond. Les rideaux, eux, sont rangés avec leur fenêtre. Et les CHEMINÉES (NT, le
# même soir : « je rajouterais à cela les cheminées, que tu peux laisser »).
CATEGORIES_DE_LA_BASE = frozenset({"muret", "rosace", "cheminee"})


def est_de_la_base(m: dict) -> bool:
    """Vrai si cet élément rangé avec les meubles est de la base : un muret (un mur), une rosace (le plafond), une cheminée."""
    return m.get("categorie") in CATEGORIES_DE_LA_BASE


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
