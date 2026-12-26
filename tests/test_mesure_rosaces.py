"""LES TAILLES D'UNE ROSACE (moteur/mesure_rosaces.py, 26/12/2026) : son centre, son bord, la profondeur de ses anneaux, le nombre de ses feuilles."""
import math

import numpy as np
import pytest

from moteur import mesure_rosaces as mr

K, HSP, DEMI, LAMPE = 300.0, 2.6, 0.9, (2.0, 1.5)
# (rayon du dehors, profondeur sous le plafond, clarté, feuilles dans un tour) : une couronne de 20 feuilles entre deux anneaux
ANNEAUX = [(0.36, 0.01, 150, 0), (0.34, 0.015, 205, 0), (0.30, 0.025, 185, 20), (0.18, 0.04, 140, 0), (0.165, 0.045, 210, 0), (0.09, 0.06, 150, 0), (0.075, 0.07, 215, 0)]


def _plafond(ici, centre=(2.06, 1.47), graine=1, coupe=None):
    """La photo, redressée sur le plafond, d'une rosace en relief : un disque plus bas y paraît plus loin de l'appareil, et plus grand."""
    q = np.arange(int(2 * DEMI * K)) / K - DEMI
    x, y = np.meshgrid(LAMPE[0] + q, LAMPE[1] - q)
    clair = 195.0 + 12 * (x - LAMPE[0])
    dessous = HSP - ici[2]
    for rayon, bas, ton, feuilles in ANNEAUX:
        agrandi = dessous / (dessous - bas)
        cx, cy = (i + (c - i) * agrandi for i, c in zip(ici, centre))
        r, angle = np.hypot(x - cx, y - cy) / agrandi, np.arctan2(y - cy, x - cx)
        dedans = r < rayon
        clair[dedans] = (ton + (28 * np.cos(feuilles * angle) if feuilles else 0))[dedans] if feuilles else ton
    clair += np.random.default_rng(graine).normal(0, 7, clair.shape)
    if coupe is not None:  # la photo s'arrête avant le bord de la rosace
        clair[(x - centre[0]) * coupe[0] + (y - centre[1]) * coupe[1] > 0.2] = np.nan
    return clair


def _mesurer(ici, **champs):
    return mr.mesurer(_plafond(ici, **champs), K, (LAMPE[0] - DEMI, LAMPE[1] + DEMI), LAMPE, ici, HSP)


def test_une_photo_donne_le_centre_le_bord_et_la_profondeur():
    r = _mesurer((0.4, 0.3, 1.5))
    assert r.centre == pytest.approx((2.06, 1.47), abs=0.012) and r.rayon == pytest.approx(0.36, abs=0.008)
    for rayon, _, _, _ in ANNEAUX[1:-1]:
        assert min(abs(a - rayon) for a in r.anneaux) < 0.008, rayon
    dit = lambda rayon: float(np.interp(rayon, r.rayons[::-1], r.descend[::-1]))  # noqa: E731
    assert (dit(0.302), dit(0.167), dit(0.091)) == pytest.approx((0.025, 0.045, 0.06), abs=0.006)


def test_les_photos_ensemble_comptent_les_feuilles():
    ici = {"photo-01": (0.4, 0.3, 1.5), "photo-02": (3.8, 0.2, 1.5), "photo-03": (3.5, 3.4, 1.55)}
    lues = {nom: _mesurer(p, graine=g) for g, (nom, p) in enumerate(ici.items())}
    lues["photo-04"] = _mesurer((0.5, 3.0, 1.5), coupe=(1.0, 0.0))  # coupée par le bord de la photo
    centre, diametre, anneaux = mr.reunir(lues)
    assert centre == pytest.approx((2.06, 1.47), abs=0.01) and diametre == pytest.approx(0.72, abs=0.012)
    couronne = next(a for a in anneaux if a.dehors == pytest.approx(0.30, abs=0.008))
    assert couronne.dedans == pytest.approx(0.18, abs=0.008) and couronne.nombre == 20
    assert couronne.motif.pas == pytest.approx(2 * math.pi * 0.24 / 20, rel=0.03)
    assert not any(a.nombre for a in anneaux if a.dehors < 0.17)


def test_un_plafond_nu_n_a_pas_de_rosace():
    q = np.arange(int(2 * DEMI * K)) / K
    nu = 190 + 15 * np.sin(q[None, :] + q[:, None]) + np.random.default_rng(3).normal(0, 7, (len(q), len(q)))
    r = mr.mesurer(nu, K, (LAMPE[0] - DEMI, LAMPE[1] + DEMI), LAMPE, (0.4, 0.3, 1.5), HSP)
    assert r is None
