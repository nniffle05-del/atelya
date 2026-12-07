"""LE SENS DES PORTES D'APRÈS LES PHOTOS (7/12/2026).

Pourquoi : le plan lu ne dit pas de quel côté s'ouvre chaque porte. La maquette l'ouvrait donc « vers la plus petite pièce,
gonds au début du mur » (moteur/cinema/navigation.py), ou dans le dos de l'appareil quand la photo est prise sur le seuil. Or
les photos montrent souvent le battant ouvert (salle d'eau et cuisine d'app-002 : il occupe tout un bord de l'image) : la
lecture des photos le donne comme « porte », avec son rectangle, et la maquette ne l'avait pas (note d'ensemble : « absent »,
7 portes sur 23 lues le 7/12).

Comment : pour chaque « porte » lue sur une photo, on essaie les portes du logement que l'appareil peut voir et, pour
chacune, la porte FERMÉE et ses QUATRE battants possibles (gonds au début ou à la fin, ouvert à angle droit d'un côté ou de
l'autre du mur). Chaque cas est projeté dans la photo par l'appareil placé, comme le fait le juge. Le cas dont le rectangle
recouvre le mieux celui de la lecture l'emporte ; si c'est un battant ouvert, assez recouvrant et nettement meilleur que
toute porte fermée, c'est une voix pour ce sens. Les voix de toutes les photos s'additionnent ; le sens gagnant est écrit
sur la porte (`sens` : charniere, ouvre_vers), que suivent la maquette (portes ouvertes de chaque vue), le juge et le film.
Une porte dont le sens est déjà dit (écran de vérification) n'est pas touchée.
"""
from __future__ import annotations

import copy

import numpy as np

from moteur import fidelite_photos as fp
from moteur.camera_photo import camera_depuis_dict
from moteur.cinema import navigation

RECOUVREMENT_MIN = 0.30  # part commune (sur la réunion) du rectangle lu et du battant projeté, pour compter comme une voix
AVANCE = 0.10  # … et le battant ouvert recouvre mieux que la meilleure porte FERMÉE, d'au moins cela
HAUTEUR_PORTE = 2.04


def _points(depart, bout, haut: float) -> np.ndarray:
    """Les points d'un rectangle debout, du point `depart` au point `bout` (vus de dessus), du sol à `haut`."""
    depart, bout = np.asarray(depart, float), np.asarray(bout, float)
    return np.array([(*(depart + (bout - depart) * s), z) for s in np.linspace(0.0, 1.0, 7) for z in np.linspace(0.0, haut, 7)])


def cas_d_une_porte(logement: dict, o: dict) -> list[dict]:
    """La porte fermée et ses quatre battants ouverts : {gauche, au_debut (None, None = fermée), points, centre}."""
    (gauche_p, droite_p), a, d, n_gauche, _ = navigation._cotes(logement, o)
    haut = float(o.get("hauteur") or HAUTEUR_PORTE)
    p0, p1 = a + d * float(o["position"]), a + d * (float(o["position"]) + float(o["largeur"]))
    sortie = [{"gauche": None, "au_debut": None, "points": _points(p0, p1, haut), "centre": (p0 + p1) / 2}]
    for gauche in (True, False):
        for au_debut in (True, False):
            b = navigation._battant(o, a, d, n_gauche, gauche, au_debut, "")
            gond = np.asarray(b["gond"], float)
            bout = gond + (n_gauche if gauche else -n_gauche) * float(o["largeur"])
            sortie.append({"gauche": gauche, "au_debut": au_debut, "points": _points(gond, bout, haut), "centre": (gond + bout) / 2})
    return sortie


def lire(logement: dict, fiche: dict, objets: dict[str, list[dict]]) -> list[dict]:
    """Les voix : une par « porte » lue sur une photo et reconnue comme le battant OUVERT d'une porte du logement.
    {photo, numero, porte, gauche, au_debut, recouvrement, fermee (le meilleur recouvrement d'une porte fermée)}."""
    portes = [o for o in logement.get("ouvertures", []) if o.get("type") == "porte"]
    murs = fp._murs_et_trous(logement)
    cas = {o["id"]: cas_d_une_porte(logement, o) for o in portes}
    voix = []
    for nom, liste in sorted(objets.items()):
        c = (fiche.get("cameras") or {}).get(nom)
        lues = [x for x in liste if x.get("sorte") == "porte" and x.get("boite")]
        if c is None or not lues:
            continue
        cam, largeur, hauteur = camera_depuis_dict(c["camera"]), int(c["largeur"]), int(c["hauteur"])
        vus = []  # (porte, cas, rectangle dans la photo) de tout ce que l'appareil peut voir
        for o in portes:
            for k in cas[o["id"]]:
                if fp.cache_par_un_mur(cam[:2], k["centre"], murs, sauf=o["mur"]):
                    continue
                boite = fp.rectangle_dans_la_photo(k["points"], cam, largeur, hauteur)
                if boite is not None:
                    vus.append((o, k, boite))
        for x in lues:
            notes = [(fp.recouvrement(x["boite"], boite), o, k) for o, k, boite in vus]
            fermee = max((r for r, _, k in notes if k["gauche"] is None), default=0.0)
            ouverts = [(r, o, k) for r, o, k in notes if k["gauche"] is not None]
            if not ouverts:
                continue
            r, o, k = max(ouverts, key=lambda t: t[0])
            if r >= RECOUVREMENT_MIN and r >= fermee + AVANCE:
                voix.append({"photo": nom, "numero": x.get("numero"), "porte": o["id"], "gauche": k["gauche"], "au_debut": k["au_debut"],
                             "recouvrement": round(r, 3), "fermee": round(fermee, 3)})
    return voix


def appliquer(logement: dict, voix: list[dict], journal=None) -> tuple[dict, list[dict]]:
    """Écrit sur chaque porte le sens qui a le plus de voix (somme des recouvrements). Rend (logement, changements)."""
    logement = copy.deepcopy(logement)
    changements = []
    for o in logement.get("ouvertures", []):
        siennes = [v for v in voix if v["porte"] == o["id"]]
        if not siennes or o.get("type") != "porte":
            continue
        poids: dict[tuple, float] = {}
        for v in siennes:
            poids[(v["gauche"], v["au_debut"])] = poids.get((v["gauche"], v["au_debut"]), 0.0) + v["recouvrement"]
        (gauche, au_debut), _ = max(poids.items(), key=lambda t: t[1])
        sens = {"charniere": "debut" if au_debut else "fin", "ouvre_vers": "gauche" if gauche else "droite"}
        photos = sorted({v["photo"] for v in siennes if (v["gauche"], v["au_debut"]) == (gauche, au_debut)})
        if o.get("sens"):
            if journal and dict(o["sens"]) != sens:
                journal(f"{o['id']} : sens déjà dit ({o['sens']}), les photos ({', '.join(photos)}) diraient {sens} : rien changé")
            continue
        o["sens"] = sens
        changements.append({"porte": o["id"], "sens": sens, "photos": photos})
        if journal:
            journal(f"{o['id']} : gonds au {'début' if au_debut else 'bout'} de la porte, battant ouvert vers la {sens['ouvre_vers']} "
                    f"du mur (vu ouvert sur {', '.join(photos)})")
    return logement, changements
