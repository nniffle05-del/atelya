"""Brique photos : familles de sols, vignettes, classificateur, votes et vérité (moteur/reconnaitre_sols.py)."""
import numpy as np

from moteur.matieres import NOMS_SOLS
from moteur.reconnaitre_sols import (FAMILLES, Classifieur, famille, familles_verite, matieres_verite, vignettes, voter)


def test_chaque_matiere_a_sa_famille():
    assert famille("point_de_hongrie") == famille("hongrie_naturel") == "point_de_hongrie"
    assert famille("parquet_batons_rompus") == "batons_rompus"
    assert famille("chene_clair_photo") == famille("stratifie") == "lames"
    assert famille("carreaux_cubes") == famille("tomettes") == "carreaux"
    assert {famille(m) for m in NOMS_SOLS} == set(FAMILLES)


def test_vignettes_seulement_la_ou_le_sol_est_vu():
    image = np.full((300, 300, 3), 100, np.uint8)
    finesse = np.zeros((300, 300), np.float32)
    finesse[:, :150] = 1.0  # moitié gauche vue
    v, centres, f = vignettes(image, finesse, resolution=0.01, taille_m=1.0, pas_m=0.25, sortie_px=56)
    assert len(v) > 0 and v.shape[1:] == (56, 56, 3)
    assert (centres[:, 1] <= 100).all()  # aucune vignette au-delà de la partie vue
    assert np.allclose(f, 1.0)


def test_le_classificateur_apprend_deux_nuages():
    alea = np.random.default_rng(0)
    a = alea.normal(0, 1, (50, 8)) + np.r_[3, 0, 0, 0, 0, 0, 0, 0]
    b = alea.normal(0, 1, (50, 8)) - np.r_[3, 0, 0, 0, 0, 0, 0, 0]
    X = np.concatenate([a, b]).astype(np.float32)
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    y = np.r_[np.zeros(50, int), np.ones(50, int)]
    clf = Classifieur(8, ("x", "y"))
    assert clf.apprendre(X, y) > 0.9
    assert Classifieur.depuis(clf.etat()).probabilites(X[:3]).argmax(1).tolist() == [0, 0, 0]


def test_voter_ajoute_aux_cases_du_centre():
    votes = np.zeros((16, 16, 2))
    # vignette d'1 m centrée à 2 m du coin (pixel 200 à 1 cm) : cases de 25 cm n° 7 à 9 (sa moitié centrale)
    voter(votes, np.array([[200.0, 200.0]]), np.array([[0.9, 0.1]]), np.array([1.0]), resolution=0.01, case=0.25)
    assert votes[0, 0].sum() == 0 and votes[11, 11].sum() == 0  # loin du centre : rien
    assert votes[8, 8, 0] > votes[8, 8, 1] > 0
    assert (votes[..., 0] > 0).sum() == 9


def test_verite_zone_dans_une_piece():
    logement = {"pieces": [{"id": "sejour", "contour": [[0, 0], [6, 0], [6, 4], [0, 4]],
                            "sol": {"matiere": "point_de_hongrie"},
                            "zones_sol": [{"contour": [[4, 0], [6, 0], [6, 4], [4, 4]], "sol": {"matiere": "carreaux_cubes"}}]},
                           {"id": "chambre", "contour": [[0, 4], [3, 4], [3, 7], [0, 7]]}]}
    X, Y = np.array([1.0, 5.0, 1.0, 9.0]), np.array([1.0, 2.0, 5.0, 9.0])
    assert list(matieres_verite(logement, X, Y)) == ["point_de_hongrie", "carreaux_cubes", "", ""]
    assert list(familles_verite(logement, X, Y)) == [FAMILLES.index("point_de_hongrie"), FAMILLES.index("carreaux"), -1, -1]


def test_une_case_vue_seulement_comme_meuble_reste_inconnue():
    from moteur.reconnaitre_sols import CLASSES_AVEC_MEUBLE, CarteDesSols, MEUBLE
    votes = np.zeros((1, 3, len(CLASSES_AVEC_MEUBLE)))
    votes[0, 0, FAMILLES.index("carreaux")] = 0.2
    votes[0, 0, CLASSES_AVEC_MEUBLE.index(MEUBLE)] = 0.9  # surtout un meuble, un peu de carreaux vus
    votes[0, 1, CLASSES_AVEC_MEUBLE.index(MEUBLE)] = 1.0  # rien que du meuble
    carte = CarteDesSols(votes, (0.0, 1.0), 0.25, CLASSES_AVEC_MEUBLE)
    assert carte.famille().tolist() == [[FAMILLES.index("carreaux"), -1, -1]]
    assert carte.vue().tolist() == [[True, False, False]]
    assert carte.part_meuble()[0, 1] == 1.0 and carte.part_meuble()[0, 2] == 0.0


def test_axe_des_murs_suit_les_grands_cotes_pas_un_pan_en_biais():
    import math
    from moteur.reconnaitre_sols import axe_des_murs
    # une pièce droite avec un petit pan coupé à 45° : l'axe reste celui des murs
    assert abs(axe_des_murs([[0, 0], [6, 0], [6, 3], [5, 4], [0, 4]])) < 1e-6
    # la même pièce tournée de 20°
    a = math.radians(20)
    tournee = [[x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)] for x, y in [[0, 0], [6, 0], [6, 4], [0, 4]]]
    assert abs(axe_des_murs(tournee) - a) < 1e-6


def test_une_zone_pleine_devient_un_rectangle_droit():
    from moteur.reconnaitre_sols import rectangle_d_une_zone
    # les coins d'une tache presque rectangulaire (un coin manquant) : 3,75 m² dans un rectangle de 2 × 2 m
    coins = np.array([[0, 0], [2, 0], [2, 1.5], [1.5, 2], [0, 2]], float)
    assert sorted(map(tuple, rectangle_d_une_zone(coins, 3.75, 0.0))) == [(0, 0), (0, 2), (2, 0), (2, 2)]
    # une tache en diagonale (un tiers du rectangle) garde son enveloppe
    assert rectangle_d_une_zone(np.array([[0, 0], [1, 0], [4, 3], [4, 4], [3, 4], [0, 1]], float), 5.0, 0.0) is None
    # coupée par un mur en biais, la part HORS de la pièce ne compte pas
    piece = [[0, 0], [4, 0], [4, 2], [2, 4], [0, 4]]  # le coin (4, 4) est hors de la pièce
    assert rectangle_d_une_zone(np.array([[0, 0], [4, 0], [4, 2], [2, 4], [0, 4]], float), 10.0, 0.0, piece) is not None
    assert rectangle_d_une_zone(np.array([[0, 0], [4, 0], [4, 2], [2, 4], [0, 4]], float), 10.0, 0.0) is None


def test_une_zone_va_jusqu_au_mur_qui_lui_fait_face_de_pres():
    """Le carrelage d'une cuisine ouverte n'est vu que DEVANT les meubles : sa zone s'arrêtait à 20 ou 40 cm des murs, et une
    bande du sol principal restait le long du mur dans la maquette sans meubles (app-001, 11/12/2026)."""
    import math

    from moteur.reconnaitre_sols import jusqu_aux_murs
    piece = [[0, 0], [6, 0], [6, 4], [0, 4]]
    zone = [[0.4, 1.5], [3.0, 1.5], [3.0, 3.8], [0.4, 3.8]]  # à 40 cm du mur de gauche, 20 cm du mur du haut, loin des deux autres
    assert sorted(map(tuple, jusqu_aux_murs(zone, 0.0, piece))) == [(0, 1.5), (0, 4), (3, 1.5), (3, 4)]
    loin = [[1.0, 1.0], [3.0, 1.0], [3.0, 3.0], [1.0, 3.0]]  # à 1 m de tout mur : rien ne bouge
    assert jusqu_aux_murs(loin, 0.0, piece) == loin
    # un mur en gradin : celui qui ne fait face qu'à un bout du côté ne compte pas, l'autre (à 70 cm) tire la zone
    en_l = [[0, 0], [6, 0], [6, 4], [2.5, 4], [2.5, 3.5], [0, 3.5]]
    assert max(y for _, y in jusqu_aux_murs([[0.0, 1.0], [6.0, 1.0], [6.0, 3.3], [0.0, 3.3]], 0.0, en_l)) == 4.0
    # … et dans une pièce tournée de 30°, la même zone gagne la même surface (3 × 2,5 m)
    a = math.radians(30)
    tourner = lambda pts: [[x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)] for x, y in pts]
    r = jusqu_aux_murs(tourner(zone), a, tourner(piece))
    aire = 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1])))
    assert abs(aire - 7.5) < 0.01


def test_deux_rectangles_voisins_se_partagent_la_limite_la_ou_les_cases_la_mettent():
    from moteur.reconnaitre_sols import separer_les_rectangles
    rect = lambda x0, y0, x1, y1: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
    # un carrelage (y de 2 à 5) et des lames (y de 0 à 3) : les cases disent que la limite est à y = 2,5
    carreaux = {"contour": rect(0, 2, 4, 5), "rectangle": True, "cases": [[x + 0.125, y + 0.125] for x in np.arange(0, 4, 0.25) for y in np.arange(2.5, 5, 0.25)]}
    lames = {"contour": rect(0, 0, 4, 3), "rectangle": True, "cases": [[x + 0.125, y + 0.125] for x in np.arange(0, 4, 0.25) for y in np.arange(0, 2.5, 0.25)]}
    zones = [carreaux, lames]
    separer_les_rectangles(zones, 0.0)
    assert max(y for _, y in lames["contour"]) == min(y for _, y in carreaux["contour"]) == 2.5
    # une zone CONTENUE dans l'autre n'est pas coupée (la plus petite, posée la dernière, l'emporte)
    grande, petite = {"contour": rect(0, 0, 4, 4), "rectangle": True}, {"contour": rect(1, 1, 2, 2), "rectangle": True}
    separer_les_rectangles([grande, petite], 0.0)
    assert grande["contour"] == rect(0, 0, 4, 4) and petite["contour"] == rect(1, 1, 2, 2)
