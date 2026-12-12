"""Le carrelage mural dessiné sur mesure (semaine en autonomie, 30/11/2026) : format, pose, image qui ferme, branchement."""
import json
from pathlib import Path

import numpy as np
import pytest

from moteur import carrelage_sur_mesure as csm
from moteur import murs_photos as mp
from moteur.habillage import carrelages_sur_mesure, materiau_du_revetement, plan_habille
from moteur.logement import Logement, RevetementMur
from moteur.matieres import sorte

CAS_TEST_00 = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"


def test_l_image_est_carree_et_contient_un_nombre_entier_de_carreaux():
    for carreau, pose in (((0.15, 0.075), "decalee"), ((0.60, 0.30), "droite"), ((0.20, 0.20), "droite"), ((0.40, 0.10), "decalee"),
                          ((0.25, 0.40), "droite"), ((0.33, 0.33), "droite")):
        f = csm.fiche(carreau=carreau, pose=pose)
        c, n, m = csm.cote(f)
        assert n >= 1 and m >= 1 and c == pytest.approx(n * f["carreau"][0], abs=1e-3)
        assert abs(m * f["carreau"][1] - c) / c < 0.08  # la hauteur des carreaux bouge au plus de quelques pour cent pour fermer
        if pose == "decalee":
            assert m % 2 == 0  # un nombre pair de rangs : le décalage d'un demi-carreau se raccorde d'une image à la suivante
        assert 0.6 <= c <= csm.COTE_MAX_M + 1e-6


def test_le_dessin_metro_carreaux_joints_et_rangs_decales():
    f = csm.fiche(carreau=(0.15, 0.075), pose="decalee", couleur=(240, 240, 236))
    d = csm.dessiner(f)
    couleur, brillance = d["couleur"], d["brillance"]
    assert couleur.shape[0] == couleur.shape[1] and couleur.shape == d["relief"].shape == brillance.shape
    n, m = d["carreaux"]
    lw, lh = couleur.shape[1] / n, couleur.shape[0] / m
    milieu = couleur[int(lh / 2), int(lw / 2)]  # le cœur d'un carreau
    joint = couleur[0, int(lw / 2)]  # le joint entre deux rangs
    assert int(milieu.sum()) > int(joint.sum()) and abs(int(milieu[0]) - 240) <= 6
    assert brillance[int(lh / 2), int(lw / 2), 0] < 60 < brillance[0, int(lw / 2), 0]  # carreau brillant, joint mat
    # rang du dessous décalé d'un demi-carreau : sous le cœur du carreau du premier rang passe un joint vertical
    assert int(couleur[int(1.5 * lh), int(lw / 2)].sum()) < int(milieu.sum()) - 20
    # le même carrelage redessiné est le même, au pixel près (tirage des nuances reproductible)
    assert np.array_equal(csm.dessiner(f)["couleur"], couleur)


def test_les_mots_de_la_lecture_donnent_le_format():
    assert csm.format_dit("blanche, carreaux métro") == ((0.15, 0.075), "decalee")
    assert csm.format_dit("grands carreaux beiges")[0] == (0.60, 0.30) and csm.format_dit("beige") is None
    metro = mp.carrelage_dit("faience", "blanche, carreaux métro", [238, 238, 232])
    assert metro["carreau"] == [0.15, 0.075] and metro["pose"] == "decalee" and metro["fini"] == "brillant"
    assert mp.carrelage_dit("carrelage", "grands carreaux beiges", [205, 190, 168])["fini"] == "satine"
    assert mp.carrelage_dit("faience", "blanche", None)["couleur"] == list(mp.BLANC_DIT)  # dit blanc, non mesuré : blanc
    assert mp.carrelage_dit("faience", "bleue", None) is None  # une couleur ne se devine pas


def test_un_mur_carrele_passe_dans_la_maquette(tmp_path):
    brut = json.loads(CAS_TEST_00.read_text(encoding="utf-8"))
    piece = brut["pieces"][0]
    c = piece["contour"]
    fiche = csm.fiche(carreau=(0.15, 0.075), pose="decalee", couleur=(240, 240, 236))
    piece["revetements"] = [{"de": c[0], "a": c[1], "matiere": "carrelage_sur_mesure", "carrelage": fiche, "statut": "estime", "source": "photos"}]
    logement = Logement.model_validate(brut)
    assert list(carrelages_sur_mesure(logement)) == [csm.nom(fiche)]
    plan = plan_habille(logement)
    peaux = [b for b in plan["briques"] if b["id"].startswith("peau__")]
    assert peaux and all(b["materiau"].startswith(csm.nom(fiche) + "^") for b in peaux)  # posé dans le sens de son mur
    assert plan["carrelages_sur_mesure"] == {csm.nom(fiche): fiche} and plan["sortes_sols"][csm.nom(fiche)] == "carrelage"
    assert sorte(peaux[0]["materiau"]) == "carrelage" and csm.est_sur_mesure(peaux[0]["materiau"])
    ecrit = csm.ecrire(fiche, tmp_path)
    assert all((Path(ecrit["dossier"]) / f).is_file() for f in ("couleur.jpg", "relief.jpg", "brillance.jpg", "fiche.json"))
    assert ecrit["taille_image_m"][0] == ecrit["taille_image_m"][1] and csm.ecrire(fiche, tmp_path)["identifiant"] == ecrit["identifiant"]
    with pytest.raises(ValueError):  # un carrelage sur mesure sans sa fiche
        RevetementMur(de=(0, 0), a=(2, 0), matiere="carrelage_sur_mesure", statut="estime", source="photos")
    assert materiau_du_revetement(RevetementMur(de=(0, 0), a=(2, 0), couleur=(1, 2, 3), statut="estime", source="photos"), 90.0) == "peinture#010203"


def test_appliquer_pose_un_carrelage_avec_sa_couleur_mesuree():
    logement = {"pieces": [{"id": "salle_d_eau_1", "contour": [[0, 0], [2, 0], [2, 2], [0, 2]]}]}
    fiche = mp.carrelage_dit("faience", "blanche, carreaux métro", [236, 234, 228])
    mesures = [{"photo": "photo-08", "piece": "salle_d_eau_1", "cote": 0, "de": [0, 0], "a": [2, 0], "bas": 0.9, "haut": 1.5, "sorte": "faience",
                "dit": "blanche, carreaux métro", "couleur": fiche["couleur"], "carrelage": fiche, "raison": None}]
    apres, pans, doutes = mp.appliquer(logement, mesures)
    r = apres["pieces"][0]["revetements"][0]
    assert r["matiere"] == "carrelage_sur_mesure" and r["carrelage"]["pose"] == "decalee" and r["carrelage"]["couleur"] == [236, 234, 228]
    assert r["bas"] == 0.9 and r["haut"] == 1.5 and pans[0]["sorte"] == "faience" and doutes == []
    Logement.model_validate({"schema": "x"} | {}) if False else None  # (le format complet est vérifié par test_un_mur_carrele…)


def test_la_taille_lue_des_carreaux_passe_avant_les_mots():
    # (12/12/2026, NT devant la base) « grands carreaux » valait 60 × 30 cm d'office : la salle de bains d'app-002 a des carrés
    # de 60 cm ; une faïence sans mot valait 20 × 20 : celle d'app-001 a de petits carreaux de 10 cm, de plusieurs tons
    lus = mp.carrelage_dit("carrelage", "grands carreaux beiges", [205, 190, 168], {"largeur_m": 0.6, "hauteur_m": 0.6})
    assert lus["carreau"] == [0.6, 0.6] and lus["pose"] == "droite" and lus["fini"] == "satine"
    petits = mp.carrelage_dit("faience", "beige", [200, 190, 175], {"largeur_m": 0.1, "hauteur_m": 0.1, "nuances": True})
    assert petits["carreau"] == [0.1, 0.1] and petits["nuance"] == mp.NUANCE_DITE > mp.carrelage_dit("faience", "beige", [200, 190, 175])["nuance"]
    # la pose lue passe aussi avant celle des mots ; sans taille lue, rien ne change
    assert mp.carrelage_dit("faience", "blanche, carreaux métro", None, {"largeur_m": 0.2, "hauteur_m": 0.1, "pose": "droite"})["pose"] == "droite"
    assert mp.carrelage_dit("faience", "blanche, carreaux métro", None, {"nuances": False})["carreau"] == [0.15, 0.075]


def test_les_joints_et_le_fini_lus_d_un_mur():
    # un joint dit « clair » est plus clair que le carreau, et le reste quand la couleur du carreau est réglée à l'image
    f = mp.carrelage_dit("carrelage", "grands carreaux beiges", [200, 188, 172],
                         {"largeur_m": 0.6, "hauteur_m": 0.6, "joint_mm": 2, "joint": "clair", "fini": "mat"})
    assert f["fini"] == "mat" and f["joint_mm"] == 2.0 and f["ton_joint"] == "clair" and min(f["couleur_joint"]) > max(f["couleur"])
    regle = csm.fiche(**{**{k: v for k, v in f.items() if k != "couleur_joint"}, "couleur": [180, 170, 160]})
    assert regle["ton_joint"] == "clair" and min(regle["couleur_joint"]) > 180
    # sans joint clair, la fiche est celle d'avant : pas de champ en plus (les matières déjà écrites gardent leur nom)
    assert "ton_joint" not in mp.carrelage_dit("faience", "blanche", None) and "ton_joint" not in csm.fiche(ton_joint="sombre")
