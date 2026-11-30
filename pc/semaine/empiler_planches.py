r"""Empiler quelques planches « photo | film avant | film aujourd'hui » en une image à regarder ou à envoyer (30/11/2026).

    ..\atelya\.venv\Scripts\python.exe pc\semaine\empiler_planches.py <dossier des planches> <sortie.jpg> <logement>:<photo>[,<photo>…] […] [--largeur 1500]

Les planches sont celles de pc/verification/planches_etat_des_lieux.py (<logement>-<photo>.jpg). Elles sont ramenées à la même
largeur et mises l'une sous l'autre : c'est l'image du message du jour à NT (deux ou trois planches parlantes, pas trente).
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image


def main() -> int:
    arguments = sys.argv[1:]
    largeur = 1500
    if "--largeur" in arguments:
        k = arguments.index("--largeur")
        largeur = int(arguments[k + 1])
        del arguments[k:k + 2]
    if len(arguments) < 3:
        print(__doc__)
        return 2
    dossier, sortie = Path(arguments[0]), Path(arguments[1])
    images = []
    for demande in arguments[2:]:
        cas, _, photos = demande.partition(":")
        for photo in photos.split(","):
            f = dossier / f"{cas}-{photo}.jpg"
            if not f.is_file():
                print(f"PLANTÉ : planche introuvable : {f}")
                return 1
            image = Image.open(f).convert("RGB")
            images.append(image.resize((largeur, int(round(image.height * largeur / image.width))), Image.LANCZOS))
    planche = Image.new("RGB", (largeur, sum(i.height for i in images)), "white")
    y = 0
    for i in images:
        planche.paste(i, (0, y))
        y += i.height
    sortie.parent.mkdir(parents=True, exist_ok=True)
    planche.save(sortie, quality=86)
    print(f"{sortie} : {len(images)} planche(s), {planche.width} × {planche.height} px")
    return 0


if __name__ == "__main__":
    sys.exit(main())
