r"""LE SENS DES PORTES D'UN LOGEMENT DÉJÀ LU, relu sur le dessin de son plan (26/12/2026, moteur/arcs_du_plan.py).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_claude\sens_du_plan.py <dossier de lecture> [--logement logement.json]
        [--sortie copie.json] [--remplacer] [--planche planche.png]

Un plan lu aujourd'hui arrive à l'écran avec le sens de ses portes ; ceux d'avant n'en ont pas, ou en ont un déduit des photos. Le dossier
de lecture contient verification.json (le calage, mètres → pixels) et plan.png. Le logement relu est celui de --logement, sinon
logement-verifie.json, sinon celui de verification.json ; si une personne a corrigé son échelle, le calage suit (comme à l'écran).

Dit, pour chaque porte, ce que le plan dessine et ce que le logement disait : pareil, manquait, CONTRAIRE, ou « le plan ne le montre pas ».
--planche : le morceau de plan de chaque porte, seul puis avec le battant et l'arc trouvés, à REGARDER avant de poser quoi que ce soit.
--sortie : une COPIE du logement où les sens qui manquaient sont posés, et les contraires aussi avec --remplacer (une personne a pu les
choisir : le lui demander). Le logement de départ n'est jamais modifié.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import arcs_du_plan  # noqa: E402
from moteur.cinema.navigation import _cotes  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

COTE_PLANCHE = 260  # px : un morceau de plan sur la planche
VERT, GRIS = (60, 160, 20), (120, 120, 120)


def calage(verification: dict, logement: dict) -> np.ndarray:
    """La matrice mètres → pixels du plan pour CE logement : celle de la lecture, à l'échelle que ses murs ont prise depuis."""
    c = verification["calage"]
    if "matrice" in c:
        M = np.array(c["matrice"], float)
    else:
        s, (ox, oy) = float(c["px_par_m"]), c["origine_px"]
        M = np.array([[s, 0.0, ox], [0.0, -s, oy], [0.0, 0.0, 1.0]])
    avant = {m["id"]: math.dist(m["debut"], m["fin"]) for m in verification["logement"]["murs"]}
    rapports = sorted(math.dist(m["debut"], m["fin"]) / avant[m["id"]] for m in logement["murs"] if avant.get(m["id"], 0.0) > 0.5)
    k = rapports[len(rapports) // 2] if rapports else 1.0
    return M / np.array([k, k, 1.0])


def verdict(lu: dict) -> str:
    if lu["sens"] is None:
        return "le plan ne le montre pas"
    return "manquait" if not lu["avant"] else "CONTRAIRE" if arcs_du_plan.contredit(lu) else "pareil"


def en_mots(logement: dict, o: dict, sens: dict | None, battants: int | None = None) -> str:
    """« gonds au début, vers la gauche (Chambre) »."""
    if not sens:
        return "aucun"
    gauche, droite = _cotes(logement, o)[0]
    piece = gauche if sens["ouvre_vers"] == "gauche" else droite
    gonds = "deux battants" if battants == 2 else f"gonds au {'début' if sens['charniere'] == 'debut' else 'bout'}"
    return f"{gonds}, vers la {sens['ouvre_vers']} ({piece['nom'] if piece else 'dehors'})"


def morceau(plan: np.ndarray, M: np.ndarray, logement: dict, o: dict, sens: dict | None, battants: int | None = None) -> np.ndarray:
    """Une porte sur le plan : le morceau seul, puis avec le battant (ou les deux) et l'arc de `sens`."""
    m = next(m for m in logement["murs"] if m["id"] == o["mur"])
    debut, fin = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
    t = (fin - debut) / np.linalg.norm(fin - debut)
    n, w = np.array([-t[1], t[0]]), float(o["largeur"])
    milieu, demi = debut + t * (float(o["position"]) + w / 2), 1.25 * w + 0.15

    def pixel(p) -> np.ndarray:
        u, v, k = M @ (p[0], p[1], 1.0)
        return np.array([u / k, v / k])

    coins = np.array([pixel(milieu + demi * np.array(c)) for c in ((-1, 1), (1, 1), (1, -1))], np.float32)
    A = cv2.getAffineTransform(coins, np.array([[0, 0], [COTE_PLANCHE, 0], [COTE_PLANCHE, COTE_PLANCHE]], np.float32))
    seul = cv2.warpAffine(plan, A, (COTE_PLANCHE, COTE_PLANCHE), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))
    trace = seul.copy()

    def sur(p) -> tuple[int, int]:
        return tuple(int(round(v)) for v in A @ (*pixel(p), 1.0))

    if sens:
        cote, rayon = n if sens["ouvre_vers"] == "gauche" else -n, w / 2 if battants == 2 else w
        for au_debut in (True, False) if battants == 2 else (sens["charniere"] == "debut",):
            gond = debut + t * (float(o["position"]) + (0.0 if au_debut else w)) + cote * float(m["epaisseur"]) / 2
            ferme = t if au_debut else -t
            arc = [sur(gond + rayon * (ferme * math.cos(a) + cote * math.sin(a))) for a in np.linspace(0, math.pi / 2, 24)]
            cv2.polylines(trace, [np.array(arc, np.int32)], False, VERT, 2, cv2.LINE_AA)
            cv2.line(trace, sur(gond), arc[-1], VERT, 3, cv2.LINE_AA)
    else:
        cv2.putText(trace, "rien", (8, COTE_PLANCHE - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, GRIS, 1, cv2.LINE_AA)
    cote_a_cote = np.hstack([seul, np.full((COTE_PLANCHE, 4, 3), 255, np.uint8), trace])
    titre = np.full((22, cote_a_cote.shape[1], 3), 255, np.uint8)
    cv2.putText(titre, o["id"], (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    return np.vstack([titre, cote_a_cote])


def main() -> int:
    ap = argparse.ArgumentParser(description="Le sens des portes d'un logement, relu sur le dessin de son plan")
    ap.add_argument("lecture", type=Path, help="le dossier de lecture (verification.json, plan.png)")
    ap.add_argument("--logement", type=Path)
    ap.add_argument("--plan", type=Path, help="l'image du plan (défaut : plan.png du dossier)")
    ap.add_argument("--sortie", type=Path)
    ap.add_argument("--remplacer", action="store_true", help="avec --sortie : poser aussi les sens CONTRAIRES à ceux du logement")
    ap.add_argument("--planche", type=Path)
    a = ap.parse_args()

    verification = json.loads((a.lecture / "verification.json").read_text(encoding="utf-8"))
    verifie = a.lecture / "logement-verifie.json"
    source = a.logement or (verifie if verifie.is_file() else None)
    logement = json.loads(source.read_text(encoding="utf-8")) if source else verification["logement"]
    plan = lire_image(a.plan or a.lecture / "plan.png")
    if plan is None:
        print(f"PLANTÉ : plan introuvable : {a.plan or a.lecture / 'plan.png'}", flush=True)
        return 2
    if a.sortie and source and a.sortie.resolve() == source.resolve():
        print("PLANTÉ : la sortie est le logement de départ ; donner un autre nom", flush=True)
        return 2
    M = calage(verification, logement)
    pose, lus = arcs_du_plan.poser(logement, cv2.cvtColor(plan, cv2.COLOR_BGR2GRAY), M)
    portes = {o["id"]: o for o in logement["ouvertures"] if o["id"] in lus}
    for i, lu in lus.items():
        cotes = " / ".join(p["nom"] if p else "dehors" for p in _cotes(logement, portes[i])[0])
        print(f"{i} ({cotes}) : {verdict(lu)} ; plan : {en_mots(logement, portes[i], lu['sens'], lu['battants'])} ; "
              f"logement : {en_mots(logement, portes[i], lu['avant'])}", flush=True)
    if a.planche and lus:
        morceaux = [morceau(plan, M, logement, o, lus[i]["sens"], lus[i]["battants"]) for i, o in portes.items()]
        morceaux += [np.full_like(morceaux[0], 255)] * (-len(morceaux) % 3)
        a.planche.parent.mkdir(parents=True, exist_ok=True)
        ecrire_image(a.planche, np.vstack([np.hstack([cv2.copyMakeBorder(c, 6, 6, 8, 8, cv2.BORDER_CONSTANT, value=(255, 255, 255))
                                                      for c in morceaux[k:k + 3]]) for k in range(0, len(morceaux), 3)]))
        print(f"planche : {a.planche}", flush=True)
    if a.sortie:
        poses = [i for i, lu in lus.items() if verdict(lu) == "manquait" or (a.remplacer and verdict(lu) == "CONTRAIRE")]
        for o in pose["ouvertures"]:
            if o["id"] in lus and o["id"] not in poses:
                o.pop("sens", None)
                if lus[o["id"]]["avant"]:
                    o["sens"] = lus[o["id"]]["avant"]
        a.sortie.parent.mkdir(parents=True, exist_ok=True)
        a.sortie.write_text(json.dumps(pose, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(poses)} sens posé(s) ({', '.join(poses) or 'aucun'}) → {a.sortie}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
