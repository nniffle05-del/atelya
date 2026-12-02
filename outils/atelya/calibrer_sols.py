r"""Écrire la COULEUR DES SOLS RÉGLÉE D'APRÈS UN FILM (moteur/calibrage_sols.py), logement par logement (2/12/2026).

    ..\atelya\.venv\Scripts\python.exe outils\atelya\calibrer_sols.py <lumiere.json du juge> app-001=<dossier de la lecture des photos> […] [--cumuler]

`lumiere.json` : écrit par outils/unreal/juger_lumiere.py après un film. Pour chaque logement, `calibrage-sols.json` est écrit dans
le dossier de la lecture des photos, où la chaîne (outils/atelya/de_l_ecran_au_film.py, étape « sols ») le prend au film suivant.
`--cumuler` : le film jugé a DÉJÀ été fait avec un calibrage ; la nouvelle correction se multiplie à l'ancienne.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import calibrage_sols  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("juge", type=Path)
    ap.add_argument("logements", nargs="+")
    ap.add_argument("--cumuler", action="store_true")
    a = ap.parse_args()
    mesures = json.loads(a.juge.read_text(encoding="utf-8"))
    for item in a.logements:
        nom, dossier = item.split("=", 1)
        dossier = Path(dossier)
        nouveau = calibrage_sols.facteurs(mesures.get(nom) or {})
        ancien = calibrage_sols.lire(dossier)
        final = calibrage_sols.cumuler(ancien, nouveau) if a.cumuler else nouveau
        (dossier / calibrage_sols.FICHIER).write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{nom} : {len(final)} pièce(s) → {dossier / calibrage_sols.FICHIER}")
        for piece, c in final.items():
            print(f"   {piece:16s} ×{c['facteur']}  ({c['vues']} vue(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
