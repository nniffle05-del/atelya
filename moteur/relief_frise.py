"""LE RELIEF D'UNE FRISE, PRIS SUR LES PHOTOS (26/12/2026). La même idée que pour une rosace (moteur/relief_photo.py), le long d'un mur au lieu d'un tour.

Une corniche à frise est une forme connue (sa coupe, mesurée par outils/lecture_photos/preparer_moulures.py) à laquelle s'ajoute, sur l'un de ses traits, un dessin qui se
répète. On la regarde dans le plan qui coupe à 45° l'angle du mur et du plafond : s le long du mur, t en travers (t < 0 : le mur ; t > 0 : le plafond), w de combien le
plâtre avance vers la pièce (le mur et le plafond nus : w = |t|). Une photo d'annonce en montre très peu : un motif de vingt centimètres y tient sur vingt-cinq pixels de long et
cinq de haut. Mais elle le montre dix ou vingt fois de suite, et les autres photos le montrent aussi, éclairé et vu d'ailleurs. D'où la méthode :

1. SUIVRE LA FRISE sur chaque photo, motif par motif : l'appareil n'est connu qu'à une fraction de degré près, et une frise se pose par morceaux mis bout à bout. D'un bout à
   l'autre d'un mur, elle glisse de quelques centimètres en travers, et chaque motif tombe quelques millimètres avant ou après sa place.
2. NE GARDER QUE CE QUI SE RÉPÈTE : ce qui revient une, deux, trois… fois par motif, à chaque hauteur (ses ondes). Le reste (un mur qui va de la fenêtre à l'ombre, un trait lisse
   et ses reflets) n'est pas le dessin.
3. LA LUMIÈRE VIENT DES FENÊTRES DU PLAN. Tous les motifs d'un mur regardent du même côté : un dessin clair est peut-être une bosse, peut-être le flanc d'un creux tourné vers la
   fenêtre. Le plan tranche : il dit où sont les fenêtres. Reste à savoir ce que la pièce renvoie : un seul nombre, celui qui accorde le mieux les photos entre elles.
4. TOUTES LES PHOTOS À LA FOIS. Un relief si bas répond en proportion : on mesure, sur chaque photo, ce que change un peu de relief à chaque hauteur ; un seul système donne alors
   celui qui les explique toutes, et où commence le motif sur chacune. Chaque photo est jugée sur ce que les AUTRES en disent : celle que les autres ne disent pas est écartée.
5. UN DÉCOR EST UN FOND PLAT ET DES FORMES AUX BORDS NETS : ce que les photos ne montrent pas (tout ce qui est plus fin que leurs pixels) vient de là, et de rien d'autre.
6. SA PROFONDEUR : celle dont la photo calculée aurait le contraste des vraies, sachant que le plâtre blanc se renvoie sa lumière (un creux deux fois plus profond n'est pas deux
   fois plus sombre). Puis, à chaque hauteur, des creux plus profonds là où la frise est plus sombre EN MOYENNE que ne le dit le calcul : les trous trop fins d'un feuillage ne se
   voient pas un par un, mais ils assombrissent leur rangée. Le dessus du décor, lui, ne bouge pas.

    relever(morceaux, coupe, zone, pas) → Frise : un pas de son relief
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import cv2
import numpy as np

from moteur import moulures
from moteur.relief_photo import FLOU, Photo, _bosse, etaler

R2 = math.sqrt(0.5)
# la frise suivie sur une photo
LENT = (0.30, 1.6)  # m ; pas : ce qui change plus lentement que cela le long du mur n'est pas le dessin
PAS, PLI = np.arange(0.94, 1.0601, 0.0025), np.arange(-0.4, 0.41, 0.05)  # les pas que l'on essaie sur une bande ; de combien (en pas) il y change d'un bout à l'autre
SUIVIES = np.arange(1, 11)  # les ondes qui servent à suivre la frise
RANG, AILLEURS = 0.002, 0.080  # m : d'une hauteur à la suivante, quand on suit la frise ; jusqu'où on la cherche, de part et d'autre de la coupe (un degré, à quatre mètres)
PRESENT = 0.10  # part de sa force la plus grande : là où le dessin se voit encore
SUITE, JOINT, SERRES = 0.003, (4.0, 0.003), 16.0  # m : de combien un motif tombe d'ordinaire à côté de la suite du précédent ; ce que coûte un joint, où il saute ; points qui se répètent
PENCHE = ((0.0, 0.030), (0.0, 0.015), (0.0, 0.004))  # m : de combien la frise paraît plus haut ou plus bas que la coupe ne le dit : partout, d'un bout à l'autre, au milieu
TRAVERS, BRIDE = RANG * np.arange(-8, 9), 0.004  # m : la même chose, une fois la frise suivie, d'une photo à l'autre ; de combien d'ordinaire
# la photo que l'on aurait d'un relief
ONDES, MAILLE = np.arange(1, 15), 0.004  # ce qui se répète 1 à 14 fois par pas ; m : d'un rang du relief au suivant, en travers
FIN, AUTOUR = 0.0025, 0.030  # m : le pas de la carte ; ce qu'elle montre de la corniche de part et d'autre de sa frise
ALENTOUR = (0.003, 0.006, 0.010, 0.016, 0.024, 0.035, 0.050)  # m : jusqu'où un relief cache la pièce ou fait de l'ombre au plâtre d'à côté
PLATRE, VOISIN = 0.80, 0.010  # ce que le plâtre peint renvoie de la lumière qu'il reçoit ; m : d'où un creux en reçoit de ses propres bords
RENVOI = 1.8 / 156  # par m² de fenêtre : ce qu'une pièce toute blanche renvoie de leur lumière
RENVOIS, D_ORDINAIRE = (0.06, 0.12, 0.25, 0.5, 1.0, 1.7, 3.0), 0.7  # ce que la vraie pièce renvoie, comparé à elle : du sombre au très clair (et ce que l'agence a fait de la photo) ; d'ordinaire
RARE = 0.01  # ce que doit gagner l'accord des photos pour croire une pièce deux fois plus claire, ou plus sombre, que d'ordinaire (quatre fois : quatre fois plus)
# le relief qui les explique toutes
PENTE = 0.4  # d'un décor ordinaire
DEBUTS = np.arange(200) / 200  # où peut commencer le motif (part d'un pas)
MEME_PAS, SE_VOIT = 0.045, 0.10  # une bande dont le pas s'écarte plus que cela de celui des autres, ou dont si peu se répète, ne montre pas la frise
ACCORD = 0.3  # une photo qui ressemble moins que cela à ce que les autres en disent est écartée
ECRAN = 2.2  # une photo resserre d'autant les contrastes de ce qu'elle montre
PROFONDEURS = np.array([0.7, 1.0, 1.5, 2.2, 3.2, 4.5, 6.5])  # fois le relief trouvé : celles que l'on essaie
MANQUE = 1.3  # sur des frises inventées, éclairées comme on le sait, le relief ainsi trouvé était d'un quart trop plat
SAILLIE, CREUX = 0.3, 0.6  # un ornement n'est jamais plus épais que cette part de sa largeur (il ne sortirait pas du moule) ; la part du relief qui passe sous le trait mesuré
TROUS = (0.008, 0.4, 0.03)  # m : d'une hauteur à la suivante, où les creux du décor peuvent être plus profonds ; de combien d'ordinaire (logarithme) ; ce que vaut la clarté moyenne
NETTE, BORD = 0.85, 0.006  # la part du décor aux bords nets ; m : de son bord à son plus haut
POINT = 0.0025  # m : d'un point du relevé au suivant


@dataclass
class Morceau:
    """La bande de corniche que montre une photo : ses pixels, son appareil compté depuis l'angle du mur et du plafond (le long du mur, vers la pièce, vers le haut), et d'où à
    où, le long du mur, on la voit."""

    photo: Photo
    bouts: tuple[float, float]
    nom: str = ""
    fenetres: list[tuple[float, ...]] = field(default_factory=list)  # (le long, vers la pièce, vers le haut, où elle éclaire (radians), m² ; d'où à où, le long du mur, on la voit)

    @property
    def milieu(self) -> float:
        return 0.5 * (self.bouts[0] + self.bouts[1])

    @property
    def demi(self) -> float:
        return 0.5 * (self.bouts[1] - self.bouts[0])


@dataclass
class Lieu:
    """Où tombent les motifs sur une bande : à s mètres le long du mur, on en est au motif (s − debut) / pas, à peu près (`pli` : ce que l'appareil y change, aux deux bouts ;
    `ecarts` : de combien chacun tombe plus loin que prévu) ; de combien la frise paraît plus loin en travers : `penche` (partout, d'un bout à l'autre, au milieu)."""

    pas: float
    debut: float = 0.0
    pli: float = 0.0
    ecarts: tuple[tuple[float, float], ...] = ()
    penche: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def motif(self, m: Morceau, s):
        ecart = np.interp(s, *zip(*self.ecarts)) if self.ecarts else 0.0
        return (s - ecart - self.debut) / self.pas + self.pli * ((s - m.milieu) / m.demi) ** 2

    def en_travers(self, m: Morceau, s):
        x = (s - m.milieu) / m.demi
        return self.penche[0] + self.penche[1] * x + self.penche[2] * (1 - 2 * x * x)


def deplier(coupe: list[tuple[float, float]], t: np.ndarray) -> np.ndarray:
    """La coupe (écart au mur, distance au plafond) en carte : de combien elle avance à chaque t ; jamais moins que le mur et le plafond nus."""
    w = np.abs(t)
    for (e0, d0), (e1, d1) in zip(coupe, coupe[1:]):
        a, b = sorted((((e0 - d0) * R2, (e0 + d0) * R2), ((e1 - d1) * R2, (e1 + d1) * R2)))
        ici = (t >= a[0] - 1e-9) & (t <= b[0] + 1e-9)
        w = np.where(ici, np.maximum(w, a[1] + (b[1] - a[1]) * (t - a[0]) / max(b[0] - a[0], 1e-9)), w)
    return w


def _echelles(profil: dict) -> tuple[float, float]:
    return moulures.echelles([(t["forme"], float(t["long"]), float(t.get("avance", 0.0))) for t in profil["traits"]], profil["hauteur"], profil["avancee"])


def lieu_du_trait(profil: dict, rang: int) -> tuple[list[tuple[float, float]], tuple[float, float]]:
    """(la coupe de cette corniche (écart au mur, distance au plafond), du bas vers le plafond ; d'où à où, en t, va son trait de ce rang)."""
    kx, ky = _echelles(profil)
    traits = [(t["forme"], t["long"] * kx, t.get("avance", 0.0) * ky) for t in profil["traits"]]
    points = moulures.profil_brut(traits)
    haut = max(h for h, _ in points)
    a = sum(q[1] for q in traits[:rang]), sum(q[2] for q in traits[:rang])
    b = a[0] + traits[rang][1], a[1] + traits[rang][2]
    return [(e, haut - h) for h, e in points], tuple(sorted((e - (haut - h)) * R2 for h, e in (a, b)))


def _splines(x: np.ndarray, debut: float, fin: float, pas: float) -> np.ndarray:
    n = max(1, math.ceil((fin - debut) / pas))
    return _bosse((x[:, None] - debut) / ((fin - debut) / n) - np.arange(-1, n + 2))


class Suivi:
    """Ce qui varie le long d'une bande, déplié sur la coupe lisse, et la frise que l'on y suit."""

    def __init__(self, m: Morceau, coupe, zone, pas: float):
        self.m, self.t, self.s = m, np.arange(zone[0] - AILLEURS, zone[1] + AILLEURS + 1e-9, RANG), np.arange(m.bouts[0] + 0.02, m.bouts[1] - 0.02, 0.004)
        self.avant, self.dedans = round(AILLEURS / RANG), len(np.arange(zone[0], zone[1] + 1e-9, RANG))
        t, s = self.t, self.s
        w = deplier(coupe, t)[:, None]
        u, v = m.photo.projeter(*np.broadcast_arrays(s, (w + t[:, None]) * R2, (t[:, None] - w) * R2))
        gris = cv2.GaussianBlur(m.photo.gris.astype(np.float32), (0, 0), 0.6)
        vu = np.ones(gris.shape, np.uint8) if m.photo.cache is None else cv2.erode((~m.photo.cache).astype(np.uint8), np.ones((3, 3), np.uint8))
        x = cv2.remap(gris, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC, borderValue=0)
        bon = (cv2.remap(vu.astype(np.float32), u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderValue=0) > 0.99).astype(float)
        net = np.hypot(np.gradient(u, s, axis=1), np.gradient(v, s, axis=1))  # (pixels par mètre : de près, la photo en dit plus)
        self.p = bon * (net / net.max()) ** 2
        lent = _splines(s, s[0], s[-1], max(LENT[0], LENT[1] * pas)).T
        a = np.einsum("rt,at,bt->rab", self.p, lent, lent) + 1e-6 * len(s) * np.eye(len(lent))
        self.x = (x / np.maximum(np.linalg.solve(a, np.einsum("rt,at->ra", self.p * x, lent)[..., None])[..., 0] @ lent, 1.0) - 1) * bon
        self.brut = (np.clip(x, 0, 255) / 255) ** ECRAN * bon  # (la clarté elle-même)
        self.tout = float((self.p * self.x ** 2).sum())
        if (self.p > 0).sum() < 200 or self.tout <= 0:
            raise ValueError("on ne voit presque rien de la frise sur ce morceau")

    def _aux_hauteurs(self, lieu: Lieu, rangs: np.ndarray, *champs) -> tuple[np.ndarray, ...]:
        """Ces champs à ces hauteurs, comptées en rangs depuis le bas de la frise, là où elle paraît sur la bande."""
        k = self.avant + rangs[:, None] + lieu.en_travers(self.m, self.s) / RANG
        bas = np.clip(np.floor(k).astype(int), 0, len(self.t) - 2)
        haut, colonne = np.clip(k - bas, 0, 1), np.arange(len(self.s))
        return tuple(q[bas, colonne] * (1 - haut) + q[bas + 1, colonne] * haut for q in champs)

    def lues(self, lieu: Lieu, rangs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(ce qui varie × son poids, son poids)"""
        return self._aux_hauteurs(lieu, rangs, self.p * self.x, self.p)

    def moyenne(self, lieu: Lieu, rangs: np.ndarray) -> np.ndarray:
        """La clarté à chaque hauteur, en moyenne le long du mur : ce que montre la frise quand on oublie ce qui se répète."""
        clarte, p = self._aux_hauteurs(lieu, rangs, self.p * self.brut, self.p)
        la = p.min(0) > 0  # (là où toute la hauteur se voit)
        c = clarte[:, la] / p[:, la]
        return (c / c.mean(0)) @ p[:, la].mean(0) / p[:, la].mean(0).sum() if la.sum() > 20 else np.full(len(rangs), np.nan)

    def _force(self, lieu: Lieu, rangs: np.ndarray) -> np.ndarray:
        """À chaque hauteur, ce qui s'y répète."""
        px, p = self.lues(lieu, rangs)
        return (np.abs(px @ np.exp(-2j * np.pi * lieu.motif(self.m, self.s)[:, None] * SUIVIES)) ** 2).sum(1) / np.maximum(p.sum(1), 1e-9)

    def explique(self, lieu: Lieu) -> float:
        """La part de ce qui varie que ces ondes expliquent, à toute hauteur."""
        return float(2 * self._force(lieu, np.arange(len(self.t)) - self.avant).sum() / self.tout)

    def suivre(self, lieu: Lieu, depuis: slice = slice(None), tours: int = 10) -> tuple[Lieu, float]:
        """Motif par motif : où chacun tombe vraiment, le long du mur et en travers, comparé à la moyenne des autres (au premier tour : de ceux de `depuis`) ; ce qu'ils
        expliquent ensemble de ce qui varie."""
        m, s = self.m, self.s
        u = lieu.motif(m, s)
        rang = np.floor(u - u.min()).astype(int)
        debuts = np.r_[0, 1 + np.nonzero(np.diff(rang))[0]]
        somme = lambda q: np.add.reduceat(q, debuts, axis=1)  # noqa: E731
        lues, poids = np.moveaxis(somme((self.p * self.x)[:, :, None] * np.exp(-2j * np.pi * u[:, None] * SUIVIES)), 0, 1), somme(self.p).T  # motif × hauteur × onde ; motif × hauteur
        n, nt = len(debuts), self.dedans
        milieux = np.add.reduceat(s, debuts) / np.diff(np.r_[debuts, len(s)])
        d = np.arange(-0.5, 0.5, 0.002 / lieu.pas)
        tourne = np.exp(2j * np.pi * d[:, None] * SUIVIES)
        saut = np.abs((d[:, None] - d + 0.5) % 1 - 0.5) * lieu.pas
        saut = np.minimum(0.5 * (saut / SUITE) ** 2, JOINT[0] + saut / JOINT[1])
        e = np.arange(-self.avant, len(self.t) - self.avant - nt + 1)  # de combien de hauteurs la frise paraît plus loin en travers
        rangees = self.avant + e[:, None] + np.arange(nt)
        # d'abord, où elle est en travers : là où quelque chose se répète
        force = np.stack([np.abs(lues[max(0, i - 1):i + 2].sum(0)) ** 2 / np.maximum(poids[max(0, i - 1):i + 2].sum(0), 1e-9)[:, None] for i in range(n)]).sum(2)
        penche = self._pencher(force[:, rangees].sum(2) / max(self.tout / self.p.sum(), 1e-12) / SERRES, e, milieux)
        choix, quels, avant = np.full(n, len(d) // 2), depuis, None
        for _ in range(tours):
            k = np.clip(np.round(Lieu(1.0, penche=penche).en_travers(m, milieux) / RANG).astype(int) - e[0], 0, len(e) - 1)
            vues, p = lues[np.arange(n)[:, None], rangees[k]], poids[np.arange(n)[:, None], rangees[k]]
            moyenne = np.einsum("itk,ik->tk", vues[quels], tourne[choix[quels]]) / np.maximum(p[quels].sum(0), 1e-9)[:, None]
            quels, energie = slice(None), (np.abs(moyenne) ** 2).sum(1)
            reste = max(self.tout - 2 * float(energie @ p.sum(0)), 0.2 * self.tout) / self.p.sum() * SERRES
            # le chemin le plus probable d'un bout à l'autre de la bande
            gain = 2 * np.real(np.einsum("tk,itk->ik", np.conj(moyenne), vues) @ tourne.T) / reste
            total, venu = gain[0], []
            for g in gain[1:]:
                q = total[:, None] - saut
                venu.append(q.argmax(0))
                total = q.max(0) + g
            choix = [int(total.argmax())]
            for v in venu[::-1]:
                choix.append(int(v[choix[-1]]))
            choix = np.array(choix[::-1])
            gain = 2 * np.real(np.einsum("tk,ietk,ik->ie", np.conj(moyenne), lues[:, rangees], tourne[choix])) - np.einsum("t,iet->ie", energie, poids[:, rangees])
            penche = self._pencher(gain / reste, e, milieux)
            if avant is not None and (choix == avant[0]).all() and penche == avant[1]:
                break
            avant = choix, penche
        ecart = np.unwrap(2 * np.pi * d[choix]) / (2 * np.pi) * lieu.pas
        lieu = replace(lieu, ecarts=tuple(zip(milieux.tolist(), (ecart - np.median(ecart)).tolist())), penche=penche)
        return lieu, float(2 * self._force(lieu, np.arange(nt)).sum() / self.tout)

    def _pencher(self, gain: np.ndarray, e: np.ndarray, milieux: np.ndarray) -> tuple[float, float, float]:
        """Le `penche` le plus probable, d'après ce que gagne chaque motif (rangs) à paraître plus loin en travers de `e` hauteurs (colonnes)."""
        x = (milieux - self.m.milieu) / self.m.demi
        a, b, c = (q.ravel() for q in np.meshgrid(RANG * np.arange(-self.avant, self.avant + 1), RANG * np.arange(-15, 16), RANG * np.arange(-4, 5), indexing="ij"))
        note = -0.5 * sum(((q - m) / l) ** 2 for q, (m, l) in zip((a, b, c), PENCHE))
        for g, xi in zip(gain, x):
            note = note + np.interp((a + b * xi + c * (1 - 2 * xi * xi)) / RANG, e, g)
        k = int(note.argmax())
        return float(a[k]), float(b[k]), float(c[k])

    def centrer(self, lieu: Lieu) -> Lieu:
        """La même, le dessin au milieu de sa place : il se voit d'un bord à l'autre, même là où il est faible. (Le plus fort n'est pas toujours au milieu.)"""
        for _ in range(3):
            loin = round(0.03 / RANG)
            rangs = np.arange(-loin, self.dedans + loin)
            force = np.convolve(self._force(lieu, rangs), np.ones(3) / 3, "same")
            force = force - np.percentile(force, 10)
            fort = force > PRESENT * force.max()
            ici, debut = fort.nonzero()[0], int(force.argmax())  # (d'un seul tenant autour du plus fort)
            fin = debut
            while debut > ici[0] and fort[max(0, debut - 3):debut].any():
                debut -= 1
            while fin < ici[-1] and fort[fin + 1:fin + 4].any():
                fin += 1
            ecart = 0.5 * float(rangs[debut] + rangs[fin] - (self.dedans - 1)) * RANG
            lieu = replace(lieu, penche=(lieu.penche[0] + ecart, *lieu.penche[1:]))
            if abs(ecart) < 0.5 * RANG:
                break
        return lieu

    def pas(self, pas: float) -> tuple[Lieu, float]:
        """(le pas de cette bande, son pli, où tombe chaque motif ; ce qu'ils expliquent de ce qui varie)."""
        _, p, pli = max((self.explique(Lieu(pas * k, self.m.milieu, q)), pas * k, q) for k in PAS for q in PLI)
        droit = Lieu(float(p), self.m.milieu, float(pli))
        essais = [self.suivre(droit)] + [self.suivre(droit, slice(k, k + 3)) for k in range(0, max(1, int(2 * self.m.demi / p) - 3), 2)]
        lieu, note = max(essais, key=lambda q: q[1])
        return self.centrer(lieu), note


class Motif:
    """Un pas de la corniche, déplié : la coupe connue et, sur la `zone` (t0, t1), un relief qui se répète (onde × rang : des nombres complexes, en mètres)."""

    def __init__(self, coupe: list[tuple[float, float]], zone: tuple[float, float], pas: float):
        self.zone, self.pas, self.t = zone, pas, np.arange(zone[0] - AUTOUR, zone[1] + AUTOUR, FIN)
        self.large = pas / round(pas / FIN)
        self.u = np.arange(round(pas / FIN)) / round(pas / FIN)
        self.coupe = deplier(coupe, self.t)
        n = max(3, math.ceil((zone[1] - zone[0]) / MAILLE) + 2)
        self.rangs = 0.5 * sum(zone) + MAILLE * (np.arange(n) - 0.5 * (n - 1))
        self.bosses = self.bosses_en(self.t)
        self.ondes = np.exp(2j * np.pi * ONDES[:, None] * self.u)

    def bosses_en(self, t: np.ndarray) -> np.ndarray:
        return _bosse((t[:, None] - self.rangs) / MAILLE) * ((t > self.zone[0] - 1e-9) & (t < self.zone[1] + 1e-9))[:, None]

    def relief(self, x: np.ndarray) -> np.ndarray:
        """De combien le plâtre s'écarte de la coupe (t × le long du motif)."""
        return self.bosses @ (2 * np.real(x.T @ self.ondes))

    def _a_cote(self, w: np.ndarray, ds: float, dt: float) -> np.ndarray:
        """La carte lue un peu plus loin ; le motif recommence au bout."""
        k, i = np.arange(w.shape[1]) + ds / self.large, np.clip(np.arange(len(w)) + dt / FIN, 0, len(w) - 1)
        k0, i0 = np.floor(k).astype(int), np.minimum(np.floor(i).astype(int), len(w) - 2)
        fk, fi, n = k - k0, (i - i0)[:, None], w.shape[1]
        w = w[:, k0 % n] * (1 - fk) + w[:, (k0 + 1) % n] * fk
        return w[i0] * (1 - fi) + w[i0 + 1] * fi

    def clartes(self, relief: np.ndarray, fenetres, s: float) -> np.ndarray:
        """Ce que reçoit chaque point : (ce que la pièce renvoie, ce qui vient droit des fenêtres que l'on voit à s mètres le long du mur). Sans fenêtre connue : d'un peu partout
        dans la pièce."""
        w = self.coupe[:, None] + relief
        ws, wt = (np.roll(w, -1, 1) - np.roll(w, 1, 1)) / (2 * self.large), np.gradient(w, FIN, axis=0)
        nw = 1 / np.sqrt(1 + ws * ws + wt * wt)
        ns, nt = -ws * nw, -wt * nw
        ouvert = np.zeros_like(w)
        for k in range(8):
            a, b = math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)
            monte = np.max([np.zeros_like(w), *((self._a_cote(w, a * h, b * h) - w) / h for h in ALENTOUR)], axis=0)
            ouvert += (1 - monte / np.sqrt(1 + monte * monte)) / 8
        surface = sum(f[4] for f in fenetres) or 10.0
        renvoi = RENVOI * surface * (1 - 0.3 * (nt - nw) * R2) * ouvert  # (le sol, plus éclairé que le plafond, renvoie mieux)
        droit = np.zeros_like(w)
        for x, y, z, cap, m2, *vue in fenetres:
            if y < 0.1 or (vue and not vue[0] <= s <= vue[1]):  # (derrière le mur, ou cachée par un autre)
                continue
            large = math.sqrt(m2 / 1.5)
            for i in (-1 / 3, 0, 1 / 3):
                for j in (-1 / 3, 0, 1 / 3):
                    d = np.array([x - s - math.sin(cap) * i * large, y + math.cos(cap) * i * large, z + 1.5 * large * j])
                    loin = float(np.linalg.norm(d))
                    face = max(0.0, -float(d[0] * math.cos(cap) + d[1] * math.sin(cap)) / loin)
                    ds, dt, dw = d[0] / loin, (d[1] + d[2]) * R2 / loin, (d[1] - d[2]) * R2 / loin
                    rase, jour = max(math.hypot(ds, dt), 1e-6), np.ones_like(w)
                    for h in ALENTOUR:
                        if h * dw / rase > 0.03:  # (au-dessus de tout relief)
                            break
                        jour = np.minimum(jour, np.clip(1 - (self._a_cote(w, h * ds / rase, h * dt / rase) - w - h * dw / rase) / 0.002, 0, 1))
                    droit += np.clip(ns * ds + nt * dt + nw * dw, 0, None) * jour * face * m2 / (math.pi * loin ** 2) / 9
        return np.stack([self._entre_eux(renvoi, ouvert), self._entre_eux(droit, ouvert)])

    def _entre_eux(self, recu: np.ndarray, ouvert: np.ndarray) -> np.ndarray:
        """Un creux de plâtre blanc n'est jamais bien sombre : ce que ses bords lui cachent de la pièce, ils le lui rendent presque."""
        n, large = recu.shape[1], round(3 * VOISIN / FIN)
        tout = recu
        for _ in range(4):
            autour = cv2.GaussianBlur(np.hstack([tout[:, np.arange(-large, 0) % n], tout, tout[:, np.arange(large) % n]]), (0, 0), sigmaX=VOISIN / self.large, sigmaY=VOISIN / FIN)
            tout = recu + PLATRE * (1 - ouvert) * autour[:, large:large + n]
        return tout


class Bande:
    """Une photo de la frise : ce qu'elle en montre, ce qu'elle montrerait d'un relief donné, et ce que chaque rang du relief y change."""

    def __init__(self, m: Morceau, coupe, zone, pas: float):
        self.m, self.suivi = m, Suivi(m, coupe, zone, pas)
        self.lieu, self.note = self.suivi.pas(pas)
        self._lire()

    def _lire(self) -> None:
        o, m = self.suivi, self.m
        z = len(TRAVERS) // 2
        self.px, self.p = o.lues(self.lieu, np.arange(-z, o.dedans + z))
        self.u = self.lieu.motif(m, o.s)
        self.vu = self._ondes(self.px, ONDES)
        self.bruit = float((np.abs(np.concatenate([self._ondes(self.px, ONDES + 0.5), self._ondes(self.px, ONDES - 0.5)])) ** 2).mean())  # (entre deux ondes, rien ne se répète)

    def _ondes(self, px: np.ndarray, ondes=ONDES, p: np.ndarray | None = None) -> np.ndarray:
        return px @ np.exp(-2j * np.pi * self.u[:, None] * ondes) / np.maximum((self.p if p is None else p).sum(1), 1e-9)[:, None]

    def decaler(self, ecart: float) -> None:
        """La frise est en fait plus loin en travers, de tant de mètres."""
        self.lieu = replace(self.lieu, penche=(self.lieu.penche[0] + ecart, *self.lieu.penche[1:]))
        self._lire()

    def regarder(self, motif: Motif) -> None:
        """Où tombe chaque point de la corniche sur la photo, et ce qu'on en voit : la coupe lisse (un relief si bas n'y change rien)."""
        m, self.motif = self.m, motif
        s = np.arange(m.bouts[0], m.bouts[1], FIN)
        t = motif.t[:, None] + self.lieu.en_travers(m, s)
        w = np.repeat(motif.coupe[:, None], len(s), 1)
        cam = np.array(m.photo.appareil[:3], float)
        x, y, z = cam[0] - s, (cam[1] + cam[2]) * R2 - t, (cam[1] - cam[2]) * R2 - w
        plat = np.hypot(x, y)
        monte = np.max([np.zeros_like(w), *((np.interp(motif.t[:, None] + y / plat * h, motif.t, motif.coupe) - w) / h for h in ALENTOUR)], axis=0)
        voit = np.clip(0.5 + (z / plat - monte) / 0.12, 0, 1)
        self.poids = np.clip(z - np.gradient(motif.coupe, FIN)[:, None] * y, 0, None) / np.sqrt(plat ** 2 + z ** 2) ** 3 * voit
        self.uv = m.photo.projeter(np.broadcast_to(s, w.shape), (w + t) * R2, (t - w) * R2)
        k = self.lieu.motif(m, s) % 1 * len(motif.u)
        self.colonnes = np.floor(k).astype(int) % len(motif.u), (np.floor(k).astype(int) + 1) % len(motif.u), k - np.floor(k)
        # la même photo, dépliée comme la vraie
        o, z = self.suivi, len(TRAVERS) // 2
        self.t = o.t[o.avant] + RANG * np.arange(-z, o.dedans + z)
        tt, e = self.t[:, None] + self.lieu.en_travers(m, o.s), np.interp(self.t, motif.t, motif.coupe)[:, None]
        self.ou = tuple(q.astype(np.float32) for q in m.photo.projeter(np.broadcast_to(o.s, tt.shape), (e + tt) * R2, (tt - e) * R2))

    def photographier(self, relief: np.ndarray) -> np.ndarray:
        """Ce que montrerait la photo de ce relief (t × le long d'un motif), dépliée : (les deux lumières de Motif.clartes) × hauteur × le long du mur."""
        c0, c1, f = self.colonnes
        champs = [q[:, c0] * (1 - f) + q[:, c1] * f for q in self.motif.clartes(relief, self.m.fenetres, self.m.milieu)]
        images, recu = etaler(*self.uv, self.poids, champs, self.m.photo.gris.shape, FLOU)
        return np.stack([cv2.remap(np.where(recu > 0, i, np.nan).astype(np.float32), *self.ou, cv2.INTER_LINEAR, borderValue=np.nan) for i in images])

    def mesurer(self, motif: Motif, peu: float = 0.001, couleurs: int = 5) -> None:
        """Ce que change dans la photo un peu de relief à chaque rang : toutes les ondes à la fois, un rang sur cinq à la fois."""
        self.regarder(motif)
        nr, h = len(motif.rangs), np.random.default_rng(0)
        lisse = self.photographier(np.zeros((len(motif.t), len(motif.u))))
        p = self.p * np.isfinite(lisse[0])
        moyen = lambda q: (p * np.nan_to_num(q)).sum(-1) / np.maximum(p.sum(1), 1e-9)  # noqa: E731
        self.pris, self.moyens, self.lisse = p, moyen(lisse), np.stack([self._ondes(p * np.nan_to_num(q), ONDES, p) for q in lisse])
        self.reponse = np.zeros((2, len(ONDES), len(self.t), nr), complex)  # lumière × onde × hauteur × rang
        for couleur in range(couleurs):
            x = np.zeros((len(ONDES), nr), complex)
            x[:, couleur::couleurs] = peu / math.sqrt(len(ONDES)) * np.exp(2j * np.pi * h.random((len(ONDES), len(range(couleur, nr, couleurs)))))
            plus, moins = (self.photographier(k * motif.relief(x)) for k in (1, -1))
            for lumiere in (0, 1):
                a = self._ondes(p * np.nan_to_num(plus[lumiere] - moins[lumiere]), ONDES, p) / 2
                for r in range(couleur, nr, couleurs):
                    ici = np.abs(self.t - motif.rangs[r]) <= 0.5 * couleurs * MAILLE + 1e-9
                    self.reponse[lumiere][:, ici, r] = (a[ici] / x[:, r]).T

    def change(self, renvoi: float) -> np.ndarray:
        """(onde × hauteur × rang) : ce que change dans la photo un mètre de relief, si la pièce renvoie cette part."""
        return (renvoi * self.reponse[0] + self.reponse[1]) / np.maximum(renvoi * self.moyens[0] + self.moyens[1], 1e-6)[None, :, None]

    def montrerait(self, x: np.ndarray, debut: float, renvoi: float) -> np.ndarray:
        """Les ondes (hauteur × onde) que montrerait la photo de ce relief, ombres comprises, son motif commençant là."""
        return self.montre(self.motif.relief(x * np.exp(-2j * np.pi * ONDES * debut)[:, None]), renvoi)

    def montre(self, relief: np.ndarray, renvoi: float) -> np.ndarray:
        """La même chose, de ce relief déjà à sa place (t × le long du motif)."""
        q = self.photographier(relief)
        a = np.stack([self._ondes(self.pris * np.nan_to_num(i), ONDES, self.pris) for i in q]) - self.lisse
        return (renvoi * a[0] + a[1]) / np.maximum(renvoi * self.moyens[0] + self.moyens[1], 1e-6)[:, None]


def _doux(motif: Motif) -> np.ndarray:
    """Ce que l'on sait d'un relief avant toute photo (onde × rang × rang) : il est doux dans les deux sens, et de pente PENTE en moyenne. (Rien ne dit qu'il est nul au bord de
    sa place : une feuille bute souvent contre le listel.)"""
    n = len(motif.rangs)
    d = (np.eye(n - 1, n) - np.eye(n - 1, n, 1)) / MAILLE
    sortie, pente = [], 0.0
    for q in 2 * np.pi * ONDES / motif.pas:
        a = np.linalg.matrix_power(d.T @ d + q * q * np.eye(n), 2)
        c = np.linalg.inv(a)
        pente += 2 * (q * q * np.trace(c) / n + np.trace(d @ c @ d.T) / (n - 1))
        sortie.append(a)
    return np.stack(sortie) * pente / PENTE ** 2


def _accord(vu: np.ndarray, dit: np.ndarray) -> float:
    return float(np.real((np.conj(dit) * vu).sum()) / math.sqrt((np.abs(dit) ** 2).sum() * (np.abs(vu) ** 2).sum() + 1e-30))


@dataclass
class Solution:
    """Un relief (onde × rang) et la place de chaque bande : (où y commence le motif : le numéro du début ; de combien de rangs elle le montre plus loin en travers) ; ce que
    chacune en montre, comparé à ce qui est attendu (sa force) ; l'accord de chacune avec ce que les AUTRES en disent."""

    relief: np.ndarray
    places: dict[int, tuple[int, int]]
    forces: np.ndarray
    accords: np.ndarray
    renvoi: float


def _resoudre(bandes: list[Bande], doux: np.ndarray, renvoi: float, tours: int = 4) -> Solution:
    """Toutes les bandes à la fois, si la pièce renvoie cette part de la lumière."""
    n, z, nt = len(bandes), len(TRAVERS) // 2, bandes[0].suivi.dedans
    tourne, bride = np.exp(2j * np.pi * ONDES[:, None] * DEBUTS), -0.5 * (TRAVERS / BRIDE) ** 2
    change = [b.change(renvoi)[:, z:z + nt] for b in bandes]
    energie, forces, reste = np.array([float((np.abs(b.vu) ** 2).mean()) for b in bandes]), np.ones(n), 0.5

    def peser():
        """Ce que chaque bande demande au relief : (onde × rang × rang) et, pour chaque place en travers, (onde × rang)."""
        sortie = []
        for b, c, f, e in zip(bandes, change, forces, energie):
            poids = 0.5 / (b.bruit + reste * e)  # (deux hauteurs voisines disent presque la même chose)
            sortie.append((poids * f * f * np.einsum("ktr,ktq->krq", np.conj(c), c),
                           np.stack([poids * f * np.einsum("ktr,tk->kr", np.conj(c), b.vu[k:k + nt]) for k in range(len(TRAVERS))])))
        return sortie

    def ensemble(places, sauf=None):
        """(ce que demandent toutes ces bandes, ce qu'elles donnent), comptées depuis le même début."""
        a, b = doux.astype(complex), np.zeros(doux.shape[:2], complex)
        for j, (d, k) in places.items():
            if j != sauf:
                a, b = a + demandes[j][0], b + demandes[j][1][k] * tourne[:, d][:, None]
        return a, b

    def au_mieux(j, places):
        """La place de cette bande qui s'accorde le mieux aux autres, et de combien elle bat toute autre place."""
        a, b = ensemble(places, sauf=j)
        inverse, dit = np.linalg.inv(a + demandes[j][0]), demandes[j][1]
        gain = 2 * np.real(np.einsum("kr,ekr,kd->ed", np.conj(np.einsum("krq,kq->kr", inverse, b)), dit, tourne)) + np.real(np.einsum("ekr,krq,ekq->e", np.conj(dit), inverse, dit))[:, None] + bride[:, None]
        k, d = np.unravel_index(int(gain.argmax()), gain.shape)
        loin = np.abs((DEBUTS - DEBUTS[d] + 0.5) % 1 - 0.5) > 0.05
        return (int(d), int(k)), float(gain[k, d] - gain[:, loin].max())

    def placer(premiere):
        """En partant de cette bande : la plus sûre d'abord, puis chacune à son tour tant que cela change ; (ce que vaut l'ensemble, le relief, les places)."""
        places, avant = {premiere: (0, z)}, None
        while len(places) < n:
            essais = {j: au_mieux(j, places) for j in range(n) if j not in places}
            j = max(essais, key=lambda q: essais[q][1])
            places[j] = essais[j][0]
        for _ in range(12):
            for j in range(n):
                places[j] = au_mieux(j, places)[0]
            if places == avant:
                break
            avant = dict(places)
        a, b = ensemble(places)
        x = np.linalg.solve(a, b[..., None])[..., 0]
        return float(np.real((np.conj(b) * x).sum())) - float(np.linalg.slogdet(a @ np.linalg.inv(doux))[1].sum()) + sum(bride[k] for _, k in places.values()), x, places

    def voir(x, places):
        """(ce que montre chaque bande, ce que ce relief en dit)"""
        return [(b.vu[places[j][1]:][:nt], np.einsum("ktr,kr->tk", change[j], x) * np.conj(tourne[:, places[j][0]])) for j, b in enumerate(bandes)]

    for _ in range(tours):
        demandes = peser()
        _, x, places = max((placer(j) for j in range(n)), key=lambda q: q[0])
        comparees = voir(x, places)
        # une photo est plus ou moins contrastée qu'une autre : c'est elle, pas le relief
        f = np.log([max(0.2, float(np.real((np.conj(d) * v).sum()) / max((np.abs(d) ** 2).sum(), 1e-30))) for v, d in comparees])
        forces = np.exp(0.8 * (f - f.mean()))
        reste = float(np.median([(np.abs(v - g * d) ** 2).mean() / e for (v, d), g, e in zip(comparees, forces, energie)]))
    accords = []
    for j in range(n):
        a, b = ensemble(places, sauf=j)
        accords.append(_accord(*voir(np.linalg.solve(a, b[..., None])[..., 0], places)[j]) if n > 1 else _accord(*comparees[j]))
    return Solution(x, places, forces, np.array(accords), renvoi)


def _aux_bords_nets(motif: Motif, bandes: list[Bande], doux: np.ndarray, s: Solution, tours: int = 20) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t, le long d'un motif, relief) : un fond plat et des formes bombées aux bords nets, celles qui disent la même chose aux photos que le relief trouvé."""
    z, nt = len(TRAVERS) // 2, bandes[0].suivi.dedans
    a, b = np.zeros(doux.shape, complex), np.zeros(doux.shape[:2], complex)
    for j, bande in enumerate(bandes):
        c, (d, k), f = bande.change(s.renvoi)[:, z:z + nt], s.places[j], s.forces[j]
        poids = 0.5 / (bande.bruit + 0.35 * float((np.abs(bande.vu) ** 2).mean()))
        a += poids * f * f * np.einsum("ktr,ktq->krq", np.conj(c), c)
        b += poids * f * np.einsum("ktr,tk->kr", np.conj(c), bande.vu[k:k + nt]) * np.exp(2j * np.pi * ONDES * DEBUTS[d])[:, None]
    fin, n = 0.001, round(motif.pas / 0.001)
    t, u = np.arange(motif.zone[0], motif.zone[1] + 1e-9, fin), np.arange(n) / n
    bosses, ondes = motif.bosses_en(t), np.exp(2j * np.pi * ONDES[:, None] * u)
    inverse = np.linalg.solve(bosses.T @ bosses + 1e-3 * np.eye(bosses.shape[1]), bosses.T)
    suivre = 0.3 * float(np.real(np.trace(a, axis1=1, axis2=2)).mean() / a.shape[1]) * np.eye(a.shape[1])
    doux_, x = bosses @ (2 * np.real(s.relief.T @ ondes)), s.relief
    for _ in range(tours):
        w = cv2.GaussianBlur(np.hstack([bosses @ (2 * np.real(x.T @ ondes))] * 3).astype(np.float32), (0, 0), 1.2)
        plein = np.pad((w > 0).astype(np.uint8), ((3, 3), (0, 0)))
        bord = cv2.distanceTransform(plein, cv2.DIST_L2, 5)[3:-3, n:2 * n] * fin
        forme = np.sqrt(1 - (1 - np.clip(bord / BORD, 0, 1)) ** 2)
        q = (inverse @ (forme @ np.conj(ondes.T)) / n).T
        haut = max(1e-4, float(np.real((np.conj(q) * b).sum()) / max(1e-12, float(np.real(np.einsum("kr,krq,kq->", np.conj(q), a, q))))))
        x = np.linalg.solve(a + suivre, (b + haut * q @ suivre)[..., None])[..., 0]
    return t, u, NETTE * haut * forme + (1 - NETTE) * doux_


def _a_sa_place(motif: Motif, t: np.ndarray, forme: np.ndarray, debut: float) -> np.ndarray:
    """Ce relief, relevé finement, sur la carte du motif : il y commence là ; rien hors de la frise."""
    n = forme.shape[1]
    rangs = np.repeat(((motif.t - t[0]) / (t[1] - t[0]))[:, None], len(motif.u), 1).astype(np.float32)
    la = np.repeat((((motif.u - debut) % 1) * n)[None], len(motif.t), 0).astype(np.float32)
    dans = ((motif.t > motif.zone[0] - 1e-9) & (motif.t < motif.zone[1] + 1e-9))[:, None]
    return dans * cv2.remap(np.hstack([forme, forme[:, :1]]).astype(np.float32), la, rangs, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _creuser(motif: Motif, bandes: list[Bande], s: Solution, t: np.ndarray, relief: np.ndarray, tours: int = 3) -> np.ndarray:
    """Ce relief, ses creux plus ou moins profonds selon la hauteur : d'une photo, on ne voit pas les trous trop fins d'un feuillage, mais on voit qu'à cette hauteur la frise est
    plus sombre en moyenne. Ses sommets ne bougent pas."""
    z, noeuds = len(TRAVERS) // 2, np.linspace(motif.zone[0], motif.zone[1], max(3, round((motif.zone[1] - motif.zone[0]) / TROUS[0]) + 1))
    pas, n = noeuds[1] - noeuds[0], len(noeuds)
    entre, fond = np.clip(1 - np.abs(t[:, None] - noeuds) / pas, 0, 1), min(relief.min(), relief.max() - SAILLIE * (motif.zone[1] - motif.zone[0]))
    plus = lambda f: np.maximum(relief.max() - np.exp(entre @ f)[:, None] * (relief.max() - relief), fond)  # noqa: E731
    vues = []
    for j, b in enumerate(bandes):
        dedans = (b.t > motif.zone[0] + RANG) & (b.t < motif.zone[1] - RANG)
        c = b.suivi.moyenne(b.lieu, np.arange(-z, b.suivi.dedans + z) + TRAVERS[s.places[j][1]] / RANG)[dedans]
        if np.isfinite(c).all():
            droite = np.stack([np.ones(len(c)), np.linspace(-1, 1, len(c))], 1)
            vues.append((j, b, dedans, np.log(c), np.eye(len(c)) - droite @ np.linalg.pinv(droite)))  # (la lumière d'un mur change doucement en travers : ce n'est pas la frise)

    def dite(b, dedans, j, f):
        i = b.photographier(_a_sa_place(motif, t, plus(f), DEBUTS[s.places[j][0]]))
        m = [(b.pris * np.nan_to_num(k)).sum(1) / np.maximum(b.pris.sum(1), 1e-9) for k in i]
        return np.log(np.maximum(s.renvoi * m[0] + m[1], 1e-9))[dedans]

    f, d = np.zeros(n), np.eye(n - 1, n) - np.eye(n - 1, n, 1)
    doux = (np.eye(n) + d.T @ d) / TROUS[1] ** 2  # (deux hauteurs voisines se ressemblent)
    for _ in range(tours):
        a, g = doux, -doux @ f
        for j, b, dedans, c, sans in vues:
            ici, change = dite(b, dedans, j, f), np.zeros((int(dedans.sum()), n))
            for couleur in range(3):
                q = f.copy()
                q[couleur::3] += 0.2
                q = (dite(b, dedans, j, q) - ici) / 0.2
                for r in range(couleur, n, 3):
                    la = np.abs(b.t[dedans] - noeuds[r]) <= 1.5 * pas + 1e-9
                    change[la, r] = q[la]
            change, y = sans @ change, sans @ (c - ici)
            poids = 1 / (TROUS[2] ** 2 * max(1.0, pas / RANG))  # (deux hauteurs voisines disent presque la même chose)
            a, g = a + poids * change.T @ change, g + poids * change.T @ y
        f = np.clip(f + np.clip(np.linalg.solve(a, g), -0.5, 0.5), -1.0, 1.0)
    return plus(f)


def _profondeur(motif: Motif, bandes: list[Bande], s: Solution, t: np.ndarray, forme: np.ndarray) -> float:
    """Combien de fois creuser ce relief : jusqu'à ce que la photo qu'on en aurait, ombres et reflets compris, ait le contraste des vraies. (Le calcul d'ensemble voit petit : dans
    le doute, il préfère le plat ; et un creux deux fois plus profond n'est pas deux fois plus sombre.)"""
    z, plats = len(TRAVERS) // 2, []
    for k in PROFONDEURS:
        rapports = []
        for j, b in enumerate(bandes):
            d, e = s.places[j]
            dit = b.montre(_a_sa_place(motif, t, k * forme, DEBUTS[d]), s.renvoi)[z:][:b.suivi.dedans]
            vu = b.vu[e:][:len(dit)]
            q, v, d = float(np.real((np.conj(dit) * vu).sum())), float((np.abs(vu) ** 2).sum()), max(float((np.abs(dit) ** 2).sum()), 1e-30)
            # (là où le dessin trouvé n'est pas tout à fait le bon, ce que les deux ont de commun dit trop peu, et ce qui varie en tout dit trop : entre les deux)
            rapports.append(math.sqrt(max(q / d, 0.05) * math.sqrt(max(v - b.bruit * vu.size, 0.05 * v) / d)))
        plats.append(float(np.log(rapports).mean()))  # (de moins en moins : plus c'est creux, plus la photo qu'on en aurait dépasse la vraie)
    return float(np.exp(np.interp(math.log(ECRAN), -np.minimum.accumulate(plats), np.log(PROFONDEURS))))


@dataclass
class Frise:
    """Un pas du relief trouvé (t × le long du motif, en mètres : de combien il s'écarte du trait mesuré), et ce qu'en disent les photos."""

    t: np.ndarray
    relief: np.ndarray
    pas: float
    zone: tuple[float, float]
    bandes: list[Bande] = field(repr=False)
    solution: Solution = field(repr=False)
    ecartees: list[str] = field(default_factory=list)

    @property
    def accords(self) -> dict[str, float]:
        """De chaque photo avec ce que les autres en disent."""
        return {b.m.nom: float(a) for b, a in zip(self.bandes, self.solution.accords)}

    def comparer(self) -> list[tuple[str, np.ndarray, np.ndarray, float]]:
        """Pour chaque photo : (son nom, le motif qu'elle montre, celui que montrerait la photo de ce relief, leur accord) ; hauteur × le long d'un pas."""
        z, sortie, s = len(TRAVERS) // 2, [], self.solution
        ondes = np.exp(2j * np.pi * ONDES[:, None] * np.arange(200) / 200)
        for j, b in enumerate(self.bandes):
            d, k = s.places[j]
            tourne = np.exp(2j * np.pi * ONDES * DEBUTS[d])
            vu, dit = b.vu[k:][:b.suivi.dedans] * tourne, b.montrerait(s.relief, DEBUTS[d], s.renvoi)[z:][:b.suivi.dedans] * tourne
            sortie.append((b.m.nom, 2 * np.real(vu @ ondes), 2 * np.real(dit @ ondes), _accord(vu, dit)))
        return sortie


def _qui_la_montrent(bandes: list[Bande]) -> tuple[list[Bande], list[str]]:
    """(les bandes où l'on voit vraiment la frise, le nom des autres). Une photo floue ou trop loin fait répéter n'importe quoi, à n'importe quel pas."""
    ordre, bon = sorted(bandes, key=lambda b: b.lieu.pas), []
    if bandes:
        poids = np.cumsum([b.note * b.m.demi for b in ordre])
        commun = ordre[int(np.searchsorted(poids, 0.5 * poids[-1]))].lieu.pas
        bon = [b.note > SE_VOIT and abs(b.lieu.pas / commun - 1) < MEME_PAS for b in bandes]
    if not any(bon):
        raise ValueError("on ne voit la frise sur aucune de ces bandes")
    return [b for b, q in zip(bandes, bon) if q], [b.m.nom for b, q in zip(bandes, bon) if not q]


def relever(morceaux: list[Morceau], coupe: list[tuple[float, float]], zone: tuple[float, float], pas: float, dit=None) -> Frise:
    """Voir en tête. `coupe` : (écart au mur, distance au plafond), du bas vers le plafond ; `zone` : d'où à où (en t) va la frise ; `pas` : d'un motif au suivant, à peu près."""
    dit = dit or (lambda *_: None)
    bandes, muettes = [], []
    for m in morceaux:
        try:
            bandes.append(b := Bande(m, coupe, zone, pas))
            dit(m.nom, ": pas de %.1f mm, en travers" % (1000 * b.lieu.pas), [round(1000 * a) for a in b.lieu.penche], "mm, ce qui se répète : %.0f %%" % (100 * b.note))
        except ValueError as e:  # (une photo qui n'en montre presque rien ne fait pas taire les autres)
            muettes.append(m.nom)
            dit(m.nom, ":", e)
    bandes, ecartees = _qui_la_montrent(bandes)
    ecartees += muettes
    motif = Motif(coupe, zone, float(np.average([b.lieu.pas for b in bandes], weights=[b.note * b.m.demi for b in bandes])))
    doux = _doux(motif)
    for b in bandes:
        b.mesurer(motif)
    for _ in range(6):
        s = max((_resoudre(bandes, doux, r) for r in (RENVOIS if len(bandes) > 1 else (D_ORDINAIRE,))), key=lambda q: float(q.accords.mean()) - RARE * math.log2(q.renvoi / D_ORDINAIRE) ** 2)
        dit("la pièce renvoie %.2f ; accord de chaque photo avec les autres :" % s.renvoi, {b.m.nom: round(float(a), 2) for b, a in zip(bandes, s.accords)})
        pire = int(s.accords.argmin())
        if len(bandes) > 2 and s.accords[pire] < ACCORD:
            ecartees.append(bandes.pop(pire).m.nom)
            continue
        # ensemble, elles disent où est la frise en travers mieux que chacune : son dessin est au milieu de sa place
        force = np.abs(motif.relief(s.relief)).max(1)
        ici = motif.t[force > PRESENT * force.max()]
        ecart = float(0.5 * (ici[0] + ici[-1]) - 0.5 * sum(zone))
        if abs(ecart) < 1.01 * RANG:
            break
        for b in bandes:
            b.decaler(ecart)
    t, _, relief = _aux_bords_nets(motif, bandes, doux, s)
    relief = relief - relief.min() - CREUX * np.ptp(relief)
    k = min(MANQUE * _profondeur(motif, bandes, s, t, relief), SAILLIE * (zone[1] - zone[0]) / np.ptp(relief))
    dit("creusé %.1f fois : %.1f mm de relief" % (k, 1000 * k * np.ptp(relief)))
    relief = _creuser(motif, bandes, s, t, k * relief)
    dit("du mur au plafond, les creux descendent à", [round(-1000 * float(q), 1) for q in relief.min(1)[::6]], "mm sous le trait mesuré ; les sommets, %.1f mm au-dessus" % (1000 * relief.max()))
    return Frise(t, relief, motif.pas, zone, bandes, s, ecartees)


def ecrire(frise: Frise) -> tuple[dict, float]:
    """(ce relief, tel que le garde le logement (moteur/logement.py, MotifMoulure) : {releve, pas, relief} ; de combien, en mètres, ses creux descendent sous le trait mesuré)."""
    w, (t0, t1) = frise.relief, frise.zone
    n = w.shape[1]
    m, k = max(2, round((t1 - t0) / POINT)), max(2, round(frise.pas / POINT))
    w = cv2.GaussianBlur(np.hstack([w] * 3).astype(np.float32), (0, 0), 0.35 * POINT / (frise.t[1] - frise.t[0]))[:, n:2 * n]
    t, u = t0 + (np.arange(m) + 0.5) / m * (t1 - t0), (np.arange(k) + 0.5) / k * n
    w = cv2.remap(np.hstack([w, w[:, :1]]), np.repeat(u[None], m, 0).astype(np.float32), np.repeat(((t - frise.t[0]) / (frise.t[1] - frise.t[0]))[:, None], k, 1).astype(np.float32),
                  cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    bas, relief = float(w.min()), float(np.ptp(w))
    # (du plafond vers le mur, et de gauche à droite pour qui le regarde de la pièce : le long du mur va vers sa gauche)
    lignes = ["".join(f"{round(255 * (h - bas) / relief):02x}" for h in rang[::-1]) for rang in w[::-1].tolist()]
    return {"releve": lignes, "pas": round(frise.pas, 4), "relief": round(relief, 4)}, max(-bas, 0.0)


def poser(profil: dict, rang: int, motif: dict, creux: float) -> dict:
    """Ce profil, son trait de ce rang portant ce motif, au fond d'une réserve profonde de `creux` mètres : les plus hauts reliefs dépassent un peu de ses bords, les plus bas
    restent au fond."""
    traits, (kx, ky) = profil["traits"], _echelles(profil)
    t = traits[rang]
    a, b = t["long"] * kx, t.get("avance", 0.0) * ky
    long, avance = creux * b / math.hypot(a, b) / kx, -creux * a / math.hypot(a, b) / ky
    dedans, dehors = {"forme": "droit", "long": round(long, 4), "avance": round(avance, 4)}, {"forme": "droit", "long": round(-long, 4), "avance": round(-avance, 4)}
    if "au_bout" in t:
        dehors["au_bout"] = t["au_bout"]
    porte = {**{k: q for k, q in t.items() if k != "au_bout"}, "motif": motif}
    return {**profil, "traits": [*traits[:rang], dedans, porte, dehors, *traits[rang + 1:]]}
