"""ESSAI (18/12/2026, accord de NT à 23 h 09) : le canapé d'app-004 fabriqué de 4 façons, départagées par toutes les photos.
Étape 1 ici : la photo sans filigrane et le contour lu du meuble, pour chaque vue, dans ..\\atelya\\atelier\\app-004\\fabriques\\essai-plusieurs-photos\\."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RACINE), str(RACINE / "outils" / "atelier")]
import fabriquer as fab  # noqa: E402

L = "app-004"
ICI = fab.ATELIER / L / "fabriques" / "essai-plusieurs-photos"


def vues():
    atelier = json.loads((fab.ATELIER / L / "atelier.json").read_text(encoding="utf-8"))
    import poser_photos_lues as ppl
    sugg = json.loads((fab.ATELIER / L / "objets-des-photos.json").read_text(encoding="utf-8"))
    d = RACINE.parent / "atelya" / "b2" / "semaine" / atelier["essai"] / L
    lus = ppl.objets_des_photos(json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8")), fab.LECTURES / L)
    ppl.joindre_les_decoupes(lus, fab.LECTURES / L)
    o0 = next(o for o in sugg["photo-07"] if o["numero"] == 2)
    for n, k in o0["vues"]:
        yield n, next(o for o in lus[n] if o.get("numero") == k), atelier


if __name__ == "__main__":
    from moteur import filigrane
    from moteur.images import ecrire_image, lire_image
    ICI.mkdir(exist_ok=True)
    planche = []
    for n, o, atelier in vues():
        f = Path(atelier["photos"][n]["fichier"])
        noms = sorted(p.stem for p in f.parent.iterdir() if p.is_file() and p.suffix == f.suffix)
        bgr = filigrane.effacer(lire_image(f), filigrane.des_photos(f.parent, "{nom}" + f.suffix, noms).get(n))
        m = (np.asarray(o["masque"]) > 0).astype(np.uint8) * 255
        print(n, bgr.shape, m.shape, o["boite"], int((m > 0).sum()), flush=True)
        ecrire_image(ICI / f"{n}.png", bgr)
        ecrire_image(ICI / f"{n}-contour.png", m)
        x0, y0, x1, y1 = (int(v) for v in o["boite"])
        x0, y0, x1, y1 = max(0, x0 - 40), max(0, y0 - 40), x1 + 40, y1 + 40
        c, mc = bgr[y0:y1, x0:x1].copy(), m[y0:y1, x0:x1]
        cs, _ = cv2.findContours(mc, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(c, cs, -1, (0, 0, 255), 1)
        k = min(640 / c.shape[1], 480 / c.shape[0])
        c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        t = np.full((480, 640, 3), 255, np.uint8)
        t[:c.shape[0], :c.shape[1]] = c
        cv2.putText(t, n, (10, 470), 0, 0.8, (0, 0, 0), 2)
        planche.append(t)
    ecrire_image(ICI / "planche-contours.jpg", np.vstack([np.hstack(planche[:3]), np.hstack(planche[3:6])]))
