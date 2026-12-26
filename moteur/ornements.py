"""LES ORNEMENTS : les pièces de staff posées seules, sur un mur ou au plafond (26/12/2026, chantier « portes et moulures »).

Pourquoi. Une coquille au-dessus d'une porte, un feuillage dans chaque angle du plafond, une guirlande entre deux pilastres : rien ne se
répète le long d'un chemin, un profil n'y suffit pas (moteur/moulures.py). Un ornement est un RELIEF : une hauteur (0 : au nu du mur, 1 : tout
son relief) pour chaque point d'un rectangle, x de gauche à droite, y de bas en haut (0 à 1). Les plus courants en France sont calculés ici ;
celui qui n'y est pas se DESSINE d'après la photo, en lignes de chiffres, comme un motif (moulures.dessine).

    ornement(genre, largeur, hauteur, relief) → ses faces, posées à plat : u de 0 à largeur, v de 0 à hauteur, w vers celui qui regarde
"""
from __future__ import annotations

import math

from moteur.forme_portes import Face
from moteur.moulures import ENFONCE, GRAIN, _nappe, _rond, dessine

VERSION = "0.1.0"
POINTS = (24, 110)  # combien de points au moins et au plus le long d'un côté


def _petale(x: float, y: float, pied: tuple[float, float], angle: float, longueur: float, large: float, ventre: float = 0.42) -> float:
    """Une feuille qui part de `pied` vers `angle` (0 : le haut ; en radians, positif vers la droite) : bombée, sa nervure en creux.
    `ventre` : là où elle est la plus large, en part de sa longueur."""
    dx, dy = x - pied[0], y - pied[1]
    q, travers = (dx * math.sin(angle) + dy * math.cos(angle)) / longueur, dx * math.cos(angle) - dy * math.sin(angle)
    if not 0 < q < 1:
        return 0.0
    bord = large * math.sin(math.pi * q ** (math.log(0.5) / math.log(ventre))) ** 0.75
    if abs(travers) >= bord:
        return 0.0
    dos = _rond(travers / bord) ** 0.8 * (0.50 + 0.50 * math.sin(math.pi * (0.12 + 0.62 * q)))
    return dos * (1 - 0.22 * _rond(travers / bord / 0.20) * min(1.0, 4 * (1 - q)))


FOND_DES_VOLUTES = 0.55  # la hauteur du creux entre deux tours, en part de celle de la tige


def _volute(x: float, y: float, centre: tuple[float, float], rayon: float, sens: int, depart: float = 0.0, tours: float = 1.6) -> float:
    """Une tige qui s'enroule jusqu'à son œil. `sens` : +1 vers la gauche, −1 vers la droite ; `depart` : l'angle où elle arrive. Entre deux tours le creux ne
    descend qu'à mi-hauteur : jusqu'au mur, il serait plus profond que large, et noir (il ne se moule pas dans du plâtre)."""
    dx, dy = (x - centre[0]) / rayon, (y - centre[1]) / rayon
    r = math.hypot(dx, dy)
    if r >= 1.06:
        return 0.0
    phase = r * tours - sens * (math.atan2(dy, dx) - depart) / (2 * math.pi)
    ecart, tour_dehors = abs(phase - round(phase)) / tours, r + (math.ceil(phase) - phase) / tours
    tige = _rond(ecart / (0.10 + 0.08 * r)) * (0.65 + 0.35 * r) if r < 1.0 else 0.0
    return max(tige, _rond(r / 0.24), FOND_DES_VOLUTES * (0.65 + 0.35 * r) if tour_dehors < 1.0 else 0.0)


def _coquille(x: float, y: float) -> float:
    """La coquille Saint-Jacques : ses côtes en éventail, son bord en festons, ses deux enroulements au talon."""
    dx, dy = (x - 0.5) / 0.5, (y - 0.12) / 0.87
    r, a = math.hypot(dx, dy), math.atan2(dx, dy)
    sortie = max(_volute(x, y, (0.5 - 0.17, 0.11), 0.11, 1, math.pi / 2), _volute(x, y, (0.5 + 0.17, 0.11), 0.11, -1, math.pi / 2)) * 0.8
    ouvert = 1.42
    if abs(a) < ouvert and r > 0:
        cote = _rond((((a + ouvert) / (2 * ouvert) * 9) % 1.0 - 0.5) / 0.5)
        bord = 0.90 + 0.09 * cote
        if r < bord:
            q = r / bord
            sortie = max(sortie, (0.40 + 0.60 * cote * math.sin(math.pi / 2 * q)) * (0.45 + 0.55 * math.sin(math.pi * (0.10 + 0.50 * q))) * min(1.0, (1 - q) / 0.05))
    return max(sortie, 0.9 * _rond(math.hypot((x - 0.5) / 0.10, (y - 0.12) / 0.09)))


def _palmette(x: float, y: float) -> float:
    """Sept feuilles en éventail, larges vers leur bout, celle du milieu la plus longue, sur deux enroulements."""
    sortie = max(_volute(x, y, (0.29, 0.125), 0.12, 1, math.pi / 2), _volute(x, y, (0.71, 0.125), 0.12, -1, math.pi / 2)) * 0.85
    for k in range(-3, 4):
        sortie = max(sortie, _petale(x, y, (0.5 + 0.02 * k, 0.17), 0.40 * k, 0.81 - 0.130 * abs(k), 0.088 - 0.006 * abs(k), 0.66))
    return max(sortie, _rond(math.hypot((x - 0.5) / 0.10, (y - 0.15) / 0.09)))


def _fleur(x: float, y: float) -> float:
    """La fleur à huit pétales, un second rang entre les premiers, son cœur en bouton."""
    sortie = 0.0
    for k in range(8):
        a = math.pi / 4 * k
        sortie = max(sortie, _petale(x, y, (0.5, 0.5), a, 0.49, 0.125), 0.55 * _petale(x, y, (0.5, 0.5), a + math.pi / 8, 0.46, 0.10))
    r = math.hypot(x - 0.5, y - 0.5)
    return max(sortie, _rond(r / 0.13), 0.0)


def _medaillon(x: float, y: float) -> float:
    """Le médaillon : une baguette, un rang de perles, et son champ doucement bombé (rond ou ovale selon sa largeur)."""
    dx, dy = (x - 0.5) / 0.5, (y - 0.5) / 0.5
    r, a = math.hypot(dx, dy), math.atan2(dy, dx)
    perle = _rond(math.hypot((r - 0.76) / 0.045, ((a / (2 * math.pi) * 36) % 1.0 - 0.5) / 0.40))
    return max(_rond((r - 0.90) / 0.095), 0.62 * perle, 0.20 + 0.16 * _rond(r / 0.66) if r < 0.66 else 0.12 if r < 0.90 else 0.0)


def _guirlande(x: float, y: float) -> float:
    """La guirlande de fruits et de feuilles, pendue à deux nœuds, ses deux chutes (dessinée dans un rectangle de 1 × 0,45)."""
    y *= 0.45
    sortie = 0.0
    for k in range(-6, 7):  # les fruits, plus gros au milieu ; entre eux, des feuilles qui en sortent des deux côtés
        t = k / 6.6
        px, py = 0.5 + 0.40 * t, 0.10 + 0.28 * abs(t) ** 2.1
        if abs(x - px) > 0.16 or abs(y - py) > 0.16:
            continue
        gros = (0.050 if k % 2 == 0 else 0.038) * (1 - 0.35 * t * t)
        pente = math.atan(1.47 * abs(t) ** 1.1) * (1 if t > 0 else -1)
        for cote in (-1, 1):
            for vers in (0.55, -0.55):
                sortie = max(sortie, 0.72 * _petale(x, y, (px, py), cote * (math.pi / 2 + vers) - pente, 0.105 * (1 - 0.25 * t * t), 0.024))
        sortie = max(sortie, (1.0 if k % 2 == 0 else 0.88) * _rond(math.hypot(x - px, y - py) / gros))
    for ox in (0.085, 0.915):
        for angle in (-1.25, 1.25, -0.35, 0.35):
            sortie = max(sortie, 0.8 * _petale(x, y, (ox, 0.385), angle, 0.075 if abs(angle) > 1 else 0.06, 0.022))
        for k in range(4):  # la chute : des feuilles l'une sous l'autre, de plus en plus petites
            sortie = max(sortie, 0.85 * _petale(x, y, (ox, 0.365 - 0.062 * k), math.pi, 0.088 - 0.008 * k, 0.027 - 0.003 * k, 0.55))
        sortie = max(sortie, _rond(math.hypot(x - ox, y - 0.385) / 0.032))
    return sortie


def _feuillage_d_angle(x: float, y: float) -> float:
    """Le feuillage d'un angle de plafond : son coin en bas à gauche, une feuille sur la diagonale, une tige enroulée le long de chaque mur."""
    a, b = max(x, y), min(x, y)  # (les deux côtés de la diagonale sont pareils)
    sortie = 0.0
    if a <= 0.80:  # la tige, qui ondule d'une volute à l'autre
        sortie = 0.75 * _rond((b - 0.10 - 0.055 * math.sin(2 * math.pi * (a - 0.12) / 0.62)) / 0.026) if a > 0.10 else 0.0
    sortie = max(sortie, 0.95 * _volute(a, b, (0.46, 0.21), 0.125, -1, -math.pi / 2), 0.85 * _volute(a, b, (0.76, 0.13), 0.095, 1, math.pi))
    for pied, angle, longueur, large in (((0.30, 0.13), 0.25, 0.20, 0.045), ((0.58, 0.12), 0.55, 0.19, 0.040), ((0.84, 0.10), 1.45, 0.155, 0.036),
                                         ((0.36, 0.09), 2.3, 0.12, 0.030), ((0.62, 0.08), 1.9, 0.12, 0.030)):
        sortie = max(sortie, 0.8 * _petale(a, b, pied, angle, longueur, large))
    for angle, longueur, large in ((math.pi / 4, 0.62, 0.085), (math.pi / 4 - 0.42, 0.40, 0.055), (math.pi / 4 + 0.42, 0.40, 0.055)):
        sortie = max(sortie, _petale(x, y, (0.06, 0.06), angle, longueur, large))
    return max(sortie, _rond(math.hypot(x - 0.10, y - 0.10) / 0.075))


ORNEMENTS = {  # sa hauteur ordinaire, en part de sa largeur, et son relief, en part de son plus petit côté
    "coquille": (_coquille, 0.95, 0.16),
    "palmette": (_palmette, 1.05, 0.12),
    "fleur": (_fleur, 1.0, 0.16),
    "medaillon": (_medaillon, 1.25, 0.07),
    "guirlande": (_guirlande, 0.45, 0.16),
    "feuillage_d_angle": (_feuillage_d_angle, 1.0, 0.05),
}


def taille(genre, largeur: float, hauteur: float | None = None, relief: float | None = None) -> tuple[float, float, float]:
    """(largeur, hauteur, relief) d'un ornement, ce qui n'est pas dit pris à sa sorte (un dessin : la forme de sa grille)."""
    forme, creux = (ORNEMENTS[genre][1:] if isinstance(genre, str) else (len(genre) / len(genre[0]), 0.10))
    hauteur = hauteur or forme * largeur
    return largeur, hauteur, relief or creux * min(largeur, hauteur)


def ornement(genre, largeur: float, hauteur: float | None = None, relief: float | None = None) -> list[Face]:
    """Les faces d'un ornement (son nom, ou son dessin en lignes de chiffres), sans celles qui restent au nu du mur."""
    largeur, hauteur, relief = taille(genre, largeur, hauteur, relief)
    if isinstance(genre, str):
        hauteur_de = ORNEMENTS[genre][0]
    else:
        motif = dessine([f"0{ligne}0" for ligne in genre])[0]  # (un dessin de motif se répète : une marge le sépare de lui-même)
        hauteur_de = motif
    n, m = (min(POINTS[1], max(POINTS[0], round(cote / GRAIN))) for cote in (largeur, hauteur))
    h = [[min(1.0, max(0.0, hauteur_de(i / n, j / m))) for j in range(m + 1)] for i in range(n + 1)]
    return _nappe([[(largeur * i / n, hauteur * j / m, h[i][j] * relief - ENFONCE) for j in range(m + 1)] for i in range(n + 1)], h)


__all__ = ["ORNEMENTS", "ornement", "taille"]
