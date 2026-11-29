#!/usr/bin/env bash
# CONTRÔLE (29/11/2026) : les ombres de contact sont PAR DÉFAUT dans le film (preparer_cinematique.OMBRES_CONTACT). Une vue par
# logement à rideaux, tournée SANS aucun réglage d'essai : elle doit être la même image (au grain près) que la vue tournée la
# veille avec « --reglage ombres_contact=true » (..\atelya\b2\lumiere-film\plis-rideaux\apres-pa-ombres), à comparer par
# pc/verification/comparer_vues_point_par_point.py.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_ombres_defaut.sh ..\atelya\b2\lumiere-film\plis-rideaux\ombres-defaut.log -BesoinGo 11 -Relances 0
#
# Éditeur Unreal FERMÉ ; rien de lourd à côté. Rien n'est reconstruit ni rentré de nouveau dans Unreal.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos
export FICHE_PHOTOS="$L/cotes-ouverts-3/app-004/cameras-photos-affinees.json"
SANS_IMPORT=1 bash pc/verification/vues_rideaux.sh "plis-rideaux/ombres-defaut" app-004 "$B/app-004-plis-pa-3d" parquet004pa \
  "$L/cotes-ouverts-3/app-004/logement-meuble.json" "photo-09" || { echo "PLANTÉ : app-004"; exit 1; }
unset FICHE_PHOTOS
SANS_IMPORT=1 bash pc/verification/vues_rideaux.sh "plis-rideaux/ombres-defaut" app-001 "$B/app-001-plis-pa-3d" parquet001pa \
  "$L/sol-des-photos/app-001/logement-meuble.json" "photo-08" || { echo "PLANTÉ : app-001"; exit 1; }
echo "code=0"
