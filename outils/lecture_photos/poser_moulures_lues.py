r"""LES MOULURES LUES SUR LES PHOTOS, posées dans un logement déjà fait (26/12/2026) : sans refaire toute la chaîne.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\poser_moulures_lues.py <logement.json> <moulures.json> <sortie.json>

Écrit une COPIE du logement avec ses moulures (moteur/moulures_photos.py) ; le fichier de départ n'est pas touché. À côté :
<sortie>-moulures.json, ce qui a été posé dans chaque pièce et d'où cela vient. S'arrête au premier défaut de la lecture.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import moulures_photos  # noqa: E402


def poser(logement: dict, moulures_json: Path, journal=print) -> tuple[dict, list[dict]]:
    """(le logement et ses moulures, ce qui a été posé) ; s'arrête si la lecture a un défaut."""
    lecture = json.loads(moulures_json.read_text(encoding="utf-8"))
    defauts = moulures_photos.controler(lecture, logement)
    if defauts:
        raise SystemExit(f"PLANTÉ : la lecture des moulures ({moulures_json}) est à corriger\n  " + "\n  ".join(defauts))
    return moulures_photos.appliquer(logement, lecture, journal=journal)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(2)
    depart, moulures, sortie = (Path(a) for a in sys.argv[1:])
    if sortie.resolve() == depart.resolve():
        raise SystemExit("PLANTÉ : la sortie est le logement de départ ; donner un autre nom")
    logement, poses = poser(json.loads(depart.read_text(encoding="utf-8")), moulures, journal=lambda s: print("   " + s, flush=True))
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
    sortie.with_name(sortie.stem + "-moulures.json").write_text(json.dumps(poses, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(poses)} moulure(s) → {sortie}")
