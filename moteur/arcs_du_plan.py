"""LE SENS DES PORTES, LU SUR LE DESSIN DU PLAN (26/12/2026).

Pourquoi : un plan dessine presque toujours chaque porte OUVERTE, un trait (le battant) et un quart de cercle (sa course). Personne ne
le lisait : le sens était deviné, ou déduit des photos (moteur/sens_des_portes.py), et la porte de la chambre d'app-004 a été posée à
l'envers alors que le plan le montrait. Le dessin dit les gonds ET le côté, pour toutes les portes à la fois.

Comment : une porte a quatre façons de s'ouvrir (gonds à un bout ou à l'autre, d'un côté ou de l'autre du mur), et trois dessins : un arc et
son battant ; deux demi-arcs (deux battants) ; un battant de biais, sans arc. Chacun a une place connue, à quelques pixels près (la place et
la largeur lues d'une porte sont approximatives). On y cherche un trait ISOLÉ : de l'encre là, rien juste à côté, ce qui vaut pour un trait
pâle comme pour un trait noir ; là où un texte passe dessus, on ne sait pas, et le reste du trait décide. Une façon l'emporte si son dessin
est là et nettement plus que tous les autres.

MIEUX VAUT NE RIEN DIRE QUE SE TROMPER : le sens lu ici passe avant celui que Claude a lu. Rien n'est dit d'un arc sans battant (la ligne de
marche d'un escalier), de traits de biais qui se répètent (des hachures, un parquet), d'une flèche, d'une porte coulissante, d'un dessin
illisible. Les portes d'un placard ne sont pas lues : elles n'ont pas de sens dans la maquette (battantes ou coulissantes,
moteur/habillage.py), et les coulissantes d'un placard d'app-005 en avaient reçu un, faux.

Où : `poser` écrit le sens sur chaque porte au moment de préparer l'écran de vérification (moteur/preparer_verification.py), quel que soit
le lecteur du plan (Claude ou Atelya) ; l'écran dessine alors l'arc plein, posé sur celui du plan, et la personne peut le retourner. Pour un
logement déjà vérifié : outils/lecture_claude/sens_du_plan.py. Pour mesurer une version : outils/lecture_claude/banc_sens_du_plan.py (PC).

Mesuré sur 3 230 portes de plans fabriqués, lues à 1,5 px près, dont 1 335 dessinées exprès comme sur les vrais plans où la PREMIÈRE version
se trompait (26/12/2026 : une porte sur huit fausse sur 20 vrais plans, alors qu'elle n'en ratait aucune sur les plans fabriqués d'avant) :
UNE fausse. Ont une réponse : 92 à 94 % des arcs, 92 % des portes doubles, 71 % des battants de biais, 48 % des traits très pâles.
"""
from __future__ import annotations

import copy
import math

import cv2
import numpy as np

ECHELLE_DE_LECTURE = 90.0  # px par m : un plan plus grand est réduit à cela (un trait y fait 1 à 3 px, quel que soit le scan)
TRAIT_FIN_M = 0.06  # au-delà, ce n'est plus un trait mais un mur plein
PALE = 14.0  # niveaux de gris : un trait qui se détache d'au moins cela compte autant qu'un trait noir
A_COTE_PX = 5.0  # un trait est ISOLÉ s'il n'y a plus d'encre à cette distance, de part et d'autre
ANGLES = np.radians(np.arange(6, 87, 3.0))  # l'arc, du battant fermé (0°) au battant ouvert (90°), sans ses deux bouts
LE_LONG = np.linspace(0.12, 0.95, 24)  # le battant, de ses gonds à son bout libre
PART_DE_L_ARC = 0.7  # l'arc compte plus que le battant : un mur ou un meuble peut avoir la place d'un battant, pas celle d'un arc
CONTINU = 0.5  # chaque tiers du trait en a au moins cette part : un texte ou un autre trait posé là n'en couvre qu'un bout
CONNU = 0.5  # un texte par-dessus cache au plus cette part du trait
GLISSE = 0.06  # les gonds sont cherchés à ± cette part de l'ouverture
RAYONS = (0.82, 1.05)  # … et le battant fait cette part de l'ouverture
NOTE_MIN = 0.55  # le dessin trouvé (arc et battant) est là au moins à ce point (1 : partout)…
ARC_MIN = 0.5  # … son arc aussi…
AVANCE = 0.12  # … et il l'est plus que celui de toute autre façon de s'ouvrir, d'au moins cela
BATTANT_MIN = 0.3  # un arc sans son battant, ni un mur qui le cacherait : la ligne de marche d'un escalier tournant
DEUX_BATTANTS_M = 0.70  # à partir de cette largeur, on essaie aussi deux battants, chacun sur la moitié de l'ouverture

# LE BATTANT DESSINÉ DE BIAIS, SANS SON ARC : un trait qui part des gonds, à 45° environ (de 25 à 65°), et s'arrête là
BIAIS = (24, 67)
BIAIS_FRANC = (33, 58)  # entre ces angles, il ne peut pas être la corde d'un arc : il interdit de lire un arc à sa place
BIAIS_A_COTE_PX = 7.0  # (le battant est souvent un rectangle : deux traits, à 4 ou 5 px l'un de l'autre)
BIAIS_GLISSE = 0.05
BIAIS_RAYONS = (0.75, 1.05)
BIAIS_CONTINU = 0.6
BIAIS_SEUL = (10.0, 0.45)  # de 10 px à 45 cm de part et d'autre, aucun autre trait du même angle : sinon ce sont des hachures
BIAIS_MIN = 0.85  # un trait franc d'un bout à l'autre…
BIAIS_AVANCE = 0.35  # … plus que tout autre biais, et plus que tout arc, d'au moins cela


class Dessin:
    """Un plan prêt à être lu : ses traits fins (en niveaux de gris au-dessus du fond), ses endroits sombres, son facteur de réduction."""

    def __init__(self, gris: np.ndarray, px_par_m: float):
        if np.median(gris[::4, ::4]) < 128:
            gris = 255 - gris  # un plan clair sur fond sombre
        self.facteur = min(1.0, ECHELLE_DE_LECTURE / px_par_m)
        if self.facteur < 1.0:
            gris = cv2.resize(gris, None, fx=self.facteur, fy=self.facteur, interpolation=cv2.INTER_AREA)
        self.px_par_m = px_par_m * self.facteur
        cote, voisins = max(5, int(round(TRAIT_FIN_M * self.px_par_m)) | 1), np.ones((3, 3), np.uint8)
        fins = cv2.morphologyEx(gris, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (cote, cote))).astype(np.float32)
        self.traits = cv2.dilate(cv2.GaussianBlur(fins, (3, 3), 0.6), voisins)  # (à 1 px près)
        self.sombre = cv2.erode(gris, voisins) < 0.6 * float(np.median(gris[::4, ::4]))


def _isole(milieu: np.ndarray, a_cote: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(la part de trait ISOLÉ de chaque point, de 0 à 1 ; le sait-on ?) : de l'encre au milieu, rien à côté. Autant d'encre à côté qu'au
    milieu : un texte ou un autre dessin passe là, on ne sait pas. Mesurée par rapport au trait lui-même : pâle ou noir, il vaut autant."""
    return np.clip((milieu - a_cote) / np.maximum(milieu, PALE), 0, 1), (milieu < PALE) | (a_cote < 0.5 * milieu)


def _le_long(isole: np.ndarray, su: np.ndarray, continu: float) -> np.ndarray:
    """La part du trait qui est là, sur les points que l'on sait lire ; 0 s'il en manque un tiers."""
    n = isole.shape[-1]
    part = (isole * su).sum(-1) / np.maximum(su.sum(-1), CONNU * n)
    par_tiers = (*isole.shape[:-1], 3, n // 3)
    connus = su.reshape(par_tiers).sum(-1)
    tiers = np.where(connus >= 3, (isole * su).reshape(par_tiers).sum(-1) / np.maximum(connus, 1), np.inf)  # (caché en entier : on ne sait pas)
    return np.where(tiers.min(-1) >= continu * part, part, 0.0)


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
        """Les petits décalages essayés : les gonds le long du mur et en travers, puis `autres`."""
        pas = max(1.0, w / 50)
        return np.meshgrid(np.arange(-glisse * w, glisse * w + 1e-6, pas), np.arange(-glisse * w, epaisseur / 2 + glisse * w, pas), *autres,
                           indexing="ij")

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
        return float(note[k]), float(course[k]), float(battant[k])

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
    return sortie


def sens_dessine(dessin: Dessin, mur, a: float, b: float) -> tuple[dict, int] | None:
    """Le sens que le plan DESSINE à cette porte, {"charniere", "ouvre_vers"} dans le sens de son mur, et son nombre de battants (à deux
    battants, « charniere » ne veut rien dire : « debut » par convention) ; None s'il ne le montre pas, ou pas assez clairement."""
    if b - a < 5:
        return None
    vus = indices(dessin, mur, a, b)

    def classes(*dessins) -> list:
        return sorted(((e, k) for k, e in vus.items() if k[2] in dessins), reverse=True)

    (arc, facon), (second, _) = classes("arc", "double")[:2]
    if arc[0] >= NOTE_MIN and arc[1] >= ARC_MIN and arc[0] - max(second[0], classes("biais franc")[0][0][0]) >= AVANCE:
        return {"charniere": facon[0], "ouvre_vers": facon[1]}, 2 if facon[2] == "double" else 1
    (biais, facon), (second, _) = classes("biais")[:2]
    if biais[0] >= BIAIS_MIN and biais[0] - max(second[0], *(e[1] for e, _ in classes("arc", "double"))) >= BIAIS_AVANCE:
        return {"charniere": facon[0], "ouvre_vers": facon[1]}, 1
    return None


def contredit(lu: dict) -> bool:
    """Le plan et le sens que la porte portait se contredisent (une entrée de ce que rend `poser`). À deux battants, seul le côté compte."""
    if not lu["sens"] or not lu["avant"]:
        return False
    return any(lu["sens"][q] != lu["avant"][q] for q in (("ouvre_vers",) if lu["battants"] == 2 else ("charniere", "ouvre_vers")))


def _donne_dans_un_placard(logement: dict, mur: dict, o: dict) -> bool:
    """La porte ferme un placard, vu d'une pièce (la règle de moteur/habillage.est_placard, sur la forme JSON du logement)."""
    from moteur.habillage import MOTS_PLACARD, PLACARD_MAX, sans_accents
    from moteur.realisateur import _aire, _dedans

    debut, fin = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
    t = (fin - debut) / np.linalg.norm(fin - debut)
    milieu, n = debut + t * (float(o["position"]) + float(o["largeur"]) / 2), np.array([-t[1], t[0]])
    cotes = [next((p for p in logement.get("pieces", []) if len(p.get("contour") or []) >= 3
                   and _dedans(tuple(milieu + n * s * (float(mur["epaisseur"]) / 2 + 0.05)), p["contour"])), None) for s in (1, -1)]
    placards = [p is not None and (bool(p.get("placard")) or (_aire(p["contour"]) <= PLACARD_MAX and any(
        mot in sans_accents(f"{p.get('nom', '')} {p['id']}") for mot in MOTS_PLACARD))) for p in cotes]
    return any(placards) and not all(placards)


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
        if _donne_dans_un_placard(logement, m, o):
            continue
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
