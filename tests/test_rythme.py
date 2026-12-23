"""Le rythme du film (moteur/cinema/rythme.py ; NT, 22/12/2026 : « passages rapides, pièces plus longues ») : vite entre les pièces,
jamais plus vite qu'avant dans une pièce, la fin devant la fenêtre intacte, le même chemin, et un contrôleur qui le sait."""
import json

import numpy as np
import pytest

from moteur import promeneur as pm
from moteur.cinema import controle, rythme, trajectoire
from moteur.cinema.reglages import IPS
from moteur.cinema.vu import pieces_a_montrer
from tests.test_controle import _piece, _vol
from tests.test_petites_pieces import _logement, _voir


@pytest.fixture(scope="module")
def films():
    """Le même logement, filmé sans puis avec le rythme."""
    log = _logement()
    with pytest.MonkeyPatch.context() as m:
        m.setattr(rythme, "ACTIF", False)
        avant = pm.vol(log)
    return log, avant, pm.vol(log)


@pytest.fixture(scope="module")
def mesures(films):
    """Image par image du film sans rythme : la vitesse que le rythme lui donne, et ce que l'image montre."""
    log, avant, _ = films
    f = controle.par_image(avant["trajet"])
    positions, voir = np.stack([f["x"], f["y"]], 1), _voir(log)
    contours = {p["id"]: [tuple(q) for q in p["contour"]] for p in log["pieces"] if p["id"] in pieces_a_montrer(log)}
    vu = [rythme.part_utile(voir.rayons(tuple(q)), q, float(c), voir, contours) for q, c in zip(positions, f["cap"])]
    vitesses = rythme.rythme(positions, f["cap"], voir, log, int(trajectoire.FIN_POSE_S * IPS))
    return positions, f["cap"], vitesses, np.array([u for u, _ in vu]), np.array([p for _, p in vu], object)


def test_ce_que_montre_une_image():
    """Le séjour vu de sa porte se montre ; le mur à 60 cm, ou l'entrée, ne montrent rien."""
    log = _logement()
    voir = _voir(log)
    contours = {i: [tuple(q) for q in next(p for p in log["pieces"] if p["id"] == i)["contour"]] for i in pieces_a_montrer(log)}
    def part(xy, cap):
        return rythme.part_utile(voir.rayons(xy), xy, cap, voir, contours)
    part_sejour, piece = part((4.8, 2.5), 0.0)
    assert piece == "sejour_1" and part_sejour > 0.8
    assert part((8.3, 0.8), 0.0)[0] < 0.3  # le nez sur le mur, à côté de la fenêtre
    assert part((3.6, 3.2), 90.0) == (0.0, None)


def test_vite_entre_les_pieces_jamais_dans_une_piece(mesures):
    _, _, vitesses, utile, piece = mesures
    rien = utile < 0.15  # entre la salle de bains et le séjour
    assert rien.sum() > 0.5 * IPS and (1 / vitesses[rien]).sum() < 0.6 * rien.sum()
    for ici in ("salle_de_bain_1", "sejour_1"):
        montre = (piece == ici) & (utile > 0.9 * utile[piece == ici].max())
        assert montre.sum() > 1.5 * IPS and np.median(vitesses[montre]) <= 1.0
        # bien montrée, elle reste au moins aussi longtemps à l'écran (au quart de seconde près : le passage d'à côté accélère en douceur)
        assert (1 / vitesses[montre]).sum() >= montre.sum() - 0.25 * IPS
    assert abs(vitesses[-int(trajectoire.FIN_POSE_S * IPS) // 2:] - 1).max() < 0.05  # la fin devant la fenêtre garde son temps


def test_le_meme_chemin_a_un_autre_rythme(films, mesures):
    """Le rythme ne change que l'heure : le départ, l'arrivée et tous les points du chemin restent ceux d'avant."""
    positions, caps, vitesses, _, _ = mesures
    (chemin, regard), vifs = rythme.appliquer(vitesses, positions, caps)
    assert np.allclose(chemin[0], positions[0]) and np.linalg.norm(chemin[-1] - positions[-1]) < 0.02
    assert max(np.linalg.norm(positions - q, axis=1).min() for q in chemin) < 0.03
    assert vifs and all(0 <= a < b <= len(chemin) / IPS + 0.05 for a, b in vifs)
    # la rotation reste sous ce que l'œil suit
    assert np.abs(np.gradient(regard) * IPS).max() < controle.ROTATION_MAX_VIF
    # un rythme de 1 partout : exactement le même film
    (pareil,), rien = rythme.appliquer(np.ones(len(caps)), caps)
    assert np.allclose(pareil, caps) and rien == []


def test_le_film_gagne_a_etre_rythme(films):
    log, avant, apres = films
    assert avant["passages_vifs"] == [] and apres["passages_vifs"]
    json.dumps(apres["passages_vifs"])  # écrit dans balade.json par la chaîne d'Unreal
    a, b = controle.controler(log, avant), controle.controler(log, apres)
    assert b["note"] >= a["note"]
    for piece in ("salle_de_bain_1", "sejour_1"):  # chaque pièce, au moins le temps d'avant ou celui qu'elle mérite
        assert b["vu_par_piece"][piece]["secondes"] >= min(a["vu_par_piece"][piece]["secondes"], 4.5) - 0.3
    assert not {"rotation", "a_coup", "piece_trop_vite"} & {d["genre"] for d in b["defauts"]}


def test_un_passage_rapide_n_est_pas_une_secousse():
    """Un demi-tour à 100 °/s : trop vite dans une pièce, voulu dans un passage ; à 250 °/s, trop vite partout."""
    def demi_tour(vitesse_deg_s, vifs):
        n = int(180 / vitesse_deg_s * IPS / 2) + 1
        caps = [0.0] * 24 + list(np.linspace(0, 180, n)) + [180.0] * 24
        vol = _vol([[3.0, 2.0, 1.6, c, -7.0] for c in caps]) | {"passages_vifs": vifs}
        return "rotation" in {d["genre"] for d in controle.controler(_piece(), vol, budget_s=60)["defauts"]}
    assert demi_tour(100.0, []) and not demi_tour(100.0, [[1.5, 4.5]])
    assert demi_tour(250.0, [[1.5, 4.5]])
