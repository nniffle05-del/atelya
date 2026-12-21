"""LE PANNEAU « ATELYA » DE L'ATELIER DES MEUBLES (chantier 50 ; choix de NT du 18/12/2026 : un panneau dans Blender, par étapes).

Lu par Blender au lancement (raccourci écrit par outils/atelier/preparer.py) ; rien n'est installé dans Blender :

    blender.exe <atelier>\\3d\\maquette.blend --python outils\\atelier\\panneau.py -- <atelier>\\atelier.json [--essai <dossier>]

Ce que fait le panneau (première version, à essayer par NT puis à améliorer d'après ce qui le gêne) :
- l'écran est dépouillé : la vue 3D seule, et le panneau « Atelya » à droite ;
- la BASE (murs, sols, plafonds, fenêtres, portes) est VERROUILLÉE : on ne peut ni la choisir ni la bouger ;
- choisir une pièce (la vue s'y place, vue d'en haut, sans plafond) ; un catalogue EN IMAGES par sorte de meuble ;
- poser un meuble d'un clic (au milieu de la pièce, posé au sol, à sa vraie taille) ; le glisser (il reste au sol) ;
  le tourner ; le coller au mur le plus proche (dos au mur) ; l'enlever ; revenir en arrière ;
- voir la photo du client par-dessus la vue prise du même endroit (réglette de transparence), ou dans une fenêtre à côté ;
- « Enregistrer » et « J'ai fini ».
Les meubles posés sont rangés à part de la base (collection « Meubles posés », une sous-collection par pièce). L'état est écrit
dans meubles-poses.json ; chaque geste (meuble, place, rotation, heure) dans gestes.json : ce sont les leçons d'Atelya.

--essai <dossier> : sans écran, Claude essaie les gestes et écrit des images de contrôle dans <dossier> (rien n'est enregistré
dans les fichiers de NT).

Conventions reprises de moteur/blender/poser_meubles.py : un modèle ABO arrive l'avant tourné vers -y, le bas à z = 0 ; il est
recentré (milieu du pied à l'origine) et posé comme « instance » d'une collection gardée hors de la scène.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vues_du_meuble import MINUTES_PAR_VERSION, est_important, images_de_reference, vues_a_fabriquer  # noqa: E402

import blendkit_a_l_ecran as blendkit  # noqa: E402  (la recherche BlenderKit et ses meubles)
import cloisons  # noqa: E402  (la hauteur d'un objet, et les cloisons ajoutées)
import cuisines  # noqa: E402  (les meubles de cuisine sur mesure)
import contours_a_l_ecran  # noqa: E402  (les contours des meubles sur la photo)
import modifier  # noqa: E402  (le bouton « Modifier »)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ATELIER = json.loads(Path(ARGS[0]).read_text(encoding="utf-8")) if ARGS else {}
CAPTURE = Path(ARGS[ARGS.index("--capture") + 1]).resolve() if "--capture" in ARGS else None
ESSAI = Path(ARGS[ARGS.index("--essai") + 1]).resolve() if "--essai" in ARGS else None
SCENE_DE_TRAVAIL = "2 Jour voilé"
COLLECTION = "Meubles posés"
ECART_AU_MUR = 0.01  # un meuble collé au mur en reste à 1 cm (jamais dedans : règle 22)
LIMITE_TEXTURE = "1024"  # les modèles ABO ont des photos de 4096 points : trop lourd pour la vue de travail
CACHES_EN_VUE_DU_DESSUS = ("Plafonds", "Dalles")

_MODELES = {}  # id ABO → (nom de la collection du modèle, taille) : le NOM, car un Ctrl+Z de Blender refait ou efface les collections
_APERCUS = None
_ITEMS = {}
_DEBUT = time.time()
_DERNIER = {}


# --------------------------------------------------------------------------------------------------- outils sans écran

def pieces():
    return ATELIER.get("pieces") or []


def dedans(x, y, contour):
    c, n = False, len(contour)
    for i in range(n):
        (x1, y1), (x2, y2) = contour[i], contour[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def piece_de(x, y):
    for p in pieces():
        if dedans(x, y, p["contour"]):
            return p
    return None


def piece_par_id(pid):
    return next((p for p in pieces() if p["id"] == pid), None)


def milieu(p):
    """Un point bien à l'intérieur de la pièce (le centre de gravité, sinon le milieu de la plus longue traversée)."""
    xs, ys = [q[0] for q in p["contour"]], [q[1] for q in p["contour"]]
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    if dedans(cx, cy, p["contour"]):
        return cx, cy
    meilleur, long_max = (cx, cy), -1.0
    for k in range(1, 20):
        y = min(ys) + (max(ys) - min(ys)) * k / 20
        coupes = []
        n = len(p["contour"])
        for i in range(n):
            (x1, y1), (x2, y2) = p["contour"][i], p["contour"][(i + 1) % n]
            if (y1 > y) != (y2 > y):
                coupes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        coupes.sort()
        for a, b in zip(coupes[::2], coupes[1::2]):
            if b - a > long_max:
                long_max, meilleur = b - a, ((a + b) / 2, y)
    return meilleur


def collection_des_meubles(scene=None):
    coll = bpy.data.collections.get(COLLECTION)
    if coll is None:
        coll = bpy.data.collections.new(COLLECTION)
    for s in bpy.data.scenes:  # toutes les scènes d'éclairage voient les meubles posés
        if coll.name not in s.collection.children:
            s.collection.children.link(coll)
    return coll


def sous_collection(pid):
    p = piece_par_id(pid)
    nom = f"{COLLECTION} - {p['nom'] if p else 'hors des pièces'}"
    coll = bpy.data.collections.get(nom)
    if coll is None:
        coll = bpy.data.collections.new(nom)
        collection_des_meubles().children.link(coll)
    return coll


def meubles():
    return [o for o in bpy.data.objects if o.get("atelya_meuble") and o.name in bpy.context.scene.objects]


FORMATS = {".glb": "gltf", ".gltf": "gltf", ".fbx": "fbx", ".obj": "obj"}  # ce que Blender 5.2 lit sans rien installer


def importer_un_fichier(chemin, fiche=None):
    ext = Path(chemin).suffix.lower()
    if ext == ".blend":
        blendkit.importer(fiche)
        return
    if FORMATS.get(ext) == "gltf":
        bpy.ops.import_scene.gltf(filepath=str(chemin))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(chemin))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(chemin))
    else:
        raise ValueError(f"format {ext} pas lu par Blender sans installation")


def modele(fiche):
    """Importe un modèle ABO une seule fois, recentré, dans sa collection gardée hors de la scène."""
    if fiche["id"] in _MODELES and _MODELES[fiche["id"]][0] in bpy.data.collections:
        return bpy.data.collections[_MODELES[fiche["id"]][0]], _MODELES[fiche["id"]][1]
    if str(fiche["id"]).startswith("cloison-"):
        coll, taille = cloisons.construire(fiche["id"])
        _MODELES[fiche["id"]] = (coll.name, taille)
        return coll, taille
    if str(fiche["id"]).startswith("cuisine-{"):
        coll, taille = cuisines.construire(fiche["id"])
        _MODELES[fiche["id"]] = (coll.name, taille)
        return coll, taille
    scene = bpy.context.scene
    coll = bpy.data.collections.new("ABO_" + fiche["id"])
    scene.collection.children.link(coll)
    vl = bpy.context.view_layer
    vl.active_layer_collection = vl.layer_collection.children[coll.name]
    avant = set(bpy.data.objects)
    importer_un_fichier(fiche["fichier"], fiche)
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    for o in nouveaux:
        if coll not in o.users_collection:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
    vl.update()
    if str(fiche["fichier"]).lower().endswith(".blend"):
        pts = blendkit.points(nouveaux)
    else:
        pts = [o.matrix_world @ Vector(c) for o in nouveaux if o.type == "MESH" for c in o.bound_box]
    if pts:
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        centre = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
        for o in nouveaux:
            if o.parent is None:
                o.location = o.location - centre
        taille = mx - mn
        if fiche.get("largeur_voulue") and taille.x > 1e-3:  # un meuble fabriqué (sans unité) : mis à la largeur du catalogue
            e = float(fiche["largeur_voulue"]) / taille.x
            for o in nouveaux:
                if o.parent is None:
                    o.location = o.location * e
                    o.scale = o.scale * e
            taille = taille * e
    else:
        taille = Vector((0.5, 0.5, 0.5))
    vl.active_layer_collection = vl.layer_collection
    scene.collection.children.unlink(coll)
    coll.use_fake_user = True
    _MODELES[fiche["id"]] = (coll.name, taille)
    return coll, taille


def fiche_du_modele(ident):
    if str(ident).startswith("cloison-"):
        return "cloison", cloisons.fiche(ident)
    if str(ident).startswith("cuisine-{"):
        return "cuisine", cuisines.fiche(ident)
    if str(ident).startswith("bk-"):
        m = blendkit.fiche_de(ident)
        return (m["sorte"], m) if m is not None else (None, None)
    for sorte, c in (ATELIER.get("catalogue") or {}).items():
        for m in c["modeles"]:
            if m["id"] == ident:
                return sorte, m
    for liste in objets_des_photos().values():  # un modèle venu des suggestions (hors des 40 montrés)
        for o in liste:
            for s in o.get("suggestions") or []:
                if s["id"] == ident:
                    return o.get("categorie"), s
    m = reserve().get(ident)
    if m is not None:
        return m.get("categorie") or "mes_meubles", fiche_de_la_reserve(m)
    for f in fabriques().values():
        if f.get("glb") and fiche_fabriquee(f)["id"] == ident:
            return f.get("categorie"), fiche_fabriquee(f)
    return None, None


# ------------------------------------------- « MES MEUBLES » : la réserve privée des meubles téléchargés à la main (18/12/2026)
# Décision de NT : la recherche poussée se fait À LA MAIN sur 3D Warehouse (le programme n'y va jamais : § 2.6 c de ses
# conditions), puis le meuble reste dans la base de l'atelier pour les logements suivants. Réserve PRIVÉE sur le PC, à part du
# catalogue ABO, jamais sur GitHub ni partagée hors des maquettes livrées ; chaque modèle garde sa trace (nom, auteur, page,
# date, logements où il a servi) et ses mentions telles quelles. Avis d'un juriste conseillé avant la vente (CHANTIERS).
RESERVE = Path(__file__).resolve().parents[2].parent / "atelya" / "bibliotheque" / "mes-meubles"
MOTS_ANGLAIS = {"canape": "sofa", "fauteuil": "armchair", "chaise": "chair", "tabouret_haut": "bar stool", "table_basse": "coffee table",
                "table_d_appoint": "side table", "table": "dining table", "bureau": "desk", "chaise_de_bureau": "office chair",
                "lit": "bed", "table_de_chevet": "nightstand", "commode": "dresser", "rangement": "cabinet",
                "bibliotheque": "bookcase", "meuble_tv": "tv stand", "banc": "bench", "tapis": "rug", "lampadaire": "floor lamp",
                "lampe": "table lamp", "suspension": "pendant light", "miroir": "mirror", "plante": "plant", "television": "tv"}
COULEURS_ANGLAISES = {"bleu": "blue", "blanc": "white", "noir": "black", "gris": "grey", "beige": "beige", "vert": "green",
                      "rouge": "red", "jaune": "yellow", "rose": "pink", "marron": "brown", "brun": "brown", "orange": "orange",
                      "bois": "wood", "rotin": "rattan", "osier": "wicker", "velours": "velvet", "cuir": "leather",
                      "tissu": "fabric", "métal": "metal", "metal": "metal", "verre": "glass", "marbre": "marble", "chêne": "oak",
                      "lin": "linen", "laiton": "brass", "doré": "gold", "ronde": "round", "rond": "round", "scandinave": "scandinavian"}


def reserve():
    f = RESERVE / "mes-meubles.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def ecrire_la_reserve(r):
    RESERVE.mkdir(parents=True, exist_ok=True)
    (RESERVE / "LISEZMOI.txt").write_text(
        "Reserve PRIVEE de l'atelier des meubles : meubles telecharges A LA MAIN par NT (3D Warehouse...).\n"
        "Ne jamais l'envoyer sur GitHub, ni la partager ou la redistribuer hors des maquettes livrees.\n"
        "Chaque modele garde sa trace dans mes-meubles.json (nom, auteur, page, date, logements ou il a servi).\n"
        "Retirer un modele : supprimer sa ligne et son fichier ; ses logements sont listes dans sa trace.\n", encoding="utf-8")
    (RESERVE / "mes-meubles.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


def fiche_de_la_reserve(m):
    return {"id": m["id"], "nom": m["nom"], "fichier": str(RESERVE / m["fichier"]), "taille": m.get("taille"),
            "largeur_voulue": m.get("largeur_voulue"), "retouche": m.get("retouche"),
            "nom_du_fichier": m.get("nom_du_fichier"), "redresser": m.get("redresser")}


def servi_dans_ce_logement(ident):
    r = reserve()
    if ident in r and ATELIER.get("logement") and CAPTURE is None and ESSAI is None:
        logements = r[ident].setdefault("logements", [])
        if ATELIER["logement"] not in logements:
            logements.append(ATELIER["logement"])
            ecrire_la_reserve(r)


def mots_de_recherche(objet):
    sorte = MOTS_ANGLAIS.get(objet.get("categorie") or "", (objet.get("categorie") or "").replace("_", " "))
    dit, mots = (objet.get("dit") or "").lower().split("pieds")[0], []  # (« pieds bois » : le meuble, lui, n'est pas en bois)
    for fr, en in COULEURS_ANGLAISES.items():
        if fr in dit and en not in [m for _i, m in mots]:
            mots.append((dit.index(fr), en))
    return " ".join([en for _i, en in sorted(mots)][:2] + [sorte])  # dans l'ordre de la lecture, la sorte toujours


def fabriques():
    f = Path(ATELIER["poses"]).with_name("fabriques.json") if ATELIER.get("poses") else None
    return json.loads(f.read_text(encoding="utf-8")) if f is not None and f.is_file() else {}


def fiche_fabriquee(f):
    t = f.get("taille_du_catalogue") or [0.8, 0.8, 0.8]
    mesure = (f.get("jugement") or {}).get("taille")
    if mesure and 0.8 < mesure[0] / float(t[0]) < 1.25:  # la largeur mesurée sur les photos, si elle reste crédible
        t = mesure
    return {"id": "fabrique-" + f["cle"], "nom": f"fabriqué d'après la {f['photo'].replace('photo-', 'photo ')}",
            "fichier": f["glb"], "largeur_voulue": float(t[0]), "taille": t}


def a_fabriquer_fichier():
    return Path(ATELIER["poses"]).with_name("a-fabriquer.json")


def a_fabriquer():
    f = a_fabriquer_fichier()
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else []


def poser_les_fabriques():
    """À l'ouverture : chaque meuble fabriqué depuis la dernière séance est posé à la place vue sur la photo (une seule fois ;
    ensuite il revient avec les autres meubles enregistrés)."""
    f = Path(ATELIER["poses"]).with_name("fabriques.json")
    if ESSAI is not None or not f.is_file():
        return 0
    tout, n = json.loads(f.read_text(encoding="utf-8")), 0
    for demande, fab in tout.items():
        if not fab.get("glb") or fab.get("pose"):
            continue
        nom, numero = demande.split("|")
        objet = next((o for o in objets_des_photos().get(nom, []) if str(o.get("numero")) == numero), None)
        if objet is None:
            continue
        fiche = fiche_fabriquee(fab)
        _coll, taille = modele(fiche)
        fiche["taille"] = [float(taille.x), float(taille.z), float(taille.y)]
        racine, _vue = poser_d_apres_la_photo(nom, objet, fiche)
        noter(f"meuble fabriqué posé ({fab['cle']})", racine)
        fab["pose"] = True
        n += 1
    if n and CAPTURE is None:  # (l'essai de Claude n'écrit rien dans les fichiers de NT)
        f.write_text(json.dumps(tout, ensure_ascii=False, indent=1), encoding="utf-8")
        enregistrer()
    return n


def poser(sorte, fiche, piece, x=None, y=None, rotation_deg=0.0, geste=True):
    coll, taille = modele(fiche)
    if x is None:
        x, y = milieu(piece)
    n = 1 + sum(1 for o in bpy.data.objects if o.get("atelya_meuble"))
    libelle = (ATELIER.get("catalogue") or {}).get(sorte, {}).get("libelle", sorte)
    racine = bpy.data.objects.new(f"{libelle} {n}", None)
    racine.instance_type = "COLLECTION"
    racine.instance_collection = coll
    racine.empty_display_size = 0.01
    racine["atelya_meuble"] = True
    racine["modele"], racine["sorte"] = fiche["id"], sorte
    racine["largeur"], racine["profondeur"], racine["hauteur"] = float(taille.x), float(taille.y), float(taille.z)
    sous_collection(piece["id"] if piece else None).objects.link(racine)
    racine.location = (x, y, float(piece.get("niveau", 0.0)) if piece else 0.0)
    racine.rotation_euler = (0.0, 0.0, math.radians(rotation_deg))
    racine.lock_location = (False, False, True)  # il reste posé au sol
    racine.lock_rotation = (True, True, False)  # il ne tourne que sur lui-même
    racine.lock_scale = (True, True, True)  # à sa vraie taille
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    racine.select_set(True)
    bpy.context.view_layer.objects.active = racine
    if geste:
        noter("posé", racine)
    if fiche.get("retouche"):  # un meuble modifié gardé dans « Mes meubles »
        modifier.appliquer(racine, fiche["retouche"])
    return racine


def actif():
    o = bpy.context.view_layer.objects.active
    return o if o is not None and o.get("atelya_meuble") and o.select_get() else None


def murs_de(piece):
    """Les côtés de la pièce : (point a, point b, normale vers l'intérieur)."""
    c = piece["contour"]
    aire = sum(c[i][0] * c[(i + 1) % len(c)][1] - c[(i + 1) % len(c)][0] * c[i][1] for i in range(len(c))) / 2
    sens = 1.0 if aire > 0 else -1.0  # contour tourné dans le sens trigonométrique : l'intérieur est à gauche
    sortie = []
    for i in range(len(c)):
        a, b = Vector((*c[i], 0.0)), Vector((*c[(i + 1) % len(c)], 0.0))
        d = b - a
        if d.length < 0.05:
            continue
        d.normalize()
        sortie.append((a, b, Vector((-d.y * sens, d.x * sens, 0.0))))
    return sortie


def distance_au_mur(objet, direction, hauteur):
    """La distance du centre du meuble à la surface vraie du mur dans `direction` (rayon dans la maquette ; meubles ignorés)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depart = Vector((objet.location.x, objet.location.y, objet.location.z + hauteur))
    parcouru = 0.0
    for _ in range(6):
        ok, lieu, _n, _i, touche, _m = bpy.context.scene.ray_cast(depsgraph, depart + direction * parcouru, direction, distance=20.0)
        if not ok:
            return None
        if touche is not None and (touche.name not in bpy.context.scene.objects  # (l'intérieur d'un meuble posé)
                                   or touche.get("atelya_meuble") or (touche.parent and touche.parent.get("atelya_meuble"))
                                   or touche.name.startswith(("Atelya_", "Vue_"))):
            parcouru = (lieu - depart).dot(direction) + 0.01
            continue
        return (lieu - depart).dot(direction)
    return None


def coller_au_mur(objet, geste=True):
    piece = piece_de(objet.location.x, objet.location.y)
    if piece is None:
        return False
    p = Vector((objet.location.x, objet.location.y, 0.0))
    meilleur = None
    for a, b, n in murs_de(piece):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        d = (p - (a + ab * t)).length
        if meilleur is None or d < meilleur[0]:
            meilleur = (d, a, b, n)
    for c in cloisons.cloisons():  # une cloison ajoutée est un mur comme les autres, jusqu'à sa hauteur
        if c is objet or objet.location.z >= c.location.z + float(c["hauteur"]) - 0.02:
            continue
        for fa, fb, fn in cloisons.faces(c.location.x, c.location.y, c.rotation_euler.z, float(c["largeur"]), float(c["profondeur"])):
            a, b, n = Vector((*fa, 0.0)), Vector((*fb, 0.0)), Vector((*fn, 0.0))
            t = (p - a).dot(b - a) / (b - a).length_squared
            d = (p - a).dot(n)
            if 0 <= t <= 1 and -float(c["profondeur"]) / 2 <= d < meilleur[0]:
                meilleur = (max(0.0, d), a, b, n, d)
    _, a, b, n = meilleur[:4]
    # dos au mur : l'avant du modèle (-y) regarde vers l'intérieur de la pièce (n)
    objet.rotation_euler = (0.0, 0.0, math.atan2(n.x, -n.y))
    prof = float(objet.get("profondeur", 0.5))
    bpy.context.view_layer.update()
    mesure = None
    leve = objet.location.z - float(piece.get("niveau", 0.0)) > 0.05
    for h in () if len(meilleur) == 5 else (float(objet.get("hauteur", 0.2)) / 2,) if leve else (0.3, 1.2, 0.1):  # sous les fenêtres d'abord ; plus haut si une porte-fenêtre laisse passer le rayon
        mesure = distance_au_mur(objet, -n, h)
        if mesure is not None and mesure < 3.0:
            break
        mesure = None
    if mesure is None:  # pas de mur trouvé par le rayon : le côté de la pièce dessiné sur le plan
        ab = b - a
        t = (p - a).dot(ab) / ab.length_squared
        mesure = meilleur[4] if len(meilleur) == 5 else (p - (a + ab * t)).length
    recul = mesure - prof / 2 - ECART_AU_MUR
    objet.location = (objet.location.x - n.x * recul, objet.location.y - n.y * recul, objet.location.z)
    if geste:
        noter("collé au mur", objet)
    return True


def tourner(objet, degres, geste=True):
    objet.rotation_euler = (0.0, 0.0, objet.rotation_euler.z + math.radians(degres))
    if geste:
        noter(f"tourné de {degres:+.0f}°", objet)


def enlever(objet, geste=True):
    if geste:
        noter("enlevé", objet)
    cuisine = cuisines.est_une_cuisine(objet)
    if not cuisine:
        cuisines.reboucher_pour(objet)  # (le plan de travail se referme là où un évier était encastré)
    bpy.data.objects.remove(objet, do_unlink=True)
    if cuisine:
        cuisines.revoir_les_angles()


def dans_un_mur(objet):
    """Un coin du meuble (vu de dessus) sort-il de sa pièce ? (contrôle simple : le contour du plan)"""
    piece = piece_de(objet.location.x, objet.location.y)
    if piece is None:
        return True
    l, pr = float(objet.get("largeur", 0.5)) / 2, float(objet.get("profondeur", 0.5)) / 2
    r = objet.rotation_euler.z
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x = objet.location.x + sx * l * math.cos(r) - sy * pr * math.sin(r)
        y = objet.location.y + sx * l * math.sin(r) + sy * pr * math.cos(r)
        if not dedans(x, y, piece["contour"]) and distance_au_contour(x, y, piece) > 0.03:  # (le vrai mur est à 1 ou 2 cm du trait du plan)
            return True
    return False


def coins(objet):
    l, pr = float(objet.get("largeur", 0.5)) / 2, float(objet.get("profondeur", 0.5)) / 2
    r = objet.rotation_euler.z
    return [(objet.location.x + sx * l * math.cos(r) - sy * pr * math.sin(r),
             objet.location.y + sx * l * math.sin(r) + sy * pr * math.cos(r)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def touche_un_meuble(objet):
    """Le meuble chevauche-t-il un autre meuble posé, vu de dessus ? (rectangles tournés : axes séparateurs)"""
    a = coins(objet)
    for autre in meubles():
        if autre is objet or abs(autre.location.x - objet.location.x) > 4 or abs(autre.location.y - objet.location.y) > 4:
            continue
        if cloisons.est_une_cloison(objet) and cloisons.est_une_cloison(autre):
            continue
        cuisine = [cuisines.est_une_cuisine(o) for o in (objet, autre)]
        if all(cuisine) or any(cuisine) and max(objet.location.z, autre.location.z) > 0.05:
            continue  # un évier dans le plan de travail, un four dans sa colonne : voulu
        if objet.location.z + float(objet.get("hauteur", 0.5)) <= autre.location.z + 0.005 \
                or autre.location.z + float(autre.get("hauteur", 0.5)) <= objet.location.z + 0.005:
            continue  # l'un est au-dessus de l'autre
        b = coins(autre)
        separes = False
        for poly in (a, b):
            for i in range(4):
                (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % 4]
                ax, ay = -(y2 - y1), x2 - x1
                pa = [ax * x + ay * y for x, y in a]
                pb = [ax * x + ay * y for x, y in b]
                if max(pa) <= min(pb) + 1e-3 or max(pb) <= min(pa) + 1e-3:
                    separes = True
                    break
            if separes:
                break
        if not separes:
            return autre
    return None


def etat(objet):
    p = piece_de(objet.location.x, objet.location.y)
    plus = {"retouche": modifier.retouche_de(objet)} if objet.get("retouche") else {}
    plus |= {"objet_photo": objet["objet_photo"]} if objet.get("objet_photo") else {}
    return {"meuble": objet.name, "modele": objet.get("modele"), "sorte": objet.get("sorte"), "piece": p["id"] if p else None,
            "x": round(objet.location.x, 3), "y": round(objet.location.y, 3), "z": round(objet.location.z, 3),
            "rotation_deg": round(math.degrees(objet.rotation_euler.z) % 360.0, 1)} | plus


def noter(quoi, objet=None):
    if ESSAI is not None and not ATELIER.get("_gestes_essai"):
        return
    f = Path(ATELIER.get("_gestes_essai") or ATELIER["gestes"])
    gestes = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else []
    g = {"heure": time.strftime("%Y-%m-%d %H:%M:%S"), "quoi": quoi}
    if objet is not None:
        g.update(etat(objet))
        _DERNIER[objet.name] = (tuple(objet.location), objet.rotation_euler.z)
    gestes.append(g)
    f.write_text(json.dumps(gestes, ensure_ascii=False, indent=1), encoding="utf-8")


_PAS_REPRIS = []  # les meubles enregistrés dont le modèle manque aujourd'hui : gardés tels quels, jamais effacés


_ENREGISTRE = {}


def enregistrer_tout_seul():
    """Chaque seconde, si un meuble a été posé, bougé, enlevé ou remis (NT a fermé sans enregistrer le 18/12 au soir et a
    perdu son canapé)."""
    if ESSAI is not None or CAPTURE is not None or not ATELIER.get("poses") or modifier.actif():
        return
    maintenant = json.dumps([etat(o) for o in meubles()], ensure_ascii=False)
    if _ENREGISTRE.get("etat") not in (None, maintenant):
        enregistrer()
    _ENREGISTRE["etat"] = maintenant


def enregistrer(fichier=None):
    f = Path(fichier or ATELIER["poses"])
    f.write_text(json.dumps({"logement": ATELIER.get("logement"), "enregistre": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "meubles": [etat(o) for o in meubles() if fichier or not (cloisons.est_une_cloison(o) or cuisines.est_une_cuisine(o))] + _PAS_REPRIS},
                            ensure_ascii=False, indent=1), encoding="utf-8")
    if not fichier:
        cloisons.enregistrer()
        cuisines.enregistrer()
    return f


def reprendre():
    """Au lancement : les meubles enregistrés (meubles-poses.json) reviennent. Ce fichier fait foi : la maquette peut contenir des
    meubles d'une séance plus ancienne, si NT a répondu « Save » en fermant (vu le 21/12/2026 : 2 meubles dans la maquette, 3
    enregistrés ; la télévision ne revenait plus). Un meuble dont le modèle manque garde sa version de la maquette."""
    f = Path(ATELIER.get("poses", ""))
    if ESSAI is not None or not f.is_file():
        return 0
    n, dans_la_maquette = 0, {o.name: o for o in meubles()}
    enregistres = json.loads(f.read_text(encoding="utf-8")).get("meubles", []) + cloisons.enregistrees() + cuisines.enregistrees()
    for m in enregistres:
        if m["meuble"] in dans_la_maquette and Path((fiche_du_modele(m["modele"])[1] or {}).get("fichier") or "?").is_file():
            bpy.data.objects.remove(dans_la_maquette.pop(m["meuble"]), do_unlink=True)
    gardes = {m["meuble"] for m in enregistres}
    for nom, o in list(dans_la_maquette.items()):
        if nom in gardes:
            continue
        bpy.data.objects.remove(o, do_unlink=True)  # enlevé par NT depuis
        del dans_la_maquette[nom]
    for m in enregistres:
        if m["meuble"] in dans_la_maquette:
            continue
        sorte, fiche = fiche_du_modele(m["modele"])
        sorte = m.get("sorte") or sorte  # (le même modèle peut servir de table basse ici et de meuble TV là)
        if fiche is None or not Path(fiche["fichier"]).is_file():
            _PAS_REPRIS.append(m)
            continue
        fiche = {k: v for k, v in fiche.items() if k != "retouche"}  # (la sienne vient de l'enregistrement)
        racine = poser(sorte, fiche, piece_par_id(m["piece"]), m["x"], m["y"], m["rotation_deg"], geste=False)
        racine.name = m["meuble"]
        if m.get("z") is not None:  # (une suspension, une lampe posée sur un meuble : pas au sol)
            racine.location.z = float(m["z"])
        if m.get("date"):
            racine["ajoutee_le"] = m["date"]
        if m.get("objet_photo"):
            racine["objet_photo"] = m["objet_photo"]
        if m.get("retouche"):
            try:
                modifier.appliquer(racine, m["retouche"])
            except Exception as e:  # le meuble revient au moins dans sa version d'origine, et sa retouche n'est pas perdue
                racine["retouche"] = json.dumps(m["retouche"], ensure_ascii=False)
                print("atelier : retouche non rejouée :", m["meuble"], type(e).__name__, e)
        n += 1
    return n


def verrouiller_la_base():
    for o in bpy.data.objects:
        if not o.get("atelya_meuble"):
            o.hide_select = True


def cacher_le_dessus(cacher):
    for nom in CACHES_EN_VUE_DU_DESSUS:
        c = bpy.data.collections.get(nom)
        if c is not None:
            c.hide_viewport = cacher


def camera_photo(nom):
    r = ATELIER["photos"][nom]["camera"]
    cam = bpy.data.objects.get("Atelya_Vue_photo")
    if cam is None:
        donnees = bpy.data.cameras.new("Atelya_Vue_photo")
        cam = bpy.data.objects.new("Atelya_Vue_photo", donnees)
        bpy.context.scene.collection.objects.link(cam)
        cam.hide_select = True
    d = cam.data
    d.sensor_fit, d.sensor_width, d.lens = "HORIZONTAL", r["capteur_mm"], r["focale_mm"]
    d.shift_x, d.shift_y = r["decentrement"]
    d.clip_start, d.clip_end = 0.05, 200.0
    cam.location = r["position"]
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = [math.radians(a) for a in r["rotation_deg"]]
    s = bpy.context.scene
    s.camera = cam
    s.render.resolution_x, s.render.resolution_y = r["format"]
    s.render.resolution_percentage = 100
    image = bpy.data.images.load(ATELIER["photos"][nom]["fichier"], check_existing=True)
    d.background_images.clear()
    fond = d.background_images.new()
    fond.image, fond.display_depth, fond.frame_method = image, "FRONT", "STRETCH"
    fond.alpha = bpy.context.window_manager.atelya_transparence if hasattr(bpy.context.window_manager, "atelya_transparence") else 0.5
    d.show_background_images = True
    bpy.context.view_layer.update()  # (sinon la place de l'appareil n'est pas encore à jour pour les calculs de rayons)
    return cam, image


# ------------------------------------------------------------- les meubles de la photo et leurs trois suggestions (18/12/2026)
# Demande de NT après son premier essai : cliquer un meuble sur la photo du client et voir les trois modèles du catalogue qui
# lui ressemblent le plus (préparés à l'avance par outils/atelier/suggestions.py : rien ne se calcule au clic).
_OBJETS = {}
NOMS_SIMPLES = {"canape": "canapé", "meuble_tv": "meuble TV", "table_de_chevet": "table de chevet", "table_basse": "table basse",
                "table_d_appoint": "table d'appoint", "bibliotheque": "bibliothèque", "television": "télévision"}
CONTRE_LE_MUR = ("canape", "lit", "rangement", "meuble_tv", "commode", "bibliotheque", "table_de_chevet", "banc", "bureau")
PRES_DU_MUR = 0.6  # un meuble posé à moins de 60 cm d'un mur y est collé (dos au mur)
NOMS_DE_LA_BASE = {"porte": "la porte", "porte_fenetre": "la porte-fenêtre", "fenetre": "la fenêtre", "rideaux": "les rideaux",
                   "cheminee": "la cheminée", "radiateur": "le radiateur", "placard": "le placard",
                   "passe_plat": "le passe-plat", "meuble_cuisine_bas": "la cuisine", "meuble_cuisine_haut": "la cuisine",
                   "colonne_cuisine": "la cuisine", "evier": "l'évier", "electromenager": "l'électroménager",
                   "baignoire": "la baignoire", "wc": "les toilettes", "lavabo": "le lavabo", "douche": "la douche"}


def objets_des_photos():
    if not _OBJETS and ATELIER.get("objets") and Path(ATELIER["objets"]).is_file():
        _OBJETS.update(json.loads(Path(ATELIER["objets"]).read_text(encoding="utf-8")))
    return _OBJETS


def objet_choisi():
    cle = bpy.context.window_manager.get("atelya_objet") or ""
    if "|" not in cle:
        return None, None
    nom, numero = cle.split("|", 1)
    return nom, next((o for o in objets_des_photos().get(nom, []) if str(o.get("numero")) == numero), None)


def vues_de(nom, objet):
    """Toutes les vues du même meuble : [(photo, objet)], la meilleure d'abord (outils/atelier/memes_meubles.py)."""
    sortie = []
    for n, k in objet.get("vues") or [[nom, objet.get("numero")]]:
        o = next((o for o in objets_des_photos().get(n, []) if o.get("numero") == k), None)
        if o is not None:
            sortie.append((n, o))
    return sortie or [(nom, objet)]


def cles_de(nom, objet):
    return [f"{n}|{o.get('numero')}" for n, o in vues_de(nom, objet)]


def fabrique_de(nom, objet):
    """Ce que la fabrication a donné pour ce meuble, quelle que soit la photo d'où il a été demandé (réussi d'abord)."""
    faits = [fabriques()[c] for c in cles_de(nom, objet) if c in fabriques()]
    return next((f for f in faits if f.get("glb")), faits[-1] if faits else None)


def importants():
    f = Path(ATELIER["poses"]).with_name("importants.json")
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def versions_de(nom, objet):
    """Les photos dont on tirera une version : plusieurs si le meuble est important, une seule sinon."""
    vues = vues_de(nom, objet)
    v = vues_a_fabriquer(vues)
    return v if est_important(vues, importants()) else v[:1]


def minutes_de_fabrication(cles):
    """Une version par bonne photo du meuble (3 au plus) s'il est important, une seule sinon ; 13 minutes chacune."""
    n = 0
    for cle in cles:
        nom, _, numero = cle.partition("|")
        o = next((o for o in objets_des_photos().get(nom, []) if str(o.get("numero")) == numero), None)
        n += len(versions_de(nom, o)) if o else 1
    return MINUTES_PAR_VERSION * n + 2


def nom_du_meuble(cle):
    nom, _, numero = cle.partition("|")
    o = next((o for o in objets_des_photos().get(nom, []) if str(o.get("numero")) == numero), {})
    return f"{NOMS_SIMPLES.get(o.get('categorie'), (o.get('categorie') or 'meuble').replace('_', ' '))} ({nom.replace('-', ' ')})"


def rayon_de_la_photo(nom, u, v):
    """Le rayon (origine, direction) qui part de l'appareil de la photo et passe par le point (u, v) de la photo, en points."""
    cam = bpy.data.objects.get("Atelya_Vue_photo")
    r = ATELIER["photos"][nom]["camera"]
    w, h = r["format"]
    s = bpy.context.scene
    cadre = cam.data.view_frame(scene=s)  # haut droite, bas droite, bas gauche, haut gauche (repère de l'appareil)
    hd, bd, bg, hg = cadre
    local = hg + (hd - hg) * (u / w) + (bg - hg) * (v / h)
    m = cam.matrix_world
    origine = m.translation.copy()
    return origine, ((m @ local) - origine).normalized()


def au_plan(origine, direction, z):
    if abs(direction.z) < 1e-4:
        return None
    t = (z - origine.z) / direction.z
    return origine + direction * t if t > 0.2 else None


def distance_au_contour(x, y, piece):
    p, meilleure = Vector((x, y, 0.0)), 1e9
    for a, b, _n in murs_de(piece):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        meilleure = min(meilleure, (p - (a + ab * t)).length)
    return meilleure


def boite_vue(cam, w, h, x, y, z, theta, larg, prof, haut):
    """Le rectangle que dessinerait sur la photo un meuble de cette taille posé là, tourné de theta (None s'il passe derrière
    l'appareil)."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    c, si = math.cos(theta), math.sin(theta)
    us, vs = [], []
    for dx in (-larg / 2, larg / 2):
        for dy in (-prof / 2, prof / 2):
            for dz in (0.0, haut):
                q = world_to_camera_view(s, cam, Vector((x + dx * c - dy * si, y + dx * si + dy * c, z + dz)))
                if q.z <= 0.05:
                    return None
                us.append(q.x * w)
                vs.append((1.0 - q.y) * h)
    return max(0.0, min(us)), max(0.0, min(vs)), min(float(w), max(us)), min(float(h), max(vs))


def recouvrement(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def poser_d_apres_la_photo(nom, objet, fiche):
    """Pose le modèle `fiche` là où Atelya voit le meuble `objet` sur la photo `nom` : on cherche, le long du rayon de
    l'appareil qui passe par le milieu de son rectangle, la distance et le sens (ceux des murs de la pièce, ou face à
    l'appareil) pour lesquels le modèle, à sa vraie taille, dessinerait sur la photo le rectangle le plus proche de celui lu.
    Un luminaire suspendu est mis sous le plafond, un tapis au sol. Si rien ne colle (le meuble est trop coupé par le bord de
    la photo), il est posé au milieu de la pièce de la photo : NT n'a plus qu'à ajuster."""
    cam, _image = camera_photo(nom)
    sorte = objet.get("categorie") or objet.get("sorte")
    piece_photo = piece_par_id(ATELIER["photos"][nom].get("piece")) or (pieces()[0] if pieces() else None)
    larg, haut, prof = (float(v) for v in (fiche.get("taille") or [0.6, 0.8, 0.6]))
    niveau = float(piece_photo.get("niveau", 0.0)) if piece_photo else 0.0
    hsp = float(ATELIER.get("hauteur_sous_plafond") or 2.5)
    w, h = ATELIER["photos"][nom]["camera"]["format"]
    lue = [float(v) for v in objet["boite"]]
    origine, d = rayon_de_la_photo(nom, (lue[0] + lue[2]) / 2, (lue[1] + lue[3]) / 2)
    z = niveau + hsp - haut - 0.02 if sorte == "suspension" else niveau
    # les sens essayés : ceux des murs de la pièce de la photo (et leurs demi-tours), et face à l'appareil
    sens = []
    if piece_photo is not None:
        a, b, _n = max(murs_de(piece_photo), key=lambda m: (m[1] - m[0]).length)
        base = math.atan2(b.y - a.y, b.x - a.x)
        sens = [base + k * math.pi / 2 for k in range(4)]
    meilleur = chez_elle = None  # chez_elle : le meilleur sans sortir de la pièce de la photo
    horizontal = Vector((d.x, d.y, 0.0))
    if horizontal.length > 1e-3:
        for k in range(8, 160):
            dist = k * 0.05
            point = origine + d * dist
            if sorte not in ("suspension", "tapis"):
                point = Vector((origine.x, origine.y, 0.0)) + horizontal.normalized() * (dist * horizontal.length)
            x, y = point.x, point.y
            ici = piece_de(x, y)
            if ici is None:
                continue
            face = math.atan2(origine.x - x, -(origine.y - y))
            for theta in sens + [face]:
                vue = boite_vue(cam, w, h, x, y, z, theta, larg, prof, haut)
                if vue is None:
                    continue
                note = recouvrement(vue, lue)
                # à égalité, l'avant du meuble (-y du modèle) regarde l'appareil (un canapé ne tourne pas le dos)
                avant = Vector((math.sin(theta), -math.cos(theta), 0.0))
                if avant.dot(Vector((origine.x - x, origine.y - y, 0.0))) < 0:
                    note -= 0.03
                if theta == face and sorte in CONTRE_LE_MUR and sens:
                    note -= 0.10  # un canapé suit son mur : face à l'appareil seulement si cela colle nettement mieux
                if meilleur is None or note > meilleur[0]:
                    meilleur = (note, x, y, theta)
                if piece_photo is not None and ici["id"] == piece_photo["id"] and (chez_elle is None or note > chez_elle[0]):
                    chez_elle = (note, x, y, theta)
    # un modèle trop grand colle parfois mieux plus loin, DERRIÈRE le mur (canapé de la photo 07, 18/12) : la pièce de la photo
    # d'abord ; une autre pièce seulement si rien n'y colle (meuble vu par une porte ouverte)
    if chez_elle is not None and chez_elle[0] >= 0.30:
        meilleur = chez_elle
    if meilleur is not None and meilleur[0] >= 0.25:
        _note, x, y, theta = meilleur
        piece, place_vue = piece_de(x, y), True
    else:
        piece, place_vue, theta = piece_photo, False, 0.0
        x, y = milieu(piece) if piece else (0.0, 0.0)
    racine = poser(sorte, fiche, piece, x, y, math.degrees(theta), geste=False)
    if sorte == "suspension":
        racine.location.z = z
    if place_vue and sorte in CONTRE_LE_MUR and distance_au_contour(x, y, piece) < PRES_DU_MUR + prof / 2:
        avant = racine.rotation_euler.z
        coller_au_mur(racine, geste=False)
        if abs(math.remainder(racine.rotation_euler.z - avant, 2 * math.pi)) > math.radians(30):
            racine.rotation_euler.z = avant  # le mur le plus proche n'est pas celui de son dos : on le laisse comme la photo le montre
    racine["objet_photo"] = f"{nom}|{objet.get('numero')}"
    racine["recouvrement_photo"] = round(meilleur[0], 2) if meilleur else 0.0
    return racine, place_vue

# --------------------------------------------------------------------------------------------------------- le panneau

def items_pieces(self, context):
    _ITEMS["pieces"] = [(p["id"], p["nom"], "") for p in pieces()]
    return _ITEMS["pieces"]


def items_sortes(self, context):
    _ITEMS["sortes"] = [(k, c["libelle"], "") for k, c in (ATELIER.get("catalogue") or {}).items()]
    if reserve():
        _ITEMS["sortes"].insert(0, ("mes_meubles", f"Mes meubles ({len(reserve())})", "Les meubles que vous avez téléchargés"))
    return _ITEMS["sortes"]


def items_modeles(self, context):
    global _APERCUS
    import bpy.utils.previews
    if _APERCUS is None:
        _APERCUS = bpy.utils.previews.new()
    sorte = context.window_manager.atelya_sorte
    sortie = []
    if sorte == "mes_meubles":
        for i, (ident, m) in enumerate(sorted(reserve().items(), key=lambda kv: kv[1].get("date", ""), reverse=True)):
            t = m.get("taille") or [0, 0, 0]
            sortie.append((ident, f"{m['nom'][:24]} ({t[0] * 100:.0f} × {t[2] * 100:.0f} cm)", m.get("page") or m["nom"], "MESH_CUBE", i))
        _ITEMS["modeles"] = sortie
        return sortie
    for i, m in enumerate((ATELIER.get("catalogue") or {}).get(sorte, {}).get("modeles", [])):
        if m["id"] not in _APERCUS:
            _APERCUS.load(m["id"], m["vignette"], "IMAGE")
        t = m.get("taille") or [0, 0, 0]
        sortie.append((m["id"], f"{t[0] * 100:.0f} × {t[2] * 100:.0f} cm", m["nom"], _APERCUS[m["id"]].icon_id, i))
    _ITEMS["modeles"] = sortie
    return sortie


def items_photos(self, context):
    pid = context.window_manager.atelya_piece
    tri = sorted(ATELIER.get("photos", {}).items(), key=lambda kv: (kv[1].get("piece") != pid, kv[0]))
    _ITEMS["photos"] = [(n, n.replace("photo-", "Photo ") + (" (cette pièce)" if f.get("piece") == pid else ""), "")
                        for n, f in tri]
    return _ITEMS["photos"]


def apercu(chemin):
    global _APERCUS
    import bpy.utils.previews
    if _APERCUS is None:
        _APERCUS = bpy.utils.previews.new()
    if chemin not in _APERCUS:
        _APERCUS.load(chemin, chemin, "IMAGE")
    return _APERCUS[chemin].icon_id


def changer_transparence(self, context):
    cam = bpy.data.objects.get("Atelya_Vue_photo")
    if cam is not None:
        for f in cam.data.background_images:
            f.alpha = self.atelya_transparence


def vue_3d(context):
    for a in context.screen.areas:
        if a.type == "VIEW_3D":
            return a, a.spaces.active
    return None, None


class ATELYA_OT_piece(bpy.types.Operator):
    bl_idname = "atelya.piece"
    bl_label = "Aller dans la pièce"
    bl_description = "Place la vue au-dessus de la pièce choisie, sans plafond"

    def execute(self, context):
        context.window_manager["atelya_photo_vue"] = ""
        context.window_manager["atelya_objet"] = ""
        context.window_manager["atelya_message"] = ""
        return self.aller(context)

    def aller(self, context):
        p = piece_par_id(context.window_manager.atelya_piece)
        _a, sp = vue_3d(context)
        if p is None or sp is None:
            return {"CANCELLED"}
        cacher_le_dessus(True)
        xs, ys = [q[0] for q in p["contour"]], [q[1] for q in p["contour"]]
        r = sp.region_3d
        r.view_perspective = "PERSP"
        r.view_location = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, p.get("niveau", 0.0) + 0.4)
        r.view_rotation = Euler((math.radians(28), 0.0, math.radians(-15)), "XYZ").to_quaternion()
        cote = max(max(xs) - min(xs), max(ys) - min(ys))
        r.view_distance = cote * 1.25 + 1.5
        if cote < 3.5:  # une petite pièce : presque d'aplomb, sinon les murs cachent tout
            r.view_rotation, r.view_distance = Euler((math.radians(10), 0.0, 0.0)).to_quaternion(), max(6.0, r.view_distance)
        return {"FINISHED"}


class ATELYA_OT_poser(bpy.types.Operator):
    bl_idname = "atelya.poser"
    bl_label = "Poser ce meuble"
    bl_description = "Pose le meuble choisi au milieu de la pièce, au sol, à sa vraie taille"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        wm = context.window_manager
        sorte, fiche = fiche_du_modele(wm.atelya_modele)
        p = piece_par_id(wm.atelya_piece)
        if fiche is None or p is None:
            self.report({"WARNING"}, "Choisissez d'abord une pièce et un meuble")
            return {"CANCELLED"}
        wm.progress_begin(0, 1)
        poser(sorte, fiche, p)
        wm.progress_end()
        servi_dans_ce_logement(fiche["id"])
        return {"FINISHED"}


class ATELYA_OT_deplacer(bpy.types.Operator):
    bl_idname = "atelya.deplacer"
    bl_label = "Glisser"
    bl_description = "Glissez le meuble avec la souris ; clic gauche pour le laisser, clic droit pour annuler (touche G aussi)"

    def execute(self, context):
        if actif() is None:
            return {"CANCELLED"}
        return bpy.ops.transform.translate("INVOKE_DEFAULT", constraint_axis=(True, True, False))


class ATELYA_OT_tourner_souris(bpy.types.Operator):
    bl_idname = "atelya.tourner_souris"
    bl_label = "Tourner à la souris"
    bl_description = "Tournez le meuble avec la souris ; clic gauche pour le laisser (touche R aussi)"

    def execute(self, context):
        if actif() is None:
            return {"CANCELLED"}
        return bpy.ops.transform.rotate("INVOKE_DEFAULT", orient_axis="Z")


class ATELYA_OT_tourner(bpy.types.Operator):
    bl_idname = "atelya.tourner"
    bl_label = "Tourner"
    bl_options = {"REGISTER", "UNDO"}
    degres: bpy.props.FloatProperty(default=90.0)

    def execute(self, context):
        o = actif()
        if o is None:
            return {"CANCELLED"}
        tourner(o, self.degres)
        return {"FINISHED"}


class ATELYA_OT_coller(bpy.types.Operator):
    bl_idname = "atelya.coller"
    bl_label = "Coller au mur"
    bl_description = "Met le meuble dos au mur le plus proche, à 1 cm de lui"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = actif()
        if o is None or not coller_au_mur(o):
            self.report({"WARNING"}, "Le meuble doit être dans une pièce")
            return {"CANCELLED"}
        return {"FINISHED"}


class ATELYA_OT_enlever(bpy.types.Operator):
    bl_idname = "atelya.enlever"
    bl_label = "Enlever"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        o = actif()
        if o is None:
            return {"CANCELLED"}
        enlever(o)
        return {"FINISHED"}


class ATELYA_OT_photo(bpy.types.Operator):
    bl_idname = "atelya.photo"
    bl_label = "Voir depuis la photo"
    bl_description = "Regarde la maquette depuis l'endroit de la photo, la photo par-dessus (réglette pour la voir plus ou moins)"

    def execute(self, context):
        nom = context.window_manager.atelya_photo
        if nom not in ATELIER.get("photos", {}):
            return {"CANCELLED"}
        cacher_le_dessus(False)
        camera_photo(nom)
        context.window_manager["atelya_photo_vue"] = nom
        context.window_manager["atelya_objet"] = ""
        context.window_manager["atelya_message"] = ""
        a, sp = vue_3d(context)
        if sp is not None:
            sp.region_3d.view_perspective = "CAMERA"
            region = next((r for r in a.regions if r.type == "WINDOW"), None)
            if region is not None:
                with context.temp_override(area=a, region=region):
                    bpy.ops.view3d.view_center_camera()  # la photo remplit la vue
        return {"FINISHED"}


class ATELYA_OT_photo_a_cote(bpy.types.Operator):
    bl_idname = "atelya.photo_a_cote"
    bl_label = "Photo dans une fenêtre à côté"

    def execute(self, context):
        nom = context.window_manager.atelya_photo
        if nom not in ATELIER.get("photos", {}):
            return {"CANCELLED"}
        image = bpy.data.images.load(ATELIER["photos"][nom]["fichier"], check_existing=True)
        avant = set(context.window_manager.windows)
        bpy.ops.wm.window_new()
        for w in context.window_manager.windows:
            if w not in avant:
                a = w.screen.areas[0]
                a.type = "IMAGE_EDITOR"
                a.spaces.active.image = image
        return {"FINISHED"}


class ATELYA_OT_cliquer(bpy.types.Operator):
    bl_idname = "atelya.cliquer"
    bl_label = "Cliquer un meuble sur la photo"
    bl_description = "Puis cliquez un meuble sur la photo : l'atelier propose les trois modèles du catalogue qui lui ressemblent le plus"

    @classmethod
    def poll(cls, context):
        return bool(context.window_manager.get("atelya_photo_vue"))

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            a, _sp = vue_3d(context)
            if a is None:
                return {"CANCELLED"}
        context.window_manager.modal_handler_add(self)
        context.window.cursor_modal_set("EYEDROPPER")
        if context.area is not None:
            context.area.header_text_set("Cliquez un meuble sur la photo (Échap pour annuler)")
        return {"RUNNING_MODAL"}

    def finir(self, context):
        context.window.cursor_modal_restore()
        for a in context.screen.areas:
            if a.type == "VIEW_3D":
                a.header_text_set(None)

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"}:
            self.finir(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"RUNNING_MODAL"}
        from bpy_extras import view3d_utils
        from bpy_extras.object_utils import world_to_camera_view
        wm = context.window_manager
        nom = wm.get("atelya_photo_vue")
        cam = bpy.data.objects.get("Atelya_Vue_photo")
        trouve = None
        for a in context.screen.areas:
            if a.type != "VIEW_3D":
                continue
            reg = next((r for r in a.regions if r.type == "WINDOW"), None)
            mx, my = event.mouse_x - reg.x, event.mouse_y - reg.y
            if not (0 <= mx < reg.width and 0 <= my < reg.height):
                continue
            rv3d = a.spaces.active.region_3d
            o = view3d_utils.region_2d_to_origin_3d(reg, rv3d, (mx, my))
            d = view3d_utils.region_2d_to_vector_3d(reg, rv3d, (mx, my))
            co = world_to_camera_view(context.scene, cam, o + d * 3.0)
            w, h = ATELIER["photos"][nom]["camera"]["format"]
            trouve = (co.x * w, (1.0 - co.y) * h)
        if trouve is None:
            return {"RUNNING_MODAL"}  # (un clic dans le panneau : on attend un clic sur la photo)
        self.finir(context)
        u, v = trouve
        dessous = [o for o in objets_des_photos().get(nom, []) if o["boite"][0] <= u <= o["boite"][2] and o["boite"][1] <= v <= o["boite"][3]]
        aire = lambda o: (o["boite"][2] - o["boite"][0]) * (o["boite"][3] - o["boite"][1])  # noqa: E731
        meubles_dessous = sorted((o for o in dessous if o.get("suggestions")), key=aire)
        touches = [c["numero"] for c in contours_a_l_ecran.sous_le_point(contours_a_l_ecran.contours_de(nom), u, v)]
        if touches:  # le contour vrai passe avant le rectangle
            meubles_dessous = [o for o in objets_des_photos().get(nom, []) if o.get("numero") == touches[0]]
        if meubles_dessous:
            o = meubles_dessous[0]
            wm["atelya_objet"] = f"{nom}|{o.get('numero')}"
            wm["atelya_message"] = ""
            noter(f"meuble cliqué sur la photo : {nom} n°{o.get('numero')} ({o.get('categorie')})")
        else:
            wm["atelya_objet"] = ""
            base = sorted((o for o in dessous if o.get("sorte") in NOMS_DE_LA_BASE), key=aire)
            wm["atelya_message"] = (f"C'est {NOMS_DE_LA_BASE[base[0]['sorte']]} : elle fait partie de la base" if base else
                                    "Aucun meuble lu à cet endroit : choisissez la sorte à la main (2.)")
            noter(f"clic sur la photo sans meuble lu : {nom} ({u:.0f}, {v:.0f})")
        for a in context.screen.areas:
            a.tag_redraw()
        return {"FINISHED"}


class ATELYA_OT_poser_suggestion(bpy.types.Operator):
    bl_idname = "atelya.poser_suggestion"
    bl_label = "Poser celui-ci"
    bl_description = "Pose ce modèle là où Atelya voit le meuble sur la photo, à sa vraie taille (il reste à l'ajuster)"
    rang: bpy.props.IntProperty(default=0)

    def execute(self, context):
        nom, objet = objet_choisi()
        if objet is None or self.rang >= len(objet.get("suggestions") or []):
            return {"CANCELLED"}
        fiche = objet["suggestions"][self.rang]
        racine, place_vue = poser_d_apres_la_photo(nom, objet, fiche)
        noter(f"suggestion {self.rang + 1}/3 posée ({nom} n°{objet.get('numero')}, "
              f"{'à la place vue sur la photo' if place_vue else 'au milieu de la pièce'})", racine)
        if not place_vue:
            self.report({"INFO"}, "Posé au milieu de la pièce : la photo ne dit pas assez bien où il est")
        return {"FINISHED"}


def avis_de_fabrication(nom, objet):
    """Ce qui risque de rater la fabrication, sur les vues qu'outils/atelier/fabriquer.py prendra."""
    prevues = versions_de(nom, objet)
    vues = [o for _n, o in prevues]
    avis = []
    for n, o in prevues:
        if o.get("cache_par"):
            avis.append(f"Sur la {n.replace('-', ' ')}, caché en partie par :")
            avis.append(f"   {NOMS_SIMPLES.get(o['cache_par']['sorte'], o['cache_par']['sorte'].replace('_', ' '))}. Ce morceau sera faux")
    if all(o.get("part_visible") is None for o in vues):  # essai du 18/12 : sans contour lu, la suspension est sortie fausse
        avis.append("Contour du meuble non lu : la fabrication a peu de chances de réussir")
    if not any(o.get("entier") for o in vues):
        avis.append("Coupé par le bord de la photo : risque d'être raté")
    if max(((o["boite"][2] - o["boite"][0]) * (o["boite"][3] - o["boite"][1]) for o in vues), default=0) < 9000:
        avis.append("Vu trop petit sur les photos : risque d'être flou")
    if all((o.get("part_visible") is not None and o["part_visible"] < 0.30) for o in vues):
        avis.append("En partie caché : ce qui est caché sera inventé")
    return avis


class ATELYA_OT_important(bpy.types.Operator):
    bl_idname = "atelya.important"
    bl_label = "Meuble important"
    bl_description = ("Important : s'il est fabriqué, Atelya fait une version par bonne photo (3 au plus) et garde la meilleure. "
                      "Pas important : une seule version, ou le catalogue. La case ne lance rien")

    def execute(self, context):
        nom, objet = objet_choisi()
        if objet is None:
            return {"CANCELLED"}
        choix = importants()
        oui = not est_important(vues_de(nom, objet), choix)
        for c in cles_de(nom, objet):  # (le même meuble, sur toutes ses photos)
            choix[c] = oui
        noter(f"{'important' if oui else 'pas important'} : {nom}|{objet.get('numero')} ({objet.get('categorie')})")
        if ESSAI is None and CAPTURE is None:
            Path(ATELIER["poses"]).with_name("importants.json").write_text(json.dumps(choix, ensure_ascii=False, indent=1), encoding="utf-8")
        for a in context.screen.areas if context.screen else []:
            a.tag_redraw()
        return {"FINISHED"}


class ATELYA_OT_fabriquer(bpy.types.Operator):
    bl_idname = "atelya.fabriquer"
    bl_label = "Le fabriquer d'après la photo"
    bl_description = ("Le meuble sera fabriqué d'après la photo quand vous fermerez l'atelier (13 minutes par photo utilisée, "
                      "Blender fermé) ; il sera posé à sa place à la réouverture")

    def execute(self, context):
        nom, objet = objet_choisi()
        if objet is None:
            return {"CANCELLED"}
        cle = f"{nom}|{objet.get('numero')}"
        liste = a_fabriquer()
        deja = [c for c in cles_de(nom, objet) if c in liste]
        if deja:
            liste = [c for c in liste if c not in deja]
            noter(f"fabrication annulée : {cle}")
        else:
            liste.append(cle)
            noter(f"à fabriquer d'après la photo : {cle} ({objet.get('categorie')})")
        if ESSAI is None and CAPTURE is None:
            a_fabriquer_fichier().write_text(json.dumps(liste, ensure_ascii=False), encoding="utf-8")
        for a in context.screen.areas:
            a.tag_redraw()
        return {"FINISHED"}


class ATELYA_OT_fabriquer_maintenant(bpy.types.Operator):
    bl_idname = "atelya.fabriquer_maintenant"
    bl_label = "Fabriquer maintenant"
    bl_description = ("Enregistre, ferme l'atelier, fabrique les meubles en attente dans la fenêtre noire (elle dit où elle en est), "
                      "puis rouvre l'atelier toute seule")

    def invoke(self, context, event):
        n = len(a_fabriquer())
        return context.window_manager.invoke_confirm(
            self, event, title="Fabriquer maintenant ?", confirm_text="Fabriquer",
            message=f"L'atelier enregistre et se ferme. {n} meuble(s), environ {minutes_de_fabrication(a_fabriquer())} minutes. Il se rouvrira tout seul.")

    def execute(self, context):
        enregistrer()
        noter("fabriquer maintenant")
        a_fabriquer_fichier().with_name("rouvrir-apres.txt").write_text("oui", encoding="utf-8")
        bpy.ops.wm.quit_blender()
        return {"FINISHED"}


class ATELYA_OT_poser_fabrique(bpy.types.Operator):
    bl_idname = "atelya.poser_fabrique"
    bl_label = "Poser le meuble fabriqué"
    bl_description = "Pose le meuble fabriqué d'après la photo, à la place vue sur la photo"

    def execute(self, context):
        nom, objet = objet_choisi()
        fab = fabrique_de(nom, objet) if objet is not None else None
        if not fab or not fab.get("glb"):
            return {"CANCELLED"}
        fiche = fiche_fabriquee(fab)
        _coll, taille = modele(fiche)
        fiche["taille"] = [float(taille.x), float(taille.z), float(taille.y)]
        racine, _vue = poser_d_apres_la_photo(nom, objet, fiche)
        noter(f"meuble fabriqué posé ({fab['cle']})", racine)
        return {"FINISHED"}


class ATELYA_OT_recherche_poussee(bpy.types.Operator):
    bl_idname = "atelya.recherche_poussee"
    bl_label = "Chercher sur 3D Warehouse"
    bl_description = ("Ouvre les modèles qui correspondent à ce meuble dans votre navigateur, et copie son image découpée pour la "
                      "recherche par image du site ; vous choisissez et téléchargez vous-même (de préférence .glb), puis « Importer »")

    def execute(self, context):
        import urllib.parse
        _nom, objet = objet_choisi()
        mots = mots_de_recherche(objet) if objet else ""
        # (vérifié le 19/12/2026 : c'est « q » que le site lit ; avec l'ancien « searchTerm » il montrait tout son catalogue)
        copiee = copier_la_reference(0)
        bpy.ops.wm.url_open(url="https://3dwarehouse.sketchup.com/search/models?q=" + urllib.parse.quote(mots))
        noter(f"recherche poussée ouverte : « {mots} »{' ; image de référence copiée' if copiee else ''}")
        return {"FINISHED"}


def references():
    """Les images découpées du meuble cliqué, la meilleure d'abord."""
    nom, objet = objet_choisi()
    if objet is None or not ATELIER.get("objets"):
        return []
    return images_de_reference(vues_de(nom, objet), Path(ATELIER["objets"]).with_name("photos-reference"))


def copier(image=None, texte=None):
    """Met une image ou des mots dans le presse-papiers de Windows, par Windows lui-même (rien à installer, rien d'envoyé)."""
    import os
    import subprocess
    commande = "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Windows.Forms, System.Drawing; " + (
        "[System.Windows.Forms.Clipboard]::SetText($env:ATELYA_COPIE)" if image is None else
        "$i=[System.Drawing.Image]::FromFile($env:ATELYA_COPIE); [System.Windows.Forms.Clipboard]::SetImage($i); $i.Dispose()")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-STA", "-Command", commande], capture_output=True,
                           timeout=20, env={**os.environ, "ATELYA_COPIE": str(texte if image is None else image)},
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def copier_la_reference(rang):
    """Copie la vue n° rang du meuble cliqué ; le panneau dit laquelle (et pour quel meuble)."""
    wm, vues = bpy.context.window_manager, references()
    wm["atelya_reference"] = ""
    if not vues:
        return False
    rang %= len(vues)
    if not copier(image=vues[rang][1]):
        return False
    wm["atelya_reference"], wm["atelya_reference_rang"] = wm.get("atelya_objet") or "", rang
    return True


class ATELYA_OT_reference_autre(bpy.types.Operator):
    bl_idname = "atelya.reference_autre"
    bl_label = "Autre vue"
    bl_description = "Copie l'image de ce meuble prise sur une autre photo, pour réessayer la recherche par image"

    def execute(self, context):
        wm = context.window_manager
        deja = wm.get("atelya_reference") == wm.get("atelya_objet")
        if not copier_la_reference(int(wm.get("atelya_reference_rang") or 0) + 1 if deja else 0):
            self.report({"WARNING"}, "Image non copiée : utilisez « Dossier des images »")
            return {"CANCELLED"}
        return {"FINISHED"}


class ATELYA_OT_copier_les_mots(bpy.types.Operator):
    bl_idname = "atelya.copier_les_mots"
    bl_label = "Copier les mots"
    bl_description = "Copie les mots anglais de ce meuble, à coller dans la recherche du site"

    def execute(self, context):
        _nom, objet = objet_choisi()
        if objet is None:
            return {"CANCELLED"}
        if not copier(texte=mots_de_recherche(objet)):
            return {"CANCELLED"}
        context.window_manager["atelya_reference"] = ""  # (l'image n'est plus dans le presse-papiers)
        self.report({"INFO"}, f"Copié : {mots_de_recherche(objet)}")
        return {"FINISHED"}


class ATELYA_OT_dossier_des_images(bpy.types.Operator):
    bl_idname = "atelya.dossier_des_images"
    bl_label = "Dossier des images"
    bl_description = "Ouvre le dossier des meubles découpés, pour en glisser un sur le site"

    def execute(self, context):
        d = Path(ATELIER.get("objets") or "").with_name("photos-reference")
        if not d.is_dir():
            return {"CANCELLED"}
        bpy.ops.wm.path_open(filepath=str(d))
        return {"FINISHED"}


class ATELYA_OT_importer(bpy.types.Operator):
    bl_idname = "atelya.importer"
    bl_label = "Importer un meuble téléchargé"
    bl_description = "Le meuble téléchargé est gardé dans « Mes meubles » et posé à la place vue sur la photo"
    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    filter_glob: bpy.props.StringProperty(default="*.glb;*.gltf;*.fbx;*.obj;*.skp;*.dae;*.zip", options={"HIDDEN"})
    auteur: bpy.props.StringProperty(name="Auteur du modèle", description="Le nom affiché sur sa page 3D Warehouse")
    page: bpy.props.StringProperty(name="Adresse de sa page", description="Copiez l'adresse de la page du modèle")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        import shutil
        src = Path(self.filepath)
        ext = src.suffix.lower()
        if not src.is_file():
            return {"CANCELLED"}
        if ext not in FORMATS:
            noter(f"import refusé (format {ext}) : {src.name}")
            self.report({"ERROR"}, f"Format {ext} : Blender ne le lit pas sans installation. Prenez la version glTF (.glb) si "
                                   "la page la propose, sinon dites-le à Claude")
            return {"CANCELLED"}
        nom_obj, objet = objet_choisi()
        r = reserve()
        ident = "mes-" + time.strftime("%Y%m%d-%H%M%S")
        RESERVE.mkdir(parents=True, exist_ok=True)
        dossier = RESERVE / ident
        dossier.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dossier / src.name)
        if ext == ".gltf":  # un .gltf a souvent ses fichiers à côté (textures, .bin)
            for f in src.parent.iterdir():
                if f.is_file() and f != src and f.suffix.lower() in (".bin", ".png", ".jpg", ".jpeg"):
                    shutil.copy(f, dossier / f.name)
        entree = {"id": ident, "nom": src.stem[:80], "fichier": f"{ident}/{src.name}", "source": "3D Warehouse (téléchargé à la main par NT)",
                  "auteur": self.auteur, "page": self.page, "date": time.strftime("%Y-%m-%d %H:%M"),
                  "categorie": objet.get("categorie") if objet else None, "logements": []}
        fiche = fiche_de_la_reserve(entree)
        try:
            _coll, taille = modele(fiche)
        except Exception as e:
            shutil.rmtree(dossier, ignore_errors=True)
            self.report({"ERROR"}, f"Blender n'a pas pu lire ce fichier : {e}")
            return {"CANCELLED"}
        # une taille invraisemblable (unités du fichier) : remise à la largeur du modèle du catalogue le plus ressemblant
        if objet and (taille.x > 6.0 or taille.x < 0.05) and objet.get("suggestions"):
            entree["largeur_voulue"] = float(objet["suggestions"][0]["taille"][0])
            _MODELES.pop(ident, None)
            fiche = fiche_de_la_reserve(entree)
            _coll, taille = modele(fiche)
        entree["taille"] = [round(float(taille.x), 3), round(float(taille.z), 3), round(float(taille.y), 3)]
        fiche["taille"] = entree["taille"]
        r[ident] = entree
        ecrire_la_reserve(r) if CAPTURE is None and ESSAI is None else None
        if objet is not None:
            racine, _vue = poser_d_apres_la_photo(nom_obj, objet, fiche)
        else:
            p = piece_par_id(context.window_manager.atelya_piece)
            racine = poser(entree["categorie"] or "mes_meubles", fiche, p, geste=False)
        servi_dans_ce_logement(ident)
        noter(f"meuble importé dans « Mes meubles » : {src.name}", racine)
        return {"FINISHED"}


class ATELYA_OT_poser_de_la_reserve(bpy.types.Operator):
    bl_idname = "atelya.poser_de_la_reserve"
    bl_label = "Poser ce meuble de « Mes meubles »"
    ident: bpy.props.StringProperty()

    def execute(self, context):
        m = reserve().get(self.ident)
        nom, objet = objet_choisi()
        if m is None or objet is None:
            return {"CANCELLED"}
        racine, _vue = poser_d_apres_la_photo(nom, objet, fiche_de_la_reserve(m))
        servi_dans_ce_logement(self.ident)
        noter(f"meuble de « Mes meubles » posé : {m['nom']}", racine)
        return {"FINISHED"}


class ATELYA_OT_enregistrer(bpy.types.Operator):
    bl_idname = "atelya.enregistrer"
    bl_label = "Enregistrer"

    def execute(self, context):
        f = enregistrer()
        noter("enregistré")
        self.report({"INFO"}, f"Enregistré : {len(meubles())} meuble(s)")
        return {"FINISHED"}


class ATELYA_OT_fini(bpy.types.Operator):
    bl_idname = "atelya.fini"
    bl_label = "J'ai fini"
    bl_description = "Enregistre les meubles posés et ferme l'atelier"

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title="Fermer l'atelier ?",
                                                     message="Les meubles posés sont enregistrés.", confirm_text="J'ai fini")

    def execute(self, context):
        enregistrer()
        noter(f"fini ({(time.time() - _DEBUT) / 60:.1f} min dans l'atelier)")
        bpy.ops.wm.quit_blender()
        return {"FINISHED"}


class ATELYA_PT_panneau(bpy.types.Panel):
    # (18/12/2026) l'onglet ouvert d'office est « Outil » (Blender ne laisse pas un script choisir l'onglet) : le panneau y
    # prend place, en premier
    bl_label = "Atelya : atelier des meubles"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Tool"
    bl_order = 0

    def draw(self, context):
        wm, l = context.window_manager, self.layout
        if modifier.actif():
            modifier.dessiner(context, l)
            return
        ligne = l.row(align=True)
        ligne.scale_y = 1.3
        ligne.operator("atelya.enregistrer", icon="FILE_TICK")
        ligne.operator("atelya.fini", icon="CHECKMARK")
        n, c = len(cloisons.cloisons()), len(cuisines.rangees())
        l.label(text=f"{len(meubles()) - n - c} meuble(s) posé(s)" + (f", {n} cloison(s)" if n else "") + (f", {c} de cuisine" if c else ""))
        self.fabrication(l)
        depuis_la_photo = bool(wm.get("atelya_photo_vue"))
        if depuis_la_photo:
            self.photo(context, l)
            self.pieces_et_meubles(context, l)
        else:
            self.pieces_et_meubles(context, l)
            self.photo(context, l)

    def fabrication(self, l):
        """Où en est la fabrication : ce qui attend, ce que la dernière a donné."""
        attente, faits = a_fabriquer(), fabriques()
        lot = max((f.get("lot") or "" for f in faits.values()), default="")
        derniers = [(c, f) for c, f in faits.items() if lot and f.get("lot") == lot]
        if not attente and not derniers:
            return
        b = l.box()
        b.label(text="Fabrication d'après la photo", icon="MODIFIER")
        for c, f in derniers:
            if f.get("glb"):
                b.label(text=f"Fabriqué : {nom_du_meuble(c)}", icon="CHECKMARK")
                if len(f.get("versions") or []) > 1:
                    b.label(text=f"   la meilleure des {len(f['versions'])} : {f['photo'].replace('-', ' ')}")
            else:
                b.label(text=f"Raté : {nom_du_meuble(c)}", icon="CANCEL")
                b.label(text=f"   {f.get('raison') or 'la forme est fausse'}")
        for c in attente:
            b.label(text=f"En attente : {nom_du_meuble(c)}", icon="TIME")
        if attente:
            b.label(text="Rien ne tourne encore : le calcul part")
            b.label(text=f"à la fermeture, environ {minutes_de_fabrication(attente)} minutes.")
            ligne = b.row()
            ligne.scale_y = 1.3
            ligne.operator("atelya.fabriquer_maintenant", icon="PLAY")

    def pieces_et_meubles(self, context, l):
        wm = context.window_manager
        b = l.box()
        b.label(text="1. La pièce", icon="HOME")
        b.prop(wm, "atelya_piece", text="")
        b.operator("atelya.piece", icon="VIEW_PERSPECTIVE")
        b.operator("atelya.cloison", icon="MOD_BUILD")
        cuisines.dessiner_l_ajout(b)
        b = l.box()
        b.label(text="2. Choisir un meuble", icon="IMAGE_DATA")
        b.prop(wm, "atelya_sorte", text="")
        b.template_icon_view(wm, "atelya_modele", show_labels=True, scale=7.0, scale_popup=5.0)
        b.operator("atelya.poser", icon="ADD")
        if not (wm.get("atelya_photo_vue") and objet_choisi()[1]):  # (sinon le bouton est sous le meuble choisi)
            blendkit.bouton(b, depuis_la_liste=True)
        b = l.box()
        o = actif()
        cloison, cuisine = cloisons.est_une_cloison(o), cuisines.est_une_cuisine(o)
        b.label(text=f"3. {'La cloison choisie' if cloison else 'La cuisine choisie' if cuisine else 'Le meuble choisi'} : {o.name}" if o else "3. Cliquez un meuble posé", icon="OBJECT_DATA")
        col = b.column(align=True)
        col.enabled = o is not None
        col.operator("atelya.deplacer", icon="ORIENTATION_VIEW")
        ligne = col.row(align=True)
        ligne.operator("atelya.tourner", text="↺ 90°").degres = 90.0
        ligne.operator("atelya.tourner", text="↻ 90°").degres = -90.0
        ligne.operator("atelya.tourner", text="↺ 15°").degres = 15.0
        col.operator("atelya.tourner_souris", icon="DRIVER_ROTATIONAL_DIFFERENCE")
        if cloison:
            cloisons.dessiner_la_cloison(b)
        else:
            col.operator("atelya.coller", icon="SNAP_FACE")
            cloisons.dessiner_la_hauteur(b)
            cuisines.dessiner_pour_un_objet(b, o)
            if cuisine:
                cuisines.dessiner_la_cuisine(b, o)
            col = b.column(align=True)
            col.enabled = o is not None
            if not cuisine:
                ligne = col.row(align=True)
                ligne.operator("atelya.modifier", text="Modifier sur place", icon="GREASEPENCIL").isole = False
                ligne.operator("atelya.modifier", text="", icon="ZOOM_SELECTED").isole = True
            col.operator("atelya.enlever", icon="TRASH")
        blendkit.redressement(b, o)
        if o is not None and not cloison and not cuisine and dans_un_mur(o):
            b.label(text="Attention : il dépasse de la pièce", icon="ERROR")
        autre = touche_un_meuble(o) if o is not None else None
        if autre is not None:
            b.label(text=f"Attention : il touche « {autre.name} »", icon="ERROR")
        l.operator("ed.undo", text="Revenir en arrière", icon="LOOP_BACK")

    def photo(self, context, l):
        wm = context.window_manager
        b = l.box()
        b.label(text="4. Comparer à la photo du client", icon="CAMERA_DATA")
        b.prop(wm, "atelya_photo", text="")
        b.operator("atelya.photo", icon="HIDE_OFF")
        if wm.get("atelya_photo_vue"):  # (juste sous le bouton : NT ne l'avait pas vue plus bas, 19/12/2026)
            b.prop(wm, "atelya_contours")
        b.prop(wm, "atelya_transparence", text="Photo", slider=True)
        b.operator("atelya.photo_a_cote", icon="WINDOW")
        b = l.box()
        b.label(text="5. Ce meuble-là : 3 modèles proches", icon="EYEDROPPER")
        b.operator("atelya.cliquer", icon="RESTRICT_SELECT_OFF")
        if not wm.get("atelya_photo_vue"):
            b.label(text="(d'abord « Voir depuis la photo »)")
        message = wm.get("atelya_message") or ""
        if message:
            b.label(text=message, icon="INFO")
        nom, objet = objet_choisi()
        if objet is not None:
            c = next((c for c in contours_a_l_ecran.contours_de(nom) if c["numero"] == objet.get("numero")), None)
            if c is not None and c["etat"] != "net":
                b.label(text="Contour incomplet" if c["etat"] == "incomplet" else "Contour non lu : un rectangle", icon="INFO")
            ligne = b.row()
            ligne.label(text=f"Sur la photo : {objet.get('dit') or objet.get('categorie')}")
            vues = vues_de(nom, objet)
            oui = est_important(vues, importants())
            b.operator("atelya.important", text="Meuble important" if oui else "Meuble pas important (cocher)",
                       icon="CHECKBOX_HLT" if oui else "CHECKBOX_DEHLT")
            blendkit.bouton(b)  # (en haut, pour que NT écrive ses mots sans faire défiler : 21/12/2026)
            if len(vues) > 1:
                b.label(text=f"Retrouvé sur {len(vues)} photos :", icon="CAMERA_DATA")
            grille = b.grid_flow(row_major=True, columns=min(3, len(vues)), even_columns=True, align=True)
            for n, o in vues:
                if o.get("apercu"):
                    col = grille.column(align=True)
                    col.template_icon(icon_value=apercu(o["apercu"]), scale=5.5 if len(vues) == 1 else 4.0)
                    if len(vues) > 1:
                        col.label(text=n.replace("photo-", "photo "))
            b.label(text="Les 3 plus proches, toutes vues ensemble :" if len(vues) > 1 else "Les 3 plus proches :")
            grille = b.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
            for k, s in enumerate(objet.get("suggestions") or []):
                if k == 3:
                    b.label(text="D'après cette photo seule :")
                    grille = b.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
                col = grille.column(align=True)
                col.template_icon(icon_value=apercu(s["vignette"]), scale=5.5)
                t = s.get("taille") or [0, 0, 0]
                col.label(text=f"{t[0] * 100:.0f}×{t[2] * 100:.0f}")
                col.operator("atelya.poser_suggestion", text=f"Poser n°{k + 1}").rang = k
            fab = fabrique_de(nom, objet)
            if any(c in a_fabriquer() for c in cles_de(nom, objet)):
                b.operator("atelya.fabriquer", text="En attente de fabrication (annuler)", icon="CHECKBOX_HLT")
                b.label(text="Voir « Fabrication » en haut du panneau", icon="INFO")
            elif fab and fab.get("glb"):
                b.operator("atelya.poser_fabrique", icon="CHECKMARK")
            else:
                if fab:
                    b.label(text="La fabrication précédente a raté", icon="CANCEL")
                b.operator("atelya.fabriquer", text="Le fabriquer d'après les photos", icon="CHECKBOX_DEHLT")
                n = len(versions_de(nom, objet))
                b.label(text=f"{n} version{'s' if n > 1 else ''}, environ {MINUTES_PAR_VERSION * n + 2} minutes", icon="TIME")
            for avis in avis_de_fabrication(nom, objet):
                b.label(text=avis, icon="ERROR")
            b.separator()
            b.label(text="Recherche poussée (à la main) :")
            ligne = b.row(align=True)
            ligne.operator("atelya.recherche_poussee", text="3D Warehouse", icon="URL")
            ligne.operator("atelya.importer", text="Importer", icon="IMPORT")
            images = references()
            if images:
                if wm.get("atelya_reference") and wm.get("atelya_reference") == wm.get("atelya_objet"):
                    photo, fichier, seul = images[int(wm.get("atelya_reference_rang") or 0) % len(images)]
                    b.label(text=f"Image copiée ({photo.replace('-', ' ')}) :", icon="CHECKMARK")
                    b.template_icon(icon_value=apercu(str(fichier)), scale=5.0)
                    if not seul:
                        b.label(text="(contour non lu : un peu de décor)")
                    b.label(text="Sur le site : icône image de la")
                    b.label(text="barre de recherche, puis Ctrl+V")
                ligne = b.row(align=True)
                ligne.operator("atelya.reference_autre", text="Autre vue" if len(images) > 1 else "Copier l'image", icon="IMAGE_DATA")
                ligne.operator("atelya.copier_les_mots", icon="COPYDOWN")
                b.operator("atelya.dossier_des_images", icon="FILE_FOLDER")
            memes = [(i, m) for i, m in reserve().items() if m.get("categorie") == objet.get("categorie")]
            if memes:
                b.label(text="Dans mes meubles :")
                for i, m in memes[:4]:
                    ligne = b.row(align=True)
                    ligne.label(text=m["nom"][:34], icon="MESH_CUBE")
                    ligne.operator("atelya.poser_de_la_reserve", text="Poser").ident = i


CLASSES = (ATELYA_OT_piece, ATELYA_OT_poser, ATELYA_OT_deplacer, ATELYA_OT_tourner_souris, ATELYA_OT_tourner, ATELYA_OT_coller,
           ATELYA_OT_enlever, ATELYA_OT_photo, ATELYA_OT_photo_a_cote, ATELYA_OT_cliquer, ATELYA_OT_poser_suggestion, ATELYA_OT_fabriquer,
           ATELYA_OT_important, ATELYA_OT_fabriquer_maintenant, ATELYA_OT_poser_fabrique,
           ATELYA_OT_recherche_poussee, ATELYA_OT_reference_autre, ATELYA_OT_copier_les_mots, ATELYA_OT_dossier_des_images, ATELYA_OT_importer, ATELYA_OT_poser_de_la_reserve,
           ATELYA_OT_enregistrer, ATELYA_OT_fini, ATELYA_PT_panneau)


def surveiller():
    """Toutes les secondes : un meuble glissé ou tourné à la souris (touche G, R ou boutons) est noté dans les gestes, une fois
    qu'il s'est arrêté ; l'écran du panneau se redessine."""
    blendkit.surveiller()  # (un meuble BlenderKit arrivé est posé)
    if modifier.actif():  # (pendant une modification, le meuble est remplacé par sa copie de travail : rien à noter ni à enregistrer)
        return 1.0
    modifier.reparer()
    modifier.remettre_la_vue_perdue()
    for o in meubles():
        maintenant = (tuple(round(v, 3) for v in o.location), round(o.rotation_euler.z, 4))
        avant = _DERNIER.get(o.name)
        if avant is None:
            _DERNIER[o.name] = maintenant
        elif (tuple(round(v, 3) for v in avant[0]), round(avant[1], 4)) != maintenant:
            if o.get("_bouge") == str(maintenant):
                if not cuisines.est_une_cuisine(o) and (avant[0][:2], avant[1]) != (maintenant[0][:2], maintenant[1]) \
                        and cuisines.trous_de(o, avant[0]):
                    cuisines.encastrer(o, avant[0])  # un évier déplacé : la découpe du plan le suit
                noter("glissé ou tourné", o)
                o["_bouge"] = ""
            else:
                o["_bouge"] = str(maintenant)
    enregistrer_tout_seul()
    return 1.0


def amenager_l_ecran():
    """Au lancement, avec l'écran : la vue 3D seule, en grand, le panneau ouvert, la base verrouillée."""
    w = bpy.context.window_manager.windows[0]
    s = bpy.data.scenes.get(SCENE_DE_TRAVAIL)
    if s is not None:
        w.scene = s
    aires = [a for a in w.screen.areas if a.type == "VIEW_3D"]
    if not aires:
        a = max(w.screen.areas, key=lambda a: a.width * a.height)
        a.type = "VIEW_3D"
        aires = [a]
    a = max(aires, key=lambda a: a.width * a.height)
    region = next(r for r in a.regions if r.type == "WINDOW")
    try:
        if not w.screen.show_fullscreen:  # (une maquette enregistrée en plein écran s'y rouvre : le demander encore l'en sortirait)
            with bpy.context.temp_override(window=w, area=a, region=region):
                bpy.ops.screen.screen_full_area(use_hide_panels=False)
    except Exception as e:
        print("atelier : écran plein impossible :", e)
    w = bpy.context.window_manager.windows[0]
    for a in w.screen.areas:
        if a.type == "VIEW_3D":
            sp = a.spaces.active
            sp.show_region_ui = True
            sp.show_region_toolbar = False  # les outils de Blender : le panneau Atelya suffit
            sp.shading.type = "MATERIAL"  # les vraies couleurs des matières et des meubles (textures limitées à 1024 points)
            sp.overlay.show_floor = False
            sp.overlay.show_axis_x = sp.overlay.show_axis_y = False
            sp.overlay.show_cursor = False
            sp.overlay.show_relationship_lines = False
            sp.overlay.show_extras = False  # ni appareils photo ni lampes dessinés en traits
            p = piece_par_id(bpy.context.window_manager.atelya_piece) or (pieces()[0] if pieces() else None)
            if p is not None:
                with bpy.context.temp_override(window=w, area=a):
                    bpy.ops.atelya.piece()
    return None


def capturer():
    w = bpy.context.window_manager.windows[0]
    a = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    wm = bpy.context.window_manager
    p = piece_par_id("sejour_1")
    if p is not None and wm.get("_capture_faite") is None:
        wm.atelya_piece = "sejour_1"
        cat = ATELIER["catalogue"]
        with bpy.context.temp_override(window=w, area=a):
            bpy.ops.atelya.piece()
        if "--objet" not in ARGS:
            poser("canape", cat["canape"]["modeles"][0], p)
            coller_au_mur(actif())
        wm["_capture_faite"] = 1
        return 3.0
    if wm.get("_capture_faite") == 1 and "photo-07" in ATELIER.get("photos", {}):
        wm.atelya_photo = ARGS[ARGS.index("--objet") + 1].split("|")[0] if "--objet" in ARGS else "photo-07"
        with bpy.context.temp_override(window=w, area=a):
            bpy.ops.atelya.photo()
        wm["atelya_objet"] = (ARGS[ARGS.index("--objet") + 1] if "--objet" in ARGS else "photo-07|2")  # (comme si NT avait cliqué le canapé de la photo : celui fabriqué le 18/12)
        wm["_capture_faite"] = 2
        return 3.0
    with bpy.context.temp_override(window=w):
        bpy.ops.screen.screenshot(filepath=str(CAPTURE))
    bpy.ops.wm.quit_blender()
    return None


def preparer_la_scene():
    s = bpy.data.scenes.get(SCENE_DE_TRAVAIL)
    if s is not None and bpy.context.window is not None:
        bpy.context.window.scene = s
    for scene in bpy.data.scenes:
        scene.render.use_simplify = True
        scene.render.simplify_subdivision = 0  # (rien de subdivisé dans la base)
        for nom in ("texture_limit", "texture_limit_render"):
            if hasattr(scene.render, nom):
                setattr(scene.render, nom, LIMITE_TEXTURE)
    collection_des_meubles()
    verrouiller_la_base()


def enregistrer_les_classes():
    wm = bpy.types.WindowManager
    wm.atelya_piece = bpy.props.EnumProperty(name="Pièce", items=items_pieces)
    wm.atelya_sorte = bpy.props.EnumProperty(name="Sorte de meuble", items=items_sortes)
    wm.atelya_modele = bpy.props.EnumProperty(name="Meuble", items=items_modeles)
    wm.atelya_photo = bpy.props.EnumProperty(name="Photo", items=items_photos)
    wm.atelya_transparence = bpy.props.FloatProperty(name="Photo", min=0.0, max=1.0, default=0.5, update=changer_transparence)
    contours_a_l_ecran.brancher(globals())
    contours_a_l_ecran.enregistrer_les_classes()
    cloisons.brancher(globals())
    cloisons.enregistrer_les_classes()
    cuisines.brancher(globals())
    cuisines.enregistrer_les_classes()
    blendkit.brancher(globals())
    blendkit.enregistrer_les_classes()
    modifier.brancher(globals())
    modifier.enregistrer_les_classes()
    for c in CLASSES:
        bpy.utils.register_class(c)


# ------------------------------------------------------------------------------------------- l'essai de Claude, sans écran

def rendre_essai(s):
    with bpy.context.temp_override(scene=s):
        r = bpy.ops.render.render(write_still=True)
    print("rendu", s.render.filepath, r, flush=True)


def essai():
    """Les gestes essayés sans écran ; images de contrôle (vue de dessus de la pièce, vue depuis une photo) dans ESSAI."""
    ESSAI.mkdir(parents=True, exist_ok=True)
    ATELIER["_gestes_essai"] = str(ESSAI / "gestes-essai.json")
    Path(ATELIER["_gestes_essai"]).unlink(missing_ok=True)
    preparer_la_scene()
    s = bpy.data.scenes[SCENE_DE_TRAVAIL]
    bpy.context.window_manager  # (sans écran : la scène active est celle du fichier)
    cat = ATELIER["catalogue"]
    bilan = {"pieces": [p["id"] for p in pieces()], "sortes": len(cat), "poses": []}
    plan = [("sejour_1", "canape", True, 0), ("sejour_1", "table_basse", False, 0), ("sejour_1", "fauteuil", True, 1),
            ("chambre_1", "lit", True, 0), ("chambre_1", "commode", True, 0), ("cuisine_1", "table", False, 0)]
    for pid, sorte, au_mur, k in plan:
        p = piece_par_id(pid)
        if p is None or sorte not in cat:
            continue
        t0 = time.time()
        o = poser(sorte, cat[sorte]["modeles"][k], p)
        if sorte == "fauteuil":
            o.location.x += 1.0
        if au_mur:
            coller_au_mur(o)
            if sorte == "fauteuil":
                tourner(o, 30)
        bpy.context.view_layer.update()
        autre = touche_un_meuble(o)
        bilan["poses"].append({**etat(o), "secondes": round(time.time() - t0, 1), "dans_un_mur": dans_un_mur(o),
                               "touche": autre.name if autre else None,
                               "taille": [round(o["largeur"], 2), round(o["profondeur"], 2), round(o["hauteur"], 2)]})
    enregistrer(ESSAI / "meubles-poses-essai.json")
    # images de contrôle : rendu rapide (Workbench, textures)
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.color_type = "TEXTURE"
    s.display.shading.light = "STUDIO"
    s.render.image_settings.file_format = "PNG"
    for pid in ("sejour_1", "chambre_1", "cuisine_1"):
        p = piece_par_id(pid)
        if p is None:
            continue
        cacher_le_dessus(True)
        for c in CACHES_EN_VUE_DU_DESSUS:
            if bpy.data.collections.get(c):
                bpy.data.collections[c].hide_render = True
        xs, ys = [q[0] for q in p["contour"]], [q[1] for q in p["contour"]]
        donnees = bpy.data.cameras.get("Atelya_Dessus") or bpy.data.cameras.new("Atelya_Dessus")
        cam = bpy.data.objects.get("Atelya_Dessus") or bpy.data.objects.new("Atelya_Dessus", donnees)
        if cam.name not in s.collection.objects:
            s.collection.objects.link(cam)
        donnees.type, donnees.ortho_scale = "ORTHO", max(max(xs) - min(xs), max(ys) - min(ys)) + 1.0
        cam.location = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 8.0)
        cam.rotation_euler = (0.0, 0.0, 0.0)
        s.camera = cam
        s.render.resolution_x = s.render.resolution_y = 700
        s.render.filepath = str(ESSAI / f"dessus-{pid}.png")
        rendre_essai(s)
    for c in CACHES_EN_VUE_DU_DESSUS:
        if bpy.data.collections.get(c):
            bpy.data.collections[c].hide_render = False
    for nom, f in ATELIER["photos"].items():
        if f.get("piece") in ("sejour_1", "chambre_1"):
            camera_photo(nom)
            s.render.resolution_percentage = 60
            s.render.filepath = str(ESSAI / f"vue-{nom}.png")
            rendre_essai(s)
    (ESSAI / "bilan-essai.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ESSAI FINI", json.dumps(bilan, ensure_ascii=False))


def essai_des_suggestions():
    """Sans écran : pour chaque photo, chaque meuble lu reçoit sa première suggestion, posée d'après la photo ; vue rendue
    depuis l'appareil de la photo (à fondre avec la photo pour juger les places), puis les meubles sont retirés."""
    ESSAI.mkdir(parents=True, exist_ok=True)
    ATELIER["_gestes_essai"] = str(ESSAI / "gestes-suggestions.json")
    Path(ATELIER["_gestes_essai"]).unlink(missing_ok=True)
    preparer_la_scene()
    s = bpy.data.scenes[SCENE_DE_TRAVAIL]
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.color_type = "TEXTURE"
    s.display.shading.light = "STUDIO"
    s.render.image_settings.file_format = "PNG"
    bilan = {}
    for nom in sorted(ATELIER["photos"]):
        poses = []
        for o in objets_des_photos().get(nom, []):
            if not o.get("suggestions"):
                continue
            t0 = time.time()
            racine, vue = poser_d_apres_la_photo(nom, o, o["suggestions"][0])
            poses.append({"numero": o.get("numero"), "sorte": o.get("categorie"), "place_vue": vue,
                          "secondes": round(time.time() - t0, 2), **etat(racine)})
        camera_photo(nom)
        s.render.resolution_percentage = 100
        s.render.filepath = str(ESSAI / f"suggestions-{nom}.png")
        rendre_essai(s)
        for r in meubles():
            enlever(r, geste=False)
        bilan[nom] = poses
    (ESSAI / "bilan-suggestions.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ESSAI FINI", sum(len(v) for v in bilan.values()), "meubles posés")


if __name__ == "__main__":
    enregistrer_les_classes()
    if ESSAI is not None and "--suggestions" in ARGS:
        essai_des_suggestions()
    elif ESSAI is not None:
        essai()
    else:
        if CAPTURE is not None:  # l'essai de Claude n'écrit rien dans les fichiers de NT
            ATELIER["_gestes_essai"] = str(CAPTURE.with_suffix(".gestes.json"))
        preparer_la_scene()
        n = reprendre()
        f = poser_les_fabriques()
        for o in bpy.context.selected_objects:  # rien de choisi à l'ouverture (sinon Blender montre son onglet « Item »)
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
        print(f"atelier : {len(pieces())} pièce(s), {n} meuble(s) repris, {f} meuble(s) fabriqué(s) posé(s)")
        bpy.app.timers.register(amenager_l_ecran, first_interval=0.5)
        enregistrer_tout_seul()  # (l'état de départ)
        bpy.app.timers.register(surveiller, first_interval=2.0, persistent=True)
        if CAPTURE is not None:  # (essai de Claude) l'écran tel que NT le verra, puis fermeture
            bpy.app.timers.register(capturer, first_interval=8.0)
