#!/usr/bin/env bash
# LA FORME DES PLIS DES RIDEAUX (29/11/2026) : les vues qui montrent des rideaux, sur app-001 et app-004, à comparer aux mêmes
# vues de la veille (..\atelya\b2\lumiere-film\formes-entieres\apres) par pc/verification/mesurer_rideaux_film.py.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_plis_rideaux.sh ..\atelya\b2\lumiere-film\plis-rideaux\<cas>.log -BesoinGo 11 -Relances 0 <cas>
#
# <cas> :
#   ombres            : DIAGNOSTIC, rien de reconstruit : les rideaux de la veille, filmés avec les « ombres de contact » du film
#                       allumées (ce que la lumière du film cache des plis, à forme égale) ;
#   apres [suffixe]   : les maquettes refaites avec la collection de rideaux du jour (moteur/modeles/rideaux), rentrées dans
#                       Unreal sous un nom NOUVEAU (parquet001<suffixe>, parquet004<suffixe>), puis filmées ;
#   apres-ombres [suffixe] : les mêmes niveaux (déjà rentrés), avec les ombres de contact ;
#   juge              : les 14 vues du juge de la lumière, sans puis avec les ombres de contact (non-recul du reste de l'image).
# Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=../atelya/.venv/Scripts/python.exe
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos
V001="photo-08 photo-10 photo-04 photo-01"
V004="photo-12 photo-09 photo-10 photo-07 photo-13"
CAS="${1-ombres}"; SUF="${2-p}"
case "$CAS" in
  ombres)
    VUES_002="" VUES_001="$V001" VUES_004="$V004" bash pc/verification/vues_lumiere.sh plis-rideaux/ombres --reglage ombres_contact=true \
      || { echo "PLANTÉ : vues avec les ombres de contact"; exit 1; } ;;
  apres)
    for cas in app-004 app-001; do
      debut=$(date +%s)
      if [ "$cas" = app-004 ]; then
        LOG="$L/cotes-ouverts-3/app-004/logement-meuble.json"; D3="$B/app-004-plis-$SUF-3d"; NOM="parquet004$SUF"; VUES="$V004"
        export FICHE_PHOTOS="$L/cotes-ouverts-3/app-004/cameras-photos-affinees.json"
      else
        LOG="$L/sol-des-photos/app-001/logement-meuble.json"; D3="$B/app-001-plis-$SUF-3d"; NOM="parquet001$SUF"; VUES="$V001"
        unset FICHE_PHOTOS
      fi
      if [ ! -f "$D3/maquette.blend" ]; then
        $PY -m moteur.construire "$LOG" "$D3" --sans-images || { echo "PLANTÉ : maquette de $cas"; exit 1; }
      fi
      bash pc/verification/vues_rideaux.sh "plis-rideaux/apres-$SUF" "$cas" "$D3" "$NOM" "$LOG" "$VUES" || { echo "PLANTÉ : $cas"; exit 1; }
      echo "$cas prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
    done ;;
  apres-ombres)
    for cas in app-004 app-001; do
      if [ "$cas" = app-004 ]; then
        LOG="$L/cotes-ouverts-3/app-004/logement-meuble.json"; D3="$B/app-004-plis-$SUF-3d"; NOM="parquet004$SUF"; VUES="$V004"
        export FICHE_PHOTOS="$L/cotes-ouverts-3/app-004/cameras-photos-affinees.json"
      else
        LOG="$L/sol-des-photos/app-001/logement-meuble.json"; D3="$B/app-001-plis-$SUF-3d"; NOM="parquet001$SUF"; VUES="$V001"
        unset FICHE_PHOTOS
      fi
      SANS_IMPORT=1 bash pc/verification/vues_rideaux.sh "plis-rideaux/apres-$SUF-ombres" "$cas" "$D3" "$NOM" "$LOG" "$VUES" --reglage ombres_contact=true \
        || { echo "PLANTÉ : $cas"; exit 1; }
    done ;;
  juge)
    # les 14 vues du juge de la lumière (trois logements), sans puis avec les ombres de contact : ce que ce réglage change
    # au reste de l'image (murs, sols, vue par les fenêtres), avant de le proposer par défaut
    bash pc/verification/vues_lumiere.sh plis-rideaux/juge-sans || { echo "PLANTÉ : juge sans les ombres de contact"; exit 1; }
    bash pc/verification/vues_lumiere.sh plis-rideaux/juge-ombres --reglage ombres_contact=true || { echo "PLANTÉ : juge avec les ombres de contact"; exit 1; } ;;
  *) echo "PLANTÉ : cas inconnu : $CAS"; exit 1 ;;
esac
echo "code=0"
