"""ESSAI : contrôle de la mesure. Vert = le vrai contour seul, rouge = le modèle seul, jaune = les deux ; et la meilleure note
quand le canapé doit suivre son mur (180°)."""
import json
import math
import sys
import cv2
import numpy as np
import essai_vues_juger as j
from moteur.images import ecrire_image

vues, _ = j.preparer()
notes = json.loads((j.ICI / "notes.json").read_text(encoding="utf-8"))
lignes = []
for nom in sys.argv[1:]:
    r = notes[nom]
    p, dims = j.points_du_glb(r["fichier"])
    w = j.poser(p, (r["x"], r["y"], math.radians(r["angle_deg"]), r["echelle"]))
    cases = []
    for v in vues:
        s, t = v.silhouette(w, 1), v.vrai[1]
        im = np.zeros((*t.shape, 3), np.uint8)
        im[~v.compte[1]] = 70
        im[t & ~s], im[s & ~t], im[s & t] = (0, 200, 0), (0, 0, 230), (0, 220, 220)
        im = cv2.resize(im, (400, 266), interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{v.nom} {r['par_photo'][v.nom]:.2f}", (8, 24), 0, 0.7, (255, 255, 255), 2)
        cases.append(im)
    lignes.append(np.hstack(cases))
    # chaque photo seule : jusqu'où peut-elle monter ? (si une photo reste basse même seule, c'est la forme ; sinon, c'est l'appareil)
    print(nom, {v.nom: round(j.chercher(p, dims, [v], (r["x"], r["y"]), largeur=max(r["taille_m"][:2]), angles=8)[0], 2) for v in vues if v.nom in ("photo-04", "photo-03", "photo-07")}, flush=True)
ecrire_image(j.ICI / "controle-de-la-mesure.png", np.vstack(lignes))
