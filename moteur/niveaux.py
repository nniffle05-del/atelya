"""Les NIVEAUX des sols d'après les photos (12/12/2026, NT devant la base d'app-006 : « il y a une sorte d'élévation entre
le fond de la pièce et le séjour […] un petit escalier. Celui-ci n'y est pas »).

Un plan dit rarement qu'une pièce est plus haute que sa voisine ; les photos, elles, montrent les marches. La lecture d'une
photo dit de combien de marches le sol de la pièce qu'elle montre est plus HAUT que celui de la pièce d'à côté (« marches »,
moteur/lecture_photos.py). Ici :
- marches_lues : ce que les photos disent, pièce par pièce ;
- poser_les_niveaux : la hauteur du sol de chaque pièce (Piece.niveau), et les portes et portes-fenêtres d'une pièce
  surélevée, qui partent de SON sol ;
- la maquette suit seule (moteur/geometrie.py : sol à sa hauteur, contremarche, marches ; moteur/habillage.py : plinthes,
  portes, meubles).
Le plafond ne bouge pas. Une seule règle pour tous les logements ; rien n'est réglé pour un logement."""
from __future__ import annotations

from moteur.lecture_photos import MARCHES_MAX  # au-delà, ce n'est plus une pièce surélevée mais un autre étage
BAIE_MIN_M = 1.60  # ce qu'il doit rester de hauteur à une porte-fenêtre dont le bas monte avec le sol
SOUS_LE_PLAFOND_M = 0.05  # le haut d'une ouverture reste à 5 cm au moins sous le plafond


def marches_lues(lecture: dict, releve: dict, logement: dict) -> dict[str, int]:
    """{id de pièce : nombre de marches dont son sol est plus haut que celui de la pièce voisine}, d'après la lecture des
    photos. La pièce d'une photo est celle qu'elle MONTRE (champ « piece » de la fiche des appareils), sinon celle où se
    tient son appareil (comme moteur.photos_lues.sols_lus). Plusieurs photos d'une même pièce : le nombre du milieu."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    ids = {p["id"] for p in logement["pieces"]}
    voix: dict[str, list[int]] = {}
    for nom, d in releve["cameras"].items():
        n = ((lecture["photos"].get(nom) or {}).get("sol") or {}).get("marches")
        if not n:
            continue
        pid = d.get("piece") if d.get("piece") in ids else None
        if pid is None:
            piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
            if piece is None:
                continue
            pid = piece["id"]
        voix.setdefault(pid, []).append(int(n))
    return {pid: sorted(v)[(len(v) - 1) // 2] for pid, v in voix.items()}


def poser_les_niveaux(logement: dict, marches: dict[str, int], journal=print) -> int:
    """Écrit dans le logement la hauteur du sol des pièces surélevées (« niveau », en mètres : HAUTEUR_DE_MARCHE par
    marche), et fait partir de ce sol les ouvertures qui partaient du niveau 0 : une porte garde sa hauteur (sous le
    plafond), une porte-fenêtre garde son HAUT (mesuré sur les photos ou aligné sur le plafond) tant qu'il lui reste
    BAIE_MIN_M. Rend le nombre de pièces surélevées. Refaire le calcul ne change rien (une ouverture déjà montée ne part
    plus de 0)."""
    from moteur.geometrie import HAUTEUR_DE_MARCHE, calculer_briques, pied_de_l_ouverture
    from moteur.logement import Logement

    hautes = 0
    for p in logement["pieces"]:
        n = min(int(marches.get(p["id"], 0)), MARCHES_MAX)
        if n >= 1:
            p["niveau"] = round(n * HAUTEUR_DE_MARCHE, 3)
            hautes += 1
            journal(f"niveaux : {p['id']} est plus haut de {n} marche(s) d'après les photos : son sol à {p['niveau']:.2f} m")
        else:
            p.pop("niveau", None)
    if not hautes:
        return 0
    modele = Logement.model_validate(logement)
    murs = {m.id: m for m in modele.murs}
    hsp = modele.hauteur_sous_plafond
    for brut, o in zip(logement["ouvertures"], modele.ouvertures):
        if o.allege > 1e-6:
            continue
        pied = pied_de_l_ouverture(murs[o.mur], o, modele)
        if pied <= 0:
            continue
        reste = o.hauteur - pied
        hauteur = reste if o.type != "porte" and reste >= BAIE_MIN_M else min(o.hauteur, hsp - SOUS_LE_PLAFOND_M - pied)
        brut["allege"], brut["hauteur"] = round(pied, 3), round(hauteur, 3)
        brut["source"] = f"{brut.get('source') or ''} ; pied monté de {pied:.2f} m avec le sol de sa pièce (marches)".lstrip(" ;")
        journal(f"niveaux : {o.id} ({o.type}) part du sol haut : de {pied:.2f} à {pied + hauteur:.2f} m")
    briques = calculer_briques(Logement.model_validate(logement))
    for b in briques:
        if b.id.startswith("marche__"):
            xs, ys = [x for x, _ in b.contour], [y for _, y in b.contour]
            journal(f"niveaux : une marche vers {b.element}, dessus à {b.z_haut:.2f} m, "
                    f"{max(xs) - min(xs):.2f} × {max(ys) - min(ys):.2f} m")
    fermes = sum(1 for b in briques if b.id.startswith("contremarche__") and b.id.endswith("_haut"))
    if not any(b.id.startswith("marche__") for b in briques):
        journal(f"niveaux : aucune marche posée ({fermes} bord(s) ouvert(s) fermé(s) par une contremarche)")
    return hautes


def meuble_sur_son_sol(dimensions, altitude: float, monte: float, hsp: float) -> tuple[list[float], float]:
    """(dimensions, bas) d'un meuble dans une pièce dont le sol est `monte` mètres plus haut : il monte avec son sol ; ce
    qui toucherait alors le plafond reste dessous : un meuble accroché (rosace, meuble haut) garde sa place, un meuble
    posé est raccourci. La même règle pour la maquette (moteur/habillage.py) et pour le juge (moteur/fidelite_photos.py)."""
    dims, bas = [float(v) for v in dimensions], float(altitude)
    if monte > 0:
        if bas + monte + dims[2] <= hsp + 1e-6:
            bas += monte
        elif bas <= 0.05:
            bas, dims[2] = monte, max(0.05, hsp - monte)
    return dims, bas


def monter_les_appareils(fiche: dict, logement: dict) -> dict[str, float]:
    """Un appareil se tient sur le sol de SA pièce : sa hauteur « z », calée sur les photos, se compte depuis ce sol (comme
    l'altitude d'un meuble). Pour REGARDER la maquette depuis lui (vues rendues, juge, réglage des sols), il monte avec le
    sol de la pièce où il se tient. Change la fiche EN PLACE (à faire sur la fiche des vues rendues, jamais sur la fiche
    calée, qui sert aux mesures) : chaque appareil monté reçoit une NOUVELLE caméra (celle de la fiche calée, qui peut être
    le même objet, n'est pas touchée) et la marque « niveau_du_sol », qui empêche de le monter deux fois. Rend {photo :
    hauteur ajoutée}."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    montes = {}
    for nom, d in fiche.get("cameras", {}).items():
        if not d.get("camera") or d.get("niveau_du_sol"):
            continue
        piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
        haut = float((piece or {}).get("niveau") or 0.0)
        if haut > 0:
            d["camera"] = {**d["camera"], "z": round(float(d["camera"]["z"]) + haut, 4)}
            d["niveau_du_sol"] = haut
            montes[nom] = haut
    return montes


AU_PIED_DES_MURS_M = 0.25  # le sol d'une pièce va, pour le regard, jusqu'à l'axe de ses murs (un demi-mur épais au plus)


def toucher_le_sol(logement: dict, x: float, y: float, z: float, dx, dy, dz):
    """Le long de chaque regard parti de (x, y, z) dans la direction (dx, dy, dz), la distance où il touche le SOL : le sol
    d'une pièce surélevée s'il l'atteint à sa hauteur (dans la pièce, ou au pied de ses murs : à AU_PIED_DES_MURS_M de son
    contour au plus, hors de toute autre pièce), sinon le sol courant (hauteur 0). inf pour un regard qui ne descend pas.
    Sans pièce surélevée : −z / dz, comme toujours."""
    import numpy as np

    from moteur.sol_a_plat import dans_polygone

    dx, dy, dz = (np.asarray(v, float) for v in (dx, dy, dz))
    descend = dz < -1e-6
    pente = np.where(descend, dz, -1.0)
    t = np.where(descend, -z / pente, np.inf)
    pieces = logement.get("pieces", [])
    for p in pieces:
        haut = float(p.get("niveau") or 0.0)
        if haut <= 0 or z <= haut:
            continue
        t_haut = np.where(descend, (haut - z) / pente, 0.0)
        X, Y = x + t_haut * dx, y + t_haut * dy
        pres = np.zeros(np.shape(X), bool)
        for ex in (-AU_PIED_DES_MURS_M, 0.0, AU_PIED_DES_MURS_M):
            for ey in (-AU_PIED_DES_MURS_M, 0.0, AU_PIED_DES_MURS_M):
                pres |= dans_polygone(X + ex, Y + ey, p["contour"])
        ailleurs = np.zeros(np.shape(X), bool)
        for autre in pieces:
            if autre is not p:
                ailleurs |= dans_polygone(X, Y, autre["contour"])
        t = np.where(descend & pres & ~ailleurs, t_haut, t)
    return t
