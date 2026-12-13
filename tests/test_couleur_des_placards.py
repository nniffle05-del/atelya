"""La couleur d'un placard bâti réglée à l'image (moteur/couleur_des_placards.py, 13/12/2026)."""
import numpy as np

from moteur import blanc_vise as bv
from moteur import couleur_des_placards as cp
from moteur.teinte_photo import lineaire

PIECE = {"id": "chambre_1", "contour": [[0, 0], [5, 0], [5, 4], [0, 4]]}
LOGEMENT = {"hauteur_sous_plafond": 2.5, "pieces": [PIECE], "murs": [], "ouvertures": []}
# un dressing taupe contre le mur est (x = 5), tourné vers l'ouest : 3 m de large, 60 cm de profondeur, jusqu'au plafond
DRESSING = {"id": "reperage_5", "categorie": "placard", "bati": True, "piece": "chambre_1", "position": [4.7, 2.0], "face": 180.0,
            "dimensions": [3.0, 0.6, 2.5], "couleur": [168, 153, 138]}
CAM = [0.5, 2.0, 1.5, 0.0, 0.0, 200.0, 200.0, 150.0]  # au bord ouest, tourné vers l'est : le dressing en face (image 400 × 300)
TAUPE, GRIS = (190, 176, 167), (179, 174, 169)


def image(couleur):
    im = np.zeros((300, 400, 3), np.uint8)
    im[:] = couleur
    return im


def test_seul_un_placard_bati_de_couleur_est_regle():
    blanc = {**DRESSING, "id": "b", "couleur": [240, 240, 236]}  # un placard blanc suit le blanc des murs
    armoire = {**DRESSING, "id": "a", "bati": False}  # une armoire posée n'est pas de la base
    sans = {k: v for k, v in DRESSING.items() if k != "couleur"}
    cheminee = {**DRESSING, "id": "c", "categorie": "cheminee", "bati": None}
    assert cp.a_regler({"meubles": [DRESSING, blanc, armoire, sans, cheminee]}) == [DRESSING]
    assert cp.a_regler({}) == []


def test_les_points_sont_sur_la_facade_a_l_ecart_de_ses_bords():
    pts = cp.points_de_la_facade(DRESSING)
    assert len(pts) > 300
    assert np.allclose(pts[:, 0], 4.7 - 0.3 - cp.DEVANT_M)  # devant ses portes, du côté de la pièce
    assert pts[:, 1].min() >= 0.5 + cp.BORD - 1e-9 and pts[:, 1].max() <= 3.5 - cp.BORD + 1e-9
    assert pts[:, 2].min() >= cp.BORD - 1e-9 and pts[:, 2].max() <= 2.5 - cp.BORD + 1e-9
    assert len(cp.points_de_la_facade({**DRESSING, "dimensions": [0.2, 0.6, 2.5]})) == 0  # trop étroit : aucun point


def test_l_appareil_doit_etre_en_face_de_la_facade():
    assert cp.devant(DRESSING, CAM)
    assert not cp.devant(DRESSING, [4.3, 2.0, 1.5])  # collé à elle (10 cm)
    assert not cp.devant(DRESSING, [4.8, 2.0, 1.5])  # dans le placard : un appareil mal placé


def test_les_points_de_mur_caches_par_un_placard():
    cache = cp.derriere([DRESSING])
    murs = np.array([[5.0, 2.0, 1.5],    # le mur derrière lui
                     [5.0, 0.2, 1.5],    # le même mur, plus loin que son bout
                     [0.0, 2.0, 1.5],    # le mur d'en face
                     [4.6, 0.45, 1.5]])  # à 5 cm de son flanc
    assert cache(murs).tolist() == [True, False, False, True]
    assert cp.derriere([])(murs).tolist() == [False] * 4


def test_la_facade_se_lit_aux_memes_points_sur_la_photo_et_sur_l_image():
    p, q = cp.paires(DRESSING, PIECE, image(TAUPE), image(GRIS), CAM, CAM)
    assert len(p) == len(q) > 300
    assert np.allclose(p, lineaire(np.array(TAUPE))) and np.allclose(q, lineaire(np.array(GRIS)))
    # un objet lu devant lui (un lit) cache une part de la façade : ces points ne sont pas lus
    moins, _ = cp.paires(DRESSING, PIECE, image(TAUPE), image(GRIS), CAM, CAM, autres=[[150, 0, 200, 300]])
    assert 0 < len(moins) < len(p)
    # l'image de la maquette deux fois plus petite que la photo : chacune son appareil
    petit = CAM[:5] + [100.0, 100.0, 75.0]
    p2, q2 = cp.paires(DRESSING, PIECE, image(TAUPE), image(GRIS)[::2, ::2], CAM, petit)
    assert len(p2) > 300 and np.allclose(q2, lineaire(np.array(GRIS)))
    # un appareil qui n'est pas en face ne lit rien
    assert len(cp.paires(DRESSING, PIECE, image(TAUPE), image(GRIS), [4.8, 2.0, 1.5, 180.0, 0.0, 200.0, 200.0, 150.0], CAM)[0]) == 0


def test_le_rectangle_d_un_placard_bati_n_ecarte_pas_sa_propre_facade():
    objets = [{"sorte": "placard", "dit": "dressing toute hauteur, taupe", "boite": [300, 0, 400, 300]},
              {"sorte": "placard", "dit": "armoire blanche à deux portes", "boite": [0, 0, 50, 300]},
              {"sorte": "lit", "dit": "beige", "boite": [100, 150, 300, 300]},
              {"sorte": "autre", "dit": "niche blanche du dressing", "boite": [320, 20, 380, 120]}]
    assert cp.boites_des_autres(objets) == [[0, 0, 50, 300], [100, 150, 300, 300], [320, 20, 380, 120]]
    assert cp.boites_des_autres(None) is None  # photo non lue


def test_une_facade_aussi_blanche_que_ses_murs_n_est_pas_de_couleur():
    blanc = lineaire(np.array([207, 206, 205]))
    assert cp.blanc_sur_la_photo(lineaire(np.array([204, 203, 201])), blanc)
    assert not cp.blanc_sur_la_photo(lineaire(np.array(TAUPE)), blanc)


def test_le_blanc_des_murs_se_lit_sans_les_points_caches_par_un_placard():
    photo, rendu = image((207, 206, 205)), image((193, 193, 193))
    tout = bv.rapports_d_une_vue(photo, rendu, CAM, CAM, LOGEMENT, PIECE, None, bv.POINTS_PEU)
    sans = bv.rapports_d_une_vue(photo, rendu, CAM, CAM, LOGEMENT, PIECE, None, bv.POINTS_PEU, sauf=cp.derriere([DRESSING]))
    assert tout is not None and sans is not None and 0 < sans["points"] < tout["points"]
    assert np.allclose(sans["blanc_photo"], lineaire(np.array([207, 206, 205])))
    # tous les points écartés : pas de blanc mesuré
    assert bv.rapports_d_une_vue(photo, rendu, CAM, CAM, LOGEMENT, PIECE, None, bv.POINTS_PEU,
                                 sauf=lambda pts: np.ones(len(pts), bool)) is None


def test_blender_tient_le_meme_blanc_que_le_moteur():
    """poser_meubles.py tourne dans Blender, sans le moteur : il recopie le seuil du blanc ; les deux doivent rester égaux
    (un placard blanc compte comme un mur blanc quand la vue règle sa clarté, pas un placard de couleur)."""
    import re
    from pathlib import Path
    texte = (Path(__file__).resolve().parents[1] / "moteur" / "blender" / "poser_meubles.py").read_text(encoding="utf-8")
    assert int(re.search(r"^BLANC_DIT = (\d+)", texte, re.M).group(1)) == cp.BLANC_DIT
