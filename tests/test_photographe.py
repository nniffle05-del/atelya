"""Le « photographe » d'Unreal (moteur/photographe.py) : même règle que Blender, pellicule qui imite AgX, mesure des murs sur
les images du film (courbe des tons à l'envers), exposition suivante avec la pente apprise."""
import ast
import math
import re
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import photographe as ph

RACINE = Path(__file__).resolve().parents[1]


def test_memes_chiffres_que_blender():
    texte = (RACINE / "moteur" / "blender" / "rendre.py").read_text(encoding="utf-8")
    assert float(re.search(r"^FORCE_BALANCE = ([\d.]+)", texte, re.M).group(1)) == ph.FORCE_BALANCE
    # la clarté des murs n'est plus commune (7/12/2026) : Blender sans éclairage posé vise celle de son jour voilé, plus claire
    from moteur.eclairages import AMBIANCES
    assert float(re.search(r"^CLARTE_MURS = ([\d.]+)", texte, re.M).group(1)) == {a["id"]: a for a in AMBIANCES}["jour_voile"]["clarte_murs"]
    assert "EXPOSITION_MIN, EXPOSITION_MAX = -12.0, 9.0" in texte  # Blender : 9 depuis le 7/12/2026 (pièces meublées sombres)
    assert (ph.EXPOSITION_MIN, ph.EXPOSITION_MAX) == (-12.0, 6.0)  # Unreal : inchangé
    from moteur import calibrage_sols
    assert calibrage_sols.EXPOSITION_AU_BOUT == 8.99  # … et le réglage des sols écarte l'image restée au plafond
    assert "np.percentile(clartes, [20, 90])" in texte  # les murs « ordinaires »


def test_meme_pellicule_dans_unreal():
    texte = (RACINE / "moteur" / "unreal" / "preparer_cinematique.py").read_text(encoding="utf-8")
    ligne = next(l for l in texte.splitlines() if l.startswith("PELLICULE = "))
    assert ast.literal_eval(ligne.split("=", 1)[1].strip()) == ph.PELLICULE
    ligne = next(l for l in texte.splitlines() if l.startswith("PELLICULE_COULEURS = "))
    assert ast.literal_eval(ligne.split("=", 1)[1].strip()) == ph.PELLICULE_COULEURS
    assert '"render_warm_up_frames", True' in texte  # préchauffe calculée : plus de 1re image sombre


def test_reglage_exposition_et_balance():
    gris = np.full((100, 3), 0.1)
    expo, blanc = ph.reglage(gris, clarte=0.55, force_balance=0.7)
    assert expo == pytest.approx(math.log2(5.5))
    assert blanc == pytest.approx((1.0, 1.0, 1.0))
    roses = np.tile([0.12, 0.1, 0.09], (100, 1))  # murs rosis par un parquet orangé
    expo, blanc = ph.reglage(roses, clarte=0.55, force_balance=1.0)
    corrige = np.array([0.12, 0.1, 0.09]) * np.array(ph.gain_unreal(blanc))
    assert corrige[0] == pytest.approx(corrige[1]) == pytest.approx(corrige[2])  # balance complète : murs neutres
    assert float(np.array(blanc) @ ph.POIDS) == pytest.approx(1.0)  # la balance ne change pas la clarté
    assert ph.reglage(np.zeros((5, 3))) is None  # trop peu de murs : pas de réglage


def test_l_ancienne_pellicule_imite_agx_et_la_nouvelle_est_plus_contrastee():
    """Jusqu'au 18/11/2026 la pellicule du film imitait AgX (gardée : PELLICULE_AGX). Depuis, elle est réglée sur les photos
    des clients : des clairs moins écrasés, des murs du jour voilé plus blancs."""
    for x, agx in ph.AGX_MESURES.items():
        assert abs(float(ph.courbe_unreal(x, **ph.PELLICULE_AGX)) * 255 - agx) < 3.0, x
    # mêmes sombres et même gris moyen, mais des clairs moins écrasés : du gris moyen au blanc, plus d'écart à l'écran
    contraste = lambda pellicule: float(ph.courbe_unreal(1.0, **pellicule)) - float(ph.courbe_unreal(0.18, **pellicule))
    assert contraste(ph.PELLICULE) > 1.15 * contraste(ph.PELLICULE_AGX)
    assert abs(float(ph.courbe_unreal(0.18, **ph.PELLICULE)) - float(ph.courbe_unreal(0.18, **ph.PELLICULE_AGX))) < 0.02
    murs_avant = 255 * float(ph.courbe_unreal(0.55, **ph.PELLICULE_AGX))
    murs = 255 * float(ph.courbe_unreal(ph.CLARTE_UNREAL["jour_voile"], **ph.PELLICULE))
    assert murs_avant == pytest.approx(172, abs=3) and murs == pytest.approx(191, abs=3)
    # les éclairages non jugés contre des photos gardent des murs affichés au même niveau qu'avant
    for ident, ancienne in (("jour_soleil", 1.0), ("fin_de_journee", 1.30), ("soiree", 0.45), ("nuit", 0.35)):
        avant = 255 * float(ph.courbe_unreal(ancienne, **ph.PELLICULE_AGX))
        assert 255 * float(ph.courbe_unreal(ph.CLARTE_UNREAL[ident], **ph.PELLICULE)) == pytest.approx(avant, abs=1.5), ident
    ecarts_usine = [abs(float(ph.courbe_unreal(x, **ph.PELLICULE_USINE)) * 255 - agx) for x, agx in ph.AGX_MESURES.items()]
    assert max(ecarts_usine) > 15  # la courbe d'usine écrase les sombres (sol trop foncé du comparatif)
    assert float(ph.courbe_unreal(0.18, **ph.PELLICULE_USINE)) * 255 == pytest.approx(117.6, abs=0.5)  # formule d'Unreal


def test_pellicule_a_l_envers():
    for x in (0.01, 0.1, 0.47, 2.0):
        assert ph.lineaire_affiche(ph.courbe_unreal(x, **ph.PELLICULE)) == pytest.approx(x, rel=0.02)


def _png(chemin: Path, image: np.ndarray):
    cv2.imencode(".png", image[..., ::-1].astype(np.uint8))[1].tofile(str(chemin))


def test_mesurer_sur_les_images_du_film(tmp_path):
    """Murs (moitié gauche) rosés, affichés par la pellicule ; masque plus petit (comme l'essai), mis à la taille de l'image."""
    murs = np.array([0.26, 0.23, 0.21])
    affiche = [float(ph.courbe_unreal(v, **ph.PELLICULE)) * 255 for v in murs]
    images, masques = [], []
    for k in range(3):
        film = np.full((40, 60, 3), 30.0)
        film[:, :30] = affiche
        masque = np.zeros((10, 15, 3))
        masque[:, :7] = 255
        _png(tmp_path / f"image-{k:04d}.png", np.round(film))
        _png(tmp_path / f"masque.{k:04d}.png", masque)
        images.append(tmp_path / f"image-{k:04d}.png")
        masques.append(tmp_path / f"masque.{k:04d}.png")
    m = ph.mesurer(images, masques, clarte=0.47, force_balance=1.0)
    assert m["correction"] == pytest.approx(math.log2(0.47 / float(murs @ ph.POIDS)), abs=0.05)
    assert m["gain"][0] < 1 < m["gain"][2]  # moins de rouge, plus de bleu
    assert all(i["murs_pixels"] > 0 for i in m["images"])
    # rendu avec un gain déjà appliqué (rouge × 2) : la mesure le retire, les murs « avant balance » sont deux fois moins rouges
    deux = ph.mesurer(images, masques, 0.47, 1.0, gain=(2.0, 1.0, 1.0))
    assert deux["gain"][0] > m["gain"][0]
    with pytest.raises(ValueError):
        ph.mesurer([], [], 0.47, 0.7)  # aucun mur vu : arrêt net, pas d'exposition inventée


def test_prochaine_exposition():
    assert ph.prochaine_exposition([(-6.7, -1.5)]) == pytest.approx(-8.2)  # un essai : 1 cran pour 1 cran
    # au soleil (11/11/2026) : -1,52 cran d'exposition n'avait rattrapé que 0,83 cran de clarté → pente 0,55
    b = ph.prochaine_exposition([(-6.69, -1.52), (-8.21, -0.69)])
    assert b == pytest.approx(-8.21 - 0.69 / (0.83 / 1.52), abs=0.01)
    assert ph.prochaine_exposition([(-7.0, -1.0), (-8.0, -1.0)]) == pytest.approx(-8.0 - 1.0 / 0.3)  # pente bornée


def test_couleurs_de_la_pellicule():
    """Le modèle des couleurs d'Unreal retombe sur la courbe des gris, et les ANCIENS réglages de couleur (jusqu'au 18/11/2026)
    rapprochaient du nuancier AgX ; ceux d'aujourd'hui sont réglés sur les photos des clients."""
    import json

    from moteur import pellicule_unreal as pu
    gris = np.array([0.01, 0.1, 0.18, 0.55, 2.0])
    sur_gris = pu.affiche(np.stack([gris] * 3, 1), ph.PELLICULE)[:, 1]
    assert sur_gris == pytest.approx(ph.courbe_unreal(gris, **ph.PELLICULE), abs=1e-3)
    d = json.loads((RACINE / "tests" / "donnees" / "nuancier_agx_blender52.json").read_text(encoding="utf-8"))
    L, A = np.array(d["lineaire"]), np.array(d["affiche"])

    def ecart(**c):
        return float(np.sqrt(((pu.affiche(L, ph.PELLICULE_AGX, **c) - A) ** 2).mean()) * 255)
    c = ph.PELLICULE_COULEURS_AGX
    assert ecart(saturation=c["saturation"], expand_gamut=c["expand_gamut"], blue_correction=c["blue_correction"]) < 6.0
    assert ecart() > 8.0  # réglages d'usine d'Unreal
    texte = (RACINE / "moteur" / "unreal" / "preparer_cinematique.py").read_text(encoding="utf-8")
    ligne = next(l for l in texte.splitlines() if l.startswith("PELLICULE_COULEURS = "))
    assert ast.literal_eval(ligne.split("=", 1)[1].strip()) == ph.PELLICULE_COULEURS


def test_clarte_visee_comme_les_images_de_blender():
    assert ph.clarte_visee({"id": "jour_soleil", "clarte_murs": 0.55}) == 0.71  # éclat du film v3 retrouvé, masque des murs juste (12/11/2026)
    assert ph.clarte_visee({"id": "nuit", "clarte_murs": 0.35}) == 0.33
    assert ph.clarte_visee({"id": "autre", "clarte_murs": 0.4}) == 0.4
    texte = (RACINE / "moteur" / "unreal" / "preparer_cinematique.py").read_text(encoding="utf-8")
    assert "FORCE_CIEL_PHYSIQUE = 3.3" in texte  # lumière du ciel recalée sur la part du ciel de Blender


def test_exposition_bornee():
    """Une pièce sans lumière ne fait plus partir l'exposition dans l'absurde (entrée d'app-002 : +22 crans, 11/11/2026)."""
    b = ph.prochaine_exposition([(-8.0, 3.6), (-4.4, 2.5)])
    assert b <= ph.EXPOSITION_UNREAL_BORNES[1]
    assert ph.prochaine_exposition([(-15.5, -3.0)]) == ph.EXPOSITION_UNREAL_BORNES[0]
    texte = (RACINE / "moteur" / "unreal" / "preparer_cinematique.py").read_text(encoding="utf-8")
    assert 'reglage.get("lampes_pieces")' in texte  # plafonnier allumé dans une pièce sans fenêtre filmée de jour


def test_la_reprise_du_film_corrige_l_ecart_du_film_et_pas_trois_fois_trop():
    """Vu le 18/11/2026 sur app-004 : essais (-8,00 ; +2,70) puis (-5,30 ; +0,05), film à -5,435 mesuré à -0,17 cran. La
    reprise partait à -5,99 (pente « essai contre film » absurde, bornée à 0,3) et rendait des murs gris ; elle doit corriger
    de l'écart du film, à la pente des essais (ici ~1)."""
    essais = [(-8.0, 2.70), (-5.30, 0.05)]
    b = ph.exposition_de_reprise(essais, (-5.435, -0.17))
    assert b == pytest.approx(-5.435 - 0.17 / (2.65 / 2.70), abs=1e-6)
    assert ph.exposition_de_reprise(essais[:1], (-5.0, 0.3)) == pytest.approx(-4.7)  # un seul essai : 1 cran pour 1 cran
    assert ph.exposition_de_reprise(essais, (-3.1, 2.0)) == ph.EXPOSITION_UNREAL_BORNES[1]  # toujours borné
