"""(9/12/2026, mission « base ») UNE seule règle dit ce qui est bâti (fixé au logement) et ce qui est meuble mobile
(moteur/bati.py) ; la réparation des collisions retire un meuble mobile avant le bâti."""
from moteur.bati import est_bati
from moteur import collisions


def test_la_regle_unique():
    assert est_bati({"categorie": "evier"}) and est_bati({"categorie": "meuble_cuisine_bas"}) and est_bati({"categorie": "wc"})
    assert not est_bati({"categorie": "canape"}) and not est_bati({"categorie": "luminaire"})
    assert est_bati({"categorie": "etagere_murale", "description": "étagères encastrées dans une niche"})
    assert not est_bati({"categorie": "etagere_murale", "description": "étagère posée"})
    # ce qui est écrit sur l'objet prime
    assert est_bati({"categorie": "canape", "bati": True}) and not est_bati({"categorie": "evier", "bati": False})


def test_le_bati_cede_en_dernier():
    murs = [{"id": f"M{i}", "debut": list(a), "fin": list(b), "epaisseur": 0.2}
            for i, (a, b) in enumerate([((0, -0.1), (4, -0.1)), ((4.1, 0), (4.1, 3)), ((4, 3.1), (0, 3.1)), ((-0.1, 3), (-0.1, 0))])]
    piece = {"id": "cuisine_1", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]}
    # un meuble bas de cuisine et un fauteuil qui occupent exactement la même place, sans place libre autour pour les séparer
    bas = {"id": "bas_1", "categorie": "meuble_cuisine_bas", "piece": "cuisine_1", "position": [2.0, 1.5], "face": 0.0,
             "dimensions": [3.9, 2.9, 0.9], "statut": "estime", "source": "lecture des photos"}
    fauteuil = {"id": "fauteuil_1", "categorie": "fauteuil", "piece": "cuisine_1", "position": [2.0, 1.5], "face": 0.0,
                "dimensions": [3.9, 2.9, 0.9], "statut": "estime", "source": "lecture des photos"}
    logement = {"hauteur_sous_plafond": 2.5, "murs": murs, "ouvertures": [], "pieces": [piece], "meubles": [bas, fauteuil]}
    lg, actions = collisions.reparer(logement)
    ids = [m["id"] for m in lg["meubles"]]
    assert "bas_1" in ids and "fauteuil_1" not in ids


def _chambre(meubles, ouvertures=()):
    """Une chambre de 4 × 3 m, murs de 20 cm (axes à 10 cm derrière les faces)."""
    murs = [{"id": f"M{i}", "debut": list(a), "fin": list(b), "epaisseur": 0.2}
            for i, (a, b) in enumerate([((0, -0.1), (4, -0.1)), ((4.1, 0), (4.1, 3)), ((4, 3.1), (0, 3.1)), ((-0.1, 3), (-0.1, 0))])]
    return {"hauteur_sous_plafond": 2.5, "murs": murs, "ouvertures": list(ouvertures),
            "pieces": [{"id": "chambre_1", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]}], "meubles": list(meubles)}


def _placard(ident, position, face, largeur=1.8, bati=True):
    return {"id": ident, "categorie": "placard", "piece": "chambre_1", "position": list(position), "face": face,
            "dimensions": [largeur, 0.6, 2.5], "statut": "estime", "source": "lecture des photos", **({"bati": True} if bati else {})}


def test_un_placard_bati_est_de_la_base_une_armoire_non():
    """(12/12/2026, NT : les placards bâtis dans la base « à condition que ça soit bien maîtrisé »)"""
    from moteur.bati import est_de_la_base

    assert est_de_la_base(_placard("p", (2.0, 0.3), 90.0))
    assert not est_de_la_base(_placard("armoire", (2.0, 0.3), 90.0, bati=False))
    assert est_de_la_base({"categorie": "cheminee"}) and not est_de_la_base({"categorie": "lavabo"})


def test_un_placard_bati_n_est_garde_que_bien_maitrise():
    """Dos contre un mur, dans une pièce, devant aucune porte ni fenêtre, sans collision : sinon il n'est pas posé."""
    from moteur.bati import defaut_d_un_placard_bati, placards_bien_maitrises

    fenetre = {"id": "O1", "type": "fenetre", "mur": "M2", "position": 1.0, "largeur": 1.2}  # sur le mur du haut (y = 3)
    porte = {"id": "O2", "type": "porte", "mur": "M1", "position": 0.1, "largeur": 0.8}  # sur le mur de droite, près du coin bas
    bon = _placard("bon", (1.0, 0.3), 90.0)  # dos au mur du bas, loin de la porte
    logement = _chambre([bon], [fenetre, porte])
    assert defaut_d_un_placard_bati(bon, logement) is None
    au_milieu = _placard("au_milieu", (2.0, 1.5), 90.0)
    assert "aucun mur" in defaut_d_un_placard_bati(au_milieu, logement)
    devant_la_fenetre = _placard("devant", (2.4, 2.7), -90.0)  # dos au mur du haut, devant la fenêtre (de x = 1,8 à 3,0)
    assert "fenêtre O1" in defaut_d_un_placard_bati(devant_la_fenetre, logement)
    devant_la_porte = _placard("devant_la_porte", (3.1, 0.3), 90.0)  # va jusqu'au coin : la porte du mur voisin s'ouvre sur lui
    assert "porte O2" in defaut_d_un_placard_bati(devant_la_porte, logement)
    dehors = _placard("dehors", (6.0, 0.3), 90.0)
    assert "hors" in defaut_d_un_placard_bati(dehors, logement)
    cheminee = {"id": "cheminee_1", "categorie": "cheminee", "piece": "chambre_1", "position": [0.2, 2.0], "face": 0.0,
                "dimensions": [1.0, 0.4, 1.1], "statut": "estime", "source": "lecture des photos"}  # contre le mur de gauche
    dans_la_cheminee = _placard("dans_la_cheminee", (0.3, 2.0), 0.0)  # dos au mur de gauche, mais dans la cheminée
    logement = _chambre([bon, au_milieu, devant_la_fenetre, dehors, cheminee], [fenetre, porte])
    ecartes = dict(placards_bien_maitrises(logement))
    assert set(ecartes) == {"au_milieu", "devant", "dehors"} and [m["id"] for m in logement["meubles"]] == ["bon", "cheminee_1"]
    logement = _chambre([dans_la_cheminee, cheminee], [fenetre, porte])
    ecartes = dict(placards_bien_maitrises(logement))
    assert "cheminee_1" in ecartes["dans_la_cheminee"] and [m["id"] for m in logement["meubles"]] == ["cheminee_1"]
