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


VUES = {"photo-01": [0.4, 0.4, 1.4, 35.0, 22.0, 640.0, 603.0, 402.0], "photo-02": [3.6, 0.5, 1.5, 128.0, 20.0, 640.0, 603.0, 402.0]}


def _dossier(tmp_path, moulures, meubles=()) -> tuple:
    """Un logement d'une pièce (4 × 3 m, plafond à 2,50 m), ses deux photos et ce que l'œil y a lu : (outil, logement.json, cameras.json, moulures.json)."""
    import cv2
    from outils.lecture_photos import relief_rosace
    from test_habillage import _piece_simple

    noms = ("x", "y", "z", "cap", "tangage", "f", "u0", "v0")
    for n in VUES:
        cv2.imwrite(str(tmp_path / f"{n}.jpg"), np.full((804, 1206, 3), 200, np.uint8))
    ecrits = {"logement": {**_piece_simple().model_dump(by_alias=True, mode="json"), "meubles": list(meubles)},
              "cameras": {"photos": str(tmp_path), "cameras": {n: {"largeur": 1206, "hauteur": 804, "piece": "sejour", "camera": dict(zip(noms, c))} for n, c in VUES.items()}},
              "moulures": {"format": "moulures-photos/0.1", "pieces": {"sejour": {"moulures": moulures}}}}
    for nom, contenu in ecrits.items():
        (tmp_path / f"{nom}.json").write_text(json.dumps(contenu), encoding="utf-8")
    return relief_rosace, *(tmp_path / f"{n}.json" for n in ecrits)


def _vu(photo: str, x: float, y: float, **dit) -> dict:
    """Ce que l'œil dit d'une rosace de 50 cm dont le milieu est là au plafond."""
    p = rp.Photo(np.zeros((2, 2)), (0, 0), VUES[photo])
    return {"photo": photo, "centre": [round(float(q), 1) for q in p.projeter(x, y, 2.5)], "bord": [round(float(q), 1) for q in p.projeter(x + 0.25, y, 2.5)], **dit}


def test_l_oeil_dit_ou_sont_les_rosaces_et_le_plafond_dit_combien(tmp_path):
    """Deux rosaces au même dessin dans la pièce : la première photo les montre toutes les deux, la seconde une seule ; une vue attend qu'on dise ce qui la cache."""
    vues = [_vu("photo-01", 1.3, 1.5, cache=[]), _vu("photo-01", 3.1, 1.6), _vu("photo-02", 1.35, 1.45, cache=[[[0, 0], [9, 0], [9, 9]]])]
    outil, logement, cameras, moulures = _dossier(tmp_path, [{"sorte": "rosace", "a_relever": True, "vues": vues}])
    reste, = outil.a_lire(json.loads(moulures.read_text(encoding="utf-8")))
    assert (reste["photo"], reste["vue"]) == ("photo-01", 2)
    montree, = outil.montrer(logement, cameras, moulures, tmp_path / "a-lire")
    assert (tmp_path / "a-lire" / montree["image"]).is_file()
    trouvee, = outil.morceaux(logement, cameras, moulures, tmp_path / "morceaux")  # (celle dont on ne sait pas ce qui la cache attend)
    assert [(p["photo"], p["lieu"]) for p in sorted(trouvee["photos"], key=lambda p: p["photo"])] == [("photo-01", 1), ("photo-02", 1)]
    for p in trouvee["photos"]:
        vue = next(q for q in vues if q["photo"] == p["photo"])
        dit = rp.Photo(np.zeros((2, 2)), tuple(p["coin"]), p["appareil"]).projeter(0.0, 0.0, 2.5)
        assert np.allclose(np.array(dit) + p["coin"], vue["centre"], atol=1.0) and p["cache"] == vue["cache"]  # (sa place se compte depuis la rosace)
    assert outil.relever(tmp_path / "morceaux", tmp_path / "morceaux") == []  # (deux photos d'un plafond nu : on le dit, rien ne s'arrête)


def test_une_rosace_relevee_se_pose_la_ou_les_photos_la_montrent(tmp_path):
    lignes, fois = releve()
    m = {"sorte": "rosace", "diametre": 0.5, "epaisseur": 0.03, "releve": {"lignes": lignes, "nombre": fois, "tourne": 12.5}, "photos": ["photo-01"], "confiance": 0.6}
    vues = [_vu("photo-01", 1.3, 1.5, cache=[]), _vu("photo-01", 3.1, 1.6, cache=[]), _vu("photo-02", 1.4, 1.5, cache=[])]
    meuble = lambda quoi, x: {"id": quoi, "piece": "sejour", "categorie": quoi, "position": [x, 1.5], "dimensions": [0.4, 0.4, 0.4], "statut": "mesure", "source": "essai"}  # noqa: E731
    simple = {"sorte": "rosace", "diametre": 0.4, "famille": "anneaux", "vues": [_vu("photo-02", 9.0, 1.5)]}  # (sur cette photo, bien au-delà du mur)
    outil, logement, cameras, moulures = _dossier(tmp_path, [{"sorte": "rosace", "a_relever": True, "vues": vues}, {"sorte": "caissons"}, simple],
                                                  [meuble("suspension", 3.0), meuble("canape", 1.3)])
    (tmp_path / "relevees.json").write_text(json.dumps({"rosaces": [{"piece": "sejour", "rosace": 1, "moulure": m}]}), encoding="utf-8")
    for _ in range(2):  # deux fois : la lecture n'a pas changé, le résultat non plus
        assert outil.ajouter(logement, cameras, moulures, tmp_path / "relevees.json", tmp_path / "finies.json") == 2
        posees = json.loads((tmp_path / "finies.json").read_text(encoding="utf-8"))["pieces"]["sejour"]["moulures"]
        assert [q["sorte"] for q in posees] == ["rosace", "rosace", "caissons"]
        centres = sorted(q["centre"] for q in posees[:2])
        assert centres[0] == pytest.approx([1.34, 1.5], abs=0.05) and centres[1] == [3.0, 1.5]  # la seconde : sous son lustre
        assert all(Rosace.model_validate({k: v for k, v in {**q, "statut": "estime", "source": "photo-01"}.items() if k != "photos"}).releve.tourne == 12.5 for q in posees[:2])
    (tmp_path / "relevees.json").unlink()  # sans relief : pas de rosace, plutôt qu'une fausse
    assert outil.ajouter(logement, cameras, moulures, tmp_path / "relevees.json", tmp_path / "finies.json") == 0


def test_une_rosace_dit_une_seule_forme():
    lignes, fois = releve()
    commun = {"sorte": "rosace", "diametre": 0.5, "statut": "estime", "source": "photo-01"}
    assert Rosace.model_validate({**commun, "releve": {"lignes": lignes, "nombre": fois}}).releve.nombre == 8
    for faux in ({}, {"famille": "feuillage", "releve": {"lignes": lignes}}, {"releve": {"lignes": ["0g", "00", "00", "00"]}}, {"releve": {"lignes": ["000", "000", "000", "000"]}}):
        with pytest.raises(ValueError):
            Rosace.model_validate({**commun, **faux})
