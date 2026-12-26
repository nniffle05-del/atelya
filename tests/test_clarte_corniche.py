"""Replacer les lignes d'une corniche sur sa clarté (26/12/2026) : une corniche inventée, sans frise, photographiée par calcul ; la lecture en a placé une ligne 8 mm trop haut."""
import json
import math

import cv2
import numpy as np
import pytest

import test_relief_des_frises as invente
from moteur import clarte_moulure as cm, relief_frise as rf
from moteur.images import ecrire_image

VRAIE = cm.traits_en_metres(invente.PROFIL)
FAUSSE = cm.replacer(VRAIE, {2: cm.coins(VRAIE)[0][2] + 0.008})  # (le coin entre la grande bande penchée et la gorge)


@pytest.fixture(scope="module")
def photos():
    avec, invente.RELIEF = invente.RELIEF, 0.0  # (la même corniche que celle des frises, lisse)
    try:
        return [rf.Morceau(invente.photographier(np.array(p), b, f, k), b, f"photo-{k} cote {k}", [f]) for k, (p, b, f) in enumerate(invente.VUES)]
    finally:
        invente.RELIEF = avec


def ecart(photos, traits) -> float:
    dites = cm.dire([c for m in photos for c in cm.trancher(m, traits)], traits)
    return math.sqrt(sum(d.ecart ** 2 for d in dites) / len(dites))


def test_les_memes_faces_leurs_coins_ailleurs():
    t, w = cm.coins(VRAIE)
    assert t[0] == pytest.approx(-w[0]) and t[-1] == pytest.approx(w[-1])  # (elle part du mur, elle finit au plafond)
    assert np.allclose([q[1:] for q in cm.replacer(VRAIE, {})], [q[1:] for q in VRAIE])
    neuve = cm.replacer(VRAIE, {1: t[1] + 0.004, 3: t[3] - 0.002})
    t2, w2 = cm.coins(neuve)
    assert np.allclose(t2 - t, [0, 0.004, 0.001, -0.002, 0], atol=1e-9)  # (celui que l'on ne dit pas suit ses voisins ; les deux bouts restent)
    assert t2[0] == pytest.approx(-w2[0]) and t2[-1] == pytest.approx(w2[-1]) and [q[0] for q in neuve] == [q[0] for q in VRAIE]
    with pytest.raises(ValueError):
        cm.replacer(VRAIE, {1: t[2] + 0.01, 2: t[2]})


def test_une_ligne_mal_placee_se_voit(photos):
    juste, faux = ecart(photos, VRAIE), ecart(photos, FAUSSE)
    assert juste < 0.03 and faux > 1.6 * juste


def test_les_deux_commandes(photos, tmp_path):
    from outils.lecture_photos import clarte_corniche as outil

    lue = {**invente.PROFIL, "traits": [{**t, "long": 1000 * a, "avance": 1000 * b} for t, (_, a, b) in zip(invente.PROFIL["traits"], FAUSSE)],
           "hauteur": sum(q[1] for q in FAUSSE), "avancee": sum(q[2] for q in FAUSSE)}
    vues = []
    for m in photos:
        gris = np.clip(np.round(m.photo.gris), 0, 255).astype(np.uint8)
        ecrire_image(tmp_path / f"{m.nom}.png", cv2.merge([np.where(gris == 128, 129, gris)] * 3))
        vues.append({"photo": m.nom.split()[0], "cote": int(m.nom[-1]), "image": f"{m.nom}.png", "coin": list(m.photo.coin), "appareil": list(m.photo.appareil), "roulis": 0.0,
                     "long": m.bouts[1], "fenetres": [list(q) for q in m.fenetres]})
    (tmp_path / "frises.json").write_text(json.dumps({"frises": [{"piece": "sejour_1", "profil": lue, "photos": vues}]}), encoding="utf-8")
    vraie = outil.places_dites([f"sejour_1=2:{1000 * cm.coins(VRAIE)[0][2]:.1f}"])
    avant, apres = outil.montrer(tmp_path, tmp_path / "avant"), outil.montrer(tmp_path, tmp_path / "apres", vraie)
    assert apres["sejour_1"] < 0.75 * avant["sejour_1"] and (tmp_path / "apres" / "clarte-sejour_1.png").exists()

    autre = {**invente.PROFIL, "hauteur": 0.12}
    lecture = {"pieces": {n: {"corniche": {"choix": "moulure", "profil": p}} for n, p in (("sejour_1", lue), ("entree_1", lue), ("chambre_1", autre))}}
    lecture["pieces"]["bureau_1"] = {"corniche": {"choix": "moulure", "comme": "sejour_1"}}
    (tmp_path / "mesurees.json").write_text(json.dumps(lecture), encoding="utf-8")
    assert outil.replacer(tmp_path / "mesurees.json", tmp_path / "sortie.json", vraie) == 2  # (la même corniche, dans deux pièces ; la dernière la reprend du séjour)
    pieces = json.loads((tmp_path / "sortie.json").read_text(encoding="utf-8"))["pieces"]
    rendue = pieces["entree_1"]["corniche"]["profil"]
    assert np.allclose(cm.coins(cm.traits_en_metres(rendue))[0], cm.coins(VRAIE)[0], atol=1e-4) and rendue["traits"][1]["au_bout"] == "haut"
    assert pieces["sejour_1"]["corniche"]["profil"] == rendue and pieces["chambre_1"]["corniche"]["profil"] == autre


def test_une_plinthe_se_lit_comme_une_corniche_dans_un_miroir():
    from moteur.relief_photo import Photo
    from outils.lecture_photos import relief_frise as outil

    hasard, haut = np.random.default_rng(3), 800
    v = outil.pm.Vue("photo-1", hasard.integers(0, 256, (haut, 1200, 3), np.uint8), [1.2, 2.8, 1.5, -80.0, -22.0, 900.0, 600.0, 400.0], 1.5)
    cote = outil.pm.Cote("sejour_1", 0, (0, 0), (4, 0), 0.02, 2.5)
    fenetre = {"milieu": np.array([1.0, 4.0, 1.42]), "vers": np.array([0.0, -1.0]), "surface": 2.0}
    q = outil.bande(v, cote, {"s0": 0.4, "s1": 2.4, "finesse": 200.0}, 0.12, 0.02, [fenetre], [], en_haut=False)
    photo = Photo(q["image"][..., 0], tuple(q["coin"]), q["appareil"], q["roulis"])
    s, e, z = hasard.uniform((0.5, 0.0, 0.0), (2.3, 0.1, 0.12), (50, 3)).T  # (des points de la plinthe : le long du mur, vers la pièce, au-dessus du sol)
    (vrais, _), (x, y) = v.projeter(cote.point(s, e, 0.02 + z)), photo.projeter(s - 0.4, e, -z)
    assert np.allclose(np.stack([x + q["coin"][0], haut - 1 - (y + q["coin"][1])], 1), vrais, atol=0.01)
    x, y = np.round(x).astype(int), np.round(y).astype(int)
    assert (q["image"][y, x] == v.image[haut - 1 - (y + q["coin"][1]), x + q["coin"][0]]).all()
    assert q["fenetres"][0][:5] == pytest.approx([0.6, 4.0, -1.4, -math.pi / 2, 2.0], abs=1e-3)
