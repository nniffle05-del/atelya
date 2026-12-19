"""LES PHOTOS DÉPARTAGENT LES VERSIONS D'UN MEUBLE FABRIQUÉ (essai du canapé, 19/12/2026 ; repris d'essai_vues_juger.py et
essai_vues_forme.py). Chaque version est posée sur le sol : on cherche la place, l'angle et la taille où sa silhouette recouvre
le mieux le contour du vrai meuble sur TOUTES ses photos. Puis la note de forme : même taille partout, chaque photo pouvant
décaler un peu la place (50 cm, 15°), car les appareils ne sont pas retrouvés au centimètre. Sur le processeur, sans Blender.

LIMITE CONNUE : seule la silhouette compte. Un tissu froissé ou un bas déchiré ne se voit presque pas dans la note ; un écart de
1 à 3 points n'est pas sûr. L'œil de NT reste le dernier juge : toutes les versions sont gardées.
"""
from __future__ import annotations

import math

import numpy as np

from memes_meubles import _rotation
from vues_du_meuble import devant


def rayon(cam, u, v):
    w, h = cam["format"]
    f, (dx, dy) = cam["focale_mm"] / cam["capteur_mm"], cam["decentrement"]
    d = _rotation(cam["rotation_deg"]) @ np.array([(u / w - 0.5 + dx) / f, ((h / 2 - v) / w + dy) / f, -1.0])
    return np.array(cam["position"], float), d / np.linalg.norm(d)


def depart(vues, hauteur):
    """Où chercher d'abord : le point le plus proche de tous les rayons passant par le milieu du meuble (une seule photo : à
    mi-hauteur du meuble)."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    A[2, 2], b[2] = 4.0, 4.0 * hauteur  # le milieu du meuble est à peu près à cette hauteur
    for o, cam in vues:
        x0, y0, x1, y1 = o["boite"]
        p, d = rayon(cam, (x0 + x1) / 2, (y0 + y1) / 2)
        m = (np.eye(3) - np.outer(d, d)) * (1.0 if o.get("entier") else 0.2)
        A += m
        b += m @ p
    x = np.linalg.solve(A, b)
    return float(x[0]), float(x[1])


def forme(j, p, q0, k0, vues):
    """La note de forme ; rend (note, notes par photo, échelle)."""
    petit, mieux = p[:12000], None
    for f in (0.85, 0.92, 1.0, 1.08):
        k, ns = k0 * f, {}
        for v in vues:
            q, pas = list(q0), [0.12, 0.12, 0.08]
            n = v.note(j.poser(petit, (*q, k)), j.R)
            for _ in range(16):
                avance = False
                for i in range(3):
                    for s in (1, -1):
                        e = list(q)
                        e[i] += s * pas[i]
                        if abs(e[i] - q0[i]) > (0.26 if i == 2 else 0.5):
                            continue
                        m = v.note(j.poser(petit, (*e, k)), j.R)
                        if m > n:
                            q, n, avance = e, m, True
                if not avance:
                    pas = [x / 2 for x in pas]
                    if pas[0] < 0.008:
                        break
            ns[v.nom] = round(float(v.note(j.poser(p, (*q, k)), 1)), 3)
        note = float(np.mean(list(ns.values())))
        if mieux is None or note > mieux[0]:
            mieux = (note, ns, k)
    return mieux


def noter(glb, vues_o, cameras, tous, taille, niveau=0.0, plafond=None):
    """glb : une version ; vues_o : [(photo, objet avec masque)] ; tous : {photo: tous ses objets} ; taille : celle du modèle du
    catalogue le plus proche (largeur, hauteur, profondeur), pour savoir où chercher ;
    niveau : le sol de sa pièce ; plafond : la hauteur où il est suspendu (suspensions). Rend {note, par_photo, taille}."""
    import essai_vues_juger as j

    # les hauteurs comptées depuis le sol de la pièce, ou depuis le plafond pour ce qui est suspendu
    zero = niveau if plafond is None else plafond
    cameras = {n: {**c, "position": [c["position"][0], c["position"][1], c["position"][2] - zero]} for n, c in cameras.items()}
    vues = [j.Vue(n, o, [a for a in tous[n] if a is not o and devant(o, a)], cameras[n], toutes_sortes=True)
            for n, o in vues_o if o.get("masque") is not None]
    if not vues:
        return None
    p, dims = j.points_du_glb(glb)
    ou = depart([(o, cameras[n]) for n, o in vues_o if o.get("masque") is not None], float(taille[1]) / (2 if plafond is None else -2))
    if plafond is not None:
        p = p - np.array([0.0, 0.0, dims[2]])
    _n, q = j.chercher(p, dims, vues, ou, largeur=max(float(taille[0]), float(taille[2])))
    note, ns, k = forme(j, p, q[:3], q[3], vues)
    return {"note": round(note, 3), "par_photo": ns, "taille": [round(float(dims[i] * k), 3) for i in (0, 2, 1)],
            "x": round(q[0], 3), "y": round(q[1], 3), "angle_deg": round(math.degrees(q[2]) % 360, 1)}
