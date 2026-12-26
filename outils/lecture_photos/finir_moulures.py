r"""LES MOULURES D'UN LOGEMENT, DE CE QUE L'ŒIL A LU À CE QUI SE POSE (26/12/2026) : une seule commande, la même que la chaîne lance d'elle-même
(outils/atelya/de_l_ecran_au_film.py, étape « murs »).

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\finir_moulures.py <logement.json> <cameras-photos.json> <dossier de la lecture>

L'ŒIL a écrit moulures.json dans le dossier de la lecture du logement (moteur/moulures_photos.consigne) : la suite des traits de chaque corniche et de chaque plinthe, leurs lignes
nommées ; les frises et les rosaces à dessin, dites « a_relever ». ATELYA fait le reste, dans <dossier>/moulures :
1. la MESURE des coupes, pour toutes les photos à la fois (preparer_moulures.py mesurer), puis les coins que l'œil a replacés sur les courbes de clarté (clarte_corniche.py) ;
2. le RELIEF des frises « a_relever » (relief_frise.py) : une frise que les photos ne disent pas assez bien n'est pas posée, sa bande reste lisse ;
3. le RELIEF des rosaces « a_relever » (relief_rosace.py), chacune posée là où les photos la montrent ;
4. moulures-finies.json : ce qui se pose ; et a-regarder : le contrôle sur les photos, les courbes de clarté, les frises et les rosaces relevées à côté des photos.
Deux à dix minutes. Rien n'est refait tant que la lecture, les photos placées et la forme du logement n'ont pas changé.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import clarte_corniche  # noqa: E402
import preparer_moulures  # noqa: E402
import relief_frise as frises  # noqa: E402
import relief_rosace as rosaces  # noqa: E402
from moteur import moulures_photos  # noqa: E402

LUE, FINIES = "moulures.json", Path("moulures") / "moulures-finies.json"  # (dans le dossier de la lecture)


def empreinte(logement: dict, cameras_json: Path, lue: Path) -> str:
    """Ce dont dépend le résultat : la lecture, les photos placées, la forme du logement et ses luminaires (pas ses couleurs, ni ses autres meubles), la méthode."""
    forme = [[{k: q.get(k) for k in champs} for q in logement.get(quoi) or []] for quoi, champs in (
        ("murs", ("id", "debut", "fin", "epaisseur")), ("ouvertures", ("id", "mur", "type", "position", "largeur", "hauteur", "allege")), ("pieces", ("id", "contour")))]
    sus = [moulures_photos.VERSION, forme, logement.get("hauteur_sous_plafond"), [rosaces.lampes(p["id"], logement) for p in logement["pieces"]]]
    return hashlib.sha256(json.dumps(sus, sort_keys=True, default=str).encode() + cameras_json.read_bytes() + lue.read_bytes()).hexdigest()


def finir(logement_json: Path, cameras_json: Path, dossier: Path) -> Path | None:
    """Voir en tête. Rend le fichier à poser (moteur/moulures_photos.appliquer) ; None si le logement n'a pas de lecture de ses moulures ; s'arrête si elle a un défaut."""
    lue, ici, finies = dossier / LUE, dossier / FINIES.parent, dossier / FINIES
    if not lue.is_file():
        return None
    lecture = json.loads(lue.read_text(encoding="utf-8"))
    marque, regarder, mesurees = ici / "empreinte.txt", ici / "a-regarder", ici / "moulures-mesurees.json"
    signe = empreinte(json.loads(logement_json.read_text(encoding="utf-8")), cameras_json, lue)
    if finies.is_file() and marque.is_file() and marque.read_text(encoding="utf-8") == signe:
        print(f"moulures : rien n'a changé depuis la dernière fois, {finies}", flush=True)
        return finies
    if regarder.is_dir():
        shutil.rmtree(regarder)  # (les images de la fois d'avant)
    if preparer_moulures.mesurer(logement_json, cameras_json, lue, ici):
        raise SystemExit(f"PLANTÉ : la lecture des moulures ({lue}) est à corriger, voir les défauts ci-dessus")
    for champ, nom in (("corniche", "corniches"), ("plinthes", "plinthes")):
        places = {p: {int(k): mm / 1000 for k, mm in d[champ]["replacees"].items()} for p, d in lecture["pieces"].items() if (d.get(champ) or {}).get("replacees")}
        if places:
            clarte_corniche.replacer(mesurees, mesurees, places, champ)
        frises.morceaux(logement_json, cameras_json, mesurees, ici / nom, None, champ == "corniche")
        clarte_corniche.montrer(ici / nom, regarder)
    if frises.a_relever(lecture):
        frises.relever(ici / "corniches", ici / "frises")
        frises.ajouter(ici / "frises" / "frises-relevees.json", mesurees, mesurees)
    shutil.copy2(mesurees, finies)
    if rosaces.dites(lecture):
        rosaces.morceaux(logement_json, cameras_json, mesurees, ici / "rosaces")
        rosaces.relever(ici / "rosaces", ici / "rosaces")
        rosaces.ajouter(logement_json, cameras_json, mesurees, ici / "rosaces" / "rosaces-relevees.json", finies)
    for image in (*(ici / "frises").glob("frise-*.png"), *(ici / "rosaces").glob("rosace-*.png")):
        shutil.copy2(image, regarder / image.name)
    if preparer_moulures.controle(logement_json, cameras_json, finies, regarder):
        raise SystemExit("PLANTÉ : ces moulures ne peuvent pas être posées, voir les défauts ci-dessus")
    marque.write_text(signe, encoding="utf-8")
    print(f"moulures finies : {finies} ; à REGARDER : {regarder}", flush=True)
    return finies


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    if finir(*(Path(a) for a in sys.argv[1:])) is None:
        raise SystemExit(f"PLANTÉ : pas de lecture des moulures ({LUE}) dans {sys.argv[3]}")
