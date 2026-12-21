"""LEVER OU BAISSER UN OBJET, et AJOUTER UNE CLOISON absente du plan (deux demandes de NT, 21/12/2026).

Une cloison ajoutée se comporte comme un meuble posé (la choisir, la glisser, la tourner, la supprimer, revenir en arrière) : c'est
un bloc aux mesures demandées, avec la matière réellement posée sur les murs de la pièce. Elle est écrite à part, dans
cloisons-ajoutees.json. Ni logement.json ni la maquette de base ne changent : pièces, plinthes et surfaces ne la connaissent pas.
Chargé par panneau.py, qui lui prête ses outils (`brancher`)."""
import json
import math
import time
from pathlib import Path

import bpy
from mathutils import Euler, Quaternion, Vector

from cloisons_regles import accrocher, bout, entrer_dans_les_murs, faces, identifiant, lire, touche_un_mur

P = {}
EPAISSEUR = 0.07
_TRACE = {}  # le tracé en cours : {"a", "b"}
_ANNULER = {}


def brancher(outils):
    P.update(outils)


def est_une_cloison(o):
    return o is not None and o.get("sorte") == "cloison"


def cloisons():
    return [o for o in P["meubles"]() if est_une_cloison(o)]


def niveau(o):
    return float((P["piece_de"](o.location.x, o.location.y) or {}).get("niveau", 0.0))


def plafond():
    return float(P["ATELIER"].get("hauteur_sous_plafond") or 2.5)


# --------------------------------------------------------------------------------------------------------------- la hauteur

def mettre_a_la_hauteur(o, metres):
    """Le bas de l'objet à `metres` du sol de sa pièce, sans traverser ni le sol ni le plafond."""
    o.location.z = niveau(o) + max(0.0, min(metres, max(0.0, plafond() - float(o.get("hauteur", 0.0)))))


def _retenir():
    """Une valeur tapée dans une case : « Revenir en arrière » doit la connaître, une fois que NT a fini de la changer."""
    def pousser():
        if time.time() - _ANNULER["a"] < 0.5:
            return 0.3
        _ANNULER.pop("a")
        f = bpy.context.window_manager.windows[0]
        a = next(a for a in f.screen.areas if a.type == "VIEW_3D")
        with bpy.context.temp_override(window=f, area=a, region=next(r for r in a.regions if r.type == "WINDOW")):
            bpy.ops.ed.undo_push(message="Mesure changée")
        return None
    nouveau = "a" not in _ANNULER
    _ANNULER["a"] = time.time()
    if nouveau:
        bpy.app.timers.register(pousser, first_interval=0.6)


def _lire_hauteur(_wm):
    o = P["actif"]()
    return round((o.location.z - niveau(o)) * 100) if o is not None else 0


def _ecrire_hauteur(_wm, cm):
    o = P["actif"]()
    if o is not None:
        mettre_a_la_hauteur(o, cm / 100)
        _retenir()


class ATELYA_OT_monter(bpy.types.Operator):
    bl_idname = "atelya.monter"
    bl_label = "Monter ou descendre"
    bl_description = "Monte ou descend l'objet choisi ; il s'arrête au sol et au plafond"
    bl_options = {"REGISTER", "UNDO"}
    cm: bpy.props.FloatProperty(default=5.0)

    def execute(self, context):
        o = P["actif"]()
        if o is None:
            return {"CANCELLED"}
        mettre_a_la_hauteur(o, o.location.z - niveau(o) + self.cm / 100)
        return {"FINISHED"}


class ATELYA_OT_au_sol(bpy.types.Operator):
    bl_idname = "atelya.au_sol"
    bl_label = "Poser au sol"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = P["actif"]()
        if o is None:
            return {"CANCELLED"}
        mettre_a_la_hauteur(o, 0.0)
        return {"FINISHED"}


def dessiner_la_hauteur(b):
    col = b.column(align=True)
    col.enabled = P["actif"]() is not None
    col.prop(bpy.context.window_manager, "atelya_hauteur")
    ligne = col.row(align=True)
    for texte, cm in (("↑ 5 cm", 5), ("↓ 5 cm", -5), ("↑ 1 cm", 1), ("↓ 1 cm", -1)):
        ligne.operator("atelya.monter", text=texte).cm = cm
    col.operator("atelya.au_sol", icon="TRIA_DOWN_BAR")


# ------------------------------------------------------------------------------------------------------------ une cloison

def fiche(ident):
    """Comme un modèle du catalogue ; son « fichier » est ce programme, qui sait la refaire."""
    return {"id": ident, "nom": "Cloison", "fichier": __file__} if lire(ident) else None


def matiere_du_mur(nom):
    m = bpy.data.materials.get(nom)
    if m is None:  # la maquette a été refaite avec d'autres noms : la matière du premier mur
        c = bpy.data.collections.get("Murs")
        m = next((o.data.materials[0] for o in (c.objects if c else []) if o.type == "MESH" and o.data.materials), None)
    return m


def construire(ident):
    """Le bloc : longueur en x, épaisseur en y, le bas à z = 0. Rend (collection hors de la scène, taille)."""
    l, e, h, nom = lire(ident)
    x, y = l / 2, e / 2
    pts = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)]
    cotes = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    m = bpy.data.meshes.new("Cloison")
    m.from_pydata(pts, [], cotes)
    uv = m.uv_layers.new(name="UVMap")
    for p in m.polygons:  # en mètres, comme les murs
        n = p.normal
        for i in p.loop_indices:
            v = m.vertices[m.loops[i].vertex_index].co
            uv.data[i].uv = (v.x, v.y) if abs(n.z) > 0.5 else (v.x, v.z) if abs(n.y) > 0.5 else (v.y, v.z)
    m.materials.append(matiere_du_mur(nom))
    coll = bpy.data.collections.new("ABO_" + ident)
    coll.objects.link(bpy.data.objects.new("Cloison ajoutée", m))
    coll.use_fake_user = True
    return coll, Vector((l, e, h))


def matiere_des_murs(piece):
    """La matière la plus présente sur les murs de la pièce, telle qu'on la voit dans la maquette."""
    poids, vue, base = {}, bpy.context.evaluated_depsgraph_get(), bpy.context.scene.objects
    for a, b, n in P["murs_de"](piece):
        for k in (0.25, 0.5, 0.75):
            depart = a.lerp(b, k) + n * 0.15
            depart.z = float(piece.get("niveau", 0.0)) + 1.5
            ok, _l, _n, face, o, _m = bpy.context.scene.ray_cast(vue, depart, -n, distance=0.4)
            if not ok or o.name not in base or not (o.name.startswith("peau__") or any(c.name == "Murs" for c in o.users_collection)):
                continue
            o = o.original
            if o.data.materials and face < len(o.data.polygons):
                m = o.data.materials[o.data.polygons[face].material_index]
                poids[m.name] = poids.get(m.name, 0.0) + (b - a).length
    if poids:
        return max(poids, key=poids.get)
    m = matiere_du_mur("")
    return m.name if m else ""


def cotes_de(piece, sauf=None):
    """Les murs où une cloison s'accroche : ceux de la pièce, et les cloisons déjà ajoutées."""
    cotes = [((a.x, a.y), (b.x, b.y)) for a, b, _n in P["murs_de"](piece)]
    for o in cloisons():
        if o is not sauf:
            cotes += [(a, b) for a, b, _n in faces(o.location.x, o.location.y, o.rotation_euler.z, float(o["largeur"]), float(o["profondeur"]))]
    return cotes


def ajouter(piece, a, b):
    a, b = entrer_dans_les_murs(a, b, cotes_de(piece))
    l = math.dist(a, b)
    ident = identifiant(l, EPAISSEUR, plafond(), matiere_des_murs(piece))
    o = P["poser"]("cloison", fiche(ident), piece, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2,
                   math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), geste=False)
    o.name = f"Cloison {len(cloisons())}"
    o["ajoutee_le"] = time.strftime("%Y-%m-%d %H:%M")
    P["noter"](f"cloison ajoutée ({l * 100:.0f} cm)", o)
    return o


def changer(o, longueur=None, epaisseur=None, hauteur=None):
    """D'autres mesures. En changeant la longueur, le bout qui touche un mur ne bouge pas."""
    l, e, h, matiere = lire(o["modele"])
    nl, ne, nh = max(0.05, longueur or l), max(0.02, epaisseur or e), max(0.05, min(hauteur or h, plafond()))
    if abs(nl - l) > 1e-4:
        c, s = math.cos(o.rotation_euler.z), math.sin(o.rotation_euler.z)
        piece, sens = P["piece_de"](o.location.x, o.location.y), 1
        if piece is not None:
            bouts = [(o.location.x + c * k * (l / 2 - 0.012), o.location.y + s * k * (l / 2 - 0.012)) for k in (-1, 1)]
            debut, fin = (touche_un_mur(p, cotes_de(piece, sauf=o)) for p in bouts)
            sens = -1 if fin and not debut else 1
        o.location.x += sens * c * (nl - l) / 2
        o.location.y += sens * s * (nl - l) / 2
    ident = identifiant(nl, ne, nh, matiere)
    coll, taille = P["modele"](fiche(ident))
    o.instance_collection, o["modele"] = coll, ident
    o["largeur"], o["profondeur"], o["hauteur"] = taille.x, taille.y, taille.z


def _mesure(rang, nom):
    def lire_la_case(_wm):
        o = P["actif"]()
        return round(lire(o["modele"])[rang] * 100) if est_une_cloison(o) else 0

    def ecrire_la_case(_wm, cm):
        o = P["actif"]()
        if est_une_cloison(o) and cm > 0 and cm != lire_la_case(None):
            changer(o, **{nom: cm / 100})
            _retenir()
    return lire_la_case, ecrire_la_case


def dessiner_la_cloison(b):
    col, wm = b.column(align=True), bpy.context.window_manager
    for nom in ("atelya_cloison_longueur", "atelya_cloison_epaisseur", "atelya_cloison_hauteur"):
        col.prop(wm, nom)
    b.operator("atelya.enlever", text="Supprimer cette cloison", icon="TRASH")


# ------------------------------------------------------------------------------------------------------------ l'enregistrement

def fichier():
    return Path(P["ATELIER"]["poses"]).with_name("cloisons-ajoutees.json") if P["ATELIER"].get("poses") else None


def enregistrer():
    liste = []
    for o in cloisons():
        l, e, h, matiere = lire(o["modele"])
        c, s = math.cos(o.rotation_euler.z) * l / 2, math.sin(o.rotation_euler.z) * l / 2
        liste.append(P["etat"](o) | {
            "extremites": [[round(o.location.x - c, 3), round(o.location.y - s, 3)], [round(o.location.x + c, 3), round(o.location.y + s, 3)]],
            "epaisseur": e, "hauteur": h, "matiere": matiere, "date": o.get("ajoutee_le"), "statut": "ajoutée par NT dans l'atelier"})
    f = fichier()
    if liste or f.is_file():
        f.write_text(json.dumps({"logement": P["ATELIER"].get("logement"), "cloisons": liste}, ensure_ascii=False, indent=1), encoding="utf-8")


def enregistrees():
    f = fichier()
    return json.loads(f.read_text(encoding="utf-8")).get("cloisons", []) if f is not None and f.is_file() else []


# ------------------------------------------------------------------------------------------------------------------ le tracé

def dessiner_le_trace():
    if not _TRACE.get("a"):
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d as ecran
    from gpu_extras.batch import batch_for_shader
    region, r3d = bpy.context.region, bpy.context.region_data
    a, b, z = _TRACE["a"], _TRACE.get("b") or _TRACE["a"], _TRACE["z"]
    long = math.dist(a, b)
    pa, pb = (ecran(region, r3d, Vector((*p, z))) for p in (a, b))
    if pa is None or pb is None:
        return
    gpu.state.blend_set("ALPHA")
    if long > 0.01:
        f = faces((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2(b[1] - a[1], b[0] - a[0]), long, EPAISSEUR)
        coins = [ecran(region, r3d, Vector((*p, z))) for p in (f[0][0], f[0][1], f[1][1], f[1][0])]
        if all(coins):
            s = gpu.shader.from_builtin("UNIFORM_COLOR")
            s.uniform_float("color", (1.0, 0.45, 0.1, 0.9))
            batch_for_shader(s, "TRIS", {"pos": [tuple(c) for c in coins]}, indices=[(0, 1, 2), (0, 2, 3)]).draw(s)
    blf.size(0, 20)
    blf.enable(0, blf.SHADOW)
    blf.shadow(0, 5, 0.0, 0.0, 0.0, 1.0)
    blf.color(0, 1.0, 1.0, 1.0, 1.0)
    blf.position(0, pb.x + 16, pb.y + 12, 0)
    blf.draw(0, f"{long * 100:.0f} cm")
    blf.disable(0, blf.SHADOW)
    gpu.state.blend_set("NONE")


class ATELYA_OT_cloison(bpy.types.Operator):
    bl_idname = "atelya.cloison"
    bl_label = "Ajouter une cloison"
    bl_description = "La vue passe au-dessus de la pièce choisie : cliquez où la cloison commence, puis où elle finit"

    def invoke(self, context, event):
        self.piece = P["piece_par_id"](context.window_manager.atelya_piece)
        aire, sp = P["vue_3d"](context)
        if self.piece is None or sp is None:
            return {"CANCELLED"}
        bpy.ops.atelya.piece()
        self.aire, r3d = aire, sp.region_3d
        r3d.view_rotation, r3d.view_perspective = Quaternion((1, 0, 0, 0)), "ORTHO"
        self.cotes, self.z = cotes_de(self.piece), float(self.piece.get("niveau", 0.0))
        _TRACE.clear()
        _TRACE["z"] = self.z
        context.window_manager.modal_handler_add(self)
        context.window.cursor_modal_set("CROSSHAIR")
        aire.header_text_set("Cliquez où la cloison commence (Échap pour annuler)")
        return {"RUNNING_MODAL"}

    def point(self, event):
        """Le point du sol sous la souris, ou None hors de la vue (ou sur le panneau)."""
        from bpy_extras import view3d_utils
        for r in self.aire.regions:
            if r.type != "WINDOW" and r.width > 1 and r.height > 1 and r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height:
                return None
        r = next(r for r in self.aire.regions if r.type == "WINDOW")
        xy = (event.mouse_x - r.x, event.mouse_y - r.y)
        if not (0 <= xy[0] < r.width and 0 <= xy[1] < r.height):
            return None
        r3d = self.aire.spaces.active.region_3d
        o, d = view3d_utils.region_2d_to_origin_3d(r, r3d, xy), view3d_utils.region_2d_to_vector_3d(r, r3d, xy)
        q = o + d * ((self.z - o.z) / d.z)
        return q.x, q.y

    def finir(self, context):
        _TRACE.clear()
        context.window.cursor_modal_restore()
        self.aire.header_text_set(None)
        r3d = self.aire.spaces.active.region_3d
        r3d.view_rotation, r3d.view_perspective = Euler((math.radians(10), 0.0, 0.0)).to_quaternion(), "PERSP"
        r3d.view_distance = max(r3d.view_distance, 6.0)  # (d'assez haut pour voir la cloison entre les murs)
        self.aire.tag_redraw()

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"}:
            self.finir(context)
            return {"CANCELLED"}
        if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"}:
            return {"PASS_THROUGH"}  # (se rapprocher ou glisser la vue pendant le tracé)
        p = self.point(event)
        if p is None:
            return {"RUNNING_MODAL"}
        depart = _TRACE.get("a") if _TRACE.get("parti") else None
        if depart is None:
            _TRACE["a"] = accrocher(p, self.cotes)
        else:
            _TRACE["b"] = bout(depart, p, self.cotes)
        self.aire.tag_redraw()
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if depart is None:
            _TRACE["parti"] = True
            self.aire.header_text_set("Cliquez où elle finit (Échap pour annuler)")
            return {"RUNNING_MODAL"}
        a, b = depart, _TRACE["b"]
        if math.dist(a, b) < 0.10:  # (un double clic : on attend un vrai deuxième point)
            return {"RUNNING_MODAL"}
        self.finir(context)
        ajouter(self.piece, a, b)
        bpy.ops.ed.undo_push(message="Cloison ajoutée")
        return {"FINISHED"}


CLASSES = (ATELYA_OT_monter, ATELYA_OT_au_sol, ATELYA_OT_cloison)


def enregistrer_les_classes():
    wm, cm = bpy.types.WindowManager, {"min": 0, "max": 2000, "step": 5}
    wm.atelya_hauteur = bpy.props.IntProperty(name="Hauteur du sol (cm)", description="Hauteur du bas de l'objet au-dessus du sol",
                                              get=_lire_hauteur, set=_ecrire_hauteur, **cm)
    for rang, (nom, libelle) in enumerate((("longueur", "Longueur (cm)"), ("epaisseur", "Épaisseur (cm)"), ("hauteur", "Hauteur (cm)"))):
        lecture, ecriture = _mesure(rang, nom)
        setattr(wm, f"atelya_cloison_{nom}", bpy.props.IntProperty(name=libelle, get=lecture, set=ecriture, **cm))
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.SpaceView3D.draw_handler_add(dessiner_le_trace, (), "WINDOW", "POST_PIXEL")
