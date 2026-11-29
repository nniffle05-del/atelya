#!/usr/bin/env bash
# LA FORME DES PLIS DES RIDEAUX (29/11/2026), jugée QUAND LA CAMÉRA BOUGE : deux plans de 6 s tournés depuis la place d'une
# photo (la caméra avance de 40 cm et tourne de 60°), montés hier | aujourd'hui.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/mouvement_plis_rideaux.sh ..\atelya\b2\lumiere-film\plis-rideaux\mouvement.log -BesoinGo 11 -Relances 0
#
# « Hier » : les niveaux d'avant (parquet001n, parquet004w : ancienne collection de rideaux, sans les ombres de contact).
# « Aujourd'hui » : parquet001pa et parquet004pa (nouvelle collection ; film_plis_rideaux.sh apres pa, à lancer avant), AVEC les
# ombres de contact (--reglage ombres_contact=true) : c'est aussi le contrôle que ces ombres ne scintillent pas en mouvement,
# avant de les proposer par défaut. Sorties : ..\atelya\b2\lumiere-film\plis-rideaux\mouvement\*-avant-apres.mp4.
# Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
PY=../atelya/.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
B=../atelya/b2/film-contre-photos
L=../atelya/lectures-photos
S=../atelya/b2/lumiere-film/plis-rideaux/mouvement
F4=$L/cotes-ouverts-3/app-004/cameras-photos-affinees.json
L4=$L/cotes-ouverts-3/app-004/logement-meuble.json
F1=verites/app-001/cameras-photos.json
L1=$L/sol-des-photos/app-001/logement-meuble.json
mkdir -p "$S"

plan() {  # <paquet> <nom Unreal> <fiche> <photo> <logement> <dossier de sortie> [options du film]
  local paquet="$1" nom="$2" fiche="$3" photo="$4" logement="$5" sortie="$6"; shift 6
  [ -f "$sortie/image-0100.png" ] && { echo "déjà tourné : $sortie"; return 0; }
  $PY pc/verification/panoramique_lumiere.py "$paquet" "$nom" "$fiche" "$photo" "$sortie" --logement "$logement" "$@" \
    || { echo "PLANTÉ : plan $nom $photo"; exit 1; }
}

monter() {  # <sortie.mp4> <dossier hier> <dossier aujourd'hui>
  $PY pc/verification/film_cote_a_cote.py "$1" "hier=$2" "aujourd'hui (nouveaux plis, ombres dans les creux)=$3" \
    || { echo "PLANTÉ : montage $1"; exit 1; }
}

plan $B/app-004-v18/paquet parquet004w $F4 photo-09 $L4 "$S/app-004-photo-09-hier"
plan $B/app-004-plis-pa/paquet parquet004pa $F4 photo-09 $L4 "$S/app-004-photo-09" --reglage ombres_contact=true
monter "$S/app-004-photo-09-avant-apres.mp4" "$S/app-004-photo-09-hier" "$S/app-004-photo-09"
plan $B/app-001-v12/paquet parquet001n $F1 photo-08 $L1 "$S/app-001-photo-08-hier"
plan $B/app-001-plis-pa/paquet parquet001pa $F1 photo-08 $L1 "$S/app-001-photo-08" --reglage ombres_contact=true
monter "$S/app-001-photo-08-avant-apres.mp4" "$S/app-001-photo-08-hier" "$S/app-001-photo-08"
echo "FAIT : $S"
echo "code=0"
