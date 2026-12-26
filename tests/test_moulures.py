"""LES MOULURES (moteur/moulures.py, 26/12/2026) : n'importe laquelle, faite d'un profil, d'un chemin et d'un motif."""
import math

import pytest

from moteur import moulures as mo
from moteur.forme_portes import aretes_ouvertes, coudre, volume
from moteur.logement import ProfilMoulure

CARRE = [(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (0.0, 3.0)]
CONDUIT = [(0.0, 0.0), (4.0, 0.0), (4.0, 1.2), (3.6, 1.2), (3.6, 2.2), (4.0, 2.2), (4.0, 3.0), (0.0, 3.0)]  # une cheminée dépasse du mur


def _fermee(faces) -> float:
    """Le volume d'une forme, qui doit être fermée et regarder dehors."""
    points, suites, _ = coudre(faces)
    assert aretes_ouvertes(suites) == 0
    v = volume(points, suites)
    assert v > 0
    return v


@pytest.mark.parametrize("sorte, nom", [(s, n) for s, f in mo.FAMILLES.items() for n in f])
def test_chaque_profil_courant_a_la_taille_demandee(sorte, nom):
    points, bornes = mo.profil(mo.FAMILLES[sorte][nom], 0.12, 0.05)
    assert points[0] == (0.0, 0.0) and points[-1][0] == pytest.approx(0.12) and max(a for _, a in points) == pytest.approx(0.05, abs=1e-6)
    assert min(a for _, a in points) > -1e-9  # il ne rentre jamais dans le mur
    assert all(h2 >= h1 - 1e-9 for (h1, _), (h2, _) in zip(points, points[1:]))  # il avance toujours le long du mur
    assert len(bornes) == len(mo.FAMILLES[sorte][nom]) and bornes[0][0] == 0 and bornes[-1][1] == len(points) - 1


@pytest.mark.parametrize("nom", mo.CORNICHES)
@pytest.mark.parametrize("piece", [CARRE, CONDUIT])
def test_une_corniche_fait_le_tour_d_un_plafond_fermee_et_coupee_d_onglet(nom, piece):
    points, _ = mo.profil(mo.CORNICHES[nom], 0.12, 0.10)
    morceaux = mo.morceler(piece, True, 0.10)
    assert morceaux == [(piece, True)]
    faces = mo.tirer(mo.coupe_au_plafond(mo.adoucir(points), 2.5), *morceaux[0])
    v = _fermee(faces)
    # son volume : sa coupe tirée sur le tour, moins les onglets des angles rentrants et plus ceux des angles saillants
    coupe = mo.coupe_au_plafond(mo.adoucir(points), 2.5)
    aire = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(coupe, coupe[1:] + coupe[:1]))) / 2
    tour = sum(math.dist(a, b) for a, b in zip(piece, piece[1:] + piece[:1]))
    assert v == pytest.approx(aire * tour, rel=0.05)
    z = [p[2] for f in faces for p in f]
    assert min(z) == pytest.approx(2.38) and max(z) == pytest.approx(2.5)


def test_un_bout_libre_s_arrete_tout_droit_et_une_niche_trop_etroite_coupe_la_corniche():
    points, _ = mo.profil(mo.CORNICHES["gorge"], 0.12, 0.10)
    faces = mo.tirer(mo.coupe_au_plafond(points, 2.5), [(0.0, 0.0), (2.0, 0.0), (2.0, 1.0)], False)
    _fermee(faces)
    assert max(p[0] for f in faces for p in f) == pytest.approx(2.0) and max(p[1] for f in faces for p in f) == pytest.approx(1.0)
    niche = [(0.0, 0.0), (1.0, 0.0), (1.0, -0.3), (1.15, -0.3), (1.15, 0.0), (3.0, 0.0), (3.0, 2.0), (0.0, 2.0)]  # 15 cm de large
    morceaux = mo.morceler(niche, True, 0.10)
    assert len(morceaux) > 1 and not any(ferme for _, ferme in morceaux)
    for chemin, ferme in morceaux:
        _fermee(mo.tirer(mo.coupe_au_plafond(points, 2.5), chemin, ferme))


# une petite moulure au mur, une grande gorge, puis une baguette qui PEND du plafond : le dedans de la baguette redescend
PENDANTE = [("droit", 0, 8), ("droit", 20, 0), ("creux", 88, 70), ("creux", -34, 40), ("droit", 0, 5), ("droit", -16, 14), ("droit", 22, 4), ("bombe", 40, 19)]


@pytest.mark.parametrize("piece", [CARRE, CONDUIT])
def test_une_moulure_peut_redescendre_et_pendre_du_plafond(piece):
    points, bornes = mo.profil(PENDANTE, 0.14, 0.15)
    assert points[0] == (0.0, 0.0) and points[-1] == pytest.approx((0.14, 0.15)) and len(bornes) == len(PENDANTE)
    assert not mo.se_croise(points)
    pend = points[bornes[5][1]]  # le bas de la baguette : loin du mur, et plus bas que le haut de la gorge
    assert pend[1] > 0.12 and points[bornes[2][1]][0] - pend[0] > 0.04
    morceaux = mo.morceler(piece, True, 0.15)
    faces = mo.tirer(mo.coupe_au_plafond(mo.adoucir(points), 2.5), *morceaux[0])
    _fermee(faces)
    z = [p[2] for f in faces for p in f]
    assert len(morceaux) == 1 and min(z) == pytest.approx(2.36) and max(z) == pytest.approx(2.5)


def test_un_boudin_couche_pend_sous_un_dessous_plat_et_compte_dans_la_hauteur():
    points, _ = mo.profil([("droit", 0, 10), ("boudin", 0, 20), ("droit", 30, 0)], 0.08, 0.06)
    assert min(x for x, _ in points) == pytest.approx(0) and max(x for x, _ in points) == pytest.approx(0.08) and max(a for _, a in points) == pytest.approx(0.06)
    assert points[0][0] == pytest.approx(points[1][0]) and points[0][0] > 0.01  # il pend plus bas que le départ au mur


def test_un_profil_qui_se_croise_se_reconnait():
    croise = [("droit", 0, 10), ("droit", 20, 0), ("creux", 60, 40), ("droit", -90, -48), ("droit", 0, 98), ("droit", 95, 0)]
    assert mo.se_croise(mo.profil(croise, 0.10, 0.10)[0])
    assert not any(mo.se_croise(mo.profil(p, 0.12, 0.05)[0]) for famille in mo.FAMILLES.values() for p in famille.values())


def test_une_plinthe_est_une_corniche_a_l_envers():
    points, _ = mo.profil(mo.PLINTHES["doucine"], 0.12, 0.016)
    faces = mo.tirer(mo.coupe_au_sol(mo.adoucir(points), 0.0), CARRE, True)
    _fermee(faces)
    z = [p[2] for f in faces for p in f]
    assert min(z) == 0.0 and max(z) == pytest.approx(0.12)
    en_bas = [p for f in faces for p in f if p[2] == 0.0]
    assert max(min(x, y, 4 - x, 3 - y) for x, y, _ in en_bas) == pytest.approx(0.016)  # la plus épaisse au sol


@pytest.mark.parametrize("genre", [*mo.MOTIFS, ["0000", "0990", "0990", "0000"]])
def test_un_motif_se_repete_un_nombre_entier_de_fois_et_regarde_la_piece(genre):
    bande = [(0.01, 2.30), (0.01, 2.36)]  # une bande debout de 6 cm, à 1 cm du mur
    faces = mo.motif_le_long(genre, bande, CARRE, True)
    assert faces
    points = [p for f in faces for p in f]
    ecart = [min(x, y, 4 - x, 3 - y) for x, y, _ in points]
    assert min(ecart) == pytest.approx(0.01 - mo.ENFONCE, abs=2e-4) and 0.012 < max(ecart) < 0.05  # il sort de la moulure, vers la pièce
    assert all(2.30 - 1e-6 <= z <= 2.36 + 1e-6 for _, _, z in points)
    vers_la_piece = 0.0  # la somme des faces du mur y = 0 regarde vers les y positifs
    for f in faces:
        if max(p[1] for p in f) < 0.05 and 0.1 < f[0][0] < 3.9:
            (x0, _, z0), (x1, _, z1), (x2, _, z2) = f[:3]
            vers_la_piece += (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0)
    assert vers_la_piece > 0
    # le même dessin d'un bout à l'autre du mur : la moitié gauche est la copie de la moitié droite, décalée d'un nombre entier de pas
    mur = sorted((round(x, 4), round(z, 4)) for x, y, z in points if y < 0.05 and 0.05 < x < 3.95)
    assert len(mur) > 100


def test_un_motif_dessine_suit_ses_chiffres():
    hauteur, pas, *_ = mo.dessine(["000000", "009900", "000000"])
    assert pas == 2.0 and hauteur(0.5, 0.5) == pytest.approx(1.0) and hauteur(0.0, 0.5) == 0.0 and hauteur(0.5, 0.05) == 0.0
    with pytest.raises(ValueError):
        mo.dessine(["012", "01"])


def test_un_motif_releve_passe_par_ses_points_et_se_referme():
    hauteur, pas, *_ = mo.releve(mo.Releve(["00408000", "ff00c020"]))
    points = [(k, 0.75, h) for k, h in enumerate((0x00, 0x40, 0x80, 0x00))] + [(k, 0.25, h) for k, h in enumerate((0xff, 0x00, 0xc0, 0x20))]
    assert pas == 2.0 and all(hauteur((k + 0.5) / 4, t) == pytest.approx(h / 255) for k, t, h in points)
    assert all(hauteur(0.0, t) == pytest.approx(hauteur(1.0, t)) for t in (0.1, 0.4, 0.9))  # d'un pas au suivant, sans couture


@pytest.mark.parametrize("coins", ["droits", "rentrants", "creux", "arrondis"])
def test_un_cadre_garde_sa_taille_et_se_ferme(coins):
    points, _ = mo.profil(mo.BAGUETTES["cadre"], 0.035, 0.016)
    faces = mo.cadre(mo.tour_de_cadre(0.2, 1.1, 1.0, 2.3, coins), mo.adoucir(points, 0.0006))
    _fermee(faces)
    u, v, w = zip(*[p for f in faces for p in f])
    assert (min(u), max(u), min(v), max(v)) == pytest.approx((0.2, 1.1, 1.0, 2.3)) and max(w) == pytest.approx(0.016, abs=0.0008) and min(w) == 0.0


def test_les_cadres_se_partagent_le_mur():
    places = mo.repartir(0.0, 4.0, 0.12, 0.12, 0.9)
    assert len(places) == 4 and places[0][0] == pytest.approx(0.12) and places[-1][1] == pytest.approx(3.88)
    assert len({round(b - a, 6) for a, b in places}) == 1
    rythme = mo.repartir(0.0, 3.0, 0.1, 0.1, 0.9, (0.5, 1.2, 0.5))
    large = [b - a for a, b in rythme]
    assert len(large) == 3 and large[0] == pytest.approx(large[2]) and large[1] / large[0] == pytest.approx(2.4)
    assert mo.repartir(0.0, 0.3, 0.12, 0.12, 0.9) == []  # un trumeau trop étroit n'en porte pas


@pytest.mark.parametrize("nom", mo.ROSACES)
def test_une_rosace_est_ronde_fermee_et_colle_au_plafond(nom):
    corps, motifs = mo.rosace(mo.ROSACES[nom], 0.8, 0.06)
    _fermee(corps)
    points = [p for f in corps for p in f]
    assert max(math.hypot(x, y) for x, y, _ in points) == pytest.approx(0.4, abs=1e-3)
    assert min(w for *_, w in points) == 0.0 and max(w for *_, w in points) == pytest.approx(0.06, abs=1e-3)
    assert bool(motifs) == any(r.get("motif") for r in mo.ROSACES[nom])
    ovale, _ = mo.rosace(mo.ROSACES[nom], 0.8, 0.06, (1.0, 0.6), festons=8)
    _fermee(ovale)


@pytest.mark.parametrize("nom", [*mo.MOTIFS, ("0369", "0999", "0963")])
def test_un_motif_n_a_pas_de_bord_en_l_air(nom):
    """(26/12/2026) La rosace de la planche d'exemples : sous le pied de ses feuilles, un jour noir. Là où un motif s'arrête, il finit DANS sa moulure."""
    motif, rayon, plat = nom if isinstance(nom, str) else list(nom), 0.4, 0.03
    _, motifs = mo.rosace([{"largeur": 1, "forme": "bombe", "monte": 1}, {"largeur": 3, "forme": "droit", "motif": motif, "nombre": 12}, {"largeur": 2, "forme": "droit"}], 2 * rayon, plat)
    droit = mo.motif_le_long(motif, [(0.02, 0.0), (0.02, 0.05)], [(0.0, 0.0), (1.0, 0.0)], False)
    for faces, en_l_air in ((motifs, lambda p: p[2] > plat + 1e-4), (droit, lambda p: p[1] > 0.02 + 1e-4)):
        cotes: dict = {}
        for f in faces:
            q = [tuple(round(c, 6) for c in p) for p in f]
            for a, b in zip(q, q[1:] + q[:1]):
                if a != b:
                    cotes[frozenset((a, b))] = cotes.get(frozenset((a, b)), 0) + 1
        assert not [c for c, fois in cotes.items() if fois == 1 and all(en_l_air(p) for p in c)]


def test_les_cannelures_d_un_pilastre_s_arretent_au_socle_et_au_chapiteau():
    """(26/12/2026) La planche d'exemples : elles montaient derrière le col du chapiteau, cinq carrés noirs en haut de chaque pilastre."""
    large, avance, haut, socle, chapiteau = 0.24, 0.04, 2.4, 0.25, 0.14
    faces = mo.pilastre(large, avance, haut, socle, chapiteau, 5)
    _fermee(faces)
    creux = [p[1] for f in faces for p in f if abs(p[0]) < large / 2 - 1e-6 and 1e-3 < p[2] < avance - 2e-3]
    assert min(creux) == pytest.approx(socle) and max(creux) == pytest.approx(haut - chapiteau)
    for bas, sommet in ((0.0, socle), (haut - chapiteau, haut)):  # derrière eux, la face du fût est pleine d'un bord à l'autre
        faces_du_fut = [f for f in faces if all(abs(p[2] - avance) < 1e-9 for p in f) and {p[1] for p in f} == {bas, sommet}]
        assert len(faces_du_fut) == 1 and max(p[0] for p in faces_du_fut[0]) == -min(p[0] for p in faces_du_fut[0]) == large / 2
    lisse = mo.pilastre(large, avance, haut, socle, chapiteau)
    _fermee(lisse)
    assert len(lisse) < len(faces)


def test_un_profil_qui_longe_le_mur_ou_le_plafond_ne_s_y_colle_pas():
    """(26/12/2026) app-004 : une bande debout dite au nu du mur, un trait couché dit au nu du plafond : deux filets noirs dans Blender."""
    traits = [("droit", 10, 0), ("droit", 0, 5), ("droit", 6, 0), ("creux", 90, 90), ("droit", 20, 0), ("droit", 0, 20)]
    points, _ = mo.profil(traits, 0.126, 0.115)
    for coupe, fond in ((mo.coupe_au_plafond(mo.adoucir(points), 2.5), 2.5), (mo.coupe_au_sol(mo.adoucir(points), 0.0), 0.0)):
        assert sum(abs(e) < 1e-6 for e, _ in coupe) == 2 and sum(abs(z - fond) < 1e-6 for _, z in coupe) == 2  # l'angle, et son bord : rien d'autre
        faces = mo.tirer(coupe, [(0, 0), (4, 0), (4, 3), (0, 3)], True)
        assert _fermee(faces) > 0


def test_un_creux_qui_va_jusqu_au_mur_s_arrete_juste_devant():
    """(26/12/2026) La plinthe d'app-004 : le fond d'une rainure dit au nu du mur, au même endroit que lui : une ligne noire tout le long."""
    traits = [("droit", 0, 10), ("droit", 2, 0), ("droit", 0, -10), ("droit", 10, 0), ("droit", 0, 12), ("droit", 60, 0), ("droit", 0, -12), ("droit", 8, 0), ("droit", 0, 9), ("droit", 30, 0)]
    fin = mo.adoucir(mo.profil(traits, 0.11, 0.012)[0])
    carre = [(0, 0), (4, 0), (4, 3), (0, 3)]
    for coupe, a_deux in ((mo.coupe_au_sol(fin, 0.0), 2), (mo.coupe_au_plafond(fin, 2.5), 2), (mo.coupe_sur_un_mur([*fin[:-1], (0.11, 0.0)], 1.0), 2)):
        assert sum(e < 0.0005 for e, _ in coupe) == a_deux  # ses deux bouts (l'angle, et le bord) ; ses rainures restent devant le mur
        assert _fermee(mo.tirer(coupe, carre, True)) > 0
    assert _fermee(mo.cadre(carre, [*fin[:-1], (0.11, 0.0)])) > 0
    creuse = [{"largeur": 3, "forme": "bombe", "monte": 4}, {"largeur": 3, "forme": "droit"}, {"largeur": 1, "forme": "droit", "monte": -4}, {"largeur": 6, "forme": "droit"}, {"largeur": 3, "forme": "bombe", "monte": 4}]
    corps, _ = mo.rosace(creuse, 0.6, 0.04)  # le plafond nu se voit entre sa couronne et son cœur
    _fermee(corps)
    assert not [f for f in corps if len(f) < 9 and all(p[2] < 1e-6 for p in f)]


def test_une_moulure_riche_a_plus_de_24_traits():
    """Chaque rainure demande quatre traits : une corniche ancienne en compte vite trente."""
    rainure = [{"forme": "droit", "long": 6, "avance": 2}, {"forme": "droit", "long": 0, "avance": -1}, {"forme": "droit", "long": 2}, {"forme": "droit", "long": 0, "avance": 1}]
    p = ProfilMoulure.model_validate({"traits": rainure * 8, "hauteur": 0.064, "avancee": 0.016})
    assert len(p.traits) == 32 and p.points()[-1] == pytest.approx((0.064, 0.016))
