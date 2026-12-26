"""Une rosace dont le modèle n'est dans aucune liste (26/12/2026) : son relief se prend sur les photos. Ici, une rosace inventée, photographiée par calcul."""
import json
import math

import numpy as np
import pytest

from moteur import forme_portes as fp
from moteur import moulures as mo
from moteur import place_rosace as pr
from moteur import relief_photo as rp
from moteur.logement import Rosace

HSP, RAYON, FOIS = 2.6, 0.25, 9
CAMERAS = [(-1.5, -1.3, 1.35), (1.7, -1.0, 1.3)]


def hauteur(x, y):
    """La rosace inventée : une baguette au bord, une couronne de neuf feuilles, une gorge, un anneau ; m sous le plafond."""
    r, a = np.hypot(x, y) / RAYON, np.arctan2(y, x)
    bosse = lambda c, l: np.exp(-((r - c) / l) ** 2)  # noqa: E731
    feuille = bosse(0.72, 0.13) * (0.55 + 0.45 * np.cos(FOIS * a)) + 0.35 * bosse(0.62, 0.06) * np.cos(2 * FOIS * a)
    return np.where(r < 1, 0.006 * np.clip((1 - r) / 0.05, 0, 1) + 0.012 * bosse(0.93, 0.035) + 0.016 * np.clip(feuille, 0, None) + 0.020 * np.clip((0.5 - r) / 0.12, 0, 1), 0.0)


def photographier(place, jour, f=620.0, graine=0) -> rp.Photo:
    """La photo de cette rosace : chaque pixel suit son rayon jusqu'au plâtre ; éclairée surtout d'un côté."""
    vise = np.array([0.1, -0.05, HSP - 0.02]) - np.array(place)
    appareil = [*place, math.degrees(math.atan2(vise[1], vise[0])) + 3, math.degrees(math.asin(vise[2] / np.linalg.norm(vise))) - 6, f, 600.0, 400.0]
    a = np.linspace(0, 2 * np.pi, 60)
    u, v = rp.Photo(np.zeros((2, 2)), (0, 0), appareil).projeter(1.4 * RAYON * np.cos(a), 1.4 * RAYON * np.sin(a), np.full(60, HSP))
    coin = (int(u.min()), int(v.min()))
    p = rp.Photo(np.zeros((int(v.max()) - coin[1] + 1, int(u.max()) - coin[0] + 1), np.float32), coin, appareil)
    x0, y0 = p.au_plafond(HSP)
    x, y = x0.copy(), y0.copy()
    for _ in range(12):
        part = hauteur(x, y) / (HSP - place[2])
        x, y = x0 + (place[0] - x0) * part, y0 + (place[1] - y0) * part
    e = 5e-4
    n = np.stack([(hauteur(x + e, y) - hauteur(x - e, y)) / (2 * e), (hauteur(x, y + e) - hauteur(x, y - e)) / (2 * e), np.ones_like(x)], -1)
    n[..., :2] *= -1
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    jour = np.array(jour) / np.linalg.norm(jour)
    p.gris = (180 * (0.45 + 0.55 * np.clip(n @ jour, 0, None) / jour[2]) + np.random.default_rng(graine).normal(0, 0.8, x.shape)).astype(np.float32)
    ici = np.hypot(*(q - c for q, c in zip(np.meshgrid(np.arange(p.gris.shape[1]), np.arange(p.gris.shape[0])), p.projeter(0.0, 0.0, HSP - 0.02)))) < 9  # (la lampe)
    p.gris[ici], p.cache = 20.0, ici
    return p


@pytest.fixture(scope="module")
def photos():
    return [photographier(CAMERAS[0], (0.9, 0.3, 0.6), graine=1), photographier(CAMERAS[1], (0.8, 0.5, 0.6), graine=2)]


def ailleurs(photo: rp.Photo, de) -> rp.Photo:
    """La même, son appareil mal placé : comme le calage d'une vraie photo."""
    return rp.Photo(photo.gris, photo.coin, [q + d for q, d in zip(photo.appareil, (*de, 0, 0, 0))], photo.roulis, photo.cache)


def ressemblance(relief: rp.Relief) -> float:
    c = relief.carte
    ici = (c.r > 0.35 * RAYON) & (c.r < 0.97 * RAYON)
    a, b = (q[ici] - q[ici].mean(1, keepdims=True) for q in (relief.hauteurs, hauteur(c.x, c.y)))
    return float((a * b).sum() / math.sqrt((a * a).sum() * (b * b).sum()))


def test_une_photo_tournee_autour_de_la_rosace(photos):
    p = photos[0].tourner((0.0, 0.0), HSP, (3.0, -2.0, 0, 0, 0, 0))
    avant, apres = (np.array(q.projeter(0.0, 0.0, HSP)) for q in (photos[0], p))
    assert np.allclose(apres - avant, (3.0, -2.0), atol=1e-6)
    p = photos[0].tourner((0.0, 0.0), HSP, (0, 0, 0, 4.0, 0, 10.0))
    el = [math.degrees(math.atan2(HSP - q.appareil[2], math.hypot(*q.appareil[:2]))) for q in (photos[0], p)]
    assert abs(abs(el[1] - el[0]) - 4.0) < 1e-6 and np.allclose(p.projeter(0.0, 0.0, HSP), avant, atol=1e-6)


def test_la_place_et_le_nombre_se_trouvent_seuls(photos):
    croit = [ailleurs(photos[0], (0.06, -0.04, 0.02, 0.5, 0.4)), ailleurs(photos[1], (-0.05, 0.05, -0.02, -0.4, 0.5))]
    place = pr.placer(croit, HSP)
    assert place.nombre == FOIS and place.creux < 0.3
    for p, vraie in zip(place.photos, photos):
        ici, la = (np.array(q.projeter(0.0, 0.0, HSP)) for q in (p, vraie))
        assert np.hypot(*(ici - la)) < 2.5


def test_un_dessin_qui_ne_se_repete_pas_se_reconnait():
    k = np.arange(193)
    fond = 1 / (1 + k)
    pointes = fond * np.where((k % 12 <= 1) | (k % 12 >= 11), 1.0, 0.02)
    assert pr._creux(pointes, 12) < 0.1 < 0.8 < pr._creux(fond, 12)
    assert abs(math.log(pr._allure(fond)[13] * 21)) < 0.1  # (20 fois par tour) l'allure d'un spectre sans pointes est ce spectre


def test_un_dessin_a_un_axe_ou_n_en_a_pas():
    c = rp.Carte(RAYON, lambda r: 8, 0.012)
    feuille = lambda a: 0.01 * np.exp(-((c.r[:, None] - 0.18) / 0.03) ** 2) * (np.cos(8 * a) + 0.5 * np.cos(16 * a))  # noqa: E731
    accord, angle = c.axe(feuille(c.a - math.radians(10)))
    assert accord > 0.99 and abs((angle - 10 + 11.25) % 22.5 - 11.25) < 0.6
    assert c.axe(feuille(c.a + 12 * c.r[:, None]))[0] < 0.7  # des feuilles qui tournent en s'éloignant du centre
    m = rp.Carte(RAYON, lambda r: 8, 0.012, miroir=True)
    w = m.pleine(m.depuis(0.02 + feuille(m.a - math.radians(4))))
    assert np.allclose(w, np.roll(w[:, ::-1], 1, 1), atol=1e-9)


def test_le_relief_se_prend_sur_la_photo(photos):
    profil = lambda r: float(np.interp(r, np.linspace(0, RAYON, 60), [hauteur(q * np.cos(t := np.linspace(0, 6.28, 90)), q * np.sin(t)).mean() for q in np.linspace(0, RAYON, 60)]))  # noqa: E731
    relief = rp.relever(photos, RAYON, HSP, profil, FOIS, mailles=(0.012, 0.009), tours=(5, 3))
    assert ressemblance(relief) > 0.85
    assert relief.restes[-1] < 0.75 * relief.restes[0]
    dit = rp.ecrire(relief, 1.1)
    rosace = Rosace.model_validate({"sorte": "rosace", **dit, "statut": "estime", "source": "photo-01"})
    assert abs(rosace.diametre - 2.2 * RAYON) < 0.02 and 0.02 < rosace.epaisseur < 0.06 and rosace.releve.nombre == FOIS
    centre = [int(rosace.releve.lignes[2][k:k + 2], 16) for k in range(0, len(rosace.releve.lignes[2]), 2)]
    assert max(centre) - min(centre) <= 2  # sous la lampe, on ne voit rien : on n'invente pas de dessin


def test_la_rosace_finit_ou_sa_marche_tombe():
    r = np.arange(0.015, 0.3, 0.004)
    rampe = lambda bord, large: 0.010 / (1 + np.exp((r - bord) / large))  # noqa: E731
    assert abs(rp._bord(r, rampe(0.25, 0.003)) - 0.25) < 0.002  # une marche de 1 cm, telle que la carte la lisse
    assert abs(rp._bord(r, rampe(0.25, 0.003) + 0.020 * np.clip((0.236 - r) / 0.02, 0, 1)) - 0.25) < 0.002  # une plus haute la suit : c'est la plus au large qui compte
    assert rp._bord(r, 0.010 * np.clip((0.25 - r) / 0.2, 0, 1)) > 0.23  # une pente douce : jusqu'où le plafond est nu


def releve(n=20, fois=8):
    return [("".join(f"{int(120 + 100 * math.sin(2 * math.pi * k / 12) * (i > 6)):02x}" for k in range(12))) for i in range(n)], fois


def test_une_rosace_relevee_est_fermee_et_a_sa_taille():
    lignes, fois = releve()
    faces = mo.rosace_relevee(lignes, fois, 0.5, 0.04)
    piece = fp.piece("r", "salon", faces, ["platre"], 80.0)
    points = np.array(piece["sommets"])
    assert fp.aretes_ouvertes(piece["faces"]) == 0 and fp.volume(piece["sommets"], piece["faces"]) > 0
    assert abs(np.hypot(points[:, 0], points[:, 1]).max() - 0.25) < 1e-4 and points[:, 2].min() == 0 and 0.03 < points[:, 2].max() <= 0.04
    assert mo.facettes(faces) < 80000
    # le même dessin, huit fois : un huitième de tour ne change rien
    a = 2 * math.pi / fois
    tournes = {(round(x * math.cos(a) - y * math.sin(a), 3), round(x * math.sin(a) + y * math.cos(a), 3), round(z, 3)) for x, y, z in points}
    assert len(tournes - {tuple(np.round(p, 3) + 0.0) for p in points}) < 0.03 * len(points)


def test_une_rosace_relevee_s_ajoute_sous_chaque_luminaire(tmp_path):
    from outils.lecture_photos import relief_rosace

    lignes, fois = releve()
    m = {"sorte": "rosace", "diametre": 0.5, "epaisseur": 0.03, "releve": {"lignes": lignes, "nombre": fois, "tourne": 12.5}, "statut": "estime", "source": "photo-01"}
    logement, releves, moulures = tmp_path / "logement.json", tmp_path / "releves.json", tmp_path / "moulures.json"
    logement.write_text(json.dumps({"meubles": [{"piece": "salon", "categorie": "lustre", "position": [1.0, 2.0]}, {"piece": "salon", "categorie": "lustre", "position": [4.0, 2.0]},
                                                {"piece": "salon", "categorie": "canape", "position": [3.0, 1.0]}]}), encoding="utf-8")
    releves.write_text(json.dumps({"rosaces": [{"piece": "salon", "luminaires": [1, 2], "moulure": m}]}), encoding="utf-8")
    moulures.write_text(json.dumps({"format": "x", "pieces": {"salon": {"moulures": [{"sorte": "corniche"}, {"sorte": "rosace", "centre": [1.1, 2.0]}]}}}), encoding="utf-8")
    for _ in range(2):  # deux fois : la seconde remplace la première
        assert relief_rosace.ajouter(logement, releves, moulures) == 2
    dites = json.loads(moulures.read_text(encoding="utf-8"))["pieces"]["salon"]["moulures"]
    assert [d.get("centre") for d in dites] == [None, [1.0, 2.0], [4.0, 2.0]] and all(Rosace.model_validate(d).releve.tourne == 12.5 for d in dites[1:])


def test_une_rosace_dit_une_seule_forme():
    lignes, fois = releve()
    commun = {"sorte": "rosace", "diametre": 0.5, "statut": "estime", "source": "photo-01"}
    assert Rosace.model_validate({**commun, "releve": {"lignes": lignes, "nombre": fois}}).releve.nombre == 8
    for faux in ({}, {"famille": "feuillage", "releve": {"lignes": lignes}}, {"releve": {"lignes": ["0g", "00", "00", "00"]}}, {"releve": {"lignes": ["000", "000", "000", "000"]}}):
        with pytest.raises(ValueError):
            Rosace.model_validate({**commun, **faux})
