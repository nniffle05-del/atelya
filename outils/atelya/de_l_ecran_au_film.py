r"""LA SUITE DE LA CHAÎNE, EN UNE COMMANDE : de l'écran de vérification terminé jusqu'au film (examen app-004, 15/11/2026).

    ..\atelya\.venv\Scripts\python.exe outils\atelya\de_l_ecran_au_film.py <dossier de lecture> <dossier des photos>
        [--sortie ..\atelya\b2\<logement>\chaine] [--eclairage jour_voile] [--depuis enveloppe|baies|sols|meubles|maquette|paquet|import|film]
        [--jusqu-a …] [--sans-vue] [--sans-verification] [--sans-lecture-photos] [--sans-attendre-les-lectures]

Pourquoi : jusqu'ici chaque brique se lançait à la main, avec des copies de fichiers entre elles (carte du 16/11/2026 dans
docs/projet/memoire/produit-livre-client.md, « LA SUITE DE LA CHAÎNE »). Ici chaque JOINTURE est écrite une fois pour toutes :

    écran terminé (logement-verifie.json + questions-photos\cameras-photos-seul.json, voir fin-verification.json)
      0. enveloppe moteur
accorder_murs.fermer_les_fentes      → logement-depart.json (fentes entre bouts de murs refermées)
         lectures  outils/lecture_photos/lectures_a_faire.py           → chaque photo placée, chaque fenêtre et chaque porte qu'elle
                   montre, les moulures de chaque pièce ont-elles été LUES ? Sinon la chaîne prépare ce qu'il faut montrer au lecteur, dit ce qui attend
                   (lectures-a-faire.json) et S'ARRÊTE (code 4, « LECTURES ATTENDUES ») ; --depuis lectures la reprend.
         baies     moteur/ouvertures_photos                             → les baies qui descendent jusqu'au sol, lues sur les photos
                   (avec --lecture-photos : largeur des baies, leur bas et leur haut mesurés sur les photos — moteur/hauteur_baies —,
                   dessin des fenêtres, ferronnerie) ; puis le dessin de chaque porte (moteur/dessin_portes) et son sens
         murs      moteur/murs_photos, moteur/moulures_photos         → les murs peints, la corniche et les plinthes, les moulures dessinées
      1. sols      outils\habillage\sols_photos.py logement         → logement-sols.json
      2. meubles   outils\habillage\reperer_meubles_photos.py       → logement-meuble.json
      3. maquette  python -m moteur.construire … --sans-images      → 3d\maquette.blend           (Blender)
      4. paquet    outils\unreal\exporter_pour_unreal.py            → unreal\export
                   + copie dans D:\Atelya-Unreal\Paquets\<nom sans accent>   (Unreal ne veut pas d'accents)
      5. import    moteur\unreal\importer_maquette.py               → /Game/Logements/<nom>       (Unreal, éditeur FERMÉ)
      6. film      outils\unreal\balade_unreal.py                   → film.mp4, recopié dans <sortie>\film

--sans-verification : un PREMIER FILM sans passer par l'écran (logement tel qu'il a été lu, photos rangées par Atelya seul avec
ce que le client a dit de chaque photo) : pour voir tout de suite ce que donne la lecture, ou refaire un film après une correction
d'Atelya sans redemander la vérification.

Sans orientation connue (pas de nord), le film est tourné en « Jour voilé » (règle proposée à NT le 11/11/2026). La vraie vue
par les fenêtres est tirée des photos rangées à l'écran (--sans-vue pour s'en passer). L'ordinateur est tenu éveillé pendant
toute la chaîne. Une étape qui échoue arrête tout avec une ligne « PLANTÉ … » et un code ≠ 0 ; --depuis reprend à une étape.
Chaque étape écrit son journal dans <sortie>\journaux\ et sa durée dans <sortie>\chaine.json.

LA LECTURE DES PHOTOS EST PAR DÉFAUT depuis le 30/11/2026 (semaine en autonomie, accords de NT ; aucun recul mesuré contre le
service depuis l'étape 4 des sols, et rideaux, équipements, fenêtres, cuisines rangées, taille des meubles n'existent qu'avec
elle) : le dossier ..\atelya\lectures-photos\<logement> est pris tout seul (--lecture-photos pour un autre dossier,
--sans-lecture-photos pour l'ancien comportement). Les bancs (--logement + --fiche) ne changent pas : la lecture n'y entre que
par --lecture-photos. --sans-attendre-les-lectures : continuer avec ce qui est déjà lu (sans rien de lu : sans la lecture).
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "unreal"))

ETAPES = ("enveloppe", "lectures", "baies", "murs", "sols", "meubles", "maquette", "paquet", "import", "film")
LECTURES_PHOTOS = RACINE.parent / "atelya" / "lectures-photos"
A_LIRE = 4  # code de sortie : des lectures attendent (outils/lecture_photos/lectures_a_faire.py) ; rien n'est planté
MODELE_SOLS = RACINE / "moteur" / "modeles" / "sols-vits14-v2.pt"
FICHE_PHOTOS = Path("questions-photos") / "cameras-photos-seul.json"


def dire(*a) -> None:
    print(*a, flush=True)


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def nom_sans_accent(projet: str) -> str:
    """« app-004 » → « app004 » : le nom du logement dans Unreal (lettres et chiffres seulement)."""
    nom = re.sub(r"[^A-Za-z0-9]", "", projet)
    if not nom:
        raise ValueError(f"nom de logement inutilisable pour Unreal : {projet!r}")
    return nom


def lancer(etape: str, commande: list, journaux: Path, env: dict | None = None, admis: tuple = (0,)) -> float:
    """Une étape = une commande ; sa sortie va à l'écran et dans journaux\\<étape>.txt ; code ≠ 0 → on arrête tout
    (sauf un code `admis` : il est rangé dans `lancer.code`, à celui qui appelle d'en décider)."""
    journaux.mkdir(parents=True, exist_ok=True)
    debut = time.time()
    dire(f"\n=== {etape} : {' '.join(str(c) for c in commande[1:4])} …")
    with open(journaux / f"{etape}.txt", "w", encoding="utf-8") as j:
        p = subprocess.Popen([str(c) for c in commande], cwd=RACINE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace",
                             env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", **(env or {})})
        for ligne in p.stdout:
            j.write(ligne)
            j.flush()
            dire("   " + ligne.rstrip()[:300])
        code = p.wait()
    duree = time.time() - debut
    lancer.code = code
    if code not in admis:
        dire(f"PLANTÉ à l'étape « {etape} » (code {code}) : voir {journaux / (etape + '.txt')}")
        sys.exit(code or 1)
    dire(f"=== {etape} : fait en {duree:.0f} s")
    return duree


def appareils_verifies(fiche: Path, ecrite: Path, dossier: Path, depart: Path, bilan: dict) -> Path:
    """(15/12/2026, chantier 94) La fiche des photos placées, où chaque photo réglée à l'écran de vérification prend
    l'appareil d'où le juge la regarde (moteur.photos_verification.construire_depuis_les_appareils_verifies) : `dossier` =
    pieces-des-photos.json (avec ses « appareils ») et appareils-du-juge.json (leur pose fine). Écrite dans `ecrite`."""
    from moteur import photos_verification as pv

    verifies = json.loads((dossier / "pieces-des-photos.json").read_text(encoding="utf-8"))
    juge_f = dossier / "appareils-du-juge.json"
    juge = json.loads(juge_f.read_text(encoding="utf-8")) if juge_f.is_file() else None
    f = json.loads(fiche.read_text(encoding="utf-8"))
    prises = pv.construire_depuis_les_appareils_verifies(f, verifies, juge, json.loads(depart.read_text(encoding="utf-8")))
    ecrite.write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding="utf-8")
    fines = sum(1 for n in prises if n in ((juge or {}).get("appareils") or {}))
    dire(f"\n=== appareils de la vérification : {len(prises)} photo(s) construites depuis l'appareil réglé à l'écran, "
         f"dont {fines} dans sa pose fine ({dossier})")
    bilan["appareils_verifies"] = {"dossier": str(dossier), "photos": prises}
    return ecrite


def main() -> int:
    ap = argparse.ArgumentParser(description="De l'écran de vérification terminé jusqu'au film, sans commande entre les étapes")
    ap.add_argument("lecture", type=Path, help="le dossier de lecture (logement-verifie.json, questions-photos\\…)")
    ap.add_argument("photos", type=Path, help="le dossier des photos du client")
    ap.add_argument("--sortie", type=Path, help="défaut : ..\\atelya\\b2\\<logement>\\chaine")
    ap.add_argument("--eclairage", default="jour_voile", help="jour_voile par défaut (aucune orientation connue)")
    ap.add_argument("--depuis", choices=ETAPES, default=ETAPES[0])
    ap.add_argument("--jusqu-a", choices=ETAPES, default=ETAPES[-1])
    ap.add_argument("--sans-vue", action="store_true", help="ne pas tirer la vue par les fenêtres des photos")
    ap.add_argument("--sans-verification", action="store_true",
                    help="pas d'écran : le logement tel qu'il a été lu (verification.json) et les photos rangées par Atelya seul")
    ap.add_argument("--verifies", type=Path,
                    help="avec --sans-verification : le dossier de ce que l'écran de vérification a rendu pour ce logement "
                         "(pieces-des-photos.json et ses appareils réglés ; appareils-du-juge.json, leur pose fine) : la maquette "
                         "est construite depuis ces appareils-là, ceux d'où le juge la regarde (chantier 94)")
    ap.add_argument("--logement", type=Path, help="banc : partir de CE logement (au lieu de celui du dossier de lecture)")
    ap.add_argument("--fiche", type=Path, help="banc : la fiche des photos placées à utiliser (ex. caméras relevées à la main)")
    ap.add_argument("--lecture-photos", type=Path,
                    help="essai : le dossier d'une lecture des photos (lecture.json et dossier envoi, outils/lecture_photos) ; les baies, "
                         "les sols, les meubles et les équipements (cheminée, radiateurs, cuisine, salle de bains, rideaux, passe-plat : "
                         "moteur/equipements.py) suivent ce que la lecture dit")
    ap.add_argument("--nom-unreal", help="le nom du logement dans Unreal (défaut : celui du logement, sans tiret) ; un nom NOUVEAU "
                                          "garde l'import d'avant pour comparer")
    ap.add_argument("--sans-lecture-photos", action="store_true", help="l'ancien comportement : sans la lecture des photos")
    ap.add_argument("--sans-attendre-les-lectures", action="store_true",
                    help="ne pas s'arrêter quand des photos ou des fenêtres attendent leur lecture : continuer avec ce qui est lu")
    ap.add_argument("--sortes-du-detecteur", action="store_true",
                    help="essai, avec --lecture-photos : les mêmes rectangles, mais avec la sorte du détecteur (la référence)")
    a = ap.parse_args()

    verifie, fiche = a.lecture / "logement-verifie.json", a.lecture / FICHE_PHOTOS
    lu = a.lecture / "verification.json"
    if a.logement is not None:  # le banc de ressemblance : un logement et une fiche donnés, rien à ranger
        if a.fiche is None:
            dire("PLANTÉ : --logement va avec --fiche")
            return 2
        verifie, fiche, a.sans_verification = a.logement, a.fiche, False
    attendus = (lu, a.photos, MODELE_SOLS) if a.sans_verification else (verifie, fiche, a.photos, MODELE_SOLS)
    for f in attendus:
        if not f.exists():
            dire(f"PLANTÉ : introuvable : {f}")
            return 2
    if a.sans_verification:
        logement_de_depart = json.loads(lu.read_text(encoding="utf-8"))["logement"]
    else:
        logement_de_depart = json.loads(verifie.read_text(encoding="utf-8"))
    projet = logement_de_depart.get("projet_id") or a.lecture.name
    nom = nom_sans_accent(a.nom_unreal or projet)
    # LA LECTURE DES PHOTOS PAR DÉFAUT (30/11/2026) : le dossier de lecture du logement, pris tout seul hors des bancs
    if a.lecture_photos is None and a.logement is None and not a.sans_lecture_photos:
        a.lecture_photos = LECTURES_PHOTOS / projet
    sortie = a.sortie or RACINE.parent / "atelya" / "b2" / projet / "chaine"
    sortie.mkdir(parents=True, exist_ok=True)
    journaux = sortie / "journaux"
    depart = sortie / "logement-depart.json"
    sols, meuble, d3, export = sortie / "logement-sols.json", sortie / "logement-meuble.json", sortie / "3d", sortie / "unreal" / "export"
    py = sys.executable
    faire = ETAPES[ETAPES.index(a.depuis):ETAPES.index(a.jusqu_a) + 1]
    bilan_f = sortie / "chaine.json"
    bilan = json.loads(bilan_f.read_text(encoding="utf-8")) if bilan_f.is_file() else {}
    bilan.update(logement=projet, nom_unreal=nom, eclairage=a.eclairage)
    bilan.setdefault("durees_s", {})

    def note(etape: str, duree: float) -> None:
        bilan["durees_s"][etape] = round(duree, 1)
        bilan_f.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")

    # l'ordinateur reste éveillé tant que cette commande tourne (une veille coupe un rendu)
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)

    import cinematique_unreal as cu
    paquet = cu.STUDIO / "Paquets" / nom
    if {"import", "film"} & set(faire) and cu.editeur_ouvert():
        dire("PLANTÉ : l'éditeur Unreal est ouvert ; le fermer avant un rendu (éditeur + rendu = plantage de la carte graphique)")
        return 3

    if "enveloppe" in faire or not depart.is_file():
        # jointure : les fentes entre deux bouts de murs (mur raccourci à l'écran…) sont refermées avant de construire
        from moteur.raccorder_murs import fermer_les_fentes
        debut = time.time()
        dire("\n=== enveloppe : les murs sont-ils raccordés ?")
        logement, bilan_env = fermer_les_fentes(logement_de_depart, journal=lambda s: dire("   " + s))
        depart.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan["enveloppe"] = bilan_env
        note("enveloppe", time.time() - debut)
    if a.sans_verification:
        fiche = sortie / "cameras-photos-seul.json"
        if "enveloppe" in faire or not fiche.is_file():  # pas d'écran : Atelya range les photos seul, sur le logement lu
            note("photos", lancer("photos", [py, "outils/habillage/caler_photos_seul.py", depart, a.photos, fiche], journaux))
        if a.verifies is not None and (a.verifies / "pieces-des-photos.json").is_file():
            # (15/12/2026, chantier 94) ce que l'écran de vérification a rendu : chaque photo prend l'appareil réglé (sa pose
            # fine quand elle existe), celui d'où le juge regarde ; refait à chaque passage, sur la fiche du calage
            fiche = appareils_verifies(fiche, sortie / "cameras-photos-verifiees.json", a.verifies, depart, bilan)
    if a.lecture_photos is not None and a.logement is None and not a.sortes_du_detecteur:
        # LES LECTURES (30/11/2026) : chaque photo placée, chaque fenêtre et chaque porte qu'elle montre ont-elles été lues ? La chaîne le
        # vérifie elle-même, prépare ce qui manque et s'arrête en le disant (à l'état des lieux du 29/11, quatre photos
        # jamais lues avaient laissé une salle d'eau vide sans que personne le voie).
        if "lectures" in faire:
            note("lectures", lancer("lectures", [py, "outils/lecture_photos/lectures_a_faire.py", depart, fiche, a.lecture_photos],
                                    journaux, admis=(0, A_LIRE)))
            attendues = json.loads((a.lecture_photos / "lectures-a-faire.json").read_text(encoding="utf-8"))
            bilan["lectures"] = {"dossier": str(a.lecture_photos), "photos_a_lire": attendues["photos"],
                                 "fenetres_a_lire": [f"{f['photo']} {f['baie']}" for f in attendues["fenetres"]],
                                 "portes_a_lire": [f"{p['photo']} {p.get('porte', '')}".strip() for p in attendues["portes"]],
                                 "moulures_a_lire": attendues["moulures"], "rosaces_a_lire": [f"{r['piece']} {r['photo']}" for r in attendues["rosaces"]]}
            note("lectures", bilan["durees_s"]["lectures"])
            if lancer.code == A_LIRE and not a.sans_attendre_les_lectures:
                dire(f"LECTURES ATTENDUES : {len(attendues['photos'])} photo(s), {len(attendues['fenetres'])} fenêtre(s), "
                     f"{len(attendues['portes'])} image(s) de portes, les moulures de {len(attendues['moulures'])} pièce(s), "
                     f"{len(attendues['rosaces'])} image(s) de rosaces ; "
                     f"voir {a.lecture_photos / 'lectures-a-faire.json'} ; puis reprendre avec --depuis lectures")
                return A_LIRE
        if not (a.lecture_photos / "lecture.json").is_file():
            dire("   aucune photo lue pour ce logement : la chaîne continue SANS la lecture des photos")
            a.lecture_photos = None
    if "baies" in faire:
        # jointure : ce que le plan ne dit pas et que les photos montrent (une baie qui descend jusqu'au sol)
        from moteur import ouvertures_photos
        debut = time.time()
        dire("\n=== baies : que montrent les photos ?")
        logement = json.loads(depart.read_text(encoding="utf-8"))
        if a.lecture_photos and not a.sortes_du_detecteur:
            # F1 (20/11/2026, accord de NT) : une fenêtre que les photos montrent NETTEMENT plus large que le plan est élargie
            # (moteur/largeur_baies.py) ; d'abord, pour que la sorte de baie (ci-dessous) se lise sur la baie entière
            sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
            import poser_photos_lues
            from moteur import largeur_baies
            fiche_lue = json.loads(fiche.read_text(encoding="utf-8"))
            mesures = largeur_baies.lire(logement, fiche_lue, poser_photos_lues.objets_des_photos(fiche_lue, a.lecture_photos))
            logement, elargies, doutes_largeur = largeur_baies.elargir(logement, mesures, journal=lambda s: dire("   " + s))
            # 7/12/2026 (accord de NT) : et une fenêtre que deux photos au moins voient ENTIÈRE et nettement plus étroite est rétrécie
            logement, retrecies, doutes_etroites = largeur_baies.retrecir(logement, mesures, journal=lambda s: dire("   " + s))
            bilan["largeur_des_baies"] = {"mesures": mesures, "changements": elargies, "retrecies": retrecies,
                                          "doutes": doutes_largeur + doutes_etroites}
            dire(f"   {len(elargies)} baie(s) élargie(s) et {len(retrecies)} rétrécie(s) d'après les photos, "
                 f"{len(doutes_largeur) + len(doutes_etroites)} doute(s)")
        votes = ouvertures_photos.lire(logement, json.loads(fiche.read_text(encoding="utf-8")), RACINE, journal=lambda s: dire("   " + s))
        logement, changes = ouvertures_photos.corriger(logement, votes, journal=lambda s: dire("   " + s))
        if a.lecture_photos and not a.sortes_du_detecteur:
            # essai : la sorte de baie LUE sur les photos (« porte_fenetre » ou « fenetre ») prime sur la mesure du bas de la baie
            sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
            import poser_photos_lues
            lus = poser_photos_lues.baies_lues(logement, json.loads(fiche.read_text(encoding="utf-8")), a.lecture_photos)
            logement, changes_lus, desaccords = poser_photos_lues.photos_lues.corriger_les_baies(
                logement, lus, votes, journal=lambda s: dire("   lu : " + s))
            bilan["baies_lues"] = {"votes": lus, "changements": changes_lus, "desaccords": desaccords}
            changes = changes + changes_lus
        if a.lecture_photos and not a.sortes_du_detecteur and (a.lecture_photos / "vitrages.json").is_file():
            # F2 pièce 3 (20/11/2026) : le DESSIN de chaque fenêtre lu sur les photos (vantaux, petits bois, largeur du cadre,
            # partie pleine sous les vitres, garde-corps) est posé sur l'ouverture ; la maquette la construit ainsi
            # (moteur/dessin_fenetres.py). Après la sorte de baie : une baie qui descend au sol garde sa partie pleine.
            from moteur import dessin_fenetres, hauteur_baies
            lecture_des_fenetres = json.loads((a.lecture_photos / "vitrages.json").read_text(encoding="utf-8"))
            # LE BAS ET LE HAUT de chaque fenêtre mesurés sur les photos (moteur/hauteur_baies.py, 23/11/2026, accord de NT) : le
            # plan n'en dit rien (hauteurs par défaut). Par les lignes lues (sol, tour de la menuiserie, plafond), contrôlées
            # par le relief de la photo. Après la sorte de baie (que la mesure du bas précise), avant le dessin (posé en parts
            # de la baie : la baie mesurée EST la menuiserie).
            fiche_des_photos = json.loads(fiche.read_text(encoding="utf-8"))
            a_mesurer = {p for p, fs in (lecture_des_fenetres.get("photos") or {}).items() if any(f.get("cadre") for f in fs)}
            reperes, tailles = hauteur_baies.reperes_des_photos(fiche_des_photos, RACINE, float(logement.get("hauteur_sous_plafond", 2.5)),
                                                                 noms=a_mesurer & set(fiche_des_photos.get("cameras", {})))
            hauteurs = hauteur_baies.lire(logement, lecture_des_fenetres, reperes, tailles)
            logement, rehaussees, doutes_hauteur = hauteur_baies.corriger(logement, hauteurs, journal=lambda s: dire("   " + s))
            bilan["hauteur_des_baies"] = {"mesures": {b: {k: v for k, v in m.items() if k != "mesures"} for b, m in hauteurs.items()},
                                          "par_photo": {b: [{k: v for k, v in p.items() if k != "points"} for p in m["mesures"]]
                                                        for b, m in hauteurs.items()},
                                          "changements": rehaussees, "doutes": doutes_hauteur}
            dire(f"   {len(rehaussees)} baie(s) au bas ou au haut corrigés d'après les photos, {len(doutes_hauteur)} doute(s)")
            # … et les baies qu'aucune photo ne mesure prennent le haut des autres, sinon montent avec le plafond (11/12/2026)
            logement, suivies = hauteur_baies.suivre_le_plafond(logement, journal=lambda s: dire("   " + s))
            bilan["hauteur_des_baies"]["non_mesurees"] = suivies
            dire(f"   {len(suivies)} baie(s) non mesurée(s) au haut aligné sur les autres ou sur le plafond")
            del reperes
            logement, dessinees = dessin_fenetres.appliquer(logement, lecture_des_fenetres, journal=lambda s: dire("   dessin : " + s))
            bilan["dessin_des_fenetres"] = dessinees
            dire(f"   {len(dessinees)} fenêtre(s) dessinée(s) d'après les photos")
            # … et la FERRONNERIE de leurs garde-corps, recopiée des photos (moteur/ferronnerie.py, 20/11/2026) : un garde-corps
            # en fonte est un dessin plat, que la photo montre en sombre sur le dehors ; sans motif lisible : barreaux droits
            from moteur import ferronnerie
            # les photos : celles de la fiche des photos placées (le banc ne donne pas le dossier du client), sinon le dossier donné
            dossier_de_la_fiche = RACINE / str(json.loads(fiche.read_text(encoding="utf-8")).get("photos") or "")
            photos_des_fenetres = dossier_de_la_fiche if dossier_de_la_fiche.is_dir() and dossier_de_la_fiche != RACINE else a.photos
            logement, ferronneries = ferronnerie.appliquer(logement, lecture_des_fenetres, photos_des_fenetres,
                                                           journal=lambda s: dire("   ferronnerie : " + s))
            bilan["ferronneries"] = ferronneries
            dire(f"   {len(ferronneries)} garde-corps à la ferronnerie recopiée des photos")
        depart.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan["baies"] = {"votes": votes, "changements": changes}
        dire(f"   {len(changes)} baie(s) corrigée(s) d'après les photos, sur {len(votes)} vue(s)")
        note("baies", time.time() - debut)
        import gc

        import torch
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        if a.lecture_photos and not a.sortes_du_detecteur and (a.lecture_photos / "vitrages.json").is_file():
            # LES APPAREILS DES PHOTOS repris avec les lignes LUES des fenêtres (24/11/2026, moteur/affiner_appareils.py) : le
            # calage a déjà affiné chaque appareil sur les lignes du plafond et du sol qu'il trouve seul ; maintenant que les
            # fenêtres du logement sont celles que les photos montrent (largeur, bas, haut), le pied et le haut de leur mur et
            # le tour de leur menuiserie, lus sur chaque photo, fixent ce qui restait libre (glisser le long du mur). Avant
            # les sols et les meubles, qui se posent depuis ces appareils. Une fiche relevée à la main n'est pas touchée.
            fiche_affinee = sortie / "cameras-photos-affinees.json"
            note("appareils", lancer("appareils", [py, "outils/habillage/affiner_appareils_lus.py", fiche, depart, a.lecture_photos / "vitrages.json",
                                                   "--sortie", fiche_affinee], journaux))
            fiche = fiche_affinee
    elif a.lecture_photos and not a.sortes_du_detecteur and (sortie / "cameras-photos-affinees.json").is_file():
        fiche = sortie / "cameras-photos-affinees.json"  # chaîne reprise après l'étape des baies : les appareils déjà repris
        if a.sans_verification and a.verifies is not None and (a.verifies / "pieces-des-photos.json").is_file():
            fiche = appareils_verifies(fiche, fiche, a.verifies, depart, bilan)  # (elle a pu être faite sans eux)
    lecture_seule = a.lecture_photos and not a.sortes_du_detecteur
    if "baies" in faire:
        # LE DESSIN DES PORTES (décision de NT, 26/12/2026 ; moteur/dessin_portes.py) : panneaux, vitre, couleur, poignée et
        # encadrement lus sur les photos ; une porte qu'aucune ne montre prend le style des autres, et c'est dit (« supposé »). Avant
        # le sens des portes : des gonds VUS passent avant ce que l'on déduit d'un rectangle. Sans lecture : des portes courantes.
        sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
        import poser_portes_lues
        portes_lues = a.lecture_photos / "portes.json" if lecture_seule else None
        logement, portes_posees = poser_portes_lues.poser(
            json.loads(depart.read_text(encoding="utf-8")), Path(fiche), portes_lues if portes_lues is not None and portes_lues.is_file() else None,
            journal=lambda s: dire("   porte " + s))
        depart.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan["dessin_des_portes"] = portes_posees
        dire(f"   {sum(p['statut'] == 'estime' for p in portes_posees)} porte(s) dessinée(s) d'après les photos, "
             f"{sum(p['statut'] == 'ajoute' for p in portes_posees)} supposée(s)")
    if "baies" in faire and lecture_seule and (a.lecture_photos / "lecture.json").is_file():
        # LE SENS DES PORTES d'après les photos (moteur/sens_des_portes.py, 7/12/2026), pour celles que le plan ne dessine pas
        # ouvertes (moteur/arcs_du_plan.py) : quand une photo montre le battant ouvert, ce sens est écrit sur la porte (la maquette,
        # le juge et le film ouvrent les portes ainsi). Après les appareils repris : c'est eux qui projettent les battants.
        sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
        import poser_photos_lues
        from moteur import sens_des_portes
        logement = json.loads(depart.read_text(encoding="utf-8"))
        fiche_placee = json.loads(Path(fiche).read_text(encoding="utf-8"))
        objets_lus = poser_photos_lues.objets_des_photos(fiche_placee, a.lecture_photos)
        voix = sens_des_portes.lire(logement, fiche_placee, objets_lus)
        # … et ce que les photos disent CONTRE : un battant ouvert par défaut en plein dans une photo qui n'en montre pas
        contres = sens_des_portes.contre(logement, fiche_placee, objets_lus)
        logement, sens_lus = sens_des_portes.appliquer(logement, voix, journal=lambda s: dire("   porte " + s), contres=contres)
        depart.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan["sens_des_portes"] = {"voix": voix, "contre": [c for c in contres if c["part"] > 0], "changements": sens_lus}
        dire(f"   {len(sens_lus)} porte(s) au sens d'ouverture lu sur les photos")
    if "murs" in faire and lecture_seule and (a.lecture_photos / "lecture.json").is_file():
        # LES MURS QUI NE SONT PAS BLANCS (30/11/2026, moteur/murs_photos.py) : la lecture montre un point de chaque pan peint
        # et un blanc de la même photo ; Atelya reporte le point sur le plan (avec les appareils repris ci-dessus) et mesure
        # la couleur par rapport au blanc. Deux clés : un mur dit « de couleur » et mesuré blanc est un doute, rien n'est posé.
        from moteur import murs_photos
        debut = time.time()
        dire("\n=== murs : quels murs ne sont pas blancs sur les photos ?")
        logement = json.loads(depart.read_text(encoding="utf-8"))
        mesures = murs_photos.lire(logement, json.loads(fiche.read_text(encoding="utf-8")),
                                   json.loads((a.lecture_photos / "lecture.json").read_text(encoding="utf-8")), RACINE,
                                   journal=lambda s: dire("   " + s))
        logement, pans, doutes_murs = murs_photos.appliquer(logement, mesures, journal=lambda s: dire("   " + s))
        # la corniche et les plinthes de chaque pièce, dites par la lecture de ses photos (un vote par pièce)
        lecture_lue = json.loads((a.lecture_photos / "lecture.json").read_text(encoding="utf-8"))
        logement, finitions = murs_photos.appliquer_les_finitions(
            logement, murs_photos.lire_les_finitions(json.loads(fiche.read_text(encoding="utf-8")), lecture_lue), journal=lambda s: dire("   " + s))
        # LES MOULURES DESSINÉES D'APRÈS LES PHOTOS (décision de NT, 26/12/2026 ; outils/lecture_photos/finir_moulures.py) : l'œil a dit la suite des
        # traits et nommé les lignes ; ici, leurs tailles sont mesurées sur toutes les photos à la fois, le relief des frises et des rosaces à dessin est
        # pris sur elles, et tout est posé. Après le vote ci-dessus, qu'elles précisent. Sans lecture : les profils courants.
        if (a.lecture_photos / "moulures.json").is_file():
            sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
            import poser_moulures_lues
            lancer("moulures", [py, "outils/lecture_photos/finir_moulures.py", depart, fiche, a.lecture_photos], journaux)
            logement, bilan["moulures"] = poser_moulures_lues.poser(logement, a.lecture_photos / "moulures" / "moulures-finies.json", journal=lambda s: dire("   " + s))
        depart.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
        bilan["murs"] = {"pans": pans, "doutes": [{k: d.get(k) for k in ("photo", "piece", "sorte", "dit", "raison")} for d in doutes_murs],
                         "finitions": finitions}
        dire(f"   {len(pans)} pan(s) de mur peint(s) d'après les photos, {len(doutes_murs)} dit(s) mais non posé(s)")
        note("murs", time.time() - debut)
    if "sols" in faire:
        commande = [py, "outils/habillage/sols_photos.py", "logement", fiche, depart, MODELE_SOLS, sols]
        note("sols", lancer("sols", commande + (["--lecture", a.lecture_photos / "lecture.json"] if lecture_seule else []), journaux))
        # (7/12/2026) LA COULEUR DE CHAQUE SOL RÉGLÉE À L'IMAGE, DANS BLENDER (moteur/calibrage_sols.py) : la lecture des photos
        # dit la couleur de chaque sol ; la maquette vide est rendue en petit depuis chaque photo et la teinte de chaque parquet
        # corrigée jusqu'à obtenir cette couleur. Remplace le réglage d'après un film du 2/12.
        if a.lecture_photos and sols.is_file():
            note("reglage-sols", lancer("reglage-sols", [py, "outils/atelya/regler_sols.py", fiche, sols, a.lecture_photos / "lecture.json",
                                                         sortie / "reglage-sols"], journaux))
    if "meubles" in faire:
        if a.lecture_photos:  # essai : les meubles posés d'après la lecture des photos (ou, en référence, la sorte du détecteur)
            # LES DÉCOUPES (30/11/2026) : le contour exact de chaque meuble de chaque photo (SAM 2.1, moteur/sam2.py), rangé dans
            # le dossier de la lecture ; une photo déjà découpée n'est pas refaite. La pose et le choix des modèles s'en servent.
            if os.environ.get("ATELYA_DECOUPES", "1") != "0":
                note("decoupes", lancer("decoupes", [py, "outils/lecture_photos/decouper_photos.py", fiche, a.lecture_photos], journaux))
            commande = [py, "outils/lecture_photos/poser_photos_lues.py", fiche, sols, meuble, a.lecture_photos]
            note("meubles", lancer("meubles", commande + (["--detecteur"] if a.sortes_du_detecteur else []), journaux))
        else:
            note("meubles", lancer("meubles", [py, "outils/habillage/reperer_meubles_photos.py", fiche, sols, meuble], journaux))
        # LA BASE SEULE (NT, 10/12/2026 : « ne t'embête plus à mettre des meubles par défaut, fais juste les bases, et celles-ci
        # doivent être bien faites ») : du logement posé ne reste que le BÂTI, fixé au logement (moteur/bati.py : cuisine et
        # ses appareils, sanitaires, cheminées, radiateurs, murets, rosaces…). Les meubles mobiles seront posés à la main.
        # LA BASE SEULE (NT, 10/12/2026, puis le soir même : « arrête de meubler, aussi dans la salle de bain, les cuisines ») :
        # sol, murs, plafond, fenêtres (rideaux compris), portes ; de ce qui est rangé avec les meubles, seuls les murets et les
        # rosaces, et les cheminées (NT, le même soir) (moteur/bati.est_de_la_base)
        # LES PLACARDS BÂTIS (NT, 12/12/2026 : dans la base « à condition que ça soit bien maîtrisé ») : gardés seulement
        # dos contre un mur, devant aucune porte ni fenêtre, sans aucune collision ; sinon pas posés, et c'est dit. De même
        # LES PORTES DE PLACARD prises dans un mur que le plan ne dessine pas (moteur/equipements.py)
        from moteur.bati import est_a_maitriser, est_de_la_base, est_un_placard_bati, est_une_porte_de_placard, placards_bien_maitrises
        pose = json.loads(meuble.read_text(encoding="utf-8"))
        retires = [m for m in pose.get("meubles", []) if not est_de_la_base(m)]
        pose["meubles"] = [m for m in pose.get("meubles", []) if est_de_la_base(m)]
        ecartes = placards_bien_maitrises(pose)
        meuble.write_text(json.dumps(pose, ensure_ascii=False, indent=1), encoding="utf-8")
        placards = [m for m in pose["meubles"] if est_un_placard_bati(m)]
        portes = [m for m in pose["meubles"] if est_une_porte_de_placard(m)]
        dire(f"   base seule : {sum(1 for m in pose['meubles'] if not est_a_maitriser(m))} muret(s), rosace(s) et cheminée(s) gardé(s), "
             f"{len(placards)} placard(s) bâti(s) et {len(portes)} porte(s) de placard gardé(s), "
             f"{len(retires)} meuble(s) et équipement(s) non posé(s)")
        for m in portes:
            dire(f"   porte de placard {m['id']} ({m.get('piece')}) : {m['dimensions'][0]:.2f} m de large, {m['dimensions'][2]:.2f} m de haut")
        for m in placards:
            dire(f"   placard bâti {m['id']} ({m.get('piece')}) : {m['dimensions'][0]:.2f} m de large, {m['dimensions'][1]:.2f} m de "
                 f"profondeur, jusqu'à {m['dimensions'][2]:.2f} m")
        for ident, raison in ecartes:
            if ident.startswith("porte_de_placard"):
                dire(f"   porte de placard {ident} NON POSÉE : {raison}")
            else:
                dire(f"   placard bâti {ident} NON POSÉ : {raison}")
        # (13/12/2026) LA COULEUR D'UN PLACARD BÂTI RÉGLÉE À L'IMAGE (moteur/couleur_des_placards.py, chantier 89) : sa couleur
        # venait d'un mot de la lecture (« taupe ») et le dressing d'app-001 sortait gris clair. Comme un mur peint : la base
        # est rendue en petit depuis les photos de sa pièce, sa façade comparée à ce que la photo en montre à côté des murs
        # blancs, sa peinture corrigée. Seulement pour un placard dit de couleur ; un placard blanc suit le blanc des murs.
        from moteur import couleur_des_placards
        if a.lecture_photos and couleur_des_placards.a_regler(pose):
            note("reglage-placards", lancer("reglage-placards", [py, "outils/atelya/regler_placards.py", fiche, meuble, a.lecture_photos,
                                                                 sortie / "reglage-placards"], journaux))
        # LE DESSIN DES FENÊTRES lu sur les photos (moteur/vitrages.py, F2, 20/11/2026) : rangé à côté du logement meublé, où le
        # décor du film le prend (outils/unreal/vue_dehors_photos.lire_vitrages) : la vue n'est peinte que par les vitres nues
        if a.lecture_photos and (a.lecture_photos / "vitrages.json").is_file():
            shutil.copy2(a.lecture_photos / "vitrages.json", meuble.with_name("vitrages.json"))
            dire("   dessin des fenêtres lu sur les photos : pris pour la vue par les fenêtres")
        # (LES MEUBLES « LES MÊMES », choix du modèle du catalogue par ressemblance, 30/11/2026 : plus lancé depuis le 10/12/2026,
        # il n'y a plus de meuble mobile à habiller ; outils/habillage/meubles_ressemblants.py gelé pour l'atelier des meubles.)
        # ESSAI (accord 3 de la semaine en autonomie, 1/12/2026) : les MEUBLES FABRIQUÉS D'APRÈS LA PHOTO par TRELLIS.2
        # (outils/habillage/fabriquer_meubles.py) remplacent le modèle du catalogue des meubles de leur groupe, après le
        # contrôle des proportions. ÉTEINT par défaut : ATELYA_MEUBLES_FABRIQUES=<dossier des essais> (un sous-dossier par
        # logement, du nom du dossier de sortie de la chaîne, avec candidats.json) l'allume.
        fabriques = os.environ.get("ATELYA_MEUBLES_FABRIQUES")
        if fabriques and (Path(fabriques) / sortie.name / "candidats.json").is_file():
            note("fabriques", lancer("fabriques", [py, "outils/habillage/fabriquer_meubles.py", "poser", meuble,
                                                   Path(fabriques) / sortie.name, meuble], journaux))
        # LA PHOTO RECOLLÉE SUR LE MEUBLE (3/12/2026, idée retenue avec NT ; EN SERVICE depuis le 4/12/2026)
        # (outils/habillage/vues_des_meubles.py, moteur/recoller_photo.py, moteur/blender/recoller.py) : les faces de chaque
        # meuble rigide tournées vers l'appareil de sa meilleure photo prennent l'image de cette photo ; les éléments de cuisine
        # y prennent la matière de leurs façades. Mesuré avec la cuisine neuve (moteur/blender/cuisine.py) : note d'ensemble
        # 64,0 → 64,4, cuisine +1,9, aucune famille en recul (essais n4 et n5). À REJUGER au retour du film : la lumière de la
        # photo est peinte dans la matière, et la note ne regarde que depuis la place des photos.
        if a.lecture_photos:
            note("recollees", lancer("recollees", [py, "outils/habillage/vues_des_meubles.py", meuble, fiche, a.lecture_photos,
                                                   "--planche", sortie / "photos-recollees.jpg"], journaux))
        # LE CONTRÔLE « ZÉRO COLLISION » (NT, 16/11/2026) : mesuré sur le logement meublé, écrit dans le bilan. Les deux outils
        # ci-dessus réparent eux-mêmes ; il ne peut rester que des objets placés par quelqu'un (jamais déplacés par Atelya).
        from moteur import collisions
        restes = collisions.mesurer(json.loads(meuble.read_text(encoding="utf-8")))
        bilan["collisions"] = {**collisions.resume(restes), "detail": restes[:20]}
        bilan_f.write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
        dire(f"   contrôle : {len(restes)} collision(s) dans le logement meublé"
             + ("" if not restes else " — objets placés par quelqu'un, à corriger à l'écran de vérification : "
                + ", ".join(sorted({str(c['a']) for c in restes})[:8])))
    if "maquette" in faire:
        if d3.exists():
            shutil.rmtree(d3)
        note("maquette", lancer("maquette", [py, "-m", "moteur.construire", meuble, d3, "--sans-images"], journaux))
    if "paquet" in faire:
        if export.exists():
            shutil.rmtree(export)
        duree = lancer("paquet", [py, "outils/unreal/exporter_pour_unreal.py", d3, export], journaux)
        if paquet.exists():  # jointure : le paquet va dans le studio Unreal, sous un nom sans accent
            shutil.rmtree(paquet)
        shutil.copytree(export, paquet)
        dire(f"   paquet copié : {paquet}")
        note("paquet", duree)
    if "import" in faire:
        debut = time.time()
        dire("\n=== import : la maquette entre dans Unreal")
        cu._python_unreal(cu.SCRIPTS_UE / "importer_maquette.py", paquet.as_posix(), nom)
        note("import", time.time() - debut)
        dire(f"=== import : fait en {time.time() - debut:.0f} s")
    if "film" in faire:
        commande = [py, "outils/unreal/balade_unreal.py", paquet, nom, meuble, "--eclairage", a.eclairage]
        if not a.sans_vue:
            commande += ["--photos", fiche]
        note("film", lancer("film", commande, journaux))
        rendus = cu.STUDIO / "Paquets" / "rendus" / nom / f"vol-{a.eclairage}"
        cible = sortie / "film"
        cible.mkdir(exist_ok=True)
        for f in [*rendus.glob("*.mp4"), *rendus.glob("balade*.json"), *rendus.glob("balade.png"), *rendus.glob("controle.json"),
                  *rendus.glob("lumiere.*")]:
            shutil.copy2(f, cible / f.name)  # jointure : le film et ses bilans reviennent à côté du logement
        dire(f"   film et bilans recopiés : {cible}")
    dire(f"\nCHAÎNE TERMINÉE ({', '.join(faire)}) : {sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
