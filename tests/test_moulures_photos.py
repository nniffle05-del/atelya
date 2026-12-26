"""LES MOULURES LUES SUR LES PHOTOS (moteur/moulures_photos.py, outils/lecture_photos/preparer_moulures.py, 26/12/2026)."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import moulures_photos as mp
from moteur.habillage import plan_habille
from moteur.logement import Logement
from test_habillage import _piece_simple

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "lecture_photos"))
import poser_moulures_lues  # noqa: E402
import preparer_moulures as pm  # noqa: E402

PROFIL = {"traits": [{"forme": "droit", "long": 0, "avance": 20}, {"forme": "droit", "long": 40, "avance": 0}, {"forme": "droit", "long": 0, "avance": 40},
                     {"forme": "droit", "long": 60, "avance": 0}], "hauteur": 0.10, "avancee": 0.06}
PLINTHE = {"famille": "doucine", "hauteur": 0.12, "avancee": 0.016}
APPAREIL = {"x": 0.6, "y": 0.5, "z": 1.5, "cap": 35.0, "tangage": 6.0, "f": 700.0, "u0": 603.0, "v0": 402.0}


def _logement(**piece) -> dict:
    donnees = _piece_simple().model_dump(by_alias=True, mode="json")
    donnees["pieces"][0].update(piece)
    return donnees


def _lecture(**piece) -> dict:
    return {"format": mp.FORMAT, "pieces": {"sejour": piece}}


def test_la_lecture_pose_les_moulures_vues_et_dit_d_ou_elles_viennent():
    lecture = _lecture(corniche={"choix": "moulure", "profil": PROFIL, "photos": ["photo-01", "photo-03"], "confiance": 0.8, "note": "deux ressauts"},
                       plinthes={"choix": "bois", "profil": PLINTHE},
                       moulures=[{"sorte": "rosace", "famille": "feuillage", "diametre": 0.7, "photos": ["photo-01"]}])
    assert mp.controler(lecture, _logement()) == []
    logement, poses = mp.appliquer(_logement(), lecture)
    p = logement["pieces"][0]
    assert p["corniche"]["statut"] == "estime" and p["corniche"]["source"] == "photos (photo-01, photo-03)" and p["corniche"]["confiance"] == 0.8
    assert p["moulures"][0]["source"] == "photos (photo-01)" and [q["quoi"] for q in poses] == ["corniche", "plinthes", "rosace"]
    ids = {m["id"].split("__")[0] for m in plan_habille(Logement.model_validate(logement))["moulures"]}
    assert ids == {"corniche", "plinthe", "rosace"}


def _traits(*traits) -> list[dict]:
    return [{"forme": f, "long": long, "avance": avance} for f, long, avance in traits]


def test_une_corniche_qui_pend_du_plafond_se_lit_et_une_coupe_impossible_se_dit():
    pend = {"traits": _traits(("droit", 0, 8), ("droit", 20, 0), ("creux", 88, 70), ("creux", -34, 40), ("droit", -16, 14), ("droit", 62, 23)), "hauteur": 0.14, "avancee": 0.15}
    lecture = _lecture(corniche={"choix": "moulure", "profil": pend, "photos": ["photo-02"]})
    assert mp.controler(lecture, _logement()) == []
    logement, _ = mp.appliquer(_logement(), lecture)
    corniche = next(m for m in plan_habille(Logement.model_validate(logement))["moulures"] if m["id"].startswith("corniche"))
    assert corniche["categorie"] == "plafond"
    croise = {**pend, "traits": _traits(("droit", 0, 10), ("droit", 20, 0), ("creux", 60, 40), ("droit", -90, -48), ("droit", 0, 98), ("droit", 95, 0))}
    trop_haut = {**pend, "traits": pend["traits"][:-1]}  # il lui manque de remonter jusqu'au plafond
    for profil, mot in ((croise, "se croisent"), (trop_haut, "finir au plafond")):
        defauts = mp.controler(_lecture(corniche={"choix": "moulure", "profil": profil}), _logement())
        assert len(defauts) == 1 and mot in defauts[0]


def test_ce_qu_une_personne_a_choisi_n_est_jamais_remplace():
    a_la_main = {"choix": "simple", "statut": "mesure", "source": "verification"}
    logement, _ = mp.appliquer(_logement(corniche=a_la_main), _lecture(corniche={"choix": "moulure", "profil": PROFIL}))
    assert logement["pieces"][0]["corniche"] == a_la_main


def test_le_profil_vu_dans_une_piece_sert_aux_autres_sans_que_ce_soit_cache():
    donnees = _logement()
    donnees["pieces"][0]["contour"] = [[0, 0], [2, 0], [2, 3], [0, 3]]
    vue = {"statut": "estime", "source": "photos (photo-05)"}
    donnees["pieces"] += [{**donnees["pieces"][0], "id": "chambre", "nom": "Chambre", "corniche": {"choix": "moulure", **vue}},
                          {**donnees["pieces"][0], "id": "sdb", "nom": "Salle de bains", "corniche": {"choix": "aucune", **vue}}]
    logement, _ = mp.appliquer(donnees, _lecture(corniche={"choix": "moulure", "profil": PROFIL}, plinthes={"choix": "bois", "profil": PLINTHE}))
    chambre, sdb = logement["pieces"][1:]
    assert chambre["corniche"]["profil"]["traits"] and chambre["corniche"]["source"] == "photos (photo-05) ; profil supposé, comme Séjour"
    assert chambre["plinthes"]["profil"]["famille"] == "doucine" and "supposé" in chambre["plinthes"]["source"]
    assert "profil" not in sdb["corniche"] and not (sdb.get("plinthes") or {}).get("profil")  # rien vu là ; le sol d'une salle de bains est carrelé


@pytest.mark.parametrize("dit, mot", [({"corniche": {"choix": "rococo"}}, "corniche"), ({"corniche": {"choix": "moulure", "profil": {"hauteur": 0.1}}}, "avancee"),
                                      ({"plinthe": {"choix": "bois"}}, "inconnu"), ({"moulures": [{"sorte": "guirlande"}]}, "moulure 1")])
def test_une_lecture_mal_ecrite_est_dite(dit, mot):
    defauts = mp.controler(_lecture(**dit), _logement())
    assert defauts and any(mot in d for d in defauts)
    assert mp.controler({"format": mp.FORMAT, "pieces": {"grenier": {}}}, _logement()) == ["grenier : pièce inconnue du logement"]


def _nommee(**autres) -> dict:
    """Une corniche dont on a nommé les lignes : le bas, le nez du premier ressaut, l'arrivée au plafond."""
    bouts = ("mur", "nez", None, "plafond")
    traits = [{**t, **({"au_bout": b} if b else {})} for t, b in zip(PROFIL["traits"], bouts)]
    return {"choix": "moulure", "profil": {**PROFIL, "traits": traits}, "lignes": {"photo-01 cote 1": {"mur": -10.0, "nez": -8.0, "plafond": 6.0}},
            "coins": {"photo-01 angle 2": {"bord": 512.5, "points": {"nez": [500.0, 210.5]}}}, **autres}


def test_les_lignes_nommees_disent_ou_finissent_les_traits_sans_entrer_dans_le_logement():
    lecture = _lecture(corniche=_nommee())
    assert mp.controler(lecture, _logement()) == []
    corniche = mp.appliquer(_logement(), lecture)[0]["pieces"][0]["corniche"]
    assert not {"lignes", "coins", "comme", "mesure"} & set(corniche) and all(set(t) == {"forme", "long", "avance"} for t in corniche["profil"]["traits"])


@pytest.mark.parametrize("autres, mot", [
    ({"lignes": {"photo-01 cote 1": {"mur": -10.0, "nez": -8.0, "plafond": 6.0, "filet": -9.0}}}, "« filet » est relevée mais ne finit aucun trait"),
    ({"lignes": {"photo-01 cote 1": {"mur": -10.0, "plafond": 6.0}}, "coins": {}}, "« nez » finit un trait mais n'est relevée nulle part"),
    ({"lignes": {"photo-01 cote 1": {"mur": -10.0, "nez": -10.1, "plafond": 6.0}}}, "sont la même ligne"),
    ({"lignes": {"photo-01 cote 1": {"mur": -10.0, "nez": -8.0, "plafond": 640}}}, "des centimètres depuis l'angle"),
    ({"coins": {"photo-01 angle 2": {"bord": 512.5, "points": {"nez": 500.0}}}}, "deux pixels"),
    ({"profil": PROFIL}, "aucun trait ne dit où il finit"),
    ({"profil": {**PROFIL, "traits": [{**t, "au_bout": "nez"} for t in PROFIL["traits"]]}}, "« nez » finit deux traits"),
    ({"profil": None, "comme": "chambre"}, "n'a pas de profil à donner")])
def test_une_ligne_mal_nommee_est_dite(autres, mot):
    defauts = mp.controler(_lecture(corniche={k: v for k, v in _nommee(**autres).items() if v is not None}), _logement())
    assert any(mot in d for d in defauts), defauts


def test_une_ligne_de_travers_se_donne_par_deux_points_de_la_photo():
    """Quand la fiche d'une photo est fausse, sa bande dépliée est de travers : l'œil y dit deux points de la ligne, et rien ne se lit plus en centimètres."""
    deux = {"mur": [[210.0, 300.0], [690.0, 285.5]], "nez": [[212.0, 262.0], [688.0, 250.0]], "plafond": [[215.0, 180.0], [680.0, 170.0]]}
    assert mp.controler(_lecture(corniche=_nommee(lignes={"photo-01 cote 1": deux}, coins={})), _logement()) == []
    court = {**deux, "nez": [[212.0, 262.0], [224.0, 262.0]]}
    assert any("à 20 pixels au moins" in d for d in mp.controler(_lecture(corniche=_nommee(lignes={"photo-01 cote 1": court}, coins={})), _logement()))
    cotes, photo = pm.cotes_des_pieces(_logement())["sejour"], pm.Vue("photo-01", np.zeros((804, 1206, 3), np.uint8), pm.camera_depuis_dict(APPAREIL))
    (vue, cachee), _ = pm.relevees("sejour", {"lignes": {"photo-01 cote 1": deux, "photo-01 cote 3": deux}}, cotes, [photo], [], True)
    assert vue.lignes["nez"] == ((212.0, 262.0), (688.0, 250.0)) and vue.bouts and cachee.bouts is None  # (d'après sa fiche, la photo ne montre pas le côté 3)
    with pytest.raises(ValueError, match="ne montre pas ce côté"):
        pm.relevees("sejour", {"lignes": {"photo-01 cote 3": {"mur": -10.0}}}, cotes, [photo], [], True)


def test_les_seuls_murs_qui_portent_la_corniche_se_disent_par_leur_numero():
    """Un logement refait : la corniche ne court que sur les murs anciens. L'œil lit les numéros sur les images ; le logement garde des points du plan."""
    cotes = pm.cotes_des_pieces(_logement())
    a, b, c, d = (tuple(float(x) for x in q.a) for q in cotes["sejour"])
    for numeros, suites in (([3, 0], [[d, a, b]]), ([0, 2], [[a, b], [c, d]]), ([2], [[c, d]]), ([0, 1, 2, 3], None)):
        lecture = _lecture(corniche={"choix": "moulure", "profil": PROFIL, "murs": numeros})
        assert mp.controler(lecture, _logement()) == [] and pm.murs_en_points(lecture, cotes) == []
        dite = lecture["pieces"]["sejour"]["corniche"]
        assert (dite.get("murs") and [[tuple(p) for p in q] for q in dite["murs"]]) == suites and pm.qui_la_portent(cotes["sejour"], dite) == set(numeros)
        assert mp.controler(lecture, _logement()) == []  # (en points aussi)
        posees = [m for m in plan_habille(Logement.model_validate(mp.appliquer(_logement(), lecture)[0]))["moulures"] if m["id"].startswith("corniche")]
        assert len(posees) == (len(suites) if suites else 1)
    faux = pm.murs_en_points(_lecture(corniche={"choix": "moulure", "profil": PROFIL, "murs": [1, 7]}), cotes)
    assert faux == ["sejour, corniche : « murs » : pas de côté 7 dans cette pièce"]


@pytest.mark.parametrize("autres, mot", [({"vues": None}, "la liste des photos où on la voit"), ({"vues": [{"photo": "photo-01", "centre": [640]}]}, "deux points, [x, y]"),
                                         ({"vues": [{"photo": "photo-01", "centre": [640, 90], "bord": [700, 95], "cache": [[[1, 2], [3, 4]]]}]}, "au moins trois points")])
def test_la_place_d_une_rosace_mal_dite_est_dite(autres, mot):
    bonne = {"sorte": "rosace", "a_relever": True, "vues": [{"photo": "photo-01", "centre": [640, 90], "bord": [700, 95], "cache": []}]}
    assert mp.controler(_lecture(moulures=[bonne]), _logement()) == []
    defauts = mp.controler(_lecture(moulures=[{**bonne, **autres}]), _logement())
    assert len(defauts) == 1 and mot in defauts[0]


def test_la_meme_moulure_dans_deux_pieces_se_dit_une_fois():
    donnees = _logement()
    donnees["pieces"].append({**donnees["pieces"][0], "id": "chambre", "nom": "Chambre"})
    d_ici = {"photo-05 cote 7": {"mur": -10.2, "nez": -8.1, "plafond": 5.8}}
    lecture = {"format": mp.FORMAT, "pieces": {"sejour": {"corniche": _nommee(photos=["photo-01"])}, "chambre": {"corniche": {"comme": "sejour", "lignes": d_ici, "photos": ["photo-05"]}}}}
    entiere = mp.completer(lecture)["pieces"]["chambre"]["corniche"]
    assert entiere["profil"] == lecture["pieces"]["sejour"]["corniche"]["profil"] and entiere["lignes"] == d_ici and "coins" not in entiere
    assert "profil" not in lecture["pieces"]["chambre"]["corniche"]  # (ce qu'on lui donne n'est pas changé)
    assert mp.controler(lecture, donnees) == []
    sejour, chambre = mp.appliquer(donnees, lecture)[0]["pieces"]
    assert chambre["corniche"]["profil"] == sejour["corniche"]["profil"] and chambre["corniche"]["source"] == "photos (photo-05)"


def _dessin(cote: pm.Cote, cam, points) -> np.ndarray:
    """Une « photo » : le trait noir de chaque (écart au mur, hauteur) donné, tout le long de ce mur."""
    image = np.full((804, 1206, 3), 210, np.uint8)
    v = pm.Vue("x", image, cam)
    for ecart, z in points:
        uv, _ = v.projeter(cote.point(np.array([0.3, cote.longueur - 0.3]), ecart, z))
        cv2.line(image, *(tuple(int(round(c * 16)) for c in p) for p in uv), (20, 20, 20), 2, cv2.LINE_AA, 4)
    return image


@pytest.mark.parametrize("rang", [1, 2])
def test_une_arete_de_corniche_est_une_ligne_droite_sur_l_angle_deplie(rang):
    """Une arête couchée le long du mur tombe partout à la même hauteur de l'angle déplié, là où le calcul la met."""
    cote, cam = pm.cotes_des_pieces(_logement())["sejour"][rang], pm.camera_depuis_dict(APPAREIL)
    points = [(0.0, 2.40), (0.02, 2.40), (0.06, 2.44), (0.10, 2.50)]
    v = pm.Vue("photo-01", _dessin(cote, cam, points), cam)
    morceau = pm.bandes_vues(v, cote, [], True)
    assert morceau is not None and morceau["s1"] - morceau["s0"] >= pm.VISIBLE_MIN
    vue, k = pm.deplier(v, cote, morceau, True)
    clair = pm.mediane(vue)[:, 0].mean(1)
    for ecart, z in points:
        t = pm.sur_l_angle_deplie(v, cote, ecart, z, True)
        y = int(round((pm.HAUT[0] - t) * k))
        assert clair[max(0, y - 3):y + 4].min() < 150, (ecart, z, t)
    assert pm.sur_l_angle_deplie(v, cote, 0.0, 2.40, True) == pytest.approx(-0.10) and pm.sur_l_angle_deplie(v, cote, 0.10, 2.50, True) == pytest.approx(0.10)
    assert pm.sur_l_angle_deplie(v, cote, 0.0, 0.12, False) == pytest.approx(0.12) and pm.sur_l_angle_deplie(v, cote, 0.016, 0.0, False) == pytest.approx(-0.016)


def test_les_autres_moulures_se_controlent_sur_la_photo():
    """Un cadre au mur, une rosace : leurs arêtes tombent sur la photo là où le logement les met ; rien de ce qu'un mur cache."""
    cam = pm.camera_depuis_dict({**APPAREIL, "tangage": 14.0})
    v = pm.Vue("photo-01", np.full((804, 1206, 3), 210, np.uint8), cam)
    dit = {"statut": "estime", "source": "photo"}
    logement = Logement.model_validate(_logement(moulures=[
        {"sorte": "cadres", "bas": 1.2, "haut": 2.0, "largeur": 0.6, "de": [4, 2.12], "a": [4, 3], "profil": {"famille": "plate", "hauteur": 0.03, "avancee": 0.01}, **dit},
        {"sorte": "rosace", "famille": "anneaux", "diametre": 0.6, "epaisseur": 0.04, "centre": [2.6, 1.9], **dit}]))
    construites = plan_habille(logement)["moulures"]
    cadre, rosace = ([m for m in construites if m["id"].startswith(debut)] for debut in ("moulure__", "rosace__"))
    traits = pm.sur_la_photo(v, cadre, []).reshape(-1, 2)
    y0, y1 = (f(p[1] for p in cadre[0]["sommets"]) for f in (min, max))
    coins = v.projeter(np.array([[4.0, y, z] for y in (y0, y1) for z in (1.2, 2.0)]))[0]
    assert traits.min(0) == pytest.approx(coins.min(0), abs=6) and traits.max(0) == pytest.approx(coins.max(0), abs=6)
    traits = pm.sur_la_photo(v, rosace, []).reshape(-1, 2)
    angles = np.radians(np.arange(0, 360, 5))
    bord = v.projeter(np.stack([2.6 + 0.3 * np.cos(angles), 1.9 + 0.3 * np.sin(angles), np.full(len(angles), 2.5)], -1))[0]
    assert len(traits) > 100 and traits.min(0) == pytest.approx(bord.min(0), abs=12) and traits.max(0) == pytest.approx(bord.max(0), abs=12)
    assert len(pm.moulures_sur_les_photos("sejour", construites, [v], [])) == 4  # un titre et une vue pour chacune
    ecran = [("ecran", np.array([1.5, -1.0]), np.array([1.5, 4.0]), [])]  # un mur entre l'appareil et elles
    assert len(pm.sur_la_photo(v, rosace, ecran)) == 0


def test_le_plafond_se_montre_en_entier_avec_ses_deux_regles(monkeypatch):
    """C'est là que l'œil dit où est une rosace, en pixels de la photo ; une photo qui n'en montre presque rien n'y est pas."""
    monkeypatch.setattr(pm, "graduer", lambda vue, ou, z: (vue, ou, z))
    v = pm.Vue("photo-01", np.full((804, 1206, 3), 210, np.uint8), pm.camera_depuis_dict({**APPAREIL, "tangage": 20.0}))
    (u, w), = np.round(v.projeter(np.array([[2.6, 1.9, 2.5]]))[0]).astype(int)
    v.image[w, u] = (0, 0, 255)
    bas = pm.Vue("photo-02", v.image, pm.camera_depuis_dict({**APPAREIL, "tangage": -40.0}))
    (nom, (vue, ou, z)), = pm.plafonds(_logement()["pieces"][0]["contour"], 2.5, [v, bas])
    y, x = np.unravel_index((vue[..., 2].astype(int) - vue[..., 0]).argmax(), vue.shape[:2])  # (le point rouge)
    assert nom == "photo-01" and (ou[0] + (x + 0.5) / z - 0.5, ou[1] + (y + 0.5) / z - 0.5) == pytest.approx((u, w), abs=0.6)


def test_preparer_puis_controler_une_piece(tmp_path):
    logement = _logement()
    cote, cam = pm.cotes_des_pieces(logement)["sejour"][1], pm.camera_depuis_dict(APPAREIL)
    cv2.imwrite(str(tmp_path / "photo-01.jpg"), _dessin(cote, cam, [(0.0, 2.40), (0.06, 2.50), (0.0, 0.12)]))
    fiche = {"photos": str(tmp_path), "cameras": {"photo-01": {"largeur": 1206, "hauteur": 804, "piece": "sejour", "camera": APPAREIL}}}
    for nom, contenu in (("logement", logement), ("cameras", fiche),
                         ("moulures", _lecture(corniche={"choix": "moulure", "profil": PROFIL}, plinthes={"choix": "bois", "profil": PLINTHE},
                                               moulures=[{"sorte": "cimaise", "bas": 0.9, "profil": {"famille": "cimaise", "hauteur": 0.06, "avancee": 0.03}}]))):
        (tmp_path / f"{nom}.json").write_text(json.dumps(contenu), encoding="utf-8")
    assert pm.pieces_photographiees(logement, fiche) == ["sejour"]
    liste = pm.preparer(tmp_path / "logement.json", tmp_path / "cameras.json", tmp_path / "a-lire")
    assert liste[0]["piece"] == "sejour" and {"sejour-haut-1.jpg", "sejour-haut-coin-1.jpg", "sejour-bas-1.jpg"} <= set(liste[0]["images"])
    assert all((tmp_path / "a-lire" / i).is_file() for i in liste[0]["images"])
    assert "hauteur" in json.loads((tmp_path / "a-lire" / "liste.json").read_text(encoding="utf-8"))["consigne"]
    assert pm.controle(tmp_path / "logement.json", tmp_path / "cameras.json", tmp_path / "moulures.json", tmp_path / "controle") == 0
    assert (tmp_path / "controle" / "sejour-haut-controle-1.jpg").is_file() and (tmp_path / "controle" / "sejour-moulures-controle.jpg").is_file()
    logement, poses = poser_moulures_lues.poser(logement, tmp_path / "moulures.json", journal=lambda *_: None)
    assert len(poses) == 3 and logement["pieces"][0]["corniche"]["profil"]["hauteur"] == 0.10
