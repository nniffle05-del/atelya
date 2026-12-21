"""Le tracé d'une cloison ajoutée dans l'atelier (outils/atelier/cloisons_regles.py)."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
import cloisons_regles as C  # noqa: E402

PIECE = [((0, 0), (3, 0)), ((3, 0), (3, 2)), ((3, 2), (0, 2)), ((0, 2), (0, 0))]


def test_le_depart_se_colle_au_mur_tout_proche():
    assert C.accrocher((1.0, 0.15), PIECE) == (1.0, 0.0)
    assert C.accrocher((1.0, 0.9), PIECE) == (1.0, 0.9)


def test_presque_droit_devient_droit_et_va_jusqu_au_mur():
    assert C.bout((1.0, 0.0), (1.08, 1.9), PIECE) == pytest.approx((1.0, 2.0))
    assert C.bout((1.0, 0.0), (1.05, 1.0), PIECE) == pytest.approx((1.0, 1.0), abs=1e-3)  # un muret qui s'arrête au milieu
    assert C.bout((1.0, 0.0), (1.9, 1.0), PIECE) == (1.9, 1.0)  # franchement de biais : voulu


def test_les_bouts_colles_entrent_un_peu_dans_le_mur():
    a, b = C.entrer_dans_les_murs((1.0, 0.0), (1.0, 1.0), PIECE)
    assert a == pytest.approx((1.0, -C.DANS_LE_MUR)) and b == pytest.approx((1.0, 1.0))


def test_identifiant_aller_retour():
    assert C.lire(C.identifiant(1.2, 0.07, 2.7, "mur-blanc~1.0,2.0")) == (1.2, 0.07, 2.7, "mur-blanc~1.0,2.0")
    assert C.lire("bk-123") is None


def test_les_faces_regardent_dehors():
    for a, b, n in C.faces(1, 1, math.pi / 2, 2.0, 0.1):
        milieu = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        assert (milieu[0] - 1) * n[0] + (milieu[1] - 1) * n[1] == pytest.approx(0.05)
