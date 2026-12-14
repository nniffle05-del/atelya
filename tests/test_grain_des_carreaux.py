"""Le grain d'une vraie matière de la base donné aux carreaux d'un carrelage dessiné (moteur/grain_des_carreaux.py)."""
import numpy as np

from moteur import grain_des_carreaux as g

PX_PAR_M = 500.0


def matiere(cote_px=500, carreau_px=100, joint_px=4, graine=1):
    """Une matière d'essai : des carreaux de 20 cm au grain fin, séparés par des joints sombres (image linéaire)."""
    hasard = np.random.default_rng(graine)
    image = np.full((cote_px, cote_px, 3), 0.30, np.float32)
    image *= (1.0 + 0.10 * hasard.standard_normal((cote_px, cote_px, 1))).astype(np.float32)
    for k in range(0, cote_px, carreau_px):
        image[k:k + joint_px, :, :] = 0.03
        image[:, k:k + joint_px, :] = 0.03
    return np.clip(image, 0.0, 1.0)


def grain(**mots):
    couleur = matiere(**mots)
    return {"couleur": couleur, "px_par_m": PX_PAR_M, "joints": g.joints(couleur, PX_PAR_M)}


def test_les_joints_sont_des_traits_pas_les_taches_du_grain():
    couleur = matiere()
    couleur[150:156, 150:156] = 0.03  # une tache sombre et courte au milieu d'un carreau : du grain, pas un joint
    masque = g.joints(couleur, PX_PAR_M)
    assert masque[2, 250] and masque[250, 2] and masque[100, 250]  # les joints, en long et en large
    assert not masque[153, 153] and not masque[50, 50]
    assert 0.05 < masque.mean() < 0.35


def test_un_morceau_ne_contient_aucun_joint_et_garde_sa_taille_reelle():
    gr = grain()
    fen = g.fenetres(gr, 0.15, 0.15)  # un carreau de 15 cm tient dans un carreau de 20 cm de la base
    assert fen is not None and fen["echelle"] == 1.0 and len(fen["origines"]) >= g.LIBRES_MIN
    l, h = fen["taille"]
    for x, y in fen["origines"].astype(int):
        assert not gr["joints"][y:y + h, x:x + l].any()


def test_un_carreau_plus_grand_que_ceux_de_la_base_prend_un_morceau_agrandi():
    gr = grain()
    fen = g.fenetres(gr, 0.26, 0.26)  # 26 cm : aucun carreau de 20 cm ne le contient ; pris à 0,65 puis agrandi
    assert fen is not None and fen["echelle"] < 1.0
    l, h = fen["taille"]
    assert all(not gr["joints"][y:y + h, x:x + l].any() for x, y in fen["origines"].astype(int))


def test_un_carreau_bien_trop_grand_reste_plat():
    assert g.fenetres(grain(), 0.60, 0.60) is None  # même réduit de moitié, il ne tient dans aucun carreau de la base


def test_une_matiere_sans_joint_se_prend_partout():
    couleur = matiere(joint_px=0)
    gr = {"couleur": couleur, "px_par_m": PX_PAR_M, "joints": np.zeros(couleur.shape[:2], bool)}
    fen = g.fenetres(gr, 0.60, 0.60)
    assert fen is not None and fen["echelle"] == 1.0


def test_le_carreau_garde_sa_couleur_et_prend_les_variations():
    gr = grain()
    fen = g.fenetres(gr, 0.15, 0.15)
    n = 75  # un carreau de 15 cm à 500 pixels par mètre
    oy, ox = (np.mgrid[0:n, 0:n].astype(np.float64) + 0.5) / PX_PAR_M
    orange = np.tile(np.array([0.55, 0.25, 0.12], np.float32), (n, n, 1))
    habille = g.habiller(orange, ox, oy, np.full((n, n), 0.37), gr, fen)
    assert habille.shape == orange.shape
    assert np.allclose(habille.mean(axis=(0, 1)), orange[0, 0], rtol=0.03)  # la couleur moyenne reste celle de la photo
    assert habille[..., 0].std() > 0.02  # mais le carreau n'est plus plat
    # la teinte ne change pas : les trois couleurs varient ensemble
    assert np.allclose(habille[..., 1] / habille[..., 0], 0.25 / 0.55, rtol=1e-3)
    assert habille.min() >= 0.12 * g.VARIATION[0] - 1e-6 and habille.max() <= 0.55 * g.VARIATION[1] + 1e-6


def test_le_meme_tirage_donne_le_meme_morceau_et_deux_tirages_deux_morceaux():
    gr = grain()
    fen = g.fenetres(gr, 0.15, 0.15)
    n = 75
    oy, ox = (np.mgrid[0:n, 0:n].astype(np.float64) + 0.5) / PX_PAR_M
    blanc = np.ones((n, n, 3), np.float32)
    un = g.habiller(blanc, ox, oy, np.full((n, n), 0.37), gr, fen)
    assert np.array_equal(un, g.habiller(blanc, ox, oy, np.full((n, n), 0.37), gr, fen))
    assert not np.allclose(un, g.habiller(blanc, ox, oy, np.full((n, n), 0.81), gr, fen))


def test_la_matiere_dite_se_cherche_dans_la_base(tmp_path):
    from moteur.images import ecrire_image

    dossier = tmp_path / "tomettes"
    dossier.mkdir()
    srgb = (np.clip(matiere(), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    assert ecrire_image(dossier / "couleur.jpg", srgb[:, :, ::-1])
    base = {"tomettes": {"dossier": str(dossier), "taille_image_m": [1.0, 1.0]}}
    gr = g.de_la_base(base, "terre_cuite")
    assert gr is not None and abs(gr["px_par_m"] - 500.0) < 1e-6 and gr["joints"].any()
    assert g.de_la_base(base, "marbre") is None  # pas dans cette base
    assert g.de_la_base(base, None) is None and g.de_la_base(base, "gres") is None and g.de_la_base(None, "terre_cuite") is None
