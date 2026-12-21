"""BLENDERKIT DANS L'ATELIER (décision de NT, 21/12/2026 : « On branche Blender Kit dans l'atelier »).

« Chercher dans BlenderKit » ouvre la recherche du module officiel avec les mots déjà remplis (la sorte et la couleur du meuble
cliqué sur la photo). NT clique un modèle : le module le télécharge et le met dans la scène ; l'atelier l'ADOPTE aussitôt : il
devient le meuble choisi, à la place, au sens et (si besoin) à la taille du vrai, puis se modifie, s'enregistre et revient à la
réouverture comme les autres. Un meuble à la fois, seulement sur un clic de NT : ce fichier ne télécharge rien lui-même.

NT peut aussi écrire ses propres mots, en français (case « Mots à chercher », sa demande du 21/12/2026) : ils sont mis en anglais
par blendkit_mots.py, et gardés pour chaque meuble dans mots-blendkit.json.

Une fiche par logement, meubles-blendkit.json : nom, auteur, page, licence affichée, date, et le meuble de la photo remplacé.
Sans le module, déconnecté ou hors ligne, l'atelier marche comme avant et le panneau le dit. Le compte est celui de NT, dans le
module : jamais lu ici (on regarde seulement s'il y en a un). Chargé par panneau.py, qui lui prête ses outils (`brancher`).
"""
import importlib
import json
import math
import sys
import time
import traceback
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

from blendkit_regles import (AU_MUR, PAS_UN_SUPPORT, SUR_UN_MEUBLE, collection_a_prendre, debout, fiche_du_logement, largeur_corrigee, mots_blendkit,
                             tete_en_bas)

from blendkit_mots import en_anglais, moins_de_mots, non_traduits, phrase, precisions, rayon, sorte_des_mots

P = {}
_CHAMP = {"pour": None, "nous": False}  # la case des mots : le meuble dont elle parle ; « nous » : c'est l'atelier qui l'écrit
_ADOPTES = set()  # les objets déjà adoptés : revenus par « Revenir en arrière », ils sont seulement retirés
_POUR = {}  # modèle en route → le meuble de la photo choisi au moment du clic
_ESSAI = {}  # les fiches de l'essai de Claude (rien n'est écrit)
_RECHERCHE = {}  # la recherche demandée, vérifiée une fois : au démarrage, le module répond parfois à côté
ASSEZ = 12  # moins de modèles que cela : la recherche repart avec un mot de moins (une rangée en montre 14)
VISIBLES = {"MESH", "CURVE", "FONT", "SURFACE", "META"}


def brancher(outils):
    P.update(outils)


# ------------------------------------------------------------------------------------------------------ le module officiel

def nom_du_module():
    return next((a for a in bpy.context.preferences.addons.keys() if a.split(".")[-1] == "blenderkit" and a in sys.modules), None)


def partie(nom):
    return importlib.import_module(f"{nom_du_module()}.{nom}")


def reglages():
    return bpy.context.preferences.addons[nom_du_module()].preferences


def etat_du_module():
    """("pret" ou la raison, le message pour NT)."""
    if nom_du_module() is None:
        return "absent", "BlenderKit n'est pas dans ce Blender"
    if not bpy.app.online_access:
        return "hors_ligne", "Internet est refusé à Blender"
    if not partie("global_vars").CLIENT_ACCESSIBLE:
        return "attente", "BlenderKit démarre (ou pas d'internet)"
    if not reglages().api_key:
        return "deconnecte", "BlenderKit n'est pas connecté"
    return "pret", ""


def pas_de_statistiques():
    if reglages().send_usage_data:
        reglages().send_usage_data = False
        P["noter"]("BlenderKit : envoi de statistiques remis à « non »")


# ------------------------------------------------------------------------------------------------- les fiches du logement

def racine_des_fichiers():
    return P["RESERVE"].parents[1]  # le dossier « atelya » du PC : les chemins des fiches en partent


def fichier_des_fiches():
    return Path(P["ATELIER"]["poses"]).with_name("meubles-blendkit.json") if P["ATELIER"].get("poses") else None


def fiches():
    f = fichier_des_fiches()
    lues = json.loads(f.read_text(encoding="utf-8")) if f is not None and f.is_file() else {}
    return {**lues, **_ESSAI}


def garder(fiche):
    if P["CAPTURE"] is not None or P["ESSAI"] is not None:
        _ESSAI[fiche["id"]] = fiche
        return
    toutes = fiches()
    toutes[fiche["id"]] = fiche
    fichier_des_fiches().write_text(json.dumps(toutes, ensure_ascii=False, indent=1), encoding="utf-8")


def fiche_de(ident):
    """La fiche que lisent `modele` et « Modifier », ou None."""
    f = fiches().get(ident)
    if f is None:
        return None
    chemin = Path(f["fichier"])
    return {**{k: f.get(k) for k in ("id", "nom", "nom_du_fichier", "taille", "largeur_voulue", "redresser", "sorte")},
            "fichier": str(chemin if chemin.is_absolute() else racine_des_fichiers() / chemin)}


def chemin_court(chemin):
    try:
        return Path(chemin).resolve().relative_to(racine_des_fichiers().resolve()).as_posix()
    except ValueError:
        return str(chemin)


def noter_la_taille(fiche, taille):
    fiche["taille"] = [round(float(taille.x), 3), round(float(taille.z), 3), round(float(taille.y), 3)]


# ------------------------------------------------------------------------------------------------- lire un modèle (.blend)

def importer(fiche):
    """Le modèle de son fichier .blend, dans la collection active, tourné comme il faut. Les matières prennent un nom qui ne
    change pas d'une ouverture à l'autre (« Modifier » les retrouve par leur nom, et « Material.001 » est à tout le monde)."""
    with bpy.data.libraries.load(str(fiche["fichier"]), link=False) as (dedans, voulu):
        nom = collection_a_prendre(list(dedans.collections), fiche.get("nom_du_fichier") or fiche.get("nom"))
        if nom is None:
            raise ValueError("aucun modèle dans ce fichier")
        noms = list(dedans.materials)
        voulu.collections, voulu.materials = [nom], list(noms)
    matieres = list(voulu.materials)
    for m, n in zip(matieres, noms):
        if m is not None:
            m.name = f"{fiche['id'][:11]} {n}"
    coll, cible = voulu.collections[0], bpy.context.view_layer.active_layer_collection.collection
    caches = {o for c in coll.children_recursive if c.hide_render or c.hide_viewport for o in c.all_objects}
    objets = list(coll.all_objects)
    semes = set()  # les brins d'un tapis, les feuilles d'une plante : semés par d'autres objets, jamais montrés pour eux-mêmes
    for o in objets:
        for s in getattr(o, "particle_systems", []):
            r = s.settings
            if r.render_type == "OBJECT" and r.instance_object:
                semes.add(r.instance_object)
            elif r.render_type == "COLLECTION" and r.instance_collection:
                semes |= set(r.instance_collection.all_objects)
    gardes = [o for o in objets if o.type not in ("LIGHT", "CAMERA", "SPEAKER", "LIGHT_PROBE") and o not in semes]
    for o in gardes:
        cible.objects.link(o)
        if "asset_data" in o:
            del o["asset_data"]
        if o.animation_data is not None:
            o.animation_data.action = None
        if o.hide_render or o in caches:
            o.hide_viewport = o.hide_render = True
    bpy.context.view_layer.update()
    for o in gardes:  # un parent laissé de côté : l'enfant garde sa place sans lui
        if o.parent is not None and o.parent not in gardes:
            place = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = place
    for c in [*coll.children_recursive, coll]:
        bpy.data.collections.remove(c)
    for m in matieres:
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    tourner_le_modele(gardes, fiche.get("redresser") or [0, 0])
    if not any(o.type in VISIBLES and not o.hide_viewport for o in gardes):
        raise ValueError("ce fichier ne contient aucune forme visible")
    return gardes


def tourner_le_modele(objets, degres):
    if not any(degres):
        return
    r = Matrix.Rotation(math.radians(degres[1]), 4, "Y") @ Matrix.Rotation(math.radians(degres[0]), 4, "X")
    for o in objets:
        if o.parent is None:
            o.matrix_world = r @ o.matrix_world
    bpy.context.view_layer.update()


def points(objets):
    """Les vrais points des formes visibles (la boîte que Blender garde en mémoire est parfois fausse) : 20 000 par forme au plus,
    et toujours ses points extrêmes."""
    vue, sortie = bpy.context.evaluated_depsgraph_get(), []
    for o in objets:
        if o.type not in VISIBLES or o.hide_viewport:
            continue
        e = o.evaluated_get(vue)
        try:
            m = e.to_mesh()
        except RuntimeError:
            continue
        if m is not None and len(m.vertices):
            co = np.empty(len(m.vertices) * 3, np.float32)
            m.vertices.foreach_get("co", co)
            mw = np.array(e.matrix_world, np.float64)
            co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            quels = {*range(0, len(co), max(1, len(co) // 20000)), *map(int, co.argmin(0)), *map(int, co.argmax(0))}
            sortie += [Vector(co[i]) for i in quels]
        e.to_mesh_clear()
    return sortie


def oublier(ident):
    """Le modèle lu est jeté (il sera relu du fichier) : après un redressement ou une nouvelle taille."""
    nom, _t = P["_MODELES"].pop(ident, (None, None))
    coll = bpy.data.collections.get(nom or "")
    if coll is not None:
        effacer(list(coll.all_objects), [coll])


def effacer(objets, collections):
    """Retire des objets et ce qui ne sert plus qu'à eux (formes, matières, images) : rien d'autre."""
    formes = {o.data for o in objets if o.data is not None}
    matieres = {s.material for o in objets for s in getattr(o, "material_slots", []) if s.material is not None}
    for o in objets:
        bpy.data.objects.remove(o, do_unlink=True)
    for c in collections:
        bpy.data.collections.remove(c)
    bpy.data.batch_remove([d for d in formes if d.users == 0])
    matieres = [m for m in matieres if m.users == 0]
    images = {n.image for m in matieres if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None}
    bpy.data.batch_remove(matieres)
    bpy.data.batch_remove([i for i in images if i.users == 0])


# ------------------------------------------------------------------------------------------------------------ l'adoption

def arrives():
    """Les objets que le module vient de mettre dans la scène."""
    def lie(o):
        c = o.instance_collection
        return c is not None and c.library is not None and c.library.get("asset_data")
    tous = [o for o in bpy.context.scene.objects if o.get("asset_data") or lie(o)]
    # (un modèle contient parfois la fiche d'un AUTRE modèle, dont son auteur s'est servi : celui que NT a cliqué est celui qui
    # a son fichier sur le disque ; vu le 21/12/2026 sur « Wooden Ceiling Lamp »)
    return sorted(tous, key=lambda o: fichier_de(donnees_de(o)) is None)


def donnees_de(o):
    d = o.get("asset_data") or o.instance_collection.library["asset_data"]
    return d.to_dict() if hasattr(d, "to_dict") else dict(d)


def ce_que_le_module_a_pose(o):
    """Tous les objets arrivés avec `o`, et leurs collections."""
    c = next((c for c in bpy.data.collections if c.get("is_blenderkit_asset") and o.name in c.all_objects), None)
    if c is not None:
        return list(c.all_objects), [*c.children_recursive, c]
    return [o, *o.children_recursive], []


def fichier_de(donnees):
    """Le fichier téléchargé, dans l'unique dossier de rangement du module."""
    for f in donnees.get("files") or []:
        if f.get("file_name") and Path(f["file_name"]).is_file():
            return Path(f["file_name"])
    dossiers = (Path(reglages().global_dir) / "models").glob(f"*_{donnees.get('id')}")
    return max((f for d in dossiers for f in d.glob("*.blend")), key=lambda f: f.stat().st_mtime, default=None)


def dire(texte):
    bpy.context.window_manager["atelya_blendkit_message"] = texte


def adopter(o):
    donnees = donnees_de(o)
    fichier = fichier_de(donnees)
    objets, collections = ce_que_le_module_a_pose(o)
    deja = o.session_uid in _ADOPTES
    _ADOPTES.add(o.session_uid)
    effacer(objets, collections)
    if deja:
        return None
    cle = _POUR.pop(donnees.get("id"), None) or bpy.context.window_manager.get("atelya_objet") or ""
    if donnees.get("assetType") != "model" or fichier is None:
        dire("Ce n'est pas un meuble : rien n'a été posé" if fichier is not None else "Fichier du meuble introuvable : recliquez-le")
        return None
    return adopter_le_fichier(donnees, fichier, cle)


def objet_de(cle):
    nom, _, numero = cle.partition("|")
    return nom, next((x for x in P["objets_des_photos"]().get(nom, []) if str(x.get("numero")) == numero), None)


def adopter_le_fichier(donnees, fichier, cle):
    """Le modèle téléchargé devient le meuble choisi, à la place de l'objet `cle` (« photo-07|2 ») de la photo, ou au milieu de la
    pièce si aucun meuble de la photo n'est choisi."""
    wm = bpy.context.window_manager
    nom, objet = objet_de(cle)
    if objet is None and cle == "":  # le meuble de la recherche encore ouverte, si NT a enlevé celui qu'il y avait mis
        nom, objet = place_libre_de_la_recherche()
        cle = _RECHERCHE["cle"] if objet else ""
    cherche = wm.blenderkitUI.search_keywords if nom_du_module() is not None else ""
    a_la_main = sorte_des_mots(en_anglais(cherche)) or (wm.atelya_sorte if not cherche else None) or "mes_meubles"
    sorte = (objet.get("categorie") or objet.get("sorte") or "mes_meubles") if objet else a_la_main
    maintenant = time.strftime("%Y-%m-%d %H:%M")
    fiche = fiche_du_logement(donnees, chemin_court(fichier), sorte, maintenant)
    ancienne = fiches().get(fiche["id"])
    if ancienne is not None:  # déjà servi ici : son sens et sa taille corrigés restent
        fiche = {**ancienne, "fichier": fiche["fichier"], "version": fiche["version"]}
    else:
        mettre_debout(fiche, sorte, objet)
    noter_la_taille(fiche, P["modele"]({**fiche, "fichier": str(fichier)})[1])
    fiche["remplace"].append({"objet_photo": cle if objet else None, "dit": (objet or {}).get("dit") or sorte, "date": maintenant})
    garder(fiche)
    lue, enleves = fiche_de(fiche["id"]), []
    if objet is not None:
        cles = P["cles_de"](nom, objet)
        anciens = [m for m in P["meubles"]() if m.get("objet_photo") in cles]
        racine = poser_a_sa_place(nom, objet, lue, sorte)
        if anciens:  # NT avait déjà choisi (et peut-être ajusté) cette place : elle ne bouge pas
            reprendre_la_place(racine, anciens[-1])
        for m in anciens:
            enleves.append(m.name)
            P["noter"]("remplacé par un meuble BlenderKit", m)
            bpy.data.objects.remove(m, do_unlink=True)
    else:
        racine = poser_devant_la_vue(sorte, lue)
        haut = float(P["ATELIER"].get("hauteur_sous_plafond") or 2.5) - float(racine["hauteur"])
        if sorte == "suspension":  # au plafond ; au mur, le milieu à hauteur des yeux (la hauteur ne se glisse pas à la souris)
            racine.location.z += max(0.0, haut)
        elif sorte in AU_MUR + ("television",):
            racine.location.z += max(0.0, min(haut, 1.45 - float(racine["hauteur"]) / 2))
    racine.name = f"{fiche['nom'][:40]} {len(P['meubles']())}"
    P["noter"](f"meuble BlenderKit posé : {fiche['nom']} (de {fiche['auteur']})", racine)
    dire(f"Posé : {fiche['nom'][:34]}" + (f", à la place de « {enleves[0]} »" if enleves else ""))
    return racine


def place_libre_de_la_recherche():
    """(photo, objet) de la dernière recherche si plus aucun meuble n'est posé pour lui. S'il y en a un, NT en ajoute un autre
    (une deuxième chaise) : il ne remplace rien."""
    if nom_du_module() is None or bpy.context.window_manager.blenderkitUI.search_keywords != _RECHERCHE.get("mots"):
        return None, None
    nom, objet = objet_de(_RECHERCHE.get("cle") or "")
    if objet is None or any(m.get("objet_photo") in P["cles_de"](nom, objet) for m in P["meubles"]()):
        return None, None
    return nom, objet


def poser_devant_la_vue(sorte, fiche):
    """Sans meuble de la photo : au sol, devant ce que NT regarde ; sinon au milieu de la pièce choisie. NT le place lui-même."""
    choisie = P["piece_par_id"](bpy.context.window_manager.atelya_piece)
    sol = float((choisie or {}).get("niveau", 0.0))
    a, places = next((a for f in bpy.context.window_manager.windows for a in f.screen.areas if a.type == "VIEW_3D"), None), []
    if a is not None:
        r3d, cam = a.spaces.active.region_3d, bpy.context.scene.camera
        vue = cam.matrix_world if r3d.view_perspective == "CAMERA" and cam is not None else r3d.view_matrix.inverted()
        depart, d = vue.translation, -vue.col[2].to_3d().normalized()
        plat = Vector((d.x, d.y, 0.0))
        loin = (sol - depart.z) / d.z * plat.length if d.z < -0.05 else 2.5  # (jusqu'où le milieu de la vue touche le sol)
        if depart.z < sol + 2.6:  # (d'en haut, sans plafond : juste là où l'on regarde)
            loin = min(loin, 2.5)
        if plat.length > 1e-6:
            devant = plat.normalized()
            cote, milieu = Vector((devant.y, -devant.x, 0.0)), depart + devant * loin
            places = [milieu + devant * (0.25 * i) + cote * (0.25 * k) for i in range(-6, 7) for k in range(-6, 7)]
            places = sorted((p for p in places if P["piece_de"](p.x, p.y) is not None), key=lambda p: (p - milieu).length)
    if not places:
        return P["poser"](sorte, fiche, choisie, geste=False)
    racine = P["poser"](sorte, fiche, P["piece_de"](places[0].x, places[0].y), places[0].x, places[0].y, geste=False)
    for p in places:  # la première place libre ; s'il n'y en a pas, au milieu de la vue
        racine.location.x, racine.location.y = p.x, p.y
        if P["piece_de"](p.x, p.y) is P["piece_de"](places[0].x, places[0].y) and P["touche_un_meuble"](racine) is None \
                and not P["dans_un_mur"](racine):
            return racine
    racine.location.x, racine.location.y = places[0].x, places[0].y
    return racine


def mettre_debout(fiche, sorte, objet):
    """À la première arrivée : remis debout et à une taille de meuble, si besoin (écrit dans la fiche)."""
    def lire():
        return P["modele"]({**fiche, "fichier": str(f if f.is_absolute() else racine_des_fichiers() / f)})
    f = Path(fiche["fichier"])
    coll, taille = lire()
    tour = debout(sorte, taille)
    if sorte == "suspension" and tete_en_bas([(math.hypot(p.x, p.y), p.z) for p in points_de_la_collection(coll)]):
        tour = 180
    if tour:
        fiche["redresser"] = [tour, 0]
        oublier(fiche["id"])
        coll, taille = lire()
    attendue = float(objet["suggestions"][0]["taille"][0]) if objet and objet.get("suggestions") else None
    largeur = largeur_corrigee(sorte, taille, attendue)
    if largeur:
        fiche["largeur_voulue"] = round(largeur, 4)
        oublier(fiche["id"])
        lire()


def points_de_la_collection(coll):
    """Les points d'un modèle rangé hors de la scène : on l'y remet le temps de le mesurer."""
    s = bpy.context.scene
    s.collection.children.link(coll)
    bpy.context.view_layer.update()
    pts = points(list(coll.all_objects))
    s.collection.children.unlink(coll)
    return pts


# ----------------------------------------------------------------------------------------------- la place du vrai meuble

def poser_a_sa_place(nom, objet, fiche, sorte):
    """Comme un modèle du catalogue, et en plus : le miroir va au mur, la lampe sur le meuble de dessous, le tapis à la taille du vrai."""
    racine, _vue = P["poser_d_apres_la_photo"](nom, objet, fiche)
    if sorte in SUR_UN_MEUBLE and sur_le_meuble(racine, nom, objet):
        return racine
    if sorte in AU_MUR + ("television",):
        accrocher(racine, nom, objet)
    if sorte == "tapis":
        taille_du_tapis(racine, nom, objet)
    elif sorte not in AU_MUR + ("television", "suspension") + tuple(P["CONTRE_LE_MUR"]):
        # (pas un meuble contre un mur : son dos au mur est plus sûr ; un lit se retournait, 21/12/2026)
        sens_d_apres_le_contour(racine, nom, objet)
    return racine


def surface(coll, combien=6000):
    """Des points répartis sur toute la peau d'un modèle rangé hors de la scène (ses sommets seuls laisseraient de grands trous)."""
    s, vue, tri = bpy.context.scene, None, []
    s.collection.children.link(coll)
    bpy.context.view_layer.update()
    vue = bpy.context.evaluated_depsgraph_get()
    for o in coll.all_objects:
        if o.type not in VISIBLES or o.hide_viewport:
            continue
        e = o.evaluated_get(vue)
        try:
            m = e.to_mesh()
        except RuntimeError:
            continue
        if m is not None and len(m.vertices):
            m.calc_loop_triangles()
            co, qui = np.empty(len(m.vertices) * 3, np.float32), np.empty(len(m.loop_triangles) * 3, np.int32)
            m.vertices.foreach_get("co", co)
            m.loop_triangles.foreach_get("vertices", qui)
            mw = np.array(e.matrix_world, np.float64)
            if len(qui):
                tri.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[qui.reshape(-1, 3)])
        e.to_mesh_clear()
    s.collection.children.unlink(coll)
    if not tri:
        return np.zeros((0, 3))
    tri, hasard = np.concatenate(tri), np.random.default_rng(1)
    aires = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    if aires.sum() <= 0:
        return np.zeros((0, 3))
    choisis = tri[hasard.choice(len(tri), combien, p=aires / aires.sum())]
    a, b = np.sqrt(hasard.random(combien))[:, None], hasard.random(combien)[:, None]
    return (1 - a) * choisis[:, 0] + a * (1 - b) * choisis[:, 1] + a * b * choisis[:, 2]


def sens_d_apres_le_contour(racine, nom, objet):
    """Tourne (et glisse un peu) le meuble pour que sa silhouette couvre au mieux le contour du vrai sur la photo. Ce qu'un autre
    meuble cache ne compte pas. Rien ne bouge si le gain n'est pas net."""
    from contours_a_l_ecran import contours_de
    tous = contours_de(nom)
    mien = next((c for c in tous if c.get("numero") == objet.get("numero") and c.get("etat") != "rectangle"), None)
    if mien is None or racine.instance_collection is None:
        return
    pts = surface(racine.instance_collection)
    if not len(pts):
        return
    cam, _i = P["camera_photo"](nom)
    w, h = P["ATELIER"]["photos"][nom]["camera"]["format"]
    b = [float(v) for v in objet["boite"]]
    mx, my = 0.6 * (b[2] - b[0]), 0.6 * (b[3] - b[1])
    x0, y0, x1, y1 = max(0, b[0] - mx), max(0, b[1] - my), min(w, b[2] + mx), min(h, b[3] + my)
    cote = max(x1 - x0, y1 - y0) / 64
    nx, ny = int((x1 - x0) / cote) + 1, int((y1 - y0) / cote) + 1
    cadre = (x0, y0, cote, nx, ny)
    vrai = dessin(mien["lignes"], cadre)
    cache = np.zeros_like(vrai)
    for c in tous:
        if c is not mien and c.get("etat") != "rectangle":
            cache |= dessin(c["lignes"], cadre)
    compte = vrai | ~cache
    m = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=int(w), y=int(h)) @ cam.matrix_world.inverted())
    depart, a0, essais = tuple(racine.location), racine.rotation_euler.z, []
    glisse = [k * 0.1 for k in range(-4, 5)]
    for k in range(8):
        a = a0 + k * 2 * math.pi / 8
        c, s = math.cos(a), math.sin(a)
        tourne = pts @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        for dx in glisse:
            for dy in glisse:
                q = np.c_[tourne + (depart[0] + dx, depart[1] + dy, depart[2]), np.ones(len(pts))] @ m.T
                q = q[q[:, 3] > 0.05]
                u = ((q[:, 0] / q[:, 3] + 1) / 2 * w - x0) / cote
                v = ((1 - q[:, 1] / q[:, 3]) / 2 * h - y0) / cote
                dehors = 1 - (((u >= 0) & (u < nx) & (v >= 0) & (v < ny)) | (u * cote + x0 < 0) | (u * cote + x0 > w)
                              | (v * cote + y0 < 0) | (v * cote + y0 > h)).mean() if len(u) else 1.0
                ok = (u >= 0) & (u < nx) & (v >= 0) & (v < ny)
                sien = np.zeros((ny, nx), bool)
                sien[v[ok].astype(int), u[ok].astype(int)] = True
                note = (sien & vrai).sum() / max(1, ((sien | vrai) & compte).sum()) - 0.5 * dehors
                essais.append((float(note) - 0.02 * math.hypot(dx, dy), k, dx, dy, a))
    sur_place = max(e for e in essais if e[1] == 0)
    for e in sorted(essais, reverse=True)[:200]:
        if e[1] and e[0] < sur_place[0] + 0.02:  # (à égalité, on garde le sens trouvé d'abord)
            continue
        racine.location, racine.rotation_euler.z = (depart[0] + e[2], depart[1] + e[3], depart[2]), e[4]
        if P["piece_de"](racine.location.x, racine.location.y) is not None and not P["dans_un_mur"](racine):
            racine.rotation_euler.z = math.remainder(e[4], 2 * math.pi)
            racine["recouvrement_contour"] = round(e[0], 2)
            return
    racine.location, racine.rotation_euler.z = depart, a0


def dessin(lignes, cadre):
    """Le contour rempli, en petits carreaux."""
    x0, y0, cote, nx, ny = cadre
    gx, gy = np.meshgrid(x0 + (np.arange(nx) + 0.5) * cote, y0 + (np.arange(ny) + 0.5) * cote)
    plein = np.zeros((ny, nx), bool)
    for ligne in lignes:
        p, dans = np.array(ligne, float), np.zeros((ny, nx), bool)
        for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
            if ay != by:
                dans ^= ((ay > gy) != (by > gy)) & (gx < (bx - ax) * (gy - ay) / (by - ay) + ax)
        plein |= dans
    return plein


def reprendre_la_place(racine, ancien):
    """La place et le sens du meuble remplacé ; un meuble de mur garde son dos au même endroit, une suspension son plafond."""
    a = ancien.rotation_euler.z
    recul = (float(racine["profondeur"]) - float(ancien["profondeur"])) / 2 if racine["sorte"] in P["CONTRE_LE_MUR"] + AU_MUR else 0.0
    haut = float(ancien["hauteur"]) - float(racine["hauteur"]) if racine["sorte"] == "suspension" else 0.0
    # l'avant d'un modèle regarde -y : on avance le nouveau de la moitié de ce qu'il a de profondeur en plus
    racine.location = (ancien.location.x + math.sin(a) * recul, ancien.location.y - math.cos(a) * recul, ancien.location.z + haut)
    racine.rotation_euler.z = a


def premier_touche(nom, u, v, caches):
    """Ce que touche le rayon de l'appareil par le point (u, v) de la photo, certains meubles ignorés : (lieu, normale) ou None."""
    depart, d = P["rayon_de_la_photo"](nom, u, v)
    for m in caches:
        m.hide_viewport = True
    bpy.context.view_layer.update()
    ok, lieu, normale, _i, _o, _m = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), depart, d, distance=15.0)
    for m in caches:
        m.hide_viewport = False
    bpy.context.view_layer.update()
    return (lieu, normale, d) if ok else None


def sur_le_meuble(racine, nom, objet):
    """Le regard qui passe par le bas du vrai objet arrive-t-il sur le dessus d'un meuble posé, ou tout près ? Il est mis dessus.
    (Le premier meuble touché ne suffit pas : une tête de lit passe devant le chevet.)"""
    b = objet["boite"]
    depart, d = P["rayon_de_la_photo"](nom, (b[0] + b[2]) / 2, b[3] - 0.04 * (b[3] - b[1]))
    pres = 0.06 if racine.get("sorte") == "television" else 0.30  # (une télévision au mur ne descend pas sur le meuble d'en dessous)
    trouves = []
    for m in P["meubles"]():
        haut = float(m.get("hauteur", 0))
        if m is racine or haut < 0.2 or m.get("sorte") in PAS_UN_SUPPORT:
            continue
        c, s, l, pr = math.cos(m.rotation_euler.z), math.sin(m.rotation_euler.z), float(m["largeur"]) / 2, float(m["profondeur"]) / 2
        for i in range(-6, 7):  # l'écart entre le regard et chaque point du dessus (de biais, il vaut bien mieux que l'écart au sol)
            for k in range(-6, 7):
                x, y = l * i / 6, pr * k / 6
                v = Vector((m.location.x + x * c - y * s, m.location.y + x * s + y * c, m.location.z + haut)) - depart
                if v.dot(d) > 0.2:
                    trouves.append((round((v - d * v.dot(d)).length, 3), v.length, m.name, x, y))
    trouves = [q for q in trouves if q[0] <= pres]
    if not trouves:
        return False
    _e, _d, qui, x, y = min(trouves)
    m = bpy.data.objects[qui]
    r, l, pr = m.rotation_euler.z, float(m["largeur"]) / 2, float(m["profondeur"]) / 2
    # tout l'objet tient sur le dessus (au milieu s'il est plus grand que lui)
    lx, ly = max(0.0, l - float(racine["largeur"]) / 2), max(0.0, pr - float(racine["profondeur"]) / 2)
    x, y = max(-lx, min(lx, x)), max(-ly, min(ly, y))
    racine.location = (m.location.x + x * math.cos(r) - y * math.sin(r), m.location.y + x * math.sin(r) + y * math.cos(r),
                       m.location.z + float(m["hauteur"]))
    if racine.get("sorte") == "television":
        racine.rotation_euler.z = r
    return True


def accrocher(racine, nom, objet):
    """Dos au mur que montre la photo derrière lui, à sa hauteur."""
    b = objet["boite"]
    touche = premier_touche(nom, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, P["meubles"]())
    if touche is None or abs(touche[1].z) > 0.5:
        return False
    lieu, n, d = touche
    n = Vector((n.x, n.y, 0.0)).normalized()
    if n.dot(d) > 0:
        n = -n
    recul = float(racine["profondeur"]) / 2 + 0.01
    racine.location = (lieu.x + n.x * recul, lieu.y + n.y * recul, max(0.0, lieu.z - float(racine["hauteur"]) / 2))
    racine.rotation_euler.z = math.atan2(n.x, -n.y)
    return True


def taille_du_tapis(racine, nom, objet):
    """Un tapis de 3 × 2 m là où le vrai fait 1,50 m : la taille (15 à 150 %), le sens et la place dont le dessin couvre le mieux
    celui de la photo, sans sortir de la pièce. Gardée comme une taille choisie dans « Modifier »."""
    cam, _i = P["camera_photo"](nom)
    w, h = P["ATELIER"]["photos"][nom]["camera"]["format"]
    lue = [float(v) for v in objet["boite"]]
    base = [float(racine[k]) for k in ("largeur", "profondeur", "hauteur")]
    depart, d = P["rayon_de_la_photo"](nom, (lue[0] + lue[2]) / 2, (lue[1] + lue[3]) / 2)
    au_sol = P["au_plan"](depart, d, racine.location.z)
    if au_sol is None:
        return
    avant = (tuple(racine.location), racine.rotation_euler.z)
    pas, meilleur = Vector((d.x, d.y, 0)).normalized() * 0.1, None
    for e in [k * 0.05 for k in range(3, 31)]:
        for quart in (0, 1):
            racine["largeur"], racine["profondeur"] = base[0] * e, base[1] * e
            racine.rotation_euler.z = avant[1] + quart * math.pi / 2
            for k in range(-6, 7):  # (le milieu de son rectangle n'est pas tout à fait son milieu : on glisse un peu)
                racine.location = (au_sol.x + pas.x * k, au_sol.y + pas.y * k, avant[0][2])
                if P["dans_un_mur"](racine):
                    continue
                vue = P["boite_vue"](cam, w, h, *racine.location, racine.rotation_euler.z, base[0] * e, base[1] * e, base[2])
                note = P["recouvrement"](vue, lue) if vue else 0.0
                if meilleur is None or note > meilleur[0] + 1e-6:
                    meilleur = (note, e, tuple(racine.location), racine.rotation_euler.z)
    racine["largeur"], racine["profondeur"] = base[:2]
    racine.location, racine.rotation_euler.z = avant
    if meilleur is None or meilleur[0] < 0.25:
        return
    _n, e, racine.location, racine.rotation_euler.z = meilleur
    if abs(e - 1) > 0.04:
        P["modifier"].appliquer(racine, {"taille": [round(base[0] * e, 3), round(base[1] * e, 3), round(base[2], 3)]})


# ------------------------------------------------------------------------------------------------------- chaque seconde

def en_route():
    """Ce que le module télécharge : [(nom, avancement en %)]."""
    if nom_du_module() is None:
        return []
    return [(t["asset_data"].get("displayName") or t["asset_data"].get("name"), float(t.get("progress") or 0))
            for t in partie("download").download_tasks.values() if t.get("asset_data")]


def fermer_la_recherche():
    if nom_du_module() is not None and bpy.context.window_manager.blenderkitUI.assetbar_on:
        bpy.context.window_manager.blenderkitUI.turn_off = True


def surveiller():
    """Appelé chaque seconde par panneau.py. Une erreur ici ne doit jamais arrêter l'atelier : elle est dite et écrite."""
    try:
        if nom_du_module() is None:
            return
        pas_de_statistiques()
        accorder_la_case()
        if P["modifier"].actif():  # (le logement n'est pas à l'écran : un meuble arrivé maintenant attend la fin)
            fermer_la_recherche()
            return
        for t in list(partie("download").download_tasks.values()):
            if t.get("asset_data"):
                _POUR.setdefault(t["asset_data"].get("id"), bpy.context.window_manager.get("atelya_objet") or "")
        verifier_la_recherche()
        for o in arrives()[:1]:
            poser_l_arrive(o)
        if en_route():
            redessiner()
    except Exception as e:
        traceback.print_exc()
        dire(f"BlenderKit : {type(e).__name__}, {str(e)[:60]}")


def redessiner():
    for f in bpy.context.window_manager.windows:
        for a in f.screen.areas:
            a.tag_redraw()


def poser_l_arrive(o):
    f = bpy.context.window_manager.windows[0]
    a = next(a for a in f.screen.areas if a.type == "VIEW_3D")
    with bpy.context.temp_override(window=f, area=a, region=next(r for r in a.regions if r.type == "WINDOW")):
        try:
            racine = adopter(o)
        except Exception as e:  # un fichier que l'atelier ne sait pas lire : rien n'est posé, NT le sait
            traceback.print_exc()
            dire(f"Ce modèle n'a pas pu être posé ({str(e)[:50]})")
            P["noter"](f"meuble BlenderKit refusé : {type(e).__name__} {e}")
            racine = None
        if racine is not None:
            P["enregistrer_tout_seul"]()
            bpy.ops.ed.undo_push(message="Meuble BlenderKit posé")
    redessiner()


# --------------------------------------------------------------------------------------------------------- la recherche

def cle_de_la_case():
    """Le meuble dont parle la case : le même sur toutes ses photos, ou "" si aucun n'est choisi."""
    nom, objet = P["objet_choisi"]()
    return min(P["cles_de"](nom, objet)) if objet is not None else ""


def mots_proposes():
    """Les mots de l'atelier, en français, pour le meuble choisi sur la photo (lu sur toutes ses vues) ; rien si aucun n'est choisi."""
    nom, objet = P["objet_choisi"]()
    if objet is None:
        return ""
    return phrase(*precisions(objet.get("categorie") or "mes_meubles", [o for _n, o in P["vues_de"](nom, objet)]))


def fichier_des_mots():
    f = fichier_des_fiches()
    return f.with_name("mots-blendkit.json") if f is not None and P["CAPTURE"] is None and P["ESSAI"] is None else None


def mots_gardes():
    f = fichier_des_mots()
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f is not None and f.is_file() else {}
    except ValueError:
        return {}


def garder_les_mots(cle, mots):
    """Les derniers mots de NT pour ce meuble ; ceux de l'atelier ne se gardent pas."""
    f, tous = fichier_des_mots(), mots_gardes()
    avant = tous.pop(cle, None)
    if mots and mots != mots_proposes():
        tous[cle] = mots
    if f is not None and tous.get(cle) != avant:
        f.write_text(json.dumps(tous, ensure_ascii=False, indent=1), encoding="utf-8")


def ecrire_la_case(mots):
    _CHAMP["nous"] = True
    try:
        bpy.context.window_manager.atelya_mots = mots
    finally:
        _CHAMP["nous"] = False


def accorder_la_case():
    """Un autre meuble est choisi : la case montre ses mots (ceux que NT avait écrits pour lui, sinon ceux de l'atelier)."""
    cle = cle_de_la_case()
    if cle != _CHAMP["pour"]:
        _CHAMP["pour"] = cle
        ecrire_la_case((mots_gardes().get(cle) if cle else None) or mots_proposes())
        redessiner()


def case_changee(_self, _context):
    """NT a validé la case (Entrée) : la recherche part, hors du dessin de l'écran."""
    if _CHAMP["nous"] or P["modifier"].actif():
        return
    accorder = _CHAMP["pour"] != cle_de_la_case()  # (écrit juste après avoir choisi un autre meuble : ses mots à lui restent)
    if accorder:
        _CHAMP["pour"] = cle_de_la_case()
    if bpy.context.window_manager.atelya_mots.strip():
        bpy.app.timers.register(chercher_depuis_la_case, first_interval=0.05)


def chercher_depuis_la_case():
    try:
        f = bpy.context.window_manager.windows[0]
        a = next(a for a in f.screen.areas if a.type == "VIEW_3D")
        with bpy.context.temp_override(window=f, area=a, region=next(r for r in a.regions if r.type == "WINDOW")):
            bpy.ops.atelya.blendkit_chercher()
    except Exception as e:
        traceback.print_exc()
        dire(f"BlenderKit : {type(e).__name__}, {str(e)[:60]}")


def plusieurs_rangees():
    """La barre du module s'ouvre sur une seule rangée de 14 images, et ce que NT cherche est souvent plus loin (« douche » montre
    d'abord des pommeaux) : trois rangées, une fois par ouverture de l'atelier. NT peut la replier (▲), elle reste repliée."""
    if _RECHERCHE.get("rangees"):
        return
    _RECHERCHE["rangees"] = True
    r = reglages()
    if hasattr(r, "assetbar_expanded"):
        r.maximized_assetbar_rows, r.assetbar_expanded = 3, True


def lancer_la_recherche(mots, partout=False):
    """La recherche du module, dans le rayon du meuble quand on le connaît (`partout` : sans rayon). Le rayon n'est donné qu'à cette
    recherche : rien ne reste réglé dans la barre du module, où NT peut écrire aussi."""
    plusieurs_rangees()
    ou = None if partout else rayon(mots)
    ui, recherche = bpy.context.window_manager.blenderkitUI, partie("search")
    ui.search_lock = True  # (sinon chaque réglage lance sa propre recherche)
    try:
        ui.asset_type = "MODEL"
        ui.free_only = False
        ui.search_keywords = mots
    finally:
        ui.search_lock = False
    recherche.create_history_step(recherche.get_active_tab())
    demande = None
    if ou is not None:
        demande = recherche.build_query_model(bpy.context.window_manager.blenderkit_models, ui, reglages())
        demande.update(category_subtree=ou, free_first=False, search_order_by="_score")  # (les plus proches des mots d'abord)
    recherche.search(query=demande)
    _RECHERCHE.update(mots=mots, a=time.time(), encore=True, rayon=ou)


def reponse():
    """Combien de modèles la dernière recherche a trouvés, ou None si la réponse n'est pas arrivée."""
    recherche = partie("search")
    pas = recherche.get_active_history_step() or {}
    if pas.get("is_searching") or pas.get("search_failed") or "search_results_orig" not in pas or not recherche.get_search_results() and time.time() - _RECHERCHE["a"] < 5:
        return None
    return int(pas["search_results_orig"].get("count") or 0)


def chercher_avec_moins_de_mots():
    """Trop peu de modèles : la recherche repart d'elle-même sans le mot le moins sûr. Les mots écrits par NT ne sont raccourcis que
    s'ils donnent moins de 3 modèles. Vrai si une nouvelle recherche est partie."""
    if not _RECHERCHE.get("raccourcir") or bpy.context.window_manager.blenderkitUI.search_keywords != _RECHERCHE["mots"]:
        return False
    combien = reponse()
    if combien is None:
        return False
    _RECHERCHE["raccourcir"] = False
    if combien >= (3 if _RECHERCHE["ecrits"] else ASSEZ):
        return False
    court = moins_de_mots(_RECHERCHE["mots"])
    if court is None and not _RECHERCHE.get("rayon"):
        return False
    avant = {k: _RECHERCHE.get(k) for k in ("cle", "cle_case", "ecrits", "demande")}
    lancer_la_recherche(court or _RECHERCHE["mots"], partout=court is None)  # (plus rien à enlever : les mêmes mots, dans tous les rayons)
    _RECHERCHE.update(avant, raccourcir=True)
    if court is None:
        P["noter"](f"recherche BlenderKit élargie à tous les rayons ({combien} modèle(s) avant)")
        return True
    dire(f"Trop peu de modèles. Cherché : {court}")
    P["noter"](f"recherche BlenderKit raccourcie : « {court} » ({combien} modèle(s) avant)")
    return True


def verifier_la_recherche():
    """Trop peu de modèles : moins de mots. Au premier usage, il arrive que rien ne revienne : on redemande une fois."""
    if chercher_avec_moins_de_mots():
        return
    if not _RECHERCHE.get("encore") or time.time() - _RECHERCHE["a"] < 5:
        return
    _RECHERCHE["encore"] = False
    recherche = partie("search")
    if bpy.context.window_manager.blenderkitUI.search_keywords == _RECHERCHE["mots"] and not recherche.get_search_results():
        lancer_la_recherche(_RECHERCHE["mots"], partout=True)
        _RECHERCHE["encore"] = False


class ATELYA_OT_blendkit_chercher(bpy.types.Operator):
    bl_idname = "atelya.blendkit_chercher"
    bl_label = "Chercher dans BlenderKit"
    bl_description = ("Ouvre la recherche de BlenderKit avec les mots de ce meuble. Cliquez un modèle : il est téléchargé, puis posé "
                      "tout seul à la place du vrai")
    depuis_la_liste: bpy.props.BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        etat, message = etat_du_module()
        if etat != "pret":
            self.report({"WARNING"}, message)
            return {"CANCELLED"}
        wm = context.window_manager
        _nom, objet = P["objet_choisi"]()
        if self.depuis_la_liste:
            wm["atelya_objet"], objet = "", None
        accorder_la_case()
        ecrits = wm.atelya_mots.strip()
        if objet is None and not ecrits:  # rien d'écrit : la sorte choisie à la main
            c = wm.atelya_sorte if wm.atelya_sorte != "mes_meubles" else "furniture"
            mots = mots_blendkit(P["mots_de_recherche"]({"categorie": c}), P["MOTS_ANGLAIS"].get(c, ""))
        else:
            mots = en_anglais(ecrits or mots_proposes())
        if objet is not None:
            garder_les_mots(_CHAMP["pour"], ecrits)
        plusieurs_rangees()
        # la barre AVANT la recherche : ouverte pendant qu'on attend la réponse, elle relance la sienne, sans le rayon
        a = context.area if context.area and context.area.type == "VIEW_3D" else P["vue_3d"](context)[0]
        with context.temp_override(area=a, region=next(r for r in a.regions if r.type == "WINDOW")):
            bpy.ops.view3d.blenderkit_asset_bar_widget("INVOKE_REGION_WIN", do_search=False, keep_running=True)
        if (mots, _CHAMP["pour"]) != (_RECHERCHE.get("demande"), _RECHERCHE.get("cle_case")) or time.time() - _RECHERCHE["a"] > 2:
            # (Entrée puis un clic sur le bouton : une seule recherche)
            lancer_la_recherche(mots)
            P["noter"](f"recherche BlenderKit ouverte : « {mots} »" + (f" (écrit : « {ecrits} »)" if ecrits not in ("", mots) else ""))
            _RECHERCHE.update(demande=mots, raccourcir=True, ecrits=bool(ecrits) and ecrits != mots_proposes())
        _RECHERCHE.update(cle=wm.get("atelya_objet") or "", cle_case=_CHAMP["pour"])
        dire("Cliquez un modèle en haut de l'écran")
        return {"FINISHED"}


class ATELYA_OT_blendkit_mots_proposes(bpy.types.Operator):
    bl_idname = "atelya.blendkit_mots_proposes"
    bl_label = "Remettre les mots proposés"
    bl_description = "Remet dans la case les mots que l'atelier propose pour ce meuble (vide si aucun meuble n'est choisi)"

    def execute(self, context):
        _CHAMP["pour"] = cle_de_la_case()
        ecrire_la_case(mots_proposes())
        garder_les_mots(_CHAMP["pour"], "")
        return {"FINISHED"}


class ATELYA_OT_blendkit_fermer(bpy.types.Operator):
    bl_idname = "atelya.blendkit_fermer"
    bl_label = "Fermer la recherche"

    def execute(self, context):
        fermer_la_recherche()
        return {"FINISHED"}


class ATELYA_OT_blendkit_redresser(bpy.types.Operator):
    bl_idname = "atelya.blendkit_redresser"
    bl_label = "Redresser"
    bl_description = "Le modèle est arrivé à l'envers ou couché : remettez-le dans le bon sens (retenu pour ce logement)"
    bl_options = {"REGISTER", "UNDO"}
    degres: bpy.props.IntProperty(default=180)

    def execute(self, context):
        o = P["actif"]()
        fiche = fiches().get(o["modele"]) if o is not None else None
        if fiche is None:
            return {"CANCELLED"}
        redresser(fiche, self.degres)
        P["noter"](f"modèle redressé de {self.degres}°", o)
        return {"FINISHED"}


def redresser(fiche, degres):
    ident = fiche["id"]
    pareils = [m for m in P["meubles"]() if m["modele"] == ident]
    hauts = {m.name: m.location.z + float(m["hauteur"]) for m in pareils}
    r = fiche.get("redresser") or [0, 0]
    fiche["redresser"] = [(r[0] + degres) % 360, r[1]]
    garder(fiche)
    variantes = {m.instance_collection for m in pareils if m.instance_collection and m.instance_collection.name.startswith("Retouche")}
    oublier(ident)
    for c in variantes:
        bpy.data.collections.remove(c)
    noter_la_taille(fiche, P["modele"](fiche_de(ident))[1])
    garder(fiche)
    for m in pareils:
        retouche = P["modifier"].retouche_de(m)
        if degres % 180:  # (les mesures ont changé de sens : une taille choisie avant ne veut plus rien dire)
            retouche.pop("taille", None)
        P["modifier"].appliquer(m, retouche)
        if m.get("sorte") == "suspension":  # elle reste accrochée au plafond
            m.location.z = hauts[m.name] - float(m["hauteur"])


# ------------------------------------------------------------------------------------------------------------- à l'écran

def bouton(b, depuis_la_liste=False):
    """Le bouton de recherche, ou la raison pour laquelle il attend."""
    etat, message = etat_du_module()
    if etat == "absent":
        b.label(text=message, icon="INFO")
        b.label(text="(le reste de l'atelier marche sans)")
        return
    wm = bpy.context.window_manager
    b.label(text="Mots à chercher (français ou anglais) :")
    ligne = b.row(align=True)
    ligne.enabled = etat == "pret"
    ligne.scale_y = 1.2
    ligne.prop(wm, "atelya_mots", text="", placeholder="ex. chaise blanche bois")
    ligne.operator("atelya.blendkit_mots_proposes", text="", icon="LOOP_BACK")
    envoyes = en_anglais(wm.atelya_mots)
    if envoyes and envoyes != wm.atelya_mots.strip():
        b.label(text=f"Envoyé : {envoyes}", icon="FORWARD")
    inconnus = non_traduits(wm.atelya_mots)
    if inconnus:
        b.label(text=f"Mot non traduit : {', '.join(inconnus)}", icon="ERROR")
    ligne = b.row()
    ligne.scale_y = 1.3
    ligne.enabled = etat == "pret"
    ligne.operator("atelya.blendkit_chercher", icon="VIEWZOOM").depuis_la_liste = depuis_la_liste
    if etat != "pret":
        b.label(text=message, icon="INFO")
        if etat == "deconnecte":
            b.operator("wm.blenderkit_login", text="Se connecter (navigateur)", icon="URL")
        else:
            b.label(text="(le reste de l'atelier marche sans)")
        return
    for nom, avance in en_route():
        b.label(text=f"Téléchargement : {nom[:24]} {avance:.0f} %", icon="IMPORT")
    if wm.get("atelya_blendkit_message"):
        b.label(text=wm["atelya_blendkit_message"], icon="INFO")
    if wm.blenderkitUI.assetbar_on:
        b.operator("atelya.blendkit_fermer", icon="X")


def redressement(b, o):
    """Sous « Le meuble choisi », pour un meuble BlenderKit seulement."""
    if o is None or not str(o.get("modele") or "").startswith("bk-"):
        return
    ligne = b.row(align=True)
    ligne.operator("atelya.blendkit_redresser", text="Tête en bas").degres = 180
    ligne.operator("atelya.blendkit_redresser", text="Couché / debout").degres = 90


CLASSES = (ATELYA_OT_blendkit_chercher, ATELYA_OT_blendkit_mots_proposes, ATELYA_OT_blendkit_fermer, ATELYA_OT_blendkit_redresser)


def enregistrer_les_classes():
    bpy.types.WindowManager.atelya_mots = bpy.props.StringProperty(
        name="Mots à chercher", description="Écrivez ce que vous cherchez, en français ou en anglais, puis Entrée", update=case_changee,
        options={"SKIP_SAVE"})
    for c in CLASSES:
        bpy.utils.register_class(c)
