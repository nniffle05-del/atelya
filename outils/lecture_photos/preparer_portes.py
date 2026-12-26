r"""LE DESSIN DES PORTES, à faire lire (26/12/2026) : Atelya montre chaque porte que les photos peuvent montrer, puis la redresse.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_portes.py <logement.json> <cameras-photos.json> <sortie> [photo-03 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_portes.py redresser <logement.json> <cameras-photos.json> <portes.json> <sortie>
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\preparer_portes.py controle <logement.json> <cameras-photos.json> <portes.json> <sortie>

1re forme (LE TOUR) : pour chaque photo, <sortie>/<photo>.jpg : la photo entière graduée en pixels, le contour de chaque porte du plan
là où l'appareil placé la ferait tomber, et un petit plan (d'où la photo est prise, le nom des portes) ; puis <sortie>/<photo>-<porte>.jpg,
agrandie autour de chaque porte. liste.json dit quoi lire et comment (moteur/portes_photos.consigne_du_tour).
2e forme (LE DESSIN) : pour chaque fiche qui a ses « coins », <sortie>/<photo>-<porte>-a-plat.jpg : le battant redressé, vu de face, gradué de
0 à 100, tel quel et au contraste renforcé ; dessin.json dit quoi compléter (consigne_du_dessin). Un battant coupé par le bord de la
photo est redressé à sa vraie largeur (moteur/portes_photos.completer_les_coins).
3e forme (« controle ») : la lecture dessinée sur les mêmes battants redressés, ses défauts, et ce qu'Atelya posera sur chaque porte : à
REGARDER avant de s'en servir. Code de sortie 1 s'il y a un défaut.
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

from moteur import dessin_portes, fidelite_photos, habillage, portes_photos, sens_des_portes  # noqa: E402
from moteur.camera_photo import axes, camera_depuis_dict  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402
from moteur.logement import Logement  # noqa: E402
from moteur.vue_dehors import nom_de_fichier  # noqa: E402

PART_MIN = 0.0015  # part de la photo : une porte plus petite (25 × 60 pixels) ne se lit pas
MARGE = 60  # pixels gardés autour d'une porte (photo de 1206 px de large) : la place de l'appareil est approchée
HAUT_A_PLAT = 1000  # pixels : la hauteur d'un battant redressé
AUTOUR = (0.24, 0.10, 0.03)  # ce qu'on garde autour de lui : de chaque côté (part de sa largeur), au-dessus, au-dessous (parts de sa hauteur)
AVEC_IMPOSTE = 0.45  # … au-dessus, quand la porte a une partie vitrée
JAUNE, ROUGE, VERT, BLEU = (0, 220, 255), (40, 40, 230), (60, 170, 40), (210, 130, 30)


def photo_de(fiche: dict, base: Path, nom: str) -> Path | None:
    from preparer_vitrages import photo_de as chemin

    return chemin(fiche, base, nom)


def images_des_photos(fiche: dict, base: Path):
    """photo → ses pixels en RGB (None si le fichier manque) : ce que moteur/dessin_portes.appliquer attend pour mesurer les couleurs."""
    def image(nom: str):
        chemin = photo_de(fiche, base, nom)
        bgr = lire_image(chemin) if chemin is not None else None
        return None if bgr is None else bgr[..., ::-1]
    return image


# ------------------------------------------------------------------------------------------------------- 1. le tour


def _projeter(points: np.ndarray, cam) -> tuple[np.ndarray, np.ndarray]:
    """(les points sur la photo, lesquels sont devant l'appareil)."""
    x, y, z, cap, tangage, f, u0, v0 = cam
    vue, droite, haut = axes(cap, tangage)
    r = np.asarray(points, float) - np.array([x, y, z])
    prof = r @ vue
    devant = prof > 0.15
    prof = np.where(devant, prof, 1.0)
    return np.stack([u0 + f * (r @ droite) / prof, v0 - f * (r @ haut) / prof], 1), devant


def portes_montrees(logement: dict, cam, largeur: int, hauteur: int) -> list[dict]:
    """Les portes (hors placards) que cet appareil peut voir, fermées ou ouvertes : {"porte", "boite" (pixels), "contour" (la porte
    fermée, 4 points, ou None)}, de la plus grande à la plus petite."""
    roles = dessin_portes.roles_des_portes(Logement.model_validate(logement))
    murs, sortie = fidelite_photos._murs_et_trous(logement), []
    for o in logement.get("ouvertures", []):
        if o.get("type") != "porte" or roles[o["id"]] == "placard":
            continue
        boites, contour = [], None
        for k in sens_des_portes.cas_d_une_porte(logement, o):
            if fidelite_photos.cache_par_un_mur(cam[:2], k["centre"], murs, sauf=o["mur"]):
                continue
            uv, devant = _projeter(k["points"], cam)
            if devant.mean() < 0.3:
                continue
            if k["gauche"] is None and devant.all():
                contour = uv[[6, 48, 42, 0]].round().tolist()  # (les points vont du sol au haut, d'un bord à l'autre : 7 × 7)
            u, v = uv[devant].T
            b = [max(0.0, u.min()), max(0.0, v.min()), min(float(largeur), u.max()), min(float(hauteur), v.max())]
            if b[2] - b[0] > 0 and b[3] - b[1] > 0 and (b[2] - b[0]) * (b[3] - b[1]) >= PART_MIN * largeur * hauteur:
                boites.append(b)
        if boites:
            b = np.array(boites)
            m = MARGE * largeur / 1206
            boite = [max(0, b[:, 0].min() - m), max(0, b[:, 1].min() - m), min(largeur, b[:, 2].max() + m), min(hauteur, b[:, 3].max() + m)]
            sortie.append({"porte": o["id"], "boite": [int(round(float(v))) for v in boite], "contour": contour})
    return sorted(sortie, key=lambda p: -(p["boite"][2] - p["boite"][0]) * (p["boite"][3] - p["boite"][1]))


def photos_a_portes(logement: dict, fiche: dict) -> list[str]:
    """Les photos placées qui peuvent montrer une porte du logement (d'après leur appareil)."""
    return [nom for nom, d in fiche["cameras"].items()
            if portes_montrees(logement, camera_depuis_dict(d["camera"]), int(d["largeur"]), int(d["hauteur"]))]


def petit_plan(logement: dict, cam, cote: int) -> np.ndarray:
    """Le plan du logement, le nom de ses portes et de ses pièces, et l'appareil (sa place et ce qu'il regarde)."""
    points = np.array([m[k] for m in logement["murs"] for k in ("debut", "fin")] + [list(cam[:2])], float)
    coin, etendue = points.min(0) - 0.4, float((points.max(0) - points.min(0)).max()) + 0.8
    k = cote / etendue
    toile = np.full((cote, cote, 3), 255, np.uint8)

    def px(p) -> tuple[int, int]:
        return int((p[0] - coin[0]) * k), int(cote - (p[1] - coin[1]) * k)  # (y vers le haut, comme sur le plan)

    def ecrire(texte: str, p, couleur, taille: float = 0.42) -> None:
        texte = texte.encode("ascii", "ignore").decode() or "?"
        cv2.putText(toile, texte, (int(p[0]) - 4 * len(texte), int(p[1])), cv2.FONT_HERSHEY_SIMPLEX, taille, couleur, 1, cv2.LINE_AA)

    murs = {m["id"]: m for m in logement["murs"]}
    for m in murs.values():
        cv2.line(toile, px(m["debut"]), px(m["fin"]), (150, 150, 150), max(2, int(m["epaisseur"] * k)))
    for p in logement.get("pieces", []):
        ecrire(habillage.sans_accents(str(p.get("nom", ""))), px(np.mean(np.array(p["contour"], float), axis=0)), (120, 120, 120), 0.36)
    for o in logement.get("ouvertures", []):
        m = murs[o["mur"]]
        a, b = np.array(m["debut"], float), np.array(m["fin"], float)
        t = (b - a) / np.linalg.norm(b - a)
        p0, p1 = a + t * o["position"], a + t * (o["position"] + o["largeur"])
        porte = o["type"] == "porte"
        cv2.line(toile, px(p0), px(p1), ROUGE if porte else BLEU, max(3, int(m["epaisseur"] * k)))
        if porte:
            u, v = px((p0 + p1) / 2)
            ecrire(o["id"], (u, v - 8), ROUGE, 0.5)
    ici, cap = np.array(cam[:2], float), np.radians(cam[3])
    for ecart in (-0.55, 0.0, 0.55):  # le champ de l'appareil, à peu près
        cv2.line(toile, px(ici), px(ici + 1.3 * np.array([np.cos(cap + ecart), np.sin(cap + ecart)])), VERT, 2 if ecart == 0 else 1, cv2.LINE_AA)
    cv2.circle(toile, px(ici), 6, VERT, -1)
    return toile


def preparer(logement_json: Path, cameras_json: Path, sortie: Path, seulement: set[str] | None = None, nom_de_la_liste: str = "liste.json") -> list[dict]:
    """La première lecture : une image par photo, une par porte qu'elle peut montrer. `seulement` : les seules photos à préparer."""
    from preparer_vitrages import agrandir

    logement, fiche = (json.loads(f.read_text(encoding="utf-8")) for f in (logement_json, cameras_json))
    sortie.mkdir(parents=True, exist_ok=True)
    noms = {o["id"]: _entre(logement, o) for o in logement["ouvertures"] if o["type"] == "porte"}
    liste = []
    for nom, d in fiche["cameras"].items():
        if seulement is not None and nom not in seulement:
            continue
        chemin = photo_de(fiche, cameras_json.parent, nom)
        if chemin is None:
            raise SystemExit(f"PLANTÉ : photo introuvable pour {nom}")
        image = lire_image(chemin)
        h, w = image.shape[:2]
        cam = camera_depuis_dict(d["camera"])
        portes = portes_montrees(logement, cam, w, h)

        def contours(vue, k, x0, y0, portes=portes):
            for p in portes:
                if p["contour"]:
                    q = np.round((np.array(p["contour"]) - [x0, y0]) * k).astype(np.int32)
                    cv2.polylines(vue, [q], True, JAUNE, 1, cv2.LINE_AA)
                    cv2.putText(vue, p["porte"], (int(np.clip(q[:, 0].min(), 4, vue.shape[1] - 60)), int(np.clip(q[:, 1].min(), 0, vue.shape[0]) + 18)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, ROUGE, 2, cv2.LINE_AA)
            return vue

        page = agrandir(image, [0, 0, w, h], contours)
        plan = petit_plan(logement, cam, min(page.shape[0], 640))
        cote = np.full((page.shape[0], plan.shape[1], 3), 255, np.uint8)
        cote[:plan.shape[0]] = plan
        ecrire_image(sortie / f"{nom}.jpg", np.hstack([page, cote]))
        for p in portes:
            p["image"], p["entre"] = f"{nom}-{nom_de_fichier(p['porte'])}.jpg", noms[p["porte"]]
            ecrire_image(sortie / p["image"], agrandir(image, p["boite"]))
        liste.append({"photo": nom, "taille": [w, h], "image": f"{nom}.jpg", "portes": [{k: v for k, v in p.items() if k != "contour"} for p in portes]})
        print(f"{nom} : {len(portes)} porte(s) à chercher" + (f" ({', '.join(p['porte'] for p in portes)})" if portes else ""), flush=True)
    (sortie / nom_de_la_liste).write_text(json.dumps({"format": portes_photos.FORMAT, "consigne": portes_photos.consigne_du_tour(), "portes": noms,
                                                      "a_lire": liste}, ensure_ascii=False, indent=1), encoding="utf-8")
    return liste


def _entre(logement: dict, o: dict) -> str:
    from moteur.cinema.navigation import _cotes

    cotes = [p["nom"] if p is not None else "dehors" for p in _cotes(logement, o)[0]]
    return f"{o['largeur']:.2f} m, entre {cotes[0]} et {cotes[1]}"


# ------------------------------------------------------------------------------------------------------- 2. le dessin


def proportion(o: dict, battants: int) -> float:
    """La largeur d'un battant de cette porte, en part de sa hauteur."""
    p = habillage.BATI_PORTE + habillage.JEU_BATTANT
    return (float(o["largeur"]) - 2 * p) / max(1, battants) / (float(o["hauteur"]) - p)


def a_plat(image: np.ndarray, f: dict, o: dict, cam) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Le battant de la fiche `f` vu de face, avec ce qui l'entoure ; et sa place dans l'image rendue (x0, y0, largeur, hauteur)."""
    part = proportion(o, f.get("battants", 1))
    coins = portes_photos.completer_les_coins(f["coins"], f.get("coupee"), part, cam)
    h, w = HAUT_A_PLAT, int(round(HAUT_A_PLAT * part))
    x0, y0 = int(AUTOUR[0] * w), int((AVEC_IMPOSTE if f.get("imposte") else AUTOUR[1]) * h)
    vers = np.array([[x0, y0], [x0 + w, y0], [x0 + w, y0 + h], [x0, y0 + h]], np.float32)
    droit = cv2.warpPerspective(image, cv2.getPerspectiveTransform(np.array(coins, np.float32), vers), (w + 2 * x0, y0 + h + int(AUTOUR[2] * h)),
                                flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(90, 90, 90))  # (hors de la photo : gris)
    return droit, (x0, y0, w, h)


def graduer(vue: np.ndarray, place: tuple[int, int, int, int]) -> np.ndarray:
    """Le battant redressé avec sa règle : de 0 à 100 en largeur et en hauteur (0 = le haut), un trait léger tous les 10."""
    x0, y0, w, h = place
    bord = 34
    hv, wv = vue.shape[:2]
    toile = np.full((hv + 2 * bord, wv + 2 * bord, 3), 255, np.uint8)
    toile[bord:bord + hv, bord:bord + wv] = vue
    traits = toile.copy()
    for c in range(-60, 161, 5):
        dizaine = c % 10 == 0
        x, y = bord + x0 + int(round(c * w / 100)), bord + y0 + int(round(c * h / 100))
        if bord <= x <= bord + wv:
            for y0t, s in ((bord, -1), (bord + hv, 1)):
                cv2.line(toile, (x, y0t), (x, y0t + s * (9 if dizaine else 4)), (0, 0, 0), 1)
            if dizaine:
                cv2.line(traits, (x, bord), (x, bord + hv), JAUNE, 2 if c in (0, 100) else 1)
                for yt in (18, bord + hv + 24):
                    cv2.putText(toile, str(c), (x - 11, yt), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
        if bord <= y <= bord + hv:
            for x0t, s in ((bord, -1), (bord + wv, 1)):
                cv2.line(toile, (x0t, y), (x0t + s * (9 if dizaine else 4), y), (0, 0, 0), 1)
            if dizaine:
                cv2.line(traits, (bord, y), (bord + wv, y), JAUNE, 2 if c in (0, 100) else 1)
                for xt in (1, bord + wv + 8):
                    cv2.putText(toile, str(c), (xt, y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
    zone = (slice(bord, bord + hv), slice(bord, bord + wv))
    toile[zone] = cv2.addWeighted(toile[zone], 0.75, traits[zone], 0.25, 0)
    return toile


def _fiches(logement_json: Path, cameras_json: Path, portes_json: Path):
    """(logement, fiche des photos, lecture, [(photo, fiche de porte, ouverture, image, appareil)] pour chaque battant lu)."""
    logement, fiche, lecture = (json.loads(f.read_text(encoding="utf-8")) for f in (logement_json, cameras_json, portes_json))
    ouvertures, sortie = {o["id"]: o for o in logement["ouvertures"]}, []
    for photo, fiches in (lecture.get("photos") or {}).items():
        lues = [f for f in fiches if f.get("coins") and f.get("porte") in ouvertures]
        chemin = photo_de(fiche, cameras_json.parent, photo) if lues else None
        if lues and chemin is None:
            raise SystemExit(f"PLANTÉ : photo introuvable pour {photo}")
        image = lire_image(chemin) if lues else None
        cam = camera_depuis_dict(fiche["cameras"][photo]["camera"]) if photo in fiche["cameras"] else None
        sortie += [(photo, f, ouvertures[f["porte"]], image, cam) for f in lues]
    return logement, fiche, lecture, sortie


def redresser(logement_json: Path, cameras_json: Path, portes_json: Path, sortie: Path, seulement: set[tuple[str, str]] | None = None) -> int:
    """La seconde lecture. `seulement` : les seules (photo, porte) à redresser."""
    from preparer_vitrages import contraste

    _, _, _, fiches = _fiches(logement_json, cameras_json, portes_json)
    sortie.mkdir(parents=True, exist_ok=True)
    a_lire = []
    for photo, f, o, image, cam in fiches:
        if seulement is not None and (photo, f["porte"]) not in seulement:
            continue
        droit, place = a_plat(image, f, o, cam)
        nom = f"{photo}-{nom_de_fichier(f['porte'])}-a-plat.jpg"
        ecrire_image(sortie / nom, np.hstack([graduer(droit, place), graduer(contraste(droit), place)]))
        a_lire.append({"photo": photo, "porte": f["porte"], "image": nom})
        print(f"{photo} {f['porte']} → {nom}", flush=True)
    (sortie / "dessin.json").write_text(json.dumps({"consigne": portes_photos.consigne_du_dessin(), "a_lire": a_lire}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


# ------------------------------------------------------------------------------------------------------- 3. le contrôle


def dessiner_la_lecture(vue: np.ndarray, place: tuple[int, int, int, int], f: dict) -> np.ndarray:
    """La lecture dessinée sur le battant redressé : panneaux (JAUNE ; vitres : BLEU), rainures, poignée et serrures (ROUGE), encadrement (VERT)."""
    x0, y0, w, h = place
    vue = vue.copy()

    def px(x: float, y: float) -> tuple[int, int]:
        return x0 + int(round(x * w / 100)), y0 + int(round(y * h / 100))

    for p in f.get("panneaux") or []:
        a, b, c, d = p["boite"]
        couleur = BLEU if p["genre"] in portes_photos.VITREES else JAUNE
        cv2.rectangle(vue, px(a, b), px(c, d), couleur, 3)
        colonnes, rangs = p.get("carreaux") or (1, 1)
        for i in range(1, colonnes):
            cv2.line(vue, px(a + (c - a) * i / colonnes, b), px(a + (c - a) * i / colonnes, d), couleur, 2)
        for i in range(1, rangs):
            cv2.line(vue, px(a, b + (d - b) * i / rangs), px(c, b + (d - b) * i / rangs), couleur, 2)
        cv2.putText(vue, p["genre"], (px(a, b)[0] + 8, px(a, b)[1] + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, ROUGE, 2, cv2.LINE_AA)
    r = f.get("rainures") or {}
    for c in r.get("places") or [100 * i / (r["nombre"] + 1) for i in range(1, r.get("nombre", 0) + 1)]:
        cv2.line(vue, *((px(c, 0), px(c, 100)) if r["sens"] == "debout" else (px(0, c), px(100, c))), JAUNE, 2)
    libre = 6 if f.get("gonds") == "droite" else 94  # le bord de la poignée
    if (f.get("poignee") or {}).get("y") is not None:
        cv2.drawMarker(vue, px(libre, f["poignee"]["y"]), ROUGE, cv2.MARKER_CROSS, 40, 3)
    for y in f.get("serrures") or []:
        cv2.circle(vue, px(libre, y), 14, ROUGE, 3)
    if f.get("judas") is not None:
        cv2.circle(vue, px(50, f["judas"]), 10, ROUGE, 3)
    if (f.get("encadrement") or {}).get("largeur"):
        for x in (-f["encadrement"]["largeur"], 100 + f["encadrement"]["largeur"]):
            cv2.line(vue, px(x, 0), px(x, 100), VERT, 3)
    return vue


def controle(logement_json: Path, cameras_json: Path, portes_json: Path, sortie: Path) -> int:
    logement, fiche, lecture, fiches = _fiches(logement_json, cameras_json, portes_json)
    sortie.mkdir(parents=True, exist_ok=True)
    tailles = {photo: (image.shape[1], image.shape[0]) for photo, _, _, image, _ in fiches}
    defauts = portes_photos.controler(lecture, tailles, {o["id"] for o in logement["ouvertures"] if o["type"] == "porte"})
    for d in defauts:
        print(f"DÉFAUT : {d}", flush=True)
    if defauts:
        return 1
    for photo, f, *_ in fiches:
        if portes_photos.a_redresser(f):
            print(f"À LIRE : {photo} {f['porte']} a ses coins, mais pas encore son dessin (« redresser »)", flush=True)
    for photo, f, o, image, cam in fiches:
        droit, place = a_plat(image, f, o, cam)
        ecrire_image(sortie / f"{photo}-{nom_de_fichier(f['porte'])}-controle.jpg",
                     np.hstack([graduer(droit, place), graduer(dessiner_la_lecture(droit, place, f), place)]))
    _, poses = dessin_portes.appliquer(logement, lecture, fiche, images_des_photos(fiche, cameras_json.parent), journal=lambda s: print("   " + s, flush=True))
    print(f"{len(fiches)} battant(s) lu(s) ; {sum(p['statut'] == 'estime' for p in poses)} porte(s) dessinée(s) d'après les photos, "
          f"{sum(p['statut'] == 'ajoute' for p in poses)} supposée(s)", flush=True)
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] in ("redresser", "controle"):
        sys.exit({"redresser": redresser, "controle": controle}[sys.argv[1]](*(Path(a) for a in sys.argv[2:])))
    if len(sys.argv) < 4 or sys.argv[1] in ("redresser", "controle"):
        print(__doc__)
        sys.exit(2)
    preparer(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), set(sys.argv[4:]) or None)
