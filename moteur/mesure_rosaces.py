"""LES TAILLES D'UNE ROSACE, mesurées sur la photo du plafond (26/12/2026).

Une rosace est une moulure enroulée autour d'un centre. DÉROULÉE (une rangée par rayon, une colonne par angle), ses anneaux sont des lignes
droites et ses feuilles un motif qui se répète un nombre ENTIER de fois : on la lit comme une corniche.

Elle est en relief : vu d'un appareil à deux ou trois mètres de là, un anneau qui descend de 5 cm paraît, à plat sur le plafond, 10 cm plus
loin. Déroulés autour d'un seul centre, ses anneaux se brouillent. Ce décalage est une chance : chaque anneau n'est net qu'autour de SON
centre, et l'écart de ce centre à celui du bord dit de combien l'anneau descend.

    mesurer(plafond, k, coin, lampe, ici, hsp) → Rosace | None : ce que dit une photo
    reunir({photo : Rosace})                   → la rosace que disent toutes les photos ensemble : son centre, son diamètre, ses anneaux du
                                                 bord vers le centre, chacun avec ce dont il descend et combien de motifs il porte
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

from moteur import mesure_motifs

RAYON_MAX = 0.75  # m
PAS_RAYON, ANGLES = 0.0025, 720  # m, colonnes : la rosace déroulée
CHERCHE = 0.12  # m : la place du luminaire est approchée
PLUS_BAS = 0.12  # m : un anneau descend du plafond de cela au plus
BORD = 0.008  # m : l'épaisseur du bord lui-même, que rien ne dit (on ne mesure que ce dont les anneaux descendent sous lui)
VISIBLE = 0.35  # d'un tour : moins, on ne juge pas un anneau
SAUT_MIN = 3.0  # niveaux de gris : la clarté moyenne d'un tour change au moins d'autant, en 5 mm, à l'arête d'un anneau
AUTOUR = 32  # rangées gardées au-delà du bord, pour qu'on voie qu'il n'y a plus rien
SECTEURS = 12  # d'un tour
NOMBRES = (5, 90)  # motifs dans un tour
RETENUE = 0.35  # ce que coûte un centre qui change d'un anneau au suivant, en part de la netteté d'un bon anneau (par centimètre)


@dataclass
class Rosace:
    centre: tuple[float, float]  # dans le plan, celui de son bord
    rayon: float  # m, au nu du plafond
    rayons: np.ndarray = field(repr=False)  # de chaque rangée déroulée, du bord vers le centre
    descend: np.ndarray = field(repr=False)  # de combien chaque rangée est sous le plafond (m)
    deroulee: np.ndarray = field(repr=False)  # clartés ; NaN hors de la photo
    anneaux: list[float] = field(default_factory=list)  # les rayons où la clarté change d'un coup (m)
    propre: np.ndarray = field(default=None, repr=False)  # déroulée, sans la lumière de la pièce : ce qui varie autour du centre (0 hors de la photo)


@dataclass
class Anneau:
    dehors: float  # ses deux rayons (m)
    dedans: float
    descend: float  # au milieu, sous le plafond (m)
    nombre: int = 0  # de motifs dans un tour (0 : rien ne s'y répète)
    part: float = 0.0  # ce qu'ils expliquent de ce qui varie autour du centre
    motif: mesure_motifs.Motif | None = field(default=None, repr=False)


def _derouler(plafond: np.ndarray, k: float, x: float, y: float, rayons: np.ndarray, cs: np.ndarray, sn: np.ndarray) -> np.ndarray:
    r = rayons[:, None] * k
    return cv2.remap(plafond, (x + r * cs).astype(np.float32), (y + r * sn).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=np.nan)


def _anneaux(deroulee: np.ndarray) -> np.ndarray:
    """La netteté des anneaux à chaque rayon : de combien la clarté change en 5 mm. Un anneau vrai change la moyenne du tour ET chaque douzième
    de tour : des feuilles changent les douzièmes sans changer la moyenne ; autour d'un faux centre, deux anneaux se touchent par un bout
    et changent la moyenne sans changer la plupart des douzièmes."""
    vu = np.isfinite(deroulee).reshape(len(deroulee), SECTEURS, -1)
    n = vu.sum(2)
    somme = np.where(vu, np.nan_to_num(deroulee).reshape(vu.shape), 0).sum(2)
    m, bon = somme / np.maximum(1, n), n > vu.shape[2] / 2
    d = np.where(bon[2:] & bon[:-2], m[2:] - m[:-2], np.nan)
    assez = np.isfinite(d).mean(1) >= VISIBLE
    sortie = np.zeros(len(deroulee))
    if assez.any():
        sortie[1:-1][assez] = np.sqrt(np.abs(np.nanmean(d[assez], axis=1)) * np.nanmedian(np.abs(d[assez]), axis=1))
    return sortie


def mesurer(plafond: np.ndarray, k: float, coin: tuple[float, float], lampe: tuple[float, float], ici: tuple[float, float, float], hsp: float) -> Rosace | None:
    """La rosace autour d'un luminaire. `plafond` : la photo redressée sur le plafond (gris ; NaN hors de la photo), k pixels par mètre, `coin` :
    le point du plan de son premier pixel, y vers le haut du plan en montant dans l'image ; `lampe` : la place du luminaire ; `ici` :
    l'appareil ; `hsp` : la hauteur du plafond."""
    plafond = cv2.GaussianBlur(plafond.astype(np.float32), (0, 0), 0.0015 * k + 0.3)
    x0, y0 = (lampe[0] - coin[0]) * k, (coin[1] - lampe[1]) * k
    loin = np.array([lampe[0] - ici[0], -(lampe[1] - ici[1])])  # (dans l'image, y descend)
    distance = float(np.linalg.norm(loin))
    loin = loin / distance if distance > 0.2 else np.array([1.0, 0.0])
    cote = np.array([-loin[1], loin[0]])
    dessous = hsp - ici[2]
    par_metre = distance / dessous  # le décalage, vu à plat, d'un anneau d'un mètre plus bas
    rayons = np.arange(0.02, RAYON_MAX, 2 * PAS_RAYON)
    a = 2 * np.pi * np.arange(0, ANGLES, 3) / ANGLES
    cs, sn = np.cos(a)[None], np.sin(a)[None]
    vers = np.arange(-CHERCHE, CHERCHE + PLUS_BAS * par_metre + 1e-9, 0.01)
    travers = np.arange(-CHERCHE, CHERCHE + 1e-9, 0.01)
    # 1. le centre en travers est le même pour tous les anneaux : celui où, chacun à son meilleur décalage, ils sont le plus nets
    nets = np.array([[_anneaux(_derouler(plafond, k, *(np.array([x0, y0]) + k * (e * loin + c * cote)), rayons, cs, sn)) for e in vers] for c in travers])
    fond = np.median(nets[nets > 0]) if (nets > 0).any() else 0.0
    total = np.maximum(nets - 2 * fond, 0).max(1).sum(1)
    if not total.max() > 0:
        return None
    c = float(travers[int(np.argmax(total))])
    c = max(np.arange(c - 0.009, c + 0.0091, 0.003), key=lambda q: sum(
        np.max([_anneaux(_derouler(plafond, k, *(np.array([x0, y0]) + k * (e * loin + q * cote)), rayons, cs, sn)) for e in vers[::2]], 0)))
    # 2. à chaque rayon, le décalage le plus net, qui change le moins possible d'un anneau au suivant
    fins = np.arange(vers[0], vers[-1], 0.004)
    rayons = np.arange(RAYON_MAX, 0.012, -PAS_RAYON)
    nets = np.array([_anneaux(_derouler(plafond, k, *(np.array([x0, y0]) + k * (e * loin + c * cote)), rayons, cs, sn)) for e in fins])
    chemin = _chemin(nets, fins)
    force = np.array([nets[j, i] for i, j in enumerate(chemin)])
    sommets = _sommets(force, SAUT_MIN)
    if len(sommets) < 2:
        return None
    # d'abord les arêtes franches, qui disent la profondeur ; puis les autres, si elles sont à cette profondeur-là (autour d'un faux centre,
    # deux anneaux se touchent par un bout et des feuilles font des ronds)
    francs = sommets[force[sommets] > 0.5 * np.percentile(force[sommets], 80)]
    dit = np.interp(np.arange(len(rayons)), francs, _croissant(fins[[chemin[i] for i in francs]], force[francs]))
    ecart, juste = fins[:, None] - dit[None, :], max(0.008, 0.004 * par_metre)
    pres = (np.abs(ecart) <= juste) | ((ecart < 0) & (ecart > -0.03 * par_metre) & (np.arange(len(rayons)) < francs[0]))  # (le bord est moins bas)
    force = np.where(pres, nets, 0).max(0)
    chemin = np.where(pres, nets, -1).argmax(0)
    forts = _sommets(force, max(SAUT_MIN, 0.2 * float(np.percentile(force, 97))))
    if len(forts) < 2:
        return None
    bord = int(forts[0])
    decalage = np.interp(np.arange(len(rayons)), forts, _croissant(fins[[chemin[i] for i in forts]], force[forts]))  # d'une arête à la suivante, droit
    e0 = float(decalage[bord]) - BORD * par_metre
    descend = np.clip((decalage - e0) / par_metre, 0.0, PLUS_BAS) if par_metre > 0.15 else np.zeros(len(rayons))
    plein = 2 * np.pi * np.arange(ANGLES) / ANGLES
    garde = slice(max(0, bord - AUTOUR), None)
    lignes = [_derouler(plafond, k, *(np.array([x0, y0]) + k * (e * loin + c * cote)), rayons[i:i + 1], np.cos(plein)[None], np.sin(plein)[None])[0]
              for i, e in enumerate(decalage)]
    vrais = rayons * (dessous - descend) / dessous  # plus bas, donc plus près de l'appareil, un anneau paraît plus grand
    px, py = (np.array([x0, y0]) / k + e0 * loin + c * cote)
    r = Rosace((float(coin[0] + px), float(coin[1] - py)), float(vrais[bord]), vrais[garde], descend[garde], np.array(lignes)[garde])
    r.anneaux = [float(vrais[i]) for i in forts]
    r.propre = _nettoyer(r.deroulee)
    return r


def _chemin(nets: np.ndarray, decalages: np.ndarray) -> list[int]:
    """Le décalage de chaque rangée : le plus net, au prix de ses changements (du bord vers le centre, il ne fait que grandir ou presque)."""
    bon = float(np.percentile(nets, 99.5)) or 1.0
    ecart = (decalages[:, None] - decalages[None, :]) * 100  # cm, de l'un (ligne) à l'autre (colonne)
    cout = RETENUE * bon * np.where(ecart >= 0, ecart, -2 * ecart)
    m = nets[:, 0].copy()
    d_ou = []
    for i in range(1, nets.shape[1]):
        q = m[None, :] - cout
        d_ou.append(np.argmax(q, 1))
        m = q.max(1) + nets[:, i]
    j = int(np.argmax(m))
    chemin = [j]
    for d in reversed(d_ou):
        j = int(d[j])
        chemin.append(j)
    return chemin[::-1]


def _sommets(force: np.ndarray, seuil: float) -> np.ndarray:
    """Les rangées où la netteté est la plus forte à un centimètre à la ronde."""
    return np.array([i for i in range(len(force)) if force[i] > seuil and force[i] == force[max(0, i - 4):i + 5].max()], int)


def _croissant(valeurs: np.ndarray, poids: np.ndarray) -> np.ndarray:
    """Les valeurs croissantes les plus proches de celles-ci : une rosace descend du bord vers le centre."""
    blocs: list[list[float]] = []
    for v, p in zip(valeurs, poids):
        blocs.append([float(v), float(p), 1])
        while len(blocs) > 1 and blocs[-2][0] > blocs[-1][0]:
            v1, p1, n1 = blocs.pop()
            v0, p0, n0 = blocs[-1]
            blocs[-1] = [(v0 * p0 + v1 * p1) / (p0 + p1), p0 + p1, n0 + n1]
    return np.array([v for v, _, n in blocs for _ in range(n)])


def _nettoyer(deroulee: np.ndarray) -> np.ndarray:
    """Ce qui varie autour du centre : sans la clarté de chaque anneau, ni la lumière de la pièce, qui change lentement, ni les éclats."""
    vu = np.isfinite(deroulee)
    x = np.where(vu, deroulee, 0)
    x = np.where(vu, x - x.sum(1, keepdims=True) / np.maximum(1, vu.sum(1, keepdims=True)), 0)
    flou = [cv2.GaussianBlur(np.tile(q.astype(np.float32), (1, 3)), (0, 0), ANGLES / 14, sigmaY=1e-3)[:, ANGLES:2 * ANGLES] for q in (x, vu)]
    x = np.where(vu, x - flou[0] / np.maximum(0.05, flou[1]), 0)
    borne = 2.5 * np.percentile(np.abs(x), 85, axis=1, keepdims=True) + 1
    return np.clip(x, -borne, borne).astype(np.float32)


def reunir(photos: dict[str, Rosace]) -> tuple[tuple[float, float], float, list[Anneau]]:
    """(le centre, le diamètre, les anneaux du bord vers le centre). Le bord d'une rosace coupée par le haut de la photo n'y est pas, un bord
    peu marqué peut manquer sur une autre : le diamètre est le plus grand que l'on a lu. Une arête compte si la moitié des photos l'ont."""
    toutes = list(photos.values())
    rayon = max(r.rayon for r in toutes)
    entieres = [r for r in toutes if r.rayon > 0.97 * rayon]
    rayon = float(np.median([r.rayon for r in entieres]))
    centre = tuple(float(np.median([r.centre[i] for r in entieres])) for i in (0, 1))
    aretes, dites = [rayon], sorted((a for r in toutes for a in r.anneaux if a < rayon - 0.01), reverse=True)
    while dites:
        groupe = [a for a in dites if dites[0] - a < 0.012]
        dites = dites[len(groupe):]
        if len(groupe) >= len(toutes) / 2:
            aretes.append(float(np.median(groupe)))
    sortie = []
    for dehors, dedans in zip(aretes, [*aretes[1:], 0.0]):
        milieu = (dehors + dedans) / 2
        a = Anneau(dehors, dedans, float(np.median([np.interp(milieu, r.rayons[::-1], r.descend[::-1]) for r in entieres])))
        if dehors - dedans >= 0.012 and milieu > 0.03:
            _compter(a, photos)
        sortie.append(a)
    return centre, 2 * rayon, sortie


def _compter(a: Anneau, photos: dict[str, Rosace]) -> None:
    """Ce qui se répète dans cet anneau un nombre entier de fois, d'après toutes les photos ensemble."""
    lus = []
    for nom, r in photos.items():
        rangs = np.nonzero((r.rayons <= a.dehors - 0.003) & (r.rayons >= a.dedans + 0.003))[0]
        if len(rangs) >= 2:
            lus.append((nom, r.propre[rangs], np.isfinite(r.deroulee[rangs]).astype(np.float32)))
    nombres = np.arange(NOMBRES[0], NOMBRES[1] + 1)
    nombres = nombres[math.pi * (a.dehors + a.dedans) / nombres > 0.008]
    energie = sum(float((x * x).sum()) for _, x, _ in lus)
    if not lus or energie <= 0:
        return
    place = np.arange(ANGLES) / ANGLES
    parts = np.array([sum(_replie(x, vu, place, int(n)) for _, x, vu in lus) / energie for n in nombres])
    j = _le_plus_nombreux(parts, nombres)
    if parts[j] < max(0.6 * mesure_motifs.PART_MIN, 3 * float(np.median(parts))):
        return
    a.nombre, a.part = int(nombres[j]), float(parts[j])
    nom, x, vu = max(lus, key=lambda e: _replie(e[1], e[2], place, a.nombre))
    a.motif = mesure_motifs.Motif(a.dehors, a.dedans, math.pi * (a.dehors + a.dedans) / a.nombre, a.part, _moyenne(x, vu, a.nombre, place), float(a.nombre), [nom])


def _replie(x: np.ndarray, vu: np.ndarray, place: np.ndarray, fois: int) -> float:
    un = np.zeros((len(place), mesure_motifs.CASES), np.float32)
    un[np.arange(len(place)), (place * fois % 1.0 * mesure_motifs.CASES).astype(int)] = 1
    return float(((x @ un) ** 2 / np.maximum(1, vu @ un)).sum())


def _le_plus_nombreux(parts: np.ndarray, nombres: np.ndarray) -> int:
    """Un tour de 32 feuilles se superpose aussi à lui-même en 16 ou en 8 : le plus grand des nombres qui l'expliquent aussi bien."""
    j = int(np.argmax(parts))
    for m in (5, 4, 3, 2):
        q = np.nonzero(nombres == nombres[j] * m)[0]
        if len(q) and parts[q[0]] > 0.8 * parts[j]:
            return int(q[0])
    return j


def _moyenne(x: np.ndarray, vu: np.ndarray, fois: int, place: np.ndarray) -> np.ndarray:
    phases = mesure_motifs.PHASES
    un = np.zeros((len(place), phases), np.float32)
    un[np.arange(len(place)), (place * fois % 1.0 * phases).astype(int)] = 1
    somme, combien = x @ un, vu @ un
    flou = [cv2.GaussianBlur(np.tile(q, (1, 3)), (0, 0), 1.2, sigmaY=1e-3)[:, phases:2 * phases] for q in (somme, combien)]
    return flou[0] / np.maximum(1e-3, flou[1])
