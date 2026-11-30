#!/usr/bin/env bash
# SEMAINE EN AUTONOMIE (30/11/2026) : UNE IMAGE DE CHAQUE MEUBLE DU CATALOGUE, puis leur « empreinte » (ce que l'œil DINOv2 en
# retient), pour choisir le meuble qui RESSEMBLE à celui de la photo. ~6 400 modèles, 2 à 3 secondes chacun : une soirée.
#
#     powershell -File pc\verification\lancer_detache.ps1 pc/semaine/vignettes_du_catalogue.sh ..\atelya\b2\semaine\vignettes\vignettes.log -BesoinGo 5 -Relances 2
#
# Reprenable : une vignette faite n'est pas refaite, une empreinte calculée non plus. JAMAIS pendant un tournage Unreal (la carte
# graphique). Sorties : ..\atelya\bibliotheque\meubles-abo\vignettes\ (<id>-a.jpg, <id>-b.jpg, empreintes-vitb14.npz).
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=../atelya/.venv/Scripts/python.exe
"$PY" outils/bibliotheque/vignettes_meubles.py "$@" || { echo "PLANTÉ : les vignettes (code $?)"; exit 1; }
"$PY" -c "
from pathlib import Path
from moteur.meubles_ressemblants import empreintes_du_catalogue
c = empreintes_du_catalogue(Path('../atelya/bibliotheque/meubles-abo/vignettes'))
print('empreintes :', len(c['ids']), 'modèles,', c['vecteurs'].shape)
" || { echo "PLANTÉ : les empreintes (code $?)"; exit 1; }
echo "VIGNETTES ET EMPREINTES FAITES"
