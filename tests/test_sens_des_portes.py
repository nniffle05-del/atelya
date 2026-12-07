"""Le sens des portes d'après les photos (moteur/sens_des_portes.py, 7/12/2026)."""
from moteur import fidelite_photos as fp
from moteur import sens_des_portes as sp
from moteur.camera_photo import camera_depuis_dict


def _logement() -> dict:
    """Deux pièces côte à côte, séparées par une cloison (M5, de bas en haut) percée d'une porte."""
    murs = [{"id": "M1", "debut": [0, 0], "fin": [8, 0], "epaisseur": 0.2}, {"id": "M2", "debut": [8, 0], "fin": [8, 4], "epaisseur": 0.2},
            {"id": "M3", "debut": [8, 4], "fin": [0, 4], "epaisseur": 0.2}, {"id": "M4", "debut": [0, 4], "fin": [0, 0], "epaisseur": 0.2},
            {"id": "M5", "debut": [4, 0], "fin": [4, 4], "epaisseur": 0.1}]
    pieces = [{"id": "sejour_1", "nom": "Séjour", "type": "sejour", "contour": [[0, 0], [4, 0], [4, 4], [0, 4]]},
              {"id": "chambre_1", "nom": "Chambre", "type": "chambre", "contour": [[4, 0], [8, 0], [8, 4], [4, 4]]}]
    return {"hauteur_sous_plafond": 2.5, "murs": murs, "pieces": pieces,
            "ouvertures": [{"id": "O1", "type": "porte", "mur": "M5", "position": 1.5, "largeur": 0.8, "hauteur": 2.04, "allege": 0.0}]}


CAMERA = {"camera": {"x": 0.6, "y": 2.2, "z": 1.3, "cap": 0.0, "tangage": 0.0, "f": 600.0, "u0": 600.0, "v0": 400.0}, "largeur": 1200, "hauteur": 800}


def _boite(logement, gauche, au_debut):
    cas = next(k for k in sp.cas_d_une_porte(logement, logement["ouvertures"][0]) if (k["gauche"], k["au_debut"]) == (gauche, au_debut))
    return fp.rectangle_dans_la_photo(cas["points"], camera_depuis_dict(CAMERA["camera"]), 1200, 800)


def test_cinq_cas_par_porte_dont_la_porte_fermee():
    cas = sp.cas_d_une_porte(_logement(), _logement()["ouvertures"][0])
    assert [(k["gauche"], k["au_debut"]) for k in cas] == [(None, None), (True, True), (True, False), (False, True), (False, False)]
    # le mur M5 monte (de y = 0 à 4) : sa gauche est vers x décroissant ; gonds au début = en y = 1,5
    ouvert = cas[1]
    assert abs(ouvert["centre"][0] - 3.6) < 1e-6 and abs(ouvert["centre"][1] - 1.5) < 1e-6


def test_le_battant_vu_ouvert_sur_la_photo_donne_le_sens():
    logement = _logement()
    for gauche, au_debut in ((True, True), (True, False)):  # les deux battants ouverts vers le séjour, où est l'appareil
        boite = _boite(logement, gauche, au_debut)
        assert boite is not None
        voix = sp.lire(logement, {"cameras": {"photo-01": CAMERA}}, {"photo-01": [{"numero": 1, "sorte": "porte", "boite": boite}]})
        assert [(v["porte"], v["gauche"], v["au_debut"]) for v in voix] == [("O1", gauche, au_debut)]
        neuf, changements = sp.appliquer(logement, voix)
        assert neuf["ouvertures"][0]["sens"] == {"charniere": "debut" if au_debut else "fin", "ouvre_vers": "gauche"}
        assert changements[0]["photos"] == ["photo-01"] and "sens" not in logement["ouvertures"][0]  # l'entrée n'est pas touchée


def test_une_porte_vue_fermee_ne_donne_aucune_voix():
    logement = _logement()
    fermee = _boite(logement, None, None)
    assert sp.lire(logement, {"cameras": {"photo-01": CAMERA}}, {"photo-01": [{"numero": 1, "sorte": "porte", "boite": fermee}]}) == []
    # … ni un rectangle lu ailleurs dans l'image, ni un autre objet
    assert sp.lire(logement, {"cameras": {"photo-01": CAMERA}}, {"photo-01": [{"numero": 1, "sorte": "porte", "boite": [0, 0, 60, 80]},
                                                                             {"numero": 2, "sorte": "table", "boite": fermee}]}) == []


def test_un_sens_deja_dit_n_est_pas_change():
    logement = _logement()
    logement["ouvertures"][0]["sens"] = {"charniere": "debut", "ouvre_vers": "droite"}
    boite = _boite(logement, True, False)
    voix = sp.lire(logement, {"cameras": {"photo-01": CAMERA}}, {"photo-01": [{"numero": 1, "sorte": "porte", "boite": boite}]})
    dits = []
    neuf, changements = sp.appliquer(logement, voix, journal=dits.append)
    assert changements == [] and neuf["ouvertures"][0]["sens"] == {"charniere": "debut", "ouvre_vers": "droite"} and len(dits) == 1
