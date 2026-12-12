"""(12/12/2026, NT devant la base d'app-006 : « il y a une sorte d'élévation entre le fond de la pièce et le séjour […] un
petit escalier. Celui-ci n'y est pas ») Une pièce plus HAUTE que sa voisine de quelques marches : son sol à sa hauteur, son
bord ouvert fermé par une contremarche, les marches devant, les plinthes, portes et meubles qui suivent ; la lecture des
photos dit le nombre de marches (moteur/niveaux.py, moteur/geometrie.py, moteur/habillage.py)."""
import copy

from moteur.geometrie import GIRONS, calculer_briques
from moteur.logement import Logement

E = {"statut": "estime", "source": "essai"}


def _deux_pieces(niveau=0.32, passage=True, ouvertures=(), murs_en_plus=(), meubles=()):
    """« bas » et « haut », 4 × 2,95 m chacune, l'une au-dessus de l'autre sur le plan (y de 0 à 2,95 puis de 3,05 à 6),
    séparées par une cloison de 10 cm : percée d'un passage libre de 2 m (x de 1 à 3), ou pleine (pour y mettre une porte)."""
    cloison = [("M4", [0.0, 3.0], [1.0, 3.0], 0.1), ("M5", [3.0, 3.0], [4.0, 3.0], 0.1)] if passage else [
        ("M4", [0.0, 3.0], [4.0, 3.0], 0.1)]
    murs = [("M0", [-0.1, -0.1], [4.1, -0.1], 0.2), ("M1", [4.1, -0.1], [4.1, 6.1], 0.2), ("M2", [4.1, 6.1], [-0.1, 6.1], 0.2),
            ("M3", [-0.1, 6.1], [-0.1, -0.1], 0.2), *cloison, *murs_en_plus]
    return {"schema": "logement/0.1", "projet_id": "T", "unites": "m", "hauteur_sous_plafond": 2.5,
            "murs": [{"id": i, "debut": d, "fin": f, "epaisseur": ep, **E} for i, d, f, ep in murs],
            "ouvertures": [{**o, **E} for o in ouvertures],
            "pieces": [{"id": "bas", "nom": "Salle à manger", "contour": [[0, 0], [4, 0], [4, 2.95], [0, 2.95]], **E},
                       {"id": "haut", "nom": "Séjour", "contour": [[0, 3.05], [4, 3.05], [4, 6], [0, 6]],
                        **({"niveau": niveau} if niveau else {}), **E}],
            "meubles": [{**m, **E} for m in meubles]}


def _briques(donnees):
    return {b.id: b for b in calculer_briques(Logement.model_validate(donnees))}


def _etendue(b):
    xs, ys = [x for x, _ in b.contour], [y for _, y in b.contour]
    return min(xs), max(xs), min(ys), max(ys)


def test_sans_piece_surelevee_rien_ne_change():
    b = _briques(_deux_pieces(niveau=0))
    assert b["sol__haut"].z_bas == b["sol__bas"].z_bas == 0.0
    assert not [i for i in b if i.startswith(("contremarche__", "marche__"))]


def test_une_piece_surelevee_a_son_sol_sa_contremarche_et_sa_marche():
    b = _briques(_deux_pieces())
    assert b["sol__haut"].z_bas == b["sol__haut"].z_haut == 0.32 and b["sol__bas"].z_bas == 0.0
    assert b["plafond__haut"].z_bas == b["plafond__bas"].z_bas == 2.5  # le plafond ne bouge pas
    # le bord ouvert du sol haut est fermé sur toute la largeur du passage, du sol bas jusque sous le sol haut
    (haut,) = [v for i, v in b.items() if i.startswith("contremarche__haut") and i.endswith("_haut")]
    x0, x1, y0, y1 = _etendue(haut)
    assert abs(x0 - 1.0) < 0.011 and abs(x1 - 3.0) < 0.011 and haut.z_bas == 0.0 and 0.31 < haut.z_haut < 0.32
    assert haut.materiau == "menuiserie_blanche" and y0 >= 3.05 - 1e-6  # sous le bord du sol haut, pas devant
    # deux montées de 16 cm : UNE marche, dans la pièce basse, profonde de 28 cm, son dessus dans le sol de la pièce haute
    (marche,) = [v for i, v in b.items() if i.startswith("marche__")]
    x0, x1, y0, y1 = _etendue(marche)
    assert marche.categorie == "sol" and marche.element == "haut" and abs(marche.z_haut - 0.16) < 1e-9
    assert abs(y1 - 3.05) < 1e-6 and abs((y1 - y0) - GIRONS[0]) < 1e-6 and abs(x0 - 1.0) < 0.011 and abs(x1 - 3.0) < 0.011
    (bloc,) = [v for i, v in b.items() if i.startswith("contremarche__haut") and not i.endswith("_haut")]
    assert bloc.contour == marche.contour and bloc.z_bas == 0.0 and bloc.z_haut == marche.z_bas
    # le bloc de la marche couvre la fente entre les deux sols : rien d'autre à boucher là
    assert not [i for i in b if i.startswith("joint_sol__")]


def test_une_seule_marche_de_haut():
    """Une pièce plus haute d'UNE marche : pas de marche devant (le bord du sol haut fait la montée), et la fente entre les
    deux sols, au pied de la contremarche, prend le sol de la pièce BASSE, à sa hauteur."""
    b = _briques(_deux_pieces(niveau=0.16))
    assert not [i for i in b if i.startswith("marche__")]
    (haut,) = [v for i, v in b.items() if i.startswith("contremarche__haut")]
    assert haut.z_bas == 0.0 and 0.15 < haut.z_haut < 0.16
    joints = [v for i, v in b.items() if i.startswith("joint_sol__")]
    assert joints and all(j.element == "bas" and j.z_bas == 0.0 for j in joints)


def test_trois_marches():
    b = _briques(_deux_pieces(niveau=0.48))
    marches = sorted((v for i, v in b.items() if i.startswith("marche__")), key=lambda v: v.z_haut)
    assert [round(m.z_haut, 3) for m in marches] == [0.16, 0.32]
    # la plus basse est la plus avancée dans la pièce basse ; elles ne se chevauchent pas
    assert abs(_etendue(marches[0])[3] - _etendue(marches[1])[2]) < 1e-6 and abs(_etendue(marches[1])[3] - 3.05) < 1e-6


def test_une_marche_ne_passe_pas_devant_une_porte():
    """Une cloison dans la pièce basse, au bord du passage, avec une porte : la marche se raccourcit pour ne pas passer
    devant ; si même la plus courte gêne, il n'y a pas de marche (le bord reste fermé par sa contremarche)."""
    def avec(largeur):
        porte = {"id": "P", "type": "porte", "mur": "M6", "position": 0.2, "largeur": largeur, "hauteur": 2.04, "allege": 0}
        return _briques(_deux_pieces(murs_en_plus=[("M6", [3.0, 2.0], [3.0, 3.0], 0.1)], ouvertures=[porte]))

    b = avec(0.6)  # la porte va de y = 2,2 à 2,8 : une marche de 28 cm (jusqu'à y = 2,77) passerait devant
    (marche,) = [v for i, v in b.items() if i.startswith("marche__")]
    assert abs((_etendue(marche)[3] - _etendue(marche)[2]) - 0.25) < 1e-6
    b = avec(0.7)  # jusqu'à y = 2,9 : même 18 cm gênent
    assert not [i for i in b if i.startswith("marche__")]
    assert [i for i in b if i.startswith("contremarche__haut") and i.endswith("_haut")]


def test_une_marche_n_entre_pas_dans_un_meuble_pose_au_sol():
    """Règle 22 (zéro collision) : une cheminée de la pièce basse au pied du passage ; la marche se raccourcit, ou n'est pas
    posée."""
    def avec(y):
        cheminee = {"id": "cheminee_1", "categorie": "cheminee", "piece": "bas", "position": [2.0, y], "face": -90.0,
                    "dimensions": [1.0, 0.4, 1.1]}
        return _briques(_deux_pieces(meubles=[cheminee]))

    b = avec(2.6)  # la cheminée va de y = 2,4 à 2,8 : 25 cm de marche tiennent derrière elle (jusqu'à y = 2,80)
    (marche,) = [v for i, v in b.items() if i.startswith("marche__")]
    assert abs((_etendue(marche)[3] - _etendue(marche)[2]) - 0.25) < 1e-6
    assert not [i for i in avec(2.75) if i.startswith("marche__")]  # jusqu'à y = 2,95 : aucune marche ne tient


def test_une_porte_entre_deux_niveaux():
    """La porte part du sol HAUT (un morceau de mur dessous), son seuil a le sol de la pièce haute, la marche est devant
    elle dans la pièce basse."""
    porte = {"id": "P", "type": "porte", "mur": "M4", "position": 1.5, "largeur": 0.9, "hauteur": 2.04, "allege": 0.32}
    b = _briques(_deux_pieces(passage=False, ouvertures=[porte]))
    assert b["M4__allege_P"].z_haut == 0.32
    seuils = [v for i, v in b.items() if i.startswith("seuil__P")]
    assert len(seuils) == 2 and all(s.element == "haut" and 0.32 < s.z_bas < 0.321 for s in seuils)
    (marche,) = [v for i, v in b.items() if i.startswith("marche__")]
    x0, x1, y0, y1 = _etendue(marche)
    assert abs(x0 - 1.5) < 1e-6 and abs(x1 - 2.4) < 1e-6 and abs(y1 - 2.95) < 1e-6 and abs(y0 - (2.95 - GIRONS[0])) < 1e-6
    assert abs(marche.z_haut - 0.16) < 1e-9
    assert not [i for i in b if i.endswith("_haut") and i.startswith("contremarche__")]  # un mur partout : rien à fermer
    # une porte restée au niveau 0 (logement mal dit) : le dessous du sol haut est fermé quand même
    b = _briques(_deux_pieces(passage=False, ouvertures=[{**porte, "allege": 0}]))
    (haut,) = [v for i, v in b.items() if i.startswith("contremarche__haut") and i.endswith("_haut")]
    assert abs(_etendue(haut)[0] - 1.5) < 0.011 and abs(_etendue(haut)[1] - 2.4) < 0.011


def test_l_habillage_suit_le_sol_de_chaque_piece():
    from moteur.habillage import plan_habille

    porte = {"id": "P", "type": "porte", "mur": "M4", "position": 1.5, "largeur": 0.9, "hauteur": 2.04, "allege": 0.32}
    baie = {"id": "B", "type": "porte_fenetre", "mur": "M2", "position": 1.0, "largeur": 1.4, "hauteur": 1.88, "allege": 0.32}
    meubles = [{"id": "cheminee_1", "categorie": "cheminee", "piece": "haut", "position": [0.2, 4.5], "face": 0.0,
                "dimensions": [1.2, 0.4, 1.1]},
               {"id": "placard_1", "categorie": "placard", "piece": "haut", "position": [3.7, 4.5], "face": 180.0,
                "dimensions": [1.8, 0.6, 2.5], "bati": True},
               {"id": "rosace_1", "categorie": "rosace", "piece": "haut", "position": [2.0, 4.5], "face": 0.0,
                "dimensions": [0.8, 0.8, 0.05], "altitude": 2.45},
               {"id": "cheminee_2", "categorie": "cheminee", "piece": "bas", "position": [0.2, 1.5], "face": 0.0,
                "dimensions": [1.2, 0.4, 1.1]}]
    plan = plan_habille(Logement.model_validate(_deux_pieces(passage=False, ouvertures=[porte, baie], meubles=meubles)))
    b = {x["id"]: x for x in plan["briques"]}
    hautes = [x for i, x in b.items() if i.startswith("plinthe__haut")]
    basses = [x for i, x in b.items() if i.startswith("plinthe__bas")]
    assert hautes and all(abs(x["z_bas"] - 0.32) < 1e-9 and abs(x["z_haut"] - 0.42) < 1e-9 for x in hautes)
    assert basses and all(x["z_bas"] == 0.0 for x in basses)
    # pas de plinthe devant la porte-fenêtre qui part du sol haut (il y a un morceau de mur dessous, mais sous le sol)
    devant = [x for x in hautes if max(y for _, y in x["contour"]) > 5.9
              and min(q[0] for q in x["contour"]) < 2.9 and max(q[0] for q in x["contour"]) > 1.8]
    assert not devant
    assert not [i for i in b if i.startswith("B__appui")]  # ni d'appui de fenêtre sous elle
    assert abs(b["sous_sol__haut"]["z_bas"] - 0.319) < 1e-9 and abs(b["sous_sol__bas"]["z_bas"] + 0.001) < 1e-9
    assert abs(b["P__battant"]["z_bas"] - 0.33) < 1e-9 and abs(b["P__montant_1"]["z_bas"] - 0.32) < 1e-9
    assert abs(b["P__chambranle_a_1"]["z_bas"] - 0.32) < 1e-9
    assert all(x["materiau"] == "menuiserie_blanche" for i, x in b.items() if i.startswith("contremarche__"))
    (marche,) = [x for i, x in b.items() if i.startswith("marche__")]
    assert marche["materiau"] == b["sol__haut"]["materiau"]
    m = {x["id"]: x for x in plan["meubles"]}
    assert m["cheminee_1"]["altitude"] == 0.32 and m["cheminee_2"]["altitude"] == 0.0
    assert m["placard_1"]["altitude"] == 0.32 and abs(m["placard_1"]["dimensions"][2] - 2.18) < 1e-9  # sous le plafond
    assert m["rosace_1"]["altitude"] == 2.45  # accrochée au plafond : elle y reste
    assert m["placard_1"]["bati"] is True and m["cheminee_1"]["bati"] is None  # Blender sait qu'un placard est bâti


def test_les_marches_lues_sur_les_photos_posent_les_niveaux():
    from moteur import lecture_photos as lp
    from moteur import niveaux

    fiche = lp.fiche_depuis_notes("1 canape gris", sol="lames", sol_marches=2)
    assert fiche["sol"]["marches"] == 2 and lp.controler(fiche, {1}) == []
    for faux in (0, 7, "2", True, 1.5):
        assert any("marches" in d for d in lp.controler({**fiche, "sol": {**fiche["sol"], "marches": faux}}, {1}))
    camera = {"x": 2.0, "y": 1.0, "z": 1.4, "cap": 90.0, "tangage": -10.0, "f": 700.0, "u0": 600.0, "v0": 400.0}
    releve = {"cameras": {"photo-01": {"piece": "haut", "camera": camera}, "photo-02": {"piece": "bas", "camera": camera},
                          "photo-03": {"camera": camera}}}
    sans = {"sol": {"famille": "lames", "uniforme": True}}
    porte = {"id": "P", "type": "porte", "mur": "M5", "position": 0.05, "largeur": 0.8, "hauteur": 2.04, "allege": 0}
    baie = {"id": "B", "type": "porte_fenetre", "mur": "M2", "position": 1.0, "largeur": 1.4, "hauteur": 2.2, "allege": 0}
    fenetre = {"id": "F", "type": "fenetre", "mur": "M2", "position": 2.8, "largeur": 0.9, "hauteur": 1.2, "allege": 0.9}
    en_bas = {"id": "Q", "type": "porte_fenetre", "mur": "M0", "position": 1.0, "largeur": 1.4, "hauteur": 2.2, "allege": 0}
    logement = _deux_pieces(niveau=0, ouvertures=[porte, baie, fenetre, en_bas])
    # la pièce d'une photo est celle qu'elle montre ; sans elle, celle où se tient l'appareil (ici « bas », qui ne dit rien)
    lus = niveaux.marches_lues({"photos": {"photo-01": fiche, "photo-02": sans, "photo-03": sans}}, releve, logement)
    assert lus == {"haut": 2}
    journal = []
    assert niveaux.poser_les_niveaux(logement, lus, journal=journal.append) == 1
    pieces = {p["id"]: p for p in logement["pieces"]}
    o = {x["id"]: x for x in logement["ouvertures"]}
    assert pieces["haut"]["niveau"] == 0.32 and "niveau" not in pieces["bas"]
    assert (o["P"]["allege"], o["P"]["hauteur"]) == (0.32, 2.04)  # la porte monte avec le sol haut, à sa hauteur
    assert (o["B"]["allege"], o["B"]["hauteur"]) == (0.32, 1.88)  # la porte-fenêtre garde son haut
    assert (o["F"]["allege"], o["Q"]["allege"]) == (0.9, 0)  # une fenêtre, et une baie de la pièce basse : inchangées
    assert "marches" in o["B"]["source"] and any("une marche" in l for l in journal)
    Logement.model_validate(logement)
    encore = copy.deepcopy(logement)
    niveaux.poser_les_niveaux(encore, lus, journal=lambda *_: None)
    assert encore == logement  # refaire le calcul ne change rien
    # rien de lu : rien n'est touché
    plat = _deux_pieces(niveau=0, ouvertures=[porte, baie])
    avant = copy.deepcopy(plat)
    assert niveaux.poser_les_niveaux(plat, {}, journal=journal.append) == 0 and plat == avant


def test_l_appareil_d_une_photo_se_tient_sur_le_sol_de_sa_piece():
    """(12/12/2026) La hauteur d'un appareil se compte depuis le sol de SA pièce : pour regarder la maquette (vues rendues,
    juge, réglage des sols), il monte avec ce sol ; la fiche calée, qui sert aux mesures, n'est pas touchée."""
    from moteur import appareil_libre, niveaux

    logement = _deux_pieces()
    cam = lambda y, cap: {"x": 2.0, "y": y, "z": 1.2, "cap": cap, "tangage": -10.0, "f": 700.0, "u0": 600.0, "v0": 400.0}
    calee = {"cameras": {"en_haut": {"piece": "haut", "largeur": 1200, "hauteur": 800, "camera": cam(5.0, -90.0)},
                         "en_bas": {"piece": "haut", "largeur": 1200, "hauteur": 800, "camera": cam(1.0, 90.0)}}}
    avant = copy.deepcopy(calee)
    rendue, _ = appareil_libre.liberer_la_fiche(calee, logement)
    assert niveaux.monter_les_appareils(rendue, logement) == {"en_haut": 0.32}
    assert rendue["cameras"]["en_haut"]["camera"]["z"] == 1.52 and rendue["cameras"]["en_haut"]["niveau_du_sol"] == 0.32
    assert rendue["cameras"]["en_bas"]["camera"]["z"] == 1.2 and "niveau_du_sol" not in rendue["cameras"]["en_bas"]
    assert calee == avant  # la fiche calée n'est pas touchée
    assert niveaux.monter_les_appareils(rendue, logement) == {}  # jamais monté deux fois
    assert niveaux.monter_les_appareils(copy.deepcopy(calee), _deux_pieces(niveau=0)) == {}  # logement plat : rien


def test_le_sol_d_une_piece_surelevee_se_cherche_a_sa_hauteur():
    """Le juge, le réglage des sols et le relief des parquets cherchent le sol là où la maquette le pose : celui d'une pièce
    surélevée à sa hauteur, les autres à 0 ; dans un logement plat, rien ne change (−z / dz)."""
    import numpy as np

    from moteur import niveaux
    from moteur.calibrage_sols import sol_vu
    from moteur.note_d_ensemble import carte_du_fond

    dx, dy, dz = np.array([0.0, 0.0, 0.0, 0.3]), np.array([1.0, 1.0, -1.0, 1.0]), np.array([-0.4, -1.5, -0.5, 0.2])
    plat = niveaux.toucher_le_sol(_deux_pieces(niveau=0), 2.0, 2.0, 1.2, dx, dy, dz)
    assert np.allclose(plat[:3], -1.2 / dz[:3]) and np.isinf(plat[3])
    haut = niveaux.toucher_le_sol(_deux_pieces(), 2.0, 2.0, 1.2, dx, dy, dz)
    assert np.isclose(haut[0], (0.32 - 1.2) / -0.4)  # ce regard atteint la pièce haute : il touche son sol, à 32 cm
    assert np.allclose(haut[1:3], plat[1:3]) and np.isinf(haut[3])  # ceux-ci restent dans la pièce basse
    # depuis la pièce haute, l'appareil monté avec son sol voit le sol exactement là où il le voyait dans le logement plat
    cam_plat = [2.0, 5.5, 1.2, -90.0, -20.0, 700.0, 600.0, 400.0]
    cam_haut = [2.0, 5.5, 1.52, -90.0, -20.0, 700.0, 600.0, 400.0]
    ferme = lambda niveau: _deux_pieces(niveau=niveau, passage=False)
    sol_plat = carte_du_fond(ferme(0), cam_plat, 1200, 800) == -2
    sol_haut = carte_du_fond(ferme(0.32), cam_haut, 1200, 800) == -2
    assert sol_plat.sum() > 100 and (sol_plat == sol_haut).all()
    a, b = sol_vu(ferme(0), cam_plat, 1200, 800), sol_vu(ferme(0.32), cam_haut, 1200, 800)
    assert all(np.allclose(u, v) for u, v in zip(a, b))  # mêmes points du plan
    # un meuble de la pièce haute est jugé là où la maquette le pose : monté avec son sol
    from moteur import fidelite_photos as fp
    meuble = {"id": "c", "categorie": "cheminee", "piece": "haut", "position": [2.0, 5.8], "face": -90.0,
              "dimensions": [1.2, 0.3, 1.1], "altitude": 0.0}
    points = {e["id"]: e["points"] for e in fp.elements_de_la_maquette({**_deux_pieces(), "meubles": [meuble]})}
    assert np.isclose(points["c"][:, 2].min(), 0.32) and np.isclose(points["c"][:, 2].max(), 1.42)
    points = {e["id"]: e["points"] for e in fp.elements_de_la_maquette({**_deux_pieces(niveau=0), "meubles": [meuble]})}
    assert np.isclose(points["c"][:, 2].min(), 0.0)
