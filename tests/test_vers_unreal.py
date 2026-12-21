"""L'atelier des meubles vers Unreal (21/12/2026) : ce qui a été posé à la main entre dans le logement."""
import copy

from moteur.logement import Logement
from outils.atelier import vers_unreal as v

BASE = {"schema": "logement/0.1", "projet_id": "essai", "unites": "m", "hauteur_sous_plafond": 2.5,
        "murs": [{"id": f"M{i}", "debut": a, "fin": b, "epaisseur": 0.2, "statut": "estime", "source": "essai"}
                 for i, (a, b) in enumerate((([0, 0], [4, 0]), ([4, 0], [4, 3]), ([4, 3], [0, 3]), ([0, 3], [0, 0])), 1)],
        "pieces": [{"id": "p", "nom": "Pièce", "contour": [[0.1, 0.1], [3.9, 0.1], [3.9, 2.9], [0.1, 2.9]], "statut": "estime", "source": "essai"}]}
CLOISON = {"extremites": [[2.0, 2.895], [2.0, 1.5]], "epaisseur": 0.07, "hauteur": 2.5}


def test_la_cloison_devient_un_mur_raccorde_a_son_voisin():
    avant = copy.deepcopy(BASE)
    d = v.logement_meuble(BASE, [CLOISON], [{"meuble": "Canapé 1"}], [])
    assert BASE == avant  # le logement de départ n'est pas touché
    m = d["murs"][-1]
    assert m["statut"] == "ajoute" and "hauteur" not in m
    assert m["debut"] == [2.0, 3.0]  # le bout qui touche le mur rejoint son axe
    assert m["fin"] == [2.0, 1.5]  # le bout libre ne bouge pas
    assert Logement(**d).atelier["meubles"] == [{"meuble": "Canapé 1"}]


def test_une_cloison_basse_garde_sa_hauteur():
    assert v.logement_meuble(BASE, [{**CLOISON, "hauteur": 1.1}], [], [])["murs"][-1]["hauteur"] == 1.1
