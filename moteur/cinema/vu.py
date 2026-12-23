"""CE QUE LE SPECTATEUR VOIT de chaque pièce (22/12/2026, NT : « depuis la porte, regard au loin »).

Pourquoi : le contrôleur comptait les secondes que la caméra passe DANS une pièce. Une petite pièce filmée depuis sa porte valait
donc zéro, et une caméra entrée dans la salle de bains pour regarder ailleurs comptait comme une salle de bains bien montrée
(essai raté du 22/12 après-midi sur app-004 : la note montait, la pièce avait disparu du film). Ici on mesure ce qui est À
L'ÉCRAN : image par image, la part du sol de la pièce et la part de ses meubles que l'image montre vraiment (dans le champ,
sans mur, porte ni meuble haut devant, et assez loin pour ne pas passer sous le bord de l'image).

Le contrôleur (controle.py) s'en sert pour noter le film, et le planificateur (planificateur.py) pour choisir l'endroit de la
porte d'où une petite pièce se voit le mieux : les deux ont donc la même définition de « bien montrée ».
"""
from __future__ import annotations

import math

import numpy as np

from moteur import realisateur as rz
from moteur.cinema.reglages import CIRCULATION, VOL_HAUTEUR_M, VOL_TANGAGE_DEG

CHAMP_DEMI_DEG = 45.0  # demi-champ horizontal d'un 18 mm sur un capteur de 36 mm
CHAMP_DEMI_HAUT_DEG = 29.4  # demi-champ vertical du même objectif, image 16/9
CASE_M = 0.20  # le sol de la pièce est découpé en carreaux de cette taille
REPERE_M = 0.90  # un endroit de la pièce est « vu » quand on y verrait un plan de travail, une vasque, un dossier de chaise
VU_MIN_S = 0.5  # il faut au moins ça à l'écran pour que l'œil l'enregistre
A_L_ECRAN = 0.25  # la pièce est « à l'écran » quand l'image montre au moins cette part de son sol
CACHE_VUE_M = 1.4  # un meuble plus haut que ça cache ce qu'il y a derrière (comme realisateur.Scene2D)
# LE TEMPS À L'ÉCRAN QUE MÉRITE UNE PIÈCE (NT, 22/12/2026, 23 h 02 : « pièces plus longues ») : salle de bains de 4 m², 5 s ; chambre de
# 12 m², 8 s ; grand séjour, 11 s. Le rythme (rythme.py) le vise, le contrôleur note ce qui manque.
PIECE_S, PIECE_S_PAR_M2, PIECE_MAX_S = 3.0, 0.45, 11.0


def pieces_a_montrer(logement: dict) -> list[str]:
    """Les pièces que le film doit montrer : ni un placard ni un couloir, et quelque chose à y voir (une fenêtre ou un meuble).
    Le contrôleur les juge TOUTES, même celles que le trajet a laissées de côté : une pièce oubliée est un défaut du film."""
    scene = rz.Scene2D(logement)
    centres = [tuple(float(v) for v in np.asarray(poly, float).mean(0)) for _, poly in scene.meubles]
    return [p["id"] for p in logement["pieces"]
            if len(p.get("contour") or []) >= 3 and rz._type(p) not in rz.SANS_INTERET and rz._type(p) not in CIRCULATION
            and (scene.a_une_fenetre(p) or any(rz._dedans(c, p["contour"]) for c in centres))]


def temps_merite(piece: dict) -> float:
    return min(PIECE_S + PIECE_S_PAR_M2 * rz._aire(piece["contour"]), PIECE_MAX_S)


def cases_de_la_piece(piece: dict, voir: rz.Scene2D | None = None, pas: float = CASE_M) -> np.ndarray:
    """Les carreaux du sol de la pièce (leurs centres), sans ceux qu'un mur ou un meuble haut occupe (on ne les verra jamais)."""
    contour = [tuple(map(float, q)) for q in piece["contour"]]
    xs, ys = [q[0] for q in contour], [q[1] for q in contour]
    pleins = [] if voir is None else [*voir.pleins, *(poly for m, poly in voir.meubles if _haut(m) > CACHE_VUE_M and _bas(m) < 1.0)]
    cases = [(x, y) for x in np.arange(min(xs) + pas / 2, max(xs), pas) for y in np.arange(min(ys) + pas / 2, max(ys), pas)
             if rz._dedans((x, y), contour) and not any(rz._dedans((x, y), [tuple(q) for q in poly]) for poly in pleins)]
    return np.array(cases, float).reshape(-1, 2)


def _bas(m: dict) -> float:
    return float(m.get("altitude") or 0.0)


def _haut(m: dict) -> float:
    d = m.get("dimensions") or []
    return _bas(m) + (float(d[2]) if len(d) > 2 else 1.0)


def distance_mini(hauteur_camera: float, tangage: float, repere: float = REPERE_M) -> float:
    """À partir de quelle distance un point à `repere` m du sol entre dans l'image par le bas."""
    bas_image = math.radians(min(CHAMP_DEMI_HAUT_DEG - tangage, 85.0))  # (tangage négatif = la caméra plonge)
    return max(0.0, hauteur_camera - repere) / math.tan(bas_image)


class PiecesVues:
    """Le sol et les meubles des pièces `ids`, prêts à être comparés à ce que voit la caméra. `voir` : le logement comme la
    caméra le voit (portes ouvertes, battants)."""

    def __init__(self, logement: dict, voir: rz.Scene2D, ids: list[str]):
        par_id = {p["id"]: p for p in logement["pieces"]}
        self.ids = [i for i in dict.fromkeys(ids) if i in par_id and len(par_id[i].get("contour") or []) >= 3]
        self.cases = {i: cases_de_la_piece(par_id[i], voir) for i in self.ids}
        self.objets = {i: [] for i in self.ids}
        for k, (m, poly) in enumerate(voir.meubles):
            if str(m.get("id", "")).startswith("battant-"):
                continue
            centre = tuple(float(v) for v in np.asarray(poly, float).mean(0))
            for i in self.ids:
                if rz._dedans(centre, par_id[i]["contour"]):
                    self.objets[i].append((k, centre, _haut(m)))
                    break
        self.temps_sol = {i: np.zeros(len(self.cases[i])) for i in self.ids}
        self.temps_objets = {i: np.zeros(len(self.objets[i])) for i in self.ids}
        self.secondes = {i: 0.0 for i in self.ids}

    def sol_vu(self, ident: str, rayons: dict, xy, caps, hauteur: float = VOL_HAUTEUR_M, tangage: float = VOL_TANGAGE_DEG,
               demi: float = CHAMP_DEMI_DEG) -> np.ndarray:
        """Pour chaque direction de `caps`, les carreaux de la pièce que montre l'image (directions × carreaux)."""
        cases, caps = self.cases[ident], np.atleast_1d(np.asarray(caps, float))
        if not len(cases):
            return np.zeros((len(caps), 0), bool)
        d = cases - np.asarray(xy, float)
        loin = np.hypot(d[:, 0], d[:, 1])
        azimut = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
        n = len(rayons["angles"])
        rayon = np.round(azimut / (360.0 / n)).astype(int) % n
        degages = (loin <= rayons["distance"][rayon] + 0.05) & (loin >= distance_mini(hauteur, tangage))
        return degages[None, :] & (np.abs((azimut[None, :] - caps[:, None] + 180) % 360 - 180) <= demi)

    def objets_vus(self, ident: str, rayons: dict, xy, caps, hauteur: float = VOL_HAUTEUR_M, tangage: float = VOL_TANGAGE_DEG,
                   demi: float = CHAMP_DEMI_DEG) -> np.ndarray:
        """Pour chaque direction, les meubles de la pièce que montre l'image : touchés par au moins deux regards du champ (4°),
        et assez loin pour que leur haut soit dans l'image."""
        caps, objets = np.atleast_1d(np.asarray(caps, float)), self.objets[ident]
        sortie = np.zeros((len(caps), len(objets)), bool)
        if not objets:
            return sortie
        champ = np.abs((rayons["angles"][None, :] - caps[:, None] + 180) % 360 - 180) <= demi
        for j, (k, centre, haut) in enumerate(objets):
            if math.dist(centre, xy) < distance_mini(hauteur, tangage, haut):
                continue
            touche = np.array([k in vus for vus in rayons["meubles"]])
            sortie[:, j] = (champ & touche[None, :]).sum(1) >= 2
        return sortie

    def ajouter(self, rayons: dict, xy, cap: float, secondes: float, hauteur: float = VOL_HAUTEUR_M,
                tangage: float = VOL_TANGAGE_DEG) -> None:
        """Une image du film (ou plusieurs pareilles : `secondes`)."""
        for i in self.ids:
            sol = self.sol_vu(i, rayons, xy, cap, hauteur, tangage)[0]
            if not sol.any():
                continue
            self.temps_sol[i] += secondes * sol
            self.temps_objets[i] += secondes * self.objets_vus(i, rayons, xy, cap, hauteur, tangage)[0]
            if float(sol.mean()) >= A_L_ECRAN:
                self.secondes[i] += secondes

    def bilan(self) -> dict:
        """{pièce : part du sol vue, part des meubles vus (None : pas de meuble), part montrée, secondes à l'écran}."""
        sortie = {}
        for i in self.ids:
            sol = float((self.temps_sol[i] >= VU_MIN_S).mean()) if len(self.temps_sol[i]) else 0.0
            objets = float((self.temps_objets[i] >= VU_MIN_S).mean()) if len(self.temps_objets[i]) else None
            sortie[i] = {"sol": round(sol, 2), "objets": None if objets is None else round(objets, 2),
                         "montree": round(part_montree(sol, objets), 2), "secondes": round(self.secondes[i], 1)}
        return sortie


def part_montree(sol, objets):
    """La pièce est montrée par son sol et par ses meubles, à parts égales (le sol seul quand elle n'a pas de meuble)."""
    return sol if objets is None else (sol + objets) / 2
