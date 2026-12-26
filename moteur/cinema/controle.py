"""Le CONTRÔLEUR du film (12/11/2026, étape 1 du plan validé par NT) : Atelya relit son vol AVANT de le tourner, comme un
réalisateur relit son plan de tournage, et dit où sont les défauts, image par image, avec une note sur 100.

Il ne corrige rien (les corrections viendront avec le planificateur) : il MESURE. Ce qu'il regarde :

    nez_au_mur      la caméra a un mur (ou un meuble haut) juste devant elle : l'image est bouchée
    mur_nu          l'image n'est presque qu'un mur vide, même à 1,5 ou 2 m (22/12/2026 : séjour d'app-004, 0:29-0:31)
    recul           la caméra avance dans un sens et regarde dans l'autre (elle recule)
    rotation        elle tourne trop vite pour un film (le décor « glisse »)
    a_coup          sa vitesse change brusquement (secousse)
    frole           elle passe trop près d'un obstacle
    traverse        elle passe À TRAVERS un meuble (un meuble haut de cuisine, une suspension) ou touche le plafond
    piece_trop_vite une pièce est à l'écran moins de la moitié du temps qu'elle mérite, d'après sa taille (vu.temps_merite)
    piece_mal_montree le film ne montre qu'un bout de son sol et de ses meubles (22/12/2026 : on compte ce qui est VU à l'écran,
                    moteur/cinema/vu.py, et plus le temps que la caméra passe dedans)
    fin_ratee       le film se termine sur un mur au lieu d'une belle vue
    duree           le film dépasse le budget de durée (NT trouve 1 min 50 trop long ; le survol de 50 s lui plaît)

Le contrôle se fait sur le PLAN (rayons depuis la position de la caméra) : quelques secondes, aucun rendu.
"""
from __future__ import annotations

import numpy as np

from moteur import realisateur as rz
from moteur.cinema.navigation import Carte, battants_du_vol, battants_vus
from moteur.cinema.reglages import IPS, MARGE_M, VOL_HAUTEUR_M, VOL_HAUTEUR_MAX_M
from moteur.cinema.vu import PiecesVues, pieces_a_montrer, temps_merite

# ce qu'on accepte (seuils réglés sur le survol de 50 s d'app-002, défauts vus à l'œil le 12/11/2026)
CHAMP_DEMI_DEG = 45.0  # demi-champ horizontal d'un 18 mm sur un capteur de 36 mm
CENTRE_DEMI_DEG = 15.0  # le centre de l'image, là où l'œil regarde
MUR_BOUCHE_M = 1.2  # un rayon qui touche un obstacle à moins de ça « bouche » l'image
MUR_PART_MAX = 0.55  # au-delà de cette part du champ bouchée, l'image est un mur
MUR_CENTRE_MIN_M = 1.0  # … ou si le centre de l'image est à moins de ça d'un obstacle
MUR_NU_M = 2.0  # un mur (ni fenêtre, ni meuble, ni ouverture) à moins de ça…
MUR_NU_PART = 0.75  # … sur plus de cette part du champ : l'image n'est qu'un mur vide
MUR_NU_OBJET_HAUT_M = 1.0  # un objet devant le mur qui monte jusque-là (cheminée, armoire)…
MUR_NU_OBJET_BAS_M = 0.5  # … ou accroché au-dessus de ça (télévision, tableau, meuble haut) : le mur n'est plus vide
RECUL_DEG = 100.0  # regard à plus de ça de la direction du mouvement = la caméra recule
VITESSE_EN_VOL = 0.15  # m/s : au-dessous, la caméra est (presque) à l'arrêt
ROTATION_MAX_VOL = 50.0  # °/s en vol (40 avant le 12/11 : NT veut des demi-tours et des virages de couloir plus vifs ; le décor saute vers 80)
ROTATION_MAX_ARRET = 80.0  # °/s à l'arrêt (pivot ; au-delà, à 24 images/s, le décor saute malgré le flou de mouvement)
ACCELERATION_MAX = 1.2  # m/s² (vitesse lissée sur 0,25 s)
# entre deux pièces, le film va vite exprès (NT, 22/12/2026, carte de 23 h 02 : « passages rapides, pièces plus longues » ; il avait vu
# l'essai, demi-tours à 124 °/s avec flou de mouvement)
ROTATION_MAX_VIF = 130.0
ACCELERATION_MAX_VIF = 2.4
FROLE_M = MARGE_M * 0.9
TRAVERSE_JEU_M = 0.1  # la caméra doit passer au moins à ça au-dessus / au-dessous d'un meuble
PLAFOND_JEU_M = 0.25
PART_DU_MERITE = 0.5  # une pièce doit être à l'écran au moins cette part du temps qu'elle mérite (23/12/2026 ; avant : 3 s, et 2 s pour
# une petite pièce : la grande chambre d'app-001, 3 s à l'écran, passait pour bien montrée)
MONTREE_MIN = 0.6  # … et le film doit montrer au moins cette part de son sol et de ses meubles
COUT_TROP_VITE = 8.0  # ce que coûte une pièce à montrer qu'on ne voit jamais (en proportion du temps qui manque)…
COUT_MAL_MONTREE = 12.0  # … et (en proportion de ce qui n'est pas montré)
FIN_PROFONDEUR_MIN_M = 2.0  # la dernière seconde doit regarder au moins aussi loin
DUREE_PAR_PIECE_S = 10.0  # budget par défaut : 10 s par pièce montrée, +10 s (app-002 : 4 pièces → 50 s, la durée validée par NT)
DUREE_FIXE_S = 10.0
EPISODE_MIN_S = {"nez_au_mur": 0.4, "mur_nu": 0.4, "recul": 0.3, "rotation": 0.25, "a_coup": 0.2, "frole": 0.2, "traverse": 0.0}
# ce que coûte chaque défaut sur la note /100 : par seconde pour les défauts qui durent, par occurrence sinon
COUT_PAR_S = {"nez_au_mur": 4.0, "mur_nu": 3.0, "recul": 6.0, "rotation": 3.0, "a_coup": 3.0, "frole": 1.5}
COUT_FIXE = {"traverse": 15.0, "fin_ratee": 10.0}
COUT_DUREE_PAR_S = 0.5
TEXTES = {"nez_au_mur": "nez sur un mur", "mur_nu": "mur vide plein cadre", "recul": "la caméra recule", "rotation": "rotation trop rapide",
          "a_coup": "secousse (changement de vitesse brusque)", "frole": "frôle un obstacle",
          "traverse": "traverse un meuble ou touche le plafond", "piece_trop_vite": "pièce vue trop vite", "piece_mal_montree": "pièce mal montrée",
          "fin_ratee": "fin sur un mur", "duree": "film trop long"}


def par_image(trajet: dict) -> dict:
    """Les clés du trajet (une toutes les 2 images) → une valeur par image : x, y, z, cap (déroulé), tangage."""
    pts = np.asarray(trajet["points"], float)
    n = int(trajet["images"])
    cles = np.round(np.arange(len(pts)) * (n - 1) / max(len(pts) - 1, 1))
    images = np.arange(n)
    return {nom: np.interp(images, cles, pts[:, k]) for k, nom in enumerate(("x", "y", "z", "cap", "tangage"))}


def _episodes(drapeau: np.ndarray, min_images: int, trou: int = 6) -> list[tuple[int, int]]:
    """Les moments où le drapeau est levé (début, fin incluse), petits trous comblés, trop courts ignorés."""
    sortie, debut, dernier = [], None, None
    for k in np.nonzero(drapeau)[0]:
        if debut is None:
            debut = dernier = int(k)
        elif k - dernier <= trou:
            dernier = int(k)
        else:
            sortie.append((debut, dernier))
            debut = dernier = int(k)
    if debut is not None:
        sortie.append((debut, dernier))
    return [(a, b) for a, b in sortie if b - a + 1 >= max(1, min_images)]


def mur_nu(rayons: dict, cap: float, scene: rz.Scene2D | None = None, champ_deg: float = CHAMP_DEMI_DEG) -> float:
    """La part du champ qui n'est qu'un MUR VIDE proche : un mur (genre 0 : ni fenêtre, ni meuble qui cache, ni ouverture vers
    plus loin) à moins de MUR_NU_M, sans rien d'accroché ou de haut devant lui (télévision, cheminée, tableau : un objet dont le
    haut dépasse MUR_NU_OBJET_HAUT_M ou posé à plus de MUR_NU_OBJET_BAS_M, `scene` donnée). Un meuble bas (canapé, tapis) ne
    sauve pas l'image : on n'en voit que le haut."""
    ecart = np.abs((rayons["angles"] - cap + 180) % 360 - 180)
    champ = ecart <= champ_deg
    if not champ.any():
        return 1.0
    nu = (rayons["genre"][champ] == 0) & (rayons["distance"][champ] < MUR_NU_M)
    if scene is not None and scene.meubles:
        vus = _objets_au_mur(scene)
        nu &= np.array([not (rayons["meubles"][i] & vus) for i in np.nonzero(champ)[0]])
    return float(np.mean(nu))


def _objets_au_mur(scene: rz.Scene2D) -> set:
    if not hasattr(scene, "_objets_au_mur"):
        from moteur.cinema.navigation import etendue
        # (une suspension, plus haute que la caméra, se voit en haut de l'image, pas sur le mur)
        scene._objets_au_mur = {k for k, (m, _) in enumerate(scene.meubles)
                                if (etendue(m)[1] >= MUR_NU_OBJET_HAUT_M or etendue(m)[0] >= MUR_NU_OBJET_BAS_M)
                                and etendue(m)[0] < VOL_HAUTEUR_M}
    return scene._objets_au_mur


def _piece_de(logement: dict, xy) -> str | None:
    return next((p["id"] for p in logement["pieces"] if len(p.get("contour") or []) >= 3 and rz._dedans(tuple(xy), p["contour"])),
                None)


def controler(logement: dict, vol: dict, budget_s: float | None = None) -> dict:
    """Le contrôle d'un vol (le résultat de promeneur.vol) : défauts (genre, début et fin en secondes, pièce, détail),
    mesures image par image et note /100."""
    f = par_image(vol["trajet"])
    n = len(f["x"])
    xy = np.stack([f["x"], f["y"]], 1)
    ids_ouvertes = {p["id"] for p in vol.get("portes_ouvertes", [])}
    portes = [p for p in battants_du_vol(logement, vol.get("portes_ouvertes", []))  # là où CE film les met
              if "battant" in p or p.get("sans_battant")]
    voir = rz.Scene2D({**logement, "ouvertures": [o for o in logement.get("ouvertures", [])
                                                  if o["type"] != "porte" or o["id"] in ids_ouvertes],
                          "meubles": logement.get("meubles", []) + battants_vus(portes)}, portes_fermees=False)
    # la carte des obstacles, à la hauteur du vol ; un vol ordinaire monte un peu dans les grands espaces et redescend sous ce qui
    # pend : c'est « traverse » (à la hauteur vraie, image par image) qui juge ce qu'il survole et ce sous quoi il passe
    hauteur_type = float(np.median(f["z"]))
    if VOL_HAUTEUR_M <= hauteur_type <= VOL_HAUTEUR_MAX_M:
        hauteur_type = VOL_HAUTEUR_M
    carte = Carte(logement, portes, hauteur_camera=hauteur_type)

    # 1. ce que la caméra a devant elle (une mesure toutes les 2 images, les rayons coûtent), et ce qu'elle montre des pièces
    montrees = [e["piece"] for e in vol.get("etapes", []) if e["genre"] in ("point_de_vue", "coeur", "conclusion")]
    vues = PiecesVues(logement, voir, [*montrees, *pieces_a_montrer(logement)])
    part_bouchee = np.zeros(n)
    part_nue = np.zeros(n)
    centre = np.full(n, 99.0)
    profondeur = np.zeros(n)
    for k in range(0, n, 2):
        r = voir.rayons((float(xy[k, 0]), float(xy[k, 1])))
        ecart = np.abs((r["angles"] - f["cap"][k] + 180) % 360 - 180)
        vue = rz.distance_vue(r)
        champ = vue[ecart <= CHAMP_DEMI_DEG]
        part_bouchee[k:k + 2] = float(np.mean(champ < MUR_BOUCHE_M)) if len(champ) else 1.0
        part_nue[k:k + 2] = mur_nu(r, f["cap"][k], voir)
        milieu = vue[ecart <= CENTRE_DEMI_DEG]
        centre[k:k + 2] = float(np.min(milieu)) if len(milieu) else 0.0
        profondeur[k:k + 2] = float(np.median(np.minimum(champ, 8.0))) if len(champ) else 0.0
        vues.ajouter(r, xy[k], float(f["cap"][k]), min(2, n - k) / IPS, float(f["z"][k]), float(f["tangage"][k]))
    nez = (part_bouchee > MUR_PART_MAX) | (centre < MUR_CENTRE_MIN_M)
    nu = (part_nue > MUR_NU_PART) & ~nez

    # 2. le mouvement : vitesse, accélération, sens, rotation
    lisse = max(1, int(0.25 * IPS))
    noyau = np.ones(lisse) / lisse
    dxy = np.gradient(xy, axis=0) * IPS
    vitesse = np.convolve(np.pad(np.linalg.norm(dxy, axis=1), lisse, mode="edge"), noyau, mode="same")[lisse:-lisse]
    acceleration = np.abs(np.gradient(vitesse) * IPS)
    sens = np.degrees(np.arctan2(dxy[:, 1], dxy[:, 0]))
    ecart_sens = np.abs((f["cap"] - sens + 180) % 360 - 180)
    recul = (vitesse > VITESSE_EN_VOL) & (ecart_sens > RECUL_DEG)
    rotation = np.abs(np.gradient(f["cap"]) * IPS)
    rotation = np.convolve(np.pad(rotation, lisse, mode="edge"), noyau, mode="same")[lisse:-lisse]
    vif = np.zeros(n, bool)  # les passages accélérés exprès (moteur/cinema/rythme.py) ont leurs propres limites
    for debut_s, fin_s in vol.get("passages_vifs", []):
        vif[int(debut_s * IPS):int(fin_s * IPS) + 1] = True
    trop_tourne = rotation > np.where(vif, ROTATION_MAX_VIF, np.where(vitesse > VITESSE_EN_VOL, ROTATION_MAX_VOL, ROTATION_MAX_ARRET))
    a_coup = acceleration > np.where(vif, ACCELERATION_MAX_VIF, ACCELERATION_MAX)

    # 3. les obstacles : au sol (la grille), en hauteur (meubles posés en l'air, suspensions, plafond)
    degagement = np.array([carte.distance[i, j] if 0 <= i < carte.forme[0] and 0 <= j < carte.forme[1] else 0.0
                           for i, j in (carte.case(q) for q in xy)])
    frole = degagement < FROLE_M
    hsp = float(logement.get("hauteur_sous_plafond") or 2.5)
    traverse = f["z"] > hsp - PLAFOND_JEU_M
    for m in rz.meubles_du_logement(logement):
        bas = float(m.get("altitude") or 0.0)
        haut = bas + (float(m["dimensions"][2]) if len(m["dimensions"]) > 2 else 1.0)
        poly = [tuple(q) for q in rz._rectangle_meuble(m)]
        dessous = np.array([rz._dedans((float(q[0]), float(q[1])), poly) for q in xy])
        traverse |= dessous & (f["z"] > bas - TRAVERSE_JEU_M) & (f["z"] < haut + TRAVERSE_JEU_M)

    defauts = []
    for genre, drapeau in (("nez_au_mur", nez), ("mur_nu", nu), ("recul", recul), ("rotation", trop_tourne), ("a_coup", a_coup),
                           ("frole", frole), ("traverse", traverse)):
        for a, b in _episodes(drapeau, int(EPISODE_MIN_S[genre] * IPS)):
            milieu = (a + b) // 2
            d = {"genre": genre, "debut_s": round(a / IPS, 2), "fin_s": round((b + 1) / IPS, 2),
                 "piece": _piece_de(logement, xy[milieu]), "texte": TEXTES[genre]}
            if genre == "nez_au_mur":
                d["detail"] = {"part_bouchee": round(float(part_bouchee[a:b + 1].max()), 2),
                               "centre_m": round(float(centre[a:b + 1].min()), 2)}
            elif genre == "mur_nu":
                d["detail"] = {"part_nue": round(float(part_nue[a:b + 1].max()), 2)}
            elif genre == "rotation":
                d["detail"] = {"deg_par_s": round(float(rotation[a:b + 1].max()), 1)}
            elif genre == "a_coup":
                d["detail"] = {"m_par_s2": round(float(acceleration[a:b + 1].max()), 2)}
            elif genre == "frole":
                d["detail"] = {"distance_m": round(float(degagement[a:b + 1].min()), 2)}
            defauts.append(d)

    # 4. ce que le film montre de chaque pièce qui a quelque chose à montrer : combien de temps, et quelle part
    pieces_images = [_piece_de(logement, q) for q in xy]
    vu = vues.bilan()
    assez = {p["id"]: PART_DU_MERITE * temps_merite(p) for p in logement["pieces"] if p["id"] in vu}
    temps = {pid: v["secondes"] for pid, v in vu.items()}
    for pid, v in vu.items():
        if v["secondes"] < assez[pid]:
            defauts.append({"genre": "piece_trop_vite", "debut_s": None, "fin_s": None, "piece": pid,
                            "texte": TEXTES["piece_trop_vite"], "detail": {"secondes": v["secondes"], "il_faut": round(assez[pid], 1)},
                            "manque": round(1.0 - v["secondes"] / assez[pid], 3)})
        if v["montree"] < MONTREE_MIN:
            defauts.append({"genre": "piece_mal_montree", "debut_s": None, "fin_s": None, "piece": pid,
                            "texte": TEXTES["piece_mal_montree"], "detail": {"sol_vu": v["sol"], "meubles_vus": v["objets"]},
                            "manque": round((MONTREE_MIN - v["montree"]) / MONTREE_MIN, 3)})

    # 5. la fin et la durée
    derniere = slice(max(0, n - IPS), n)
    fin_profondeur = float(np.median(profondeur[derniere]))
    if fin_profondeur < FIN_PROFONDEUR_MIN_M or bool(np.mean(nez[derniere]) > 0.5):
        defauts.append({"genre": "fin_ratee", "debut_s": round(max(0, n - IPS) / IPS, 2), "fin_s": round(n / IPS, 2),
                        "piece": pieces_images[-1], "texte": TEXTES["fin_ratee"],
                        "detail": {"profondeur_m": round(fin_profondeur, 2)}})
    duree = n / IPS
    if budget_s is None:
        budget_s = DUREE_FIXE_S + DUREE_PAR_PIECE_S * len(temps)
    if duree > budget_s:
        defauts.append({"genre": "duree", "debut_s": None, "fin_s": None, "piece": None, "texte": TEXTES["duree"],
                        "detail": {"duree_s": round(duree, 1), "budget_s": round(budget_s, 1)}})

    # 6. la note
    perte = 0.0
    for d in defauts:
        if d["genre"] in COUT_PAR_S:
            perte += COUT_PAR_S[d["genre"]] * (d["fin_s"] - d["debut_s"])
        elif d["genre"] in COUT_FIXE:
            perte += COUT_FIXE[d["genre"]]
        elif d["genre"] in ("piece_mal_montree", "piece_trop_vite"):
            perte += (COUT_MAL_MONTREE if d["genre"] == "piece_mal_montree" else COUT_TROP_VITE) * d["manque"]
        elif d["genre"] == "duree":
            perte += COUT_DUREE_PAR_S * (duree - budget_s)
    defauts.sort(key=lambda d: (d["debut_s"] is None, d["debut_s"] or 0.0))
    resume = {}
    for d in defauts:
        r = resume.setdefault(d["genre"], {"nombre": 0, "secondes": 0.0})
        r["nombre"] += 1
        if d["debut_s"] is not None and d["genre"] in COUT_PAR_S:
            r["secondes"] = round(r["secondes"] + d["fin_s"] - d["debut_s"], 2)
    return {"note": round(max(0.0, 100.0 - perte), 1), "duree_s": round(duree, 1), "budget_s": round(budget_s, 1),
            "defauts": defauts, "resume": resume, "temps_par_piece_s": temps, "vu_par_piece": vu, "pieces_par_image": pieces_images,
            "mesures": {"vitesse_max_m_s": round(float(vitesse.max()), 2),
                        "acceleration_max_m_s2": round(float(acceleration.max()), 2),
                        "rotation_max_deg_s": round(float(rotation.max()), 1),
                        "part_nez_au_mur": round(float(np.mean(nez)), 3),
                        "profondeur_mediane_m": round(float(np.median(profondeur)), 2),
                        "degagement_min_m": round(float(degagement.min()), 2)},
            "courbes": {"part_bouchee": part_bouchee.round(2).tolist(), "centre_m": np.minimum(centre, 12).round(2).tolist(),
                        "vitesse": vitesse.round(3).tolist(), "rotation": rotation.round(1).tolist()}}


def rapport(c: dict) -> str:
    """Le contrôle en mots simples, une ligne par défaut."""
    lignes = [f"Note du vol : {c['note']}/100 ; durée {c['duree_s']} s (budget {c['budget_s']} s)"]
    for d in c["defauts"]:
        quand = f"{d['debut_s']:5.1f}-{d['fin_s']:5.1f} s" if d["debut_s"] is not None else "        —    "
        detail = ", ".join(f"{k} {v}" for k, v in (d.get("detail") or {}).items())
        lignes.append(f"  {quand}  {d['texte']:<40} {d['piece'] or '':<6} {detail}")
    lignes.append("  à l'écran : " + ", ".join(f"{k} {v['secondes']} s ({v['montree']:.0%} montrée)"
                                               for k, v in c["vu_par_piece"].items()))
    return "\n".join(lignes)

