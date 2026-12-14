r"""LA MATIÈRE D'UN CARRELAGE DESSINÉ : le dessin vient de la photo, le grain de la base de matières (14/12/2026).

Pourquoi (NT, 14/12/2026, devant la base : « tu as raison pour le point 1 ») : un carrelage dessiné d'après la photo
(moteur/motif_photo.py, moteur/sols_dits.py) a la bonne pose, la bonne taille de carreaux, les bonnes couleurs, mais chaque
carreau est d'une couleur PLATE : les tomettes de la cuisine d'app-006 font « dessin », pas terre cuite. La base de matières
a de vraies terres cuites, des marbres, des pierres. Le moyen général : garder le DESSIN de la photo et prendre le GRAIN
dans la base, comme un parquet sur mesure prend son bois (moteur/parquet_sur_mesure.py).

Comment : la lecture des photos dit la matière des carreaux (MATIERES : « terre_cuite », « marbre », « pierre »,
« granito ») ; chaque carreau dessiné reçoit un morceau de la vraie matière, à sa TAILLE RÉELLE, pris au hasard (toujours
le même pour la même place : l'image se répète sans couture) LÀ OÙ ELLE N'A PAS DE JOINT (la matière de la base a ses
propres carreaux, qui ne sont pas ceux de la photo) ; le carreau n'en garde que les VARIATIONS (chaque couleur divisée par
sa moyenne sur le morceau) : sa couleur reste celle de la photo. Si le carreau dessiné est plus grand que ceux de la base,
le morceau est agrandi (jusqu'à deux fois) ; au-delà, ou pour une matière que la lecture ne dit pas (grès, faïence,
ciment), le carreau reste plat, comme avant.

    charger(dossier de la matière, taille de son image en mètres, a-t-elle des joints) → le grain
    fenetres(grain, largeur, hauteur d'un carreau en mètres) → où prendre les morceaux (None : rien ne convient)
    habiller(couleur des carreaux, place de chaque point dans son carreau, tirage, grain, fenêtres) → la couleur habillée
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from moteur.images import lire_image

# la matière dite par la lecture → la matière de la base qui donne son grain, et si elle a ses propres joints
SOURCES = {"terre_cuite": {"matiere": "tomettes", "joints": True},
           "marbre": {"matiere": "marbre_blanc_veine", "joints": False},
           "pierre": {"matiere": "pierre_damier_claire", "joints": True},
           "granito": {"matiere": "granito", "joints": True}}
MATIERES = tuple(SOURCES)
ENTOURAGE_M = 0.05  # un joint est plus sombre que la clarté médiane à 5 cm à la ronde …
JOINT_SOMBRE = 0.82  # … de 18 % au moins …
JOINT_LONG_M = 0.08  # … et c'est un TRAIT : il court sur 8 cm au moins (une tache du grain est courte)
MARGE_M = 0.006  # on reste à 6 mm d'un joint (son bord est usé, plus clair ou plus sombre que le carreau)
ECHELLES = (1.0, 0.8, 0.65, 0.5)  # le morceau à sa taille réelle ; sinon pris plus petit et agrandi (au plus deux fois)
LIBRES_MIN = 8  # il faut au moins 8 places sans joint pour varier les carreaux
FENETRES = 96  # nombre de morceaux différents gardés
VARIATION = (0.55, 1.6)  # un point du grain ne s'écarte pas plus que cela de la couleur du carreau


def _lineaire(srgb: np.ndarray) -> np.ndarray:
    c = srgb.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def joints(couleur: np.ndarray, px_par_m: float) -> np.ndarray:
    """Les joints d'une image de matière (linéaire) : les TRAITS plus sombres que leur entourage, élargis de MARGE_M."""
    clarte = np.clip(couleur.mean(axis=2) ** (1 / 2.2) * 255.0, 0, 255).astype(np.uint8)
    k = max(3, int(round(ENTOURAGE_M * px_par_m)) | 1)
    k = min(k, 255)
    # une image de matière se répète : l'entourage d'un bord se lit de l'autre côté (un joint au bord resterait caché)
    entourage = cv2.medianBlur(cv2.copyMakeBorder(clarte, k, k, k, k, cv2.BORDER_WRAP), k)[k:-k, k:-k].astype(np.float32)
    sombre = (clarte.astype(np.float32) ** 2.2 < JOINT_SOMBRE * entourage ** 2.2).astype(np.uint8)
    n, etiquettes, stats, _ = cv2.connectedComponentsWithStats(sombre, connectivity=8)
    long_px = JOINT_LONG_M * px_par_m
    garde = np.zeros(n, bool)
    garde[1:] = np.maximum(stats[1:, cv2.CC_STAT_WIDTH], stats[1:, cv2.CC_STAT_HEIGHT]) >= long_px
    trait = garde[etiquettes].astype(np.uint8)
    marge = max(1, int(round(MARGE_M * px_par_m)))
    return cv2.dilate(trait, np.ones((2 * marge + 1, 2 * marge + 1), np.uint8)).astype(bool)


def charger(dossier: str | Path, taille_m: float, a_des_joints: bool) -> dict | None:
    """Le grain d'une matière de la base : son image de couleur (linéaire), sa finesse, ses joints. None si elle manque."""
    image = lire_image(Path(dossier) / "couleur.jpg")
    if image is None or not taille_m:
        return None
    couleur = _lineaire(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    px_par_m = couleur.shape[1] / float(taille_m)
    masque = joints(couleur, px_par_m) if a_des_joints else np.zeros(couleur.shape[:2], bool)
    return {"couleur": couleur, "px_par_m": px_par_m, "joints": masque}


def de_la_base(matieres: dict | None, matiere: str | None) -> dict | None:
    """Le grain de la matière DITE (« terre_cuite »…), pris dans la base (`matieres` : {nom: fiche avec « dossier » et
    « taille_image_m »}, comme moteur/construire.trouver_matieres) ; None si elle n'est pas dite ou pas dans la base."""
    source = SOURCES.get(str(matiere or ""))
    fiche = (matieres or {}).get(source["matiere"]) if source else None
    if not fiche or not fiche.get("dossier"):
        return None
    taille = fiche.get("taille_image_m") or fiche.get("taille_m")
    taille = float(taille[0] if isinstance(taille, (list, tuple)) else taille or 0.0)
    grain = charger(fiche["dossier"], taille, source["joints"])
    return None if grain is None else {**grain, "nom": source["matiere"]}


def de_la_bibliotheque(bibliotheque: str | Path | None, matiere: str | None) -> dict | None:
    """Le grain de la matière DITE, pris dans le dossier de la base de matières (matieres.json et un dossier par matière)."""
    import json

    liste = Path(bibliotheque) / "matieres.json" if bibliotheque is not None else None
    if liste is None or not liste.is_file() or str(matiere or "") not in SOURCES:
        return None
    fiches = json.loads(liste.read_text(encoding="utf-8"))
    return de_la_base({nom: {**f, "dossier": str(Path(bibliotheque) / nom)} for nom, f in fiches.items() if isinstance(f, dict)}, matiere)


def fenetres(grain: dict, largeur_m: float, hauteur_m: float) -> dict | None:
    """Où prendre les morceaux pour un carreau de cette taille : les places de la matière SANS joint, à la plus grande
    échelle qui en laisse assez. Rend {"origines" (x, y en pixels du grain), "echelle", "moyennes" (couleur moyenne de
    chaque morceau), "taille" (l, h en pixels)} ; None si aucune échelle ne convient (le carreau restera plat)."""
    H, W = grain["joints"].shape
    somme = cv2.integral(grain["joints"].astype(np.uint8))
    for echelle in ECHELLES:
        l = int(np.ceil(largeur_m * echelle * grain["px_par_m"])) + 2
        h = int(np.ceil(hauteur_m * echelle * grain["px_par_m"])) + 2
        if l >= W or h >= H or l < 2 or h < 2:
            continue
        dedans = somme[h:, l:] - somme[:-h, l:] - somme[h:, :-l] + somme[:-h, :-l]  # joints dans la fenêtre d'origine (y, x)
        libres = np.argwhere(dedans == 0)
        if len(libres) < LIBRES_MIN:
            continue
        choix = libres[np.linspace(0, len(libres) - 1, min(FENETRES, len(libres))).round().astype(int)]
        # ordre fixe mais mélangé : deux carreaux voisins ne prennent pas deux morceaux voisins
        choix = choix[np.argsort((np.arange(len(choix)) * 2654435761) % 4093, kind="stable")]
        integrale = cv2.integral(grain["couleur"].astype(np.float64))
        y, x = choix[:, 0], choix[:, 1]
        moyennes = (integrale[y + h, x + l] - integrale[y, x + l] - integrale[y + h, x] + integrale[y, x]) / float(l * h)
        return {"origines": np.stack([x, y], 1).astype(np.float32), "echelle": float(echelle),
                "moyennes": np.maximum(moyennes, 1e-4).astype(np.float32), "taille": (l, h)}
    return None


def habiller(couleur: np.ndarray, ox: np.ndarray, oy: np.ndarray, tirage: np.ndarray, grain: dict, fen: dict) -> np.ndarray:
    """La couleur des carreaux (linéaire, h × l × 3) multipliée par les variations de la vraie matière. `ox`, `oy` : la
    place de chaque point dans SON carreau, en mètres depuis le coin haut gauche de sa boîte ; `tirage` : un nombre de 0 à
    1, le même pour tous les points d'un carreau (il choisit le morceau)."""
    n = len(fen["origines"])
    k = np.minimum((np.modf(tirage * 61.0)[0] * n).astype(np.int64), n - 1)
    pas = fen["echelle"] * grain["px_par_m"]
    carte_x = (fen["origines"][k, 0] + 1.0 + ox * pas).astype(np.float32)
    carte_y = (fen["origines"][k, 1] + 1.0 + oy * pas).astype(np.float32)
    morceau = cv2.remap(grain["couleur"], carte_x, carte_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    # la CLARTÉ seule varie : la teinte reste celle du carreau de la photo (une matière sombre de la base, divisée couleur
    # par couleur, donnait des points violets et des traînées roses sur des tomettes orangées)
    relatif = np.clip(morceau.mean(axis=-1) / fen["moyennes"][k].mean(axis=-1), *VARIATION)
    return (couleur * relatif[..., None]).astype(np.float32)
