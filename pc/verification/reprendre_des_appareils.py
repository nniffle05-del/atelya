r"""REPRENDRE QUELQUES APPAREILS À L'ÉCRAN (16/12/2026, accord de NT : « Oui »).

    ..\atelya\.venv\Scripts\python.exe pc\verification\reprendre_des_appareils.py preparer <session> app-001:photo-12 app-002:photo-12 …
    ..\atelya\.venv\Scripts\python.exe pc\verification\reprendre_des_appareils.py ramener <session>

POURQUOI : NT a réglé à l'écran de vérification l'appareil de chaque photo (8 et 9/12) ; la maquette est construite depuis eux
(chantier 94) et le juge la regarde de là. Quelques-uns regardent ailleurs que la photo (chantier 59, liste du 16/12) : la
maquette y est juste mais la note la compte fausse. NT les reprend, et SEULEMENT eux : rien à refaire sur le plan ni sur les
autres photos.

« preparer » : pour chaque logement, un dossier de séance dans ..\atelya\reprise-appareils\<session>\<logement>\ :
  - lecture\ : copie du dossier de lecture QUE LA CHAÎNE UTILISE (pc/semaine/chaine_des_logements.sh), sans ses doutes : le plan
    montré est celui de la maquette, et « Terminer le plan » suffit ;
  - photos\ : les seules photos à reprendre, et leur part du fichier des appareils vérifiés (..\atelya\appareils-verifies\
    <logement>\pieces-des-photos.json) : l'écran les montre « à contrôler », peintes depuis l'appareil réglé, et on les corrige.
Puis UN fichier à double-cliquer, « Reprendre les appareils.bat », qui ouvre l'écran logement après logement.
« ramener » : les appareils rendus par l'écran remplacent ceux de ces photos dans ..\atelya\appareils-verifies\<logement>\
pieces-des-photos.json (l'ancien est gardé à côté, daté) ; les autres photos ne bougent pas. Ensuite : refaire la pose fine du
juge (pc/verification/appareils_du_juge.py) et renoter la référence (le juge regarde d'ailleurs).
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
PC = RACINE.parent / "atelya"
VERIFIES = PC / "appareils-verifies"
SEANCES = PC / "reprise-appareils"
PIECES = "pieces-des-photos.json"
EXTENSIONS = (".jpg", ".jpeg", ".png")
# les dossiers de lecture et de photos de la chaîne de la semaine (pc/semaine/chaine_des_logements.sh, à garder identiques)
DEPOTS = PC / "b2" / "etat-des-lieux" / "depots"
CHAINE = {"app-001": (PC / "lectures-claude" / "app-001", DEPOTS / "app-001"),
          "app-002": (PC / "b2" / "app-002" / "ecran-enchaine", DEPOTS / "app-002"),
          "app-004": (PC / "lectures-claude" / "v2" / "app-004", PC / "photos-clients" / "app-004" / "photos"),
          "app-005": (PC / "lectures-claude" / "app-005", PC / "photos-clients" / "app-005" / "photos"),
          "app-006": (PC / "lectures-claude" / "app-006", PC / "photos-clients" / "app-006" / "photos")}

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def part_des_appareils(verifies: dict, noms: list[str]) -> dict:
    """La part du fichier des appareils vérifiés qui concerne ces photos (pièce, confirmation, appareil, endroit)."""
    garder = lambda d: {n: v for n, v in (d or {}).items() if n in noms}
    sortie = {"pieces": garder(verifies.get("pieces")), "note": verifies.get("note", "")}
    if verifies.get("confirmees") is not None:
        sortie["confirmees"] = [n for n in verifies["confirmees"] if n in noms]
    for cle in ("appareils", "endroits"):
        if verifies.get(cle):
            sortie[cle] = garder(verifies[cle])
    return sortie


def remettre(verifies: dict, rendu: dict, noms: list[str]) -> dict:
    """Le fichier des appareils vérifiés où les photos `noms` prennent l'appareil, l'endroit et la pièce que l'écran a rendus ;
    les autres photos restent telles quelles."""
    sortie = json.loads(json.dumps(verifies))
    for cle in ("appareils", "endroits", "pieces"):
        for n in noms:
            if n in (rendu.get(cle) or {}):
                sortie.setdefault(cle, {})[n] = rendu[cle][n]
    if rendu.get("confirmees") is not None:
        sortie["confirmees"] = sorted(set(sortie.get("confirmees") or []) | {n for n in rendu["confirmees"] if n in noms})
    return sortie


def preparer(session: str, demandes: list[str]) -> Path:
    par_logement: dict[str, list[str]] = {}
    for d in demandes:
        logement, photo = d.split(":")
        par_logement.setdefault(logement, []).append(photo)
    racine = SEANCES / session
    lignes = ["@echo off", "title Atelya - reprendre des appareils", "chcp 65001 > nul"]
    for logement, noms in par_logement.items():
        lecture_src, photos_src = CHAINE[logement]
        verifies = json.loads((VERIFIES / logement / PIECES).read_text(encoding="utf-8"))
        ici = racine / logement
        lecture, photos = ici / "lecture", ici / "photos"
        if ici.exists():
            shutil.rmtree(ici)
        lecture.mkdir(parents=True)
        photos.mkdir(parents=True)
        for f in lecture_src.iterdir():
            if f.is_file() and f.suffix.lower() in (".json", ".png"):
                shutil.copy2(f, lecture / f.name)
        for f in ("logement-verifie.json", "resultat-verification.json", "fin-verification.json", "temps-verification.json",
                  "journal-des-gestes.json"):
            (lecture / f).unlink(missing_ok=True)  # une séance neuve : rien de la vérification d'avant
        v = json.loads((lecture / "verification.json").read_text(encoding="utf-8"))
        v["doutes"] = []  # le plan est celui de la maquette : on ne le revérifie pas
        (lecture / "verification.json").write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
        for n in noms:
            f = next((p for p in photos_src.iterdir() if p.stem == n and p.suffix.lower() in EXTENSIONS), None)
            if f is None:
                raise FileNotFoundError(f"{logement} : pas de {n} dans {photos_src}")
            shutil.copy2(f, photos / f.name)
        (photos / PIECES).write_text(json.dumps(part_des_appareils(verifies, noms), ensure_ascii=False, indent=1), encoding="utf-8")
        (ici / "photos-reprises.json").write_text(json.dumps({"logement": logement, "photos": noms}, ensure_ascii=False), encoding="utf-8")
        rel = lambda p: os.path.relpath(Path(p).resolve(), racine.resolve())
        python, outil = rel(sys.executable), rel(RACINE / "outils" / "atelya" / "verifier_plan_et_photos.py")
        for c in (python, outil, rel(lecture), rel(photos)):
            if not c.isascii():
                raise ValueError(f"chemin avec accent dans le raccourci : {c}")
        lignes += [f"echo.", f"echo === {logement} : {', '.join(noms)}",
                   f'"%~dp0{python}" "%~dp0{outil}" "%~dp0{rel(lecture)}" "%~dp0{rel(photos)}"',
                   "if errorlevel 1 pause"]
        print(f"{logement} : {len(noms)} photo(s) ({', '.join(noms)}) → {ici}")
    lignes += ["echo.", "echo C'est fini pour tous les logements : vous pouvez fermer cette fenetre.", "pause"]
    bat = racine / "Reprendre les appareils.bat"
    bat.write_text("\r\n".join(lignes) + "\r\n", encoding="ascii", newline="")
    print(f"à double-cliquer : {bat}")
    return bat


def ramener(session: str) -> int:
    racine = SEANCES / session
    date = time.strftime("%Y-%m-%d-%Hh%M")
    rendus = 0
    for ici in sorted(p for p in racine.iterdir() if (p / "photos-reprises.json").is_file()):
        quoi = json.loads((ici / "photos-reprises.json").read_text(encoding="utf-8"))
        logement, noms = quoi["logement"], quoi["photos"]
        if not (ici / "lecture" / "fin-verification.json").is_file():
            print(f"{logement} : séance pas terminée à l'écran, rien de ramené")
            continue
        rendu = json.loads((ici / "photos" / PIECES).read_text(encoding="utf-8"))
        cible = VERIFIES / logement / PIECES
        verifies = json.loads(cible.read_text(encoding="utf-8"))
        nouveau = remettre(verifies, rendu, noms)
        changees = [n for n in noms if (nouveau.get("appareils") or {}).get(n) != (verifies.get("appareils") or {}).get(n)]
        shutil.copy2(cible, cible.with_name(f"pieces-des-photos-avant-{date}.json"))
        cible.write_text(json.dumps(nouveau, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{logement} : {len(changees)} appareil(s) repris sur {len(noms)} ({', '.join(changees) or 'aucun'})")
        rendus += 1
    return 0 if rendus else 1


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("preparer", "ramener"):
        print(__doc__)
        return 2
    if sys.argv[1] == "preparer":
        preparer(sys.argv[2], sys.argv[3:])
        return 0
    return ramener(sys.argv[2])


if __name__ == "__main__":
    sys.exit(main())
