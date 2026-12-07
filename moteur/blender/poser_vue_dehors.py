"""Script lu par Blender : pose la VUE PAR LES FENÊTRES dans la maquette (3/12/2026).

Pourquoi : NT juge la maquette dans Blender avant tout film (CLAUDE.md § 00) ; la vue par les fenêtres n'était posée que dans la
scène d'Unreal : dans Blender, on voyait par les fenêtres le ciel blanc de la scène. NT : « ça doit être fait quand on fait le
logement ».

Les toiles sont les MÊMES que celles du film (outils/unreal/vue_dehors_photos.py, moteur/vue_dehors.py), mêmes places, mêmes
images remises à la couleur affichée (moteur.vue_dehors.toile_affichee), marquées « AgX Base sRGB » : la vue AgX de Blender
les rend avec les couleurs de la photo (le contraste de la pellicule est annulé d'avance dans l'image : hors_contraste). Comme dans Unreal, elles ne servent qu'à l'image (rayons de la caméra seulement :
elles n'éclairent pas la pièce) et la toile d'une fenêtre ne se voit qu'à travers SA fenêtre (même formule que
moteur.vue_dehors.passe_par_la_fenetre). Leur force est réglée à chaque image par rendre.py (exposition et balance des blancs
de la caméra annulées : la clarté affichée est celle de la photo, comme dans le film).

    blender -b maquette.blend --python poser_vue_dehors.py -- vues-blender.json maquette.blend
"""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from rendre import CONTRASTE  # noqa: E402

COLLECTION = "Vue par les fenetres"
PREFIXE = "Vue_dehors_"
_HORS_CONTRASTE = []  # le calcul ci-dessous, préparé une seule fois


def hors_contraste(image) -> bool:
    """Annule d'avance, dans l'image d'une toile, le CONTRASTE de la pellicule (rendre.CONTRASTE, 7/12/2026) : marquée
    « AgX Base sRGB », une image ressort de la vue AgX nue avec ses couleurs, mais le contraste éclaircit encore ses clairs
    (un ciel à 230 sortait à 241, à 250 brûlé à 255) et fonce ses sombres. On récrit donc l'image : la couleur de la photo
    → la lumière qui donne cette couleur sous la vue AVEC contraste → cette lumière écrite en « AgX Base sRGB ». Vérifié par
    le calcul : 230,230,228 → 231,231,228 ; 200,160,120 → 200,160,120 ; 60,80,50 → 60,80,50. L'image récrite est gardée dans
    la maquette (le fichier de la toile n'est pas touché). Rend False si le calcul de couleurs de Blender n'est pas là."""
    if image.get("hors_contraste") == CONTRASTE:
        return True
    if not _HORS_CONTRASTE:
        try:
            import os

            import numpy as np
            import PyOpenColorIO as OCIO

            reglages = OCIO.Config.CreateFromFile(os.path.join(bpy.utils.system_resource("DATAFILES"), "colormanagement", "config.ocio"))
            lin = reglages.getColorSpace(OCIO.ROLE_SCENE_LINEAR).getName()
            vue = OCIO.GroupTransform([OCIO.LookTransform(src=lin, dst=lin, looks=CONTRASTE),
                                       OCIO.DisplayViewTransform(src=lin, display="sRGB", view="AgX")])
            vue.setDirection(OCIO.TRANSFORM_DIR_INVERSE)
            chemin = OCIO.GroupTransform([vue, OCIO.ColorSpaceTransform(src=lin, dst="AgX Base sRGB")])
            _HORS_CONTRASTE.append((reglages.getProcessor(chemin).getDefaultCPUProcessor(), np))
        except Exception as e:  # pas de calcul de couleurs (autre Blender) : la vue reste, un peu plus tranchée que la photo
            print(f"Vue par les fenêtres : contraste non compensé ({type(e).__name__} : {e})")
            _HORS_CONTRASTE.append(None)
    if _HORS_CONTRASTE[0] is None:
        return False
    calcul, np = _HORS_CONTRASTE[0]
    points = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(points)
    calcul.applyRGBA(points)  # sur place ; la transparence n'est pas touchée
    image.pixels.foreach_set(np.clip(points, 0.0, 1.0))
    image.update()
    image.pack()  # l'image récrite voyage avec la maquette
    image["hors_contraste"] = CONTRASTE
    return True


def _noeud(nt, sorte, x, y, **valeurs):
    n = nt.nodes.new(sorte)
    n.location = (x, y)
    for cle, v in valeurs.items():
        setattr(n, cle, v)
    return n


def _math(nt, op, a, b, x, y):
    n = _noeud(nt, "ShaderNodeMath", x, y, operation=op)
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = float(v)
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _vmath(nt, op, a, b, x, y):
    n = _noeud(nt, "ShaderNodeVectorMath", x, y, operation=op)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]


def materiau(vue: dict, image) -> bpy.types.Material:
    m = bpy.data.materials.new(PREFIXE + vue["id"])
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    tex = _noeud(nt, "ShaderNodeTexImage", -600, 0, image=image, extension="CLIP")
    uv = _noeud(nt, "ShaderNodeTexCoord", -800, 0)
    nt.links.new(uv.outputs["UV"], tex.inputs["Vector"])
    # la force : réglée par rendre.py à chaque image (2^-exposition / balance des blancs)
    force = _noeud(nt, "ShaderNodeRGB", -600, -250, label="force", name="force")
    force.outputs[0].default_value = (1.0, 1.0, 1.0, 1.0)
    fois = _noeud(nt, "ShaderNodeMix", -350, 0, data_type="RGBA", blend_type="MULTIPLY")
    fois.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], fois.inputs[6])
    nt.links.new(force.outputs[0], fois.inputs[7])
    emission = _noeud(nt, "ShaderNodeEmission", -150, 0)
    nt.links.new(fois.outputs[2], emission.inputs["Color"])
    transparent = _noeud(nt, "ShaderNodeBsdfTransparent", -150, 150)
    chemin = _noeud(nt, "ShaderNodeLightPath", -800, 300)
    part = _math(nt, "MULTIPLY", tex.outputs["Alpha"], chemin.outputs["Is Camera Ray"], -350, 250)
    fen = vue.get("fenetre")
    if fen:
        # la toile d'une fenêtre : seulement pour un regard qui passe par SA fenêtre (vue_dehors.passe_par_la_fenetre)
        geo = _noeud(nt, "ShaderNodeNewGeometry", -1400, 600)
        P, I = geo.outputs["Position"], geo.outputs["Incoming"]  # I : du point vers la caméra
        n, t, a = fen["normale"], fen["axe"], fen["centre"]
        den = _vmath(nt, "DOT_PRODUCT", I, tuple(n), -1200, 700)  # < 0 : la caméra est du côté de la pièce
        a_moins_p = _vmath(nt, "SUBTRACT", tuple(a), P, -1200, 550)
        s = _math(nt, "DIVIDE", _vmath(nt, "DOT_PRODUCT", a_moins_p, tuple(n), -1050, 550), den, -900, 600)
        echelle = _noeud(nt, "ShaderNodeVectorMath", -900, 450, operation="SCALE")
        nt.links.new(I, echelle.inputs[0])
        nt.links.new(s, echelle.inputs["Scale"])
        q = _vmath(nt, "ADD", P, echelle.outputs["Vector"], -750, 450)  # le point de la fenêtre sur le regard
        le_long = _vmath(nt, "DOT_PRODUCT", _vmath(nt, "SUBTRACT", q, tuple(a), -600, 450), tuple(t), -450, 450)
        sep = _noeud(nt, "ShaderNodeSeparateXYZ", -600, 300)
        nt.links.new(q, sep.inputs[0])
        z = sep.outputs["Z"]
        conds = [_math(nt, "LESS_THAN", den, -1e-4, -750, 750),
                 _math(nt, "GREATER_THAN", s, 0.0, -750, 700),
                 _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", le_long, 0.0, -350, 500), fen["demi_largeur"], -250, 500),
                 _math(nt, "GREATER_THAN", z, fen["bas"], -450, 300),
                 _math(nt, "LESS_THAN", z, fen["haut"], -450, 250)]
        passe = conds[0]
        for k, c in enumerate(conds[1:]):
            passe = _math(nt, "MULTIPLY", passe, c, -100 + 50 * k, 600)
        part = _math(nt, "MULTIPLY", part, passe, -100, 400)
    melange = _noeud(nt, "ShaderNodeMixShader", 100, 0)
    nt.links.new(part, melange.inputs["Fac"])
    nt.links.new(transparent.outputs[0], melange.inputs[1])
    nt.links.new(emission.outputs[0], melange.inputs[2])
    sortie = _noeud(nt, "ShaderNodeOutputMaterial", 300, 0)
    nt.links.new(melange.outputs[0], sortie.inputs["Surface"])
    try:
        m.blend_method = "BLEND"
    except (AttributeError, TypeError):
        pass
    return m


def toile(vue: dict, dossier: Path, collection) -> bpy.types.Object:
    c, u, v = vue["coin"], vue["axe_u"], vue["axe_v"]
    L, H = vue["largeur"], vue["hauteur"]
    point = lambda a, b: tuple(c[k] + a * L * u[k] + b * H * v[k] for k in range(3))
    sommets = [point(0, 0), point(1, 0), point(1, 1), point(0, 1)]
    maillage = bpy.data.meshes.new(PREFIXE + vue["id"])
    maillage.from_pydata(sommets, [], [(0, 1, 2, 3)])
    couche = maillage.uv_layers.new(name="UVMap")
    for i, (a, b) in enumerate(((0, 1), (1, 1), (1, 0), (0, 0))):  # ligne 0 de l'image = haut de l'image (v = 1 dans Blender)
        couche.data[i].uv = (a, b)
    image = bpy.data.images.load(str((dossier / vue["image"]).resolve()), check_existing=True)
    image.colorspace_settings.name = "AgX Base sRGB"
    image.alpha_mode = "STRAIGHT"
    hors_contraste(image)
    maillage.materials.append(materiau(vue, image))
    objet = bpy.data.objects.new(PREFIXE + vue["id"], maillage)
    objet.visible_shadow = False  # elle n'arrête pas le soleil
    objet.visible_diffuse = False
    objet.visible_glossy = False
    objet.visible_transmission = True  # vue à travers la vitre
    collection.objects.link(objet)
    return objet


def main() -> None:
    vues_json, sortie = sys.argv[sys.argv.index("--") + 1:][:2]
    vues_json = Path(vues_json)
    donnees = json.loads(vues_json.read_text(encoding="utf-8"))
    collection = bpy.data.collections.get(COLLECTION) or bpy.data.collections.new(COLLECTION)
    for o in list(collection.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for vue in sorted(donnees["vues"], key=lambda v: v.get("priorite", 0)):
        toile(vue, vues_json.parent, collection)
    # seulement aux moments de JOUR (les photos d'annonce sont prises de jour), comme dans le film
    jours = [s for s in bpy.data.scenes if s.get("jour")]
    for s in jours:
        if collection.name not in s.collection.children:
            s.collection.children.link(collection)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(sortie).resolve()))
    print(f"Vue par les fenêtres : {len(donnees['vues'])} toile(s), scènes de jour : {', '.join(s.name for s in jours)}")


if __name__ == "__main__":
    main()
