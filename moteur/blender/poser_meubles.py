"""Script lu par Blender (importé par poser_briques.py) : pose les meubles du plan de construction (B4, 09/11/2026).

Meuble du commerce (« fichier » = un modèle ABO .glb) : importé, mis aux dimensions demandées, tourné, posé. Un modèle ABO
arrive avant tourné vers -y, posé au sol (bas à z = 0), centré, largeur le long de x (vérifié le 09/11/2026 sur un canapé). On
le met à l'échelle sans trop le déformer : chaque sens suit la dimension demandée, mais sans s'écarter de plus de ECART_FORME de
l'échelle médiane (un canapé un peu plus long reste un canapé, pas un banc étiré).

Meuble sur mesure (cuisine, îlot, caisson…) ou modèle introuvable : un bloc aux dimensions et à la couleur relevées.

Collection « Meubles » à la racine de la scène : les scènes d'éclairage (copies liées) la partagent.
"""
import math

import bpy
from mathutils import Vector

BLANC_DIT = 220  # même seuil que moteur/couleur_des_placards.BLANC_DIT (ce fichier tourne dans Blender, sans le moteur)

ECART_FORME = 0.15
A_PLAT_AU_MUR = ("tableau", "miroir", "horloge")
PENDUS = ("suspension",)
GROSSI_MAX_PENDU = 1.6  # un modèle de luminaire n'est jamais grossi de plus de 60 %
TEXTURE_RENDU, TEXTURE_VUE = "2048", "1024"  # les modèles ABO ont des photos de 4096 points : trop pour 8 Go de carte graphique


_MODELES: dict[str, tuple] = {}  # fichier .glb → (collection du modèle, sa taille) : importé une seule fois


def poser_meubles(scene, meubles: list[dict]) -> int:
    if not meubles:
        return 0
    _MODELES.clear()
    from niches import rattacher  # fours encastrés logés dans la niche de leur meuble (niches.py)
    print(f"   fours logés dans une niche : {rattacher(meubles)}")
    collection = bpy.data.collections.new("Meubles")
    scene.collection.children.link(collection)
    for m in meubles:
        racine = bpy.data.objects.new("Meuble_" + m["id"], None)
        collection.objects.link(racine)
        racine["categorie"] = m["categorie"]
        # (13/12/2026) un placard bâti ou une porte de placard BLANC, à fleur de mur, est peint comme son mur : le réglage
        # de l'appareil le mesure avec les murs blancs (rendre.reglage_de_photographe). (14/12) Pas un placard de COULEUR :
        # il ne sera pas blanc à l'image ; compté blanc, le dressing taupe d'app-001 assombrissait toute sa vue (essai n72)
        couleur = m.get("couleur")
        if (m.get("bati") and m["categorie"] in ("placard", "porte_de_placard")
                and not (couleur and min(float(v) for v in couleur) < BLANC_DIT)):
            racine["comme_un_mur"] = True
        if m.get("modele"):
            racine["modele_abo"] = m["modele"]
        if m.get("fichier_image"):
            panneau_a_image(m, racine, collection)
        elif m.get("fichier") and not m.get("sur_mesure"):
            instancier(scene, m, racine, collection)
        else:
            bloc(m, racine, collection)
        racine.location = (m["position"][0], m["position"][1], m.get("altitude", 0.0))
        racine.rotation_euler = (0.0, 0.0, math.radians(m.get("face", 0.0) + 90.0))  # avant du modèle : -y → direction « face »
        if m.get("literie"):  # couette, oreillers, plaid sur le matelas (10/11/2026)
            from literie import habiller
            habiller(scene, m, racine, collection)
        if m.get("photo_vue"):  # la photo du client recollée sur les faces tournées vers son appareil (3/12/2026)
            from recoller import recoller
            print(f"   photo recollée sur {m['id']} ({m['categorie']}) : {recoller(m, racine, collection)} face(s)")
    # (12/12/2026) la limite ne sert qu'aux modèles du commerce (photos de 4096 points) : posée dès qu'un logement avait UN
    # objet, même dessiné (une cheminée, un placard bâti), elle divisait par deux la finesse de TOUTES les images de la
    # maquette, sols compris (un parquet sur mesure de 2072 points rendu à 1036 : lames et joints flous). Vu dans l'essai
    # n69 : app-001, seul logement sans objet jusque-là, perdait un quart de la netteté de ses sols avec son premier placard.
    if _MODELES:
        limiter_textures(scene)
    return len(meubles)


def modele(scene, fichier: str):
    """Importe un modèle ABO dans sa propre collection, recentré (milieu du pied à l'origine), hors de la scène : les meubles
    en sont des « instances » (4 chaises = un seul modèle en mémoire)."""
    if fichier in _MODELES:
        return _MODELES[fichier]
    coll = bpy.data.collections.new("ABO_" + fichier.replace("\\", "/").rsplit("/", 1)[-1].removesuffix(".glb"))
    scene.collection.children.link(coll)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[coll.name]
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fichier)
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    for o in nouveaux:
        if coll not in o.users_collection:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in nouveaux if o.type == "MESH" for c in o.bound_box]
    if pts:
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        centre = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        for o in nouveaux:
            if o.parent is None:
                o.location = o.location - centre
        taille = mx - mn
    else:
        taille = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection
    scene.collection.children.unlink(coll)
    coll.use_fake_user = True  # gardée dans le fichier sans être dans la scène
    _MODELES[fichier] = (coll, taille)
    return _MODELES[fichier]


def instancier(scene, m: dict, racine, collection) -> None:
    coll, taille = modele(scene, m["fichier"])
    largeur, profondeur, hauteur = m["dimensions"]
    voulu = [largeur / max(taille.x, 1e-4), profondeur / max(taille.y, 1e-4), hauteur / max(taille.z, 1e-4)]
    med = sorted(voulu)[1]
    echelle = [min(max(s, med * (1 - ECART_FORME)), med * (1 + ECART_FORME)) for s in voulu]
    # ZÉRO COLLISION (NT, 16/11/2026) : le contrôle (moteur/collisions.py) juge la BOÎTE demandée ; le modèle ne doit donc jamais
    # en dépasser vu de dessus. Sans cela, un modèle plus profond que prévu (jusqu'à 15 %) entrait dans le mur alors que sa boîte
    # ne le touchait pas. S'il dépasse, il est réduit d'un bloc (sans le déformer) jusqu'à tenir dedans. Un objet accroché à plat
    # (tableau, miroir, horloge) n'est jugé que sur sa largeur : son épaisseur de cadre ne gêne personne.
    axes = (0,) if m["categorie"] in A_PLAT_AU_MUR else (0, 1)
    depasse = max(echelle[k] / voulu[k] for k in axes)
    if depasse > 1.0:
        echelle = [e / depasse for e in echelle]
    if m["categorie"] in PENDUS and max(echelle) > GROSSI_MAX_PENDU:
        # UN LUMINAIRE N'EST PAS GROSSI À L'INFINI (30/11/2026) : un lustre d'1,60 m (grand lustre en fil du séjour d'app-001)
        # recevait un modèle de 40 cm grossi quatre fois, une coupole pleine énorme au plafond. Au-delà de GROSSI_MAX_PENDU le
        # modèle garde cette limite : plus petit que le vrai, mais à sa place et vraisemblable.
        k = GROSSI_MAX_PENDU / max(echelle)
        echelle = [e * k for e in echelle]
    inst = bpy.data.objects.new("Modele_" + m["id"], None)
    inst.instance_type = "COLLECTION"
    inst.instance_collection = coll
    collection.objects.link(inst)
    inst.parent = racine
    inst.scale = echelle
    if m["categorie"] in PENDUS:  # un luminaire reste accroché au plafond : c'est son HAUT qui est à la hauteur demandée
        inst.location = (0.0, 0.0, max(0.0, hauteur - taille.z * echelle[2]))


def panneau_a_image(m: dict, racine, collection) -> None:
    """Un objet PLAT qui porte l'image recopiée de la photo du client (un tableau, 30/11/2026) : un panneau mince à ses mesures,
    l'image sur sa face avant (elle comprend le cadre), ses chants de la couleur du bord de l'image. Vraie image de matière :
    elle part telle quelle dans le paquet pour Unreal."""
    largeur, profondeur, hauteur = m["dimensions"]
    x, y = largeur / 2, min(profondeur, 0.03) / 2
    maillage = bpy.data.meshes.new("Panneau_" + m["id"])
    sommets = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, hauteur), (x, -y, hauteur), (x, y, hauteur), (-x, y, hauteur)]
    faces = [(0, 1, 5, 4), (0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]  # la face AVANT (−y) en premier
    maillage.from_pydata(sommets, [], faces)
    maillage.update()
    uv = maillage.uv_layers.new(name="image")
    coins = {0: (0.0, 0.0), 1: (1.0, 0.0), 5: (1.0, 1.0), 4: (0.0, 1.0)}
    for boucle in maillage.loops:
        # la face avant porte toute l'image ; les autres faces prennent un point du bord (la couleur du cadre)
        uv.data[boucle.index].uv = coins.get(boucle.vertex_index, (0.01, 0.01)) if boucle.index < 4 else (0.01, 0.01)
    objet = bpy.data.objects.new("Panneau_" + m["id"], maillage)
    objet.parent = racine
    collection.objects.link(objet)
    materiau = bpy.data.materials.new("Image_" + m["id"])
    materiau.use_nodes = True
    arbre = materiau.node_tree
    bsdf = next(n for n in arbre.nodes if n.type == "BSDF_PRINCIPLED")
    photo = arbre.nodes.new("ShaderNodeTexImage")
    photo.image = bpy.data.images.load(m["fichier_image"], check_existing=True)
    photo.image.pack()
    photo.extension = "EXTEND"
    arbre.links.new(photo.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    maillage.materials.append(materiau)


def bloc(m: dict, racine, collection) -> None:
    from sur_mesure import DESSINS  # même dossier (poser_briques.py l'ajoute au chemin de Python)
    if m["categorie"] in DESSINS:
        DESSINS[m["categorie"]](m, racine, collection)
        return
    largeur, profondeur, hauteur = m["dimensions"]
    maillage = bpy.data.meshes.new("Bloc_" + m["id"])
    x, y = largeur / 2, profondeur / 2
    sommets = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, hauteur), (x, -y, hauteur), (x, y, hauteur), (-x, y, hauteur)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    maillage.from_pydata(sommets, [], faces)
    maillage.update()
    objet = bpy.data.objects.new("Bloc_" + m["id"], maillage)
    objet.parent = racine
    collection.objects.link(objet)
    biseau = objet.modifiers.new("Arrondi", "BEVEL")  # arêtes à peine adoucies : un meuble n'a pas d'arête au rasoir
    biseau.width, biseau.segments = 0.004, 2
    couleur = [c / 255.0 for c in (m.get("couleur") or (200, 200, 200))]
    lineaire = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in couleur]
    materiau = bpy.data.materials.new("Meuble_" + m["id"])
    materiau.use_nodes = True
    bsdf = next(n for n in materiau.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lineaire, 1.0)
    brillant = m["categorie"] in ("television", "ilot", "meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine")
    bsdf.inputs["Roughness"].default_value = 0.25 if m["categorie"] == "television" else (0.35 if brillant else 0.6)
    maillage.materials.append(materiau)


def limiter_textures(scene) -> None:
    scene.render.use_simplify = True
    for nom, valeur in (("texture_limit_render", TEXTURE_RENDU), ("texture_limit", TEXTURE_VUE)):
        try:
            setattr(scene.cycles, nom, valeur)
        except (AttributeError, TypeError):
            pass
