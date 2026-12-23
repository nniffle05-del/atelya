"""Le contrôleur du film (moteur/cinema/controle.py) : il repère seul, sur le plan, la caméra qui a le nez sur un mur, qui recule,
qui traverse un meuble posé en hauteur, qui finit sur un mur ; et laisse tranquille un vol propre."""
import numpy as np
import pytest

from moteur import promeneur as pm
from moteur.cinema import controle as ct
from moteur.cinema.vu import temps_merite


def _piece():
    # une pièce de 6 m × 4 m, fenêtre au sud
    murs = [{"id": "Ms", "debut": [0, 0], "fin": [6, 0], "epaisseur": 0.2}, {"id": "Mn", "debut": [0, 4], "fin": [6, 4], "epaisseur": 0.2},
            {"id": "Mo", "debut": [0, 0], "fin": [0, 4], "epaisseur": 0.2}, {"id": "Me", "debut": [6, 0], "fin": [6, 4], "epaisseur": 0.2}]
    ouvertures = [{"id": "F1", "type": "fenetre", "mur": "Ms", "position": 2.0, "largeur": 2.0, "hauteur": 1.4, "allege": 0.9}]
    return {"murs": murs, "ouvertures": ouvertures, "pieces": [{"id": "sejour_1", "contour": [[0, 0], [6, 0], [6, 4], [0, 4]]}],
            "meubles": [], "hauteur_sous_plafond": 2.5}


def _vol(points, etapes=None):
    """Un vol à la main : une clé toutes les 2 images (x, y, z, cap, tangage)."""
    return {"trajet": {"points": points, "images": (len(points) - 1) * 2 + 1}, "portes_ouvertes": [], "etapes": etapes or []}


def _glisse(x0, x1, y, cap, z=1.6, secondes=4.0):
    n = int(secondes * 12) + 1
    return [[x0 + (x1 - x0) * k / (n - 1), y, z, cap, -7.0] for k in range(n)]


def test_vol_propre_sans_defaut():
    """On avance vers l'est au milieu de la pièce en regardant devant soi, puis on ralentit : rien à redire (hors fin)."""
    c = ct.controler(_piece(), _vol(_glisse(1.0, 4.0, 2.0, 0.0)), budget_s=60)
    genres = {d["genre"] for d in c["defauts"]}
    assert not genres & {"nez_au_mur", "recul", "traverse", "rotation", "frole"}


def test_nez_au_mur():
    """À 40 cm du mur est, en le regardant : l'image est un mur."""
    c = ct.controler(_piece(), _vol(_glisse(5.5, 5.5, 2.0, 0.0)), budget_s=60)
    assert any(d["genre"] == "nez_au_mur" for d in c["defauts"])
    assert any(d["genre"] == "fin_ratee" for d in c["defauts"])
    assert c["note"] < 100


def test_la_camera_recule():
    """On se déplace vers l'est en regardant vers l'ouest : la caméra recule."""
    c = ct.controler(_piece(), _vol(_glisse(4.5, 1.5, 2.0, 0.0)), budget_s=60)
    assert any(d["genre"] == "recul" for d in c["defauts"])


def test_traverse_un_meuble_en_hauteur():
    """Un meuble haut de cuisine (bas à 1,40 m, 70 cm de haut) sur le chemin, caméra à 1,60 m : traversé. Une table basse
    (40 cm) au même endroit : survolée sans souci."""
    piece = _piece()
    piece["meubles"] = [{"id": "haut", "position": [3.0, 2.0], "face": -90.0, "dimensions": [0.8, 0.4, 0.7], "altitude": 1.4}]
    vol = _vol(_glisse(1.0, 5.0, 2.0, 0.0))
    assert any(d["genre"] == "traverse" for d in ct.controler(piece, vol, budget_s=60)["defauts"])
    piece["meubles"] = [{"id": "table", "position": [3.0, 2.0], "face": -90.0, "dimensions": [0.8, 0.4, 0.4]}]
    assert not any(d["genre"] == "traverse" for d in ct.controler(piece, vol, budget_s=60)["defauts"])


def test_rotation_trop_rapide():
    """Un tour complet en une seconde, en avançant : bien trop vite pour un film."""
    pts = _glisse(1.0, 4.0, 2.0, 0.0, secondes=2.0)
    for k, p in enumerate(pts):
        p[3] = 360.0 * k / 12
    assert any(d["genre"] == "rotation" for d in ct.controler(_piece(), _vol(pts), budget_s=60)["defauts"])


def test_chaque_piece_a_le_temps_qu_elle_merite():
    """Un séjour de 24 m² mérite 11 s à l'écran : montré 3 s, il manque presque la moitié du minimum (5,5 s) ; 8 s suffisent. Une
    salle de bains de 4 m² se contente de 2,4 s."""
    def manque(secondes):
        c = ct.controler(_piece(), _vol(_glisse(1.0, 2.5, 2.0, 0.0, secondes=secondes)), budget_s=60)
        return next((d["manque"] for d in c["defauts"] if d["genre"] == "piece_trop_vite"), 0.0)
    assert 0.35 < manque(3.0) < 0.55 and manque(8.0) == 0.0
    bain = {"contour": [[0, 0], [2, 0], [2, 2], [0, 2]]}
    assert abs(temps_merite(bain) - 4.8) < 1e-9 and ct.PART_DU_MERITE * temps_merite(bain) < 2.5


def test_budget_de_duree():
    c = ct.controler(_piece(), _vol(_glisse(1.0, 4.0, 2.0, 0.0, secondes=8.0)), budget_s=5.0)
    assert any(d["genre"] == "duree" for d in c["defauts"])


def test_controle_d_un_vol_d_atelya():
    """Sur un vrai vol d'Atelya : un rapport complet, une note entre 0 et 100, le temps passé dans chaque pièce montrée."""
    from tests.test_promeneur import _logement
    log = _logement()
    vol = pm.vol(log)
    c = ct.controler(log, vol)
    assert 0 <= c["note"] <= 100
    assert set(c["temps_par_piece_s"]) == {e["piece"] for e in vol["etapes"] if e["genre"] in ("point_de_vue", "coeur", "conclusion")}
    assert len(c["courbes"]["vitesse"]) == vol["trajet"]["images"]
    assert "Note du vol" in ct.rapport(c)


def test_collisions_en_hauteur():
    """Étape 2 : un meuble haut de cuisine (1,40 → 2,10 m) bloque la caméra volante, une table basse se survole, une suspension
    (bas à 1,95 m) se passe DESSOUS : la caméra y descend à au moins 30 cm sous l'objet, puis remonte. Le vol d'Atelya ne
    traverse plus rien (contrôleur)."""
    import numpy as np

    from moteur import realisateur as rz
    from moteur.cinema import camera, navigation
    from moteur.cinema.reglages import SOUS_OBJET_M, VOL_HAUTEUR_M
    from tests.test_promeneur import _logement
    log = _logement()
    log["hauteur_sous_plafond"] = 2.5
    haut = {"id": "haut", "position": [4.5, 3.5], "face": -90.0, "dimensions": [1.2, 0.4, 0.7], "altitude": 1.4}
    table = {"id": "table", "position": [1.5, 2.5], "face": -90.0, "dimensions": [0.8, 0.5, 0.4]}
    suspension = {"id": "lustre", "position": [3.0, 1.0], "face": 0.0, "dimensions": [0.6, 0.6, 0.5], "altitude": 1.95}
    log["meubles"] += [haut, table, suspension]
    assert navigation.bloque_le_vol(haut, VOL_HAUTEUR_M)
    assert not navigation.bloque_le_vol(table, VOL_HAUTEUR_M) and not navigation.bloque_le_vol(suspension, VOL_HAUTEUR_M)
    carte = navigation.Carte(log, [], hauteur_camera=VOL_HAUTEUR_M)
    assert not carte.libre[carte.case((4.5, 3.5))] and carte.libre[carte.case((1.5, 2.5))] and carte.libre[carte.case((3.0, 1.0))]
    # une traversée en ligne droite sous la suspension : la caméra passe dessous, assez bas
    positions = np.stack([np.linspace(0.5, 5.5, 240), np.full(240, 1.0)], 1)
    h, _ = camera.hauteurs_du_vol(positions, rz.Scene2D(log), log)
    sous = np.abs(positions[:, 0] - 3.0) <= 0.3
    assert h[sous].max() <= 1.95 - SOUS_OBJET_M + 1e-6
    assert not any(d["genre"] == "traverse" for d in ct.controler(log, pm.vol(log))["defauts"])


def test_un_meuble_pose_dans_l_atelier_compte_comme_les_autres():
    """Le meuble haut posé à la main dans l'atelier (sa boîte mesurée dans Blender, rubrique « atelier ») est vu traversé par le
    contrôleur, et contourné par le vol, exactement comme le même meuble du plan (22/12/2026)."""
    from moteur import realisateur as rz
    haut = {"meuble": "Meubles hauts 1", "position": [3.0, 2.0], "face": -90.0, "tourne": 0.0, "dimensions": [0.8, 0.4, 0.7],
            "altitude": 1.4}
    piece = _piece()
    piece["atelier"] = {"meubles": [], "cuisine": [], "boites": [haut]}
    assert rz.meubles_du_logement(piece) == [haut]
    assert len(rz.Scene2D(piece).meubles) == 1
    vol = _vol(_glisse(1.0, 5.0, 2.0, 0.0))
    assert any(d["genre"] == "traverse" for d in ct.controler(piece, vol, budget_s=60)["defauts"])
    sans = _piece()
    sans["atelier"] = {"meubles": [haut], "cuisine": []}  # sans boîte (pas encore passé par Blender) : rien ne change
    assert rz.meubles_du_logement(sans) == []
    # une boîte écrite avant le 23/12/2026 (« face » : la rotation dans Blender) occupe la même place au sol
    vieille = _piece()
    vieille["atelier"] = {"boites": [{k: v for k, v in haut.items() if k != "tourne"} | {"face": 0.0}]}
    assert np.allclose(rz.Scene2D(vieille).meubles[0][1], rz.Scene2D(piece).meubles[0][1])


@pytest.mark.parametrize("face", [0.0, 90.0, -90.0, 180.0, 33.0])
def test_la_camera_voit_les_meubles_dans_le_bon_sens(face):
    """La largeur d'un meuble est en travers de sa face, pour la caméra comme pour le reste d'Atelya (23/12/2026 : elle les voyait
    tournés d'un quart de tour ; un placard d'app-002 barrait un couloir et quatre pièces n'étaient jamais filmées)."""
    from moteur import collisions
    from moteur import realisateur as rz
    placard = {"id": "placard", "position": [3.0, 0.4], "face": face, "dimensions": [1.8, 0.6, 2.5]}
    r = collisions.rect_du_meuble(placard)
    attendus = {tuple(np.round(r.c + r.e1 * i * r.h1 + r.e2 * j * r.h2, 6)) for i in (-1, 1) for j in (-1, 1)}
    assert {tuple(np.round(c, 6)) for c in rz._rectangle_meuble(placard)} == attendus
    if face == 90.0:  # contre le mur du sud, il regarde le nord : 1,8 m le long du mur, 0,6 m dans la pièce
        coins = rz._rectangle_meuble(placard)
        assert np.allclose(np.ptp(coins, axis=0), [1.8, 0.6])


def test_un_passage_sans_porte_se_franchit():
    """Deux pièces que ne sépare aucun mur sur 1,7 m (la lecture du plan l'écrit comme un trou, sans « ouverture ») : la caméra y
    passe. Avec le mur, non (23/12/2026 : les deux séjours d'app-006 n'étaient jamais filmés)."""
    from moteur.cinema import navigation
    from moteur.cinema.reglages import VOL_HAUTEUR_M
    def zones(murs_du_milieu):
        log = _piece()
        log["murs"] += [{"id": f"M{k}", "debut": [3.0, a], "fin": [3.0, b], "epaisseur": 0.14} for k, (a, b) in enumerate(murs_du_milieu)]
        log["pieces"] = [{"id": "degagement_1", "contour": [[0.1, 0.1], [2.93, 0.1], [2.93, 3.9], [0.1, 3.9]]},
                         {"id": "sejour_1", "contour": [[3.07, 0.1], [5.9, 0.1], [5.9, 3.9], [3.07, 3.9]]}]
        carte = navigation.Carte(log, [], hauteur_camera=VOL_HAUTEUR_M)
        return carte.zones[carte.case((1.5, 2.0))], carte.zones[carte.case((4.5, 2.0))], carte
    ici, la, carte = zones([(0.0, 1.0), (2.7, 4.0)])
    assert ici == la != 0
    assert not carte.libre[carte.case((3.0, 0.5))] and not carte.libre[carte.case((3.0, 3.3))]  # le reste du mur est plein
    ici, la, _ = zones([(0.0, 4.0)])
    assert ici != la


def test_mur_vide_plein_cadre():
    """Arrêté à 1,4 m du mur est, en le regardant : l'image n'est qu'un mur vide (séjour d'app-004, film du 22/12/2026, 0:29).
    Une télévision accrochée devant ce mur, ou une cheminée, et ce n'est plus un mur vide ; un canapé bas ne le sauve pas."""
    vol = _vol(_glisse(4.6, 4.6, 2.0, 0.0, secondes=3.0))
    assert any(d["genre"] == "mur_nu" for d in ct.controler(_piece(), vol, budget_s=60)["defauts"])
    tele = _piece()
    tele["meubles"] = [{"id": "tele", "position": [5.85, 2.0], "face": 180.0, "dimensions": [1.4, 0.1, 0.8], "altitude": 1.0}]
    assert not any(d["genre"] == "mur_nu" for d in ct.controler(tele, vol, budget_s=60)["defauts"])
    canape = _piece()
    canape["meubles"] = [{"id": "canape", "position": [5.5, 2.0], "face": 180.0, "dimensions": [2.0, 0.9, 0.8]}]
    assert any(d["genre"] == "mur_nu" for d in ct.controler(canape, vol, budget_s=60)["defauts"])
    # loin du mur (3 m), le même regard montre la pièce : pas de défaut
    assert not any(d["genre"] == "mur_nu" for d in ct.controler(_piece(), _vol(_glisse(3.0, 3.0, 2.0, 0.0, secondes=3.0)),
                                                                  budget_s=60)["defauts"])
