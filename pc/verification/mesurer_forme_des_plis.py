r"""LA FORME DES PLIS DES RIDEAUX, sur le papier (29/11/2026) : ce que la maquette pose vraiment, sans Blender ni film.

    python pc/verification/mesurer_forme_des_plis.py [<dossier de la collection>]

Pour chaque sorte de tissu de la collection (moteur/modeles/rideaux, ou le dossier donné), puis pour des pans de tailles
courantes tels que la maquette les découpe (moteur/blender/tissus.nappe) : le PAS des plis (distance entre deux creux), leur
PROFONDEUR (du creux au dos), la PENTE du tissu (plus elle est forte, plus le pli se voit), la largeur du pan à la tringle, au
milieu et en bas. C'est une mesure de FORME : ce que l'on en voit se juge dans le film (mesurer_rideaux_film.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.blender import tissus  # noqa: E402

PANS = (("Rideau_O6_d", 0.50, 0.97, "rideaux", "ramassé, 0,47 m (chambre d'app-004)"),
        ("Rideau_O4_g", -0.90, -0.65, "rideaux", "ramassé, 0,25 m (séjour d'app-004)"),
        ("Rideau_O2_g", -1.60, -0.92, "rideaux_tires", "tiré, 0,68 m (chambre d'app-001)"),
        ("Rideau_O2_d", 0.70, 1.64, "rideaux_tires", "tiré, 0,94 m (chambre d'app-001)"),
        ("Voilage_O11", -1.10, 1.10, "voilage", "voilage, 2,20 m"),
        ("Voilage_O1", -1.60, 1.60, "voilage", "voilage, 3,20 m"))


def plis_d_une_ligne(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """(pas des plis en cm, profondeur creux-dos en cm, pente médiane) d'une ligne horizontale du tissu."""
    ordre = np.argsort(x)
    x, y = x[ordre], y[ordre]
    grille = np.arange(x[0], x[-1], 0.002)
    yg = np.interp(grille, x, y)
    large = max(3, int(0.30 / 0.002) | 1)
    centre = yg - np.convolve(np.pad(yg, large // 2, mode="edge"), np.ones(large) / large, "valid")
    creux = [i for i in range(2, len(centre) - 2) if centre[i] < centre[i - 1] and centre[i] <= centre[i + 1]
             and centre[i] < -0.25 * centre.std()]
    garde = []  # deux creux à moins de 2 cm : le même
    for i in creux:
        if not garde or grille[i] - grille[garde[-1]] > 0.02:
            garde.append(i)
    pas = float(np.median(np.diff(grille[garde]))) if len(garde) > 2 else float("nan")
    profondeur = float(np.percentile(yg, 95) - np.percentile(yg, 5))
    pente = float(np.median(np.abs(np.diff(yg)) / 0.002))
    return pas * 100, profondeur * 100, pente


def main() -> int:
    if len(sys.argv) > 1:
        tissus.COLLECTION = Path(sys.argv[1]).resolve()
        tissus._bandes.clear()
    print(f"collection : {tissus.COLLECTION}")
    for nom, x0, x1, sorte, dit in PANS:
        n = tissus.nappe(nom, x0, x1, 0.16, 0.01, 2.6, sorte)
        if n is None:
            print(f"{dit:40} : pas de bande")
            continue
        lignes = n["x"].shape[0]
        haut = int(np.argmin(np.abs(n["z"].mean(axis=1) - 2.56)))
        milieu = int(np.argmin(np.abs(n["z"].mean(axis=1) - 1.3)))
        bas = int(np.argmin(np.abs(n["z"].mean(axis=1) - 0.3)))
        m = [plis_d_une_ligne(n["x"][i], n["y"][i]) for i in (haut, milieu, bas)]
        print(f"{dit:40} : {n['x'].shape[1]} x {lignes} points ; largeur tringle {np.ptp(n['x'][0]):.2f} / milieu {np.ptp(n['x'][milieu]):.2f} / bas {np.ptp(n['x'][bas]):.2f} m")
        for ou, (pas, prof, pente) in zip(("sous la tringle", "à mi-hauteur", "en bas"), m):
            print(f"      {ou:16} pas {pas:5.1f} cm, profondeur {prof:4.1f} cm, pente {pente:4.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
