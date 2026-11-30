"""Les pans de murs habillés (peinture de couleur… ; semaine en autonomie, 30/11/2026) : la peau posée sur la face d'un mur."""
import json
import math
from pathlib import Path

import pytest

from moteur.habillage import EPAISSEUR_PEAU, materiau_du_revetement, plan_habille
from moteur.logement import Logement, RevetementMur

CAS_TEST_00 = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"
VERT = [47, 74, 60]


def _logement(revetements_par_piece: dict | None = None) -> Logement:
    d = json.loads(CAS_TEST_00.read_text(encoding="utf-8"))
    for p in d["pieces"]:
        if revetements_par_piece and p["id"] in revetements_par_piece:
            p["revetements"] = revetements_par_piece[p["id"]]
    return Logement.model_validate(d)


def _tout_le_tour(piece: dict, **plus) -> list[dict]:
    c = piece["contour"]
    return [{"de": c[i], "a": c[(i + 1) % len(c)], "couleur": VERT, "statut": "estime", "source": "photos", **plus} for i in range(len(c))]


def _peaux(plan: dict) -> list[dict]:
    return [b for b in plan["briques"] if b["id"].startswith("peau__")]


def _aire(b: dict) -> float:
    """L'aire de la face d'une peau (longueur × hauteur)."""
    c = b["contour"]
    longueur = max(math.dist(c[i], c[(i + 1) % len(c)]) for i in range(len(c)))
    return longueur * (b["z_haut"] - b["z_bas"])


def test_sans_revetement_rien_ne_change():
    plan = plan_habille(_logement())
    assert _peaux(plan) == []


def test_un_tour_de_piece_peint_evite_portes_et_fenetres():
    brut = json.loads(CAS_TEST_00.read_text(encoding="utf-8"))
    piece = brut["pieces"][0]
    logement = _logement({piece["id"]: _tout_le_tour(piece)})
    plan = plan_habille(logement)
    peaux = _peaux(plan)
    assert peaux and {b["materiau"] for b in peaux} == {"peinture#2f4a3c"}
    assert all(b["element"] == piece["id"] and b["categorie"] == "menuiserie" for b in peaux)
    hsp = logement.hauteur_sous_plafond
    for b in peaux:  # une bande mince, entre le sol et le plafond
        cotes = sorted(math.dist(b["contour"][i], b["contour"][(i + 1) % 4]) for i in range(4))
        assert cotes[0] == pytest.approx(EPAISSEUR_PEAU, abs=5e-4) and -1e-6 <= b["z_bas"] < b["z_haut"] <= hsp + 1e-6
    # aucune peau devant le milieu d'une porte ou d'une vitre (à mi-hauteur de l'ouverture)
    murs = {m.id: m for m in logement.murs}
    for o in logement.ouvertures:
        m = murs[o.mur]
        u = ((m.fin[0] - m.debut[0]) / m.longueur, (m.fin[1] - m.debut[1]) / m.longueur)
        centre = (m.debut[0] + u[0] * (o.position + o.largeur / 2), m.debut[1] + u[1] * (o.position + o.largeur / 2))
        z = o.allege + o.hauteur / 2
        for b in peaux:
            xs, ys = [p[0] for p in b["contour"]], [p[1] for p in b["contour"]]
            pres = (min(xs) - 0.02 <= centre[0] <= max(xs) + 0.02 and min(ys) - m.epaisseur <= centre[1] <= max(ys) + m.epaisseur
                    if abs(u[0]) > abs(u[1]) else
                    min(ys) - 0.02 <= centre[1] <= max(ys) + 0.02 and min(xs) - m.epaisseur <= centre[0] <= max(xs) + m.epaisseur)
            assert not (pres and b["z_bas"] < z < b["z_haut"]), f"une peau passe devant {o.id}"
    # le reste du plan est le même qu'avant (les peaux s'ajoutent, rien d'autre ne bouge)
    avant = {b["id"]: b for b in plan_habille(_logement())["briques"]}
    apres = {b["id"]: b for b in plan["briques"] if not b["id"].startswith("peau__")}
    assert apres == avant


def test_une_credence_ne_couvre_que_sa_hauteur():
    brut = json.loads(CAS_TEST_00.read_text(encoding="utf-8"))
    piece = brut["pieces"][0]
    c = piece["contour"]
    pan = {"de": c[0], "a": c[1], "bas": 0.9, "haut": 1.5, "couleur": VERT, "statut": "estime", "source": "photos"}
    peaux = _peaux(plan_habille(_logement({piece["id"]: [pan]})))
    assert peaux and all(0.9 - 1e-6 <= b["z_bas"] and b["z_haut"] <= 1.5 + 1e-6 for b in peaux)
    assert sum(_aire(b) for b in peaux) <= math.dist(c[0], c[1]) * 0.6 + 1e-6


def test_format_et_nom_du_materiau():
    r = RevetementMur(de=(0, 0), a=(2, 0), couleur=(47, 74, 60), statut="estime", source="photos")
    assert materiau_du_revetement(r) == "peinture#2f4a3c"
    assert materiau_du_revetement(RevetementMur(de=(0, 0), a=(2, 0), matiere="faience_blanche", statut="estime", source="photos")) == "faience_blanche"
    with pytest.raises(ValueError):
        RevetementMur(de=(0, 0), a=(2, 0), statut="estime", source="photos")  # une peinture sans couleur
    with pytest.raises(ValueError):
        RevetementMur(de=(0, 0), a=(0, 0.01), couleur=(1, 2, 3), statut="estime", source="photos")
    with pytest.raises(ValueError):
        RevetementMur(de=(0, 0), a=(2, 0), bas=1.5, haut=1.0, couleur=(1, 2, 3), statut="estime", source="photos")
