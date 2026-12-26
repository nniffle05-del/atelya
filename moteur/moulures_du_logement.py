"""LES MOULURES D'UN LOGEMENT : où passe chacune, et ses faces prêtes pour Blender (26/12/2026, chantier « portes et moulures »).

La forme d'une moulure (profil, chemin, motif) est dans moteur/moulures.py ; ici elle suit les vrais murs du logement :
  - la CORNICHE fait le tour du plafond, partout où un mur monte jusqu'à lui ; la PLINTHE à profil, le bas des murs, arrêtée aux portes ;
  - la CIMAISE (ou la frise), les CADRES et le LAMBRIS vont là où le mur est plein sur toute leur hauteur : jamais devant une porte, une
    fenêtre ou un passe-plat ; les cadres se partagent également la place de chaque bout de mur ;
  - l'ENCADREMENT fait le tour des fenêtres, le PILASTRE se dresse là où le mur est plein du sol au plafond, l'ORNEMENT se pose où on l'a vu ;
  - le CADRE de plafond, les CAISSONS et la ROSACE tiennent dans la pièce.
Dans un angle, deux morceaux se rejoignent coupés d'onglet ; un bout libre s'arrête tout droit.

Une corniche dite « simple » ou « moulure » par les photos, sans son profil, prend le profil courant de son choix (PAR_DEFAUT) : pour
tous les logements, plus jamais l'escalier de marches carrées d'avant.

    moulures_du_plan(briques, logement) → [pièce], comme les portes dessinées (moteur/forme_portes.piece), chacune avec sa « categorie »
                                           (« plafond » : cachée avec les plafonds sur la vue de dessus ; « menuiserie »)
"""
from __future__ import annotations

import math

from moteur import forme_portes as fp
from moteur import moulures as mo
from moteur import ornements as orn
from moteur import pans_rideaux
from moteur.geometrie import Brique, Point
from moteur.logement import Logement, MotifMoulure, Piece, ProfilMoulure

VERSION = "0.1.0"

# le profil d'une corniche que les photos disent sans le montrer : (famille, hauteur, avancée), les plus courantes en France
PAR_DEFAUT = {"simple": ("gorge", 0.07, 0.06), "moulure": ("ancienne", 0.13, 0.11)}
MUR_EN_HAUT = 0.02  # m : le mur doit monter sur cette hauteur sous le plafond (le haut d'une fenêtre peut mordre sur la corniche : elle passe devant)
MORCEAU_MIN = 0.05  # m : une moulure plus courte ne se pose pas
TOUT_DROIT = math.radians(2.0)  # deux côtés du contour qui tournent de moins que cela sont le même mur
PRES_DU_MUR = 0.12  # m : les deux bouts d'un pan sont posés sur le contour de la pièce, à cette distance près (comme les revêtements)
MI_HAUTEUR = (1.20, 1.90)  # m : là où une fenêtre interrompt un mur
JEU_DES_LAMES = 0.002  # m : la fente entre deux lames d'un lambris
LAMBRIS_MIN = 0.15  # m : sous une fenêtre, un morceau de lambris moins haut ne se pose pas
PRES_DU_PIED = 0.35  # m : un pilastre ou un ornement va sur le mur le plus proche du point donné, à cette distance au plus
PRES_DU_LUSTRE = 0.6  # m : une rosace dessinée remplace la rosace en anneaux posée à cette distance de son centre
ANGLE_VIF = 30.0  # degrés : au-delà, une arête reste vive
ANGLE_VIF_MOTIF = 55.0  # un motif est modelé dans le plâtre : ses arêtes sont fondues
ANGLE_VIF_RELEVE = 80.0  # un relief pris sur la photo est lisse d'un point à l'autre : ses bords raides ne sont pas des arêtes


def profil_en_metres(p: ProfilMoulure, sorte: str) -> tuple[list[tuple[float, float]], list[tuple[tuple[int, int], MotifMoulure]]]:
    """(les points du profil, [(place d'un trait dans ces points, son motif)]) ; `sorte` : « corniche », « plinthe » ou « baguette »."""
    if p.traits:
        traits = [(t.forme, t.long, t.avance) for t in p.traits]
        motifs = [(k, t.motif) for k, t in enumerate(p.traits) if t.motif is not None]
    else:
        familles = (mo.FAMILLES[sorte], *mo.FAMILLES.values())
        traits = next(f[p.famille] for f in familles if p.famille in f)
        # le motif d'une famille va sur sa bande plate la plus large ; à défaut, sur son trait le plus large
        plats = [k for k, (forme, long, avance) in enumerate(traits) if forme == "droit" and not avance and long]
        large = max(plats or range(len(traits)), key=lambda k: traits[k][1])
        motifs = [(large, p.motif)] if p.motif is not None else []
    points, bornes = mo.profil(traits, p.hauteur, p.avancee)
    return points, [(bornes[k], m) for k, m in motifs]


def genre(m, le_long_d_un_mur: bool = False):
    """Le nom d'un motif, son dessin ou son relevé, qui se lit comme on le voit, de gauche à droite. Le chemin d'un mur a la pièce à sa gauche : vu de la
    pièce, il va de DROITE à gauche, et le dessin y est retourné (un cadre et une rosace se parcourent dans l'autre sens)."""
    if m.genre is not None:
        return m.genre
    if getattr(m, "releve", None):  # (un ornement n'en a pas)
        return mo.Releve(["".join(ligne[k:k + 2] for k in range(len(ligne) - 2, -2, -2)) for ligne in m.releve] if le_long_d_un_mur else m.releve)
    return [ligne[::-1] for ligne in m.dessin] if le_long_d_un_mur else m.dessin


# ------------------------------------------------------------------------------------------------------------ les chemins


def chaines(contour: list[Point], cotes: list) -> list[tuple[list[Point], bool]]:
    """Les morceaux de murs mis bout à bout : [(ses points, fait-il tout le tour ?)]. Deux côtés se suivent quand le morceau de l'un va
    jusqu'à leur angle et que celui de l'autre en part. `cotes` : habillage.cotes_contre_les_murs."""
    utiles = [c for c in cotes if c[3] > 1e-6]
    suites: list[dict] = []
    en_cours = None
    for rang, (a, u, _, longueur, morceaux) in enumerate(utiles):
        if not morceaux:
            en_cours = None
        for s0, s1 in morceaux:
            p0, p1 = ((a[0] + u[0] * s, a[1] + u[1] * s) for s in (s0, s1))
            if s0 <= 1e-6 and en_cours is not None and en_cours["au_bout"]:
                en_cours["points"].append(p1)
            else:
                en_cours = {"points": [p0, p1], "au_debut": rang == 0 and s0 <= 1e-6}
                suites.append(en_cours)
            en_cours["au_bout"] = s1 >= longueur - 1e-6
    if suites and en_cours is suites[-1] and en_cours["au_bout"] and suites[0]["au_debut"]:
        if len(suites) == 1:
            return [(suites[0]["points"][:-1], True)]
        suites[0]["points"] = suites.pop()["points"][:-1] + suites[0]["points"]
    return [(s["points"], False) for s in suites]


def murs_droits(suites: list[tuple[list[Point], bool]]) -> list[tuple[Point, Point]]:
    """Les bouts de mur droits (de, à) de ces chaînes, l'intérieur de la pièce à gauche : les côtés alignés n'en font qu'un."""
    sortie: list[tuple[Point, Point]] = []
    for points, ferme in suites:
        cotes = list(zip(points, points[1:] + points[:1] if ferme else points[1:]))
        droits: list[list[Point]] = []
        for a, b in cotes:
            if droits and abs(_tourne(*droits[-1], b)) < TOUT_DROIT:
                droits[-1][1] = b
            else:
                droits.append([a, b])
        if ferme and len(droits) > 1 and abs(_tourne(*droits[-1], droits[0][1])) < TOUT_DROIT:
            droits[0][0] = droits.pop()[0]
        sortie += [(tuple(a), tuple(b)) for a, b in droits]
    return sortie


def _tourne(a: Point, b: Point, c: Point) -> float:
    """De combien le chemin a → b → c tourne en b (radians)."""
    (ux, uy), (vx, vy) = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
    return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)


def _morceau_du_pan(a: Point, b: Point, de: Point | None, jusqu_a: Point | None, minimum: float = MORCEAU_MIN) -> tuple[float, float] | None:
    """La part (s0, s1), en mètres depuis a, de ce mur que couvre le pan de → jusqu_a (tout le mur sans pan) ; None : ce n'est pas lui."""
    longueur = math.dist(a, b)
    if de is None or jusqu_a is None:
        return 0.0, longueur
    u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
    bouts = [((p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1], abs((p[1] - a[1]) * u[0] - (p[0] - a[0]) * u[1])) for p in (de, jusqu_a)]
    if max(e for _, e in bouts) > PRES_DU_MUR:
        return None
    s0, s1 = max(0.0, min(s for s, _ in bouts)), min(longueur, max(s for s, _ in bouts))
    return (s0, s1) if s1 - s0 >= minimum else None


def sur_ces_murs(cotes: list, suites: list[list[Point]] | None) -> list:
    """Les mêmes côtés (habillage.cotes_contre_les_murs), sans les morceaux que ces suites de points du contour ne longent pas (None : tous)."""
    from moteur.habillage import BOUT_CORNICHE, _reunir

    if suites is None:
        return cotes
    sortie = []
    for a, u, gauche, longueur, morceaux in cotes:
        b = (a[0] + u[0] * longueur, a[1] + u[1] * longueur)
        longes = [s for suite in suites for p, q in zip(suite, suite[1:]) if longueur > 1e-6 and (s := _morceau_du_pan(a, b, p, q))]
        # (un morceau qui s'arrête tout près d'un angle va jusqu'à l'angle, comme les murs eux-mêmes)
        longes = _reunir([(0.0 if s0 < BOUT_CORNICHE else s0, longueur if s1 > longueur - BOUT_CORNICHE else s1) for s0, s1 in longes])
        gardes = [(max(s0, p0), min(s1, p1)) for s0, s1 in morceaux for p0, p1 in longes]
        sortie.append((a, u, gauche, longueur, [(s0, s1) for s0, s1 in gardes if s1 - s0 >= MORCEAU_MIN]))
    return sortie


# ------------------------------------------------------------------------------------------------------------ les moulures


def moulures_du_plan(briques: list[Brique], logement: Logement) -> list[dict]:
    """Toutes les moulures du logement (corniches, plinthes à profil, et celles de Piece.moulures), prêtes pour Blender."""
    from moteur import habillage as ha

    hsp = logement.hauteur_sous_plafond
    sols = {b.element: b for b in briques if b.categorie == "sol" and b.id == f"sol__{b.element}"}
    sortie: list[dict] = []
    for piece in logement.pieces:
        if piece.id not in sols:
            continue
        contour, pied = sols[piece.id].contour, sols[piece.id].z_bas  # sens direct : l'intérieur de la pièce est à gauche
        choix = ha.choix_corniche(piece)
        if choix != "aucune":
            p = piece.corniche.profil or ProfilMoulure(**dict(zip(("famille", "hauteur", "avancee"), PAR_DEFAUT[choix])))
            points, motifs = profil_en_metres(p, "corniche")
            cotes = sur_ces_murs(ha.cotes_contre_les_murs(contour, ha.murs_a_la_hauteur(briques, hsp - min(p.hauteur, MUR_EN_HAUT), hsp)), piece.corniche.murs)
            sortie += _le_long_des_murs(f"corniche__{piece.id}", piece.id, chaines(contour, cotes), mo.coupe_au_plafond(mo.adoucir(points), hsp),
                                        [(_bande(points, bornes, hsp - p.hauteur, 1), m) for bornes, m in motifs],
                                        p.avancee, _peinture(piece.corniche.couleur, "plafond_blanc"), "plafond")
        if ha.choix_plinthes(piece) == "bois" and piece.plinthes is not None and piece.plinthes.profil is not None:
            p = piece.plinthes.profil
            points, motifs = profil_en_metres(p, "plinthe")
            cotes = ha.cotes_des_plinthes(contour, pied, briques, logement)
            sortie += _le_long_des_murs(f"plinthe__{piece.id}", piece.id, chaines(contour, cotes), mo.coupe_au_sol(mo.adoucir(points), pied),
                                        [(_bande(points, bornes, pied + p.hauteur, -1), m) for bornes, m in motifs],
                                        p.avancee, _peinture(piece.plinthes.couleur, "menuiserie_blanche"), "menuiserie")
        for k, m in enumerate(piece.moulures):
            nom = f"moulure__{piece.id}__{k}"
            if m.sorte in ("cimaise", "cadres", "lambris"):
                haut = m.bas + m.profil.hauteur if m.sorte == "cimaise" else m.haut
                cotes = ha.cotes_contre_les_murs(contour, ha.murs_a_la_hauteur(briques, pied + m.bas, min(pied + haut, hsp)),
                                                 ha.places_des_portes(logement), minimum=MORCEAU_MIN)
                suites = chaines(contour, cotes)
                if m.sorte == "cadres":
                    a_mi_hauteur = ha.cotes_contre_les_murs(contour, ha.murs_a_la_hauteur(briques, pied + MI_HAUTEUR[0], pied + MI_HAUTEUR[1]), ha.places_des_portes(logement))
                    sortie += _cadres(nom, piece, m, suites, pied, murs_droits(chaines(contour, a_mi_hauteur)))
                elif m.sorte == "cimaise":
                    sortie += _cimaise(nom, piece, m, suites, pied)
                else:
                    sortie += _lambris(nom, piece, m, _hauteurs_du_lambris(briques, piece, m, contour, _pans(suites, m), pied, logement), pied)
            elif m.sorte == "encadrement":
                sortie += _encadrements(nom, piece, m, contour, briques, pied, hsp, logement)
            elif m.sorte == "pilastre":
                murs = ha.murs_a_la_hauteur(briques, pied, min(pied + (m.haut or hsp), hsp))
                pleins = murs_droits(chaines(contour, ha.cotes_contre_les_murs(contour, murs, ha.places_des_portes(logement), minimum=MORCEAU_MIN)))
                sortie += _pilastres(nom, piece, m, pleins, pied, hsp)
            elif m.sorte == "ornement" and m.sur == "mur":
                sortie += _ornements_du_mur(nom, piece, m, murs_droits([(contour, True)]), pied)
            else:
                pose = {"cadre_plafond": _cadre_plafond, "caissons": _caissons, "rosace": _rosace, "ornement": _ornements_du_plafond}[m.sorte]
                sortie += pose(nom, piece, m, contour, hsp, logement)
    return sortie


def hauteur_de_corniche(corniche: dict | None, ici: Point | None = None) -> float:
    """De combien la corniche d'une pièce descend sous le plafond (0 : elle n'en a pas). `corniche` : ce champ, comme le logement l'écrit ; `ici` : un
    point au pied d'un mur (0 : la corniche ne court pas sur ce mur)."""
    choix = (corniche or {}).get("choix") or "aucune"
    if choix == "aucune" or (ici is not None and corniche.get("murs") and not any(_pres_du_pan(ici, a, b) for q in corniche["murs"] for a, b in zip(q, q[1:]))):
        return 0.0
    return float((corniche.get("profil") or {}).get("hauteur") or PAR_DEFAUT[choix][1])


def _pres_du_pan(p: Point, a: Point, b: Point) -> bool:
    """Ce point est-il contre le mur qui va de a à b ?"""
    longueur = max(math.dist(a, b), 1e-9)
    u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
    s = min(longueur, max(0.0, (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]))
    return math.dist(p, (a[0] + u[0] * s, a[1] + u[1] * s)) <= PRES_DU_MUR


def la_corniche_et_le_tissu(corniche: dict | None, ici: Point, rideaux: dict | None) -> tuple[float, float]:
    """(de combien la corniche de ce mur descend sous le plafond, jusqu'où sous le plafond elle avance plus que ces rideaux) : pans_rideaux.haut_du_tissu."""
    hauteur = hauteur_de_corniche(corniche, ici)
    if not hauteur:
        return 0.0, 0.0
    p = ProfilMoulure.model_validate(corniche["profil"]) if corniche.get("profil") else ProfilMoulure(**dict(zip(("famille", "hauteur", "avancee"), PAR_DEFAUT[corniche["choix"]])))
    points, tissu = profil_en_metres(p, "corniche")[0], pans_rideaux.pli_le_plus_proche_du_mur(rideaux)
    haut = max(h for h, _ in points)
    return hauteur, max((haut - h0 - (h1 - h0) * max(0.0, tissu - a0) / (a1 - a0) for (h0, a0), (h1, a1) in zip(points, points[1:]) if a1 > max(a0, tissu)), default=0.0)


def sous_la_corniche(piece: Piece, hsp: float, ici: Point | None = None) -> float:
    """La hauteur du bas de la corniche de la pièce (sans corniche : le plafond). `ici` : au pied de ce mur."""
    return hsp - hauteur_de_corniche(piece.corniche.model_dump() if piece.corniche is not None else None, ici)


def _peinture(couleur, sinon: str) -> str:
    return "peinture#%02x%02x%02x" % tuple(int(c) for c in couleur) if couleur is not None else sinon


def _piece(nom: str, element: str, faces: list, materiau: str, categorie: str, motif: bool = False, vif: float = ANGLE_VIF) -> list[dict]:
    if not faces:
        return []
    return [{**fp.piece(nom, element, faces, [materiau], ANGLE_VIF_MOTIF if motif else vif, fermee=not motif), "categorie": categorie}]


def _bande(points: list[tuple[float, float]], bornes: tuple[int, int], z: float, sens: int) -> list[tuple[float, float]]:
    """La partie d'un profil qui porte un motif, dans la coupe (écart au mur, hauteur), la matière à sa gauche : de bas en haut. `sens` : +1
    pour un profil décrit en montant depuis la hauteur z, −1 en descendant."""
    bande = [(a, z + sens * h) for h, a in points[bornes[0]:bornes[1] + 1]]
    return bande if sens > 0 else bande[::-1]


def _le_long_des_murs(nom, element, suites, coupe, bandes, avancee, materiau, categorie) -> list[dict]:
    """Un profil tiré le long de chaque chaîne de murs, et ses motifs."""
    sortie, k = [], 0
    for points, ferme in suites:
        for chemin, tour in mo.morceler(points, ferme, avancee):
            if not tour and sum(math.dist(a, b) for a, b in zip(chemin, chemin[1:])) < MORCEAU_MIN:
                continue
            sortie += _piece(f"{nom}__{k}", element, mo.tirer(coupe, chemin, tour), materiau, categorie)
            motifs = [f for bande, m in bandes for f in mo.motif_le_long(genre(m, True), bande, chemin, tour, m.pas, m.relief)]
            sortie += _piece(f"{nom}__{k}_motif", element, motifs, materiau, categorie, motif=True)
            k += 1
    return sortie


def _du_mur(piece: Piece, m, a: Point, b: Point, bas: float, haut: float) -> str:
    """La peinture d'une moulure posée sur ce bout de mur : la sienne, sinon celle du mur qui la porte."""
    if m.couleur is not None:
        return _peinture(m.couleur, "")
    from moteur.habillage import materiau_du_revetement

    milieu = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for r in reversed(piece.revetements):  # (le dernier posé est devant)
        if r.matiere != "peinture" or r.bas > (bas + haut) / 2 or (r.haut is not None and r.haut < (bas + haut) / 2):
            continue
        s = _morceau_du_pan(a, b, r.de, r.a)
        if s is not None and s[0] - 1e-6 <= math.dist(a, milieu) <= s[1] + 1e-6:
            return materiau_du_revetement(r)
    return "mur_blanc"


def _pans(suites, m) -> list[tuple[Point, Point]]:
    """Les bouts de mur droits qui portent cette moulure."""
    sortie = []
    for a, b in murs_droits(suites):
        s = _morceau_du_pan(a, b, m.de, m.a)
        if s is not None and s[1] - s[0] >= MORCEAU_MIN:
            d = math.dist(a, b)
            sortie.append(tuple((a[0] + (b[0] - a[0]) * q / d, a[1] + (b[1] - a[1]) * q / d) for q in s))
    return sortie


def _cimaise(nom, piece, m, suites, pied) -> list[dict]:
    points, motifs = profil_en_metres(m.profil, "baguette")
    z = pied + m.bas
    if m.de is not None:
        suites = [(list(p), False) for p in _pans(suites, m)]
    sortie = []
    for j, suite in enumerate(suites):
        materiau = _du_mur(piece, m, *suite[0][:2], m.bas, m.bas + m.profil.hauteur)
        sortie += _le_long_des_murs(f"{nom}_{j}", piece.id, [suite], mo.coupe_sur_un_mur(mo.adoucir(points), z),
                                    [(_bande(points, bornes, z, 1), motif) for bornes, motif in motifs], m.profil.avancee, materiau, "menuiserie")
    return sortie


def _travees(a: Point, b: Point, pleins: list[tuple[Point, Point]]) -> list[tuple[float, float, bool]]:
    """Ce bout de mur partagé par les fenêtres qui sont au-dessus ou au-dessous de lui : [(de, à, est-il à l'aplomb d'une fenêtre ?)], en
    mètres depuis a. Les cadres d'un soubassement tombent ainsi à l'aplomb de ceux du dessus. `pleins` : les bouts de mur à mi-hauteur."""
    longueur = math.dist(a, b)
    couverts = sorted(s for p, q in pleins if (s := _morceau_du_pan(a, b, p, q)))
    sortie, ici = [], 0.0
    for s0, s1 in couverts:
        if s0 - ici > MORCEAU_MIN:
            sortie.append((ici, s0, True))
        sortie.append((s0, s1, False))
        ici = s1
    if longueur - ici > MORCEAU_MIN:
        sortie.append((ici, longueur, bool(couverts)))
    return sortie


def _cadres(nom, piece, m, suites, pied, pleins) -> list[dict]:
    points, motifs = profil_en_metres(m.profil, "baguette")
    fin = mo.adoucir(points, 0.0006)
    sortie = []
    for j, (a, b) in enumerate(_pans(suites, m)):
        longueur = math.dist(a, b)
        u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
        faces, reliefs = [], []
        places = [q for s0, s1, fenetre in _travees(a, b, pleins)
                  for q in mo.repartir(s0, s1, 0.0 if fenetre else m.marge, m.ecart, m.largeur, () if fenetre else m.largeurs)]
        for u0, u1 in places:
            tour = mo.tour_de_cadre(u0, u1, m.bas, m.haut, m.coins, m.taille_des_coins)
            faces += mo.cadre(tour, fin)
            for (i, k), motif in motifs:  # (la matière à gauche : du dedans du cadre vers le dehors)
                reliefs += mo.motif_le_long(genre(motif), points[i:k + 1][::-1], tour, True, motif.pas, motif.relief)
        pose = ((a[0], a[1], pied), u, (-u[1], u[0]))
        materiau = _du_mur(piece, m, a, b, m.bas, m.haut)
        sortie += _piece(f"{nom}_{j}", piece.id, fp.poser(faces, *pose), materiau, "menuiserie")
        sortie += _piece(f"{nom}_{j}_motif", piece.id, fp.poser(reliefs, *pose), materiau, "menuiserie", motif=True)
    return sortie


def _encadrements(nom, piece, m, contour, briques, pied, hsp, logement) -> list[dict]:
    """Une baguette autour de chaque fenêtre de la pièce : deux montants et leur traverse, ou les quatre côtés. Un montant qui n'a pas la
    place (un angle, une porte, la fenêtre d'à côté) ne se pose pas : la traverse s'arrête là où finit le mur ; une fenêtre qui monte
    jusqu'à la corniche n'a pas de traverse."""
    from moteur import habillage as ha

    points, motifs = profil_en_metres(m.profil, "baguette")
    fin, large, sortie = mo.adoucir(points, 0.0006), m.profil.hauteur, []
    murs = {x.id: x for x in logement.murs}
    fenetres = [o for o in logement.ouvertures if o.type != "porte" and o.mur in murs and (not m.ouvertures or o.id in m.ouvertures)]
    for a, b in murs_droits([(contour, True)]):
        longueur = math.dist(a, b)
        u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
        places = sorted((*s, o) for o in fenetres if (s := ha.le_long_de(a, u, longueur, o, murs[o.mur])) and s[0] > -0.02 and s[1] < longueur + 0.02)
        libre = None
        for s0, s1, o in places:
            bas, haut, milieu = o.allege, o.allege + o.hauteur, (s0 + s1) / 2
            plafond = sous_la_corniche(piece, hsp, (a[0] + u[0] * milieu, a[1] + u[1] * milieu))
            if libre is None:  # les bouts de mur pleins à la hauteur de ces fenêtres
                haut_du_mur = ha.murs_a_la_hauteur(briques, max(pied, bas), min(haut, plafond))
                cotes = ha.cotes_contre_les_murs(contour, haut_du_mur, ha.places_des_portes(logement), minimum=0.005)
                libre = [s for p, q in murs_droits(chaines(contour, cotes)) if (s := _morceau_du_pan(a, b, p, q, 0.005))]
            gauche = next((f - d for d, f in libre if abs(f - s0) < 0.03), 0.0)
            droite = next((f - d for d, f in libre if abs(d - s1) < 0.03), 0.0)
            au_sol = m.bas == "sol" or bas - pied < 0.05 or (m.bas == "tour" and bas - large < pied)
            v0 = pied if au_sol else bas - large if m.bas == "tour" else bas
            u0, u1, v1 = s0 - min(large, gauche), s1 + min(large, droite), haut + large
            if v1 > plafond:  # la corniche passe devant : les montants montent jusqu'à elle
                chemins = [([(u1, v0), (u1, plafond)], False)] * (droite >= large - 1e-3) + [([(u0, plafond), (u0, v0)], False)] * (gauche >= large - 1e-3)
            elif m.bas == "tour" and not au_sol and min(gauche, droite) >= large - 1e-3:
                chemins = [([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], True)]
            else:
                chemins = [([*([(u1, v0)] if droite >= large - 1e-3 else []), (u1, v1), (u0, v1), *([(u0, v0)] if gauche >= large - 1e-3 else [])], False)]
            faces = [f for chemin, tour in chemins for f in mo.cadre(chemin, fin, tour)]
            reliefs = [f for chemin, tour in chemins for (i, k), motif in motifs
                       for f in mo.motif_le_long(genre(motif), points[i:k + 1][::-1], chemin, tour, motif.pas, motif.relief)]
            for cote in ((u0, s0), (s1, u1)):
                libre = ha._retirer(libre, cote)
            pose = ((a[0], a[1], 0.0), u, (-u[1], u[0]))
            materiau = _peinture(m.couleur, "menuiserie_blanche")
            sortie += _piece(f"{nom}_{o.id}", piece.id, fp.poser(faces, *pose), materiau, "menuiserie")
            sortie += _piece(f"{nom}_{o.id}_motif", piece.id, fp.poser(reliefs, *pose), materiau, "menuiserie", motif=True)
    return sortie


def _au_pied_du_mur(point: Point, murs: list[tuple[Point, Point]], demi: float) -> tuple[Point, Point, Point] | None:
    """(le point du mur le plus proche, la direction de ce mur, sa normale vers la pièce), de quoi poser une chose large de 2 × `demi` sans
    qu'elle dépasse du mur ; None : aucun mur assez près ou assez long."""
    choix = []
    for a, b in murs:
        longueur = math.dist(a, b)
        if longueur < 2 * demi:
            continue
        u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
        s = (point[0] - a[0]) * u[0] + (point[1] - a[1]) * u[1]
        cale = min(max(s, demi), longueur - demi)
        p = (a[0] + u[0] * cale, a[1] + u[1] * cale)
        if math.dist(p, point) <= PRES_DU_PIED:
            choix.append((math.dist(p, point), p, u, (-u[1], u[0])))
    return min(choix)[1:] if choix else None


def _pilastres(nom, piece, m, murs, pied, hsp) -> list[dict]:
    sortie = []
    for j, place in enumerate(m.places):
        if (ou := _au_pied_du_mur(place, murs, m.largeur / 2)) is not None:
            p, u, n = ou
            plafond = sous_la_corniche(piece, hsp, p)
            haut = min(m.haut or plafond, plafond - pied)
            faces = mo.pilastre(m.largeur, m.avancee, haut, min(m.socle, 0.45 * haut), min(m.chapiteau, 0.3 * haut), m.cannelures)
            sortie += _piece(f"{nom}_{j}", piece.id, fp.poser(faces, (p[0], p[1], pied), u, n), _du_mur(piece, m, *_autour(p, u, m.largeur), 0.0, haut), "menuiserie")
    return sortie


def _autour(p: Point, u: Point, large: float) -> tuple[Point, Point]:
    return (p[0] - u[0] * large / 2, p[1] - u[1] * large / 2), (p[0] + u[0] * large / 2, p[1] + u[1] * large / 2)


def _ornements_du_mur(nom, piece, m, murs, pied) -> list[dict]:
    large, haut, relief = orn.taille(m.genre or m.dessin, m.largeur, m.hauteur, m.relief)
    faces = [[(u - large / 2, v, w) for u, v, w in f] for f in orn.ornement(genre(m, True), large, haut, relief)]
    sortie = []
    for j, place in enumerate(m.places):
        if (ou := _au_pied_du_mur(place, murs, large / 2)) is not None:
            p, u, n = ou
            sortie += _piece(f"{nom}_{j}_motif", piece.id, fp.poser(faces, (p[0], p[1], pied + m.bas), u, n),
                             _du_mur(piece, m, *_autour(p, u, large), m.bas, m.bas + haut), "menuiserie", motif=True)
    return sortie


def _ornements_du_plafond(nom, piece, m, contour, hsp, logement) -> list[dict]:
    from moteur.habillage import choix_corniche, plus_grand_rectangle

    large, haut, relief = orn.taille(m.genre or m.dessin, m.largeur, m.hauteur, m.relief)
    faces = orn.ornement(genre(m, bool(m.places)), large, haut, relief)  # (vu d'en bas, un dessin posé à plat est retourné aussi)
    if m.places:
        poses = [((x - large / 2, y - haut / 2), 1, 1) for x, y in m.places]
    else:  # un dans chaque angle, tourné vers le milieu de la pièce
        x0, x1, y0, y1 = plus_grand_rectangle(contour)
        choix = choix_corniche(piece)
        r = m.retrait + (0.0 if choix == "aucune" else piece.corniche.profil.avancee if piece.corniche.profil is not None else PAR_DEFAUT[choix][2])
        if min(x1 - x0, y1 - y0) < 2 * (r + max(large, haut)):
            return []
        poses = [((x, y), sx, sy) for x, sx in ((x0 + r, 1), (x1 - r, -1)) for y, sy in ((y0 + r, 1), (y1 - r, -1))]
    sortie = []
    for j, ((x, y), sx, sy) in enumerate(poses):
        posees = [[(x + sx * u, y + sy * v, w) for u, v, w in (f if sx * sy > 0 else reversed(f))] for f in faces]
        sortie += _piece(f"{nom}_{j}_motif", piece.id, _au_plafond(posees, hsp), _peinture(m.couleur, "plafond_blanc"), "plafond", motif=True)
    return sortie


def _hauteurs_du_lambris(briques, piece, m, contour, entiers, pied, logement) -> list[tuple[Point, Point, float]]:
    """Les bouts de mur que couvre un lambris, et jusqu'où : `entiers`, en entier ; sous une fenêtre, jusqu'à son appui."""
    from moteur import habillage as ha

    sortie = [(a, b, m.haut) for a, b in entiers]
    for haut in sorted({b.z_haut - pied for b in briques if b.categorie == "mur" and m.bas + LAMBRIS_MIN < b.z_haut - pied < m.haut - 1e-6}, reverse=True):
        murs = ha.murs_a_la_hauteur(briques, pied + m.bas, pied + haut)
        for a, b in _pans(chaines(contour, ha.cotes_contre_les_murs(contour, murs, ha.places_des_portes(logement), minimum=MORCEAU_MIN)), m):
            ici, longueur = 0.0, math.dist(a, b)
            point = lambda s: (a[0] + (b[0] - a[0]) * s / longueur, a[1] + (b[1] - a[1]) * s / longueur)
            deja = sorted(s for p, q, _ in sortie if (s := _morceau_du_pan(a, b, p, q)))
            for s0, s1 in [*deja, (longueur, longueur)]:
                if s0 - ici >= MORCEAU_MIN:
                    sortie.append((point(ici), point(s0), haut))
                ici = max(ici, s1)
    return sortie


def _lambris(nom, piece, m, bouts, pied) -> list[dict]:
    sortie = []
    for j, (a, b, haut) in enumerate(bouts):
        longueur = math.dist(a, b)
        u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
        n = max(1, round(longueur / m.pas))
        faces = []
        for k in range(n):
            u0, u1 = longueur * k / n + JEU_DES_LAMES / 2, longueur * (k + 1) / n - JEU_DES_LAMES / 2
            faces += fp.prisme([(u0, m.bas), (u1, m.bas), (u1, haut), (u0, haut)], 0.0, m.epaisseur, min(0.004, m.epaisseur / 3))
        sortie += _piece(f"{nom}_{j}", piece.id, fp.poser(faces, (a[0], a[1], pied), u, (-u[1], u[0])),
                         _du_mur(piece, m, a, b, m.bas, haut), "menuiserie")
    return sortie


def _au_plafond(faces: list, hsp: float) -> list:
    """Des faces posées à plat (w vers celui qui regarde) mises au plafond : w descend de lui."""
    return [[(x, y, hsp - w) for x, y, w in reversed(f)] for f in faces]


def _cadre_plafond(nom, piece, m, contour, hsp, logement) -> list[dict]:
    from moteur.habillage import plus_grand_rectangle

    points, motifs = profil_en_metres(m.profil, "baguette")
    if len(contour) == 4 and m.coins == "droits":
        tour = _en_retrait(contour, m.retrait)
    else:
        x0, x1, y0, y1 = plus_grand_rectangle(contour)
        tour = (mo.tour_de_cadre(x0 + m.retrait, x1 - m.retrait, y0 + m.retrait, y1 - m.retrait, m.coins, m.taille_des_coins)
                if min(x1 - x0, y1 - y0) > 2 * m.retrait + 0.3 else None)
    if tour is None:
        return []
    materiau = _peinture(m.couleur, "plafond_blanc")
    reliefs = [f for (i, k), motif in motifs for f in mo.motif_le_long(genre(motif), points[i:k + 1][::-1], tour, True, motif.pas, motif.relief)]
    return (_piece(nom, piece.id, _au_plafond(mo.cadre(tour, mo.adoucir(points, 0.0006)), hsp), materiau, "plafond")
            + _piece(f"{nom}_motif", piece.id, _au_plafond(reliefs, hsp), materiau, "plafond", motif=True))


def _en_retrait(contour: list[Point], retrait: float) -> list[Point] | None:
    """Ce contour rentré de `retrait` ; None s'il n'y tient pas."""
    m = mo.onglets(contour, True)
    dedans = [(p[0] + d[0] * retrait, p[1] + d[1] * retrait) for p, d in zip(contour, m)]
    for (a, b), (c, d) in zip(zip(contour, contour[1:] + contour[:1]), zip(dedans, dedans[1:] + dedans[:1])):
        if (b[0] - a[0]) * (d[0] - c[0]) + (b[1] - a[1]) * (d[1] - c[1]) < 0.3 * math.dist(a, b):
            return None
    return dedans


def _caissons(nom, piece, m, contour, hsp, logement) -> list[dict]:
    from moteur.habillage import plus_grand_rectangle

    x0, x1, y0, y1 = plus_grand_rectangle(contour)
    points, motifs = profil_en_metres(m.profil, "corniche")
    demi = m.poutre / 2
    large, long = (x1 - x0) / m.colonnes, (y1 - y0) / m.rangs
    if min(large, long) < m.poutre + 2 * m.profil.avancee + 0.1:
        return []  # (des cases trop petites pour leur moulure)
    coupe = mo.coupe_au_plafond([(0.0, 0.0), *((h, demi + a) for h, a in mo.adoucir(points))], hsp)
    materiau = _peinture(m.couleur, "plafond_blanc")
    sortie = []
    for i in range(m.colonnes):
        for j in range(m.rangs):
            a, b, c, d = x0 + i * large, x0 + (i + 1) * large, y0 + j * long, y0 + (j + 1) * long
            case = [(a, c), (b, c), (b, d), (a, d)]
            bandes = [([(demi + e, z) for e, z in _bande(points, bornes, hsp - m.profil.hauteur, 1)], motif) for bornes, motif in motifs]
            sortie += _le_long_des_murs(f"{nom}_{i}_{j}", piece.id, [(case, True)], coupe, bandes, demi + m.profil.avancee, materiau, "plafond")
    return sortie


def _rosace(nom, piece, m, contour, hsp, logement) -> list[dict]:
    from moteur.habillage import place_du_plafonnier

    x, y = m.centre or _du_luminaire(piece, logement) or place_du_plafonnier(contour)[0]
    materiau, forme = _peinture(m.couleur, "plafond_blanc"), (1.0, (m.second_diametre or m.diametre) / m.diametre)
    if m.releve is not None:
        corps = mo.rosace_relevee(m.releve.lignes, m.releve.nombre, m.diametre, m.epaisseur, m.releve.tourne, forme)
        placee = _au_plafond([[(x + p, y + q, w) for p, q, w in f] for f in corps], hsp)
        return _piece(nom.replace("moulure__", "rosace__"), piece.id, placee, materiau, "plafond", vif=ANGLE_VIF_RELEVE)
    rangs = mo.ROSACES[m.famille] if m.famille else [
        {"largeur": r.largeur, "forme": r.forme, "monte": r.monte, "nombre": r.nombre,
         **({"motif": genre(r.motif), "relief": r.motif.relief} if r.motif is not None else {})} for r in m.rangs]
    corps, motifs = mo.rosace(rangs, m.diametre, m.epaisseur, forme, m.festons)
    placees = [[[(x + p, y + q, w) for p, q, w in f] for f in faces] for faces in (corps, motifs)]
    return (_piece(nom.replace("moulure__", "rosace__"), piece.id, _au_plafond(placees[0], hsp), materiau, "plafond")
            + _piece(nom.replace("moulure__", "rosace__") + "_motif", piece.id, _au_plafond(placees[1], hsp), materiau, "plafond", motif=True))


def _du_luminaire(piece: Piece, logement: Logement) -> Point | None:
    """Le centre de la rosace en anneaux que la lecture des photos a posée dans cette pièce, sinon son plafonnier ou sa suspension."""
    for sortes in (("rosace",), ("suspension", "plafonnier", "lustre")):
        for m in logement.meubles:
            if m.piece == piece.id and m.categorie in sortes:
                return tuple(m.position)
    return None


def rosaces_remplacees(logement: Logement) -> set[str]:
    """Les rosaces en anneaux (rangées avec les meubles) qu'une rosace dessinée remplace : celles de la même pièce, au même endroit."""
    sortie = set()
    for piece in logement.pieces:
        for r in (m for m in piece.moulures if m.sorte == "rosace"):
            centre = r.centre or _du_luminaire(piece, logement)
            sortie |= {m.id for m in logement.meubles if m.categorie == "rosace" and m.piece == piece.id
                       and (centre is None or math.dist(m.position, centre) < PRES_DU_LUSTRE)}
    return sortie
