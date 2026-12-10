"""LE BÂTI AJUSTÉ À SES PHOTOS (10/12/2026, mission « base » de NT ; chantier 68).

Un élément bâti vu sur plusieurs photos (un volume, un îlot, une cheminée posés d'après la lecture des photos) est placé par la
moyenne de ses vues, et sa taille d'après la plus sûre ; rien ne vérifiait que, vu depuis CHAQUE appareil, il occupe dans
l'image le rectangle que la lecture a dit. app-001 : le volume bleu du séjour (lu sur les photos 01, 02 et 03) était posé
2,34 × 1,28 m trop près des appareils ; sur la photo 03 il remplissait 88 % de l'image au lieu de son bord gauche (16 %), et
bouchait la vue.

La règle : pour un élément bâti vu sur au moins deux photos, on cherche la place (à ±1,2 m) et la taille au sol (de 0,5 à 1,3
fois) qui rendent ses rectangles vus depuis les appareils les plus proches de ceux de la lecture (recouvrement moyen,
« IoU »), sans sortir de sa pièce. L'ajustement n'est gardé que s'il gagne au moins GAIN_MIN de recouvrement moyen et
atteint RECOUVREMENT_MIN : sinon l'élément reste où il était (une lecture ou un appareil faux ne le déplace pas au hasard).
"""
from __future__ import annotations

import numpy as np

DEPLACEMENT_MAX_M = 1.2
ECHELLES = (0.5, 1.3)
GAIN_MIN = 0.15
RECOUVREMENT_MIN = 0.45
ESSAIS = 600


def _recouvrement(a, b) -> float:
    if a is None or b is None:
        return 0.0
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    commun = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    reunion = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - commun
    return commun / reunion if reunion > 0 else 0.0


def accord(meuble: dict, vues: list[tuple]) -> float:
    """Recouvrement moyen entre les rectangles de `meuble` vus depuis chaque appareil et ceux lus sur les photos.
    `vues` : [(cam (8 nombres), largeur, hauteur, boîte lue [x0, y0, x1, y1])]."""
    from moteur import fidelite_photos as fp
    from moteur.note_d_ensemble import rectangle_vu

    points = fp._points_du_meuble(meuble)
    return float(np.mean([_recouvrement(rectangle_vu(points, cam, w, h), boite) for cam, w, h, boite in vues]))


def ajuster(meuble: dict, vues: list[tuple], piece_contour=None, graine: int = 0) -> tuple[dict, float, float]:
    """Le meuble déplacé et retaillé au sol pour s'accorder à ses vues (voir le module) : (meuble, accord avant, accord après).
    Rend le meuble inchangé si l'ajustement ne gagne pas assez."""
    from shapely.geometry import Polygon

    avant = accord(meuble, vues)
    piece = Polygon(piece_contour).buffer(0.02) if piece_contour else None
    x0, y0 = (float(v) for v in meuble["position"][:2])
    l0, p0, h0 = (float(v) for v in meuble["dimensions"])
    face = np.radians(float(meuble.get("face", 0.0)))
    f, t = np.array([np.cos(face), np.sin(face)]), np.array([-np.sin(face), np.cos(face)])

    def candidat(dx, dy, sl, sp):
        return {**meuble, "position": [x0 + dx, y0 + dy], "dimensions": [l0 * sl, p0 * sp, h0]}

    def dans_la_piece(m) -> bool:
        if piece is None:
            return True
        c = np.asarray(m["position"], float)
        l, p = m["dimensions"][0], m["dimensions"][1]
        coins = [c + u * l * t + v * p * f for u, v in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
        return piece.contains(Polygon(coins))

    alea = np.random.default_rng(graine)
    meilleur, note = (0.0, 0.0, 1.0, 1.0), avant
    rayon, echelle = DEPLACEMENT_MAX_M, 0.4
    for k in range(ESSAIS):
        if k % (ESSAIS // 4) == 0 and k:  # de plus en plus près de la meilleure place trouvée
            rayon, echelle = rayon / 2, echelle / 2
        dx, dy, sl, sp = meilleur
        essai = (float(np.clip(dx + alea.uniform(-rayon, rayon), -DEPLACEMENT_MAX_M, DEPLACEMENT_MAX_M)),
                 float(np.clip(dy + alea.uniform(-rayon, rayon), -DEPLACEMENT_MAX_M, DEPLACEMENT_MAX_M)),
                 float(np.clip(sl * np.exp(alea.uniform(-echelle, echelle)), *ECHELLES)),
                 float(np.clip(sp * np.exp(alea.uniform(-echelle, echelle)), *ECHELLES)))
        m = candidat(*essai)
        if not dans_la_piece(m):
            continue
        n = accord(m, vues)
        if n > note:
            meilleur, note = essai, n
    if note < avant + GAIN_MIN or note < RECOUVREMENT_MIN:
        return meuble, avant, avant
    m = candidat(*meilleur)
    m["position"] = [round(float(v), 3) for v in m["position"]]
    m["dimensions"] = [round(float(v), 2) for v in m["dimensions"]]
    return m, avant, note
