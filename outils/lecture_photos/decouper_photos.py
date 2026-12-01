r"""DÉCOUPER LES MEUBLES DE CHAQUE PHOTO (semaine en autonomie, 30/11/2026) : le contour exact de chaque rectangle du détecteur.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\decouper_photos.py <fiche des photos placées> <dossier de lecture>
        [--variante large|base_plus] [--appareil cpu|cuda] [--refaire] [--controle <dossier d'images>]

Pourquoi : voir moteur/masques.py. Pour chaque photo de la fiche qui a ses rectangles numérotés (<dossier de lecture>\envoi\
<photo>.json), le découpeur (moteur/sam2.py, SAM 2.1) regarde la photo UNE fois, puis rend le masque de chaque rectangle. Tout
est rangé dans <dossier de lecture>\masques\<photo>.npz. Une photo déjà découpée n'est pas refaite (sauf --refaire, ou si ses
rectangles ont changé depuis). Compter ~1 s par photo sur la carte graphique, ~15 s sur le processeur.

--controle : écrit aussi, pour chaque photo, l'image « photo + découpes en couleur » à REGARDER.
Ne pose rien et ne change rien au logement : la pose (poser_photos_lues.py) et le choix des meubles « qui ressemblent »
(outils\habillage\meubles_ressemblants.py) prennent ces découpes quand elles existent.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import masques  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402


def image_de_controle(rgb: np.ndarray, liste: list[dict], decoupes: dict[int, dict]) -> np.ndarray:
    import cv2

    image = rgb[:, :, ::-1].copy()
    for k, o in enumerate(liste):
        d = decoupes.get(int(o["numero"]))
        if d is None:
            continue
        teinte = np.array(cv2.cvtColor(np.uint8([[[(37 * k) % 180, 200, 255]]]), cv2.COLOR_HSV2BGR)[0, 0], float)
        bon = masques.sur(d, o["boite"])
        m = d["masque"]
        image[m] = (0.55 * image[m] + 0.45 * teinte).astype(np.uint8)
        contours, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(image, contours, -1, [int(c) for c in teinte], 2 if bon else 1)
        x0, y0 = int(o["boite"][0]), int(o["boite"][1])
        cv2.putText(image, f"{o['numero']} {d['note']:.2f}" + ("" if bon else " (non)"), (x0 + 3, y0 + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(image, f"{o['numero']} {d['note']:.2f}" + ("" if bon else " (non)"), (x0 + 3, y0 + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (255, 255, 255), 1, cv2.LINE_AA)
    return image


def main() -> int:
    ap = argparse.ArgumentParser(description="Le masque exact de chaque rectangle de chaque photo (SAM 2.1)")
    ap.add_argument("fiche", type=Path, help="cameras-photos.json (dit où sont les photos)")
    ap.add_argument("lecture", type=Path, help="dossier de la lecture (envoi\\<photo>.json) ; les découpes vont dans masques\\")
    ap.add_argument("--variante", default="large", choices=("large", "base_plus"))
    ap.add_argument("--appareil", default=None, help="cpu ou cuda (défaut : la carte graphique si elle est là)")
    ap.add_argument("--refaire", action="store_true")
    ap.add_argument("--controle", type=Path)
    a = ap.parse_args()
    for f in (a.fiche, a.lecture / "envoi"):
        if not f.exists():
            print(f"PLANTÉ : introuvable : {f}", flush=True)
            return 2
    fiche = json.loads(a.fiche.read_text(encoding="utf-8"))
    dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    noms = [n for groupe in ("cameras", "incertaines", "a_verifier") for n in (fiche.get(groupe) or {})]
    a_faire = []
    lecture_f = a.lecture / "lecture.json"
    lues = json.loads(lecture_f.read_text(encoding="utf-8")).get("photos", {}) if lecture_f.is_file() else {}
    for nom in noms:
        liste_f, sortie = a.lecture / "envoi" / f"{nom}.json", a.lecture / "masques" / f"{nom}.npz"
        if not liste_f.is_file():
            continue
        # à refaire si un rectangle voulu n'a pas SA découpe (rectangles du détecteur changés, objets « manquants » ajoutés ou
        # déplacés par une nouvelle lecture) — depuis le 1/12/2026 ; avant : la date du fichier, et pas de « manquants »
        voulus = masques.rectangles_a_decouper(json.loads(liste_f.read_text(encoding="utf-8")), lues.get(nom))
        faites = masques.lire(a.lecture / "masques", nom)
        if a.refaire or any(n not in faites or not masques.meme_boite(faites[n].get("boite"), b) for n, b in voulus.items()):
            a_faire.append((nom, liste_f, sortie))
    print(f"{len(noms)} photos, {len(a_faire)} à découper → {a.lecture / 'masques'}", flush=True)
    if not a_faire and not a.controle:
        return 0
    decoupeur = None
    debut = time.time()
    for nom, liste_f, sortie in a_faire:
        if decoupeur is None:
            from moteur import sam2

            decoupeur = sam2.charger(a.variante, a.appareil)
        rgb = lire_image(dossier / modele.format(nom=nom))[:, :, ::-1]
        liste = json.loads(liste_f.read_text(encoding="utf-8"))
        etat = decoupeur.preparer(np.ascontiguousarray(rgb))
        voulus = masques.rectangles_a_decouper(liste, lues.get(nom))
        decoupes = {n: {**decoupeur.decouper(etat, b), "boite": b} for n, b in voulus.items()}
        masques.ecrire(sortie, rgb.shape[:2], decoupes)
        bons = sum(1 for n, b in voulus.items() if masques.sur(decoupes[n], b))
        ajoutes = sum(1 for n in voulus if n < 0)
        print(f"  {nom} : {len(voulus)} rectangles (dont {ajoutes} ajoutés par la lecture), {bons} découpes utilisables", flush=True)
    if a_faire:
        print(f"découpé en {time.time() - debut:.0f} s", flush=True)
    if a.controle:
        for nom in noms:
            liste_f = a.lecture / "envoi" / f"{nom}.json"
            decoupes = masques.lire(a.lecture / "masques", nom)
            if not liste_f.is_file() or not decoupes:
                continue
            rgb = lire_image(dossier / modele.format(nom=nom))[:, :, ::-1]
            a.controle.mkdir(parents=True, exist_ok=True)
            ecrire_image(a.controle / f"{nom}-decoupes.jpg", image_de_controle(rgb, json.loads(liste_f.read_text(encoding="utf-8")), decoupes))
        print(f"images de contrôle : {a.controle}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
