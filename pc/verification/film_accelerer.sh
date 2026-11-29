#!/usr/bin/env bash
# ACCÉLÉRER LE FILM (28/11/2026) : le juge « mêmes images ». La MÊME vue du MÊME niveau déjà rentré dans Unreal (app-004,
# maquette v15, niveau parquet004q, déjà tournée le 26/11 : ..\atelya\b2\lumiere-film\sol-au-calage\apres\app-004), tournée
#   ancienne  : à l'ancienne manière (Unreal relancé pour chaque préparation et chaque rendu) → l'étalon (contre l'image du
#               26/11 : deux tournages faits de la même manière donnent-ils la même image ?) et la référence ;
#   nouvelle  : dans UNE SEULE séance d'Unreal (outils/unreal/seance_unreal.py, ATELYA_SEANCE=1) ;
#   diag      : la même vue aux réglages exacts de la référence, en variantes (pc/verification/diag_seance.py) ;
#   complet   : le tournage complet d'app-004 à jour en une séance (import + toutes ses photos), chronométré.
# puis comparées point par point (pc/verification/comparer_vues_point_par_point.py).
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_accelerer.sh ..\atelya\b2\lumiere-film\accelerer\ancienne.log ancienne
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_accelerer.sh ..\atelya\b2\lumiere-film\accelerer\nouvelle.log nouvelle
#
# PHOTOS="photo-09 photo-13" pour d'autres vues. Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos/sol-au-calage/app-004
PHOTOS="${PHOTOS-photo-09}"
CAS="${1-ancienne}"
case "$CAS" in
  ancienne) unset ATELYA_SEANCE ;;
  nouvelle) export ATELYA_SEANCE=1 ;;
  diag)  # le diagnostic : la même vue aux réglages exacts de la référence, en variantes (pc/verification/diag_seance.py)
    shift
    ../atelya/.venv/Scripts/python.exe pc/verification/diag_seance.py ../atelya/b2/lumiere-film/accelerer/diag "$@"       || { echo "PLANTÉ : diagnostic de la séance"; exit 1; }
    echo "code=0"; exit 0 ;;
  complet-ancienne)  # le juge COMPLET, import compris : la même maquette v18 rentrée et tournée À L'ANCIENNE sous un autre nom
    unset ATELYA_SEANCE
    ICI=../atelya/lectures-photos/cotes-ouverts-3/app-004
    debut=$(date +%s)
    FICHE_PHOTOS="$ICI/cameras-photos-affinees.json" bash pc/verification/vues_rideaux.sh "accelerer/complet-ancienne" app-004       "$B/app-004-v18-3d" "${NIVEAU-parquet004v}" "$ICI/logement-meuble.json" "${PHOTOS_COMPLET-photo-05 photo-07 photo-09}"       || { echo "PLANTÉ : tournage complet à l'ancienne"; exit 1; }
    echo "tournage à l'ancienne prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  complet)  # LE TOURNAGE COMPLET EN UNE SÉANCE : le logement d'app-004 À JOUR (maquette v18 du 28/11/2026 : pièces ouvertes,
    # cuisine réparée, une seule suspension au séjour) rentre dans Unreal sous un nom nouveau, puis TOUTES ses photos sont
    # tournées (import, préparations, essais, film : une seule ouverture d'Unreal). NIVEAU=… pour un autre nom.
    export ATELYA_SEANCE=1
    ICI=../atelya/lectures-photos/cotes-ouverts-3/app-004
    debut=$(date +%s)
    # shellcheck disable=SC2086
    FICHE_PHOTOS="$ICI/cameras-photos-affinees.json" bash pc/verification/vues_rideaux.sh "accelerer/complet" app-004       "$B/app-004-v18-3d" "${NIVEAU-parquet004u}" "$ICI/logement-meuble.json" "${PHOTOS_COMPLET-}"       || { echo "PLANTÉ : tournage complet en séance"; exit 1; }
    echo "tournage complet prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  *) echo "PLANTÉ : cas inconnu : $CAS (ancienne | nouvelle | diag | complet)"; exit 1 ;;
esac
debut=$(date +%s)
# shellcheck disable=SC2086
SANS_IMPORT=1 FICHE_PHOTOS="$L/cameras-photos-affinees.json" bash pc/verification/vues_rideaux.sh "accelerer/$CAS" app-004 \
  "$B/app-004-v15-3d" parquet004q "$L/logement-meuble.json" "$PHOTOS" \
  || { echo "PLANTÉ : vues « $CAS »"; exit 1; }
echo "vues « $CAS » prêtes en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
echo "code=0"
