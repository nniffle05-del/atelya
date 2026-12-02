r"""LA COULEUR DE CHAQUE SOL RÉGLÉE D'APRÈS LE FILM (2/12/2026, semaine en autonomie).

Pourquoi : la couleur d'un sol est tirée de la photo (moteur/teinte_photo.py), puis rendue par Unreal sous SA lumière ; le film
s'éloigne alors de la photo, et pas toujours dans le même sens (mesuré sur les 5 logements, juge de la lumière du film jour8 :
parquets d'app-004, d'app-005 et de la maison 8 à 12 points trop sombres et trop jaunes, celui d'app-001 pas assez rouge ; la salle
à manger de la maison renvoyait deux fois moins que sur la photo, et sa lumière chaude teintait tout le reste : la commode rouge
sortait corail). C'est l'étape « la couleur de chaque sol depuis l'appareil de SA photo », prévue le 18/11 et jamais faite.

Comment : après un film, le juge de la lumière (moteur/juge_lumiere.py) a mesuré, vue par vue, ce que le sol renvoie si le blanc
des murs vaut 1 (`sol_contre_mur`), sur la photo et sur l'image du film prise du même endroit — une mesure qui ne dépend pas de
l'exposition. Pour chaque pièce : la médiane, canal par canal, du rapport photo / film ; atténuée (puissance ATTENUATION : les
photos ensoleillées ont des taches de soleil que le film voilé n'a pas) et bornée (BORNES) ; puis multipliée à la teinte du sol
de cette pièce au film suivant. Un sol sans teinte en reçoit une ; une pièce sans vue mesurée ne change pas.
Fichier `calibrage-sols.json` rangé dans le dossier de la lecture des photos du logement : {pièce: {"facteur": [r, v, b], "vues": n}}.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

VERSION = "0.1.0"
ATTENUATION = 0.6  # on ne corrige que 60 % de l'écart (en multiplicatif) : la mesure de la photo est bruitée par le soleil
BORNES = (0.6, 1.8)  # jamais plus que ×1,8 ni moins que ×0,6 par canal
VUES_MIN = 1
FICHIER = "calibrage-sols.json"


def facteurs(mesures_du_juge: dict) -> dict[str, dict]:
    """{pièce: {"facteur": [r, v, b], "vues": n}} d'après les mesures d'UN logement du juge de la lumière ({photo: mesure})."""
    par_piece: dict[str, list] = {}
    for m in mesures_du_juge.values():
        try:
            p = np.asarray(m["photo"]["sol_contre_mur"]["rvb"], float)
            f = np.asarray(m["film"]["sol_contre_mur"]["rvb"], float)
        except (KeyError, TypeError):
            continue
        if m.get("piece") is None or np.any(f <= 1e-3) or np.any(p <= 1e-3):
            continue
        par_piece.setdefault(m["piece"], []).append(p / f)
    sortie = {}
    for piece, rapports in par_piece.items():
        if len(rapports) < VUES_MIN:
            continue
        r = np.median(np.array(rapports), axis=0) ** ATTENUATION
        sortie[piece] = {"facteur": [round(float(v), 3) for v in np.clip(r, *BORNES)], "vues": len(rapports)}
    return sortie


def cumuler(ancien: dict, nouveau: dict) -> dict:
    """Un second passage corrige la correction : les facteurs se multiplient (toujours bornés)."""
    sortie = dict(ancien)
    for piece, n in nouveau.items():
        if piece in sortie:
            f = np.clip(np.asarray(sortie[piece]["facteur"]) * np.asarray(n["facteur"]), *BORNES)
            sortie[piece] = {"facteur": [round(float(v), 3) for v in f], "vues": n["vues"]}
        else:
            sortie[piece] = n
    return sortie


def appliquer(logement: dict, calibrage: dict, journal=lambda *_: None) -> int:
    """Multiplie la teinte du sol (et de ses zones) de chaque pièce calibrée. Rend le nombre de sols changés."""
    n = 0
    for p in logement.get("pieces") or []:
        c = calibrage.get(p["id"])
        if not c:
            continue
        f = np.asarray(c["facteur"], float)
        for s in [p.get("sol")] + [z.get("sol") for z in p.get("zones_sol") or []]:
            if not s:
                continue
            t = np.asarray(s.get("teinte") or [1.0, 1.0, 1.0], float)
            s["teinte"] = [round(float(v), 3) for v in np.clip(t * f, 0.02, 4.0)]
            s["source"] = str(s.get("source") or "") + f" ; couleur réglée d'après le film ({c['vues']} vue(s), ×{c['facteur']})"
            n += 1
        journal(f"{p['id']} : teinte du sol ×{c['facteur']} ({c['vues']} vue(s))")
    return n


def lire(dossier: Path) -> dict:
    f = Path(dossier) / FICHIER
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
