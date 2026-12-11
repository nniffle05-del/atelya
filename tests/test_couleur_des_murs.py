"""La couleur des murs peints réglée à l'image (moteur/couleur_des_murs.py, 11/12/2026)."""
import numpy as np

from moteur import couleur_des_murs as cm
from moteur import murs_photos as mp
from moteur.logement import RevetementMur
from moteur.teinte_photo import lineaire

ROUGE = {"de": [5, 0], "a": [5, 4], "bas": 0.0, "matiere": "peinture", "couleur": [237, 112, 89], "couleur_mesuree": [237, 112, 89],
         "statut": "estime", "source": "photos (essai)"}
FAIENCE = {"de": [0, 4], "a": [0, 0], "bas": 0.9, "haut": 1.5, "matiere": "carrelage_sur_mesure", "couleur": [237, 237, 237],
           "carrelage": {"carreau": [0.2, 0.2]}, "statut": "estime", "source": "photos (essai)"}
ANCIEN = {"de": [0, 0], "a": [5, 0], "bas": 0.0, "matiere": "peinture", "couleur": [40, 90, 60], "statut": "mesure", "source": "dit"}
PIECE = {"id": "sejour_1", "contour": [[0, 0], [5, 0], [5, 4], [0, 4]], "revetements": [ROUGE, FAIENCE, ANCIEN]}
LOGEMENT = {"hauteur_sous_plafond": 2.5, "pieces": [PIECE], "murs": [], "ouvertures": []}
CAM = [0.5, 2.0, 1.5, 0.0, 0.0, 200.0, 200.0, 150.0]  # au bord ouest, tourné vers l'est : le mur rouge en face (image 400 × 300)


def test_le_format_garde_la_couleur_mesuree_a_cote_de_la_peinture():
    r = RevetementMur.model_validate({**ROUGE, "couleur": [150, 40, 30]})
    assert tuple(r.couleur) == (150, 40, 30) and tuple(r.couleur_mesuree) == (237, 112, 89)


def test_seuls_les_pans_peints_et_mesures_sont_regles():
    groupes = cm.pans_peints(LOGEMENT)
    assert list(groupes) == ["sejour_1|237,112,89"] and groupes["sejour_1|237,112,89"] == [ROUGE]
    assert cm.piece_de("sejour_1|237,112,89") == "sejour_1"


def test_les_points_d_un_pan_restent_sur_lui():
    pts = cm.points_d_un_pan(LOGEMENT, PIECE, ROUGE)
    assert len(pts) > 200
    assert np.all(np.abs(pts[:, 0] - 5.0) < 0.05) and pts[:, 1].min() > 0 and pts[:, 1].max() < 4
    assert pts[:, 2].min() >= cm.BORD - 1e-9 and pts[:, 2].max() <= 2.5 - cm.BORD + 1e-9
    bandeau = cm.points_d_un_pan(LOGEMENT, PIECE, {**ROUGE, "bas": 0.9, "haut": 1.5})  # une crédence : entre ses bords
    assert len(bandeau) and bandeau[:, 2].min() >= 0.9 + cm.BORD - 1e-9 and bandeau[:, 2].max() <= 1.5 - cm.BORD + 1e-9


def test_la_couleur_du_mur_se_lit_sur_les_images_de_sa_piece():
    image = np.zeros((300, 400, 3), np.uint8)
    image[:] = (226, 164, 151)  # le rouge brique sorti rose saumon
    vues = [{"piece": "sejour_1", "cam": CAM, "image": image}, {"piece": "cuisine_1", "cam": CAM, "image": image * 0}]
    m = cm.mesurer(LOGEMENT, vues, cm.pans_peints(LOGEMENT))["sejour_1|237,112,89"]
    assert m["vues"] == 1 and m["points"] >= cm.POINTS_MIN
    assert np.allclose(m["couleur"], lineaire(np.array([226, 164, 151])))
    assert cm.mesurer(LOGEMENT, vues[1:], cm.pans_peints(LOGEMENT)) == {}  # aucune vue prise dans la pièce : pas de mesure


def test_la_cible_est_la_couleur_mesuree_a_cote_du_blanc_de_l_image():
    blanc = lineaire(np.array([205, 203, 198]))
    cible = cm.cible([ROUGE], blanc)
    assert np.allclose(cible, lineaire(np.array([237, 112, 89])) * blanc / cm.BLANC)
    # un mur de la couleur du blanc d'Atelya doit montrer le blanc de l'image
    assert cm.ecran(cm.cible([{**ROUGE, "couleur_mesuree": mp.ecran(cm.BLANC)}], blanc)) == [205, 203, 198]
    # le blanc de l'image : celui des vues de la pièce, sinon de toutes (une salle d'eau toute en couleur)
    blancs = [("sejour_1", np.array([0.6, 0.6, 0.6])), ("chambre_1", np.array([0.4, 0.4, 0.4])), ("chambre_1", np.array([0.5, 0.5, 0.5]))]
    assert np.allclose(cm.blanc_de_l_image(blancs, "sejour_1"), 0.6)
    assert np.allclose(cm.blanc_de_l_image(blancs, "salle_d_eau_1"), 0.5)
    assert cm.blanc_de_l_image([], "sejour_1") is None


def test_la_peinture_est_corrigee_vers_la_cible_et_reste_une_peinture():
    depart = cm.mesuree([ROUGE])
    vu, vise = lineaire(np.array([226, 164, 151])), lineaire(np.array([203, 96, 77]))
    p = cm.corriger(depart, depart, vu, vise)
    assert np.all(p < depart) and p[1] / depart[1] < p[0] / depart[0]  # moins de vert et de bleu surtout : plus rouge
    assert np.allclose(p, np.clip(depart * (vise / vu) ** (1 / cm.GAIN), *cm.PEINTURE))
    # l'image qui ne suit qu'à moitié : la correction suivante est doublée (gain mesuré 0,5)
    gain = cm.gain_mesure(depart, vu, depart * 0.5, vu * 0.5 ** 0.5)
    assert np.allclose(gain, 0.5)
    assert np.allclose(cm.gain_mesure(depart, vu, depart, vu), cm.GAIN)  # peinture inchangée : rien à mesurer
    # bornes : jamais plus de 3 fois plus claire que la couleur mesurée, jamais plus blanche qu'une peinture
    assert np.all(cm.corriger(depart, depart, vu, vu * 100) <= np.minimum(depart * cm.DU_DEPART[1], cm.PEINTURE[1]) + 1e-12)
    assert cm.ecart(vu, vu) == 0 and abs(cm.ecart(vu * 1.1, vu) - np.log(1.1)) < 1e-9


def test_poser_ecrit_la_peinture_sans_toucher_a_la_couleur_mesuree():
    pan = dict(ROUGE)
    cm.poser([pan], lineaire(np.array([150, 40, 30])), "peinture réglée à l'image")
    cm.poser([pan], lineaire(np.array([150, 40, 30])), "peinture réglée à l'image")
    assert pan["couleur"] == [150, 40, 30] and pan["couleur_mesuree"] == [237, 112, 89]
    assert pan["source"].count("peinture réglée à l'image") == 1


def test_un_papier_peint_est_pose_en_couleur_unie_et_garde_sa_couleur_mesuree():
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 3], [0, 3]]}]}
    mesure = {"photo": "photo-02", "piece": "sejour_1", "cote": 0, "de": [0.0, 0.0], "a": [3.0, 0.0], "bas": 0.0, "haut": None,
              "sorte": "papier_peint", "dit": "rose", "couleur": [237, 204, 176], "raison": None}
    sortie, changements, doutes = mp.appliquer(logement, [mesure])
    (r,) = sortie["pieces"][0]["revetements"]
    assert r["matiere"] == "peinture" and r["couleur"] == [237, 204, 176] and r["couleur_mesuree"] == [237, 204, 176]
    assert "papier peint" in r["source"] and not doutes and len(changements) == 1
    RevetementMur.model_validate(r)
    # une faïence ne porte pas de couleur mesurée à régler : son carrelage a sa propre couleur
    faience = {**mesure, "sorte": "faience", "dit": "blanche", "carrelage": {"carreau": [0.2, 0.2]}}
    (f,) = mp.appliquer(logement, [faience])[0]["pieces"][0]["revetements"]
    assert "couleur_mesuree" not in f


def test_un_point_vu_a_travers_un_cote_ouvert_est_reconnu():
    assert mp._pres_du_segment((5.07, 8.54), (4.8, 8.63), (6.66, 8.63)) < mp.PRES_D_UN_VIDE
    assert mp._pres_du_segment((3.5, 8.54), (4.8, 8.63), (6.66, 8.63)) > 1.0
    assert abs(mp._pres_du_segment((1.0, 1.0), (0.0, 0.0), (0.0, 0.0)) - 2 ** 0.5) < 1e-9  # un segment réduit à un point
