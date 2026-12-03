#!/usr/bin/env bash
# Planches Blender « photo | essai d'avant | cuisine neuve » (3/12/2026), sur les seules photos de cuisine (et quelques meubles
# rigides recollés) : la cuisine neuve (ATELYA_CUISINE_NEUVE=1) n'est allumée QUE pour la maquette d'après.
#     bash pc/semaine/planches_cuisine_neuve.sh <essai avant> <essai après>
set -u
AVANT="$1"; APRES="$2"
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
S=../atelya/b2/semaine
mkdir -p "$S/$APRES/planches-blender"
export PYTHONIOENCODING=utf-8
for DEMANDE in app-001:photo-05,photo-06,photo-07 app-002:photo-05,photo-08,photo-09 app-004:photo-04,photo-05,photo-06 app-005:photo-06,photo-02; do
  L=${DEMANDE%%:*}
  echo "=== $DEMANDE ($(date +%H:%M))"
  rm -rf "$S/tmp-blender/$L"
  $PY pc/verification/planches_avant_apres.py "$S/$AVANT" "$S/$APRES" "$S/tmp-blender/$L" "$DEMANDE" \
      --fiche "$S/$APRES/$L/cameras-photos-affinees.json" --fiche-avant "$S/$AVANT/$L/cameras-photos-affinees.json" \
      --titres "$AVANT" "$APRES" --env-apres ATELYA_CUISINE_NEUVE=1 || { echo "PLANTÉ $L"; exit 1; }
  cp "$S/tmp-blender/$L/comparaison-$L.jpg" "$S/$APRES/planches-blender/" || { echo "PLANTÉ $L (pas de planche)"; exit 1; }
done
echo "fini ($(date +%H:%M))"
echo "code=0"
