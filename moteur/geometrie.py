"""Transforme un logement en « plan de construction » : une liste de briques.

Une brique est un volume simple : un contour vu de dessus (un polygone),
monté entre une altitude basse et une altitude haute. Si les deux altitudes
sont égales, la brique est une simple surface (un sol ou un plafond).

Ce module ne dépend pas de Blender : tous les calculs se testent seuls.
Blender n'a ensuite qu'à poser les briques (voir moteur/blender/poser_briques.py).

Ce que la version 0.1 sait faire :
- les murs, découpés autour des ouvertures (morceaux pleins, allèges sous les
  fenêtres, linteaux au-dessus des portes et fenêtres) ;
- les angles entre deux murs perpendiculaires, fermés proprement ;
- (A3) les angles quelconques (pans coupés, arrondis en segments) : coupe d'onglet,
  chaque mur s'arrête sur la ligne qui joint les croisements de leurs faces ;
- un sol et un plafond par pièce, plus un seuil au sol sous chaque porte ;
- (12/12/2026) une pièce plus HAUTE que sa voisine (Piece.niveau) : son sol à sa hauteur, son bord ouvert fermé par une
  contremarche, et les marches qui y montent (_marches).

Ce qu'elle refuse (avec un message clair) : deux ouvertures qui se
chevauchent, plus de deux murs qui se rejoignent au même point (sauf un « T » : voir B1).

B1, maquette sans fuite (08/11/2026). Une lecture (U-Net, Claude, vérité) n'est jamais exacte au millimètre ; la 3D, elle,
montre le moindre jour (fr-031 : filet de ciel entre le sol et le mur, filet de lumière sous le plafond, carrés noirs aux
jonctions). Donc :
- les sols et plafonds sont CALÉS sur les faces des murs : chaque côté d'une pièce qui longe la face d'un mur à moins de
  CALAGE_SOL (parallèle, en vis-à-vis) est posé exactement sur cette face (_caler_sur_les_murs) ;
- les bouts de murs à moins de TOLERANCE_NOEUD l'un de l'autre sont réunis en un même point (_reunir_les_bouts) ;
- trois murs ou plus au même point : si deux d'entre eux sont dans le prolongement l'un de l'autre, c'est un « T » (ou une
  croix) : les murs alignés passent, les autres viennent s'appuyer sur leur axe (rien à couper) ; sinon, toujours refusé ;
- un bout de mur qui s'arrête juste avant la face d'un autre mur (moins de TOLERANCE_NOEUD) est prolongé jusqu'à cette face ;
- (11/12/2026) un COIN EN BIAIS dont les deux bouts ne se touchent pas exactement est fermé par une coupe d'onglet, comme
  s'ils se touchaient (_coins_en_biais), et le sol est calé sur la face d'un mur telle qu'elle est CONSTRUITE.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Literal

from moteur.logement import Logement, Mur, Ouverture

VERSION_PLAN = "construction/0.1"
# Deux murs qui se rejoignent à moins de 1° sont dans le prolongement l'un de l'autre : pas de coupe d'onglet.
# Et quand l'onglet s'étirerait trop loin (angle de quelques degrés : à 2°, deux murs de 30 cm donnent 10 m d'onglet,
# qui avalait toutes les portes du mur sur fr-003), on les traite aussi comme alignés (voir _ajustements_aux_angles).
ANGLE_ONGLET_MIN_DEG = 1.0
PRESQUE_ALIGNES = math.cos(math.radians(ANGLE_ONGLET_MIN_DEG))
RECOUVREMENT_TOLERE = 0.01  # m : au-delà, deux ouvertures se chevauchent vraiment et le plan doit être corrigé
# Une ouverture lue un peu dans l'angle du mur (le coin est pris par le mur voisin) est raccourcie à ce qui reste du mur :
# c'est une imprécision de lecture, pas une erreur de plan. Au-delà de cette marge, le plan est faux et on refuse.
ANGLE_OUVERTURE_MAX = 0.30  # m
OUVERTURE_MIN = 0.25  # m : ce qui doit rester d'une ouverture raccourcie

# En dessous de cette distance (en mètres), deux points sont considérés égaux.
PRECISION = 1e-6
# B1 : imprécisions de lecture rattrapées pour que la maquette n'ait aucun jour (voir la tête du module).
TOLERANCE_NOEUD = 0.03  # m : deux bouts de murs plus proches sont le même point ; un bout aussi près d'une face la touche
ZONE_SOL_Z = 0.0005  # m : une zone de sol (autre revêtement dans la pièce) est posée un demi-millimètre au-dessus du sol de la
# pièce : à la même hauteur, les deux surfaces se disputeraient chaque point au rendu (taches noires)
CALAGE_SOL = 0.10  # m : un côté de pièce à moins de ça de la face d'un mur (parallèle) est posé dessus
ENFOUI, COTE_ENFOUI = 0.03, 0.30  # m : un côté de pièce dans l'épaisseur d'un mur, jusqu'à ça au-delà de son axe, et long d'au moins ça, remonte à sa face
CALAGE_BOUT = 0.15  # m : un petit côté de pièce en face du BOUT d'un mur, à moins de ça au-delà de sa demi-épaisseur, est posé dessus
BIAIS_BOUT = math.cos(math.radians(10.0))  # ce petit côté peut être lu de biais : 10° au plus (et TOLERANCE_NOEUD d'un bout à l'autre)
# Les DALLES de l'immeuble (12/11/2026, NT : « qu'Atelya empêche ces petites fuites dans les maquettes ») : plafonds et sols sont
# des surfaces sans épaisseur posées pile sur le haut et le bas des murs ; le calcul de lumière d'Unreal (Lumen) voyait le ciel
# par ces jonctions (bande bleutée au plafond, trait de soleil sur une porte, entrée d'app-002). Chaque pièce reçoit donc une
# dalle épaisse au-dessus de son plafond et une sous son sol, qui déborde sur le dessus des murs : comme les étages d'un vrai
# immeuble, la lumière n'entre plus que par les fenêtres. Invisibles de l'intérieur (au-dessus du plafond, sous le sol).
DALLE_EPAISSEUR = 0.30  # m
DALLE_DEBORD = 0.20  # m : recouvre le dessus des murs (14 à 20 cm d'épaisseur)
DALLE_JEU = 0.002  # m : au-dessus du plafond / sous le sol (pas de surfaces confondues : taches au rendu)
DEPASSEMENT_MAX = 0.50  # m : un bout qui traverse un autre mur et dépasse de moins que ça est coupé (angle lu croisé)
# LES MARCHES (12/12/2026, NT devant la base d'app-006 : « il y a une sorte d'élévation entre le fond de la pièce et le
# séjour […] un petit escalier. Celui-ci n'y est pas »). Une pièce peut être plus haute que sa voisine (Piece.niveau).
HAUTEUR_DE_MARCHE = 0.16  # m : une marche d'intérieur ; le nombre de marches d'une dénivelée en découle
GIRONS = (0.28, 0.25, 0.22, 0.20, 0.18)  # m : la profondeur d'une marche, de la plus confortable à la plus courte
CONTREMARCHE = 0.02  # m : l'épaisseur de la planche qui ferme le bord du sol haut
EPAISSEUR_MARCHE = 0.03  # m : le dessus d'une marche, dans le sol de la pièce haute (on voit sa tranche)
PASSAGE_MIN = 0.40  # m : un bord ouvert plus court entre deux niveaux est fermé, sans marche devant
SONDES_NIVEAU = (0.01, 0.03, 0.06, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35)  # m : au-delà du bord du sol haut, où l'on cherche un mur puis la pièce voisine
PAS_NIVEAU = 0.05  # m : le bord du sol haut est sondé tous les 5 cm, ses bouts affinés au demi-centimètre
BOUT_NIVEAU = 0.10  # m : un bord ouvert qui s'arrête plus près d'un angle de la pièce va jusqu'à l'angle
DEVANT_UNE_PORTE = 0.50  # m : ce qu'une porte garde de libre devant elle, de chaque côté : une marche n'y avance pas
JEU_MARCHE = 0.002  # m : la contremarche du haut s'arrête juste sous le sol (pas de faces confondues)
SONDES_PIED = (0.05, 0.15, 0.25, 0.35)  # m : de chaque côté d'un mur, où l'on cherche la pièce sur laquelle donne une ouverture
ALIGNES_T = math.cos(math.radians(10.0))  # deux murs d'un même nœud à moins de 10° l'un de l'autre se prolongent (T)

Point = tuple[float, float]


@dataclass(frozen=True)
class Brique:
    id: str
    categorie: Literal["mur", "sol", "plafond", "menuiserie", "dalle"]
    element: str  # identifiant de l'élément du logement d'où vient la brique
    contour: list[Point]  # sens inverse des aiguilles d'une montre, vu de dessus
    z_bas: float
    z_haut: float
    materiau: str = ""  # choisi à l'habillage (voir moteur/habillage.py)


def plan_de_construction(logement: Logement) -> dict:
    """Le plan complet, prêt à être écrit en JSON et lu par Blender."""
    return {
        "schema": VERSION_PLAN,
        "projet_id": logement.projet_id,
        "briques": [asdict(b) for b in calculer_briques(logement)],
    }


def logement_construit(logement: Logement) -> Logement:
    """Le logement avec ses murs tels qu'ils sont CONSTRUITS (bouts voisins réunis, B1) et ses ouvertures et passe-plats
    recalés sur eux (9/12/2026, mission « base » de NT) : UNE seule version des murs pour toute la maquette (trous, portes,
    fenêtres, plinthes, rideaux). Avant, seuls les trous suivaient les murs réunis ; les menuiseries, plinthes et rideaux
    suivaient les murs lus : quand un bout de mur bougeait (jusqu'à la moitié de son épaisseur), un cadre pouvait sortir de
    son trou. Refaire le calcul sur un logement déjà construit ne change rien."""
    trous = [Ouverture(id=t.id, type="fenetre", mur=t.mur, position=t.position, largeur=t.largeur, hauteur=t.hauteur,
                       allege=t.allege, statut=t.statut, source=t.source, confiance=t.confiance) for t in logement.passe_plats]
    murs, ouvertures = _reunir_les_bouts(logement.murs, [*logement.ouvertures, *trous])
    if murs is logement.murs:
        return logement
    place = {o.id: o.position for o in ouvertures}
    return logement.model_copy(update={
        "murs": murs,
        "ouvertures": [o.model_copy(update={"position": place[o.id]}) for o in logement.ouvertures],
        "passe_plats": [t.model_copy(update={"position": place[t.id]}) for t in logement.passe_plats]})


def calculer_briques(logement: Logement) -> list[Brique]:
    briques: list[Brique] = []
    # un passe-plat (trou sans menuiserie, lu sur les photos) se découpe dans son mur comme une fenêtre ; lui seul : rien
    # d'autre n'en fait une ouverture (ni cadre, ni vitre, ni lumière du jour)
    trous = [Ouverture(id=t.id, type="fenetre", mur=t.mur, position=t.position, largeur=t.largeur, hauteur=t.hauteur,
                       allege=t.allege, statut=t.statut, source=t.source, confiance=t.confiance) for t in logement.passe_plats]
    murs_lus, ouvertures = _reunir_les_bouts(logement.murs, [*logement.ouvertures, *trous])
    ajustements = _ajustements_aux_angles(murs_lus)
    _prolonger_jusqu_aux_faces(murs_lus, ajustements)
    ouvertures_par_mur: dict[str, list[Ouverture]] = {}
    for o in ouvertures:
        ouvertures_par_mur.setdefault(o.mur, []).append(o)

    for mur in murs_lus:
        debut, fin = ajustements[mur.id]
        briques += _briques_du_mur(
            mur,
            hauteur=mur.hauteur or logement.hauteur_sous_plafond,
            t_debut=(-debut[0], -debut[1]),
            t_fin=(mur.longueur + fin[0], mur.longueur + fin[1]),
            ouvertures=ouvertures_par_mur.get(mur.id, []),
        )

    hsp = logement.hauteur_sous_plafond
    sols: dict[str, list[Point]] = {p.id: _sens_direct([_arrondi(pt) for pt in _caler_sur_les_murs(list(p.contour), murs_lus, ajustements)])
                                    for p in logement.pieces}
    _joindre_dans_les_passages(sols, murs_lus)
    for p in logement.pieces:
        contour = sols[p.id]
        briques.append(Brique(f"sol__{p.id}", "sol", p.id, contour, p.niveau, p.niveau))
        briques.append(Brique(f"plafond__{p.id}", "plafond", p.id, contour, hsp, hsp))
        for k, zone in enumerate(p.zones_sol, start=1):
            morceau = _couper_par_convexe(contour, _sens_direct([_arrondi(pt) for pt in zone.contour]))
            if len(morceau) >= 3 and abs(_aire_signee(morceau)) > 1e-4:
                # chaque zone un demi-millimètre au-dessus de la précédente (17/11/2026) : deux zones qui se recouvrent un peu
                # (enveloppes de deux sols voisins) se disputaient chaque point au rendu (tache noire au pied de l'îlot
                # d'app-001) ; la dernière de la liste l'emporte, comme dans le format (les petites sont rangées après les grandes)
                briques.append(Brique(f"zone_sol__{p.id}__{k}", "sol", p.id, _sens_direct(morceau),
                                      p.niveau + ZONE_SOL_Z * k, p.niveau + ZONE_SOL_Z * k))

    murs = {m.id: m for m in murs_lus}
    for o in ouvertures:
        briques.extend(_seuils(murs[o.mur], o, logement))
    briques += _marches(logement, sols, briques, murs, ouvertures)

    from moteur.controle_maquette import jours_a_boucher  # importé ici : il importe Brique de ce module

    briques = briques + jours_a_boucher(briques, hsp)
    return briques + dalles_de_l_immeuble(briques, hsp)


def rectangles(contour) -> list[list[float]]:
    """Un contour de pièce découpé en rectangles [xmin, xmax, ymin, ymax] (bandes horizontales entre les y des sommets, chaque
    bande coupée là où elle est dans le contour). Exact pour les contours à angles droits ; un contour biais est approché (la
    marge des dalles le couvre)."""
    pts = [tuple(map(float, q)) for q in contour]
    ys = sorted({round(y, 4) for _, y in pts})
    sortie = []
    for y0, y1 in zip(ys, ys[1:]):
        ym = (y0 + y1) / 2
        xs = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            if (ya > ym) != (yb > ym):
                xs.append(xa + (ym - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for xg, xd in zip(xs[0::2], xs[1::2]):
            if xd - xg > 1e-3:
                sortie.append([round(xg, 4), round(xd, 4), y0, y1])
    return sortie


def reunir_des_rectangles(rects) -> list[tuple[float, float, float, float]]:
    """La même surface, en rectangles (xmin, xmax, ymin, ymax) qui ne se CHEVAUCHENT PAS (bandes horizontales entre les y des
    rectangles donnés ; dans chaque bande, les morceaux couverts d'un seul tenant ; deux bandes voisines aux mêmes morceaux
    sont réunies)."""
    rects = [tuple(round(float(v), 4) for v in r) for r in rects]
    xs = sorted({v for r in rects for v in r[:2]})
    ys = sorted({v for r in rects for v in r[2:]})
    bandes: list[tuple[float, float, list[tuple[float, float]]]] = []
    for y0, y1 in zip(ys, ys[1:]):
        dedans = [r for r in rects if r[2] < (y0 + y1) / 2 < r[3]]
        suite: list[tuple[float, float]] = []
        for x0, x1 in zip(xs, xs[1:]):
            if any(r[0] < (x0 + x1) / 2 < r[1] for r in dedans):
                if suite and suite[-1][1] == x0:
                    suite[-1] = (suite[-1][0], x1)
                else:
                    suite.append((x0, x1))
        if not suite:
            continue
        if bandes and bandes[-1][1] == y0 and bandes[-1][2] == suite:
            bandes[-1] = (bandes[-1][0], y1, suite)
        else:
            bandes.append((y0, y1, suite))
    return [(xa, xb, y0, y1) for y0, y1, suite in bandes for xa, xb in suite]


def dalles_de_l_immeuble(briques: list[Brique], hsp: float) -> list[Brique]:
    """Une dalle épaisse au-dessus des plafonds et sous les sols des pièces (voir DALLE_EPAISSEUR), qui déborde sur le haut
    des murs. Les dalles ne se chevauchent pas (7/12/2026) : avant, chaque rectangle de chaque pièce avait la sienne, élargie
    de DALLE_DEBORD ; deux voisines se recouvraient alors avec des faces CONFONDUES, que le rendu sort noires (deux blocs
    noirs vus par la grande baie du séjour d'app-002, au bout de l'aile voisine)."""
    sortie = []
    d = DALLE_DEBORD
    for debut, prefixe, z in (("plafond__", "dalle_haut__", (hsp + DALLE_JEU, hsp + DALLE_JEU + DALLE_EPAISSEUR)),
                              ("sol__", "dalle_bas__", (-DALLE_JEU - DALLE_EPAISSEUR, -DALLE_JEU))):
        larges = [(x0 - d, x1 + d, y0 - d, y1 + d) for b in briques if b.id.startswith(debut) for x0, x1, y0, y1 in rectangles(b.contour)]
        for k, (x0, x1, y0, y1) in enumerate(reunir_des_rectangles(larges), start=1):
            sortie.append(Brique(f"{prefixe}{k}", "dalle", "immeuble", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], *z))
    return sortie


Ajustement = tuple[tuple[float, float], tuple[float, float]]


def _ajustements_aux_angles(murs: list[Mur]) -> dict[str, Ajustement]:
    """De combien rallonger (positif) ou raccourcir (négatif) chaque bout de mur.

    Pour chaque mur : (début, fin), et pour chaque bout deux valeurs, une par face
    (face droite n = -e/2, face gauche n = +e/2 ; « gauche » en allant du début à la fin).

    Angle droit : deux murs dessinés par leur axe se rejoignent au milieu de leur
    épaisseur ; sans correction, il manquerait un petit carré dans l'angle. On rallonge
    donc le premier mur de la demi-épaisseur du second, et on raccourcit le second de
    la demi-épaisseur du premier (mêmes valeurs pour les deux faces).

    Autre angle (A3 : pans coupés, arrondis) : coupe d'onglet. Les faces intérieures des
    deux murs se croisent en un point, les faces extérieures en un autre ; chaque mur
    s'arrête sur la ligne qui joint ces deux points. Ils se touchent sans se chevaucher.
    """
    ajustements = {m.id: [[0.0, 0.0], [0.0, 0.0]] for m in murs}
    bouts: list[tuple[Mur, int, Point]] = []
    for m in murs:
        bouts += [(m, 0, m.debut), (m, 1, m.fin)]

    deja_vus: set[int] = set()
    for i, (mur_a, bout_a, point) in enumerate(bouts):
        if i in deja_vus:
            continue
        groupe = [
            j for j, (_, _, autre) in enumerate(bouts)
            if j != i and math.dist(point, autre) < PRECISION
        ]
        if not groupe:
            continue
        if len(groupe) > 1:
            membres = [i, *groupe]
            if not _est_un_t(bouts, membres):
                noms = ", ".join(sorted({bouts[k][0].id for k in membres}))
                raise ValueError(f"plus de deux murs se rejoignent en {point} : {noms} (non géré)")
            # T ou croix : les murs alignés passent bout à bout ; les autres s'arrêtent sur leur FACE (B1). S'ils entraient
            # jusqu'à l'axe, deux murs se recouvriraient : leurs dessus, à la même hauteur, se font de l'ombre au rendu (carrés noirs).
            d = {k: _sortante(bouts[k][0], bouts[k][1]) for k in membres}
            a, b = min(((x, y) for x in membres for y in membres if x < y), key=lambda xy: _scalaire(d[xy[0]], d[xy[1]]))
            demi = max(bouts[a][0].epaisseur, bouts[b][0].epaisseur) / 2
            for k in membres:
                if k in (a, b):
                    continue
                sinus = max(abs(d[k][0] * d[a][1] - d[k][1] * d[a][0]), 0.3)  # en biais : un peu plus à reculer
                recul = demi / sinus
                mur_k, bout_k, _ = bouts[k]
                ajustements[mur_k.id][bout_k] = [-recul, -recul]
            deja_vus |= set(membres)
            continue
        j = groupe[0]
        deja_vus |= {i, j}
        mur_b, bout_b, _ = bouts[j]
        produit = abs(_scalaire(_direction(mur_a), _direction(mur_b)))
        if produit > PRESQUE_ALIGNES:
            continue  # murs dans le prolongement l'un de l'autre : rien à corriger (un onglet sur un angle minuscule exploserait)
        if produit > PRECISION:
            onglets = {m.id: (b, list(_onglet(m, b, n_, _)))
                       for (m, b), (n_, _) in (((mur_a, bout_a), (mur_b, bout_b)), ((mur_b, bout_b), (mur_a, bout_a)))}
            # Un onglet plus long que ça n'existe pas dans un logement : l'angle est trop aigu (moins de ~12° pour des murs
            # de 30 cm), c'est une lecture imprécise de deux murs alignés.
            limite = max(1.0, 2 * (mur_a.epaisseur + mur_b.epaisseur))
            if all(abs(v) <= limite for _, vals in onglets.values() for v in vals):  # sinon : comme des murs alignés
                for id_, (b, vals) in onglets.items():
                    ajustements[id_][b] = vals
            continue
        for k in (0, 1):
            ajustements[mur_a.id][bout_a][k] += mur_b.epaisseur / 2
            ajustements[mur_b.id][bout_b][k] -= mur_a.epaisseur / 2

    return {k: ((v[0][0], v[0][1]), (v[1][0], v[1][1])) for k, v in ajustements.items()}


def _sortante(mur: Mur, bout: int) -> Point:
    """La direction du mur en partant du bout `bout` vers l'intérieur du mur."""
    u = _direction(mur)
    return u if bout == 0 else (-u[0], -u[1])


def _est_un_t(bouts: list[tuple[Mur, int, Point]], membres: list[int]) -> bool:
    """Parmi les murs d'un même nœud, deux sont-ils dans le prolongement l'un de l'autre (T ou croix) ?"""
    d = [_sortante(bouts[k][0], bouts[k][1]) for k in membres]
    return any(_scalaire(d[a], d[b]) < -ALIGNES_T for a in range(len(d)) for b in range(a + 1, len(d)))


def _reunir_les_bouts(murs: list[Mur], ouvertures: list[Ouverture]) -> tuple[list[Mur], list[Ouverture]]:
    """Les bouts de murs à moins de TOLERANCE_NOEUD (ou de la moitié de l'épaisseur du plus mince) les uns des autres,
    réunis en leur point moyen (B1).

    Une lecture pose rarement deux bouts EXACTEMENT au même point (fr-031 : 113 et 108 px) ; sans cela, l'angle n'est pas
    fermé et il reste un jour dans la maquette. Les ouvertures restent à leur place dans la pièce : leur position, comptée
    depuis le début du mur, suit le déplacement de ce début. Un mur dont les deux bouts tomberaient au même point n'est pas
    touché."""
    bouts = [(k, b, m.debut if b == 0 else m.fin) for k, m in enumerate(murs) for b in (0, 1)]
    parent = list(range(len(bouts)))

    def racine(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(bouts)):
        for j in range(i + 1, len(bouts)):
            ki, kj = bouts[i][0], bouts[j][0]
            # Plus proches que la moitié de l'épaisseur du plus mince des deux murs : c'est forcément le même coin (fr-031 :
            # deux morceaux d'un mur extérieur de 22-25 cm s'arrêtaient à 3,5 cm l'un de l'autre → carré noir au rendu).
            tol = max(TOLERANCE_NOEUD, 0.5 * min(murs[ki].epaisseur, murs[kj].epaisseur))
            if ki != kj and math.dist(bouts[i][2], bouts[j][2]) < tol:
                parent[racine(i)] = racine(j)
    groupes: dict[int, list[int]] = {}
    for i in range(len(bouts)):
        groupes.setdefault(racine(i), []).append(i)
    nouveaux = [[m.debut, m.fin] for m in murs]
    for membres in groupes.values():
        if len(membres) < 2:
            continue
        if len(membres) > 2 and not _est_un_t([(murs[k], b, p) for k, b, p in bouts], membres):
            continue  # trois murs ou plus sans prolongement : les réunir créerait un nœud que la 3D ne sait pas faire
        cx = sum(bouts[i][2][0] for i in membres) / len(membres)
        cy = sum(bouts[i][2][1] for i in membres) / len(membres)
        for i in membres:
            k, b, _ = bouts[i]
            nouveaux[k][b] = (cx, cy)
    sortie, decalage = [], {}
    for m, (debut, fin) in zip(murs, nouveaux):
        if (debut, fin) == (m.debut, m.fin) or math.dist(debut, fin) < 10 * TOLERANCE_NOEUD:
            sortie.append(m)
            continue
        u = _direction(m)
        decalage[m.id] = (debut[0] - m.debut[0]) * u[0] + (debut[1] - m.debut[1]) * u[1]
        sortie.append(m.model_copy(update={"debut": debut, "fin": fin}))
    if not decalage:
        return murs, ouvertures
    longueurs = {m.id: m.longueur for m in sortie}
    ouv = []
    for o in ouvertures:
        if o.mur in decalage:
            pos = min(max(0.0, o.position - decalage[o.mur]), max(0.0, longueurs[o.mur] - o.largeur))
            o = o.model_copy(update={"position": pos})
        ouv.append(o)
    return sortie, ouv


def _prolonger_jusqu_aux_faces(murs: list[Mur], ajustements: dict[str, Ajustement]) -> None:
    """Chaque bout de mur LIBRE (qui ne rejoint aucun autre bout) et qui touche un autre mur est coupé sur la bonne face (B1).

    Une lecture pose les bouts à peu près : un mur s'arrête 1 ou 2 cm avant la face d'un autre (une fente laisse passer le
    jour), entre dedans jusqu'à son axe (un « T » lu ainsi), ou le traverse et dépasse (un angle en L dont les deux traits se
    croisent, fr-030). Deux murs l'un dans l'autre ont leurs dessus à la même hauteur, qui se font de l'ombre au rendu : des
    carrés noirs à chaque jonction. Règle : le mur s'arrête sur la face de l'autre par laquelle il arrive ; dans un angle en L
    croisé, l'un des deux va jusqu'à la face extérieure de l'autre (l'angle reste plein) et l'autre s'arrête sur sa face.
    Hors de ces cas (bout loin de tout mur, mur parallèle), rien ne change."""
    libres = []
    for m in murs:
        for b in (0, 1):
            p = m.debut if b == 0 else m.fin
            if not any(math.dist(p, q) < PRECISION for n in murs if n is not m for q in (n.debut, n.fin)):
                libres.append((m, b, p))
    sin_min = math.sin(math.radians(10.0))
    libres = _coins_en_biais(libres, murs, ajustements, sin_min)
    for m, b, p in libres:
        dedans = _sortante(m, b)  # du bout vers le corps du mur
        dehors = (-dedans[0], -dedans[1])  # au-delà du bout
        recul = min(1.0, m.longueur / 2)
        corps = (p[0] + dedans[0] * recul, p[1] + dedans[1] * recul)  # un point du corps du mur, en retrait du bout
        for autre in murs:
            if autre is m:
                continue
            v = _direction(autre)
            n = (-v[1], v[0])
            rel = (p[0] - autre.debut[0], p[1] - autre.debut[1])
            s = _scalaire(rel, v)
            face = autre.epaisseur / 2
            if not -face <= s <= autre.longueur + face:
                continue
            k = _scalaire(dehors, n)  # de combien la distance (signée) à l'axe de l'autre change quand le mur avance
            if abs(k) <= sin_min:
                continue  # parallèles
            d = _scalaire(rel, n)
            d_corps = _scalaire((corps[0] - autre.debut[0], corps[1] - autre.debut[1]), n)
            if abs(d_corps) <= face:
                continue  # le corps du mur est dans l'autre : ce n'est pas un bout qui arrive sur lui
            cote = 1.0 if d_corps > 0 else -1.0
            if k * cote >= 0:
                continue  # en avançant, le mur s'éloigne de l'autre
            t_proche = (cote * face - d) / k  # avancer de ça amène le bout sur la face par laquelle il arrive
            t_loin = (-cote * face - d) / k  # … sur la face opposée
            if 0 < t_proche <= TOLERANCE_NOEUD:
                rallonge = t_proche  # fente : prolongé jusqu'à la face
            elif t_proche <= 0 and t_loin >= -DEPASSEMENT_MAX:
                croise = any(math.dist(p, q) < m.epaisseur + autre.epaisseur for q in (autre.debut, autre.fin))
                rallonge = t_loin if croise and m.id < autre.id else t_proche
            else:
                continue
            if abs(rallonge) <= PRECISION:
                break
            av = ajustements[m.id]
            av_bout = (av[b][0] + rallonge, av[b][1] + rallonge)
            ajustements[m.id] = (av_bout, av[1]) if b == 0 else (av[0], av_bout)
            break


def _coins_en_biais(libres: list[tuple[Mur, int, Point]], murs: list[Mur], ajustements: dict[str, Ajustement],
                    sin_min: float) -> list[tuple[Mur, int, Point]]:
    """Les COINS EN BIAIS lus sans que leurs deux bouts se touchent : coupés d'onglet comme s'ils se touchaient ; rend les
    bouts libres qui restent (11/12/2026).

    Pourquoi : séjour d'app-001, un mur mince de 8 cm rejoint un mur de 30 cm en biais (pan coupé) ; leurs bouts, lus à 7 cm
    l'un de l'autre, n'étaient pas réunis (plus loin que la demi-épaisseur du plus mince). La règle de l'angle « croisé »
    (l'un va jusqu'à la face extérieure de l'autre, l'autre s'arrête sur sa face) coupait alors le mur mince sur la face de
    l'autre PROLONGÉE au-delà de son bout, 34 cm trop tôt : un trou de 17 cm dans le mur extérieur, par où passait le jour.
    Cette règle ne ferme un angle que s'il est d'équerre : un bout coupé droit ne suit pas la face d'un mur en biais, il
    laisse un coin ouvert, large de (demi-épaisseur) × (cosinus / sinus de l'angle).

    Comment : deux bouts LIBRES de deux murs, plus proches que la somme de leurs épaisseurs (la mesure de l'angle « croisé »),
    dont les murs ne sont pas alignés (à 10° près), dont les axes se croisent près des deux bouts, et pour lesquels la règle
    de l'angle croisé laisserait un coin ouvert de plus de TOLERANCE_NOEUD (3 cm : 11° d'écart à l'équerre pour un mur de
    30 cm), reçoivent la coupe d'onglet des bouts qui se touchent (_onglet : chaque face s'arrête au croisement avec la même
    face de l'autre). Les paires sont prises de la plus serrée à la plus lâche, un bout ne sert qu'une fois.
    Un coin où arrive un TROISIÈME mur (un de ses bouts dans le coin, ou sa matière sous l'un des deux bouts) n'est pas
    touché : l'onglet de deux murs sur trois les ferait se recouvrir (fr-003, fr-017) ; les autres règles s'en chargent."""
    def loin_des_autres(m: Mur, n: Mur, p: Point, q: Point) -> bool:
        coin = max(m.epaisseur, n.epaisseur)
        for w in murs:
            if w is m or w is n:
                continue
            if any(math.dist(e, r) < coin for e in (w.debut, w.fin) for r in (p, q)):
                return False
            d = _direction(w)
            for r in (p, q):
                s = min(max(_scalaire((r[0] - w.debut[0], r[1] - w.debut[1]), d), 0.0), w.longueur)
                if math.dist(r, (w.debut[0] + d[0] * s, w.debut[1] + d[1] * s)) < w.epaisseur / 2 + TOLERANCE_NOEUD:
                    return False
        return True

    paires = sorted((math.dist(p, q), i, j) for i, (m, _, p) in enumerate(libres) for j, (n, _, q) in enumerate(libres)
                    if i < j and m is not n and math.dist(p, q) < m.epaisseur + n.epaisseur)
    pris: set[int] = set()
    for _, i, j in paires:
        if i in pris or j in pris:
            continue
        (m, b, p), (n, c, q) = libres[i], libres[j]
        u, v = _direction(m), _direction(n)
        croix = u[0] * v[1] - u[1] * v[0]
        if abs(croix) < sin_min:
            continue  # alignés : rien à couper
        if max(m.epaisseur, n.epaisseur) / 2 * abs(_scalaire(u, v) / croix) <= TOLERANCE_NOEUD:
            continue  # d'équerre, ou presque : la règle de l'angle croisé le ferme
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / croix
        x = (p[0] + u[0] * t, p[1] + u[1] * t)  # là où les deux axes se croisent
        portee = m.epaisseur + n.epaisseur
        if math.dist(x, p) >= portee or math.dist(x, q) >= portee or not loin_des_autres(m, n, p, q):
            continue
        onglets = {m.id: (b, _onglet(m, b, n, c)), n.id: (c, _onglet(n, c, m, b))}
        if any(abs(val) > max(1.0, 2 * portee) for _, vals in onglets.values() for val in vals):
            continue  # un onglet aussi long n'existe pas (voir _ajustements_aux_angles)
        for id_, (bout, vals) in onglets.items():
            av = ajustements[id_]
            ajustements[id_] = (tuple(vals), av[1]) if bout == 0 else (av[0], tuple(vals))
        pris |= {i, j}
    return [l for k, l in enumerate(libres) if k not in pris]


def _caler_sur_les_murs(contour: list[Point], murs: list[Mur], ajustements: dict[str, Ajustement] | None = None) -> list[Point]:
    """Le contour d'une pièce, chaque côté posé sur la face du mur qu'il longe (B1).

    Un côté est calé sur une face si elle lui est parallèle (à 2° près), tournée vers la pièce, à moins de CALAGE_SOL, et si
    elle le longe sur au moins 90 % de sa longueur (un côté qui ne longe qu'un bout de mur
    déborderait, au-delà du bout, sur la pièce voisine : fr-038). Les sommets deviennent les croisements des côtés calés. Si le
    calage déforme trop la pièce (surface changée de plus de 20 %), le contour d'origine est gardé.

    (11/12/2026) Avec `ajustements`, une face va jusqu'où le mur est CONSTRUIT (rallongé dans un angle, jusqu'à la face
    extérieure de son voisin) : séjour d'app-001, une cloison de 8 cm lue 14 cm trop courte, rallongée de 32 cm par l'angle,
    ne longeait « que » 75 % du côté de la pièce ; le sol s'arrêtait à 3,6 cm d'elle, un jour au pied du mur.

    (11/12/2026) LE BOUT D'UN MUR est une face lui aussi. Séjours d'app-004 et d'app-005 : le conduit de cheminée est un mur
    court collé contre un autre ; la lecture creuse le contour de la pièce autour de lui 13 à 25 cm trop large de chaque
    côté (elle prolonge d'une demi-épaisseur un bout qu'elle croit continué par le mur voisin) et un peu de biais. Le sol
    s'arrêtait avant les flancs du conduit ; le vide était bouché au sol et au plafond, mais plinthes et corniches, qui
    suivent le contour, s'arrêtaient net de chaque côté et laissaient les flancs nus. Un côté qu'aucune face ne cale, court
    (il ne dépasse pas le bout de plus de CALAGE_SOL), en face du bout CONSTRUIT d'un mur coupé droit et à découvert
    (_bouts_a_decouvert), à moins de sa demi-épaisseur + CALAGE_BOUT, à peu près parallèle à lui (BIAIS_BOUT), est posé
    sur ce bout. Les faces passent d'abord : rien de ce qui était calé avant ne change.

    (26/12/2026) UN CÔTÉ ENFOUI DANS LE MUR remonte à sa face, même à plus de CALAGE_SOL (jusqu'à l'axe du mur, et ENFOUI au-delà), s'il a
    au moins COTE_ENFOUI de long et si le mur est CONSTRUIT tout du long. Séjour et entrée d'app-004 : le vide du plan refermé en
    muret autour du passe-plat (moteur/equipements.py) avait deux sols qui se rejoignaient au milieu, comme sous un passage ;
    à 11 et 14 cm sous la face d'un mur de 26, la plinthe et la corniche, qui suivent le contour, étaient cachées dans le mur.

    (26/12/2026) UN PETIT CÔTÉ LU DE TRAVERS est parallèle lui aussi : jusqu'à 10° (BIAIS_BOUT), tant que ses deux bouts ne s'écartent pas
    de plus de TOLERANCE_NOEUD de la direction du mur. Entrée d'app-004 : le côté de 13 cm qui passe devant le bout d'un mur était lu à
    5° (1,2 cm d'un bout à l'autre) et gardé tel quel ; la plinthe s'arrêtait 1,3 cm avant l'angle, une fente claire. Une face
    vraiment parallèle passe toujours avant."""
    pts = _sens_direct(contour)
    n = len(pts)
    if n < 3:
        return contour
    faces = []
    for m in murs:
        u = _direction(m)
        g = (-u[1], u[0])
        aj = ajustements.get(m.id) if ajustements else None
        for k, cote in enumerate((-1.0, 1.0)):  # face droite (ajustement 0), face gauche (ajustement 1)
            off = cote * m.epaisseur / 2
            origine = (m.debut[0] + g[0] * off, m.debut[1] + g[1] * off)
            t0, t1 = -m.epaisseur / 2, m.longueur + m.epaisseur / 2
            construit = (-aj[0][k], m.longueur + aj[1][k]) if aj else (0.0, m.longueur)
            if aj:
                t0, t1 = min(t0, construit[0]), max(t1, construit[1])
            faces.append((origine, u, (g[0] * cote, g[1] * cote), t0, t1, m.epaisseur / 2 + ENFOUI, construit))
    bouts = _bouts_a_decouvert(murs, ajustements)
    sin_max = math.sin(math.radians(2.0))
    lignes: list[tuple[Point, Point] | None] = []
    portees: list[float] = []  # jusqu'où un sommet posé sur la ligne de ce côté peut s'éloigner de sa place lue
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        L = math.dist(a, b)
        if L < 1e-3:
            lignes.append(None)
            portees.append(0.0)
            continue
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        dedans = (-d[1], d[0])  # contour dans le sens direct : la pièce est à gauche du côté
        milieu = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        meilleure, rang_min = None, (True, math.inf)
        for origine, u, normale, t0, t1, fond, construit in faces:
            biais = abs(d[0] * u[1] - d[1] * u[0])
            de_travers = biais > sin_max
            if _scalaire(normale, dedans) < BIAIS_BOUT or (de_travers and L * biais > TOLERANCE_NOEUD):
                continue
            ecart = _scalaire((milieu[0] - origine[0], milieu[1] - origine[1]), normale)
            if abs(ecart) > CALAGE_SOL:
                if L < COTE_ENFOUI or not -fond <= ecart < 0:
                    continue
                t0, t1 = construit
            ecart = abs(ecart)
            ta = _scalaire((a[0] - origine[0], a[1] - origine[1]), u)
            tb = _scalaire((b[0] - origine[0], b[1] - origine[1]), u)
            commun = min(max(ta, tb), t1) - max(min(ta, tb), t0)
            if (de_travers, ecart) <= rang_min and commun >= 0.9 * L:
                meilleure, rang_min = (origine, u), (de_travers, ecart)
        portee = 2 * CALAGE_SOL
        if meilleure is None:  # aucune face : le bout d'un mur ?
            au_plus_pres = None
            for bout, tranche, dehors, demi in bouts:
                biais = abs(_scalaire(d, dehors))  # sinus de l'angle entre le côté et la tranche du mur
                if _scalaire(dehors, dedans) < BIAIS_BOUT or (biais > sin_max and L * biais > TOLERANCE_NOEUD):
                    continue
                ecart = _scalaire((milieu[0] - bout[0], milieu[1] - bout[1]), dehors)
                ta = _scalaire((a[0] - bout[0], a[1] - bout[1]), tranche)
                tb = _scalaire((b[0] - bout[0], b[1] - bout[1]), tranche)
                commun = min(max(ta, tb), demi) - max(min(ta, tb), -demi)
                if (-CALAGE_SOL <= ecart <= demi + CALAGE_BOUT and commun >= max(L - CALAGE_SOL, 0.5 * L)
                        and (au_plus_pres is None or abs(ecart) < au_plus_pres)):
                    meilleure, au_plus_pres, portee = (bout, tranche), abs(ecart), demi + CALAGE_BOUT + CALAGE_SOL
        portees.append(portee)
        lignes.append(meilleure if meilleure is not None else (a, d))
    sortie = []
    for k in range(n):
        avant, apres = lignes[k - 1], lignes[k]
        if avant is None or apres is None:
            sortie.append(pts[k])
            continue
        (p, u), (q, v) = avant, apres
        det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-6:  # côtés dans le prolongement l'un de l'autre : on garde le sommet, ramené sur la ligne
            t = _scalaire((pts[k][0] - q[0], pts[k][1] - q[1]), v)
            sortie.append((q[0] + v[0] * t, q[1] + v[1] * t))
            continue
        t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
        x = (p[0] + u[0] * t, p[1] + u[1] * t)
        sortie.append(x if math.dist(x, pts[k]) <= max(portees[k - 1], portees[k]) else pts[k])
    sortie = [p for k, p in enumerate(sortie) if math.dist(p, sortie[k - 1]) > PRECISION]  # (un côté remonté à la face en a mangé deux)
    a0, a1 = abs(_aire_signee(pts)), abs(_aire_signee(sortie))
    if a0 <= 0 or abs(a1 / a0 - 1) > 0.20:
        return contour
    return sortie


def _joindre_dans_les_passages(sols: dict[str, list[Point]], murs: list[Mur]) -> None:
    """Deux sols qui se font face à moins de TOLERANCE_NOEUD l'un de l'autre n'ont pas de mur entre eux (il serait plus épais) : c'est un passage,
    et ils s'y touchent. (26/12/2026) Entre l'entrée et le séjour d'app-004, chaque pièce avait lu SA ligne du passage, 1,4 cm à côté de l'autre :
    la plinthe du mur qui les longe toutes les deux avait une fente à cet endroit. Les deux côtés vont au milieu ; celui qui longe un mur, ou
    qui continue tout droit après le passage, ne bouge pas : c'est l'autre qui le rejoint."""
    droit = math.sin(math.radians(2.0))

    def le_long_d_un_mur(a: Point, b: Point) -> bool:
        for m in murs:
            if m.longueur < PRECISION:
                continue
            u = _direction(m)
            ra, rb = ((p[0] - m.debut[0], p[1] - m.debut[1]) for p in (a, b))
            ta, tb, ea, eb = _scalaire(ra, u), _scalaire(rb, u), ra[0] * u[1] - ra[1] * u[0], rb[0] * u[1] - rb[1] * u[0]
            if abs(tb - ta) > 0 and abs(eb - ea) < droit * math.dist(a, b) and min(max(ta, tb), m.longueur) - max(min(ta, tb), 0.0) > CALAGE_SOL:
                milieu = (max(min(ta, tb), 0.0) + min(max(ta, tb), m.longueur)) / 2
                if abs(abs(ea + (eb - ea) * (milieu - ta) / (tb - ta)) - m.epaisseur / 2) < 0.005:
                    return True
        return False

    cotes = []  # (pièce, rang, a, b, longueur, direction, ne bouge pas)
    for piece, c in sols.items():
        n = len(c)
        direction = [((c[(k + 1) % n][0] - c[k][0]) / max(math.dist(c[k], c[(k + 1) % n]), PRECISION),
                      (c[(k + 1) % n][1] - c[k][1]) / max(math.dist(c[k], c[(k + 1) % n]), PRECISION)) for k in range(n)]
        for k in range(n):
            a, b, d = c[k], c[(k + 1) % n], direction[k]
            if (L := math.dist(a, b)) >= COTE_ENFOUI:
                tout_droit = any(abs(d[0] * e[1] - d[1] * e[0]) < 1 - BIAIS_BOUT for e in (direction[k - 1], direction[(k + 1) % n]))
                cotes.append((piece, k, a, b, L, d, tout_droit or le_long_d_un_mur(a, b)))
    neuves: dict[tuple[str, int], tuple[Point, Point]] = {}
    for i, (piece, k, a, b, L, d, fixe) in enumerate(cotes):
        for autre, j, p, q, M, e, fixe2 in cotes[i + 1:]:
            if autre == piece or _scalaire(d, e) > 0 or abs(d[0] * e[1] - d[1] * e[0]) > droit or (fixe and fixe2):
                continue
            tp, tq = (_scalaire((x[0] - a[0], x[1] - a[1]), d) for x in (p, q))
            de, jusqu = max(0.0, tq), min(L, tp)
            if jusqu - de < 0.9 * min(L, M):
                continue
            t = (de + jusqu) / 2
            ici = (a[0] + d[0] * t, a[1] + d[1] * t)
            la = (q[0] - e[0] * (t - tq), q[1] - e[1] * (t - tq))
            if not PRECISION < math.dist(ici, la) <= TOLERANCE_NOEUD:
                continue
            ligne = (ici, d) if fixe else (la, e) if fixe2 else (((ici[0] + la[0]) / 2, (ici[1] + la[1]) / 2), d)
            for cle, bouge in (((piece, k), not fixe), ((autre, j), not fixe2)):
                if bouge:
                    neuves.setdefault(cle, ligne)
    for piece, c in list(sols.items()):
        n = len(c)
        lignes = [neuves.get((piece, k)) or (c[k], (c[(k + 1) % n][0] - c[k][0], c[(k + 1) % n][1] - c[k][1])) for k in range(n)]
        if not any((piece, k) in neuves for k in range(n)):
            continue
        sortie = []
        for k in range(n):
            (p, u), (q, v) = lignes[k - 1], lignes[k]
            det = u[0] * v[1] - u[1] * v[0]
            if (piece, k) not in neuves and (piece, (k - 1) % n) not in neuves or abs(det) < PRECISION:
                sortie.append(c[k])
                continue
            t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / det
            x = _arrondi((p[0] + u[0] * t, p[1] + u[1] * t))
            sortie.append(x if math.dist(x, c[k]) <= 2 * TOLERANCE_NOEUD else c[k])
        sols[piece] = sortie


def _bouts_a_decouvert(murs: list[Mur], ajustements: dict[str, Ajustement] | None) -> list[tuple[Point, Point, Point, float]]:
    """Les bouts de murs coupés DROIT qu'aucun autre mur ne recouvre (le flanc d'un conduit, le bout d'une cloison qui
    s'arrête dans la pièce) : pour chacun, le milieu du bout tel qu'il est CONSTRUIT, la direction de sa tranche, la
    direction vers le dehors du mur, et sa demi-épaisseur. Un bout coupé d'onglet (angle en biais) n'en est pas un ; un
    bout derrière lequel passe un autre mur (angle, té) non plus."""
    def construit(m: Mur) -> tuple[float, float]:  # où le mur est construit, le long de son axe
        aj = ajustements.get(m.id) if ajustements else None
        return (-max(aj[0]), m.longueur + max(aj[1])) if aj else (0.0, m.longueur)

    bouts = []
    for m in murs:
        if m.longueur < PRECISION:
            continue
        u = _direction(m)
        aj = ajustements.get(m.id) if ajustements else None
        for b in (0, 1):
            coupe = aj[b] if aj else (0.0, 0.0)
            if abs(coupe[0] - coupe[1]) > PRECISION:
                continue  # coupe d'onglet : pas une tranche droite
            t = -coupe[0] if b == 0 else m.longueur + coupe[0]
            p = (m.debut[0] + u[0] * t, m.debut[1] + u[1] * t)
            dehors = (-u[0], -u[1]) if b == 0 else u
            sonde = (p[0] + dehors[0] * TOLERANCE_NOEUD, p[1] + dehors[1] * TOLERANCE_NOEUD)
            for autre in murs:
                if autre is m or autre.longueur < PRECISION:
                    continue
                v = _direction(autre)
                rel = (sonde[0] - autre.debut[0], sonde[1] - autre.debut[1])
                s0, s1 = construit(autre)
                if s0 <= _scalaire(rel, v) <= s1 and abs(rel[0] * v[1] - rel[1] * v[0]) <= autre.epaisseur / 2:
                    break  # un autre mur passe derrière ce bout
            else:
                bouts.append((p, (-u[1], u[0]), dehors, m.epaisseur / 2))
    return bouts


def _onglet(mur: Mur, bout: int, autre: Mur, bout_autre: int) -> tuple[float, float]:
    """Coupe d'onglet du bout `bout` de `mur` contre `autre` : l'ajustement de chaque face."""
    u, v = _direction(mur), _direction(autre)
    g, h = (-u[1], u[0]), (-v[1], v[0])
    # directions qui partent du point de rencontre, le long de chaque mur
    d_mur = (u[0], u[1]) if bout == 0 else (-u[0], -u[1])
    d_autre = (v[0], v[1]) if bout_autre == 0 else (-v[0], -v[1])
    # face intérieure = celle tournée vers l'autre mur
    signe_mur = 1.0 if _scalaire(g, d_autre) > 0 else -1.0
    signe_autre = 1.0 if _scalaire(h, d_mur) > 0 else -1.0
    sortie = []
    for n in (-mur.epaisseur / 2, mur.epaisseur / 2):
        interieure = (n > 0) == (signe_mur > 0)
        m = autre.epaisseur / 2 * (signe_autre if interieure else -signe_autre)
        # mur.debut + g*n + u*t = autre.debut + h*m + v*s  →  t
        px = autre.debut[0] + h[0] * m - mur.debut[0] - g[0] * n
        py = autre.debut[1] + h[1] * m - mur.debut[1] - g[1] * n
        det = u[0] * (-v[1]) - u[1] * (-v[0])
        t = (px * (-v[1]) - py * (-v[0])) / det
        sortie.append(-t if bout == 0 else t - mur.longueur)
    return sortie[0], sortie[1]


def _briques_du_mur(
    mur: Mur, hauteur: float, t_debut: tuple[float, float], t_fin: tuple[float, float],
    ouvertures: list[Ouverture],
) -> list[Brique]:
    """Découpe un mur autour de ses ouvertures.

    `t` est la distance le long de l'axe du mur, mesurée depuis son début ; les bouts
    t_debut et t_fin donnent une valeur par face (droite, gauche) : coupe d'onglet.
    """
    briques: list[Brique] = []
    if not ouvertures:
        # Mur sans ouverture : une seule brique. Un tout petit mur entre deux onglets ne doit pas
        # avoir de faces qui se croisent.
        t_fin = (max(t_fin[0], t_debut[0]), max(t_fin[1], t_debut[1]))
        if max(t_fin[0] - t_debut[0], t_fin[1] - t_debut[1]) <= PRECISION:
            return []
        return [Brique(f"{mur.id}__plein_1", "mur", mur.id, _rectangle(mur, t_debut, t_fin), 0.0, hauteur)]
    curseur = t_debut
    numero = 0
    debut_libre, fin_libre = max(t_debut), min(t_fin)  # entre les deux, le mur est à lui ; au-delà, c'est l'angle
    for o in sorted(ouvertures, key=lambda o: o.position):
        gauche, droite = o.position, o.position + o.largeur
        if debut_libre - ANGLE_OUVERTURE_MAX <= gauche < debut_libre:
            gauche = debut_libre
        if fin_libre < droite <= fin_libre + ANGLE_OUVERTURE_MAX:
            droite = fin_libre
        if (gauche, droite) != (o.position, o.position + o.largeur) and droite - gauche < OUVERTURE_MIN:
            raise ValueError(f"l'ouverture {o.id} est presque entièrement dans l'angle du mur {mur.id}")
        if gauche < max(curseur) - RECOUVREMENT_TOLERE:
            raise ValueError(
                f"l'ouverture {o.id} chevauche une autre ouverture ou l'angle du mur {mur.id}"
            )
        gauche = max(gauche, max(curseur))  # arrondi d'une lecture : deux ouvertures qui se touchent à quelques mm près
        if gauche - min(curseur) > PRECISION:
            numero += 1
            briques.append(
                Brique(f"{mur.id}__plein_{numero}", "mur", mur.id,
                       _rectangle(mur, curseur, gauche), 0.0, hauteur)
            )
        if o.allege > PRECISION:
            briques.append(
                Brique(f"{mur.id}__allege_{o.id}", "mur", mur.id,
                       _rectangle(mur, gauche, droite), 0.0, o.allege)
            )
        haut = o.allege + o.hauteur
        if hauteur - haut > PRECISION:
            briques.append(
                Brique(f"{mur.id}__linteau_{o.id}", "mur", mur.id,
                       _rectangle(mur, gauche, droite), haut, hauteur)
            )
        curseur = (droite, droite)

    reste = min(t_fin) - max(curseur)
    if reste < -PRECISION:
        derniere = max(ouvertures, key=lambda o: o.position)
        raise ValueError(f"l'ouverture {derniere.id} du mur {mur.id} empiète sur son angle")
    if max(t_fin) - min(curseur) > PRECISION:
        numero += 1
        briques.append(
            Brique(f"{mur.id}__plein_{numero}", "mur", mur.id,
                   _rectangle(mur, curseur, t_fin), 0.0, hauteur)
        )
    return briques


SONDE_SEUIL_M = 0.15  # m : de chaque côté du mur, où l'on cherche la pièce dont le seuil prend le sol


def _dans_le_contour(point: Point, contour) -> bool:
    x, y = point
    dedans = False
    for (x1, y1), (x2, y2) in zip(contour, [*contour[1:], contour[0]]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dedans = not dedans
    return dedans


def _seuils(mur: Mur, o: Ouverture, logement: Logement) -> list[Brique]:
    """Le sol sous une porte (9/12/2026, mission « base » de NT) : chaque moitié de l'épaisseur du mur prend le sol de la
    pièce de son côté (la limite tombe sous le vantail, comme dans un vrai logement), au lieu d'un gris uni qui coupait le
    parquet à chaque porte. Un côté sans pièce (palier, dehors) prend le sol de l'autre côté. Sans pièce d'aucun côté :
    l'ancien seuil gris (élément = la porte)."""
    pied = pied_de_l_ouverture(mur, o, logement)
    if abs(o.allege - pied) > PRECISION:
        return []  # une fenêtre, ou une ouverture qui ne part pas du sol de sa pièce : pas de seuil
    # (12/12/2026) sous une ouverture qui part d'un sol surélevé, il y a un morceau de mur (l'allège) : le seuil est posé
    # un demi-millimètre au-dessus (pas de faces confondues)
    z = pied + (ZONE_SOL_Z if pied > PRECISION else 0.0)
    ux, uy = _direction(mur)
    gx, gy = -uy, ux
    t = o.position + o.largeur / 2
    milieu = (mur.debut[0] + ux * t, mur.debut[1] + uy * t)
    cote = []
    for signe in (-1.0, 1.0):
        d = mur.epaisseur / 2 + SONDE_SEUIL_M
        point = (milieu[0] + gx * d * signe, milieu[1] + gy * d * signe)
        cote.append(next((p.id for p in logement.pieces if _dans_le_contour(point, p.contour)), None))
    droite, gauche = cote
    if droite is None and gauche is None:
        return [Brique(f"seuil__{o.id}", "sol", o.id, _rectangle(mur, o.position, o.position + o.largeur), z, z)]
    droite, gauche = droite or gauche, gauche or droite
    niveau = {p.id: p.niveau for p in logement.pieces}
    if niveau[droite] < pied - PRECISION:  # entre deux niveaux, la porte est en haut : son seuil a le sol de la pièce haute
        droite = gauche
    if niveau[gauche] < pied - PRECISION:
        gauche = droite
    e = mur.epaisseur / 2
    return [Brique(f"seuil__{o.id}__d", "sol", droite, _rectangle(mur, o.position, o.position + o.largeur, -e, 0.0), z, z),
            Brique(f"seuil__{o.id}__g", "sol", gauche, _rectangle(mur, o.position, o.position + o.largeur, 0.0, e), z, z)]


def pieces_de_l_ouverture(mur: Mur, o: Ouverture, logement: Logement) -> list[str]:
    """Les pièces sur lesquelles donne une ouverture : de chaque côté du mur, au milieu de l'ouverture, la première trouvée à
    35 cm au plus de la face (le contour d'une pièce lue s'arrête au nu du mur DESSINÉ, souvent plus épais)."""
    ux, uy = _direction(mur)
    gx, gy = -uy, ux
    t = o.position + o.largeur / 2
    milieu = (mur.debut[0] + ux * t, mur.debut[1] + uy * t)
    trouvees = []
    for signe in (-1.0, 1.0):
        for plus in SONDES_PIED:
            d = (mur.epaisseur / 2 + plus) * signe
            point = (milieu[0] + gx * d, milieu[1] + gy * d)
            piece = next((p.id for p in logement.pieces if _dans_le_contour(point, p.contour)), None)
            if piece is not None:
                trouvees.append(piece)
                break
    return trouvees


def pied_de_l_ouverture(mur: Mur, o: Ouverture, logement: Logement) -> float:
    """La hauteur du sol au pied d'une ouverture (m) : le niveau de la plus HAUTE des pièces sur lesquelles elle donne (une
    porte entre deux niveaux est en haut des marches) ; 0 sans pièce d'aucun côté."""
    niveau = {p.id: p.niveau for p in logement.pieces}
    return max((niveau[i] for i in pieces_de_l_ouverture(mur, o, logement)), default=0.0)


def _marches(logement: Logement, sols: dict[str, list[Point]], briques: list[Brique], murs: dict[str, Mur],
             ouvertures: list[Ouverture]) -> list[Brique]:
    """Autour de chaque pièce plus HAUTE que ses voisines (Piece.niveau ; 12/12/2026) :
    - là où le bord de son sol n'a PAS de mur derrière lui (limite ouverte entre deux pièces, passage), une CONTREMARCHE
      ferme le dessous du sol haut, du sol de la pièce d'en face (ou du niveau 0) jusqu'au sol haut : jamais de vue sous
      un sol surélevé ;
    - devant un bord ouvert d'au moins PASSAGE_MIN sur une pièce plus basse, et devant une porte qui y mène, les MARCHES :
      une tous les HAUTEUR_DE_MARCHE environ, qui avancent dans la pièce BASSE ; chacune est un bloc blanc (sa
      contremarche) coiffé d'un dessus dans le sol de la pièce haute. Leur profondeur se réduit (GIRONS) pour ne passer
      devant aucune autre porte, n'entrer dans aucun meuble posé au sol et rester dans la pièce basse ; si même la plus
      courte gêne, pas de marche (le bord reste fermé par sa contremarche).
    Rien si aucune pièce n'est surélevée."""
    niveau = {p.id: p.niveau for p in logement.pieces}
    if max(niveau.values(), default=0.0) <= PRECISION:
        return []
    pleins = []  # les murs présents au sol, comme ils sont construits : (contour, xmin, xmax, ymin, ymax)
    for b in briques:
        if b.categorie == "mur" and b.z_bas <= PRECISION and b.z_haut > b.z_bas + PRECISION:
            xs, ys = [x for x, _ in b.contour], [y for _, y in b.contour]
            pleins.append((b.contour, min(xs), max(xs), min(ys), max(ys)))

    def sur_un_mur(pt: Point) -> bool:
        return any(x0 <= pt[0] <= x1 and y0 <= pt[1] <= y1 and _dans_le_contour(pt, c) for c, x0, x1, y0, y1 in pleins)

    # ce que chaque ouverture qui part du sol garde de libre devant elle, de chaque côté de son mur
    passages = []
    for o in ouvertures:
        mur = murs[o.mur]
        if abs(o.allege - pied_de_l_ouverture(mur, o, logement)) <= PRECISION:
            d = mur.epaisseur / 2 + DEVANT_UNE_PORTE
            passages.append((o.id, _rectangle(mur, o.position, o.position + o.largeur, -d, d)))

    # ce qui est posé au sol (cheminée, placard bâti, muret…) : une marche n'entre dans aucun (règle 22, zéro collision)
    poses = []
    for m in logement.meubles:
        if m.altitude < 0.5:
            c, s = math.cos(math.radians(m.face)), math.sin(math.radians(m.face))
            l, p = m.dimensions[0] / 2, m.dimensions[1] / 2
            poses.append((m.id, _sens_direct([(m.position[0] + a * l * -s + b * p * c, m.position[1] + a * l * c + b * p * s)
                                              for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])))

    def genee(rect: list[Point], bouts: list[Point], basse: str, sauf: str | None = None) -> bool:
        """Vrai si la bande des marches passe devant une porte (autre que `sauf`), entre dans un meuble posé au sol, touche
        un mur ou sort de la pièce basse (`bouts` : des points de son bord le plus avancé)."""
        if any(i != sauf and abs(_aire_signee(_couper_par_convexe(rect, zone))) > 1e-4 for i, zone in passages + poses):
            return True
        return any(sur_un_mur(pt) or not _dans_le_contour(pt, sols[basse]) for pt in bouts)

    def blocs(nom: str, haute: str, bas: float, haut: float, bande, gene) -> list[Brique]:
        """Les marches entre le niveau `bas` et le niveau `haut` : bande(d0, d1) donne le rectangle entre les distances d0 et
        d1 du pied de la dernière montée, vers la pièce basse ; gene(d) dit si des marches avancées jusqu'à d gênent. La
        dernière montée est faite par le bord du sol haut (ou par le mur sous la porte)."""
        n = max(1, round((haut - bas) / HAUTEUR_DE_MARCHE))
        if n < 2:
            return []
        giron = next((g for g in GIRONS if not gene((n - 1) * g)), None)
        if giron is None:
            return []
        marches = []
        for k in range(1, n):
            contour = bande((n - k - 1) * giron, (n - k) * giron)
            dessus = bas + k * (haut - bas) / n
            marches.append(Brique(f"contremarche__{nom}_{k}", "menuiserie", haute, contour, bas, dessus - EPAISSEUR_MARCHE,
                                  "menuiserie_blanche"))
            marches.append(Brique(f"marche__{nom}_{k}", "sol", haute, contour, dessus - EPAISSEUR_MARCHE, dessus))
        return marches

    sortie: list[Brique] = []
    for p in logement.pieces:
        h = p.niveau
        if h <= PRECISION:
            continue
        contour = sols[p.id]
        autres = [q for q in logement.pieces if q.id != p.id]
        for i, (a, b) in enumerate(zip(contour, contour[1:] + contour[:1])):
            longueur = math.dist(a, b)
            if longueur < 2 * PAS_NIVEAU:
                continue
            u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
            dehors = (u[1], -u[0])  # contour en sens direct : l'intérieur est à gauche, le dehors à droite

            def point(s: float, d: float, a=a, u=u, dehors=dehors) -> Point:
                return (a[0] + u[0] * s + dehors[0] * d, a[1] + u[1] * s + dehors[1] * d)

            def en_face(s: float, point=point) -> str:
                """Ce qu'il y a derrière le bord à l'abscisse s : « mur », l'identifiant d'une pièce, ou « vide »."""
                for d in SONDES_NIVEAU:
                    pt = point(s, d)
                    if sur_un_mur(pt):
                        return "mur"
                    voisine = next((q.id for q in autres if _dans_le_contour(pt, sols[q.id])), None)
                    if voisine is not None:
                        return voisine
                return "vide"

            places = [PAS_NIVEAU / 2 + k * PAS_NIVEAU for k in range(int(longueur / PAS_NIVEAU))]
            vus = [en_face(s) for s in places]
            rang = numero = 0
            while rang < len(places):
                quoi = vus[rang]
                fin = rang
                while fin + 1 < len(places) and vus[fin + 1] == quoi:
                    fin += 1
                s0, s1 = places[rang], places[fin]  # deux endroits sondés ; les bouts sont cherchés au-delà, juste après
                rang = fin + 1
                bas = 0.0 if quoi == "vide" else niveau.get(quoi, h)
                if quoi == "mur" or bas >= h - PRECISION:
                    continue
                # les bouts, au demi-centimètre : jusqu'au mur qui borne le passage, ou jusqu'à l'angle de la pièce
                while s0 > 0.005 and en_face(s0 - 0.005) == quoi:
                    s0 -= 0.005
                while s1 < longueur - 0.005 and en_face(s1 + 0.005) == quoi:
                    s1 += 0.005
                s0 = 0.0 if s0 < BOUT_NIVEAU else s0
                s1 = longueur if s1 > longueur - BOUT_NIVEAU else s1
                numero += 1

                def bande(d0: float, d1: float, s0=s0, s1=s1, point=point) -> list[Point]:
                    return _sens_direct([_arrondi(point(s, d)) for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))])

                def gene(d: float, s0=s0, s1=s1, quoi=quoi, bande=bande, point=point) -> bool:
                    bouts = [point(s, d - 0.01) for s in (s0 + 0.02, (s0 + s1) / 2, s1 - 0.02)]
                    return genee(bande(0.0, d), bouts, quoi)

                # la contremarche du haut : sous le bord du sol haut, du sol d'en face jusque sous le sol haut
                sortie.append(Brique(f"contremarche__{p.id}__{i}_{numero}_haut", "menuiserie", p.id, bande(-CONTREMARCHE, 0.0),
                                     bas, h - JEU_MARCHE, "menuiserie_blanche"))
                if quoi != "vide" and s1 - s0 >= PASSAGE_MIN:
                    sortie += blocs(f"{p.id}__{i}_{numero}", p.id, bas, h, bande, gene)

    # devant une porte qui mène d'une pièce basse à une pièce haute (elle part du sol haut : il y a un mur dessous)
    par_id = {p.id: p for p in logement.pieces}
    for o in ouvertures:
        mur = murs[o.mur]
        cotes = pieces_de_l_ouverture(mur, o, logement)
        if len(cotes) != 2 or o.allege <= PRECISION:
            continue
        haute, basse = sorted(cotes, key=lambda i: -niveau[i])
        if niveau[haute] - niveau[basse] <= PRECISION or abs(o.allege - niveau[haute]) > PRECISION:
            continue
        ux, uy = _direction(mur)
        t = o.position + o.largeur / 2
        milieu = (mur.debut[0] + ux * t, mur.debut[1] + uy * t)
        signe = next((s for s in (1.0, -1.0) for plus in SONDES_PIED
                      if _dans_le_contour((milieu[0] - uy * s * (mur.epaisseur / 2 + plus),
                                           milieu[1] + ux * s * (mur.epaisseur / 2 + plus)), par_id[basse].contour)), None)
        if signe is None:
            continue

        def bande(d0: float, d1: float, mur=mur, o=o, signe=signe) -> list[Point]:
            n1, n2 = sorted((signe * (mur.epaisseur / 2 + d0), signe * (mur.epaisseur / 2 + d1)))
            return _rectangle(mur, o.position, o.position + o.largeur, n1, n2)

        def gene(d: float, mur=mur, o=o, signe=signe, basse=basse, bande=bande, ux=ux, uy=uy) -> bool:
            n = signe * (mur.epaisseur / 2 + d - 0.01)
            bouts = [(mur.debut[0] + ux * s - uy * n, mur.debut[1] + uy * s + ux * n)
                     for s in (o.position + 0.02, o.position + o.largeur / 2, o.position + o.largeur - 0.02)]
            return genee(bande(0.0, d), bouts, basse, sauf=o.id)

        sortie += blocs(f"{haute}__{o.id}", haute, niveau[basse], niveau[haute], bande, gene)
    return sortie


def _rectangle(
    mur: Mur, t1: float | tuple[float, float], t2: float | tuple[float, float],
    n1: float | None = None, n2: float | None = None
) -> list[Point]:
    """Le rectangle occupé par le mur entre les distances t1 et t2 de son axe.

    Dans l'épaisseur, il va de n1 à n2 (distances à l'axe, comptées vers la
    gauche du mur) ; par défaut, toute l'épaisseur. Les menuiseries s'en
    servent pour se loger au milieu du mur. t1 et t2 peuvent donner une valeur
    par face (n1, n2) : le contour est alors un trapèze (coupe d'onglet).
    """
    t1a, t1b = t1 if isinstance(t1, tuple) else (t1, t1)
    t2a, t2b = t2 if isinstance(t2, tuple) else (t2, t2)
    if n1 is None or n2 is None:
        n1, n2 = -mur.epaisseur / 2, mur.epaisseur / 2
    ux, uy = _direction(mur)
    gx, gy = -uy, ux  # vers la gauche du mur
    x0, y0 = mur.debut
    coins = [
        (x0 + ux * t + gx * n, y0 + uy * t + gy * n)
        for t, n in ((t1a, n1), (t2a, n1), (t2b, n2), (t1b, n2))
    ]
    return _sens_direct([_arrondi(c) for c in coins])


def _direction(mur: Mur) -> Point:
    (x1, y1), (x2, y2) = mur.debut, mur.fin
    return ((x2 - x1) / mur.longueur, (y2 - y1) / mur.longueur)


def _scalaire(u: Point, v: Point) -> float:
    return u[0] * v[0] + u[1] * v[1]


def _aire_signee(contour: list[Point]) -> float:
    total = 0.0
    for (x1, y1), (x2, y2) in zip(contour, contour[1:] + contour[:1]):
        total += x1 * y2 - x2 * y1
    return total / 2


def _couper_par_convexe(sujet: list[Point], coupe: list[Point]) -> list[Point]:
    """La partie de `sujet` (un polygone, creux permis) qui tombe dans `coupe` (convexe, sens direct) : découpe de
    Sutherland-Hodgman, un côté de `coupe` après l'autre. Une pièce en L coupée peut garder un côté aller-retour de largeur
    nulle, sans surface : invisible."""
    sortie = list(sujet)
    for (ax, ay), (bx, by) in zip(coupe, coupe[1:] + coupe[:1]):
        if not sortie:
            break

        def dedans(p: Point) -> bool:
            return (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= -PRECISION

        def croisement(p: Point, q: Point) -> Point:
            dx, dy = q[0] - p[0], q[1] - p[1]
            den = (bx - ax) * dy - (by - ay) * dx
            t = ((p[0] - ax) * dy - (p[1] - ay) * dx) / den if abs(den) > 1e-15 else 0.0
            return _arrondi((ax + t * (bx - ax), ay + t * (by - ay)))

        entree, sortie = sortie, []
        for i, q in enumerate(entree):
            p = entree[i - 1]
            if dedans(q):
                if not dedans(p):
                    sortie.append(croisement(p, q))
                sortie.append(q)
            elif dedans(p):
                sortie.append(croisement(p, q))
    return [pt for i, pt in enumerate(sortie) if pt != sortie[i - 1]] if sortie else []


def _sens_direct(contour: list[Point]) -> list[Point]:
    """Remet le contour dans le sens inverse des aiguilles d'une montre."""
    return contour if _aire_signee(contour) > 0 else contour[::-1]


def _arrondi(point: Point) -> Point:
    # Au micromètre : efface les minuscules erreurs de calcul (ex. 5.1000000000000005).
    return (round(point[0], 6) + 0.0, round(point[1], 6) + 0.0)
