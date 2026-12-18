"""ESSAI : la planche pour NT (vrai canapé en haut, puis chaque canapé depuis les mêmes appareils, et de dos)."""
import json
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from essai_plusieurs_vues import ICI
from moteur.images import lire_image

forme = json.loads((ICI / "notes-de-forme.json").read_text(encoding="utf-8"))
LIGNES = [(0, "fabriqué photo-07", "Fabriqué\nphoto 07"), (2, "fabriqué photo-04", "Fabriqué\nphoto 04"), (3, "fabriqué melange", "Fabriqué\nmélange des 3"),
          (1, "fabriqué photo-02", "Fabriqué\nphoto 02"), (4, "catalogue B07HZ4NFSL", "Catalogue\nforme la\nplus proche"),
          (5, "catalogue B07QDL4228", "Catalogue\ncelui que tu\navais posé"), (6, "catalogue B07B4ML8SY", "Catalogue\nstyle le\nplus proche")]
CW, CH, G, T = 400, 290, 190, 44
im = Image.new("RGB", (G + 5 * CW, T + 8 * CH), "white")
d = ImageDraw.Draw(im)
gros, petit = ImageFont.truetype("arialbd.ttf", 24), ImageFont.truetype("arial.ttf", 20)
boites = {}
for k, v in enumerate(("photo-07", "photo-02", "photo-04")):
    m = lire_image(ICI / f"{v}-contour.png", cv2.IMREAD_GRAYSCALE)
    ys, xs = np.where(m > 0)
    mx, my = 45, 45
    boites[v] = (max(0, xs.min() - mx), max(0, ys.min() - my), min(m.shape[1], xs.max() + mx), min(m.shape[0], ys.max() + my + 20))


def coller(img, x, y):
    img.thumbnail((CW - 10, CH - 10), Image.LANCZOS)
    if img.width < CW - 10 and img.height < CH - 10:
        k = min((CW - 10) / img.width, (CH - 10) / img.height)
        img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
    im.paste(img, (x + (CW - img.width) // 2, y + (CH - img.height) // 2), img if img.mode == "RGBA" else None)


for k, (v, titre) in enumerate((("photo-07", "Vu depuis la photo 07"), ("photo-02", "Vu depuis la photo 02"), ("photo-04", "Vu depuis la photo 04"), ("face", "De face"), ("dos", "De dos"))):
    d.text((G + k * CW + 80, 8), titre, fill="black", font=gros)
    if v.startswith("photo"):
        coller(Image.fromarray(cv2.cvtColor(lire_image(ICI / f"{v}.png"), cv2.COLOR_BGR2RGB)).crop(boites[v]), G + k * CW, T)
    elif v == "dos":
        d.text((G + k * CW + 110, T + 130), "(sur aucune photo)", fill="gray", font=petit)
    for i, (num, _n, _t) in enumerate(LIGNES):
        a = Image.open(ICI / "images" / f"{num}-{v}.png").convert("RGBA")
        coller(a.crop(boites[v]) if v.startswith("photo") else a.crop(a.getbbox()), G + k * CW, T + (i + 1) * CH)
d.multiline_text((12, T + 110), "Le vrai\ncanapé", fill="black", font=gros)
for i, (_k, nom, t) in enumerate(LIGNES):
    y = T + (i + 1) * CH
    d.line((0, y, im.width, y), fill="#bbb", width=2)
    d.multiline_text((12, y + 70), t, fill="black", font=gros)
    d.text((12, y + 175), f"Forme : {round(100 * forme[nom]['forme'])} %", fill="#0a5", font=gros)
im.save(ICI / "comparaison-canape.jpg", quality=92)
