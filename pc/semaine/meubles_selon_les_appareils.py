r"""NON-RECUL (1/12/2026) : les meubles posés d'après les photos, selon la FICHE DES APPAREILS qu'on donne à la pose.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\meubles_selon_les_appareils.py <sortie> <logement> <nom>=<fiche> [<nom>=<fiche> …]

Pourquoi : changer la place des appareils des photos déplace les meubles (ils sont posés depuis ces appareils). Pour un logement
dont les meubles ont été relevés à la main (app-001, app-002), la même pose est rejouée avec chaque fiche donnée, et notée
contre le relevé (retrouvés, bonne sorte, en trop, écart, accrochés, collisions) : la boucle courte de
pc\verification\mesurer_place_taille.py, à la fiche près. Les sols de départ sont ceux du banc (..\atelya\b2\semaine\point1\banc-2).
"""
from __future__ import annotations

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
for d in ("outils/atelya", "outils/lecture_photos", "pc/verification"):
    sys.path.insert(0, str(RACINE / d))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import mesurer_place_taille as mpt  # noqa: E402
from moteur import moge  # noqa: E402

DEPART = RACINE.parent / "atelya" / "b2" / "semaine" / "point1" / "banc-2"


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    sortie, cas = Path(sys.argv[1]), sys.argv[2]
    modele = moge.charger()
    for demande in sys.argv[3:]:
        nom, _, fiche = demande.partition("=")
        mpt.CAS[cas]["fiche"] = Path(fiche).resolve()
        note = mpt.refaire(cas, DEPART, sortie / nom, modele, {})
        m = note.get("meubles") or {}
        print(f"{cas} [{nom}] : {note['meubles_poses']} objets, collisions {note['collisions']['total']} ; "
              + " ; ".join(f"{k} {v}" for k, v in m.items() if not isinstance(v, (list, dict))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
