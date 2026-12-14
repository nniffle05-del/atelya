r"""LE CARRELAGE RECOPIÉ DE LA PHOTO : le motif d'un sol carrelé (carreaux de ciment, cubes, damier, tomettes, losanges…)
retrouvé sur les photos du client et posé dans la maquette (semaine en autonomie, 1/12/2026).

Pourquoi : un sol à motif sortait en carrelage beige uni (la cuisine d'app-001 : des cubes jaunes, gris et blancs sur la
photo). Un catalogue ne peut pas avoir tous les motifs ; dessiner chaque motif à la main serait une recette par logement. Le
moyen général : un carrelage, ce sont des JOINTS qui se répètent (le dessin des carreaux), et des carreaux de quelques
couleurs, posés toujours pareil (un carreau de ciment à dessin fixe) ou mélangés (des losanges blancs, gris et jaunes posés
au hasard, comme à app-001). Atelya mesure les deux sur la photo :
1. le sol de la photo est mis à plat, vu de dessus, dans le sens des murs (moteur/parquet_photo.sol_dans_le_sens) ; le bois
   franc d'un parquet voisin est écarté (la zone carrelée du plan déborde souvent) ;
2. la lumière peinte par la photo est retirée (ce qui varie lentement : le jour qui vient de la fenêtre, une ombre large) ;
3. les JOINTS (traits fins plus sombres que leur entourage) sont comparés à eux-mêmes décalés : les décalages qui les font
   retomber sur eux-mêmes forment le RÉSEAU du motif (deux pas, dans n'importe quelle direction : carré, rectangle, losange,
   triangle) ; seule la part du sol qui se répète vraiment est gardée (ni pieds de chaises, ni meuble, ni parquet) ;
4. toutes les répétitions sont superposées : le dessin des joints dans UN motif, puis les FORMES de carreaux qu'il découpe ;
5. chaque carreau vu sur la photo donne sa couleur : pour chaque forme, la PALETTE des couleurs vues et leur fréquence ;
6. le réseau est remis d'équerre avec les murs (à 45° près, au plus 12° d'écart : la place de l'appareil est approchée,
   un carreleur pose droit) ; le dessin est gardé seulement si, répété, il retombe VRAIMENT sur les joints de la photo,
   jugé sur des répétitions qui n'ont pas servi à le fabriquer.
La matière est ensuite DESSINÉE : le réseau, les joints, chaque carreau tiré dans la palette de sa forme (toujours le même
tirage pour la même place : l'image se répète sans couture). Sinon rien ne change (le carrelage du catalogue, comme avant).

La couleur : celle de la photo, ramenée à ce que le sol RENVOIE de la lumière (la part mesurée contre le blanc des murs de la
même photo, `couleur_photo`, moteur/teinte_photo.py) : une vraie image de matière, sans lumière peinte, qui tient sous tous
les angles dans Blender comme dans Unreal.

    motif(images) → la mesure (réseau, carte des formes, palettes, joints, note…) de la vue la plus nette, ou retenu None
    fiche(mesure, couleur_photo) → la fiche du sol (champ `motif` du format) ; nom(fiche) → « cph_<clé> »
    dessiner(fiche) → les images de la matière ; ecrire(fiche, dossier) → couleur.jpg, relief.jpg, brillance.jpg + fiche
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np

VERSION = "0.2.0"  # 14/12/2026 : tirage des carreaux bien mêlé, image plus grande, grain de la base (moteur/grain_des_carreaux.py)
MATIERE = "carrelage_photo"  # le nom de la matière dans le format (Sol.matiere)
PREFIXE = "cph_"
RESOLUTION_M = 0.003  # la mise à plat : 3 mm de sol par pixel (comme moteur/parquet_photo.py)
PERIODE_MIN_M, PERIODE_MAX_M = 0.05, 0.80  # un pas de motif : de la mosaïque (5 cm) au grand carreau de ciment (80 cm)
LUMIERE_M = 0.30  # ce qui varie plus lentement que cela est de la lumière (fenêtre, ombre), pas du dessin du carrelage
JOINT_PX = 7  # un joint est un trait sombre plus fin que 7 pixels de mise à plat (2 cm)
RECOUVREMENT_MIN_M2 = 0.10  # un décalage n'est jugé que si le sol et sa copie décalée se recouvrent sur 0,10 m² au moins
PIC_MIN = 0.12  # un pas du réseau : un sommet de ressemblance d'au moins 0,12
FORT = 0.55  # les deux pas du réseau sont pris parmi les sommets au moins 0,55 fois aussi nets que le plus net
FLOU_REPETITION_PX = 2.5  # tolérance de la comparaison « se répète » (pixels de mise à plat)
REPETE_MAX = 0.75  # un point « se répète » s'il ressemble à ses voisins d'un pas nettement plus qu'à ceux d'un demi-pas
EQUERRE_MAX_DEG = 12.0  # le réseau est remis d'équerre avec les murs (multiple de 45°) s'il s'en écarte de moins que cela
NOTE_MIN = 0.35  # ressemblance minimale des joints répétés aux joints de la photo, sur des répétitions non apprises
REPETITIONS_MIN = 6  # il faut avoir vu le motif au moins 6 fois
SOL_MIN_M2 = 0.20  # et au moins 0,20 m² de sol carrelé bien vu sur une photo
FORME_MIN = 0.004  # une forme de carreau couvre au moins 0,4 % du motif (en dessous : une miette de joint)
CŒUR = 0.45  # la couleur d'un carreau se lit sur ses points à plus de 45 % de la distance du centre au joint
POINTS_CARREAU_MIN = 12  # un carreau vu n'apporte sa couleur que s'il a au moins 25 points bien vus
ECART_COULEURS = 9.0  # deux couleurs d'une même forme plus proches que cela (écart de couleur, Lab) sont une seule couleur
COULEURS_MAX = 5
PX_PAR_M = 600  # finesse de l'image de matière écrite (1,7 mm par pixel)
COTE_MIN_M, COTE_MAX_M = 1.5, 2.4  # l'image de matière est carrée, un nombre entier de motifs dans chaque sens
RUGOSITE = 0.35  # un carreau ciré ou satiné : ni miroir, ni craie
# (12/12/2026) le fini DIT par la lecture : une terre cuite mate ne renvoie pas la fenêtre comme un grès ciré (cuisine
# d'app-006 : à 0,35 le reflet de la fenêtre couvrait la couleur des tomettes, que le réglage à l'image n'atteignait plus)
FINIS = {"brillant": 0.15, "satine": RUGOSITE, "mat": 0.7}
RUGOSITE_JOINT = 0.85


def _lineaire(srgb) -> np.ndarray:
    c = np.asarray(srgb, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(lin) -> np.ndarray:
    c = np.clip(np.asarray(lin, np.float32), 0.0, 1.0)
    return (np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def _lab(lin) -> np.ndarray:
    rgb = _srgb(np.asarray(lin, np.float32).reshape(-1, 1, 3))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3)
    lab[:, 0] *= 100.0 / 255.0
    lab[:, 1:] -= 128.0
    return lab


def _lisser(valeurs: np.ndarray, masque: np.ndarray, sigma_px: float) -> np.ndarray:
    """Moyenne locale des seuls points vus (un flou qui ne mélange pas le sol avec le noir de ce qui n'est pas vu)."""
    m = masque.astype(np.float32)
    k = int(2 * round(3 * sigma_px) + 1)
    haut = cv2.GaussianBlur(valeurs.astype(np.float32) * m, (k, k), sigma_px)
    bas = cv2.GaussianBlur(m, (k, k), sigma_px)
    return haut / np.maximum(bas, 1e-6)


def sans_lumiere(image: np.ndarray, vu: np.ndarray, resolution: float = RESOLUTION_M) -> tuple[np.ndarray, np.ndarray]:
    """Le sol avec la lumière de la photo retirée : (couleurs en lumière linéaire, au niveau moyen du sol ; clarté relative,
    ~1 partout, qui ne garde que le DESSIN). Ce qui varie plus lentement que LUMIERE_M est compté comme de la lumière."""
    lin = _lineaire(image)
    clarte = lin.mean(-1)
    lente = _lisser(clarte, vu, LUMIERE_M / resolution / 2.0)
    niveau = float(np.median(lente[vu])) if vu.any() else 1.0
    relative = np.where(vu, clarte / np.maximum(lente, 1e-4), 1.0).astype(np.float32)
    return (lin * (niveau / np.maximum(lente, 1e-4))[..., None]).astype(np.float32), relative


def carte_des_joints(relative: np.ndarray, vu: np.ndarray) -> np.ndarray:
    """Les joints : de combien chaque point est plus sombre que ce qui l'entoure à moins d'un centimètre (une fermeture
    morphologique). Ne garde que les traits fins : ni les grandes faces sombres, ni la lumière."""
    lg = np.where(vu, np.log(np.maximum(relative, 1e-3)), 0.0).astype(np.float32)
    ferme = cv2.morphologyEx(lg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (JOINT_PX, JOINT_PX)))
    return np.where(vu, np.clip(ferme - lg, 0.0, 0.5), 0.0).astype(np.float32)


def _correlations(f: np.ndarray, m: np.ndarray):
    """Le sol comparé à lui-même décalé, pour tous les décalages à la fois : (ressemblance de -1 à 1, recouvrement en points),
    décalage nul au centre. Seuls les points vus comptent (corrélation masquée, par transformée de Fourier)."""
    h, w = f.shape
    H, W = cv2.getOptimalDFTSize(2 * h), cv2.getOptimalDFTSize(2 * w)
    m = m.astype(np.float64)
    g = np.where(m > 0, f - (f[m > 0].mean() if m.any() else 0.0), 0.0)
    F, M, F2 = (np.fft.rfft2(a, (H, W)) for a in (g, m, g * g))

    def corr(a, b):
        return np.fft.fftshift(np.fft.irfft2(np.conj(a) * b, (H, W)))

    num, n = corr(F, F), corr(M, M)
    den = np.sqrt(np.maximum(corr(F2, M) * corr(M, F2), 1e-12))
    return num / den, n, (H // 2, W // 2)


def _pic(A, cy, cx, dy, dx, rayon=3):
    """Le meilleur point de A près du décalage (dy, dx), affiné entre deux pixels (parabole) : (ressemblance, dy, dx)."""
    y0, x0 = int(round(cy + dy)), int(round(cx + dx))
    if not (rayon + 1 <= y0 < A.shape[0] - rayon - 1 and rayon + 1 <= x0 < A.shape[1] - rayon - 1):
        return -1.0, dy, dx
    zone = A[y0 - rayon:y0 + rayon + 1, x0 - rayon:x0 + rayon + 1]
    iy, ix = np.unravel_index(int(np.argmax(zone)), zone.shape)
    y, x = y0 - rayon + iy, x0 - rayon + ix

    def affiner(a, b, c):
        d = a - 2 * b + c
        return 0.0 if abs(d) < 1e-9 else float(np.clip(0.5 * (a - c) / d, -0.5, 0.5))

    fy = affiner(A[y - 1, x], A[y, x], A[y + 1, x])
    fx = affiner(A[y, x - 1], A[y, x], A[y, x + 1])
    return float(A[y, x]), y + fy - cy, x + fx - cx


def sommets(A, n, centre, resolution: float = RESOLUTION_M) -> list[tuple[float, float, float]]:
    """Les vrais sommets de la carte des ressemblances (plus hauts que tout leur voisinage), une seule moitié (un décalage et
    son opposé sont le même pas) : [(ressemblance, dy, dx), …], du plus net au moins net."""
    cy, cx = centre
    ok = n >= RECOUVREMENT_MIN_M2 / resolution ** 2
    Af = np.where(ok, A, -1.0).astype(np.float32)
    yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
    rayon = np.hypot(yy - cy, xx - cx) * resolution
    garde = ((Af >= cv2.dilate(Af, np.ones((7, 7), np.uint8))) & (Af > PIC_MIN) & (rayon >= PERIODE_MIN_M)
             & (rayon <= PERIODE_MAX_M) & ((xx > cx) | ((xx == cx) & (yy > cy))))
    ys, xs = np.nonzero(garde)
    return sorted(((float(Af[y, x]), float(y - cy), float(x - cx)) for y, x in zip(ys, xs)), reverse=True)


def _reduire(v1, v2):
    """La base la plus courte du même réseau (réduction de Lagrange-Gauss) : deux pas les plus courts possible."""
    v1, v2 = np.array(v1, float), np.array(v2, float)
    for _ in range(20):
        if v2 @ v2 < v1 @ v1:
            v1, v2 = v2, v1
        mu = round(float(v1 @ v2) / float(v1 @ v1))
        if mu == 0:
            break
        v2 = v2 - mu * v1
    return v1, v2


def _affiner(A, n, centre, v, note, resolution: float = RESOLUTION_M):
    """Un pas affiné sur ses multiples : la pente qui passe au mieux par k × pas (k = 1 … 7, tant qu'ils se voient)."""
    cy, cx = centre
    recouvre = RECOUVREMENT_MIN_M2 / resolution ** 2
    somme_kv, somme_kk = np.zeros(2), 0.0
    for k in range(1, 8):
        ty, tx = k * v[0], k * v[1]
        yi, xi = int(round(cy + ty)), int(round(cx + tx))
        if not (0 <= yi < A.shape[0] and 0 <= xi < A.shape[1]) or n[yi, xi] < recouvre:
            break
        val, py, px = _pic(A, cy, cx, ty, tx, 2 if k > 1 else 1)
        if val < 0.5 * note:
            break
        somme_kv += k * np.array([py, px])
        somme_kk += k * k
    return tuple(somme_kv / somme_kk) if somme_kk else tuple(v)


def reseau(f: np.ndarray, vu: np.ndarray, resolution: float = RESOLUTION_M):
    """Le réseau du motif : deux pas (dy, dx) en pixels de mise à plat, les plus courts, non alignés ; None s'il n'y en a pas
    (sol uni, joints dans un seul sens : un parquet, de grandes dalles dont on ne voit qu'un sens de joints)."""
    A, n, centre = _correlations(f, vu)
    liste = sommets(A, n, centre, resolution)
    if len(liste) < 2:
        return None
    plus_net = liste[0][0]
    forts = sorted((s for s in liste if s[0] >= FORT * plus_net), key=lambda s: math.hypot(s[1], s[2]))
    v1 = forts[0]
    v2 = None
    for s in forts[1:]:
        angle = abs(math.degrees(math.atan2(v1[1] * s[2] - v1[2] * s[1], v1[1] * s[1] + v1[2] * s[2])))
        if 30.0 <= angle <= 150.0:
            v2 = s
            break
    if v2 is None:
        return None
    a, b = _reduire((v1[1], v1[2]), (v2[1], v2[2]))
    notes = []
    vecteurs = []
    for v in (a, b):
        val, py, px = _pic(A, *centre, v[0], v[1], 2)
        notes.append(val)
        vecteurs.append(_affiner(A, n, centre, (py, px), val, resolution))
    if min(notes) < PIC_MIN:
        return None
    return {"v1": vecteurs[0], "v2": vecteurs[1], "pics": [round(x, 3) for x in notes]}


def _decale(f: np.ndarray, m: np.ndarray, dy: float, dx: float):
    """f et m décalés de (dy, dx) pixels (entre deux pixels : interpolés) : la valeur en x est celle de x + (dy, dx)."""
    h, w = f.shape
    M = np.float32([[1, 0, -dx], [0, 1, -dy]])
    fd = cv2.warpAffine(f.astype(np.float32), M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
    md = cv2.warpAffine(m.astype(np.float32), M, (w, h), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP, borderValue=0) > 0.5
    return fd, md


def part_qui_se_repete(f: np.ndarray, vu: np.ndarray, v1, v2) -> np.ndarray:
    """Les points du sol où le dessin SE RÉPÈTE : un point ressemble à ses voisins décalés d'un pas (± v1, ± v2) bien plus
    qu'à ses voisins décalés d'un demi-pas. Le parquet voisin, les pieds de chaises, un meuble, un tapis ne se répètent pas
    avec ce pas : ils sortent d'eux-mêmes. Comparaison lissée sur la taille d'un motif ; la plus grande région d'un tenant."""
    ecarts, temoins = [], []
    # les joints un peu élargis : la mise à plat n'est juste qu'à quelques pixels près (place de l'appareil approchée), et deux
    # traits fins décalés de 2 pixels ne se superposeraient plus
    f = cv2.GaussianBlur(np.where(vu, f, 0.0).astype(np.float32), (0, 0), FLOU_REPETITION_PX)
    for facteur, liste in ((1.0, ecarts), (-1.0, ecarts), (0.5, temoins), (-0.5, temoins)):
        for v in (v1, v2):
            fd, md = _decale(f, vu, facteur * v[0], facteur * v[1])
            ok = vu & md
            liste.append((np.where(ok, np.abs(f - fd), 0.0).astype(np.float32), ok))
    taille = max(math.hypot(*v1), math.hypot(*v2))

    def lisse(liste):
        somme = sum(e for e, _ in liste)
        compte = sum(o.astype(np.float32) for _, o in liste)
        return _lisser(somme / np.maximum(compte, 1.0), compte > 0, taille / 2.0)

    e, b = lisse(ecarts), lisse(temoins)
    garde = vu & (e < REPETE_MAX * np.maximum(b, 1e-4))
    nb, etiquettes, stats, _ = cv2.connectedComponentsWithStats(garde.astype(np.uint8), 8)
    if nb <= 1:
        return garde
    return etiquettes == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))


def _coordonnees(forme, v1, v2, points=None):
    """La place de chaque point dans le réseau : (fraction le long de v1, fraction le long de v2, rang le long de v1, rang le
    long de v2). `points` : (lignes, colonnes) ; sinon toute l'image."""
    if points is None:
        yy, xx = np.mgrid[0:forme[0], 0:forme[1]].astype(np.float64)
    else:
        yy, xx = (np.asarray(p, np.float64) for p in points)
    base = np.array([[v1[1], v2[1]], [v1[0], v2[0]]])  # colonnes : v1 et v2 en (x, y)
    inv = np.linalg.inv(base)
    a = inv[0, 0] * xx + inv[0, 1] * yy
    b = inv[1, 0] * xx + inv[1, 1] * yy
    fa, fb = np.floor(a), np.floor(b)
    return a - fa, b - fb, fa.astype(np.int64), fb.astype(np.int64)


def _mediane_par_case(cases: np.ndarray, valeurs: np.ndarray, nombre: int) -> np.ndarray:
    ordre = np.lexsort((valeurs, cases))
    c, v = cases[ordre], valeurs[ordre]
    debuts = np.searchsorted(c, np.arange(nombre), "left")
    fins = np.searchsorted(c, np.arange(nombre), "right")
    milieu = np.clip((debuts + fins - 1) // 2, 0, max(len(v) - 1, 0))
    return np.where(fins > debuts, v[milieu] if len(v) else 0.0, np.nan)


def _grille(v1, v2) -> tuple[int, int]:
    """Taille de la grille d'un motif (le long de v1, le long de v2) : un point de grille par pixel de mise à plat."""
    return max(4, int(round(math.hypot(*v1)))), max(4, int(round(math.hypot(*v2))))


def dessin_du_motif(f: np.ndarray, garde: np.ndarray, v1, v2, rangs=None) -> np.ndarray:
    """Les joints dans UN motif : la médiane de toutes les répétitions vues (grille tb × ta, NaN là où rien n'est vu).
    `rangs` : fonction (rang le long de v1, rang le long de v2) → booléens : ne garder que certaines répétitions."""
    ta, tb = _grille(v1, v2)
    ys, xs = np.nonzero(garde)
    fa, fb, ra, rb = _coordonnees(None, v1, v2, (ys, xs))
    ok = np.ones(len(ys), bool) if rangs is None else rangs(ra, rb)
    case = np.minimum((fb[ok] * tb).astype(np.int64), tb - 1) * ta + np.minimum((fa[ok] * ta).astype(np.int64), ta - 1)
    return _mediane_par_case(case, f[ys[ok], xs[ok]].astype(np.float64), ta * tb).reshape(tb, ta)


def ressemblance(f: np.ndarray, garde: np.ndarray, v1, v2) -> float:
    """Les joints répétés retombent-ils sur ceux de la photo ? La corrélation entre la carte des joints et le dessin du motif
    répété, chaque moitié des répétitions (en damier) étant jugée avec le dessin fabriqué par l'AUTRE moitié (de 0 à 1)."""
    ta, tb = _grille(v1, v2)
    ys, xs = np.nonzero(garde)
    fa, fb, ra, rb = _coordonnees(None, v1, v2, (ys, xs))
    notes = []
    for pair in (0, 1):
        dessin = dessin_du_motif(f, garde, v1, v2, rangs=lambda a, b, p=pair: (a + b) % 2 == p)
        juges = (ra + rb) % 2 != pair
        i = np.minimum((fb[juges] * tb).astype(np.int64), tb - 1)
        j = np.minimum((fa[juges] * ta).astype(np.int64), ta - 1)
        prevu, vrai = dessin[i, j], f[ys[juges], xs[juges]]
        ok = np.isfinite(prevu)
        if ok.sum() < 200 or prevu[ok].std() < 1e-6 or vrai[ok].std() < 1e-6:
            continue
        notes.append(float(np.corrcoef(prevu[ok], vrai[ok])[0, 1]))
    return float(np.mean(notes)) if notes else 0.0


def formes(joints: np.ndarray) -> tuple[np.ndarray, list[dict]]:
    """Les FORMES de carreaux d'un motif : la carte des joints du motif (grille tb × ta) seuillée, puis les régions entre les
    joints, cherchées sur le motif répété 3 × 3 (un carreau peut chevaucher le bord du motif). Rend (étiquettes de la grille
    3 × 3, une entrée par région : {"forme": numéro de forme (≥ 1) ou 0 (joint, miette), "ancre": (da, db) : dans quel motif
    voisin tombe le milieu du carreau}). Deux régions qui sont la même forme à un motif près ont le même numéro."""
    tb, ta = joints.shape
    j = np.nan_to_num(joints, nan=float(np.nanmedian(joints)))
    v = (np.clip(j / max(float(j.max()), 1e-6), 0, 1) * 255).astype(np.uint8)
    seuil, _ = cv2.threshold(v, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    trait = v > seuil
    plein = np.tile(~trait, (3, 3)).astype(np.uint8)
    nb, etiquettes, stats, centres = cv2.connectedComponentsWithStats(plein, 4)
    regions = [{"forme": 0, "ancre": (0, 0)}]
    canons: list[tuple[float, float]] = []
    for k in range(1, nb):
        if stats[k, cv2.CC_STAT_AREA] < FORME_MIN * ta * tb:
            regions.append({"forme": 0, "ancre": (0, 0)})
            continue
        ca, cb = centres[k][0] / ta - 1.0, centres[k][1] / tb - 1.0  # le milieu, en motifs, depuis le motif du centre
        da, db = math.floor(ca), math.floor(cb)
        canon = (ca - da, cb - db)
        numero = next((i + 1 for i, c in enumerate(canons) if math.hypot(c[0] - canon[0], c[1] - canon[1]) < 0.02), None)
        if numero is None:
            canons.append(canon)
            numero = len(canons)
        regions.append({"forme": numero, "ancre": (da, db), "milieu": canon})
    return etiquettes, regions


def _palette(couleurs: np.ndarray, poids: np.ndarray) -> list[list]:
    """Les couleurs d'une forme : regroupées (moins de ECART_COULEURS d'écart = la même), chacune avec sa fréquence."""
    lab = _lab(couleurs)
    groupes: list[list[int]] = []
    centres: list[np.ndarray] = []
    for i in np.argsort(-poids):
        d = [float(np.linalg.norm(lab[i] - c)) for c in centres]
        if d and min(d) < ECART_COULEURS:
            k = int(np.argmin(d))
            groupes[k].append(int(i))
            w = poids[groupes[k]]
            centres[k] = (lab[groupes[k]] * w[:, None]).sum(0) / w.sum()
        else:
            groupes.append([int(i)])
            centres.append(lab[i].copy())
    sortie = []
    for g in groupes:
        w = poids[g]
        sortie.append([[float(x) for x in np.median(couleurs[g], axis=0)], float(w.sum())])
    sortie.sort(key=lambda c: -c[1])
    total = sum(c[1] for c in sortie)
    gardees = [c for c in sortie if c[1] >= 0.04 * total][:COULEURS_MAX] or sortie[:1]
    total = sum(c[1] for c in gardees)
    return [[c[0], round(c[1] / total, 4)] for c in gardees]


def a_l_equerre(v1, v2, pas_deg: float = 45.0) -> float:
    """De combien tourner le réseau (degrés) pour remettre d'équerre avec les murs (multiple de `pas_deg`) la direction du
    motif qui en est la plus proche ; 0 si aucune n'en est à moins de EQUERRE_MAX_DEG (pose en biais voulue). Carrés et
    rectangles : 45° (une pose en diagonale existe) ; réseau en triangles (hexagones, cubes) : 90° (une rangée suit un mur)."""
    meilleur = None
    for v in (v1, v2, (v1[0] + v2[0], v1[1] + v2[1]), (v1[0] - v2[0], v1[1] - v2[1])):
        angle = math.degrees(math.atan2(v[0], v[1]))
        ecart = (angle + pas_deg / 2) % pas_deg - pas_deg / 2
        if meilleur is None or abs(ecart) < abs(meilleur):
            meilleur = ecart
    return -meilleur if meilleur is not None and abs(meilleur) <= EQUERRE_MAX_DEG else 0.0


def motif_d_une_vue(image: np.ndarray, vu: np.ndarray, resolution: float = RESOLUTION_M) -> dict | None:
    """Le motif du carrelage vu sur UNE photo mise à plat (colonnes = le long du sens du sol), ou None."""
    if float(vu.sum()) * resolution ** 2 < SOL_MIN_M2:
        return None
    vu = cv2.erode(vu.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0  # pas le bord d'un meuble ni d'une zone
    # le bois franc (orangé, pas clair) n'est jamais un carreau : un parquet voisin écraserait la répétition du carrelage
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB).astype(np.float32)
    L, a_, b_ = lab[..., 0] * 100 / 255, lab[..., 1] - 128, lab[..., 2] - 128
    bois = cv2.dilate(((a_ > 9) & (b_ > 18) & (L < 68)).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    candidat = vu & ~bois
    if float(candidat.sum()) * resolution ** 2 < SOL_MIN_M2:
        return None
    lin, relative = sans_lumiere(image, candidat, resolution)
    joints = carte_des_joints(relative, candidat)
    r = reseau(joints, candidat, resolution)
    if r is None:
        return None
    garde = part_qui_se_repete(joints, candidat, r["v1"], r["v2"])
    if float(garde.sum()) * resolution ** 2 < SOL_MIN_M2:
        return None
    lin, relative = sans_lumiere(image, garde, resolution)
    joints = carte_des_joints(relative, garde)
    r2 = reseau(joints, garde, resolution)
    if r2 is not None:
        r = r2
    v1, v2 = r["v1"], r["v2"]
    aire = abs(v1[0] * v2[1] - v1[1] * v2[0])
    repetitions = float(garde.sum()) / max(aire, 1.0)
    if repetitions < REPETITIONS_MIN:
        return None
    note = ressemblance(joints, garde, v1, v2)
    forme = forme_du_reseau(v1, v2)
    if forme is None:
        return None
    sorte, v1, v2, rapport = forme
    dessin = dessin_du_motif(joints, garde, v1, v2)
    pas_px = math.hypot(*v1)
    pose = famille_de_pose(dessin, sorte, rapport, pas_px * resolution, resolution)
    if pose is None:
        return None
    # chaque carreau VU : sa forme (d'après la pose ajustée), sa couleur loin de ses joints, puis la palette de chaque forme
    ys, xs = np.nonzero(garde)
    fa, fb, ra, rb = _coordonnees(None, v1, v2, (ys, xs))
    a, b = ra + fa - pose["decalage"][0], rb + fb - pose["decalage"][1]
    classe, ci, cj, distance = poser(pose["famille"], a, b, rapport)
    joint_m = pose["joint_m"]
    # la couleur d'un carreau ne se lit qu'à son CŒUR : la mise à plat n'est juste qu'à un centimètre près, le bord d'un carreau
    # mordrait sur ses voisins (un losange jaune entouré de blancs sortirait beige pâle)
    coeur = CŒUR * float(np.max(poser(pose["famille"], *np.mgrid[0:1:0.01, 0:1:0.01], rapport)[3]))
    pres_du_joint = (distance * pas_px * resolution < 1.5 * joint_m) | (distance < coeur)
    dans_le_joint = distance * pas_px * resolution < 0.5 * joint_m
    coul = lin[ys, xs]
    palettes, parts = {}, {}
    instance = (ci - ci.min()) * 100_003 + (cj - cj.min()) * 7 + classe
    for numero in sorted(set(classe[classe > 0].tolist())):
        dedans = (classe == numero) & ~pres_du_joint
        cles, inverse = np.unique(instance[dedans], return_inverse=True)
        if not len(cles):
            continue
        comptes = np.bincount(inverse)
        medianes = np.stack([_mediane_par_case(inverse, coul[dedans][:, k].astype(np.float64), len(cles)) for k in range(3)], -1)
        bons = comptes >= POINTS_CARREAU_MIN
        if not bons.any():
            continue
        palettes[str(numero)] = _palette(medianes[bons], comptes[bons].astype(float))
        parts[str(numero)] = int(bons.sum())
    if not palettes:
        return None
    joint_couleur = [float(x) for x in np.median(coul[dans_le_joint], axis=0)] if dans_le_joint.sum() > 50 else None
    if joint_couleur is None:  # un joint trop fin pour être lu : un peu plus sombre que le carreau le plus courant
        joint_couleur = [float(x) * 0.6 for x in next(iter(palettes.values()))[0][0]]
    return {"v1": v1, "v2": v2, "sorte_reseau": sorte, "rapport": rapport, "famille": pose["famille"], "ajustement": pose["note"],
            "joint_m": joint_m, "equerre_deg": round(a_l_equerre(v1, v2, 90.0 if sorte == "triangle" else 45.0), 1), "palettes": palettes, "carreaux_vus": parts,
            "joint": joint_couleur, "note": round(note, 3), "repetitions": round(repetitions, 1),
            "sol_m2": round(float(garde.sum()) * resolution ** 2, 2), "pics": r["pics"],
            "pas_m": [round(math.hypot(*v1) * resolution, 4), round(math.hypot(*v2) * resolution, 4)], "resolution": resolution}


# ---------------------------------------------------------------------------------------------------------------------
# LES FAMILLES DE POSE. La mise à plat d'une photo n'est juste qu'à 10-15 % près (l'appareil est placé et zoomé de façon
# approchée) : recopier les joints tels quels recopierait aussi cette déformation. Presque tous les sols carrelés sont d'une
# poignée de poses régulières ; le réseau mesuré dit laquelle est la plus proche, les joints vus la confirment, et la matière
# est dessinée NETTE, régulière, à la taille mesurée.

RESEAU_ANGLE_TOL = 16.0  # écart d'angle toléré entre les deux pas mesurés et ceux d'une pose régulière (degrés)
RESEAU_RAPPORT_TOL = 0.25  # écart de longueur toléré entre deux pas censés être égaux (carrés, hexagones)
JOINT_M = 0.003  # largeur d'un joint de carrelage (3 mm)
FAMILLE_MIN = 0.25  # la pose dessinée doit retomber sur les joints vus (corrélation) au moins à ce point
FAMILLES = {"carre": ("carres",), "rectangle": ("rectangles",), "triangle": ("hexagones", "cubes", "cubes_inverses")}
RACINE3 = math.sqrt(3.0)


def forme_du_reseau(v1, v2):
    """La forme régulière la plus proche du réseau mesuré : ("carre" | "rectangle" | "triangle", v1, v2, rapport) — v1 le
    plus court ; pour « triangle » (hexagones, cubes) les deux pas à 60° ; rapport = |v2| / |v1| (1 sauf rectangles) ;
    None si le réseau n'est proche d'aucune pose régulière (pose en biais savante, motif inconnu : le catalogue, comme avant)."""
    v1, v2 = np.array(v1, float), np.array(v2, float)
    if v2 @ v2 < v1 @ v1:
        v1, v2 = v2, v1

    def angle(a, b):
        return math.degrees(math.acos(float(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1, 1))))

    candidats = [v2, v2 + v1, v2 - v1]
    for w in candidats:  # deux pas à 60° de longueurs voisines : un réseau en triangles
        rapport = np.linalg.norm(w) / np.linalg.norm(v1)
        if abs(angle(v1, w) - 60.0) <= RESEAU_ANGLE_TOL and abs(rapport - 1.0) <= RESEAU_RAPPORT_TOL:
            return "triangle", tuple(v1), tuple(w), 1.0
    if abs(angle(v1, v2) - 90.0) <= RESEAU_ANGLE_TOL:
        rapport = float(np.linalg.norm(v2) / np.linalg.norm(v1))
        if abs(rapport - 1.0) <= RESEAU_RAPPORT_TOL * 0.6:
            return "carre", tuple(v1), tuple(v2), 1.0
        return "rectangle", tuple(v1), tuple(v2), round(rapport, 3)
    return None


def _ideal(sorte_ou_famille: str, a, b, rapport: float = 1.0):
    """La place (x, y) dans le repère idéal de la pose (en pas), d'après les coordonnées (a, b) le long des deux pas."""
    if sorte_ou_famille in ("triangle", "hexagones", "cubes", "cubes_inverses"):
        return a + 0.5 * b, (RACINE3 / 2.0) * b
    return a, rapport * b


def poser(famille: str, a, b, rapport: float = 1.0):
    """La pose en (a, b) (coordonnées le long des deux pas, nombres réels) : (forme du carreau : 1, 2, 3… ; i, j : le carreau
    (deux carreaux différents n'ont jamais les mêmes) ; distance au joint le plus proche, en pas)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if famille in ("carres", "rectangles"):
        ia, ib = np.floor(a), np.floor(b)
        fa, fb = a - ia, b - ib
        d = np.minimum(np.minimum(fa, 1 - fa), rapport * np.minimum(fb, 1 - fb))
        return np.ones(a.shape, np.int64), ia.astype(np.int64), ib.astype(np.int64), d
    # réseau en triangles : chaque point appartient au nœud le plus proche (son hexagone)
    ia, ib = np.floor(a), np.floor(b)
    meilleur, ci, cj = np.full(a.shape, np.inf), np.zeros(a.shape), np.zeros(a.shape)
    qx, qy = np.zeros(a.shape), np.zeros(a.shape)
    for da in (0, 1):
        for db in (0, 1):
            x, y = _ideal(famille, a - (ia + da), b - (ib + db))
            d2 = x * x + y * y
            plus_pres = d2 < meilleur
            meilleur = np.where(plus_pres, d2, meilleur)
            ci, cj = np.where(plus_pres, ia + da, ci), np.where(plus_pres, ib + db, cj)
            qx, qy = np.where(plus_pres, x, qx), np.where(plus_pres, y, qy)
    projections = [qx * math.cos(math.radians(60 * k)) + qy * math.sin(math.radians(60 * k)) for k in range(6)]
    d = 0.5 - np.max(projections, axis=0)  # distance au bord de l'hexagone
    classe = np.ones(a.shape, np.int64)
    if famille in ("cubes", "cubes_inverses"):
        depart = 30.0 if famille == "cubes" else 90.0
        rayon = 1.0 / RACINE3
        for k in range(3):  # les trois arêtes intérieures du cube : du centre vers un sommet sur deux
            t_ = math.radians(depart + 120 * k)
            vx, vy = rayon * math.cos(t_), rayon * math.sin(t_)
            s = np.clip((qx * vx + qy * vy) / (rayon * rayon), 0, 1)
            d = np.minimum(d, np.hypot(qx - s * vx, qy - s * vy))
        theta = (np.degrees(np.arctan2(qy, qx)) - depart) % 360.0
        classe = 1 + np.floor(theta / 120.0).astype(np.int64)
    return classe, ci.astype(np.int64), cj.astype(np.int64), d


def famille_de_pose(dessin: np.ndarray, sorte: str, rapport: float, pas_m: float, resolution: float) -> dict | None:
    """La pose de cette sorte de réseau qui retombe le mieux sur les joints vus (le dessin médian d'un motif, grille tb × ta
    le long des deux pas), et son DÉCALAGE (où commence un carreau). None si aucune n'y retombe assez (FAMILLE_MIN)."""
    tb, ta = dessin.shape
    J = np.nan_to_num(dessin, nan=float(np.nanmedian(dessin))).astype(np.float64)
    J = J - J.mean()
    if J.std() < 1e-9:
        return None
    fb, fa = np.mgrid[0:tb, 0:ta].astype(np.float64)
    fa, fb = (fa + 0.5) / ta, (fb + 0.5) / tb
    largeur = max(JOINT_M, 2.5 * resolution) / pas_m  # un joint vu sur la photo a au moins 2 à 3 pixels de mise à plat
    meilleure = None
    for famille in FAMILLES[sorte]:
        _, _, _, d = poser(famille, fa, fb, rapport)
        K = np.exp(-(d / largeur) ** 2)
        K = K - K.mean()
        if K.std() < 1e-9:
            continue
        # comparaison circulaire de tous les décalages à la fois : corr[s] = Σ K(x) J(x + s)
        corr = np.real(np.fft.ifft2(np.conj(np.fft.fft2(K)) * np.fft.fft2(J))) / (K.size * K.std() * J.std())
        sb, sa = np.unravel_index(int(np.argmax(corr)), corr.shape)
        note = float(corr[sb, sa])
        if meilleure is None or note > meilleure["note"]:
            meilleure = {"famille": famille, "note": round(note, 3), "decalage": (sa / ta, sb / tb)}
    if meilleure is None or meilleure["note"] < FAMILLE_MIN:
        return None
    meilleure["joint_m"] = JOINT_M
    return meilleure


def mur_a_plat(photo_rgb: np.ndarray, cam, de, a, bas: float, haut: float, resolution: float = RESOLUTION_M,
               finesse_min: float = 0.8) -> tuple[np.ndarray, np.ndarray]:
    """Un PAN DE MUR de la photo vu de face : (image RGB, masque des points bien vus). LIGNES = le long du mur (de `de` vers
    `a`), COLONNES = la hauteur, de bas en haut : la même disposition que la mise à plat d'un sol (colonnes = le « sens »),
    pour que la fiche du motif mette les lignes de la matière à la verticale, comme celles d'un carrelage mural sur mesure."""
    from moteur.camera_photo import axes

    A, B = np.asarray(de, float), np.asarray(a, float)
    longueur = float(np.linalg.norm(B - A))
    if longueur < 0.1 or haut - bas < 0.05:
        return np.zeros((1, 1, 3), np.uint8), np.zeros((1, 1), bool)
    t = (B - A) / longueur
    S, Z = np.meshgrid(np.arange(0.0, longueur, resolution), np.arange(bas, haut, resolution), indexing="ij")
    X, Y = A[0] + S * t[0], A[1] + S * t[1]
    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut_ = axes(cap, tangage)
    rx, ry, rz = X - x, Y - y, Z - z
    p = rx * vue[0] + ry * vue[1] + rz * vue[2]
    with np.errstate(invalid="ignore", divide="ignore"):
        sur = np.where(p > 0.3, p, np.nan)
        u = u0 + f * (rx * droite[0] + ry * droite[1] + rz * droite[2]) / sur
        v = v0 - f * (rx * haut_[0] + ry * haut_[1] + rz * haut_[2]) / sur
        n = np.array([-t[1], t[0]])
        cos_vue = np.abs(rx * n[0] + ry * n[1]) / np.sqrt(rx * rx + ry * ry + rz * rz)
        finesse = f * 0.01 / sur * np.minimum(1.0, cos_vue)  # pixels de la photo par centimètre de mur (vu de biais : moins)
    h, w = photo_rgb.shape[:2]
    vu = np.isfinite(u) & (u >= 1) & (u <= w - 2) & (v >= 1) & (v <= h - 2) & (finesse >= finesse_min)
    image = cv2.remap(photo_rgb, np.where(vu, u, -1).astype(np.float32), np.where(vu, v, -1).astype(np.float32), cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    image[~vu] = 0
    # vu depuis la pièce : la première ligne est le bout du pan qui est à GAUCHE sur la photo (sinon le motif serait en miroir)
    milieu = Z.shape[1] // 2
    gauche_droite = u[:, milieu][np.isfinite(u[:, milieu])]
    if len(gauche_droite) >= 2 and gauche_droite[-1] < gauche_droite[0]:
        image, vu = image[::-1].copy(), vu[::-1].copy()
    return image, vu


def motif(images: list[tuple], resolution: float = RESOLUTION_M) -> dict:
    """Le motif d'un sol carrelé d'après ses vues mises à plat [(image RGB, masque vu, nom de la photo), …] : celui de la vue
    qui le montre le plus nettement (note la plus haute, au moins NOTE_MIN). Rend {"retenu": nom de la photo ou None,
    "vues": ce que chaque vue a trouvé (pour le journal), et la mesure retenue}."""
    trouves, vues = [], []
    for image, vu, nom in images:
        m = motif_d_une_vue(image, vu, resolution)
        if m is not None:
            m["photo"] = nom
            trouves.append(m)
        vues.append({"photo": nom, **({k: m[k] for k in ("note", "famille", "ajustement", "pas_m", "repetitions", "sol_m2", "equerre_deg")}
                                       if m else {"note": None})})
    bons = [m for m in trouves if m["note"] >= NOTE_MIN]
    if not bons:
        return {"vues": vues, "retenu": None}
    meilleur = max(bons, key=lambda m: (m["note"], m["sol_m2"]))
    return {**meilleur, "vues": vues, "retenu": meilleur["photo"]}


def image_en_texte(image: np.ndarray) -> str:
    ok, tampon = cv2.imencode(".png", np.ascontiguousarray(image))
    return "data:image/png;base64," + base64.b64encode(tampon.tobytes()).decode("ascii")


def image_depuis_texte(texte: str) -> np.ndarray:
    brut = base64.b64decode(texte.split("base64,", 1)[1])
    return cv2.imdecode(np.frombuffer(brut, np.uint8), cv2.IMREAD_UNCHANGED)


def fiche(mesure: dict, couleur_photo=None) -> dict:
    """La fiche d'un sol à motif recopié (champ `motif` du format), dans le repère de l'IMAGE DE MATIÈRE (lignes = le long du
    SENS du sol, comme les lames d'un parquet sur mesure ; colonnes = en travers) : la pose (famille), ses deux pas réguliers
    en mètres, remis d'équerre ; la palette de chaque forme de carreau et la couleur des joints (sRGB 0-255, ramenées à
    `couleur_photo`, la part de lumière que ce sol renvoie, mesurée contre le blanc des murs)."""
    r = mesure.get("resolution", RESOLUTION_M)
    # (dy, dx) de la mise à plat → (x = colonne, y = ligne) de la matière : les lignes de la matière suivent les colonnes de
    # la mise à plat (le sens du sol), les colonnes de la matière suivent ses lignes
    m1 = np.array([mesure["v1"][0], mesure["v1"][1]], float)
    m2 = np.array([mesure["v2"][0], mesure["v2"][1]], float)
    main = 1.0 if m1[0] * m2[1] - m1[1] * m2[0] >= 0 else -1.0  # sens de rotation de v1 vers v2 (la matière est un miroir)
    triangle = mesure["sorte_reseau"] == "triangle"
    # 1) la pose RÉGULIÈRE la plus proche : les deux pas de part et d'autre de leur bissectrice, à 60° (triangles) ou 90°
    u1, u2 = m1 / np.linalg.norm(m1), m2 / np.linalg.norm(m2)
    bissectrice = math.atan2(u1[1] + u2[1], u1[0] + u2[0])
    demi = math.radians(30.0 if triangle else 45.0) * main
    if mesure["sorte_reseau"] == "rectangle":
        l1, l2 = float(np.linalg.norm(m1)) * r, float(np.linalg.norm(m2)) * r
    else:  # carrés et triangles : les deux pas sont égaux en vrai (leur écart mesuré vient de la mise à plat)
        l1 = l2 = (float(np.linalg.norm(m1)) + float(np.linalg.norm(m2))) / 2.0 * r
    e1 = np.array([math.cos(bissectrice - demi), math.sin(bissectrice - demi)]) * l1
    e2 = np.array([math.cos(bissectrice + demi), math.sin(bissectrice + demi)]) * l2
    # 2) remise d'équerre avec les murs (a_l_equerre lit l'angle comme atan2(premier, second))
    t_ = math.radians(a_l_equerre((e1[1], e1[0]), (e2[1], e2[0]), 90.0 if triangle else 45.0))
    rot = np.array([[math.cos(t_), -math.sin(t_)], [math.sin(t_), math.cos(t_)]])
    e1, e2 = rot @ e1, rot @ e2
    longueur = l1
    palettes = {k: [[list(c_), w] for c_, w in p] for k, p in mesure["palettes"].items()}
    joint = list(mesure["joint"])
    if couleur_photo is not None:
        parts = parts_des_formes(mesure["famille"], float(mesure.get("rapport") or 1.0), mesure["joint_m"] / longueur)
        moyenne = parts.get(0, 0.0) * np.asarray(joint, float)
        for k, p in palettes.items():
            moyenne = moyenne + parts.get(int(k), 0.0) * sum(np.asarray(c_, float) * w for c_, w in p)
        # un seul gain de clarté (pas de couleur) : la couleur de chaque carreau est celle de la photo (lumière retirée) ;
        # `couleur_photo` est une moyenne sur la zone, qui peut mordre sur le sol voisin (un parquet la rendrait orangée)
        clarte = lambda c_: float(np.dot(np.asarray(c_, float), (0.2126, 0.7152, 0.0722)))  # noqa: E731
        gain = clarte(couleur_photo) / max(clarte(moyenne), 1e-4)
        palettes = {k: [[list(np.asarray(c_) * gain), w] for c_, w in p] for k, p in palettes.items()}
        joint = list(np.asarray(joint) * gain)
    srgb = lambda c_: [int(v) for v in _srgb(np.asarray(c_, np.float32))]  # noqa: E731
    return {"famille": mesure["famille"], "rapport": float(mesure.get("rapport") or 1.0),
            "pas": [[round(float(e1[0]), 5), round(float(e1[1]), 5)], [round(float(e2[0]), 5), round(float(e2[1]), 5)]],
            "joint_m": float(mesure["joint_m"]), "palettes": {k: [[srgb(c_), round(w, 4)] for c_, w in p] for k, p in palettes.items()},
            "joint": srgb(joint), "note": float(mesure["note"]), "ajustement": float(mesure.get("ajustement") or 0.0),
            "photo": mesure.get("photo"), "repetitions": float(mesure.get("repetitions") or 0)}


def parts_des_formes(famille: str, rapport: float, joint: float) -> dict:
    """La part de chaque forme de carreau dans la pose (0 : les joints), pour un joint de `joint` pas de large."""
    fb, fa = np.mgrid[0:200, 0:200].astype(np.float64)
    classe, _, _, d = poser(famille, (fa + 0.5) / 200, (fb + 0.5) / 200, rapport)
    classe = np.where(d < joint / 2, 0, classe)
    valeurs, comptes = np.unique(classe, return_counts=True)
    return {int(v): float(c_) / classe.size for v, c_ in zip(valeurs, comptes)}


def cle(fiche_: dict) -> str:
    # « rugosite » et « matiere » n'entrent dans la clé que si la fiche les porte
    texte = json.dumps({k: fiche_[k] for k in ("famille", "rapport", "pas", "joint_m", "palettes", "joint", "rugosite", "matiere") if k in fiche_}
                       | {"v": VERSION}, sort_keys=True)
    return hashlib.sha1(texte.encode("utf-8")).hexdigest()[:10]


def nom(fiche_: dict) -> str:
    return PREFIXE + cle(fiche_)


def est_recopie(matiere: str) -> bool:
    return str(matiere).startswith(PREFIXE)


def cote_de_l_image(p1, p2) -> tuple[np.ndarray, float]:
    """Deux combinaisons entières des pas qui tombent presque sur les deux axes, à la même longueur (le côté de l'image de
    matière, carrée, qui se répète sans couture) ; les pas sont ajustés d'un rien pour y tomber exactement. Rend (les deux
    pas ajustés, en mètres (x, y)), côté) ; côté 0 si rien ne convient."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    axe_x, axe_y = [], []
    for i in range(-60, 61):
        for j in range(-60, 61):
            w = i * p1 + j * p2
            long_ = float(np.hypot(*w))
            if not (0.25 <= long_ <= COTE_MAX_M):
                continue
            if abs(w[1]) <= 0.03 * long_ and w[0] > 0:
                axe_x.append((long_, i, j))
            if abs(w[0]) <= 0.03 * long_ and w[1] > 0:
                axe_y.append((long_, i, j))
    meilleur = None
    for lx, i1, j1 in axe_x:
        for ly, i2, j2 in axe_y:
            if i1 * j2 - j1 * i2 == 0:
                continue
            ecart = abs(lx - ly) / max(lx, ly)
            cote = (lx + ly) / 2
            if ecart > 0.04:
                continue
            score = (cote < COTE_MIN_M, round(ecart / 0.01), cote)
            if meilleur is None or score < meilleur[0]:
                meilleur = (score, (i1, j1, i2, j2), cote)
    if meilleur is None:
        return np.stack([p1, p2]), 0.0
    (i1, j1, i2, j2), cote = meilleur[1], meilleur[2]
    M = np.array([[i1, j1], [i2, j2]], float)
    return np.linalg.solve(M, np.array([[cote, 0.0], [0.0, cote]])), cote


def tirage_des_carreaux(ci, cj, classe, pas, cote: float) -> np.ndarray:
    """Un nombre de 0 à 1 par carreau (son nœud `ci`, `cj` et sa forme `classe`), le MÊME pour le même carreau de l'image
    qui se répète (pas de couture) et sans lien entre deux carreaux voisins. (14/12/2026 : l'ancien tirage donnait presque
    le même ton à tous les carreaux d'une rangée.) Le carreau est ramené dans l'image en nombres ENTIERS de pas : les
    côtés de l'image sont deux combinaisons entières des pas (cote_de_l_image)."""
    P = np.asarray(pas, float)  # lignes : les deux pas (x, y) ; M @ P = côté × identité
    M = np.rint(cote * np.linalg.inv(P)).astype(np.int64)
    ci, cj = np.asarray(ci, np.int64), np.asarray(cj, np.int64)
    s1 = np.floor((ci * P[0, 0] + cj * P[1, 0]) / cote + 1e-6).astype(np.int64)  # combien de fois l'image, en x et en y
    s2 = np.floor((ci * P[0, 1] + cj * P[1, 1]) / cote + 1e-6).astype(np.int64)
    ki, kj = ci - s1 * M[0, 0] - s2 * M[1, 0], cj - s1 * M[0, 1] - s2 * M[1, 1]
    with np.errstate(over="ignore"):
        h = (ki.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) ^ (kj.astype(np.uint64) * np.uint64(0xC2B2AE3D27D4EB4F)) \
            ^ (np.asarray(classe, np.int64).astype(np.uint64) * np.uint64(0x165667B19E3779F9))
        for facteur in (0xFF51AFD7ED558CCD, 0xC4CEB9FE1A85EC53):
            h ^= h >> np.uint64(33)
            h *= np.uint64(facteur)
        h ^= h >> np.uint64(33)
    return (h >> np.uint64(11)).astype(np.float64) / float(2 ** 53)


def dessiner(fiche_: dict, px_par_m: int = PX_PAR_M, grain: dict | None = None) -> dict:
    """Les trois images de la matière : couleur (la pose, chaque carreau tiré dans la palette de sa forme, toujours le même
    tirage pour la même place), relief (joints en creux), brillance (carreau satiné, joint mat) ; et le côté en mètres.
    `grain` (moteur/grain_des_carreaux.py) : la vraie matière de la base dont chaque carreau prend les variations."""
    pas, cote = cote_de_l_image(*fiche_["pas"])
    if cote <= 0:
        return {}
    rapport = float(fiche_.get("rapport") or 1.0)
    longueur = float(np.hypot(*fiche_["pas"][0]))
    surech = 2
    n = int(round(cote * px_par_m))
    yy, xx = (np.mgrid[0:n * surech, 0:n * surech].astype(np.float64) + 0.5) / (px_par_m * surech)
    inv = np.linalg.inv(np.array([[pas[0][0], pas[1][0]], [pas[0][1], pas[1][1]]]))  # colonnes : les deux pas en (x, y)
    a, b = inv[0, 0] * xx + inv[0, 1] * yy, inv[1, 0] * xx + inv[1, 1] * yy
    classe, ci, cj, d = poser(fiche_["famille"], a, b, rapport)
    tirage = tirage_des_carreaux(ci, cj, classe, pas, cote)
    couleur = np.zeros(a.shape + (3,), np.float32)
    for k, p in fiche_["palettes"].items():
        dans = classe == int(k)
        if not dans.any():
            continue
        bornes = np.cumsum([w for _, w in p])
        choix = np.searchsorted(bornes / bornes[-1], tirage[dans], side="right").clip(0, len(p) - 1)
        teintes = np.stack([_lineaire(c_) for c_, _ in p])
        nuance = 1.0 + 0.03 * (np.modf(tirage[dans] * 97.0)[0] - 0.5)  # chaque carreau un rien différent
        couleur[dans] = teintes[choix] * nuance[:, None]
    if grain is not None:  # le grain de la vraie matière, pris à la taille du carreau (la place de chaque point dans le sien)
        from moteur import grain_des_carreaux

        ox, oy = xx - (ci * pas[0][0] + cj * pas[1][0]), yy - (ci * pas[0][1] + cj * pas[1][1])
        ox, oy = ox - ox.min(), oy - oy.min()
        ou = grain_des_carreaux.fenetres(grain, float(ox.max()), float(oy.max()))
        if ou is not None:
            couleur = grain_des_carreaux.habiller(couleur, ox, oy, tirage, grain, ou)
    joint_ = np.clip(0.5 - (d * longueur - fiche_["joint_m"] / 2) / (1.5 / (px_par_m * surech)), 0, 1).astype(np.float32)
    couleur = couleur * (1 - joint_[..., None]) + _lineaire(fiche_["joint"])[None, None, :] * joint_[..., None]
    couleur = cv2.resize(couleur, (n, n), interpolation=cv2.INTER_AREA)
    joint_ = cv2.resize(joint_, (n, n), interpolation=cv2.INTER_AREA)
    hauteur_ = cv2.GaussianBlur(-joint_, (0, 0), 1.0)
    dx = (np.roll(hauteur_, -1, 1) - np.roll(hauteur_, 1, 1)) * 1.5
    dy = (np.roll(hauteur_, -1, 0) - np.roll(hauteur_, 1, 0)) * 1.5
    normales = np.stack([-dx, dy, np.ones_like(hauteur_)], -1)
    normales /= np.linalg.norm(normales, axis=-1, keepdims=True)
    du_carreau = float(fiche_.get("rugosite") or RUGOSITE)
    rugosite = du_carreau + (RUGOSITE_JOINT - du_carreau) * joint_
    return {"couleur": _srgb(couleur), "relief": ((normales * 0.5 + 0.5) * 255).astype(np.uint8),
            "brillance": np.repeat((np.clip(rugosite, 0, 1) * 255 + 0.5).astype(np.uint8)[..., None], 3, -1), "taille_m": cote}


def ecrire(fiche_: dict, dossier: Path, bibliotheque: Path | None = None) -> dict:
    """Écrit la matière dans `dossier`/<nom>/ (sauf si elle y est déjà) ; rend sa fiche de matière, au format de
    matieres.json : {"taille_image_m", "dossier" (chemin absolu), "sorte": "carrelage", …}. `bibliotheque` : le dossier de
    la base de matières, où prendre le grain de la matière dite par la fiche (« matiere » : terre cuite, marbre…) ; sans
    elle (Mac, tests) ou sans matière dite, les carreaux restent d'une couleur plate."""
    from PIL import Image

    n_ = nom(fiche_)
    cible = Path(dossier) / n_
    fiche_matiere = cible / "fiche.json"
    if fiche_matiere.is_file() and all((cible / f).is_file() for f in ("couleur.jpg", "relief.jpg", "brillance.jpg")):
        return {**json.loads(fiche_matiere.read_text(encoding="utf-8")), "dossier": str(cible.resolve())}
    grain = None
    if fiche_.get("matiere") and bibliotheque is not None:
        from moteur import grain_des_carreaux

        grain = grain_des_carreaux.de_la_bibliotheque(bibliotheque, fiche_["matiere"])
    d = dessiner(fiche_, grain=grain)
    if not d:
        return {}
    cible.mkdir(parents=True, exist_ok=True)
    for cle_ in ("couleur", "relief", "brillance"):
        Image.fromarray(d[cle_]).save(cible / f"{cle_}.jpg", quality=92)
    sortie = {"description": f"carrelage recopié de la photo du client ({fiche_.get('photo')}), dessiné par Atelya",
              "source": f"recopié par Atelya d'après les photos du client (moteur/motif_photo.py {VERSION})"
                        + (f", grain de la matière « {grain['nom']} » de la base" if grain else ""), "identifiant": n_,
              "licence": "photos du client", "auteurs": ["Atelya"], "sorte": "carrelage",
              "taille_image_m": [d["taille_m"], d["taille_m"]], "motif": fiche_}
    fiche_matiere.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    return {**sortie, "dossier": str(cible.resolve())}
