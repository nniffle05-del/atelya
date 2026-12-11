"""La vue par les fenêtres dans la maquette Blender (3/12/2026) : toiles du film remises aux couleurs de la photo."""
import numpy as np

from moteur import vue_dehors as vd


def test_toile_affichee_rend_la_couleur_de_la_photo():
    voulu = np.array([[230, 230, 228], [200, 160, 120], [120, 140, 90], [60, 70, 90]], float) / 255.0
    avant = vd.couleur_avant_pellicule(voulu)  # ce qu'Unreal reçoit
    rvba = np.dstack([vd._srgb(avant / vd.FORCE_TOILE).reshape(1, 4, 3), np.full((1, 4), 255, np.uint8)])
    rendu = vd.toile_affichee(rvba)[0, :, :3].astype(int)
    assert np.abs(rendu - np.round(voulu * 255)).max() <= 4
    assert (vd.toile_affichee(rvba)[..., 3] == 255).all()


def test_coordonnees_d_unreal_vers_atelya():
    vue = {"id": "t", "coin": [100.0, -200.0, 50.0], "axe_u": [1.0, 0.0, 0.0], "axe_v": [0.0, 0.0, -1.0], "largeur_cm": 300.0,
           "hauteur_cm": 120.0, "fenetre": {"centre": [10.0, -20.0, 0.0], "normale": [0.0, -1.0, 0.0], "axe": [1.0, 0.0, 0.0],
                                            "demi_largeur_cm": 60.0, "bas_cm": 90.0, "haut_cm": 230.0}}
    b = vd.vers_blender(vue)
    assert b["coin"] == [1.0, 2.0, 0.5] and b["largeur"] == 3.0 and b["hauteur"] == 1.2
    assert b["fenetre"]["centre"] == [0.1, 0.2, 0.0] and b["fenetre"]["normale"] == [0.0, 1.0, 0.0]
    assert b["fenetre"]["bas"] == 0.9 and b["fenetre"]["haut"] == 2.3


def test_deux_toiles_ne_restent_pas_dans_le_meme_plan():
    """Dans Blender, la toile d'une fenêtre et la toile commune de sa façade, posées à la même distance, se brouillaient."""
    fen = lambda x: {"centre": [x, 0.0, 1.5], "normale": [0.0, -1.0, 0.0], "axe": [1.0, 0.0, 0.0], "demi_largeur": 0.6, "bas": 0.9, "haut": 2.3}
    sud = {"coin": [40.0, -35.0, 26.0], "axe_u": [-1.0, 0.0, 0.0], "axe_v": [0.0, 0.0, -1.0], "largeur": 80.0, "hauteur": 32.0}
    vues = [{"id": "facade-sud", **sud, "priorite": 0},
            {"id": "facade-sud-par-O1", **sud, "coin": [10.0, -35.0, 12.0], "priorite": 1, "fenetre": fen(2.0)},
            {"id": "facade-sud-par-O2", **sud, "coin": [14.0, -35.0, 12.0], "priorite": 1, "fenetre": fen(6.0)},
            {"id": "lueur-O3", **sud, "coin": [9.0, -0.6, 3.0], "priorite": 1, "fenetre": fen(8.0)},
            {"id": "facade-ouest", "coin": [-30.0, -35.0, 26.0], "axe_u": [0.0, 1.0, 0.0], "axe_v": [0.0, 0.0, -1.0], "largeur": 80.0,
             "hauteur": 32.0, "priorite": 0}]
    e = {v["id"]: v for v in vd.etager(vues)}
    assert [v["id"] for v in vd.etager(vues)] == [v["id"] for v in vues]
    assert e["facade-sud"]["coin"] == [40.0, -35.0, 26.0] and e["facade-ouest"] == vues[4]  # les toiles communes ne bougent pas
    # les toiles des fenêtres avancent vers le logement (y = 0), chacune à sa distance ; le long de la façade, rien ne bouge
    assert e["facade-sud-par-O1"]["coin"] == [10.0, -35.0 + vd.ETAGE_M, 12.0]
    assert e["facade-sud-par-O2"]["coin"] == [14.0, round(-35.0 + 2 * vd.ETAGE_M, 4), 12.0]
    assert e["lueur-O3"]["coin"] == [9.0, -0.6, 3.0]  # seule dans son plan : à sa place
    assert vues[1]["coin"] == [10.0, -35.0, 12.0]  # (la liste donnée n'est pas modifiée)
    # deux toiles de fenêtres seules dans le même plan (deux lueurs voisines) : la première reste, la seconde avance
    deux = vd.etager([vues[3], {**vues[3], "id": "lueur-O4", "fenetre": fen(9.5)}])
    assert deux[0]["coin"] == [9.0, -0.6, 3.0] and deux[1]["coin"] == [9.0, round(-0.6 + vd.ETAGE_M, 4), 3.0]
