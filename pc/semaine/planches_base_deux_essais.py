r"""LA BASE VIDE, AVANT / APRÈS (7/12/2026) : pour chaque photo, « la photo du client | la base vide d'un essai | la base vide
d'un autre essai », d'après les images déjà faites par `note_d_ensemble.py base <essai>` (rien n'est recalculé).

    ..\atelya\.venv\Scripts\python.exe pc\semaine\planches_base_deux_essais.py <essai avant> <essai après> [logements…]
        [--titres "avant" "après"]

Sorties : ..\atelya\b2\semaine\<essai après>\base-avant-apres\<logement>-<photo>.jpg (une planche par photo) et
<logement>.jpg (toutes les photos du logement, en petit, sur une seule feuille).
Pourquoi : NT juge la base VIDE, à côté de chaque photo (6/12/2026) ; pour un changement des sols, des murs ou des fenêtres,
il lui faut l'avant et l'après côte à côte.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
SEMAINE = RACINE.parent / "atelya" / "b2" / "semaine"
LOGEMENTS = ["app-001", "app-002", "app-004", "app-005", "app-006"]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.images import lire_image  # noqa: E402


def _image(chemin: Path):
    from PIL import Image

    im = lire_image(chemin)
    return None if im is None else Image.fromarray(im[:, :, 2::-1].copy())


def main() -> int:
    from PIL import Image, ImageDraw, ImageFont

    ap = argparse.ArgumentParser()
    ap.add_argument("avant")
    ap.add_argument("apres")
    ap.add_argument("logements", nargs="*")
    ap.add_argument("--titres", nargs=2, default=("avant", "après"))
    ap.add_argument("--largeur", type=int, default=900)
    a = ap.parse_args()
    avant, apres = SEMAINE / a.avant, SEMAINE / a.apres
    sortie = apres / "base-avant-apres"
    sortie.mkdir(parents=True, exist_ok=True)
    try:
        police = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        police = ImageFont.load_default()
    faites = 0
    for L in a.logements or LOGEMENTS:
        fiche_f = apres / L / "base-vide" / "fiche.json"
        if not fiche_f.is_file():
            print(f"{L} : pas de base vide dans {a.apres}, passé")
            continue
        fiche = json.loads(fiche_f.read_text(encoding="utf-8"))
        dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
        vignettes = []
        for nom in sorted(fiche["cameras"]):
            images = [_image(dossier / modele.format(nom=nom)), _image(avant / L / "base-vide" / "rendus" / f"vue-{nom}.png"),
                      _image(apres / L / "base-vide" / "rendus" / f"vue-{nom}.png")]
            if images[0] is None or images[2] is None:
                continue
            w = a.largeur
            h = int(images[0].height * w / images[0].width)
            planche = Image.new("RGB", (3 * w + 24, h + 44), "white")
            trait = ImageDraw.Draw(planche)
            trait.text((10, 8), f"{L}, {nom.replace('photo-', 'photo ')} : la photo du client | la base vide {a.titres[0]} | la base vide {a.titres[1]}",
                       fill="black", font=police)
            for i, im in enumerate(images):
                if im is not None:
                    planche.paste(im.resize((w, h)), (i * (w + 12), 44))
            planche.save(sortie / f"{L}-{nom}.jpg", quality=88)
            vignettes.append((nom, planche))
            faites += 1
        if vignettes:  # la feuille du logement : toutes ses planches en petit, l'une sous l'autre
            wv = 1500
            hauteurs = [int(p.height * wv / p.width) for _, p in vignettes]
            feuille = Image.new("RGB", (wv, sum(hauteurs) + 6 * len(hauteurs)), "white")
            y = 0
            for (_, p), hv in zip(vignettes, hauteurs):
                feuille.paste(p.resize((wv, hv)), (0, y))
                y += hv + 6
            feuille.save(sortie / f"{L}.jpg", quality=85)
    print(f"{faites} planche(s) avant / après de la base vide → {sortie}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
