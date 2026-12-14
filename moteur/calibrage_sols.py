r"""LA COULEUR DE CHAQUE SOL RÉGLÉE À L'IMAGE, DANS BLENDER (7/12/2026 ; remplace le réglage d'après un film du 2/12/2026).

Pourquoi : depuis le 3/12 tout se juge dans Blender, et la base se juge VIDE, à côté de chaque photo (NT, 6/12). Trois mesures
du 6 et du 7/12 sur les cinq logements :
- le réglage d'après l'ancien film Unreal aidait là où la lumière du film ressemblait à celle de Blender et nuisait ailleurs
  (sans lui : sols de la maison +11, d'app-001 −10) ; il réglait PAR PIÈCE, d'où un même parquet de deux couleurs ;
- la couleur du sol MESURÉE SUR LES PIXELS des photos est trop piégée pour servir de cible : reflets de fenêtres (un même
  parquet va de [97, 67, 36] à [249, 239, 228] d'une photo à l'autre), linge et murs blancs pris dans la mise à plat, et
  surtout le tri « un parquet est orangé » qui, sur un parquet très clair (app-005), ne gardait que des pieds de meubles et
  des ombres : parquet deux fois trop foncé ;
- un seul réglage « images plus vives » pour tout Blender ne fait pas monter la note : l'erreur est propre à chaque parquet.

Comment :
1. LA CIBLE vient de LA LECTURE des photos (moteur/lecture_photos.py, « sol_couleur ») : la couleur du sol telle qu'on la voit
   sur une image normalement exposée, hors reflets et ombres, [r, v, b] de 0 à 255 ; le lecteur donne la même couleur aux
   pièces qui ont le même bois. Par sol (pièce ou zone), la médiane de ses photos.
2. LA MESURE se fait dans la maquette VIDE, rendue depuis la place de chaque photo (outils/atelya/regler_sols.py) : le sol y
   est repéré d'après le PLAN (aucun meuble, aucun tapis à écarter) ; par PARQUET (même matière, même dessin, même teinte de
   départ : c'est un seul matériau de la maquette), la médiane de ses points sur toutes les vues.
3. LE RÉGLAGE : teinte × (cible / mesure) ^ (1 / gain), borné ; on refait l'image ; la teinte gardée est celle d'un tour
   MESURÉ, le plus proche de la cible (jamais une correction non vérifiée : leçon du 17/11, moteur/blender/regler_teintes.py).
   Le « gain » dit de combien l'image suit la teinte : bien moins que 1, parce que Blender expose chaque image d'après ses
   murs (un sol plus clair éclaire les murs, l'exposition baisse) et que sa pellicule (AgX) tasse les clairs. Mesuré le
   7/12 sur app-005 : teinte × 1,55 → image × 1,21 seulement. Au premier tour on prend GAIN ; ensuite le gain MESURÉ entre
   les deux derniers tours, couleur par couleur.
Une image où l'on voit trop peu de blanc (BLANC_SUR) ne sert pas : son développement n'est pas sûr ; un sol vu seulement
sur de telles images garde sa teinte de départ. Les pièces du même parquet qu'aucune photo ne montre suivent. Au retour du film (chantier 53), la même cible servira à
régler les sols dans Unreal.
"""
from __future__ import annotations

import json

import numpy as np

VERSION = "0.2.0"
GAIN = 0.6  # au premier tour : l'image change de (changement de teinte) ^ 0,6
GAINS = (0.25, 1.0)  # le gain mesuré entre deux tours est tenu dans ces bornes
# de combien la teinte peut s'écarter de celle calculée sur la photo, par canal, tous tours cumulés. (14/12/2026, choix de NT
# devant les images de l'essai n79 : 0,33 → 0,12) : à 0,33 le point de Hongrie d'app-001 restait ROSE au lieu du doré de la
# photo ; le juge, lui, préférait l'ancienne limite pour la chambre d'app-004 (sol −0,4 au total : chantier 95)
BORNES = (0.12, 3.0)
TEINTE = (0.02, 4.0)  # les bornes du format (moteur/logement.py, Sol.teinte)
TOLERANCE = 0.06  # écart relatif (par couleur) sous lequel un sol est réglé
POINTS_MIN = 150  # points de sol d'un parquet, toutes vues réunies, en dessous desquels il n'est pas mesuré
PAS = 4  # un point de l'image tous les 4 pixels
BLANC_SUR = 0.20  # une image où les murs et plafonds blancs couvrent moins que cette part n'est pas utilisée (même seuil que
# moteur/blender/rendre.PART_DE_BLANC_SURE) : son exposition et sa balance des blancs, réglées sur ce peu de blanc, ne sont
# pas sûres. Salle d'eau d'app-001 (7/12, essai n10) : 13 % de blanc rosi par un mur rouge, image bleue, et le carrelage
# gris « réglé » sur elle sortait BRUN dans la maquette meublée.
EXPOSITION_AU_BOUT = 8.99  # exposition au maximum (moteur/blender/rendre.EXPOSITION_MAX = 9) : l'image est restée trop sombre,
# sa couleur ne se mesure pas (pièce sans fenêtre, 7/12/2026)


def lineaire(c) -> np.ndarray:
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def famille_du_sol(sol: dict) -> str:
    """La famille (lames, point_de_hongrie, batons_rompus, carreaux) d'un sol du logement."""
    from moteur.matieres import SUR_MESURE, sorte

    matiere = str(sol.get("matiere") or "")
    if matiere == SUR_MESURE:
        return str((sol.get("parquet") or {}).get("pose") or "lames")
    if matiere == "carrelage_photo" or sorte(matiere) == "carrelage":
        return "carreaux"
    return "point_de_hongrie" if "hongrie" in matiere else "batons_rompus" if "batons" in matiere else "lames"


def cle_du_parquet(sol: dict) -> str:
    """Deux sols de même clé sont le même matériau de la maquette : même matière, même dessin, même teinte de départ."""
    return json.dumps([sol.get("matiere"), sol.get("parquet"), sol.get("motif"), sol.get("echelle"), sol.get("teinte")],
                      sort_keys=True, ensure_ascii=False)


def sols_du_logement(logement: dict) -> list[tuple[str, int | None, dict]]:
    """Chaque sol décidé du logement : (pièce, n° de zone ou None pour le sol principal, le sol lui-même)."""
    sortie = []
    for p in logement.get("pieces") or []:
        if p.get("sol"):
            sortie.append((p["id"], None, p["sol"]))
        for k, z in enumerate(p.get("zones_sol") or []):
            if z.get("sol"):
                sortie.append((p["id"], k, z["sol"]))
    return sortie


def parquets(logement: dict) -> dict[str, list[dict]]:
    """{clé du parquet : ses sols (les objets du logement eux-mêmes)}. À appeler AVANT tout réglage (la clé porte la teinte)."""
    groupes: dict[str, list[dict]] = {}
    for _, _, sol in sols_du_logement(logement):
        groupes.setdefault(cle_du_parquet(sol), []).append(sol)
    return groupes


def cibles(lecture: dict, releve: dict, logement: dict) -> dict[int, np.ndarray]:
    """{id(sol) : la couleur visée, en lumière linéaire} d'après la lecture des photos : la couleur dite pour le sol de la
    photo va au sol de la MÊME famille dans la pièce que la photo montre (sol principal, sinon zone) ; « couleur_autre » au
    sol de l'autre famille. Médiane des photos, canal par canal."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    pieces = {p["id"]: p for p in logement.get("pieces") or []}
    voix: dict[int, list] = {}
    for nom, d in releve["cameras"].items():
        lu = (lecture.get("photos", {}).get(nom) or {}).get("sol") or {}
        pid = d.get("piece") if d.get("piece") in pieces else None
        if pid is None:
            piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
            pid = piece["id"] if piece is not None else None
        if pid is None:
            continue
        candidats = [s for p, _, s in sols_du_logement(logement) if p == pid]
        for famille, couleur in ((lu.get("famille"), lu.get("couleur")), (lu.get("autre_famille"), lu.get("couleur_autre"))):
            if not couleur or not candidats:
                continue
            memes = [s for s in candidats if famille_du_sol(s) == famille]
            if not memes and famille == lu.get("famille") and pieces[pid].get("sol"):
                memes = [pieces[pid]["sol"]]  # la famille posée n'est pas celle qui est lue : la couleur reste celle du sol de la pièce
            for s in memes:
                voix.setdefault(id(s), []).append(lineaire(np.asarray(couleur, float) / 255.0))
    return {k: np.median(np.array(v), axis=0) for k, v in voix.items()}


def cibles_par_parquet(groupes: dict[str, list[dict]], cibles_: dict[int, np.ndarray]) -> dict[str, np.ndarray]:
    sortie = {}
    for cle, sols in groupes.items():
        vues = [cibles_[id(s)] for s in sols if id(s) in cibles_]
        if vues:
            sortie[cle] = np.median(np.array(vues), axis=0)
    return sortie


def sol_vu(logement: dict, cam, largeur: int, hauteur: int, pas: int = PAS):
    """Les points de l'image (un tous les `pas` pixels) où le regard touche le SOL d'après le plan : (u, v, X, Y) en pixels et
    en mètres. Un mur plein cache ce qui est derrière lui ; ce qu'on voit par une porte ou une fenêtre n'est pas compté."""
    from moteur.camera_photo import axes
    from moteur.note_d_ensemble import carte_du_fond

    carte = carte_du_fond(logement, cam, largeur, hauteur, pas)
    x, y, z, cap, tangage, f, u0, v0 = (float(c) for c in cam)
    vue, droite, haut = axes(cap, tangage)
    us, vs = np.arange(pas / 2, largeur, pas), np.arange(pas / 2, hauteur, pas)
    U, V = np.meshgrid(us, vs)
    d = vue[None, None, :] + ((U - u0) / f)[..., None] * droite[None, None, :] - ((V - v0) / f)[..., None] * haut[None, None, :]
    from moteur.niveaux import toucher_le_sol

    sol = (carte == -2) & (d[..., 2] < -1e-6)
    t = toucher_le_sol(logement, x, y, z, d[..., 0][sol], d[..., 1][sol], d[..., 2][sol])
    return U[sol], V[sol], x + t * d[..., 0][sol], y + t * d[..., 1][sol]


def parquet_de_chaque_point(logement: dict, X: np.ndarray, Y: np.ndarray, groupes: dict[str, list[dict]] | None = None) -> list[str | None]:
    """La clé du parquet sous chaque point du sol (None : pièce sans sol décidé, ou hors des pièces). Une zone prime sur le sol
    de sa pièce ; de deux zones qui se recouvrent, la dernière posée. `groupes` (rendu par parquets() AVANT tout réglage) :
    les clés restent celles du départ même quand la teinte des sols a changé depuis."""
    from moteur.sol_a_plat import dans_polygone

    cle_de = {id(s): cle for cle, sols in (groupes or {}).items() for s in sols}
    cle_du = (lambda s: cle_de.get(id(s))) if groupes is not None else cle_du_parquet
    sortie: list[str | None] = [None] * len(X)
    for p in logement.get("pieces") or []:
        dans = dans_polygone(X, Y, p["contour"])
        if not dans.any():
            continue
        cles = np.full(len(X), -1)
        noms: list[str] = []
        if p.get("sol"):
            noms.append(cle_du(p["sol"]))
            cles[dans] = 0
        for z in p.get("zones_sol") or []:
            if not z.get("sol"):
                continue
            noms.append(cle_du(z["sol"]))
            cles[dans & dans_polygone(X, Y, z["contour"])] = len(noms) - 1
        for i in np.nonzero(cles >= 0)[0]:
            sortie[i] = noms[cles[i]]
    return sortie


def _dominante(pixels: np.ndarray) -> np.ndarray:
    """Les points proches de la couleur dominante (un meuble de cuisine, une baignoire, une tache de soleil écartés)."""
    import cv2

    L = cv2.cvtColor(pixels.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
    ecart = np.linalg.norm(L - np.median(L, 0), axis=1)
    return pixels[ecart <= 2.0 * max(float(np.median(ecart)), 1.0)]


def mesurer(logement: dict, vues: list[tuple], groupes: dict[str, list[dict]] | None = None) -> dict[str, dict]:
    """{clé du parquet : {"couleur": [r, v, b] linéaire, "points": n, "vues": n}} mesuré sur les images de la maquette vide.
    `vues` : [(caméra (x, y, z, cap, tangage, f, u0, v0), largeur, hauteur de la photo, image RVB du rendu)] ; le rendu peut
    être plus petit que la photo (même cadre). `groupes` : voir parquet_de_chaque_point (obligatoire dès qu'une teinte a été
    changée depuis parquets())."""
    par_cle: dict[str, list] = {}
    nombre: dict[str, int] = {}
    for cam, largeur, hauteur, rendu in vues:
        U, V, X, Y = sol_vu(logement, cam, largeur, hauteur)
        if not len(U):
            continue
        h, w = rendu.shape[:2]
        colonnes = np.clip((U * w / largeur).astype(int), 0, w - 1)
        lignes = np.clip((V * h / hauteur).astype(int), 0, h - 1)
        pixels = rendu[lignes, colonnes, :3]
        cles = np.array([c or "" for c in parquet_de_chaque_point(logement, X, Y, groupes)])
        for cle in set(cles.tolist()) - {""}:
            par_cle.setdefault(cle, []).append(pixels[cles == cle])
            nombre[cle] = nombre.get(cle, 0) + 1
    sortie = {}
    for cle, morceaux in par_cle.items():
        pixels = np.concatenate(morceaux)
        if len(pixels) < POINTS_MIN:
            continue
        garde = _dominante(pixels)
        sortie[cle] = {"couleur": np.median(lineaire(garde / 255.0), axis=0), "points": int(len(pixels)), "vues": nombre[cle]}
    return sortie


def ecart(vu, cible) -> float:
    """Le plus grand écart relatif entre la couleur vue et la couleur visée (0,05 = 5 %)."""
    return float(np.max(np.abs(np.log(np.maximum(vu, 1e-4) / np.maximum(cible, 1e-4)))))


def ecart_a_l_oeil(vu, cible) -> float:
    """L'écart entre la couleur vue et la couleur visée (lumière linéaire) TEL QUE L'ŒIL LE VOIT : la distance CIELAB, la
    clarté comptée à demi (la mesure de la note d'ensemble : l'éclairage de la maquette n'est pas celui de la photo). Sert à
    CHOISIR, entre les tours mesurés, celui qui ressemble le plus à la photo. Pourquoi pas `ecart` (le plus grand écart d'une
    couleur, qui reste le critère d'arrêt) : une couleur en BUTÉE y pèse seule et autant à tous les tours (le bleu d'un
    parquet que la borne de la teinte arrête : n60, le parquet du séjour d'app-001 gardé 5 % trop rouge parce que le premier
    tour mesuré gagnait) ; et une teinte juste mais un peu sombre y perd contre un gris plus clair (une faïence beige qui ne
    peut pas être aussi claire que sur la photo)."""
    from moteur.note_d_ensemble import ecart_de_couleur

    def a_l_ecran(c) -> np.ndarray:
        c = np.clip(np.asarray(c, float), 0.0, 1.0)
        return 255.0 * np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0.0031308) ** (1 / 2.4) - 0.055)

    return ecart_de_couleur(a_l_ecran(vu), a_l_ecran(cible))


def gain_mesure(teinte_avant, vu_avant, teinte, vu) -> np.ndarray:
    """De combien l'image a suivi la teinte entre deux tours, couleur par couleur (1 : autant ; 0,5 : moitié moins, en
    logarithme) ; GAIN là où la teinte a trop peu changé pour le dire ; tenu dans GAINS."""
    dt = np.log(np.maximum(teinte, 1e-4) / np.maximum(teinte_avant, 1e-4))
    dv = np.log(np.maximum(vu, 1e-4) / np.maximum(vu_avant, 1e-4))
    franc = np.abs(dt) > 0.05
    return np.clip(np.where(franc, dv / np.where(franc, dt, 1.0), GAIN), *GAINS)


def corriger(teinte, depart, vu, cible, gain=GAIN) -> np.ndarray:
    """La teinte du tour suivant : × (cible / vu) ^ (1 / gain), sans jamais s'écarter de plus que BORNES de la teinte de
    départ, ni sortir du format."""
    t, d = np.asarray(teinte, float), np.asarray(depart, float)
    t = t * (np.maximum(cible, 1e-4) / np.maximum(vu, 1e-4)) ** (1.0 / np.asarray(gain, float))
    return np.clip(np.clip(t, d * BORNES[0], d * BORNES[1]), *TEINTE)


def poser(sols: list[dict], teinte, note: str | None = None) -> None:
    """La teinte donnée à tous les sols d'un parquet ; `note` s'ajoute une fois à leur source."""
    for s in sols:
        s["teinte"] = [round(float(v), 3) for v in teinte]
        if note and note not in str(s.get("source") or ""):
            s["source"] = (str(s.get("source") or "") + " ; " + note).lstrip(" ;")
