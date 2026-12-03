"""LE FILIGRANE DE L'AGENCE, repéré sur les photos d'une annonce (3/12/2026, semaine en autonomie).

Pourquoi : la photo recollée sur un meuble imprimait le logo de l'agence sur le tissu (canapé bleu d'app-004 : « Junot » écrit
en blanc sur l'assise, dans le film). Toute image tirée d'une photo du client (photo recollée, matière prélevée) doit d'abord
en être lavée.

Comment : un filigrane est AU MÊME ENDROIT sur toutes les photos d'une annonce, alors que ce qu'elles montrent change. On
calcule, pour chaque photo, l'écart de chaque point à la moyenne de son voisinage (rapporté à la photo, pour qu'une photo très
contrastée ne pèse pas plus qu'une autre) : un trait de filigrane, blanc et translucide, est PLUS CLAIR que ses voisins sur la
plupart des photos ; la MÉDIANE des photos y reste nette et s'annule partout ailleurs (essayé d'abord : la force des contours,
sans leur sens ; elle ne voyait que la moitié des traits fins du logo d'app-004). Les photos d'une même annonce n'ont pas toujours la même hauteur (app-004 : 770 à 805
pixels) : le gabarit est fait sur la partie centrale commune, puis chaque photo y est recalée par le décalage où ses propres
contours tombent le mieux sur le gabarit.

Limites : il faut au moins CINQ photos de même largeur ; un filigrane différent sur chaque photo n'est pas vu ; seuls ses
contours sont repérés (les traits fins d'un logo, les lettres), pas un grand aplat translucide.
"""
from __future__ import annotations

import numpy as np

VERSION = "0.1.0"
PHOTOS_MIN = 5
SEUIL = 0.6  # médiane des écarts (en écarts types de la photo) au-delà de laquelle un point est du filigrane
FLOU = 2.5  # rayon du voisinage (pixels)
MORCEAU_MIN = 40  # un morceau de moins de 40 pixels : du bruit
FERMER = 9  # les traits épais d'un logo : seuls leurs bords sortent ; l'intérieur est rebouché (fermeture de 9 pixels)
PART_MIN = 0.0005  # moins de 0,05 % de l'image : pas de filigrane
DECALAGE_MAX = 80  # au plus 80 pixels de décalage essayés entre deux photos
ELARGIR = 3  # le masque est élargi de 3 pixels (le halo du filigrane, la compression de la photo)


def _ecarts(image: np.ndarray) -> np.ndarray:
    import cv2

    gris = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    y = gris.astype(np.float32) / 255.0
    h = y - cv2.GaussianBlur(y, (0, 0), FLOU)
    return h / (float(np.std(h)) + 1e-6)


def reperer(images: list[np.ndarray]) -> list[np.ndarray | None]:
    """Pour chaque photo (BGR ou RGB, l'ordre des couleurs est indifférent) : le masque du filigrane (booléens, taille de la
    photo), ou None. Rend une liste de None quand aucun filigrane commun n'est trouvé."""
    import cv2

    rien = [None] * len(images)
    if len(images) < PHOTOS_MIN:
        return rien
    largeur = min(im.shape[1] for im in images)
    hauteur = min(im.shape[0] for im in images)
    retenues = [i for i, im in enumerate(images) if im.shape[1] - largeur <= DECALAGE_MAX and im.shape[0] - hauteur <= DECALAGE_MAX]
    if len(retenues) < PHOTOS_MIN:
        return rien
    contours = {i: _ecarts(images[i]) for i in retenues}

    def centre(g):
        y0, x0 = (g.shape[0] - hauteur) // 2, (g.shape[1] - largeur) // 2
        return g[y0:y0 + hauteur, x0:x0 + largeur]

    mediane = np.median(np.stack([centre(contours[i]) for i in retenues]), axis=0)
    gabarit = np.abs(mediane) > SEUIL
    n, etiquettes, stats, _ = cv2.connectedComponentsWithStats(gabarit.astype(np.uint8), connectivity=8)
    garder = np.zeros(n, bool)
    garder[1:] = stats[1:, cv2.CC_STAT_AREA] >= MORCEAU_MIN
    gabarit = garder[etiquettes]
    if gabarit.mean() < PART_MIN:
        return rien
    signe = np.where(gabarit, np.sign(mediane), 0.0).astype(np.float32)
    gabarit = cv2.morphologyEx(gabarit.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((FERMER, FERMER), np.uint8)) > 0
    gabarit = cv2.dilate(gabarit.astype(np.uint8), np.ones((2 * ELARGIR + 1, 2 * ELARGIR + 1), np.uint8)) > 0
    sortie: list[np.ndarray | None] = list(rien)
    for i in retenues:
        g = contours[i]
        meilleur, place = -np.inf, (0, 0)
        pas_y, pas_x = max(1, (g.shape[0] - hauteur) // 20), max(1, (g.shape[1] - largeur) // 20)
        for dy in range(0, g.shape[0] - hauteur + 1, pas_y):
            for dx in range(0, g.shape[1] - largeur + 1, pas_x):
                note = float((g[dy:dy + hauteur, dx:dx + largeur] * signe).sum())
                if note > meilleur:
                    meilleur, place = note, (dy, dx)
        masque = np.zeros(g.shape, bool)
        masque[place[0]:place[0] + hauteur, place[1]:place[1] + largeur] = gabarit
        sortie[i] = masque
    return sortie


def effacer(image: np.ndarray, masque: np.ndarray | None) -> np.ndarray:
    """L'image (uint8, 3 couleurs) sans son filigrane : les points du masque rebouchés d'après leurs voisins."""
    import cv2

    if masque is None or not masque.any():
        return image
    return cv2.inpaint(np.ascontiguousarray(image), masque.astype(np.uint8) * 255, 4, cv2.INPAINT_TELEA)


def des_photos(dossier, modele: str, noms: list[str]) -> dict[str, np.ndarray]:
    """Les masques des filigranes de TOUTES les photos d'une annonce (`dossier`, fichiers `modele`.format(nom=…)) : rend
    {nom: masque} pour les seules photos où un filigrane est repéré."""
    from pathlib import Path

    from moteur.images import lire_image

    images, gardes = [], []
    for nom in noms:
        f = Path(dossier) / modele.format(nom=nom)
        if f.is_file():
            images.append(lire_image(f))
            gardes.append(nom)
    return {nom: m for nom, m in zip(gardes, reperer(images)) if m is not None}
