"""LIRE UNE MOULURE SUR LES PHOTOS, D'UN BOUT À L'AUTRE (outils/lecture_photos/preparer_moulures.py, 26/12/2026) : les images à lire, la mesure, le contrôle,
sur une pièce inventée (tests/piece_moulee.py) dont on connaît la vraie corniche et la vraie plinthe."""
import json

import cv2
import numpy as np
import pytest

import piece_moulee as inventee
from moteur import coupe_moulure, moulures
from piece_moulee import pm

# une petite moulure en bas, une grande gorge, une baguette qui pend du plafond ; une plinthe à doucine
CORNICHE = [("droit", 0, .012), ("droit", .022, 0), ("droit", 0, .010), ("creux", .070, .060), ("creux", -.030, .034), ("droit", -.012, .014), ("droit", .034, .028),
            ("droit", 0, .004), ("droit", .018, 0)]
PLINTHE = [("droit", 0, .006), ("bombe", .012, .008), ("droit", 0, .004), ("droit", .095, 0)]
HSP = 2.60
RENTRANT = [(0, 0), (4, 0), (4, 5), (0, 5)]
CONDUIT = [(0, 0), (4, 0), (4, 5), (2.6, 5), (2.6, 4.7), (1.4, 4.7), (1.4, 5), (0, 5)]  # (un conduit de cheminée au milieu du mur du fond)


def _fins(d: dict, en_haut: bool) -> dict:
    """Où finissent les traits de ce profil, dans l'ordre."""
    traits = [(t["forme"], t["long"], t["avance"]) for t in d["profil"]["traits"]]
    kx, ky = moulures.echelles(traits, d["profil"]["hauteur"], d["profil"]["avancee"])
    return inventee.fins([(f, a * kx, b * ky) for f, a, b in traits], en_haut)


def test_une_moulure_inventee_se_retrouve_d_apres_trois_photos(tmp_path):
    hasard = np.random.default_rng(1)
    fiches = {n: [*(np.array(c[:5]) + hasard.normal(0, 1, 5) * [.06, .06, .03, .8, .5]), *c[5:]] for n, c in inventee.APPAREILS.items()}
    for k, (n, c) in enumerate(inventee.APPAREILS.items()):
        cv2.imwrite(str(tmp_path / f"{n}.jpg"), inventee.photographier(c, CORNICHE, PLINTHE, k), [cv2.IMWRITE_JPEG_QUALITY, 93])
    noms = ("x", "y", "z", "cap", "tangage", "f", "u0", "v0")
    cameras = {n: {"largeur": inventee.L, "hauteur": inventee.H, "piece": "sejour", "camera": dict(zip(noms, map(float, c)))} for n, c in fiches.items()}
    logement, fiche, lue = (tmp_path / f"{n}.json" for n in ("logement", "cameras", "moulures"))
    logement.write_text(json.dumps(inventee.logement()), encoding="utf-8")
    fiche.write_text(json.dumps({"photos": str(tmp_path), "cameras": cameras}), encoding="utf-8")

    liste = pm.preparer(logement, fiche, tmp_path / "a-lire")
    assert {"sejour-haut-1.jpg", "sejour-haut-coin-1.jpg", "sejour-bas-1.jpg"} <= set(liste[0]["images"]) and all((tmp_path / "a-lire" / i).is_file() for i in liste[0]["images"])
    lecture = inventee.lire(liste, fiches, CORNICHE, PLINTHE, hasard)
    lue.write_text(json.dumps(lecture), encoding="utf-8")

    assert pm.mesurer(logement, fiche, lue, tmp_path) == 0
    mesuree = json.loads((tmp_path / "moulures-mesurees.json").read_text(encoding="utf-8"))["pieces"]["sejour"]
    for champ, vrais, en_haut in (("corniche", CORNICHE, True), ("plinthes", PLINTHE, False)):
        vraies = inventee.fins(vrais, en_haut)
        lues, trouvees = (1000 * np.abs([np.subtract(q[n], vraies[n]) for n in vraies]).mean(0) for q in (_fins(d[champ], en_haut) for d in (lecture["pieces"]["sejour"], mesuree)))
        assert trouvees[0] < 5 and trouvees[1] < 3 and trouvees.sum() < 0.5 * lues.sum(), champ  # (en millimètres : ce qui avance, ce qui descend)
        assert set(mesuree[champ]["mesure"]["appareils"]) == set(fiches)

    assert pm.controle(logement, fiche, tmp_path / "moulures-mesurees.json", tmp_path / "controle") == 0
    assert (tmp_path / "controle" / "sejour-haut-controle-1.jpg").is_file() and (tmp_path / "controle" / "sejour-bas-controle-1.jpg").is_file()


# ------------------------------------------------------------------------------------------------------------ les images à lire


def _appareil(ici, vers, f=1500.0) -> list[float]:
    d = np.array(vers, float) - ici
    return [*ici, float(np.degrees(np.arctan2(d[1], d[0]))), float(np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))), f, 1000.0, 750.0]


def test_un_angle_vu_par_la_tranche_ou_de_dos_n_est_pas_montre():
    angles = pm.angles_du_contour("s", RENTRANT, 0.0, HSP)
    fond = next(a for a in angles if np.allclose(a.coin, (4, 5)))
    noir = np.zeros((1500, 2000, 3), np.uint8)
    en_face = pm.Vue("dans l'axe", noir, _appareil((1, 2, 1.5), (4, 5, 2.4)))  # (sur la ligne qui partage l'angle : la coupe s'y réduit à un trait)
    de_cote = pm.Vue("de côté", noir, _appareil((0.7, 3.6, 1.5), (4, 5, 2.4)))
    assert pm.angles_vus([fond], [en_face], [], True) == []
    assert [(v.nom, a.rang) for v, a, _ in pm.angles_vus([fond], [en_face, de_cote], [], True)] == [("de côté", fond.rang)]
    saillants = [a for a in pm.angles_du_contour("s", CONDUIT, 0.0, HSP) if a.saillant]
    assert sorted(tuple(a.coin) for a in saillants) == [(1.4, 4.7), (2.6, 4.7)]
    assert all(a.coin[1] + 0.05 * a.pas[1] < 4.7 for a in saillants)  # la moulure s'écarte du conduit, vers la pièce
    droite = next(a for a in saillants if a.coin[0] == 2.6)
    assert pm.angles_vus([droite], [pm.Vue("derrière", noir, _appareil((1.4, 4.9, 1.5), (2.6, 4.7, 2.4)))], [], True) == []


def test_un_coin_se_lit_en_pixels_de_la_photo_sur_ses_deux_regles():
    a = next(a for a in pm.angles_du_contour("s", CONDUIT, 0.0, HSP) if np.allclose(a.coin, (2.6, 4.7)))
    v = pm.Vue("p", np.full((1500, 2000, 3), 90, np.uint8), _appareil((0.8, 1.2, 1.5), (2.6, 4.7, 2.4)))
    (u, w), _ = (q[0] for q in v.projeter(a.point(np.array([0.05]), np.array([0.07]), True)))
    v.image[int(round(w)), int(round(u))] = 255
    vue, (x0, y0), z = pm.de_pres(v, pm.autour_du_coin(a, True))
    y, x = np.unravel_index(vue[..., 0].argmax(), vue.shape[:2])
    assert z >= 1 and (x0 + (x + 0.5) / z - 0.5, y0 + (y + 0.5) / z - 0.5) == pytest.approx((round(u), round(w)), abs=0.6)
    large = pm.de_pres(v, pm.autour_du_coin(a, True), doute=0.15)
    assert large[1][0] < x0 and large[1][1] < y0  # (un appareil mal placé : on en montre un peu plus autour)
    graduee = pm.graduer(vue, (x0, y0), z)
    pas = next(q for q in (5, 10, 20, 50, 100) if q * z >= 45)
    rang = -(-x0 // pas) * pas  # le premier nombre écrit : son repère noir, au-dessus de la photo, est au milieu de ce pixel
    assert (graduee[20, 44 + int(round((rang - x0 + 0.5) * z - 0.5))] == 0).all()


def test_une_baguette_qui_pend_cache_ce_qui_est_derriere_elle():
    traits = [("droit", 0, .01), ("droit", .06, 0), ("droit", 0, .05), ("droit", -.04, 0), ("droit", 0, .03), ("droit", .06, 0)]
    brut, fins = moulures.profil_brut(traits), inventee.fins(traits, True)

    def vues(d: float) -> set[str]:
        q = pm.aretes_visibles(brut, d, 1.1)
        return {n for n, p in fins.items() if any(np.allclose(p, a, atol=1e-6) for a in q)}

    assert vues(3.0) == {"mur", "t0", "t3", "t4", "plafond"}  # de loin, le fond du creux est derrière la baguette
    assert vues(0.35) >= {"t1", "t3", "t4"}  # de tout près, on lève les yeux et on le voit


def test_un_mur_qui_avance_emmene_ses_deux_angles():
    cotes = [pm.Cote("s", i, a, b, 0.0, HSP) for i, (a, b) in enumerate(zip(CONDUIT, CONDUIT[1:] + CONDUIT[:1]))]
    neufs, coins = pm.deplacer(cotes, pm.angles_du_contour("s", CONDUIT, 0.0, HSP), {"s cote 4": 0.15})
    assert np.allclose([neufs[4].a, neufs[4].b], [(2.6, 4.55), (1.4, 4.55)]) and np.allclose(neufs[3].a, (2.6, 5))
    assert {tuple(np.round(a.coin, 3)) for a in coins if a.saillant} == {(2.6, 4.55), (1.4, 4.55)}


def test_la_plinthe_ne_se_lit_pas_devant_une_porte():
    logement = inventee.logement()
    logement["ouvertures"] = [{"id": "p", "type": "porte", "mur": "m1", "position": 1.1, "largeur": 0.8, "hauteur": 2.04, "statut": "mesure", "source": "essai"},
                              {"id": "f", "type": "fenetre", "mur": "m2", "position": 1.0, "largeur": 1.2, "hauteur": 1.3, "allege": 0.9, "statut": "mesure", "source": "essai"}]
    cotes = pm.cotes_des_pieces(logement)["sejour"]
    assert [len(c.portes) for c in cotes] == [0, 1, 0, 0] and cotes[1].portes[0] == pytest.approx((0.9, 1.9))
    v = pm.Vue("photo-01", np.zeros((inventee.H, inventee.L, 3), np.uint8), inventee.APPAREILS["photo-01"])
    assert all(s.max() < 0.9 or s.min() > 1.9 for s, _ in pm.morceaux_vus(v, cotes[1], [], False)) and pm.morceaux_vus(v, cotes[1], [], False)
    assert max(np.ptp(s) for s, _ in pm.morceaux_vus(v, cotes[1], [], True)) > 1.5  # la corniche passe au-dessus


def test_les_profils_vus_sur_la_meme_photo_se_calculent_ensemble():
    def profil(nom, *photos):
        return nom, [], coupe_moulure.Moulure(2.6, True, [coupe_moulure.Bande(p, "m", (0, 0), {}) for p in photos], [])
    ensembles = pm.relies([profil("corniche 1", "a", "b"), profil("corniche 2", "d"), profil("plinthe 1", "c", "a"), profil("plinthe 2", "e", "d"), profil("seule", "f")])
    assert sorted(sorted(n for n, _, _ in e) for e in ensembles) == [["corniche 1", "plinthe 1"], ["corniche 2", "plinthe 2"], ["seule"]]
