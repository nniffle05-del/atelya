#!/usr/bin/env bash
# POINT 2 (18/11/2026) : les mêmes vues « photo | film » des trois logements, tournées avec un essai de lumière ou de réglage,
# sur les maquettes DÉJÀ importées dans Unreal (rien n'est reconstruit ni réimporté), puis jugées (outils/unreal/juger_lumiere.py).
#
#     bash pc/verification/vues_lumiere.sh <nom de l'essai> [options du film…]
#     ex. bash pc/verification/vues_lumiere.sh ancien-ciel --reglage ciel_couvert=uni
#         VUES_001="photo-04" VUES_002="photo-01" VUES_004="photo-08" bash pc/verification/vues_lumiere.sh exact --moteur path_tracer
#
# Les vues sont tournées avec le DÉCOR du film entier (vraie vue par les fenêtres, balcons, vitre claire, ciel) ;
# SANS_DECOR=1 : comme avant le 18/11/2026 (pour comparer aux anciens essais).
# Sorties : ..\atelya\b2\lumiere-film\<essai>\app-00x\ (vues) et ..\atelya\b2\lumiere-film\<essai>\juge\ (chiffres, planches).
# Éditeur Unreal FERMÉ. S'arrête au premier plantage.
# Par défaut depuis le 29/11/2026 : Unreal reste ouvert (sans carte graphique) pour toutes les préparations d'un logement,
# les rendus sont lancés à part comme avant (outils/unreal/seance_unreal.py) : les MÊMES images qu'à l'ancienne manière,
# ~2 minutes par vue. ATELYA_SEANCE=1 : les rendus aussi dans l'Unreal resté ouvert (~1 minute par vue, mais ombres un peu
# plus plates sur certaines vues : en réserve). ATELYA_SEANCE=0 : l'ancienne manière.
set -u
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
ESSAI="$1"; shift
SORTIE=../atelya/b2/lumiere-film/$ESSAI
B=../atelya/b2/film-contre-photos
J3=../atelya/lectures-photos/parquet-sur-mesure/juges-3/images
C3=../atelya/lectures-photos/parquet-sur-mesure/chaine-3
VUES_001="${VUES_001-photo-01 photo-04 photo-07 photo-08 photo-10}"
VUES_002="${VUES_002-photo-01 photo-05 photo-07 photo-09 photo-14}"  # photo-09 (cuisine) remise le 29/11/2026 : le photographe était vraiment contre le plan de travail, la vue n'est pas bouchée
VUES_004="${VUES_004-photo-02 photo-08 photo-09 photo-10}"

filmer() {  # <logement> <dossier 3d> <nom Unreal> <fiche des caméras> <paquet> <photos> [options]
  local cas="$1" d3="$2" nom="$3" fiche="$4" paquet="$5" photos="$6"; shift 6
  [ -z "$photos" ] && return 0
  local log="$C3/$cas/c/logement-meuble.json"
  # app-001 : logement refait le 19/11/2026 avec les voilages des deux chambres (lecture des photos corrigée)
  # (puis refait le 20/11/2026, étape F1 : fenêtre du coin repas élargie d'après les photos, maquette app-001-v6-3d / parquet001g)
  # (puis le 23/11/2026, rideaux étape b : chaque pan à la largeur vue sur les photos, tiré ou ouvert, rideau repoussé devant
  # son voilage : maquettes app-001-v8-3d / parquet001i et app-004-v8-3d / parquet004j, logements « rideaux-largeur » ;
  # 23/11/2026, étape c : la tringle vue sur les photos, maquettes app-001-v10-3d / parquet001k et app-004-v10-3d /
  # parquet004l, logements « tringle »)
  # (puis le 23/11/2026 : le bas et le haut des fenêtres mesurés sur les photos, maquettes app-001-v11-3d / parquet001l et
  # app-004-v11-3d / parquet004m, logements « hauteur-baies »)
  # (puis le 25/11/2026 : « le sol pris pour un lit », le vrai sol et le vrai plafond du relief des photos pour les mesures ;
  # les trois maquettes refaites : app-001-v12-3d / parquet001m, app-002-v4-3d / parquet002e, app-004-v14-3d / parquet004p,
  # logements « sol-des-photos »)
  [ "$cas" = app-001 ] && log=../atelya/lectures-photos/sol-des-photos/app-001/logement-meuble.json
  # app-004 : refait de même le 19/11/2026 (rideaux de la collection calculée, couleur vue sur la photo ; puis un seul pan par
  # fenêtre, du côté vu sur les photos : maquettes app-001-v5-3d / parquet001f et app-004-v4-3d / parquet004e)
  # (puis le 20/11/2026, F2 pièce 3 : fenêtres construites d'après leur dessin lu sur les photos — partie pleine, vantaux, petits
  # bois, garde-corps : maquettes app-004-v5-3d / parquet004f et app-002-v3-3d / parquet002d, logements « dessin-fenetres »)
  # (puis le 21/11/2026 : ferronnerie des garde-corps recopiée des photos, maquette app-004-v7-3d / parquet004h, logement
  # « ferronnerie »)
  # (puis le 24/11/2026 : la place des appareils des photos, appareils affinés dans l'image ; app-004 refait avec ses
  # nouveaux appareils : maquette app-004-v13-3d / parquet004o, logement et fiche « place-appareils »)
  # (puis le 29/11/2026, « accélérer le film » : app-004 À JOUR — pièces ouvertes, cuisine réparée, une seule suspension au
  # séjour — rentré dans Unreal par la séance : maquette app-004-v18-3d / parquet004u, logement et fiche « cotes-ouverts-3 »)
  [ "$cas" = app-004 ] && log=../atelya/lectures-photos/cotes-ouverts-3/app-004/logement-meuble.json
  [ "$cas" = app-002 ] && log=../atelya/lectures-photos/sol-des-photos/app-002/logement-meuble.json
  local decor="--logement $log"
  [ -n "${SANS_DECOR-}" ] && decor=""
  # shellcheck disable=SC2086
  $PY outils/unreal/vues_photos_unreal.py "$d3" "$nom" "$fiche" "$SORTIE/$cas" --photos $photos --paquet "$paquet" --sans-import $decor "$@" \
    || { echo "PLANTÉ : vues de $cas (essai $ESSAI)"; exit 1; }
}

# (29/11/2026 au soir : les mêmes maquettes rentrées de nouveau avec leurs objets en FORME ENTIÈRE — parquet001n, parquet002f,
# parquet004w ; avant : parquet001m, parquet002e, parquet004u, objets simplifiés par Unreal)
# (29/11/2026, la forme des plis des rideaux : app-001 et app-004 refaits avec la nouvelle collection de rideaux — mêmes
# logements, seuls les rideaux changent : app-001-plis-pa-3d / parquet001pa, app-004-plis-pa-3d / parquet004pa ; avant :
# app-001-v12-3d / parquet001n, app-004-v18-3d / parquet004w)
filmer app-001 $B/app-001-plis-pa-3d parquet001pa verites/app-001/cameras-photos.json $B/app-001-plis-pa/paquet "$VUES_001" "$@"
filmer app-002 $B/app-002-v4-3d parquet002f verites/app-002/cameras-photos.json $B/app-002-v4/paquet "$VUES_002" "$@"
filmer app-004 $B/app-004-plis-pa-3d parquet004pa ../atelya/lectures-photos/cotes-ouverts-3/app-004/cameras-photos-affinees.json $B/app-004-plis-pa/paquet "$VUES_004" "$@"

VUES=""
for cas in app-001 app-002 app-004; do
  ls "$SORTIE/$cas"/vue-*.png >/dev/null 2>&1 && VUES="$VUES $cas=$SORTIE/$cas"
done
# shellcheck disable=SC2086
$PY outils/unreal/juger_lumiere.py "$SORTIE/juge" $VUES --titre "ESSAI $ESSAI : $*" || { echo "PLANTÉ : juge de la lumière (essai $ESSAI)"; exit 1; }
