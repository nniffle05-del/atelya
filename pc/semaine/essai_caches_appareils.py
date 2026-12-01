r"""ESSAI (1/12/2026) : l'affinage des appareils refait en ÉCARTANT les volumes bâtis absents du plan que la lecture désigne.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\essai_caches_appareils.py <chaîne d'un logement> <dossier de lecture> [--corrige <cameras à la main>]

Pourquoi : sur app-001 les appareils calés par Atelya sont à 0,7 m (médiane) et jusqu'à 2-3 m du relevé à la main ; hypothèse :
la cloison bleue du séjour, absente du plan, est prise pour un mur. Ici on repart de l'appareil du CALAGE de chaque photo
(« affine.avant » de cameras-photos-seul.json) et on refait l'affinage deux fois : comme en service, puis avec les rectangles
« caisson » de la lecture écartés. Rien n'est écrit dans la chaîne. Écart de chaque appareil au relevé à la main (--corrige).
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import affiner_appareils as aa  # noqa: E402
from moteur import caler_photos as cp  # noqa: E402
from moteur import fuites, moge  # noqa: E402
from moteur.images import lire_image  # noqa: E402

ABSENTS_DU_PLAN = ("caisson",)


def caches_lus(lecture: dict, dossier: Path) -> dict[str, list]:
    """{photo: rectangles} de ce que la lecture dit être un volume bâti absent du plan (numérotés ou « manquants »)."""
    sortie = {}
    for nom, f in (lecture.get("photos") or {}).items():
        liste_f = dossier / "envoi" / f"{nom}.json"
        boites = {str(o["numero"]): o["boite"] for o in json.loads(liste_f.read_text(encoding="utf-8"))} if liste_f.is_file() else {}
        r = [boites[k] for k, o in (f.get("objets") or {}).items() if o.get("sorte") in ABSENTS_DU_PLAN and k in boites]
        r += [o["boite"] for o in f.get("manquants") or [] if o.get("sorte") in ABSENTS_DU_PLAN and o.get("boite")]
        if r:
            sortie[nom] = r
    return sortie


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("chaine", type=Path)
    ap.add_argument("lecture", type=Path)
    ap.add_argument("--corrige", type=Path)
    a = ap.parse_args()
    import torch

    from moteur.pas_du_sol import charger as charger_pds

    fiche = json.loads((a.chaine / "cameras-photos-seul.json").read_text(encoding="utf-8"))
    logement = json.loads((a.chaine / "logement-depart.json").read_text(encoding="utf-8"))
    logement = logement.get("logement", logement)
    lecture = json.loads((a.lecture / "lecture.json").read_text(encoding="utf-8"))
    corrige = json.loads(a.corrige.read_text(encoding="utf-8"))["cameras"] if a.corrige else {}
    caches = caches_lus(lecture, a.lecture)
    print("volumes absents du plan dits par la lecture :", {n: len(r) for n, r in caches.items()})
    dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    photos = {n: cv2.cvtColor(lire_image(dossier / modele.format(nom=n)), cv2.COLOR_BGR2RGB) for n in fiche["cameras"]}
    appareil = "cuda" if torch.cuda.is_available() else "cpu"
    reseau = moge.charger(appareil)
    owl = charger_pds(appareil, avec_dino=False).owl
    zoom = fuites.zoom_du_lot({n: {**fuites.mesurer(rgb), "largeur": rgb.shape[1]} for n, rgb in photos.items()})
    mesures = {n: cp.mesurer(reseau, photos[n]) for n in photos}

    def refaire(caches_de):
        cameras = copy.deepcopy(fiche["cameras"])
        for d in cameras.values():
            if d.get("affine", {}).get("avant"):
                d["camera"] = dict(d["affine"]["avant"])
        bilan = aa.affiner_les_appareils(logement, photos, cameras, mesures, owl=owl, zoom_du_lot=zoom, journal=lambda *_: None, caches_de=caches_de)
        return cameras, bilan

    def ecart(d, n):
        if n not in corrige:
            return None
        c, v = d["camera"], corrige[n]["camera"]
        return math.hypot(c["x"] - v["x"], c["y"] - v["y"]), (c["cap"] - v["cap"] + 180) % 360 - 180

    sans, b_sans = refaire(None)
    avec, b_avec = refaire(caches)
    e_s, e_a = [], []
    for n in sorted(fiche["cameras"]):
        s, v = ecart(sans[n], n), ecart(avec[n], n)
        if s is None:
            continue
        e_s.append(s[0]); e_a.append(v[0])
        marque = " <-- volume écarté" if n in caches else ""
        print(f"  {n} : en service {s[0]:.2f} m, cap {s[1]:+.0f}° ({b_sans.get(n)}) | volumes écartés {v[0]:.2f} m, cap {v[1]:+.0f}° ({b_avec.get(n)}){marque}")
    if e_s:
        print(f"médiane {np.median(e_s):.2f} -> {np.median(e_a):.2f} m ; au pire {max(e_s):.2f} -> {max(e_a):.2f} m ; "
              f"photos concernées : {np.mean([e for e, n in zip(e_s, sorted(n for n in fiche['cameras'] if n in corrige)) if n in caches]):.2f} -> "
              f"{np.mean([e for e, n in zip(e_a, sorted(n for n in fiche['cameras'] if n in corrige)) if n in caches]):.2f} m (moyenne)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
