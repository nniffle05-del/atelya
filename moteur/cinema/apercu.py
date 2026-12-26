"""L'APERÇU DU FILM en quelques secondes : des images très simples (des boîtes de couleur), sans Blender ni Unreal (22/12/2026).

Pourquoi : un film coûte une vingtaine de minutes de calcul, et la note du contrôleur ne voit pas tout (essai raté du 22/12 sur
app-004 : la note montait, la salle de bains avait disparu du film). Une planche d'une image toutes les demi-secondes se regarde
en dix secondes : on voit où la caméra a le nez sur un mur, ce qu'elle montre de chaque pièce, ce qu'elle oublie.

Chaque mur, vitre, battant de porte et meuble est une boîte ; chaque pixel suit son regard jusqu'à la première boîte. Les
dimensions, l'objectif, la hauteur et la plongée sont ceux du film : seul l'habillage manque.
"""
from __future__ import annotations

import colorsys
import math

import numpy as np

from moteur import realisateur as rz
from moteur.cinema.navigation import BATTANT_EP, battants_de, battants_du_vol, etendue, portes_ouvertes

HAUT_PORTE_M = 2.05
MUR, VITRE, PORTE, PLAFOND = (222, 220, 216), (150, 190, 230), (196, 178, 150), (240, 240, 238)
SOLS = ((178, 142, 104), (168, 152, 128), (150, 160, 150), (184, 150, 126), (156, 142, 160), (170, 160, 118))
DEDANS = (200, 40, 40)  # la caméra est DANS une boîte : tout rouge, on ne peut pas le manquer


def _boite(a, b, ep, bas, haut, couleur) -> dict:
    a, b = np.asarray(a, float), np.asarray(b, float)
    long = float(np.linalg.norm(b - a))
    u = (b - a) / max(long, 1e-9)
    return {"c": (a + b) / 2, "u": u, "demi": (long / 2, ep / 2), "bas": bas, "haut": haut, "couleur": couleur}


def _couleur(nom: str) -> tuple[int, int, int]:
    """Une couleur par sorte de meuble, toujours la même (le nom sans son numéro)."""
    sorte = str(nom).rstrip("0123456789_- ")
    teinte = (sum(ord(c) * (i + 7) for i, c in enumerate(sorte)) * 0.6180339887) % 1.0
    return tuple(int(255 * v) for v in colorsys.hsv_to_rgb(teinte, 0.45, 0.78))


def boites(logement: dict, ids_ouvertes: set, portes: list[dict] | None = None) -> list[dict]:
    """Le logement en boîtes : murs coupés par leurs ouvertures, allèges et linteaux, vitres, portes fermées, battants, meubles."""
    hsp = float(logement.get("hauteur_sous_plafond") or 2.5)
    par_mur: dict = {}
    for o in logement.get("ouvertures", []):
        par_mur.setdefault(o["mur"], []).append(o)
    sortie = []
    for m in logement["murs"]:
        a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        long = float(np.linalg.norm(b - a))
        if long < 1e-6:
            continue
        d, ep, debut = (b - a) / long, float(m["epaisseur"]), 0.0
        for o in sorted(par_mur.get(m["id"], []), key=lambda o: o["position"]):
            s, e = float(o["position"]), float(o["position"]) + float(o["largeur"])
            if s > debut:
                sortie.append(_boite(a + d * debut, a + d * s, ep, 0.0, hsp, MUR))
            p, q = a + d * s, a + d * e
            if o["type"] in ("fenetre", "porte_fenetre"):
                bas = float(o.get("allege") or (0.9 if o["type"] == "fenetre" else 0.0))
                haut = min(hsp, bas + float(o.get("hauteur") or (1.25 if o["type"] == "fenetre" else 2.15)))
                sortie.append(_boite(p, q, 0.04, bas, haut, VITRE))
            else:
                bas, haut = float(o.get("allege") or 0.0), min(hsp, float(o.get("hauteur") or HAUT_PORTE_M) + float(o.get("allege") or 0.0))
                if o["type"] == "porte" and o["id"] not in ids_ouvertes:
                    sortie.append(_boite(p, q, 0.05, 0.0, haut, PORTE))
            if bas > 0:
                sortie.append(_boite(p, q, ep, 0.0, bas, MUR))
            if haut < hsp:
                sortie.append(_boite(p, q, ep, haut, hsp, MUR))
            debut = max(debut, e)
        if debut < long:
            sortie.append(_boite(a + d * debut, b, ep, 0.0, hsp, MUR))
    for p in portes_ouvertes(logement) if portes is None else battants_du_vol(logement, portes):
        for coins in (np.asarray(b, float) for b in (battants_de(p) if p["id"] in ids_ouvertes else [])):
            sortie.append(_boite((coins[0] + coins[3]) / 2, (coins[1] + coins[2]) / 2, BATTANT_EP, 0.0, HAUT_PORTE_M, PORTE))
    for m in rz.meubles_du_logement(logement):
        coins = rz._rectangle_meuble(m)
        bas, haut = etendue(m)
        sortie.append(_boite((coins[1] + coins[2]) / 2, (coins[0] + coins[3]) / 2, float(np.linalg.norm(coins[0] - coins[3])),
                             bas, haut, _couleur(m.get("categorie") or m.get("meuble") or m.get("id") or "?")))
    return sortie


def image(logement: dict, liste: list[dict], xy, z: float, cap: float, tangage: float, largeur: int = 240, hauteur: int = 135,
          focale_mm: float = 18.0) -> np.ndarray:
    """Une image du film (H × L × 3, rouge-vert-bleu) depuis `xy`, à `z` m du sol, vers `cap`, penchée de `tangage` degrés."""
    f = largeur / 36.0 * focale_mm
    x, y = np.meshgrid(np.arange(largeur) + 0.5 - largeur / 2, np.arange(hauteur) + 0.5 - hauteur / 2)
    c, t = math.radians(cap), math.radians(tangage)
    avant = np.array([math.cos(c) * math.cos(t), math.sin(c) * math.cos(t), math.sin(t)])
    droite = np.array([math.sin(c), -math.cos(c), 0.0])
    haut_im = np.cross(droite, avant)
    d = (avant[None, None] * f + x[..., None] * droite - y[..., None] * haut_im).reshape(-1, 3)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    o = np.array([float(xy[0]), float(xy[1]), float(z)])
    hsp = float(logement.get("hauteur_sous_plafond") or 2.5)
    # le sol (une couleur par pièce) et le plafond, puis les boîtes par-dessus
    loin = np.where(d[:, 2] < 0, -o[2] / d[:, 2], (hsp - o[2]) / d[:, 2])
    couleur = np.where((d[:, 2] < 0)[:, None], np.array(SOLS[0], float), np.array(PLAFOND, float))
    sol = o[:2] + d[:, :2] * loin[:, None]
    for k, p in enumerate(logement["pieces"]):
        if len(p.get("contour") or []) >= 3:
            couleur[(d[:, 2] < 0) & _dans(sol, np.asarray(p["contour"], float))] = SOLS[k % len(SOLS)]
    for b in liste:
        u, v = b["u"], np.array([-b["u"][1], b["u"][0]])
        w = o[:2] - b["c"]
        origine = np.array([w @ u, w @ v, o[2] - (b["bas"] + b["haut"]) / 2])
        demi = np.array([b["demi"][0], b["demi"][1], max(1e-3, (b["haut"] - b["bas"]) / 2)])
        if (np.abs(origine) < demi).all():
            return np.full((hauteur, largeur, 3), DEDANS, np.uint8)
        dl = np.stack([d[:, :2] @ u, d[:, :2] @ v, d[:, 2]], 1)
        dl = np.where(np.abs(dl) < 1e-9, 1e-9, dl)
        t1, t2 = (-demi - origine) / dl, (demi - origine) / dl
        entre, sort = np.minimum(t1, t2), np.maximum(t1, t2).min(1)
        axe = entre.argmax(1)
        entre = entre[np.arange(len(axe)), axe]
        touche = (entre > 0) & (entre <= sort) & (entre < loin)
        loin[touche] = entre[touche]
        # un côté plus sombre que l'autre, le dessus plus clair : les volumes se lisent
        couleur[touche] = np.array(b["couleur"], float) * np.array([0.80, 0.92, 1.0])[axe[touche], None]
    couleur *= (1.0 - 0.10 * np.clip(loin / 6.0, 0, 1))[:, None]
    return np.clip(couleur, 0, 255).astype(np.uint8).reshape(hauteur, largeur, 3)


def _dans(points: np.ndarray, contour: np.ndarray) -> np.ndarray:
    dedans = np.zeros(len(points), bool)
    x, y = points[:, 0], points[:, 1]
    for (x1, y1), (x2, y2) in zip(contour, np.roll(contour, -1, 0)):
        if y1 != y2:
            dedans ^= ((y1 > y) != (y2 > y)) & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return dedans


def planche(logement: dict, vol: dict, chemin, pas_s: float = 0.5, colonnes: int = 8, largeur: int = 240) -> int:
    """La planche du film (une image toutes les `pas_s` secondes, avec l'heure du film et la pièce où est la caméra) ; renvoie
    le nombre d'images."""
    import cv2

    from moteur.cinema.controle import _piece_de, par_image
    from moteur.cinema.reglages import IPS
    from moteur.images import ecrire_image

    f = par_image(vol["trajet"])
    portes = vol.get("portes_ouvertes", [])
    liste = boites(logement, {p["id"] for p in portes}, portes)
    instants = list(range(0, len(f["x"]), max(1, int(round(pas_s * IPS)))))
    hauteur, bandeau = int(round(largeur * 9 / 16)), 18
    lignes = (len(instants) + colonnes - 1) // colonnes
    grande = np.full((lignes * (hauteur + bandeau + 4), colonnes * (largeur + 4), 3), 24, np.uint8)
    for n, k in enumerate(instants):
        vue = image(logement, liste, (f["x"][k], f["y"][k]), f["z"][k], f["cap"][k], f["tangage"][k], largeur, hauteur,
                    float(vol["trajet"].get("focale_mm") or 18.0))
        y, x = (n // colonnes) * (hauteur + bandeau + 4), (n % colonnes) * (largeur + 4)
        grande[y + bandeau:y + bandeau + hauteur, x:x + largeur] = vue[..., ::-1]
        cv2.putText(grande, f"{k / IPS:.1f} s  {_piece_de(logement, (f['x'][k], f['y'][k])) or 'porte'}", (x + 4, y + bandeau - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (235, 235, 235), 1, cv2.LINE_AA)
    ecrire_image(chemin, grande)
    return len(instants)
