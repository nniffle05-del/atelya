r"""LA SÉANCE D'UNREAL : Unreal démarre UNE fois pour tout un tournage (28/11/2026, chantier « accélérer le film »).

    ATELYA_SEANCE=1 python outils/unreal/vues_photos_unreal.py …      (ou cinematique_unreal.py, film_unreal.py, balade_unreal.py)
    python outils/unreal/seance_unreal.py fermer                      (fermer une séance restée ouverte)

Pourquoi : mesuré le 28/11/2026 (pc/verification/mesurer_temps_tournage.py), Unreal était relancé 6 à 14 fois par vue, et
chaque démarrage passe ~3 min 40 s à recenser tout ce que le studio contient pour 4 à 13 s de travail utile (81 % du temps
d'un tournage). Avec ATELYA_SEANCE=1, l'éditeur Unreal est ouvert une fois, sans fenêtre, avec l'agent
moteur/unreal/seance.py ; l'import, les préparations et les rendus (essais du photographe, film) lui sont demandés l'un après
l'autre par des fichiers déposés dans D:\Atelya-Unreal\seance ; il est refermé à la fin. Les scripts lus par Unreal et les
réglages de rendu sont LES MÊMES qu'avant : seule change la façon de les lancer. Sans ATELYA_SEANCE : comme avant.

Le juge : pc/verification/film_accelerer.sh (la même vue, à l'ancienne et en séance, comparée point par point).
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

STUDIO = Path(r"D:\Atelya-Unreal")
PROJET = STUDIO / "AtelyaStudio" / "AtelyaStudio.uproject"
MOTEUR_UE = Path(r"D:\Epic Games\UE_5.8\Engine\Binaries\Win64")
DOSSIER = STUDIO / "seance"
AGENT = Path(__file__).resolve().parents[2] / "moteur" / "unreal" / "seance.py"
JOURNAL_UE = PROJET.parent / "Saved" / "Logs" / "Seance.log"
ATTENTE_OUVERTURE_S = 1800  # le recensement du studio a pris jusqu'à 6 minutes ; un premier démarrage compile aussi des effets
ATTENTE_SCRIPT_S = 3600
ATTENTE_RENDU_S = 4 * 3600


def demandee() -> bool:
    return os.environ.get("ATELYA_SEANCE", "") not in ("", "0")


def _vivant(pid: int) -> bool:
    poignee = ctypes.windll.kernel32.OpenProcess(0x00100000, False, int(pid))  # SYNCHRONIZE
    if not poignee:
        return False
    try:
        return ctypes.windll.kernel32.WaitForSingleObject(poignee, 0) == 0x102  # WAIT_TIMEOUT : il tourne encore
    finally:
        ctypes.windll.kernel32.CloseHandle(poignee)


def _fiche() -> dict | None:
    f = DOSSIER / "seance.json"
    if not f.is_file():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def active() -> bool:
    """Une séance est-elle ouverte et prête (son Unreal tourne, le recensement est fini) ?"""
    fiche = _fiche()
    return bool(fiche) and (DOSSIER / "pret.json").is_file() and _vivant(fiche["pid"])


def _editeurs_ouverts() -> list[str]:
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"],
                       capture_output=True, text=True, errors="replace")
    return [l for l in r.stdout.splitlines() if "AtelyaStudio" in l]


def ouvrir() -> dict:
    """Ouvre la séance : l'éditeur Unreal sans fenêtre, avec l'agent ; rend la main quand le recensement du studio est fini.
    Une séance restée ouverte après un plantage est d'abord refermée (c'est NOTRE Unreal) ; un autre éditeur ouvert sur le
    studio (NT regarde) fait refuser : deux Unreal sur la même carte graphique la font planter (11/11/2026)."""
    ancienne = _fiche()
    if ancienne and _vivant(ancienne["pid"]):
        subprocess.run(["taskkill", "/PID", str(ancienne["pid"]), "/T", "/F"], capture_output=True)
        time.sleep(5)
    autres = _editeurs_ouverts()
    if autres:
        sys.exit(f"PLANTÉ : séance d'Unreal non ouverte : l'éditeur Unreal est déjà ouvert sur le studio (le fermer) : {autres[0][:120]}")
    if DOSSIER.exists():
        shutil.rmtree(DOSSIER)
    DOSSIER.mkdir(parents=True)
    copie = PROJET.parent / "Scripts" / AGENT.name
    copie.parent.mkdir(exist_ok=True)
    shutil.copy2(AGENT, copie)
    debut = time.time()
    # (une seule chaîne : Unreal veut -ExecCmds="…" avec les guillemets APRÈS le signe égal, ce qu'une liste ne sait pas écrire)
    processus = subprocess.Popen(f'"{MOTEUR_UE / "UnrealEditor.exe"}" "{PROJET}" '
                                 f'-ExecCmds="py {copie.as_posix()} {DOSSIER.as_posix()}" '
                                 "-unattended -nop4 -nosplash -NoLoadingScreen -RenderOffscreen -log=Seance.log")
    (DOSSIER / "seance.json").write_text(json.dumps({"pid": processus.pid, "debut": debut, "numero": 0}), encoding="utf-8")
    pret = DOSSIER / "pret.json"
    while not pret.is_file():
        if processus.poll() is not None:
            sys.exit(f"PLANTÉ : séance d'Unreal : l'éditeur s'est arrêté pendant son ouverture (code {processus.returncode}) ; "
                     f"journal {JOURNAL_UE}")
        if time.time() - debut > ATTENTE_OUVERTURE_S:
            processus.kill()
            sys.exit(f"PLANTÉ : séance d'Unreal : pas prête après {ATTENTE_OUVERTURE_S // 60} minutes ; journal {JOURNAL_UE}")
        time.sleep(1.0)
    bilan = {"ouverture_s": round(time.time() - debut, 1), **json.loads(pret.read_text(encoding="utf-8"))}
    print(f"séance d'Unreal ouverte en {bilan['ouverture_s']:.0f} s (recensement du studio compris)", flush=True)
    return bilan


def _commande(contenu: dict, attente_s: float) -> dict:
    fiche = _fiche()
    if not fiche or not _vivant(fiche["pid"]):
        sys.exit("PLANTÉ : séance d'Unreal : l'éditeur n'est plus là")
    numero = int(fiche.get("numero", 0)) + 1
    fiche["numero"] = numero
    (DOSSIER / "seance.json").write_text(json.dumps(fiche), encoding="utf-8")
    provisoire = DOSSIER / f"commande-{numero}.tmp"
    provisoire.write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    os.replace(provisoire, DOSSIER / f"commande-{numero}.json")
    reponse = DOSSIER / f"reponse-{numero}.json"
    debut = time.time()
    while not reponse.is_file():
        if not _vivant(fiche["pid"]):
            sys.exit(f"PLANTÉ : séance d'Unreal : l'éditeur s'est arrêté pendant « {contenu.get('genre')} » ; journal {JOURNAL_UE}")
        if time.time() - debut > attente_s:
            sys.exit(f"PLANTÉ : séance d'Unreal : pas de réponse à « {contenu.get('genre')} » après {attente_s / 60:.0f} minutes ; "
                     f"journal {JOURNAL_UE}")
        time.sleep(0.2)
    return json.loads(reponse.read_text(encoding="utf-8"))


def script(chemin: Path, *arguments: str) -> dict:
    """Un script d'Atelya lu par Unreal, dans la séance. Rend {"ok", "lignes" (ses unreal.log), "erreur"}."""
    return _commande({"genre": "script", "script": Path(chemin).as_posix(), "args": [str(a) for a in arguments]}, ATTENTE_SCRIPT_S)


def rendre(nom: str, reglage: str) -> dict:
    """Le rendu du plan du niveau `nom` avec son réglage « Essai » ou « Rendu », dans la séance."""
    return _commande({"genre": "rendre", "nom": nom, "reglage": reglage}, ATTENTE_RENDU_S)


def fermer() -> None:
    """Referme la séance : demande à l'agent de quitter, puis s'assure que l'éditeur est bien parti."""
    fiche = _fiche()
    if not fiche:
        return
    if _vivant(fiche["pid"]):
        if (DOSSIER / "pret.json").is_file():
            numero = int(fiche.get("numero", 0)) + 1
            (DOSSIER / f"commande-{numero}.json").write_text(json.dumps({"genre": "quitter"}), encoding="utf-8")
            for _ in range(120):
                if not _vivant(fiche["pid"]):
                    break
                time.sleep(1.0)
        if _vivant(fiche["pid"]):
            subprocess.run(["taskkill", "/PID", str(fiche["pid"]), "/T", "/F"], capture_output=True)
    (DOSSIER / "seance.json").unlink(missing_ok=True)
    (DOSSIER / "pret.json").unlink(missing_ok=True)
    print("séance d'Unreal refermée", flush=True)


def ouvrir_si_demandee() -> bool:
    """Ouvre la séance si ATELYA_SEANCE la demande et qu'aucune n'est déjà ouverte. Rend vrai si c'est CET appel qui l'a
    ouverte (c'est alors à lui de la refermer : `finally: fermer()`)."""
    if not demandee() or active():
        return False
    ouvrir()
    return True


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) > 1 and sys.argv[1] == "fermer":
        fermer()
    elif len(sys.argv) > 1 and sys.argv[1] == "ouvrir":
        print(json.dumps(ouvrir(), ensure_ascii=False))
    else:
        print(__doc__)
