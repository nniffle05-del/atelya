#!/usr/bin/env bash
# « UNE CAMÉRA N'EST JAMAIS DANS UN MEUBLE » (29/11/2026) : les vues qui posaient problème, tournées dans le film avec les deux
# garde-fous (moteur/appareil_libre.py : caméra sortie d'un meuble ou d'un mur ; vues_photos_unreal.py : une vue que le
# photographe n'a pas su régler prend le réglage de sa pièce) :
#   app-002 photo 10 (l'ancien relevé à la main met l'appareil DANS un mur), photo 09 (photographe contre le plan de travail :
#   remise dans le juge de la lumière) ; app-004 photos 05 et 06 (cuisine : la 05 sortait toute jaune), 07 et 02 (témoins).
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_cameras.sh ..\atelya\b2\lumiere-film\cameras\tournage.log -BesoinGo 11 -Relances 0
#
# Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
[ "${1-}" = app-004 ] && { export VUES_002=""; export ESSAI="${ESSAI-cameras/apres-2}"; }  # (app-004 seul, second passage)
debut=$(date +%s)
VUES_001="" VUES_002="${VUES_002-photo-09 photo-10}" VUES_004="${VUES_004-photo-05 photo-06 photo-07 photo-02}" \
  bash pc/verification/vues_lumiere.sh "${ESSAI-cameras/apres}" || { echo "PLANTÉ : vues des caméras"; exit 1; }
echo "vues prêtes en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
echo "code=0"
