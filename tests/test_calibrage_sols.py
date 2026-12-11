"""La couleur de chaque sol réglée à l'image, dans Blender (7/12/2026)."""
import numpy as np
import pytest

from moteur import calibrage_sols as cs

MURS = [{"id": "m1", "debut": [0, 0], "fin": [6, 0]}, {"id": "m2", "debut": [6, 0], "fin": [6, 4]},
        {"id": "m3", "debut": [6, 4], "fin": [0, 4]}, {"id": "m4", "debut": [0, 4], "fin": [0, 0]}]
CAM = (1.0, 2.0, 1.5, 0.0, -20.0, 500.0, 400.0, 300.0)  # dans le séjour, regarde vers l'est, un peu vers le bas


def _logement():
    chene = {"matiere": "parquet_sur_mesure", "parquet": {"pose": "lames", "largeur": 0.12}, "teinte": [1.0, 0.8, 0.6]}
    return {"hauteur_sous_plafond": 2.5, "murs": MURS, "ouvertures": [],
            "pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 4], [0, 4]], "sol": dict(chene, parquet=dict(chene["parquet"])),
                        "zones_sol": [{"contour": [[2, 0], [3, 0], [3, 4], [2, 4]], "sol": {"matiere": "carrelage_photo", "teinte": [1.0, 1.0, 1.0]}}]},
                       {"id": "chambre_1", "contour": [[3, 0], [6, 0], [6, 4], [3, 4]], "sol": dict(chene, parquet=dict(chene["parquet"]))},
                       {"id": "wc_1", "contour": [[6, 0], [7, 0], [7, 1], [6, 1]], "sol": None}]}


def test_un_parquet_reunit_les_sols_de_meme_matiere_et_de_meme_teinte():
    lg = _logement()
    groupes = cs.parquets(lg)
    assert sorted(len(g) for g in groupes.values()) == [1, 2]
    assert cs.famille_du_sol(lg["pieces"][0]["sol"]) == "lames"
    assert cs.famille_du_sol(lg["pieces"][0]["zones_sol"][0]["sol"]) == "carreaux"


def test_la_cible_vient_de_la_lecture_et_va_au_sol_de_la_meme_famille():
    lg = _logement()
    releve = {"cameras": {"photo-01": {"piece": "sejour_1"}, "photo-02": {"piece": "sejour_1"}, "photo-03": {"piece": "chambre_1"}}}
    lecture = {"photos": {"photo-01": {"sol": {"famille": "lames", "uniforme": False, "autre_famille": "carreaux",
                                                 "couleur": [160, 104, 52], "couleur_autre": [200, 200, 200]}},
                          "photo-02": {"sol": {"famille": "lames", "uniforme": True, "couleur": [160, 104, 52]}},
                          "photo-03": {"sol": {"famille": "lames", "uniforme": True}}}}  # ancienne lecture : pas de couleur
    cibles = cs.cibles(lecture, releve, lg)
    sejour, zone, chambre = lg["pieces"][0]["sol"], lg["pieces"][0]["zones_sol"][0]["sol"], lg["pieces"][1]["sol"]
    assert np.allclose(cibles[id(sejour)], cs.lineaire(np.array([160, 104, 52]) / 255.0))
    assert np.allclose(cibles[id(zone)], cs.lineaire(np.array([200, 200, 200]) / 255.0))
    assert id(chambre) not in cibles
    par_parquet = cs.cibles_par_parquet(cs.parquets(lg), cibles)
    assert len(par_parquet) == 2  # la chambre, du même parquet que le séjour, suit sa cible
    assert np.allclose(par_parquet[cs.cle_du_parquet(chambre)], cibles[id(sejour)])


def test_la_mesure_lit_chaque_parquet_la_ou_le_plan_dit_qu_il_est():
    lg = _logement()
    largeur, hauteur = 800, 600
    U, V, X, Y = cs.sol_vu(lg, CAM, largeur, hauteur)
    assert len(U) > 1000 and X.min() > 1.0 and X.max() <= 6.0 and Y.min() >= 0.0 and Y.max() <= 4.0
    # une image deux fois plus petite que la photo : le parquet en brun, le carrelage (2 m ≤ x < 3 m) en gris clair
    rendu = np.zeros((hauteur // 2, largeur // 2, 3), np.uint8)
    cles = cs.parquet_de_chaque_point(lg, X, Y)
    carreaux = cs.cle_du_parquet(lg["pieces"][0]["zones_sol"][0]["sol"])
    for u, v, cle in zip(U, V, cles):
        rendu[int(v) // 2, int(u) // 2] = (210, 210, 210) if cle == carreaux else (150, 100, 60)
    mesures = cs.mesurer(lg, [(CAM, largeur, hauteur, rendu)])
    bois = cs.cle_du_parquet(lg["pieces"][0]["sol"])
    assert np.allclose(mesures[bois]["couleur"], cs.lineaire(np.array([150, 100, 60]) / 255.0), atol=1e-3)
    assert np.allclose(mesures[carreaux]["couleur"], cs.lineaire(np.array([210, 210, 210]) / 255.0), atol=1e-3)
    assert mesures[bois]["vues"] == 1 and mesures[bois]["points"] >= cs.POINTS_MIN
    # pendant le réglage la teinte change : avec les groupes du départ, le parquet garde sa clé
    groupes = cs.parquets(lg)
    cs.poser(groupes[bois], [1.5, 1.2, 0.9])
    assert set(cs.mesurer(lg, [(CAM, largeur, hauteur, rendu)], groupes)) == {bois, carreaux}
    assert bois not in cs.mesurer(lg, [(CAM, largeur, hauteur, rendu)])


def test_le_meilleur_tour_est_celui_que_l_oeil_voit_le_plus_pres_de_la_photo():
    """Le bleu en butée est aussi faux aux deux tours : c'est le tour juste sur le rouge et le vert qui doit gagner (n60 : le
    premier tour mesuré gagnait). Et une teinte juste un peu sombre vaut mieux qu'un gris plus clair (faïence d'app-002)."""
    cible = np.array([0.35, 0.16, 0.05])
    tour_2, tour_3 = np.array([0.39, 0.145, 0.082]), np.array([0.35, 0.162, 0.0822])  # le bleu : 0,082 des deux côtés, au grain près
    assert cs.ecart(tour_2, cible) < cs.ecart(tour_3, cible)  # le plus grand écart d'une couleur garderait le tour 2, à tort
    assert cs.ecart_a_l_oeil(tour_3, cible) < cs.ecart_a_l_oeil(tour_2, cible)
    assert cs.ecart_a_l_oeil(cible, cible) == pytest.approx(0.0, abs=1e-3)
    beige = cs.lineaire(np.array([213, 193, 184]) / 255.0)  # la faïence de la photo
    gris, sombre = cs.lineaire(np.array([189, 185, 182]) / 255.0), cs.lineaire(np.array([187, 172, 164]) / 255.0)
    assert cs.ecart(gris, beige) < cs.ecart(sombre, beige)  # le gris est plus près, couleur par couleur…
    assert cs.ecart_a_l_oeil(sombre, beige) < cs.ecart_a_l_oeil(gris, beige)  # … mais c'est le beige un peu sombre qui lui ressemble


def test_la_correction_va_vers_la_cible_sans_sortir_des_bornes():
    depart = np.array([1.0, 0.8, 0.6])
    vu, cible = np.array([0.2, 0.1, 0.05]), np.array([0.3, 0.1, 0.0005])
    t = cs.corriger(depart, depart, vu, cible)
    assert t[0] > depart[0] * 1.5 and abs(t[1] - depart[1]) < 1e-9  # l'image suit mal la teinte : on corrige plus que l'écart
    assert abs(cs.corriger(depart, depart, vu, cible, gain=1.0)[0] - 1.5) < 1e-9
    # le gain mesuré entre deux tours : teinte × 2 → image × 1,41 = gain 0,5 ; teinte inchangée → le gain de départ
    g = cs.gain_mesure([1.0, 1.0, 1.0], [0.2, 0.2, 0.2], [2.0, 1.0, 1.02], [0.2 * 2 ** 0.5, 0.2, 0.3])
    assert abs(g[0] - 0.5) < 1e-6 and g[1] == cs.GAIN and g[2] == cs.GAIN
    assert abs(t[2] - depart[2] * cs.BORNES[0]) < 1e-9  # jamais plus loin que la borne
    assert cs.ecart(vu, vu) == 0.0 and cs.ecart(vu, cible) > cs.TOLERANCE
    sols = [{"teinte": [1.0, 1.0, 1.0], "source": "photo"}, {"teinte": [1.0, 1.0, 1.0]}]
    cs.poser(sols, t, "réglée à l'image")
    cs.poser(sols, t, "réglée à l'image")
    assert sols[0]["teinte"] == [round(float(v), 3) for v in t] and sols[0]["source"] == "photo ; réglée à l'image"
    assert sols[1]["source"] == "réglée à l'image"
