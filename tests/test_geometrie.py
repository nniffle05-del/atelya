"""Tests du calcul des briques (sans Blender)."""

import copy
import json
import math
from itertools import combinations
from pathlib import Path

import pytest

from moteur.geometrie import calculer_briques, plan_de_construction
from moteur.logement import Logement, charger_logement

CAS_TEST_00 = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"


@pytest.fixture
def logement():
    return charger_logement(CAS_TEST_00)


@pytest.fixture
def briques(logement):
    return calculer_briques(logement)


def boite(brique):
    """Boîte englobante (x, y, z mini et maxi) d'une brique."""
    xs = [p[0] for p in brique.contour]
    ys = [p[1] for p in brique.contour]
    return (min(xs), min(ys), brique.z_bas), (max(xs), max(ys), brique.z_haut)


def volume_commun(a, b):
    (a_min, a_max), (b_min, b_max) = a, b
    v = 1.0
    for i in range(3):
        v *= max(0.0, min(a_max[i], b_max[i]) - max(a_min[i], b_min[i]))
    return v


def volume(b):
    return volume_commun(b, b)


def aire(brique):
    (x_min, y_min, _), (x_max, y_max, _) = boite(brique)
    return (x_max - x_min) * (y_max - y_min)


def test_nombre_de_briques(briques):
    categories = [b.categorie for b in briques]
    assert categories.count("mur") == 23
    assert categories.count("sol") == 4 + 2 * 5  # 4 pièces + 5 seuils de porte, chacun en deux moitiés (une par pièce)
    assert categories.count("plafond") == 4


def test_les_murs_ne_se_chevauchent_pas(briques):
    murs = [boite(b) for b in briques if b.categorie == "mur"]
    for a, b in combinations(murs, 2):
        assert volume_commun(a, b) == pytest.approx(0, abs=1e-9)


def test_enveloppe_exterieure(briques):
    """Les murs extérieurs font 0,20 : de -0,20 à 8,20 en x, de -0,20 à 5,60 en y."""
    boites = [boite(b) for b in briques if b.categorie == "mur"]
    assert min(b[0][0] for b in boites) == pytest.approx(-0.20)
    assert max(b[1][0] for b in boites) == pytest.approx(8.20)
    assert min(b[0][1] for b in boites) == pytest.approx(-0.20)
    assert max(b[1][1] for b in boites) == pytest.approx(5.60)
    assert min(b[0][2] for b in boites) == pytest.approx(0)
    assert max(b[1][2] for b in boites) == pytest.approx(2.50)


def test_volume_des_murs(briques):
    """Calcul indépendant : enveloppe moins intérieur, plus cloisons, moins ouvertures."""
    exterieurs = (8.40 * 5.80 - 8.00 * 5.40) * 2.50
    cloisons = (5.40 + 3.10 + 2.10) * 0.10 * 2.50
    ouvertures = (
        0.90 * 2.04 * 0.20  # porte d'entrée
        + 1.40 * 2.15 * 0.20  # porte-fenêtre du séjour
        + 1.20 * 1.35 * 0.20  # fenêtre ouest du séjour
        + 1.00 * 1.35 * 0.20  # fenêtre de la chambre
        + 3 * 0.80 * 2.04 * 0.10  # trois portes intérieures
    )
    total = sum(volume(boite(b)) for b in briques if b.categorie == "mur")
    assert total == pytest.approx(exterieurs + cloisons - ouvertures)


def test_chaque_ouverture_est_un_vrai_trou(logement, briques):
    murs = {m.id: m for m in logement.murs}
    boites_murs = [boite(b) for b in briques if b.categorie == "mur"]
    for o in logement.ouvertures:
        mur = murs[o.mur]
        (x1, y1), (x2, y2) = mur.debut, mur.fin
        ux, uy = (x2 - x1) / mur.longueur, (y2 - y1) / mur.longueur
        a = (x1 + ux * o.position, y1 + uy * o.position)
        b = (x1 + ux * (o.position + o.largeur), y1 + uy * (o.position + o.largeur))
        demi = mur.epaisseur / 2
        trou = (
            (min(a[0], b[0]) - abs(uy) * demi, min(a[1], b[1]) - abs(ux) * demi, o.allege),
            (max(a[0], b[0]) + abs(uy) * demi, max(a[1], b[1]) + abs(ux) * demi,
             o.allege + o.hauteur),
        )
        assert volume(trou) == pytest.approx(o.largeur * o.hauteur * mur.epaisseur)
        for bm in boites_murs:
            assert volume_commun(trou, bm) == pytest.approx(0, abs=1e-9), o.id


def test_porte_entree_aux_bonnes_cotes(briques):
    """La porte d'entrée est à 5,20 du début du mur sud (x = -0,10) : de 5,10 à 6,00."""
    par_id = {b.id: b for b in briques}
    (x_min, _, z_min), (x_max, _, _) = boite(par_id["M_sud__linteau_P_entree"])
    assert (x_min, x_max, z_min) == pytest.approx((5.10, 6.00, 2.04))
    assert boite(par_id["M_sud__plein_1"])[1][0] == pytest.approx(5.10)
    assert boite(par_id["M_sud__plein_2"])[0][0] == pytest.approx(6.00)


def test_surface_des_sols(briques):
    seuils = 0.90 * 0.20 + 1.40 * 0.20 + 3 * 0.80 * 0.10
    total = sum(aire(b) for b in briques if b.categorie == "sol")
    assert total == pytest.approx(42.14 + seuils)


def test_plan_lisible_en_json(logement):
    plan = json.loads(json.dumps(plan_de_construction(logement)))
    assert plan["schema"] == "construction/0.1"
    assert plan["projet_id"] == "CAS-TEST-00"
    assert len(plan["briques"]) == 36 + 5 + 2  # + la 2e moitié des 5 seuils (9/12/2026) + une dalle au-dessus des plafonds et une sous les sols (d'un seul tenant, 7/12/2026)


def _donnees():
    return json.loads(CAS_TEST_00.read_text(encoding="utf-8"))


CAS_NON_GERES = {
    "deux ouvertures qui se chevauchent": lambda d: d["ouvertures"][3].update(
        mur="M_nord", position=2.00
    ),
    "trois murs au même point, aucun dans le prolongement d'un autre": lambda d: d["murs"].append(
        {"id": "M_trop", "debut": [-0.10, -0.10], "fin": [-1.10, -1.10], "epaisseur": 0.20,
         "statut": "ajoute", "source": "test"}
    ),
}


@pytest.mark.parametrize("nom", CAS_NON_GERES)
def test_cas_non_geres_refuses(nom):
    donnees = copy.deepcopy(_donnees())
    CAS_NON_GERES[nom](donnees)
    logement = Logement.model_validate(donnees)  # le fichier est valide...
    with pytest.raises(ValueError):
        calculer_briques(logement)  # ...mais la géométrie n'est pas encore gérée


@pytest.mark.parametrize("fin_b", [(4.0, 3.0), (2.5, 3.0), (5.0, 1.2), (-1.0, 3.0), (3.0, -2.0)])  # 22° au plus aigu : en dessous de ~12°, plus d'onglet
@pytest.mark.parametrize("ep_b", [0.20, 0.35])
def test_angle_en_biais_coupe_d_onglet(fin_b, ep_b):
    """A3 : deux murs qui se rejoignent en biais se touchent le long d'une même arête (onglet), sans trou."""
    from moteur.logement import Mur
    a = Mur(id="A", debut=(0.0, 0.0), fin=(2.0, 0.0), epaisseur=0.20, statut="ajoute", source="test")
    b = Mur(id="B", debut=(2.0, 0.0), fin=fin_b, epaisseur=ep_b, statut="ajoute", source="test")
    from moteur.geometrie import _ajustements_aux_angles, _briques_du_mur
    aj = _ajustements_aux_angles([a, b])
    ba = _briques_du_mur(a, 2.5, (-aj["A"][0][0], -aj["A"][0][1]),
                         (a.longueur + aj["A"][1][0], a.longueur + aj["A"][1][1]), [])
    bb = _briques_du_mur(b, 2.5, (-aj["B"][0][0], -aj["B"][0][1]),
                         (b.longueur + aj["B"][1][0], b.longueur + aj["B"][1][1]), [])
    communs = {tuple(round(v, 5) for v in p) for p in ba[0].contour} & {tuple(round(v, 5) for v in p) for p in bb[0].contour}
    assert len(communs) == 2  # l'arête d'onglet est partagée


def test_deux_murs_presque_alignes_ne_font_pas_exploser_l_angle():
    """Un bout de mur retouché à la main laisse parfois deux murs à 0,15° : la porte voisine doit rester constructible."""
    from moteur.geometrie import calculer_briques
    from moteur.logement import Logement

    donnees = {
        "schema": "logement/0.1", "projet_id": "T", "unites": "m", "hauteur_sous_plafond": 2.5,
        "murs": [
            {"id": "A", "debut": [0.01, 0.0], "fin": [0.0, 3.75], "epaisseur": 0.13, "statut": "estime", "source": "atelya"},
            {"id": "B", "debut": [0.0, 3.75], "fin": [0.0, 6.9], "epaisseur": 0.12, "statut": "estime", "source": "atelya"},
        ],
        "ouvertures": [{"id": "O", "type": "porte", "mur": "B", "position": 0.54, "largeur": 0.82, "hauteur": 2.04, "allege": 0,
                        "statut": "estime", "source": "atelya"}],
        "pieces": [],
    }
    briques = calculer_briques(Logement.model_validate(donnees))
    assert any(b.element == "B" for b in briques) and any(b.element == "A" for b in briques)


def test_deux_ouvertures_qui_se_touchent_a_un_millimetre_pres():
    """L'arrondi d'une lecture ne doit pas bloquer la 3D ; un vrai chevauchement, si."""
    from moteur.geometrie import calculer_briques
    from moteur.logement import Logement

    def avec(position):
        return Logement.model_validate({
            "schema": "logement/0.1", "projet_id": "T", "unites": "m", "hauteur_sous_plafond": 2.5,
            "murs": [{"id": "A", "debut": [0, 0], "fin": [6, 0], "epaisseur": 0.2, "statut": "estime", "source": "atelya"}],
            "ouvertures": [
                {"id": "F1", "type": "fenetre", "mur": "A", "position": 1, "largeur": 1, "hauteur": 1.2, "allege": 0.9, "statut": "estime", "source": "atelya"},
                {"id": "F2", "type": "fenetre", "mur": "A", "position": position, "largeur": 1, "hauteur": 1.2, "allege": 0.9, "statut": "estime", "source": "atelya"},
            ],
            "pieces": [],
        })

    assert calculer_briques(avec(1.999))
    with pytest.raises(ValueError, match="chevauche"):
        calculer_briques(avec(1.9))


def _logement(murs, ouvertures):
    from moteur.logement import Logement

    return Logement.model_validate({
        "schema": "logement/0.1", "projet_id": "T", "unites": "m", "hauteur_sous_plafond": 2.5,
        "murs": [{"id": i, "debut": d, "fin": f, "epaisseur": e, "statut": "estime", "source": "atelya"} for i, d, f, e in murs],
        "ouvertures": [{"id": i, "type": t, "mur": m, "position": p, "largeur": l, "hauteur": 2.04 if t == "porte" else 1.2,
                        "allege": 0 if t == "porte" else 0.9, "statut": "estime", "source": "atelya"} for i, t, m, p, l in ouvertures],
        "pieces": [],
    })


def test_deux_murs_a_petit_angle_ne_font_pas_d_onglet_de_dix_metres():
    """Un mur de 6 m qui continue à 2° (lecture imprécise) : ses portes doivent toutes rester constructibles (fr-003)."""
    from moteur.geometrie import calculer_briques
    import math

    a = 2.0
    fin = [6 + 5 * math.cos(math.radians(a)), 5 * math.sin(math.radians(a))]
    lg = _logement([("A", [0, 0], [6, 0], 0.32), ("B", [6, 0], fin, 0.5)],
                   [("P1", "porte", "A", 1.5, 0.8), ("P2", "porte", "A", 2.8, 1.0), ("P3", "porte", "A", 4.0, 0.3)])
    briques = calculer_briques(lg)
    assert sum(b.id.startswith("A__plein") for b in briques) == 4  # les trois portes découpent le mur en quatre pleins


def test_une_fenetre_qui_mord_sur_l_angle_est_raccourcie_pas_refusee():
    """fr-004 : fenêtre lue sur toute la longueur d'un mur de 1 m dont le coin est pris par le mur voisin (15 cm)."""
    from moteur.geometrie import calculer_briques

    # B est cité en premier : c'est lui qui est rallongé dans l'angle, et A qui est raccourci de la demi-épaisseur de B.
    lg = _logement([("B", [1, 0], [1, 3], 0.31), ("A", [0, 0], [1, 0], 0.25)], [("F", "fenetre", "A", 0.0, 0.995)])
    briques = calculer_briques(lg)
    allege = next(b for b in briques if b.id == "A__allege_F")
    assert max(p[0] for p in allege.contour) <= 1 - 0.155 + 1e-6
    # Au-delà de 30 cm dans l'angle, ce n'est plus une imprécision : refus clair.
    loin = _logement([("B", [1, 0], [1, 3], 0.9), ("A", [0, 0], [1, 0], 0.25)], [("F", "fenetre", "A", 0.0, 0.995)])
    with pytest.raises(ValueError):
        calculer_briques(loin)


# ---------------------------------------------------------------- B1 : maquette sans jour (08/11/2026)

def _b1_mur(id_, debut, fin, ep=0.20):
    from moteur.logement import Mur
    return Mur(id=id_, debut=debut, fin=fin, epaisseur=ep, statut="ajoute", source="test")


def _b1_boite_pleine(log):
    """Un studio de 4 × 3 m (intérieur), murs de 20 cm, en quatre murs fermés aux angles."""
    return [_b1_mur("S", (-0.1, -0.1), (4.1, -0.1)), _b1_mur("E", (4.1, -0.1), (4.1, 3.1)),
            _b1_mur("N", (4.1, 3.1), (-0.1, 3.1)), _b1_mur("O", (-0.1, 3.1), (-0.1, -0.1))]


def _b1_logement(murs, pieces=(), ouvertures=()):
    return Logement(schema="logement/0.1", projet_id="B1", hauteur_sous_plafond=2.5, murs=list(murs),
                    ouvertures=list(ouvertures), pieces=list(pieces))


def _b1_piece(contour, id_="sejour_1"):
    from moteur.logement import Piece
    return Piece(id=id_, nom="Séjour", contour=contour, statut="ajoute", source="test")


def test_trois_murs_en_t_acceptes_sans_trou():
    murs = [_b1_mur("O1", (0.0, 0.0), (0.0, 3.0)), _b1_mur("O2", (0.0, 3.0), (0.0, 6.0)), _b1_mur("C", (0.0, 3.0), (4.0, 3.0), 0.10)]
    briques = calculer_briques(_b1_logement(murs))
    boites = {b.element: boite(b) for b in briques if b.categorie == "mur"}
    assert boites["O1"][1][1] == pytest.approx(3.0) and boites["O2"][0][1] == pytest.approx(3.0)  # le mur aligné passe
    assert boites["C"][0][0] == pytest.approx(0.10)  # la cloison s'arrête sur la face du mur : ni jour, ni recouvrement


def test_bouts_presque_confondus_reunis():
    murs = _b1_boite_pleine(None)
    murs[1] = _b1_mur("E", (4.12, -0.08), (4.1, 3.1))  # 2,8 cm à côté du coin
    briques = calculer_briques(_b1_logement(murs))
    sud = next(boite(b) for b in briques if b.element == "S")
    est = next(boite(b) for b in briques if b.element == "E")
    assert sud[1][0] >= est[0][0] - 1e-6 and est[0][1] <= sud[1][1] + 1e-6  # l'angle est fermé


def test_cloison_arretee_avant_le_mur_prolongee_jusqu_a_sa_face():
    murs = _b1_boite_pleine(None) + [_b1_mur("C", (2.0, 0.02), (2.0, 3.0), 0.10)]  # 2 cm avant la face du mur sud (y = 0)
    briques = calculer_briques(_b1_logement(murs))
    cloison = next(boite(b) for b in briques if b.element == "C")
    assert cloison[0][1] == pytest.approx(0.0, abs=1e-6)


def test_sol_et_plafond_cales_sur_les_faces_des_murs():
    contour = [(0.006, 0.004), (3.993, 0.004), (3.993, 2.995), (0.006, 2.995)]  # quelques mm en retrait des murs
    briques = calculer_briques(_b1_logement(_b1_boite_pleine(None), [_b1_piece(contour)]))
    for cat in ("sol", "plafond"):
        b = next(b for b in briques if b.categorie == cat)
        (x0, y0, _), (x1, y1, _) = boite(b)
        assert (x0, y0, x1, y1) == pytest.approx((0.0, 0.0, 4.0, 3.0), abs=1e-6), cat


def test_sol_loin_des_murs_non_deplace():
    contour = [(0.5, 0.5), (3.5, 0.5), (3.5, 2.5), (0.5, 2.5)]  # à 50 cm des murs : ce n'est pas une imprécision
    briques = calculer_briques(_b1_logement(_b1_boite_pleine(None), [_b1_piece(contour)]))
    sol = next(b for b in briques if b.categorie == "sol")
    assert boite(sol)[0][:2] == pytest.approx((0.5, 0.5))


def _b1_conduit():
    """Le studio de 4 × 3 m avec un conduit de cheminée de 1,20 × 0,20 m collé contre le mur nord, et le contour de la pièce
    tel qu'une lecture le creuse autour de lui : 15 cm trop large de chaque côté, flancs un peu de biais, 1 cm trop profond."""
    murs = _b1_boite_pleine(None) + [_b1_mur("C", (1.5, 2.9), (2.7, 2.9), 0.20)]
    contour = [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (2.86, 3.0), (2.845, 2.79), (1.355, 2.79), (1.34, 3.0), (0.0, 3.0)]
    return murs, contour


def test_le_sol_va_jusqu_aux_flancs_d_un_conduit_colle_contre_un_mur():
    """(11/12/2026) Séjours d'app-004 et d'app-005 : le sol s'arrêtait 13 à 25 cm avant les flancs du conduit de cheminée ;
    plinthes et corniches, qui suivent le contour du sol, s'arrêtaient net de chaque côté."""
    murs, contour = _b1_conduit()
    briques = calculer_briques(_b1_logement(murs, [_b1_piece(contour)]))
    sol = next(b for b in briques if b.id == "sol__sejour_1")
    attendu = [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (2.7, 3.0), (2.7, 2.8), (1.5, 2.8), (1.5, 3.0), (0.0, 3.0)]
    assert len(sol.contour) == len(attendu)
    for p in attendu:
        assert min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in sol.contour) < 1e-6, p
    assert not [b.id for b in briques if b.id.startswith(("joint_sol__", "joint_plafond__"))]  # plus rien à boucher


def test_un_cote_loin_du_bout_d_un_mur_ou_plus_long_que_lui_ne_bouge_pas():
    murs, contour = _b1_conduit()
    # un vrai renfoncement, 45 cm au-delà du flanc du conduit : ce n'est pas une imprécision de lecture
    loin = [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (3.15, 3.0), (3.15, 2.79), (1.355, 2.79), (1.34, 3.0), (0.0, 3.0)]
    sol = next(b for b in calculer_briques(_b1_logement(murs, [_b1_piece(loin)])) if b.id == "sol__sejour_1")
    assert any(abs(x - 3.15) < 1e-6 for x, _ in sol.contour)
    # une cloison de 10 cm qui s'arrête dans la pièce : le côté de 65 cm qui passe devant son bout ne se pose pas dessus
    cloison = _b1_boite_pleine(None) + [_b1_mur("K", (2.0, 0.0), (2.0, 1.5), 0.10)]
    deux = [_b1_piece([(0.0, 0.0), (1.95, 0.0), (1.95, 1.56), (2.6, 1.56), (2.6, 3.0), (0.0, 3.0)], "sejour_1"),
            _b1_piece([(2.05, 0.0), (4.0, 0.0), (4.0, 3.0), (2.6, 3.0), (2.6, 1.56), (2.05, 1.56)], "cuisine_1")]
    briques = calculer_briques(_b1_logement(cloison, deux))
    for id_ in ("sol__sejour_1", "sol__cuisine_1"):
        assert any(abs(y - 1.56) < 1e-6 for _, y in next(b for b in briques if b.id == id_).contour), id_


def _b1_vide_referme(cote=1.0):
    """Deux pièces de 3 × 3 m et leur mur de 26 cm (x de 3,00 à 3,26), coupé d'un vide que l'on a refermé en muret, avec les deux sols qui se
    rejoignent encore au milieu du muret, comme sous un passage."""
    haut = 1.0 + cote
    murs = [_b1_mur("S", (-0.1, -0.1), (6.36, -0.1)), _b1_mur("E", (6.36, -0.1), (6.36, 3.1)), _b1_mur("N", (6.36, 3.1), (-0.1, 3.1)),
            _b1_mur("O", (-0.1, 3.1), (-0.1, -0.1)), _b1_mur("M1", (3.13, 0.0), (3.13, 1.0), 0.26), _b1_mur("M2", (3.13, haut), (3.13, 3.0), 0.26),
            _b1_mur("muret", (3.13, 1.0), (3.13, haut), 0.26)]
    pieces = [_b1_piece([(0, 0), (3.0, 0), (3.0, 0.99), (3.11, 1.01), (3.11, haut - 0.01), (3.0, haut + 0.01), (3.0, 3.0), (0, 3.0)], "sejour_1"),
              _b1_piece([(6.26, 3.0), (3.26, 3.0), (3.26, haut + 0.01), (3.12, haut - 0.01), (3.12, 1.01), (3.26, 0.99), (3.26, 0), (6.26, 0)], "entree_1")]
    return _b1_logement(murs, pieces)


def test_un_cote_de_piece_enfoui_dans_un_mur_remonte_a_sa_face():
    """(26/12/2026) Le passe-plat d'app-004 : plinthe et corniche, qui suivent le contour du sol, y étaient cachées dans le mur."""
    sols = {b.element: b.contour for b in calculer_briques(_b1_vide_referme()) if b.categorie == "sol"}
    assert {round(x, 6) for x, _ in sols["sejour_1"]} == {0.0, 3.0} and {round(x, 6) for x, _ in sols["entree_1"]} == {3.26, 6.26}
    for contour in sols.values():
        assert all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1e-3 for p, q in zip(contour, contour[1:] + contour[:1]))  # aucun point en double


def _b1_bout_de_mur(haut):
    """Un logement de 8 × 6 m : un mur de 26 cm (x de 4,00 à 4,26), puis une cloison de 10 cm qui part de son bout, lue 4 cm trop bas (réunis,
    les deux murs sont coupés d'onglet) ; l'entrée, à gauche, tourne autour du bout du mur : son sol y passe de (4,00 ; `haut`) à
    (4,14 ; 3,031). Rend l'angle du mur tel qu'il est construit, et les sols."""
    murs = [_b1_mur("S", (-0.1, -0.1), (8.1, -0.1)), _b1_mur("E", (8.1, -0.1), (8.1, 6.1)), _b1_mur("N", (8.1, 6.1), (-0.1, 6.1)),
            _b1_mur("O", (-0.1, 6.1), (-0.1, -0.1)), _b1_mur("M", (4.13, 0.0), (4.13, 3.003), 0.26), _b1_mur("C", (4.137, 2.96), (8.0, 2.96), 0.10)]
    pieces = [_b1_piece([(0, 0), (4.0, 0), (4.0, haut), (4.14, 3.031), (4.14, 6.0), (0, 6.0)], "entree_1"),
              _b1_piece([(4.14, 3.03), (8.0, 3.01), (8.0, 6.0), (4.14, 6.0)], "sejour_1")]
    briques = calculer_briques(_b1_logement(murs, pieces))
    angle = min((p for b in briques if b.element == "M" for p in b.contour), key=lambda p: math.dist(p, (4.0, 3.03)))
    return angle, {b.element: b.contour for b in briques if b.id.startswith("sol__")}


def test_un_petit_cote_lu_de_travers_se_pose_sur_le_bout_du_mur():
    """(26/12/2026) Entrée d'app-004 : le côté de 13 cm devant le bout du mur était lu à 5° ; la plinthe s'arrêtait 1,3 cm avant l'angle."""
    angle, sols = _b1_bout_de_mur(3.018)  # 1,3 cm de travers sur 14 cm
    assert min(math.dist(angle, p) for p in sols["entree_1"]) < 2e-3  # la plinthe va jusqu'à l'angle du mur…
    bout = min(sols["sejour_1"], key=lambda p: math.dist(p, (4.14, 3.03)))
    assert min(math.dist(bout, p) for p in sols["entree_1"]) < 1e-6  # … et y rejoint celle de l'autre pièce
    _, sols = _b1_bout_de_mur(2.983)  # 4,8 cm de travers : un vrai pan coupé, pas une imprécision
    assert min(math.dist((4.0, 2.983), p) for p in sols["entree_1"]) < 5e-3


def _b1_passage(gauche, droite, reste=()):
    """Deux pièces de part et d'autre d'un mur de 20 cm (x de 3,00 à 3,20) percé d'un passage sans porte (y de 1,0 à 2,0) : le sol de l'entrée
    s'y arrête à x = `gauche`, celui du séjour à x = `droite`."""
    murs = [_b1_mur("S", (-0.1, -0.1), (6.3, -0.1)), _b1_mur("E", (6.3, -0.1), (6.3, 3.1)), _b1_mur("N", (6.3, 3.1), (-0.1, 3.1)),
            _b1_mur("O", (-0.1, 3.1), (-0.1, -0.1)), _b1_mur("M1", (3.1, 0.0), (3.1, 1.0)), _b1_mur("M2", (3.1, 2.0), (3.1, 3.0)), *reste]
    pieces = [_b1_piece([(0, 0), (3.0, 0), (3.0, 1.0), (gauche, 1.0), (gauche, 2.0), (3.0, 2.0), (3.0, 3.0), (0, 3.0)], "entree_1"),
              _b1_piece([(6.2, 3.0), (3.2, 3.0), (3.2, 2.0), (droite, 2.0), (droite, 1.0), (3.2, 1.0), (3.2, 0), (6.2, 0)] if abs(droite - 3.2) > 1e-9
                        else [(6.2, 3.0), (3.2, 3.0), (3.2, 0), (6.2, 0)], "sejour_1")]
    return {b.element: b.contour for b in calculer_briques(_b1_logement(murs, pieces)) if b.id.startswith("sol__")}


def test_deux_sols_se_touchent_dans_un_passage():
    """(26/12/2026) Entre l'entrée et le séjour d'app-004, chaque pièce avait lu sa ligne du passage : la plinthe du mur qui les longe avait une
    fente de 1,4 cm. Les deux vont au milieu ; ce qui longe un mur ne bouge pas."""
    x_du_passage = lambda c: {round(x, 6) for x, y in c if 0.9 < y < 2.1 and 3.02 < x < 3.18}  # noqa: E731
    sols = _b1_passage(3.093, 3.107)
    assert x_du_passage(sols["entree_1"]) == x_du_passage(sols["sejour_1"]) == {3.1}
    assert {round(x, 6) for x, _ in sols["entree_1"]} == {0.0, 3.0, 3.1} and len(sols["entree_1"]) == len(sols["sejour_1"]) == 8
    # le séjour va tout droit, le long du mur puis du passage : c'est l'entrée qui le rejoint
    sols = _b1_passage(3.186, 3.2)
    assert {round(x, 6) for x, _ in sols["sejour_1"]} == {3.2, 6.2}
    assert max(x for x, _ in sols["entree_1"]) == pytest.approx(3.2, abs=1e-6)
    # plus loin, ce n'est plus la même ligne lue deux fois
    sols = _b1_passage(3.05, 3.15)
    assert x_du_passage(sols["entree_1"]) == {3.05} and x_du_passage(sols["sejour_1"]) == {3.15}


def test_un_petit_decrochement_dans_un_mur_ne_bouge_pas():
    """Un côté de 20 cm au milieu d'un mur épais : le bord d'un passage, pas un mur refermé."""
    sol = next(b.contour for b in calculer_briques(_b1_vide_referme(0.2)) if b.id == "sol__sejour_1")
    assert any(abs(x - 3.11) < 1e-6 for x, _ in sol)


def test_ouverture_reste_en_place_quand_le_debut_du_mur_bouge():
    from moteur.logement import Ouverture
    murs = _b1_boite_pleine(None)
    murs[0] = _b1_mur("S", (-0.12, -0.1), (4.1, -0.1))  # début 2 cm à côté du coin : réuni, le mur raccourcit de 1 cm
    o = Ouverture(id="P", type="porte", mur="S", position=1.02, largeur=0.9, hauteur=2.04, statut="ajoute", source="test")
    briques = calculer_briques(_b1_logement(murs, ouvertures=[o]))
    linteau = next(boite(b) for b in briques if b.id == "S__linteau_P")
    assert linteau[0][0] == pytest.approx(0.90, abs=1e-6)  # -0,12 + 1,02 : la porte n'a pas bougé dans la pièce


def test_dalles_de_l_immeuble(logement):
    """Une dalle épaisse au-dessus des plafonds et sous les sols, qui déborde sur le haut des murs (plus de fente de lumière
    aux jonctions murs / plafond, vue dans Unreal le 11/11/2026), en morceaux qui ne se chevauchent pas (faces confondues =
    blocs noirs au rendu, vus par une baie d'app-002 le 7/12/2026)."""
    from moteur.geometrie import DALLE_DEBORD, DALLE_EPAISSEUR, calculer_briques, rectangles, reunir_des_rectangles
    briques = calculer_briques(logement)
    dalles = [b for b in briques if b.categorie == "dalle"]
    hsp = logement.hauteur_sous_plafond
    hautes = [b for b in dalles if b.z_bas > hsp]
    basses = [b for b in dalles if b.z_haut < 0]
    assert hautes and len(hautes) == len(basses) and len(hautes) + len(basses) == len(dalles)
    assert all(abs(b.z_haut - b.z_bas - DALLE_EPAISSEUR) < 1e-9 for b in dalles)
    boites = [(min(p[0] for p in b.contour), max(p[0] for p in b.contour), min(p[1] for p in b.contour), max(p[1] for p in b.contour))
              for b in hautes]
    dedans = lambda x, y: any(x0 <= x <= x1 and y0 <= y <= y1 for x0, x1, y0, y1 in boites)  # noqa: E731
    for plafond in (p for p in briques if p.id.startswith("plafond__")):  # chaque plafond est débordé de DALLE_DEBORD
        for x0, x1, y0, y1 in rectangles(plafond.contour):
            d = DALLE_DEBORD - 1e-6
            assert all(dedans(x, y) for x in (x0 - d, x1 + d) for y in (y0 - d, y1 + d))
    for i, (ax0, ax1, ay0, ay1) in enumerate(boites):  # aucune dalle n'en recouvre une autre
        for bx0, bx1, by0, by1 in boites[i + 1:]:
            assert min(ax1, bx1) - max(ax0, bx0) <= 1e-9 or min(ay1, by1) - max(ay0, by0) <= 1e-9
    # deux rectangles qui se recouvrent, et un troisième à part : la même surface, sans recouvrement
    reunis = reunir_des_rectangles([(0, 2, 0, 1), (1, 3, 0.5, 2), (5, 6, 0, 1)])
    assert reunis == [(0, 2, 0, 0.5), (5, 6, 0, 0.5), (0, 3, 0.5, 1), (5, 6, 0.5, 1), (1, 3, 1, 2)]
    assert sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in reunis) == pytest.approx(2 + 3 - 0.5 + 1)
    # un séjour en L est découpé en rectangles qui le couvrent exactement
    L = [[1.234, 6.953], [1.234, 2.672], [6.453, 2.672], [6.453, 0.0], [9.75, 0.0], [9.75, 4.688], [6.398, 4.688], [6.398, 6.953]]
    assert rectangles(L) == [[6.453, 9.75, 0.0, 2.672], [1.234, 9.75, 2.672, 4.688], [1.234, 6.398, 4.688, 6.953]]
