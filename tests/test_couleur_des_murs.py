"""La couleur des murs peints réglée à l'image (moteur/couleur_des_murs.py, 11/12/2026)."""
import numpy as np

from moteur import carrelage_sur_mesure as csm
from moteur import couleur_des_murs as cm
from moteur import murs_photos as mp
from moteur.logement import RevetementMur
from moteur.teinte_photo import lineaire

VUES = [{"photo": "photo-12", "couleur": [180, 82, 67]}]
ROUGE = {"de": [5, 0], "a": [5, 4], "bas": 0.0, "matiere": "peinture", "couleur": [237, 112, 89], "couleurs_vues": VUES,
         "statut": "estime", "source": "photos (essai)"}
CLE = "sejour_1|photo-12:180,82,67"
FAIENCE = {"de": [0, 4], "a": [0, 0], "bas": 0.9, "haut": 1.5, "matiere": "carrelage_sur_mesure", "couleur": [237, 237, 237],
           "carrelage": {"carreau": [0.2, 0.2]}, "statut": "estime", "source": "photos (essai)"}
ANCIEN = {"de": [0, 0], "a": [5, 0], "bas": 0.0, "matiere": "peinture", "couleur": [40, 90, 60], "statut": "mesure", "source": "dit"}
PIECE = {"id": "sejour_1", "contour": [[0, 0], [5, 0], [5, 4], [0, 4]], "revetements": [ROUGE, FAIENCE, ANCIEN]}
LOGEMENT = {"hauteur_sous_plafond": 2.5, "pieces": [PIECE], "murs": [], "ouvertures": []}
CAM = [0.5, 2.0, 1.5, 0.0, 0.0, 200.0, 200.0, 150.0]  # au bord ouest, tourné vers l'est : le mur rouge en face (image 400 × 300)


def test_le_format_garde_ce_que_les_photos_montrent_a_cote_de_la_peinture():
    r = RevetementMur.model_validate({**ROUGE, "couleur": [150, 40, 30]})
    assert tuple(r.couleur) == (150, 40, 30) and r.couleurs_vues == VUES


def test_seuls_les_pans_peints_et_mesures_sont_regles():
    groupes = cm.pans_peints(LOGEMENT)
    assert list(groupes) == [CLE] and groupes[CLE] == [ROUGE]  # ni la faïence, ni le pan dit par une personne (sans photo)
    assert cm.piece_de(CLE) == "sejour_1"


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
    m = cm.mesurer(LOGEMENT, vues, cm.pans_peints(LOGEMENT))[CLE]
    assert m["vues"] == 1 and m["points"] >= cm.POINTS_MIN
    assert np.allclose(m["couleur"], lineaire(np.array([226, 164, 151])))
    assert cm.mesurer(LOGEMENT, vues[1:], cm.pans_peints(LOGEMENT)) == {}  # aucune vue prise dans la pièce : pas de mesure


def test_la_cible_est_ce_que_la_photo_montre_ramene_au_blanc_de_l_image():
    vu = lineaire(np.array([180, 82, 67]))
    # la photo est plus sombre que la maquette (murs blancs à 182 sur la photo, 205 sur l'image) : le mur doit sortir plus clair d'autant
    mesures = {"photo-12": {"blanc_photo": lineaire(np.array([182, 182, 182])), "blanc_rendu": lineaire(np.array([205, 205, 205]))},
               "photo-03": {"blanc_photo": lineaire(np.array([200, 200, 200])), "blanc_rendu": lineaire(np.array([200, 200, 200]))},
               "photo-04": {"blanc_photo": lineaire(np.array([210, 210, 210])), "blanc_rendu": lineaire(np.array([200, 200, 200]))}}
    rapports, du_logement = cm.rapports_des_blancs(mesures)
    r12 = lineaire(np.array([205, 205, 205])) / lineaire(np.array([182, 182, 182]))
    assert np.allclose(rapports["photo-12"], r12) and np.allclose(du_logement, 1.0)  # la médiane des trois vues
    assert np.allclose(cm.cible([ROUGE], rapports, du_logement), vu * r12)
    # une photo sans mur blanc mesuré (salle d'eau toute en couleur) : le rapport du logement ; ici 1, la couleur même de la photo
    sans = {k: v for k, v in rapports.items() if k != "photo-12"}
    assert cm.ecran(cm.cible([ROUGE], sans, 1.0)) == [180, 82, 67]
    assert np.allclose(cm.rapports_des_blancs({})[1], 1.0)
    # une vue mal mesurée (blanc de la photo trois fois plus sombre) ne triple pas la clarté du mur
    fou = cm.rapports_des_blancs({"photo-12": {"blanc_photo": np.full(3, 0.2), "blanc_rendu": np.full(3, 0.6)}})[0]["photo-12"]
    assert np.allclose(fou, cm.RAPPORT[1])
    # deux photos du même mur : la médiane
    deux = [{**ROUGE, "couleurs_vues": [*VUES, {"photo": "photo-03", "couleur": [160, 70, 60]}]}]
    attendu = (lineaire(np.array([180, 82, 67])) * r12 + lineaire(np.array([160, 70, 60]))) / 2
    assert np.allclose(cm.cible(deux, rapports, du_logement), attendu)


def test_le_blanc_du_logement_ne_compte_que_les_vues_qui_ont_assez_de_mur_blanc():
    blanc = np.array([0.5, 0.5, 0.5])
    mesures = {"photo-01": {"blanc_rendu": blanc, "blanc_photo": blanc, "points": 200},
               "photo-02": {"blanc_rendu": blanc * 1.2, "blanc_photo": blanc, "points": 150},
               "photo-03": {"blanc_rendu": blanc * 1.1, "blanc_photo": blanc, "points": 90},
               "photo-04": {"blanc_rendu": blanc * 0.7, "blanc_photo": blanc, "points": 15},   # peu de mur blanc : pour SES murs
               "photo-05": {"blanc_rendu": blanc * 0.7, "blanc_photo": blanc, "points": 14}}
    rapports, du_logement = cm.rapports_des_blancs(mesures)
    assert np.allclose(rapports["photo-04"], 0.7) and np.allclose(du_logement, 1.1)
    assert np.allclose(cm.rapports_des_blancs({"photo-04": mesures["photo-04"]})[1], 0.7)  # rien d'autre : ce peu-là


def test_le_rapport_d_une_vue_prend_la_teinte_du_logement_et_garde_sa_clarte():
    # app-002, photo-09 (15/12/2026) : le « blanc » de la photo lu sur un mur crème à l'ombre et sur des carreaux crème ; le
    # rapport de la vue tirait vers le bleu (bleu / rouge 1,32) et les carreaux crème de la cuisine sortaient bleu pâle
    blanc = np.array([0.5, 0.5, 0.5])
    mesures = {"photo-01": {"blanc_rendu": blanc, "blanc_photo": blanc, "points": 200},
               "photo-02": {"blanc_rendu": blanc * 1.2, "blanc_photo": blanc, "points": 150},
               "photo-09": {"blanc_rendu": blanc, "blanc_photo": np.array([0.6, 0.5, 0.3]), "points": 42}}
    rapports, _ = cm.rapports_des_blancs(mesures)
    brut = blanc / np.array([0.6, 0.5, 0.3])
    assert np.allclose(rapports["photo-09"], rapports["photo-09"][1])  # la teinte du logement (ici aucune) …
    assert np.isclose(rapports["photo-09"] @ cm.CLARTE, brut @ cm.CLARTE)  # … et la clarté de sa vue
    # des photos toutes de la même dominante (un logement photographié chaud) : la dominante reste corrigée
    chaud = {n: {**m, "blanc_photo": m["blanc_photo"] * np.array([1.1, 1.0, 0.8])} for n, m in mesures.items() if n != "photo-09"}
    r, du_logement = cm.rapports_des_blancs(chaud)
    assert np.allclose(r["photo-01"] / r["photo-01"][1], [1 / 1.1, 1.0, 1 / 0.8])
    assert np.allclose(du_logement / du_logement[1], [1 / 1.1, 1.0, 1 / 0.8])


def test_la_peinture_est_corrigee_vers_la_cible_et_reste_une_peinture():
    depart = cm.peinture([ROUGE])
    vu, vise = lineaire(np.array([226, 164, 151])), lineaire(np.array([203, 96, 77]))
    p = cm.corriger(depart, depart, vu, vise)
    assert np.all(p < depart) and p[1] / depart[1] < p[0] / depart[0]  # moins de vert et de bleu surtout : plus rouge
    assert np.allclose(p, np.clip(depart * (vise / vu) ** (1 / cm.GAIN), *cm.PEINTURE))
    # l'image qui ne suit qu'à moitié : la correction suivante est doublée (gain mesuré 0,5)
    gain = cm.gain_mesure(depart, vu, depart * 0.5, vu * 0.5 ** 0.5)
    assert np.allclose(gain, 0.5)
    assert np.allclose(cm.gain_mesure(depart, vu, depart, vu), cm.GAIN)  # peinture inchangée : rien à mesurer
    # bornes : jamais plus de 3 fois plus claire que la peinture de départ, jamais plus blanche qu'une peinture
    assert np.all(cm.corriger(depart, depart, vu, vu * 100) <= np.minimum(depart * cm.DU_DEPART[1], cm.PEINTURE[1]) + 1e-12)
    # demandée plus claire qu'une peinture ne peut l'être : elle s'arrête à la plus claire et GARDE SA TEINTE (un carrelage beige
    # ne devient pas gris : salle d'eau d'app-002, essai n60)
    beige = lineaire(np.array([226, 208, 187]))
    claire = cm.corriger(beige, beige, lineaire(np.array([179, 164, 152])), lineaire(np.array([210, 194, 190])))
    assert abs(float(claire.max()) - cm.PEINTURE[1]) < 1e-9 and claire[0] > claire[1] > claire[2]
    voulue = beige * (lineaire(np.array([210, 194, 190])) / lineaire(np.array([179, 164, 152]))) ** (1 / cm.GAIN)
    assert np.allclose(claire / claire.max(), voulue / voulue.max())  # les mêmes proportions que la peinture demandée
    assert cm.ecart(vu, vu) == 0 and abs(cm.ecart(vu * 1.1, vu) - np.log(1.1)) < 1e-9


def test_le_reglage_ne_change_pas_la_teinte_de_la_peinture():
    """(essai n68, salle d'eau d'app-001) Un mur de carreaux beige-gris à l'ombre, à côté d'un mur rouge brique, sort rosé à
    l'image : le réglage ne le peint pas turquoise pour compenser le reflet."""
    depart = lineaire(np.array([226, 223, 209]))
    vu, vise = lineaire(np.array([157, 127, 120])), lineaire(np.array([163, 160, 154]))
    p = depart
    for _ in range(4):
        p = cm.corriger(p, depart, vu, vise)  # l'image ne suit pas : le réglage insiste, quatre tours
    r, v, b = cm.ecran(p)
    assert max(r, v, b) - min(r, v, b) <= 8 and min(r, v, b) >= 200  # clair et presque neutre : pas (172, 237, 236)
    # une peinture franche peut devenir plus vive ou plus éteinte, à sa teinte : le rouge brique reste rouge brique
    rouge = lineaire(np.array([237, 112, 89]))
    vive = cm.garder_la_teinte(lineaire(np.array([189, 74, 61])), rouge)
    assert np.allclose(vive, lineaire(np.array([189, 74, 61])), atol=0.004)  # (le réglage gardé de n61 : inchangé)
    # … jamais retournée en sa couleur opposée : demandée bleu-vert, elle devient grise
    assert np.ptp(cm.garder_la_teinte(np.array([0.2, 0.5, 0.5]), rouge)) <= 2 * cm.NEUTRE * 0.4 + 1e-9
    # une peinture grise au départ reste presque grise, et sa clarté n'est pas touchée
    grise = cm.garder_la_teinte(np.array([0.3, 0.5, 0.7]), np.array([0.5, 0.5, 0.5]))
    assert abs(float(grise.mean()) - 0.5) < 1e-9 and np.ptp(grise) <= 2 * cm.NEUTRE * 0.5 + 1e-9


def test_poser_ecrit_la_peinture_sans_toucher_a_ce_que_les_photos_montrent():
    pan = dict(ROUGE)
    cm.poser([pan], lineaire(np.array([150, 40, 30])), "peinture réglée à l'image")
    cm.poser([pan], lineaire(np.array([150, 40, 30])), "peinture réglée à l'image")
    assert pan["couleur"] == [150, 40, 30] and pan["couleurs_vues"] == VUES
    assert pan["source"].count("peinture réglée à l'image") == 1


def test_un_papier_peint_est_pose_en_couleur_unie_et_garde_ce_que_la_photo_montre():
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 3], [0, 3]]}]}
    mesure = {"photo": "photo-02", "piece": "sejour_1", "cote": 0, "de": [0.0, 0.0], "a": [3.0, 0.0], "bas": 0.0, "haut": None,
              "sorte": "papier_peint", "dit": "rose", "couleur": [237, 204, 176], "couleur_vue": [206, 162, 129], "raison": None}
    sortie, changements, doutes = mp.appliquer(logement, [mesure])
    (r,) = sortie["pieces"][0]["revetements"]
    assert r["matiere"] == "peinture" and r["couleur"] == [237, 204, 176]
    assert r["couleurs_vues"] == [{"photo": "photo-02", "couleur": [206, 162, 129]}]
    assert "papier peint" in r["source"] and not doutes and len(changements) == 1
    RevetementMur.model_validate(r)
    # une faïence unie garde aussi ce que la photo montre : son carreau sera réglé à l'image comme une peinture
    faience = {**mesure, "sorte": "faience", "dit": "blanche", "carrelage": {"carreau": [0.2, 0.2]}}
    (f,) = mp.appliquer(logement, [faience])[0]["pieces"][0]["revetements"]
    assert f["matiere"] == "carrelage_sur_mesure" and f["couleurs_vues"] == [{"photo": "photo-02", "couleur": [206, 162, 129]}]
    RevetementMur.model_validate(f)


def test_une_faience_unie_se_regle_comme_une_peinture_et_son_joint_suit():
    carreaux = {**FAIENCE, "couleur": [237, 237, 215], "carrelage": csm.fiche(carreau=[0.2, 0.2], couleur=[237, 237, 215]),
                "couleurs_vues": [{"photo": "photo-09", "couleur": [169, 160, 150]}]}
    logement = {**LOGEMENT, "pieces": [{**PIECE, "revetements": [ROUGE, carreaux, ANCIEN]}]}
    groupes = cm.pans_peints(logement)
    cle = "sejour_1|photo-09:169,160,150 (carreaux)"
    assert list(groupes) == [CLE, cle] and cm.piece_de(cle) == "sejour_1" and groupes[cle] == [carreaux]
    assert len(cm.points_d_un_pan(logement, logement["pieces"][0], carreaux))  # lus entre le bas et le haut du bandeau
    cm.poser(groupes[cle], lineaire(np.array([190, 180, 168])), "carreau réglé à l'image")
    assert carreaux["couleur"] == [190, 180, 168] and carreaux["carrelage"]["couleur"] == [190, 180, 168]
    assert carreaux["carrelage"]["couleur_joint"] == csm.fiche(couleur=[190, 180, 168])["couleur_joint"]  # le joint suit le carreau
    assert carreaux["carrelage"]["carreau"] == [0.2, 0.2] and carreaux["couleurs_vues"][0]["couleur"] == [169, 160, 150]
    RevetementMur.model_validate(carreaux)
    # une faïence sans fiche de carreau (un marbre de la bibliothèque, un motif recopié) n'est pas réglée ainsi
    assert list(cm.pans_peints({**LOGEMENT, "pieces": [{**PIECE, "revetements": [{**carreaux, "carrelage": None}]}]})) == []


def test_un_point_vu_a_travers_un_cote_ouvert_est_reconnu():
    assert mp._pres_du_segment((5.07, 8.54), (4.8, 8.63), (6.66, 8.63)) < mp.PRES_D_UN_VIDE
    assert mp._pres_du_segment((3.5, 8.54), (4.8, 8.63), (6.66, 8.63)) > 1.0
    assert abs(mp._pres_du_segment((1.0, 1.0), (0.0, 0.0), (0.0, 0.0)) - 2 ** 0.5) < 1e-9  # un segment réduit à un point
