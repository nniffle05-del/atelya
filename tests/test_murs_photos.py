"""Les murs d'après les photos (semaine en autonomie, 30/11/2026) : la couleur mesurée contre un blanc, le pan touché, la fusion."""
import json
from pathlib import Path

import numpy as np
import pytest

from moteur import murs_photos as mp
from moteur.lecture_photos import defauts_des_murs, fiche_depuis_notes

CAS_TEST_00 = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"


def _photo(mur=(48, 79, 100), blanc=(221, 203, 192), ombre=(128, 120, 113)) -> np.ndarray:
    """Une photo de 400 × 300 : à gauche le mur de couleur, au milieu un blanc éclairé, à droite un blanc à l'ombre."""
    image = np.zeros((300, 400, 3), np.uint8)
    image[:, :130], image[:, 130:270], image[:, 270:] = mur, blanc, ombre
    return image


def test_aller_retour_ecran_lineaire():
    for c in ([0, 0, 0], [53, 94, 123], [128, 128, 128], [255, 255, 255]):
        assert mp.ecran(mp.lineaire(np.array(c))) == c


def test_la_couleur_se_mesure_contre_un_blanc_eclaire():
    rgb = _photo()
    a = mp.albedo(rgb, (60, 150), (200, 150))
    assert a is not None and not mp.est_blanc(a)
    r, v, b = mp.ecran(a)
    assert b > v > r and b < 140  # un bleu foncé, comme sur la photo (et non un bleu ciel)
    # rapporté à un blanc À L'OMBRE, le mur sortirait bien trop clair : ce blanc-là n'est pas un étalon
    assert mp.albedo(rgb, (60, 150), (330, 150)) is None
    assert mp.albedo(rgb, (60, 150), (900, 150)) is None  # un point hors de la photo
    # ni rapporté à un blanc BRÛLÉ (une fenêtre, un mur surexposé) : le mur sortirait trop foncé
    assert mp.albedo(_photo(blanc=(254, 253, 255)), (60, 150), (200, 150)) is None


def test_un_mur_aussi_clair_que_le_blanc_n_est_pas_de_couleur():
    rgb = _photo(mur=(210, 205, 198), blanc=(221, 214, 206))
    assert mp.est_blanc(mp.albedo(rgb, (60, 150), (200, 150)))
    rgb = _photo(mur=(165, 168, 157), blanc=(188, 180, 167))  # un gris-vert clair : de couleur, de peu
    assert not mp.est_blanc(mp.albedo(rgb, (60, 150), (200, 150)))
    rgb = _photo(mur=(167, 165, 170), blanc=(182, 182, 182))  # le gris clair de l'entrée d'app-001 : à 19 % du blanc, il compte
    assert not mp.est_blanc(mp.albedo(rgb, (60, 150), (200, 150)))


def test_le_pan_touche_par_un_rayon():
    from moteur import caler_photos as cp

    logement = json.loads(CAS_TEST_00.read_text(encoding="utf-8"))
    piece = logement["pieces"][0]
    c = np.array(piece["contour"], float)
    centre = c.mean(0)
    cam = [float(centre[0]), float(centre[1]), 1.4, 0.0, 0.0, 500.0, 400.0, 300.0]  # regarde vers l'est, à plat
    pan = mp.pan_touche(logement, cp.plan_du_logement(logement), cam, 400.0, 300.0)
    if pan is None:  # une porte ou une fenêtre est juste en face : regarder vers le nord
        cam[3] = 90.0
        pan = mp.pan_touche(logement, cp.plan_du_logement(logement), cam, 400.0, 300.0)
    assert pan is not None and pan["piece"] == piece["id"] and pan["z"] == pytest.approx(1.4, abs=0.01)
    a, b = np.array(pan["de"]), np.array(pan["a"])
    q = np.array(pan["point"])
    assert abs(float(np.cross(np.append(b - a, 0), np.append(q - a, 0))[2])) / np.linalg.norm(b - a) < mp.PRES_DU_COTE


def _mesure(photo, couleur, de=(0.0, 0.0), a=(3.0, 0.0), piece="sejour_1", cote=0, **plus):
    return {"photo": photo, "piece": piece, "cote": cote, "de": list(de), "a": list(a), "bas": 0.0, "haut": None, "sorte": "peinture",
            "dit": "vert foncé", "couleur": couleur, "raison": None, **plus}


def test_appliquer_reunit_les_photos_d_un_meme_pan_et_garde_ce_qu_une_personne_a_dit():
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 4], [0, 4]]},
                           {"id": "chambre_1", "contour": [[3.2, 0], [6, 0], [6, 4], [3.2, 4]],
                            "revetements": [{"de": [3.2, 4], "a": [3.2, 0], "matiere": "peinture", "couleur": [200, 30, 30], "statut": "mesure",
                                             "source": "verification"}]}]}
    mesures = [_mesure("photo-01", [80, 90, 80]), _mesure("photo-02", [90, 100, 90]), _mesure("photo-03", [100, 110, 100]),
               _mesure("photo-01", [60, 60, 200], de=(3.0, 0.0), a=(3.0, 4.0), cote=1),  # un autre côté : un autre pan
               _mesure("photo-04", [10, 10, 10], de=(3.2, 4.0), a=(3.2, 0.0), piece="chambre_1", cote=3),  # déjà dit par une personne
               _mesure("photo-05", None, raison="mesuré aussi clair et aussi neutre que le blanc : doute, rien n'est posé")]
    apres, pans, doutes = mp.appliquer(logement, mesures)
    sejour = apres["pieces"][0]["revetements"]
    assert len(sejour) == 2 and sejour[0]["couleur"] == [90, 100, 90] and "photo-01, photo-02, photo-03" in sejour[0]["source"]
    assert sejour[0]["statut"] == "estime" and sejour[1]["couleur"] == [60, 60, 200]
    assert apres["pieces"][1]["revetements"][0]["couleur"] == [200, 30, 30]  # la personne a le dernier mot
    assert len(pans) == 2 and len(doutes) == 2
    assert "revetements" not in logement["pieces"][0]  # le logement donné n'est pas modifié


def test_une_credence_et_la_peinture_du_mur_se_partagent_le_pan():
    """Une pièce peinte partout, dont un mur porte une crédence : la crédence ne remplace pas la peinture de ce mur (salle
    d'eau d'app-005 : le mur de la vasque restait blanc), elle y prend sa hauteur ; quel que soit l'ordre des mesures."""
    from moteur.logement import RevetementMur

    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 4], [0, 4]]}]}
    peinture = _mesure("photo-08", [53, 94, 123], dit="bleu canard", couleur_vue=[48, 79, 100])
    credence = _mesure("photo-08", [237, 237, 234], sorte="faience", dit="blanche", bas=0.9, haut=1.5, carrelage={"carreau": [0.1, 0.1]})
    for mesures in ([peinture, credence], [credence, peinture]):
        pans = mp.appliquer(logement, mesures)[0]["pieces"][0]["revetements"]
        hauteurs = sorted((p["matiere"], p["bas"], p.get("haut")) for p in pans)
        assert hauteurs == [("carrelage_sur_mesure", 0.9, 1.5), ("peinture", 0.0, 0.9), ("peinture", 1.5, None)]
        assert all(p["couleur"] == [53, 94, 123] and p["couleurs_vues"] for p in pans if p["matiere"] == "peinture")
        for p in pans:
            RevetementMur.model_validate(p)
    # deux fois la même hauteur : la dernière mesure remplace (comme avant) ; un autre pan n'est pas touché
    autre = {"de": [3, 0], "a": [3, 4], "bas": 0.0, "matiere": "peinture", "couleur": [1, 2, 3]}
    pans = mp.partager_le_pan([autre, {"de": [0, 0], "a": [3, 0], "bas": 0.0, "matiere": "peinture", "couleur": [9, 9, 9]}],
                              {"de": [0, 0], "a": [3, 0], "bas": 0.0, "matiere": "peinture", "couleur": [5, 5, 5]})
    assert [p["couleur"] for p in pans] == [[1, 2, 3], [5, 5, 5]]
    # un soubassement (0 → 1 m) puis une crédence (0,90 → 1,50) : la dernière posée prend sa hauteur, l'autre garde le reste
    bas = {"de": [0, 0], "a": [3, 0], "bas": 0.0, "haut": 1.0, "matiere": "peinture", "couleur": [9, 9, 9]}
    pans = mp.partager_le_pan([bas], {"de": [0, 0], "a": [3, 0], "bas": 0.9, "haut": 1.5, "matiere": "peinture", "couleur": [5, 5, 5]})
    assert [(p["bas"], p["haut"]) for p in pans] == [(0.0, 0.9), (0.9, 1.5)]


def test_la_lecture_dit_les_murs_et_le_blanc():
    fiche = fiche_depuis_notes("1 lit blanc", "lames", murs=[{"point": [1075, 250], "sorte": "peinture", "couleur": "vert foncé"}],
                               blanc=[940, 320])
    assert fiche["murs"][0]["couleur"] == "vert foncé" and fiche["blanc"] == [940, 320] and defauts_des_murs(fiche) == []
    assert defauts_des_murs({"murs": [{"point": [1, 2], "sorte": "peinture"}]}) != []  # un mur peint sans blanc montré
    assert defauts_des_murs({"murs": [{"sorte": "peinture"}], "blanc": [1, 2]}) != []  # sans point
    assert defauts_des_murs({"murs": [{"point": [1, 2], "sorte": "moquette"}], "blanc": [1, 2]}) != []  # sorte inconnue
    assert defauts_des_murs({"murs": [{"point": [1, 2], "de": [0, 2]}], "blanc": [1, 2]}) != []  # « de » sans « a »
    # (12/12/2026) la taille lue des carreaux d'un mur : deux côtés en mètres, pour une faïence ou un carrelage seulement
    bon = {"point": [1, 2], "sorte": "faience", "carreaux": {"largeur_m": 0.1, "hauteur_m": 0.1, "pose": "droite", "nuances": True}}
    assert defauts_des_murs({"murs": [bon]}) == []
    assert defauts_des_murs({"murs": [{**bon, "carreaux": {"largeur_m": 0.1}}]}) != []  # il manque la hauteur
    assert defauts_des_murs({"murs": [{**bon, "carreaux": {"largeur_m": 10, "hauteur_m": 10}}]}) != []  # des centimètres pour des mètres
    assert defauts_des_murs({"murs": [{**bon, "carreaux": {"largeur_m": 0.1, "hauteur_m": 0.1, "pose": "chevrons"}}]}) != []
    assert defauts_des_murs({"murs": [{**bon, "sorte": "peinture"}], "blanc": [1, 2]}) != []  # une peinture n'a pas de carreaux
    assert "murs" not in fiche_depuis_notes("1 lit blanc", "lames")  # rien de dit : rien d'écrit


def test_corniche_et_plinthes_votees_par_piece():
    releve = {"cameras": {"photo-01": {"piece": "sejour_1"}, "photo-02": {"piece": "sejour_1"}, "photo-03": {"piece": "sejour_1"},
                          "photo-04": {"piece": "chambre_1"}, "photo-05": {"piece": ["chambre_2", "sejour_1"]}, "photo-06": {}}}
    lecture = {"photos": {"photo-01": {"corniche": "moulure"}, "photo-02": {"corniche": "simple"}, "photo-03": {"corniche": "moulure", "plinthes": "bois"},
                          "photo-04": {"corniche": "aucune"}, "photo-05": {"corniche": "simple"}, "photo-06": {"corniche": "moulure"}}}
    votes = mp.lire_les_finitions(releve, lecture)
    assert votes["sejour_1"]["corniche"] == {"moulure": ["photo-01", "photo-03"], "simple": ["photo-02"]} and "photo-06" not in str(votes)
    logement = {"pieces": [{"id": "sejour_1"}, {"id": "chambre_1", "corniche": {"choix": "moulure", "statut": "mesure", "source": "verification"}},
                           {"id": "chambre_2"}, {"id": "cuisine_1"}]}
    apres, changements = mp.appliquer_les_finitions(logement, votes)
    pieces = {p["id"]: p for p in apres["pieces"]}
    assert pieces["sejour_1"]["corniche"]["choix"] == "moulure" and pieces["sejour_1"]["corniche"]["statut"] == "estime"
    assert pieces["sejour_1"]["plinthes"]["choix"] == "bois"
    assert pieces["chambre_1"]["corniche"]["choix"] == "moulure" and pieces["chambre_1"]["corniche"]["statut"] == "mesure"  # la personne garde la main
    assert pieces["chambre_2"]["corniche"]["choix"] == "simple" and "corniche" not in pieces["cuisine_1"]
    assert {(c["piece"], c["champ"]) for c in changements} == {("sejour_1", "corniche"), ("sejour_1", "plinthes"), ("chambre_2", "corniche")}
    # à égalité de voix, la corniche la plus ouvragée (une moulure vue de loin passe pour une bande simple, pas l'inverse)
    egal = mp.appliquer_les_finitions({"pieces": [{"id": "p"}]}, {"p": {"corniche": {"simple": ["a"], "moulure": ["b"]}}})[0]
    assert egal["pieces"][0]["corniche"]["choix"] == "moulure"
    assert defauts_des_murs({"corniche": "rococo"}) != [] and defauts_des_murs({"corniche": "simple", "plinthes": "bois"}) == []


def test_un_marbre_blanc_dit_par_la_lecture_est_la_photo_d_un_vrai_marbre():
    from moteur.matieres import MURS_SEULEMENT, NOMS_SOLS

    assert mp.pierre_dite("marbre blanc veiné, grand format") == "marbre_blanc_veine"
    assert mp.pierre_dite("grands carreaux beiges") is None and mp.pierre_dite("marbre noir") is None
    assert "marbre_blanc_veine" in NOMS_SOLS and "marbre_blanc_veine" in MURS_SEULEMENT  # au catalogue, jamais pour un sol
    m = [_mesure("photo-11", [229, 221, 211], sorte="faience", dit="marbre blanc veiné, grand format")]
    m[0]["carrelage"] = {"carreau": [0.6, 0.6]}
    logement = {"pieces": [{"id": "sejour_1", "contour": [[0, 0], [3, 0], [3, 3], [0, 3]]}]}
    lg, changements, _ = mp.appliquer(logement, m)
    r = lg["pieces"][0]["revetements"][0]
    assert r["matiere"] == "marbre_blanc_veine" and "couleur" not in r and "carrelage" not in r
