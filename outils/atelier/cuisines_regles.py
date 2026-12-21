"""Le tracé d'une rangée de cuisine le long d'un mur, vu de dessus. Se calcule sans Blender (tests/test_cuisines.py).
Une droite de mur = {"u", "n", "c", "t0", "t1"} : u le long du mur, n vers l'intérieur, c = distance signée, t0..t1 = l'étendue.
Un point (x, y) devient (t, s) : t le long du mur, s = l'écart au mur."""
import json
import math

PRES = 0.12  # un bout à moins de 12 cm d'un angle, d'un retour de mur ou d'une rangée y est collé
LOIN = 0.80  # un clic au milieu des meubles compte pour le mur derrière eux
DEBORD = 0.02  # le plan de travail dépasse des façades
GENRES = {"bas": {"p": 0.60, "h": 0.90, "z": 0.0}, "haut": {"p": 0.37, "h": 0.80, "z": 1.45}, "colonne": {"p": 0.60, "h": 2.20, "z": 0.0}}
ELEMENTS = {"bas": {"p": "Porte", "t": "Tiroirs", "o": "Étagères", "v": "Vide (appareil)"},
            "haut": {"p": "Porte", "o": "Étagères", "v": "Vide (appareil)"},
            "colonne": {"b": "Portes, coupe basse", "h": "Portes, coupe haute", "f": "Place d'un four", "o": "Étagères"}}


def droite(a, b, n):
    u = (-n[1], n[0])
    t = sorted(p[0] * u[0] + p[1] * u[1] for p in (a, b))
    return {"u": u, "n": tuple(n), "c": a[0] * n[0] + a[1] * n[1], "t0": t[0], "t1": t[1]}


def fusionner(droites):
    """Un mur coupé en deux par la limite de deux pièces redevient un seul mur."""
    sortie = []
    for d in sorted(droites, key=lambda d: d["t0"]):
        for e in sortie:
            if d["n"][0] * e["n"][0] + d["n"][1] * e["n"][1] > 0.999 and abs(d["c"] - e["c"]) < 0.03 and d["t0"] - e["t1"] < 0.06:
                e["t1"] = max(e["t1"], d["t1"])
                break
        else:
            sortie.append(dict(d))
    return sortie


def ts(d, p):
    return p[0] * d["u"][0] + p[1] * d["u"][1], p[0] * d["n"][0] + p[1] * d["n"][1] - d["c"]


def point(d, t, s):
    return d["u"][0] * t + d["n"][0] * (d["c"] + s), d["u"][1] * t + d["n"][1] * (d["c"] + s)


def ecart(d, p):
    t, s = ts(d, p)
    return math.hypot(max(d["t0"] - t, 0.0, t - d["t1"]), s)


def choisir_le_mur(p, q, droites):
    """Le mur de la rangée qui va de p à q : tout près de p, et dans la direction du trait."""
    pres = [d for d in droites if ecart(d, p) <= LOIN] or sorted(droites, key=lambda d: ecart(d, p))[:1]
    return max(pres, key=lambda d: abs(ts(d, q)[0] - ts(d, p)[0]) - ecart(d, p) / 2, default=None)


def etendue(d, coins):
    """(t0, t1, s0, s1) d'un rectangle vu depuis le mur d."""
    v = [ts(d, p) for p in coins]
    return min(x[0] for x in v), max(x[0] for x in v), min(x[1] for x in v), max(x[1] for x in v)


def tracer(p, q, droites, sommets, voisins, prof):
    """La rangée de p à q : (droite, début, fin). `sommets` = angles des pièces ; `voisins` = rectangles des rangées déjà là, qu'elle
    ne traverse pas (elle s'arrête contre elles)."""
    d = choisir_le_mur(p, q, droites)
    if d is None:
        return None
    zones = [e for e in (etendue(d, c) for c in voisins) if e[3] > 0.03 and e[2] < prof - 0.03]
    crans = [t for t, s in (ts(d, v) for v in sommets) if -0.03 <= s <= prof + 0.03] + [t for e in zones for t in e[:2]]

    def coller(t):
        c = min(crans, key=lambda c: abs(c - t), default=t)
        return c if abs(c - t) <= PRES else t
    a, b = sorted((coller(ts(d, p)[0]), coller(ts(d, q)[0])))
    for e in zones:
        if e[1] <= a + 1e-3 or e[0] >= b - 1e-3:
            continue
        a, b = max(((a, min(b, e[0])), (max(a, e[1]), b)), key=lambda i: i[1] - i[0])
    return (d, a, b) if b - a > 0.05 else (d, a, a)


def coins(x, y, angle, largeur, prof, devant=0.0):
    """Les quatre coins d'une rangée centrée en (x, y) ; `devant` : ce qui dépasse à l'avant (-y du meuble)."""
    c, s = math.cos(angle), math.sin(angle)
    return [(x + c * u - s * v, y + s * u + c * v) for u, v in ((-largeur / 2, -prof / 2 - devant), (largeur / 2, -prof / 2 - devant),
                                                                (largeur / 2, prof / 2), (-largeur / 2, prof / 2))]


def caches(rangee, voisins):
    """(à gauche, à droite) : la longueur de façade cachée par une rangée qui part en angle devant celle-ci. Rangées = dict x, y,
    angle, l, p."""
    x, y, angle, l, prof = (rangee[k] for k in ("x", "y", "angle", "l", "p"))
    c, s, g, dr = math.cos(angle), math.sin(angle), 0.0, 0.0
    for v in voisins:
        loc = [((px - x) * c + (py - y) * s, -(px - x) * s + (py - y) * c) for px, py in coins(v["x"], v["y"], v["angle"], v["l"], v["p"])]
        t0, t1, avant = min(p[0] for p in loc), max(p[0] for p in loc), max(p[1] for p in loc)
        if not -prof / 2 - 0.10 <= avant <= -prof / 2 + 0.03 or t1 < -l / 2 + 0.02 or t0 > l / 2 - 0.02:
            continue
        if t0 <= -l / 2 + 0.06:
            g = max(g, t1 + l / 2 + DEBORD)
        elif t1 >= l / 2 - 0.06:
            dr = max(dr, l / 2 - t0 + DEBORD)
    return (0.0, 0.0) if g + dr > l - 0.15 else (round(g, 3), round(dr, 3))


def elements(ancien, nombre, genre):
    """La suite des éléments ramenée à `nombre` (le dernier se répète)."""
    ancien = "".join(e for e in ancien if e in ELEMENTS[genre]) or {"bas": "t", "haut": "p", "colonne": "h"}[genre]
    return (ancien + ancien[-1] * nombre)[:max(1, nombre)]


def suivant(suite, rang, genre):
    cles = list(ELEMENTS[genre])
    return suite[:rang] + cles[(cles.index(suite[rang]) + 1) % len(cles)] + suite[rang + 1:]


def identifiant(p):
    q = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in p.items() if v not in (None, 0.0, 0)}
    return "cuisine-" + json.dumps(q, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def lire(ident):
    return json.loads(ident[8:]) if str(ident).startswith("cuisine-{") else None


def les_trous(tr):
    """Les découpes d'un plan : chacune (x, y, l, p, profondeur de la cuve, arrondi des coins). (Avant le 21/12 au soir : une seule, à plat.)"""
    if not tr:
        return []
    return [list(t) + [0.0] * (6 - len(t)) for t in (tr if isinstance(tr[0], (list, tuple)) else [tr])]


def morceaux_du_plan(l, p, tr):
    """Le plan de travail (centré, l × p) en rectangles (cx, cy, l, p) autour des découpes ; des coins ronds se suivent par petites tranches
    (le rebord de l'évier les cache)."""
    tranches = []  # (x0, x1, y0, y1) : les vides, de gauche à droite
    fin = -l / 2 + 0.005
    for x, y, tl, tp, _prof, r in sorted(les_trous(tr)):
        r = min(max(r, 0.0), tl / 2, tp / 2)
        pas = [r * (1 - math.cos(math.pi / 2 * k / 7)) for k in range(8)] if r > 0.015 else [0.0]
        xs = [x - tl / 2 + d for d in pas] + [x + tl / 2 - d for d in reversed(pas)]
        for k, (a, b) in enumerate(zip(xs, xs[1:])):
            d = min(r, max(b - (x - tl / 2) if k < len(pas) - 1 else 0.0, (x + tl / 2) - a if k >= len(pas) else 0.0) or r)
            demi = tp / 2 - r + math.sqrt(max(r * r - (r - d) ** 2, 0.0))
            a, b = max(a, fin), min(b, l / 2 - 0.005)
            y0, y1 = max(-p / 2 + 0.01, y - demi), min(p / 2 - 0.002, y + demi)
            if b - a > 1e-4 and y1 - y0 > 1e-3:
                tranches.append((a, b, y0, y1))
                fin = b
    if not tranches:
        return [(0.0, 0.0, l, p)]
    rects, x = [], -l / 2
    for a, b, y0, y1 in tranches:
        if a - x > 1e-4:
            rects.append((x, a, -p / 2, p / 2))
        rects += [(a, b, -p / 2, y0), (a, b, y1, p / 2)]
        x = b
    rects.append((x, l / 2, -p / 2, p / 2))
    return [((a + b) / 2, (c + d) / 2, b - a, d - c) for a, b, c, d in rects]


def rebord(points):
    """D'un évier ou d'une plaque (points (x, y, z) vus de dessus), la hauteur où il s'appuie sur le plan : le dessous de sa partie la plus large.
    Un appareil aux côtés droits (cuve sans rebord) descend jusqu'à son dessus. Rend (hauteur, sans rebord ?)."""
    (x0, y0, bas), (x1, y1, _h) = points.min(0), points.max(0)
    ex, ey = 0.04 * (x1 - x0), 0.04 * (y1 - y0)
    cotes = [points[points[:, 0] < x0 + ex], points[points[:, 0] > x1 - ex], points[points[:, 1] < y0 + ey], points[points[:, 1] > y1 - ey]]
    dessous, dessus = max(float(c[:, 2].min()) for c in cotes), min(float(c[:, 2].max()) for c in cotes)
    if dessous - bas < 0.02 and dessus - dessous > 0.05:
        return dessus - 0.002, True
    return dessous, False


def trou_de_la_cuve(points, z, droit=False):
    """La découpe (x0, x1, y0, y1, profondeur, arrondi) pour laisser passer ce qui descend sous le rebord, ou None (une plaque plate)."""
    cuve = points[points[:, 2] < z - 0.0005]  # (la gorge d'un rebord descend parfois à peine sous son bord)
    if len(cuve) < 3 or z - float(points[:, 2].min()) < 0.015:
        return None
    (x0, y0), (x1, y1) = cuve[:, :2].min(0), cuve[:, :2].max(0)
    if droit:
        x0, y0, x1, y1 = x0 + 0.002, y0 + 0.002, x1 - 0.002, y1 - 0.002
    else:  # (un peu de jeu, sans jamais dépasser du rebord)
        (bx0, by0), (bx1, by1) = points[:, :2].min(0), points[:, :2].max(0)
        x0, y0, x1, y1 = max(x0 - 0.003, bx0 + 0.005), max(y0 - 0.003, by0 + 0.005), min(x1 + 0.003, bx1 - 0.005), min(y1 + 0.003, by1 - 0.005)
    a, b = (x1 - x0) / 2, (y1 - y0) / 2
    dx, dy = cuve[:, 0] - (x0 + x1) / 2, cuve[:, 1] - (y0 + y1) / 2
    coin = min(a + b - float((sx * dx + sy * dy).max()) for sx in (-1, 1) for sy in (-1, 1)) / (2 - math.sqrt(2))
    return float(x0), float(x1), float(y0), float(y1), z - float(points[:, 2].min()), float(min(max(coin - 0.01, 0.0), a, b))
