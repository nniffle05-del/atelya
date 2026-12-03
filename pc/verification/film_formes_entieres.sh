#!/usr/bin/env bash
# LES OBJETS GARDENT LEUR FORME ENTIÈRE DANS LE FILM (29/11/2026) : les trois logements rentrés de nouveau dans Unreal, formes
# entières (moteur/unreal/importer_maquette.formes_entieres), sous un nom NOUVEAU, puis filmés depuis les mêmes photos que le
# tournage de référence (..\atelya\b2\lumiere-film\accelerer\defaut : mêmes maquettes, formes simplifiées), plus les vues qui
# montrent le mieux les rideaux, la literie et la ferronnerie d'app-004.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/film_formes_entieres.sh ..\atelya\b2\lumiere-film\formes-entieres\tournage.log -BesoinGo 11 -Relances 0 [app-004 app-001 app-002]
#
# Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos
CAS="${*:-app-004 app-001 app-002}"
# « memoire » : le contrôle de la mémoire après la réouverture de la séance : app-001 rentré de nouveau (formes entières), une vue
[ "$CAS" = memoire ] && { CAS=app-001; export NIVEAU_001=parquet001o PHOTOS_001="photo-08" SORTIE_001=memoire; }
for cas in $CAS; do
  debut=$(date +%s)
  case "$cas" in
    app-004) FICHE_PHOTOS="$L/cotes-ouverts-3/app-004/cameras-photos-affinees.json" bash pc/verification/vues_rideaux.sh formes-entieres/apres app-004 \
               "$B/app-004-v18-3d" "${NIVEAU_004-parquet004w}" "$L/cotes-ouverts-3/app-004/logement-meuble.json" "photo-12 photo-09 photo-10 photo-07 photo-13 photo-02 photo-08" ;;
    app-001) bash pc/verification/vues_rideaux.sh "formes-entieres/${SORTIE_001-apres}" app-001 "$B/app-001-v12-3d" "${NIVEAU_001-parquet001n}" \
               "$L/sol-des-photos/app-001/logement-meuble.json" "${PHOTOS_001-photo-08 photo-10 photo-04 photo-01 photo-07}" ;;
    app-002) bash pc/verification/vues_rideaux.sh formes-entieres/apres app-002 "$B/app-002-v4-3d" "${NIVEAU_002-parquet002f}" \
               "$L/sol-des-photos/app-002/logement-meuble.json" "photo-05 photo-14 photo-01 photo-07" ;;
    *) echo "PLANTÉ : logement inconnu : $cas"; exit 1 ;;
  esac || { echo "PLANTÉ : $cas"; exit 1; }
  echo "$cas prêt en $(( $(date +%s) - debut )) s ($(date +%H:%M))"
done
echo "code=0"
