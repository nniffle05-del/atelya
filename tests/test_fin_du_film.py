"""La fin du film et les portes (22/12/2026) : le film découvre la dernière pièce en marchant et se pose devant sa fenêtre (NT :
« une belle vue, bien mise en avant »), les portes y sont ouvertes en grand, et une vitre n'est pas un mur."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from moteur import promeneur as pm
from moteur import realisateur as rz
from moteur.cinema import controle, navigation, planificateur, trajectoire
from moteur.cinema.reglages import IPS
from tests.test_petites_pieces import _logement


@pytest.fixture(scope="module")
def film():
    log = _logement()
    return log, pm.vol(log)


def test_le_film_finit_devant_la_fenetre_du_sejour(film):
    log, vol = film
    fin = vol["etapes"][-1]
    assert (fin["genre"], fin["piece"], fin["fenetre"]) == ("conclusion", "sejour_1", "Fsej")
    f = controle.par_image(vol["trajet"])
    # la vitre est sur le mur est (x = 9, face à 8,9 m), son milieu à y = 2,0 : la caméra est en face, à une distance permise
    assert 8.9 - max(planificateur.DEVANT_FENETRE_M) - 0.1 <= f["x"][-1] <= 8.9 - min(planificateur.DEVANT_FENETRE_M) + 0.1
    assert abs(f["y"][-1] - 2.0) < 0.15
    assert abs((f["cap"][-1] + 180) % 360 - 180) < 12  # elle regarde dehors…
    pose = slice(-int((trajectoire.FIN_POSE_S - 0.3) * IPS), None)
    assert np.ptp(f["x"][pose]) < 0.03 and np.ptp(f["y"][pose]) < 0.03  # … et y reste
    genres = {d["genre"] for d in controle.controler(log, vol)["defauts"]}
    assert "fin_ratee" not in genres and "recul" not in genres


def test_le_film_ne_finit_pas_devant_une_petite_fenetre():
    """Une fenêtre de 60 cm ne fait pas le quart de la largeur de l'image : devant elle, on finirait sur du mur, et le film finit au cœur
    de la pièce. Celle du séjour d'app-004 (1,18 m) reste une fin, même vue de 2,1 m : c'est la vue que NT a validée (23/12/2026)."""
    log = _logement()
    fenetre = next(o for o in log["ouvertures"] if o["id"] == "Fsej")
    fenetre.update(position=1.7, largeur=0.6)
    sejour = next(p for p in log["pieces"] if p["id"] == "sejour_1")
    portes = navigation.portes_ouvertes(log)
    carte = navigation.Carte(log, portes, hauteur_camera=1.6)
    voir = rz.Scene2D(log)
    assert planificateur._devant_la_fenetre(log, sejour, carte, carte.libre, voir) is None
    fenetre.update(position=1.4, largeur=1.18)
    voir = rz.Scene2D(log)
    loin_seulement = lambda p, cap: 0.0 if 8.9 - p[0] > 2.0 else 1.0  # de plus près, on verrait ce que les photos ne montrent pas
    fin = planificateur._devant_la_fenetre(log, sejour, carte, carte.libre, voir, loin_seulement)
    assert fin["fenetre"] == "Fsej" and abs(8.9 - carte.xy(fin["case"])[0] - 2.1) < 0.05


def test_la_derniere_piece_se_decouvre_sans_s_arreter(film):
    log, vol = film
    assert vol["controle"]["resume"].get("piece_mal_montree") is None
    vue = vol["etapes"][-2]
    assert vue["genre"] == "point_de_vue" and vue["piece"] == "sejour_1" and not vue.get("seuil")
    f = controle.par_image(vol["trajet"])
    d = np.hypot(f["x"] - vue["xy"][0], f["y"] - vue["xy"][1])
    vitesse = np.hypot(np.gradient(f["x"]), np.gradient(f["y"])) * IPS
    assert vitesse[int(np.argmin(d))] > 0.2


def test_dans_le_film_une_porte_est_ouverte_en_grand():
    log = _logement()
    portes = {p["id"]: p for p in navigation.portes_ouvertes(log)}
    p = portes["Psej"]
    assert abs(p["angle_deg"]) == 170.0
    voir = rz.Scene2D(log)
    bout = (np.asarray(p["battant"][1]) + np.asarray(p["battant"][2])) / 2
    assert voir.distance_aux_obstacles(bout)[0] > 0  # contre le mur, pas dedans
    # un meuble contre ce mur : la porte s'arrête avant lui
    x, y = bout
    log["meubles"].append({"id": "buffet", "position": [float(x) + 0.12, float(y)], "face": 0.0, "dimensions": [0.6, 0.4, 0.9]})
    moins = {p["id"]: p for p in navigation.portes_ouvertes(log)}["Psej"]
    assert 90.0 <= abs(moins["angle_deg"]) < 170.0
    buffet = [tuple(q) for q in rz._rectangle_meuble(log["meubles"][-1])]
    assert not any(rz._dedans(tuple(q), buffet) for q in moins["battant"])


def test_la_poignee_d_une_porte_ouverte_en_grand_n_entre_dans_rien():
    """(26/12/2026) Le battant passe à 4 cm d'un meuble, mais sa poignée dépasse de 7 cm : elle compte aussi, à sa hauteur."""
    log = _logement()
    p = {p["id"]: p for p in navigation.portes_ouvertes(log)}["Psej"]
    gond, coins = np.asarray(p["gond"]), np.asarray(p["battant"])
    axe = (coins[1] + coins[2]) / 2 - gond
    u = axe / np.linalg.norm(axe)
    contour = next(q for q in log["pieces"] if q["id"] == "sejour_1")["contour"]
    cotes = [gond + axe - 0.05 * u + s * np.array([-u[1], u[0]]) * navigation.POIGNEE_DEPASSE_M for s in (1, -1)]
    assert all(rz._dedans(tuple(c), contour) for c in cotes)  # contre le mur, la poignée n'y entre pas
    vers_la_piece = max(cotes, key=lambda c: rz.Scene2D(log).distance_aux_obstacles(c)[0])
    pilier = {"id": "pilier", "position": [float(v) for v in vers_la_piece], "face": 0.0, "dimensions": [0.04, 0.04, 2.0]}
    angles = {}
    for haut in (2.0, 0.6):  # un objet mince, juste là où est la poignée : aussi haut qu'elle, puis plus bas
        log["meubles"].append({**pilier, "dimensions": [0.04, 0.04, haut]})
        angles[haut] = abs({q["id"]: q for q in navigation.portes_ouvertes(log)}["Psej"]["angle_deg"])
        log["meubles"].pop()
    assert angles[2.0] < 170.0 and angles[0.6] == 170.0


def test_une_porte_arretee_par_sa_poignee_ne_se_referme_que_de_quelques_degres(monkeypatch):
    """Son battant tient à 110°, pas sa poignée : 105°, pas d'équerre (app-001 : à 90°, une chambre était moins bien montrée)."""
    log = json.loads((Path(__file__).parents[1] / "exemples/cas-test-00/logement.json").read_text(encoding="utf-8"))
    ouvrir = lambda: {p["id"]: abs(p["angle_deg"]) for p in navigation.portes_ouvertes(log, en_grand=True)}["P_chambre"]
    assert ouvrir() == 105.0
    monkeypatch.setattr(navigation, "POIGNEE_DEPASSE_M", 0.0)
    assert ouvrir() == 110.0


def test_le_controleur_met_les_battants_la_ou_le_film_les_met(film):
    log, vol = film
    for en_grand in (True, False):  # (le film garde l'une des deux façons, la mieux notée)
        planifiees = navigation.portes_ouvertes(log, en_grand=en_grand)
        sans_battant = [{k: v for k, v in p.items() if k != "battant"} for p in planifiees]
        for p, q in zip(planifiees, navigation.battants_du_vol(log, sans_battant)):
            assert np.allclose(p["battant"], q["battant"], atol=0.002)
    angles = [c["portes"] for c in vol["candidats"]]
    assert any(170.0 in map(abs, a) for a in angles) and any(set(map(abs, a)) == {90.0} for a in angles)


def test_une_vitre_n_est_pas_un_mur():
    log = _logement()
    voir = rz.Scene2D(log)
    r = voir.rayons((7.9, 2.0))  # à 1 m de la fenêtre de 1,60 m de large
    face = int(np.argmin(np.abs((r["angles"] + 180) % 360 - 180)))
    assert r["genre"][face] == 1 and r["distance"][face] < 1.1
    assert rz.distance_vue(r)[face] == rz.PORTEE_M
    rasant = voir.rayons((8.8, 0.9))  # le nez contre le mur de la fenêtre : on la voit par la tranche, rien de dehors
    vers = int(np.argmin(np.abs((rasant["angles"] - math.degrees(math.atan2(0.6, 0.1)) + 180) % 360 - 180)))
    assert not rasant["vue"][vers]
    mur = int(np.argmin(np.abs(r["angles"] - 90)))
    assert rz.distance_vue(r)[mur] == r["distance"][mur]


def test_passer_sous_une_suspension_n_est_pas_la_froler():
    """La caméra monte un peu dans les grands espaces et redescend sous la suspension : à 30 cm dessous, elle ne la frôle pas."""
    log = _logement()
    log["meubles"].append({"id": "suspension", "position": [6.9, 2.0], "face": 0.0, "dimensions": [0.6, 0.6, 0.5], "altitude": 1.91})
    points = [[5.2 + 0.03 * k, 2.0, 1.61 if 55 <= k + 0 * k <= 80 else 1.7, 0.0, -7.0] for k in range(60)]
    points = [[x, y, 1.6 if 6.4 <= x <= 7.4 else z, c, t] for x, y, z, c, t in points]
    vol = {"trajet": {"points": points, "images": (len(points) - 1) * 2 + 1}, "portes_ouvertes": [], "etapes": []}
    genres = {d["genre"] for d in controle.controler(log, vol)["defauts"]}
    assert "frole" not in genres and "traverse" not in genres
