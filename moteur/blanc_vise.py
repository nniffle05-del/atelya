"""LE BLANC DES MURS QUE LA MAQUETTE VISE : celui des photos du logement, réglé à l'image (10/12/2026).

Pourquoi : la maquette réglait chaque image pour que ses murs blancs aient la même clarté (0,80, moteur/eclairages.py) et
soient d'un blanc NEUTRE (balance des blancs de moteur/blender/rendre.py), quel que soit le logement. Or les photos des
clients ne sont pas toutes pareilles : les murs blancs d'app-006 sont clairs et crème (211 sur 255, rouge au-dessus du vert,
bleu en dessous), ceux d'app-005 plus sombres (172), ceux d'app-001 neutres. Mesuré par la note d'ensemble (essai n53) :
les plus grosses pertes de la famille « murs » sont ces murs blancs rendus gris neutre à côté d'une photo crème.

Comment : à l'étape qui règle déjà la couleur des sols à l'image (outils/atelya/regler_sols.py : la maquette vide rendue
en petit depuis la place de chaque photo, sur quelques tours), on compare aussi les murs blancs. Des points posés sur les
murs de la pièce de l'appareil (moteur/blanc_des_murs.points_des_murs), SAUF ceux d'un pan peint ou carrelé (un mur vert
foncé, une faïence ne sont pas « le blanc »), visibles depuis l'appareil, sont lus AUX MÊMES ENDROITS sur la photo et sur
l'image de la maquette (médiane d'un petit carré, en lumière linéaire). Par vue : le rapport des clartés médianes (photo /
maquette) et celui des teintes. Pour le logement : la médiane des vues. La clarté et la teinte visées par la maquette en sont
corrigées pour le tour suivant ; la meilleure est gardée dans la fiche des photos (« blanc_vise »), que suivent toutes les
images de la maquette (la note comprise).
Mesurer aux mêmes points sur les deux images annule ce qui fausse une mesure sur la photo seule (une ombre, un coin de
plafond) : essayé d'abord sur la photo seule, la clarté d'app-001 et celle d'app-005 sortaient à l'envers de celles que la
note mesure.
Mais un MEUBLE n'est que sur la photo (la maquette de réglage est vide) : un point de mur qu'un canapé, une armoire ou la
cuisine cache sur la photo y lisait le meuble, pas le mur (11/12/2026, essai n60 : sur les sept vues du séjour d'app-001 le
« blanc » de la photo sortait à 169-181 sur 255 pour des murs à 194-205 ; dans la cuisine d'app-002 il sortait couleur de
bois, et le carrelage crème de la photo était visé bleuté). Les points qui tombent, sur la photo, dans le rectangle d'un objet
lu (moteur/lecture_photos.objets_lus, élargi comme le fait le juge) ne sont donc pas lus.
"""
from __future__ import annotations

import numpy as np

from moteur.blanc_des_murs import DEMI_CARRE, points_des_murs
from moteur.camera_photo import projeter
from moteur.sol_a_plat import visibles_depuis
from moteur.teinte_photo import lineaire

POIDS = np.array([0.2126, 0.7152, 0.0722])
POINTS_MIN = 30          # points de mur blanc lus sur une vue pour qu'elle compte dans le blanc du logement
POINTS_PEU = 12          # … et pour qu'elle dise au moins le blanc de SA photo aux murs peints qu'elle montre (une cuisine, une
                         # salle d'eau : peu de mur blanc hors des meubles ; ce peu vaut mieux que le blanc des autres pièces)
VUES_MIN = 2             # vues mesurées pour corriger le blanc du logement
BORNES = (0.75, 1.30)    # la clarté visée reste entre ces parts de celle par défaut (une photo surexposée…)
TEINTE_MAX = 0.15        # chaque canal de la teinte visée reste à moins de 15 % du blanc neutre (murs des photos d'app-006 :
                         # rouge / bleu de 1,10 à 1,21 à l'écran ; 10 % ne suffisait pas)
REPONSE_DEPART = {"clarte": 0.5, "teinte": 1.0}  # de combien la maquette suit une correction, avant de l'avoir mesuré : la
                         # clarté n'en rend qu'environ la moitié (n56 : clarté visée +9 % → murs +4 % sur l'image : la pellicule
                         # tasse les clairs) ; ensuite, mesuré d'un tour à l'autre
REPONSE_BORNES = (0.25, 1.5)
ACCORD = 0.75           # une correction n'est faite que si au moins 75 % des vues la demandent dans le même sens
SOMBRE = 0.02            # un point plus sombre que cela (lumière linéaire) sur l'une des deux images n'est pas lu
MARGE_OBJET = 0.04       # les rectangles des objets lus sont élargis de cette part (comme le juge, moteur/note_d_ensemble)


def _sur_un_revetement(piece: dict, q) -> bool:
    """Vrai si le point q (x, y, z) du mur est sur un pan peint ou carrelé de la pièce (revêtement lu sur les photos)."""
    for r in piece.get("revetements") or []:
        a, b = np.asarray(r["de"], float), np.asarray(r["a"], float)
        e = b - a
        longueur = float(np.linalg.norm(e))
        if longueur < 1e-6:
            continue
        t = float((np.asarray(q[:2], float) - a) @ e) / longueur
        d = abs(float(e[0] * (q[1] - a[1]) - e[1] * (q[0] - a[0]))) / longueur
        if -0.05 <= t <= longueur + 0.05 and d < 0.10 and float(r.get("bas") or 0.0) - 0.05 <= q[2] <= float(r.get("haut") or 99.0) + 0.05:
            return True
    return False


def _lire(image: np.ndarray, cam, pts) -> list:
    """La couleur linéaire (médiane d'un carré) de chaque point projeté, ou None hors de l'image."""
    h, w = image.shape[:2]
    sortie = []
    for q in pts:
        u, v, p = projeter(tuple(q), cam)
        if p <= 0.3 or not (DEMI_CARRE <= u < w - DEMI_CARRE and DEMI_CARRE <= v < h - DEMI_CARRE):
            sortie.append(None)
            continue
        carre = image[int(v) - DEMI_CARRE:int(v) + DEMI_CARRE + 1, int(u) - DEMI_CARRE:int(u) + DEMI_CARRE + 1, :3]
        sortie.append(np.median(lineaire(carre.reshape(-1, 3)), axis=0))
    return sortie


def _teinte(couleurs: np.ndarray) -> np.ndarray:
    """La teinte des points ordinaires (entre le 25e et le 75e centile de clarté), ramenée à une clarté de 1."""
    clarte = couleurs @ POIDS
    bas, haut = np.percentile(clarte, [25, 75])
    t = couleurs[(clarte >= bas) & (clarte <= haut)].mean(axis=0)
    return t / max(float(t @ POIDS), 1e-9)


def hors_des_objets(pts: np.ndarray, cam_photo, objets: list | None) -> np.ndarray:
    """Les points (N, 3) qui ne tombent, sur la photo, dans le rectangle élargi d'aucun objet lu (`objets` : [x0, y0, x1, y1]
    en pixels de la photo) : derrière un meuble, la photo ne montre pas le mur."""
    if not objets or not len(pts):
        return pts
    larges = [(b[0] - (b[2] - b[0]) * MARGE_OBJET, b[1] - (b[3] - b[1]) * MARGE_OBJET,
               b[2] + (b[2] - b[0]) * MARGE_OBJET, b[3] + (b[3] - b[1]) * MARGE_OBJET) for b in objets]
    gardes = []
    for q in pts:
        u, v, _ = projeter(tuple(q), cam_photo)
        gardes.append(not any(x0 <= u <= x1 and y0 <= v <= y1 for x0, y0, x1, y1 in larges))
    return pts[np.array(gardes, bool)]


def rapports_d_une_vue(photo: np.ndarray, rendu: np.ndarray, cam_photo, cam_rendu, logement: dict, piece: dict,
                       objets: list | None = None, points_min: int = POINTS_MIN, sauf=None) -> dict | None:
    """Photo et image de la maquette (RGB 0-255) d'une même vue, avec l'appareil de chacune (la maquette est souvent rendue
    plus petite) : {clarte (photo / maquette), teinte (r, g, b) photo / maquette, points, blanc_photo et blanc_rendu (la
    couleur médiane de ces murs blancs sur la photo et sur l'image de la maquette, en lumière linéaire)}, ou None si trop peu
    de mur blanc (moins de `points_min` points). `objets` : les rectangles des objets lus sur la photo ; un point de mur qui
    y tombe n'est pas lu. `sauf` : une fonction (points) → masque des points de mur à ne pas lire (ceux qu'un placard bâti
    de la maquette cache : moteur/couleur_des_placards.derriere)."""
    pts = np.array([q for q in points_des_murs(logement, piece) if not _sur_un_revetement(piece, q)]).reshape(-1, 3)
    if sauf is not None and len(pts):
        pts = pts[~np.asarray(sauf(pts), bool)]
    if not len(pts):
        return None
    pts = pts[visibles_depuis(pts[:, 0], pts[:, 1], (float(cam_photo[0]), float(cam_photo[1])), piece["contour"])]
    pts = hors_des_objets(pts, cam_photo, objets)
    paires = [(a, b) for a, b in zip(_lire(photo, cam_photo, pts), _lire(rendu, cam_rendu, pts))
              if a is not None and b is not None and float(a @ POIDS) > SOMBRE and float(b @ POIDS) > SOMBRE]
    if len(paires) < points_min:
        return None
    p, r = np.array([a for a, _ in paires]), np.array([b for _, b in paires])
    return {"clarte": float(np.median(p @ POIDS) / np.median(r @ POIDS)), "teinte": _teinte(p) / _teinte(r), "points": len(paires),
            "blanc_photo": np.median(p, axis=0), "blanc_rendu": np.median(r, axis=0)}


def _d_accord(rapports) -> float:
    """La médiane des rapports des vues si les vues sont d'accord sur le sens (ACCORD), sinon 1 (rien à corriger).
    Pourquoi : les photos d'un même logement n'ont pas la même exposition ; quand les unes disent « plus clair » et les autres
    « plus sombre » (app-001, essai n55 : de 0,76 à 1,32), la médiane n'est que du bruit, et la suivre a fait reculer ses murs."""
    v = np.asarray(rapports, float)
    if max(float(np.mean(v > 1)), float(np.mean(v < 1))) < ACCORD:
        return 1.0
    return float(np.median(v))


def _reponse(nom: str, avant, maintenant) -> float:
    """De combien l'image a suivi la dernière correction : (variation du rapport mesuré) / (variation de la visée), en
    logarithmes ; REPONSE_DEPART tant qu'il n'y a qu'une mesure, ou que la visée n'a pas bougé."""
    if avant is None:
        return REPONSE_DEPART[nom]
    (v0, r0), (v1, r1) = avant, maintenant
    if abs(np.log(v1 / v0)) < 1e-3 or r0 <= 0 or r1 <= 0:
        return REPONSE_DEPART[nom]
    return float(np.clip(np.log(r0 / r1) / np.log(v1 / v0), *REPONSE_BORNES))


def corriger(vise: dict, rapports: list[dict], clarte_par_defaut: float, avant: tuple | None = None) -> dict | None:
    """Le blanc visé du tour suivant : {clarte_murs, teinte_visee} corrigés par la médiane des rapports des vues, bornés ;
    None si trop peu de vues. avant = (blanc visé, rapports) du tour d'avant, pour mesurer de combien l'image suit."""
    if len(rapports) < VUES_MIN:
        return None
    r_clarte = _d_accord([r["clarte"] for r in rapports])
    a = None
    if avant is not None and len(avant[1]) >= VUES_MIN:
        a = (float(avant[0]["clarte_murs"]), _d_accord([r["clarte"] for r in avant[1]]))
    g = _reponse("clarte", a, (float(vise["clarte_murs"]), r_clarte))
    clarte = float(vise["clarte_murs"]) * r_clarte ** (1 / g)
    clarte = float(np.clip(clarte, clarte_par_defaut * BORNES[0], clarte_par_defaut * BORNES[1]))
    teintes = np.asarray([r["teinte"] for r in rapports], float)
    pas = []
    for k in range(3):
        r_k = _d_accord(teintes[:, k])
        a = None
        if avant is not None and len(avant[1]) >= VUES_MIN:
            a = (float(avant[0]["teinte_visee"][k]), _d_accord(np.asarray([r["teinte"] for r in avant[1]], float)[:, k]))
        pas.append(r_k ** (1 / _reponse("teinte", a, (float(vise["teinte_visee"][k]), r_k))))
    teinte = np.asarray(vise["teinte_visee"], float) * np.array(pas)
    teinte = np.clip(teinte / float(teinte @ POIDS), 1 - TEINTE_MAX, 1 + TEINTE_MAX)
    teinte = teinte / float(teinte @ POIDS)
    return {"clarte_murs": round(clarte, 4), "teinte_visee": [round(float(v), 4) for v in teinte]}


def ecart(rapports: list[dict]) -> float:
    """Combien la maquette s'écarte encore des photos : écart médian de clarté et de teinte (0 = pareil)."""
    if not rapports:
        return float("inf")
    return float(np.median([abs(r["clarte"] - 1) + float(np.abs(np.asarray(r["teinte"]) - 1).max()) for r in rapports]))
