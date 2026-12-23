"""Garder le PC éveillé pendant un long calcul (film Unreal, suite de tests, entraînement).

POURQUOI : Windows met le PC en veille au bout d'un moment sans clavier ni souris, et le calcul s'arrête sans rien dire jusqu'au
réveil (nuit du 22 au 23/12/2026 : la suite de tests a passé 1 h 49 au lieu de 25 min). Ce petit outil demande à Windows de
rester éveillé tant qu'il tourne, comme le fait un lecteur de vidéo.

COMMANDE (depuis le dossier du code, dans Git Bash) :
    (nohup ../atelya/.venv/Scripts/python.exe outils/eveil.py > /dev/null 2>&1 &)
    ../atelya/.venv/Scripts/python.exe outils/eveil.py 2     # durée en heures (4 par défaut), puis il s'arrête seul
Pour l'arrêter avant (PowerShell) :
    Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'eveil\\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Confirm:$false }

CE QU'IL NE TOUCHE PAS : aucun réglage de Windows (mode d'alimentation, délai de veille, écran) n'est modifié. La demande vaut
seulement tant que le programme tourne ; arrêté ou fini, le PC se remet en veille normalement. L'écran peut toujours s'éteindre.
"""
import ctypes
import sys
import time

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def main() -> None:
    heures = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    try:
        time.sleep(heures * 3600)
    finally:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)  # rend la main à Windows


if __name__ == "__main__":
    main()
