"""La nouvelle gamme de cuisine (3/12/2026) : style lu sur les photos et géométrie des éléments (sans Blender)."""
import importlib
import sys
import types
from pathlib import Path

from moteur import lecture_photos as lp
from moteur import style_cuisine as sc

BOITES = []


def _cuisine():
    """moteur/blender/cuisine.py avec un faux sur_mesure qui note les boîtes au lieu de les créer dans Blender."""
    faux = types.ModuleType("sur_mesure")
    faux.boite = lambda nom, centre, taille, mat, racine, collection, biseau=0.002: BOITES.append((nom, centre, taille, mat))
    faux.materiau = lambda nom, rgb, rugosite=0.5, metal=0.0: (nom, tuple(rgb))
    sys.modules["sur_mesure"] = faux
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "moteur" / "blender"))
    try:
        sys.modules.pop("cuisine", None)
        return importlib.import_module("cuisine")
    finally:
        sys.path.pop(0)
        sys.modules.pop("sur_mesure", None)


def _boites(fonction, m):
    BOITES.clear()
    fonction(m, None, None)
    return list(BOITES)


def test_style_lu_dans_les_notes():
    assert lp.cuisine_depuis_notes("cadre boutons plan=bois clair") == {"facade": "cadre", "poignees": "boutons", "plan": "bois clair"}
    f = lp.fiche_depuis_notes("1 meuble_cuisine_bas blanc", cuisine="laquee aucune")
    assert f["cuisine"] == {"facade": "laquee", "poignees": "aucune"}
    assert lp.controler(f, {1}) == []
    f["cuisine"] = {"facade": "baroque"}
    assert any("cuisine" in d for d in lp.controler(f, {1}))


def test_style_donne_a_la_cuisine_de_la_piece_et_de_l_espace_ouvert():
    lecture = {"photos": {"p1": {"cuisine": {"facade": "cadre", "plan": "noir"}}, "p2": {"cuisine": {"facade": "cadre"}},
                          "p3": {"cuisine": {"facade": "lisse"}}}}
    fiche = {"cameras": {"p1": {"piece": "cuisine"}, "p2": {"piece": "cuisine"}, "p3": {"piece": "cuisine"}}}
    logement = {"meubles": [{"categorie": "meuble_cuisine_bas", "piece": "cuisine"},
                            {"categorie": "colonne_cuisine", "piece": "entree"},
                            {"categorie": "canape", "piece": "cuisine"}]}
    assert sc.appliquer(logement, lecture, fiche, {"entree": {"entree", "cuisine"}}) == 2
    assert logement["meubles"][0]["cuisine"] == {"facade": "cadre", "plan": "noir"}  # 2 photos « cadre » contre 1
    assert logement["meubles"][1]["cuisine"]["facade"] == "cadre"
    assert "cuisine" not in logement["meubles"][2]


def test_meuble_bas_plinthe_en_retrait_et_plan_qui_deborde():
    c = _cuisine()
    m = {"id": "b", "dimensions": [1.8, 0.6, 0.9], "couleur": [200, 190, 170], "description": "tiroirs",
         "cuisine": {"facade": "cadre", "poignees": "boutons", "plan": "bois clair"}}
    bs = {nom: (centre, taille, mat) for nom, centre, taille, mat in _boites(c.cuisine_basse, m)}
    (_, y, z), (lx, ly, lz), _ = bs["Socle_b"]
    assert y - ly / 2 > -0.3 + 0.05  # la plinthe est en retrait de plus de 5 cm sous les portes
    (_, y, z), (lx, ly, lz), mat = bs["Plan_b"]
    assert y - ly / 2 < -0.3 - 0.03 and abs(z + lz - 0.9) < 0.002 and mat[1] == (205, 170, 125)
    assert any(n.startswith("Tiroir_b") for n in bs) and any("_bouton" in n for n in bs) and any("_cadre" in n for n in bs)
    # tout tient dans la largeur et la hauteur du meuble ; rien ne dépasse derrière
    for nom, ((x, y, z), (lx, ly, lz), _) in bs.items():
        assert abs(x) + lx / 2 <= 0.9 + 0.003 and z >= 0 and z + lz <= 0.9 + 0.002 and y + ly / 2 <= 0.3 + 1e-6, nom


def test_portes_sans_chevauchement_et_style_courant():
    c = _cuisine()
    m = {"id": "h", "dimensions": [2.4, 0.35, 0.7], "couleur": None}
    portes = [(centre, taille) for nom, centre, taille, _ in _boites(c.cuisine_haute, m) if nom.startswith("Porte_h") and "_poignee" not in nom]
    assert len(portes) == 4
    bords = sorted((x - lx / 2, x + lx / 2) for (x, _, _), (lx, _, _) in portes)
    assert all(b[1] < a[0] for b, a in zip(bords, bords[1:]))  # un jour entre deux portes
    assert any("_poignee" in nom for nom, *_ in BOITES)  # barres par défaut
