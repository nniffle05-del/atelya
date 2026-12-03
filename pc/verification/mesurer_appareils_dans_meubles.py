"""L'APPAREIL DANS UN MEUBLE (26/11/2026) : depuis la place de chaque photo, l'appareil du film tombe-t-il dans un meuble ?

Pour chaque photo d'une fiche d'appareils (`cameras-photos*.json`) et la maquette meublée du logement (`logement-meuble.json`) :
  - DEDANS : l'appareil (x, y, z) est-il à l'intérieur de la boîte d'un objet (meuble, équipement) ou d'un mur ?
  - PROCHE : la boîte la plus proche de l'appareil (distance en m) ;
  - BOUCHÉ : part de l'image dont le premier objet touché par le regard est à moins de BOUCHE m (rayons lancés sur une grille
    de l'image ; les trous des portes et des fenêtres ne bouchent pas) — c'est ce qui rend une vue noire ou faite de
    l'intérieur d'un caisson.
Boîtes = celles du contrôle des collisions (`moteur/collisions.py`) : rectangle tourné vu de dessus, du bas au haut de l'objet.
Les objets plats (tapis) et les rideaux ne comptent pas.

    python pc/verification/mesurer_appareils_dans_meubles.py <sortie.json> <logement>=<logement-meuble.json>:<fiche>[,<fiche>…] …
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from moteur import collisions  # noqa: E402
from moteur.camera_photo import axes  # noqa: E402

from moteur.appareil_libre import BOUCHE, GRILLE, boites, dans_un_trou, dedans, distance, premier_choc  # noqa: E402,F401


def mesurer_photo(cam: dict, larg: int, haut: int, bs: list[dict]) -> dict:
    p = np.array([cam["x"], cam["y"], cam["z"]], float)
    vue, droite, hautv = axes(float(cam["cap"]), float(cam.get("tangage", 0.0)))
    f, u0, v0 = float(cam["f"]), float(cam.get("u0", larg / 2)), float(cam.get("v0", haut / 2))
    dans = [b["quoi"] for b in bs if dedans(p, b)]
    proches = sorted(((distance(p, b), b["quoi"]) for b in bs if b["sorte"] == "objet"), key=lambda t: t[0])[:2]
    mur = min((distance(p, b) for b in bs if b["sorte"] == "mur"), default=math.inf)
    bouche, par_objet, n = 0, {}, 0
    for i in range(GRILLE[0]):
        for j in range(GRILLE[1]):
            u, w = (i + 0.5) * larg / GRILLE[0], (j + 0.5) * haut / GRILLE[1]
            v = vue + (u - u0) / f * droite - (w - v0) / f * hautv
            v = v / np.linalg.norm(v)
            n += 1
            mieux = None
            for b in bs:
                t = premier_choc(p, v, b)
                if t is None or t > BOUCHE:
                    continue
                if b["sorte"] == "mur" and dans_un_trou(b, p + v * max(t, 0.0) + v * 0.01):
                    continue
                if mieux is None or t < mieux[0]:
                    mieux = (t, b["quoi"])
            if mieux is not None:
                bouche += 1
                par_objet[mieux[1]] = par_objet.get(mieux[1], 0) + 1
    return {"dedans": dans, "proche": [[round(d, 3), q] for d, q in proches], "mur_m": round(mur, 3),
            "bouche": round(bouche / n, 3), "bouche_par": {k: round(c / n, 3) for k, c in sorted(par_objet.items(), key=lambda t: -t[1])}}


def main(argv: list[str]) -> None:
    sortie, cas = Path(argv[0]), argv[1:]
    tout = {}
    for c in cas:
        nom, reste = c.split("=", 1)
        logf, fiches = reste.split(":", 1)
        logement = json.loads(Path(logf).read_text(encoding="utf-8"))
        bs = boites(logement)
        pieces = {p["id"]: p for p in logement.get("pieces", [])}
        for fiche in fiches.split(","):
            fd = json.loads(Path(fiche).read_text(encoding="utf-8"))
            cle = f"{nom} | {Path(fiche).parent.name}/{Path(fiche).name}"
            tout[cle] = {}
            for photo, e in sorted(fd.get("cameras", {}).items()):
                cam = e.get("camera") or e
                if "x" not in cam:
                    continue
                r = mesurer_photo(cam, int(e.get("largeur", 1206)), int(e.get("hauteur", 800)), bs)
                r["piece"] = e.get("piece")
                r["z"] = round(float(cam["z"]), 2)
                tout[cle][photo] = r
                drapeau = "DEDANS " + ",".join(r["dedans"]) if r["dedans"] else ""
                if r["bouche"] >= 0.05 or drapeau:
                    print(f"{cle:70s} {photo}  piece={r['piece']}  z={r['z']}  bouché {r['bouche']:.0%}  {drapeau}  "
                          f"proche={r['proche'][:1]}  par={list(r['bouche_par'].items())[:3]}")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(tout, ensure_ascii=False, indent=1), encoding="utf-8")
    n = sum(len(v) for v in tout.values())
    k = sum(1 for v in tout.values() for r in v.values() if r["dedans"] or r["bouche"] >= 0.05)
    print(f"{k} vues touchées sur {n} (dedans, ou ≥ 5 % de l'image bouchée à moins de {BOUCHE} m)")


if __name__ == "__main__":
    main(sys.argv[1:])
