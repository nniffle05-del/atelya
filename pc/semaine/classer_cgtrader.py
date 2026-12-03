"""Classer par RESSEMBLANCE les modèles CGTrader ramassés pour un meuble (3/12/2026, idée de NT : « sur 800 000 modèles il y a
forcément très ressemblant, c'est la recherche qui pèche »).

Avant : Claude regardait à l'œil la 1re page (125 résultats) d'une ou deux recherches. Maintenant : plusieurs recherches par
meuble (mots différents) sont ramassées dans le navigateur (`collecte` : liste {h: lien, s: image d'aperçu, t: titre, p: prix}),
l'œil DINOv2 d'Atelya compare CHAQUE aperçu au meuble tel que la photo le montre (même recadrage que le choix des modèles du
catalogue, `meubles_ressemblants.carre`), et Claude ne regarde plus que les meilleurs (planche des N premiers).

    python pc/semaine/classer_cgtrader.py <collecte.json> <liste-app-002.json> <dossier des photos> <dossier de travail> \
        <meuble> [--en-plus photo:x0,y0,x1,y1 ...] [--premiers 30]

Sorties dans <dossier de travail> : apercus/ (images d'aperçu, gardées), classement-<meuble>.json, planche-<meuble>.jpg.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from moteur import meubles_ressemblants as mr  # noqa: E402
from moteur.oeil_dinov2 import charger, empreintes  # noqa: E402


def apercu(dossier: Path, url: str) -> Path | None:
    import hashlib

    nom = hashlib.md5(url.encode()).hexdigest()[:16] + Path(url).suffix[:5]
    f = dossier / nom
    if not f.is_file():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            f.write_bytes(urllib.request.urlopen(req, timeout=30).read())
            time.sleep(0.05)
        except Exception as e:  # un aperçu manquant ne doit pas tout arrêter
            print("aperçu non lu :", url, e)
            return None
    return f


def carre_image(chemin: Path) -> np.ndarray:
    im = Image.open(io.BytesIO(chemin.read_bytes())).convert("RGB")
    rgb = np.asarray(im)
    return mr.carre(rgb, (0, 0, rgb.shape[1], rgb.shape[0]), marge=0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("collecte")
    ap.add_argument("liste")
    ap.add_argument("photos")
    ap.add_argument("travail")
    ap.add_argument("meuble")
    ap.add_argument("--en-plus", nargs="*", default=[])
    ap.add_argument("--premiers", type=int, default=30)
    a = ap.parse_args()
    travail = Path(a.travail)
    (travail / "apercus").mkdir(parents=True, exist_ok=True)
    modeles = json.loads(Path(a.collecte).read_text(encoding="utf-8"))[a.meuble]
    liste = json.loads(Path(a.liste).read_text(encoding="utf-8"))
    m = liste[int(a.meuble.rstrip("b")) - 1]
    refs = [(m["photo"], m["boite"])]
    for e in a.en_plus:
        photo, boite = e.split(":")
        refs.append((photo, [float(v) for v in boite.split(",")]))
    vues = [mr.carre(np.asarray(Image.open(Path(a.photos) / f"{p}.jpg").convert("RGB")), b) for p, b in refs]
    oeil = charger("vitb14")
    ev = empreintes(oeil, np.stack(vues))
    ev = ev / np.linalg.norm(ev, axis=1, keepdims=True)
    gardes, images = [], []
    for k, mo in enumerate(modeles):
        f = apercu(travail / "apercus", mo["s"])
        if f is None:
            continue
        try:
            images.append(carre_image(f))
            gardes.append(mo)
        except Exception as e:
            print("aperçu illisible :", f, e)
        if k % 100 == 99:
            print(f"{k + 1} aperçus sur {len(modeles)}", flush=True)
    em = empreintes(oeil, np.stack(images))
    em = em / np.linalg.norm(em, axis=1, keepdims=True)
    notes = (em @ ev.T).max(axis=1)
    ordre = np.argsort(-notes)
    classement = [{**gardes[i], "note": round(float(notes[i]), 4)} for i in ordre]
    (travail / f"classement-{a.meuble}.json").write_text(json.dumps(classement, ensure_ascii=False, indent=1), encoding="utf-8")
    # planche : la (les) vue(s) de la photo, puis les N premiers
    n = min(a.premiers, len(classement))
    C, L = 200, 6
    try:
        police = ImageFont.truetype("arial.ttf", 13)
    except OSError:
        police = ImageFont.load_default()
    lignes = 1 + (n + L - 1) // L
    pl = Image.new("RGB", (L * C, lignes * (C + 34)), "white")
    d = ImageDraw.Draw(pl)
    for j, v in enumerate(vues[:L]):
        pl.paste(Image.fromarray(v).resize((C, C)), (j * C, 0))
        d.text((j * C + 4, C + 4), f"PHOTO {refs[j][0]}", fill=(200, 0, 0), font=police)
    for r in range(n):
        x, y = (r % L) * C, (1 + r // L) * (C + 34)
        i = ordre[r]
        pl.paste(Image.fromarray(images[i]).resize((C, C)), (x, y))
        d.text((x + 4, y + C + 2), f"{r + 1}. {gardes[i]['p']} {notes[i]:.2f}", fill="black", font=police)
        d.text((x + 4, y + C + 17), gardes[i]["t"][:30], fill=(80, 80, 80), font=police)
    pl.save(travail / f"planche-{a.meuble}.jpg", quality=88)
    print(f"{len(gardes)} modèles classés ; planche : {travail / f'planche-{a.meuble}.jpg'}")


if __name__ == "__main__":
    main()
