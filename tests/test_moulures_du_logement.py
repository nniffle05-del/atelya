"""LES MOULURES D'UN LOGEMENT (moteur/moulures_du_logement.py, 26/12/2026) : elles suivent les vrais murs, et rien d'autre."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from moteur.forme_portes import aretes_ouvertes, volume
from moteur.habillage import choix_plinthes, plan_habille
from moteur.logement import Logement, MotifMoulure
from test_habillage import _piece_simple

EXEMPLES = sorted((Path(__file__).resolve().parents[1] / "exemples" / "moulures").glob("*.json"))
VU = {"statut": "estime", "source": "photo"}
CADRE = {"famille": "cadre", "hauteur": 0.03, "avancee": 0.014}


def _logement(**champs) -> Logement:
    """La pièce de 4 × 3 m, sous 2,50 m : porte au sud, fenêtre à l'est (y de 0,9 à 2,1), porte-fenêtre au nord."""
    donnees = _piece_simple().model_dump(by_alias=True, mode="json")
    donnees["pieces"][0].update(champs)
    return Logement.model_validate(donnees)


def _moulures(logement, debut: str) -> list[dict]:
    return [m for m in plan_habille(logement)["moulures"] if m["id"].startswith(debut)]


def _pleines(moulures) -> None:
    for m in moulures:
        if not m["id"].endswith("_motif"):
            assert aretes_ouvertes(m["faces"]) == 0 and volume(m["sommets"], m["faces"]) > 0, m["id"]


def _dans_les_ouvertures(logement, moulures, de_haut_en_bas=False) -> list:
    """Les points de moulures posés devant une porte ou une fenêtre."""
    murs, sortie = {m.id: m for m in logement.murs}, []
    for o in logement.ouvertures:
        m = murs[o.mur]
        u = ((m.fin[0] - m.debut[0]) / m.longueur, (m.fin[1] - m.debut[1]) / m.longueur)
        for x, y, z in (p for q in moulures for p in q["sommets"]):
            s = (x - m.debut[0]) * u[0] + (y - m.debut[1]) * u[1]
            ecart = abs((y - m.debut[1]) * u[0] - (x - m.debut[0]) * u[1])
            if ecart < m.epaisseur / 2 + 0.2 and o.position + 0.01 < s < o.position + o.largeur - 0.01 and o.allege + 0.01 < z < o.allege + o.hauteur - 0.01:
                sortie.append((o.id, x, y, z))
    return sortie


def test_la_plinthe_a_profil_remplace_la_planche_et_s_arrete_aux_portes():
    plate = plan_habille(_logement())
    assert any(b["id"].startswith("plinthe__") for b in plate["briques"]) and not plate["moulures"]
    log = _logement(plinthes={"choix": "bois", "profil": {"famille": "ancienne", "hauteur": 0.15, "avancee": 0.02}, **VU})
    plan = plan_habille(log)
    plinthes = [m for m in plan["moulures"] if m["id"].startswith("plinthe__")]
    assert plinthes and not any(b["id"].startswith("plinthe__") for b in plan["briques"])
    assert all(m["categorie"] == "menuiserie" and m["materiaux"] == ["menuiserie_blanche"] for m in plinthes)
    _pleines(plinthes)
    assert not _dans_les_ouvertures(log, plinthes)


def test_une_corniche_ne_court_que_sur_les_murs_ou_on_l_a_vue():
    """Un logement refait : la vieille gorge court sur les murs sud et est, puis sur un morceau du mur nord ; la cloison de l'ouest n'en a pas."""
    profil = {"traits": [{"forme": "droit", "long": 0, "avance": 6}, {"forme": "droit", "long": 14, "avance": 0}, {"forme": "creux", "long": 10, "avance": 10}], "hauteur": 0.24, "avancee": 0.16}
    dite = {"choix": "simple", "profil": profil, **VU}
    partout = _moulures(_logement(corniche=dite), "corniche__")
    log = _logement(corniche={**dite, "murs": [[[0, 0], [4, 0], [4, 3]], [[3.0, 3], [2.0, 3]]]})
    posees = _moulures(log, "corniche__")
    assert len(partout) == 1 and len(posees) == 2  # (les deux premiers murs : une seule moulure, tournée dans l'angle)
    _pleines(posees)
    longue, courte = sorted(posees, key=lambda m: -len(m["sommets"]))
    x, y, z = zip(*longue["sommets"])
    assert min(x) == pytest.approx(0, abs=0.002) and max(y) == pytest.approx(3, abs=0.002)  # elle va mourir contre les deux autres murs, sans y tourner…
    assert max(p[1] for p in longue["sommets"] if p[0] < 3.8) == pytest.approx(0.16, abs=0.005) and min(z) == pytest.approx(2.5 - 0.24, abs=0.002)  # …et tient contre les siens
    x, y, _ = zip(*courte["sommets"])
    assert (min(x), max(x)) == (pytest.approx(2.0, abs=0.002), pytest.approx(3.0, abs=0.002)) and min(y) == pytest.approx(3 - 0.16, abs=0.005)
    # sous elle, les rideaux descendent ; sur un mur nu, non
    donnees = json.loads(log.model_dump_json(by_alias=True))
    for o in donnees["ouvertures"][1:]:  # (la fenêtre à l'est, la porte-fenêtre au nord : son milieu n'est pas sous le petit morceau)
        o.update(rideaux={"voilage": [250, 250, 250], **VU}, hauteur=1.2)
    donnees["pieces"][0]["corniche"]["murs"].pop()
    est, nord = (r["z_tringle"] for r in sorted(plan_habille(Logement.model_validate(donnees))["rideaux"], key=lambda r: r["id"]))
    assert est < 2.5 - 0.24 < nord
    with pytest.raises(ValidationError):
        _logement(corniche={**dite, "murs": [[[0, 0]]]})


def test_devant_une_grande_fenetre_la_gorge_passe_et_le_rideau_pend_devant_elle():
    """Une gorge de 24 cm qui descend plus bas que le haut des fenêtres : elle court sans coupure, et le voilage pend devant son bas, sans entrer dans sa courbe."""
    profil = {"traits": [{"forme": "droit", "long": 0, "avance": 6}, {"forme": "droit", "long": 14, "avance": 0}, {"forme": "creux", "long": 10, "avance": 10}], "hauteur": 0.24, "avancee": 0.16}
    donnees = json.loads(_logement(corniche={"choix": "simple", "profil": profil, **VU}).model_dump_json(by_alias=True))
    fenetre = donnees["ouvertures"][1]
    for quoi, sous in (("voilage", 0.058), ("rideaux", 0.020)):  # (le tissu passe à 7 cm du mur, ou à 11 : la gorge avance d'autant à 5,6 et à 1,3 cm du plafond)
        fenetre.update(allege=0.9, hauteur=1.57, rideaux={quoi: [250, 250, 250], **VU})  # (à 3 cm du plafond)
        plan = plan_habille(Logement.model_validate(donnees))
        assert len([m for m in plan["moulures"] if m["id"].startswith("corniche__")]) == 1
        haut = next(r["z_tringle"] for r in plan["rideaux"] if r["id"] == fenetre["id"])
        assert haut == pytest.approx(2.5 - sous, abs=0.002)


def test_corniche_et_plinthe_passent_au_dessus_et_au_dessous_d_un_passe_plat():
    """(26/12/2026) app-004 : elles s'arrêtaient net de chaque côté du passe-plat, cachées dans le mur entre les deux."""
    from test_geometrie import _b1_vide_referme

    donnees = _b1_vide_referme().model_dump(by_alias=True, mode="json")
    donnees["passe_plats"] = [{"id": "pp", "mur": "muret", "position": 0.0, "largeur": 1.0, "hauteur": 1.0, "allege": 1.0, "statut": "estime", "source": "photo"}]
    donnees["pieces"][0].update(corniche={"choix": "moulure", **VU}, plinthes={"choix": "bois", "profil": {"famille": "doucine", "hauteur": 0.1, "avancee": 0.015}, **VU})
    log = Logement.model_validate(donnees)
    for debut in ("corniche__sejour_1", "plinthe__sejour_1"):
        (tour,) = _moulures(log, debut)  # un seul morceau : tout le tour, sans coupure
        _pleines([tour])
        assert max(p[0] for p in tour["sommets"]) == pytest.approx(3.0, abs=2e-3)  # sur la face du mur, pas dedans


def test_une_plinthe_que_personne_n_a_vue_suit_le_sol_d_aujourd_hui():
    """(26/12/2026) L'entrée d'app-004 : la règle avait écrit « carrelage » d'après le nom de la pièce, puis les photos ont dit parquet ; il
    restait un petit bout de plinthe brun."""
    bois = {"matiere": "chene_naturel_photo", **VU}
    ecrite = {"choix": "carrelage", "statut": "ajoute", "source": "regle_par_defaut"}
    assert choix_plinthes(_logement(sol=bois, plinthes=ecrite).pieces[0]) == "bois"
    assert choix_plinthes(_logement(sol=bois, plinthes={**ecrite, "statut": "estime", "source": "photo-01"}).pieces[0]) == "carrelage"  # vue : on la croit


def test_cimaise_cadres_et_lambris_evitent_les_ouvertures():
    log = _logement(moulures=[{"sorte": "cimaise", "bas": 0.95, "profil": {"famille": "cimaise", "hauteur": 0.06, "avancee": 0.03}, **VU},
                              {"sorte": "cadres", "bas": 0.25, "haut": 0.80, "profil": CADRE, **VU},
                              {"sorte": "cadres", "bas": 1.10, "haut": 2.20, "coins": "rentrants", "profil": CADRE, **VU},
                              {"sorte": "lambris", "bas": 0.0, "haut": 0.2, **VU}])
    moulures = _moulures(log, "moulure__")
    assert {m["id"].split("__")[2].split("_")[0] for m in moulures} == {"0", "1", "2", "3"}
    _pleines(moulures)
    assert not _dans_les_ouvertures(log, moulures)
    assert all(m["materiaux"] == ["mur_blanc"] for m in moulures)  # sans couleur dite : celle du mur
    x, y, z = zip(*[p for m in moulures for p in m["sommets"]])
    assert min(x) >= -1e-6 and max(x) <= 4 + 1e-6 and min(y) >= -1e-6 and max(y) <= 3 + 1e-6 and max(z) <= 2.2 + 1e-6


def test_un_lambris_continue_sous_la_fenetre_jusqu_a_son_appui():
    log = _logement(moulures=[{"sorte": "lambris", "haut": 1.1, **VU}])
    lambris = _moulures(log, "moulure__")
    _pleines(lambris)
    assert not _dans_les_ouvertures(log, lambris)
    sous = [m for m in lambris if min(p[0] for p in m["sommets"]) > 3.9 and max(p[2] for p in m["sommets"]) == pytest.approx(0.9)]
    assert len(sous) == 1  # d'un bord à l'autre de la fenêtre (y de 0,9 à 2,1), sous son appui
    ys = [p[1] for p in sous[0]["sommets"]]
    assert min(ys) == pytest.approx(0.9, abs=0.002) and max(ys) == pytest.approx(2.1, abs=0.002)
    assert max(p[2] for m in lambris for p in m["sommets"]) == pytest.approx(1.1)


def test_un_cadre_prend_la_couleur_du_mur_qui_le_porte_et_ne_va_que_sur_le_pan_dit():
    pan = {"de": [0, 3], "a": [0, 0]}
    log = _logement(revetements=[{**pan, "matiere": "peinture", "couleur": [60, 80, 70], **VU}],
                    moulures=[{"sorte": "cadres", "bas": 1.0, "haut": 2.2, "profil": CADRE, **pan, **VU}])
    cadres = _moulures(log, "moulure__")
    assert len(cadres) == 1 and cadres[0]["materiaux"] == ["peinture#3c5046"]
    assert max(p[0] for p in cadres[0]["sommets"]) < 0.1  # sur le mur ouest, pas ailleurs


def test_les_cadres_du_bas_tombent_a_l_aplomb_de_la_fenetre():
    log = _logement(moulures=[{"sorte": "cadres", "bas": 0.25, "haut": 0.80, "profil": CADRE, **VU}])
    ys = {round(p[1], 3) for m in _moulures(log, "moulure__") for p in m["sommets"] if p[0] > 3.98}
    assert 0.9 in ys and 2.1 in ys  # la largeur de la fenêtre, exactement
    assert 0.78 in ys and 2.22 in ys  # … et ses voisins à 12 cm


def test_plafond_cadre_caissons_et_rosace():
    corniche = {"famille": "gorge", "hauteur": 0.10, "avancee": 0.08}
    log = _logement(moulures=[{"sorte": "cadre_plafond", "retrait": 0.4, "coins": "creux", "profil": CADRE, **VU},
                              {"sorte": "caissons", "colonnes": 3, "rangs": 2, "profil": corniche, **VU},
                              {"sorte": "rosace", "famille": "feuillage", "diametre": 0.7, "centre": [2.0, 1.5], **VU}])
    moulures = plan_habille(log)["moulures"]
    assert {m["categorie"] for m in moulures} == {"plafond"} and {m["materiaux"][0] for m in moulures} == {"plafond_blanc"}
    _pleines(moulures)
    assert max(p[2] for m in moulures for p in m["sommets"]) <= 2.5 + 1.1e-3  # (un motif entre d'un millimètre dans ce qui le porte)
    rosace = next(m for m in moulures if m["id"] == "rosace__sejour__2")
    assert sum(p[0] for p in rosace["sommets"]) / len(rosace["sommets"]) == pytest.approx(2.0, abs=0.01)


def test_l_encadrement_fait_le_tour_des_fenetres():
    """La pièce a une fenêtre à l'est (y de 0,9 à 2,1 ; z de 0,9 à 2,2) et une porte-fenêtre au nord."""
    profil = {"famille": "cadre", "hauteur": 0.10, "avancee": 0.03}
    for bas, z_min in (("appui", 0.9), ("sol", 0.0), ("tour", 0.8)):
        log = _logement(moulures=[{"sorte": "encadrement", "bas": bas, "profil": profil, **VU}])
        moulures = _moulures(log, "moulure__")
        assert len(moulures) == 2  # une par fenêtre, d'une seule pièce
        _pleines(moulures)
        assert not _dans_les_ouvertures(log, moulures)
        x, y, z = zip(*next(m for m in moulures if min(p[0] for p in m["sommets"]) > 3.9)["sommets"])
        assert (min(y), max(y), min(z), max(z)) == pytest.approx((0.8, 2.2, z_min, 2.3), abs=2e-3), bas
        assert min(x) == pytest.approx(3.97, abs=2e-3) and max(x) == pytest.approx(4.0, abs=2e-3)  # contre la face du mur
    seule = _moulures(_logement(moulures=[{"sorte": "encadrement", "profil": profil, "ouvertures": [log.ouvertures[1].id], **VU}]), "moulure__")
    assert len(seule) == 1


def test_un_encadrement_s_arrete_la_ou_finit_le_mur():
    """Une fenêtre contre l'angle n'a qu'un montant ; celle qui monte jusqu'à la corniche n'a pas de traverse."""
    donnees = _logement(moulures=[{"sorte": "encadrement", "profil": {"famille": "cadre", "hauteur": 0.10, "avancee": 0.03}, **VU}]).model_dump(by_alias=True, mode="json")
    fenetre = next(o for o in donnees["ouvertures"] if o["type"] == "fenetre")
    mur = next(m for m in donnees["murs"] if m["id"] == fenetre["mur"])
    vers_le_nord = mur["fin"][1] > mur["debut"][1]
    y0 = mur["debut"][1]
    fenetre["position"] = (0.04 - y0) if vers_le_nord else (y0 - 0.04 - fenetre["largeur"])  # à 4 cm de l'angle sud
    log = Logement.model_validate(donnees)
    y, z = zip(*[p[1:] for p in next(m for m in _moulures(log, "moulure__") if m["id"].endswith(fenetre["id"]))["sommets"]])
    assert min(y) == pytest.approx(0.0, abs=2e-3) and max(y) == pytest.approx(0.04 + fenetre["largeur"] + 0.10, abs=2e-3)
    assert min(q for p, q in zip(y, z) if p < 0.04) == pytest.approx(fenetre["allege"] + fenetre["hauteur"], abs=2e-3)  # pas de montant dans l'angle
    donnees["pieces"][0]["corniche"] = {"choix": "moulure", "profil": {"famille": "gorge", "hauteur": 0.35, "avancee": 0.2}, **VU}
    log = Logement.model_validate(donnees)
    piece = next(m for m in _moulures(log, "moulure__") if m["id"].endswith(fenetre["id"]))
    _pleines([piece])
    assert max(p[2] for p in piece["sommets"]) == pytest.approx(2.15, abs=2e-3) and min(p[1] for p in piece["sommets"]) > 0.04 + fenetre["largeur"] - 2e-3


def test_un_pilastre_se_dresse_sur_un_mur_plein_jusque_sous_la_corniche():
    pilastre = {"sorte": "pilastre", "largeur": 0.2, "avancee": 0.03, "cannelures": 4, **VU}
    log = _logement(corniche={"choix": "simple", "profil": {"famille": "gorge", "hauteur": 0.1, "avancee": 0.08}, **VU},
                    moulures=[{**pilastre, "places": [[0.0, 1.5], [0.05, 0.02], [4.0, 1.5]]}])  # un mur plein, un angle, et devant la fenêtre
    pilastres = _moulures(log, "moulure__")
    assert [m["id"][-1] for m in pilastres] == ["0", "1"]  # jamais devant la fenêtre
    _pleines(pilastres)
    x, y, z = zip(*pilastres[0]["sommets"])
    assert min(x) == pytest.approx(0.0, abs=1e-3) and 0.03 < max(x) < 0.08 and (min(z), max(z)) == pytest.approx((0.0, 2.4), abs=2e-3)
    assert (min(y) + max(y)) / 2 == pytest.approx(1.5, abs=1e-3)
    assert min(p[1] for p in pilastres[1]["sommets"]) > -0.06  # dans l'angle, il se serre contre l'autre mur (son socle y entre à peine)


def _sommet_du_relief(moulure, vers_la_piece, droite, haut):
    """Le milieu de ce qui ressort le plus d'un motif : (vers la droite, vers le haut) de celui qui le regarde, au milieu de son pas."""
    produit = lambda p, d: sum(a * b for a, b in zip(p, d))  # noqa: E731
    saillie = max(produit(p, vers_la_piece) for p in moulure["sommets"])
    crete = [p for p in moulure["sommets"] if produit(p, vers_la_piece) > saillie - 0.004]
    return [produit(p, droite) for p in crete], [produit(p, haut) for p in crete]


@pytest.mark.parametrize("motif", [{"dessin": ["9900000000", "9900000000", "0000000000", "0000000000"]}, {"releve": ["f0ff" + "00" * 8] * 2 + ["00" * 10] * 2}])
def test_un_dessin_se_voit_comme_il_est_ecrit_de_gauche_a_droite(motif):
    """(26/12/2026) Le chemin d'un mur va de droite à gauche pour qui le regarde de la pièce : les dessins y étaient posés à l'envers."""
    pas = {**motif, "pas": 0.6, "relief": 0.03}  # en haut, à gauche
    plat = [{"forme": "droit", "long": 0, "avance": 1}, {"forme": "droit", "long": 10, "avance": 0, "motif": pas}]
    log = _logement(corniche={"choix": "moulure", "profil": {"traits": plat, "hauteur": 0.2, "avancee": 0.02}, **VU},
                    moulures=[{"sorte": "ornement", "dessin": ["900", "000", "000"], "sur": "mur", "places": [[0.02, 1.5]], "bas": 1.2, "largeur": 0.3, "relief": 0.05, **VU},
                              {"sorte": "ornement", "dessin": ["900", "000", "000"], "sur": "plafond", "places": [[2.0, 1.5]], "largeur": 0.3, "relief": 0.05, **VU}])
    # le mur de l'ouest (x = 0), regardé de la pièce : la droite est au nord
    frise = next(m for m in _moulures(log, "corniche__") if m["id"].endswith("_motif"))
    frise = {"sommets": [p for p in frise["sommets"] if p[0] < 0.06 and 0.1 < p[1] < 2.9]}
    droite, haut = _sommet_du_relief(frise, (1, 0, 0), (0, 1, 0), (0, 0, 1))
    assert max(((d - 0.02) / 0.592) % 1 for d in droite) < 0.25 and min(haut) > 2.4  # cinq pas entre les deux angles, chacun commence par son relief
    au_mur, au_plafond = _moulures(log, "moulure__")
    droite, haut = _sommet_du_relief(au_mur, (1, 0, 0), (0, 1, 0), (0, 0, 1))
    assert max(droite) < 1.5 and min(haut) > 1.35
    droite, haut = _sommet_du_relief(au_plafond, (0, 0, -1), (-1, 0, 0), (0, 1, 0))  # couché sur le dos, la tête au nord : la droite est à l'ouest
    assert max(droite) < -2.0 and min(haut) > 1.5


@pytest.mark.parametrize("motif", [{}, {"releve": ["00ff"]}, {"releve": ["00ff", "00ff00"]}, {"releve": ["00f", "00f"]}, {"releve": ["00ff", "00fg"]},
                                   {"releve": ["00ff", "ff00"], "genre": "oves"}, {"releve": ["00ff", "ff00"], "dessin": ["09", "90"]}])
def test_un_motif_mal_dit_est_refuse(motif):
    with pytest.raises(ValidationError):
        MotifMoulure(**motif)


def test_le_dessin_d_un_cadre_se_lit_sur_son_cote_du_haut():
    motif = {"dessin": ["9900000000", "0000000000"], "pas": 0.5, "relief": 0.03}
    plat = [{"forme": "droit", "long": 0, "avance": 1}, {"forme": "droit", "long": 10, "avance": 0, "motif": motif}, {"forme": "droit", "long": 0, "avance": -1}]
    log = _logement(moulures=[{"sorte": "cadres", "profil": {"traits": plat, "hauteur": 0.1, "avancee": 0.02}, "bas": 0.5, "haut": 2.0, "largeur": 9, "marge": 0.2, **VU}])
    m = next(m for m in _moulures(log, "moulure__") if m["id"].endswith("_motif") and all(p[0] < 0.1 for p in m["sommets"]))  # le mur de l'ouest
    dessus = {"sommets": [p for p in m["sommets"] if p[2] > 1.9 and 0.35 < p[1] < 2.65]}
    droite, haut = _sommet_du_relief(dessus, (1, 0, 0), (0, 1, 0), (0, 0, 1))
    assert min(haut) > 1.94  # la première ligne est vers le dehors du cadre
    assert max(((d - 0.25) / 0.5 + 0.05) % 1 for d in droite) < 0.3  # cinq pas de 50 cm, chacun commence par son relief


def test_un_ornement_au_mur_et_un_feuillage_dans_chaque_angle_du_plafond():
    log = _logement(moulures=[{"sorte": "ornement", "genre": "coquille", "sur": "mur", "places": [[0.1, 1.5]], "bas": 1.8, "largeur": 0.4, "relief": 0.05, **VU},
                              {"sorte": "ornement", "genre": "feuillage_d_angle", "sur": "plafond", "largeur": 0.5, "retrait": 0.1, **VU},
                              {"sorte": "ornement", "dessin": ["0110", "1991", "0110"], "sur": "plafond", "places": [[2.0, 1.5]], "largeur": 0.3, **VU}])
    moulures = {m["id"]: m for m in _moulures(log, "moulure__")}
    x, y, z = zip(*moulures["moulure__sejour__0_0_motif"]["sommets"])
    assert -0.002 < min(x) and 0.04 < max(x) <= 0.05 and 1.3 <= min(y) < max(y) <= 1.7 and 1.8 <= min(z) < max(z) <= 2.19
    angles = [m for nom, m in moulures.items() if nom.startswith("moulure__sejour__1_")]
    assert len(angles) == 4
    for m in angles:  # chacun au plus près de son angle, et sa matière sous le plafond
        x, y, z = zip(*m["sommets"])
        dx, dy = min(min(x), 4 - max(x)), min(min(y), 3 - max(y))
        assert (dx, dy) == pytest.approx((0.1, 0.1), abs=0.03) and 2.45 < min(z) and max(z) <= 2.5 + 1.1e-3
        for f in m["faces"][::50]:  # ses faces regardent la pièce : vers le bas, ou de côté
            a, b, c = (m["sommets"][i] for i in f[:3])
            assert (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12
    x, y, _ = zip(*moulures["moulure__sejour__2_0_motif"]["sommets"])
    assert ((min(x) + max(x)) / 2, (min(y) + max(y)) / 2) == pytest.approx((2.0, 1.5), abs=0.01)


@pytest.mark.parametrize("ornement", [{"genre": "coquille", "sur": "mur"}, {"sur": "plafond", "places": [[1, 1]]}, {"dessin": ["012", "01"], "sur": "mur", "places": [[0, 1]]},
                                      {"genre": "coquille", "dessin": ["01", "10"], "sur": "mur", "places": [[0, 1]]}])
def test_un_ornement_mal_dit_est_refuse(ornement):
    with pytest.raises(ValidationError):
        _logement(moulures=[{"sorte": "ornement", "largeur": 0.4, **ornement, **VU}])


def test_une_rosace_dessinee_remplace_les_anneaux_du_meme_luminaire():
    donnees = _piece_simple().model_dump(by_alias=True, mode="json")
    donnees["meubles"] = [{"id": "rosace_1", "categorie": "rosace", "piece": "sejour", "position": [1.8, 1.4], "face": 0.0,
                           "dimensions": [0.5, 0.5, 0.04], "altitude": 2.46, **VU}]
    assert [m["id"] for m in plan_habille(Logement.model_validate(donnees))["meubles"]] == ["rosace_1"]
    donnees["pieces"][0]["moulures"] = [{"sorte": "rosace", "famille": "godrons", "diametre": 0.6, **VU}]
    plan = plan_habille(Logement.model_validate(donnees))
    assert not plan["meubles"]
    points = next(m for m in plan["moulures"] if m["id"].startswith("rosace__"))["sommets"]
    assert (min(p[0] for p in points) + max(p[0] for p in points)) / 2 == pytest.approx(1.8, abs=1e-3)  # au centre du luminaire


def test_une_corniche_a_frise_porte_son_motif():
    profil = {"famille": "a_frise", "hauteur": 0.16, "avancee": 0.12, "motif": {"genre": "oves"}}
    corniches = _moulures(_logement(corniche={"choix": "moulure", "profil": profil, **VU}), "corniche__")
    assert [m["id"] for m in corniches] == ["corniche__sejour__0", "corniche__sejour__0_motif"]
    z = [p[2] for p in corniches[1]["sommets"]]
    assert 2.34 < min(z) < max(z) < 2.5


@pytest.mark.parametrize("profil", [{"hauteur": 0.1, "avancee": 0.1}, {"famille": "gorge", "traits": [{"forme": "droit", "long": 1}], "hauteur": 0.1, "avancee": 0.1},
                                    {"famille": "rococo", "hauteur": 0.1, "avancee": 0.1}, {"famille": "gorge", "hauteur": 0.1, "avancee": 0.1, "motif": {}}])
def test_un_profil_mal_dit_est_refuse(profil):
    with pytest.raises(ValidationError):
        _logement(corniche={"choix": "moulure", "profil": profil, **VU})


@pytest.mark.parametrize("fichier", EXEMPLES, ids=lambda f: f.stem)
def test_les_pieces_d_exemple_se_construisent(fichier):
    """Des moulures que nos logements n'ont pas (exemples/moulures) : tout est fermé, dans la pièce, et rien devant une ouverture."""
    log = Logement.model_validate(json.loads(fichier.read_text(encoding="utf-8")))
    moulures = plan_habille(log)["moulures"]
    assert len(moulures) >= len(log.pieces[0].moulures) + 1
    _pleines(moulures)
    sur_les_murs = [m for m in moulures if m["categorie"] == "menuiserie"]
    assert not _dans_les_ouvertures(log, sur_les_murs)
    x, y, z = zip(*[p for m in moulures for p in m["sommets"]])
    jeu = 1.1e-3  # (un motif ou un ornement entre d'un millimètre dans ce qui le porte)
    assert min(x) >= -jeu and max(x) <= 4.6 + jeu and min(y) >= -jeu and max(y) <= 5.4 + jeu and min(z) >= 0 and max(z) <= log.hauteur_sous_plafond + 0.002
