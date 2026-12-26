# Les moulures dessinées d'après les photos (26/12/2026)

**Décision de NT (26/12/2026, 11 h 35)** : « dessine les moulures d'après les photos […] il faut apprendre à [Atelya] à savoir reproduire
tout type de moulures ». Donc une méthode GÉNÉRALE, pas des modèles pour nos cinq logements. Rien n'entre dans son vrai app-004 sans son accord.

## L'idée
Une moulure = **un PROFIL** (sa coupe, trait par trait) tiré le long d'**un CHEMIN** (le tour du plafond, le pied des murs, une ligne à mi-hauteur, un
cadre, un cercle), avec, si on en voit un, **un MOTIF** qui se répète (oves, feuilles, denticules… ou un dessin relevé sur la photo).
Cela couvre : corniche, plinthe, cimaise, cadres au mur, soubassement (cimaise + cadres), lambris, encadrement de fenêtre, pilastre, cadre de
plafond, caissons, rosace. Ce qui ne se répète pas est un ORNEMENT (un relief dans un rectangle) : coquille, palmette, fleur, médaillon,
guirlande, feuillage d'angle, ou un dessin relevé sur la photo.

| Fichier | Rôle |
|---|---|
| `moteur/moulures.py` | les formes : traits (droit, creux, bombe, doucine, talon, boudin, scotie), familles courantes, 12 motifs, pilastres, rosaces |
| `moteur/ornements.py` | les pièces de staff posées seules |
| `moteur/moulures_du_logement.py` | où elles vont : contre les vrais murs, arrêtées aux portes et aux fenêtres |
| `moteur/mesure_moulures.py` | les tailles vraies des traits, mesurées en travers des photos |
| `moteur/mesure_motifs.py` | les motifs qui se répètent : trouvés, comptés, leur image moyenne, un dessin proposé |
| `moteur/mesure_rosaces.py` | une rosace déroulée : son centre, son diamètre, ses anneaux, leur profondeur, combien de feuilles |
| `moteur/moulures_photos.py` | ce que dit la lecture (« moulures-photos/0.1 »), son contrôle, ce qu'elle change au logement |
| `outils/lecture_photos/preparer_moulures.py` | les images à lire, puis la lecture dessinée dessus |
| `outils/lecture_photos/poser_moulures_lues.py` | une COPIE d'un logement déjà fait, avec ses moulures |

Dans la chaîne : `lectures_a_faire.py` demande `moulures.json` pour chaque pièce photographiée ; l'étape « murs » le pose. Sans lecture : les
profils courants (`PAR_DEFAUT` : « simple » = une gorge de 7 × 6 cm, « moulure » = une corniche à ressauts de 13 × 11 cm).

## Lire une moulure : l'œil dit la SUITE des traits, l'ordinateur en donne les TAILLES
Redressée sur le plan du mur puis sur celui du plafond, une corniche est une suite de lignes droites et couchées (l'angle DÉPLIÉ) ; la moyenne le
long du mur donne une courbe de clarté sans le grain de la photo.

1. `preparer_moulures.py <logement.json> <cameras-photos.json> <sortie> [pièces…]` ; lire `liste.json` (la consigne) et les images. Compter les
   lignes sur la bande au contraste renforcé, puis dire la suite des traits du MUR vers le PLAFOND (une plinthe : du mur vers le sol), tailles à peu près.
2. `preparer_moulures.py mesurer <logement.json> <cameras-photos.json> <moulures.json> <sortie>` : la clarté de chaque point d'un profil se CALCULE (ce
   qu'il voit de la pièce, le reste lui étant caché par la moulure) ; on cherche les tailles qui expliquent toutes les photos à la fois. REGARDER
   `mesure-…jpg` : bleu = relevé, vert = calculé ; chaque creux bleu doit avoir son creux vert. Sinon il manque un trait : l'ajouter, recommencer.
   Sort `moulures-mesurees.json`. Donner le même profil aux pièces qui ont la même moulure : elles sont mesurées ensemble.
   Précision : 1 à 2 mm sur des courbes calculées, 5 mm sur la hauteur de chaque trait et 1 cm sur les avancées avec de fausses photos (9 mm par
   pixel, appareil faux de 2° et de 15 cm) ; le haut d'une plinthe, vu de loin, reste approché.
3. `preparer_moulures.py controle <logement.json> <cameras-photos.json> <moulures-mesurees.json> <sortie>` : les arêtes sur les bandes, et toutes les autres
   moulures (rosace, cadres, cimaise, pilastres, ornements) sur `<pièce>-moulures-controle.jpg`. Un décalage d'un bloc de quelques centimètres vient de
   l'appareil ; juger la forme, la taille, le nombre.
4. `poser_moulures_lues.py <logement.json> <moulures-mesurees.json> <sortie.json>`, puis REGARDER à côté de la photo, contraste poussé des deux côtés.

**Erreur payée (app-004, 26/12/2026).** Première lecture à l'œil : bonne taille, dessin faux (bandeau 2,5 fois trop mince, filets 3 fois trop petits,
haut de plinthe oublié). Les appareils étaient faux de 2 à 3° (8 à 12 cm sur le mur), le contrôle n'en permettait que 1,3 : chaque arête avait trouvé
une ligne qui n'était pas la sienne, avec un « accord » de 0,43 à 0,69 pris pour bon. Une ligne seule ne dit pas qui elle est ; la clarté entre
les lignes, si. Et une bande qui penchait de 15° était restée de travers (`PENTE_MAX`, portée de 0,025 à 0,09).

**Un motif qui se répète** est cherché tout seul à l'étape 1 (`<pièce>-haut-motifs.jpg`, « motifs » dans `liste.json`) : le pas qui superpose tous les motifs
du mur, puis leur moyenne. À 9 mm par pixel, un ove est une tache ; la moyenne de 60 oves est nette, et le pas juste à 0,5 % près sur de fausses photos.
Reconnaître un genre sur la moyenne, sinon reprendre le dessin proposé (clair = en relief : une hypothèse, vraie sous la lumière d'une pièce, à
regarder). Un dessin s'écrit comme il se voit, de gauche à droite (jusqu'au 26/12/2026, il était posé à l'envers le long des murs).

**Une rosace** se lit sur `<pièce>-luminaire.jpg` (de près, redressée) et sur `<pièce>-rosace.jpg` : DÉROULÉE autour de son centre, ses anneaux sont des
lignes droites et ses feuilles se comptent. Ses parties en relief paraissent décalées à l'opposé de l'appareil ; ce décalage dit la profondeur de
chaque anneau (« descend »). Sur des rosaces fabriquées : rayons à 2 mm près, profondeurs à 5 mm, centre à 1 cm ; le nombre de feuilles est donné à
une ou deux près quand elles sont très en relief : les compter à l'œil. Un anneau pâle au bord peut manquer : regarder au-dessus du bord trouvé.
Un profil de corniche COMMENCE par un trait couché (il quitte le mur) et FINIT debout contre le plafond ; l'inverse (une bande debout collée au
mur, un trait couché collé au plafond) ne dit que le mur et le plafond eux-mêmes. Cela faisait des filets noirs dans Blender (app-004) ;
`moulures._decolle` les retire maintenant, mais la hauteur lue compte alors ce qui n'est pas la moulure : la relire.

Rien de lisible :
`{"note": "…"}` pour cette pièce, et la chaîne ne la redemande plus. Un profil vu dans une pièce sert aux autres pièces qui ont la même sorte de
corniche ou de plinthe : c'est écrit « supposé ».

## Les moulures que nos logements n'ont pas
`exemples/moulures/*.json` : sept pièces inventées (haussmannien, classique à pilastres, soubassement anglais, années 1930, plafond à caissons,
lambris de campagne, contemporain), construites à chaque passage des tests. Pour les voir : depuis (0,45 ; 0,45 ; 1,45) vers (3,6 ; 5,2 ; 1,65), 84° de large.

## Pièges payés
- **Le chemin a l'intérieur de la pièce à sa GAUCHE** ; une bande de motif a la matière à sa gauche (sur un mur : de bas en haut). Sinon les
  faces regardent dedans et le motif est noir.
- **Plinthe et corniche suivent le contour du SOL.** Un sol qui entre dans un mur les cache (passe-plat d'app-004 : le vide du plan refermé en
  muret gardait deux sols qui se rejoignaient au milieu). Réparé dans `geometrie._caler_sur_les_murs` : un côté enfoui dans un mur
  construit remonte à sa face ; un petit côté lu de travers (10° et 3 cm au plus) se pose sur la face ou le bout du mur (fente de 1,3 cm dans la
  plinthe de l'entrée d'app-004).
- **Une plinthe « par défaut » suit le sol d'AUJOURD'HUI** (`habillage.choix_plinthes`) : l'entrée d'app-004 gardait une plinthe de carrelage
  brun, écrite d'après le nom de la pièce avant que les photos disent parquet.
- La version que NT lance (`atelya-code`, 4f49ad9) refuse les champs `profil` et `moulures` (comme `dessin_porte`).

## Pas fait
Retours des corniches autour des poutres et des poteaux ; plafonds en pente et murs arrondis (étape « atypique » du plan) ; colonnes rondes ;
un ornement unique reproduit à l'identique (son dessin en chiffres n'en donne que l'allure) ; moulures des portes de placard (chantier 84)  ; trouver la SUITE des traits sans lecture (essayer chaque famille et garder celle qui explique le mieux : possible avec `mesure_moulures`).
