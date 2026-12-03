r"""La LISTE DE COURSES d'un logement pour l'essai CGTrader de NT (3/12/2026) : pour chaque meuble à remplacer (un modèle =
une ligne : six chaises pareilles ne coûtent qu'un téléchargement), la photo découpée où on le voit le mieux, ce que la lecture
en dit, ce qu'Atelya pose aujourd'hui et sa taille. Rien n'est téléchargé ni envoyé : une planche et une fiche, sur le PC.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\liste_cgtrader.py <dossier du logement de la chaîne> <dossier de la lecture
        des photos> <dossier des photos> <sortie>

Sorties : <sortie>\liste-<logement>.jpg (la planche) et <sortie>\liste-<logement>.json (une entrée par modèle à chercher).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.images import lire_image  # noqa: E402

# ce qui ne s'achète pas comme un meuble (bâti, appareils dessinés par Atelya, objets posés par la vue)
PAS_A_ACHETER = ("radiateur", "four", "plaque", "evier", "hotte", "plafonnier", "rosace", "television", "tableau", "douche",
                 "meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine", "placard", "refrigerateur", "rideaux", "voilage",
                 "etagere_murale", "cheminee", "passe_plat", "wc", "baignoire")
COTE = 260


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logement", type=Path)
    ap.add_argument("lecture", type=Path)
    ap.add_argument("photos", type=Path)
    ap.add_argument("sortie", type=Path)
    a = ap.parse_args()
    nom_logement = a.logement.name
    plan = json.loads((a.logement / "logement-meuble.json").read_text(encoding="utf-8"))
    trace = {t["id"]: t for t in json.loads((a.logement / "logement-meuble.trace.json").read_text(encoding="utf-8"))}
    f_mod = a.logement / "logement-meuble.modeles.json"
    noms = {c["id"]: c.get("nom") for c in json.loads(f_mod.read_text(encoding="utf-8"))} if f_mod.is_file() else {}
    lus = json.loads((a.lecture / "lecture.json").read_text(encoding="utf-8")).get("photos", {})
    boites: dict[str, dict] = {}
    f_pieces = a.photos / "pieces-des-photos.json"
    pieces = json.loads(f_pieces.read_text(encoding="utf-8")) if f_pieces.is_file() else {}
    piece_de = {Path(k).stem: v for k, v in (pieces.get("pieces") or pieces).items() if isinstance(v, str)}

    def boite(photo: str, numero: int):
        if photo not in boites:
            f = a.lecture / "envoi" / f"{photo}.json"
            boites[photo] = {o["numero"]: o["boite"] for o in json.loads(f.read_text(encoding="utf-8"))} if f.is_file() else {}
        return boites[photo].get(numero)

    groupes: dict[tuple, list] = {}
    for m in plan.get("meubles") or []:
        if m["categorie"] in PAS_A_ACHETER:
            continue
        cle = (m["categorie"], m.get("modele") or m.get("description") or m["id"])
        groupes.setdefault(cle, []).append(m)

    entrees = []
    for (categorie, modele), meubles in groupes.items():
        vues = []
        for m in meubles:
            for mb in (trace.get(m["id"]) or {}).get("membres", []):
                p, n = mb.get("photo"), mb.get("numero")
                if not isinstance(p, str):
                    continue
                coupe = bool(mb.get("coupe"))  # une vue coupée par le cadre : seulement s'il n'y en a pas d'autre
                o = {}
                if isinstance(n, int) and n < 0:  # un objet AJOUTÉ par la lecture : son rectangle tracé à l'œil
                    ajoutes = lus.get(p, {}).get("manquants") or []
                    o = ajoutes[-n - 1] if -n <= len(ajoutes) else {}
                    b = mb.get("boite") or o.get("boite")
                elif isinstance(n, int) and n > 0:
                    o = (lus.get(p, {}).get("objets") or {}).get(str(n)) or {}
                    b = mb.get("boite") or boite(p, n)
                else:
                    b = mb.get("boite")  # un objet accroché ne garde que son rectangle
                if b:
                    vues.append((coupe, -float((b[2] - b[0]) * (b[3] - b[1])), p, b, o.get("note") or ""))
        if not vues:  # un équipement (applique, lavabo) n'a pas de trace : le plus grand rectangle de sa sorte lu sur les photos
            for p, f in lus.items():  # … DE SA PIÈCE (pièce de chaque photo rangée par le client)
                if piece_de.get(p) not in (None, meubles[0].get("piece")):
                    continue
                for n, o in (f.get("objets") or {}).items():
                    b = boite(p, int(n)) if str(n).isdigit() else None
                    if o.get("sorte") == categorie and b:
                        vues.append((True, -float((b[2] - b[0]) * (b[3] - b[1])), p, b, o.get("note") or ""))
        vues.sort(key=lambda v: (v[0], v[1]))
        vues = [v[1:] for v in vues]
        dits = list(dict.fromkeys(v[3] for v in vues if v[3]))
        m0 = meubles[0]
        entrees.append({"categorie": categorie, "nombre": len(meubles), "piece": m0.get("piece"),
                        "dimensions": [round(float(x), 2) for x in m0["dimensions"]], "couleur_vue": m0.get("couleur"),
                        "dit_par_la_lecture": dits[:3], "aujourd_hui": noms.get(modele) or str(modele),
                        "meubles": [m["id"] for m in meubles], "photo": vues[0][1] if vues else None,
                        "boite": vues[0][2] if vues else None})

    # deux groupes de la même pièce, de la même sorte, que la lecture décrit pareil (ou qu'elle ne décrit pas : quatre appliques
    # d'une même pièce) sont UN modèle à chercher
    reunies: dict[tuple, dict] = {}
    for e in entrees:
        cle = (e["categorie"], e["piece"], e["dit_par_la_lecture"][0] if e["dit_par_la_lecture"] else "")
        if cle in reunies:
            r = reunies[cle]
            r["nombre"] += e["nombre"]
            r["meubles"] += e["meubles"]
            if not r["photo"] and e["photo"]:
                r["photo"], r["boite"] = e["photo"], e["boite"]
        else:
            reunies[cle] = e
    entrees = sorted(reunies.values(), key=lambda e: (e["piece"] or "", e["categorie"]))
    a.sortie.mkdir(parents=True, exist_ok=True)
    (a.sortie / f"liste-{nom_logement}.json").write_text(json.dumps(entrees, ensure_ascii=False, indent=1), encoding="utf-8")

    # la planche : une case par modèle (photo découpée + texte)
    try:
        police = ImageFont.truetype(str(RACINE / "moteur" / "polices" / "DejaVuSans.ttf"), 15)
    except OSError:
        police = ImageFont.load_default()
    larg, haut, par_ligne = COTE + 330, COTE + 10, 3
    lignes = (len(entrees) + par_ligne - 1) // par_ligne
    planche = Image.new("RGB", (larg * par_ligne, haut * lignes), (250, 250, 248))
    d = ImageDraw.Draw(planche)
    images: dict[str, np.ndarray] = {}
    for k, e in enumerate(entrees):
        x0, y0 = (k % par_ligne) * larg, (k // par_ligne) * haut
        if e["photo"]:
            if e["photo"] not in images:
                f = next((p for p in a.photos.glob(e["photo"] + ".*")), None)
                images[e["photo"]] = lire_image(f)[:, :, ::-1] if f else None
            img = images[e["photo"]]
            if img is not None:
                b = e["boite"]
                h_, w_ = img.shape[:2]
                mx, my = 0.08 * (b[2] - b[0]), 0.08 * (b[3] - b[1])
                c = img[max(0, int(b[1] - my)):min(h_, int(b[3] + my)), max(0, int(b[0] - mx)):min(w_, int(b[2] + mx))]
                v = Image.fromarray(np.ascontiguousarray(c))
                v.thumbnail((COTE, COTE))
                planche.paste(v, (x0 + 5, y0 + 5))
        texte = [f"{k + 1}. {e['categorie']} ×{e['nombre']} ({e['piece']})",
                 f"taille {e['dimensions'][0]} × {e['dimensions'][1]} × {e['dimensions'][2]} m",
                 f"vu : {e['photo'] or '—'}"]
        for dit in e["dit_par_la_lecture"][:2]:
            texte.append("« " + dit[:40] + " »")
        texte.append("aujourd'hui : " + str(e["aujourd_hui"])[:38])
        for j, t in enumerate(texte):
            d.text((x0 + COTE + 15, y0 + 10 + 22 * j), t, fill=(30, 30, 30), font=police)
    planche.save(a.sortie / f"liste-{nom_logement}.jpg", quality=88)
    print(f"{nom_logement} : {len(entrees)} modèle(s) à chercher → {a.sortie}")
    for k, e in enumerate(entrees, 1):
        print(f"  {k:2d}. {e['categorie']:16s} ×{e['nombre']} {e['piece']:14s} {e['dimensions']} {e['dit_par_la_lecture'][:1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
