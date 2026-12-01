r"""MESURE (1/12/2026) : le ZOOM de chaque photo vu par Atelya (calage, puis affinage) contre le zoom du relevé à la main.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\mesurer_zooms.py <logement>=<fiche d'Atelya>=<relevé à la main> […]

Pourquoi : sur le séjour d'app-001 les appareils sont à 1-3 m de leur place et leurs zooms sont trop serrés. Question posée
avant d'écrire quoi que ce soit : (1) de combien le zoom d'Atelya est-il faux, photo par photo, avant et après l'affinage ?
(2) les photos d'un même logement ont-elles en vrai le MÊME zoom (même photographe, même objectif) ? (3) un zoom commun au
logement, tiré des photos d'Atelya elles-mêmes (médiane), serait-il plus juste que le zoom de chaque photo ?
Les zooms sont rapportés à la LARGEUR de la photo (zoom / largeur) pour comparer des photos de tailles différentes.
Ne change rien.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    tout = []
    for demande in sys.argv[1:]:
        cas, fiche_f, releve_f = demande.split("=")
        a = json.loads(Path(fiche_f).read_text(encoding="utf-8"))["cameras"]
        v = json.loads(Path(releve_f).read_text(encoding="utf-8"))["cameras"]
        lignes = []
        for n in sorted(a):
            if n not in v:
                continue
            w = float(a[n].get("largeur") or 1206)
            vrai = float(v[n]["camera"]["f"]) / float(v[n].get("largeur") or w)
            apres = float(a[n]["camera"]["f"]) / w
            avant = float(((a[n].get("affine") or {}).get("avant") or a[n]["camera"])["f"]) / w
            c, cv_ = a[n]["camera"], v[n]["camera"]
            lignes.append({"photo": n, "vrai": vrai, "avant": avant, "apres": apres, "comment": (a[n].get("affine") or {}).get("comment"),
                           "ecart_m": math.hypot(c["x"] - cv_["x"], c["y"] - cv_["y"]), "qualite": v[n].get("qualite", "")})
        if not lignes:
            continue
        vrais = np.array([x["vrai"] for x in lignes])
        commun_avant, commun_apres = float(np.median([x["avant"] for x in lignes])), float(np.median([x["apres"] for x in lignes]))
        reussis = [x["apres"] for x in lignes if x["comment"] and x["comment"] != "depart"]
        commun_reussis = float(np.median(reussis)) if reussis else commun_apres
        print(f"== {cas} : {len(lignes)} photos ; zoom VRAI (part de la largeur) médian {np.median(vrais):.3f}, de {vrais.min():.3f} à {vrais.max():.3f} "
              f"(écart-type {vrais.std():.3f})")
        for x in lignes:
            print(f"   {x['photo']} vrai {x['vrai']:.3f} | calage {x['avant']:.3f} ({100 * (x['avant'] / x['vrai'] - 1):+.0f} %) | après affinage {x['apres']:.3f} "
                  f"({100 * (x['apres'] / x['vrai'] - 1):+.0f} %, {x['comment']}) | à {x['ecart_m']:.2f} m du relevé {x['qualite']}")
        err = lambda z: float(np.median([abs(z(x) / x["vrai"] - 1) for x in lignes])) * 100  # noqa: E731
        print(f"   erreur médiane du zoom : calage {err(lambda x: x['avant']):.0f} % ; après affinage {err(lambda x: x['apres']):.0f} % ; "
              f"zoom commun = médiane du calage {err(lambda x: commun_avant):.0f} % ; médiane après affinage {err(lambda x: commun_apres):.0f} % ; "
              f"médiane des affinages réussis ({len(reussis)}) {err(lambda x: commun_reussis):.0f} % ; (zoom vrai médian : {err(lambda x: float(np.median(vrais))):.0f} %)")
        tout += lignes
    return 0


if __name__ == "__main__":
    sys.exit(main())
