"""MESURER UNE MOULURE EN TRAVERS DES PHOTOS (moteur/mesure_moulures.py, 26/12/2026)."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import mesure_moulures as mm
from moteur import moulures_photos as mp
from moteur.moulures import profil_brut
from test_moulures_photos import APPAREIL, _lecture, _logement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "lecture_photos"))
import preparer_moulures as pm  # noqa: E402

# la corniche d'un séjour haussmannien : deux filets, une gorge, un large bandeau, un filet sous le plafond
VRAI = [("droit", 0, 0.006), ("droit", 0.018, 0), ("droit", 0, 0.006), ("droit", 0.018, 0), ("droit", 0, 0.005), ("creux", 0.048, 0.035), ("droit", 0, 0.020),
        ("droit", 0.042, 0), ("droit", 0, 0.004), ("droit", 0.013, 0)]
# ce que l'œil en avait dit : la bonne suite, des tailles fausses (le bandeau deux fois trop mince)
A_L_OEIL = [("droit", 0, 4), ("droit", 12, 0), ("droit", 0, 4), ("droit", 12, 0), ("droit", 0, 4), ("creux", 60, 50), ("droit", 0, 8), ("droit", 22, 0), ("droit", 0, 4),
            ("droit", 8, 0)]
LUMIERE = np.array([20.0, 60.0, 150.0, 90.0, 40.0, 45.0, 0.0, -25.0])  # d'où elle vient, tranche par tranche ; le plafond plus gris


def _courbe(traits, distance: float, hauteur: float, biais: float, graine: int) -> mm.Courbe:
    p, voit = mm.tranches(profil_brut(traits), (0.6, 0.6))
    regard = np.arctan2(hauteur + p[:, 1], distance - p[:, 0])
    vu = np.r_[True, regard[1:] > np.maximum.accumulate(regard)[:-1] + 1e-9]
    c = mm.Courbe(np.arange(-0.45, 0.45, 0.001), np.zeros(900), distance, hauteur, nom=f"photo {graine}")
    net = np.interp(c.regard(c.t) - np.radians(biais), regard[vu], (voit @ LUMIERE)[vu]) + 8 * c.t  # (le mur s'éclaire doucement vers le haut)
    noyau = np.exp(-0.5 * (np.arange(-8, 9) / 2.4) ** 2)
    c.clarte = np.convolve(np.pad(net, 8, mode="edge"), noyau / noyau.sum(), "valid") + np.random.default_rng(graine).normal(0, 0.4, 900)
    return c


def test_ce_que_voit_chaque_point_d_une_corniche():
    p, voit = mm.tranches(profil_brut(VRAI))
    assert voit[:, :6].sum(1) == pytest.approx(1.0) and voit.min() >= 0
    dessous, bandeau = np.abs(p[:, 1] + 0.055) < 1e-9, (np.abs(p[:, 1] + 0.035) < 0.01) & (p[:, 0] > 0.07)
    assert voit[dessous, 3].max() < 0.1 < 0.2 < voit[bandeau, 3].min()  # couché sous le bandeau, on ne voit pas la pièce : c'est l'ombre franche


def test_les_tailles_se_retrouvent_malgre_une_lecture_fausse_et_un_appareil_mal_pose():
    courbes = [_courbe(VRAI, 2.2, 1.2, 1.6, 0), _courbe(VRAI, 3.4, 1.1, -2.0, 1)]
    m = mm.mesurer(A_L_OEIL, 0.13, 0.10, courbes, tours=40)
    assert m.note > 0.93 > m.depart and [t[0] for t in m.traits] == [t[0] for t in VRAI]
    assert m.hauteur == pytest.approx(0.139, abs=0.008) and m.avancee == pytest.approx(0.076, abs=0.018)
    assert m.traits[7][1] == pytest.approx(0.042, abs=0.005) and [m.traits[i][1] for i in (1, 3)] == pytest.approx([0.018, 0.018], abs=0.005)
    assert [b for _, _, b in m.par_courbe] == pytest.approx([1.6, -2.0], abs=0.5)


def test_une_forme_lue_dans_un_angle_retrouve_sa_taille_le_long_des_murs():
    """(26/12/2026) Le coffre de cheminée d'app-004 sort plus que sur le plan : l'angle montrait la bonne forme, un quart trop grande."""
    courbes = [_courbe(VRAI, 2.2, 1.2, 1.6, 0), _courbe(VRAI, 3.4, 1.1, -2.0, 1)]
    for k in (0.78, 1.25):
        lue = [(f, k * a, k * b) for f, a, b in VRAI]
        m = mm.mesurer_la_taille(lue, k * 0.139, k * 0.076, courbes)
        assert m.hauteur == pytest.approx(0.139, abs=0.005) and m.avancee == pytest.approx(0.076, abs=0.003) and m.note > 0.93 > m.depart
        assert [t[1] / m.hauteur for t in m.traits] == pytest.approx([t[1] / 0.139 for t in VRAI], abs=1e-6)  # ses proportions ne bougent pas


def _photo(cotes: list[pm.Cote], cam, courbe: mm.Courbe) -> np.ndarray:
    """Une photo de ces murs : chaque pixel prend la clarté de l'endroit qu'il voit, celle du profil calculé vu de cette distance."""
    v = pm.Vue("x", np.zeros((804, 1206, 3), np.uint8), cam)
    x, y = np.meshgrid(np.arange(1206), np.arange(804))
    f, u0, v0 = cam[5:8]
    sens = v.vue + ((x - u0) / f)[..., None] * v.droite - ((y - v0) / f)[..., None] * v.haut
    image, pres = np.full((804, 1206), 120.0), np.full((804, 1206), np.inf)
    for c in cotes:
        vers = sens[..., :2] @ c.g
        loin = np.where(vers < -1e-6, -((v.ici[:2] - c.a) @ c.g) / np.minimum(vers, -1e-6), np.inf)
        ici = loin < pres
        pres = np.where(ici, loin, pres)
        z = v.ici[2] + np.where(np.isfinite(loin), loin, 0) * sens[..., 2]
        au_plafond = (c.hsp - v.ici[2]) / np.maximum(sens[..., 2], 1e-6)
        t = np.where(z <= c.hsp, z - c.hsp, (v.ici[:2] - c.a) @ c.g + au_plafond * vers)
        d = float((v.ici[:2] - c.a) @ c.g)
        modele = _courbe(VRAI, d, c.hsp - v.ici[2], 0.0, 2)
        image = np.where(ici, np.interp(t, modele.t, modele.clarte), image)
    return cv2.merge([np.clip(image, 0, 255).astype(np.uint8)] * 3)


def test_la_commande_mesure_les_corniches_lues(tmp_path):
    """De la photo à la lecture corrigée : l'appareil est dit 1° trop bas et 0,7° de côté, ses lignes penchent, la lecture est fausse."""
    logement = _logement()
    cotes = pm.cotes_des_pieces(logement)["sejour"]
    vrai = {**APPAREIL, "tangage": 20.0, "f": 1300.0}
    cv2.imwrite(str(tmp_path / "photo-01.png"), _photo(cotes, pm.camera_depuis_dict(vrai), None))
    fiche = {"photos": str(tmp_path), "cameras": {"photo-01": {"largeur": 1206, "hauteur": 804, "piece": "sejour", "camera": {**vrai, "tangage": 19.0, "cap": 35.7}}}}
    profil = {"traits": [{"forme": f, "long": a, "avance": b} for f, a, b in A_L_OEIL], "hauteur": 0.13, "avancee": 0.10}
    for nom, contenu in (("logement", logement), ("cameras", fiche), ("moulures", _lecture(corniche={"choix": "moulure", "profil": profil}))):
        (tmp_path / f"{nom}.json").write_text(json.dumps(contenu), encoding="utf-8")
    assert pm.mesurer(*(tmp_path / f"{n}.json" for n in ("logement", "cameras", "moulures")), tmp_path / "mesure", processus=1) == 0
    lue = json.loads((tmp_path / "mesure" / "moulures-mesurees.json").read_text(encoding="utf-8"))
    assert mp.controler(lue, logement) == []
    q = lue["pieces"]["sejour"]["corniche"]["profil"]
    assert q["traits"][7]["long"] == pytest.approx(42, abs=8) and q["hauteur"] == pytest.approx(0.139, abs=0.02)
    assert len(list((tmp_path / "mesure").glob("mesure-1-corniche-sejour.*"))) == 2
    # la forme lue dans un angle, un quart trop grande : seule la taille change
    lue["pieces"]["sejour"]["corniche"] = {"choix": "moulure", "coupe": ["sejour-haut-angle-1.jpg"], "profil": {
        "traits": [{"forme": f, "long": 1250 * a, "avance": 1250 * b} for f, a, b in VRAI], "hauteur": 1.25 * 0.139, "avancee": 1.25 * 0.076}}
    (tmp_path / "moulures.json").write_text(json.dumps(lue), encoding="utf-8")
    assert pm.mesurer(*(tmp_path / f"{n}.json" for n in ("logement", "cameras", "moulures")), tmp_path / "mesure", processus=1) == 0
    q = json.loads((tmp_path / "mesure" / "moulures-mesurees.json").read_text(encoding="utf-8"))["pieces"]["sejour"]["corniche"]["profil"]
    assert q["hauteur"] == pytest.approx(0.139, abs=0.009) and q["traits"][7]["long"] / q["traits"][5]["long"] == pytest.approx(42 / 48, abs=0.01)
