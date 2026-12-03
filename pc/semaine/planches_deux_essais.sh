#!/usr/bin/env bash
# Planches Blender « photo | essai d'avant | essai d'après » (3/12/2026) : les MÊMES logements refaits par deux essais de la
# semaine (ex. jour10 et jour11), vus depuis la place des photos. Places et formes (règle 25) ; l'aspect se juge dans le film.
#     bash pc/semaine/planches_deux_essais.sh <essai avant> <essai après> [logements…]
# Maquettes temporaires dans ..\atelya\b2\semaine\tmp-blender (remplacées à chaque passage) ; planches recopiées dans
# ..\atelya\b2\semaine\<essai après>\planches-blender\comparaison-<logement>.jpg
set -u
AVANT="$1"; APRES="$2"; shift 2
LOGEMENTS="${*:-app-001 app-002 app-004 app-005 app-006}"
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
S=../atelya/b2/semaine
mkdir -p "$S/$APRES/planches-blender"
export PYTHONIOENCODING=utf-8
for L in $LOGEMENTS; do
  FICHE=$S/$APRES/$L/cameras-photos-affinees.json
  FICHE_AVANT=$S/$AVANT/$L/cameras-photos-affinees.json
  PHOTOS=$($PY -c "import json,sys;print(','.join(sorted(json.load(open(sys.argv[1],encoding='utf-8'))['cameras'])))" "$FICHE")
  echo "=== $L : $PHOTOS ($(date +%H:%M))"
  rm -rf "$S/tmp-blender/$L"
  $PY pc/verification/planches_avant_apres.py "$S/$AVANT" "$S/$APRES" "$S/tmp-blender/$L" "$L:$PHOTOS" --fiche "$FICHE" \
      --fiche-avant "$FICHE_AVANT" --titres "$AVANT" "$APRES" ${ENV_APRES:+--env-apres $ENV_APRES} || { echo "PLANTÉ $L"; exit 1; }
  cp "$S/tmp-blender/$L/comparaison-$L.jpg" "$S/$APRES/planches-blender/" || { echo "PLANTÉ $L (pas de planche)"; exit 1; }
done
echo "fini ($(date +%H:%M))"
echo "code=0"
