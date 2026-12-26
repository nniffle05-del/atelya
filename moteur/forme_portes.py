"""LA FORME D'UNE PORTE D'APRÈS SON DESSIN : du relief, pas une boîte (26/12/2026, chantier « portes et moulures »).

Pourquoi. Atelya n'avait qu'UNE porte : un battant plat blanc cassé, deux petites boîtes en guise de poignées, un encadrement
plat (moteur/habillage._porte). Décision de NT, 26/12/2026 : chaque porte est DESSINÉE d'après la photo du client (panneaux,
vitre, couleur, poignée, encadrement) ; elle garde sa place, sa taille et son sens. Une porte se reconnaît à l'ombre de ses
moulures : il faut un vrai relief, que des boîtes posées les unes sur les autres ne donnent pas.

Moyen. Le dessin (moteur/logement.DessinPorte) est en PARTS du battant ; ici il devient des FACES en mètres, sans Blender :
  - le battant : une plaque de 4 cm percée à la place de chaque panneau ; du bord du trou, la moulure descend par bandes
    successives (son PROFIL : de combien elle rentre, de combien elle descend), coupées d'onglet dans les angles, jusqu'au
    fond du panneau ou jusqu'à la vitre ; la même chose sur l'autre face ;
  - la poignée : quelques formes tournées ou tirées le long d'un chemin (rosace, béquille, bouton, plaque) ;
  - l'encadrement : un profil tiré le long des deux montants et de la traverse, coupé d'onglet dans les deux angles.
Chaque pièce est FERMÉE (chaque arête sert à deux faces exactement) : pas de fente par où passerait la lumière.

Repère d'un battant : u le long du battant, des GONDS vers la poignée ; v vers le haut ; w vers celui qui regarde la face avant.
Une face est la liste de ses points, vue de dehors dans le sens inverse des aiguilles d'une montre.

    battant(dessin, largeur, hauteur)       → {"battant": faces, "vitre": faces, "vitre_depolie": faces}
    poignee(genre)                          → faces, autour de l'axe de la poignée, posées sur la face avant
    chambranle(genre, …)                    → faces d'un encadrement, posées sur un mur
    coudre(faces)                           → (points, faces en numéros de points, matière de chaque face), sans fente
    poser(faces, origine, du, dw)           → les mêmes faces dans le logement
"""
from __future__ import annotations

import math

VERSION = "0.1.0"

EPAISSEUR = 0.04  # m : épaisseur d'un battant (la même que moteur.habillage.EPAISSEUR_PORTE)
BISEAU = 0.0015  # m : le bord d'un battant peint n'est jamais une arête vive, il accroche la lumière
EPAISSEUR_VITRE = 0.005
PRISE_DE_LA_VITRE = 0.004  # m : la vitre entre de 4 mm sous la moulure
SEGMENTS = 4  # morceaux d'un quart de rond (22,5° chacun : le lissage de Blender les efface)
SEGMENTS_ARC = 16  # morceaux du haut cintré d'un panneau
SEGMENTS_ROND = 24  # morceaux d'un cercle (poignée)
PART_DE_MOULURE = 0.42  # une moulure ne prend jamais plus de cette part du petit côté de son panneau

Point3 = tuple[float, float, float]
Face = list[Point3]


def _quart(d0: float, h0: float, d1: float, h1: float, creux: bool = False, n: int = SEGMENTS) -> list[tuple[float, float]]:
    """Un quart de rond de (d0, h0) à (d1, h1), sans son premier point. Bombé : il part à plat et finit d'aplomb ; `creux` : il
    part d'aplomb et finit à plat."""
    sortie = []
    for i in range(1, n + 1):
        a = math.pi / 2 * i / n
        en_d, en_h = (1 - math.cos(a), math.sin(a)) if creux else (math.sin(a), 1 - math.cos(a))
        sortie.append((d0 + (d1 - d0) * en_d, h0 + (h1 - h0) * en_h))
    return sortie


# Le PROFIL d'une moulure : (de combien on est rentré dans le panneau, hauteur par rapport à la face du battant), en mètres, du
# bord du panneau vers son centre. Le dernier point est le niveau du fond. Valeurs courantes des portes de logement en France.
PROFILS: dict[str, list[tuple[float, float]]] = {
    # le panneau en retrait, une petite marche puis un quart de rond : la porte « à panneaux » ordinaire
    "creux": [(0.0012, -0.0025), (0.0040, -0.0025), *_quart(0.0040, -0.0025, 0.0135, -0.0105)],
    # la même moulure, et le centre du panneau remonte en pente douce (la plate-bande des portes anciennes en bois)
    "plate_bande": [(0.0012, -0.0025), (0.0040, -0.0025), *_quart(0.0040, -0.0025, 0.0135, -0.0105), (0.0200, -0.0105),
                    (0.0550, -0.0040), (0.0556, -0.0020)],
    # la grande moulure des portes haussmanniennes : elle dépasse du battant avant de descendre dans le panneau
    "grand_cadre": [(0.0006, 0.0035), *_quart(0.0006, 0.0035, 0.0090, 0.0110, creux=True), (0.0130, 0.0110),
                    *_quart(0.0130, 0.0110, 0.0225, 0.0035), *_quart(0.0225, 0.0035, 0.0330, -0.0045, creux=True),
                    (0.0342, -0.0075), (0.0400, -0.0105)],
    # une baguette rapportée sur une porte plate
    "baguette": [(0.0006, 0.0030), *_quart(0.0006, 0.0030, 0.0075, 0.0080, creux=True), *_quart(0.0075, 0.0080, 0.0165, 0.0030),
                 (0.0200, 0.0030), (0.0206, 0.0)],
    # le tour d'une vitre : la moulure descend jusqu'à elle (le dernier point est posé au nu de la vitre par _profil)
    "vitre": [(0.0012, -0.0025), (0.0035, -0.0025), *_quart(0.0035, -0.0025, 0.0110, -0.0115)],
    # une fine rainure en V d'une porte plate (rainures_en_metres)
    "rainure": [(0.0019, -0.0025)],
}
PROFILS["vitre_depolie"] = PROFILS["vitre"]
VITRES = ("vitre", "vitre_depolie")
# La largeur de la moulure de chaque profil (le reste d'une plate-bande est la pente de son panneau) : une moulure lue plus large, ou
# plus fine, sur la photo est la même à une autre taille, relief compris, dans les limites d'un battant de 4 cm.
LARGEURS_DE_MOULURE = {"creux": 0.0135, "plate_bande": 0.0135, "grand_cadre": 0.0400, "baguette": 0.0206, "vitre": 0.0110, "vitre_depolie": 0.0110}
AGRANDIR = (0.5, 4.0)
SAILLIE_MAX, CREUX_MAX = 0.018, 0.0135  # m : ce dont elle dépasse du battant au plus, et ce dont elle y descend au plus


# --------------------------------------------------------------------------------------------------- outils à plat (u, v)


def _contour(u0: float, u1: float, v0: float, v1: float, cintre: float = 0.0) -> list[tuple[float, float]]:
    """Le tour d'un panneau, dans le sens inverse des aiguilles d'une montre depuis son coin bas du côté des gonds ; `cintre` :
    la montée de l'arc de son haut (un arc de cercle, plein cintre au plus)."""
    cintre = min(cintre, (u1 - u0) / 2, v1 - v0)
    if cintre < 0.005:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    demi, milieu = (u1 - u0) / 2, (u0 + u1) / 2
    rayon = (demi ** 2 + cintre ** 2) / (2 * cintre)
    ouverture = math.asin(min(1.0, demi / rayon))
    arc = [(milieu + rayon * math.sin(ouverture * (1 - 2 * i / SEGMENTS_ARC)),
            v1 - rayon + rayon * math.cos(ouverture * (1 - 2 * i / SEGMENTS_ARC))) for i in range(SEGMENTS_ARC + 1)]
    arc[0], arc[SEGMENTS_ARC // 2], arc[-1] = (u1, v1 - cintre), (milieu, v1), (u0, v1 - cintre)
    return [(u0, v0), (u1, v0), *arc]


def _rentrer(contour: list[tuple[float, float]], d: float) -> list[tuple[float, float]]:
    """Le même contour (convexe, sens inverse des aiguilles d'une montre) rentré de d : chaque angle est coupé d'onglet."""
    sortie = []
    n = len(contour)
    for i in range(n):
        a, b, c = contour[i - 1], contour[i], contour[(i + 1) % n]
        l1, l2 = math.dist(a, b), math.dist(b, c)
        n1 = (-(b[1] - a[1]) / l1, (b[0] - a[0]) / l1)
        n2 = (-(c[1] - b[1]) / l2, (c[0] - b[0]) / l2)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        sortie.append((b[0] + (n1[0] + n2[0]) * k, b[1] + (n1[1] + n2[1]) * k))
    return sortie


def _a(contour, w: float) -> Face:
    return [(u, v, w) for u, v in contour]


def _bande(dehors: Face, dedans: Face) -> list[Face]:
    """L'anneau de faces entre deux boucles de même nombre de points : `dedans` est la suivante vers le centre, ou plus loin."""
    n = len(dehors)
    return [[dehors[i], dehors[(i + 1) % n], dedans[(i + 1) % n], dedans[i]] for i in range(n)]


def _face_percee(u0: float, u1: float, v0: float, v1: float, trous: list[list[tuple[float, float]]], w: float) -> list[Face]:
    """Une face plate (à la hauteur w) percée de trous : des rectangles entre les bords des trous ; au-dessus d'un arc, les
    deux coins sont remplis par des triangles."""
    cadres = [(min(p[0] for p in t), max(p[0] for p in t), min(p[1] for p in t), max(p[1] for p in t)) for t in trous]
    us = sorted({u0, u1, *(v for c in cadres for v in c[:2])})
    vs = sorted({v0, v1, *(v for c in cadres for v in c[2:])})
    faces = []
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            m, k = (a + b) / 2, (c + d) / 2
            if not any(g < m < h and i < k < j for g, h, i, j in cadres):
                faces.append([(a, c, w), (b, c, w), (b, d, w), (a, d, w)])
    for t, (g, h, _, j) in zip(trous, cadres):
        if len(t) > 4:  # (haut cintré : les points de l'arc vont du bord de la poignée à celui des gonds, le milieu au sommet)
            arc = t[2:]
            sommet = len(arc) // 2
            for p, q in zip(arc[:sommet], arc[1:sommet + 1]):
                faces.append([(h, j, w), (*q, w), (*p, w)])
            for p, q in zip(arc[sommet:], arc[sommet + 1:]):
                faces.append([(g, j, w), (*q, w), (*p, w)])
    return [f for f in faces if _aire(f) > 1e-10]


def _aire(f: Face) -> float:
    n = _normale(f)
    return math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) / 2


def _normale(f: Face) -> Point3:
    """La normale de la face (deux fois son aire), par la somme de ses côtés : juste aussi avec des points alignés."""
    x = y = z = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(f, f[1:] + f[:1]):
        x += (y0 - y1) * (z0 + z1)
        y += (z0 - z1) * (x0 + x1)
        z += (x0 - x1) * (y0 + y1)
    return x, y, z


def derriere(faces: list[Face]) -> list[Face]:
    """Les mêmes faces sur l'autre côté du battant (w changé de signe, retournées pour regarder dehors)."""
    return [[(u, v, -w) for u, v, w in reversed(f)] for f in faces]


def _boite(u0, u1, v0, v1, w0, w1) -> list[Face]:
    return prisme(_contour(u0, u1, v0, v1), w0, w1)


def prisme(contour, w0: float, w1: float, biseau: float = 0.0) -> list[Face]:
    """Un contour à plat tiré de w0 à w1, ses arêtes de devant cassées de `biseau`."""
    pied, haut = _a(contour, w0), _a(contour, w1 - biseau)
    faces = [pied[::-1], *_bande(pied, haut)]
    if biseau:
        devant = _a(_rentrer(contour, biseau), w1)
        return [*faces, *_bande(haut, devant), devant]
    return [*faces, haut]


# ---------------------------------------------------------------------------------------------------------- le battant


def _profil(genre: str, largeur: float, hauteur: float, moulure: float = 0.0) -> list[tuple[float, float]]:
    """La moulure de ce panneau, à la largeur lue sur la photo (`moulure`, m ; 0 : celle de son genre), serrée s'il est étroit. Celle
    d'une vitre descend jusqu'au nu de la vitre."""
    p = PROFILS[genre]
    if moulure and genre in LARGEURS_DE_MOULURE:
        sienne = LARGEURS_DE_MOULURE[genre]
        k = min(max(moulure / sienne, AGRANDIR[0]), AGRANDIR[1])
        saillie, creux = max(h for _, h in p), -min(h for _, h in p)
        en_haut, en_bas = min(k, SAILLIE_MAX / saillie) if saillie > 0 else k, min(k, CREUX_MAX / creux) if creux > 0 else k
        p = [(d * k if d <= sienne else d + sienne * (k - 1), h * (en_haut if h > 0 else en_bas)) for d, h in p]
    k = min(1.0, PART_DE_MOULURE * min(largeur, hauteur) / p[-1][0])
    p = [(d * k, h) for d, h in p]
    return [*p, (p[-1][0] + 0.0004, -(EPAISSEUR - EPAISSEUR_VITRE) / 2)] if genre in VITRES else p


def carreaux(p: dict) -> list[dict]:
    """Une vitre à petits bois → ses carreaux, chacun un panneau vitré ; tout autre panneau reste seul. Un arc reste sur les
    carreaux du haut s'il n'y a pas de petit bois debout (sinon le haut est construit droit). La moulure des petits bois reste fine :
    celle que l'on lit sur la photo fait le tour de la vitre entière."""
    if p["genre"] not in VITRES or not (p.get("montants") or p.get("traverses")):
        return [p]
    us = [p["debut"], *(v for m in sorted(p.get("montants") or []) for v in m), p["fin"]]
    vs = [p["bas"], *(v for t in sorted(p.get("traverses") or []) for v in t), p["haut"]]
    colonnes, rangs = list(zip(us[0::2], us[1::2])), list(zip(vs[0::2], vs[1::2]))
    return [{"debut": a, "fin": b, "bas": c, "haut": d, "genre": p["genre"],
             "cintre": min(p.get("cintre") or 0.0, d - c) if len(colonnes) == 1 and d == rangs[-1][1] else 0.0}
            for a, b in colonnes for c, d in rangs if b - a > 1e-6 and d - c > 1e-6]


BORD_MIN = 0.012  # m : ce qui reste toujours de battant au bord et entre deux panneaux


RAINURE = (0.005, 0.0025)  # m : une rainure d'un battant plat (largeur, profondeur)


def rainures_en_metres(debout: list[float], couchees: list[float], largeur: float, hauteur: float) -> list[dict]:
    """Les fines rainures d'une porte plate, d'un bord à l'autre du battant (elles s'arrêtent à 4 mm : on ne le voit pas)."""
    b, r = 0.004, RAINURE[0] / 2
    places = [(u * largeur - r, u * largeur + r, b, hauteur - b) for u in sorted(debout) if BORD_MIN < u * largeur < largeur - BORD_MIN] \
        + [(b, largeur - b, v * hauteur - r, v * hauteur + r) for v in sorted(couchees) if BORD_MIN < v * hauteur < hauteur - BORD_MIN]
    return [{"u0": u0, "u1": u1, "v0": v0, "v1": v1, "genre": "rainure", "cintre": 0.0} for u0, u1, v0, v1 in places]


def panneaux_en_metres(panneaux: list[dict], largeur: float, hauteur: float) -> list[dict]:
    """Les panneaux d'un dessin (parts du battant) en mètres, petits bois découpés en carreaux ; ceux qui sont trop petits pour
    porter leur moulure sont laissés de côté, et aucun ne touche le bord du battant."""
    sortie = []
    for p in panneaux:
        for c in carreaux(p):
            u0, u1 = max(c["debut"] * largeur, BORD_MIN), min(c["fin"] * largeur, largeur - BORD_MIN)
            v0, v1 = max(c["bas"] * hauteur, BORD_MIN), min(c["haut"] * hauteur, hauteur - BORD_MIN)
            if u1 - u0 >= 0.03 and v1 - v0 >= 0.03:
                sortie.append({"u0": u0, "u1": u1, "v0": v0, "v1": v1, "genre": c["genre"], "cintre": (c.get("cintre") or 0.0) * hauteur,
                               "moulure": (c.get("moulure") or 0.0) * largeur})
    return sortie


def battant(panneaux: list[dict], largeur: float, hauteur: float, debout: tuple = (), couchees: tuple = ()) -> dict[str, list]:
    """Un battant de `largeur` × `hauteur` mètres, son bord des gonds en u = 0, son bas en v = 0, au milieu de son épaisseur en
    w = 0. `panneaux` : ceux du dessin, en parts ; `debout`, `couchees` : ses fines rainures (parts). Rend {"battant":
    [(face, 0 devant / 1 derrière)], "vitre": [face], "vitre_depolie": [face]}."""
    e = EPAISSEUR / 2
    tour = _contour(0.0, largeur, 0.0, hauteur)
    devant = _bande(_a(tour, e - BISEAU), _a(_rentrer(tour, BISEAU), e))
    vitres: dict[str, list[Face]] = {"vitre": [], "vitre_depolie": []}
    trous, jours = [], []
    for p in panneaux_en_metres(panneaux, largeur, hauteur) + rainures_en_metres(list(debout), list(couchees), largeur, hauteur):
        contour = _contour(p["u0"], p["u1"], p["v0"], p["v1"], p["cintre"])
        trous.append(contour)
        avant = _a(contour, e)
        profil = _profil(p["genre"], p["u1"] - p["u0"], p["v1"] - p["v0"], p.get("moulure", 0.0))
        for d, h in profil:
            boucle = _a(_rentrer(contour, d), e + h)
            devant += _bande(avant, boucle)
            avant = boucle
        if p["genre"] in VITRES:
            jours += _bande(avant, [(u, v, -w) for u, v, w in avant])  # le tour du trou, dans l'épaisseur de la vitre
            vitres[p["genre"]] += prisme(_rentrer(contour, profil[-1][0] - PRISE_DE_LA_VITRE), -EPAISSEUR_VITRE / 2, EPAISSEUR_VITRE / 2)
        else:
            devant.append(avant)
    devant += _face_percee(BISEAU, largeur - BISEAU, BISEAU, hauteur - BISEAU, trous, e)
    chant = [f[::-1] for f in _bande(_a(tour, e - BISEAU), _a(tour, -(e - BISEAU)))]
    return {"battant": [*((f, 0) for f in devant), *((f, 0) for f in chant), *((f, 0) for f in jours),
                        *((f, 1) for f in derriere(devant))], **vitres}


# --------------------------------------------------------------------------------------------------------- les poignées


def _cercle(rayon: float, w: float, au: float = 0.0, av: float = 0.0, aplati: float = 1.0) -> Face:
    return [(au + rayon * math.cos(2 * math.pi * i / SEGMENTS_ROND), av + rayon * aplati * math.sin(2 * math.pi * i / SEGMENTS_ROND), w)
            for i in range(SEGMENTS_ROND)]


def _tourner(profil: list[tuple[float, float]], aplati: float = 1.0) -> list[Face]:
    """Une forme tournée autour de l'axe w : `profil` = (rayon, hauteur) du pied au bout ; `aplati` : son diamètre debout, en
    part de son diamètre couché."""
    boucles = [_cercle(r, w, aplati=aplati) for r, w in profil]
    faces = [boucles[0][::-1]]
    for a, b in zip(boucles, boucles[1:]):
        faces += _bande(a, b)
    return [*faces, boucles[-1]]


def _tirer(chemin: list[Point3], demi_epaisseur: float, demi_hauteur: float, bout_rond: bool = True) -> list[Face]:
    """Une barre à section ovale tirée le long d'un chemin du plan (u, w) ; `demi_hauteur` : selon v."""
    def direction(i: int) -> Point3:
        a, b = chemin[max(0, i - 1)], chemin[min(len(chemin) - 1, i + 1)]
        n = math.dist(a, b)
        return (b[0] - a[0]) / n, (b[1] - a[1]) / n, (b[2] - a[2]) / n

    def boucle(c: Point3, t: Point3, k: float) -> Face:
        cote = (t[2], 0.0, -t[0])  # v × t : à plat, en travers du chemin
        return [(c[0] + cote[0] * k * demi_epaisseur * math.cos(a), c[1] + k * demi_hauteur * math.sin(a),
                 c[2] + cote[2] * k * demi_epaisseur * math.cos(a)) for a in (2 * math.pi * i / SEGMENTS_ROND for i in range(SEGMENTS_ROND))]

    boucles = [boucle(c, direction(i), 1.0) for i, c in enumerate(chemin)]
    if bout_rond:
        t, c = direction(len(chemin) - 1), chemin[-1]
        for a in (math.pi / 8, math.pi / 4, 3 * math.pi / 8):
            avance = demi_epaisseur * math.sin(a)
            boucles.append(boucle((c[0] + t[0] * avance, c[1], c[2] + t[2] * avance), t, math.cos(a)))
    faces = [boucles[0][::-1]]
    for a, b in zip(boucles, boucles[1:]):
        faces += _bande(a, b)
    return [*faces, boucles[-1]]


def _rectangle_arrondi(l: float, h: float, rayon: float, n: int = 6) -> list[tuple[float, float]]:
    centres = [(l / 2 - rayon, -h / 2 + rayon, -90), (l / 2 - rayon, h / 2 - rayon, 0), (-l / 2 + rayon, h / 2 - rayon, 90),
               (-l / 2 + rayon, -h / 2 + rayon, 180)]
    return [(cu + rayon * math.cos(math.radians(a0 + 90 * i / n)), cv + rayon * math.sin(math.radians(a0 + 90 * i / n)))
            for cu, cv, a0 in centres for i in range(n + 1)]


AXE_DE_LA_POIGNEE = 0.05  # m : du bord libre du battant à l'axe de la poignée (serrure ordinaire)
SAILLIE = 0.045  # m : de la face du battant au milieu d'une béquille
LONGUEUR_BEQUILLE = 0.115


def _bequille(depart: float) -> list[Face]:
    """La béquille : elle sort de la rosace (ou de la plaque), tourne et file vers les gonds."""
    r = 0.012
    coude = [(-r + r * math.cos(a), 0.0, SAILLIE - r + r * math.sin(a)) for a in (math.pi / 2 * i / 4 for i in range(5))]
    return _tirer([(0.0, 0.0, depart), *coude, (-LONGUEUR_BEQUILLE, 0.0, SAILLIE)], 0.0080, 0.0095)


def poignee(genre: str) -> list[Face]:
    """Une poignée, son axe en (0, 0), posée sur la face avant (w = 0), les gonds du côté des u négatifs."""
    rosace = [(0.026, 0.0), (0.026, 0.0065), (0.0245, 0.0085), (0.010, 0.0090)]
    if genre == "bequille":
        return [*_tourner(rosace), *_bequille(0.0085)]
    if genre == "bequille_plaque":
        plaque = [[(u, v - 0.055, w) for u, v, w in f] for f in prisme(_rectangle_arrondi(0.042, 0.225, 0.020), 0.0, 0.007, 0.0015)]
        return [*plaque, *_bequille(0.0065)]
    if genre in ("bouton_rond", "bouton_ovale"):
        boule = [(0.0105, 0.0085), (0.0105, 0.030)] + [(max(0.0105, 0.0285 * math.sin(a)), 0.0500 - 0.0195 * math.cos(a))
                                                        for a in (math.pi * i / 12 for i in range(2, 12))] + [(0.004, 0.0694)]
        return [*_tourner(rosace), *_tourner(boule, aplati=1.0 if genre == "bouton_rond" else 0.68)]
    if genre == "barre":
        barre = _tirer([(0.0, 0.0, 0.0), (0.0, 0.0, SAILLIE)], 0.007, 0.007, bout_rond=False)
        return [*[[(u, v + dv, w) for u, v, w in f] for dv in (-0.13, 0.13) for f in barre],
                *[[(-v, u, w + SAILLIE) for u, v, w in f] for f in _boite(-0.17, 0.17, -0.0075, 0.0075, -0.0075, 0.0075)]]
    if genre == "cuvette":
        return prisme(_rectangle_arrondi(0.045, 0.12, 0.022), 0.0, 0.002, 0.001)
    return []


# Ce que chaque poignée couvre au-dessous et au-dessus de son axe (m) : une rosette de clé n'y entre pas (a_l_ecart).
HAUTEUR_DES_POIGNEES = {"bequille": (0.026, 0.026), "bequille_plaque": (0.1675, 0.0575), "bouton_rond": (0.029, 0.029),
                        "bouton_ovale": (0.026, 0.026), "barre": (0.17, 0.17), "cuvette": (0.06, 0.06), "aucune": (0.0, 0.0)}
RAYON_DE_SERRURE = 0.0255
ENTRE_ROSETTES = 0.006  # m : ce qui reste entre deux pièces de serrurerie


def a_l_ecart(genre: str, axe: float, serrures: list[float]) -> list[float]:
    """Les hauteurs des serrures, poussées juste ce qu'il faut pour ne toucher ni la poignée (`genre`, son axe à la hauteur `axe`), ni
    l'une l'autre : leur hauteur est lue à un ou deux centimètres près sur la photo, et deux rosettes l'une dans l'autre se verraient."""
    dessous, dessus = HAUTEUR_DES_POIGNEES[genre]
    pris = [(axe - dessous, axe + dessus)] if dessous else []
    ecart, sortie = RAYON_DE_SERRURE + ENTRE_ROSETTES, []
    for s in sorted(serrures, key=lambda s: abs(s - axe)):
        sens = 1 if s > axe else -1  # une serrure au-dessus de la poignée y reste
        for bas, haut in sorted(pris, key=lambda p: sens * p[0]):
            if bas - ecart < s < haut + ecart:
                s = haut + ecart if sens > 0 else bas - ecart
        pris.append((s - RAYON_DE_SERRURE, s + RAYON_DE_SERRURE))
        sortie.append(s)
    return sorted(sortie)


def serrure() -> list[Face]:
    """Une rosette de clé, de verrou ou de condamnation : un disque et son cylindre, l'axe en (0, 0)."""
    return [*_tourner([(RAYON_DE_SERRURE, 0.0), (RAYON_DE_SERRURE, 0.0065), (0.0240, 0.0085)]), *_tourner([(0.0085, 0.0080), (0.0085, 0.0125), (0.0075, 0.0135)])]


def judas() -> list[Face]:
    """L'œil d'une porte d'entrée : une petite bague."""
    return _tourner([(0.0130, 0.0), (0.0130, 0.0035), (0.0105, 0.0050), (0.0060, 0.0035)])


# ------------------------------------------------------------------------------------------------------ l'encadrement

# Le profil d'un encadrement : (place dans sa largeur, 0 = bord de la porte, 1 = bord extérieur ; saillie sur le mur en m).
PROFILS_CHAMBRANLE: dict[str, list[tuple[float, float]]] = {
    "plat": [(0.0, 0.0), (0.0, 0.0185), (0.022, 0.0200), (0.978, 0.0200), (1.0, 0.0185), (1.0, 0.0)],
    "moulure": [(0.0, 0.0), (0.0, 0.0090), *_quart(0.0, 0.0090, 0.10, 0.0140, creux=True), (0.14, 0.0140), (0.15, 0.0115),
                (0.52, 0.0115), (0.53, 0.0140), *_quart(0.53, 0.0140, 0.72, 0.0240, creux=True), (0.94, 0.0240), (1.0, 0.0220),
                (1.0, 0.0)],
}


def chambranle(genre: str, interieur: tuple[float, float], haut: float, pied: float, largeurs: tuple[float, float, float]) -> list[Face]:
    """L'encadrement d'une porte sur la face avant d'un mur (w = 0 : le nu du mur). `interieur` : ses deux bords du côté de la
    porte (u) ; `haut` : le bas de sa traverse ; `pied` : le sol ; `largeurs` : (montant du côté des u négatifs, montant de
    l'autre côté, traverse), chacune à la place qu'il y a. Les trois morceaux sont coupés d'onglet dans les angles."""
    profil = PROFILS_CHAMBRANLE[genre]
    (g, d), (lg, ld, lh) = interieur, largeurs
    chemins = [[(g - s * lg, pied, w), (g - s * lg, haut + s * lh, w), (d + s * ld, haut + s * lh, w), (d + s * ld, pied, w)]
               for s, w in profil]
    faces = []
    n = len(chemins)
    for i in range(n):
        a, b = chemins[i], chemins[(i + 1) % n]
        faces += [[a[k], a[k + 1], b[k + 1], b[k]] for k in range(3)]
    return [*faces, [c[0] for c in chemins], [c[3] for c in reversed(chemins)]]


# ------------------------------------------------------------------------------------------------- coudre et poser


def coudre(faces: list, pas: float = 1e-6, fermer: bool = True) -> tuple[list[Point3], list[list[int]], list[int]]:
    """Des faces séparées à une forme FERMÉE : (points, faces en numéros de points, matière de chaque face). Les points confondus
    n'en font plus qu'un ; quand le coin d'une face tombe au milieu du côté d'une autre, ce côté reçoit le point (sinon une
    fente d'un cheveu, qui scintille). `faces` : des faces, ou des couples (face, numéro de matière). `fermer` : faux pour une
    nappe dont les bords sont libres (le motif d'une moulure : des milliers de bords, dont aucun n'a de voisin)."""
    numeros: dict[tuple[int, int, int], int] = {}
    points: list[Point3] = []
    sortie, matieres = [], []
    for f in faces:
        f, matiere = f if isinstance(f, tuple) else (f, 0)
        suite = []
        for p in f:
            cle = tuple(round(c / pas) for c in p)
            if cle not in numeros:
                numeros[cle] = len(points)
                points.append(tuple(p))
            if not suite or suite[-1] != numeros[cle]:
                suite.append(numeros[cle])
        if len(suite) > 1 and suite[0] == suite[-1]:
            suite.pop()
        if len(suite) >= 3:
            sortie.append(suite)
            matieres.append(matiere)
    cotes = {(a, b) for f in sortie for a, b in zip(f, f[1:] + f[:1])}
    seuls = {(a, b) for a, b in cotes if (b, a) not in cotes}
    candidats = {p for c in seuls for p in c}
    if candidats and fermer:
        for k, f in enumerate(sortie):
            complet = []
            for a, b in zip(f, f[1:] + f[:1]):
                complet.append(a)
                if (a, b) in seuls:
                    complet += _sur_le_cote(points, a, b, candidats)
            sortie[k] = complet
    return points, sortie, matieres


def _sur_le_cote(points: list[Point3], a: int, b: int, candidats: set[int], ecart: float = 2e-6) -> list[int]:
    """Les points qui tombent sur le côté (a, b), de a vers b."""
    (ax, ay, az), (bx, by, bz) = points[a], points[b]
    d = (bx - ax, by - ay, bz - az)
    n2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2
    trouves = []
    for p in candidats:
        if p in (a, b):
            continue
        q = points[p]
        v = (q[0] - ax, q[1] - ay, q[2] - az)
        t = (v[0] * d[0] + v[1] * d[1] + v[2] * d[2]) / n2
        if 0.0 < t < 1.0 and math.dist(q, (ax + d[0] * t, ay + d[1] * t, az + d[2] * t)) < ecart:
            trouves.append((t, p))
    return [p for _, p in sorted(trouves)]


def poser(faces: list, origine: Point3, du: tuple[float, float], dw: tuple[float, float]) -> list:
    """Les faces d'un repère de porte (u, v, w) posées dans le logement : `origine` = la place du point (0, 0, 0), `du` et `dw` =
    les directions de u et de w à plat (unitaires, d'équerre). Quand le repère est retourné, les faces le sont aussi : elles
    regardent toujours dehors."""
    retourne = du[0] * dw[1] - du[1] * dw[0] > 0  # u × v · w, avec v vers le haut
    ox, oy, oz = origine

    def une(f: Face) -> Face:
        g = [(ox + u * du[0] + w * dw[0], oy + u * du[1] + w * dw[1], oz + v) for u, v, w in f]
        return g[::-1] if retourne else g

    return [(une(f[0]), f[1]) if isinstance(f, tuple) else une(f) for f in faces]


def piece(ident: str, element: str, faces: list, materiaux: list[str], angle_vif: float = 30.0, fermee: bool = True) -> dict:
    """Une pièce prête pour le plan de construction (moteur/blender/portes.py la pose) : points en mètres dans le logement,
    faces en numéros de points, une matière par face. `angle_vif` : au-delà de cet angle (degrés), une arête reste vive."""
    points, suites, matieres = coudre(faces, fermer=fermee)
    p = {"id": ident, "element": element, "materiaux": materiaux, "angle_vif": angle_vif,
         "sommets": [[round(c, 5) for c in q] for q in points], "faces": suites}
    return {**p, "matieres": matieres} if len(materiaux) > 1 else p


def volume(points: list, faces: list[list[int]]) -> float:
    """Le volume enfermé (m³), positif si les faces regardent dehors."""
    total = 0.0
    for f in faces:
        a = points[f[0]]
        for i in range(1, len(f) - 1):
            b, c = points[f[i]], points[f[i + 1]]
            total += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    return total


def aretes_ouvertes(faces: list[list[int]]) -> int:
    """Le nombre d'arêtes qui ne servent pas à deux faces exactement, tournées en sens contraire : 0 pour une forme fermée."""
    comptes: dict[tuple[int, int], int] = {}
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            comptes[(a, b)] = comptes.get((a, b), 0) + 1
    return sum(1 for (a, b), n in comptes.items() if n != 1 or comptes.get((b, a), 0) != 1)
