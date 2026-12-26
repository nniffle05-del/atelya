"""LE RELIEF D'UNE ROSACE, PRIS SUR LA PHOTO (26/12/2026) : Atelya n'a pas à connaître le modèle.

NT, 26/12/2026 : « elle va se confronter à des milliers de types de rosaces différents […] c'est vraiment sur la manière de faire ». Ici, aucune liste de modèles.

Une rosace est une CARTE DES HAUTEURS : de combien le plâtre descend sous le plafond, à chaque distance du centre et à chaque angle. On la cherche par
comparaison : partir d'une carte simple, l'éclairer, en faire la photo (de la même place, avec le même objectif), regarder l'écart avec la vraie, corriger la carte,
recommencer. Ce qui rend la chose possible :

1. LE DESSIN SE RÉPÈTE autour du centre (8, 12, 16 fois…). Chaque répétition est éclairée et vue d'un autre côté : une seule photo en vaut huit.
2. LA CLARTÉ d'un plâtre blanc, comparée à celle du plafond nu à côté, est le produit de deux choses : la lumière que la pièce envoie dans la direction où sa face
   regarde (huit nombres par photo, trouvés en même temps que le relief) et ce que le relief d'à côté lui laisse voir de la pièce (un creux est sombre).
3. UN BON DÉPART. Parti d'une carte plate, le calcul se trompe de relief. En moyenne sur toutes les répétitions, l'effet du côté s'efface : ce qui reste clair est en
   relief, ce qui reste sombre est en creux.
4. DU PLUS GROS AU PLUS FIN : la même recherche avec des mailles de 12, de 8, puis de 5 millimètres.

    relever(photos, rayon, hsp, profil, nombre) → Relief : sa carte, et ce qui reste d'écart avec chaque photo

Les photos sont d'abord mises à leur place par moteur/place_rosace.py.

Rien ici ne dépend de Blender. La forme obtenue se pose par moteur/moulures.py (`rosace`, un rang qui porte un « releve »).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from moteur.coupe_moulure import orientation

FIN, LARGE = 0.004, 0.0036  # m : la carte est calculée tous les FIN du centre au bord, et tous les LARGE le long de son bord
CENTRE = 0.015  # m : plus près du centre, on ne cherche rien
MAILLES = (0.012, 0.008, 0.0055)  # m : du plus gros au plus fin
FLOU = 0.85  # pixels : ce que l'appareil étale autour de chaque point
GROS = (1.3, 0.6, 0.0)  # pixels : ce dont la photo est adoucie en plus, à chaque maille
COULEURS = 6  # une inconnue sur six bouge à la fois, dans chaque sens : leurs effets sur la photo ne se touchent pas
AUTOUR = (0.005, 0.010, 0.018, 0.030, 0.048, 0.075)  # m : jusqu'où un relief voisin cache la pièce
CIELS = 12  # directions
OUVERTURE = 0.75  # l'exposant de ce que l'on voit de la pièce : le plâtre blanc se renvoie sa propre lumière, un creux est moins noir qu'il ne devrait
PENTE, PLI = 1.0, 0.75  # ce qu'un plâtre fait d'ordinaire : la pente de ses faces, ce dont elle change d'une maille à la suivante
JUSTE = 0.022  # part de la clarté : ce que le modèle de lumière lui-même ne dit pas
# une photo est rarement prise d'où l'on croit : de combien elle peut encore bouger autour de la rosace (deux pixels, l'échelle, puis en degrés l'élévation, le roulis,
# l'azimut), et le pas dont on la bouge pour voir ce que cela change
BOUGE = np.array([0.7, 0.7, 0.012, 0.8, 0.6, 0.8])
ESSAI = np.array([0.2, 0.2, 0.004, 0.3, 0.2, 0.3])
MEME_JOUR = 0.25  # les photos d'une pièce ont la même lumière, à cela près
BORD = 0.0006  # m : plus bas que cela, le plafond est encore nu
GRAIN = 0.0003  # m : un anneau lisse, relevé sur une photo, garde ce relief-là
MARCHE = 0.3  # une rosace finit d'ordinaire par une marche : la carte, lissée, en fait une rampe au moins aussi raide que cela…
RAMPE = 0.025  # m : … et pas plus longue
TROUVE = 0.87  # la part du dessin que le calcul retrouve : il lisse, donc il aplatit (cinq rosaces inventées : de 0,81 à 0,92)


def _bosse(t: np.ndarray) -> np.ndarray:
    """La courbe lisse (cubique) dont une carte est la somme : 0 à deux mailles de son milieu."""
    t = np.abs(t)
    return np.where(t < 1, 2 / 3 - t * t + t ** 3 / 2, np.where(t < 2, (2 - t) ** 3 / 6, 0.0))


@dataclass
class Photo:
    """Un morceau de photo : ses pixels (gris), la place de son premier pixel dans la photo entière, son appareil (x, y, z, cap, tangage, f, u0, v0) et son roulis,
    les pixels que quelque chose cache (la lampe)."""

    gris: np.ndarray
    coin: tuple[float, float]
    appareil: list[float]
    roulis: float = 0.0
    cache: np.ndarray | None = None

    def projeter(self, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        cam, (vue, droite, haut) = self.appareil, orientation(np.array(self.appareil, float), self.roulis)
        a, b, c = x - cam[0], y - cam[1], z - cam[2]
        loin = np.maximum(a * vue[0] + b * vue[1] + c * vue[2], 0.05)
        return (cam[6] + cam[5] * (a * droite[0] + b * droite[1] + c * droite[2]) / loin - self.coin[0],
                cam[7] - cam[5] * (a * haut[0] + b * haut[1] + c * haut[2]) / loin - self.coin[1])

    def au_plafond(self, hsp: float) -> tuple[np.ndarray, np.ndarray]:
        """Le point du plafond que montre chaque pixel."""
        cam, (vue, droite, haut) = self.appareil, orientation(np.array(self.appareil, float), self.roulis)
        v, u = np.mgrid[0:self.gris.shape[0], 0:self.gris.shape[1]].astype(float)
        d = vue + ((u + self.coin[0] - cam[6]) / cam[5])[..., None] * droite - ((v + self.coin[1] - cam[7]) / cam[5])[..., None] * haut
        k = (hsp - cam[2]) / np.where(d[..., 2] > 1e-3, d[..., 2], np.inf)
        return np.where(k > 0, cam[0] + k * d[..., 0], np.inf), np.where(k > 0, cam[1] + k * d[..., 1], np.inf)

    def tourner(self, centre: tuple[float, float], hsp: float, q) -> "Photo":
        """La même photo, prise d'un peu ailleurs AUTOUR de la rosace. q : de combien elle bouge dans l'image (deux pixels, vers la droite et vers le bas), le logarithme de
        l'échelle (en plus grand), l'élévation, le roulis et l'azimut (degrés). La rosace est petite dans l'image : ces six nombres disent tout."""
        cam, (vue, droite, haut) = np.array(self.appareil, float), orientation(np.array(self.appareil, float), self.roulis)
        c, k = np.array([*centre, hsp]), np.stack([droite, haut, vue])
        t = k @ (c - cam[:3]) * math.exp(-q[2])  # (où l'appareil voit le centre)
        t = t + np.array([q[0], -q[1], 0]) * t[2] / cam[5]
        rayon = t / np.linalg.norm(t)
        axe = np.cross(rayon, k[:, 2])
        tours = [cv2.Rodrigues(np.asarray(a, float) * math.radians(d))[0] for a, d in ((axe / np.linalg.norm(axe), q[3]), (rayon, q[4]), ((0, 0, 1), q[5]))]
        droite, haut, vue = tours[0] @ tours[1] @ k @ tours[2]
        ici = c - t[0] * droite - t[1] * haut - t[2] * vue
        cap, tangage = math.degrees(math.atan2(vue[1], vue[0])), math.degrees(math.asin(np.clip(vue[2], -1, 1)))
        _, d0, h0 = orientation(np.array([0, 0, 0, cap, tangage, *cam[5:]]), 0.0)
        roulis = math.degrees(math.atan2(float(droite @ h0), float(droite @ d0)))
        if abs(float(orientation(np.array([0, 0, 0, cap, tangage, *cam[5:]]), roulis)[1] @ droite) - 1) > 1e-9:
            roulis = -roulis
        return Photo(self.gris, self.coin, [*ici, cap, tangage, *cam[5:]], roulis, self.cache)


class Carte:
    """Une carte des hauteurs lisse : des rangs tous les `maille` mètres du centre au bord, chacun un dessin de quelques colonnes répété nombre(rayon) fois. `miroir` : ce
    dessin est aussi son propre reflet, de part et d'autre de l'angle 0."""

    def __init__(self, rayon: float, nombre, maille: float, miroir: bool = False):
        self.rayon, self.maille, self.nombre, self.miroir = rayon, maille, nombre, miroir
        self.r = np.arange(CENTRE, rayon + 0.012, FIN)
        self.tour = 12 * max(20, round(2 * math.pi * rayon / LARGE / 12))
        self.a = 2 * np.pi * np.arange(self.tour) / self.tour
        self.cs, self.sn = np.cos(self.a), np.sin(self.a)
        self.x, self.y = self.r[:, None] * self.cs, self.r[:, None] * self.sn
        self.rangs = CENTRE + maille * (np.arange(math.ceil((rayon - CENTRE) / maille) + 2) - 0.5)
        self.travers = _bosse((self.r[:, None] - self.rangs) / maille)
        self.fois = np.array([max(1, int(nombre(q))) for q in self.rangs])
        self.colonnes = np.array([COULEURS * max(1, round(2 * math.pi * max(q, 0.04) / n / maille / COULEURS)) for q, n in zip(self.rangs, self.fois)])
        self.debuts = np.concatenate([[0], np.cumsum(self.colonnes)])
        self.n = int(self.debuts[-1])
        self.reflet = np.concatenate([d + -np.arange(p) % p for d, p in zip(self.debuts, self.colonnes)])  # l'inconnue d'en face, de l'autre côté de l'axe
        self.dessins = {}
        for n, p in {(int(n), int(p)) for n, p in zip(self.fois, self.colonnes)}:
            d = (self.a * n / (2 * np.pi) % 1 * p)[:, None] - np.arange(p)
            self.dessins[n, p] = sum(_bosse(d + k * p) for k in (-1, 0, 1))

    def _lignes(self):
        return [(i, slice(int(self.debuts[i]), int(self.debuts[i + 1])), self.dessins[int(self.fois[i]), int(self.colonnes[i])]) for i in range(len(self.rangs))]

    def pleine(self, q: np.ndarray) -> np.ndarray:
        """La carte (rayon × angle) que font ces inconnues ; jamais au-dessus du plafond."""
        return np.maximum(self.travers @ np.stack([dessin @ q[ou] for _, ou, dessin in self._lignes()]), 0.0)

    def pareilles(self, q: np.ndarray) -> np.ndarray:
        """Ces inconnues, chacune égale à son reflet si le dessin a un axe."""
        return 0.5 * (q + q[self.reflet]) if self.miroir else q

    def axe(self, w: np.ndarray) -> tuple[float, float]:
        """(l'accord de la carte w avec son reflet : 1 = le même dessin ; l'angle de l'axe, en degrés)."""
        d = (w - w.mean(1, keepdims=True)) * np.sqrt(self.r)[:, None]
        s = np.fft.irfft((np.fft.rfft(d, axis=1) ** 2).sum(0), self.tour) / max(1e-12, float((d ** 2).sum()))
        return float(s.max()), 180.0 * int(s.argmax()) / self.tour

    def depuis(self, w: np.ndarray, retenue: float = 1e-3) -> np.ndarray:
        """Les inconnues qui font au mieux la carte w."""
        t = np.linalg.solve(self.travers.T @ self.travers + retenue * np.eye(len(self.rangs)), self.travers.T @ w)
        return self.pareilles(np.concatenate([np.linalg.solve(s.T @ s + retenue * len(s) / s.shape[1] * np.eye(s.shape[1]), s.T @ t[i]) for i, _, s in self._lignes()]))

    def une_sur(self, p: int, q: int) -> np.ndarray:
        """1 pour les inconnues de cette couleur, 0 pour les autres."""
        m = np.zeros(self.n)
        for i in range(p, len(self.rangs), COULEURS):
            m[self.debuts[i] + q:self.debuts[i + 1]:COULEURS] = 1
        return m

    def laquelle(self, r: np.ndarray, a: np.ndarray, p: int, q: int) -> np.ndarray:
        """Pour chaque point (r, a) : l'inconnue de cette couleur la plus proche (−1 : aucune)."""
        i = p + COULEURS * np.round(((r - self.rangs[0]) / self.maille - p) / COULEURS).astype(int)
        bon = (i >= 0) & (i < len(self.rangs))
        i = np.clip(i, 0, len(self.rangs) - 1)
        c = self.colonnes[i]
        j = (q + COULEURS * np.round((a * self.fois[i] / (2 * np.pi) % 1 * c - q) / COULEURS).astype(int)) % c
        return np.where(bon, self.debuts[i] + j, -1)

    def lire(self, w: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """La hauteur de la carte w en des points (comptés du centre) ; 0 dehors."""
        r, a = np.hypot(x, y), np.arctan2(y, x) % (2 * np.pi)
        m = np.hstack([w, w[:, :1]]).astype(np.float32)
        return np.where(r > self.r[-1], 0.0, cv2.remap(m, (a / (2 * np.pi) * self.tour).astype(np.float32), ((r - self.r[0]) / FIN).astype(np.float32),
                                                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))

    def normales(self, w: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Où regarde chaque point : (x, y, vers le bas de la pièce)."""
        wr, wa = np.gradient(w, FIN, axis=0), (np.roll(w, -1, 1) - np.roll(w, 1, 1)) / (4 * np.pi / self.tour) / self.r[:, None]
        wx, wy = wr * self.cs - wa * self.sn, wr * self.sn + wa * self.cs
        k = 1 / np.sqrt(1 + wx * wx + wy * wy)
        return -wx * k, -wy * k, k

    def liens(self) -> list[tuple[np.ndarray, np.ndarray]]:
        """Ce qu'est un plâtre ordinaire : [(des inconnues voisines, ce qui les lie)], sa pente et ce dont elle change d'une maille à la suivante."""
        sortie = []
        for i in range(len(self.rangs)):
            c = int(self.colonnes[i])
            j, pas = np.arange(c), 2 * math.pi * max(self.rangs[i], 0.04) / self.fois[i] / c
            sortie.append((self.debuts[i] + np.stack([j, (j + 1) % c], 1), np.array([-1.0, 1.0]) / pas / PENTE))
            sortie.append((self.debuts[i] + np.stack([(j - 1) % c, j, (j + 1) % c], 1), np.array([1.0, -2.0, 1.0]) / pas / PLI))
            pareils = [k for k in (1, 2) if i >= k and self.fois[i - k] == self.fois[i] and self.colonnes[i - k] == c]
            if 1 in pareils:
                sortie.append((np.stack([self.debuts[i - 1] + j, self.debuts[i] + j], 1), np.array([-1.0, 1.0]) / self.maille / PENTE))
            if len(pareils) == 2:
                sortie.append((np.stack([self.debuts[i - 2] + j, self.debuts[i - 1] + j, self.debuts[i] + j], 1), np.array([1.0, -2.0, 1.0]) / self.maille / PLI))
        return sortie


class Ciel:
    """Ce que chaque point voit de la pièce, au-dessus du relief d'à côté (1 : tout)."""

    def __init__(self, c: Carte):
        self.lus = []
        for k in range(CIELS):
            for d in AUTOUR:
                x, y = c.x + d * math.cos(2 * math.pi * k / CIELS), c.y + d * math.sin(2 * math.pi * k / CIELS)
                r, a = np.hypot(x, y), np.arctan2(y, x) % (2 * np.pi)
                ou = cv2.convertMaps((a / (2 * np.pi) * c.tour).astype(np.float32), ((r - c.r[0]) / FIN).astype(np.float32), cv2.CV_16SC2)
                self.lus.append((*ou, (r <= c.r[-1]).astype(np.float32), d))

    def ouvert(self, w: np.ndarray) -> np.ndarray:
        m, w = np.hstack([w, w[:, :1]]).astype(np.float32), w.astype(np.float32)
        ferme, monte = np.zeros_like(w), None
        for ou, fin, dedans, d in self.lus:
            pente = (cv2.remap(m, ou, fin, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * dedans - w) / d
            if d == AUTOUR[0]:
                if monte is not None:
                    ferme += monte / np.sqrt(1 + monte * monte)
                monte = np.maximum(pente, 0)
            else:
                monte = np.maximum(monte, pente)
        ferme += monte / np.sqrt(1 + monte * monte)
        return np.clip(1 - ferme / CIELS, 0.02, 1.0).astype(float) ** OUVERTURE


def lumieres(n: tuple[np.ndarray, np.ndarray, np.ndarray]) -> np.ndarray:
    """Les huit lumières simples dont celle de la pièce est la somme : partout pareille, d'un côté, de l'autre, d'en bas, et leurs mélanges."""
    x, y, z = n
    return np.stack([np.ones_like(x), x, y, 1 - z, x * x - y * y, x * y, x * z, y * z])


class Vue:
    """Une photo, et comment la carte s'y projette : chaque point de la surface étale sa clarté sur les pixels voisins, s'il est vu."""

    def __init__(self, photo: Photo, carte: Carte, centre: tuple[float, float], hsp: float, gros: float = 0.0):
        self.photo, self.donnee, self.c, self.centre, self.hsp = photo, photo, carte, centre, hsp
        self.flou, self.place, self.lumiere = math.hypot(FLOU, gros), np.zeros(6), None
        self.h, self.l = photo.gris.shape
        x, y = photo.au_plafond(hsp)
        r = np.hypot(x - centre[0], y - centre[1])
        cache = np.zeros(photo.gris.shape, bool) if photo.cache is None else photo.cache
        clair = photo.gris.astype(np.float32)
        if gros:  # (sans que ce qui est caché bave sur ce qui ne l'est pas)
            poids = cv2.GaussianBlur((~cache).astype(np.float32), (0, 0), gros)
            clair = np.where(cache, clair, cv2.GaussianBlur(np.where(cache, 0, clair), (0, 0), gros) / np.maximum(poids, 1e-3))
        self.clarte = clair / plafond_nu(clair, x - centre[0], y - centre[1], r, carte.rayon, cache)
        v, u = np.mgrid[0:self.h, 0:self.l]
        self.utile = (r < carte.rayon + 0.03) & (v > 1) & (u > 1) & (v < self.h - 2) & (u < self.l - 2) & ~cache

    def placer(self, q: np.ndarray) -> None:
        self.place, self.photo = np.array(q, float), self.donnee.tourner(self.centre, self.hsp, q)

    def vus(self, w: np.ndarray, n, voit: np.ndarray | None = None) -> np.ndarray:
        """Le poids de chaque point : sa surface telle que l'appareil la voit, rien si un relief devant la cache."""
        cam, c = self.photo.appareil, self.c
        x, y, z = cam[0] - self.centre[0] - c.x, cam[1] - self.centre[1] - c.y, self.hsp - w - cam[2]
        loin = np.sqrt(x * x + y * y + z * z)
        if voit is None:
            plat, monte = np.hypot(x, y), np.zeros_like(w)
            for k in (0.006, 0.012, 0.020, 0.032, 0.050):
                monte = np.maximum(monte, (c.lire(w, c.x + x / plat * k, c.y + y / plat * k) - w) / k)
            voit = np.clip(0.5 + (z / plat - monte) / 0.12, 0, 1)
        self.voit = voit
        return np.clip((n[0] * x + n[1] * y + n[2] * z) / loin, 0, None) / n[2] * c.r[:, None] / loin ** 2 * voit

    def etaler(self, w: np.ndarray, poids: np.ndarray, champs, photo: Photo | None = None) -> tuple[list[np.ndarray], np.ndarray]:
        """(la photo de chaque champ de la carte, ce que chaque pixel en a reçu)."""
        u, v = (photo or self.photo).projeter(self.centre[0] + self.c.x, self.centre[1] + self.c.y, self.hsp - w)
        return etaler(u, v, poids, champs, (self.h, self.l), self.flou)


def etaler(u: np.ndarray, v: np.ndarray, poids: np.ndarray, champs, taille: tuple[int, int], flou: float) -> tuple[list[np.ndarray], np.ndarray]:
    """Une photo de cette taille, où chaque point (u, v) étale sa clarté, selon son poids, sur les pixels voisins : (celle de chaque champ, ce que chaque pixel a reçu)."""
    (h, l), u, v, poids = taille, u.ravel().astype(np.float32), v.ravel().astype(np.float32), poids.ravel()
    i, j, large = np.round(u).astype(np.int32), np.round(v).astype(np.int32), 2 if flou < 1.1 else 3
    bon = (i >= large) & (j >= large) & (i < l - large) & (j < h - large) & (poids > 0)
    i, j, u, v, poids = i[bon], j[bon], u[bon], v[bon], poids[bon].astype(np.float32)
    t, g = np.arange(-large, large + 1, dtype=np.int32), -0.5 / flou ** 2
    ku, kv = np.exp(g * ((i - u)[:, None] + t) ** 2), np.exp(g * ((j - v)[:, None] + t) ** 2)
    portes, pixels = [poids, *(poids * f.ravel()[bon].astype(np.float32) for f in champs)], h * l
    sommes = np.zeros((len(portes), pixels))
    for b, dv in enumerate(t):
        ligne = (j + dv) * l + i
        for a, du in enumerate(t):
            k, ou = ku[:, a] * kv[:, b], ligne + du
            for s, f in zip(sommes, portes):
                s += np.bincount(ou, k * f, pixels)
    recu = np.maximum(sommes[0], 1e-12)
    return [(s / recu).reshape(h, l) for s in sommes[1:]], sommes[0].reshape(h, l)


def plafond_nu(clair: np.ndarray, x: np.ndarray, y: np.ndarray, r: np.ndarray, rayon: float, cache: np.ndarray) -> np.ndarray:
    """La clarté qu'aurait le plafond sous la rosace : le plan qui passe par celle de l'anneau de plafond nu autour d'elle."""
    autour = (r > rayon + 0.012) & (r < rayon + 0.06) & ~cache
    if autour.sum() < 40:
        raise ValueError("on ne voit pas le plafond nu autour de la rosace")
    a, b = np.stack([np.ones(int(autour.sum())), x[autour], y[autour]], -1), clair[autour].astype(float)
    q = np.linalg.lstsq(a, b, rcond=None)[0]
    for _ in range(4):
        e = np.abs(a @ q - b)
        bon = e < 2.5 * np.median(e) + 0.5
        q = np.linalg.lstsq(a[bon], b[bon], rcond=None)[0]
    ici = r < rayon + 0.12
    return np.maximum(q[0] + q[1] * np.where(ici, x, 0) + q[2] * np.where(ici, y, 0), 1.0)


@dataclass
class Relief:
    """Le relief trouvé : sa carte et ses inconnues ; ce qui reste d'écart (part de la clarté) avec les photos, au fil du calcul."""

    carte: Carte
    inconnues: np.ndarray = field(repr=False)
    vues: list[Vue] = field(repr=False)
    restes: list[float]
    force: float = 0.0  # du départ : combien de millimètres pour un pour cent de clarté

    @property
    def hauteurs(self) -> np.ndarray:
        return self.carte.pleine(self.inconnues)


def comparer(c: Carte, ciel: Ciel, vues: list[Vue], q: np.ndarray) -> float:
    """Fait la photo de cette carte pour chaque vue, sa lumière au mieux ; note l'écart. Rend l'écart moyen (au carré, les pixels aberrants comptés à peine)."""
    w = c.pleine(q)
    n = c.normales(w)
    base, tout, combien = lumieres(n) * ciel.ouvert(w), 0.0, 0.0
    for v in vues:
        images, recu = v.etaler(w, v.vus(w, n), [*base, c.x, c.y])
        v.m = v.utile & (recu > recu[v.utile].mean() * 0.02)
        v.a, y = np.stack([i[v.m] for i in images[:8]], -1), v.clarte[v.m].astype(float)
        v.p = np.ones(len(y))
        retenue = np.diag([1e-4] + [3e-3] * 7) * len(y)
        for _ in range(4):
            g = v.a * v.p[:, None]
            v.lumiere = np.linalg.solve(g.T @ v.a + retenue, g.T @ y + retenue[0])  # (sans rien savoir : celle d'un plafond nu)
            v.e = y - v.a @ v.lumiere
            v.p = 1 / (1 + (v.e / (2.5 * max(JUSTE, 1.4 * float(np.median(np.abs(v.e)))))) ** 2)
        v.x, v.y, v.voyait = images[8][v.m], images[9][v.m], v.voit
        tout += float((v.p * v.e ** 2).sum())
        combien += float(v.p.sum())
    return tout / combien


def _clartes(c: Carte, vues: list[Vue], w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(la clarté de chaque point de la carte w, en moyenne sur les photos ; combien on l'a vu)."""
    somme, combien, n = np.zeros_like(w), np.zeros_like(w), c.normales(w)
    for v in vues:
        image = np.where(v.utile, v.clarte, np.nan).astype(np.float32)
        a, b = v.photo.projeter(v.centre[0] + c.x, v.centre[1] + c.y, v.hsp - w)
        lu = cv2.remap(image, a.astype(np.float32), b.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)
        p = v.vus(w, n)
        p, bon = p / np.median(p[p > 0]), np.isfinite(lu) & (p > 0)
        somme, combien = somme + np.where(bon, lu * p, 0), combien + np.where(bon, p, 0)
    return somme / np.maximum(combien, 1e-9), combien


def _sans_le_lent(x: np.ndarray, vu: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Chaque rang sans ce qui change lentement autour du centre : la lumière de la pièce ; 0 où l'on n'a rien vu."""
    lent = np.stack([np.ones(len(a))] + [f(k * a) for k in (1, 2, 3) for f in (np.cos, np.sin)])
    m = np.einsum("rt,at,bt->rab", vu, lent, lent) + (1e-6 + 1e-3 * vu.sum(1))[:, None, None] * np.eye(len(lent))
    return np.where(vu > 0, x - np.linalg.solve(m, np.einsum("rt,at->ra", vu * x, lent)[..., None])[..., 0] @ lent, 0)


def demarrer(c: Carte, ciel: Ciel, vues: list[Vue], profil: np.ndarray, forces=(0.0, 0.04, 0.08, 0.12, 0.17, 0.23, 0.30)) -> tuple[np.ndarray, float]:
    """(le départ, sa force) : le profil moyen, plus haut là où le dessin est clair en moyenne ; de combien, la photo le dit."""
    plat = np.repeat(profil[:, None], c.tour, 1)
    x, combien = _clartes(c, vues, plat)
    q, clair = c.depuis(plat), c.depuis(_sans_le_lent(x, (combien > 0).astype(float), c.a))
    essais = [(comparer(c, ciel, vues, np.maximum(q + f * clair, 0)), f) for f in forces]
    f = min(essais)[1]
    return np.maximum(q + f * clair, 0), f


def ajuster(c: Carte, ciel: Ciel, vues: list[Vue], q: np.ndarray, profil: np.ndarray, sur: float, tours: int = 8, dit=None) -> tuple[np.ndarray, list[float]]:
    """Corrige la carte tour après tour. `profil` : la hauteur moyenne supposée de chaque rang, à `sur` mètres près."""
    n, nv = c.n, len(vues)
    couleurs, liens = [(i, j) for i in range(COULEURS) for j in range(COULEURS)], c.liens()
    bord = np.concatenate([np.arange(c.debuts[i], c.debuts[i + 1]) for i in range(len(c.rangs)) if c.rangs[i] > c.rayon - 0.5 * c.maille])
    rang = np.repeat(np.arange(len(c.rangs)), c.colonnes)
    prevu = np.interp(c.rangs, c.r, profil)
    pas, frein, restes = min(0.0015, 0.2 * c.maille), 1.0, [comparer(c, ciel, vues, q)]
    raide = np.zeros(n)
    for ou, p in liens:
        raide += np.bincount(ou.ravel(), np.tile(p ** 2, len(ou)), n)
    raide[bord] += 1e6
    libres = 8 + len(ESSAI)  # ce que chaque photo a d'inconnu : sa lumière, sa place
    for tour in range(tours):
        w = c.pleine(q)
        droites, lus = [], []
        colonnes = [[] for _ in vues]
        for i, j in couleurs:
            w2 = c.pleine(q + pas * c.une_sur(i, j))
            n2 = c.normales(w2)
            base = lumieres(n2) * ciel.ouvert(w2)
            for v, suite in zip(vues, colonnes):
                (image,), _ = v.etaler(w2, v.vus(w2, n2, v.voyait), [np.tensordot(v.lumiere, base, 1)])
                suite.append((image[v.m] - (v.clarte[v.m] - v.e)) / pas)
        nn = c.normales(w)
        base = lumieres(nn) * ciel.ouvert(w)
        for v, suite in zip(vues, colonnes):
            jac, r, a = np.stack(suite, -1), np.hypot(v.x, v.y), np.arctan2(v.y, v.x) % (2 * np.pi)
            ou = np.stack([c.laquelle(r, a, i, j) for i, j in couleurs], -1)
            jac[ou < 0] = 0
            plein, p = np.tensordot(v.lumiere, base, 1), v.vus(w, nn, v.voyait)
            bouge = [(v.etaler(w, p, [plein], v.donnee.tourner(v.centre, v.hsp, v.place + d))[0][0][v.m] - (v.clarte[v.m] - v.e)) / d.sum() for d in np.diag(ESSAI)]
            droites.append(np.hstack([v.a, np.stack(bouge, -1)]))  # (la lumière et la place de la photo se corrigent avec la carte)
            lus.append((jac, np.maximum(ou, 0)))
        s2 = max(JUSTE ** 2, restes[-1])
        poids = [v.p / s2 for v in vues]
        cote = np.tile(np.r_[np.full(8, 1 / MEME_JOUR ** 2), 1 / BOUGE ** 2], nv)
        jours = np.array([v.lumiere for v in vues])
        ecarts = np.concatenate([np.r_[jour - jours.mean(0), v.place] for jour, v in zip(jours, vues)])

        def tirer(x, lus=lus, poids=poids, droites=droites):
            return np.concatenate([sum(np.bincount(ou.ravel(), (jac * (p * e)[:, None]).ravel(), n) for (jac, ou), p, e in zip(lus, poids, x)),
                                   *(d.T @ (p * e) for d, p, e in zip(droites, poids, x))])

        def pousser(z, lus=lus, droites=droites):
            return [(jac * z[ou]).sum(1) + d @ z[n + libres * k:n + libres * (k + 1)] for k, ((jac, ou), d) in enumerate(zip(lus, droites))]

        def ordinaire(z, vise=0.0, cote=cote):
            y = np.zeros(n + libres * nv)
            for ou, p in liens:
                y[:n] += np.bincount(ou.ravel(), ((z[ou] @ p)[:, None] * p).ravel(), n)
            y[:n] += ((np.bincount(rang, z[:n], len(c.rangs)) / c.colonnes - vise) / sur ** 2 / c.colonnes)[rang]
            y[bord] += 1e6 * z[bord]
            y[n:] = cote * z[n:]
            return y

        def pareil(z):
            return np.r_[c.pareilles(z[:n]), z[n:]]

        diag = pareil(np.concatenate([sum(np.bincount(ou.ravel(), (jac ** 2 * p[:, None]).ravel(), n) for (jac, ou), p in zip(lus, poids)),
                                      *((d ** 2 * p[:, None]).sum(0) for d, p in zip(droites, poids))]))
        droite = pareil(tirer([v.e for v in vues]) - ordinaire(np.r_[q, ecarts], prevu))
        for _ in range(4):
            mu = frein * (0.02 * diag + np.r_[np.full(n, 1 / 0.015 ** 2), np.tile(np.r_[np.ones(8), 0.2 / ESSAI ** 2 * 0.04], nv)])
            z = _conjugue(lambda t, mu=mu: pareil(tirer(pousser(t)) + ordinaire(t)) + mu * t, droite, 1 / (diag + mu + np.r_[raide, cote]))
            q2 = np.maximum(q + np.clip(z[:n], -0.010, 0.010), 0)
            q2[bord] = 0
            avant = [(v.place, v.lumiere) for v in vues]
            for k, v in enumerate(vues):
                v.placer(v.place + np.clip(z[n + libres * k + 8:n + libres * (k + 1)], -3 * ESSAI, 3 * ESSAI))
            reste = comparer(c, ciel, vues, q2)
            if reste < 1.01 * restes[-1]:
                break
            frein *= 6
            for v, (place, jour) in zip(vues, avant):
                v.placer(place)
                v.lumiere = jour
        else:
            comparer(c, ciel, vues, q)
            break
        gain, q, frein = 1 - reste / restes[-1], q2, max(0.3, frein / 2)
        restes.append(reste)
        if dit:
            dit(tour, math.sqrt(reste), 1000 * float(np.abs(z[:n]).mean()), q)
        if gain < 0.012 and tour > 1:
            break
    return q, restes


def _conjugue(applique, droite: np.ndarray, inverse: np.ndarray, tours: int = 90) -> np.ndarray:
    """La solution de applique(z) = droite, par gradient conjugué."""
    z, r = np.zeros_like(droite), droite.copy()
    s = inverse * r
    p, rs = s.copy(), float(r @ s)
    fin = 1e-5 * rs
    for _ in range(tours):
        ap = applique(p)
        k = rs / float(p @ ap)
        z, r = z + k * p, r - k * ap
        s = inverse * r
        neuf = float(r @ s)
        if neuf < fin:
            break
        p, rs = s + neuf / rs * p, neuf
    return z


def relever(photos: list[Photo], rayon: float, hsp: float, profil, nombre=1, sur: float = 0.006, mailles=MAILLES, tours=(6, 6, 6), miroir=False, dit=None) -> Relief:
    """Le relief d'une rosace. `photos` : déjà placées autour d'elle, son centre à l'origine (moteur/place_rosace.py) ; `profil` : rayon (m) → de combien elle descend
    en moyenne sous le plafond, à `sur` mètres près ; `nombre` : combien de fois le dessin se répète (ou une fonction du rayon) ; `miroir` : il est son propre reflet, l'axe
    à l'angle 0."""
    moyen = np.array([max(0.0, float(profil(r))) if r < rayon else 0.0 for r in np.arange(CENTRE, rayon + 0.012, FIN)])
    q, restes, force, avant, places = None, [], 0.0, None, [np.zeros(6) for _ in photos]
    for maille, gros, combien in zip(mailles, GROS[-len(mailles):], tours):
        c = Carte(rayon, nombre if callable(nombre) else lambda r: nombre, maille, miroir)
        ciel, vues = Ciel(c), [Vue(p, c, (0.0, 0.0), hsp, gros) for p in photos]
        for v, place in zip(vues, places):
            v.placer(place)
        if q is None:
            q, force = demarrer(c, ciel, vues, moyen)
        else:
            q = c.depuis(avant.pleine(q))
        q, suite = ajuster(c, ciel, vues, q, moyen, sur, combien, dit=dit)
        restes += [math.sqrt(s) for s in suite]
        avant, places = c, [v.place for v in vues]
    return Relief(c, q, vues, restes, force)


def _bord(r: np.ndarray, haut: np.ndarray) -> float:
    """Où la rosace s'arrête : au milieu de la rampe que la carte a faite de sa marche, s'il y en a une ; sinon là où le plafond est nu."""
    fin = int(np.nonzero(haut > BORD)[0][-1])
    pente = -np.gradient(haut, r)
    ici = [k for k in range(1, min(fin + 1, len(r) - 1)) if r[k] > r[fin] - RAMPE]
    raide = max(MARCHE, 0.5 * max(pente[k] for k in ici))
    marches = [k for k in ici if pente[k] >= raide and pente[k] == pente[k - 1:k + 2].max()]
    if not marches:
        return float(r[fin]) + FIN
    k = marches[-1]  # (la plus au large)
    a, b, c = pente[k - 1:k + 2]
    return float(r[k] + (r[k + 1] - r[k]) * np.clip(0.5 * (a - c) / min(a - 2 * b + c, -1e-9), -1, 1))


def ecrire(relief: Relief, echelle: float = 1.0, tourne: float = 0.0) -> dict:
    """Ce relief, agrandi d'`echelle`, tel que le garde le logement (moteur/logement.py, Rosace) : {diametre, epaisseur, releve}. `tourne` : où est, dans la pièce, l'angle 0 de
    sa carte (degrés). Là où les photos montrent à peine le
    dessin (sous la lampe, dans son ombre), il n'y en a pas : un anneau lisse, à la hauteur moyenne. Un dessin de quelques dixièmes de millimètre n'est que le grain de la photo : lisse aussi."""
    c, w = relief.carte, relief.hauteurs.copy()
    nombre = int(np.gcd.reduce(c.fois))
    vu = sum((_clartes(c, [v], w)[1] > 0.05).mean(1) for v in relief.vues)
    grain = w.var(1) / (w.var(1) + GRAIN ** 2)
    dessin = (np.clip((vu / vu.max() - 0.6) / 0.2, 0, 1) * grain)[:, None]
    haut = w.mean(1)
    w = np.maximum(haut[:, None] + dessin * (w - haut[:, None]) / TROUVE, 0)
    rayon = min(c.rayon, _bord(c.r, haut))
    n, epaisseur, lignes = max(4, round(rayon / FIN)), float(w.max()), []
    for r in (np.arange(n) + 0.5) / n * rayon:
        points = max(4, math.ceil(2 * math.pi * r / nombre / FIN))
        a = 2 * np.pi * np.arange(points) / points / nombre
        r = max(r, float(c.r[0]))
        hs = c.lire(w, r * np.cos(a)[None], r * np.sin(a)[None])[0]
        lignes.append("".join(f"{round(255 * min(1.0, max(0.0, float(h) / epaisseur))):02x}" for h in hs))
    return {"diametre": round(2 * rayon * echelle, 4), "epaisseur": round(epaisseur * echelle, 4), "releve": {"lignes": lignes, "nombre": nombre, "tourne": round(tourne, 2)}}
