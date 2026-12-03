r"""LE TISSU DES RIDEAUX, photo contre FILM (29/11/2026) : ce qui différencie le plus les rideaux du film de ceux des photos.

    python pc/verification/mesurer_rideaux_film.py <sortie> app-001=<dossier des vues du film> app-004=<dossier>[,<dossier>…] …

Pour chaque rideau LU sur une photo (son rectangle, lecture des photos) dont la vue du film existe (vue-<photo>.png, tournée au
cadre exact de la photo) : dans le cœur du rectangle (60 % de sa largeur, 70 % de sa hauteur), sur la photo et sur le film,
  - la COULEUR (clarté L, rouge a, jaune b ; écart de couleur entre les deux) ;
  - la clarté du tissu CONTRE LE MUR clair de l'image (le tissu est-il plus sombre que le mur, comme sur la photo ?) ;
  - les PLIS : la force du relief d'un pli à l'autre (écart-type de la clarté en travers du tissu, tendance retirée) et leur
    nombre par mètre de largeur d'image ;
  - le DÉGRADÉ de haut en bas (le jour qui traverse ou éclaire le tissu près de la fenêtre).
Une planche par logement : le rectangle agrandi, photo | film. C'est une MESURE : rien n'est changé.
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
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import poser_photos_lues as ppl  # noqa: E402
from banc_ressemblance import CAS, PC, lire_photo  # noqa: E402

from moteur.images import ecrire_image, lire_image  # noqa: E402


def lab(image: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(image.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)


def mesurer(image: np.ndarray, boite) -> dict | None:
    x0, y0, x1, y1 = (int(v) for v in boite)
    w, h = x1 - x0, y1 - y0
    cx0, cx1 = x0 + int(0.2 * w), x1 - int(0.2 * w)
    cy0, cy1 = y0 + int(0.15 * h), y1 - int(0.15 * h)
    if cx1 - cx0 < 8 or cy1 - cy0 < 20:
        return None
    L = lab(image)
    coeur = L[cy0:cy1, cx0:cx1]
    clair = np.percentile(L[..., 0], 90)  # le mur clair de l'image (son 90e centile de clarté)
    profil = np.median(coeur[..., 0], axis=0)  # la clarté en travers du tissu
    lisse = cv2.GaussianBlur(profil.reshape(1, -1), (0, 0), max(len(profil) / 4, 2)).ravel()
    relief = profil - lisse
    croisements = int(np.sum(np.diff(np.sign(relief - relief.mean())) != 0))
    haut, bas = np.median(coeur[: len(coeur) // 3, :, 0]), np.median(coeur[-len(coeur) // 3:, :, 0])
    return {"L": float(np.median(coeur[..., 0])), "a": float(np.median(coeur[..., 1])), "b": float(np.median(coeur[..., 2])),
            "contre_le_mur": float(np.median(coeur[..., 0]) / max(clair, 1e-6)), "plis": float(relief.std()),
            "plis_nombre": croisements / 2, "degrade": float(haut - bas), "coeur": (cx0, cy0, cx1, cy1)}


def main() -> int:
    sortie = Path(sys.argv[1])
    sortie.mkdir(parents=True, exist_ok=True)
    lignes, bilan = [], {}
    for demande in sys.argv[2:]:
        cas, dossiers = demande.split("=", 1)
        fiche = json.loads(Path(CAS[cas]["fiche"]).read_text(encoding="utf-8"))
        objets = ppl.objets_des_photos(fiche, PC / "lectures-photos" / cas)
        cases = []
        for photo, liste in sorted(objets.items()):
            vue = next((Path(d) / f"vue-{photo}.png" for d in dossiers.split(",") if (Path(d) / f"vue-{photo}.png").is_file()), None)
            if vue is None:
                continue
            # (lire_photo rend la photo en rouge-vert-bleu, lire_image le film en bleu-vert-rouge : tout est mis en rouge-vert-bleu)
            image, film = lire_photo(fiche, photo), cv2.cvtColor(lire_image(vue), cv2.COLOR_BGR2RGB)
            if film.shape[:2] != image.shape[:2]:
                film = cv2.resize(film, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_AREA)
            for o in liste:
                if "rideau" not in str(o.get("sorte", "")) and "voilage" not in str(o.get("sorte", "")):
                    continue
                p, f = mesurer(image, o["boite"]), mesurer(film, o["boite"])
                if p is None or f is None:
                    continue
                ecart = float(np.linalg.norm([p["L"] - f["L"], p["a"] - f["a"], p["b"] - f["b"]]))
                r = {"cas": cas, "photo": photo, "numero": o.get("numero"), "dit": o.get("dit"), "photo_": p, "film": f, "ecart_couleur": ecart}
                lignes.append(r)
                x0, y0, x1, y1 = (int(v) for v in o["boite"])
                m = 30
                a, b = max(0, y0 - m), min(image.shape[0], y1 + m)
                c, d = max(0, x0 - 3 * m), min(image.shape[1], x1 + 3 * m)
                paire = []
                for im, mes in ((image, p), (film, f)):
                    z = cv2.cvtColor(im[a:b, c:d], cv2.COLOR_RGB2BGR)  # (ecrire_image attend du bleu-vert-rouge)
                    cx0, cy0, cx1, cy1 = mes["coeur"]
                    cv2.rectangle(z, (cx0 - c, cy0 - a), (cx1 - c, cy1 - a), (255, 60, 60), 1)
                    k = 380 / z.shape[0]
                    paire.append(cv2.resize(z, (max(1, int(z.shape[1] * k)), 380), interpolation=cv2.INTER_AREA))
                bande = np.full((26, paire[0].shape[1] + paire[1].shape[1] + 6, 3), 255, np.uint8)
                cv2.putText(bande, f"{photo} n{o.get('numero')}  photo | film", (4, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
                cases.append(np.vstack([bande, np.hstack([paire[0], np.full((380, 6, 3), 255, np.uint8), paire[1]])]))
        if cases:
            largeur = max(c.shape[1] for c in cases)
            cases = [np.pad(c, ((0, 8), (0, largeur - c.shape[1]), (0, 0)), constant_values=255) for c in cases]
            rangs = [np.hstack(cases[i:i + 3] + [np.full_like(cases[0], 255)] * (3 - len(cases[i:i + 3]))) for i in range(0, len(cases), 3)]
            ecrire_image(sortie / f"rideaux-{cas}.jpg", np.vstack(rangs))
    print(f"{'vue':22} {'clarté':>13} {'rouge':>11} {'jaune':>11} {'écart':>6} {'contre le mur':>14} {'plis':>10} {'nb plis':>9} {'haut-bas':>11}   (photo → film)")
    for r in lignes:
        p, f = r["photo_"], r["film"]
        print(f"{r['cas'] + ' ' + r['photo'] + ' n' + str(r['numero']):22} {p['L']:5.0f} → {f['L']:4.0f} {p['a']:5.1f} → {f['a']:4.1f} {p['b']:5.1f} → {f['b']:4.1f} "
              f"{r['ecart_couleur']:6.1f} {p['contre_le_mur']:6.2f} → {f['contre_le_mur']:4.2f} {p['plis']:4.1f} → {f['plis']:4.1f} "
              f"{p['plis_nombre']:4.1f} → {f['plis_nombre']:3.1f} {p['degrade']:+5.1f} → {f['degrade']:+5.1f}")
    if lignes:
        moy = lambda cle, qui: float(np.mean([r[qui][cle] for r in lignes]))
        bilan = {"rideaux": len(lignes), "ecart_couleur": float(np.mean([r["ecart_couleur"] for r in lignes])),
                 **{f"{cle}_{qui.strip('_')}": round(moy(cle, qui), 2) for cle in ("L", "a", "b", "contre_le_mur", "plis", "plis_nombre", "degrade")
                    for qui in ("photo_", "film")}}
        print("MOYENNES", json.dumps(bilan, ensure_ascii=False))
    (sortie / "rideaux.json").write_text(json.dumps({"bilan": bilan, "rideaux": [{k: v for k, v in r.items()} for r in lignes]},
                                                    ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
