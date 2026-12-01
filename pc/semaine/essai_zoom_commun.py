r"""ESSAI (1/12/2026) : CALER EN DEUX TEMPS — un premier calage comme en service, puis un second au ZOOM COMMUN du logement.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\essai_zoom_commun.py <logement.json> <dossier des photos> <relevé à la main> [--sortie <dossier>]

Pourquoi (mesuré par pc\semaine\mesurer_zooms.py) : sur app-001 le zoom de chaque photo est faux de 9 % (médiane) après
affinage, alors que la MÉDIANE des zooms affinés n'est fausse que de 4 % ; un zoom trop serré recule l'appareil et resserre le
champ. Ici : (1) calage de service ; (2) zoom commun = médiane des zooms des photos dont l'affinage a réussi (toutes, s'il y en
a moins de trois) ; (3) second calage avec ce zoom imposé à toutes les photos. Les deux sont comparés au relevé fait à la main :
écart de place, de cap, de zoom, photo par photo ; photos « sûres ». Rien n'est écrit dans une chaîne.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "habillage"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import caler_photos_seul as cps  # noqa: E402
from moteur import caler_photos as cp  # noqa: E402


def zoom_commun(resultat: dict) -> tuple[float | None, int]:
    """La médiane des zooms (en part de la largeur) des photos dont l'affinage a réussi ; (None, 0) sans photo."""
    tous, reussis = [], []
    for d in resultat["cameras"].values():
        z = float(d["camera"]["f"]) / float(d["largeur"])
        tous.append(z)
        if (d.get("affine") or {}).get("comment", "depart") != "depart":
            reussis.append(z)
    choisis = reussis if len(reussis) >= 3 else tous
    return (float(np.median(choisis)) if choisis else None), len(reussis)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logement", type=Path)
    ap.add_argument("photos", type=Path)
    ap.add_argument("releve", type=Path)
    ap.add_argument("--sortie", type=Path)
    a = ap.parse_args()
    logement = json.loads(a.logement.read_text(encoding="utf-8"))
    photos, modele = cps.lire_photos(a.photos)
    pieces, confirmees, endroits = cps.lire_pieces(a.photos / cps.PIECES_DES_PHOTOS, photos)
    vrai = json.loads(a.releve.read_text(encoding="utf-8"))["cameras"]
    outils = cp.Outils() if hasattr(cp, "Outils") else None
    muet = lambda *_: None  # noqa: E731
    r1 = cp.caler(logement, photos, outils=outils, journal=muet, pieces_donnees=pieces, confirmees=confirmees, endroits_donnes=endroits)
    z, n = zoom_commun(r1)
    print(f"premier calage : {len(r1['cameras'])} photos placées ; zoom commun {z:.3f} × la largeur (médiane de {n} affinages réussis)", flush=True)
    r2 = cp.caler(logement, photos, outils=outils, journal=muet, pieces_donnees=pieces, confirmees=confirmees, endroits_donnes=endroits, zoom_impose=z)

    def ecarts(r, nom):
        d = r["cameras"].get(nom)
        if d is None or nom not in vrai:
            return None
        c, v = d["camera"], vrai[nom]["camera"]
        return (math.hypot(c["x"] - v["x"], c["y"] - v["y"]), abs((c["cap"] - v["cap"] + 180) % 360 - 180),
                100 * (c["f"] / d["largeur"] / (v["f"] / float(vrai[nom].get("largeur") or d["largeur"])) - 1), d.get("sure", True), (d.get("affine") or {}).get("comment"))

    l1, l2 = [], []
    for nom in sorted(vrai):
        e1, e2 = ecarts(r1, nom), ecarts(r2, nom)
        if e1 is None or e2 is None:
            print(f"  {nom} : absente d'un des deux calages ({'1' if e1 is None else ''}{'2' if e2 is None else ''})")
            continue
        l1.append(e1); l2.append(e2)
        print(f"  {nom} : service {e1[0]:.2f} m, {e1[1]:.0f}°, zoom {e1[2]:+.0f} % ({e1[4]}{'' if e1[3] else ', pas sûre'}) | deux temps {e2[0]:.2f} m, {e2[1]:.0f}°, zoom {e2[2]:+.0f} % "
              f"({e2[4]}{'' if e2[3] else ', pas sûre'})  {'MIEUX' if e2[0] < e1[0] - 0.1 else ('moins bien' if e2[0] > e1[0] + 0.1 else '')}")
    if l1:
        m = lambda l, k: float(np.median([x[k] for x in l]))  # noqa: E731
        print(f"place : médiane {m(l1, 0):.2f} -> {m(l2, 0):.2f} m ; au pire {max(x[0] for x in l1):.2f} -> {max(x[0] for x in l2):.2f} m ; à moins de 0,5 m : "
              f"{sum(x[0] < 0.5 for x in l1)} -> {sum(x[0] < 0.5 for x in l2)} sur {len(l1)} ; cap médian {m(l1, 1):.1f} -> {m(l2, 1):.1f}° ; "
              f"zoom (écart médian) {float(np.median([abs(x[2]) for x in l1])):.0f} -> {float(np.median([abs(x[2]) for x in l2])):.0f} % ; "
              f"sûres {sum(1 for d in r1['cameras'].values() if d.get('sure', True))} -> {sum(1 for d in r2['cameras'].values() if d.get('sure', True))}")
    if a.sortie:
        a.sortie.mkdir(parents=True, exist_ok=True)
        for nom, r in (("service", r1), ("deux-temps", r2)):
            (a.sortie / f"{nom}.json").write_text(json.dumps(cps.fiche(r, a.photos, modele), ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
