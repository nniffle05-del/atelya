#!/usr/bin/env bash
# LA MAQUETTE D'ABORD (NT, 3/12/2026 : « ça ne sert à rien de lancer un film si le modèle 3D Blender n'est pas fini ») : refaire
# les logements par la chaîne d'Atelya JUSQU'AUX MEUBLES (aucun passage dans Unreal), puis les planches Blender
# « photo | essai d'avant | essai du jour » de toutes les photos : places ET textures se jugent là.
#     bash pc/semaine/maquettes_du_jour.sh <essai d'avant> <essai du jour> [logements…]
# Réglages : ceux de l'environnement (ATELYA_PHOTO_RECOLLEE, ATELYA_MEUBLES_FABRIQUES…) ; ENV_APRES = ceux de la seule maquette
# Blender du jour (ex. ATELYA_CUISINE_NEUVE=1).
set -u
AVANT="$1"; APRES="$2"; shift 2
LOGEMENTS="${*:-app-001 app-002 app-004 app-005 app-006}"
cd "$(dirname "$0")/../.."
bash pc/semaine/chaine_des_logements.sh "$APRES" meubles $LOGEMENTS || { echo "PLANTÉ (chaîne)"; exit 1; }
bash pc/semaine/planches_deux_essais.sh "$AVANT" "$APRES" $LOGEMENTS || { echo "PLANTÉ (planches)"; exit 1; }
echo "maquettes du jour faites ($(date +%H:%M))"
echo "code=0"
