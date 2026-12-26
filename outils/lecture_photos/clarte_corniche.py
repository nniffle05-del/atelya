r"""REPLACER LES LIGNES D'UNE CORNICHE OU D'UNE PLINTHE SUR SA CLARTÉ (26/12/2026) : après « preparer_moulures.py mesurer », avant de la poser ou d'en relever la frise.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\clarte_corniche.py montrer <dossier des morceaux> <sortie> [sejour_1=1:-50.5,3:9 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\clarte_corniche.py replacer <moulures-mesurees.json> <sortie.json> [plinthes] sejour_1=1:-50.5,3:9 …

1. MONTRER (sur les bandes de « relief_frise.py morceaux », qui valent pour toute corniche, à frise ou non, et, avec le mot « plinthes », pour toute plinthe : le sol y tient la
   place du plafond) : clarte-<pièce>.png (clarte-plinthe-<pièce>.png). Pour chaque mur, les mieux vus d'abord : la
   clarté moyenne en travers de la corniche (le mur à gauche, le plafond à droite), en ruban et en courbe ; bleu : la photo ; rouge : ce que montrerait la coupe mesurée. En bas : la
   coupe elle-même. Les traits verticaux sont ses coins : leur rang (0 : là où elle quitte le mur), leur place en millimètres. Les lignes de chaque courbe sont aussi écrites.
   À REGARDER : là où le bleu et le rouge ont la même bosse ou le même creux l'un à côté de l'autre, et dans le même sens sur plusieurs murs, un coin est mal placé. Commencer par la
   ligne la plus franche. Une ligne que les photos montrent et que la coupe n'a pas : il lui manque un trait. Une bosse plus ou moins haute, à sa place : ne rien changer (la
   peinture, ce que la pièce renvoie). Redonner la même commande avec les nouvelles places (rang:millimètres ; les coins non dits suivent), jusqu'à ce que les bosses tombent ensemble.
2. REPLACER : la même coupe, avec ces places, dans la lecture mesurée : à poser ensuite comme les autres. Les pièces qui ont la même corniche la reçoivent aussi.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import relief_frise as bandes_de_photo  # noqa: E402
from preparer_moulures import empiler, titre  # noqa: E402
from moteur import clarte_moulure as cm, coupe_moulure, moulures_photos, relief_frise  # noqa: E402
from moteur.images import ecrire_image  # noqa: E402

MONTREES, LOIN = 6, 0.030  # murs, au plus : ceux que la photo voit le mieux ; m : une photo plus mal calée que cela n'est pas montrée
LARGE, HAUT, RUBAN, BORD = 1300, 150, 22, 210  # pixels : la corniche en travers ; la hauteur des courbes, d'un ruban de clarté ; à gauche, le nom des photos
BLEU, ROUGE, GRIS = (200, 90, 0), (40, 40, 220), (90, 90, 90)


def places_dites(mots: list[str]) -> dict[str, dict[int, float]]:
    """« sejour_1=1:-50.5,3:9 » → {"sejour_1": {1: -0.0505, 3: 0.009}}"""
    return {piece: {int(k): float(mm) / 1000 for k, mm in (q.split(":") for q in dit.split(","))} for piece, dit in (m.split("=", 1) for m in mots)}


def replacee(profil: dict, places: dict[int, float]) -> dict:
    """Ce profil, ses coins à ces places (m). Le relief d'une frise, le nom des lignes et les motifs restent sur leurs traits."""
    traits = cm.replacer(cm.traits_en_metres(profil), places)
    dits = [{**t, "long": round(1000 * long, 2), "avance": round(1000 * avance, 2)} for t, (_, long, avance) in zip(profil["traits"], traits)]
    return {**profil, "traits": dits, "hauteur": round(sum(t["long"] for t in dits) / 1000, 5), "avancee": round(sum(t["avance"] for t in dits) / 1000, 5)}


def courbes(tranches: list[cm.Tranche], dites: list[cm.Dite]) -> list[tuple[str, float, np.ndarray, np.ndarray]]:
    """Mur par mur, les mieux vus d'abord : (son nom, un pixel en m, la clarté moyenne que montre la photo, celle que montrerait la coupe), chacune remise en face de la coupe."""
    par_mur, t = {}, tranches[0].t
    for c, d in zip(tranches, dites):
        if abs(d.decale) < LOIN:
            par_mur.setdefault(c.nom.rsplit(",", 1)[0], []).append((c, d))
    sorties = []
    for nom, siens in par_mur.items():
        y = [c.en_travers(t, np.abs(t)) for c, _ in siens]
        vue, dite = (np.array([np.interp(t - d.decale, t, q, np.nan, np.nan) for (_, d), q in zip(siens, qs)]) for qs in ([c.clarte for c, _ in siens], [d.clarte for _, d in siens]))
        sorties.append((nom, float((t[-1] - t[0]) / np.mean([abs(q[-1] - q[0]) for q in y])), vue.mean(0), dite.mean(0)))
    return sorted(sorties, key=lambda q: q[1])[:MONTREES]


def planche(t: np.ndarray, murs: list, traits: list[cm.Trait], bouts: list[str | None]) -> np.ndarray:
    k, (debut, fin) = LARGE / (t[-1] - t[0]), cm.bornes(traits)
    x = lambda q: BORD + (np.asarray(q) - t[0]) * k  # noqa: E731
    pages = []
    for nom, grain, vue, dite in murs:
        dedans = (t > debut - 0.012) & (t < fin + 0.012)
        bas, haut = (float(np.nanpercentile(np.r_[vue[dedans], dite[dedans]], q)) for q in (0, 100))
        page = np.full((HAUT + 2 * RUBAN, BORD + LARGE + 30, 3), 255, np.uint8)
        for rang, (q, mot, teinte) in enumerate(((vue, "photo", BLEU), (dite, "coupe", ROUGE))):
            gris = np.interp(np.arange(LARGE), (t - t[0]) * k, np.nan_to_num(np.clip((q - bas) / (haut - bas), 0, 1), nan=0.5))
            page[rang * RUBAN:(rang + 1) * RUBAN - 2, BORD:BORD + LARGE] = (40 + 210 * gris)[None, :, None]
            cv2.putText(page, mot, (BORD - 52, (rang + 1) * RUBAN - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.45, teinte, 1, cv2.LINE_AA)
            bon = np.isfinite(q)
            y = np.clip(HAUT + 2 * RUBAN - 6 - (q[bon] - bas) / (haut - bas) * (HAUT - 12), 2 * RUBAN, HAUT + 2 * RUBAN - 1)
            cv2.polylines(page, [np.stack([x(t[bon]), y], 1).round().astype(np.int32)], False, teinte, 2, cv2.LINE_AA)
        for rang, mot in enumerate((nom, f"un pixel : {1000 * grain:.1f} mm")):
            cv2.putText(page, mot, (6, 2 * RUBAN + 22 + 20 * rang), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        pages.append(page)
    fin = np.arange(t[0], t[-1], 0.0002)
    w = relief_frise.deplier(cm.coupe(traits), fin)
    page = np.full((int(0.5 * k * w.max()) + 60, BORD + LARGE + 30, 3), 255, np.uint8)
    for q, teinte, gros in ((np.abs(fin), GRIS, 1), (w, (0, 0, 0), 2)):
        cv2.polylines(page, [np.stack([x(fin), page.shape[0] - 40 - 0.5 * k * q], 1).round().astype(np.int32)], False, teinte, gros, cv2.LINE_AA)
    image = np.vstack([*pages, page])
    for rang, (place, bout) in enumerate(zip(cm.coins(traits)[0], bouts)):
        ou, nom = int(round(float(x(place)))), f"{rang}: {1000 * place:.1f}"
        cv2.line(image, (ou, 0), (ou, image.shape[0] - 40), (60, 160, 60), 1, cv2.LINE_AA)
        cv2.putText(image, nom, (ou - 4 * len(nom), image.shape[0] - 24 + 16 * (rang % 2)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (40, 120, 40), 1, cv2.LINE_AA)
    return image


def montrer(dossier: Path, sortie: Path, places: dict[str, dict[int, float]] | None = None) -> dict[str, float]:
    """Voir en tête (1). Rend, pièce par pièce, ce qui sépare d'ordinaire les photos de la coupe (part de clarté)."""
    sortie.mkdir(parents=True, exist_ok=True)
    ecarts = {}
    for f in json.loads((dossier / "frises.json").read_text(encoding="utf-8"))["frises"]:
        if not f["photos"]:
            continue
        profil, piece = f["profil"], f["piece"]
        siens, ou = bandes_de_photo.lire_les_bandes(dossier, f), bandes_de_photo.ou_est_la_frise(profil)
        if piece in (places or {}):
            profil = replacee(profil, places[piece])
        traits, bouts = cm.traits_en_metres(profil), [None, *(q.get("au_bout") for q in profil["traits"])]
        coins = cm.coins(traits)[0]
        tranches = [c for m in siens for c in cm.trancher(m, traits, ou and ou[1])]
        dites = cm.dire(tranches, traits, ou and tuple(sorted(coins[ou[0]:ou[0] + 2])))
        t, murs = tranches[0].t, courbes(tranches, dites)
        if not murs:
            print(f"{piece} : aucune photo assez bien calée", flush=True)
            continue
        image, plinthe = planche(t, murs, traits, bouts), f.get("quoi") == "plinthes"
        ecrire_image(sortie / f"clarte-{'plinthe-' if plinthe else ''}{piece}.png", empiler([
            titre(f"{piece} : le mur a gauche, le {'sol' if plinthe else 'plafond'} a droite ; bleu : la photo, rouge : ce que la coupe montrerait", image.shape[1]), image]))
        ecarts[piece] = float(np.mean([math.sqrt(float(np.nanmean((vue - dite) ** 2))) for _, _, vue, dite in murs]))
        print(f"{piece} : écart moyen {100 * ecarts[piece]:.2f} % de clarté ; coins de la coupe : "
              + ", ".join(f"{k}{f' ({b})' if b else ''} {1000 * q:.1f}" for k, (q, b) in enumerate(zip(coins, bouts))), flush=True)
        for nom, grain, vue, dite in murs:
            print(f"  {nom}, un pixel = {1000 * grain:.1f} mm")
            for qui, q in (("photo", vue), ("coupe", dite)):
                bon = np.isfinite(q)
                lignes = coupe_moulure.lignes_vues(1000 * t[bon], 200 * q[bon] / np.nanmax(q), 600 * grain)
                print(f"    {qui} : " + ", ".join(f"{sorte} {ici:.0f}" for ici, sorte, _ in lignes), flush=True)
    return ecarts


def replacer(mesurees_json: Path, sortie: Path, places: dict[str, dict[int, float]], champ: str = "corniche") -> int:
    """Voir en tête (2)."""
    lecture, combien = json.loads(mesurees_json.read_text(encoding="utf-8")), 0
    entiere = moulures_photos.completer(lecture)
    for piece, ici in places.items():
        avant = entiere["pieces"][piece][champ]["profil"]
        for d in lecture["pieces"].values():
            if (d.get(champ) or {}).get("profil") == avant:
                d[champ]["profil"], combien = replacee(avant, ici), combien + 1
    sortie.write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{combien} moulure(s) aux lignes replacées dans {sortie}", flush=True)
    return combien


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "montrer":
        montrer(Path(sys.argv[2]), Path(sys.argv[3]), places_dites(sys.argv[4:]))
    elif len(sys.argv) >= 5 and sys.argv[1] == "replacer":
        mots = [m for m in sys.argv[4:] if m != "plinthes"]
        replacer(Path(sys.argv[2]), Path(sys.argv[3]), places_dites(mots), "corniche" if mots == sys.argv[4:] else "plinthes")
    else:
        raise SystemExit(__doc__)
