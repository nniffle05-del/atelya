"""Les mots de la lecture (matière, style) choisissent parmi les modèles du catalogue (2/12/2026)."""
from moteur import meubles_ressemblants as mr


def test_mots_anglais():
    assert mr.mots_anglais(["fauteuil marron, cuir, club"]) == [("leather",), ("club",)]
    assert mr.mots_anglais(["tête de lit capitonnée"]) == [("tufted", "chesterfield", "button")]
    assert mr.mots_anglais(["linge blanc"]) == []  # « lin » : le mot exact seulement
    assert mr.mots_anglais(["rideaux de lin"]) == [("linen",)]
    assert mr.mots_anglais(["chaise rouge, médaillon"]) == []


def test_avec_les_mots():
    modeles = [{"name": "Tufted Velvet Sofa"}, {"name": "Leather Club Chair"}, {"name": "Modern Sofa"}]
    assert [m["name"] for m in mr.avec_les_mots(modeles, [("leather",)])] == ["Leather Club Chair"]
    assert mr.avec_les_mots(modeles, [("rattan",)]) is modeles  # aucun modèle ne porte le mot : rien ne change
    assert [m["name"] for m in mr.avec_les_mots(modeles, [("tufted",), ("rattan",)])] == ["Tufted Velvet Sofa"]
