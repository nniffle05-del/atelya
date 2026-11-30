r"""UNE VIGNETTE DE CHAQUE MEUBLE DU CATALOGUE (semaine en autonomie, 30/11/2026) : le préalable du choix « par ressemblance ».

    ..\atelya\.venv\Scripts\python.exe outils\bibliotheque\vignettes_meubles.py [--types chair sofa table …] [--lot 40] [--limite N]

Pourquoi : à l'état des lieux du 29/11/2026, le défaut le plus gênant à l'image était « les meubles ne sont pas les mêmes »
(~32 vues sur 39). Aujourd'hui un meuble du catalogue (7 641 modèles ABO déjà sur le PC) est choisi par sa sorte, sa taille et
sa couleur moyenne, sans jamais le REGARDER. Pour choisir celui qui RESSEMBLE au meuble de la photo, il faut une image de
chaque modèle : ici Blender (sans fenêtre) importe chaque modèle, le cadre de trois quarts face (et de face), et le rend en
petit sur fond neutre : ..\atelya\bibliotheque\meubles-abo\vignettes\<identifiant>-a.jpg (trois quarts) et -b.jpg (face).

Reprenable : une vignette déjà faite n'est pas refaite. Blender est relancé par LOTS (mémoire rendue entre deux lots) ; un
modèle qui plante est noté dans vignettes\echecs.txt et sauté. Compter 2 à 4 secondes par modèle (une nuit pour tout le
catalogue) : à lancer À PART, jamais pendant un tournage Unreal. Rien n'est téléchargé.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
BIBLIOTHEQUE = RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo"
VIGNETTES = BIBLIOTHEQUE / "vignettes"
TAILLE = 256
# les types de produits ABO qui servent à Atelya (moteur/meubles.CATEGORIES), du plus utile au moins utile
TYPES = ("sofa", "chair", "table", "bed", "bed frame", "cabinet", "dresser", "shelf", "desk", "stool seating", "ottoman", "bench",
         "lamp", "light fixture", "home furniture and decor", "home mirror", "planter", "headboard", "rug", "vase", "clock")

DANS_BLENDER = r'''
import json, math, sys
from pathlib import Path
import bpy
from mathutils import Vector

lot = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
taille = lot["taille"]
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
moteurs = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
for moteur in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
    try:
        scene.render.engine = moteur
        break
    except TypeError:
        continue
scene.render.resolution_x = scene.render.resolution_y = taille
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 88
scene.render.film_transparent = False
monde = bpy.data.worlds.new("fond") if not scene.world else scene.world
scene.world = monde
monde.use_nodes = True
fond = next(n for n in monde.node_tree.nodes if n.type == "BACKGROUND")
fond.inputs[0].default_value = (0.82, 0.82, 0.82, 1.0)   # un gris clair uni : la lumière d'ambiance et le fond
fond.inputs[1].default_value = 1.0
soleil = bpy.data.objects.new("soleil", bpy.data.lights.new("soleil", "SUN"))
soleil.data.energy = 2.5
soleil.rotation_euler = (math.radians(50), 0.0, math.radians(35))
scene.collection.objects.link(soleil)
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.lens = 60
scene.collection.objects.link(camera)
scene.camera = camera


def cadrer(centre, coins, lacet_deg, tangage_deg):
    """La caméra regarde le centre du meuble, juste assez loin pour que sa boîte remplisse l'image (6 % de marge de chaque
    côté, comme le recadrage d'un meuble sur une photo : moteur/meubles_ressemblants.MARGE) : la distance est calculée sur
    les huit coins de la boîte, pas sur une boule qui l'entoure (le meuble n'occupait que 40 % de l'image)."""
    a, b = math.radians(lacet_deg), math.radians(tangage_deg)
    vers = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))   # du meuble vers la caméra
    devant = -vers
    droite = devant.cross(Vector((0.0, 0.0, 1.0))).normalized()
    dessus = droite.cross(devant)
    demi = 18.0 / camera.data.lens * 0.88
    distance = 0.05
    for c in coins:
        o = c - centre
        distance = max(distance, max(abs(o.dot(droite)), abs(o.dot(dessus))) / demi - o.dot(devant))
    camera.location = centre + vers * distance
    camera.rotation_euler = (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.clip_end = distance * 4


for k, m in enumerate(lot["modeles"]):
    try:
        avant = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=m["fichier"])
        nouveaux = [o for o in bpy.data.objects if o not in avant]
        coins = [o.matrix_world @ Vector(c) for o in nouveaux if o.type == "MESH" for c in o.bound_box]
        if not coins:
            raise RuntimeError("aucune forme")
        bas = Vector((min(c.x for c in coins), min(c.y for c in coins), min(c.z for c in coins)))
        haut = Vector((max(c.x for c in coins), max(c.y for c in coins), max(c.z for c in coins)))
        centre = (bas + haut) / 2
        boite = [Vector((x, y, z)) for x in (bas.x, haut.x) for y in (bas.y, haut.y) for z in (bas.z, haut.z)]
        for suffixe, lacet, tangage in (("a", 32.0, 18.0), ("b", 0.0, 8.0)):
            cadrer(centre, boite, lacet, tangage)
            scene.render.filepath = m["sortie"] + "-" + suffixe + ".jpg"
            bpy.ops.render.render(write_still=True)
        print(f"VIGNETTE {m['id']} faite", flush=True)
    except Exception as e:  # un modèle abîmé ne doit pas arrêter le lot
        print(f"ECHEC {m['id']} : {type(e).__name__} : {e}", flush=True)
    for o in [o for o in bpy.data.objects if o not in (soleil, camera)]:
        bpy.data.objects.remove(o, do_unlink=True)
    for blocs in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.textures):
        for b in list(blocs):
            if b.users == 0:
                blocs.remove(b)
'''


def blender() -> Path:
    b = os.environ.get("BLENDER")
    chemin = Path(b) if b else RACINE.parent / "atelya" / "blender-5.2.2" / "blender.exe"
    if not chemin.is_file():
        raise SystemExit(f"PLANTÉ : Blender introuvable : {chemin}")
    return chemin


def main() -> int:
    sys.path.insert(0, str(RACINE))
    from moteur.meubles import charger_liste, chemin_modele

    ap = argparse.ArgumentParser(description="Une vignette de chaque meuble du catalogue")
    ap.add_argument("--types", nargs="*", default=list(TYPES))
    ap.add_argument("--lot", type=int, default=40, help="modèles par lancement de Blender")
    ap.add_argument("--limite", type=int, default=0, help="s'arrêter après ce nombre de modèles (essai)")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    VIGNETTES.mkdir(parents=True, exist_ok=True)
    rang = {t: k for k, t in enumerate(a.types)}
    liste = sorted((e for e in charger_liste(BIBLIOTHEQUE) if e.get("product_type") in rang), key=lambda e: (rang[e["product_type"]], e["id"]))
    echecs_f = VIGNETTES / "echecs.txt"
    echecs = set(echecs_f.read_text(encoding="utf-8").split()) if echecs_f.is_file() else set()
    a_faire = []
    for e in liste:
        if e["id"] in echecs or (VIGNETTES / f"{e['id']}-b.jpg").is_file():
            continue
        fichier = chemin_modele(BIBLIOTHEQUE, e["id"])
        if fichier is not None:
            a_faire.append({"id": e["id"], "fichier": str(fichier.resolve()), "sortie": str((VIGNETTES / e["id"]).resolve())})
    if a.limite:
        a_faire = a_faire[:a.limite]
    print(f"{len(liste)} modèles des types demandés ; {len(a_faire)} vignettes à faire ; sortie : {VIGNETTES}", flush=True)
    script = VIGNETTES / "_dans_blender.py"
    script.write_text(DANS_BLENDER, encoding="utf-8")
    debut, faits = time.time(), 0
    for i in range(0, len(a_faire), a.lot):
        lot_f = VIGNETTES / "_lot.json"
        lot_f.write_text(json.dumps({"taille": TAILLE, "modeles": a_faire[i:i + a.lot]}), encoding="utf-8")
        r = subprocess.run([str(blender()), "--background", "--factory-startup", "--python", str(script), "--", str(lot_f)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        rendus = {l.split()[1] for l in r.stdout.splitlines() if l.startswith("VIGNETTE ")}
        rates = [m["id"] for m in a_faire[i:i + a.lot] if m["id"] not in rendus]
        if rates:
            with echecs_f.open("a", encoding="utf-8") as f:
                f.write("\n".join(rates) + "\n")
        faits += len(rendus)
        ecoule = time.time() - debut
        print(f"lot {i // a.lot + 1} : {len(rendus)} faites, {len(rates)} échec(s) ; total {faits} en {ecoule / 60:.1f} min "
              f"({ecoule / max(faits, 1):.1f} s par modèle ; reste ~{(len(a_faire) - i - a.lot) * ecoule / max(faits, 1) / 3600:.1f} h)", flush=True)
        if r.returncode != 0 and not rendus:
            print(f"PLANTÉ : Blender a rendu le code {r.returncode} sans rien faire :\n{r.stdout[-600:]}\n{r.stderr[-600:]}", flush=True)
            return 1
    print(f"fini : {faits} vignettes en {(time.time() - debut) / 60:.1f} min ; {len(echecs)} échec(s) connus", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
