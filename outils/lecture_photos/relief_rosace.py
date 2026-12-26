r"""LE RELIEF D'UNE ROSACE, PRIS SUR LES PHOTOS (26/12/2026).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py morceaux <logement.json> <cameras-photos.json> <sortie> [sejour_1 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py relever <dossier des morceaux> <vu.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py ajouter <logement.json> <releves.json> <moulures.json>

1. MORCEAUX : pour chaque luminaire, le morceau de chaque photo qui montre le plafond autour de lui, pixel pour pixel (PNG), et l'appareil qui l'a pris, sa place
   comptée depuis le luminaire (rosaces.json) ; ni l'adresse, ni le plan n'y sont.
2. L'ŒIL (Claude) regarde les morceaux et écrit vu.json : quelles photos montrent une rosace, et ce qui la cache (la lampe), en pixels du morceau :
     {"format": "rosaces-vues/0.1", "rosaces": [{"piece": "sejour_1", "photos": [{"luminaire": 1, "photo": "photo-02", "cache": [[[10, 20], [30, 20], …], …]}, …]}]}
   Deux luminaires d'une pièce qui portent la même rosace vont ensemble : leurs photos s'ajoutent, et le relief sert aux deux. Si l'œil a compté les répétitions du dessin,
   il le dit à côté de "piece" : "nombre": 12 (1 : le dessin ne se répète pas) ; sinon, le calcul les compte.
3. RELEVER : les places des photos, le nombre de répétitions du dessin et le relief (moteur/place_rosace.py, moteur/relief_photo.py), sans modèle connu. Deux à quatre minutes par
   rosace. Écrit releves.json : la moulure, et la place retrouvée de chaque appareil, comptée depuis le centre de la rosace ; et une image par rosace, à REGARDER : la
   photo, à côté du relief photographié de la même place.
4. AJOUTER : ces rosaces dans la lecture des moulures (moulures.json, créé s'il n'existe pas), une sous chaque luminaire ; puis poser_moulures_lues.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import preparer_moulures as pm  # noqa: E402
from moteur import fidelite_photos, moulures_photos, place_rosace, relief_photo  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

FORMAT = "rosaces/0.1"
AUTOUR = 0.45  # m : ce que l'on garde autour du luminaire
MARGE = 10  # pixels, tout autour
PETIT = 45  # pixels : une rosace vue plus petite n'apprend rien
LUMINAIRES = ("rosace", "suspension", "plafonnier", "lustre")
CONTOUR = 2  # pixels : autour de ce qui cache la rosace, la photo mélange les deux
GRAND = 6  # fois : l'image à regarder


def luminaires(piece: str, logement: dict) -> list[tuple[float, float]]:
    """Où pendent les luminaires de la pièce, dans l'ordre du logement."""
    return [tuple(m["position"][:2]) for m in logement.get("meubles") or [] if m.get("piece") == piece and m.get("categorie") in LUMINAIRES]


def morceaux(piece: str, logement: dict, photos: list[pm.Vue], murs: list, autour: float = AUTOUR) -> list[dict]:
    """Pour chaque luminaire de la pièce : {luminaire (son rang), hsp, photos : [{photo, image, coin, appareil, roulis}]}. Le luminaire est l'origine."""
    hsp, sortie = float(logement.get("hauteur_sous_plafond", 2.5)), []
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    for rang, (x, y) in enumerate(luminaires(piece, logement), 1):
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
            sortie.append({"piece": piece, "luminaire": rang, "hsp": hsp, "photos": vues})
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


def _photo(dossier: Path, p: dict, cache: list) -> relief_photo.Photo:
    gris = cv2.cvtColor(lire_image(dossier / p["image"]), cv2.COLOR_BGR2GRAY).astype(np.float32)
    masque = np.zeros(gris.shape, np.uint8)
    for tour in cache:
        cv2.fillPoly(masque, [np.round(np.array(tour, float) * 16).astype(np.int32)], 1, shift=4)
    masque = cv2.dilate(masque, np.ones((2 * CONTOUR + 1, 2 * CONTOUR + 1), np.uint8))
    return relief_photo.Photo(gris, tuple(p["coin"]), list(p["appareil"]), float(p.get("roulis", 0.0)), masque > 0)


def planche(lecture: place_rosace.Lecture) -> np.ndarray:
    """À regarder : chaque photo (la clarté comparée à celle du plafond nu), à côté du relief photographié de la même place ; ce qui est caché reste gris."""
    rangs = []
    for v in lecture.relief.vues:
        rendu = np.full(v.clarte.shape, np.nan)
        rendu[v.m] = v.clarte[v.m] - v.e
        ys, xs = np.nonzero(v.utile.any(1))[0], np.nonzero(v.utile.any(0))[0]
        ici = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        deux = np.hstack([v.clarte[ici], np.ones((len(ys), 2)), np.nan_to_num(rendu[ici], nan=0.8)])
        rangs.append(cv2.resize(np.clip((deux - 0.6) / 0.65 * 255, 0, 255).astype(np.uint8), None, fx=GRAND, fy=GRAND, interpolation=cv2.INTER_CUBIC))
    large = max(r.shape[1] for r in rangs)
    return np.vstack([np.hstack([r, np.full((len(r), large - r.shape[1]), 255, np.uint8)]) for r in rangs])


def relever(dossier: Path, vu_json: Path, sortie: Path) -> list[dict]:
    """Voir en tête (3)."""
    tout = {(r["piece"], r["luminaire"]): r for r in json.loads((dossier / "rosaces.json").read_text(encoding="utf-8"))["rosaces"]}
    sortie.mkdir(parents=True, exist_ok=True)
    releves = []
    for rang, une in enumerate(json.loads(vu_json.read_text(encoding="utf-8"))["rosaces"], 1):
        ici = [(tout[une["piece"], q["luminaire"]], q) for q in une["photos"]]
        siennes = [(next(p for p in r["photos"] if p["photo"] == q["photo"]), q) for r, q in ici]
        hsp = float(ici[0][0]["hsp"])
        lecture = place_rosace.lire([_photo(dossier, p, q.get("cache", [])) for p, q in siennes], hsp, une.get("nombre"), lambda *a: print("  ", *a, flush=True))
        gardees, restes = [siennes[k] for k in lecture.gardees], place_rosace.restes(lecture.relief)
        noms = sorted({q["photo"] for _, q in gardees})
        releves.append({
            "piece": une["piece"], "luminaires": sorted({q["luminaire"] for q in une["photos"]}),
            "moulure": {"sorte": "rosace", **relief_photo.ecrire(lecture.relief, lecture.echelle, lecture.tourne), "statut": "estime", "source": ", ".join(noms),
                        "confiance": round(float(min(0.9, 0.5 + 0.1 * len(noms))), 2)},
            "photos": [{"luminaire": q["luminaire"], "photo": q["photo"], "coin": p["coin"], "taille": [f.gris.shape[1], f.gris.shape[0]], "reste": round(100 * r, 1),
                        "appareil": [round(float(a), 5) for a in f.appareil], "roulis": round(f.roulis, 4)}
                       for (p, q), f, r in zip(gardees, lecture.photos(hsp), restes)],
            "ecartees": [q["photo"] for k, (_, q) in enumerate(siennes) if k not in lecture.gardees]})
        ecrire_image(sortie / f"releve-{rang}-{une['piece']}.png", planche(lecture))
        m = releves[-1]["moulure"]
        fois = m["releve"]["nombre"]
        print(f"{une['piece']} : rosace de {100 * m['diametre']:.0f} cm, {1000 * m['epaisseur']:.0f} mm d'épaisseur, dessin "
              f"{f'répété {fois} fois' if fois > 1 else 'qui ne se répète pas'}{', symétrique' * lecture.relief.carte.miroir}", flush=True)
    (sortie / "releves.json").write_text(json.dumps({"format": "rosaces-relevees/0.1", "rosaces": releves}, ensure_ascii=False, indent=1), encoding="utf-8")
    return releves


def ajouter(logement_json: Path, releves_json: Path, moulures_json: Path) -> int:
    """Voir en tête (4). Une rosace déjà lue au même endroit est remplacée."""
    logement = json.loads(logement_json.read_text(encoding="utf-8"))
    lecture = json.loads(moulures_json.read_text(encoding="utf-8")) if moulures_json.exists() else {"format": moulures_photos.FORMAT, "pieces": {}}
    combien = 0
    for r in json.loads(releves_json.read_text(encoding="utf-8"))["rosaces"]:
        dite, places = lecture["pieces"].setdefault(r["piece"], {}), luminaires(r["piece"], logement)
        for rang in r["luminaires"]:
            centre = [round(float(q), 3) for q in places[rang - 1]]
            autres = [m for m in dite.get("moulures") or [] if m.get("sorte") != "rosace" or np.hypot(*(np.array(m.get("centre") or centre) - centre)) > AUTOUR]
            dite["moulures"], combien = [*autres, {**r["moulure"], "centre": centre}], combien + 1
    moulures_json.write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{combien} rosace(s) dans {moulures_json}", flush=True)
    return combien


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "morceaux":
        ecrire_morceaux(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), set(sys.argv[5:]) or None)
    elif len(sys.argv) == 5 and sys.argv[1] == "relever":
        relever(*(Path(a) for a in sys.argv[2:]))
    elif len(sys.argv) == 5 and sys.argv[1] == "ajouter":
        ajouter(*(Path(a) for a in sys.argv[2:]))
    else:
        raise SystemExit(__doc__)
