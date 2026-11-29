r"""LES PLIS DES RIDEAUX, planche photo | film d'avant | film d'aujourd'hui (29/11/2026), un rideau par case, agrandi.

    python pc/verification/planche_plis_rideaux.py <sortie> <titre avant> <titre après> app-001=<vues avant>,<vues après> app-004=<vues avant>,<vues après> …

Pour chaque rideau LU sur une photo dont les deux vues du film existent (vue-<photo>.png, au cadre de la photo) : son rectangle
agrandi sur la photo et sur les deux films, avec la FORCE DES PLIS mesurée de la même façon sur les trois (le relief de la
clarté en travers du tissu : pc/verification/mesurer_rideaux_film.mesurer). Une planche par logement + le tableau des chiffres.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "atelya"))
sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import poser_photos_lues as ppl  # noqa: E402
from banc_ressemblance import CAS, PC, lire_photo  # noqa: E402
from mesurer_rideaux_film import mesurer  # noqa: E402

from moteur.images import ecrire_image, lire_image  # noqa: E402

HAUT = 520


def main() -> int:
    sortie = Path(sys.argv[1])
    sortie.mkdir(parents=True, exist_ok=True)
    titres = ("la photo du client", sys.argv[2], sys.argv[3])
    lignes = []
    for demande in sys.argv[4:]:
        cas, dossiers = demande.split("=", 1)
        avant, apres = (Path(d) for d in dossiers.split(","))
        fiche = json.loads(Path(CAS[cas]["fiche"]).read_text(encoding="utf-8"))
        objets = ppl.objets_des_photos(fiche, PC / "lectures-photos" / cas)
        cases = []
        for photo, liste in sorted(objets.items()):
            if not ((avant / f"vue-{photo}.png").is_file() and (apres / f"vue-{photo}.png").is_file()):
                continue
            image = lire_photo(fiche, photo)
            films = []
            for d in (avant, apres):
                f = cv2.cvtColor(lire_image(d / f"vue-{photo}.png"), cv2.COLOR_BGR2RGB)
                if f.shape[:2] != image.shape[:2]:
                    f = cv2.resize(f, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_AREA)
                films.append(f)
            for o in liste:
                sorte = str(o.get("sorte", ""))
                if "rideau" not in sorte and "voilage" not in sorte:
                    continue
                # (la lecture range les voilages parmi les « rideaux » ; ses mots commencent alors par « voilage »)
                sorte = "voilage" if "voilage" in sorte or str(o.get("dit") or "").strip().lower().startswith("voilage") else "rideau"
                mesures = [mesurer(im, o["boite"]) for im in (image, *films)]
                if any(m is None for m in mesures):
                    continue
                lignes.append({"cas": cas, "photo": photo, "numero": o.get("numero"), "sorte": sorte, "dit": o.get("dit"),
                               "plis": [m["plis"] for m in mesures], "nombre": [m["plis_nombre"] for m in mesures],
                               "L": [m["L"] for m in mesures]})
                x0, y0, x1, y1 = (int(v) for v in o["boite"])
                marge = max(40, int(0.5 * (x1 - x0)))
                a, b = max(0, y0 - 40), min(image.shape[0], y1 + 30)
                c, d = max(0, x0 - marge), min(image.shape[1], x1 + marge)
                trio = []
                for im, m, titre in zip((image, *films), mesures, titres):
                    z = cv2.cvtColor(im[a:b, c:d], cv2.COLOR_RGB2BGR)  # (ecrire_image attend du bleu-vert-rouge)
                    k = HAUT / z.shape[0]
                    z = cv2.resize(z, (max(1, int(z.shape[1] * k)), HAUT), interpolation=cv2.INTER_CUBIC)
                    bandeau = np.full((44, z.shape[1], 3), 255, np.uint8)
                    cv2.putText(bandeau, titre, (4, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 1, cv2.LINE_AA)
                    cv2.putText(bandeau, f"plis {m['plis']:.1f}", (4, 37), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 160), 1, cv2.LINE_AA)
                    trio += [np.vstack([bandeau, z]), np.full((HAUT + 44, 6, 3), 255, np.uint8)]
                trio = np.hstack(trio[:-1])
                tete = np.full((26, trio.shape[1], 3), 235, np.uint8)
                cv2.putText(tete, f"{cas} {photo} n{o.get('numero')} ({sorte})", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
                cases.append(np.vstack([tete, trio]))
        if cases:
            # rangées d'environ 2 000 points de large
            rangs, rang = [], []
            for c in cases:
                if rang and sum(x.shape[1] + 20 for x in rang) + c.shape[1] > 2000:
                    rangs.append(rang)
                    rang = []
                rang.append(c)
            rangs.append(rang)
            images = [np.hstack([np.pad(x, ((0, 0), (0, 20), (0, 0)), constant_values=255) for x in r]) for r in rangs]
            largeur = max(i.shape[1] for i in images)
            images = [np.pad(i, ((0, 14), (0, largeur - i.shape[1]), (0, 0)), constant_values=255) for i in images]
            ecrire_image(sortie / f"plis-{cas}.jpg", np.vstack(images))
    print(f"{'rideau':34} {'plis : photo':>13} {'avant':>7} {'après':>7}   {'nombre : photo':>15} {'avant':>6} {'après':>6}")
    for r in lignes:
        print(f"{r['cas'] + ' ' + r['photo'] + ' n' + str(r['numero']) + ' ' + r['sorte'][:9]:34} {r['plis'][0]:13.1f} {r['plis'][1]:7.1f} {r['plis'][2]:7.1f}   "
              f"{r['nombre'][0]:15.1f} {r['nombre'][1]:6.1f} {r['nombre'][2]:6.1f}")
    for nom, garde in (("rideaux épais", lambda r: "voilage" not in r["sorte"]), ("voilages", lambda r: "voilage" in r["sorte"]), ("tous", lambda r: True)):
        choisis = [r for r in lignes if garde(r)]
        if choisis:
            m = np.mean([r["plis"] for r in choisis], axis=0)
            print(f"MOYENNE {nom} ({len(choisis)}) : plis photo {m[0]:.1f}, avant {m[1]:.1f}, après {m[2]:.1f}")
    (sortie / "plis.json").write_text(json.dumps(lignes, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
