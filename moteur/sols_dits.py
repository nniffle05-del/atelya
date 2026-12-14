r"""LES SOLS DITS PAR LA LECTURE, LÀ OÙ L'ŒIL N'A PAS PU LES MESURER (7/12/2026).

Pourquoi : après la reconnaissance des sols (moteur/reconnaitre_sols.py), une pièce dont le sol est trop peu vu (une salle
d'eau, une cuisine étroite : moins d'un mètre carré de sol sur la photo) ou qu'aucune photo ne montre (entrée, dégagement,
placard) restait SANS sol : la maquette lui donnait le sol passe-partout (chêne du catalogue, ou carrelage beige posé en
diagonale), qui n'est celui d'aucune photo. Compté le 7/12 sur les cinq logements : 27 pièces sur 47 sans sol, dont 5 que
des photos montrent (salle de bains à hexagones blancs et cuisine d'app-004, salles d'eau d'app-002 et d'app-005, entrée
d'app-005 au même parquet que le séjour). Et un carrelage vu mais sans motif net recevait la matière du catalogue qui
« ressemblait » le plus (des tomettes de terre cuite → une pierre en damier clair).

Comment (le partage reste le même : la lecture dit QUEL sol, Atelya dit OÙ) :
1. une pièce sans sol dont la lecture dit un BOIS (lames, point de Hongrie, bâtons rompus) prend le parquet de la même
   famille déjà mesuré dans le logement (le plus grand) : c'est le même parquet, vu de trop loin pour être mesuré ;
2. une pièce sans sol dont la lecture dit des CARREAUX reçoit un carrelage DESSINÉ (moteur/motif_photo.py) d'après ce que
   la lecture en dit : la forme des carreaux et leur taille (« carreaux » de la fiche : carres ou hexagones, taille en cm ;
   sans cela des carreaux carrés de 45 cm) et leur couleur (« couleur » de la fiche, sinon un gris clair) ;
3. un carrelage vu, sans motif net (matière du catalogue choisie par ressemblance), dont la lecture DIT la forme des
   carreaux : le carrelage dessiné d'après la lecture le remplace ; de même un motif MESURÉ que la lecture CONTREDIT
   (7/12/2026, salle d'eau d'app-001 : de petits carreaux carrés, crème et gris mêlés, mesurés « rectangles de 8 × 12 cm
   d'une seule couleur ») : une autre forme que celle lue, ou une seule couleur là où la lecture voit des carreaux
   nuancés ; le SENS mesuré de la pose est gardé ;
4. une pièce SÈCHE sans sol et sans photo (entrée, dégagement, placard, chambre, bureau, séjour) prend le sol le plus
   répandu des pièces sèches mesurées (on ne change pas de parquet en passant une porte) ; les pièces d'eau sans photo
   gardent la règle par défaut.
Un sol choisi par quelqu'un (statut « mesure ») n'est jamais touché. Tout sol posé ici est marqué « ajoute » (supposé) et
dit d'où il vient. La couleur est ensuite réglée à l'image comme celle des autres sols (moteur/calibrage_sols.py).
"""
from __future__ import annotations

import math

import numpy as np

BOIS = ("lames", "point_de_hongrie", "batons_rompus")
from moteur.lecture_photos import MATIERES_DE_CARREAUX as MATIERES  # noqa: E402  (les matières de carreaux que la lecture peut dire)
from moteur.lecture_photos import POSES_DE_CARREAUX as POSES  # noqa: E402  (les formes de carreaux que la lecture peut dire)
TAILLE_M = 0.45  # le côté d'un carreau quand la lecture ne le dit pas
TAILLES_M = (0.02, 1.2)
COULEUR = (205, 200, 192)  # un carrelage clair, quand la lecture ne dit pas sa couleur
JOINT_M = 0.003
JOINT_PLUS_SOMBRE = 0.82  # le joint : la couleur du carreau, un peu plus sombre
NUANCES = (0.9, 1.0, 1.1)  # des carreaux « nuancés » (terre cuite, pierre) : trois clartés autour de la couleur dite
NUANCES_FORTES = (0.76, 0.88, 1.0, 1.12, 1.24)  # (12/12/2026) du très clair au très foncé : de vieilles tomettes
JOINTS_M = (0.001, 0.02)
JOINT_CLAIR = (0.45, (214, 208, 198))  # un joint « clair » : cette part de la couleur du carreau, le reste d'un ciment clair
PIECES_SECHES = ("entree", "degagement", "sejour", "chambre", "bureau", "placard")
GARDE = ("matiere", "parquet", "motif", "teinte", "couleur_photo", "echelle", "sens")


def _aire(contour) -> float:
    c = np.asarray(contour, float)
    return abs(float(np.sum(c[:, 0] * np.roll(c[:, 1], -1) - np.roll(c[:, 0], -1) * c[:, 1]))) / 2.0


def _famille(sol: dict) -> str:
    from moteur.calibrage_sols import famille_du_sol

    return famille_du_sol(sol)


def sols_dits(lecture: dict, releve: dict, logement: dict) -> dict[str, dict]:
    """Ce que la lecture dit du sol de chaque pièce que des photos montrent : {pièce : {"famille", "couleur" (médiane des
    photos, ou None), "carreaux" ({"pose", "taille_m", "nuances"} ou None), "photos"}}. La pièce d'une photo : celle que la
    photo montre (champ « piece » de la fiche des appareils), sinon celle où se tient l'appareil (comme photos_lues.sols_lus)."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    ids = {p["id"] for p in logement.get("pieces") or []}
    voix: dict[str, dict] = {}
    for nom, d in releve["cameras"].items():
        sol = (lecture.get("photos", {}).get(nom) or {}).get("sol") or {}
        if not sol.get("famille"):
            continue
        pid = d.get("piece") if d.get("piece") in ids else None
        if pid is None:
            piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
            if piece is None:
                continue
            pid = piece["id"]
        v = voix.setdefault(pid, {"familles": {}, "couleurs": {}, "carreaux": [], "photos": 0})
        v["photos"] += 1
        v["familles"][sol["famille"]] = v["familles"].get(sol["famille"], 0) + 1
        if sol.get("couleur"):
            v["couleurs"].setdefault(sol["famille"], []).append(sol["couleur"])
        if sol.get("carreaux") and sol["famille"] == "carreaux":
            v["carreaux"].append(sol["carreaux"])
    sortie = {}
    for pid, v in voix.items():
        famille = max(v["familles"], key=v["familles"].get)
        couleurs = v["couleurs"].get(famille)
        sortie[pid] = {"famille": famille, "photos": v["photos"],
                       "couleur": [int(round(c)) for c in np.median(np.array(couleurs, float), axis=0)] if couleurs else None,
                       "carreaux": v["carreaux"][0] if v["carreaux"] else None}
    return sortie


def fiche_du_carrelage(carreaux: dict | None, couleur=None) -> dict:
    """Le motif (champ `motif` d'un sol « carrelage_photo », moteur/motif_photo.py) d'un carrelage DIT : des carreaux carrés
    ou des hexagones, de la taille dite, d'une seule couleur (ou de trois clartés voisines s'ils sont « nuancés », de cinq
    s'ils le sont fortement). (12/12/2026, NT devant la cuisine d'app-006 : « pas ressemblant à celui de la photo ») : la
    lecture dit aussi la largeur des joints, s'ils sont plus clairs que les carreaux, et le fini (mat, satiné, brillant)."""
    from moteur import motif_photo

    carreaux = carreaux or {}
    pose = carreaux.get("pose") if carreaux.get("pose") in POSES else "carres"
    taille = float(np.clip(float(carreaux.get("taille_m") or TAILLE_M), *TAILLES_M))
    c = np.asarray(couleur if couleur is not None else COULEUR, float)
    if carreaux.get("nuances") or carreaux.get("nuances_fortes"):
        tons = NUANCES_FORTES if carreaux.get("nuances_fortes") else NUANCES
        palette = [[[int(round(min(255.0, v * k))) for v in c], round(1.0 / len(tons), 4)] for k in tons]
    else:
        palette = [[[int(round(v)) for v in c], 1.0]]
    if pose == "hexagones":  # réseau en triangles : deux pas égaux à 60°, la taille = d'un côté plat à l'autre
        pas = [[round(taille, 5), 0.0], [round(taille / 2.0, 5), round(taille * math.sqrt(3.0) / 2.0, 5)]]
    else:
        pas = [[round(taille, 5), 0.0], [0.0, round(taille, 5)]]
    joint_m = float(np.clip(float(carreaux["joint_mm"]) / 1000.0, *JOINTS_M)) if carreaux.get("joint_mm") else JOINT_M
    if carreaux.get("joint") == "clair":
        part, ciment = JOINT_CLAIR
        joint = [int(round(part * v + (1.0 - part) * g)) for v, g in zip(c, ciment)]
    else:
        joint = [int(round(v * JOINT_PLUS_SOMBRE)) for v in c]
    fiche = {"famille": pose, "rapport": 1.0, "pas": pas, "joint_m": round(joint_m, 4), "palettes": {"1": palette},
             "joint": joint, "note": 0.0, "ajustement": 0.0, "photo": None, "repetitions": 0.0}
    if carreaux.get("fini") in motif_photo.FINIS and carreaux["fini"] != "satine":  # satiné : le fini d'office, rien à écrire
        fiche["rugosite"] = motif_photo.FINIS[carreaux["fini"]]
    if carreaux.get("matiere") in MATIERES:  # (14/12/2026) le grain viendra de la base de matières (moteur/grain_des_carreaux.py)
        fiche["matiere"] = carreaux["matiere"]
    return fiche


def contredit(sol: dict | None, carreaux: dict | None) -> bool:
    """Vrai pour un carrelage au motif MESURÉ sur la photo (moteur/motif_photo.py) que la lecture contredit : elle dit une
    autre forme de carreaux, ou des carreaux nuancés là où la mesure n'a gardé qu'une couleur."""
    from moteur.matieres import CARRELAGE_PHOTO

    motif = (sol or {}).get("motif") or {}
    if not carreaux or (sol or {}).get("matiere") != CARRELAGE_PHOTO or not motif:
        return False
    if carreaux.get("pose") in POSES and motif.get("famille") != carreaux["pose"]:
        return True
    couleurs = sum(len(palette) for palette in (motif.get("palettes") or {}).values())
    return bool(carreaux.get("nuances")) and couleurs <= 1


def completer_les_sols(logement: dict, dits: dict[str, dict], journal=None) -> int:
    """Donne un sol aux pièces qui n'en ont pas (voir l'en-tête), en place ; rend le nombre de sols posés ou remplacés."""
    from moteur.matieres import CARRELAGE_PHOTO, SUR_MESURE

    dire = journal or (lambda s: None)
    pieces = logement.get("pieces") or []
    mesure = lambda p: str((p.get("sol") or {}).get("source", "")).startswith("brique photos")  # noqa: E731
    libre = lambda p: p.get("sol") is None or p["sol"].get("source") == "regle_par_defaut"  # noqa: E731
    seche = lambda p: p["id"].rsplit("_", 1)[0] in PIECES_SECHES  # noqa: E731
    mesurees = [p for p in pieces if mesure(p)]

    def le_plus_grand(candidates: list[dict]) -> dict | None:
        """La pièce dont le sol (même matière, même dessin) couvre la plus grande surface parmi les candidates."""
        surfaces: dict[str, float] = {}
        cle = lambda p: repr([p["sol"].get(k) for k in ("matiere", "parquet", "motif", "echelle")])  # noqa: E731
        for p in candidates:
            surfaces[cle(p)] = surfaces.get(cle(p), 0.0) + _aire(p["contour"])
        if not surfaces:
            return None
        gagnant = max(surfaces, key=surfaces.get)
        return max((p for p in candidates if cle(p) == gagnant), key=lambda p: _aire(p["contour"]))

    def copie(origine: dict, pourquoi: str) -> dict:
        return {**{k: v for k, v in origine["sol"].items() if k in GARDE and v is not None}, "statut": "ajoute",
                "confiance": round(0.8 * float(origine["sol"].get("confiance", 0.5)), 2),
                "source": f"même sol que {origine['id']} ({pourquoi})"}

    n = 0
    sol_des_pieces_seches = le_plus_grand([p for p in mesurees if seche(p)])
    for p in pieces:
        dit = dits.get(p["id"])
        sol = p.get("sol")
        if (sol or {}).get("statut") == "mesure":
            continue
        if libre(p) and dit and dit["famille"] in BOIS:
            origine = le_plus_grand([q for q in mesurees if _famille(q["sol"]) == dit["famille"]]) \
                or le_plus_grand([q for q in mesurees if _famille(q["sol"]) in BOIS])
            if origine is not None:
                p["sol"] = copie(origine, f"« {dit['famille']} » lu sur la photo, trop peu vu pour être mesuré")
                dire(f"{p['id']} : {p['sol']['source']}")
                n += 1
        elif (dit and dit["famille"] == "carreaux" and (dit.get("carreaux") or {}).get("matiere") in MATIERES and mesure(p)
              and sol.get("matiere") == CARRELAGE_PHOTO and sol.get("motif") and not contredit(sol, dit["carreaux"])
              and sol["motif"].get("matiere") != dit["carreaux"]["matiere"]):
            # un motif MESURÉ sur la photo garde son dessin et prend la matière dite (le grain de la base)
            sol["motif"] = {**sol["motif"], "matiere": dit["carreaux"]["matiere"]}
            dire(f"{p['id']} : carrelage mesuré, matière dite par la lecture ({dit['carreaux']['matiere']})")
            n += 1
        elif dit and dit["famille"] == "carreaux" and (
                libre(p) or (dit.get("carreaux") and mesure(p) and _famille(sol) == "carreaux"
                             and (sol.get("matiere") not in (CARRELAGE_PHOTO, SUR_MESURE) or contredit(sol, dit["carreaux"])))):
            avant = (sol or {}).get("matiere")
            c = dit.get("carreaux") or {}
            mesure_contredite = contredit(sol, c)
            if mesure_contredite:
                avant = f"motif mesuré « {sol['motif'].get('famille')} »"
            p["sol"] = {"matiere": CARRELAGE_PHOTO, "motif": fiche_du_carrelage(c, dit.get("couleur")), "statut": "ajoute",
                        "confiance": 0.5,
                        "source": "carrelage dit par la lecture des photos (" + (c.get("pose") or "carreaux") + ", "
                                  + ("couleur lue" if dit.get("couleur") else "couleur supposée")
                                  + (f" ; à la place de « {avant} »" if avant else " ; trop peu vu pour être mesuré") + ")"}
            if mesure_contredite and sol.get("sens") is not None:
                p["sol"]["sens"] = sol["sens"]  # la direction de la pose, elle, a bien été mesurée
            dire(f"{p['id']} : {p['sol']['source']}")
            n += 1
        elif libre(p) and not dit and seche(p) and sol_des_pieces_seches is not None:
            p["sol"] = copie(sol_des_pieces_seches, "pièce sans photo : le sol des pièces de vie")
            dire(f"{p['id']} : {p['sol']['source']}")
            n += 1
    return n
