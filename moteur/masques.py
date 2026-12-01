"""LES DÉCOUPES DES MEUBLES : le masque de chaque objet d'une photo, gardé sur le disque, et ce qu'on en tire (30/11/2026).

Pourquoi : Atelya ne connaissait chaque meuble d'une photo que par un RECTANGLE (celui du détecteur). Dans le rectangle d'une
chaise il y a surtout le parquet et la table ; dans celui d'un îlot, les tabourets posés devant. Tout ce qui était mesuré « au
cœur du rectangle » mesurait donc aussi le décor : chaises blanches sorties beiges, îlot blanc sorti brun. Le découpeur
(moteur/sam2.py, SAM 2.1 de Meta) rend le contour exact de l'objet ; ce module range ces contours et s'en sert.

- Les découpes d'une photo sont calculées UNE fois (outils/lecture_photos/decouper_photos.py : une passe du découpeur par
  photo, puis un dixième de seconde par rectangle) et gardées dans <dossier de lecture>/masques/<photo>.npz : pour chaque
  rectangle numéroté, son masque (un bit par point) et la note de qualité que le découpeur lui donne. Elles ne dépendent que de
  la photo et de ses rectangles : la lecture peut changer sans qu'on les refasse.
- `lire` les rend ; `sur` dit si une découpe est utilisable (note assez haute, ni vide ni « tout le rectangle ») ;
  `couleur` mesure la couleur du meuble sur lui seul (le bord du masque, qui mord sur le décor, est retiré) ;
  `detourer` rend le meuble seul sur un fond uni (pour le comparer aux images du catalogue, ou le donner à un fabricant de
  formes 3D).

Rien ici ne demande le découpeur lui-même ni la carte graphique : seulement les fichiers qu'il a écrits. Sans fichier, tout
ce qui s'en sert revient à la mesure d'avant (le cœur du rectangle).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

VERSION = "0.1.0"
NOTE_MIN = 0.80  # en dessous, le découpeur lui-même doute (rectangle mal placé, objet encombré) : la découpe ne sert pas
PART_MIN, PART_MAX = 0.08, 0.97  # part du rectangle que le masque doit couvrir : ni un éclat, ni « tout le rectangle »
BORD_PX = 3  # points retirés au bord du masque avant de mesurer une couleur (le contour mord toujours un peu sur le décor)
POINTS_MIN = 150  # il faut au moins ce nombre de points pour mesurer une couleur


def ecrire(fichier: Path, forme: tuple[int, int], decoupes: dict[int, dict]) -> None:
    """Range les découpes d'une photo : {numéro: {"masque" (booléens H × W), "note"[, "boite"]}} → un fichier .npz compact.
    `boite` = le rectangle qui a servi à découper : il dit plus tard si la découpe est encore celle de ce rectangle (un numéro
    négatif = un objet « manquant » de la lecture, dont le rectangle peut changer d'une lecture à l'autre)."""
    tableaux = {f"m{numero}".replace("-", "n"): np.packbits(np.asarray(d["masque"], bool)) for numero, d in decoupes.items()}
    notes = {str(numero): round(float(d["note"]), 4) for numero, d in decoupes.items()}
    boites = {str(numero): [round(float(v), 2) for v in d["boite"]] for numero, d in decoupes.items() if d.get("boite") is not None}
    fichier.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(fichier, forme=np.array(forme, np.int32), notes=np.frombuffer(json.dumps(notes).encode("utf-8"), np.uint8),
                        boites=np.frombuffer(json.dumps(boites).encode("utf-8"), np.uint8), **tableaux)


def lire(dossier: Path | None, photo: str) -> dict[int, dict]:
    """Les découpes rangées d'une photo : {numéro: {"masque", "note"}} ; vide s'il n'y en a pas."""
    fichier = Path(dossier) / f"{photo}.npz" if dossier is not None else None
    if fichier is None or not fichier.is_file():
        return {}
    with np.load(fichier, allow_pickle=False) as z:
        h, w = (int(v) for v in z["forme"])
        notes = json.loads(bytes(z["notes"]).decode("utf-8"))
        boites = json.loads(bytes(z["boites"]).decode("utf-8")) if "boites" in z.files else {}
        cle = lambda numero: f"m{numero}".replace("-", "n")  # noqa: E731
        return {int(numero): {"masque": np.unpackbits(z[cle(numero)])[:h * w].reshape(h, w).astype(bool), "note": float(note),
                              "boite": boites.get(numero)}
                for numero, note in notes.items() if cle(numero) in z.files}


def meme_boite(a, b, tolerance: float = 0.6) -> bool:
    """Deux rectangles sont-ils le même, à l'arrondi près ? (une découpe ne vaut que pour le rectangle qui l'a demandée)"""
    return a is not None and b is not None and len(a) == len(b) == 4 and all(abs(float(x) - float(y)) <= tolerance for x, y in zip(a, b))


def rectangles_a_decouper(liste: list[dict], lecture_de_la_photo: dict | None) -> dict[int, list[float]]:
    """Tous les rectangles d'une photo qui méritent une découpe : ceux du détecteur (numéros de la liste envoyée) et les objets
    « manquants » que la lecture a ajoutés (numéros négatifs −1, −2… dans leur ordre, comme moteur.lecture_photos.objets_lus)."""
    voulus = {int(o["numero"]): [float(v) for v in o["boite"]] for o in liste}
    for k, m in enumerate((lecture_de_la_photo or {}).get("manquants") or [], start=1):
        voulus[-k] = [float(v) for v in m["boite"]]
    return voulus


def sur(decoupe: dict | None, boite) -> bool:
    """La découpe est-elle utilisable pour ce rectangle ? Note du découpeur assez haute, et un masque qui n'est ni un éclat ni
    le rectangle entier (un mur uni « découpé » d'un bord à l'autre ne dit rien du meuble)."""
    if not decoupe or decoupe["note"] < NOTE_MIN:
        return False
    x0, y0, x1, y1 = (int(round(float(v))) for v in boite)
    h, w = decoupe["masque"].shape
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
    aire = max(1, (x1 - x0) * (y1 - y0))
    part = float(decoupe["masque"][y0:y1, x0:x1].sum()) / aire
    return PART_MIN <= part <= PART_MAX


def couleur(rgb: np.ndarray, masque: np.ndarray) -> list[int] | None:
    """La couleur du meuble mesurée sur LUI SEUL : la médiane, canal par canal, des points de son masque, bord retiré.
    None s'il reste trop peu de points (un meuble très fin)."""
    import cv2

    dedans = cv2.erode(masque.astype(np.uint8), np.ones((2 * BORD_PX + 1, 2 * BORD_PX + 1), np.uint8)).astype(bool)
    if dedans.sum() < POINTS_MIN:
        dedans = masque
    if dedans.sum() < POINTS_MIN:
        return None
    return [int(v) for v in np.median(rgb[dedans], axis=0)]


def detourer(rgb: np.ndarray, masque: np.ndarray, fond: int | tuple = 190, marge: float = 0.06) -> np.ndarray | None:
    """Le meuble SEUL, recadré sur son masque (avec une petite marge), tout le reste remplacé par un fond uni."""
    ys, xs = np.nonzero(masque)
    if len(xs) < POINTS_MIN:
        return None
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    dx, dy = int(round((x1 - x0) * marge)), int(round((y1 - y0) * marge))
    x0, y0, x1, y1 = max(0, x0 - dx), max(0, y0 - dy), min(rgb.shape[1], x1 + dx), min(rgb.shape[0], y1 + dy)
    sortie = np.empty((y1 - y0, x1 - x0, 3), np.uint8)
    sortie[:] = fond
    m = masque[y0:y1, x0:x1]
    sortie[m] = rgb[y0:y1, x0:x1][m]
    return sortie
