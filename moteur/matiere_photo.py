"""LA MATIÈRE D'UNE FAÇADE PRÉLEVÉE SUR LA PHOTO (3/12/2026 ; idée de NT : « sachant que ce sont à peu près les mêmes formes,
texturer de la même manière »).

Pour une cuisine, coller la photo entière sur les éléments doublerait joints et poignées (Atelya range les éléments par modules
de 60 cm : ses joints ne tombent jamais sur ceux de la photo). On prélève donc sur la photo un CARRÉ de façade propre (le bois de
chêne, le gris mat, le blanc laqué), sans joint, poignée ni reflet ; la lumière lente de la photo en est retirée. Il est posé UNE
fois sur chaque face (chaque porte, chaque côté), étiré à sa taille, comme une feuille de placage : répété en petits carreaux, un
nœud ou un reste de bouton faisait des losanges (vu le 3/12/2026 sur app-002 et app-004). Les portes, les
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
GRAIN_MIN = 0.0033  # écart-type du grain fin (clarté 0-1) : en dessous, une façade unie (peinte, laquée) garde sa couleur
BORDS_MAX = 0.003  # part des points du carré sur un bord franc, au plus
ECART_COULEUR_MAX = 45.0  # le carré doit avoir la couleur mesurée du meuble (pas le plan de travail, l'évier, le mur)


def couleur_moyenne(e: dict) -> tuple[float, float, float]:
    """La couleur moyenne (sRGB 0-255) d'un carré prélevé."""
    import cv2

    img = cv2.imdecode(np.frombuffer(base64.b64decode(e["image"].split("base64,", 1)[-1]), np.uint8), cv2.IMREAD_COLOR)
    return tuple(float(v) for v in img.reshape(-1, 3).mean(0)[::-1])


def accorde(e: dict, couleur) -> bool:
    """Le carré prélevé a-t-il la couleur mesurée du meuble (à ECART_COULEUR_MAX près) ? Sans couleur mesurée : oui."""
    if not couleur:
        return True
    return float(np.linalg.norm(np.subtract(couleur_moyenne(e), couleur[:3]))) <= ECART_COULEUR_MAX


TEINTE_ECART_MAX = 9.0  # deux façades d'une même cuisine : même teinte (a, b de CIELAB) à 9 près, quelle que soit leur clarté
TEINTE_MIN = 8.0  # en dessous (blanc, gris), une façade est neutre : elle ne reçoit pas le bois d'une autre


def _teinte(couleur) -> np.ndarray:
    from moteur.reconnaitre_sols import lab

    return lab(np.asarray(couleur[:3], float))[1:]


def partager(meubles: list[dict], sortes) -> list[tuple[dict, dict]]:
    """Les éléments de cuisine (`sortes`) sans matière prélevée reçoivent celle de l'élément prélevé à la teinte la plus proche,
    si leurs teintes s'accordent (TEINTE_ECART_MAX) et que l'élément n'est pas neutre (TEINTE_MIN). Rend [(élément, source)]."""
    sources = [m for m in meubles if m.get("categorie") in sortes and m.get("matiere_photo") and m.get("couleur")]
    sortie = []
    for m in meubles:
        if m.get("categorie") not in sortes or m.get("matiere_photo") or not m.get("couleur") or not sources:
            continue
        t = _teinte(m["couleur"])
        if float(np.hypot(*t)) < TEINTE_MIN:
            continue
        ecart, source = min(((float(np.linalg.norm(t - _teinte(s["couleur"]))), s) for s in sources), key=lambda e: e[0])
        if ecart <= TEINTE_ECART_MAX:
            m["matiere_photo"] = dict(source["matiere_photo"])
            sortie.append((m, source))
    return sortie


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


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
    bords = (np.hypot(gx, gy) > 0.25).astype(np.float32)  # un joint, une poignée : un bord franc (le grain du bois est plus doux)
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
            b = bords[y:y + cote, x:x + cote]
            # un bouton, un bout de joint, l'arête d'un cadre : quelques pixels de bord francs suffisent à refuser le carré (ils
            # seraient étirés sur chaque porte)
            if b.mean() > BORDS_MAX:
                continue
            note = b.mean() + 3.0 * brule[y:y + cote, x:x + cote].mean()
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
    sortie = (_srgb(img) * 255).round().astype(np.uint8)
    # une façade UNIE (peinte, laquée : app-001, app-005) n'a rien à gagner d'une image, seulement des dégradés de lumière à
    # risquer : elle garde sa couleur. Seul un vrai GRAIN (bois, stratifié bois) est prélevé (mesuré le 3/12/2026 sur 9 carrés :
    # bois 0,0038 à 0,0065 ; unis 0,0007 à 0,0027)
    gris = cv2.cvtColor(sortie, cv2.COLOR_RGB2GRAY).astype(np.float64) / 255.0
    if float((gris - cv2.GaussianBlur(gris, (0, 0), 3)).std()) < GRAIN_MIN:
        return None
    ok, octets = cv2.imencode(".jpg", cv2.cvtColor(sortie, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    taille = float(np.clip(cote * metres_par_px, *TAILLE_M))
    return {"image": "data:image/jpeg;base64," + base64.b64encode(octets.tobytes()).decode("ascii"), "taille_m": [round(taille, 3)] * 2}
