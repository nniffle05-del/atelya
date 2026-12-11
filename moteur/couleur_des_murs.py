"""LA COULEUR DES MURS PEINTS RÉGLÉE À L'IMAGE (11/12/2026).

Pourquoi : un mur de couleur sortait plus clair et plus délavé dans la maquette que sur la photo. Mesuré sur la référence n58 :
le mur rouge brique de la salle d'eau d'app-001 vaut (180, 82, 67) sur la photo et (226, 164, 151), rose saumon, dans la
maquette ; le bleu canard d'app-005 (48, 79, 100) sort (76, 113, 130). Trois causes s'ajoutent :
1. la peinture est calculée « par rapport au blanc » de la photo (moteur/murs_photos.albedo) : quand ce blanc est à l'ombre
   (180 sur 255 dans cette salle d'eau), le mur est posé presque deux fois trop clair ;
2. l'image de Blender ramène les couleurs vives et claires vers le blanc (sa « pellicule ») ;
3. dans une petite pièce colorée, le réglage de l'appareil (balance des blancs) prend le reflet du mur sur les surfaces
   blanches pour une dominante et la retire : le mur perd encore de sa couleur.

Comment : comme pour les sols (moteur/calibrage_sols.py) et le blanc des murs (moteur/blanc_vise.py), on règle À L'IMAGE.
La vérité reste la couleur MESURÉE par l'étape « murs » : celle du mur rapportée au blanc de la même photo (`couleur_mesuree`
du pan ; une photo sombre ou réchauffée ne la fausse pas). Ce qui est réglé, c'est la PEINTURE posée (`couleur`) : à l'étape
qui règle les sols (outils/atelya/regler_sols.py), la maquette vide est rendue depuis la place de chaque photo ; des points
posés sur le pan (hors portes et fenêtres) sont lus sur l'image, et les murs blancs de la même maquette aussi (le « blanc de
l'image », moteur/blanc_vise.py). Le mur doit montrer : sa couleur mesurée × le blanc de l'image / le blanc d'Atelya, c'est-à-
dire être à côté des murs blancs de la maquette ce qu'il est à côté du blanc sur la photo. La peinture est corrigée d'un tour
à l'autre jusque-là, la correction agrandie d'autant que l'image la suit vraiment (mesuré entre deux tours). Un pan qu'aucune
image ne montre assez garde sa peinture mesurée.
(Écarté : viser tels quels les pixels de la photo. Sur une photo sombre, un mur gris clair, 167 à côté d'un blanc à 182,
deviendrait gris moyen dans une maquette dont les blancs sont à 205.)

    pans_peints(logement)                     → {clé: [pans du même mur peint]}
    mesurer(logement, vues, groupes)          → {clé: {"couleur" (lumière linéaire), "points", "vues"}}
    cible(pans, blanc de l'image)             → la couleur que l'image doit montrer (lumière linéaire)
    corriger(peinture, depart, vu, cible, g)  → la peinture du tour suivant (lumière linéaire)
    poser(pans, peinture, note)               → écrit la couleur (0 à 255) dans les pans
"""
from __future__ import annotations

import numpy as np

from moteur.blanc_des_murs import points_des_murs
from moteur.blanc_vise import _lire
from moteur.sol_a_plat import visibles_depuis
from moteur.teinte_photo import lineaire

POINTS_MIN = 40      # points d'un mur peint lus sur les images, toutes vues réunies, en dessous desquels il n'est pas réglé
PAS_M = 0.08         # un point tous les 8 cm le long du pan …
PAS_Z = 0.12         # … et tous les 12 cm en hauteur
BORD = 0.12          # on reste à cette distance du bas et du haut du pan (plinthe, corniche, bord d'une crédence)
TOLERANCE = 0.06     # écart relatif (par couleur) sous lequel un mur est réglé (comme les sols)
GAIN = 0.7           # au premier tour : l'image change de (changement de peinture) ^ 0,7
GAINS = (0.3, 1.5)   # le gain mesuré entre deux tours est tenu dans ces bornes
PEINTURE = (0.004, 0.85)   # aucune peinture n'est plus noire ni plus blanche que cela (lumière linéaire, par canal)
DU_DEPART = (0.05, 3.0)    # de combien la peinture peut s'écarter de celle mesurée, par canal, tous tours cumulés
BLANC = np.array([0.86, 0.85, 0.82])  # la peinture blanche des murs d'Atelya, en lumière linéaire (moteur/murs_photos.BLANC)


def ecran(lin) -> list[int]:
    """De la lumière linéaire (0 à 1) aux valeurs d'écran (0 à 255)."""
    c = np.clip(np.asarray(lin, float), 0.0, 1.0)
    return [int(round(255 * float(v))) for v in np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)]


def pans_peints(logement: dict) -> dict[str, list[dict]]:
    """Les pans peints dont la couleur a été mesurée sur une photo (`couleur_mesuree`), réunis par mur peint : même pièce,
    même couleur mesurée."""
    groupes: dict[str, list[dict]] = {}
    for p in logement.get("pieces", []):
        for r in p.get("revetements") or []:
            if r.get("matiere", "peinture") == "peinture" and r.get("couleur_mesuree"):
                groupes.setdefault(f"{p['id']}|{','.join(str(int(v)) for v in r['couleur_mesuree'])}", []).append(r)
    return groupes


def piece_de(cle: str) -> str:
    return cle.split("|")[0]


def points_d_un_pan(logement: dict, piece: dict, pan: dict) -> np.ndarray:
    """Points 3D (N, 3) sur la face du pan, hors portes et fenêtres, à l'écart de ses bords haut et bas."""
    base = points_des_murs(logement, piece, PAS_M)
    if not len(base):
        return np.zeros((0, 3))
    xy = np.unique(np.round(base[:, :2], 4), axis=0)
    a, b = np.asarray(pan["de"], float), np.asarray(pan["a"], float)
    e = b - a
    longueur = float(np.linalg.norm(e))
    if longueur < 1e-6:
        return np.zeros((0, 3))
    t = (xy - a) @ e / longueur
    d = np.abs(e[0] * (xy[:, 1] - a[1]) - e[1] * (xy[:, 0] - a[0])) / longueur
    xy = xy[(t >= 0.03) & (t <= longueur - 0.03) & (d < 0.05)]
    haut = float(pan.get("haut") or logement.get("hauteur_sous_plafond", 2.5))
    zs = np.arange(float(pan.get("bas") or 0.0) + BORD, haut - BORD + 1e-9, PAS_Z)
    if not len(xy) or not len(zs):
        return np.zeros((0, 3))
    return np.array([(x, y, z) for x, y in xy for z in zs], float)


def mesurer(logement: dict, vues: list[dict], groupes: dict[str, list[dict]]) -> dict[str, dict]:
    """La couleur de chaque mur peint SUR LES IMAGES de la maquette. `vues` : [{"piece", "cam" (appareil à la taille de
    l'image), "image" (RGB 0-255)}]. Seules les vues prises dans la pièce du mur comptent. Rend, par mur assez vu :
    {"couleur": médiane en lumière linéaire, "points", "vues"}."""
    pieces = {p["id"]: p for p in logement.get("pieces", [])}
    sortie = {}
    for cle, pans in groupes.items():
        piece = pieces.get(piece_de(cle))
        if piece is None:
            continue
        pts = [points_d_un_pan(logement, piece, r) for r in pans]
        pts = np.vstack([p for p in pts if len(p)]) if any(len(p) for p in pts) else np.zeros((0, 3))
        if not len(pts):
            continue
        couleurs, n_vues = [], 0
        for v in vues:
            if v["piece"] != piece["id"]:
                continue
            cam = v["cam"]
            vus = pts[visibles_depuis(pts[:, 0], pts[:, 1], (float(cam[0]), float(cam[1])), piece["contour"])]
            lus = [c for c in _lire(v["image"], cam, vus) if c is not None]
            if lus:
                couleurs += lus
                n_vues += 1
        if len(couleurs) >= POINTS_MIN:
            sortie[cle] = {"couleur": np.median(np.array(couleurs, float), axis=0), "points": len(couleurs), "vues": n_vues}
    return sortie


def mesuree(pans: list[dict]) -> np.ndarray:
    """La couleur mesurée de ce mur (rapportée au blanc de la photo), en lumière linéaire : la peinture de départ."""
    return lineaire(np.asarray(pans[0]["couleur_mesuree"], float))


def cible(pans: list[dict], blanc_de_l_image) -> np.ndarray:
    """La couleur que l'image de la maquette doit montrer pour ce mur (lumière linéaire) : sa couleur mesurée, à côté du
    blanc de l'image (la couleur médiane des murs blancs sur les images) comme elle l'est à côté du blanc d'Atelya."""
    return mesuree(pans) * np.asarray(blanc_de_l_image, float) / BLANC


def blanc_de_l_image(blancs: list[tuple[str, np.ndarray]], piece: str) -> np.ndarray | None:
    """Le blanc des images pour un mur de `piece` : la médiane des blancs des vues prises dans cette pièce, sinon de
    toutes les vues (une salle d'eau toute en couleur n'a pas de mur blanc). `blancs` : [(pièce de la vue, blanc)]."""
    ici = [b for p, b in blancs if p == piece] or [b for _, b in blancs]
    return np.median(np.array(ici, float), axis=0) if ici else None


def ecart(vu, vise) -> float:
    """Le plus grand écart relatif entre la couleur vue et la couleur visée (0,05 = 5 %)."""
    return float(np.max(np.abs(np.log(np.maximum(vu, 1e-4) / np.maximum(vise, 1e-4)))))


def gain_mesure(peinture_avant, vu_avant, peinture_, vu) -> np.ndarray:
    """De combien l'image a suivi la peinture entre deux tours, couleur par couleur (en logarithme) ; GAIN là où la peinture
    a trop peu changé pour le dire ; tenu dans GAINS."""
    dp = np.log(np.maximum(peinture_, 1e-4) / np.maximum(peinture_avant, 1e-4))
    dv = np.log(np.maximum(vu, 1e-4) / np.maximum(vu_avant, 1e-4))
    franc = np.abs(dp) > 0.05
    return np.clip(np.where(franc, dv / np.where(franc, dp, 1.0), GAIN), *GAINS)


def corriger(peinture_, depart, vu, vise, gain=GAIN) -> np.ndarray:
    """La peinture du tour suivant : × (visé / vu) ^ (1 / gain), tenue près de celle de départ (DU_DEPART) et dans ce qu'une
    peinture peut être (PEINTURE)."""
    p, d = np.asarray(peinture_, float), np.asarray(depart, float)
    p = p * (np.maximum(vise, 1e-4) / np.maximum(vu, 1e-4)) ** (1.0 / np.asarray(gain, float))
    return np.clip(np.clip(p, d * DU_DEPART[0], d * DU_DEPART[1]), *PEINTURE)


def poser(pans: list[dict], peinture_, note: str | None = None) -> None:
    """La peinture (lumière linéaire) écrite dans tous les pans du mur ; `note` s'ajoute une fois à leur source."""
    couleur = ecran(peinture_)
    for r in pans:
        r["couleur"] = list(couleur)
        if note and note not in str(r.get("source") or ""):
            r["source"] = (str(r.get("source") or "") + " ; " + note).lstrip(" ;")
