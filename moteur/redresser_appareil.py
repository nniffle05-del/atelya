"""REDRESSER UN APPAREIL SUR LES MOULURES DE SA PHOTO (26/12/2026).

Pourquoi. La place et l'orientation d'un appareil sont retrouvées par ailleurs (moteur/camera_photo.py), à quelques degrés près : assez pour poser une
fenêtre, pas pour lire une moulure. Une des photos d'app-004 était tournée de 6° : sa corniche, dépliée, penchait de 3 cm d'un bout du mur à l'autre, et la
coupe lue dans son angle était fausse.

Comment. Une moulure est droite d'un bout à l'autre de son mur. Vue de l'appareil, chacune de ses lignes garde donc la même PENTE (sa hauteur au-dessus de
l'appareil, divisée par sa distance), sur toute la longueur. Cela ne dépend ni du profil, ni de la place de l'appareil : seulement de son orientation, et de
la direction du mur, que le plan donne juste. La bonne orientation est donc celle où, le long de TOUS les murs de la photo à la fois, la clarté moyenne de chaque
pente est la plus contrastée : une ligne qui penche s'étale, une ligne droite reste fine. Corniches, plinthes, simple angle du mur et du plafond : tout ce qui
est droit le long d'un mur y sert, sans avoir à savoir ce que c'est.

Repère : celui du plan (x, y, hauteur) ; angles en degrés. Des nombres et une image grise seulement : ni logement ni Blender ici.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import cv2
import numpy as np

from moteur.coupe_moulure import orientation

VERSION = "0.1.0"
FINE = 620.0  # pixels : la focale à laquelle la photo est ramenée (plus fin n'apprend rien : une ligne fait deux ou trois pixels)
LOIN = (8.0, 4.0, 2.0)  # degrés : jusqu'où chercher le cap, le tangage, le roulis
CROIRE, POIDS = (3.0, 2.0, 1.5), 0.25  # degrés : ce dont une fiche est couramment à côté ; ce que pèse cet écart face à la netteté d'un mur
PLUS_NET = 1.10  # en dessous de ce gain, la fiche est gardée telle quelle
LARGE, RANGS = 200, 320  # points le long du mur ; pentes, au plus
BORD = 0.15  # part de la hauteur regardée où une ligne compte de moins en moins
DEPARTS = 5  # les meilleures orientations vues de loin, essayées de près


@dataclass
class Regard:
    """Un morceau de mur vu de l'appareil. `vers` : droit vers ce mur, à l'horizontale (longueur 1) ; `long` : de où à où, le long du mur, à gauche de `vers`,
    en distances à ce mur (0 : juste en face) ; `pentes` : de la plus basse à la plus haute."""

    vers: tuple[float, float]
    long: tuple[float, float]
    pentes: tuple[float, float]


@dataclass
class Redresse:
    cap: float  # de combien tourner l'appareil, en degrés (à ajouter à sa fiche)
    tangage: float
    roulis: float
    gain: float  # la netteté des lignes, après / avant

    @property
    def utile(self) -> bool:
        return self.gain >= PLUS_NET


class _Morceau:
    """Ce morceau de mur sur la photo : toujours le même, quelle que soit l'orientation essayée (elle ne change que la façon dont il est redressé). `ici` :
    l'orientation où l'on en est, qui dit quel morceau de la photo c'est."""

    def __init__(self, r: Regard, cam: np.ndarray, roulis: float, ici):
        self.n = np.array([*r.vers, 0.0])
        self.u = np.array([-self.n[1], self.n[0], 0.0])
        self.s = np.linspace(-0.5, 0.5, LARGE)[None, :] * (r.long[1] - r.long[0])
        haut = r.pentes[1] - r.pentes[0]
        self.q = np.linspace(-0.5, 0.5, int(np.clip(haut * cam[5] / 0.7, 24, RANGS)))[:, None] * haut
        # le pixel de son milieu
        vue, droite, dessus = orientation(cam, roulis, np.array([0, 0, 0, *ici], float))
        p = self.n + self.u * sum(r.long) / 2 + np.array([0, 0, sum(r.pentes) / 2])
        self.milieu = np.array([p @ droite, p @ dessus]) / max(0.05, float(p @ vue))
        # les bords comptent moins : une ligne qui y entre ou en sort ne doit rien changer
        x = np.linspace(0, 1, len(self.q) - 3)
        self.poids = np.clip(np.minimum(x, 1 - x) / BORD, 0, 1)

    def nettete(self, gris: np.ndarray, cam: np.ndarray, vue: np.ndarray, droite: np.ndarray, dessus: np.ndarray) -> float:
        """Le contraste, d'une pente à la suivante, de la clarté moyenne le long du mur, si l'appareil est tourné ainsi (coupe_moulure.orientation)."""
        p = vue + self.milieu[0] * droite + self.milieu[1] * dessus
        en_face = float(p @ self.n)
        if en_face < 0.05:
            return 0.0
        s, q = self.s + float(p @ self.u) / en_face, self.q + p[2] / en_face
        loin, x, y = ((self.n @ a + (self.u @ a) * s + a[2] * q).astype(np.float32) for a in (vue, droite, dessus))
        bon = loin > 0.05
        loin = np.where(bon, loin, 1.0)
        x, y = cam[6] + cam[5] * x / loin, cam[7] - cam[5] * y / loin
        bon &= (x >= 1) & (x < gris.shape[1] - 2) & (y >= 1) & (y < gris.shape[0] - 2)
        clair = cv2.remap(gris, np.where(bon, x, 0).astype(np.float32), np.where(bon, y, 0).astype(np.float32), cv2.INTER_LINEAR)
        # la moyenne de chaque rangée, sans le cinquième le plus sombre ni le plus clair (un meuble, un reflet)
        n = bon.sum(1)
        c = np.sort(np.where(bon, clair, 1e9), axis=1)
        cumul = np.concatenate([np.zeros((len(c), 1)), np.cumsum(np.where(c < 1e8, c, 0), axis=1, dtype=np.float64)], 1)
        de, jusqu, r = n // 5, n - n // 5, np.arange(len(c))
        rang = np.where(n > 0.5 * bon.shape[1], (cumul[r, jusqu] - cumul[r, de]) / np.maximum(1, jusqu - de), np.nan)
        ecarts = np.diff(np.convolve(rang, [0.25, 0.5, 0.25], "valid")) ** 2
        vus = np.isfinite(ecarts)
        return float((ecarts[vus] * self.poids[vus]).sum() / self.poids[vus].sum()) if self.poids[vus].sum() > 0.4 * self.poids.sum() else 0.0


VOISINS = [np.array(v, float) for v in product((-1, 0, 1), repeat=3) if any(v)]  # le cap et le roulis se compensent presque : il faut pouvoir bouger les deux ensemble


def _monter(note, x: np.ndarray, pas: tuple[float, ...]) -> tuple[float, np.ndarray]:
    """(la meilleure note autour de x, là où elle est) : de proche en proche, des grands pas aux petits."""
    vues: dict[tuple, float] = {}  # (d'un pas à l'autre, près de la moitié des voisins sont les mêmes)

    def lue(q: np.ndarray) -> float:
        ou = tuple(np.round(q, 6))
        if ou not in vues:
            vues[ou] = note(q)
        return vues[ou]

    mieux = lue(x)
    for p in pas:
        for _ in range(15):
            essais = [(lue(x + p * v), i) for i, v in enumerate(VOISINS)]
            n, i = max(essais)
            if n <= mieux + 1e-6:
                break
            mieux, x = n, x + p * VOISINS[i]
    return mieux, x


def redresser(gris: np.ndarray, cam, regards: list[Regard], roulis: float = 0.0) -> Redresse:
    """De combien tourner cet appareil pour que tout ce qui est droit le long de ces murs le soit aussi sur la photo."""
    rien = Redresse(0.0, 0.0, 0.0, 1.0)
    if not regards:
        return rien
    k = min(1.0, FINE / cam[5])
    tailles = []  # la photo deux fois plus petite, puis la photo : de quoi chercher loin sans rater une ligne fine
    for e in (k / 2, k):
        image = cv2.resize(gris, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else gris
        tailles.append((image.astype(np.float32), np.array([*cam[:5], cam[5] * e, (cam[6] + 0.5) * e - 0.5, (cam[7] + 0.5) * e - 0.5], float)))

    def croire(x) -> float:
        return POIDS * sum((a / r) ** 2 for a, r in zip(x, CROIRE))

    def regarder(taille: int, ici):
        """Pour cette taille de photo, et ces morceaux de mur : la netteté de chacun, en fonction de l'orientation."""
        image, c = tailles[taille]
        morceaux = [_Morceau(r, c, roulis, ici) for r in regards]

        def nettetes(x) -> np.ndarray:
            tourne = orientation(c, roulis, np.array([0, 0, 0, *x], float))
            return np.array([m.nettete(image, c, *tourne) for m in morceaux])

        return nettetes

    # 1. de loin, un degré à la fois ; chaque mur compte autant que les autres, quel que soit son contraste
    nets = regarder(0, np.zeros(3))
    grille = np.array(list(product(*(np.arange(-q, q + 0.1) for q in LOIN))))
    notes = np.array([nets(x) for x in grille])
    au_mieux = np.maximum(notes.max(0), 1e-9)
    if au_mieux.max() < 1e-6:
        return rien
    total = (notes / au_mieux).sum(1) - np.array([croire(g) for g in grille])
    departs = []
    for i in np.argsort(-total):
        if all(np.abs(grille[i] - d).max() > 1.5 for d in departs):
            departs.append(grille[i])
        if len(departs) == DEPARTS:
            break
    pistes = [x for _, x in sorted((_monter(lambda x: float((nets(x) / au_mieux).sum()) - croire(x), d, (0.5, 0.25)) for d in departs), key=lambda q: -q[0])[:2]]
    # 2. de près : l'appareil presque droit, on sait mieux quel morceau de la photo est ce mur ; on le reprend, et l'on affine
    sorties = []
    for x in pistes:
        for taille, pas in ((0, (1.0, 0.5, 0.25)), (1, (0.25, 0.12, 0.06, 0.03))):
            nets = regarder(taille, x)
            au_mieux = np.maximum(nets(x), 1e-9)
            _, x = _monter(lambda x: float((nets(x) / au_mieux).sum()) - croire(x), x, pas)
        sorties.append(x)
    # le meilleur des deux, et ce qu'il gagne sur la fiche : chacun jugé sur ce qu'il croit être ces murs
    nettetes = [regarder(1, x)(x) for x in (np.zeros(3), *sorties)]
    au_mieux = np.maximum(np.max(nettetes, 0), 1e-9)
    avant, *apres = [float((n / au_mieux).sum()) for n in nettetes]
    i = int(np.argmax([a - croire(x) for a, x in zip(apres, sorties)]))
    return Redresse(*(round(float(v), 3) for v in sorties[i]), gain=apres[i] / max(1e-9, avant))
