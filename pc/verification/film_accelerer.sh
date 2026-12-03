#!/usr/bin/env bash
# ACCÉLÉRER LE FILM (28/11/2026) : le juge « mêmes images ». La MÊME vue du MÊME niveau déjà rentré dans Unreal (app-004,
# maquette v15, niveau parquet004q, déjà tournée le 26/11 : ..\atelya\b2\lumiere-film\sol-au-calage\apres\app-004), tournée
#   ancienne  : à l'ancienne manière (Unreal relancé pour chaque préparation et chaque rendu) → l'étalon (contre l'image du
#               26/11 : deux tournages faits de la même manière donnent-ils la même image ?) et la référence ;
#   nouvelle  : dans UNE SEULE séance d'Unreal (outils/unreal/seance_unreal.py, ATELYA_SEANCE=1) ;
#   diag      : la même vue aux réglages exacts de la référence, en variantes (pc/verification/diag_seance.py) ;
#   complet   : le tournage complet d'app-004 à jour en une séance (import + toutes ses photos), chronométré.
# Depuis le 29/11/2026 la séance est PAR DÉFAUT (accord de NT) ; contrôles de la mise par défaut, sur le niveau parquet004u :
#   defaut-ancienne                : des vues des TROIS logements à l'ancienne (contre vues_lumiere.sh accelerer/defaut) ;
#   mouvement | mouvement-ancienne : un plan de 6 s où la caméra bouge ;
#   balade | balade-ancienne       : le film entier d'app-004 (le vol dans tout le logement).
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
  ancienne) export ATELYA_SEANCE=0 ;;
  nouvelle) export ATELYA_SEANCE=1 ;;  # (les rendus aussi dans la séance : en réserve depuis le 29/11/2026)
  diag)  # le diagnostic : la même vue aux réglages exacts de la référence, en variantes (pc/verification/diag_seance.py)
    shift
    ../atelya/.venv/Scripts/python.exe pc/verification/diag_seance.py ../atelya/b2/lumiere-film/accelerer/diag "$@"       || { echo "PLANTÉ : diagnostic de la séance"; exit 1; }
    echo "code=0"; exit 0 ;;
  complet-ancienne)  # le juge COMPLET, import compris : la même maquette v18 rentrée et tournée À L'ANCIENNE sous un autre nom
    export ATELYA_SEANCE=0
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
  diag-002)  # la vue du séjour d'app-002 (photo 05) seule dans sa séance, géométrie fine coupée (le défaut) puis laissée :
    # d'où vient son écart à l'ancienne manière (première mesure +1,29 cran en séance, +1,41 à l'ancienne) ?
    export ATELYA_SEANCE=1
    VUES_001="" VUES_004="" VUES_002="${VUES_002-photo-05}" bash pc/verification/vues_lumiere.sh accelerer/diag-002-seule || exit 1
    ATELYA_SEANCE_NANITE=1 VUES_001="" VUES_004="" VUES_002="${VUES_002-photo-05}" bash pc/verification/vues_lumiere.sh accelerer/diag-002-fine || exit 1
    echo "code=0"; exit 0 ;;
  etalon-002)  # l'étalon sur app-002 : trois vues À L'ANCIENNE une seconde fois (l'ancienne manière se répète-t-elle ?)
    export ATELYA_SEANCE=0
    VUES_001="" VUES_004="" VUES_002="photo-05 photo-01 photo-07" bash pc/verification/vues_lumiere.sh accelerer/etalon-002 || exit 1
    echo "code=0"; exit 0 ;;
  defaut-scripts)  # LE DÉFAUT (29/11/2026) : Unreal ouvert pour les préparations, rendus lancés à part comme avant — les
    # mêmes sept vues des trois logements que le tournage à l'ancienne (defaut-ancienne + etalon-002), à comparer point par point
    unset ATELYA_SEANCE
    debut=$(date +%s)
    VUES_001="photo-01 photo-08" VUES_002="photo-01 photo-05 photo-07 photo-14" VUES_004="photo-09"       bash pc/verification/vues_lumiere.sh accelerer/defaut-scripts || { echo "PLANTÉ : vues par défaut"; exit 1; }
    echo "vues par défaut prêtes en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  controles|suite)  # les contrôles de la mise par défaut, l'un après l'autre (un seul Unreal à la fois) ; suite : seulement les deux derniers
    liste="defaut-ancienne mouvement-ancienne mouvement balade-ancienne balade"; [ "$CAS" = suite ] && liste="mouvement balade"
    for c in $liste; do
      echo "===== $c ($(date +%H:%M))"
      bash "$0" "$c" || { echo "PLANTÉ : contrôle « $c »"; exit 1; }
    done
    echo "code=0"; exit 0 ;;
  mouvement|mouvement-ancienne)  # UN PLAN EN MOUVEMENT de 6 s (la caméra avance et tourne de 60° depuis la place de la photo 12
    # d'app-004), en séance (le défaut) et à l'ancienne : la séance rend-elle aussi les mêmes images quand la caméra bouge ?
    [ "$CAS" = mouvement-ancienne ] && export ATELYA_SEANCE=0 || unset ATELYA_SEANCE
    ICI=../atelya/lectures-photos/cotes-ouverts-3/app-004
    debut=$(date +%s)
    ../atelya/.venv/Scripts/python.exe pc/verification/panoramique_lumiere.py "$B/app-004-v18/paquet" parquet004u       "$ICI/cameras-photos-affinees.json" "${PHOTO-photo-12}" "../atelya/b2/lumiere-film/accelerer/$CAS/app-004-${PHOTO-photo-12}"       --logement "$ICI/logement-meuble.json" || { echo "PLANTÉ : plan en mouvement « $CAS »"; exit 1; }
    echo "plan en mouvement « $CAS » prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  balade|balade-ancienne)  # LE FILM ENTIER d'app-004 (le vol dans tout le logement, jour voilé, vraie vue), en séance (le
    # défaut) et à l'ancienne, sur le même niveau parquet004u : mêmes images, et le temps.
    [ "$CAS" = balade-ancienne ] && export ATELYA_SEANCE=0 || unset ATELYA_SEANCE
    ICI=../atelya/lectures-photos/cotes-ouverts-3/app-004
    debut=$(date +%s)
    ../atelya/.venv/Scripts/python.exe outils/unreal/balade_unreal.py D:/Atelya-Unreal/Paquets/parquet004u parquet004u       "$ICI/logement-meuble.json" --eclairage jour_voile --photos "$ICI/cameras-photos-affinees.json" "--suffixe=-$CAS"       || { echo "PLANTÉ : film entier « $CAS »"; exit 1; }
    echo "film entier « $CAS » prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  defaut-ancienne)  # quelques vues d'app-001 et d'app-002 À L'ANCIENNE sur leurs niveaux en service, à comparer aux mêmes
    # vues du tournage par défaut (vues_lumiere.sh accelerer/defaut) : la séance jugée sur les TROIS logements
    export ATELYA_SEANCE=0
    debut=$(date +%s)
    VUES_001="${VUES_001-photo-01 photo-08}" VUES_002="${VUES_002-photo-05 photo-14}" VUES_004="${VUES_004-photo-09}"       bash pc/verification/vues_lumiere.sh accelerer/defaut-ancienne || { echo "PLANTÉ : vues à l'ancienne des trois logements"; exit 1; }
    echo "vues à l'ancienne prêtes en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    echo "code=0"; exit 0 ;;
  *) echo "PLANTÉ : cas inconnu : $CAS (ancienne | nouvelle | diag | complet | complet-ancienne | mouvement[-ancienne] | balade[-ancienne] | defaut-ancienne)"; exit 1 ;;
esac
debut=$(date +%s)
# shellcheck disable=SC2086
SANS_IMPORT=1 FICHE_PHOTOS="$L/cameras-photos-affinees.json" bash pc/verification/vues_rideaux.sh "accelerer/$CAS" app-004 \
  "$B/app-004-v15-3d" parquet004q "$L/logement-meuble.json" "$PHOTOS" \
  || { echo "PLANTÉ : vues « $CAS »"; exit 1; }
echo "vues « $CAS » prêtes en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
echo "code=0"
