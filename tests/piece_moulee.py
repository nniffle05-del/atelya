"""UNE PIÈCE INVENTÉE ET SES PHOTOS (26/12/2026) : quatre murs, une corniche et une plinthe en vrai relief, un appareil dont la fiche est un peu fausse.
Sert à essayer la lecture des moulures d'un bout à l'autre, sans photo de client. Rien ici n'est mesuré dans un vrai logement."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from moteur import moulures
from moteur.coupe_moulure import orientation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "lecture_photos"))
import preparer_moulures as pm  # noqa: E402

LONG, LARGE, HAUT = 4.6, 3.8, 2.7
COTES = [((0, 0), (0, 1)), ((LONG, 0), (-1, 0)), ((LONG, LARGE), (0, -1)), ((0, LARGE), (1, 0))]  # (un point, vers où est la pièce), dans l'ordre du contour
ECLAT = (1.0, 0.94, 1.04, 0.9)  # chaque mur reçoit un peu plus ou un peu moins de jour
F, L, H = 760.0, 1206, 804
APPAREILS = {"photo-01": [0.5, 0.45, 1.5, 47.0, 3.0, F, L / 2, H / 2], "photo-02": [4.1, 0.5, 1.45, 131.0, 2.0, F, L / 2, H / 2],
             "photo-03": [0.6, 3.3, 1.55, -38.0, 4.0, F, L / 2, H / 2]}


def logement() -> dict:
    dit = {"statut": "mesure", "source": "essai"}
    bouts = [(-0.1, -0.1), (LONG + 0.1, -0.1), (LONG + 0.1, LARGE + 0.1), (-0.1, LARGE + 0.1)]
    return {"schema": "logement/0.1", "projet_id": "PIECE", "hauteur_sous_plafond": HAUT,
            "murs": [{"id": f"m{i}", "debut": list(a), "fin": list(b), "epaisseur": 0.2, **dit} for i, (a, b) in enumerate(zip(bouts, bouts[1:] + bouts[:1]))],
            "ouvertures": [], "pieces": [{"id": "sejour", "nom": "Séjour", "contour": [[0, 0], [LONG, 0], [LONG, LARGE], [0, LARGE]], **dit}]}


def _coupe_de_la_piece(corniche: list, plinthe: list) -> tuple[np.ndarray, np.ndarray]:
    """(les points de la coupe, du milieu du sol au milieu du plafond : écart au mur, hauteur ; la clarté de chaque face)."""
    c, p = moulures.profil_brut(corniche), moulures.profil_brut(plinthe)
    points = np.array([(12.0, 0.0), *((e, p[-1][0] - x) for x, e in reversed(p)), *((e, HAUT - c[-1][0] + x) for x, e in c), (12.0, HAUT)])
    d = np.diff(points, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]  # (vers la pièce)
    clarte = 150 + 62 * n[:, 0] + np.where(n[:, 1] > 0, 40, 0) * np.abs(n[:, 1])  # un dessous est sombre, une face debout claire
    clarte[0], clarte[-1], clarte[len(p)] = 105, 196, 188  # le parquet, le plafond, le mur
    return points, clarte


def photographier(cam, corniche: list, plinthe: list, graine: int = 0) -> np.ndarray:
    """La photo (gris) que cet appareil prend de la pièce : pour chaque pixel, la première face que son regard rencontre."""
    points, clarte = _coupe_de_la_piece(corniche, plinthe)
    v, u = np.mgrid[0:2 * H, 0:2 * L] / 2.0 - 0.25
    vue, droite, haut = orientation(np.array(cam, float))
    r = (vue + ((u - cam[6]) / cam[5])[..., None] * droite - ((v - cam[7]) / cam[5])[..., None] * haut).astype(np.float32)
    loin, image = np.full(u.shape, 2e9, np.float32), np.zeros(u.shape, np.float32)
    fin = 0.0002  # radians
    angles = np.arange(-1.57, 1.57, fin)
    for (a, g), eclat in zip(COTES, ECLAT):
        ici = np.array([(cam[0] - a[0]) * g[0] + (cam[1] - a[1]) * g[1], cam[2]])
        sens = np.stack([-np.cos(angles), np.sin(angles)], 1)
        p, d = points[:-1], np.diff(points, axis=0)
        croix = sens[:, :1] * d[:, 1] - sens[:, 1:] * d[:, 0]
        q = p - ici
        avec = np.where(np.abs(croix) > 1e-12, croix, 1e-12)
        jusqu, part = (q[:, 0] * d[:, 1] - q[:, 1] * d[:, 0]) / avec, (q[:, 0] * sens[:, 1:] - q[:, 1] * sens[:, :1]) / avec
        jusqu = np.where((jusqu > 1e-6) & (part >= 0) & (part <= 1), jusqu, 1e9)
        face = jusqu.argmin(1)
        horizontal, teinte = (jusqu.min(1) * np.cos(angles)).astype(np.float32), clarte[face].astype(np.float32)
        teinte *= np.where((face > 0) & (face < len(p) - 1), eclat, 1.0)  # (le sol et le plafond sont à tous les murs)
        vers = -(r[..., 0] * g[0] + r[..., 1] * g[1])
        rang = np.clip(((np.arctan2(r[..., 2], np.maximum(vers, 1e-6)) + 1.57) / fin).astype(int), 0, len(angles) - 1)
        t = np.where(vers > 1e-4, horizontal[rang] / np.maximum(vers, 1e-4), 1e9)
        le_long = (cam[0] + r[..., 0] * t - a[0]) * g[1] - (cam[1] + r[..., 1] * t - a[1]) * g[0]
        t += 1e9 * (np.minimum(le_long, (LONG if g[0] == 0 else LARGE) - le_long) < ici[0] - horizontal[rang] - 1e-4)  # (au-delà de l'angle : à l'autre mur)
        image, loin = np.where(t < loin, teinte[rang], image), np.minimum(t, loin)
    image = cv2.GaussianBlur(cv2.resize(image, (L, H), interpolation=cv2.INTER_AREA), (0, 0), 0.7)
    return np.clip(image + np.random.default_rng(graine).normal(0, 1.5, image.shape), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------- une lecture, comme l'œil la ferait


def fins(traits: list, en_haut: bool) -> dict[str, tuple[float, float]]:
    """Où finit chaque trait : {nom : (écart au mur, distance au plafond ou au sol)}, avec les deux noms réservés."""
    q = np.cumsum([[avance, long] for _, long, avance in traits], axis=0)
    noms = [*(f"t{i}" for i in range(len(traits) - 1)), "plafond" if en_haut else "sol"]
    return {"mur": (0.0, float(q[-1, 1])), **{n: (float(e), float(q[-1, 1] - x)) for n, (e, x) in zip(noms, q)}}


def _sur_la_bande(fiche, vraie, c, e: float, d: float, en_haut: bool) -> float:
    """Où tombe cette arête, vue de la VRAIE place, sur la bande dépliée depuis la place de la FICHE."""
    vrai, dit = (float((np.array(q[:2]) - c.a) @ c.g) for q in (vraie, fiche))
    plan, sens = (c.hsp, 1.0) if en_haut else (c.pied, -1.0)
    pente = sens * (plan - sens * d - vraie[2]) / (vrai - e)
    h = sens * (plan - fiche[2])
    return pente * dit - h if pente * dit <= h else dit - h / pente


def lire(liste: list[dict], fiches: dict, corniche: list, plinthe: list, hasard) -> dict:
    """Ce que dirait un lecteur attentif de ces images : la bonne suite de traits, des tailles fausses de 30 %, chaque ligne au trait trouvé le plus proche, les
    angles à un demi-pixel près."""
    lg = logement()
    cotes, angles, dit = pm.cotes_des_pieces(lg)["sejour"], pm.angles_des_pieces(lg)["sejour"], {}
    vues = [pm.Vue(n, np.zeros((H, L, 3), np.uint8), cam) for n, cam in APPAREILS.items()]
    for champ, traits, en_haut in (("corniche", corniche, True), ("plinthes", plinthe, False)):
        points, brut, lignes, coins = fins(traits, en_haut), moulures.profil_brut(traits), {}, {}
        for ou, trouvees in liste[0]["lignes"].items():
            if ou.endswith("(plinthe)") == en_haut:
                continue
            ou = ou.removesuffix(" (plinthe)")
            photo, _, rang = ou.rpartition(" cote ")
            c, vraie = cotes[int(rang)], APPAREILS[photo]
            loin = float((np.array(vraie[:2]) - c.a) @ c.g)
            voit = {(round(e, 5), round(d, 5)) for e, d in pm.aretes_visibles(brut, loin, abs((HAUT if en_haut else 0) - vraie[2]))}
            paires = sorted((abs(cm / 100 - t), n, cm) for n, (e, d) in points.items() if (round(e, 5), round(d, 5)) in voit
                            for t in [_sur_la_bande(fiches[photo], vraie, c, e, d, en_haut)] for cm, *_ in trouvees if abs(cm / 100 - t) < loin / F)
            pris: dict[str, float] = {}
            for _, n, cm in paires:
                if n not in pris and cm not in pris.values():
                    pris[n] = cm
            lignes[ou] = pris
        vives = {(round(e, 5), round(brut[-1][0] - x, 5)) for x, e in pm.aretes(brut)}
        for v, a, _ in pm.angles_vus(angles, vues, [], en_haut):
            sens = 1.0 if en_haut else -1.0
            q = {n: v.projeter(a.point(np.array([e]), np.array([sens * d]), en_haut))[0][0] + hasard.normal(0, 0.5, 2) for n, (e, d) in points.items()
                 if (round(e, 5), round(d, 5)) in vives}
            bord = v.projeter(a.point(np.array([0.0]), np.array([sens * 0.3]), en_haut))[0][0][0]
            coins[f"{v.nom} angle {a.rang}"] = {"bord": round(float(bord), 1), "points": {n: [round(float(x), 1) for x in p] for n, p in q.items()}}
        releves = [*lignes.values(), *(q["points"] for q in coins.values())]
        noms = {n for n in points if sum(n in q for q in releves) >= 2}
        lignes = {ou: {n: x for n, x in q.items() if n in noms} for ou, q in lignes.items()}
        coins = {ou: {**q, "points": {n: x for n, x in q["points"].items() if n in noms}} for ou, q in coins.items()}
        lus = [(f, long * hasard.uniform(0.7, 1.3), avance * hasard.uniform(0.7, 1.3)) for f, long, avance in traits]
        forme = moulures.profil_brut(lus)
        dit[champ] = {"choix": "moulure" if en_haut else "bois", "lignes": lignes, "coins": coins, "profil": {
            "traits": [{"forme": f, "long": round(1000 * long, 1), "avance": round(1000 * avance, 1), **({"au_bout": n} if n in noms else {})}
                       for (f, long, avance), n in zip(lus, list(points)[1:])],
            "hauteur": round(max(x for x, _ in forme) - min(x for x, _ in forme), 3), "avancee": round(max(e for _, e in forme), 3)}}
    return {"format": pm.moulures_photos.FORMAT, "pieces": {"sejour": dit}}


def ecrire(ici, corniche: list, plinthe: list, hasard) -> tuple:
    """Écrit dans ce dossier la pièce, ses trois photos et la fiche de leurs appareils, fausse de quelques centimètres et d'un degré :
    (logement.json, cameras.json, la fiche)."""
    fiches = {n: [*(np.array(c[:5]) + hasard.normal(0, 1, 5) * [.06, .06, .03, .8, .5]), *c[5:]] for n, c in APPAREILS.items()}
    for k, (n, c) in enumerate(APPAREILS.items()):
        cv2.imwrite(str(ici / f"{n}.jpg"), photographier(c, corniche, plinthe, k), [cv2.IMWRITE_JPEG_QUALITY, 93])
    noms = ("x", "y", "z", "cap", "tangage", "f", "u0", "v0")
    cameras = {n: {"largeur": L, "hauteur": H, "piece": "sejour", "camera": dict(zip(noms, map(float, c)))} for n, c in fiches.items()}
    logement_json, cameras_json = ici / "logement.json", ici / "cameras.json"
    logement_json.write_text(json.dumps(logement()), encoding="utf-8")
    cameras_json.write_text(json.dumps({"photos": str(ici), "cameras": cameras}), encoding="utf-8")
    return logement_json, cameras_json, fiches
