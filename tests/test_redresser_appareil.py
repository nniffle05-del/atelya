"""Redresser un appareil sur les moulures de sa photo : une pièce inventée, photographiée par un appareil dont la fiche est fausse."""
import cv2
import numpy as np
import pytest

from moteur.coupe_moulure import orientation
from moteur.redresser_appareil import Regard, redresser

LONG, LARGE, HAUT = 4.6, 3.7, 2.8  # la pièce
MURS = {"nord": ((0, LARGE), (0, -1)), "est": ((LONG, 0), (-1, 0)), "sud": ((0, 0), (0, 1)), "ouest": ((0, 0), (1, 0))}  # un point, vers où est la pièce


def clarte(t, en_haut: bool) -> np.ndarray:
    """La clarté en travers de l'angle : une corniche (en haut), une plinthe (en bas), de quelques lignes fines et larges."""
    c = np.full(t.shape, 205.0)
    for ou, large, combien in (((0.13, 0.05, 22), (0.02, 0.008, -30), (-0.05, 0.03, -14), (-0.11, 0.004, -26)) if en_haut else ((0.12, 0.006, -24), (0.09, 0.02, 10), (0.0, 0.006, -60))):
        c += combien * np.exp(-0.5 * ((t - ou) / large) ** 2)
    return c


def photographier(cam, roulis=0.0, l=900, h=600, graine=0) -> np.ndarray:
    """La pièce vide, vue de cet appareil ; un meuble sombre, une fenêtre très claire et le grain de la photo par-dessus."""
    vue, droite, haut = orientation(np.array(cam, float), roulis)
    v, u = np.mgrid[0:2 * h, 0:2 * l] / 2.0 - 0.25
    r = vue + ((u - cam[6]) / cam[5])[..., None] * droite - ((v - cam[7]) / cam[5])[..., None] * haut
    loin, t, en_haut = np.full(u.shape, 1e9), np.zeros(u.shape), np.zeros(u.shape, bool)
    for (a, g) in MURS.values():  # le premier mur rencontré
        vers = r[..., 0] * g[0] + r[..., 1] * g[1]
        d = np.where(vers < -1e-6, -((cam[0] - a[0]) * g[0] + (cam[1] - a[1]) * g[1]) / np.where(vers < -1e-6, vers, -1), 1e9)
        pres = d < loin
        z = cam[2] + r[..., 2] * d
        loin = np.where(pres, d, loin)
        en_haut = np.where(pres, z > HAUT / 2, en_haut)
        t = np.where(pres, np.where(z > HAUT / 2, z - HAUT, z), t)
    for plan, haut_ in ((HAUT, True), (0.0, False)):  # le plafond, le sol
        d = (plan - cam[2]) / np.where(np.abs(r[..., 2]) > 1e-9, r[..., 2], 1e-9)
        ici = (d > 0) & (d < loin)
        x, y = cam[0] + r[..., 0] * d, cam[1] + r[..., 1] * d
        t = np.where(ici, np.minimum.reduce([x, LONG - x, y, LARGE - y]) * (1 if haut_ else -1), t)
        en_haut, loin = np.where(ici, haut_, en_haut), np.where(ici, d, loin)
    c = np.where(en_haut, clarte(t, True), clarte(t, False)).astype(np.float32)
    c = cv2.resize(c, (l, h), interpolation=cv2.INTER_AREA)
    rng = np.random.default_rng(graine)
    c[380:, 120:260] = 70  # un meuble devant la plinthe
    c[150:330, 610:700] = 250  # une fenêtre
    return np.clip(cv2.GaussianBlur(c, (0, 0), 0.8) + rng.normal(0, 2.0, c.shape), 0, 255).astype(np.uint8)


def regards(cam, l=900) -> list[Regard]:
    """Ce que la fiche croit voir des murs, en haut et en bas."""
    sortie = []
    vue, droite, _ = orientation(np.array(cam, float), 0.0)
    for a, g in MURS.values():
        a, g = np.array(a, float), np.array(g, float)
        d = float((np.array(cam[:2]) - a) @ g)
        n, long = -g, np.array([g[1], -g[0]])  # (à gauche de n)
        places = []
        for s in np.arange(-3.0, 3.0, 0.05):
            p = np.array(cam[:2]) + n * d + long * s * d
            if not (-0.01 <= p[0] <= LONG + 0.01 and -0.01 <= p[1] <= LARGE + 0.01):
                continue
            r = np.array([*(p - cam[:2]), 0.0])
            if r @ vue > 0.2 and 10 < cam[6] + cam[5] * (r @ droite) / (r @ vue) < l - 10:
                places.append(s)
        if len(places) > 6:
            long_ = (min(places), max(places))
            sortie.append(Regard(tuple(n), long_, ((HAUT - 0.3 - cam[2]) / d, (HAUT - cam[2]) / (d - 0.25))))
            sortie.append(Regard(tuple(n), long_, (-cam[2] / (d - 0.08), (0.3 - cam[2]) / d)))
    return sortie


@pytest.mark.parametrize("faux, graine", [((3.0, -1.5, 0.8), 0), ((-5.5, 1.0, -1.4), 1), ((0.6, 2.4, 1.2), 2)])
def test_une_fiche_fausse_se_redresse(faux, graine):
    vrai = [1.1, 0.9, 1.4, 50.0, 2.0, 480.0, 449.5, 299.5]
    photo = photographier(vrai, roulis=0.4, graine=graine)
    fiche = [*vrai[:3], vrai[3] - faux[0], vrai[4] - faux[1], *vrai[5:]]
    r = redresser(photo, fiche, regards(fiche), roulis=0.4 - faux[2])
    assert (r.cap, r.tangage, r.roulis) == pytest.approx(faux, abs=0.2)
    assert r.utile


def test_une_fiche_juste_reste():
    vrai = [1.1, 0.9, 1.4, 50.0, 2.0, 480.0, 449.5, 299.5]
    r = redresser(photographier(vrai), vrai, regards(vrai))
    assert max(abs(r.cap), abs(r.tangage), abs(r.roulis)) < 0.15 and not r.utile


def test_rien_a_regarder():
    cam = [1.1, 0.9, 1.4, 50.0, 2.0, 480.0, 449.5, 299.5]
    assert redresser(np.full((600, 900), 200, np.uint8), cam, []).gain == 1.0
    assert not redresser(np.full((600, 900), 200, np.uint8), cam, regards(cam)).utile
