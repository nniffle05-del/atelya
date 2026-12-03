"""LA PHOTO RECOLLÉE SUR LE MEUBLE (3/12/2026, semaine en autonomie ; idée retenue avec NT : « recoller la vraie photo sur le
meuble », couche 3 de moteur/habiller_meubles.py).

Pourquoi : un meuble du catalogue (ou dessiné par Atelya) a la bonne sorte et la bonne taille, mais pas les détails du vrai :
bronzes dorés et marqueterie d'une commode ancienne, loupe d'un buffet, tissu d'un canapé. La photo du client les montre. Ici,
la partie du meuble TOURNÉE VERS L'APPAREIL de la photo reçoit l'image de la photo (découpée et préparée hors de Blender : champ
`photo_vue` du meuble, moteur/recoller_photo.py) ; le reste du meuble (côtés, dos, dessous) garde sa matière.

Comment : la forme du meuble (instance d'un modèle, ou dessin d'Atelya) est rendue PROPRE à ce meuble ; chaque face dont la
normale regarde l'appareil (`FACE_MIN`) est détachée dans un objet à part, qui n'a qu'une carte UV : pour chaque coin, le point
de la photo où l'appareil le voit, recalé sur le rectangle du meuble lu sur la photo (l'appareil n'est connu qu'à 30-50 cm près :
on fait coïncider le contour de la forme projetée avec ce rectangle). Comme le tableau qui porte son image
(poser_meubles.panneau_a_image) : une vraie image de matière, une seule carte UV, elle part telle quelle vers Unreal.

Les calculs sont en numpy (testables hors de Blender, tests/test_recoller_photo.py) ; `recoller` seul touche à Blender.
"""
from __future__ import annotations

import math

import numpy as np

FACE_MIN = 0.2  # cosinus minimal entre la normale d'une face et la direction de l'appareil (au-delà de ~78° : vue trop rasante)
MARGE_BOITE = 0.04  # une face dont le milieu tombe à plus de 4 % hors du rectangle (taille du rectangle) ne prend pas l'image


def axes(cap: float, tangage: float = 0.0):
    """Mêmes conventions que moteur/camera_photo.py : visée, droite et haut de l'image."""
    c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
    ct, st = math.cos(math.radians(tangage)), math.sin(math.radians(tangage))
    vue = np.array([c * ct, s * ct, st])
    droite = np.array([s, -c, 0.0])
    return vue, droite, np.cross(droite, vue)


def projeter(points: np.ndarray, cam) -> tuple[np.ndarray, np.ndarray]:
    """(n, 2) points de la photo (u, v en pixels) et (n,) profondeurs des points 3D `points` (n, 3)."""
    x, y, z, cap, tangage, f, u0, v0 = (float(v) for v in cam)
    vue, droite, haut = axes(cap, tangage)
    r = np.asarray(points, float) - np.array([x, y, z])
    p = np.maximum(r @ vue, 1e-4)
    return np.stack([u0 + f * (r @ droite) / p, v0 - f * (r @ haut) / p], axis=1), r @ vue


def recalage(uv: np.ndarray, boite) -> tuple[np.ndarray, np.ndarray]:
    """Échelle et décalage (par axe) qui envoient le rectangle englobant de `uv` sur `boite` [x0, y0, x1, y1]."""
    mn, mx = uv.min(axis=0), uv.max(axis=0)
    b0, b1 = np.array(boite[:2], float), np.array(boite[2:], float)
    k = (b1 - b0) / np.maximum(mx - mn, 1e-6)
    return k, b0 - mn * k


def faces_vers_l_appareil(centres: np.ndarray, normales: np.ndarray, cam) -> np.ndarray:
    """Booléens : faces dont la normale regarde l'appareil (cosinus ≥ FACE_MIN)."""
    vers = np.array([float(cam[0]), float(cam[1]), float(cam[2])]) - centres
    vers /= np.maximum(np.linalg.norm(vers, axis=1, keepdims=True), 1e-9)
    n = normales / np.maximum(np.linalg.norm(normales, axis=1, keepdims=True), 1e-9)
    return (n * vers).sum(axis=1) >= FACE_MIN


def dans_la_boite(points_uv: np.ndarray, boite) -> np.ndarray:
    x0, y0, x1, y1 = (float(v) for v in boite)
    mx, my = MARGE_BOITE * (x1 - x0), MARGE_BOITE * (y1 - y0)
    return ((points_uv[:, 0] >= x0 - mx) & (points_uv[:, 0] <= x1 + mx)
            & (points_uv[:, 1] >= y0 - my) & (points_uv[:, 1] <= y1 + my))


# ----------------------------------------------------------------------------------------------------------------- dans Blender
def _formes_propres(racine, collection) -> list:
    """Les objets maillés du meuble, rendus propres à lui : une instance de modèle est remplacée par des copies réelles."""
    import bpy

    bpy.context.view_layer.update()
    for inst in [o for o in racine.children if o.instance_type == "COLLECTION" and o.instance_collection]:
        base = inst.matrix_world.copy()
        for o in inst.instance_collection.all_objects:
            if o.type != "MESH":
                continue
            copie = o.copy()
            copie.data = o.data.copy()
            for c in list(copie.users_collection):
                c.objects.unlink(copie)
            collection.objects.link(copie)
            copie.parent = None
            copie.matrix_world = base @ o.matrix_world
            copie.parent = racine
            copie.matrix_parent_inverse = racine.matrix_world.inverted()
        bpy.data.objects.remove(inst, do_unlink=True)
    bpy.context.view_layer.update()
    formes = []
    for o in racine.children_recursive:
        if o.type == "MESH":
            if o.data.users > 1:
                o.data = o.data.copy()
            formes.append(o)
    return formes


def dans_le_contour(points_uv, contour) -> np.ndarray:
    """Pour chaque point (pixels de l'image découpée), vrai s'il tombe dans le contour du meuble (tableau booléen h × w)."""
    h, w = contour.shape
    x = np.clip(np.round(points_uv[:, 0]).astype(int), 0, w - 1)
    y = np.clip(np.round(points_uv[:, 1]).astype(int), 0, h - 1)
    dedans = (points_uv[:, 0] >= 0) & (points_uv[:, 0] < w) & (points_uv[:, 1] >= 0) & (points_uv[:, 1] < h)
    return dedans & contour[y, x]


def _contour(vue):
    """Le contour envoyé avec la vue (PNG), en tableau booléen (ligne 0 = haut de l'image), ou None."""
    if not vue.get("masque"):
        return None
    import base64
    import tempfile
    from pathlib import Path

    import bpy

    f = Path(tempfile.gettempdir()) / "atelya-contour.png"
    f.write_bytes(base64.b64decode(vue["masque"].split("base64,", 1)[-1]))
    im = bpy.data.images.load(str(f), check_existing=False)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, im.channels)[::-1, :, 0]  # Blender range les lignes du bas en haut
    bpy.data.images.remove(im)
    return px > 0.5


def recoller(m: dict, racine, collection) -> int:
    """Pose l'image de la photo sur les faces du meuble tournées vers l'appareil. Rend le nombre de faces habillées."""
    import base64
    import tempfile
    from pathlib import Path

    import bmesh
    import bpy

    vue = m["photo_vue"]
    cam, boite = vue["camera"], vue["boite"]
    formes = _formes_propres(racine, collection)
    if not formes:
        return 0
    # le contour de TOUTE la forme projetée est recalé sur le rectangle lu sur la photo
    tous = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in formes if len(o.data.vertices)])
    uv_tous, prof = projeter(tous, cam)
    if (prof <= 0.05).any():
        return 0  # une partie du meuble derrière l'appareil : la vue n'est pas faite pour lui
    k, d = recalage(uv_tous, boite)

    fichier = Path(tempfile.gettempdir()) / f"atelya-photo-{m['id']}.jpg"
    fichier.write_bytes(base64.b64decode(vue["image"].split("base64,", 1)[-1]))
    image = bpy.data.images.load(str(fichier), check_existing=False)
    image.name = "Photo_" + m["id"]
    image.pack()
    W, H = vue["taille"]
    contour = _contour(vue)
    materiau = bpy.data.materials.new("Photo_" + m["id"])
    materiau.use_nodes = True
    arbre = materiau.node_tree
    bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
    tex = arbre.nodes.new("ShaderNodeTexImage")
    tex.image, tex.extension = image, "EXTEND"
    arbre.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6

    habillees = 0
    for o in formes:
        me = o.data
        if not len(me.polygons):
            continue
        mw = o.matrix_world
        rot = mw.to_3x3()
        centres = np.array([mw @ p.center for p in me.polygons])
        normales = np.array([(rot @ p.normal) for p in me.polygons])
        uvc, _ = projeter(centres, cam)
        choisies = faces_vers_l_appareil(centres, normales, cam) & dans_la_boite(uvc * k + d, boite)
        if contour is not None:  # (3/12/2026) seulement là où la photo montre vraiment le meuble (film jour14 : taches brunes)
            choisies &= dans_le_contour(uvc * k + d, contour)
        if not choisies.any():
            continue
        # l'objet détaché : une copie qui ne garde que les faces choisies ; l'original les perd
        copie = o.copy()
        copie.data = me.copy()
        collection.objects.link(copie)
        copie.name = "Photo_" + o.name
        for obj, garder in ((copie, choisies), (o, ~choisies)):
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[f for f, g in zip(bm.faces, garder) if not g], context="FACES")
            bm.to_mesh(obj.data)
            bm.free()
        me2 = copie.data
        while me2.uv_layers:
            me2.uv_layers.remove(me2.uv_layers[0])
        couche = me2.uv_layers.new(name="photo")
        pts = np.array([mw @ me2.vertices[l.vertex_index].co for l in me2.loops]) if len(me2.loops) else np.zeros((0, 3))
        if len(pts):
            uv, _ = projeter(pts, cam)
            uv = uv * k + d
            for i, (u, v) in enumerate(uv):
                couche.data[i].uv = (float(u) / W, 1.0 - float(v) / H)
        me2.materials.clear()
        me2.materials.append(materiau)
        for p in me2.polygons:
            p.material_index = 0
        habillees += int(choisies.sum())
    return habillees
