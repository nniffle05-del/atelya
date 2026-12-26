"""Prépare le fichier de l'écran de vérification (format verification/0.1) à partir d'une lecture complète.

Le calage dit où poser les mètres lus sur l'image que l'écran affiche. La lecture passe par plusieurs repères :
image pleine taille → réduite à 768 px (le coloriage) → tournée, ou remise à plat pour une photo de biais → mètres.
La matrice du calage fait tout ce chemin à l'envers, des mètres vers les pixels de l'image pleine taille.

Convention : à l'écran comme dans le traducteur, le pixel n° i couvre l'intervalle [i, i + 1] ; pour OpenCV (rotation,
redressement), le pixel n° i est centré sur i. D'où le décalage d'un demi-pixel de part et d'autre de ces deux étapes.
Sans lui, le dessin glisserait d'un demi-pixel de coloriage, soit plus d'un pixel sur une grande image.

Version 0.2.0 (08/11/2026) : un doute dont la place est déjà en pixels de l'image (`zone_px`, `blocs_px` : le doute
« plusieurs_niveaux » de moteur.doutes 0.2.0, parties de l'image hors du logement lu) les garde tels quels ; avant, seule une
zone en mètres (`zone_m`) était passée à l'écran, et l'écran n'aurait pas pu montrer où sont les niveaux non lus.

Version 0.3.0 (08/11/2026, B2) : chaque pièce arrive avec ses plinthes (moteur.habillage.completer_plinthes) : la règle par
défaut, marquée « ajoute », que la personne voit et peut changer dans la fiche de la pièce. Idem pour les portes de chaque
placard (B2-2, completer_finitions).

Version 0.4.0 (26/12/2026) : chaque porte arrive avec le SENS que le plan dessine (moteur/arcs_du_plan.py), quel que soit le lecteur du plan.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from moteur import arcs_du_plan
from moteur.coloriage import _rotation
from moteur.habillage import completer_finitions
from moteur.lecture_complete import PlanLu

VERSION_PREPARATEUR = "0.4.0"
SCHEMA = "verification/0.1"
ANGLE_NUL = 0.01  # degrés : en dessous, le traducteur ne tourne pas le coloriage


def _decalage(d: float) -> np.ndarray:
    return np.array([[1.0, 0.0, d], [0.0, 1.0, d], [0.0, 0.0, 1.0]])


def matrice_calage(details: dict, forme_coloriage: tuple[int, int], forme_image: tuple[int, int], redressement=None) -> np.ndarray:
    """La matrice 3 × 3 : point en mètres → pixel de l'image pleine taille (pixel n° i = intervalle [i, i + 1])."""
    s = details["px_par_m"]
    ox, oy = details["origine_px"]
    vers_repere = np.array([[s, 0.0, ox], [0.0, -s, oy], [0.0, 0.0, 1.0]])  # mètres → repère lu (y vers le bas)
    if redressement is not None:
        coloriage_vers_repere = np.asarray(redressement.H, float)
    elif abs(details.get("angle_deg", 0.0)) >= ANGLE_NUL:
        m, _, _ = _rotation(forme_coloriage, details["angle_deg"])
        coloriage_vers_repere = np.vstack([m, [0.0, 0.0, 1.0]])
    else:
        coloriage_vers_repere = np.eye(3)
    h_c, l_c = forme_coloriage[:2]
    h_i, l_i = forme_image[:2]
    vers_image = np.diag([l_i / l_c, h_i / h_c, 1.0])  # réduction un peu différente en largeur et en hauteur (arrondis)
    M = vers_image @ _decalage(0.5) @ np.linalg.inv(coloriage_vers_repere) @ _decalage(-0.5) @ vers_repere
    return M / M[2, 2]


def projeter(M: np.ndarray, x: float, y: float) -> tuple[float, float]:
    """Le pixel d'un point en mètres (même calcul que pointVersPixel de l'écran)."""
    u, v, w = M @ (x, y, 1.0)
    return float(u / w), float(v / w)


def zone_en_pixels(M: np.ndarray, zone_m) -> list[float]:
    """Une zone en mètres (x0, y0, x1, y1) → le rectangle [x, y, largeur, hauteur] qui l'englobe sur l'image."""
    x0, y0, x1, y1 = zone_m
    pts = np.array([projeter(M, a, b) for a in (x0, x1) for b in (y0, y1)])
    (u0, v0), (u1, v1) = pts.min(0), pts.max(0)
    return [round(float(u0), 1), round(float(v0), 1), round(float(u1 - u0), 1), round(float(v1 - v0), 1)]


def _echelle(echelle: dict) -> dict:
    sortie = {"etat": echelle["etat"], "source": echelle.get("source")}
    if echelle.get("raison"):
        sortie["raison"] = echelle["raison"]
    return sortie


def doutes_de_construction(logement: dict) -> list[dict]:
    """Ce que le moteur 3D refuserait de construire, dit comme un doute fort sur l'élément en cause.

    La 3D (moteur/geometrie.py) s'arrête à la première impossibilité : une ouverture sur une autre, ou trop
    engagée dans l'angle du mur. Sans ce doute, l'écran laisserait « Terminer » un logement qu'on ne peut pas bâtir."""
    import re

    from moteur.geometrie import calculer_briques
    from moteur.logement import Logement

    try:
        log = Logement.model_validate(logement)
        briques = calculer_briques(log)
    except ValueError as e:
        message = str(e)
        trouve = re.search(r"l'ouverture (\S+)", message) or re.search(r"du mur (\S+)", message)
        element = trouve.group(1) if trouve else None
        if "chevauche" in message:
            raison = "la 3D ne peut pas se construire : cette ouverture est sur une autre ouverture, ou trop engagée dans l'angle du mur"
        elif "angle" in message:
            raison = "la 3D ne peut pas se construire : cette ouverture déborde dans l'angle du mur, là où le mur voisin arrive"
        elif "se rejoignent" in message:
            raison = "la 3D ne peut pas se construire : plus de deux murs se rejoignent au même point"
        else:
            raison = f"la 3D ne peut pas se construire telle quelle ({re.sub(r'\\b[MOP]_?\\w*\\d+\\b', 'cet élément', message)})"
        return [{"code": "construction", "element": element, "gravite": "fort", "raison": raison}]
    except Exception:  # noqa: BLE001 — un logement que le format refuse est déjà signalé ailleurs
        return []
    from moteur.controle_maquette import trous_a_signaler  # B1 : une zone fermée sans pièce ferait un trou dans la maquette

    from moteur.controle_maquette import vides_remplis

    remplis = [{"code": "vide_rempli", "element": None, "gravite": "faible",
                "raison": f"petit espace fermé de {r['aire_m2']:.1f} m² sans pièce, rempli comme une gaine : placard ou WC oublié ?",
                "zone_m": r["zone_m"]} for r in vides_remplis(briques)]
    return remplis + [{"code": "zone_sans_piece", "element": None, "gravite": "fort",
             "raison": f"zone fermée de {t['aire_m2']:.1f} m² sans pièce : pièce oubliée, terrasse ou partie commune ? "
                       "(elle ferait un trou dans la 3D)",
             "zone_m": [t["x"], t["y"], t["x"] + t["largeur"], t["y"] + t["hauteur"]]}
            for t in trous_a_signaler(briques, log.hauteur_sous_plafond)]


LIMITE_MIN, LIMITE_ECART = 0.3, 0.08  # une limite sans mur : au moins 30 cm ; deux bords de pièces « se touchent » à 8 cm près
LIMITE_DANS_MUR = 1.0  # m : jusqu'où une limite sans mur se prolonge DANS le mur qu'elle rejoint (elle le traverse)


def limites_sans_mur(logement: dict) -> list[dict]:
    """Les LIMITES SANS MUR entre deux pièces du logement lu : là où les contours de deux pièces se touchent sans qu'un mur
    passe entre elles (cuisine ouverte sur l'entrée, entrée ouverte sur le séjour : le plan nomme deux pièces, sans cloison).
    POURQUOI (16/11/2026, app-004) : à l'ouverture, l'écran de vérification recalcule les pièces à partir des murs ; sans ces
    limites, trois pièces nommées par le plan fondaient en une seule (« Séjour 19 m² ») et la cuisine disparaissait, alors
    que le client dit « cuisine » pour ses photos. Format de l'écran : [{"debut": [x, y], "fin": [x, y]}] en mètres."""
    murs = [(np.array(m["debut"], float), np.array(m["fin"], float), float(m["epaisseur"])) for m in logement.get("murs", [])]

    def sur_un_mur(q) -> bool:
        for a, b, e in murs:
            ab = b - a
            s = float(np.clip(np.dot(q - a, ab) / max(float(ab @ ab), 1e-9), 0.0, 1.0))
            if float(np.linalg.norm(q - (a + s * ab))) <= e / 2 + 0.02:
                return True
        return False

    cotes = lambda piece: [(np.array(u, float), np.array(v, float)) for u, v in zip(piece["contour"], piece["contour"][1:] + piece["contour"][:1])]
    limites, pieces = [], logement.get("pieces", [])
    for i, pa in enumerate(pieces):
        for pb in pieces[i + 1:]:
            for a0, a1 in cotes(pa):
                d = a1 - a0
                long_a = float(np.linalg.norm(d))
                if long_a < LIMITE_MIN:
                    continue
                d = d / long_a
                n = np.array([-d[1], d[0]])
                for b0, b1 in cotes(pb):
                    if abs(float((b0 - a0) @ n)) > LIMITE_ECART or abs(float((b1 - a0) @ n)) > LIMITE_ECART:
                        continue  # pas sur la même ligne
                    t0, t1 = sorted((float((b0 - a0) @ d), float((b1 - a0) @ d)))
                    t0, t1 = max(t0, 0.0), min(t1, long_a)
                    if t1 - t0 < LIMITE_MIN:
                        continue
                    decal = n * (float((b0 - a0) @ n) + float((b1 - a0) @ n)) / 4  # à mi-chemin des deux bords
                    pas = np.arange(t0, t1 + 1e-9, 0.02)
                    libre = np.array([not sur_un_mur(a0 + d * s + decal) for s in pas])
                    k = 0
                    while k < len(pas):  # chaque morceau d'un seul tenant sans mur devient une limite
                        if not libre[k]:
                            k += 1; continue
                        j = k
                        while j + 1 < len(pas) and libre[j + 1]:
                            j += 1
                        if pas[j] - pas[k] >= LIMITE_MIN:
                            # La limite TRAVERSE le mur qu'elle rejoint à chaque bout (15/11/2026, app-004 : NT a raccourci un
                            # poteau à l'écran, la limite, qui s'arrêtait 4 cm dans le poteau, ne le touchait plus, et cuisine,
                            # entrée et séjour ont fondu en une seule pièce). Au moins 4 cm, au plus LIMITE_DANS_MUR.
                            s0, s1 = pas[k] - 0.04, pas[j] + 0.04
                            while pas[k] - s0 < LIMITE_DANS_MUR and sur_un_mur(a0 + d * (s0 - 0.02) + decal):
                                s0 -= 0.02
                            while s1 - pas[j] < LIMITE_DANS_MUR and sur_un_mur(a0 + d * (s1 + 0.02) + decal):
                                s1 += 0.02
                            u, v = a0 + d * s0 + decal, a0 + d * s1 + decal
                            limites.append({"debut": [round(float(u[0]), 3), round(float(u[1]), 3)], "fin": [round(float(v[0]), 3), round(float(v[1]), 3)]})
                        k = j + 1
    return limites


def verification_du_plan(plan: PlanLu, nom_image: str = "plan.png") -> dict | None:
    """Le contenu de verification.json ; None pour un plan refusé (rien à montrer : pas d'écran)."""
    g = plan.gardee
    if plan.decision == "refuse" or g.logement is None or g.details is None:
        return None
    M = matrice_calage(g.details, g.coloriage.shape, plan.source.image.shape, g.redressement)
    logement, sens_dessines = arcs_du_plan.poser(g.logement, np.asarray(Image.fromarray(plan.source.image).convert("L")), M)
    contredits = [{"element": i, "code": "sens_porte", "gravite": "faible",
                   "raison": "porte : l'arc dessiné sur le plan et la lecture ne disent pas le même sens d'ouverture ; celui de l'arc est posé"}
                  for i, lu in sens_dessines.items() if lu["sens"] and lu["avant"] and lu["sens"] != lu["avant"]]
    doutes = []
    for d in [*g.examen["doutes"], *doutes_de_construction(g.logement), *contredits]:
        sortie = {"element": d.get("element"), "raison": d["raison"], "code": d["code"], "gravite": d["gravite"]}
        if d.get("zone_m"):
            sortie["zone_px"] = zone_en_pixels(M, d["zone_m"])
        elif d.get("zone_px"):  # déjà en pixels de l'image (hors du logement lu : pas de mètres)
            sortie["zone_px"] = [float(v) for v in d["zone_px"]]
        if d.get("blocs_px"):
            sortie["blocs_px"] = [[float(v) for v in b] for b in d["blocs_px"]]
        doutes.append(sortie)
    v = {"schema": SCHEMA, "plan": nom_image, "calage": {"matrice": [[round(float(v), 10) for v in ligne] for ligne in M]},
         "echelle": _echelle(g.echelle), "logement": completer_finitions(logement), "doutes": doutes,
         "lecture": {"decision": plan.decision, "modele": g.modele, "aiguillage": plan.aiguillage, "preparateur": VERSION_PREPARATEUR}}
    limites = limites_sans_mur(g.logement)
    if limites:  # deux pièces nommées par le plan sans mur entre elles : l'écran garde la limite au lieu de les fondre en une
        v["limites"] = limites
    return v
