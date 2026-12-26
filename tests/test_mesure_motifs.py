"""LE MOTIF QUI SE RÉPÈTE (moteur/mesure_motifs.py, 26/12/2026) : trouvé, compté et relevé sous le grain d'une photo."""
import cv2
import numpy as np
import pytest

from moteur import mesure_motifs as mm
from moteur import moulures as mo

LARGE, DEBOUT, DESSUS = 240.0, 576.0, 0.30  # la bande d'une photo à 8 mm par pixel, redressée et agrandie deux fois
VAGUE = ["0000000000000000", "0000013899100000", "0000389967910000", "0003899100590000", "0038991000000000", "3899999999999994", "9999999999999999"]


def _bande(motif, pas, haut, bas, force=30.0, grain=12.0, long=3.0, serre=0.0, graine=1):
    """La bande d'un angle déplié (30 cm de plafond, 36 cm de mur) où un motif se répète entre ces deux hauteurs : la clarté suit son
    relief, floutée et granulée comme une photo à 8 mm par pixel ; la lumière baisse d'un bout à l'autre ; un montant de porte et un crochet."""
    hasard = np.random.default_rng(graine)
    h, w = int(0.66 * DEBOUT), int(long * LARGE)
    s, t = np.arange(w) / LARGE, DESSUS - (np.arange(h) + 0.5) / DEBOUT
    clair = np.full((h, w), 170.0) - 25 * s[None, :] / long
    clair[t < -0.02] -= 12
    clair[np.abs(t + 0.10) < 0.004] -= 40  # une arête, tout du long
    if motif:
        hauteur_de = mo._motif(motif)[0]
        q = s + serre * (s - s.mean()) ** 2 / long
        for i in np.nonzero((t < haut) & (t > bas))[0]:
            y = (t[i] - bas) / (haut - bas)
            clair[i] += force * np.array([hauteur_de(float(x), y) for x in (q / pas) % 1.0])
    clair[:, int(0.4 * w):int(0.4 * w) + 6] -= 70
    clair[int(0.5 * h):int(0.54 * h), int(0.7 * w):int(0.7 * w) + 12] += 80
    petit = cv2.resize(clair.astype(np.float32), (w // 2, int(h * 125 / DEBOUT)), interpolation=cv2.INTER_AREA)
    petit += hasard.normal(0, grain, petit.shape)
    return np.clip(cv2.resize(petit, (w, h), interpolation=cv2.INTER_CUBIC), 0, 255).astype(np.uint8)


def _trouves(bande):
    return mm.motifs(bande, LARGE, DEBOUT, DESSUS)


def test_des_oves_perdues_dans_le_grain_sont_trouvees_et_comptees():
    motifs = _trouves(_bande("oves", 0.0557, -0.05, -0.10))
    assert len(motifs) == 1
    m = motifs[0]
    assert m.pas == pytest.approx(0.0557, rel=0.004) and m.fois == pytest.approx(3.0 / 0.0557, rel=0.02)
    assert (m.haut, m.bas) == pytest.approx((-0.05, -0.10), abs=0.012)
    lignes = np.array([[int(c) for c in ligne] for ligne in mm.dessin(m)])
    assert lignes[len(lignes) // 2, 6:10].min() >= 7 and lignes[len(lignes) // 2, [0, -1]].max() <= 6  # l'œuf au milieu, son creux de chaque côté


def test_deux_motifs_l_un_sur_l_autre_et_un_appareil_mal_place():
    """Denticules sous une frise, la bande un peu plus serrée à un bout qu'à l'autre."""
    a, b = _bande("oves", 0.06, -0.05, -0.10, serre=0.008), _bande("denticules", 0.032, -0.12, -0.15, serre=0.008)
    melange = np.where((np.arange(a.shape[0]) < 0.41 * DEBOUT)[:, None], a, b)
    assert [round(m.pas, 3) for m in _trouves(melange)] == [0.06, 0.032]


def test_un_dessin_inconnu_est_releve_de_gauche_a_droite():
    m, = _trouves(_bande(VAGUE, 0.09, -0.04, -0.10, force=40))
    releve = np.array([[int(c) for c in ligne] for ligne in mm.dessin(m)], float)
    vrai = cv2.resize(np.array([[float(c) for c in ligne] for ligne in VAGUE], np.float32), releve.shape[::-1], interpolation=cv2.INTER_AREA)
    vrai = vrai - vrai.mean(1, keepdims=True)  # (ce qui est pareil tout du long, une bande pleine, ne se distingue pas de la moulure)
    releve -= releve.mean(1, keepdims=True)
    ressemble = lambda a: max(np.corrcoef(np.roll(a, k, 1).ravel(), releve.ravel())[0, 1] for k in range(16))  # noqa: E731
    assert ressemble(vrai) > 0.8 and ressemble(vrai) > ressemble(vrai[:, ::-1]) + 0.2


def test_rien_ne_se_repete_rien_n_est_trouve():
    for graine in range(4):
        assert _trouves(_bande(None, 0.05, 0, 0, graine=graine)) == []
    assert _trouves(np.full((380, 12), 128, np.uint8)) == []  # une bande trop courte


def test_un_motif_vu_sur_deux_photos_n_est_dit_qu_une_fois():
    (a,), (b,) = (_trouves(_bande("oves", 0.0557 * k, -0.05 - d, -0.10 - d, graine=g)) for k, d, g in ((1, 0, 1), (1.02, 0.03, 2)))
    m, = mm.reunir({"photo-01": [a], "photo-02": [b]})
    assert sorted(m.vus) == ["photo-01", "photo-02"] and m.pas == pytest.approx(0.0557 * 1.01, rel=0.005)
