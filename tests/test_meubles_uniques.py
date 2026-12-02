"""Deux tables basses proches qu'aucune photo ne montre ensemble sont la même (2/12/2026, app-005)."""
from moteur import meubles_photos as mp


def _vu(photo, x, y, piece="sejour_1", sorte="table_basse"):
    return {"groupe": "table", "categorie": sorte, "position": [x, y], "confiance": 0.8, "largeur_vue": 0.5, "photo": photo, "poids": 1.0,
            "numero": 1, "distance": 2.0, "piece": piece}


def test_reunies_si_aucune_photo_ne_les_montre_ensemble():
    a = mp._resume([_vu("p1", 5.45, 3.9), _vu("p3", 5.5, 3.85)])
    b = mp._resume([_vu("p2", 6.1, 3.8)])
    r = mp.reunir_les_uniques([a, b])
    assert len(r) == 1 and r[0]["vues"] == 3


def test_gardees_si_une_photo_les_montre_ensemble_ou_trop_loin_ou_autre_piece():
    a = mp._resume([_vu("p1", 5.45, 3.9)])
    assert len(mp.reunir_les_uniques([a, mp._resume([_vu("p1", 6.1, 3.8)])])) == 2  # même photo
    assert len(mp.reunir_les_uniques([a, mp._resume([_vu("p2", 8.0, 3.8)])])) == 2  # trop loin
    assert len(mp.reunir_les_uniques([a, mp._resume([_vu("p2", 6.0, 3.8, piece="chambre_1")])])) == 2  # autre pièce
    chaises = [mp._resume([_vu("p1", 5.0, 3.0, sorte="chaise")]), mp._resume([_vu("p2", 5.3, 3.0, sorte="chaise")])]
    assert len(mp.reunir_les_uniques(chaises)) == 2  # des chaises : souvent plusieurs, côte à côte
