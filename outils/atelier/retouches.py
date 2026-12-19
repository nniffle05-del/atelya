"""CHANGER LA COULEUR D'UNE SEULE PARTIE D'UN MEUBLE (bouton « Modifier », choix de NT du 19/12/2026 : « Version simple d'abord »).

949 modèles affichés sur 954 sont d'un seul bloc : une matière, une image pour le tissu ET les pieds. On sépare donc les parties
par la COULEUR de cette image : huit couleurs types, regroupées de proche en proche ; on coupe là où l'écart est le plus grand
(le bois d'un côté, le tissu avec ses ombres de l'autre). Puis la partie choisie est repeinte : sa couleur moyenne devient la
couleur voulue, les écarts de clarté (plis, ombres, coutures) restent. Seulement numpy : lu par Blender et par les tests.

LIMITE : deux parties de la MÊME couleur (pieds noirs d'une chaise noire) ne se séparent pas.
"""
from __future__ import annotations

import numpy as np

POIDS_CLARTE = 0.35  # une ombre change la clarté, pas la teinte : la clarté compte moins pour séparer
TYPES = 8
ECART_MIN = 9.0  # en dessous, le meuble n'a qu'une couleur : une seule partie
_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]], np.float32)
_BLANC = np.array([0.9505, 1.0, 1.089], np.float32)
_INV = np.linalg.inv(_M).astype(np.float32)


def lab(rgb):
    """sRGB (0 à 1) → CIELAB."""
    rgb = np.asarray(rgb, np.float32)
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    t = (lin @ _M.T) / _BLANC
    f = np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype(np.float32)


def rgb(c):
    """CIELAB → sRGB (0 à 1), borné."""
    c = np.asarray(c, np.float32)
    y = (c[..., 0] + 16) / 116
    f = np.stack([y + c[..., 1] / 500, y, y - c[..., 2] / 200], -1)
    t = np.where(f > 0.206893, f ** 3, (f - 16 / 116) / 7.787) * _BLANC
    lin = np.clip(t @ _INV.T, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055).astype(np.float32)


def _ecart(a, b):
    d = a - b
    return np.sqrt(POIDS_CLARTE ** 2 * d[..., 0] ** 2 + d[..., 1] ** 2 + d[..., 2] ** 2)


def couleurs_types(echantillon):
    """Les huit couleurs types d'un échantillon de points (n × 3, CIELAB) : d'abord les plus éloignées les unes des autres (un
    petit pied compte autant qu'un grand dossier), puis affinées. Rend (centres, part de chacune)."""
    e = np.asarray(echantillon, np.float32)
    e = e[:: max(1, len(e) // 20000)]
    c = [np.median(e, 0)]
    for _ in range(TYPES - 1):
        d = np.min([_ecart(e, x) for x in c], 0)
        loin = np.argsort(d)[-max(5, len(e) // 400):]  # pas le point le plus loin (un défaut), le milieu des plus loin
        c.append(np.median(e[loin], 0))
    c = np.array(c)
    for _ in range(12):
        qui = np.argmin([_ecart(e, x) for x in c], 0)
        c = np.array([e[qui == k].mean(0) if (qui == k).any() else c[k] for k in range(len(c))])
    qui = np.argmin([_ecart(e, x) for x in c], 0)
    part = np.bincount(qui, minlength=len(c)) / len(e)
    return c[part > 0.001], part[part > 0.001]


def parties(centres, combien=None):
    """Regroupe les couleurs types en parties. combien=None : 2 si un vrai écart les sépare, sinon 1. Rend un numéro par centre."""
    n = len(centres)
    groupe = np.arange(n)
    liens = sorted((float(_ecart(centres[i], centres[j])), i, j) for i in range(n) for j in range(i + 1, n))
    fusions = []
    for d, i, j in liens:
        if groupe[i] != groupe[j]:
            fusions.append((d, groupe.copy()))
            groupe[groupe == groupe[j]] = groupe[i]
    # fusions[k] = l'état AVANT la k-ième fusion : il reste n − k parties
    if combien is None:
        combien = 2 if fusions and fusions[-1][0] > ECART_MIN else 1
    combien = max(1, min(int(combien), n))
    if combien > 1:
        groupe = fusions[n - combien][1]
    _, g = np.unique(groupe, return_inverse=True)
    return g


def part_de(pixels_lab, dedans, dehors):
    """À quel point chaque pixel est de la partie (0 à 1), fondu sur les bords."""
    if not len(dehors):
        return np.ones(pixels_lab.shape[:-1], np.float32)
    a = np.min([_ecart(pixels_lab, np.asarray(x, np.float32)) for x in dedans], 0)
    b = np.min([_ecart(pixels_lab, np.asarray(x, np.float32)) for x in dehors], 0)
    t = np.clip((b / np.maximum(a + b, 1e-4) - 0.42) / 0.16, 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)


def zone(centres, groupe, parts, numero, couleur):
    """La fiche d'une partie repeinte : tout ce qu'il faut pour la refaire à l'identique, à n'importe quelle taille d'image."""
    d = groupe == numero
    p = parts[d] / parts[d].sum()
    clair = np.argsort(-centres[d][:, 0])
    # le repère : la clarté des zones éclairées du tissu (aux deux tiers), pas celle de ses creux
    cumul = np.cumsum(p[clair])
    ref = centres[d][clair][min(int(np.searchsorted(cumul, 0.35)), d.sum() - 1)]
    return {"dedans": np.round(centres[d], 2).tolist(), "dehors": np.round(centres[~d], 2).tolist(),
            "repere": [round(float(v), 2) for v in ref], "couleur": [round(float(v), 4) for v in couleur]}


def repeindre(image, zones, dessins=None):
    """image : h × l × 3 (sRGB, 0 à 1), l'ORIGINALE ; zones : les fiches de `zone`. dessins : pour une zone qui change de matière
    (numéro de la zone : (écart de clarté h × l, part des plis gardée)). Par bandes, pour la mémoire."""
    sortie = np.array(image, np.float32)
    for bande in range(0, len(sortie), 256):
        b = slice(bande, bande + 256)
        orig = lab(image[b])
        c = orig.copy()
        for i, z in enumerate(zones):
            t = part_de(orig, z["dedans"], z["dehors"])
            if not t.any():
                continue
            L0, a0, b0 = z["repere"]
            Lv, av, bv = lab(np.array(z["couleur"], np.float32))
            force = 0.75 * min(1.0, Lv / max(L0, 1.0) + 0.25)
            motif, plis = (dessins or {}).get(i, (None, 1.0))
            L = Lv + (orig[..., 0] - L0) * force * plis
            L = np.clip(L if motif is None else L + motif[b] * min(1.0, 0.4 + Lv / 80), 1.0, 98.5)
            vif = np.clip(L / max(float(Lv), 1.0), 0.45, 1.15)  # dans l'ombre, une couleur est aussi moins vive
            n = np.stack([L, av * vif + (orig[..., 1] - a0) * 0.1, bv * vif + (orig[..., 2] - b0) * 0.1], -1)
            c += t[..., None] * (n - c)
        sortie[b] = np.where((c != orig).any(-1, keepdims=True), rgb(c), image[b])
    return sortie


def couleurs_du_meuble(points_rgb, combien=3):
    """Les vraies couleurs d'un meuble, lues sur ses points de la photo : [{couleur, part}], la plus étendue d'abord. Les
    points clairs de chaque partie comptent (ses creux sont dans l'ombre)."""
    p = lab(points_rgb)
    if len(p) < 50:
        return []
    c, _parts = couleurs_types(p)
    g = parties(c, min(combien, max(1, 1 + sum(1 for k in range(2, combien + 1) if _separees(c, k)))))
    qui = g[np.argmin([_ecart(p, x) for x in c], 0)]
    sortie = []
    for k in range(g.max() + 1):
        q = p[qui == k]
        if len(q) < 0.03 * len(p):
            continue
        clairs = q[q[:, 0] >= np.percentile(q[:, 0], 55)]
        clairs = clairs[clairs[:, 0] <= np.percentile(q[:, 0], 92)] if len(clairs) > 20 else clairs
        sortie.append({"couleur": [round(float(v), 4) for v in rgb(np.median(clairs, 0))], "part": round(len(q) / len(p), 3)})
    return sorted(sortie, key=lambda x: -x["part"])


def _separees(c, k):
    """Y a-t-il k parties vraiment différentes ?"""
    if len(c) < k:
        return False
    g = parties(c, k)
    return min(float(_ecart(a, b)) for i, a in enumerate(c) for j, b in enumerate(c) if g[i] != g[j]) > ECART_MIN
