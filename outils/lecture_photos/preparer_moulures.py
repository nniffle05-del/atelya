r"""LES MOULURES D'APRÈS LES PHOTOS (26/12/2026) : Atelya prépare les images, un œil nomme les lignes, Atelya calcule la forme et la contrôle.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py <logement.json> <cameras-photos.json> <sortie> [sejour_1 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py mesurer <logement.json> <cameras-photos.json> <moulures.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py controle <logement.json> <cameras-photos.json> <moulures-mesurees.json> <sortie>

1. PRÉPARER, pour chaque pièce où une photo a été prise (ou les seules pièces dites). Chaque photo est d'abord redressée sur ses moulures
(moteur/redresser_appareil.py). Puis :
   <pièce>-haut-1.jpg … (corniche), <pièce>-bas-1.jpg … (plinthe) : un mur, l'angle du plafond (du sol) DÉPLIÉ, la clarté en travers de la moulure et ses
   lignes, chacune avec ses centimètres ;
   <pièce>-haut-coin-1.jpg …, <pièce>-bas-coin-1.jpg … : la photo telle quelle, de près, là où deux murs se rencontrent, graduée en pixels. Sur un angle
   saillant (un coffre de cheminée), la moulure se voit par la tranche : c'est sa coupe ;
   <pièce>-haut-motifs.jpg : ce qui se répète le long de la moulure ; <pièce>-murs.jpg : les murs de face ; <pièce>-plafond.jpg ; <pièce>-luminaire.jpg et
   <pièce>-rosace.jpg : le plafond autour de chaque luminaire, de près puis déroulé autour de son centre.
   liste.json dit quoi lire et comment (moteur/moulures_photos.consigne).
2. LIRE : l'œil dit la suite des traits, donne un nom à la fin de ceux qui se voient, et relève chaque nom sur les murs et dans les angles.
3. MESURER : un seul calcul, pour toutes les photos et toutes les pièces qui ont la même moulure, trouve la coupe, la place vraie des appareils et les murs qui
ne sont pas où dit le plan (moteur/coupe_moulure.py). Écrit moulures-mesurees.json, et dit quelles lignes relire.
4. CONTRÔLER, à REGARDER avant de s'en servir : <pièce>-haut-controle.jpg, <pièce>-bas-controle.jpg : la moulure calculée dessinée sur chaque mur et dans chaque
angle ; ses arêtes doivent suivre les lignes de la photo à un ou deux pixels. <pièce>-moulures-controle.jpg : toutes les autres (rosace, cadres, cimaise,
pilastres…), telles qu'elles seront construites, leurs arêtes dessinées sur la photo. Code de sortie 1 s'il y a un défaut.

L'angle DÉPLIÉ. Vue de l'appareil, une arête couchée le long d'un mur tombe toujours à la même hauteur de ce mur, d'un bout à l'autre : redressée sur le plan
du mur, puis sur celui du plafond, une corniche est une suite de lignes droites. La moyenne le long du mur les donne sans le grain de la photo. Une ligne qui
avance et une ligne qui descend s'y ressemblent : c'est le calcul, avec plusieurs murs et un angle, qui les sépare.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import coupe_moulure, fidelite_photos, mesure_motifs, mesure_rosaces, moulures, moulures_photos  # noqa: E402
from moteur.camera_photo import camera_depuis_dict  # noqa: E402
from moteur.coupe_moulure import orientation  # noqa: E402
from moteur.geometrie import calculer_briques, logement_construit  # noqa: E402
from moteur.habillage import _dans, choix_plinthes, plan_habille  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402
from moteur.logement import Logement  # noqa: E402
from moteur.moulures_du_logement import profil_en_metres  # noqa: E402
from moteur.redresser_appareil import Regard, redresser  # noqa: E402

# (ce que l'on voit de part et d'autre de l'angle, en mètres : en haut de l'image, en bas)
HAUT = (0.30, 0.36)  # du plafond, du mur
BAS = (0.32, 0.10)  # du mur, du sol
BANDES = {True: 6, False: 4}  # par pièce, au plus : les murs les mieux vus, pour la corniche, pour la plinthe
LARGEUR = 1150  # pixels : la longueur d'une bande
FINESSE = (240.0, 900.0)  # pixels par mètre d'une bande, au moins et au plus (deux fois ceux de la photo)
DEBOUT = 2.4  # une bande est étirée d'autant dans l'autre sens : ses arêtes sont couchées, c'est leur écart qui se lit
MONTREE, PAR_METRE = 430, 1400.0  # pixels : la largeur d'une bande sur l'image à lire ; ses pixels par mètre, de haut en bas
MEDIANE = 120  # pixels : la largeur de la bande du bout
VISIBLE_MIN = 0.5  # m : un morceau de mur plus court n'apprend rien
SEUIL, CADRE = 0.15, 0.10  # m : une ouverture qui descend plus bas coupe la plinthe ; ce que son encadrement ajoute de chaque côté
ROSACE_MIN = 0.25  # m : plus petit, c'est la coupelle du luminaire
ANGLES = {True: 4, False: 2}  # par pièce, au plus : les angles où la coupe de la corniche (de la plinthe) se voit le mieux
COIN = {True: (0.26, 0.24, 0.10), False: (0.06, 0.22, 0.10)}  # m : ce qu'un coin montre : vers la pièce, le long de l'arête, le long de chaque mur
COIN_GRAND = (1000, 760, 10)  # pixels : ce coin agrandi, au plus ; et de combien de fois, au plus
COUPE_MIN, COTE_MIN = 10.0, 0.10  # pixels de la photo par mètre, dans le sens où elle voit le moins bien ; m : un ressaut plus court n'a pas de coupe à lui
ROUGE, JAUNE, VERT, GRIS = (40, 40, 230), (0, 200, 255), (60, 170, 40), (90, 90, 90)
TEINTES = {"sombre": (190, 80, 0), "bord": (70, 70, 70), "claire": (0, 110, 235)}  # les trois sortes de lignes
DOUTE = (0.15, 0.05, 1.0)  # m, m, degrés : ce dont une photo redressée sur ses moulures peut encore être à côté (sa place, sa hauteur, ses angles)


class Vue:
    """Une photo : son nom, ses pixels, son appareil (x, y, z, cap, tangage, f, u0, v0 ; et son roulis)."""

    def __init__(self, nom: str, image: np.ndarray, cam: list[float], roulis: float = 0.0):
        self.nom, self.image = nom, image
        self.placer(cam, roulis)

    def placer(self, cam: list[float], roulis: float = 0.0) -> None:
        self.cam, self.roulis = [float(c) for c in cam], float(roulis)
        self.ici = np.array(self.cam[:3])
        self.vue, self.droite, self.haut = orientation(self.cam, self.roulis)

    def projeter(self, points: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(les points sur la photo, lesquels y sont)."""
        r = np.asarray(points, float) - self.ici
        prof = r @ self.vue
        f, u0, v0 = self.cam[5:8]
        p = np.where(prof > 0.1, prof, 1.0)
        uv = np.stack([u0 + f * (r @ self.droite) / p, v0 - f * (r @ self.haut) / p], -1)
        h, w = self.image.shape[:2]
        return uv, (prof > 0.1) & (uv[..., 0] >= 0) & (uv[..., 0] < w - 1) & (uv[..., 1] >= 0) & (uv[..., 1] < h - 1)

    def prendre(self, points: np.ndarray) -> np.ndarray:
        """L'image que font ces points du logement (un tableau H × L × 3) ; gris hors de la photo."""
        uv, dedans = self.projeter(points)
        uv = np.where(dedans[..., None], uv, -10.0).astype(np.float32)
        return cv2.remap(self.image, uv[..., 0], uv[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=GRIS)


class Cote:
    """Un côté du sol d'une pièce : a → b, u le long, g vers la pièce ; sol et plafond. `portes` : d'où à où une porte y coupe la plinthe."""

    def __init__(self, piece: str, rang: int, a, b, pied: float, hsp: float, portes: list[tuple[float, float]] | tuple = ()):
        self.piece, self.rang, self.pied, self.hsp, self.portes = piece, rang, pied, hsp, list(portes)
        self.a, self.b = np.array(a, float), np.array(b, float)
        self.longueur = max(1e-6, float(np.linalg.norm(self.b - self.a)))
        self.u = (self.b - self.a) / self.longueur
        self.g = np.array([-self.u[1], self.u[0]])

    def point(self, s, ecart, z) -> np.ndarray:
        s, ecart, z = np.broadcast_arrays(np.asarray(s, float), np.asarray(ecart, float), np.asarray(z, float))
        xy = self.a + self.u * s[..., None] + self.g * ecart[..., None]
        return np.concatenate([xy, z[..., None]], -1)

    def de_l_angle(self, s, t, en_haut: bool) -> np.ndarray:
        """Le point à t de l'angle déplié : au-dessus de lui (t > 0) le plafond (ou le mur, au pied), au-dessous le mur (ou le sol)."""
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        if en_haut:
            return self.point(s, np.maximum(t, 0), self.hsp + np.minimum(t, 0))
        return self.point(s, np.maximum(-t, 0), self.pied + np.maximum(t, 0))


def cotes_des_pieces(logement: dict) -> dict[str, list[Cote]]:
    """Les côtés de chaque pièce, là où la maquette met ses murs, dans l'ordre de son contour (le côté i va du point i au suivant)."""
    log = logement_construit(Logement.model_validate(logement))
    sols = {b.element: b for b in calculer_briques(log) if b.id == f"sol__{b.element}"}
    murs, portes = {m.id: m for m in log.murs}, []
    for o in log.ouvertures:
        if o.mur in murs and o.allege < SEUIL:
            a, b = (np.array(q, float) for q in (murs[o.mur].debut, murs[o.mur].fin))
            u = (b - a) / max(1e-6, float(np.linalg.norm(b - a)))
            portes.append((np.array([a + u * (o.position - CADRE), a + u * (o.position + o.largeur + CADRE)]), 0.5 * murs[o.mur].epaisseur + 0.05))
    sortie = {}
    for p, sol in sols.items():
        sortie[p] = [Cote(p, i, a, b, sol.z_bas, log.hauteur_sous_plafond) for i, (a, b) in enumerate(zip(sol.contour, sol.contour[1:] + sol.contour[:1]))]
        for c in sortie[p]:
            c.portes = [tuple(sorted(float(q) for q in (bouts - c.a) @ c.u)) for bouts, pres in portes if np.abs((bouts - c.a) @ c.g).max() < pres]
    return sortie


def vues(fiche: dict, base: Path) -> dict[str, tuple[Vue, dict]]:
    from preparer_vitrages import photo_de

    sortie = {}
    for nom, d in fiche["cameras"].items():
        chemin = photo_de(fiche, base, nom)
        if chemin is None:
            raise SystemExit(f"PLANTÉ : photo introuvable pour {nom}")
        sortie[nom] = (Vue(nom, lire_image(chemin), camera_depuis_dict(d["camera"])), d)
    return sortie


def pieces_de(d: dict, cam, cotes: dict[str, list[Cote]], contours: dict[str, list]) -> list[str]:
    """Les pièces où se tient l'appareil : celle que dit la fiche, et celle dont il est dans le contour."""
    dite = d.get("piece")
    dites = list(dite) if isinstance(dite, (list, tuple)) else [dite] if dite else []
    return [p for p in cotes if p in dites or _dans(tuple(cam[:2]), contours[p])]


def pieces_photographiees(logement: dict, fiche: dict) -> list[str]:
    """Les pièces où une photo a été prise, dans l'ordre du logement."""
    cotes, contours = cotes_des_pieces(logement), {p["id"]: [tuple(c) for c in p["contour"]] for p in logement["pieces"]}
    prises = {p for d in fiche["cameras"].values() for p in pieces_de(d, camera_depuis_dict(d["camera"]), cotes, contours)}
    return [p for p in contours if p in prises]


def morceaux_vus(v: Vue, cote: Cote, murs: list, en_haut: bool) -> list[tuple[np.ndarray, np.ndarray]]:
    """Les morceaux de ce côté que la photo montre, l'angle entier dans l'image : [(places le long du mur, pixels de la photo par mètre à chacune)]."""
    if float((v.ici[:2] - cote.a) @ cote.g) < 0.15:
        return []
    s = np.arange(0.03, cote.longueur - 0.02, 0.05)
    if len(s) < 5:
        return []
    dessus, dessous = (0.16, 0.20) if en_haut else (0.14, 0.02)
    bords = [v.projeter(cote.de_l_angle(s, t, en_haut)) for t in (dessus, 0.0, -dessous)]
    bon = np.all([dedans for _, dedans in bords], axis=0)
    bon &= np.array([not fidelite_photos.cache_par_un_mur(v.ici[:2], p, murs) for p in cote.point(s, 0.02, cote.hsp)[:, :2]])
    for de, a in () if en_haut else cote.portes:
        bon &= (s < de) | (s > a)
    px = np.linalg.norm(bords[0][0] - bords[2][0], axis=1) / (dessus + dessous)
    coupures = np.nonzero(np.diff(np.concatenate([[False], bon, [False]]).astype(int)))[0]
    return [(s[i:j], px[i:j]) for i, j in zip(coupures[::2], coupures[1::2]) if s[j - 1] - s[i] >= VISIBLE_MIN]


def bandes_vues(v: Vue, cote: Cote, murs: list, en_haut: bool) -> dict | None:
    """Le morceau de ce côté que la photo montre le mieux : {"s0", "s1", "finesse" (pixels de la photo par mètre), "note"} ; None s'il ne s'y voit pas."""
    meilleur = None
    for s, px in morceaux_vus(v, cote, murs, en_haut):
        longueur = min(s[-1] - s[0], LARGEUR / float(np.clip(2 * np.median(px), *FINESSE)))
        # la fenêtre de cette longueur où la photo est la plus fine
        n = max(2, int(longueur / 0.05))
        k = max(range(max(1, len(s) - n + 1)), key=lambda j: px[j:j + n].mean())
        note = float(px[k:k + n].mean()) * min(1.0, longueur / 1.2)
        if meilleur is None or note > meilleur["note"]:
            meilleur = {"s0": float(s[k]), "s1": float(min(s[-1], s[k] + longueur)), "finesse": float(px[k:k + n].mean()), "note": note}
    return meilleur


def redresser_la_vue(v: Vue, cotes: list[Cote], murs: list) -> float:
    """Tourne l'appareil de cette photo pour que ce qui est droit le long de ses murs (corniche, plinthe, angle du plafond) y soit droit ; rend le gain."""
    regards = []
    for c in cotes:
        d = float((v.ici[:2] - c.a) @ c.g)
        for en_haut in (True, False):
            morceaux = morceaux_vus(v, c, murs, en_haut)
            if morceaux:
                s, _ = max(morceaux, key=lambda m: m[0][-1] - m[0][0])
                pied, z = float((v.ici[:2] - c.a) @ c.u), (c.hsp if en_haut else c.pied) - v.ici[2]
                pres = max(0.4 * d, d - (HAUT if en_haut else BAS)[0 if en_haut else 1])
                pentes = ((z - HAUT[1]) / d, z / pres) if en_haut else (z / pres, (z + BAS[0]) / d)
                regards.append(Regard((-float(c.g[0]), -float(c.g[1])), ((s[0] - pied) / d, (s[-1] - pied) / d), pentes))
    r = redresser(cv2.cvtColor(v.image, cv2.COLOR_BGR2GRAY), v.cam, regards, v.roulis)
    if r.utile:
        v.placer([*v.cam[:3], v.cam[3] + r.cap, v.cam[4] + r.tangage, *v.cam[5:]], v.roulis + r.roulis)
        print(f"{v.nom} : redressée de {r.cap:+.1f} (cap), {r.tangage:+.1f} (tangage), {r.roulis:+.1f} degré (roulis) sur les lignes de ses moulures, "
              f"{r.gain:.1f} fois plus nettes", flush=True)
    return r.gain if r.utile else 1.0


def _rang(vue: np.ndarray) -> np.ndarray:
    """La clarté de chaque rangée d'une bande : la moyenne de sa longueur, sans le cinquième le plus sombre ni le plus clair (un meuble, un
    reflet), ni ce qui est hors de la photo."""
    hors = (vue == np.array(GRIS)).all(-1)
    clair = np.where(hors, np.nan, vue.astype(np.float32).mean(-1))
    q = np.sort(clair, axis=1)  # (les places hors de la photo vont au bout)
    n = (~hors).sum(1)
    cumul = np.concatenate([np.zeros((len(q), 1)), np.nancumsum(q, axis=1)], 1)
    de, jusqu = n // 5, n - n // 5
    r = np.arange(len(q))
    return np.where(n > 0.4 * vue.shape[1], (cumul[r, jusqu] - cumul[r, de]) / np.maximum(1, jusqu - de), np.nan)


def deplier(v: Vue, cote: Cote, b: dict, en_haut: bool) -> tuple[np.ndarray, float]:
    """(l'angle déplié le long de ce morceau de mur, ses pixels par mètre de haut en bas)."""
    large = float(np.clip(2 * b["finesse"], *FINESSE))
    k = large * DEBOUT
    dessus, dessous = HAUT if en_haut else BAS
    s = np.arange(int((b["s1"] - b["s0"]) * large)) / large + b["s0"]
    t = dessus - (np.arange(int((dessus + dessous) * k)) + 0.5) / k
    if (v.cam[3] - np.degrees(np.arctan2(*cote.u[::-1])) + 360) % 360 > 180:  # (dans le sens où l'appareil le voit)
        s = s[::-1]
    return v.prendre(cote.de_l_angle(s[None, :], t[:, None], en_haut)), k


def relever(v: Vue, cote: Cote, b: dict, en_haut: bool) -> tuple[np.ndarray, np.ndarray]:
    """(les places en travers de la moulure, en mètres depuis l'angle : négatives sur le mur ; la clarté moyenne à chacune, le long de ce morceau de mur)."""
    signe, (dessus, dessous) = (1.0, HAUT) if en_haut else (-1.0, BAS)
    t = np.arange(-dessous, dessus, 0.0005) if en_haut else np.arange(-dessus, dessous, 0.0005)
    clair = _rang(v.prendre(cote.de_l_angle(np.linspace(b["s0"], b["s1"], 400)[None, :], signe * t[:, None], en_haut)))
    bon = np.isfinite(clair)
    # le morceau d'un seul tenant autour de l'angle
    i = int(np.argmin(np.abs(t)))
    de, jusqu = i, i
    while de > 0 and bon[de - 1]:
        de -= 1
    while jusqu < len(t) and bon[jusqu]:
        jusqu += 1
    return t[de:jusqu], clair[de:jusqu]


def mediane(bande: np.ndarray) -> np.ndarray:
    """La bande, sans ce qui n'est pas d'un bout à l'autre du mur : chaque rangée prend sa médiane."""
    hors = (bande == np.array(GRIS)).all(-1)
    rang = np.median(np.where(hors[..., None], np.nan, bande.astype(np.float32)), axis=1) if not hors.any() else np.nanmedian(
        np.where(hors[..., None], np.nan, bande.astype(np.float32)), axis=1)
    return np.repeat(np.nan_to_num(rang, nan=90.0)[:, None], MEDIANE, axis=1).astype(np.uint8)


def renforcer(rangs: np.ndarray, k: float) -> np.ndarray:
    """La médiane au contraste renforcé : la clarté moins sa moyenne sur 12 cm, étalée."""
    clair = cv2.cvtColor(rangs, cv2.COLOR_BGR2GRAY).astype(np.float32)[:, :1]
    fond = cv2.blur(clair, (1, max(3, int(0.12 * k))), borderType=cv2.BORDER_REFLECT)
    d = clair - fond
    d = np.clip(128 + 110 * d / max(3.0, float(np.percentile(np.abs(d), 97))), 0, 255).astype(np.uint8)
    return cv2.cvtColor(np.repeat(d, MEDIANE, axis=1), cv2.COLOR_GRAY2BGR)


def regle(vue: np.ndarray, k: float, dessus: float, en_haut: bool) -> np.ndarray:
    """La bande et sa règle, des deux côtés : les centimètres depuis l'angle, comme la lecture les écrit (négatifs sur le mur)."""
    h, w = vue.shape[:2]
    marge = 74
    toile = np.full((h, w + 2 * marge, 3), 255, np.uint8)
    toile[:, marge:marge + w] = vue
    noms = ("plafond", "mur") if en_haut else ("mur", "sol")
    for cm in range(-60, 61):
        y = int(round((dessus - cm / 100) * k))
        if not 0 <= y < h:
            continue
        long = 14 if cm % 5 == 0 else 6
        cv2.line(toile, (marge - long, y), (marge - 1, y), (0, 0, 0), 1)
        cv2.line(toile, (marge + w, y), (marge + w + long, y), (0, 0, 0), 1)
        if cm % 5 == 0:
            texte = "ANGLE" if cm == 0 else f"{noms[0] if cm > 0 else noms[1]} {cm if en_haut else -cm:+d}"
            for x in (2, marge + w + 16):
                cv2.putText(toile, texte, (x, min(h - 3, max(9, y + 4))), cv2.FONT_HERSHEY_SIMPLEX, 0.34, ROUGE if cm == 0 else (0, 0, 0), 1, cv2.LINE_AA)
    y = int(round(dessus * k))
    cv2.line(toile, (marge, y), (marge + 24, y), ROUGE, 1)
    cv2.line(toile, (marge + w - 24, y), (marge + w, y), ROUGE, 1)
    return toile


def ecarter(places: list[float], pas: float, fin: float) -> list[float]:
    """Les mêmes places, dans l'ordre, écartées d'un pas au moins : de quoi écrire un nombre en face de chacune."""
    p = list(places)
    for i in range(1, len(p)):
        p[i] = max(p[i], p[i - 1] + pas)
    for i in range(len(p) - 1, -1, -1):
        p[i] = min(p[i], fin if i == len(p) - 1 else p[i + 1] - pas)
    return p


def panneau(t: np.ndarray, clair: np.ndarray, lignes: list[tuple[float, str, float]], k: float, dessus: float, en_haut: bool, h: int) -> np.ndarray:
    """La clarté en travers de la moulure (à droite : clair), à la même hauteur que la bande, et en face de chaque ligne ses centimètres : les lignes
    sombres, les bords, les lignes claires, chacun dans sa colonne ; plus le trait est épais, plus la ligne est franche."""
    page = np.full((h, 620, 3), 255, np.uint8)
    y = (dessus - (t if en_haut else -t)) * k
    bas, haut = np.percentile(clair, [1, 99])
    x = 10 + np.clip((clair - bas) / max(1.0, haut - bas), -0.03, 1.03) * 280
    for col, sorte in enumerate(TEINTES):
        siennes = sorted((float(np.interp(q, t, y)), q, force) for q, s, force in lignes if s == sorte)
        for (yy, q, force), place in zip(siennes, ecarter([e[0] for e in siennes], 14, h - 6)):
            pale = coupe_moulure.BORD_PALE if sorte == "bord" else coupe_moulure.LIGNE_PALE
            bout, large = 330 + 98 * col, 1 + (force > 6 * pale) + (force > 20 * pale)
            cv2.line(page, (int(np.interp(q, t, x)), int(yy)), (bout - 14, int(place)), TEINTES[sorte], large, cv2.LINE_AA)
            cv2.putText(page, f"{100 * q:+.1f}", (bout - 10, int(place) + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.44, TEINTES[sorte], 1, cv2.LINE_AA)
    cv2.polylines(page, [np.stack([x, y], 1).astype(np.int32)], False, (0, 0, 0), 2, cv2.LINE_AA)
    return page


def titre(texte: str, largeur: int) -> np.ndarray:
    bandeau = np.full((24, largeur, 3), 225, np.uint8)
    cv2.putText(bandeau, texte.encode("ascii", "ignore").decode(), (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 1, cv2.LINE_AA)
    return bandeau


def empiler(images: list[np.ndarray]) -> np.ndarray:
    large = max(i.shape[1] for i in images)
    return np.vstack([cv2.copyMakeBorder(i, 0, 6, 0, large - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in images])


def meilleures(cotes: list[Cote], photos: list[Vue], murs: list, en_haut: bool) -> list[tuple[Vue, Cote, dict]]:
    """Les (photo, côté, morceau) les mieux vus d'une pièce : deux photos au plus d'un même côté."""
    toutes = sorted(((v, c, b) for v in photos for c in cotes for b in [bandes_vues(v, c, murs, en_haut)] if b), key=lambda q: -q[2]["note"])
    choisies, par_cote = [], {}
    for v, c, b in toutes:
        if par_cote.get(c.rang, 0) < 2 and len(choisies) < BANDES[en_haut]:
            choisies.append((v, c, b))
            par_cote[c.rang] = par_cote.get(c.rang, 0) + 1
    return choisies


def murs_de_face(cotes: list[Cote], photos: list[Vue], murs: list, k: float = 130.0) -> list[np.ndarray]:
    """Chaque mur vu de face, depuis la photo qui en montre le plus, gradué en mètres."""
    sortie = []
    for c in cotes:
        if c.longueur < 0.8:
            continue
        s, z = np.arange(int(c.longueur * k)) / k, np.arange(int((c.hsp - c.pied) * k)) / k + c.pied
        grille = c.point(s[None, :], 0.0, z[::-1, None])
        essais = []
        for v in photos:
            if (v.ici[:2] - c.a) @ c.g < 0.15:
                continue
            _, dedans = v.projeter(grille[::12, ::12])
            vus = np.array([not fidelite_photos.cache_par_un_mur(v.ici[:2], p, murs) for p in c.point(s[::12], 0.02, 0.0)[:, :2]])
            essais.append((float((dedans & vus[None, :]).mean()), v))
        if not essais or max(e[0] for e in essais) < 0.25:
            continue
        part, v = max(essais, key=lambda e: e[0])
        vue = v.prendre(grille)
        for d in range(0, int(max(c.longueur, c.hsp) * 10) + 1, 5):
            x, y = int(d / 10 * k), int((c.hsp - c.pied - d / 10) * k)
            for p, q, lisible in (((x, 0), (x, vue.shape[0]), x < vue.shape[1]), ((0, y), (vue.shape[1], y), 0 <= y < vue.shape[0])):
                if lisible:
                    cv2.line(vue, p, q, JAUNE, 1)
                    cv2.putText(vue, f"{d / 10:.1f}", (p[0] + 2, min(vue.shape[0] - 3, max(10, q[1] - 2))), cv2.FONT_HERSHEY_SIMPLEX, 0.35, ROUGE, 1, cv2.LINE_AA)
        a, b = (tuple(round(float(q), 2) for q in p) for p in (c.a, c.b))
        sortie.append(np.vstack([titre(f"{c.piece} cote {c.rang} : de {a} a {b}, {v.nom}", vue.shape[1]), vue]))
    return sortie


class Angle:
    """Un angle du sol d'une pièce : `coin`, où les deux murs se rencontrent ; `pas`, où va la moulure quand elle s'écarte d'un mètre des deux."""

    def __init__(self, piece: str, rang: int, coin: np.ndarray, g1: np.ndarray, g2: np.ndarray, saillant: bool, pied: float, hsp: float):
        self.piece, self.rang, self.coin, self.g1, self.g2, self.saillant = piece, rang, coin, g1, g2, saillant
        self.pas, self.pied, self.hsp = (g1 + g2) / (1 + g1 @ g2), pied, hsp

    def point(self, avance, y, en_haut: bool) -> np.ndarray:
        """Le point de la coupe à `avance` des deux murs, `y` sous le plafond (ou sous le pied du mur : négatif au-dessus du sol)."""
        avance, y = np.broadcast_arrays(np.asarray(avance, float), np.asarray(y, float))
        xy = self.coin + self.pas * avance[..., None]
        return np.concatenate([xy, ((self.hsp if en_haut else self.pied) - y)[..., None]], -1)


def angles_du_contour(piece: str, contour: list, pied: float, hsp: float) -> list[Angle]:
    """Les angles d'un sol, rentrants et saillants (un conduit de cheminée) ; un ressaut de quelques centimètres n'en est pas un."""
    c = np.array(contour, float)
    d = np.roll(c, -1, 0) - c
    long = np.linalg.norm(d, axis=1)
    sortie = []
    for i in range(len(c)):
        if min(long[i - 1], long[i]) < COTE_MIN:
            continue
        u1, u2 = d[i - 1] / long[i - 1], d[i] / long[i]
        tourne = float(u1[0] * u2[1] - u1[1] * u2[0])
        if abs(tourne) > 0.3 and u1 @ u2 > -0.9:
            sortie.append(Angle(piece, i, c[i], np.array([-u1[1], u1[0]]), np.array([-u2[1], u2[0]]), tourne < 0, pied, hsp))
    return sortie


def angles_des_pieces(logement: dict) -> dict[str, list[Angle]]:
    """Les angles de chaque pièce, là où la maquette met ses murs."""
    log = logement_construit(Logement.model_validate(logement))
    return {s.element: angles_du_contour(s.element, s.contour, s.z_bas, log.hauteur_sous_plafond) for s in calculer_briques(log) if s.id == f"sol__{s.element}"}


def angles_vus(angles: list[Angle], photos: list[Vue], murs: list, en_haut: bool) -> list[tuple[Vue, Angle, float]]:
    """Les (photo, angle, pixels de la photo par mètre de coupe, dans le sens où elle la voit le moins bien) à lire, le meilleur d'abord : un plan
    vu par la tranche ne montre rien. Deux photos au plus d'un même angle."""
    essais = np.array([[0.0, 0.0], [0.14, 0.0], [0.0, 0.16], [0.05, 0.07], [0.051, 0.07], [0.05, 0.071]]) * ([1, 1] if en_haut else [1, -1])
    vus = []
    for v in photos:
        for a in angles:
            devant = [float((v.ici[:2] - a.coin) @ g) > 0.15 for g in (a.g1, a.g2)]
            if not (any(devant) if a.saillant else all(devant)):
                continue
            uv, dedans = v.projeter(a.point(essais[:, 0], essais[:, 1], en_haut))
            if not dedans.all() or fidelite_photos.cache_par_un_mur(v.ici[:2], a.coin + 0.06 * a.pas, murs):
                continue
            fin = float(np.linalg.svd(np.stack([uv[4] - uv[3], uv[5] - uv[3]], 1) / 0.001, compute_uv=False)[-1])
            if fin >= COUPE_MIN:
                vus.append((v, a, fin))
    choisis, par_angle = [], {}
    for v, a, fin in sorted(vus, key=lambda q: -q[2]):
        if par_angle.get(a.rang, 0) < 2 and len(choisis) < ANGLES[en_haut]:
            choisis.append((v, a, fin))
            par_angle[a.rang] = par_angle.get(a.rang, 0) + 1
    return choisis


def pousser(vue: np.ndarray, force: float = 4.0) -> np.ndarray:
    """Le relief d'un plâtre blanc, au contraste renforcé morceau par morceau."""
    lab = cv2.cvtColor(vue, cv2.COLOR_BGR2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=force, tileGridSize=(4, 4)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def autour_du_coin(a: Angle, en_haut: bool) -> np.ndarray:
    """Les bouts de ce qu'un coin montre, n × 3 : la moulure vue par la tranche, et le début de chacun de ses deux murs."""
    loin, haut, long = COIN[en_haut]
    au_sol = [a.coin, a.coin + a.pas * loin]
    for g, u in ((a.g1, np.array([-a.g1[1], a.g1[0]])), (a.g2, np.array([a.g2[1], -a.g2[0]]))):
        au_sol += [a.coin + u * long, a.coin + u * long + g * loin]
    plan, vers = (a.hsp, -haut) if en_haut else (a.pied, haut)
    return np.array([[*q, z] for q in au_sol for z in (plan, plan + vers)])


def de_pres(v: Vue, points: np.ndarray, doute: float = 0.0) -> tuple[np.ndarray, tuple[int, int], int] | None:
    """(le morceau de la photo où tombent ces points, agrandi ; son premier pixel ; de combien de fois) ; None hors de la photo. `doute` (m) : ce dont
    l'appareil peut être à côté de sa place ; le morceau est élargi d'autant, d'un tiers au plus."""
    uv, _ = v.projeter(points)
    loin = (points - v.ici) @ v.vue
    devant = loin > 0.2
    h, w = v.image.shape[:2]
    if not devant.any():
        return None
    marge = 6 + np.minimum(doute * v.cam[5] / float(np.median(loin[devant])), np.ptp(uv[devant], axis=0) / 3)
    (x0, y0), (x1, y1) = np.clip(uv[devant].min(0) - marge, 0, [w, h]).astype(int), np.clip(uv[devant].max(0) + marge + 1, 0, [w, h]).astype(int)
    if min(x1 - x0, y1 - y0) < 12:
        return None
    large, haut, fois = COIN_GRAND
    z = int(np.clip(min(large / (x1 - x0), haut / (y1 - y0)), 1, fois))
    return cv2.resize(v.image[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC), (int(x0), int(y0)), z


def graduer(vue: np.ndarray, ou: tuple[int, int], z: int) -> np.ndarray:
    """Ce morceau agrandi et ses deux règles, en pixels de la photo ; un point jaune à chaque croisement."""
    h, w = vue.shape[:2]
    pas = next(q for q in (5, 10, 20, 50, 100, 200) if q * z >= 45)
    toile = np.full((h + 24, w + 44, 3), 255, np.uint8)
    toile[24:, 44:] = vue
    xs, ys = (range(-(-d // pas) * pas, d + n // z, pas) for d, n in zip(ou, (w, h)))
    placer = lambda q, d: int(round((q - d + 0.5) * z - 0.5))  # noqa: E731
    for x in xs:
        cv2.line(toile, (44 + placer(x, ou[0]), 17), (44 + placer(x, ou[0]), 23), (0, 0, 0), 1)
        cv2.putText(toile, str(x), (44 + placer(x, ou[0]) - 12, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    for y in ys:
        cv2.line(toile, (37, 24 + placer(y, ou[1])), (43, 24 + placer(y, ou[1])), (0, 0, 0), 1)
        cv2.putText(toile, str(y), (4, 24 + placer(y, ou[1]) + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
        for x in xs:
            cv2.circle(toile, (44 + placer(x, ou[0]), 24 + placer(y, ou[1])), 1, JAUNE, -1, cv2.LINE_AA)
    return toile


def plafond_de_face(contour: list, hsp: float, photos: list[Vue], k: float = 170.0) -> list[np.ndarray]:
    """Le plafond vu de face, depuis les deux photos qui en montrent le plus, gradué en mètres dans le repère du plan (y vers le haut)."""
    p = np.array(contour, float)
    (x0, y0), (x1, y1) = p.min(0), p.max(0)
    xs, ys = np.arange(int((x1 - x0) * k)) / k + x0, np.arange(int((y1 - y0) * k)) / k + y0
    gx, gy = np.meshgrid(xs, ys[::-1])
    grille = np.stack([gx, gy, np.full_like(gx, hsp)], -1)
    essais = sorted(((float(v.projeter(grille[::15, ::15])[1].mean()), v) for v in photos), key=lambda e: -e[0])
    sortie = []
    for part, v in essais[:2]:
        if part < 0.12:
            continue
        vue = v.prendre(grille)
        for d in range(int(np.ceil(2 * x0)), int(2 * x1) + 1):
            x = int((d / 2 - x0) * k)
            cv2.line(vue, (x, 0), (x, vue.shape[0]), JAUNE, 1)
            cv2.putText(vue, f"x {d / 2:.1f}", (x + 2, 11), cv2.FONT_HERSHEY_SIMPLEX, 0.35, ROUGE, 1, cv2.LINE_AA)
        for d in range(int(np.ceil(2 * y0)), int(2 * y1) + 1):
            y = int((y1 - d / 2) * k)
            cv2.line(vue, (0, y), (vue.shape[1], y), JAUNE, 1)
            cv2.putText(vue, f"y {d / 2:.1f}", (2, max(10, y - 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, ROUGE, 1, cv2.LINE_AA)
        sortie.append(np.vstack([titre(f"plafond, {v.nom}", vue.shape[1]), vue]))
    return sortie


def autour_des_luminaires(piece: str, logement: dict, hsp: float, photos: list[Vue], demi: float = 0.6, k: float = 450.0) -> list[np.ndarray]:
    """Le plafond autour de chaque luminaire de la pièce : la photo telle quelle, agrandie, puis redressée, quadrillée tous les 10 cm."""
    sortie = []
    for m in logement.get("meubles") or []:
        if m.get("piece") != piece or m.get("categorie") not in ("rosace", "suspension", "plafonnier", "lustre"):
            continue
        x, y = m["position"][:2]
        q = np.arange(int(2 * demi * k)) / k - demi
        grille = np.stack([*np.meshgrid(x + q, y - q), np.full((len(q), len(q)), hsp)], -1)
        vus = []
        for v in photos:
            uv, dedans = v.projeter(grille[::20, ::20])
            if dedans.mean() > 0.6:
                vus.append((float(np.ptp(uv[..., 0][dedans]) * np.ptp(uv[..., 1][dedans])), v, uv[dedans]))
        for _, v, uv in sorted(vus, key=lambda e: -e[0])[:2]:
            vue = v.prendre(grille)
            for d in range(-5, 6):
                a = int((demi + d / 10) * k)
                cv2.line(vue, (a, 0), (a, 9 if d else len(q)), JAUNE, 1)
                cv2.line(vue, (0, a), (9 if d else len(q), a), JAUNE, 1)
            sortie += [titre(f"{piece} {m['categorie']} en ({x:.2f}, {y:.2f}), {v.nom} ; a droite, vu de face, un repere tous les 10 cm", 2 * len(q) + 8),
                       cote_a_cote(agrandir(v.image, uv, len(q)), vue)]
    return sortie


def rosace_deroulee(piece: str, logement: dict, hsp: float, photos: list[Vue], demi: float = 0.9, k: float = 450.0) -> tuple[list[np.ndarray], dict | None]:
    """(la rosace du luminaire de la pièce déroulée autour de son centre, ce qu'Atelya y mesure) ; rien si aucun anneau ne s'y voit."""
    for m in logement.get("meubles") or []:
        if m.get("piece") != piece or m.get("categorie") not in ("rosace", "suspension", "plafonnier", "lustre"):
            continue
        x, y = m["position"][:2]
        q = np.arange(int(2 * demi * k)) / k - demi
        grille = np.stack([*np.meshgrid(x + q, y - q), np.full((len(q), len(q)), hsp)], -1)
        lues = {}
        for v in photos:
            if v.projeter(grille[::20, ::20])[1].mean() < 0.3:
                continue
            vue = v.prendre(grille)
            gris = np.where((vue == np.array(GRIS)).all(-1), np.nan, cv2.cvtColor(vue, cv2.COLOR_BGR2GRAY).astype(np.float32))
            if (r := mesure_rosaces.mesurer(gris, k, (x - demi, y + demi), (x, y), tuple(v.ici), hsp)) is not None:
                lues[v.nom] = r
        if not lues:
            continue
        centre, diametre, anneaux = mesure_rosaces.reunir(lues)
        if diametre < ROSACE_MIN:
            continue
        images = []
        for nom, r in sorted(lues.items(), key=lambda e: -np.isfinite(e[1].deroulee).mean() * e[1].rayon)[:2]:
            clair = np.repeat(np.nan_to_num(r.deroulee, nan=90.0), 3, axis=0)
            clair = cv2.resize(clair.astype(np.float32), (1080, clair.shape[0]), interpolation=cv2.INTER_CUBIC)
            vue = cv2.cvtColor(np.clip(clair, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
            page = np.full((len(vue) + 18, 1080 + 150, 3), 255, np.uint8)
            page[:len(vue), 60:1140] = vue
            rang = lambda rayon: 3 * int(np.argmin(np.abs(r.rayons - rayon)))  # noqa: E731, B023
            for cm in range(0, 80, 5):
                if r.rayons.min() <= cm / 100 <= r.rayons.max():
                    cv2.line(page, (50, rang(cm / 100)), (59, rang(cm / 100)), (0, 0, 0), 1)
                    cv2.putText(page, f"{cm} cm", (2, rang(cm / 100) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
            for a in anneaux:
                cv2.line(page, (1140, rang(a.dehors)), (1150, rang(a.dehors)), ROUGE, 1)
                if a.nombre:
                    cv2.putText(page, f"{a.nombre} fois ?", (1154, (rang(a.dehors) + rang(a.dedans)) // 2 + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, ROUGE, 1, cv2.LINE_AA)
            for d in range(0, 361, 30):
                cv2.putText(page, str(d), (52 + 3 * d, len(page) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.34, (0, 0, 0), 1, cv2.LINE_AA)
            images += [titre(f"{piece} rosace deroulee, {nom} : du bord (en haut) au centre, un tour de gauche a droite (degres)", page.shape[1]), page]
        return images, {"centre": [round(c, 3) for c in centre], "diametre": round(diametre, 3), "epaisseur": round(max(a.descend for a in anneaux), 3), "vu": sorted(lues),
                        "anneaux": [{"dehors": round(a.dehors, 3), "dedans": round(a.dedans, 3), "descend": round(a.descend, 3),
                                     **({"nombre": a.nombre, "part": round(a.part, 2)} if a.nombre else {})} for a in anneaux]}
    return [], None


def agrandir(image: np.ndarray, uv: np.ndarray, cote: int, marge: float = 0.12) -> np.ndarray:
    """Le morceau de la photo où tombent ces points, agrandi pour tenir dans un carré de ce côté."""
    x0, y0, x1, y1 = cadre_de(image, uv, marge)
    k = cote / max(x1 - x0, y1 - y0)
    return cv2.resize(image[y0:y1, x0:x1], (round((x1 - x0) * k), round((y1 - y0) * k)), interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)


def cadre_de(image: np.ndarray, uv: np.ndarray, marge: float) -> tuple[int, int, int, int]:
    """Le rectangle de la photo où tombent ces points, élargi d'une marge (24 pixels au moins)."""
    h, w = image.shape[:2]
    (x0, y0), (x1, y1) = uv.min(0), uv.max(0)
    m = max(24.0, marge * max(x1 - x0, y1 - y0))
    return max(0, int(x0 - m)), max(0, int(y0 - m)), min(w, int(x1 + m) + 1), min(h, int(y1 + m) + 1)


def cote_a_cote(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    haut = max(a.shape[0], b.shape[0])
    return np.hstack([cv2.copyMakeBorder(i, 0, haut - i.shape[0], 0, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in (a, b)])


def montrer_motifs(motifs: list, bandes: dict, dessus: float, large: int = 420) -> list[np.ndarray]:
    """Chaque motif trouvé : la photo de près, sa moyenne (trois pas de suite), et le dessin proposé (clair : ce qui ressort)."""
    sortie = []
    for m in motifs:
        vue, k = bandes[m.vus[0]]
        rangs, long = [int(round((dessus - t) * k)) for t in (m.haut + 0.01, m.bas - 0.01)], int(round(3 * m.pas * k / DEBOUT))
        x = max(0, vue.shape[1] // 2 - long // 2)
        haut = max(24, int(large * (m.haut - m.bas) / (3 * m.pas)))
        moyenne = np.tile(mesure_motifs.centrer(m.image)[0], (1, 3))
        moyenne = np.clip(128 + 110 * moyenne / max(1.0, float(np.percentile(np.abs(moyenne), 98))), 0, 255).astype(np.uint8)
        chiffres = np.tile(np.array([[28 * int(c) for c in ligne] for ligne in mesure_motifs.dessin(m)], np.uint8), (1, 3))
        images = [cv2.resize(vue[max(0, rangs[0]):rangs[1], x:x + long], (large, int(haut * (m.haut - m.bas + 0.02) / (m.haut - m.bas))), interpolation=cv2.INTER_CUBIC)]
        images += [cv2.cvtColor(cv2.resize(i, (large, haut), interpolation=q), cv2.COLOR_GRAY2BGR) for i, q in ((moyenne, cv2.INTER_CUBIC), (chiffres, cv2.INTER_NEAREST))]
        ligne = cote_a_cote(cote_a_cote(images[0], images[1]), images[2])
        sortie += [titre(f"de {100 * m.haut:+.1f} a {100 * m.bas:+.1f} cm de l'angle, tous les {1000 * m.pas:.0f} mm ({100 * m.part:.0f} % de ce qui varie) ; vu sur "
                         + ", ".join(m.vus), ligne.shape[1]), ligne]
    return sortie


def _tout(logement_json: Path, cameras_json: Path, placees: dict[str, tuple[list[float], float]] | None = None):
    """(logement, {pièce : côtés}, {pièce : contour}, {pièce : ses photos}, murs). `placees` : les photos dont l'appareil est déjà mesuré, et lui."""
    logement, fiche = (json.loads(f.read_text(encoding="utf-8")) for f in (logement_json, cameras_json))
    cotes = cotes_des_pieces(logement)
    contours = {p["id"]: [tuple(c) for c in p["contour"]] for p in logement["pieces"]}
    photos: dict[str, list[Vue]] = {}
    murs = fidelite_photos._murs_et_trous(logement)
    for v, d in vues(fiche, cameras_json.parent).values():
        siennes = pieces_de(d, v.cam, cotes, contours)
        if v.nom in (placees or {}):
            v.placer(*placees[v.nom])
        else:
            redresser_la_vue(v, [c for p in siennes for c in cotes[p]], murs)
        for p in siennes:
            photos.setdefault(p, []).append(v)
    return logement, cotes, contours, photos, murs


def a_montrer(vue: np.ndarray, k: float) -> np.ndarray:
    """Une bande (ou sa médiane) aux mesures de l'image à lire : PAR_METRE pixels par mètre de haut en bas."""
    return cv2.resize(vue, (min(MONTREE, vue.shape[1]), int(round(len(vue) * PAR_METRE / k))), interpolation=cv2.INTER_CUBIC if k < PAR_METRE else cv2.INTER_AREA)


def preparer(logement_json: Path, cameras_json: Path, sortie: Path, seulement: set[str] | None = None) -> list[dict]:
    logement, cotes, contours, photos, murs = _tout(logement_json, cameras_json)
    sortie.mkdir(parents=True, exist_ok=True)
    angles = angles_des_pieces(logement)
    hsp, liste = float(logement.get("hauteur_sous_plafond", 2.5)), []
    for piece, siennes in photos.items():
        if seulement is not None and piece not in seulement:
            continue
        images, repetes, releves = [], [], {}
        for nom, en_haut in (("haut", True), ("bas", False)):
            quoi, dessus = ("corniche", HAUT[0]) if en_haut else ("plinthe", BAS[0])
            for i, (v, a, _) in enumerate(angles_vus(angles.get(piece, []), siennes, murs, en_haut), start=1):
                pres = de_pres(v, autour_du_coin(a, en_haut), DOUTE[0])
                if pres is None:
                    continue
                vue, ou, z = pres
                page = [graduer(vue, ou, z), graduer(pousser(vue), ou, z)]
                page = cote_a_cote(*page) if page[0].shape[1] < 700 else np.vstack(page)
                images.append(f"{piece}-{nom}-coin-{i}.jpg")
                ecrire_image(sortie / images[-1], np.vstack([titre(f"{v.nom} angle {a.rang} : {quoi}, {piece}, angle {'saillant' if a.saillant else 'rentrant'} ; "
                                                                   f"pixels de la photo, agrandis {z} fois", page.shape[1]), page]))
            trouves, vus = {}, {}
            for i, (v, c, b) in enumerate(meilleures(cotes[piece], siennes, murs, en_haut), start=1):
                vue, k = deplier(v, c, b, en_haut)
                ou = f"{v.nom} cote {c.rang}"
                vus[ou] = (vue, k)
                trouves[ou] = [m for m in mesure_motifs.motifs(cv2.cvtColor(vue, cv2.COLOR_BGR2GRAY), k / DEBOUT, k, dessus)
                               if en_haut or m.bas > 0]  # (les lames du parquet et les carreaux se répètent aussi)
                t, clair = relever(v, c, b, en_haut)
                lignes = coupe_moulure.lignes_vues(t, clair, 1 / b["finesse"]) if len(t) > 100 else []
                releves[ou if en_haut else f"{ou} (plinthe)"] = [[round(100 * q, 1), sorte, round(force, 2)] for q, sorte, force in lignes]
                bande, m = a_montrer(vue, k), a_montrer(mediane(vue), k)
                page = regle(np.hstack([bande, m, renforcer(m, PAR_METRE)]), PAR_METRE, dessus, en_haut)
                if lignes:
                    page = np.hstack([page, panneau(t, clair, lignes, PAR_METRE, dessus, en_haut, len(page))])
                images.append(f"{piece}-{nom}-{i}.jpg")
                ecrire_image(sortie / images[-1], np.vstack([titre(
                    f"{ou} : {quoi}, {piece}, de {b['s0']:.2f} a {b['s1']:.2f} m ; un pixel de la photo = {1000 / b['finesse']:.1f} mm ; a droite, la clarte et ses "
                    "lignes, en cm : sombres (bleu), bords (gris), claires (orange)", page.shape[1]), page]))
            motifs = mesure_motifs.reunir(trouves)
            if motifs:
                images.append(f"{piece}-{nom}-motifs.jpg")
                ecrire_image(sortie / images[-1], empiler(montrer_motifs(motifs, vus, dessus)))
                repetes += [{"moulure": quoi, "de": round(m.bas, 3), "a": round(m.haut, 3), "pas": round(m.pas, 4),
                             "part": round(m.part, 2), "vu": m.vus, "dessin": mesure_motifs.dessin(m)} for m in motifs]
        deroulee, rosace = rosace_deroulee(piece, logement, hsp, siennes)
        for nom, faces in (("murs", murs_de_face(cotes[piece], siennes, murs)), ("plafond", plafond_de_face(contours[piece], hsp, siennes)),
                           ("luminaire", autour_des_luminaires(piece, logement, hsp, siennes)), ("rosace", deroulee)):
            if faces:
                images.append(f"{piece}-{nom}.jpg")
                ecrire_image(sortie / images[-1], empiler(faces))
        liste.append({"piece": piece, "photos": [v.nom for v in siennes], "images": images, "lignes": releves, **({"motifs": repetes} if repetes else {}),
                      **({"rosace": rosace} if rosace else {})})
        print(f"{piece} : {len(siennes)} photo(s), {', '.join(images) or 'rien à lire'}", flush=True)
        for m in repetes:
            print(f"   {m['moulure']} : un motif tous les {1000 * m['pas']:.0f} mm, de {100 * m['de']:+.1f} à {100 * m['a']:+.1f} cm de l'angle, {', '.join(m['vu'])}", flush=True)
    (sortie / "liste.json").write_text(json.dumps({"format": moulures_photos.FORMAT, "consigne": moulures_photos.consigne(), "a_lire": liste},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    return liste


# --------------------------------------------------------------------------------------------------------- la mesure


def _ou(ou: str, mot: str, photos: list[Vue], combien: int) -> tuple[Vue, int]:
    """La photo et le rang que dit « photo-03 cote 9 » (ou « photo-08 angle 10 »)."""
    nom, _, rang = ou.rpartition(f" {mot} ")
    v = next((v for v in photos if v.nom == nom), None)
    if v is None or not rang.isdigit() or int(rang) >= combien:
        raise ValueError(f"« {ou} » : ni une photo de cette pièce, ni un de ses {'côtés' if mot == 'cote' else 'angles'}")
    return v, int(rang)


def relevees(piece: str, dit: dict, cotes: list[Cote], photos: list[Vue], murs: list, en_haut: bool) -> tuple[list[coupe_moulure.Bande], list[coupe_moulure.Coin]]:
    """Les lignes que la lecture a relevées dans cette pièce, le long des murs et dans les angles."""
    bandes, coins, n = [], [], len(cotes)
    for ou, lignes in (dit.get("lignes") or {}).items():
        v, rang = _ou(ou, "cote", photos, n)
        b = bandes_vues(v, cotes[rang], murs, en_haut)
        if b is None:
            raise ValueError(f"« {ou} » : cette photo ne montre pas ce côté")
        bouts = tuple(tuple(float(q) for q in cotes[rang].point(s, 0.0, 0.0)[:2]) for s in (b["s0"], b["s1"]))
        bandes.append(coupe_moulure.Bande(v.nom, f"{piece} cote {rang}", tuple(float(q) for q in np.mean(bouts, 0)), {k: cm / 100 for k, cm in lignes.items()}, bouts))
    for ou, q in (dit.get("coins") or {}).items():
        v, rang = _ou(ou, "angle", photos, n)
        coins.append(coupe_moulure.Coin(v.nom, (f"{piece} cote {(rang - 1) % n}", f"{piece} cote {rang}"), {k: tuple(p) for k, p in q["points"].items()}, q.get("bord")))
    return bandes, coins


def lots(lecture: dict, cotes: dict[str, list[Cote]]) -> list[tuple[bool, float, list[tuple[str, dict]]]]:
    """Les profils à mesurer : [(une corniche ?, la hauteur du plafond ou du sol, [(pièce, ce que la lecture en dit)])]. Les pièces à qui elle donne le même
    profil sont mesurées ensemble."""
    sortie: dict[str, tuple] = {}
    for piece, dit in lecture["pieces"].items():
        for champ in ("corniche", "plinthes"):
            d = dit.get(champ) or {}
            if (d.get("profil") or {}).get("traits") and cotes.get(piece):
                plan = cotes[piece][0].hsp if champ == "corniche" else cotes[piece][0].pied
                cle = json.dumps([champ, round(plan, 3), d["profil"]], sort_keys=True)
                sortie.setdefault(cle, (champ == "corniche", plan, []))[2].append((piece, d))
    return list(sortie.values())


def relies(profils: list[tuple[str, list, coupe_moulure.Moulure]]) -> list[list[tuple[str, list, coupe_moulure.Moulure]]]:
    """Les profils à calculer ensemble : ceux que la même photo montre (la corniche et la plinthe d'une pièce, celles de deux pièces qui ont la même)."""
    sortie: list[tuple[set, list]] = []
    for q in profils:
        vus, siens = {r.appareil for r in (*q[2].bandes, *q[2].coins)}, [q]
        for autre in [e for e in sortie if e[0] & vus]:
            sortie.remove(autre)
            vus, siens = vus | autre[0], [*autre[1], *siens]
        sortie.append((vus, siens))
    return [siens for _, siens in sortie]


def mesurer(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path) -> int:
    """Donne sa vraie taille à chaque trait des corniches et des plinthes, d'après les lignes relevées. Écrit moulures-mesurees.json."""
    logement, cotes, _, photos, murs = _tout(logement_json, cameras_json)
    lecture = moulures_photos.completer(json.loads(moulures_json.read_text(encoding="utf-8")))
    sortie.mkdir(parents=True, exist_ok=True)
    if defauts := moulures_photos.controler(lecture, logement):
        print("\n".join(f"DÉFAUT : {d}" for d in defauts), flush=True)
        return 1
    code, profils = 0, []
    for en_haut, plan, siens in lots(lecture, cotes):
        nom = f"{'corniche' if en_haut else 'plinthe'} de {', '.join(p for p, _ in siens)}"
        if not any(d.get("lignes") or d.get("coins") for _, d in siens):
            print(f"{nom} : aucune ligne relevée, tailles lues à l'œil", flush=True)
            continue
        try:
            q = [relevees(p, d, cotes[p], photos.get(p, []), murs, en_haut) for p, d in siens]
        except ValueError as e:
            print(f"DÉFAUT : {nom} : {e}", flush=True)
            code = 1
            continue
        bandes, coins = ([r for piece in q for r in piece[j]] for j in (0, 1))
        profils.append((nom, siens, coupe_moulure.Moulure(plan, en_haut, bandes, coins, *traits_en_metres(siens[0][1]["profil"], bandes, coins))))
    vues, cloisons = {v.nom: v for q in photos.values() for v in q}, [coupe_moulure.Mur(f"{p} cote {c.rang}", tuple(c.a), tuple(c.g)) for p, q in cotes.items() for c in q]
    for ensemble in relies(profils):
        coupes = coupe_moulure.resoudre([coupe_moulure.Appareil(n, v.cam, v.roulis, DOUTE) for n, v in vues.items()], cloisons, [m for _, _, m in ensemble])
        places = {n: [[round(float(c + b), 5) for c, b in zip(vues[n].cam, [*d[:5], 0, 0, 0])], round(float(vues[n].roulis + d[5]), 4)] for n, d in coupes[0].appareils.items()}
        deplaces = {m: round(e, 4) for m, (e, _) in coupes[0].murs.items()}
        for (nom, siens, m), coupe in zip(ensemble, coupes):
            lu = siens[0][1]["profil"]
            try:
                profil = profil_mesure(lu, m, coupe)
            except ValueError as e:
                print(f"DÉFAUT : {nom} : {e}", flush=True)
                code = 1
                continue
            print(f"{nom} : {100 * profil['hauteur']:.1f} × {100 * profil['avancee']:.1f} cm (lu à l'œil : {100 * lu['hauteur']:.1f} × {100 * lu['avancee']:.1f}) ; "
                  f"les lignes tombent à {coupe.pixels:.1f} pixel près", flush=True)
            for n, (e, d) in coupe.points.items():
                print(f"      {n} : à {100 * e:.1f} cm du mur, à {100 * d:.1f} cm du {'plafond' if m.en_haut else 'sol'} (à {1000 * max(coupe.doute[n]):.0f} mm près)", flush=True)
            for ou, n, e in coupe.a_relire():
                print(f"      À RELIRE : « {n} » sur {ou}, {abs(e):.1f} pixels à côté", flush=True)
            if flous := coupe.flous():
                print(f"      place incertaine, à relever aussi sur un autre mur ou dans un angle : {', '.join(flous)}", flush=True)
            for _, d in siens:
                d["profil"], d["mesure"] = json.loads(json.dumps(profil)), {"appareils": places, "murs": deplaces}
        for quoi, (e, d) in [*coupes[0].murs_deplaces().items(), *{f"le plafond de {n}": c.plafond for (n, _, _), c in zip(ensemble, coupes) if c.plafond_deplace()}.items()]:
            ou = ("plus haut" if e > 0 else "plus bas") if quoi.startswith("le plafond") else "plus avancé dans la pièce" if e > 0 else "plus en arrière"
            print(f"   {quoi} : les photos le voient {100 * abs(e):.0f} cm {ou} que sur le plan (à {100 * d:.0f} cm près) ; à dire", flush=True)
    (sortie / "moulures-mesurees.json").write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    return code


def traits_en_metres(lu: dict, bandes: list, coins: list) -> tuple[list[tuple[str, float, float]], list[str | None]]:
    """(les traits de ce profil, en mètres d'après sa taille lue à l'œil ; le nom de la ligne où finit chacun)."""
    noms = {n for q in bandes for n in q.lignes} | {n for q in coins for n in q.points}
    traits = [(t["forme"], float(t["long"]), float(t.get("avance", 0.0))) for t in lu["traits"]]
    kx, ky = moulures.echelles(traits, lu["hauteur"], lu["avancee"])
    bouts = [t.get("au_bout") for t in lu["traits"]]
    bouts[-1] = bouts[-1] or next((n for n in coupe_moulure.AU_BOUT if n in noms), None)
    return [(f, a * kx, b * ky) for f, a, b in traits], bouts


def profil_mesure(lu: dict, m: coupe_moulure.Moulure, coupe: coupe_moulure.Coupe) -> dict:
    """Le même profil, ses traits allongés pour passer par les points trouvés : en millimètres, et sa vraie taille."""
    neufs = coupe_moulure.passer_par(m.traits, m.bouts, coupe.points)
    points = moulures.profil_brut(neufs)
    return {**lu, "traits": [{**t, "long": round(1000 * a, 2), "avance": round(1000 * b, 2)} for t, (_, a, b) in zip(lu["traits"], neufs)],
            "hauteur": round(max(x for x, _ in points) - min(x for x, _ in points), 4), "avancee": round(max(e for _, e in points), 4)}


# ------------------------------------------------------------------------------------------------------- le contrôle


def aretes(points: list[tuple[float, float]], pli: float = 0.35) -> list[tuple[float, float]]:
    """Les arêtes d'un profil (là où il tourne de plus de 20°), ses deux bouts compris."""
    p = np.array(points)
    d = np.diff(p, axis=0)
    angle = np.arctan2(d[:, 1], d[:, 0])
    tourne = np.abs((np.diff(angle) + np.pi) % (2 * np.pi) - np.pi)
    return [points[0], *(points[i + 1] for i in np.nonzero(tourne > pli)[0]), points[-1]]


def sur_l_angle_deplie(v: Vue, cote: Cote, ecart: float, z: float, en_haut: bool) -> float:
    """Où tombe, sur l'angle déplié, une arête à `ecart` du mur et à la hauteur z."""
    d, zc = float((v.ici[:2] - cote.a) @ cote.g), v.ici[2]
    au_mur = zc + (z - zc) * d / (d - ecart)
    if en_haut:
        return au_mur - cote.hsp if au_mur <= cote.hsp else d - (d - ecart) * (cote.hsp - zc) / (z - zc)
    return au_mur - cote.pied if au_mur >= cote.pied else -(d - (d - ecart) * (zc - cote.pied) / (zc - z))


def aretes_visibles(points: list[tuple[float, float]], d: float, h: float) -> list[tuple[float, float]]:
    """Les arêtes de ce profil que voit un appareil à d du mur et à h du plafond (du sol) : [(écart au mur, distance au plafond ou au sol)]. Le bord d'un rond en
    est une ; celles qu'un autre bout de la moulure cache n'y sont pas."""
    p = 1000 * np.array([[e, points[-1][0] - x] for x, e in points])
    plein, ici = np.vstack([p, [[0, 0]]]).astype(np.float32)[:, None], 1000 * np.array([d, h])

    def cote(a, b, c) -> np.ndarray:
        return (b - a)[..., 0] * (c - a)[..., 1] - (b - a)[..., 1] * (c - a)[..., 0]

    def voit(q: np.ndarray) -> bool:
        q = q + 0.3 * (ici - q) / np.linalg.norm(ici - q)
        if cv2.pointPolygonTest(plein, (float(q[0]), float(q[1])), False) > 0:
            return False
        a, b = p[:-1], p[1:]
        return not ((cote(q, ici, a) * cote(q, ici, b) < 0) & (cote(a, b, q) * cote(a, b, ici) < 0)).any()

    vus = [voit(q) for q in p]
    vives = {(round(1000 * e, 4), round(1000 * (points[-1][0] - x), 4)) for x, e in aretes(points)}
    return [(float(e) / 1000, float(q) / 1000) for i, (e, q) in enumerate(p) if vus[i]
            and ((round(float(e), 4), round(float(q), 4)) in vives or not all(vus[max(0, i - 1):i + 2]))]


def bande_dessinee(v: Vue, c: Cote, b: dict, points: list[tuple[float, float]], en_haut: bool) -> np.ndarray:
    """La bande au contraste renforcé, telle quelle puis avec les arêtes de ce profil ; au bout, sa coupe à la même échelle."""
    vue, k = deplier(v, c, b, en_haut)
    dessus, sens = (HAUT if en_haut else BAS)[0], 1.0 if en_haut else -1.0
    avant = np.hstack([pousser(a_montrer(vue, k)), renforcer(a_montrer(mediane(vue), k), PAR_METRE)])
    apres = avant.copy()
    plan = c.hsp if en_haut else c.pied
    for e, q in aretes_visibles(points, float((v.ici[:2] - c.a) @ c.g), abs(plan - v.ici[2])):
        y = int(round((dessus - sur_l_angle_deplie(v, c, e, plan - sens * q, en_haut)) * PAR_METRE))
        cv2.line(apres, (0, y), (apres.shape[1], y), VERT, 1)
    coupe, angle = np.full((len(avant), 330, 3), 255, np.uint8), int(round(dessus * PAR_METRE))
    q = [(10 + int(e * PAR_METRE), angle + int(sens * (points[-1][0] - x) * PAR_METRE)) for x, e in points]
    cv2.fillPoly(coupe, [np.array([*q, (10, angle)], np.int32)], (205, 200, 190))
    cv2.polylines(coupe, [np.array(q, np.int32)], False, (40, 40, 40), 1, cv2.LINE_AA)
    return regle(np.hstack([avant, apres, coupe]), PAR_METRE, dessus, en_haut)


def coin_dessine(v: Vue, a: Angle, points: list[tuple[float, float]], en_haut: bool) -> np.ndarray | None:
    """Ce coin de la photo au contraste renforcé, tel quel puis avec la moulure : sa coupe (rouge), ses arêtes le long des deux murs (vert)."""
    pres = de_pres(v, autour_du_coin(a, en_haut))
    if pres is None:
        return None
    vue, ou, z = pres
    avant, sens = pousser(vue), 1.0 if en_haut else -1.0
    apres = avant.copy()

    def tracer(q: np.ndarray, teinte) -> None:
        uv, _ = v.projeter(q)
        cv2.polylines(apres, [np.round(((uv - ou + 0.5) * z - 0.5) * 8).astype(np.int32)], False, teinte, 1, cv2.LINE_AA, 3)

    for g, u in ((a.g1, np.array([-a.g1[1], a.g1[0]])), (a.g2, np.array([a.g2[1], -a.g2[0]]))):
        d = float((v.ici[:2] - a.coin) @ g)
        for e, q in aretes_visibles(points, d, abs((a.hsp if en_haut else a.pied) - v.ici[2])) if d > 0.1 else []:
            bout = a.point(np.array([e, e]), np.array([sens * q] * 2), en_haut)
            bout[1, :2] += 0.3 * u
            tracer(bout, VERT)
    tracer(a.point(np.array([e for _, e in points]), np.array([sens * (points[-1][0] - x) for x, _ in points]), en_haut), ROUGE)
    return cote_a_cote(graduer(avant, ou, z), graduer(apres, ou, z))


def deplacer(cotes: list[Cote], angles: list[Angle], murs: dict[str, float]) -> tuple[list[Cote], list[Angle]]:
    """Les côtés et les angles d'une pièce, là où les photos voient ses murs (`murs` : {« pièce cote rang » : de combien il avance de plus})."""
    avance = [murs.get(f"{c.piece} cote {c.rang}", 0.0) for c in cotes]
    neufs = [Cote(c.piece, c.rang, c.a + c.g * e, c.b + c.g * e, c.pied, c.hsp, c.portes) for c, e in zip(cotes, avance)]
    coins = [Angle(a.piece, a.rang, a.coin + np.linalg.inv(np.array([a.g1, a.g2])) @ [avance[a.rang - 1], avance[a.rang]], a.g1, a.g2, a.saillant, a.pied, a.hsp) for a in angles]
    return neufs, coins


TOURNE = np.cos(np.radians(35))  # deux faces qui tournent davantage l'une sur l'autre : leur arête se voit (un rond n'en a pas)
BOUT = 0.20  # m : une arête longue est dessinée par morceaux, pour s'arrêter là où un mur la cache


def aretes_vues(m: dict, ici: np.ndarray) -> np.ndarray:
    """Les arêtes d'une moulure construite que l'appareil voit, n × 2 × 3 : là où deux faces tournent, au bord de celles qui lui font face ;
    d'un motif ou d'un ornement, son contour seul."""
    points, cotes = np.array(m["sommets"], float), {}
    for f in m["faces"]:
        p = points[f]
        n = np.cross(p, np.roll(p, -1, axis=0)).sum(0)
        n /= max(1e-12, float(np.linalg.norm(n)))
        for i, j in zip(f, f[1:] + f[:1]):
            cotes.setdefault((min(i, j), max(i, j)), []).append((n, float(n @ (ici - p[0])) > 0))
    contour = m["id"].endswith("_motif")
    sortie = [(points[i], points[j]) for (i, j), q in cotes.items() if any(vue for _, vue in q)
              and (len(q) == 1 or not contour and (not all(vue for _, vue in q) or float(q[0][0] @ q[1][0]) < TOURNE))]
    return np.array(sortie).reshape(-1, 2, 3)


def sur_la_photo(v: Vue, moulures: list[dict], murs: list) -> np.ndarray:
    """Les morceaux d'arêtes de ces moulures sur la photo, n × 2 × 2 pixels, sans ce qu'un mur cache."""
    aretes = np.concatenate([aretes_vues(m, v.ici) for m in moulures])
    bouts = [a + (b - a) * np.array([[i], [i + 1]]) / n for a, b in aretes for n in [max(1, int(np.ceil(np.linalg.norm(b - a) / BOUT)))] for i in range(n)]
    if not bouts:
        return np.zeros((0, 2, 2))
    bouts = np.array(bouts)
    uv, dedans = v.projeter(bouts)
    bon = dedans.all(1)
    milieux = bouts.mean(1)
    vu: dict = {}  # (vu d'en haut, beaucoup de morceaux tombent au même endroit)
    for i in np.nonzero(bon)[0]:
        ou = (round(milieux[i][0], 1), round(milieux[i][1], 1))
        if ou not in vu:
            vers = milieux[i][:2] + (v.ici[:2] - milieux[i][:2]) * 0.05
            vu[ou] = not fidelite_photos.cache_par_un_mur(v.ici[:2], vers, murs)
        bon[i] = vu[ou]
    return uv[bon]


def moulures_sur_les_photos(piece: str, construites: list[dict], photos: list[Vue], murs: list, cote: int = 900) -> list[np.ndarray]:
    """Chaque moulure posée (hors corniche et plinthe) : le morceau de la photo où elle est, puis le même avec ses arêtes ; les deux photos
    qui la montrent le mieux."""
    sortes: dict[str, list[dict]] = {}
    for m in construites:
        if m["element"] == piece and not m["id"].startswith(("corniche__", "plinthe__")):
            sortes.setdefault("__".join(m["id"].split("__")[:2] + [m["id"].split("__")[2].split("_")[0]]), []).append(m)
    pages = []
    for nom, siennes in sortes.items():
        vus = [(float(np.linalg.norm(t[:, 1] - t[:, 0], axis=1).sum()), v, t) for v in photos for t in [sur_la_photo(v, siennes, murs)] if len(t)]
        for longueur, v, traits in sorted(vus, key=lambda e: -e[0])[:2]:
            if longueur < 60:
                continue
            x0, y0, x1, y1 = cadre_de(v.image, traits.reshape(-1, 2), 0.12)
            k = cote / max(x1 - x0, y1 - y0)
            avant = cv2.resize(v.image[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
            apres = avant.copy()
            for (xa, ya), (xb, yb) in ((traits - [x0, y0]) * k * 16).round().astype(int):
                cv2.line(apres, (int(xa), int(ya)), (int(xb), int(yb)), VERT, 1, cv2.LINE_AA, 4)
            page = cote_a_cote(avant, apres)
            pages += [titre(f"{nom}, {v.nom} : la photo, puis la moulure lue (vert)", page.shape[1]), page]
    return pages


def controle(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path) -> int:
    lecture = moulures_photos.completer(json.loads(moulures_json.read_text(encoding="utf-8")))
    mesures = {(piece, champ): dit[champ]["mesure"] for piece, dit in lecture["pieces"].items() for champ in ("plinthes", "corniche") if (dit.get(champ) or {}).get("mesure")}
    placees = {n: q for m in mesures.values() for n, q in m["appareils"].items()}  # (vues dans les deux : celle de la corniche)
    logement, cotes, _, photos, murs = _tout(logement_json, cameras_json, placees)
    sortie.mkdir(parents=True, exist_ok=True)
    defauts = moulures_photos.controler(lecture, logement)
    for d in defauts:
        print(f"DÉFAUT : {d}", flush=True)
    if defauts:
        return 1
    nouveau, _ = moulures_photos.appliquer(logement, lecture, journal=lambda s: print("   " + s, flush=True))
    pieces, angles = {p.id: p for p in Logement.model_validate(nouveau).pieces}, angles_des_pieces(logement)
    construites = plan_habille(Logement.model_validate(nouveau))["moulures"] if any(p.moulures for p in pieces.values()) else []
    for piece in lecture.get("pieces") or {}:
        p = pieces[piece]
        for nom, en_haut, profil in (("haut", True, p.corniche.profil if p.corniche else None),
                                     ("bas", False, p.plinthes.profil if p.plinthes and choix_plinthes(p) == "bois" else None)):
            if profil is None:
                continue
            mesure = mesures.get((piece, "corniche" if en_haut else "plinthes")) or {"appareils": {}, "murs": {}}
            points = profil_en_metres(profil, "corniche" if en_haut else "plinthe")[0]
            siennes = [Vue(v.nom, v.image, *mesure["appareils"].get(v.nom, (v.cam, v.roulis))) for v in photos.get(piece, [])]
            siens, coins = deplacer(cotes[piece], angles.get(piece, []), mesure["murs"])
            pages = []
            for v, a, _ in angles_vus(coins, siennes, murs, en_haut):
                if (page := coin_dessine(v, a, points, en_haut)) is not None:
                    pages += [titre(f"{v.nom} angle {a.rang}, {piece} : la photo, puis la moulure lue : sa coupe (rouge), ses aretes (vert)", page.shape[1]), page]
            for v, c, b in meilleures(siens, siennes, murs, en_haut):
                page = bande_dessinee(v, c, b, points, en_haut)
                pages += [titre(f"{v.nom} cote {c.rang}, {piece} : la photo, puis les aretes de la moulure lue (vert), et sa coupe", page.shape[1]), page]
            for i in range(0, len(pages), 4):  # (deux vues par image)
                ecrire_image(sortie / f"{piece}-{nom}-controle-{i // 4 + 1}.jpg", empiler(pages[i:i + 4]))
            if pages:
                print(f"{piece}-{nom}-controle-1 à {(len(pages) + 3) // 4}.jpg : {'corniche' if en_haut else 'plinthe'} de {profil.hauteur:.3f} × {profil.avancee:.3f} m", flush=True)
        if pages := moulures_sur_les_photos(piece, construites, photos.get(piece, []), murs):
            ecrire_image(sortie / f"{piece}-moulures-controle.jpg", empiler(pages))
            print(f"{piece}-moulures-controle.jpg : {len(pages) // 2} vue(s) de ses autres moulures", flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "controle":
        sys.exit(controle(*(Path(a) for a in sys.argv[2:])))
    if len(sys.argv) == 6 and sys.argv[1] == "mesurer":
        sys.exit(mesurer(*(Path(a) for a in sys.argv[2:])))
    if len(sys.argv) < 4 or sys.argv[1] in ("controle", "mesurer"):
        print(__doc__)
        sys.exit(2)
    preparer(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), set(sys.argv[4:]) or None)
