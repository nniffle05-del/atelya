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
