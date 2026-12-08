"""Photos calées seules (moteur/caler_photos.py) : la géométrie, les notes et les choix, sans aucun réseau."""
import math

import numpy as np
import torch

from moteur import caler_photos as cp


def _logement_en_l():
    """Une pièce en L (6 × 4 m, coin de 2 × 2 retiré) et une chambre de 3 × 4 à côté ; une porte, une fenêtre."""
    return {"hauteur_sous_plafond": 2.5,
            "pieces": [{"id": "sejour_1", "contour": [[0, 0], [6, 0], [6, 2], [4, 2], [4, 4], [0, 4]]},
                       {"id": "chambre_1", "contour": [[6.2, 0], [9.2, 0], [9.2, 4], [6.2, 4]]}],
            "murs": [{"id": "m1", "debut": [0, -0.1], "fin": [6, -0.1], "epaisseur": 0.2},
                     {"id": "m2", "debut": [6.1, 0], "fin": [6.1, 2], "epaisseur": 0.2}],
            "ouvertures": [{"mur": "m1", "type": "fenetre", "position": 2.0, "largeur": 1.5, "allege": 0.9, "hauteur": 1.3},
                           {"mur": "m2", "type": "porte", "position": 0.5, "largeur": 0.8, "hauteur": 2.1}]}


def test_plan_murs_portes_fenetres():
    plan = cp.plan_du_logement(_logement_en_l())
    assert plan["ids"] == ["sejour_1", "chambre_1"]
    assert (plan["sorte"] == 2).sum() == 1 and (plan["sorte"] == 1).sum() == 2  # la porte se voit des deux pièces
    d, sorte, appui = cp.tirs(plan, np.array([[2.75, 1.0]]), np.array([0.0, 90.0, 180.0, 270.0]))
    assert np.allclose(d[0], [3.25, 3.0, 2.75, 1.0], atol=1e-6)
    assert sorte[0].tolist() == [1, 0, 0, 2] and appui[0].tolist() == [False, False, False, True]
    assert cp.piece_de(plan, np.array([[1.0, 1.0], [5.0, 3.0], [7.0, 1.0]])).tolist() == [0, -1, 1]


def test_grille_dans_les_pieces():
    plan = cp.plan_du_logement(_logement_en_l())
    G = cp.grille(plan)
    assert len(G) > 500 and (cp.piece_de(plan, G) >= 0).all()
    assert not ((G[:, 0] > 4.05) & (G[:, 0] < 5.95) & (G[:, 1] > 2.05)).any()  # rien dans le coin retiré du L


def test_note_identique_en_numpy_et_en_torch():
    rng = np.random.default_rng(0)
    n = 40
    rm, rp = rng.uniform(1, 6, n).astype(np.float32), rng.uniform(1, 6, (7, n)).astype(np.float32)
    creux, sol = rng.integers(0, 4, n), rng.integers(-1, 2, n)
    sorte, appui = rng.integers(0, 3, (7, n)), rng.random((7, n)) > 0.5
    a = cp._note(np, rm, rp, creux, sol, sorte, appui)
    b = cp._note(torch, torch.from_numpy(rm), torch.from_numpy(rp), torch.from_numpy(creux), torch.from_numpy(sol), torch.from_numpy(sorte),
                 torch.from_numpy(appui)).numpy()
    assert np.allclose(a, b, atol=1e-5)


def test_la_bonne_place_a_la_meilleure_note():
    """Une « photo » fabriquée depuis une place connue du plan : la grille des notes la retrouve."""
    plan = cp.plan_du_logement(_logement_en_l())
    G = cp.grille(plan)
    t = cp.tirs(plan, G, np.arange(360.0))
    tp = (torch.from_numpy(t[0]).float(), torch.from_numpy(t[1]).to(torch.int8), torch.from_numpy(t[2]))
    g = int(np.argmin(np.hypot(G[:, 0] - 1.4, G[:, 1] - 2.8))); cap = 320
    phi = np.arange(-42.0, 43.0)
    d, sorte, _ = cp.tirs(plan, G[g][None], cap + phi)
    pr = {"phi": phi, "r": d[0] / 0.88, "creux": np.where(sorte[0] == 2, 3, 0).astype(np.int8), "sol": np.zeros(len(phi), np.int8)}  # vue 12 % trop profonde
    N, E = cp.notes_sur_le_plan(tp, pr, "cpu")
    i, k = np.unravel_index(N.argmax(), N.shape)
    assert np.hypot(*(G[i] - G[g])) < 0.25 and abs((k - cap + 180) % 360 - 180) <= 1 and cp.ECHELLES[int(E[i, k])] == 0.88
    cam, v = cp.regler(plan, pr, np.array([G[g][0] + 0.15, G[g][1] - 0.1, cap + 3.0, 0.96]))
    assert np.hypot(cam[0] - G[g][0], cam[1] - G[g][1]) < 0.1 and abs(cam[2] - cap) < 1.5 and v > 0.95


def test_bloc_de_deux_photos_pose_d_un_coup():
    T = {n: np.zeros((20, 30, 360), np.float32) for n in "ab"}
    T["a"][5, 10, 30] = 1.0; T["b"][8, 15, 120] = 1.0
    T["a"][12, 3, 200] = 0.9; T["b"][2, 25, 10] = 0.9  # de bonnes places chacune de son côté, mais pas ensemble
    c, s = math.cos(math.radians(-30)), math.sin(math.radians(-30))
    rel = {"a": (np.zeros(2), 0.0), "b": (np.array([c * 1.0 - s * 0.6, s * 1.0 + c * 0.6]), math.radians(90))}
    places = cp.poser_bloc(T, rel, ["a", "b"])
    assert places[0] == {"a": (10, 5, 30), "b": (15, 8, 120)}


def test_meubles_et_type_de_piece():
    assert cp.indices_des_meubles([]) == {}
    lit = cp.indices_des_meubles([{"nom": "a bed", "note": 0.6}])
    assert lit["chambre"] == 1.0 and cp._facteur(lit, "chambre_2") == 1.0 and cp._facteur(lit, "cuisine_1") == 0.25
    assert cp.indices_des_meubles([{"nom": "a sofa", "note": 0.5}])["sejour"] == 1.0


def test_choix_d_ensemble_une_photo_par_chambre():
    """Deux photos seules qui préfèrent toutes deux la chambre 1, de peu : chaque chambre doit être montrée."""
    def c(piece, x, note):
        return {"photos": {"p": {"cam": [x, 1.0, 0.0, 1.0], "note": note, "piece": piece}}}
    unites = [[c("chambre_1", 1.0, 0.80), c("chambre_2", 5.0, 0.78)], [c("chambre_1", 1.2, 0.80), c("chambre_2", 5.2, 0.70)]]
    ch, marges = cp.choisir_les_blocs(unites)
    assert ch == [1, 0]
    # une photo seule qui hésite entre deux chambres : pas « sûre » ; si l'une colle nettement mieux : sûre
    assert cp.choisir_les_blocs([[c("chambre_1", 1.0, 0.80), c("chambre_2", 5.0, 0.78)]])[1][0] < cp.MARGE_SURE
    assert cp.choisir_les_blocs([[c("chambre_1", 1.0, 0.80), c("chambre_2", 5.0, 0.30)]])[1][0] > cp.MARGE_SURE


def test_chambres_jumelles_jamais_sures():
    """Deux chambres jumelles, chacune avec sa photo : les échanger ne coûte presque rien, AUCUNE des deux n'est « sûre ».
    L'ancienne marge (un seul bloc déplacé à la fois) comptait une pièce « perdue » et les disait sûres."""
    def c(piece, x, note, nom):
        return {"photos": {nom: {"cam": [x, 1.0, 0.0, 1.0], "note": note, "piece": piece}}}
    sejour = [c("sejour_1", 20.0, 0.80, "s"), c("chambre_1", 1.5, 0.10, "s")]
    unites = [[c("chambre_1", 1.0, 0.80, "a"), c("chambre_2", 5.0, 0.62, "a")], [c("chambre_2", 5.0, 0.80, "b"), c("chambre_1", 1.0, 0.62, "b")], sejour]
    ch, anciennes = cp.choisir_les_blocs(unites)
    assert ch == [0, 0, 0] and anciennes[0] > cp.MARGE_SURE and anciennes[1] > cp.MARGE_SURE  # le défaut : « sûres » à tort
    marges, rivales = cp.marges_d_ensemble(unites, ch)
    assert marges[0] > cp.MARGE_SURE and marges[1] > cp.MARGE_SURE  # ici l'échange coûte cher (0,80 contre 0,62 deux fois) : sûres
    presque = [[c("chambre_1", 1.0, 0.80, "a"), c("chambre_2", 5.0, 0.76, "a")], [c("chambre_2", 5.0, 0.80, "b"), c("chambre_1", 1.0, 0.76, "b")], sejour]
    ch, anciennes = cp.choisir_les_blocs(presque)
    marges, rivales = cp.marges_d_ensemble(presque, ch)
    assert ch == [0, 0, 0] and min(anciennes[:2]) > cp.MARGE_SURE            # avant : sûres (l'autre chambre est « prise »)
    assert max(marges[:2]) < cp.MARGE_SURE and marges[2] > cp.MARGE_SURE     # maintenant : pas sûres ; le séjour reste sûr
    assert rivales[0] == ["chambre_2"] and rivales[1] == ["chambre_1"]
    assert all(m <= a + 1e-9 for m, a in zip(marges, anciennes))             # jamais plus confiant qu'avant


def test_seuil_du_sur_plus_haut_pour_un_bloc():
    """Une photo seule : le seuil d'avant ; un bloc de quatre photos doit faire deux fois mieux (sa marge est une somme)."""
    assert cp.seuil_sure(1) == cp.MARGE_SURE and abs(cp.seuil_sure(4) - 2 * cp.MARGE_SURE) < 1e-9
    assert cp.seuil_sure(5) > 0.46  # app-003, plan rétréci de 5 % : séjour et salle à manger échangés avec une marge de 0,46


def test_sous_groupes_de_photos_qui_se_revoient():
    """Cinq photos tombées dans la même pièce au premier choix, mais de deux pièces : deux sous-groupes, plus une photo seule."""
    acc = {("a", "b"): 0.7, ("b", "c"): 0.5, ("a", "c"): 0.1, ("d", "e"): 0.6, ("a", "d"): 0.2, ("c", "e"): 0.39}
    assert cp.sous_groupes(["a", "d", "b", "e", "c", "f"], acc) == [["a", "b", "c"], ["d", "e"], ["f"]]
    assert cp._sans_les_isoles(["a", "d", "b", "e", "c", "f"], acc) == [["a", "d", "b", "e", "c"], ["f"]]  # l'ancienne règle


def test_piece_donnee_par_le_client():
    """Le client dit « cette photo, c'est la chambre » : seules comptent les places DANS la chambre, ou sur le seuil de sa
    porte à condition de regarder vers elle."""
    plan = cp.plan_du_logement(_logement_en_l())
    assert cp.pieces_permises(plan, "chambre_1") == [1] and cp.pieces_permises(plan, "chambre") == [1]
    assert cp.pieces_permises(plan, ["sejour", "chambre_1"]) == [0, 1] and cp.pieces_permises(plan, "cuisine") == []
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    montree, permis = cp.pieces_montrees(plan, G, pg, [1])
    place = lambda x, y: int(np.argmin(np.hypot(G[:, 0] - x, G[:, 1] - y)))
    dans, seuil, loin = place(7.5, 2.0), place(5.4, 0.9), place(2.0, 2.0)   # la porte est en x = 6,1 entre y = 0,5 et 1,3
    assert montree[dans] == 1 and permis[dans].all()                        # dans la chambre : tous les caps
    assert montree[seuil] == 1 and permis[seuil, 0] and permis[seuil, 30]   # sur le seuil, tourné vers la chambre (à l'est)
    assert not permis[seuil, 180] and not permis[seuil, 90]                 # … mais pas en lui tournant le dos
    assert montree[loin] == -1 and not permis[loin].any()                   # au fond du séjour : jamais


def test_endroit_pointe_a_la_verification():
    """« D'où est prise cette photo ? » : le point choisit la pièce (c'est lui qui départage deux chambres jumelles)."""
    plan = cp.plan_du_logement(_logement_en_l())
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    permises, pres, contredit = cp.zone_pointee(plan, G, pg, (7.5, 2.0), None)             # pointé dans la chambre, rien de donné
    assert permises == [1] and not contredit and pres.any() and np.hypot(G[pres, 0] - 7.5, G[pres, 1] - 2.0).max() < cp.RAYON_POINTE
    assert cp.zone_pointee(plan, G, pg, (7.5, 2.0), [1])[::2] == ([1], False)              # … et la chambre était donnée : d'accord
    assert cp.zone_pointee(plan, G, pg, (8.5, 3.0), [0])[::2] == ([1], True)               # « séjour » donné, pointé au fond de la chambre
    assert cp.zone_pointee(plan, G, pg, (5.4, 0.9), [1])[::2] == ([1], False)              # chambre donnée, pointé sur son seuil côté séjour


def test_endroit_pointe_entre_deux_portes_voisines():
    """Deux salles d'eau sur le même couloir, pointé dans le couloir entre leurs portes : le sens du regard choisit, sinon
    la porte la plus proche."""
    logement = {"hauteur_sous_plafond": 2.5,
                "pieces": [{"id": "degagement_1", "contour": [[0, 0], [6, 0], [6, 1.2], [0, 1.2]]},
                           {"id": "salle_d_eau_1", "contour": [[0, 1.4], [2.9, 1.4], [2.9, 4], [0, 4]]},
                           {"id": "salle_d_eau_2", "contour": [[3.1, 1.4], [6, 1.4], [6, 4], [3.1, 4]]}],
                "murs": [{"id": "m1", "debut": [0, 1.3], "fin": [6, 1.3], "epaisseur": 0.2}],
                "ouvertures": [{"mur": "m1", "type": "porte", "position": 1.9, "largeur": 0.8, "hauteur": 2.1},     # porte de la salle d'eau 1 : x de 1,9 à 2,7
                               {"mur": "m1", "type": "porte", "position": 3.3, "largeur": 0.8, "hauteur": 2.1}]}    # porte de la salle d'eau 2 : x de 3,3 à 4,1
    plan = cp.plan_du_logement(logement)
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    assert cp.zone_pointee(plan, G, pg, (3.0, 0.6, 140.0), [1, 2])[::2] == ([1], False)   # dans le couloir, on regarde vers la gauche : salle d'eau 1
    assert cp.zone_pointee(plan, G, pg, (3.0, 0.6, 40.0), [1, 2])[::2] == ([2], False)    # … vers la droite : salle d'eau 2
    assert cp.zone_pointee(plan, G, pg, (3.2, 0.6), [1, 2])[::2] == ([2], False)          # sans le sens : la porte la plus proche
    assert cp.zone_pointee(plan, G, pg, (5.0, 3.0), [1, 2])[::2] == ([2], False)          # pointé DANS la salle d'eau 2 : elle


def test_second_avis_sur_la_piece_donnee():
    """Le client a donné la pièce : Atelya ne lève un doute que s'il a une raison nette de la voir ailleurs."""
    assert cp.doute_sur_la_piece_donnee(None, 1.0, 0.95) is None
    assert "sejour_1" in cp.doute_sur_la_piece_donnee("sejour_1", 1.0, 0.95)                    # sûr, seul, d'une autre pièce
    lit = cp.indices_des_meubles([{"nom": "a bed", "note": 0.6}])
    assert "meubles" in cp.doute_sur_la_piece_donnee(None, cp._facteur(lit, "cuisine_1"), 0.95)  # un lit dans une « cuisine »
    assert cp.doute_sur_la_piece_donnee(None, cp._facteur(lit, "chambre_2"), 0.95) is None
    assert "colle mal" in cp.doute_sur_la_piece_donnee(None, 1.0, 0.4)


def test_verticale_depuis_sol_et_plafond():
    rng = np.random.default_rng(1)
    n = np.zeros((80, 120, 3), np.float32)
    n[:30] = (0.05, 0.99, 0.1); n[50:] = (0.05, -0.99, -0.1); n[30:50] = (1, 0, 0)  # plafond, sol, mur
    n += rng.normal(0, 0.01, n.shape).astype(np.float32)
    haut = cp.verticale(n, np.ones((80, 120), bool))
    assert haut[1] < -0.98 and abs(np.linalg.norm(haut) - 1) < 1e-6


def test_endroit_douteux():
    """La pièce est la bonne, la place dans la pièce est-elle fiable ? Jugé pour le bloc, sans changer « sure »."""
    net = {"ici": 0.8, "ailleurs": 0.5, "tournee": 0.2, "meilleure": 0.8, "autre_pose": 0.7, "accord": 1.0}
    assert cp.endroit_douteux(net) is None and cp.endroit_douteux(None) is None and cp.endroit_douteux({}) is None
    assert "autre place" in cp.endroit_douteux({**net, "autre_pose": cp.AUTRE_POSE_MIN})        # salle d'eau sans repère : à l'envers aussi bien
    assert "ne s'accordent pas" in cp.endroit_douteux({**net, "accord": cp.ACCORD_MIN - 0.01})  # cuisine : une photo juste, l'autre à 2 m
    assert "petite pièce" in cp.endroit_douteux(net, "cuisine_1") and "petite pièce" in cp.endroit_douteux(None, "salle_d_eau_2")  # toujours demandé
    assert cp.endroit_douteux(net, "sejour_1") is None and cp.endroit_douteux(net, "chambre_2") is None
    cameras = {"a": {"sure": True, "piece": "sejour_2", "endroit": {**net, "accord": 0.5}},
               "b": {"sure": False, "piece": "sejour_2", "endroit": {**net, "accord": 0.5}},                    # déjà une question sur la pièce
               "c": {"sure": True, "pointee": True, "piece": "cuisine_1", "endroit": {**net, "accord": 0.5}},   # pointée par NT : déjà une réponse
               "d": {"sure": True, "piece": "sejour_1", "endroit": net},
               "e": {"sure": True, "piece": "entree_1", "endroit": net}}
    lignes = []
    cp._signaler_les_endroits(cameras, lambda *a: lignes.append(a))
    assert [n for n, d in cameras.items() if d.get("endroit_douteux")] == ["a", "e"] and all(d["sure"] == (n != "b") for n, d in cameras.items())
    assert len(lignes) == 2 and "ENDROIT DOUTEUX" in lignes[0][0]


def test_endroit_pointe_a_la_main_tenu_de_pres():
    """(8/12/2026) Pointé par quelqu'un à l'écran de vérification : les places permises tiennent dans RAYON_POINTE_MAIN ;
    et il en reste toujours au moins une (la plus proche), même si le point tombe entre deux places de la grille."""
    plan = cp.plan_du_logement(_logement_en_l())
    G = cp.grille(plan); pg = cp.piece_de(plan, G)
    assert cp.RAYON_POINTE_MAIN < cp.RAYON_POINTE and cp.SENS_POINTE_MAIN_DEG < cp.SENS_POINTE_DEG
    _, large, _ = cp.zone_pointee(plan, G, pg, (7.5, 2.0), None)
    _, pres, _ = cp.zone_pointee(plan, G, pg, (7.5, 2.0), None, cp.RAYON_POINTE_MAIN)
    assert 0 < pres.sum() < large.sum() and np.hypot(G[pres, 0] - 7.5, G[pres, 1] - 2.0).max() < cp.RAYON_POINTE_MAIN
    _, un, _ = cp.zone_pointee(plan, G, pg, (7.5, 2.0), None, 0.0)
    assert un.sum() >= 1
