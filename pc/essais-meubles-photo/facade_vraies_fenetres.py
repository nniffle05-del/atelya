"""ESSAI 7 de la vue par les fenêtres d'app-004 (22/12/2026) : l'immeuble d'en face refait avec les VRAIES fenêtres des photos.

Pourquoi : les essais 4 à 6 projetaient les photos sur la toile d'après la place calculée de l'appareil. Les photos du séjour (07)
et de la chambre (12) plaçaient alors la même fenêtre d'en face à 1,4 m l'une de l'autre, et l'IA, pour cacher le raccord,
inventait un autre immeuble. Décision de NT (15 h 17) : garder le même immeuble.

La méthode, sans IA et sans la place de l'appareil :
1. REDRESSER chaque photo nettoyée (essai 3) par une homographie calée sur le mur d'en face lui-même : bords verticaux des ouvertures,
   lignes d'appui, linteaux. Une ligne horizontale du mur a la même hauteur aux deux bouts ; un bord d'ouverture a le même x sur
   tous les étages. Les deux photos se superposent alors à 1 cm près.
2. MUR : la clarté du mur nu est mise à plat (surface du 2e degré), même blanc cassé partout.
3. FENÊTRES : chaque module est une vraie fenêtre des photos ; pour qu'elles ne soient pas toutes pareilles, on échange leurs
   VITRAGES (voilages, store, dentelle, reflet du ciel, pièce sombre), eux aussi pris sur les photos.
4. FAÇADE : modules posés à pas régulier, corniches et bandeaux prolongés d'un seul trait avec leur profil réel, descente d'eau
   réelle à l'angle des deux sections.

RÉEL : tout ce que les deux photos montrent. SUPPOSÉ : les fenêtres de part et d'autre, le toit, le ciel ; le rez-de-chaussée vient
d'un dessin de l'IA (essai 6), remis à l'échelle des vraies fenêtres.

DEUX VERSIONS, une par pièce : la partie gauche de l'immeuble est en retrait, donc décalée d'environ 45 cm selon la pièce d'où on la
regarde, et la fenêtre centrale garde le reflet propre à chaque photo.

L'image fait 1 cm par point. Repères pour la caler sur la toile (x, y) : ouverture de la fenêtre centrale, haut (1850 ; 1116,5) et
(1985 ; 1116,5) ; dessus de son appui (1850 ; 1319,5) et (1985 ; 1319,5).

LIMITE : les repères sont pris à la main sur ces deux photos. Pour tous les logements : chantier 113.

    python pc/essais-meubles-photo/facade_vraies_fenetres.py <photo séjour nettoyée> <photo chambre nettoyée> <façade IA essai 6> <sortie>
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

PPM = 200                # points par mètre pendant le montage
SORTIE_PPM = 100         # points par mètre de l'image rendue
ETAGE_M = 3.12           # d'une ligne d'appui à la suivante (mesuré par la projection de l'essai 6)
OUVERTURE_M = 1.35       # largeur d'une ouverture, idem
MUR = np.array([247.0, 246.0, 240.0], np.float32)
GAUCHE, DROITE, HAUT, BAS = -18.5, 11.2, -13.3, 5.85   # la façade, en mètres ; x = 0 au bord gauche de la fenêtre centrale,
#                                                        y = 0 sous son appui en zinc, y vers le bas
PAS = 2.78               # d'une colonne de fenêtres à la suivante

# (x, y dans la photo nettoyée, x en mètres ou None, hauteur : mètres, nom d'une ligne horizontale, ou None)
REPERES = {
    "chambre": [
        (247, 60, 0, None), (247, 237, 0, -ETAGE_M), (243, 383, 0, "linteau"), (243, 650, 0, None), (244, 796, 0, "linteau bas"),
        (247, 149, None, "main courante haut"), (499, 115, None, "main courante haut"), (498, 60, OUVERTURE_M, None),
        (498, 212, OUVERTURE_M, -ETAGE_M), (500, 367, OUVERTURE_M, "linteau"), (500, 660, OUVERTURE_M, None),
        (495, 820, OUVERTURE_M, "linteau bas"), (240, 670, None, 0.0), (510, 682, None, 0.0), (124, 376, None, "bandeau"),
        (566, 348, None, "bandeau"), (243, 566, None, "main courante"), (499, 572, None, "main courante")],
    "sejour": [
        (355, 60, 0, None), (355, 257.5, 0, -ETAGE_M), (355, 393.5, 0, "linteau"), (355, 600, 0, None), (355.5, 798, 0, "linteau bas"),
        (526, 100, OUVERTURE_M, None), (526, 278, OUVERTURE_M, -ETAGE_M), (525, 403.5, OUVERTURE_M, "linteau"),
        (525, 600, OUVERTURE_M, None), (523, 780, OUVERTURE_M, "linteau bas"), (335, 687, None, 0.0), (520, 673.5, None, 0.0),
        (205, 362, None, "bandeau"), (537, 386, None, "bandeau")],
}
# ce que chaque photo voit de la façade (x0, y0, x1, y1 en mètres) et ses plages de mur nu
CADRES = {"sejour": (-2.05, -4.6, 1.5, 1.75), "chambre": (-1.4, -4.5, 1.7, 1.85)}
MURS_NUS = {
    "sejour": [(-0.95, -4.4, -0.1, -3.35), (-0.95, -2.88, 1.38, -2.48), (-0.95, -2.25, -0.12, -0.15), (-0.95, 0.4, 1.38, 0.6),
               (-0.95, 0.75, -0.1, 1.55), (1.35, -2.1, 1.42, -0.2), (-2.0, -2.85, -1.3, -2.45), (-1.42, -2.0, -1.3, -0.2),
               (-2.0, 0.4, -1.25, 0.6), (-1.4, 0.9, -1.25, 1.5)],
    "chambre": [(-0.7, -4.2, -0.1, -3.35), (-0.7, -2.88, 1.6, -2.4), (-0.7, -2.1, -0.1, -0.2), (1.4, -2.1, 1.62, -0.2),
                (-0.7, 0.25, 1.6, 0.7), (-0.7, 0.9, -0.1, 1.6), (1.4, 0.9, 1.62, 1.6), (1.35, -4.1, 1.62, -3.4)],
}


# ---------------------------------------------------------------- petites aides
def pts(metres: float) -> int:
    return int(round(metres * PPM))


def lire(chemin) -> np.ndarray:
    return np.asarray(Image.open(chemin).convert("RGB")).astype(np.float32)


def redimensionner(a: np.ndarray, largeur: int, hauteur: int) -> np.ndarray:
    taille = (max(1, largeur), max(1, hauteur))
    return np.stack([np.asarray(Image.fromarray(a[..., c]).resize(taille, Image.BICUBIC)) for c in range(3)], -1).clip(0, 255)


def coller(fond: np.ndarray, image: np.ndarray, x: int, y: int, fondu: int = 3) -> None:
    h, w = image.shape[:2]
    rampe = lambda n: np.minimum(1, (np.minimum(np.arange(n), np.arange(n)[::-1]) + 1) / (fondu + 1))
    m = (rampe(h)[:, None] * rampe(w)[None])[..., None].astype(np.float32)
    zone = fond[y:y + h, x:x + w]
    zone[:] = zone * (1 - m) + image * m


def bruit_doux(rng, lignes: int, colonnes: int, hauteur: int, largeur: int) -> np.ndarray:
    grille = rng.normal(0, 1, (lignes, colonnes)).astype(np.float32)
    return np.asarray(Image.fromarray(grille).resize((largeur, hauteur), Image.BICUBIC))[..., None]


# ---------------------------------------------------------------- 1. redresser
def homographie(reperes: list[tuple], nom: str = "") -> np.ndarray:
    """L'homographie photo → façade (mètres), par moindres carrés ; la hauteur des lignes nommées est trouvée en même temps."""
    lignes = sorted({r[3] for r in reperes if isinstance(r[3], str)})
    P = np.array([[r[0], r[1]] for r in reperes], float)
    centre, echelle = P.mean(0), P.std()
    Q = (P - centre) / echelle

    def ecarts(t):
        h, y = t[:8], dict(zip(lignes, t[8:]))
        d = h[6] * Q[:, 0] + h[7] * Q[:, 1] + 1
        X, Y = (h[0] * Q[:, 0] + h[1] * Q[:, 1] + h[2]) / d, (h[3] * Q[:, 0] + h[4] * Q[:, 1] + h[5]) / d
        e = [X[i] - r[2] for i, r in enumerate(reperes) if r[2] is not None]
        e += [Y[i] - (y[r[3]] if isinstance(r[3], str) else r[3]) for i, r in enumerate(reperes) if r[3] is not None]
        return np.array(e)

    t = np.concatenate([[OUVERTURE_M * echelle / 255, 0, 0.6, 0, ETAGE_M * echelle / 440, -1.5, 0, 0], np.zeros(len(lignes))])
    amorti = 1e-3
    for _ in range(200):                                         # Levenberg-Marquardt
        e = ecarts(t)
        J = np.stack([(ecarts(t + 1e-6 * np.eye(len(t))[k]) - e) / 1e-6 for k in range(len(t))], 1)
        A = J.T @ J
        pas = np.linalg.solve(A + amorti * np.diag(np.diag(A) + 1e-9), -J.T @ e)
        if (ecarts(t + pas) ** 2).sum() < (e ** 2).sum():
            t, amorti = t + pas, max(amorti / 3, 1e-12)
        else:
            amorti *= 5
        if np.abs(pas).max() < 1e-10:
            break
    e = ecarts(t)
    print(f"{nom} : écart moyen {100 * np.sqrt((e ** 2).mean()):.1f} cm, le pire {100 * np.abs(e).max():.1f} cm")
    N = np.array([[1 / echelle, 0, -centre[0] / echelle], [0, 1 / echelle, -centre[1] / echelle], [0, 0, 1]])
    return np.array([[t[0], t[1], t[2]], [t[3], t[4], t[5]], [t[6], t[7], 1]]) @ N


class Photo:
    """Une photo nettoyée, redressée de face, mur mis à plat. `morceau` se demande en mètres sur la façade."""

    def __init__(self, chemin, piece: str):
        self.H = homographie(REPERES[piece], piece)
        self.x0, self.y0, x1, y1 = CADRES[piece]
        k = 2 * PPM                                              # calculée deux fois plus grande puis réduite : pas d'escaliers
        B = np.linalg.inv(self.H) @ np.array([[1 / k, 0, self.x0], [0, 1 / k, self.y0], [0, 0, 1]])
        taille = (int((x1 - self.x0) * k), int((y1 - self.y0) * k))
        im = Image.open(chemin).convert("RGB").transform(taille, Image.PERSPECTIVE, (B / B[2, 2]).ravel()[:8], Image.BICUBIC)
        self.a = np.asarray(im.resize((taille[0] // 2, taille[1] // 2), Image.BOX)).astype(np.float32)
        self._aplatir(MURS_NUS[piece])

    def morceau(self, x0, y0, x1, y1) -> np.ndarray:
        return self.a[pts(y0 - self.y0):pts(y1 - self.y0), pts(x0 - self.x0):pts(x1 - self.x0)].copy()

    def _aplatir(self, plages) -> None:
        places, couleurs = [], []
        for x0, y0, x1, y1 in plages:
            for y in np.linspace(y0, y1, 7)[:-1]:
                for x in np.linspace(x0, x1, 7)[:-1]:
                    z = self.morceau(x, y, x + (x1 - x0) / 6, y + (y1 - y0) / 6).reshape(-1, 3)
                    if len(z) > 20 and z.mean() > 222 and z.std(0).mean() < 3.2:      # clair et uni : du mur
                        places.append((x + (x1 - x0) / 12, y + (y1 - y0) / 12))
                        couleurs.append(np.median(z, 0))
        base = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1)
        places = np.array(places)
        C, *_ = np.linalg.lstsq(base(places[:, 0], places[:, 1]), np.array(couleurs), rcond=None)
        y, x = np.mgrid[0:self.a.shape[0], 0:self.a.shape[1]].astype(np.float32)
        mur = np.clip(base(x / PPM + self.x0, y / PPM + self.y0) @ C, 215, 256).astype(np.float32)
        self.a = np.clip(self.a * (MUR / mur), 0, 255)


# ---------------------------------------------------------------- 2. modules d'étage
X_MODULE, L_MODULE = -1.0, 1.42          # un module va de x = -1,00 à 1,42 autour de la fenêtre [0 ; 1,35]
HAUT_PLUS_1, HAUT_0, HAUT_MOINS_1, BAS_MOINS_1 = -5.10, -2.65, 0.47, 3.41      # coupes entre étages, dans du mur nu
# vitres de la fenêtre centrale : bords des deux battants, haut (au-dessus de la petite traverse), bas (jusqu'au garde-corps)
VITRES = {"sejour": (((0.045, 0.500), (0.670, 1.150)), (-2.035, -1.450), (-1.413, -0.812), (-0.795, -0.175)),
          "chambre": (((0.142, 0.722), (0.880, 1.280)), (-1.975, -1.412), (-1.362, -0.765), (-0.735, -0.200))}
MIROIR = slice(None, None, -1)


class Modules:
    def __init__(self, sejour: Photo, chambre: Photo):
        s, c = sejour.morceau, chambre.morceau
        self.s, self.c = s, c
        store = s(-2.02, -1.94, -1.615, -0.965)                  # le store traverse sa petite traverse : on l'enlève
        self.v = {
            "voilages": c(0.150, -1.965, 0.715, -1.425), "sombre": s(0.055, -2.02, 0.49, -1.465),
            "ciel": s(0.02, -4.325, 0.475, -3.94), "ciel et rideau": s(0.665, -4.325, 1.135, -3.94),
            "rideau clair": c(0.16, -4.29, 0.71, -3.93), "gris": c(0.885, -4.29, 1.295, -3.95),
            "store": np.concatenate([store[:pts(0.44)], store[pts(0.52):]], 0), "dentelle": s(-2.0, 0.97, -1.69, 1.53),
            "rideau sombre": c(0.135, 0.935, 0.71, 1.49), "plante": c(0.885, 0.95, 1.265, 1.32)}

    def vitrage(self, nom: str) -> np.ndarray:
        """Un vitrage par son nom ; « -nom » = le même en miroir."""
        return self.v[nom[1:]][:, MIROIR] if nom.startswith("-") else self.v[nom]

    def _vitrer(self, a, x0, y0, piece, noms) -> None:
        battants, haut, bas, rail = VITRES[piece]
        for (xa, xb), nom in zip(battants, noms):
            largeur, hauteur = pts(xb - xa), pts(bas[1] - haut[0])
            t = redimensionner(self.vitrage(nom), largeur, hauteur)
            coller(a, t[:pts(haut[1] - haut[0])], pts(xa - x0), pts(haut[0] - y0), 2)
            coller(a, t[pts(bas[0] - haut[0]):], pts(xa - x0), pts(bas[0] - y0), 2)
            # derrière le garde-corps : la même vitre en plus sombre ; le fer et les montants blancs restent devant
            z = a[pts(rail[0] - y0):pts(rail[1] - y0), pts(xa - x0):pts(xb - x0)]
            fond = redimensionner(t[-60:], largeur, z.shape[0]) * 0.8
            clarte = z.mean(2, keepdims=True)
            devant = np.maximum(np.clip((78 - clarte) / 26, 0, 1), np.clip((clarte - 150) / 40, 0, 1))
            z[:] = np.clip((z * 0.45 + fond * 0.55) * (1 - devant) + z * devant, 0, 255)

    def etage(self, piece: str = "sejour", vitres: tuple | None = None) -> np.ndarray:
        """L'étage de la fenêtre centrale (−2,65 à +0,47), mur de la photo du séjour, fenêtre de l'une ou l'autre photo."""
        a = self.s(X_MODULE, HAUT_0, L_MODULE, HAUT_MOINS_1)
        if piece == "sejour":
            if vitres:
                self._vitrer(a, X_MODULE, HAUT_0, piece, vitres)
            return a
        f = self.c(-0.05, -2.10, 1.40, -0.105)
        if vitres:
            self._vitrer(f, -0.05, -2.10, piece, vitres)
        self._effacer_bouts(a, HAUT_0, -0.85, -0.09)
        coller(a, f, pts(-0.05 - X_MODULE), pts(-2.10 - HAUT_0), 6)
        return a

    @staticmethod
    def _effacer_bouts(a, y0, haut, bas) -> None:
        """Le bout du garde-corps de la photo du séjour dépasse à gauche de l'ouverture : remis en mur nu."""
        r = slice(pts(haut - y0), pts(bas - y0))
        a[r, pts(0.885):pts(0.98)] = a[r, pts(0.83):pts(0.88)].mean(1, keepdims=True)

    def dessus(self, piece: str = "sejour") -> np.ndarray:
        """L'étage du dessus : réel de −4,34 à −2,65 (fenêtre basse), linteau repris de l'étage 0, mur nu au-dessus."""
        a = self.s(X_MODULE, -4.34, L_MODULE, HAUT_0)
        if piece == "chambre":
            f = self.c(-0.04, -4.24, 1.40, -3.14)
            f = np.concatenate([f[:1].repeat(pts(0.10), 0), f], 0)
            self._effacer_bouts(a, -4.34, -3.85, -3.17)
            coller(a, f, pts(-0.04 - X_MODULE), 0, 6)
            a[:3] = a[3:4]
        linteau = self.s(X_MODULE, -2.24, L_MODULE, -2.035)
        return np.concatenate([np.tile(MUR, (pts(-4.545 - HAUT_PLUS_1), a.shape[1], 1)), linteau, a], 0)

    def dessous_central(self, hautes: tuple, basses: tuple) -> np.ndarray:
        """L'étage du dessous de la colonne centrale : réel de 0,47 à 1,48, le bas (caché par notre garde-corps) repris de l'étage 0."""
        h = self.s(X_MODULE, HAUT_MOINS_1, L_MODULE, 1.48)
        for (xa, xb), nom in zip(((0.004, 0.474), (0.655, 1.158)), hautes):
            coller(h, redimensionner(self.vitrage(nom), pts(xb - xa), pts(0.63)), pts(xa - X_MODULE), pts(0.85 - HAUT_MOINS_1), 2)
        b = self.etage("sejour", basses)[pts(-1.46 - HAUT_0):]
        x = np.arange(b.shape[1]) / PPM + X_MODULE               # montants du bas alignés sur ceux du haut
        c = (np.interp(x, [-1.0, -0.10, 0.004, 0.474, 0.655, 1.158, 1.335, 1.42], [-1.0, -0.10, 0.045, 0.5, 0.67, 1.15, 1.34, 1.42])
             - X_MODULE) * PPM
        i = np.clip(np.floor(c).astype(int), 0, b.shape[1] - 2)
        f = (c - i)[None, :, None].astype(np.float32)
        return np.concatenate([h, b[:, i] * (1 - f) + b[:, i + 1] * f], 0)

    def dessous(self, etage: np.ndarray) -> np.ndarray:
        """L'étage du dessous des autres colonnes : la moulure réelle du linteau, une fenêtre complète de l'étage 0."""
        moulure = self.s(X_MODULE, HAUT_MOINS_1, L_MODULE, 0.80)
        return np.concatenate([moulure, etage[pts(-2.175 - HAUT_0):]], 0)[:pts(BAS_MOINS_1 - HAUT_MOINS_1)]


class ModulesRetrait:
    """La section en retrait (à gauche) : la photo du séjour montre la moitié droite de ses fenêtres, l'autre moitié est son miroir."""
    AXE, MENEAU, BORD = -2.150, 0.085, -1.995                    # axe de la fenêtre, demi-meneau, premier point vu sans notre cadre

    def __init__(self, modules: Modules, fin: float):
        self.m, self.fin = modules, fin
        e0 = modules.etage()
        self.meneau = e0[pts(-1.38 - HAUT_0):pts(-0.85 - HAUT_0), pts(0.505 - X_MODULE):pts(0.665 - X_MODULE)]
        self.etage0 = self._fenetre(HAUT_0, HAUT_MOINS_1, -2.04, -0.90)
        self.largeur = self.etage0.shape[1] / PPM

    def _fenetre(self, y0, y1, chassis_haut, chassis_bas) -> np.ndarray:
        d = self.m.s(self.BORD, y0, self.fin, y1)
        v, manque = pts(0.30), pts(self.BORD - self.AXE - self.MENEAU)
        etirer = lambda plus: np.concatenate([redimensionner(d[:, :v], v + plus, d.shape[0]), d[:, v:]], 1)
        avec, sans = etirer(manque), etirer(manque + pts(self.MENEAU))
        out = np.concatenate([sans[:, MIROIR], sans], 1)
        r0, r1 = pts(chassis_haut - y0), pts(chassis_bas - y0)   # sur la hauteur du châssis : un meneau entre les deux battants
        out[r0:r1] = np.concatenate([avec[r0:r1, MIROIR], redimensionner(self.meneau, 2 * pts(self.MENEAU), r1 - r0), avec[r0:r1]], 1)
        return out

    def dessus(self) -> np.ndarray:
        f = self._fenetre(-4.20, HAUT_0, -4.20, -3.78)
        linteau = self.etage0[pts(-2.17 - HAUT_0):pts(-1.95 - HAUT_0)]
        return np.concatenate([np.tile(MUR, (pts(-4.42 - HAUT_PLUS_1), f.shape[1], 1)), linteau, f], 0)

    def dessous(self) -> np.ndarray:
        f = self._fenetre(HAUT_MOINS_1, 1.50, 0.88, 1.50)
        return np.concatenate([f, self.etage0[pts(-1.49 - HAUT_0):]], 0)[:pts(BAS_MOINS_1 - HAUT_MOINS_1)]

    def vitre(self, gauche: str, droite: str) -> np.ndarray:
        a = self.etage0.copy()
        milieu, meneau, largeur = a.shape[1] // 2, pts(self.MENEAU), pts(-1.61 - self.AXE - self.MENEAU)
        hauteur = pts(-0.965 + 1.955)
        for haut, bas in ((-1.955, -1.475), (-1.44, -0.965)):
            r, d, n = pts(haut - HAUT_0), pts(haut + 1.955), pts(bas - HAUT_0) - pts(haut - HAUT_0)
            for nom, x in ((gauche, milieu - meneau - largeur), (droite, milieu + meneau)):
                coller(a, redimensionner(self.m.vitrage(nom), largeur, hauteur)[d:d + n], x, r, 2)
        return a


# ---------------------------------------------------------------- 3. façade
class Facade:
    def __init__(self, sejour: Photo, chambre: Photo, rez: np.ndarray, piece: str):
        self.rng = np.random.default_rng(4)
        self.piece, self.s, self.c = piece, sejour.morceau, chambre.morceau
        self.decal = 0.0 if piece == "sejour" else 0.45          # la section en retrait, vue de la chambre
        self.F = np.tile(MUR, (pts(BAS - HAUT), pts(DROITE - GAUCHE), 1))
        self.modules = Modules(sejour, chambre)
        self._sections()
        self._lignes_horizontales()
        self._descentes_d_eau()
        self._toit_et_ciel()
        self._rez_de_chaussee(rez)
        y = pts(-5.0 - HAUT)                                     # légère patine : une façade n'est jamais parfaitement unie
        self.F[y:] *= 1 + 0.008 * bruit_doux(self.rng, 22, 34, *self.F.shape[:2])[y:]

    def image(self) -> Image.Image:
        im = Image.fromarray(np.clip(self.F, 0, 255).astype(np.uint8))
        return im.resize((im.width * SORTIE_PPM // PPM, im.height * SORTIE_PPM // PPM), Image.LANCZOS)

    def poser(self, module, x, y, gauche=0.10, droite=0.10) -> None:
        """Pose un module (coin en mètres) ; ses bords gauche et droit se fondent dans le mur nu."""
        h, w = module.shape[:2]
        c, r = pts(x - GAUCHE), pts(y - HAUT)
        c0, c1, r0, r1 = max(0, c), min(self.F.shape[1], c + w), max(0, r), min(self.F.shape[0], r + h)
        if c1 <= c0 or r1 <= r0:
            return
        m = np.ones(w, np.float32)
        a, b = int(gauche * PPM), int(droite * PPM)
        if a:
            m[:a] = np.linspace(0, 1, a)
        if b:
            m[-b:] = np.minimum(m[-b:], np.linspace(1, 0, b))
        m = m[c0 - c:c1 - c][None, :, None]
        z = self.F[r0:r1, c0:c1]
        z[:] = z * (1 - m) + module[r0 - r:r1 - r, c0 - c:c1 - c] * m

    def bande(self, profil, x0, x1, y) -> None:
        """Un profil vertical (corniche, bandeau) tiré d'un seul trait de x0 à x1."""
        c0, c1, r = max(0, pts(x0 - GAUCHE)), min(self.F.shape[1], pts(x1 - GAUCHE)), pts(y - HAUT)
        profil = profil[:self.F.shape[0] - r]
        grain = np.repeat(self.rng.normal(0, 1, (len(profil), (c1 - c0) // 40 + 2, 1)).astype(np.float32), 40, 1)[:, :c1 - c0]
        self.F[r:r + len(profil), c0:c1] = np.clip(profil[:, None] + 0.8 * grain, 0, 255)

    def _sections(self) -> None:
        m = self.modules
        autre = "chambre" if self.piece == "sejour" else "sejour"
        e, central = m.etage, m.dessous_central(("rideau sombre", "plante"), ("rideau sombre", "sombre"))
        # à droite : k = 0 est la vraie colonne des photos
        droite = [(m.dessus(self.piece), e(self.piece), central),
                  (m.dessus(autre), e("sejour", ("voilages", "sombre")), m.dessous(e("sejour", ("-ciel et rideau", "ciel")))),
                  (m.dessus("sejour"), e("chambre", ("rideau clair", "-rideau clair")), m.dessous(e("sejour", ("dentelle", "-dentelle")))),
                  (m.dessus("chambre"), e("sejour", ("store", "-store")), m.dessous(e("chambre", ("rideau sombre", "gris")))),
                  (m.dessus("sejour"), e("sejour", ("ciel", "ciel et rideau")), m.dessous(e("sejour", ("sombre", "voilages"))))]
        self.colonnes_droite = [OUVERTURE_M / 2 + k * PAS for k in range(5)]
        for k, etages in enumerate(droite):
            for module, y in zip(etages, (HAUT_PLUS_1, HAUT_0, HAUT_MOINS_1)):
                self.poser(module, k * PAS + X_MODULE, y)
        # à gauche : modules en miroir, on voit l'autre côté de l'épaisseur du mur
        gauche = [(m.dessus("chambre"), e("sejour", ("-store", "store")), m.dessous(e("sejour", ("sombre", "-sombre")))),
                  (m.dessus("sejour"), e("sejour", ("rideau clair", "gris")), m.dessous(e("sejour", ("dentelle", "-dentelle")))),
                  (m.dessus("chambre"), e("chambre", ("voilages", "rideau sombre")), m.dessous(e("sejour", ("ciel", "ciel et rideau")))),
                  (m.dessus("sejour"), e("sejour", ("ciel", "ciel et rideau")), m.dessous(e("chambre", ("rideau clair", "gris")))),
                  (m.dessus("chambre"), e("sejour", ("voilages", "-voilages")), m.dessous(e("sejour", ("store", "-store"))))]
        self.colonnes_gauche = [-7.55 + self.decal - k * PAS for k in range(5)]
        vers_miroir = OUVERTURE_M / 2 - L_MODULE
        for centre, etages in zip(self.colonnes_gauche, gauche):
            for module, y in zip(etages, (HAUT_PLUS_1, HAUT_0, HAUT_MOINS_1)):
                self.poser(module[:, MIROIR], centre + vers_miroir, y)
        # au milieu : la section en retrait, deux colonnes
        r = ModulesRetrait(m, -1.30 if self.piece == "sejour" else -1.375)
        axe, ecart = r.AXE + self.decal, 2.62
        self.colonnes_retrait = [axe, axe - ecart]
        x = axe - r.largeur / 2
        for module, y in ((r.dessus(), HAUT_PLUS_1), (r.etage0, HAUT_0), (r.dessous(), HAUT_MOINS_1)):
            self.poser(module, x, y, 0.08, 0.0)
        self.poser(m.dessus("chambre")[:, MIROIR], axe - ecart + vers_miroir, HAUT_PLUS_1)
        self.poser(r.vitre("rideau clair", "gris"), x - ecart, HAUT_0, 0.08, 0.08)
        bas = np.concatenate([r.dessous()[:pts(0.86 - HAUT_MOINS_1)], r.vitre("voilages", "sombre")[pts(-2.08 - HAUT_0):]], 0)
        self.poser(bas[:pts(BAS_MOINS_1 - HAUT_MOINS_1)], x - ecart, HAUT_MOINS_1, 0.08, 0.08)
        self._angles(r.fin + self.decal, x - ecart - 0.02)

    def _angles(self, fin_retrait: float, debut_retrait: float) -> None:
        """L'angle entre la section centrale et celle en retrait : le vrai mur de la photo ; le même en miroir à l'autre bout."""
        if self.piece == "sejour":
            g0, g1, vue, y0, y1, bords = fin_retrait, -0.90, self.s, -4.30, 0.42, (0.0, 0.06)
        else:
            g0, g1, vue, y0, y1, bords = -0.935, -0.70, self.c, -4.15, 1.50, (0.03, 0.03)
        self.poser(vue(g0, y0, g1, y1), g0, y0, *bords)
        if self.piece == "sejour":
            self.F[pts(0.42 - HAUT):pts(BAS_MOINS_1 - HAUT), pts(g0 - GAUCHE):pts(g1 - GAUCHE)] = MUR
        else:
            for a, b, y in ((0.60, 1.45, 1.45), (0.60, 1.45, 2.10), (-0.25, 0.50, 2.69)):
                self.poser(vue(g0, a, g1, b), g0, y, *bords)
        for a, b, y in ((y0, y0 + min(y0 - HAUT_PLUS_1, 0.8), HAUT_PLUS_1), (y0, y0 + 0.75, y0 - 0.75)):
            self.poser(vue(g0, a, g1, b)[::-1], g0, y, *bords)
        r = slice(pts(HAUT_PLUS_1 - HAUT), pts(BAS_MOINS_1 - HAUT))
        angle = self.F[r, pts(g0 - GAUCHE):pts(g1 - GAUCHE)].copy()
        c = pts(debut_retrait - (g1 - g0) - GAUCHE)
        self.F[r, c:c + angle.shape[1]] = angle[:, MIROIR]
        self.arete = -1.085 if self.piece == "sejour" else -0.80
        self.arete_gauche = debut_retrait - (self.arete - g0 if self.piece == "sejour" else 0.12)

    def _profil(self, x0, x1, y0, y1, debut: int, fin: int) -> np.ndarray:
        """Le profil réel d'une corniche ou d'un bandeau (photo du séjour), ses deux bouts ramenés à la couleur du mur."""
        p = np.median(self.s(x0, y0, x1, y1), 1)
        for n, r, rampe in ((debut, slice(None, debut), (0, 1)), (fin, slice(-fin, None), (1, 0))):
            if n:
                f = np.linspace(*rampe, n)[:, None]
                p[r] = p[r] * f + MUR * (1 - f)
        return p

    def _lignes_horizontales(self) -> None:
        haut, haut_r = -0.118, -0.10
        self.corniche = self._profil(-0.42, -0.15, haut, 0.42, 0, 16)
        corniche_r = self._profil(-1.95, -1.55, haut_r, 0.42, 0, 16)
        sections = [((self.arete, DROITE), self.colonnes_droite, self.corniche, haut, self._profil(-0.60, -0.15, -2.45, -2.25, 6, 6)),
                    ((GAUCHE, self.arete_gauche), self.colonnes_gauche, self.corniche, haut, self._profil(-0.60, -0.15, -2.45, -2.25, 6, 6)),
                    ((self.arete_gauche, self.arete), self.colonnes_retrait, corniche_r, haut_r, self._profil(-1.95, -1.45, -2.45, -2.22, 6, 6))]
        for (x0, x1), colonnes, corniche, debut, bandeau in sections:
            for y in (-ETAGE_M, 0.0, 2.94):
                d = pts(-0.086 - debut)                          # sous une fenêtre, on garde les pieds du garde-corps
                self.bande(corniche[d:], x0, x1, y - 0.086)
                bords = [x0] + [b for c in sorted(colonnes) for b in (c - 0.735, c + 0.735)] + [x1]
                for a, b in zip(bords[::2], bords[1::2]):
                    if b > a:
                        self.bande(corniche[:d], a, b, y + debut)
            self.bande(bandeau, x0, x1, -2.45)

    def _descentes_d_eau(self) -> None:
        """La descente d'eau de la photo de la chambre (son coude compris) passe devant les corniches, aux deux angles."""
        droite = -0.905 if self.piece == "chambre" else self.arete - 0.09
        for x, miroir in ((droite, False), (self.arete_gauche - 0.09, True)):
            for y0, y1, y in ((-4.15, -3.2, -5.02), (-4.15, -3.15, -4.15), (-3.20, 1.50, -3.20), (0.60, 1.45, 1.45),
                              (0.60, 1.20, 2.28), (-0.25, 0.35, 2.69)):
                z = self.c(-0.905, y0, -0.725, y1)
                self.poser(z[:, MIROIR] if miroir else z, x, y, 0.02, 0.02)

    def _toit_et_ciel(self) -> None:
        F, largeur = self.F, self.F.shape[1]
        self.bande(self.corniche, GAUCHE, DROITE, HAUT_PLUS_1 - 0.42)
        for y0, y1, clair, fonce in ((-8.0, HAUT_PLUS_1 - 0.42, (176, 184, 193), (150, 159, 170)), (-8.75, -8.0, (196, 202, 208), (186, 193, 200))):
            r0, r1 = pts(y0 - HAUT), pts(y1 - HAUT)
            t = np.linspace(0, 1, r1 - r0)[:, None, None]
            zinc = np.tile((np.array(clair) * (1 - t) + np.array(fonce) * t).astype(np.float32), (1, largeur, 1))
            for x in range(20, largeur, 104):                    # joints debout du zinc, une feuille tous les 52 cm
                zinc[:, x:x + 4] *= 1.10
                zinc[:, x + 4:x + 8] *= 0.86
                zinc[:, max(0, x - 96):x] *= 1 + self.rng.normal(0, 0.018)
            F[r0:r1] = zinc * (1 + 0.009 * bruit_doux(self.rng, (r1 - r0) // 30 + 2, largeur // 26 + 2, r1 - r0, largeur))
        r = pts(-8.0 - HAUT)
        F[r - 5:r + 3] = (212, 217, 221)
        F[r + 3:r + 12] *= 0.80
        r = pts(-8.75 - HAUT)
        F[r - 3:r + 3] = (168, 175, 183)
        t = np.linspace(0, 1, r - 3)[:, None, None]
        F[:r - 3] = np.array([222, 230, 239.0]) * (1 - t) + np.array([240, 243, 246.0]) * t
        for k, centre in enumerate(self.colonnes_gauche + self.colonnes_retrait + self.colonnes_droite):
            self._lucarne(centre, k)

    def _lucarne(self, centre: float, k: int) -> None:
        vitres = (("ciel", "ciel et rideau"), ("voilages", "sombre"), ("rideau clair", "-rideau clair"))[k % 3]
        f = self.modules.etage("sejour", vitres)[pts(-2.135 - HAUT_0):pts(-0.815 - HAUT_0), pts(-0.03 - X_MODULE):pts(1.25 - X_MODULE)]
        f = redimensionner(f, int(f.shape[1] * 0.86), int(f.shape[0] * 0.86))
        h, w, j = *f.shape[:2], 26
        cadre = np.full((h + j + 30, w + 2 * j, 3), (206, 211, 216), np.float32)
        cadre[:, :4] *= 0.8
        cadre[:, -4:] *= 0.8
        cadre[:8] = (222, 226, 229)
        cadre[8:14] *= 0.82
        cadre[j:j + h, j:j + w] = f
        cadre[j + h:] = (188, 195, 202)
        cadre[j + h:j + h + 5] *= 0.8
        y, x = pts(-5.62 - HAUT) - cadre.shape[0], pts(centre - GAUCHE) - cadre.shape[1] // 2
        x0, x1 = max(0, x), min(self.F.shape[1], x + cadre.shape[1])
        if x1 > x0:
            self.F[y:y + cadre.shape[0], x0:x1] = cadre[:, x0 - x:x1 - x]
            self.F[y:y + cadre.shape[0], x1:x1 + 14] *= 0.86    # ombre portée

    def _rez_de_chaussee(self, facade_ia: np.ndarray) -> None:
        g = facade_ia[402:640]
        g = np.concatenate([g[:, 30:574], g[:, 846:1452]], 1)    # sans le morceau de photo collé au milieu
        g = np.clip(g * (MUR * 0.985 / np.median(g[2:14].reshape(-1, 3), 0)), 0, 255)
        g = redimensionner(g, int(g.shape[1] * PPM / 91), int(g.shape[0] * PPM / 91))      # 91 points par mètre : ses fenêtres font 1,2 m
        g = np.concatenate([g, g[:, MIROIR], g], 1)
        y, x = pts(3.40 - HAUT), pts(3.3)
        h = min(g.shape[0], self.F.shape[0] - y)
        self.F[y:y + h] = g[:h, x:x + self.F.shape[1]]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sejour")
    ap.add_argument("chambre")
    ap.add_argument("facade_ia")
    ap.add_argument("sortie")
    a = ap.parse_args()
    sejour, chambre, rez = Photo(a.sejour, "sejour"), Photo(a.chambre, "chambre"), lire(a.facade_ia)
    sortie = Path(a.sortie)
    sortie.mkdir(parents=True, exist_ok=True)
    for piece in ("sejour", "chambre"):
        im = Facade(sejour, chambre, rez, piece).image()
        im.save(sortie / f"facade-{piece}.png")
        print(piece, im.size)


if __name__ == "__main__":
    main()
