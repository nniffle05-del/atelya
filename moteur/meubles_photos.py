r"""MEUBLES PRÉCIS : la SORTE exacte, la TAILLE et la COULEUR de chaque meuble, tirées des photos (16/11/2026).

Pourquoi (NT, 16/11/2026 : « je veux qu'Atelya soit le plus performant possible », après le film d'app-004 où une table ronde de
90 cm était posée en table de 1,40 m, une armoire blanche de 2 m en buffet de bois de 90 cm, un canapé bleu en gris) : le
repérage (moteur/reperer_meubles.py) ne gardait de chaque meuble vu qu'un GROUPE (« rangement », « table ») et lui donnait la
taille d'un meuble courant, sans couleur. Or :
- le détecteur dit plus que le groupe : « a nightstand », « a wardrobe », « a tv stand », « a coffee table », « a desk »… ;
- (la taille, elle, ne se mesure pas bien sur le rectangle : voir `dimensions`) ;
- les pixels du rectangle donnent sa couleur ;
- et la maquette sait déjà choisir un modèle par sorte, taille et couleur (moteur/meubles.py : c'est ainsi qu'app-001 et
  app-002 ont été meublés à la main).
Banc de fidélité (outils/atelya/banc_fidelite.py), défaut trouvé au passage : deux meubles différents de la même photo (la
table ronde et le meuble télé, vus « table » tous les deux) étaient FONDUS en un seul meuble posé entre les deux (fusion à
1,8 m). Règle ajoutée : deux objets distincts d'une même photo ne sont jamais le même meuble.

Ce module ne pose rien lui-même : il prépare, pour moteur/reperer_meubles.py, ce que chaque photo voit (un objet par meuble,
avec ses mesures), la fusion entre photos, puis la sorte, la taille et la couleur de chaque meuble trouvé.
"""
from __future__ import annotations

import math
import os

import numpy as np

VERSION = "0.1.0"

# phrase du détecteur → catégorie de la maquette (moteur/meubles.py). Une phrase absente garde le meuble courant de son groupe.
CATEGORIE_DE = {
    "a bed": "lit", "a bed with a duvet": "lit", "a bunk bed": "lit_superpose", "a loft bed": "lit_superpose",
    "a sofa": "canape", "a couch": "canape", "an armchair": "fauteuil",
    "a chair": "chaise", "a stool": "chaise", "an office chair": "chaise_de_bureau",
    "a dining table": "table", "a table": "table", "a coffee table": "table_basse", "a desk": "bureau",
    "a side table": "table_d_appoint",
    "a chest of drawers": "commode", "a cabinet": "rangement", "a bookshelf": "bibliotheque", "a shelf": "rangement",
    "a tv stand": "meuble_tv", "a nightstand": "table_de_chevet", "a bench": "banc", "a wardrobe": "placard",
    "a sideboard": "rangement", "kitchen cabinets": "meuble_cuisine_bas",
    "a rug": "tapis", "a carpet": "tapis", "a floor lamp": "lampadaire", "a lamp": "lampadaire", "a potted plant": "plante",
}
# catégorie → taille courante (largeur, profondeur, hauteur), largeur possible (min, max), hauteur possible (min, max)
TAILLES = {
    "canape": ((2.0, 0.9, 0.85), (1.3, 3.2), (0.7, 1.0)),
    "fauteuil": ((0.8, 0.8, 0.85), (0.6, 1.1), (0.7, 1.1)),
    "chaise": ((0.5, 0.55, 0.85), (0.4, 0.6), (0.75, 1.0)),
    "chaise_de_bureau": ((0.6, 0.6, 1.0), (0.5, 0.7), (0.85, 1.2)),
    "table": ((1.4, 0.8, 0.75), (0.7, 2.6), (0.7, 0.8)),
    "table_basse": ((1.0, 0.6, 0.42), (0.5, 1.6), (0.3, 0.5)),
    "table_d_appoint": ((0.5, 0.5, 0.55), (0.35, 0.8), (0.4, 0.7)),
    "bureau": ((1.3, 0.65, 0.75), (0.8, 2.0), (0.7, 0.8)),
    "lit": ((1.6, 2.05, 1.0), (0.9, 2.0), (0.9, 1.1)),
    "lit_superpose": ((1.0, 2.0, 1.7), (0.9, 1.6), (1.4, 2.0)),
    "commode": ((0.9, 0.45, 0.85), (0.6, 1.6), (0.6, 1.3)),
    "rangement": ((1.2, 0.45, 0.9), (0.5, 2.4), (0.5, 2.3)),
    "bibliotheque": ((0.8, 0.3, 1.8), (0.5, 3.5), (1.0, 2.5)),
    "meuble_tv": ((1.4, 0.4, 0.5), (0.8, 2.4), (0.3, 0.7)),
    "table_de_chevet": ((0.45, 0.4, 0.55), (0.35, 0.65), (0.4, 0.7)),
    "banc": ((1.1, 0.4, 0.45), (0.7, 1.8), (0.35, 0.6)),
    "placard": ((1.5, 0.6, 2.2), (0.8, 3.5), (1.7, 2.6)),
    "meuble_cuisine_bas": ((1.8, 0.6, 0.9), (0.6, 4.0), (0.85, 0.95)),
    "tapis": ((1.8, 1.3, 0.02), (0.6, 3.5), (0.02, 0.02)),
    "lampadaire": ((0.4, 0.4, 1.6), (0.3, 0.6), (1.2, 1.9)),
    "plante": ((0.5, 0.5, 1.0), (0.3, 0.9), (0.4, 2.0)),
    # sortes que la phrase du détecteur ne donne jamais, mais qu'une LECTURE des photos nomme (moteur/photos_lues.py)
    "tabouret_haut": ((0.45, 0.45, 1.0), (0.35, 0.55), (0.9, 1.15)),
    "etagere_cubes": ((1.5, 0.4, 0.8), (0.4, 2.0), (0.4, 2.0)),
    "lampe": ((0.3, 0.3, 0.5), (0.2, 0.5), (0.3, 0.8)),
    "colonne_cuisine": ((0.6, 0.6, 2.2), (0.6, 2.4), (1.9, 2.5)),
    "meuble_cuisine_haut": ((1.8, 0.35, 0.7), (0.6, 4.0), (0.6, 0.9)),
    "ilot": ((2.0, 0.9, 0.9), (1.0, 3.0), (0.85, 1.1)),
    "caisson": ((1.2, 0.3, 1.2), (0.5, 3.0), (0.8, 2.6)),
    "muret": ((1.2, 0.12, 1.05), (0.4, 4.0), (0.6, 1.3)),
}
BORD_PX = 4  # un rectangle à moins de 4 px du bord de la photo est coupé par le cadre : il ne mesure rien de ce côté
FUSION_M = {"chaise": 0.45, "fauteuil": 0.6}  # distance en dessous de laquelle deux vues sont le même meuble (comme avant)
FUSION_DEFAUT = 1.8
# Fusion par SORTE exacte (photos lues : la même sorte revient d'une photo à l'autre) : les petits meubles qui vont par deux
# (chevets de part et d'autre d'un lit, lampes) ne se fondent qu'à moins de 90 cm ; le reste comme avant.
# Les GRANDS meubles adossés (un buffet de 2 m, un linéaire de cuisine, une armoire) : chaque photo en voit un bout différent, leurs
# vues s'étalent sur leur longueur ; elles se fondent jusqu'à 2,5 m (deux de la même photo restent toujours deux meubles).
FUSION_SORTE_M = {"chaise": 0.45, "tabouret_haut": 0.45, "chaise_de_bureau": 0.6, "fauteuil": 0.6, "table_de_chevet": 0.9,
                  "table_d_appoint": 0.9, "lampe": 0.9, "lampadaire": 0.9, "plante": 0.9,
                  "rangement": 2.5, "meuble_cuisine_bas": 2.5, "placard": 2.5, "canape": 2.5, "meuble_tv": 2.5, "ilot": 2.5}
# côté d'un meuble ROND de chaque sorte (une lecture des photos dit la forme : « table ronde »)
COTE_ROND = {"table": 1.0, "table_basse": 0.8, "table_d_appoint": 0.5, "tapis": 1.6}


def taille_courante(categorie: str) -> tuple[float, float, float]:
    return TAILLES.get(categorie, TAILLES["rangement"])[0]


def mesurer(boite, cam, largeur: int, hauteur: int, rgb: np.ndarray | None, masque: np.ndarray | None = None) -> dict:
    """Ce que le rectangle d'un meuble dit de lui sur UNE photo : son pied au sol, sa largeur vue (en travers du regard), la
    pente du regard vers son haut, sa couleur, et les côtés où le cadre de la photo le coupe.
    `masque` (la découpe du meuble, moteur/masques.py) : sa couleur est alors mesurée sur LUI SEUL, et non au cœur du
    rectangle (qui montre aussi le parquet, le mur, le meuble d'à côté)."""
    from moteur.camera_photo import axes
    from moteur.reperer_meubles import vers_le_sol

    x0, y0, x1, y1 = (float(v) for v in boite)
    um, bas = (x0 + x1) / 2, min(y1, hauteur - 1)
    pied = vers_le_sol(um, bas, cam)
    gauche, droite_ = vers_le_sol(x0, bas, cam), vers_le_sol(x1, bas, cam)
    cx, cy, cz, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    d = vue + (um - u0) / f * droite - (y0 - v0) / f * haut  # le rayon vers le milieu du haut du rectangle
    plat = float(np.hypot(d[0], d[1]))
    m = {"pied": pied, "largeur_vue": math.dist(gauche, droite_) if gauche is not None and droite_ is not None else None,
         "pente_du_haut": float(d[2] / plat) if plat > 1e-6 else None,
         "coupe_cotes": x0 <= BORD_PX or x1 >= largeur - BORD_PX, "coupe_haut": y0 <= BORD_PX, "coupe_bas": y1 >= hauteur - 3,
         "couleur": None}
    if pied is not None:
        fond = vers_le_sol(um, max(y0, 0.0), cam)  # un tapis est à plat : le haut de son rectangle touche aussi le sol
        m["profondeur_vue"] = math.dist(pied, fond) if fond is not None and math.dist(fond, cam[:2]) < 12 else None
    if rgb is not None:
        ix0, ix1 = int(x0 + 0.25 * (x1 - x0)), int(x0 + 0.75 * (x1 - x0))
        iy0, iy1 = int(y0 + 0.25 * (y1 - y0)), int(y0 + 0.75 * (y1 - y0))
        coeur = rgb[max(0, iy0):max(iy0 + 1, iy1), max(0, ix0):max(ix0 + 1, ix1)].reshape(-1, 3)
        if len(coeur):
            m["couleur"] = [int(v) for v in np.median(coeur, axis=0)]
        if masque is not None:
            from moteur import masques

            sur_lui = masques.couleur(rgb, masque)
            if sur_lui is not None:
                m["couleur_du_rectangle"], m["couleur"] = m["couleur"], sur_lui
    return m


def fusionner(vus: list[dict], par_sorte: bool = False) -> list[dict]:
    """Le même meuble vu sur plusieurs photos ne compte qu'une fois : vues du même GROUPE à moins de FUSION_M du meuble le
    plus net… SAUF deux objets distincts d'une MÊME photo, qui restent deux meubles. La sorte du meuble est celle que ses vues
    donnent le plus souvent (pondérée par leur poids et leur note) ; sa place est la moyenne pondérée, comme avant.
    `par_sorte` (photos lues) : seules les vues de la même SORTE exacte se fondent (un bureau et une table voisins restent deux)."""
    restants = sorted(vus, key=lambda m: -m["poids"])
    sortie = []
    cle = "categorie" if par_sorte else "groupe"
    while restants:
        tete = restants.pop(0)
        seuil = FUSION_M.get(tete["groupe"], FUSION_DEFAUT)
        if par_sorte:
            seuil = FUSION_SORTE_M.get(tete["categorie"], seuil)
        paquet, photos = [tete], {tete.get("photo")}
        for m in sorted(restants, key=lambda m: math.dist(m["position"], tete["position"])):
            if m[cle] != tete[cle] or math.dist(m["position"], tete["position"]) >= seuil:
                continue
            if m.get("photo") is not None and m.get("photo") in photos:
                continue  # un autre objet de la même photo : un autre meuble
            paquet.append(m)
            photos.add(m.get("photo"))
        restants = [m for m in restants if not any(m is p for p in paquet)]
        poids = np.array([m["poids"] * m["confiance"] for m in paquet])
        pos = (np.array([m["position"] for m in paquet]) * poids[:, None]).sum(0) / poids.sum()
        voix: dict[str, float] = {}
        for m, w in zip(paquet, poids):
            if m.get("categorie"):
                voix[m["categorie"]] = voix.get(m["categorie"], 0.0) + float(w)
        fusionne = {"groupe": tete["groupe"], "categorie": max(voix, key=voix.get) if voix else None,
                    "position": [round(float(pos[0]), 3), round(float(pos[1]), 3)], "vues": len(paquet),
                    "confiance": round(float(np.mean([m["confiance"] for m in paquet])), 3),
                    "largeur_vue": round(float(max(m["largeur_vue"] for m in paquet)), 2),
                    "mesures": [m["mesure"] for m in paquet if m.get("mesure")],
                    "membres": [{"photo": m.get("photo"), "numero": m.get("numero"), "position": m["position"], "distance": m.get("distance"),
                                 "categorie": m.get("categorie"), "approche": m.get("approche", False)} for m in paquet]}
        formes: dict[str, float] = {}
        for m, w in zip(paquet, poids):
            if m.get("forme"):
                formes[m["forme"]] = formes.get(m["forme"], 0.0) + float(w)
        if formes:
            fusionne["forme"] = max(formes, key=formes.get)
        sortie.append(fusionne)
    return sortie


# ---------------------------------------------------------------- le MÊME meuble d'une photo à l'autre (16/11/2026)
# La place d'un meuble posé par son pied est sûre EN TRAVERS du regard (la direction du rectangle, à 3-4° près) et de moins en
# moins sûre LE LONG du regard à mesure qu'il est loin : l'appareil est à ~1,2 m du sol, un degré d'erreur sur son inclinaison
# déplace le pied de d²/70 m (6 cm à 2 m, 0,35 m à 5 m, 1,4 m à 10 m). Vu sur app-001 et app-002 (pc/verification/
# trace_pose.py) : les vues à moins de 3 m tombent à moins de 50 cm de leur meuble ; à 5-7 m, à 1 - 2 m. Les « meubles en trop »
# de la pose d'après la lecture étaient d'abord cela : la table, les chaises et le buffet du coin repas vus du salon et posés une
# seconde fois, 1,5 m plus près.
LE_LONG_DU_REGARD = 0.04  # × distance² (m) : ce dont une vue peut se tromper le long du regard
EN_TRAVERS = 0.06  # × distance (m) : ce dont elle peut se tromper en travers (3,5°)
INCERTITUDE_PRES_M = 0.3  # la place de l'appareil lui-même
APPROCHE = 1.5  # un rectangle approché (dessiné par la lecture, pas par le détecteur) compte comme vu 1,5 fois plus loin
LOIN_COUPE_M = 4.0  # rang d'une vue coupée par le bas de la photo dans l'ordre des vues (comme une vue à 4 m)
PETIT_M = 0.45  # la limite d'un petit meuble vu de près ; un GRAND meuble garde la sienne (ses vues s'étalent sur sa longueur)
# ESSAYÉ ET ÉCARTÉ le 30/11/2026 (éteint ; ATELYA_PLACE_SANS_VUES_COUPEES=1 pour le rejouer) : « la place d'un meuble ne suit pas ses vues
# coupées par le bas de la photo, s'il en a d'entières ». Banc officiel : retrouvés 62 → 60 sur 74 (app-002 25 → 23), app-004 perd
# un chevet et sa lampe : une vue coupée mais PROCHE place souvent mieux un lit ou un buffet qu'une vue entière lointaine.
PLACE_SANS_VUES_COUPEES = os.environ.get("ATELYA_PLACE_SANS_VUES_COUPEES", "0") == "1"
COUPE_M = 1.0  # un meuble coupé par le bas de la photo : son pied est hors du cadre, sa place peut être fausse d'un mètre de plus


def incertitude(distance: float) -> float:
    """De combien la place d'un meuble vu à cette distance peut être fausse (m), le long du regard."""
    return INCERTITUDE_PRES_M + LE_LONG_DU_REGARD * distance * distance


def eloignement(v: dict) -> float:
    """La distance de la vue à son appareil, allongée si son rectangle n'est qu'approché ; une vue coupée par le bas de la
    photo (pied hors du cadre) compte comme une vue lointaine : elle passe après les vues entières."""
    d = float(v.get("distance") or 0.0) * (APPROCHE if v.get("approche") else 1.0)
    return max(d, LOIN_COUPE_M) if v.get("coupe") else d


def ecart_au_regard(v: dict, place) -> tuple[float, float]:
    """L'écart entre la place mesurée par la vue `v` et `place`, décomposé le long du regard de la vue et en travers (m)."""
    o, p = np.asarray(v["appareil"][:2], float), np.asarray(v["position"], float)
    u = (p - o) / max(float(np.linalg.norm(p - o)), 1e-9)
    e = np.asarray(place, float) - p
    return abs(float(e @ u)), abs(float(e[0] * u[1] - e[1] * u[0]))


def meme_meuble(v: dict, place, seuil: float, large: float = 1.0) -> float | None:
    """La vue `v` peut-elle être le meuble posé en `place` ? Rend un coût (0 = au même endroit, 1 = à la limite) ou None.
    `seuil` : la distance sous laquelle deux vues PROCHES de cette sorte sont le même meuble ; la limite s'allonge le long du
    regard (d²) et un peu en travers (d) avec l'éloignement de la vue."""
    d = eloignement(v)
    le_long, en_travers = ecart_au_regard(v, place)
    coupe = COUPE_M if v.get("coupe") else 0.0
    # `large` élargit ce qui vient de l'incertitude de la vue, pas la limite propre à la sorte (deux armoires à 3 m restent deux)
    a = le_long / max(seuil, large * (PETIT_M + LE_LONG_DU_REGARD * d * d + coupe))
    b = en_travers / max(seuil, large * (PETIT_M + EN_TRAVERS * d + coupe))
    cout = float(math.hypot(a, b))  # une ellipse allongée le long du regard ; pour une vue proche : le cercle de rayon `seuil` d'avant
    return cout if cout < 1.0 else None


def seuil_de(v: dict, par_sorte: bool = True) -> float:
    """La distance sous laquelle deux vues proches de cette sorte (ou de ce groupe) sont le même meuble."""
    seuil = FUSION_M.get(v["groupe"], FUSION_DEFAUT)
    return FUSION_SORTE_M.get(v.get("categorie"), seuil) if par_sorte else seuil


def _resume(paquet: list[dict]) -> dict:
    """Le meuble que ses vues décrivent : place = moyenne des vues, chacune pesée par sa sûreté (une vue à 2 m pèse quinze fois
    une vue à 6 m) ; sorte = celle de ses vues les plus sûres ; le reste comme `fusionner`."""
    poids = np.array([max(m["poids"], 1e-3) ** 0.5 * m["confiance"] / incertitude(eloignement(m)) ** 2 for m in paquet])
    # Une vue coupée par le bas de la photo n'a pas de pied : elle dit que le meuble EXISTE, pas où il est. Dès qu'une autre vue
    # le montre entier, elle ne pèse plus dans sa place (30/11/2026 : un canapé d'app-002 dont on ne voyait qu'un coin au
    # premier plan d'une photo de plus était tiré de 0,8 m hors de sa place).
    entieres = np.array([not m.get("coupe") for m in paquet])
    poids_place = poids * entieres if PLACE_SANS_VUES_COUPEES and entieres.any() else poids
    pos = (np.array([m["position"] for m in paquet]) * poids_place[:, None]).sum(0) / poids_place.sum()
    voix: dict[str, float] = {}
    formes: dict[str, float] = {}
    for m, w in zip(paquet, poids):
        if m.get("categorie"):
            voix[m["categorie"]] = voix.get(m["categorie"], 0.0) + float(w)
        if m.get("forme"):
            formes[m["forme"]] = formes.get(m["forme"], 0.0) + float(w)
    r = {"groupe": paquet[0]["groupe"], "categorie": max(voix, key=voix.get) if voix else None,
         "position": [round(float(pos[0]), 3), round(float(pos[1]), 3)], "vues": len(paquet),
         "confiance": round(float(np.mean([m["confiance"] for m in paquet])), 3),
         "largeur_vue": round(float(max(m["largeur_vue"] for m in paquet)), 2),
         "mesures": [m["mesure"] for m in paquet if m.get("mesure")],
         "phrases": [m["phrase"] for m in paquet if m.get("phrase")],  # ce que la lecture a dit de lui (2/12/2026)
         "distance_min": round(min(eloignement(m) for m in paquet), 2), "photos": sorted({m.get("photo") for m in paquet}),
         "membres": [{"photo": m.get("photo"), "numero": m.get("numero"), "position": m["position"], "distance": m.get("distance"),
                      "categorie": m.get("categorie"), "approche": m.get("approche", False), "largeur_mur": m.get("largeur_mur"),
                      "coupe_mur": m.get("coupe_mur"), "coupe": bool(m.get("coupe"))} for m in paquet], "_vues": paquet}
    if formes:
        r["forme"] = max(formes, key=formes.get)
    emprises = [m["emprise"] for m in paquet if m.get("emprise")]
    if emprises:  # les mesures de son dessus, vue par vue (moteur.photos_lues.emprise_d_un_meuble) : sa vraie taille (`taille_mesuree`)
        r["emprises"] = emprises
    # un meuble ADOSSÉ mesuré sur son mur (moteur.photos_lues.contre_le_mur) : sa largeur est celle de sa vue ENTIÈRE la plus
    # proche ; si toutes ses vues sont coupées par le cadre, la plus grande (chacune est un minimum) ; sa place est alors celle
    # de cette vue (le milieu de ce qu'elle voit), et non la moyenne de vues qui en voient des morceaux différents
    sur_mur = [m for m in paquet if m.get("largeur_mur")]
    # une vue dont la lecture de la photo a dit les bouts (« jusqu'au coin », « touche tel meuble » : moteur.lecture_photos) fait
    # foi sur les vues qui n'en montrent qu'un morceau (essai du 17/11/2026)
    lues = [m for m in sur_mur if m.get("mur_lu") and not m.get("coupe_mur")]
    if lues:
        choisie = min(lues, key=eloignement)
        r.update(largeur_mur=round(float(choisie["largeur_mur"]), 2), normale=choisie["normale"], mur_entier=True, mur_lu=True,
                 position=[round(float(choisie["position"][0]), 3), round(float(choisie["position"][1]), 3)])
    elif sur_mur and len(sur_mur) * 2 >= len(paquet):
        entieres = [m for m in sur_mur if not m.get("coupe_mur") and not m.get("coupe")]
        # la vue ENTIÈRE la plus proche ; à défaut la vue la plus proche, coupée par le cadre : ce qu'elle voit est un minimum,
        # le meuble a au moins la largeur courante de sa sorte. (Essayés et retirés, mesurés : « caché par un meuble de devant =
        # vue partielle » — les rectangles se recouvrent trop souvent sans rien cacher ; la plus grande des vues partielles —
        # une vue lointaine gonflait un buffet de 1,20 m à 2,10 m.)
        choisie = min(entieres or sur_mur, key=eloignement)
        large = float(choisie["largeur_mur"])
        # entre plusieurs vues entières PROCHES, la plus large : un meuble de devant cache souvent un bout (l'étagère derrière
        # l'îlot : 0,40 m d'un côté, 1,41 m de l'autre, vraie largeur 1,47 m) ; une vue ne montre jamais plus que le meuble
        pres = [m for m in entieres if eloignement(m) <= VUE_PROCHE_M]
        if len(pres) > 1:
            large = max(float(m["largeur_mur"]) for m in pres)
        if not entieres:
            large = max(large, taille_courante(r["categorie"] or "rangement")[0])
        r.update(largeur_mur=round(large, 2), normale=choisie["normale"], mur_entier=bool(entieres),
                 position=[round(float(choisie["position"][0]), 3), round(float(choisie["position"][1]), 3)])
    return r


CLARTE_AUTRE_MEUBLE = float(os.environ.get("ATELYA_CLARTE_AUTRE_MEUBLE", "70"))  # sur 255 : au-delà de cet écart de clarté, deux vues ne montrent pas le même meuble (0 = règle éteinte)


def clarte(v: dict) -> float | None:
    """La clarté (0 noir … 255 blanc) du cœur du rectangle d'une vue, si sa couleur a été mesurée."""
    c = (v.get("mesure") or {}).get("couleur") or v.get("couleur")
    return None if not c else 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def associer(vus: list[dict], par_sorte: bool = True) -> list[dict]:
    """Le même meuble vu sur plusieurs photos ne compte qu'une fois — en partant des vues les plus SÛRES (les plus proches).

    Chaque vue, de la plus proche à la plus lointaine, rejoint le meuble déjà trouvé de sa sorte (`par_sorte`) ou de son groupe
    qui peut être le sien (`meme_meuble` : la limite suit l'incertitude de la vue, allongée le long de son regard), sinon elle
    fonde un nouveau meuble. Deux objets distincts d'une MÊME photo restent deux meubles. Remplace `fusionner` (limite fixe,
    en partant des plus grands rectangles) quand chaque vue connaît son appareil et sa distance (moteur/photos_lues.py)."""
    cle = "categorie" if par_sorte else "groupe"
    paquets: list[list[dict]] = []
    places: list[np.ndarray] = []
    for v in sorted(vus, key=eloignement):
        seuil = seuil_de(v, par_sorte)
        candidats = []
        clarte_v = clarte(v)
        for k, paquet in enumerate(paquets):
            if paquet[0][cle] != v[cle] or (v.get("photo") is not None and any(m.get("photo") == v.get("photo") for m in paquet)):
                continue
            if v.get("piece") is not None and paquet[0].get("piece") is not None and v["piece"] != paquet[0]["piece"]:
                continue  # deux pièces : deux meubles (le meuble télé du séjour et celui de la chambre, de part et d'autre d'un mur)
            if clarte_v is not None and CLARTE_AUTRE_MEUBLE:
                # un meuble très clair et un meuble très foncé ne sont pas le même, même posés au même endroit par des vues
                # incertaines (30/11/2026 : le canapé anthracite et le canapé blanc cassé du séjour d'app-002, à 2 m l'un de
                # l'autre, échangeaient leurs vues : l'un sortait à 0,8 m de sa place, l'autre était retiré)
                clartes = [c for c in map(clarte, paquet) if c is not None]
                if clartes and abs(clarte_v - float(np.median(clartes))) > CLARTE_AUTRE_MEUBLE:
                    continue
            cout = meme_meuble(v, places[k], seuil)
            if cout is not None:
                candidats.append((cout, k))
        if candidats:
            k = min(candidats)[1]
            paquets[k].append(v)
            places[k] = np.asarray(_resume(paquets[k])["position"], float)
        else:
            paquets.append([v])
            places.append(np.asarray(v["position"], float))
    return reunir_les_uniques([_resume(p) for p in paquets])


# (2/12/2026) LES MEUBLES PRESQUE TOUJOURS SEULS DANS LEUR PIÈCE : deux meubles de cette sorte, dans la même pièce, plus proches
# que la taille courante de la sorte, qu'AUCUNE photo ne montre ensemble, sont le même meuble vu par deux groupes de photos un peu
# décalés (app-005 : la table basse noire posée deux fois, à 64 cm, d'après les photos 01/03/04 et 02/09). Même règle que les
# luminaires (moteur/objets_accroches.fusionner). Pas les chaises, canapés, lits… (souvent plusieurs, côte à côte).
UNIQUES = ("table_basse", "meuble_tv", "ilot", "table")


def reunir_les_uniques(trouves: list[dict]) -> list[dict]:
    def piece(t):
        ps = {v.get("piece") for v in t.get("_vues", []) if v.get("piece")}
        return next(iter(ps)) if len(ps) == 1 else None

    sortie = list(trouves)
    change = True
    while change:
        change = False
        for i in range(len(sortie)):
            a = sortie[i]
            if a.get("categorie") not in UNIQUES or piece(a) is None:
                continue
            for j in range(i + 1, len(sortie)):
                b = sortie[j]
                if b.get("categorie") != a["categorie"] or piece(b) != piece(a):
                    continue
                if set(a.get("photos", [])) & set(b.get("photos", [])):
                    continue  # une photo les montre tous les deux : deux meubles
                limite = max(TAILLES.get(a["categorie"], TAILLES["rangement"])[0][:2])
                if np.hypot(a["position"][0] - b["position"][0], a["position"][1] - b["position"][1]) >= limite:
                    continue
                sortie[i] = _resume(a["_vues"] + b["_vues"])
                del sortie[j]
                change = True
                break
            if change:
                break
    return sortie


VUE_PROCHE_M = 5.0  # en dessous, la largeur mesurée sur le mur est sûre (au-delà, 3° d'erreur font 30 cm de chaque côté)
PROFONDEUR = 0.25  # × distance : ce dont une place tirée de la PROFONDEUR de la photo peut se tromper le long du regard


def reunir(vus: list[dict], seuil: float, meme_photo_m: float = 0.0, cle: str | None = None) -> list[list[dict]]:
    """Les vues d'objets ACCROCHÉS (luminaires, télévisions, tableaux, miroirs : place tirée de la profondeur de la photo)
    réunies par objet, des plus proches aux plus lointaines : comme `associer`, la limite s'allonge le long du regard avec la
    distance (un quart de la distance : un luminaire vu à 6 m est placé à 1,5 m près). Chaque vue porte « position »,
    « distance », « appareil », « photo ». Deux vues d'une même photo ne sont le même objet qu'à moins de `meme_photo_m`.
    Une vue sans appareil connu garde la limite fixe `seuil` (comme avant). Rend les paquets, vue la plus proche en tête."""
    paquets: list[list[dict]] = []
    for v in sorted(vus, key=lambda v: float(v.get("distance") or 0.0)):
        d = float(v.get("distance") or 0.0)
        candidats = []
        for k, paquet in enumerate(paquets):
            tete = paquet[0]
            if cle is not None and tete[cle] != v[cle]:
                continue
            ecart = math.dist(v["position"], tete["position"])
            if v.get("photo") is not None and any(m.get("photo") == v.get("photo") for m in paquet):
                if ecart >= meme_photo_m:
                    continue
            elif v.get("appareil") is None:
                if ecart >= seuil:
                    continue
            else:
                le_long, en_travers = ecart_au_regard(v, tete["position"])
                if le_long >= max(seuil, PROFONDEUR * d) or en_travers >= max(seuil, PETIT_M + EN_TRAVERS * d):
                    continue
            candidats.append((ecart, k))
        if candidats:
            paquets[min(candidats)[1]].append(v)
        else:
            paquets.append([v])
    return paquets


def selon_la_forme(categorie: str, dims, forme: str | None) -> tuple[float, float, float]:
    """La taille corrigée par ce qu'une lecture des photos dit de la forme : un meuble ROND a la même largeur et profondeur (la
    table ronde d'app-004 était posée en table de 1,40 × 0,80 m) ; un lit « une place » fait 90 cm de large."""
    l, p, h = dims
    if not forme:
        return l, p, h
    if forme in ("ronde", "rond"):
        c = COTE_ROND.get(categorie, min(l, p))
        return c, c, h
    if categorie == "lit" and forme == "une place":
        return 0.9, p, h
    if categorie == "lit" and forme == "double":  # (2/12/2026) au moins 1,40 m (le lit double d'app-002 sortait à 90 cm)
        return max(l, 1.4), p, h
    return l, p, h


# ---------------------------------------------------------------- la VRAIE TAILLE d'un meuble libre (17/11/2026, étape 3)
# LES VOLUMES BÂTIS debout dans une pièce (30/11/2026) : caisson, cloison-meuble, souvent toute hauteur. Absents du plan, lus sur
# les photos. Leur emprise et leur hauteur se mesurent sur leurs FACES (ce qui est debout, au-dessus des meubles posés devant),
# pas sur un dessus : moteur.photos_lues.points_du_dessus. Avant : un bloc de 1,20 × 0,30 × 1,20 m quel que soit le volume (la
# cloison bleue toute hauteur d'app-001 sortait en muret bas, et ce qui y est accroché flottait en l'air).
VOLUMES = ("caisson", "muret")
# UN PLACARD BÂTI (8/12/2026 ; NT, 6/12 : « placards et bibliothèques encastrés » font partie de la BASE) : la lecture le dit
# avec ses mots (« dressing toute hauteur », « bâti toute hauteur, portes blanches », « encastré »). Une « armoire » est un
# meuble posé. Un placard bâti monte jusqu'au plafond et, du côté où il sort de la photo, va jusqu'au bout de son mur
# (moteur.photos_lues.contre_le_mur) : ces deux mesures-là ne dépendent plus de la place exacte de l'appareil.
MOTS_DU_BATI = ("bâti", "bati", "encastr", "dressing", "toute hauteur")


def placard_bati(sorte: str | None, dits) -> bool:
    """La lecture dit-elle que ce placard est bâti ? `dits` : sa phrase, ou ses phrases (une par photo)."""
    texte = " ".join([dits] if isinstance(dits, str) else [str(d) for d in dits or []]).lower()
    return sorte == "placard" and "armoire" not in texte and any(mot in texte for mot in MOTS_DU_BATI)


VOLUME_EPAIS_MIN_M = 0.12  # un volume vu d'un seul côté n'a pas d'épaisseur mesurée : au moins celle d'une cloison
# (2/12/2026) un MURET a l'épaisseur d'un muret (10 à 15 cm) : elle n'est PAS mesurée sur la photo (le relief est juste à 5-10 cm
# près : du bruit à cette échelle) ; la lecture dit ce que c'est, Atelya prend l'épaisseur habituelle
MURET_EPAISSEUR_M = 0.12
MURET_HAUT_MAX_M = 1.3  # un muret ne monte jamais jusqu'au plafond (sinon c'est une cloison)
TOUTE_HAUTEUR_M = 0.30  # un volume dont le haut est mesuré à moins de 30 cm du plafond monte jusqu'au plafond
EMPRISE_LOIN_M = 4.5  # au-delà, le relief d'une photo ne mesure plus une taille (un canapé de 2,10 m vu à 6,4 m : 2,89 m)
COUPE_NETTE = 1.15  # une vue coupée par le cadre ne corrige les vues entières que si elle montre 15 % de plus qu'elles
PETIT_COTE = (0.85, 1.2)  # le petit côté mesuré est gardé entre 0,85 et 1,2 fois celui de la sorte (il est vu le long du regard,
# là où le relief est le moins sûr : la table de 0,95 m d'app-001 mesurée 1,56 m)
SENS_NET = 1.25  # le sens du grand côté n'est cru que si le meuble est mesuré 1,25 fois plus long que large
LARGEURS_DE_LIT = (0.9, 1.4, 1.6, 1.8)


def taille_mesuree(categorie: str, emprises: list[dict], forme: str | None = None) -> dict | None:
    """La taille d'un meuble libre d'après les mesures de son dessus sur chaque photo (moteur.photos_lues.emprise_d_un_meuble) :
    {"grand", "petit" (m), "sens" (direction du grand côté, degrés modulo 180, ou None s'il n'est pas net), "vues"}.
    Les vues proches et entières font foi (leur médiane) ; une vue coupée par le cadre montre un minimum : seule, elle ne peut
    que GRANDIR la taille courante de la sorte. Bornée par ce que la sorte peut être. None si aucune vue proche."""
    proches = [e for e in emprises if e["distance"] <= EMPRISE_LOIN_M]
    if not proches:
        return None
    (l0, p0, _), (mini, maxi), _ = TAILLES.get(categorie, TAILLES["rangement"])
    g0, pt0 = max(l0, p0), min(l0, p0)
    entieres = [e for e in proches if not e["coupe"]]
    coupees = [e for e in proches if e["coupe"]]
    if entieres:
        grand = float(np.median([e["grand"] for e in entieres]))
        petit = float(np.median([e["petit"] for e in entieres]))
        if coupees and max(e["grand"] for e in coupees) > COUPE_NETTE * grand:
            grand = max(e["grand"] for e in coupees)
    else:
        grand = max(max(e["grand"] for e in coupees), g0)
        petit = max(max(e["petit"] for e in coupees), pt0)
    if forme in ("ronde", "rond"):
        cote = min(max((grand + petit) / 2, mini), maxi)
        return {"grand": round(cote, 2), "petit": round(cote, 2), "sens": None, "vues": len(proches)}
    if categorie == "lit":  # un lit fait toujours 2 m de long ; c'est sa LARGEUR qui change, par tailles courantes
        # (2/12/2026) ce que la lecture dit fait foi sur la mesure : « double » = au moins 1,40 m, « une place » = 0,90 m (le lit
        # double de la chambre 1 d'app-002, vu derrière sa tête de lit, était mesuré à 90 cm)
        possibles = {"double": LARGEURS_DE_LIT[1:], "une place": LARGEURS_DE_LIT[:1]}.get(forme or "", LARGEURS_DE_LIT)
        large = min(possibles, key=lambda v: abs(v - petit))
        grand, petit = min(max(grand, 1.9), 2.15), large
    elif categorie == "muret":  # sa longueur est mesurée, son épaisseur est celle d'un muret
        grand = min(max(grand, mini), maxi)
        petit = MURET_EPAISSEUR_M
    elif categorie in VOLUMES:  # un volume bâti : son épaisseur est celle que l'on voit (au moins une cloison)
        grand = min(max(grand, mini), maxi)
        petit = min(max(petit, VOLUME_EPAIS_MIN_M), grand)
    else:
        grand = min(max(grand, mini), maxi)
        petit = min(max(petit, PETIT_COTE[0] * pt0), PETIT_COTE[1] * pt0, grand)
    # le sens du grand côté : celui que disent le plus de vues qui le voient nettement (les plus proches comptent le plus)
    voix: dict[float, float] = {}
    for e in entieres or coupees:
        if e["grand"] >= SENS_NET * e["petit"]:
            voix[round(e["sens"] % 180.0, 1)] = voix.get(round(e["sens"] % 180.0, 1), 0.0) + 1.0 / max(e["distance"], 0.5)
    sens = max(voix, key=voix.get) if voix and grand >= SENS_NET * petit else None
    mesuree = {"grand": round(grand, 2), "petit": round(petit, 2), "sens": sens, "vues": len(proches)}
    hauts = [e["haut"] for e in (entieres or coupees) if e.get("haut")]
    if hauts:  # un volume bâti : le haut de ses faces (m au-dessus du sol), la médiane des vues
        mesuree["haut"] = round(float(np.median(hauts)), 2)
    return mesuree


def dimensions(categorie: str, face: float, position, mesures: list[dict]) -> tuple[float, float, float]:
    """La taille du meuble : celle d'un meuble COURANT DE SA SORTE (une table de chevet de 45 cm, une armoire de 2,20 m de
    haut), et non plus du groupe (tout « rangement » = un buffet de 1,20 × 0,90 m).

    La taille n'est PAS mesurée sur les rectangles des photos : essayé le 16/11/2026 (largeur vue au pied du meuble, hauteur par
    la pente du regard vers son haut, vues de face seulement, la plus grande retenue) et comparé aux 30 meubles relevés à la
    main d'app-001 et app-002 (hors chaises et tapis). Écart moyen de largeur : taille courante du groupe 33 %, taille courante
    de la sorte 23 %, taille mesurée 28 % ; de hauteur : 34 %, 23 %, 24 %. La mesure ne fait pas mieux que la sorte : le
    rectangle ne couvre souvent qu'un morceau du meuble et la place de l'appareil n'est connue qu'à 40 cm près. Repris le
    17/11/2026 avec les points en mètres de MoGe-2 pris DANS le rectangle, pour les meubles libres (canapé, table, table
    basse, lit) : `taille_mesuree`, appliquée par moteur.reperer_meubles.selon_la_mesure ; les autres gardent cette taille."""
    return taille_courante(categorie)


BLANC_DIT, SANS_COULEUR, PAS_SOMBRE = 220, 30, 110  # une couleur dite « blanche » ; une mesure sans couleur ; pas sombre
COULEUR_DITE_FAIT_FOI = 26.0  # écart (moteur.meubles_ressemblants.ecart_de_couleur) au-delà duquel la couleur dite l'emporte


def couleur(mesures: list[dict]) -> list[int] | None:
    """La couleur du meuble : la médiane, canal par canal, de ce que ses vues montrent en son cœur.
    DEUX CLÉS (30/11/2026) : quand la lecture a DIT sa couleur (« blanc », « bois clair » : champ couleur_dite de chaque vue) et
    que la mesure la contredit nettement, c'est la couleur dite qui est rendue : le cœur du rectangle montrait autre chose que
    le meuble (l'îlot blanc d'app-001, vu derrière ses tabourets, sortait brun ; les chaises blanches d'app-004, beiges comme
    le parquet derrière elles). Quand elles s'accordent, la mesure reste : elle est plus fine qu'un mot."""
    c = [m["couleur"] for m in mesures if m.get("couleur")]
    vue = [int(v) for v in np.median(np.array(c), axis=0)] if c else None
    voix: dict[str, int] = {}
    for m in mesures:
        if m.get("couleur_dite"):
            voix[m["couleur_dite"]] = voix.get(m["couleur_dite"], 0) + 1
    if not voix:
        return vue
    from moteur.equipements import couleur_dite
    from moteur.meubles_ressemblants import ecart_de_couleur

    dite = couleur_dite(max(sorted(voix), key=voix.get))
    if dite is not None and (vue is None or ecart_de_couleur(dite, vue) > COULEUR_DITE_FAIT_FOI):
        return [int(v) for v in dite]
    # UN MEUBLE DIT BLANC, MESURÉ GRIS CLAIR, EST BLANC (30/11/2026) : un meuble blanc à l'ombre se photographie gris (meuble télé
    # blanc d'app-001 mesuré 156 sur 255, même découpé au plus juste) ; la mesure est alors sans couleur (les trois canaux
    # voisins) et pas sombre. Rendu gris, il serait faux dans le film ; c'est la lumière du film qui l'ombrera.
    if dite is not None and vue is not None and min(dite) >= BLANC_DIT and max(vue) - min(vue) <= SANS_COULEUR and min(vue) >= PAS_SOMBRE:
        return [int(v) for v in dite]
    return vue
