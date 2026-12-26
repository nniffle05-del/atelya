r"""LE RELIEF D'UNE ROSACE, PRIS SUR LES PHOTOS (26/12/2026) : n'importe quelle rosace, sans modèle connu, et sans avoir à connaître de lampe au plafond.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py montrer <logement.json> <cameras-photos.json> <moulures.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py morceaux <logement.json> <cameras-photos.json> <moulures.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py relever <dossier des morceaux> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_rosace.py ajouter <logement.json> <cameras-photos.json> <moulures.json> <rosaces-relevees.json> <sortie>

1. L'ŒIL (Claude) dit, dans la lecture des moulures (moulures.json, moteur/moulures_photos.py), où il voit une rosace, en pixels de la photo entière :
     {"sorte": "rosace", "a_relever": true, "vues": [{"photo": "photo-02", "centre": [1234, 156], "bord": [1301, 160], "cache": [[[1220, 160], [1250, 160], …], …]}, …]}
   centre : son milieu ; bord : un point de son contour ; cache : le tour de ce qui la cache (la lampe, son fil, sa coupelle), [] si rien ne la cache. La photo et la hauteur du
   plafond disent où est ce milieu. Deux rosaces au même dessin : dans la même liste ; leurs photos s'ajoutent, et le relief sert aux deux. « nombre » : combien de fois son dessin se
   répète, si l'œil l'a compté (1 : il ne se répète pas) ; sinon, le calcul les compte.
   MONTRER : le morceau de photo, de près, avec ses deux règles, de chaque vue dont « cache » reste à lire.
2. MORCEAUX : le morceau de chaque photo autour de sa rosace, pixel pour pixel (PNG), et l'appareil qui l'a pris, sa place comptée depuis la rosace (rosaces.json) ; ni l'adresse, ni
   le plan n'y sont.
3. RELEVER : les places des photos, le nombre de répétitions du dessin et le relief (moteur/place_rosace.py, moteur/relief_photo.py). Deux à quatre minutes par rosace. Écrit
   rosaces-relevees.json : la moulure, et la place retrouvée de chaque appareil, comptée depuis le centre de la rosace ; et une image par rosace, à REGARDER : la photo, à côté du
   relief photographié de la même place.
4. AJOUTER : ces rosaces dans la lecture des moulures, chacune à sa place ; puis poser_moulures_lues.py. Une rosace dite par sa « famille » ou ses « rangs » se place de même.
finir_moulures.py enchaîne ces commandes avec les autres.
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
from moteur import place_rosace, relief_photo  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

FORMAT = "rosaces/0.2"
AUTOUR = 0.45  # m : ce que l'on garde autour du centre d'une rosace dont on ne sait pas la taille…
AU_LARGE = (1.6, 0.35, 0.95)  # … sinon, tant de fois son rayon, mais pas moins ni plus que cela (m)
MARGE = 10  # pixels, tout autour
PETIT = 45  # pixels : une rosace vue plus petite n'apprend rien
MEME_ROSACE = 0.8  # m : deux photos qui la mettent plus loin l'une de l'autre en montrent deux (le calage d'une photo se trompe de 30 cm au plus)
SOUS_LA_LAMPE = 0.6  # m : un luminaire du logement plus près que cela pend de cette rosace
LUMINAIRES = ("rosace", "suspension", "plafonnier")
CONTOUR = 2  # pixels : autour de ce qui cache la rosace, la photo mélange les deux
GRAND = 6  # fois : l'image à regarder


# ---------------------------------------------------------------------------------------------------- où elles sont


def dites(lecture: dict) -> list[tuple[str, int, dict]]:
    """[(la pièce, son rang parmi ses moulures, ce que l'œil en dit)] : les rosaces dont il dit où les photos les montrent."""
    return [(piece, k, m) for piece, d in (lecture.get("pieces") or {}).items() for k, m in enumerate(d.get("moulures") or [], 1) if m.get("sorte") == "rosace" and m.get("vues")]


def a_lire(lecture: dict) -> list[dict]:
    """Les vues dont l'œil n'a pas encore dit ce qui cache la rosace."""
    return [{"piece": piece, "rosace": k, "photo": q["photo"], "vue": i} for piece, k, m in dites(lecture) if m.get("a_relever") for i, q in enumerate(m["vues"], 1) if "cache" not in q]


def au_plafond(v: pm.Vue, pixel, hsp: float) -> np.ndarray | None:
    """Le point du plafond que montre ce pixel ; None s'il regarde sous l'horizon."""
    f, u0, v0 = v.cam[5:8]
    r = v.vue + (pixel[0] - u0) / f * v.droite - (pixel[1] - v0) / f * v.haut
    return v.ici[:2] + r[:2] * (hsp - v.ici[2]) / r[2] if r[2] > 0.02 else None


def lieux(m: dict, photos: dict[str, pm.Vue], hsp: float, lampes: list | tuple = ()) -> list[dict]:
    """Où sont, au plafond, les rosaces que montrent ces vues, la plus près d'une photo d'abord : [{centre, rayon (ou None), vues : [(ce qu'en dit l'œil, la photo, le point du
    plafond qu'elle montre)]}]. Deux centres sur la même photo sont deux rosaces. Un luminaire déjà posé dessous en donne le centre."""
    vus, rayons = [], []
    for q in m["vues"]:
        if (v := photos.get(q["photo"])) is None or (p := au_plafond(v, q["centre"], hsp)) is None:
            print(f"{q['photo']} : cette photo ne peut pas montrer de rosace en {q['centre']}", flush=True)
            continue
        vus.append((float(np.linalg.norm([*(p - v.ici[:2]), hsp - v.ici[2]])), q, v, p))
        if q.get("bord") and (b := au_plafond(v, q["bord"], hsp)) is not None:
            rayons.append(float(np.hypot(*(b - p))))
    groupes: list[dict] = []
    for loin, q, v, p in sorted(vus, key=lambda e: e[0]):
        libres = [(float(np.hypot(*(g["centre"] - p))), k) for k, g in enumerate(groupes) if all(autre is not v for _, autre, _ in g["vues"])]
        d, k = min(libres, default=(np.inf, 0))
        if d > MEME_ROSACE:
            groupes.append({"vues": [], "poids": [], "rayon": float(np.median(rayons)) if rayons else None})
            k = -1
        groupes[k]["vues"].append((q, v, p))
        groupes[k]["poids"].append(loin ** -2)
        groupes[k]["centre"] = np.average([o for *_, o in groupes[k]["vues"]], axis=0, weights=groupes[k]["poids"])
    for g in groupes:
        d, k = min(((float(np.hypot(*(np.array(q) - g["centre"]))), k) for k, q in enumerate(lampes)), default=(np.inf, 0))
        g["centre"] = np.array(lampes[k], float) if d < SOUS_LA_LAMPE else g["centre"]
    return groupes


def lampes(piece: str, logement: dict) -> list[tuple[float, float]]:
    """Où pendent les luminaires connus de la pièce."""
    return [tuple(m["position"][:2]) for m in logement.get("meubles") or [] if m.get("piece") == piece and m.get("categorie") in LUMINAIRES]


def _rond(p: np.ndarray, rayon: float | None, hsp: float) -> np.ndarray:
    """Ce qu'on regarde du plafond autour de ce point."""
    k, moins, plus = AU_LARGE
    a, autour = np.linspace(0, 2 * np.pi, 48, endpoint=False), AUTOUR if rayon is None else float(np.clip(k * rayon, moins, plus))
    return np.stack([p[0] + autour * np.cos(a), p[1] + autour * np.sin(a), np.full(len(a), hsp)], -1)


def _ouvrir(logement_json: Path, cameras_json: Path, moulures_json: Path) -> tuple[dict, dict, dict[str, pm.Vue], float]:
    """(le logement, la lecture, {nom : photo}, la hauteur du plafond). Une photo dont la corniche a mesuré l'appareil y est à sa place mesurée."""
    lecture = json.loads(moulures_json.read_text(encoding="utf-8"))
    logement, _, _, photos, _ = pm._tout(logement_json, cameras_json, pm.appareils_mesures(lecture))
    return logement, lecture, {v.nom: v for siennes in photos.values() for v in siennes}, float(logement.get("hauteur_sous_plafond", 2.5))


# ------------------------------------------------------------------------------------------------------ les commandes


def montrer(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path) -> list[dict]:
    """Voir en tête (1) : ce qui reste à lire, avec son image."""
    _, lecture, photos, hsp = _ouvrir(logement_json, cameras_json, moulures_json)
    sortie.mkdir(parents=True, exist_ok=True)
    faites = []
    for r in a_lire(lecture):
        m = lecture["pieces"][r["piece"]]["moulures"][r["rosace"] - 1]
        for g in lieux({"vues": [m["vues"][r["vue"] - 1]]}, photos, hsp):
            (_, v, p), = g["vues"]
            if (pres := pm.de_pres(v, _rond(p, g["rayon"], hsp))) is None:
                continue
            page = np.vstack([pm.graduer(pres[0], *pres[1:]), pm.graduer(pm.pousser(pres[0]), *pres[1:])])
            image = f"{r['piece']}-rosace-{r['rosace']}-{r['vue']}-{v.nom}.jpg"
            ecrire_image(sortie / image, np.vstack([pm.titre(f"{r['piece']}, rosace {r['rosace']}, {v.nom} ; pixels de la photo, agrandis {pres[2]} fois", page.shape[1]), page]))
            faites.append({**r, "image": image})
            print(f"{image} : dire « cache »", flush=True)
    return faites


def morceaux(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path) -> list[dict]:
    """Voir en tête (2)."""
    logement, lecture, photos, hsp = _ouvrir(logement_json, cameras_json, moulures_json)
    sortie.mkdir(parents=True, exist_ok=True)
    trouvees = []
    for piece, rang, m in dites(lecture):
        vues = []
        for lieu, g in enumerate(lieux(m, photos, hsp, lampes(piece, logement)) if m.get("a_relever") else [], 1):
            for q, v, p in g["vues"]:
                uv, dedans = v.projeter(_rond(p, g["rayon"], hsp))
                h, w = v.image.shape[:2]
                x0, y0 = np.maximum(np.floor(uv[dedans].min(0)).astype(int) - MARGE, 0) if dedans.any() else (0, 0)
                x1, y1 = np.minimum(np.ceil(uv[dedans].max(0)).astype(int) + MARGE, (w, h)) if dedans.any() else (0, 0)
                if "cache" not in q or x1 - x0 < PETIT + 2 * MARGE:
                    print(f"{piece}, rosace {rang}, {v.nom} : laissée de côté, {'trop petite' if 'cache' in q else 'on ne dit pas ce qui la cache'}", flush=True)
                    continue
                nom = f"{piece}-rosace-{rang}-{lieu}-{v.nom}.png"
                ecrire_image(sortie / nom, v.image[y0:y1, x0:x1])
                vues.append({"photo": v.nom, "lieu": lieu, "image": nom, "coin": [int(x0), int(y0)], "taille": [int(w), int(h)], "cache": q["cache"],
                             "appareil": [round(float(c), 5) for c in (v.cam[0] - p[0], v.cam[1] - p[1], *v.cam[2:])], "roulis": round(float(v.roulis), 4)})
                print(f"{nom} : {x1 - x0} × {y1 - y0} pixels", flush=True)
        if vues:
            trouvees.append({"piece": piece, "rosace": rang, "hsp": hsp, **({"nombre": m["nombre"]} if m.get("nombre") else {}), "photos": vues})
    (sortie / "rosaces.json").write_text(json.dumps({"format": FORMAT, "rosaces": trouvees}, ensure_ascii=False, indent=1), encoding="utf-8")
    return trouvees


def _photo(dossier: Path, p: dict) -> relief_photo.Photo:
    gris = cv2.cvtColor(lire_image(dossier / p["image"]), cv2.COLOR_BGR2GRAY).astype(np.float32)
    masque = np.zeros(gris.shape, np.uint8)
    for tour in p["cache"]:
        cv2.fillPoly(masque, [np.round((np.array(tour, float) - p["coin"]) * 16).astype(np.int32)], 1, shift=4)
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


def relever(dossier: Path, sortie: Path) -> list[dict]:
    """Voir en tête (3)."""
    sortie.mkdir(parents=True, exist_ok=True)
    relevees = []
    for r in json.loads((dossier / "rosaces.json").read_text(encoding="utf-8"))["rosaces"]:
        hsp, siennes = float(r["hsp"]), []
        for p in r["photos"]:
            try:
                place_rosace.bord(photo := _photo(dossier, p), hsp)
                siennes.append((p, photo))
            except ValueError as e:  # (une photo qui ne la montre pas ne fait pas taire les autres)
                print(f"   {p['image']} : {e}, photo écartée", flush=True)
        try:
            lecture = place_rosace.lire([f for _, f in siennes], hsp, r.get("nombre"), lambda *a: print("  ", *a, flush=True)) if siennes else None
        except ValueError as e:
            print(f"   {e}", flush=True)
            lecture = None
        if lecture is None:
            print(f"{r['piece']}, rosace {r['rosace']} : son relief ne se lit pas sur ces photos ; elle ne sera pas posée", flush=True)
            continue
        gardees, restes = [siennes[k][0] for k in lecture.gardees], place_rosace.restes(lecture.relief)
        noms = sorted({p["photo"] for p in gardees})
        relevees.append({
            "piece": r["piece"], "rosace": r["rosace"],
            "moulure": {"sorte": "rosace", **relief_photo.ecrire(lecture.relief, lecture.echelle, lecture.tourne), "photos": noms, "confiance": round(float(min(0.9, 0.5 + 0.1 * len(noms))), 2)},
            "photos": [{"lieu": p["lieu"], "photo": p["photo"], "coin": p["coin"], "taille": [f.gris.shape[1], f.gris.shape[0]], "reste": round(100 * e, 1),
                        "appareil": [round(float(a), 5) for a in f.appareil], "roulis": round(f.roulis, 4)} for p, f, e in zip(gardees, lecture.photos(hsp), restes)],
            "ecartees": [p["photo"] for p in r["photos"] if p not in gardees]})
        ecrire_image(sortie / f"rosace-{r['piece']}-{r['rosace']}.png", planche(lecture))
        m = relevees[-1]["moulure"]
        fois = m["releve"]["nombre"]
        print(f"{r['piece']} : rosace de {100 * m['diametre']:.0f} cm, {1000 * m['epaisseur']:.0f} mm d'épaisseur, dessin "
              f"{f'répété {fois} fois' if fois > 1 else 'qui ne se répète pas'}{', symétrique' * lecture.relief.carte.miroir}", flush=True)
    (sortie / "rosaces-relevees.json").write_text(json.dumps({"format": "rosaces-relevees/0.2", "rosaces": relevees}, ensure_ascii=False, indent=1), encoding="utf-8")
    return relevees


def ajouter(logement_json: Path, cameras_json: Path, moulures_json: Path, relevees_json: Path, sortie: Path) -> int:
    """Voir en tête (4)."""
    logement, lecture, photos, hsp = _ouvrir(logement_json, cameras_json, moulures_json)
    relevees = {(r["piece"], r["rosace"]): r["moulure"] for r in (json.loads(relevees_json.read_text(encoding="utf-8"))["rosaces"] if relevees_json.is_file() else [])}
    contours, combien, posees = {p["id"]: np.array(p["contour"], np.float32) for p in logement["pieces"]}, 0, {}
    for piece, rang, m in dites(lecture):
        forme = relevees.get((piece, rang)) if m.get("a_relever") else {k: q for k, q in m.items() if k != "vues"}
        if forme is None:
            print(f"{piece}, rosace {rang} : pas de relief, elle n'est pas posée", flush=True)
            continue
        posees[piece, rang] = []
        for g in lieux(m, photos, hsp, lampes(piece, logement)):
            if cv2.pointPolygonTest(contours[piece], tuple(float(c) for c in g["centre"]), False) < 0:
                print(f"{piece}, rosace {rang} : {', '.join(v.nom for _, v, _ in g['vues'])} la met(tent) hors de la pièce, elle n'est pas posée là", flush=True)
                continue
            posees[piece, rang].append({**forme, "centre": [round(float(c), 3) for c in g["centre"]]})
        combien += len(posees[piece, rang])
    for piece, d in lecture["pieces"].items():
        if d.get("moulures"):
            d["moulures"] = [q for k, m in enumerate(d["moulures"], 1) for q in posees.get((piece, k), [m])]
    sortie.write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{combien} rosace(s) dans {sortie}", flush=True)
    return combien


if __name__ == "__main__":
    commandes = {"montrer": (montrer, 4), "morceaux": (morceaux, 4), "relever": (relever, 2), "ajouter": (ajouter, 5)}
    faire, combien = commandes.get(sys.argv[1] if len(sys.argv) > 1 else "", (None, 0))
    if faire is None or len(sys.argv) != 2 + combien:
        raise SystemExit(__doc__)
    faire(*(Path(a) for a in sys.argv[2:]))
