"""LES MATIÈRES SIMPLES DU BOUTON « MODIFIER » : tissu, cuir, bois, métal, dessinées par ce code (19/12/2026). Rien à télécharger.

Un modèle du catalogue n'a qu'une image dépliée en morceaux : y coller un motif donnerait des fils de toutes les tailles et des
coutures partout. On retrouve donc d'abord OÙ est chaque point de l'image sur le vrai meuble (`etaler`, en mètres), puis le motif
est dessiné à sa vraie taille dans l'espace, vu de face, de côté ou de dessus selon la face. Seulement numpy.

LIMITE : l'image d'un canapé a un point tous les 1 à 2 mm ; un fil plus fin ne peut pas y être dessiné.
"""
from __future__ import annotations

import numpy as np

# plis : part des plis et ombres du modèle qui reste ; rugosité et métal : ce que lit Unreal ; relief : pente la plus forte
SORTES = {
    "tissu": {"nom": "Tissu", "plis": 1.0, "rugosite": 0.92, "metal": 0.0, "relief": 0.45},
    "cuir": {"nom": "Cuir", "plis": 0.8, "rugosite": 0.42, "metal": 0.0, "relief": 0.30},
    "bois": {"nom": "Bois", "plis": 0.35, "rugosite": 0.55, "metal": 0.0, "relief": 0.10},
    "metal": {"nom": "Métal", "plis": 0.15, "rugosite": 0.30, "metal": 1.0, "relief": 0.0},
}


def etaler(uv, xyz, cote):
    """uv : n × 3 × 2 et xyz : n × 3 × 3 (mètres), les triangles du meuble. Rend, pour chaque point d'une image cote × cote :
    sa place sur le meuble, l'axe de la face (0, 1, 2), la taille du point en mètres, et s'il sert (les vides : non)."""
    uv, xyz = np.asarray(uv, np.float32), np.asarray(xyz, np.float32)
    t = (uv - np.floor(uv.min(1, keepdims=True) + 1e-6)) * cote
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    aire = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
    n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    reelle = np.linalg.norm(n, axis=1) / 2
    axe_t = np.argmax(np.abs(n), 1).astype(np.uint8)
    pas_t = np.sqrt(reelle / np.maximum(aire, 1e-6)).astype(np.float32)
    place = np.zeros((cote * cote, 3), np.float32)
    axe, pas, plein = np.zeros(cote * cote, np.uint8), np.zeros(cote * cote, np.float32), np.zeros(cote * cote, bool)
    combien = np.ceil(np.minimum(aire, cote * cote) * 3).astype(np.int64) + 1
    coupes = np.searchsorted(np.cumsum(combien), np.arange(0, combien.sum() + 4_000_000, 4_000_000))
    for d, f in zip(coupes[:-1], np.append(coupes[1:-1], len(combien))):
        if f <= d:
            continue
        k = combien[d:f]
        qui = np.repeat(np.arange(d, f), k)
        i = np.arange(len(qui)) - np.repeat(np.cumsum(k) - k, k)
        r, s = (0.5 + i * 0.7548776662) % 1.0, (0.5 + i * 0.5698402910) % 1.0
        hors = r + s > 1
        r, s = np.where(hors, 1 - r, r)[:, None].astype(np.float32), np.where(hors, 1 - s, s)[:, None].astype(np.float32)
        p = t[qui, 0] * (1 - r - s) + t[qui, 1] * r + t[qui, 2] * s
        ou = (p[:, 1].astype(np.int64) % cote) * cote + p[:, 0].astype(np.int64) % cote
        place[ou] = xyz[qui, 0] * (1 - r - s) + xyz[qui, 1] * r + xyz[qui, 2] * s
        axe[ou], pas[ou], plein[ou] = axe_t[qui], pas_t[qui], True
    place, axe, pas, plein = place.reshape(cote, cote, 3), axe.reshape(cote, cote), pas.reshape(cote, cote), plein.reshape(cote, cote)
    for _ in range(4):  # les petits trous, et une marge autour de chaque morceau (sinon un liseré aux coutures)
        for sens, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            v = np.roll(plein, sens, ax) & ~plein
            for m in (place, axe, pas):
                m[v] = np.roll(m, sens, ax)[v]
            plein |= v
    return {"place": place, "axe": axe, "pas": pas, "plein": plein}


def _hasard(x, y, graine):
    v = np.sin(x * 127.1 + y * 311.7 + graine * 74.7) * 43758.5453
    return v - np.floor(v)


def _nuage(x, y, graine):
    """Un hasard doux (0 à 1), une bosse par unité."""
    i, j = np.floor(x), np.floor(y)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    h = lambda a, b: _hasard(i + a, j + b, graine)  # noqa: E731
    return (h(0, 0) * (1 - u) + h(1, 0) * u) * (1 - v) + (h(0, 1) * (1 - u) + h(1, 1) * u) * v


def _grains(x, y, graine):
    """Les petites écailles d'un cuir : 0 dans les sillons, 1 au milieu des grains."""
    i, j = np.floor(x), np.floor(y)
    d1 = np.full(x.shape, 9.0)
    d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            px, py = i + a + _hasard(i + a, j + b, graine), j + b + _hasard(i + a, j + b, graine + 5)
            d = np.hypot(px - x, py - y)
            d2 = np.minimum(d2, np.maximum(d, d1))
            d1 = np.minimum(d1, d)
    e = np.clip((d2 - d1) / 0.25, 0, 1)
    return e * e * (3 - 2 * e)


def dessiner(sorte, carte, choisis):
    """Le motif d'une matière aux points `choisis` (masque h × l). Rend (clarté : écart en L, hauteur : 0 à 1, taille du motif
    en mètres, écart de rugosité), chacun h × l (0 ailleurs)."""
    ou = choisis & carte["plein"]
    forme = ou.shape
    clarte, hauteur, brillance = np.zeros(forme, np.float32), np.zeros(forme, np.float32), np.zeros(forme, np.float32)
    if not ou.any():
        return clarte, hauteur, 1.0, brillance
    p, axe = carte["place"][ou].astype(np.float64), carte["axe"][ou]
    pas = float(np.median(carte["pas"][ou]))
    # deux directions sur la face : u à l'horizontale, v vers le haut (ou la profondeur sur un dessus)
    u = np.where(axe == 0, p[:, 1], p[:, 0])
    v = np.where(axe == 2, p[:, 1], p[:, 2])
    if sorte == "tissu":
        t = max(0.004, 3.2 * pas)  # un fil ; jamais plus fin que ce que l'image peut montrer
        x, y = u / t, v / t
        dessus = (np.floor(x) + np.floor(y)) % 2 == 0
        h = np.where(dessus, np.abs(np.sin(np.pi * x)), np.abs(np.sin(np.pi * y)))
        chine = _nuage(x * 0.9, y * 0.25, 1) * np.where(dessus, 1, 0) + _nuage(x * 0.25, y * 0.9, 2) * np.where(dessus, 0, 1)
        c, b = (h - 0.6) * 5 + (chine - 0.5) * 7, 0 * h
    elif sorte == "cuir":
        t = max(0.005, 4.5 * pas)
        h = _grains(u / t, v / t, 3)
        large = _nuage(u / 0.12, v / 0.12, 4)
        c, b = (h - 0.8) * 5 + (large - 0.5) * 5, (0.8 - h) * 0.15 + (large - 0.5) * 0.1
    elif sorte == "bois":
        # le fil du bois : vers le haut pour des pieds ou des montants, sinon dans la longueur du meuble
        etendue = np.percentile(p, 98, 0) - np.percentile(p, 2, 0)
        fil = 2 if np.mean(axe == 2) < 0.25 else int(np.argmax(etendue[:2]))
        autres = [k for k in range(3) if k != fil]
        le_long = p[:, fil]
        travers = np.where(axe == autres[0], p[:, autres[1]], p[:, autres[0]]) + 0.37 * axe
        t = max(0.002, 1.5 * pas)
        onde = travers + 0.012 * (_nuage(le_long / 0.25, travers / 0.06, 6) - 0.5)
        veine = 0.6 * _nuage(onde / 0.011, le_long / 0.6, 7) + 0.4 * _nuage(onde / 0.004, le_long / 0.35, 11)
        fin = _nuage(onde / t, le_long / 0.05, 8)
        h = fin
        c, b = (veine - 0.5) * 11 + (fin - 0.5) * 5, (0.5 - veine) * 0.1
    else:
        t = 1.0
        h = 0 * u
        c, b = (_nuage(u / 0.2, v / 0.2, 9) - 0.5) * 2, (_nuage(u / 0.003, v / 0.15, 10) - 0.5) * 0.08
    clarte[ou], hauteur[ou], brillance[ou] = c, h, b
    return clarte, hauteur, t, brillance


def relief(sorte, carte, hauteur, choisis):
    """Les pentes du motif (x, y) telles que les lit la lumière, à ajouter à l'image du relief du modèle."""
    force = SORTES[sorte]["relief"]
    if not force:
        return np.zeros((*hauteur.shape, 2), np.float32)
    pentes = []
    for ax in (1, 0):
        d = (np.roll(hauteur, -1, ax) - np.roll(hauteur, 1, ax)) / 2
        for sens in (1, -1):  # pas de pente entre deux morceaux de l'image qui ne se touchent pas sur le meuble
            saut = np.abs(np.roll(carte["place"], sens, ax) - carte["place"]).max(-1) > 4 * np.maximum(carte["pas"], 1e-5)
            d[saut | ~np.roll(choisis, sens, ax)] = 0
        pentes.append(np.where(choisis, -d, 0))
    return np.clip(np.stack(pentes, -1) * force * 2, -force, force).astype(np.float32)
