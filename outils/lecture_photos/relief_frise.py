r"""LE RELIEF D'UNE FRISE, PRIS SUR LES PHOTOS (26/12/2026) : la même méthode que pour une rosace (relief_rosace.py), le long d'un mur.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_frise.py morceaux <logement.json> <cameras-photos.json> <moulures-mesurees.json> <sortie> [sejour_1 …]

1. MORCEAUX : pour chaque pièce dont la corniche est mesurée (preparer_moulures.py mesurer), la bande de chaque photo qui la montre, pixel pour pixel (PNG ; gris ailleurs), et
   l'appareil qui l'a prise, à sa place mesurée, comptée depuis le mur (frises.json) : x le long du mur, y vers la pièce, z depuis le plafond. De même, les fenêtres de la pièce
   (leur milieu, vers où elles éclairent, leurs m²). Ni l'adresse, ni le plan n'y sont.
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

import preparer_moulures as pm  # noqa: E402
from moteur import moulures_photos  # noqa: E402
from moteur.images import ecrire_image  # noqa: E402

FORMAT = "frises/0.1"
AU_DELA = (0.25, 0.10)  # m : ce que l'on garde du plafond et du mur, de part et d'autre de la corniche (une photo mal calée la voit parfois 20 cm plus loin)
PAR_COTE = 3  # photos d'un même mur, au plus
NET_MIN, LONG_MIN = 65.0, 0.60  # pixels de la photo par mètre ; m : plus loin, plus court, la frise n'apprend rien


def tout_ce_qu_on_voit(v: pm.Vue, cote: pm.Cote, murs: list) -> dict | None:
    """Le plus long morceau de ce mur dont cette photo montre bien la corniche : {"s0", "s1", "finesse", "note"}."""
    trouves = []
    for s, px in pm.morceaux_vus(v, cote, murs, True):
        bon = np.r_[False, np.asarray(px) > NET_MIN, False].astype(int)
        for i, j in zip(np.nonzero(np.diff(bon) == 1)[0], np.nonzero(np.diff(bon) == -1)[0]):
            if s[j - 1] - s[i] > LONG_MIN:
                net = float(np.mean(px[i:j]))
                trouves.append({"s0": float(s[i]), "s1": float(s[j - 1]), "finesse": net, "note": net * float(s[j - 1] - s[i])})
    return max(trouves, key=lambda b: b["note"], default=None)


def fenetres(logement: dict, cotes: list[pm.Cote]) -> list[dict]:
    """Les fenêtres de cette pièce : le milieu de chacune, vers où elle éclaire, ses mètres carrés. C'est d'elles que vient le jour : sans elles, on ne saurait pas distinguer
    un creux éclairé d'un côté d'une bosse éclairée de l'autre."""
    murs, trouvees = {m["id"]: m for m in logement["murs"]}, []
    for o in logement.get("ouvertures") or []:
        if o["type"] == "porte" or o["mur"] not in murs:
            continue
        m = murs[o["mur"]]
        a, b = (np.array(m[q], float) for q in ("debut", "fin"))
        u = (b - a) / np.linalg.norm(b - a)
        milieu = a + u * (o["position"] + 0.5 * o["largeur"])
        for c in cotes:
            s, dedans = float((milieu - c.a) @ c.u), float((milieu - c.a) @ c.g)
            if 0 < s < c.longueur and -m["epaisseur"] - 0.10 < dedans < 0.05 and abs(float(u @ c.g)) < 0.05:
                trouvees.append({"milieu": np.array([*(c.a + c.u * s), c.pied + o.get("allege", 0.0) + 0.5 * o["hauteur"]]), "vers": c.g, "surface": o["largeur"] * o["hauteur"]})
    return trouvees


def bande(v: pm.Vue, cote: pm.Cote, b: dict, hauteur: float, avancee: float, jours: list[dict] | tuple = ()) -> dict | None:
    """Ce que cette photo montre de la corniche le long de ce morceau de mur : {image, coin, appareil, roulis, long, fenetres}."""
    s = np.linspace(b["s0"], b["s1"], 40)
    dessus, dessous = (v.projeter(cote.de_l_angle(s, t, True))[0] for t in (avancee + AU_DELA[0], -(hauteur + AU_DELA[1])))
    tour = np.concatenate([dessus, dessous[::-1]])
    h, w = v.image.shape[:2]
    x0, y0 = np.maximum(np.floor(tour.min(0)).astype(int) - 2, 0)
    x1, y1 = np.minimum(np.ceil(tour.max(0)).astype(int) + 3, (w, h))
    if x1 - x0 < 30 or y1 - y0 < 10:
        return None
    ici = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(ici, [np.round((tour - (x0, y0)) * 16).astype(np.int32)], 1, shift=4)
    vers = cote.a + cote.u * b["s0"]
    d = v.ici[:2] - vers
    cap = (v.cam[3] - math.degrees(math.atan2(cote.u[1], cote.u[0])) + 180) % 360 - 180
    return {"image": np.where(ici[..., None] > 0, v.image[y0:y1, x0:x1], 128).astype(np.uint8), "coin": [int(x0), int(y0)], "taille": [int(w), int(h)],
            "appareil": [round(float(q), 5) for q in (d @ cote.u, d @ cote.g, v.ici[2] - cote.hsp, cap, *v.cam[4:])], "roulis": round(float(v.roulis), 4),
            "fenetres": [[round(float(q), 3) for q in ((f["milieu"][:2] - vers) @ cote.u, (f["milieu"][:2] - vers) @ cote.g, f["milieu"][2] - cote.hsp,
                                                       math.atan2(f["vers"] @ cote.g, f["vers"] @ cote.u), f["surface"])] for f in jours],
            "debut": round(float(b["s0"]), 3), "long": round(float(b["s1"] - b["s0"]), 3), "finesse": round(float(b["finesse"]), 1)}


def morceaux(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path, seulement: set[str] | None = None) -> list[dict]:
    lecture = moulures_photos.completer(json.loads(moulures_json.read_text(encoding="utf-8")))
    dites = {p: d["corniche"] for p, d in lecture["pieces"].items() if (d.get("corniche") or {}).get("mesure") and (seulement is None or p in seulement)}
    logement, cotes, _, photos, murs = pm._tout(logement_json, cameras_json, {n: q for d in dites.values() for n, q in d["mesure"]["appareils"].items()})
    sortie.mkdir(parents=True, exist_ok=True)
    trouvees = []
    for piece, d in dites.items():
        siens, _ = pm.deplacer(cotes[piece], [], d["mesure"]["murs"])
        profil, vues, par_cote, jours = d["profil"], [], {}, fenetres(logement, siens)
        toutes = [(v, c, b) for v in photos.get(piece, []) for c in siens for b in [tout_ce_qu_on_voit(v, c, murs)] if b]
        for v, c, b in sorted(toutes, key=lambda q: -q[2]["note"]):
            if par_cote.get(c.rang, 0) == PAR_COTE or (q := bande(v, c, b, profil["hauteur"], profil["avancee"], jours)) is None:
                continue
            par_cote[c.rang] = par_cote.get(c.rang, 0) + 1
            nom = f"{piece}-frise-{v.nom}-cote-{c.rang}.png"
            ecrire_image(sortie / nom, q.pop("image"))
            vues.append({"photo": v.nom, "cote": c.rang, "image": nom, **q})
            print(f"{nom} : {q['long']:.2f} m de mur, un pixel de la photo = {1000 / q['finesse']:.1f} mm", flush=True)
        trouvees.append({"piece": piece, "profil": {k: profil[k] for k in ("traits", "hauteur", "avancee")}, "photos": vues})
    (sortie / "frises.json").write_text(json.dumps({"format": FORMAT, "frises": trouvees}, ensure_ascii=False, indent=1), encoding="utf-8")
    return trouvees


if __name__ == "__main__":
    if len(sys.argv) >= 6 and sys.argv[1] == "morceaux":
        morceaux(*(Path(a) for a in sys.argv[2:6]), set(sys.argv[6:]) or None)
    else:
        raise SystemExit(__doc__)
