"""Repérer les meubles sur les photos du client, sans aide (09/11/2026, NT : « il faut le plus de possibilités possible »).

Pourquoi : jusqu'ici, Claude relevait les meubles à la main (verites/app-001/meubles.json) ; Atelya doit le faire seul.

Méthode :
1. L'œil DINOv2 regarde la photo par carrés de 14 × 14 pixels (photo réduite à 672 × 448 : 48 × 32 carrés) et donne
   l'empreinte de chaque carré. Un petit classificateur appris (comme pour les sols) dit, pour chaque carré, quel GROUPE de
   meuble il voit (canapé, fauteuil, chaise, table, lit, rangement, tapis, lampe, plante, déco) ou « rien ».
   Il est appris sur les photos d'essai meublées rendues par Blender, dont on connaît, pixel par pixel, le meuble vu
   (moteur/blender/masques_meubles.py, mode « catégories »).
2. Chaque tache d'un même groupe sur la photo = un meuble. Son PIED est le bas de la tache : la caméra calée dit où ce point
   touche le sol (en mètres). Le meuble est un peu plus loin que son bord avant : on recule de la moitié de sa profondeur.
3. Le même meuble vu sur plusieurs photos est fusionné (même groupe, à moins de FUSION_M).
4. Orientation : un meuble collé à un mur lui tourne le dos ; sinon, il regarde le milieu de la pièce.
Ce n'est qu'une première version : la place est approchée (≈ 0,5 m), la taille est celle d'un meuble courant du groupe.
"""
from __future__ import annotations

import math

import cv2
import numpy as np
import torch

from moteur.meubles import NOMS_MEUBLES

TAILLE_ENTREE = (672, 448)  # largeur, hauteur données à l'œil (48 × 32 carrés de 14 px)
CARRE = 14
RIEN = "rien"
GROUPES = {
    "canape": ("canape",), "fauteuil": ("fauteuil",),
    "chaise": ("chaise", "tabouret_haut", "chaise_de_bureau"),
    "table": ("table", "table_basse", "table_d_appoint", "bureau"),
    "lit": ("lit", "lit_superpose"),
    "rangement": ("commode", "rangement", "etagere_cubes", "bibliotheque", "meuble_tv", "table_de_chevet", "banc", "placard",
                  "meuble_cuisine_bas", "colonne_cuisine", "ilot", "caisson", "muret"),
    "tapis": ("tapis",), "lampe": ("lampadaire", "lampe"), "plante": ("plante",),
}
CLASSES_MEUBLES = (RIEN, *GROUPES)
GROUPE_DE = {c: g for g, cs in GROUPES.items() for c in cs}
# un meuble courant de chaque groupe (largeur, profondeur, hauteur) et la catégorie qui le représente
TYPE_DE_GROUPE = {"canape": ("canape", (2.1, 0.9, 0.85)), "fauteuil": ("fauteuil", (0.75, 0.8, 0.85)),
                  "chaise": ("chaise", (0.5, 0.55, 0.85)), "table": ("table", (1.4, 0.8, 0.75)),
                  "lit": ("lit", (1.6, 2.05, 1.0)), "rangement": ("rangement", (1.2, 0.45, 0.9)),
                  "tapis": ("tapis", (1.8, 1.3, 0.02)), "lampe": ("lampadaire", (0.4, 0.4, 1.6)),
                  "plante": ("plante", (0.5, 0.5, 1.0))}
TACHE_MIN = {"tapis": 12, "chaise": 4, "lampe": 3}  # carrés minimum d'une tache pour compter comme un meuble
TACHE_MIN_DEFAUT = 16  # réglé sur le contrôle (fr-031, fr-038) le 09/11/2026 : moins de détections en trop
FUSION_M = {"chaise": 0.45, "fauteuil": 0.6}
FUSION_DEFAUT = 1.8  # réglé sur le contrôle : un grand meuble vu en morceaux ne compte qu une fois
CONTRE_MUR_M = 0.6


def groupe(categorie: str) -> str | None:
    return GROUPE_DE.get(categorie)


@torch.no_grad()
def empreintes_carres(oeil, photo_rgb: np.ndarray) -> np.ndarray:
    """(32, 48, d) : l'empreinte de chaque carré de la photo réduite à TAILLE_ENTREE."""
    from moteur.oeil_dinov2 import ECART, MOYENNE
    img = cv2.resize(photo_rgb, TAILLE_ENTREE, interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    appareil = next(oeil.parameters()).device
    x = torch.from_numpy((img - MOYENNE) / ECART).permute(2, 0, 1)[None].to(appareil)
    with torch.autocast(device_type=appareil.type, enabled=appareil.type == "cuda"):
        _, carres = oeil(x)
    h, w = TAILLE_ENTREE[1] // CARRE, TAILLE_ENTREE[0] // CARRE
    e = torch.nn.functional.normalize(carres.float()[0], dim=-1)
    return e.reshape(h, w, -1).cpu().numpy()


def etiquettes_carres(masque_categories: np.ndarray, categories=NOMS_MEUBLES, part_min: float = 0.5) -> np.ndarray:
    """(32, 48) : l'indice dans CLASSES_MEUBLES du groupe vu dans chaque carré (masque de catégories : 0 = rien, k = n° k de
    `categories`), ou -1 si le carré est trop mélangé (aucun groupe ni « rien » à plus de part_min)."""
    h, w = TAILLE_ENTREE[1] // CARRE, TAILLE_ENTREE[0] // CARRE
    m = cv2.resize(masque_categories, TAILLE_ENTREE, interpolation=cv2.INTER_NEAREST)
    sortie = np.full((h, w), -1, int)
    vers_classe = np.zeros(256, int)  # valeur du pixel → classe
    for k, c in enumerate(categories, start=1):
        g = groupe(c)
        vers_classe[k] = CLASSES_MEUBLES.index(g) if g else 0
    classes = vers_classe[m]
    for i in range(h):
        for j in range(w):
            bloc = classes[i * CARRE:(i + 1) * CARRE, j * CARRE:(j + 1) * CARRE].ravel()
            compte = np.bincount(bloc, minlength=len(CLASSES_MEUBLES))
            k = int(compte.argmax())
            if compte[k] >= part_min * bloc.size:
                sortie[i, j] = k
    return sortie


def taches(probabilites: np.ndarray, seuil: float = 0.5) -> list[dict]:
    """Les taches de chaque groupe sur une photo (probabilités (32, 48, classes)) : carrés, et le pied (le carré le plus bas de
    chaque colonne de la tache)."""
    classe = probabilites.argmax(-1)
    sure = probabilites.max(-1) >= seuil
    sortie = []
    for k, g in enumerate(CLASSES_MEUBLES):
        if g == RIEN:
            continue
        masque = ((classe == k) & sure).astype(np.uint8)
        n, etiq, stats, _ = cv2.connectedComponentsWithStats(masque, connectivity=8)
        for e in range(1, n):
            if stats[e, cv2.CC_STAT_AREA] < TACHE_MIN.get(g, TACHE_MIN_DEFAUT):
                continue
            lignes, colonnes = np.nonzero(etiq == e)
            pied = [(int(c), int(lignes[colonnes == c].max())) for c in np.unique(colonnes)]
            sortie.append({"groupe": g, "carres": int(len(lignes)), "pied": pied,
                           "confiance": float(probabilites[lignes, colonnes, k].mean())})
    return sortie


def vers_le_sol(u: float, v: float, cam) -> tuple[float, float] | None:
    """Le point du sol vu au pixel (u, v) de la photo d'origine (None si le rayon ne descend pas)."""
    from moteur.camera_photo import axes
    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    d = vue + (u - u0) / f * droite - (v - v0) / f * haut
    if d[2] >= -1e-6:
        return None
    t = -z / d[2]
    return (x + t * d[0], y + t * d[1])


def meubles_d_une_photo(probabilites: np.ndarray, cam, largeur: int, hauteur: int, piece: dict | None) -> list[dict]:
    """Meubles vus sur une photo : groupe, place au sol (m), largeur vue, confiance."""
    from moteur.sol_a_plat import dans_polygone
    fu, fv = largeur / (TAILLE_ENTREE[0] // CARRE), hauteur / (TAILLE_ENTREE[1] // CARRE)
    sortie = []
    for t in taches(probabilites):
        points = []
        for c, l in t["pied"]:
            p = vers_le_sol((c + 0.5) * fu, (l + 1.0) * fv, cam)  # bas du carré le plus bas
            if p is not None and math.dist(p, cam[:2]) < 12:
                points.append(p)
        if len(points) < 2:
            continue
        pts = np.array(points)
        if piece is not None:
            dedans = dans_polygone(pts[:, 0], pts[:, 1], piece["contour"])
            if dedans.sum() < 2:
                continue
            pts = pts[dedans]
        _, (l, p, h) = TYPE_DE_GROUPE[t["groupe"]]
        # le pied vu est le bord AVANT du meuble (côté appareil) : le milieu est une demi-profondeur plus loin
        avant = pts.mean(0)
        direction = avant - np.asarray(cam[:2], float)
        direction /= max(np.linalg.norm(direction), 1e-9)
        recul = 0.0 if t["groupe"] == "tapis" else p / 2
        centre = avant + direction * recul
        etendue = float(np.linalg.norm(pts.max(0) - pts.min(0)))
        sortie.append({"groupe": t["groupe"], "position": [float(centre[0]), float(centre[1])], "largeur_vue": etendue,
                       "confiance": t["confiance"], "poids": t["carres"]})
    return sortie


def fusionner(vus: list[dict]) -> list[dict]:
    """Le même meuble vu sur plusieurs photos ne compte qu'une fois : regroupement par groupe et distance (moyenne pondérée)."""
    restants = sorted(vus, key=lambda m: -m["poids"])
    sortie = []
    while restants:
        tete = restants.pop(0)
        seuil = FUSION_M.get(tete["groupe"], FUSION_DEFAUT)
        paquet = [tete] + [m for m in restants if m["groupe"] == tete["groupe"] and math.dist(m["position"], tete["position"]) < seuil]
        restants = [m for m in restants if m not in paquet]
        poids = np.array([m["poids"] * m["confiance"] for m in paquet])
        pos = (np.array([m["position"] for m in paquet]) * poids[:, None]).sum(0) / poids.sum()
        sortie.append({"groupe": tete["groupe"], "position": [round(float(pos[0]), 3), round(float(pos[1]), 3)],
                       "vues": len(paquet), "confiance": round(float(np.mean([m["confiance"] for m in paquet])), 3),
                       "largeur_vue": round(float(max(m["largeur_vue"] for m in paquet)), 2)})
    return sortie


AXE_TEMOINS = 2  # photos qui doivent voir nettement le sens d'un meuble pour qu'il choisisse son mur (axe_du_dos)


def axe_du_dos(meuble: dict) -> float | None:
    """La direction (degrés, modulo 180) de l'axe « dos → face » du meuble d'après la MESURE de son dessus sur les photos
    (moteur.meubles_photos.taille_mesuree) : un lit est plus long que large, son grand côté EST cet axe ; un canapé est plus
    large que profond, son grand côté lui est perpendiculaire. None sans mesure nette.
    DEUX TÉMOINS : le sens n'est cru que si au moins AXE_TEMOINS photos le voient nettement et qu'aucune ne dit l'autre sens.
    Une seule photo ne suffit pas (mesuré le 28/11/2026 : le lit d'une place de la chambre 1 d'app-002, vu par une seule photo
    à 3 m, est mesuré en travers de son vrai sens ; tourné d'après elle, il entrait dans le meuble télé, qui était retiré)."""
    if not (meuble.get("categorie") and meuble.get("emprises")):
        return None
    from moteur import meubles_photos
    mesuree = meubles_photos.taille_mesuree(meuble["categorie"], meuble["emprises"], meuble.get("forme"))
    if mesuree is None or mesuree.get("sens") is None:
        return None
    nets = [e["sens"] for e in meuble["emprises"] if e["distance"] <= meubles_photos.EMPRISE_LOIN_M
            and e["grand"] >= meubles_photos.SENS_NET * e["petit"]]
    d_accord = [s for s in nets if abs((s - mesuree["sens"] + 90.0) % 180.0 - 90.0) <= 45.0]
    if len(d_accord) < AXE_TEMOINS or len(d_accord) < len(nets):
        return None
    l, p, _ = meubles_photos.taille_courante(meuble["categorie"])
    return float(mesuree["sens"] if p > l else mesuree["sens"] + 90.0) % 180.0


def mur_du_dos(murs: list[tuple], meuble: dict) -> tuple | None:
    """Parmi `murs` = [(distance, pied sur le mur, normale vers le meuble)], celui où le meuble met son dos (sa tête de lit).
    Le plus proche — SAUF quand la mesure du meuble sur les photos dit dans quel sens il est posé (`axe_du_dos`) et que le mur
    le plus proche n'est pas dans ce sens alors qu'un mur qui l'est est presque aussi près : à moins de ce dont la place du
    meuble peut être fausse (moteur.meubles_photos.incertitude). (28/11/2026, chambre d'app-004 : le lit est à 1,15 m de deux
    murs ; une vue de plus l'a déplacé de 1 cm, « le mur le plus proche » a changé et le lit a tourné d'un quart de tour, tête
    vers la fenêtre, alors que cinq photos mesurent toutes son grand côté dans l'autre sens.)"""
    if not murs:
        return None
    proche = min(murs, key=lambda m: m[0])
    axe = axe_du_dos(meuble)
    if axe is None:
        return proche
    dans_l_axe = lambda m: abs((math.degrees(math.atan2(m[2][1], m[2][0])) - axe + 90.0) % 180.0 - 90.0) <= 45.0  # noqa: E731
    if dans_l_axe(proche):
        return proche
    from moteur.meubles_photos import incertitude
    marge = incertitude(meuble["distance_min"]) if meuble.get("distance_min") is not None else MARGE_COLLER_M
    bons = [m for m in murs if dans_l_axe(m) and m[0] <= proche[0] + marge]
    return min(bons, key=lambda m: m[0]) if bons else proche


def orienter(meuble: dict, piece: dict) -> float:
    """Face du meuble (degrés) : dos au mur le plus proche s'il en est à moins de CONTRE_MUR_M, sinon vers le milieu de la pièce.
    Un meuble que `coller_au_mur` a collé au mur désigné par son sens mesuré (`dos_au_mur`) lui tourne le dos."""
    if meuble.get("dos_au_mur"):
        return math.degrees(math.atan2(meuble["dos_au_mur"][1], meuble["dos_au_mur"][0]))
    c = np.asarray(piece["contour"], float)
    p = np.asarray(meuble["position"], float)
    meilleur, normale = math.inf, None
    for a, b in zip(c, np.roll(c, -1, axis=0)):
        ab = b - a
        t = float(np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1))
        q = a + t * ab
        d = float(np.linalg.norm(p - q))
        if d < meilleur and d > 1e-6:
            meilleur, normale = d, (p - q) / d
    pr = _profondeur(meuble)
    if normale is not None and meilleur < CONTRE_MUR_M + pr / 2:
        return math.degrees(math.atan2(normale[1], normale[0]))
    centre = c.mean(0) - p
    face = math.degrees(math.atan2(centre[1], centre[0]))
    if meuble.get("categorie") and (meuble["groupe"] in DROITS_DANS_LA_PIECE or meuble["categorie"] in DROITS_AUSSI):
        # une table, un tapis, un canapé au milieu de la pièce sont posés droits, le long des murs (pas « vers le centre »,
        # qui donnait une table tournée de 37°)
        cotes = np.roll(c, -1, axis=0) - c
        long = cotes[np.argmax(np.linalg.norm(cotes, axis=1))]
        axe = math.degrees(math.atan2(long[1], long[0]))
        face = axe + round((face - axe) / 90.0) * 90.0
    return face


LITERIE_PAR_DEFAUT = {"couette": [242, 241, 236], "oreillers": 2}
DROITS_DANS_LA_PIECE = ("table", "tapis", "canape", "lit")  # groupes posés le long des murs quand ils ne sont pas contre un mur
DECRITS = ("muret",)  # meubles sur mesure dont le dessin suit les mots de la lecture
DROITS_AUSSI = ("ilot", "muret")  # … et un îlot de cuisine (17/11/2026 : il sortait tourné de 16°, ses tabourets avec lui)


PIECES_PLACARD = ("placard", "rangement", "dressing")  # les pièces du plan qui SONT un placard, derrière leur porte
DEVANT_LE_PLACARD_M = 0.9  # un « placard » lu à moins de cela de la porte d'un placard du plan est ce placard-là


def devant_un_placard_du_plan(position, logement: dict) -> str | None:
    """La porte de placard du plan (son identifiant) devant laquelle tombe ce point, s'il y en a une (8/12/2026).
    Pourquoi : quand le plan dessine déjà le placard (une petite pièce derrière une porte, souvent large), la lecture de la
    photo voit ses portes et dit « placard » ; Atelya posait alors un MEUBLE placard devant le vrai, en plein passage
    (entrée d'app-002 : la vue depuis la porte d'entrée était bouchée)."""
    from moteur import realisateur as rz
    from moteur.cinema import navigation

    p = np.asarray(position, float)[:2]
    for o in logement.get("ouvertures", []):
        if o.get("type") != "porte":
            continue
        try:
            cotes, a, d, _, _ = navigation._cotes(logement, o)
        except (KeyError, StopIteration, ValueError):
            continue
        if not any(c is not None and rz._type(c) in PIECES_PLACARD for c in cotes):
            continue
        p0, p1 = a + d * float(o["position"]), a + d * (float(o["position"]) + float(o["largeur"]))
        s = float(np.clip((p - p0) @ (p1 - p0) / max(float((p1 - p0) @ (p1 - p0)), 1e-9), 0.0, 1.0))
        if float(np.linalg.norm(p - (p0 + s * (p1 - p0)))) <= DEVANT_LE_PLACARD_M:
            return o["id"]
    return None


PROFONDEUR_BATI_MIN_M = 0.35  # un placard bâti moins profond que cela n'existe pas : la règle ci-dessous ne s'applique plus
DEVANT_UNE_BAIE_M = 0.08  # ce qu'il laisse entre sa façade et l'embrasure de la baie voisine (la place d'un rideau serré)
BOUT_ET_MUR_VOISIN_M = 0.5  # du bout du placard à l'axe du mur voisin : au plus cela


def sans_couvrir_une_baie(position, face: float, dims, logement: dict) -> tuple[list, tuple]:
    """Un placard bâti ne passe pas devant une porte ni une fenêtre du mur VOISIN (8/12/2026). Quand il va jusqu'au coin et
    que la baie du mur d'à côté commence à moins de sa profondeur, il est moins profond (sa façade s'arrête 8 cm avant
    l'embrasure), dos toujours contre son mur. Pourquoi : dans la chambre d'app-001 le dressing, mis à 60 cm comme tous les
    placards, mordait de 6 cm sur la porte-fenêtre du mur voisin, et le contrôle des collisions retirait tous ses rideaux.
    S'il lui restait moins de 35 cm, rien ne change (le défaut reste visible au contrôle des collisions).
    Renvoie (position, dimensions)."""
    a = math.radians(float(face))
    f, t = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    p = np.asarray(position, float)[:2]
    large, profondeur, haut = (float(v) for v in dims)
    dos = p - f * profondeur / 2
    murs = {m["id"]: m for m in logement.get("murs", [])}
    limite = profondeur
    for o in logement.get("ouvertures", []):
        mur = murs.get(o.get("mur"))
        if mur is None:
            continue
        m0, m1 = np.asarray(mur["debut"], float), np.asarray(mur["fin"], float)
        longueur = float(np.linalg.norm(m1 - m0))
        if longueur < 1e-6:
            continue
        d = (m1 - m0) / longueur
        if abs(float(d @ f)) < 0.8:
            continue  # un mur parallèle au placard : le sien (moteur.photos_lues.contre_le_mur s'en occupe) ou celui d'en face
        p0, p1 = m0 + d * float(o["position"]), m0 + d * (float(o["position"]) + float(o["largeur"]))
        if abs(abs(float(((p0 + p1) / 2 - p) @ t)) - large / 2) > BOUT_ET_MUR_VOISIN_M:
            continue  # ce mur ne touche pas un bout du placard
        d0, d1 = sorted((float((p0 - dos) @ f), float((p1 - dos) @ f)))  # la baie, comptée depuis le dos du placard
        if d1 <= 0.0 or d0 - DEVANT_UNE_BAIE_M >= profondeur:
            continue
        limite = min(limite, d0 - DEVANT_UNE_BAIE_M)
    if limite >= profondeur or limite < PROFONDEUR_BATI_MIN_M:
        return list(position), tuple(dims)
    nouvelle = math.floor(limite * 100) / 100
    centre = dos + f * nouvelle / 2
    return [round(float(centre[0]), 3), round(float(centre[1]), 3)], (dims[0], nouvelle, dims[2])


def vers_meubles_du_logement(trouves: list[dict], logement: dict) -> list[dict]:
    """Meubles trouvés → champ « meubles » du logement (statut « estime », source « repérage photos »)."""
    from moteur.sol_a_plat import piece_de
    sortie = []
    for k, m in enumerate(trouves, start=1):
        piece = piece_de(m["position"], logement["pieces"])
        if piece is None:
            continue
        if m.get("categorie") == "placard" and devant_un_placard_du_plan(m["position"], logement) is not None:
            continue  # ce que la photo montre EST le placard du plan (ses portes) : pas de meuble en double devant lui
        categorie, dims = TYPE_DE_GROUPE[m["groupe"]]
        face = round(orienter(m, piece), 1)
        teinte, bati, position = None, False, m["position"]
        if m.get("categorie"):  # repérage précis (16/11/2026) : la sorte, la taille et la couleur vues sur les photos
            from moteur import meubles_photos
            categorie = m["categorie"]
            dims = meubles_photos.selon_la_forme(categorie, meubles_photos.dimensions(categorie, face, m["position"], m.get("mesures", [])),
                                                 m.get("forme"))
            teinte = meubles_photos.couleur(m.get("mesures", []))
            mesuree = meubles_photos.taille_mesuree(categorie, m["emprises"], m.get("forme")) if m.get("emprises") else None
            if mesuree is not None:  # meuble libre mesuré dans le relief des photos (17/11/2026, étape 3) : sa vraie taille
                dims, face = selon_la_mesure(categorie, dims, face, mesuree)
                if categorie in meubles_photos.VOLUMES:
                    dims, face = volume_bati(dims, face, mesuree, float(logement.get("hauteur_sous_plafond", 2.5)), categorie)
            if m.get("largeur_mur"):  # meuble adossé mesuré sur son mur (17/11/2026) : sa vraie largeur, dos à ce mur
                dims = (round(float(m["largeur_mur"]), 2), dims[1], dims[2])
                face = round(math.degrees(math.atan2(m["normale"][1], m["normale"][0])), 1)
                if categorie == "bibliotheque" and dims[0] > MEUBLE_MURAL_M:
                    # une « bibliothèque » de plus de 2 m de large est un meuble mural (cases et portes sur tout un mur) : aucun
                    # modèle du catalogue n'a cette taille (il sortait une petite étagère échelle) ; il est bâti sur mesure
                    categorie, dims = "placard", (dims[0], PROFONDEUR_MURAL_M, max(dims[2], HAUTEUR_MURAL_M))
            if meubles_photos.placard_bati(categorie, m.get("phrases")):  # (8/12/2026) bâti : jusqu'au plafond, et dans la base
                dims = (dims[0], dims[1], round(float(logement.get("hauteur_sous_plafond", 2.5)), 2))
                bati = True
                position, dims = sans_couvrir_une_baie(position, face, dims, logement)
                # (12/12/2026) la couleur DITE d'un placard bâti fait foi (« taupe », « portes blanches ») : sa façade, grande
                # et plate, moitié au soleil moitié à l'ombre, se mesurait gris clair quelle que soit sa couleur
                from moteur.equipements import couleur_dite
                dite = couleur_dite(" ; ".join(str(d) for d in m.get("phrases") or []))
                if dite is not None:
                    teinte = [int(v) for v in dite]
        meuble = {"id": f"reperage_{k}", "categorie": categorie, "piece": piece["id"], "position": position,
                  "face": face, "dimensions": list(dims), "statut": "estime",
                  "source": f"repérage photos ({m['vues']} photo(s))", "confiance": min(1.0, m["confiance"])}
        if teinte is not None and categorie != "lit":
            meuble["couleur"] = teinte
        if bati:
            meuble["bati"] = True
        if categorie in DECRITS or bati:  # (2/12/2026) ce que la lecture a dit (« blanc, tablette bois ») guide le dessin sur
            # mesure ; (12/12/2026) de même pour un placard bâti (« portes moulurées, deux rangs, boutons »)
            dits = [d for d in m.get("phrases", []) if d and d != categorie]
            if dits:
                meuble["description"] = dits[0]
        if categorie == "lit":  # linge par défaut (le plus courant sur les photos d'annonce), modifiable à l'écran de vérification
            meuble["literie"] = dict(LITERIE_PAR_DEFAUT)
        sortie.append(meuble)
    return sortie


def volume_bati(dims, face: float, mesuree: dict, hsp: float, categorie: str = "caisson") -> tuple[tuple, float]:
    """Un VOLUME BÂTI (caisson, cloison-meuble) mesuré sur ses faces (30/11/2026) : sa hauteur est celle du haut de ses faces,
    et il monte jusqu'au plafond dès qu'elle en est à moins de TOUTE_HAUTEUR_M ; il est posé le long de son grand côté mesuré
    (sa face tournée du côté le plus proche de l'orientation déjà choisie)."""
    from moteur import meubles_photos

    l, p, h = dims
    if mesuree.get("haut") and categorie == "muret":
        # un MURET (2/12/2026) : sa hauteur mesurée, jamais jusqu'au plafond
        h = min(max(mesuree["haut"], 0.6), meubles_photos.MURET_HAUT_MAX_M)
    elif mesuree.get("haut"):
        h = hsp if mesuree["haut"] >= hsp - meubles_photos.TOUTE_HAUTEUR_M else min(max(mesuree["haut"], 0.8), hsp)
    if mesuree.get("sens") is not None:
        choix = [mesuree["sens"] + 90.0, mesuree["sens"] - 90.0]
        face = min(choix, key=lambda f: abs((f - face + 180.0) % 360.0 - 180.0))
        face = round((face + 180.0) % 360.0 - 180.0, 1)
    return (l, p, round(float(h), 2)), face


def selon_la_mesure(categorie: str, dims, face: float, mesuree: dict) -> tuple[tuple, float]:
    """La taille et l'orientation d'un meuble libre d'après la mesure de son dessus (moteur.meubles_photos.taille_mesuree).
    Le grand côté mesuré devient la largeur du meuble (sa longueur pour un lit, plus long que large). Une TABLE que la mesure
    voit nettement dans l'autre sens que l'orientation choisie est tournée d'un quart de tour (ses deux bouts se valent).
    Un canapé ou un lit garde son orientation : la mesure dit le sens de son grand côté, pas de quel côté est son dos — tourné
    au jugé vers le mur le plus proche, le lit d'app-002 (tête contre un panneau au milieu de la chambre) se retrouvait dans le
    meuble télé, qui était retiré."""
    l, p, h = dims
    en_long = p > l  # un lit : son grand côté est sa profondeur, le long de sa face
    dims = (mesuree["petit"], mesuree["grand"], h) if en_long else (mesuree["grand"], mesuree["petit"], h)
    if mesuree.get("sens") is None or GROUPE_DE.get(categorie) in CONTRE_LE_MUR:
        return dims, face
    grand_cote = face if en_long else face + 90.0  # la direction du grand côté avec l'orientation choisie
    if abs((grand_cote - mesuree["sens"] + 90.0) % 180.0 - 90.0) <= 45.0:
        return dims, face
    base = mesuree["sens"] if en_long else mesuree["sens"] - 90.0
    return dims, round((base + 180.0) % 360.0 - 180.0, 1)


def vu_sur_une_photo(m: dict, cameras: list, logement: dict, largeur: int = 1206, hauteur: int = 804) -> bool:
    """Le milieu du meuble (à mi-hauteur) est-il dans le cadre d'une photo prise dans SA pièce, entre 0,5 et 12 m ? Sert à ne
    pas reprocher à Atelya un meuble qu'aucune photo ne montre."""
    from moteur.camera_photo import projeter
    from moteur.sol_a_plat import piece_de, piece_de_l_appareil
    piece = piece_de(m["position"], logement["pieces"])
    point = (m["position"][0], m["position"][1], m.get("altitude", 0) + m["dimensions"][2] / 2)
    for cam in cameras:
        p_cam, _ = piece_de_l_appareil(cam, logement["pieces"])
        if piece is None or p_cam is None or p_cam["id"] != piece["id"]:
            continue
        u, v, d = projeter(point, cam)
        if 0.5 < d < 12 and 0 <= u < largeur and 0 <= v < hauteur:
            return True
    return False


def noter_meubles(trouves: list[dict], verite: list[dict], distance_max: float = 0.8, cameras=None, logement=None) -> dict:
    """Comparaison avec les meubles relevés à la main (même groupe, à moins de distance_max) : retrouvés, en trop, écart de place.
    Avec les caméras et le logement, seuls les meubles vus sur au moins une photo sont à trouver."""
    a_trouver = [m for m in verite if groupe(m["categorie"]) and m.get("altitude", 0) < 0.3]
    if cameras is not None and logement is not None:
        a_trouver = [m for m in a_trouver if vu_sur_une_photo(m, cameras, logement)]
    libres = list(range(len(trouves)))
    ecarts, par_groupe = [], {}
    for m in a_trouver:
        g = groupe(m["categorie"])
        candidats = [(math.dist(trouves[i]["position"], m["position"]), i) for i in libres if trouves[i]["groupe"] == g]
        candidats = [c for c in candidats if c[0] <= distance_max]
        n = par_groupe.setdefault(g, [0, 0])
        n[1] += 1
        if candidats:
            d, i = min(candidats)
            libres.remove(i)
            ecarts.append(d)
            n[0] += 1
    return {"retrouves": f"{len(ecarts)}/{len(a_trouver)}", "en_trop": len(libres), "ecart_moyen_m": round(float(np.mean(ecarts)), 2)
            if ecarts else None, "par_groupe": {g: f"{a}/{b}" for g, (a, b) in sorted(par_groupe.items())}}


# ---------------------------------------------------------------- repérage par OWLv2 (10/11/2026)
# Repérage par OWLv2 (10/11/2026, NT : « prends ce qu'il y a de mieux ») : note minimale par groupe, réglée sur les tirages
# d'ENTRAÎNEMENT (meilleur F1, outils/habillage/reperer_meubles_owl.py), notée sur le CONTRÔLE fr-031/fr-038 :
# anciens tirages 45/84 retrouvés, 33 en trop (DINOv2 : 44/84, 44) ; tirages à vrais lits 56/99, 26 en trop (DINOv2 : 36/99,
# 57) ; lits 8/11 (2/11), tables 13/23 (8/23). Remplace le repérage DINOv2 (meubles-vits14-v1.pt, gardé pour comparaison).
SEUILS_OWL = {"canape": 0.5, "fauteuil": 0.5, "chaise": 0.3, "table": 0.3, "lit": 0.4, "rangement": 0.25, "tapis": 0.5,
              "lampe": 0.25, "plante": 0.5}  # plante : jamais retrouvée à l'entraînement (0/44) → seuil haut, presque éteinte
SEUIL_OWL_DEFAUT = 0.25
POIDS_COUPE = 0.1  # poids dans la fusion d'un meuble coupé par le bas de la photo


def meubles_owl_d_une_photo(objets: list[dict], groupe_de: dict, cam, largeur: int, hauteur: int, piece: dict | None,
                            seuils: dict | None = None, seuil_defaut: float = SEUIL_OWL_DEFAUT, rgb: np.ndarray | None = None,
                            photo: int | None = None, precis: bool = False) -> list[dict]:
    """Meubles vus sur une photo d'après les rectangles d'OWLv2 (moteur/owlv2.py, objets()) : le BAS du rectangle est le pied
    du meuble (son bord avant, côté appareil) ; la caméra calée le reporte au sol ; le milieu est une demi-profondeur plus loin.
    Un tapis est à plat : son milieu est entre le haut et le bas du rectangle reportés au sol. Rend groupe, place, largeur vue."""
    from moteur.sol_a_plat import dans_polygone
    seuils = SEUILS_OWL if seuils is None else seuils
    sortie = []
    if precis:
        # un seul rectangle par meuble (16/11/2026) : deux phrases pour le même meuble, un tiroir et son armoire ne font qu'un ;
        # deux objets du même groupe qui restent sur cette photo sont deux meubles différents (jamais fondus ensuite)
        from moteur import meubles_photos
        from moteur.owlv2 import objets_distincts
        objets = [{"nom": o["phrase"], "note": o["note"], "boite": o["boite"]}
                  for o in objets_distincts(objets, {n: g for n, g in groupe_de.items() if g in TYPE_DE_GROUPE}, seuils, seuil_defaut)]
    for o in objets:
        g = groupe_de.get(o["nom"])
        if g not in TYPE_DE_GROUPE or o["note"] < seuils.get(g, seuil_defaut):
            continue
        categorie = meubles_photos.CATEGORIE_DE.get(o["nom"]) if precis else None
        vu = vu_au_sol(g, categorie, o["boite"], o["note"], cam, largeur, hauteur, piece)
        if vu is None:
            continue
        if precis:
            vu.update(categorie=categorie, photo=photo, phrase=o["nom"],
                      mesure={**meubles_photos.mesurer(o["boite"], cam, largeur, hauteur, rgb), "appareil": [float(c) for c in cam[:3]]})
        sortie.append(vu)
    return sortie


def vu_au_sol(g: str, categorie: str | None, boite, note: float, cam, largeur: int, hauteur: int, piece: dict | None) -> dict | None:
    """Un meuble posé au sol, d'après son rectangle sur UNE photo placée : le bas du rectangle est son pied (reporté au sol par la
    caméra), son milieu est une demi-profondeur plus loin (un tapis, à plat : entre le haut et le bas du rectangle). Rend groupe,
    place, largeur vue, confiance, poids ; None si le pied tombe hors du sol, à plus de 12 m, ou hors de la pièce de l'appareil."""
    from moteur.sol_a_plat import dans_polygone
    x0, y0, x1, y1 = boite
    um = (x0 + x1) / 2
    bas = min(y1, hauteur - 1)
    pied = vers_le_sol(um, bas, cam)
    gauche, droite = vers_le_sol(x0, bas, cam), vers_le_sol(x1, bas, cam)
    if pied is None or math.dist(pied, cam[:2]) > 12:
        return None
    _, (l, p, h) = TYPE_DE_GROUPE[g]
    if categorie:
        from moteur import meubles_photos
        p = meubles_photos.taille_courante(categorie)[1]
    if g == "tapis":
        haut = vers_le_sol(um, max(y0, 0), cam)
        centre = np.asarray(pied) if haut is None or math.dist(haut, cam[:2]) > 12 else (np.asarray(pied) + np.asarray(haut)) / 2
    else:
        direction = np.asarray(pied, float) - np.asarray(cam[:2], float)
        direction /= max(np.linalg.norm(direction), 1e-9)
        centre = np.asarray(pied, float) + direction * p / 2
    if piece is not None and not dans_polygone(np.array([centre[0]]), np.array([centre[1]]), piece["contour"])[0]:
        return None
    etendue = math.dist(gauche, droite) if gauche is not None and droite is not None else 0.0
    poids = float((x1 - x0) * (y1 - y0) / (largeur * hauteur) * 100)
    if y1 >= hauteur - 3 and g != "tapis":
        poids *= POIDS_COUPE  # coupé par le bas de la photo : son vrai pied est plus près, la place est peu sûre
    return {"groupe": g, "position": [float(centre[0]), float(centre[1])], "largeur_vue": etendue, "confiance": float(note), "poids": poids}


def _profondeur(m: dict) -> float:
    """La profondeur du meuble : celle de sa catégorie si elle est connue, sinon celle du meuble courant de son groupe."""
    if m.get("categorie"):
        from moteur.meubles_photos import taille_courante
        return taille_courante(m["categorie"])[1]
    return TYPE_DE_GROUPE[m["groupe"]][1][1]


CONTRE_LE_MUR = ("lit", "canape", "rangement")  # meubles presque toujours dos (tête) au mur
MEUBLE_MURAL_M, PROFONDEUR_MURAL_M, HAUTEUR_MURAL_M = 2.0, 0.45, 2.2  # un grand meuble mural lu « bibliothèque »
MARGE_COLLER_M = 0.2  # … ou, quand on connaît la distance de la vue la plus proche, son incertitude + 20 cm
COLLER_MAX_M = 1.0  # le mur le plus proche à au plus une demi-profondeur + 1 m : on y colle le meuble


def coller_au_mur(meuble: dict, piece: dict) -> dict:
    """Un lit (tête), un canapé, un rangement (dos) : collé au mur le plus proche s'il en est assez près — son milieu est mis à
    une demi-profondeur (+ 3 cm) de ce mur, sans bouger le long du mur. La place lue sur la photo est sûre en travers de la vue,
    peu sûre en profondeur : le mur la corrige."""
    if meuble["groupe"] not in CONTRE_LE_MUR or piece is None:
        return meuble
    c = np.asarray(piece["contour"], float)
    p = np.asarray(meuble["position"], float)
    pr = _profondeur(meuble)
    murs = []
    for a, b in zip(c, np.roll(c, -1, axis=0)):
        ab = b - a
        t = float(np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1))
        q = a + t * ab
        d = float(np.linalg.norm(p - q))
        if d > 1e-6 and 0.0 < t < 1.0:
            murs.append((d, q, (p - q) / d))
    choisi = mur_du_dos(murs, meuble)  # le plus proche, ou celui que le sens mesuré du meuble désigne
    meilleur, q_mur, normale = choisi if choisi else (math.inf, None, None)
    limite = COLLER_MAX_M
    if meuble.get("distance_min") is not None:
        # le mur corrige la profondeur dans la limite de ce dont la vue peut se tromper : une commode vue à 2 m (place sûre à
        # 50 cm) et mesurée à 90 cm d'un mur n'est pas contre ce mur (app-002 : elle est derrière la tête de lit, au milieu)
        from moteur.meubles_photos import incertitude
        limite = min(COLLER_MAX_M, incertitude(meuble["distance_min"]) + MARGE_COLLER_M)
    if q_mur is None or meilleur > pr / 2 + limite:
        return meuble
    nouveau = q_mur + normale * (pr / 2 + 0.03)
    colle = {**meuble, "position": [round(float(nouveau[0]), 3), round(float(nouveau[1]), 3)]}
    if choisi is not min(murs, key=lambda m: m[0]):  # le sens mesuré a choisi le mur : `orienter` lui tournera le dos
        colle["dos_au_mur"] = [round(float(normale[0]), 4), round(float(normale[1]), 4)]
    return colle


# Sortes plafonnées par pièce au nombre vu ensemble sur une même photo. Les TABLES en sont sorties le 16/11/2026 : depuis que deux
# objets distincts d'une même photo ne sont plus fondus (moteur/meubles_photos.fusionner), le plafond ne retirait plus des doublons
# mais de vraies tables quand aucune photo ne montre les deux à la fois (app-004 : la table ronde perdue au profit du meuble
# télé). Banc de fidélité des trois logements : 48,0 → 49,4 ; relevés à la main : app-001 24 → 23 retrouvés sur 34, en trop 12 → 15.
UNIQUES = ("canape", "lit", "fauteuil")
EN_GRAPPE = ("chaise",)  # sorte plafonnée par grappe de voisines (plusieurs tablées possibles dans une pièce)
LIEN_GRAPPE_M = 1.0  # deux chaises à moins de 1 m l'une de l'autre sont de la même grappe
PRES_GRAPPE_M = 0.8  # une chaise vue sur une photo compte pour la grappe si elle est à moins de 0,8 m d'une de ses chaises


def surete(m: dict) -> float:
    """Ce qui fait garder un meuble plutôt qu'un autre quand il y en a trop : les photos qui l'ont vu × leur confiance, et,
    quand on la connaît (moteur.meubles_photos.associer), divisé par l'incertitude de sa vue la plus proche — un fauteuil vu à
    2 m sur une photo passe avant un fauteuil deviné deux fois au bord du cadre (app-001 : le vrai était retiré)."""
    s = m["vues"] * m["confiance"]
    if m.get("distance_min") is not None:
        from moteur.meubles_photos import incertitude
        s /= incertitude(m["distance_min"])
    return s


def plafonner(trouves: list[dict], par_photo: list[list[dict]], logement: dict) -> list[dict]:
    """Moins de meubles EN TROP (NT, 15/11/2026, app-004 : 5 chaises posées pour 2 vraies, le meuble télé posé en « table ») :
    le même meuble vu de plusieurs endroits est posé plusieurs fois quand les photos sont placées à 40-50 cm près. Une photo,
    elle, ne se trompe pas sur le NOMBRE de meubles qu'elle montre ensemble. Donc :
    - tables, canapés, lits, fauteuils : dans une pièce, pas plus que le plus grand nombre vu sur UNE photo de cette pièce ;
    - chaises : par grappe de chaises voisines (une tablée), pas plus que le plus grand nombre vu sur une photo dans cette
      grappe (une grande pièce peut avoir deux tablées : le plafond par pièce en faisait perdre 4 vraies sur app-001) ;
    - rangements et le reste : pas de plafond (essayé : autant de vrais perdus que de faux retirés).
    Les plus sûrs sont gardés (photos qui l'ont vu × confiance). Mesuré avec le rangement (moteur.ranger_meubles), caméras
    relevées à la main : app-001 en trop 18 → 11 (retrouvés 25 → 23 sur 34), app-002 en trop 9 → 3 (retrouvés 22 → 21 sur 30)."""
    from moteur.sol_a_plat import piece_de
    piece_id = lambda m: (piece_de(m["position"], logement["pieces"]) or {}).get("id")
    plafond: dict[tuple, int] = {}
    for liste in par_photo:
        compte: dict[tuple, int] = {}
        for m in liste:
            k = (piece_id(m), m["groupe"])
            compte[k] = compte.get(k, 0) + 1
        for k, c in compte.items():
            plafond[k] = max(plafond.get(k, 0), c)
    tri = sorted(trouves, key=lambda m: -surete(m))
    gardes, pris = [], {}
    for m in tri:
        if m["groupe"] in UNIQUES:
            k = (piece_id(m), m["groupe"])
            if pris.get(k, 0) < max(plafond.get(k, 0), 1):
                pris[k] = pris.get(k, 0) + 1
                gardes.append(m)
        elif m["groupe"] not in EN_GRAPPE:
            gardes.append(m)
    for g in EN_GRAPPE:
        grappes: list[list[dict]] = []
        for m in (x for x in tri if x["groupe"] == g):
            liees = [gr for gr in grappes if any(math.dist(m["position"], x["position"]) < LIEN_GRAPPE_M for x in gr)]
            grappes = [gr for gr in grappes if not any(gr is l for l in liees)] + [[m] + [x for gr in liees for x in gr]]
        for gr in grappes:
            maxi = max((sum(1 for v in liste if v["groupe"] == g
                            and any(math.dist(v["position"], x["position"]) < PRES_GRAPPE_M for x in gr)) for liste in par_photo), default=0)
            gardes += sorted(gr, key=lambda m: -surete(m))[:max(maxi, 1)]
    return [m for m in trouves if any(m is x for x in gardes)]  # l'ordre d'origine est gardé


def reperer_owl(photos: list, logement: dict, objets_par_photo: list[list[dict]], groupe_de: dict,
                seuils: dict | None = None, coller: bool = True, plafond: bool = True, images: list | None = None,
                precis: bool = True) -> list[dict]:
    """photos : [(largeur, hauteur, caméra 8 nombres)] ; objets_par_photo : rectangles d'OWLv2 de chaque photo → meubles
    trouvés (fusionnés entre photos ET entre phrases : « a bed » et « a bed with a duvet » sur le même lit ne font qu'un)."""
    from moteur.sol_a_plat import piece_de_l_appareil
    vus, par_photo = [], []
    for k, ((largeur, hauteur, cam), objets) in enumerate(zip(photos, objets_par_photo)):
        piece, _ = piece_de_l_appareil(cam, logement["pieces"])
        de_la_photo = meubles_owl_d_une_photo(objets, groupe_de, cam, largeur, hauteur, piece, seuils,
                                              rgb=images[k] if images else None, photo=k, precis=precis)
        vus += de_la_photo
        # les meubles distincts que CETTE photo montre ensemble (repérage précis : déjà un rectangle par meuble)
        par_photo.append(de_la_photo if precis else fusionner(de_la_photo))
    if precis:
        from moteur import meubles_photos
        trouves = meubles_photos.fusionner(vus)
    else:
        trouves = fusionner(vus)
    if coller:
        from moteur.sol_a_plat import piece_de
        trouves = [coller_au_mur(m, piece_de(m["position"], logement["pieces"])) for m in trouves]
    if plafond:
        trouves = plafonner(trouves, par_photo, logement)
    return trouves


def reperer_depuis_releve(releve: dict, logement: dict, racine, owl=None, journal=lambda *_: None, precis: bool = True) -> list[dict]:
    """Photos calées du client (cameras-photos.json) → meubles trouvés par OWLv2 (groupe, place, vues, confiance). Pour les
    poser dans le logement : vers_meubles_du_logement()."""
    from pathlib import Path

    from moteur.camera_photo import camera_depuis_dict
    from moteur.images import lire_image
    from moteur.owlv2 import charger as charger_owl, objets
    from moteur.pas_du_sol import NOMS, REQUETES
    owl = owl or charger_owl()
    requetes = owl.textes(NOMS)
    groupe_de = {n: g for n, g in REQUETES.items() if g in TYPE_DE_GROUPE}
    dossier = Path(racine) / releve["photos"]
    modele = releve.get("fichier", "{nom}.png")
    photos, objs, images = [], [], []
    for nom, d in releve["cameras"].items():
        img = lire_image(dossier / modele.format(nom=nom))
        if img is None:
            raise FileNotFoundError(dossier / modele.format(nom=nom))
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        o = objets(owl.detecter(rgb, requetes), NOMS, seuil=0.1)
        photos.append((rgb.shape[1], rgb.shape[0], camera_depuis_dict(d["camera"])))
        objs.append(o)
        images.append(rgb)
        journal(f"  {nom} : {sum(1 for x in o if x['nom'] in groupe_de and x['note'] >= SEUILS_OWL.get(groupe_de[x['nom']], 1))} meuble(s) vu(s)")
    return reperer_owl(photos, logement, objs, groupe_de, images=images, precis=precis)
