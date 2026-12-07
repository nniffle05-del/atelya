r"""LA CLARTÉ DES MURS ET DES SOLS, D'APRÈS LES MESURES DU JUGE (7/12/2026) : photo | un essai | un autre essai.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\mesures_du_juge.py <essai avant> <essai après> [logements…] [--detail]

Rien n'est recalculé : la note d'ensemble (`note\bilan.json` de chaque essai) garde, pour chaque photo, la couleur du sol et
de chaque mur sur la photo du client (`couleur_photo`) et sur l'image de la maquette (`couleur_rendu`). On en tire, par
logement, la clarté médiane (de 0 à 255) des murs et des sols : celle des photos, celle de chaque essai.
Pourquoi : c'est ce qui a montré, le 7/12, que la maquette n'avait pas la même clarté d'un logement à l'autre (murs à 178
ou à 192 selon le logement, pour 192 sur les photos), puis qu'un réglage la rendait régulière mais trop claire (203).
Ce n'est qu'un outil pour COMPRENDRE (la note d'ensemble seule dit si un changement est gardé).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
SEMAINE = RACINE.parent / "atelya" / "b2" / "semaine"
LOGEMENTS = ["app-001", "app-002", "app-004", "app-005", "app-006"]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

clarte = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]  # noqa: E731


def photos_de(essai: str, logement: str) -> dict:
    bilan = json.loads((SEMAINE / essai / "note" / "bilan.json").read_text(encoding="utf-8"))
    return (bilan["logements"][logement] if "logements" in bilan else bilan[logement])["photos"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("avant")
    ap.add_argument("apres")
    ap.add_argument("logements", nargs="*")
    ap.add_argument("--detail", action="store_true", help="une ligne par mesure (photo, sol ou mur)")
    a = ap.parse_args()
    for L in a.logements or LOGEMENTS:
        pa, pb = photos_de(a.avant, L), photos_de(a.apres, L)
        for sorte in ("murs", "sol"):
            photo, avant, apres = [], [], []
            for nom in sorted(pa):
                for x in pa[nom].get("fond") or []:
                    if x["sorte"] != sorte:
                        continue
                    y = next((z for z in pb.get(nom, {}).get("fond") or [] if z["sorte"] == sorte and z.get("mur") == x.get("mur")), None)
                    if y is None:
                        continue
                    if a.detail:
                        lequel = sorte if x.get("mur") is None else f"mur {x['mur']}"
                        print(f"   {L} {nom} {lequel} : photo {x['couleur_photo']} | {a.avant} {x['couleur_rendu']} (écart {x['ecart']}) | "
                              f"{a.apres} {y['couleur_rendu']} (écart {y['ecart']})")
                    photo.append(clarte(x["couleur_photo"]))
                    avant.append(clarte(x["couleur_rendu"]))
                    apres.append(clarte(y["couleur_rendu"]))
            if photo:
                loin = lambda v: float(np.mean(np.abs(np.array(v) - np.array(photo))))  # noqa: E731
                print(f"{L} {sorte:4s} : clarté médiane photo {np.median(photo):.0f} | {a.avant} {np.median(avant):.0f} | {a.apres} "
                      f"{np.median(apres):.0f}   ({len(photo)} mesures ; écart moyen à la photo : {a.avant} {loin(avant):.0f}, {a.apres} {loin(apres):.0f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
