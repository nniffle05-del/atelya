r"""LE RELIEF D'UNE FRISE, PRIS SUR LES PHOTOS (26/12/2026) : la même méthode que pour une rosace (relief_rosace.py), le long d'un mur.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_frise.py morceaux <logement.json> <cameras-photos.json> <moulures-mesurees.json> <sortie> [plinthes] [sejour_1 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_frise.py relever <dossier des morceaux> <sortie> [sejour_1=haut:0.20 …]
    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\relief_frise.py ajouter <frises-relevees.json> <moulures-mesurees.json> <moulures.json>

1. MORCEAUX : pour chaque pièce dont la corniche est mesurée (preparer_moulures.py mesurer), la bande de chaque photo qui la montre, pixel pour pixel (PNG ; gris ailleurs), et
   l'appareil qui l'a prise, à sa place mesurée, comptée depuis le mur (frises.json) : x le long du mur, y vers la pièce, z depuis le plafond. De même, les fenêtres de la pièce
   (leur milieu, vers où elles éclairent, leurs m², et d'où à où, le long de ce mur, on les voit). Ni l'adresse, ni le plan n'y sont. Avec le mot « plinthes » : la même chose au
   pied des murs, vue comme dans un miroir posé au sol (le sol y tient la place du plafond) : tout ce qui sait lire une corniche lit alors une plinthe.
2. RELEVER : le relief d'un pas de la frise (moteur/relief_frise.py), sur le trait que la lecture en dit porteur (son « motif » : son pas, et « a_relever » ; ou, ici, le nom de la
   ligne où ce trait finit et le pas en mètres). Écrit frises-relevees.json : le profil et son motif relevé ; et une image par frise, à REGARDER : pour chaque photo, le motif
   qu'elle montre (en haut), celui que montrerait la photo de ce relief (en dessous), leur accord. Au-dessous de 0,5 pour plus de la moitié des photos, elle n'est pas « sure ».
3. AJOUTER : ces profils (les surs) dans la lecture des moulures, à poser ensuite comme les autres (poser_moulures_lues.py).
finir_moulures.py enchaîne ces trois commandes avec les autres.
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
from moteur import fidelite_photos, moulures_photos, relief_frise  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402
from moteur.relief_photo import Photo  # noqa: E402

FORMAT = "frises/0.1"
AU_DELA = (0.25, 0.10)  # m : ce que l'on garde du plafond et du mur, de part et d'autre de la corniche (une photo mal calée la voit parfois 20 cm plus loin)
PAR_COTE = 3  # photos d'un même mur, au plus
JAMAIS = (1.0, 0.0)  # d'où à où on voit une fenêtre que l'on ne voit pas
NET_MIN, LONG_MIN = 65.0, 0.60  # pixels de la photo par mètre ; m : plus loin, plus court, la frise n'apprend rien
SURE = 0.5  # l'accord ordinaire des photos entre elles, au moins, pour poser une frise


def tout_ce_qu_on_voit(v: pm.Vue, cote: pm.Cote, murs: list, en_haut: bool = True) -> dict | None:
    """Le plus long morceau de ce mur dont cette photo montre bien la corniche (la plinthe) : {"s0", "s1", "finesse", "note"}."""
    trouves = []
    for s, px in pm.morceaux_vus(v, cote, murs, en_haut):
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


def d_ou_on_la_voit(f: dict, cote: pm.Cote, s0: float, s1: float, murs: list, pas: float = 0.1, pres: float = 0.08) -> tuple[float, float] | None:
    """D'où à où, le long de ce morceau de mur, cette fenêtre l'éclaire : elle lui fait face, et aucun mur ne passe entre eux (une pièce en L)."""
    s = np.arange(s0, s1 + 1e-9, pas)
    vus = []
    for p in cote.point(s, pres, 0.0)[:, :2]:
        d = p - (f["milieu"][:2] + pres * f["vers"])
        vus.append(float(d @ f["vers"]) > 0 and not fidelite_photos.cache_par_un_mur(f["milieu"][:2] + pres * f["vers"], p, murs))
    ici = np.nonzero(vus)[0]
    return (float(s[ici[0]] - s0 - 0.5 * pas), float(s[ici[-1]] - s0 + 0.5 * pas)) if len(ici) else None


def bande(v: pm.Vue, cote: pm.Cote, b: dict, hauteur: float, avancee: float, jours: list[dict] | tuple = (), murs: list | tuple = (), en_haut: bool = True) -> dict | None:
    """Ce que cette photo montre de la corniche le long de ce morceau de mur : {image, coin, appareil, roulis, long, fenetres}. Une plinthe : comme dans un miroir posé au sol."""
    s, signe = np.linspace(b["s0"], b["s1"], 40), 1.0 if en_haut else -1.0
    dessus, dessous = (v.projeter(cote.de_l_angle(s, signe * t, en_haut))[0] for t in (avancee + AU_DELA[0], -(hauteur + AU_DELA[1])))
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
    image, zero, (tangage, f, u0, v0) = np.where(ici[..., None] > 0, v.image[y0:y1, x0:x1], 128).astype(np.uint8), cote.hsp if en_haut else cote.pied, v.cam[4:8]
    if not en_haut:  # (le haut et le bas échangés : l'image, la hauteur de l'appareil, son tangage et son roulis)
        image, y0, tangage, v0 = image[::-1], h - y1, -tangage, h - 1 - v0
    return {"image": image, "coin": [int(x0), int(y0)], "taille": [int(w), int(h)],
            "appareil": [round(float(q), 5) for q in (d @ cote.u, d @ cote.g, signe * (v.ici[2] - zero), cap, tangage, f, u0, v0)], "roulis": round(float(signe * v.roulis), 4),
            "fenetres": [[round(float(q), 3) for q in ((f["milieu"][:2] - vers) @ cote.u, (f["milieu"][:2] - vers) @ cote.g, signe * (f["milieu"][2] - zero),
                                                       math.atan2(f["vers"] @ cote.g, f["vers"] @ cote.u), f["surface"], *(d_ou_on_la_voit(f, cote, b["s0"], b["s1"], murs) or JAMAIS))]
                         for f in jours],
            "debut": round(float(b["s0"]), 3), "long": round(float(b["s1"] - b["s0"]), 3), "finesse": round(float(b["finesse"]), 1)}


def morceaux(logement_json: Path, cameras_json: Path, moulures_json: Path, sortie: Path, seulement: set[str] | None = None, en_haut: bool = True) -> list[dict]:
    lecture, champ = moulures_photos.completer(json.loads(moulures_json.read_text(encoding="utf-8"))), "corniche" if en_haut else "plinthes"
    dites = {p: d[champ] for p, d in lecture["pieces"].items() if (d.get(champ) or {}).get("mesure") and (seulement is None or p in seulement)}
    logement, cotes, _, photos, murs = pm._tout(logement_json, cameras_json, {n: q for d in dites.values() for n, q in d["mesure"]["appareils"].items()})
    sortie.mkdir(parents=True, exist_ok=True)
    trouvees = []
    for piece, d in dites.items():
        siens, portent = pm.deplacer(cotes[piece], [], d["mesure"]["murs"])[0], pm.qui_la_portent(cotes[piece], d)
        profil, vues, par_cote, jours = d["profil"], [], {}, fenetres(logement, siens)
        toutes = [(v, c, b) for v in photos.get(piece, []) for c in siens if c.rang in portent for b in [tout_ce_qu_on_voit(v, c, murs, en_haut)] if b]
        for v, c, b in sorted(toutes, key=lambda q: -q[2]["note"]):
            if par_cote.get(c.rang, 0) == PAR_COTE or (q := bande(v, c, b, profil["hauteur"], profil["avancee"], jours, murs, en_haut)) is None:
                continue
            par_cote[c.rang] = par_cote.get(c.rang, 0) + 1
            nom = f"{piece}-{'frise' if en_haut else 'plinthe'}-{v.nom}-cote-{c.rang}.png"
            ecrire_image(sortie / nom, q.pop("image"))
            vues.append({"photo": v.nom, "cote": c.rang, "image": nom, **q})
            print(f"{nom} : {q['long']:.2f} m de mur, un pixel de la photo = {1000 / q['finesse']:.1f} mm", flush=True)
        trouvees.append({"piece": piece, "quoi": champ, "profil": {k: profil[k] for k in ("traits", "hauteur", "avancee")}, "photos": vues})
    (sortie / "frises.json").write_text(json.dumps({"format": FORMAT, "frises": trouvees}, ensure_ascii=False, indent=1), encoding="utf-8")
    return trouvees


def lire_les_bandes(dossier: Path, f: dict) -> list[relief_frise.Morceau]:
    """Les bandes d'une corniche, écrites par `morceaux`."""
    sorties = []
    for p in f["photos"]:
        image = lire_image(dossier / p["image"])
        photo = Photo(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), tuple(p["coin"]), list(p["appareil"]), float(p["roulis"]), np.all(image == 128, -1))
        sorties.append(relief_frise.Morceau(photo, (0.0, float(p["long"])), f"{p['photo']} cote {p['cote']}", [tuple(q) for q in p["fenetres"]]))
    return sorties


def a_relever(lecture: dict) -> bool:
    """Cette lecture des moulures dit-elle une frise dont le relief est à prendre sur les photos ?"""
    return any((t.get("motif") or {}).get("a_relever") for d in lecture["pieces"].values() for t in ((d.get("corniche") or {}).get("profil") or {}).get("traits") or [])


def ou_est_la_frise(profil: dict, dite: str | None = None) -> tuple[int, float] | None:
    """(le rang du trait qui porte la frise, son pas à peu près) : ce que l'on en dit (« haut:0.20 » : le trait qui finit à la ligne « haut »), sinon le motif de la lecture ; de
    plusieurs, celui qui est à relever."""
    if dite:
        ligne, _, pas = dite.partition(":")
        return [t.get("au_bout") for t in profil["traits"]].index(ligne), float(pas)
    portes = [(not t["motif"].get("a_relever"), k, float(t["motif"]["pas"])) for k, t in enumerate(profil["traits"]) if (t.get("motif") or {}).get("pas")]
    return min(portes)[1:] if portes else None


def planche(frise: relief_frise.Frise, large: int = 1500, haut: int = 125) -> np.ndarray:
    """À regarder, comme on les voit de la pièce, le plafond en haut : pour chaque photo, le motif qu'elle montre puis celui que montrerait la photo de ce relief ; enfin le relief."""
    def image(q, dit=None):
        q = cv2.resize(np.clip(128 + 48 * np.hstack([q, q]) / max(float(q.std()), 1e-9), 0, 255).astype(np.uint8)[::-1, ::-1], (large, haut), interpolation=cv2.INTER_CUBIC)
        if dit:
            cv2.putText(q, dit, (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 255, 2, cv2.LINE_AA)
        return q

    trait = np.full((8, large), 255, np.uint8)
    rangs = [q for nom, vu, dit, accord in frise.comparer() for q in (image(vu, f"{nom} : accord {accord:.2f}"), image(dit), trait)]
    return np.vstack([*rangs, image(frise.relief - frise.relief.mean())])


def relever(dossier: Path, sortie: Path, dites: dict[str, str] | None = None) -> list[dict]:
    """Voir en tête (2)."""
    sortie.mkdir(parents=True, exist_ok=True)
    relevees = []
    for f in json.loads((dossier / "frises.json").read_text(encoding="utf-8"))["frises"]:
        dite = (dites or {}).get(f["piece"])
        if (ou := ou_est_la_frise(f["profil"], dite)) is None or not (dite or f["profil"]["traits"][ou[0]]["motif"].get("a_relever")):
            continue  # (une frise d'un genre connu garde le dessin de son genre)
        (rang, pas), siens = ou, lire_les_bandes(dossier, f)
        coupe, zone = relief_frise.lieu_du_trait(f["profil"], rang)
        print(f"{f['piece']} : {len(siens)} bande(s)", flush=True)
        try:
            frise = relief_frise.relever(siens, coupe, zone, pas, lambda *a: print("  ", *a, flush=True))
        except ValueError as e:
            print(f"{f['piece']} : {e} ; PAS SURE : elle ne sera pas posée", flush=True)
            continue
        motif, creux = relief_frise.ecrire(frise)
        sure = bool(np.median([*frise.accords.values()]) >= SURE)
        relevees.append({"piece": f["piece"], "profil": relief_frise.poser(f["profil"], rang, motif, creux), "sure": sure,
                         "accords": {k: round(a, 2) for k, a in frise.accords.items()}, "ecartees": frise.ecartees})
        ecrire_image(sortie / f"frise-{f['piece']}.png", planche(frise))
        print(f"{f['piece']} : un motif tous les {1000 * frise.pas:.0f} mm, {1000 * motif['relief']:.0f} mm de relief ; accord de chaque photo avec les autres : "
              + ", ".join(f"{k} {a:.2f}" for k, a in frise.accords.items()) + (f" ; écartées : {', '.join(frise.ecartees)}" if frise.ecartees else "") + ("" if sure else " ; PAS SURE : elle ne sera pas posée"), flush=True)
    (sortie / "frises-relevees.json").write_text(json.dumps({"format": "frises-relevees/0.1", "frises": relevees}, ensure_ascii=False, indent=1), encoding="utf-8")
    return relevees


def ajouter(relevees_json: Path, mesurees_json: Path, sortie: Path) -> int:
    """Voir en tête (3). Les pièces à qui la lecture donne le même profil reçoivent la même frise."""
    lecture, combien = json.loads(mesurees_json.read_text(encoding="utf-8")), 0
    for r in json.loads(relevees_json.read_text(encoding="utf-8"))["frises"]:
        if not r.get("sure", True):
            continue
        avant = json.dumps(moulures_photos.completer(lecture)["pieces"][r["piece"]]["corniche"]["profil"], sort_keys=True)
        for d in lecture["pieces"].values():
            if (d.get("corniche") or {}).get("profil") and json.dumps(d["corniche"]["profil"], sort_keys=True) == avant:
                d["corniche"]["profil"], combien = r["profil"], combien + 1
    sortie.write_text(json.dumps(lecture, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{combien} corniche(s) à frise relevée dans {sortie}", flush=True)
    return combien


if __name__ == "__main__":
    if len(sys.argv) >= 6 and sys.argv[1] == "morceaux":
        morceaux(*(Path(a) for a in sys.argv[2:6]), {*sys.argv[6:]} - {"plinthes"} or None, "plinthes" not in sys.argv[6:])
    elif len(sys.argv) >= 4 and sys.argv[1] == "relever":
        relever(Path(sys.argv[2]), Path(sys.argv[3]), dict(a.split("=", 1) for a in sys.argv[4:]))
    elif len(sys.argv) == 5 and sys.argv[1] == "ajouter":
        ajouter(*(Path(a) for a in sys.argv[2:]))
    else:
        raise SystemExit(__doc__)
