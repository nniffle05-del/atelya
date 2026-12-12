"""La lecture des photos par Claude (essai du 16/11/2026) : le format de la fiche et ce qu'Atelya en garde."""
from moteur import lecture_photos as lp

LISTE = [{"numero": 1, "detecteur": "table", "phrase": "a table", "note": 0.6, "boite": [100, 300, 500, 600]},
         {"numero": 2, "detecteur": "rangement", "phrase": "a wardrobe", "note": 0.4, "boite": [600, 100, 900, 700]},
         {"numero": 3, "detecteur": "rangement", "phrase": "a cabinet", "note": 0.3, "boite": [650, 400, 880, 690]},
         {"numero": 4, "detecteur": "miroir", "phrase": "a mirror", "note": 0.5, "boite": [20, 50, 90, 200]},
         {"numero": 5, "detecteur": "luminaire", "phrase": "a pendant lamp", "note": 0.7, "boite": [300, 0, 400, 90]}]


def test_notes_courtes_vers_la_fiche():
    f = lp.fiche_depuis_notes("1 table ronde, bois clair ; 2 placard armoire blanche ; 3 = 2 ; 4 faux reflet ; 5 suspension",
                              "lames + carreaux", "radiateur 0,600,215,790 ; canape 10,20,30,40 gris")
    assert f["objets"]["1"] == {"sorte": "table", "note": "ronde, bois clair", "couleur": "bois clair", "forme": "ronde"}
    assert f["objets"]["2"]["sorte"] == "placard" and f["objets"]["2"]["couleur"] == "blanche"
    assert f["objets"]["3"] == {"meme_que": 2} and f["objets"]["4"]["sorte"] == "faux"
    assert f["sol"] == {"famille": "lames", "uniforme": False, "autre_famille": "carreaux"}
    assert f["manquants"] == [{"sorte": "radiateur", "boite": [0, 600, 215, 790]},
                              {"sorte": "canape", "boite": [10, 20, 30, 40], "note": "gris", "couleur": "gris"}]
    assert lp.controler(f, {1, 2, 3, 4, 5}) == []


def test_un_seul_sol_et_pas_de_sol():
    assert lp.fiche_depuis_notes("1 lit", "point_de_hongrie")["sol"] == {"famille": "point_de_hongrie", "uniforme": True}
    assert lp.fiche_depuis_notes("1 lit")["sol"] == {"famille": None, "uniforme": True}


def test_controle_des_defauts():
    f = lp.fiche_depuis_notes("1 tabouret ; 2 placard ; 3 = 9 ; 7 chaise", "moquette", "cheminee 1,2,3,4")
    defauts = lp.controler(f, {1, 2, 3, 4})
    assert any("sorte 'tabouret' inconnue" in d for d in defauts)
    assert any("numéro 7 inconnu" in d for d in defauts)
    assert any("« meme_que » 9 inconnu" in d for d in defauts)
    assert any("numéro 4 oublié" in d for d in defauts)
    assert any("famille 'moquette' inconnue" in d for d in defauts)
    # un « même que » ne renvoie pas à un numéro qui renvoie lui-même ailleurs
    chaine = lp.fiche_depuis_notes("1 lit ; 2 = 1 ; 3 = 2")
    assert any("renvoie lui-même" in d for d in lp.controler(chaine, {1, 2, 3}))


def test_objets_lus_faux_doublons_et_manquants():
    f = lp.fiche_depuis_notes("1 bureau blanc ; 2 placard ; 3 = 2 ; 4 faux", manquants="lit_superpose 730,300,1206,640 bois")
    lus = lp.objets_lus(f, LISTE)
    assert [(o["numero"], o["sorte"]) for o in lus] == [(1, "bureau"), (2, "placard"), (5, "suspension"), (-1, "lit_superpose")]
    assert lus[0]["couleur_dite"] == "blanc" and lus[0]["boite"] == [100, 300, 500, 600]
    assert lus[3]["approche"] is True and lus[3]["boite"] == [730.0, 300.0, 1206.0, 640.0]
    # le numéro 5, que la lecture n'a pas rempli, garde ce que le détecteur croit
    assert lus[2]["sorte"] == "suspension"
    assert len(lp.objets_lus(f, LISTE, manquants=False)) == 3


def test_sans_lecture_la_sorte_du_detecteur():
    sortes = [o["sorte"] for o in lp.objets_du_detecteur(LISTE)]
    assert sortes == ["table", "placard", "rangement", "miroir", "suspension"]  # la phrase précise d'abord, sinon la sorte du banc


def test_la_consigne_nomme_toutes_les_sortes():
    texte = lp.consigne()
    assert all(s in texte for s in lp.SORTES) and all(f in texte for f in lp.FAMILLES_DE_SOL) and lp.SCHEMA in texte



# ---------------------------------------------------------------- la fenêtre lue par son cadre (7/12/2026)
def _fenetre(numero, boite, sorte="fenetre"):
    return {"numero": numero, "boite": boite, "note": 0.5, "sorte": sorte}


def test_une_fenetre_prend_le_rectangle_de_son_cadre():
    from moteur.lecture_photos import fenetres_par_leur_cadre

    objets = [_fenetre(4, [938.0, 242.0, 1025.0, 550.0], "porte_fenetre"), {"numero": 5, "boite": [100, 100, 300, 300], "sorte": "canape"}]
    cadre = [{"baie": "O7", "cadre": [[932, 208], [1160, 230], [1160, 584], [932, 560]]}]
    sortie = fenetres_par_leur_cadre(objets, cadre, 1206, 795)
    assert [o["numero"] for o in sortie] == [4, 5]
    assert sortie[0]["boite"] == [932.0, 208.0, 1160.0, 584.0] and sortie[0]["boite_avant_cadre"] == [938.0, 242.0, 1025.0, 550.0]
    assert sortie[0]["par_le_cadre"] == "O7"
    assert objets[0]["boite"] == [938.0, 242.0, 1025.0, 550.0]  # la liste reçue n'est pas modifiée
    assert sortie[1]["boite"] == [100, 100, 300, 300]


def test_les_morceaux_d_une_meme_fenetre_n_en_font_qu_une():
    from moteur.lecture_photos import fenetres_par_leur_cadre

    objets = [_fenetre(6, [221.0, 92.0, 265.0, 339.0]), _fenetre(7, [293.0, 97.0, 334.0, 340.0]), _fenetre(8, [698.0, 82.0, 732.0, 336.0])]
    cadre = [{"baie": "O6", "cadre": [[203, 79], [352, 81], [352, 351], [203, 349]]}]
    sortie = fenetres_par_leur_cadre(objets, cadre)
    assert [o["numero"] for o in sortie] == [6, 8]  # le second vantail est retiré, l'autre fenêtre reste telle quelle
    assert sortie[0]["boite"] == [203.0, 79.0, 352.0, 351.0] and "par_le_cadre" not in sortie[1]


def test_un_cadre_qui_sort_de_l_image_est_borne_et_rien_n_est_ajoute():
    from moteur.lecture_photos import fenetres_par_leur_cadre

    cadre = [{"baie": "O11", "cadre": [[755, 125], [975, -19], [975, 447], [755, 415]]}]
    assert fenetres_par_leur_cadre([], cadre, 1206, 804) == []  # pas de fenêtre lue : aucune n'est ajoutée
    sortie = fenetres_par_leur_cadre([_fenetre(-1, [755.0, 45.0, 1206.0, 432.0])], cadre, 1206, 804)
    assert sortie[0]["boite"] == [755.0, 0.0, 975.0, 447.0]
    loin = fenetres_par_leur_cadre([_fenetre(3, [241.0, 150.0, 294.0, 564.0])], [{"baie": "O13", "cadre": [[285, 222], [455, 225], [455, 500], [285, 532]]}])
    assert loin[0]["boite"] == [241.0, 150.0, 294.0, 564.0]  # un battant ouvert à côté du cadre n'est pas la fenêtre
    assert fenetres_par_leur_cadre([_fenetre(3, [10, 10, 50, 50])], [{"baie": "O1"}]) == [_fenetre(3, [10, 10, 50, 50])]  # sans cadre : rien


def test_les_carreaux_d_un_sol_dits_avec_leurs_joints():
    from moteur.lecture_photos import carreaux_depuis_notes, defauts_des_joints_et_du_fini

    c = carreaux_depuis_notes("carres 20 nuances fortes mat joint:8 joint:clair")
    assert c == {"pose": "carres", "taille_m": 0.2, "nuances": True, "nuances_fortes": True, "fini": "mat", "joint_mm": 8.0, "joint": "clair"}
    assert defauts_des_joints_et_du_fini(c) == [] and carreaux_depuis_notes("hexagones 20") == {"pose": "hexagones", "taille_m": 0.2}
    assert defauts_des_joints_et_du_fini({"joint_mm": 80}) != [] and defauts_des_joints_et_du_fini({"joint": "rose"}) != []
    assert defauts_des_joints_et_du_fini({"fini": "verni"}) != []
