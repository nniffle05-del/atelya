"""Le tracé des meubles de cuisine dans l'atelier (outils/atelier/cuisines_regles.py)."""

import numpy as np
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
import cuisines_regles as C  # noqa: E402

# une pièce de 3 m sur 2 m ; son mur du haut est coupé en deux par une limite de pièce à x = 1,80
HAUT_1, HAUT_2 = C.droite((0, 2), (1.79, 2), (0, -1)), C.droite((1.81, 2), (3, 2), (0, -1))
GAUCHE = C.droite((0, 0), (0, 2), (1, 0))
MURS = C.fusionner([HAUT_1, HAUT_2, GAUCHE])
SOMMETS = [(0, 0), (3, 0), (3, 2), (0, 2)]


def bouts(d, a, b):
    return sorted((round(x, 3), round(y, 3)) for x, y in (C.point(d, a, 0), C.point(d, b, 0)))


def test_un_mur_partage_entre_deux_pieces_n_en_fait_qu_un():
    assert len(MURS) == 2


def test_la_rangee_suit_le_mur_et_se_colle_aux_angles():
    assert bouts(*C.tracer((0.08, 1.7), (2.95, 1.6), MURS, SOMMETS, [], 0.6)) == [(0, 2), (3, 2)]


def test_dans_un_angle_la_direction_choisit_le_mur():
    assert bouts(*C.tracer((0.05, 1.95), (0.3, 0.7), MURS, SOMMETS, [], 0.6)) == [(0, 0.7), (0, 2)]


def test_une_rangee_s_arrete_contre_celle_qui_est_deja_la():
    fenetre = C.coins(0.3, 1.0, math.pi / 2, 2.0, 0.6, C.DEBORD)  # le long du mur de gauche, avant vers +x
    assert max(x for x, _y in fenetre) == pytest.approx(0.62)
    assert bouts(*C.tracer((0.1, 1.7), (2.0, 1.7), MURS, SOMMETS, [fenetre], 0.6)) == [(0.62, 2), (2.0, 2)]


def test_l_angle_cache_le_bout_de_la_premiere_rangee():
    fenetre = {"x": 0.3, "y": 1.0, "angle": math.pi / 2, "l": 2.0, "p": 0.6}
    evier = {"x": 1.31, "y": 1.7, "angle": 0.0, "l": 1.38, "p": 0.6}
    assert C.caches(fenetre, [evier]) == (0.0, pytest.approx(0.62))
    assert C.caches(evier, [fenetre]) == (0.0, 0.0)


def test_elements():
    assert C.elements("to", 4, "bas") == "tooo" and C.elements("tot", 2, "bas") == "to" and C.elements("", 2, "colonne") == "hh"
    assert C.suivant("tv", 1, "bas") == "tp"


def test_identifiant_aller_retour():
    p = {"g": "bas", "l": 1.23449, "p": 0.6, "h": 0.9, "e": "tt", "f": "uni:F0F0ED", "cg": 0.0, "tr": None}
    assert C.lire(C.identifiant(p)) == {"g": "bas", "l": 1.234, "p": 0.6, "h": 0.9, "e": "tt", "f": "uni:F0F0ED"}
    assert C.lire("cloison-1-2") is None


def test_le_plan_est_decoupe_sous_l_evier():
    r = C.morceaux_du_plan(2.0, 0.62, (0.3, 0.0, 0.5, 0.4))
    assert len(r) == 4 and sum(a * b for _x, _y, a, b in r) == pytest.approx(2.0 * 0.62 - 0.5 * 0.4)
    assert C.morceaux_du_plan(2.0, 0.62, (5.0, 0, 0.5, 0.4)) == [(0.0, 0.0, 2.0, 0.62)]


def _surface(rects):
    return sum(l * p for _x, _y, l, p in rects)


def test_un_evier_et_une_plaque_dans_le_meme_plan():
    r = C.morceaux_du_plan(3.0, 0.62, [[0.8, 0.0, 0.5, 0.4, 0.2, 0.0], [-0.8, 0.0, 0.6, 0.5, 0.05, 0.0]])
    assert abs(_surface(r) - (3.0 * 0.62 - 0.2 - 0.3)) < 1e-6
    assert not any(abs(x - 0.8) < l / 2 and abs(y) < p / 2 for x, y, l, p in r)


def test_un_evier_rond_ouvre_un_rond():
    r = C.morceaux_du_plan(2.0, 0.62, [[0.0, 0.0, 0.4, 0.4, 0.2, 0.2]])
    vide = 2.0 * 0.62 - _surface(r)
    assert math.pi * 0.04 < vide < 0.16 * 0.92  # un peu plus que le rond, nettement moins que le carré
    assert any(abs(x - 0.19) < l / 2 and abs(y - 0.19) < p / 2 for x, y, l, p in r)  # le coin reste du bois


def _boite(l, p, z0, z1):
    return [(sx * l / 2, sy * p / 2, z) for sx in (-1, 1) for sy in (-1, 1) for z in (z0, z1)]


def test_l_evier_s_appuie_sur_son_rebord_pas_sur_sa_cuve():
    pts = np.array(_boite(0.5, 0.42, 0.0, 0.2) + _boite(0.62, 0.52, 0.22, 0.228) + _boite(0.03, 0.03, 0.22, 0.68), np.float32)
    z, droit = C.rebord(pts)
    assert abs(z - 0.22) < 1e-4 and not droit
    x0, x1, y0, y1, creux, coin = C.trou_de_la_cuve(pts, z)
    assert abs(x1 - x0 - 0.506) < 1e-3 and abs(y1 - y0 - 0.426) < 1e-3 and abs(creux - 0.22) < 1e-4 and coin < 0.01


def test_une_plaque_plate_se_pose_et_une_cuve_droite_descend():
    plate = np.array(_boite(0.58, 0.5, 0.0, 0.012), np.float32)
    assert C.rebord(plate)[0] == 0 and C.trou_de_la_cuve(plate, 0.0) is None
    cuve = np.array(_boite(0.5, 0.4, 0.0, 0.2), np.float32)
    z, droit = C.rebord(cuve)
    assert droit and abs(z - 0.198) < 1e-4 and C.trou_de_la_cuve(cuve, z, droit)[1] < 0.25
