"""Le sens des portes d'après les photos (moteur/sens_des_portes.py, 7/12/2026)."""
import numpy as np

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


def test_un_battant_que_la_photo_ne_montre_pas_est_retourne():
    """Aucune porte lue sur la photo : le battant ouvert par défaut (dans la chambre, vu par la porte) tiendrait une part de
    l'image ; contredit, il prend une façon de s'ouvrir que la photo ne contredit pas."""
    logement = _logement()
    logement["pieces"][1]["contour"] = [[4, 0], [7, 0], [7, 4], [4, 4]]  # la chambre, plus petite : la porte s'y ouvre par défaut
    logement["murs"][1]["debut"], logement["murs"][1]["fin"] = [7, 0], [7, 4]
    logement["murs"][0]["fin"], logement["murs"][2]["debut"] = [7, 0], [7, 4]
    camera = {"camera": {**CAMERA["camera"], "x": 6.5, "y": 0.5, "cap": 135.0}, "largeur": 1200, "hauteur": 800}  # dans la chambre
    fiche, objets = {"cameras": {"photo-01": camera}}, {"photo-01": [{"numero": 1, "sorte": "table", "boite": [0, 0, 600, 400]}]}
    contres = sp.contre(logement, fiche, objets)
    assert len(contres) == 4
    dans_la_chambre = [c for c in contres if c["gauche"] is False]  # M5 monte : sa droite est vers la chambre
    assert all(c["part"] >= sp.CONTRE_MAX and c["photos"] == ["photo-01"] for c in dans_la_chambre)
    # dans le séjour, gonds au début : caché par la cloison (gonds au bout, on le verrait par la porte)
    assert next(c for c in contres if (c["gauche"], c["au_debut"]) == (True, True))["part"] == 0
    dits = []
    neuf, changements = sp.appliquer(logement, [], journal=dits.append, contres=contres)
    assert neuf["ouvertures"][0]["sens"] == {"charniere": "debut", "ouvre_vers": "gauche"}
    assert changements[0]["contre"] == ["photo-01"] and len(dits) == 1
    # la même photo avec une « porte » lue sur le battant : plus rien contre lui, rien n'est changé
    boite = next(fp.rectangle_dans_la_photo(k["points"], camera_depuis_dict(camera["camera"]), 1200, 800)
                 for k in sp.cas_d_une_porte(logement, logement["ouvertures"][0]) if (k["gauche"], k["au_debut"]) == (False, True))
    lus = {"photo-01": [{"numero": 1, "sorte": "porte", "boite": boite}]}
    contres = sp.contre(logement, fiche, lus)
    assert next(c for c in contres if (c["gauche"], c["au_debut"]) == (False, True))["part"] == 0
    # … et un sens déjà dit n'est jamais retourné
    logement["ouvertures"][0]["sens"] = {"charniere": "debut", "ouvre_vers": "droite"}
    neuf, changements = sp.appliquer(logement, [], contres=sp.contre(logement, fiche, objets))
    assert changements == [] and neuf["ouvertures"][0]["sens"] == {"charniere": "debut", "ouvre_vers": "droite"}


def test_un_sens_vu_qui_barrerait_un_passage_est_ecarte():
    """9/12/2026 (app-002, porte du séjour) : un battant « vu ouvert » posé contre le mur, en plein devant une autre porte, n'est
    pas gardé ; la même porte vue ouverte de l'autre façon (gonds à l'autre bout) l'est."""
    murs = [{"id": "M1", "debut": [-2, 0], "fin": [8, 0], "epaisseur": 0.1}, {"id": "M2", "debut": [8, 0], "fin": [8, 4], "epaisseur": 0.1},
            {"id": "M3", "debut": [8, 4], "fin": [-2, 4], "epaisseur": 0.1}, {"id": "M4", "debut": [-2, 4], "fin": [-2, 0], "epaisseur": 0.1},
            {"id": "M5", "debut": [4, 0], "fin": [4, 4], "epaisseur": 0.1}, {"id": "M6", "debut": [4, 2], "fin": [8, 2], "epaisseur": 0.1}]
    pieces = [{"id": "sejour_1", "nom": "Séjour", "type": "sejour", "contour": [[-2, 0], [4, 0], [4, 4], [-2, 4]]},
              {"id": "entree_1", "nom": "Entrée", "type": "entree", "contour": [[4, 0], [8, 0], [8, 2], [4, 2]]},
              {"id": "chambre_1", "nom": "Chambre", "type": "chambre", "contour": [[4, 2], [8, 2], [8, 4], [4, 4]]}]
    logement = {"hauteur_sous_plafond": 2.5, "murs": murs, "pieces": pieces, "ouvertures": [
        {"id": "O1", "type": "porte", "mur": "M6", "position": 0.05, "largeur": 0.9, "hauteur": 2.04, "allege": 0.0},  # entrée - chambre
        {"id": "O2", "type": "porte", "mur": "M5", "position": 1.0, "largeur": 0.8, "hauteur": 2.04, "allege": 0.0}]}  # séjour - entrée
    o1 = logement["ouvertures"][0]
    vers_l_entree = [k for k in sp.cas_d_une_porte(logement, o1)[1:] if k["centre"][1] < 2]
    devant_o2 = next(k for k in vers_l_entree if k["au_debut"])  # gonds contre la cloison M5 : le battant couvre la porte O2
    ailleurs = next(k for k in vers_l_entree if not k["au_debut"])
    dits = []
    voix = [{"photo": "photo-01", "numero": 1, "porte": "O1", "gauche": devant_o2["gauche"], "au_debut": True, "recouvrement": 0.6, "fermee": 0.0}]
    neuf, changements = sp.appliquer(logement, voix, journal=dits.append)
    assert changements == [] and "sens" not in neuf["ouvertures"][0] and "barrerait un passage" in dits[0]
    # une voix plus faible pour l'autre façon : c'est elle qui est prise
    voix.append({**voix[0], "gauche": ailleurs["gauche"], "au_debut": False, "recouvrement": 0.4})
    neuf, changements = sp.appliquer(logement, voix)
    assert neuf["ouvertures"][0]["sens"] == {"charniere": "fin", "ouvre_vers": "gauche" if ailleurs["gauche"] else "droite"}


def test_chaque_battant_d_une_porte_double_fait_la_moitie_de_l_ouverture():
    d = _logement()
    o = d["ouvertures"][0]
    o.update(largeur=1.4, dessin_porte={"battants": 2, "statut": "estime", "source": "photo-01"})
    for k in sp.cas_d_une_porte(d, o)[1:]:
        x, y = k["points"][:, 0], k["points"][:, 1]
        assert abs(x.max() - x.min() - 0.7) < 1e-6 and abs(y[0] - (1.5 if k["au_debut"] else 2.9)) < 1e-6
    assert abs(np.ptp(sp.cas_d_une_porte(d, o)[0]["points"][:, 1]) - 1.4) < 1e-6  # fermée : toute la largeur


def test_un_passage_sans_porte_ne_prend_pas_le_battant_d_une_autre():
    """(26/12/2026) Les photos n'y montrent aucun battant (moteur/dessin_portes.py) : une « porte » lue par là est une autre porte."""
    d = _logement()
    portes = [o for o in d["ouvertures"] if o["type"] == "porte"]
    assert len(sp._avec_battant(d)) == len(portes) > 0
    portes[0]["dessin_porte"] = {"battants": 0, "statut": "estime", "source": "photo-01"}
    assert portes[0]["id"] not in {o["id"] for o in sp._avec_battant(d)}
    assert portes[0]["id"] not in {c["porte"] for c in sp.contre(d, {"cameras": {}}, {})}
