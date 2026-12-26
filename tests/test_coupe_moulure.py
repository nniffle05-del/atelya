"""LA COUPE D'UNE MOULURE, PAR LES LIGNES QU'ELLE FAIT SUR LES PHOTOS (moteur/coupe_moulure.py, 26/12/2026). Une pièce inventée : son coffre de cheminée
est plus profond que sur le plan, sa corniche pend du plafond, ses quatre appareils ne sont pas tout à fait là où le dit leur fiche. Les lignes sont
relevées comme on le fait à l'œil : à un ou deux millimètres près le long des murs, à un demi-pixel près dans les angles."""
import numpy as np
import pytest

from moteur import coupe_moulure as cm
from moteur import moulures
from moteur.camera_photo import projeter

PLAFOND = 2.62
PLAN = [(0, 0), (4.4, 0), (4.4, 3.6), (2.9, 3.6), (2.9, 3.4), (1.6, 3.4), (1.6, 3.6), (0, 3.6)]
VRAI = [(x, 3.25 if y == 3.4 else y) for x, y in PLAN]  # (le coffre de cheminée avance de 35 cm, pas de 20)
COUPE = {"mur": (0, 0.150), "filet": (0.012, 0.118), "gorge": (0.012, 0.098), "dedans": (0.120, 0.040), "nez": (0.150, 0.052), "plafond": (0.172, 0)}
APPAREILS = {"a": (0.5, 0.6, 1.42, 52, -0.5, 620, 600, 400), "b": (3.9, 0.5, 1.36, 118, 0.4, 600, 600, 402),
             "c": (0.6, 2.9, 1.5, -22, 0, 610, 600, 398), "d": (4.0, 3.0, 1.4, 205, 0.8, 590, 600, 400)}
ANGLES = {"a": 5, "b": 4}  # (les deux angles saillants du coffre, chacun vu d'une photo)


def _murs(contour) -> list[cm.Mur]:
    cotes = [(a, np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))) for a, b in zip(contour, contour[1:] + contour[:1])]
    return [cm.Mur(f"m{i}", a, (-u[1], u[0])) for i, (a, u) in enumerate(cotes)]


def _releves(graine=0, coupe=COUPE, a_lire=.0015, au_pixel=.4, au_sol=False):
    """(les appareils de la fiche, les murs du plan, les bandes, les coins) de la pièce inventée."""
    hasard, murs, vrais = np.random.default_rng(graine), _murs(PLAN), _murs(VRAI)
    bouts = {n: [*c[:2], (PLAFOND - c[2]) if au_sol else c[2], c[3], -c[4] if au_sol else c[4], *c[5:]] for n, c in APPAREILS.items()}
    plan, sens = (0.0, -1) if au_sol else (PLAFOND, 1)
    fiches = [cm.Appareil(n, [*(np.array(c[:5]) + hasard.normal(0, 1, 5) * [.08, .08, .03, .12, .12]), *c[5:]]) for n, c in bouts.items()]

    def pixel(n, p):
        u, v, loin = projeter(p, bouts[n])
        return (u, v) if loin > .1 and 0 <= u < 1200 and 0 <= v < 800 else None

    bandes, coins = [], []
    for f in fiches:
        for i, (m, vrai) in enumerate(zip(murs, vrais)):
            a, b, g = np.array(VRAI[i]), np.array(VRAI[(i + 1) % len(VRAI)]), np.array(vrai.g)
            vus = [s for s in np.linspace(.05, .95, 40) if pixel(f.nom, (*(a + (b - a) * s + g * .1), plan)) and pixel(f.nom, (*(a + (b - a) * s), plan - sens * .2))]
            if (np.array(bouts[f.nom][:2]) - a) @ g < .2 or len(vus) < 5 or (max(vus) - min(vus)) * np.linalg.norm(b - a) < .4:
                continue
            la = a + (b - a) * np.mean(vus)
            lignes = {}
            for nom, (e, d) in coupe.items():
                # ce que l'œil lit sur la photo dépliée d'après la fiche et le plan : où le regard coupe le mur du plan, ou le plafond (le sol)
                u, v = pixel(f.nom, (*(la + g * e), plan - sens * d))
                vue, droite, haut = cm.orientation(f.cam)
                regard = vue + droite * (u - f.cam[6]) / f.cam[5] - haut * (v - f.cam[7]) / f.cam[5]
                loin, sous = (np.array(f.cam[:2]) - m.a) @ g, sens * (plan - f.cam[2])
                monte = sens * regard[2] / -(regard[:2] @ g)
                lignes[nom] = (monte * loin - sous if monte * loin <= sous else loin - sous / monte) + hasard.normal(0, a_lire)
            bandes.append(cm.Bande(f.nom, m.nom, tuple(np.array(m.a) + la - a), lignes))
    for n, k in ANGLES.items():
        vers = np.array(vrais[k - 1].g) + np.array(vrais[k].g)
        points = {nom: pixel(n, (*(np.array(VRAI[k]) + vers * e), plan - sens * d)) for nom, (e, d) in coupe.items()}
        bord = pixel(n, (*VRAI[k], plan - sens * cm.SOUS))[0]
        coins.append(cm.Coin(n, (murs[k - 1].nom, murs[k].nom), {nom: tuple(np.array(p) + hasard.normal(0, au_pixel, 2)) for nom, p in points.items() if p}, bord))
    return fiches, murs, bandes, coins


def _erreurs(c: cm.Coupe, coupe=COUPE) -> np.ndarray:
    return np.abs([np.subtract(c.points[n], coupe[n]) for n in coupe])


@pytest.mark.parametrize("graine", [0, 1, 2])
def test_la_coupe_les_appareils_et_le_coffre_mal_place_se_retrouvent_ensemble(graine):
    c = cm.resoudre(*_releves(graine), PLAFOND)
    assert _erreurs(c).max() < 0.004  # une corniche de 15 × 17 cm, retrouvée à 4 mm près
    assert c.pixels < 1.0 and not c.a_relire() and not c.flous()
    assert list(c.murs_deplaces()) == ["m4"] and c.murs["m4"][0] == pytest.approx(0.15, abs=0.015)  # le coffre avance de 15 cm de plus que sur le plan
    fiches = {f.nom: f for f in _releves(graine)[0]}
    assert all(np.linalg.norm(np.array(fiches[n].cam[:3]) + b[:3] - APPAREILS[n][:3]) < 0.03 for n, b in c.appareils.items())  # chaque appareil à 3 cm près


def test_une_plinthe_se_mesure_de_meme_depuis_le_sol():
    plinthe = {"mur": (0, 0.165), "creux": (0.006, 0.150), "planche": (0.018, 0.105), "sol": (0.018, 0)}
    c = cm.resoudre(*_releves(0, plinthe, au_sol=True), 0.0, en_haut=False)
    assert _erreurs(c, plinthe).max() < 0.004 and list(c.murs_deplaces()) == ["m4"]


def test_une_ligne_prise_pour_une_autre_est_dite_et_ne_gate_pas_le_reste():
    fiches, murs, bandes, coins = _releves(1)
    bandes[2].lignes["nez"] += 0.06
    c = cm.resoudre(fiches, murs, bandes, coins, PLAFOND)
    assert [(ou, nom) for ou, nom, _ in c.a_relire()] == [(f"{bandes[2].appareil}, {bandes[2].mur}", "nez")]
    assert _erreurs(c).max() < 0.005


def test_une_ligne_vue_d_un_seul_endroit_est_dite_incertaine():
    fiches, murs, bandes, coins = _releves(0)
    bandes[0].lignes["rainure"] = bandes[0].lignes["dedans"] - 0.01
    c = cm.resoudre(fiches, murs, bandes, coins, PLAFOND)
    assert c.flous() == ["rainure"] and _erreurs(c).max() < 0.004
    assert all(0 <= q < 0.3 for q in c.points["rainure"])  # (une place possible, jamais n'importe où)


def test_une_ligne_peut_etre_donnee_en_pixels():
    fiches, murs, bandes, coins = _releves(0, a_lire=0)
    nue = cm.resoudre(fiches, murs, bandes, coins, PLAFOND)
    b, f = bandes[0], next(f for f in fiches if f.nom == bandes[0].appareil)
    g = next(m.g for m in murs if m.nom == b.mur)
    b.lignes["nez"] = tuple(projeter(cm.depuis_l_angle(b.ou, g, b.lignes["nez"], PLAFOND, True), f.cam)[:2])
    c = cm.resoudre(fiches, murs, bandes, coins, PLAFOND)
    assert np.allclose([c.points[n] for n in COUPE], [nue.points[n] for n in COUPE], atol=5e-4)


def test_un_nom_de_photo_ou_de_mur_inconnu_est_refuse():
    fiches, murs, bandes, coins = _releves(0)
    with pytest.raises(ValueError, match="inconnu"):
        cm.resoudre(fiches, murs[:3], bandes, coins, PLAFOND)


def test_les_traits_lus_a_l_oeil_passent_par_les_points_trouves():
    # lus à l'œil, à peu près : un filet, une gorge trop petite, une baguette qui pend
    lus = [("droit", 0, .010), ("droit", .03, 0), ("creux", .09, .09), ("creux", -.02, .02), ("droit", -.01, .02), ("droit", 0, .003), ("droit", .05, .02)]
    bouts = [None, "filet", "haut", "dedans", "nez", None, "plafond"]
    points = {**COUPE, "haut": (0.080, 0.004)}
    traits = cm.passer_par(lus, bouts, points)
    long, avance = 0.0, 0.0
    for (_, l, a), bout in zip(traits, bouts):
        long, avance = long + l, avance + a
        if bout:
            assert (avance, points["mur"][1] - long) == pytest.approx(points[bout], abs=1e-9)
    assert [t[0] for t in traits] == [t[0] for t in lus]
    assert not moulures.se_croise(moulures.profil_brut(traits))


def test_un_trait_que_les_points_retournent_est_refuse():
    with pytest.raises(ValueError, match="trait 1"):
        cm.passer_par([("creux", .05, .05), ("droit", .02, 0)], ["haut", None], {"mur": (0, .1), "haut": (-.02, .04)})
