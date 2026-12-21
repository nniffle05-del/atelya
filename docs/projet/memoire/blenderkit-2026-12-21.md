# BlenderKit dans l'atelier des meubles (décision de NT, 21/12/2026)

- **Décision** : « On branche Blender Kit dans l'atelier. » Les marques ne sont pas filtrées (« ce n'est pas grave s'il y a des marques »).
  Notre catalogue reste à côté. Abonnement pris par NT le 21/12 (un mois). Un meuble à la fois, au clic de NT, par le module officiel :
  jamais de téléchargement en lot ni de copie de leur base.
- **Où** : le raccourci de l'atelier ouvre Blender avec le profil `..\atelya\essai-blendkit\profil` (le module et la connexion de NT y sont) :
  NE PAS SUPPRIMER ce dossier. Les modèles sont dans `essai-blendkit\modeles`. Le Blender habituel de NT n'est pas touché.
  Rien du compte dans le dépôt.
- **Statistiques** : coupées avant l'ouverture (`blendkit_avant.py`) et revérifiées chaque seconde (`pas_de_statistiques`).
- **Trace** : `meubles-blendkit.json` dans le dossier du logement (nom, auteur, page, licence, date, meuble remplacé).
- **Code** : `outils/atelier/blendkit_a_l_ecran.py`, `blendkit_regles.py`, `blendkit_avant.py` ; « Modifier » lit la couleur affichée
  (négatif, contraste…) et pas l'image brute (`modifier._couleur_rendue`).
- **Vers Unreal** : aucun meuble de l'atelier n'y part encore. Essai d'export glTF de 12 modèles BlenderKit (21/12) : les formes passent
  toutes ; environ la moitié perdent ou changent une couleur (réglages du créateur que glTF ne connaît pas). Voie prévue : recopier la
  couleur affichée dans une image avant l'export, comme le fait déjà « Modifier ».
- **Fragile** : meubles sans contour net sur la photo (sens à corriger à la main) ; matières rangées dans un « groupe » : « Modifier » ne
  peut pas les recolorer.
