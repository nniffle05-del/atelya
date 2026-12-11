"""Le fer d'un garde-corps est rempli là où est le FER, même quand deux boucles du motif se touchent (11/12/2026).

Le défaut : un motif mis au trait a souvent deux trous qui se touchent en un point, ou un trou qui touche le contour ;
l'ancienne mise en triangles remplissait alors les VIDES et laissait le fer vide (app-005 : barreaux blancs sur panneaux
gris, le contraire de la photo). Ce test lance Blender (sans écran, sans calcul d'image) ; il est sauté si Blender est
introuvable."""
import json

import pytest

from moteur.construire import DOSSIER_SCRIPTS, lancer_blender, trouver_blender

pytestmark = pytest.mark.skipif(trouver_blender() is None, reason="Blender introuvable")

# un panneau carré de 1 m ; deux trous en losange qui se touchent par une pointe, un troisième qui touche le bord du bas
CONTOUR = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
TROUS = [[(0.2, 0.5), (0.35, 0.35), (0.5, 0.5), (0.35, 0.65)],
         [(0.5, 0.5), (0.65, 0.35), (0.8, 0.5), (0.65, 0.65)],
         [(0.5, 0.0), (0.6, 0.1), (0.5, 0.2), (0.4, 0.1)]]
FER = 1.0 - 0.045 - 0.045 - 0.02  # m2 : le carré moins ses trois trous
EPAISSEUR = 0.014

SCRIPT = '''
import json, sys
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import bmesh
import ferronneries
f = json.load(open(sys.argv[sys.argv.index("--") + 2], encoding="utf-8"))
maillage = ferronneries._maillage("essai", f)
bm = bmesh.new()
bm.from_mesh(maillage)
faces = sum(p.calc_area() for p in bm.faces if abs(p.normal.y) > 0.99)  # le garde-corps est le long de x : ses faces regardent y
trous = [(0.35, 0.5), (0.65, 0.5), (0.5, 0.1)]  # le milieu de chaque trou : aucune face ne doit le couvrir
bouches = 0
for x, z in trous:
    for p in bm.faces:
        if abs(p.normal.y) > 0.99:
            a, b, c = [v.co for v in p.verts][:3]
            d1 = (x - b.x) * (a.z - b.z) - (a.x - b.x) * (z - b.z)
            d2 = (x - c.x) * (b.z - c.z) - (b.x - c.x) * (z - c.z)
            d3 = (x - a.x) * (c.z - a.z) - (c.x - a.x) * (z - a.z)
            if not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0)):
                bouches += 1
                break
json.dump({"faces": faces, "volume": bm.calc_volume(signed=True), "trous_bouches": bouches,
           "ouvertes": sum(1 for e in bm.edges if len(e.link_faces) < 2)},
          open(sys.argv[sys.argv.index("--") + 3], "w"))
'''


def test_le_fer_est_plein_et_les_trous_restent_des_trous(tmp_path):
    script, entree, sortie = tmp_path / "essai.py", tmp_path / "ferronnerie.json", tmp_path / "sortie.json"
    script.write_text(SCRIPT, encoding="utf-8")
    entree.write_text(json.dumps({"id": "essai", "element": "O1", "origine": [0.0, 0.0], "direction": [1.0, 0.0], "z_bas": 0.0,
                                  "epaisseur": EPAISSEUR, "morceaux": [{"contour": CONTOUR, "trous": TROUS}]}), encoding="utf-8")
    lancer_blender("--python", str(script), "--", str(DOSSIER_SCRIPTS), str(entree), str(sortie))
    r = json.loads(sortie.read_text(encoding="utf-8"))
    assert r["trous_bouches"] == 0  # le défaut : les trous étaient pleins
    assert r["faces"] == pytest.approx(2 * FER, abs=0.002)  # les deux faces du garde-corps : le fer, rien que le fer
    assert r["volume"] == pytest.approx(FER * EPAISSEUR, rel=0.01)  # du vrai métal, fermé, tourné vers le dehors
    assert r["ouvertes"] == 0  # le chant ferme l'objet tout autour
