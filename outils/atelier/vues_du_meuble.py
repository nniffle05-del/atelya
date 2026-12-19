"""QUELLES PHOTOS POUR FABRIQUER UN MEUBLE, ET QU'EST-CE QUI LE CACHE ? (essai du canapé, nuit du 18 au 19/12/2026)

Sans Blender ni OpenCV au chargement : lu par le panneau (pour dire la durée) et par fabriquer.py (pour choisir les photos).
"""
from __future__ import annotations

import numpy as np

VERSIONS_MAX = 3  # une version fabriquée par photo, 3 au plus (13 minutes chacune)
TAILLE_MIN = 9000  # en points de photo : plus petit, la version serait floue
VISIBLE_MIN = 0.30
PART_DE_LA_MEILLEURE = 0.25  # une vue qui montre 4 fois moins de points que la meilleure n'apporte rien
CACHE_AVERTIR = 0.08  # 8 % du tour du meuble touché par un objet placé devant : on prévient
MINUTES_PAR_VERSION = 13
# ce qui n'est pas posé au sol : les photos ne sauraient pas départager les versions → une seule, la meilleure vue
UNE_SEULE_VERSION = ("lampe", "television", "miroir", "tapis", "plante")
GROSSES_PIECES = ("canape", "lit", "table", "rangement", "bibliotheque", "commode", "meuble_tv", "fauteuil", "bureau")
BIEN_VISIBLE = 15000
CACHENT = ("chaise", "fauteuil", "tabouret_haut", "chaise_de_bureau", "canape", "lit", "table", "table_basse", "table_d_appoint",
           "bureau", "table_de_chevet", "commode", "rangement", "bibliotheque", "meuble_tv", "banc", "plante", "lampadaire")
POSES_DESSUS = ("lampe", "television", "miroir", "suspension", "tapis")  # leur support n'est pas un objet qui les cache


def points_vus(o: dict) -> float:
    x0, y0, x1, y1 = o["boite"]
    v = o.get("part_visible")
    return (x1 - x0) * (y1 - y0) * (v if v is not None else 0.0)


def nom_de_reference(photo: str, numero, seul: bool) -> str:
    return f"{photo}-{numero}{'' if seul else '-decor'}.jpg"


def images_de_reference(vues: list[tuple[str, dict]], dossier) -> list[tuple[str, object, bool]]:
    """Les images découpées d'un meuble (outils/atelier/references.py), la meilleure d'abord : [(photo, fichier, seul)]. Un
    meuble seul sur fond blanc avant un rectangle avec du décor, un meuble entier avant un meuble coupé, puis l'ordre des vues."""
    sortie = []
    for rang, (photo, o) in enumerate(vues):
        for seul in (True, False):
            f = dossier / nom_de_reference(photo, o.get("numero"), seul)
            if f.is_file():
                sortie.append(((not seul, not o.get("entier"), rang), (photo, f, seul)))
                break
    return [x for _cle, x in sorted(sortie, key=lambda x: x[0])]


def vues_a_fabriquer(vues: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    """vues : [(photo, objet)], la meilleure d'abord. Rend celles qui méritent une version : le meuble y est entier, son contour
    est lu, il est assez grand. Aucune ne convient : la meilleure seule, comme avant."""
    bonnes = [(n, o) for n, o in vues if o.get("entier") and (o.get("part_visible") or 0) >= VISIBLE_MIN
              and (o["boite"][2] - o["boite"][0]) * (o["boite"][3] - o["boite"][1]) >= TAILLE_MIN]
    plus = max((points_vus(o) for _n, o in vues), default=0.0)
    bonnes = [v for v in bonnes if points_vus(v[1]) >= PART_DE_LA_MEILLEURE * plus]
    if not bonnes:
        return list(vues[:1])
    combien = 1 if bonnes[0][1].get("categorie") in UNE_SEULE_VERSION else VERSIONS_MAX
    return sorted(bonnes, key=lambda v: -points_vus(v[1]))[:combien]


def est_important(vues: list[tuple[str, dict]], choix: dict) -> bool:
    """Le choix de NT (importants.json) d'abord ; sinon la proposition d'Atelya : une grosse pièce, bien visible."""
    for n, o in vues:
        if f"{n}|{o.get('numero')}" in choix:
            return bool(choix[f"{n}|{o.get('numero')}"])
    return vues[0][1].get("categorie") in GROSSES_PIECES and max(points_vus(o) for _n, o in vues) >= BIEN_VISIBLE


def devant(o: dict, autre: dict) -> bool:
    """`autre` est-il devant `o` ? Ce qui est posé plus près de l'appareil descend plus bas sur la photo."""
    return autre.get("sorte") != "tapis" and autre["boite"][3] > o["boite"][3] + 2


def cache_par(o: dict, autres: list[dict]) -> dict | None:
    """L'objet qui cache le plus `o` sur cette photo : {sorte, part du contour touchée}, ou None."""
    import cv2

    if o.get("masque") is None or (o.get("categorie") or o.get("sorte")) in POSES_DESSUS:
        return None
    m = (np.asarray(o["masque"]) > 0).astype(np.uint8)
    tour = (cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & (m == 0)
    pire = None
    for a in autres:
        if a is o or a.get("masque") is None or a.get("sorte") not in CACHENT or not devant(o, a):
            continue
        g = cv2.dilate((np.asarray(a["masque"]) > 0).astype(np.uint8), np.ones((11, 11), np.uint8)) > 0
        part = float((tour & g).sum()) / max(1, int(tour.sum()))
        if part >= CACHE_AVERTIR and (pire is None or part > pire["part"]):
            pire = {"sorte": a.get("sorte"), "part": round(part, 2)}
    return pire
