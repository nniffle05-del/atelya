"""LE MOTIF QUI SE RÉPÈTE le long d'une moulure, trouvé et relevé sur la photo (26/12/2026).

Décision de NT : « apprendre à Atelya à savoir reproduire tout type de moulures ». Une frise d'oves, de feuilles ou de denticules ne fait que
quelques pixels de haut sur une photo d'appartement, et le grain la mange. Mais elle se répète trente ou soixante fois le long du mur.
Sur la bande redressée (outils/lecture_photos/preparer_moulures.py), on cherche rangée par rangée le PAS qui superpose tous les motifs ; leur
MOYENNE est nette là où un seul est illisible, et plus fine que la photo, chacun tombant un peu à côté des pixels du précédent.

    motifs(clair, large, debout, dessus) → [Motif] : où (de haut en bas de la bande), leur pas, leur image moyenne
    dessin(motif)                        → ce pas en lignes de chiffres (« dessin » d'un motif, moteur/moulures.dessine)

Le dessin suppose que ce qui est CLAIR ressort : dans une pièce, le fond d'un creux reçoit moins de lumière. C'est une proposition, à regarder.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

PAS_POSSIBLES = (0.018, 0.30)  # m : d'un motif au suivant (plus court, la photo ne le montre pas)
REPETES = 5  # fois au moins sur la bande
RANG = 0.005  # m : la hauteur des rangées où l'on cherche
CASES = 12  # parties d'un pas, pour chercher
PHASES = 48  # parties d'un pas, pour l'image moyenne
PART_MIN = 0.30  # de ce qui varie le long d'une rangée, ce que le motif en explique au moins
PART_AU_BORD = 0.12  # … et sur les rangées voisines, une fois son pas connu : il s'y efface dans la moulure
AU_MOINS = 2  # rangées de suite, de même pas
LARGE_OMBRE = 0.12  # m : ce qui change plus lentement le long du mur est la lumière de la pièce
SYMETRIQUE = 0.6  # ressemblance d'un motif à son image dans un miroir : au-delà, on le tient pour symétrique


@dataclass
class Motif:
    haut: float  # m sur la bande, au-dessus de l'angle (négatif : au-dessous)
    bas: float
    pas: float  # m
    part: float  # ce qu'il explique de ce qui varie le long du mur (0 à 1)
    image: np.ndarray = field(repr=False)  # un pas, de gauche à droite et de haut en bas : clarté, écart à celle de la rangée
    fois: float = 0.0  # combien de motifs sur la bande
    vus: list = field(default_factory=list)  # les photos où il se voit


def _phases(s: np.ndarray, pas: float, serre: float, cases: int) -> np.ndarray:
    """La case de chaque place le long du mur ; `serre` : le pas change un peu d'un bout à l'autre (la place de l'appareil est approchée)."""
    q = s + serre * (s - s.mean()) ** 2 / (s[-1] - s[0])
    return ((q / pas) % 1.0 * cases).astype(int) % cases


def _plier(x: np.ndarray, phases: np.ndarray, cases: int) -> tuple[np.ndarray, np.ndarray]:
    """(chaque rangée moyennée par case, le nombre de places dans chaque case)."""
    un = np.zeros((len(phases), cases), np.float32)
    un[np.arange(len(phases)), phases] = 1
    n = un.sum(0)
    return (x @ un) / np.maximum(n, 1), n


def _expliquee(x: np.ndarray, energie: np.ndarray, s: np.ndarray, pas: float, serre: float = 0.0) -> np.ndarray:
    m, n = _plier(x, _phases(s, pas, serre, CASES), CASES)
    return (n * m * m).sum(1) / energie


def _nettoyer(x: np.ndarray, large: float) -> np.ndarray:
    """Ce qui varie le long du mur : sans la lumière de la pièce, ni ce qui dépasse beaucoup (un crochet, un câble, un reflet)."""
    x = x - np.median(x, 1, keepdims=True)
    x = x - cv2.GaussianBlur(x, (0, 0), sigmaX=LARGE_OMBRE * large, sigmaY=1e-3)
    borne = 2.5 * np.percentile(np.abs(x), 80, axis=1, keepdims=True) + 1
    return np.clip(x, -borne, borne)


def motifs(clair: np.ndarray, large: float, debout: float, dessus: float) -> list[Motif]:
    """Les motifs d'une bande redressée. `clair` : ses clartés ; `large`, `debout` : ses pixels par mètre le long du mur et en travers ;
    `dessus` : ce que l'on voit au-dessus de l'angle, en mètres (sa première rangée)."""
    clair = clair.astype(np.float32)
    h = max(1, round(RANG * debout))
    n = clair.shape[0] // h
    s = np.arange(clair.shape[1]) / large
    longueur = clair.shape[1] / large
    if n < AU_MOINS or longueur < REPETES * PAS_POSSIBLES[0]:
        return []
    x = _nettoyer(clair[:n * h].reshape(n, h, -1).mean(1), large)
    energie = np.maximum(1e-6, (x * x).sum(1))
    pas = [PAS_POSSIBLES[0]]
    while pas[-1] < min(PAS_POSSIBLES[1], longueur / REPETES):  # un tiers de case d'écart au bout de la bande, d'un essai au suivant
        pas.append(pas[-1] * (1 + pas[-1] / (3 * longueur)))
    pas = np.array(pas)
    parts = np.stack([_expliquee(x, energie, s, p) for p in pas], 1)  # rangées × pas
    au_plus = np.array([_le_plus_court(parts[i], pas) for i in range(n)])
    fond = np.median(parts, 1)
    bonnes = (parts[np.arange(n), au_plus] > np.maximum(PART_MIN, 4 * fond)) & (energie / x.shape[1] > 0.04)
    sortie, i = [], 0
    while i < n:
        j = i
        while bonnes[i] and j + 1 < n and bonnes[j + 1] and abs(pas[au_plus[j + 1]] / np.median(pas[au_plus[i:j + 1]]) - 1) < 0.03:
            j += 1
        if bonnes[i] and j - i + 1 >= AU_MOINS:
            sortie.append(_relever(clair, x, energie, s, float(np.median(pas[au_plus[i:j + 1]])), (i, j + 1), h, large, debout, dessus))
        i = j + 1
    return [m for m in sortie if m.part > PART_MIN]


def _le_plus_court(parts: np.ndarray, pas: np.ndarray) -> int:
    """Le pas qui explique le mieux ; deux, trois ou quatre motifs de suite l'expliquent aussi bien : on garde le plus court des siens."""
    j = int(np.argmax(parts))
    for m in (5, 4, 3, 2):
        proches = np.nonzero(np.abs(pas * m / pas[j] - 1) < 0.02)[0]
        if len(proches) and parts[proches].max() > 0.8 * parts[j]:
            return int(proches[np.argmax(parts[proches])])
    return j


def _relever(clair, x, energie, s, pas, rangees, h, large, debout, dessus) -> Motif:
    """Le pas affiné sur toute la hauteur du motif, les rangées voisines où il se voit encore, puis son image moyenne à la finesse de la bande."""
    i, j = rangees
    poids = energie[i:j] / energie[i:j].sum()
    essais = {(p, q): float(_expliquee(x[i:j], energie[i:j], s, p, q) @ poids)
              for p in pas * (1 + np.linspace(-0.015, 0.015, 31)) for q in (-0.02, -0.01, 0.0, 0.01, 0.02)}
    p, q = max(essais, key=essais.get)
    encore = _expliquee(x, energie, s, p, q) > PART_AU_BORD
    while i > 0 and encore[i - 1]:
        i -= 1
    while j < len(x) and encore[j]:
        j += 1
    image, n = _plier(_nettoyer(clair[i * h:j * h], large), _phases(s, p, q, PHASES), PHASES)
    flou = [cv2.GaussianBlur(np.tile(k, (1, 3)), (0, 0), 1.2, sigmaY=1e-3)[:, PHASES:2 * PHASES] for k in (image * n, n[None])]  # (une case où peu de
    # motifs tombent prend un peu de ses voisines)
    return Motif(dessus - i * h / debout, dessus - j * h / debout, float(p), essais[p, q], flou[0] / np.maximum(1e-6, flou[1]), float((s[-1] - s[0]) / p))


def reunir(par_photo: dict[str, list[Motif]]) -> list[Motif]:
    """Les motifs d'une même moulure vue sur plusieurs photos : le mieux vu de chaque sorte (même pas à 6 % près, à 6 cm près sur la bande),
    au pas du milieu, et toutes les photos où il se voit."""
    sortie: list[tuple[Motif, list[float]]] = []
    for nom, m in sorted(((nom, m) for nom, ms in par_photo.items() for m in ms), key=lambda e: -e[1].part * math.sqrt(e[1].fois)):
        for deja, pas in sortie:
            if abs(m.pas / deja.pas - 1) < 0.06 and abs(m.haut + m.bas - deja.haut - deja.bas) / 2 < 0.06:
                pas.append(m.pas)
                deja.vus += [nom] if nom not in deja.vus else []
                break
        else:
            m.vus = [nom]
            sortie.append((m, [m.pas]))
    for m, pas in sortie:
        m.pas = float(np.median(pas))
    return [m for m, _ in sortie]


def centrer(image: np.ndarray) -> tuple[np.ndarray, float]:
    """(le motif tourné pour que son axe soit au milieu, sa ressemblance à son image dans un miroir) ; sans axe, il commence à son creux."""
    n = image.shape[1]
    b = image - image.mean(1, keepdims=True)
    norme = max(1e-9, float((b * b).sum()))
    ressemble = [float((b * b[:, (c - np.arange(n)) % n]).sum()) / norme for c in range(n)]  # miroir autour de c / 2 et de (c + n) / 2
    c = int(np.argmax(ressemble))
    colonne = b.mean(0)
    if ressemble[c] < SYMETRIQUE:
        return np.roll(image, -int(np.argmin(colonne)), axis=1), ressemble[c]
    miroir = (b + b[:, (c - np.arange(n)) % n]) / 2 + image.mean(1, keepdims=True)
    axes = [c / 2, (c + n) / 2]
    axe = max(axes, key=lambda a: colonne[(int(a) + np.arange(-n // 8, n // 8 + 1)) % n].mean())  # le plus clair des deux : le milieu du motif
    return np.roll(miroir, n // 2 - int(axe), axis=1), ressemble[c]


def dessin(motif: Motif, colonnes: int = 16) -> list[str]:
    """Un pas du motif en lignes de chiffres, du haut vers le bas : 0 au plus sombre (le fond), 9 au plus clair (ce qui ressort)."""
    image, _ = centrer(motif.image)
    lignes = min(10, max(3, round((motif.haut - motif.bas) / RANG)))
    petit = cv2.resize(image.astype(np.float32), (colonnes, lignes), interpolation=cv2.INTER_AREA)
    bas, haut = np.percentile(petit, (4, 96))
    return ["".join(str(int(c)) for c in rang) for rang in np.clip(np.rint(9 * (petit - bas) / max(1e-6, haut - bas)), 0, 9)]
