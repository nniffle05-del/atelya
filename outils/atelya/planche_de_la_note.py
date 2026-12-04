r"""LA PLANCHE DE LA NOTE : pour comprendre une note d'ensemble, photo par photo (outils/atelya/note_d_ensemble.py).

    ..\atelya\.venv\Scripts\python.exe outils\atelya\planche_de_la_note.py <essai> [logements…] [--rendus …] [--fiches …]

Pour chaque photo, de la pire à la meilleure : à gauche la PHOTO avec les objets lus (vert = la maquette l'a, avec sa note sur
100 ; orange = elle l'a, décalé ; rouge = absent de la maquette), à droite l'IMAGE DE LA MAQUETTE prise du même endroit avec, en bleu, les objets en trop
(posés par Atelya, que la photo ne montre pas). Écrit <essai>\note\planche-<logement>.jpg. Lit <essai>\note\bilan.json.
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

VERT, ROUGE, BLEU, ORANGE = (20, 160, 50), (225, 30, 30), (40, 90, 235), (235, 130, 0)
LARGEUR = 760


def _police(taille: int):
    try:
        return ImageFont.truetype("arialbd.ttf", taille)
    except OSError:
        return ImageFont.load_default()


def _etiquette(d: ImageDraw.ImageDraw, boite, texte: str, couleur, police, k: float) -> None:
    b = [v * k for v in boite]
    d.rectangle(b, outline=couleur, width=3)
    x, y = b[0] + 3, b[1] + 3
    l = d.textlength(texte, font=police)
    d.rectangle([x - 2, y - 1, x + l + 2, y + 15], fill=couleur)
    d.text((x, y), texte, fill="white", font=police)


def main() -> int:
    import note_d_ensemble as outil

    ap = argparse.ArgumentParser()
    ap.add_argument("essai")
    ap.add_argument("logements", nargs="*")
    ap.add_argument("--rendus")
    ap.add_argument("--fiches")
    a = ap.parse_args()
    essai = outil.dossier_de(a.essai)
    bilan = json.loads((essai / "note" / "bilan.json").read_text(encoding="utf-8"))
    petit, gros = _police(13), _police(17)
    for L in a.logements or list(bilan["logements"]):
        d = bilan["logements"].get(L)
        if d is None:
            continue
        rendus, fiche_f = outil._chemins(essai, L, a)
        fiche = json.loads(fiche_f.read_text(encoding="utf-8"))
        dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
        rangs = []
        for nom, ph in sorted(d["photos"].items(), key=lambda kv: kv[1]["bilan"]["note"] or 0):
            photo = Image.open(dossier / modele.format(nom=nom)).convert("RGB")
            rendu = Image.open(rendus / f"vue-{nom}.png").convert("RGB").resize(photo.size)
            k = LARGEUR / photo.width
            taille = (LARGEUR, int(round(photo.height * k)))
            photo, rendu = photo.resize(taille), rendu.resize(taille)
            dp, dr = ImageDraw.Draw(photo), ImageDraw.Draw(rendu)
            for o in ph["objets"]:
                present = o["paire"] is not None
                texte = f"{o['lue']} ABSENT" if not present else f"{o['lue']} {100 * o['note']:.0f}" + (" DÉCALÉ" if o.get("decale") else "")
                _etiquette(dp, o["boite"], texte, ROUGE if not present else ORANGE if o.get("decale") else VERT, petit, k)
            for o in ph["en_trop"]:
                _etiquette(dr, o["boite"], f"EN TROP {o['id']}", BLEU, petit, k)
            fam = " ; ".join(f"{f} {v['note']:.0f}" for f, v in ph["bilan"]["familles"].items() if v["note"] is not None)
            rang = Image.new("RGB", (2 * LARGEUR + 10, taille[1] + 30), "white")
            ImageDraw.Draw(rang).text((6, 5), f"{L} {nom} : {ph['bilan']['note']:.0f}/100   ({fam})", fill="black", font=gros)
            rang.paste(photo, (0, 30))
            rang.paste(rendu, (LARGEUR + 10, 30))
            rangs.append(rang)
        if not rangs:
            continue
        planche = Image.new("RGB", (2 * LARGEUR + 10, 40 + sum(r.height + 8 for r in rangs)), "white")
        ImageDraw.Draw(planche).text((6, 8), f"{L} ({bilan['essai']}) : {d['bilan']['note']}/100 — vert présent, rouge absent, bleu en trop",
                                     fill="black", font=gros)
        y = 40
        for r in rangs:
            planche.paste(r, (0, y))
            y += r.height + 8
        sortie = essai / "note" / f"planche-{L}.jpg"
        planche.save(sortie, quality=85)
        print(f"{L} : {sortie}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
