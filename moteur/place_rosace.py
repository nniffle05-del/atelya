"""D'OÙ CHAQUE PHOTO REGARDE UNE ROSACE, ET COMBIEN DE FOIS SON DESSIN SE RÉPÈTE (26/12/2026).

Le relief d'une rosace ne se prend sur les photos (moteur/relief_photo.py) que si l'on sait à un pixel près d'où elles la regardent. Le calage des photos sur le plan ne le dit
pas aussi bien : dans un vrai logement, il met la même rosace jusqu'à trente centimètres plus loin d'une photo à l'autre. La rosace sert donc de mire à elle-même :

1. SON BORD : au-delà, le plafond est lisse.
2. SES ANNEAUX : vues de la bonne place, toutes ses arêtes sont des cercles autour du même axe, chacun à sa profondeur. Leur contraste, lui, change lentement autour du
   centre : l'arête claire du côté de la fenêtre est sombre de l'autre. On cherche UN profil pour toutes les photos, et pour chacune six nombres (Photo.tourner).
3. SON DESSIN : il se répète un nombre ENTIER de fois, et il ne se répète exactement que vu de sa vraie place. C'est ce qui donne ce nombre et les derniers pixels.

Aucun modèle de rosace n'est supposé connu.

    placer(photos, hsp) → Place : les photos remises en place (la rosace à l'origine), son rayon, son profil moyen, son nombre de répétitions
    lire(photos, hsp)   → Lecture : tout, des photos au relief ; une photo qui ne va pas avec les autres est écartée
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from moteur.relief_photo import MAILLES, Photo, Relief, plafond_nu, relever

RAYON_MAX = 0.75  # m
AUTOUR = 0.8  # m : ce que l'on regarde autour du luminaire
PAS = 0.0025  # m : d'un anneau à l'autre
PROFONDEURS = np.arange(0, 0.0801, 0.002)  # m : de combien un anneau peut descendre
ELEVATIONS = (-4.0, -2.0, 0.0, 2.0, 4.0)  # degrés : de combien le calage de la photo peut se tromper
JEU, CRAN = 0.04, 0.004  # m : la place du centre, une fois le bord trouvé
TOURNE = 120  # points d'un tour, pour les anneaux
CHER = 0.6  # ce que coûte un anneau plus bas ou plus haut que son voisin, par centimètre (1 : une arête franche)
FRANC = 0.15  # une arête plus faible ne compte pas
BORD = 0.008  # m : de combien l'arête la plus large est sous le plafond (les anneaux ne disent que leurs différences)
MARGE = 0.024  # m : de cette arête au nu du plafond
# ce qu'une photo coûte à bouger : les deux pixels, le logarithme de l'échelle, l'élévation, le roulis, l'azimut
ORDINAIRE = np.array([3.0, 3.0, 0.05, 3.0, 1.5, np.inf])
LIMITES = np.array([9.0, 9.0, 0.14, 8.0, 4.0, 0.0])
ANGLES = 384  # points d'un tour, pour le dessin
NOMBRES = np.arange(5, 61)  # combien de fois un dessin peut se répéter
REPETE = 0.2  # ce que la répétition doit expliquer, au moins, une fois ôté ce qu'explique le hasard
NOEUDS = 0.02  # m : le profil se corrige par ces points


@dataclass
class Place:
    photos: list[Photo]  # remises en place : le centre de la rosace est à l'origine
    rayon: float  # m, au nu du plafond
    rayons: np.ndarray = field(repr=False)
    profondeurs: np.ndarray = field(repr=False)  # de combien la rosace descend en moyenne à chacun de ces rayons
    nombre: int = 1  # de répétitions (1 : le dessin ne se répète pas, ou on ne le voit pas)
    part: float = 0.0  # ce que la répétition explique du dessin, le hasard ôté
    accords: list[float] = field(default_factory=list)  # de chaque photo avec les autres : ses anneaux, 1 = aussi nets que la moyenne

    def profil(self, r: float) -> float:
        return float(np.interp(r, self.rayons, self.profondeurs))


def _visible(photo: Photo, marge: int = 1) -> np.ndarray:
    vu = np.ones(photo.gris.shape, np.uint8)
    if photo.cache is not None:
        vu[photo.cache] = 0
    vu[:2], vu[-2:], vu[:, :2], vu[:, -2:] = 0, 0, 0, 0
    return cv2.erode(vu, np.ones((2 * marge + 1, 2 * marge + 1), np.uint8))


def _recentrer(photo: Photo, centre) -> Photo:
    return Photo(photo.gris, photo.coin, [photo.appareil[0] - centre[0], photo.appareil[1] - centre[1], *photo.appareil[2:]], photo.roulis, photo.cache)


def _grille(photo: Photo, hsp: float, demi: float, k: float) -> tuple[np.ndarray, ...]:
    """(x, y du plafond autour de l'origine, le pixel de la photo qui le montre)."""
    q = np.arange(int(2 * demi * k)) / k - demi
    x, y = np.meshgrid(q, -q)
    u, v = photo.projeter(x, y, np.full(x.shape, hsp))
    return x, y, u.astype(np.float32), v.astype(np.float32)


# 1. LE BORD

def bord(photo: Photo, hsp: float) -> tuple[np.ndarray, float]:
    """(le centre, le rayon) de ce qui n'est pas lisse au plafond autour de l'origine : à deux ou trois centimètres près."""
    vu, clair = _visible(photo).astype(np.float32), np.log(np.maximum(photo.gris, 1)).astype(np.float32)
    flou = cv2.GaussianBlur(clair * vu, (0, 0), 0.7) / np.maximum(cv2.GaussianBlur(vu, (0, 0), 0.7), 1e-3)
    pente = np.hypot(cv2.Sobel(flou, cv2.CV_32F, 1, 0), cv2.Sobel(flou, cv2.CV_32F, 0, 1)) / 8
    x, y, u, v = _grille(photo, hsp, AUTOUR, 250.0)
    pente = cv2.remap(pente, u, v, cv2.INTER_LINEAR, borderValue=0)
    ici = cv2.remap(_visible(photo, 2).astype(np.float32), u, v, cv2.INTER_LINEAR, borderValue=0) > 0.99
    if ici.sum() < 400:
        raise ValueError("on ne voit pas le plafond autour du luminaire")
    bruit = float(np.median(pente[ici & (pente < 3 * np.median(pente[ici]))]))
    vif = ici & (pente > max(5 * bruit, 0.12 * float(np.percentile(pente[ici], 98))))
    n, quel, tailles, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(vif.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
    if n < 2:
        raise ValueError("on ne voit pas de rosace autour du luminaire")
    m = quel == 1 + int(tailles[1:, 4].argmax())
    x, y = x[m & vif], y[m & vif]
    a, b = np.percentile(x, [1, 99]), np.percentile(y, [1, 99])
    c, r = np.array([a.mean(), b.mean()]), 0.25 * (np.ptp(a) + np.ptp(b))
    for _ in range(12):  # dans chaque direction, le point le plus loin ; un cercle à travers eux, les aberrants comptés à peine
        d, quoi = np.hypot(x - c[0], y - c[1]), (np.arctan2(y - c[1], x - c[0]) % (2 * np.pi) * 90 / np.pi).astype(int) % 180
        loin = np.zeros(180)
        np.maximum.at(loin, quoi, np.where(d < 1.12 * r + 0.02, d, 0))
        bon = loin > 0.5 * r
        angle = (np.nonzero(bon)[0] + 0.5) * np.pi / 90
        p = c + loin[bon, None] * np.stack([np.cos(angle), np.sin(angle)], -1)
        poids = np.ones(len(p))
        for _ in range(8):
            s = np.linalg.lstsq(np.hstack([2 * p, np.ones((len(p), 1))]) * poids[:, None], (p ** 2).sum(1) * poids, rcond=None)[0]
            neuf = math.sqrt(max(1e-6, s[2] + s[:2] @ s[:2]))
            poids = 1 / (1 + ((np.hypot(*(p - s[:2]).T) - neuf) / 0.008) ** 2)
        fini, c, r = np.hypot(*(s[:2] - c)) + abs(neuf - r) < 1e-3, s[:2], neuf
        if fini:
            break
    return c, min(r, RAYON_MAX)


# 2. LES ANNEAUX

_A = 2 * np.pi * np.arange(TOURNE) / TOURNE
_LENT = np.stack([np.ones(TOURNE)] + [f(k * _A) for k in (1, 2) for f in (np.cos, np.sin)])  # ce que la lumière de la pièce peut faire du contraste d'une arête
_LENTS = np.einsum("at,bt->abt", _LENT, _LENT).reshape(25, TOURNE)


def _cercles(dehors: np.ndarray, dedans: np.ndarray, vu: np.ndarray) -> np.ndarray:
    """Pour chaque rangée (la clarté lue tout autour, juste dehors et juste dedans) : l'énergie de l'arête, si c'est un cercle."""
    d = (dehors - dedans) * vu
    m = (vu @ _LENTS.T).reshape(-1, 5, 5) + np.eye(5) * 0.08 * TOURNE
    b = d @ _LENT.T
    return np.maximum((b * np.linalg.solve(m, b[..., None])[..., 0]).sum(1), 0) * (vu.mean(1) > 0.3)


class _Anneaux:
    """Les arêtes circulaires d'une photo, son appareil changé de q (Photo.tourner)."""

    def __init__(self, photo: Photo, hsp: float):
        self.photo, self.hsp, self.norme = photo, hsp, 1.0
        self.clair = np.log(np.maximum(cv2.GaussianBlur(photo.gris, (0, 0), 0.6), 2)).astype(np.float32)
        self.vu = _visible(photo).astype(np.float32)

    def forces(self, q, r: np.ndarray, w: np.ndarray) -> np.ndarray:
        """La force de l'arête à chaque rayon r et profondeur w (1 : une arête franche de cette photo)."""
        p = self.photo.tourner((0.0, 0.0), self.hsp, q)
        r, w = np.broadcast_arrays(r, w)
        a, b, lus = r.ravel()[:, None], w.ravel()[:, None], []
        for d in (PAS / 2, -PAS / 2):
            u, v = (t.astype(np.float32) for t in p.projeter((a + d) * np.cos(_A), (a + d) * np.sin(_A), self.hsp - b))
            lus.append((cv2.remap(self.clair, u, v, cv2.INTER_LINEAR, borderValue=0), cv2.remap(self.vu, u, v, cv2.INTER_NEAREST, borderValue=0)))
        e = _cercles(lus[0][0], lus[1][0], lus[0][1] * lus[1][1]) * a[:, 0]
        return np.minimum(np.sqrt(e) / self.norme, 1.6).reshape(r.shape)


class _Recherche:
    """La même chose, calculée d'avance pour toutes les places possibles du centre et cinq élévations : pour trouver sans savoir d'où partir."""

    def __init__(self, photo: Photo, hsp: float):
        self.hsp = hsp
        centre, self.rayon = bord(photo, hsp)
        self.photo, self.cas = _recentrer(photo, centre), []
        self.rayons, self.travers = np.arange(0.04, 1.15 * self.rayon, PAS), np.arange(-JEU, JEU + 1e-6, CRAN)
        for degres in ELEVATIONS:
            p = self.photo.tourner((0.0, 0.0), hsp, (0, 0, 0, degres, 0, 0))
            loin, dessous = -np.array(p.appareil[:2]), hsp - p.appareil[2]
            par_metre = float(np.hypot(*loin)) / dessous  # un anneau d'un mètre plus bas paraît, à plat sur le plafond, plus loin de l'appareil d'autant
            e = loin / np.hypot(*loin) if par_metre > 0.05 else np.array([1.0, 0.0])
            vers = np.arange(-JEU, JEU + PROFONDEURS[-1] * par_metre + 1e-6, CRAN)
            self.cas.append((self._volume(p, e, vers), par_metre, e, dessous))
        norme = float(np.percentile(self.cas[ELEVATIONS.index(0.0)][0].max((0, 1)), 90)) or 1.0
        self.cas = [(np.minimum(s / norme, 1.5), *reste) for s, *reste in self.cas]

    def _volume(self, p: Photo, e: np.ndarray, vers: np.ndarray) -> np.ndarray:
        """La force des arêtes (centre en travers × centre vers le fond × rayon)."""
        k = 400.0
        demi = 1.2 * self.rayon + JEU + float(vers[-1])
        _, _, u, v = _grille(p, self.hsp, demi, k)
        clair = cv2.remap(np.log(np.maximum(cv2.GaussianBlur(p.gris, (0, 0), 0.5), 2)).astype(np.float32), u, v, cv2.INTER_CUBIC, borderValue=0)
        vu = (cv2.remap(_visible(p).astype(np.float32), u, v, cv2.INTER_LINEAR, borderValue=0) > 0.99).astype(np.float32)
        r = np.concatenate([self.rayons - PAS / 2, self.rayons[-1:] + PAS / 2])[:, None] * k
        sortie = np.zeros((len(self.travers), len(vers), len(self.rayons)), np.float32)
        for i, b in enumerate(self.travers):
            for j, a in enumerate(vers):
                x, y = a * e + b * np.array([-e[1], e[0]])
                pu, pv = ((demi + x) * k + r * np.cos(_A)).astype(np.float32), ((demi - y) * k - r * np.sin(_A)).astype(np.float32)
                z, m = cv2.remap(clair, pu, pv, cv2.INTER_LINEAR, borderValue=0), cv2.remap(vu, pu, pv, cv2.INTER_NEAREST, borderValue=0)
                sortie[i, j] = _cercles(z[1:], z[:-1], m[1:] * m[:-1])
        return np.sqrt(sortie * self.rayons)

    def forces(self, cas: int, i, long, echelle, r: np.ndarray, w: np.ndarray) -> np.ndarray:
        """À chaque rayon r et profondeur w. `i` : le centre en travers (rang) ; `long` : vers le fond (m) ; `echelle` : ce que cette photo voit trop grand."""
        s, par_metre, _, dessous = self.cas[cas]
        x = (echelle * r * dessous / (dessous - w) - self.rayons[0]) / PAS
        y = np.round((long + w * par_metre + JEU) / CRAN).astype(int)
        i, y, x = np.broadcast_arrays(i, y, x)
        g = np.floor(x).astype(int)
        bon, f = (y >= 0) & (y < s.shape[1]) & (g >= 0) & (g < s.shape[2] - 1), x - g
        y, g = np.clip(y, 0, s.shape[1] - 1), np.clip(g, 0, s.shape[2] - 2)
        return np.where(bon, (1 - f) * s[i, y, g] + f * s[i, y, g + 1], 0)

    def ou(self, r: np.ndarray, w: np.ndarray, f: np.ndarray) -> tuple[tuple, float]:
        """(la place (élévation, travers, long, échelle) où les arêtes de ce profil tombent le mieux sur celles de la photo, leur accord)."""
        bon = f > 0
        r, w, f, mieux = r[bon], w[bon], f[bon], None
        long, echelles = np.arange(-JEU, JEU + 1e-6, CRAN), np.arange(0.90, 1.101, 0.02)
        i, y, e = (q[..., None] for q in np.meshgrid(np.arange(len(self.travers)), long, echelles, indexing="ij"))
        for cas, degres in enumerate(ELEVATIONS):
            n = (self.forces(cas, i, y, e, r, w) * f).sum(-1) / (f * f).sum() - 0.003 * degres ** 2 - 0.02 * (np.log(e[..., 0]) / 0.05) ** 2
            o = np.unravel_index(int(n.argmax()), n.shape)
            if mieux is None or n[o] > mieux[1]:
                mieux = ((cas, int(o[0]), float(long[o[1]]), float(echelles[o[2]])), float(n[o]))
        return mieux

    def remise(self, cas: int, i: int, long: float, echelle: float) -> Photo:
        """La photo, à cette place."""
        e = self.cas[cas][2]
        p = self.photo.tourner((0.0, 0.0), self.hsp, (0, 0, 0, ELEVATIONS[cas], 0, 0))
        return _recentrer(p, long * e + self.travers[i] * np.array([-e[1], e[0]])).tourner((0.0, 0.0), self.hsp, (0, 0, math.log(echelle), 0, 0, 0))


def _tracer(forces: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(la profondeur de chaque rayon, la force de l'arête qui s'y trouve (0 : trop faible), la note) : le chemin le plus franc dans la carte (rayon × profondeur), du plafond
    vers le centre, qui change de profondeur le moins possible."""
    cout = CHER * np.minimum(np.abs(PROFONDEURS[:, None] - PROFONDEURS[None]) * 100, 3.0)
    m, venus = np.where(PROFONDEURS < 1e-3, 0.0, -1e9) + forces[-1], []
    for rang in forces[-2::-1]:
        q = m[None] - cout
        venus.append(q.argmax(1))
        m = q.max(1) + rang
    j = int(m.argmax())
    note, chemin = float(m[j]), [j]
    for d in reversed(venus):
        j = int(d[j])
        chemin.append(j)
    f = forces[np.arange(len(forces)), chemin]
    return PROFONDEURS[chemin], np.where(f > FRANC, f, 0), note


def _ensemble(lues: list[_Recherche]) -> tuple[list[tuple], np.ndarray]:
    """(la place de chaque photo, les rayons). Chacune propose un profil à son tour, les autres se placent dessus ; on garde celui que toutes voient le mieux."""
    r = np.arange(0.04, 1.12 * float(np.median([a.rayon for a in lues])), PAS)
    mieux = None
    for a in lues:
        essais = []
        for cas, degres in enumerate(ELEVATIONS):
            for i in range(0, len(a.travers), 2):
                for long in np.arange(-JEU, JEU + 1e-6, 2 * CRAN):
                    w, f, note = _tracer(a.forces(cas, i, long, 1.0, r[:, None], PROFONDEURS[None]))
                    essais.append((note * (1 - 0.003 * degres ** 2), cas, i, long, w, f))
        essais.sort(key=lambda e: -e[0])
        pris: list[tuple] = []
        for _, cas, i, long, w, f in essais:
            if any(abs(cas - c) < 2 and abs(i - j) < 3 and abs(long - q) < 3 * CRAN for c, j, q in pris):
                continue
            pris.append((cas, i, long))
            if len(pris) > (3 if len(lues) == 1 else 2):
                break
            for _ in range(3):
                places = [b.ou(r, w, f)[0] for b in lues]
                w, f, note = _tracer(np.minimum(sum(b.forces(*p, r[:, None], PROFONDEURS[None]) for b, p in zip(lues, places)) / len(lues), 1.5))
            if mieux is None or note > mieux[0]:
                mieux = (note, places)
    return mieux[1], r


def _descendre(note, q: np.ndarray, pas: np.ndarray, tours: int = 3) -> tuple[np.ndarray, float]:
    """Bouge les nombres q un par un (un pas nul : il ne bouge pas), de pas de plus en plus petits, tant que la note baisse."""
    n = note(q)
    for _ in range(tours):
        for _ in range(3):
            avant = n
            for k in (k for k in (0, 1, 3, 2, 4) if pas[k]):
                for signe in (-2, -1, 1, 2):
                    essai = q.copy()
                    essai[k] += signe * pas[k]
                    if abs(essai[k]) <= LIMITES[k] and (m := note(essai)) < n:
                        n, q = m, essai
            if n > avant - 1e-3 * abs(avant):
                break
        pas = pas / 2
    return q, n


def _par_les_anneaux(photos: list[Photo], hsp: float, rayons: np.ndarray, tours: int = 3) -> tuple[list[Photo], np.ndarray, np.ndarray, list[float]]:
    """(les photos mieux placées, la profondeur de chaque rayon, la force de l'arête qui s'y trouve, l'accord de chaque photo)."""
    lus, r = [_Anneaux(p, hsp) for p in photos], rayons
    places = [np.zeros(6) for _ in photos]
    for a in lus:
        a.norme = float(np.percentile(a.forces(np.zeros(6), r[:, None], PROFONDEURS[None]).max(1), 90)) or 1.0

    def tracer():
        return _tracer(np.minimum(sum(a.forces(q, r[:, None], PROFONDEURS[None]) for a, q in zip(lus, places)) / len(lus), 1.5))

    for tour in range(tours):
        w, f, _ = tracer()
        fortes = f > 0.12 * f.max()
        rf, wf, ff = r[fortes], w[fortes], f[fortes]

        def note(q, a):
            return 0.02 * float(((q / ORDINAIRE) ** 2).sum()) - float((a.forces(q, rf, wf) * ff).sum() / (ff * ff).sum())

        places = [_descendre(lambda q, a=a: note(q, a), q, np.array([1.5, 1.5, 0.02, 1.0, 0.7, 0]) / (1 + tour))[0] for a, q in zip(lus, places)]
        commun = float(np.mean([q[2] for q in places]))
        for q in places:
            q[2] -= commun
    w, f, _ = tracer()
    accords = [float((a.forces(q, r, w) * f).sum() / (f * f).sum()) for a, q in zip(lus, places)]
    return [p.tourner((0.0, 0.0), hsp, q) for p, q in zip(photos, places)], w, f, accords


def _au_plafond(photos: list[Photo], hsp: float, r: np.ndarray, w: np.ndarray, f: np.ndarray, bord: float) -> tuple[list[Photo], float, np.ndarray, np.ndarray]:
    """(les photos, le rayon, le profil) : les anneaux ne disent que leurs différences de profondeur ; l'arête la plus large, elle, touche presque le plafond. Au-delà du
    `bord`, ce n'est plus la rosace."""
    k = [k for k in range(len(f)) if r[k] < bord and f[k] > 0.3 * f.max() and f[k] == f[max(0, k - 3):k + 4].max()][-1]
    trop, sortie = float(w[k]) - BORD, []
    for p in photos:
        loin = -np.array(p.appareil[:2])
        sortie.append(_recentrer(p, trop * loin / (hsp - p.appareil[2])))
    rayon = float(r[k]) + MARGE
    return sortie, rayon, np.r_[0.0, r[:k + 1], rayon - 0.004, rayon], np.r_[np.maximum(np.r_[w[0], w[:k + 1]] - trop, 0), 0.004, 0.0]


# 3. LE DESSIN QUI SE RÉPÈTE

_B = 2 * np.pi * np.arange(ANGLES) / ANGLES
_FOND = np.stack([np.ones(ANGLES)] + [f(k * _B) for k in (1, 2, 3) for f in (np.cos, np.sin)])
_FONDS = np.einsum("at,bt->abt", _FOND, _FOND).reshape(49, ANGLES)
# un dessin répété n fois et éclairé d'un côté ne varie qu'à n fois par tour, à une près, et à leurs multiples
_HARMONIQUES = np.array([[float(k >= 4 and min(k % n, n - k % n) <= 1) for k in range(ANGLES // 2 + 1)] for n in NOMBRES])
LENTES = 7  # moins de fois par tour : des anneaux un peu de travers y ressemblent à un dessin ; elles ne comptent pas pour dire COMBIEN de fois il se répète


class _Dessin:
    """Ce qu'une photo montre le long des anneaux d'un profil, son appareil changé de q."""

    def __init__(self, photo: Photo, hsp: float, rayon: float):
        self.photo, self.hsp, self.r = photo, hsp, np.arange(0.05, rayon - 0.006, 0.004)
        x, y = photo.au_plafond(hsp)
        cache = np.zeros(photo.gris.shape, bool) if photo.cache is None else photo.cache
        clair = cv2.GaussianBlur(photo.gris.astype(np.float32), (0, 0), 0.4)
        self.vu = _visible(photo, 0).astype(np.float32)
        self.clair = (clair / plafond_nu(clair, x, y, np.hypot(x, y), rayon, cache) * self.vu).astype(np.float32)

    def lire(self, q, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(ce qui varie vite autour du centre (rayon × angle), où on le voit)."""
        u, v = self.photo.tourner((0.0, 0.0), self.hsp, q).projeter(self.r[:, None] * np.cos(_B), self.r[:, None] * np.sin(_B), self.hsp - w[:, None])
        u, v = u.astype(np.float32), v.astype(np.float32)
        part = cv2.remap(self.vu, u, v, cv2.INTER_LINEAR, borderValue=0)
        vu = (part > 0.6).astype(float)
        x = vu * cv2.remap(self.clair, u, v, cv2.INTER_LINEAR, borderValue=0) / np.maximum(part, 1e-3)
        m = (vu @ _FONDS.T).reshape(-1, 7, 7) + np.eye(7) * 1e-6
        m[:, range(1, 7), range(1, 7)] += 0.02 * vu.sum(1)[:, None]
        return vu * (x - np.linalg.solve(m, (x @ _FOND.T)[..., None])[..., 0] @ _FOND), vu

    def energies(self, q, w: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
        """(ce qui varie autant de fois par tour ; pareil, une fois rendu à un dessin répété ce que la lampe en cache ; la surface vue)."""
        y, vu = self.lire(q, w)
        part = vu.mean(1)
        f = np.abs(np.fft.rfft(y, axis=1)) ** 2 / ANGLES
        f[:, 1:-1] *= 2
        poids = self.r * (part > 0.3)
        garde = np.clip((part ** 2 + 2 * (np.sin(np.pi * part) / np.pi) ** 2) / np.maximum(part, 1e-3), 0.3, 1)
        return poids @ f, (poids / garde) @ f, float(poids @ part) * ANGLES


def _reste(energies: tuple, n: int | slice, des: int = 0) -> float | np.ndarray:
    """Ce qui ne se répète pas NOMBRES[n] fois, en clarté au carré, sans ce qui varie moins de `des` fois par tour ; peu de répétitions expliquent un peu n'importe quoi,
    on en tient compte."""
    f, rendu, surface = energies
    return np.maximum(f[des:].sum() - _HARMONIQUES[n][..., des:] @ rendu[des:], 0) / np.clip(1 - 3 / NOMBRES[n], 0.05, 1) / surface * 1e4


def _par_le_dessin(lus: list[_Dessin], n: int, rayons: np.ndarray, profondeurs: np.ndarray, tours: int) -> tuple[list[np.ndarray], np.ndarray, np.ndarray, float]:
    """(la place de chaque photo, les nœuds du profil, leur profondeur, ce qui reste) quand le dessin se répète NOMBRES[n] fois."""
    noeuds = np.r_[np.arange(0.05, rayons[-1] - MARGE + 0.004, NOEUDS), rayons[-1] - 0.004, rayons[-1]]
    w0 = w = np.interp(noeuds, rayons, profondeurs)
    places = [np.zeros(6) for _ in lus]

    def note(a, q, w):
        return _reste(a.energies(q, np.interp(a.r, noeuds, w)), n) + 0.15 * float(((q / ORDINAIRE) ** 2).sum())

    for tour in range(tours):
        fin = 2.0 ** -min(tour, 3)
        # (l'échelle, elle, ne bouge pas : une photo que l'on croirait plus près montrerait du plafond nu, où rien ne varie)
        suite = [_descendre(lambda q, a=a: note(a, q, w), q, np.array([1.0, 1.0, 0, 1.0, 0.6, 0]) * fin, 1) for a, q in zip(lus, places)]
        places, total = [q for q, _ in suite], sum(m for _, m in suite)
        for k in range(len(noeuds) - 2):
            for pas in (-2, -1, 1, 2):
                essai = w.copy()
                essai[k] = max(0.0, essai[k] + pas * 0.004 * fin)
                m = sum(note(a, q, essai) for a, q in zip(lus, places))
                if m + 0.5 * ((essai[k] - w0[k]) / 0.01) ** 2 < total + 0.5 * ((w[k] - w0[k]) / 0.01) ** 2:
                    w, total = essai, m
    return places, noeuds, w, total


def _azimuts(lus: list[_Dessin], w: np.ndarray, n: int, jeu: float = 7.0) -> np.ndarray:
    """De combien chaque photo tourne (degrés) pour que tous les dessins se superposent."""
    multiples = n * np.arange(1, 1 + min(60, ANGLES // 2 // n))
    multiples = multiples[multiples > 3]
    dessins = []
    for a in lus:
        y, vu = a.lire(np.zeros(6), w)
        d = np.fft.rfft(y, axis=1)[:, multiples] * (np.sqrt(a.r) * (vu.mean(1) > 0.3) / np.maximum(vu.sum(1), 1))[:, None]
        dessins.append(d / max(1e-12, math.sqrt(float((np.abs(d) ** 2).sum()))))
    essais = np.radians(np.arange(-jeu, jeu + 0.01, 0.1))
    tourne = np.exp(1j * multiples[:, None] * essais)

    def vers(cible, d):
        c = np.real((cible * np.conj(d)).sum(0) @ np.conj(tourne))
        return float(essais[int(c.argmax())]), float(c.max())

    accords = np.array([[vers(a, b)[1] if a is not b else 0.0 for b in dessins] for a in dessins])
    places = {int(accords.sum(1).argmax()): 0.0}  # la plus sûre, puis celle qui va le mieux avec celles déjà placées
    while len(places) < len(lus):
        i = max((i for i in range(len(lus)) if i not in places), key=lambda i: max(accords[i][j] for j in places))
        places[i] = vers(sum(dessins[j] * np.exp(1j * multiples * a) for j, a in places.items()), dessins[i])[0]
    for _ in range(3 if len(lus) > 1 else 0):
        for i in places:
            places[i] = vers(sum(dessins[j] * np.exp(1j * multiples * a) for j, a in places.items() if j != i), dessins[i])[0]
    a = np.degrees([places[i] for i in range(len(lus))])
    return a - np.median(a)


def placer(photos: list[Photo], hsp: float, dit=None) -> Place:
    """Voir en tête. `photos` : la place de leur appareil comptée depuis le luminaire."""
    dit = dit or (lambda *_: None)
    lues = [_Recherche(p, hsp) for p in photos]
    dit("le bord", [round(a.rayon, 3) for a in lues])
    places, rayons = _ensemble(lues)
    photos, w, f, accords = _par_les_anneaux([a.remise(*p) for a, p in zip(lues, places)], hsp, rayons)
    photos, rayon, rayons, w = _au_plafond(photos, hsp, rayons, w, f, float(np.median([a.rayon for a in lues])))
    dit("les anneaux : rayon", round(rayon, 3), "accords", np.round(accords, 2).tolist())
    lus = [_Dessin(p, hsp, rayon) for p in photos]
    # les nombres qui vont le mieux, chaque photo bougée de quelques pixels ; puis chacun d'eux avec tout ce qui peut bouger
    prof, ici = np.interp(lus[0].r, rayons, w), np.arange(-3, 3.1, 1.0)
    restes = sum((t := np.array([_reste(a.energies((x, y, 0, 0, 0, 0), prof), slice(None), LENTES) for x in ici for y in ici]).min(0)) / t.min() for a in lus)
    essais = []
    for k in np.argsort(restes)[:4]:
        places, noeuds, wn, _ = _par_le_dessin(lus, k, rayons, w, 2)
        vus = [a.energies(q, np.interp(a.r, noeuds, wn)) for a, q in zip(lus, places)]
        essais.append((sum(_reste(e, k, LENTES) for e in vus) / sum(e[0][LENTES:].sum() / e[2] * 1e4 for e in vus), k))
    reste, k = min(essais)
    nombre, part = int(NOMBRES[k]), float(1 - reste)
    dit("le dessin se répète", nombre, "fois ; ce que chaque nombre explique :", {int(NOMBRES[k]): round(1 - float(s), 2) for s, k in essais})
    places, noeuds, wn, _ = _par_le_dessin(lus, k, rayons, w, 4)
    if part < REPETE:
        nombre = 1
    else:
        photos, rayons, w = [p.tourner((0.0, 0.0), hsp, q) for p, q in zip(photos, places)], np.r_[0.0, noeuds], np.r_[wn[0], wn]
        lus = [_Dessin(p, hsp, rayon) for p in photos]
    azimuts = _azimuts(lus, np.interp(lus[0].r, rayons, w), nombre)
    dit("azimuts", np.round(azimuts, 1).tolist())
    photos = [p.tourner((0.0, 0.0), hsp, (0, 0, 0, 0, 0, a)) for p, a in zip(photos, azimuts)]
    return Place(photos, rayon, rayons, w, nombre, part, accords)


# 4. DES PHOTOS AU RELIEF

PASSES = (MAILLES[:2], MAILLES)  # la première dégrossit ; la seconde repart des places et du profil qu'elle a trouvés
A_COTE = np.array([6.0, 6.0, 0.15, 4.0, 4.0, 5.0])  # une photo que le relief déplace de plus que cela ne va pas avec les autres…
PIRE = 1.25  # … ni celle où il reste tant de fois l'écart ordinaire


@dataclass
class Lecture:
    relief: Relief
    place: Place
    gardees: list[int]  # le rang des photos dont le relief vient
    echelle: float  # de combien tout agrandir : seules, les photos ne disent que des proportions ; la hauteur de l'appareil sous le plafond dit la taille

    def photos(self, hsp: float) -> list[Photo]:
        """Les photos gardées, à leur place et à la vraie taille : la rosace à l'origine."""
        k = self.echelle
        return [Photo(p.gris, p.coin, [k * p.appareil[0], k * p.appareil[1], hsp - k * (hsp - p.appareil[2]), *p.appareil[3:]], p.roulis, p.cache)
                for p in (v.photo for v in self.relief.vues)]


def restes(relief: Relief) -> list[float]:
    """Ce qui reste d'écart avec chaque photo, en part de la clarté."""
    return [math.sqrt(float((v.p * v.e ** 2).sum() / v.p.sum())) for v in relief.vues]


def lire(photos: list[Photo], hsp: float, dit=None) -> Lecture:
    """Le relief de la rosace que montrent ces photos. La place de leur appareil est comptée depuis le luminaire, à trente centimètres près."""
    place, gardees, relief = placer(photos, hsp, dit), list(range(len(photos))), None
    for mailles in PASSES:
        relief = relever(place.photos, place.rayon, hsp, place.profil, place.nombre, sur=0.008, mailles=mailles)
        r = restes(relief)
        bonnes = [i for i, v in enumerate(relief.vues) if r[i] <= PIRE * float(np.median(r)) and (np.abs(v.place) <= A_COTE).all()] or [int(np.argmin(r))]
        if dit:
            dit("relief : écart avec chaque photo (%)", np.round(100 * np.array(r), 1).tolist(), "gardées", [gardees[i] for i in bonnes])
        if mailles is PASSES[-1] and len(bonnes) == len(relief.vues):
            break
        c = relief.carte
        place = Place([relief.vues[i].photo for i in bonnes], place.rayon, c.r, relief.hauteurs.mean(1), place.nombre, place.part, [place.accords[i] for i in bonnes])
        gardees = [gardees[i] for i in bonnes]
        if mailles is PASSES[-1]:  # (une photo écartée au dernier tour : le relief, sans elle)
            relief = relever(place.photos, place.rayon, hsp, place.profil, place.nombre, sur=0.008, mailles=mailles[-1:])
    echelle = math.exp(float(np.mean([math.log((hsp - photos[i].appareil[2]) / (hsp - v.photo.appareil[2])) for i, v in zip(gardees, relief.vues)])))
    return Lecture(relief, place, gardees, echelle)
