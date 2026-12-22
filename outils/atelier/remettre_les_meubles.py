"""Script lu par Blender, sans écran : pose dans la maquette reconstruite tout ce que NT a posé dans l'atelier (21/12/2026).

    blender -b maquette.blend --python remettre_les_meubles.py --python panneau.py --python remettre_les_meubles.py -- atelier.json

Il passe deux fois : AVANT le panneau de l'atelier, il retient ce qui est visible ; APRÈS (les meubles sont posés par le panneau,
exactement comme à l'ouverture de l'atelier), il rend visible ce que l'atelier cache pour travailler (plafonds, vue dehors…), rend
les matières lisibles par Unreal (moteur/blender/cuire_meubles.py) et enregistre la maquette."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

RACINE = Path(__file__).resolve().parents[2]
CLE = "atelya_visible_avant"


def visibilite():
    return {"objets": {o.name: (o.hide_viewport, o.hide_render) for o in bpy.data.objects},
            "collections": {c.name: (c.hide_viewport, c.hide_render) for c in bpy.data.collections}}


def rendre_la_visibilite(avant):
    changes = 0
    for quoi, dans in (("objets", bpy.data.objects), ("collections", bpy.data.collections)):
        for nom, (vue, rendu) in avant[quoi].items():
            x = dans.get(nom)
            if x is not None and (x.hide_viewport, x.hide_render) != (vue, rendu):
                x.hide_viewport, x.hide_render = vue, rendu
                changes += 1
    return changes


def _coins(objets, matrice, profondeur=0):
    """Les coins (dans le monde) des boîtes de tous les maillages, instances de collection comprises."""
    for o in objets:
        m = matrice @ o.matrix_world
        if o.type == "MESH":
            yield from (m @ Vector(c) for c in o.bound_box)
        if o.instance_type == "COLLECTION" and o.instance_collection and profondeur < 4:
            c = o.instance_collection
            yield from _coins(c.all_objects, m @ Matrix.Translation(-c.instance_offset), profondeur + 1)


def boite(racine):
    """La boîte du meuble posé, dans le repère du logement, au format des meubles d'Atelya (position, dimensions, altitude,
    face) : c'est elle que lisent la caméra et son contrôleur (moteur/cinema), comme les meubles du plan. `face` est la direction
    que regarde l'avant (-y dans un modèle) ; `tourne`, la rotation de l'objet dans Blender (absent des boîtes d'avant le 23/12/2026)."""
    a = racine.matrix_world.to_euler().z
    co, si = math.cos(a), math.sin(a)
    pts = list(_coins([racine], Matrix.Identity(4)))
    if not pts:
        return None
    lx = [p.x * co + p.y * si for p in pts]  # dans le repère du meuble (tourné de a)
    ly = [-p.x * si + p.y * co for p in pts]
    zs = [p.z for p in pts]
    u, v = (min(lx) + max(lx)) / 2, (min(ly) + max(ly)) / 2
    return {"meuble": racine.name, "position": [round(u * co - v * si, 4), round(u * si + v * co, 4)],
            "dimensions": [round(max(lx) - min(lx), 4), round(max(ly) - min(ly), 4), round(max(zs) - min(zs), 4)],
            "altitude": round(min(zs), 4), "face": round(math.degrees(a) - 90.0, 2), "tourne": round(math.degrees(a), 2),
            "source": "atelier"}


def main():
    espace = bpy.app.driver_namespace
    if CLE not in espace:
        espace[CLE] = visibilite()
        return
    sys.path.insert(0, str(RACINE / "moteur" / "blender"))
    import cuire_meubles

    fiche = Path(sys.argv[sys.argv.index("--") + 1])
    n = rendre_la_visibilite(espace.pop(CLE))
    racines = sorted((o for o in bpy.data.objects if o.get("atelya_meuble")), key=lambda o: o.name)
    dossier = Path(json.loads(fiche.read_text(encoding="utf-8"))["poses"]).parent
    voulus = [m["meuble"] for f, k in (("meubles-poses.json", "meubles"), ("cuisine-ajoutee.json", "cuisine"))
              if (dossier / f).is_file() for m in json.loads((dossier / f).read_text(encoding="utf-8")).get(k, [])]
    manquants = sorted(set(voulus) - {o.name for o in racines})
    for o in racines:  # « le même modèle, un nom par objet » : Unreal reçoit un nom lisible
        o.hide_viewport = o.hide_render = False
    bpy.context.view_layer.update()  # les meubles posés à l'instant n'ont pas encore leur place dans le monde (matrix_world)
    bilan = {"poses": len(racines), "voulus": len(voulus), "manquants": manquants, "rendus_visibles": n,
             "boites": [b for b in map(boite, racines) if b], "matieres": cuire_meubles.cuire_les_meubles(racines)}
    fiche.with_name("meubles-remis.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    bpy.ops.wm.save_mainfile()
    print(f"MEUBLES REMIS : {len(racines)} sur {len(voulus)} ; manquants : {manquants}")


main()
