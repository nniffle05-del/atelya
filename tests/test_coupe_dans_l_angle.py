"""LA COUPE D'UNE MOULURE LUE DANS L'ANGLE DE LA PIÈCE (outils/lecture_photos/preparer_moulures.py, 26/12/2026) : le long d'un mur, un bandeau haut
et une petite gorge ressemblent à l'inverse ; là où deux murs se rencontrent, la photo montre la coupe elle-même."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import moulures

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "lecture_photos"))
import preparer_moulures as pm  # noqa: E402

HSP = 2.60
RENTRANT = [(0, 0), (4, 0), (4, 5), (0, 5)]
CONDUIT = [(0, 0), (4, 0), (4, 5), (2.6, 5), (2.6, 4.7), (1.4, 4.7), (1.4, 5), (0, 5)]  # (un conduit de cheminée au milieu du mur du fond)
CORNICHE = moulures.profil_brut([("droit", 0, .008), ("droit", .015, 0), ("droit", 0, .008), ("creux", .06, .045), ("droit", 0, .012), ("droit", .04, 0)])
COTE_BLANC, FOND = 230, 40


def _appareil(ici, vers, f=1500.0) -> list[float]:
    d = np.array(vers, float) - ici
    return [*ici, float(np.degrees(np.arctan2(d[1], d[0]))), float(np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))), f, 1000.0, 750.0]


def _photo(cam, a: pm.Angle, points) -> np.ndarray:
    """Une photo de la corniche dans cet angle : ses arêtes seules, claires sur fond sombre."""
    v = pm.Vue("p", np.full((1500, 2000, 3), FOND, np.uint8), cam)
    for (x0, y0), (x1, y1) in ((q[i], q[i + 1]) for q in pm.fil_de_fer(v, a, points, True) for i in range(len(q) - 1)):
        uv, _ = v.projeter(a.point(np.array([x0, x1]), np.array([y0, y1]), True))
        cv2.line(v.image, *(tuple(int(round(8 * c)) for c in p) for p in uv), (COTE_BLANC,) * 3, 2, cv2.LINE_AA, 3)
    return v.image


def _clair_sous(vue: np.ndarray, points: np.ndarray) -> np.ndarray:
    """La clarté de la photo redressée à ces places (en mètres), à un millimètre près."""
    (x0, _), (y0, _) = pm.COUPE[True]
    haut = cv2.dilate(cv2.cvtColor(vue, cv2.COLOR_BGR2GRAY), np.ones((5, 5), np.uint8))
    return np.array([haut[int(round((y - y0) * pm.COUPE_FINE)), int(round((x - x0) * pm.COUPE_FINE))] for x, y in points])


def _coudes(points) -> np.ndarray:
    return np.array([(e, points[-1][0] - x) for x, e in pm.aretes(points)])


@pytest.mark.parametrize("contour, coin, ici", [(RENTRANT, (4, 5), (0.7, 2.6, 1.5)), (CONDUIT, (2.6, 4.7), (0.8, 1.2, 1.5))])
def test_la_coupe_se_lit_en_vraie_grandeur_la_ou_deux_murs_se_rencontrent(contour, coin, ici):
    a = next(a for a in pm.angles_du_contour("s", contour, 0.0, HSP) if np.allclose(a.coin, coin))
    cam = _appareil(ici, (*coin, 2.4))
    vue = pm.coupe_dans_l_angle(pm.Vue("p", _photo(cam, a, CORNICHE), cam), a, True)
    assert (_clair_sous(vue, _coudes(CORNICHE)) > 150).all()  # chaque coude est là où le profil le met, règles en main
    assert np.median(vue) == FOND


def test_un_appareil_mal_place_decale_la_coupe_d_un_bloc_et_elle_se_recale():
    a = next(a for a in pm.angles_du_contour("s", CONDUIT, 0.0, HSP) if np.allclose(a.coin, (2.6, 4.7)))
    vrai = _appareil((0.8, 1.2, 1.5), (2.6, 4.7, 2.4))
    faux = [vrai[0] + 0.04, vrai[1] - 0.03, vrai[2] + 0.02, vrai[3] + 0.7, vrai[4] - 0.8, *vrai[5:]]
    v = pm.Vue("p", _photo(vrai, a, CORNICHE), faux)
    vue, lignes = pm.coupe_dans_l_angle(v, a, True), pm.fil_de_fer(v, a, CORNICHE, True)
    assert (_clair_sous(vue, _coudes(CORNICHE)) > 150).mean() < 0.5  # (plusieurs centimètres à côté)
    decale, accord = pm.poser_la_coupe(vue, lignes, True)
    assert np.abs(decale).max() > 0.02 and accord > 1.0
    assert (_clair_sous(vue, _coudes(CORNICHE) + decale) > 100).mean() > 0.8
    # la même hauteur et la même avancée, mais le bandeau trop haut et la gorge trop petite : cela se voit, l'accord baisse
    autre = moulures.profil_brut([("droit", 0, .008), ("droit", .015, 0), ("droit", 0, .008), ("creux", .025, .02), ("droit", 0, .037), ("droit", .075, 0)])
    assert pm.poser_la_coupe(vue, pm.fil_de_fer(v, a, autre, True), True)[1] < 0.8 * accord


def test_un_angle_vu_par_la_tranche_ou_de_dos_n_est_pas_montre():
    angles = pm.angles_du_contour("s", RENTRANT, 0.0, HSP)
    fond = next(a for a in angles if np.allclose(a.coin, (4, 5)))
    noir = np.zeros((1500, 2000, 3), np.uint8)
    en_face = pm.Vue("dans l'axe", noir, _appareil((1, 2, 1.5), (4, 5, 2.4)))  # (sur la ligne qui partage l'angle : la coupe s'y réduit à un trait)
    de_cote = pm.Vue("de côté", noir, _appareil((0.7, 3.6, 1.5), (4, 5, 2.4)))
    assert pm.angles_vus([fond], [en_face], [], True) == []
    assert [(v.nom, a.rang) for v, a, _ in pm.angles_vus([fond], [en_face, de_cote], [], True)] == [("de côté", fond.rang)]
    saillants = [a for a in pm.angles_du_contour("s", CONDUIT, 0.0, HSP) if a.saillant]
    assert sorted(tuple(a.coin) for a in saillants) == [(1.4, 4.7), (2.6, 4.7)]
    assert all(a.coin[1] + 0.05 * a.pas[1] < 4.7 for a in saillants)  # la moulure s'écarte du conduit, vers la pièce
    droite = next(a for a in saillants if a.coin[0] == 2.6)
    assert pm.angles_vus([droite], [pm.Vue("derrière", noir, _appareil((1.4, 4.9, 1.5), (2.6, 4.7, 2.4)))], [], True) == []
