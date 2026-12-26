"""Script lu par Blender : fait une image par caméra de la maquette.

Le « rendu », c'est le calcul de l'image : Blender suit le trajet de la
lumière (moteur Cycles), depuis le soleil et les lampes jusqu'à la caméra.
Plus on suit de rayons (les « échantillons »), plus l'image est propre ;
un « débruiteur » nettoie ensuite le grain qui reste.

Utilisation (lancé par moteur/construire.py) :
    blender -b --factory-startup maquette.blend --python rendre.py -- dossier_images echantillons pourcentage [scène]

La scène (facultative) : le nom d'un éclairage (poser_eclairages.py), par exemple « 2 Jour voilé » ; sinon la scène active.
"""

import json
import math
import sys
import time
from pathlib import Path

import bpy


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1:]
    dossier, echantillons, pourcentage = arguments[:3]
    # 4e argument facultatif : le nom de la scène (un éclairage, voir poser_eclairages.py) ; sinon la scène active
    scene = bpy.data.scenes[arguments[3]] if len(arguments) > 3 else bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = int(echantillons)
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = int(pourcentage)
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.sample_clamp_indirect = 10.0  # B2-4 : pas de points blancs isolés (« lucioles ») dans les reflets
    print(f"Calcul sur : {choisir_processeur(scene)}")

    # LE BLANC DES MURS DU LOGEMENT (moteur/blanc_vise.py, 10/12/2026) : la clarté et la teinte des murs blancs de ses photos,
    # réglées à l'image ; sinon la clarté de l'éclairage et un blanc neutre
    blanc_f = Path(dossier).resolve().parent / "blanc-vise.json"
    if scene.get("jour") and blanc_f.is_file():
        vise = json.loads(blanc_f.read_text(encoding="utf-8"))
        scene["clarte_murs"] = float(vise["clarte_murs"])
        scene["teinte_visee"] = [float(v) for v in vise["teinte_visee"]]
        print(f"Blanc des murs visé : clarté {scene['clarte_murs']:.3f}, teinte {tuple(round(v, 3) for v in scene['teinte_visee'])}")
    cameras = sorted((o for o in scene.objects if o.type == "CAMERA"), key=lambda o: o.name)
    reglages_des_vues = {}  # par vue : l'exposition, la balance des blancs et la part de l'image où l'on voit du blanc
    for camera in cameras:
        debut = time.time()
        scene.camera = camera
        masquer = set(camera.get("masquer", []))
        for collection in scene.collection.children:
            collection.hide_render = collection.name in masquer
        largeur, hauteur = camera.get("format", (1600, 1000))
        scene.render.resolution_x, scene.render.resolution_y = largeur, hauteur
        nom = camera.name.removeprefix("Vue_")
        ouvrir_portes(json.loads(camera.get("portes", "[]")))
        if scene.get("jour"):
            exposition, blanc = reglage_de_photographe(scene, Path(dossier))
            appliquer_reglage(scene, exposition, blanc)
            print(f"Réglage {nom} : exposition {exposition:+.2f}, blanc {tuple(round(v, 3) for v in blanc)}")
            reglages_des_vues[nom] = {"exposition": round(exposition, 3), "blanc": [round(v, 4) for v in blanc],
                                      "part_de_blanc": round(float(scene.get("part_de_blanc", 1.0)), 4)}
        regler_la_vue(scene)
        scene.render.filepath = str(Path(dossier).resolve() / f"vue-{nom}.png")
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True, scene=scene.name)
        print(f"Image {scene.render.filepath} en {time.time() - debut:.0f} s")

    ouvrir_portes([])
    for collection in scene.collection.children:
        collection.hide_render = False
    (Path(dossier).resolve() / "reglages-des-vues.json").write_text(json.dumps(reglages_des_vues, indent=1), encoding="utf-8")


_ORIGINES: dict = {}  # battants tournés : leur place d'origine (nom de l'objet → matrice)


def ouvrir_portes(portes: list) -> int:
    """Les portes ouvertes pour une vue (moteur/cinema/navigation.portes_pour_une_photo, les mêmes que dans le film) : le
    battant et ses poignées pivotent de `angle_deg` (sens trigonométrique du plan) autour du gond. Les portes ouvertes pour
    la vue précédente sont d'abord remises à leur place. Rend le nombre de pièces tournées."""
    from mathutils import Matrix

    for nom, origine in _ORIGINES.items():
        objet = bpy.data.objects.get(nom)
        if objet is not None:
            objet.matrix_world = origine
    _ORIGINES.clear()
    def autour(centre, degres: float):
        x, y = (float(v) for v in centre[:2])
        return Matrix.Translation((x, y, 0.0)) @ Matrix.Rotation(math.radians(degres), 4, "Z") @ Matrix.Translation((-x, -y, 0.0))

    n = 0
    for p in portes:
        if "gond" not in p:
            continue  # un passage sans porte : rien ne tourne
        # gonds mis à l'autre bout (moteur/cinema/navigation._passer_les_gonds) : une porte dessinée fait d'abord un demi-tour sur
        # place ; la poignée de la porte plate passe de l'autre côté du battant
        sur_place = autour(p["demi_tour"], 180.0) if p.get("demi_tour") else Matrix.Identity(4)
        glisse = Matrix.Translation((*(float(v) for v in p.get("glisser_poignee") or (0.0, 0.0)), 0.0))
        tours = {"battant": autour(p["gond"], float(p["angle_deg"])) @ sur_place}
        tours["poignee"] = tours["battant"] @ glisse
        second = p.get("second") or p  # l'autre battant d'une porte à deux battants tourne sur ses gonds à lui
        tours["second"] = autour(second["gond"], float(second["angle_deg"])) @ sur_place
        for objet in bpy.data.objects:
            if objet.name.startswith((f"{p['id']}__battant", f"{p['id']}__poignee")):
                _ORIGINES[objet.name] = objet.matrix_world.copy()
                quoi = "second" if "__battant_second" in objet.name else "poignee" if "__poignee" in objet.name else "battant"
                objet.matrix_world = tours[quoi] @ objet.matrix_world
                n += 1
    return n


def regler_la_vue(scene) -> int:
    """La VUE PAR LES FENÊTRES (poser_vue_dehors.py, 3/12/2026) : sa clarté affichée est celle de la photo quelle que soit
    l'exposition de la caméra (comme dans le film) : sa force annule l'exposition et la balance des blancs de cette image."""
    v = scene.view_settings
    k = 2.0 ** (-float(v.exposure))
    blanc = tuple(v.curve_mapping.white_level) if v.use_curve_mapping else (1.0, 1.0, 1.0)
    n = 0
    for m in bpy.data.materials:
        noeud = m.node_tree.nodes.get("force") if m.name.startswith("Vue_dehors_") and m.node_tree else None
        if noeud is not None:
            noeud.outputs[0].default_value = (k * blanc[0], k * blanc[1], k * blanc[2], 1.0)
            n += 1
    return n


# PAS de contraste ajouté à la pellicule (essayé le 7/12/2026, essais n16 à n19, « AgX - Medium High Contrast », retiré) :
# il rendait les murs blancs, mais fonçait les sols à l'ombre des meubles (famille « sol » −0,5, note égale). Les photos des
# clients sont claires ET peu contrastées : on éclaircit donc seulement (clarte_murs, moteur/eclairages.py).
def appliquer_reglage(scene, exposition: float, blanc) -> None:
    """Exposition et balance des blancs (la couleur des murs devient le blanc) enregistrées dans la scène."""
    scene.view_settings.exposure = exposition
    scene.view_settings.use_curve_mapping = True
    courbes = scene.view_settings.curve_mapping
    courbes.white_level = blanc
    courbes.update()


CLARTE_MURS = 0.80  # clarté (linéaire) visée pour les murs et plafonds blancs, sans éclairage posé : celle du jour voilé
# (moteur/eclairages.py : des murs aussi clairs que sur les photos des clients ; 0,55 jusqu'au 7/12/2026)
# Le plafond de l'exposition : 9 depuis le 7/12/2026 (avant : 6). Mesuré sur les essais n15 et n16 : dans les maquettes MEUBLÉES,
# l'exposition voulue butait sur 6 pour 7 images sur 11 d'app-001 et 3 sur 9 d'app-005 (n15), puis pour presque toutes avec
# la clarté des photos (n16 : app-001 8 sur 11, app-005 8 sur 9, app-004 3 sur 13) : ces images restaient plus sombres que
# voulu, sans rien dire. Une pièce meublée demande environ 1,5 cran de plus que la même pièce vide. Le plafond ne doit
# arrêter que la pièce sans lumière du tout (l'image reste noire, moteur/calibrage_sols.EXPOSITION_AU_BOUT l'écarte).
EXPOSITION_MIN, EXPOSITION_MAX = -12.0, 9.0
FORCE_BALANCE = 0.7  # la balance des blancs corrige 70 % de la teinte des murs : il reste un peu de la chaleur de la lumière
# (7/12/2026) MOINS ON VOIT DE BLANC, MOINS ON S'Y FIE : quand les murs et plafonds blancs couvrent moins que cette part de
# l'image, la correction est réduite d'autant. Salle d'eau d'app-001 (faïence partout, un mur rouge, une bande de mur blanc
# de quelques pour cent, rosie par le mur d'en face) : la balance valait (1,85 ; 0,79 ; 0,61) contre (1,13 à 1,26 ; 0,95 ;
# 0,71 à 0,89) dans les autres pièces, et toute l'image sortait BLEUE (faïence bleu pâle, mur rouge devenu rose).
PART_DE_BLANC_SURE = 0.20
# … et l'EXPOSITION non plus ne se règle pas sur ce peu de blanc seul (7/12/2026) : dans la même salle d'eau, VIDE, le seul
# mur blanc visible est celui de la fenêtre, à contre-jour ; réglée sur lui, l'exposition partait au maximum et tout ce que
# la fenêtre éclaire sortait délavé (mur rouge devenu rose). L'exposition ne dépasse alors pas celle qui amène les parties
# CLAIRES de l'image entière (ce centile de sa clarté) à la clarté voulue pour les murs blancs.
CLAIR_DE_L_IMAGE = 75
MARGE_DE_L_IMAGE = 0.5  # … à un demi-diaphragme près (essai du 7/12 : sans marge, la salle d'eau sortait terne à côté de sa photo)
# … et la BALANCE DES BLANCS, là où le blanc manque, se règle pour le reste sur la couleur moyenne de l'image entière, à
# moitié (un appareil photo fait de même : « en moyenne, une image est grise »). Salle d'eau toute carrelée d'app-002 (1 % de
# blanc) : sans cela, la lumière qui rebondit de carreau beige en carreau beige donnait une pièce rose orangé.
FORCE_IMAGE_ENTIERE = 0.5
# … mais « en moyenne, une image est grise » est FAUX dans une pièce vraiment colorée (7/12/2026, salle d'eau d'app-001 :
# faïence beige, sol gris chaud, un mur rouge ; le peu de mur blanc visible est le mur de la fenêtre, à contre-jour, éclairé
# par le seul rebond du mur rouge d'en face : blanc mesuré (1,78 ; 0,81 ; 0,63), image entière (1,92 ; 0,77 ; 0,57), et la
# faïence beige sortait bleu pâle, le sol gris-bleu). Un photographe, là, sort sa CARTE GRISE : une petite boule blanche mate
# posée devant l'appareil prend la couleur de la LUMIÈRE qui arrive là (rebonds colorés compris), pas celle des surfaces.
# Quand on voit trop peu de blanc, c'est elle qui règle la balance des blancs.
PREFIXE_PEAU = "peau__"  # le nom des peaux de mur (peinture, faïence) posées par moteur/habillage.py
BLANC_DES_MURS = "mur_blanc"  # la peinture des murs sans revêtement (moteur/blender/materiaux.py)
# (13/12/2026) UN PLACARD BÂTI COMPTE COMME UN MUR dans la photo d'essai, comme un mur peint : sa façade est du mur pour
# l'appareil. Avant, il était découpé de la photo d'essai : il cachait le coin sombre d'un mur, les murs restants étaient
# plus clairs en médiane, et toute la vue était exposée plus bas. Essai n70, app-002 photo 11, quand le placard blanc est
# entré dans la base : exposition 3,6 au lieu de 4,0, mur voisin sorti (191, 189, 184) pour (208, 205, 201) sur la photo
# (il valait (200, 198, 193) sans le placard).
COMME_UN_MUR = "comme_un_mur"  # la marque posée sur un placard bâti ou une porte de placard BLANC (poser_meubles.py)
PEINTS_COMME_UN_MUR = ("Facade_", "Corps_", "Porte_de_placard_")  # ses matières peintes (sur_mesure.py, equipements.py) …
PAS_PEINTS = ("Porte_de_placard_jeu", "Porte_de_placard_bouton")  # … sauf le jeu sombre autour d'une porte et son bouton


def peint_comme_un_mur(o) -> bool:
    """Cet objet est-il une pièce PEINTE d'un placard bâti ou d'une porte de placard (ni poignée, ni miroir, ni jeu) ?"""
    if o.parent is None or not o.parent.get(COMME_UN_MUR):
        return False
    noms = [m.name for m in o.data.materials if m is not None]
    return bool(noms) and all(n.startswith(PEINTS_COMME_UN_MUR) and not n.startswith(PAS_PEINTS) for n in noms)
RAYON_CARTE_M = 0.10
DISTANCE_CARTE_M = 0.8  # devant l'appareil ; à mi-chemin de ce qu'il regarde si c'est plus près


def reglage_de_photographe(scene, dossier: Path) -> tuple[float, tuple[float, float, float]]:
    """B2-4 : comme un photographe, on fait d'abord une petite photo d'essai et on y regarde les murs et plafonds blancs.

    - l'EXPOSITION : on règle la clarté pour que ces murs aient la clarté voulue (la médiane : une tache de soleil ou une
      fenêtre ne compte pas plus qu'un coin d'ombre) ;
    - la BALANCE DES BLANCS : la lumière qui rebondit sur un parquet orangé teinte les murs en rose ; on mesure leur couleur
      et on la ramène presque au blanc, sans toucher au reste (le parquet garde sa couleur, à peu près).
    Pour ne mesurer que les murs et plafonds, tout le reste est « découpé » de la photo d'essai (il éclaire toujours) ; un
    mur peint ou carrelé y compte comme un mur blanc (voir plus bas : sa peau prend la peinture blanche le temps de l'essai),
    et de même la façade d'un placard bâti ou d'une porte de placard (peint_comme_un_mur).
    Quand on voit trop peu de blanc (moins de PART_DE_BLANC_SURE de l'image), une seconde photo d'essai, entière, borne
    l'exposition (voir CLAIR_DE_L_IMAGE)."""
    import numpy as np

    blancs = {"Murs", "Plafonds"}
    # (11/12/2026) LES MURS PEINTS OU CARRELÉS COMPTENT COMME S'ILS ÉTAIENT BLANCS. Un appareil règle sa clarté sur la LUMIÈRE
    # de la pièce, pas sur la couleur de ses murs. Avant, la peau d'un mur peint (habillage : « peau__… », rangée avec les
    # menuiseries) était découpée de la photo d'essai : dans une vue remplie par un mur de couleur il ne restait presque pas
    # de blanc, et l'exposition se réglait sur les parties claires de l'image entière, c'est-à-dire sur la fenêtre et son
    # voilage à contre-jour. Essai n59, app-006 photo 02, quand le mur du séjour est devenu rose saumon : blanc sur 4 % de
    # l'image au lieu de 26 %, exposition 3,2 au lieu de 4,5, sol sorti (140, 117, 96) pour (194, 158, 127) sur la photo.
    # Pour la photo d'essai seulement, ces peaux prennent donc la peinture blanche des murs et sont mesurées avec eux.
    peinture = bpy.data.materials.get(BLANC_DES_MURS)
    peaux = [o for c in scene.collection.children if c.name not in blancs for o in c.objects
             if o.type == "MESH" and (o.name.startswith(PREFIXE_PEAU) or peint_comme_un_mur(o))] if peinture else []
    noms_des_peaux = {o.name for o in peaux}
    decoupes = [o for c in scene.collection.children if c.name not in blancs for o in c.objects
                if o.type == "MESH" and o.name not in noms_des_peaux]
    habits = [(o, list(o.data.materials)) for o in peaux]
    try:
        for o, matieres in habits:
            for k in range(len(matieres)):
                o.data.materials[k] = peinture
        pixels = _photo_d_essai(scene, dossier, decoupes, par_carres=True)
    finally:
        for o, matieres in habits:
            for k, m in enumerate(matieres):
                o.data.materials[k] = m
    murs = pixels[pixels[:, 3] > 0.5, :3]
    poids = np.array([0.2126, 0.7152, 0.0722])
    clarte = float(scene.get("clarte_murs", CLARTE_MURS))  # chaque éclairage a sa clarté visée (poser_eclairages.py)
    sans_mur = len(murs) < MURS_MIN  # (presque) aucun mur blanc dans l'image (salle d'eau toute carrelée d'app-002) : l'image
    # ENTIÈRE règle seule l'exposition, la carte grise la balance des blancs (plus bas) ; essai n18 du 7/12/2026 : sans cela
    # l'exposition restait à zéro et la pièce sortait sombre
    luminance = murs @ poids
    exposition = float(EXPOSITION_MAX) if sans_mur else float(np.log2(clarte / max(float(np.median(luminance)), 1e-9)))
    part = 0.0 if sans_mur else len(murs) / max(len(pixels), 1)  # la part de l'image où l'on voit du mur ou du plafond blanc

    def teinte_de(points, clartes):
        """La couleur des points « ordinaires » (entre le 20e et le 90e centile de clarté : ni coins sombres ni taches de
        soleil), ramenée à une clarté de 1 : (1, 1, 1) pour du blanc pur."""
        bas, haut = np.percentile(clartes, [20, 90])
        ordinaires = points[(clartes >= bas) & (clartes <= haut)]
        couleur = ordinaires.mean(axis=0) if len(ordinaires) else points.mean(axis=0)
        return couleur / max(float(couleur @ poids), 1e-9)

    teinte = np.ones(3) if sans_mur else teinte_de(murs, luminance)
    if part < PART_DE_BLANC_SURE:  # trop peu de blanc : on regarde aussi l'image ENTIÈRE, comme le fait un appareil photo
        entiere = _photo_d_essai(scene, dossier, [], par_carres=True)
        tout = entiere[entiere[:, 3] > 0.5, :3]
        if len(tout) >= 20:
            clartes = tout @ poids
            clair = float(np.percentile(clartes, CLAIR_DE_L_IMAGE))
            exposition = min(exposition, float(np.log2(clarte / max(clair, 1e-9))) + MARGE_DE_L_IMAGE)
            carte = _photo_de_la_carte_grise(scene, dossier)
            if len(carte) >= 20:
                teinte = teinte_de(carte, carte @ poids)
            else:  # (la boule n'a pas pu être vue : appareil collé à un mur)
                confiance = part / PART_DE_BLANC_SURE
                teinte = confiance * teinte + (1 - confiance) * (1 + FORCE_IMAGE_ENTIERE * (teinte_de(tout, clartes) - 1))
        elif sans_mur:  # ni mur ni rien d'autre dans l'image : aucun réglage
            return 0.0, (1.0, 1.0, 1.0)
        else:
            teinte = 1 + (part / PART_DE_BLANC_SURE) * (teinte - 1)
    exposition = float(np.clip(exposition, EXPOSITION_MIN, EXPOSITION_MAX))
    # (10/12/2026) la balance ramène les murs vers la teinte des murs blancs des PHOTOS du logement, pas vers un blanc neutre ;
    # (11/12) la teinte visée est donnée EN ENTIER (avant : à 70 %, comme le reste de la balance : le crème d'app-006 visé
    # (1,12 ; 0,97 ; 0,92) sortait presque gris, (199, 195, 193) pour (221, 210, 197) sur la photo)
    cible = np.asarray(scene.get("teinte_visee", (1.0, 1.0, 1.0)), float)
    blanc = (1 + float(scene.get("force_balance", FORCE_BALANCE)) * (teinte - 1)) / cible
    scene["part_de_blanc"] = part  # rangé avec les réglages de la vue (reglages-des-vues.json) : moteur/calibrage_sols.py
    blanc = blanc / float(blanc @ poids)
    return exposition, tuple(float(v) for v in blanc)


def _photo_de_la_carte_grise(scene, dossier: Path):
    """La « carte grise » du photographe : une petite boule blanche mate posée devant l'appareil, photographiée seule (tout
    le reste est découpé de l'image mais éclaire toujours). Rend ses pixels (rouge, vert, bleu) : la couleur de la lumière
    qui arrive devant l'appareil. La boule est retirée ensuite."""
    import bmesh
    import numpy as np
    from mathutils import Vector

    camera = scene.camera
    origine = camera.matrix_world.translation.copy()
    regard = (camera.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))).normalized()
    touche, lieu, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), origine, regard)
    distance = min(DISTANCE_CARTE_M, 0.5 * (lieu - origine).length) if touche else DISTANCE_CARTE_M
    maillage = bpy.data.meshes.new("carte_grise")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=min(RAYON_CARTE_M, 0.4 * distance))
    bm.to_mesh(maillage)
    bm.free()
    matiere = bpy.data.materials.new("carte_grise")
    matiere.use_nodes = True
    peau = next(n for n in matiere.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for nom, valeur in (("Base Color", (0.8, 0.8, 0.8, 1.0)), ("Roughness", 1.0), ("Specular IOR Level", 0.0)):
        if nom in peau.inputs:
            peau.inputs[nom].default_value = valeur
    maillage.materials.append(matiere)
    boule = bpy.data.objects.new("carte_grise", maillage)
    boule.location = origine + regard * distance
    scene.collection.objects.link(boule)
    try:
        autres = [o for c in scene.collection.children for o in c.objects if o.type == "MESH"]
        pixels = _photo_d_essai(scene, dossier, autres)
    finally:
        bpy.data.objects.remove(boule)
        bpy.data.meshes.remove(maillage)
        bpy.data.materials.remove(matiere)
    return pixels[pixels[:, 3] > 0.5, :3]


# LA PHOTO D'ESSAI SE LIT PAR PETITS CARRÉS (7/12/2026). Elle est petite et granuleuse (peu de rayons, pas de débruiteur) :
# dans une pièce éclairée à travers des rideaux, la plupart de ses points n'ont reçu AUCUN rayon de lumière (noir pur) et
# quelques-uns en ont reçu beaucoup. La médiane des POINTS valait alors presque zéro (chambre meublée d'app-001 : 0,0008
# quand le quart le plus clair valait 0,02) et l'exposition partait au plafond : image brûlée dès que le plafond a été
# relevé (essai n17), image trop claire de façon cachée avant (plafond à 6). On fait donc d'abord la MOYENNE de chaque
# carré de COTE_CARRE points (elle ne dépend pas du grain), puis on raisonne sur les carrés comme avant sur les points.
COTE_CARRE = 6
RAYONS_D_ESSAI = 64  # (avant : 16)
MURS_MIN = 6  # carrés de mur en dessous desquels on ne règle rien


def en_carres(pixels, largeur: int, cote: int = COTE_CARRE):
    """Les pixels (N, 4 : rouge, vert, bleu, transparence) d'une image de `largeur` colonnes → un point par carré de `cote`
    pixels : la moyenne de ses pixels opaques, transparence 1 si la moitié au moins du carré est opaque, 0 sinon."""
    import numpy as np

    hauteur = len(pixels) // max(largeur, 1)
    if largeur < cote or hauteur < cote:
        return pixels
    image = pixels[:hauteur * largeur].reshape(hauteur, largeur, 4)[:hauteur // cote * cote, :largeur // cote * cote]
    blocs = image.reshape(hauteur // cote, cote, largeur // cote, cote, 4).swapaxes(1, 2).reshape(-1, cote * cote, 4)
    opaque = blocs[..., 3] > 0.5
    nombre = opaque.sum(axis=1)
    moyenne = (blocs[..., :3] * opaque[..., None]).sum(axis=1) / np.maximum(nombre, 1)[:, None]
    return np.column_stack([moyenne, (nombre >= cote * cote / 2).astype(float)])


def _photo_d_essai(scene, dossier: Path, decoupes: list, par_carres: bool = False):
    """Une petite photo d'essai (valeurs brutes, avant tout réglage de couleur), les objets `decoupes` découpés de l'image
    (ils éclairent toujours) : ses pixels (rouge, vert, bleu, transparence ; 0 = découpé ou fond). `par_carres` : un point
    par carré de COTE_CARRE pixels (voir plus haut)."""
    import numpy as np

    reglages = (scene.render.resolution_percentage, scene.cycles.samples, scene.cycles.use_denoising,
                scene.render.image_settings.file_format, scene.view_settings.exposure, scene.render.film_transparent)
    mode_avant = scene.render.image_settings.color_mode
    for o in decoupes:
        o.is_holdout = True
    scene.render.film_transparent = True  # le fond et les objets découpés ne comptent pas
    scene.render.resolution_percentage = max(5, reglages[0] // 5)
    scene.cycles.samples = RAYONS_D_ESSAI
    scene.cycles.use_denoising = False
    scene.render.image_settings.file_format = "OPEN_EXR"  # valeurs brutes, avant tout réglage de couleur
    scene.render.image_settings.color_mode = "RGBA"  # la transparence repère les murs (sans elle : tout compterait, image brûlée)
    scene.view_settings.exposure = 0.0
    essai = dossier.resolve() / "_essai_exposition.exr"
    scene.render.filepath = str(essai)
    try:
        bpy.ops.render.render(write_still=True, scene=scene.name)
        image = bpy.data.images.load(str(essai))
        pixels = np.array(image.pixels[:], dtype=float).reshape(-1, 4)
        if par_carres:
            pixels = en_carres(pixels, int(image.size[0]))
        bpy.data.images.remove(image)
    finally:
        essai.unlink(missing_ok=True)
        for o in decoupes:
            o.is_holdout = False
        (scene.render.resolution_percentage, scene.cycles.samples, scene.cycles.use_denoising,
         scene.render.image_settings.file_format, _, scene.render.film_transparent) = reglages
        scene.render.image_settings.color_mode = mode_avant
    return pixels


def choisir_processeur(scene) -> str:
    """Utilise la carte graphique si Blender en trouve une (Metal sur Mac), sinon le processeur."""
    reglages = bpy.context.preferences.addons["cycles"].preferences
    # CUDA avant OptiX : sur le PC (pilote NVIDIA 555.97), le module OptiX de Blender 5.2 ne se charge pas et ferait tout échouer.
    for type_ in ("METAL", "CUDA", "OPTIX", "HIP", "ONEAPI"):
        try:
            reglages.compute_device_type = type_
        except TypeError:
            continue  # ce type n'existe pas sur cette machine
        reglages.get_devices()
        cartes = [d for d in reglages.devices if d.type == type_]
        if cartes:
            for d in reglages.devices:
                d.use = d.type == type_
            scene.cycles.device = "GPU"
            return f"carte graphique ({type_} : {', '.join(d.name for d in cartes)})"
    scene.cycles.device = "CPU"
    return "processeur"


if __name__ == "__main__":  # lancé par Blender (--python) ; importé par un autre script : rien ne démarre
    main()
