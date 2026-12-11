"""Script lu par Blender (importé par poser_briques.py) : les FERRONNERIES des garde-corps (20/11/2026).

Le motif d'un garde-corps en fonte est recopié des photos du client (moteur/ferronnerie.py) ; moteur.habillage
.ferronneries_du_plan le répète sur la largeur de la baie et donne ses morceaux en polygones (contour et trous, en mètres,
dans le plan du garde-corps). Ici chaque garde-corps devient UN objet de vrai métal : les polygones remplis de triangles sur
ses deux faces, et le chant tout autour (l'épaisseur de la fonte). Il tient quand la caméra bouge, il fait de l'ombre.
"""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

# delaunay_2d_cdt, sorte de sortie 2 : des triangles, seulement dans le plein, les trous reconnus par la règle pair-impair
# quel que soit le sens des boucles (mesuré dans Blender 5.2 le 11/12/2026 ; la sorte 3 ne retire un trou que s'il tourne
# à l'envers de son contour, la notice de Blender décrit mal ces numéros)
SANS_LES_TROUS = 2
PRES = 1e-7  # m : deux points plus proches sont le même


def triangles_du_fer(boucles: list) -> tuple[list, list, list]:
    """Le FER d'un morceau (son contour puis ses trous, en points (t, z)) : (points, triangles, arêtes du bord), les
    triangles et les arêtes en indices dans les points rendus.

    Par une triangulation CONTRAINTE (delaunay_2d_cdt) qui reconnaît les trous. Jusqu'au 11/12/2026 : tessellate_polygon,
    qui se trompe dès que deux boucles se touchent en un point (un trou contre le contour, deux trous voisins : fréquent
    dans un motif mis au trait) ; il remplissait alors les VIDES et laissait le fer vide (app-005 : des barreaux blancs
    sur des panneaux gris, le contraire de la photo). Les arêtes du bord sont celles qui ne servent qu'à un triangle."""
    indices, debut = [], 0
    for b in boucles:
        indices.append(list(range(debut, debut + len(b))))
        debut += len(b)
    points, _, faces, *_ = delaunay_2d_cdt([Vector(p) for b in boucles for p in b], [], indices, SANS_LES_TROUS, PRES)
    triangles = [(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]
    emplois = {}
    for t in triangles:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            emplois[(min(a, b), max(a, b))] = emplois.get((min(a, b), max(a, b)), 0) + 1
    return [(p[0], p[1]) for p in points], triangles, [arete for arete, combien in emplois.items() if combien == 1]


def _maillage(nom: str, f: dict):
    ox, oy = f["origine"]
    ux, uy = f["direction"]
    gx, gy = -uy, ux  # dans l'épaisseur du garde-corps
    demi = f["epaisseur"] / 2
    z_bas = f["z_bas"]
    sommets, faces = [], []
    for morceau in f["morceaux"]:
        boucles = [b for b in [morceau["contour"], *morceau.get("trous", [])] if len(b) >= 3]
        if not boucles:
            continue
        points, triangles, bord = triangles_du_fer(boucles)
        n, base = len(points), len(sommets)
        for d in (-demi, demi):
            sommets += [(ox + ux * t + gx * d, oy + uy * t + gy * d, z_bas + z) for t, z in points]
        for a, b, c in triangles:
            faces.append((base + a, base + b, base + c))
            faces.append((base + n + c, base + n + b, base + n + a))
        for a, b in bord:  # le chant : un rectangle par arête du bord du fer
            faces.append((base + a, base + b, base + n + b, base + n + a))
    maillage = bpy.data.meshes.new(nom)
    maillage.from_pydata(sommets, [], faces)
    maillage.validate()
    maillage.update()
    # les faces regardent dehors (le sens des contours n'est pas garanti), puis arêtes vives entre face et chant, chant lisse
    bm = bmesh.new()
    bm.from_mesh(maillage)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(maillage)
    bm.free()
    try:
        for p in maillage.polygons:
            p.use_smooth = True
        maillage.set_sharp_from_angle(angle=math.radians(50.0))
    except Exception:  # noqa: BLE001 : un Blender sans cette fonction : faces plates
        for p in maillage.polygons:
            p.use_smooth = False
    maillage.update()
    return maillage


def poser_ferronneries(scene, ferronneries: list[dict], materiaux) -> int:
    if not ferronneries:
        return 0
    collection = bpy.data.collections.new("Ferronneries")
    scene.collection.children.link(collection)
    for f in ferronneries:
        maillage = _maillage(f["id"], f)
        maillage.materials.append(materiaux[f.get("materiau") or "fer_forge"])
        objet = bpy.data.objects.new(f["id"], maillage)
        objet["element"] = f["element"]
        collection.objects.link(objet)
    return len(ferronneries)
