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
            epaisseur: int = 1, pointille: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """(le plan dessiné, la matrice mètres → pixels) : la cloison pleine, et la porte ouverte de chaque façon demandée."""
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
        cv2.line(img, px(gond), px(gond + cote * rayon), encre, 2 * epaisseur)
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
    for reglages in ({}, {"s": 60.0}, {"s": 236.0, "epaisseur": 2}, {"pointille": True}, {"arc": 190}, {"encre": 255, "papier": 20, "arc": 170}):
        plan, M = _dessin(logement, [facon], **reglages)
        pose, lus = ap.poser(logement, plan, M)
        assert lus["P"] == {"sens": {"charniere": facon[0], "ouvre_vers": facon[1]}, "avant": None}, reglages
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


@pytest.mark.parametrize("vers", ["gauche", "droite"])
def test_deux_battants(vers):
    """Une porte double : chacun sur la moitié de l'ouverture. Leur sens n'est plus que le côté où ils s'ouvrent."""
    logement = _logement(largeur=1.40)
    plan, M = _dessin(logement, [("debut", vers), ("fin", vers)])
    assert ap.poser(logement, plan, M)[1]["P"]["sens"] == {"charniere": "debut", "ouvre_vers": vers}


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
