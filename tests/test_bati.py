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
