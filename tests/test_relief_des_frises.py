"""Une frise dont le modèle n'est dans aucune liste (26/12/2026) : son relief se prend sur les photos, le long d'un mur. Ici, une frise inventée, photographiée par calcul."""
import json
import math
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from moteur import relief_frise as rf
from moteur.logement import ProfilMoulure
from moteur.relief_photo import Photo
from test_moulures_du_logement import VU, _logement, _moulures, _pleines

PAS, RELIEF = 0.18, 0.009
PROFIL = {"traits": [{"forme": "droit", "long": 10, "avance": 8}, {"forme": "droit", "long": 40, "avance": 34, "au_bout": "haut"}, {"forme": "creux", "long": 8, "avance": 30},
                     {"forme": "droit", "long": 10, "avance": 2}], "hauteur": 0.068, "avancee": 0.074}
COUPE, ZONE = rf.lieu_du_trait(PROFIL, 1)
# trois murs de la même pièce : l'un éclairé par sa gauche, l'autre par sa droite, le troisième de face (une fenêtre : le long du mur, vers la pièce, vers le haut, cap, m²)
VUES = [((0.5, 3.0, -1.2), (0.6, 2.0), (3.6, 1.7, -1.2, math.pi, 2.6)), ((2.4, 2.8, -1.1), (0.8, 2.2), (-0.8, 1.5, -1.2, 0.0, 2.6)), ((1.4, 3.3, -1.3), (0.4, 1.8), (0.9, 3.9, -1.2, -math.pi / 2, 2.6))]


def decor(s, t):
    """À chaque pas, une palme penchée et un bouton, bombés, sur un fond plat ; m."""
    u, v = s / PAS % 1, (t - ZONE[0]) / (ZONE[1] - ZONE[0])
    dome = lambda d: np.sqrt(np.clip(1 - d, 0, 1))  # noqa: E731
    palme = dome(((u - 0.35 - 0.3 * (v - 0.5)) / 0.16) ** 2 + ((v - 0.5) / 0.42) ** 2)
    return RELIEF * np.maximum(palme, 0.8 * dome(((u - 0.82) / 0.09) ** 2 + ((v - 0.4) / 0.28) ** 2)) * ((v > 0) & (v < 1))


def surface(s, t):
    return rf.deplier(COUPE, t) + decor(s, t)


def recevoir(s, t, fenetre):
    """(où est ce point de la corniche, vers où il est tourné, ce qu'il reçoit droit de la fenêtre et de la pièce, comme si rien ne le cachait)."""
    e, w, (x, y, z, cap, m2) = 4e-4, surface(s, t), fenetre
    n = np.stack([-(surface(s + e, t) - surface(s - e, t)) / (2 * e), -(surface(s, t + e) - surface(s, t - e)) / (2 * e), np.ones_like(w)])
    n /= np.linalg.norm(n, axis=0)
    d = np.stack([x - s, (y + z) * rf.R2 - t, (y - z) * rf.R2 - w])
    loin = np.linalg.norm(d, axis=0)
    face = np.clip(-(d[0] * math.cos(cap) + (d[1] + d[2]) * rf.R2 * math.sin(cap)) / loin, 0, None)
    return np.stack([s, t, w]), n, 0.7 * rf.RENVOI * m2 + np.clip((n * d).sum(0) / loin, 0, None) * face * m2 / (math.pi * loin ** 2)


def entre_eux(fenetre, milieu, maille=0.003):
    """De combien chaque point du motif est plus clair, ou plus sombre, de voir ses voisins à la place de la pièce : tous les points se renvoient 80 % de ce qu'ils reçoivent."""
    s, t = np.meshgrid(milieu + np.arange(round(3 * PAS / maille)) * maille, np.arange(ZONE[0] - 0.015, ZONE[1] + 0.015, maille))
    p, n, recu = (q.reshape(*q.shape[:-2], -1) for q in recevoir(s, t, fenetre))
    v = p[:, None] - p[:, :, None]
    loin = np.maximum((v ** 2).sum(0), maille ** 2)
    part = np.clip(np.einsum("ki,kij->ij", n, v), 0, None) * np.clip(-np.einsum("kj,kij->ij", n, v), 0, None) / (math.pi * loin ** 2) * maille ** 2 / n[2]
    clair = np.linalg.solve(np.eye(len(recu)) - 0.8 * part, recu * (1 - part.sum(1))) / recu
    tiers = slice(s.shape[1] // 3, 2 * s.shape[1] // 3)
    return s[0, tiers], t[:, 0], clair.reshape(s.shape)[:, tiers]


def photographier(place, bouts, fenetre, graine=0, fois=3) -> Photo:
    """La photo de cette frise : chaque tiers de pixel suit son rayon jusqu'au plâtre."""
    vise = np.array([0.5 * sum(bouts), 0.04, -0.04]) - place
    appareil = [*place, math.degrees(math.atan2(vise[1], vise[0])) + 4, math.degrees(math.asin(vise[2] / np.linalg.norm(vise))) - 5, 560.0, 600.0, 400.0]
    s, zero = np.linspace(*bouts, 30), np.zeros(30)
    u, v = (np.concatenate(q) for q in zip(*(Photo(np.zeros((2, 2)), (0, 0), appareil).projeter(s, zero + y, zero + z) for y, z in ((0.22, 0.0), (0.0, -0.22)))))
    coin, taille = (int(u.min()), int(v.min())), (int(v.max() - v.min()) + 1, int(u.max() - u.min()) + 1)
    x, y = Photo(np.zeros([fois * q for q in taille]), tuple(fois * q for q in coin), [*appareil[:5], fois * 560.0, *(fois * (q + 0.5) - 0.5 for q in appareil[6:])]).au_plafond(0.0)
    ici, vers = np.array([place[0], (place[1] + place[2]) * rf.R2, (place[1] - place[2]) * rf.R2]), np.stack([x, y * rf.R2, y * rf.R2])
    k = np.full(x.shape, 0.98)
    for _ in range(25):
        s, t = (ici[q] + k * (vers[q] - ici[q]) for q in (0, 1))
        k = (surface(s, t) - ici[2]) / (vers[2] - ici[2])
    s0, t0, clair = entre_eux(fenetre, 0.5 * sum(bouts))
    ou = ((s - s0[0]) % PAS / (s0[1] - s0[0])).astype(np.float32), ((t - t0[0]) / (t0[1] - t0[0])).astype(np.float32)
    clarte = recevoir(s, t, fenetre)[2] * cv2.remap(np.hstack([clair, clair[:, :1]]).astype(np.float32), *ou, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    gris = cv2.resize((190 * (clarte / np.median(clarte)) ** (1 / 2.2)).astype(np.float32), taille[::-1], interpolation=cv2.INTER_AREA)
    return Photo(gris + np.random.default_rng(graine).normal(0, 0.8, taille).astype(np.float32), coin, appareil)


@pytest.fixture(scope="module")
def frise() -> rf.Frise:
    return rf.relever([rf.Morceau(photographier(np.array(p), b, f, k), b, f"photo-{k}", [f]) for k, (p, b, f) in enumerate(VUES)], COUPE, ZONE, 1.02 * PAS)


def test_ou_est_la_frise_sur_la_corniche():
    assert np.allclose(ZONE, ((8 - 58) * rf.R2 / 1000, (42 - 18) * rf.R2 / 1000), atol=1e-6)
    t = np.array([-0.2, *ZONE, 0.2])
    assert np.allclose(rf.deplier(COUPE, t), [0.2, (8 + 58) * rf.R2 / 1000, (42 + 18) * rf.R2 / 1000, 0.2], atol=1e-6)  # (le mur nu, les deux bouts du trait, le plafond nu)


def test_le_relief_se_prend_sur_les_photos(frise):
    assert abs(frise.pas / PAS - 1) < 0.01 and not frise.ecartees
    assert min(frise.accords.values()) > 0.6
    n = frise.relief.shape[1]
    s = np.arange(n) / n * PAS
    flou = lambda q: cv2.GaussianBlur(np.hstack([q] * 3).astype(np.float32), (0, 0), 4)[:, n:2 * n]  # noqa: E731
    vrai, trouve = (q - q.mean(1, keepdims=True) for q in (flou(decor(s, frise.t[:, None])), flou(frise.relief)))
    commun = np.real(np.fft.ifft((np.fft.fft(vrai) * np.conj(np.fft.fft(trouve))).sum(0)))  # (où commence le motif ne compte pas)
    assert commun.max() / math.sqrt((vrai ** 2).sum() * (trouve ** 2).sum()) > 0.85
    assert 0.6 < math.sqrt((trouve ** 2).sum() / (vrai ** 2).sum()) < 1.6


def test_la_frise_relevee_se_pose_sur_sa_corniche(frise):
    motif, creux = rf.ecrire(frise)
    profil = rf.poser(PROFIL, 1, motif, creux)
    assert [t.pop("au_bout", None) for t in profil["traits"]] == [None, None, None, "haut", None, None]
    assert ProfilMoulure.model_validate(profil).traits[2].motif.pas == motif["pas"]
    for axe, taille in (("long", 68), ("avance", 74)):
        assert abs(sum(t[axe] for t in profil["traits"]) - taille) < 1e-6  # (la réserve revient d'où elle est partie)
    corniche = _moulures(_logement(corniche={"choix": "moulure", "profil": profil, **VU}), "corniche__")
    assert any(m["id"].endswith("_motif") for m in corniche)
    _pleines(corniche)


def test_une_bande_ou_la_frise_ne_se_voit_pas_est_ecartee():
    bande = lambda nom, pas, note: SimpleNamespace(m=SimpleNamespace(nom=nom, demi=1.0), lieu=SimpleNamespace(pas=pas), note=note)  # noqa: E731
    gardees, ecartees = rf._qui_la_montrent([bande("a", 0.180, 0.5), bande("b", 0.183, 0.4), bande("floue", 0.181, 0.04), bande("autre chose", 0.195, 0.3)])
    assert [b.m.nom for b in gardees] == ["a", "b"] and ecartees == ["floue", "autre chose"]


def test_une_fenetre_n_eclaire_que_ce_qu_elle_voit():
    from outils.lecture_photos import relief_frise as outil

    # un mur de 6 m et, à mi-chemin entre lui et la fenêtre, un retour de mur : la fenêtre n'en éclaire que la fin
    cote = SimpleNamespace(point=lambda s, dehors, haut: np.stack([s, np.full_like(s, dehors), np.zeros_like(s)], -1))
    fenetre = {"milieu": np.array([6.0, 1.0, 1.4]), "vers": np.array([-1.0, 0.0])}
    vue = lambda murs: outil.d_ou_on_la_voit(fenetre, cote, 0.5, 5.5, murs)  # noqa: E731
    assert np.allclose(vue([]), (-0.05, 5.05))
    debut, fin = vue([("retour", np.array([3.0, 0.5]), np.array([3.0, 3.0]), [])])
    assert 0.0 < debut < 2.0 and fin > 5.0


def test_une_frise_relevee_s_ajoute_a_la_lecture(tmp_path):
    from outils.lecture_photos import relief_frise as outil

    autre = {**PROFIL, "hauteur": 0.12}
    lecture = {"format": "moulures/0.1", "pieces": {n: {"corniche": {"choix": "moulure", "profil": p, **VU}} for n, p in (("sejour_1", PROFIL), ("entree_1", PROFIL), ("chambre_1", autre))}}
    relevee = rf.poser(PROFIL, 1, {"releve": ["00ff", "80a0"], "pas": 0.2, "relief": 0.008}, 0.004)
    chemins = [tmp_path / n for n in ("relevees.json", "mesurees.json", "moulures.json")]
    chemins[0].write_text(json.dumps({"frises": [{"piece": "sejour_1", "profil": relevee}]}), encoding="utf-8")
    chemins[1].write_text(json.dumps(lecture), encoding="utf-8")
    assert outil.ajouter(*chemins) == 2  # la même corniche, dans deux pièces
    pieces = json.loads(chemins[2].read_text(encoding="utf-8"))["pieces"]
    assert pieces["entree_1"]["corniche"]["profil"] == relevee == pieces["sejour_1"]["corniche"]["profil"] and pieces["chambre_1"]["corniche"]["profil"] == autre
    assert outil.ou_est_la_frise(relevee) == (2, 0.2) and outil.ou_est_la_frise(PROFIL) is None and outil.ou_est_la_frise(PROFIL, "haut:0.19") == (1, 0.19)
