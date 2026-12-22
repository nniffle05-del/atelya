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
- Mots proposés plus précis (`blendkit_mots.precisions`) : le nom exact et UNE précision (3 au début : c'était pire, voir plus bas), tirées de la lecture des photos sur
  toutes les vues ; couleur mesurée seulement si la lecture n'en dit aucune et qu'elle est nette. Rien d'inventé.
- Moins de 12 modèles : la recherche repart sans le mot le moins sûr (`moins_de_mots`) ; pour les mots écrits par NT, seulement si rien.
- Descriptions manquantes d'app-004 ajoutées : `lectures-photos/app-004/precisions-des-meubles.json` (lu par `suggestions.py`).
- (avant la correction de 19 h ci-dessous) PAS MESURÉ : la qualité des résultats avant / après. Pas de recherches en série sur leur service : à juger par NT à l'usage.

## « Je cherche une douche complète, je ne trouve pas » (NT, 21/12/2026, 19 h 03) : la cause et la correction

- Aucun filtre n'était en cause (« shower » = 239 modèles, « bathtub » = 525). BlenderKit garde tout ce qui a UN des mots :
  « complete shower » ramenait des lits et des bureaux « complete », « black shower cabin » des chiens et des valises noires, et nos
  mots proposés de 18 h (« white nightstand metal legs ») des tigres blancs. Au-delà de 4 ou 5 mots, il devient au contraire sévère.
- Corrigé : la recherche part dans le RAYON du meuble (`blendkit_mots.rayon`, paramètre `category_subtree` du module, tri `_score`),
  donné à cette recherche seulement (rien ne reste réglé dans la barre du module) ; une seule précision proposée ; « complet » ignoré ;
  vocabulaire de salle de bains, cuisine, entrée, buanderie, balcon, déco ; fautes de frappe proches corrigées ; « sans … » ignoré ;
  « Mot non traduit : … » sous la case ; trois rangées d'images au lieu d'une. Trop peu de modèles : un mot de moins, puis tous rayons.
- Piège : la barre du module, ouverte sans résultats, lance SA recherche sans rayon et écrase la nôtre : on l'ouvre AVANT de chercher.
- Vu à l'écran sur la copie : douche complète, baignoire, vasque, chevet blanc, canapé bleu, lit à tiroirs, buffet blanc = bonnes pages.
- Boutons « Parcourir par rayon » : faisables (rayons lus dans `categories.json` du module), pas faits, attendent NT.

## Lever ou baisser un objet, ajouter une cloison absente du plan (NT, 21/12/2026, 19 h 23)

- `outils/atelier/cloisons.py` (Blender) et `cloisons_regles.py` (calculs, `tests/test_cloisons.py`). Hauteur = bas de l'objet au-dessus du
  sol de sa pièce, bornée au plafond ; déjà gardée dans meubles-poses.json (`z`). « Touche un meuble » tient compte des hauteurs.
- Une cloison = un « meuble » dont le modèle est fait à la volée (`cloison-longueur-épaisseur-hauteur-matière`), matière = celle qui couvre
  le plus de murs de la pièce (rayons dans la maquette : `mur_blanc` dans la salle d'eau d'app-004, un seul de ses murs est en marbre).
  Écrite à part dans `cloisons-ajoutees.json` ; logement.json et la maquette de base ne changent pas (chantier 109, avant le film).
- « Coller au mur » connaît les cloisons (jusqu'à leur hauteur) et mesure le mur à la hauteur de l'objet ; « dépasse de la pièce » a 3 cm de
  tolérance (le vrai mur est 1 à 2 cm derrière le trait du plan) ; vue presque d'aplomb pour les pièces de moins de 3,5 m.
- Essayé sur la copie : tracé à la souris, muret, douchette de NT levée à 110 cm et collée au marbre puis au muret, Ctrl+Z, fermeture et
  réouverture (19 éléments identiques). Pas fait : plinthe de la cloison, porte dans une cloison, cloison courbe.

## Cuisine sur mesure dans l'atelier (choix de NT sur la carte du 21/12/2026, 20 h 07 : « Outil Cuisine sur mesure »)

- `outils/atelier/cuisines.py` (Blender) et `cuisines_regles.py` (calculs, `tests/test_cuisines.py`). Une rangée = un « meuble » dont le
  modèle est refait d'après ses mesures (identifiant `cuisine-{json}`), écrite dans `cuisine-ajoutee.json` ; ni logement.json ni la base ne
  changent. Façades de `moteur/blender/cuisine.py` (importer `sur_mesure` AVANT `cuisine` : ils s'appellent l'un l'autre).
- Le tracé suit les murs de TOUTES les pièces mis bout à bout : dans app-004 la cuisine est ouverte sur l'entrée, ses colonnes et le
  meuble de droite sont contre le même mur, dans la pièce « Entrée » (de 1,78 à 4,09 m). La photo 05 est placée environ 70 cm trop à gauche
  dans la maquette : ne pas y lire de mesures.
- Angle : la deuxième rangée s'arrête contre la première, dont le bout caché reçoit un panneau plein. Caissons creux : un appareil entre dans
  un élément « vide ». Évier : découpe du plan à la taille de l'objet.
- Bois : image `bois_cuisine` (Poly Haven, CC0) ramenée à la couleur demandée. Couleurs à la roue, pas encore prises sur la photo.
- Première version de la cuisine d'app-004 : largeurs estimées d'après la photo 05 (colonnes 60 et 40 cm, niche 45 cm), à corriger par NT ;
  évier, robinet, micro-ondes, plaque, chauffe-eau laissés à NT.
- Essayé sur la copie : deux rangées tracées à la souris, réglages, évier (avec une lampe à la place), Ctrl+Z, suppression, réouverture
  (identique). Pas fait : îlot, éléments de largeurs différentes dans une rangée, ouverture à gauche, meuble d'angle ouvrant.

## « Modifier » sur place et « Encastrer » (demandes de NT du 21/12/2026, 20 h 35)

- « Modifier » se fait DANS LA PIÈCE par défaut (à l'usage, la page blanche ne montrait pas le résultat) ; la vue seule reste derrière la
  petite loupe. Le meuble se cache, une copie de travail prend sa place ; `modifier.reparer()` le ramène si un Ctrl+Z tombe au milieu. Le clic
  sur une partie ne touche que le meuble choisi, même derrière un mur ou un autre meuble.
- Évier : le défaut n'était pas la découpe (elle marchait avec son évier) mais les TROIS gestes, que rien n'indiquait ; NT ne les avait pas
  faits. « Encastrer dans le plan de travail » fait tout : hauteur du rebord lue sur la forme (`cuisines_regles.rebord`), découpe aux coins
  arrondis (`trou_de_la_cuve`), étagères et séparations raccourcies sous la cuve, objet trop grand réduit. La découpe suit l'évier déplacé,
  redimensionné ou enlevé, et le meuble dont on change les mesures. Plusieurs découpes par plan. Une plaque plate est posée, sans découpe.
- Limites : glisser le MEUBLE n'emmène pas l'évier ; essayé avec un seul vrai évier (rebord rectangulaire), les formes rondes et sans rebord
  seulement par le calcul ; pendant « Modifier », la découpe ne s'ajuste qu'à « Garder ».

## De l'atelier à Unreal, en une commande (étape 2 acceptée par NT le 21/12/2026, 20 h 52)

- `python outils/atelier/vers_unreal.py <dossier de l'atelier> <sortie>` : lit le dossier de l'atelier sans y écrire ; les cloisons
  ajoutées deviennent de vrais murs (statut « ajoute », bout raccordé à l'axe du mur voisin), les meubles et la cuisine vont dans la
  rubrique « atelier » de `logement-meuble.json` ; le moteur reconstruit la maquette (plafonds et vue dehors compris) ; le panneau y repose
  tout ; matières rendues lisibles ; paquet pour Unreal. app-004 : 38 meubles et éléments sur 38, 2 cloisons, environ 4 minutes.
- `moteur/blender/cuire_meubles.py` : l'export glTF ne lit qu'une matière simple avec des images. Les matières BlenderKit calculées
  (tissu du lit, noyer de la table, chrome…) sont transformées en images, le verre en matière transparente. Perdus : velouté des tissus
  (« sheen »), relief en déplacement, relief du vernis.
- PIÈGE : `blenderkit_download` avec un identifiant VIDE télécharge le modèle d'une autre liste (un bureau complet, le 21/12, par erreur
  de Claude). Toujours contrôler l'identifiant avant l'ordre.
- 21/12 au soir, app-004 meublé entré dans Unreal (niveau `app004meuble1`, images fixes : `..\atelya\b2\unreal\app004meuble1\vues\`) :
  formes, bois, tissus, rotin, marbre, fenêtres et vue dehors passent. À revoir avec la lumière du film : plaque et micro-ondes grisés par
  les reflets (matières noires dans le paquet), cuve de l'évier trop noire, porte de douche « gouttes » blanchâtre. Lenteur : Unreal et le
  studio sont sur le disque dur (D:), pas le SSD : 12 min pour la première ouverture à froid, 25 min pour la première vue, puis 3 min.
- Sortie de NT, 21/12 21 h 27 : retouches reportées dans son vrai app-004 (sauvegarde `sauvegarde-2026-12-21-avant-retouches`).

## Le film d'essai d'app-004 (22/12/2026, décision de NT : « Film d'essai rapide, puis on corrige »)

- La caméra lit les meubles de l'atelier : boîte de chaque meuble mesurée dans Blender au passage (`remettre_les_meubles.boite`,
  après `view_layer.update()`, sinon les meubles posés à l'instant sont vus à l'origine), écrite dans `atelier.boites` du
  logement, lue par `realisateur.meubles_du_logement` (planificateur, regard, contrôleur). Trajets des cinq logements sans
  cette rubrique : identiques au bit près.
- Passage depuis une copie fraîche : 4 min ; import Unreal 14 min (séance ouverte en 8 min) ; essai 960×540 : 14 min ; Full HD
  (`balade_unreal.py --format`, défaut 1920x1080) : 17 min, dont 10 de rendu pour 955 images (0,6 s par image).
- Film de 40 s (le réalisateur l'a choisi, budget 50 s), contrôleur 73/100, rien traversé ; note honnête 45/100. Défauts :
  chantier 110.
