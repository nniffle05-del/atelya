#!/usr/bin/env bash
# SEMAINE EN AUTONOMIE (30/11/2026) : LE TOURNAGE DU JOUR. Pour chaque logement de travail : la chaîne d'Atelya jusqu'à l'import
# dans Unreal (PAS le film entier : le vol de la caméra est hors de la semaine, et il coûte 15 à 28 minutes par logement), puis
# une image du FILM depuis la place de CHAQUE photo placée. C'est l'état des lieux du 29/11, refait à l'identique chaque jour.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/semaine/tournage.sh ..\atelya\b2\semaine\<essai>\tournage.log -BesoinGo 11 -Relances 1 <essai> <suffixe du nom Unreal, ou le mot aucun> [logements…]
#     ex. … tournage.sh jour1 j1                 → logements app-001 app-002 app-004 app-005, niveaux Unreal app001j1, app002j1…
#
# Le SUFFIXE donne un nom NOUVEAU à chaque logement dans Unreal (l'import d'avant est gardé pour comparer). Reprise : une chaîne
# finie (chaine-faite.txt) n'est pas refaite, une vue déjà prise n'est pas retournée. Éditeur Unreal FERMÉ, rien de lourd à côté.
# Un logement dont la chaîne attend des LECTURES est sauté (signalé), les autres continuent ; tout autre plantage arrête tout.
# Sorties : ..\atelya\b2\semaine\<essai>\<logement>\ (chaîne), …\vues\vue-photo-NN.png, journal <logement>-chaine.log.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=../atelya/.venv/Scripts/python.exe
if [ $# -lt 1 ]; then echo "PLANTÉ : il faut le nom de l essai"; exit 2; fi
ESSAI="$1"
SUFFIXE="${2:-aucun}"
[ "$SUFFIXE" = "aucun" ] && SUFFIXE=""   # « aucun » = pas de suffixe (un paramètre vide, ou un tiret seul, se perd en passant par PowerShell)
shift; [ $# -gt 0 ] && shift
CAS="${*:-app-001 app-002 app-004 app-005}"
S=../atelya/b2/semaine/$ESSAI
D=../atelya/b2/etat-des-lieux/depots
mkdir -p "$S"
sautes=""
for cas in $CAS; do
  case "$cas" in
    app-001) lecture=../atelya/lectures-claude/app-001; photos=$D/app-001 ;;
    app-002) lecture=../atelya/b2/app-002/ecran-enchaine; photos=$D/app-002 ;;
    app-004) lecture=../atelya/lectures-claude/v2/app-004; photos=../atelya/photos-clients/app-004/photos ;;
    app-005) lecture=../atelya/lectures-claude/app-005; photos=../atelya/photos-clients/app-005/photos ;;
    app-006) lecture=../atelya/lectures-claude/app-006; photos=../atelya/photos-clients/app-006/photos ;;  # le rez-de-chaussée seul
    *) echo "PLANTÉ : logement inconnu : $cas"; exit 1 ;;
  esac
  nom="${cas//-/}$SUFFIXE"
  sortie="$S/$cas"
  if [ ! -f "$sortie/chaine-faite.txt" ]; then
    debut=$(date +%s)
    echo "=== $cas : la chaîne d'Atelya jusqu'à l'import dans Unreal, sous le nom $nom ($(date +%H:%M))"
    mkdir -p "$sortie"
    $PY outils/atelya/de_l_ecran_au_film.py "$lecture" "$photos" --sans-verification --sortie "$sortie" --jusqu-a import \
        --nom-unreal "$nom" > "$S/$cas-chaine.log" 2>&1
    code=$?
    grep -E "^=== .* fait en|CHAÎNE TERMINÉE|photos sûres|contrôle :|LECTURES ATTENDUES|à lire|PLANTÉ" "$S/$cas-chaine.log"
    if [ $code -eq 4 ]; then sautes="$sautes $cas"; echo "$cas SAUTÉ : des lectures attendent"; continue; fi
    if [ $code -ne 0 ]; then tail -5 "$S/$cas-chaine.log"; echo "PLANTÉ : chaîne de $cas (code $code) : voir $S/$cas-chaine.log"; exit 1; fi
    echo "chaîne de $cas faite en $(( $(date +%s) - debut )) s" | tee "$sortie/chaine-faite.txt"
  fi
  fiche="$sortie/cameras-photos-seul.json"
  [ -f "$sortie/cameras-photos-affinees.json" ] && fiche="$sortie/cameras-photos-affinees.json"
  a_faire=$($PY -c "import json,sys,pathlib; f=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')); print(' '.join(n for n in f['cameras'] if not (pathlib.Path(sys.argv[2])/f'vue-{n}.png').is_file()))" "$fiche" "$sortie/vues")
  if [ -n "$a_faire" ]; then
    debut=$(date +%s)
    echo "=== $cas : vues depuis la place des photos : $a_faire ($(date +%H:%M))"
    # shellcheck disable=SC2086
    $PY outils/unreal/vues_photos_unreal.py "$sortie/3d" "$nom" "$fiche" "$sortie/vues" --photos $a_faire \
        --paquet "D:/Atelya-Unreal/Paquets/$nom" --sans-import --logement "$sortie/logement-meuble.json" \
      || { echo "PLANTÉ : vues de $cas"; exit 1; }
    echo "vues de $cas prises en $(( $(date +%s) - debut )) s"
  fi
done
[ -n "$sautes" ] && echo "LOGEMENTS SAUTÉS (lectures attendues) :$sautes"
echo "tournage fini ($(date +%H:%M))"
echo "code=0"
