"""De la lecture des photos au dessin de chaque porte (moteur/dessin_portes.py) : compter des gonds et du bas, ranger, accorder les
photos, prêter le style du logement aux portes qu'on ne voit pas, mesurer la couleur, retrouver le sens. Décision de NT, 26/12/2026."""
import copy
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

from moteur import dessin_portes as dp, habillage, murs_photos
from moteur.camera_photo import NOMS, projeter
from moteur.logement import Logement
from moteur.portes_photos import FORMAT

RACINE = Path(__file__).parent.parent
COINS = [[100, 50], [300, 60], [300, 640], [100, 650]]
TROIS = [[15, 6, 85, 48], [15, 52, 85, 62], [15, 66, 85, 95]]


def essai() -> dict:
    return json.loads((RACINE / "exemples" / "cas-test-00" / "logement.json").read_text(encoding="utf-8"))


def fiche(porte: str = "P_sejour", boites=TROIS, genre: str = "creux", **champs) -> dict:
    f = {"porte": porte, "coins": COINS, "gonds": "gauche", "couleur": "blanc", "panneaux": [{"boite": b, "genre": genre} for b in boites],
         "poignee": {"genre": "bequille", "couleur": "metal", "y": 51}, "serrures": [56], "encadrement": {"genre": "moulure"}, **champs}
    return {k: v for k, v in f.items() if v is not None}


def lecture(**photos) -> dict:
    return {"format": FORMAT, "photos": {k.replace("_", "-"): v for k, v in photos.items()}}


def poser(d: dict, lu: dict | None = None, **plus) -> tuple[dict[str, dict], dict[str, dict], list[str]]:
    """(les ouvertures du logement après la pose, ce qui a été posé sur chaque porte, le journal)."""
    journal: list[str] = []
    sortie, poses = dp.appliquer(d, lu, journal=journal.append, **plus)
    Logement.model_validate(sortie)
    return {o["id"]: o for o in sortie["ouvertures"]}, {p["porte"]: p for p in poses}, journal


# ------------------------------------------------------------------------------------------------------- ce que dit une photo


def test_une_porte_se_compte_des_gonds_vers_la_poignee_et_du_bas_vers_le_haut():
    un_cote = dp.d_une_photo(fiche(boites=[[10, 6, 60, 48]], judas=28))
    p = un_cote["feuille"]["panneaux"][0]
    assert [p[k] for k in ("debut", "fin", "bas", "haut")] == pytest.approx([.10, .60, .52, .94])
    assert un_cote["poignee"]["hauteur"] == pytest.approx(.49) and un_cote["serrures"] == pytest.approx([.44]) and un_cote["judas"] == pytest.approx(.72)
    # la même porte vue de l'autre côté du mur : tout est en miroir, et c'est le même dessin
    autre = dp.d_une_photo(fiche(boites=[[40, 6, 90, 48]], gonds="droite", judas=28))
    assert [autre["feuille"]["panneaux"][0][k] for k in ("debut", "fin", "bas", "haut")] == pytest.approx([.10, .60, .52, .94])
    rainures = {"panneaux": None, "rainures": {"sens": "debout", "places": [20, 70]}}
    assert dp.d_une_photo(fiche(**rainures))["feuille"]["rainures_debout"] == pytest.approx([.2, .7])
    assert dp.d_une_photo(fiche(gonds="droite", **rainures))["feuille"]["rainures_debout"] == pytest.approx([.3, .8])
    couchees = dp.d_une_photo(fiche(panneaux=None, rainures={"sens": "couchees", "nombre": 3}))
    assert couchees["feuille"]["rainures_couchees"] == pytest.approx([.25, .5, .75])


def test_ce_qui_n_est_pas_vu_n_est_pas_dit():
    vu = dp.d_une_photo({"porte": "O1", "encadrement": {"genre": "plat"}})  # on ne voit que l'encadrement
    assert "feuille" not in vu and "poignee" not in vu and "couleur" not in vu and "battants" not in vu
    assert dp.d_une_photo(fiche(boites=[]))["feuille"] == dp.FEUILLE_PLATE  # « vu : pas de panneau » n'est pas « pas vu »
    assert "hauteur" not in dp.d_une_photo(fiche(poignee={"genre": "bequille", "y": 12}))["poignee"]  # une poignée au plafond : mal lue


def test_les_panneaux_lus_de_travers_sont_ranges_comme_sur_une_vraie_porte():
    def boites(ps):
        return [[round(p[k], 4) for k in ("debut", "fin", "bas", "haut")] for p in ps]

    def lus(*bs):
        return [{"debut": a, "fin": b, "bas": c, "haut": e, "genre": "creux", "carreaux": (1, 1), "cintre": 0.0} for a, b, c, e in bs]

    ranges = boites(dp.ranger(lus((.14, .85, .05, .335), (.155, .84, .38, .48), (.15, .86, .52, .94))))
    assert len({b[0] for b in ranges}) == 1 and len({b[1] for b in ranges}) == 1  # alignés
    assert ranges[0][0] == pytest.approx(1 - ranges[0][1])  # la même marge des deux côtés
    assert [b[2:] for b in ranges] == [[.05, .335], [.38, .48], [.52, .94]]  # trois hauteurs vraiment différentes : gardées
    egaux = boites(dp.ranger(lus((.15, .85, .06, .25), (.15, .85, .29, .49), (.15, .85, .53, .71), (.15, .85, .75, .94))))
    hauts, ecarts = [b[3] - b[2] for b in egaux], [c[2] - b[3] for b, c in zip(egaux, egaux[1:])]
    assert max(hauts) - min(hauts) < 2e-4 and max(ecarts) - min(ecarts) < 2e-4  # quatre panneaux égaux, régulièrement espacés
    deux = boites(dp.ranger(lus((.12, .47, .06, .94), (.54, .87, .06, .94))))  # deux colonnes : le milieu reste au milieu
    assert deux[0][0] == pytest.approx(1 - deux[1][1]) and deux[0][1] == pytest.approx(1 - deux[1][0])
    seul = lus((.10, .60, .52, .94))  # un panneau vraiment d'un seul côté : laissé tel quel
    assert boites(dp.ranger(seul)) == [[.10, .60, .52, .94]] and dp.ranger([]) == []


def test_la_largeur_des_moulures_lue_sur_la_photo_est_celle_de_la_porte():
    """La même moulure fait le tour de tous les panneaux d'une porte : celle des panneaux où elle se voit bien vaut pour les autres."""
    f = fiche("P_sejour", genre="grand_cadre")
    f["panneaux"][0]["moulure"], f["panneaux"][2]["moulure"] = 6, 7
    portes, _, _ = poser(essai(), lecture(photo_03=[f]))
    assert [p["moulure"] for p in portes["P_sejour"]["dessin_porte"]["panneaux"]] == [.065] * 3
    assert [p["moulure"] for p in portes["P_chambre"]["dessin_porte"]["panneaux"]] == [.065] * 3  # (le style du logement)
    portes, _, _ = poser(essai(), lecture(photo_03=[fiche("P_sejour")]))
    assert all("moulure" not in p for p in portes["P_sejour"]["dessin_porte"]["panneaux"])  # pas lue : celle de son genre


# ------------------------------------------------------------------------------------------------ plusieurs photos, une porte


def test_chaque_chose_vient_de_la_photo_qui_la_montre_le_mieux():
    petite = [[c[0] / 4, c[1] / 4] for c in COINS]
    pres = dp.d_une_photo(fiche(encadrement={"genre": "moulure"}, serrures=None))
    loin = dp.d_une_photo(fiche(coins=petite, boites=[], encadrement={"genre": "plat", "largeur": 12}, serrures=[57]))
    vu = dp.accorder([("photo-02", loin), ("photo-05", pres)])
    assert len(vu["feuille"]["panneaux"]) == 3 and vu["d_ou"]["feuille"] == "photo-05"
    assert vu["encadrement"] == {"genre": "moulure", "largeur": .12}  # sa forme de près, sa largeur là où elle se lit
    assert vu["serrures"] == pytest.approx([.43]) and vu["d_ou"]["serrures"] == "photo-02"
    # deux photos contre une, même plus grande : ce que le plus de photos montrent
    assert dp.accorder([("a", loin), ("b", pres), ("c", loin)])["feuille"] == dp.FEUILLE_PLATE
    # un battant vu l'emporte sur « aucun battant » dit par une autre photo
    assert dp.accorder([("a", dp.d_une_photo({"porte": "O1", "battants": 0})), ("b", loin)])["battants"] == 1


def test_un_battant_coupe_compte_moins_qu_un_battant_entier():
    """Ses coins cachés sont calculés d'après la focale, connue à quelques centièmes : ses mesures ne servent que faute de mieux."""
    entier = dp.d_une_photo(fiche())
    coupe = dp.d_une_photo(fiche(coins=[[2 * x, 2 * y] for x, y in COINS], coupee=["bas"], boites=[[15, 5, 85, 44], [15, 48, 85, 57], [15, 61, 85, 88]],
                                 poignee={"genre": "bouton_rond", "y": 47}))
    vu = dp.accorder([("coupee", coupe), ("entiere", entier)])
    assert [p["haut"] for p in vu["feuille"]["panneaux"]] == pytest.approx([.34, .48, .94])
    assert vu["poignee"]["hauteur"] == pytest.approx(.49) and vu["d_ou"]["poignee"] == "entiere"
    assert dp.accorder([("coupee", coupe)])["feuille"]["panneaux"][-1]["haut"] == pytest.approx(.95)


# -------------------------------------------------------------------------------------------------- les portes qu'on ne voit pas


def test_sans_aucune_lecture_chaque_porte_est_supposee_et_c_est_dit():
    d = essai()
    avant = copy.deepcopy(d)
    portes, poses, _ = poser(d)
    assert d == avant  # le logement de départ n'est pas touché
    assert set(poses) == {"P_entree", "P_sejour", "P_chambre", "P_sdb"}
    for i, p in poses.items():
        dessin = portes[i]["dessin_porte"]
        assert p["statut"] == dessin["statut"] == "ajoute" and dessin["source"] == dp.COURANTE and dessin["confiance"] == .2
        assert dessin["panneaux"] == [] and "couleur" not in dessin  # plate, blanc cassé : pas gris foncé, même la porte d'entrée
        assert (dessin["poignee"]["genre"], "judas" in dessin) == (("bequille_plaque", True) if i == "P_entree" else ("bequille", False))
    assert "dessin_porte" not in portes["PF_sejour"]


def test_une_porte_jamais_vue_prend_le_style_des_autres():
    portes, poses, _ = poser(essai(), lecture(photo_03=[fiche("P_sejour")]))
    assert poses["P_sejour"]["statut"] == "estime" and poses["P_sejour"]["source"] == "photo-03"
    for i in ("P_chambre", "P_sdb", "P_entree"):
        dessin = portes[i]["dessin_porte"]
        assert dessin["statut"] == "ajoute" and dessin["source"] == "supposé comme P_sejour" and dessin["confiance"] == .4
        assert dessin["panneaux"] == portes["P_sejour"]["dessin_porte"]["panneaux"] or i == "P_entree"  # (celle d'entrée est plus large)
        assert len(dessin["panneaux"]) == 3 and dessin["encadrement"]["genre"] == "moulure"


def test_le_style_est_celui_du_plus_grand_nombre_de_portes_interieures():
    lu = lecture(photo_01=[fiche("P_entree", boites=[], poignee={"genre": "barre"}, encadrement={"genre": "aucun"})],
                 photo_02=[fiche("P_sejour", boites=[]), fiche("P_chambre")])
    lu["photos"]["photo-04"] = [fiche("P_sejour", boites=[], coins=[[2 * x, 2 * y] for x, y in COINS])]
    portes, _, _ = poser(essai(), lu)
    assert portes["P_sdb"]["dessin_porte"]["panneaux"] == []  # à égalité : la mieux vue ; la porte d'entrée ne compte pas
    assert portes["P_sdb"]["dessin_porte"]["encadrement"]["genre"] == "moulure" and portes["P_sdb"]["dessin_porte"]["poignee"]["genre"] == "bequille"


def test_la_vitre_d_une_porte_n_est_pas_pretee_aux_autres():
    vitree = fiche("P_sejour")
    vitree["panneaux"] = [{"boite": [15, 6, 85, 60], "genre": "vitre", "carreaux": [2, 3]}, {"boite": [15, 66, 85, 95], "genre": "creux"}]
    portes, _, _ = poser(essai(), lecture(photo_03=[vitree]))
    haut = portes["P_sejour"]["dessin_porte"]["panneaux"][1]
    assert haut["genre"] == "vitre" and len(haut["montants"]) == 1 and len(haut["traverses"]) == 2
    assert [p["genre"] for p in portes["P_sdb"]["dessin_porte"]["panneaux"]] == ["creux", "creux"]
    assert portes["P_sdb"]["dessin_porte"]["panneaux"][1]["montants"] == []


def test_une_porte_dite_comme_une_autre_en_prend_le_dessin_avant_le_style():
    lu = lecture(photo_01=[fiche("P_sejour", boites=[]), fiche("P_chambre")], photo_03=[fiche("P_sejour", boites=[])],
                 photo_02=[{"porte": "P_sdb", "comme": "P_chambre", "encadrement": {"genre": "plat"}}])
    portes, poses, _ = poser(essai(), lu)
    sdb = portes["P_sdb"]["dessin_porte"]
    assert len(sdb["panneaux"]) == 3 and sdb["statut"] == "estime" and sdb["confiance"] == .6
    assert sdb["encadrement"]["genre"] == "plat" and "battant, couleur, poignée : comme P_chambre" in poses["P_sdb"]["source"]


def test_un_placard_et_un_dessin_choisi_par_une_personne_ne_sont_pas_touches():
    d = essai()
    d["pieces"][3]["nom"] = "Placard"  # la salle d'eau devient un placard : sa porte garde ses portes de placard (chantier 84)
    choisi = {"statut": "mesure", "source": "NT", "panneaux": [], "poignee": {"genre": "bouton_rond", "couleur": "laiton"}}
    next(o for o in d["ouvertures"] if o["id"] == "P_chambre")["dessin_porte"] = choisi
    portes, poses, journal = poser(d, lecture(photo_01=[fiche("P_chambre"), fiche("P_sdb"), fiche("P_sejour")]))
    assert "dessin_porte" not in portes["P_sdb"] and portes["P_chambre"]["dessin_porte"] == choisi and set(poses) == {"P_entree", "P_sejour"}
    assert any("placard" in ligne for ligne in journal)


def test_un_passage_sans_porte_n_a_ni_battant_ni_sens():
    lu = lecture(photo_01=[{"porte": "P_sejour", "battants": 0, "gonds": "gauche", "s_ouvre": "vers_nous"},
                           {"porte": "P_sdb", "battants": 0, "encadrement": {"genre": "moulure"}}])
    portes, _, _ = poser(essai(), lu, fiche=place((1.4, 1.0, 1.4, 0.0, 0.0, 700, 603, 400)))
    assert portes["P_sejour"]["dessin_porte"]["battants"] == 0 and portes["P_sejour"]["dessin_porte"]["encadrement"]["genre"] == "aucun"
    assert portes["P_sdb"]["dessin_porte"]["encadrement"]["genre"] == "moulure" and "sens" not in portes["P_sejour"]
    pieces = {p["id"] for p in habillage.portes_du_plan(Logement.model_validate({**essai(), "ouvertures": list(portes.values())}))}
    assert not any(p.startswith("P_sejour__") for p in pieces)
    assert {p for p in pieces if p.startswith("P_sdb__")} == {"P_sdb__chambranle_a", "P_sdb__chambranle_b"}


def test_une_porte_tres_large_jamais_vue_a_deux_battants():
    d = essai()
    next(o for o in d["ouvertures"] if o["id"] == "P_chambre")["largeur"] = 1.4
    battants = {i: o["dessin_porte"]["battants"] for i, o in poser(d)[0].items() if o["type"] == "porte"}
    assert battants == {"P_entree": 1, "P_sejour": 1, "P_chambre": 2, "P_sdb": 1}


def test_la_partie_vitree_au_dessus_d_une_porte_agrandit_l_ouverture_une_seule_fois():
    lu = lecture(photo_01=[fiche("P_sejour", imposte={"haut": 15, "carreaux": 3})])
    d = essai()
    un, _ = dp.appliquer(d, lu)
    deux, _ = dp.appliquer(un, lu)  # la chaîne reprise
    (a, b) = (next(o for o in x["ouvertures"] if o["id"] == "P_sejour") for x in (un, deux))
    assert a["hauteur"] == pytest.approx(2.04 * 1.15, abs=.002) and b["hauteur"] == pytest.approx(a["hauteur"], abs=.002)
    assert a["hauteur"] * a["dessin_porte"]["imposte"]["bas"] == pytest.approx(2.04, abs=.002) and len(a["dessin_porte"]["imposte"]["montants"]) == 2


# ------------------------------------------------------------------------------------------------------------- la couleur


def photo(couleur, mur=(214, 214, 212)):
    """Une photo : un mur à gauche, un battant à droite."""
    image = np.empty((800, 1206, 3), np.uint8)
    image[:, :600], image[:, 600:] = mur, couleur
    return image


def couleur_de(mot: str, rgb, **mur):
    f = fiche("P_sejour", couleur=mot, couleur_ici=[900, 400], blanc_ici=[300, 400])
    portes, poses, _ = poser(essai(), lecture(photo_01=[f]), image=lambda nom: photo(rgb, **mur))
    return portes["P_sejour"]["dessin_porte"].get("couleur"), poses["P_sejour"]["doutes"]


def test_un_blanc_se_dit_et_ne_se_mesure_pas():
    """Un battant ouvert ne reçoit pas la même lumière que le mur : une porte blanche à l'ombre n'est pas grise."""
    assert couleur_de("blanc", (150, 148, 140)) == (None, [])


def test_la_teinte_se_mesure_a_cote_d_un_mur_blanc_et_la_clarte_reste_pres_du_mot():
    bleue, doutes = couleur_de("bleu_fonce", (52, 74, 100))
    assert doutes == [] and bleue[2] > bleue[1] > bleue[0]
    jaunie, _ = couleur_de("bleu_fonce", (52, 72, 88), mur=(214, 208, 186))  # la même porte et le même mur, sous une lampe jaune
    assert np.abs(np.array(jaunie) - bleue).max() <= 8
    a_l_ombre, _ = couleur_de("bleu_fonce", (30, 43, 58))
    dite = murs_photos.lineaire(np.array(dp.COULEURS["bleu_fonce"], float)) @ dp.CLARTE
    assert murs_photos.lineaire(np.array(a_l_ombre, float)) @ dp.CLARTE == pytest.approx(dite / dp.CLARTE_TENUE, rel=.03)


def test_une_porte_blanche_a_l_ombre_dite_beige_reste_blanche():
    """La porte d'entrée d'app-004 (26/12/2026) : au fond du couloir, la porte et le mur blanc qui la touche ont les mêmes pixels beiges."""
    posee, doutes = couleur_de("beige", (136, 119, 103), mur=(142, 125, 111))
    assert posee is None and len(doutes) == 1 and "blanc cassé" in doutes[0]
    beige, doutes = couleur_de("beige", (112, 92, 68), mur=(142, 125, 111))  # une vraie porte beige, dans la même ombre
    assert doutes == [] and beige[0] > beige[1] > beige[2]


def test_sans_la_photo_la_couleur_dite_est_posee_et_c_est_dit():
    f = fiche("P_sejour", couleur="bleu_fonce", couleur_ici=[900, 400], blanc_ici=[300, 400])
    portes, _, journal = poser(essai(), lecture(photo_01=[f]), image=lambda nom: None)
    assert portes["P_sejour"]["dessin_porte"]["couleur"] == list(dp.COULEURS["bleu_fonce"]) and any("introuvable" in ligne for ligne in journal)


def test_un_reflet_d_une_autre_teinte_laisse_la_couleur_du_mot():
    posee, doutes = couleur_de("rouge", (60, 90, 140))
    assert posee == list(dp.COULEURS["rouge"]) and len(doutes) == 1 and "rouge" in doutes[0]


def test_un_encadrement_peut_etre_peint_comme_sa_porte():
    f = fiche("P_sejour", couleur="vert_fonce", encadrement={"genre": "moulure", "couleur": "comme_la_porte"})
    porte = poser(essai(), lecture(photo_01=[f]))[0]["P_sejour"]["dessin_porte"]
    assert porte["encadrement"]["couleur"] == porte["couleur"] == list(dp.COULEURS["vert_fonce"])


# ------------------------------------------------------------------------------------------------------------- le sens


def place(cam) -> dict:
    return {"cameras": {"photo-01": {"camera": dict(zip(NOMS, cam)), "largeur": 1206, "hauteur": 800}}}


SENS = [(bout, cote) for bout in ("debut", "fin") for cote in ("gauche", "droite")]


@pytest.mark.parametrize("bout, cote", SENS)
@pytest.mark.parametrize("cam", [(5.6, 4.2, 1.4, -90.0, 0.0, 700, 603, 400), (5.6, 0.4, 1.4, 90.0, 0.0, 700, 603, 400)])  # de la chambre, de l'entrée
def test_les_gonds_vus_sur_la_photo_redonnent_le_sens_de_la_porte(bout, cote, cam):
    """Ce que montrerait la photo se calcule ici autrement, en projetant la porte : de quel côté tombent ses gonds, vers où elle s'ouvre."""
    d = essai()
    o = next(o for o in d["ouvertures"] if o["id"] == "P_chambre")  # sur un mur qui va vers +x : sa gauche est la chambre (+y)
    x = 4.9 + o["position"]
    gond, libre = (x, x + o["largeur"]) if bout == "debut" else (x + o["largeur"], x)
    a_gauche = projeter((gond, 2.15, 1.0), cam)[0] < projeter((libre, 2.15, 1.0), cam)[0]
    vers_nous = (cote == "gauche") == (cam[1] > 2.15)
    vue = {"porte": "P_chambre", "s_ouvre": "vers_nous" if vers_nous else "de_l_autre_cote"}
    ici, autre = ("gauche", "droite") if a_gauche else ("droite", "gauche")
    attendu = {"charniere": bout, "ouvre_vers": cote}
    assert dp.sens_lu({**vue, "gonds": ici}, o, d, cam) == attendu  # fermée
    assert dp.sens_lu({**vue, "ouverte": True, "accrochee": ici, "gonds": autre}, o, d, cam) == attendu  # ouverte : le côté du PASSAGE


def test_une_photo_prise_sur_le_seuil_ou_une_fiche_incomplete_ne_dit_pas_le_sens():
    d = essai()
    o = next(o for o in d["ouvertures"] if o["id"] == "P_chambre")
    complete = {"porte": "P_chambre", "gonds": "gauche", "s_ouvre": "vers_nous"}
    assert dp.sens_lu(complete, o, d, (5.6, 2.3, 1.4, 90, 0, 700, 603, 400)) is None  # l'appareil est dans l'épaisseur du mur ou presque
    assert dp.sens_lu({**complete, "s_ouvre": None}, o, d, (5.6, 4.2, 1.4, -90, 0, 700, 603, 400)) is None
    assert dp.sens_lu({**complete, "ouverte": True}, o, d, (5.6, 4.2, 1.4, -90, 0, 700, 603, 400)) is None


DE_L_ENTREE = (6.9, 0.5, 1.4, 125.0, 0.0, 700, 603, 400)


def coins_vus(o: dict, cam, bout: str = "debut", cote: str = "gauche", angle: float = 0.0) -> list[list[float]]:
    """Ce que la photo montre de P_chambre (mur de (4.9, 2.15) vers +x, sa gauche est la chambre) : son battant ouvert de `angle` degrés."""
    (large, haut), ep = dp.taille_du_battant(o, 1), next(m["epaisseur"] for m in essai()["murs"] if m["id"] == o["mur"])
    jeu, vers = (o["largeur"] - large) / 2, 1 if cote == "gauche" else -1
    gond = np.array([4.9 + o["position"] + (jeu if bout == "debut" else o["largeur"] - jeu), 2.15 + (vers * ep / 2 if angle else 0)])
    ferme, a = (1 if bout == "debut" else -1), np.radians(angle)
    libre = gond + large * np.array([ferme * np.cos(a), vers * np.sin(a)])
    un, autre = sorted(([projeter((*p, z), cam)[:2] for z in (haut, 0.0)] for p in (gond, libre)), key=lambda b: b[0][0])
    return [list(un[0]), list(autre[0]), list(autre[1]), list(un[1])]


def lue(o: dict, cam, bout: str, cote: str) -> dict:
    """La bonne lecture d'une porte grande ouverte : le côté du passage où elle est accrochée, et de quel côté du mur est son battant."""
    x = 4.9 + o["position"]
    gond, autre = (x, x + o["largeur"]) if bout == "debut" else (x + o["largeur"], x)
    return {"ouverte": True, "accrochee": "gauche" if projeter((gond, 2.15, 1.0), cam)[0] < projeter((autre, 2.15, 1.0), cam)[0] else "droite",
            "s_ouvre": "vers_nous" if (cote == "gauche") == (cam[1] > 2.15) else "de_l_autre_cote"}


@pytest.mark.parametrize("bout, cote", SENS)
def test_une_porte_grande_ouverte_lue_fermee_est_dite_a_relire(bout, cote):
    """La chambre d'app-004 (26/12/2026) : ouverte dans l'autre pièce, lue « fermée », la maquette l'ouvrait dans le séjour."""
    d = essai()
    o = next(o for o in d["ouvertures"] if o["id"] == "P_chambre")
    f = {"porte": "P_chambre", "coins": coins_vus(o, DE_L_ENTREE, bout, cote, 90)}
    assert dp.sens_retenu({**f, **lue(o, DE_L_ENTREE, bout, cote)}, o, d, DE_L_ENTREE) == ({"charniere": bout, "ouvre_vers": cote}, None)
    sens, doute = dp.sens_retenu({**f, "ouverte": False, "gonds": "gauche", "s_ouvre": "vers_nous"}, o, d, DE_L_ENTREE)
    assert sens is None and doute.startswith("lue fermée") and ("Chambre" if cote == "gauche" else "Entrée") in doute
    a_l_envers = lue(o, DE_L_ENTREE, "fin" if bout == "debut" else "debut", "droite" if cote == "gauche" else "gauche")
    assert dp.sens_retenu({**f, **a_l_envers}, o, d, DE_L_ENTREE)[1].startswith("lue ouverte autrement")


def test_une_porte_fermee_bien_lue_n_est_pas_mise_en_doute():
    d = essai()
    o = next(o for o in d["ouvertures"] if o["id"] == "P_chambre")
    f = {"porte": "P_chambre", "coins": coins_vus(o, DE_L_ENTREE), "ouverte": False, "gonds": "gauche", "s_ouvre": "de_l_autre_cote"}
    assert dp.sens_retenu(f, o, d, DE_L_ENTREE) == (dp.sens_lu(f, o, d, DE_L_ENTREE), None) and dp.sens_lu(f, o, d, DE_L_ENTREE) is not None


def test_des_coins_qui_ne_vont_avec_aucune_porte_se_disent_sans_effacer_la_lecture():
    d = essai()
    o = next(o for o in d["ouvertures"] if o["id"] == "P_chambre")
    a_moitie = np.array(coins_vus(o, DE_L_ENTREE))
    a_moitie[[1, 2]] = a_moitie[[0, 3]] + 0.35 * (a_moitie[[1, 2]] - a_moitie[[0, 3]])  # un tiers du battant, sans dire qu'il est coupé
    f = {"porte": "P_chambre", "coins": a_moitie.tolist(), "ouverte": False, "gonds": "gauche", "s_ouvre": "de_l_autre_cote"}
    sens, doute = dp.sens_retenu(f, o, d, DE_L_ENTREE)
    assert sens == dp.sens_lu(f, o, d, DE_L_ENTREE) and "coupee" in doute


def test_un_doute_sur_le_sens_est_dit_avec_ce_qui_est_pose():
    o = next(o for o in essai()["ouvertures"] if o["id"] == "P_chambre")
    f = fiche("P_chambre", coins=coins_vus(o, DE_L_ENTREE, "debut", "gauche", 90), ouverte=False, s_ouvre="vers_nous")
    portes, poses, journal = poser(essai(), lecture(photo_01=[f]), fiche=place(DE_L_ENTREE))
    assert "sens" not in portes["P_chambre"] and "à relire" in poses["P_chambre"]["doutes"][0] and any("à relire" in ligne for ligne in journal)


def test_le_sens_lu_est_pose_sans_toucher_a_celui_qui_est_deja_dit():
    cam = (5.6, 4.2, 1.4, -90.0, 0.0, 700, 603, 400)  # de la chambre, vers la porte de l'entrée
    lu = lecture(photo_01=[fiche("P_chambre", gonds="droite", s_ouvre="vers_nous")])
    portes, _, journal = poser(essai(), lu, fiche=place(cam))
    assert portes["P_chambre"]["sens"] == {"charniere": "debut", "ouvre_vers": "gauche"} and any("gonds au début" in ligne for ligne in journal)
    d = essai()
    dit = {"charniere": "fin", "ouvre_vers": "gauche"}
    next(o for o in d["ouvertures"] if o["id"] == "P_chambre")["sens"] = dict(dit)
    portes, _, journal = poser(d, lu, fiche=place(cam))
    assert portes["P_chambre"]["sens"] == dit and any("rien changé" in ligne for ligne in journal)


def test_un_sens_lu_qui_barrerait_un_passage_n_est_pas_pose(monkeypatch):
    from moteur import sens_des_portes

    monkeypatch.setattr(sens_des_portes, "_barre_un_passage", lambda *a: True)
    lu = lecture(photo_01=[fiche("P_chambre", gonds="droite", s_ouvre="vers_nous")])
    portes, _, journal = poser(essai(), lu, fiche=place((5.6, 4.2, 1.4, -90.0, 0.0, 700, 603, 400)))
    assert "sens" not in portes["P_chambre"] and any("barrerait" in ligne for ligne in journal)


# ------------------------------------------------------------------------------------------------------------- l'outil


def test_l_outil_ecrit_une_copie_et_s_arrete_sur_un_defaut(tmp_path):
    chemin = RACINE / "outils" / "lecture_photos" / "poser_portes_lues.py"
    spec = importlib.util.spec_from_file_location("poser_portes_lues", chemin)
    outil = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(outil)
    d = essai()
    cameras, portes = tmp_path / "cameras-photos.json", tmp_path / "portes.json"
    appareil = place((1.4, 3.3, 1.35, -32.0, 0.0, 690.0, 603.0, 400.0))
    cameras.write_text(json.dumps({"photos": str(tmp_path), "fichier": "{nom}.png", **appareil}), encoding="utf-8")
    portes.write_text(json.dumps(lecture(photo_01=[fiche("P_sejour")])), encoding="utf-8")
    sortie, poses = outil.poser(d, cameras, portes, journal=lambda *_: None)
    assert len(poses) == 4 and sortie != d == essai()
    portes.write_text(json.dumps(lecture(photo_01=[fiche("P_cave")])), encoding="utf-8")
    with pytest.raises(SystemExit, match="inconnue du plan"):
        outil.poser(d, cameras, portes)
