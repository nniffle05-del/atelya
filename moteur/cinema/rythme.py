"""LE RYTHME du film (22/12/2026, après le film 3 d'app-004) : vite là où il n'y a rien à voir, lent dans les pièces.

Pourquoi : dans un petit logement, passer d'une pièce à l'autre met toujours la caméra près d'un mur, d'une porte ou d'un meuble
haut, quel que soit le chemin (film 3 : 8 secondes sur 30). On ne peut pas supprimer ces moments sans couper le film (NT : une
seule prise, pas de fondus) ; on peut les passer vite, comme les vidéos immobilières d'aujourd'hui, et rendre ce temps aux pièces.

Comment : le trajet et le regard ne changent pas, seulement l'heure à laquelle la caméra passe à chaque endroit. À chaque instant
on mesure la PART DE L'IMAGE QUI MONTRE QUELQUE CHOSE d'une pièce à montrer (une vue par une vitre, un meuble, un mur assez
loin) ; quand elle est faible, ou quand la caméra se retourne pour partir, le temps passe jusqu'à RYTHME_PASSAGE fois plus vite.
Chaque pièce reçoit le temps à l'écran qu'elle mérite, d'après sa taille ; « à l'écran » a le même sens que pour le contrôleur
(moteur/cinema/vu.py) : la dernière marche vers la fenêtre montre la vue, pas la pièce, et ne compte pas.
"""
from __future__ import annotations

import math
import os

import numpy as np

from moteur import realisateur as rz
from moteur.cinema.reglages import CLE_IMAGES, IPS
from moteur.cinema.trajectoire import gauss, lissee
from moteur.cinema.vu import A_L_ECRAN, CHAMP_DEMI_DEG, PiecesVues, pieces_a_montrer

ACTIF = os.environ.get("ATELYA_RYTHME", "1") != "0"  # (0 : comme avant, pour comparer)
RYTHME_PASSAGE = 2.2  # une image qui ne montre rien passe jusqu'à tant de fois plus vite
PART_PIECE = 0.55  # l'image montre une pièce quand au moins cette part de l'image en montre quelque chose…
PART_DU_MIEUX = 0.75  # … ou cette part de ce que le film en montre de mieux (petite cuisine vue de sa porte : 0,69 au plus)
PART_RIEN = 0.6  # au-dessous de ça (fois le seuil d'avant), elle ne montre rien
OBSTACLE_PRES_M = 1.2  # plus près que ça, un mur ou un meuble haut bouche l'image (comme le contrôleur)
MUR_LOIN_M = 2.0  # un mur vide montre une pièce à partir de cette distance (comme le contrôleur)
SE_RETOURNE_DEG_S = (25.0, 45.0)  # la caméra pivote en quittant une pièce : elle ne montre plus, elle va ailleurs
# le temps à l'écran que mérite une pièce (salle de bains de 4 m² : 5 s ; chambre de 12 m² : 8 s ; grand séjour : 11 s)
PIECE_S, PIECE_S_PAR_M2, PIECE_MAX_S = 3.0, 0.45, 11.0
PIECE_LENT = 0.4  # pour y arriver, on ralentit au plus jusque-là ; une pièce ne passe jamais plus vite qu'avant
ROTATION_VIVE = 125.0  # °/s au plus, même en accélérant (à 24 images/s, il faut le flou de mouvement)
ACCELERATION_VIVE = 2.0  # m/s² au plus en changeant de rythme
PASSAGE_VIF = 1.1  # à partir de ça, le moment est accéléré exprès…
PASSAGE_BORD_S = 0.25  # … avec le coup de frein et le départ qui le bordent
RAMPE_S = 0.15  # on change de rythme en douceur (écart type du lissage, fait deux fois)
SUITE_IMAGES = int(1.5 * IPS)


def part_utile(rayons: dict, xy, cap: float, voir: rz.Scene2D, contours: dict, champ_deg: float = CHAMP_DEMI_DEG
               ) -> tuple[float, str | None]:
    """La part de l'image qui montre quelque chose d'une pièce à montrer, et la pièce la mieux montrée : le regard va jusqu'à une
    vitre, un meuble ou un mur assez loin dans une de ces pièces (`contours`). Un mur ou un meuble haut tout près ne montre rien."""
    if not hasattr(voir, "_battants"):
        voir._battants = {k for k, (m, _) in enumerate(voir.meubles) if str(m.get("id", "")).startswith("battant-")} | {-1}
    champ = np.nonzero(np.abs((rayons["angles"] - cap + 180) % 360 - 180) <= champ_deg)[0]
    par_piece = dict.fromkeys(contours, 0)
    for i in champ:
        d = float(rayons["distance"][i])
        if rayons["vue"][i] or (d >= OBSTACLE_PRES_M and (d >= MUR_LOIN_M or rayons["meubles"][i] - voir._battants)):
            a = math.radians(float(rayons["angles"][i]))
            bout = (float(xy[0]) + (d - 0.05) * math.cos(a), float(xy[1]) + (d - 0.05) * math.sin(a))
            piece = next((j for j, c in contours.items() if rz._dedans(bout, c)), None)
            if piece is not None:
                par_piece[piece] += 1
    if not any(par_piece.values()):
        return 0.0, None
    return sum(par_piece.values()) / len(champ), max(par_piece, key=par_piece.get)


def rythme(positions: np.ndarray, caps: np.ndarray, voir: rz.Scene2D, logement: dict, pose_images: int = 0) -> np.ndarray:
    """Combien de fois plus vite passe chaque image (1 : comme avant). `pose_images` : à la fin, la caméra posée devant la fenêtre
    garde son temps."""
    n = len(positions)
    par_id = {p["id"]: p for p in logement["pieces"]}
    contours = {i: [tuple(map(float, q)) for q in par_id[i]["contour"]] for i in pieces_a_montrer(logement)}
    cles = np.arange(0, n, CLE_IMAGES)
    vues, mesures, sols = PiecesVues(logement, voir, list(contours)), [], []
    for k in cles:
        r = voir.rayons(tuple(positions[k]))
        mesures.append(part_utile(r, positions[k], float(caps[k]), voir, contours))
        sols.append([vues.sol_vu(i, r, positions[k], float(caps[k])).mean() >= A_L_ECRAN if len(vues.cases[i]) else False for i in contours])
    utile = gauss(np.interp(np.arange(n), cles, [m[0] for m in mesures]), 0.1 * IPS)
    chaque = np.minimum(np.arange(n) // CLE_IMAGES, len(cles) - 1)
    piece = np.array([m[1] for m in mesures], object)[chaque]
    a_l_ecran = dict(zip(contours, np.array(sols, bool)[chaque].T))
    rotation = gauss(np.abs(np.gradient(caps)) * IPS, 0.1 * IPS)
    presse = np.ones(n)
    for i in contours:
        ici = piece == i
        if ici.any():
            mieux = float(utile[ici].max())
            presse[ici] = 1 - lissee(utile[ici] / min(PART_PIECE, PART_DU_MIEUX * mieux), PART_RIEN, 1.0)
            # la caméra se retourne pour partir : l'image montre déjà moins que le mieux, et ne fera plus que baisser
            suite = np.array([np.max(np.where(ici[k:k + SUITE_IMAGES], utile[k:k + SUITE_IMAGES], 0.0)) for k in range(n)])
            part = lissee(rotation, *SE_RETOURNE_DEG_S) * lissee(1 - utile / mieux, 0.05, 0.3) * (utile >= suite - 0.02)
            presse[ici] = np.maximum(presse[ici], part[ici])
    if pose_images:
        presse[n - pose_images:] = 0.0
    # dans chaque pièce, l'allure qui lui donne le temps qu'elle mérite (trouvée en quelques tours : les départs et les arrivées en
    # douceur mangent un peu du temps des petites pièces)
    allures = {i: 1.0 for i in contours if a_l_ecran[i].any()}
    merite = {i: min(PIECE_S + PIECE_S_PAR_M2 * rz._aire(par_id[i]["contour"]), PIECE_MAX_S) for i in allures}
    marche = np.linalg.norm(np.gradient(positions, axis=0), axis=1) * IPS
    for _ in range(6):
        allure = np.ones(n)
        for i, x in allures.items():
            allure[a_l_ecran[i] & (piece == i)] = x
        if pose_images:
            allure[n - pose_images:] = 1.0
        v = gauss(gauss(RYTHME_PASSAGE * presse + allure * (1 - presse), RAMPE_S * IPS), RAMPE_S * IPS)
        # jamais plus vite que l'œil ne suit : la rotation, puis les changements d'allure
        v = np.minimum(v, np.maximum(ROTATION_VIVE / np.maximum(rotation, 1e-3), 1.0))
        for _essai in range(20):
            trop = np.abs(np.gradient(marche * v) * IPS) * v > ACCELERATION_VIVE
            if not trop.any():
                break
            pres = gauss(trop.astype(float), 3) > 0.02
            v = np.where(pres, np.maximum(gauss(v, 4) * 0.98, np.minimum(v, 1.0)), v)  # plus doux, et un peu moins vite
        for i in allures:
            allures[i] = float(np.clip(allures[i] * (1 / v[a_l_ecran[i]]).sum() / IPS / merite[i], PIECE_LENT, 1.0))
    return v


def appliquer(vitesses: np.ndarray, *courbes: np.ndarray) -> tuple[list[np.ndarray], list[list[float]]]:
    """Les mêmes courbes (une valeur par image : place, cap, hauteur…), au nouveau rythme : une valeur par image du nouveau film ; et
    les moments accélérés exprès ([début, fin] en secondes du nouveau film), que le contrôleur ne prend pas pour des secousses."""
    n = len(vitesses)
    heures = np.concatenate([[0.0], np.cumsum(2.0 / (vitesses[1:] + vitesses[:-1]))])  # quand passe chaque image d'avant
    anciennes = np.interp(np.arange(int(heures[-1]) + 1), heures, np.arange(n))
    vite = np.interp(anciennes, np.arange(n), vitesses) > PASSAGE_VIF
    bord = int(PASSAGE_BORD_S * IPS)
    vite = np.convolve(vite, np.ones(2 * bord + 1), mode="same") > 0.5
    vif = np.flatnonzero(np.diff(np.concatenate([[0], vite.astype(int), [0]])))
    moments = [[round(float(a) / IPS, 2), round(float(b) / IPS, 2)] for a, b in zip(vif[::2], vif[1::2])]
    return [np.stack([np.interp(anciennes, np.arange(n), c[:, k]) for k in range(c.shape[1])], 1) if c.ndim == 2
            else np.interp(anciennes, np.arange(n), c) for c in courbes], moments
