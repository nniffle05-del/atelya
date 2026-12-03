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


def test_four_rattache_a_sa_colonne_et_enfonce():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "moteur" / "blender"))
    try:
        import niches
    finally:
        sys.path.pop(0)
    # app-002 : colonne face -90°, four 2 cm devant sa façade (equipements.encastrer)
    colonne = {"id": "c", "categorie": "colonne_cuisine", "position": [3.366, 8.369], "face": -90.0, "dimensions": [0.6, 0.6, 2.2]}
    four = {"id": "f", "categorie": "four", "position": [3.366, 8.034], "face": -90.0, "dimensions": [0.6, 0.03, 0.6], "altitude": 0.813}
    loin = {"id": "g", "categorie": "four", "position": [5.0, 5.0], "face": -90.0, "dimensions": [0.6, 0.03, 0.6], "altitude": 0.8}
    assert niches.rattacher([colonne, four, loin]) == 1
    assert colonne["niches"] == [{"x": 0.0, "l": 0.562, "z0": 0.813, "z1": 1.413}]
    # face du four ramenée 2,5 cm derrière la face des portes (0,3 + 0,02 - 0,025 = 0,295 devant le milieu de la colonne)
    assert abs((0.335 + 0.015 - four["enfonce"]) - 0.295) < 1e-3
    assert "enfonce" not in loin
    assert niches.bandes(0.12, 2.2, [(0.813, 1.413)]) == [(0.12, 0.813), (1.413, 2.2)]


def test_colonne_creusee_portes_autour_de_la_niche():
    c = _cuisine()
    m = {"id": "c", "dimensions": [0.6, 0.6, 2.2], "couleur": [221, 183, 145], "description": "(sans four)",
         "niches": [{"x": 0.0, "l": 0.6, "z0": 0.813, "z1": 1.413}, {"x": 0.0, "l": 0.6, "z0": 1.443, "z1": 1.823}]}
    bs = _boites(c.colonnes, m)
    noms = [b[0] for b in bs]
    assert "Bloc_c" in noms and sum(n.startswith("Niche_c") for n in noms) == 2
    for nom, (x, y, z), (lx, ly, lz), _ in bs:
        if nom.startswith("Porte_c") and "_" not in nom[len("Porte_c0_c_"):]:
            assert z + lz <= 0.813 + 1e-6 or z >= 1.413 - 1e-6  # aucune porte devant le four
    niche = next(b for b in bs if b[0].startswith("Niche_c"))
    assert niche[1][1] - niche[2][1] / 2 > -0.3 + 0.04  # le fond de la niche est en retrait
    m["niches"] = [{"x": 0.0, "l": 0.562, "z0": 0.813, "z1": 1.413}]
    bs = _boites(c.colonnes, m)
    cotes = [b for b in bs if b[0].startswith(("Bloc_c", "Caisson_c")) and b[1][2] <= 0.9 <= b[1][2] + b[2][2]]
    assert len(cotes) == 2 and all(abs(b[2][1] - 0.6) < 1e-6 for b in cotes)  # deux côtés pleins le long de la niche


def test_matiere_prelevee_loin_des_joints_et_repetable():
    import numpy as np

    from moteur import matiere_photo as mph

    rng = np.random.default_rng(0)
    img = np.full((300, 400, 3), 150, np.uint8)
    img[:, :, 0] = 180
    img = np.clip(img.astype(int) + rng.integers(-6, 6, img.shape), 0, 255).astype(np.uint8)  # un grain doux
    img[:, 195:200] = 30  # un joint sombre entre deux portes
    img[100:110, 60:140] = 200  # une poignée claire
    x, y, cote = mph.meilleur_carre(img, [0, 0, 400, 300])
    assert not (x <= 197 <= x + cote) and not (y < 110 and y + cote > 100 and x < 140 and x + cote > 60)
    e = mph.echantillon(img, [0, 0, 400, 300], None, 0.004)
    assert e and e["image"].startswith("data:image/jpeg") and abs(e["taille_m"][0] - cote * 0.004) < 1e-3
    a = np.arange(64, dtype=float)[None, :, None].repeat(64, 0).repeat(3, 2)
    s = mph.sans_couture(a)
    assert abs(s[:, 0] - s[:, -1]).max() < abs(a[:, 0] - a[:, -1]).max() / 2  # bords qui se raccordent
