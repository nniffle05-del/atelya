r"""LES MURS D'APRÈS LES PHOTOS : quel pan de mur n'est pas blanc, et de quelle couleur (semaine en autonomie, 30/11/2026).

Pourquoi : à l'état des lieux du 29/11/2026, « tous les murs sont blancs et nus » était le troisième défaut le plus gênant à
l'image (cloison bleue, mur gris, mur rouge d'app-001 ; mur vert de la chambre et salle d'eau bleu canard d'app-005).

DEUX CLÉS, comme pour l'échelle et la hauteur des fenêtres :
1. LA LECTURE de la photo (moteur/lecture_photos.py, champ `murs`) dit le SENS : « ce mur-là est peint en vert foncé », en
   montrant un POINT du mur sur la photo (et, si la couleur ne tient qu'une partie du mur, ses deux bouts `de` et `a`) ; elle
   montre aussi un point BLANC de la même photo (`blanc` : plafond ou mur blanc), l'étalon.
2. ATELYA MESURE : le point montré est reporté sur le plan (rayon de l'appareil jusqu'au premier mur plein : un côté du
   contour d'une pièce) ; la couleur est celle des pixels autour du point, RAPPORTÉE AU BLANC de la même photo (une photo
   d'annonce est éclaircie ou réchauffée : seul le rapport au blanc tient ; même principe que moteur/teinte_photo.py).
Rien n'est posé si les deux ne s'accordent pas : un mur dit « de couleur » que la mesure trouve aussi clair et aussi neutre
que le blanc est un DOUTE (une ombre ne peint pas un mur), de même un point qui ne tombe sur aucun mur.

La FAÏENCE et le CARRELAGE mural sont posés en carrelage DESSINÉ SUR MESURE (moteur/carrelage_sur_mesure.py) : le format et la
pose que disent les mots de la lecture (« métro », « grands carreaux », « marbre »…), la couleur mesurée (un carreau blanc est
une vraie couleur de carreau). Ce que ce module ne fait pas encore : boiserie, brique, pierre, miroir, le motif d'un papier peint (RELEVÉS,
pas posés) ; les veines d'un marbre ; un mur dont la couleur change en hauteur ; un mur que l'appareil ne voit pas.
Le PAPIER PEINT (11/12/2026) est posé en couleur unie, celle mesurée (son motif n'est pas encore dessiné) : un mur tendu de
rose n'est pas un mur blanc. Et chaque pan peint garde ce que les photos en MONTRENT (`couleurs_vues` : les pixels au point
désigné, photo par photo) : sa peinture est ensuite réglée à l'image pour que le pan soit, à côté des murs blancs de la
maquette, ce qu'il est à côté des murs blancs sur la photo (moteur/couleur_des_murs.py ; le « blanc » montré par la lecture
est souvent à l'ombre : la peinture qui en est tirée sort trop claire, elle ne sert plus que de point de départ).
Un point vu À TRAVERS un côté ouvert du plan (baie libre entre deux pièces) n'habille rien : le
mur montré est dans la pièce d'à côté.

    lire(logement, fiche des photos placées, lecture des photos, racine) → mesures
    appliquer(logement, mesures)                                          → (logement, changements, doutes)
"""
from __future__ import annotations

import copy
import math
from pathlib import Path

import numpy as np

VERSION = "0.1.0"
BLANC = np.array([0.86, 0.85, 0.82])  # la peinture blanche des murs d'Atelya, en lumière linéaire (COULEUR_PEINTURE)
RAYON = 7 / 1206.0  # demi-côté du carré de pixels mesuré autour d'un point, en part de la largeur de la photo
# L'étalon doit être un blanc BIEN ÉCLAIRÉ de la photo (au moins 130 sur 255 à l'écran). Mesuré le 30/11/2026 sur la salle d'eau
# bleu canard d'app-005 : rapporté à un carreau blanc à l'ombre (128 sur 255), le mur sortait bleu ciel ; rapporté à la faïence
# éclairée (221), bleu canard comme sur la photo. Le but est que le mur du film ait la couleur qu'il a sur la photo.
BLANC_MIN = 0.22
# … et pas BRÛLÉ non plus (250 sur 255 et plus). Mesuré sur l'entrée d'app-001 : rapporté à un mur blanc brûlé par une fenêtre,
# le gris clair sortait gris moyen [157, 155, 155] ; rapporté à un mur blanc bien exposé (182), gris très clair, comme sur la photo.
BLANC_BRULE = 250
# Un mur n'est « blanc » qu'à moins de 15 % du blanc (0,80 avant : le gris clair d'app-001, à 0,81, était pris pour une ombre ;
# c'est la lecture qui dit qu'un mur est peint, la mesure ne refuse que ce qui ne se distingue vraiment pas du blanc).
CLARTE_BLANC_MIN = 0.85  # un mur aussi clair que cela (à côté du blanc = 1) …
SATURATION_MAX_BLANC = 0.10  # … et aussi peu coloré n'est pas « de couleur » : doute, rien n'est posé
ALBEDO_MIN, ALBEDO_MAX = 0.015, 0.85  # aucune peinture n'est plus noire ni plus blanche que cela
PRES_DU_COTE = 0.30  # le point touché doit tomber à cette distance au plus d'un côté de la pièce (m)
MEME_PAN = 0.5  # deux mesures dont les pans se recouvrent de plus de cette part décrivent le même pan
MORCEAU_MIN = 0.05  # m : un morceau d'habillage moins haut que cela (au-dessus ou au-dessous d'une bande) n'est pas gardé
PRES_D_UN_VIDE = 0.20  # un point touché à moins de cela d'un côté sans mur (m) est vu à travers lui : rien n'est posé
HAUTEURS = {"credence": (0.90, 1.50), "soubassement": (0.0, 1.00)}  # étendues dites par un mot ; rien : du sol au plafond
CARRELEES = ("faience", "carrelage")  # posées en carrelage dessiné sur mesure (moteur/carrelage_sur_mesure.py)
UNIES = ("peinture", "papier_peint")  # posées en couleur unie (le motif d'un papier peint n'est pas encore dessiné)
POSEES = UNIES + CARRELEES  # les sortes que la maquette sait construire aujourd'hui
BLANC_DIT = (236, 236, 232)  # un carreau dit « blanc » dont la couleur n'a pas pu être mesurée


# (1/12/2026) les PIERRES VEINÉES qu'un dessin de carreaux unis ne rend pas : les mots de la lecture → la photo d'une vraie pierre de
# la bibliothèque (murs seulement, moteur.matieres.MURS_SEULEMENT). Le marbre blanc veiné de la salle d'eau d'app-004 sortait en
# grands carreaux beiges unis.
PIERRES_DITES = ((("marbre", "blanc"), "marbre_blanc_veine"),)


def pierre_dite(mots: str) -> str | None:
    """La matière de la bibliothèque d'une pierre veinée dite par la lecture (« marbre blanc veiné, grand format »), ou None."""
    m = (mots or "").lower()
    return next((matiere for clefs, matiere in PIERRES_DITES if all(c in m for c in clefs)), None)


NUANCE_DITE = 0.07  # l'écart de ton d'un carreau à l'autre quand la lecture dit des carreaux « nuancés » (plusieurs tons mêlés)


def carrelage_dit(sorte: str, mots: str, couleur, carreaux: dict | None = None) -> dict | None:
    """La fiche du carrelage que disent les mots de la lecture (« blanche, carreaux métro », « grands carreaux beiges ») et la
    couleur mesurée. Sans couleur mesurée : un carreau dit blanc est blanc ; sinon None (on ne devine pas une couleur).
    `carreaux` (12/12/2026, NT devant la base : « les carrés sont trop petits » dans la salle de bains d'app-002, « trop gros »
    dans celle d'app-001) : la TAILLE d'un carreau LUE sur la photo ({"largeur_m", "hauteur_m", "pose", "nuances"}) passe
    avant le format que disent les mots (« grands carreaux » valait 60 × 30 cm d'office, une faïence sans mot 20 × 20)."""
    from moteur import carrelage_sur_mesure as csm

    m = (mots or "").lower()
    if couleur is None:
        if not any(mot in m for mot in ("blanc", "blanche")):
            return None
        couleur = BLANC_DIT
    dit = csm.format_dit(m)
    carreau, pose = dit if dit else (((0.20, 0.20), "droite") if sorte == "faience" else ((0.60, 0.30), "droite"))
    lus = carreaux or {}
    if lus.get("largeur_m") and lus.get("hauteur_m"):
        carreau = (float(lus["largeur_m"]), float(lus["hauteur_m"]))
        pose = lus["pose"] if lus.get("pose") in csm.POSES else (pose if dit else "droite")
    fini = "mat" if " mat" in " " + m else ("satine" if sorte == "carrelage" or "marbre" in m else "brillant")
    if lus.get("fini") in csm.FINIS:
        fini = lus["fini"]
    nuance = NUANCE_DITE if lus.get("nuances") else (0.03 if "marbre" in m or carreau[0] >= 0.5 else 0.015)
    return csm.fiche(carreau=carreau, pose=pose, couleur=couleur, fini=fini, nuance=nuance, joint_mm=lus.get("joint_mm"),
                     ton_joint=lus.get("joint"))


# LE MOTIF D'UNE FAÏENCE RECOPIÉ DU MUR MIS À PLAT : EN RÉSERVE (1/12/2026). Mesuré sur la seule crédence à motif des quatre
# logements (cubes d'app-001, photo-05) : la mise à plat d'un mur est bien plus déformée que celle d'un sol (cubes étirés ~1,7
# fois en hauteur : distance et inclinaison de l'appareil approchées) et les appareils posés devant brouillent les joints → un
# FAUX motif (« rectangles de 5 × 53 cm »). À la place, par défaut : une faïence dite du même dessin que le sol recopié de la
# pièce prend ce motif (moteur/reconnaitre_sols.motifs_aux_faiences). ATELYA_MOTIF_MUR=1 = l'essai.
MOTIF_MUR = __import__("os").environ.get("ATELYA_MOTIF_MUR", "0") == "1"


def _motif_du_mur(mesure: dict, rgb, cam, blanc, hsp: float, journal, etiquette: str) -> None:
    """Le MOTIF d'une faïence ou d'une crédence, recopié de la photo (moteur/motif_photo.py ; 1/12/2026) : le pan mis à plat,
    puis le même travail que pour un sol carrelé. Pose mesure["motif"] (la mesure) et mesure["albedo_moyen"] (ce que le pan
    renvoie en moyenne, contre le blanc de la même photo) ; rien si aucun motif net."""
    from moteur import motif_photo as mp

    haut = mesure["haut"] if mesure.get("haut") is not None else hsp
    image, vu = mp.mur_a_plat(np.ascontiguousarray(rgb), cam, mesure["de"], mesure["a"], mesure["bas"], haut)
    if vu.sum() * mp.RESOLUTION_M ** 2 < mp.SOL_MIN_M2 * 0.5:
        return
    trouve = mp.motif([(image, vu, mesure["photo"])])
    if not trouve["retenu"]:
        return
    b = _carre(rgb, blanc) if blanc else None
    if b is not None and float(np.median(b, axis=0).max()) < BLANC_BRULE:
        moyen = lineaire(image[vu]).mean(0)
        mesure["albedo_moyen"] = [float(v) for v in moyen / np.maximum(lineaire(np.median(b, axis=0)), 1e-4) * BLANC]
    mesure["motif"] = trouve
    journal(f"  {etiquette} : motif « {trouve['famille']} » recopié (pas {trouve['pas_m']}, note {trouve['note']})")


def _couleur_mesuree(mesure: dict, rgb, point, blanc) -> None:
    """Remplit mesure["couleur"] (et, pour une faïence ou un carrelage, mesure["carrelage"]) ou mesure["raison"]."""
    a = albedo(rgb, point, blanc) if blanc else None
    carre = _carre(rgb, point) if mesure["sorte"] in UNIES + CARRELEES else None
    if carre is not None and len(carre):  # ce que la photo MONTRE à ce point : sert au réglage de la peinture à l'image
        mesure["couleur_vue"] = [int(round(float(v))) for v in np.median(carre, axis=0)]
    if mesure["sorte"] in CARRELEES:
        # un carreau BLANC est une vraie couleur de carreau : la règle « aussi clair que le blanc = doute » ne vaut que pour la peinture
        fiche = carrelage_dit(mesure["sorte"], mesure["dit"], ecran(a) if a is not None else None, mesure.get("carreaux"))
        if fiche is None:
            mesure["raison"] = "carreau de couleur dont la couleur n'a pas pu être mesurée (pas de blanc bien éclairé sur la photo)"
        else:
            mesure["couleur"], mesure["carrelage"] = fiche["couleur"], fiche
    elif mesure["sorte"] not in POSEES:
        mesure["raison"] = f"matière « {mesure['sorte']} » : relevée, pas encore posée par la maquette"
    elif a is None:
        mesure["raison"] = "pas de blanc montré sur cette photo, ou blanc à l'ombre ou brûlé, ou point hors de la photo : couleur non mesurée"
    elif est_blanc(a):
        mesure["raison"] = "mesuré aussi clair et aussi neutre que le blanc : doute, rien n'est posé"
    else:
        mesure["couleur"] = ecran(a)


def lineaire(pixels: np.ndarray) -> np.ndarray:
    """Des valeurs d'écran (0 à 255) à la lumière linéaire (0 à 1)."""
    c = np.asarray(pixels, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ecran(lin: np.ndarray) -> list[int]:
    """L'inverse : de la lumière linéaire aux valeurs d'écran, comme le format écrit une couleur."""
    c = np.clip(np.asarray(lin, float), 0.0, 1.0)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
    return [int(round(float(v) * 255)) for v in s]


def _carre(rgb: np.ndarray, point) -> np.ndarray | None:
    h, w = rgb.shape[:2]
    r = max(3, int(round(RAYON * w)))
    x, y = int(round(point[0])), int(round(point[1]))
    if not (0 <= x < w and 0 <= y < h):
        return None
    return rgb[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].reshape(-1, 3)


def albedo(rgb: np.ndarray, point, blanc, blanc_min: float = BLANC_MIN) -> np.ndarray | None:
    """Ce que le mur renvoie de la lumière au point montré, par canal : la médiane des pixels autour du point, divisée par
    celle du point blanc de la même photo, fois le blanc d'Atelya. None si un des deux points sort de la photo. `blanc_min` : le
    blanc le plus sombre accepté (une porte se compare au blanc qui la touche, dans la même ombre : moteur/dessin_portes.py)."""
    c, b = _carre(rgb, point), _carre(rgb, blanc)
    if c is None or b is None:
        return None
    if float(np.median(b, axis=0).max()) >= BLANC_BRULE:
        return None  # un blanc BRÛLÉ (fenêtre, reflet, mur surexposé) : on ne sait pas de combien il dépasse, le mur en sortirait trop foncé
    mur, etalon = np.median(lineaire(c), axis=0), np.median(lineaire(b), axis=0)
    if float(etalon.min()) < blanc_min:
        return None  # un « blanc » à l'ombre n'est pas un étalon : le mur en sortirait bien trop clair
    return np.clip(mur / etalon * BLANC, ALBEDO_MIN, ALBEDO_MAX)


def est_blanc(a: np.ndarray) -> bool:
    """La couleur mesurée est-elle celle d'un mur blanc (aussi claire et aussi neutre que l'étalon) ?"""
    rel = np.asarray(a, float) / BLANC
    clarte = float(rel @ np.array([0.2126, 0.7152, 0.0722]))
    saturation = float((rel.max() - rel.min()) / max(rel.max(), 1e-6))
    return clarte >= CLARTE_BLANC_MIN and saturation <= SATURATION_MAX_BLANC


def _pres_du_segment(p, a, b) -> float:
    """La distance du point p au segment [a, b] (mètres, à plat)."""
    p, a, b = (np.asarray(x, float)[:2] for x in (p, a, b))
    e = b - a
    t = float(np.clip((p - a) @ e / max(float(e @ e), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * e)))


def pan_touche(logement: dict, plan: dict, cam, u: float, v: float) -> dict | None:
    """Le pan de mur que montre le pixel (u, v) : {"piece", "cote" (indice du côté du contour), "de", "a" (ses deux coins),
    "point" (où le rayon touche), "s" (abscisse le long du côté), "z" (hauteur touchée), "distance"}. None si le rayon ne
    touche aucun mur plein d'une pièce."""
    from moteur.photos_lues import premier_mur, rayon
    from moteur.sol_a_plat import piece_de

    angle, pente = rayon(cam, u, v)
    o = np.array([float(cam[0]), float(cam[1])])
    distance, sorte = premier_mur(plan, o, angle, pieces=logement["pieces"])
    if not math.isfinite(distance) or sorte != 0:
        return None  # rien, ou une fenêtre : pas un mur plein
    d = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    q = o + distance * d
    piece = piece_de(q - 0.08 * d, logement["pieces"])
    if piece is None:
        return None
    contour = [np.asarray(p, float) for p in piece["contour"]]
    meilleur = None
    for i in range(len(contour)):
        a, b = contour[i], contour[(i + 1) % len(contour)]
        longueur = float(np.linalg.norm(b - a))
        if longueur < 0.05:
            continue
        t = (b - a) / longueur
        s = float(np.clip((q - a) @ t, 0.0, longueur))
        ecart = float(np.linalg.norm(q - (a + s * t)))
        if meilleur is None or ecart < meilleur[0]:
            meilleur = (ecart, i, a, b, s)
    if meilleur is None or meilleur[0] > PRES_DU_COTE:
        return None
    _, i, a, b, s = meilleur
    return {"piece": piece["id"], "cote": i, "de": [round(float(a[0]), 3), round(float(a[1]), 3)],
            "a": [round(float(b[0]), 3), round(float(b[1]), 3)], "point": [round(float(q[0]), 3), round(float(q[1]), 3)],
            "s": round(s, 3), "z": round(float(cam[2]) + pente * distance, 2), "distance": round(distance, 2)}


def lire(logement: dict, releve: dict, lecture: dict, racine, journal=lambda *_: None) -> list[dict]:
    """Chaque mur dit « pas blanc » par la lecture, mesuré : {"photo", "piece", "cote", "de", "a", "bas", "haut", "sorte",
    "dit" (les mots de la lecture), "couleur" (rouge, vert, bleu de 0 à 255, ou None), "raison" (pourquoi rien n'est mesuré)}."""
    from moteur import caler_photos as cp
    from moteur.camera_photo import camera_depuis_dict
    from moteur.images import lire_image

    from moteur.equipements import vides_du_plan

    plan = cp.plan_du_logement(logement)
    vides = vides_du_plan(logement)  # les côtés SANS MUR entre deux pièces : un rayon qui s'y arrête n'a touché aucun mur
    hsp = float(logement.get("hauteur_sous_plafond", 2.5))
    dossier = Path(racine) / releve["photos"]
    fichier = releve.get("fichier", "{nom}.png")
    mesures = []
    for nom, d in releve["cameras"].items():
        fiche = (lecture.get("photos") or {}).get(nom) or {}
        murs = fiche.get("murs") or []
        if not murs:
            continue
        image = lire_image(dossier / fichier.format(nom=nom))
        if image is None:
            raise FileNotFoundError(dossier / fichier.format(nom=nom))
        rgb = image[:, :, ::-1]
        cam = camera_depuis_dict(d["camera"])
        piece_de_la_photo = d.get("piece")
        if isinstance(piece_de_la_photo, (list, tuple)):
            piece_de_la_photo = piece_de_la_photo[0] if piece_de_la_photo else None
        contours = {p["id"]: p["contour"] for p in logement["pieces"]}
        for k, m in enumerate(murs):
            mesure = {"photo": nom, "sorte": m.get("sorte", "peinture"), "dit": m.get("couleur") or m.get("note") or "",
                      "couleur": None, "raison": None}
            if m.get("carreaux"):  # la taille des carreaux lue sur cette photo
                mesure["carreaux"] = dict(m["carreaux"])
            bas, haut = HAUTEURS.get(m.get("etendue") or "", (0.0, None))
            mesure.update(bas=bas, haut=haut)
            if m.get("partout"):
                # TOUS les murs de la pièce de la photo ont cette couleur (une petite pièce peinte d'une seule teinte) : aucun
                # rayon à lancer — dans une petite pièce l'appareil est souvent mal placé —, seule la couleur est mesurée
                if piece_de_la_photo not in contours:
                    mesure["raison"] = "« partout » : la pièce de cette photo n'est pas connue"
                    mesures.append(mesure)
                    journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                    continue
                _couleur_mesuree(mesure, rgb, m["point"], fiche.get("blanc"))
                c = contours[piece_de_la_photo]
                for i in range(len(c)):
                    if math.dist(c[i], c[(i + 1) % len(c)]) >= 0.05:
                        mesures.append({**mesure, "piece": piece_de_la_photo, "cote": i, "de": [round(float(v), 3) for v in c[i]],
                                        "a": [round(float(v), 3) for v in c[(i + 1) % len(c)]], "distance": 0.0})
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : tous les murs de {piece_de_la_photo}, "
                        + (f"couleur mesurée {mesure['couleur']}" if mesure["couleur"] else mesure["raison"]))
                continue
            pan = pan_touche(logement, plan, cam, *m["point"])
            if pan is not None and any(_pres_du_segment(pan["point"], v["a"], v["b"]) < PRES_D_UN_VIDE for v in vides):
                mesure["raison"] = ("le point montré est vu à travers un côté ouvert du plan (pas de mur à cet endroit) : "
                                    "le mur montré est dans la pièce d'à côté, rien n'est posé")
                mesures.append(mesure)
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                continue
            if pan is not None and piece_de_la_photo in contours and pan["piece"] != piece_de_la_photo:
                mesure["raison"] = (f"le point montré tombe dans une autre pièce ({pan['piece']}) que celle de la photo "
                                    f"({piece_de_la_photo}) : appareil mal placé ou mur vu par une porte, rien n'est posé")
                mesures.append(mesure)
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                continue
            if pan is None:
                mesure["raison"] = "le point montré ne tombe sur aucun mur du plan"
                mesures.append(mesure)
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                continue
            if not -0.3 <= pan["z"] <= hsp + 0.3:
                mesure["raison"] = f"le point montré tombe à {pan['z']:.2f} m de haut (hors du mur)"
                mesures.append(mesure)
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                continue
            mesure.update(piece=pan["piece"], cote=pan["cote"], de=pan["de"], a=pan["a"], distance=pan["distance"])
            # la couleur ne tient qu'une partie du mur : ses deux bouts montrés sur la photo, reportés sur le même côté
            bouts = [pan_touche(logement, plan, cam, *m[c]) for c in ("de", "a") if m.get(c)]
            if len(bouts) == 2 and any(b is not None and (b["piece"], b["cote"]) != (pan["piece"], pan["cote"]) for b in bouts):
                # les bouts montrés du pan tombent sur un AUTRE mur que son milieu : l'appareil est mal placé (trop près d'un
                # mur, tourné) ; poser la couleur sur le mur du milieu serait habiller le mauvais mur (1/12/2026)
                mesure["raison"] = "les deux bouts montrés et le milieu du pan ne tombent pas sur le même mur : appareil mal placé, rien n'est posé"
                mesures.append(mesure)
                journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {mesure['raison']}")
                continue
            if len(bouts) == 2 and all(b is not None and b["piece"] == pan["piece"] and b["cote"] == pan["cote"] for b in bouts):
                A, B = np.asarray(pan["de"], float), np.asarray(pan["a"], float)
                t = (B - A) / max(float(np.linalg.norm(B - A)), 1e-9)
                s0, s1 = sorted(b["s"] for b in bouts)
                if s1 - s0 >= 0.10:
                    mesure.update(de=[round(float(v), 3) for v in A + s0 * t], a=[round(float(v), 3) for v in A + s1 * t])
            _couleur_mesuree(mesure, rgb, m["point"], fiche.get("blanc"))
            if mesure["sorte"] in CARRELEES and MOTIF_MUR:
                _motif_du_mur(mesure, rgb, cam, fiche.get("blanc"), hsp, journal, f"{nom} mur {k + 1}")
            mesures.append(mesure)
            journal(f"  {nom} mur {k + 1} ({mesure['dit']}) : {pan['piece']}, côté {pan['cote']}, "
                    + (f"couleur mesurée {mesure['couleur']}" if mesure["couleur"] else mesure["raison"]))
    return mesures


def _recouvrement(m: dict, n: dict) -> float:
    """La part du plus court des deux pans (même côté d'une même pièce) que l'autre recouvre."""
    A = np.asarray(m["de"], float)
    t = np.asarray(m["a"], float) - A
    longueur = float(np.linalg.norm(t))
    if longueur < 1e-6:
        return 0.0
    t /= longueur
    if any(abs(float(t[0] * (p[1] - A[1]) - t[1] * (p[0] - A[0]))) > 0.15 for p in (n["de"], n["a"])):
        return 0.0  # pas sur la même ligne de mur (un mur parallèle, en face)
    s = sorted(float((np.asarray(p, float) - A) @ t) for p in (n["de"], n["a"]))
    commun = min(longueur, s[1]) - max(0.0, s[0])
    return max(0.0, commun) / max(min(longueur, s[1] - s[0]), 1e-6)


def _hauteur(r: dict) -> tuple[float, float]:
    """La hauteur habillée par un pan : (bas, haut), en mètres ; jusqu'au plafond : l'infini."""
    return round(float(r.get("bas") or 0.0), 3), round(float(r["haut"]), 3) if r.get("haut") is not None else math.inf


def _hors_de(r: dict, bande: tuple[float, float]) -> list[dict]:
    """Ce qui reste du pan r quand un autre habillage prend la hauteur `bande` du même mur : le morceau du dessous et celui
    du dessus (ceux d'au moins MORCEAU_MIN)."""
    bas, haut = _hauteur(r)
    morceaux = []
    for z0, z1 in ((bas, min(haut, bande[0])), (max(bas, bande[1]), haut)):
        if z1 - z0 >= MORCEAU_MIN:
            m = {k: v for k, v in r.items() if k != "haut"}
            m["bas"] = z0
            if z1 != math.inf:
                m["haut"] = z1
            morceaux.append(m)
    return morceaux


def partager_le_pan(anciens: list[dict], r: dict) -> list[dict]:
    """Les habillages d'une pièce une fois le pan r posé. Sur le MÊME pan (recouvrement d'au moins MEME_PAN) : à la même hauteur,
    r remplace l'ancien ; à des hauteurs différentes, les deux se PARTAGENT le mur, la bande la plus étroite devant : une
    crédence (0,90 → 1,50 m) prend sa hauteur dans la peinture du mur, qui garde le dessous et le dessus — quel que soit
    l'ordre des mesures. Avant le 11/12/2026 le dernier posé remplaçait l'autre : dans une pièce peinte « partout », le mur
    de la crédence restait blanc (salle d'eau d'app-005 : bleu canard partout sauf le mur de la vasque)."""
    gardes, nouveaux = [], [r]
    for x in anciens:
        hx, hr = _hauteur(x), _hauteur(r)
        if _recouvrement({"de": x["de"], "a": x["a"]}, r) < MEME_PAN:
            gardes.append(x)  # un autre pan
        elif hx == hr:
            continue  # le même pan à la même hauteur : remplacé
        elif hr[0] <= hx[0] and hx[1] <= hr[1]:  # x est une bande DANS la hauteur de r : elle reste devant, r l'entoure
            gardes.append(x)
            nouveaux = [m for n in nouveaux for m in _hors_de(n, hx)]
        else:  # r prend sa hauteur ; x garde ce qui dépasse
            gardes += _hors_de(x, hr)
    return gardes + nouveaux


def appliquer(logement: dict, mesures: list[dict], journal=lambda *_: None) -> tuple[dict, list[dict], list[dict]]:
    """Les pans mesurés entrent dans le logement (`revetements` de chaque pièce, statut « estime »). Les mesures d'un même pan
    par plusieurs photos sont réunies : couleur = la médiane, canal par canal. Deux habillages du même pan qui n'ont pas la
    même hauteur se partagent le mur (`partager_le_pan`). Rend (logement, changements, doutes)."""
    logement = copy.deepcopy(logement)
    pieces = {p["id"]: p for p in logement["pieces"]}
    doutes = [m for m in mesures if m.get("couleur") is None and not m.get("motif")]
    groupes: list[list[dict]] = []
    for m in (m for m in mesures if m.get("couleur") is not None or m.get("motif")):
        for g in groupes:
            t = g[0]
            if (t["piece"], t["cote"], t["sorte"], t["bas"], t["haut"]) == (m["piece"], m["cote"], m["sorte"], m["bas"], m["haut"]) \
                    and _recouvrement(t, m) >= MEME_PAN:
                g.append(m)
                break
        else:
            groupes.append([m])
    changements = []
    for g in groupes:
        tete = max(g, key=lambda m: math.dist(m["de"], m["a"]))  # le pan le plus long vu
        colores = [m["couleur"] for m in g if m.get("couleur") is not None] or [list(BLANC_DIT)]  # un motif sans couleur mesurée
        couleur = [int(round(float(v))) for v in np.median(np.array(colores, float), axis=0)]
        photos = sorted({m["photo"] for m in g})
        quoi = "papier peint posé en couleur unie, " if tete["sorte"] == "papier_peint" else ""
        r = {"de": tete["de"], "a": tete["a"], "bas": tete["bas"], "matiere": "peinture", "couleur": couleur, "statut": "estime",
             "source": f"photos ({quoi}couleur mesurée sur {', '.join(photos)} ; dite « {tete['dit']} »)",
             "confiance": round(min(0.9, 0.6 + 0.1 * len(photos)), 2)}
        vues = {m["photo"]: m["couleur_vue"] for m in g if m.get("couleur") is not None and m.get("couleur_vue")}
        if tete["sorte"] in UNIES and vues:  # la peinture sera réglée à l'image d'après ce que ces photos montrent
            r["couleurs_vues"] = [{"photo": photo, "couleur": list(c)} for photo, c in sorted(vues.items())]
        avec_motif = [m for m in g if m.get("motif")]
        if tete["sorte"] in CARRELEES and avec_motif:  # un motif recopié de la photo : celui de la vue la plus nette
            from moteur import motif_photo as mp

            net = max(avec_motif, key=lambda m: m["motif"]["note"])
            r.update(matiere="carrelage_photo", motif=mp.fiche(net["motif"], net.get("albedo_moyen")))
            r["source"] = f"photos ({tete['sorte']} dite « {tete['dit']} », motif « {net['motif']['famille']} » recopié de {net['photo']})"
        elif tete["sorte"] in CARRELEES and (pierre := pierre_dite(tete["dit"])):  # un marbre veiné : la photo d'un vrai marbre
            r.update(matiere=pierre)
            r.pop("couleur", None)
            r["source"] = f"photos ({tete['sorte']} dite « {tete['dit']} » sur {', '.join(photos)} : {pierre})"
        elif tete["sorte"] in CARRELEES:  # un carrelage dessiné sur mesure : le format dit par la lecture, la couleur mesurée
            # la taille LUE des carreaux l'emporte : la photo qui la dit donne le dessin, même si une autre voit un pan plus long
            mesure_ = next((m for m in sorted(g, key=lambda m: -math.dist(m["de"], m["a"])) if m.get("carreaux")), tete)
            r.update(matiere="carrelage_sur_mesure", carrelage={**mesure_["carrelage"], "couleur": couleur})
            if vues:  # (11/12/2026) un carreau uni se règle à l'image comme une peinture (moteur/couleur_des_murs.py)
                r["couleurs_vues"] = [{"photo": photo, "couleur": list(c)} for photo, c in sorted(vues.items())]
            l_cm, h_cm = (int(round(100 * v)) for v in r["carrelage"]["carreau"])
            taille = f" ; carreaux de {l_cm} × {h_cm} cm lus sur {mesure_['photo']}" if mesure_.get("carreaux") else ""
            r["source"] = f"photos ({tete['sorte']} dite « {tete['dit']} » sur {', '.join(photos)}{taille})"
        if tete["haut"] is not None:
            r["haut"] = tete["haut"]
        piece = pieces[tete["piece"]]
        # un pan déjà dit par une personne (statut « mesure ») n'est jamais remplacé
        if any(x.get("statut") == "mesure" and _recouvrement({"de": x["de"], "a": x["a"]}, r) >= MEME_PAN for x in piece.get("revetements") or []):
            doutes.append({**tete, "raison": "ce pan a déjà été dit par une personne : laissé tel quel"})
            continue
        piece["revetements"] = partager_le_pan(piece.get("revetements") or [], r)
        changements.append({"piece": tete["piece"], "cote": tete["cote"], "sorte": tete["sorte"], "couleur": couleur, "photos": photos, "dit": tete["dit"],
                            "longueur": round(math.dist(r["de"], r["a"]), 2)})
        journal(f"  mur de {tete['piece']} (côté {tete['cote']}, {math.dist(r['de'], r['a']):.2f} m) : {tete['sorte']} {couleur} "
                f"(« {tete['dit']} », {len(photos)} photo(s))")
    return logement, changements, doutes


# ---------------------------------------------------------------- corniches et plinthes : ce que la lecture dit, pièce par pièce
ORDRE_CORNICHES = ("aucune", "simple", "moulure")


def lire_les_finitions(releve: dict, lecture: dict) -> dict:
    """Ce que les photos disent de la corniche et des plinthes de chaque pièce : {pièce : {"corniche": {choix : [photos]},
    "plinthes": {choix : [photos]}}}. La pièce est celle où se tient l'appareil de la photo (fiche des photos placées)."""
    votes: dict = {}
    for nom, d in releve["cameras"].items():
        fiche = (lecture.get("photos") or {}).get(nom) or {}
        piece = d.get("piece")
        if isinstance(piece, (list, tuple)):
            piece = piece[0] if piece else None
        if not piece:
            continue
        for champ in ("corniche", "plinthes"):
            if fiche.get(champ):
                votes.setdefault(piece, {}).setdefault(champ, {}).setdefault(fiche[champ], []).append(nom)
    return votes


def appliquer_les_finitions(logement: dict, votes: dict, journal=lambda *_: None) -> tuple[dict, list[dict]]:
    """La corniche et les plinthes de chaque pièce d'après ses photos (statut « estime ») : le choix que le plus de photos
    disent ; à égalité, pour une corniche, le plus ouvragé (une moulure vue de loin passe pour une bande simple, pas
    l'inverse). Un choix fait par une personne (statut « mesure ») n'est jamais remplacé. Rend (logement, changements)."""
    logement = copy.deepcopy(logement)
    changements = []
    for piece in logement["pieces"]:
        for champ in ("corniche", "plinthes"):
            voix = (votes.get(piece["id"]) or {}).get(champ)
            if not voix or (piece.get(champ) or {}).get("statut") == "mesure":
                continue
            rang = ORDRE_CORNICHES.index if champ == "corniche" else (lambda c: 0)
            choix = max(voix, key=lambda c: (len(voix[c]), rang(c)))
            photos = sorted(p for liste in voix.values() for p in liste)
            avant = (piece.get(champ) or {}).get("choix")
            piece[champ] = {"choix": choix, "statut": "estime", "source": f"photos ({', '.join(sorted(voix[choix]))})",
                            "confiance": round(len(voix[choix]) / len(photos) * min(0.9, 0.6 + 0.1 * len(voix[choix])), 2)}
            if avant != choix:
                changements.append({"piece": piece["id"], "champ": champ, "avant": avant, "choix": choix, "photos": sorted(voix[choix])})
                journal(f"  {champ} de {piece['id']} : {choix} (dit par {len(voix[choix])} photo(s) sur {len(photos)})")
    return logement, changements
