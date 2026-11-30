r"""LA SÉANCE D'UNREAL : Unreal démarre UNE fois pour tout un tournage (28/11/2026, chantier « accélérer le film »).

    python outils/unreal/vues_photos_unreal.py …                      (ou cinematique_unreal.py, film_unreal.py, balade_unreal.py,
                                                                       de_l_ecran_au_film.py : la séance est PAR DÉFAUT, pour
                                                                       les préparations ; les rendus restent lancés à part)
    ATELYA_SEANCE=1 python outils/unreal/vues_photos_unreal.py …      (les rendus aussi dans la séance : plus rapide, en réserve)
    ATELYA_SEANCE=0 python outils/unreal/vues_photos_unreal.py …      (l'ancienne manière, pour comparer)
    python outils/unreal/seance_unreal.py fermer                      (fermer une séance restée ouverte)

Pourquoi : mesuré le 28/11/2026 (pc/verification/mesurer_temps_tournage.py), Unreal était relancé 6 à 14 fois par vue, et
chaque démarrage passe ~3 min 40 s à recenser tout ce que le studio contient pour 4 à 13 s de travail utile (81 % du temps
d'un tournage). Par défaut depuis le 29/11/2026, l'éditeur Unreal est ouvert une fois, sans fenêtre, avec l'agent
moteur/unreal/seance.py ; l'import et les préparations lui sont demandés l'un après l'autre par des fichiers déposés dans
D:\Atelya-Unreal\seance ; il est refermé à la fin. Les RENDUS (essais du photographe, film) restent lancés à part, comme
avant : ce sont exactement les mêmes images (voir mode()). Chaque ouverture récrit aussi l'inventaire du studio, qui ne peut
plus vieillir (c'était la cause des 3 min 40 s). ATELYA_SEANCE=1 : les rendus aussi dans la séance. ATELYA_SEANCE=0 : comme avant.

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
# Unreal s'arrête parfois de lui-même au milieu d'une séance (29/11/2026, 5e vue d'app-001 : « Assertion failed: Code ==
# CURLM_OK », un défaut d'Unreal dans sa réserve de calculs « Zen », ni la mémoire ni nos scripts) : la séance est alors
# ROUVERTE et la demande REJOUÉE, au plus RELANCES fois par demande. C'est sans risque : chaque préparation enregistre son
# travail sur le disque, et un rendu ne dépend que de ce qui est enregistré (c'est exactement l'ancienne manière, où Unreal
# était relancé entre la préparation et le rendu).
RELANCES = 2


def mode() -> str:
    """La manière de tourner, d'après ATELYA_SEANCE (29/11/2026, accord écrit de NT pour la séance par défaut : « Oui, fais tout ») :

    - « scripts » (LE DÉFAUT) : Unreal reste ouvert, SANS carte graphique (-nullrhi), pour l'import et toutes les préparations ;
      chaque rendu est lancé à part comme il l'a toujours été (« -game ») : ce sont EXACTEMENT les images d'avant ;
    - « complete » (ATELYA_SEANCE=1 ou complete) : les rendus aussi se font dans l'Unreal resté ouvert : le plus rapide (une vue
      en ~1 minute), mais PAS tout à fait les mêmes images (jugé le 29/11/2026 sur les trois logements : ombres un peu plus
      plates sur certaines vues, première mesure des murs jusqu'à 0,12 cran plus claire, relief des murs 15,9 pour 16,8 à
      l'ancienne et 22,2 sur les photos ; cause non trouvée : ni l'ordre des vues, ni la géométrie fine, ni les réglages de
      qualité) : EN RÉSERVE ;
    - « » (ATELYA_SEANCE=0) : l'ancienne manière, Unreal relancé pour chaque préparation et chaque rendu."""
    v = os.environ.get("ATELYA_SEANCE", "scripts").strip().lower()
    return {"0": "", "": "scripts", "scripts": "scripts", "1": "complete", "complete": "complete"}.get(v, "scripts")


def demandee() -> bool:
    return mode() != ""


def rend_les_images() -> bool:
    """La séance OUVERTE fait-elle aussi les rendus (mode « complete ») ? Sinon ils sont lancés à part, comme avant."""
    fiche = _fiche()
    return bool(fiche) and fiche.get("mode") == "complete" and active()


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
    # Un Unreal sans écran qui FINIT DE SE FERMER (« -unattended » : une séance qu'on vient de refermer, un rendu lancé à part)
    # n'est pas l'éditeur de NT : on l'attend. Le 30/11/2026 un tournage a planté ici, la séance d'un gros logement
    # (3,5 millions de triangles) n'ayant pas fini de quitter quand la suivante s'ouvrait. Deux minutes au plus.
    autres = _editeurs_ouverts()
    attente = time.time() + 120
    while autres and all("-unattended" in a for a in autres) and time.time() < attente:
        time.sleep(3)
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
    # (mode « scripts » : -nullrhi, l'éditeur ne touche pas à la carte graphique, que les rendus lancés à part ont pour eux)
    choisi = mode() or "scripts"
    processus = subprocess.Popen(f'"{MOTEUR_UE / "UnrealEditor.exe"}" "{PROJET}" '
                                 f'-ExecCmds="py {copie.as_posix()} {DOSSIER.as_posix()}" '
                                 "-unattended -nop4 -nosplash -NoLoadingScreen "
                                 + ("-RenderOffscreen" if choisi == "complete" else "-nullrhi") + " -log=Seance.log")
    (DOSSIER / "seance.json").write_text(json.dumps({"pid": processus.pid, "debut": debut, "numero": 0, "mode": choisi}),
                                         encoding="utf-8")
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
    print(f"séance d'Unreal ouverte en {bilan['ouverture_s']:.0f} s (recensement du studio compris ; "
          f"{'rendus dans la séance' if choisi == 'complete' else 'rendus lancés à part, comme avant'})", flush=True)
    return bilan


def _commande(contenu: dict, attente_s: float) -> dict:
    """Une demande à l'agent, et sa réponse. Si Unreal s'arrête en route : séance rouverte, demande rejouée (RELANCES)."""
    if not _fiche():
        sys.exit("PLANTÉ : séance d'Unreal : aucune séance ouverte")
    for essai in range(RELANCES + 1):
        reponse = _une_commande(contenu, attente_s)
        if reponse is not None:
            return reponse
        if essai == RELANCES:
            break
        print(f"séance d'Unreal : l'éditeur s'est arrêté pendant « {contenu.get('genre')} » ; elle est rouverte et la demande "
              f"rejouée (reprise {essai + 1} sur {RELANCES} ; les journaux d'Unreal sont gardés dans {JOURNAL_UE.parent})", flush=True)
        ouvrir()
    sys.exit(f"PLANTÉ : séance d'Unreal : l'éditeur s'est arrêté {RELANCES + 1} fois pendant « {contenu.get('genre')} » ; "
             f"journal {JOURNAL_UE}")


def _une_commande(contenu: dict, attente_s: float) -> dict | None:
    """La demande déposée, la réponse attendue ; None si l'éditeur n'est plus là (avant ou pendant)."""
    fiche = _fiche()
    if not fiche or not _vivant(fiche["pid"]):
        return None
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
            return None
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
    """Ouvre la séance (sauf ATELYA_SEANCE=0) si aucune n'est déjà ouverte. Rend vrai si c'est CET appel qui l'a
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
