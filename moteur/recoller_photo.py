"""LA PHOTO RECOLLÉE SUR LE MEUBLE : choisir la vue et préparer l'image (3/12/2026, semaine en autonomie ; idée retenue avec NT
après l'essai CGTrader : « recoller la vraie photo sur le meuble »).

Pour chaque meuble posé d'après les photos (sa TRACE : les rectangles des photos qui l'ont montré), Atelya choisit la vue où il
est le plus GRAND et le moins CACHÉ : ni coupée par le cadre, ni approchée, et le moins couverte par les rectangles d'autres
objets plus proches de l'appareil. L'image est découpée autour du meuble, la lumière de la photo y est en partie retirée (une
matière doit être « à plat » : la lumière vient du moteur, CLAUDE.md § 0), les petits morceaux cachés par un objet plus proche
sont rebouchés d'après leurs voisins. Le meuble reçoit son champ `photo_vue` ; Blender (moteur/blender/recoller.py) colle
l'image sur ses faces tournées vers l'appareil.

Pas pour : les luminaires (leur couleur sur la photo est leur lumière), les objets plats qui portent déjà leur image (tableau,
miroir, horloge), les lits (la couette, dessinée par Atelya, cache le cadre), les télévisions (reflets), les meubles fabriqués
d'après la photo (ils en ont déjà l'image).
"""
from __future__ import annotations

import base64

import numpy as np

VERSION = "0.3.0"
# SEULEMENT LES MEUBLES RIGIDES EN FORME DE BOÎTE (jugé dans le film le 3/12/2026, tournage jour14, app-001 et app-002) : la
# commode d'app-002 prend enfin sa marqueterie, la penderie et les cubes leurs façades ; mais sur les sièges, les fauteuils, les
# canapés et les tapis l'image tombe sur des faces courbes ou rasantes et laisse des traînées sombres ou pâles : eux gardent la
# couleur repeinte d'après la photo.
RIGIDES = ("commode", "buffet", "placard", "rangement", "caisson", "meuble_tv", "table_de_chevet", "bibliotheque",
           "etagere_cubes", "bureau")
EXCLUS = ("suspension", "lampe", "lampadaire", "applique", "plafonnier", "lustre", "spots", "tableau", "miroir", "horloge",
          "lit", "television", "rideaux", "voilage")
COTE_MIN = 70  # un rectangle de moins de 70 pixels de côté : trop petit pour donner une image utile
CACHE_MAX = 0.15  # au-delà de 15 % du rectangle couvert par des objets plus proches : on ne recolle pas
MARGE = 0.08  # l'image découpée déborde du rectangle de 8 % de chaque côté
COTE_IMAGE = 768  # plus grand côté de l'image recollée
LUMIERE_RETIREE = 0.6  # part des variations LENTES de clarté (ombres portées, dégradé de la fenêtre) retirée de l'image


def recollable(categorie: str) -> bool:
    return categorie in RIGIDES and categorie not in EXCLUS


def _aire(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def part_cachee(boite, devant: list) -> float:
    """Part du rectangle `boite` couverte par les rectangles `devant` (objets plus proches de l'appareil), sur une grille."""
    x0, y0, x1, y1 = boite
    if _aire(boite) <= 0:
        return 1.0
    xs, ys = np.linspace(x0, x1, 40), np.linspace(y0, y1, 40)
    gx, gy = np.meshgrid(xs, ys)
    cache = np.zeros_like(gx, bool)
    for b in devant:
        cache |= (gx >= b[0]) & (gx <= b[2]) & (gy >= b[1]) & (gy <= b[3])
    return float(cache.mean())


def choisir_vue(membres: list[dict], boite_de, tous_les_membres: list[dict]) -> dict | None:
    """La meilleure vue d'un meuble parmi ses `membres` ({photo, numero, distance, coupe, approche}). `boite_de(photo, numero)`
    rend le rectangle ; `tous_les_membres` = les membres de TOUS les meubles (pour savoir ce qui est devant). Rend
    {photo, boite, cache, devant} ou None."""
    meilleure = None
    for mb in membres:
        p, n = mb.get("photo"), mb.get("numero")
        if not isinstance(p, str) or mb.get("coupe") or mb.get("approche"):
            continue
        b = mb.get("boite") or (boite_de(p, n) if isinstance(n, int) else None)
        if not b or min(b[2] - b[0], b[3] - b[1]) < COTE_MIN:
            continue
        dist = float(mb.get("distance") or 0.0)
        devant = []
        for autre in tous_les_membres:
            if autre is mb or autre.get("photo") != p or autre.get("numero") == n:
                continue
            ba = autre.get("boite") or (boite_de(p, autre.get("numero")) if isinstance(autre.get("numero"), int) else None)
            if ba and float(autre.get("distance") or 1e9) < dist:  # tout ce qui n'est pas derrière (chaises d'une table)
                devant.append(ba)
        cache = part_cachee(b, devant)
        if cache > CACHE_MAX:
            continue
        note = _aire(b) * (1.0 - cache) ** 2
        if meilleure is None or note > meilleure["note"]:
            meilleure = {"photo": p, "numero": n, "boite": [float(v) for v in b], "cache": round(cache, 3), "devant": devant,
                         "note": note}
    return meilleure


def _lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def preparer(rgb: np.ndarray, boite, devant: list, cam, masque: np.ndarray | None = None) -> dict:
    """L'image découpée autour de `boite` (RGB 0-255 de la photo entière), la lumière lente en partie retirée, les parties
    cachées rebouchées ; rend le champ `photo_vue` (sans le nom de la photo)."""
    import cv2

    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = boite
    mx, my = MARGE * (x1 - x0), MARGE * (y1 - y0)
    cx0, cy0 = int(max(0, np.floor(x0 - mx))), int(max(0, np.floor(y0 - my)))
    cx1, cy1 = int(min(W, np.ceil(x1 + mx))), int(min(H, np.ceil(y1 + my)))
    img = rgb[cy0:cy1, cx0:cx1].astype(np.float64) / 255.0
    k = min(1.0, COTE_IMAGE / max(img.shape[:2]))
    if k < 1.0:
        img = cv2.resize(img, (max(1, round(img.shape[1] * k)), max(1, round(img.shape[0] * k))), interpolation=cv2.INTER_AREA)
    h, w = img.shape[:2]
    bx = [(x0 - cx0) * k, (y0 - cy0) * k, (x1 - cx0) * k, (y1 - cy0) * k]
    contour = None  # le contour du meuble dans l'image découpée (rendu à Blender : seules les faces qui y tombent sont habillées)
    # LE CONTOUR EXACT (SAM 2, moteur/masques.py) quand il existe : ce qui n'est pas le meuble (mur, parquet, objet devant) est
    # remplacé par la couleur du point du meuble le plus proche, et la forme est calée sur le contour au lieu du rectangle
    if masque is not None:
        mq = masque[cy0:cy1, cx0:cx1].astype(np.uint8)
        if mq.shape[:2] != (h, w):
            mq = cv2.resize(mq, (w, h), interpolation=cv2.INTER_NEAREST)
        mq = cv2.erode(mq, np.ones((3, 3), np.uint8)).astype(bool)
        if mq.sum() > 200:
            ys, xs = np.nonzero(mq)
            bx = [float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)]
            _, etiquettes = cv2.distanceTransformWithLabels((~mq).astype(np.uint8), cv2.DIST_L2, 5,
                                                            labelType=cv2.DIST_LABEL_PIXEL)
            proches = np.zeros(etiquettes.max() + 1, np.int64)
            proches[etiquettes[mq]] = np.flatnonzero(mq.ravel())
            plein = img.reshape(-1, 3)[proches[etiquettes]].reshape(img.shape)
            flou = cv2.GaussianBlur(plein, (0, 0), 2.0)
            img = np.where(mq[..., None], img, flou)
            contour = mq
            devant = []  # le contour exclut déjà ce qui passe devant le meuble
    # les morceaux cachés par un objet plus proche : rebouchés d'après leurs voisins
    trou = np.zeros((h, w), np.uint8)
    for b in devant:
        a0, b0 = int(max(0, (b[0] - cx0) * k)), int(max(0, (b[1] - cy0) * k))
        a1, b1 = int(min(w, (b[2] - cx0) * k)), int(min(h, (b[3] - cy0) * k))
        if a1 > a0 and b1 > b0:
            trou[b0:b1, a0:a1] = 255
    lin = _lin(img)
    if trou.any():
        s8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
        s8 = cv2.inpaint(s8, trou, 5, cv2.INPAINT_TELEA)
        lin = _lin(s8.astype(np.float64) / 255.0)
    # la lumière lente retirée : clarté rapportée à sa moyenne lissée sur un quart de la taille du meuble
    clarte = lin @ np.array([0.2126, 0.7152, 0.0722])
    sigma = max(3.0, 0.25 * min(bx[2] - bx[0], bx[3] - bx[1]))
    lisse = cv2.GaussianBlur(clarte, (0, 0), sigma)
    moyenne = float(np.median(lisse[int(bx[1]):int(bx[3]) + 1, int(bx[0]):int(bx[2]) + 1]))
    gain = np.clip((moyenne / np.maximum(lisse, 1e-4)) ** LUMIERE_RETIREE, 0.6, 1.6)
    sortie = (_srgb(lin * gain[..., None]) * 255).round().astype(np.uint8)
    ok, octets = cv2.imencode(".jpg", cv2.cvtColor(sortie, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    sortie_ = {"image": "data:image/jpeg;base64," + base64.b64encode(octets.tobytes()).decode("ascii"),
               "taille": [w, h], "boite": [round(v, 2) for v in bx],
               "camera": [x, y, z, cap, tangage, f * k, (u0 - cx0) * k, (v0 - cy0) * k]}
    if contour is not None:
        ok, png = cv2.imencode(".png", contour.astype(np.uint8) * 255)
        sortie_["masque"] = "data:image/png;base64," + base64.b64encode(png.tobytes()).decode("ascii")
    return sortie_


def camera_de(fiche_photo: dict) -> list[float]:
    c = fiche_photo["camera"]
    return [c["x"], c["y"], c["z"], c["cap"], c.get("tangage", 0.0), c["f"], c["u0"], c["v0"]]
