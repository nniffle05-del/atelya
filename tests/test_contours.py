"""Les contours des meubles sur la photo : fidèles à la découpe, honnêtes quand ils sont incomplets, et le bon meuble sous le clic."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
import contours as C  # noqa: E402


def masque(*rectangles):
    m = np.zeros((200, 300), bool)
    for x0, y0, x1, y1 in rectangles:
        m[y0:y1, x0:x1] = True
    return m


def test_un_morceau_net_plusieurs_incomplet_sans_decoupe_un_rectangle():
    o = {"numero": 1, "boite": [10, 10, 110, 90]}
    net = C.contour(o, masque((10, 10, 110, 90)))
    assert net["etat"] == "net" and abs(C.aire(net["lignes"][0]) - 99 * 79) < 5
    assert C.contour(o, masque((10, 10, 60, 90), (80, 10, 110, 90)))["etat"] == "incomplet"
    assert C.contour({**o, "cache_par": {"sorte": "chaise"}}, masque((10, 10, 110, 90)))["etat"] == "incomplet"
    assert C.contour(o, masque((10, 10, 110, 90), (200, 150, 203, 153)))["etat"] == "net"  # une poussière ne compte pas
    sans = C.contour(o, None)
    assert sans["etat"] == "rectangle" and sans["lignes"][0][2] == [110.0, 90.0]


def test_le_plus_petit_contour_gagne_et_le_rectangle_passe_apres():
    grand = {**C.contour({"numero": 1, "boite": [0, 0, 200, 150]}, masque((0, 0, 200, 150)))}
    petit = {**C.contour({"numero": 2, "boite": [50, 50, 80, 80]}, masque((50, 50, 80, 80)))}
    rect = {**C.contour({"numero": 3, "boite": [60, 60, 70, 70]}, None)}
    liste = [grand, petit, rect]
    assert [c["numero"] for c in C.sous_le_point(liste, 65, 65)] == [2, 1, 3]
    assert [c["numero"] for c in C.sous_le_point(liste, 150, 100)] == [1]
    assert C.sous_le_point(liste, 250, 180) == []


def test_le_meme_meuble_garde_sa_teinte():
    v = [["photo-01", 4], ["photo-02", 7]]
    t = C.teintes({"photo-01": [{"numero": 4, "categorie": "chaise", "vues": v}, {"numero": 5, "categorie": "lit"}, {"numero": 6}],
                   "photo-02": [{"numero": 7, "categorie": "chaise", "vues": v}]})
    assert t[("photo-01", 4)] == t[("photo-02", 7)] != t[("photo-01", 5)] and ("photo-01", 6) not in t
