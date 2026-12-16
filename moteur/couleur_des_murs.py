"""LA COULEUR DES MURS PEINTS RÉGLÉE À L'IMAGE (11/12/2026).

Pourquoi : un mur de couleur sortait plus clair et plus délavé dans la maquette que sur la photo. Mesuré sur la référence n58 :
le mur rouge brique de la salle d'eau d'app-001 vaut (180, 82, 67) sur la photo et (226, 164, 151), rose saumon, dans la
maquette ; le bleu canard d'app-005 (48, 79, 100) sort (76, 113, 130). Trois causes s'ajoutent :
1. la peinture est calculée « par rapport au blanc » de la photo (moteur/murs_photos.albedo) : quand ce blanc est à l'ombre
   (180 sur 255 dans cette salle d'eau), le mur est posé presque deux fois trop clair ;
2. l'image de Blender ramène les couleurs vives et claires vers le blanc (sa « pellicule ») ;
3. dans une petite pièce colorée, le réglage de l'appareil (balance des blancs) prend le reflet du mur sur les surfaces
   blanches pour une dominante et la retire : le mur perd encore de sa couleur.

Comment : comme pour les sols (moteur/calibrage_sols.py) et le blanc des murs (moteur/blanc_vise.py), on règle À L'IMAGE.
L'étape « murs » garde, pour chaque pan peint, ce que chaque photo en MONTRE (`couleurs_vues` : les pixels au point désigné
par la lecture). À l'étape qui règle les sols (outils/atelya/regler_sols.py), la maquette vide est rendue depuis la place de
chaque photo ; des points posés sur le pan (hors portes et fenêtres) sont lus sur l'image. Le repère est le BLANC DES MURS,
lu aux mêmes points sur la photo et sur l'image de la maquette (moteur/blanc_vise.rapports_d_une_vue) : le pan doit être, à
côté des murs blancs de la maquette, ce qu'il est à côté des murs blancs sur sa photo :
    couleur à montrer = pixels de la photo × (blanc des murs de l'image / blanc des murs de la photo).
Une photo sans mur blanc mesurable (une salle d'eau toute en couleur) prend le rapport médian des autres photos du logement
(1 quand la maquette a le blanc des photos : le pan montre alors la couleur même de la photo). La peinture est corrigée d'un
tour à l'autre jusque-là, la correction agrandie d'autant que l'image la suit vraiment (mesuré entre deux tours). Un pan
qu'aucune image ne montre assez garde sa peinture de départ.
(Écartés : viser tels quels les pixels de la photo — sur une photo sombre, un mur gris clair, 167 à côté d'un blanc à 182,
deviendrait gris moyen dans une maquette dont les blancs sont à 205 ; et se fier au « blanc » montré par la lecture : sur les
trois photos regardées le 11/12 il était à l'ombre, 180 à 190 quand les blancs éclairés de la photo sont à 215 et plus.)

LES FAÏENCES ET CARRELAGES MURAUX UNIS (matière « carrelage_sur_mesure », 11/12/2026) se règlent de même : leur couleur
venait du même calcul « par rapport au blanc » (la faïence beige de la salle d'eau d'app-001, (169, 160, 150) sur la photo,
sortait presque blanche, (211, 207, 201)). La couleur du carreau est corrigée, son joint suit (moteur/carrelage_sur_mesure.fiche).

    pans_peints(logement)                     → {clé: [pans du même mur peint]}
    mesurer(logement, vues, groupes)          → {clé: {"couleur" (lumière linéaire), "points", "vues"}}
    cible(pans, blancs des vues)              → la couleur que l'image doit montrer (lumière linéaire)
    corriger(peinture, depart, vu, cible, g)  → la peinture du tour suivant (lumière linéaire)
    poser(pans, peinture, note)               → écrit la couleur (0 à 255) dans les pans
"""
from __future__ import annotations

import numpy as np

from moteur.blanc_des_murs import points_des_murs
from moteur.blanc_vise import POINTS_MIN as VUE_SURE
from moteur.blanc_vise import _lire
from moteur.sol_a_plat import visibles_depuis
from moteur.teinte_photo import lineaire

POINTS_MIN = 40      # points d'un mur peint lus sur les images, toutes vues réunies, en dessous desquels il n'est pas réglé
PAS_M = 0.08         # un point tous les 8 cm le long du pan …
PAS_Z = 0.12         # … et tous les 12 cm en hauteur
BORD = 0.12          # on reste à cette distance du bas et du haut du pan (plinthe, corniche, bord d'une crédence)
TOLERANCE = 0.06     # écart relatif (par couleur) sous lequel un mur est réglé (comme les sols)
GAIN = 0.7           # au premier tour : l'image change de (changement de peinture) ^ 0,7
GAINS = (0.3, 1.5)   # le gain mesuré entre deux tours est tenu dans ces bornes
PEINTURE = (0.004, 0.85)   # aucune peinture n'est plus noire ni plus blanche que cela (lumière linéaire, par canal)
DU_DEPART = (0.05, 3.0)    # de combien la peinture peut s'écarter de celle de départ, par canal, tous tours cumulés
RAPPORT = (0.6, 1.7)       # le rapport des blancs (image / photo) d'une vue est tenu dans ces bornes (une vue mal mesurée)
# LA TEINTE EST CELLE DE LA PHOTO (12/12/2026). Le réglage peut éclaircir, foncer, aviver ou éteindre une peinture ; il ne peut
# pas lui donner une AUTRE teinte. Vu dans l'essai n68 (salle d'eau d'app-001) : un mur de carreaux beige-gris, à l'ombre à
# côté d'un mur rouge brique, sort rosé à l'image (le reflet du mur rouge) ; pour le ramener au gris de la photo, le réglage
# l'avait peint TURQUOISE (178, 237, 230), et il sortait bleu-vert depuis toute autre place. La lumière vient du moteur :
# on ne peint pas dans un mur le contraire d'un reflet (CLAUDE.md § 0, « matières à plat »).
# La teinte de référence est celle de la couleur VISÉE (ce que la photo montre du mur, ramené au blanc de l'image), pas celle
# de la peinture de départ : butée au blanc, celle-ci peut avoir perdu sa teinte (carreaux rosés de la salle d'eau d'app-005,
# partis de (237, 237, 234)).
HORS_TEINTE = 0.30         # la part de couleur à côté de la teinte visée : au plus 30 % de la part qui la suit …
NEUTRE = 0.03              # … ou 3 % de la clarté de la peinture (une peinture presque grise peut se teinter d'autant)
SATURATION = 2.0           # et jamais plus de 2 fois plus vive que la couleur visée, à clarté égale


def ecran(lin) -> list[int]:
    """De la lumière linéaire (0 à 1) aux valeurs d'écran (0 à 255)."""
    c = np.clip(np.asarray(lin, float), 0.0, 1.0)
    return [int(round(255 * float(v))) for v in np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)]


REGLEES = ("peinture", "carrelage_sur_mesure")  # les matières d'une seule couleur, qui se règle à l'image


def pans_peints(logement: dict) -> dict[str, list[dict]]:
    """Les pans peints (ou carrelés d'un carreau uni) dont des photos montrent la couleur (`couleurs_vues`), réunis par mur :
    même pièce, même matière, mêmes photos, même couleur vue."""
    groupes: dict[str, list[dict]] = {}
    for p in logement.get("pieces", []):
        for r in p.get("revetements") or []:
            matiere = r.get("matiere", "peinture")
            if matiere in REGLEES and r.get("couleur") and r.get("couleurs_vues") and (matiere == "peinture" or r.get("carrelage")):
                vues = " ".join(f"{v['photo']}:{','.join(str(int(c)) for c in v['couleur'])}" for v in r["couleurs_vues"])
                groupes.setdefault(f"{p['id']}|{vues}" + ("" if matiere == "peinture" else " (carreaux)"), []).append(r)
    return groupes


def piece_de(cle: str) -> str:
    return cle.split("|")[0]


def points_d_un_pan(logement: dict, piece: dict, pan: dict) -> np.ndarray:
    """Points 3D (N, 3) sur la face du pan, hors portes et fenêtres, à l'écart de ses bords haut et bas."""
    base = points_des_murs(logement, piece, PAS_M)
    if not len(base):
        return np.zeros((0, 3))
    xy = np.unique(np.round(base[:, :2], 4), axis=0)
    a, b = np.asarray(pan["de"], float), np.asarray(pan["a"], float)
    e = b - a
    longueur = float(np.linalg.norm(e))
    if longueur < 1e-6:
        return np.zeros((0, 3))
    t = (xy - a) @ e / longueur
    d = np.abs(e[0] * (xy[:, 1] - a[1]) - e[1] * (xy[:, 0] - a[0])) / longueur
    xy = xy[(t >= 0.03) & (t <= longueur - 0.03) & (d < 0.05)]
    haut = float(pan.get("haut") or logement.get("hauteur_sous_plafond", 2.5))
    zs = np.arange(float(pan.get("bas") or 0.0) + BORD, haut - BORD + 1e-9, PAS_Z)
    if not len(xy) or not len(zs):
        return np.zeros((0, 3))
    return np.array([(x, y, z) for x, y in xy for z in zs], float)


def mesurer(logement: dict, vues: list[dict], groupes: dict[str, list[dict]]) -> dict[str, dict]:
    """La couleur de chaque mur peint SUR LES IMAGES de la maquette. `vues` : [{"piece", "cam" (appareil à la taille de
    l'image), "image" (RGB 0-255)}]. Seules les vues prises dans la pièce du mur comptent. Rend, par mur assez vu :
    {"couleur": médiane en lumière linéaire, "points", "vues"}."""
    pieces = {p["id"]: p for p in logement.get("pieces", [])}
    sortie = {}
    for cle, pans in groupes.items():
        piece = pieces.get(piece_de(cle))
        if piece is None:
            continue
        pts = [points_d_un_pan(logement, piece, r) for r in pans]
        pts = np.vstack([p for p in pts if len(p)]) if any(len(p) for p in pts) else np.zeros((0, 3))
        if not len(pts):
            continue
        couleurs, n_vues = [], 0
        for v in vues:
            if v["piece"] != piece["id"]:
                continue
            cam = v["cam"]
            vus = pts[visibles_depuis(pts[:, 0], pts[:, 1], (float(cam[0]), float(cam[1])), piece["contour"])]
            lus = [c for c in _lire(v["image"], cam, vus) if c is not None]
            if lus:
                couleurs += lus
                n_vues += 1
        if len(couleurs) >= POINTS_MIN:
            sortie[cle] = {"couleur": np.median(np.array(couleurs, float), axis=0), "points": len(couleurs), "vues": n_vues}
    return sortie


def peinture(pans: list[dict]) -> np.ndarray:
    """La peinture posée sur ce mur, en lumière linéaire."""
    return lineaire(np.asarray(pans[0]["couleur"], float))


CLARTE = np.array([0.2126, 0.7152, 0.0722])  # la part de chaque couleur dans la clarté (lumière linéaire)


def rapports_des_blancs(mesures: dict[str, dict]) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Pour chaque vue mesurée (moteur/blanc_vise.rapports_d_une_vue, par nom de photo) : le blanc des murs de l'image divisé
    par celui de la photo (lumière linéaire), tenu dans RAPPORT ; et le rapport du logement (1 sans vue), pris sur les vues
    qui ont assez de mur blanc pour compter (VUE_SURE points ; à défaut, sur toutes).
    LA TEINTE DU LOGEMENT, LA CLARTÉ DE LA VUE (15/12/2026) : chaque rapport garde la clarté de sa vue (l'exposition change
    d'une photo à l'autre) mais prend la teinte médiane des vues du logement. Pourquoi : les quelques dizaines de points de
    « mur blanc » d'une vue tombent parfois sur une surface qui n'est pas blanche. Vu dans l'essai n87, app-002 photo 09 :
    depuis l'appareil réglé par NT, ils tombent sur un mur crème à l'ombre et sur des carreaux crème ; le rapport de la vue
    tirait vers le bleu (bleu / rouge 1,32, quand les autres vues du logement sont entre 0,89 et 1,07) et les carreaux crème
    de la cuisine sortaient bleu pâle (223, 231, 250). Une dominante de tout le logement (photos toutes chaudes) reste
    corrigée."""
    if not mesures:
        return {}, np.ones(3)
    bruts = {nom: np.asarray(m["blanc_rendu"], float) / np.maximum(np.asarray(m["blanc_photo"], float), 1e-4)
             for nom, m in mesures.items()}
    sures = [nom for nom, m in mesures.items() if m.get("points", VUE_SURE) >= VUE_SURE] or list(bruts)
    clarte = {nom: max(float(r @ CLARTE), 1e-6) for nom, r in bruts.items()}
    teinte = np.median(np.array([bruts[nom] / clarte[nom] for nom in sures]), axis=0)
    teinte = teinte / max(float(teinte @ CLARTE), 1e-6)
    rapports = {nom: np.clip(clarte[nom] * teinte, *RAPPORT) for nom in bruts}
    return rapports, np.clip(float(np.median([clarte[nom] for nom in sures])) * teinte, *RAPPORT)


def cible(pans: list[dict], rapports: dict[str, np.ndarray], rapport_du_logement) -> np.ndarray:
    """La couleur que l'image de la maquette doit montrer pour ce mur (lumière linéaire) : ce que chaque photo en montre,
    ramené au blanc des murs de l'image (rapport de la vue, sinon celui du logement) ; la médiane des photos."""
    vues = [lineaire(np.asarray(v["couleur"], float)) * rapports.get(v["photo"], np.asarray(rapport_du_logement, float))
            for v in pans[0]["couleurs_vues"]]
    return np.median(np.array(vues, float), axis=0)


def ecart(vu, vise) -> float:
    """Le plus grand écart relatif entre la couleur vue et la couleur visée (0,05 = 5 %)."""
    return float(np.max(np.abs(np.log(np.maximum(vu, 1e-4) / np.maximum(vise, 1e-4)))))


def gain_mesure(peinture_avant, vu_avant, peinture_, vu) -> np.ndarray:
    """De combien l'image a suivi la peinture entre deux tours, couleur par couleur (en logarithme) ; GAIN là où la peinture
    a trop peu changé pour le dire ; tenu dans GAINS."""
    dp = np.log(np.maximum(peinture_, 1e-4) / np.maximum(peinture_avant, 1e-4))
    dv = np.log(np.maximum(vu, 1e-4) / np.maximum(vu_avant, 1e-4))
    franc = np.abs(dp) > 0.05
    return np.clip(np.where(franc, dv / np.where(franc, dp, 1.0), GAIN), *GAINS)


def garder_la_teinte(peinture_, vise) -> np.ndarray:
    """La peinture ramenée à la TEINTE de la couleur visée (lumière linéaire). Sa couleur (ce qui dépasse de son gris moyen)
    est séparée en deux parts : celle qui suit la couleur visée (plus vive ou plus éteinte qu'elle : gardée, jamais retournée
    en sa couleur opposée, ni plus de SATURATION fois plus vive qu'elle) et celle qui s'en écarte (une autre teinte : tenue
    sous HORS_TEINTE de la première, ou NEUTRE de la clarté). Sa clarté ne change pas."""
    p, v = np.asarray(peinture_, float), np.asarray(vise, float)
    gris, gris_v = float(p.mean()), float(v.mean())
    couleur, couleur_v = p - gris, v - gris_v
    norme = float(couleur_v @ couleur_v)
    le_long = float(couleur @ couleur_v) / norme if norme > 1e-12 else 0.0
    a_cote = couleur - le_long * couleur_v
    suit = min(max(le_long, 0.0), SATURATION * gris / max(gris_v, 1e-6)) * couleur_v
    permis, ecart_ = max(HORS_TEINTE * float(np.linalg.norm(suit)), NEUTRE * gris), float(np.linalg.norm(a_cote))
    if ecart_ > permis:
        a_cote = a_cote * (permis / ecart_)
    return gris + suit + a_cote


def corriger(peinture_, depart, vu, vise, gain=GAIN) -> np.ndarray:
    """La peinture du tour suivant : × (visé / vu) ^ (1 / gain), tenue près de celle de départ (DU_DEPART), à la TEINTE de
    la couleur visée (garder_la_teinte) et dans ce qu'une peinture peut être (PEINTURE). Demandée plus claire qu'une peinture ne peut l'être,
    elle s'arrête à la plus claire EN GARDANT SA TEINTE (les trois couleurs baissées ensemble) : butées une à une, elles
    finissaient toutes au même blanc et un carrelage beige sortait gris (essai n60, salle d'eau d'app-002 : [237, 237, 237]
    dès le deuxième tour)."""
    p, d = np.asarray(peinture_, float), np.asarray(depart, float)
    p = p * (np.maximum(vise, 1e-4) / np.maximum(vu, 1e-4)) ** (1.0 / np.asarray(gain, float))
    p = np.clip(p, d * DU_DEPART[0], d * DU_DEPART[1])
    p = garder_la_teinte(p, vise)
    if float(p.max()) > PEINTURE[1]:
        p = p * (PEINTURE[1] / float(p.max()))
    return np.clip(p, *PEINTURE)


def poser(pans: list[dict], peinture_, note: str | None = None) -> None:
    """La peinture (lumière linéaire) écrite dans tous les pans du mur ; `note` s'ajoute une fois à leur source."""
    couleur = ecran(peinture_)
    for r in pans:
        r["couleur"] = list(couleur)
        if r.get("carrelage"):  # un carreau uni : sa couleur, et son joint qui la suit (un peu plus sombre qu'elle)
            from moteur import carrelage_sur_mesure as csm

            r["carrelage"] = csm.fiche(**{**{k: v for k, v in r["carrelage"].items() if k != "couleur_joint"}, "couleur": list(couleur)})
        if note and note not in str(r.get("source") or ""):
            r["source"] = (str(r.get("source") or "") + " ; " + note).lstrip(" ;")
