"""Le carrelage recopié de la photo (moteur/motif_photo.py, semaine en autonomie, 1/12/2026)."""
import numpy as np
import pytest

from moteur import motif_photo as mp

R = mp.RESOLUTION_M
TEINTES = [(235, 232, 225), (150, 150, 150), (210, 170, 60)]


def _sol(famille, pas_m, angle_deg, etirement, poids, graine=3, H=450, W=650):
    """Un sol carrelé fabriqué, vu de dessus : pose, carreaux tirés au hasard dans trois couleurs, joints gris, dégradé de
    lumière, bruit ; tourné de `angle_deg` et étiré de `etirement` (une mise à plat approchée)."""
    rng = np.random.default_rng(graine)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    a = np.radians(angle_deg)
    X, Y = xx * R, yy * R
    X, Y = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
    X = X * etirement
    if famille == "carres":
        A, B = X / pas_m, Y / pas_m
    else:
        B = Y / (pas_m * np.sqrt(3) / 2)
        A = X / pas_m - 0.5 * B
    classe, ci, cj, d = mp.poser(famille, A + 0.37, B + 0.21)
    tirage = rng.random(5000)[(ci * 131 + cj * 7 + classe) % 5000]
    sol = np.asarray(TEINTES, float)[np.searchsorted(np.cumsum(poids) / np.sum(poids), tirage)]
    sol[d * pas_m < 0.002] = (95, 95, 95)
    sol *= (0.6 + 0.6 * xx / W)[..., None]
    return np.clip(sol + rng.normal(0, 5, sol.shape), 0, 255).astype(np.uint8)


def _couleurs(mesure):
    return [tuple(int(v) for v in mp._srgb(np.asarray(c, np.float32))) for p in mesure["palettes"].values() for c, _ in p]


def test_des_carres_melanges_sont_retrouves_avec_leurs_trois_couleurs():
    m = mp.motif_d_une_vue(_sol("carres", 0.15, 4, 1.0, [5, 3, 2]), np.ones((450, 650), bool))
    assert m is not None and m["famille"] == "carres" and m["sorte_reseau"] == "carre"
    assert all(abs(p - 0.15) < 0.005 for p in m["pas_m"])
    assert m["note"] >= mp.NOTE_MIN and m["ajustement"] >= mp.FAMILLE_MIN
    couleurs = _couleurs(m)
    for vraie in ((235, 232, 225), (150, 150, 150), (210, 170, 60)):  # lumière retirée : à quelques niveaux près
        assert min(max(abs(a - b) for a, b in zip(c, vraie)) for c in couleurs) < 25, (vraie, couleurs)


def test_des_cubes_deformes_par_la_mise_a_plat_sont_reconnus_et_redessines_reguliers():
    m = mp.motif_d_une_vue(_sol("cubes", 0.24, -8, 1.12, [6, 3, 1]), np.ones((450, 650), bool))
    assert m is not None and m["sorte_reseau"] == "triangle" and m["famille"] in ("cubes", "cubes_inverses")
    assert len(m["palettes"]) == 3  # trois losanges par cube
    f = mp.fiche(m)
    longueurs = [float(np.hypot(*p)) for p in f["pas"]]
    assert abs(longueurs[0] - longueurs[1]) < 1e-6 and 0.20 < longueurs[0] < 0.28  # pose régulière, à la taille mesurée
    angles = [np.degrees(np.arctan2(p[1], p[0])) % 30.0 for p in f["pas"]]
    assert all(min(a, 30 - a) < 0.5 for a in angles)  # remise d'équerre avec les murs


def test_un_sol_uni_n_a_pas_de_motif():
    rng = np.random.default_rng(1)
    uni = np.clip(np.full((400, 600, 3), 200.0) + rng.normal(0, 6, (400, 600, 3)), 0, 255).astype(np.uint8)
    assert mp.motif_d_une_vue(uni, np.ones((400, 600), bool)) is None
    assert mp.motif([(uni, np.ones((400, 600), bool), "photo-01")])["retenu"] is None


def test_la_matiere_dessinee_est_carree_et_se_repete_sans_couture():
    m = mp.motif_d_une_vue(_sol("carres", 0.15, 4, 1.0, [5, 3, 2]), np.ones((450, 650), bool))
    f = mp.fiche(m, couleur_photo=(0.5, 0.5, 0.5))
    d = mp.dessiner(f)
    assert d and mp.COTE_MIN_M <= d["taille_m"] <= mp.COTE_MAX_M
    c = d["couleur"].astype(int)
    assert c.shape[0] == c.shape[1] == int(round(d["taille_m"] * mp.PX_PAR_M))
    # sans couture : les joints (colonnes et lignes les plus sombres) continuent d'un bord à l'autre avec le même pas
    pas_px = float(np.hypot(*f["pas"][0])) * mp.PX_PAR_M
    for profil in (c.mean(axis=(0, 2)), c.mean(axis=(1, 2))):
        sombre = profil < profil.mean() - 2 * profil.std()
        depart = int(np.argmin(sombre))  # une colonne claire : on fait le tour de l'image à partir d'elle
        sombre = np.roll(sombre, -depart)
        debuts = np.nonzero(sombre & ~np.roll(sombre, 1))[0]
        fins = np.nonzero(sombre & ~np.roll(sombre, -1))[0]
        centres = (debuts + fins) / 2.0
        assert len(centres) >= 4
        ecarts = np.diff(np.concatenate([centres, [centres[0] + len(profil)]]))  # le dernier écart passe par le bord
        assert np.all(np.abs(ecarts - pas_px) < 0.08 * pas_px + 3), ecarts
    assert mp.nom(f).startswith(mp.PREFIXE) and mp.nom(f) == mp.nom(dict(f))


def test_le_format_et_l_habillage_connaissent_le_carrelage_recopie():
    from moteur.habillage import matiere_d_un_sol
    from moteur.logement import Sol
    from moteur.matieres import sorte

    m = mp.motif_d_une_vue(_sol("carres", 0.15, 4, 1.0, [5, 3, 2]), np.ones((450, 650), bool))
    fiche = mp.fiche(m)
    sol = Sol(matiere="carrelage_photo", motif=fiche, statut="estime", source="photos", sens=0.0)
    assert matiere_d_un_sol(sol) == mp.nom(fiche) and sorte(mp.nom(fiche)) == "carrelage"
    with pytest.raises(ValueError):
        Sol(matiere="carrelage_photo", statut="estime", source="photos")


def test_une_faience_dite_du_meme_dessin_prend_le_motif_du_sol():
    from moteur.reconnaitre_sols import motifs_aux_faiences

    m = mp.motif_d_une_vue(_sol("carres", 0.15, 4, 1.0, [5, 3, 2]), np.ones((450, 650), bool))
    fiche = {**mp.fiche(m), "famille": "cubes"}
    credence = {"de": [0, 0], "a": [2, 0], "bas": 0.9, "haut": 1.5, "matiere": "carrelage_sur_mesure", "carrelage": {"x": 1},
                "statut": "estime", "source": "photos (faience dite « cubes blancs, gris et ocre » sur photo-05)"}
    autre = {**credence, "source": "photos (faience dite « blanche, carreaux métro » sur photo-06)"}
    dite = {**credence, "statut": "mesure"}  # dite par une personne : jamais remplacée
    logement = {"pieces": [{"id": "cuisine_1", "sol": {"matiere": "carrelage_photo", "motif": fiche},
                            "zones_sol": [], "revetements": [credence, autre, dite]}]}
    assert motifs_aux_faiences(logement) == 1
    r = logement["pieces"][0]["revetements"]
    assert r[0]["matiere"] == "carrelage_photo" and r[0]["motif"] == fiche and "carrelage" not in r[0]
    assert r[1]["matiere"] == "carrelage_sur_mesure" and r[2]["matiere"] == "carrelage_sur_mesure"


def test_un_mur_mis_a_plat_se_lit_depuis_la_piece():
    # un mur à 3 m devant l'appareil, le long de l'axe y : ses points de gauche sur la photo viennent en premier
    cam = [0.0, 0.0, 1.5, 0.0, 0.0, 600.0, 600.0, 400.0]
    photo = np.zeros((800, 1200, 3), np.uint8)
    photo[:, :600] = (200, 30, 30)  # moitié gauche de la photo rouge
    for de, a in (((3.0, -1.0), (3.0, 1.0)), ((3.0, 1.0), (3.0, -1.0))):
        image, vu = mp.mur_a_plat(photo, cam, de, a, 1.0, 2.0)
        assert vu.mean() > 0.9
        assert image[5, image.shape[1] // 2, 0] < 50 or image[5, image.shape[1] // 2, 0] > 150
        gauche, droite = image[: image.shape[0] // 3].mean(), image[-image.shape[0] // 3:].mean()
        assert image[: image.shape[0] // 3, :, 0].mean() > 150 and image[-image.shape[0] // 3:, :, 0].mean() < 50, (gauche, droite)
