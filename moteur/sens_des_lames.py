"""Le SENS des lames d'un parquet, et leur LARGEUR, lus sur les photos du client (17/11/2026).

Pourquoi : NT, en comparant les photos et la maquette : « je ne les trouve absolument pas ressemblants tant sur la couleur que
sur la direction du parquet ». Jusqu'ici le sens des lames n'était jamais lu : c'était celui des murs les plus longs du
logement, le même partout (moteur.habillage.orientation_sols).

Comment : sur une photo, les joints entre les lames sont de longs traits fins. On relève les traits droits de la photo
(détecteur de segments d'OpenCV), on ne garde que ceux qui sont posés sur le SOL d'une pièce (pas sur un meuble : masque
« pas du sol » ; pas au pied d'un mur : ce serait la plinthe ; pas le bord d'une tache de soleil ou d'une ombre :
`bords_de_taches`), et on reporte chacun sur le plan grâce à la place de l'appareil.
Sur le plan, tous les joints d'un parquet à lames droites ont la même direction : c'est le pic de l'histogramme des directions.
La largeur des lames est l'écart le plus fréquent entre deux joints voisins.

Angles en degrés dans le repère du logement, de 0 à 180 : 0 = lames le long de l'axe x, 90 = le long de l'axe y.
"""
from __future__ import annotations

import math

import numpy as np

VERSION = "0.1.0"
LONGUEUR_MIN_PX = 25.0  # un trait plus court sur la photo n'est pas un joint sûr
LONGUEUR_MIN_M = 0.25  # ni un trait de moins de 25 cm sur le sol
DISTANCE_MAX_M = 7.0  # au-delà, un pixel couvre trop de sol
PLINTHE_M = 0.10  # un trait à moins de 10 cm d'un mur est le pied du mur, pas un joint
LARGEUR_PIC = 8  # degrés de part et d'autre du pic comptés « dans le sens des lames »
PART_SURE = 0.45  # part du poids des traits dans le pic (et son vis-à-vis à 90°) pour que le sens soit sûr
POIDS_MIN_M = 6.0  # il faut au moins 6 m de traits en tout
RAYON_M = 0.25  # un trait dont le prolongement passe à moins de 25 cm du pied de l'appareil est écarté (voir traits_du_sol)
ECART_AXE = 12.0  # degrés : un trait à moins de ça d'un sens des murs compte pour ce sens
CASE_PEIGNE_M = 0.02  # les joints sont rangés en travers par cases de 2 cm
PLAFOND_CASE_M = 0.5  # une case ne compte pas plus de 50 cm de traits (un bord de table ne vaut pas dix joints)
NOTE_MIN_M = 3.0  # il faut au moins 3 m de joints ainsi comptés (six joints distincts au moins)
RAPPORT_MIN = 2.0  # et deux fois plus que dans l'autre sens des murs
# (12/12/2026) Une fois les bords de taches de soleil écartés (bords_de_taches), il reste moins de traits mais ils sont plus
# justes : 2 m de joints suffisent quand l'autre sens des murs n'en a presque aucun (quatre fois moins). Chambre 1 d'app-001 :
# 2,9 m contre 0, après 3,2 m contre 0,5 avant le filtre ; le même sens, qui serait sinon passé « pas sûr » à 10 cm près.
NOTE_MIN_NETTE_M = 2.0
RAPPORT_NET = 4.0
# (12/12/2026, NT devant la base de la maison app-006 : « le sens du parquet n'est pas bon ») Un JOINT est un trait fin entre deux
# lames presque aussi claires l'une que l'autre ; le BORD D'UNE TACHE de soleil ou d'une ombre sépare un côté clair d'un côté
# sombre. Sur des photos en plein soleil, ces bords sont les traits les plus longs et les plus nets du sol, et tous parallèles
# (ils suivent le soleil) : le sens trouvé était celui du soleil (salle à manger d'app-006 : 8,3 m « de joints » le long de x,
# presque tous des bords de taches).
MARCHE = 0.20  # écart de clarté entre les deux côtés d'un trait, en part du côté le plus clair, à partir duquel c'est un bord de tache
BRULE = 240.0  # un côté aussi clair (sur 255) est une tache de soleil, quel que soit l'autre
COTE_DES_SONDES = 5.0 / 1206.0  # distance des sondes au trait, en part de la largeur de la photo


def bords_de_taches(gris: np.ndarray, segments: np.ndarray) -> np.ndarray:
    """Vrai pour chaque segment (N, 4 : u1, v1, u2, v2) de l'image en gris qui est le bord d'une tache de soleil ou d'une ombre :
    la clarté médiane, sondée le long du trait de chaque côté, saute de MARCHE ou plus, ou l'un des côtés est brûlé."""
    import cv2

    s = np.asarray(segments, float).reshape(-1, 4)
    if not len(s):
        return np.zeros(0, bool)
    h, w = gris.shape[:2]
    flou = cv2.GaussianBlur(np.asarray(gris, np.float32), (0, 0), 1.5)
    d = max(3.0, COTE_DES_SONDES * w)
    du, dv = s[:, 2] - s[:, 0], s[:, 3] - s[:, 1]
    longueur = np.maximum(np.hypot(du, dv), 1e-9)
    nu, nv = -dv / longueur, du / longueur
    t = np.linspace(0.15, 0.85, 9)[None, :]
    cotes = []
    for signe in (-1.0, 1.0):
        u = s[:, 0:1] + du[:, None] * t + signe * d * nu[:, None]
        v = s[:, 1:2] + dv[:, None] * t + signe * d * nv[:, None]
        dedans = (u >= 0) & (u <= w - 1) & (v >= 0) & (v <= h - 1)
        valeurs = flou[np.clip(v.round().astype(int), 0, h - 1), np.clip(u.round().astype(int), 0, w - 1)]
        cotes.append(np.ma.median(np.ma.array(valeurs, mask=~dedans), axis=1).filled(np.nan))
    a, b = cotes
    clair = np.fmax(a, b)
    with np.errstate(invalid="ignore"):
        return (np.abs(a - b) >= MARCHE * np.maximum(clair, 1.0)) | (clair >= BRULE)


def vers_le_sol(u, v, cam):
    """Le point du sol (z = 0) vu au pixel (u, v) par l'appareil `cam` (8 nombres, moteur.camera_photo) ; NaN au-dessus de
    l'horizon. Accepte des tableaux."""
    from moteur.camera_photo import axes

    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    a, b = (np.asarray(u, float) - u0) / f, (np.asarray(v, float) - v0) / f
    dx, dy, dz = (vue[k] + a * droite[k] - b * haut[k] for k in range(3))
    t = np.where(dz < -1e-6, -z / np.where(dz < -1e-6, dz, -1.0), np.nan)
    return x + t * dx, y + t * dy


def traits_du_sol(photo_rgb: np.ndarray, cam, logement: dict, pas_du_sol: np.ndarray | None = None) -> list[dict]:
    """Les traits droits de la photo posés sur le sol d'une pièce, reportés sur le plan :
    [{"piece", "a": (x, y), "b": (x, y), "angle" (0-180), "longueur" (m), "milieu": (x, y)}]."""
    import cv2

    from moteur.sol_a_plat import dans_polygone, visibles_depuis

    gris = cv2.cvtColor(photo_rgb, cv2.COLOR_RGB2GRAY)
    lignes = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gris)[0]
    if lignes is None:
        return []
    s = np.asarray(lignes, float).reshape(-1, 4)  # (N, 1, 4) ou (N, 4) selon la version d'OpenCV
    s = s[np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1]) >= LONGUEUR_MIN_PX]
    s = s[~bords_de_taches(gris, s)]  # ni le bord d'une tache de soleil, ni celui d'une ombre
    if not len(s):
        return []
    h, w = gris.shape
    if pas_du_sol is not None:  # ni un bout ni le milieu sur un meuble
        garde = np.ones(len(s), bool)
        for uu, vv in ((s[:, 0], s[:, 1]), (s[:, 2], s[:, 3]), ((s[:, 0] + s[:, 2]) / 2, (s[:, 1] + s[:, 3]) / 2)):
            garde &= ~pas_du_sol[np.clip(vv.round().astype(int), 0, h - 1), np.clip(uu.round().astype(int), 0, w - 1)]
        s = s[garde]
    ax, ay = vers_le_sol(s[:, 0], s[:, 1], cam)
    bx, by = vers_le_sol(s[:, 2], s[:, 3], cam)
    ok = np.isfinite(ax) & np.isfinite(bx)
    ax, ay, bx, by = ax[ok], ay[ok], bx[ok], by[ok]
    mx, my = (ax + bx) / 2, (ay + by) / 2
    longueur = np.hypot(bx - ax, by - ay)
    cx, cy = float(cam[0]), float(cam[1])
    ok = (longueur >= LONGUEUR_MIN_M) & (np.hypot(mx - cx, my - cy) <= DISTANCE_MAX_M) & (np.hypot(ax - cx, ay - cy) <= DISTANCE_MAX_M + 2) \
        & (np.hypot(bx - cx, by - cy) <= DISTANCE_MAX_M + 2)
    sortie = []
    for p in logement["pieces"]:
        c = np.asarray(p["contour"], float)
        dans = ok & dans_polygone(ax, ay, c) & dans_polygone(bx, by, c) & dans_polygone(mx, my, c)
        if not dans.any():
            continue
        # vus sans mur entre l'appareil et le trait (une autre pièce aperçue par une porte : le milieu doit être visible)
        visible = np.zeros(len(mx), bool)
        dedans_piece = bool(dans_polygone(np.array([cx]), np.array([cy]), c)[0])
        if dedans_piece:
            visible[dans] = visibles_depuis(mx[dans], my[dans], (cx, cy), c)
        else:
            visible[dans] = True
        for i in np.nonzero(dans & visible)[0]:
            if _distance_au_contour((mx[i], my[i]), c) < PLINTHE_M:
                continue
            # Un trait qui VISE le pied de l'appareil n'est presque jamais un joint : c'est l'arête verticale d'un meuble, d'un
            # pied de table ou d'une porte (toute verticale tombe sur le sol en rayon partant de l'appareil), ou le reflet d'une
            # fenêtre. Les joints d'un parquet posé dans le sens du regard sont parallèles entre eux : seuls ceux du milieu
            # visent l'appareil, les autres restent.
            ux, uy = (bx[i] - ax[i]) / longueur[i], (by[i] - ay[i]) / longueur[i]
            if abs((cx - ax[i]) * uy - (cy - ay[i]) * ux) < RAYON_M:
                continue
            angle = math.degrees(math.atan2(by[i] - ay[i], bx[i] - ax[i])) % 180.0
            sortie.append({"piece": p["id"], "a": (float(ax[i]), float(ay[i])), "b": (float(bx[i]), float(by[i])), "angle": angle,
                           "longueur": float(longueur[i]), "milieu": (float(mx[i]), float(my[i]))})
    return sortie


def _distance_au_contour(point, contour: np.ndarray) -> float:
    d = math.inf
    for a, b in zip(contour, np.roll(contour, -1, axis=0)):
        u = b - a
        n = float(u @ u)
        t = 0.0 if n == 0 else max(0.0, min(1.0, float((np.asarray(point) - a) @ u) / n))
        d = min(d, float(np.hypot(*(np.asarray(point) - (a + t * u)))))
    return d


def sens(traits: list[dict]) -> dict | None:
    """Le sens des lames d'après des traits du sol : {"sens" (degrés, 0-180), "part" (part du poids des traits dans le pic),
    "travers" (part dans le sens perpendiculaire : les bouts de lames), "poids_m", "sur" (bool)} ; None sans trait.
    Chaque trait pèse sa longueur sur le sol (au plus 2 m : un grand reflet ne décide pas seul)."""
    if not traits:
        return None
    angles = np.array([t["angle"] for t in traits])
    poids = np.minimum(np.array([t["longueur"] for t in traits]), 2.0)
    histo = np.zeros(180)
    np.add.at(histo, np.floor(angles).astype(int) % 180, poids)
    noyau = np.exp(-0.5 * (np.arange(-12, 13) / 3.0) ** 2)
    lisse = np.convolve(np.concatenate([histo[-12:], histo, histo[:12]]), noyau / noyau.sum(), mode="valid")
    pic = int(lisse.argmax())
    ecart = lambda a, b: np.abs((a - b + 90.0) % 180.0 - 90.0)
    pres = ecart(angles, pic + 0.5) <= LARGEUR_PIC
    # le sens précis : moyenne des angles du pic (sur le cercle de 180°)
    doubles = np.radians(2 * angles[pres])
    precis = (math.degrees(math.atan2(float((poids[pres] * np.sin(doubles)).sum()), float((poids[pres] * np.cos(doubles)).sum()))) / 2) % 180.0
    part = float(poids[pres].sum() / poids.sum())
    travers = float(poids[ecart(angles, pic + 90.5) <= LARGEUR_PIC].sum() / poids.sum())
    return {"sens": round(precis, 1), "part": round(part, 3), "travers": round(travers, 3), "poids_m": round(float(poids.sum()), 1),
            "traits": int(len(traits)), "sur": bool(part + travers >= PART_SURE and part >= 1.5 * travers and poids.sum() >= POIDS_MIN_M)}


# L'ANGLE DES CHEVRONS d'un point de Hongrie (10/12/2026, NT : « le parquet n'est toujours pas dans le bon sens » sur la photo
# au volume bleu d'app-001). Les rangs étaient justes, mais les lames étaient coupées à 45° (supposé) quand les photos les
# montrent à environ 52° des rangs : les traits de la maquette ne tombaient pas sur ceux de la photo et l'œil lisait un
# autre sens. L'angle est l'écart, pondéré par la longueur, entre les bords des lames et le sens des rangs.
CHEVRON_ECART = (25.0, 70.0)  # degrés : un trait aussi penché sur les rangs est le bord d'une lame
CHEVRON_MIN_M = 4.0  # il faut au moins 4 m de bords de lames pour dire l'angle


def angle_des_chevrons(traits: list[dict], sens_deg: float) -> dict | None:
    """L'angle (degrés) entre les lames d'un point de Hongrie et ses rangs (`sens_deg`), mesuré sur les traits du sol : la
    médiane pondérée des écarts entre 25 et 70° ; {"angle", "m" (longueur de traits comptés)}, ou None si trop peu de traits."""
    ecarts, poids = [], []
    for t in traits:
        e = abs((t["angle"] - sens_deg + 90.0) % 180.0 - 90.0)
        if CHEVRON_ECART[0] <= e <= CHEVRON_ECART[1]:
            ecarts.append(e)
            poids.append(t["longueur"])
    if sum(poids) < CHEVRON_MIN_M:
        return None
    ordre = np.argsort(ecarts)
    cumul = np.cumsum(np.asarray(poids)[ordre])
    angle = float(np.asarray(ecarts)[ordre][int(np.searchsorted(cumul, cumul[-1] / 2))])
    return {"angle": round(angle, 1), "m": round(float(sum(poids)), 1)}


def largeur_des_lames(traits: list[dict], sens_deg: float, mini: float = 0.04, maxi: float = 0.35) -> dict | None:
    """La largeur des lames : l'écart le plus fréquent entre deux joints voisins (traits dans le sens des lames, rangés en
    travers). {"largeur_m", "ecarts"} ; None s'il y a trop peu de joints voisins."""
    a = math.radians(sens_deg)
    le_long, en_travers = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    ecart = lambda x: abs((x - sens_deg + 90.0) % 180.0 - 90.0)
    joints = [t for t in traits if ecart(t["angle"]) <= LARGEUR_PIC]
    ecarts = []
    for i, t in enumerate(joints):
        m = np.asarray(t["milieu"])
        proche = None
        for j, autre in enumerate(joints):
            if i == j:
                continue
            d = np.asarray(autre["milieu"]) - m
            long_, travers_ = float(d @ le_long), float(d @ en_travers)
            # un joint VOISIN : en face (les deux traits se recouvrent le long des lames) et du côté positif
            if abs(long_) <= (t["longueur"] + autre["longueur"]) / 2 and 0.02 < travers_ <= maxi * 1.5:
                proche = travers_ if proche is None else min(proche, travers_)
        if proche is not None:
            ecarts.append(proche)
    ecarts = [e for e in ecarts if mini <= e <= maxi]
    if len(ecarts) < 12:
        return None
    histo, bords = np.histogram(ecarts, bins=np.arange(mini, maxi + 0.01, 0.01))
    lisse = np.convolve(histo, [0.25, 0.5, 0.25], mode="same")
    k = int(lisse.argmax())
    autour = [e for e in ecarts if abs(e - (bords[k] + 0.005)) <= 0.015]
    return {"largeur_m": round(float(np.median(autour)), 3), "ecarts": len(ecarts), "part": round(len(autour) / len(ecarts), 2)}


def axes_du_logement(logement: dict) -> tuple[float, float]:
    """Les deux sens des murs du logement (degrés) : celui des murs les plus longs, et son travers (même règle que
    moteur.habillage.orientation_sols, sur le logement écrit en dictionnaire)."""
    poids: dict[int, float] = {}
    for m in logement.get("murs", []):
        (x0, y0), (x1, y1) = m["debut"], m["fin"]
        angle = round(math.degrees(math.atan2(y1 - y0, x1 - x0))) % 180
        poids[angle] = poids.get(angle, 0.0) + math.hypot(x1 - x0, y1 - y0)
    premier = float(max(poids, key=poids.get)) if poids else 0.0
    return premier, (premier + 90.0) % 180.0


def sens_par_photos(traits: list[dict], axes: tuple[float, float]) -> dict | None:
    """(10/12/2026, mission « base » de NT) Le sens choisi PHOTO PAR PHOTO quand tous les traits mélangés hésitent : chaque photo
    dont le peigne est sûr vote pour son sens, avec le poids de sa note ; le sens retenu doit peser RAPPORT_MIN fois l'autre.
    Pourquoi : d'une photo à l'autre, les joints reportés sur le plan ne tombent pas exactement au même endroit (place des
    appareils à quelques centimètres près) et leurs peignes se brouillent. Séjour d'app-001 (point de Hongrie) : mélangés,
    53 m contre 30 (pas sûr : le sens général du logement, faux, était posé) ; photo par photo, les photos 01 et 03 disent 90°
    (20,7 m), la photo 02 seule dit 0° (5,2 m, surtout le bord du parquet droit de la cuisine) : 90°, comme sur les photos."""
    par_photo: dict[str, list[dict]] = {}
    for t in traits:
        if t.get("photo") is not None:
            par_photo.setdefault(t["photo"], []).append(t)
    poids = {float(a): 0.0 for a in axes}
    for liste in par_photo.values():
        c = sens_parmi(liste, axes)
        if c is not None and c["sur"]:
            poids[c["sens"]] += c["note"]
    if not any(poids.values()):
        return None
    sens = max(poids, key=poids.get)
    note, autre = poids[sens], sum(v for a, v in poids.items() if a != sens)
    return {"sens": sens, "note": round(note, 1), "autre": round(autre, 1), "sur": bool(note >= RAPPORT_MIN * autre),
            "par_photos": True}


def sens_parmi(traits: list[dict], axes: tuple[float, float]) -> dict | None:
    """Le sens des lames CHOISI ENTRE LES DEUX SENS DES MURS (un parquet est presque toujours posé le long d'un mur) :
    {"sens" (l'axe retenu), "note" (m de joints comptés dans ce sens), "autre" (dans l'autre sens), "sur"}.
    Les traits proches d'un axe sont rangés EN PEIGNE : par cases de 2 cm en travers, chaque case plafonnée. Un parquet donne
    beaucoup de joints parallèles (beaucoup de cases) ; un bord de table ou un reflet, une ou deux."""
    if not traits:
        return None
    notes = []
    for axe in axes:
        a = math.radians(axe)
        cases: dict[int, float] = {}
        for t in traits:
            if abs((t["angle"] - axe + 90.0) % 180.0 - 90.0) > ECART_AXE:
                continue
            travers = -t["milieu"][0] * math.sin(a) + t["milieu"][1] * math.cos(a)
            k = int(round(travers / CASE_PEIGNE_M))
            cases[k] = min(cases.get(k, 0.0) + t["longueur"], PLAFOND_CASE_M)
        notes.append(sum(cases.values()))
    k = int(np.argmax(notes))
    note, autre = notes[k], notes[1 - k]
    return {"sens": float(axes[k]), "note": round(note, 1), "autre": round(autre, 1),
            "sur": bool((note >= NOTE_MIN_M and note >= RAPPORT_MIN * autre)
                        or (note >= NOTE_MIN_NETTE_M and note >= RAPPORT_NET * autre))}
