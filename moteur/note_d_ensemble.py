r"""LA NOTE D'ENSEMBLE D'ATELYA (4/12/2026) : UNE note sur 100 par logement, la seule qui dise si le produit avance.

Pourquoi (analyse du 4/12/2026, CLAUDE.md § 000) : chaque étape avait son petit juge (plus de cent outils de mesure) ; chacun
progressait pendant que le logement vu par un client ne bougeait pas. Il faut UNE note, la même pour tous les logements, qui
regarde ce que NT regarde : pour chaque photo du client, l'image de la maquette prise du même endroit.

Méthode, pour chaque photo placée :
1. LA RÉFÉRENCE = la lecture de la photo (moteur/lecture_photos.objets_lus : chaque objet, sa sorte, son rectangle ; les « faux »
   et les doublons retirés, les objets ajoutés par la lecture compris). Ce n'est plus le détecteur (moteur/fidelite_photos.py,
   qui ne voyait ni rideaux ni baignoires) : la lecture existe pour toutes les photos depuis le 30/11/2026.
2. LA MAQUETTE = ses objets projetés dans l'appareil de la photo (rectangles) ET son image rendue par Blender du même endroit.
3. Par objet lu, mis en paire avec l'objet de la maquette de même sorte qui le recouvre le mieux :
   présent ? à sa place et à sa taille (recouvrement des rectangles) ? de sa couleur (la découpe de la photo contre le cœur du
   rectangle dans le rendu) ? ressemblant (œil DINOv2 : le morceau de la photo contre le morceau du rendu) ?
4. LE FOND : le sol et chaque mur que l'appareil voit d'après le plan (rayons lancés sur le plan), hors des objets : couleur de
   la photo contre couleur du rendu, et pour le sol le relief du motif.
5. EN TROP : un objet de la maquette que la photo ne montre pas pèse dans la note (à demi : la lecture peut avoir oublié).
Les gros objets comptent plus (poids = racine de la part de l'image). Note = 100 × somme(poids × note) / somme(poids), par
famille (meubles, cuisine, salle d'eau, accrochés, ouvertures, décor, sol, murs) et pour le logement.

À savoir : la place de l'appareil compte (une photo mal placée fait baisser la note : c'est aussi un défaut du produit) ; la
sorte vient de la lecture des deux côtés (elle n'est donc pas notée) ; place, taille, couleur et ressemblance sont mesurées
sur l'IMAGE, sans passer par ce qu'Atelya croit. Le juge est lui-même contrôlé (outils/atelya/note_d_ensemble.py controler).
"""
from __future__ import annotations

import math

import numpy as np

from moteur import fidelite_photos as fp

VERSION = "0.8.8"  # 0.8.8 (18/12/2026) : le même juge, regardant app-004 photo 06 depuis l'appareil que NT a repris à l'écran le 18/12 (séance 2026-12-16b ; app-006 photo 02 rendue inchangée) ; ne plus comparer aux notes du 0.8.7. 0.8.7 (16/12/2026) : le même juge, regardant depuis les appareils que NT a REPRIS à l'écran (app-001 photo 12, app-002 photos 12 et 13, app-005 photo 08 : pc/verification/reprendre_des_appareils.py), l'écran peignant désormais tout le logement vu de l'appareil (vrais murs, côtés ouverts, pièces voisines) ; ne plus comparer aux notes du 0.8.6. 0.8.6 (15/12/2026) : un objet qui tient au moins VU_DE_PRES (3 %) de l'IMAGE compte même si la plus grande partie de lui est hors du cadre (le battant entrouvert d'une porte, gonds à côté du photographe : app-002 photos 12 et 13) ; et les deux photos dont NT n'a que POINTÉ la place (app-002, 08 et 13) sont regardées depuis cette place (appareils-du-juge.json, « places_pointees ») ; la maquette de n80 renotée ainsi (essai n84). 0.8.5 (14/12/2026) : le juge ne change pas, mais chaque appareil réglé à l'écran est regardé dans sa POSE FINE quand elle existe (appareils-verifies\<logement>\appareils-du-juge.json, pc/verification/appareils_du_juge.py : l'appareil réglé affiné par Atelya sans quitter sa place, 40 cm et 15° au plus, gardé s'il colle à la photo ; calculé une fois sur n80 puis figé) : réglés à l'œil, les appareils tombaient à 10-35 px des murs de la photo (chantier 59) ; n80 renoté de là (essai n83). 0.8.4 (14/12/2026) : le juge ne change pas, mais la maquette est RENDUE ET NOTÉE DEPUIS LES APPAREILS RÉGLÉS À L'ÉCRAN de vérification quand ils existent (outils/atelya/note_d_ensemble.VERIFIES) : mal placé par Atelya seul, un appareil faisait regarder le juge ailleurs (chantier 81) ; n73 renoté de cette place (essai n76). 0.8.3 (12/12/2026) : une pièce SURÉLEVÉE (marches) : le sol se cherche à sa vraie hauteur et les meubles de cette pièce montent avec lui, comme dans la maquette ; rien ne change pour un logement sans pièce surélevée (n61, n67 et n68 renotés : mêmes notes). 0.8.2 (11/12/2026) : fenêtres et rideaux situés LÀ OÙ LA MAQUETTE LES POSE (côté pièce : cadre à 5 cm derrière la face intérieure, rideaux devant elle, ramassés si la fenêtre est ouverte), plus sur l'axe du mur : des rideaux présents étaient comptés absents quand le mur est épais et vu de biais. 0.8.1 (10/12/2026 au soir) : les CHEMINÉES jugées de nouveau (NT : « je rajouterais à cela les cheminées, que tu peux laisser ») ; les radiateurs non. 0.8.0 (10/12/2026 au soir) : SOL, MURS, OUVERTURES SEULEMENT (NT : « arrête de meubler, aussi dans la salle de bain, les cuisines ; la base, qui est sol, mur, plafond, fenêtre, porte ») : la cuisine, la salle d'eau, les cheminées et les radiateurs ne sont plus jugés ; leur rectangle lu sur la photo sert encore à retirer du fond ce qu'ils cachent. 0.7.1 (10/12/2026) : le fond (sol, murs) n'est plus caché que par les objets de la PHOTO : un objet de la maquette en trop ou mal placé ne protège plus le sol et les murs qu'il bouche (le volume bleu d'app-001, trop gros, cachait tout le sol de la photo 03 : la photo valait 81 bouchée, 73 dégagée). 0.7.0 (10/12/2026) : LA BASE SEULE (NT : « ne t'embête plus à mettre des meubles par défaut, fais juste les bases ») : seuls comptent le bâti (cuisine, salle d'eau, cheminées, radiateurs), les ouvertures (fenêtres, portes, rideaux), le sol et les murs ; les meubles, les objets accrochés et le décor de la photo ne servent plus qu'à ne pas juger le fond qu'ils cachent. 0.6.0 (9/12/2026) : 0.6.0 (9/12/2026) : LA STRUCTURE ET LES PLACES (NT : « la fidélité, pour moi, c'est la forme ; le meuble réel sera ce que nous mettrons dedans ») : un meuble compte par sa présence, sa place et sa taille, plus par sa couleur ni sa ressemblance (chantier 40). 0.5.1 (7/12/2026) : une fenêtre dont le cadre est lu a ce cadre pour rectangle (moteur/lecture_photos.fenetres_par_leur_cadre)

PRESENT = fp.PRESENT  # recouvrement à partir duquel la maquette « a » l'objet
PLACE_PLEINE = 0.6  # recouvrement à partir duquel la place et la taille sont justes
POIDS_CLARTE = 0.5  # la clarté compte à demi dans un écart de couleur (l'éclairage de la maquette n'est pas celui de la photo)
ECART_NUL = 30.0  # écart de couleur (CIELAB) à partir duquel la note de couleur est 0
EN_TROP = 0.5  # poids d'un objet en trop (la lecture n'est pas la vérité entière)
PAS = 6  # un rayon tous les PAS pixels pour le fond
FOND_MIN = 0.004  # part de l'image en dessous de laquelle un morceau de fond n'est pas jugé
MARGE_FOND = 0.04  # les rectangles des objets sont élargis de cette part avant d'être retirés du fond
# ressemblance : cosinus de l'œil DINOv2 ramené entre 0 et 1. Bornes MESURÉES le 4/12/2026 sur 240 objets de cinq logements :
# le meuble de la photo contre SON meuble de la maquette, médiane 0,59 (découpes) et 0,69 (rectangles) ; contre un meuble de la
# MÊME SORTE pris dans un autre logement 0,43 et 0,47 (le zéro : « un meuble quelconque de sa sorte ») ; contre une autre sorte
# 0,24 et 0,26 ; le même meuble vu sur deux photos (le plafond) 0,69 en rectangles. Les découpes (le meuble seul, sans le sol ni
# le mur de la pièce) sont la mesure la plus honnête : elles servent dès que les deux existent.
COS = {"decoupes": (0.40, 0.80), "rectangles": (0.47, 0.85)}

FAMILLES = {"canape": "meubles", "fauteuil": "meubles", "chaise": "meubles", "table": "meubles", "lit": "meubles",
            "rangement": "meubles", "cuisine": "cuisine", "electromenager": "cuisine", "evier": "cuisine",
            "baignoire": "salle d'eau", "douche": "salle d'eau", "wc": "salle d'eau", "lavabo": "salle d'eau",
            "luminaire": "accrochés", "tableau": "accrochés", "miroir": "accrochés", "television": "accrochés",
            "lampe": "accrochés", "baie": "ouvertures", "porte": "ouvertures", "rideaux": "ouvertures",
            "tapis": "décor", "plante": "décor", "cheminee": "cheminées", "radiateur": "équipements"}
# LES FAMILLES JUGÉES (0.7.0) : celles de la BASE. Un objet lu d'une autre famille (meubles, accrochés, décor) n'est plus noté :
# la chaîne ne pose plus de meubles par défaut (NT, 10/12/2026) ; son rectangle sert encore à retirer du fond ce qu'il cache.
ORDRE = ("cheminées", "ouvertures", "sol", "murs")  # (0.8.1) ; 0.8.0 sans les cheminées ; jusqu'au 0.7.1 : cuisine, salle d'eau, bâti
# parts de la note d'un objet présent : (présence, place, couleur, ressemblance)
PARTS = {"baie": (0.5, 0.5, 0.0, 0.0), "porte": (0.5, 0.5, 0.0, 0.0), "rideaux": (0.5, 0.2, 0.3, 0.0)}
PARTS_DEFAUT = (0.5, 0.5, 0.0, 0.0)  # jusqu'au 0.5.1 : (0.30, 0.20, 0.15, 0.35), couleur et ressemblance comprises


# ---------------------------------------------------------------- 1. la référence : ce que la lecture dit de la photo
def sorte_du_banc(sorte_lue: str | None) -> str | None:
    """La sorte jugée d'un objet lu (None : pas jugé — « autre », applique, passe-plat…)."""
    if sorte_lue in ("fenetre", "porte_fenetre"):
        return "baie"
    if sorte_lue in ("porte", "rideaux"):
        return sorte_lue
    if sorte_lue == "evier":
        return "evier"
    return fp.SORTE_DU_MEUBLE.get(sorte_lue or "")


def objets_de_reference(lus: list[dict], largeur: int, hauteur: int) -> list[dict]:
    """Les objets jugés d'une photo d'après sa lecture (`lus` : moteur.lecture_photos.objets_lus)."""
    sortie = []
    for o in lus:
        sorte = sorte_du_banc(o.get("sorte"))
        b = [max(0.0, float(o["boite"][0])), max(0.0, float(o["boite"][1])), min(float(largeur), float(o["boite"][2])),
             min(float(hauteur), float(o["boite"][3]))]
        if sorte is None or (b[2] - b[0]) * (b[3] - b[1]) < fp.SURFACE_MIN * largeur * hauteur:
            continue
        sortie.append({"numero": o["numero"], "sorte": sorte, "lue": o.get("sorte"), "boite": b, "couleur_dite": o.get("couleur_dite")})
    return sortie


# ---------------------------------------------------------------- 2. la maquette vue de la même place
def _pan_de_mur(a, t, s0: float, s1: float, haut: float) -> np.ndarray:
    """Les points d'un rectangle debout contre un mur : de s0 à s1 le long du mur (départ a, direction t), du sol à `haut`."""
    return np.array([(*(a + t * s), z) for s in np.linspace(s0, s1, 5) for z in np.linspace(0.0, haut, 5)])


def rideaux_de_la_maquette(logement: dict) -> list[dict]:
    """Les rideaux des fenêtres habillées, COMME LA LECTURE LES COMPTE (juge 0.5) : un élément par PAN de rideau épais (à
    gauche, à droite : moteur/pans_rideaux.py) et un pour le VOILAGE (toute la baie). Avant, un seul rectangle par fenêtre : la
    lecture d'une photo donne un rectangle par pan, un pan sur deux était donc « absent » et l'autre « mal placé ».

    (0.8.2, 11/12/2026) LÀ OÙ LA MAQUETTE LES ACCROCHE : du côté de la pièce, devant la face intérieure du mur, à leur écart
    du mur ; ramassés sur les côtés quand la fenêtre est construite ouverte (moteur.collisions.fenetres_habillees et nappes,
    les mêmes règles que moteur.habillage.rideaux_du_plan). Avant, ils étaient situés sur l'AXE du mur : pour un mur de 40 cm
    vu de biais, 36 cm d'écart, soit 50 à 100 pixels ; des rideaux présents étaient comptés « absents » (app-004 photo 03,
    app-005 photo 06) et d'autres recevaient une note de place qu'ils ne méritaient pas (app-004 photo 01)."""
    from moteur import collisions

    sortie = []
    for fenetre in collisions.fenetres_habillees(logement):
        o = fenetre["ouverture"]
        for nappe in collisions.nappes(fenetre):
            nom = "voilage" if "cote" not in nappe else "debut" if nappe["cote"] < 0 else "fin"
            r = nappe["rect"]
            pts = _pan_de_mur(r.c, r.e1, -r.h1, r.h1, float(nappe["z"][1]))
            sortie.append({"id": f"{o['id']}__rideaux_{nom}", "sorte": "rideaux", "categorie": "rideaux", "points": pts,
                           "centre": (float(pts[:, 0].mean()), float(pts[:, 1].mean())), "mur": o["mur"]})
    return sortie


def vers_le_cadre(o: dict, mur: dict, logement: dict) -> np.ndarray:
    """Le déplacement (x, y) de l'axe du mur au CADRE d'une fenêtre tel que la maquette le pose (0.8.2) : 5 cm derrière la
    face intérieure quand une pièce n'est que d'un côté du mur, sinon au milieu du mur (moteur.habillage._fenetre et
    _cotes_dans_une_piece, mêmes mesures). Une porte reste dans l'axe."""
    from moteur import habillage

    a, b = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
    L = float(np.linalg.norm(b - a))
    if o.get("type") == "porte" or L < 1e-6 or mur.get("epaisseur") is None:
        return np.zeros(2)
    t = (b - a) / L
    n = np.array([-t[1], t[0]])  # vers la gauche du mur
    ep = float(mur["epaisseur"])
    c = a + t * (float(o["position"]) + float(o["largeur"]) / 2)
    contours = [p["contour"] for p in logement.get("pieces", []) if p.get("contour")]
    gauche, droite = (any(habillage._dans(tuple(c + s * n * (ep / 2 + plus)), contour) for plus in habillage.SONDES_PIECE for contour in contours)
                      for s in (1, -1))
    if gauche == droite:
        return np.zeros(2)
    return (1 if gauche else -1) * max(0.0, ep / 2 - habillage.RETRAIT_FENETRE - habillage.PROFONDEUR_CADRE / 2) * n


def battants_ouverts(logement: dict, portes_ouvertes: list[dict] | None) -> list[dict]:
    """Les VANTAUX des portes ouvertes pour cette photo (fiche des appareils : « portes_ouvertes », gonds et angle) : sur une
    photo, « une porte » est souvent son vantail ouvert, que le passage dans le mur ne représente pas (juge 0.5)."""
    murs = {m["id"]: m for m in logement.get("murs", [])}
    ouvertures = {o["id"]: o for o in logement.get("ouvertures", [])}
    sortie = []
    for p in portes_ouvertes or []:
        o = ouvertures.get(p.get("id"))
        if o is None or o.get("mur") not in murs or "gond" not in p:
            continue
        a, b = np.asarray(murs[o["mur"]]["debut"], float), np.asarray(murs[o["mur"]]["fin"], float)
        t = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
        gond = np.asarray(p["gond"], float)
        bords = [a + t * float(o["position"]), a + t * (float(o["position"]) + float(o["largeur"]))]
        ferme = max(bords, key=lambda q: float(np.linalg.norm(q - gond))) - gond  # le vantail fermé : du gond à l'autre bord
        angle = math.radians(float(p.get("angle_deg") or 0.0))
        ouvert = np.array([ferme[0] * math.cos(angle) - ferme[1] * math.sin(angle), ferme[0] * math.sin(angle) + ferme[1] * math.cos(angle)])
        longueur = float(np.linalg.norm(ouvert))
        if longueur < 1e-6:
            continue
        pts = _pan_de_mur(gond, ouvert / longueur, 0.0, longueur, float(o.get("hauteur") or 2.04))
        sortie.append({"id": f"{o['id']}__vantail", "sorte": "porte", "categorie": "porte", "points": pts,
                       "centre": (float(pts[:, 0].mean()), float(pts[:, 1].mean())), "mur": o["mur"]})
    return sortie


def elements_de_la_maquette(logement: dict) -> list[dict]:
    """Meubles et ouvertures (moteur/fidelite_photos) + les rideaux des fenêtres habillées + l'évier distingué du lavabo.
    (0.8.2) Les fenêtres et leurs rideaux sont situés là où la maquette les pose, du côté de la pièce (vers_le_cadre,
    rideaux_de_la_maquette), plus sur l'axe du mur."""
    elements = fp.elements_de_la_maquette(logement)
    murs = {m["id"]: m for m in logement.get("murs", [])}
    ouvertures = {o["id"]: o for o in logement.get("ouvertures", [])}
    for e in elements:
        if e["categorie"] == "evier":
            e["sorte"] = "evier"
        if e["sorte"] == "baie" and e["id"] in ouvertures:
            d = vers_le_cadre(ouvertures[e["id"]], murs[e["mur"]], logement)
            if d.any():
                e["points"] = e["points"] + np.array([d[0], d[1], 0.0])
                e["centre"] = (e["centre"][0] + float(d[0]), e["centre"][1] + float(d[1]))
    elements.extend(rideaux_de_la_maquette(logement))
    return elements


DEVANT_MIN = 0.12  # part des points d'un volume qui doit tomber dans le cadre pour qu'il compte…
# … sauf s'il tient au moins cette part de l'IMAGE (0.8.6, 15/12/2026) : tout près de l'appareil, un objet peut couvrir tout un
# bord de l'image alors que la plus grande partie de lui est hors du cadre (app-002, salle de bains, photos 12 et 13 : le
# battant de la porte entrouverte, gonds à côté du photographe, tient 15 à 25 % de l'image avec 4 à 7 points sur 91 dedans)
VU_DE_PRES = 0.03
COUVERT_MIN = 0.3  # part d'un rectangle de cuisine couverte par ceux de l'autre côté pour qu'il soit « présent »
PROCHE = 1.0  # un objet « présent mais décalé » : son centre est à moins d'une taille d'objet de celui de la photo
EN_BLOC = ("cuisine",)  # sortes jugées en bloc : les meubles de cuisine se touchent, leurs rectangles ne vont pas par paires


def rectangle_vu(points: np.ndarray, cam, largeur: int, hauteur: int) -> list[float] | None:
    """Le rectangle qu'un volume occupe dans l'image, MÊME s'il passe en partie derrière l'appareil ou hors du cadre (un
    linéaire de cuisine longé par le photographe : moteur.fidelite_photos.rectangle_dans_la_photo le rejetait)."""
    from moteur.camera_photo import axes

    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    r = points - np.array([x, y, z])
    prof = r @ vue
    devant = prof > 0.15
    if devant.sum() < 3:
        return None
    u = u0 + f * (r[devant] @ droite) / prof[devant]
    v = v0 - f * (r[devant] @ haut) / prof[devant]
    dedans = (u >= 0) & (u < largeur) & (v >= 0) & (v < hauteur)
    c = [max(0.0, float(u.min())), max(0.0, float(v.min())), min(float(largeur), float(u.max())), min(float(hauteur), float(v.max()))]
    surface = max(0.0, c[2] - c[0]) * max(0.0, c[3] - c[1])
    if dedans.sum() < DEVANT_MIN * len(points) and (dedans.sum() < 3 or surface < VU_DE_PRES * largeur * hauteur):
        return None
    if surface < fp.SURFACE_MIN * largeur * hauteur:
        return None
    return c


def objets_de_la_maquette(logement: dict, cam, largeur: int, hauteur: int, elements=None, murs=None) -> list[dict]:
    """Ce que la maquette montre depuis la place d'une photo : {id, sorte, categorie, boite}."""
    elements = elements_de_la_maquette(logement) if elements is None else elements
    murs = fp._murs_et_trous(logement) if murs is None else murs
    sortie = []
    for e in elements:
        if fp.cache_par_un_mur(cam[:2], e["centre"], murs, sauf=e["mur"]):
            continue
        boite = rectangle_vu(e["points"], cam, largeur, hauteur)
        if boite is not None:
            sortie.append({"id": e["id"], "sorte": e["sorte"], "categorie": e["categorie"], "boite": boite})
    return sortie


def _couvert(boite, autres: list, forme: tuple[int, int], pas: int = 4) -> float:
    """La part d'un rectangle couverte par la réunion d'autres rectangles."""
    carte = np.zeros((forme[0] // pas + 1, forme[1] // pas + 1), bool)
    for b in autres:
        carte[int(b[1] / pas):int(math.ceil(b[3] / pas)), int(b[0] / pas):int(math.ceil(b[2] / pas))] = True
    morceau = carte[int(boite[1] / pas):int(math.ceil(boite[3] / pas)), int(boite[0] / pas):int(math.ceil(boite[2] / pas))]
    return float(morceau.mean()) if morceau.size else 0.0


def apparier(photo: list[dict], maquette: list[dict], forme: tuple[int, int] = (4000, 6000)) -> None:
    """Comme moteur.fidelite_photos.apparier, avec l'évier et le lavabo qui peuvent former une paire, et les sortes EN_BLOC
    (meubles de cuisine) jugées par recouvrement de leurs réunions : « paire » vaut alors "bloc"."""
    fam = lambda s: "ouverture" if s in ("baie", "porte") else "vasque" if s in ("evier", "lavabo") else s
    for o in (*photo, *maquette):
        o["paire"], o["recouvrement"] = None, 0.0
    candidats = sorted(((fp.recouvrement(p["boite"], m["boite"]), i, j) for i, p in enumerate(photo) for j, m in enumerate(maquette)
                        if fam(p["sorte"]) == fam(m["sorte"]) and p["sorte"] not in EN_BLOC), reverse=True)
    for r, i, j in candidats:
        if r < PRESENT:
            break
        if photo[i]["paire"] is None and maquette[j]["paire"] is None:
            photo[i]["paire"], maquette[j]["paire"] = j, i
            photo[i]["recouvrement"] = maquette[j]["recouvrement"] = round(r, 3)
    # PRÉSENT MAIS DÉCALÉ (0.3.0) : le miroir posé 50 cm à côté de sa place était compté « absent » ET « en trop » ; l'œil
    # voit « le miroir est là, mal placé ». Les restants de même sorte, de taille comparable, dont les centres sont à moins
    # d'une taille d'objet, forment une paire : présence acquise, note de place 0 (le recouvrement reste sous PRESENT).
    def ecart(a, b):
        ta, tb = (math.sqrt(max(1e-9, (c[2] - c[0]) * (c[3] - c[1]))) for c in (a, b))
        if not 1 / 3 <= ta / tb <= 3:
            return None
        return math.hypot((a[0] + a[2] - b[0] - b[2]) / 2, (a[1] + a[3] - b[1] - b[3]) / 2) / max(ta, tb)

    proches = sorted((e, i, j) for i, p in enumerate(photo) for j, m in enumerate(maquette)
                     if p["paire"] is None and m["paire"] is None and fam(p["sorte"]) == fam(m["sorte"]) and p["sorte"] not in EN_BLOC
                     and (e := ecart(p["boite"], m["boite"])) is not None and e <= PROCHE)
    for e, i, j in proches:
        if photo[i]["paire"] is None and maquette[j]["paire"] is None:
            photo[i]["paire"], maquette[j]["paire"] = j, i
            photo[i]["recouvrement"] = maquette[j]["recouvrement"] = round(fp.recouvrement(photo[i]["boite"], maquette[j]["boite"]), 3)
            photo[i]["decale"] = maquette[j]["decale"] = True
    for sorte in EN_BLOC:
        vus, poses = [p for p in photo if p["sorte"] == sorte], [m for m in maquette if m["sorte"] == sorte]
        for groupe, autres in ((vus, poses), (poses, vus)):
            for o in groupe:
                o["recouvrement"] = round(_couvert(o["boite"], [a["boite"] for a in autres], forme), 3)
                o["paire"] = "bloc" if o["recouvrement"] >= COUVERT_MIN else None


# ---------------------------------------------------------------- 3. les couleurs
def lab(rgb) -> np.ndarray:
    import cv2

    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(1, -1, 3) / 255.0, cv2.COLOR_RGB2Lab)[0]


def ecart_de_couleur(a, b) -> float:
    d = lab(a)[0] - lab(b)[0]
    return float(math.sqrt((POIDS_CLARTE * d[0]) ** 2 + d[1] ** 2 + d[2] ** 2))


def note_de_couleur(a, b) -> float | None:
    if a is None or b is None:
        return None
    return max(0.0, 1.0 - ecart_de_couleur(a, b) / ECART_NUL)


def coeur(rgb: np.ndarray, boite, part: float = 0.5):
    """La couleur médiane du cœur d'un rectangle (la moitié centrale de chaque côté)."""
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = (float(v) for v in boite)
    dx, dy = (x1 - x0) * (1 - part) / 2, (y1 - y0) * (1 - part) / 2
    x0, y0, x1, y1 = max(0, int(x0 + dx)), max(0, int(y0 + dy)), min(w, int(math.ceil(x1 - dx))), min(h, int(math.ceil(y1 - dy)))
    if x1 - x0 < 2 or y1 - y0 < 2:
        return None
    return [float(v) for v in np.median(rgb[y0:y1, x0:x1, :3].reshape(-1, 3), axis=0)]


def note_de_ressemblance(cosinus: float | None, mode: str = "rectangles") -> float | None:
    if cosinus is None:
        return None
    bas, haut = COS[mode]
    return float(min(1.0, max(0.0, (cosinus - bas) / (haut - bas))))


# ---------------------------------------------------------------- 4. le fond : sol et murs vus d'après le plan
def carte_du_fond(logement: dict, cam, largeur: int, hauteur: int, pas: int = PAS) -> np.ndarray:
    """Pour un point de l'image tous les `pas` pixels, ce que le regard touche d'après le plan : -1 rien, -2 le sol, -3 le
    plafond, -4 une ouverture (porte, fenêtre), sinon le numéro du mur (indice dans logement["murs"])."""
    from moteur.camera_photo import axes

    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    us, vs = np.arange(pas / 2, largeur, pas), np.arange(pas / 2, hauteur, pas)
    U, V = np.meshgrid(us, vs)
    d = vue[None, None, :] + ((U - u0) / f)[..., None] * droite[None, None, :] - ((V - v0) / f)[..., None] * haut[None, None, :]
    dx, dy, dz = d[..., 0], d[..., 1], d[..., 2]
    hsp = float(logement.get("hauteur_sous_plafond", 2.5))
    meilleur = np.full(U.shape, np.inf)
    carte = np.full(U.shape, -1, np.int32)
    from moteur.niveaux import toucher_le_sol

    t_sol = toucher_le_sol(logement, x, y, z, dx, dy, dz)  # (12/12/2026) le sol d'une pièce surélevée est à sa hauteur
    with np.errstate(divide="ignore", invalid="ignore"):
        t_plafond = np.where(dz > 1e-6, (hsp - z) / dz, np.inf)
    trous: dict[str, list] = {}
    for o in logement.get("ouvertures", []):
        bas = float(o.get("allege", 0.0) or 0.0)
        trous.setdefault(o.get("mur"), []).append((float(o["position"]), float(o["position"]) + float(o["largeur"]), bas,
                                                   bas + float(o["hauteur"])))
    for k, m in enumerate(logement.get("murs", [])):
        a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        e = b - a
        L = float(np.linalg.norm(e))
        if L < 1e-6:
            continue
        den = dx * e[1] - dy * e[0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = ((a[0] - x) * e[1] - (a[1] - y) * e[0]) / den
            s = ((a[0] - x) * dy - (a[1] - y) * dx) / den
        zt = z + t * dz
        haut_mur = float(m.get("hauteur") or hsp)
        touche = (np.abs(den) > 1e-9) & (t > 0.05) & (s >= 0) & (s <= 1) & (zt >= 0) & (zt <= haut_mur) & (t < meilleur)
        if not touche.any():
            continue
        sorte = np.full(U.shape, k, np.int32)
        for s0, s1, z0, z1 in trous.get(m["id"], []):
            sorte[(s * L >= s0) & (s * L <= s1) & (zt >= z0) & (zt <= z1)] = -4
        carte[touche] = sorte[touche]
        meilleur[touche] = t[touche]
    sol = t_sol < meilleur
    carte[sol] = -2
    meilleur[sol] = t_sol[sol]
    plafond = t_plafond < meilleur
    carte[plafond] = -3
    return carte


def _sans_les_rectangles(forme: tuple[int, int], boites: list, pas: int, marge: float) -> np.ndarray:
    """Vrai là où aucun rectangle (élargi) ne passe, à l'échelle de la carte du fond."""
    libre = np.ones(forme, bool)
    for b in boites:
        dx, dy = (b[2] - b[0]) * marge, (b[3] - b[1]) * marge
        x0, y0 = max(0, int((b[0] - dx) / pas)), max(0, int((b[1] - dy) / pas))
        x1, y1 = int(math.ceil((b[2] + dx) / pas)), int(math.ceil((b[3] + dy) / pas))
        libre[y0:y1, x0:x1] = False
    return libre


def relief(gris: np.ndarray, masque: np.ndarray) -> float | None:
    """Le relief du motif dans un morceau d'image : l'écart-type de la clarté une fois le dégradé de lumière retiré."""
    import cv2

    if masque.sum() < 30:
        return None
    g = gris.astype(np.float32)
    k = max(3, int(round(0.03 * g.shape[1])) | 1)
    poids = cv2.blur(masque.astype(np.float32), (k, k))
    lisse = cv2.blur(g * masque, (k, k)) / np.maximum(poids, 1e-3)
    return float(np.std((g - lisse)[masque & (poids > 0.6)])) if (masque & (poids > 0.6)).sum() >= 30 else None


def juger_le_fond(photo: np.ndarray, rendu: np.ndarray, carte: np.ndarray, boites: list, pas: int = PAS) -> list[dict]:
    """Le sol et chaque mur vus par l'appareil, hors des objets : {"sorte": "sol" | "murs", "mur", "poids", "note", …}."""
    import cv2

    petit = lambda im: cv2.resize(im[:, :, :3], (carte.shape[1], carte.shape[0]), interpolation=cv2.INTER_AREA)
    p, r = petit(photo), petit(rendu)
    libre = _sans_les_rectangles(carte.shape, boites, pas, MARGE_FOND)
    noyau = np.ones((3, 3), np.uint8)
    sortie = []
    for valeur in sorted(set(np.unique(carte).tolist()) - {-1, -3, -4}):
        masque = cv2.erode(((carte == valeur) & libre).astype(np.uint8), noyau).astype(bool)
        part = float(masque.mean())
        if part < FOND_MIN:
            continue
        cp, cr = np.median(p[masque], axis=0), np.median(r[masque], axis=0)
        note = note_de_couleur(cp, cr)
        d = {"sorte": "sol" if valeur == -2 else "murs", "mur": None if valeur == -2 else int(valeur), "poids": math.sqrt(part),
             "couleur_photo": [int(v) for v in cp], "couleur_rendu": [int(v) for v in cr], "ecart": round(ecart_de_couleur(cp, cr), 1)}
        if valeur == -2:
            gp, gr = (cv2.cvtColor(im, cv2.COLOR_RGB2GRAY) for im in (p, r))
            a, b = relief(gp, masque), relief(gr, masque)
            if a is not None and b is not None:
                d["relief"] = [round(a, 2), round(b, 2)]
                note = note * (0.6 + 0.4 * (min(a, b) + 1.0) / (max(a, b) + 1.0))  # le motif module la couleur (seul, il ne vaut rien)
        d["note"] = round(float(note), 3)
        sortie.append(d)
    return sortie


# ---------------------------------------------------------------- 5. une photo, puis le bilan
def juger_une_photo(lus: list[dict], logement: dict, cam, photo: np.ndarray, rendu: np.ndarray, masques: dict | None = None,
                    cosinus=None, elements=None, murs=None, portes_ouvertes: list[dict] | None = None) -> dict:
    """`photo` et `rendu` : images RVB de même taille. `masques` : {numéro: masque de la découpe sûre}. `cosinus(photo, boîte
    de la photo, rendu, boîte du rendu, masque de la photo)` rend {"cosinus", "mode" ("decoupes" ou "rectangles"),
    "couleur_rendu" (celle de l'objet découpé dans le rendu, ou None)}."""
    h, w = photo.shape[:2]
    reference = objets_de_reference(lus, w, h)
    elements = elements_de_la_maquette(logement) if elements is None else elements
    maquette = objets_de_la_maquette(logement, cam, w, h, [*elements, *battants_ouverts(logement, portes_ouvertes)], murs)
    apparier(reference, maquette, (h, w))
    for o in reference:
        o["poids"] = fp.poids(o["boite"], w, h)
        if o["paire"] is None:
            o["note"] = 0.0
            continue
        parts = PARTS.get(o["sorte"], PARTS_DEFAUT)
        masque = (masques or {}).get(o["numero"])
        if o["paire"] == "bloc":  # jugé au MÊME ENDROIT de l'image : le rectangle de la photo, dans la photo et dans le rendu
            boite_rendu, place, masque = o["boite"], o["recouvrement"], None
        else:
            m = maquette[o["paire"]]
            o["id"], boite_rendu = m["id"], m["boite"]
            place = min(1.0, max(0.0, (o["recouvrement"] - PRESENT) / (PLACE_PLEINE - PRESENT)))
        couleur = ressemblance = None
        vu = cosinus(photo, o["boite"], rendu, boite_rendu, masque) if (parts[3] or parts[2]) and cosinus is not None else {}
        if parts[2]:
            vue = [float(v) for v in np.median(photo[masque][:, :3], axis=0)] if masque is not None and masque.sum() > 50 else coeur(photo, o["boite"])
            couleur = note_de_couleur(vue, vu.get("couleur_rendu") or coeur(rendu, boite_rendu))
        if parts[3] and vu:
            o["cosinus"], o["mode"] = round(vu["cosinus"], 3), vu["mode"]
            ressemblance = note_de_ressemblance(o["cosinus"], o["mode"])
        mesures = [(parts[0], 1.0), (parts[1], place), (parts[2], couleur), (parts[3], ressemblance)]
        total = sum(p for p, v in mesures if v is not None and p)
        o["note"] = round(sum(p * v for p, v in mesures if v is not None and p) / total, 3) if total else 0.0
        o["place"], o["couleur"], o["ressemblance"] = round(place, 3), couleur and round(couleur, 3), ressemblance and round(ressemblance, 3)
    en_trop = [{"id": m["id"], "sorte": m["sorte"], "boite": m["boite"], "poids": EN_TROP * fp.poids(m["boite"], w, h), "note": 0.0}
               for m in maquette if m["paire"] is None and m["sorte"] not in ("baie", "porte", "rideaux")]
    carte = carte_du_fond(logement, cam, w, h)
    fond = juger_le_fond(photo, rendu, carte, [o["boite"] for o in reference])  # (0.7.1) seuls les objets de la photo cachent le fond
    return {"largeur": w, "hauteur": h, "objets": reference, "en_trop": en_trop, "fond": fond,
            "confirmes": [m["id"] for m in maquette if m["paire"] is not None]}


def en_trop_du_logement(photos: list[dict]) -> None:
    """EN TROP SE JUGE SUR LE LOGEMENT, PAS SUR UNE PHOTO (0.4.0) : une chaise cachée derrière la table sur une photo, mais que
    la photo d'à côté montre, n'est pas en trop. Un objet de la maquette n'est gardé « en trop » que si AUCUNE photo ne le
    confirme, et il n'est compté qu'une fois (sur la photo où il tient le plus de place). Modifie les photos."""
    confirmes = {i for ph in photos for i in ph.get("confirmes", [])}
    meilleur: dict[str, tuple[float, int]] = {}
    for k, ph in enumerate(photos):
        for o in ph["en_trop"]:
            if o["id"] not in confirmes and o["poids"] > meilleur.get(o["id"], (0.0, -1))[0]:
                meilleur[o["id"]] = (o["poids"], k)
    for k, ph in enumerate(photos):
        ph["en_trop"] = [o for o in ph["en_trop"] if meilleur.get(o["id"], (0.0, -1))[1] == k]


def famille(sorte: str) -> str:
    return FAMILLES.get(sorte, sorte)


def jugee(o: dict) -> bool:
    """Vrai si l'objet est d'une famille de la base (ORDRE) : les autres ne comptent ni dans la note ni dans les pertes."""
    return famille(o["sorte"]) in ORDRE


def bilan(photos: list[dict]) -> dict:
    """La note d'une liste de photos jugées : /100, par famille, avec les comptes (vus, présents, en trop)."""
    somme: dict[str, list[float]] = {}
    comptes: dict[str, dict] = {}
    for ph in photos:
        for o in filter(jugee, ph["objets"]):
            f = famille(o["sorte"])
            s = somme.setdefault(f, [0.0, 0.0])
            s[0] += o["poids"] * o["note"]
            s[1] += o["poids"]
            c = comptes.setdefault(f, {"vus": 0, "presents": 0, "decales": 0, "en_trop": 0})
            c["vus"] += 1
            c["presents"] += o["paire"] is not None
            c["decales"] += bool(o.get("decale"))
        for o in filter(jugee, ph["en_trop"]):
            f = famille(o["sorte"])
            somme.setdefault(f, [0.0, 0.0])[1] += o["poids"]
            comptes.setdefault(f, {"vus": 0, "presents": 0, "decales": 0, "en_trop": 0})["en_trop"] += 1
        for o in ph["fond"]:
            s = somme.setdefault(o["sorte"], [0.0, 0.0])
            s[0] += o["poids"] * o["note"]
            s[1] += o["poids"]
    total = [sum(s[0] for s in somme.values()), sum(s[1] for s in somme.values())]
    familles = {f: {"note": round(100 * somme[f][0] / somme[f][1], 1) if somme[f][1] else None, "poids": round(somme[f][1], 2),
                    **comptes.get(f, {})} for f in ORDRE if f in somme}
    return {"note": round(100 * total[0] / total[1], 1) if total[1] else None, "photos": len(photos), "familles": familles}


CAUSES = ("absent", "en trop", "mal placé", "couleur", "forme", "fond")


def pertes(photos: list[dict]) -> dict[str, dict[str, float]]:
    """OÙ PARTENT LES POINTS d'un logement : {famille: {cause: points perdus sur 100}}. La somme de toutes les cases vaut
    100 − la note. Un objet absent perd tout son poids ; un objet présent perd, pour chaque mesure (place, couleur,
    ressemblance), sa part de la note fois ce qui manque à la mesure ; un objet en trop et un morceau de fond, leur poids."""
    sortie: dict[str, dict[str, float]] = {}
    total = 0.0

    def perd(fam: str, cause: str, v: float) -> None:
        sortie.setdefault(fam, dict.fromkeys(CAUSES, 0.0))[cause] += v

    for ph in photos:
        for o in filter(jugee, ph["objets"]):
            total += o["poids"]
            if o["paire"] is None:
                perd(famille(o["sorte"]), "absent", o["poids"])
                continue
            parts = PARTS.get(o["sorte"], PARTS_DEFAUT)
            mesures = [(parts[0], 1.0, None), (parts[1], o.get("place"), "mal placé"), (parts[2], o.get("couleur"), "couleur"),
                       (parts[3], o.get("ressemblance"), "forme")]
            somme = sum(p for p, v, _ in mesures if v is not None and p)
            for p, v, cause in mesures:
                if cause and v is not None and p and somme:
                    perd(famille(o["sorte"]), cause, o["poids"] * p * (1.0 - v) / somme)
        for o in filter(jugee, ph["en_trop"]):
            total += o["poids"]
            perd(famille(o["sorte"]), "en trop", o["poids"])
        for o in ph["fond"]:
            total += o["poids"]
            perd(o["sorte"], "fond", o["poids"] * (1.0 - o["note"]))
    return {fam: {c: 100.0 * v / total for c, v in causes.items()} for fam, causes in sortie.items()} if total else {}
