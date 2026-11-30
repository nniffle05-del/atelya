r"""Toutes les photos d'un dépôt sur UNE planche, avec une règle en pixels de chaque photo (30/11/2026, semaine en autonomie).

    ..\atelya\.venv\Scripts\python.exe pc\semaine\planche_des_photos.py <dossier des photos> <sortie.jpg> [colonnes 3] [largeur d'une vignette 600]

Pourquoi : pour dire à la lecture OÙ est un mur de couleur (un point, à une dizaine de pixels près), ou la pièce de chaque
photo, il n'est pas nécessaire d'ouvrir chaque photo en grand. Chaque vignette porte le nom de la photo et des graduations
tous les 100 pixels DE LA PHOTO ENTIÈRE (en haut et à gauche), pour lire un point directement dans ses pixels à elle.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    source, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    colonnes = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    largeur = int(sys.argv[4]) if len(sys.argv) > 4 else 600
    fichiers = sorted(p for p in source.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
    try:
        police = ImageFont.truetype("arial.ttf", 12)
    except OSError:
        police = ImageFont.load_default()
    marge = 16
    vignettes = []
    for p in fichiers:
        image = Image.open(p).convert("RGB")
        k = largeur / image.width
        petite = image.resize((largeur, int(round(image.height * k))), Image.LANCZOS)
        case = Image.new("RGB", (largeur + marge, petite.height + marge + 2), (255, 255, 255))
        case.paste(petite, (marge, marge))
        d = ImageDraw.Draw(case)
        for x in range(0, image.width + 1, 100):
            u = marge + int(round(x * k))
            d.line([(u, marge - 4), (u, marge + 3)], fill=(220, 0, 0), width=1)
            d.text((u + 2, 0), str(x), fill=(0, 0, 0), font=police)
        for y in range(0, image.height + 1, 100):
            v = marge + int(round(y * k))
            d.line([(marge - 4, v), (marge + 3, v)], fill=(220, 0, 0), width=1)
            if y:
                d.text((0, v - 12), str(y // 100), fill=(0, 0, 0), font=police)
        d.rectangle([marge + 4, marge + 4, marge + 96, marge + 22], fill=(255, 255, 0))
        d.text((marge + 8, marge + 6), p.stem, fill=(0, 0, 0), font=police)
        vignettes.append(case)
    haut = max(v.height for v in vignettes)
    lignes = (len(vignettes) + colonnes - 1) // colonnes
    planche = Image.new("RGB", (colonnes * (largeur + marge + 6), lignes * (haut + 6)), (255, 255, 255))
    for i, v in enumerate(vignettes):
        planche.paste(v, ((i % colonnes) * (largeur + marge + 6), (i // colonnes) * (haut + 6)))
    sortie.parent.mkdir(parents=True, exist_ok=True)
    planche.save(sortie, quality=88)
    print(f"{sortie} : {len(vignettes)} photos, {planche.width} × {planche.height} px (à gauche : les centaines de pixels)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
