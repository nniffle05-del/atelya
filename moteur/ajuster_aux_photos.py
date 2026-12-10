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
# (10/12/2026, essai n46) Les photos qui NE MONTRENT PAS l'élément comptent aussi : déplacé d'après les seules photos qui le
# voient, le volume bleu d'app-001 était venu se poser à 30 cm de l'appareil de la photo 07 (l'entrée), qui ne le montre pas,
# et lui bouchait la vue. Un élément ne peut donc pas se poser là où il couvrirait l'image d'une photo qui ne le montre pas (part
# couverte retirée de l'accord), ni à moins de RECUL_APPAREIL_M d'un appareil (le photographe s'y tenait).
RECUL_APPAREIL_M = 0.4


def _recouvrement(a, b) -> float:
    if a is None or b is None:
        return 0.0
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    commun = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    reunion = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - commun
    return commun / reunion if reunion > 0 else 0.0


def _rectangle_entier(points: np.ndarray, cam, largeur: int, hauteur: int) -> list[float] | None:
    """Le rectangle de l'image où l'on voit le volume, SANS les seuils du juge (note_d_ensemble.rectangle_vu ignore un volume
    surtout hors du cadre) : sur une photo qui ne le montre pas, la moindre bande qui entre dans le cadre est une faute (essai
    n48 : une bande bleue au milieu de la photo de l'entrée)."""
    from moteur.camera_photo import axes

    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    r = np.asarray(points, float) - np.array([x, y, z])
    prof = r @ vue
    devant = prof > 0.15
    if not devant.any():
        return None
    u = u0 + f * (r[devant] @ droite) / prof[devant]
    v = v0 - f * (r[devant] @ haut) / prof[devant]
    c = [max(0.0, float(u.min())), max(0.0, float(v.min())), min(float(largeur), float(u.max())), min(float(hauteur), float(v.max()))]
    return c if c[2] > c[0] and c[3] > c[1] else None


def accord(meuble: dict, vues: list[tuple], absents: list[tuple] = (), murs=None) -> float:
    """Recouvrement moyen entre les rectangles de `meuble` vus depuis chaque appareil et ceux lus sur les photos, moins la part
    de l'image qu'il couvrirait (additionnée) sur les photos qui ne le montrent pas (sauf derrière un mur).
    `vues` : [(cam (8 nombres), largeur, hauteur, boîte lue [x0, y0, x1, y1])] ; `absents` : [(cam, largeur, hauteur)]."""
    from moteur import fidelite_photos as fp
    from moteur.note_d_ensemble import rectangle_vu

    points = fp._points_du_meuble(meuble)
    note = float(np.mean([_recouvrement(rectangle_vu(points, cam, w, h), boite) for cam, w, h, boite in vues])) if vues else 0.0
    couvert = []
    for cam, w, h in absents:
        # (essai n48) point par point, pas son seul centre : le centre du volume bleu d'app-001 était caché par un mur depuis
        # la photo de l'entrée, mais son angle dépassait dans l'ouverture et barrait la vue d'une bande bleue
        vus = points if murs is None else np.array([q for q in points if not fp.cache_par_un_mur(cam[:2], q[:2], murs)])
        r = _rectangle_entier(vus, cam, w, h) if len(vus) else None
        if r is None:
            couvert.append(0.0)
        else:
            couvert.append((r[2] - r[0]) * (r[3] - r[1]) / float(w * h))
    # (essai n47) la SOMME, pas la moyenne : la photo de l'entrée bouchée aux deux tiers ne coûtait que 0,07 une fois divisée
    # par les huit photos qui ne montrent pas le volume
    return note - float(sum(couvert))


def ajuster(meuble: dict, vues: list[tuple], piece_contour=None, graine: int = 0, absents: list[tuple] = (), murs=None) -> tuple[dict, float, float]:
    """Le meuble déplacé et retaillé au sol pour s'accorder à ses vues (voir le module) : (meuble, accord avant, accord après).
    Rend le meuble inchangé si l'ajustement ne gagne pas assez."""
    from shapely.geometry import Polygon

    avant = accord(meuble, vues, absents, murs)
    appareils = [tuple(float(c) for c in v[0][:2]) for v in vues] + [tuple(float(c) for c in a[0][:2]) for a in absents]
    piece = Polygon(piece_contour).buffer(0.02) if piece_contour else None
    x0, y0 = (float(v) for v in meuble["position"][:2])
    l0, p0, h0 = (float(v) for v in meuble["dimensions"])
    face = np.radians(float(meuble.get("face", 0.0)))
    f, t = np.array([np.cos(face), np.sin(face)]), np.array([-np.sin(face), np.cos(face)])

    def candidat(dx, dy, sl, sp):
        return {**meuble, "position": [x0 + dx, y0 + dy], "dimensions": [l0 * sl, p0 * sp, h0]}

    def dans_la_piece(m) -> bool:
        from shapely.geometry import Point

        c = np.asarray(m["position"], float)
        l, p = m["dimensions"][0], m["dimensions"][1]
        coins = Polygon([c + u * l * t + v * p * f for u, v in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))])
        if any(coins.distance(Point(a)) < RECUL_APPAREIL_M for a in appareils):
            return False
        return piece is None or piece.contains(coins)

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
        n = accord(m, vues, absents, murs)
        if n > note:
            meilleur, note = essai, n
    if note < avant + GAIN_MIN or note < RECOUVREMENT_MIN:
        return meuble, avant, avant
    m = candidat(*meilleur)
    m["position"] = [round(float(v), 3) for v in m["position"]]
    m["dimensions"] = [round(float(v), 2) for v in m["dimensions"]]
    return m, avant, note
