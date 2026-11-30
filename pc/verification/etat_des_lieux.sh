#!/usr/bin/env bash
# « LE MODÈLE 3D D'ABORD », ÉTAPE 1 (29/11/2026) : L'ÉTAT DES LIEUX FAIT PAR ATELYA SEUL.
# Les trois logements refaits par LA CHAÎNE D'ATELYA EN UNE COMMANDE (outils/atelya/de_l_ecran_au_film.py, avec la lecture des
# photos, appareils calés par Atelya, film compris), puis, pour CHAQUE photo qu'Atelya a su placer, une image du film prise
# depuis la place de la photo (outils/unreal/vues_photos_unreal.py). Rien n'est corrigé ici : on regarde.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/verification/etat_des_lieux.sh ..\atelya\b2\etat-des-lieux\tournage.log -BesoinGo 11 -Relances 1
#     (un seul logement : … etat_des_lieux.sh app-004)
#
# Entrées de chaque logement (ce que la chaîne reçoit, comme en service) :
#   le plan LU (dossier de lecture, verification.json), le DÉPÔT du client (ses photos + pieces-des-photos.json : la pièce de
#   chaque photo), la LECTURE DES PHOTOS (lecture.json, vitrages.json : faite par Claude dans la conversation).
#   app-001 et app-002 : le dépôt est écrit par pc/verification/etat_des_lieux_depots.py (pièces désignées sur le plan, comme
#   dans les bancs du 24 au 28/11) ; app-004 : le vrai dépôt de NT (pièces dites par lui, 4 endroits pointés à l'écran).
# Reprise : un logement dont la chaîne est finie (chaine-faite.txt) n'est pas refait ; une vue déjà prise n'est pas retournée.
# Éditeur Unreal FERMÉ ; rien de lourd à côté. S'arrête au premier plantage.
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=../atelya/.venv/Scripts/python.exe
S=../atelya/b2/etat-des-lieux
RENDUS=D:/Atelya-Unreal/Paquets/rendus
CAS="${*:-app-001 app-002 app-004}"

un() {  # <logement> <dossier de lecture> <dossier des photos>
  local cas="$1" lecture="$2" photos="$3"
  local nom="${cas//-/}" sortie="$S/$cas" debut
  debut=$(date +%s)
  if [ ! -f "$sortie/chaine-faite.txt" ]; then
    # un ancien film du même nom (examen du 15/11) ne doit pas être recopié avec le nouveau : mis de côté, pas supprimé
    [ -d "$RENDUS/$nom/vol-jour_voile" ] && [ ! -d "$RENDUS/$nom/vol-jour_voile-avant-etat-des-lieux" ] \
      && mv "$RENDUS/$nom/vol-jour_voile" "$RENDUS/$nom/vol-jour_voile-avant-etat-des-lieux"
    echo "=== $cas : la chaîne d'Atelya ($(date +%H:%M))"
    $PY outils/atelya/de_l_ecran_au_film.py "$lecture" "$photos" --sans-verification \
        --lecture-photos "../atelya/lectures-photos/$cas" --sortie "$sortie" > "$sortie-chaine.log" 2>&1 \
      || { tail -5 "$sortie-chaine.log"; echo "PLANTÉ : chaîne de $cas : voir $sortie-chaine.log"; exit 1; }
    grep -E "^=== .* fait en|CHAÎNE TERMINÉE|photos sûres|contrôle :" "$sortie-chaine.log"
    echo "chaîne de $cas faite en $(( $(date +%s) - debut )) s" | tee "$sortie/chaine-faite.txt"
  fi
  # les vues depuis la place des photos : la fiche des appareils de la chaîne (reprise avec les lignes lues quand elle existe)
  local fiche="$sortie/cameras-photos-seul.json"
  [ -f "$sortie/cameras-photos-affinees.json" ] && fiche="$sortie/cameras-photos-affinees.json"
  local a_faire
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
}

mkdir -p "$S"
for cas in $CAS; do
  case "$cas" in
    app-001) un app-001 ../atelya/lectures-claude/app-001 "$S/depots/app-001" ;;
    app-002) un app-002 ../atelya/b2/app-002/ecran-enchaine "$S/depots/app-002" ;;
    app-004) un app-004 ../atelya/lectures-claude/v2/app-004 ../atelya/photos-clients/app-004/photos ;;
    *) echo "PLANTÉ : logement inconnu : $cas"; exit 1 ;;
  esac
done
echo "état des lieux fini ($(date +%H:%M))"
echo "code=0"
