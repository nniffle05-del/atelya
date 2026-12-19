"""« Modifier » un meuble : séparer ses parties par la couleur, repeindre une partie sans toucher à l'autre ni perdre ses plis."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
import matieres as T  # noqa: E402
import retouches as R  # noqa: E402


def meuble():
    """Un « canapé » bleu avec des plis (clarté qui varie) et un coin de bois."""
    h = np.random.default_rng(1)
    im = np.empty((300, 300, 3), np.float32)
    plis = 0.75 + 0.25 * np.sin(np.linspace(0, 25, 300))[None, :, None]
    im[:] = np.array([0.15, 0.3, 0.5], np.float32) * plis
    im[:60, :60] = (0.65, 0.42, 0.25)
    return np.clip(im + h.normal(0, 0.005, im.shape), 0, 1).astype(np.float32)


def zone_du_tissu(im, couleur):
    c, p = R.couleurs_types(R.lab(im).reshape(-1, 3))
    g = R.parties(c)
    assert g.max() == 1
    return R.zone(c, g, p, int(np.argmax(np.bincount(g, weights=p))), couleur)


def test_aller_retour_des_couleurs():
    a = np.random.default_rng(0).random((50, 50, 3)).astype(np.float32)
    assert np.abs(R.rgb(R.lab(a)) - a).max() < 1e-3


def test_le_tissu_change_le_bois_reste_et_les_plis_aussi():
    im = meuble()
    voulu = (0.8, 0.72, 0.6)
    r = R.repeindre(im, [zone_du_tissu(im, voulu)])
    assert np.abs(r[:55, :55] - im[:55, :55]).max() < 1e-3
    tissu, avant = R.lab(r[100:]), R.lab(im[100:])
    assert np.abs(np.median(tissu[..., 1:], (0, 1)) - R.lab(np.array(voulu))[1:]).max() < 6
    assert np.corrcoef(tissu[..., 0].ravel(), avant[..., 0].ravel())[0, 1] > 0.95
    assert tissu[..., 0].std() > 2


def test_sans_retouche_rien_ne_bouge():
    im = meuble()
    assert np.array_equal(R.repeindre(im, []), im)


def test_un_meuble_d_une_seule_couleur_n_a_qu_une_partie():
    im = np.clip(0.5 + np.random.default_rng(2).normal(0, 0.01, (200, 200, 3)), 0, 1)
    c, _p = R.couleurs_types(R.lab(im).reshape(-1, 3))
    assert R.parties(c).max() == 0


def test_les_couleurs_de_la_photo_trouvent_les_deux_parties():
    c = R.couleurs_du_meuble(meuble().reshape(-1, 3))
    assert len(c) == 2 and c[0]["couleur"][2] > c[0]["couleur"][0] and c[1]["couleur"][0] > c[1]["couleur"][2]


def carre(cote_m=0.5):
    """Un panneau vertical de 50 cm, déplié sur toute l'image."""
    uv = np.array([[[0, 0], [1, 0], [1, 1]], [[0, 0], [1, 1], [0, 1]]], np.float32) * 0.999
    xyz = np.stack([uv[..., 0] * cote_m, 0 * uv[..., 0], uv[..., 1] * cote_m], -1)
    return T.etaler(uv, xyz, 256)


def test_chaque_point_de_l_image_retrouve_sa_place_sur_le_meuble():
    c = carre()
    assert c["plein"].mean() > 0.99 and (c["axe"][c["plein"]] == 1).all()
    assert abs(np.median(c["pas"]) - 0.5 / 256) < 1e-4
    y, x = np.mgrid[:256, :256]
    assert np.abs(c["place"][..., 0] - (x + 0.5) * 0.5 / 256)[c["plein"]].max() < 0.005
    assert np.abs(c["place"][..., 2] - (y + 0.5) * 0.5 / 256)[c["plein"]].max() < 0.005


def test_les_matieres_se_dessinent_sans_deborder():
    c = carre()
    choisis = np.zeros((256, 256), bool)
    choisis[:, :128] = True
    for sorte in T.SORTES:
        clarte, haut, _t, brille = T.dessiner(sorte, c, choisis)
        pentes = T.relief(sorte, c, haut, choisis)
        for m in (clarte, haut, brille, pentes):
            assert np.isfinite(m).all() and not m[:, 128:].any()
        assert 0.2 < np.abs(clarte[:, :128]).mean() < 8
        assert np.abs(pentes).max() <= T.SORTES[sorte]["relief"] + 1e-6
