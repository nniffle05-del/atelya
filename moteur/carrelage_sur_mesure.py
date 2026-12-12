r"""LE CARRELAGE MURAL SUR MESURE : la faïence d'une salle d'eau ou d'une crédence, DESSINÉE par Atelya (semaine en autonomie,
30/11/2026).

Pourquoi : les quatre logements de travail ont une salle d'eau carrelée et une crédence de cuisine (grands carreaux beiges du
sol au plafond, carreaux « métro » blancs, bandeaux de faïence blanche), et la bibliothèque n'a ni carreau métro ni grand
carreau uni. Plutôt que de télécharger une image par cas, Atelya dessine le carrelage que la photo montre, comme il dessine
les parquets (moteur/parquet_sur_mesure.py) : le FORMAT du carreau, sa POSE, sa COULEUR (mesurée sur la photo contre un blanc,
moteur/murs_photos.py), son JOINT. Ce sont de vraies images de matière (couleur, relief, brillance), sans lumière peinte
dedans : elles tiennent de près, de loin et sous tous les angles, dans Blender comme dans Unreal.

La fiche d'un carrelage : {"carreau": [largeur, hauteur] en mètres, "pose": "droite" | "decalee" (chaque rang décalé d'un
demi-carreau : le « métro »), "couleur": [r, v, b] (0 à 255, ce que le carreau renvoie, comme une peinture),
"joint_mm", "couleur_joint", "nuance" (écart de clarté d'un carreau à l'autre), "fini": "brillant" | "satine" | "mat"}.
L'image est CARRÉE en mètres (un nombre entier de carreaux dans chaque sens), pour se poser pareil sur tous les murs.

    fiche(carreau=(0.075, 0.15), pose="decalee", couleur=(240, 240, 236)) → la fiche complète, bornée
    nom(fiche) → « csm_<clé> » ; ecrire(fiche, dossier) → images + fiche de matière (comme matieres.json)
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

VERSION = "0.1.0"
MATIERE = "carrelage_sur_mesure"  # le nom de la matière dans le format (RevetementMur.matiere)
PREFIXE = "csm_"
PX_PAR_M = 1024  # finesse de l'image : un millimètre par pixel
COTE_MAX_M = 2.4
COTE_VISE_M = 1.2  # côté visé de l'image : au moins cela, quand un nombre entier de carreaux le permet
POSES = ("droite", "decalee")
FINIS = {"brillant": 0.12, "satine": 0.3, "mat": 0.6}  # la rugosité du carreau (0 = miroir, 1 = craie)
RUGOSITE_JOINT = 0.9
DEFAUTS = {"carreau": [0.20, 0.20], "pose": "droite", "couleur": [236, 236, 232], "joint_mm": 2.0, "couleur_joint": None,
           "nuance": 0.015, "fini": "brillant"}
BORNES = {"carreau": (0.02, 1.2), "joint_mm": (0.5, 8.0), "nuance": (0.0, 0.08)}
JOINT_CLAIR = (0.45, 232)  # (12/12/2026) un joint dit « clair » : cette part de la couleur du carreau, le reste d'un blanc de joint
# ce que disent les mots d'une lecture de photo : le format d'un carreau courant (largeur, hauteur en m) et sa pose
FORMATS_DITS = {
    "metro": ((0.15, 0.075), "decalee"),
    "métro": ((0.15, 0.075), "decalee"),
    "grands carreaux": ((0.60, 0.30), "droite"),
    "grand format": ((0.60, 0.60), "droite"),
    "marbre": ((0.60, 1.20), "droite"),
    "petits carreaux": ((0.10, 0.10), "droite"),
    "mosaique": ((0.05, 0.05), "droite"),
    "mosaïque": ((0.05, 0.05), "droite"),
    "bandeaux": ((0.40, 0.10), "decalee"),
    "carres": ((0.20, 0.20), "droite"),
    "carrés": ((0.20, 0.20), "droite"),
}


def format_dit(mots: str) -> tuple[tuple[float, float], str] | None:
    """Le format et la pose que disent les mots de la lecture (« blanche, carreaux métro »), ou None."""
    m = (mots or "").lower()
    for cle_, valeur in FORMATS_DITS.items():
        if cle_ in m:
            return valeur
    return None


def fiche(**forces) -> dict:
    """La fiche complète d'un carrelage : les valeurs données, bornées, le reste par défaut (un carreau blanc de 20 × 20)."""
    f = {**DEFAUTS, **{k: v for k, v in forces.items() if v is not None}}
    lo, hi = BORNES["carreau"]
    f["carreau"] = [round(float(np.clip(v, lo, hi)), 3) for v in f["carreau"]]
    if f["pose"] not in POSES:
        f["pose"] = "droite"
    if f["fini"] not in FINIS:
        f["fini"] = "brillant"
    f["couleur"] = [int(np.clip(round(float(v)), 0, 255)) for v in f["couleur"]]
    f["joint_mm"] = round(float(np.clip(f["joint_mm"], *BORNES["joint_mm"])), 1)
    f["nuance"] = round(float(np.clip(f["nuance"], *BORNES["nuance"])), 3)
    if f.get("ton_joint") != "clair":  # « ton_joint » n'est écrit que pour un joint clair : les autres fiches gardent leur nom
        f.pop("ton_joint", None)
    if f["couleur_joint"] is None and f.get("ton_joint") == "clair":
        part, blanc = JOINT_CLAIR  # un joint plus clair que le carreau (grands carreaux de pierre aux joints presque blancs)
        f["couleur_joint"] = [int(round(part * v + (1.0 - part) * blanc)) for v in f["couleur"]]
    elif f["couleur_joint"] is None:
        # un joint gris clair, un peu plus sombre que le carreau (un joint blanc sur carreau blanc ne se lit pas)
        f["couleur_joint"] = [int(round(0.78 * v + 0.22 * 150)) for v in f["couleur"]]
    else:
        f["couleur_joint"] = [int(np.clip(round(float(v)), 0, 255)) for v in f["couleur_joint"]]
    return f


def cle(fiche_: dict) -> str:
    return hashlib.sha1(json.dumps({"v": VERSION, **fiche_}, sort_keys=True).encode()).hexdigest()[:8]


def nom(fiche_: dict) -> str:
    return PREFIXE + cle(fiche_)


def est_sur_mesure(matiere: str) -> bool:
    return matiere.partition("~")[0].split("^", 1)[0].split("@", 1)[0].startswith(PREFIXE)


def cote(fiche_: dict) -> tuple[float, int, int]:
    """Le côté de l'image carrée (m) et le nombre de carreaux en largeur et en hauteur : le plus petit carré qui contient
    un nombre entier de carreaux dans les deux sens (un nombre PAIR de rangs en pose décalée), au plus COTE_MAX_M ; si
    aucun carré ne tombe juste, la hauteur des carreaux est ajustée de quelques millimètres pour qu'il ferme."""
    largeur, hauteur = fiche_["carreau"]
    pair = 2 if fiche_["pose"] == "decalee" else 1
    candidats = []
    for n in range(1, max(1, int(COTE_MAX_M / largeur + 1e-9)) + 1):
        c = n * largeur
        m = max(pair, int(round(c / hauteur / pair)) * pair)
        candidats.append((abs(m * hauteur - c) / c, c, n, m))
    justes = [k for k in candidats if k[0] < 1e-6]
    if justes:  # le premier carré juste d'au moins COTE_VISE_M (assez de carreaux pour que leurs nuances ne se répètent pas à vue)
        choisi = next((k for k in justes if k[1] >= COTE_VISE_M - 1e-9), justes[-1])
    else:
        choisi = min([k for k in candidats if k[1] >= 0.6] or candidats, key=lambda k: k[0])
    _, c, n, m = choisi
    return round(c, 4), n, m


def _lineaire(c) -> np.ndarray:
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _image(lumiere: np.ndarray) -> np.ndarray:
    c = np.clip(lumiere, 0.0, 1.0)
    return (np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def dessiner(fiche_: dict) -> dict:
    """Les trois images du carrelage : {"couleur", "relief", "brillance"} (tableaux uint8) et "taille_m" (côté de l'image).
    Chaque carreau a sa nuance (un tirage reproductible, propre à la fiche) ; les joints sont en creux et mats."""
    c, n, m = cote(fiche_)
    cote_px = int(round(c * PX_PAR_M))
    lw, lh = cote_px / n, cote_px / m  # un carreau, en pixels (la hauteur est ajustée pour que l'image ferme)
    joint = max(1.0, fiche_["joint_mm"] / 1000.0 * PX_PAR_M)
    yy, xx = np.mgrid[0:cote_px, 0:cote_px].astype(np.float32)
    rang = np.floor(yy / lh).astype(np.int32)
    decalage = np.where(rang % 2 == 1, 0.5 * lw, 0.0) if fiche_["pose"] == "decalee" else 0.0
    xr = (xx + decalage) % cote_px
    colonne = np.floor(xr / lw).astype(np.int32) % n
    u, v = xr - np.floor(xr / lw) * lw, yy - rang * lh  # la place dans le carreau
    bord = np.minimum(np.minimum(u, lw - u), np.minimum(v, lh - v))  # distance au bord du carreau (pixels)
    carreau = np.clip((bord - joint / 2) / 1.5, 0.0, 1.0)  # 0 dans le joint, 1 sur le carreau, bord adouci sur 1,5 px
    tirage = np.random.default_rng(int(cle(fiche_), 16) % (2 ** 32)).uniform(-1.0, 1.0, (m, n)).astype(np.float32)
    nuance = 1.0 + fiche_["nuance"] * tirage[rang % m, colonne]
    couleur = _lineaire(fiche_["couleur"])[None, None, :] * nuance[..., None]
    joint_lin = _lineaire(fiche_["couleur_joint"])[None, None, :]
    lumiere = joint_lin + (couleur - joint_lin) * carreau[..., None]
    # le relief : le joint en creux, le bord du carreau arrondi sur 3 px (un chanfrein qui accroche la lumière)
    hauteur = np.clip((bord - joint / 2) / 3.0, 0.0, 1.0)
    dx = (np.roll(hauteur, -1, 1) - np.roll(hauteur, 1, 1)) * 1.6
    dy = (np.roll(hauteur, -1, 0) - np.roll(hauteur, 1, 0)) * 1.6
    normales = np.stack([-dx, dy, np.ones_like(hauteur)], -1)
    normales /= np.linalg.norm(normales, axis=-1, keepdims=True)
    rugosite = RUGOSITE_JOINT + (FINIS[fiche_["fini"]] - RUGOSITE_JOINT) * carreau
    return {"couleur": _image(lumiere), "relief": ((normales * 0.5 + 0.5) * 255).astype(np.uint8),
            "brillance": np.repeat((np.clip(rugosite, 0, 1) * 255 + 0.5).astype(np.uint8)[..., None], 3, -1), "taille_m": c,
            "carreaux": [n, m]}


def albedo(fiche_: dict) -> np.ndarray:
    """Ce que le carrelage renvoie de la lumière, en moyenne (carreaux et joints), par canal."""
    largeur, hauteur = fiche_["carreau"]
    j = fiche_["joint_mm"] / 1000.0
    part_joint = min(0.5, j / largeur + j / hauteur)
    return (1 - part_joint) * _lineaire(fiche_["couleur"]) + part_joint * _lineaire(fiche_["couleur_joint"])


def ecrire(fiche_: dict, dossier: Path) -> dict:
    """Dessine le carrelage de la fiche dans `dossier`/<nom>/ (couleur.jpg, relief.jpg, brillance.jpg), sauf s'il y est déjà.
    Rend sa fiche de matière, au format de matieres.json : {"taille_image_m", "dossier" (chemin absolu), "carrelage", …}."""
    from PIL import Image

    n = nom(fiche_)
    cible = Path(dossier) / n
    fiche_matiere = cible / "fiche.json"
    if fiche_matiere.is_file() and all((cible / f).is_file() for f in ("couleur.jpg", "relief.jpg", "brillance.jpg")):
        return {**json.loads(fiche_matiere.read_text(encoding="utf-8")), "dossier": str(cible.resolve())}
    d = dessiner(fiche_)
    cible.mkdir(parents=True, exist_ok=True)
    for cle_ in ("couleur", "relief", "brillance"):
        Image.fromarray(d[cle_]).save(cible / f"{cle_}.jpg", quality=92)
    largeur, hauteur = fiche_["carreau"]
    sortie = {"description": f"carrelage mural sur mesure d'après les photos du client : carreaux de {100 * largeur:.1f} × {100 * hauteur:.1f} cm, "
                             f"pose {'décalée' if fiche_['pose'] == 'decalee' else 'droite'}, {fiche_['fini']} (dessiné par Atelya)",
              "source": f"dessiné par Atelya (moteur/carrelage_sur_mesure.py {VERSION})", "identifiant": n,
              "licence": "Atelya (aucune image extérieure)", "auteurs": ["Atelya"], "sorte": "carrelage",
              "taille_image_m": [d["taille_m"], d["taille_m"]], "carrelage": fiche_}
    fiche_matiere.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    return {**sortie, "dossier": str(cible.resolve())}
