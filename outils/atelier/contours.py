r"""LES CONTOURS DES MEUBLES RECONNUS, à montrer sur la photo dans l'atelier (choix de NT, 19/12/2026 : « Contours et clic d'abord »).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\contours.py <logement>     (appelé par preparer.py)

Les découpes existent déjà (SAM 2.1, moteur/masques.py) : elles sont seulement changées en lignes, une fois, et l'atelier n'a plus
qu'à les dessiner. Écrit <atelier>/<logement>/contours.json : {photo: [{numero, etat, lignes: [[[x, y]…]…], teinte}]}, en points
de la photo. `etat` dit la vérité sur le contour :
  « net » ; « incomplet » (en plusieurs morceaux, ou caché par un objet posé devant) ; « rectangle » (contour non lu).
Le même meuble vu sur plusieurs photos garde la même teinte.

La partie du bas (sans OpenCV) sert aussi au panneau : quel meuble est sous la souris ?
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
MORCEAU_MIN = 0.02  # un morceau plus petit que 2 % du meuble est une poussière du découpeur : ni dessiné, ni compté


def lignes_du_masque(masque) -> list[list[list[float]]]:
    """Le tour de chaque morceau du masque, simplifié à un point près, le plus grand d'abord."""
    import cv2

    m = (np.asarray(masque) > 0).astype(np.uint8)
    tours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    tours = sorted(((cv2.contourArea(t), t) for t in tours), key=lambda x: -x[0])
    total = sum(a for a, _t in tours)
    sortie = []
    for a, t in tours:
        if a < max(20.0, MORCEAU_MIN * total):
            continue
        ligne = cv2.approxPolyDP(t, 1.0, True)[:, 0]
        if len(ligne) >= 3:
            sortie.append([[float(x), float(y)] for x, y in ligne])
    return sortie


def contour(o: dict, masque) -> dict:
    """La fiche du contour d'un meuble (o : son objet dans objets-des-photos.json)."""
    lignes = lignes_du_masque(masque) if masque is not None else []
    if not lignes:
        x0, y0, x1, y1 = (float(v) for v in o["boite"])
        return {"numero": o.get("numero"), "etat": "rectangle", "lignes": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]]]}
    return {"numero": o.get("numero"), "etat": "incomplet" if len(lignes) > 1 or o.get("cache_par") else "net", "lignes": lignes}


def teintes(objets: dict) -> dict:
    """{(photo, numéro): teinte de 0 à 1} : une par vrai meuble, bien écartées les unes des autres."""
    groupes, sortie = {}, {}
    for photo, liste in objets.items():
        for o in liste:
            if o.get("categorie"):
                cle = tuple((o.get("vues") or [[photo, o.get("numero")]])[0])
                sortie[(photo, o.get("numero"))] = (groupes.setdefault(cle, len(groupes)) * 0.61803) % 1.0
    return sortie


def main() -> int:
    sys.path[:0] = [str(RACINE), str(RACINE / "outils" / "lecture_photos"), str(Path(__file__).resolve().parent)]
    import fabriquer as fab
    from poser_photos_lues import joindre_les_decoupes, objets_des_photos

    L = sys.argv[1]
    ici = fab.ATELIER / L
    atelier = json.loads((ici / "atelier.json").read_text(encoding="utf-8"))
    objets = json.loads((ici / "objets-des-photos.json").read_text(encoding="utf-8"))
    d = RACINE.parent / "atelya" / "b2" / "semaine" / atelier["essai"] / L
    lus = objets_des_photos(json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8")), fab.LECTURES / L)
    joindre_les_decoupes(lus, fab.LECTURES / L)
    couleurs, sortie, compte = teintes(objets), {}, {}
    for photo, liste in objets.items():
        sortie[photo] = []
        for o in liste:
            if not o.get("categorie"):
                continue
            masque = next((x.get("masque") for x in lus.get(photo, []) if x.get("numero") == o.get("numero")), None)
            c = {**contour(o, masque), "teinte": round(couleurs[(photo, o.get("numero"))], 4)}
            compte[c["etat"]] = compte.get(c["etat"], 0) + 1
            sortie[photo].append(c)
    (ici / "contours.json").write_text(json.dumps(sortie, separators=(",", ":")), encoding="utf-8")
    print(f"{L} : contours {', '.join(f'{n} {e}(s)' for e, n in compte.items())} → {ici / 'contours.json'}")
    return 0


# ------------------------------------------------------------------------------------------ sous la souris (sans OpenCV)

def aire(ligne) -> float:
    p = np.asarray(ligne, float)
    x, y = p[:, 0], p[:, 1]
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


def dedans(ligne, u: float, v: float) -> bool:
    p = np.asarray(ligne, float)
    q = np.roll(p, -1, 0)
    coupe = (p[:, 1] > v) != (q[:, 1] > v)
    if not coupe.any():
        return False
    a, b = p[coupe], q[coupe]
    return bool(np.count_nonzero(u < a[:, 0] + (v - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])) % 2)


def sous_le_point(contours: list[dict], u: float, v: float) -> list[dict]:
    """Les meubles dont le contour contient ce point de la photo, le plus petit d'abord ; un simple rectangle passe après eux."""
    touches = [c for c in contours if any(dedans(l, u, v) for l in c["lignes"])]
    return sorted(touches, key=lambda c: (c["etat"] == "rectangle", sum(aire(l) for l in c["lignes"])))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
