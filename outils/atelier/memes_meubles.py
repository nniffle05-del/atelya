"""LE MÊME MEUBLE SUR TOUTES LES PHOTOS (demande de NT du 18/12/2026, 22 h 27 : se servir de toutes les photos où le meuble
apparaît, « afin d'avoir le plus de points de vue possible »).

Deux rectangles lus sur deux photos sont le même meuble s'ils sont de la même sorte ET si UNE SEULE place dans le logement les
explique tous les deux : on essaie toutes les places (tous les 10 cm, trois sens, les tailles des modèles ressemblants), on
dessine la boîte sur chaque photo avec l'appareil de la photo, et on regarde si elle recouvre les deux rectangles. Les groupes
grandissent du couple le plus sûr au moins sûr ; jamais deux rectangles d'une même photo dans un groupe. Sans Blender.
"""
from __future__ import annotations

import math

import numpy as np

PAS = 0.10
SENS = (0.0, math.pi / 4, math.pi / 2)
CHACUN_MIN = 0.30  # chaque rectangle doit être recouvert au moins à ce point par la place commune…
ENSEMBLE_MIN = 0.45  # …en moyenne à celui-ci…
GARDE_MIN = 0.70  # …et la place commune doit valoir au moins 70 % de ce que chaque rectangle obtient tout seul


def _dedans(x, y, contour):
    c = np.zeros(x.shape, bool)
    for i in range(len(contour)):
        (x1, y1), (x2, y2) = contour[i], contour[(i + 1) % len(contour)]
        if y1 != y2:
            c ^= ((y1 > y) != (y2 > y)) & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return c


def _rotation(deg):
    a, b, c = (math.radians(v) for v in deg)
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def _recouvrements(camera, boite, coins):
    """Pour chaque place (coins : n × 8 × 3), le recouvrement entre la boîte dessinée sur la photo et le rectangle lu."""
    w, h = camera["format"]
    p = (coins - np.array(camera["position"])) @ _rotation(camera["rotation_deg"])  # repère de l'appareil (il regarde vers −z)
    z = -p[..., 2]
    devant = (z > 0.05).all(1)
    z = np.where(z > 0.05, z, 1.0)
    f = camera["focale_mm"] / camera["capteur_mm"]
    dx, dy = camera["decentrement"]
    u = w * (0.5 + f * p[..., 0] / z - dx)
    v = h / 2 - w * (f * p[..., 1] / z - dy)
    x0, x1 = np.clip(u.min(1), 0, w), np.clip(u.max(1), 0, w)
    y0, y1 = np.clip(v.min(1), 0, h), np.clip(v.max(1), 0, h)
    a = boite
    inter = np.clip(np.minimum(x1, a[2]) - np.maximum(x0, a[0]), 0, None) * np.clip(np.minimum(y1, a[3]) - np.maximum(y0, a[1]), 0, None)
    union = (x1 - x0) * (y1 - y0) + (a[2] - a[0]) * (a[3] - a[1]) - inter
    return np.where(devant & (union > 0), inter / np.maximum(union, 1e-6), 0.0).astype(np.float32)


def _places(tailles, pieces, hauteur, suspendu):
    sols = []
    for p in pieces:
        c = np.array(p["contour"], float)
        x, y = np.meshgrid(np.arange(c[:, 0].min(), c[:, 0].max(), PAS), np.arange(c[:, 1].min(), c[:, 1].max(), PAS))
        ok = _dedans(x, y, p["contour"])
        sols.append(np.column_stack([x[ok], y[ok], np.full(ok.sum(), float(p.get("niveau", 0.0)))]))
    sol = np.concatenate(sols)
    tout = []
    for larg, haut, prof in tailles:
        bas = hauteur - haut - 0.02 if suspendu else 0.0
        for t in SENS:
            c, s = math.cos(t), math.sin(t)
            coins = np.array([[dx * c - dy * s, dx * s + dy * c, bas + dz] for dx in (-larg / 2, larg / 2)
                              for dy in (-prof / 2, prof / 2) for dz in (0.0, haut)])
            tout.append(sol[:, None, :] + coins[None])
    return np.concatenate(tout)


def regrouper(objets: dict, atelier: dict) -> list[list[tuple[str, object]]]:
    """objets : {photo: [{numero, categorie, boite, suggestions…}]} → les groupes de (photo, numéro) qui sont le même meuble."""
    photos, pieces = atelier["photos"], atelier["pieces"]
    hauteur = float(atelier.get("hauteur_sous_plafond") or 2.5)
    par_sorte: dict[str, list] = {}
    for nom, liste in objets.items():
        for o in liste:
            if o.get("categorie") and nom in photos:
                par_sorte.setdefault(o["categorie"], []).append((nom, o))
    sortie = []
    for sorte, membres in par_sorte.items():
        tailles = {tuple(round(float(v), 1) for v in s["taille"]) for _n, o in membres for s in (o.get("suggestions") or [])[:2]}
        tailles = sorted(tailles)[:: max(1, len(tailles) // 8)] or [(0.6, 0.8, 0.6)]
        coins = _places(tailles, pieces, hauteur, sorte == "suspension")
        notes = [_recouvrements(photos[n]["camera"], [float(v) for v in o["boite"]], coins) for n, o in membres]
        seul = [float(s.max()) for s in notes]
        groupes = [[i] for i in range(len(membres))]

        def commun(g):
            s = np.stack([notes[i] for i in g])
            m = np.where(s.min(0) >= CHACUN_MIN, s.mean(0), 0.0)
            return float(m.max())

        while True:
            mieux = None
            for a in range(len(groupes)):
                for b in range(a + 1, len(groupes)):
                    g = groupes[a] + groupes[b]
                    if len({membres[i][0] for i in g}) < len(g):
                        continue
                    n = commun(g)
                    if n >= ENSEMBLE_MIN and n >= GARDE_MIN * np.mean([seul[i] for i in g]) and (mieux is None or n > mieux[0]):
                        mieux = (n, a, b)
            if mieux is None:
                break
            _n, a, b = mieux
            groupes[a] += groupes.pop(b)
        sortie += [[(membres[i][0], membres[i][1]["numero"]) for i in g] for g in groupes]
    return sortie
