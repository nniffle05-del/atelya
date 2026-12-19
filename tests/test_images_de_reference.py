"""Les images découpées d'un meuble pour la recherche par image : la bonne d'abord, et un fond vraiment blanc."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
from references import sur_fond_blanc  # noqa: E402
from vues_du_meuble import images_de_reference, nom_de_reference  # noqa: E402


def test_le_meuble_seul_et_entier_passe_devant(tmp_path):
    vues = [("photo-01", {"numero": 4, "entier": False}), ("photo-02", {"numero": 5, "entier": True}),
            ("photo-03", {"numero": 9, "entier": True}), ("photo-04", {"numero": 1, "entier": True})]
    for photo, k, seul in (("photo-01", 4, True), ("photo-02", 5, False), ("photo-03", 9, True)):
        (tmp_path / nom_de_reference(photo, k, seul)).write_bytes(b"x")
    r = images_de_reference(vues, tmp_path)
    assert [(p, s) for p, _f, s in r] == [("photo-03", True), ("photo-01", True), ("photo-02", False)]  # photo-04 : pas d'image
    assert images_de_reference(vues, tmp_path / "absent") == []


def test_fond_blanc():
    im = np.zeros((4, 4, 4), np.uint8)
    im[:2] = (10, 20, 30, 255)
    r = sur_fond_blanc(im)
    assert (r[:2] == (10, 20, 30)).all() and (r[2:] == 255).all()
