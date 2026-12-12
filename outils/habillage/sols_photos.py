r"""Brique photos : le sol de l'appartement vu de dessus, reconstitué depuis les photos du client (09/11/2026).

    ..\atelya\.venv\Scripts\python.exe outils\habillage\sols_photos.py a_plat verites\app-001\cameras-photos.json ^
        ..\atelya\lectures-claude\app-001\logement.json ..\atelya\b2\app-001\brique-photos [--verite verites\app-001\sols.json]

Le 1er argument de chaque commande est une fiche de photos calées (à la main ou par Atelya) OU, depuis le 14/11/2026, le
DOSSIER des photos du client : Atelya les cale alors SEUL (moteur/caler_photos.py), n'utilise que celles dont il est sûr et
range sa fiche à côté de la sortie (cameras-photos-seul.json). Mesuré le 14/11/2026 (examens déjà vus) : sols justes sur
80,7 % (app-001) et 87,9 % (app-002) de la surface jugée, comme avec les fiches à la main (83,6 % et 87,9 %), sur moins de
surface (45,6 et 38,1 m² contre 74,9 et 43,9 : seules les photos sûres servent).

Chaque photo calée (cameras-photos.json) est mise à plat sur le sol de la pièce où se tient l'appareil (moteur/sol_a_plat.py),
puis toutes sont assemblées : chaque endroit du sol prend la photo qui le voit le plus finement. Écrit dans le dossier de sortie :
    sol-a-plat.png      le sol de tout l'appartement vu de dessus (1 cm par pixel), contours des pièces en rouge,
                        et, avec --verite, les zones de sol de la vérité (jaune cubes, bleu lames, sinon blanc) ;
    sol-a-plat.npz      l'image brute, la finesse et le n° de photo de chaque point (pour la reconnaissance) ;
    a-plat\photo-XX.png chaque photo à plat seule.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from moteur.images import ecrire_image  # noqa: E402
from moteur.sol_a_plat import RESOLUTION_M, aire, assembler, photos_a_plat  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from caler_photos_seul import fiche_ou_photos  # noqa: E402

RACINE = Path(__file__).resolve().parents[2]


def dessiner_contours(image, origine, resolution, contours, couleur, epaisseur=2):
    for c in contours:
        pts = np.array([[(x - origine[0]) / resolution, (origine[1] - y) / resolution] for x, y in c], np.int32)
        cv2.polylines(image, [pts], True, couleur, epaisseur, cv2.LINE_AA)


COULEURS_FAMILLES = {"lames": (255, 150, 0), "point_de_hongrie": (180, 60, 255), "batons_rompus": (0, 200, 0),
                     "carreaux": (0, 220, 255)}  # BGR : bleu, rose, vert, jaune


def dessiner_reconnaissance(resultat: dict, logement: dict, sortie: Path) -> None:
    """Le sol à plat avec, par-dessus, la famille décidée (couleur pleine et légère) et les zones trouvées (traits épais)."""
    from moteur.reconnaitre_sols import FAMILLES, famille_decidee
    image, finesse, origine, res = resultat["image"], resultat["finesse"], resultat["origine"], resultat["resolution"]
    dessin = cv2.cvtColor(image, cv2.COLOR_RGB2BGR).astype(np.float32)
    lignes, colonnes = np.nonzero(finesse > 0)
    X, Y = origine[0] + (colonnes + 0.5) * res, origine[1] - (lignes + 0.5) * res
    decide = famille_decidee(resultat["pieces"], logement, X, Y)
    for i, f in enumerate(FAMILLES):
        m = decide == i
        dessin[lignes[m], colonnes[m]] = 0.6 * dessin[lignes[m], colonnes[m]] + 0.4 * np.array(COULEURS_FAMILLES[f])
    dessin = dessin.astype(np.uint8)
    dessin[finesse == 0] = (60, 60, 60)
    dessiner_contours(dessin, origine, res, [p["contour"] for p in logement["pieces"]], (0, 0, 255), 3)
    for s in resultat["pieces"].values():
        for z in s["zones"]:
            dessiner_contours(dessin, origine, res, [z["contour"]], COULEURS_FAMILLES[z["famille"]], 5)
    for k, f in enumerate(FAMILLES):  # légende
        cv2.rectangle(dessin, (20, 20 + 40 * k), (55, 50 + 40 * k), COULEURS_FAMILLES[f], -1)
        cv2.putText(dessin, f.replace("_", " "), (65, 45 + 40 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    ecrire_image(sortie, dessin)


def fonction_pas_du_sol(args):
    """EN SERVICE par défaut depuis le 10/11/2026 (non-recul app-001 81,5 → 83,6 %, app-002 79,2 → 87,9 %) : les lits, canapés et
    rangements repérés par OWLv2 sur chaque photo sont écartés (douteux) avant le vote du sol (moteur/pas_du_sol.py).
    --sans-pas-du-sol : l'ancien comportement."""
    if getattr(args, "sans_pas_du_sol", False):
        return None
    from moteur.pas_du_sol import charger as charger_pds
    pds = charger_pds(avec_dino=False)
    return lambda nom, rgb: pds.masque(nom, rgb)


def commande_reconnaitre(args) -> int:
    import torch

    from moteur.oeil_dinov2 import charger
    from moteur.reconnaitre_sols import Classifieur, noter, reconnaitre
    logement = json.loads(args.logement.read_text(encoding="utf-8"))
    releve = fiche_ou_photos(args.releve, logement, (args.sortie if args.sortie.suffix == "" else args.sortie.parent) / "cameras-photos-seul.json")
    clf = Classifieur.depuis(torch.load(args.modele, weights_only=False))
    resultat = reconnaitre(releve, logement, RACINE, charger(clf.oeil), clf, journal=print, pas_du_sol=fonction_pas_du_sol(args))
    args.sortie.mkdir(parents=True, exist_ok=True)
    sans_empreintes = {pid: {k: v for k, v in s.items() if k != "empreinte"} | {"zones": [{k: v for k, v in z.items() if k != "empreinte"}
                                                                                for z in s["zones"]]}
                       for pid, s in resultat["pieces"].items()}
    (args.sortie / "sols-reconnus.json").write_text(json.dumps(sans_empreintes, ensure_ascii=False, indent=1), encoding="utf-8")
    dessiner_reconnaissance(resultat, logement, args.sortie / "sols-reconnus.png")
    for pid, s in resultat["pieces"].items():
        zones = ", ".join(f"{z['famille']} {z['surface_m2']} m²" for z in s["zones"])
        print(f"{pid} : {s['famille']} ({s['part']:.0%} des votes, {s['surface_vue_m2']} m² vus), couleur {s['couleur']}"
              + (f" ; zones : {zones}" if zones else ""))
    if args.verite:
        verite = json.loads(args.verite.read_text(encoding="utf-8"))
        visees = None
        if args.couleurs:
            choix = json.loads(args.couleurs.read_text(encoding="utf-8"))
            visees = {pid: c["couleur_visee"] for pid, c in choix["pieces"].items() if c.get("couleur_visee")}
        note = noter(resultat, verite, visees)
        (args.sortie / "note.json").write_text(json.dumps(note, ensure_ascii=False, indent=1), encoding="utf-8")
        print("NOTE :", json.dumps(note, ensure_ascii=False))
    print(f"Écrit : {args.sortie / 'sols-reconnus.png'}", flush=True)
    return 0


def commande_logement(args) -> int:
    """Photos calées + logement SANS sols → logement avec les sols trouvés seuls par Atelya (et, avec --construire, la maquette)."""
    import torch

    from moteur.construire import trouver_matieres
    from moteur.logement import Logement
    from moteur.oeil_dinov2 import charger
    from moteur.reconnaitre_sols import Classifieur, prototypes_bibliotheque, reconnaitre, sols_vers_logement
    logement = json.loads(args.logement.read_text(encoding="utf-8"))
    releve = fiche_ou_photos(args.releve, logement, (args.sortie if args.sortie.suffix == "" else args.sortie.parent) / "cameras-photos-seul.json")
    # Les sols CHOISIS PAR QUELQU'UN à l'écran de vérification (statut « mesure ») sont gardés et repris tels quels à la fin : la
    # personne a raison contre la photo (16/11/2026 ; avant, la brique photos les effaçait comme les autres).
    choisis = {p["id"]: (p["sol"], p.get("zones_sol", [])) for p in logement["pieces"] if (p.get("sol") or {}).get("statut") == "mesure"}
    for p in logement["pieces"]:  # on part d'un logement sans sols : Atelya ne voit pas la bonne réponse
        p.pop("sol", None)
        p["zones_sol"] = []
    clf = Classifieur.depuis(torch.load(args.modele, weights_only=False))
    oeil = charger(clf.oeil)
    bibliotheque = trouver_matieres()
    prototypes = prototypes_bibliotheque(oeil, bibliotheque) if bibliotheque else None
    lus = des_photos = None
    if getattr(args, "lecture", None):
        # La lecture des photos (moteur/lecture_photos.py) dit QUELS sols, Atelya dit OÙ (17/11/2026) : chaque photo ne vote que
        # parmi les sols lus sur elle, le sol principal de la pièce est celui qui est lu, et les zones sont découpées ENSUITE.
        # (Essai du 16/11/2026 : la lecture était appliquée après la décision — photos_lues.appliquer_les_sols — et le sol que la
        # brique avait pris pour principal était effacé au lieu de devenir une zone : les lames de l'entrée d'app-001.)
        from moteur import photos_lues
        lecture = json.loads(args.lecture.read_text(encoding="utf-8"))
        lus, des_photos = photos_lues.sols_lus(lecture, releve, logement), photos_lues.sols_des_photos(lecture)
    resultat = reconnaitre(releve, logement, RACINE, oeil, clf, journal=print, pas_du_sol=fonction_pas_du_sol(args), lus=lus,
                           sols_des_photos=des_photos)
    for pid, s in resultat["pieces"].items():
        if s.get("famille_brique") and s["famille_brique"] != s["famille"]:
            print(f"{pid} : sol lu sur les photos « {s['famille']} » (sans la lecture, Atelya disait « {s['famille_brique']} »)")
    for p in logement["pieces"]:  # remis avant la règle des espaces ouverts : un sol choisi n'est remplacé par rien
        if p["id"] in choisis:
            p["sol"], p["zones_sol"] = choisis[p["id"]]
    for pid in choisis:
        resultat["pieces"].pop(pid, None)
    sortie = sols_vers_logement(resultat, logement, bibliotheque, prototypes)
    if getattr(args, "lecture", None):
        # (7/12/2026) les pièces restées SANS sol (trop peu vues, ou sans photo) et les carrelages sans motif net : le sol que
        # la lecture des photos dit (moteur/sols_dits.py), au lieu du sol passe-partout de la règle par défaut
        from moteur import sols_dits
        n = sols_dits.completer_les_sols(sortie, sols_dits.sols_dits(lecture, releve, sortie), journal=print)
        print(f"{n} sol(s) donné(s) d'après la lecture des photos (pièces trop peu vues ou sans photo)")
        # (12/12/2026) une pièce plus haute que sa voisine de quelques marches, vues sur les photos (moteur/niveaux.py)
        from moteur import niveaux
        niveaux.poser_les_niveaux(sortie, niveaux.marches_lues(lecture, releve, sortie), journal=print)
    Logement.model_validate(sortie)
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    args.sortie.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    for p in sortie["pieces"]:
        if p.get("sol", {}).get("source", "").startswith("brique photos"):
            zones = ", ".join(z["sol"]["matiere"] for z in p.get("zones_sol", []))
            print(f"{p['id']} : {p['sol']['matiere']} teinte {p['sol'].get('teinte')}" + (f" ; zones : {zones}" if zones else ""))
    print(f"Logement avec les sols trouvés par Atelya : {args.sortie}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Brique photos : sol vu de dessus depuis les photos du client")
    sous = ap.add_subparsers(dest="commande", required=True)
    a = sous.add_parser("a_plat")
    a.add_argument("releve", type=Path)
    a.add_argument("logement", type=Path)
    a.add_argument("sortie", type=Path)
    a.add_argument("--verite", type=Path)
    r = sous.add_parser("reconnaitre", help="reconnaître les sols et, avec --verite, noter")
    r.add_argument("releve", type=Path)
    r.add_argument("logement", type=Path)
    r.add_argument("modele", type=Path, help="classificateur appris (outils/habillage/apprendre_sols.py)")
    r.add_argument("sortie", type=Path)
    r.add_argument("--verite", type=Path, help="logement dont les pièces ont leur sol et leurs zones (la bonne réponse)")
    r.add_argument("--couleurs", type=Path, help="fichier de choix des sols avec « couleur_visee » (verites/app-001/sols.json)")
    r.add_argument("--sans-pas-du-sol", action="store_true", help="ne PAS écarter lits, canapés, rangements (ancien comportement)")
    g = sous.add_parser("logement", help="logement avec les sols trouvés seuls (pour construire la maquette)")
    g.add_argument("releve", type=Path)
    g.add_argument("logement", type=Path, help="logement (ses sols éventuels sont retirés avant la reconnaissance)")
    g.add_argument("modele", type=Path)
    g.add_argument("sortie", type=Path, help="logement.json écrit")
    g.add_argument("--sans-pas-du-sol", action="store_true", help="ne PAS écarter lits, canapés, rangements (ancien comportement)")
    g.add_argument("--lecture", type=Path, help="essai : la lecture des photos (lecture.json) ; la famille de sol lue prime")
    args = ap.parse_args()
    for f in (args.releve, args.logement):
        if not f.exists():
            print(f"PLANTÉ : introuvable : {f}", flush=True)
            return 2
    if args.commande == "reconnaitre":
        return commande_reconnaitre(args)
    if args.commande == "logement":
        return commande_logement(args)
    logement = json.loads(args.logement.read_text(encoding="utf-8"))
    releve = fiche_ou_photos(args.releve, logement, (args.sortie if args.sortie.suffix == "" else args.sortie.parent) / "cameras-photos-seul.json")
    trio = photos_a_plat(releve, logement, RACINE)
    noms, vues = [n for n, _, _ in trio], [v for _, _, v in trio]
    image, finesse, choix = assembler(vues)
    origine = vues[0].origine
    (args.sortie / "a-plat").mkdir(parents=True, exist_ok=True)
    for v, nom in zip(vues, noms):
        ecrire_image(args.sortie / "a-plat" / f"{nom}.png", cv2.cvtColor(v.image, cv2.COLOR_RGB2BGR))
    np.savez_compressed(args.sortie / "sol-a-plat.npz", image=image, finesse=finesse, choix=choix,
                        origine=np.array(origine), resolution=RESOLUTION_M, noms=np.array(noms))
    dessin = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    dessin[finesse == 0] = (60, 60, 60)
    dessiner_contours(dessin, origine, RESOLUTION_M, [p["contour"] for p in logement["pieces"]], (0, 0, 255), 3)
    if args.verite:
        verite = json.loads(args.verite.read_text(encoding="utf-8"))
        for p in verite["pieces"].values():
            for z in p.get("zones", []):
                coul = (0, 220, 255) if "cubes" in z["matiere"] else (255, 150, 0)
                dessiner_contours(dessin, origine, RESOLUTION_M, [z["contour"]], coul, 2)
    ecrire_image(args.sortie / "sol-a-plat.png", dessin)
    vu = (finesse > 0).sum() * RESOLUTION_M ** 2
    total = sum(aire(p["contour"]) for p in logement["pieces"])
    print(f"Sol vu par au moins une photo : {vu:.1f} m² sur {total:.1f} m² ({100 * vu / total:.0f} %)")
    print(f"Écrit : {args.sortie / 'sol-a-plat.png'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
