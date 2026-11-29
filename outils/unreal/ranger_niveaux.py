r"""RANGER À PART les anciens logements du studio Unreal, et savoir les REMETTRE (29/11/2026, accord écrit de NT : « Oui, fais tout »).

    python outils/unreal/ranger_niveaux.py liste
    python outils/unreal/ranger_niveaux.py ranger --garder parquet001m parquet002e parquet004u
    python outils/unreal/ranger_niveaux.py remettre parquet004q [autre…]

Pourquoi : chaque tournage rentrait le logement dans Unreal sous un nom nouveau ; le studio en comptait 40 (29 Go), dont 3
servent. Rien n'est supprimé : les dossiers /Game/Logements/<nom> qu'on ne garde pas sont DÉPLACÉS de
D:\Atelya-Unreal\AtelyaStudio\Content\Logements vers D:\Atelya-Unreal\Logements-ranges (même disque : c'est immédiat, et cela
ne libère pas de place ; la place ne se libère que si NT décide un jour de supprimer ce dossier). Hors du dossier « Content »,
Unreal ne les voit plus. Chaque logement est indépendant des autres (vérifié le 29/11/2026 : aucun fichier d'un logement ne
cite un autre logement) : le remettre = le redéplacer. Éditeur Unreal FERMÉ (il tient les fichiers du studio).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

STUDIO = Path(r"D:\Atelya-Unreal")
LOGEMENTS = STUDIO / "AtelyaStudio" / "Content" / "Logements"
RANGES = STUDIO / "Logements-ranges"
REGISTRE = RANGES / "registre.json"


def _unreal_ouvert() -> bool:
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnrealEditor*"], capture_output=True, text=True, errors="replace")
    return "UnrealEditor" in r.stdout


def _dossiers(racine: Path) -> list[str]:
    return sorted(d.name for d in racine.iterdir() if d.is_dir()) if racine.is_dir() else []


def _noter(action: str, noms: list[str]) -> None:
    registre = json.loads(REGISTRE.read_text(encoding="utf-8")) if REGISTRE.is_file() else []
    registre.append({"quand": time.strftime("%Y-%m-%d %H:%M"), "action": action, "logements": noms})
    REGISTRE.write_text(json.dumps(registre, indent=1, ensure_ascii=False), encoding="utf-8")


def ranger(garder: list[str]) -> list[str]:
    """Déplace hors du studio tous les logements sauf `garder` ; rend la liste des logements rangés."""
    presents = _dossiers(LOGEMENTS)
    absents = [g for g in garder if g not in presents]
    if absents:
        sys.exit(f"PLANTÉ : logement(s) à garder introuvable(s) dans le studio : {', '.join(absents)} (rien n'a été déplacé)")
    RANGES.mkdir(exist_ok=True)
    faits = []
    try:
        for nom in presents:
            if nom in garder:
                continue
            cible = RANGES / nom
            if cible.exists():
                sys.exit(f"PLANTÉ : {cible} existe déjà (un logement du même nom est déjà rangé) ; déjà déplacés : {faits}")
            (LOGEMENTS / nom).rename(cible)
            faits.append(nom)
    finally:  # (un dossier tenu par un autre programme arrête le rangement : ce qui est déjà déplacé reste noté)
        if faits:
            _noter("ranger", faits)
    return faits


def remettre(noms: list[str]) -> list[str]:
    """Redéplace des logements rangés dans le studio."""
    faits = []
    for nom in noms:
        source, cible = RANGES / nom, LOGEMENTS / nom
        if not source.is_dir():
            sys.exit(f"PLANTÉ : {nom} n'est pas rangé dans {RANGES} ; déjà remis : {faits}")
        if cible.exists():
            sys.exit(f"PLANTÉ : {nom} existe déjà dans le studio ; déjà remis : {faits}")
        source.rename(cible)
        faits.append(nom)
    if faits:
        _noter("remettre", faits)
    return faits


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="action", required=True)
    s.add_parser("liste")
    r = s.add_parser("ranger")
    r.add_argument("--garder", nargs="+", required=True, help="les logements qui restent dans le studio")
    m = s.add_parser("remettre")
    m.add_argument("noms", nargs="+")
    a = p.parse_args()
    if a.action == "liste":
        print(f"dans le studio ({len(_dossiers(LOGEMENTS))}) : {' '.join(_dossiers(LOGEMENTS))}")
        print(f"rangés à part ({len(_dossiers(RANGES))}) : {' '.join(_dossiers(RANGES))}")
        return 0
    if _unreal_ouvert():
        sys.exit("PLANTÉ : Unreal est ouvert (il tient les fichiers du studio) : le fermer d'abord")
    faits = ranger(a.garder) if a.action == "ranger" else remettre(a.noms)
    print(f"{'rangés à part' if a.action == 'ranger' else 'remis dans le studio'} ({len(faits)}) : {' '.join(faits)}")
    print(f"dans le studio ({len(_dossiers(LOGEMENTS))}) : {' '.join(_dossiers(LOGEMENTS))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
