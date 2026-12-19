"""LES CONTOURS DES MEUBLES SUR LA PHOTO, dans l'atelier (choix de NT, 19/12/2026 : « Contours et clic d'abord »).

Dans « Voir depuis la photo », chaque meuble reconnu a son contour coloré (préparé par contours.py : rien ne se calcule ici) ; un
clic dedans le choisit, comme « Cliquer un meuble sur la photo ». Trait plein : contour net ; pointillés : contour incomplet ou non
lu. Passer la souris dessus dit son nom. Le clic continue aussi son chemin dans Blender : un meuble posé au même endroit reste
sélectionnable. Chargé par panneau.py, qui lui prête ses outils (`brancher`).
"""
import colorsys
import json
from pathlib import Path

import bpy

from contours import sous_le_point

P = {}
_CONTOURS, _TRACES, _TOUCHES = {}, {}, []
SURVOL = {}  # {"photo", "numero", "xy"} : le meuble sous la souris
DERNIER = {}  # le dernier clic : au même endroit, le clic suivant passe au meuble de derrière
TIRET, VIDE = 9.0, 6.0  # en points de la photo
MEME_ENDROIT = 8  # en points de l'écran


def brancher(outils):
    P.update(outils)


def contours_de(photo):
    if not _CONTOURS and P["ATELIER"].get("objets"):
        f = Path(P["ATELIER"]["objets"]).with_name("contours.json")
        _CONTOURS.update(json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {"": []})
    return _CONTOURS.get(photo) or []


def photo_a_l_ecran(context):
    """La photo affichée dans cette vue 3D, ou "" (hors de la vue photo, pendant « Modifier », contours éteints)."""
    wm, sp = context.window_manager, context.space_data
    if sp is None or sp.type != "VIEW_3D" or sp.region_3d is None or sp.region_3d.view_perspective != "CAMERA":
        return ""
    cam = context.scene.camera
    if cam is None or cam.name != "Atelya_Vue_photo" or P["modifier"].actif():
        return ""
    return wm.get("atelya_photo_vue") or ""


def cadre(context, photo):
    """Où est la photo à l'écran : (x du bord gauche, y du haut, largeur, hauteur), en points de la vue."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    region = next((r for r in context.area.regions if r.type == "WINDOW"), None)
    cam = context.scene.camera
    if region is None:
        return None
    pts = [location_3d_to_region_2d(region, context.space_data.region_3d, cam.matrix_world @ c) for c in cam.data.view_frame(scene=context.scene)]
    if any(p is None for p in pts):
        return None
    x, y = [p.x for p in pts], [p.y for p in pts]
    return min(x), max(y), max(x) - min(x), max(y) - min(y)


def point_de_la_photo(context, event, photo):
    """Le point de la photo sous la souris, ou None (hors de la photo, ou au-dessus du panneau)."""
    region = next((r for r in context.area.regions if r.type == "WINDOW"), None)
    for r in context.area.regions:
        if r.type in ("UI", "HEADER", "TOOL_HEADER", "TOOLS") and r.width > 1 and r.height > 1 \
                and r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height:
            return None
    c = cadre(context, photo)
    if region is None or c is None or c[2] < 1 or c[3] < 1:
        return None
    w, h = P["ATELIER"]["photos"][photo]["camera"]["format"]
    u, v = (event.mouse_x - region.x - c[0]) / c[2] * w, (c[1] - (event.mouse_y - region.y)) / c[3] * h
    return (u, v) if 0 <= u <= w and 0 <= v <= h else None


def nom_affiche(photo, numero):
    o = next((o for o in P["objets_des_photos"]().get(photo, []) if o.get("numero") == numero), {})
    sorte = o.get("categorie") or ""
    nom = P["NOMS_SIMPLES"].get(sorte, sorte.replace("_", " "))
    return nom[:1].upper() + nom[1:]


# ------------------------------------------------------------------------------------------------ le dessin

def _segments(ligne, plein):
    """Les segments d'un tour fermé ; en pointillés, découpés en tirets."""
    sortie = []
    for (x0, y0), (x1, y1) in zip(ligne, ligne[1:] + ligne[:1]):
        sortie.append((x0, y0, x1, y1))
    if plein:
        return [p for x0, y0, x1, y1 in sortie for p in ((x0, y0), (x1, y1))]
    tirets, s = [], 0.0
    for x0, y0, x1, y1 in sortie:
        long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        t = 0.0
        while long > 0 and t < long:
            phase = s % (TIRET + VIDE)
            pas = min((TIRET if phase < TIRET else TIRET + VIDE) - phase, long - t)
            pas = max(pas, 0.01)
            if phase < TIRET:
                a, b = t / long, (t + pas) / long
                tirets += [(x0 + a * (x1 - x0), y0 + a * (y1 - y0)), (x0 + b * (x1 - x0), y0 + b * (y1 - y0))]
            t += pas
            s += pas
    return tirets


def _traces(photo):
    """Ce qui se dessine, fait une seule fois par photo (la carte graphique garde les lignes)."""
    if photo not in _TRACES:
        import gpu
        from gpu_extras.batch import batch_for_shader
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon
        trait, fond = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR"), gpu.shader.from_builtin("UNIFORM_COLOR")
        sortie = []
        for c in contours_de(photo):
            points = [(x, y, 0.0) for l in c["lignes"] for x, y in _segments(l, c["etat"] == "net")]
            triangles = []
            for l in c["lignes"]:
                v = [Vector((x, y, 0.0)) for x, y in l]
                triangles += [tuple(v[i]) for t in tessellate_polygon([v]) for i in t]
            sortie.append((c, colorsys.hsv_to_rgb(c["teinte"], 0.75, 1.0), batch_for_shader(trait, "LINES", {"pos": points}),
                           batch_for_shader(fond, "TRIS", {"pos": triangles}) if triangles else None))
        _TRACES[photo] = (trait, fond, sortie)
    return _TRACES[photo]


def dessiner():
    context = bpy.context
    photo = photo_a_l_ecran(context)
    if not photo or not context.window_manager.atelya_contours or not contours_de(photo):
        return
    place = cadre(context, photo)
    if place is None:
        return
    import blf
    import gpu
    w, h = P["ATELIER"]["photos"][photo]["camera"]["format"]
    trait, fond, traces = _traces(photo)
    choisi = context.window_manager.get("atelya_objet") or ""
    survol = SURVOL.get("numero") if SURVOL.get("photo") == photo else None  # (pas celui de la photo d'avant)
    gpu.state.blend_set("ALPHA")
    with gpu.matrix.push_pop():
        gpu.matrix.translate((place[0], place[1], 0.0))
        gpu.matrix.scale((place[2] / w, -place[3] / h, 1.0))
        for c, couleur, lignes, plein in traces:
            est_choisi, survole = choisi == f"{photo}|{c['numero']}", survol == c["numero"]
            if plein is not None and (est_choisi or survole):
                fond.bind()
                fond.uniform_float("color", (*couleur, 0.30 if est_choisi else 0.15))
                plein.draw(fond)
            trait.bind()
            trait.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
            for epaisseur, teinte in ((5.0 if est_choisi else 3.5, (0.0, 0.0, 0.0, 0.45)), (3.5 if est_choisi else 2.0, (*couleur, 1.0))):
                trait.uniform_float("lineWidth", epaisseur)  # (un liseré sombre dessous : visible aussi sur un mur blanc)
                trait.uniform_float("color", teinte)
                lignes.draw(trait)
    c = next((c for c in contours_de(photo) if c["numero"] == survol), None)
    if c is not None:
        texte = nom_affiche(photo, c["numero"]) + {"incomplet": " (contour incomplet)", "rectangle": " (contour non lu)"}.get(c["etat"], "")
        x, y = SURVOL["xy"]
        blf.size(0, 15)
        blf.enable(0, blf.SHADOW)
        blf.shadow(0, 5, 0.0, 0.0, 0.0, 1.0)
        blf.color(0, 1.0, 1.0, 1.0, 1.0)
        blf.position(0, x + 16, y + 10, 0)
        blf.draw(0, texte)
        blf.disable(0, blf.SHADOW)
    gpu.state.blend_set("NONE")


# ------------------------------------------------------------------------------------------------ la souris

def choisir(context, photo, u, v, xy):
    """Le meuble cliqué, ou None. Au même endroit, le clic suivant passe à celui de derrière."""
    dessous = sous_le_point(contours_de(photo), u, v)
    if not dessous:
        DERNIER.clear()
        return None
    rang = 0
    if DERNIER.get("photo") == photo and abs(DERNIER["xy"][0] - xy[0]) + abs(DERNIER["xy"][1] - xy[1]) <= MEME_ENDROIT:
        rang = (DERNIER["rang"] + 1) % len(dessous)
    DERNIER.update(photo=photo, xy=xy, rang=rang)
    numero = dessous[rang]["numero"]
    wm = context.window_manager
    wm["atelya_objet"], wm["atelya_message"] = f"{photo}|{numero}", ""
    P["noter"](f"meuble cliqué sur la photo : {photo} n°{numero} ({nom_affiche(photo, numero)})")
    for a in context.screen.areas:
        a.tag_redraw()
    return numero


class _SurLaPhoto:
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return bool(context.area and P and photo_a_l_ecran(context))


class ATELYA_OT_clic_contour(_SurLaPhoto, bpy.types.Operator):
    bl_idname = "atelya.clic_contour"
    bl_label = "Choisir ce meuble de la photo"

    def invoke(self, context, event):
        photo = photo_a_l_ecran(context)
        uv = point_de_la_photo(context, event, photo)
        if uv is not None:
            choisir(context, photo, *uv, (event.mouse_x, event.mouse_y))
        return {"PASS_THROUGH"}  # le clic continue : un meuble posé au même endroit est aussi sélectionné


class ATELYA_OT_survol_contour(_SurLaPhoto, bpy.types.Operator):
    bl_idname = "atelya.survol_contour"
    bl_label = "Nom du meuble sous la souris"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and context.window_manager.atelya_contours

    def invoke(self, context, event):
        photo = photo_a_l_ecran(context)
        uv = point_de_la_photo(context, event, photo)
        dessous = sous_le_point(contours_de(photo), *uv) if uv is not None else []
        avant = SURVOL.get("numero")
        SURVOL.clear()
        if dessous:
            region = next(r for r in context.area.regions if r.type == "WINDOW")
            SURVOL.update(photo=photo, numero=dessous[0]["numero"], xy=(event.mouse_x - region.x, event.mouse_y - region.y))
        if dessous or avant is not None:
            context.area.tag_redraw()
        return {"PASS_THROUGH"}


class ATELYA_OT_montrer_contours(_SurLaPhoto, bpy.types.Operator):
    """La touche C, la souris sur la photo (ailleurs, C garde son usage dans Blender)."""
    bl_idname = "atelya.montrer_contours"
    bl_label = "Cacher ou remettre les contours"

    def execute(self, context):
        context.window_manager.atelya_contours = not context.window_manager.atelya_contours
        return {"FINISHED"}


CLASSES = (ATELYA_OT_clic_contour, ATELYA_OT_survol_contour, ATELYA_OT_montrer_contours)


def _redessiner(self, context):
    SURVOL.clear()
    for a in context.screen.areas if context.screen else ():
        a.tag_redraw()


def enregistrer_les_classes():
    bpy.types.WindowManager.atelya_contours = bpy.props.BoolProperty(
        name="Montrer les contours (touche C)", default=True, update=_redessiner,
        description="Le contour de chaque meuble reconnu sur la photo ; un clic sur un meuble le choisit, contours montrés ou cachés")
    for c in CLASSES:
        bpy.utils.register_class(c)
    if bpy.app.background:
        return
    bpy.types.SpaceView3D.draw_handler_add(dessiner, (), "WINDOW", "POST_PIXEL")
    touches = bpy.context.window_manager.keyconfigs.addon
    if touches is not None:
        carte = touches.keymaps.new(name="3D View", space_type="VIEW_3D")
        _TOUCHES.append(carte.keymap_items.new("atelya.clic_contour", "LEFTMOUSE", "PRESS", head=True))
        _TOUCHES.append(carte.keymap_items.new("atelya.montrer_contours", "C", "PRESS", head=True))
        _TOUCHES.append(carte.keymap_items.new("atelya.survol_contour", "MOUSEMOVE", "ANY", head=True))
