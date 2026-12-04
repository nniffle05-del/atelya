r"""LES PIRES OBJETS d'une note d'ensemble, côte à côte : pour comprendre où partent les points (outils/atelya/note_d_ensemble.py).

    ..\atelya\.venv\Scripts\python.exe outils\atelya\pires_objets.py <essai> [logements…] [--rendus …] [--fiches …] [--nombre 60]

Deux planches dans <essai>\note\ :
  pires-formes.jpg  : les objets PRÉSENTS qui perdent le plus de points de ressemblance. Pour chacun, à gauche sa découpe dans la
                      PHOTO, à droite ce que la MAQUETTE montre à la place où elle a posé le sien.
  pires-absents.jpg : les objets ABSENTS les plus lourds. À gauche la photo, à droite la maquette au même endroit de l'image.
Lit <essai>\note\bilan.json (ne recalcule aucune note, ne charge pas l'œil).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

COTE, MARGE, COLONNES = 230, 0.25, 4


def _police(taille: int):
    try:
        return ImageFont.truetype("arialbd.ttf", taille)
    except OSError:
        return ImageFont.load_default()


def _decoupe(image: Image.Image, boite, couleur) -> Image.Image:
    """La boîte, élargie d'un quart, ramenée dans un carré blanc ; son contour tracé."""
    x0, y0, x1, y1 = boite
    mx, my = MARGE * (x1 - x0), MARGE * (y1 - y0)
    zone = (max(0, int(x0 - mx)), max(0, int(y0 - my)), min(image.width, int(x1 + mx)), min(image.height, int(y1 + my)))
    carre = Image.new("RGB", (COTE, COTE), "white")
    if zone[2] - zone[0] < 4 or zone[3] - zone[1] < 4:
        return carre
    morceau = image.crop(zone)
    k = min(COTE / morceau.width, COTE / morceau.height)
    morceau = morceau.resize((max(1, int(morceau.width * k)), max(1, int(morceau.height * k))))
    ImageDraw.Draw(morceau).rectangle([(x0 - zone[0]) * k, (y0 - zone[1]) * k, (x1 - zone[0]) * k - 1, (y1 - zone[1]) * k - 1],
                                      outline=couleur, width=2)
    carre.paste(morceau, ((COTE - morceau.width) // 2, (COTE - morceau.height) // 2))
    return carre


def _planche(cases: list[tuple[str, Image.Image, Image.Image]], titre: str, sortie: Path) -> None:
    if not cases:
        return
    petit, gros = _police(12), _police(17)
    l, h = 2 * COTE + 14, COTE + 22
    rangees = (len(cases) + COLONNES - 1) // COLONNES
    planche = Image.new("RGB", (COLONNES * l, 34 + rangees * h), "white")
    d = ImageDraw.Draw(planche)
    d.text((6, 7), titre, fill="black", font=gros)
    for i, (texte, gauche, droite) in enumerate(cases):
        x, y = (i % COLONNES) * l, 34 + (i // COLONNES) * h
        d.text((x + 3, y + 2), texte, fill="black", font=petit)
        planche.paste(gauche, (x, y + 20))
        planche.paste(droite, (x + COTE + 4, y + 20))
    planche.save(sortie, quality=85)
    print(sortie)


def main() -> int:
    import note_d_ensemble as outil
    from moteur import note_d_ensemble as ne

    ap = argparse.ArgumentParser()
    ap.add_argument("essai")
    ap.add_argument("logements", nargs="*")
    ap.add_argument("--rendus")
    ap.add_argument("--fiches")
    ap.add_argument("--nombre", type=int, default=60)
    a = ap.parse_args()
    essai = outil.dossier_de(a.essai)
    bilan = json.loads((essai / "note" / "bilan.json").read_text(encoding="utf-8"))
    formes, absents = [], []
    for L in a.logements or list(bilan["logements"]):
        lu = outil.photos_d_un_logement(essai, L, a)
        if lu is None or L not in bilan["logements"]:
            continue
        logement, vues = lu
        elements, murs = ne.elements_de_la_maquette(logement), ne.fp._murs_et_trous(logement)
        total = sum(o["poids"] for ph in bilan["logements"][L]["photos"].values() for o in ph["objets"])
        for nom, photo, rendu, cam, lus, surs, portes in vues:
            boites = {}

            def note_la_boite(_photo, boite_photo, _rendu, boite_rendu, _masque=None, boites=boites):
                boites[tuple(round(v) for v in boite_photo)] = boite_rendu
                return {}

            ne.juger_une_photo(lus, logement, cam, photo, rendu, surs, note_la_boite, elements, murs, portes)
            image_p, image_r = Image.fromarray(photo), Image.fromarray(rendu)
            for o in bilan["logements"][L]["photos"].get(nom, {}).get("objets", []):
                part = 100 * o["poids"] / total
                court = f"{L[-3:]} {nom[-2:]} {o['lue'][:18]}"
                if o["paire"] is None:
                    absents.append((part, f"{court}  -{part:.1f}", _decoupe(image_p, o["boite"], (225, 30, 30)),
                                    _decoupe(image_r, o["boite"], (225, 30, 30))))
                elif o.get("ressemblance") is not None:
                    boite_r = boites.get(tuple(round(v) for v in o["boite"]))
                    if boite_r is None:
                        continue
                    perte = part * 0.35 * (1 - o["ressemblance"])
                    formes.append((perte, f"{court} {100 * o['ressemblance']:.0f}/100 {(o.get('id') or '')[:14]}",
                                   _decoupe(image_p, o["boite"], (20, 160, 50)), _decoupe(image_r, boite_r, (40, 90, 235))))
    for nom, liste, titre in (("pires-formes", formes, "présents mais peu ressemblants : photo | maquette (ressemblance /100, objet posé)"),
                              ("pires-absents", absents, "absents de la maquette : photo | maquette au même endroit (points perdus du logement)")):
        liste.sort(key=lambda c: -c[0])
        _planche([c[1:] for c in liste[:a.nombre]], f"{bilan['essai']} : {titre}", essai / "note" / f"{nom}.jpg")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
