"""Script lu par Blender (importé par poser_briques.py) : les PORTES et les MOULURES DESSINÉES d'après les photos du client (26/12/2026).

Le calcul de leur forme est fait avant, sans Blender (moteur/forme_portes.py, moteur.habillage.portes_du_plan ; moteur/moulures.py,
moteur/moulures_du_logement.py) : chaque pièce arrive en points et en faces, déjà à sa place dans le logement. Ici chaque pièce devient
UN objet, avec ses matières ; ses moulures sont lissées, ses arêtes franches restent vives. Le nom de l'objet dit ce qui tourne quand la
porte s'ouvre (« …__battant… », « …__poignee… » : rendre.ouvrir_portes, preparer_cinematique.ouvrir_portes)."""
import math

import bpy


def _maillage(p: dict):
    maillage = bpy.data.meshes.new(p["id"])
    maillage.from_pydata(p["sommets"], [], p["faces"])
    if p.get("matieres"):
        maillage.polygons.foreach_set("material_index", p["matieres"])
    maillage.validate()
    maillage.update()
    for face in maillage.polygons:
        face.use_smooth = True
    maillage.set_sharp_from_angle(angle=math.radians(p.get("angle_vif", 30.0)))
    return maillage


def _poser(p: dict, collection, materiaux) -> None:
    maillage = _maillage(p)
    for nom in p["materiaux"]:
        maillage.materials.append(materiaux[nom])
    objet = bpy.data.objects.new(p["id"], maillage)
    objet["element"] = p["element"]
    collection.objects.link(objet)


def poser_portes(scene, portes: list[dict], materiaux) -> int:
    if not portes:
        return 0
    collection = bpy.data.collections.new("Portes")
    scene.collection.children.link(collection)
    for p in portes:
        _poser(p, collection, materiaux)
    return len(portes)


def poser_moulures(collections: dict, moulures: list[dict], materiaux) -> int:
    """Chaque moulure est rangée avec ce qui la porte : les plafonds (cachés avec eux sur la vue de dessus) ou les menuiseries."""
    for p in moulures:
        _poser(p, collections[p["categorie"]], materiaux)
    return len(moulures)
