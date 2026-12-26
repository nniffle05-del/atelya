"""LES MOULURES : N'IMPORTE LAQUELLE, FAITE DE TROIS CHOSES (26/12/2026, chantier « portes et moulures »).

Pourquoi. Atelya n'avait que deux corniches (une bande, ou un escalier de quatre marches carrées), une plinthe plate et une rosace en
anneaux. Décision de NT, 26/12/2026 : « dessine les moulures d'après les photos », et « apprendre à Atelya à savoir reproduire tout type de
moulures, peu importe le cas ». Une liste de modèles ne suffirait jamais : ici une moulure se COMPOSE.

  1. un PROFIL : la forme vue en coupe, une suite de quelques traits simples (droit, creux, bombé, doucine, talon, boudin, scotie) ;
  2. un CHEMIN : le tour d'un plafond, le bas des murs, une ligne à mi-hauteur, le tour d'un cadre (au mur ou au plafond), un cercle ;
  3. un MOTIF qui se répète le long du chemin (denticules, oves, perles, feuilles, grecque…), ou aucun ; celui qui n'est pas dans la liste
     se DESSINE en quelques lignes de chiffres d'après la photo (`dessine`).

Corniche, plinthe, cimaise, cadre, soubassement, caisson : un profil tiré le long d'un chemin (`tirer`), coupé d'onglet dans les angles.
Pilastre : un fût tiré debout, une plinthe et une corniche autour de lui (`pilastre`). Rosace : les mêmes traits et les mêmes motifs,
tournés autour d'un centre (`rosace`). Ce qui ne se répète pas (coquille, guirlande, feuillage d'angle) : moteur/ornements.py.

Repères. Un profil part du MUR et s'en écarte : une corniche se décrit de bas en haut, une plinthe de haut en bas (c'est une corniche à
l'envers), une baguette d'un bord à l'autre. Chaque trait dit de combien il avance le long du mur (`long`, négatif s'il REDESCEND : une baguette
qui pend du plafond au bout d'une grande gorge, un larmier) et de combien il s'en écarte (`avance`, négatif s'il y revient), dans l'unité que
l'on veut : la taille vraie est donnée à part (`hauteur`, `avancee`, en mètres).
Un chemin est une suite de points à plat, l'intérieur de la pièce (ou du cadre) à sa GAUCHE.

Ici tout est calculé en FACES, en mètres, sans Blender, avec les outils des portes (moteur/forme_portes.py) ; la pose dans le logement est
dans moteur/moulures_du_logement.py, la lecture des photos dans moteur/moulures_photos.py.
"""
from __future__ import annotations

import math

from moteur.forme_portes import Face, Point3, _a, _bande, volume, coudre

VERSION = "0.2.0"

FORMES = ("droit", "creux", "bombe", "doucine", "talon", "boudin", "scotie")
SEGMENTS = 6  # morceaux d'un quart de rond (15° chacun : le lissage de Blender les efface)
ADOUCI = 0.0012  # m : une arête de plâtre peint n'est jamais vive, elle accroche la lumière
GRAIN = 0.003  # m : le détail le plus fin d'un motif (à deux mètres, un point de l'image d'un film en couvre un ou deux millimètres)
ENFONCE = 0.001  # m : ce dont un motif entre dans sa moulure là où il est au plus bas (deux faces à la même place scintillent)
FILET = 0.0006  # m : ce qu'une moulure garde devant le mur (ou sous le plafond) là où son profil y revient : deux faces à la même place font un trait noir

Trait = tuple[str, float, float]  # (forme, long, avance)


# ------------------------------------------------------------------------------------------------------------ 1. LES PROFILS

# Les profils courants des logements en France, quand les photos disent la sorte sans montrer le détail. Unités libres, en général des
# millimètres. Une corniche va du mur (en bas) au plafond, une plinthe du mur (en haut) au sol, une baguette d'un bord à l'autre.
CORNICHES: dict[str, list[Trait]] = {
    # une bande plate, sans rien : les années 1970, ou un coffre
    "bandeau": [("droit", 0, 30), ("droit", 80, 0)],
    # la gorge : un grand creux entre deux filets, la plus répandue du XXe siècle
    "gorge": [("droit", 0, 8), ("droit", 10, 0), ("creux", 62, 62), ("droit", 0, 8), ("droit", 10, 0)],
    "quart_de_rond": [("droit", 0, 8), ("droit", 10, 0), ("bombe", 60, 60), ("droit", 0, 6), ("droit", 10, 0)],
    "doucine": [("droit", 0, 8), ("droit", 12, 0), ("doucine", 62, 58), ("droit", 0, 8), ("droit", 12, 0)],
    # la corniche ancienne (haussmannienne) : boudin, filet, grande gorge, filets, doucine
    "ancienne": [("boudin", 14, 0), ("droit", 0, 12), ("droit", 10, 0), ("creux", 60, 58), ("droit", 0, 8), ("droit", 9, 0),
                 ("doucine", 26, 24), ("droit", 0, 6), ("droit", 14, 0)],
    # une bande qui porte des denticules ou une frise, sous une doucine
    "a_frise": [("droit", 0, 8), ("droit", 8, 0), ("talon", 18, 14), ("droit", 0, 4), ("droit", 42, 0), ("droit", 0, 22), ("droit", 8, 0),
                ("doucine", 34, 34), ("droit", 0, 6), ("droit", 12, 0)],
}
PLINTHES: dict[str, list[Trait]] = {
    "droite": [("droit", 0, 15), ("droit", 100, 0)],
    "arrondie": [("droit", 0, 4), ("bombe", 11, 11), ("droit", 89, 0)],
    "biseau": [("droit", 0, 5), ("droit", 12, 10), ("droit", 88, 0)],
    "doucine": [("droit", 0, 4), ("droit", 3, 0), ("doucine", 20, 9), ("droit", 0, 3), ("droit", 97, 0)],
    # la haute plinthe ancienne : un boudin, une gorge, puis la planche, en deux ressauts
    "ancienne": [("boudin", 9, 0), ("droit", 0, 4), ("droit", 3, 0), ("creux", 16, 8), ("droit", 0, 2), ("droit", 120, 0), ("droit", 0, 5), ("droit", 32, 0)],
}
BAGUETTES: dict[str, list[Trait]] = {
    "plate": [("droit", 0, 10), ("droit", 30, 0), ("droit", 0, -10)],
    "demi_rond": [("boudin", 20, 0)],
    # la moulure des cadres anciens : elle monte par un talon jusqu'à un boudin, puis redescend vers le dedans du cadre
    "cadre": [("droit", 0, 5), ("talon", 12, 9), ("droit", 3, 0), ("boudin", 9, 0), ("droit", 0, -4), ("creux", 10, -7), ("droit", 0, -3)],
    "gorge": [("droit", 0, 12), ("droit", 6, 0), ("creux", 18, -8), ("droit", 0, -4)],
    # la cimaise (à mi-hauteur) : un nez arrondi au-dessus d'une doucine
    "cimaise": [("droit", 0, 5), ("droit", 4, 0), ("doucine", 24, 15), ("droit", 0, 3), ("boudin", 16, 0), ("droit", 0, -8), ("droit", 6, 0), ("droit", 0, -15)],
}
FAMILLES = {"corniche": CORNICHES, "plinthe": PLINTHES, "baguette": BAGUETTES}


def gradins(n: int, arrondi: bool = True) -> list[Trait]:
    """Une corniche à n ressauts : n marches égales, chacune finie par un petit quart de rond (`arrondi`)."""
    marche: list[Trait] = [("droit", 0, 7), ("droit", 7, 0), ("bombe", 3, 3)] if arrondi else [("droit", 0, 10), ("droit", 10, 0)]
    return marche * max(1, n)


def _quart(p: tuple[float, float], q: tuple[float, float], creux: bool, n: int = SEGMENTS) -> list[tuple[float, float]]:
    """Le quart d'ellipse de p à q, sans p. La matière est du côté du mur : `creux` passe par le coin du côté de la matière, bombé par
    celui du côté de la pièce."""
    (x0, y0), (x1, y1) = p, q
    par_le_mur = creux == ((x1 - x0) * (y1 - y0) > 0)  # le coin (x1, y0) : d'abord le long du mur, puis on s'en écarte
    sortie = []
    for i in range(1, n + 1):
        t = math.pi / 2 * i / n
        a, b = (math.sin(t), 1 - math.cos(t)) if par_le_mur else (1 - math.cos(t), math.sin(t))
        sortie.append((x0 + (x1 - x0) * a, y0 + (y1 - y0) * b))
    sortie[-1] = q
    return sortie


def _tracer(traits: list[Trait], kx: float, ky: float) -> tuple[list[tuple[float, float]], list[tuple[int, int]]]:
    """(les points du profil, (premier, dernier) point de chaque trait), les longueurs multipliées par kx, les avancées par ky."""
    points, bornes = [(0.0, 0.0)], []
    for forme, long, avance in traits:
        p, premier = points[-1], len(points) - 1
        q = (p[0] + long * kx, p[1] + avance * ky)
        milieu = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if forme == "droit":
            suite = [q]
        elif forme in ("creux", "bombe"):
            suite = _quart(p, q, forme == "creux")
        elif forme in ("doucine", "talon"):  # un S : la doucine est bombée contre le mur et creuse à son bord, le talon l'inverse
            suite = _quart(p, milieu, forme == "talon") + _quart(milieu, q, forme != "talon")
        else:  # boudin, scotie : un demi-rond dont p et q sont les deux bouts, dehors ou dedans ; couché sous un dessous plat, il pend
            dx, dy, sens, n = q[0] - p[0], q[1] - p[1], 0.5 if forme == "boudin" else -0.5, 2 * SEGMENTS
            suite = [(p[0] + dx * (1 - math.cos(t)) / 2 - dy * sens * math.sin(t), p[1] + dy * (1 - math.cos(t)) / 2 + dx * sens * math.sin(t))
                     for t in (math.pi * i / n for i in range(1, n))] + [q]
        points += [s for s in suite if math.dist(s, points[-1]) > 1e-7]
        bornes.append((premier, len(points) - 1))
    return points, bornes


def _etendue(points: list[tuple[float, float]]) -> tuple[float, float, float]:
    """(son point le plus bas le long du mur, le plus haut, son écart au mur le plus grand)"""
    return min(x for x, _ in points), max(x for x, _ in points), max(y for _, y in points)


def echelles(traits: list[Trait], hauteur: float, avancee: float) -> tuple[float, float]:
    """Par combien multiplier les longueurs et les avancées de ces traits pour que le profil ait cette taille."""
    if not traits or any(f not in FORMES for f, _, _ in traits):
        raise ValueError(f"profil de moulure : {traits!r} (formes : {', '.join(FORMES)})")
    bas, haut, loin = _etendue(_tracer(traits, 1.0, 1.0)[0])
    if sum(long for _, long, _ in traits) <= 0 or loin <= 0 or hauteur <= 0 or avancee <= 0:
        raise ValueError("profil de moulure : il faut une longueur et une avancée")
    kx = ky = hauteur / (haut - bas)
    for _ in range(16):  # un boudin dépasse de sa demi-largeur : l'une des deux échelles change un peu l'autre
        bas, haut, loin = _etendue(_tracer(traits, kx, ky)[0])
        if abs(haut - bas - hauteur) < 1e-5 and abs(loin - avancee) < 1e-5:
            break
        kx, ky = kx * hauteur / (haut - bas), ky * min(max(avancee / loin, 0.02), 50.0)
    return kx, ky


def profil(traits: list[Trait], hauteur: float, avancee: float) -> tuple[list[tuple[float, float]], list[tuple[int, int]]]:
    """Le profil en mètres : [(le long du mur, écart au mur)] depuis le mur, et la place de chaque trait dans cette liste. `hauteur` : de son
    point le plus bas au plus haut le long du mur (0 : le plus bas) ; `avancee` : son écart le plus grand."""
    points, bornes = _tracer(traits, *echelles(traits, hauteur, avancee))
    bas, haut, loin = _etendue(points)
    a, b = hauteur / (haut - bas), avancee / loin  # (un boudin tout seul : il s'aplatit, ou s'allonge)
    return [((x - bas) * a, y * b) for x, y in points], bornes


def se_croise(points: list[tuple[float, float]]) -> bool:
    """Ce profil se recoupe-t-il lui-même ? (il ne se construit pas : le cas d'un trait qui redescend plus loin que ce qui le précède)"""

    def cote(a, b, c) -> float:
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    bouts = list(zip(points, points[1:]))
    return any(cote(a, b, c) * cote(a, b, d) < -1e-18 and cote(c, d, a) * cote(c, d, b) < -1e-18
               for i, (a, b) in enumerate(bouts) for c, d in bouts[i + 2:])


def profil_brut(traits: list[Trait]) -> list[tuple[float, float]]:
    """Les points d'un profil dont les traits sont déjà en mètres."""
    return _tracer(traits, 1.0, 1.0)[0]


def bornes_brutes(traits: list[Trait]) -> list[tuple[int, int]]:
    """Le premier et le dernier point de chaque trait dans `profil_brut`."""
    return _tracer(traits, 1.0, 1.0)[1]


def adoucir(points: list[tuple[float, float]], rayon: float = ADOUCI) -> list[tuple[float, float]]:
    """Le même profil, chaque arête franche cassée sur `rayon` de part et d'autre (les deux bouts restent en place)."""
    sortie = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        l1, l2 = math.dist(a, b), math.dist(b, c)
        cos = ((b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])) / (l1 * l2)
        r = min(rayon, 0.35 * l1, 0.35 * l2)
        if cos > 0.80 or r < 2e-4:  # (moins de 37° : une courbe, elle est déjà douce)
            sortie.append(b)
        else:
            sortie += [(b[0] + (a[0] - b[0]) * r / l1, b[1] + (a[1] - b[1]) * r / l1), (b[0] + (c[0] - b[0]) * r / l2, b[1] + (c[1] - b[1]) * r / l2)]
    return [*sortie, points[-1]]


# ------------------------------------------------------------------------------------------------------------ 2. LES CHEMINS


def _gauche(a, b) -> tuple[float, float]:
    d = math.dist(a, b)
    return -(b[1] - a[1]) / d, (b[0] - a[0]) / d


def onglets(chemin: list[tuple[float, float]], ferme: bool) -> list[tuple[float, float]]:
    """Pour chaque point du chemin, de combien (et vers où) il se déplace quand le profil s'écarte d'un mètre vers la gauche : dans un
    angle, le long de la coupe d'onglet ; à un bout libre, tout droit."""
    n = len(chemin)
    sortie = []
    for i, p in enumerate(chemin):
        avant = _gauche(chemin[i - 1], p) if ferme or i else None
        apres = _gauche(p, chemin[(i + 1) % n]) if ferme or i < n - 1 else None
        g1, g2 = avant or apres, apres or avant
        k = 1 + g1[0] * g2[0] + g1[1] * g2[1]
        sortie.append(((g1[0] + g2[0]) / k, (g1[1] + g2[1]) / k) if k > 0.15 else g2)
    return sortie


def morceler(chemin: list[tuple[float, float]], ferme: bool, avancee: float) -> list[tuple[list[tuple[float, float]], bool]]:
    """Le chemin en morceaux que ce profil peut suivre d'un trait : coupé là où un angle est trop aigu, ou là où un renfoncement est
    plus étroit que deux fois la moulure (les deux bouts s'y rejoignent alors tout droits)."""
    points = [p for i, p in enumerate(chemin) if i == 0 or math.dist(p, chemin[i - 1]) > 1e-4]
    if ferme and len(points) > 1 and math.dist(points[0], points[-1]) <= 1e-4:
        points.pop()
    n = len(points)
    if n < 2:
        return []
    coupes = set()
    m = onglets(points, ferme)
    for i in range(n if ferme else n - 1):
        j = (i + 1) % n
        a, b = points[i], points[j]
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        reste = d + avancee * ((m[j][0] - m[i][0]) * u[0] + (m[j][1] - m[i][1]) * u[1])
        if reste < 1e-3:
            coupes |= {i, j}
    for i in range(n) if ferme else range(1, n - 1):
        g1, g2 = _gauche(points[i - 1], points[i]), _gauche(points[i], points[(i + 1) % n])
        if 1 + g1[0] * g2[0] + g1[1] * g2[1] <= 0.15:
            coupes.add(i)
    if not coupes:
        return [(points, ferme)]
    if ferme:  # on repart d'une coupe : le tour devient une suite de morceaux ouverts
        c = min(coupes)
        points = points[c:] + points[:c] + [points[c]]
        coupes = {(k - c) % n for k in coupes} | {n}
    bornes = sorted(coupes | {0, len(points) - 1})
    return [(points[a:b + 1], False) for a, b in zip(bornes, bornes[1:]) if b > a]


def tirer(coupe: list[tuple[float, float]], chemin: list[tuple[float, float]], ferme: bool) -> list[Face]:
    """Une forme fermée : la `coupe` (le tour du profil : (vers la gauche du chemin, perpendiculaire au plan du chemin)) tirée le long du
    chemin, coupée d'onglet dans les angles, ses bouts libres fermés tout droits. Les faces regardent dehors."""
    m, faces = onglets(chemin, ferme), []
    boucles = [[(p[0] + d[0] * x, p[1] + d[1] * x, y) for x, y in coupe] for p, d in zip(chemin, m)]
    for a, b in zip(boucles, boucles[1:] + boucles[:1] if ferme else boucles[1:]):
        faces += _bande(a, b)
    if not ferme:
        faces += [boucles[0][::-1], boucles[-1]]
    return faces if _dehors(faces) else [f[::-1] for f in faces]


def _dehors(faces: list[Face]) -> bool:
    """Ces faces fermées regardent-elles dehors ? (le volume enfermé est positif)"""
    x0, y0, z0 = faces[0][0]
    points = [(x - x0, y - y0, z - z0) for f in faces for x, y, z in f]
    numeros, k = [], 0
    for f in faces:
        numeros.append(list(range(k, k + len(f))))
        k += len(f)
    return volume(points, numeros) > 0


def coupe_au_plafond(points: list[tuple[float, float]], hsp: float) -> list[tuple[float, float]]:
    """La coupe d'une corniche : son profil (du mur au plafond), fermé par l'angle du mur et du plafond, qu'elle cache."""
    h = points[-1][0]
    return _fermer([(a, hsp - h + z) for z, a in _decolle(points)], (0.0, hsp))


def coupe_au_sol(points: list[tuple[float, float]], sol: float) -> list[tuple[float, float]]:
    """La coupe d'une plinthe : son profil (du mur au sol), fermé par l'angle du mur et du sol."""
    h = points[-1][0]
    return _fermer([(a, sol + h - z) for z, a in _decolle(points)], (0.0, sol))


def _decolle(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Le profil sans ce qu'il a de couché SUR le mur à son début, ou SUR le plafond (le sol) à sa fin : c'est le mur, ou le plafond, lui-même,
    et deux faces au même endroit font des filets noirs (corniche d'app-004, 26/12/2026). Entre les deux, un creux qui va jusqu'au mur s'arrête
    juste devant (la rainure noire de sa plinthe, le même jour)."""
    a, b = 0, len(points) - 1
    while a < b - 1 and points[a + 1][1] < 1e-6:
        a += 1
    while b > a + 1 and points[b - 1][0] > points[-1][0] - 1e-6:
        b -= 1
    fin = points[-1][0]
    return devant_le_mur([points[a], *((min(z, fin - FILET), e) for z, e in points[a + 1:b]), points[b]])


def devant_le_mur(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Le même profil ((le long, vers la pièce)), qui ne touche le mur qu'à ses deux bouts."""
    return [points[0], *((x, max(e, FILET)) for x, e in points[1:-1]), points[-1]]


def coupe_sur_un_mur(points: list[tuple[float, float]], bas: float) -> list[tuple[float, float]]:
    """La coupe d'une moulure posée à plat le long d'un mur (cimaise, frise), son bord du bas à la hauteur `bas`."""
    return [(a, bas + z) for z, a in devant_le_mur(points)]


def _fermer(coupe, coin) -> list[tuple[float, float]]:
    return coupe if math.dist(coupe[-1], coin) < 1e-6 else [*coupe, coin]


# ------------------------------------------------------------------------------------------------------------ 3. LES MOTIFS
# Un motif est une HAUTEUR (0 : au nu de la moulure, 1 : tout son relief) pour chaque point d'un pas : s le long du chemin (0 à 1), t en
# travers de la bande qui le porte (0 : son premier bord, 1 : l'autre). La même fonction sert en ligne droite et autour d'une rosace.


def _rond(x: float) -> float:
    """Une bosse ronde : 1 au milieu (x = 0), 0 au bord (|x| = 1)."""
    return math.sqrt(max(0.0, 1 - x * x))


def _denticules(s: float, t: float) -> float:
    return 1.0 if 0.18 <= s <= 0.82 and 0.06 <= t <= 0.94 else 0.0


def _perles(s: float, t: float) -> float:
    return _rond(math.hypot((s - 0.5) / 0.44, (t - 0.5) / 0.44))


def _oves(s: float, t: float) -> float:
    """L'œuf dans sa coque, et le dard entre deux œufs (rang des corniches anciennes)."""
    x, y = (s - 0.5) / 0.27, (t - 0.52) / (0.44 if t > 0.52 else 0.40)
    oeuf = _rond(math.hypot(x, y))
    r = math.hypot((s - 0.5) / 0.40, (t - 0.52) / 0.50)
    coque = 0.55 * _rond((r - 0.88) / 0.13) if t < 0.86 else 0.0
    dard = 0.7 * _rond(min(s, 1 - s) / max(0.012, 0.085 * (1 - t))) if t > 0.08 else 0.0
    return max(oeuf, coque, dard)


def _feuilles(s: float, t: float) -> float:
    """La feuille d'eau : une pointe arrondie, sa nervure, et la pointe d'une feuille derrière, entre deux."""
    def feuille(x: float, y: float, large: float) -> float:
        bord = large * math.sin(math.pi * min(1.0, 0.30 + 0.70 * y)) ** 0.7 if 0 <= y <= 1 else 0.0
        if bord <= 1e-6 or abs(x) >= bord:
            return 0.0
        q = abs(x) / bord
        return (0.35 + 0.65 * _rond(q) ** 0.8) * (0.72 if q < 0.13 else 1.0) * (0.55 + 0.45 * math.sin(math.pi * (0.15 + 0.7 * y)))
    devant = feuille(s - 0.5, t / 0.96, 0.44)
    derriere = 0.55 * max(feuille(s, t, 0.30), feuille(s - 1, t, 0.30))
    return max(devant, derriere)


def _acanthe(s: float, t: float) -> float:
    """La feuille d'acanthe : large, découpée en lobes, sa pointe qui se recourbe vers la pièce."""
    y = t / 0.97
    if not 0 <= y <= 1:
        return 0.0
    lobes = 0.80 + 0.20 * abs(math.cos(math.pi * 3.2 * y))
    bord = 0.49 * lobes * math.sin(math.pi * min(1.0, 0.28 + 0.72 * y)) ** 0.55
    x = abs(s - 0.5)
    if x >= bord or bord < 1e-6:
        return 0.0
    q = x / bord
    nervures = 0.82 + 0.18 * math.cos(2 * math.pi * (3.2 * y - 1.6 * q))
    return (0.30 + 0.70 * _rond(q) ** 0.7) * nervures * (0.45 + 0.55 * y ** 1.3) * (0.75 if q < 0.08 else 1.0)


def _rais_de_coeur(s: float, t: float) -> float:
    """Des cœurs, pointe vers le bas, séparés par un dard."""
    x, y = abs(s - 0.5) / 0.46, 1 - t
    bord = math.sqrt(max(0.0, 1 - abs(2 * y - 0.55) ** 1.6 / 1.55)) if y < 0.93 else 0.0
    coeur = _rond(x / bord) * (0.35 if x < 0.10 else 1.0) if bord > 0.02 and x < bord else 0.0
    dard = 0.6 * _rond(min(s, 1 - s) / 0.05) if 0.1 < t < 0.9 else 0.0
    return max(coeur, dard)


def _grecque(s: float, t: float) -> float:
    """Le méandre grec : un trait de largeur égale qui s'enroule à angle droit."""
    c, r = min(6, int(s * 7)), min(6, int(t * 7))
    return float("1111111 0000001 0111101 0100101 0101101 0100001 0111111".split()[6 - r][c])


def _godrons(s: float, t: float) -> float:
    """Des côtes bombées, arrondies à leurs deux bouts."""
    return _rond((s - 0.5) / 0.47) * min(1.0, _rond((t - 0.5) / 0.5) * 1.6)


def _cannelures(s: float, t: float) -> float:
    """Des creux entre des arêtes plates : l'inverse des godrons."""
    return 1.0 - (_rond((s - 0.5) / 0.40) * min(1.0, _rond((t - 0.5) / 0.46) * 1.6) if 0.04 < t < 0.96 else 0.0)


def _torsade(s: float, t: float) -> float:
    """Une corde : des brins en biais sur un boudin."""
    return _rond((t - 0.5) / 0.5) * (0.45 + 0.55 * _rond((((s + t) % 1.0) - 0.5) / 0.5))


def _entrelacs(s: float, t: float) -> float:
    """Deux rubans qui se croisent, un œil au milieu de chaque boucle."""
    def ruban(phase: float) -> float:
        return _rond((t - 0.5 - 0.33 * math.sin(2 * math.pi * s + phase)) / 0.13)
    oeil = 0.8 * max(_rond(math.hypot((x - s) / 0.11, (t - 0.5) / 0.16)) for x in (0.25, 0.75))
    return max(ruban(0.0) * (1.0 if s < 0.5 else 0.8), ruban(math.pi) * (0.8 if s < 0.5 else 1.0), oeil)


def _rinceaux(s: float, t: float) -> float:
    """Une tige qui ondule, et une feuille enroulée dans chaque creux."""
    tige = _rond((t - 0.5 - 0.30 * math.sin(2 * math.pi * s)) / 0.09)
    sortie = 0.85 * tige
    for x0, y0, sens in ((0.25, 0.36, 1), (0.75, 0.64, -1)):
        dx, dy = (s - x0) / 0.23, (t - y0) * sens / 0.34
        r, a = math.hypot(dx, dy), math.atan2(dy, dx)
        if r < 1:
            volute = 0.5 + 0.5 * math.cos(3.2 * math.pi * r - 1.0 * a)
            sortie = max(sortie, (0.35 + 0.65 * volute) * _rond(r) ** 0.5)
    return sortie


# chaque motif : (sa hauteur, son pas ordinaire en part de la largeur de sa bande, son relief en part de cette largeur, où il est calculé
# le long de son pas et en travers : un nombre de points au plus, ou la liste de ses bords francs)
MOTIFS = {
    "denticules": (_denticules, 0.75, 0.32, [0, 0.17, 0.19, 0.81, 0.83, 1], [0, 0.05, 0.07, 0.93, 0.95, 1]),
    "perles": (_perles, 1.05, 0.42, 12, 10),
    "oves": (_oves, 0.95, 0.30, 26, 14),
    "feuilles": (_feuilles, 0.80, 0.24, 22, 12),
    "acanthe": (_acanthe, 0.85, 0.36, 22, 18),
    "rais_de_coeur": (_rais_de_coeur, 0.80, 0.24, 20, 12),
    "grecque": (_grecque, 1.05, 0.12, [k / 7 + d for k in range(7) for d in (0.004, 1 / 7 - 0.004)], [k / 7 + d for k in range(7) for d in (0.004, 1 / 7 - 0.004)]),
    "godrons": (_godrons, 0.50, 0.24, 10, 10),
    "cannelures": (_cannelures, 0.45, 0.14, 12, [0, 0.03, 0.05, 0.10, 0.20, 0.35, 0.5, 0.65, 0.80, 0.90, 0.95, 0.97, 1]),
    "torsade": (_torsade, 0.80, 0.40, 12, 10),
    "entrelacs": (_entrelacs, 2.0, 0.20, 32, 16),
    "rinceaux": (_rinceaux, 2.4, 0.22, 40, 18),
}


def dessine(lignes: list[str]) -> tuple:
    """Un motif qui n'est pas dans la liste, DESSINÉ d'après la photo : un pas, en lignes de chiffres du haut vers le bas, 0 au nu de la
    moulure, 9 tout son relief. Entre deux chiffres le relief est lissé ; la dernière colonne rejoint la première du pas suivant."""
    m, n = len(lignes), len(lignes[0]) if lignes else 0
    if m < 2 or n < 2 or any(len(ligne) != n or not ligne.isdigit() for ligne in lignes):
        raise ValueError("motif dessiné : au moins deux lignes de chiffres, toutes de la même longueur")
    relief = [[int(c) / 9 for c in ligne] for ligne in reversed(lignes)]

    def en(rang: int, colonne: int) -> float:
        return relief[rang][colonne % n] if 0 <= rang < m else 0.0

    def hauteur(s: float, t: float) -> float:
        x, y = s * n - 0.5, t * m - 0.5
        c, k = math.floor(x), math.floor(y)
        fx, fy = ((q * q * (3 - 2 * q)) for q in (x - c, y - k))
        return (en(k, c) * (1 - fx) + en(k, c + 1) * fx) * (1 - fy) + (en(k + 1, c) * (1 - fx) + en(k + 1, c + 1) * fx) * fy

    return hauteur, n / m, 0.22, 3 * n, 3 * m


class Releve(list):
    """Le relief d'un pas PRIS SUR LES PHOTOS (moteur/relief_frise.py) : des lignes du haut vers le bas, deux chiffres (0 à f) par point : 00 au plus creux, ff tout son relief."""


def releve(lignes: Releve) -> tuple:
    """Un motif qui n'est dans aucune liste, relevé sur la photo : d'un point à l'autre, sa surface est lisse."""
    hauteurs = [[int(ligne[k:k + 2], 16) / 255 for k in range(0, len(ligne), 2)] for ligne in reversed(lignes)]
    m, n = len(hauteurs), len(hauteurs[0])

    def hauteur(s: float, t: float) -> float:
        (c, x), (k, y) = divmod(s * n - 0.5, 1.0), divmod(t * m - 0.5, 1.0)
        rangs = (hauteurs[min(m - 1, max(0, int(k) + d))] for d in (-1, 0, 1, 2))
        return _entre(tuple(_entre(tuple(rang[(int(c) + d) % n] for d in (-1, 0, 1, 2)), x) for rang in rangs), y)

    return hauteur, n / m, 0.22, 2 * n, 2 * m


def _motif(genre) -> tuple:
    """La fiche d'un motif : celle de son nom, celle de son relevé, ou celle de son dessin (une liste de lignes de chiffres)."""
    return MOTIFS[genre] if isinstance(genre, str) else releve(genre) if isinstance(genre, Releve) else dessine(genre)


def _pas_du_motif(genre, pas: float, large: float) -> tuple[list[float], list[float]]:
    """Où le motif est calculé (parts de son pas, parts de sa bande) : tous les GRAIN au plus fin, un petit motif n'a pas besoin de plus."""
    sortie = []
    for q, taille in zip(_motif(genre)[3:], (pas, large)):
        n = q if isinstance(q, list) else min(q, max(8, round(taille / GRAIN)))
        sortie.append(sorted(n) if isinstance(n, list) else [i / n for i in range(n + 1)])
    return tuple(sortie)


def _borde(rang: list[Point3], hauteurs: list[float], fond: list[Point3]) -> tuple[list[Point3], list[float]]:
    """Le même rang, ses deux bouts repris au plus bas (`fond`) : un motif encore en relief au bord de sa bande (le pied d'une feuille) finit par une face
    debout, et non par un bord en l'air sous lequel on voit le vide."""
    return [fond[0], *rang, fond[-1]], [0.0, *hauteurs, 0.0]


def _nappe(points: list[list[Point3]], relief: list[list[float]]) -> list[Face]:
    """Les faces d'une grille de points [le long du chemin][en travers], sans celles qui restent toutes au plus bas (cachées dans la
    moulure). Elles regardent du côté de (le long) × (en travers)."""
    faces = []
    for i in range(len(points) - 1):
        for j in range(len(points[0]) - 1):
            if max(relief[i][j], relief[i + 1][j], relief[i + 1][j + 1], relief[i][j + 1]) > 1e-3:
                face = [points[i][j], points[i + 1][j], points[i + 1][j + 1], points[i][j + 1]]
                face = [p for p, avant in zip(face, face[-1:] + face[:-1]) if math.dist(p, avant) > 1e-7]  # (là où un pas finit et où le suivant commence)
                if len(face) > 2:
                    faces.append(face)
    return faces


def _le_long_du_trait(points: list[tuple[float, float]], t: float) -> tuple[tuple[float, float], tuple[float, float]]:
    """(le point à la part t du trait, sa normale vers la pièce), pour un trait donné par ses points, la matière à sa gauche."""
    longueurs = [math.dist(a, b) for a, b in zip(points, points[1:])]
    reste, k = t * sum(longueurs), 0
    while k < len(longueurs) - 1 and reste > longueurs[k]:
        reste -= longueurs[k]
        k += 1
    a, b, d = points[k], points[k + 1], longueurs[k]
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    return (a[0] + u[0] * reste, a[1] + u[1] * reste), (u[1], -u[0])


def motif_le_long(genre, bande: list[tuple[float, float]], chemin: list[tuple[float, float]], ferme: bool,
                  pas: float | None = None, relief: float | None = None) -> list[Face]:
    """Un motif (son nom, ou son dessin) répété sur une bande de la coupe, le long du chemin. `bande` : ses points, la matière à sa GAUCHE (sur un mur : de bas en
    haut). Un nombre ENTIER de motifs sur chaque côté : ils tombent juste dans les angles, comme sur un vrai plafond."""
    hauteur_de, pas_ordinaire, relief_ordinaire = _motif(genre)[:3]
    large = sum(math.dist(a, b) for a, b in zip(bande, bande[1:]))
    pas, relief = pas or pas_ordinaire * large, relief or relief_ordinaire * large
    ss, ts = _pas_du_motif(genre, pas, large)
    lignes = [_le_long_du_trait(bande, t) for t in ts]
    m, n, faces = onglets(chemin, ferme), len(chemin), []
    ecart = sum(x for (x, _), _ in lignes) / len(lignes)
    for i in range(n if ferme else n - 1):
        j = (i + 1) % n
        a, b = chemin[i], chemin[j]
        g = _gauche(a, b)
        longueur = math.dist((a[0] + m[i][0] * ecart, a[1] + m[i][1] * ecart), (b[0] + m[j][0] * ecart, b[1] + m[j][1] * ecart))
        fois = max(1, round(longueur / pas))
        if longueur < 0.4 * pas:
            continue

        def place(part: float, ligne, d: float) -> Point3:
            (x, y), (nx, ny) = ligne
            pa, pb = (a[0] + m[i][0] * x, a[1] + m[i][1] * x), (b[0] + m[j][0] * x, b[1] + m[j][1] * x)
            return pa[0] + (pb[0] - pa[0]) * part + g[0] * nx * d, pa[1] + (pb[1] - pa[1]) * part + g[1] * nx * d, y + ny * d

        grille = []
        for part, s in [((q + s) / fois, s) for q in range(fois) for s in ss]:
            hs = [min(1.0, max(0.0, hauteur_de(s, t))) for t in ts]
            grille.append(_borde([place(part, ligne, h * relief - ENFONCE) for h, ligne in zip(hs, lignes)], hs, [place(part, ligne, -ENFONCE) for ligne in (lignes[0], lignes[-1])]))
        for part, libre in ((0.0, i == 0), (1.0, i == n - 2)):
            if libre and not ferme:  # (à un bout libre du chemin, pareil)
                plat = [place(part, ligne, -ENFONCE) for ligne in (lignes[0], *lignes, lignes[-1])]
                grille.insert(len(grille) if part else 0, (plat, [0.0] * len(plat)))
        faces += [f[::-1] for f in _nappe([p for p, _ in grille], [h for _, h in grille])]
    return faces


# ------------------------------------------------------------------------------------------------------------ 4. LES CADRES


CADRE_MIN = 0.12  # m : un cadre plus étroit ne se pose pas


def tour_de_cadre(u0: float, u1: float, v0: float, v1: float, coins: str = "droits", taille: float = 0.08) -> list[tuple[float, float]]:
    """Le tour d'un cadre, l'intérieur à gauche. `coins` : « droits », « rentrants » (un carré ôté à chaque angle), « creux » (un quart de
    rond ôté), « arrondis »."""
    r = min(taille, 0.3 * (u1 - u0), 0.3 * (v1 - v0))
    if coins == "droits" or r < 0.01:
        return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    sortie = []
    for (x, y), (dx, dy) in (((u0, v0), (1, 1)), ((u1, v0), (-1, 1)), ((u1, v1), (-1, -1)), ((u0, v1), (1, -1))):
        debout = dx == dy  # à cet angle, on arrive par le côté debout
        p, q = ((x, y + dy * r), (x + dx * r, y)) if debout else ((x + dx * r, y), (x, y + dy * r))
        centre = (x, y) if coins != "arrondis" else (x + dx * r, y + dy * r)
        if coins == "rentrants":
            sortie += [p, (x + dx * r, y + dy * r), q]
            continue
        a0, a1 = (math.atan2(k[1] - centre[1], k[0] - centre[0]) for k in (p, q))
        ecart = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        sortie += [(centre[0] + r * math.cos(a0 + ecart * i / 6), centre[1] + r * math.sin(a0 + ecart * i / 6)) for i in range(7)]
    return sortie


def cadre(tour: list[tuple[float, float]], points: list[tuple[float, float]], ferme: bool = True) -> list[Face]:
    """La baguette d'un cadre posé à plat (w = 0 : le mur, ou le plafond vu d'en dessous) : son profil va du bord du dehors vers le dedans.
    `ferme` : faux pour l'encadrement d'une fenêtre, ouvert en bas."""
    return tirer(devant_le_mur(points), tour, ferme)


def repartir(debut: float, fin: float, marge: float, ecart: float, largeur: float, rythme=()) -> list[tuple[float, float]]:
    """Des cadres entre `debut` et `fin`, à `marge` des bouts, séparés de `ecart` : égaux, au nombre qui approche le mieux `largeur` ; ou au
    `rythme` donné (ses largeurs, agrandies ou réduites ensemble pour remplir le mur), tant qu'il y tient sans trop se déformer."""
    place = fin - debut - 2 * marge
    if place < CADRE_MIN:
        return []
    if rythme:
        k = (place - (len(rythme) - 1) * ecart) / sum(rythme)
        if 0.6 <= k <= 1.7 and k * min(rythme) >= CADRE_MIN:
            sortie, u = [], debut + marge
            for un in rythme:
                sortie.append((u, u + k * un))
                u += k * un + ecart
            return sortie
        largeur = sum(rythme) / len(rythme)
    n = max(1, round((place + ecart) / (largeur + ecart)))
    while n > 1 and (place - (n - 1) * ecart) / n < CADRE_MIN:
        n -= 1
    un = (place - (n - 1) * ecart) / n
    return [(debut + marge + i * (un + ecart), debut + marge + i * (un + ecart) + un) for i in range(n)]


# ------------------------------------------------------------------------------------------------------------ 5. LES PILASTRES
# Un montant plat en relief sur le mur. Son fût est tiré debout (ses cannelures sont dans sa coupe) ; son socle et son chapiteau sont une
# plinthe et une corniche, tirées autour de lui.

SOCLE: list[Trait] = [("boudin", 14, 0), ("droit", 0, 4), ("droit", 4, 0), ("creux", 12, 7), ("droit", 0, 3), ("droit", 100, 0)]  # du mur (en haut) au sol
CHAPITEAU: list[Trait] = [("boudin", 10, 0), ("droit", 30, 0), ("droit", 0, 4), ("droit", 5, 0), ("bombe", 24, 20), ("droit", 0, 5), ("droit", 22, 0), ("droit", 0, 3), ("droit", 7, 0)]
CANNELURE = (0.78, 0.42)  # d'une cannelure : sa largeur en part de l'écart entre deux, sa profondeur en part de sa largeur


def _fut(demi: float, avancee: float, haut: float, creux: list[list[tuple[float, float]]], bas: float, sommet: float) -> list[Face]:
    """Le fût d'un pilastre. `creux` : les points (u, w) de chaque cannelure, de gauche à droite ; elles vont de `bas` à `sommet`, plein au-delà."""
    devant, plein = [(-demi, avancee), *(p for c in creux for p in c), (demi, avancee)], [(-demi, avancee), (demi, avancee)]
    bords = [(-demi, avancee), *(p for c in creux for p in (c[0], c[-1])), (demi, avancee)]

    def a(v: float, ligne) -> list[Point3]:
        return [(u, v, w) for u, w in ligne]

    dos = [(demi, 0.0), (-demi, 0.0)]
    faces = [[(-demi, haut, 0.0), (demi, haut, 0.0), (demi, 0.0, 0.0), (-demi, 0.0, 0.0)],
             (a(0.0, plein if bas > 0 else devant) + a(0.0, dos))[::-1], a(haut, plein if sommet < haut else devant) + a(haut, dos)]
    etages = sorted({0.0, bas, sommet, haut})
    gauche = [(-demi, 0.0, 0.0), *((-demi, v, avancee) for v in etages), (-demi, haut, 0.0)]
    faces += [gauche, [(-u, v, w) for u, v, w in reversed(gauche)]]
    if bas > 0:
        faces += [a(0.0, plein) + a(bas, bords[::-1])] + [a(bas, c[::-1]) for c in creux]
    if sommet < haut:
        faces += [a(sommet, bords) + a(haut, plein[::-1])] + [a(sommet, c) for c in creux]
    return faces + [a(bas, [p, q]) + a(sommet, [q, p]) for p, q in zip(devant, devant[1:])]


def pilastre(largeur: float, avancee: float, haut: float, socle: float = 0.0, chapiteau: float = 0.0, cannelures: int = 0) -> list[Face]:
    """Un pilastre debout sur un mur (w = 0), son pied en v = 0, son milieu en u = 0. `socle`, `chapiteau` : leurs hauteurs (0 : aucun) ;
    `cannelures` : le nombre de creux debout sur sa face, qui s'arrêtent au socle et au chapiteau (derrière eux, le fût est plein)."""
    demi, pas = largeur / 2, largeur / (cannelures + 0.5)
    rayon = pas * CANNELURE[0] / 2
    profond = min(2 * rayon * CANNELURE[1], 0.6 * avancee)
    creux = [[(pas * (k + 0.75) - demi - rayon * math.cos(math.pi * i / SEGMENTS), avancee - profond * math.sin(math.pi * i / SEGMENTS) * (0 < i < SEGMENTS))
              for i in range(SEGMENTS + 1)] for k in range(cannelures)]
    faces = _fut(demi, avancee, haut, creux, socle, haut - chapiteau)
    tour = [(-demi, 0.0), (-demi, avancee), (demi, avancee), (demi, 0.0)]  # vu d'en haut : le dehors du pilastre est à gauche
    for traits, h, saillie, en_coupe in ((SOCLE, socle, 0.10, lambda q: coupe_au_sol(q, 0.0)), (CHAPITEAU, chapiteau, 0.28, lambda q: coupe_au_plafond(q, haut))):
        if h > 0:
            points = adoucir(profil(traits, h, min(saillie * h, 0.25 * largeur))[0], 0.0006)
            bague = [(e if e > 1e-9 else -ENFONCE, v) for e, v in en_coupe(points)]  # elle entre d'un rien dans le fût : deux solides, pas un pli
            faces += [[(u, v, w) for u, w, v in reversed(f)] for f in tirer(bague, tour, False)]
    return faces


# ------------------------------------------------------------------------------------------------------------ 6. LES ROSACES
# Une rosace est une suite de RANGS, du bord vers le centre. Chacun a sa largeur (part du rayon), son profil (un trait, comme une corniche :
# « monte » dit de combien il s'éloigne du plafond, en part de l'épaisseur, négatif s'il y remonte), et parfois un motif répété `nombre` fois.

ROSACES: dict[str, list[dict]] = {
    "anneaux": [{"largeur": 6, "forme": "bombe", "monte": 30}, {"largeur": 5, "forme": "droit"}, {"largeur": 10, "forme": "creux", "monte": -18},
                {"largeur": 32, "forme": "droit"}, {"largeur": 5, "forme": "boudin"}, {"largeur": 14, "forme": "droit"}, {"largeur": 6, "forme": "boudin"},
                {"largeur": 12, "forme": "doucine", "monte": 40}, {"largeur": 10, "forme": "droit"}],
    # la couronne de feuilles autour d'un anneau : la rosace ancienne la plus courante
    "feuillage": [{"largeur": 5, "forme": "bombe", "monte": 18}, {"largeur": 4, "forme": "droit"}, {"largeur": 30, "forme": "bombe", "monte": 14, "motif": "acanthe", "nombre": 16},
                  {"largeur": 5, "forme": "boudin"}, {"largeur": 9, "forme": "droit", "motif": "perles"}, {"largeur": 5, "forme": "boudin"},
                  {"largeur": 24, "forme": "creux", "monte": 22, "motif": "feuilles", "nombre": 16}, {"largeur": 6, "forme": "boudin"}, {"largeur": 12, "forme": "bombe", "monte": 20}],
    "fleur": [{"largeur": 8, "forme": "bombe", "monte": 14}, {"largeur": 52, "forme": "bombe", "monte": 22, "motif": "acanthe", "nombre": 8},
              {"largeur": 6, "forme": "boudin"}, {"largeur": 22, "forme": "creux", "monte": 20, "motif": "acanthe", "nombre": 8}, {"largeur": 12, "forme": "bombe", "monte": 24}],
    "godrons": [{"largeur": 6, "forme": "bombe", "monte": 24}, {"largeur": 6, "forme": "droit"}, {"largeur": 46, "forme": "creux", "monte": 20, "motif": "godrons", "nombre": 36},
                {"largeur": 6, "forme": "boudin"}, {"largeur": 18, "forme": "droit"}, {"largeur": 6, "forme": "boudin"}, {"largeur": 12, "forme": "bombe", "monte": 26}],
}
POINTS_DU_TOUR = 96


def rosace(rangs: list[dict], diametre: float, epaisseur: float, forme: tuple[float, float] = (1.0, 1.0), festons: int = 0) -> tuple[list[Face], list[Face]]:
    """(le corps d'une rosace, fermé ; ses motifs), son centre en (0, 0), w = 0 au plafond et w vers le bas de la pièce. `forme` : ses deux
    diamètres, en part de `diametre` (une rosace ovale) ; `festons` : le nombre de lobes de son bord (0 : un cercle)."""
    traits = [(r["forme"], float(r["largeur"]), float(r.get("monte", 0.0))) for r in rangs]
    points, bornes = profil(traits, diametre / 2, epaisseur)
    rayon, coupe = diametre / 2, devant_le_mur(adoucir(points))

    def place(ecart: float, angle: float, w: float) -> Point3:
        r = max(0.0, rayon - ecart)
        if festons:  # les lobes s'effacent en allant vers le centre
            r *= 1 - 0.07 * (1 - abs(math.sin(festons * angle / 2)) ** 0.7) * (r / rayon) ** 3
        return r * forme[0] * math.cos(angle), r * forme[1] * math.sin(angle), w

    n = max(POINTS_DU_TOUR, 12 * festons)
    angles = [2 * math.pi * i / n for i in range(n)]
    boucles = [[place(e, a, w) for a in angles] for e, w in coupe]
    corps: list[Face] = [_a([(x, y) for x, y, _ in boucles[0]], 0.0)[::-1]]
    if coupe[0][1] > 1e-9:
        corps += _bande(_a([(x, y) for x, y, _ in boucles[0]], 0.0), boucles[0])
    for a, b in zip(boucles, boucles[1:]):
        if rayon - max(math.hypot(x / forme[0], y / forme[1]) for x, y, _ in b) < rayon - 1e-4:
            corps += _bande(a, b)
            dernier = b
        else:  # le centre : une pointe
            centre = (0.0, 0.0, b[0][2])
            corps += [[p, q, centre] for p, q in zip(a, a[1:] + a[:1])]
            dernier = None
    if dernier is not None:
        corps.append(dernier)
    motifs: list[Face] = []
    for r, (i, j) in zip(rangs, bornes):
        if not r.get("motif"):
            continue
        hauteur_de, pas_ordinaire, relief_ordinaire = _motif(r["motif"])[:3]
        bande = [(e, w) for e, w in points[i:j + 1]]
        large = sum(math.dist(a, b) for a, b in zip(bande, bande[1:]))
        milieu = rayon - (bande[0][0] + bande[-1][0]) / 2
        fois = int(r.get("nombre") or max(3, round(2 * math.pi * milieu / (pas_ordinaire * large))))
        relief = float(r.get("relief") or relief_ordinaire) * large
        ss, ts = _pas_du_motif(r["motif"], 2 * math.pi * milieu / fois, large)
        lignes = [_le_long_du_trait(bande, t) for t in ts]
        grille = []
        for angle, s in [(2 * math.pi * (q + s) / fois, s) for q in range(fois) for s in ss]:
            hs = [min(1.0, max(0.0, hauteur_de(s, 1 - t))) for t in ts]  # (la pointe d'une feuille est vers le bord)
            rang = [place(e, angle, w + h * relief - ENFONCE) for h, ((e, w), _) in zip(hs, lignes)]
            grille.append(_borde(rang, hs, [place(e, angle, w - ENFONCE) for (e, w), _ in (lignes[0], lignes[-1])]))
        grille.append(grille[0])
        motifs += _nappe([p for p, _ in grille], [h for _, h in grille])
    return corps if _dehors(corps) else [f[::-1] for f in corps], motifs


def _entre(q: tuple[float, float, float, float], t: float) -> float:
    """La courbe lisse qui passe par q[1] (t = 0) et q[2] (t = 1) (Catmull-Rom)."""
    a, b, c, d = q
    return b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))


def rosace_relevee(lignes: list[str], nombre: int, diametre: float, epaisseur: float, tourne: float = 0.0, forme: tuple[float, float] = (1.0, 1.0)) -> list[Face]:
    """Le corps fermé d'une rosace dont le relief a été pris sur les photos (logement.ReleveRosace) : la matière même de la photo, pas une forme de la liste. D'un point
    relevé à l'autre, la surface est lisse."""
    rayon, n = diametre / 2, len(lignes)
    hauteurs = [[int(ligne[k:k + 2], 16) / 255 * epaisseur for k in range(0, len(ligne), 2)] for ligne in lignes]
    au_bord = max(4, 4 * math.ceil(2 * math.pi * rayon / nombre / GRAIN / 4))  # points d'une répétition ; deux fois moins à mi-chemin du centre, puis encore

    def tour(rang: int, points: int) -> list[float]:
        """La hauteur de cette ligne, en tant de points d'une répétition ; au-delà du bord : le plafond."""
        if rang >= n:
            return [0.0] * points
        hs, sortie = hauteurs[max(0, rang)], []
        for q in range(points):
            k, f = divmod(q / points * len(hs), 1.0)
            sortie.append(_entre(tuple(hs[(int(k) + d) % len(hs)] for d in (-1, 0, 1, 2)), f))
        return sortie

    rangs = max(4, math.ceil(rayon / GRAIN))
    boucles = [[(rayon, 0.0)] * (au_bord * nombre)]
    for i in range(rangs - 1, -1, -1):
        r = (i + 0.5) / rangs
        points = au_bord if r > 0.5 else au_bord // 2 if r > 0.25 else au_bord // 4
        k, f = divmod(r * n - 0.5, 1.0)
        quatre = [tour(int(k) + d, points) for d in (-1, 0, 1, 2)]
        boucles.append([(r * rayon, max(0.0, _entre(q, f))) for q in zip(*quatre)] * nombre)
    places: list[list[Point3]] = []
    for boucle in boucles:
        pas = 2 * math.pi / len(boucle)
        places.append([(r * forme[0] * math.cos(q * pas + math.radians(tourne)), r * forme[1] * math.sin(q * pas + math.radians(tourne)), w) for q, (r, w) in enumerate(boucle)])
    corps: list[Face] = [places[0][::-1]]
    for a, b in zip(places, places[1:]):
        k = len(a) // len(b)  # (là où le nombre de points diminue de moitié, une face de l'un touche deux faces de l'autre)
        corps += [[*(a[(k * i + j) % len(a)] for j in range(k + 1)), b[(i + 1) % len(b)], b[i]] for i in range(len(b))]
    return corps + [places[-1]]


def facettes(faces: list[Face]) -> int:
    """Le nombre de triangles de ces faces (ce que porte la carte graphique)."""
    return sum(len(f) - 2 for f in faces)


__all__ = ["BAGUETTES", "CORNICHES", "FAMILLES", "FORMES", "MOTIFS", "PLINTHES", "ROSACES", "adoucir", "cadre", "coudre", "coupe_au_plafond", "coupe_au_sol",
           "coupe_sur_un_mur", "dessine", "echelles", "facettes", "gradins", "morceler", "motif_le_long", "pilastre", "profil", "Releve", "releve", "repartir", "rosace", "rosace_relevee", "se_croise",
           "tirer", "tour_de_cadre"]
