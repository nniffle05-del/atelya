"""La photo recollée sur le meuble (3/12/2026) : projection, recalage, choix de la vue, image préparée."""
import base64
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "moteur" / "blender"))
import recoller as rc  # noqa: E402

from moteur import recoller_photo as rp  # noqa: E402
from moteur.camera_photo import projeter as projeter_un  # noqa: E402


def test_meme_projection_que_camera_photo():
    cam = [1.0, 2.0, 1.4, 30.0, -5.0, 600.0, 640.0, 400.0]
    pts = np.array([[4.0, 4.0, 0.5], [3.0, 1.0, 2.0]])
    uv, prof = rc.projeter(pts, cam)
    for p, (u, v), d in zip(pts, uv, prof):
        u1, v1, d1 = projeter_un(p, cam)
        assert abs(u - u1) < 1e-6 and abs(v - v1) < 1e-6 and abs(d - d1) < 1e-6


def test_recalage_envoie_le_contour_sur_le_rectangle():
    uv = np.array([[10.0, 20.0], [30.0, 60.0], [20.0, 40.0]])
    k, d = rc.recalage(uv, [100, 200, 140, 280])
    r = uv * k + d
    assert np.allclose(r.min(axis=0), [100, 200]) and np.allclose(r.max(axis=0), [140, 280])


def test_seules_les_faces_tournees_vers_l_appareil():
    cam = [0, 0, 1, 0, 0, 500, 300, 200]  # regarde vers +x depuis l'origine
    centres = np.array([[3.0, 0, 1], [3.0, 0, 1], [3.0, 0, 1]])
    normales = np.array([[-1.0, 0, 0], [1.0, 0, 0], [0, 1.0, 0]])
    assert rc.faces_vers_l_appareil(centres, normales, cam).tolist() == [True, False, False]


def test_vue_choisie_la_plus_grande_et_pas_cachee():
    boites = {("a", 1): [0, 0, 200, 200], ("b", 1): [0, 0, 300, 300], ("b", 2): [0, 0, 300, 200]}
    membres = [{"photo": "a", "numero": 1, "distance": 2.0}, {"photo": "b", "numero": 1, "distance": 3.0}]
    autres = [{"photo": "b", "numero": 2, "distance": 1.0}]  # sur la photo b, un objet plus proche cache les deux tiers
    vue = rp.choisir_vue(membres, lambda p, n: boites[(p, n)], membres + autres)
    assert vue["photo"] == "a"
    seul = rp.choisir_vue(membres[1:], lambda p, n: boites[(p, n)], membres)
    assert seul["photo"] == "b"


def test_vue_coupee_ou_trop_petite_refusee():
    membres = [{"photo": "a", "numero": 1, "coupe": True}, {"photo": "b", "numero": 1}]
    boites = {("a", 1): [0, 0, 500, 500], ("b", 1): [0, 0, 40, 40]}
    assert rp.choisir_vue(membres, lambda p, n: boites[(p, n)], membres) is None


def test_image_preparee_et_appareil_dans_l_image():
    rgb = np.full((400, 600, 3), 128, np.uint8)
    cam = [0, 0, 1.5, 0, 0, 500.0, 300.0, 200.0]
    vue = rp.preparer(rgb, [100, 100, 300, 300], [], cam)
    w, h = vue["taille"]
    assert w > 200 and h > 200
    assert vue["image"].startswith("data:image/jpeg;base64,") and len(base64.b64decode(vue["image"].split(",", 1)[1])) > 100
    # un point de la photo garde sa place relative au rectangle
    x0, y0, x1, y1 = vue["boite"]
    assert abs((vue["camera"][6] - x0) / (x1 - x0) - (300 - 100) / 200) < 0.02


def test_contour_rendu_et_faces_hors_contour_refusees():
    import cv2

    rgb = np.full((400, 600, 3), 128, np.uint8)
    masque = np.zeros((400, 600), bool)
    masque[120:280, 120:200] = True  # le meuble n'occupe que la gauche du rectangle
    vue = rp.preparer(rgb, [100, 100, 300, 300], [], [0, 0, 1.5, 0, 0, 500.0, 300.0, 200.0], masque)
    png = base64.b64decode(vue["masque"].split(",", 1)[1])
    contour = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE) > 0
    assert contour.shape == (vue["taille"][1], vue["taille"][0])
    x0, y0, x1, y1 = vue["boite"]
    pts = np.array([[(x0 + x1) / 2, (y0 + y1) / 2], [x1 + 50, y0]])
    assert rc.dans_le_contour(pts, contour).tolist() == [True, False]


def test_seulement_les_meubles_rigides():
    assert rp.recollable("commode") and rp.recollable("placard") and rp.recollable("meuble_tv")
    for sorte in ("chaise", "fauteuil", "canape", "tapis", "lit", "suspension", "meuble_cuisine_bas"):
        assert not rp.recollable(sorte)
