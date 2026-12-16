"""Les photos du client à l'écran de vérification (moteur/photos_verification.py) : questions à poser, réponses à ranger."""
import numpy as np
import pytest

from moteur import photos_verification as pv
from moteur.images import ecrire_image


def _fiche():
    cam = lambda x, y, cap: {"x": x, "y": y, "z": 1.3, "cap": cap, "tangage": 0.0, "f": 500.0, "u0": 300.0, "v0": 200.0}
    return {"photos": "photos", "fichier": "{nom}.jpg", "cameras": {"photo-01": {"camera": cam(2, 2, 0), "piece": "sejour_1"}},
            "incertaines": {"photo-02": {"camera": cam(7, 2, 90), "piece": "chambre_1", "hesite_avec": ["chambre_2"]},
                            "photo-04": {"camera": cam(3, 3, 10), "piece": "sejour_1"}},
            "a_verifier": {"photo-03": {"camera": cam(1, 5, 180), "piece": "cuisine_1", "a_verifier": "les meubles vus ne vont pas"}},
            "non_calees": {"photo-05": "trop peu de murs visibles"},
            "a_pointer": {"photo-04": "Atelya n'est pas sûr de la pièce.", "photo-03": "Pièce donnée : cuisine_1, mais…",
                          "photo-02": "Atelya hésite entre chambre_1 et chambre_2.", "photo-05": "Atelya n'a pas pu placer cette photo."}}


def test_questions_pour_l_ecran(tmp_path):
    for i in range(1, 6):
        ecrire_image(tmp_path / f"photo-0{i}.jpg", np.full((400, 2000, 3), 40 * i, np.uint8))
    q = pv.questions_pour_l_ecran(_fiche(), tmp_path, largeur=500)["questions"]
    assert [x["nom"] for x in q] == ["photo-02", "photo-03", "photo-04", "photo-05"]  # hésitations, puis doutes, puis le reste
    assert all(x["image"].startswith("data:image/jpeg;base64,") and x["largeur"] == 500 and x["hauteur"] == 100 for x in q)
    assert q[0]["hesite_avec"] == ["chambre_2"] and q[0]["proposition"] == {"x": 7, "y": 2, "cap": 90}
    assert q[3]["proposition"] is None and q[3]["piece"] is None                      # photo non placée : rien à proposer
    assert "photo-01" not in [x["nom"] for x in q]                                    # une photo sûre n'est pas redemandée


def test_questions_avec_les_noms_affiches_a_l_ecran():
    logement = {"pieces": [{"id": "chambre_1", "nom": "Chambre 2"}, {"id": "chambre_10", "nom": "Bureau"}, {"id": "sejour_1", "nom": "Séjour"}, {"id": "wc_1"}]}
    t = pv.avec_les_noms("Atelya hésite entre chambre_1 et chambre_10 (pas sejour_1, ni wc_1).", logement)
    assert t == "Atelya hésite entre « Chambre 2 » et « Bureau » (pas « Séjour », ni wc_1)."
    assert pv.avec_les_noms("chambre_1", None) == "chambre_1"


def test_photo_absente_arrete_tout(tmp_path):
    with pytest.raises(FileNotFoundError):
        pv.questions_pour_l_ecran(_fiche(), tmp_path)


def test_ranger_les_reponses():
    client = {"photo-02": "chambre", "photo-03": "cuisine"}
    d = pv.ranger_les_reponses(client, {"endroits": {"photo-02": [7.123456, 2.0, 91.26], "photo-05": [1, 1]}, "passees": ["photo-03"]})
    assert d["pieces"] == client and d["endroits"] == {"photo-02": [7.123, 2.0, 91.26], "photo-05": [1.0, 1.0]}
    d2 = pv.ranger_les_reponses(d, {"endroits": {"photo-02": [6.0, 2.5, 80]}})         # un nouvel endroit remplace l'ancien
    assert d2["endroits"]["photo-02"] == [6.0, 2.5, 80.0] and d2["endroits"]["photo-05"] == [1.0, 1.0] and d2["pieces"] == client
    assert pv.ranger_les_reponses(None, None) == {"pieces": {}}
    with pytest.raises(ValueError):
        pv.ranger_les_reponses(client, {"endroits": {"photo-02": [7.0]}})
    # (8/12/2026) une pièce choisie d'un bouton : elle remplace celle du client, devient sûre, et l'ancien endroit pointé s'en va
    d3 = pv.ranger_les_reponses(d2, {"pieces": {"photo-02": "chambre_2"}})
    assert d3["pieces"] == {"photo-02": "chambre_2", "photo-03": "cuisine"} and d3["confirmees"] == ["photo-02"]
    assert d3["endroits"] == {"photo-05": [1.0, 1.0]}
    d4 = pv.ranger_les_reponses(d3, {"pieces": {"photo-05": "sejour_1"}, "endroits": {"photo-05": [2, 2, 0]}})  # pièce ET endroit : gardés
    assert d4["endroits"] == {"photo-05": [2.0, 2.0, 0.0]} and d4["confirmees"] == ["photo-02", "photo-05"]
    with pytest.raises(ValueError):
        pv.ranger_les_reponses(client, {"pieces": {"photo-02": 3}})


def test_endroits_douteux_a_la_fin_avec_la_place_proposee(tmp_path):
    for i in range(1, 6):
        ecrire_image(tmp_path / f"photo-0{i}.jpg", np.full((40, 60, 3), 40 * i, np.uint8))
    fiche = _fiche()
    fiche["cameras"]["photo-01"]["endroit_douteux"] = "une autre place dans la pièce irait presque aussi bien"
    fiche["a_pointer"]["photo-01"] = "Atelya a rangé cette photo dans sejour_1, mais il n'est pas sûr de l'endroit."
    q = pv.questions_pour_l_ecran(fiche, tmp_path)["questions"]
    assert [(x["nom"], x["sorte"]) for x in q] == [("photo-02", "piece"), ("photo-03", "piece"), ("photo-04", "piece"), ("photo-05", "piece"), ("photo-01", "endroit")]
    assert q[-1]["proposition"] == {"x": 2, "y": 2, "cap": 0} and q[-1]["piece"] == "sejour_1"   # la place d'Atelya, à confirmer d'un clic
    sans = pv.questions_pour_l_ecran(fiche, tmp_path, endroits=False)["questions"]
    assert [x["nom"] for x in sans] == ["photo-02", "photo-03", "photo-04", "photo-05"]


def test_toutes_les_photos_a_controler_les_moins_sures_d_abord(tmp_path):
    """(8/12/2026) L'écran montre aussi les photos rangées sans question, avec l'appareil complet pour dessiner la pièce
    sur la photo ; l'appareil est ramené aux pixels de l'image montrée."""
    cam = lambda x: {"x": x, "y": 2.0, "z": 1.3, "cap": 10.0, "tangage": -2.0, "f": 600.0, "u0": 500.0, "v0": 300.0}
    fiche = {"fichier": "{nom}.jpg", "a_pointer": {"photo-04": "Atelya n'est pas sûr de la pièce."},
             "incertaines": {"photo-04": {"camera": cam(4), "piece": "sejour_1", "largeur": 1000}},
             "cameras": {"photo-01": {"camera": cam(1), "piece": "sejour_1", "largeur": 1000, "colle": 1.0, "affine": {"comment": "lignes"}},
                         "photo-02": {"camera": cam(2), "piece": "chambre_1", "largeur": 1000, "colle": 0.9, "affine": {"comment": "lignes+lus"}},
                         "photo-03": {"camera": cam(3), "piece": "chambre_1", "largeur": 1000, "colle": 1.0, "affine": {"comment": "depart"}},
                         "photo-05": {"camera": cam(5), "piece": "cuisine_1", "largeur": 1000, "colle": 1.0, "affine": {"comment": "lus+rangees"}}}}
    for i in range(1, 6):
        ecrire_image(tmp_path / f"photo-0{i}.jpg", np.full((600, 1000, 3), 40 * i, np.uint8))
    logement = {"pieces": [{"id": "chambre_1", "nom": "Chambre 2"}]}
    q = pv.questions_pour_l_ecran(fiche, tmp_path, largeur=500, logement=logement, controles=True)["questions"]
    assert [(x["nom"], x["sorte"]) for x in q] == [("photo-04", "piece"), ("photo-03", "controle"), ("photo-05", "controle"),
                                                   ("photo-02", "controle"), ("photo-01", "controle")]
    assert q[1]["question"] == "Atelya a rangé cette photo dans « Chambre 2 »." and q[1]["proposition"] == {"x": 3, "y": 2.0, "cap": 10.0}
    assert q[1]["appareil"] == {"x": 3, "y": 2.0, "z": 1.3, "cap": 10.0, "tangage": -2.0, "f": 300.0, "u0": 250.0, "v0": 150.0}
    assert q[0]["appareil"]["f"] == 300.0                                             # les photos à pointer l'ont aussi
    seules = pv.questions_pour_l_ecran(fiche, tmp_path, largeur=500, controles=["photo-02", "photo-04", "photo-09"])["questions"]
    assert [(x["nom"], x["sorte"]) for x in seules] == [("photo-04", "piece"), ("photo-02", "controle")]
    # second tour : une photo corrigée qu'Atelya range encore « à l'endroit douteux » est montrée, à contrôler
    fiche["cameras"]["photo-03"]["endroit_douteux"] = "petite pièce"
    fiche["a_pointer"]["photo-03"] = "Atelya n'est pas sûr de l'endroit."
    revue = pv.questions_pour_l_ecran(fiche, tmp_path, largeur=500, endroits=False, controles=["photo-03"])["questions"]
    assert [(x["nom"], x["sorte"]) for x in revue] == [("photo-04", "piece"), ("photo-03", "controle")]
    assert pv.appareil_a_l_ecran({"x": 1, "y": 2, "cap": 0, "f": 600.0, "u0": 500.0, "v0": 300.0}, None, 500)["u0"] == 250.0   # fiche sans « largeur »
    assert pv.appareil_a_l_ecran(None, 1000, 500) is None and pv.appareil_a_l_ecran({"x": 1, "y": 2, "cap": 0}, 1000, 500) is None


def test_appareil_regle_a_l_ecran_range_puis_impose():
    """(8/12/2026, NT : la salle de bains peinte plus petite que la photo, « peu importe où je place la caméra ») : l'appareil
    réglé en posant les coins sur la photo part avec les réponses, et Atelya le garde TEL QUEL, zoom compris."""
    a = {"x": 1.2, "y": 0.8, "z": 1.55, "cap": 30.0, "tangage": -7.5, "f": 330.0, "u0": 250.0, "v0": 166.0, "largeur": 500}
    d = pv.ranger_les_reponses({"photo-04": "sejour"}, {"endroits": {"photo-04": [1.2, 0.8, 30.0]}, "appareils": {"photo-04": a}})
    assert d["appareils"]["photo-04"]["f"] == 330.0 and d["appareils"]["photo-04"]["z"] == 1.55
    d2 = pv.ranger_les_reponses(d, {"endroits": {"photo-04": [2.0, 1.0, 10.0]}})       # déplacé ensuite sans coins : l'ancien réglage s'en va
    assert "appareils" not in d2
    d3 = pv.ranger_les_reponses(d, {"pieces": {"photo-04": "chambre_1"}})                # une pièce choisie : idem
    assert "appareils" not in d3
    with pytest.raises(ValueError):
        pv.ranger_les_reponses(None, {"endroits": {"photo-04": [1, 1, 0]}, "appareils": {"photo-04": {**a, "f": "grand"}}})
    with pytest.raises(ValueError):
        pv.ranger_les_reponses(None, {"endroits": {"photo-04": [1, 1, 0]}, "appareils": {"photo-04": {**a, "largeur": 0}}})

    fiche = _fiche()
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [4, 0], [4, 4], [0, 4]]}, {"id": "chambre_1", "contour": [[4, 0], [8, 0], [8, 4], [4, 4]]}]}
    pv.imposer_appareils(fiche, d["appareils"], {"photo-04": (2000, 1333)}, logement)
    c = fiche["cameras"]["photo-04"]
    assert c["impose"] and c["piece"] == "sejour_1" and c["largeur"] == 2000 and c["hauteur"] == 1333
    assert c["camera"]["f"] == 1320.0 and c["camera"]["u0"] == 1000.0 and c["camera"]["z"] == 1.55 and c["camera"]["tangage"] == -7.5
    assert "photo-04" not in fiche["incertaines"] and "photo-04" not in fiche["a_pointer"]
    pv.imposer_appareils(fiche, {"photo-09": a}, {"photo-04": (2000, 1333)})              # photo inconnue : rien
    assert "photo-09" not in fiche["cameras"]


def test_la_piece_confirmee_reste_celle_de_la_photo_quand_l_appareil_est_a_cote():
    """(14/12/2026, app-006 photo 02) : la photo MONTRE le séjour, l'appareil se tient dans la salle à manger d'à côté."""
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [4, 0], [4, 4], [0, 4]]},
                           {"id": "sejour_2", "contour": [[4, 0], [8, 0], [8, 4], [4, 4]]}]}
    fiche = {"cameras": {"photo-02": {"camera": {"x": 5.0, "y": 2.0}, "piece": "sejour_2"},
                         "photo-03": {"camera": {"x": 5.0, "y": 2.0}, "piece": "sejour_2"},
                         "photo-04": {"camera": {"x": 1.0, "y": 2.0}, "piece": "sejour_1"}}}
    dites = {"photo-02": "sejour_1", "photo-03": "sejour_1", "photo-04": "sejour_1", "photo-05": "cuisine"}
    assert pv.garder_les_pieces_montrees(fiche, dites, ["photo-02", "photo-04"], logement) == ["photo-02"]
    assert fiche["cameras"]["photo-02"]["piece"] == "sejour_1" and fiche["cameras"]["photo-02"]["piece_de_l_appareil"] == "sejour_2"
    assert fiche["cameras"]["photo-02"]["camera"] == {"x": 5.0, "y": 2.0}  # l'appareil ne bouge pas
    assert fiche["cameras"]["photo-03"]["piece"] == "sejour_2"  # pièce dite mais pas confirmée : l'endroit pointé compte
    assert "piece_de_l_appareil" not in fiche["cameras"]["photo-04"]
    assert pv.garder_les_pieces_montrees(fiche, None, None, logement) == []


def test_la_maquette_se_regarde_depuis_les_appareils_verifies():
    """(14/12/2026) Les images et la note regardent depuis l'appareil réglé à l'écran, quand il existe ; la pièce confirmée
    de la photo reste celle qu'elle montre ; une photo que la fiche ne connaît pas n'est pas ajoutée."""
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [4, 0], [4, 4], [0, 4]]},
                           {"id": "sejour_2", "contour": [[4, 0], [8, 0], [8, 4], [4, 4]]}]}
    a = {"x": 5.0, "y": 2.0, "z": 1.0, "cap": 180.0, "tangage": 0.0, "f": 500.0, "u0": 500.0, "v0": 330.0, "largeur": 1000}
    fiche = {"cameras": {"photo-02": {"camera": {"x": 1.0, "y": 1.0, "z": 1.0, "cap": 0.0, "tangage": 0.0, "f": 600.0, "u0": 603.0, "v0": 400.0},
                                      "largeur": 1206, "hauteur": 802, "piece": "sejour_1"},
                         "photo-03": {"camera": {"x": 6.0, "y": 1.0}, "largeur": 1206, "hauteur": 802, "piece": "sejour_2"}},
             "incertaines": {}}
    verifies = {"pieces": {"photo-02": "sejour_1"}, "confirmees": ["photo-02"], "appareils": {"photo-02": a, "photo-09": a}}
    assert pv.vue_depuis_les_appareils_verifies(fiche, verifies, logement) == ["photo-02"]
    c = fiche["cameras"]["photo-02"]
    assert c["camera"]["x"] == 5.0 and c["camera"]["cap"] == 180.0 and c["camera"]["f"] == 603.0 and c["impose"]
    assert c["piece"] == "sejour_1" and c["piece_de_l_appareil"] == "sejour_2"
    assert fiche["cameras"]["photo-03"]["camera"] == {"x": 6.0, "y": 1.0} and "photo-09" not in fiche["cameras"]
    assert pv.vue_depuis_les_appareils_verifies(fiche, None, logement) == []


def test_le_juge_regarde_depuis_la_pose_fine_des_appareils_regles():
    """(14/12/2026, juge 0.8.5) La pose fine d'un appareil réglé (affiné par Atelya sans quitter sa place) remplace l'appareil
    réglé pour le juge ; une photo sans pose fine garde l'appareil réglé ; une pose fine sans appareil réglé est ignorée ;
    le fichier de l'écran n'est pas modifié."""
    a = {"x": 5.0, "y": 2.0, "z": 1.0, "cap": 180.0, "tangage": 0.0, "f": 500.0, "u0": 500.0, "v0": 330.0, "largeur": 1000}
    fin = {**a, "x": 5.2, "f": 640.0, "largeur": 1206, "comment": "lignes"}
    verifies = {"pieces": {"photo-02": "sejour_1"}, "appareils": {"photo-02": a, "photo-03": a}}
    regard = pv.appareils_du_juge(verifies, {"appareils": {"photo-02": fin, "photo-09": fin}})
    assert regard["appareils"] == {"photo-02": fin, "photo-03": a} and regard["pieces"] == verifies["pieces"]
    assert verifies["appareils"]["photo-02"] is a
    assert pv.appareils_du_juge(verifies, None) is verifies and pv.appareils_du_juge(None, {"appareils": {"photo-02": fin}}) is None


def test_la_maquette_se_construit_depuis_les_appareils_du_juge_en_gardant_la_piece_montree():
    """(15/12/2026, chantier 94) Chaque photo réglée à l'écran prend l'appareil du juge (pose fine s'il y en a une) ; sa pièce
    reste celle du calage (la pièce qu'elle montre) quand l'appareil se tient à côté, sauf pièce confirmée à l'écran ; une
    photo « incertaine » sans appareil réglé reste incertaine."""
    logement = {"pieces": [{"id": "entree_1", "contour": [[0, 0], [4, 0], [4, 4], [0, 4]]},
                           {"id": "salle_d_eau_1", "contour": [[4, 0], [8, 0], [8, 4], [4, 4]]}]}
    a = {"x": 3.5, "y": 2.0, "z": 1.4, "cap": 0.0, "tangage": 0.0, "f": 500.0, "u0": 500.0, "v0": 330.0, "largeur": 1000}
    fin = {**a, "x": 3.6, "f": 620.0, "largeur": 1206, "comment": "lignes"}
    cam = lambda x: {"camera": {"x": x, "y": 2.0, "z": 1.4, "cap": 0.0, "tangage": 0.0, "f": 600.0, "u0": 603.0, "v0": 400.0},
                     "largeur": 1206, "hauteur": 802, "piece": "salle_d_eau_1"}
    fiche = {"cameras": {"photo-11": cam(4.5), "photo-12": cam(4.6)}, "incertaines": {"photo-09": cam(5.0)}}
    verifies = {"pieces": {"photo-12": "entree_1"}, "confirmees": ["photo-12"], "appareils": {"photo-11": a, "photo-12": a}}
    prises = pv.construire_depuis_les_appareils_verifies(fiche, verifies, {"appareils": {"photo-11": fin}}, logement)
    assert sorted(prises) == ["photo-11", "photo-12"]
    p11, p12 = fiche["cameras"]["photo-11"], fiche["cameras"]["photo-12"]
    assert p11["camera"]["x"] == 3.6 and p11["camera"]["f"] == 620.0  # la pose fine, comme le juge
    assert p11["piece"] == "salle_d_eau_1" and p11["piece_de_l_appareil"] == "entree_1"  # elle montre la salle d'eau
    assert p12["camera"]["x"] == 3.5 and p12["piece"] == "entree_1"  # pièce confirmée à l'écran : elle fait foi
    assert "photo-09" in fiche["incertaines"] and "photo-09" not in fiche["cameras"]


def test_une_pose_fine_qui_fait_reculer_une_famille_de_reperes_n_est_pas_gardee():
    """(14/12/2026) pc/verification/appareils_du_juge.py : un appareil calé sur les fenêtres lues au prix des lignes du sol
    (app-005 photo 07 : lus 23 → 10 px, sol 4 → 12 px) reste tel que réglé ; un petit recul (≤ 3 px) est toléré."""
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "pc" / "verification" / "appareils_du_juge.py"
    spec = importlib.util.spec_from_file_location("appareils_du_juge", chemin)
    outil = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(outil)
    assert not outil.sans_recul({"plafond": [7.5, 11.4], "sol": [3.7, 11.9], "lus": [23.3, 10.2]})
    assert outil.sans_recul({"plafond": [40.0, 2.7], "sol": [40.0, 1.4], "lus": [33.7, 5.6]})
    assert outil.sans_recul({"plafond": [3.1, 5.9], "sol": [4.5, 7.1], "lus": [12.1, 5.1]})
    assert outil.sans_recul(None)
    a = outil.pose_fine({"x": 1, "y": 2, "z": 1.2, "cap": 10, "tangage": 0, "f": 500, "u0": 603, "v0": 400}, "lignes", 1206, None)
    assert a["largeur"] == 1206 and a["comment"] == "lignes" and "ecart" not in a


def test_reprendre_quelques_appareils_ne_touche_que_ces_photos():
    """(16/12/2026) pc/verification/reprendre_des_appareils.py : l'écran ne reçoit que la part des photos à reprendre, et
    l'appareil rendu ne remplace que le leur ; les autres photos gardent l'appareil réglé par NT."""
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "pc" / "verification" / "reprendre_des_appareils.py"
    spec = importlib.util.spec_from_file_location("reprendre_des_appareils", chemin)
    outil = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(outil)
    app = lambda cap: {"x": 1.0, "y": 2.0, "z": 1.2, "cap": cap, "tangage": 0.0, "f": 500.0, "u0": 500.0, "v0": 330.0, "largeur": 1000.0}
    verifies = {"pieces": {"photo-01": "salon_1", "photo-02": "cuisine_1"}, "confirmees": ["photo-01", "photo-02"],
                "appareils": {"photo-01": app(10.0), "photo-02": app(20.0)},
                "endroits": {"photo-01": [1.0, 2.0, 10.0], "photo-02": [1.0, 2.0, 20.0]}}
    part = outil.part_des_appareils(verifies, ["photo-02"])
    assert part["appareils"] == {"photo-02": app(20.0)} and part["pieces"] == {"photo-02": "cuisine_1"}
    assert part["confirmees"] == ["photo-02"] and list(part["endroits"]) == ["photo-02"]
    rendu = {**part, "appareils": {"photo-02": app(35.0)}, "endroits": {"photo-02": [1.0, 2.0, 35.0]}}
    nouveau = outil.remettre(verifies, rendu, ["photo-02"])
    assert nouveau["appareils"] == {"photo-01": app(10.0), "photo-02": app(35.0)}
    assert nouveau["endroits"]["photo-01"] == [1.0, 2.0, 10.0] and nouveau["confirmees"] == ["photo-01", "photo-02"]
    assert verifies["appareils"]["photo-02"]["cap"] == 20.0  # l'ancien fichier n'est pas modifié en place
