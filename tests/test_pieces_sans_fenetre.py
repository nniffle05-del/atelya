"""De jour, le plafonnier des pièces sans fenêtre est allumé dans la maquette Blender (3/12/2026)."""
import json
from pathlib import Path

from moteur import habillage
from moteur.logement import Logement


def _logement():
    murs = [{"id": "m1", "debut": [0, 0], "fin": [4, 0], "epaisseur": 0.2, "statut": "mesure", "source": "essai"},
            {"id": "m2", "debut": [4, 0], "fin": [4, 3], "epaisseur": 0.2, "statut": "mesure", "source": "essai"},
            {"id": "m3", "debut": [4, 3], "fin": [0, 3], "epaisseur": 0.2, "statut": "mesure", "source": "essai"},
            {"id": "m4", "debut": [0, 3], "fin": [0, 0], "epaisseur": 0.2, "statut": "mesure", "source": "essai"},
            {"id": "m5", "debut": [2, 0], "fin": [2, 3], "epaisseur": 0.1, "statut": "mesure", "source": "essai"}]
    pieces = [{"id": "sejour_1", "nom": "Séjour", "contour": [[0, 0], [2, 0], [2, 3], [0, 3]], "statut": "mesure", "source": "essai"},
              {"id": "salle_d_eau_1", "nom": "Salle d'eau", "contour": [[2, 0], [4, 0], [4, 3], [2, 3]], "statut": "mesure", "source": "essai"}]
    ouvertures = [{"id": "o1", "type": "fenetre", "mur": "m4", "position": 1.0, "largeur": 1.0, "hauteur": 1.4, "allege": 0.9,
                   "statut": "mesure", "source": "essai"}]
    return {"schema": "logement/0.1", "projet_id": "essai", "unites": "m", "hauteur_sous_plafond": 2.5, "murs": murs,
            "pieces": pieces, "ouvertures": ouvertures}


def test_piece_sans_fenetre_reperee_et_son_plafonnier_marque():
    l = Logement.model_validate(_logement())
    assert habillage.pieces_sans_fenetre(l) == ["salle_d_eau_1"]
    plafonniers = {x["piece"]: x for x in habillage.lumieres(l) if x["type"] == "plafonnier"}
    assert plafonniers["salle_d_eau_1"]["sans_fenetre"] and not plafonniers["sejour_1"]["sans_fenetre"]
