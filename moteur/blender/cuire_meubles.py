"""Script lu par Blender : rend les matières des meubles posés dans l'atelier LISIBLES par glTF, donc par Unreal (21/12/2026).

Pourquoi : un meuble BlenderKit a souvent des matières CALCULÉES par Blender (un tissu fait d'ondes et de bruit, un bois dont la
couleur est corrigée, un mélange de deux surfaces). glTF ne transporte que des couleurs unies et des images : tout le reste se
perdait sans un mot. Ici chaque calcul est fait une fois pour toutes (« cuit ») :
  - ce qui ne varie pas (la couleur d'un métal rangée dans un groupe) devient une valeur ;
  - une image corrigée (teinte, contraste, mélange) devient une image déjà corrigée, posée avec les mêmes repères : aucune perte ;
  - un motif calculé sur la forme devient une image propre à l'objet, avec sa propre carte UV (« atelya_cuit ») ;
  - un verre devient une surface transparente ; une ampoule reste lumineuse.
Les modificateurs sont appliqués (la forme exacte part) et les outils cachés du modèle (forme de découpe…) sont retirés.
"""
import time

import bpy
import numpy as np

UV_CUIT = "atelya_cuit"
CHEMIN = {"TEX_IMAGE", "MAPPING", "TEX_COORD", "UVMAP", "REROUTE", "SEPARATE_COLOR"}  # ce que glTF sait suivre
VARIE = {"TEX_COORD", "UVMAP", "NEW_GEOMETRY", "OBJECT_INFO", "ATTRIBUTE", "VERTEX_COLOR", "TANGENT", "AMBIENT_OCCLUSION", "GROUP", "BEVEL"}
CANAUX = {"base": "Base Color", "metal": "Metallic", "rugosite": "Roughness", "alpha": "Alpha", "normale": "Normal",
          "emission": "Emission Color", "force": "Emission Strength"}
DONNEES = {"metal", "rugosite", "alpha", "normale"}  # (des valeurs, pas des couleurs)


# ------------------------------------------------------------------------------------------------------ lire une matière

def source(entree):
    """La sortie branchée sur `entree` (à travers les renvois), ou None."""
    while entree.is_linked:
        s = entree.links[0].from_socket
        if s.node.type != "REROUTE":
            return s
        entree = s.node.inputs[0]
    return None


def amont(entree, vus=None):
    vus = {} if vus is None else vus
    s = source(entree)
    if s is not None and s.node.name not in vus:
        vus[s.node.name] = s.node
        for e in s.node.inputs:
            amont(e, vus)
    return vus


def _constante(s):
    """La valeur d'une sortie qui ne dépend de rien (valeur, couleur, groupe qui rend une couleur fixe), ou None."""
    n = s.node
    if n.type in ("VALUE", "RGB"):
        v = s.default_value
        return tuple(v) if hasattr(v, "__len__") else float(v)
    if n.type == "GROUP" and n.node_tree:
        fin = next((x for x in n.node_tree.nodes if x.type == "GROUP_OUTPUT" and x.is_active_output), None)
        e = next((x for x in fin.inputs if x.identifier == s.identifier), None) if fin else None
        if e is not None:
            dedans = source(e)
            if dedans is None:
                v = e.default_value
                return tuple(v) if hasattr(v, "__len__") else float(v)
            if dedans.node.type != "GROUP_INPUT":
                return _constante(dedans)
    return None


def poser(entree, v):
    """Met la valeur `v` (nombre ou couleur) dans une entrée, en adaptant sa forme."""
    if hasattr(entree.default_value, "__len__"):
        n = len(entree.default_value)
        v = tuple(v) if hasattr(v, "__len__") else (float(v),) * min(n, 3)
        entree.default_value = (tuple(v) + (1.0,) * n)[:n]
    else:
        entree.default_value = float(v) if not hasattr(v, "__len__") else float(0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2])


def plier(arbre):
    """Les réglages fixes branchés par un fil (échelle d'un motif donnée par un nœud « valeur ») sont écrits dans la prise."""
    for n in arbre.nodes:
        for e in n.inputs:
            s = source(e) if hasattr(e, "default_value") else None
            v = _constante(s) if s is not None else None
            if v is not None:
                for lien in list(e.links):
                    arbre.links.remove(lien)
                poser(e, v)


def sortes(noeud):
    """Les sortes de surfaces qui comptent dans un mélange (la part à 0 n'y est pas)."""
    if noeud is None:
        return set()
    if noeud.type == "MIX_SHADER":
        a, b = (source(e) for e in noeud.inputs[1:3])
        f = None if noeud.inputs[0].is_linked else noeud.inputs[0].default_value
        s = set()
        if f != 1.0 and a:
            s |= sortes(a.node)
        if f != 0.0 and b:
            s |= sortes(b.node)
        return s
    if noeud.type == "BSDF_PRINCIPLED" and not noeud.inputs["Transmission Weight"].is_linked \
            and noeud.inputs["Transmission Weight"].default_value > 0.5:
        return {"VERRE"}
    return {{"BSDF_GLASS": "VERRE", "BSDF_REFRACTION": "VERRE", "BSDF_TRANSPARENT": "VERRE"}.get(noeud.type, noeud.type)}


def en_verre(m, sortie, s):
    """Une surface transparente simple : presque invisible si le verre est clair et poli, laiteuse ou teintée sinon."""
    arbre = m.node_tree
    p = next((n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED" and n.inputs["Transmission Weight"].default_value > 0.5), None)
    couleur, rugosite = (1.0, 1.0, 1.0), 0.02
    if p is not None:
        couleur, rugosite = tuple(p.inputs["Base Color"].default_value)[:3], p.inputs["Roughness"].default_value
    clair = min(couleur) > 0.6 and rugosite < 0.2
    neuf = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    neuf.inputs["Base Color"].default_value = (*((0.75, 0.8, 0.8) if clair else couleur), 1.0)
    neuf.inputs["Roughness"].default_value = max(0.02, rugosite)
    neuf.inputs["Alpha"].default_value = 0.12 if clair else 0.6
    arbre.links.new(neuf.outputs["BSDF"], sortie.inputs["Surface"])


def _melange(arbre, f, a, b, couleur):
    """Un nœud qui mélange deux valeurs (chacune une sortie ou un nombre) avec le même dosage que le mélange de surfaces."""
    n = arbre.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA" if couleur else "FLOAT"
    genre = "RGBA" if couleur else "VALUE"
    fe = next(e for e in n.inputs if e.enabled and e.name == "Factor")
    ae, be = (next(e for e in n.inputs if e.name == k and e.type == genre) for k in "AB")
    for e, v in ((fe, f), (ae, a), (be, b)):
        if isinstance(v, bpy.types.NodeSocket):
            arbre.links.new(v, e)
        else:
            poser(e, v)
    return next(s for s in n.outputs if s.type == genre)


def canaux(arbre, noeud):
    """Ce que vaut chaque canal d'une surface : une valeur, ou la sortie qui le calcule."""
    v = {"base": (0.8, 0.8, 0.8), "metal": 0.0, "rugosite": 0.5, "alpha": 1.0, "normale": None, "emission": (0.0, 0.0, 0.0), "force": 0.0}
    if noeud.type == "MIX_SHADER":
        a, b = (source(e) for e in noeud.inputs[1:3])
        fs = source(noeud.inputs[0])
        f = fs if fs is not None else noeud.inputs[0].default_value
        if a is None or b is None or f in (0.0, 1.0):
            garde = (b if (f == 1.0 or a is None) else a)
            return canaux(arbre, garde.node) if garde else v
        ca, cb = _canaux_de(arbre, a), _canaux_de(arbre, b)
        for c in v:
            if c == "normale":
                v[c] = ca[c] or cb[c]
            elif isinstance(ca[c], bpy.types.NodeSocket) or isinstance(cb[c], bpy.types.NodeSocket) or ca[c] != cb[c]:
                v[c] = _melange(arbre, f, ca[c], cb[c], c in ("base", "emission"))
            else:
                v[c] = ca[c]
        return v

    def prise(nom):
        e = noeud.inputs[nom]
        s = source(e)
        if s is not None:
            return s
        d = e.default_value
        return tuple(d)[:3] if hasattr(d, "__len__") else float(d)

    if noeud.type == "BSDF_PRINCIPLED":
        v = {c: prise(nom) for c, nom in CANAUX.items()}
        v["normale"] = source(noeud.inputs["Normal"])
    elif noeud.type in ("BSDF_METALLIC", "BSDF_GLOSSY"):
        v.update(base=prise("Base Color" if noeud.type == "BSDF_METALLIC" else "Color"), metal=1.0, rugosite=prise("Roughness"),
                 normale=source(noeud.inputs["Normal"]))
    elif noeud.type == "EMISSION":
        v.update(emission=prise("Color"), force=prise("Strength"))
    elif noeud.type in ("BSDF_DIFFUSE", "BSDF_TRANSLUCENT"):
        v.update(base=prise("Color"), normale=source(noeud.inputs["Normal"]))
    return v


def _canaux_de(arbre, s):
    if s.type != "SHADER":  # une image branchée telle quelle sur une surface : sa couleur
        return {"base": s, "metal": 0.0, "rugosite": 0.5, "alpha": 1.0, "normale": None, "emission": (0.0, 0.0, 0.0), "force": 0.0}
    return canaux(arbre, s.node)


def aplatir(m) -> str:
    """Une matière ramenée à UNE surface « Principled ». Renvoie « verre », « melange » ou « simple »."""
    arbre = m.node_tree
    plier(arbre)
    sortie = next((n for n in arbre.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    s = source(sortie.inputs["Surface"]) if sortie else None
    if s is None:
        return "simple"
    if s.type == "SHADER":
        q = sortes(s.node)
        if "VERRE" in q and not q & {"EMISSION", "BSDF_TRANSLUCENT"}:
            en_verre(m, sortie, q)
            return "verre"
    for e in ("Displacement",):  # (le relief déplacé ne passe pas ; il est infime sur ces meubles)
        for lien in list(sortie.inputs[e].links):
            arbre.links.remove(lien)
    if s.type == "SHADER" and s.node.type == "BSDF_PRINCIPLED":
        return "simple"
    v = _canaux_de(arbre, s)
    p = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    for c, nom in CANAUX.items():
        if isinstance(v[c], bpy.types.NodeSocket):
            arbre.links.new(v[c], p.inputs[nom])
        elif v[c] is not None:
            poser(p.inputs[nom], v[c])
    arbre.links.new(p.outputs["BSDF"], sortie.inputs["Surface"])
    return "melange"


def surface(m):
    sortie = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    s = source(sortie.inputs["Surface"]) if sortie else None
    return s.node if s is not None and s.node.type == "BSDF_PRINCIPLED" else None


def _repere(image):
    s = source(image.inputs["Vector"])
    return None if s is None else (s.node.name, s.identifier)


def genre(entree) -> str:
    """Comment passe une entrée : « rien » (pas de calcul), « direct », « fixe », « image » ou « objet »."""
    if not entree.is_linked:
        return "rien"
    noeuds = list(amont(entree).values())
    types = {n.type for n in noeuds}
    images = [n for n in noeuds if n.type == "TEX_IMAGE" and n.image]
    if types <= CHEMIN and images:
        plates = all(n.projection == "FLAT" for n in images)
        uv = all(source(n.inputs["Vector"]) is None or _vient_des_uv(n) for n in images)
        if plates and uv:
            return "direct"
    if not any(t.startswith("TEX_") or t in VARIE for t in types):
        return "fixe"
    calculs = [n for n in noeuds if n.type.startswith("TEX_") and n.type not in ("TEX_IMAGE", "TEX_COORD")]
    if images and not calculs and not types & (VARIE - {"TEX_COORD", "UVMAP"}) and len({_repere(n) for n in images}) == 1 \
            and all(n.projection == "FLAT" and _vient_des_uv(n) for n in images):
        return "image"
    return "objet"


def _vient_des_uv(image):
    s = source(image.inputs["Vector"])
    while s is not None and s.node.type == "MAPPING":
        s = source(s.node.inputs["Vector"])
    return s is None or s.node.type == "UVMAP" or (s.node.type == "TEX_COORD" and s.name == "UV")


# ------------------------------------------------------------------------------------------------------------- la cuisson

class Four:
    """Une scène à part où l'on calcule les images, puis qu'on jette."""

    def __init__(self):
        self.avant = bpy.context.window.scene if bpy.context.window else None
        self.scene = bpy.data.scenes.new("atelya_cuisson")
        if bpy.context.window:
            bpy.context.window.scene = self.scene
        r = self.scene.render
        r.engine = "CYCLES"
        self.scene.cycles.device = "CPU"
        self.scene.cycles.samples = 1
        self.scene.cycles.use_denoising = False
        r.bake.margin = 8
        r.use_simplify = False
        me = bpy.data.meshes.new("carre")
        me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UVMap")
        for i, p in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = p
        self.carre = bpy.data.objects.new("carre", me)
        self.scene.collection.objects.link(self.carre)
        self.n = 0

    def fermer(self):
        bpy.data.objects.remove(self.carre, do_unlink=True)
        if self.avant is not None:
            bpy.context.window.scene = self.avant
        bpy.data.scenes.remove(self.scene)

    def image(self, nom, cote, donnees):
        i = bpy.data.images.new(nom.replace(".", "_").replace("/", "_"), *(cote if isinstance(cote, tuple) else (cote, cote)), alpha=True)
        i.colorspace_settings.name = "Non-Color" if donnees else "sRGB"
        return i

    def cuire(self, objet, sorte):
        self.n += 1
        vl = self.scene.view_layers[0]
        with bpy.context.temp_override(scene=self.scene, view_layer=vl, active_object=objet, object=objet, selected_objects=[objet],
                                       selected_editable_objects=[objet]):
            vl.objects.active = objet
            for x in self.scene.objects:
                x.select_set(x == objet)
            bpy.ops.object.bake(type=sorte, normal_space="TANGENT", margin=8, use_clear=True, target="IMAGE_TEXTURES")

    def brancher(self, m, nom_du_noeud, prise, cible, brut):
        """Dans une copie de travail `m`, la valeur d'une prise éclaire seule la surface ; `brut` : les images à plat."""
        arbre = m.node_tree
        entree = arbre.nodes[nom_du_noeud].inputs[prise]
        s = source(entree)
        if brut:
            for n in amont(entree).values():
                if n.type == "TEX_IMAGE":
                    for lien in list(n.inputs["Vector"].links):
                        arbre.links.remove(lien)
        lampe = arbre.nodes.new("ShaderNodeEmission")
        if s is not None:
            arbre.links.new(s, lampe.inputs["Color"])
        else:
            poser(lampe.inputs["Color"], entree.default_value)
        sortie = next(n for n in arbre.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        arbre.links.new(lampe.outputs[0], sortie.inputs["Surface"])
        self.viser(m, cible)

    @staticmethod
    def viser(m, cible):
        n = m.node_tree.nodes.new("ShaderNodeTexImage")
        n.image = cible
        for x in m.node_tree.nodes:
            x.select = False
        n.select = True
        m.node_tree.nodes.active = n

    def a_plat(self, m, noeud, prise, cote, donnees, nom):
        """Une prise calculée sur un carré qui couvre l'image de 0 à 1."""
        cible = self.image(nom, cote, donnees)
        copie = m.copy()
        self.brancher(copie, noeud.name, prise, cible, brut=True)
        self.carre.data.materials.clear()
        self.carre.data.materials.append(copie)
        self.cuire(self.carre, "EMIT")
        bpy.data.materials.remove(copie)
        return cible


def _pixels(image):
    p = np.empty(image.size[0] * image.size[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(p)
    return p.reshape(-1, 4)


def emballer(image):
    image.file_format = "PNG"
    image.pack()
    return image


def avec_alpha(couleur, alpha):
    """L'image de couleur porte la transparence (glTF les veut dans la même image)."""
    p = _pixels(couleur)
    p[:, 3] = _pixels(alpha)[:, 0]
    couleur.pixels.foreach_set(p.ravel())
    couleur.alpha_mode = "CHANNEL_PACKED"
    return couleur


def _brancher_image(m, image, entree, vecteur):
    arbre = m.node_tree
    n = arbre.nodes.new("ShaderNodeTexImage")
    n.image = image
    if vecteur is not None:
        arbre.links.new(vecteur, n.inputs["Vector"])
    arbre.links.new(n.outputs["Color"], entree)
    return n


def cuire_sur_place(four, m) -> dict:
    """Ce qui peut l'être dans la matière même : valeurs fixes et images corrigées. Renvoie {canal : genre} de ce qui reste."""
    p = surface(m)
    if p is None:
        return {}
    reste, faits = {}, []
    for c, nom in CANAUX.items():
        entree, noeud, prise = p.inputs[nom], p, nom
        if c == "normale":
            s = source(entree)
            if s is None:
                continue
            if s.node.type != "NORMAL_MAP" or s.node.space != "TANGENT":
                reste[c] = "objet"
                continue
            entree, noeud, prise = s.node.inputs["Color"], s.node, "Color"
            if not entree.is_linked:  # (un relief sans image : rien)
                m.node_tree.links.remove(p.inputs[nom].links[0])
                continue
        g = genre(entree)
        if g in ("rien", "direct"):
            continue
        if g == "objet":
            reste[c] = g
            continue
        images = [n for n in amont(entree).values() if n.type == "TEX_IMAGE" and n.image]
        cote = 8 if g == "fixe" else tuple(min(2048, max(n.image.size[k] for n in images)) for k in (0, 1))
        vecteur = source(images[0].inputs["Vector"]) if images else None
        cuite = four.a_plat(m, noeud, prise, cote, True if g == "fixe" else c in DONNEES, f"{m.name}_{c}")
        faits.append(f"{c}:{g}")
        if g == "fixe":
            v = [float(x) for x in _pixels(cuite).mean(axis=0)[:3]]
            for lien in list(entree.links):
                m.node_tree.links.remove(lien)
            poser(entree, v)
            bpy.data.images.remove(cuite)
        elif c == "alpha":
            b = p.inputs["Base Color"]
            couleur = four.a_plat(m, p, "Base Color", cote, False, f"{m.name}_base_alpha")
            n = _brancher_image(m, emballer(avec_alpha(couleur, cuite)), b, vecteur)
            m.node_tree.links.new(n.outputs["Alpha"], entree)
            bpy.data.images.remove(cuite)
        else:
            _brancher_image(m, emballer(cuite), entree, vecteur)
    return {"reste": reste, "faits": faits}


def appliquer_la_forme(four, o):
    """La forme exacte de l'objet, modificateurs appliqués, propre à lui."""
    if not o.modifiers and o.type == "MESH":
        return
    seul = o.name not in four.scene.collection.objects
    if seul:
        four.scene.collection.objects.link(o)
    four.scene.view_layers[0].update()
    dg = four.scene.view_layers[0].depsgraph
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    if seul:
        four.scene.collection.objects.unlink(o)
    o.modifiers.clear()
    o.data = me


def cuire_sur_l_objet(four, o, restes) -> list[str]:
    """Les motifs calculés sur la forme : une image par canal pour tout l'objet, sur une carte UV à lui."""
    if o.data.users > 1:
        o.data = o.data.copy()
    me = o.data
    vues = me.uv_layers.active_render.name if hasattr(me.uv_layers, "active_render") and me.uv_layers.active_render else \
        next((u.name for u in me.uv_layers if u.active_render), None)
    bebe = bpy.data.objects.new("atelya_a_cuire", me)
    four.scene.collection.objects.link(bebe)
    vl = four.scene.view_layers[0]
    uv = me.uv_layers.new(name=UV_CUIT, do_init=False)
    nom_uv = uv.name
    me.uv_layers.active = uv
    vl.objects.active = bebe
    for x in four.scene.objects:
        x.select_set(x == bebe)
    with bpy.context.temp_override(scene=four.scene, view_layer=vl, active_object=bebe, object=bebe, selected_objects=[bebe]):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.002, area_weight=0.0)
        bpy.ops.object.mode_set(mode="OBJECT")
    grand = max(o.dimensions)
    cote = 4096 if grand > 1.3 else 2048 if grand > 0.4 else 1024
    originales = [s.material for s in o.material_slots]
    for i in range(len(me.materials)):
        me.materials[i] = originales[i]
    canaux_ = sorted({c for m in originales if m in restes for c in restes[m]} |
                     ({"base"} if any("alpha" in restes[m] for m in originales if m in restes) else set()))
    rien = four.image("rien", 8, True)
    images = {}
    for c in canaux_:
        cible = four.image(f"{o.name}_{c}", cote, c in DONNEES)
        travail = []
        for i, m in enumerate(originales):
            copie = m.copy() if m else bpy.data.materials.new("vide")
            copie.use_nodes = True
            utile = m in restes and (c in restes[m] or (c == "base" and "alpha" in restes[m]))
            if not utile:
                four.viser(copie, rien)
            elif c == "normale":
                four.viser(copie, cible)
            else:
                four.brancher(copie, surface(copie).name, CANAUX[c], cible, brut=False)
            me.materials[i] = copie
            travail.append(copie)
        four.cuire(bebe, "NORMAL" if c == "normale" else "EMIT")
        for i, m in enumerate(originales):
            me.materials[i] = m
        for k in travail:
            bpy.data.materials.remove(k)
        images[c] = cible
    if "alpha" in images:
        avec_alpha(images["base"], images.pop("alpha"))
    for im in images.values():
        emballer(im)
    for i, m in enumerate(originales):
        if m not in restes:
            continue
        neuve = m.copy()
        neuve.name = f"{m.name} {o.name}"[:60]
        arbre, p = neuve.node_tree, surface(neuve)
        carte = arbre.nodes.new("ShaderNodeUVMap")
        carte.uv_map = nom_uv
        for c in restes[m]:
            entree = p.inputs[CANAUX[c]]
            if c == "alpha":
                n = _brancher_image(neuve, images["base"], p.inputs["Base Color"], carte.outputs["UV"])
                arbre.links.new(n.outputs["Alpha"], entree)
            elif c == "normale":
                r = arbre.nodes.new("ShaderNodeNormalMap")
                r.uv_map = nom_uv
                _brancher_image(neuve, images[c], r.inputs["Color"], carte.outputs["UV"])
                arbre.links.new(r.outputs["Normal"], entree)
            elif not (c == "base" and "alpha" in restes[m]):
                _brancher_image(neuve, images[c], entree, carte.outputs["UV"])
        me.materials[i] = neuve
        if o.material_slots[i].link == "OBJECT":
            o.material_slots[i].material = neuve
    bpy.data.objects.remove(bebe, do_unlink=True)
    bpy.data.images.remove(rien)
    if vues and vues in me.uv_layers:  # (les autres matières lisent toujours la carte d'origine)
        me.uv_layers[vues].active_render = True
        me.uv_layers.active = me.uv_layers[vues]
    return [f"{c}:objet {cote}" for c in canaux_]


def cuire_les_meubles(racines, journal=print) -> dict:
    """`racines` : les meubles posés (instances de collection). Chaque modèle n'est traité qu'une fois."""
    debut, bilan, objets, fait = time.time(), {}, {}, set()
    for r in racines:
        if r.instance_type == "COLLECTION" and r.instance_collection:
            for o in list(r.instance_collection.all_objects):
                objets.setdefault(o.name, (o, r.name))
    four = Four()
    try:
        caches = [o for o, _ in objets.values() if o.hide_render]
        visibles = [(o, r) for o, r in objets.values() if not o.hide_render and o.type in ("MESH", "CURVE", "SURFACE", "FONT")]
        for o, _ in visibles:
            if o.type == "MESH":
                appliquer_la_forme(four, o)
        for o in caches:
            bpy.data.objects.remove(o, do_unlink=True)
        restes = {}
        for o, r in visibles:
            for s in o.material_slots:
                m = s.material
                if m is None or m.name in fait or m.node_tree is None:
                    continue
                fait.add(m.name)
                quoi = aplatir(m)
                f = cuire_sur_place(four, m) if quoi != "verre" else {}
                if f.get("reste"):
                    restes[m] = f["reste"]
                if quoi != "simple" or f.get("faits") or f.get("reste"):
                    bilan.setdefault(r, {})[m.name] = [quoi, *f.get("faits", []), *(f"{c}:objet" for c in f.get("reste", {}))]
        for o, r in visibles:
            if o.type == "MESH" and any(s.material in restes for s in o.material_slots):
                t = time.time()
                l = cuire_sur_l_objet(four, o, restes)
                journal(f"   cuit : {r} / {o.name} : {', '.join(l)} ({time.time() - t:.0f} s)")
    finally:
        four.fermer()
    journal(f"meubles rendus lisibles : {len(visibles)} objet(s), {sum(len(v) for v in bilan.values())} matière(s) converties, "
            f"{four.n} image(s) calculées en {time.time() - debut:.0f} s")
    return bilan
