r"""LES PHOTOS LUES, POSÉES PAR ATELYA : de « ce que chaque rectangle montre » au logement (essai du 16/11/2026).

Pourquoi : dans l'essai « Claude lit les photos » (accord de NT du 16/11/2026), Claude ne donne que le SENS (moteur/lecture_photos.py :
la sorte de chaque rectangle numéroté, les doublons, les faux, la famille du sol, ce qui manque). Tout le reste est fait ici, par
Atelya, avec la place des appareils qu'il connaît déjà :
- un meuble POSÉ AU SOL (canapé, bureau, commode, meubles de cuisine…) : par son pied, comme avant (moteur/reperer_meubles.py),
  mais avec la sorte lue au lieu du mot du détecteur ; deux vues ne se fondent que si elles ont la MÊME sorte ;
- un meuble LIBRE (canapé, table, table basse, lit) prend sa VRAIE TAILLE, mesurée sur le dessus du meuble dans le relief de
  la photo (`emprise_d_un_meuble`, 17/11/2026) ; les chaises et tabourets sont rangés autour de leur table (moteur/tablees.py) ;
- un luminaire SUSPENDU : par la profondeur (moteur/objets_accroches.py), seulement là où la lecture dit « suspension » ;
- un objet AU MUR que la maquette sait porter (télévision, tableau, miroir, horloge, meubles hauts de cuisine) : la profondeur
  mesurée dans son rectangle donne sa place à 10-15 % près, puis il est collé au mur du PLAN le plus proche (à moins de 80 cm) ;
  loin de tout mur, il reste où il est mesuré (une télévision sur une cloison-meuble que le plan n'a pas) ;
- les ÉQUIPEMENTS du logement (cheminée, radiateur, évier, four, baignoire, WC, appliques, rideaux, passe-plat…) : posés
  par moteur/equipements.py (adossés à un mur, encastrés dans un meuble de cuisine, au plafond ; rideaux à leur fenêtre ;
  passe-plat percé dans son mur), dessinés par moteur/blender/equipements.py (16/11/2026) ;
- les BAIES : un rectangle lu « porte_fenetre » ou « fenetre » vote pour la baie du plan que ses rayons touchent ;
- les SOLS : la famille que la lecture donne à la pièce où se tient le photographe.

La même pose sert à comparer, sur les mêmes rectangles, la sorte du DÉTECTEUR et la sorte LUE (moteur.lecture_photos.
objets_du_detecteur / objets_lus) : la différence est ce que la lecture apporte. Rien de ceci n'est en service.
"""
from __future__ import annotations

import math
import os

import numpy as np

# le filigrane de l'agence effacé des photos (3/12/2026) ; ATELYA_FILIGRANE=0 = comme avant
FILIGRANE = os.environ.get("ATELYA_FILIGRANE", "1") != "0"

VERSION = "0.1.0"
# accrochés au mur que la maquette sait porter : sorte → (largeur, épaisseur, hauteur courantes), (bas le plus bas, le plus haut)
AU_MUR = {"television": ((1.1, 0.08, 0.65), (0.3, 1.5)), "tableau": ((0.6, 0.03, 0.8), (0.6, 1.9)),
          "miroir": ((0.6, 0.04, 0.9), (0.0, 1.8)), "horloge": ((0.5, 0.05, 0.5), (1.0, 2.0)),
          "meuble_cuisine_haut": ((1.8, 0.35, 0.7), (1.3, 1.7))}
BAIES = ("fenetre", "porte_fenetre")
COLLE_AU_MUR_M = 0.8  # un objet accroché mesuré à moins de 80 cm d'un mur est sur ce mur
DE_BIAIS_MIN = 0.35  # borne de la correction de largeur d'un objet vu très de biais
FUSION_MUR_M = 0.9  # deux vues de la même sorte à moins de 90 cm (photos différentes) sont le même objet accroché
MEME_OBJET_M = 0.3  # … et à moins de 30 cm, même sur une seule photo
RAYONS_BAIE, RAYONS_MIN = 9, 3  # rayons tirés dans la largeur d'une baie lue ; il en faut 3 sur la même baie du plan
LARGEUR_MAX_M = 3.5
REFLETS = ("miroir",)  # objets dont le relief lu est celui du reflet, pas le leur (2/12/2026)
PASSE_PORTE_M = 0.12  # un rayon qui touche une porte repart 12 cm plus loin (l'épaisseur de la cloison)
BAS_AU_SOL_M = 0.25  # le bas d'un rectangle mesuré à plus de 25 cm du sol n'est pas le pied du meuble
POIDS_PROFONDEUR = 0.5  # poids d'une place tirée de la profondeur (moins sûre qu'un pied bien vu) dans la fusion entre photos
DERRIERE_LE_MUR_M = 0.6  # un meuble tombé à moins de 60 cm derrière un mur est ramené contre ce mur
CACHE_M = 0.05  # un meuble d'une autre pièce est gardé seulement si aucun mur plein n'est devant lui (vu par une porte)
POINTS_COEUR_MIN = 20  # points mesurés qu'il faut dans le cœur d'un rectangle pour en tirer une profondeur
PIED_CACHE = ("chaise", "fauteuil", "table", "lampe", "plante")  # groupes de petits meubles isolés dont le pied peut être caché
EPAISSEUR_VUE_M = 0.6  # dans le rectangle, les points à moins de 60 cm de la distance du cœur sont le meuble
MOITIE = 0.6  # un meuble vu moins large que 60 % de la plus petite largeur de sa sorte n'est pas à la distance mesurée
COEUR_LIBRE_MIN = 0.5  # part du cœur du rectangle qui doit rester visible (ni cachée par un meuble de devant, ni sans mesure)
DEVANT_PX = 12  # un meuble dont le bas du rectangle est 12 px plus bas dans l'image est posé devant (plus près de l'appareil)


def rayon(cam, u: float, v: float) -> tuple[float, float]:
    """La direction à plat (degrés) et la pente (montée par mètre à plat) du rayon qui part de l'appareil vers le pixel (u, v)."""
    from moteur.camera_photo import axes

    _, _, _, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    d = vue + (u - u0) / f * droite - (v - v0) / f * haut
    plat = float(np.hypot(d[0], d[1]))
    return math.degrees(math.atan2(d[1], d[0])), (float(d[2]) / plat if plat > 1e-6 else 0.0)


def mur_le_plus_proche(point, logement: dict, vers) -> tuple[np.ndarray, np.ndarray, float] | None:
    """La face de mur la plus proche du point, parmi celles qu'on voit depuis `vers` (leur pièce est du côté de `vers`) :
    (pied sur cette face, normale unitaire tournée vers `vers`, distance)."""
    from moteur.sol_a_plat import dans_polygone

    p, v = np.asarray(point, float), np.asarray(vers, float)
    meilleur = None
    for piece in logement["pieces"]:
        c = np.asarray(piece["contour"], float)
        for a, b in zip(c, np.roll(c, -1, axis=0)):
            ab = b - a
            L2 = float(ab @ ab)
            if L2 < 1e-9:
                continue
            q = a + float(np.clip((p - a) @ ab / L2, 0.0, 1.0)) * ab
            d = float(np.linalg.norm(p - q))
            if meilleur is not None and d >= meilleur[2]:
                continue
            n = np.array([-ab[1], ab[0]]) / math.sqrt(L2)
            if (v - q) @ n < 0:
                n = -n
            dedans = q + 0.05 * n
            if not dans_polygone(np.array([dedans[0]]), np.array([dedans[1]]), piece["contour"])[0]:
                continue  # l'autre face du mur (celle de la pièce voisine), qu'on ne voit pas d'ici
            meilleur = (q, n, d)
    return meilleur


# UN TABLEAU EST PLAT : IL PORTE L'IMAGE MÊME QUE LA PHOTO EN MONTRE (semaine en autonomie, 30/11/2026). Avant : un tableau
# quelconque du catalogue, de la bonne taille. Maintenant : le rectangle du tableau, découpé dans la photo du client (cadre
# compris), est gardé avec chaque vue ; à la fusion c'est la vue la plus grande et entière qui donne l'image ; elle est écrite
# dans le meuble (champ `image`) et posée sur un panneau à ses mesures (moteur/blender/poser_meubles.py). C'est « le même
# tableau » : rien n'est inventé. Limites : ce qui passe DEVANT le tableau sur la photo (une lampe, une plante) est recopié
# avec lui ; une vue de biais est seulement étirée à la largeur mesurée.
IMAGE_RECOPIEE = ("tableau",)
IMAGE_COTE_MAX = 512  # grand côté (pixels) de l'image gardée
IMAGE_COTE_MIN = 40  # un rectangle plus petit sur la photo ne montre rien de lisible : modèle du catalogue
RECOPIER_LES_TABLEAUX = True  # (interrupteur : False = un tableau du catalogue, comme avant)
HAUTEUR_ENTIERE = True  # la hauteur = celle du rectangle entier (False = celle du cœur du relief, comme avant)…
# … pour les TABLEAUX seulement : leur rectangle est serré sur le cadre (prouvé : sur les vues de face, la forme du rectangle et
# la forme mesurée s'accordent alors à 1 %). Essayé sur toutes les sortes le 30/11/2026 et écarté : le rectangle d'une
# télévision ou d'un meuble haut prend aussi ce qui est autour (télévisions carrées, meuble haut de 1,33 m, une télévision
# retirée faute de place). Les miroirs et les télévisions restent donc trop bas d'un tiers : à reprendre avec un juge.
HAUTEUR_DU_RECTANGLE = ("tableau",)
TELEVISION_FORME = 9.0 / 16.0  # hauteur / largeur d'un écran
DE_FACE_MIN = 0.6  # un tableau vu plus en biais (moins de 0,6 = plus de 53°) n'est pas recopié : son image serait illisible


def coins_sur_la_photo(position, n, etendue: float, bas: float, haut: float, cam) -> list:
    """Où tombent sur la photo les coins du rectangle (largeur `etendue`, de `bas` à `haut`) posé sur le mur de normale `n` :
    haut gauche, haut droit, bas droit, bas gauche (gauche et droite comme sur la photo)."""
    from moteur.camera_photo import projeter

    le_long = np.array([-n[1], n[0]])
    c = [projeter((*(np.asarray(position, float) + le_long * s * etendue / 2), z), cam)[:2] for s, z in ((-1, haut), (1, haut), (1, bas), (-1, bas))]
    return [c[1], c[0], c[3], c[2]] if c[0][0] > c[1][0] else c


def hauteur_par_la_forme(position, n, etendue: float, milieu: float, hauteur_max: float, cam, forme: float) -> float:
    """La hauteur d'un tableau vu de biais. Le rectangle du détecteur entoure un tableau que la perspective penche : il est plus
    haut que lui (grand tableau du séjour d'app-001 : 1,47 m « mesurés » pour ~0,9 m). On cherche donc la hauteur pour laquelle
    le rectangle posé sur le mur, vu par l'appareil, tient dans un cadre de la même FORME (largeur / hauteur) que celui du
    détecteur. De face, c'est la hauteur du rectangle (`hauteur_max`)."""
    meilleure, ecart = hauteur_max, math.inf
    for h in np.linspace(0.3 * hauteur_max, hauteur_max, 36):
        q = np.asarray(coins_sur_la_photo(position, n, etendue, milieu - h / 2, milieu + h / 2, cam), float)
        large, haute = np.ptp(q[:, 0]), np.ptp(q[:, 1])
        if large < 1e-6 or haute < 1e-6:
            continue
        e = abs(math.log(large / haute / forme))
        if e < ecart:
            meilleure, ecart = float(h), e
    return meilleure


QUADRILATERE_MIN = 0.92  # part commune (sur la réunion) entre la découpe d'un tableau et le quadrilatère de ses coins


def coins_du_masque(masque: np.ndarray) -> list | None:
    """Les quatre coins d'un tableau d'après sa DÉCOUPE (moteur/masques.py) : haut gauche, haut droit, bas droit, bas gauche,
    en pixels de la photo ; None si la découpe n'est pas un quadrilatère net (objet devant le tableau, cadre arrondi).
    Ce sont ses VRAIS coins sur la photo : le redressement ne dépend plus de la place de l'appareil (1/12/2026 ; avant : les
    coins étaient calculés d'après l'appareil et le mur du plan, et un tableau vu de biais gardait des coins de mur)."""
    import cv2

    contours, _ = cv2.findContours(np.asarray(masque).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    aire = float(cv2.contourArea(contour))
    if aire < IMAGE_COTE_MIN * IMAGE_COTE_MIN:
        return None
    enveloppe = cv2.convexHull(contour)
    quadrilatere = None
    for finesse in (0.02, 0.03, 0.05, 0.08):
        essai = cv2.approxPolyDP(enveloppe, finesse * cv2.arcLength(enveloppe, True), True)
        if len(essai) == 4:
            quadrilatere = essai.reshape(4, 2).astype(float)
            break
    if quadrilatere is None:
        return None
    # le quadrilatère doit ÊTRE la découpe (ni un tableau à moitié caché, ni un cadre ovale) : les deux se recouvrent presque
    # entièrement (comparer les aires ne suffit pas : un coin mangé par un meuble donne un quadrilatère faux de même aire)
    plein = np.zeros(np.asarray(masque).shape[:2], np.uint8)
    cv2.fillPoly(plein, [np.round(quadrilatere).astype(np.int32)], 1)
    decoupe = np.asarray(masque).astype(bool)
    commun, reunion = int((plein.astype(bool) & decoupe).sum()), int((plein.astype(bool) | decoupe).sum())
    if reunion == 0 or commun / reunion < QUADRILATERE_MIN:
        return None
    par_hauteur = quadrilatere[np.argsort(quadrilatere[:, 1])]
    haut, bas = par_hauteur[:2][np.argsort(par_hauteur[:2, 0])], par_hauteur[2:][np.argsort(par_hauteur[2:, 0])]
    return [tuple(haut[0]), tuple(haut[1]), tuple(bas[1]), tuple(bas[0])]


def redresser(rgb: np.ndarray, boite, coins, forme: float, tels_quels: bool = False) -> np.ndarray | None:
    """Le tableau d'une photo remis DE FACE : `coins` = où tombent sur la photo les quatre coins du rectangle mesuré sur le
    mur (haut gauche, haut droit, bas droit, bas gauche : ils disent comment la perspective le déforme) ; ils sont d'abord
    recalés sur le rectangle `boite` vu par le détecteur (qui, lui, est au bon endroit de l'image), puis l'image est dépliée
    en un rectangle de forme `forme` (largeur / hauteur vraies)."""
    import cv2

    x0, y0, x1, y1 = (float(v) for v in boite)
    q = np.asarray(coins, np.float32)
    (qx0, qy0), (qx1, qy1) = q.min(0), q.max(0)
    if qx1 - qx0 < 2 or qy1 - qy0 < 2:
        return None
    if not tels_quels:  # (des coins lus sur la découpe du tableau sont déjà à leur place : `tels_quels`)
        q[:, 0] = x0 + (q[:, 0] - qx0) * (x1 - x0) / (qx1 - qx0)
        q[:, 1] = y0 + (q[:, 1] - qy0) * (y1 - y0) / (qy1 - qy0)
    haut_px = int(min(IMAGE_COTE_MAX, max(IMAGE_COTE_MIN, y1 - y0)))
    large_px = int(min(2 * IMAGE_COTE_MAX, max(IMAGE_COTE_MIN, round(haut_px * forme))))
    vers = np.array([[0, 0], [large_px, 0], [large_px, haut_px], [0, haut_px]], np.float32)
    return cv2.warpPerspective(rgb, cv2.getPerspectiveTransform(q, vers), (large_px, haut_px), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)


def decoupe(rgb: np.ndarray | None, boite, largeur: int, hauteur: int) -> dict | None:
    """Le rectangle `boite` découpé dans la photo : {"pixels" (RGB), "entier" (il ne touche pas le bord de la photo)}."""
    if rgb is None:
        return None
    x0, y0, x1, y1 = (int(round(float(v))) for v in boite)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(rgb.shape[1], x1), min(rgb.shape[0], y1)
    if min(x1 - x0, y1 - y0) < IMAGE_COTE_MIN:
        return None
    bord = 3
    return {"pixels": rgb[y0:y1, x0:x1].copy(), "entier": x0 > bord and y0 > bord and x1 < largeur - bord and y1 < hauteur - bord}


def image_en_texte(pixels: np.ndarray) -> str:
    """L'image (RGB) réduite à IMAGE_COTE_MAX et écrite en texte « data:image/jpeg;base64,… » (elle voyage dans le logement)."""
    import base64

    import cv2

    k = IMAGE_COTE_MAX / max(pixels.shape[:2])
    if k < 1.0:
        pixels = cv2.resize(pixels, (max(1, int(round(pixels.shape[1] * k))), max(1, int(round(pixels.shape[0] * k)))), interpolation=cv2.INTER_AREA)
    ok, tampon = cv2.imencode(".jpg", np.ascontiguousarray(pixels[:, :, ::-1]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    return "data:image/jpeg;base64," + base64.b64encode(tampon.tobytes()).decode("ascii")


def _couleur(rgb: np.ndarray | None, boite, masque: np.ndarray | None = None) -> list[int] | None:
    """La couleur d'un objet d'une photo : sur sa DÉCOUPE quand elle existe (lui seul, sans le mur autour : 1/12/2026), sinon
    au cœur de son rectangle."""
    if rgb is None:
        return None
    if masque is not None:
        from moteur import masques

        c = masques.couleur(rgb, masque)
        if c is not None:
            return c
    x0, y0, x1, y1 = (int(v) for v in boite)
    coeur = rgb[max(0, y0 + (y1 - y0) // 4):max(y0 + (y1 - y0) // 4 + 1, y1 - (y1 - y0) // 4),
                max(0, x0 + (x1 - x0) // 4):max(x0 + (x1 - x0) // 4 + 1, x1 - (x1 - x0) // 4)].reshape(-1, 3)
    return [int(v) for v in np.median(coeur, axis=0)] if len(coeur) else None


def premier_mur(plan: dict, origine, angle_deg: float, portes_max: int = 3, pieces: list[dict] | None = None) -> tuple[float, int]:
    """Dans cette direction, la distance du premier mur PLEIN (sorte 0) ou de la première fenêtre (2) : les portes sont
    traversées (un appareil tenu sur le pas d'une porte, une pièce vue par une porte ouverte). (inf, 0) si rien n'est touché.
    Avec `pieces` : un appareil placé DANS l'épaisseur d'un mur (photo prise dans l'embrasure d'une porte, place à 30 cm près)
    ne bute pas sur ce mur : le rayon ne commence à compter qu'une fois entré dans une pièce (au plus 1 m plus loin)."""
    from moteur import caler_photos as cp
    from moteur.sol_a_plat import piece_de

    d = np.array([math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))])
    p, total = np.asarray(origine, float), 0.0
    if pieces is not None:
        for avance in np.arange(0.0, 1.01, 0.1):
            if piece_de(p + avance * d, pieces) is not None:
                p, total = p + avance * d, float(avance)
                break
    for _ in range(portes_max + 1):
        T, S, _ = cp.tirs(plan, p[None], np.array([angle_deg]))
        t, s = float(T[0, 0]), int(S[0, 0])
        if not np.isfinite(t):
            return math.inf, 0
        if s != 1:
            return total + t, s
        total += t + PASSE_PORTE_M
        p = p + (t + PASSE_PORTE_M) * d
    return math.inf, 0


def place_d_un_meuble(boite, repere: dict, camera: dict, largeur: int, hauteur: int, devant: list | None = None) -> dict | None:
    """La place d'un meuble PLEIN d'après la profondeur de la photo (MoGe-2, moteur.caler_photos.repere) : le cœur de son
    rectangle (sa moitié centrale) est le meuble lui-même ; sa distance est la MÉDIANE de ce cœur — et non les points les plus
    proches (moteur.objets_accroches.place_dans_la_photo, fait pour un luminaire devant un mur lointain), qui sont ici ce qui
    passe DEVANT le meuble (un buffet vu par-dessus un meuble télé). Rend position de sa face vue, bas, haut, largeur, distance."""
    h, phi, r, M = repere["h"], repere["phi"], repere["r"], repere["M"]
    Hm, Wm = M.shape
    x0, y0, x1, y1 = (float(v) for v in boite)

    def fenetre(part: float):
        u0, u1 = int((x0 + part * (x1 - x0)) * Wm / largeur), int(math.ceil((x1 - part * (x1 - x0)) * Wm / largeur))
        v0, v1 = int((y0 + part * (y1 - y0)) * Hm / hauteur), int(math.ceil((y1 - part * (y1 - y0)) * Hm / hauteur))
        u0, v0 = max(0, u0), max(0, v0)
        return slice(v0, min(Hm, max(v1, v0 + 1))), slice(u0, min(Wm, max(u1, u0 + 1)))

    # ce qui passe DEVANT le meuble (`devant` : les rectangles des meubles de la photo posés plus près, leur bas plus bas dans
    # l'image) n'est pas lui : une chaise derrière une table, dont le cœur du rectangle est le dossier de la chaise de devant
    libre = np.ones(M.shape, bool)
    for b in devant or []:
        libre[max(0, int(b[1] * Hm / hauteur)):int(math.ceil(b[3] * Hm / hauteur)), max(0, int(b[0] * Wm / largeur)):int(math.ceil(b[2] * Wm / largeur))] = False
    coeur = fenetre(0.25)
    ok = M[coeur] & repere["devant"][coeur] & libre[coeur]
    if ok.sum() < max(POINTS_COEUR_MIN, COEUR_LIBRE_MIN * ok.size):
        return None  # cœur caché par un meuble posé devant : rien de sûr à mesurer ici (ce qui dépasse autour est souvent le mur du fond)
    distance, direction = float(np.median(r[coeur][ok])), float(np.median(phi[coeur][ok]))
    tout = fenetre(0.05)
    du_meuble = M[tout] & repere["devant"][tout] & libre[tout] & (np.abs(r[tout] - distance) < EPAISSEUR_VUE_M)
    if du_meuble.sum() < POINTS_COEUR_MIN:
        return None
    bas, haut = float(np.percentile(h[tout][du_meuble], 5)), float(np.percentile(h[tout][du_meuble], 95))
    angle = math.radians(float(camera["cap"]) + direction)
    en_3d = math.hypot(distance, (bas + haut) / 2 - float(camera["z"]))
    return {"position": [float(camera["x"]) + distance * math.cos(angle), float(camera["y"]) + distance * math.sin(angle)],
            "bas": bas, "haut": haut, "largeur": (x1 - x0) / float(camera["f"]) * en_3d, "distance": distance}


# ---------------------------------------------------------------- la VRAIE TAILLE des meubles libres (17/11/2026, étape 3)
# Un meuble qui n'est pas contre un mur (canapé, table, lit, îlot…) avait la taille d'un meuble courant de sa sorte : tout canapé
# 2,00 m (les vrais : 1,5 à 2,7 m), toute table 1,40 m (les vraies : 1,9 m). Or le relief de la photo (MoGe-2) donne chaque point
# en mètres ET dit s'il est sur une surface à plat ou debout. Vus de dessus, les points du DESSUS d'un meuble dessinent son
# emprise : le plateau d'une table est la surface à plat à 75 cm du sol (les assises des chaises sont à 45 cm, le mur et les
# dossiers sont debout) ; l'assise, les coussins et les accoudoirs d'un canapé sont tout ce qui n'est ni debout ni au sol (le mur
# derrière lui, debout, n'est pas compté : il gonflait le canapé bleu d'app-004 de 1,5 à 2,8 m au premier essai).
LIBRES = ("canape", "table", "table_basse", "lit")
# Mesurés aussi le 17/11/2026, et laissés à la taille de leur sorte parce que la mesure ne fait pas mieux : le BUREAU (son plateau
# est couvert d'objets et collé à un mur : 0,3 à 0,6 m mesurés pour 1,2 à 1,3 m) et l'ÎLOT (tabourets et objets : 1,6 et 2,2 m
# pour 2,6 m). Diagnostic vue par vue : pc/verification/mesurer_emprises.py --sortes bureau ilot.
# sortes à PLATEAU : la hauteur où chercher leur dessus (m) ; il est la surface à plat la plus fournie dans cette tranche
PLATEAUX = {"table": (0.6, 0.95), "bureau": (0.6, 0.95), "table_basse": (0.25, 0.6), "ilot": (0.8, 1.15)}
EPAISSEUR_PLATEAU_M = 0.06  # les points du plateau sont à moins de 6 cm de sa hauteur
A_PLAT, PAS_DEBOUT = 0.85, 0.35  # part verticale de la normale d'une surface : à plat au-dessus de 0,85, debout en dessous de 0,35
DESSUS_MIN_M = 0.25  # pour un canapé ou un lit : son dessus est à plus de 25 cm du sol (ni le tapis, ni le bas de sa jupe)
CASE_M = 0.06  # l'emprise est comptée par cases de 6 cm vues de dessus
POINTS_PAR_CASE = 3
PLUS_PETIT = 0.6  # le rectangle d'un autre objet de la photo, plus petit que 60 % de celui du meuble, n'est pas lui (un chevet, un coussin)
EMPRISE_MIN_CASES = 12
CASE_CLAIRSEMEE = 0.25  # une case qui a moins du quart des points d'une case courante du meuble est un point perdu
PONT_PLATEAU = 3  # cases (18 cm de chaque côté) : les bandes d'un plateau vu entre les chaises se rejoignent
BORDS = (2.0, 98.0)  # les bords de l'emprise : entre le 2e et le 98e centième de ses cases, le long de chaque axe


def axe_de_la_piece(piece: dict) -> float:
    """La direction (degrés) du plus long mur de la pièce : les grands meubles libres sont posés droits, le long des murs."""
    c = np.asarray(piece["contour"], float)
    cotes = np.roll(c, -1, axis=0) - c
    long = cotes[int(np.argmax(np.linalg.norm(cotes, axis=1)))]
    return math.degrees(math.atan2(long[1], long[0]))


VOLUME_BAS_M = 1.1  # les faces d'un volume bâti se lisent au-dessus de cette hauteur (plus haut que les meubles posés devant)


def points_du_dessus(boite, sorte: str, repere: dict, camera: dict, largeur: int, hauteur: int, autres: list | None = None,
                     hauteurs: list | None = None):
    """Les points du DESSUS du meuble que ce rectangle encadre, vus de dessus (mètres, repère du plan), et la hauteur de son
    plateau s'il en a un : (points (n, 2), dessus) ou None. Pour un VOLUME BÂTI (moteur.meubles_photos.VOLUMES) : les points
    de ses FACES (ce qui est debout, au-dessus de VOLUME_BAS_M). `hauteurs` (une liste) reçoit la hauteur de chaque point."""
    from moteur import meubles_photos as mp

    if "nh" not in repere:
        return None
    h, phi, r, M = repere["h"], repere["phi"], repere["r"], repere["M"]
    Hm, Wm = M.shape
    x0, y0, x1, y1 = (float(v) for v in boite)
    u0, u1 = max(0, int(x0 * Wm / largeur)), min(Wm, int(math.ceil(x1 * Wm / largeur)))
    v0, v1 = max(0, int(y0 * Hm / hauteur)), min(Hm, int(math.ceil(y1 * Hm / hauteur)))
    if u1 - u0 < 4 or v1 - v0 < 4:
        return None
    zone = (slice(v0, v1), slice(u0, u1))
    hz, plat = h[zone], np.abs(repere["nh"][zone])
    ok = M[zone] & repere["devant"][zone]
    dessus = None
    if sorte in PLATEAUX:
        bas, haut = PLATEAUX[sorte]
        a_plat = ok & (plat >= A_PLAT) & (hz > bas) & (hz < haut)
        if a_plat.sum() < 4 * POINTS_COEUR_MIN:
            return None
        compte, bords = np.histogram(hz[a_plat], bins=np.arange(bas, haut + 0.021, 0.02))
        k = int(np.argmax(np.convolve(compte, np.ones(3), mode="same")))
        dessus = float(bords[k] + 0.01)
        ok = a_plat & (np.abs(hz - dessus) < EPAISSEUR_PLATEAU_M)
    elif sorte in mp.VOLUMES:
        ok &= (plat < PAS_DEBOUT) & (hz > VOLUME_BAS_M)
    else:
        libre = np.ones(M.shape, bool)
        aire = (x1 - x0) * (y1 - y0)
        for b in autres or []:
            if (float(b[2]) - float(b[0])) * (float(b[3]) - float(b[1])) < PLUS_PETIT * aire:
                libre[max(0, int(b[1] * Hm / hauteur)):int(math.ceil(b[3] * Hm / hauteur)),
                      max(0, int(b[0] * Wm / largeur)):int(math.ceil(b[2] * Wm / largeur))] = False
        haut = mp.TAILLES.get(sorte, mp.TAILLES["rangement"])[2][1] + 0.15
        ok &= libre[zone] & (plat >= PAS_DEBOUT) & (hz > DESSUS_MIN_M) & (hz < haut)
    if ok.sum() < 4 * POINTS_COEUR_MIN:
        return None
    angle = np.radians(float(camera["cap"]) + phi[zone][ok])
    P = np.stack([float(camera["x"]) + r[zone][ok] * np.cos(angle), float(camera["y"]) + r[zone][ok] * np.sin(angle)], axis=1)
    if hauteurs is not None:
        hauteurs.append(hz[ok])
    return P, dessus


def emprise_d_un_meuble(boite, sorte: str, repere: dict, camera: dict, largeur: int, hauteur: int, logement: dict,
                        autres: list | None = None) -> dict | None:
    """L'emprise au sol du meuble que ce rectangle encadre, d'après le relief de la photo : {"position" (son milieu), "grand",
    "petit" (ses deux côtés, m), "sens" (direction du grand côté, degrés modulo 180), "long", "travers" (ses côtés le long de l'axe
    de la pièce et en travers), "axe", "distance", "coupe" (le cadre de la photo le coupe : la mesure est un minimum), "dessus"
    (la hauteur de son plateau, pour une table), "points"}. None si rien de sûr ne se mesure.
    `autres` : les rectangles des autres objets de la photo ; pour un meuble sans plateau, ceux qui sont plus petits que le sien
    (un chevet contre un lit) sont retirés. Un plateau n'en a pas besoin : sa hauteur le sépare des chaises."""
    import cv2

    from moteur import meubles_photos as mp
    from moteur.sol_a_plat import piece_de

    hauteurs: list = []
    vus = points_du_dessus(boite, sorte, repere, camera, largeur, hauteur, autres, hauteurs)
    if vus is None:
        return None
    P, dessus = vus
    x0, y0, x1, y1 = (float(v) for v in boite)
    # vues de dessus : les cases où le meuble a des points. Les points perdus (au bord d'un objet, le relief « bave » le long du
    # regard) sont clairsemés : une case compte si elle a au moins le quart des points d'une case courante du meuble.
    origine = P.min(0) - CASE_M
    cases = np.floor((P - origine) / CASE_M).astype(int)
    grille = np.zeros(cases.max(0) + 2, np.int32)
    np.add.at(grille, (cases[:, 0], cases[:, 1]), 1)
    if not (grille >= POINTS_PAR_CASE).any():
        return None
    courante = float(np.median(grille[grille >= POINTS_PAR_CASE]))
    pleines = (grille >= max(POINTS_PAR_CASE, CASE_CLAIRSEMEE * courante)).astype(np.uint8)
    # le meuble est le plus grand morceau d'un seul tenant ; un PLATEAU vu entre les dossiers des chaises est en bandes : ses
    # morceaux se rejoignent par-dessus 30 cm
    pont = PONT_PLATEAU if sorte in PLATEAUX else 1
    n, etiq = cv2.connectedComponents(cv2.dilate(pleines, np.ones((2 * pont + 1, 2 * pont + 1), np.uint8)), connectivity=8)
    if n <= 1:
        return None
    ii, jj = np.nonzero(pleines)
    tailles = np.bincount(etiq[ii, jj], minlength=n)
    du_meuble = etiq[ii, jj] == int(np.argmax(tailles))
    if du_meuble.sum() < EMPRISE_MIN_CASES:
        return None
    C = origine + (np.stack([ii, jj], axis=1)[du_meuble] + 0.5) * CASE_M
    haut = None
    if sorte in mp.VOLUMES:  # le haut du volume : celui des points de SES cases (pas du mur du fond pris dans le rectangle)
        siennes = np.zeros(grille.shape, bool)
        siennes[ii[du_meuble], jj[du_meuble]] = True
        h_des_siens = hauteurs[0][siennes[cases[:, 0], cases[:, 1]]]
        if h_des_siens.size:
            haut = float(np.percentile(h_des_siens, 98.0))
    piece = piece_de(C.mean(0), logement["pieces"])
    axe = axe_de_la_piece(piece) if piece is not None else 0.0
    t = np.array([math.cos(math.radians(axe)), math.sin(math.radians(axe))])
    n_ = np.array([-t[1], t[0]])
    a, b = C @ t, C @ n_
    (a0, a1), (b0, b1) = np.percentile(a, BORDS), np.percentile(b, BORDS)
    long, travers = float(a1 - a0) + CASE_M, float(b1 - b0) + CASE_M
    milieu = t * (a0 + a1) / 2 + n_ * (b0 + b1) / 2
    coupe = x0 <= mp.BORD_PX or x1 >= largeur - mp.BORD_PX or y1 >= hauteur - mp.BORD_PX
    return {"position": [float(milieu[0]), float(milieu[1])], "grand": max(long, travers), "petit": min(long, travers),
            "sens": (axe if long >= travers else axe + 90.0) % 180.0, "long": long, "travers": travers, "axe": axe,
            "distance": float(math.dist(milieu, (float(camera["x"]), float(camera["y"])))), "coupe": bool(coupe), "dessus": dessus,
            "haut": haut, "points": int(du_meuble.sum())}


# ---------------------------------------------------------------- les grands meubles ADOSSÉS (17/11/2026, étape 2)
# Un meuble adossé (armoire, buffet, bibliothèque, linéaire de cuisine…) a son dos sur un mur du PLAN, qui est exact. Les deux
# bords de son rectangle sont deux directions sûres (à 3°) : là où elles coupent le mur, c'est le meuble — sa place le long du
# mur ET sa largeur, sans passer par la distance (ce que la photo mesure mal). Avant : tout meuble avait la largeur courante de
# sa sorte (un placard de 1,50 m pour un dressing de 3 m, une étagère de 1,50 m pour une colonne de 50 cm), posée là où
# tombait le milieu du bas du rectangle ; les meubles d'un même mur se chassaient les uns les autres.
ADOSSES = ("rangement", "commode", "bibliotheque", "placard", "meuble_tv", "etagere_cubes", "colonne_cuisine", "meuble_cuisine_bas")
ADOSSES_HAUTS = ("bibliotheque", "placard", "colonne_cuisine")  # assez hauts pour être vus par-dessus ce qui cache leur pied
RASANT = 0.3  # un regard qui fait moins de 17° avec le mur ne mesure rien dessus (sinus de l'angle)
JEU_AU_MUR_M = 0.03


def face_la_plus_proche(point, logement: dict, vers) -> dict | None:
    """Comme mur_le_plus_proche, avec les deux bouts de la face : {"pied", "normale", "distance", "a", "b"}."""
    from moteur.sol_a_plat import dans_polygone

    p, v = np.asarray(point, float), np.asarray(vers, float)
    meilleur = None
    for piece in logement["pieces"]:
        c = np.asarray(piece["contour"], float)
        for a, b in zip(c, np.roll(c, -1, axis=0)):
            ab = b - a
            L2 = float(ab @ ab)
            if L2 < 1e-9:
                continue
            q = a + float(np.clip((p - a) @ ab / L2, 0.0, 1.0)) * ab
            d = float(np.linalg.norm(p - q))
            if meilleur is not None and d >= meilleur["distance"]:
                continue
            n = np.array([-ab[1], ab[0]]) / math.sqrt(L2)
            if (v - q) @ n < 0:
                n = -n
            dedans = q + 0.05 * n
            if not dans_polygone(np.array([dedans[0]]), np.array([dedans[1]]), piece["contour"])[0]:
                continue
            meilleur = {"pied": q, "normale": n, "distance": d, "a": a, "b": b}
    return meilleur


def ouvertures_de_la_face(f: dict, logement: dict, base, t) -> list[tuple[float, float]]:
    """Les portes et fenêtres percées dans cette face de mur : [(début, fin)] le long de `t`, comptés depuis `base`."""
    murs = {m["id"]: m for m in logement.get("murs", [])}
    sortie = []
    for o in logement.get("ouvertures", []):
        mur = murs.get(o.get("mur"))
        if mur is None:
            continue
        a, b = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
        longueur = float(np.linalg.norm(b - a))
        if longueur < 1e-6:
            continue
        d = (b - a) / longueur
        p0, p1 = a + d * float(o["position"]), a + d * (float(o["position"]) + float(o["largeur"]))
        if abs(float(d @ f["normale"])) > 0.2 or abs(float(((p0 + p1) / 2 - f["pied"]) @ f["normale"])) > FACE_ET_AXE_M:
            continue  # un autre mur : pas parallèle à cette face, ou plus loin que l'épaisseur d'un mur
        s0, s1 = sorted((float((p0 - base) @ t), float((p1 - base) @ t)))
        sortie.append((s0, s1))
    return sortie


FACE_ET_AXE_M = 0.45  # de la face d'un mur à son axe : au plus cela (un mur porteur fait jusqu'à 60 à 80 cm)
JEU_OUVERTURE_M = 0.05  # un placard bâti s'arrête à cela de l'embrasure d'une porte ou d'une fenêtre


def contre_le_mur(position, sorte: str, boite, cam, logement: dict, largeur: int, distance: float, bouts: dict | None = None,
                  bati: bool = False) -> dict | None:
    """Le meuble adossé que ce rectangle montre, mesuré SUR LE MUR : {"position" (son milieu), "largeur_mur", "coupe_mur"
    (un de ses bords est coupé par le cadre de la photo : la largeur est un minimum), "normale"}. None s'il n'est pas contre
    un mur (plus loin que ce dont la vue peut se tromper), ou si le regard rase le mur.
    `bouts` : où le meuble finit vraiment de chaque côté de l'image, d'après la lecture de la photo (moteur.lecture_photos :
    {"gauche" / "droite": "coin" (le bout de son mur), "cadre" (il sort de la photo) ou une abscisse en pixels}) ; le
    résultat porte alors "mur_lu".
    `bati` (8/12/2026) : un placard BÂTI (moteur.meubles_photos.placard_bati). Du côté où il sort de la photo (« cadre »), ou
    du côté où le regard rase son mur (placard vu en enfilade), il va jusqu'au bout de son mur, sans passer devant une porte
    ni une fenêtre : sa largeur n'est plus « un minimum »."""
    from moteur import meubles_photos as mp

    bouts = bouts or {}
    profondeur = mp.taille_courante(sorte)[1]
    origine = np.array([float(cam[0]), float(cam[1])])
    f = face_la_plus_proche(position, logement, origine)
    if f is None or f["distance"] > profondeur / 2 + min(1.0, mp.incertitude(distance) + 0.2):
        return None
    n = f["normale"]
    t = np.array([-n[1], n[0]])
    base = f["pied"] + n * (profondeur / 2 + JEU_AU_MUR_M)  # la ligne à mi-profondeur du meuble
    x0, y0, x1, y1 = (float(v) for v in boite)
    sa, sb = sorted((float((f["a"] - base) @ t), float((f["b"] - base) @ t)))
    bords, biais = [], []
    for cote, u in (("gauche", x0), ("droite", x1)):
        lu = bouts.get(cote)
        if lu == "cadre":
            u = 0.0 if cote == "gauche" else float(largeur)
        angle = math.radians(rayon(cam, float(lu) if isinstance(lu, (int, float)) else u, (y0 + y1) / 2)[0])
        d = np.array([math.cos(angle), math.sin(angle)])
        k = float((base - origine) @ n) / float(d @ n) if abs(float(d @ n)) >= RASANT else -1.0
        if k <= 0:
            if lu != "coin" and not bati:
                return None
            # le regard rase le mur de ce côté, mais la lecture dit que le meuble va jusqu'au coin ; ou c'est un placard bâti
            # vu en enfilade : on ne voit pas où il finit, il va jusqu'au bout de son mur
            bords.append(None)
            biais.append(0.0)
            continue
        bords.append(float((origine + k * d - base) @ t))
        biais.append(float(d @ t) / float(d @ n))
    # vu de côté, un meuble profond paraît plus large : d'un bord on voit son coin de devant, de l'autre son coin du fond
    # (une demi-profondeur × la tangente de l'angle de vue, de chaque côté) ; son milieu, lui, ne bouge pas
    trop = profondeur / 2 * (abs(biais[0]) + abs(biais[1])) / 2
    if None not in bords and abs(bords[1] - bords[0]) > 2 * trop + 0.2:
        vers = 1.0 if bords[1] >= bords[0] else -1.0
        bords = [bords[0] + vers * trop, bords[1] - vers * trop]
    # un bout « au coin » : le bout du mur, du côté de l'image que la lecture a dit (le sens de l'image le long du mur)
    from moteur.rangees import sens_de_l_image

    sens = sens_de_l_image(f, cam) * (1.0 if float((f["b"] - f["a"]) @ t) > 0 else -1.0)
    if bouts.get("gauche") == "coin":
        bords[0] = sa if sens > 0 else sb
    if bouts.get("droite") == "coin":
        bords[1] = sb if sens > 0 else sa
    vus = [b for b, c in zip(bords, ("gauche", "droite")) if b is not None and bouts.get(c) != "cadre"]  # ce que la photo montre
    etendu = bati and (None in bords or "cadre" in bouts.values())
    if bati and (bords[0] is None or bouts.get("gauche") == "cadre"):
        bords[0] = sa if sens > 0 else sb
    if bati and (bords[1] is None or bouts.get("droite") == "cadre"):
        bords[1] = sb if sens > 0 else sa
    # le meuble ne dépasse pas des bouts de son mur
    s0, s1 = max(min(bords), sa), min(max(bords), sb)
    if etendu:
        # … et ne passe devant aucune porte ni fenêtre de ce mur : il s'arrête à la première, de part et d'autre de ce que la
        # photo en montre (le bout vu, sinon le milieu de ce qui reste)
        ancre = min(max(float(np.mean(vus)) if vus else (s0 + s1) / 2, s0), s1)
        for o0, o1 in ouvertures_de_la_face(f, logement, base, t):
            if o1 <= ancre:
                s0 = max(s0, o1 + JEU_OUVERTURE_M)
            elif o0 >= ancre:
                s1 = min(s1, o0 - JEU_OUVERTURE_M)
    mini, maxi = mp.TAILLES.get(sorte, mp.TAILLES["rangement"])[1]
    if bouts:  # la lecture a dit où il finit : sa largeur n'est plus bornée par celle des meubles courants de sa sorte
        maxi = sb - sa
    if s1 - s0 < 0.5 * mini:
        return None
    coupe = ((x0 <= mp.BORD_PX and "gauche" not in bouts) or (x1 >= largeur - mp.BORD_PX and "droite" not in bouts)
             or ("cadre" in bouts.values() and not etendu))
    large = min(max(s1 - s0, mini), maxi, sb - sa)
    milieu = min(max((s0 + s1) / 2, sa + large / 2), sb - large / 2)
    centre = base + milieu * t
    sortie = {"position": [float(centre[0]), float(centre[1])], "largeur_mur": float(large), "coupe_mur": bool(coupe),
              "normale": [float(n[0]), float(n[1])]}
    if bouts:
        sortie["mur_lu"] = True
    if bati:
        sortie["bati"] = True
    return sortie


# ---------------------------------------------------------------- 1. les meubles posés au sol
def au_sol_d_une_photo(objets: list[dict], cam, largeur: int, hauteur: int, piece: dict | None, rgb=None, photo: int | None = None,
                       repere: dict | None = None, camera: dict | None = None, plan: dict | None = None, logement: dict | None = None,
                       adosser: bool = True, mesurer_la_taille: bool = True) -> list[dict]:
    """Les meubles posés au sol qu'UNE photo montre, avec la sorte donnée (`objets` : {"sorte", "boite", "note"…}).

    Par le PIED, comme le repérage en service. Avec la profondeur de la photo (`repere`, MoGe-2) et le plan, trois cas que le pied
    seul perdait sont rattrapés :
    - le bas du rectangle n'est PAS le pied du meuble (coupé par le bas de la photo, ou rectangle arrêté au-dessus du sol : le haut
      d'une colonne de cuisine) : la place vient de la profondeur mesurée dans le rectangle ;
    - le meuble tombe un peu DERRIÈRE un mur (place de l'appareil à 30-40 cm près) : il est ramené contre ce mur ;
    - le meuble est dans une AUTRE pièce, vue par une porte (appareil sur le pas de la porte de la cuisine) : gardé si rien ne le
      cache (aucun mur plein entre l'appareil et lui)."""
    from moteur import meubles_photos
    from moteur import reperer_meubles as rm
    from moteur.sol_a_plat import piece_de

    origine = np.array([float(cam[0]), float(cam[1])])
    sortie = []
    for o in objets:
        g = rm.groupe(o["sorte"])
        if g not in rm.TYPE_DE_GROUPE:
            continue
        x0, y0, x1, y1 = (float(v) for v in o["boite"])
        if repere is None or logement is None:  # sans profondeur : exactement le repérage en service
            vu = rm.vu_au_sol(g, o["sorte"], o["boite"], o["note"], cam, largeur, hauteur, piece)
        else:
            vu = rm.vu_au_sol(g, o["sorte"], o["boite"], o["note"], cam, largeur, hauteur, None)
            # ce qui est posé devant lui sur la photo : les autres meubles au sol dont le bas du rectangle est nettement plus bas
            devant = [x["boite"] for x in objets if x is not o and rm.groupe(x["sorte"]) in rm.TYPE_DE_GROUPE
                      and rm.groupe(x["sorte"]) != "tapis" and float(x["boite"][3]) > y1 + DEVANT_PX] if g in PIED_CACHE else None
            mesure = place_d_un_meuble(o["boite"], repere, camera, largeur, hauteur, devant) if g != "tapis" else None
            # le pied caché : toujours si le rectangle est coupé par le bas de la photo ou si le pied ne donne rien ; et, pour un
            # petit meuble isolé (chaise derrière une table), si le bas mesuré de son rectangle n'est pas au sol. Un grand meuble
            # adossé (buffet vu derrière des chaises) garde son pied : le cœur de son rectangle est ce qui passe devant lui.
            cache = vu is None or y1 >= hauteur - 3 or (g in PIED_CACHE and mesure is not None and mesure["bas"] > BAS_AU_SOL_M)
            if cache and vu is not None and mesure is not None and y1 < hauteur - 3:
                # la TAILLE de la sorte départage : à la distance de la profondeur, le rectangle ferait-il un meuble trop étroit pour
                # sa sorte (une chaise de 20 cm), alors qu'à la distance du pied il a sa largeur ? Le cœur montrait autre chose,
                # posé devant (une chaise lointaine vue contre le bord d'un téléviseur) : le pied est gardé.
                etroit = MOITIE * meubles_photos.TAILLES.get(o["sorte"], meubles_photos.TAILLES["rangement"])[1][0]
                au_pied = (x1 - x0) / float(cam[5]) * float(np.linalg.norm(np.asarray(vu["position"], float) - origine))
                if mesure["largeur"] < etroit <= au_pied:
                    cache = False
            if mesure is not None and cache:
                point = np.asarray(mesure["position"], float)
                direction = (point - origine) / max(float(np.linalg.norm(point - origine)), 1e-9)
                centre = point + direction * meubles_photos.taille_courante(o["sorte"])[1] / 2
                vu = {"groupe": g, "position": [float(centre[0]), float(centre[1])], "largeur_vue": float(mesure["largeur"]),
                      "confiance": float(o["note"]), "poids": float((x1 - x0) * (y1 - y0) / (largeur * hauteur) * 100) * POIDS_PROFONDEUR}
            def par_le_regard(lu: bool = False) -> dict | None:
                """Un meuble HAUT adossé dont le pied est caché (une bibliothèque derrière un canapé) : le bas de son rectangle
                n'est pas son pied, il « tombe » derrière le mur. Sa place : contre le mur plein que son regard touche.
                `lu` : la lecture de la photo a dit « pied caché » — pour tout meuble adossé, même bas, même sous une fenêtre."""
                if not lu and (o["sorte"] not in ADOSSES_HAUTS or o.get("approche")):
                    return None
                angle = rayon(cam, (x0 + x1) / 2, (y0 + y1) / 2)[0]
                mur, plein = premier_mur(plan, origine, angle, pieces=logement["pieces"])
                if not math.isfinite(mur) or (plein != 0 and not lu):
                    return None
                recul = mur - meubles_photos.taille_courante(o["sorte"])[1] / 2 - JEU_AU_MUR_M
                place = origine + recul * np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
                return {"groupe": g, "position": [float(place[0]), float(place[1])], "largeur_vue": float((x1 - x0) / float(cam[5]) * mur),
                        "confiance": float(o["note"]), "poids": float((x1 - x0) * (y1 - y0) / (largeur * hauteur) * 100) * POIDS_PROFONDEUR}

            if o.get("pied_cache") and o["sorte"] in ADOSSES:
                vu = par_le_regard(lu=True) or vu
            if vu is None:
                vu = par_le_regard()
            if vu is None:
                continue
            centre = np.asarray(vu["position"], float)
            dans = piece_de(centre, logement["pieces"])
            if dans is None:  # un peu derrière un mur : ramené contre lui, dedans
                m = mur_le_plus_proche(centre, logement, origine)
                if m is None or m[2] > DERRIERE_LE_MUR_M:
                    # (2/12/2026) un meuble ADOSSÉ, même bas, dont le pied tombe loin derrière le mur que l'appareil regarde : il est
                    # contre ce mur (un meuble n'est pas dans le mur ; la place de l'appareil et la longueur du plan se trompent de
                    # 0,5 à 1 m le long du regard). Avant : écarté — les meubles du fond de la cuisine d'app-006, évier et plaque
                    # compris, n'étaient pas posés.
                    vu = par_le_regard(lu=o["sorte"] in ADOSSES and not o.get("approche"))
                    if vu is None:
                        continue
                    centre = np.asarray(vu["position"], float)
                else:
                    centre = m[0] + m[1] * (meubles_photos.taille_courante(o["sorte"])[1] / 2 + 0.03)
                dans = piece_de(centre, logement["pieces"])
                if dans is None:
                    continue
                vu["position"] = [float(centre[0]), float(centre[1])]
            if piece is not None and dans["id"] != piece["id"]:  # une autre pièce : seulement si rien ne la cache
                distance = float(np.linalg.norm(centre - origine))
                angle = math.degrees(math.atan2(centre[1] - origine[1], centre[0] - origine[0]))
                mur = premier_mur(plan, origine, angle, pieces=logement["pieces"])[0]
                if mur < distance - CACHE_M:
                    # un mur plein est devant lui : il n'est pas dans l'autre pièce, il a traversé la cloison (place à 30-40 cm
                    # près). Tombé juste derrière : ramené devant ce mur, dans la pièce de l'appareil. Plus loin : écarté.
                    if distance - mur > DERRIERE_LE_MUR_M:
                        continue
                    recul = max(mur - meubles_photos.taille_courante(o["sorte"])[1] / 2 - 0.03, 0.1)
                    centre = origine + (centre - origine) / max(distance, 1e-9) * recul
                    devant = piece_de(centre, logement["pieces"])
                    if devant is None or devant["id"] != piece["id"]:
                        continue
                    vu["position"] = [float(centre[0]), float(centre[1])]
        if vu is None:
            continue
        # (un volume bâti se mesure même sur un rectangle tracé à l'œil : ses faces sont triées par leur hauteur, pas par le cadre)
        if mesurer_la_taille and repere is not None and logement is not None and (
                (o["sorte"] in LIBRES and not o.get("approche")) or o["sorte"] in meubles_photos.VOLUMES):
            # la VRAIE TAILLE d'un meuble libre : l'emprise de son dessus dans le relief de la photo (étape 3, 17/11/2026)
            emprise = emprise_d_un_meuble(o["boite"], o["sorte"], repere, camera, largeur, hauteur, logement,
                                          autres=[x["boite"] for x in objets if x is not o and rm.groupe(x["sorte"]) in rm.TYPE_DE_GROUPE
                                                  and rm.groupe(x["sorte"]) != "tapis"])
            if emprise is not None:
                vu["emprise"] = emprise
        if logement is not None:
            # un rectangle approché (tracé à l'œil) ne mesure rien sur le mur, sauf si la lecture a dit où le meuble finit
            if adosser and o["sorte"] in ADOSSES and (not o.get("approche") or o.get("bouts")):
                sur = contre_le_mur(vu["position"], o["sorte"], o["boite"], cam, logement, largeur,
                                    float(np.linalg.norm(np.asarray(vu["position"], float) - origine)), bouts=o.get("bouts"),
                                    bati=meubles_photos.placard_bati(o["sorte"], o.get("dit")))
                if sur is not None and piece_de(sur["position"], logement["pieces"]) is not None:
                    vu.update(sur)
            vu["piece"] = (piece_de(vu["position"], logement["pieces"]) or {}).get("id")
        vu.update(categorie=o["sorte"], photo=photo, phrase=o.get("dit") or o["sorte"], forme=o.get("forme"), numero=o.get("numero"),
                  distance=float(np.linalg.norm(np.asarray(vu["position"], float) - origine)), approche=bool(o.get("approche")),
                  appareil=[float(origine[0]), float(origine[1])], coupe=bool(y1 >= hauteur - meubles_photos.BORD_PX and g != "tapis"),
                  mesure={**meubles_photos.mesurer(o["boite"], cam, largeur, hauteur, rgb, o.get("masque")), "appareil": [float(c) for c in cam[:3]],
                          # (12/12/2026) la couleur d'un placard BÂTI se lit dans sa phrase (« portes blanches », « taupe »),
                          # comme celle d'un équipement : mesurée seule, sa façade à l'ombre sortait grise
                          "couleur_dite": o.get("couleur_dite") or (o.get("dit") if meubles_photos.placard_bati(o["sorte"], o.get("dit"))
                                                                    else None)})
        sortie.append(vu)
    return sortie


LOIN_M = 4.5  # un meuble vu seulement d'aussi loin n'a pas de place sûre (moteur.meubles_photos.incertitude : plus de 1,1 m)
PLUS_PRES = 0.6  # une photo prise à moins de 60 % de cette distance, qui regarde l'endroit, fait foi sur ce qui s'y trouve
MARGE_CADRE = 0.08  # l'endroit doit être dans le cadre de cette photo, à 8 % du bord au moins
LARGE_LOINTAIN = 1.5  # un meuble lointain rejoint un meuble de son GROUPE vu de près jusqu'à 1,5 fois la limite habituelle


HAUTEURS_VOISINES = 1.5  # deux sortes dont les hauteurs courantes diffèrent de moins de 50 % peuvent nommer le même meuble


def confirmer_les_lointains(trouves: list[dict], appareils: list[tuple], plan: dict, logement: dict, journal=lambda *_: None,
                            par_sorte: bool = True, objets_par_photo: dict[int, list[dict]] | None = None) -> list[dict]:
    """Un meuble vu SEULEMENT de loin (place incertaine de plus d'un mètre) est rarement un meuble de plus. D'abord il rejoint
    le meuble déjà posé de son groupe qu'il peut être (c'est lui, nommé autrement d'une photo à l'autre : « buffet » et
    « commode », ou tombé loin de sa place). Sinon, si une photo bien plus proche regarde l'endroit sans rien y montrer de son
    groupe, il est écarté (cette photo, lue elle aussi, l'aurait montré). Sinon il est gardé : c'est le seul témoin de ce
    meuble (le fond d'une grande pièce photographiée d'un seul bout).
    `appareils` : [(caméra 8 nombres, (largeur, hauteur) de la photo)], dans l'ordre des photos.
    Les meubles viennent de moteur.meubles_photos.associer (ils gardent leurs vues, `_vues`)."""
    from moteur import meubles_photos as mp
    from moteur.camera_photo import projeter

    def regarde(k: int, place) -> bool:
        cam, (largeur, hauteur) = appareils[k]
        u, v, d = projeter((float(place[0]), float(place[1]), 0.4), cam)
        if not (d > 0.3 and MARGE_CADRE * largeur <= u <= (1 - MARGE_CADRE) * largeur and 0 <= v <= hauteur):
            return False
        origine = np.array([float(cam[0]), float(cam[1])])
        distance = float(np.linalg.norm(np.asarray(place, float) - origine))
        angle = math.degrees(math.atan2(place[1] - origine[1], place[0] - origine[0]))
        return premier_mur(plan, origine, angle, pieces=logement["pieces"])[0] >= distance - CACHE_M

    def montre(k: int, t: dict) -> bool:
        """La photo k a-t-elle, dans la direction de ce meuble, un rectangle lu de son groupe (même si Atelya n'a pas su le
        poser : pied caché derrière un canapé) ?"""
        cam, _ = appareils[k]
        u, _, d = projeter((float(t["position"][0]), float(t["position"][1]), 0.4), cam)
        marge = float(cam[5]) * min(1.0, mp.incertitude(t["distance_min"])) / max(d, 0.5)
        return any(rm.groupe(o["sorte"]) == t["groupe"] and semblables(o["sorte"], t["categorie"])
                   and float(o["boite"][0]) - marge <= u <= float(o["boite"][2]) + marge for o in (objets_par_photo or {}).get(k, []))

    def semblables(a: str, b: str) -> bool:
        """Deux sortes d'un même groupe qui peuvent nommer le même meuble d'une photo à l'autre (un buffet et une commode,
        une armoire et une bibliothèque ; pas une bibliothèque et un meuble télé) : leurs hauteurs courantes sont voisines."""
        ha, hb = mp.taille_courante(a)[2], mp.taille_courante(b)[2]
        return max(ha, hb) <= HAUTEURS_VOISINES * min(ha, hb)

    from moteur import reperer_meubles as rm

    gardes = [t for t in trouves if t["distance_min"] < LOIN_M]
    for t in sorted((t for t in trouves if t["distance_min"] >= LOIN_M), key=lambda t: t["distance_min"]):
        # 1. c'est un meuble déjà posé, plus sûr que lui : même groupe, même pièce, hauteurs voisines, vu par d'AUTRES photos,
        #    et à sa portée (la limite d'une vue lointaine, une fois et demie)
        vue = min(t["_vues"], key=mp.eloignement)
        memes = [(c, g) for g in gardes if g["groupe"] == t["groupe"] and semblables(g["categorie"], t["categorie"])
                 and g["_vues"][0].get("piece") == t["_vues"][0].get("piece") and not set(g["photos"]) & set(t["photos"])
                 and (c := mp.meme_meuble(vue, g["position"], mp.seuil_de(vue, par_sorte), LARGE_LOINTAIN)) is not None]
        if memes:
            g = min(memes, key=lambda c: c[0])[1]
            g["vues"] += t["vues"]
            g["photos"] = sorted(set(g["photos"]) | set(t["photos"]))
            g["membres"] = g["membres"] + t["membres"]
            journal(f"  {t['categorie']} vu de loin ({t['distance_min']:.1f} m) = {g['categorie']} déjà posé en {g['position']}")
            continue
        # 2. sinon : une photo bien plus proche regarde-t-elle l'endroit ? Si elle n'y montre rien de son groupe, il est écarté ;
        #    si personne ne regarde de plus près, il est gardé (le seul témoin du fond d'une grande pièce)
        proches = [k for k, (cam, _) in enumerate(appareils) if k not in t["photos"]
                   and math.dist(cam[:2], t["position"]) <= PLUS_PRES * t["distance_min"] and regarde(k, t["position"])]
        if not proches or any(montre(k, t) for k in proches):
            gardes.append(t)
        else:
            journal(f"  {t['categorie']} vu seulement de loin ({t['distance_min']:.1f} m) en {t['position']}, qu'une photo plus proche "
                    f"regarde sans le montrer : écarté")
    return [t for t in trouves if any(t is g for g in gardes)]  # l'ordre d'origine est gardé


# ---------------------------------------------------------------- 2. les objets au mur
def au_mur_d_une_photo(objets: list[dict], cam, camera: dict, plan: dict, repere: dict | None, largeur: int, hauteur: int,
                       logement: dict, rgb=None, photo: int | None = None, sortes=tuple(AU_MUR)) -> list[dict]:
    """Les objets accrochés qu'UNE photo montre : sorte, place sur le mur, face, bas, haut, largeur.

    La place vient de la profondeur mesurée dans le rectangle (MoGe-2), puis l'objet est collé au mur le plus proche s'il en est à
    moins de COLLE_AU_MUR_M (la profondeur est juste à 10-15 % près ; le mur du plan, lui, est exact) ; plus loin de tout mur, il
    reste où il est mesuré, face à l'appareil (une télévision sur une cloison-meuble que le plan n'a pas). Sans profondeur : le
    premier mur que le plan met dans la direction du rectangle."""
    from moteur.objets_accroches import place_dans_la_photo
    from moteur.sol_a_plat import piece_de_l_appareil

    origine = np.array([float(cam[0]), float(cam[1])])
    _, dedans = piece_de_l_appareil(cam, logement["pieces"])
    vers = np.asarray(dedans, float) if dedans is not None else origine  # d'où l'on voit, DANS la pièce (appareil sur un seuil)
    sortie = []
    for o in objets:
        if o["sorte"] not in sortes:
            continue
        x0, y0, x1, y1 = (float(v) for v in o["boite"])
        # (2/12/2026) un MIROIR : le relief lu dans son rectangle est celui du REFLET ; sa distance est celle du mur AUTOUR de lui
        # le mur) ; sa place et sa taille viennent du mur que le regard touche (le miroir « galet » d'app-001, debout sur la photo,
        # sortait couché, 0,86 × 0,50 m)
        mesure = (place_dans_la_photo(o["boite"], repere, camera, largeur, hauteur, anneau=o["sorte"] in REFLETS)
                  if repere is not None else None)
        if mesure is not None:
            point, distance = np.asarray(mesure["position"], float), float(mesure["distance"])
        else:
            angle = rayon(cam, (x0 + x1) / 2, (y0 + y1) / 2)[0]
            distance = premier_mur(plan, origine, angle, pieces=logement["pieces"])[0]
            if not math.isfinite(distance):
                continue
            point = origine + distance * np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        regard = (point - origine) / max(float(np.linalg.norm(point - origine)), 1e-9)
        m = mur_le_plus_proche(point, logement, vers)
        if m is not None and m[2] <= COLLE_AU_MUR_M:
            position, n = m[0], m[1]
            face, sur_le_mur, de_face = math.degrees(math.atan2(n[1], n[0])), True, abs(float(n @ regard))
        else:
            position, sur_le_mur, de_face = point, False, 1.0
            face = math.degrees(math.atan2(-regard[1], -regard[0]))
        if mesure is not None:
            bas, haut = mesure["bas"], mesure["haut"]
            if HAUTEUR_ENTIERE and o["sorte"] in HAUTEUR_DU_RECTANGLE:
                # LA HAUTEUR ENTIÈRE (30/11/2026). Le relief n'est lu qu'au CŒUR du rectangle (70 % de sa hauteur, puis du 5e au
                # 95e centième des points) : le bas et le haut ainsi mesurés ne couvraient que ~60 % de l'objet. Tout objet
                # accroché sortait trop bas d'un bon tiers (un tableau en hauteur devenait un tableau en largeur ; vu en
                # comparant la forme du rectangle à la forme mesurée, toutes les vues de face désaccordées de la même façon).
                # Le relief donne toujours le MILIEU de l'objet et sa distance ; sa hauteur est celle du rectangle entier.
                demi = (y1 - y0) / 2.0 / float(cam[5]) * math.hypot(distance, (bas + haut) / 2 - float(cam[2]))
                bas, haut = (bas + haut) / 2 - demi, (bas + haut) / 2 + demi
        else:
            bas, haut = (float(cam[2]) + rayon(cam, (x0 + x1) / 2, v)[1] * distance for v in (y1, y0))
        # la largeur vraie d'un objet plat vu de biais est sa largeur apparente divisée par le cosinus de l'angle de vue
        etendue = (x1 - x0) / float(cam[5]) * math.hypot(distance, (bas + haut) / 2 - float(cam[2])) / max(de_face, DE_BIAIS_MIN)
        if HAUTEUR_ENTIERE and o["sorte"] in HAUTEUR_DU_RECTANGLE and sur_le_mur and mesure is not None and etendue < LARGEUR_MAX_M:
            h = hauteur_par_la_forme(position, n, etendue, (bas + haut) / 2, haut - bas, cam, (x1 - x0) / max(y1 - y0, 1e-6))
            bas, haut = (bas + haut) / 2 - h / 2, (bas + haut) / 2 + h / 2
        sortie.append({"sorte": o["sorte"], "position": [float(position[0]), float(position[1])], "face": float(face), "bas": float(bas),
                       "haut": float(haut), "largeur": float(etendue) if etendue < LARGEUR_MAX_M else None, "note": float(o["note"]),
                       "photo": photo, "poids": (x1 - x0) * (y1 - y0), "couleur": _couleur(rgb, o["boite"], o.get("masque")), "sur_le_mur": sur_le_mur,
                       "dit": o.get("dit"), "distance": float(distance), "appareil": [float(origine[0]), float(origine[1])],
                       "boite": [x0, y0, x1, y1], "approche": bool(o.get("approche"))})
        if (RECOPIER_LES_TABLEAUX and o["sorte"] in IMAGE_RECOPIEE and sur_le_mur and not o.get("approche") and de_face >= DE_FACE_MIN
                and etendue < LARGEUR_MAX_M and haut - bas > 0.05):
            vue = decoupe(rgb, o["boite"], largeur, hauteur)
            if vue is not None:
                # remis de face : les quatre coins du rectangle mesuré sur le mur, vus par l'appareil
                vrais = coins_du_masque(o["masque"]) if o.get("masque") is not None else None
                if vrais is not None:  # ses vrais coins, lus sur sa découpe
                    droit = redresser(rgb, o["boite"], vrais, etendue / (haut - bas), tels_quels=True)
                else:
                    droit = redresser(rgb, o["boite"], coins_sur_la_photo(position, n, etendue, bas, haut, cam), etendue / (haut - bas))
                if droit is not None:
                    vue["pixels"] = droit
                sortie[-1]["decoupe"] = {**vue, "de_face": float(de_face)}
    return sortie


def fusionner_au_mur(vus: list[dict], fusion_m: float = FUSION_MUR_M) -> list[dict]:
    """Le même objet accroché vu sur plusieurs photos ne compte qu'une fois (même sorte, à moins de `fusion_m`, plus loin le
    long du regard pour une vue lointaine : moteur.meubles_photos.reunir) ; la place et la face sont celles de sa vue la plus
    PROCHE, les hauteurs et la largeur les médianes."""
    from moteur.meubles_photos import reunir

    sortie = []
    for paquet in reunir(vus, fusion_m, MEME_OBJET_M, cle="sorte"):  # la vue la plus proche en tête : la plus sûre
        tete = paquet[0]
        largeurs = [v["largeur"] for v in paquet if v.get("largeur")]
        couleurs = [v["couleur"] for v in paquet if v.get("couleur")]
        # l'image d'un tableau : celle de sa vue ENTIÈRE la plus grande, à égalité la plus de face
        decoupes = [v["decoupe"] for v in paquet if v.get("decoupe")]
        entieres = [d for d in decoupes if d["entier"]] or decoupes
        tete = {k: v for k, v in tete.items() if k != "decoupe"}
        if entieres:
            tete["decoupe"] = max(entieres, key=lambda d: (d["pixels"].shape[0] * d["pixels"].shape[1] * d["de_face"]))
        # ses vues (photo, rectangle) : pour choisir le modèle qui lui ressemble (moteur/meubles_ressemblants.py)
        tete["_vues"] = [{"photo": v["photo"], "boite": v["boite"]} for v in paquet
                         if v.get("photo") is not None and v.get("boite") and not v.get("approche")]
        sortie.append({**tete, "vues": len(paquet), "bas": float(np.median([v["bas"] for v in paquet])),
                       "haut": float(np.median([v["haut"] for v in paquet])), "largeur": float(np.median(largeurs)) if largeurs else None,
                       "note": float(np.mean([v["note"] for v in paquet])),
                       "couleur": [int(c) for c in np.median(np.array(couleurs), axis=0)] if couleurs else None})
    return sortie


def vers_meubles_au_mur(trouves: list[dict], logement: dict, source: str = "repérage par lecture des photos") -> list[dict]:
    """Objets accrochés trouvés → meubles du logement (statut « estime ») : collés au mur, bas et taille bornés par leur sorte."""
    from moteur.sol_a_plat import piece_de

    hsp = float(logement.get("hauteur_sous_plafond", 2.5))
    sortie, rang = [], {}
    for t in trouves:
        (l0, ep, h0), (bas_min, bas_max) = AU_MUR[t["sorte"]]
        n = np.array([math.cos(math.radians(t["face"])), math.sin(math.radians(t["face"]))])
        position = np.asarray(t["position"], float) + (n * (ep / 2 + 0.01) if t.get("sur_le_mur", True) else 0.0)
        piece = piece_de(position + n * 0.05, logement["pieces"]) or piece_de(position, logement["pieces"])
        if piece is None:
            continue
        largeur = min(max(t["largeur"] or l0, 0.5 * l0), 2.5 * l0)
        hauteur = min(max(t["haut"] - t["bas"], 0.5 * h0), 2.0 * h0)
        if t.get("decoupe") and t.get("largeur"):  # un tableau qui porte son image garde sa FORME quand sa largeur est bornée
            hauteur = min(max((t["haut"] - t["bas"]) * largeur / t["largeur"], 0.2), 2.0 * h0)
        if t["sorte"] == "horloge":
            largeur = hauteur = (largeur + hauteur) / 2
        bas = t["bas"]
        if t["sorte"] == "television":
            # UNE TÉLÉVISION EST EN 16/9 (30/11/2026) : sa hauteur suit sa largeur (mesurée sur le mur du plan), autour du milieu
            # mesuré. Avant : hauteur lue au cœur du rectangle, un tiers trop petite (1,42 m de large pour 0,51 m de haut).
            milieu = (t["bas"] + t["haut"]) / 2
            hauteur = largeur * TELEVISION_FORME + 0.02
            bas = milieu - hauteur / 2
        altitude = min(max(bas, bas_min), bas_max, hsp - 0.05 - hauteur)
        if t["sorte"] == "miroir" and t["bas"] < 0.25:
            altitude = 0.0  # un miroir posé au sol, appuyé au mur
        rang[t["sorte"]] = rang.get(t["sorte"], 0) + 1
        m = {"id": f"{t['sorte']}_lu_{rang[t['sorte']]}", "categorie": t["sorte"], "piece": piece["id"],
             "position": [round(float(position[0]), 3), round(float(position[1]), 3)], "face": round(t["face"], 1),
             "dimensions": [round(largeur, 2), ep, round(hauteur, 2)], "altitude": round(max(altitude, 0.0), 2), "statut": "estime",
             "source": f"{source} ({t['vues']} photo(s))", "confiance": min(1.0, t["note"])}
        if t.get("couleur") and t["sorte"] != "miroir":
            m["couleur"] = t["couleur"]
        if t.get("decoupe"):  # le tableau porte l'image que la photo en montre
            m["image"] = image_en_texte(t["decoupe"]["pixels"])
        if t.get("_vues"):
            m["_vues"] = t["_vues"]
        sortie.append(m)
    return sortie


# ---------------------------------------------------------------- 4. les baies
def baies_d_une_photo(objets: list[dict], cam, plan: dict, logement: dict) -> dict[str, list[int]]:
    """Ce que la lecture d'UNE photo dit des baies du plan : {id de la baie: [fois lue « porte_fenetre », fois lue « fenetre »]}."""
    from moteur import caler_photos as cp
    from moteur.ouvertures_photos import _baies, _touche

    origine = np.array([float(cam[0]), float(cam[1])])
    baies = _baies(logement)
    votes: dict[str, list[int]] = {}
    for o in objets:
        if o["sorte"] not in BAIES:
            continue
        x0, y0, x1, y1 = (float(v) for v in o["boite"])
        touchees: dict[str, int] = {}
        for u in np.linspace(x0, x1, RAYONS_BAIE + 2)[1:-1]:
            angle = rayon(cam, float(u), (y0 + y1) / 2)[0]
            distance, sorte = premier_mur(plan, origine, angle, pieces=logement["pieces"])
            if sorte != 2:
                continue
            proches = [(t, b["id"]) for b in baies if (t := _touche(origine, angle, b["a"], b["b"])) is not None]
            proches = [c for c in proches if abs(c[0] - distance) <= 0.5]
            if proches:
                ident = min(proches, key=lambda c: abs(c[0] - distance))[1]
                touchees[ident] = touchees.get(ident, 0) + 1
        if touchees and max(touchees.values()) >= RAYONS_MIN:
            votes.setdefault(max(touchees, key=touchees.get), [0, 0])[0 if o["sorte"] == "porte_fenetre" else 1] += 1
    return votes


def corriger_les_baies(logement: dict, votes: dict[str, list[int]], mesures: dict[str, list[int]] | None = None,
                       journal=None) -> tuple[dict, list[dict], list[dict]]:
    """Le logement dont les baies ont la sorte LUE sur les photos (majorité des photos qui la montrent ; égalité : rien ne
    change), à DEUX CLÉS : quand la mesure du bas de la baie (moteur.ouvertures_photos, `mesures` : directions « jusqu'au sol »,
    « sur allège ») a un avis net et CONTRAIRE, rien n'est changé et le désaccord est rendu (un doute à montrer). Rend le
    logement, ce qui a changé, les désaccords."""
    from moteur.ouvertures_photos import PART_MIN, VOTES_MIN, corriger

    tranches, desaccords = {}, []
    for ident, (pf, f) in votes.items():
        if pf == f:
            continue
        lu = "porte_fenetre" if pf > f else "fenetre"
        sol, allege = (mesures or {}).get(ident, (0, 0))
        if sol + allege >= VOTES_MIN:
            mesure = "porte_fenetre" if sol / (sol + allege) >= PART_MIN else "fenetre" if allege / (sol + allege) >= PART_MIN else None
            if mesure is not None and mesure != lu:
                desaccords.append({"id": ident, "lu": lu, "mesure": mesure, "votes_lus": [pf, f], "votes_mesure": [sol, allege]})
                if journal:
                    journal(f"  baie {ident} : lue « {lu} », mesurée « {mesure} » : désaccord, rien n'est changé")
                continue
        tranches[ident] = [VOTES_MIN * 10, 0] if lu == "porte_fenetre" else [0, VOTES_MIN * 10]
    lg, changes = corriger(logement, tranches, journal)
    return lg, changes, desaccords


# ---------------------------------------------------------------- 5. les sols
def sols_lus(lecture: dict, releve: dict, logement: dict) -> dict[str, dict]:
    """La famille du sol de chaque pièce d'après la lecture : {id de pièce: {"famille", "uniforme", "autres", "photos"}}.
    La pièce d'une photo est celle que la photo MONTRE (la pièce donnée par le client ou rangée à l'écran, champ « piece » de
    la fiche) ; sans elle, celle où se tient son appareil. La famille est celle que le plus de photos donnent.
    (3/12/2026 : une photo prise depuis le seuil — salle de bains d'app-004, photo 11, appareil dans l'entrée — donnait ses
    carreaux à l'ENTRÉE et la salle de bains restait sans sol ; 4 photos sur cinq logements dans ce cas.)"""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    voix: dict[str, dict] = {}
    for nom, d in releve["cameras"].items():
        sol = (lecture["photos"].get(nom) or {}).get("sol") or {}
        if not sol.get("famille"):
            continue
        ids = {p["id"] for p in logement["pieces"]}
        pid = d.get("piece") if d.get("piece") in ids else None
        if pid is None:
            piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
            if piece is None:
                continue
            pid = piece["id"]
        v = voix.setdefault(pid, {"familles": {}, "autres": set(), "photos": 0, "sens": []})
        trait = sens_du_trait(sol.get("trait"), d["camera"])
        if trait is not None:  # (12/12/2026) le bord d'une lame pointé sur la photo : il passe avant « fond » / « travers »
            v["sens"].append((sol["famille"], trait))
        elif sol.get("sens") in ("fond", "travers"):  # (10/12/2026) le sens du parquet dit sur la photo, ramené sur le plan
            regard = float(d["camera"]["cap"]) + (90.0 if sol["sens"] == "travers" else 0.0)
            v["sens"].append((sol["famille"], regard % 180.0))
        if sol.get("lames") and sol.get("famille") == "lames":  # (10/12/2026) les lames dites sur la photo
            v.setdefault("lames", []).append(sol["lames"])
        v["familles"][sol["famille"]] = v["familles"].get(sol["famille"], 0) + 1
        v["photos"] += 1
        if not sol.get("uniforme", True) and sol.get("autre_famille"):
            v["autres"].add(sol["autre_famille"])
    sortie = {}
    for pid, v in voix.items():
        famille = max(v["familles"], key=v["familles"].get)
        autres = sorted((v["autres"] | set(v["familles"])) - {famille})
        sortie[pid] = {"famille": famille, "uniforme": not autres, "autres": autres, "photos": v["photos"]}
        if famille == "lames" and v.get("lames"):
            largeurs = [l["largeur_m"] for l in v["lames"] if l.get("largeur_m")]
            nuances = [l["nuances"] for l in v["lames"] if l.get("nuances")]
            sortie[pid]["lames"] = {**({"largeur_m": float(np.median(largeurs))} if largeurs else {}),
                                    **({"nuances": max(set(nuances), key=nuances.count)} if nuances else {})}
        sens = sens_lu([s for f, s in v["sens"] if f == famille], logement)
        if sens is not None:
            sortie[pid]["sens"] = sens
    return sortie


def sens_du_trait(trait, camera: dict) -> float | None:
    """(12/12/2026, NT devant la base d'app-006 : « le sens du parquet n'est pas bon ») Le sens, sur le plan (degrés, de 0 à
    180), du bord d'une lame POINTÉ SUR LA PHOTO par la lecture (« trait » : ses deux bouts en pixels), reporté sur le sol par
    l'appareil de la photo ; None si le trait manque ou passe au-dessus de l'horizon. Contrairement à « fond » / « travers »,
    il vaut pour une photo prise de biais (les photos d'annonce le sont presque toutes : prises d'un coin de la pièce) ; et
    un appareil mal placé ne le fausse que de son erreur de cap (le report d'une direction ne dépend pas de la place)."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sens_des_lames import vers_le_sol

    if not trait:
        return None
    cam = camera_depuis_dict(camera)
    (xa, ya), (xb, yb) = (vers_le_sol(float(p[0]), float(p[1]), cam) for p in trait)
    if not np.isfinite([xa, ya, xb, yb]).all() or math.hypot(xb - xa, yb - ya) < 1e-6:
        return None
    return float(math.degrees(math.atan2(yb - ya, xb - xa)) % 180.0)


SENS_LU_PART_MIN = 2 / 3  # deux photos sur trois au moins disent le même sens
SENS_LU_BIAIS_MAX = 30.0  # degrés : un regard plus en biais que cela par rapport aux murs ne vote pas (« fond » y est ambigu)


def sens_lu(regards: list[float], logement: dict) -> float | None:
    """(10/12/2026, mission « base » de NT) Le sens du parquet d'une pièce d'après la LECTURE des photos (« fond » ou « travers »,
    ramené sur le plan par le cap de chaque appareil), rangé sur le plus proche des deux sens des murs ; None si les photos ne
    s'accordent pas. Sert quand la mesure des joints n'est pas sûre (moteur/reconnaitre_sols.sens_des_sols) : séjour d'app-001,
    où les rectangles des meubles cachent presque tous les joints."""
    from moteur.sens_des_lames import axes_du_logement

    if not regards:
        return None
    axes = axes_du_logement(logement)
    proche = lambda r: min(axes, key=lambda a: abs((r - a + 90.0) % 180.0 - 90.0))
    votes = [float(proche(r)) for r in regards if abs((r - proche(r) + 90.0) % 180.0 - 90.0) <= SENS_LU_BIAIS_MAX]
    if not votes:
        return None
    meilleur = max(set(votes), key=votes.count)
    return meilleur if votes.count(meilleur) >= SENS_LU_PART_MIN * len(votes) else None


ROSACE_DIAMETRE_M = 0.50  # une rosace de plâtre courante : 40 à 60 cm de diamètre (la largeur n'est pas encore mesurée)
ROSACE_DIAMETRE_MAX_M = 0.60  # la largeur d'un luminaire vu sur photo est souvent un peu forte : la rosace n'en suit que 1,1 fois
ROSACE_EPAISSEUR_M = 0.035
ROSACE_PART_MIN = 0.34  # au moins un tiers des vues d'un luminaire disent « rosace »


def rosaces(accroches: list[dict], logement: dict, source: str) -> list[dict]:
    """Les ROSACES de plâtre au plafond (1/12/2026) : un luminaire au plafond dont la lecture dit, sur au moins un tiers de
    ses vues, qu'il est « sur rosace » reçoit une rosace collée au plafond, centrée sur son point d'accroche (le plafonnier à
    vasque du séjour d'app-002, vu sur cinq photos ; le film montrait un plafond nu). La largeur n'est pas mesurée : celle d'une
    rosace courante, un peu plus large que le luminaire (une rosace déborde de ce qu'elle porte), au plus 60 cm."""
    hsp = float(logement.get("hauteur_sous_plafond", 2.5))
    sortie = []
    for m in accroches:
        if m.get("categorie") != "suspension" or not m.get("_vues"):
            continue
        dits = [str(v.get("dit") or "").lower() for v in m["_vues"]]
        if sum("rosace" in d for d in dits) < max(1, ROSACE_PART_MIN * len(dits)):
            continue
        d = min(ROSACE_DIAMETRE_MAX_M, max(ROSACE_DIAMETRE_M, 1.1 * float(m["dimensions"][0])))
        sortie.append({"id": f"rosace_{m['id']}", "categorie": "rosace", "piece": m["piece"], "position": list(m["position"]),
                       "face": 0.0, "dimensions": [round(d, 2), round(d, 2), ROSACE_EPAISSEUR_M],
                       "altitude": round(hsp - ROSACE_EPAISSEUR_M, 3), "statut": "estime",
                       "source": f"{source} (rosace dite sur {sum('rosace' in x for x in dits)} vue(s) du luminaire)", "confiance": 0.7})
    return sortie


def sols_des_photos(lecture: dict) -> dict[str, tuple]:
    """Les sols que la lecture dit pour CHAQUE photo : {nom : (famille principale, autre famille)} (photos sans sol lu : absentes).
    Sert à moteur.reconnaitre_sols.reconnaitre : une photo ne vote que parmi ses sols."""
    sortie = {}
    for nom, fiche in lecture["photos"].items():
        sol = (fiche or {}).get("sol") or {}
        if sol.get("famille"):
            sortie[nom] = tuple(f for f in (sol["famille"], sol.get("autre_famille")) if f)
    return sortie


def appliquer_les_sols(pieces: dict, lus: dict[str, dict]) -> dict:
    """REMPLACÉ le 17/11/2026 (gardé pour la mesure « avant », pc/verification/mesurer_sols_lus.py) : la lecture est maintenant
    donnée À la décision (reconnaitre_sols.reconnaitre(lus=…, sols_des_photos=…)) ; appliquée après, elle effaçait le sol que la
    brique avait pris pour principal quand la lecture le dit second (les lames de l'entrée d'app-001 : sol juste 79 % → 92 %).
    Le résultat de la brique photos (moteur.reconnaitre_sols.reconnaitre → « pieces ») corrigé par la lecture : la famille de
    la pièce est celle qui est LUE ; ses zones d'un autre sol ne sont gardées que si la lecture dit que la pièce a aussi CE sol
    (une zone de la famille lue rejoint le sol de la pièce ; une zone d'un sol que personne n'a lu est une erreur de la brique)."""
    sortie = {}
    for pid, s in pieces.items():
        lu = lus.get(pid)
        if lu is None:
            sortie[pid] = s
            continue
        zones = [z for z in s.get("zones", []) if z["famille"] != lu["famille"] and z["famille"] in lu["autres"]]
        sortie[pid] = {**s, "famille": lu["famille"], "zones": zones, "famille_brique": s["famille"]}
    return sortie


# ---------------------------------------------------------------- l'ensemble
def poser(releve: dict, logement: dict, racine, objets_par_photo: dict[str, list[dict]], modele_moge=None, par_sorte: bool = True,
          source: str = "repérage par lecture des photos", journal=lambda *_: None, equiper: bool = True, associer: bool = True,
          adosser: bool = True, rangees_par_photo: dict[str, list[dict]] | None = None, mesurer_la_taille: bool = True,
          tablees: bool = True) -> dict:
    """Photos placées (fiche cameras-photos.json) + objets de chaque photo avec leur sorte → ce qu'Atelya en fait :
    {"meubles": meubles à ajouter au logement (au sol rangés, suspendus, au mur), "baies": votes,
     "equipements": ce que moteur.equipements.poser rend (équipements à ajouter, rideaux, passe-plats, non posés)}.
    `equiper` faux : les équipements sont seulement comptés (rien n'est posé), comme avant le 16/11/2026."""
    from pathlib import Path

    import cv2

    from moteur import caler_photos as cp
    from moteur import equipements as eq
    from moteur import meubles_photos, moge
    from moteur import objets_accroches as oa
    from moteur import reperer_meubles as rm
    from moteur.camera_photo import camera_depuis_dict
    from moteur.images import lire_image as _lire_image
    from moteur.ranger_meubles import ranger
    from moteur.sol_a_plat import piece_de, piece_de_l_appareil

    modele_moge = modele_moge or moge.charger()
    plan = cp.plan_du_logement(logement)
    hsp = float(logement.get("hauteur_sous_plafond", 2.5))
    dossier, fichier = Path(racine) / releve["photos"], releve.get("fichier", "{nom}.png")
    vus, par_photo, suspendus, au_mur, vues_equipements, baies, tailles = [], [], [], [], [], {}, []
    vides = eq.vides_du_plan(logement) if equiper else []
    # LE FILIGRANE DE L'AGENCE effacé de chaque photo avant d'y prendre une couleur ou une image (3/12/2026 : le logo « Junot »
    # recopié dans les tableaux d'app-005 ; moteur/filigrane.py)
    from moteur import filigrane

    noms_annonce = sorted(f.stem for f in dossier.iterdir() if f.is_file() and f.name == fichier.format(nom=f.stem)) if dossier.is_dir() else []
    filigranes = filigrane.des_photos(dossier, fichier, noms_annonce) if FILIGRANE else {}
    if filigranes:
        journal(f"filigrane de l'agence repéré sur {len(filigranes)} photo(s) sur {len(noms_annonce)} : effacé")

    par_fichier = {fichier.format(nom=n): m for n, m in filigranes.items()}

    def lire_image(f):
        image = _lire_image(f)
        return image if image is None else filigrane.effacer(image, par_fichier.get(Path(f).name))
    # les RANGÉES de cuisine dites par la lecture (moteur/rangees.py) : rangées d'abord le long de leur mur ; leurs rectangles
    # ne sont plus posés un par un
    rangees = {"meubles": [], "pris": set()}
    if rangees_par_photo:
        from moteur import rangees as rg

        declarations = []
        for nom, d in releve["cameras"].items():
            if not rangees_par_photo.get(nom):
                continue
            image = lire_image(dossier / fichier.format(nom=nom))
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if image is not None else None
            boites = {int(o["numero"]): o["boite"] for o in objets_par_photo.get(nom) or []}
            decoupes = {int(o["numero"]): o.get("masque") for o in objets_par_photo.get(nom) or []}
            couleurs = {n: _couleur(rgb, b, decoupes.get(n)) for n, b in boites.items()}
            declarations += [{"photo": nom, "cam": camera_depuis_dict(d["camera"]), "mur": r["mur"], "suite": r["suite"], "boites": boites,
                              "couleurs": couleurs} for r in rangees_par_photo[nom]]
        rangees = rg.poser(declarations, logement, plan, journal)
    # ce que les rangées ont déjà rangé, par pièce : une AUTRE photo qui aperçoit la même cuisine (par une porte, de loin) sans
    # en dire les rangées ne la pose pas une seconde fois
    # … ni quand, vue de loin ou de biais, elle fait tomber un élément juste à côté, dans la pièce OUVERTE sur la cuisine
    # (28/11/2026, app-004 : la colonne de la cuisine, vue du séjour et du fond de la cuisine, posée une seconde fois dans
    # l'entrée ouverte, à 90 cm de la vraie) : ce que les rangées ont rangé vaut pour tout l'espace ouvert de leur pièce
    deja_ranges: dict[str, set] = {}
    ouverts = cp.espaces_ouverts(logement, plan)
    for m in rangees["meubles"]:
        for p in ouverts.get(m["piece"], {m["piece"]}):
            deja_ranges.setdefault(p, set()).add(m["categorie"])
    for k, (nom, d) in enumerate(releve["cameras"].items()):
        objets = [o for o in objets_par_photo.get(nom) or [] if (nom, int(o["numero"])) not in rangees["pris"]]
        image = lire_image(dossier / fichier.format(nom=nom))
        if image is None:
            raise FileNotFoundError(dossier / fichier.format(nom=nom))
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        hauteur, largeur = rgb.shape[:2]
        tailles.append((largeur, hauteur))
        cam = camera_depuis_dict(d["camera"])
        piece, _ = piece_de_l_appareil(cam, logement["pieces"])
        repere = cp.repere(cp.mesurer(modele_moge, rgb, float(d["camera"]["f"])), hsp) if objets else None
        de_la_photo = au_sol_d_une_photo(objets, cam, largeur, hauteur, piece, rgb, photo=k, repere=repere, camera=d["camera"], plan=plan,
                                         logement=logement, adosser=adosser, mesurer_la_taille=mesurer_la_taille)
        if deja_ranges and not (rangees_par_photo or {}).get(nom):
            de_la_photo = [v for v in de_la_photo if v.get("categorie") not in deja_ranges.get(v.get("piece"), ())]
        vus += de_la_photo
        par_photo.append(de_la_photo)
        suspendus += oa.suspensions_d_une_photo(
            [{"phrase": oa.PHRASES[0], "note": max(float(o["note"]), oa.NOTE_MIN), "boite": o["boite"], "dit": o.get("dit")}
             for o in objets if o["sorte"] == "suspension"],
            repere, d["camera"], largeur, hauteur, logement, rgb, photo=k)
        au_mur += au_mur_d_une_photo(objets, cam, d["camera"], plan, repere, largeur, hauteur, logement, rgb, photo=k)
        vues_equipements += [v for v in eq.vues_d_une_photo(objets, cam, d["camera"], plan, repere, largeur, hauteur, logement, rgb, photo=k,
                                                            vides=vides)
                             if not (v.get("sorte") == "refrigerateur" and "refrigerateur" in deja_ranges.get(v.get("piece"), ()))]
        for ident, (pf, f) in baies_d_une_photo(objets, cam, plan, logement).items():
            t = baies.setdefault(ident, [0, 0])
            t[0] += pf
            t[1] += f
        journal(f"  {nom} : {len(de_la_photo)} meuble(s) au sol, {sum(1 for o in objets if o['sorte'] == 'suspension')} suspension(s), "
                f"{sum(1 for o in objets if o['sorte'] in AU_MUR)} au mur, {sum(1 for o in objets if o['sorte'] in eq.SORTES_LUES)} équipement(s)")
    if associer:  # le même meuble d'une photo à l'autre : des vues les plus sûres aux moins sûres (16/11/2026)
        trouves = meubles_photos.associer(vus, par_sorte=par_sorte)
        appareils = [(camera_depuis_dict(d["camera"]), t) for d, t in zip(releve["cameras"].values(), tailles)]
        lus = {k: objets_par_photo.get(nom) or [] for k, nom in enumerate(releve["cameras"])}
        trouves = confirmer_les_lointains(trouves, appareils, plan, logement, journal, par_sorte=par_sorte, objets_par_photo=lus)
    else:
        trouves = meubles_photos.fusionner(vus, par_sorte=par_sorte)
    for t in trouves:
        t.pop("_vues", None)
    # un meuble mesuré SUR son mur (contre_le_mur) y est déjà : le coller de nouveau le déplacerait vers un autre mur
    trouves = [m if m.get("largeur_mur") else rm.coller_au_mur(m, piece_de(m["position"], logement["pieces"])) for m in trouves]
    trouves = rm.plafonner(trouves, par_photo, logement)
    nouveaux = rm.vers_meubles_du_logement(trouves, logement)
    # d'où chaque meuble a été vu (clé privée, retirée avant de rendre les meubles) : un meuble mesuré dans une cheminée glisse
    # le long de ce regard (moteur.equipements.faire_place). « reperage_k » est le k-ième des meubles trouvés.
    regards = {f"reperage_{k}": [mes["appareil"] for mes in t.get("mesures", []) if mes.get("appareil")] for k, t in enumerate(trouves, start=1)}
    # sur quelles photos chaque meuble a été vu (clé privée) : deux meubles qu'une même photo montre sont deux vrais meubles
    # (moteur.ranger_meubles, règle 3)
    photos_de = {f"reperage_{k}": sorted(p for p in (t.get("photos") or []) if p is not None) for k, t in enumerate(trouves, start=1)}
    for m in nouveaux:
        m["source"] = m["source"].replace("repérage photos", source)
        if equiper and regards.get(m["id"]):
            m["_appareils"] = regards[m["id"]]
        if photos_de.get(m["id"]):
            m["_photos"] = photos_de[m["id"]]
    # LE BÂTI AJUSTÉ À SES PHOTOS (10/12/2026, moteur/ajuster_aux_photos.py) : un élément bâti vu sur au moins deux photos
    # prend la place et la taille au sol qui rendent ses rectangles, vus de chaque appareil, ceux que la lecture a dits
    from moteur import ajuster_aux_photos as ajp
    from moteur.bati import est_bati

    from moteur import fidelite_photos as fp_ajp

    murs_ajp = fp_ajp._murs_et_trous(logement)
    noms = list(releve["cameras"])
    trouve_de = {f"reperage_{k}": t_ for k, t_ in enumerate(trouves, start=1)}  # (vers_meubles_du_logement en saute)
    for k, m in enumerate(nouveaux, start=1):
        t_ = trouve_de.get(m["id"])
        if t_ is None or not est_bati(m):
            continue
        vues_lues = []
        for membre in t_.get("membres", []):
            if membre.get("photo") is None or membre.get("numero") is None:
                continue
            nom = noms[membre["photo"]]
            boite = next((o["boite"] for o in objets_par_photo.get(nom) or [] if int(o["numero"]) == int(membre["numero"])), None)
            if boite is not None:
                vues_lues.append((camera_depuis_dict(releve["cameras"][nom]["camera"]), *tailles[membre["photo"]], boite))
        if len(vues_lues) < 2:
            continue
        contour = next((p["contour"] for p in logement["pieces"] if p["id"] == m.get("piece")), None)
        vues_par = {membre["photo"] for membre in t_.get("membres", []) if membre.get("photo") is not None}
        absents = [(camera_depuis_dict(releve["cameras"][nom]["camera"]), *tailles[j]) for j, nom in enumerate(noms) if j not in vues_par]
        ajuste, avant, apres = ajp.ajuster(m, vues_lues, contour, graine=k, absents=absents, murs=murs_ajp)
        if ajuste is not m:
            journal(f"  {m['id']} ({m['categorie']}) ajusté à ses {len(vues_lues)} photos : accord {avant:.2f} → {apres:.2f}, "
                    f"{m['position']} → {ajuste['position']}, {m['dimensions']} → {ajuste['dimensions']}")
            # sa place est maintenant CONFIRMÉE par ses photos : le rangement qui suit ne la déplace plus (essai n47 : le volume
            # bleu, ajusté, était ensuite repoussé de 53 cm vers l'entrée et bouchait la photo 07)
            m.update(position=ajuste["position"], dimensions=ajuste["dimensions"], bati=True)
    deja = list(logement.get("meubles", [])) + rangees["meubles"]  # les rangées de cuisine sont en place : le reste se range autour
    tous = deja + nouveaux
    if tablees:  # les chaises et tabourets autour de leur table, tournés vers elle (moteur/tablees.py, 17/11/2026)
        from moteur import tablees as tb

        tous, _ = tb.ranger(tous, logement, journal)
    ranges, _ = ranger(tous, logement, journal=journal)
    if tablees:  # une table que le rangement a déplacée (sortie d'un mur) retrouve ses chaises
        ranges, _ = tb.ranger(ranges, logement)
    nouveaux = [m for m in ranges if not any(m["id"] == x["id"] for x in deja)]
    accroches = oa.vers_meubles(oa.fusionner(suspendus), logement, avec_vues=True) + vers_meubles_au_mur(fusionner_au_mur(au_mur), logement, source)
    accroches += rosaces(accroches, logement, source)
    for m in accroches:
        m["source"] = m["source"].replace("repérage photos", source)
    pris = {m["id"] for m in deja} | {p["id"] for p in logement["pieces"]}
    for m in nouveaux + accroches:
        while m["id"] in pris:
            m["id"] += "b"
        pris.add(m["id"])
    poses = rangees["meubles"] + nouveaux + accroches
    deja = list(logement.get("meubles", []))
    if equiper:
        equipements = eq.poser(vues_equipements, logement, deja + poses, journal, vides=vides)
        # une cheminée est bâtie : les meubles posés d'après les photos qui la traversaient se sont écartés (ou sont retirés)
        ranges = {m["id"]: m for m in equipements.pop("meubles_ranges")}
        poses = [ranges[m["id"]] for m in poses if m["id"] in ranges]
        for m in equipements["meubles"]:
            while m["id"] in pris:
                m["id"] += "b"
            pris.add(m["id"])
    else:
        equipements = {"meubles": [], "rideaux": {}, "passe_plats": [], "murs": [], "colonnes": [], "mesures": [],
                       "non_poses": [{"sorte": v["sorte"] or v["lu"], "piece": v["piece"], "raison": "équipements non demandés"}
                                     for v in vues_equipements]}
    vues_des_accroches = {}
    for m in poses:
        m.pop("_appareils", None)
        m.pop("_photos", None)
        if m.get("_vues"):
            vues_des_accroches[m["id"]] = m["_vues"]
        m.pop("_vues", None)
    return {"meubles": poses, "equipements": equipements, "baies": baies,
            "trace": {"trouves": trouves, "photos": list(releve["cameras"]), "accroches": vues_des_accroches}}
