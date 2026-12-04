#!/usr/bin/env bash
# LA NUIT AUTOMATIQUE (4/12/2026, CLAUDE.md § 000) : tous les logements de travail refaits par la chaîne d'Atelya jusqu'aux
# meubles, leur maquette Blender rendue depuis la place de chaque photo, puis LA NOTE D'ENSEMBLE et ce qui a bougé depuis
# l'essai d'avant. Aucun passage dans Unreal.
#     bash pc/semaine/nuit.sh <essai> [essai d'avant] [logements…]     (par pc\verification\lancer_detache.ps1)
# Sorties : ..\atelya\b2\semaine\<essai>\ (note\bilan.txt, <logement>\vues-blender\rendus\).
set -u
ESSAI="$1"; AVANT="${2:-}"; shift; [ $# -gt 0 ] && shift
LOGEMENTS="${*:-app-001 app-002 app-004 app-005 app-006}"
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
echo "=== nuit $ESSAI ($(date '+%d/%m %H:%M')) : la chaîne"
bash pc/semaine/chaine_des_logements.sh "$ESSAI" meubles $LOGEMENTS || { echo "PLANTÉ (chaîne)"; exit 1; }
echo "=== les images Blender ($(date +%H:%M))"
$PY outils/atelya/note_d_ensemble.py rendre "$ESSAI" $LOGEMENTS || { echo "PLANTÉ (images)"; exit 1; }
echo "=== la note ($(date +%H:%M))"
$PY outils/atelya/note_d_ensemble.py noter "$ESSAI" $LOGEMENTS || { echo "PLANTÉ (note)"; exit 1; }
if [ -n "$AVANT" ] && [ -f "../atelya/b2/semaine/$AVANT/note/bilan.json" ]; then
  $PY outils/atelya/note_d_ensemble.py comparer "$AVANT" "$ESSAI"
fi
echo "nuit finie ($(date +%H:%M))"
echo "code=0"
