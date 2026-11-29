"""UNE CAMÉRA N'EST JAMAIS DANS UN MEUBLE NI DANS UN MUR (29/11/2026).

Pourquoi : pour comparer le film (ou une image de Blender) à une photo du client, la caméra est posée à la place de l'appareil
de cette photo. Cette place est connue à 0,3-0,5 m près (calage), parfois fausse (un relevé fait à la main met l'appareil de la
photo 10 d'app-002 DANS un mur) : quand elle tombe dans la boîte d'un meuble ou dans un mur, la vue est noire ou faite de
l'intérieur d'un caisson, et ne dit plus rien. Ici la caméra est alors déplacée LE MOINS POSSIBLE, à l'horizontale, jusqu'à une
place libre (à 10 cm au moins de tout objet et de tout mur, dans une pièce) d'où le regard n'est pas bouché ; sa hauteur, son
cap et son zoom ne changent pas. Une caméra qui n'est dans rien n'est JAMAIS touchée (un photographe collé à un plan de travail
est une vraie place : app-002 photo 09).

C'est un garde-fou pour REGARDER (vues du film, planches de Blender) : les fiches des appareils ne sont pas modifiées, et la
pose des sols et des meubles garde les appareils du calage.

Les boîtes sont celles du contrôle des collisions (moteur/collisions.py) : rectangle tourné vu de dessus, du bas au haut de
l'objet ; les objets plats (tapis) ne comptent pas ; une porte ou une fenêtre est un trou dans son mur (un appareil tenu sur le
seuil d'une porte n'est pas « dans le mur »).
"""
from __future__ import annotations

import math

import numpy as np

from moteur import collisions
from moteur.camera_photo import axes

VERSION = "0.1.0"
BOUCHE = 0.35  # m : un objet plus près que cela du regard bouche l'image
GRILLE = (32, 20)  # rayons lancés sur la largeur et la hauteur de l'image (la mesure)
GRILLE_RAPIDE = (12, 8)  # … pour comparer des places candidates
LIBRE_M = 0.10  # m entre la caméra déplacée et tout objet ou mur
RAYON_MAX = 1.0  # m : au-delà, la place de l'appareil est trop fausse pour être devinée ; la caméra reste où elle est
PAS = 0.05
CANDIDATES = 24  # places libres les plus proches dont on compare le regard


def boites(logement: dict) -> list[dict]:
    """Toutes les boîtes solides : meubles et équipements, murs (avec leurs trous)."""
    hsp = float(logement.get("hauteur_sous_plafond") or 2.5)
    sortie = []
    for m in logement.get("meubles", []):
        if collisions.famille(m) == "plat":
            continue
        z0, z1 = collisions.hauteurs(m)
        sortie.append({"quoi": f"{m['categorie']} {m.get('id', '')}".strip(), "sorte": "objet", "rect": collisions.rect_du_meuble(m),
                       "z": (z0, z1), "objet": m})
    ouv = {}
    for o in logement.get("ouvertures", []):
        ouv.setdefault(o["mur"], []).append(o)
    for w in logement.get("murs", []):
        r = collisions.rect_du_mur(w)
        if r is None:
            continue
        sortie.append({"quoi": f"mur {w['id']}", "sorte": "mur", "rect": r, "z": (0.0, float(w.get("hauteur") or hsp)),
                       "trous": ouv.get(w["id"], []), "debut": np.asarray(w["debut"], float), "L": r.h1 * 2})
    return sortie


def dedans(p: np.ndarray, b: dict, marge: float = 0.0) -> bool:
    r = b["rect"]
    d = p[:2] - r.c
    return (abs(float(d @ r.e1)) <= r.h1 + marge and abs(float(d @ r.e2)) <= r.h2 + marge
            and b["z"][0] - marge <= p[2] <= b["z"][1] + marge)


def distance(p: np.ndarray, b: dict) -> float:
    r = b["rect"]
    d = p[:2] - r.c
    dx = max(0.0, abs(float(d @ r.e1)) - r.h1)
    dy = max(0.0, abs(float(d @ r.e2)) - r.h2)
    dz = max(0.0, b["z"][0] - p[2], p[2] - b["z"][1])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def dans_un_trou(b: dict, q: np.ndarray) -> bool:
    """Le point q (sur ou dans un mur) tombe-t-il dans une porte ou une fenêtre de ce mur ?"""
    if b["sorte"] != "mur":
        return False
    s = float((q[:2] - b["debut"]) @ b["rect"].e1)
    for o in b["trous"]:
        a0, a1 = float(o.get("allege") or 0.0), float(o.get("allege") or 0.0) + float(o["hauteur"])
        if o["position"] - 0.02 <= s <= o["position"] + o["largeur"] + 0.02 and a0 - 0.02 <= q[2] <= a1 + 0.02:
            return True
    return False


def premier_choc(p: np.ndarray, v: np.ndarray, b: dict) -> float | None:
    """Distance le long du rayon p + t v (v unitaire) jusqu'à l'entrée dans la boîte (0 si p est dedans) ; None sinon."""
    r = b["rect"]
    o = np.array([float((p[:2] - r.c) @ r.e1), float((p[:2] - r.c) @ r.e2), p[2]])
    w = np.array([float(v[:2] @ r.e1), float(v[:2] @ r.e2), v[2]])
    lo, hi = np.array([-r.h1, -r.h2, b["z"][0]]), np.array([r.h1, r.h2, b["z"][1]])
    t0, t1 = 0.0, math.inf
    for k in range(3):
        if abs(w[k]) < 1e-12:
            if o[k] < lo[k] or o[k] > hi[k]:
                return None
            continue
        a, c = (lo[k] - o[k]) / w[k], (hi[k] - o[k]) / w[k]
        a, c = min(a, c), max(a, c)
        t0, t1 = max(t0, a), min(t1, c)
        if t0 > t1:
            return None
    return t0


def dans_quoi(p: np.ndarray, bs: list[dict], marge: float = 0.0) -> list[str]:
    """Les boîtes qui contiennent le point (un point dans le trou d'une porte ou d'une fenêtre n'est pas dans son mur)."""
    return [b["quoi"] for b in bs if dedans(p, b, marge) and not dans_un_trou(b, p)]


def part_bouchee(cam: dict, larg: int, haut: int, bs: list[dict], grille: tuple[int, int] = GRILLE, detail: dict | None = None) -> float:
    """Part de l'image dont le premier objet touché par le regard est à moins de BOUCHE m (les trous des portes et des fenêtres
    ne bouchent pas). `detail` (facultatif) reçoit la part bouchée par chaque objet."""
    p = np.array([cam["x"], cam["y"], cam["z"]], float)
    vue, droite, hautv = axes(float(cam["cap"]), float(cam.get("tangage", 0.0)))
    f, u0, v0 = float(cam["f"]), float(cam.get("u0", larg / 2)), float(cam.get("v0", haut / 2))
    proches = [b for b in bs if distance(p, b) <= BOUCHE]  # (les autres ne peuvent pas boucher)
    bouche, n = 0, grille[0] * grille[1]
    for i in range(grille[0]):
        for j in range(grille[1]):
            u, w = (i + 0.5) * larg / grille[0], (j + 0.5) * haut / grille[1]
            v = vue + (u - u0) / f * droite - (w - v0) / f * hautv
            v = v / np.linalg.norm(v)
            mieux = None
            for b in proches:
                t = premier_choc(p, v, b)
                if t is None or t > BOUCHE:
                    continue
                if b["sorte"] == "mur" and dans_un_trou(b, p + v * max(t, 0.0) + v * 0.01):
                    continue
                if mieux is None or t < mieux[0]:
                    mieux = (t, b["quoi"])
            if mieux is not None:
                bouche += 1
                if detail is not None:
                    detail[mieux[1]] = detail.get(mieux[1], 0) + 1 / n
    return bouche / n


def _dans_une_piece(p: np.ndarray, logement: dict) -> bool:
    from moteur.sol_a_plat import piece_de

    return piece_de([float(p[0]), float(p[1])], logement.get("pieces", [])) is not None


def liberer(cam: dict, larg: int, haut: int, logement: dict, bs: list[dict] | None = None) -> tuple[dict, str | None]:
    """La caméra, et la raison de son déplacement (None si elle n'a pas bougé). Elle ne bouge que si elle est DANS un objet ou
    dans un mur : alors la place libre la plus proche (à l'horizontale, RAYON_MAX au plus) d'où le regard est le moins bouché ;
    à regard égal, la plus proche. Sans place libre à moins d'un mètre : inchangée (et la raison le dit)."""
    bs = boites(logement) if bs is None else bs
    p = np.array([cam["x"], cam["y"], cam["z"]], float)
    pris = dans_quoi(p, bs)
    if not pris:
        return cam, None
    libres = []
    for k in range(1, int(RAYON_MAX / PAS) + 1):
        for j in range(16):
            a = 2 * math.pi * j / 16
            q = np.array([p[0] + math.cos(a) * PAS * k, p[1] + math.sin(a) * PAS * k, p[2]])
            if not dans_quoi(q, bs, LIBRE_M) and _dans_une_piece(q, logement):
                libres.append((PAS * k, q))
        if len(libres) >= CANDIDATES:
            break
    if not libres:
        return cam, f"dans {pris[0]}, sans place libre à moins de {RAYON_MAX:.0f} m : laissée où elle est"
    mieux = None
    for d, q in libres[:CANDIDATES]:
        essai = {**cam, "x": round(float(q[0]), 3), "y": round(float(q[1]), 3)}
        note = (round(part_bouchee(essai, larg, haut, bs, GRILLE_RAPIDE), 2), d)
        if mieux is None or note < mieux[0]:
            mieux = (note, essai)
    return mieux[1], f"elle était dans {pris[0]} : déplacée de {mieux[0][1] * 100:.0f} cm"


def liberer_la_fiche(fiche: dict, logement: dict) -> tuple[dict, dict[str, str]]:
    """La fiche des appareils des photos avec chaque caméra libérée (la fiche reçue n'est pas modifiée), et {photo: raison}
    pour celles qui étaient dans un objet ou dans un mur."""
    bs = boites(logement)
    cameras, raisons = {}, {}
    for nom, e in fiche.get("cameras", {}).items():
        cam = e.get("camera") or e
        if "x" not in cam:
            cameras[nom] = e
            continue
        libre, raison = liberer(cam, int(e.get("largeur", 1206)), int(e.get("hauteur", 800)), logement, bs)
        if raison:
            raisons[nom] = raison
        cameras[nom] = {**e, "camera": libre} if "camera" in e else libre
    return {**fiche, "cameras": cameras}, raisons
