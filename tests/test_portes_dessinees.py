"""La porte dessinée d'après les photos, posée dans le logement (moteur/habillage.portes_du_plan) et ouverte dans le film
(moteur/cinema/navigation.py), sans Blender. Décision de NT, 26/12/2026."""
import json
import math
from pathlib import Path

import numpy as np
import pytest

from moteur import forme_portes as fp, habillage
from moteur.cinema import navigation
from moteur.logement import DessinPorte, Logement

CAS = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"
PANNEAUX = [{"debut": .14, "fin": .86, "bas": .05, "haut": .34, "genre": "creux"}, {"debut": .14, "fin": .86, "bas": .52, "haut": .94, "genre": "creux"}]


def dessin(**champs):
    return {"statut": "estime", "source": "photos (essai)", "panneaux": PANNEAUX, **champs}


def logement(porte="P_chambre", sens=None, **champs) -> dict:
    """Le logement d'essai, une porte dessinée (et son sens, s'il est dit)."""
    d = json.loads(CAS.read_text(encoding="utf-8"))
    o = next(o for o in d["ouvertures"] if o["id"] == porte)
    o["dessin_porte"] = dessin(**champs)
    if sens:
        o["sens"] = {"charniere": sens[0], "ouvre_vers": sens[1]}
    return d


def pieces(d: dict) -> dict[str, dict]:
    return {p["id"]: p for p in habillage.portes_du_plan(Logement.model_validate(d))}


def repere(d: dict, porte: str):
    """(le long du mur depuis le bord de l'ouverture, vers la gauche du mur, hauteur) de chaque point d'une pièce, et la porte."""
    o = next(o for o in d["ouvertures"] if o["id"] == porte)
    m = next(m for m in d["murs"] if m["id"] == o["mur"])
    a, b = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
    t = (b - a) / np.linalg.norm(b - a)
    n = np.array([-t[1], t[0]])

    def voir(p: dict) -> np.ndarray:
        q = np.asarray(p["sommets"], float)
        return np.stack([(q[:, :2] - a) @ t - o["position"], (q[:, :2] - a) @ n, q[:, 2]], 1)
    return voir, o, m


TOUS_LES_SENS = [None, *((bout, cote) for bout in ("debut", "fin") for cote in ("gauche", "droite"))]


@pytest.mark.parametrize("sens", TOUS_LES_SENS)
@pytest.mark.parametrize("porte", ["P_chambre", "P_sejour"])  # un mur couché, un mur debout
def test_le_battant_reste_dans_son_ouverture_et_la_poignee_est_loin_des_gonds(porte, sens):
    d = logement(porte, sens, serrures=[.4], judas=.72)
    voir, o, m = repere(d, porte)
    p = pieces(d)
    assert set(p) == {f"{porte}__{x}" for x in ("battant", "poignee_1", "poignee_2", "chambranle_a", "chambranle_b")}
    for x in p.values():
        assert fp.aretes_ouvertes(x["faces"]) == 0 and fp.volume(x["sommets"], x["faces"]) > 0, x["id"]
        assert x["element"] == porte
    l, bati = o["largeur"], habillage.BATI_PORTE
    b = voir(p[f"{porte}__battant"])
    assert b[:, 0].min() >= bati and b[:, 0].max() <= l - bati  # entre les montants du bâti
    assert b[:, 2].min() == pytest.approx(habillage.JEU_SOL) and b[:, 2].max() <= o["hauteur"] - bati
    assert np.abs(b[:, 1]).max() <= m["epaisseur"] / 2 + 1e-6  # il ne dépasse pas du mur
    if sens:  # … et il est du côté où il s'ouvre
        assert b[:, 1].mean() * (1 if sens[1] == "gauche" else -1) > 0.01
    gonds = 0.0 if sens is None or sens[0] == "debut" else l
    for k, cote in ((1, 1), (2, -1)):
        q = voir(p[f"{porte}__poignee_{k}"])
        axe = l - bati - habillage.JEU_BATTANT - fp.AXE_DE_LA_POIGNEE
        bout = q[np.argmax(np.abs(q[:, 0] - (axe if gonds == 0.0 else l - axe)))]  # le bout de la béquille
        assert abs(q[:, 0].mean() - gonds) > l / 2  # loin des gonds
        assert abs(bout[0] - gonds) < abs((axe if gonds == 0.0 else l - axe) - gonds)  # … et elle pointe vers eux
        assert cote * (q[:, 1].mean() - b[:, 1].mean()) > 0  # une de chaque côté du battant
        assert q[:, 2].max() > 1.40  # le judas, tout en haut


def test_les_pieces_scellees_restent_des_briques():
    """Le bâti ne rentre ni dans le mur, ni dans le battant ; l'ancienne porte (battant et poignées en boîtes) n'est plus là."""
    d = logement(sens=("fin", "droite"))
    voir, o, m = repere(d, "P_chambre")
    briques = [b for b in habillage.menuiseries(Logement.model_validate(d)) if b.element == "P_chambre"]
    assert {b.id.split("__")[1] for b in briques} == {"montant_1", "montant_2", "traverse_haut", "butee_1", "butee_2", "butee_haut"}
    battant = voir(pieces(d)["P_chambre__battant"])
    for b in briques:
        q = voir({"sommets": [(x, y, z) for x, y in b.contour for z in (b.z_bas, b.z_haut)]})
        assert q[:, 0].min() >= -1e-9 and q[:, 0].max() <= o["largeur"] + 1e-9 and np.abs(q[:, 1]).max() <= m["epaisseur"] / 2 + 1e-9
        assert any(q[:, i].min() >= battant[:, i].max() - 1e-6 or q[:, i].max() <= battant[:, i].min() + 1e-6 for i in range(3)), b.id


def test_une_porte_sans_dessin_ne_change_pas():
    sans = json.loads(CAS.read_text(encoding="utf-8"))
    avec = logement("P_sdb")

    def autres(d):
        return [b for b in habillage.menuiseries(Logement.model_validate(d)) if b.element != "P_sdb"]
    assert autres(sans) == autres(avec)
    assert habillage.portes_du_plan(Logement.model_validate(sans)) == []
    noms = {b.id for b in habillage.menuiseries(Logement.model_validate(sans)) if b.element == "P_sdb"}
    assert {"P_sdb__battant", "P_sdb__poignee_1", "P_sdb__chambranle_a_1"} <= noms


def test_les_couleurs_sont_dans_le_nom_de_la_matiere():
    p = pieces(logement(couleur=[63, 74, 82], finition="mate", poignee={"genre": "bequille_plaque", "couleur": "laiton"},
                        encadrement={"genre": "moulure", "couleur": [240, 238, 230]}))
    assert p["P_chambre__battant"]["materiaux"] == ["porte_mate#3f4a52"]
    assert p["P_chambre__poignee_1"]["materiaux"] == ["laiton"] and p["P_chambre__chambranle_a"]["materiaux"] == ["porte#f0eee6"]
    assert pieces(logement())["P_chambre__battant"]["materiaux"] == ["porte_interieure"]  # couleur non lue : le blanc cassé d'avant
    assert pieces(logement(couleur=[120, 70, 40], matiere="bois"))["P_chambre__battant"]["materiaux"] == ["porte_bois#784628"]


def test_une_porte_de_deux_couleurs():
    """La première couleur est celle de la face vue de la GAUCHE du mur, l'autre celle vue de sa droite."""
    d = logement(couleur=[250, 250, 250], couleur_autre_face=[30, 60, 90])
    p = pieces(d)["P_chambre__battant"]
    assert p["materiaux"] == ["porte#fafafa", "porte#1e3c5a"]
    q = repere(d, "P_chambre")[0](p)
    for face, matiere in zip(p["faces"], p["matieres"]):
        n = q[face][:, 1]
        if n.max() - n.min() < 1e-6 and abs(n[0]) > fp.EPAISSEUR / 2 - 1e-6:  # une face bien à plat, devant ou derrière
            assert matiere == (0 if n[0] > 0 else 1)


def test_l_encadrement_lu_decide_de_la_place_des_plinthes():
    """Plus large ou plus étroit que les 6,5 cm d'avant : les plinthes s'arrêtent contre lui ; sans encadrement, contre le mur."""
    def ouverture(**champs):
        o = next(o for o in Logement.model_validate(logement(**champs)).ouvertures if o.id == "P_chambre")
        return habillage.largeur_du_chambranle(o)
    assert ouverture() == habillage.LARGEUR_CHAMBRANLE
    assert ouverture(encadrement={"genre": "aucun"}) == 0.0
    assert ouverture(encadrement={"genre": "plat", "largeur": .15}) > habillage.LARGEUR_CHAMBRANLE
    assert ouverture(encadrement={"genre": "plat", "largeur": .06}) < habillage.LARGEUR_CHAMBRANLE
    d = logement(encadrement={"genre": "plat", "largeur": .15})
    voir, o, _ = repere(d, "P_chambre")
    c = voir(pieces(d)["P_chambre__chambranle_a"])
    dehors = -c[:, 0].min()
    assert dehors == pytest.approx(ouverture(encadrement={"genre": "plat", "largeur": .15}), abs=1e-4)


def test_un_passage_sans_porte():
    """Les photos ne montrent ni battant ni charnière : rien n'est posé dans l'ouverture, on y passe, et rien ne tourne."""
    d = logement(battants=0, panneaux=[], encadrement={"genre": "aucun"})
    assert pieces(d) == {}
    assert [b for b in habillage.menuiseries(Logement.model_validate(d)) if b.element == "P_chambre"] == []
    porte = next(p for p in navigation._portes(d, set(), {}) if p["id"] == "P_chambre")  # même si la pièce n'est pas visitée
    assert porte["sans_battant"] and "gond" not in porte and navigation.battants_de(porte) == []
    assert navigation.battants_vus([porte]) == [] and navigation.battants_du_vol(d, [porte]) == [porte]
    encadre = logement(battants=0, panneaux=[], encadrement={"genre": "plat"})
    assert set(pieces(encadre)) == {"P_chambre__chambranle_a", "P_chambre__chambranle_b"}
    assert {b.id.split("__")[1] for b in habillage.menuiseries(Logement.model_validate(encadre)) if b.element == "P_chambre"} == {
        "montant_1", "montant_2", "traverse_haut"}


def test_la_camera_passe_par_un_passage_sans_porte_et_par_deux_battants():
    """Le film : un passage sans porte est toujours ouvert et ne gêne pas ; deux battants ouverts laissent passer entre eux."""
    ouverte = navigation.portes_ouvertes(json.loads(CAS.read_text(encoding="utf-8")))
    sol = navigation.sol_atteignable(json.loads(CAS.read_text(encoding="utf-8")), ouverte)
    for champs in ({"battants": 0, "panneaux": [], "encadrement": {"genre": "aucun"}}, {"battants": 2}):
        d = logement("P_sejour", **champs)
        for porte in navigation.portes_ouvertes(d), navigation.portes_ouvertes(d, film=False):
            assert "P_sejour" in {p["id"] for p in porte}
            assert navigation.sol_atteignable(d, porte) > sol - 0.6
        for p in navigation.portes_pour_une_photo(d, 2.0, 2.0, 0.0):  # prêtes à écrire dans la fiche d'une vue
            assert "battant" not in p and "battant" not in p.get("second", {}) and "_sens" not in p
            json.dumps(p)


def tourner(q: np.ndarray, centre, degres: float) -> np.ndarray:
    c, s = math.cos(math.radians(degres)), math.sin(math.radians(degres))
    v = q[:, :2] - np.asarray(centre, float)
    return np.column_stack([np.asarray(centre)[0] + v[:, 0] * c - v[:, 1] * s, np.asarray(centre)[1] + v[:, 0] * s + v[:, 1] * c, q[:, 2]])


def test_les_gonds_a_l_autre_bout_font_faire_un_demi_tour_au_battant():
    """Personne n'a dit le sens, et le film met les gonds au bout du mur : après le demi-tour, la porte est exactement celle que
    la maquette aurait construite avec ce sens (au milieu du mur près) : poignée loin des gonds, béquille tournée vers eux."""
    d = logement("P_chambre")
    porte = navigation._portes(d, None, {"P_chambre": (True, False)})
    porte = next(p for p in porte if p["id"] == "P_chambre")
    assert "glisser_poignee" not in porte
    voir, o, _ = repere(d, "P_chambre")
    dite = pieces(logement("P_chambre", ("fin", "gauche")))
    for nom, p in pieces(d).items():
        if "chambranle" in nom:
            continue
        autre = nom.replace("poignee_1", "x").replace("poignee_2", "poignee_1").replace("x", "poignee_2")  # la face d'avant passe derrière
        a = voir({"sommets": tourner(np.asarray(p["sommets"], float), porte["demi_tour"], 180.0)})
        b = voir(dite[autre])
        assert np.allclose(np.sort(a[:, 0]), np.sort(b[:, 0]), atol=1e-4) and np.allclose(np.sort(a[:, 2]), np.sort(b[:, 2]), atol=1e-4)
    # une porte sans dessin garde l'ancienne règle, une porte de deux couleurs garde ses gonds
    ancienne = next(p for p in navigation._portes(json.loads(CAS.read_text(encoding="utf-8")), None, {"P_chambre": (True, False)}) if p["id"] == "P_chambre")
    assert "glisser_poignee" in ancienne and "demi_tour" not in ancienne


def test_une_porte_a_deux_battants_s_ouvre_des_deux_cotes():
    d = logement("P_sejour", battants=2)
    p = pieces(d)
    voir, o, _ = repere(d, "P_sejour")
    un, autre = voir(p["P_sejour__battant"]), voir(p["P_sejour__battant_second"])
    assert un[:, 0].max() < o["largeur"] / 2 + 0.05 and autre[:, 0].min() > o["largeur"] / 2 - 0.05
    assert "P_sejour__poignee_1" in p
    porte = next(q for q in navigation._portes(d, None, {}, film=False) if q["id"] == "P_sejour")
    assert porte["second"]["angle_deg"] == -porte["angle_deg"]
    assert np.linalg.norm(np.subtract(porte["gond"], porte["second"]["gond"])) == pytest.approx(o["largeur"], abs=1e-3)
    rectangles = navigation.battants_de(porte)
    assert len(rectangles) == 2 and all(np.linalg.norm(np.subtract(r[1], r[0])) < o["largeur"] / 2 for r in rectangles)
    # ce que le film garde (gonds et angles) suffit à les remettre au même endroit
    refaits = navigation.battants_du_vol(d, [navigation.sans_rectangles(porte)])[0]
    assert np.allclose(navigation.battants_de(refaits), rectangles, atol=2e-3)
    assert "battant" not in navigation.sans_rectangles(porte)["second"]
    # deux battants ouverts d'équerre du même côté : chacun, tourné autour de ses gonds, sort de l'ouverture du même côté
    q1 = voir({"sommets": tourner(np.asarray(p["P_sejour__battant"]["sommets"], float), porte["gond"], porte["angle_deg"])})
    q2 = voir({"sommets": tourner(np.asarray(p["P_sejour__battant_second"]["sommets"], float), porte["second"]["gond"], porte["second"]["angle_deg"])})
    assert np.sign(q1[:, 1].mean()) == np.sign(q2[:, 1].mean())
    assert np.ptp(q1[:, 0]) < 0.1 and np.ptp(q2[:, 0]) < 0.1 and abs(q1[:, 0].mean() - q2[:, 0].mean()) > o["largeur"] - 0.15


def test_une_imposte_vitree_au_dessus():
    d = logement("P_sejour", imposte={"bas": .85, "montants": [[.48, .52]]})
    next(o for o in d["ouvertures"] if o["id"] == "P_sejour")["hauteur"] = 2.4
    briques = {b.id.split("__")[1]: b for b in habillage.menuiseries(Logement.model_validate(d)) if b.element == "P_sejour"}
    assert {"traverse_imposte", "vitre_imposte", "petit_bois_imposte_1"} <= set(briques)
    battant = repere(d, "P_sejour")[0](pieces(d)["P_sejour__battant"])
    assert battant[:, 2].max() < briques["traverse_imposte"].z_bas < briques["vitre_imposte"].z_bas


@pytest.mark.parametrize("champs", [
    {"panneaux": [PANNEAUX[0], {**PANNEAUX[1], "bas": .2}]},  # deux panneaux qui se recouvrent
    {"rainures_debout": [.5]},  # des panneaux et des rainures
    {"panneaux": [], "rainures_debout": [.5], "rainures_couchees": [.5]},
    {"poignee": {"genre": "anneau"}},
])
def test_un_dessin_incoherent_est_refuse(champs):
    with pytest.raises(ValueError):
        DessinPorte.model_validate(dessin(**champs))
