"""LA MATIÈRE D'UNE FAÇADE PRÉLEVÉE SUR LA PHOTO (3/12/2026 ; idée de NT : « sachant que ce sont à peu près les mêmes formes,
texturer de la même manière »).

Pour une cuisine, coller la photo entière sur les éléments doublerait joints et poignées (Atelya range les éléments par modules
de 60 cm : ses joints ne tombent jamais sur ceux de la photo). On prélève donc sur la photo un CARRÉ de façade propre (le bois de
chêne, le gris mat, le blanc laqué), sans joint, poignée ni reflet ; la lumière lente de la photo en est retirée ; il est rendu
répétable sans couture et sert de matière à TOUTES les faces de l'élément (portes, côtés), à sa taille réelle. Les portes, les
poignées, les tiroirs et la niche du four restent dessinés par Atelya (moteur/blender/cuisine.py).

    echantillon(rgb, boite, masque, metres_par_px) → {"image": data-URI jpeg, "taille_m": [l, h]} ou None
"""
from __future__ import annotations

import base64

import numpy as np

VERSION = "0.1.0"
COTE_MIN_PX = 40  # un carré propre de moins de 40 pixels ne dit rien du grain
PART_DU_COTE = 0.35  # côté du carré cherché : 35 % du plus petit côté du rectangle
SORTIE_PX = 256
TAILLE_M = (0.12, 0.9)  # taille réelle du carré, bornée


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sans_couture(img: np.ndarray) -> np.ndarray:
    """Rend l'image répétable : elle est fondue avec elle-même décalée d'une demi-taille, le fondu cachant les bords."""
    h, w = img.shape[:2]
    decale = np.roll(np.roll(img, h // 2, 0), w // 2, 1)
    y = np.abs(np.linspace(-1, 1, h))[:, None]
    x = np.abs(np.linspace(-1, 1, w))[None, :]
    poids = np.clip(np.maximum(x, y) * 1.6 - 0.6, 0, 1)[..., None]  # 0 au milieu (image), 1 aux bords (image décalée)
    return img * (1 - poids) + decale * poids


def meilleur_carre(rgb: np.ndarray, boite, masque: np.ndarray | None = None) -> tuple[int, int, int] | None:
    """(x, y, côté) du carré le plus PROPRE du rectangle : entièrement sur le meuble, le moins de bords nets (joints, poignées,
    objets posés) et de points brûlés (reflets)."""
    import cv2

    x0, y0, x1, y1 = (int(round(v)) for v in boite)
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    cote = int(PART_DU_COTE * min(x1 - x0, y1 - y0))
    if cote < COTE_MIN_PX:
        return None
    gris = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gx, gy = cv2.Sobel(gris, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gris, cv2.CV_32F, 0, 1, ksize=3)
    bords = (np.hypot(gx, gy) > 0.35).astype(np.float32)  # un joint, une poignée : un bord franc (le grain du bois est plus doux)
    brule = (gris > 0.94).astype(np.float32)
    dehors = np.ones((H, W), np.float32)
    if masque is not None:
        dehors[cv2.erode(masque.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = 0
    else:
        dehors[y0:y1, x0:x1] = 0
    meilleur, pas = None, max(4, cote // 6)
    for y in range(y0, y1 - cote + 1, pas):
        for x in range(x0, x1 - cote + 1, pas):
            if dehors[y:y + cote, x:x + cote].mean() > 0.01:
                continue
            note = bords[y:y + cote, x:x + cote].mean() + 3.0 * brule[y:y + cote, x:x + cote].mean()
            if meilleur is None or note < meilleur[0]:
                meilleur = (note, x, y)
    if meilleur is None or meilleur[0] > 0.08:  # rien de propre : pas de matière prélevée (la couleur seule, comme avant)
        return None
    return meilleur[1], meilleur[2], cote


def echantillon(rgb: np.ndarray, boite, masque: np.ndarray | None, metres_par_px: float) -> dict | None:
    """Le carré de matière prélevé dans le rectangle `boite` (RGB 0-255), à sa taille réelle (`metres_par_px` : distance du
    meuble à l'appareil divisée par la focale, en pixels)."""
    import cv2

    c = meilleur_carre(rgb, boite, masque)
    if c is None:
        return None
    x, y, cote = c
    img = _lin(rgb[y:y + cote, x:x + cote].astype(np.float64) / 255.0)
    clarte = img @ np.array([0.2126, 0.7152, 0.0722])
    lisse = cv2.GaussianBlur(clarte, (0, 0), cote / 3.0)
    img = img * (float(np.median(lisse)) / np.maximum(lisse, 1e-4))[..., None]  # la lumière lente de la photo retirée
    img = cv2.resize(img, (SORTIE_PX, SORTIE_PX), interpolation=cv2.INTER_AREA)
    sortie = (_srgb(sans_couture(img)) * 255).round().astype(np.uint8)
    ok, octets = cv2.imencode(".jpg", cv2.cvtColor(sortie, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    taille = float(np.clip(cote * metres_par_px, *TAILLE_M))
    return {"image": "data:image/jpeg;base64," + base64.b64encode(octets.tobytes()).decode("ascii"), "taille_m": [round(taille, 3)] * 2}
