"""La vue par les fenêtres dans Blender garde les couleurs de la photo malgré le contraste de la pellicule (7/12/2026).

Ce test lance Blender (sans écran, sans calcul d'image) ; il est sauté si Blender est introuvable."""
import json
from pathlib import Path

import pytest

from moteur.construire import DOSSIER_SCRIPTS, lancer_blender, trouver_blender

pytestmark = pytest.mark.skipif(trouver_blender() is None, reason="Blender introuvable")

COULEURS = [[230, 230, 228], [200, 160, 120], [60, 80, 50], [120, 150, 200], [250, 250, 250], [20, 20, 25]]
SCRIPT = '''
import json, os, sys
import bpy
import numpy as np
import PyOpenColorIO as OCIO
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import poser_vue_dehors as pv
couleurs = json.loads(sys.argv[sys.argv.index("--") + 2])
dossier = os.path.dirname(sys.argv[sys.argv.index("--") + 3])
neuve = bpy.data.images.new("neuve", len(couleurs), 1, alpha=True)
neuve.pixels.foreach_set(np.array([[c / 255 for c in rvb] + [0.5] for rvb in couleurs], np.float32).ravel())
neuve.filepath_raw, neuve.file_format = os.path.join(dossier, "toile.png"), "PNG"
neuve.save()
bpy.data.images.remove(neuve)
image = bpy.data.images.load(os.path.join(dossier, "toile.png"))  # comme une vraie toile : un fichier d'image
image.colorspace_settings.name = "AgX Base sRGB"
image.alpha_mode = "STRAIGHT"
image.use_fake_user = True  # dans la maquette, un matériau la tient
fait = pv.hors_contraste(image)
encore = pv.hors_contraste(image)  # une seconde fois : rien ne change
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(dossier, "maquette.blend"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(dossier, "maquette.blend"))  # la maquette rouverte : l'image récrite y est
image = bpy.data.images["toile.png"]
toile = np.empty(len(image.pixels), np.float32)
image.pixels.foreach_get(toile)
reglages = OCIO.Config.CreateFromFile(os.path.join(bpy.utils.system_resource("DATAFILES"), "colormanagement", "config.ocio"))
lin = reglages.getColorSpace(OCIO.ROLE_SCENE_LINEAR).getName()
affiche = reglages.getProcessor(OCIO.GroupTransform([
    OCIO.ColorSpaceTransform(src="AgX Base sRGB", dst=lin), OCIO.LookTransform(src=lin, dst=lin, looks=pv.CONTRASTE),
    OCIO.DisplayViewTransform(src=lin, display="sRGB", view="AgX")])).getDefaultCPUProcessor()
vu = (np.round(toile * 255) / 255).astype(np.float32)  # la toile sur 8 bits, comme dans un fichier
affiche.applyRGBA(vu)
json.dump({"fait": fait, "encore": encore, "garde": image.packed_file is not None,
           "vu": [[round(255 * float(v)) for v in p[:3]] for p in vu.reshape(-1, 4)],
           "transparence": [round(float(p[3]), 3) for p in toile.reshape(-1, 4)]},
          open(sys.argv[sys.argv.index("--") + 3], "w"))
'''


def test_la_vue_garde_les_couleurs_de_la_photo_sous_le_contraste(tmp_path):
    script, sortie = tmp_path / "essai.py", tmp_path / "sortie.json"
    script.write_text(SCRIPT, encoding="utf-8")
    lancer_blender("--python", str(script), "--", str(DOSSIER_SCRIPTS), json.dumps(COULEURS), str(sortie))
    r = json.loads(sortie.read_text(encoding="utf-8"))
    assert r["fait"] and r["encore"] and r["garde"]
    for photo, vu in zip(COULEURS, r["vu"]):  # la couleur de la photo, à 2 près sur 255
        assert max(abs(a - b) for a, b in zip(photo, vu)) <= 2, (photo, vu)
    assert all(abs(t - 0.5) < 0.01 for t in r["transparence"])
