"""Le bâti ajusté à ses photos (moteur/ajuster_aux_photos.py, 10/12/2026)."""
from moteur import ajuster_aux_photos as aj
from moteur import fidelite_photos as fp
from moteur.note_d_ensemble import rectangle_vu

CAMS = [[0.5, 2.0, 1.4, 0.0, 0.0, 400.0, 400.0, 300.0], [2.0, 0.3, 1.4, 90.0, 0.0, 400.0, 400.0, 300.0]]
PIECE = [[0, 0], [6, 0], [6, 5], [0, 5]]


def _vues(vrai):
    return [(cam, 800, 600, rectangle_vu(fp._points_du_meuble(vrai), cam, 800, 600)) for cam in CAMS]


def test_un_volume_mal_place_retrouve_la_place_que_montrent_ses_photos():
    vrai = {"categorie": "caisson", "position": [3.5, 2.5], "face": 0.0, "dimensions": [1.2, 0.8, 2.5]}
    faux = {**vrai, "position": [2.7, 3.1], "dimensions": [1.8, 1.0, 2.5]}
    m, avant, apres = aj.ajuster(faux, _vues(vrai), PIECE)
    assert avant < 0.6 and apres > 0.85
    assert abs(m["position"][0] - 3.5) < 0.25 and abs(m["position"][1] - 2.5) < 0.25


def test_un_volume_deja_juste_ne_bouge_pas():
    vrai = {"categorie": "caisson", "position": [3.5, 2.5], "face": 0.0, "dimensions": [1.2, 0.8, 2.5]}
    m, avant, apres = aj.ajuster(vrai, _vues(vrai), PIECE)
    assert m is vrai and avant == apres


def test_il_ne_vient_pas_boucher_une_photo_qui_ne_le_montre_pas():
    """(essai n46) Le volume bleu d'app-001, déplacé d'après les seules photos qui le voient, bouchait la photo de l'entrée."""
    vrai = {"categorie": "caisson", "position": [3.5, 2.5], "face": 0.0, "dimensions": [1.2, 0.8, 2.5]}
    faux = {**vrai, "position": [2.7, 3.1]}
    autre = [5.6, 2.5, 1.4, 0.0, 0.0, 400.0, 400.0, 300.0]  # au fond, tournée vers l'est : ne voit pas le volume
    m, _, _ = aj.ajuster(faux, _vues(vrai), PIECE, absents=[(autre, 800, 600)])
    from shapely.geometry import Point
    assert Point(5.6, 2.5).distance(Point(*m["position"])) > aj.RECUL_APPAREIL_M
    assert aj.accord(m, [], [(autre, 800, 600)]) == 0.0
