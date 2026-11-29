r"""APERÇU DE LA FORME DES PLIS, sans Blender ni film (29/11/2026) : quelques pans tels que la maquette les découpe, vus de face
depuis la pièce, éclairés de côté. Un OUTIL DE TRAVAIL pour regarder la FORME en quelques secondes (règle 25) : l'aspect, lui,
se juge dans le film (mesurer_rideaux_film.py).

    python pc/verification/apercu_plis.py <image de sortie> [<dossier de collection> …]

Une ligne d'images par collection donnée (défaut : celle du dépôt) : rideau ramassé de 0,47 m, de 0,25 m, rideau tiré de 0,68 m
et de 0,94 m, voilage de 2,20 m.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from moteur.blender import tissus  # noqa: E402
from moteur.images import ecrire_image  # noqa: E402

PANS = (("Rideau_O6_d", 0.50, 0.97, "rideaux", (150, 160, 170)), ("Rideau_O4_g", -0.90, -0.65, "rideaux", (150, 160, 170)),
        ("Rideau_O2_g", -1.60, -0.92, "rideaux_tires", (110, 150, 190)), ("Rideau_O2_d", 0.70, 1.64, "rideaux_tires", (140, 110, 150)),
        ("Voilage_O11", -1.10, 1.10, "voilage", (235, 235, 235)))
PAS = 0.003  # m par point de l'image
HAUT = 2.6


def image_d_un_pan(n: dict, x0: float, x1: float, y: float, teinte) -> np.ndarray:
    marge = 0.10
    xs = np.arange(x0 - marge, x1 + marge, PAS)
    zs = np.arange(HAUT, 0.0, -PAS)
    hauteurs = n["z"].mean(axis=1)
    lignes = np.full((n["x"].shape[0], len(xs)), np.nan)
    for i in range(n["x"].shape[0]):
        ordre = np.argsort(n["x"][i])
        lignes[i] = np.interp(xs, n["x"][i][ordre], n["y"][i][ordre], left=np.nan, right=np.nan)
    ordre = np.argsort(hauteurs)
    h = np.stack([np.interp(zs, hauteurs[ordre], lignes[ordre][:, j]) for j in range(len(xs))], axis=1)
    dehors = np.isnan(h)
    h = np.where(dehors, y - 0.16, h)  # le mur derrière
    dx, dz = np.gradient(h, PAS, axis=1), np.gradient(h, PAS, axis=0)
    normale = np.stack([-dx, np.ones_like(h), dz], -1)
    normale /= np.linalg.norm(normale, axis=-1, keepdims=True)
    lumiere = np.array([0.75, 0.55, 0.35]) / np.linalg.norm([0.75, 0.55, 0.35])  # une fenêtre sur le côté
    direct = np.clip(normale @ lumiere, 0.0, 1.0)
    # les creux reçoivent moins de lumière de la pièce (ce qui est en retrait de son voisinage)
    autour = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.03 / PAS)
    creux = np.clip(1.0 + (h - autour) / 0.03, 0.35, 1.0)
    clarte = (0.35 + 0.65 * direct) * creux
    im = np.clip(clarte[..., None] * np.array(teinte, np.float32)[None, None, :], 0, 255)
    im[dehors] = (228, 228, 228)
    return im.astype(np.uint8)


def main() -> int:
    sortie = Path(sys.argv[1])
    collections = [Path(c).resolve() for c in sys.argv[2:]] or [tissus.COLLECTION]
    rangs = []
    for c in collections:
        tissus.COLLECTION = c
        tissus._bandes.clear()
        cases = []
        for nom, x0, x1, sorte, teinte in PANS:
            n = tissus.nappe(nom, x0, x1, 0.16, 0.01, HAUT, sorte)
            if n is not None:
                cases.append(image_d_un_pan(n, x0, x1, 0.16, teinte))
                cases.append(np.full((cases[-1].shape[0], 12, 3), 255, np.uint8))
        rang = np.hstack(cases)
        titre = np.full((30, rang.shape[1], 3), 255, np.uint8)
        cv2.putText(titre, c.name, (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv2.LINE_AA)
        rangs.append(np.vstack([titre, rang]))
    largeur = max(r.shape[1] for r in rangs)
    rangs = [np.pad(r, ((0, 10), (0, largeur - r.shape[1]), (0, 0)), constant_values=255) for r in rangs]
    ecrire_image(sortie, np.vstack(rangs))
    print(f"FAIT : {sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
