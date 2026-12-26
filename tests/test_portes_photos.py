"""Les portes lues sur les photos (moteur/portes_photos.py, outils/lecture_photos/preparer_portes.py) : ce qu'on demande, le contrôle de
la lecture, et les vrais coins d'un battant coupé par le bord de la photo. Décision de NT, 26/12/2026."""
import importlib.util
import json
import math
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import portes_photos as pp
from moteur.camera_photo import projeter

RACINE = Path(__file__).parent.parent
TAILLES, PORTES = {"photo-03": (1206, 800)}, {"O3", "O4"}
BONNE = {"porte": "O3", "battants": 1, "coins": [[100, 50], [300, 60], [300, 640], [100, 650]], "gonds": "gauche", "ouverte": False,
         "s_ouvre": "vers_nous", "couleur": "blanc", "couleur_ici": [200, 300], "blanc_ici": [50, 300], "matiere": "peinture", "finition": "satinee",
         "panneaux": [{"boite": [15, 5, 85, 48], "genre": "creux", "moulure": 3}, {"boite": [15, 52, 85, 95], "genre": "vitre", "carreaux": [2, 3]}],
         "poignee": {"genre": "bequille", "couleur": "metal", "y": 51}, "serrures": [56], "encadrement": {"genre": "moulure", "largeur": 12},
         "comme": "O4", "confiance": 0.9, "note": "vue de face"}


def lecture(**champs) -> dict:
    """Une photo qui montre une porte, une autre où aucune ne se voit. Un champ None est retiré de la fiche."""
    return {"format": pp.FORMAT, "photos": {"photo-03": [{k: v for k, v in {**BONNE, **champs}.items() if v is not None}], "photo-04": []}}


@pytest.fixture(scope="module")
def outil():
    chemin = RACINE / "outils" / "lecture_photos" / "preparer_portes.py"
    spec = importlib.util.spec_from_file_location("preparer_portes", chemin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------------------------------------------- ce qu'on demande


def test_la_lecture_connait_tous_les_mots_que_la_maquette_sait_poser():
    """Une sorte de panneau, de poignée ou d'encadrement ajoutée au logement sans être dite à la lecture ne serait jamais lue."""
    tour, dessin = pp.consigne_du_tour(), pp.consigne_du_dessin()
    assert all(mot in dessin for mot in (*pp.GENRES_DE_PANNEAU, *pp.POIGNEES, *pp.METAUX))
    assert all(mot in tour for mot in (*pp.COULEURS, *pp.MATIERES, *pp.FINITIONS, *pp.ENCADREMENTS, *pp.OUVERTURES, pp.COMME_LA_PORTE))


# --------------------------------------------------------------------------------------------------------- le contrôle


def test_une_bonne_lecture_n_a_pas_de_defaut():
    assert pp.controler(lecture(), TAILLES, PORTES) == []
    assert pp.controler(lecture()) == []  # sans connaître les photos ni le plan non plus
    assert pp.controler({"format": pp.FORMAT, "photos": {"photo-03": [{"porte": "O3", "encadrement": {"genre": "plat"}}]}}, TAILLES, PORTES) == []
    assert pp.controler({"format": pp.FORMAT, "photos": {"photo-03": [{"porte": "O3", "battants": 0}]}}, TAILLES, PORTES) == []


@pytest.mark.parametrize("champs, mot", [
    ({"porte": "O9"}, "inconnue du plan"),
    ({"poignées": 1}, "champ(s) inconnu(s)"),
    ({"couleur": "blanchâtre"}, "« couleur »"),
    ({"battants": 3}, "« battants »"),
    ({"gonds": "haut"}, "« gonds »"),
    ({"ouverte": "oui"}, "« ouverte »"),
    ({"ouverte": True}, "« accrochee »"),
    ({"comme": "O3"}, "« comme »"),
    ({"confiance": 90}, "« confiance »"),
    ({"couleur_ici": [1300, 200]}, "« couleur_ici »"),
    ({"coins": [[300, 60], [100, 50], [100, 650], [300, 640]]}, "désordre"),
    ({"coins": [[100, 50], [300, 60], [300, 640]]}, "4 points"),
    ({"coins": [[100, 50], [104, 50], [104, 85], [100, 85]]}, "minuscule"),
    ({"coins": [[100, 50], [2600, 60], [2600, 640], [100, 650]]}, "hors de la photo"),
    ({"coins": None}, "sans ses « coins »"),
    ({"coupee": ["droite", "bas"]}, "« coupee »"),
    ({"coupee": "droite"}, "« coupee »"),
    ({"panneaux": [{"boite": [15, 48, 85, 5], "genre": "creux"}]}, "« boite »"),
    ({"panneaux": [{"boite": [15, 5, 85, 48], "genre": "bombe"}]}, "genre du panneau 1"),
    ({"panneaux": [{"boite": [15, 5, 85, 48], "genre": "creux", "carreaux": [2, 2]}]}, "pas une vitre"),
    ({"panneaux": [{"boite": [15, 5, 85, 48], "genre": "vitre", "carreaux": [2]}]}, "« carreaux »"),
    ({"panneaux": [{"boite": [15, 5, 85, 48], "genre": "grand_cadre", "moulure": 0.06}]}, "« moulure »"),
    ({"panneaux": [{"boite": [15, 5, 85, 48], "genre": "creux"}, {"boite": [15, 40, 85, 95], "genre": "creux"}]}, "recouvre"),
    ({"rainures": {"sens": "debout", "nombre": 8}}, "« rainures » et des « panneaux »"),
    ({"panneaux": [], "rainures": {"sens": "debout"}}, "« rainures »"),
    ({"poignee": {"genre": "poignée"}}, "genre de poignée"),
    ({"poignee": {"genre": "bequille", "couleur": "chrome"}}, "couleur de la poignée"),
    ({"serrures": 56}, "« serrures »"),
    ({"judas": -3}, "« judas »"),
    ({"encadrement": {"genre": "moulure", "largeur": 0.12}}, "largeur"),
    ({"imposte": {"carreaux": 3}}, "« imposte »"),
])
def test_un_defaut_de_lecture_est_dit(champs, mot):
    defauts = pp.controler(lecture(**champs), TAILLES, PORTES)
    assert len(defauts) == 1 and mot in defauts[0] and defauts[0].startswith("photo-03 "), defauts


def test_la_meme_porte_deux_fois_sur_une_photo_et_un_autre_format_sont_dits():
    double = lecture()
    double["photos"]["photo-03"].append({"porte": "O3"})
    assert "dite 2 fois" in pp.controler(double, TAILLES, PORTES)[0]
    assert "format" in pp.controler({"photos": {}})[0]


# ------------------------------------------------------------------------------------- les vrais coins d'un battant coupé

LARGE, HAUT, PRES = 0.73, 2.03, (0.0, 0.0, 1.40, 90.0, 0.0, 690.0, 603.0, 400.0)  # un appareil tourné vers +y


def battant_vu(pied, biais: float, cam) -> np.ndarray:
    """Les quatre coins, en pixels, d'un battant debout posé en `pied` et tourné de `biais` degrés."""
    a = np.array(pied, float)
    b = a + LARGE * np.array([math.cos(math.radians(biais)), math.sin(math.radians(biais))])
    return np.array([projeter((*p, z), cam)[:2] for p, z in ((a, .01 + HAUT), (b, .01 + HAUT), (b, .01), (a, .01))])


def couper(coins: np.ndarray, cote: str, part: float) -> list[list[float]]:
    """Le battant dont il manque `part`, d'un côté : les deux coins de ce côté reculent le long de ses bords."""
    c = coins.copy()
    for ici, vers in {"droite": ((1, 0), (2, 3)), "gauche": ((0, 1), (3, 2)), "bas": ((2, 1), (3, 0)), "haut": ((0, 3), (1, 2))}[cote]:
        c[ici] += part * (coins[vers] - coins[ici])
    return c.tolist()


@pytest.mark.parametrize("tangage", [0.0, -7.0])
@pytest.mark.parametrize("biais", [-48.0, 0.0, 35.0])
@pytest.mark.parametrize("cote", pp.BORDS)
def test_les_vrais_coins_d_un_battant_coupe_par_le_bord_de_la_photo(cote, biais, tangage):
    cam = (*PRES[:4], tangage, *PRES[5:])
    vrais = battant_vu((-0.3, 2.4), biais, cam)
    trouves = np.array(pp.completer_les_coins(couper(vrais, cote, 0.4), [cote], LARGE / HAUT, cam))
    assert np.abs(trouves - vrais).max() < 0.3


def test_un_battant_vu_en_entier_ou_sans_appareil_garde_ses_coins():
    coins = [[100, 50], [300, 60], [300, 640], [100, 650]]
    assert pp.completer_les_coins(coins, None, LARGE / HAUT, PRES) == coins
    assert pp.completer_les_coins(coins, ["droite"], LARGE / HAUT, None) == coins


def test_un_bord_a_la_hauteur_de_l_oeil_ne_dit_pas_sa_distance():
    """Il ne reste que le haut du battant, juste à la hauteur de l'appareil : rien ne se calcule, les coins vus sont gardés."""
    coins = [[500, 400], [700, 400], [700, 600], [500, 600]]
    assert pp.completer_les_coins(coins, ["bas"], LARGE / HAUT, PRES) == coins


# ------------------------------------------------------------------------------------------------------- les images à lire


def essai() -> dict:
    return json.loads((RACINE / "exemples" / "cas-test-00" / "logement.json").read_text(encoding="utf-8"))


SEJOUR = (1.4, 3.3, 1.35, -32.0, 0.0, 690.0, 603.0, 400.0)  # du séjour, vers sa porte et, à travers elle, l'entrée


def test_les_portes_a_chercher_sur_une_photo(outil):
    d = essai()
    montrees = {p["porte"]: p for p in outil.portes_montrees(d, SEJOUR, 1206, 800)}
    assert "P_sejour" in montrees and "P_chambre" not in montrees  # (celle de la chambre est derrière la cloison)
    u = [projeter((4.85, y, 1.0), SEJOUR)[0] for y in (0.6, 1.4)]  # les deux bords du passage
    x0, y0, x1, y1 = montrees["P_sejour"]["boite"]
    assert x0 < min(u) and max(u) < x1 and 0 <= x0 < x1 <= 1206 and 0 <= y0 < y1 <= 800
    contour = np.array(montrees["P_sejour"]["contour"])
    assert sorted({round(v) for v in contour[:, 0]}) == pytest.approx(sorted(u), abs=1.5)
    d["pieces"][3]["nom"] = "Placard"  # la salle d'eau devient un placard : sa porte ne se lit pas ici
    assert "P_sdb" in montrees and "P_sdb" not in {p["porte"] for p in outil.portes_montrees(d, SEJOUR, 1206, 800)}


@pytest.mark.parametrize("coupee", [None, "gauche"])
def test_le_battant_redresse_montre_ses_panneaux_a_leur_place(outil, coupee):
    """Un battant vu de biais, un panneau sombre peint dessus : redressé, le panneau tombe où il est, même si la photo coupe la porte."""
    o = next(o for o in essai()["ouvertures"] if o["id"] == "P_chambre")
    part = outil.proportion(o, 1)
    haut, large = HAUT, HAUT * part
    a, t = np.array([-0.9, 2.9]), np.array([math.cos(math.radians(40)), math.sin(math.radians(40))])

    def px(x: float, y: float) -> list[float]:
        """Un point du battant, dans la règle de 0 à 100 (y vers le bas)."""
        return list(projeter((*(a + t * large * x / 100), .01 + haut * (1 - y / 100)), PRES)[:2])

    image = np.full((800, 1206, 3), 120, np.uint8)
    for boite, gris in (([0, 0, 100, 100], 230), ([20, 10, 80, 60], 40)):
        x0, y0, x1, y1 = boite
        cv2.fillPoly(image, [np.round(np.array([px(x0, y0), px(x1, y0), px(x1, y1), px(x0, y1)]) * 16).astype(np.int32)], (gris,) * 3, shift=4)
    coins = np.array([px(0, 0), px(100, 0), px(100, 100), px(0, 100)])
    f = {"coins": coins.tolist()} if coupee is None else {"coins": couper(coins, coupee, 0.3), "coupee": [coupee]}
    droit, (x0, y0, w, h) = outil.a_plat(image, f, o, PRES)
    assert w / h == pytest.approx(part, abs=0.002)
    sombre = np.argwhere(droit[y0:y0 + h, x0:x0 + w, 0] < 100)
    trouve = [100 * sombre[:, 1].min() / w, 100 * sombre[:, 0].min() / h, 100 * sombre[:, 1].max() / w, 100 * sombre[:, 0].max() / h]
    assert trouve == pytest.approx([20, 10, 80, 60], abs=0.8)


# ------------------------------------------------------------------------------------------ la chaîne dit ce qui attend d'être lu


def test_les_portes_a_lire_sont_dites_puis_leur_dessin_puis_plus_rien(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(RACINE / "outils" / "lecture_photos"))
    import lectures_a_faire
    from moteur.camera_photo import NOMS

    logement, fiche_f, dossier = tmp_path / "logement.json", tmp_path / "cameras-photos.json", tmp_path / "lecture"
    logement.write_text(json.dumps(essai()), encoding="utf-8")
    dehors = (1.4, 3.3, 1.35, 120.0, 0.0, 690.0, 603.0, 400.0)  # du séjour, vers la fenêtre : aucune porte
    fiche_f.write_text(json.dumps({"photos": str(tmp_path), "fichier": "{nom}.png", "cameras": {
        nom: {"camera": dict(zip(NOMS, cam)), "largeur": 1206, "hauteur": 800} for nom, cam in (("photo-01", SEJOUR), ("photo-02", dehors))}}), encoding="utf-8")
    dossier.mkdir()
    (dossier / "lecture.json").write_text(json.dumps({"photos": {"photo-01": {}, "photo-02": {}}}), encoding="utf-8")
    monkeypatch.setattr("preparer_vitrages.cadres", lambda *a, **k: [])  # (les fenêtres : tests/test_hauteur_photos.py)
    portes = dossier / "portes.json"

    def a_lire() -> list:
        return lectures_a_faire.etat(logement, fiche_f, dossier, preparer=False)["portes"]

    assert a_lire() == [{"photo": "photo-01", "quoi": "tour"}]
    tour = {"porte": "P_sejour", "coins": BONNE["coins"], "gonds": "gauche"}
    portes.write_text(json.dumps({"format": pp.FORMAT, "photos": {"photo-01": [tour]}}), encoding="utf-8")
    assert a_lire() == [{"photo": "photo-01", "porte": "P_sejour", "quoi": "dessin"}]
    for fini in ({**tour, "panneaux": []}, {**tour, "panneaux": None}, {**tour, "rainures": {"sens": "debout", "nombre": 8}},
                 {"porte": "P_sejour", "encadrement": {"genre": "plat"}}):
        portes.write_text(json.dumps({"format": pp.FORMAT, "photos": {"photo-01": [fini]}}), encoding="utf-8")
        assert a_lire() == [], fini
    portes.write_text(json.dumps({"format": pp.FORMAT, "photos": {"photo-01": []}}), encoding="utf-8")
    assert a_lire() == []  # lue, et aucune porte ne s'y voit
    assert json.loads((dossier / "lectures-a-faire.json").read_text(encoding="utf-8"))["portes"] == []
