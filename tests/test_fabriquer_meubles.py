"""L'essai « fabriquer d'après la photo » : le choix des vues nettes (outils/habillage/fabriquer_meubles.py, 1/12/2026)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "habillage"))
import fabriquer_meubles as fm  # noqa: E402


def _decoupe(boite, forme=(800, 1200), morceaux=1):
    m = np.zeros(forme, bool)
    x0, y0, x1, y1 = boite
    if morceaux == 1:
        m[y0 + 5:y1 - 5, x0 + 5:x1 - 5] = True
    else:  # le meuble vu à travers des barreaux : des bandes séparées
        for k, x in enumerate(range(x0 + 5, x1 - 5, 40)):
            m[y0 + 5:y1 - 5, x:x + 25] = True
    return {"masque": m, "note": 0.95}


def test_une_vue_entiere_et_degagee_est_nette():
    vue = {"photo": "photo-01", "numero": 3, "boite": [400, 200, 700, 600]}
    assert fm.vue_nette(vue, _decoupe(vue["boite"]), (800, 1200)) is not None


def test_coupee_par_le_bord_eclatee_ou_cachee_elle_ne_l_est_pas():
    bord = {"photo": "photo-01", "numero": 3, "boite": [400, 200, 700, 600]}
    d = _decoupe(bord["boite"])
    d["masque"][300:500, 0:20] = True  # un morceau qui touche le bord gauche
    assert fm.vue_nette(bord, d, (800, 1200)) is None
    assert fm.vue_nette(bord, _decoupe(bord["boite"], morceaux=3), (800, 1200)) is None
    devant = [[380, 350, 720, 650]]  # une chaise plus près de l'appareil (son bas est plus bas) couvre la moitié
    assert fm.cache_devant(bord, devant) > fm.CACHE_MAX
    assert fm.vue_nette(bord, _decoupe(bord["boite"]), (800, 1200), devant) is None
    derriere = [[380, 100, 720, 400]]  # un objet plus loin (son bas est plus haut) ne cache rien
    assert fm.cache_devant(bord, derriere) == 0.0


def test_l_image_detouree_est_carree_et_transparente_autour():
    bgr = np.full((800, 1200, 3), 120, np.uint8)
    d = _decoupe([400, 200, 700, 600])
    image = fm.detoure(bgr, d["masque"])
    assert image.shape == (fm.COTE_IMAGE, fm.COTE_IMAGE, 4)
    assert image[0, 0, 3] == 0 and image[fm.COTE_IMAGE // 2, fm.COTE_IMAGE // 2, 3] == 255
