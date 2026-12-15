r"""LA NOTE D'ENSEMBLE D'ATELYA : une note sur 100 par logement, par famille, d'après les photos du client et les images Blender
de la maquette prises du même endroit (moteur/note_d_ensemble.py ; CLAUDE.md § 000 : seule cette note dit si on avance).

    PY = ..\atelya\.venv\Scripts\python.exe
    PY outils\atelya\note_d_ensemble.py rendre <essai> [logements…]      la maquette Blender de chaque logement de l'essai et une
                                                                         image depuis la place de chaque photo
    PY outils\atelya\note_d_ensemble.py noter <essai> [logements…]       la note (écrit <essai>\note\bilan.json et bilan.txt)
    PY outils\atelya\note_d_ensemble.py comparer <essai A> <essai B>     ce qui a monté ou baissé, par logement et par famille
    PY outils\atelya\note_d_ensemble.py etalonner <essai> [logements…]   les cosinus de l'œil (pour régler COS_BAS, COS_HAUT)
    PY outils\atelya\note_d_ensemble.py base <essai> [logements…]        LA BASE VIDE (NT, 6/12/2026) : la même maquette SANS
                                                                         MEUBLE (il reste le bâti lu : cheminées, radiateurs,
                                                                         murets, rosaces) vue depuis chaque photo, et une planche
                                                                         photo | base par photo (<essai>\base\ ; images dans
                                                                         <essai>\<logement>\base-vide\)

<essai> : un dossier de ..\atelya\b2\semaine (ou son nom) fait par pc\semaine\chaine_des_logements.sh : <logement>\
logement-meuble.json et cameras-photos-affinees.json. Les images vont dans <essai>\<logement>\vues-blender\ (fiche.json = les
appareils tels que rendus, rendus\vue-<photo>.png). --rendus et --fiches : prendre des images déjà faites ailleurs
(« {logement} » remplacé), ex. celles des planches : --rendus "..\atelya\b2\semaine\tmp-blender\{logement}\planches\{logement}-apres\vues\rendus"
--fiches "..\atelya\b2\semaine\tmp-blender\{logement}\{logement}-fiche-apres.json".
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PC = RACINE.parent / "atelya"
SEMAINE = PC / "b2" / "semaine"
LOGEMENTS = ["app-001", "app-002", "app-004", "app-005", "app-006"]
# L'éclairage des images jugées : celui du produit et des planches (outils/atelya/banc_ressemblance.py). Sans lui Blender
# rend la scène par défaut, plus sombre et sans la vue par les fenêtres (4/12/2026 : la nuit « n1 » perdait 1,9 point
# pour cette seule raison, murs −13 points sur app-001).
# (14/12/2026) LA PLACE D'OÙ L'ON REGARDE : quand un humain a réglé les appareils d'un logement à l'écran de vérification, ses
# réponses sont rangées ici (<logement>\pieces-des-photos.json, tel que l'écran l'a rendu) et la maquette est rendue et notée
# DEPUIS SES APPAREILS (moteur.photos_verification.vue_depuis_les_appareils_verifies). Avant, on regardait depuis les
# appareils placés par Atelya seul : mal placés, le juge regardait ailleurs (chantier 81 ; app-006 photo 02 : une baie de
# face au lieu du séjour surélevé et de sa marche). La maquette, elle, reste construite par la chaîne.
# (14/12/2026, juge 0.8.5) Chaque appareil réglé est regardé dans sa POSE FINE quand elle existe (<logement>\appareils-du-juge.json :
# l'appareil réglé affiné par Atelya sans quitter sa place, s'il colle à la photo ; pc/verification/appareils_du_juge.py,
# calculé une fois puis figé) : réglés à l'œil, les appareils tombaient à 10-35 px des murs de la photo (chantier 59).
VERIFIES = PC / "appareils-verifies"
SCENE = "2 Jour voilé"
RECUL = 0.3  # point(s) : un écart plus petit ne compte ni comme un gain ni comme un recul

from moteur import note_d_ensemble as ne  # noqa: E402
from moteur.images import lire_image  # noqa: E402


def dossier_de(essai: str) -> Path:
    p = Path(essai)
    return p if p.is_dir() else SEMAINE / essai


def _rgb(chemin: Path) -> np.ndarray:
    import cv2

    return cv2.cvtColor(lire_image(chemin)[:, :, :3], cv2.COLOR_BGR2RGB)


def _chemins(essai: Path, logement: str, a) -> tuple[Path, Path]:
    rendus = Path(a.rendus.format(logement=logement)) if a.rendus else essai / logement / "vues-blender" / "rendus"
    fiche = Path(a.fiches.format(logement=logement)) if a.fiches else essai / logement / "vues-blender" / "fiche.json"
    return rendus, fiche


# ---------------------------------------------------------------- rendre
# Ce qui reste dans la base vide : le bâti que NT range dans la base (6/12/2026 : « cheminées, placards et bibliothèques
# encastrés, radiateurs, marches, poutres ») et que la chaîne pose déjà d'après les photos. Les placards
# y sont quand la lecture les dit bâtis (champ « bati » du meuble : moteur.meubles_photos.placard_bati) ; cuisine et salle
# de bains : CHANTIERS 46.
# (9/12/2026) remplacé par moteur.bati.est_bati : une seule règle du bâti pour tout Atelya (cuisine et salle de bains comprises)


def rendre(essai: Path, logements: list[str], echantillons: int, base: bool = False) -> int:
    """La maquette Blender de chaque logement (code du jour) et une image depuis la place de chaque photo, portes ouvertes et
    caméra jamais dans un meuble, comme sur les planches (pc/verification/planches_avant_apres.py)."""
    for L in logements:
        d = essai / L
        logement_f, fiche_f = d / "logement-meuble.json", d / "cameras-photos-affinees.json"
        if not logement_f.is_file() or not fiche_f.is_file():
            print(f"{L} : pas dans cet essai, passé")
            continue
        debut = time.time()
        sortie = d / ("base-vide" if base else "vues-blender")
        sortie.mkdir(parents=True, exist_ok=True)
        logement = json.loads(logement_f.read_text(encoding="utf-8"))
        if base:  # LA BASE VIDE (NT, 6/12/2026) : la même maquette SANS AUCUN MEUBLE, pour juger murs, sols, fenêtres, rideaux
            # et vue dehors sans rien devant ; il n'y reste que le BÂTI lu sur les photos (moteur.bati.est_bati)
            # (9/12/2026, mission « base » de NT) tout le bâti, cuisine et salle de bains comprises : moteur/bati.py
            # (10/12/2026 au soir, NT : la base = sol, murs, plafond, fenêtres, portes, et les cheminées) : moteur.bati.est_de_la_base
            from moteur.bati import est_de_la_base
            logement["meubles"] = [m for m in logement.get("meubles", []) if est_de_la_base(m)]
            logement_f = d / "logement-base.json"
            logement_f.write_text(json.dumps(logement, ensure_ascii=False), encoding="utf-8")
        releve = json.loads(fiche_f.read_text(encoding="utf-8"))
        verifies_f, juge_f = VERIFIES / L / "pieces-des-photos.json", VERIFIES / L / "appareils-du-juge.json"
        if verifies_f.is_file():
            from moteur import photos_verification

            verifies = json.loads(verifies_f.read_text(encoding="utf-8"))
            juge = json.loads(juge_f.read_text(encoding="utf-8")) if juge_f.is_file() else None
            fins = ((juge or {}).get("appareils") or {}).keys() & ((verifies.get("appareils") or {}).keys() | (verifies.get("endroits") or {}).keys())
            vues = photos_verification.vue_depuis_les_appareils_verifies(releve, photos_verification.appareils_du_juge(verifies, juge), logement)
            print(f"{L} : {len(vues)} photo(s) regardée(s) depuis l'appareil réglé à l'écran de vérification, dont {len(fins)} "
                  f"dans sa pose fine (appareils-du-juge.json)", flush=True)
        rendu = maquette_et_vues(logement_f, logement, releve, sortie, echantillons, nom=L)
        if rendu is None:
            return 1
        print(f"{L} : {len(rendu[1])} vue(s) en {time.time() - debut:.0f} s → {sortie / 'rendus'}", flush=True)
    return 0


def maquette_et_vues(logement_f: Path, logement: dict, releve: dict, sortie: Path, echantillons: int, taille: int = 100,
                     nom: str = ""):
    """La maquette Blender du logement `logement_f` (déjà lu : `logement`) et une image depuis la place de chaque photo de la
    fiche `releve`, dans `sortie`\\rendus, à `taille` % de la photo. Rend (la fiche des caméras vraiment utilisées, les images),
    ou None si la maquette n'a pas pu être construite. Sert à la note, à la base vide et au réglage des sols
    (outils/atelya/regler_sols.py)."""
    sys.path.insert(0, str(RACINE / "outils" / "habillage"))
    from caler_photos import rendre as rendre_les_vues

    from moteur import appareil_libre
    from moteur.cinema import navigation

    sortie.mkdir(parents=True, exist_ok=True)
    libre, raisons = appareil_libre.liberer_la_fiche(releve, logement)
    for c in libre["cameras"].values():
        cam = c["camera"]
        c["portes_ouvertes"] = navigation.portes_pour_une_photo(logement, cam["x"], cam["y"], cam.get("cap"))
    # (12/12/2026) dans une pièce surélevée (marches), l'appareil se tient sur le sol haut : il monte avec lui pour regarder la
    # maquette ; la fiche des vues rendues (celle que le juge relit) le dit, la fiche calée n'est pas touchée
    from moteur import niveaux
    for photo, monte in niveaux.monter_les_appareils(libre, logement).items():
        print(f"{nom} {photo} : l'appareil se tient dans une pièce surélevée : il monte de {monte:.2f} m avec son sol".strip(), flush=True)
    (sortie / "fiche.json").write_text(json.dumps(libre, ensure_ascii=False, indent=1), encoding="utf-8")
    for photo, raison in raisons.items():
        print(f"{nom} {photo} : la caméra n'est pas à la place de l'appareil : {raison}".strip(), flush=True)
    d3 = sortie / "3d"
    r = subprocess.run([sys.executable, "-m", "moteur.construire", str(logement_f), str(d3), "--sans-images"], cwd=RACINE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    (sortie / "construction.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode != 0:
        print(f"PLANTÉ {nom} : construction de la maquette (voir {sortie / 'construction.log'})")
        return None
    for vieux in (sortie / "rendus").glob("vue-*.png") if (sortie / "rendus").is_dir() else []:
        vieux.unlink()
    images = rendre_les_vues(libre, d3 / "maquette.blend", sortie, echantillons, scene=SCENE, taille=taille)
    for f in sortie.rglob("*.blend*"):  # chaque maquette pèse 0,5 à 1,5 Go : elle se refait
        f.unlink()
    return libre, images


# ---------------------------------------------------------------- la base vide à côté des photos
def planches_de_la_base(essai: Path, logements: list[str], largeur: int = 1100) -> int:
    """Pour chaque photo : la photo du client | la base vide vue du même endroit → <essai>/base/<logement>-<photo>.jpg."""
    from PIL import Image, ImageDraw, ImageFont

    sortie = essai / "base"
    sortie.mkdir(parents=True, exist_ok=True)
    try:
        police = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        police = ImageFont.load_default()
    faites = 0
    for L in logements:
        fiche_f = essai / L / "base-vide" / "fiche.json"
        if not fiche_f.is_file():
            continue
        fiche = json.loads(fiche_f.read_text(encoding="utf-8"))
        dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
        for nom in sorted(fiche["cameras"]):
            rendu_f = essai / L / "base-vide" / "rendus" / f"vue-{nom}.png"
            if not rendu_f.is_file():
                continue
            photo, rendu = Image.fromarray(_rgb(dossier / modele.format(nom=nom))), Image.fromarray(_rgb(rendu_f))
            h = int(photo.height * largeur / photo.width)
            planche = Image.new("RGB", (2 * largeur + 12, h + 44), "white")
            ImageDraw.Draw(planche).text((10, 8), f"{L}, {nom.replace('photo-', 'photo ')} : à gauche la photo du client, à droite la base vide faite par Atelya",
                                         fill="black", font=police)
            planche.paste(photo.resize((largeur, h)), (0, 44))
            planche.paste(rendu.resize((largeur, h)), (largeur + 12, 44))
            planche.save(sortie / f"{L}-{nom}.jpg", quality=88)
            faites += 1
    print(f"{faites} planche(s) de la base vide → {sortie}")
    return 0


# ---------------------------------------------------------------- noter
class Oeil:
    """La ressemblance de deux morceaux d'image d'après l'œil DINOv2 (cosinus de leurs empreintes). Quand la photo a la découpe
    sûre de l'objet, le découpeur SAM 2 découpe aussi l'objet de la maquette dans le rendu : les deux meubles sont comparés
    SEULS, sur fond gris (sans le sol ni les murs de la pièce, qui se ressemblent toujours)."""

    def __init__(self):
        from moteur import sam2
        from moteur.oeil_dinov2 import charger

        self.oeil = charger("vitb14")
        self.decoupeur = sam2.charger("large")
        self.etat = (None, None)  # (identité du rendu, son état dans le découpeur)

    def cosinus(self, photo, boite_photo, rendu, boite_rendu, masque_photo=None) -> dict:
        from moteur import masques
        from moteur.meubles_ressemblants import carre
        from moteur.oeil_dinov2 import empreintes

        mode, masque_rendu, couleur = "rectangles", None, None
        if masque_photo is not None:
            if self.etat[0] is not rendu:
                self.etat = (rendu, self.decoupeur.preparer(np.ascontiguousarray(rendu[:, :, :3])))
            d = self.decoupeur.decouper(self.etat[1], boite_rendu)
            if masques.sur(d, boite_rendu):
                mode, masque_rendu = "decoupes", d["masque"].astype(bool)
                couleur = masques.couleur(rendu[:, :, :3], masque_rendu)
        if mode == "rectangles":
            masque_photo = None
        e = empreintes(self.oeil, np.stack([carre(photo, boite_photo, masque=masque_photo),
                                            carre(rendu[:, :, :3], boite_rendu, masque=masque_rendu)]))
        e = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
        return {"cosinus": float(e[0] @ e[1]), "mode": mode, "couleur_rendu": couleur}


def lire_un_logement(essai: Path, L: str, a):
    """(logement, fiche rendue, dossier des rendus, lecture, dossier de lecture) ou None."""
    rendus, fiche_f = _chemins(essai, L, a)
    logement_f = essai / L / "logement-meuble.json"
    lecture_d = PC / "lectures-photos" / L
    if not (logement_f.is_file() and fiche_f.is_file() and rendus.is_dir() and (lecture_d / "lecture.json").is_file()):
        return None
    return (json.loads(logement_f.read_text(encoding="utf-8")), json.loads(fiche_f.read_text(encoding="utf-8")), rendus,
            json.loads((lecture_d / "lecture.json").read_text(encoding="utf-8")), lecture_d)


def photos_d_un_logement(essai: Path, L: str, a):
    """Pour chaque photo jugeable : (nom, photo RVB, rendu RVB, caméra, objets lus, masques sûrs, portes ouvertes)."""
    import cv2

    from moteur import lecture_photos, masques
    from moteur.camera_photo import camera_depuis_dict

    lu = lire_un_logement(essai, L, a)
    if lu is None:
        return None
    logement, fiche, rendus, lecture, lecture_d = lu
    dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    # une fenêtre dont la lecture des fenêtres a tracé le cadre prend ce cadre pour rectangle (comme dans la chaîne)
    vitrages = json.loads((lecture_d / "vitrages.json").read_text(encoding="utf-8")).get("photos") or {} if (lecture_d / "vitrages.json").is_file() else {}
    vues = []
    for nom, c in sorted(fiche["cameras"].items()):
        rendu_f, envoi_f = rendus / f"vue-{nom}.png", lecture_d / "envoi" / f"{nom}.json"
        if not rendu_f.is_file() or nom not in lecture["photos"] or not envoi_f.is_file():
            continue
        photo, rendu = _rgb(dossier / modele.format(nom=nom)), _rgb(rendu_f)
        if photo.shape[:2] != rendu.shape[:2]:
            rendu = cv2.resize(rendu, (photo.shape[1], photo.shape[0]), interpolation=cv2.INTER_AREA)
        cam = list(camera_depuis_dict(c["camera"]))
        if c.get("largeur") and photo.shape[1] != c["largeur"]:  # photo d'une autre taille que celle du calage
            s = photo.shape[1] / c["largeur"]
            cam = cam[:5] + [cam[5] * s, cam[6] * s, cam[7] * s]
        liste = json.loads(envoi_f.read_text(encoding="utf-8"))
        lus = lecture_photos.fenetres_par_leur_cadre(lecture_photos.objets_lus(lecture["photos"][nom], liste), vitrages.get(nom) or [],
                                                     photo.shape[1], photo.shape[0])
        boites = {o["numero"]: o["boite"] for o in liste}
        surs = {}
        for n, decoupe in masques.lire(lecture_d / "masques", nom).items():
            if n in boites and masques.sur(decoupe, boites[n]) and decoupe["masque"].shape[:2] == photo.shape[:2]:
                surs[n] = decoupe["masque"].astype(bool)
        vues.append((nom, photo, rendu, cam, lus, surs, c.get("portes_ouvertes")))
    return logement, vues


def noter(essai: Path, logements: list[str], a) -> int:
    oeil = None if a.sans_oeil else Oeil()
    sortie = Path(a.sortie) if a.sortie else essai / "note"
    sortie.mkdir(parents=True, exist_ok=True)
    resultat = {"version": ne.VERSION, "essai": essai.name, "logements": {}}
    lignes = []
    for L in logements:
        debut = time.time()
        lu = photos_d_un_logement(essai, L, a)
        if lu is None or not lu[1]:
            print(f"{L} : rien à noter (pas de logement, de rendus ou de lecture)")
            continue
        logement, vues = lu
        elements, murs = ne.elements_de_la_maquette(logement), ne.fp._murs_et_trous(logement)
        photos = {}
        for nom, photo, rendu, cam, lus, surs, portes in vues:
            photos[nom] = ne.juger_une_photo(lus, logement, cam, photo, rendu, surs, oeil.cosinus if oeil else None, elements, murs, portes)
        ne.en_trop_du_logement(list(photos.values()))
        for ph in photos.values():
            ph["bilan"] = ne.bilan([ph])
        b = ne.bilan(list(photos.values()))
        resultat["logements"][L] = {"bilan": b, "photos": photos}
        print(f"{L} : {b['note']}/100 sur {len(photos)} photo(s) ({time.time() - debut:.0f} s)", flush=True)
    notes = [d["bilan"]["note"] for d in resultat["logements"].values() if d["bilan"]["note"] is not None]
    resultat["note"] = round(float(np.mean(notes)), 1) if notes else None
    familles = [f for f in ne.ORDRE if any(f in d["bilan"]["familles"] for d in resultat["logements"].values())]
    lignes.append(f"NOTE D'ENSEMBLE de {essai.name} : {resultat['note']}/100 (juge {ne.VERSION}, moyenne des logements)")
    lignes.append(f"{'':<10}{'note':>6} " + " ".join(f"{f[:11]:>11}" for f in familles) + "   photos (de la pire à la meilleure)")
    for L, d in resultat["logements"].items():
        fam = d["bilan"]["familles"]
        pires = sorted(d["photos"].items(), key=lambda kv: kv[1]["bilan"]["note"] or 0)
        lignes.append(f"{L:<10}{d['bilan']['note']:>6} " + " ".join(f"{(fam[f]['note'] if f in fam and fam[f]['note'] is not None else '-'):>11}" for f in familles)
                      + "   " + " ".join(f"{n.replace('photo-', '')}:{p['bilan']['note']:.0f}" for n, p in pires))
    lignes.append("")
    lignes.append("Comptes (objets lus sur les photos → présents dans la maquette ; + en trop) :")
    for L, d in resultat["logements"].items():
        lignes.append(f"{L:<10} " + " ; ".join(f"{f} {c.get('presents', 0)}/{c.get('vus', 0)} +{c.get('en_trop', 0)}"
                                               for f, c in d["bilan"]["familles"].items() if "vus" in c))

    def propre(o):
        if isinstance(o, dict):
            return {k: propre(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [propre(v) for v in o]
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        return o

    lignes += ["", *tableau_des_pertes(resultat)]
    (sortie / "bilan.json").write_text(json.dumps(propre(resultat), ensure_ascii=False, indent=1), encoding="utf-8")
    (sortie / "bilan.txt").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n".join(lignes))
    return 0


def tableau_des_pertes(resultat: dict) -> list[str]:
    """Où partent les points, en moyenne des logements : une ligne par famille, une colonne par cause."""
    par_logement = [ne.pertes(list(d["photos"].values())) for d in resultat["logements"].values()]
    if not par_logement:
        return []
    moyenne = lambda fam, cause: sum(p.get(fam, {}).get(cause, 0.0) for p in par_logement) / len(par_logement)
    lignes = [f"Où partent les {sum(moyenne(f, c) for f in ne.ORDRE for c in ne.CAUSES):.1f} points perdus (moyenne des logements) :",
              f"{'':<12}{'total':>7} " + " ".join(f"{c:>10}" for c in ne.CAUSES)]
    for fam in ne.ORDRE:
        v = [moyenne(fam, c) for c in ne.CAUSES]
        if sum(v) > 0:
            lignes.append(f"{fam:<12}{sum(v):>7.1f} " + " ".join(f"{x:>10.1f}" if x >= 0.05 else f"{'':>10}" for x in v))
    tot = [sum(moyenne(f, c) for f in ne.ORDRE) for c in ne.CAUSES]
    lignes.append(f"{'TOTAL':<12}{sum(tot):>7.1f} " + " ".join(f"{x:>10.1f}" for x in tot))
    return lignes


# ---------------------------------------------------------------- comparer
def comparer(a_dossier: Path, b_dossier: Path) -> int:
    A, B = (json.loads((d / "note" / "bilan.json").read_text(encoding="utf-8")) for d in (a_dossier, b_dossier))
    communs = [L for L in B["logements"] if L in A["logements"]]
    if not communs:
        print("aucun logement commun aux deux essais")
        return 1
    na, nb = (float(np.mean([X["logements"][L]["bilan"]["note"] for L in communs])) for X in (A, B))
    if A.get("version") != B.get("version"):
        print(f"ATTENTION : deux juges différents ({A.get('version')} et {B.get('version')}) : ces notes ne se comparent pas")
    print(f"NOTE D'ENSEMBLE ({len(communs)} logement(s) communs) : {A['essai']} {na:.1f} → {B['essai']} {nb:.1f} ({nb - na:+.1f})")
    # la règle (CLAUDE.md § 000) : gardé seulement si la note monte SANS RECUL D'UNE FAMILLE (moyenne des logements communs ;
    # la note est répétable à 0,1 près : mêmes maquettes rendues deux fois le 4/12/2026, donc 0,3 point est un vrai recul)
    ecarts = {}
    for fam in ne.ORDRE:
        d = [B["logements"][L]["bilan"]["familles"][fam]["note"] - A["logements"][L]["bilan"]["familles"][fam]["note"] for L in communs
             if all(fam in X["logements"][L]["bilan"]["familles"] and X["logements"][L]["bilan"]["familles"][fam]["note"] is not None for X in (A, B))]
        if d:
            ecarts[fam] = float(np.mean(d))
    print("familles : " + " ; ".join(f"{fam} {v:+.1f}" for fam, v in ecarts.items()))
    reculs = [fam for fam, v in ecarts.items() if v <= -RECUL]
    print("VERDICT : " + ("la note ne monte pas" if nb - na < RECUL else "la note monte") +
          (f", recul de : {', '.join(reculs)}" if reculs else ", sans recul d'une famille"))
    for L in B["logements"]:
        if L not in A["logements"]:
            continue
        a, b = A["logements"][L]["bilan"], B["logements"][L]["bilan"]
        fam = " ".join(f"{f} {b['familles'][f]['note'] - a['familles'][f]['note']:+.1f}" for f in ne.ORDRE
                       if f in a["familles"] and f in b["familles"] and None not in (a["familles"][f]["note"], b["familles"][f]["note"])
                       and abs(b["familles"][f]["note"] - a["familles"][f]["note"]) >= 0.5)
        print(f"{L:<10}{a['note']:>6} → {b['note']:>5} ({b['note'] - a['note']:+.1f})   {fam}")
        pa, pb = A["logements"][L]["photos"], B["logements"][L]["photos"]
        bouge = sorted(((pb[n]["bilan"]["note"] - pa[n]["bilan"]["note"], n) for n in pb if n in pa), key=lambda t: t[0])
        gros = [f"{n.replace('photo-', '')} {d:+.0f}" for d, n in bouge if abs(d) >= 3]
        if gros:
            print(f"{'':<10}photos : " + ", ".join(gros))
    return 0


# ---------------------------------------------------------------- etalonner
def etalonner(essai: Path, logements: list[str], a) -> int:
    """Les cosinus de l'œil : paires jugées (photo contre rendu, même objet), paires FAUSSES (photo d'un objet contre le rendu
    d'un objet d'une autre sorte) et paires VRAIES (le même meuble vu sur deux photos, d'après la trace de la pose)."""
    oeil = Oeil()
    justes, fausses, vraies = [], [], []
    for L in logements:
        lu = photos_d_un_logement(essai, L, a)
        if lu is None:
            continue
        logement, vues = lu
        elements, murs = ne.elements_de_la_maquette(logement), ne.fp._murs_et_trous(logement)
        par_photo = {}
        for nom, photo, rendu, cam, lus, surs, portes in vues:
            j = ne.juger_une_photo(lus, logement, cam, photo, rendu, surs, oeil.cosinus, elements, murs, portes)
            maquette = ne.objets_de_la_maquette(logement, cam, photo.shape[1], photo.shape[0], elements, murs)
            par_photo[nom] = (photo, {o["numero"]: o for o in j["objets"]})
            for o in j["objets"]:
                if "cosinus" in o:
                    justes.append(o["cosinus"])
                    autres = [m for m in maquette if m["sorte"] != o["sorte"] and m["sorte"] not in ("baie", "porte", "rideaux")]
                    if autres:
                        fausses.append(oeil.cosinus(photo, o["boite"], rendu, autres[len(fausses) % len(autres)]["boite"])["cosinus"])
        trace_f = essai / L / "logement-meuble.trace.json"
        if trace_f.is_file():
            for t in json.loads(trace_f.read_text(encoding="utf-8")):
                vus = [(m["photo"], m["numero"]) for m in t.get("membres", []) if m.get("photo") in par_photo
                       and m.get("numero") in par_photo[m["photo"]][1]]
                for (p1, n1), (p2, n2) in zip(vus, vus[1:]):
                    if p1 != p2:
                        vraies.append(oeil.cosinus(par_photo[p1][0], par_photo[p1][1][n1]["boite"], par_photo[p2][0],
                                                   par_photo[p2][1][n2]["boite"])["cosinus"])
    for nom, v in (("photo contre rendu, même objet", justes), ("photo contre rendu, autre sorte (plancher)", fausses),
                   ("même meuble sur deux photos (plafond)", vraies)):
        if v:
            q = np.percentile(v, [10, 25, 50, 75, 90])
            print(f"{nom:<46} n={len(v):>4}  10 % {q[0]:.2f}  25 % {q[1]:.2f}  médiane {q[2]:.2f}  75 % {q[3]:.2f}  90 % {q[4]:.2f}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("commande", choices=("rendre", "noter", "comparer", "etalonner", "base"))
    ap.add_argument("essai")
    ap.add_argument("reste", nargs="*")
    ap.add_argument("--rendus")
    ap.add_argument("--fiches")
    ap.add_argument("--sortie")
    ap.add_argument("--sans-oeil", action="store_true")
    ap.add_argument("--echantillons", type=int, default=64)
    a = ap.parse_args()
    essai = dossier_de(a.essai)
    if a.commande == "comparer":
        return comparer(essai, dossier_de(a.reste[0]))
    logements = a.reste or LOGEMENTS
    if a.commande == "rendre":
        return rendre(essai, logements, a.echantillons)
    if a.commande == "base":  # la base vide de chaque logement à côté des photos (état des lieux de la structure)
        return rendre(essai, logements, a.echantillons, base=True) or planches_de_la_base(essai, logements)
    if a.commande == "etalonner":
        return etalonner(essai, logements, a)
    return noter(essai, logements, a)


if __name__ == "__main__":
    raise SystemExit(main())
