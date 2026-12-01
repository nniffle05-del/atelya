"""Un tableau porte l'image même que la photo du client en montre (semaine en autonomie, 30/11/2026)."""
import base64
import json

import numpy as np

from moteur import construire
from moteur import photos_lues as pl
from moteur.camera_photo import camera_depuis_dict
from moteur.logement import Meuble

CAM = camera_depuis_dict({"x": 0.0, "y": 0.0, "z": 1.5, "cap": 0.0, "tangage": 0.0, "f": 600.0, "u0": 600.0, "v0": 400.0})


def _photo():
    rgb = np.full((800, 1200, 3), 230, np.uint8)
    rgb[300:500, 500:700] = (200, 40, 40)  # un tableau rouge au milieu du mur
    return rgb


def test_la_decoupe_et_son_voyage_en_texte():
    d = pl.decoupe(_photo(), (500, 300, 700, 500), 1200, 800)
    assert d["entier"] and d["pixels"].shape == (200, 200, 3) and tuple(d["pixels"][100, 100]) == (200, 40, 40)
    assert not pl.decoupe(_photo(), (0, 300, 200, 500), 1200, 800)["entier"]  # il touche le bord de la photo
    assert pl.decoupe(_photo(), (500, 300, 520, 500), 1200, 800) is None  # trop petit pour être lisible
    texte = pl.image_en_texte(d["pixels"])
    assert texte.startswith("data:image/jpeg;base64,")
    m = Meuble(id="tableau_lu_1", statut="estime", source="photos", confiance=0.8, categorie="tableau", position=(1.0, 2.0), dimensions=(0.6, 0.03, 0.6), image=texte)
    assert m.image == texte  # le format du logement l'accepte


def test_la_construction_ecrit_l_image_dans_un_fichier(tmp_path):
    texte = pl.image_en_texte(_photo()[300:500, 500:700])
    plan = {"meubles": [{"id": "tableau_lu_1", "image": texte}, {"id": "chaise_1", "image": None}]}
    assert construire.ecrire_les_images(plan, tmp_path) == 1
    fichier = tmp_path / "images-meubles" / "tableau_lu_1.jpg"
    assert fichier.read_bytes() == base64.b64decode(texte.split("base64,")[1])
    assert plan["meubles"][0]["fichier_image"] == str(fichier.resolve()) and "image" not in plan["meubles"][0]
    json.dumps(plan)  # le plan reste écrivable


def test_de_face_la_hauteur_est_celle_du_rectangle_de_biais_elle_est_plus_petite():
    # un tableau de 1 m × 0,5 m sur un mur à 4 m, face à l'appareil : la forme du rectangle vu est celle du tableau
    position, n = np.array([4.0, 0.0]), np.array([-1.0, 0.0])
    assert abs(pl.hauteur_par_la_forme(position, n, 1.0, 1.5, 0.5, CAM, 2.0) - 0.5) < 0.02
    # le même mur vu très de biais, tableau au-dessus des yeux : le cadre qui l'entoure sur la photo est plus haut que lui
    n = np.array([-0.5, -0.866])
    coins = np.asarray(pl.coins_sur_la_photo(position, n, 1.0, 2.0, 2.5, CAM), float)
    forme_vue = np.ptp(coins[:, 0]) / np.ptp(coins[:, 1])
    cadre_m = np.ptp(coins[:, 1]) / 600.0 * 4.0  # la hauteur que l'on tirerait du cadre entier
    assert cadre_m > 0.56
    assert abs(pl.hauteur_par_la_forme(position, n, 1.0, 2.25, cadre_m, CAM, forme_vue) - 0.5) < 0.04


def test_un_tableau_de_face_est_recopie_tel_quel():
    rgb = _photo()
    droit = pl.redresser(rgb, (500, 300, 700, 500), [(500, 300), (700, 300), (700, 500), (500, 500)], 1.0)
    assert droit.shape[:2] == (200, 200) and tuple(droit[100, 100]) == (200, 40, 40) and tuple(droit[5, 5]) == (200, 40, 40)


def test_les_vrais_coins_d_un_tableau_viennent_de_sa_decoupe():
    import cv2

    # un tableau vu de biais : sa découpe est un quadrilatère, ses quatre coins sont retrouvés dans l'ordre
    coins = [(420, 280), (700, 320), (690, 520), (430, 560)]
    masque = np.zeros((800, 1200), np.uint8)
    cv2.fillPoly(masque, [np.array(coins, np.int32)], 1)
    vus = pl.coins_du_masque(masque.astype(bool))
    assert vus is not None and all(abs(a - b) <= 3 for v, c in zip(vus, coins) for a, b in zip(v, c))
    # une découpe ronde (un miroir, une horloge) n'a pas quatre coins : rien
    rond = np.zeros((800, 1200), np.uint8)
    cv2.circle(rond, (600, 400), 120, 1, -1)
    assert pl.coins_du_masque(rond.astype(bool)) is None
    # un tableau à moitié caché (un coin mangé par un meuble) : le quadrilatère ne recouvre pas la découpe, rien
    cache = masque.copy()
    cache[420:, 560:] = 0
    assert pl.coins_du_masque(cache.astype(bool)) is None
    # avec ses vrais coins, le tableau est redressé sans passer par la place de l'appareil
    rgb = np.full((800, 1200, 3), 230, np.uint8)
    cv2.fillPoly(rgb, [np.array(coins, np.int32)], (200, 40, 40))
    droit = pl.redresser(rgb, (420, 280, 700, 560), vus, 1.2, tels_quels=True)
    assert droit is not None and tuple(int(v) for v in droit[droit.shape[0] // 2, droit.shape[1] // 2]) == (200, 40, 40)
    assert all(abs(int(v) - w) < 40 for v, w in zip(droit[6, 6], (200, 40, 40)))  # le coin de l'image est bien dans le tableau
