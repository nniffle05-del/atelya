"""Le promeneur (moteur/promeneur.py) : une balade continue praticable (jamais dans un mur ni un meuble), qui passe les portes
ouvertes des pièces visitées, laisse fermés placards et porte palière, et une exposition qui s'adapte en douceur."""
import math

import numpy as np
import pytest

from moteur import photographe as ph
from moteur import promeneur as pm
from moteur import realisateur as r
from moteur.cinema import rythme


def _logement():
    # entrée (porte palière au nord), séjour à l'ouest avec fenêtre et canapé, chambre à l'est avec fenêtre, placard
    murs = [{"id": "Ms", "debut": [0, 0], "fin": [10, 0], "epaisseur": 0.2}, {"id": "Mn", "debut": [0, 6], "fin": [10, 6], "epaisseur": 0.2},
            {"id": "Mo", "debut": [0, 0], "fin": [0, 6], "epaisseur": 0.2}, {"id": "Me", "debut": [10, 0], "fin": [10, 6], "epaisseur": 0.2},
            {"id": "M1", "debut": [6, 0], "fin": [6, 6], "epaisseur": 0.1}, {"id": "M2", "debut": [0, 4], "fin": [6, 4], "epaisseur": 0.1},
            {"id": "M3", "debut": [8.8, 4.6], "fin": [10, 4.6], "epaisseur": 0.1}, {"id": "M4", "debut": [8.8, 4.6], "fin": [8.8, 6], "epaisseur": 0.1}]
    ouvertures = [{"id": "F1", "type": "fenetre", "mur": "Ms", "position": 2.0, "largeur": 2.0, "hauteur": 1.4, "allege": 0.9},
                  {"id": "F2", "type": "fenetre", "mur": "Ms", "position": 7.5, "largeur": 1.2, "hauteur": 1.4, "allege": 0.9},
                  {"id": "Pal", "type": "porte", "mur": "Mn", "position": 2.5, "largeur": 0.9, "hauteur": 2.0},
                  {"id": "P1", "type": "porte", "mur": "M2", "position": 4.0, "largeur": 0.8, "hauteur": 2.0},
                  {"id": "P2", "type": "porte", "mur": "M1", "position": 1.5, "largeur": 0.75, "hauteur": 2.0},
                  {"id": "P3", "type": "porte", "mur": "M4", "position": 0.3, "largeur": 0.6, "hauteur": 2.0}]
    pieces = [{"id": "entree_1", "contour": [[0, 4], [6, 4], [6, 6], [0, 6]]},
              {"id": "sejour_1", "contour": [[0, 0], [6, 0], [6, 4], [0, 4]]},
              {"id": "chambre_1", "contour": [[6, 0], [10, 0], [10, 4.6], [8.8, 4.6], [8.8, 6], [6, 6]]},
              {"id": "placard_1", "contour": [[8.8, 4.6], [10, 4.6], [10, 6], [8.8, 6]]}]
    meubles = [{"id": "canape", "position": [3.0, 2.0], "face": -90.0, "dimensions": [2.0, 0.9, 0.8]}]
    return {"murs": murs, "ouvertures": ouvertures, "pieces": pieces, "meubles": meubles}


def test_portes_ouvertes_comme_un_agent():
    log = _logement()
    assert pm.porte_palliere(log) == "Pal"
    portes = {p["id"]: p for p in pm.portes_ouvertes(log, {"sejour_1", "chambre_1"})}
    assert set(portes) == {"P1", "P2"}  # ni la porte palière, ni le placard
    assert portes["P1"]["vers"] == "sejour_1"  # le battant s'ouvre dans la pièce, pas dans l'entrée (circulation)
    assert abs(portes["P1"]["angle_deg"]) > 100  # (22/12/2026) dans le film, ouverte en grand : d'équerre, elle cachait la pièce
    vues = {p["id"]: p for p in pm.portes_ouvertes(log, {"sejour_1", "chambre_1"}, film=False)}
    assert abs(abs(vues["P1"]["angle_deg"]) - 90) < 1e-6  # d'équerre dans les vues prises à la place des photos (la note de la base)


def test_la_porte_du_seuil_d_une_photo_est_ouverte():
    from moteur.cinema import navigation as nav

    log = _logement()
    # l'appareil sur le seuil de la porte séjour / chambre (P2, mur M1 en x = 6, de y = 1,5 à 2,25) : elle seule s'ouvre
    assert [p["id"] for p in nav.portes_du_seuil(log, 6.05, 1.9)] == ["P2"]
    assert "battant" not in nav.portes_du_seuil(log, 6.05, 1.9)[0]
    # au milieu du séjour, ou devant la porte palière (jamais ouverte) : aucune
    assert nav.portes_du_seuil(log, 3.0, 2.0) == []
    assert nav.portes_du_seuil(log, 2.9, 5.9) == []


def test_les_vues_des_photos_ouvrent_les_portes_du_film():
    """Depuis la place d'une photo : les portes que le film entier ouvre, sauf celle dont le battant boucherait la vue (30/11/2026)."""
    from moteur.cinema import navigation as nav

    log = _logement()
    film = nav.portes_ouvertes(log, film=False)  # (les mêmes portes, d'équerre : dans le film, elles sont poussées contre le mur)
    p2 = next(p for p in film if p["id"] == "P2")
    assert {p["id"] for p in film} == {p["id"] for p in nav.portes_ouvertes(log)}
    # au milieu du séjour, loin de tout battant : les mêmes portes que le film, sans le rectangle du battant
    vues = nav.portes_pour_une_photo(log, 3.0, 2.0)
    assert "P2" in {p["id"] for p in vues} and {p["id"] for p in vues} <= {p["id"] for p in film}
    assert all("battant" not in p for p in vues)
    assert nav.porte_palliere(log) not in {p["id"] for p in vues}
    # l'appareil contre le battant ouvert de P2 : cette porte-là reste fermée pour cette vue
    centre = [sum(c[0] for c in p2["battant"]) / len(p2["battant"]), sum(c[1] for c in p2["battant"]) / len(p2["battant"])]
    assert "P2" not in {p["id"] for p in nav.portes_pour_une_photo(log, *centre)}
    # sur le seuil de P2 : elle est ouverte quoi qu'il arrive
    assert "P2" in {p["id"] for p in nav.portes_pour_une_photo(log, 6.05, 1.9)}
    # l'appareil à 50 cm du battant ouvert de P2 et qui le regarde en face : le battant boucherait la vue, la porte reste
    # fermée (7/12/2026, image noire de l'entrée d'app-005) ; le dos tourné au battant, elle s'ouvre comme dans le film
    coins = [list(map(float, c)) for c in p2["battant"]]
    long_ = max(range(4), key=lambda i: (coins[i][0] - coins[(i + 1) % 4][0]) ** 2 + (coins[i][1] - coins[(i + 1) % 4][1]) ** 2)
    (x0, y0), (x1, y1) = coins[long_], coins[(long_ + 1) % 4]
    n = [-(y1 - y0), x1 - x0]
    n = [v / (n[0] ** 2 + n[1] ** 2) ** 0.5 for v in n]
    import math
    for signe in (1, -1):
        place = [centre[0] + signe * 0.5 * n[0], centre[1] + signe * 0.5 * n[1]]
        vers_le_battant = math.degrees(math.atan2(-signe * n[1], -signe * n[0]))
        if "P2" in {p["id"] for p in nav.portes_pour_une_photo(log, *place)}:  # une place libre, hors du seuil de P2
            assert nav.part_de_vue_bouchee(place, vers_le_battant, coins) > 0.5
            assert "P2" not in {p["id"] for p in nav.portes_pour_une_photo(log, *place, vers_le_battant)}
            assert "P2" in {p["id"] for p in nav.portes_pour_une_photo(log, *place, vers_le_battant + 180.0)}
            break
    else:
        raise AssertionError("aucune place d'essai devant le battant de P2")


def test_balade_praticable_et_complete():
    log = _logement()
    b = pm.balade(log)
    carte = pm.Carte(log, pm.portes_ouvertes(log, {"sejour_1", "chambre_1"}))
    genres = [(e["genre"], e["piece"]) for e in b["etapes"]]
    assert genres[0] == ("depart", "entree_1")
    assert ("point_de_vue", "sejour_1") in genres and ("point_de_vue", "chambre_1") in genres
    assert "placard_1" not in [e["piece"] for e in b["etapes"]]
    for x, y, z, cap, tangage in b["trajet"]["points"]:  # jamais dans un mur, un meuble ou un battant
        i, j = carte.case((x, y))
        assert carte.distance[i, j] >= pm.MARGE_M * 0.85
    # une marche fluide : pas de saut de plus de 1 m/s entre deux clés, la tête tourne doucement
    pts = np.array(b["trajet"]["points"])
    dt = pm.CLE_IMAGES / pm.IPS
    assert np.max(np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1)) / dt < 1.0
    tours = np.abs((np.diff(pts[:, 3]) + 180) % 360 - 180) / dt
    assert np.max(tours) <= pm.ROTATION_MAX + 0.1  # caps arrondis au centième
    assert b["trajet"]["images"] == (len(pts) - 1) * pm.CLE_IMAGES + 1


def test_exposition_en_marchant():
    images = list(range(0, 24 * 20, 24))  # 20 s d'essais, un par seconde
    voulues = [-8.0] * 10 + [-12.0] * 10  # on passe d'une pièce sombre à une pièce au soleil
    voulues[3] = None  # un essai sans murs vus
    cles = ph.exposition_en_marchant(images, voulues)
    expos = [c[1] for c in cles]
    assert expos[0] == pytest.approx(-8.0, abs=0.05) and expos[-1] == pytest.approx(-12.0, abs=0.05)
    assert max(abs(a - b) for a, b in zip(expos, expos[1:])) <= ph.ADAPTATION_MAX_CRAN_S + 1e-6  # adaptation bornée
    assert all(ph.EXPOSITION_UNREAL_BORNES[0] <= e <= ph.EXPOSITION_UNREAL_BORNES[1] for e in expos)
    with pytest.raises(ValueError):
        ph.exposition_en_marchant([0, 24], [None, None])
    # une embrasure sombre frôlée 0,5 s (2 essais à +2 crans) ne fait pas bouger l'exposition
    images = list(range(0, 24 * 10, 6))
    voulues = [-10.0] * len(images)
    voulues[20] = voulues[21] = -8.0
    expos = [c[1] for c in ph.exposition_en_marchant(images, voulues)]
    assert max(expos) == pytest.approx(-10.0, abs=0.01)


def test_preparation_unreal_balade():
    from pathlib import Path
    texte = (Path(__file__).resolve().parents[1] / "moteur" / "unreal" / "preparer_cinematique.py").read_text(encoding="utf-8")
    assert "def ouvrir_portes(" in texte and "refermer_portes()" in texte  # portes rouvertes / refermées sans cumul
    assert '"Settings.AutoExposureBias"' in texte  # exposition en clés sur la séquence
    assert math.isclose(pm.MARGE_M, 0.20)


def test_camera_volante_douce():
    """Le vol : une courbe lisse, jamais dans un obstacle, accélérations et rotations douces, regard qui voit loin."""
    log = _logement()
    v = pm.vol(log)
    pts = np.array(v["trajet"]["points"])
    dt = 2 / pm.IPS
    carte = pm.Carte(log, pm.portes_ouvertes(log, {"sejour_1", "chambre_1"}), hauteur_camera=pm.VOL_HAUTEUR_M)
    for x, y, *_ in pts:  # la finition dans le temps rapproche de quelques cm ; limite réelle : plan de coupe d'Unreal à 10 cm
        i, j = carte.case((x, y))
        assert carte.distance[i, j] >= pm.MARGE_M * 0.7
    vitesse = np.linalg.norm(np.diff(pts[:, :2], axis=0), axis=1) / dt
    rotation = np.abs(np.diff(pts[:, 3])) / dt
    vif = np.zeros(len(vitesse), bool)  # entre les pièces, le film va vite exprès (NT, 22/12/2026 : « passages rapides »)
    for debut, fin in v["passages_vifs"]:
        vif[int(debut / dt):int(fin / dt) + 1] = True
    assert vif.mean() < 0.5
    assert vitesse[~vif].max() <= pm.VOL_VITESSE + 0.05
    assert rotation[~vif].max() <= pm.VOL_ROTATION_PIVOT + 3  # 30 °/s en vol, jusqu'à 60 °/s à l'arrêt (pivot)
    assert vitesse.max() <= pm.VOL_VITESSE * rythme.RYTHME_PASSAGE + 0.05 and rotation.max() <= rythme.ROTATION_VIVE + 3
    assert pm.VOL_HAUTEUR_M - 0.05 <= pts[0][2] <= pm.VOL_HAUTEUR_MAX_M and v["trajet"]["vol"] is True
    assert ("point_de_vue", "sejour_1") in [(e["genre"], e["piece"]) for e in v["etapes"]]


def test_travelling_sans_recul_ni_secousse():
    """Le vol ne recule jamais par rapport à son regard, et reste doux (accélération bornée, rotation bornée)."""
    log = _logement()
    pts = np.array(pm.vol(log)["trajet"]["points"])
    dt = 2 / pm.IPS
    vit = np.diff(pts[:, :2], axis=0) / dt
    v = np.linalg.norm(vit, axis=1)
    mouvement = np.degrees(np.arctan2(vit[:, 1], vit[:, 0]))
    ecart = np.abs((pts[:-1, 3] - mouvement + 180) % 360 - 180)
    assert (ecart[v > 0.1] > 100).mean() < 0.02  # la caméra avance là où elle regarde
    acc = np.linalg.norm(np.diff(vit, axis=0) / dt, axis=1)
    assert np.percentile(acc, 95) < 2.0


def test_survol_des_meubles_bas():
    """La caméra volante survole un canapé (0,8 m) mais contourne une armoire (2 m) ; sa hauteur reste sous le plafond."""
    log = _logement()
    log["meubles"].append({"id": "armoire", "position": [1.0, 1.0], "face": 90.0, "dimensions": [1.0, 0.6, 2.0]})
    log["hauteur_sous_plafond"] = 2.5
    portes = pm.portes_ouvertes(log, {"sejour_1", "chambre_1"})
    a_pied, en_vol = pm.Carte(log, portes), pm.Carte(log, portes, hauteur_camera=pm.VOL_HAUTEUR_M)
    canape = a_pied.case((3.0, 2.0))
    armoire = a_pied.case((1.0, 1.0))
    assert not a_pied.libre[canape] and en_vol.libre[canape]  # survolé en vol, contourné à pied
    assert not en_vol.libre[armoire]  # une armoire haute bloque toujours
    pts = np.array(pm.vol(log)["trajet"]["points"])
    assert pts[:, 2].max() <= 2.5 - pm.VOL_SOUS_PLAFOND_M + 1e-6 and pts[:, 2].min() >= pm.VOL_HAUTEUR_M - 0.05
    assert (pts[:, 4] <= pm.VOL_TANGAGE_DEG + 1e-6).all()  # plus haut, regard plus plongeant (jamais vers le haut)


def test_portes_franchies_droit_option():
    """L'option « portes franchies droit » (écartée par défaut, 12/11/2026) garde un chemin continu, praticable, de mêmes bouts."""
    from moteur.cinema import navigation as nav
    log = _logement()
    carte = nav.Carte(log, nav.portes_ouvertes(log))
    depart, arrivee = carte.plus_proche_libre((3.0, 5.0)), carte.plus_proche_libre((3.0, 1.0))
    chemin = carte.chemin(depart, arrivee)
    droit = nav.redresser_aux_portes(chemin, carte, log, nav.portes_ouvertes(log), [])
    assert droit[0] == chemin[0] and droit[-1] == chemin[-1]
    assert all(carte.libre[c] for c in droit)
    assert all(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 1 for a, b in zip(droit, droit[1:]))  # pas de saut entre cases


def test_une_porte_ouverte_ne_barre_jamais_un_passage():
    """app-004, 29/11/2026 : ouverte « dans la plus petite pièce », la porte de la chambre mettait son battant devant le passage
    sans porte entre l'entrée et le séjour : séjour et chambre n'étaient plus atteignables. Elle s'ouvre alors de l'autre côté."""
    from moteur.cinema import navigation as nav

    mur = lambda i, a, b: {"id": i, "debut": a, "fin": b, "epaisseur": 0.1}
    log = {"murs": [mur("Ms", [0, 0], [8, 0]), mur("Mn", [0, 5.5], [8, 5.5]), mur("Mo", [0, 0], [0, 5.5]), mur("Me", [8, 0], [8, 5.5]),
                    mur("M1a", [4, 0], [4, 3.1]), mur("M1b", [4, 3.9], [4, 5.5]),  # entre eux : le passage sans porte vers le séjour
                    mur("M2", [4, 3], [8, 3])],
           "ouvertures": [{"id": "Pal", "type": "porte", "mur": "Mo", "position": 2.0, "largeur": 0.9, "hauteur": 2.0},
                          {"id": "D", "type": "porte", "mur": "M2", "position": 0.25, "largeur": 0.8, "hauteur": 2.0}],
           "pieces": [{"id": "entree_1", "contour": [[0, 0], [4, 0], [4, 5.5], [0, 5.5]]},
                      {"id": "sejour_1", "contour": [[4, 3], [8, 3], [8, 5.5], [4, 5.5]]},  # 10 m² : la plus petite des deux
                      {"id": "chambre_1", "contour": [[4, 0], [8, 0], [8, 3], [4, 3]]}],
           "meubles": []}
    assert set(nav.sens_des_battants(log)) == {"D"}
    porte = {p["id"]: p for p in nav.portes_ouvertes(log)}["D"]
    assert porte["vers"] == "chambre_1" and "_sens" not in porte
    carte = nav.Carte(log, nav.portes_ouvertes(log))
    zones = {carte.zones[carte.case(xy)] for xy in ((2.0, 2.5), (6.0, 4.5), (6.0, 1.5))}  # entrée, séjour, chambre
    assert len(zones) == 1 and 0 not in zones
    # un sens donné par quelqu'un ne se discute pas, et une porte qui ne barre rien garde la règle habituelle
    log["ouvertures"][1]["sens"] = {"charniere": "debut", "ouvre_vers": "gauche"}
    assert nav.sens_des_battants(log) == {}
    assert nav.sens_des_battants(_logement()) == {}
