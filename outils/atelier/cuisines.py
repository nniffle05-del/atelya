"""AJOUTER DES MEUBLES DE CUISINE SUR MESURE (choix de NT, 21/12/2026 : « Outil Cuisine sur mesure »).

Deux clics le long d'un mur, vu de dessus : une rangée de meubles bas, de meubles hauts ou de colonnes se dessine pile entre les
deux, avec les façades de moteur/blender/cuisine.py. Comme une cloison ajoutée (cloisons.py), une rangée est un « meuble » dont le
modèle est refait d'après ses mesures ; elle est écrite à part dans cuisine-ajoutee.json, et ni logement.json ni la maquette de base
ne changent. Repère d'une rangée : largeur en x, avant vers -y, bas à z = 0. Chargé par panneau.py (`brancher`)."""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import cloisons as murs
from cuisines_regles import (DEBORD, ELEMENTS, GENRES, caches, coins, droite, elements, etendue, fusionner, identifiant, les_trous,
                             lire, morceaux_du_plan, point, rebord, suivant, tracer, trou_de_la_cuve, ts)

sys.path.append(str(Path(__file__).resolve().parents[2] / "moteur" / "blender"))
from sur_mesure import boite as bloc, lineaire, materiau  # noqa: E402  (avant cuisine.py, qui s'en sert)
import cuisine as gamme  # noqa: E402  (les façades d'Atelya)

P = {}
_TRACE, _COULEUR = {}, {}
EP, PLAN, PLINTHE = 0.018, 0.038, 0.10
FACADES = [("uni:F0F0ED", "Blanc"), ("bois:CBAA80", "Bois clair"), ("bois:7A5638", "Bois foncé"), ("uni:C9C8C4", "Gris clair"),
           ("uni:55585C", "Gris foncé"), ("uni:26272A", "Noir"), ("uni:4F6354", "Vert"), ("uni:33465C", "Bleu")]
PLANS = [("bois:B98A5A", "Bois"), ("uni:EEEDE9", "Blanc"), ("uni:232325", "Noir"), ("uni:8E8E8C", "Gris"), ("uni:D6C8AF", "Beige")]
POIGNEES = [("barres", "Barres"), ("aucune", "Sans poignée"), ("boutons", "Boutons"), ("profil", "Profil en haut")]
NOMS = {"bas": "Meubles bas", "haut": "Meubles hauts", "colonne": "Colonnes"}


def brancher(outils):
    P.update(outils)


def est_une_cuisine(o):
    return o is not None and o.get("sorte") == "cuisine"


def rangees():
    return [o for o in P["meubles"]() if est_une_cuisine(o)]


def fiche(ident):
    return {"id": ident, "nom": "Cuisine", "fichier": __file__} if lire(ident) else None


# ------------------------------------------------------------------------------------------------------------- le dessin

def _rgb(texte):
    return tuple(int(texte[i:i + 2], 16) for i in (0, 2, 4))


def matiere(code):
    """« uni:RRGGBB » ou « bois:RRGGBB » (l'image de bois de la bibliothèque, ramenée à cette couleur)."""
    sorte, teinte = code.split(":")
    if sorte == "uni":
        return materiau("Cuisine_" + code, _rgb(teinte), 0.35)
    m = bpy.data.materials.get("Cuisine_" + code)
    if m is not None:
        return m
    m = materiau("Cuisine_" + code, _rgb(teinte), 0.45)
    f = Path(__file__).resolve().parents[3] / "atelya" / "bibliotheque" / "matieres" / "bois_cuisine" / "couleur.jpg"
    if not f.is_file():
        return m  # (sans l'image : la couleur unie)
    n, liens = m.node_tree.nodes, m.node_tree.links
    image = n.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(f), check_existing=True)
    gris = n.new("ShaderNodeRGBToBW")
    veine = n.new("ShaderNodeMapRange")  # les veines, adoucies, autour de la couleur demandée
    veine.inputs["From Min"].default_value, veine.inputs["From Max"].default_value = 0.03, 0.28
    veine.inputs["To Min"].default_value, veine.inputs["To Max"].default_value = 0.72, 1.18
    fois = n.new("ShaderNodeVectorMath")
    fois.operation = "SCALE"
    fois.inputs[0].default_value = lineaire(_rgb(teinte))
    liens.new(image.outputs["Color"], gris.inputs["Color"])
    liens.new(gris.outputs["Val"], veine.inputs["Value"])
    liens.new(veine.outputs["Result"], fois.inputs["Scale"])
    liens.new(fois.outputs["Vector"], next(x for x in n if x.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def _fil_du_bois(o, k):
    """Le bois à sa taille réelle (l'image couvre 60 cm), le fil à l'horizontale, décalé d'une façade à l'autre."""
    me = o.data
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        axe = max(range(3), key=lambda i: abs(f.normal[i]))
        long, large = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axe]
        for i in f.loop_indices:
            c = me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv = (c[large] / 0.6 + k * 0.37, c[long] / 1.3 + k * 0.61)


def _poignee(sorte, cx, z0, l, h, y, haut, tiroir, coll):
    metal = materiau("Cuisine_poignee", (150, 149, 146), 0.3, 1.0)
    if sorte == "profil":
        bloc("Profil", (cx, y - 0.003, z0 + h - 0.018 if haut else z0), (l - 0.004, 0.006, 0.018), metal, None, coll, biseau=0.0)
    elif sorte == "boutons":
        bloc("Bouton", (cx if tiroir else cx + l / 2 - 0.045, y - 0.011, z0 + h - 0.09 if haut else z0 + 0.06), (0.024, 0.022, 0.024), metal,
             None, coll, biseau=0.006)
    elif sorte == "barres":
        if tiroir:
            bl, z = min(0.16, l * 0.5), z0 + h - 0.05
            pieces = [((cx, z), (bl, 0.010, 0.010), 0.027), ((cx - bl / 2 + 0.005, z), (0.010, 0.027, 0.010), 0.0135),
                      ((cx + bl / 2 - 0.005, z), (0.010, 0.027, 0.010), 0.0135)]
        else:
            bl, x = min(0.16, h * 0.4), cx + l / 2 - 0.045
            z = z0 + h - 0.05 - bl if haut else z0 + 0.05
            pieces = [((x, z), (0.012, 0.010, bl), 0.027), ((x, z), (0.012, 0.027, 0.010), 0.0135),
                      ((x, z + bl - 0.010), (0.012, 0.027, 0.010), 0.0135)]
        for (px, pz), taille, devant in pieces:
            bloc("Poignee", (px, y - devant, pz), taille, metal, None, coll, biseau=0.0)


def construire(ident):
    """Les caissons creux (on voit dedans quand un élément est ouvert), les façades, la plinthe et le plan de travail."""
    p = lire(ident)
    g, l, prof, h = p["g"], p["l"], p["p"], p["h"]
    coll = bpy.data.collections.new("ABO_cuisine")
    coll.use_fake_user = True
    facades, interieur = matiere(p["f"]), materiau("Cuisine_interieur", (236, 235, 230), 0.5)
    au_sol = g != "haut"
    bas, haut = (PLINTHE if au_sol else 0.0), (h - PLAN if g == "bas" else h)
    pc, yc = prof - gamme.EP_FACADE, gamme.EP_FACADE / 2  # profondeur et centre des caissons, derrière les façades
    compte = [0]

    def boite(nom, centre, taille, mat, biseau=0.0):
        o = bloc(nom, centre, taille, mat, None, coll, biseau=biseau)
        if mat.name.startswith("Cuisine_bois"):
            compte[0] += 1
            _fil_du_bois(o, 0 if nom == "Plan" else compte[0])  # (le plan garde son dessin autour d'une découpe)
        return o

    def facade(cx, z0, ll, hh, tiroir=False, poignee_haute=True, muette=False):
        boite("Facade", (cx, -prof / 2 + gamme.EP_FACADE / 2, z0 + gamme.JOUR / 2),
              (ll - gamme.JOUR, gamme.EP_FACADE - 0.001, hh - gamme.JOUR), facades, 0.0015)
        if not muette:
            _poignee(p.get("po", "aucune"), cx, z0, ll, hh, -prof / 2, poignee_haute, tiroir, coll)

    vides = les_trous(p.get("tr"))

    def sous_la_cuve(x):  # (le haut libre du caisson à cet endroit : rien ne traverse la cuve d'un évier)
        return min([haut] + [h - t[4] - 0.01 for t in vides if abs(x - t[0]) < t[2] / 2 + EP])

    cg, cd, suite = p.get("cg", 0.0), p.get("cd", 0.0), p["e"]
    pas = (l - cg - cd) / len(suite)
    for x in (-l / 2 + EP / 2, l / 2 - EP / 2):  # les deux joues
        z = 0.0 if g == "colonne" else bas
        boite("Joue", (x, yc, z), (EP, pc, haut - z), facades)
    if cg:
        facade(-l / 2 + cg / 2, bas, cg, haut - bas, muette=True)
    if cd:
        facade(l / 2 - cd / 2, bas, cd, haut - bas, muette=True)
    for i, e in enumerate(suite):
        cx = -l / 2 + cg + (i + 0.5) * pas
        ouvert_dessous = g == "bas" and e == "v"  # la place d'un lave-vaisselle : jusqu'au sol
        if i:
            boite("Separation", (cx - pas / 2, yc, bas), (EP, pc - 0.002, max(sous_la_cuve(cx - pas / 2) - bas, 0.05)), interieur)
        dedans = pas - EP - 0.002
        if not ouvert_dessous:
            boite("Fond", (cx, prof / 2 - 0.004, bas), (dedans, 0.008, haut - bas), interieur)
            boite("Dessous", (cx, yc, bas), (dedans, pc - 0.010, EP), interieur)
        if g != "bas":
            boite("Dessus", (cx, yc, haut - EP), (dedans, pc - 0.010, EP), interieur)
        if e == "o":
            n = max(1, round((haut - bas) / 0.38) - 1)
            libre = min([haut] + [h - t[4] - 0.01 for t in vides if abs(cx - t[0]) < (t[2] + pas) / 2])
            for z in (bas + (haut - bas) * (j + 1) / (n + 1) for j in range(n)):
                if z + EP < libre:
                    boite("Etagere", (cx, yc, z), (dedans, pc - 0.03, EP), interieur)
        elif e == "t":
            z = bas
            for part in (0.44, 0.34, 0.22):
                facade(cx, z, pas, (haut - bas) * part, tiroir=True)
                z += (haut - bas) * part
        elif e == "p":
            n = 2 if pas > 0.7 else 1
            for j in range(n):
                facade(cx - pas / 2 + (j + 0.5) * pas / n, bas, pas / n, haut - bas, poignee_haute=au_sol)
        elif e in "bh":
            coupe = min(0.88 if e == "b" else 1.55, haut - 0.3)
            facade(cx, bas, pas, coupe - bas)
            facade(cx, coupe, pas, haut - coupe, poignee_haute=False)
        elif e == "f":
            facade(cx, bas, pas, 0.80 - bas)
            if haut > 1.55:
                facade(cx, 1.42, pas, haut - 1.42, poignee_haute=False)
            for z in (0.80, 1.42 - EP):
                boite("Tablette", (cx, yc, z), (dedans, pc - 0.010, EP), interieur)
        if au_sol and not ouvert_dessous:
            a = -l / 2 if i == 0 else cx - pas / 2
            b = l / 2 if i == len(suite) - 1 else cx + pas / 2
            sombre = facades if p["f"].startswith("uni") else materiau("Cuisine_plinthe", (92, 78, 62), 0.5)
            boite("Plinthe", ((a + b) / 2, -prof / 2 + 0.06, 0.0), (b - a, 0.016, PLINTHE), sombre)
    if g == "bas":
        for cx, cy, ll, pp in morceaux_du_plan(l, prof + DEBORD, p.get("tr")):
            boite("Plan", (cx, cy - DEBORD / 2, h - PLAN), (ll, pp, PLAN), matiere(p["pl"]), 0.0 if p.get("tr") else 0.003)
    return coll, Vector((l, prof, h))


# ------------------------------------------------------------------------------------------------------- poser et changer

def _en_place(o):
    return {"x": o.location.x, "y": o.location.y, "angle": o.rotation_euler.z, "l": float(o["largeur"]), "p": float(o["profondeur"])}


def _coins(o, devant=0.0):
    e = _en_place(o)
    return coins(e["x"], e["y"], e["angle"], e["l"], e["p"], devant)


def _meme_hauteur(o, z0, z1):
    return o.location.z < z1 - 0.03 and o.location.z + float(o["hauteur"]) > z0 + 0.03


def _faces_des_cloisons():
    return [f for c in murs.cloisons()
            for f in murs.faces(c.location.x, c.location.y, c.rotation_euler.z, float(c["largeur"]), float(c["profondeur"]))]


def refaire(o, **nouveau):
    p = lire(o["modele"])
    p.update(nouveau)
    ident = identifiant(p)
    if ident != o["modele"]:
        coll, taille = P["modele"](fiche(ident))
        o.instance_collection, o["modele"] = coll, ident
        o["largeur"], o["profondeur"], o["hauteur"] = taille.x, taille.y, taille.z


def revoir_les_angles():
    """Où deux rangées se rejoignent en angle, la partie cachée de l'une reçoit un panneau plein, sans porte ni poignée."""
    for o in rangees():
        voisins = [_en_place(v) for v in rangees() if v is not o and _meme_hauteur(v, o.location.z, o.location.z + float(o["hauteur"]))]
        g, d = caches(_en_place(o), voisins)
        p = lire(o["modele"])
        if abs(p.get("cg", 0.0) - g) > 0.004 or abs(p.get("cd", 0.0) - d) > 0.004:
            n = min(len(p["e"]), max(1, round((p["l"] - g - d) / 0.6)))  # (moins de place : moins d'éléments)
            refaire(o, cg=g, cd=d, e=elements(p["e"], n, p["g"]))


def vrais_murs():
    """Les murs de toutes les pièces (et les cloisons ajoutées), mis bout à bout ; pas les limites ouvertes entre deux pièces."""
    vue, base, sortie = bpy.context.evaluated_depsgraph_get(), bpy.context.scene.objects, []
    for piece in P["ATELIER"]["pieces"]:
        z = float(piece.get("niveau", 0.0)) + 0.5
        for a, b, n in P["murs_de"](piece):
            touches = 0
            for k in (0.2, 0.5, 0.8):
                depart = a.lerp(b, k) + n * 0.10
                depart.z = z
                ok, _l, _n, _f, o, _m = bpy.context.scene.ray_cast(vue, depart, -n, distance=0.30)
                touches += bool(ok and o.name in base)
            if touches >= 2:
                sortie.append(droite((a.x, a.y), (b.x, b.y), (n.x, n.y)))
    return fusionner(sortie + [droite(a, b, n) for a, b, n in _faces_des_cloisons()])


def sommets():
    return [tuple(q) for p in P["ATELIER"]["pieces"] for q in p["contour"]] + [q for f in _faces_des_cloisons() for q in f[:2]]


def voisins_de(genre):
    z, h = GENRES[genre]["z"], GENRES[genre]["h"]
    return [_coins(o, DEBORD if lire(o["modele"])["g"] == "bas" else 0.0) for o in rangees() if _meme_hauteur(o, z, z + h)]


def ajouter(genre, d, a, b, geste=True, **choix):
    """Une rangée du genre voulu contre la droite de mur d, de a à b. `choix` : e, f, pl, po, h, p, z (sinon comme la dernière posée)."""
    normal = GENRES[genre]
    avant = next((lire(o["modele"]) for o in reversed(rangees()) if lire(o["modele"])["g"] == genre), None) or \
        {"f": "uni:F0F0ED" if genre == "bas" else "bois:CBAA80", "po": "aucune" if genre == "bas" else "barres"}
    prof, e = float(choix.get("p", normal["p"])), choix.get("e", "")
    q = {"g": genre, "l": b - a, "p": prof, "h": choix.get("h", normal["h"]), "f": choix.get("f", avant["f"]),
         "po": choix.get("po", avant["po"]), "e": elements(e, len(e) or max(1, round((b - a) / 0.6)), genre)}
    if genre == "bas":
        q["pl"] = choix.get("pl", avant.get("pl", PLANS[0][0]))
    x, y = point(d, (a + b) / 2, prof / 2)
    piece = P["piece_de"](x, y) or P["piece_de"](*point(d, (a + b) / 2, prof + 0.2)) or P["ATELIER"]["pieces"][0]
    n = 1 + sum(1 for r in rangees() if lire(r["modele"])["g"] == genre)
    o = P["poser"]("cuisine", fiche(identifiant(q)), piece, x, y, math.degrees(math.atan2(d["n"][0], -d["n"][1])), geste=False)
    o.name = f"{NOMS[genre]} {n}"
    o["ajoutee_le"] = time.strftime("%Y-%m-%d %H:%M")
    o.location.z += choix.get("z", normal["z"])
    revoir_les_angles()
    if geste:
        P["noter"](f"cuisine : {NOMS[genre].lower()} ({(b - a) * 100:.0f} cm)", o)
    return o


def changer_la_longueur(o, l):
    """Le bout qui touche un mur ou une autre rangée ne bouge pas."""
    e, l = _en_place(o), max(0.10, l)
    c, s = math.cos(e["angle"]), math.sin(e["angle"])
    d = {"u": (c, s), "n": (s, -c), "c": 0.0}
    d["c"] = ts(d, _coins(o)[2])[1]
    t = ts(d, (e["x"], e["y"]))[0]
    crans = [q[0] for q in (ts(d, v) for v in sommets()) if -0.05 <= q[1] <= e["p"] + 0.05]
    for v in rangees():
        if v is not o and _meme_hauteur(v, o.location.z, o.location.z + float(o["hauteur"])):
            z = etendue(d, _coins(v, DEBORD))
            crans += list(z[:2]) if z[3] > 0.03 and z[2] < e["p"] - 0.03 else []
    a_gauche, a_droite = (any(abs(k - (t + sens * e["l"] / 2)) < 0.03 for k in crans) for sens in (-1, 1))
    sens = -1 if a_droite and not a_gauche else 1
    o.location.x += sens * c * (l - e["l"]) / 2
    o.location.y += sens * s * (l - e["l"]) / 2
    refaire(o, l=l, tr=None)


def dessous(o):
    """La rangée de meubles bas sous cet objet, ou None."""
    for r in rangees():
        if lire(r["modele"])["g"] == "bas":
            q = r.matrix_world.inverted() @ o.location
            if abs(q.x) <= float(r["largeur"]) / 2 and abs(q.y) <= float(r["profondeur"]) / 2 + 0.05:
                return r
    return None


# ---------------------------------------------------------------------------------------------------------------- le panneau

def _choisie():
    o = P["actif"]()
    return o if est_une_cuisine(o) else None


def _mesure(cle):
    def lecture(_wm):
        o = _choisie()
        return round(lire(o["modele"])[cle] * 100) if o else 0

    def ecriture(_wm, cm):
        o = _choisie()
        if o is None or cm <= 0 or cm == lecture(None):
            return
        dedans = [m for m in P["meubles"]() if not est_une_cuisine(m) and any(r is o for r, _k in trous_de(m))]  # (l'évier suit)
        if cle == "l":
            changer_la_longueur(o, cm / 100)
        elif cle == "p":  # le dos reste contre le mur
            ecart = (max(0.15, cm / 100) - float(o["profondeur"])) / 2
            o.location.x += math.sin(o.rotation_euler.z) * ecart
            o.location.y -= math.cos(o.rotation_euler.z) * ecart
            refaire(o, p=max(0.15, cm / 100))
        else:
            refaire(o, h=max(0.30, min(cm / 100, murs.plafond() - (o.location.z - murs.niveau(o)))))
        for m in dedans:
            encastrer(m)
        revoir_les_angles()
        murs._retenir()
    return lecture, ecriture


def _nombre(_wm):
    o = _choisie()
    return len(lire(o["modele"])["e"]) if o else 1


def _changer_le_nombre(_wm, n):
    o = _choisie()
    if o is not None and n != _nombre(None):
        p = lire(o["modele"])
        refaire(o, e=elements(p["e"], n, p["g"]))
        murs._retenir()


def _liste(cle, choix):
    def lecture(_wm):
        o = _choisie()
        v = lire(o["modele"]).get(cle) if o else None
        return next((i for i, (c, _n) in enumerate(choix) if c == v), len(choix))

    def ecriture(_wm, i):
        o = _choisie()
        if o is not None and i < len(choix):
            refaire(o, **{cle: choix[i][0]})
            murs._retenir()
    return lecture, ecriture


def _lire_couleur(_wm):
    o = _choisie()
    return tuple(lineaire(_rgb(lire(o["modele"])["f"].split(":")[1]))) if o else (1.0, 1.0, 1.0)


def _ecrire_couleur(_wm, valeur):
    """La couleur suit la roue : la rangée est refaite une fois que NT s'arrête un instant."""
    o = _choisie()
    if o is None:
        return
    nouveau = "a" not in _COULEUR
    srgb = [round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)) for v in (max(0.0, min(1.0, v)) for v in valeur)]
    _COULEUR.update(a=time.time(), nom=o.name, hexa="%02X%02X%02X" % tuple(srgb))

    def appliquer():
        if time.time() - _COULEUR["a"] < 0.3:
            return 0.15
        r = bpy.data.objects.get(_COULEUR["nom"])
        if est_une_cuisine(r):
            refaire(r, f=lire(r["modele"])["f"].split(":")[0] + ":" + _COULEUR["hexa"])
            murs._retenir()
        _COULEUR.clear()
        return None
    if nouveau:
        bpy.app.timers.register(appliquer, first_interval=0.3)


class ATELYA_OT_cuisine_element(bpy.types.Operator):
    bl_idname = "atelya.cuisine_element"
    bl_label = "Changer cet élément"
    bl_description = "Un clic passe à la sorte suivante : porte, tiroirs, étagères, vide pour un appareil"
    bl_options = {"REGISTER", "UNDO"}
    rang: bpy.props.IntProperty()

    def execute(self, context):
        o = _choisie()
        if o is None:
            return {"CANCELLED"}
        p = lire(o["modele"])
        refaire(o, e=suivant(p["e"], min(self.rang, len(p["e"]) - 1), p["g"]))
        return {"FINISHED"}


class ATELYA_OT_sur_le_plan(bpy.types.Operator):
    bl_idname = "atelya.sur_le_plan"
    bl_label = "Poser sur le plan de travail"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = P["actif"]()
        r = dessous(o) if o else None
        if r is None:
            return {"CANCELLED"}
        reboucher_pour(o)
        o.location.z = r.location.z + float(r["hauteur"])
        return {"FINISHED"}


def points_de(o, repere):
    """Les points de l'objet posé, tel qu'il se voit, dans le repère donné (n × 3)."""
    bpy.context.view_layer.update()
    dg, sortie = bpy.context.evaluated_depsgraph_get(), []
    for i in dg.object_instances:
        if i.parent is None or i.parent.original != o or i.object.type != "MESH" or i.object.hide_render or i.object.display_type in {"WIRE", "BOUNDS"}:
            continue
        m = i.object.data
        v = np.empty(len(m.vertices) * 3, np.float32)
        m.vertices.foreach_get("co", v)
        t = np.array(repere @ i.matrix_world)
        sortie.append(v.reshape(-1, 3) @ t[:3, :3].T + t[:3, 3])
    return np.concatenate(sortie) if sortie else np.zeros((0, 3))


def la_plus_proche(o):
    """La rangée de meubles bas sous l'objet, sinon celle qui est tout près."""
    if dessous(o) is not None:
        return dessous(o)
    def loin(r):
        q = r.matrix_world.inverted() @ o.location
        return max(abs(q.x) - float(r["largeur"]) / 2, abs(q.y) - float(r["profondeur"]) / 2)
    r = min((r for r in rangees() if lire(r["modele"])["g"] == "bas"), key=loin, default=None)
    return r if r is not None and loin(r) < 0.8 else None


def trous_de(o, lieu=None):
    """Les découpes faites pour cet objet (à sa place, ou à celle qu'il vient de quitter) : [(rangée, rang)]."""
    lieu, sortie = Vector(lieu or o.location), []
    portee = min(float(o["largeur"]), float(o["profondeur"])) / 2
    for r in rangees():
        for k, t in enumerate(les_trous(lire(r["modele"]).get("tr"))):
            c = r.matrix_world @ Vector((t[0], t[1] - DEBORD / 2, 0.0))
            if (c.xy - lieu.xy).length < max(portee, 0.05) and t[2] < max(float(o["largeur"]), float(o["profondeur"])) + 0.01:
                sortie.append((r, k))
    return sortie


def reboucher_pour(o, lieu=None):
    """Le plan se referme là où l'objet était encastré. Rend vrai s'il l'était."""
    vus = trous_de(o, lieu)
    for r in {v for v, _k in vus}:
        otes = {k for v, k in vus if v is r}
        refaire(r, tr=[t for k, t in enumerate(les_trous(lire(r["modele"]).get("tr"))) if k not in otes] or None)
    return bool(vus)


def encastrer(o, lieu=None):
    """Un évier ou une plaque, d'un seul geste : tenu dans la largeur du plan, son rebord posé dessus, le plan ouvert sous sa cuve. Rend un mot pour
    NT, ou None s'il n'y a pas de meuble bas tout près."""
    r = la_plus_proche(o)
    if r is None:
        return None
    if dessous(o) is not r:
        o.rotation_euler.z = r.rotation_euler.z
    reboucher_pour(o, lieu)
    vers = r.matrix_world.inverted()
    pts, mot = points_de(o, vers), "Encastré dans le plan de travail"
    if not len(pts):
        return None
    l, p, h = float(r["largeur"]), float(r["profondeur"]), float(r["hauteur"])
    x0, x1, y0, y1 = -l / 2 + 0.01, l / 2 - 0.01, -p / 2 + gamme.EP_FACADE + 0.012, p / 2 - 0.005
    larg, prof = pts[:, 0].max() - pts[:, 0].min(), pts[:, 1].max() - pts[:, 1].min()
    k = min((x1 - x0) / larg, (y1 - y0) / prof)
    if k < 0.999:  # trop grand pour ce meuble : réduit, ses proportions gardées
        ret = P["modifier"].retouche_de(o)
        P["modifier"].appliquer(o, {**ret, "taille": [round(float(o[c]) * k, 4) for c in ("largeur", "profondeur", "hauteur")]})
        pts, mot = points_de(o, vers), f"Encastré, et réduit à {k * 100:.0f} % pour tenir dans le meuble"
    dx = max(x0 - pts[:, 0].min(), 0.0) + min(x1 - pts[:, 0].max(), 0.0)
    dy = max(y0 - pts[:, 1].min(), 0.0) + min(y1 - pts[:, 1].max(), 0.0)
    z, droit = rebord(pts)
    pts = pts + np.array([dx, dy, 0.0])
    q = vers @ o.location
    o.location = r.matrix_world @ Vector((q.x + dx, q.y + dy, q.z + h - z))
    t = trou_de_la_cuve(pts, z, droit)
    if t is None:
        return "Posé sur le plan de travail (rien à découper)"
    a, b, c, d, creux, coin = t
    neuf = [round(v, 3) for v in ((a + b) / 2, (c + d) / 2 + DEBORD / 2, b - a, d - c, creux, coin)]
    refaire(r, tr=les_trous(lire(r["modele"]).get("tr")) + [neuf])
    bpy.context.view_layer.update()
    return mot


class ATELYA_OT_encastrer(bpy.types.Operator):
    bl_idname = "atelya.encastrer"
    bl_label = "Encastrer dans le plan de travail"
    bl_description = "Un évier, une plaque : il descend à la bonne hauteur et le plan s'ouvre autour de sa cuve. Déplacez-le ensuite : le plan suit"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = P["actif"]()
        mot = encastrer(o) if o is not None else None
        if mot is None:
            return {"CANCELLED"}
        P["noter"](mot.lower(), o)
        self.report({"INFO"}, mot)
        return {"FINISHED"}


class ATELYA_OT_reboucher(bpy.types.Operator):
    bl_idname = "atelya.reboucher"
    bl_label = "Reboucher le plan de travail"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = _choisie()
        if o is None:
            return {"CANCELLED"}
        refaire(o, tr=None)
        return {"FINISHED"}


def dessiner_l_ajout(b):
    b.label(text="Ajouter des meubles de cuisine :")
    ligne = b.row(align=True)
    for g, nom in (("bas", "Bas"), ("haut", "Hauts"), ("colonne", "Colonnes")):
        ligne.operator("atelya.cuisine", text=nom).genre = g


def dessiner_la_cuisine(b, o):
    wm, p = bpy.context.window_manager, lire(o["modele"])
    col = b.column(align=True)
    for nom in ("longueur", "profondeur", "hauteur"):
        col.prop(wm, "atelya_cuisine_" + nom)
    b.label(text="Éléments, de gauche à droite :")
    col = b.column(align=True)
    col.prop(wm, "atelya_cuisine_nombre")
    for i, e in enumerate(p["e"]):
        col.operator("atelya.cuisine_element", text=f"{i + 1} : {ELEMENTS[p['g']][e]}", icon="FILE_REFRESH").rang = i
    b.prop(wm, "atelya_cuisine_facades")
    b.prop(wm, "atelya_cuisine_couleur")
    b.prop(wm, "atelya_cuisine_poignees")
    if p["g"] == "bas":
        b.prop(wm, "atelya_cuisine_plan")
        if p.get("tr"):
            b.operator("atelya.reboucher")


def dessiner_pour_un_objet(b, o):
    """Un objet au-dessus d'un meuble bas : le poser dessus, ou découper le plan sous un évier."""
    if o is None or est_une_cuisine(o) or murs.est_une_cloison(o) or o.get("sorte") == "tapis" or float(o["largeur"]) > 1.6 or la_plus_proche(o) is None:
        return
    col = b.column(align=True)
    ligne = col.row(align=True)
    ligne.scale_y = 1.3
    ligne.operator("atelya.encastrer", icon="SELECT_SUBTRACT")
    if dessous(o) is not None:
        col.operator("atelya.sur_le_plan", text="Seulement posé dessus", icon="TRIA_UP_BAR")


# ------------------------------------------------------------------------------------------------------------ l'enregistrement

def fichier():
    return Path(P["ATELIER"]["poses"]).with_name("cuisine-ajoutee.json") if P["ATELIER"].get("poses") else None


def enregistrer():
    liste = [P["etat"](o) | {"mesures": lire(o["modele"]), "date": o.get("ajoutee_le"), "statut": "ajoutée dans l'atelier"} for o in rangees()]
    f = fichier()
    if liste or f.is_file():
        f.write_text(json.dumps({"logement": P["ATELIER"].get("logement"), "cuisine": liste}, ensure_ascii=False, indent=1), encoding="utf-8")


def enregistrees():
    f = fichier()
    return json.loads(f.read_text(encoding="utf-8")).get("cuisine", []) if f is not None and f.is_file() else []


# ------------------------------------------------------------------------------------------------------------------ le tracé

def dessiner_le_trace():
    if not _TRACE.get("coins"):
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d as ecran
    from gpu_extras.batch import batch_for_shader
    region, r3d = bpy.context.region, bpy.context.region_data
    pts = [ecran(region, r3d, Vector((*q, _TRACE["z"]))) for q in _TRACE["coins"]]
    if any(q is None for q in pts):
        return
    gpu.state.blend_set("ALPHA")
    s = gpu.shader.from_builtin("UNIFORM_COLOR")
    s.uniform_float("color", (1.0, 0.45, 0.1, 0.75))
    batch_for_shader(s, "TRIS", {"pos": [tuple(q) for q in pts]}, indices=[(0, 1, 2), (0, 2, 3)]).draw(s)
    if _TRACE.get("texte"):
        blf.size(0, 20)
        blf.enable(0, blf.SHADOW)
        blf.shadow(0, 5, 0.0, 0.0, 0.0, 1.0)
        blf.color(0, 1.0, 1.0, 1.0, 1.0)
        blf.position(0, sum(q.x for q in pts) / 4 - 24, sum(q.y for q in pts) / 4 - 7, 0)
        blf.draw(0, _TRACE["texte"])
        blf.disable(0, blf.SHADOW)
    gpu.state.blend_set("NONE")


class ATELYA_OT_cuisine(bpy.types.Operator):
    bl_idname = "atelya.cuisine"
    bl_label = "Ajouter des meubles de cuisine"
    bl_description = "La vue passe au-dessus de la pièce : cliquez où la rangée commence le long du mur, puis où elle finit"
    genre: bpy.props.StringProperty(default="bas")
    point = murs.ATELYA_OT_cloison.point

    def invoke(self, context, event):
        r = murs.ATELYA_OT_cloison.invoke(self, context, event)  # (la même vue de dessus que pour une cloison)
        if "RUNNING_MODAL" in r:
            murs._TRACE.clear()
            _TRACE.clear()
            _TRACE["z"] = self.z
            self.murs, self.sommets, self.voisins, self.depart = vrais_murs(), sommets(), voisins_de(self.genre), None
            self.prof = GENRES[self.genre]["p"]
            self.aire.header_text_set(f"{NOMS[self.genre]} : cliquez le long du mur, où la rangée commence (Échap pour annuler)")
        return r

    def finir(self, context):
        _TRACE.clear()
        murs.ATELYA_OT_cloison.finir(self, context)

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"}:
            self.finir(context)
            return {"CANCELLED"}
        if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"}:
            return {"PASS_THROUGH"}
        p = self.point(event)
        if p is None:
            return {"RUNNING_MODAL"}
        clic = event.type == "LEFTMOUSE" and event.value == "PRESS"
        if self.depart is None:
            _TRACE["coins"] = coins(p[0], p[1], 0.0, 0.05, 0.05)
            if clic:
                self.depart = p
                self.aire.header_text_set("Cliquez où elle finit (Échap pour annuler)")
        else:
            t = tracer(self.depart, p, self.murs, self.sommets, self.voisins, self.prof)
            if t is not None:
                d, a, b = t
                _TRACE["coins"] = [point(d, a, 0), point(d, b, 0), point(d, b, self.prof), point(d, a, self.prof)]
                _TRACE["texte"] = f"{(b - a) * 100:.0f} cm"
                if clic and b - a >= 0.15:
                    self.finir(context)
                    ajouter(self.genre, d, a, b)
                    bpy.ops.ed.undo_push(message="Meubles de cuisine ajoutés")
                    return {"FINISHED"}
        self.aire.tag_redraw()
        return {"RUNNING_MODAL"}


CLASSES = (ATELYA_OT_cuisine, ATELYA_OT_cuisine_element, ATELYA_OT_sur_le_plan, ATELYA_OT_encastrer, ATELYA_OT_reboucher)


def enregistrer_les_classes():
    wm = bpy.types.WindowManager
    for nom, libelle, cle in (("longueur", "Longueur (cm)", "l"), ("profondeur", "Profondeur (cm)", "p"), ("hauteur", "Hauteur (cm)", "h")):
        lecture, ecriture = _mesure(cle)
        setattr(wm, "atelya_cuisine_" + nom, bpy.props.IntProperty(name=libelle, get=lecture, set=ecriture, min=0, max=2000, step=5))
    wm.atelya_cuisine_nombre = bpy.props.IntProperty(name="Combien", get=_nombre, set=_changer_le_nombre, min=1, max=12)
    for nom, libelle, cle, choix in (("facades", "Façades", "f", FACADES), ("plan", "Plan", "pl", PLANS), ("poignees", "Poignées", "po", POIGNEES)):
        lecture, ecriture = _liste(cle, choix)
        setattr(wm, "atelya_cuisine_" + nom, bpy.props.EnumProperty(
            name=libelle, get=lecture, set=ecriture,
            items=[(f"c{i}", n, "", i) for i, (_c, n) in enumerate(choix)] + [("autre", "Autre couleur", "", len(choix))]))
    wm.atelya_cuisine_couleur = bpy.props.FloatVectorProperty(name="Couleur", subtype="COLOR", size=3, min=0.0, max=1.0,
                                                              get=_lire_couleur, set=_ecrire_couleur)
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.SpaceView3D.draw_handler_add(dessiner_le_trace, (), "WINDOW", "POST_PIXEL")
