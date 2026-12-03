"""Le filigrane de l'agence repéré sur les photos d'une annonce et effacé (3/12/2026)."""
import cv2
import numpy as np

from moteur import filigrane as fg


def _photos(n, avec=True, decalages=None):
    rng = np.random.default_rng(1)
    images = []
    for k in range(n):
        h = 300 + (decalages[k] if decalages else 0)
        im = cv2.GaussianBlur(rng.integers(40, 200, (h, 400, 3), dtype=np.uint8), (0, 0), 3)
        # un contenu propre à chaque photo : des traits au hasard
        for _ in range(6):
            p, q = rng.integers(0, 300, 2), rng.integers(0, 300, 2)
            cv2.line(im, (int(p[0]), int(p[1])), (int(q[0]) + 100, int(q[1])), (int(rng.integers(0, 255)),) * 3, 2)
        if avec:  # le même anneau blanc translucide, centré, sur toutes les photos
            calque = im.copy()
            cv2.circle(calque, (200, h // 2), 50, (255, 255, 255), 3)
            im = cv2.addWeighted(calque, 0.5, im, 0.5, 0)
        images.append(im)
    return images


def _sur_l_anneau(masque, h):
    yy, xx = np.mgrid[0:masque.shape[0], 0:masque.shape[1]]
    r = np.hypot(xx - 200, yy - h // 2)
    return masque[np.abs(r - 50) <= 1].mean(), masque[np.abs(r - 50) > 12].mean()


def test_filigrane_commun_repere_et_rien_ailleurs():
    masques = fg.reperer(_photos(8))
    assert all(m is not None for m in masques)
    dedans, dehors = _sur_l_anneau(masques[0], 300)
    assert dedans > 0.9 and dehors < 0.02


def test_photos_de_hauteurs_differentes_recalees():
    dec = [0, 10, 20, 6, 14, 0, 2, 18]
    images = _photos(8, decalages=dec)
    masques = fg.reperer(images)
    for m, d in zip(masques, dec):
        dedans, _ = _sur_l_anneau(m, 300 + d)
        assert dedans > 0.8


def test_sans_filigrane_ou_trop_peu_de_photos():
    assert all(m is None for m in fg.reperer(_photos(8, avec=False)))
    assert all(m is None for m in fg.reperer(_photos(4)))


def test_effacer_rebouche_le_trait():
    im = np.full((100, 100, 3), 90, np.uint8)
    im[48:52, 20:80] = 255
    masque = np.zeros((100, 100), bool)
    masque[46:54, 18:82] = True
    propre = fg.effacer(im, masque)
    assert abs(int(propre[50, 50, 0]) - 90) < 10
