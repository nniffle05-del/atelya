"""LE SENS DES PORTES, LU SUR LE DESSIN DU PLAN (26/12/2026).

Pourquoi : un plan dessine presque toujours chaque porte OUVERTE, un trait (le battant) et un quart de cercle (sa course). Personne ne
le lisait : le sens était deviné, ou déduit des photos (moteur/sens_des_portes.py), et la porte de la chambre d'app-004 a été posée à
l'envers alors que le plan le montrait. C'est la source la plus sûre : elle dit les gonds ET le côté, pour toutes les portes à la fois.

Comment : une porte a quatre façons de s'ouvrir (gonds à un bout ou à l'autre, d'un côté ou de l'autre du mur). Chacune se dessine à
une place connue, à quelques pixels près (la place et la largeur lues d'une porte sont approximatives) : on y mesure l'encre, le long
de l'arc et le long du battant, sur la carte des traits fins du plan. Une façon l'emporte si son dessin est là (ENCRE_MIN) et nettement
plus que les trois autres (AVANCE). Sinon on ne dit rien : un plan sans arcs, une porte coulissante, un dessin illisible.

Où : `poser` écrit le sens sur chaque porte au moment de préparer l'écran de vérification (moteur/preparer_verification.py), quel que soit
le lecteur du plan (Claude ou Atelya) ; l'écran dessine alors l'arc plein, posé sur celui du plan, et la personne peut le retourner. Pour un
logement déjà vérifié : outils/lecture_claude/sens_du_plan.py.

Mesuré sur 3 491 portes de plans fabriqués (moteur/generateur, ses styles les plus divers), lues à 1,5 px près : 96 % des 3 326 portes dont le
plan dessine l'arc ont leur vrai sens, AUCUNE un faux, les autres restent sans réponse. À refaire sur de vrais plans avant de s'y fier.
"""
from __future__ import annotations

import copy
import math

import cv2
import numpy as np

ECHELLE_DE_LECTURE = 90.0  # px par m : un plan plus grand est réduit à cela (un trait y fait 1 à 3 px, quel que soit le scan)
TRAIT_FIN_M = 0.06  # au-delà, ce n'est plus un trait mais un mur plein
ANGLES = np.radians(np.arange(6, 87, 3.0))  # l'arc, du battant fermé (0°) au battant ouvert (90°), sans ses deux bouts
LE_LONG = np.linspace(0.12, 0.95, 24)  # le battant, de ses gonds à son bout libre
PART_DE_L_ARC = 0.7  # l'arc compte plus que le battant : un mur ou un meuble peut avoir la place d'un battant, pas celle d'un arc
CONTINU = 0.5  # chaque tiers de l'arc a au moins cette part de l'encre moyenne : un texte posé là où il passerait n'en couvre qu'un bout
GLISSE = 0.06  # les gonds sont cherchés à ± cette part de l'ouverture
RAYONS = (0.82, 1.05)  # … et le battant fait cette part de l'ouverture
ENCRE_MIN = 0.45  # le dessin trouvé est plein d'encre au moins à ce point (1 : partout, aussi foncée que les traits du plan)
AVANCE = 0.10  # … et il l'est plus que celui de toute autre façon de s'ouvrir, d'au moins cela
DEUX_BATTANTS_M = 1.10  # à partir de cette largeur, on essaie aussi deux battants, chacun sur la moitié de l'ouverture


class Dessin:
    """Un plan prêt à être lu : la carte de ses traits fins (0 à 1), et son facteur de réduction."""

    def __init__(self, gris: np.ndarray, px_par_m: float):
        if np.median(gris[::4, ::4]) < 128:
            gris = 255 - gris  # un plan clair sur fond sombre
        self.facteur = min(1.0, ECHELLE_DE_LECTURE / px_par_m)
        if self.facteur < 1.0:
            gris = cv2.resize(gris, None, fx=self.facteur, fy=self.facteur, interpolation=cv2.INTER_AREA)
        self.px_par_m = px_par_m * self.facteur
        cote = max(5, int(round(TRAIT_FIN_M * self.px_par_m)) | 1)
        fins = cv2.morphologyEx(gris, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (cote, cote))).astype(np.float32)
        encre = fins[fins > 15]
        plein = max(0.6 * float(np.percentile(encre, 60)), 20.0) if len(encre) else 20.0  # la force d'un trait de CE plan
        self.traits = cv2.dilate(cv2.GaussianBlur(np.minimum(fins / plein, 1.0), (3, 3), 0.7), np.ones((3, 3), np.uint8))


def encres(dessin: Dessin, mur, a: float, b: float) -> dict[tuple[str, str], float]:
    """{(charniere, ouvre_vers): encre trouvée à la place de son arc et de son battant, de 0 à 1}, pour la porte qui va de `a` à `b` le
    long du mur (x0, y0, x1, y1, épaisseur), en pixels du plan d'origine, y vers le bas."""
    x0, y0, x1, y1, epaisseur = (v * dessin.facteur for v in mur)
    a, b = a * dessin.facteur, b * dessin.facteur
    longueur = math.hypot(x1 - x0, y1 - y0)
    t = np.array([x1 - x0, y1 - y0]) / longueur
    n = np.array([t[1], -t[0]])  # la gauche du mur, l'image ayant y vers le bas
    H, W = dessin.traits.shape

    def une(gond: float, bout: float, cote: int) -> np.ndarray:
        """L'encre d'un battant accroché en `gond`, fermé vers `bout`, pour chaque petit décalage essayé."""
        w = abs(bout - gond)
        pas = max(1.0, w / 50)
        le_long, en_travers, rayon = np.meshgrid(np.arange(-GLISSE * w, GLISSE * w + 1e-6, pas),
                                                 np.arange(-GLISSE * w, epaisseur / 2 + GLISSE * w, pas),
                                                 np.arange(RAYONS[0] * w, RAYONS[1] * w, pas), indexing="ij")
        le_long, en_travers, rayon = le_long[..., None], en_travers[..., None], rayon[..., None]
        u = np.concatenate([le_long + rayon * np.cos(ANGLES), np.broadcast_to(le_long, (*le_long.shape[:-1], len(LE_LONG)))], -1)
        v = np.concatenate([en_travers + rayon * np.sin(ANGLES), en_travers + rayon * LE_LONG], -1)
        origine, sens = np.array([x0, y0]) + t * gond, t * math.copysign(1.0, bout - gond)
        x = np.rint(origine[0] + u * sens[0] + v * cote * n[0]).astype(int)
        y = np.rint(origine[1] + u * sens[1] + v * cote * n[1]).astype(int)
        dedans = (x >= 0) & (y >= 0) & (x < W) & (y < H)
        encre = np.where(dedans, dessin.traits[np.clip(y, 0, H - 1), np.clip(x, 0, W - 1)], 0.0)
        tiers = encre[..., :len(ANGLES)].reshape(*encre.shape[:-1], 3, -1).mean(-1)
        arc, battant = tiers.mean(-1), encre[..., len(ANGLES):].mean(-1)
        return np.where(tiers.min(-1) >= CONTINU * arc, PART_DE_L_ARC * arc + (1 - PART_DE_L_ARC) * battant, 0.0)

    sortie = {}
    for cote, nom in ((1, "gauche"), (-1, "droite")):
        sortie[("debut", nom)], sortie[("fin", nom)] = float(une(a, b, cote).max()), float(une(b, a, cote).max())
        if (b - a) >= DEUX_BATTANTS_M * dessin.px_par_m:  # deux battants : leur sens n'est plus que le côté où ils s'ouvrent
            deux = min(float(une(a, (a + b) / 2, cote).max()), float(une(b, (a + b) / 2, cote).max()))
            sortie[("debut", nom)] = max(sortie[("debut", nom)], deux)
    return sortie


def sens_dessine(dessin: Dessin, mur, a: float, b: float) -> dict | None:
    """Le sens que le plan DESSINE à cette porte, {"charniere", "ouvre_vers"} dans le sens de son mur ; None s'il ne le montre pas."""
    if b - a < 5:
        return None
    par_encre = sorted(((e, k) for k, e in encres(dessin, mur, a, b).items()), reverse=True)
    (meilleure, facon), (suivante, _) = par_encre[:2]
    if meilleure < ENCRE_MIN or meilleure - suivante < AVANCE:
        return None
    return {"charniere": facon[0], "ouvre_vers": facon[1]}


def poser(logement: dict, gris: np.ndarray, vers_image) -> tuple[dict, dict[str, dict]]:
    """Le logement (copie) avec le sens que le plan dessine à ses portes, et ce que le dessin dit de chacune : {porte: {"sens" (None : le plan ne
    le montre pas), "avant" (le sens qu'elle portait)}}. Le dessin passe avant un sens déjà écrit : c'est au lecteur du plan qu'il répond ;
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
        sens = sens_dessine(dessin, (*p0, *p1, float(m["epaisseur"]) * px_par_m), a, b)
        lus[o["id"]] = {"sens": sens, "avant": o.get("sens")}
        if sens:
            o["sens"] = sens
    return logement, lus
