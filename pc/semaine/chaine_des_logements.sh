#!/usr/bin/env bash
# SEMAINE EN AUTONOMIE (30/11/2026) : refaire les logements de travail par LA CHAÎNE D'ATELYA, comme à l'état des lieux du 29/11
# (pc/verification/etat_des_lieux.sh), dans un dossier de la semaine. La lecture des photos est PAR DÉFAUT dans la chaîne.
#
#     bash pc/semaine/chaine_des_logements.sh <nom de l'essai> <jusqu'à quelle étape : meubles | maquette | film> [logements…]
#     ex. bash pc/semaine/chaine_des_logements.sh point1 meubles            (léger : pas d'Unreal, ~10 min par logement)
#     tournage (jusqu'au film) : par pc\verification\lancer_detache.ps1, éditeur Unreal fermé, rien de lourd à côté.
#
# Sorties : ..\atelya\b2\semaine\<essai>\<logement>\ ; journal de chaque chaîne : <logement>-chaine.log.
# Un logement dont la chaîne attend des LECTURES (code 4) est signalé et les autres continuent ; tout autre code arrête tout.
# Les logements nouveaux (app-005, app-006) s'ajoutent à la liste CAS ci-dessous quand leur plan est lu.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=../atelya/.venv/Scripts/python.exe
if [ $# -lt 2 ]; then echo "PLANTÉ : il faut le nom de l essai puis l étape (meubles, maquette ou film)"; exit 2; fi
ESSAI="$1"
JUSQUA="$2"
shift 2
CAS="${*:-app-001 app-002 app-004 app-005}"
S=../atelya/b2/semaine/$ESSAI
D=../atelya/b2/etat-des-lieux/depots
mkdir -p "$S"
attendent=""
for cas in $CAS; do
  case "$cas" in
    app-001) lecture=../atelya/lectures-claude/app-001; photos=$D/app-001 ;;
    app-002) lecture=../atelya/b2/app-002/ecran-enchaine; photos=$D/app-002 ;;
    app-004) lecture=../atelya/lectures-claude/v2/app-004; photos=../atelya/photos-clients/app-004/photos ;;
    app-005) lecture=../atelya/lectures-claude/app-005; photos=../atelya/photos-clients/app-005/photos ;;
    app-006) lecture=../atelya/lectures-claude/app-006; photos=../atelya/photos-clients/app-006/photos ;;  # le rez-de-chaussée seul
    *) echo "PLANTÉ : logement inconnu : $cas"; exit 1 ;;
  esac
  debut=$(date +%s)
  echo "=== $cas : la chaîne d'Atelya jusqu'à « $JUSQUA » ($(date +%H:%M))"
  # (15/12/2026, chantier 94, essai n87 gardé) quand l'écran de vérification a rendu les appareils d'un logement
  # (..\atelya\appareils-verifies\<logement>), la maquette est construite depuis eux (ceux d'où le juge regarde)
  verifies=""
  [ -f "../atelya/appareils-verifies/$cas/pieces-des-photos.json" ] && verifies="../atelya/appareils-verifies/$cas"
  $PY outils/atelya/de_l_ecran_au_film.py "$lecture" "$photos" --sans-verification --sortie "$S/$cas" --jusqu-a "$JUSQUA" \
      ${DEPUIS:+--depuis "$DEPUIS"} ${verifies:+--verifies "$verifies"} > "$S/$cas-chaine.log" 2>&1  # DEPUIS=<étape> : reprise (pc/semaine/nuit_depuis.sh)
  code=$?
  grep -E "^=== .* fait en|CHAÎNE TERMINÉE|photos sûres|contrôle :|LECTURES ATTENDUES|à lire|PLANTÉ" "$S/$cas-chaine.log"
  if [ $code -eq 4 ]; then attendent="$attendent $cas"; echo "$cas : des lectures attendent (rien n'est planté)"; continue; fi
  if [ $code -ne 0 ]; then tail -5 "$S/$cas-chaine.log"; echo "PLANTÉ : chaîne de $cas (code $code) : voir $S/$cas-chaine.log"; exit 1; fi
  echo "chaîne de $cas faite en $(( $(date +%s) - debut )) s"
done
[ -n "$attendent" ] && echo "LECTURES ATTENDUES pour :$attendent"
echo "fini ($(date +%H:%M))"
echo "code=0"
