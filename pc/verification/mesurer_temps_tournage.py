r"""OÙ PART LE TEMPS D'UN TOURNAGE (28/11/2026) : le juge du temps du chantier « accélérer le film ». Ne change rien, ne lance rien.

    python pc/verification/mesurer_temps_tournage.py demarrages [journaux d'Unreal…]
    python pc/verification/mesurer_temps_tournage.py histoire [dossier des sorties, défaut ..\atelya\b2]

Pourquoi : un tournage de quatre vues prenait 2 h 48 le 26/11/2026, et on croyait le temps dans l'import du logement et dans le
calcul des images. Les journaux d'Unreal (D:\Atelya-Unreal\AtelyaStudio\Saved\Logs, lignes datées) disent autre chose : à
CHAQUE démarrage, Unreal recense tout ce que le studio contient (« AssetRegistryGather time 220 s ») avant de travailler.

- « demarrages » : pour chaque journal (sans nom donné : tous ceux du dossier, du plus ancien au plus récent), la durée du
  démarrage et sa part de RECENSEMENT du studio, de chargement du niveau, de TRAVAIL UTILE (import, préparation, images) ;
  le reste = lancement et arrêt du moteur. Unreal ne garde que les dix derniers journaux de chaque sorte.
- « histoire » : la durée d'un petit essai du film (3 images) au fil des jours, d'après tous les journal.txt des vues, à côté
  du nombre de niveaux déjà rentrés dans le studio ce jour-là (18/11 : 34 s avec 9 niveaux ; 28/11 : 250 s avec 37).
Les heures des journaux d'Unreal sont en temps universel (heure du PC moins une heure en hiver).
"""
from __future__ import annotations

import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RACINE = Path(__file__).resolve().parents[2]
STUDIO = Path("D:/Atelya-Unreal/AtelyaStudio")
JOURNAUX = STUDIO / "Saved" / "Logs"
DATE = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d):(\d{3})\]\[\s*\d+\]")
ESSAI = re.compile(r"essai \d+ : .*\((\d+) images?, (\d+) s\)")
FILM = re.compile(r"(\d+) images en ([\d.]+) min")


def lignes_datees(chemin: Path) -> list[tuple[float, str]]:
    sortie = []
    for ligne in chemin.read_text(encoding="utf-8", errors="replace").splitlines():
        m = DATE.match(ligne)
        if m:
            t = datetime.strptime(m.group(1), "%Y.%m.%d-%H.%M.%S").timestamp() + int(m.group(2)) / 1000
            sortie.append((t, ligne[m.end():].strip()))
    return sortie


def budget(chemin: Path) -> dict | None:
    """Le budget d'un démarrage d'Unreal : recensement du studio (le fil principal attend après la lecture du cache du registre ;
    à l'import, de part et d'autre de la ligne de maintenance du cache, écrite par un autre fil), chargement du niveau dans
    l'éditeur, travail utile (de la première ligne du script, de l'import ou du rendu à la dernière), et le reste."""
    lignes = lignes_datees(chemin)
    if len(lignes) < 2:
        return None
    t0, t1 = lignes[0][0], lignes[-1][0]
    recensement = niveau = 0.0
    for (ta, a), (tb, b) in zip(lignes, lignes[1:]):
        d = tb - ta
        if d > 20 and ("AssetDataGatherer spent" in a or ("Maintenance finished" in a and "LevelInstanceEditor" in b)
                       or "AssetRegistryGather time" in b):
            recensement += d
        elif d > 15 and ("Compacting FUObjectHashTables" in a or "orphan Actors" in b):
            niveau += d
    debut = next((t for t, l in lignes if t - t0 > 30 and ("LogMovieRenderPipeline: [" in l or "Interchange start importing" in l
                                                         or "LogPython: ATELYA" in l)), None)
    fin = max((t for t, l in lignes if "ATELYA" in l or "LogMovieRenderPipeline" in l or "Interchange" in l
               or "InternalPromptForCheckoutAndSave" in l), default=t1)
    utile = max(fin - debut, 0.0) if debut else 0.0
    total = t1 - t0
    return {"debut": t0, "total": total, "recensement": recensement, "niveau": niveau, "utile": utile,
            "reste": total - recensement - niveau - utile}


def demarrages(noms: list[str]) -> int:
    chemins = [Path(n) for n in noms] or sorted(JOURNAUX.glob("*.log"), key=lambda p: p.stat().st_mtime)
    print(f"{'journal':46} {'début':>14} {'total':>6} {'recens.':>8} {'niveau':>7} {'utile':>6} {'reste':>6}   (secondes)")
    somme = dict.fromkeys(("total", "recensement", "niveau", "utile", "reste"), 0.0)
    n = 0
    for p in chemins:
        b = budget(p)
        if b is None or b["total"] < 30:  # (un journal sans ligne datée, ou un démarrage interrompu tout de suite)
            continue
        n += 1
        print(f"{p.name:46} {datetime.fromtimestamp(b['debut']):%d/%m %H:%M:%S} {b['total']:6.0f} {b['recensement']:8.0f} "
              f"{b['niveau']:7.0f} {b['utile']:6.0f} {b['reste']:6.0f}")
        for k in somme:
            somme[k] += b[k]
    if n:
        print(f"{'SOMME de ' + str(n) + ' démarrages':46} {'':14} {somme['total']:6.0f} {somme['recensement']:8.0f} "
              f"{somme['niveau']:7.0f} {somme['utile']:6.0f} {somme['reste']:6.0f}")
        print(f"recensement du studio : {100 * somme['recensement'] / somme['total']:.0f} % du temps d'Unreal ; "
              f"travail utile : {100 * somme['utile'] / somme['total']:.0f} %")
    return 0


def histoire(racine: Path) -> int:
    logements = STUDIO / "Content" / "Logements"
    niveaux = sorted(p.stat().st_ctime for p in logements.iterdir() if p.is_dir()) if logements.is_dir() else []
    lignes = []
    for j in racine.rglob("journal.txt"):
        texte = j.read_text(encoding="utf-8", errors="replace")
        essais = [int(m.group(2)) for m in ESSAI.finditer(texte) if m.group(1) == "3"]
        films = [float(m.group(2)) * 60 for m in FILM.finditer(texte) if m.group(1) == "3"]
        if essais:
            lignes.append((j.stat().st_mtime, statistics.median(essais), statistics.median(films) if films else 0.0, len(essais),
                           str(j.parent.relative_to(racine))))
    print("date          niveaux   essai (3 images)   film (3 images)   essais   tournage")
    for t, essai, film, n, nom in sorted(lignes):
        k = sum(1 for c in niveaux if c <= t)
        print(f"{datetime.fromtimestamp(t):%d/%m %H:%M}    {k:3d}        {essai:5.0f} s           {film:5.0f} s        {n:3d}     {nom}")
    return 0


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("demarrages", "histoire"):
        print(__doc__)
        return 1
    if sys.argv[1] == "demarrages":
        return demarrages(sys.argv[2:])
    return histoire(Path(sys.argv[2]) if len(sys.argv) > 2 else Path("..") / "atelya" / "b2")


if __name__ == "__main__":
    sys.exit(main())
