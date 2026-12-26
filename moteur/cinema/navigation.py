"""OÙ la caméra peut passer : la grille du logement (murs, fenêtres, meubles hauts, battants des portes ouvertes = obstacles),
les portes ouvertes pour la visite, la porte palière, le plus court chemin (Dijkstra) et le point de départ dans l'entrée."""
from __future__ import annotations

import heapq
import math
import os

import cv2
import numpy as np

from moteur import forme_portes, realisateur as rz
from moteur.cinema.reglages import BATTANT_EP, CIRCULATION, CONFORT_M, MARGE_M, PAS_M, SOUS_OBJET_M, SURVOL_MARGE_M


def _hauteur_meuble(m: dict) -> float:
    d = m.get("dimensions") or []
    return float(d[2]) if len(d) > 2 else 1.0


def etendue(m: dict) -> tuple[float, float]:
    """Le bas et le haut d'un meuble (m) : posé au sol, ou accroché en l'air (`altitude` = son bas : meuble haut de cuisine,
    étagère, suspension)."""
    bas = float(m.get("altitude") or 0.0)
    return bas, bas + _hauteur_meuble(m)


def au_dessus_du_vol(m: dict, hauteur_camera: float) -> bool:
    """L'objet est suspendu assez haut pour que la caméra passe DESSOUS (en descendant un peu si besoin)."""
    return etendue(m)[0] >= hauteur_camera + SOUS_OBJET_M


def bloque_le_vol(m: dict, hauteur_camera: float) -> bool:
    """Le meuble est un obstacle pour la caméra volante : trop haut pour être survolé, trop bas pour passer dessous (un meuble
    haut de cuisine de 1,40 à 2,10 m, une armoire). Avant le 12/11/2026, seule la hauteur comptait : un meuble haut accroché
    au mur passait pour un meuble bas, et la caméra l'aurait traversé."""
    return etendue(m)[1] > hauteur_camera - SURVOL_MARGE_M and not au_dessus_du_vol(m, hauteur_camera)


def battants_vus(portes: list) -> list[dict]:
    """Les battants des portes ouvertes, au format des meubles (2,05 m de haut : ils cachent la vue) : la caméra et son contrôleur
    les VOIENT comme dans le film (22/12/2026 : un battant cachait la moitié de l'image d'app-004, 0:31-0:34, sans être compté)."""
    sortie = []
    for p in portes:
        for k, coins in enumerate(battants_de(p)):
            q = np.asarray(coins, float)
            long = q[1] - q[0]
            sortie.append({"id": f"battant-{p['id']}" + ("-second" if k else ""), "position": [float(v) for v in q.mean(0)],
                           "dimensions": [float(np.linalg.norm(long)), BATTANT_EP, 2.05],
                           "face": math.degrees(math.atan2(long[1], long[0])) - 90.0})  # sa largeur est en travers de sa face
    return sortie


def battants_de(p: dict) -> list:
    """Les rectangles au sol des battants OUVERTS d'une porte : un, deux pour une porte à deux battants, aucun pour un passage
    sans porte (ou quand le vol n'a gardé que les gonds et l'angle : battants_du_vol les refait)."""
    return [q["battant"] for q in (p, p.get("second") or {}) if "battant" in q]


def _nombre_de_battants(o: dict) -> int:
    """Combien de battants a cette porte : un, sauf si les photos en montrent deux, ou aucun (moteur/dessin_portes.py)."""
    return int((o.get("dessin_porte") or {}).get("battants", 1))


def _rect(centre_a, centre_b, ep):
    return rz._rectangle(centre_a, centre_b, ep)


def _cotes(logement: dict, o: dict):
    """Les deux pièces de part et d'autre d'une ouverture (None = dehors), et le repère du mur."""
    m = next(m for m in logement["murs"] if m["id"] == o["mur"])
    a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
    d = (b - a) / np.linalg.norm(b - a)
    milieu = a + d * (o["position"] + o["largeur"] / 2)
    n = np.array([-d[1], d[0]])
    cotes = [next((p for p in logement["pieces"] if rz._dedans(tuple(milieu + n * s * (m["epaisseur"] / 2 + 0.15)),
                                                                p["contour"])), None) for s in (1, -1)]
    return cotes, a, d, n, m


def _battant(o: dict, a, d, n_gauche, gauche: bool, au_debut: bool, vers_id: str, ouverture: float = 90.0,
             epaisseur: float = 0.0) -> dict:
    """La porte ouverte de `ouverture` degrés (90 : d'équerre) : gonds au début ou à la fin de l'ouverture, battant vers la gauche
    ou la droite du mur. Au-delà de 90°, elle tourne autour du bord du mur (d'`epaisseur`), comme sur ses vrais gonds : autour de
    l'axe du mur, elle entrerait dedans. Une porte à deux battants (26/12/2026) : chacun tourne sur ses gonds, l'autre est « second »."""
    if _nombre_de_battants(o) == 2:
        un, autre = (_un_battant(_moitie(o, bout), a, d, n_gauche, gauche, bout, vers_id, ouverture, epaisseur) for bout in (au_debut, not au_debut))
        return {**un, "second": {k: autre[k] for k in ("gond", "angle_deg", "battant")}}
    return _un_battant(o, a, d, n_gauche, gauche, au_debut, vers_id, ouverture, epaisseur)


def _moitie(o: dict, au_debut: bool) -> dict:
    """La moitié d'une ouverture que ferme un battant d'une porte à deux battants, du côté de ses gonds."""
    l = float(o["largeur"]) / 2
    return {**o, "largeur": l, "position": float(o["position"]) + (0.0 if au_debut else l)}


def _un_battant(o: dict, a, d, n_gauche, gauche: bool, au_debut: bool, vers_id: str, ouverture: float, epaisseur: float) -> dict:
    s = o["position"] if au_debut else o["position"] + o["largeur"]
    vers = n_gauche if gauche else -n_gauche
    ferme = d if au_debut else -d
    gond = a + d * s + (vers * epaisseur / 2 if ouverture > 90.0 else 0.0)
    sens = 1.0 if ferme[0] * vers[1] - ferme[1] * vers[0] > 0 else -1.0
    t = math.radians(ouverture)
    ouvert = ferme * math.cos(t) + vers * math.sin(t)
    return {"id": o["id"], "gond": [round(float(gond[0]), 4), round(float(gond[1]), 4)],
            "angle_deg": round(sens * ouverture, 1), "vers": vers_id,
            "battant": _rect(gond + ouvert * 0.03, gond + ouvert * o["largeur"], BATTANT_EP)}


def battants_du_vol(logement: dict, portes: list[dict]) -> list[dict]:
    """Les portes ouvertes d'un vol déjà calculé (gond et angle, sans battant) → les mêmes avec leur battant, là où le film le met."""
    par_id, sortie = {o["id"]: o for o in logement.get("ouvertures", [])}, []
    for p in portes:
        o = par_id.get(p.get("id"))
        if "battant" in p or o is None or "gond" not in p:
            sortie.append(p)
            continue
        _, a, d, _, _ = _cotes(logement, o)
        milieu = a + d * (o["position"] + o["largeur"] / 2)
        long = float(o["largeur"]) / (2 if "second" in p else 1)

        def pose(q: dict) -> dict:
            gond = np.asarray(q["gond"], float)
            ferme = d if float(np.dot(milieu - gond, d)) > 0 else -d
            t = math.radians(float(q.get("angle_deg") or 0.0))
            ouvert = np.array([ferme[0] * math.cos(t) - ferme[1] * math.sin(t), ferme[0] * math.sin(t) + ferme[1] * math.cos(t)])
            return {**q, "battant": _rect(gond + ouvert * 0.03, gond + ouvert * long, BATTANT_EP)}
        sortie.append({**pose(p), **({"second": pose(p["second"])} if "second" in p else {})})
    return sortie


GONDS_CONTRE_LE_MUR = os.environ.get("ATELYA_GONDS_CONTRE_LE_MUR", "1") != "0"  # (0 : gonds au début du mur, comme avant)
PLUS_PRES_M = 0.1  # le battant se range du côté dont le mur est plus proche d'au moins ça : il cache le plus petit bout de la pièce
COTE_DU_BATTANT_M = 0.4  # mesuré au milieu du battant ouvert


def _gonds_au_debut(logement: dict, o: dict, piece: dict | None, a, d, vers) -> bool:
    """De quel bord s'ouvre une porte dont personne n'a dit le sens (22/12/2026) : le battant ouvert se range devant le mur le
    plus proche, comme dans un vrai logement ; au milieu de la pièce, il cachait la moitié de ce qu'on voit depuis le seuil.
    Au début du mur quand rien ne départage (comme avant), ou quand un meuble tient la place."""
    contour = np.asarray((piece or {}).get("contour") or [], float)
    if len(contour) < 3:
        return True
    ep = next(float(m["epaisseur"]) for m in logement["murs"] if m["id"] == o["mur"])
    meubles = [[tuple(q) for q in rz._rectangle_meuble(m)] for m in rz.meubles_du_logement(logement) if etendue(m)[0] < 2.0]

    def cote(au_debut: bool) -> tuple[float, bool]:
        bord = a + d * (o["position"] + (0.0 if au_debut else o["largeur"]))
        loin = _jusqu_au_contour(bord + vers * (ep / 2 + COTE_DU_BATTANT_M), -d if au_debut else d, contour)
        occupe = any(rz._dedans(tuple(bord + vers * r), poly) for poly in meubles for r in np.linspace(0.1, o["largeur"], 8))
        return loin, occupe
    (debut_m, debut_pris), (fin_m, fin_pris) = cote(True), cote(False)
    if debut_pris != fin_pris:
        return fin_pris
    return not fin_m < debut_m - PLUS_PRES_M


def _jusqu_au_contour(p, direction, contour: np.ndarray) -> float:
    """La distance de `p` au premier côté du contour dans cette direction (99 : rien, ou `p` hors du contour)."""
    if not rz._dedans(tuple(p), [tuple(q) for q in contour]):
        return 99.0
    mieux = 99.0
    for q, r in zip(contour, np.roll(contour, -1, 0)):
        e, w = r - q, q - p
        det = direction[0] * e[1] - direction[1] * e[0]
        if abs(det) < 1e-9:
            continue
        t, u = (w[0] * e[1] - w[1] * e[0]) / det, (w[0] * direction[1] - w[1] * direction[0]) / det
        if t > 1e-6 and 0.0 <= u <= 1.0:
            mieux = min(mieux, float(t))
    return mieux


def _portes(logement: dict, visitees: set | None, choisis: dict, film: bool = True) -> list[dict]:
    """Les portes ouvertes à 90° ; `choisis` {id: (gauche, au_debut)} impose le sens de certaines."""
    sortie = []
    for o in logement.get("ouvertures", []):
        if o["type"] != "porte":
            continue
        (gauche_p, droite_p), a, d, n_gauche, m = _cotes(logement, o)
        if gauche_p is None or droite_p is None:
            continue  # porte palière ou porte vers dehors
        if _nombre_de_battants(o) == 0:  # un passage sans porte (vu sur les photos) : on y passe toujours, et rien n'y tourne
            sortie.append({"id": o["id"], "angle_deg": 0.0, "vers": gauche_p["id"], "sans_battant": True, "_sens": (True, True)})
            continue
        if visitees is not None and not all(p["id"] in visitees or rz._type(p) in CIRCULATION for p in (gauche_p, droite_p)):
            continue
        sens = o.get("sens") or {}
        if "ouvre_vers" in sens:
            gauche = sens["ouvre_vers"] == "gauche"
        else:
            def rang(p):  # la pièce où s'ouvre la porte : pas une circulation, la plus petite
                return (rz._type(p) in CIRCULATION, rz._aire(p["contour"]))
            gauche = rang(gauche_p) < rang(droite_p)
        if "charniere" in sens or not (film and GONDS_CONTRE_LE_MUR) or (o.get("dessin_porte") or {}).get("couleur_autre_face"):
            # (une porte de deux couleurs garde ses gonds : le demi-tour de _passer_les_gonds échangerait ses faces)
            au_debut = sens.get("charniere", "debut") == "debut"
        else:
            au_debut = _gonds_au_debut(logement, o, gauche_p if gauche else droite_p, a, d, n_gauche if gauche else -n_gauche)
        if o["id"] in choisis:
            gauche, au_debut = choisis[o["id"]]
        porte = {**_battant(o, a, d, n_gauche, gauche, au_debut, (gauche_p if gauche else droite_p)["id"]),
                 "_sens": (gauche, au_debut)}
        if not au_debut and "charniere" not in sens:
            porte |= _passer_les_gonds(o, a, d)
        sortie.append(porte)
    return sortie


def _passer_les_gonds(o: dict, a, d) -> dict:
    """La maquette met les gonds au début du mur quand personne n'a dit le sens de la porte ; si le film les met à l'autre bout,
    la porte doit suivre (ouvrir_portes, dans Blender et dans Unreal). Une porte DESSINÉE (o.dessin_porte, 26/12/2026) fait un
    demi-tour sur place, autour du milieu de l'ouverture, avant de tourner : ses panneaux restent comptés depuis les gonds et sa
    béquille pointe toujours vers eux. La porte plate d'avant : seule sa poignée change de côté."""
    if not o.get("dessin_porte"):
        return {"glisser_poignee": _glisser_la_poignee(o, d)}
    milieu = a + d * (float(o["position"]) + float(o["largeur"]) / 2)
    return {"demi_tour": [round(float(milieu[0]), 4), round(float(milieu[1]), 4)]}


def _glisser_la_poignee(o: dict, d) -> list[float]:
    """La maquette pose la poignée à l'opposé des gonds, et les gonds au début du mur quand personne n'a dit le sens de la porte
    (moteur/habillage._porte). Si le film les met à l'autre bout, la poignée doit changer de côté aussi : de combien (x, y), porte
    fermée, avant de la tourner (ouvrir_portes, dans Blender et dans Unreal)."""
    from moteur.habillage import PROFIL

    glisse = 2 * (PROFIL + 0.08) - float(o["largeur"])  # de (largeur - PROFIL - 8 cm) à (PROFIL + 8 cm)
    return [round(float(d[0]) * glisse, 4), round(float(d[1]) * glisse, 4)]


# UNE PORTE OUVERTE NE BARRE JAMAIS UN PASSAGE (29/11/2026). Vu dans le film entier d'app-004 : la porte de la chambre, ouverte
# « dans la plus petite pièce » (le séjour), mettait son battant à 27 cm devant le passage sans porte entre l'entrée et le
# séjour : pour la caméra, le séjour et la chambre n'étaient plus atteignables, et le film (13,6 s) ne montrait que l'entrée et
# la salle d'eau, sans rien dire. Chaque porte dont le sens n'est pas donné essaie donc ses trois autres façons de s'ouvrir
# (de l'autre côté, gonds à l'autre bout) : on garde la règle habituelle, sauf si une autre façon rend atteignable au moins
# DEBLOQUE_M2 de sol en plus.
DEBLOQUE_M2 = 2.0


def sol_atteignable(logement: dict, portes: list[dict], hauteur_camera: float | None = None) -> float:
    """La plus grande surface de sol d'un seul tenant (m²) quand les portes sont ouvertes ainsi (leurs battants gênent)."""
    carte = Carte(logement, portes, hauteur_camera=hauteur_camera)
    tailles = np.bincount(carte.zones[carte.libre].ravel()) if carte.libre.any() else np.zeros(1)
    return float(tailles.max()) * PAS_M ** 2


def sens_des_battants(logement: dict, hauteur_camera: float | None = None, film: bool = True) -> dict:
    """{id de la porte: (gauche, au_debut)} pour les portes dont le sens habituel barrerait un passage. Calculé toutes portes
    intérieures ouvertes : le résultat ne dépend pas des pièces visitées (le contrôleur et le planificateur ont les mêmes)."""
    toutes = _portes(logement, None, {}, film)
    if not toutes:
        return {}

    def plus_grande_zone(ps) -> float:
        return sol_atteignable(logement, ps, hauteur_camera)

    par_id = {o["id"]: o for o in logement.get("ouvertures", [])}
    choisis, base = {}, plus_grande_zone(toutes)
    for i, porte in enumerate(toutes):
        o = par_id[porte["id"]]
        if o.get("sens") or "gond" not in porte:
            continue  # (un sens donné par quelqu'un ne se discute pas ; un passage sans porte n'en a pas)
        gauche, au_debut = porte["_sens"]
        (gauche_p, droite_p), a, d, n_gauche, _ = _cotes(logement, o)
        mieux = None
        for g, deb in ((not gauche, au_debut), (gauche, not au_debut), (not gauche, not au_debut)):
            essai = {**_battant(o, a, d, n_gauche, g, deb, (gauche_p if g else droite_p)["id"]), "_sens": (g, deb)}
            aire = plus_grande_zone(toutes[:i] + [essai] + toutes[i + 1:])
            if aire >= base + DEBLOQUE_M2 and (mieux is None or aire > mieux[0] + 1e-6):
                mieux = (aire, essai)
        if mieux is not None:
            base, toutes[i] = mieux
            choisis[o["id"]] = mieux[1]["_sens"]
    return choisis


def portes_ouvertes(logement: dict, visitees: set | None = None, film: bool = True, en_grand: bool | None = None) -> list[dict]:
    """Les portes OUVERTES pour la balade, comme un agent qui prépare une visite : seulement celles entre deux pièces visitées
    ou de circulation (entrée, dégagement) ; placards, WC, pièces non visitées et porte palière restent fermés. Le battant
    s'ouvre VERS L'INTÉRIEUR de la pièce (jamais dans le couloir ; entre deux pièces, dans la plus petite), sauf si le
    sens est donné (ouverture.sens) ou si, ouvert ainsi, il barrerait un passage (sens_des_battants) ; dans le film, en grand
    (_en_grand ; `en_grand=False` : d'équerre) ; `film=False` (les vues prises à la place des photos, que note le juge) :
    d'équerre, gonds au début du mur.
    Renvoie gonds, angle de rotation (degrés, sens trigonométrique du plan) et le rectangle occupé par le battant ouvert."""
    from moteur.cinema.reglages import VOL_HAUTEUR_M

    portes = _portes(logement, visitees, sens_des_battants(logement, VOL_HAUTEUR_M, film), film)
    if film and (PORTES_EN_GRAND if en_grand is None else en_grand):
        portes = _en_grand(logement, portes, VOL_HAUTEUR_M)
    return [{k: v for k, v in p.items() if k != "_sens"} for p in portes]


# UNE PORTE OUVERTE L'EST EN GRAND (22/12/2026). Ouverte d'équerre, elle se dressait au milieu de ce que la caméra regarde : dans
# app-004, la porte de la chambre cachait le séjour depuis l'entrée, et la caméra passait 3 s le nez dessus. Celui qui prépare une
# visite la pousse contre le mur : ici, aussi loin que le mur, les meubles et les autres portes le permettent. Mais une porte arrêtée à
# mi-course par un meuble avance dans la pièce où l'on entre : le film essaie donc les deux (promeneur.vol) et garde le mieux noté.
PORTES_EN_GRAND = os.environ.get("ATELYA_PORTES_EN_GRAND", "1") != "0"  # (0 : d'équerre, comme avant)
OUVERTURES_DEG = (170.0, 155.0, 140.0, 125.0, 110.0)
BATTANT_JEU_M = 0.04  # entre le battant et un meuble
# LA POIGNÉE dépasse du battant (26/12/2026) : elle n'entre ni dans un mur, ni dans un meuble qui monte jusqu'à elle. Là où le battant
# passe mais pas elle, la porte se referme de quelques degrés seulement, comme une vraie porte arrêtée par sa poignée.
POIGNEE_DEPASSE_M = forme_portes.EPAISSEUR / 2 + 0.07  # depuis l'axe du battant (le bouton rond, le plus gros)
POIGNEE_HAUTEUR_M = (0.90, 1.15)  # un meuble plus bas passe dessous, un meuble accroché plus haut passe dessus
POIGNEE_PAS_DEG = 5.0


def _en_grand(logement: dict, portes: list[dict], hauteur_camera: float) -> list[dict]:
    """Les mêmes portes, chacune poussée aussi loin que possible ; d'équerre si, ainsi, elles laissaient moins de passage."""
    par_id = {o["id"]: o for o in logement.get("ouvertures", [])}
    meubles = [rz._rectangle_meuble({**m, "dimensions": [float(m["dimensions"][0]) + 2 * BATTANT_JEU_M,
                                                         float(m["dimensions"][1]) + 2 * BATTANT_JEU_M]})
               for m in rz.meubles_du_logement(logement) if etendue(m)[0] < 2.0]
    a_sa_hauteur = [[tuple(c) for c in rz._rectangle_meuble(m)] for m in rz.meubles_du_logement(logement)
                    if etendue(m)[0] < POIGNEE_HAUTEUR_M[1] and etendue(m)[1] > POIGNEE_HAUTEUR_M[0]]
    sortie = list(portes)
    for i, porte in enumerate(portes):
        if "gond" not in porte:
            continue  # un passage sans porte
        o = par_id[porte["id"]]
        (gauche_p, droite_p), a, d, n_gauche, m = _cotes(logement, o)
        gauche, au_debut = porte["_sens"]
        piece = gauche_p if gauche else droite_p
        genes = [*meubles, *(b for k, q in enumerate(sortie) if k != i for b in battants_de(q))]

        def a_la_place(essai: dict) -> tuple[bool, bool]:
            """(le battant tient dans la pièce sans toucher un meuble, sa poignée aussi)"""
            places, poignees = [], []
            for q in (essai, essai.get("second")):
                if q:
                    gond, coins = np.asarray(q["gond"]), np.asarray(q["battant"], float)
                    axe = (coins[1] + coins[2]) / 2 - gond
                    places += [gond + axe * r for r in np.linspace(0.25, 1.0, 9)]
                    u = axe / np.linalg.norm(axe)
                    poignees += [gond + axe - u * forme_portes.AXE_DE_LA_POIGNEE + s * POIGNEE_DEPASSE_M * np.array([-u[1], u[0]]) for s in (1, -1)]
            return tuple(all(rz._dedans(tuple(p), piece["contour"]) for p in points)
                         and not any(rz._dedans(tuple(p), [tuple(c) for c in poly]) for poly in polys for p in points)
                         for points, polys in ((places, genes), (poignees, a_sa_hauteur)))

        for ouverture, suivante in zip(OUVERTURES_DEG, (*OUVERTURES_DEG[1:], 90.0)):
            angle, essai, (battant, poignee) = ouverture, None, (True, False)
            while battant and not poignee and angle > suivante:
                essai = _battant(o, a, d, n_gauche, gauche, au_debut, piece["id"], angle, float(m["epaisseur"]))
                battant, poignee = a_la_place(essai)
                angle -= POIGNEE_PAS_DEG
            if battant and poignee:
                sortie[i] = {**porte, **essai}
                break
    if any(q is not p for p, q in zip(portes, sortie)) and \
            sol_atteignable(logement, sortie, hauteur_camera) < sol_atteignable(logement, portes, hauteur_camera) - 0.5:
        return portes
    return sortie


SEUIL_PHOTO_M = 0.35  # l'appareil d'une photo est « dans l'embrasure » d'une porte : à moins d'une demi-porte de son passage


def portes_du_seuil(logement: dict, x: float, y: float, seuil: float = SEUIL_PHOTO_M, cap: float | None = None) -> list[dict]:
    """Les portes à OUVRIR pour filmer depuis la place d'une photo : celles dont l'appareil occupe l'embrasure (à moins de
    `seuil` du passage). Un photographe qui se tient sur le seuil d'une pièce a la porte ouverte ; dans la maquette toutes
    les portes sont fermées, et le battant fermé cachait la moitié de l'image (salle d'eau d'app-004, 24/11/2026, dès que
    l'appareil a été remis à sa vraie place, sur le seuil). Même forme que portes_ouvertes, sans le rectangle du battant
    (prête à écrire en JSON pour le réglage « portes_ouvertes » du film).
    `cap` (degrés, la direction du regard de l'appareil) : le battant s'ouvre alors DANS LE DOS de l'appareil, vers la pièce où
    se tient le photographe (30/11/2026, salle d'eau du logement A : ouvert « dans la plus petite pièce », le battant était
    juste devant l'objectif et cachait toute la salle d'eau ; sur la photo on ne le voit pas)."""
    c = np.array([float(x), float(y)])
    sortie = []
    for p in portes_ouvertes(logement, film=False):
        o = next(o for o in logement["ouvertures"] if o["id"] == p["id"])
        m = next(m for m in logement["murs"] if m["id"] == o["mur"])
        a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        d = (b - a) / np.linalg.norm(b - a)
        p0, p1 = a + d * o["position"], a + d * (o["position"] + o["largeur"])
        t = float(np.clip(np.dot(c - p0, p1 - p0) / np.dot(p1 - p0, p1 - p0), 0.0, 1.0))
        if float(np.linalg.norm(c - (p0 + t * (p1 - p0)))) < seuil:
            if cap is not None and "gond" in p and not (o.get("sens") or {}).get("ouvre_vers"):
                (gauche_p, droite_p), a_, d_, n_gauche, _ = _cotes(logement, o)
                regard = np.array([math.cos(math.radians(cap)), math.sin(math.radians(cap))])
                gauche = float(np.dot(n_gauche, regard)) < 0  # le battant part du côté opposé au regard
                au_debut = (o.get("sens") or {}).get("charniere", "debut") == "debut"
                p = _battant(o, a_, d_, n_gauche, gauche, au_debut, ((gauche_p if gauche else droite_p) or {}).get("id"))
            sortie.append(sans_rectangles(p))
    return sortie


def sans_rectangles(p: dict) -> dict:
    """Une porte ouverte prête à écrire pour le film : ses gonds et son angle, sans le rectangle de ses battants."""
    sortie = {k: v for k, v in p.items() if k != "battant"}
    if "second" in p:
        sortie["second"] = {k: v for k, v in p["second"].items() if k != "battant"}
    return sortie


PORTES_FERMEES_SUR = ("placard", "wc", "buanderie", "rangement", "cellier", "dressing")  # ce qu'on ne montre pas porte ouverte
PRES_DU_BATTANT_M = 0.30  # un battant ouvert à moins de cette distance de l'appareil lui boucherait la vue
BATTANT_DEVANT_M = 1.2  # … ou un battant ouvert DEVANT l'appareil, à moins de cette distance,
BATTANT_DEVANT_PART = 0.33  # qui prend plus de cette part de ce qu'il regarde
DEMI_CHAMP_DEG = 40.0  # ce que l'appareil regarde : de part et d'autre de son cap (une photo d'annonce : 80 à 100° de champ)


def part_de_vue_bouchee(c, cap: float, coins, portee: float = BATTANT_DEVANT_M, rayons: int = 41) -> float:
    """La part de ce que l'appareil regarde (± DEMI_CHAMP_DEG autour de son cap) qu'un battant ouvert, de coins `coins`,
    bouche à moins de `portee` mètres. Pourquoi (7/12/2026, app-005, vue de l'entrée) : le battant passait à 40 cm DEVANT
    l'appareil, donc au-delà de PRES_DU_BATTANT_M, et l'image de la base vide était noire (le battant et rien d'autre)."""
    c, coins = np.asarray(c, float), np.asarray(coins, float)
    bouches = 0
    for angle in np.radians(np.linspace(cap - DEMI_CHAMP_DEG, cap + DEMI_CHAMP_DEG, rayons)):
        r = np.array([math.cos(angle), math.sin(angle)])
        for i in range(len(coins)):
            p, q = coins[i], coins[(i + 1) % len(coins)]
            e = q - p
            det = r[0] * (-e[1]) - r[1] * (-e[0])
            if abs(det) < 1e-12:
                continue
            w = p - c
            t = (w[0] * (-e[1]) - w[1] * (-e[0])) / det  # la distance le long du rayon
            s = (r[0] * w[1] - r[1] * w[0]) / det  # la place le long du côté du battant
            if 0.0 < t < portee and 0.0 <= s <= 1.0:
                bouches += 1
                break
    return bouches / rayons


def portes_pour_une_photo(logement: dict, x: float, y: float, cap: float | None = None) -> list[dict]:
    """Les portes OUVERTES pour filmer depuis la place d'une photo (30/11/2026) : les mêmes que dans le film entier — les
    portes entre deux pièces que l'on montre, mais d'équerre (portes_ouvertes, film=False ; depuis le 22/12/2026, le film les
    pousse contre le mur : la note de la base ne doit pas bouger pour une affaire de caméra) — car c'est ainsi que le
    client verra le logement, et c'est presque toujours ainsi que la photo le montre (état des lieux du 29/11 : portes fermées
    dans le film là où la photo les montre ouvertes sur la pièce d'à côté, ~9 vues sur 39). Restent fermées : placards, WC,
    rangements, la porte palière ; et une porte dont le battant ouvert passerait à moins de PRES_DU_BATTANT_M de l'appareil,
    ou juste devant lui (part_de_vue_bouchee, quand le cap est donné) : il lui boucherait la vue ; sauf si l'appareil est sur
    son seuil (portes_du_seuil : elle est forcément ouverte).
    Même forme que portes_du_seuil (prête pour le réglage « portes_ouvertes » du film)."""
    c = np.array([float(x), float(y)])
    montrees = {p["id"] for p in logement["pieces"] if rz._type(p) not in PORTES_FERMEES_SUR}
    du_seuil = {p["id"]: p for p in portes_du_seuil(logement, x, y, cap=cap)}
    sortie = dict(du_seuil)
    for p in portes_ouvertes(logement, montrees, film=False):
        if p["id"] in sortie:
            continue
        if any(_bouche_la_vue(c, cap, np.asarray(coins, float)) for coins in battants_de(p)):
            continue
        sortie[p["id"]] = sans_rectangles(p)
    return list(sortie.values())


def _bouche_la_vue(c, cap: float | None, coins) -> bool:
    """Un battant ouvert trop près de l'appareil, ou juste devant lui (portes_pour_une_photo)."""
    pres = min(_distance_au_segment(c, coins[i], coins[(i + 1) % len(coins)]) for i in range(len(coins)))
    if pres < PRES_DU_BATTANT_M or rz._dedans(tuple(c), [tuple(q) for q in coins]):
        return True
    return cap is not None and part_de_vue_bouchee(c, cap, coins) > BATTANT_DEVANT_PART


def _distance_au_segment(c, a, b) -> float:
    t = float(np.clip(np.dot(c - a, b - a) / max(float(np.dot(b - a, b - a)), 1e-12), 0.0, 1.0))
    return float(np.linalg.norm(c - (a + t * (b - a))))


def porte_palliere(logement: dict) -> str | None:
    """La porte d'entrée du logement : une porte du pourtour de l'entrée qui ne donne sur aucune autre pièce."""
    entree = next((p for p in logement["pieces"] if rz._type(p) == "entree"), None)
    for o in logement.get("ouvertures", []):
        if o["type"] != "porte":
            continue
        cotes = [p["id"] if p else None for p in _cotes(logement, o)[0]]
        if entree and entree["id"] in cotes and None in cotes:
            return o["id"]
    return None


# UN PASSAGE SANS PORTE N'EST PAS UN MUR (23/12/2026). La lecture du plan l'écrit parfois comme un trou entre deux murs, sans
# « ouverture » (app-006 : 1,73 m entre le dégagement et la salle à manger). La bande entre les deux pièces, large comme le mur absent,
# n'appartenait à aucune pièce : infranchissable, et les deux séjours n'étaient jamais filmés. Les murs, eux, restent des obstacles.
TROU_M = 0.4  # deux pièces plus éloignées que ça ne se touchent pas


class Carte:
    """La grille où l'on peut passer, et le plus court chemin (Dijkstra, 8 voisins, coût plus fort près des obstacles)."""

    def __init__(self, logement: dict, portes: list[dict], hauteur_camera: float | None = None):
        scene = rz.Scene2D(logement, portes_fermees=False)  # le vide des portes ; celles qui restent fermées sont rebouchées plus bas
        murs = {m["id"]: m for m in logement["murs"]}
        pts = np.concatenate([np.asarray(p["contour"], float) for p in logement["pieces"]])
        self.mini = pts.min(0) - 0.5
        maxi = pts.max(0) + 0.5
        self.forme = (int((maxi[1] - self.mini[1]) / PAS_M) + 1, int((maxi[0] - self.mini[0]) / PAS_M) + 1)
        dedans = np.zeros(self.forme, np.uint8)
        for p in logement["pieces"]:
            cv2.fillPoly(dedans, [self._pixels(p["contour"])], 1)
        obstacles = np.zeros(self.forme, np.uint8)
        # les portes ouvertes : le passage (dans l'épaisseur du mur) est praticable, le battant ouvert est un obstacle
        ouvertes = {p["id"] for p in portes}
        for o in logement.get("ouvertures", []):
            if o["type"] == "porte" and o["id"] in ouvertes:
                m = murs[o["mur"]]
                a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
                d = (b - a) / np.linalg.norm(b - a)
                passage = _rect(a + d * o["position"], a + d * (o["position"] + o["largeur"]), m["epaisseur"] + 0.3)
                cv2.fillPoly(dedans, [self._pixels(passage)], 1)
        # un passage sans porte, écrit comme un simple trou entre deux murs : là où rien ne sépare deux pièces, on passe
        a_cote = cv2.distanceTransform(1 - dedans, cv2.DIST_L2, 5) * PAS_M <= TROU_M / 2
        entre_deux = (cv2.distanceTransform(a_cote.astype(np.uint8), cv2.DIST_L2, 5) * PAS_M > TROU_M / 2) & (dedans == 0)
        dedans[entre_deux] = 1
        # un meuble assez bas pour être SURVOLÉ, ou suspendu assez haut pour passer dessous (caméra volante), n'est pas un
        # obstacle ; un meuble accroché à hauteur de caméra (meuble haut de cuisine) en est un
        meubles = [poly for m, poly in scene.meubles if hauteur_camera is None or bloque_le_vol(m, hauteur_camera)]
        for poly in scene.pleins + scene.fenetres + meubles + [b for p in portes for b in battants_de(p)]:
            cv2.fillPoly(obstacles, [self._pixels(poly)], 1)
        # murs des portes fermées (porte palière) : obstacles
        for o in logement.get("ouvertures", []):
            if o["type"] == "porte" and o["id"] not in ouvertes:
                m = murs[o["mur"]]
                a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
                d = (b - a) / np.linalg.norm(b - a)
                cv2.fillPoly(obstacles, [self._pixels(_rect(a + d * o["position"], a + d * (o["position"] + o["largeur"]),
                                                             m["epaisseur"]))], 1)
        libre = (dedans == 1) & (obstacles == 0)
        self.distance = cv2.distanceTransform(libre.astype(np.uint8), cv2.DIST_L2, 5) * PAS_M
        self.libre = self.distance >= MARGE_M
        self.cout = 1.0 + 2.5 * np.clip((CONFORT_M - self.distance) / CONFORT_M, 0, 1)
        _, self.zones = cv2.connectedComponents(self.libre.astype(np.uint8), connectivity=8)

    def _pixels(self, poly) -> np.ndarray:
        p = np.asarray(poly, float)
        return np.stack([(p[:, 0] - self.mini[0]) / PAS_M, (p[:, 1] - self.mini[1]) / PAS_M], 1).round().astype(np.int32)

    def case(self, xy) -> tuple[int, int]:
        return int(round((xy[1] - self.mini[1]) / PAS_M)), int(round((xy[0] - self.mini[0]) / PAS_M))

    def xy(self, case) -> tuple[float, float]:
        return float(self.mini[0] + case[1] * PAS_M), float(self.mini[1] + case[0] * PAS_M)

    def plus_proche_libre(self, xy, dans=None) -> tuple[int, int]:
        i, j = self.case(xy)
        cases = np.argwhere(self.libre & (dans if dans is not None else True))
        if len(cases) == 0:
            raise ValueError("aucune case libre")
        k = int(np.argmin((cases[:, 0] - i) ** 2 + (cases[:, 1] - j) ** 2))
        return int(cases[k, 0]), int(cases[k, 1])

    def chemin(self, depart, arrivee, malus=None) -> list[tuple[int, int]]:
        h, w = self.forme
        cout = self.cout if malus is None else self.cout + malus
        dist = {depart: 0.0}
        venu = {}
        tas = [(0.0, depart)]
        voisins = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        while tas:
            c, u = heapq.heappop(tas)
            if u == arrivee:
                break
            if c > dist.get(u, math.inf):
                continue
            for di, dj in voisins:
                v = (u[0] + di, u[1] + dj)
                if not (0 <= v[0] < h and 0 <= v[1] < w) or not self.libre[v]:
                    continue
                nc = c + math.hypot(di, dj) * cout[v]
                if nc < dist.get(v, math.inf):
                    dist[v], venu[v] = nc, u
                    heapq.heappush(tas, (nc, v))
        if arrivee not in dist:
            raise ValueError(f"pas de chemin de {self.xy(depart)} à {self.xy(arrivee)}")
        chemin = [arrivee]
        while chemin[-1] != depart:
            chemin.append(venu[chemin[-1]])
        return chemin[::-1]

    def masque_piece(self, piece) -> np.ndarray:
        m = np.zeros(self.forme, np.uint8)
        cv2.fillPoly(m, [self._pixels(piece["contour"])], 1)
        return m.astype(bool)

    def loin_du_bord(self, piece) -> np.ndarray:
        """La distance (m) de chaque case de la pièce à son contour, mur ou pas (0 dehors)."""
        return cv2.distanceTransform(self.masque_piece(piece).astype(np.uint8), cv2.DIST_L2, 5) * PAS_M

    def degage(self, xy, marge: float) -> bool:
        """Le point est dans la grille et à au moins `marge` m de tout obstacle."""
        i, j = self.case(xy)
        return 0 <= i < self.forme[0] and 0 <= j < self.forme[1] and self.distance[i, j] >= marge


def distances_depuis(carte: Carte, depart) -> dict:
    """Coût du plus court chemin depuis `depart` vers toutes les cases (Dijkstra complet)."""
    h, w = carte.forme
    dist = {depart: 0.0}
    tas = [(0.0, depart)]
    voisins = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    while tas:
        c, u = heapq.heappop(tas)
        if c > dist.get(u, math.inf):
            continue
        for di, dj in voisins:
            v = (u[0] + di, u[1] + dj)
            if not (0 <= v[0] < h and 0 <= v[1] < w) or not carte.libre[v]:
                continue
            nc = c + math.hypot(di, dj) * carte.cout[v]
            if nc < dist.get(v, math.inf):
                dist[v] = nc
                heapq.heappush(tas, (nc, v))
    return dist


def depart_dans_l_entree(logement: dict, carte: Carte, entree: dict) -> tuple[int, int]:
    """Le point de départ : dans l'entrée, au plus près de la porte palière (ou au centre de l'entrée s'il n'y en a pas)."""
    palliere = porte_palliere(logement)
    if palliere:
        o = next(o for o in logement["ouvertures"] if o["id"] == palliere)
        m = next(m for m in logement["murs"] if m["id"] == o["mur"])
        a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        d = (b - a) / np.linalg.norm(b - a)
        repere = a + d * (o["position"] + o["largeur"] / 2)
    else:
        repere = np.asarray(entree["contour"], float).mean(0)
    return carte.plus_proche_libre(repere, carte.masque_piece(entree))


# PASSAGE DES PORTES (cinématique, étape 4, 12/11/2026) : le plus court chemin longe le mur puis tourne au dernier moment dans la
# porte ; la caméra, qui regarde là où elle va, avait le nez sur le mur en sortant des pièces (app-002 : 25-27 s et 38-40 s, mur
# à 0,2-0,3 m au centre de l'image, 6,8 s du film « nez au mur »). Comme un cadreur : on s'aligne FACE à la porte un peu avant, on
# la franchit droit, on en ressort droit, en regardant à travers.
PORTE_APPROCHE_M = (0.9, 0.7, 0.5)  # distance du point d'alignement, de part et d'autre (la plus grande qui tient)
PORTE_ZONE_M = 0.6  # on raccorde le chemin d'origine à ça au-delà du point d'alignement
PORTE_GARDE_M = 1.2  # un arrêt de la visite (cœur, point de vue) plus près que ça de la porte : on n'y touche pas


def _libre(carte: Carte, q) -> bool:
    i, j = carte.case(tuple(q))
    return 0 <= i < carte.forme[0] and 0 <= j < carte.forme[1] and bool(carte.libre[i, j])


def redresser_aux_portes(chemin: list, carte: Carte, logement: dict, portes: list[dict], gardes_xy: list) -> list:
    """Le chemin (cases) où chaque porte ouverte franchie l'est DROIT : point d'alignement en face de la porte de chaque côté
    (sur la normale du mur, à PORTE_APPROCHE_M), ligne droite entre les deux par le milieu de la porte. Sans place pour
    s'aligner, ou près d'un arrêt de la visite (`gardes_xy`), la porte garde le chemin d'origine."""
    par_id = {o["id"]: o for o in logement.get("ouvertures", [])}
    xy = np.array([carte.xy(c) for c in chemin], float)
    travaux = []
    for p in portes:
        o = par_id.get(p["id"])
        if o is None:
            continue
        _, a, d, n, m = _cotes(logement, o)
        centre = a + d * (o["position"] + o["largeur"] / 2)
        ecarts = np.linalg.norm(xy - centre, axis=1)
        i = int(np.argmin(ecarts))
        if ecarts[i] > max(0.35, o["largeur"] / 2) or any(np.linalg.norm(np.asarray(g) - centre) < PORTE_GARDE_M for g in gardes_xy):
            continue
        avant = xy[max(0, i - 6)] - centre
        cote = 1.0 if float(np.dot(avant, n)) >= 0 else -1.0
        for approche in PORTE_APPROCHE_M:
            A, B = centre + n * cote * approche, centre - n * cote * approche
            ligne = [A + (B - A) * t for t in np.linspace(0, 1, max(2, int(2 * approche / PAS_M) + 1))]
            if all(carte.degage(tuple(q), MARGE_M) for q in (A, B)) and all(_libre(carte, q) for q in ligne):
                break
        else:
            continue
        rayon = approche + PORTE_ZONE_M
        e = i
        while e > 0 and ecarts[e - 1] <= rayon:
            e -= 1
        x = i
        while x < len(chemin) - 1 and ecarts[x + 1] <= rayon:
            x += 1
        if e == 0 or x == len(chemin) - 1:
            continue  # la porte est au tout début ou à la toute fin du vol : on n'y touche pas
        travaux.append((e, x, A, B, ligne))
    for e, x, A, B, ligne in sorted(travaux, key=lambda t: -t[0]):
        if any(e2 <= x and e <= x2 for e2, x2, *_ in travaux if (e2, x2) != (e, x) and e2 > e):
            continue  # deux portes trop proches : on garde la plus en aval
        try:
            cases_ligne = []
            for q in ligne:
                c = carte.case(tuple(q))
                if not cases_ligne or cases_ligne[-1] != c:
                    cases_ligne.append(c)
            nouveau = carte.chemin(chemin[e], cases_ligne[0])[:-1] + cases_ligne + carte.chemin(cases_ligne[-1], chemin[x])[1:]
        except Exception:  # noqa: BLE001 : pas de chemin : on garde l'ancien
            continue
        if len(nouveau) < 2:
            continue
        chemin = chemin[:e] + nouveau + chemin[x + 1:]
    return chemin
