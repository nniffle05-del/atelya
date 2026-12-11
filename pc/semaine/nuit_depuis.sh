#!/usr/bin/env bash
# LA NUIT COURTE (4/12/2026) : un essai refait DEPUIS une étape de la chaîne, à partir d'un essai déjà fait. Tout ce qui est
# avant l'étape est RECOPIÉ (donc identique) : la différence de note ne vient que du changement essayé, pas du hasard des
# étapes d'avant (place des appareils, sols…). Puis les images Blender, LA NOTE D'ENSEMBLE et ce qui a bougé.
#     bash pc/semaine/nuit_depuis.sh <essai> <essai source> <étape : baies | murs | sols | meubles> [logements…]
#     bash pc/semaine/nuit_depuis.sh <essai> <essai à comparer> images [logements…]   (sans chaîne : refaire images et note de <essai>)
#     (par pc\verification\lancer_detache.ps1 ; ~40 min pour cinq logements depuis « meubles »)
# Sorties : ..\atelya\b2\semaine\<essai>\ (note\bilan.txt, <logement>\vues-blender\rendus\).
set -u
if [ $# -lt 3 ]; then echo "PLANTÉ : il faut l essai, l essai source et l étape"; exit 2; fi
ESSAI="$1"; SOURCE="$2"; DEPUIS="$3"; shift 3
LOGEMENTS="${*:-app-001 app-002 app-004 app-005 app-006}"
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
S=../atelya/b2/semaine
[ -d "$S/$SOURCE" ] || { echo "PLANTÉ : pas d essai $SOURCE"; exit 1; }
echo "=== nuit courte $ESSAI depuis « $DEPUIS » de $SOURCE ($(date '+%d/%m %H:%M'))"
if [ "$DEPUIS" != "images" ]; then
  for L in $LOGEMENTS; do
    if [ ! -f "$S/$ESSAI/$L/logement-depart.json" ]; then  # (une relance après un plantage ne recopie pas)
      [ -d "$S/$SOURCE/$L" ] || { echo "PLANTÉ : pas de $L dans $SOURCE"; exit 1; }
      mkdir -p "$S/$ESSAI"
      cp -r "$S/$SOURCE/$L" "$S/$ESSAI/$L" || { echo "PLANTÉ (copie de $L)"; exit 1; }
      # (11/12/2026) les images de l essai source ne sont pas celles de cet essai : ni les vues, ni la base vide (restée
      # trois essais de suite celle de n58, et regardée à tort comme celle du jour) ; « note_d_ensemble.py base » la refait
      rm -rf "$S/$ESSAI/$L/vues-blender" "$S/$ESSAI/$L/base-vide" "$S/$ESSAI/$L/logement-base.json"
    fi
  done
  DEPUIS="$DEPUIS" bash pc/semaine/chaine_des_logements.sh "$ESSAI" meubles $LOGEMENTS || { echo "PLANTÉ (chaîne)"; exit 1; }
fi
echo "=== les images Blender ($(date +%H:%M))"
$PY outils/atelya/note_d_ensemble.py rendre "$ESSAI" $LOGEMENTS || { echo "PLANTÉ (images)"; exit 1; }
echo "=== la note ($(date +%H:%M))"
$PY outils/atelya/note_d_ensemble.py noter "$ESSAI" $LOGEMENTS || { echo "PLANTÉ (note)"; exit 1; }
[ -f "$S/$SOURCE/note/bilan.json" ] && $PY outils/atelya/note_d_ensemble.py comparer "$SOURCE" "$ESSAI"
echo "nuit finie ($(date +%H:%M))"
echo "code=0"
