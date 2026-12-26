"""Le PLANIFICATEUR du vol (12/11/2026, étape 3 du plan validé par NT) : un seul vol continu, mais pensé comme un film.

Avant, la caméra allait CHERCHER des points (le point de vue d'une pièce, souvent dans un coin ; le fond d'une grande pièce) puis en
revenait : arrêts nets, demi-tours face aux murs (le contrôleur du survol de 50 s : 11 s le nez sur un mur, deux secousses).
Maintenant chaque pièce est MONTRÉE :

    ouverture     départ dans l'entrée, regard vers la plus belle profondeur
    révélation    on franchit la porte d'une pièce en regardant devant soi : la pièce s'ouvre
    valorisation  on passe par le CŒUR de la pièce (l'endroit le plus dégagé, loin de tous les murs) en regardant son plus beau
                  cadrage (moteur/realisateur) ; une grande pièce a deux cœurs
    seuil         une PETITE pièce (salle de bains, petite cuisine) se montre depuis sa porte : la caméra s'arrête sur le seuil,
                  la regarde en entier, et repart (NT, 22/12/2026 : « depuis la porte »)
    panoramique   dans une pièce en cul-de-sac, on s'arrête en douceur au cœur, la caméra pivote lentement (le cadrage d'abord, puis
                  la sortie) et repart : au cœur, aucun mur n'est assez près pour boucher l'image
    conclusion    le film se termine au cœur de la dernière pièce, en ralentissant, sur son plus beau cadrage

Plusieurs ORDRES de visite sont essayés ; les plus prometteurs sont construits en entier et notés par le contrôleur
(moteur/cinema/controle.py) : le meilleur est tourné. Rien à régler à la main (règle n° 21 de NT).
"""
from __future__ import annotations

import itertools
import math
import os
from dataclasses import dataclass, field

import numpy as np

from moteur import realisateur as rz
from moteur.cinema.navigation import (Carte, _cotes, battants_vus, depart_dans_l_entree, distances_depuis,
                                      portes_ouvertes, redresser_aux_portes)
from moteur.cinema.reglages import CIRCULATION, MONTANT_M, PAS_M, PETITE_PIECE_M2, VOL_HAUTEUR_M, VOL_VITESSE
from moteur.cinema.vu import CHAMP_DEMI_DEG, PiecesVues, part_montree, pieces_a_montrer

PORTES_DROITES = False  # portes franchies droit (navigation.redresser_aux_portes) : ESSAYÉ le 12/11/2026, sans gain (app-002 6,8 -> 7,0 s face aux murs, app-001 note 74 -> 65) : écarté
DEGAGE_PART = 0.9
DEGAGE_MAX_M = 1.4  # au-delà, assez dégagé pour tourner sans voir un mur de près (le contrôleur : mur « proche » < 1,2 m ;
# 2 m ESSAYÉ le 22/12/2026, avec le mur vide compté jusqu'à 2 m : moins bon sur 4 logements sur 6, écarté)
GRANDE_PIECE_M2 = 20.0  # au-delà, la pièce a un second cœur
COEUR_ECART_M = 3.0  # … à au moins ça du premier
PANORAMIQUE_DEG_S = 70.0  # vitesse de rotation du panoramique au cœur d'une pièce en cul-de-sac (45 avant l'avis de NT :
# « dès qu'il se retourne, il prend un peu de temps » ; pas plus de ~70 °/s : au-delà, à 24 images/s, le décor saute)
PANORAMIQUE_MIN_S = 1.2
PAUSE_CADRAGE_S = 0.4  # le temps de regarder le plus beau cadrage…
PAUSE_PAR_M2 = 0.08  # … plus ça par m² au-delà de 10 m² : une grande pièce se regarde plus longtemps (22/12/2026 : le séjour
PAUSE_MAX_S = 2.0  # d'app-004, la pièce principale, n'était montré que 3 s sur 40)
PIECES_DE_VIE = {"sejour", "salon", "salle_a_manger"}  # la pièce principale se regarde plus longtemps…
PAUSE_PIECE_DE_VIE_S = 1.2  # … de ça
SORTIE_DEG_S = 70.0  # puis on se tourne vers la sortie…
SORTIE_EN_VOL = 0.5  # … et on repart quand la moitié de ce dernier virage est faite : la fin du virage se fait en accélérant
DEMI_TOUR_DEG = 120.0  # au cœur d'une pièce, si le chemin repart à plus de ça de là où il arrivait : panoramique
# UN SIMPLE VIRAGE AU CŒUR D'UNE PIÈCE (26/12/2026) : à partir de ça, le film est aussi construit AVEC un arrêt au cœur, et le contrôleur
# garde le meilleur des deux. Vu sur app-004 : la porte de la chambre remise dans son vrai sens, le chemin ne tournait plus que de 117°
# au cœur du séjour ; la caméra n'y entrait plus, coupait le virage et frôlait le montant de la porte (95,5 -> 91,4).
VIRAGE_DEG = 60.0
DIRECTION_M = 0.6  # longueur de chemin pour mesurer d'où l'on arrive et où l'on repart
ORDRES_MAX = 5040  # 7 pièces montrées : on essaie tous les ordres ; au-delà, les plus proches d'abord
CANDIDATS = 4  # ordres construits en entier et notés par le contrôleur
# UNE PETITE PIÈCE SE MONTRE DEPUIS SA PORTE (22/12/2026, NT, carte de 13 h 01). Dedans, la caméra a un mur à moins d'un mètre de
# tous les côtés (app-004, films 1 et 2 : 0:08-0:11, 0:20-0:25). L'endroit exact n'est pas une règle : de chaque place libre
# autour de la porte, et dans chaque direction, on mesure ce que l'image montrerait DE CETTE PIÈCE (moteur/cinema/vu.py : son
# sol, ses meubles) et ce qui boucherait l'image ; la meilleure est gardée. (Premier essai, le même jour : on cherchait le plus
# beau cadrage DEPUIS la porte, sans dire de quelle pièce ; la caméra tournait le dos à la salle de bains.)
DEPUIS_LA_PORTE = os.environ.get("ATELYA_DEPUIS_LA_PORTE", "1") != "0"  # (0 : comme avant, pour comparer)
SEUIL_DEHORS_M = 0.6  # la caméra se tient au plus à ça devant la porte…
SEUIL_DEDANS_M = 0.6  # … ou un pas à l'intérieur
SEUIL_MONTREE_MIN = 0.5  # si la porte ne montre pas au moins cette part de la pièce (pièce en L), on cherche mieux dedans
SEUIL_PROCHE_M = 0.9  # un obstacle plus près que ça bouche l'image
PAUSE_SEUIL_S = 1.3  # le temps de regarder la pièce depuis sa porte
SEUIL_DEPART_DEG = 80.0  # … puis on repart dès que le regard est à moins de ça de la marche : il quitte la pièce en dernier
CONCLUSION_POIDS_S = 6.0  # finir dans la pièce au plus beau cadrage vaut jusqu'à ça de film en plus
# LE FILM FINIT DEVANT LA VUE (22/12/2026, NT : « une belle vue, bien mise en avant ») : dans la dernière pièce, la caméra va tout
# droit vers la plus grande fenêtre et se pose à cette distance de la vitre, d'où la fenêtre remplit le tiers de l'image. En chemin,
# sans s'arrêter, elle découvre la pièce entière : de l'endroit du trajet, et dans la direction, qui en montrent le plus.
FIN_FENETRE = os.environ.get("ATELYA_FIN_FENETRE", "1") != "0"  # (0 : finir au cœur de la pièce, comme avant)
DEVANT_FENETRE_M = (1.5, 1.7, 1.9, 1.3, 2.1)  # la première place libre…
FIN_FENETRE_PART = 0.25  # … d'où la fenêtre fait au moins cette part de la largeur de l'image : une lucarne ne finit pas un film
FENETRE_VIDE_TOLERE = 0.35  # part du coût du vide (vide_dehors) qui ne fait pas reculer : une frange de rue au bas de la vitre
DECOUVERTE_M = 2.5  # la pièce se découvre dans les premiers mètres…
DECOUVERTE_DEG = 75.0  # … sans tourner la tête à plus de ça de la marche (au-delà, la caméra recule)
FIN_TRAJET_MIN_M = 0.8  # trop près de l'entrée de la pièce, on ne traverse rien : finir au cœur
COTE_OUVERT_M = 1.1  # plus large qu'une porte : la pièce est ouverte sur sa voisine
BATTANT_POIDS = 1.0  # un battant de porte ouvert dans l'image cache et n'est pas un sujet (part du champ)


@dataclass
class Plan:
    """Un plan de vol : ce que le reste de la chaîne (trajectoire, regard, caméra) attend, plus ce qu'a décidé le planificateur."""
    scene: rz.Scene2D
    voir: rz.Scene2D
    carte: Carte
    portes: list
    etapes: list  # départ, cœurs (genre « point_de_vue », avec le cap du plus beau cadrage), conclusion
    chemin: list  # cases de la grille
    ordre: list = field(default_factory=list)  # les pièces, dans l'ordre de visite
    pivots: list = field(default_factory=list)  # panoramiques : {"xy", "rang" (dans le chemin), "duree_s", "cap", "piece", "seuil"}
    fin_cap: float | None = None  # le cadrage de la dernière image
    estimation_s: float = 0.0
    montant_m: float = MONTANT_M  # ce que la courbe garde des murs (trajectoire.lisser_vol)


def _ouverte(carte: Carte, piece: dict) -> np.ndarray | None:
    """Une pièce ouverte sur sa voisine (un côté sans mur sur plus de COTE_OUVERT_M : cuisine sur séjour, passage sans porte) : la
    distance de chaque case à son contour, sinon None. Son cœur est DEDANS, pas sur la limite, et son cadrage montre CETTE pièce."""
    dedans = carte.loin_du_bord(piece)
    bord = (dedans > 0) & (dedans <= 1.5 * PAS_M)
    return dedans if bord.any() and float(carte.distance[bord].max()) > COTE_OUVERT_M / 2 else None


def _coeurs(carte: Carte, masque: np.ndarray, grande: bool, portes_xy: list, dedans: np.ndarray | None = None) -> list[tuple[int, int]]:
    """Le cœur d'une pièce : un endroit bien dégagé (à au moins DEGAGE_PART du dégagement le plus grand de la pièce, plafonné à
    DEGAGE_MAX_M) et, parmi ceux-là, le plus proche d'une porte : on montre la pièce sans aller au bout (une cuisine en
    longueur se voit en entier depuis son entrée) ; une grande pièce a un second cœur, loin du premier. `dedans` : _ouverte."""
    d = np.where(masque & carte.libre, carte.distance if dedans is None else np.minimum(carte.distance, dedans), 0.0)
    if d.max() <= 0:
        return []
    assez = d >= DEGAGE_PART * min(float(d.max()), DEGAGE_MAX_M)
    cases = np.argwhere(assez)
    if portes_xy:
        portes = np.array([carte.case(q) for q in portes_xy], float)
        proches = np.min(np.linalg.norm(cases[:, None, :] - portes[None, :, :], axis=2), 1)
        i = cases[int(np.argmin(proches))]
    else:
        i = np.unravel_index(int(np.argmax(d)), d.shape)
    coeurs = [(int(i[0]), int(i[1]))]
    if grande:
        ii, jj = np.indices(d.shape)
        loin = ((ii - i[0]) ** 2 + (jj - i[1]) ** 2) * PAS_M ** 2 >= COEUR_ECART_M ** 2
        d2 = np.where(loin, d, 0.0)
        if d2.max() >= max(0.6, 0.6 * d.max()):
            j = np.unravel_index(int(np.argmax(d2)), d2.shape)
            coeurs.append((int(j[0]), int(j[1])))
    return coeurs


def _portes_de(logement: dict, piece_id: str, ouvertes: set) -> list:
    """Le milieu des portes ouvertes (et des portes-fenêtres intérieures) qui donnent dans la pièce."""
    sortie = []
    for o in logement.get("ouvertures", []):
        if o["type"] != "porte" or o["id"] not in ouvertes:
            continue
        cotes, a, d, _, _ = _cotes(logement, o)
        if any(c is not None and c["id"] == piece_id for c in cotes):
            m = a + d * (o["position"] + o["largeur"] / 2)
            sortie.append((float(m[0]), float(m[1])))
    return sortie


def _meilleur_cap(scene: rz.Scene2D, xy, aire: float, s: dict) -> float:
    """Le plus beau cadrage DEPUIS cet endroit (la note du réalisateur : part de la pièce vue, fenêtre, meubles, profondeur)."""
    from moteur.cinema.controle import MUR_NU_PART, mur_nu
    r = scene.rayons(tuple(xy))
    caps = [c for c in range(0, 360, 10) if mur_nu(r, float(c), scene) <= MUR_NU_PART]  # (22/12/2026) jamais un mur vide
    return float(max(caps or range(0, 360, 10), key=lambda c: rz._note_cadrage(r, float(c), aire, s)[0]))


def _vue_du_seuil(piece: dict, carte: Carte, atteignable: np.ndarray, voir: rz.Scene2D, vues: PiecesVues) -> dict | None:
    """D'où montrer une petite pièce sans y entrer : la case, la direction et la part de la pièce que montre l'image, autour de
    son entrée (porte ouverte, ou côté sans mur d'une cuisine ouverte). Quand la porte n'en montre pas assez (pièce en L, porte
    au milieu d'un long côté), le meilleur endroit DANS la pièce, choisi de la même façon. None : pas d'entrée atteignable."""
    masque = carte.masque_piece(piece)
    dedans, dehors = masque & atteignable, atteignable & ~masque
    limite = np.zeros_like(masque)
    for pas in ((0, 1), (0, -1), (1, 0), (-1, 0)):  # l'entrée : une case libre de la pièce qui touche une case libre d'à côté
        limite |= dedans & np.roll(dehors, pas, (0, 1))
    bord = np.argwhere(limite)
    if not len(bord):
        return None
    cases = np.argwhere(atteignable)
    cases = cases[(cases % 2 == 0).all(1)]  # une place tous les 10 cm suffit
    loin = np.sqrt(((cases[:, None, :] - bord[None, :, :]) ** 2).sum(2).min(1)) * PAS_M
    dans = masque[cases[:, 0], cases[:, 1]]
    a_la_porte = loin <= np.where(dans, SEUIL_DEDANS_M, SEUIL_DEHORS_M)
    vue = _meilleure_vue(piece, carte, voir, vues, cases[a_la_porte], loin[a_la_porte], dans[a_la_porte])
    if vue is None or vue["montree"] < SEUIL_MONTREE_MIN:
        dedans_vue = _meilleure_vue(piece, carte, voir, vues, cases[dans], loin[dans], dans[dans])
        if dedans_vue is not None and (vue is None or dedans_vue["note"] > vue["note"]):
            vue = dedans_vue
    return vue


def _meilleure_vue(piece: dict, carte: Carte, voir: rz.Scene2D, vues: PiecesVues, cases, loin, dans, marche=None) -> dict | None:
    """Parmi ces places (cases, distance à l'entrée, dans la pièce ou non), la place et la direction qui montrent le mieux la
    pièce : ce qu'on en voit, moins ce qui bouche l'image, et le moins loin possible dedans. `marche` : la direction du trajet à
    chaque place, dont le regard ne s'écarte pas trop (on montre la pièce sans s'arrêter)."""
    tous = np.arange(0, 360, 5.0)
    battants = {k for k, (m, _) in enumerate(voir.meubles) if str(m.get("id")).startswith("battant-")}
    meilleure = None
    for n, ((i, j), entree_m, dedans_ici) in enumerate(zip(cases, loin, dans)):
        caps = tous if marche is None else tous[np.abs(_ecart(marche[n], tous)) <= DECOUVERTE_DEG]
        xy = carte.xy((int(i), int(j)))
        r = voir.rayons(xy)
        sol = vues.sol_vu(piece["id"], r, xy, caps, demi=CHAMP_DEMI_DEG - 3)  # (3° de marge : rien d'utile au ras du bord)
        if not sol.any():
            continue
        objets = vues.objets_vus(piece["id"], r, xy, caps, demi=CHAMP_DEMI_DEG - 3)
        montree = part_montree(sol.mean(1), objets.mean(1) if objets.shape[1] else None)
        ecarts = np.abs((r["angles"][None, :] - caps[:, None] + 180) % 360 - 180)
        champ = ecarts <= CHAMP_DEMI_DEG
        bouche = ((rz.distance_vue(r) < SEUIL_PROCHE_M)[None, :] & champ).sum(1) / champ.sum(1)
        centre = np.where(ecarts <= 15.0, rz.distance_vue(r)[None, :], np.inf).min(1)
        jour = ((r["genre"] == 1)[None, :] & (ecarts <= 40.0)).any(1)  # une fenêtre au fond : la lumière qui fait l'image
        porte = (np.array([bool(q & battants) for q in r["meubles"]])[None, :] & champ).sum(1) / champ.sum(1)
        notes = (2.0 * montree - 1.2 * bouche - np.clip((1.2 - centre) / 0.6, 0, 1) + 0.15 * jour - BATTANT_POIDS * porte
                 - 0.3 * (entree_m if dedans_ici else 0.0))
        k = int(np.argmax(notes))
        if meilleure is None or notes[k] > meilleure["note"]:
            meilleure = {"case": (int(i), int(j)), "xy": xy, "cap": float(caps[k]), "note": float(notes[k]),
                         "montree": float(montree[k]), "bouche": float(bouche[k])}
    return meilleure


def _devant_la_fenetre(logement: dict, piece: dict, carte: Carte, libre: np.ndarray, voir: rz.Scene2D, vide=None) -> dict | None:
    """D'où la vue par la plus grande fenêtre de la pièce remplit l'image : bien en face, la vitre visible, sans rien devant.
    `vide` (vide_dehors.regard_sans_vide) : là où l'image cadrerait trop de ce que les photos ne montrent pas (le pied de l'immeuble
    d'en face), on se pose un peu plus loin ; et jamais devant une vue qui n'existe pas."""
    mieux = None
    for o in logement.get("ouvertures", []):
        if o["type"] not in ("fenetre", "porte_fenetre"):
            continue
        (gauche, droite), a, d, n, m = _cotes(logement, o)
        if not (gauche is None) ^ (droite is None) or (gauche or droite)["id"] != piece["id"]:
            continue  # une fenêtre de cette pièce, qui donne dehors
        dedans = n if gauche is not None else -n
        vitre = a + d * (o["position"] + o["largeur"] / 2)
        surface = float(o["largeur"]) * float(o.get("hauteur") or 1.2)
        if mieux is not None and surface <= mieux["surface"] + 1e-6:
            continue
        places = []
        for recul in DEVANT_FENETRE_M:
            if o["largeur"] < FIN_FENETRE_PART * 2 * recul * math.tan(math.radians(CHAMP_DEMI_DEG)):
                continue
            p = vitre + dedans * (m["epaisseur"] / 2 + recul)
            case = carte.case(p)
            if not (0 <= case[0] < libre.shape[0] and 0 <= case[1] < libre.shape[1] and libre[case]):
                continue
            cap = _cap((0.0, 0.0), -dedans)
            r = voir.rayons(tuple(p))
            devant = np.abs((r["angles"] - cap + 180) % 360 - 180) <= math.degrees(math.atan(0.4 * o["largeur"] / recul))
            if (r["genre"][devant] == 1).mean() < 0.8:
                continue  # un meuble haut ou un mur devant la vitre
            manque = 0.0 if vide is None else float(vide(p, cap))
            if manque < 1.0:
                places.append((max(manque, FENETRE_VIDE_TOLERE), len(places), case, cap))
        if places:
            _, _, case, cap = min(places)
            mieux = {"case": case, "cap": cap, "surface": surface, "fenetre": o["id"]}
    return mieux


def _decouverte(piece: dict, carte: Carte, voir: rz.Scene2D, vues: PiecesVues, route: list) -> dict | None:
    """Sur ce trajet vers la fenêtre, d'où et dans quelle direction la pièce se découvre le mieux, sans s'arrêter ni reculer.
    None : le trajet dans la pièce est trop court pour la montrer en marchant."""
    masque = carte.masque_piece(piece)
    dedans = [k for k, c in enumerate(route) if masque[c]]
    if len(dedans) * PAS_M < FIN_TRAJET_MIN_M:
        return None
    parcouru = np.concatenate([[0.0], np.cumsum([math.dist(carte.xy(a), carte.xy(b)) for a, b in zip(route, route[1:])])])
    ks = [k for k in dedans[::2] if parcouru[k] - parcouru[dedans[0]] <= DECOUVERTE_M]
    ks = [k for k in ks if _direction(carte, route, k, +1, True) is not None]
    if not ks:
        return None
    return _meilleure_vue(piece, carte, voir, vues, [route[k] for k in ks], [float(parcouru[k] - parcouru[dedans[0]]) for k in ks],
                          [True] * len(ks), [_direction(carte, route, k, +1, True) for k in ks])


def _cap(a, b) -> float:
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def _ecart(a, b) -> float:
    return (b - a + 180) % 360 - 180


def _direction(carte: Carte, chemin: list, i: int, sens: int, ou_moins: bool = False) -> float | None:
    """D'où l'on arrive (sens -1) ou vers où l'on repart (sens +1) à la case i du chemin, sur DIRECTION_M de chemin (`ou_moins` :
    sur ce qu'il y a, quand le film commence ou finit plus près que ça)."""
    pas = max(1, int(DIRECTION_M / PAS_M))
    j = i + sens * pas
    if ou_moins:
        j = min(max(j, 0), len(chemin) - 1)
    if j < 0 or j >= len(chemin):
        return None
    a, b = carte.xy(chemin[min(i, j)]), carte.xy(chemin[max(i, j)])
    return _cap(a, b) if math.dist(a, b) > 0.05 else None


def _arrets(carte: Carte, chemin: list, arrivees: list, a_montrer: dict, seuils: dict, demi_tour_deg: float) -> list[dict]:
    """Où la caméra s'arrête et pivote : à la porte de chaque petite pièce, et au cœur de chaque pièce d'où le chemin repart à plus
    de `demi_tour_deg` de là où il arrivait. `arrivees` : (rang dans le chemin, pièce, cap du plus beau cadrage) de chaque cœur."""
    pivots = []
    for n, (i, ident, cap) in enumerate(arrivees):
        au_seuil = ident in seuils
        arrive, repart = _direction(carte, chemin, i, -1, au_seuil), _direction(carte, chemin, i, +1, au_seuil)
        # deux pièces montrées du même endroit (deux portes côte à côte) : un seul arrêt, qui regarde l'une puis l'autre
        if n and arrivees[n - 1][0] == i:
            arrive = arrivees[n - 1][2]
        suivante = arrivees[n + 1][2] if n + 1 < len(arrivees) and arrivees[n + 1][0] == i else None
        repart = repart if suivante is None else suivante
        if au_seuil:  # à la porte d'une petite pièce, on s'arrête toujours : c'est de là qu'on la montre
            arrive, repart = cap if arrive is None else arrive, cap if repart is None else repart
        elif arrive is None or repart is None or abs(_ecart(arrive, repart)) < demi_tour_deg:
            continue
        # le panoramique : de là où l'on arrive vers le plus beau cadrage, puis vers la sortie
        # le temps se partage selon les angles : tourner jusqu'au cadrage, s'y poser, puis tourner vers la sortie et repartir
        # aussitôt (avant : moitié-moitié, et la caméra attendait parfois 2 s face à la porte)
        aire = rz._aire(a_montrer[ident][0]["contour"])
        pause = min(PAUSE_MAX_S, PAUSE_CADRAGE_S + PAUSE_PAR_M2 * max(0.0, aire - 10.0)
                    + (PAUSE_PIECE_DE_VIE_S if rz._type(a_montrer[ident][0]) in PIECES_DE_VIE else 0.0))
        pause = PAUSE_SEUIL_S if au_seuil else pause
        vers_cadrage = abs(_ecart(arrive, cap)) / PANORAMIQUE_DEG_S + pause
        vers_sortie = abs(_ecart(cap, repart)) / SORTIE_DEG_S
        sortie = SORTIE_EN_VOL * vers_sortie
        if au_seuil:
            sortie = max(0.0, abs(_ecart(cap, repart)) - SEUIL_DEPART_DEG) / SORTIE_DEG_S
        sortie = sortie if suivante is None else 0.0  # (se tourner vers la suivante est compté dans son propre cadrage)
        duree = max(PANORAMIQUE_MIN_S, vers_cadrage + sortie)
        pivots.append({"xy": carte.xy(chemin[i]), "piece": ident, "cap": cap, "duree_s": round(duree, 2),
                       "part": round(vers_cadrage / duree, 3), "rang": i, "seuil": au_seuil})
    return pivots


def planifier(logement: dict, s: dict, vide=None, en_grand: bool | None = None) -> list[Plan]:
    """Les plans de vol candidats, du plus prometteur au moins prometteur (au plus CANDIDATS). `vide` : le coût de regarder ce que
    les photos ne montrent pas dehors (vide_dehors.regard_sans_vide), quand le logement a sa vraie vue. `en_grand` : les portes
    poussées contre le mur, ou d'équerre (navigation.portes_ouvertes)."""
    scene = rz.Scene2D(logement)
    pieces = [p for p in logement["pieces"] if rz._type(p) not in rz.SANS_INTERET and len(p.get("contour") or []) >= 3]
    a_voir = set(pieces_a_montrer(logement))  # (22/12/2026 : la cuisine d'app-004 vide, dont le meilleur cadrage ne prenait pas la
    vues = {}  # fenêtre, était oubliée ; le contrôleur, lui, la réclamait)
    for piece in pieces:
        v = rz.points_de_vue(scene, piece, 1, s)
        if v and (piece["id"] in a_voir or not rz.rien_a_montrer(v[0])):
            vues[piece["id"]] = v[0]
    portes = portes_ouvertes(logement, set(vues), en_grand=en_grand)
    carte = Carte(logement, portes, hauteur_camera=VOL_HAUTEUR_M)
    ouvertes = {p["id"] for p in portes}
    voir = rz.Scene2D({**logement, "ouvertures": [o for o in logement.get("ouvertures", [])
                                                  if o["type"] != "porte" or o["id"] in ouvertes],
                          "meubles": logement.get("meubles", []) + battants_vus(portes)}, portes_fermees=False)
    entree = next((p for p in pieces if rz._type(p) == "entree"), pieces[0])
    depart = depart_dans_l_entree(logement, carte, entree)
    atteignable = carte.zones == carte.zones[depart]
    a_montrer, seuils, ouvertes_sur = {}, {}, set()
    petites = [p for p in pieces if p["id"] in vues and rz._aire(p["contour"]) <= PETITE_PIECE_M2] if DEPUIS_LA_PORTE else []
    a_l_ecran = PiecesVues(logement, voir, list(vues))
    for piece in pieces:
        vue = vues.get(piece["id"])
        masque = carte.masque_piece(piece) & atteignable
        if vue is None or rz._type(piece) in CIRCULATION or not masque.any():
            continue
        if piece in petites:
            seuil = _vue_du_seuil(piece, carte, atteignable & carte.libre, voir, a_l_ecran)
            if seuil is not None:
                seuils[piece["id"]] = seuil
                a_montrer[piece["id"]] = (piece, vue, [seuil["case"]])
                continue
        dedans = _ouverte(carte, piece)
        coeurs = _coeurs(carte, masque, rz._aire(piece["contour"]) > GRANDE_PIECE_M2, _portes_de(logement, piece["id"], ouvertes), dedans)
        if coeurs:
            ouvertes_sur |= {piece["id"]} if dedans is not None else set()
            a_montrer[piece["id"]] = (piece, vue, coeurs)
    if not a_montrer:
        return []

    # la dernière pièce, quand elle a une fenêtre : devant laquelle finit le film
    fins = {i: _devant_la_fenetre(logement, a_montrer[i][0], carte, atteignable & carte.libre, voir, vide)
            for i in a_montrer if i not in seuils} if FIN_FENETRE else {}
    # le plus beau cadrage depuis chaque cœur ; dans une pièce ouverte sur sa voisine, celui qui montre CETTE pièce
    caps = {}
    for ident, (piece, _, cs) in a_montrer.items():
        for c in cs:
            la = _meilleure_vue(piece, carte, voir, a_l_ecran, [c], [0.0], [True]) if ident in ouvertes_sur else seuils.get(ident)
            caps[ident, c] = la["cap"] if la else _meilleur_cap(scene, carte.xy(c), rz._aire(piece["contour"]), s)
    # les distances (par le chemin) entre le départ et tous les cœurs : une fois pour toutes
    points = [depart] + [c for _, _, cs in a_montrer.values() for c in cs]
    distances = {p: distances_depuis(carte, p) for p in points}

    def longueur_piece(ident, arrivee):
        """Visiter une pièce en arrivant de `arrivee` : les cœurs dans le meilleur ordre ; renvoie (longueur, cœurs, sortie)."""
        cs = a_montrer[ident][2]
        meilleur = None
        for ordre in itertools.permutations(cs):
            total, ici = 0.0, arrivee
            for c in ordre:
                total += distances[ici].get(c, math.inf) * PAS_M
                ici = c
            if meilleur is None or total < meilleur[0]:
                meilleur = (total, list(ordre), ici)
        return meilleur

    notes_vue = {k: v[1]["note"] for k, v in a_montrer.items()}
    meilleure_vue = max(notes_vue.values())
    ecart_notes = max(1e-6, meilleure_vue - min(notes_vue.values()))
    ordres = []
    ids = list(a_montrer)
    tous = itertools.permutations(ids) if math.factorial(len(ids)) <= ORDRES_MAX else [tuple(ids)]
    for ordre in tous:
        total, ici = 0.0, depart
        for ident in ordre:
            longueur, _, ici = longueur_piece(ident, ici)
            total += longueur
        # une estimation du film : le chemin à la vitesse de croisière (un peu moins), plus un panoramique par pièce en
        # cul-de-sac (on ne le sait vraiment qu'une fois le chemin tracé : on compte toutes les pièces sauf la dernière, au pire)
        estimation = total / (0.8 * VOL_VITESSE) + PANORAMIQUE_MIN_S * (len(ordre) - 1)
        fin = CONCLUSION_POIDS_S * (meilleure_vue - notes_vue[ordre[-1]]) / ecart_notes
        ordres.append((estimation + fin, estimation, ordre))
    ordres.sort(key=lambda o: o[0])

    plans = []
    for _, estimation, ordre in ordres[:CANDIDATS]:
        chemin = [depart]
        etapes = [{"genre": "depart", "piece": entree["id"], "xy": carte.xy(depart)}]
        arrivees = []  # (indice dans le chemin, pièce, cap) des cœurs
        ici = depart
        fin = None
        for ident in ordre:
            if ident == ordre[-1] and fins.get(ident) is not None:
                route = carte.chemin(chemin[-1], fins[ident]["case"])
                vue = _decouverte(a_montrer[ident][0], carte, voir, a_l_ecran, route)
                if vue is not None:
                    fin = fins[ident]
                    chemin += route[1:]
                    etapes.append({"genre": "point_de_vue", "piece": ident, "xy": vue["xy"], "cap": vue["cap"]})
                    etapes.append({"genre": "conclusion", "piece": ident, "xy": carte.xy(fin["case"]), "cap": fin["cap"],
                                   "fenetre": fin["fenetre"]})
                    break
            for n, c in enumerate(longueur_piece(ident, ici)[1]):
                chemin += carte.chemin(chemin[-1], c)[1:]
                ici = c
                cap = caps[ident, c]
                etapes.append({"genre": "point_de_vue" if n == 0 else "coeur", "piece": ident, "xy": carte.xy(c), "cap": cap}
                              | ({"seuil": True} if ident in seuils else {}))
                arrivees.append((len(chemin) - 1, ident, cap))
        if fin is None:
            etapes[-1]["genre"] = "conclusion"
            arrivees.pop()
        pivots = _arrets(carte, chemin, arrivees, a_montrer, seuils, DEMI_TOUR_DEG)
        variantes = [pivots]
        en_plus = _arrets(carte, chemin, arrivees, a_montrer, seuils, VIRAGE_DEG)
        if len(en_plus) > len(pivots):
            variantes.append(en_plus)
        if PORTES_DROITES:
            chemin = redresser_aux_portes(chemin, carte, logement, portes, [e["xy"] for e in etapes])
            variantes = [[pv | {"rang": None} for pv in q] for q in variantes]  # (le chemin a changé : chaque arrêt retrouvé par sa place)
        plans += [Plan(scene=scene, voir=voir, carte=carte, portes=portes, etapes=etapes, chemin=chemin, ordre=list(ordre),
                       pivots=q, fin_cap=etapes[-1]["cap"], estimation_s=round(estimation, 1)) for q in variantes]
    return plans
