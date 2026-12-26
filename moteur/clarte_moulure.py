"""LA CLARTÉ EN TRAVERS D'UNE CORNICHE (26/12/2026) : de quoi replacer ses lignes à un ou deux millimètres. Vaut pour toute moulure droite entre un mur et un plafond.

Sur une photo d'annonce, un pixel couvre six à neuf millimètres : une ligne nommée à l'œil n'est placée qu'à cela près, et l'on peut se tromper de ligne sur toutes les photos à la
fois. Mais un mur montre la même corniche sur un mètre ou plus : la MOYENNE le long du mur ôte le bruit et, comme la corniche est penchée dans l'image, chaque hauteur y est vue à
toutes les places du pixel. On lit donc plus fin que le pixel. En face, la clarté que montrerait la coupe mesurée, éclairée par les fenêtres du plan : si une ligne est mal placée,
les deux courbes ont la même bosse, l'une à côté de l'autre.

C'est l'ŒIL qui replace. Régler la coupe toute seule sur cette clarté a été essayé et écarté (26/12/2026) : les courbes s'accordent à 1 %, mais plusieurs coupes donnent la même
clarté, et les lignes n'en sont pas mieux placées.

    trancher(morceau, coupe, …) → ce que montre chaque mètre de mur ;  dire(tranches, traits, …) → ce que montrerait cette coupe
    coins(traits) → où finit chaque trait ;  replacer(traits, {rang: place}) → les mêmes faces, leurs coins ailleurs ;  montrer(…) → l'image à regarder

On regarde la coupe dans le plan qui coupe à 45° l'angle du mur et du plafond, comme moteur/relief_frise.py : t en travers (t < 0 : le mur ; t > 0 : le plafond), w l'avancée.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from moteur import moulures
from moteur.relief_frise import PLATRE, R2, RENVOI, Morceau, deplier

Trait = tuple[str, float, float]  # (forme, long le long du mur, avance), en mètres
RANG, FIN = 0.001, 0.0015  # m : d'une hauteur lue à la suivante ; la taille des facettes éclairées
AUTOUR, LOIN = 0.025, 0.30  # m : ce que l'on lit du mur et du plafond nus, de part et d'autre ; jusqu'où ils renvoient de la lumière à la corniche
TRANCHE = 1.0  # m de mur
FLOU = 0.60  # pixel : le flou d'une photo
RENVOIS = (0.12, 0.25, 0.5, 1.0, 2.0)  # ce que la pièce renvoie, comparé à une pièce toute blanche
GLISSE, PENCHE, SUITE = (np.arange(-9, 9.01, 0.5), 3.0), (np.arange(-3, 3.01, 0.5), 1.0), (np.arange(-0.6, 0.61, 0.1), 0.3)
# pixels : de combien une photo peut être mal calée en travers, et de combien d'ordinaire ; de même, d'un bout à l'autre du mur ; de même, chaque mètre à part
DOUTE = 0.03  # part de clarté : ce que la lumière calculée ne sait pas dire
# de combien, d'ordinaire, la clarté du mur, du plafond et de la frise s'écarte de celle du plâtre de la corniche ; de combien elle change d'un bord à l'autre
PEINTURES = (0.05, 0.05, 0.3, 0.5, 0.5, 0.3)


@dataclass
class Tranche:
    """Un mètre de corniche sur une photo : à chaque hauteur t, sa clarté moyenne (1 : celle de toute la tranche ; NaN : cachée), et d'où elle est vue et éclairée."""

    nom: str
    photo: object = field(repr=False)
    s: float
    t: np.ndarray = field(repr=False)
    clarte: np.ndarray = field(repr=False)
    fenetres: list = field(default_factory=list, repr=False)

    def en_travers(self, t: np.ndarray, w: np.ndarray) -> np.ndarray:
        """Où tombe un point de la coupe, en pixels, en travers de la corniche telle que la photo la montre."""
        u, v = self.photo.projeter(np.full_like(t, self.s), (w + t) * R2, (t - w) * R2)
        a, b = (np.array(self.photo.projeter(np.array([self.s + d]), np.zeros(1), np.zeros(1))).ravel() for d in (-0.05, 0.05))
        x, y = (b - a) / np.linalg.norm(b - a)
        y = v * x - u * y
        return y if y[-1] > y[0] else -y


def traits_en_metres(profil: dict) -> list[Trait]:
    kx, ky = (profil[k] / (sum(t.get(n, 0.0) for t in profil["traits"]) or 1.0) for k, n in (("hauteur", "long"), ("avancee", "avance")))
    return [(t["forme"], t["long"] * kx, t.get("avance", 0.0) * ky) for t in profil["traits"]]


def coins(traits: list[Trait]) -> tuple[np.ndarray, np.ndarray]:
    """(t, w) des bouts de chaque trait, du mur au plafond : un de plus que de traits."""
    long, avance = (np.r_[0.0, np.cumsum([q[k] for q in traits])] for k in (1, 2))
    return (avance - (long[-1] - long)) * R2, (avance + (long[-1] - long)) * R2


def replacer(traits: list[Trait], places: dict[int, float]) -> list[Trait]:
    """La même coupe, dont le coin de chaque rang dit tombe à cette nouvelle place en t (m) ; les autres suivent, les deux bouts restent s'ils ne sont pas dits. Chaque face garde sa
    pente ; ce qui manque alors pour rejoindre le plafond est réparti sur toutes."""
    t, w = coins(traits)
    places = {0: float(t[0]), len(traits): float(t[-1]), **places}
    ordre = sorted(places)
    if any(places[b] <= places[a] for a, b in zip(ordre, ordre[1:])) and all(t[b] > t[a] for a, b in zip(ordre, ordre[1:])):
        raise ValueError("deux lignes échangeraient leurs places : " + ", ".join(f"{k} à {1000 * places[k]:.1f} mm" for k in ordre))
    neuf = np.interp(np.arange(len(t)), ordre, [places[k] - t[k] for k in ordre]) + t
    dt, pentes = np.diff(neuf), np.diff(w)
    dw = np.where(np.abs(np.diff(t)) > 0.2 * np.abs(pentes), pentes * dt / np.where(np.diff(t) == 0, 1.0, np.diff(t)), pentes)  # (une face vue par la tranche garde sa taille)
    haut = abs(neuf[0]) + np.r_[0.0, np.cumsum(dw)]
    long = np.r_[0.0, np.cumsum(np.hypot(dt, dw))]
    haut += (abs(neuf[-1]) - haut[-1]) * long / long[-1]
    e, d = (haut + neuf) * R2, (haut - neuf) * R2  # (l'écart au mur, la distance au plafond)
    return [(forme, float(d[k] - d[k + 1]), float(e[k + 1] - e[k])) for k, (forme, _, _) in enumerate(traits)]


def coupe(traits: list[Trait]) -> list[tuple[float, float]]:
    points = moulures.profil_brut(traits)
    haut = max(h for h, _ in points)
    return [(e, haut - h) for h, e in points]


def bornes(traits: list[Trait]) -> tuple[float, float]:
    """D'où à où, en t, le plâtre dépasse du mur et du plafond nus."""
    t = np.arange(-0.6, 0.6, 0.0005)
    plein = t[deplier(coupe(traits), t) - np.abs(t) > 2e-4]
    return float(plein[0]), float(plein[-1])


def trancher(m: Morceau, traits: list[Trait], pas: float | None = None) -> list[Tranche]:
    """Cette bande de photo, mètre par mètre, dépliée sur la coupe mesurée. `pas` : d'un motif de la frise au suivant (une tranche en montre alors un nombre entier)."""
    (debut, fin), pas, (bas, haut) = m.bouts, pas or 0.05, bornes(traits)
    long = fin - debut - 0.04
    combien = max(1, round(long / TRANCHE))
    large = max(1, math.floor(long / combien / pas + 1e-6)) * pas
    t = np.arange(bas - AUTOUR, haut + AUTOUR + 1e-9, RANG)
    w, lineaire = deplier(coupe(traits), t)[:, None], (m.photo.gris.astype(np.float32) / 255) ** 2.2
    vu = np.ones(m.photo.gris.shape, np.float32) if m.photo.cache is None else cv2.erode((~m.photo.cache).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32)
    sortie = []
    for k in range(combien):
        milieu = debut + 0.02 + (k + 0.5) * long / combien
        s, tt = np.meshgrid(milieu + np.linspace(-0.5, 0.5, max(8, round(large / 0.004)), endpoint=False) * large, t)
        ou = [q.astype(np.float32) for q in m.photo.projeter(s, (w + tt) * R2, (tt - w) * R2)]
        x, bon = (cv2.remap(q, *ou, mode, borderValue=0) for q, mode in ((lineaire, cv2.INTER_CUBIC), (vu, cv2.INTER_LINEAR)))
        bon = bon > 0.99
        assez = bon.mean(1) > 0.5
        if assez.mean() > 0.8:
            clarte = np.where(assez, (x * bon).sum(1) / np.maximum(bon.sum(1), 1), np.nan)
            sortie.append(Tranche(f"{m.nom}, {k + 1}/{combien}", m.photo, milieu, t, clarte / np.nanmean(clarte), list(m.fenetres)))
    return sortie


class Lumiere:
    """La coupe en facettes : ce que chacune voit de la pièce, ce que chacune reçoit des autres."""

    def __init__(self, t: np.ndarray, w: np.ndarray):
        self.noeuds = t, w
        dt, dw = np.diff(t), np.diff(w)
        self.long = np.hypot(dt, dw)
        self.t, self.w, self.nt, self.nw = 0.5 * (t[1:] + t[:-1]), 0.5 * (w[1:] + w[:-1]), -dw / self.long, dt / self.long
        a, b = self.t - self.t[:, None], self.w - self.w[:, None]
        loin, monte, n = np.maximum(np.hypot(a, b), 1e-9), np.arctan2(b, np.abs(a)), len(self.t)
        droite, gauche = np.where(a > 0, monte, -np.pi), np.where(a < 0, monte, -np.pi)
        jusque = lambda q: np.hstack([np.full((n, 1), -np.pi), np.maximum.accumulate(q, 1)[:, :-1]])  # noqa: E731
        voit = (droite >= jusque(droite) - 1e-9) & (a > 0) | (gauche >= jusque(gauche[:, ::-1])[:, ::-1] - 1e-9) & (a < 0)
        self.bas, self.haut = droite.max(1), np.pi - gauche.max(1)  # (la pièce se voit entre ces deux angles, comptés depuis l'axe des t)
        self.bas[-1], self.haut[0] = -np.pi / 4 if self.bas[-1] < -3 else self.bas[-1], np.pi if self.haut[0] > 6 else self.haut[0]
        face = np.arctan2(self.nw, self.nt)
        ouvert = 0.5 * np.clip(np.sin(np.clip(self.haut - face, -np.pi / 2, np.pi / 2)) - np.sin(np.clip(self.bas - face, -np.pi / 2, np.pi / 2)), 0, None)
        f = np.clip((self.nt[:, None] * a + self.nw[:, None] * b) / loin, 0, None) * np.clip(-(self.nt * a + self.nw * b) / loin, 0, None)
        f *= voit * self.long / (2 * np.maximum(loin, 0.5 * self.long))
        total = f.sum(1)
        f *= np.where(total > 1e-6, np.minimum(1 - ouvert, 1.0) / np.maximum(total, 1e-6), 0.0)[:, None]
        self.renvoyer = np.linalg.inv(np.eye(n) - PLATRE * f)
        self.ouvert = ouvert * (1 - 0.3 * (self.nt - self.nw) * R2)  # (le sol, plus éclairé que le plafond, renvoie mieux)

    def vers(self, dt, dw) -> np.ndarray:
        """1 si rien ne cache à chaque facette ce qui est dans cette direction."""
        angle = np.arctan2(dw, dt)
        return np.clip(0.5 + (angle - self.bas) / 0.05, 0, 1) * np.clip(0.5 + (self.haut - angle) / 0.05, 0, 1)

    def jour(self, fenetres, s: float) -> np.ndarray:
        """Ce qui vient droit des fenêtres que l'on voit à s mètres le long du mur."""
        e, z, recu = (self.w + self.t) * R2, (self.t - self.w) * R2, np.zeros_like(self.t)
        for x, y, h, cap, m2, *vue in fenetres:
            if vue and not vue[0] <= s <= vue[1]:
                continue
            large = math.sqrt(m2 / 1.5)
            for i in (-1 / 3, 0, 1 / 3):
                for j in (-1 / 3, 0, 1 / 3):
                    ds, de, dz = x - s - math.sin(cap) * i * large, y + math.cos(cap) * i * large - e, h + 1.5 * large * j - z
                    loin = np.sqrt(ds * ds + de * de + dz * dz)
                    dt, dw = (de + dz) * R2 / loin, (de - dz) * R2 / loin
                    face = np.clip(-(ds * math.cos(cap) + de * math.sin(cap)) / loin, 0, None)
                    recu += np.clip(self.nt * dt + self.nw * dw, 0, None) * self.vers(dt, dw) * face * m2 / (math.pi * loin ** 2) / 9
        return recu


def _a_gauche(x: np.ndarray) -> np.ndarray:
    """La part d'une cloche qui est à gauche de x."""
    return 0.5 * (1 + np.sign(x) * np.sqrt(1 - np.exp(-2 / np.pi * x * x)))


@dataclass
class Dite:
    """Ce qu'une tranche montrerait de la coupe : sa clarté aux mêmes hauteurs ; de combien la photo la montre plus loin en t (m) ; ce qui les sépare (part de clarté)."""

    clarte: np.ndarray = field(repr=False)
    decale: float
    ecart: float


def dire(tranches: list[Tranche], traits: list[Trait], frise: tuple[float, float] | None = None) -> list[Dite]:
    """Ce que chaque tranche montrerait de cette coupe. `frise` : d'où à où, en t, va sa frise s'il y en a une (son dessin l'assombrit : elle a sa propre clarté). Le mur, le plafond et
    la corniche ont chacun leur peinture ; chaque photo peut être mal calée en travers de quelques pixels ; ce que la pièce renvoie est le même pour toutes."""
    (bas, haut), points = bornes(traits), coupe(traits)
    dedans = np.arange(bas - 0.012, haut + 0.012, FIN)
    pres = np.cumsum(FIN * 1.35 ** np.arange(1, 40))
    fin = np.concatenate([dedans[0] - pres[pres < LOIN][::-1], dedans, dedans[-1] + pres[pres < LOIN]])
    l = Lumiere(fin, deplier(points, fin))
    # ce que chaque facette est : du mur, de la corniche, du plafond, de la frise ; et, pour la corniche et la frise, de quel côté
    platre = np.clip((l.w - np.abs(l.t)) / 0.001, 0, 1)
    orne = np.zeros_like(platre) if frise is None else platre * np.clip((l.t - frise[0]) / 0.002, 0, 1) * np.clip((frise[1] - l.t) / 0.002, 0, 1)
    x = np.clip((l.t - bas) / (haut - bas), 0, 1) - 0.5
    x2 = np.zeros_like(x) if frise is None else (l.t - 0.5 * sum(frise)) / (frise[1] - frise[0])
    quoi = np.stack([(1 - platre) * (l.t < 0), platre - orne, (1 - platre) * (l.t > 0), orne, (platre - orne) * x, (platre - orne) * (6 * x * x - 0.5), orne * x2], 1)
    bride = np.array([[1, -1, 0, 0, 0, 0, 0], [0, -1, 1, 0, 0, 0, 0], [0, -1, 0, 1, 0, 0, 0], *np.eye(7)[4:]]) / np.array(PEINTURES)[:, None] * DOUTE
    lues = []
    for c in tranches:  # (de l'image à la coupe : la part de chaque facette dans chaque pixel, tous les dixièmes de pixel)
        surface, y, ici = sum(f[4] for f in c.fenetres) or 10.0, c.en_travers(*l.noeuds), c.en_travers(c.t, deplier(points, c.t))
        cam = c.photo.appareil
        de, dz = cam[1] - (l.w + l.t) * R2, cam[2] - (l.t - l.w) * R2
        fins = np.arange(ici.min() + GLISSE[0][0] - 0.2, ici.max() + GLISSE[0][-1] + 0.2, 0.1)
        part = np.clip(_a_gauche((y[1:] - fins[:, None]) / FLOU) - _a_gauche((y[:-1] - fins[:, None]) / FLOU), 0, None) * l.vers((de + dz) * R2, (de - dz) * R2) * (y[1:] > y[:-1])
        part /= np.maximum(part.sum(1), 1e-9)[:, None]
        du_jour, de_la_piece = (part @ (quoi * (l.renvoyer @ q)[:, None]) for q in (l.jour(c.fenetres, c.s), RENVOI * surface * l.ouvert))
        lues.append((c, ici, fins, np.isfinite(c.clarte), du_jour, de_la_piece))

    def essayer(renvoi: float) -> list[Dite]:
        siens, sortie = [_Essai(c, du_jour + renvoi * de_la_piece, ici, fins, bon, bride) for c, ici, fins, bon, du_jour, de_la_piece in lues], []
        for photo in dict.fromkeys(id(c.photo) for c in tranches):  # (le long d'un mur, une photo mal calée l'est de plus en plus, ou de moins en moins : jamais d'un coup)
            ici = [q for q in siens if id(q.c.photo) == photo]
            x = np.array([q.c.s for q in ici])
            x = (x - 0.5 * (x[0] + x[-1])) / max(x[-1] - x[0], 1e-9)
            notes = [np.array([q.note(g) for g in GLISSE[0]]) for q in ici]
            _, a, b = min((sum(float(np.interp(a + b * k, GLISSE[0], n)) for k, n in zip(x, notes)) + (a / GLISSE[1]) ** 2 + (b / PENCHE[1]) ** 2, a, b)
                          for a in GLISSE[0] for b in (PENCHE[0] if len(ici) > 1 else (0.0,)))
            sortie += [q.dite(a + b * k + min(SUITE[0], key=lambda d: q.note(a + b * k + d) + (d / SUITE[1]) ** 2)) for q, k in zip(ici, x)]
        return sortie

    return min((essayer(r) for r in RENVOIS), key=lambda dites: sum(d.ecart ** 2 for d in dites))


class _Essai:
    """Une tranche, et ce qu'elle montrerait de la coupe si la photo était décalée de g pixels en travers."""

    def __init__(self, c: Tranche, a: np.ndarray, ici: np.ndarray, fins: np.ndarray, bon: np.ndarray, bride: np.ndarray):
        self.c, self.a, self.ici, self.fins, self.bon, self.bride = c, a, ici, fins, bon, bride

    def _regler(self, g: float) -> tuple[np.ndarray, float, float]:
        b = np.stack([np.interp(self.ici + g, self.fins, q) for q in self.a.T], 1)
        b /= max(float(b[self.bon][:, :4].sum(1).mean()), 1e-12)
        x, y = np.vstack([b[self.bon], self.bride]), np.r_[self.c.clarte[self.bon], np.zeros(len(self.bride))]
        peintures = np.linalg.solve(x.T @ x + 1e-9 * np.eye(x.shape[1]), x.T @ y)
        return b @ peintures, float((((b @ peintures - self.c.clarte)[self.bon]) ** 2).mean()), float(((self.bride @ peintures) ** 2).sum())

    def note(self, g: float) -> float:
        _, ecart, loin = self._regler(g)
        return (ecart * (self.ici[-1] - self.ici[0]) + loin) / DOUTE ** 2

    def dite(self, g: float) -> Dite:
        clarte, ecart, _ = self._regler(g)
        return Dite(clarte, float(g * (self.c.t[-1] - self.c.t[0]) / (self.ici[-1] - self.ici[0])), math.sqrt(ecart))
