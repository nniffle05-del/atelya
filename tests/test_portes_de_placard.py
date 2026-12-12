"""LES PORTES DE PLACARD prises dans un mur, que le plan ne dessine pas (12/12/2026 ; NT, après son regard sur la base :
« mettre les placards bâtis et les portes de placard dans la base, mais à condition que ça soit bien maîtrisé »).
1. La lecture d'une photo dit « porte … porte de placard » : c'est la seule porte qu'Atelya pose d'après une photo.
2. Elle n'est posée que là où le plan n'a ni porte ni placard (sinon c'est celle du plan), sur la face de mur la plus proche,
   sans glisser de plus de 50 cm ; elle est posée avant les autres objets du mur, qui se rangent à côté d'elle.
3. Elle est de la base, et n'y reste que bien maîtrisée (dans une pièce, contre un mur, sans collision)."""
from pathlib import Path

from moteur import equipements as eq
from moteur.logement import Logement

RACINE = Path(__file__).resolve().parents[1]


def logement(pieces_en_plus=()) -> dict:
    """Deux pièces de 4 × 3 m côte à côte, un mur entre elles (percé d'une porte, de y = 0,2 à 1,0), une fenêtre à l'ouest
    (de y = 0,9 à 2,1, appui à 0,95 m)."""
    mur = lambda i, a, b, ep=0.2: {"id": i, "debut": a, "fin": b, "epaisseur": ep, "statut": "mesure", "source": "essai"}
    return {
        "schema": "logement/0.1", "projet_id": "essai", "unites": "m", "hauteur_sous_plafond": 2.5,
        "murs": [mur("sud", [-0.1, -0.1], [8.2, -0.1]), mur("nord", [-0.1, 3.1], [8.2, 3.1]), mur("ouest", [-0.1, -0.1], [-0.1, 3.1]),
                 mur("est", [8.2, -0.1], [8.2, 3.1]), mur("milieu", [4.05, -0.1], [4.05, 3.1], 0.1)],
        "ouvertures": [
            {"id": "porte", "type": "porte", "mur": "milieu", "position": 0.3, "largeur": 0.8, "hauteur": 2.04, "statut": "mesure", "source": "essai"},
            {"id": "fenetre", "type": "fenetre", "mur": "ouest", "position": 1.0, "largeur": 1.2, "hauteur": 1.3, "allege": 0.95,
             "statut": "mesure", "source": "essai"}],
        "pieces": [{"id": "sejour", "nom": "Séjour", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]], "statut": "mesure", "source": "essai"},
                   {"id": "cuisine", "nom": "Cuisine", "contour": [[4.1, 0], [8.1, 0], [8.1, 3], [4.1, 3]], "statut": "mesure", "source": "essai"},
                   *pieces_en_plus],
        "meubles": [],
    }


def vue(point, piece: str = "sejour", sorte: str = "porte_de_placard", **k) -> dict:
    return {"lu": "porte", "sorte": sorte, "photo": 0, "dit": "blanche, étroite, porte de placard", "poids": 1000.0, "note": 0.6,
            "couleur": eq.COULEURS["blanche"], "couleur_vue": None, "piece": piece, "point": list(point), "bas": 0.03, "haut": 2.0,
            "largeur": 0.62, **k}


def test_seule_une_porte_dite_de_placard_est_un_equipement():
    assert eq.preciser("porte", "blanche, étroite, porte de placard") == "porte_de_placard"
    assert eq.preciser("porte", "porte de PLACARD à fleur du mur") == "porte_de_placard"
    assert eq.preciser("porte", "blanche") is None and eq.preciser("porte", None) is None and eq.preciser("porte", "porte d'entrée") is None
    assert "porte" not in eq.SORTES_LUES  # une porte ordinaire est une ouverture du plan : elle n'est jamais posée d'après une photo
    from moteur import lecture_photos as lp

    fiche = lp.fiche_depuis_notes("1 porte blanche, étroite, porte de placard ; 2 porte blanche")
    assert lp.controler(fiche, {1, 2}) == []
    assert [o["sorte"] for o in fiche["objets"].values()] == ["porte", "porte"]  # elle reste une « porte » pour la lecture et pour le juge


def test_elle_est_posee_contre_le_mur_le_plus_proche_du_sol_a_sa_hauteur():
    lg = logement()
    r = eq.poser([vue([2.0, 2.8])], lg, [])
    assert r["non_poses"] == [] and len(r["meubles"]) == 1
    m = r["meubles"][0]
    assert m["categorie"] == "porte_de_placard" and m["id"] == "porte_de_placard_lu_1" and m["piece"] == "sejour" and m["bati"] is True
    assert m["dimensions"] == [0.62, 0.04, 1.97] and m["altitude"] == 0.0  # sa largeur et sa hauteur mesurées, dans les bornes d'une porte
    assert abs(m["position"][0] - 2.0) < 0.01 and abs(m["position"][1] - (3.0 - 0.01 - 0.02)) < 0.01 and abs(m["face"] + 90.0) < 0.5
    assert m["couleur"] == list(eq.COULEURS["blanche"]) and "placard" in m["description"]
    Logement.model_validate({**lg, "meubles": [m]})  # le format connaît cette sorte
    # mesurée trop large ou trop basse : ramenée dans les bornes d'une porte (0,35 à 1,0 m de large, 1,9 à 2,6 m de haut)
    m = eq.poser([vue([2.0, 2.8], largeur=1.6, haut=1.2)], lg, [])["meubles"][0]
    assert m["dimensions"] == [1.0, 0.04, 1.9]
    # … et jamais dans le plafond (2,5 m ici) : elle s'arrête 6 cm dessous
    m = eq.poser([vue([2.0, 2.8], largeur=0.3, haut=2.9)], lg, [])["meubles"][0]
    assert m["dimensions"] == [0.35, 0.04, 2.44] and m["altitude"] == 0.0


def test_la_ou_le_plan_a_deja_une_porte_ou_un_placard_rien_n_est_pose():
    lg = logement()
    assert eq.deja_dans_le_plan([3.9, 0.6], lg) == "la porte porte"  # devant la porte du plan
    assert eq.deja_dans_le_plan([3.8, 1.5], lg) == "la porte porte"  # à 54 cm de son bord : c'est encore elle (place juste à 30-40 cm)
    assert eq.deja_dans_le_plan([3.9, 2.2], lg) is None  # à plus d'un mètre : une autre porte
    assert eq.deja_dans_le_plan([0.1, 1.5], lg) is None  # une fenêtre n'est pas une porte
    dit = []
    r = eq.poser([vue([3.9, 0.6])], lg, [], journal=dit.append)
    assert r["meubles"] == [] and r["non_poses"] == [] and any("la porte porte" in ligne and "rien à poser" in ligne for ligne in dit)
    assert len(eq.poser([vue([3.9, 2.2])], lg, [])["meubles"]) == 1
    # un PLACARD du plan (une petite pièce dont le nom le dit, derrière le mur nord) : Atelya pose déjà ses portes
    placard = {"id": "placard_1", "nom": "Placard", "contour": [[1.0, 3.2], [2.0, 3.2], [2.0, 3.8], [1.0, 3.8]], "statut": "mesure", "source": "essai"}
    avec = logement([placard])
    assert eq.deja_dans_le_plan([1.5, 2.8], avec) == "le placard placard_1" and eq.deja_dans_le_plan([3.3, 2.8], avec) is None
    assert eq.poser([vue([1.5, 2.8])], avec, [])["meubles"] == []
    # … une grande pièce « dressing » (plus de 4 m²) est une vraie pièce, pas un placard
    dressing = {**placard, "id": "dressing_1", "nom": "Dressing", "contour": [[0.0, 3.2], [4.0, 3.2], [4.0, 5.0], [0.0, 5.0]]}
    assert eq.deja_dans_le_plan([1.5, 2.8], logement([dressing])) is None


def test_elle_ne_glisse_pas_loin_et_ne_change_pas_de_mur():
    lg = logement()
    # devant la fenêtre du mur ouest (de y = 0,9 à 2,1) : il faudrait glisser d'un mètre → pas posée, et c'est dit
    r = eq.poser([vue([0.1, 1.5])], lg, [])
    assert r["meubles"] == [] and len(r["non_poses"]) == 1 and "50 cm" in r["non_poses"][0]["raison"]
    # (un radiateur, lui, reste sous la fenêtre : la règle ne vaut que pour la porte)
    assert len(eq.poser([vue([0.1, 1.5], sorte="radiateur", bas=0.1, haut=0.7, largeur=0.9)], lg, [])["meubles"]) == 1
    # juste à côté de la fenêtre (son bord à y = 2,1) : elle glisse de 30 cm et tient
    m = eq.poser([vue([0.1, 2.2])], lg, [])["meubles"][0]
    assert abs(m["position"][0] - 0.03) < 0.01 and 2.1 + 0.05 + 0.31 - 0.01 <= m["position"][1] <= 2.7


def test_elle_est_posee_avant_les_autres_objets_du_mur():
    lg = logement()
    radiateur = vue([2.0, 2.8], sorte="radiateur", bas=0.1, haut=0.7, largeur=0.9, dit=None, couleur=None)
    r = eq.poser([radiateur, vue([2.0, 2.8])], lg, [])
    porte = next(m for m in r["meubles"] if m["categorie"] == "porte_de_placard")
    assert abs(porte["position"][0] - 2.0) < 0.01  # la porte ne bouge pas …
    for m in r["meubles"]:
        if m["categorie"] == "radiateur":  # … le radiateur se range à côté d'elle
            assert abs(m["position"][0] - 2.0) >= (0.62 + m["dimensions"][0]) / 2 - 0.01
    # une cheminée, elle, est posée d'abord : la porte ne la traverse pas
    cheminee = vue([2.0, 2.8], sorte="cheminee", bas=0.0, haut=1.1, largeur=1.3, dit=None, couleur=None)
    r = eq.poser([vue([2.0, 2.8]), cheminee], lg, [])
    c = next(m for m in r["meubles"] if m["categorie"] == "cheminee")
    assert abs(c["position"][0] - 2.0) < 0.01
    for m in r["meubles"]:
        if m["categorie"] == "porte_de_placard":
            assert abs(m["position"][0] - 2.0) >= (0.62 + c["dimensions"][0]) / 2 - 0.01


def test_elle_est_de_la_base_si_elle_est_bien_maitrisee():
    from moteur import bati, collisions
    from moteur.meubles import CATEGORIES, EQUIPEMENTS, SUR_MESURE

    lg = logement()
    m = eq.poser([vue([2.0, 2.8])], lg, [])["meubles"][0]
    assert bati.est_de_la_base(m) and bati.est_bati(m) and bati.est_a_maitriser(m) and not bati.est_un_placard_bati(m)
    assert collisions.famille(m) == "mur" and not collisions.mobile(m)
    assert "porte_de_placard" in CATEGORIES and "porte_de_placard" in EQUIPEMENTS and "porte_de_placard" in SUR_MESURE
    assert '"porte_de_placard": porte_de_placard' in (RACINE / "moteur" / "blender" / "equipements.py").read_text(encoding="utf-8")
    assert bati.defaut_d_un_placard_bati(m, lg) is None
    dehors = {**m, "id": "porte_de_placard_lu_2", "position": [9.5, 1.5]}
    au_milieu = {**m, "id": "porte_de_placard_lu_3", "position": [2.0, 1.5]}
    pose = {**lg, "meubles": [m, dehors, au_milieu]}
    ecartes = dict(bati.placards_bien_maitrises(pose))
    assert set(ecartes) == {"porte_de_placard_lu_2", "porte_de_placard_lu_3"} and [x["id"] for x in pose["meubles"]] == ["porte_de_placard_lu_1"]
    assert collisions.mesurer(pose) == []  # zéro collision (règle 22)


def test_elle_est_sur_le_mur_que_le_regard_touche_meme_pres_d_un_coin():
    """Une porte est à plat sur son mur : c'est le regard par le milieu de son rectangle qui dit lequel (app-005, photo 06 :
    d'après la profondeur, la porte du fond tombait sur le mur de la fenêtre, à 20 cm de là)."""
    from moteur import caler_photos as cp

    lg = logement()
    plan = cp.plan_du_logement(lg)
    # l'appareil au milieu du séjour regarde le mur nord (y = 3), à 2 m ; la porte va de x = 3,2 à 3,9, à 10 cm du coin est
    cam = (2.0, 1.0, 1.2, 90.0, 0.0, 600.0, 400.0, 300.0)
    boite = [400 + 600 * 1.2 / 2.0, 300 - 600 * 0.8 / 2.0, 400 + 600 * 1.9 / 2.0, 300 + 600 * 1.2 / 2.0]
    v = eq.porte_sur_son_mur(boite, cam, plan, lg)
    assert abs(v["point"][0] - 3.55) < 0.02 and abs(v["point"][1] - 2.97) < 0.02
    assert abs(v["largeur"] - 0.70) < 0.02 and abs(v["bas"]) < 0.03 and abs(v["haut"] - 2.0) < 0.03
    objets = [{"numero": 1, "sorte": "porte", "dit": "blanche, étroite, porte de placard", "boite": boite, "note": 0.6},
              {"numero": 2, "sorte": "porte", "dit": "blanche", "boite": [100, 60, 300, 660], "note": 0.6}]
    vues = eq.vues_d_une_photo(objets, cam, {}, plan, None, 1000, 800, lg, photo=0)
    assert len(vues) == 1 and vues[0]["sorte"] == "porte_de_placard" and vues[0]["piece"] == "sejour"  # la porte ordinaire passe sans un mot
    m = eq.poser(vues, lg, [])["meubles"][0]
    assert abs(m["face"] + 90.0) < 0.5 and abs(m["position"][1] - 2.97) < 0.01 and abs(m["position"][0] - 3.55) < 0.03  # sur le mur nord
    assert m["dimensions"][:2] == [0.7, 0.04] and abs(m["dimensions"][2] - 2.0) < 0.01
    # le regard passe par la porte du plan (mur du milieu, de y = 0,2 à 1,0) : c'est elle, rien à poser
    vers_l_est = (2.0, 0.6, 1.2, 0.0, 0.0, 600.0, 400.0, 300.0)
    assert eq.porte_sur_son_mur([350, 60, 450, 660], vers_l_est, plan, lg) == {"du_plan": True}
    dit = []
    vues = eq.vues_d_une_photo([{**objets[0], "boite": [350, 60, 450, 660]}], vers_l_est, {}, plan, None, 1000, 800, lg, photo=0)
    r = eq.poser(vues, lg, [], journal=dit.append)
    assert r["meubles"] == [] and r["non_poses"] == [] and any("porte du plan" in ligne for ligne in dit)
    # le regard touche la fenêtre du mur ouest : pas de porte
    vers_l_ouest = (2.0, 1.5, 1.2, 180.0, 0.0, 600.0, 400.0, 300.0)
    assert eq.porte_sur_son_mur([350, 60, 450, 660], vers_l_ouest, plan, lg) is None


def test_le_regard_touche_le_bout_du_mur_voisin_la_porte_est_sur_le_petit_mur_qui_le_prolonge():
    """(app-001, photo 07) Un mur épais s'arrête au coin ; un petit mur mince part de son bout, dans le même plan que lui. Le
    regard par le milieu de la porte touche le BOUT du mur épais : la porte est sur le petit mur, pas sur la face du mur épais."""
    from moteur import caler_photos as cp

    mur = lambda i, a, b, ep=0.2: {"id": i, "debut": a, "fin": b, "epaisseur": ep, "statut": "mesure", "source": "essai"}
    lg = {"schema": "logement/0.1", "projet_id": "essai", "unites": "m", "hauteur_sous_plafond": 2.5, "ouvertures": [], "meubles": [],
          "murs": [mur("sud", [-0.1, -0.1], [5.1, -0.1]), mur("est", [5.1, -0.1], [5.1, 3.1]), mur("ouest", [-0.1, -0.1], [-0.1, 4.5]),
                   mur("epais", [2.0, 3.18], [5.1, 3.18], 0.36),  # sa face (y = 3) regarde la pièce ; son bout est à x = 2
                   mur("petit", [2.04, 3.3], [2.04, 4.5], 0.08),  # sa face (x = 2) regarde le renfoncement
                   mur("nord", [-0.1, 4.5], [2.1, 4.5])],
          "pieces": [{"id": "sejour", "nom": "Séjour", "contour": [[0, 0], [5, 0], [5, 3], [2, 3], [2, 4.4], [0, 4.4]], "statut": "mesure",
                      "source": "essai"}]}
    plan = cp.plan_du_logement(lg)
    # l'appareil dans le renfoncement regarde vers l'est le plan x = 2, à 1,5 m ; le milieu de la porte vise y = 3,3
    cam = (0.5, 3.3, 1.2, 0.0, 0.0, 600.0, 400.0, 300.0)
    boite = [400 - 600 * 0.35 / 1.5, 300 - 600 * 0.8 / 1.5, 400 + 600 * 0.35 / 1.5, 300 + 600 * 1.2 / 1.5]
    v = eq.porte_sur_son_mur(boite, cam, plan, lg)
    assert v is not None and abs(v["point"][0] - 1.97) < 0.02 and abs(v["largeur"] - 0.70) < 0.03
    vues = eq.vues_d_une_photo([{"numero": 1, "sorte": "porte", "dit": "blanche, porte de placard", "boite": boite, "note": 0.6}], cam, {}, plan,
                               None, 1000, 800, lg, photo=0)
    m = eq.poser(vues, lg, [])["meubles"][0]
    assert abs(abs(m["face"]) - 180.0) < 0.5 and abs(m["position"][0] - 1.97) < 0.01  # sur le petit mur, tournée vers le renfoncement
    assert 3.3 + 0.35 - 0.01 <= m["position"][1] <= 3.3 + 0.35 + 0.06  # tout entière sur lui (il commence à y = 3,3)
