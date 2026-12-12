"""Les sols dits par la lecture, là où l'œil n'a pas pu les mesurer (moteur/sols_dits.py, 7/12/2026)."""
from moteur import lecture_photos as lp
from moteur import motif_photo as mp
from moteur import sols_dits as sd


def _carre(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def _logement():
    chene = {"matiere": "parquet_sur_mesure", "parquet": {"pose": "lames", "largeur": 0.12, "longueur": 1.2}, "teinte": [1.0, 0.8, 0.6],
             "statut": "estime", "confiance": 0.8, "source": "brique photos (3 photos pour la couleur)"}
    hongrie = {"matiere": "point_de_hongrie", "statut": "estime", "confiance": 0.7, "source": "brique photos (1 photos pour la couleur)"}
    pierre = {"matiere": "pierre_beige", "teinte": [0.8, 0.9, 1.2], "statut": "estime", "confiance": 0.6, "source": "brique photos (1 photos)"}
    choisi = {"matiere": "tomettes", "statut": "mesure", "confiance": 1.0, "source": "ecran_de_verification"}
    return {"pieces": [{"id": "sejour_1", "contour": _carre(0, 0, 5, 4), "sol": chene},
                       {"id": "chambre_1", "contour": _carre(5, 0, 8, 3), "sol": hongrie},
                       {"id": "entree_1", "contour": _carre(0, 4, 2, 6)},
                       {"id": "placard_1", "contour": _carre(2, 4, 3, 5), "sol": None},
                       {"id": "salle_d_eau_1", "contour": _carre(3, 4, 5, 6)},
                       {"id": "cuisine_1", "contour": _carre(5, 3, 8, 6), "sol": pierre},
                       {"id": "wc_1", "contour": _carre(8, 0, 9, 1)},
                       {"id": "bureau_1", "contour": _carre(8, 1, 10, 3), "sol": choisi}]}


def test_la_lecture_dit_la_forme_des_carreaux():
    fiche = lp.fiche_depuis_notes("", "carreaux", sol_couleur=[215, 212, 208], sol_carreaux="hexagones 20")
    assert fiche["sol"]["carreaux"] == {"pose": "hexagones", "taille_m": 0.2}
    assert lp.controler(fiche, set()) == []
    assert lp.carreaux_depuis_notes("carres 16 nuances") == {"pose": "carres", "taille_m": 0.16, "nuances": True}
    faux = lp.fiche_depuis_notes("", "carreaux", sol_carreaux="losanges 500")
    assert any("pose de carreaux" in d for d in lp.controler(faux, set()))
    pas_carrele = lp.fiche_depuis_notes("", "lames", sol_carreaux="carres 30")
    assert any("pas carrelé" in d for d in lp.controler(pas_carrele, set()))


def test_les_joints_le_fini_et_les_tons_d_un_carrelage_dit():
    from moteur import motif_photo

    simple = sd.fiche_du_carrelage({"pose": "carres", "taille_m": 0.16, "nuances": True}, [152, 116, 100])
    assert simple["joint_m"] == sd.JOINT_M and "rugosite" not in simple and len(simple["palettes"]["1"]) == len(sd.NUANCES)
    tomettes = sd.fiche_du_carrelage({"pose": "carres", "taille_m": 0.2, "nuances": True, "nuances_fortes": True, "fini": "mat",
                                      "joint_mm": 8.0, "joint": "clair"}, [152, 116, 100])
    assert tomettes["pas"][0][0] == 0.2 and tomettes["joint_m"] == 0.008 and tomettes["rugosite"] == motif_photo.FINIS["mat"]
    assert len(tomettes["palettes"]["1"]) == len(sd.NUANCES_FORTES) and min(tomettes["joint"]) > 152  # un joint plus clair que le carreau
    clartes = [sum(c) for c, _ in tomettes["palettes"]["1"]]
    assert max(clartes) / min(clartes) > 1.5  # du très clair au très foncé
    # le fini entre dans le nom de la matière seulement quand il est dit : les carrelages déjà posés gardent le leur
    assert motif_photo.cle(tomettes) != motif_photo.cle({**tomettes, "rugosite": 0.15})
    sans = {k: v for k, v in tomettes.items() if k != "rugosite"}
    assert motif_photo.cle(sans) != motif_photo.cle(tomettes)
    # le dessin : un carreau mat a une brillance plus forte (plus rugueux) qu'un carreau satiné
    assert motif_photo.dessiner(tomettes)["brillance"].mean() > motif_photo.dessiner(sans)["brillance"].mean()


def test_les_sols_dits_par_piece():
    releve = {"cameras": {"photo-01": {"piece": "salle_d_eau_1"}, "photo-02": {"piece": "salle_d_eau_1"}, "photo-03": {"piece": "entree_1"}}}
    lecture = {"photos": {"photo-01": {"sol": {"famille": "carreaux", "couleur": [210, 210, 210], "carreaux": {"pose": "hexagones", "taille_m": 0.2}}},
                          "photo-02": {"sol": {"famille": "carreaux", "couleur": [220, 214, 206]}},
                          "photo-03": {"sol": {"famille": "lames"}}}}
    dits = sd.sols_dits(lecture, releve, _logement())
    assert dits["salle_d_eau_1"] == {"famille": "carreaux", "photos": 2, "couleur": [215, 212, 208], "carreaux": {"pose": "hexagones", "taille_m": 0.2}}
    assert dits["entree_1"]["famille"] == "lames" and dits["entree_1"]["couleur"] is None


def test_chaque_piece_sans_sol_recoit_le_sol_dit():
    lg = _logement()
    dits = {"entree_1": {"famille": "lames", "couleur": None, "carreaux": None, "photos": 1},
            "salle_d_eau_1": {"famille": "carreaux", "couleur": [215, 212, 208], "carreaux": {"pose": "hexagones", "taille_m": 0.2}, "photos": 1},
            "cuisine_1": {"famille": "carreaux", "couleur": [186, 138, 112], "carreaux": {"pose": "carres", "taille_m": 0.16, "nuances": True}, "photos": 1}}
    journal = []
    assert sd.completer_les_sols(lg, dits, journal.append) == 4 and len(journal) == 4
    p = {q["id"]: q for q in lg["pieces"]}
    # l'entrée, lue « lames » : le parquet à lames du séjour, pas le point de Hongrie de la chambre
    assert p["entree_1"]["sol"]["parquet"] == p["sejour_1"]["sol"]["parquet"] and p["entree_1"]["sol"]["statut"] == "ajoute"
    assert p["entree_1"]["sol"]["source"].startswith("même sol que sejour_1")
    # le placard, sans photo : le sol le plus répandu des pièces sèches
    assert p["placard_1"]["sol"]["matiere"] == "parquet_sur_mesure" and "sans photo" in p["placard_1"]["sol"]["source"]
    # la salle d'eau trop peu vue : des hexagones de 20 cm de la couleur lue
    motif = p["salle_d_eau_1"]["sol"]["motif"]
    assert p["salle_d_eau_1"]["sol"]["matiere"] == "carrelage_photo" and motif["famille"] == "hexagones"
    assert motif["palettes"]["1"] == [[[215, 212, 208], 1.0]] and abs(motif["pas"][0][0] - 0.2) < 1e-6
    # la cuisine : la pierre du catalogue choisie par ressemblance cède devant la forme dite (tomettes carrées nuancées)
    cuisine = p["cuisine_1"]["sol"]
    assert cuisine["matiere"] == "carrelage_photo" and len(cuisine["motif"]["palettes"]["1"]) == 3 and "pierre_beige" in cuisine["source"]
    # une pièce d'eau sans photo garde la règle par défaut ; un sol choisi par quelqu'un n'est pas touché
    assert p["wc_1"].get("sol") is None and p["bureau_1"]["sol"]["matiere"] == "tomettes"
    assert sd.completer_les_sols(lg, dits) == 0  # rejoué : rien ne change
    assert mp.dessiner(motif)["taille_m"] > 0 and mp.dessiner(cuisine["motif"])["taille_m"] > 0  # les deux carrelages se dessinent


def test_un_motif_mesure_que_la_lecture_contredit_est_redessine():
    """Salle d'eau d'app-001 (7/12/2026) : de petits carreaux carrés, clairs et gris mêlés, mesurés « rectangles d'une seule
    couleur ». La lecture dit la forme : elle l'emporte, le sens mesuré de la pose reste."""
    mesure = {"matiere": "carrelage_photo", "statut": "estime", "confiance": 0.5, "sens": 90.0,
              "source": "brique photos (motif « rectangles » recopié de photo-12, 33.3 répétitions vues)",
              "motif": {"famille": "rectangles", "rapport": 1.475, "pas": [[0.0, 0.0795], [-0.1173, 0.0]], "joint_m": 0.003,
                        "palettes": {"1": [[[163, 153, 143], 1.0]]}, "joint": [150, 140, 129]}}
    contour = [[0, 0], [2, 0], [2, 2], [0, 2]]
    lg = {"pieces": [{"id": "salle_d_eau_1", "contour": contour, "sol": {**mesure, "motif": dict(mesure["motif"])}},
                     {"id": "cuisine_1", "contour": contour, "sol": {**mesure, "motif": {**mesure["motif"], "famille": "carres"}}}]}
    dits = {"salle_d_eau_1": {"famille": "carreaux", "couleur": [158, 148, 137], "photos": 1,
                              "carreaux": {"pose": "carres", "taille_m": 0.12, "nuances": True}},
            "cuisine_1": {"famille": "carreaux", "couleur": [158, 148, 137], "photos": 1, "carreaux": {"pose": "carres", "taille_m": 0.3}}}
    assert sd.contredit(lg["pieces"][0]["sol"], dits["salle_d_eau_1"]["carreaux"])
    assert not sd.contredit(lg["pieces"][1]["sol"], dits["cuisine_1"]["carreaux"])  # même forme, pas de nuances dites
    assert sd.contredit(lg["pieces"][1]["sol"], {"pose": "carres", "nuances": True})  # une seule couleur mesurée, nuances lues
    assert not sd.contredit(None, {"pose": "carres"}) and not sd.contredit({"matiere": "tomettes"}, {"pose": "carres"})
    journal = []
    assert sd.completer_les_sols(lg, dits, journal.append) == 1
    sdb, cuisine = (p["sol"] for p in lg["pieces"])
    assert sdb["motif"]["famille"] == "carres" and abs(sdb["motif"]["pas"][0][0] - 0.12) < 1e-6 and len(sdb["motif"]["palettes"]["1"]) == 3
    assert sdb["sens"] == 90.0 and "motif mesuré « rectangles »" in sdb["source"] and sdb["statut"] == "ajoute"
    assert cuisine["source"].startswith("brique photos") and cuisine["motif"]["famille"] == "carres"  # la mesure d'accord reste
    assert sd.completer_les_sols(lg, dits) == 0  # rejoué : rien ne change
