#!/usr/bin/env bash
# Planches Blender « photo | meubles du catalogue tels quels | meubles repeints de la couleur de la photo » (2/12/2026),
# sur les logements d'un film de la semaine : même logement meublé, seul ATELYA_HABILLER_MEUBLES change.
#     bash pc/semaine/planches_habiller.sh <essai, ex. jour9> <sortie> [logements…]
set -u
ESSAI="$1"; SORTIE="$2"; shift 2
LOGEMENTS="${*:-app-001 app-002 app-004 app-005 app-006}"
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
D=../atelya/b2/semaine/$ESSAI
export PYTHONIOENCODING=utf-8
for L in $LOGEMENTS; do
  FICHE=$D/$L/cameras-photos-affinees.json
  PHOTOS=$($PY -c "import json,sys;print(','.join(sorted(json.load(open(sys.argv[1],encoding='utf-8'))['cameras'])))" "$FICHE")
  echo "=== $L : $PHOTOS ($(date +%H:%M))"
  $PY pc/verification/planches_avant_apres.py "$D" "$D" "$SORTIE/$L" "$L:$PHOTOS" --fiche "$FICHE" \
      --titres "couleurs du catalogue" "repeints comme la photo" --env-apres ATELYA_HABILLER_MEUBLES=1 || { echo "PLANTÉ $L"; exit 1; }
done
echo "fini ($(date +%H:%M)) code=0"
