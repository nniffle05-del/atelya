"""La note d'ensemble (moteur/note_d_ensemble.py) : la carte du fond, les paires, le bloc des cuisines, le bilan."""
import numpy as np

from moteur import note_d_ensemble as ne

PIECE = {"hauteur_sous_plafond": 2.5,
         "murs": [{"id": "M1", "debut": [0, 0], "fin": [4, 0]}, {"id": "M2", "debut": [4, 0], "fin": [4, 4]},
                  {"id": "M3", "debut": [4, 4], "fin": [0, 4]}, {"id": "M4", "debut": [0, 4], "fin": [0, 0]}],
         "ouvertures": [{"id": "O1", "type": "fenetre", "mur": "M2", "position": 1.5, "largeur": 1.0, "hauteur": 1.2, "allege": 0.9}],
         "meubles": [{"id": "c1", "categorie": "cheminee", "position": [3.4, 0.8], "face": 180.0, "dimensions": [1.6, 0.8, 0.8]}]}
CAM = [0.5, 2.0, 1.4, 0.0, 0.0, 400.0, 400.0, 300.0]  # au milieu du mur ouest, tourné vers l'est


def test_la_carte_du_fond_voit_le_sol_le_plafond_le_mur_et_la_fenetre():
    carte = ne.carte_du_fond(PIECE, CAM, 800, 600, pas=10)
    assert carte[58, 40] == -2  # en bas de l'image : le sol
    assert carte[1, 40] == -3  # en haut : le plafond
    assert carte[30, 40] == -4  # au milieu, droit devant, à 1,4 m de haut : la fenêtre du mur d'en face
    assert carte[30, 20] == 1  # à côté de la fenêtre : le mur M2 (indice 1)


def test_un_objet_lu_trouve_son_meuble_et_un_objet_absent_vaut_zero():
    maquette = ne.objets_de_la_maquette(PIECE, CAM, 800, 600)
    cheminee = next(m for m in maquette if m["id"] == "c1")
    lus = [{"numero": 1, "sorte": "cheminee", "boite": cheminee["boite"]}, {"numero": 2, "sorte": "baignoire", "boite": [50, 300, 300, 550]}]
    photo = np.full((600, 800, 3), 200, np.uint8)
    j = ne.juger_une_photo(lus, PIECE, CAM, photo, photo.copy())
    notes = {o["numero"]: o for o in j["objets"]}
    assert notes[1]["paire"] is not None and notes[1]["note"] > 0.9  # même place, même couleur
    assert notes[2]["paire"] is None and notes[2]["note"] == 0.0
    assert not j["en_trop"]
    vide = ne.juger_une_photo(lus[1:], PIECE, CAM, photo, photo.copy())
    assert [o["id"] for o in vide["en_trop"]] == ["c1"]  # la cheminée que la photo ne montre pas
    assert ne.bilan([j])["note"] > ne.bilan([vide])["note"]  # (0.8.1) la cheminée est de la base


def test_les_meubles_de_cuisine_sont_juges_en_bloc():
    vus = [{"sorte": "cuisine", "boite": [0, 300, 300, 500]}, {"sorte": "cuisine", "boite": [300, 300, 600, 500]}]
    poses = [{"id": "r1", "sorte": "cuisine", "boite": [0, 300, 450, 500]}, {"id": "r2", "sorte": "cuisine", "boite": [700, 0, 800, 100]}]
    ne.apparier(vus, poses, (600, 800))
    assert [o["paire"] for o in vus] == ["bloc", "bloc"] and vus[0]["recouvrement"] > 0.95 and 0.4 < vus[1]["recouvrement"] < 0.6
    assert poses[0]["paire"] == "bloc" and poses[1]["paire"] is None  # r2 : un meuble de cuisine que la photo ne montre pas


def test_un_volume_longe_par_l_appareil_garde_un_rectangle():
    pts = np.array([(x, 1.4, z) for x in np.linspace(-2.0, 3.5, 12) for z in (0.0, 0.45, 0.9)])  # un linéaire le long du regard
    boite = ne.rectangle_vu(pts, CAM, 800, 600)
    assert boite is not None and boite[2] - boite[0] > 50


def test_la_couleur_et_le_fond():
    assert ne.note_de_couleur([200, 200, 200], [200, 200, 200]) == 1.0
    assert ne.note_de_couleur([200, 60, 60], [60, 60, 200]) == 0.0
    photo = np.full((600, 800, 3), 180, np.uint8)
    pareil = ne.juger_le_fond(photo, photo.copy(), ne.carte_du_fond(PIECE, CAM, 800, 600), [])
    rouge = photo.copy()
    rouge[:] = (200, 80, 80)
    autre = ne.juger_le_fond(photo, rouge, ne.carte_du_fond(PIECE, CAM, 800, 600), [])
    assert {d["sorte"] for d in pareil} == {"sol", "murs"} and all(d["note"] > 0.99 for d in pareil)
    assert all(d["note"] < 0.3 for d in autre)


def test_un_objet_decale_est_present_mais_mal_place():
    vus = [{"sorte": "miroir", "boite": [300, 100, 500, 250]}]
    poses = [{"id": "m1", "sorte": "miroir", "boite": [470, 100, 670, 250]}, {"id": "m2", "sorte": "miroir", "boite": [50, 500, 90, 540]}]
    ne.apparier(vus, poses, (600, 800))
    assert vus[0]["paire"] == 0 and vus[0].get("decale") and vus[0]["recouvrement"] < ne.PRESENT
    assert poses[1]["paire"] is None  # trop loin, trop petit : toujours en trop


def test_un_objet_confirme_par_une_autre_photo_n_est_pas_en_trop():
    a = {"en_trop": [{"id": "c1", "poids": 0.2}, {"id": "x", "poids": 0.1}], "confirmes": []}
    b = {"en_trop": [{"id": "x", "poids": 0.3}], "confirmes": ["c1"]}
    ne.en_trop_du_logement([a, b])
    assert a["en_trop"] == [] and [o["id"] for o in b["en_trop"]] == ["x"]  # c1 confirmé ; x compté une fois, là où il est le plus gros


def test_les_rideaux_sont_juges_pan_par_pan():
    """Juge 0.5 : la lecture donne un rectangle par pan ; la maquette aussi (avant : un seul par fenêtre, un pan « absent »)."""
    habillee = {**PIECE, "ouvertures": [{**PIECE["ouvertures"][0], "rideaux": {"rideaux": [160, 130, 100], "pans": [
        {"cote": "debut", "largeur": 0.4, "recouvre": 0.25}, {"cote": "fin", "largeur": 0.4, "recouvre": 0.25}]}}]}
    maquette = [m for m in ne.objets_de_la_maquette(habillee, CAM, 800, 600) if m["sorte"] == "rideaux"]
    assert sorted(m["id"] for m in maquette) == ["O1__rideaux_debut", "O1__rideaux_fin"]
    lus = [{"numero": k + 1, "sorte": "rideaux", "boite": m["boite"]} for k, m in enumerate(maquette)]
    photo = np.full((600, 800, 3), 200, np.uint8)
    j = ne.juger_une_photo(lus, habillee, CAM, photo, photo.copy())
    assert all(o["paire"] is not None and o["place"] == 1.0 for o in j["objets"])
    voile = {**PIECE, "ouvertures": [{**PIECE["ouvertures"][0], "rideaux": {"voilage": [240, 240, 235]}}]}
    assert [m["id"] for m in ne.objets_de_la_maquette(voile, CAM, 800, 600) if m["sorte"] == "rideaux"] == ["O1__rideaux_voilage"]


def test_fenetres_et_rideaux_sont_situes_du_cote_de_la_piece():
    """Juge 0.8.2 : la maquette pose le cadre d'une fenêtre 5 cm derrière la face intérieure du mur et accroche les rideaux
    devant cette face, dans la pièce ; le juge les situait sur l'axe du mur (36 cm d'écart pour un mur de 40 cm)."""
    murs = [{**m, "epaisseur": 0.4} for m in PIECE["murs"]]
    piece = {**PIECE, "murs": murs, "pieces": [{"id": "p", "contour": [[0.2, 0.2], [3.8, 0.2], [3.8, 3.8], [0.2, 3.8]]}],
             "ouvertures": [{**PIECE["ouvertures"][0], "rideaux": {"rideaux": [160, 130, 100]}}]}
    elements = {e["id"]: e for e in ne.elements_de_la_maquette(piece)}
    # M2 va de (4, 0) à (4, 4) : la pièce est à sa gauche (x < 4), la face intérieure du mur à x = 3,80
    assert abs(elements["O1"]["centre"][0] - 3.885) < 1e-6 and np.allclose(elements["O1"]["points"][:, 0], 3.885)  # le cadre
    assert all(abs(elements[f"O1__rideaux_{c}"]["centre"][0] - 3.64) < 1e-6 for c in ("debut", "fin"))  # 16 cm devant la face
    assert abs(elements["O1"]["centre"][1] - 2.0) < 1e-6  # (le long du mur, rien ne bouge)
    # une porte reste dans l'axe ; sans pièce connue d'un seul côté, la fenêtre aussi
    assert not ne.vers_le_cadre({**PIECE["ouvertures"][0], "type": "porte"}, murs[1], piece).any()
    assert not ne.vers_le_cadre(PIECE["ouvertures"][0], murs[1], {**piece, "pieces": []}).any()
    # une fenêtre construite OUVERTE : rien ne pend devant la baie, le voilage est ramassé en deux pans sur les côtés
    ouverte = {**piece, "ouvertures": [{**PIECE["ouvertures"][0], "ouverte": True,
                                        "dessin": {"vantaux": [{"debut": 0.0, "fin": 0.5}, {"debut": 0.5, "fin": 1.0}]},
                                        "rideaux": {"voilage": [240, 240, 235]}}]}
    pans = {e["id"]: e for e in ne.elements_de_la_maquette(ouverte) if e["sorte"] == "rideaux"}
    assert sorted(pans) == ["O1__rideaux_debut", "O1__rideaux_fin"]
    assert pans["O1__rideaux_debut"]["points"][:, 1].max() <= 1.5 + 1e-6 and pans["O1__rideaux_fin"]["points"][:, 1].min() >= 2.5 - 1e-6


def test_le_vantail_d_une_porte_ouverte_compte_pour_une_porte():
    """Juge 0.5 : sur la photo, « une porte » est souvent son vantail ouvert ; le passage dans le mur ne le représente pas."""
    piece = {**PIECE, "ouvertures": [*PIECE["ouvertures"], {"id": "O2", "type": "porte", "mur": "M1", "position": 2.0, "largeur": 0.8,
                                                            "hauteur": 2.04}]}
    ouvertes = [{"id": "O2", "gond": [2.8, 0.0], "angle_deg": -90.0, "vers": "ici"}]  # gonds à droite, vantail vers la pièce
    vantail = ne.battants_ouverts(piece, ouvertes)[0]
    assert vantail["id"] == "O2__vantail" and abs(vantail["centre"][0] - 2.8) < 0.01 and abs(vantail["centre"][1] - 0.4) < 0.01
    cam = [2.0, 3.5, 1.4, -90.0, 0.0, 400.0, 400.0, 300.0]  # au nord, tourné vers le sud : la porte en face
    boite = ne.rectangle_vu(vantail["points"], cam, 800, 600)
    photo = np.full((600, 800, 3), 200, np.uint8)
    lus = [{"numero": 1, "sorte": "porte", "boite": boite}]
    sans = ne.juger_une_photo(lus, piece, cam, photo, photo.copy())["objets"][0]
    avec = ne.juger_une_photo(lus, piece, cam, photo, photo.copy(), portes_ouvertes=ouvertes)["objets"][0]
    assert avec["id"] == "O2__vantail" and avec["note"] > 0.9 and avec["note"] > sans["note"]


def test_les_points_perdus_font_cent_moins_la_note():
    maquette = ne.objets_de_la_maquette(PIECE, CAM, 800, 600)
    cheminee = next(m for m in maquette if m["id"] == "c1")
    x0, y0, x1, y1 = cheminee["boite"]
    decale = 0.35 * (x1 - x0)  # la cheminée lue un tiers plus à droite que celui de la maquette : présent, mal placé
    lus = [{"numero": 1, "sorte": "cheminee", "boite": [x0 + decale, y0, x1 + decale, y1]}, {"numero": 2, "sorte": "baignoire", "boite": [50, 300, 300, 550]}]
    photo = np.full((600, 800, 3), 200, np.uint8)
    rendu = photo.copy()
    rendu[300:] = (150, 120, 90)
    j = ne.juger_une_photo(lus, PIECE, CAM, photo, rendu)
    perdus = ne.pertes([j])
    assert abs(sum(v for causes in perdus.values() for v in causes.values()) - (100 - ne.bilan([j])["note"])) < 0.06
    assert "salle d'eau" not in perdus and perdus["cheminées"]["mal placé"] > 0 and perdus["sol"]["fond"] > 0  # (0.8.1) la base


def test_seule_la_base_est_jugee():
    """Juge 0.8.0 (NT, 10/12/2026 au soir : la base = sol, murs, plafond, fenêtres, portes) : un meuble ou un équipement lu sur
    la photo et absent de la maquette ne coûte rien ; il cache seulement le fond (sol et murs) qu'il recouvre."""
    photo = np.full((600, 800, 3), 200, np.uint8)
    lus = [{"numero": 1, "sorte": "canape", "boite": [50, 300, 300, 550]}, {"numero": 2, "sorte": "cheminee", "boite": [500, 300, 700, 500]}]
    j = ne.juger_une_photo(lus, {**PIECE, "meubles": []}, CAM, photo, photo.copy())
    assert set(ne.bilan([j])["familles"]) <= set(ne.ORDRE) and "meubles" not in ne.pertes([j])
    assert ne.pertes([j])["cheminées"]["absent"] > 0  # (0.8.1) la cheminée absente, elle, coûte : elle est de la base
