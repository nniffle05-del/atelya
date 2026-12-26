"""LES ORNEMENTS POSÉS SEULS (moteur/ornements.py, 26/12/2026) : chacun tient dans son rectangle et sort du mur, jamais dedans."""
import math

import pytest

from moteur import ornements as orn


@pytest.mark.parametrize("genre", orn.ORNEMENTS)
def test_un_ornement_tient_dans_son_rectangle(genre):
    hauteur_de = orn.ORNEMENTS[genre][0]
    n = 60
    h = [[hauteur_de(i / n, j / n) for j in range(n + 1)] for i in range(n + 1)]
    assert all(-1e-9 <= v <= 1 + 1e-9 for rang in h for v in rang) and max(map(max, h)) > 0.8
    assert max(max(h[0]), max(h[-1]), max(r[0] for r in h), max(r[-1] for r in h)) < 0.12  # rien n'est coupé net à son bord
    assert 0.08 < sum(v > 0.05 for rang in h for v in rang) / (n + 1) ** 2 < 0.95


@pytest.mark.parametrize("genre", [*orn.ORNEMENTS, ["00100", "01910", "19991", "01910", "00100"]])
def test_les_faces_d_un_ornement(genre):
    faces = orn.ornement(genre, 0.40)
    large, haut, relief = orn.taille(genre, 0.40)
    points = [p for f in faces for p in f]
    assert 100 < len(faces) < 15000
    assert all(-1e-9 <= u <= large + 1e-9 and -1e-9 <= v <= haut + 1e-9 for u, v, _ in points)
    assert min(w for *_, w in points) == pytest.approx(-orn.ENFONCE) and 0.8 * relief < max(w for *_, w in points) <= relief
    for f in faces[::97]:  # elles regardent celui qui est dans la pièce
        (a, b, c) = f[:3]
        assert (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0


def test_entre_deux_tours_d_une_volute_le_creux_ne_va_pas_jusqu_au_mur():
    places = [(r * math.cos(a), r * math.sin(a)) for r in (0.1, 0.2, 0.3, 0.36) for a in [math.pi * k / 24 for k in range(48)]]
    for sens in (1, -1):
        assert min(orn._volute(0.5 + u, 0.5 + v, (0.5, 0.5), 1.0, sens) for u, v in places) > 0.3
    assert orn._volute(1.6, 0.5, (0.5, 0.5), 1.0, 1) == 0.0  # dehors, le mur
