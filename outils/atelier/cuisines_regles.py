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


def morceaux_du_plan(l, p, trou):
    """Le plan de travail (centré, l × p) en rectangles (cx, cy, l, p) autour du trou de l'évier (x, y, l, p)."""
    if not trou:
        return [(0.0, 0.0, l, p)]
    x0, x1 = max(-l / 2 + 0.02, trou[0] - trou[2] / 2), min(l / 2 - 0.02, trou[0] + trou[2] / 2)
    y0, y1 = max(-p / 2 + 0.03, trou[1] - trou[3] / 2), min(p / 2 - 0.02, trou[1] + trou[3] / 2)
    if x1 - x0 < 0.05 or y1 - y0 < 0.05:
        return [(0.0, 0.0, l, p)]
    rects = [(-l / 2, x0, -p / 2, p / 2), (x1, l / 2, -p / 2, p / 2), (x0, x1, -p / 2, y0), (x0, x1, y1, p / 2)]
    return [((a + b) / 2, (c + d) / 2, b - a, d - c) for a, b, c, d in rects]
