"""Une petite pièce se montre depuis sa porte (NT, 22/12/2026) : ce que le spectateur VOIT de chaque pièce (moteur/cinema/vu.py),
l'endroit de la porte d'où la salle de bains se voit le mieux, la porte ouverte rangée contre le mur, et l'aperçu du film."""
import math

import numpy as np

from moteur import promeneur as pm
from moteur import realisateur as rz
from moteur.cinema import apercu, controle, navigation, planificateur, regard, trajectoire, vu
from moteur.cinema.reglages import PETITE_PIECE_M2


def _logement():
    # une entrée de 1,6 × 4 m (porte palière au sud), une salle de bains de 2,6 × 1,6 m à l'ouest (porte à l'est, à 10 cm du mur
    # du sud, fenêtre au fond), un séjour à l'est (porte et fenêtre)
    murs = [{"id": "Ms", "debut": [0, 0], "fin": [9, 0], "epaisseur": 0.2}, {"id": "Mn", "debut": [0, 4], "fin": [9, 4], "epaisseur": 0.2},
            {"id": "Mo", "debut": [0, 0], "fin": [0, 4], "epaisseur": 0.2}, {"id": "Me", "debut": [9, 0], "fin": [9, 4], "epaisseur": 0.2},
            {"id": "Msdb", "debut": [2.8, 1.8], "fin": [2.8, 0], "epaisseur": 0.1}, {"id": "Mh", "debut": [0, 1.8], "fin": [2.8, 1.8], "epaisseur": 0.1},
            {"id": "Mr", "debut": [2.8, 1.8], "fin": [2.8, 4], "epaisseur": 0.1}, {"id": "Msej", "debut": [4.5, 0], "fin": [4.5, 4], "epaisseur": 0.1}]
    ouvertures = [{"id": "Pal", "type": "porte", "mur": "Ms", "position": 3.2, "largeur": 0.9, "hauteur": 2.0},
                  {"id": "Psdb", "type": "porte", "mur": "Msdb", "position": 0.8, "largeur": 0.8, "hauteur": 2.0},
                  {"id": "Psej", "type": "porte", "mur": "Msej", "position": 2.2, "largeur": 0.8, "hauteur": 2.0},
                  {"id": "Fsdb", "type": "fenetre", "mur": "Mo", "position": 0.5, "largeur": 0.7, "hauteur": 1.0, "allege": 1.1},
                  {"id": "Fsej", "type": "fenetre", "mur": "Me", "position": 1.2, "largeur": 1.6, "hauteur": 1.4, "allege": 0.9}]
    pieces = [{"id": "entree_1", "contour": [[2.85, 0.1], [4.45, 0.1], [4.45, 3.9], [2.85, 3.9]]},
              {"id": "salle_de_bain_1", "contour": [[0.1, 0.1], [2.75, 0.1], [2.75, 1.75], [0.1, 1.75]]},
              {"id": "debarras_1", "contour": [[0.1, 1.85], [2.75, 1.85], [2.75, 3.9], [0.1, 3.9]]},
              {"id": "sejour_1", "contour": [[4.55, 0.1], [8.9, 0.1], [8.9, 3.9], [4.55, 3.9]]}]
    meubles = [{"id": "baignoire", "position": [0.5, 0.95], "face": 0.0, "dimensions": [1.6, 0.75, 0.56]},
               {"id": "vasque", "position": [1.9, 1.5], "face": -90.0, "dimensions": [0.7, 0.45, 0.86]},
               {"id": "canape", "position": [6.7, 3.4], "face": -90.0, "dimensions": [2.0, 0.9, 0.8]}]
    return {"murs": murs, "ouvertures": ouvertures, "pieces": pieces, "meubles": meubles, "hauteur_sous_plafond": 2.5}


def _voir(log):
    portes = navigation.portes_ouvertes(log, {"salle_de_bain_1", "sejour_1"})
    ouvertes = {p["id"] for p in portes}
    return rz.Scene2D({**log, "ouvertures": [o for o in log["ouvertures"] if o["type"] != "porte" or o["id"] in ouvertes],
                       "meubles": log["meubles"] + navigation.battants_vus(portes)}, portes_fermees=False)


def test_ce_que_l_image_montre_de_la_piece():
    """Depuis la porte, en regardant dedans : presque toute la salle de bains, et ses deux meubles ; en lui tournant le dos, ou
    derrière le mur, rien."""
    log = _logement()
    voir = _voir(log)
    vues = vu.PiecesVues(log, voir, ["salle_de_bain_1"])
    porte = (2.9, 0.65)
    r = voir.rayons(porte)
    assert vues.sol_vu("salle_de_bain_1", r, porte, 180.0)[0].mean() > 0.6
    assert vues.objets_vus("salle_de_bain_1", r, porte, 180.0)[0].all()
    assert not vues.sol_vu("salle_de_bain_1", r, porte, 0.0)[0].any()
    derriere = (3.6, 3.0)
    assert not vues.sol_vu("salle_de_bain_1", voir.rayons(derriere), derriere, 215.0)[0].any()


def test_un_objet_bas_trop_pres_sort_de_l_image():
    """Juste au-dessus de la baignoire, la caméra ne la voit pas : elle passe sous le bord de l'image."""
    assert vu.distance_mini(1.6, -7.0, 0.56) > vu.distance_mini(1.6, -7.0, 0.9) > 0
    log = _logement()
    voir = _voir(log)
    vues = vu.PiecesVues(log, voir, ["salle_de_bain_1"])
    ici = (1.3, 0.95)
    noms = [voir.meubles[k][0]["id"] for k, _, _ in vues.objets["salle_de_bain_1"]]
    assert noms == ["baignoire", "vasque"]  # (le battant de la porte ouverte n'est pas un meuble de la pièce)
    assert not vues.objets_vus("salle_de_bain_1", voir.rayons(ici), ici, 180.0)[0][0]


def test_la_salle_de_bains_se_montre_depuis_sa_porte():
    """Le vol s'arrête à la porte de la salle de bains, la regarde, et la montre ; le séjour garde son cœur."""
    log = _logement()
    vol = pm.vol(log)
    etape = next(e for e in vol["etapes"] if e["piece"] == "salle_de_bain_1")
    assert etape["seuil"] and rz._aire(log["pieces"][1]["contour"]) <= PETITE_PIECE_M2
    assert math.dist(etape["xy"], (2.8, 0.6)) < 1.0  # à la porte, au plus un pas dedans
    assert abs((etape["cap"] - 180 + 180) % 360 - 180) < 60  # et tourné vers la pièce, pas vers l'entrée
    assert not any(e.get("seuil") for e in vol["etapes"] if e["piece"] == "sejour_1")
    c = controle.controler(log, vol)
    assert c["vu_par_piece"]["salle_de_bain_1"]["montree"] > 0.8
    assert not any(d["genre"] in ("piece_mal_montree", "traverse") for d in c["defauts"])


def _couloir():
    """Une entrée tout en longueur (1,3 × 6,9 m, porte palière au sud) : à mi-chemin, à l'ouest, une salle d'eau de 1,45 m de profondeur ;
    au bout, le séjour, porte ouverte."""
    def mur(ident, debut, fin, epaisseur=0.1):
        return {"id": ident, "debut": debut, "fin": fin, "epaisseur": epaisseur}
    murs = [mur("Ms", [0, 0], [6, 0], 0.2), mur("Mn", [0, 11], [6, 11], 0.2), mur("Mo", [0, 0], [0, 11], 0.2), mur("Me", [6, 0], [6, 11], 0.2),
            mur("Mg", [3, 0], [3, 7]), mur("Md", [4.4, 0], [4.4, 7]), mur("Mfond", [1.5, 3], [1.5, 4.7]), mur("Mb", [1.5, 3], [3, 3]),
            mur("Mh", [1.5, 4.7], [3, 4.7]), mur("Msej", [0, 7], [6, 7])]
    ouvertures = [{"id": "Pal", "type": "porte", "mur": "Ms", "position": 3.25, "largeur": 0.9, "hauteur": 2.0},
                  {"id": "Pbain", "type": "porte", "mur": "Mg", "position": 3.4, "largeur": 0.8, "hauteur": 2.0},
                  {"id": "Psej", "type": "porte", "mur": "Msej", "position": 3.3, "largeur": 0.8, "hauteur": 2.0},
                  {"id": "Fsej", "type": "fenetre", "mur": "Mn", "position": 2.2, "largeur": 1.8, "hauteur": 1.4, "allege": 0.9}]
    pieces = [{"id": "entree_1", "contour": [[3.05, 0.1], [4.35, 0.1], [4.35, 6.95], [3.05, 6.95]]},
              {"id": "salle_d_eau_1", "contour": [[1.55, 3.05], [2.95, 3.05], [2.95, 4.65], [1.55, 4.65]]},
              {"id": "sejour_1", "contour": [[0.1, 7.05], [5.9, 7.05], [5.9, 10.9], [0.1, 10.9]]}]
    vasque = {"id": "vasque", "position": [1.8, 3.8], "face": 0.0, "dimensions": [0.7, 0.45, 0.86]}
    return {"murs": murs, "ouvertures": ouvertures, "pieces": pieces, "meubles": [vasque], "hauteur_sous_plafond": 2.5}


def test_a_la_porte_la_camera_tourne_la_tete_vers_la_piece():
    """Arrêtée à la porte d'une petite pièce, la caméra regarde CETTE pièce, et pas le beau dégagement au bout du couloir (23/12/2026 :
    devant une salle d'eau d'app-001 et celle d'app-005, elle s'arrêtait sans tourner la tête ; ici, 0,7 s à l'écran au lieu de 4)."""
    log = _couloir()
    vol = pm.vol(log)
    etape = next(e for e in vol["etapes"] if e["piece"] == "salle_d_eau_1")
    f = controle.par_image(vol["trajet"])
    a_la_porte = np.hypot(f["x"] - etape["xy"][0], f["y"] - etape["xy"][1]) < 0.3
    tournee = np.abs((f["cap"] - etape["cap"] + 180) % 360 - 180) < 25
    assert etape["seuil"] and (a_la_porte & tournee).sum() / 24 > 1.3
    vue = controle.controler(log, vol)["vu_par_piece"]["salle_d_eau_1"]
    assert vue["secondes"] > 2.5 and vue["montree"] > 0.8


def test_un_arret_au_bon_passage():
    """La caméra repasse au même endroit : elle s'arrête la fois voulue. Deux pièces montrées du même endroit (deux portes côte à
    côte) : un seul arrêt, qui a le temps des deux."""
    log = _logement()
    carte = navigation.Carte(log, navigation.portes_ouvertes(log), hauteur_camera=1.6)
    bas, milieu, haut = (carte.case((3.6, y)) for y in (0.8, 2.0, 3.2))
    aller, retour = carte.chemin(bas, haut), carte.chemin(haut, bas)
    chemin = aller + retour[1:]
    rang = len(aller) - 1 + min(range(len(retour)), key=lambda k: math.dist(retour[k], milieu))
    ici = {"xy": carte.xy(chemin[rang]), "rang": rang, "cap": 180.0, "seuil": True, "part": 0.8}
    voulus = [ici | {"duree_s": 2.0}, ici | {"duree_s": 3.0, "cap": 0.0}]
    courbe, jonctions, durees, sur_place = trajectoire.courbe_du_vol(chemin, carte, voulus)
    k = sur_place.index(voulus)
    assert durees[k] == 5.0 and sum(q == voulus for q in sur_place) == 1
    parcouru = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(courbe, axis=0), axis=1))])
    assert np.linalg.norm(courbe[jonctions[k]] - np.asarray(ici["xy"])) < 0.15 and parcouru[jonctions[k]] > 2.4  # au retour


def test_une_piece_ouverte_se_montre_de_dedans():
    """Un séjour ouvert sur l'entrée par 2 m sans mur : son cœur est dedans (pas sur la limite, où la caméra regardait la pièce d'à
    côté), et le film y va et le montre. Une pièce fermée par une porte n'est pas « ouverte »."""
    log = _logement()
    mur = next(m for m in log["murs"] if m["id"] == "Msej")
    log["murs"].remove(mur)
    log["murs"] += [{**mur, "id": "Msej1", "fin": [4.5, 1.0]}, {**mur, "id": "Msej2", "debut": [4.5, 3.0]}]
    log["ouvertures"] = [o for o in log["ouvertures"] if o["id"] != "Psej"]
    carte = navigation.Carte(log, navigation.portes_ouvertes(log), hauteur_camera=1.6)
    bain, sejour = log["pieces"][1], log["pieces"][3]
    assert planificateur._ouverte(carte, bain) is None
    dedans = planificateur._ouverte(carte, sejour)
    coeur = planificateur._coeurs(carte, carte.masque_piece(sejour), False, [(4.5, 2.0)], dedans)[0]
    assert carte.xy(coeur)[0] > 4.55 + 0.4
    c = controle.controler(log, pm.vol(log))
    assert c["vu_par_piece"]["sejour_1"]["montree"] > 0.8 and c["vu_par_piece"]["sejour_1"]["secondes"] > 3
    assert not any(d["genre"] in ("piece_mal_montree", "traverse", "fin_ratee") for d in c["defauts"])


def test_une_piece_oubliee_est_un_defaut_du_film():
    """Un vol qui ne fait que traverser l'entrée : la salle de bains et le séjour manquent, et cela coûte."""
    log = _logement()
    points = [[3.6, 0.6 + 2.6 * k / 48, 1.6, 90.0, -7.0] for k in range(49)]
    vol = {"trajet": {"points": points, "images": 97}, "etapes": [], "portes_ouvertes": []}
    c = controle.controler(log, vol, budget_s=60)
    manquent = {d["piece"] for d in c["defauts"] if d["genre"] == "piece_mal_montree"}
    assert manquent == {"salle_de_bain_1", "sejour_1"}  # (ni l'entrée, ni le débarras : rien à y montrer)
    assert c["note"] <= 100 - 2 * controle.COUT_MAL_MONTREE


def test_la_porte_ouverte_se_range_contre_le_mur():
    """La porte de la salle de bains est à 10 cm du mur du sud : son battant ouvert s'y range, au lieu de couper la pièce. Un
    sens donné par quelqu'un ne se discute pas ; un meuble à cette place renvoie le battant de l'autre côté."""
    log = _logement()
    def battant(l):
        q = next(p for p in navigation.portes_ouvertes(l, {"salle_de_bain_1", "sejour_1"}) if p["id"] == "Psdb")["battant"]
        return float(np.asarray(q)[:, 1].mean())
    assert battant(log) < 0.4
    dit = _logement()
    dit["ouvertures"][1]["sens"] = {"charniere": "debut", "ouvre_vers": "droite"}
    assert battant(dit) > 0.9
    pris = _logement()
    pris["meubles"].append({"id": "seche-linge", "position": [2.3, 0.35], "face": 90.0, "dimensions": [0.6, 0.5, 0.85]})
    assert battant(pris) > 0.9


def test_la_poignee_reste_a_l_oppose_des_gonds():
    """La maquette met la poignée comme si les gonds étaient au début du mur : quand le film les met à l'autre bout, il la fait
    glisser juste là où la maquette l'aurait mise avec un sens dit."""
    from moteur import habillage
    from moteur.logement import Mur, Ouverture

    def poignee(sens):
        lu = {"statut": "mesure", "source": "cote_plan"}
        mur = Mur.model_validate(_logement()["murs"][4] | lu)
        o = Ouverture.model_validate(_logement()["ouvertures"][1] | lu | ({"sens": sens} if sens else {}))
        b = next(b for b in habillage._porte(o, mur, False) if b.id == "Psdb__poignee_1")
        return np.asarray(b.contour, float).mean(0)
    porte = next(p for p in navigation.portes_ouvertes(_logement(), {"salle_de_bain_1", "sejour_1"}) if p["id"] == "Psdb")
    voulu = poignee({"charniere": "fin", "ouvre_vers": "droite"})
    assert np.allclose((poignee(None) + np.asarray(porte["glisser_poignee"]))[1], voulu[1], atol=0.002)
    gond = np.asarray(porte["gond"])
    assert np.linalg.norm(voulu - gond) > 0.6  # loin des gonds
    dit = _logement()
    dit["ouvertures"][1]["sens"] = {"charniere": "fin", "ouvre_vers": "droite"}
    assert "glisser_poignee" not in next(p for p in navigation.portes_ouvertes(dit) if p["id"] == "Psdb")


def test_le_regard_au_loin():
    """Dans l'entrée, on regarde le point le plus loin du chemin qu'aucun mur ne cache : ici, déjà dans le séjour, par sa porte."""
    log = _logement()
    voir = _voir(log)
    chemin = np.array([[3.6, 0.6 + 0.1 * k] for k in range(23)] + [[3.6 + 0.1 * k, 2.8] for k in range(1, 30)])
    p = chemin[0]
    j = regard.au_loin(voir.rayons(tuple(p)), p, chemin, 5, len(chemin) - 1)
    assert 4.5 < chemin[j][0] < 5.0  # passé la porte (x = 4,5), mais pas plus loin : le montant cache la suite
    assert regard.au_loin(voir.rayons(tuple(p)), p, chemin, 5, 12) == 12  # jamais au-delà du prochain arrêt


def test_repartir_vite_d_un_arret():
    """Autour d'un arrêt voulu, l'accélération est constante : 1,3 m entre deux arrêts se font en moins de 4 s."""
    courbe = np.array([[0.1 * k, 0.0] for k in range(60)])
    etapes = [{"xy": (0.0, 0.0)}, {"xy": (2.0, 0.0)}, {"xy": (3.3, 0.0)}]
    positions, _, arrets = trajectoire.allure_du_vol(courbe, [20, 33], etapes, [1.0, 1.0], virages_suivis=35.0)
    assert (arrets[1][0] - arrets[0][1]) / 24 < 4.0
    vites = np.linalg.norm(np.diff(positions, axis=0), axis=1) * 24
    assert np.abs(np.diff(vites)).max() * 24 < 3 * trajectoire.ARRET_ACCEL  # sans à-coup


def test_les_distances_aux_obstacles():
    scene = rz.Scene2D(_logement())
    murs, meubles = scene.distance_aux_obstacles((3.65, 2.0))
    assert abs(murs - 0.8) < 1e-9 and abs(meubles - math.hypot(1.4, 0.275)) < 1e-9  # la face de la cloison ; le coin de la vasque
    assert scene.distance_aux_obstacles((2.8, 3.0))[0] == -1.0  # dans un mur
    assert scene.distance_aux_obstacles((0.5, 0.95))[1] == -1.0  # dans la baignoire


def test_l_apercu_du_film(tmp_path):
    """Une image simple par demi-seconde : la vitre au bout, et tout rouge si la caméra entre dans un mur."""
    log = _logement()
    vol = pm.vol(log)
    ouvertes = {p["id"] for p in vol["portes_ouvertes"]}
    boites = apercu.boites(log, ouvertes)
    vue = apercu.image(log, boites, (2.9, 0.65), 1.6, 180.0, -7.0, 96, 54)
    assert vue.shape == (54, 96, 3)
    bleu = (vue[..., 2].astype(int) - vue[..., 0] > 40)
    assert bleu.any()  # la fenêtre du fond
    assert (apercu.image(log, boites, (2.8, 3.0), 1.6, 180.0, -7.0, 32, 18) == apercu.DEDANS).all()
    n = apercu.planche(log, vol, tmp_path / "planche.png", 1.0, largeur=96)
    assert n >= vol["duree_s"] - 1 and (tmp_path / "planche.png").stat().st_size > 1000
