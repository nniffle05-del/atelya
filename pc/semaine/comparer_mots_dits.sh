#!/usr/bin/env bash
# Les meubles choisis SANS puis AVEC les mots de la lecture (2/12/2026), sur les cinq logements de la semaine.
#     bash pc/semaine/comparer_mots_dits.sh <sortie>
# Copie la chaîne de chaque logement (jour5, app-006/chaine2), refait l'étape « meubles » deux fois (ATELYA_MOTS_DITS=0 puis 1),
# puis compare les modèles retenus meuble par meuble (pc/semaine/diff_modeles.py).
set -u
OUT="$1"
PY=../atelya/.venv/Scripts/python.exe
export PYTHONIOENCODING=utf-8
mkdir -p "$OUT"
for cas in app-001 app-002 app-004 app-005 app-006; do
  case "$cas" in
    app-001) lecture=../atelya/lectures-claude/app-001; photos=../atelya/b2/etat-des-lieux/depots/app-001; src=../atelya/b2/semaine/jour5/app-001 ;;
    app-002) lecture=../atelya/b2/app-002/ecran-enchaine; photos=../atelya/b2/etat-des-lieux/depots/app-002; src=../atelya/b2/semaine/jour5/app-002 ;;
    app-004) lecture=../atelya/lectures-claude/v2/app-004; photos=../atelya/photos-clients/app-004/photos; src=../atelya/b2/semaine/jour5/app-004 ;;
    app-005) lecture=../atelya/lectures-claude/app-005; photos=../atelya/photos-clients/app-005/photos; src=../atelya/b2/semaine/jour5/app-005 ;;
    app-006) lecture=../atelya/lectures-claude/app-006; photos=../atelya/photos-clients/app-006/photos; src=../atelya/b2/semaine/app-006/chaine2 ;;
  esac
  for v in 0 1; do
    d="$OUT/$cas-mots$v"
    rm -rf "$d"; mkdir -p "$d"
    cp "$src"/*.json "$d"/ 2>/dev/null
    ATELYA_MOTS_DITS=$v $PY outils/atelya/de_l_ecran_au_film.py "$lecture" "$photos" --sans-verification --sortie "$d" \
      --depuis meubles --jusqu-a meubles > "$d.log" 2>&1 || { echo "PLANTÉ : $cas mots=$v (voir $d.log)"; exit 1; }
  done
  $PY pc/semaine/diff_modeles.py "$OUT/$cas-mots0/logement-meuble.json" "$OUT/$cas-mots1/logement-meuble.json" "$cas"
done
echo "code=0"
