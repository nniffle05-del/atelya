"""La vraie vue par les fenêtres, tirée des photos du client (moteur/vue_dehors.py, cinématique étape 5)."""
import numpy as np

from moteur import pellicule_unreal, photographe
from moteur import vue_dehors as vd


def _logement():
    """Deux pièces côte à côte (4 × 3 m et 3 × 3 m) : fenêtre au sud de la première, porte-fenêtre à l'ouest ; la seconde a une
    fenêtre au sud ; un mur plein entre les deux (sans porte)."""
    return {
        "hauteur_sous_plafond": 2.5,
        "murs": [
            {"id": "S1", "debut": [0, 0], "fin": [4, 0], "epaisseur": 0.2},
            {"id": "S2", "debut": [4, 0], "fin": [7, 0], "epaisseur": 0.2},
            {"id": "E", "debut": [7, 0], "fin": [7, 3], "epaisseur": 0.2},
            {"id": "N", "debut": [7, 3], "fin": [0, 3], "epaisseur": 0.2},
            {"id": "O", "debut": [0, 3], "fin": [0, 0], "epaisseur": 0.2},
            {"id": "C", "debut": [4, 0], "fin": [4, 3], "epaisseur": 0.1},
        ],
        "ouvertures": [
            {"id": "F1", "type": "fenetre", "mur": "S1", "position": 1.0, "largeur": 1.6, "hauteur": 1.3, "allege": 0.9},
            {"id": "F2", "type": "porte_fenetre", "mur": "O", "position": 0.8, "largeur": 1.4, "hauteur": 2.1, "allege": 0.0},
            {"id": "F3", "type": "fenetre", "mur": "S2", "position": 1.0, "largeur": 1.0, "hauteur": 1.3, "allege": 0.9},
        ],
        "pieces": [{"id": "a", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]},
                   {"id": "b", "contour": [[4, 0], [7, 0], [7, 3], [4, 3]]}],
    }


def test_ouvertures_normale_vers_le_dehors():
    o = {x["id"]: x for x in vd.ouvertures_vitrees(_logement())}
    assert set(o) == {"F1", "F2", "F3"}
    assert np.allclose(o["F1"]["n"], [0, -1])  # sud : dehors vers -y
    assert np.allclose(o["F2"]["n"], [-1, 0])  # ouest : dehors vers -x
    assert o["F1"]["z0"] == 0.9 and abs(o["F1"]["z1"] - 2.2) < 1e-9


def test_facades_une_par_cote_et_coin_de_rue():
    fs = {f["id"]: f for f in vd.facades(_logement(), {"facade-sud": 20.0, "facade-ouest": 30.0})}
    assert set(fs) == {"facade-sud", "facade-ouest"}
    sud, ouest = fs["facade-sud"], fs["facade-ouest"]
    assert sorted(sud["fenetres"]) == ["F1", "F3"]
    assert abs(sud["decalage"] - (0.1 + 20.0)) < 1e-9  # plan y = -20,1 : face extérieure du mur + 20 m
    # la toile ouest s'arrête au coin, sur la toile sud (y ≥ -20,1) ; la toile sud s'arrête sur la toile ouest (x ≥ -30,1)
    assert abs(ouest["u0"] - (-20.1)) < 1e-6
    coin_sud = sud["n"] * sud["decalage"] + sud["u"] * sud["u0"]
    coin_sud2 = sud["n"] * sud["decalage"] + sud["u"] * sud["u1"]
    assert abs(min(coin_sud[0], coin_sud2[0]) - (-30.1)) < 1e-6


def _camera_piece_a():
    # au milieu de la pièce a, à 1,5 m, face au sud (cap -90°), focale 500 px pour une photo 1000 × 700
    return [2.0, 2.2, 1.5, -90.0, 0.0, 500.0, 500.0, 350.0]


def test_masque_fenetre_vue_et_mur_qui_cache():
    log = _logement()
    ouv = vd.ouvertures_vitrees(log)
    murs = vd.murs_et_trous(log)
    vue, total = vd.masque_fenetres(_camera_piece_a(), (1000, 700), ouv, murs)
    assert vue.sum() > 20000  # la fenêtre F1 en face
    # le montant du milieu de la vraie fenêtre (x = 1,8 m, vu à droite du centre : u ≈ 500 + 500 × 0,2 / 2,2 ≈ 545) est retiré
    assert vue[:, 538:552].sum() == 0
    assert total[:, 538:552].sum() > 0
    # F3 (pièce b) est derrière la cloison C : jamais vue depuis la pièce a, même en regardant vers elle
    cam_vers_f3 = [2.0, 2.2, 1.5, -40.0, 0.0, 500.0, 500.0, 350.0]
    ouv_f3 = [o for o in ouv if o["id"] == "F3"]
    sans_murs, _ = vd.masque_fenetres(cam_vers_f3, (1000, 700), ouv_f3, None)
    avec_murs, _ = vd.masque_fenetres(cam_vers_f3, (1000, 700), ouv_f3, murs)
    assert sans_murs.sum() > 0 and avec_murs.sum() == 0


def test_meubles_devant_la_fenetre_ecartes():
    log = _logement()
    ouv = vd.ouvertures_vitrees(log)
    vue, _ = vd.masque_fenetres(_camera_piece_a(), (1000, 700), ouv, None, caches=[[300, 300, 700, 700]])
    assert vue[300:, 300:700].sum() == 0 and vue.sum() > 0


def test_couleur_avant_pellicule_retrouve_l_affichage():
    cible = np.array([[0.4, 0.6, 0.3], [0.9, 0.92, 0.95], [0.85, 0.7, 0.6], [0.5, 0.5, 0.5], [0.95, 0.95, 0.95]])
    e = vd.couleur_avant_pellicule(cible)
    affiche = pellicule_unreal.affiche(e, photographe.PELLICULE, **photographe.PELLICULE_COULEURS)
    assert np.abs(affiche - cible).max() < 1.0 / 255
    assert (e <= vd.FORCE_TOILE).all()  # tient dans l'image de la toile


def test_composer_une_photo_uniforme():
    log = _logement()
    ouv = vd.ouvertures_vitrees(log)
    image = np.full((700, 1000, 3), 200, np.uint8)
    image[:, :, 1] = 180  # mur et dehors un peu rosés : la teinte du mur est neutralisée
    ph = vd.preparer_photo(image, _camera_piece_a(), ouv, "bonne", vd.murs_et_trous(log), ecart_px=1.0)
    assert ph is not None
    ph["nom"] = "p"
    sud = next(f for f in vd.facades(log, 15.0) if f["id"] == "facade-sud")
    r = vd.composer(sud, [ph], pas=0.1, remplir=False)
    a = r["rvba"][..., 3]
    assert 0 < r["couverte"] < 0.2 and r["parts"] == {"p": 1.0}
    pleins = r["rvba"][a == 255][:, :3].astype(float)
    assert len(pleins) > 50
    assert np.ptp(pleins.mean(0)) < 2.0  # gris neutre
    assert (a == 0).mean() > 0.5  # sans remplissage : rien loin de ce que la photo voit
    # avec remplissage (défaut) : toute la toile est pleine, prolongée de la couleur vue (jamais de noir au bout)
    plein = vd.composer(sud, [ph], pas=0.1)["rvba"]
    assert (plein[..., 3] == 255).all()
    assert plein[..., :3].min() >= pleins.min() - 3


def test_vers_unreal_repere():
    sud = next(f for f in vd.facades(_logement(), 15.0) if f["id"] == "facade-sud")
    u = vd.vers_unreal(sud)
    assert abs(u["coin"][1] - 100 * 15.1) < 1e-6  # y d'Atelya = -15,1 m -> Y d'Unreal = +1510 cm
    assert abs(u["coin"][2] - 100 * vd.Z_HAUT_M) < 1e-6
    assert u["axe_v"] == [0.0, 0.0, -1.0]
    assert np.allclose(u["normale_vers_logement"], [0, -1, 0])  # vers +y d'Atelya = -Y d'Unreal


def _balcon_sud():
    """Balcon de 1,5 m devant la façade sud de la pièce a (garde-corps vitré au bord, mur de côté à l'est)."""
    return {"id": "b1", "statut": "mesure", "source": "test", "contour": [[0.5, -0.1], [3.5, -0.1], [3.5, -1.6], [0.5, -1.6]],
            "garde_corps": {"cotes": [[[3.5, -1.6], [0.5, -1.6]], [[0.5, -1.6], [0.5, -0.1]]], "hauteur": 1.0, "genre": "verre"},
            "joues": [[[3.5, -0.1], [3.5, -1.6]]]}


def test_balcon_dans_le_format():
    from moteur.logement import Logement
    log = {**_logement(), "schema": "logement/0.1", "projet_id": "t"}
    for m in log["murs"]:
        m.update(statut="mesure", source="test")
    for o in log["ouvertures"]:
        o.update(statut="mesure", source="test")
    for p in log["pieces"]:
        p.update(statut="mesure", source="test", nom=p["id"])
    Logement.model_validate({**log, "balcons": [_balcon_sud()]})
    dedans = {**_balcon_sud(), "contour": [[1, 1], [2, 1], [2, 2], [1, 2]]}
    try:
        Logement.model_validate({**log, "balcons": [dedans]})
        assert False, "un balcon dans une pièce doit être refusé"
    except ValueError as e:
        assert "est dans la pièce" in str(e)


def test_balcon_retire_de_la_vue_sauf_a_travers_le_verre():
    log = _logement()
    ouv = vd.ouvertures_vitrees(log)
    cam = [2.0, 0.6, 1.5, -90.0, -20.0, 500.0, 500.0, 350.0]  # contre la fenêtre sud, en regardant vers le bas
    sans, _ = vd.masque_fenetres(cam, (1000, 700), ouv, None)
    avec, _ = vd.masque_fenetres(cam, (1000, 700), ouv, None, balcons=[_balcon_sud()])
    assert avec.sum() < sans.sum()  # le sol du balcon est retiré
    # rayon horizontal à 1,5 m : passe au-dessus du garde-corps vitré, ne touche rien ; rayon qui plonge : touche la dalle
    d = np.array([[0.0, -1.0, 0.0], [0.0, -1.0, -1.0]])
    t = vd.touche_un_balcon(np.array([2.0, 0.6, 1.5]), d, [_balcon_sud()])
    assert list(t) == [False, True]
    # un garde-corps PLEIN cache ce qui est derrière lui ; le verre non
    rasant = np.array([[0.0, -1.0, -0.4]])  # passe le bord du balcon (y = -1,6) à 0,0 m : sous le haut du garde-corps
    plein = {**_balcon_sud(), "garde_corps": {**_balcon_sud()["garde_corps"], "genre": "plein"},
             "contour": [[0.5, -0.1], [3.5, -0.1], [3.5, -0.2], [0.5, -0.2]]}
    plein["garde_corps"]["cotes"] = [[[3.5, -1.6], [0.5, -1.6]]]
    verre = {**plein, "garde_corps": {**plein["garde_corps"], "genre": "verre"}}
    assert vd.touche_un_balcon(np.array([2.0, 2.2, 1.5]), rasant, [plein])[0]
    assert not vd.touche_un_balcon(np.array([2.0, 2.2, 1.5]), rasant, [verre])[0]


def test_rue_au_pied_de_la_facade():
    toiles = vd.facades(_logement(), {"facade-sud": 20.0, "facade-ouest": 30.0})
    rues = {r["id"]: r for r in vd.rues(toiles)}
    sud = rues["rue-sud"]
    assert sud["genre"] == "rue" and abs(sud["origine"][2] - vd.Z_BAS_M) < 1e-9
    assert abs(sud["longueur_v"] - 20.0) < 1e-9  # de notre façade jusqu'aux immeubles d'en face
    P, L, H = vd.points_toile(sud, 0.5)
    assert np.allclose(P[..., 2], vd.Z_BAS_M) and P[..., 1].max() < -0.1 and P[..., 1].min() > -20.2
    u = vd.vers_unreal(sud)
    assert u["normale_vers_logement"] == [0.0, -0.0, 1.0] or np.allclose(u["normale_vers_logement"], [0, 0, 1])


def test_decor_qui_suit_la_rue():
    """Côté sud mesuré à deux distances (étape 6) : une toile droite par endroit mesuré, un pan en biais entre les deux ; le
    coin de rue ne coupe que le bout tourné vers l'autre côté."""
    log = _logement()
    marches = {"facade-sud": [{"u0": -12.0, "u1": -8.0, "distance_m": 15.0}, {"u0": -2.0, "u1": 2.0, "distance_m": 40.0}]}
    fs = vd.facades(log, {"facade-ouest": 30.0}, marches)
    sud = [f for f in fs if f.get("cote") == "facade-sud"]
    assert [f["id"] for f in sud] == ["facade-sud-1", "facade-sud-2", "facade-sud-3"]
    a, biais, b = sud
    assert abs(a["u1"] - (-8.0)) < 1e-9 and abs(b["u0"] - (-2.0)) < 1e-9  # chaque endroit mesuré garde sa distance
    assert abs(a["decalage"] - 15.1) < 1e-9 and abs(b["decalage"] - 40.1) < 1e-9
    # le pan en biais relie le bout de la toile proche (x = 8, y = -15,1) au début de la lointaine (x = 2, y = -40,1)
    assert biais.get("biais") and abs(biais["longueur_u"] - np.hypot(6.0, 25.0)) < 1e-6
    bout = biais["origine"][:2] + biais["axe_u"][:2] * biais["longueur_u"]
    assert np.allclose(biais["origine"][:2], [8.0, -15.1]) and np.allclose(bout, [2.0, -40.1])
    assert biais["n"] @ np.array([0.0, -1.0]) > 0  # tourné vers le dehors
    # le coin avec l'ouest (u croît vers l'ouest au sud) ne coupe que la toile du bout ouest (b), à x = -30,1
    ouest = next(f for f in fs if f["id"] == "facade-ouest")
    assert abs(b["u1"] - 30.1) < 1e-6 and a["u0"] < -30
    assert abs(ouest["u0"] - (-40.1)) < 1e-6  # l'ouest s'arrête sur la toile lointaine du sud
    # une rue par toile, celle du pan en biais jusqu'au plus loin des deux
    rs = {r["id"]: r for r in vd.rues(fs)}
    assert sorted(rs) == ["rue-ouest", "rue-sud-1", "rue-sud-2", "rue-sud-3"]
    assert abs(rs["rue-sud-2"]["longueur_v"] - 40.0) < 1e-9 and abs(rs["rue-sud-2"]["longueur_u"] - 6.0) < 1e-9


def test_photo_ne_peint_pas_derriere_une_toile_plus_proche():
    log = _logement()
    marches = {"facade-sud": [{"u0": -12.0, "u1": -8.0, "distance_m": 15.0}, {"u0": -2.0, "u1": 2.0, "distance_m": 40.0}]}
    fs = vd.facades(log, 30.0, marches)
    proche = next(f for f in fs if f["id"] == "facade-sud-1")
    cam = _camera_piece_a()  # x = 2
    # vu au travers de la toile proche (le rayon coupe y = -15,1 à x ≈ 9,4 : u ≈ -9,4, dans la toile proche) / pas caché
    P = np.array([[[20.0, -40.1, 5.0], [-2.0, -40.1, 5.0]]], np.float32)
    cache = vd.caches_par_les_marches(P, cam, [proche])
    assert cache[0, 0] and not cache[0, 1]


def test_bas_de_la_toile_fondu_dans_la_rue():
    """Sous la dernière ligne vue par les photos, la toile passe à la couleur de la rue (pas de coin bleuté au bord net)."""
    log = _logement()
    ouv = vd.ouvertures_vitrees(log)
    image = np.full((700, 1000, 3), 200, np.uint8)
    image[:, :, 2] = 240  # dehors bleuté
    ph = vd.preparer_photo(image, _camera_piece_a(), ouv, "bonne", vd.murs_et_trous(log), ecart_px=1.0)
    ph["nom"] = "p"
    sud = next(f for f in vd.facades(log, 15.0) if f["id"] == "facade-sud")
    r = vd.composer(sud, [ph], pas=0.1)
    gris = np.full(3, 0.2, np.float32)
    r = vd.fondre_le_bas(r, sud, gris)
    assert np.allclose(r["_couleur"][-1], gris, atol=1e-4)  # tout en bas : la rue
    vu = r["_vu"]
    i, j = np.argwhere(vu)[0]
    assert not np.allclose(r["_couleur"][i, j], gris)  # ce que la photo voit est gardé


def test_bas_fondu_sans_rectangle_dans_un_trou_etroit():
    """Une colonne étroite vue seulement en haut (montant, meuble) ne fait pas de rectangle gris : la ligne vue la plus basse
    est prise sur plusieurs mètres de large."""
    sud = next(f for f in vd.facades(_logement(), 15.0) if f["id"] == "facade-sud")
    h, w = 100, 400
    vu = np.zeros((h, w), bool)
    vu[20:80, 50:350] = True
    vu[60:80, 200:205] = False  # trou étroit : ces colonnes ne sont vues que jusqu'à la ligne 59
    couleur = np.full((h, w, 3), 0.8, np.float32)
    r = {"_vu": vu, "_couleur": couleur.copy(), "rvba": np.zeros((h, w, 4), np.uint8)}
    sud = dict(sud, longueur_v=10.0)  # 0,1 m par ligne
    r = vd.fondre_le_bas(r, sud, np.full(3, 0.2, np.float32))
    assert np.allclose(r["_couleur"][70, 202], 0.8)  # le trou garde la couleur vue autour
    assert np.allclose(r["_couleur"][99, 202], 0.2, atol=1e-3)  # tout en bas : la rue


def _photo_au_dehors_uni(log, cam, nom, gris):
    """Une photo aux murs gris clair dont tout le dehors (vu par ses fenêtres) est d'un gris uni `gris`."""
    ouv, murs = vd.ouvertures_vitrees(log), vd.murs_et_trous(log)
    image = np.full((700, 1000, 3), 200, np.uint8)
    image[vd.masque_fenetres(cam, (1000, 700), ouv, murs)[1] > 0] = gris
    ph = vd.preparer_photo(image, cam, ouv, "bonne", murs, ecart_px=1.0)
    ph["nom"] = nom
    return ph


def test_une_vue_par_fenetre_chaque_piece_garde_sa_photo():
    """Deux pièces, une fenêtre au sud chacune, une photo par pièce : les deux photos voient le même endroit de la toile commune,
    qui n'en garde qu'une. Avec une toile par fenêtre, depuis la place de chaque photo, la vue est peinte par ELLE."""
    log = _logement()
    pa = _photo_au_dehors_uni(log, _camera_piece_a(), "a", 60)
    pb = _photo_au_dehors_uni(log, [5.5, 2.2, 1.5, -90.0, 0.0, 500.0, 500.0, 350.0], "b", 150)
    assert set(pa["fenetres"]) == {"F1"} and set(pb["fenetres"]) == {"F3"}
    sud = next(f for f in vd.facades(log, 15.0) if f["id"] == "facade-sud")
    commune = [(sud, vd.composer(sud, [pa, pb], pas=0.05))]
    avant = {p["nom"]: vd.qui_peint(p, commune) for p in (pa, pb)}
    assert max(sum(q["autres"].values()) for q in avant.values()) > 0.2  # l'une des deux pièces montre la vue de l'autre
    par_fenetre = []
    for o in vd.ouvertures_vitrees(log):
        siennes = vd.photos_de_la_fenetre([pa, pb], o["id"])
        if not siennes or o["id"] not in sud["fenetres"]:
            continue
        assert [p["nom"] for p in siennes] == [{"F1": "a", "F3": "b"}[o["id"]]]
        toile, image = vd.rogner(sud, vd.composer(sud, siennes, pas=0.05, remplir=False), pas=0.05)
        assert toile["longueur_u"] < sud["longueur_u"] / 2 and toile["decalage"] == sud["decalage"]
        assert abs(vd.vers_unreal(toile)["largeur_cm"] - 100 * toile["longueur_u"]) < 1e-6
        par_fenetre.append((toile, image, o["id"]))
    assert len(par_fenetre) == 2
    for p in (pa, pb):
        q = vd.qui_peint(p, commune, par_fenetre)
        assert q["elle_meme"] > 0.97 and not q["autres"], (p["nom"], q)
    # la toile de la fenêtre garde la couleur de SA photo là où la toile commune montrait l'autre
    t_a, i_a, _ = par_fenetre[0]
    pleins = i_a["rvba"][i_a["rvba"][..., 3] == 255][:, :3].astype(float)
    assert np.ptp(pleins[:, 0]) < 3.0


def test_le_regard_passe_par_la_fenetre():
    log = _logement()
    f1 = vd.fenetre_vers_unreal(next(o for o in vd.ouvertures_vitrees(log) if o["id"] == "F1"))
    assert f1["normale"] == [0.0, 1.0, 0.0]  # dehors au sud : −y d'Atelya = +Y d'Unreal
    assert abs(f1["demi_largeur_cm"] - (80 + 100 * vd.MARGE_FENETRE_M)) < 1e-6 and abs(f1["centre"][0] - 180) < 1e-6
    dans_a, dans_b = [200.0, -220.0, 150.0], [550.0, -220.0, 150.0]
    en_face = [[180.0, 1510.0, 150.0]]
    assert vd.passe_par_la_fenetre(f1, dans_a, en_face).all()
    assert not vd.passe_par_la_fenetre(f1, dans_a, [[-2000.0, 1510.0, 150.0]]).any()  # ce regard bute sur le mur
    assert not vd.passe_par_la_fenetre(f1, dans_a, [[180.0, 1510.0, 2000.0]]).any()  # et celui-ci passe au-dessus du linteau
    assert not vd.passe_par_la_fenetre(f1, dans_b, en_face).any()  # depuis la pièce b : par une autre fenêtre
    assert not vd.passe_par_la_fenetre(f1, en_face[0], [dans_a]).any()  # du dehors vers le dedans : non


def test_deux_cotes_vers_le_meme_point_cardinal_ont_deux_noms():
    """Un pan coupé (30° du sud) : avant le 18/11/2026 il s'appelait « facade-sud » comme la façade sud, et l'image de l'un
    écrasait celle de l'autre."""
    log = _logement()
    log["murs"].append({"id": "P", "debut": [7, 0], "fin": [9, 1.1547], "epaisseur": 0.2})
    log["murs"].append({"id": "P2", "debut": [9, 1.1547], "fin": [7, 3], "epaisseur": 0.2})
    log["pieces"].append({"id": "c", "contour": [[7, 0], [9, 1.1547], [7, 3]]})
    log["ouvertures"].append({"id": "F4", "type": "fenetre", "mur": "P", "position": 0.6, "largeur": 1.0, "hauteur": 1.3,
                              "allege": 0.9})
    fs = vd.facades(log, 20.0)
    ids = [f["id"] for f in fs]
    assert len(ids) == len(set(ids)) and "facade-sud" in ids and "facade-sud-b" in ids
    assert next(f for f in fs if f["id"] == "facade-sud-b")["fenetres"] == ["F4"]
    assert {r["id"] for r in vd.rues(fs)} >= {"rue-sud", "rue-sud-b"}


def test_un_rideau_de_couleur_autour_de_la_fenetre_n_est_pas_le_blanc_du_mur():
    masque = np.zeros((300, 400), np.uint8)
    masque[100:200, 150:250] = 1
    mur = vd._lineaire(np.full((300, 400, 3), (205, 203, 200), np.uint8))
    blanc = vd._srgb(vd.blanc_des_murs(mur, masque)).astype(float)
    assert np.abs(blanc - [205, 203, 200]).max() <= 1  # un mur à peine teinté : sa teinte est gardée (elle sera neutralisée)
    rideau = vd._lineaire(np.full((300, 400, 3), (161, 134, 138), np.uint8))  # le mauve des rideaux de la chambre d'app-001
    blanc = vd._srgb(vd.blanc_des_murs(rideau, masque)).astype(float)
    assert np.ptp(blanc) <= 1 and abs(blanc.mean() - (161 + 134 + 138) / 3) <= 1.5  # gris neutre de même clarté


def test_fenetre_voilee_la_photo_ne_peint_que_sa_lueur():
    """Un voilage devant la fenêtre F1 : ce que la photo y voit ne peint pas la toile commune, et la toile de la fenêtre n'en
    garde que la lueur : UNE couleur, celle du clair du voilage (sans le pan sombre d'un rideau), sur toute la toile."""
    log = _logement()
    log["ouvertures"][0]["rideaux"] = {"voilage": [244, 243, 238], "rideaux": None}
    ouv, murs = vd.ouvertures_vitrees(log), vd.murs_et_trous(log)
    assert [o["voilee"] for o in ouv] == [True, False, False]
    cam = _camera_piece_a()
    image = np.full((700, 1000, 3), 200, np.uint8)
    dehors = vd.masque_fenetres(cam, (1000, 700), ouv, murs)[1] > 0
    image[dehors] = 235  # le voilage, clair
    raies = dehors & ((np.arange(1000)[None, :] // 8) % 2 == 0)
    image[raies] = 215  # ses plis
    image[dehors & (np.arange(1000)[None, :] < 440)] = 60  # un pan de rideau épais, sombre, à gauche
    ph = vd.preparer_photo(image, cam, ouv, "bonne", murs, ecart_px=1.0)
    ph["nom"] = "a"
    assert vd.sans_fenetres_voilees([ph], ouv) == []  # rien pour la toile commune
    sud = next(f for f in vd.facades(log, 15.0) if f["id"] == "facade-sud")
    siennes = vd.photos_de_la_fenetre([ph], "F1")
    net = vd.composer(sud, siennes, pas=0.05, remplir=False)
    avant = net["rvba"][net["_vu"]][:, 0].astype(float)
    lueur = vd.lueur_des_photos(siennes)
    unie = lueur["rvba"].reshape(-1, 4).astype(float)
    assert np.ptp(avant) > 100 and np.ptp(unie[:, 0]) == 0 and (unie[:, 3] == 255).all()  # une seule couleur, pleine partout
    assert unie[0, 0] > np.percentile(avant, 60) - 25  # le clair du voilage, pas le pan sombre
    assert lueur["_noms"][int(lueur["_gagnant"][0, 0])] == "a" and lueur["parts"] == {"a": 1.0}
    assert vd.lueur_des_photos([]) is None  # aucune photo : pas de lueur inventée


def test_la_toile_de_lueur_est_posee_juste_dehors_et_remplit_la_vitre_meme_de_biais():
    """Vue de biais, une toile lointaine et pas assez large laissait la vitre à moitié éclairée (coin repas
    d'app-001) : la toile de lueur est tout près du mur et déborde largement la fenêtre."""
    f1 = next(o for o in vd.ouvertures_vitrees(_logement()) if o["id"] == "F1")  # au sud, de x = 1,0 à 2,6, de z = 0,9 à 2,2
    t = vd.toile_de_lueur(f1)
    assert abs(t["decalage"] - float(f1["n"] @ f1["a"]) - 0.1 - vd.LUEUR_PRES_M) < 1e-6  # à LUEUR_PRES_M de la face de dehors
    unreal = vd.vers_unreal(t)
    assert unreal["largeur_cm"] == 100 * (1.6 + 2 * vd.LUEUR_DEBORD_M) and unreal["hauteur_cm"] == 100 * (1.3 + 2 * vd.LUEUR_DEBORD_M)
    # un regard très en biais par le bord de la fenêtre touche encore la toile
    camera = np.array([3.9, 0.75, 1.5])
    vers = np.array([1.05, 0.0, 1.5]) - camera  # vers le bord ouest de la fenêtre, à ~75° de la normale
    s = (t["decalage"] - float(camera[:2] @ t["n"])) / float(vers[:2] @ t["n"])
    touche = camera + s * vers
    le_long = float((touche - t["origine"]) @ t["axe_u"])
    assert s > 0 and 0 < le_long < t["longueur_u"]


def test_sans_distance_mesuree_une_seule_photo_peint_la_vue_d_une_fenetre():
    """Deux photos prises de deux endroits ne se recollent pas sur une toile posée à une distance supposée : celle qui voit le
    plus de la fenêtre peint seule (sinon le même immeuble est peint deux fois, côte à côte)."""
    petite = {"nom": "a", "poids": np.full((10, 10), 0.2, np.float32)}
    grande = {"nom": "b", "poids": np.full((10, 10), 0.6, np.float32)}
    assert [p["nom"] for p in vd.photo_principale([petite, grande])] == ["b"]
    assert vd.photo_principale([petite]) == [petite] and vd.photo_principale([]) == []



def _logement_murs_epais(epaisseur=0.4):
    log = _logement()
    for m in log["murs"]:
        if m["id"] != "C":
            m["epaisseur"] = epaisseur
    return log


def test_le_tour_de_la_vue_va_de_la_piece_a_la_facade():
    """L'épaisseur du mur autour de la vue (deux joues, linteau, appui), de la menuiserie à la façade, puis les chants de la
    menuiserie autour de chaque vitre : chaque face juste devant la vraie, dans le trou, tournée vers le vide."""
    log = _logement_murs_epais()
    brute = {x["id"]: x for x in log["ouvertures"]}
    o = {x["id"]: x for x in vd.ouvertures_vitrees(log)}["F1"]  # x de 1,0 à 2,6 ; z de 0,9 à 2,2 ; dehors : -y ; mur de 40 cm
    faces = {f["id"].removeprefix("tour-F1-"): f for f in vd.tour_de_la_vue(o, brute["F1"])}
    # deux vitres (la fenêtre fait plus d'un mètre) : 4 faces pour le mur, 4 par vitre
    assert len(faces) == 12 and {n.split("-")[0] for n in faces} == {"mur", "vitre1", "vitre2"}
    for nom, f in faces.items():
        u, v, n = (np.asarray(f[k], float) for k in ("axe_u", "axe_v", "normale"))
        assert abs(u @ v) < 1e-9 and abs(u @ n) < 1e-9 and abs(v @ n) < 1e-9
        coin = f["origine"] + u * f["longueur_u"] + v * f["longueur_v"]
        # le cadre (7 cm) est à 5 cm derrière la face intérieure (y = 0,20) : de y = 0,15 à 0,08 ; le mur va jusqu'à y = -0,20
        assert np.allclose([f["origine"][1], coin[1]], [0.08, -0.2] if nom.startswith("mur") else [0.15, 0.08])
        for q in (f["origine"], coin):
            assert 1.0 - 1e-9 <= q[0] <= 2.6 + 1e-9 and 0.9 - 1e-9 <= q[2] <= 2.2 + 1e-9
        vide = {"mur": 1.8, "vitre1": 1.4, "vitre2": 2.2}[nom.split("-")[0]]
        milieu = (f["origine"] + coin) / 2
        assert (np.array([vide, milieu[1], 1.55]) - milieu) @ n > 0
    assert abs(faces["mur-debut"]["origine"][0] - 1.01) < 1e-9 and abs(faces["mur-fin"]["origine"][0] - 2.59) < 1e-9
    assert abs(faces["mur-dessus"]["origine"][2] - 2.19) < 1e-9 and abs(faces["mur-dessous"]["origine"][2] - 0.91) < 1e-9
    assert faces["mur-dessus"]["face"] == "linteau" and faces["mur-dessous"]["face"] == "appui"
    # un mur mince (menuiserie presque au ras de la façade) : pas de tableau, seulement les chants
    mince = {x["id"]: x for x in vd.ouvertures_vitrees(_logement_murs_epais(0.12))}["F1"]
    assert {f["face"] for f in vd.tour_de_la_vue(mince, brute["F1"])} == {"menuiserie"}


def test_le_tour_de_la_vue_suit_le_dessin_de_la_fenetre():
    log = _logement_murs_epais()
    o = {x["id"]: x for x in vd.ouvertures_vitrees(log)}["F1"]
    dessin = {"vantaux": [{"debut": 0.1, "fin": 0.45, "montants": [], "traverses": [[0.7, 0.74]]}, {"debut": 0.55, "fin": 0.9}],
              "vitrage_bas": 0.3, "vitrage_haut": 0.95, "soubassement": 0.2}
    brute = {**next(x for x in log["ouvertures"] if x["id"] == "F1"), "dessin": dessin}
    faces = {f["id"].removeprefix("tour-F1-"): f for f in vd.tour_de_la_vue(o, brute)}
    assert len(faces) == 4 + 4 + 1 + 4  # le mur, la première vitre et le dessus de son petit bois, la seconde vitre
    assert abs(faces["mur-dessous"]["origine"][2] - (0.9 + 0.2 * 1.3 + 0.01)) < 1e-9  # l'appui est au-dessus de la partie pleine
    assert abs(faces["vitre1-debut"]["origine"][0] - (1.0 + 0.1 * 1.6 + 0.003)) < 1e-9
    assert abs(faces["vitre2-fin"]["origine"][0] - (1.0 + 0.9 * 1.6 - 0.003)) < 1e-9
    assert abs(faces["vitre1-dessous"]["origine"][2] - (0.9 + 0.3 * 1.3 + 0.003)) < 1e-9
    bois = faces["vitre1-bois1-dessous"]
    assert abs(bois["origine"][2] - (0.9 + 0.74 * 1.3 + 0.003)) < 1e-9 and np.allclose(bois["normale"], [0, 0, 1])
    # construite ouverte, ses battants sont dans la pièce : il ne reste que le tableau du mur
    assert {f["id"].split("-")[2] for f in vd.tour_de_la_vue(o, {**brute, "ouverte": True})} == {"mur"}


def _toile_unie(valeur):
    lin = vd.couleur_avant_pellicule(np.full((1, 3), valeur / 255.0))
    rvba = np.full((64, 64, 4), 255, np.uint8)
    rvba[..., :3] = vd._srgb(lin / vd.FORCE_TOILE)
    return rvba


def test_le_tour_de_la_vue_est_plus_sombre_qu_elle_et_suit_sa_clarte():
    claire, sombre = vd.clarte_de_la_vue(_toile_unie(240)), vd.clarte_de_la_vue(_toile_unie(140))
    assert abs(claire - 240 / 255) < 0.02 and abs(sombre - 140 / 255) < 0.02
    assert vd.clarte_de_la_vue(np.zeros((64, 64, 4), np.uint8)) is None

    def affichees(face, clarte):
        c = np.array(vd.couleurs_du_tour(face, clarte))
        image = np.dstack([vd._srgb(c[None] / vd.FORCE_TOILE), np.full((1, 2), 255, np.uint8)])
        return vd.toile_affichee(image)[0, :, :3].astype(float).mean(1)

    for face in vd.TOUR_PARTS:
        piece, rue = affichees(face, claire)
        assert piece < rue < 240 - 15  # plus clair vers la rue, jamais autant que la vue : plus de bande brûlée
        assert (affichees(face, sombre) < affichees(face, claire)).all()
    assert affichees("linteau", claire)[1] < affichees("joue", claire)[1] < affichees("menuiserie", claire)[0]


def test_le_tour_de_la_vue_est_pose_par_dessus_elle_sauf_derriere_un_voilage(tmp_path, monkeypatch):
    import json
    import sys
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "outils" / "unreal"))
    sys.modules.pop("decor_film", None)
    import decor_film

    from moteur.images import ecrire_image

    log = _logement_murs_epais()
    ouv = {o["id"]: o for o in vd.ouvertures_vitrees(log)}
    image = str(tmp_path / "toile.png")
    ecrire_image(image, _toile_unie(240)[..., [2, 1, 0, 3]])
    sud = next(f for f in vd.facades(log, 15.0) if f["id"] == "facade-sud")
    commune = {**vd.vers_unreal(sud), "id": "facade-sud", "image": image}
    propre = {**commune, "id": "facade-sud-par-F1", "fenetre": vd.fenetre_vers_unreal(ouv["F1"]), "priorite": 1}
    voilee = {**vd.vers_unreal(vd.toile_de_lueur(ouv["F3"])), "id": "lueur-par-F3", "image": image,
              "fenetre": vd.fenetre_vers_unreal(ouv["F3"]), "priorite": 1}
    faces = decor_film.tours_des_vues(log, [commune, propre, voilee])
    # F1 : sa vue ; F2 (à l'ouest) : aucune vue de ce côté ; F3 : un voilage
    assert {f["id"].split("-")[1] for f in faces} == {"F1"} and len(faces) == 12
    assert all(f["priorite"] == 2 and f["retrait_cm"] == 0.0 and "image" not in f and len(f["couleurs"]) == 2 for f in faces)
    json.dumps(faces)  # le réglage d'Unreal est un fichier JSON
    # sans voilage, une fenêtre sans toile à elle prend la clarté de la toile commune de son côté
    assert {f["id"].split("-")[1] for f in decor_film.tours_des_vues(log, [commune])} == {"F1", "F3"}
    monkeypatch.setattr(vd, "TOUR_DE_LA_VUE_PEINT", False)
    assert decor_film.tours_des_vues(log, [commune]) == []
