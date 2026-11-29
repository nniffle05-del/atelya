#!/usr/bin/env bash
# ESSAI (29/11/2026) : LE VOILAGE PLUS DENSE LÀ OÙ IL EST VU DE BIAIS (réglage « voilage_de_biais », éteint par défaut ;
# moteur/unreal/preparer_cinematique.voilages), filmé sur les vues d'app-001 qui montrent ses voilages, avec les ombres de
# contact ; à comparer aux mêmes vues, voilage uni (..\atelya\b2\lumiere-film\plis-rideaux\apres-pa-ombres) par
# pc/verification/planche_plis_rideaux.py.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_voilage_de_biais.sh ..\atelya\b2\lumiere-film\plis-rideaux\voilage-biais.log -BesoinGo 11 -Relances 0
#
# Éditeur Unreal FERMÉ ; rien de lourd à côté. Rien n'est reconstruit ni rentré de nouveau dans Unreal.
# (NE JAMAIS MODIFIER un script .sh pendant qu'un tournage l'exécute : bash le lit au fur et à mesure, et reprendrait au milieu
# d'une ligne. D'où ce fichier à part, écrit pendant que film_plis_rideaux.sh tournait.)
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos
SUF="${1-pa}"
SANS_IMPORT=1 bash pc/verification/vues_rideaux.sh "plis-rideaux/voilage-biais" app-001 "$B/app-001-plis-$SUF-3d" "parquet001$SUF" \
  "$L/sol-des-photos/app-001/logement-meuble.json" "photo-04 photo-01 photo-08" --reglage ombres_contact=true --reglage voilage_de_biais=true \
  || { echo "PLANTÉ : voilage de biais"; exit 1; }
echo "code=0"
