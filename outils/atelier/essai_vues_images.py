"""ESSAI, étape 4 (dans Blender) : chaque canapé vu depuis l'appareil des photos 07, 02 et 04, à la place trouvée par essai_vues_juger.py,
et de dos. blender -b --python essai_vues_images.py -- <notes.json> <atelier.json> <dossier> nom1 nom2 …"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
notes, atelier, sortie = json.loads(Path(a[0]).read_text(encoding="utf-8")), json.loads(Path(a[1]).read_text(encoding="utf-8")), Path(a[2]).resolve()
sortie.mkdir(exist_ok=True)
for k, nom in enumerate(a[3:]):
    r = notes[nom]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=r["fichier"])
    bpy.context.view_layer.update()
    obs = [o for o in s.objects if o.type == "MESH"]
    pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
    mn, mx = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max))
    q = r["echelle"]
    M = (Matrix.Translation((r["x"], r["y"], 0)) @ Matrix.Rotation(math.radians(r["angle_deg"]), 4, "Z") @ Matrix.Scale(q, 4)
         @ Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
    for o in [o for o in s.objects if o.parent is None]:
        o.matrix_world = M @ o.matrix_world
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.color_type, s.display.shading.light = "TEXTURE", "STUDIO"
    s.display.shading.show_specular_highlight = False  # (sinon le tissu brille comme du cuir)
    s.render.film_transparent = True
    s.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    s.collection.objects.link(cam)
    s.camera = cam
    for v in ("photo-07", "photo-02", "photo-04", "face", "dos"):
        c = atelier["photos"][v if v.startswith("photo") else "photo-07"]["camera"]
        cam.data.sensor_fit, cam.data.sensor_width = "HORIZONTAL", c["capteur_mm"]
        if v in ("face", "dos"):
            cam.data.lens, cam.data.shift_x, cam.data.shift_y = 35, 0, 0
            s.render.resolution_x, s.render.resolution_y = 900, 600
            centre = Vector((r["x"], r["y"], (mx.z - mn.z) * q / 2))
            d = Vector((0, 1, 0)) if (math.cos(math.radians(r["angle_deg"])) < 0) == (v == "face") else Vector((0, -1, 0))
            cam.location = centre + d * 2.6 + Vector((0.9, 0, 0.7))
            cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        else:
            cam.data.lens, (cam.data.shift_x, cam.data.shift_y) = c["focale_mm"], c["decentrement"]
            s.render.resolution_x, s.render.resolution_y = c["format"]
            cam.location, cam.rotation_euler = c["position"], Euler([math.radians(x) for x in c["rotation_deg"]])
        s.render.filepath = str(sortie / f"{k}-{v}.png")
        bpy.ops.render.render(write_still=True)
    print("IMAGES", k, nom, flush=True)
