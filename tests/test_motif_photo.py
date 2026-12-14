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


def _tomettes(taille=0.2):
    return {"famille": "carres", "rapport": 1.0, "pas": [[taille, 0.0], [0.0, taille]], "joint_m": 0.008,
            "palettes": {"1": [[[190, 120, 90], 0.34], [[150, 95, 70], 0.33], [[110, 70, 55], 0.33]]}, "joint": [200, 190, 180]}


def test_le_tirage_des_carreaux_est_mele_et_se_repete_avec_l_image():
    """14/12/2026 : l'ancien tirage donnait presque le même ton à tous les carreaux d'une rangée."""
    pas, cote = mp.cote_de_l_image([0.2, 0.0], [0.0, 0.2])
    n = int(round(cote / 0.2))
    assert n >= 7  # l'image porte assez de carreaux pour ne pas se répéter à vue d'œil
    cj, ci = np.mgrid[-n:2 * n, -n:2 * n]
    t = mp.tirage_des_carreaux(ci, cj, np.ones_like(ci), pas, cote)
    assert t.min() >= 0.0 and t.max() < 1.0
    milieu = t[n:2 * n, n:2 * n]
    # le même carreau d'une image à la suivante, dans les deux sens : même tirage (pas de couture)
    assert np.array_equal(milieu, t[:n, n:2 * n]) and np.array_equal(milieu, t[n:2 * n, 2 * n:]) and np.array_equal(milieu, t[2 * n:, :n])
    assert len(np.unique(milieu)) == n * n  # chaque carreau de l'image a le sien
    # ni rangée ni colonne d'un seul ton : dans chaque rangée, le tirage va du bas au haut
    assert (milieu.max(axis=1) - milieu.min(axis=1)).min() > 0.4 and (milieu.max(axis=0) - milieu.min(axis=0)).min() > 0.4
    assert abs(np.corrcoef(milieu[:, :-1].ravel(), milieu[:, 1:].ravel())[0, 1]) < 0.35  # deux voisins sans lien
    # des hexagones : la couture tient aussi avec des pas en biais
    pas6, cote6 = mp.cote_de_l_image([0.2, 0.0], [0.1, 0.1732])
    P = np.asarray(pas6)
    M = np.rint(cote6 * np.linalg.inv(P)).astype(int)
    ci6, cj6 = np.meshgrid(np.arange(-5, 6), np.arange(-5, 6))
    un = mp.tirage_des_carreaux(ci6, cj6, np.ones_like(ci6), pas6, cote6)
    for ligne in M:  # décalé d'un côté entier de l'image : le même carreau
        assert np.allclose(un, mp.tirage_des_carreaux(ci6 + ligne[0], cj6 + ligne[1], np.ones_like(ci6), pas6, cote6))


def test_le_grain_de_la_base_habille_les_carreaux_sans_changer_leur_couleur():
    from moteur import grain_des_carreaux as g

    hasard = np.random.default_rng(3)
    cote_px = 1000  # une matière d'essai de 2 m : des carreaux de 25 cm au grain marqué, des joints sombres
    image = np.full((cote_px, cote_px, 3), 0.30, np.float32) * (1.0 + 0.25 * hasard.standard_normal((cote_px, cote_px, 1))).astype(np.float32)
    image = np.clip(image, 0.02, 1.0)
    for k in range(0, cote_px, 125):
        image[k:k + 4] = 0.01
        image[:, k:k + 4] = 0.01
    grain = {"couleur": image, "px_par_m": 500.0, "joints": g.joints(image, 500.0), "nom": "essai"}
    f = _tomettes()
    plat, habille = mp.dessiner(f, px_par_m=300), mp.dessiner(f, px_par_m=300, grain=grain)
    assert plat["taille_m"] == habille["taille_m"] and plat["couleur"].shape == habille["couleur"].shape
    assert np.array_equal(plat["relief"], habille["relief"]) and np.array_equal(plat["brillance"], habille["brillance"])
    a, b = plat["couleur"].astype(float), habille["couleur"].astype(float)
    assert np.abs(a.mean(axis=(0, 1)) - b.mean(axis=(0, 1))).max() < 6.0  # la couleur d'ensemble reste celle de la photo
    carreau = (slice(12, 48), slice(12, 48))  # l'intérieur du premier carreau (20 cm = 60 pixels)
    assert a[carreau].std(axis=(0, 1)).max() < 1.5 and b[carreau].std(axis=(0, 1)).max() > 4.0  # plat avant, du grain après
    # sans couture : le bord droit continue le bord gauche comme deux colonnes voisines se continuent
    saut = lambda x, y: float(np.abs(x - y).mean())  # noqa: E731
    assert saut(b[:, -1], b[:, 0]) < 2.0 * saut(b[:, 30], b[:, 31]) + 3.0
    # un carreau bien plus grand que ceux de la base reste plat, et la fiche sans grain ne change pas
    grand = mp.dessiner(_tomettes(0.8), px_par_m=150, grain=grain)
    assert np.array_equal(grand["couleur"], mp.dessiner(_tomettes(0.8), px_par_m=150)["couleur"])


def test_la_matiere_ecrite_prend_son_grain_dans_la_bibliotheque(tmp_path):
    import json

    from moteur.images import ecrire_image

    hasard = np.random.default_rng(5)
    image = np.clip(120 + 40 * hasard.standard_normal((600, 600, 1)), 20, 255).astype(np.uint8).repeat(3, axis=2)
    for k in range(0, 600, 150):
        image[k:k + 4] = 8
        image[:, k:k + 4] = 8
    base = tmp_path / "base"
    (base / "tomettes").mkdir(parents=True)
    assert ecrire_image(base / "tomettes" / "couleur.jpg", image)
    (base / "matieres.json").write_text(json.dumps({"tomettes": {"taille_image_m": [1.2, 1.2]}}), encoding="utf-8")
    f = {**_tomettes(), "matiere": "terre_cuite"}
    ecrite = mp.ecrire(f, tmp_path / "sur-mesure", base)
    assert "tomettes" in ecrite["source"] and ecrite["motif"]["matiere"] == "terre_cuite" and ecrite["taille_image_m"][0] >= mp.COTE_MIN_M
    plate = mp.ecrire(_tomettes(), tmp_path / "sur-mesure", base)
    assert plate["identifiant"] != ecrite["identifiant"] and "grain" not in plate["source"]
    sans_base = mp.ecrire(f, tmp_path / "ailleurs", None)  # sans la base (Mac, tests) : le carreau plat, sans plantage
    assert sans_base["identifiant"] == ecrite["identifiant"] and "grain" not in sans_base["source"]
