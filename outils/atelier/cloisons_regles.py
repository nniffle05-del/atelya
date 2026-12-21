"""Le tracé d'une cloison, vu de dessus : accrochage aux murs, angles droits. Se calcule sans Blender (tests/test_cloisons.py).
Un point = (x, y) en mètres ; un côté = (point, point)."""
import math

PRES_D_UN_MUR = 0.20  # un bout à moins de 20 cm d'un mur y est collé
PRESQUE_DROIT = 12.0  # en degrés : au-dessous, la cloison se met d'équerre avec les murs
COTE_FIABLE = 0.60  # un tout petit côté (un renfoncement) ne donne pas de direction
DANS_LE_MUR = 0.012  # un bout collé entre d'un centimètre dans le mur : aucun jour entre les deux


def sur_le_cote(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(1e-12, dx * dx + dy * dy)))
    return a[0] + dx * t, a[1] + dy * t


def accrocher(p, cotes, pres=PRES_D_UN_MUR):
    """Le point du mur le plus proche s'il est tout près, sinon le point lui-même."""
    q = min((sur_le_cote(p, a, b) for a, b in cotes), key=lambda q: math.dist(p, q), default=None)
    return q if q is not None and math.dist(p, q) <= pres else tuple(p)


def redresser(a, b, cotes):
    """b déplacé pour que a → b soit parallèle ou perpendiculaire au mur dont il est déjà presque d'équerre."""
    long = math.dist(a, b)
    if long < 1e-6:
        return b
    angle, meilleur = math.atan2(b[1] - a[1], b[0] - a[0]), None
    for c, d in cotes:
        if math.dist(c, d) < COTE_FIABLE:
            continue
        ecart = math.remainder(math.atan2(d[1] - c[1], d[0] - c[0]) - angle, math.pi / 2)
        if meilleur is None or abs(ecart) < abs(meilleur):
            meilleur = ecart
    if meilleur is None or abs(meilleur) > math.radians(PRESQUE_DROIT):
        return b
    long *= math.cos(meilleur)
    return a[0] + long * math.cos(angle + meilleur), a[1] + long * math.sin(angle + meilleur)


def jusqu_au_mur(a, b, cotes, pres=PRES_D_UN_MUR):
    """b avancé ou reculé, dans la même direction, pour toucher le mur s'il en est tout près."""
    long = math.dist(a, b)
    if long < 1e-6:
        return b
    ux, uy, trouves = (b[0] - a[0]) / long, (b[1] - a[1]) / long, []
    for c, d in cotes:
        ex, ey = d[0] - c[0], d[1] - c[1]
        det = ux * -ey + uy * ex
        if abs(det) < 1e-9:
            continue
        t = ((c[0] - a[0]) * -ey + (c[1] - a[1]) * ex) / det
        s = (ux * (c[1] - a[1]) - uy * (c[0] - a[0])) / det
        if -1e-6 <= s <= 1 + 1e-6 and t > 0.05 and abs(t - long) <= pres:
            trouves.append(t)
    if not trouves:
        return b
    t = min(trouves, key=lambda t: abs(t - long))
    return a[0] + ux * t, a[1] + uy * t


def bout(a, souris, cotes):
    """L'arrivée de la cloison qui part de `a`, d'après la place de la souris."""
    return jusqu_au_mur(a, redresser(a, souris, cotes), cotes)


def touche_un_mur(p, cotes):
    return any(math.dist(p, sur_le_cote(p, a, b)) < 0.02 for a, b in cotes)


def entrer_dans_les_murs(a, b, cotes):
    long = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / long, (b[1] - a[1]) / long
    ea, eb = (DANS_LE_MUR if touche_un_mur(p, cotes) else 0.0 for p in (a, b))
    return (a[0] - ux * ea, a[1] - uy * ea), (b[0] + ux * eb, b[1] + uy * eb)


def faces(x, y, angle, longueur, epaisseur):
    """Les deux grandes faces d'une cloison : [(a, b, normale vers l'extérieur)]."""
    c, s, l, e = math.cos(angle), math.sin(angle), longueur / 2, epaisseur / 2
    return [((x - c * l - s * e * k, y - s * l + c * e * k), (x + c * l - s * e * k, y + s * l + c * e * k), (-s * k, c * k)) for k in (1, -1)]


def identifiant(longueur, epaisseur, hauteur, matiere):
    return f"cloison-{longueur:.3f}-{epaisseur:.3f}-{hauteur:.3f}-{matiere}"


def lire(ident):
    """(longueur, épaisseur, hauteur, matière) d'un identifiant, ou None si ce n'est pas une cloison."""
    if not str(ident).startswith("cloison-"):
        return None
    _c, l, e, h, matiere = ident.split("-", 4)
    return float(l), float(e), float(h), matiere
