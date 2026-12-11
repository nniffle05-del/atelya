"""Le blanc des murs visé par la maquette, réglé à l'image (moteur/blanc_vise.py, 10/12/2026)."""
import numpy as np

from moteur import blanc_vise as bv
from moteur.teinte_photo import lineaire

PIECE = {"id": "sejour_1", "contour": [[0, 0], [5, 0], [5, 4], [0, 4]],
         "revetements": [{"de": [5, 0], "a": [5, 4], "bas": 0.0, "matiere": "peinture", "couleur": [40, 90, 60]}]}
LOGEMENT = {"pieces": [PIECE], "murs": [], "ouvertures": []}
CAM = [0.5, 2.0, 1.5, 0.0, 0.0, 400.0, 400.0, 300.0]  # au bord ouest, tourné vers l'est (le mur peint en face)


def test_un_pan_peint_n_est_pas_le_blanc():
    assert bv._sur_un_revetement(PIECE, (5.0, 2.0, 1.6))
    assert not bv._sur_un_revetement(PIECE, (2.5, 0.0, 1.6))


def test_rapport_photo_creme_contre_maquette_grise():
    photo = np.zeros((600, 800, 3), np.uint8); photo[:] = (225, 205, 180)
    rendu = np.zeros((300, 400, 3), np.uint8); rendu[:] = (190, 190, 190)  # rendue à 50 %
    cam_r = CAM[:5] + [200.0, 200.0, 150.0]
    r = bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE)
    assert r is not None and r["points"] >= bv.POINTS_MIN
    p, m = lineaire(np.array([225, 205, 180])), lineaire(np.array([190, 190, 190]))
    assert abs(r["clarte"] - float(p @ bv.POIDS) / float(m @ bv.POIDS)) < 1e-6
    assert r["teinte"][0] > 1.05 and r["teinte"][2] < 0.9  # plus rouge, moins bleu que la maquette


def test_un_meuble_de_la_photo_n_est_pas_le_blanc_du_mur():
    # la photo : des murs crème, et une grande armoire sombre devant le mur d'en face à gauche ; la maquette (vide) : murs gris
    photo = np.zeros((600, 800, 3), np.uint8); photo[:] = (225, 205, 180)
    photo[:, :520] = (90, 60, 40)
    rendu = np.zeros((300, 400, 3), np.uint8); rendu[:] = (190, 190, 190)
    cam_r = CAM[:5] + [200.0, 200.0, 150.0]
    faux = bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE)
    juste = bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE, [[0, 0, 500, 600]])
    p, m = lineaire(np.array([225, 205, 180])), lineaire(np.array([190, 190, 190]))
    assert faux is not None and faux["clarte"] < 0.7 * float(p @ bv.POIDS) / float(m @ bv.POIDS)  # l'armoire lue pour du mur
    assert juste is not None and juste["points"] < faux["points"]
    assert abs(juste["clarte"] - float(p @ bv.POIDS) / float(m @ bv.POIDS)) < 1e-6 and np.allclose(juste["blanc_photo"], p)
    # tout le mur caché : la vue ne dit plus rien (plutôt que de dire faux)
    assert bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE, [[0, 0, 800, 600]]) is None
    # peu de mur blanc hors du meuble : la vue ne compte plus pour le logement, mais dit encore le blanc de sa photo
    etroit = [[0, 0, 700, 600]]
    assert bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE, etroit) is None
    peu = bv.rapports_d_une_vue(photo, rendu, CAM, cam_r, LOGEMENT, PIECE, etroit, bv.POINTS_PEU)
    assert peu is not None and bv.POINTS_PEU <= peu["points"] < bv.POINTS_MIN and np.allclose(peu["blanc_photo"], p)
    # sans objet lu, rien ne change
    assert bv.hors_des_objets(np.zeros((3, 3)), CAM, None).shape == (3, 3) and bv.hors_des_objets(np.zeros((3, 3)), CAM, []).shape == (3, 3)


def test_la_correction_suit_les_photos_dans_ses_bornes():
    vise = {"clarte_murs": 0.80, "teinte_visee": [1.0, 1.0, 1.0]}
    plus_clair = [{"clarte": 1.1, "teinte": np.array([1.04, 1.0, 0.95])}] * 3
    s = bv.corriger(vise, plus_clair, 0.80)
    assert abs(s["clarte_murs"] - 0.80 * 1.1 ** (1 / bv.REPONSE_DEPART["clarte"])) < 1e-6  # la clarté n'en rend que la moitié
    assert s["teinte_visee"][0] > 1.0 > s["teinte_visee"][2]
    s = bv.corriger(vise, [{"clarte": 3.0, "teinte": np.array([1.5, 1.0, 0.5])}] * 3, 0.80)
    assert abs(s["clarte_murs"] - 0.80 * bv.BORNES[1]) < 1e-6
    assert max(abs(v - 1) for v in s["teinte_visee"]) < bv.TEINTE_MAX + 0.05
    assert bv.corriger(vise, plus_clair[:1], 0.80) is None  # une seule vue : pas assez sûr


def test_pas_de_correction_quand_les_photos_se_contredisent():
    vise = {"clarte_murs": 0.80, "teinte_visee": [1.0, 1.0, 1.0]}
    melange = [{"clarte": c, "teinte": np.array([1.05, 1.0, 0.92])} for c in (0.76, 0.9, 1.2, 1.3, 0.85, 1.1)]
    s = bv.corriger(vise, melange, 0.80)
    assert s["clarte_murs"] == 0.80  # trois disent plus sombre, trois plus clair : rien
    assert s["teinte_visee"][0] > 1.0 > s["teinte_visee"][2]  # mais toutes disent plus crème


def test_la_reponse_mesuree_d_un_tour_a_l_autre():
    vise0 = {"clarte_murs": 0.80, "teinte_visee": [1.0, 1.0, 1.0]}
    r0 = [{"clarte": 1.09, "teinte": np.array([1.0, 1.0, 1.0])}] * 3
    vise1 = {"clarte_murs": 0.872, "teinte_visee": [1.0, 1.0, 1.0]}
    r1 = [{"clarte": 1.052, "teinte": np.array([1.0, 1.0, 1.0])}] * 3  # +9 % visé → le rapport n'a perdu que 3,6 %
    s = bv.corriger(vise1, r1, 0.80, avant=(vise0, r0))
    g = np.log(1.09 / 1.052) / np.log(0.872 / 0.80)
    assert abs(g - 0.41) < 0.02
    assert abs(s["clarte_murs"] - 0.872 * 1.052 ** (1 / g)) < 1e-3  # le pas est agrandi d'autant
