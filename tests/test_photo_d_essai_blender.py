"""La photo d'essai du photographe de Blender se lit par petits carrés (moteur/blender/rendre.en_carres, 7/12/2026).

Ce test lance Blender (sans écran, sans calcul d'image) ; il est sauté si Blender est introuvable."""
import json

import pytest

from moteur.construire import DOSSIER_SCRIPTS, lancer_blender, trouver_blender

pytestmark = pytest.mark.skipif(trouver_blender() is None, reason="Blender introuvable")

SCRIPT = '''
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import rendre
hasard = np.random.default_rng(7)
L, H = 120, 66
# un mur granuleux : 7 points sur 10 n'ont reçu aucun rayon (noir pur), les autres en ont reçu beaucoup ; clarté vraie 0,03
grain = np.where(hasard.random((H, L)) < 0.3, 0.1, 0.0)
image = np.dstack([grain, grain, grain, np.ones((H, L))])
image[:, 90:, 3] = 0.0  # le quart droit : découpé (un meuble)
points = image.reshape(-1, 4)
carres = rendre.en_carres(points, L)
murs_points, murs_carres = points[points[:, 3] > 0.5, 0], carres[carres[:, 3] > 0.5, 0]
json.dump({"mediane_des_points": float(np.median(murs_points)), "mediane_des_carres": float(np.median(murs_carres)),
           "part_points": float((points[:, 3] > 0.5).mean()), "part_carres": float((carres[:, 3] > 0.5).mean()),
           "petite": len(rendre.en_carres(points[:16], 4))}, open(sys.argv[sys.argv.index("--") + 2], "w"))
'''


def test_un_mur_granuleux_garde_sa_vraie_clarte(tmp_path):
    script, sortie = tmp_path / "essai.py", tmp_path / "sortie.json"
    script.write_text(SCRIPT, encoding="utf-8")
    lancer_blender("--python", str(script), "--", str(DOSSIER_SCRIPTS), str(sortie))
    r = json.loads(sortie.read_text(encoding="utf-8"))
    assert r["mediane_des_points"] == 0.0  # le défaut : point par point, ce mur paraissait noir (exposition au plafond)
    assert r["mediane_des_carres"] == pytest.approx(0.03, abs=0.008)  # par carrés : sa vraie clarté
    assert r["part_carres"] == pytest.approx(r["part_points"], abs=0.03)  # la part de mur vue reste la même
    assert r["petite"] == 16  # une image plus petite qu'un carré : rendue telle quelle
