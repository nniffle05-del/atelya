r"""LES PORTES LUES SUR LES PHOTOS, posées dans un logement déjà fait (26/12/2026) : sans refaire toute la chaîne.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\poser_portes_lues.py <logement.json> <cameras-photos.json> <portes.json> <sortie.json>

Écrit une COPIE du logement avec le dessin de toutes ses portes (moteur/dessin_portes.py) ; le fichier de départ n'est pas touché. À côté :
<sortie>-portes.json, ce qui a été posé sur chaque porte et d'où cela vient. S'arrête au premier défaut de la lecture.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import dessin_portes, portes_photos  # noqa: E402


def poser(logement: dict, cameras_json: Path, portes_json: Path | None, journal=print) -> tuple[dict, list[dict]]:
    """(le logement et ses portes dessinées, ce qui a été posé) ; s'arrête si la lecture a un défaut. Sans lecture (None) : toutes les
    portes sont supposées, et c'est dit."""
    if portes_json is None:
        return dessin_portes.appliquer(logement, journal=journal)
    from preparer_portes import images_des_photos

    fiche, lecture = (json.loads(f.read_text(encoding="utf-8")) for f in (cameras_json, portes_json))
    defauts = portes_photos.controler(lecture, None, {o["id"] for o in logement["ouvertures"] if o["type"] == "porte"})
    if defauts:
        raise SystemExit(f"PLANTÉ : la lecture des portes ({portes_json}) est à corriger\n  " + "\n  ".join(defauts))
    return dessin_portes.appliquer(logement, lecture, fiche, images_des_photos(fiche, cameras_json.parent), journal=journal)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(__doc__)
        sys.exit(2)
    depart, cameras, portes, sortie = (Path(a) for a in sys.argv[1:])
    if sortie.resolve() == depart.resolve():
        raise SystemExit("PLANTÉ : la sortie est le logement de départ ; donner un autre nom")
    logement, poses = poser(json.loads(depart.read_text(encoding="utf-8")), cameras, portes, journal=lambda s: print("   " + s, flush=True))
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
    sortie.with_name(sortie.stem + "-portes.json").write_text(json.dumps(poses, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(poses)} porte(s) → {sortie}")
