r"""LES PHOTOS LUES, POSÉES DANS LE LOGEMENT (essai du 16/11/2026, accord de NT ; rien de ceci n'est en service).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\poser_photos_lues.py <fiche cameras-photos.json> <logement.json> ^
        <logement écrit> <dossier de la lecture> [--detecteur]

Pourquoi : dans la chaîne (outils/atelya/de_l_ecran_au_film.py --lecture-photos), cette commande remplace le repérage des meubles
(outils/habillage/reperer_meubles_photos.py). Le dossier de la lecture contient `lecture.json` (ce que Claude a compris de chaque
photo, moteur/lecture_photos.py) et `envoi\<photo>.json` (les rectangles numérotés qu'Atelya lui a montrés). Atelya pose ce qui
est lu (moteur/photos_lues.py) : meubles au sol, luminaires suspendus, objets au mur, et les ÉQUIPEMENTS du logement
(moteur/equipements.py : cheminée, radiateurs, cuisine, salle de bains, rideaux, passe-plat). Ce qui a été posé, et ce qui ne l'a
pas été (avec la raison), est écrit dans <logement écrit>.equipements.json.

--sans-equipements : comme avant le 16/11/2026, les équipements sont seulement comptés.

--detecteur : les MÊMES rectangles, avec la sorte que le détecteur leur donne (sans lecture) — la référence de l'essai.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

from moteur import lecture_photos as lp  # noqa: E402
from moteur import photos_lues  # noqa: E402


def objets_des_photos(fiche: dict, dossier: Path, detecteur: bool = False) -> dict[str, list[dict]]:
    """Pour chaque photo placée de la fiche : ses objets avec leur sorte (lue, ou celle du détecteur)."""
    lecture = None if detecteur else json.loads((dossier / "lecture.json").read_text(encoding="utf-8"))
    # la lecture des fenêtres, quand elle existe : une fenêtre dont le cadre est tracé prend ce cadre pour rectangle
    vitrages = json.loads((dossier / "vitrages.json").read_text(encoding="utf-8")).get("photos") or {} if not detecteur and (dossier / "vitrages.json").is_file() else {}
    sortie = {}
    for nom in fiche["cameras"]:
        liste_f = dossier / "envoi" / f"{nom}.json"
        if not liste_f.is_file():
            continue
        liste = json.loads(liste_f.read_text(encoding="utf-8"))
        if detecteur:
            sortie[nom] = lp.objets_du_detecteur(liste)
        elif nom in lecture["photos"]:
            c = fiche["cameras"][nom]
            sortie[nom] = lp.fenetres_par_leur_cadre(lp.objets_lus(lecture["photos"][nom], liste), vitrages.get(nom) or [], c.get("largeur"), c.get("hauteur"))
    return sortie


# LES DÉCOUPES (moteur/masques.py, 30/11/2026) : PAR DÉFAUT depuis le soir du 30/11 (banc : meubles retrouvés identiques, 0
# collision ; couleurs mesurées sur le meuble seul). ATELYA_DECOUPES=0 = comme avant (le cœur du rectangle).
DECOUPES = os.environ.get("ATELYA_DECOUPES", "1") != "0"


def joindre_les_decoupes(objets: dict[str, list[dict]], dossier: Path) -> int:
    """Donne à chaque objet lu sa découpe (champ `masque`), quand elle existe et qu'elle est utilisable (moteur.masques.sur).
    Un objet réuni de plusieurs rectangles n'en reçoit pas ; un objet « manquant » ajouté par la lecture (rectangle tracé à
    l'œil, numéro négatif) reçoit la sienne si elle a bien été faite pour ce rectangle (1/12/2026 ; avant : jamais)."""
    from moteur import masques

    n = 0
    for nom, liste in objets.items():
        rangees = masques.lire(dossier / "masques", nom)
        if not rangees:
            continue
        d_origine = {o["numero"]: o["boite"] for o in json.loads((dossier / "envoi" / f"{nom}.json").read_text(encoding="utf-8"))}
        for o in liste:
            d = rangees.get(o.get("numero"))
            if d is None or not masques.sur(d, o["boite"]):
                continue
            if o.get("approche"):
                if not masques.meme_boite(d.get("boite"), o["boite"]):
                    continue
            elif list(o["boite"]) != list(d_origine.get(o["numero"], [])):
                continue
            o["masque"] = d["masque"]
            n += 1
    return n


def rangees_des_photos(fiche: dict, dossier: Path) -> dict[str, list[dict]]:
    """Pour chaque photo placée : les rangées de cuisine que sa lecture dit (moteur/rangees.py) ; vide si elle n'en dit pas."""
    lecture = json.loads((dossier / "lecture.json").read_text(encoding="utf-8"))
    return {nom: f["rangees"] for nom, f in lecture["photos"].items() if nom in fiche["cameras"] and f.get("rangees")}


def baies_lues(logement: dict, fiche: dict, dossier: Path) -> dict[str, list[int]]:
    """Les votes de la lecture pour chaque baie du plan : {id: [fois lue « porte_fenetre », fois lue « fenetre »]}."""
    from moteur import caler_photos as cp
    from moteur.camera_photo import camera_depuis_dict

    plan = cp.plan_du_logement(logement)
    total: dict[str, list[int]] = {}
    for nom, objets in objets_des_photos(fiche, dossier).items():
        votes = photos_lues.baies_d_une_photo(objets, camera_depuis_dict(fiche["cameras"][nom]["camera"]), plan, logement)
        for ident, (pf, f) in votes.items():
            t = total.setdefault(ident, [0, 0])
            t[0] += pf
            t[1] += f
    return total


def main() -> int:
    ap = argparse.ArgumentParser(description="Poser dans le logement ce qu'une lecture des photos a compris")
    ap.add_argument("fiche", type=Path, help="cameras-photos.json (photos placées)")
    ap.add_argument("logement", type=Path)
    ap.add_argument("sortie", type=Path, help="logement.json écrit, avec les meubles posés")
    ap.add_argument("lecture", type=Path, help="dossier de la lecture (lecture.json et envoi)")
    ap.add_argument("--detecteur", action="store_true", help="référence : la sorte du détecteur au lieu de la sorte lue")
    ap.add_argument("--sans-equipements", action="store_true", help="ne pas poser les équipements (cheminée, radiateurs, cuisine…)")
    a = ap.parse_args()
    for f in (a.fiche, a.logement, a.lecture / "envoi"):
        if not f.exists():
            print(f"PLANTÉ : introuvable : {f}", flush=True)
            return 2
    from moteur.logement import Logement

    fiche = json.loads(a.fiche.read_text(encoding="utf-8"))
    logement = json.loads(a.logement.read_text(encoding="utf-8"))
    objets = objets_des_photos(fiche, a.lecture, a.detecteur)
    decoupes = joindre_les_decoupes(objets, a.lecture) if DECOUPES else 0
    if decoupes:
        print(f"découpes des meubles prises ({decoupes} objets) : leur couleur est mesurée sur eux seuls", flush=True)
    manquantes = [n for n in fiche["cameras"] if n not in objets]
    if manquantes:
        print(f"photos sans lecture (rien n'y est posé) : {', '.join(manquantes)}", flush=True)
    from moteur import equipements as eq

    r = photos_lues.poser(fiche, logement, RACINE, objets, par_sorte=not a.detecteur,
                          source="repérage photos" if a.detecteur else "repérage par lecture des photos", journal=print,
                          equiper=not (a.detecteur or a.sans_equipements),
                          rangees_par_photo=None if a.detecteur else rangees_des_photos(fiche, a.lecture))
    logement["meubles"] = list(logement.get("meubles", [])) + r["meubles"]
    logement = eq.appliquer(logement, r["equipements"])
    if not a.detecteur:  # le STYLE de chaque cuisine (façades, poignées, plan de travail) lu sur ses photos
        from moteur import caler_photos as cp
        from moteur import style_cuisine

        lecture = json.loads((a.lecture / "lecture.json").read_text(encoding="utf-8"))
        n = style_cuisine.appliquer(logement, lecture, fiche, cp.espaces_ouverts(logement, cp.plan_du_logement(logement)))
        if n:
            print(f"style de cuisine lu sur les photos : {n} élément(s)", flush=True)
    # ZÉRO COLLISION par défaut (NT, 16/11/2026) : aucun objet dans un mur, dans un autre objet ni dans un rideau
    from moteur import collisions
    logement, actions = collisions.reparer(logement, journal=print)
    restes = collisions.mesurer(logement)
    Logement.model_validate(logement)
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    a.sortie.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
    e = r["equipements"]
    a.sortie.with_suffix(".equipements.json").write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    # la TRACE (30/11/2026) : d'où vient chaque meuble trouvé (ses vues : photo, numéro, place mesurée, distance, coupée ou non),
    # pour comprendre une place fausse sans rejouer la pose. « reperage_k » est le k-ième de la liste.
    trace = [{"id": f"reperage_{k}", "categorie": t.get("categorie"), "position": t.get("position"), "vues": t.get("vues"),
              "membres": [{**m, "photo": r["trace"]["photos"][m["photo"]] if isinstance(m.get("photo"), int) else m.get("photo")}
                          for m in t.get("membres", [])]}
             for k, t in enumerate(r["trace"]["trouves"], start=1)]
    # … et les objets ACCROCHÉS (suspensions, miroirs…) : leurs vues portent directement leur rectangle
    trace += [{"id": ident, "membres": [{**v, "photo": r["trace"]["photos"][v["photo"]] if isinstance(v.get("photo"), int) else v.get("photo")}
                                        for v in vues]} for ident, vues in r["trace"].get("accroches", {}).items()]
    a.sortie.with_suffix(".trace.json").write_text(json.dumps(trace, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    gardes = {m["id"]: m for m in logement["meubles"]}
    for m in (gardes[x["id"]] for x in r["meubles"] + e["meubles"] if x["id"] in gardes):
        print(f"{str(m['piece']):14s} {m['categorie']:20s} {m['position']} face {m['face']}° ({m['source']})")
    for ident, rideau in e["rideaux"].items():
        print(f"{'':14s} {'rideaux':20s} fenêtre {ident} : {'voilage ' if rideau['voilage'] else ''}{'rideaux' if rideau['rideaux'] else ''}")
    for t in e["passe_plats"]:
        print(f"{'':14s} {'passe-plat':20s} mur {t['mur']} à {t['position']} m, {t['largeur']} × {t['hauteur']} m, bas à {t['allege']} m")
    for m in e.get("murs", []):
        print(f"{'':14s} {'muret ajouté':20s} {m['id']} de {m['debut']} à {m['fin']} (vide du plan refermé sous un passe-plat)")
    print(f"{len(r['meubles'])} meubles posés ; équipements : {len(e['meubles'])} posés, {len(e['rideaux'])} fenêtre(s) habillée(s), "
          f"{len(e['passe_plats'])} passe-plat(s), {len(e['non_poses'])} non posé(s) : {a.sortie}", flush=True)
    print(f"zéro collision : {collisions.bilan(actions)} ; il en reste {len(restes)}"
          + ("" if not restes else " (objets placés par quelqu'un : à corriger à l'écran de vérification)"), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"PLANTÉ : {type(e).__name__} : {e}", flush=True)
        raise
