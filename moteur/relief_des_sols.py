r"""LE RELIEF DES SOLS RÉGLÉ À L'IMAGE (11/12/2026) : le motif d'un parquet (ses lames tour à tour plus claires et plus foncées)
doit se voir dans la maquette autant que sur les photos.

Pourquoi : mesuré le 11/12/2026 sur les 47 sols jugés de l'essai n58 (juge 0.8.1), le motif du sol de la maquette est presque
deux fois plus plat que celui de la photo (médiane 0,6 ; app-006 0,5), avec la mesure du juge (écart type) comme avec une mesure
qui résiste aux reflets et aux ombres (écart médian) ; cela coûtait 2,2 points sur 100. Cause : la nuance d'une lame à l'autre
était plafonnée à 8 % depuis le 7/12 (mesurée sur une seule photo, elle sortait gonflée par les reflets et donnait un damier).

Comment : comme la couleur (moteur/calibrage_sols.py), à l'image. Dans les images de réglage de la maquette VIDE et dans les
photos, aux MÊMES endroits (le sol vu d'après le plan, hors des objets lus), on mesure le relief du motif : la clarté ramenée
à la maille du juge, son dégradé de lumière retiré, en part de la clarté de l'endroit ; puis l'écart MÉDIAN (une ombre, une
tache de soleil, un pied de chaise oublié ne pèsent presque rien : c'est la moitié la plus calme du sol qui parle). La nuance
du parquet est corrigée d'un tour à l'autre jusqu'à ce que l'image montre le relief des photos, entre des bornes.
"""
from __future__ import annotations

import math

import numpy as np

PAS = 6  # la maille du juge (moteur/note_d_ensemble.PAS), en pixels de la photo
FENETRE = 0.03  # part de la largeur de l'image : le dégradé de lumière retiré (comme le juge)
MARGE = 0.04  # les rectangles des objets lus sont élargis de cette part (comme le juge)
POINTS_MIN = 400  # mailles de sol d'un parquet, toutes vues réunies, en dessous desquelles son relief n'est pas mesuré
NUANCES = (0.02, 0.12)  # les bornes de la nuance réglée. 12 % : entre le plafond de 8 % du 7/12/2026 et les 16 à 19 % qui
# donnaient alors des lames « en damier » (moteur/parquet_sur_mesure.py) ; une nuance DITE par la lecture au-dessus de 12 %
# (lames « marquées ») reste permise jusqu'à sa valeur de départ
TOLERANCE = 0.10  # écart relatif sous lequel le relief est réglé
GAIN = 0.7  # au premier tour : le relief de l'image change de (changement de nuance) ^ 0,7 (le veinage et les joints restent)
GAINS = (0.3, 1.2)


def motif(image: np.ndarray, masque: np.ndarray) -> np.ndarray:
    """Pour chaque maille du masque : l'écart de sa clarté à la clarté lissée autour d'elle, en part de celle-ci."""
    import cv2

    g = cv2.cvtColor(np.ascontiguousarray(image[:, :, :3]), cv2.COLOR_RGB2GRAY).astype(np.float32)
    k = max(3, int(round(FENETRE * g.shape[1])) | 1)
    poids = cv2.blur(masque.astype(np.float32), (k, k))
    lisse = cv2.blur(g * masque, (k, k)) / np.maximum(poids, 1e-3)
    return np.where(masque & (poids > 0.6), (g - lisse) / np.maximum(lisse, 8.0), np.nan)


def relief(ecarts: np.ndarray) -> float:
    """L'écart médian (ramené à un écart type) : le relief du motif, sans les ombres ni les reflets."""
    e = ecarts[np.isfinite(ecarts)]
    return float(1.4826 * np.median(np.abs(e - np.median(e)))) if len(e) else 0.0


def mesurer(logement: dict, vues: list[tuple], groupes: dict[str, list[dict]]) -> dict[str, dict]:
    """{clé du parquet : {"photo": relief, "rendu": relief, "points": n, "vues": n}}. `vues` : [(caméra de la photo, largeur,
    hauteur de la photo, photo RVB, rendu RVB (même cadre, taille libre), rectangles des objets lus sur la photo)]."""
    import cv2

    from moteur import calibrage_sols as cs
    from moteur.camera_photo import axes
    from moteur.note_d_ensemble import _sans_les_rectangles, carte_du_fond

    par_cle: dict[str, dict] = {}
    for cam, largeur, hauteur, photo, rendu, boites in vues:
        carte = carte_du_fond(logement, cam, largeur, hauteur, PAS)
        libre = _sans_les_rectangles(carte.shape, boites, PAS, MARGE)
        sol = cv2.erode(((carte == -2) & libre).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        if sol.sum() < 30:
            continue
        x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
        vue, droite, haut = axes(cap, tangage)
        V, U = np.nonzero(sol)
        u, v = U * PAS + PAS / 2, V * PAS + PAS / 2
        d = vue[None, :] + ((u - u0) / f)[:, None] * droite[None, :] - ((v - v0) / f)[:, None] * haut[None, :]
        bas = d[:, 2] < -1e-6
        from moteur.niveaux import toucher_le_sol

        t = np.where(bas, toucher_le_sol(logement, x, y, z, d[:, 0], d[:, 1], d[:, 2]), z)
        cles = np.array([c or "" for c in cs.parquet_de_chaque_point(logement, x + t * d[:, 0], y + t * d[:, 1], groupes)])
        cles[~bas] = ""
        petit = lambda im: cv2.resize(np.ascontiguousarray(im[:, :, :3]), (carte.shape[1], carte.shape[0]), interpolation=cv2.INTER_AREA)
        for cle in set(cles.tolist()) - {""}:
            masque = np.zeros(carte.shape, bool)
            masque[V[cles == cle], U[cles == cle]] = True
            if masque.sum() < 30:
                continue
            a, b = motif(petit(photo), masque), motif(petit(rendu), masque)
            ensemble = np.isfinite(a) & np.isfinite(b)
            e = par_cle.setdefault(cle, {"photo": [], "rendu": [], "vues": 0})
            e["photo"].append(a[ensemble]); e["rendu"].append(b[ensemble]); e["vues"] += 1
    sortie = {}
    for cle, e in par_cle.items():
        p, r = np.concatenate(e["photo"]), np.concatenate(e["rendu"])
        if len(p) >= POINTS_MIN:
            sortie[cle] = {"photo": relief(p), "rendu": relief(r), "points": int(len(p)), "vues": e["vues"]}
    return sortie


def reglable(sols: list[dict]) -> bool:
    """Un parquet dessiné par Atelya (moteur/parquet_sur_mesure.py) a une nuance à régler ; un carrelage, non."""
    return bool(sols) and isinstance(sols[0].get("parquet"), dict) and sols[0]["parquet"].get("nuance") is not None


def ecart(vu: float, vise: float) -> float:
    return abs(math.log(max(vu, 1e-4) / max(vise, 1e-4)))


def gain_mesure(nuance_avant: float, vu_avant: float, nuance: float, vu: float) -> float:
    dn = math.log(max(nuance, 1e-4) / max(nuance_avant, 1e-4))
    if abs(dn) < 0.08:
        return GAIN
    return float(np.clip(math.log(max(vu, 1e-4) / max(vu_avant, 1e-4)) / dn, *GAINS))


def corriger(nuance: float, depart: float, vu: float, vise: float, gain: float = GAIN) -> float:
    """La nuance du tour suivant : × (visé / vu) ^ (1 / gain), tenue dans NUANCES (ou jusqu'à la nuance de départ quand la
    lecture l'a dite plus forte)."""
    return float(np.clip(nuance * (max(vise, 1e-4) / max(vu, 1e-4)) ** (1.0 / gain), NUANCES[0], max(NUANCES[1], float(depart))))


def nuance(sols: list[dict]) -> float:
    return float(sols[0]["parquet"]["nuance"])


def poser(sols: list[dict], nuance: float, note: str | None = None) -> None:
    for s in sols:
        s["parquet"] = {**s["parquet"], "nuance": round(float(nuance), 3)}
        if note and note not in str(s.get("source") or ""):
            s["source"] = (str(s.get("source") or "") + " ; " + note).lstrip(" ;")
