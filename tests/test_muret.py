"""Le MURET (2/12/2026) : fin, bas, absent du plan ; sa longueur et sa hauteur se mesurent, son épaisseur est celle d'un muret."""
from moteur import meubles, meubles_photos
from moteur.lecture_photos import SORTES
from moteur.reperer_meubles import GROUPE_DE, volume_bati


def test_le_muret_est_une_sorte_lue_et_un_volume_bati():
    assert "muret" in meubles.CATEGORIES and "muret" in meubles.SUR_MESURE
    assert "muret" in SORTES
    assert "muret" in meubles_photos.VOLUMES
    assert GROUPE_DE["muret"] == "rangement"


def test_epaisseur_d_un_muret_jamais_mesuree():
    emprises = [{"grand": 1.7, "petit": 0.55, "sens": 0.0, "distance": 2.5, "coupe": False}]  # le relief voit 55 cm : du bruit
    m = meubles_photos.taille_mesuree("muret", emprises)
    assert m["grand"] == 1.7 and m["petit"] == meubles_photos.MURET_EPAISSEUR_M


def test_un_muret_ne_monte_pas_au_plafond():
    dims, _ = volume_bati((1.7, 0.12, 1.05), 0.0, {"haut": 2.6, "sens": None}, 2.7, "muret")
    assert dims[2] == meubles_photos.MURET_HAUT_MAX_M
    dims, _ = volume_bati((1.7, 0.12, 1.05), 0.0, {"haut": 1.0, "sens": None}, 2.7, "muret")
    assert dims[2] == 1.0
    dims, _ = volume_bati((1.2, 0.3, 1.2), 0.0, {"haut": 2.6, "sens": None}, 2.7, "caisson")  # un caisson, lui, va au plafond
    assert dims[2] == 2.7
