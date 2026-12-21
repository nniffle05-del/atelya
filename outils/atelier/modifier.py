"""LE BOUTON « MODIFIER » DE L'ATELIER (choix de NT du 19/12/2026, « Version simple d'abord »).

Le meuble choisi s'affiche seul, en grand, sur fond clair ; NT change sa taille et la couleur d'une de ses parties (la partie
est séparée par retouches.py), puis « Garder » ou « Annuler ». LE MODÈLE D'ORIGINE N'EST JAMAIS MODIFIÉ : la retouche est une
petite fiche (taille voulue, parties repeintes) gardée avec le meuble posé dans meubles-poses.json, et rejouée sur une COPIE des
matières à chaque ouverture. Chargé par panneau.py, qui lui prête ses outils (`brancher`).
"""
import hashlib
import json
import math
import os
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

import matieres as T
import retouches as R

P = {}  # les outils de panneau.py
ETAT = {}  # la modification en cours (vide : aucune)
PERDUE = {}  # la vue du logement à remettre, quand un Ctrl+Z a quitté la modification
SCENE = "Atelya - modifier un meuble"
APERCU = "Atelya aperçu"
COTE_TRAVAIL, COTE_FINAL = 1024, 2048  # la taille de l'image du meuble pendant la modification, puis une fois gardée
CLAIR = 0.86


def brancher(outils):
    P.update(outils)


def actif():
    """Une modification est-elle en cours ? (une « marche arrière » de Blender peut avoir fait disparaître sa scène)"""
    if ETAT and (ETAT.get("apercu") and ETAT["apercu"] not in bpy.data.objects or ETAT["racine"] not in bpy.data.objects):
        if ETAT.get("isole"):
            PERDUE.update(vue=ETAT.get("vue"))
        ETAT.clear()
    return bool(ETAT)


# ------------------------------------------------------------------------------------------------ la retouche d'un meuble posé

def retouche_de(racine):
    return json.loads(racine.get("retouche") or "{}")


def _entree_couleur(mat):
    if mat is None or not mat.use_nodes:
        return None
    n = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return n.inputs["Base Color"] if n else None


def _noeud_image(prise):
    """L'image qui donne sa couleur à la matière (en remontant les nœuds), ou None : une couleur unie."""
    vus, file = set(), [prise]
    while file:
        p = file.pop(0)
        for lien in p.links:
            n = lien.from_node
            if n.type == "TEX_IMAGE" and n.image is not None:
                return n
            if n.name not in vus:
                vus.add(n.name)
                file += list(n.inputs)
    return None


def matieres_de(coll):
    """Les matières du modèle qui ont une couleur à changer, dans l'ordre."""
    sortie = []
    for o in coll.all_objects:
        for s in getattr(o, "material_slots", []):
            if s.material is not None and s.material not in sortie and _entree_couleur(s.material) is not None:
                sortie.append(s.material)
    return sortie


def pixels_de(mat, cote):
    """L'image de couleur de la matière : h × l × 4, jamais plus grande que `cote` (une couleur unie : une image de 4 points)."""
    prise = _entree_couleur(mat)
    n = _noeud_image(prise)
    if _couleur_calculee(mat):
        return _couleur_rendue(mat, cote)
    if n is None:
        lin = np.array(prise.default_value[:3], np.float32)
        s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-9) ** (1 / 2.4) - 0.055)
        return np.broadcast_to(np.append(s, 1.0).astype(np.float32), (4, 4, 4)).copy()
    return _pixels_image(n.image, cote)


def _couleur_calculee(mat):
    """Une matière BlenderKit dont la couleur passe par des réglages (négatif, contraste, mélange…) avant la lumière : son image seule
    mentirait. (Les modèles du catalogue et ceux fabriqués n'en ont pas.)"""
    prise = _entree_couleur(mat)
    return mat.name.startswith("bk-") and bool(prise.links) and prise.links[0].from_node.type != "TEX_IMAGE"


_RENDUES = {}


def _couleur_rendue(mat, cote):
    """La couleur que la matière montre vraiment, sur le carré de son image : Blender la calcule sur une feuille plate, sans lumière."""
    n = _noeud_image(_entree_couleur(mat))
    cote = min(cote, max(n.image.size) or 512) if n else 512
    cle = (mat.name, mat.as_pointer(), cote)
    if cle in _RENDUES:
        return _RENDUES[cle].copy()
    s = bpy.data.scenes.new("Atelya couleur")
    m = mat.copy()
    feuille = bpy.data.meshes.new("Atelya couleur")
    feuille.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
    for boucle, uv in zip(feuille.uv_layers.new(name="UVMap").data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        boucle.uv = uv
    feuille.materials.append(m)
    o = bpy.data.objects.new("Atelya couleur", feuille)
    appareil = bpy.data.cameras.new("Atelya couleur")
    oeil = bpy.data.objects.new("Atelya couleur oeil", appareil)
    fichier = Path(tempfile.gettempdir()) / f"atelya-couleur-{os.getpid()}.exr"
    im = None
    try:
        s.collection.objects.link(o)
        s.collection.objects.link(oeil)
        appareil.type, appareil.ortho_scale, oeil.location, s.camera = "ORTHO", 1.0, (0.5, 0.5, 1.0), oeil
        a = m.node_tree
        prise = _entree_couleur(m)
        lumiere, uv = a.nodes.new("ShaderNodeEmission"), a.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        n = _noeud_image(prise)
        if n is not None:  # l'image entière, à plat (sa place sur le meuble ne change pas)
            a.links.new(uv.outputs["UV"], n.inputs["Vector"])
        a.links.new(prise.links[0].from_socket, lumiere.inputs["Color"])
        for x in a.nodes:
            if x.type == "OUTPUT_MATERIAL":
                a.links.new(lumiere.outputs["Emission"], x.inputs["Surface"])
        s.render.engine, s.cycles.samples, s.cycles.device = "CYCLES", 1, "CPU"
        s.cycles.use_denoising = False
        s.cycles.pixel_filter_type = "BOX"
        s.render.resolution_x, s.render.resolution_y = (max(1, round(cote * v / max(n.image.size))) for v in n.image.size) if n else (cote, cote)
        s.render.resolution_percentage = 100
        s.render.image_settings.file_format, s.render.filepath = "OPEN_EXR", str(fichier)
        bpy.ops.render.render(write_still=True, scene=s.name)
        im = bpy.data.images.load(str(fichier))
        p = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(p)
        p = p.reshape(im.size[1], im.size[0], im.channels)[..., :3]
    finally:
        if im is not None:
            bpy.data.images.remove(im)
        bpy.data.scenes.remove(s)
        bpy.data.objects.remove(o)
        bpy.data.objects.remove(oeil)
        bpy.data.meshes.remove(feuille)
        bpy.data.cameras.remove(appareil)
        bpy.data.materials.remove(m)
        fichier.unlink(missing_ok=True)
    p = np.clip(p, 0.0, 1.0)
    p = np.where(p <= 0.0031308, p * 12.92, 1.055 * np.maximum(p, 1e-9) ** (1 / 2.4) - 0.055)
    _RENDUES[cle] = np.dstack([p, np.ones(p.shape[:2], np.float32)]).astype(np.float32)
    while len(_RENDUES) > 6:
        _RENDUES.pop(next(iter(_RENDUES)))
    return _RENDUES[cle].copy()


def _sur_l_image(mat, uv):
    """Les places (… × 2) d'un meuble déplié, telles que l'image les voit : une matière BlenderKit répète ou tourne souvent son image."""
    n = _noeud_image(_entree_couleur(mat))
    lien = n.inputs["Vector"].links[0] if n is not None and n.inputs["Vector"].links else None
    if lien is None or lien.from_node.type != "MAPPING" or lien.from_node.vector_type != "POINT":
        return uv
    e = lien.from_node.inputs
    if any(e[k].links for k in ("Location", "Rotation", "Scale")):
        return uv
    a, (sx, sy), (lx, ly) = e["Rotation"].default_value[2], e["Scale"].default_value[:2], e["Location"].default_value[:2]
    x, y = uv[..., 0] * sx, uv[..., 1] * sy
    return np.stack([x * math.cos(a) - y * math.sin(a) + lx, x * math.sin(a) + y * math.cos(a) + ly], -1)


def _pixels_image(im, cote):
    copie = None
    if max(im.size) > cote:
        copie = im.copy()
        k = cote / max(im.size)
        copie.scale(max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k)))
        im = copie
    l, h = im.size
    if not l or not h:
        raise ValueError("image du meuble illisible")
    p = np.empty(l * h * im.channels, np.float32)
    im.pixels.foreach_get(p)
    p = p.reshape(h, l, im.channels)
    if im.channels < 4:
        p = np.dstack([p[..., :3] if im.channels == 3 else np.repeat(p[..., :1], 3, -1), np.ones((h, l), np.float32)])
    if copie is not None:
        bpy.data.images.remove(copie)
    return p


def _valeur(prise, cote):
    """(rugosité ou métal) tels que les lit la lumière : h × l, ou un nombre ; l'image de glTF range la rugosité en vert, le métal en bleu."""
    n = _noeud_image(prise)
    if n is None:
        return float(prise.default_value)
    facteur, lien = 1.0, prise.links[0]
    if lien.from_node.type == "MATH" and lien.from_node.operation == "MULTIPLY":
        facteur = next((float(e.default_value) for e in lien.from_node.inputs[:2] if not e.links), 1.0)
    return _pixels_image(n.image, cote)[..., 1 if prise.name == "Roughness" else 2] * facteur


def _relief_de(mat, cote):
    n = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    im = _noeud_image(n.inputs["Normal"])
    if n.inputs["Normal"].links and n.inputs["Normal"].links[0].from_node.type != "NORMAL_MAP":
        return None  # (un « bump » : son image dit des hauteurs, pas des pentes)
    return None if im is None else _pixels_image(im.image, cote)[..., :3]


def _a_la_taille(p, forme):
    """Une image h × l (× c) ramenée à `forme` (au plus proche : les images d'un même modèle ont presque toujours la même taille)."""
    if np.ndim(p) == 0 or p.shape[:2] == forme:
        return p
    return p[np.arange(forme[0]) * p.shape[0] // forme[0]][:, np.arange(forme[1]) * p.shape[1] // forme[1]]


def carte_de(coll, mat, cote, echelle):
    """Où est chaque point de l'image sur le meuble, à sa taille voulue (matieres.etaler)."""
    uvs, pts = [], []
    for o in coll.all_objects:
        if o.type != "MESH" or not o.data.uv_layers.active or all(s.material != mat for s in o.material_slots):
            continue
        m = o.data
        m.calc_loop_triangles()
        n = len(m.loop_triangles)
        coins, quoi = np.empty(n * 3, np.int32), np.empty(n, np.int32)
        m.loop_triangles.foreach_get("loops", coins)
        m.loop_triangles.foreach_get("material_index", quoi)
        sommet, co, uv = np.empty(len(m.loops), np.int32), np.empty(len(m.vertices) * 3, np.float32), np.empty(len(m.loops) * 2, np.float32)
        m.loops.foreach_get("vertex_index", sommet)
        m.vertices.foreach_get("co", co)
        m.uv_layers.active.data.foreach_get("uv", uv)
        mw = np.array(_place_dans_le_modele(o), np.float32)
        co = (co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]) * np.array(echelle, np.float32)
        bons = np.isin(quoi, [i for i, s in enumerate(o.material_slots) if s.material == mat])
        coins = coins.reshape(-1, 3)[bons]
        uvs.append(_sur_l_image(mat, uv.reshape(-1, 2)[coins]).astype(np.float32))
        pts.append(co[sommet[coins]])
    return T.etaler(np.concatenate(uvs), np.concatenate(pts), cote) if uvs else None


def _place_dans_le_modele(o):
    """(la matrice d'un objet hors de toute scène n'est pas tenue à jour par Blender : on la refait)"""
    m = o.matrix_basis
    return m if o.parent is None else _place_dans_le_modele(o.parent) @ o.matrix_parent_inverse @ m


def fabriquer_les_images(coll, mat, p, zones, taille, base, cartes=None):
    """Les images d'une matière retouchée : {"couleur": h × l × 4} et, si une partie change de matière, "brillance" et "relief"."""
    avec = {i: z["en"] for i, z in enumerate(zones) if z.get("en")}
    sortie = {"couleur": p.copy()}
    if not avec:
        sortie["couleur"][..., :3] = R.repeindre(p[..., :3], zones)
        return sortie
    forme = p.shape[:2]
    if forme[0] != forme[1] or forme[0] < 256:  # (une couleur unie ou une image en longueur : on dessine sur une image carrée)
        cote = max(512, *forme)
        p = _a_la_taille(p, (cote, cote)).copy()
        forme, sortie["couleur"] = (cote, cote), p.copy()
    cartes = {} if cartes is None else cartes
    cle = (mat.name, forme[0], *(round(t, 3) for t in taille))
    if cle not in cartes:
        cartes[cle] = carte_de(coll, mat, forme[0], [t / b if b > 1e-4 else 1.0 for t, b in zip(taille, base)])
    carte = cartes[cle]
    if carte is None:
        raise ValueError("ce modèle n'est pas déplié : pas de matière possible")
    noeud = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    orig, dessins = R.lab(p[..., :3]), {}
    rugosite = np.broadcast_to(_a_la_taille(_valeur(noeud.inputs["Roughness"], forme[0]), forme), forme).astype(np.float32).copy()
    metal = np.broadcast_to(_a_la_taille(_valeur(noeud.inputs["Metallic"], forme[0]), forme), forme).astype(np.float32).copy()
    rel = _relief_de(mat, forme[0])
    rel = np.broadcast_to(np.array([0.5, 0.5, 1.0], np.float32), (*forme, 3)).copy() if rel is None else _a_la_taille(rel, forme).copy()
    for i, en in avec.items():
        z, s = zones[i], T.SORTES[en]
        cle2 = ("motif", cle, en, json.dumps([z["dedans"], z["dehors"]]))
        if cle2 not in cartes:
            t = R.part_de(orig, z["dedans"], z["dehors"])
            clarte, haut, _taille, brille = T.dessiner(en, carte, t > 0)
            cartes[cle2] = (t, clarte, brille, T.relief(en, carte, haut, t > 0))
        t, clarte, brille, pentes = cartes[cle2]
        dessins[i] = (clarte, s["plis"])
        rugosite += t * (np.clip(s["rugosite"] + brille, 0.05, 1.0) - rugosite)
        metal += t * (s["metal"] - metal)
        rel[..., :2] = np.clip(rel[..., :2] + t[..., None] * pentes * 0.5, 0, 1)
    sortie["couleur"][..., :3] = R.repeindre(p[..., :3], zones, dessins)
    un = np.ones(forme, np.float32)
    sortie["brillance"] = np.dstack([un, rugosite, metal, un])
    sortie["relief"] = np.dstack([rel, un])
    return sortie


def _ecrire_pixels(im, p):
    im.pixels.foreach_set(np.ascontiguousarray(p, np.float32).ravel())
    im.update()


def _image(nom, p, donnees=False):
    im = bpy.data.images.new(nom, p.shape[1], p.shape[0], alpha=True)
    if donnees:  # (rugosité, métal, relief : des nombres, pas des couleurs)
        im.colorspace_settings.name = "Non-Color"
    _ecrire_pixels(im, p)
    return im


def _copier_la_collection(coll, nom, images):
    """Une copie du modèle où les matières de `images` {nom de matière : {"couleur": image…}} ont leurs nouvelles images. Les formes (lourdes) sont
    partagées : seule la matière change, accrochée à l'objet."""
    c = bpy.data.collections.new(nom)
    c.use_fake_user = True
    double, mats = {}, {}
    for o in coll.all_objects:
        d = o.copy()
        double[o] = d
        c.objects.link(d)
    for o, d in double.items():
        if o.parent in double:
            d.parent = double[o.parent]
            d.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        for s0, s in zip(getattr(o, "material_slots", []), getattr(d, "material_slots", [])):
            m = s0.material
            if m is None or m.name not in images:
                continue
            if m.name not in mats:
                m2 = m.copy()
                poser_les_images(m2, images[m.name])
                mats[m.name] = m2
            s.link = "OBJECT"
            s.material = mats[m.name]
    return c


def poser_les_images(m, images):
    arbre = m.node_tree
    prise = _entree_couleur(m)
    n = _noeud_image(prise)
    if n is None or _couleur_calculee(m):  # (la nouvelle image porte déjà les réglages : elle va droit à la lumière)
        place = n.inputs["Vector"].links[0].from_socket if n is not None and n.inputs["Vector"].links else None
        n = arbre.nodes.new("ShaderNodeTexImage")
        arbre.links.new(n.outputs["Color"], prise)
        if place is not None:
            arbre.links.new(place, n.inputs["Vector"])
    n.image = images["couleur"]
    if "brillance" in images:
        b, s = arbre.nodes.new("ShaderNodeTexImage"), arbre.nodes.new("ShaderNodeSeparateColor")
        b.name, b.image = "Atelya brillance", images["brillance"]
        arbre.links.new(b.outputs["Color"], s.inputs["Color"])
        arbre.links.new(s.outputs["Green"], prise.node.inputs["Roughness"])
        arbre.links.new(s.outputs["Blue"], prise.node.inputs["Metallic"])
        r, c = arbre.nodes.new("ShaderNodeTexImage"), arbre.nodes.new("ShaderNodeNormalMap")
        r.name, r.image = "Atelya relief", images["relief"]
        arbre.links.new(r.outputs["Color"], c.inputs["Color"])
        arbre.links.new(c.outputs["Normal"], prise.node.inputs["Normal"])


def _empreinte(ident, zones, taille):
    quoi = [ident, zones] + ([[round(t, 3) for t in taille]] if any(z.get("en") for z in zones) else [])  # le motif suit la taille
    return hashlib.sha1(json.dumps(quoi, sort_keys=True).encode()).hexdigest()[:12]


def _variante(ident, coll, zones, taille, base):
    """La collection repeinte (faite une fois, réutilisée par les meubles identiques) ; son image est gardée à côté de
    l'enregistrement pour rouvrir vite. Si elle manque, elle est refaite depuis l'original."""
    e = _empreinte(ident, zones, taille)
    nom = f"Retouche {e}"
    c = bpy.data.collections.get(nom)
    if c is not None:
        return c
    dossier = Path(P["ATELIER"]["poses"]).with_name("retouches")
    images = {}
    for i, m in enumerate(matieres_de(coll)):
        z = [x for x in zones if x["matiere"] == m.name]
        if not z:
            continue
        sortes = ("couleur", "brillance", "relief") if any(x.get("en") for x in z) else ("couleur",)
        fichiers = {s: dossier / (f"{e}-{i}.png" if s == "couleur" else f"{e}-{i}-{s}.png") for s in sortes}
        images[m.name] = {}
        if all(f.is_file() for f in fichiers.values()):
            for s, f in fichiers.items():
                images[m.name][s] = bpy.data.images.load(str(f))
                if s != "couleur":
                    images[m.name][s].colorspace_settings.name = "Non-Color"
            continue
        for s, p in fabriquer_les_images(coll, m, pixels_de(m, COTE_FINAL), z, taille, base).items():
            im = _image(f"{nom} {i} {s}", p, donnees=s != "couleur")
            if P["CAPTURE"] is None and P["ESSAI"] is None:
                dossier.mkdir(parents=True, exist_ok=True)
                im.filepath_raw, im.file_format = str(fichiers[s]), "PNG"
                im.save()
            im.pack()
            images[m.name][s] = im
    if not images:
        raise ValueError("les matières de la retouche n'existent plus dans ce modèle")
    return _copier_la_collection(coll, nom, images)


def _mettre_a_la_taille(racine, base, taille):
    """base, taille : largeur, profondeur, hauteur en mètres."""
    racine.scale = [t / b if b > 1e-4 else 1.0 for t, b in zip(taille, base)]
    racine["largeur"], racine["profondeur"], racine["hauteur"] = (float(t) for t in taille)


def appliquer(racine, retouche):
    """Donne au meuble posé sa retouche (vide : l'original)."""
    _sorte, fiche = P["fiche_du_modele"](racine["modele"])
    coll, base = P["modele"](fiche)
    zones = retouche.get("zones") or []
    taille = retouche.get("taille") or list(base)
    racine.instance_collection = _variante(racine["modele"], coll, zones, taille, base) if zones else coll
    _mettre_a_la_taille(racine, base, taille)
    if zones or retouche.get("taille"):
        racine["retouche"] = json.dumps(retouche, ensure_ascii=False)
    elif "retouche" in racine:
        del racine["retouche"]


# ------------------------------------------------------------------------------------------------ la couleur du vrai meuble

def objet_photo(racine):
    """Le meuble de la photo que ce meuble posé représente : (photo, objet) ou (None, None)."""
    objets = P["objets_des_photos"]()

    def trouver(cle):
        nom, _, numero = (cle or "").partition("|")
        return nom, next((o for o in objets.get(nom, []) if str(o.get("numero")) == numero), None)

    n, o = trouver(racine.get("objet_photo"))
    if o is not None:
        return n, o
    for cle, f in P["fabriques"]().items():
        if f.get("glb") and P["fiche_fabriquee"](f)["id"] == racine["modele"]:
            return trouver(cle)
    n, o = P["objet_choisi"]()
    if o is not None and o.get("categorie") == racine.get("sorte"):
        return n, o
    memes = [(n, o) for n, l in objets.items() for o in l if o.get("categorie") == racine.get("sorte")]
    for n, o in memes:
        if any(s["id"] == racine["modele"] for s in o.get("suggestions") or []):
            return n, o
    groupes = {json.dumps(o.get("vues")) for _n, o in memes}
    return memes[0] if memes and len(groupes) == 1 else (None, None)


def couleurs_de_la_photo(racine):
    n, o = objet_photo(racine)
    if o is None:
        return None, []
    vues = [(n2, o2["couleurs"]) for n2, o2 in P["vues_de"](n, o) if o2.get("couleurs")]  # la meilleure vue d'abord
    # la vue qui montre le plus de couleurs (l'assise ET les pieds) ; à égalité, la meilleure vue
    return max(vues, key=lambda v: len(v[1]), default=(None, []))


# ------------------------------------------------------------------------------------------------ la modification en cours

def _scene_claire():
    """Le fond clair de la vue « meuble seul »."""
    s = bpy.data.scenes.new(SCENE)
    s.render.engine = bpy.data.scenes[ETAT["retour"]].render.engine
    s.view_settings.view_transform = "Standard"  # une couleur choisie s'affiche telle quelle
    s.render.use_simplify = True
    s.world = bpy.data.worlds.new("Atelya fond clair")
    s.world.use_nodes = True
    fond = next((n for n in s.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if fond is not None:
        fond.inputs["Color"].default_value = (CLAIR, CLAIR, CLAIR, 1.0)
    soleil = bpy.data.objects.new("Atelya lumière", bpy.data.lights.new("Atelya lumière", "SUN"))
    soleil.data.energy, soleil.data.angle = 0.45, 0.4
    soleil.rotation_euler = (math.radians(40), math.radians(-20), math.radians(-25))
    s.collection.objects.link(soleil)
    return s


def ouvrir(racine, isole=False):
    """`isole` : seul sur fond clair ; sinon SUR PLACE, dans la pièce (demande de NT du 21/12 : voir tout de suite ce que ça donne)."""
    _sorte, fiche = P["fiche_du_modele"](racine["modele"])
    coll, base = P["modele"](fiche)
    r = retouche_de(racine)
    wm = bpy.context.window_manager
    ETAT.clear()
    ETAT.update(racine=racine.name, ident=racine["modele"], zones=[dict(z) for z in r.get("zones") or []], base=list(base),
                retour=bpy.context.window.scene.name if bpy.context.window else bpy.context.scene.name, combien=None, partie=None, isole=isole,
                originaux={}, images={}, types={}, cartes={}, muet=True)
    for m in matieres_de(coll):
        p = pixels_de(m, COTE_TRAVAIL)
        ETAT["originaux"][m.name] = p
        ETAT["images"][m.name] = _image(f"En cours {m.name}", p).name
    travail = _copier_la_collection(coll, "Atelya en cours", {m: {"couleur": bpy.data.images[i]} for m, i in ETAT["images"].items()})
    ETAT["collection"] = travail.name
    s = _scene_claire() if isole else None
    apercu = bpy.data.objects.new(APERCU, None)
    apercu.instance_type, apercu.instance_collection, apercu.empty_display_size = "COLLECTION", travail, 0.01
    if isole:
        s.collection.objects.link(apercu)
    else:  # à la place du meuble, qui se cache le temps de la modification
        apercu.location, apercu.rotation_mode, apercu.rotation_euler = racine.location, racine.rotation_mode, racine.rotation_euler
        (racine.users_collection[0] if racine.users_collection else bpy.context.scene.collection).objects.link(apercu)
        apercu.hide_select = True
        racine.select_set(False)
        racine.hide_set(True)
    ETAT["apercu"] = apercu.name
    taille = r.get("taille") or list(base)
    ETAT["taille"] = list(taille)
    wm.atelya_larg, wm.atelya_prof, wm.atelya_haut = (round(t * 100, 1) for t in taille)
    wm.atelya_tous = False
    ETAT["muet"] = False
    _montrer_la_taille()
    grande = max(ETAT["originaux"], key=lambda m: ETAT["originaux"][m].size, default=None)
    if grande is not None:
        _c, g, parts = types_de(grande)
        choisir(grande, int(np.argmax(np.bincount(g, weights=parts))), eclairer=False)
    repeindre()
    return s


def types_de(matiere):
    """(couleurs types, à quelle partie chacune appartient, leur étendue) pour une matière du meuble."""
    if matiere not in ETAT["types"]:
        p = ETAT["originaux"][matiere]
        pas = max(1, p.shape[0] // 200)
        ETAT["types"][matiere] = R.couleurs_types(R.lab(p[::pas, ::pas, :3]).reshape(-1, 3))
    c, parts = ETAT["types"][matiere]
    return c, R.parties(c, ETAT["combien"]), parts


def zone_choisie():
    """La fiche de la partie choisie si elle est déjà repeinte."""
    if not ETAT.get("partie"):
        return None
    z = ETAT["partie"]
    return next((x for x in ETAT["zones"] if x["matiere"] == z["matiere"] and x["dedans"] == z["dedans"]), None)


def choisir(matiere, numero, eclairer=True):
    c, g, parts = types_de(matiere)
    z = R.zone(c, g, parts, numero, (0.5, 0.5, 0.5))
    origine = [round(float(v), 4) for v in R.rgb(np.array(z["repere"], np.float32))]
    ETAT["partie"] = {**z, "matiere": matiere, "origine": origine, "etendue": float(parts[g == numero].sum())}
    deja = zone_choisie()
    ETAT["muet"] = True
    bpy.context.window_manager.atelya_couleur = (deja or {}).get("couleur") or origine
    ETAT["muet"] = False
    if eclairer:  # la partie choisie s'allume un instant
        p = ETAT["originaux"][matiere].copy()
        t = R.part_de(R.lab(p[..., :3]), z["dedans"], z["dehors"])[..., None]
        p[..., :3] = p[..., :3] * (1 - 0.75 * t) + np.array([1.0, 0.55, 0.0], np.float32) * 0.75 * t
        _ecrire_pixels(bpy.data.images[ETAT["images"][matiere]], p)
        _rafraichir()
        if not bpy.app.background:
            _dans(0.6, repeindre)


def repeindre():
    if not actif():
        return None
    _s, fiche = P["fiche_du_modele"](ETAT["ident"])
    coll, base = P["modele"](fiche)
    ETAT["cartes"] = {k: v for k, v in ETAT["cartes"].items()  # (les cartes d'une autre taille ne servent plus)
                      if (k[1] if k[0] == "motif" else k)[2:] == tuple(round(t, 3) for t in ETAT["taille"])}
    for mat in matieres_de(coll):
        p0, z = ETAT["originaux"][mat.name], [x for x in ETAT["zones"] if x["matiere"] == mat.name]
        images = fabriquer_les_images(coll, mat, p0, z, ETAT["taille"], base, ETAT["cartes"]) if z else {"couleur": p0}
        _montrer_les_images(mat, images)
    _rafraichir()
    return None


def _montrer_les_images(mat, images):
    """Les images en cours, sur la matière de travail ; sans changement de matière, celle-ci retrouve la brillance du modèle."""
    im = bpy.data.images[ETAT["images"][mat.name]]
    if tuple(im.size) != images["couleur"].shape[1::-1]:
        im.scale(images["couleur"].shape[1], images["couleur"].shape[0])
    _ecrire_pixels(im, images["couleur"])
    travail = next(s.material for o in bpy.data.collections[ETAT["collection"]].objects for s in getattr(o, "material_slots", [])
                   if s.link == "OBJECT" and s.material and _noeud_image(_entree_couleur(s.material)).image == im)
    arbre, deja = travail.node_tree, travail.node_tree.nodes.get("Atelya brillance")
    if "brillance" not in images:
        if deja is not None:  # on remet les liens du modèle
            bsdf, source = _entree_couleur(travail).node, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            for nom in ("Roughness", "Metallic", "Normal"):
                for l in list(bsdf.inputs[nom].links):
                    arbre.links.remove(l)
                for l in source.inputs[nom].links:
                    arbre.links.new(arbre.nodes[l.from_node.name].outputs[l.from_socket.identifier], bsdf.inputs[nom])
            for n in (deja, arbre.nodes["Atelya relief"]):
                bpy.data.images.remove(n.image)
                arbre.nodes.remove(n)
        return
    if deja is None:
        neuves = {s: _image(f"En cours {s} {mat.name}", images[s], donnees=True) for s in ("brillance", "relief")}
        poser_les_images(travail, {"couleur": im, **neuves})
    else:
        for s in ("brillance", "relief"):
            _ecrire_pixels(arbre.nodes[f"Atelya {s}"].image, images[s])


def _dans(secondes, fonction):
    if bpy.app.timers.is_registered(fonction):
        bpy.app.timers.unregister(fonction)
    bpy.app.timers.register(fonction, first_interval=secondes)


def _rafraichir():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def mettre_en(sorte):
    """La partie choisie devient de cette matière (None : sa matière d'origine) ; sa couleur reste."""
    z = ETAT.get("partie")
    if not z:
        return
    deja = zone_choisie()
    if deja is None:
        if sorte is None:
            return
        colorer(z["origine"])
        deja = zone_choisie()
    if sorte is None:
        deja.pop("en", None)
        if deja["couleur"] == z["origine"]:
            ETAT["zones"].remove(deja)
    else:
        deja["en"] = sorte
    if bpy.app.background:
        repeindre()
    else:
        _dans(0.05, repeindre)


def colorer(couleur):
    """La partie choisie prend cette couleur (None : elle retrouve la sienne). Sa matière reste."""
    z = ETAT.get("partie")
    if not z:
        return
    en = (zone_choisie() or {}).get("en")
    if couleur is None and en:
        couleur = z["origine"]
    ETAT["zones"] = [x for x in ETAT["zones"] if not (x["matiere"] == z["matiere"] and x["dedans"] == z["dedans"])]
    if couleur is not None:
        ETAT["zones"].append({k: z[k] for k in ("matiere", "dedans", "dehors", "repere")} | {"couleur": [round(float(v), 4) for v in couleur]}
                             | ({"en": en} if en else {}))
    ETAT["muet"] = True
    bpy.context.window_manager.atelya_couleur = couleur if couleur is not None else z["origine"]
    ETAT["muet"] = False
    if bpy.app.background:
        repeindre()
    else:
        _dans(0.15, repeindre)  # (pendant qu'on glisse dans la roue des couleurs, on ne repeint pas à chaque point)


def _montrer_la_taille():
    a = bpy.data.objects[ETAT["apercu"]]
    a.scale = [t / b if b > 1e-4 else 1.0 for t, b in zip(ETAT["taille"], ETAT["base"])]


def taille_changee(rang):
    def f(self, context):
        if not actif() or ETAT["muet"]:
            return
        wm = context.window_manager
        voulu = [wm.atelya_larg / 100, wm.atelya_prof / 100, wm.atelya_haut / 100]
        if wm.atelya_proportions:
            k = voulu[rang] / max(ETAT["taille"][rang], 1e-4)
            voulu = [t * k for t in ETAT["taille"]]
            ETAT["muet"] = True
            wm.atelya_larg, wm.atelya_prof, wm.atelya_haut = (t * 100 for t in voulu)
            ETAT["muet"] = False
        ETAT["taille"] = voulu
        _montrer_la_taille()
        if any(z.get("en") for z in ETAT["zones"]) and not bpy.app.background:
            _dans(0.8, repeindre)  # le motif garde sa vraie taille sur un meuble agrandi
    return f


def couleur_changee(self, context):
    if actif() and not ETAT["muet"]:
        colorer(tuple(self.atelya_couleur))


def retouche_en_cours():
    r = {}
    if any(abs(t - b) > 0.002 for t, b in zip(ETAT["taille"], ETAT["base"])):
        r["taille"] = [round(float(t), 4) for t in ETAT["taille"]]
    if ETAT["zones"]:
        r["zones"] = ETAT["zones"]
    return r


def identiques():
    """Les autres meubles posés du même modèle, avec la même retouche qu'au départ (les six chaises d'une table)."""
    racine = bpy.data.objects[ETAT["racine"]]
    return [o for o in bpy.data.objects if o.get("atelya_meuble") and o != racine and o.get("modele") == ETAT["ident"]
            and retouche_de(o) == retouche_de(racine) and o.users_collection]


def fermer(garder):
    if not actif():
        return None
    racine, r = bpy.data.objects[ETAT["racine"]], retouche_en_cours()
    autres = identiques() if garder and bpy.context.window_manager.atelya_tous else []
    retour = bpy.data.scenes.get(ETAT["retour"])
    if bpy.context.window is not None and retour is not None:
        bpy.context.window.scene = retour
    travail = bpy.data.collections[ETAT["collection"]]
    images = [bpy.data.images[i] for i in ETAT["images"].values() if i in bpy.data.images]
    images += [i for i in bpy.data.images if i.name.startswith(("En cours brillance", "En cours relief"))]
    apercu, s = bpy.data.objects[ETAT["apercu"]], bpy.data.scenes.get(SCENE)
    monde, lampe = s.world if s is not None else None, bpy.data.lights.get("Atelya lumière")
    mats = {sl.material for o in travail.objects for sl in getattr(o, "material_slots", []) if sl.link == "OBJECT" and sl.material}
    ETAT.clear()
    if s is not None:
        bpy.data.scenes.remove(s)
    bpy.data.objects.remove(apercu)
    for o in list(travail.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(travail)
    for m in mats:
        bpy.data.materials.remove(m)
    for x, d in [(i, bpy.data.images) for i in images] + [(monde, bpy.data.worlds), (lampe, bpy.data.lights)]:
        if x is not None:
            d.remove(x)
    if garder:
        for o in [racine] + autres:
            appliquer(o, r)
    _remontrer(racine)
    return racine


def _remontrer(racine):
    if racine.name in bpy.context.view_layer.objects:
        racine.hide_set(False)
        racine.select_set(True)
        bpy.context.view_layer.objects.active = racine


def reparer():
    """Un Ctrl+Z a pu ramener le milieu d'une modification (le meuble caché, sa copie de travail à sa place) : le meuble revient."""
    if ETAT or APERCU not in bpy.data.objects:
        return
    bpy.data.objects.remove(bpy.data.objects[APERCU])
    for o in bpy.context.view_layer.objects:
        if o.get("atelya_meuble") and o.hide_get():
            o.hide_set(False)


# ------------------------------------------------------------------------------------------------ les boutons

class ATELYA_OT_modifier(bpy.types.Operator):
    bl_idname = "atelya.modifier"
    bl_label = "Modifier"
    bl_description = "Changer sa taille, ses couleurs et ses matières, là où il est. Le modèle d'origine ne change jamais"
    isole: bpy.props.BoolProperty(name="Seul, sur fond clair", default=False)

    def execute(self, context):
        o = P["actif"]()
        if o is None or actif():
            return {"CANCELLED"}
        _a, sp = P["vue_3d"](context)
        vue = None
        if sp is not None and self.isole:
            r3, sh = sp.region_3d, sp.shading
            vue = {"p": r3.view_perspective, "l": r3.view_location.copy(), "q": r3.view_rotation.copy(), "d": r3.view_distance,
                   "type": sh.type, "monde": sh.use_scene_world, "lampes": sh.use_scene_lights}
        try:
            s = ouvrir(o, self.isole)
        except Exception as e:
            print("atelier : modification impossible :", type(e).__name__, e)
            nettoyer()
            _remontrer(o)
            self.report({"ERROR"}, "Ce meuble ne peut pas être modifié (ses images sont illisibles)")
            return {"CANCELLED"}
        ETAT["vue"] = vue
        if self.isole:
            if context.window is not None:
                context.window.scene = s
            if sp is not None:
                cadrer(sp)
        return {"FINISHED"}


def nettoyer():
    """Après un départ raté : rien ne reste de la scène de modification."""
    ETAT.clear()
    if SCENE in bpy.data.scenes:
        bpy.data.scenes.remove(bpy.data.scenes[SCENE])
    if APERCU in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[APERCU])


def cadrer(sp):
    r3, sh = sp.region_3d, sp.shading
    l, p, h = ETAT["taille"]
    r3.view_perspective = "PERSP"
    r3.view_location = Vector((0.0, 0.0, h / 2))
    r3.view_rotation = Euler((math.radians(72), 0.0, math.radians(-28))).to_quaternion()
    r3.view_distance = 2.6 * max(l, p, h)
    sh.type = "MATERIAL"
    sh.use_scene_world = sh.use_scene_lights = True


def remettre_la_vue_perdue():
    if PERDUE and bpy.context.window is not None:
        _remettre_la_vue(bpy.context, PERDUE.pop("vue", None))


def _remettre_la_vue(context, vue):
    _a, sp = P["vue_3d"](context)
    if sp is None or not vue:
        return
    r3, sh = sp.region_3d, sp.shading
    sh.type = vue["type"]
    sh.use_scene_world, sh.use_scene_lights = vue["monde"], vue["lampes"]
    r3.view_location, r3.view_rotation, r3.view_distance = vue["l"], vue["q"], vue["d"]
    r3.view_perspective = vue["p"]


class ATELYA_OT_modifier_garder(bpy.types.Operator):
    bl_idname = "atelya.modifier_garder"
    bl_label = "Garder"
    bl_description = "Revient dans le logement avec le meuble modifié"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        vue, n = ETAT.get("vue"), 1 + (len(identiques()) if context.window_manager.atelya_tous else 0)
        if context.window is not None:
            context.window.cursor_set("WAIT")  # (une matière se dessine en pleine finesse : 5 à 15 secondes)
        encastres = [o for o in [bpy.data.objects[ETAT["racine"]]] + (identiques() if context.window_manager.atelya_tous else [])
                     if P["cuisines"].reboucher_pour(o)]  # (un évier encastré : le plan suivra sa nouvelle taille)
        try:
            racine = fermer(True)
        finally:
            if context.window is not None:
                context.window.cursor_set("DEFAULT")
        _remettre_la_vue(context, vue)
        for o in encastres:
            P["cuisines"].encastrer(o)
        P["noter"](f"modifié ({n} meuble(s))" if retouche_de(racine) else f"revenu à l'original ({n} meuble(s))", racine)
        return {"FINISHED"}


class ATELYA_OT_modifier_annuler(bpy.types.Operator):
    bl_idname = "atelya.modifier_annuler"
    bl_label = "Annuler"
    bl_description = "Revient dans le logement, le meuble reste comme avant"

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        vue = ETAT.get("vue")
        fermer(False)
        _remettre_la_vue(context, vue)
        return {"FINISHED"}


class ATELYA_OT_modifier_original(bpy.types.Operator):
    bl_idname = "atelya.modifier_original"
    bl_label = "Revenir à l'original"
    bl_description = "Enlève toutes les modifications (taille, couleurs et matières)"

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        wm = context.window_manager
        ETAT["zones"], ETAT["taille"], ETAT["muet"] = [], list(ETAT["base"]), True
        wm.atelya_larg, wm.atelya_prof, wm.atelya_haut = (t * 100 for t in ETAT["base"])
        if ETAT["partie"]:
            wm.atelya_couleur = ETAT["partie"]["origine"]
        ETAT["muet"] = False
        _montrer_la_taille()
        repeindre()
        return {"FINISHED"}


def partie_sous(scene, depsgraph, origine, direction):
    """La partie du meuble touchée par ce rayon : (matière, numéro de partie) ou None."""
    from mathutils.geometry import barycentric_transform, intersect_point_tri
    miens, direction = {x.name for x in bpy.data.collections[ETAT["collection"]].objects}, Vector(direction).normalized()
    for _essai in range(60):  # dans la pièce : ce qui est devant le meuble choisi (un autre meuble, un mur) est traversé
        ok, lieu, _n, face, o, matrice = scene.ray_cast(depsgraph, origine, direction)
        if not ok:
            return None
        if o.name in miens and o.type == "MESH":
            break
        origine = lieu + direction * 0.001
    else:
        return None
    o = o.evaluated_get(depsgraph)  # (la face touchée est celle de la forme affichée, arrondis compris)
    m, poly = o.data, o.data.polygons[face]
    mat = o.material_slots[poly.material_index].material if poly.material_index < len(o.material_slots) else None
    noms = {i: n for n, i in ETAT["images"].items()}
    noeud = _noeud_image(_entree_couleur(mat)) if _entree_couleur(mat) is not None else None
    nom = noms.get(noeud.image.name) if noeud is not None else None
    if nom is None:
        return None
    p = ETAT["originaux"][nom]
    u = v = 0.0
    if m.uv_layers.active is not None:
        uv, l = m.uv_layers.active.data, matrice.inverted() @ lieu
        coins = list(poly.loop_indices)
        for k in range(1, len(coins) - 1):
            t = [coins[0], coins[k], coins[k + 1]]
            a, b, c = (m.vertices[m.loops[i].vertex_index].co for i in t)
            if k == len(coins) - 2 or intersect_point_tri(l, a, b, c):
                q = barycentric_transform(l, a, b, c, *(uv[i].uv.to_3d() for i in t))
                u, v = q.x, q.y
                break
    u, v = _sur_l_image(mat, np.array([u, v]))
    h, w = p.shape[:2]
    x, y = int((u % 1.0) * w) % w, int((v % 1.0) * h) % h
    autour = p[max(0, y - 1):y + 2, max(0, x - 1):x + 2, :3].reshape(-1, 3)
    c, g, _parts = types_de(nom)
    point = np.median(R.lab(autour), 0)
    return nom, int(g[int(np.argmin([R._ecart(point, q) for q in c]))])


class ATELYA_OT_choisir_partie(bpy.types.Operator):
    bl_idname = "atelya.choisir_partie"
    bl_label = "Cliquer la partie à changer"
    bl_description = "Puis cliquez sur le meuble (le tissu, les pieds) : seule cette partie changera de couleur"

    def invoke(self, context, event):
        if not actif():
            return {"CANCELLED"}
        context.window_manager.modal_handler_add(self)
        context.window.cursor_modal_set("EYEDROPPER")
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        from bpy_extras import view3d_utils
        if event.type in {"ESC", "RIGHTMOUSE"} or not actif():
            context.window.cursor_modal_restore()
            return {"CANCELLED"}
        if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"}:
            return {"PASS_THROUGH"}  # tourner autour du meuble en cherchant la partie
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"RUNNING_MODAL"}
        a, sp = P["vue_3d"](context)
        reg = next(r for r in a.regions if r.type == "WINDOW")
        xy = (event.mouse_x - reg.x, event.mouse_y - reg.y)
        ui = next((r for r in a.regions if r.type == "UI"), None)
        if not (0 <= xy[0] < reg.width and 0 <= xy[1] < reg.height) or (ui is not None and ui.width > 1 and event.mouse_x >= ui.x):
            context.window.cursor_modal_restore()  # un clic dans le panneau : on laisse NT s'en servir
            return {"CANCELLED", "PASS_THROUGH"}
        o = view3d_utils.region_2d_to_origin_3d(reg, sp.region_3d, xy)
        d = view3d_utils.region_2d_to_vector_3d(reg, sp.region_3d, xy)
        touche = partie_sous(context.scene, context.evaluated_depsgraph_get(), o, d)
        if touche is None:
            return {"RUNNING_MODAL"}
        context.window.cursor_modal_restore()
        choisir(*touche)
        return {"FINISHED"}


class ATELYA_OT_parties(bpy.types.Operator):
    bl_idname = "atelya.parties"
    bl_label = "Séparer plus ou moins"
    bl_description = "Si la partie choisie prend trop (ou pas assez) du meuble"
    pas: bpy.props.IntProperty(default=1)

    def execute(self, context):
        if not actif() or not ETAT["partie"]:
            return {"CANCELLED"}
        m, avant = ETAT["partie"]["matiere"], ETAT["partie"]["repere"]
        c, g, _p = types_de(m)
        n = int(g.max()) + 1 + self.pas
        if not 1 <= n <= len(c):
            return {"CANCELLED"}
        ETAT["combien"] = n
        # les parties déjà repeintes restent ; on garde choisie celle qui contient le même endroit
        c, g, _p = types_de(m)
        choisir(m, int(g[int(np.argmin([R._ecart(np.array(avant, np.float32), q) for q in c]))]))
        return {"FINISHED"}


class ATELYA_OT_couleur_photo(bpy.types.Operator):
    bl_idname = "atelya.couleur_photo"
    bl_label = "Reprendre cette couleur"
    bl_description = "Donne à la partie choisie la couleur lue sur la photo du client"
    rang: bpy.props.IntProperty(default=0)

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        _n, c = couleurs_de_la_photo(bpy.data.objects[ETAT["racine"]])
        if self.rang >= len(c):
            return {"CANCELLED"}
        colorer(c[self.rang]["couleur"])
        return {"FINISHED"}


class ATELYA_OT_matiere(bpy.types.Operator):
    bl_idname = "atelya.matiere"
    bl_label = "Changer la matière"
    bl_description = "La partie choisie prend cette matière (sa couleur reste : changez-la au-dessus)"
    en: bpy.props.StringProperty()

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        mettre_en(self.en or None)
        return {"FINISHED"}


class ATELYA_OT_couleur_origine(bpy.types.Operator):
    bl_idname = "atelya.couleur_origine"
    bl_label = "Remettre sa couleur d'origine"

    def execute(self, context):
        if not actif():
            return {"CANCELLED"}
        colorer(None)
        return {"FINISHED"}


class ATELYA_OT_modifier_reserve(bpy.types.Operator):
    bl_idname = "atelya.modifier_reserve"
    bl_label = "Garder aussi dans « Mes meubles »"
    bl_description = "Ce meuble modifié pourra resservir dans un autre logement"
    nom: bpy.props.StringProperty(name="Son nom")

    def invoke(self, context, event):
        if not actif():
            return {"CANCELLED"}
        sorte = bpy.data.objects[ETAT["racine"]].get("sorte") or "meuble"
        self.nom = f"{P['NOMS_SIMPLES'].get(sorte, sorte.replace('_', ' '))} modifié"
        return context.window_manager.invoke_props_dialog(self, title="Garder dans « Mes meubles »", confirm_text="Garder")

    def execute(self, context):
        import shutil
        if not actif():
            return {"CANCELLED"}
        racine, r = bpy.data.objects[ETAT["racine"]], P["reserve"]()
        _s, fiche = P["fiche_du_modele"](ETAT["ident"])
        ident = "mes-" + time.strftime("%Y%m%d-%H%M%S")
        parent = r.get(ETAT["ident"]) or {}
        fabrique = ETAT["ident"].startswith("fabrique-")
        fichier = str(fiche["fichier"])
        ecrire = P["CAPTURE"] is None and P["ESSAI"] is None
        if fabrique and ecrire:  # un fabriqué vit dans le dossier de son logement : la réserve en garde une copie
            (P["RESERVE"] / ident).mkdir(parents=True, exist_ok=True)
            shutil.copy(fichier, P["RESERVE"] / ident / Path(fichier).name)
            fichier = f"{ident}/{Path(fichier).name}"
        t = ETAT["taille"]
        blendkit = P["blendkit"].fiches().get(ETAT["ident"]) or {}  # (son auteur et sa licence le suivent)
        r[ident] = {"id": ident, "nom": self.nom or "meuble modifié", "fichier": fichier, "largeur_voulue": fiche.get("largeur_voulue"),
                    "nom_du_fichier": fiche.get("nom_du_fichier"), "redresser": fiche.get("redresser"),
                    "licence": blendkit.get("licence") or parent.get("licence"),
                    "source": parent.get("source") or blendkit.get("source") or ("fabriqué d'après photo" if fabrique else "catalogue ABO"),
                    "auteur": parent.get("auteur") or blendkit.get("auteur"), "page": parent.get("page") or blendkit.get("page"), "modifie_depuis": ETAT["ident"],
                    "date": time.strftime("%Y-%m-%d %H:%M"), "categorie": racine.get("sorte"), "logements": [],
                    "taille": [round(t[0], 3), round(t[2], 3), round(t[1], 3)], "retouche": retouche_en_cours()}
        if ecrire:
            P["ecrire_la_reserve"](r)
        P["noter"](f"gardé dans « Mes meubles » : {self.nom}")
        self.report({"INFO"}, "Gardé dans « Mes meubles »")
        return {"FINISHED"}


def dessiner(context, l):
    """Le panneau pendant la modification."""
    wm = context.window_manager
    b = l.box()
    b.label(text=f"Modifier : {ETAT['racine']}", icon="GREASEPENCIL")
    ligne = b.row(align=True)
    ligne.scale_y = 1.4
    ligne.operator("atelya.modifier_garder", icon="CHECKMARK")
    ligne.operator("atelya.modifier_annuler", icon="X")
    n = len(identiques())
    if n:
        b.prop(wm, "atelya_tous", text=f"Changer aussi les {n} autres pareils" if n > 1 else "Changer aussi l'autre pareil")
    b.label(text="Tourner autour : molette enfoncée", icon="ORIENTATION_GIMBAL")

    b = l.box()
    b.label(text="La couleur", icon="COLOR")
    b.operator("atelya.choisir_partie", icon="EYEDROPPER")
    z = ETAT.get("partie")
    if z:
        b.label(text=f"Partie choisie : {100 * z['etendue']:.0f} % du meuble")
        ligne = b.row()
        ligne.scale_y = 1.6
        ligne.prop(wm, "atelya_couleur", text="")
        nom, couleurs = couleurs_de_la_photo(bpy.data.objects[ETAT["racine"]])
        if couleurs:
            b.label(text=f"Le vrai meuble ({nom.replace('-', ' ')}) :", icon="IMAGE_DATA")
            for k, c in enumerate(couleurs[:3]):
                ligne = b.row(align=True)
                ligne.template_icon(icon_value=pastille(c["couleur"]), scale=1.2)
                ligne.operator("atelya.couleur_photo", text="Reprendre cette couleur").rang = k
        b.operator("atelya.couleur_origine", icon="LOOP_BACK")
        ligne = b.row(align=True)
        ligne.operator("atelya.parties", text="Prend trop").pas = 1
        ligne.operator("atelya.parties", text="Pas assez").pas = -1
        b = l.box()
        b.label(text="La matière de cette partie", icon="MATERIAL")
        en = (zone_choisie() or {}).get("en")
        g = b.grid_flow(columns=2, even_columns=True, align=True, row_major=True)
        for k, s in T.SORTES.items():
            g.operator("atelya.matiere", text=s["nom"], depress=en == k).en = k
        b.operator("atelya.matiere", text="Sa matière d'origine", icon="LOOP_BACK", depress=en is None).en = ""

    b = l.box()
    b.label(text="La taille (en centimètres)", icon="FULLSCREEN_ENTER")
    b.prop(wm, "atelya_proportions")
    col = b.column(align=True)
    col.prop(wm, "atelya_larg")
    col.prop(wm, "atelya_prof")
    col.prop(wm, "atelya_haut")

    l.operator("atelya.modifier_original", icon="LOOP_BACK")
    l.operator("atelya.modifier_reserve", icon="FUND")


_PASTILLES = {}


def pastille(couleur):
    """Une petite image unie, pour montrer une couleur à côté d'un bouton."""
    import bpy.utils.previews
    if "tout" not in _PASTILLES:
        _PASTILLES["tout"] = bpy.utils.previews.new()
    nom = "-".join(f"{v:.3f}" for v in couleur)
    if nom not in _PASTILLES["tout"]:
        i = _PASTILLES["tout"].new(nom)
        i.icon_size = i.image_size = (32, 32)
        i.icon_pixels_float = i.image_pixels_float = [*couleur, 1.0] * (32 * 32)
    return _PASTILLES["tout"][nom].icon_id


CLASSES = (ATELYA_OT_modifier, ATELYA_OT_modifier_garder, ATELYA_OT_modifier_annuler, ATELYA_OT_modifier_original,
           ATELYA_OT_choisir_partie, ATELYA_OT_parties, ATELYA_OT_couleur_photo, ATELYA_OT_matiere, ATELYA_OT_couleur_origine, ATELYA_OT_modifier_reserve)


def enregistrer_les_classes():
    wm = bpy.types.WindowManager
    cm = dict(min=3.0, max=600.0, precision=1, step=100)
    wm.atelya_larg = bpy.props.FloatProperty(name="Largeur", update=taille_changee(0), **cm)
    wm.atelya_prof = bpy.props.FloatProperty(name="Profondeur", update=taille_changee(1), **cm)
    wm.atelya_haut = bpy.props.FloatProperty(name="Hauteur", update=taille_changee(2), **cm)
    wm.atelya_proportions = bpy.props.BoolProperty(name="Garder les proportions", default=True)
    wm.atelya_tous = bpy.props.BoolProperty(name="Changer aussi les pareils", default=False)
    wm.atelya_couleur = bpy.props.FloatVectorProperty(name="Couleur", subtype="COLOR_GAMMA", size=3, min=0.0, max=1.0,
                                                      default=(0.5, 0.5, 0.5), update=couleur_changee)
    for c in CLASSES:
        bpy.utils.register_class(c)
