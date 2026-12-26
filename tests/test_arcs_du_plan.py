"""Le sens des portes lu sur le dessin du plan (moteur/arcs_du_plan.py) : une pièce dessinée exprès, une porte dans chacune des quatre
façons de s'ouvrir, à plusieurs tailles de scan, avec les erreurs de lecture d'un vrai plan."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from moteur import arcs_du_plan as ap

FACONS = [("debut", "gauche"), ("debut", "droite"), ("fin", "gauche"), ("fin", "droite")]
RACINE = Path(__file__).resolve().parents[1]


def _logement(vertical: bool = False, largeur: float = 0.83) -> dict:
    """Deux pièces de 4 × 2,5 m, une cloison de 10 cm entre elles, une porte à 1,30 m de son début."""
    def p(x: float, y: float) -> list[float]:
        return [y, x] if vertical else [x, y]

    return {"murs": [{"id": "C", "debut": p(0, 0), "fin": p(4, 0), "epaisseur": 0.10}],
            "ouvertures": [{"id": "P", "type": "porte", "mur": "C", "position": 1.30, "largeur": largeur}],
            "pieces": [{"id": "A", "nom": "Chambre", "contour": [p(0, 0.05), p(4, 0.05), p(4, 2.5), p(0, 2.5)]},
                       {"id": "B", "nom": "Entrée", "contour": [p(0, -2.5), p(4, -2.5), p(4, -0.05), p(0, -0.05)]}]}


def _dessin(logement: dict, facons: list[tuple[str, str]] | None, s: float = 100.0, encre: int = 0, papier: int = 255, arc: int | None = 150,
            epaisseur: int = 1, pointille: bool = False, ouvert: float = 90.0, battant: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """(le plan dessiné, la matrice mètres → pixels) : la cloison pleine, et la porte ouverte de chaque façon demandée, à `ouvert` degrés."""
    M = np.array([[s, 0, 3.0 * s], [0, -s, 4.5 * s], [0, 0, 1.0]])
    img = np.full((int(9 * s), int(8 * s)), papier, np.uint8)
    m, o = logement["murs"][0], logement["ouvertures"][0]
    debut, fin = np.array(m["debut"], float), np.array(m["fin"], float)
    t = (fin - debut) / np.linalg.norm(fin - debut)
    n, w, e = np.array([-t[1], t[0]]), o["largeur"], m["epaisseur"] / 2

    def px(p) -> tuple[int, int]:
        q = M @ (p[0], p[1], 1.0)
        return int(round(q[0])), int(round(q[1]))

    for a, b in ((0.0, o["position"]), (o["position"] + w, 4.0)):
        cv2.fillPoly(img, [np.array([px(debut + t * a + n * e), px(debut + t * b + n * e), px(debut + t * b - n * e), px(debut + t * a - n * e)])], encre)
    for bout, vers in facons or []:
        rayon = w / len(facons) if len(facons) > 1 else w
        gond = debut + t * (o["position"] + (0.0 if bout == "debut" else w))
        ferme, cote = (t if bout == "debut" else -t), (n if vers == "gauche" else -n)
        gond = gond + cote * e
        a = math.radians(ouvert)
        if battant:
            cv2.line(img, px(gond), px(gond + rayon * (ferme * math.cos(a) + cote * math.sin(a))), encre, 2 * epaisseur)
        if arc is not None:
            points = [px(gond + rayon * (ferme * math.cos(x) + cote * math.sin(x))) for x in np.linspace(0, math.pi / 2, 61)]
            for i, (p, q) in enumerate(zip(points, points[1:])):
                if not pointille or i % 6 < 3:
                    cv2.line(img, p, q, arc, epaisseur)
    return img, M


@pytest.mark.parametrize("vertical", [False, True])
@pytest.mark.parametrize("facon", FACONS)
def test_chaque_facon_de_s_ouvrir(facon, vertical):
    """Scan fin ou grossier, traits pâles, pointillés, plan clair sur fond sombre : le même sens."""
    logement = _logement(vertical)
    for reglages in ({}, {"s": 60.0}, {"s": 236.0, "epaisseur": 2}, {"pointille": True}, {"arc": 190}, {"arc": 225}, {"encre": 255, "papier": 20, "arc": 170}):
        plan, M = _dessin(logement, [facon], **reglages)
        pose, lus = ap.poser(logement, plan, M)
        assert lus["P"] == {"sens": {"charniere": facon[0], "ouvre_vers": facon[1]}, "avant": None, "battants": 1}, reglages
        assert pose["ouvertures"][0]["sens"] == lus["P"]["sens"] and "sens" not in logement["ouvertures"][0]  # (une copie)


@pytest.mark.parametrize("facon", FACONS)
def test_une_porte_lue_a_quelques_centimetres_pres(facon):
    plan, M = _dessin(_logement(), [facon])
    for glisse, elargie, decale in ((0.03, 0.0, 0.0), (-0.03, 0.0, 0.02), (-0.02, 0.05, 0.0), (0.02, -0.04, -0.02)):
        lu = _logement()
        lu["ouvertures"][0]["position"] += glisse
        lu["ouvertures"][0]["largeur"] += elargie
        for bout in ("debut", "fin"):
            lu["murs"][0][bout][1] += decale
        assert ap.poser(lu, plan, M)[1]["P"]["sens"] == {"charniere": facon[0], "ouvre_vers": facon[1]}, (glisse, elargie, decale)


def test_ce_que_le_plan_ne_montre_pas_reste_sans_reponse():
    logement = _logement()
    n = np.array([0.0, 1.0])
    sans, M = _dessin(logement, [])
    assert ap.poser(logement, sans, M)[1]["P"]["sens"] is None  # ni battant ni arc
    # un mur part du bord de l'ouverture, là où serait un battant : ce n'en est pas un
    cote = sans.copy()
    for bord in (1.30, 1.30 + 0.83):
        a, b = (M @ (*(np.array([bord, 0.0]) + n * v), 1.0) for v in (0.05, 2.0))
        cv2.line(cote, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), 0, 3)
    assert ap.poser(logement, cote, M)[1]["P"]["sens"] is None
    # deux arcs contraires au même endroit : on ne choisit pas
    deux, _ = _dessin(logement, [("debut", "gauche")])
    autre, _ = _dessin(logement, [("fin", "droite")])
    assert ap.poser(logement, np.minimum(deux, autre), M)[1]["P"]["sens"] is None
    # une fenêtre n'a pas de sens
    logement["ouvertures"][0]["type"] = "fenetre"
    assert ap.poser(logement, deux, M)[1] == {}


@pytest.mark.parametrize("largeur", [0.90, 1.40])
@pytest.mark.parametrize("vers", ["gauche", "droite"])
def test_deux_battants(vers, largeur):
    """Une porte double : chacun sur la moitié de l'ouverture. Leur sens n'est plus que le côté où ils s'ouvrent."""
    logement = _logement(largeur=largeur)
    plan, M = _dessin(logement, [("debut", vers), ("fin", vers)])
    lu = ap.poser(logement, plan, M)[1]["P"]
    assert lu["sens"] == {"charniere": "debut", "ouvre_vers": vers} and lu["battants"] == 2
    assert not ap.contredit({**lu, "avant": {"charniere": "fin", "ouvre_vers": vers}})  # (les gonds d'une porte double ne se contredisent pas)
    assert ap.contredit({**lu, "avant": {"charniere": "debut", "ouvre_vers": "droite" if vers == "gauche" else "gauche"}})


@pytest.mark.parametrize("facon", FACONS)
def test_un_battant_dessine_de_biais_sans_son_arc(facon):
    """(26/12/2026) fr-031, fr-032 : le battant est un trait à 45°, sans arc ; la première version y lisait un arc, donc des gonds faux."""
    for reglages in ({}, {"s": 60.0}, {"ouvert": 30.0}, {"ouvert": 60.0}, {"encre": 90}):
        plan, M = _dessin(_logement(), [facon], arc=None, **{"ouvert": 45.0, **reglages})
        assert ap.poser(_logement(), plan, M)[1]["P"]["sens"] == {"charniere": facon[0], "ouvre_vers": facon[1]}, reglages


@pytest.mark.parametrize("facon", FACONS)
def test_une_porte_lue_loin_de_son_dessin(facon):
    """(26/12/2026) Sur 1 porte lue sur 10, la place est fausse de 15 à 30 cm : vu de l'autre bout, un morceau de l'arc a la place d'un battant
    de biais. Il est courbe : ce n'en est pas un. Se taire, ou dire le bon sens, jamais un autre."""
    plan, M = _dessin(_logement(), [facon])
    for glisse in (-0.30, -0.25, -0.20, -0.15, 0.15, 0.20, 0.25, 0.30):
        lu = _logement()
        lu["ouvertures"][0]["position"] += glisse
        assert ap.poser(lu, plan, M)[1]["P"]["sens"] in (None, {"charniere": facon[0], "ouvre_vers": facon[1]}), glisse


def test_un_trait_droit_ou_courbe():
    """Ce qui sépare un battant de biais (droit) de la corde d'un arc (courbe), même si un autre trait le croise."""
    travers, le_long = np.arange(-6.0, 7.0)[:, None], np.linspace(0.1, 0.97, 24)
    x = 2 * (le_long - le_long[0]) / (le_long[-1] - le_long[0]) - 1

    def encre(*lignes) -> np.ndarray:
        return np.max([120 * np.exp(-((travers - y) ** 2) / 2) for y in lignes], axis=0)

    assert ap._fleche(encre(0.8 * x - 0.5), travers, le_long) < 0.3
    assert ap._fleche(encre(0.8 * x - 0.5, 25 * (x - 0.3)), travers, le_long) < 0.8  # (un trait le croise)
    for fleche in (-5.0, 3.0, 5.0):
        assert ap._fleche(encre(fleche * (x * x - 0.4)), travers, le_long) == pytest.approx(abs(fleche), abs=0.4)
    assert ap._fleche(np.zeros((13, 24)), travers, le_long) == 0.0  # (rien à mesurer)


@pytest.mark.parametrize("facon", FACONS)
def test_un_texte_pose_sur_l_arc(facon):
    """Le nom de la pièce passe souvent sur l'arc : là où il couvre, on ne sait pas ; le reste de l'arc suffit."""
    logement = _logement()
    plan, M = _dessin(logement, [facon])
    haut = 0.60 if facon[1] == "gauche" else -0.72
    x, y, _ = M @ (1.45, haut, 1.0)
    cv2.putText(plan, "Chambre", (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 60, 1, cv2.LINE_AA)
    assert ap.poser(logement, plan, M)[1]["P"]["sens"] == {"charniere": facon[0], "ouvre_vers": facon[1]}


def test_ce_qui_ressemble_a_une_porte_sans_en_etre_une():
    """La ligne de marche d'un escalier tournant (un arc, sans battant), des marches, une flèche d'entrée : les fautes de la première
    version sur de vrais plans (fr-025, fr-026, fr-037)."""
    logement = _logement()
    marche, M = _dessin(logement, [("debut", "gauche")], battant=False)
    assert ap.poser(logement, marche, M)[1]["P"]["sens"] is None
    marches, _ = _dessin(logement, [])
    for k in range(9):
        a, b = (M @ (1.0 + 0.2 * k, v, 1.0) for v in (0.1, 1.1))
        cv2.line(marches, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), 60, 1)
    assert ap.poser(logement, marches, M)[1]["P"]["sens"] is None
    fleche, _ = _dessin(logement, [])
    a, b = (M @ (1.30 + 0.415, v, 1.0) for v in (-0.5, 0.5))
    cv2.arrowedLine(fleche, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), 0, 1, tipLength=0.25)
    assert ap.poser(logement, fleche, M)[1]["P"]["sens"] is None


def test_un_escalier_tournant_n_est_pas_une_porte():
    """Son bord et sa première marche ont la forme d'un arc et de son battant ; les autres marches, en éventail à l'intérieur, disent ce que
    c'est (fr-037). Un seul trait de plus dans l'arc, un fil ou une cote qui passe, n'empêche pas de lire une porte."""
    logement = _logement()
    for traits, attendu in ((5, None), (1, {"charniere": "debut", "ouvre_vers": "gauche"})):
        plan, M = _dessin(logement, [("debut", "gauche")])
        for k in range(traits):
            angle = math.pi / 2 * (k + 1) / (traits + 1)
            a, b = (M @ (1.30 + q * math.cos(angle), 0.05 + q * math.sin(angle), 1.0) for q in (0.0, 0.83))
            cv2.line(plan, (round(a[0]), round(a[1])), (round(b[0]), round(b[1])), 0, 1)
        assert ap.poser(logement, plan, M)[1]["P"]["sens"] == attendu, traits


def test_une_porte_de_placard_est_lue_si_le_plan_la_dessine_battante():
    """(26/12/2026) Sur les vrais plans, 9 petites pièces dites « rangement » ou « placard » ont une vraie porte battante, avec son arc. Les
    coulissantes (celles d'un placard d'app-005 avaient reçu un sens, faux) n'ont pas d'arc : rien n'en est dit."""
    logement = _logement()
    logement["pieces"][1] = {"id": "placard_1", "nom": "Pl.", "contour": [[0.9, -0.65], [2.5, -0.65], [2.5, -0.05], [0.9, -0.05]]}
    plan, M = _dessin(logement, [("debut", "gauche")])
    assert ap.poser(logement, plan, M)[1]["P"]["sens"] == {"charniere": "debut", "ouvre_vers": "gauche"}
    coulissantes, _ = _dessin(logement, [])
    for debut, fin, haut in ((1.30, 1.75, -0.02), (1.68, 2.13, 0.02)):  # (deux panneaux qui se recouvrent, dans l'épaisseur du mur)
        a, b = (M @ (x, haut, 1.0) for x in (debut, fin))
        cv2.line(coulissantes, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), 0, 1)
    pose, lus = ap.poser(logement, coulissantes, M)
    assert lus["P"]["sens"] is None and "sens" not in pose["ouvertures"][0]


def test_outil_sur_un_logement_deja_lu(tmp_path):
    """outils/lecture_claude/sens_du_plan.py : l'échelle corrigée à l'écran est suivie, un sens contraire est dit mais n'est remplacé que si
    on le demande, et le logement de départ n'est pas touché."""
    logement = {**_logement(), "projet_id": "essai"}
    plan, M = _dessin(logement, [("debut", "gauche")])
    lecture = tmp_path / "lecture"
    lecture.mkdir()
    cv2.imwrite(str(lecture / "plan.png"), plan)
    (lecture / "verification.json").write_text(json.dumps({"calage": {"matrice": M.tolist()}, "logement": logement}), encoding="utf-8")
    k = 1.08  # une personne a corrigé une cote : tout le logement a grandi
    corrige = json.loads(json.dumps(logement))
    corrige["murs"][0].update(debut=[0, 0], fin=[4 * k, 0], epaisseur=0.10 * k)
    corrige["ouvertures"][0].update(position=1.30 * k, largeur=0.83 * k, sens={"charniere": "fin", "ouvre_vers": "gauche"})
    for p in corrige["pieces"]:
        p["contour"] = [[x * k, y * k] for x, y in p["contour"]]
    (lecture / "logement-verifie.json").write_text(json.dumps(corrige), encoding="utf-8")

    def lancer(*options) -> tuple[str, dict]:
        r = subprocess.run([sys.executable, "outils/lecture_claude/sens_du_plan.py", str(lecture), "--sortie", str(tmp_path / "copie.json"),
                            "--planche", str(tmp_path / "planche.png"), *options], cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, r.stderr
        return r.stdout, json.loads((tmp_path / "copie.json").read_text(encoding="utf-8"))["ouvertures"][0]["sens"]

    dit, sens = lancer()
    assert "CONTRAIRE" in dit and "gonds au début, vers la gauche (Chambre)" in dit and sens == {"charniere": "fin", "ouvre_vers": "gauche"}
    dit, sens = lancer("--remplacer")
    assert sens == {"charniere": "debut", "ouvre_vers": "gauche"} and (tmp_path / "planche.png").stat().st_size > 1000
    assert json.loads((lecture / "logement-verifie.json").read_text(encoding="utf-8")) == corrige
