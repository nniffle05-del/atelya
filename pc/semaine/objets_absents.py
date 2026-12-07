r"""LES OBJETS LUS SUR LES PHOTOS ET ABSENTS DE LA MAQUETTE, EN IMAGES (7/12/2026).

    ..\atelya\.venv\Scripts\python.exe pc\semaine\objets_absents.py <essai> [--sortes baie porte rideaux] [--logements app-002 …]

Pour chaque photo où le juge compte un objet « absent » (note sous 0,5) parmi les sortes demandées : la photo du client avec
le rectangle de l'objet en rouge | la base vide | la maquette meublée, d'après la note déjà faite (`note\bilan.json`) et les
images déjà rendues (rien n'est recalculé). Sorties : ..\atelya\b2\semaine\<essai>\note\absents\absents-<n>.jpg (cinq photos
par feuille) et la liste à l'écran.
Pourquoi : c'est en regardant ces 15 cas un par un, le 7/12, qu'on a vu que les fenêtres et portes « absentes » venaient de
quatre causes différentes (battant de porte ouvert, appareil mal placé, bâti hors plan, objet au bord de l'image que le juge
ne compte pas). Ce n'est qu'un outil pour COMPRENDRE.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
SEMAINE = RACINE.parent / "atelya" / "b2" / "semaine"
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
    ap.add_argument("essai")
    ap.add_argument("--sortes", nargs="+", default=["baie", "porte", "rideaux"])
    ap.add_argument("--logements", nargs="*")
    ap.add_argument("--largeur", type=int, default=800)
    a = ap.parse_args()
    essai = SEMAINE / a.essai
    bilan = json.loads((essai / "note" / "bilan.json").read_text(encoding="utf-8"))
    cas: dict[tuple, list] = {}
    for L, d in bilan["logements"].items():
        if a.logements and L not in a.logements:
            continue
        for nom, ph in d["photos"].items():
            for o in ph["objets"]:
                if o["sorte"] in a.sortes and (o.get("note") or 0) < 0.5:
                    cas.setdefault((L, nom), []).append(o)
                    print(f"{L} {nom} n°{o['numero']} {o['sorte']} (lue « {o.get('lue')} ») rectangle {[int(v) for v in o['boite']]} poids {o['poids']:.2f}")
    try:
        police = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        police = ImageFont.load_default()
    w = a.largeur
    lignes = []
    for (L, nom), objets in sorted(cas.items()):
        fiche_f = essai / L / "base-vide" / "fiche.json"
        if not fiche_f.is_file():
            print(f"{L} : pas de base vide dans {a.essai} (note_d_ensemble.py base {a.essai}), passé")
            continue
        fiche = json.loads(fiche_f.read_text(encoding="utf-8"))
        photo = _image(RACINE / fiche["photos"] / fiche.get("fichier", "{nom}.png").format(nom=nom))
        if photo is None:
            continue
        k = photo.width / float(fiche["cameras"][nom]["largeur"])
        trait = ImageDraw.Draw(photo)
        for o in objets:
            trait.rectangle([v * k for v in o["boite"]], outline=(255, 0, 0), width=max(3, int(4 * k)))
        h = int(photo.height * w / photo.width)
        ligne = Image.new("RGB", (3 * w + 20, h + 30), "white")
        ImageDraw.Draw(ligne).text((6, 2), f"{L} {nom} : " + " ; ".join(f"{o['sorte']} (lue {o.get('lue')})" for o in objets)
                                   + "   —   photo | base vide | maquette meublée", fill="black", font=police)
        ligne.paste(photo.resize((w, h)), (0, 30))
        for i, f in enumerate((essai / L / "base-vide" / "rendus" / f"vue-{nom}.png", essai / L / "vues-blender" / "rendus" / f"vue-{nom}.png")):
            im = _image(f)
            if im is not None:
                ligne.paste(im.resize((w, h)), ((i + 1) * (w + 10), 30))
        lignes.append(ligne)
    sortie = essai / "note" / "absents"
    sortie.mkdir(parents=True, exist_ok=True)
    for n in range(0, len(lignes), 5):
        lot = lignes[n:n + 5]
        feuille = Image.new("RGB", (lot[0].width, sum(l.height for l in lot) + 8 * len(lot)), "white")
        y = 0
        for l in lot:
            feuille.paste(l, (0, y))
            y += l.height + 8
        feuille.save(sortie / f"absents-{n // 5 + 1}.jpg", quality=85)
    print(f"{len(lignes)} photo(s) avec un objet absent → {sortie}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
