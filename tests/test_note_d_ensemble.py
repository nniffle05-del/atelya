"""La note d'ensemble (moteur/note_d_ensemble.py) : la carte du fond, les paires, le bloc des cuisines, le bilan."""
import numpy as np

from moteur import note_d_ensemble as ne

PIECE = {"hauteur_sous_plafond": 2.5,
         "murs": [{"id": "M1", "debut": [0, 0], "fin": [4, 0]}, {"id": "M2", "debut": [4, 0], "fin": [4, 4]},
                  {"id": "M3", "debut": [4, 4], "fin": [0, 4]}, {"id": "M4", "debut": [0, 4], "fin": [0, 0]}],
         "ouvertures": [{"id": "O1", "type": "fenetre", "mur": "M2", "position": 1.5, "largeur": 1.0, "hauteur": 1.2, "allege": 0.9}],
         "meubles": [{"id": "c1", "categorie": "canape", "position": [3.4, 0.8], "face": 180.0, "dimensions": [1.6, 0.8, 0.8]}]}
CAM = [0.5, 2.0, 1.4, 0.0, 0.0, 400.0, 400.0, 300.0]  # au milieu du mur ouest, tourné vers l'est


def test_la_carte_du_fond_voit_le_sol_le_plafond_le_mur_et_la_fenetre():
    carte = ne.carte_du_fond(PIECE, CAM, 800, 600, pas=10)
    assert carte[58, 40] == -2  # en bas de l'image : le sol
    assert carte[1, 40] == -3  # en haut : le plafond
    assert carte[30, 40] == -4  # au milieu, droit devant, à 1,4 m de haut : la fenêtre du mur d'en face
    assert carte[30, 20] == 1  # à côté de la fenêtre : le mur M2 (indice 1)


def test_un_objet_lu_trouve_son_meuble_et_un_objet_absent_vaut_zero():
    maquette = ne.objets_de_la_maquette(PIECE, CAM, 800, 600)
    canape = next(m for m in maquette if m["id"] == "c1")
    lus = [{"numero": 1, "sorte": "canape", "boite": canape["boite"]}, {"numero": 2, "sorte": "lit", "boite": [50, 300, 300, 550]}]
    photo = np.full((600, 800, 3), 200, np.uint8)
    j = ne.juger_une_photo(lus, PIECE, CAM, photo, photo.copy())
    notes = {o["numero"]: o for o in j["objets"]}
    assert notes[1]["paire"] is not None and notes[1]["note"] > 0.9  # même place, même couleur
    assert notes[2]["paire"] is None and notes[2]["note"] == 0.0
    assert not j["en_trop"]
    vide = ne.juger_une_photo(lus[1:], PIECE, CAM, photo, photo.copy())
    assert [o["id"] for o in vide["en_trop"]] == ["c1"]  # le canapé que la photo ne montre pas
    assert ne.bilan([j])["note"] > ne.bilan([vide])["note"]


def test_les_meubles_de_cuisine_sont_juges_en_bloc():
    vus = [{"sorte": "cuisine", "boite": [0, 300, 300, 500]}, {"sorte": "cuisine", "boite": [300, 300, 600, 500]}]
    poses = [{"id": "r1", "sorte": "cuisine", "boite": [0, 300, 450, 500]}, {"id": "r2", "sorte": "cuisine", "boite": [700, 0, 800, 100]}]
    ne.apparier(vus, poses, (600, 800))
    assert [o["paire"] for o in vus] == ["bloc", "bloc"] and vus[0]["recouvrement"] > 0.95 and 0.4 < vus[1]["recouvrement"] < 0.6
    assert poses[0]["paire"] == "bloc" and poses[1]["paire"] is None  # r2 : un meuble de cuisine que la photo ne montre pas


def test_un_volume_longe_par_l_appareil_garde_un_rectangle():
    pts = np.array([(x, 1.4, z) for x in np.linspace(-2.0, 3.5, 12) for z in (0.0, 0.45, 0.9)])  # un linéaire le long du regard
    boite = ne.rectangle_vu(pts, CAM, 800, 600)
    assert boite is not None and boite[2] - boite[0] > 50


def test_la_couleur_et_le_fond():
    assert ne.note_de_couleur([200, 200, 200], [200, 200, 200]) == 1.0
    assert ne.note_de_couleur([200, 60, 60], [60, 60, 200]) == 0.0
    photo = np.full((600, 800, 3), 180, np.uint8)
    pareil = ne.juger_le_fond(photo, photo.copy(), ne.carte_du_fond(PIECE, CAM, 800, 600), [])
    rouge = photo.copy()
    rouge[:] = (200, 80, 80)
    autre = ne.juger_le_fond(photo, rouge, ne.carte_du_fond(PIECE, CAM, 800, 600), [])
    assert {d["sorte"] for d in pareil} == {"sol", "murs"} and all(d["note"] > 0.99 for d in pareil)
    assert all(d["note"] < 0.3 for d in autre)


def test_un_objet_decale_est_present_mais_mal_place():
    vus = [{"sorte": "miroir", "boite": [300, 100, 500, 250]}]
    poses = [{"id": "m1", "sorte": "miroir", "boite": [470, 100, 670, 250]}, {"id": "m2", "sorte": "miroir", "boite": [50, 500, 90, 540]}]
    ne.apparier(vus, poses, (600, 800))
    assert vus[0]["paire"] == 0 and vus[0].get("decale") and vus[0]["recouvrement"] < ne.PRESENT
    assert poses[1]["paire"] is None  # trop loin, trop petit : toujours en trop


def test_un_objet_confirme_par_une_autre_photo_n_est_pas_en_trop():
    a = {"en_trop": [{"id": "c1", "poids": 0.2}, {"id": "x", "poids": 0.1}], "confirmes": []}
    b = {"en_trop": [{"id": "x", "poids": 0.3}], "confirmes": ["c1"]}
    ne.en_trop_du_logement([a, b])
    assert a["en_trop"] == [] and [o["id"] for o in b["en_trop"]] == ["x"]  # c1 confirmé ; x compté une fois, là où il est le plus gros
