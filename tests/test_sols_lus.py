"""Les sols quand la lecture des photos est branchée (étape 4, 17/11/2026) : la lecture dit QUELS sols, Atelya dit OÙ.
Défaut corrigé : le sol que la brique prenait pour principal était effacé quand la lecture le dit second (lames de l'entrée
d'app-001 : sol juste 79 % → 92 %)."""
import numpy as np

from moteur import photos_lues as pl
from moteur import reconnaitre_sols as rs

CLASSES = (*rs.FAMILLES, rs.MEUBLE)
LAMES, HONGRIE, CARREAUX, MEUBLE = (CLASSES.index(c) for c in ("lames", "point_de_hongrie", "carreaux", rs.MEUBLE))
LOGEMENT = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [8, 0], [8, 4], [0, 4]]}]}


def _carte():
    """Un séjour de 8 × 4 m : 5 m de lames (l'entrée et le passage, le plus grand), 3 m de point de Hongrie (le salon), et un
    coin de carrelage dans les lames (la cuisine)."""
    votes = np.zeros((16, 32, len(CLASSES)))
    votes[:, :20, LAMES] = 1.0
    votes[:, 20:, HONGRIE] = 1.0
    votes[:6, :6] = 0.0
    votes[:6, :6, CARREAUX] = 1.0  # la cuisine
    vues = np.full(votes.shape[:2], 3, np.int32)
    return rs.CarteDesSols(votes, (0.0, 4.0), rs.CASE_M, CLASSES, votes_propres=votes.copy(), vues=vues, vues_propres=vues.copy())


def _surface(zones, famille):
    return sum(z["surface_m2"] for z in zones if z["famille"] == famille)


def test_sans_lecture_rien_ne_change():
    s = rs.sols_des_pieces(_carte(), LOGEMENT)["sejour_1"]
    assert s["famille"] == "lames" and "famille_brique" not in s
    assert sorted(z["famille"] for z in s["zones"]) == ["carreaux", "point_de_hongrie"]


def test_le_sol_principal_lu_ne_fait_plus_disparaitre_l_ancien():
    lus = {"sejour_1": {"famille": "point_de_hongrie", "autres": ["carreaux", "lames"]}}
    s = rs.sols_des_pieces(_carte(), LOGEMENT, lus=lus)["sejour_1"]
    assert s["famille"] == "point_de_hongrie" and s["famille_brique"] == "lames"
    # les lames (20 m² moins la cuisine) deviennent des zones, en morceaux convexes : rien n'est perdu
    assert abs(_surface(s["zones"], "lames") - (20.0 - 2.25)) < 1.0
    assert all(z["famille"] in ("lames", "carreaux") for z in s["zones"])
    # deux sols « autres » qui se touchent (carrelage de la cuisine, lames) ne sont pas fondus en une zone
    assert abs(_surface(s["zones"], "carreaux") - 2.25) < 0.3
    # les petites zones sont rangées après les grandes : là où deux enveloppes se recouvrent, la petite l'emporte
    assert [z["surface_m2"] for z in s["zones"]] == sorted((z["surface_m2"] for z in s["zones"]), reverse=True)


def test_une_piece_lue_d_un_seul_sol_n_a_pas_de_zone():
    s = rs.sols_des_pieces(_carte(), LOGEMENT, lus={"sejour_1": {"famille": "lames", "autres": []}})["sejour_1"]
    assert s["famille"] == "lames" and s["zones"] == []


def test_un_l_est_coupe_en_morceaux_convexes():
    tache = np.zeros((20, 20), bool)
    tache[:, :6] = True
    tache[14:, :] = True  # un L
    morceaux = rs.morceaux_convexes(tache)
    assert len(morceaux) == 2 and sum(int(m.sum()) for m in morceaux) == int(tache.sum())
    assert all(rs._plein(m) > 0.95 for m in morceaux)
    carre = np.ones((8, 8), bool)
    assert len(rs.morceaux_convexes(carre)) == 1


def test_une_photo_ne_vote_que_parmi_ses_sols():
    pr = np.zeros((3, len(CLASSES)))
    pr[0, [HONGRIE, CARREAUX, MEUBLE]] = 0.1, 0.7, 0.2  # un tapis pris pour du carrelage, sur une photo lue « point de Hongrie »
    pr[1, [LAMES, HONGRIE, CARREAUX]] = 0.2, 0.6, 0.2
    pr[2, [CARREAUX, MEUBLE]] = 0.9, 0.1  # aucun avis pour les sols lus : tout va au premier
    s = rs.avis_parmi(pr, CLASSES, ("point_de_hongrie",))
    assert np.allclose(s[0, [HONGRIE, CARREAUX, MEUBLE]], [0.8, 0.0, 0.2])  # la part de sol est gardée, « meuble » inchangé
    assert np.allclose(s[2, [HONGRIE, CARREAUX, MEUBLE]], [0.9, 0.0, 0.1])
    s = rs.avis_parmi(pr, CLASSES, ("point_de_hongrie", "lames"))
    assert np.allclose(s[1, [LAMES, HONGRIE, CARREAUX]], [0.25, 0.75, 0.0])
    assert rs.avis_parmi(pr, CLASSES, None) is pr and np.allclose(pr[0, CARREAUX], 0.7)  # sans lecture : inchangé


def test_les_sols_de_chaque_photo():
    lecture = {"photos": {"photo-01": {"sol": {"famille": "point_de_hongrie", "uniforme": True}},
                          "photo-02": {"sol": {"famille": "lames", "uniforme": False, "autre_famille": "carreaux"}},
                          "photo-03": {"sol": {"famille": None, "uniforme": True}}, "photo-04": {}}}
    assert pl.sols_des_photos(lecture) == {"photo-01": ("point_de_hongrie",), "photo-02": ("lames", "carreaux")}


def test_les_morceaux_d_un_meme_sol_ont_la_meme_couleur():
    pieces = {"sejour_1": {"famille": "point_de_hongrie", "zones": [
        {"famille": "lames", "surface_m2": 5.0, "couleur_photo": [0.5, 0.3, 0.2], "photos_couleur": 3, "empreinte": "a"},
        {"famille": "lames", "surface_m2": 9.0, "couleur_photo": [0.6, 0.4, 0.3], "photos_couleur": 1, "empreinte": "b"},
        {"famille": "lames", "surface_m2": 2.0},
        {"famille": "carreaux", "surface_m2": 7.0, "couleur_photo": [0.7, 0.7, 0.6], "photos_couleur": 2}]}}
    rs.zones_d_un_meme_sol(pieces)
    z = pieces["sejour_1"]["zones"]
    assert [x["couleur_photo"] for x in z[:3]] == [[0.5, 0.3, 0.2]] * 3 and [x["empreinte"] for x in z[:3]] == ["a"] * 3
    assert z[3]["couleur_photo"] == [0.7, 0.7, 0.6]  # un autre sol garde sa couleur


def test_mediane_ponderee():
    assert rs.mediane_ponderee([0.2, 0.9, 0.5], [1, 1, 1]) == 0.5
    assert rs.mediane_ponderee([0.2, 0.9, 0.5], [10, 1, 1]) == 0.2  # la photo qui voit le plus de sol l'emporte
    assert rs.mediane_ponderee([0.4], [3]) == 0.4


def test_le_sens_du_parquet_dit_par_la_lecture():
    """(10/12/2026) « fond » / « travers » ramené sur le plan par le cap de l'appareil ; un regard trop en biais ne vote pas."""
    from moteur import lecture_photos as lp
    from moteur.photos_lues import sens_lu

    fiche = lp.fiche_depuis_notes("1 canape gris", sol="point_de_hongrie", sol_sens="fond")
    assert fiche["sol"]["sens"] == "fond" and lp.controler(fiche, {1}) == []
    assert any("sens" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "sens": "biais"}}, {1}))
    logement = {"murs": [{"id": "M1", "debut": [0, 0], "fin": [6, 0], "epaisseur": 0.2},
                         {"id": "M2", "debut": [6, 0], "fin": [6, 4], "epaisseur": 0.2}]}
    assert sens_lu([-117.5 % 180, -58.3 % 180], logement) == 90.0  # deux regards « fond » vers le sud
    assert sens_lu([-117.5 % 180, (-117.5 + 90) % 180], logement) is None  # les photos ne s'accordent pas
    assert sens_lu([(-47.0) % 180], logement) is None  # en biais : rien de sûr


def test_les_lames_dites_par_la_lecture():
    """(10/12/2026) Largeur et nuances dites sur la photo remplacent les valeurs SUPPOSÉES, jamais une valeur mesurée."""
    from moteur import lecture_photos as lp
    from moteur import parquet_sur_mesure as psm
    from moteur.logement import Parquet

    fiche = lp.fiche_depuis_notes("1 canape gris", sol="lames", sol_lames="7 marquees")
    assert fiche["sol"]["lames"] == {"largeur_m": 0.07, "nuances": "marquees"} and lp.controler(fiche, {1}) == []
    assert any("nuances" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "lames": {"nuances": "rayees"}}}, {1}))
    supposee = psm.fiche({})
    dite = psm.avec_la_lecture(supposee, {"largeur_m": 0.07, "nuances": "marquees"})
    assert dite["largeur"] == 0.07 and dite["nuance"] == psm.NUANCE_MARQUEE and "largeur" not in dite["supposes"]
    Parquet.model_validate(dite)  # reste au format du logement
    mesuree = psm.fiche({"largeur_m": 0.12, "nuance": 0.05})
    assert psm.avec_la_lecture(mesuree, {"largeur_m": 0.07, "nuances": "marquees"})["largeur"] == 0.12  # la mesure prime


def test_le_sens_du_parquet_dit_par_un_trait_pose_sur_une_lame():
    """(12/12/2026, NT devant la base d'app-006 : « le sens du parquet n'est pas bon ») La lecture pointe les deux bouts du bord
    d'une lame ; l'appareil de la photo le reporte sur le sol : cela vaut pour une photo prise de biais, où « fond » et
    « travers » ne votent pas, et le trait passe avant eux."""
    import math

    from moteur import camera_photo as cp
    from moteur import lecture_photos as lp

    camera = {"x": 1.0, "y": 1.0, "z": 1.4, "cap": 40.0, "tangage": -15.0, "f": 700.0, "u0": 600.0, "v0": 400.0}
    cam = cp.camera_depuis_dict(camera)
    bouts = [list(cp.projeter(p, cam)[:2]) for p in ([4.0, 2.0, 0.0], [4.0, 3.5, 0.0])]  # une lame le long de y
    assert abs(pl.sens_du_trait(bouts, camera) - 90.0) < 0.5
    assert pl.sens_du_trait(None, camera) is None
    assert pl.sens_du_trait([[600.0, 10.0], [700.0, 20.0]], camera) is None  # au-dessus de l'horizon : pas sur le sol
    fiche = lp.fiche_depuis_notes("1 canape gris", sol="lames", sol_sens="fond", sol_trait=bouts)
    assert fiche["sol"]["trait"] == bouts and lp.controler(fiche, {1}) == []
    assert any("trait" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "trait": [[10, 10], [12, 11]]}}, {1}))
    assert any("trait" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "trait": [[10, 10]]}}, {1}))
    assert any("trait" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "famille": "carreaux"}}, {1}))
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [8, 0], [8, 6], [0, 6]]}],
                "murs": [{"id": "M1", "debut": [0, 0], "fin": [8, 0], "epaisseur": 0.2},
                         {"id": "M2", "debut": [8, 0], "fin": [8, 6], "epaisseur": 0.2}]}
    releve = {"cameras": {"photo-01": {"piece": "sejour_1", "camera": camera}}}
    # vu à 40° des murs, « fond » ne vote pas ; le trait, lui, dit 90°
    assert "sens" not in pl.sols_lus({"photos": {"photo-01": {"sol": {"famille": "lames", "sens": "fond"}}}}, releve, logement)["sejour_1"]
    assert pl.sols_lus({"photos": {"photo-01": fiche}}, releve, logement)["sejour_1"]["sens"] == 90.0


def test_une_largeur_de_lames_mesuree_ne_contredit_pas_la_lecture():
    """(12/12/2026, essai n68, app-006) Des lames de 6 cm lues sur la photo et mesurées à 23,5 cm : la mesure a pris plusieurs
    lames pour une. Elle est écartée, le parquet est celui de la lecture, le même que dans la pièce voisine non mesurée ; une
    mesure proche de la lecture (12 cm contre 9) est gardée, et sans lecture rien n'est écarté."""
    from moteur import reconnaitre_sols as rs

    lames = {"lames": {"largeur_m": 0.06, "nuances": "marquees"}, "famille": "lames"}
    mesure = lambda largeur: {"largeur_m": largeur, "largeur": {"fenetres": 8}, "rangs_m": 20.0, "nuance": 0.05, "longueur_m": 1.4}
    pieces = {"salle_a_manger": {"famille": "lames", "zones": [], "parquet_mesure": mesure(0.235), "largeur_lames": 0.24},
              "sejour": {"famille": "lames", "zones": []},
              "chambre": {"famille": "lames", "zones": [], "parquet_mesure": mesure(0.12)},
              "bureau": {"famille": "lames", "zones": [], "parquet_mesure": mesure(0.235)}}
    lus = {"salle_a_manger": lames, "sejour": lames, "chambre": {"lames": {"largeur_m": 0.09}, "famille": "lames"}}
    dits = []
    rs.largeurs_contredites(pieces, lus, dits.append)
    assert "parquet_mesure" not in pieces["salle_a_manger"] and "largeur_lames" not in pieces["salle_a_manger"]
    assert len(dits) == 2 and "23.5 cm mesurés contre 6 cm lus" in dits[0]
    assert pieces["chambre"]["parquet_mesure"]["largeur_m"] == 0.12  # proche de la lecture : la mesure prime
    assert pieces["bureau"]["parquet_mesure"]["largeur_m"] == 0.235  # pas de lecture : rien à contredire
    rs.memes_parquets(pieces)
    rs.lames_dites(pieces, lus)
    a, b = pieces["salle_a_manger"]["parquet"], pieces["sejour"]["parquet"]
    assert a == b and a["largeur"] == 0.06 and a["longueur"] == 0.6  # un seul parquet, celui de la photo
    assert pieces["chambre"]["parquet"]["largeur"] == 0.12
