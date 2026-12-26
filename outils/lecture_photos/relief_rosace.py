r"""LE RELIEF D'UNE ROSACE, PRIS SUR LES PHOTOS (26/12/2026).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py morceaux <logement.json> <cameras-photos.json> <sortie> [sejour_1 …]

MORCEAUX : pour chaque luminaire, le morceau de chaque photo qui montre le plafond autour de lui, pixel pour pixel (PNG), et l'appareil qui l'a pris, sa place comptée
depuis le luminaire. rosaces.json dit tout ce qu'il faut à moteur/relief_photo.py pour retrouver le relief ; ni l'adresse, ni le plan n'y sont.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import preparer_moulures as pm  # noqa: E402
from moteur import fidelite_photos  # noqa: E402
from moteur.images import ecrire_image  # noqa: E402

FORMAT = "rosaces/0.1"
AUTOUR = 0.45  # m : ce que l'on garde autour du luminaire
MARGE = 10  # pixels, tout autour
PETIT = 45  # pixels : une rosace vue plus petite n'apprend rien
LUMINAIRES = ("rosace", "suspension", "plafonnier", "lustre")


def morceaux(piece: str, logement: dict, photos: list[pm.Vue], murs: list, autour: float = AUTOUR) -> list[dict]:
    """Pour chaque luminaire de la pièce : {luminaire (son rang), hsp, photos : [{photo, image, coin, appareil, roulis}]}. Le luminaire est l'origine."""
    hsp, sortie = float(logement.get("hauteur_sous_plafond", 2.5)), []
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    for m in logement.get("meubles") or []:
        if m.get("piece") != piece or m.get("categorie") not in LUMINAIRES:
            continue
        x, y = m["position"][:2]
        rond = np.stack([x + autour * np.cos(a), y + autour * np.sin(a), np.full(len(a), hsp)], -1)
        vues = []
        for v in photos:
            uv, dedans = v.projeter(rond)
            if dedans.mean() < 0.5 or fidelite_photos.cache_par_un_mur(v.ici[:2], np.array([x, y]), murs):
                continue
            h, w = v.image.shape[:2]
            x0, y0 = np.maximum(np.floor(uv[dedans].min(0)).astype(int) - MARGE, 0)
            x1, y1 = np.minimum(np.ceil(uv[dedans].max(0)).astype(int) + MARGE, (w, h))
            if x1 - x0 < PETIT:
                continue
            vues.append({"photo": v.nom, "image": v.image[y0:y1, x0:x1], "coin": [int(x0), int(y0)], "taille": [int(w), int(h)],
                         "appareil": [round(float(q), 5) for q in (v.cam[0] - x, v.cam[1] - y, *v.cam[2:])], "roulis": round(float(v.roulis), 4)})
        if vues:
            sortie.append({"piece": piece, "luminaire": len(sortie) + 1, "hsp": hsp, "photos": vues})
    return sortie


def ecrire_morceaux(logement_json: Path, cameras_json: Path, sortie: Path, seulement: set[str] | None = None) -> list[dict]:
    logement, _, _, photos, murs = pm._tout(logement_json, cameras_json)
    sortie.mkdir(parents=True, exist_ok=True)
    trouvees = []
    for piece, siennes in photos.items():
        if seulement is not None and piece not in seulement:
            continue
        for r in morceaux(piece, logement, siennes, murs):
            for p in r["photos"]:
                nom = f"{piece}-rosace-{r['luminaire']}-{p['photo']}.png"
                haut, large = p["image"].shape[:2]
                ecrire_image(sortie / nom, p["image"])
                p["image"] = nom
                print(f"{nom} : {large} × {haut} pixels", flush=True)
            trouvees.append(r)
    (sortie / "rosaces.json").write_text(json.dumps({"format": FORMAT, "rosaces": trouvees}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(trouvees)} luminaire(s), {sum(len(r['photos']) for r in trouvees)} morceau(x) de photo", flush=True)
    return trouvees


if __name__ == "__main__":
    if len(sys.argv) < 5 or sys.argv[1] != "morceaux":
        raise SystemExit(__doc__)
    ecrire_morceaux(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), set(sys.argv[5:]) or None)
