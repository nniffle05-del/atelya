"""MESURER UNE MOULURE EN TRAVERS DES PHOTOS (26/12/2026) : l'œil dit la suite des traits, l'ordinateur en donne les tailles.

Pourquoi. Première corniche lue à l'œil sur app-004 : la taille était bonne, le dessin trop simple (le bandeau 2,5 fois trop mince, les
filets 3 fois trop petits). Le contrôle comparait des lignes à des lignes, l'appareil supposé posé à 1,3° près ; il l'était à 2 ou 3° près,
et chaque arête avait trouvé une ligne qui n'était pas la sienne. Une ligne seule ne dit pas qui elle est ; la clarté entre les lignes, si.

Comment. En travers d'une moulure, la photo est une courbe de clarté (la moyenne de toute la longueur du mur : le grain disparaît). Cette
courbe se CALCULE pour n'importe quel profil :
  - chaque point du profil voit une partie de la pièce, le reste lui est caché par la moulure elle-même : le haut d'une gorge, sous un
    bandeau, ne voit presque que le bas des murs ; un bandeau debout voit toute la pièce (`tranches`) ;
  - d'où vient la lumière, on ne le sait pas : la clarté est une somme POSITIVE de ce que le point voit dans chaque tranche de direction, et
    la photo dit elle-même combien vaut chaque tranche (`expliquer`) ; le mur et le plafond peuvent être d'une autre peinture ;
  - vu de l'appareil, tout se range selon l'angle du regard : un appareil mal incliné fait glisser la courbe d'un bloc, sans la déformer.
On cherche alors les tailles des traits qui expliquent le mieux TOUTES les photos à la fois (`mesurer`) : deux photos prises de plus ou
moins près séparent ce qui monte de ce qui avance. Ce que l'œil a lu sert de départ, et retient la recherche.

Ce que cela ne sait pas faire seul (vu le 26/12/2026 sur la corniche d'app-004) : un bandeau haut suivi d'une petite gorge explique presque
aussi bien les photos qu'un bandeau bas suivi d'une grande. La coupe se lit donc d'abord dans un angle de la pièce, en vraie grandeur
(preparer_moulures.coupe_dans_l_angle) ; ses proportions, lues là à 3 mm près, ne sont PAS remesurées ici : sur une fausse corniche haussmannienne, la
mesure le long des murs n'y gagnait rien (2,9 mm d'écart moyen par trait au lieu de 2,7). Mais un angle qui n'est pas tout à fait à la place que le
plan lui donne (un coffre de cheminée plus profond) montre la bonne forme à la mauvaise TAILLE : le même angle d'app-004 donnait 21 cm sur une photo,
17 sur l'autre. La taille, elle, se mesure le long des murs, dont la distance est sûre : `mesurer_la_taille`, une seule inconnue pour toutes les photos.
La mesure de chaque trait reste pour les pièces dont aucun angle ne se voit bien.

Repère d'une corniche : (écart au mur, hauteur sous le plafond, négative). Une plinthe est une corniche à l'envers, le sol à la place du
plafond. Ni Blender ni photo ici : des courbes et des nombres. La prise des courbes est dans outils/lecture_photos/preparer_moulures.py.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from moteur import moulures

VERSION = "0.3.0"

DIRECTIONS = np.radians([-90.0, 0.0, 30.0, 60.0, 90.0, 180.0])  # les tranches : 0 = droit vers le bas, 90 = vers la pièce, négatif = vers le mur
VOIT = len(DIRECTIONS)  # colonnes : ces tranches, et ce qui donne sur la moulure elle-même
PAS = 0.0015  # m : la finesse du profil calculé
FINESSE = 0.0012  # m : celle des courbes, vue de l'appareil
AUTOUR = (1.3, 0.12)  # ce qui doit être expliqué, sur le mur et sur le plafond : la taille lue à l'œil, tant de fois, plus tant de mètres
FIN = 0.011  # m : plus serré que cela, c'est une ligne ; plus large, une ombre douce : les deux comptent autant
NETTETE = 0.002  # m : le relevé et le calcul sont tous deux flous d'autant : une arête n'a pas à tomber au millimètre
PEINTURE = 0.05  # une différence de peinture entre la moulure et le mur se paie un peu : sinon elle expliquerait n'importe quelle marche
BIAIS_MAX = np.radians(4.0)  # la place d'un appareil est approchée : on glisse la courbe de cela au plus…
BIAIS_COUTE = 0.03  # … et 2° coûtent autant que trois centièmes de ce qui reste inexpliqué
RETENUE = 0.01  # s'écarter de ce que l'œil a lu coûte un peu : un trait deux fois plus long, un demi-centième de ce qui reste inexpliqué
GRAIN = 0.004  # une photo ne s'explique jamais mieux que cela : le bruit, le grain du mur


@dataclass
class Courbe:
    """La clarté relevée en travers d'une moulure, sur une photo. `t` : la place sur l'angle déplié, en mètres (négatif sur le mur, positif
    sur le plafond ou le sol), croissante ; `clarte` : la clarté moyenne le long du mur ; `distance` de l'appareil au mur ; `hauteur` du
    plafond au-dessus de lui (ou de lui au-dessus du sol) ; `grain` : ce que couvre un pixel de la photo."""

    t: np.ndarray
    clarte: np.ndarray
    distance: float
    hauteur: float
    grain: float = 0.004  # m : ce que couvre un pixel de la photo, là-haut
    nom: str = ""
    poids: float = 1.0
    _pretes: dict = field(default_factory=dict, repr=False)

    def regard(self, t) -> np.ndarray:
        """L'angle sous lequel l'appareil voit cette place."""
        t = np.asarray(t, float)
        return np.where(t <= 0, np.arctan2(self.hauteur + t, self.distance), np.arctan2(self.hauteur, self.distance - np.minimum(t, 0.95 * self.distance)))

    def pas(self, gros: int = 1) -> float:
        """Un pas de la courbe, en angle : FINESSE vue de l'appareil, `gros` fois."""
        return gros * FINESSE / float(np.hypot(self.distance, self.hauteur))

    def prete(self, gros: int = 1) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(les angles à pas égal, la clarté, la même sans ses ombres douces)."""
        if gros not in self._pretes:
            a = self.regard(self.t)
            fin = np.arange(a[0], a[-1], self.pas())
            z = _lisser(np.interp(fin, a, self.clarte)[:, None], NETTETE * gros)[::gros]
            self._pretes[gros] = (fin[::gros], z[:, 0], (z - _lisser(z, FIN, gros))[:, 0])
        return self._pretes[gros]


def _lisser(q: np.ndarray, sigma: float, gros: int = 1) -> np.ndarray:
    """Chaque colonne, floue de `sigma` mètres."""
    sigma = sigma / (gros * FINESSE)
    r = max(1, int(2.5 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    p = np.pad(q, ((r, r), (0, 0)), mode="edge")
    return np.stack([np.convolve(p[:, i], k / k.sum(), "valid") for i in range(q.shape[1])], 1)


def tranches(points: list[tuple[float, float]], jusqu_ou: tuple[float, float] = (0.40, 0.40), pas: float = PAS,
             motifs: list[tuple[int, int]] = ()) -> tuple[np.ndarray, np.ndarray]:
    """(les points serrés du mur, de la moulure et du plafond : n × (écart, hauteur sous le plafond), ce que chacun voit : n × VOIT et plus).

    Les colonnes : la part de chaque tranche de direction (0 à 1, pesée par l'angle où elle arrive), puis la part qui donne sur la moulure
    elle-même ou sur le plafond, puis « c'est le mur », « c'est le plafond », et « c'est ce motif », un par motif. `points` : le profil, [(le long
    du mur depuis le bas, écart)] ; `jusqu_ou` : le morceau de mur (sous le plafond) et de plafond (depuis le mur) que l'on prend, moulure
    comprise ; `motifs` : entre quels points du profil un motif se répète (ses creux l'assombrissent, d'autant qu'on ne sait pas)."""
    q = np.array([[a, x] for x, a in points], float)
    q[:, 1] -= q[-1, 1]
    bouts = np.vstack([[0.0, min(-jusqu_ou[0], q[0, 1] - 0.01)], q, [max(jusqu_ou[1], q[-1, 0] + 0.01), 0.0]])
    premier = 1
    if q[0, 0] > 1e-9:  # (un profil qui ne part pas du mur : son dessous y va)
        bouts, premier = np.insert(bouts, 1, [0.0, q[0, 1]], 0), 2
    places, sens, ou, lequel = [], [], [], []
    for i, (a, b) in enumerate(zip(bouts, bouts[1:])):
        d = b - a
        long = float(np.hypot(*d))
        if long < 1e-7:
            continue
        nu = i in (0, len(bouts) - 2)  # (le mur et le plafond nus n'ont pas de détail)
        n = max(1, int(round(long / (4 * pas if nu else pas))))
        places.append(a + d * ((np.arange(n) + 0.5) / n)[:, None])
        sens.append(np.repeat([d / long], n, 0))
        ou.append(np.full(n, -1 if i == 0 else 1 if i == len(bouts) - 2 else 0))
        lequel.append(np.full(n, i - premier))
    p, d, ou, lequel = np.concatenate(places), np.concatenate(sens), np.concatenate(ou), np.concatenate(lequel)
    normale = np.stack([d[:, 1], -d[:, 0]], 1)  # vers la pièce : le profil se parcourt du bas du mur vers le plafond
    loin = np.vstack([[0.0, -2.5], p, [2.5, 0.0]])  # la pièce autour
    angle = np.arctan2(loin[None, :, 0] - p[:, None, 0], -(loin[None, :, 1] - p[:, None, 1]))
    rang, ici = np.arange(len(p) + 2)[None], np.arange(len(p))[:, None] + 1
    face = np.arctan2(normale[:, 0], -normale[:, 1])
    bas = np.maximum(np.where(rang < ici, angle, -np.pi).max(1), face - np.pi / 2)
    haut = np.minimum(np.where(rang > ici, np.where(angle < -np.pi / 2, angle + 2 * np.pi, angle), 9.0).min(1), face + np.pi / 2)
    vu = []
    for a, b in zip(DIRECTIONS, DIRECTIONS[1:]):
        de, jusqu = np.maximum(a, bas), np.minimum(b, haut)
        vu.append(np.where(jusqu > de, normale[:, 0] * (np.cos(de) - np.cos(jusqu)) + normale[:, 1] * (np.sin(de) - np.sin(jusqu)), 0.0) / 2)
    vu = np.stack(vu, 1)
    return p, np.column_stack([vu, np.clip(1 - vu.sum(1), 0, 1), ou == -1, ou == 1, *((lequel >= a) & (lequel < b) for a, b in motifs)])


def expliquer(p: np.ndarray, voit: np.ndarray, c: Courbe, fenetre: tuple[float, float], gros: int = 1, autour: float | None = None,
              toutes: bool = False):
    """(ce qui reste inexpliqué de cette courbe, en logarithme, plus ce que coûte le biais ; la part expliquée, de 0 à 1 ; le biais de l'appareil).

    `fenetre` : ce qu'on regarde du mur et du plafond, en mètres depuis leur angle : toujours les mêmes pixels, quel que soit le profil
    essayé (sinon un profil trop petit n'aurait qu'à regarder ailleurs). C'est le profil calculé qui glisse dessus, d'un biais à l'autre.
    `autour` : ne chercher le biais que tout près de celui-là. Avec `toutes`, en plus : (la clarté relevée, la clarté calculée)."""
    pas = c.pas(gros)
    ga, z, zf = c.prete(gros)
    de, jusqu = np.searchsorted(ga, c.regard([-fenetre[0], fenetre[1]]))
    n = jusqu - de
    if n < 20:
        return (0.0, 0.0, 0.0, None) if toutes else (0.0, 0.0, 0.0)
    z, zf = z[de:jusqu], zf[de:jusqu]
    # ce que l'appareil voit du profil, sans ce qu'une arête cache
    regard = np.arctan2(c.hauteur + p[:, 1], c.distance - p[:, 0])
    vu = np.r_[True, regard[1:] > np.maximum.accumulate(regard)[:-1] + 1e-9]
    milieu, large = (0, int(BIAIS_MAX / pas)) if autour is None else (int(round(autour / pas)), int(np.radians(0.6) / pas))
    g = ga[de] + (np.arange(n + 2 * large) - large - milieu) * pas
    base = _lisser(np.stack([np.interp(g, regard[vu], voit[vu, k]) for k in range(voit.shape[1])], 1), float(np.hypot(NETTETE * gros, 0.6 * c.grain)), gros)
    saut = 2
    b0, bf = (np.lib.stride_tricks.sliding_window_view(q, n, axis=0)[::saut] for q in (base, base - _lisser(base, FIN, gros)))
    biais = (milieu + large - np.arange(0, 2 * large + 1, saut)) * pas
    # le mur s'éclaire ou s'assombrit doucement de lui-même (une lampe, une fenêtre) : ce dégradé-là n'apprend rien sur la moulure
    doux = np.linalg.qr(np.stack([np.ones(n), np.linspace(-1, 1, n)], 1))[0]
    b0, z0 = b0 - (b0 @ doux) @ doux.T, z - doux @ (doux.T @ z)
    autant = float(z0 @ z0) / max(1e-9, float(zf @ zf))  # les lignes comptent autant que les ombres
    tout = np.concatenate([b0, np.sqrt(autant) * bf], 2)
    cible = np.concatenate([z0, np.sqrt(autant) * zf])
    a, b, total = tout @ tout.transpose(0, 2, 1), tout @ cible, float(cible @ cible)
    diag = np.einsum("jkk->jk", a) + 1e-9 * total + 1e-12
    diag[:, VOIT:] *= 1 + PEINTURE
    # moindres carrés aux parts positives (sauf les dernières, la peinture et les motifs) : chacune à son tour, jusqu'à ce que rien ne bouge
    w, manque, plus = np.zeros(b.shape), b.copy(), diag - np.einsum("jkk->jk", a)
    for _ in range(14):
        for k in range(b.shape[1]):
            neuf = w[:, k] + (manque[:, k] - plus[:, k] * w[:, k]) / diag[:, k]
            if k < VOIT:
                np.maximum(neuf, 0, out=neuf)
            manque -= a[:, k] * (neuf - w[:, k])[:, None]
            w[:, k] = neuf
    reste = np.clip(total - (w * (b + manque)).sum(1), 0, None) / max(total, 1e-9)
    cout = np.log(reste + GRAIN) + BIAIS_COUTE * (biais / np.radians(2.0)) ** 2
    m = int(cout.argmin())
    if not toutes:
        return float(cout[m]), float(1 - reste[m]), float(biais[m])
    return float(cout[m]), float(1 - reste[m]), float(biais[m]), (z, doux @ (doux.T @ z) + w[m] @ b0[m])


# ------------------------------------------------------------------------------------------------------------ la recherche


def _es(f, x0: np.ndarray, pas0: np.ndarray, tours: int, graine: int, monde: int = 16) -> tuple[float, np.ndarray]:
    """Une recherche au hasard dirigé (CMA-ES, forme courte) : elle garde la moitié des essais, et apprend dans quel sens chercher."""
    alea, n = np.random.default_rng(graine), len(x0)
    m, c, s = x0.astype(float), np.diag(pas0.astype(float) ** 2), 1.0
    garde = monde // 2
    w = np.log(garde + 0.5) - np.log(np.arange(1, garde + 1))
    w /= w.sum()
    eff = 1 / (w ** 2).sum()
    cs, cc = (eff + 2) / (n + eff + 5), 4 / (n + 4)
    ds = 1 + cs + 2 * max(0.0, np.sqrt((eff - 1) / (n + 1)) - 1)
    c1 = 2 / ((n + 1.3) ** 2 + eff)
    cm = min(1 - c1, 2 * (eff - 2 + 1 / eff) / ((n + 2) ** 2 + eff))
    ps, pc, chi = np.zeros(n), np.zeros(n), np.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n))
    mieux = (f(m), m.copy())
    for tour in range(tours):
        d, e = np.linalg.eigh((c + c.T) / 2)
        d = np.sqrt(np.maximum(d, 1e-18))
        y = (alea.normal(size=(monde, n)) * d) @ e.T
        notes = np.array([f(m + s * q) for q in y])
        o = np.argsort(notes)
        if notes[o[0]] < mieux[0]:
            mieux = (float(notes[o[0]]), m + s * y[o[0]])
        va = w @ y[o[:garde]]
        m = m + s * va
        ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * eff) * (e @ ((e.T @ va) / d))
        h = np.linalg.norm(ps) / np.sqrt(1 - (1 - cs) ** (2 * tour + 2)) < (1.4 + 2 / (n + 1)) * chi
        pc = (1 - cc) * pc + h * np.sqrt(cc * (2 - cc) * eff) * va
        c = (1 - c1 - cm) * c + c1 * np.outer(pc, pc) + cm * (y[o[:garde]].T * w) @ y[o[:garde]]
        s *= float(np.exp(cs / ds * (np.linalg.norm(ps) / chi - 1)))
        if s * float(np.sqrt(np.diag(c).max())) < 0.004:
            break
    return mieux


@dataclass
class Mesure:
    traits: list[tuple[str, float, float]]  # en mètres
    hauteur: float
    avancee: float
    note: float  # la part de clarté expliquée, en moyenne sur les photos gardées
    depart: float  # celle du profil lu à l'œil
    par_courbe: list[tuple[str, float, float]]  # (photo, part expliquée, biais de l'appareil en degrés)


def en_metres(traits: list[tuple[str, float, float]], hauteur: float, avancee: float) -> list[tuple[str, float, float]]:
    """Les mêmes traits, à la taille vraie."""
    kx, ky = moulures.echelles(traits, hauteur, avancee)
    return [(f, long * kx, avance * ky) for f, long, avance in traits]


def fenetre(hauteur: float, avancee: float, au_plus: float = 9.0) -> tuple[float, float]:
    """Ce que l'on regarde du mur et du plafond autour d'une moulure de cette taille ; `au_plus` : la moulure suivante sur le mur (le bas d'un
    cadre, une cimaise), que ce profil n'a pas à expliquer."""
    return min(AUTOUR[0] * hauteur + AUTOUR[1], max(1.05 * hauteur, au_plus)), AUTOUR[0] * avancee + AUTOUR[1]


DEPARTS = ((1.0, 1.0), (1.0, 0.6), (0.8, 0.8), (1.25, 1.2))  # de quelles tailles on part : celle que l'œil a lue, et autour


def _a_part(tache: tuple) -> tuple[float, np.ndarray]:
    """Une recherche, dans un autre processeur."""
    r = _Recherche(*tache[0])
    return r.chercher(*tache[1:])


class _Recherche:
    """Ce que l'œil a lu, et l'essai d'autres tailles."""

    def __init__(self, traits: list[tuple[str, float, float]], hauteur: float, avancee: float, courbes: list[Courbe], motifs: tuple[int, ...] = (),
                 au_plus: float = 9.0):
        self.courbes, self.dit = courbes, (traits, hauteur, avancee, courbes, motifs, au_plus)
        self.lus, self.motifs = en_metres(traits, hauteur, avancee), motifs
        self.redescend = any(long < 0 for _, long, _ in traits)
        self.fenetre = fenetre(hauteur, avancee, au_plus)
        self.cles = [(i, j) for i, t in enumerate(self.lus) for j in (1, 2) if abs(t[j]) > 1e-9]
        self.x0 = np.log(np.array([abs(self.lus[i][j]) for i, j in self.cles]))
        self.couche = np.array([j == 2 for _, j in self.cles])

    def refaire(self, x: np.ndarray) -> list[tuple[str, float, float]]:
        neufs = [list(t) for t in self.lus]
        for (i, j), v in zip(self.cles, np.exp(np.clip(x, np.log(0.001), np.log(0.6)))):
            neufs[i][j] = float(np.copysign(v, self.lus[i][j]))
        return [tuple(t) for t in neufs]

    def notes(self, x: np.ndarray, quelles: list[int], gros: int = 1, biais: list[float] | None = None) -> np.ndarray | None:
        """Pour chaque courbe : (ce qui reste, part expliquée, biais) ; None : ce profil n'en est pas un."""
        traits = self.refaire(x)
        points = moulures.profil_brut(traits)
        if (min(a for _, a in points) < -1e-6 or not 0.01 < points[-1][0] < self.fenetre[0] or max(a for _, a in points) > self.fenetre[1]
                or max(x for x, _ in points) > points[-1][0] + 1e-6 or (self.redescend and moulures.se_croise(points))):
            return None
        bornes = moulures.bornes_brutes(traits) if self.motifs else ()
        p, voit = tranches(points, self.fenetre, PAS * (2 if gros > 1 else 1), [bornes[i] for i in self.motifs])
        return np.array([expliquer(p, voit, self.courbes[i], self.fenetre, gros, None if biais is None else biais[k]) for k, i in enumerate(quelles)])

    def chercher(self, quelles: list[int], depart: np.ndarray, large: float, tours: int, graine: int, gros: int = 1, monde: int = 16) -> tuple[float, np.ndarray]:
        poids = np.array([self.courbes[i].poids for i in quelles])
        poids = poids / poids.sum()
        ici = self.notes(depart, quelles, gros)
        biais = None if gros > 1 or ici is None else [float(b) for b in ici[:, 2]]  # (à la fin, l'appareil ne bouge plus que de quelques dixièmes)

        def f(x: np.ndarray) -> float:
            q = self.notes(x, quelles, gros, biais)
            # ce qui RESTE à expliquer, en proportion : au pied d'un mur, la teinte du sol explique presque tout à elle seule, et la plinthe
            # se lit dans le peu qui reste
            return 9.0 if q is None else float(q[:, 0] @ poids + RETENUE * ((x - self.x0) ** 2).sum())

        return _es(f, depart, np.full(len(depart), large), tours, graine, monde)


def mesurer(traits: list[tuple[str, float, float]], hauteur: float, avancee: float, courbes: list[Courbe], tours: int = 50, processus: int = 1,
            motifs: tuple[int, ...] = (), au_plus: float = 9.0) -> Mesure:
    """Les tailles des traits qui expliquent le mieux toutes ces courbes, en partant de ce que l'œil a lu. Un trait garde sa forme et son
    sens ; un droit couché reste couché, un droit debout reste debout. Une photo que rien n'explique (une tringle, une lampe devant) est
    écartée, et c'est dit (`par_courbe` la garde, avec sa note). `motifs` : les traits qui portent un motif ; `au_plus` : voir `fenetre`."""
    r = _Recherche(traits, hauteur, avancee, courbes, motifs, au_plus)
    toutes = list(range(len(courbes)))
    debut = r.notes(r.x0, toutes)
    taches = [(r.dit, toutes, r.x0 + np.log(np.where(r.couche, ka, kh)), 0.35, tours, i, 3, 22) for i, (kh, ka) in enumerate(DEPARTS)]
    if processus > 1:
        with ProcessPoolExecutor(processus) as equipe:
            essais = sorted(equipe.map(_a_part, taches), key=lambda e: e[0])
            fins = list(equipe.map(_a_part, [(r.dit, toutes, q, 0.10, tours // 2, 7) for _, q in essais[:2]]))
    else:
        essais = sorted((r.chercher(*t[1:]) for t in taches), key=lambda e: e[0])
        fins = [r.chercher(toutes, q, 0.10, tours // 2, 7) for _, q in essais[:2]]
    x = min(fins, key=lambda e: e[0])[1]
    part = r.notes(x, toutes)[:, 1]
    gardees = [i for i in toutes if part[i] > max(0.35, 0.5 * float(np.median(part)))]
    if 2 <= len(gardees) < len(toutes):  # celles que rien n'explique ne doivent pas tirer les autres
        x = r.chercher(gardees, x, 0.20, tours, 8)[1]
    else:
        gardees = toutes
    trouves, notes = r.refaire(x), r.notes(x, toutes)
    points = moulures.profil_brut(trouves)
    return Mesure(trouves, points[-1][0], max(a for _, a in points), float(notes[gardees, 1].mean()), float(debut[:, 1].mean()) if debut is not None else 0.0,
                  [(c.nom, round(float(n), 3), round(float(np.degrees(b)), 2)) for c, (_, n, b) in zip(courbes, notes)])


TAILLES = (0.62, 1.6)  # de la taille lue dans un angle, au moins et au plus


def mesurer_la_taille(traits: list[tuple[str, float, float]], hauteur: float, avancee: float, courbes: list[Courbe], motifs: tuple[int, ...] = (),
                      au_plus: float = 9.0) -> Mesure:
    """La taille d'une moulure dont la FORME est sûre (sa coupe est lue dans un angle) : le même dessin, plus grand ou plus petit d'un bloc, celui
    qui explique le mieux toutes les courbes à la fois."""
    r = _Recherche(traits, hauteur, avancee, courbes, motifs, au_plus)
    r.fenetre = fenetre(TAILLES[1] * hauteur, TAILLES[1] * avancee, au_plus)  # la même pour toutes les tailles, sinon elles ne se compareraient pas
    toutes, poids = list(range(len(courbes))), np.array([c.poids for c in courbes])

    def essayer(ks: np.ndarray, gros: int, quelles: list[int]) -> np.ndarray:
        """Taille × courbe × (reste, part expliquée, biais) ; une taille qui ne tient pas dans ce qu'on regarde n'est pas retenue."""
        rien = np.tile([9.0, 0.0, 0.0], (len(quelles), 1))
        return np.stack([rien if (q := r.notes(r.x0 + np.log(k), quelles, gros)) is None else q for k in ks])

    ks = np.geomspace(*TAILLES, 25)
    q = essayer(ks, 2, toutes)
    part = q[int((q[:, :, 0] @ poids).argmin()), :, 1]
    gardees = [i for i in toutes if part[i] > max(0.35, 0.5 * float(np.median(part)))]
    gardees = gardees if len(gardees) >= 2 else toutes
    k = ks[int((q[:, gardees, 0] @ poids[gardees]).argmin())]
    for large in (0.045, 0.012):
        fins = k * np.exp(np.linspace(-large, large, 7))
        k = fins[int((essayer(fins, 1, gardees)[:, :, 0] @ poids[gardees]).argmin())]
    trouves, notes, debut = r.refaire(r.x0 + np.log(k)), essayer(np.array([k]), 1, toutes)[0], essayer(np.array([1.0]), 1, toutes)[0]
    points = moulures.profil_brut(trouves)
    return Mesure(trouves, points[-1][0], max(a for _, a in points), float(notes[gardees, 1].mean()), float(debut[gardees, 1].mean()),
                  [(c.nom, round(float(n), 3), round(float(np.degrees(b)), 2)) for c, (_, n, b) in zip(courbes, notes)])
