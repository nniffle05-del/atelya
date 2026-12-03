#!/usr/bin/env bash
# LE JOUR À TRAVERS LES RIDEAUX (29/11/2026) : les vues qui montrent des rideaux épais, tournées avec une part du jour qui
# traverse le tissu (réglage « rideaux_jour », moteur/unreal/preparer_cinematique.rideaux_au_jour), à comparer aux mêmes vues
# sans (..\atelya\b2\lumiere-film\formes-entieres\apres) par pc/verification/mesurer_rideaux_film.py (la force des plis).
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_rideaux_jour.sh ..\atelya\b2\lumiere-film\rideaux-tissu\jour.log -BesoinGo 11 -Relances 0 0.5
#
# Éditeur Unreal FERMÉ ; rien de lourd à côté. À la fin, les rideaux sont remis comme avant (part 0) : rien ne reste changé.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PART="${1-0.5}"
VUES_002="" VUES_001="photo-08 photo-10" VUES_004="photo-12 photo-09 photo-10 photo-07" \
  bash pc/verification/vues_lumiere.sh "rideaux-tissu/jour-$PART" --reglage "rideaux_jour=$PART" || { echo "PLANTÉ : vues avec le jour à travers les rideaux"; exit 1; }
echo "code=0"
