r"""LES MOULURES, à faire lire (26/12/2026) : Atelya déplie l'angle des murs et du plafond de chaque pièce, puis contrôle la lecture.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py <logement.json> <cameras-photos.json> <sortie> [sejour_1 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py mesurer <logement.json> <cameras-photos.json> <moulures.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_moulures.py controle <logement.json> <cameras-photos.json> <moulures.json> <sortie>

1re forme : pour chaque pièce où une photo a été prise (ou les seules pièces dites), jusqu'à cinq images : <pièce>-haut.jpg (l'angle du mur et
du plafond déplié, vu des meilleures photos), <pièce>-bas.jpg (le pied du mur), <pièce>-murs.jpg (les murs vus de face), <pièce>-plafond.jpg, et
<pièce>-luminaire.jpg (le plafond autour de chaque luminaire, de près : une rosace s'y verrait) et <pièce>-rosace.jpg (déroulée autour de son centre :
ses anneaux y sont des lignes droites, ses feuilles se comptent). <pièce>-haut-motifs.jpg : ce qui se répète le long de la moulure.
<pièce>-haut-angle-1.jpg … (et -bas-angle-1.jpg) : LA COUPE DE LA MOULURE, vue là où deux murs se rencontrent ; c'est l'image à lire en premier.
liste.json dit quoi lire et comment (moteur/moulures_photos.consigne).
2e forme, après la lecture, pour une moulure dont aucun angle ne montre la coupe : l'œil a dit la SUITE des traits, à peu près leur taille ; les photos
prises le long des murs donnent leur taille vraie (moteur/mesure_moulures.py). Une coupe lue dans un angle (« coupe » dans la lecture) est gardée telle quelle.
Écrit moulures-mesurees.json (la même lecture, chaque trait à sa taille) et, par profil, une image : la clarté relevée en travers de la moulure
sur chaque photo (bleu), celle que donne le profil mesuré (vert) : les deux doivent se suivre, creux pour creux. Une ligne bleue que le vert n'a
pas : il manque un trait à la lecture ; l'ajouter et recommencer. Les pièces à qui la lecture donne le même profil sont mesurées ensemble.
3e forme : la lecture dessinée sur les mêmes images, à REGARDER avant de s'en servir. <pièce>-haut-controle.jpg et <pièce>-bas-controle.jpg :
chaque arête du profil lu doit tomber sur une ligne de la photo ; à droite, sa coupe. <pièce>-moulures-controle.jpg : toutes les autres (rosace,
cadres, cimaise, pilastres…), telles qu'elles seront construites, leurs arêtes dessinées sur la photo
(décalées d'un bloc de quelques centimètres : l'appareil ; ce qui compte est leur forme, leur taille et leur nombre). Chaque bande est d'abord recalée sur le profil (de quelques dixièmes de degré, l'écart de la place de
l'appareil), et l'outil dit la hauteur et l'avancée qui tombent le mieux sur les lignes de TOUTES les bandes : les reprendre dans la lecture
si l'image le confirme, puis recommencer. Code de sortie 1 s'il y a un défaut.

L'angle DÉPLIÉ. Vue de l'appareil, une arête couchée le long d'un mur tombe toujours à la même hauteur de ce mur, d'un bout à l'autre :
redressée sur le plan du mur, puis sur celui du plafond, une corniche est une suite de lignes droites. La médiane le long du mur les donne
sans le grain de la photo, à deux ou trois millimètres près. L'orientation de l'appareil est approchée : ses lignes penchent ; chaque photo est donc
d'abord redressée sur elles, tous ses murs à la fois (moteur/redresser_appareil.py).

LA COUPE DANS L'ANGLE (26/12/2026). Le long d'un mur, deux profils différents peuvent donner presque la même photo : un bandeau haut suivi
d'une petite gorge, ou l'inverse (première mesure d'app-004 : le bandeau presque deux fois trop haut). Là où deux murs se rencontrent, la
moulure est coupée d'onglet : la ligne où ses deux moitiés se joignent EST sa coupe, posée dans un plan debout que l'on connaît, celui qui
partage l'angle. La photo est redressée sur ce plan : la coupe s'y lit directement, en centimètres, sur une seule photo (`coupe_dans_l_angle`).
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

from moteur import fidelite_photos, mesure_motifs, mesure_moulures, mesure_rosaces, moulures, moulures_photos  # noqa: E402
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
BANDES = 4  # par pièce, au plus : les murs les mieux vus
LARGEUR = 1150  # pixels : la longueur d'une bande
FINESSE = (240.0, 900.0)  # pixels par mètre d'une bande, au moins et au plus (deux fois ceux de la photo)
DEBOUT = 2.4  # une bande est étirée d'autant dans l'autre sens : ses arêtes sont couchées, c'est leur écart qui se lit
MEDIANE = 170  # pixels : la largeur de la bande du bout
VISIBLE_MIN = 0.5  # m : un morceau de mur plus court n'apprend rien
ROSACE_MIN = 0.25  # m : plus petit, c'est la coupelle du luminaire
ANGLES = {True: 3, False: 2}  # par pièce, au plus : les angles où la coupe de la corniche (de la plinthe) se voit le mieux
COUPE = {True: ((-0.10, 0.30), (-0.16, 0.38)), False: ((-0.08, 0.16), (-0.36, 0.12))}  # m : ce qu'elle montre : du mur vers la pièce, de haut en bas
COUPE_FINE = 2200.0  # pixels par mètre d'une coupe
COUPE_MIN, COTE_MIN = 70.0, 0.10  # pixels de la photo par mètre, dans le sens où elle voit le moins bien ; m : un ressaut plus court n'a pas de coupe à lui
ROUGE, JAUNE, VERT, GRIS = (40, 40, 230), (0, 200, 255), (60, 170, 40), (90, 90, 90)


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
    """Un côté du sol d'une pièce : a → b, u le long, g vers la pièce ; sol et plafond."""

    def __init__(self, piece: str, rang: int, a, b, pied: float, hsp: float):
        self.piece, self.rang, self.pied, self.hsp = piece, rang, pied, hsp
        self.a, self.b = np.array(a, float), np.array(b, float)
        self.longueur = float(np.linalg.norm(self.b - self.a))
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
    """Les côtés de chaque pièce, là où la maquette met ses murs."""
    log = logement_construit(Logement.model_validate(logement))
    sols = {b.element: b for b in calculer_briques(log) if b.id == f"sol__{b.element}"}
    return {p: [Cote(p, i, a, b, s.z_bas, log.hauteur_sous_plafond) for i, (a, b) in enumerate(zip(s.contour, s.contour[1:] + s.contour[:1]))
                if np.hypot(b[0] - a[0], b[1] - a[1]) >= VISIBLE_MIN] for p, s in sols.items()}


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


def tourner(v: Vue, cote: Cote, t, en_haut: bool, angle) -> np.ndarray:
    """La place t de l'angle déplié, vue `angle` radians plus loin vers le plafond (ou vers le sol) : ce que change un appareil mal incliné."""
    signe, d = (1.0 if en_haut else -1.0), float((v.ici[:2] - cote.a) @ cote.g)
    haut = cote.hsp - v.ici[2] if en_haut else v.ici[2] - cote.pied
    t = signe * np.asarray(t, float)
    pris = np.tan(np.where(t <= 0, np.arctan2(haut + t, d), np.arctan2(haut, d - np.minimum(t, 0.9 * d))) + angle)
    return signe * np.where(d * pris <= haut, d * pris - haut, d - haut / np.maximum(pris, 1e-6))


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


def deplier(v: Vue, cote: Cote, b: dict, en_haut: bool, angle: float = 0.0) -> tuple[np.ndarray, float]:
    """(l'angle déplié le long de ce morceau de mur, ses pixels par mètre de haut en bas) ; `angle` : voir Bande.caler."""
    large = float(np.clip(2 * b["finesse"], *FINESSE))
    k = large * DEBOUT
    dessus, dessous = HAUT if en_haut else BAS
    s = np.arange(int((b["s1"] - b["s0"]) * large)) / large + b["s0"]
    t = dessus - (np.arange(int((dessus + dessous) * k)) + 0.5) / k
    if (v.cam[3] - np.degrees(np.arctan2(*cote.u[::-1])) + 360) % 360 > 180:  # (dans le sens où l'appareil le voit)
        s = s[::-1]
    return v.prendre(cote.de_l_angle(s[None, :], tourner(v, cote, t[:, None], en_haut, angle), en_haut)), k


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
    """La bande et sa règle : les centimètres depuis l'angle, des deux côtés."""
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
            texte = "ANGLE" if cm == 0 else f"{noms[0] if cm > 0 else noms[1]} {abs(cm)}"
            for x in (2, marge + w + 16):
                cv2.putText(toile, texte, (x, min(h - 3, max(9, y + 4))), cv2.FONT_HERSHEY_SIMPLEX, 0.32, ROUGE if cm == 0 else (0, 0, 0), 1, cv2.LINE_AA)
    y = int(round(dessus * k))
    cv2.line(toile, (marge, y), (marge + 24, y), ROUGE, 1)
    cv2.line(toile, (marge + w - 24, y), (marge + w, y), ROUGE, 1)
    return toile


def titre(texte: str, largeur: int) -> np.ndarray:
    bandeau = np.full((24, largeur, 3), 225, np.uint8)
    cv2.putText(bandeau, texte.encode("ascii", "ignore").decode(), (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 1, cv2.LINE_AA)
    return bandeau


def empiler(images: list[np.ndarray]) -> np.ndarray:
    large = max(i.shape[1] for i in images)
    return np.vstack([cv2.copyMakeBorder(i, 0, 6, 0, large - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in images])


def meilleures(piece: str, cotes: list[Cote], photos: list[Vue], murs: list, en_haut: bool, combien: int = BANDES) -> list[tuple[Vue, Cote, dict]]:
    """Les (photo, côté, morceau) les mieux vus d'une pièce : deux photos au plus d'un même côté."""
    toutes = sorted(((v, c, b) for v in photos for c in cotes for b in [bandes_vues(v, c, murs, en_haut)] if b), key=lambda q: -q[2]["note"])
    choisies, par_cote = [], {}
    for v, c, b in toutes:
        if par_cote.get(c.rang, 0) < 2 and len(choisies) < combien:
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


def coupe_dans_l_angle(v: Vue, a: Angle, en_haut: bool) -> np.ndarray:
    """La photo redressée sur le plan qui partage l'angle : de gauche à droite, du mur vers la pièce ; de haut en bas, comme elle est."""
    (x0, x1), (y0, y1) = COUPE[en_haut]
    x, y = (np.arange(int(round((q - p) * COUPE_FINE))) / COUPE_FINE + p for p, q in ((x0, x1), (y0, y1)))
    return v.prendre(a.point(x[None, :], y[:, None], en_haut))


def pousser(vue: np.ndarray, force: float = 4.0) -> np.ndarray:
    """Le relief d'un plâtre blanc, au contraste renforcé morceau par morceau."""
    lab = cv2.cvtColor(vue, cv2.COLOR_BGR2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=force, tileGridSize=(4, 4)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def quadriller(vue: np.ndarray, en_haut: bool) -> np.ndarray:
    """La coupe et ses deux règles, en centimètres : l'écart au mur (en bas), la hauteur sous le plafond ou au-dessus du sol (à gauche)."""
    (x0, x1), (y0, y1) = COUPE[en_haut]
    h, w = vue.shape[:2]
    toile = np.full((h + 34, w + 52, 3), 255, np.uint8)
    toile[:h, 52:] = vue
    for cm in range(-40, 41):
        x, y = 52 + int(round((cm / 100 - x0) * COUPE_FINE)), int(round((cm / 100 - y0) * COUPE_FINE))
        long, teinte = (12 if cm % 5 == 0 else 6), (ROUGE if cm == 0 else (0, 0, 0))
        if 52 <= x < w + 52:
            cv2.line(toile, (x, h), (x, h + long), teinte, 1)
            if cm % 5 == 0:
                cv2.putText(toile, str(cm), (x - 8, h + 26), cv2.FONT_HERSHEY_SIMPLEX, 0.45, teinte, 1, cv2.LINE_AA)
        if 0 <= y < h:
            cv2.line(toile, (52 - long, y), (51, y), teinte, 1)
            if cm % 5 == 0:
                cv2.putText(toile, str(cm if en_haut else -cm), (6, y + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.45, teinte, 1, cv2.LINE_AA)
    # un petit point tous les 5 cm : de quoi compter au milieu de l'image sans la couvrir
    for cx in range(-10, 35, 5):
        for cy in range(-35, 40, 5):
            x, y = 52 + int(round((cx / 100 - x0) * COUPE_FINE)), int(round((cy / 100 - y0) * COUPE_FINE))
            if 52 <= x < w + 52 and 0 <= y < h:
                cv2.circle(toile, (x, y), 2, ROUGE if cx == 0 and cy == 0 else JAUNE, -1, cv2.LINE_AA)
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


def _tout(logement_json: Path, cameras_json: Path):
    """(logement, {pièce : côtés}, {pièce : contour}, {pièce : ses photos}, murs)."""
    logement, fiche = (json.loads(f.read_text(encoding="utf-8")) for f in (logement_json, cameras_json))
    cotes = cotes_des_pieces(logement)
    contours = {p["id"]: [tuple(c) for c in p["contour"]] for p in logement["pieces"]}
    photos: dict[str, list[Vue]] = {}
    murs = fidelite_photos._murs_et_trous(logement)
    for v, d in vues(fiche, cameras_json.parent).values():
        siennes = pieces_de(d, v.cam, cotes, contours)
        redresser_la_vue(v, [c for p in siennes for c in cotes[p]], murs)
        for p in siennes:
            photos.setdefault(p, []).append(v)
    return logement, cotes, contours, photos, murs


def preparer(logement_json: Path, cameras_json: Path, sortie: Path, seulement: set[str] | None = None) -> list[dict]:
    logement, cotes, contours, photos, murs = _tout(logement_json, cameras_json)
    sortie.mkdir(parents=True, exist_ok=True)
    angles = angles_des_pieces(logement)
    hsp, liste = float(logement.get("hauteur_sous_plafond", 2.5)), []
    for piece, siennes in photos.items():
        if seulement is not None and piece not in seulement:
            continue
        images, repetes = [], []
        for nom, en_haut in (("haut", True), ("bas", False)):
            for i, (v, a, fin) in enumerate(angles_vus(angles.get(piece, []), siennes, murs, en_haut), start=1):
                vue = coupe_dans_l_angle(v, a, en_haut)
                page = np.hstack([quadriller(vue, en_haut), quadriller(pousser(vue), en_haut)])
                images.append(f"{piece}-{nom}-angle-{i}.jpg")
                ecrire_image(sortie / images[-1], np.vstack([titre(
                    f"{piece} angle {a.rang} en ({a.coin[0]:.2f}, {a.coin[1]:.2f}), {'saillant' if a.saillant else 'rentrant'}, {v.nom} ; un pixel de la photo = "
                    f"{1000 / fin:.1f} mm ; cm : du mur vers la piece (a droite), {'sous le plafond' if en_haut else 'au-dessus du sol'}", page.shape[1]), page]))
            bandes, trouves, vus = [], {}, {}
            for v, c, b in meilleures(piece, cotes[piece], siennes, murs, en_haut, BANDES if en_haut else 2):
                vue, k = deplier(v, c, b, en_haut)
                ou = f"{v.nom} cote {c.rang}"
                vus[ou] = (vue, k)
                trouves[ou] = [m for m in mesure_motifs.motifs(cv2.cvtColor(vue, cv2.COLOR_BGR2GRAY), k / DEBOUT, k, (HAUT if en_haut else BAS)[0])
                               if en_haut or m.bas > 0]  # (les lames du parquet et les carreaux se répètent aussi)
                m = mediane(vue)
                page = regle(np.hstack([vue, m, renforcer(m, k)]), k, (HAUT if en_haut else BAS)[0], en_haut)
                bandes += [titre(f"{piece} cote {c.rang}, {v.nom}, de {b['s0']:.2f} a {b['s1']:.2f} m ; un pixel de la photo = {1000 / b['finesse']:.1f} mm",
                                 page.shape[1]), page]
            if bandes:
                images.append(f"{piece}-{nom}.jpg")
                ecrire_image(sortie / images[-1], empiler(bandes))
            motifs = mesure_motifs.reunir(trouves)
            if motifs:
                images.append(f"{piece}-{nom}-motifs.jpg")
                ecrire_image(sortie / images[-1], empiler(montrer_motifs(motifs, vus, (HAUT if en_haut else BAS)[0])))
                repetes += [{"moulure": "corniche" if en_haut else "plinthe", "de": round(m.bas, 3), "a": round(m.haut, 3), "pas": round(m.pas, 4),
                             "part": round(m.part, 2), "vu": m.vus, "dessin": mesure_motifs.dessin(m)} for m in motifs]
        deroulee, rosace = rosace_deroulee(piece, logement, hsp, siennes)
        for nom, faces in (("murs", murs_de_face(cotes[piece], siennes, murs)), ("plafond", plafond_de_face(contours[piece], hsp, siennes)),
                           ("luminaire", autour_des_luminaires(piece, logement, hsp, siennes)), ("rosace", deroulee)):
            if faces:
                images.append(f"{piece}-{nom}.jpg")
                ecrire_image(sortie / images[-1], empiler(faces))
        liste.append({"piece": piece, "photos": [v.nom for v in siennes], "images": images, **({"motifs": repetes} if repetes else {}),
                      **({"rosace": rosace} if rosace else {})})
        print(f"{piece} : {len(siennes)} photo(s), {', '.join(images) or 'rien à lire'}", flush=True)
        for m in repetes:
            print(f"   {m['moulure']} : un motif tous les {1000 * m['pas']:.0f} mm, de {100 * m['de']:+.1f} à {100 * m['a']:+.1f} cm de l'angle, {', '.join(m['vu'])}", flush=True)
    (sortie / "liste.json").write_text(json.dumps({"format": moulures_photos.FORMAT, "consigne": moulures_photos.consigne(), "a_lire": liste},
                                                  ensure_ascii=False, indent=1), encoding="utf-8")
    return liste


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


CALAGE_MAX = np.radians(1.3)  # un appareil bien posé n'est jamais plus mal incliné que cela
PRES = 0.004  # m : une arête tombe sur une ligne de la photo à moins de ça


def _seules(places: np.ndarray) -> np.ndarray:
    """Le poids de chaque ligne : la place qu'elle a autour d'elle, de 3 à 30 mm."""
    q = np.sort(places)
    ecarts = np.diff(np.concatenate([[q[0] - 0.03], q, [q[-1] + 0.03]]))
    return np.clip(np.minimum(ecarts[:-1], ecarts[1:]), 0.003, 0.03)[np.argsort(np.argsort(places))]


class Bande:
    """Une bande dépliée et ses lignes : la force du changement de clarté à chaque hauteur, de 0 (rien) à 1."""

    def __init__(self, v: Vue, cote: Cote, b: dict, en_haut: bool):
        self.v, self.cote, self.b, self.en_haut = v, cote, b, en_haut
        vue, self.k = deplier(v, cote, b, en_haut)
        self.dessus = (HAUT if en_haut else BAS)[0]
        clair = cv2.cvtColor(mediane(vue)[:, :1], cv2.COLOR_BGR2GRAY).astype(np.float32)[:, 0]
        self.t = self.dessus - (np.arange(len(clair)) + 0.5) / self.k
        ecart = np.abs(np.gradient(cv2.GaussianBlur(clair[:, None], (1, 0), 0.0015 * self.k, sigmaY=0.0015 * self.k)[:, 0]))
        autour = (self.t < 0.20) & (self.t > -0.25) if en_haut else (self.t > -0.06) & (self.t < 0.22)
        self.force = np.clip(ecart / max(1e-3, float(np.percentile(ecart[autour], 96))), 0, 1)
        # le plus fort à moins de PRES : une arête n'a pas à tomber au pixel près
        n = max(1, int(PRES * self.k))
        self.pres = np.array([self.force[max(0, i - n):i + n + 1].max() for i in range(len(clair))])
        pics = [i for i in range(1, len(clair) - 1) if self.force[i] > 0.45 and self.force[i] >= self.force[max(0, i - n):i + n + 1].max()]
        self.pics = self.t[pics]

    def vues(self, points: list[tuple[float, float]], hauteur: float) -> np.ndarray:
        """Où tombent les arêtes de ce profil, celles que l'appareil voit."""
        c, places = self.cote, []
        for x, a in aretes(points):
            t = sur_l_angle_deplie(self.v, c, a, c.hsp - hauteur + x if self.en_haut else c.pied + hauteur - x, self.en_haut)
            places.append(t if self.en_haut else -t)
        vues, vu = [], -1e9
        for t in places:
            if t > vu + 1e-6:  # (une arête cachée derrière la précédente ne se voit pas)
                vues.append(t)
                vu = t
        return np.array(vues) if self.en_haut else -np.array(vues)

    def caler(self, places: np.ndarray) -> tuple[float, float]:
        """(l'accord, l'angle dont il faut tourner l'appareil pour que ces arêtes tombent au mieux sur les lignes). L'accord, de 0 à 1 : ces
        arêtes tombent-elles sur des lignes, et les lignes de la moulure (et juste autour) sont-elles des arêtes ? Une ligne seule compte plus
        que chacune de celles qui se touchent."""
        angles = np.linspace(-CALAGE_MAX, CALAGE_MAX, 105)
        q = tourner(self.v, self.cote, places[None, :], self.en_haut, angles[:, None])
        i = np.clip(np.round((self.dessus - q) * self.k - 0.5).astype(int), 0, len(self.t) - 1)
        note = 0.6 * (self.pres[i] * _seules(places)).sum(1) / _seules(places).sum()
        if len(self.pics):
            autour = (self.pics > q.min(1)[:, None] - 0.03) & (self.pics < q.max(1)[:, None] + 0.03)
            dites = np.abs(q[:, :, None] - self.pics).min(1) < 1.5 * PRES
            poids = autour * _seules(self.pics)
            note = note + 0.4 * (dites * poids).sum(1) / np.maximum(poids.sum(1), 1e-9)
        note = note - 0.10 * (angles / CALAGE_MAX) ** 2  # (à égalité, l'appareil comme il est)
        return float(note.max()), float(angles[note.argmax()])


def meilleures_mesures(bandes: list[Bande], profil, sorte: str) -> tuple[float, float, float, float]:
    """(l'accord moyen de ce profil avec toutes les bandes ; la hauteur et l'avancée qui en ont le plus, cet accord)."""
    def note(h: float, a: float) -> float:
        points = profil_en_metres(profil.model_copy(update={"hauteur": h, "avancee": a}), sorte)[0]
        loin = abs(np.log(h / profil.hauteur)) + 0.6 * abs(np.log(a / profil.avancee))  # (à égalité, ce que l'œil a lu)
        return float(np.mean([b.caler(b.vues(points, h))[0] for b in bandes])) - 0.05 * loin

    depart = note(profil.hauteur, profil.avancee)
    h, a, mieux = profil.hauteur, profil.avancee, depart
    for ecarts in (np.linspace(0.76, 1.24, 9), np.linspace(0.95, 1.05, 5)):
        essais = {(h * i, a * j): note(h * i, a * j) for i in ecarts for j in (1 + (ecarts - 1) * 1.6)}
        q = max(essais, key=essais.get)
        if essais[q] > mieux:
            (h, a), mieux = q, essais[q]
    return depart, h, a, mieux


RELEVE = (0.46, 0.46)  # m : ce qu'une courbe de clarté couvre du mur et du plafond (ou du sol)
MESUREES = 6  # courbes par pièce, au plus
EXPLIQUEE_MIN = 0.5  # la taille mesurée le long des murs n'est gardée que si elle explique au moins la moitié de la clarté


def relever(v: Vue, cote: Cote, b: dict, en_haut: bool) -> mesure_moulures.Courbe:
    """La clarté en travers de la moulure, le long de ce morceau de mur : la bande redressée, rangée par rangée."""
    t = np.arange(-RELEVE[0], RELEVE[1], 0.001)
    s = np.linspace(b["s0"], b["s1"], 400)[None, :]
    signe = 1.0 if en_haut else -1.0
    rang = _rang(v.prendre(cote.de_l_angle(s, signe * t[:, None], en_haut)))
    bon = np.isfinite(rang)
    # le morceau d'un seul tenant autour de l'angle
    i = len(t) // 2
    de, jusqu = i, i
    while de > 0 and bon[de - 1]:
        de -= 1
    while jusqu < len(t) and bon[jusqu]:
        jusqu += 1
    distance = float((v.ici[:2] - cote.a) @ cote.g)
    haut = float(cote.hsp - v.ici[2] if en_haut else v.ici[2] - cote.pied)
    return mesure_moulures.Courbe(t[de:jusqu], rang[de:jusqu], distance, haut, grain=1 / b["finesse"], nom=f"{cote.piece} cote {cote.rang} {v.nom}")


def dessiner_courbes(m: mesure_moulures.Mesure, courbes: list[mesure_moulures.Courbe], fenetre: tuple[float, float], motifs: list[int], h: int = 420) -> np.ndarray:
    """Pour chaque photo, la clarté relevée (bleu) et celle que donne le profil mesuré (vert), de bas en haut ; à gauche, sa coupe."""
    points, bornes = moulures.profil_brut(m.traits), moulures.bornes_brutes(m.traits)
    p, voit = mesure_moulures.tranches(points, fenetre, motifs=[bornes[i] for i in motifs])
    k = 0.80 * h / max(m.hauteur, m.avancee, 0.05)
    coupe = np.full((h, h, 3), 255, np.uint8)
    q = np.array([[30 + a * k, 30 + (points[-1][0] - x) * k] for x, a in points] + [[30, 30]])
    cv2.fillPoly(coupe, [q.astype(np.int32)], (205, 200, 190))
    cv2.polylines(coupe, [q[:-1].astype(np.int32)], False, (40, 40, 40), 2, cv2.LINE_AA)
    for cm in range(1, 40):
        d = int(30 + cm * k / 100)
        cv2.line(coupe, (22, d), (30, d), ROUGE, 1)
        cv2.line(coupe, (d, 22), (d, 30), ROUGE, 1)
    cv2.putText(coupe, f"{100 * m.hauteur:.1f} x {100 * m.avancee:.1f} cm", (h // 2 - 40, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    pages = [coupe]
    for c in courbes:
        _, note, biais, traces = mesure_moulures.expliquer(p, voit, c, fenetre, toutes=True)
        page = np.full((h, 330, 3), 255, np.uint8)
        if traces is not None:
            z, calcule = traces
            bas, haut = float(z.min()), float(z.max())
            y = np.linspace(h - 16, 34, len(z))
            for courbe, teinte in ((z, (170, 80, 0)), (np.clip(calcule, bas - 4, haut + 4), VERT)):
                x = 16 + (courbe - bas) / max(1e-3, haut - bas) * 296
                cv2.polylines(page, [np.stack([x, y], 1).astype(np.int32)], False, teinte, 2, cv2.LINE_AA)
        cv2.putText(page, f"{c.nom[-26:]}", (6, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(page, f"expliquee {100 * note:.0f} %, biais {np.degrees(biais):+.1f}", (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 0, 0), 1, cv2.LINE_AA)
        pages.append(page)
    return np.hstack(pages)


def place_libre(dit: dict, hauteur: float, en_haut: bool, hsp: float) -> float:
    """Jusqu'où regarder le mur autour d'une corniche ou d'une plinthe : pas au-delà de la moulure suivante (le bas d'un cadre, une cimaise)."""
    autres = []
    for m in dit.get("moulures") or []:
        if m["sorte"] in ("cadres", "cimaise", "lambris"):
            bas = float(m.get("bas", 0.0))
            haut = float(m.get("haut", bas + (m.get("profil") or {}).get("hauteur", 0.05)))
            autres.append(hsp - haut if en_haut else bas)
    return min((a - 0.015 for a in autres if a > hauteur), default=9.0)


def mesurer(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path, processus: int = 4) -> int:
    """Reprend la lecture et donne à chaque trait des corniches et des plinthes la taille que mesurent les photos. Les pièces à qui la lecture
    donne le même profil sont mesurées ensemble. Écrit moulures-mesurees.json, et une image des courbes par profil."""
    logement, cotes, _, photos, murs = _tout(logement_json, cameras_json)
    lecture = json.loads(moulures_json.read_text(encoding="utf-8"))
    sortie.mkdir(parents=True, exist_ok=True)
    if defauts := moulures_photos.controler(lecture, logement):
        print("\n".join(f"DÉFAUT : {d}" for d in defauts), flush=True)
        return 1
    lots: dict[str, list[tuple[str, dict]]] = {}
    dans_un_angle: dict[int, list[str]] = {}  # les profils dont la forme est lue dans un angle : seule leur taille se mesure
    for piece, dit in lecture["pieces"].items():
        for champ in ("corniche", "plinthes"):
            q = (dit.get(champ) or {}).get("profil") or {}
            if q.get("traits"):
                lots.setdefault(champ + json.dumps(q, sort_keys=True), []).append((piece, q))
                dans_un_angle.update({id(q): dit[champ]["coupe"]} if dit[champ].get("coupe") else {})
    for rang, (cle, siens) in enumerate(lots.items(), start=1):
        en_haut, lu = cle.startswith("corniche"), siens[0][1]
        coupe = sorted({c for _, q in siens for c in dans_un_angle.get(id(q), [])})
        courbes = []
        for piece, _ in siens:
            for v, c, b in meilleures(piece, cotes[piece], photos.get(piece, []), murs, en_haut, MESUREES):
                courbe = relever(v, c, b, en_haut)
                if len(courbe.t) > 200:
                    courbes.append(courbe)
        nom = f"{'corniche' if en_haut else 'plinthe'}-{'-'.join(p for p, _ in siens)}"
        if not courbes:
            print(f"{nom} : aucune photo ne la montre assez", flush=True)
            continue
        # une plinthe se dit du mur (en haut) au sol : c'est déjà une corniche à l'envers
        au_plus = min(place_libre(lecture["pieces"][piece], lu["hauteur"], en_haut, float(logement.get("hauteur_sous_plafond", 2.5))) for piece, _ in siens)
        traits, motifs = [(t["forme"], t["long"], t.get("avance", 0.0)) for t in lu["traits"]], tuple(i for i, t in enumerate(lu["traits"]) if t.get("motif"))
        if coupe:
            print(f"{nom} : forme lue dans un angle ({', '.join(coupe)}), gardée ; seule sa taille est mesurée le long des murs", flush=True)
            m = mesure_moulures.mesurer_la_taille(traits, lu["hauteur"], lu["avancee"], courbes, motifs, au_plus)
        else:
            m = mesure_moulures.mesurer(traits, lu["hauteur"], lu["avancee"], courbes, processus=processus, motifs=motifs, au_plus=au_plus)
        print(f"{nom} : {len(courbes)} courbe(s), expliquées à {100 * m.note:.0f} % ({100 * m.depart:.0f} % avec les tailles lues à l'œil) ; "
              f"{100 * m.hauteur:.1f} × {100 * m.avancee:.1f} cm (lu : {100 * lu['hauteur']:.1f} × {100 * lu['avancee']:.1f})", flush=True)
        for t, (forme, long, avance) in zip(lu["traits"], m.traits):
            print(f"      {forme:8s} {1000 * long:6.1f} mm le long, {1000 * avance:6.1f} mm d'avance", flush=True)
        for c, note, biais in m.par_courbe:
            print(f"      {c} : expliquée à {100 * note:.0f} %, appareil {biais:+.1f} degré", flush=True)
        ecrire_image(sortie / f"mesure-{rang}-{nom}.jpg", dessiner_courbes(m, courbes, mesure_moulures.fenetre(lu["hauteur"], lu["avancee"], au_plus),
                                                                           [i for i, t in enumerate(lu["traits"]) if t.get("motif")]))
        np.savez(sortie / f"mesure-{rang}-{nom}.npz", noms=[c.nom for c in courbes], camera=[(c.distance, c.hauteur, c.grain) for c in courbes],
                 **{f"t{i}": c.t for i, c in enumerate(courbes)}, **{f"clarte{i}": c.clarte for i, c in enumerate(courbes)})
        if coupe and m.note < EXPLIQUEE_MIN:
            print(f"      {nom} : trop peu expliquée (des meubles, un tissu devant), la taille lue dans l'angle est gardée", flush=True)
            continue
        for _, q in siens:
            q["hauteur"], q["avancee"] = round(m.hauteur, 4), round(m.avancee, 4)
            for t, (_, long, avance) in zip(q["traits"], m.traits):
                t["long"], t["avance"] = round(1000 * long, 1), round(1000 * avance, 1)
    (sortie / "moulures-mesurees.json").write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def fil_de_fer(v: Vue, a: Angle, points: list[tuple[float, float]], en_haut: bool, long: float = 0.30) -> list[np.ndarray]:
    """Les lignes que fait la moulure lue sur la photo redressée dans l'angle, [(du mur vers la pièce, de haut en bas)] en mètres : sa coupe d'abord,
    puis chaque arête le long des deux murs, celles que l'appareil voit."""
    h, z0, sens = points[-1][0], a.hsp if en_haut else a.pied, 1.0 if en_haut else -1.0
    lignes = [np.array([[e, sens * (h - x)] for x, e in points])]
    n = np.array([-a.pas[1], a.pas[0]])  # (le plan de la coupe est celui où n est nul)
    haut = sens * (z0 - v.ici[2])
    s = np.linspace(0.0, long, 13)
    for g, u in ((a.g1, -np.array([a.g1[1], -a.g1[0]])), (a.g2, np.array([a.g2[1], -a.g2[0]]))):
        d = float((v.ici[:2] - a.coin) @ g)
        if d < 0.15:
            continue
        vu = -9.0
        for x, e in aretes(points):
            regard = np.arctan2(haut - (h - x), d - e)
            if regard < vu + 1e-6:  # (cachée derrière la précédente)
                continue
            vu = regard
            q = np.column_stack([a.coin + a.pas * e + u * s[:, None], np.full(len(s), z0 - sens * (h - x))]) - v.ici
            k = (n @ (a.coin - v.ici[:2])) / (q[:, :2] @ n)
            q = v.ici + q * np.where(k > 0, k, np.nan)[:, None]
            q = np.column_stack([(q[:, :2] - a.coin) @ a.pas / (a.pas @ a.pas), z0 - q[:, 2]])
            lignes.append(q[np.isfinite(q).all(1)])
    return lignes


GLISSE = 0.13  # m : un appareil mal placé décale la coupe d'un bloc, d'autant au plus


def poser_la_coupe(vue: np.ndarray, lignes: list[np.ndarray], en_haut: bool, k: float = 700.0) -> tuple[np.ndarray, float]:
    """(de combien décaler ces lignes, en mètres, pour qu'elles tombent sur celles de la photo redressée ; l'accord : la netteté de la photo sous
    elles, 1 = celle de son voisinage)."""
    (x0, x1), (y0, y1) = COUPE[en_haut]
    clair = cv2.cvtColor(vue, cv2.COLOR_BGR2GRAY).astype(np.float32)
    dedans = cv2.erode((~(vue == np.array(GRIS)).all(-1)).astype(np.uint8), np.ones((9, 9), np.uint8))
    taille = (int((x1 - x0) * k), int((y1 - y0) * k))
    clair, dedans = cv2.resize(clair, taille, interpolation=cv2.INTER_AREA), cv2.resize(dedans, taille, interpolation=cv2.INTER_NEAREST)
    clair = cv2.GaussianBlur(clair, (0, 0), 0.0015 * k)
    force = np.hypot(cv2.Sobel(clair, cv2.CV_32F, 1, 0), cv2.Sobel(clair, cv2.CV_32F, 0, 1)) * dedans
    force = np.minimum(force / (cv2.GaussianBlur(force, (0, 0), 0.05 * k) + 0.15 * float(force.mean()) + 1e-6), 4.0)
    force = cv2.GaussianBlur(force, (0, 0), 0.0012 * k)
    masque = np.zeros((taille[1], taille[0]), np.uint8)
    for q in lignes:
        cv2.polylines(masque, [np.round((q - [x0, y0]) * k * 8).astype(np.int32)], False, 1, 1, cv2.LINE_8, 3)
    m = int(GLISSE * k)
    accord = cv2.matchTemplate(cv2.copyMakeBorder(force, m, m, m, m, cv2.BORDER_CONSTANT, value=0.0), masque.astype(np.float32), cv2.TM_CCORR) / max(1, int(masque.sum()))
    y, x = np.mgrid[-m:m + 1, -m:m + 1]
    y, x = np.unravel_index(int((accord - 0.15 * (x * x + y * y) / (m * m)).argmax()), accord.shape)
    return np.array([x - m, y - m]) / k, float(accord[y, x])


def dessiner_la_coupe(vue: np.ndarray, lignes: list[np.ndarray], decale: np.ndarray, en_haut: bool) -> np.ndarray:
    """La photo redressée et ses règles, la moulure lue dessinée dessus : sa coupe en rouge, ses arêtes en vert."""
    (x0, _), (y0, _) = COUPE[en_haut]
    page = vue.copy()
    for q, teinte in [*((q, VERT) for q in lignes[1:]), (lignes[0], ROUGE)]:
        cv2.polylines(page, [np.round((q + decale - [x0, y0]) * COUPE_FINE * 8).astype(np.int32)], False, teinte, 1, cv2.LINE_AA, 3)
    return quadriller(page, en_haut)


def dessiner(vue: np.ndarray, k: float, dessus: float, places: list[float], points: list[tuple[float, float]], en_haut: bool) -> np.ndarray:
    """Les arêtes vues du profil lu, sur la bande ; à côté, sa coupe à la même échelle."""
    vue = vue.copy()
    for t in places:
        y = int(round((dessus - t) * k))
        cv2.line(vue, (0, y), (vue.shape[1], y), VERT, 1)
    coupe = np.full((vue.shape[0], 230, 3), 255, np.uint8)
    angle = int(round(dessus * k))
    h = points[-1][0]
    q = [(10 + int(a * k), angle + int((h - x) * k)) if en_haut else (10 + int(a * k), angle - int((h - x) * k)) for x, a in points]
    cv2.fillPoly(coupe, [np.array([*q, (10, angle)], np.int32)], (205, 200, 190))
    cv2.polylines(coupe, [np.array(q, np.int32)], False, (40, 40, 40), 1, cv2.LINE_AA)
    cv2.line(coupe, (10, 0), (10, coupe.shape[0]), (150, 150, 150), 1)
    cv2.line(coupe, (0, angle), (230, angle), (150, 150, 150), 1)
    return np.hstack([vue, coupe])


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
    logement, cotes, contours, photos, murs = _tout(logement_json, cameras_json)
    lecture = json.loads(moulures_json.read_text(encoding="utf-8"))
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
            sorte = "corniche" if en_haut else "plinthe"
            points, dessus = profil_en_metres(profil, sorte)[0], (HAUT if en_haut else BAS)[0]
            vues_ = [Bande(v, c, b, en_haut) for v, c, b in meilleures(piece, cotes[piece], photos.get(piece, []), murs, en_haut)]
            bandes = []
            for b in vues_:
                accord, angle = b.caler(b.vues(points, profil.hauteur))
                vue, k = deplier(b.v, b.cote, b.b, en_haut, angle)
                m = mediane(vue)
                bout = np.hstack([vue[:, -420:], m, renforcer(m, k)])
                page = regle(np.hstack([bout, dessiner(bout, k, dessus, b.vues(points, profil.hauteur), points, en_haut)]), k, dessus, en_haut)
                bandes += [titre(f"{piece} cote {b.cote.rang}, {b.v.nom} ; recalee de {np.degrees(angle):+.2f} degre, accord {accord:.2f} ; "
                                 "a droite, les aretes du profil lu (vert) et sa coupe", page.shape[1]), page]
            for i, (v, a, _) in enumerate(angles_vus(angles.get(piece, []), photos.get(piece, []), murs, en_haut), start=1):
                vue, lignes = coupe_dans_l_angle(v, a, en_haut), fil_de_fer(v, a, points, en_haut)
                decale, accord = poser_la_coupe(vue, lignes, en_haut)
                page = np.hstack([quadriller(pousser(vue), en_haut), dessiner_la_coupe(pousser(vue), lignes, decale, en_haut)])
                ecrire_image(sortie / f"{piece}-{nom}-angle-{i}-controle.jpg", np.vstack([titre(
                    f"{piece} angle {a.rang}, {v.nom} ; coupe lue (rouge) et ses aretes (vert), decalees de {100 * decale[0]:+.1f} et {100 * decale[1]:+.1f} cm ; "
                    f"accord {accord:.2f}", page.shape[1]), page]))
                print(f"{piece}-{nom}-angle-{i}-controle.jpg : {sorte}, accord {accord:.2f}", flush=True)
            if bandes:
                ecrire_image(sortie / f"{piece}-{nom}-controle.jpg", empiler(bandes))
                accord, h, a, mieux = meilleures_mesures(vues_, profil, sorte)
                print(f"{piece}-{nom}-controle.jpg : {sorte} de {profil.hauteur:.3f} × {profil.avancee:.3f} m, accord {accord:.2f}"
                      + (f" ; {h:.3f} × {a:.3f} m tombe mieux sur les lignes ({mieux:.2f})" if mieux > accord + 0.02 else " ; rien ne tombe mieux"), flush=True)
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
