"""La couleur de chaque sol réglée d'après le film (2/12/2026)."""
from moteur import calibrage_sols as cs


def _vue(piece, photo, film):
    return {"piece": piece, "photo": {"sol_contre_mur": {"rvb": photo}}, "film": {"sol_contre_mur": {"rvb": film}}}


def test_facteurs_atténués_et_bornés():
    f = cs.facteurs({"p1": _vue("sejour_1", [0.6, 0.5, 0.45], [0.3, 0.17, 0.08]), "p2": _vue("chambre_1", [0.3, 0.3, 0.3], [0.3, 0.3, 0.3])})
    assert f["chambre_1"]["facteur"] == [1.0, 1.0, 1.0]
    r, v, b = f["sejour_1"]["facteur"]
    assert 1.0 < r < v <= b <= cs.BORNES[1]


def test_appliquer_et_cumuler():
    lg = {"pieces": [{"id": "sejour_1", "sol": {"teinte": [1.0, 1.0, 1.0]}, "zones_sol": [{"sol": {"matiere": "parquet"}}]}, {"id": "wc_1", "sol": None}]}
    n = cs.appliquer(lg, {"sejour_1": {"facteur": [1.2, 1.5, 1.8], "vues": 3}})
    assert n == 2 and lg["pieces"][0]["sol"]["teinte"] == [1.2, 1.5, 1.8]
    assert lg["pieces"][0]["zones_sol"][0]["sol"]["teinte"] == [1.2, 1.5, 1.8]
    c = cs.cumuler({"sejour_1": {"facteur": [1.5, 1.5, 1.5], "vues": 2}}, {"sejour_1": {"facteur": [1.5, 0.5, 1.0], "vues": 2}})
    assert c["sejour_1"]["facteur"] == [cs.BORNES[1], 0.75, 1.5]
