"""Les nappes de tissu de la maquette (moteur/blender/tissus.py, 23/11/2026) : un rideau ne passe jamais derrière son voilage.
Vu dans le film d'app-001 : des points clairs dans les grands rideaux tirés, là où un pli du voilage traversait le rideau."""
import numpy as np
import pytest

from moteur.blender import tissus

HAUT = 2.6


def fenetre(demi: float = 1.05):
    """Le voilage d'une baie de 2,10 m et ses deux rideaux tirés, comme la maquette les découpe."""
    voilage = tissus.nappe("Voilage_O8", -demi - 0.15, demi + 0.15, 0.10, 0.01, HAUT, "voilage")
    gauche = tissus.nappe("Rideau_O8_g", -1.08, -0.40, 0.16, 0.01, HAUT, "rideaux_tires")
    droite = tissus.nappe("Rideau_O8_d", 0.14, 1.08, 0.16, 0.01, HAUT, "rideaux_tires")
    return voilage, gauche, droite


def test_la_collection_de_tissus_est_la():
    assert all(tissus.bande(sorte) is not None for sorte in tissus.BANDES)


def test_une_nappe_tient_dans_sa_place():
    voilage, gauche, _ = fenetre()
    assert float(gauche["x"][0].min()) == pytest.approx(-1.08, abs=0.02) and float(gauche["x"][0].max()) == pytest.approx(-0.40, abs=0.02)
    assert float(gauche["z"].max()) == pytest.approx(HAUT, abs=0.01) and float(gauche["z"].min()) >= 0.0
    # les plis restent dans la demi-profondeur de leur sorte (les mêmes que le contrôle des collisions)
    assert float(np.abs(gauche["y"] - 0.16).max()) <= 0.05 + 1e-4 and float(np.abs(voilage["y"] - 0.10).max()) <= 0.03 + 1e-4


def test_le_rideau_ne_passe_jamais_derriere_son_voilage():
    voilage, gauche, droite = fenetre()
    # sans la correction, les plis se croisent ou se frôlent (c'était le défaut vu dans le film)
    assert min(tissus.ecart_au_pire(gauche, voilage), tissus.ecart_au_pire(droite, voilage)) < 0.004
    for pan in (gauche, droite):
        avant = pan["y"].copy()
        bouges = tissus.passer_devant(pan, voilage)
        assert tissus.ecart_au_pire(pan, voilage) >= tissus.JEU_TISSUS - 1e-4
        # jamais vers le mur, et le rideau ne sort pas de sa place (zéro collision inchangé)
        assert bouges > 0 and bool((pan["y"] >= avant - 1e-6).all())
        assert float(pan["y"].max()) == pytest.approx(float(avant.max()), abs=1e-6)


def profondeur(pan, y):
    """La profondeur des plis d'un pan, du creux au dos (presque tous les points : du 5e au 95e centième)."""
    return float(np.percentile(pan["y"] - y, 95) - np.percentile(pan["y"] - y, 5))


def test_les_plis_gardent_la_profondeur_de_leur_sorte():
    """29/11/2026 : la maquette ne gardait que la moitié de la profondeur calculée des plis (la bande était aplatie d'après
    son point le plus profond) ; dans le film les plis étaient 2,5 fois plus faibles que sur les photos."""
    for nom, x0, x1, y, sorte in (("Rideau_O6_d", 0.50, 0.97, 0.16, "rideaux"), ("Rideau_O4_g", -0.90, -0.65, 0.16, "rideaux"),
                                  ("Rideau_O2_d", 0.70, 1.64, 0.16, "rideaux_tires"), ("Voilage_O1", -1.6, 1.6, 0.10, "voilage")):
        demi = tissus.BANDES[sorte][1]
        pan = tissus.nappe(nom, x0, x1, y, 0.01, HAUT, sorte)
        assert profondeur(pan, y) >= 1.2 * demi, (nom, profondeur(pan, y))
        assert float(np.abs(pan["y"] - y).max()) <= demi + 1e-4


def test_un_rideau_ramasse_est_serre_a_sa_tringle():
    """Un rideau ramassé sur le côté n'est pas un panneau droit : serré à sa tringle, il s'ouvre en descendant (photos
    d'app-004). Un rideau tiré, lui, pend droit."""
    pan = tissus.nappe("Rideau_O6_d", 0.50, 0.97, 0.16, 0.01, HAUT, "rideaux")
    en_haut, portee = tissus.EVENTAIL["rideaux"]
    hauteurs = pan["z"].mean(axis=1)
    largeur = lambda z: float(np.ptp(pan["x"][int(np.argmin(np.abs(hauteurs - z)))]))
    assert largeur(HAUT) == pytest.approx(en_haut * 0.47, abs=0.03)
    assert largeur(HAUT * (1 - portee) - 0.1) == pytest.approx(0.47, abs=0.05)
    assert largeur(HAUT - 0.5) < largeur(0.5)
    assert float(pan["x"].min()) >= 0.50 - 0.04 and float(pan["x"].max()) <= 0.97 + 0.04
    tire = tissus.nappe("Rideau_O8_d", 0.14, 1.08, 0.16, 0.01, HAUT, "rideaux_tires")
    assert float(np.ptp(tire["x"][0])) == pytest.approx(0.94, abs=0.03)


def test_le_voilage_se_range_derriere_un_rideau():
    """Derrière un rideau (là où on ne le voit pas) le voilage se range du côté du mur : le rideau garde ses creux au lieu
    de les perdre contre lui ; ailleurs le voilage ne change pas."""
    voilage, _, droite = fenetre()
    temoin = tissus.nappe("Rideau_O8_d", 0.14, 1.08, 0.16, 0.01, HAUT, "rideaux_tires")
    tissus.passer_devant(temoin, voilage)  # sans rangement : le rideau perd ses creux contre le voilage
    avant = voilage["y"].copy()
    assert tissus.reculer_derriere(voilage, [(0.14, 1.08)], 0.10) > 0
    cache = (voilage["x"] > 0.14 + 0.05) & (voilage["x"] < 1.08 - 0.05)
    dehors = (voilage["x"] < 0.14) | (voilage["x"] > 1.08)
    demi = tissus.BANDES["voilage"][1]
    assert float(voilage["y"][cache].max()) <= 0.10 - demi + 2 * demi * tissus.RECUL_VOILAGE + 1e-4
    assert bool((voilage["y"][dehors] == avant[dehors]).all()) and bool((voilage["y"] <= avant + 1e-6).all())
    bouges = tissus.passer_devant(droite, voilage)
    assert bouges < 0.03 * droite["y"].size and tissus.ecart_au_pire(droite, voilage) >= tissus.JEU_TISSUS - 1e-4
    assert profondeur(droite, 0.16) > profondeur(temoin, 0.16)


def test_sans_voilage_derriere_le_rideau_ne_change_pas():
    """Un rideau à côté de son voilage (aucun recouvrement) : rien à repousser."""
    voilage = tissus.nappe("Voilage_O6", -0.60, 0.60, 0.10, 0.01, HAUT, "voilage")
    pan = tissus.nappe("Rideau_O6_d", 0.70, 0.95, 0.16, 0.01, HAUT, "rideaux")
    avant = pan["y"].copy()
    assert tissus.passer_devant(pan, voilage) == 0 and bool((pan["y"] == avant).all())
    assert tissus.ecart_au_pire(pan, voilage) is None


def test_un_rideau_clair_laisse_passer_une_part_du_jour_un_rideau_sombre_rien():
    """7/12/2026 : les rideaux blancs du séjour d'app-005 sortaient gris-beige à contre-jour. Plus le tissu est clair, plus
    il laisse passer de jour ; un tissu sombre reste opaque."""
    blanc, ecru, gris, brun = (tissus.part_de_jour(c) for c in ([240, 240, 236], [232, 215, 191], [153, 144, 137], [113, 82, 91]))
    assert 0.25 < blanc <= tissus.JOUR_MAX
    assert 0.0 < ecru < blanc
    assert gris == 0.0 and brun == 0.0
