r"""Agrandir un morceau de plan avec un QUADRILLAGE en pixels de l'image entière, pour le lire au pixel près (30/11/2026).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_claude\agrandir_plan.py <envoi.png> <sortie.png> x0 y0 x1 y1 [facteur 4]

Pourquoi : la lecture d'un plan rend des positions en PIXELS de l'image envoyée (moteur/lecture_claude.py). Sur l'image entière
un mur de 8 px ne se lit pas à 1 px près ; ici le morceau est agrandi (4 fois par défaut), avec un trait fin tous les 10 px,
un trait plus marqué tous les 50 px, et les abscisses / ordonnées de l'image ENTIÈRE écrites sur les quatre bords.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def agrandir(image: Image.Image, x0: int, y0: int, x1: int, y1: int, facteur: int = 4) -> Image.Image:
    marge = 34
    morceau = image.convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * facteur, (y1 - y0) * facteur), Image.LANCZOS)
    planche = Image.new("RGB", (morceau.width + 2 * marge, morceau.height + 2 * marge), (255, 255, 255))
    planche.paste(morceau, (marge, marge))
    d = ImageDraw.Draw(planche, "RGBA")
    try:
        police = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        police = ImageFont.load_default()
    for x in range((x0 // 10) * 10, x1 + 1, 10):
        if x < x0:
            continue
        u = marge + (x - x0) * facteur
        fort = x % 50 == 0
        d.line([(u, marge), (u, marge + morceau.height)], fill=(255, 60, 0, 150 if fort else 55), width=1)
        if fort:
            d.text((u - 12, 8), str(x), fill=(0, 0, 0, 255), font=police)
            d.text((u - 12, marge + morceau.height + 8), str(x), fill=(0, 0, 0, 255), font=police)
    for y in range((y0 // 10) * 10, y1 + 1, 10):
        if y < y0:
            continue
        v = marge + (y - y0) * facteur
        fort = y % 50 == 0
        d.line([(marge, v), (marge + morceau.width, v)], fill=(255, 60, 0, 150 if fort else 55), width=1)
        if fort:
            d.text((2, v - 7), str(y), fill=(0, 0, 0, 255), font=police)
            d.text((marge + morceau.width + 3, v - 7), str(y), fill=(0, 0, 0, 255), font=police)
    return planche


def main() -> int:
    if len(sys.argv) < 7:
        print(__doc__)
        return 2
    x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
    facteur = int(sys.argv[7]) if len(sys.argv) > 7 else 4
    planche = agrandir(Image.open(sys.argv[1]), x0, y0, x1, y1, facteur)
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
    planche.save(sys.argv[2])
    print(f"{sys.argv[2]} : {planche.width} × {planche.height} px, morceau [{x0}, {y0}, {x1}, {y1}] × {facteur}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
