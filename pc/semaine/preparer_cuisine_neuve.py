r"""Préparer un ESSAI des cuisines neuves sans refaire toute la chaîne (3/12/2026) : les logements meublés d'un tournage déjà fait
sont recopiés, lavés de leur photo recollée et de leur matière prélevée, reçoivent le STYLE de cuisine lu sur les photos
(moteur/style_cuisine.py), puis la préparation des images des meubles est refaite avec le code du jour (outils/habillage/
vues_des_meubles.py : meubles rigides seulement, filigrane effacé, matière des façades de cuisine).

    ..\atelya\.venv\Scripts\python.exe pc\semaine\preparer_cuisine_neuve.py <essai source> <essai nouveau> [logements…]

Sortie : ..\atelya\b2\semaine\<essai nouveau>\<logement>\logement-meuble.json (+ sa trace, sa fiche des appareils) ; ensuite
pc\semaine\planches_deux_essais.sh <source> <nouveau> avec ATELYA_CUISINE_NEUVE=1 (places et formes, dans Blender).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import caler_photos as cp  # noqa: E402
from moteur import style_cuisine  # noqa: E402

S = RACINE.parent / "atelya" / "b2" / "semaine"


def main() -> int:
    source, nouveau = sys.argv[1], sys.argv[2]
    logements = sys.argv[3:] or ["app-001", "app-002", "app-004", "app-005"]
    for L in logements:
        a, b = S / source / L, S / nouveau / L
        b.mkdir(parents=True, exist_ok=True)
        for f in a.iterdir():
            if f.is_file() and (f.name.startswith("logement-meuble") or f.name.startswith("cameras-photos") or f.name == "vitrages.json"):
                shutil.copy2(f, b / f.name)
        logement = json.loads((b / "logement-meuble.json").read_text(encoding="utf-8"))
        for m in logement.get("meubles") or []:
            for champ in ("photo_vue", "matiere_photo", "cuisine"):
                m.pop(champ, None)
        lecture_d = RACINE.parent / "atelya" / "lectures-photos" / L
        lecture = json.loads((lecture_d / "lecture.json").read_text(encoding="utf-8"))
        fiche_f = b / "cameras-photos-affinees.json"
        fiche = json.loads(fiche_f.read_text(encoding="utf-8"))
        n = style_cuisine.appliquer(logement, lecture, fiche, cp.espaces_ouverts(logement, cp.plan_du_logement(logement)))
        (b / "logement-meuble.json").write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"=== {L} : style de cuisine donné à {n} élément(s)", flush=True)
        r = subprocess.run([sys.executable, "outils/habillage/vues_des_meubles.py", b / "logement-meuble.json", fiche_f, lecture_d,
                            "--planche", b / "photos-recollees.jpg"], cwd=RACINE, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        print(r.stdout[-3000:] + r.stderr[-2000:], flush=True)
        if r.returncode != 0:
            print(f"PLANTÉ {L}")
            return 1
    print("code=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
