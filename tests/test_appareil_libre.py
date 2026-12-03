"""Une caméra n'est jamais dans un meuble ni dans un mur (moteur/appareil_libre.py, 29/11/2026)."""
import math

import numpy as np

from moteur import appareil_libre as al
from tests.test_collisions import logement, meuble

L, H = 1206, 800


def camera(x: float, y: float, z: float = 1.4, cap: float = 90.0) -> dict:
    return {"x": x, "y": y, "z": z, "cap": cap, "tangage": 0.0, "f": 600.0}


def piece() -> dict:
    return logement([meuble("commode", "commode", [2.5, 2.0], 0.0, [1.0, 0.5, 0.9]),
                     meuble("tapis", "tapis", [1.0, 3.0], 0.0, [1.5, 1.0, 0.02])])


def test_une_camera_qui_n_est_dans_rien_n_est_jamais_touchee():
    lg = piece()
    for cam in (camera(1.0, 1.0), camera(2.5, 2.0, z=1.4),  # au-dessus de la commode (90 cm de haut) : pas dedans
                camera(1.0, 3.0, z=0.4),  # au-dessus d'un tapis : un objet plat ne compte pas
                camera(2.1, 2.0, z=0.5)):  # à 15 cm de la commode, dehors (un photographe contre un meuble est une vraie place)
        libre, raison = al.liberer(cam, L, H, lg)
        assert libre is cam and raison is None


def test_une_camera_dans_un_meuble_sort_au_plus_pres_sans_changer_de_hauteur_ni_de_regard():
    lg = piece()
    cam = camera(2.5, 2.0, z=0.5, cap=0.0)
    libre, raison = al.liberer(cam, L, H, lg)
    assert raison and "commode" in raison
    p = np.array([libre["x"], libre["y"], libre["z"]])
    bs = al.boites(lg)
    assert not al.dans_quoi(p, bs, al.LIBRE_M - 1e-6)  # à 10 cm au moins de tout
    assert (libre["z"], libre["cap"], libre["f"]) == (cam["z"], cam["cap"], cam["f"])
    assert math.dist((cam["x"], cam["y"]), (libre["x"], libre["y"])) <= 0.6  # au plus près (la commode fait 1,0 × 0,5 m)
    assert al.part_bouchee(libre, L, H, bs) < al.part_bouchee(cam, L, H, bs)
    assert cam == camera(2.5, 2.0, z=0.5, cap=0.0)  # (la caméra reçue n'est pas modifiée)


def test_une_camera_dans_un_mur_revient_dans_la_piece_mais_pas_celle_tenue_sur_le_seuil_d_une_porte():
    lg = piece()
    dans_le_mur = camera(3.0, -0.1)  # le mur sud occupe y = −0,2 … 0
    libre, raison = al.liberer(dans_le_mur, L, H, lg)
    assert raison and "mur sud" in raison
    assert 0.1 <= libre["y"] <= 0.4 and abs(libre["x"] - 3.0) < 0.3
    sur_le_seuil = camera(0.85, -0.1)  # la porte du mur sud va de x = 0,4 à 1,3
    assert al.liberer(sur_le_seuil, L, H, lg) == (sur_le_seuil, None)


def test_la_fiche_entiere_dans_ses_deux_formats():
    lg = piece()
    fiche = {"photos": "x", "cameras": {"photo-01": {"camera": camera(2.5, 2.0, z=0.5), "largeur": L, "hauteur": H, "piece": "sejour"},
                                        "photo-02": camera(1.0, 1.0), "photo-03": {"piece": "sejour"}}}
    libre, raisons = al.liberer_la_fiche(fiche, lg)
    assert list(raisons) == ["photo-01"]
    assert libre["cameras"]["photo-01"]["piece"] == "sejour" and libre["cameras"]["photo-01"]["camera"] != fiche["cameras"]["photo-01"]["camera"]
    assert libre["cameras"]["photo-02"] == fiche["cameras"]["photo-02"] and libre["cameras"]["photo-03"] == {"piece": "sejour"}
    assert libre["photos"] == "x"
