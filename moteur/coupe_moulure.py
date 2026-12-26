"""LA COUPE D'UNE MOULURE, PAR LES LIGNES QU'ELLE FAIT SUR LES PHOTOS (26/12/2026).

Pourquoi. Les deux premières corniches d'app-004 étaient fausses, trois fois trop peu avancées. Trois erreurs s'y cachaient l'une l'autre : un appareil
mal tourné (jusqu'à 6°), un coffre de cheminée plus profond que sur le plan (deux fois), et une coupe redressée à la place que dit le plan. Aucune ne
se voit sur une photo seule ; ensemble, les photos les séparent.

Comment. La même suite de lignes revient le long de tous les murs d'une pièce : le bord d'une baguette, une rainure, le bas de la moulure. Le
lecteur leur donne un NOM, et dit où chacune tombe, mur par mur (`Bande`). Là où deux murs se rencontrent, surtout sur un angle saillant, la moulure
se voit par la tranche : le lecteur y relève les mêmes lignes, en pixels (`Coin`). Un seul calcul cherche alors tout ce qui est inconnu, pour toutes
les photos à la fois (`resoudre`) :
  - la place de chaque ligne sur la coupe : son écart au mur, sa distance au plafond (ou au sol, pour une plinthe) ;
  - de combien chaque appareil est à côté de sa fiche ;
  - de combien chaque mur est à côté du plan : presque rien d'habitude, parfois beaucoup (un coffre de cheminée) ; le plan n'est pas corrigé, c'est dit.
Vue de deux distances différentes, une ligne qui avance ne se confond plus avec une ligne qui descend : deux murs suffisent. Une ligne mal nommée ne
va pas avec les autres : elle pèse de moins en moins, et elle est dite (`Coupe.a_relire`).
Les traits lus à l'œil sont enfin allongés pour passer par les points trouvés (`passer_par`).

Repère de la coupe : (écart au mur, distance au plafond ou au sol), en mètres. Des nombres seulement : ni photo ni Blender ici.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

VERSION = "0.1.0"
AU_MUR, AU_BOUT = ("mur",), ("plafond", "sol")  # les noms des deux bouts : là où la moulure quitte le mur, là où elle finit au plafond ou au sol
LIGNE, POINT = 0.8, 1.0  # pixels : la finesse d'une ligne moyennée le long d'un mur, d'un point relevé à l'œil dans un angle
PLACE, HAUTEUR, TOURNE = 0.15, 0.05, 0.25  # m, m, degrés : ce dont un appareil est couramment à côté de sa fiche (son orientation déjà redressée)
GLISSE = 1.0  # pixels : ce dont toutes les lignes d'une bande peuvent être décalées ensemble (l'objectif, un mur pas tout à fait droit)
MUR = 0.015  # m : la finesse du plan ; un mur peut être bien plus loin, mais il faut alors que les photos le disent
RELIRE = 3.0  # écarts : au-delà, une ligne ne va pas avec les autres
DEPLACE = 0.04  # m : un mur plus loin que cela du plan se dit
VERS, LARGE = 0.05, 0.15  # m : où se trouve à peu près une ligne quand un seul regard la voit (il ne dit pas si elle avance ou si elle descend)
FLOU = 0.01  # m : une ligne connue moins bien que cela n'aide pas à dessiner
LISIBLE, FINE = 0.25, 3.2  # niveaux de gris par pixel : une ligne plus pâle se perd dans le grain ; pixels : la largeur d'une ligne fine, au plus
SOUS = 0.25  # m : où se lit le bord vertical d'un angle, sous la corniche (au-dessus de la plinthe)


@dataclass
class Appareil:
    """Une photo : x, y, z, cap, tangage, f, u0, v0 (moteur/camera_photo.py), et son roulis (degrés ; plus : son côté droit monte). `doute` : ce dont elle
    peut être à côté : sa place (m), sa hauteur (m), ses trois angles (degrés)."""

    nom: str
    cam: list[float]
    roulis: float = 0.0
    doute: tuple[float, float, float] = (PLACE, HAUTEUR, TOURNE)


@dataclass
class Mur:
    """Un mur du plan : un de ses points, et vers où est la pièce."""

    nom: str
    a: tuple[float, float]
    g: tuple[float, float]


@dataclass
class Bande:
    """Les lignes relevées le long d'un mur : {nom : où elle tombe sur l'angle déplié de la photo, en mètres depuis l'angle, négatif sur le mur ; ou
    un de ses points sur la photo, (x, y) en pixels ; ou deux}. `ou` : le milieu du morceau de mur regardé, un point du plan. `bouts` : ses deux bouts, si la
    photo a été redressée (moteur/redresser_appareil.py) : chaque ligne y est à la même place d'un bout à l'autre, et cela dit comment l'appareil est tourné."""

    appareil: str
    mur: str
    ou: tuple[float, float]
    lignes: dict[str, float | tuple[float, float] | tuple[tuple[float, float], tuple[float, float]]]
    bouts: tuple[tuple[float, float], tuple[float, float]] | None = None


@dataclass
class Coin:
    """Les points relevés là où deux murs se rencontrent, en pixels de la photo : {nom : (x, y)} ; `bord` : x de l'arête verticale des deux murs."""

    appareil: str
    murs: tuple[str, str]
    points: dict[str, tuple[float, float]]
    bord: float | None = None


@dataclass
class Coupe:
    points: dict[str, tuple[float, float]]  # nom → (écart au mur, distance au plafond ou au sol), en mètres
    doute: dict[str, tuple[float, float]]  # à combien près
    appareils: dict[str, np.ndarray]  # nom → de combien le bouger : x, y, z (m), cap, tangage, roulis (degrés)
    murs: dict[str, tuple[float, float]]  # nom → (de combien il avance vers la pièce de plus que sur le plan, à combien près), en mètres
    ecarts: list[tuple[str, str, float]]  # (photo et mur ou angle, ligne, écart en pixels)
    pixels: float  # l'écart courant (celui que ne dépassent pas les deux tiers)

    def a_relire(self) -> list[tuple[str, str, float]]:
        """Les lignes qui ne vont pas avec les autres : mal nommées, ou lues sur autre chose."""
        return [e for e in self.ecarts if abs(e[2]) > RELIRE * max(LIGNE, self.pixels)]

    def flous(self) -> list[str]:
        """Les lignes dont la place reste incertaine : vues d'un seul endroit. Les relever aussi sur un autre mur, sur une autre photo ou à un angle."""
        return [n for n, d in self.doute.items() if max(d) > FLOU]

    def murs_deplaces(self) -> dict[str, tuple[float, float]]:
        """Les murs que les photos voient ailleurs que sur le plan."""
        return {m: (e, d) for m, (e, d) in self.murs.items() if abs(e) > max(DEPLACE, 3 * d)}


def orientation(cam, roulis=0.0, bouge=None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(où il regarde, sa droite, son haut) d'un appareil ou de plusieurs (n × 8), `bouge` : voir Coupe.appareils."""
    cam = np.asarray(cam, float)
    b = np.zeros(cam.shape[:-1] + (6,)) if bouge is None else np.asarray(bouge, float)
    c, t, r = np.radians(cam[..., 3] + b[..., 3]), np.radians(cam[..., 4] + b[..., 4]), np.radians(np.asarray(roulis, float) + b[..., 5])
    vue = np.stack([np.cos(c) * np.cos(t), np.sin(c) * np.cos(t), np.sin(t)], -1)
    droite = np.stack([np.sin(c), -np.cos(c), np.zeros_like(c)], -1)
    haut = np.cross(droite, vue)
    r = r[..., None]
    return vue, droite * np.cos(r) + haut * np.sin(r), haut * np.cos(r) - droite * np.sin(r)


def _projeter(q: np.ndarray, cam: np.ndarray, roulis, bouge=None) -> np.ndarray:
    vue, droite, haut = orientation(cam, roulis, bouge)
    v = q - cam[..., :3] - (0 if bouge is None else bouge[..., :3])
    loin = np.maximum((v * vue).sum(-1), 0.05)
    return np.stack([cam[..., 6] + cam[..., 5] * (v * droite).sum(-1) / loin, cam[..., 7] - cam[..., 5] * (v * haut).sum(-1) / loin], -1)


def depuis_l_angle(ou, g, t: float, plan: float, en_haut: bool) -> np.ndarray:
    """Le point à t de l'angle déplié (négatif : sur le mur ; positif : sur le plafond ou le sol)."""
    sens = 1.0 if en_haut else -1.0
    return np.array([*(np.asarray(ou, float) + np.asarray(g, float) * max(t, 0.0)), plan + sens * min(t, 0.0)])


class _Calcul:
    """Toutes les lignes relevées, et ce qu'elles deviennent pour une coupe, des appareils et des murs donnés."""

    def __init__(self, appareils: list[Appareil], murs: list[Mur], bandes: list[Bande], coins: list[Coin], plan: float, en_haut: bool):
        self.plan, self.sens = plan, 1.0 if en_haut else -1.0
        vus = {b.appareil for b in bandes} | {c.appareil for c in coins}
        self.appareils = [a for a in appareils if a.nom in vus]
        regardes = {b.mur for b in bandes} | {m for c in coins for m in c.murs}
        self.murs = [m for m in murs if m.nom in regardes]
        self.bandes = bandes
        a_, m_ = {a.nom: i for i, a in enumerate(self.appareils)}, {m.nom: i for i, m in enumerate(self.murs)}
        if manque := sorted((vus - set(a_)) | (regardes - set(m_))):
            raise ValueError(f"photo ou mur inconnu : {', '.join(manque)}")
        self.noms = list(dict.fromkeys(n for q in (*bandes, *coins) for n in (q.lignes if isinstance(q, Bande) else q.points)))
        # les inconnues : (écart, distance) de chaque ligne, sauf ce que son nom dit ; six par appareil ; une par mur ; une par bande
        self.pas, self.rappel, self.vers_ou = [], [], []
        self.ia = [-1 if n in AU_MUR else self._neuve(1e-6, LARGE, VERS) for n in self.noms] + [-1]
        self.iv = [-1 if n in AU_BOUT else self._neuve(1e-6, LARGE, VERS) for n in self.noms] + [-1]
        self.ic = [[self._neuve(1e-6 if i < 3 else 1e-5, a.doute[max(0, i - 1) if i < 4 else 2]) for i in range(6)] for a in self.appareils]
        self.im = [self._neuve(1e-6, MUR) for _ in self.murs]
        self.ib = [self._neuve(1e-4, GLISSE) for _ in bandes]
        self.cam = np.array([a.cam for a in self.appareils], float)
        self.roulis = np.array([a.roulis for a in self.appareils])
        base, m1, m2, w1, w2, ligne, ici, vu, vers, bande, sous, fin, self.qui = ([] for _ in range(13))

        def ajouter(b, ma, mb, wa, wb, nom, photo, uv, sens, laquelle, ou, bas=0.0, finesse=POINT) -> None:
            for liste, valeur in zip((base, m1, m2, w1, w2, ligne, ici, vu, vers, bande, sous, fin), (b, ma, mb, wa, wb, self.noms.index(nom) if nom else len(self.noms),
                                                                                                      a_[photo], uv, sens, laquelle, bas, finesse)):
                liste.append(valeur)
            self.qui.append((ou, nom or "bord"))

        for i, b in enumerate(bandes):
            g, cam, roulis = np.array(self.murs[m_[b.mur]].g, float), self.cam[a_[b.appareil]], self.roulis[a_[b.appareil]]
            le_long = np.array([-g[1], g[0], 0.0]) * 0.05
            for nom, t in b.lignes.items():
                if isinstance(t, (tuple, list)):
                    pixels = np.atleast_2d(np.array(t, float))
                    lieux = [self._au_mur(q, cam, roulis, np.array(b.ou, float), g) for q in pixels]
                else:
                    lieux = [np.array(q, float) for q in (b.bouts or (b.ou,))]
                    pixels = _projeter(np.stack([depuis_l_angle(q, g, t, plan, en_haut) for q in lieux]), cam, roulis)
                for ou, uv in zip(lieux, pixels):
                    p = np.array([*(ou + 0.05 * g), plan - 0.05 * self.sens]) if isinstance(t, (tuple, list)) else depuis_l_angle(ou, g, t, plan, en_haut)
                    d = np.diff(_projeter(np.stack([p, p + le_long]), cam, roulis), axis=0)[0]
                    d /= np.linalg.norm(d)
                    ajouter(ou, g, (0, 0), m_[b.mur], -1, nom, b.appareil, uv, [[-d[1], d[0]], [0, 0]], i, f"{b.appareil}, {b.mur}", finesse=LIGNE * np.sqrt(len(lieux)))
        for c in coins:
            (p1, g1), (p2, g2) = ((np.array(self.murs[m_[m]].a, float), np.array(self.murs[m_[m]].g, float)) for m in c.murs)
            coin = np.linalg.solve(np.array([g1, g2]), [g1 @ p1, g2 @ p2])
            e1, e2 = np.linalg.inv(np.array([g1, g2])).T  # de combien le coin bouge quand le premier mur, le second, avance d'un mètre
            for nom, uv in c.points.items():
                ajouter(coin, e1, e2, m_[c.murs[0]], m_[c.murs[1]], nom, c.appareil, uv, np.eye(2), -1, f"{c.appareil}, angle {' / '.join(c.murs)}")
            if c.bord is not None:
                ajouter(coin, e1, e2, m_[c.murs[0]], m_[c.murs[1]], None, c.appareil, (c.bord, 0), [[1, 0], [0, 0]], -1, f"{c.appareil}, angle {' / '.join(c.murs)}", SOUS)
        self.base, self.m1, self.m2, self.vu, self.vers, self.sous = (np.array(q, float) for q in (base, m1, m2, vu, vers, sous))
        self.ligne, self.ici = np.array(ligne), np.array(ici)
        self.w1, self.w2 = (np.array([self.im[k] if k >= 0 else -1 for k in q]) for q in (w1, w2))
        self.bande = np.array([self.ib[k] if k >= 0 else -1 for k in bande])
        self.fin = np.array(fin, float)
        self.ia, self.iv, self.ic = np.array(self.ia), np.array(self.iv), np.array(self.ic)
        self.pas, self.rappel, self.vers_ou = np.array(self.pas), np.array(self.rappel), np.array(self.vers_ou)

    def _neuve(self, pas: float, rappel: float, vers: float = 0.0) -> int:
        """Une inconnue de plus : le pas dont on la bouge pour voir, ce que l'on en sait d'avance (vers où, à combien près)."""
        for liste, valeur in ((self.pas, pas), (self.rappel, rappel), (self.vers_ou, vers)):
            liste.append(valeur)
        return len(self.pas) - 1

    @staticmethod
    def _au_mur(uv: np.ndarray, cam: np.ndarray, roulis: float, ou: np.ndarray, g: np.ndarray) -> np.ndarray:
        """L'endroit de ce mur, sur le plan, que montre ce pixel."""
        vue, droite, haut = orientation(cam, roulis)
        r = vue + (uv[0] - cam[6]) / cam[5] * droite - (uv[1] - cam[7]) / cam[5] * haut
        vers = float(r[:2] @ g)
        return cam[:2] + r[:2] * float((ou - cam[:2]) @ g) / (vers if vers < -0.05 else -0.05)

    def ecarts(self, x: np.ndarray) -> np.ndarray:
        """Pour chaque relevé, l'écart en pixels entre la photo et ce que l'on calcule, n × 2 (en travers de la ligne pour une ligne)."""
        x0 = np.append(x, 0.0)
        a = x0[self.ia[self.ligne]]
        xy = self.base + self.m1 * (x0[self.w1] + a)[:, None] + self.m2 * (x0[self.w2] + a)[:, None]
        z = self.plan - self.sens * (x0[self.iv[self.ligne]] + self.sous)
        uv = _projeter(np.column_stack([xy, z]), self.cam[self.ici], self.roulis[self.ici], x0[self.ic][self.ici])
        e = np.einsum("nij,nj->ni", self.vers, uv - self.vu)
        e[:, 0] += x0[self.bande]
        return e

    def depart(self) -> np.ndarray:
        """Les places des lignes, les appareils et les murs supposés où on les dit : pour chaque mur, le regard donne une droite de la coupe où la ligne
        se trouve ; leur croisement."""
        x, lignes = np.zeros(len(self.pas)), [[] for _ in self.noms]
        vue, droite, haut = orientation(self.cam, self.roulis)
        for i, (k, c) in enumerate(zip(self.ligne, self.ici)):
            if k == len(self.noms):
                continue
            u, v = (self.vu[i] - self.cam[c, 6:8]) / self.cam[c, 5]
            sens = vue[c] + u * droite[c] - v * haut[c]
            for m in (self.m1[i], self.m2[i]):
                if not m.any():
                    continue
                g = m / np.linalg.norm(m)
                vers, monte = -float(sens[:2] @ g), self.sens * float(sens[2])
                d, h = float((self.cam[c, :2] - self.base[i]) @ g), self.sens * (self.plan - self.cam[c, 2])
                lignes[k].append(np.array([-monte, vers, vers * h - monte * d]) / max(1e-6, np.hypot(vers, monte)))
        for k, q in enumerate(lignes):
            m = np.array([*q, [0.03, 0, 0.03 * VERS], [0, 0.03, 0.03 * VERS]])
            libres = [j for j, i in enumerate((self.ia[k], self.iv[k])) if i >= 0]
            trouve = np.linalg.lstsq(m[:, libres], m[:, 2], rcond=None)[0]
            for j, t in zip(libres, trouve):
                x[(self.ia, self.iv)[j][k]] = float(np.clip(t, 0.0, 0.6))
        return x

    def reste(self, x: np.ndarray, dur: bool) -> np.ndarray:
        """Tout ce que le calcul rend le plus petit possible : les écarts (`dur` : une ligne qui ne va pas avec les autres n'y pèse presque plus), et ce que
        l'on sait d'avance des appareils et des murs."""
        e = self.ecarts(x) / self.fin[:, None]
        rappel = (x - self.vers_ou) / self.rappel
        rappel[self.im] = _souple(rappel[self.im], 1.0)
        a, v = (np.append(x, 0.0)[q[:-1]] for q in (self.ia, self.iv))
        dedans = np.minimum(np.concatenate([a, v]), 0) / 0.002  # rien dans le mur, rien au-dessus du plafond
        return np.concatenate([(_souple(e, 2.0) if dur else e).ravel(), rappel, dedans])

    def descendre(self, x: np.ndarray, dur: bool, tours: int = 60) -> tuple[np.ndarray, np.ndarray]:
        """(le meilleur x, la pente de `reste` en ce point) : moindres carrés, méthode de Levenberg-Marquardt."""
        frein, r = 1e-3, self.reste(x, dur)
        for _ in range(tours):
            pente = np.stack([(self.reste(x + p * q, dur) - r) / p for p, q in zip(self.pas, np.eye(len(x)))], 1)
            a, g, avant = pente.T @ pente, pente.T @ r, float(r @ r)
            while frein < 1e9:
                neuf = x - np.linalg.solve(a + frein * np.diag(np.diag(a) + 1e-12), g)
                rn = self.reste(neuf, dur)
                if float(rn @ rn) < avant:
                    x, r, frein = neuf, rn, frein / 5
                    break
                frein *= 4
            if avant - float(r @ r) < 1e-7 * avant + 1e-10:
                break
        return x, pente


def _souple(e: np.ndarray, coude: float) -> np.ndarray:
    """Le même écart, qui coûte de moins en moins au-delà du coude : un seul gros écart ne tire pas tout le reste."""
    return np.sign(e) * coude * np.sqrt(np.log1p((e / coude) ** 2))


def resoudre(appareils: list[Appareil], murs: list[Mur], bandes: list[Bande], coins: list[Coin], plan: float, en_haut: bool = True) -> Coupe:
    """La coupe qui explique toutes ces lignes à la fois. `plan` : la hauteur du plafond (du sol, si non `en_haut`)."""
    c = _Calcul(appareils, murs, bandes, coins, plan, en_haut)
    x, _ = c.descendre(c.depart(), False)
    x, pente = c.descendre(x, True)
    # à combien près : comme si les écarts étaient ceux qu'on attend, ou ceux qu'on trouve s'ils sont plus grands
    e = c.ecarts(x)
    longs = np.hypot(*(e.T))
    pixels = float(np.sort(longs)[int(0.68 * (len(longs) - 1))])
    pres = np.append(np.sqrt(np.diag(np.linalg.pinv(pente.T @ pente))) * max(1.0, pixels / LIGNE), 0.0)
    x0 = np.append(x, 0.0)
    ecarts: dict[tuple[str, str], float] = {}
    for qui, d, q, v in zip(c.qui, longs, e, c.vers):  # (une ligne tenue par ses deux bouts : le pire des deux)
        ecarts[qui] = max(ecarts.get(qui, 0.0), float(d if v[1].any() else q[0]), key=abs)
    return Coupe({n: (float(x0[c.ia[k]]), float(x0[c.iv[k]])) for k, n in enumerate(c.noms)}, {n: (float(pres[c.ia[k]]), float(pres[c.iv[k]])) for k, n in enumerate(c.noms)},
                 {a.nom: x[i] for a, i in zip(c.appareils, c.ic)}, {m.nom: (float(x[i]), float(pres[i])) for m, i in zip(c.murs, c.im)},
                 [(*qui, d) for qui, d in ecarts.items()], pixels)


def lignes_vues(t: np.ndarray, clarte: np.ndarray, grain: float) -> list[tuple[float, str, float]]:
    """Les lignes d'une moulure sur la clarté relevée en travers d'elle : [(où, « bord », « sombre » ou « claire », de combien la clarté y change)], dans
    l'ordre de t (pas constant). Un bord : une face claire en touche une sombre. Une ligne fine, sombre ou claire : une rainure, un filet, une arête qui
    accroche la lumière. `grain` : un pixel de la photo, dans l'unité de t."""
    pas = float(t[1] - t[0])
    s = max(0.6, 0.6 * grain / pas)
    n = int(4 * s) + 1
    noyau = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    g = np.convolve(np.pad(clarte, n, "edge"), noyau / noyau.sum(), "valid")
    d = np.gradient(g) * grain / pas  # de combien la clarté change en un pixel de la photo
    m = max(3, int(round(12 * grain / pas)))  # (sans la pente douce d'une gorge ou d'un mur éclairé de côté)
    fond = np.array([np.median(d[max(0, i - m):i + m + 1]) for i in range(len(d))])
    d = d - fond
    seuil = max(LISIBLE, 4.0 * float(np.median(np.abs(d))))
    pres = max(1, int(round(0.8 * grain / pas)))
    bords = [i for i in range(1, len(d) - 1) if abs(d[i]) > seuil and abs(d[i]) >= np.abs(d[max(0, i - pres):i + pres + 1]).max()]
    lignes, i = [], 0
    while i < len(bords):
        b = bords[i]
        c = bords[i + 1] if i + 1 < len(bords) else None
        if c is not None and d[b] * d[c] < 0 and (c - b) * pas < FINE * grain:  # descend puis remonte aussitôt : une ligne fine
            sombre = d[b] < 0
            k = b + int((np.argmin if sombre else np.argmax)(g[b:c + 1]))
            lignes.append((float(t[k]), "sombre" if sombre else "claire", float(min(abs(g[k] - g[max(0, b - pres)]), abs(g[k] - g[min(len(g) - 1, c + pres)])))))
            i += 2
        else:
            lignes.append((float(t[b]), "bord", float(abs(g[min(len(g) - 1, b + pres)] - g[max(0, b - pres)]))))
            i += 1
    return lignes


def passer_par(traits: list[tuple[str, float, float]], bouts: list[str | None], points: dict[str, tuple[float, float]]) -> list[tuple[str, float, float]]:
    """Les mêmes traits, en mètres, chacun allongé pour que la fin de ceux qui portent un nom (`bouts`) tombe au point trouvé. Entre deux noms, les traits
    gardent leurs proportions. Le profil part du mur (« mur », s'il a été relevé) et finit au plafond (au sol)."""
    if len(bouts) != len(traits) or (inconnus := [b for b in bouts if b and b not in points]):
        raise ValueError(f"traits : fin(s) de trait inconnue(s) : {', '.join(inconnus)}" if len(bouts) == len(traits) else "traits : une fin par trait")
    depart = next((points[n][1] for n in AU_MUR if n in points), None)
    # où chaque axe est tenu : {rang du trait : (le long du mur depuis le plafond, écart au mur)}
    tenus = [{i: -points[b][1] for i, b in enumerate(bouts) if b}, {i: points[b][0] for i, b in enumerate(bouts) if b}]
    tenus[0].setdefault(len(traits) - 1, 0.0)
    if depart is None and len(tenus[0]) < 2:
        raise ValueError("traits : il faut au moins deux points relevés pour en donner la taille")
    neufs = [[abs(t[j]) and t[j] for t in traits] for j in (1, 2)]
    for j in (0, 1):
        vus, dits = sorted(tenus[j]), neufs[j]
        premier = 0 if j == 1 or depart is not None else vus.pop(0) + 1  # (rien ne dit où le profil commence : ce qui précède garde sa taille, à l'échelle)
        ici = (0.0 if j == 1 else -depart) if premier == 0 else tenus[j][premier - 1]
        debut, echelle = premier, []
        for i in vus:
            quels, somme = range(debut, i + 1), sum(dits[debut:i + 1])
            manque, tout = tenus[j][i] - ici - somme, sum(abs(q) for q in dits[debut:i + 1])
            if tout > 1e-12:
                echelle.append((abs(tenus[j][i] - ici), abs(somme)))
                for k in quels:
                    dits[k] += abs(dits[k]) / tout * manque
            else:  # aucun trait ne va dans ce sens : l'écart, petit, se partage entre eux (un dessous plat penche un peu)
                autre = [abs(traits[k][2 - j]) for k in quels]
                for k, part in zip(quels, autre):
                    dits[k] += manque * part / max(1e-12, sum(autre))
            debut, ici = i + 1, tenus[j][i]
        k = sum(a for a, _ in echelle) / max(1e-12, sum(b for _, b in echelle)) if echelle else 1.0
        for i in [*range(premier), *range(debut, len(traits))]:
            dits[i] *= k
    for (forme, *lus), rang, *trouves in zip(traits, range(1, len(traits) + 1), *neufs):
        if forme != "droit" and any(a * b < 0 for a, b in zip(lus, trouves)):
            raise ValueError(f"trait {rang} ({forme}) : les points relevés le font aller à l'envers de ce qui est lu ; relire ses deux bouts")
    return [(forme, a, b) for (forme, _, _), a, b in zip(traits, *neufs)]
