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

## La case « Mots à chercher » (demande de NT, 21/12/2026, 17 h 34)

NT, après son premier essai : « il faudrait que quand je clique sur blender kit je puisse moi aussi écrire les mots recherchés ».
- Case juste sous le meuble choisi, remplie avec les mots proposés ; Entrée = la recherche part. Français mis en anglais par
  `outils/atelier/blendkit_mots.py` (dictionnaire à nous, rien en ligne ; mot inconnu envoyé tel quel) ; ligne « Envoyé ».
- Ses mots sont gardés par meuble (`mots-blendkit.json`, à côté de `meubles-poses.json`) ; la flèche remet ceux de l'atelier.
- Sans meuble cliqué (point 2) : le modèle arrive devant la vue, à la première place libre ; sa sorte vient des mots cherchés (avant,
  tout devenait « canapé » : une télévision arrivait par terre). Suspension au plafond, télévision et miroir à hauteur d'yeux.
- Meuble enlevé puis autre modèle cliqué dans la même recherche : il va à la place du vrai. S'il y en a déjà un, il s'ajoute.
- La barre du module en haut de l'écran marche aussi à la main (en anglais seulement).

## Recherche par image : décision de NT (21/12/2026, 17 h 59, carte « Meilleurs mots + demander l'accord »)

- BlenderKit ne cherche que par mots. Le TRI de ses résultats par ressemblance avec la photo n'est PAS à coder avant leur accord écrit
  ou une décision explicite de NT. Essai du 21/12 (DINOv2, 900 vignettes déjà dans le dossier du module) : bon sur un canapé, moyen sur
  une suspension, mauvais sur une chaise dont la photo montre aussi la table.
- Mots proposés plus précis (`blendkit_mots.precisions`) : le nom exact et 3 précisions au plus, tirées de la lecture des photos sur
  toutes les vues ; couleur mesurée seulement si la lecture n'en dit aucune et qu'elle est nette. Rien d'inventé.
- Moins de 12 modèles : la recherche repart sans le mot le moins sûr (`moins_de_mots`) ; pour les mots écrits par NT, seulement si rien.
- Descriptions manquantes d'app-004 ajoutées : `lectures-photos/app-004/precisions-des-meubles.json` (lu par `suggestions.py`).
- PAS MESURÉ : la qualité des résultats avant / après. Pas de recherches en série sur leur service : à juger par NT à l'usage.
