"""Les découpes des meubles (moteur/masques.py, 30/11/2026) : rangées sur le disque, puis couleur et détourage du meuble seul."""
import numpy as np

from moteur import masques
from moteur import meubles_photos as mp
from moteur import meubles_ressemblants as mr


def _photo():
    """Une chaise blanche (un « L » fin) devant un parquet brun : le cœur de son rectangle montre surtout le parquet."""
    rgb = np.zeros((200, 300, 3), np.uint8)
    rgb[:] = (150, 100, 60)  # le parquet
    masque = np.zeros((200, 300), bool)
    masque[40:160, 100:125] = True  # le dossier
    masque[135:160, 100:200] = True  # l'assise
    rgb[masque] = (240, 240, 236)
    return rgb, masque, [100, 40, 200, 160]


def test_les_decoupes_voyagent_sur_le_disque(tmp_path):
    _, masque, _ = _photo()
    masques.ecrire(tmp_path / "masques" / "photo-01.npz", masque.shape, {3: {"masque": masque, "note": 0.91}, 7: {"masque": ~masque, "note": 0.4}})
    lues = masques.lire(tmp_path / "masques", "photo-01")
    assert set(lues) == {3, 7} and np.array_equal(lues[3]["masque"], masque) and abs(lues[3]["note"] - 0.91) < 1e-6
    assert masques.lire(tmp_path / "masques", "photo-02") == {} and masques.lire(None, "photo-01") == {}


def test_une_decoupe_douteuse_ne_sert_pas():
    _, masque, boite = _photo()
    assert masques.sur({"masque": masque, "note": 0.9}, boite)
    assert not masques.sur({"masque": masque, "note": 0.6}, boite)  # le découpeur lui-même doute
    plein = np.zeros_like(masque)
    plein[40:160, 100:200] = True
    assert not masques.sur({"masque": plein, "note": 0.95}, boite)  # « tout le rectangle » : un mur uni, pas un meuble
    assert not masques.sur({"masque": np.zeros_like(masque), "note": 0.95}, boite) and not masques.sur(None, boite)


def test_la_couleur_est_mesuree_sur_le_meuble_seul():
    rgb, masque, boite = _photo()
    cam = (0.0, 0.0, 1.4, 0.0, -10.0, 300.0, 150.0, 100.0)
    assert mp.mesurer(boite, cam, 300, 200, rgb)["couleur"] == [150, 100, 60]  # le cœur du rectangle : le parquet
    avec = mp.mesurer(boite, cam, 300, 200, rgb, masque)
    assert avec["couleur"] == [240, 240, 236] and avec["couleur_du_rectangle"] == [150, 100, 60]
    assert masques.couleur(rgb, np.zeros_like(masque)) is None  # rien à mesurer


def test_le_meuble_detoure_est_seul_sur_le_fond_des_vignettes():
    rgb, masque, boite = _photo()
    seul = masques.detourer(rgb, masque, fond=mr.FOND, marge=0.0)
    assert seul.shape == (120, 100, 3)
    assert tuple(seul[5, 5]) == (240, 240, 236) and tuple(seul[5, 60]) == (mr.FOND,) * 3  # le parquet a disparu
    carre = mr.carre(rgb, boite, masque=masque)
    assert carre.shape == (mr.COTE, mr.COTE, 3) and not (np.abs(carre.astype(int) - (150, 100, 60)).sum(2) < 12).any()
    assert (np.abs(mr.carre(rgb, boite).astype(int) - (150, 100, 60)).sum(2) < 12).any()  # sans découpe : le parquet est là


def test_les_objets_ajoutes_par_la_lecture_ont_aussi_leur_decoupe(tmp_path):
    liste = [{"numero": 1, "boite": [10, 10, 60, 60]}, {"numero": 2, "boite": [5, 5, 20, 20]}]
    voulus = masques.rectangles_a_decouper(liste, {"manquants": [{"sorte": "fauteuil", "boite": [30, 30, 90, 80]}]})
    assert voulus == {1: [10.0, 10.0, 60.0, 60.0], 2: [5.0, 5.0, 20.0, 20.0], -1: [30.0, 30.0, 90.0, 80.0]}
    assert masques.rectangles_a_decouper(liste, None).keys() == {1, 2}
    masque = np.zeros((100, 120), bool)
    masque[35:75, 35:85] = True
    masques.ecrire(tmp_path / "masques" / "photo-01.npz", masque.shape, {n: {"masque": masque, "note": 0.9, "boite": b} for n, b in voulus.items()})
    lues = masques.lire(tmp_path / "masques", "photo-01")
    assert set(lues) == {1, 2, -1} and lues[-1]["masque"].sum() == masque.sum()
    # une découpe ne vaut que pour le rectangle qui l'a demandée : si la lecture a déplacé son rectangle, elle est à refaire
    assert masques.meme_boite(lues[-1]["boite"], [30, 30, 90, 80]) and not masques.meme_boite(lues[-1]["boite"], [30, 30, 110, 80])
    assert not masques.meme_boite(None, [30, 30, 90, 80])
