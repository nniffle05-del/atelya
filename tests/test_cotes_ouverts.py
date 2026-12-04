"""Côtés ouverts entre pièces (26/11/2026, « l'appareil dans un meuble ») : une cuisine ouverte sur l'entrée, sans mur entre
elles. Le regard passe ce côté, et le photographe d'une photo rangée « cuisine » peut se tenir dans l'entrée, tourné vers la
cuisine, comme sur le seuil d'une porte ; jamais de l'autre côté d'un vrai mur."""
import numpy as np

from moteur import caler_photos as cp


def _cuisine_ouverte():
    """Cuisine 3 × 2 m ouverte à l'est sur une entrée 3 × 2 m ; une salle d'eau au nord derrière un mur (y = 2,1)."""
    murs = [((0, -0.1), (6, -0.1)), ((-0.1, 0), (-0.1, 4)), ((6.1, 0), (6.1, 2)), ((0, 2.1), (6, 2.1)),
            ((3.1, 2.2), (3.1, 4)), ((0, 4.1), (3, 4.1))]
    return {"hauteur_sous_plafond": 2.5,
            "pieces": [{"id": "cuisine_1", "contour": [[0, 0], [3, 0], [3, 2], [0, 2]]},
                       {"id": "entree_1", "contour": [[3, 0], [6, 0], [6, 2], [3, 2]]},
                       {"id": "salle_d_eau_1", "contour": [[0, 2.2], [3, 2.2], [3, 4], [0, 4]]}],
            "murs": [{"id": f"m{i}", "debut": list(a), "fin": list(b), "epaisseur": 0.2} for i, (a, b) in enumerate(murs)],
            "ouvertures": []}


def _plan(ouverts: bool):
    avant = cp.COTES_OUVERTS
    cp.COTES_OUVERTS = ouverts
    try:
        return cp.plan_du_logement(_cuisine_ouverte())
    finally:
        cp.COTES_OUVERTS = avant


def test_le_cote_sans_mur_est_reconnu_ouvert_et_seulement_lui():
    plan = _plan(True)
    ouv = np.where(plan["ouverte"])[0]
    assert len(ouv) == 2  # la limite cuisine | entrée, vue de chaque côté
    assert {plan["ids"][plan["face_piece"][i]] for i in ouv} == {"cuisine_1", "entree_1"}
    assert np.allclose(plan["A"][ouv][:, 0], 3.0) and np.allclose(plan["B"][ouv][:, 0], 3.0)
    assert not _plan(False)["ouverte"].any()  # interrupteur éteint : comme avant


def test_le_regard_passe_le_cote_ouvert():
    o = np.array([[4.5, 1.0]])
    d_ferme, _, _ = cp.tirs(_plan(False), o, np.array([180.0]))
    d_ouvert, _, _ = cp.tirs(_plan(True), o, np.array([180.0]))
    assert abs(d_ferme[0, 0] - 1.5) < 1e-6   # avant : arrêté par la limite, comme par un mur
    assert abs(d_ouvert[0, 0] - 4.5) < 1e-6  # maintenant : jusqu'au mur du fond de la cuisine


def test_photo_de_cuisine_prise_depuis_l_entree_mais_pas_a_travers_un_mur():
    plan = _plan(True)
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    montree, permis = cp.pieces_montrees(plan, G, pg, [plan["ids"].index("cuisine_1")])
    place = lambda x, y: int(np.argmin(np.hypot(G[:, 0] - x, G[:, 1] - y)))
    entree, loin, sde = place(3.8, 1.0), place(5.6, 1.0), place(2.6, 2.6)
    assert montree[entree] == 0 and permis[entree, 180] and not permis[entree, 0]  # dans l'entrée, tourné vers la cuisine
    assert montree[loin] == 0 and permis[loin, 180]   # du fond de l'entrée aussi (4/12/2026 : jusqu'à COTE_OUVERT_M d'un côté ouvert)
    assert montree[sde] == -1                         # derrière le mur, à 60 cm : jamais
    garde = cp.COTE_OUVERT_M
    cp.COTE_OUVERT_M = 2.0
    try:
        assert cp.pieces_montrees(plan, G, pg, [0])[0][loin] == -1  # au-delà de la portée d'un côté ouvert : non
    finally:
        cp.COTE_OUVERT_M = garde
    m_ferme, _ = cp.pieces_montrees(_plan(False), G, pg, [0])
    assert m_ferme[entree] == -1  # avant : la cuisine ne se photographiait que de l'intérieur


def test_l_espace_ouvert_reunit_la_cuisine_et_l_entree_pas_la_salle_d_eau():
    # sert à ne pas poser une seconde fois, dans l'entrée ouverte, un élément de cuisine déjà rangé le long de son mur
    for ouverts in (True, False):  # ne dépend pas de l'interrupteur du calage
        avant = cp.COTES_OUVERTS
        cp.COTES_OUVERTS = ouverts
        try:
            g = cp.espaces_ouverts(_cuisine_ouverte())
        finally:
            cp.COTES_OUVERTS = avant
        assert g["cuisine_1"] == g["entree_1"] == {"cuisine_1", "entree_1"}
        assert g["salle_d_eau_1"] == {"salle_d_eau_1"}


def test_le_cote_ouvert_est_un_seuil_comme_une_porte():
    # l'affinage des appareils (moteur/affiner_appareils.py) laisse l'appareil d'une photo de cuisine se tenir près d'un SEUIL
    # de la cuisine : ses portes, et son côté sans mur (sinon l'appareil trouvé dans l'entrée ouverte était refusé d'office)
    plan = _plan(True)
    assert (cp._passages(plan) & (np.array(plan["face_piece"]) == plan["ids"].index("cuisine_1"))).any()
    assert not cp._passages(_plan(False)).any()  # ce logement n'a pas de porte : sans l'interrupteur, aucun seuil


def test_le_seuil_suppose_d_une_petite_piece_d_eau():
    """Une salle d'eau de quelques m² à une seule porte : la photo est supposée prise du seuil, tournée vers l'intérieur (30/11/2026)."""
    from moteur import caler_photos as cp

    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [5, 0], [5, 4], [0, 4]]},
                           {"id": "salle_d_eau_1", "contour": [[5.1, 0], [7.1, 0], [7.1, 2], [5.1, 2]]},
                           {"id": "salle_d_eau_2", "contour": [[5.1, 2.1], [9.1, 2.1], [9.1, 6.1], [5.1, 6.1]]}],
                "murs": [{"id": "M1", "debut": [5.05, 0], "fin": [5.05, 4], "epaisseur": 0.1}],
                "ouvertures": [{"id": "P1", "type": "porte", "mur": "M1", "position": 0.6, "largeur": 0.8},
                               {"id": "P2", "type": "porte", "mur": "M1", "position": 2.6, "largeur": 0.8}]}
    e = cp.endroits_du_seuil(logement, {"a": "salle_d_eau_1", "b": "sejour_1", "c": "salle_d_eau", "d": "salle_d_eau_2", "p": "salle_d_eau_1"}, deja=("p",))
    assert set(e) == {"a"}  # ni le séjour, ni une sorte qui désigne deux pièces, ni la grande salle d'eau (16 m²), ni une photo déjà pointée
    x, y, cap = e["a"]
    assert abs(x - (5.1 + cp.SEUIL_DEDANS_M)) < 0.02 and abs(y - 1.0) < 0.01  # juste passé le seuil, au milieu de la porte
    assert abs((cap + 180) % 360 - 180) < 10  # tourné vers l'intérieur de la salle d'eau


def test_le_zoom_commun_d_un_logement_et_sa_dispersion():
    """Quand les zooms des photos se contredisent, leur médiane sert de zoom commun pour un second calage (1/12/2026)."""
    from moteur import caler_photos as cp

    def photo(f, comment="lignes"):
        return {"camera": {"f": f}, "largeur": 1000, "affine": {"comment": comment}}

    d_accord = {f"p{k}": photo(f) for k, f in enumerate((450, 452, 449, 455, 451))}
    zoom, dispersion = cp.zoom_commun(d_accord)
    assert abs(zoom - 0.451) < 1e-6 and dispersion < cp.ZOOMS_EN_DESACCORD  # ils s'accordent : un seul calage
    pas_d_accord = {f"p{k}": photo(f) for k, f in enumerate((368, 419, 449, 487, 512))}
    zoom, dispersion = cp.zoom_commun(pas_d_accord)
    assert abs(zoom - 0.449) < 1e-6 and dispersion > cp.ZOOMS_EN_DESACCORD  # ils se contredisent : second calage à 0,449
    # une photo dont l'affinage a échoué ne compte pas ; avec moins de trois photos affinées on ne dit rien
    assert cp.zoom_commun({"a": photo(450), "b": photo(520), "c": photo(600, "depart"), "d": photo(300, "depart")}) == (None, 0.0)


def _mur_interrompu():
    """Séjour 4 × 3 m et salle à manger 4 × 2,9 m, tracés de part et d'autre d'un mur de 10 cm qui s'arrête à x = 1,5 : passage
    ouvert de 2,5 m (la maison app-006 : les deux contours restent à une épaisseur de mur l'un de l'autre)."""
    murs = [((0, -0.1), (4, -0.1)), ((-0.1, 0), (-0.1, 6)), ((4.1, 0), (4.1, 6)), ((0, 6.1), (4, 6.1)), ((0, 3.05), (1.5, 3.05))]
    return {"hauteur_sous_plafond": 2.5,
            "pieces": [{"id": "sejour_1", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]},
                       {"id": "sejour_2", "contour": [[0, 3.1], [4, 3.1], [4, 6], [0, 6]]}],
            "murs": [{"id": f"m{i}", "debut": list(a), "fin": list(b), "epaisseur": 0.2 if i < 4 else 0.1} for i, (a, b) in enumerate(murs)],
            "ouvertures": []}


def test_un_mur_qui_s_arrete_laisse_un_passage_ouvert():
    plan = cp.plan_du_logement(_mur_interrompu())
    ouv = np.where(plan["ouverte"])[0]
    assert len(ouv) == 2 and {plan["ids"][plan["face_piece"][i]] for i in ouv} == {"sejour_1", "sejour_2"}
    for i in ouv:  # le morceau sans mur seulement, de x = 1,5 à x = 4
        assert sorted((round(float(plan["A"][i][0]), 2), round(float(plan["B"][i][0]), 2))) == [1.5, 4.0]
    d, _, _ = cp.tirs(plan, np.array([[2.5, 4.5], [0.75, 4.5]]), np.array([270.0]))
    assert abs(d[0, 0] - 4.5) < 1e-6  # par le passage : le regard va jusqu'au fond du séjour
    assert abs(d[1, 0] - 1.4) < 1e-6  # devant le bout de mur : arrêté
    assert cp.espaces_ouverts(_mur_interrompu())["sejour_1"] == {"sejour_1", "sejour_2"}
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    montree, permis = cp.pieces_montrees(plan, G, pg, [0])
    i = int(np.argmin(np.hypot(G[:, 0] - 2.6, G[:, 1] - 4.0)))  # dans la salle à manger, face au passage
    assert pg[i] == 1 and montree[i] == 0 and permis[i, 270] and not permis[i, 90]
