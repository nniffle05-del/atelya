"""LES PLACARDS BÂTIS (8/12/2026, CHANTIERS 44 ; NT, 6/12 : placards et bibliothèques encastrés font partie de la BASE).
1. Un placard que la lecture dit bâti (« dressing toute hauteur », « bâti », « encastré ») monte jusqu'au plafond et, du côté
   où il sort de la photo, va jusqu'au bout de son mur sans passer devant une porte ; il ne se déplace pas et reste dans la base.
2. Un « placard » lu devant la porte d'un placard du plan est ce placard : aucun meuble n'est posé en double devant lui.
3. (après l'essai n28) Il ne passe pas devant la baie du mur voisin : il est moins profond ; et le voilage de cette baie se
   resserre contre lui au lieu que tous les rideaux de la fenêtre soient retirés."""
from moteur import collisions
from moteur import meubles_photos as mp
from moteur import photos_lues as pl
from moteur import reperer_meubles as rm

MUR = lambda i, a, b: {"id": i, "debut": list(a), "fin": list(b), "epaisseur": 0.2}
# la pièce de tests/test_bouts_lus.py : 10 × 6 m, appareil au milieu, qui regarde le mur nord (y = 6) ; à l'image la gauche est
# l'ouest : le pixel 350 vise x = 4, le pixel 850 vise x = 6 sur la ligne des meubles
LOGEMENT = {"hauteur_sous_plafond": 2.7,
            "murs": [MUR("M1", (10.1, 0), (10.1, 6)), MUR("M3", (0, -0.1), (10, -0.1)), MUR("M4", (0, 6.1), (10, 6.1)), MUR("M5", (-0.1, 0), (-0.1, 6))],
            "ouvertures": [], "pieces": [{"id": "chambre_1", "type": "chambre", "contour": [[0, 0], [10, 0], [10, 6], [0, 6]]}]}
CAM = [5.0, 3.0, 1.3, 90.0, 0.0, 600.0, 600.0, 400.0]
BOITE = [350, 300, 850, 700]


def test_les_mots_du_bati():
    assert mp.placard_bati("placard", "dressing toute hauteur")
    assert mp.placard_bati("placard", ["portes blanches", "bâti toute hauteur, portes blanches moulurées"])
    assert mp.placard_bati("placard", "encastré, portes miroir")
    assert not mp.placard_bati("placard", "armoire blanche à deux portes")  # une armoire est un meuble posé
    assert not mp.placard_bati("placard", "portes blanches") and not mp.placard_bati("placard", None)
    assert not mp.placard_bati("bibliotheque", "bâtie, toute hauteur")  # la règle ne vaut que pour ce que la lecture dit « placard »


def test_un_placard_bati_va_jusqu_au_bout_de_son_mur():
    # il sort de la photo à droite : un meuble ordinaire est mesuré jusqu'au bord de l'image et marqué « coupé » …
    meuble = pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, LOGEMENT, 1200, 2.67, bouts={"droite": "cadre"})
    assert meuble["coupe_mur"] and meuble["largeur_mur"] < 5.0 and "bati" not in meuble
    # … le placard bâti va jusqu'au coin de ce côté (de x = 4 à x = 10), et sa largeur n'est plus « un minimum »
    bati = pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, LOGEMENT, 1200, 2.67, bouts={"droite": "cadre"}, bati=True)
    assert bati["bati"] and bati["mur_lu"] and not bati["coupe_mur"]
    assert abs(bati["largeur_mur"] - 6.0) < 0.15 and abs(bati["position"][0] - 7.0) < 0.1
    # sans « cadre », rien ne change : ses deux bouts vus restent ses deux bouts
    entier = pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, LOGEMENT, 1200, 2.67, bouts={"gauche": 350.0, "droite": 850.0}, bati=True)
    assert abs(entier["largeur_mur"] - 2.0) < 0.2


def test_il_s_arrete_a_la_porte_de_son_mur():
    # une porte dans le mur nord, de x = 8 à x = 8,9 : le placard bâti qui sort de la photo à droite s'arrête à son embrasure
    avec_porte = {**LOGEMENT, "ouvertures": [{"id": "O1", "type": "porte", "mur": "M4", "position": 8.0, "largeur": 0.9}]}
    bati = pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, avec_porte, 1200, 2.67, bouts={"droite": "cadre"}, bati=True)
    assert abs(bati["largeur_mur"] - 3.95) < 0.2 and abs(bati["position"][0] - 6.0) < 0.15  # de x = 4 à x = 7,95
    # une porte d'un AUTRE mur (le mur sud) ne l'arrête pas
    ailleurs = {**LOGEMENT, "ouvertures": [{"id": "O2", "type": "porte", "mur": "M3", "position": 8.0, "largeur": 0.9}]}
    assert abs(pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, ailleurs, 1200, 2.67, bouts={"droite": "cadre"}, bati=True)["largeur_mur"] - 6.0) < 0.15
    # la porte est à gauche de ce que la photo montre, le placard sort à gauche : il s'arrête après elle (de x = 2,95 à x = 6)
    a_gauche = {**LOGEMENT, "ouvertures": [{"id": "O3", "type": "porte", "mur": "M4", "position": 2.0, "largeur": 0.9}]}
    g = pl.contre_le_mur((5.0, 5.67), "placard", BOITE, CAM, a_gauche, 1200, 2.67, bouts={"gauche": "cadre"}, bati=True)
    assert abs(g["largeur_mur"] - 3.05) < 0.2 and abs(g["position"][0] - 4.5) < 0.15


def _trouve(phrases, large=3.0):
    return {"groupe": "rangement", "categorie": "placard", "position": [5.0, 5.67], "vues": 1, "confiance": 0.8, "phrases": phrases,
            "mesures": [], "largeur_mur": large, "normale": [0.0, -1.0]}


def test_jusqu_au_plafond_et_marque_bati():
    bati, = rm.vers_meubles_du_logement([_trouve(["dressing toute hauteur"])], LOGEMENT)
    assert bati["bati"] is True and bati["dimensions"][0] == 3.0 and bati["dimensions"][2] == 2.7
    armoire, = rm.vers_meubles_du_logement([_trouve(["armoire blanche à deux portes"])], LOGEMENT)
    assert "bati" not in armoire and armoire["dimensions"][2] < 2.7
    # un bâti tient à son mur : les collisions ne le déplacent pas
    assert collisions.mobile({**armoire, "source": "repérage par lecture des photos (1 photo(s))"})
    assert not collisions.mobile({**bati, "source": "repérage par lecture des photos (1 photo(s))"})


def test_pas_de_meuble_devant_un_placard_du_plan():
    # le plan dessine un placard derrière le mur nord (y de 6,2 à 7), fermé par une porte large de x = 4 à x = 6,8
    logement = {**LOGEMENT,
                "murs": [*LOGEMENT["murs"], MUR("M6", (3.9, 7.1), (7.0, 7.1)), MUR("M7", (3.9, 6.2), (3.9, 7.0)), MUR("M8", (7.0, 6.2), (7.0, 7.0))],
                "pieces": [*LOGEMENT["pieces"], {"id": "placard_1", "type": "placard", "contour": [[4, 6.2], [6.9, 6.2], [6.9, 7], [4, 7]]}],
                "ouvertures": [{"id": "O6", "type": "porte", "mur": "M4", "position": 4.0, "largeur": 2.8}]}
    assert rm.devant_un_placard_du_plan([5.0, 5.67], logement) == "O6"
    assert rm.devant_un_placard_du_plan([1.0, 5.67], logement) is None  # trois mètres plus loin le long du mur : un autre placard
    assert rm.devant_un_placard_du_plan([5.0, 5.67], LOGEMENT) is None  # pas de placard sur ce plan
    assert rm.vers_meubles_du_logement([_trouve(["portes blanches"])], logement) == []
    # un autre meuble au même endroit, lui, est posé ; et le placard lu ailleurs aussi
    commode = {**_trouve(["commode blanche"]), "categorie": "commode"}
    assert len(rm.vers_meubles_du_logement([commode], logement)) == 1
    assert len(rm.vers_meubles_du_logement([{**_trouve(["portes blanches"]), "position": [1.0, 5.67]}], logement)) == 1


def test_vu_en_enfilade_il_va_au_bout_de_son_mur():
    # l'appareil longe le mur est (x = 10) et regarde le nord : le placard de ce mur file du bord droit de l'image jusque
    # près de son milieu, où son bout du fond est vu sous un angle rasant (5° avec le mur). Un meuble ordinaire n'est pas
    # mesuré ; le placard bâti prend tout son mur (6 m)
    cam = [9.3, 1.0, 1.3, 90.0, 0.0, 600.0, 600.0, 400.0]
    boite = [650, 100, 1200, 750]
    assert pl.contre_le_mur((9.67, 3.0), "placard", boite, cam, LOGEMENT, 1200, 2.0, bouts={"gauche": 650.0, "droite": "cadre"}) is None
    bati = pl.contre_le_mur((9.67, 3.0), "placard", boite, cam, LOGEMENT, 1200, 2.0, bouts={"gauche": 650.0, "droite": "cadre"}, bati=True)
    assert bati is not None and abs(bati["largeur_mur"] - 6.0) < 0.05 and abs(bati["position"][1] - 3.0) < 0.05 and not bati["coupe_mur"]


def test_le_rangement_ne_deplace_pas_un_bati():
    from moteur import ranger_meubles as rg
    source = "repérage par lecture des photos (1 photo(s))"
    bati = {"id": "b", "categorie": "placard", "piece": "chambre_1", "position": [5.0, 5.67], "face": -90.0, "dimensions": [4.0, 0.6, 2.7],
            "statut": "estime", "source": source, "confiance": 0.8, "bati": True}
    commode = {"id": "c", "categorie": "commode", "piece": "chambre_1", "position": [5.0, 5.6], "face": -90.0, "dimensions": [1.0, 0.5, 0.9],
               "statut": "estime", "source": source, "confiance": 0.9}
    ranges, _ = rg.ranger([commode, bati], LOGEMENT)
    apres = {m["id"]: m for m in ranges}
    assert apres["b"]["position"] == [5.0, 5.67] and apres["b"]["dimensions"] == [4.0, 0.6, 2.7]  # ni déplacé ni rétréci
    assert "c" in apres and apres["c"]["position"] != [5.0, 5.6]  # la commode, elle, s'est écartée


def _dans_le_coin():
    # un dressing de 3 m contre le mur nord, qui va jusqu'au coin nord-est (de x = 7 à x = 10)
    return {**_trouve(["dressing toute hauteur"]), "position": [8.5, 5.69]}


def test_moins_profond_devant_la_baie_du_mur_voisin():
    seul, = rm.vers_meubles_du_logement([_dans_le_coin()], LOGEMENT)
    profondeur = seul["dimensions"][1]
    assert profondeur >= 0.55 and seul["position"] == [8.5, 5.69]
    dos = 5.69 + profondeur / 2
    # une fenêtre dans le mur est (x = 10,1), qui finit à 49 cm du mur nord : le dressing ne fait plus que 41 cm, dos au mur
    fenetre = lambda debut, large: {**LOGEMENT, "ouvertures": [{"id": "O1", "type": "fenetre", "mur": "M1", "position": debut, "largeur": large}]}
    bati, = rm.vers_meubles_du_logement([_dans_le_coin()], fenetre(dos - 0.49 - 1.3, 1.3))
    assert bati["bati"] and abs(bati["dimensions"][1] - 0.41) < 0.011 and bati["dimensions"][0] == seul["dimensions"][0]
    assert abs(bati["position"][1] + bati["dimensions"][1] / 2 - dos) < 0.006 and bati["position"][0] == 8.5
    # la fenêtre est plus loin que la profondeur du dressing : rien ne change
    loin, = rm.vers_meubles_du_logement([_dans_le_coin()], fenetre(dos - 0.75 - 1.3, 1.3))
    assert loin["dimensions"] == seul["dimensions"] and loin["position"] == seul["position"]
    # elle est tout contre le coin (19 cm) : un placard de 11 cm n'existe pas, rien ne change
    contre, = rm.vers_meubles_du_logement([_dans_le_coin()], fenetre(dos - 0.19 - 1.3, 1.3))
    assert contre["dimensions"] == seul["dimensions"]
    # une fenêtre du mur OUEST, à l'autre bout de la pièce, ne compte pas
    ouest, = rm.vers_meubles_du_logement([_dans_le_coin()], {**LOGEMENT, "ouvertures": [
        {"id": "O2", "type": "fenetre", "mur": "M5", "position": dos - 0.49 - 1.3, "largeur": 1.3}]})
    assert ouest["dimensions"] == seul["dimensions"]
    # une armoire (meuble posé) n'est pas concernée
    armoire, = rm.vers_meubles_du_logement([{**_dans_le_coin(), "phrases": ["armoire blanche"]}], fenetre(dos - 0.49 - 1.3, 1.3))
    assert armoire["dimensions"][1] == profondeur


def test_le_voilage_se_resserre_contre_un_placard_bati():
    from moteur.habillage import rideaux_du_plan
    from moteur.logement import Logement
    from moteur import note_d_ensemble as ne
    from tests.test_collisions import logement as piece, meuble

    # la baie du mur nord va de x = 1,90 à 3,30 ; son voilage dépasse de 15 cm : jusqu'à 3,45. Un placard bâti contre le même
    # mur commence à x = 3,40 : avant, tout l'habillage de la fenêtre était retiré
    placard = {**meuble("dressing", "placard", [4.0, 3.69], 270.0, [1.2, 0.6, 2.5], source="repérage photos (1 photo(s))"), "bati": True}
    lg = piece([placard], rideaux={"baie": {"voilage": [244, 243, 238], "rideaux": [160, 130, 106]}})
    assert {c["type"] for c in collisions.mesurer(lg)} == {"rideau"}
    repare, actions = collisions.reparer(lg)
    assert collisions.mesurer(repare) == [] and [a["action"] for a in actions if a["categorie"] == "rideaux"] == ["rideau rétréci"]
    assert next(m for m in repare["meubles"] if m["id"] == "dressing")["position"] == [4.0, 3.69]  # le bâti n'a pas bougé
    r = next(o for o in repare["ouvertures"] if o["id"] == "baie")["rideaux"]
    assert r["voilage"] and r["rideaux"] and r.get("debord_debut") in (None, 0.15) and abs(r["debord_fin"] - 0.09) < 0.002
    # la maquette et le juge suivent : le voilage s'arrête à 9 cm de la baie de ce côté, 15 cm de l'autre
    (vu,) = [x for x in rideaux_du_plan(Logement.model_validate(repare)) if x["id"] == "baie"]
    assert sorted(round(abs(v), 2) for v in vu["voilage_x"]) == [0.79, 0.85]
    voile = next(x for x in ne.rideaux_de_la_maquette(repare) if x["id"] == "baie__rideaux_voilage")
    xs = sorted({round(float(pt[0]), 2) for pt in voile["points"]})
    assert xs[0] == 1.75 and xs[-1] == 3.39
    # sans objet fixe : rien ne change, aucun champ nouveau
    libre, _ = collisions.reparer(piece([], rideaux={"baie": {"voilage": [244, 243, 238]}}))
    assert "debord_fin" not in next(o for o in libre["ouvertures"] if o["id"] == "baie")["rideaux"]


def test_la_couleur_et_les_portes_dites_d_un_placard_bati():
    """(12/12/2026) La couleur DITE d'un placard bâti fait foi (sa façade se mesurait gris clair quelle que soit sa couleur), et
    ses mots suivent jusqu'au dessin (« portes moulurées, deux rangs, boutons »)."""
    trouve = _trouve(["dressing toute hauteur, taupe, portes lisses sans poignée"])
    trouve["mesures"] = [{"couleur": [193, 191, 191]}]
    bati, = rm.vers_meubles_du_logement([trouve], LOGEMENT)
    assert bati["couleur"] == [168, 153, 138] and "sans poignée" in bati["description"]
    blanc, = rm.vers_meubles_du_logement([_trouve(["bâti toute hauteur, portes blanches moulurées, deux rangs, boutons"])], LOGEMENT)
    assert blanc["couleur"] == [240, 240, 236] and "deux rangs" in blanc["description"]
    sans_mot, = rm.vers_meubles_du_logement([_trouve(["dressing toute hauteur"])], LOGEMENT)
    assert "couleur" not in sans_mot or sans_mot["couleur"] != [168, 153, 138]
