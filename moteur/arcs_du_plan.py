"""LE SENS DES PORTES, LU SUR LE DESSIN DU PLAN (26/12/2026).

Pourquoi : un plan dessine presque toujours chaque porte OUVERTE, un trait (le battant) et un quart de cercle (sa course). Personne ne
le lisait : le sens était deviné, ou déduit des photos (moteur/sens_des_portes.py), et la porte de la chambre d'app-004 a été posée à
l'envers alors que le plan le montrait. Le dessin dit les gonds ET le côté, pour toutes les portes à la fois.

Comment : une porte a quatre façons de s'ouvrir (gonds à un bout ou à l'autre, d'un côté ou de l'autre du mur), et trois dessins : un arc et
son battant ; deux demi-arcs (deux battants) ; un battant de biais, sans arc. Chacun est cherché autour de sa place : la place et la largeur
lues d'une porte sont souvent fausses de 10 à 15 cm. On y cherche un trait ISOLÉ : de l'encre là, rien juste à côté, ce qui vaut pour un
trait pâle comme pour un trait noir ; là où un texte passe dessus, on ne sait pas, et le reste du trait décide. Un battant de biais est un
trait DROIT : vu de l'autre bout de l'ouverture, un arc a presque sa place, mais il se courbe. Une façon l'emporte si son dessin est là et
nettement plus que tous les autres.

MIEUX VAUT NE RIEN DIRE QUE SE TROMPER : le sens lu ici passe avant celui que Claude a lu. Rien n'est dit d'un arc sans battant (la ligne de
marche d'un escalier), d'un arc dont l'intérieur porte des traits en éventail (les marches d'un escalier tournant : son bord et sa première
marche ont la forme exacte d'une porte), de traits de biais qui se répètent (des hachures, un parquet), d'une flèche, d'une porte
coulissante, d'un dessin illisible. Une porte de placard est lue comme une autre : battante, elle a son arc ; coulissante, elle n'en a pas
(son sens ne change rien à la maquette, où ses portes sont battantes ou coulissantes : moteur/habillage.py).

Où : `poser` écrit le sens sur chaque porte au moment de préparer l'écran de vérification (moteur/preparer_verification.py), quel que soit
le lecteur du plan (Claude ou Atelya) ; l'écran dessine alors l'arc plein, posé sur celui du plan, et la personne peut le retourner. Pour un
logement déjà vérifié : outils/lecture_claude/sens_du_plan.py. Pour mesurer une version : outils/lecture_claude/banc_sens_du_plan.py (PC).

Mesuré sur 2 882 portes de plans fabriqués, dont 1 335 dessinées exprès comme sur les vrais plans : UNE fausse. Ont une réponse : 95 à 98 %
des arcs, 93 % des portes doubles, deux battants de biais sur trois, un trait très pâle sur deux. Une porte lue 10 ou 15 cm à côté, ou 20 cm
trop large, garde sa réponse (96 à 98 % des arcs). Ce sont les VRAIS plans qui jugent (le banc) : la première version, sans faute sur les plans
fabriqués, y donnait un sens faux à une porte sur huit ; la deuxième n'en avait plus qu'un seul de faux, mais se taisait pour une porte sur
trois, l'arc bien tracé (elle prenait sa corde pour un battant de biais) ; la troisième, 134 justes et 2 fausses sur 238, deux escaliers. La
quatrième lit aussi les arcs en pointillé (les trous d'un trait se referment) et écarte les escaliers : sur des plans petits et en pointillé, 8
fausses au lieu de 64, pour 4 % de réponses justes en moins.
"""
from __future__ import annotations

import copy
import math

import cv2
import numpy as np

ECHELLE_DE_LECTURE = 90.0  # px par m : tout plan est réduit, ou agrandi, à cela (un trait y fait 1 à 6 px, quel que soit le scan)
AGRANDI_MAX = 3.0
TRAIT_FIN_M = 0.08  # au-delà, ce n'est plus un trait mais un mur plein
TRAIT_FIN_PX = 5.0  # (en pixels du plan reçu : sur un petit plan, un trait d'un ou deux pixels fait déjà 5 cm)
PALE = 14.0  # niveaux de gris : un trait qui se détache d'au moins cela compte autant qu'un trait noir
A_COTE_PX = 5.0  # un trait est ISOLÉ s'il n'y a plus d'encre à cette distance, de part et d'autre
ANGLES = np.radians(np.arange(6, 87, 3.0))  # l'arc, du battant fermé (0°) au battant ouvert (90°), sans ses deux bouts
LE_LONG = np.linspace(0.12, 0.95, 24)  # le battant, de ses gonds à son bout libre
PART_DE_L_ARC = 0.7  # l'arc compte plus que le battant : un mur ou un meuble peut avoir la place d'un battant, pas celle d'un arc
CONTINU = 0.5  # chaque tiers du trait en a au moins cette part : un texte ou un autre trait posé là n'en couvre qu'un bout
CONNU = 0.5  # un texte par-dessus cache au plus cette part du trait
GLISSE = 0.2  # les gonds sont cherchés à ± cette part de l'ouverture, le long du mur : la place lue est souvent fausse de 10 à 15 cm…
EN_TRAVERS = 0.06  # … à ± celle-ci en travers…
RAYONS = (0.72, 1.2)  # … et le battant fait cette part de l'ouverture
NOTE_MIN = 0.55  # le dessin trouvé (arc et battant) est là au moins à ce point (1 : partout)…
ARC_MIN = 0.5  # … son arc aussi…
AVANCE = 0.12  # … et il l'est plus que celui de toute autre façon de s'ouvrir, d'au moins cela
MARCHES, ESCALIER = 2, -1.0  # des traits en éventail à l'intérieur de l'arc, au moins cela : les marches d'un escalier tournant
BATTANT_MIN = 0.3  # un arc sans son battant, ni un mur qui le cacherait : la ligne de marche d'un escalier tournant
DEUX_BATTANTS_M = 0.70  # à partir de cette largeur, on essaie aussi deux battants, chacun sur la moitié de l'ouverture

# LE BATTANT DESSINÉ DE BIAIS, SANS SON ARC : un trait qui part des gonds, à 45° environ (de 25 à 65°), et s'arrête là
BIAIS = (24, 67)
BIAIS_FRANC = (33, 58)  # entre ces angles, il ne peut pas être la corde d'un arc : il interdit de lire un arc à sa place
BIAIS_A_COTE_PX = 7.0  # (le battant est souvent un rectangle : deux traits, à 4 ou 5 px l'un de l'autre)
BIAIS_GLISSE = 0.15  # (moins loin que l'arc : un trait droit se confond plus vite avec autre chose)
BIAIS_RAYONS = (0.75, 1.05)
BIAIS_CONTINU = 0.6
BIAIS_SEUL = (10.0, 0.45)  # de 10 px à 45 cm de part et d'autre, aucun autre trait du même angle : sinon ce sont des hachures
BIAIS_MIN = 0.85  # un trait franc d'un bout à l'autre…
BIAIS_AVANCE = 0.35  # … plus que tout autre biais, et plus que tout arc, d'au moins cela
COURBE = 0.25  # … et droit : sa flèche est au plus cette part de celle qu'aurait l'arc de la porte


class Dessin:
    """Un plan prêt à être lu : ses traits fins (en niveaux de gris au-dessus du fond), ses endroits sombres, son facteur d'échelle."""

    def __init__(self, gris: np.ndarray, px_par_m: float):
        if np.median(gris[::4, ::4]) < 128:
            gris = 255 - gris  # un plan clair sur fond sombre
        self.facteur = min(AGRANDI_MAX, ECHELLE_DE_LECTURE / px_par_m)
        gris = cv2.resize(gris, None, fx=self.facteur, fy=self.facteur, interpolation=cv2.INTER_AREA if self.facteur < 1 else cv2.INTER_CUBIC)
        self.px_par_m = px_par_m * self.facteur
        cote, voisins = int(round(max(TRAIT_FIN_M * self.px_par_m, TRAIT_FIN_PX * max(1.0, self.facteur)))) | 1, np.ones((3, 3), np.uint8)
        fins = cv2.morphologyEx(gris, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (cote, cote))).astype(np.float32)
        self.traits = cv2.dilate(cv2.GaussianBlur(fins, (3, 3), 0.6), voisins)  # (à 1 px près)
        self.sombre = cv2.erode(gris, voisins) < 0.6 * float(np.median(gris[::4, ::4]))


def _isole(milieu: np.ndarray, a_cote: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(la part de trait ISOLÉ de chaque point, de 0 à 1 ; le sait-on ?) : de l'encre au milieu, rien à côté. Autant d'encre à côté qu'au
    milieu : un texte ou un autre dessin passe là, on ne sait pas. Mesurée par rapport au trait lui-même : pâle ou noir, il vaut autant."""
    return np.clip((milieu - a_cote) / np.maximum(milieu, PALE), 0, 1), (milieu < PALE) | (a_cote < 0.5 * milieu)


def _voisins(trait: np.ndarray, choisir) -> np.ndarray:
    """Chaque point du trait devient le plus fort (np.maximum) ou le plus faible (np.minimum) de lui et de ses deux voisins."""
    entre = choisir(trait[..., 1:], trait[..., :-1])
    return np.concatenate([entre[..., :1], choisir(entre[..., 1:], entre[..., :-1]), entre[..., -1:]], -1)


def _le_long(isole: np.ndarray, su: np.ndarray, continu: float) -> np.ndarray:
    """La part du trait qui est là, sur les points que l'on sait lire ; 0 s'il en manque un tiers. Un trait en pointillé est refermé d'abord :
    un trou de deux points au plus (6 à 8 cm) entre deux points encrés n'en est pas un."""
    n, isole = isole.shape[-1], _voisins(_voisins(isole * su, np.maximum), np.minimum)
    part = (isole * su).sum(-1) / np.maximum(su.sum(-1), CONNU * n)
    par_tiers = (*isole.shape[:-1], 3, n // 3)
    connus = su.reshape(par_tiers).sum(-1)
    tiers = np.where(connus >= 3, (isole * su).reshape(par_tiers).sum(-1) / np.maximum(connus, 1), np.inf)  # (caché en entier : on ne sait pas)
    return np.where(tiers.min(-1) >= continu * part, part, 0.0)


def _fleche(encre: np.ndarray, travers: np.ndarray, le_long: np.ndarray) -> float:
    """De combien un trait se courbe, en pixels : l'encre lue en travers de lui (une ligne par écart), à chaque point de sa longueur."""
    haut = encre.max(0)
    net = np.clip(encre - (haut + encre.min(0)) / 2, 0, None)
    crete, vus = (net * travers).sum(0) / np.maximum(net.sum(0), 1e-6), haut >= PALE
    if vus.sum() < len(le_long) / 2:
        return 0.0
    x, y = 2 * (le_long[vus] - le_long[0]) / (le_long[-1] - le_long[0]) - 1, crete[vus]
    colonnes, poids = np.stack([np.ones_like(x), x, x * x], 1), np.ones_like(x)
    for _ in range(6):  # (au plus petit écart, pas au plus petit carré : un autre trait qui le croise ne le courbe pas)
        courbe = np.linalg.lstsq(colonnes * poids[:, None], y * poids, rcond=None)[0]
        poids = 1 / np.sqrt(np.maximum(np.abs(y - colonnes @ courbe), 0.35))
    return abs(float(courbe[2]))


def indices(dessin: Dessin, mur, a: float, b: float) -> dict[tuple[str, str, str], tuple[float, float, float]]:
    """{(charniere, ouvre_vers, dessin): (note, trait, reste)}, de 0 à 1, pour la porte qui va de `a` à `b` le long du mur (x0, y0, x1, y1,
    épaisseur), en pixels du plan d'origine, y vers le bas. Dessins : « arc » (l'arc, puis son battant), « double » (le moins bon des deux
    battants), « biais » et « biais franc » (le battant sans arc, puis ce qui le prolonge au-delà de son bout)."""
    x0, y0, x1, y1, epaisseur = (v * dessin.facteur for v in mur)
    a, b = a * dessin.facteur, b * dessin.facteur
    longueur = math.hypot(x1 - x0, y1 - y0)
    t = np.array([x1 - x0, y1 - y0]) / longueur
    n = np.array([t[1], -t[0]])  # la gauche du mur, l'image ayant y vers le bas
    H, W = dessin.traits.shape

    def regarder(gond: float, bout: float, cote: int):
        """La lecture d'une carte du plan dans le repère de la porte : `u` depuis les gonds vers le bout, `v` vers le côté où elle s'ouvre."""
        o, s = np.array([x0, y0]) + t * gond, t * math.copysign(1.0, bout - gond)

        def lire(u, v, carte=dessin.traits):
            x = np.rint(o[0] + u * s[0] + v * cote * n[0]).astype(int)
            y = np.rint(o[1] + u * s[1] + v * cote * n[1]).astype(int)
            dedans = (x >= 0) & (y >= 0) & (x < W) & (y < H)
            return np.where(dedans, carte[np.clip(y, 0, H - 1), np.clip(x, 0, W - 1)], 0.0)
        return lire

    def places(w: float, glisse: float, *autres):
        """Les décalages essayés : les gonds le long du mur et en travers, puis `autres`."""
        pas = max(1.0, w / 50)
        return np.meshgrid(np.arange(-glisse * w, glisse * w + 1e-6, pas), np.arange(-EN_TRAVERS * w, epaisseur / 2 + EN_TRAVERS * w, pas),
                           *autres, indexing="ij")

    def arc(gond: float, bout: float, cote: int) -> tuple[float, float, float]:
        w, lire, d = abs(bout - gond), regarder(gond, bout, cote), A_COTE_PX
        u, v, r = (q[..., None] for q in places(w, GLISSE, np.arange(RAYONS[0] * w, RAYONS[1] * w, max(1.0, w / 50))))
        c, s = np.cos(ANGLES), np.sin(ANGLES)
        course = _le_long(*_isole(lire(u + r * c, v + r * s), np.maximum(lire(u + (r - d) * c, v + (r - d) * s), lire(u + (r + d) * c, v + (r + d) * s))),
                          CONTINU)
        droit, le_long = np.broadcast_to(u, (*u.shape[:-1], len(LE_LONG))), v + r * LE_LONG  # (un battant est souvent deux traits : un côté vide suffit)
        isole, su = _isole(lire(droit, le_long), np.minimum(lire(droit - d, le_long), lire(droit + d, le_long)))
        battant = (isole * su).sum(-1) / np.maximum(su.sum(-1), CONNU * len(LE_LONG))
        note = PART_DE_L_ARC * course + (1 - PART_DE_L_ARC) * battant
        k = np.unravel_index(int(np.argmax(note)), note.shape)
        if battant[k] < BATTANT_MIN and lire(droit[k], le_long[k], dessin.sombre).mean() < 0.6:
            return 0.0, float(course[k]), float(battant[k])  # un arc tout seul, sans rien là où serait son battant : pas une porte
        if course[k] >= ARC_MIN and marches(lire, float(u[k][0]), float(v[k][0]), float(r[k][0])) >= MARCHES:
            return ESCALIER, float(course[k]), float(battant[k])
        return float(note[k]), float(course[k]), float(battant[k])

    def marches(lire, u: float, v: float, r: float) -> int:
        """Combien de traits partent en éventail des gonds, à l'intérieur de l'arc : les marches d'un escalier tournant (une porte n'en a pas)."""
        angles, q = np.radians(np.arange(9.0, 82.0, 1.0))[:, None], r * np.linspace(0.45, 0.92, 12)
        encre = lire(u + q * np.cos(angles), v + q * np.sin(angles)) >= PALE
        rayon = encre.mean(1) >= 0.8
        larges = np.diff(np.flatnonzero(np.diff(np.concatenate([[0], rayon, [0]]))))[::2]
        return int((larges * math.radians(1.0) * 0.7 * r < 0.12 * r).sum())  # (une plage d'encre plus large qu'un trait n'est pas une marche)

    def biais(gond: float, bout: float, cote: int, de: float, a_: float) -> tuple[float, float, float]:
        w, lire, d = abs(bout - gond), regarder(gond, bout, cote), BIAIS_A_COTE_PX
        u, v, r, angle = (q[..., None] for q in places(w, BIAIS_GLISSE, np.arange(BIAIS_RAYONS[0], BIAIS_RAYONS[1] + 1e-6, 0.05) * w,
                                                       np.radians(np.arange(de, a_, 3.0))))
        c, s = np.cos(angle), np.sin(angle)

        def trait(parts, ou=..., a_cote=0.0):
            q, cc, ss = r[ou] * parts, c[ou], s[ou]
            uu, vv = u[ou] + q * cc - a_cote * ss, v[ou] + q * ss + a_cote * cc
            return _isole(lire(uu, vv), np.maximum(lire(uu - d * ss, vv + d * cc), lire(uu + d * ss, vv - d * cc)))
        le_long = np.linspace(0.1, 0.97, 24)
        battant = _le_long(*trait(le_long), BIAIS_CONTINU)
        isole, su = trait(1.0 + np.linspace(4.0, 14.0, 6) / w)  # au-delà de son bout, plus rien : sinon c'est un autre trait qui passe là
        apres = (isole * su).mean(-1)
        k = np.unravel_index(int(np.argmax(battant - apres)), battant.shape)
        # d'autres traits du même angle à côté : des hachures (parquet, terrasse), pas un battant
        ecarts = np.arange(BIAIS_SEUL[0], BIAIS_SEUL[1] * dessin.px_par_m, 2.0)[:, None]
        hachures = float(_le_long(*trait(le_long, k, np.concatenate([-ecarts, ecarts])), CONTINU).max())
        # un trait courbe : la corde d'un arc vu de travers (la porte a été lue 15 ou 20 cm trop loin), pas un battant
        travers, q = np.arange(-6.0, 7.0)[:, None], r[k] * le_long
        if _fleche(lire(u[k] + q * c[k] - travers * s[k], v[k] + q * s[k] + travers * c[k]), travers, le_long) > COURBE * float(r[k][0]) ** 2 / (8 * w):
            return 0.0, float(battant[k]), float(apres[k])
        return float(battant[k] - apres[k]) - hachures, float(battant[k]), float(apres[k])

    sortie = {}
    for cote, nom in ((1, "gauche"), (-1, "droite")):
        for bout, g, h in (("debut", a, b), ("fin", b, a)):
            sortie[(bout, nom, "arc")] = arc(g, h, cote)
            franc = biais(g, h, cote, *BIAIS_FRANC)
            sortie[(bout, nom, "biais franc")] = franc
            sortie[(bout, nom, "biais")] = max(franc, biais(g, h, cote, BIAIS[0], BIAIS_FRANC[0] - 1), biais(g, h, cote, BIAIS_FRANC[1] + 1, BIAIS[1]))
        if (b - a) >= DEUX_BATTANTS_M * dessin.px_par_m:  # deux battants : leur sens n'est plus que le côté où ils s'ouvrent
            sortie[("debut", nom, "double")] = min(arc(a, (a + b) / 2, cote), arc(b, (a + b) / 2, cote))
        if any(sortie[(bout, nom, "arc")][0] == ESCALIER for bout in ("debut", "fin")):  # de ce côté, rien n'est une porte
            sortie = {k: (0.0, *e[1:]) if k[1] == nom else e for k, e in sortie.items()}
    return sortie


def sens_dessine(dessin: Dessin, mur, a: float, b: float) -> tuple[dict, int] | None:
    """Le sens que le plan DESSINE à cette porte, {"charniere", "ouvre_vers"} dans le sens de son mur, et son nombre de battants (à deux
    battants, « charniere » ne veut rien dire : « debut » par convention) ; None s'il ne le montre pas, ou pas assez clairement."""
    if b - a < 5:
        return None
    vus = indices(dessin, mur, a, b)

    def meilleure(dessins, sauf=None, valeur=0) -> tuple[float, tuple | None]:
        """Le plus fort de ces dessins et sa façon ; avec `sauf`, parmi ceux qui diraient un autre sens qu'elle."""
        return max(((e[valeur], k) for k, e in vus.items() if k[2] in dessins and (sauf is None or _autre_sens(sauf, k))), default=(0.0, None))

    note, facon = meilleure(("arc", "double"))
    if note >= NOTE_MIN and vus[facon][1] >= ARC_MIN and note - meilleure(("arc", "double", "biais franc"), facon)[0] >= AVANCE:
        return {"charniere": facon[0], "ouvre_vers": facon[1]}, 2 if facon[2] == "double" else 1
    note, facon = meilleure(("biais",))
    if note >= BIAIS_MIN and note - max(meilleure(("biais",), facon)[0], meilleure(("arc", "double"), facon, 1)[0]) >= BIAIS_AVANCE:
        return {"charniere": facon[0], "ouvre_vers": facon[1]}, 1
    return None


def _autre_sens(facon: tuple[str, str, str], autre: tuple[str, str, str]) -> bool:
    """`autre` dirait-elle un autre sens que `facon` ? (Un arc et un trait de biais aux mêmes gonds disent la même chose ; à deux battants,
    seul le côté compte, mais une porte à un battant n'a pas de gonds sûrs si deux battants sont presque aussi visibles.)"""
    return autre[1] != facon[1] or (facon[2] != "double" and (autre[0] != facon[0] or autre[2] == "double"))


def contredit(lu: dict) -> bool:
    """Le plan et le sens que la porte portait se contredisent (une entrée de ce que rend `poser`). À deux battants, seul le côté compte."""
    if not lu["sens"] or not lu["avant"]:
        return False
    return any(lu["sens"][q] != lu["avant"][q] for q in (("ouvre_vers",) if lu["battants"] == 2 else ("charniere", "ouvre_vers")))


def poser(logement: dict, gris: np.ndarray, vers_image) -> tuple[dict, dict[str, dict]]:
    """Le logement (copie) avec le sens que le plan dessine à ses portes, et ce que le dessin dit de chacune : {porte: {"sens" (None : le plan ne
    le montre pas), "battants" (1 ou 2), "avant" (le sens qu'elle portait)}}. Le dessin passe avant un sens déjà écrit : c'est au lecteur du plan qu'il répond ;
    ne pas l'appeler sur un logement qu'une personne a corrigé sans regarder « avant ». `vers_image` : la matrice 3 × 3 du calage, mètres →
    pixels du plan `gris`."""
    logement, M = copy.deepcopy(logement), np.asarray(vers_image, float)

    def pixel(p) -> np.ndarray:
        u, v, w = M @ (p[0], p[1], 1.0)
        return np.array([u / w, v / w])

    murs = {m["id"]: m for m in logement["murs"]}
    dessin, lus = None, {}
    for o in logement.get("ouvertures", []):
        if o.get("type") != "porte":
            continue
        m = murs[o["mur"]]
        debut, fin = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        t = (fin - debut) / np.linalg.norm(fin - debut)
        p0, p1 = pixel(debut), pixel(fin)
        a, b = (float((pixel(debut + t * s) - p0) @ (p1 - p0)) / float(np.linalg.norm(p1 - p0))
                for s in (float(o["position"]), float(o["position"]) + float(o["largeur"])))
        px_par_m = (b - a) / float(o["largeur"])
        if dessin is None:
            dessin = Dessin(gris, px_par_m)
        sens, battants = sens_dessine(dessin, (*p0, *p1, float(m["epaisseur"]) * px_par_m), a, b) or (None, None)
        lus[o["id"]] = {"sens": sens, "avant": o.get("sens"), "battants": battants}
        if sens:
            o["sens"] = sens
    return logement, lus
