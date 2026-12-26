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
PLINTHE = {"mur": (0, 0.165), "creux": (0.006, 0.150), "planche": (0.018, 0.105), "sol": (0.018, 0)}
BOUTS = ["filet", "gorge", "dedans", "nez", "plafond"]  # (la fin de chaque trait de la corniche)
CARREE = [(0, 0), (4.4, 0), (4.4, 3.6), (0, 3.6)]  # (la même pièce, sans coffre)
APPAREILS = {"a": (0.5, 0.6, 1.42, 52, -0.5, 620, 600, 400), "b": (3.9, 0.5, 1.36, 118, 0.4, 600, 600, 402),
             "c": (0.6, 2.9, 1.5, -22, 0, 610, 600, 398), "d": (4.0, 3.0, 1.4, 205, 0.8, 590, 600, 400)}
ANGLES = {"a": 5, "b": 4}  # (les deux angles saillants du coffre, chacun vu d'une photo)


def _murs(contour) -> list[cm.Mur]:
    cotes = [(a, np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))) for a, b in zip(contour, contour[1:] + contour[:1])]
    return [cm.Mur(f"m{i}", a, (-u[1], u[0])) for i, (a, u) in enumerate(cotes)]


def _releves(graine=0, coupe=COUPE, a_lire=.0015, au_pixel=.4, au_sol=False, contours=(PLAN, VRAI), angles=ANGLES, tourne=.12, plus_haut=0.0):
    """(les appareils de la fiche, les murs du plan, les bandes, les coins) de la pièce inventée. `tourne` : ce dont l'orientation de la fiche est fausse, en
    degrés ; à 0, la photo est déjà redressée et chaque ligne est tenue par ses deux bouts. `plus_haut` : le vrai plafond, au-dessus de celui du plan."""
    hasard, (prevu, fait) = np.random.default_rng(graine), contours
    murs, vrais = _murs(prevu), _murs(fait)
    plan, sens = (0.0, -1) if au_sol else (PLAFOND, 1)
    vrai_plan = plan + (0 if au_sol else plus_haut)
    fiches = [cm.Appareil(n, [*(np.array(c[:5]) + hasard.normal(0, 1, 5) * [.08, .08, .03, tourne, tourne]), *c[5:]], doute=(cm.PLACE, cm.HAUTEUR, max(cm.TOURNE, 1 - tourne), cm.ZOOM))
              for n, c in APPAREILS.items()]

    def pixel(n, p):
        u, v, loin = projeter(p, APPAREILS[n])
        return (u, v) if loin > .1 and 0 <= u < 1200 and 0 <= v < 800 else None

    bandes, coins = [], []
    for f in fiches:
        for i, (m, vrai) in enumerate(zip(murs, vrais)):
            a, b, g = np.array(fait[i]), np.array(fait[(i + 1) % len(fait)]), np.array(vrai.g)
            vus = [s for s in np.linspace(.05, .95, 40) if pixel(f.nom, (*(a + (b - a) * s + g * .1), vrai_plan)) and pixel(f.nom, (*(a + (b - a) * s), vrai_plan - sens * .2))]
            if (np.array(APPAREILS[f.nom][:2]) - a) @ g < .2 or len(vus) < 5 or (max(vus) - min(vus)) * np.linalg.norm(b - a) < .4:
                continue
            la = a + (b - a) * np.mean(vus)
            lignes = {}
            for nom, (e, d) in coupe.items():
                # ce que l'œil lit sur la photo dépliée d'après la fiche et le plan : où le regard coupe le mur du plan, ou le plafond (le sol)
                u, v = projeter((*(la + g * e), vrai_plan - sens * d), APPAREILS[f.nom])[:2]
                vue, droite, haut = cm.orientation(f.cam)
                regard = vue + droite * (u - f.cam[6]) / f.cam[5] - haut * (v - f.cam[7]) / f.cam[5]
                loin, sous = (np.array(f.cam[:2]) - m.a) @ g, sens * (plan - f.cam[2])
                monte = sens * regard[2] / -(regard[:2] @ g)
                lignes[nom] = (monte * loin - sous if monte * loin <= sous else loin - sous / monte) + hasard.normal(0, a_lire)
            bouts = None if tourne else tuple(tuple(np.array(m.a) + (b - a) * q) for q in (min(vus), max(vus)))
            bandes.append(cm.Bande(f.nom, m.nom, tuple(np.array(m.a) + la - a), lignes, bouts))
    for n, k in angles.items():
        vers = np.array(vrais[k - 1].g) + np.array(vrais[k].g)
        points = {nom: pixel(n, (*(np.array(fait[k]) + vers * e), vrai_plan - sens * d)) for nom, (e, d) in coupe.items()}
        bord = projeter((*fait[k], vrai_plan - sens * cm.SOUS), APPAREILS[n])[0]
        coins.append(cm.Coin(n, (murs[k - 1].nom, murs[k].nom), {nom: tuple(np.array(p) + hasard.normal(0, au_pixel, 2)) for nom, p in points.items() if p}, bord))
    return fiches, murs, bandes, coins


def _resoudre(fiches, murs, bandes, coins, plan=PLAFOND, en_haut=True, **lus) -> cm.Coupe:
    return cm.resoudre(fiches, murs, [cm.Moulure(plan, en_haut, bandes, coins, **lus)])[0]


def _erreurs(c: cm.Coupe, coupe=COUPE) -> np.ndarray:
    return np.abs([np.subtract(c.points[n], coupe[n]) for n in coupe])


@pytest.mark.parametrize("graine", [0, 1, 2])
def test_la_coupe_les_appareils_et_le_coffre_mal_place_se_retrouvent_ensemble(graine):
    c = _resoudre(*_releves(graine))
    assert _erreurs(c).max() < 0.004  # une corniche de 15 × 17 cm, retrouvée à 4 mm près
    assert c.pixels < 1.0 and not c.a_relire() and not c.flous()
    assert list(c.murs_deplaces()) == ["m4"] and c.murs["m4"][0] == pytest.approx(0.15, abs=0.015)  # le coffre avance de 15 cm de plus que sur le plan
    fiches = {f.nom: f for f in _releves(graine)[0]}
    assert all(np.linalg.norm(np.array(fiches[n].cam[:3]) + b[:3] - APPAREILS[n][:3]) < 0.03 for n, b in c.appareils.items())  # chaque appareil à 3 cm près


def test_une_plinthe_se_mesure_de_meme_depuis_le_sol():
    c = _resoudre(*_releves(0, PLINTHE, au_sol=True), 0.0, False)
    assert _erreurs(c, PLINTHE).max() < 0.004 and list(c.murs_deplaces()) == ["m4"]


@pytest.mark.parametrize("graine", [0, 1, 2])
def test_la_corniche_et_la_plinthe_ensemble_disent_que_le_plafond_est_plus_haut(graine):
    fiches, murs, bandes, coins = _releves(graine, plus_haut=0.08)
    haut, bas = cm.resoudre(fiches, murs, [cm.Moulure(PLAFOND, True, bandes, coins), cm.Moulure(0.0, False, *_releves(graine, PLINTHE, au_sol=True)[2:])])
    assert haut.plafond_deplace() and haut.plafond[0] == pytest.approx(0.08, abs=0.01) and not bas.plafond_deplace()
    assert _erreurs(haut).max() < 0.004 and _erreurs(bas, PLINTHE).max() < 0.004 and list(bas.murs_deplaces()) == ["m4"]


def test_les_deux_bouts_d_une_ligne_disent_comment_l_appareil_est_tourne():
    """Une photo déjà redressée sur ses moulures, dont la place est fausse : la fiche croit le savoir à un degré près, les lignes le savent mieux."""
    for graine in range(3):
        c = _resoudre(*_releves(graine, contours=(CARREE, CARREE), angles={}, tourne=0.0))
        assert np.abs([b[3:] for b in c.appareils.values()]).max() < 0.2 and _erreurs(c).max() < 0.003


def _lus(hasard, faux=0.3) -> dict:
    """Les traits que l'œil lit d'une ligne à la suivante, et leurs tailles fausses."""
    q = [COUPE[n] for n in ("mur", *(BOUTS))]
    return {"traits": [("droit", (a[1] - b[1]) * hasard.uniform(1 - faux, 1 + faux), (b[0] - a[0]) * hasard.uniform(1 - faux, 1 + faux)) for a, b in zip(q, q[1:])], "bouts": BOUTS}


def test_les_proportions_lues_a_l_oeil_departagent_ce_que_les_photos_ne_disent_pas():
    """Une pièce sans coffre, deux photos prises de loin : elles disent mal si une ligne avance ou descend."""
    sans, avec = [], []
    for graine in range(8):
        fiches, murs, bandes, _ = _releves(graine, contours=(CARREE, CARREE), angles={}, a_lire=.003)
        bandes = [b for b in bandes if b.appareil in "ab" and np.linalg.norm(np.subtract(b.ou, APPAREILS[b.appareil][:2])) > 2.8]
        sans.append(_erreurs(_resoudre(fiches, murs, bandes, [])).mean())
        avec.append(_erreurs(_resoudre(fiches, murs, bandes, [], **_lus(np.random.default_rng(50 + graine)))).mean())
    assert np.mean(avec) < 0.75 * np.mean(sans) and np.mean(avec) < 0.008


def test_l_oeil_ne_pese_plus_rien_quand_les_photos_savent():
    """(26/12/2026) Les deux premières corniches d'app-004 avaient été lues trois fois trop plates."""
    fiches, murs, bandes, coins = _releves(0)
    lus = _lus(np.random.default_rng(0), faux=0)
    c = _resoudre(fiches, murs, bandes, coins, traits=[(f, long, avance / 3) for f, long, avance in lus["traits"]], bouts=BOUTS)
    assert _erreurs(c).max() < 0.004 and not c.flous()


def test_une_ligne_prise_pour_une_autre_est_dite_et_ne_gate_pas_le_reste():
    fiches, murs, bandes, coins = _releves(1)
    bandes[2].lignes["nez"] += 0.06
    c = _resoudre(fiches, murs, bandes, coins)
    assert [(ou, nom) for ou, nom, _ in c.a_relire()] == [(f"{bandes[2].appareil}, {bandes[2].mur}", "nez")]
    assert _erreurs(c).max() < 0.005


def test_une_ligne_vue_d_un_seul_endroit_est_dite_incertaine():
    fiches, murs, bandes, coins = _releves(0)
    bandes[0].lignes["rainure"] = bandes[0].lignes["dedans"] - 0.01
    c = _resoudre(fiches, murs, bandes, coins)
    assert c.flous() == ["rainure"] and _erreurs(c).max() < 0.004
    assert all(0 <= q < 0.3 for q in c.points["rainure"])  # (une place possible, jamais n'importe où)


def test_une_ligne_peut_etre_donnee_en_pixels():
    fiches, murs, bandes, coins = _releves(0, a_lire=0)
    nue = _resoudre(fiches, murs, bandes, coins)
    b, f = bandes[0], next(f for f in fiches if f.nom == bandes[0].appareil)
    g = next(m.g for m in murs if m.nom == b.mur)
    b.lignes["nez"] = tuple(projeter(cm.depuis_l_angle(b.ou, g, b.lignes["nez"], PLAFOND, True), f.cam)[:2])
    c = _resoudre(fiches, murs, bandes, coins)
    assert np.allclose([c.points[n] for n in COUPE], [nue.points[n] for n in COUPE], atol=5e-4)


def test_un_nom_de_photo_ou_de_mur_inconnu_est_refuse():
    fiches, murs, bandes, coins = _releves(0)
    with pytest.raises(ValueError, match="inconnu"):
        _resoudre(fiches, murs[:3], bandes, coins)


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


def test_les_lignes_se_voient_meme_pales_et_sur_une_pente():
    """Une clarté qui monte doucement ; dessus, un bord, une rainure sombre, une arête claire ; l'objectif les a brouillés sur un pixel (4 mm)."""
    t = np.arange(-0.30, 0.30, 0.0005)
    clarte = 150 + 60 * t + 12 * (t > 0.05) - 5 * np.exp(-0.5 * ((t + 0.10) / 0.002) ** 2) + 5 * np.exp(-0.5 * ((t - 0.15) / 0.002) ** 2)
    noyau = np.exp(-0.5 * (np.arange(-32, 33) / 8) ** 2)
    clarte = np.convolve(np.pad(clarte, 32, "edge"), noyau / noyau.sum(), "valid")
    lignes = cm.lignes_vues(t, clarte, 0.004)
    assert lignes == sorted(lignes) and all(any(q == sorte and abs(x - ou) < 0.001 for x, q, _ in lignes) for sorte, ou in (("bord", 0.05), ("sombre", -0.10), ("claire", 0.15)))
    assert not [x for x, _, _ in lignes if -0.29 < x < -0.12 or 0.17 < x < 0.29]  # rien là où la clarté ne fait que monter
    assert max(lignes, key=lambda q: q[2] * (q[1] == "bord"))[0] == pytest.approx(0.05, abs=0.001)


@pytest.mark.parametrize("graine, zoom", [(0, 0.76), (1, 1.3)])
def test_un_zoom_faux_d_un_quart_se_retrouve(graine, zoom):
    """La fiche de la photo « a » a le mauvais zoom : elle la place donc trop près (ou trop loin). Ses lignes sont données par deux points de la photo."""
    fiches, murs, bandes, coins = _releves(graine)
    hasard, vrai, f = np.random.default_rng(100 + graine), np.array(APPAREILS["a"], float), fiches[0]
    vers = np.array([np.cos(np.radians(vrai[3])), np.sin(np.radians(vrai[3]))])
    f.cam = [*(vrai[:2] + vers * (1 - zoom) * 3.2), vrai[2] + .03, vrai[3] + 1.0, vrai[4], vrai[5] * zoom, *vrai[6:]]
    f.doute = (cm.PLACE, cm.HAUTEUR, 1.0, cm.ZOOM)
    for b in (b for b in bandes if b.appareil == "a"):
        m = next(m for m in _murs(VRAI) if m.nom == b.mur)
        long = np.array([-m.g[1], m.g[0]])
        ou = np.array(m.a) + long * ((np.array(b.ou) - m.a) @ long)
        b.lignes = {n: tuple(tuple(np.array(projeter((*(ou + long * s + np.array(m.g) * e), PLAFOND - d), vrai)[:2]) + hasard.normal(0, .5, 2)) for s in (-.4, .4))
                    for n, (e, d) in COUPE.items()}
    c = _resoudre(fiches, murs, bandes, coins)
    assert _erreurs(c).max() < .005 and f.cam[5] * np.exp(c.appareils["a"][6]) == pytest.approx(vrai[5], rel=.06)
