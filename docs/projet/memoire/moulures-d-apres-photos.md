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
| `moteur/moulures_photos.py` | ce que dit la lecture (« moulures-photos/0.1 »), son contrôle, ce qu'elle change au logement |
| `outils/lecture_photos/preparer_moulures.py` | les images à lire, puis la lecture dessinée dessus |
| `outils/lecture_photos/poser_moulures_lues.py` | une COPIE d'un logement déjà fait, avec ses moulures |

Dans la chaîne : `lectures_a_faire.py` demande `moulures.json` pour chaque pièce photographiée ; l'étape « murs » le pose. Sans lecture : les
profils courants (`PAR_DEFAUT` : « simple » = une gorge de 7 × 6 cm, « moulure » = une corniche à ressauts de 13 × 11 cm).

## Lire une moulure sur une photo : l'angle DÉPLIÉ
Redressée sur le plan du mur puis sur celui du plafond, une corniche est une suite de lignes droites et couchées ; la médiane le long du mur
les donne sans le grain de la photo. Précision sur de fausses photos (9 mm par pixel) : 2 à 3 mm sur la hauteur des ressauts, 2 cm sur
l'avancée au plafond (vue rasante). Deux profils un peu différents peuvent donner la MÊME image : c'est sans conséquence, vu de la photo.

1. `preparer_moulures.py <logement.json> <cameras-photos.json> <sortie> [pièces…]` ; lire `liste.json` (la consigne) et les images.
   Compter d'abord les lignes sur la bande au contraste renforcé, puis dire le profil du MUR vers le PLAFOND (une plinthe : du mur vers le sol).
2. `preparer_moulures.py controle <logement.json> <cameras-photos.json> <moulures.json> <sortie>` : les traits verts (les arêtes du profil lu)
   doivent tomber sur les lignes de la photo. L'outil recale chaque bande (écart de la place de l'appareil) et propose une hauteur et une
   avancée. L'IMAGE décide, pas la note : reprendre les mesures si elle le confirme, changer les traits sinon, puis recommencer.
   Les autres moulures (rosace, cadres, cimaise, pilastres, ornements) : `<pièce>-moulures-controle.jpg`, leurs arêtes dessinées sur la photo.
   Un décalage d'un bloc de quelques centimètres vient de l'appareil ; juger la forme, la taille, le nombre.
3. `poser_moulures_lues.py <logement.json> <moulures.json> <sortie.json>`.

Une rosace se lit sur `<pièce>-luminaire.jpg` (de près, redressée, un repère tous les 10 cm) : son diamètre au nu du plafond, ses anneaux du bord
vers le centre, le nombre de feuilles ou de perles sur un quart de tour. Ses parties en relief y paraissent décalées à l'opposé de l'appareil.
Un profil de corniche COMMENCE par un trait couché (il quitte le mur) et FINIT debout contre le plafond ; l'inverse (une bande debout collée au
mur, un trait couché collé au plafond) ne dit que le mur et le plafond eux-mêmes. Cela faisait des filets noirs dans Blender (app-004) ;
`moulures._decolle` les retire maintenant, mais la hauteur lue compte alors ce qui n'est pas la moulure : la relire.

Une bande dont les lignes penchent encore, ou décalée de plus de 5 cm : l'appareil est mal placé ; se fier aux autres photos. Rien de lisible :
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
  construit remonte à sa face.
- **Une plinthe « par défaut » suit le sol d'AUJOURD'HUI** (`habillage.choix_plinthes`) : l'entrée d'app-004 gardait une plinthe de carrelage
  brun, écrite d'après le nom de la pièce avant que les photos disent parquet.
- La version que NT lance (`atelya-code`, 4f49ad9) refuse les champs `profil` et `moulures` (comme `dessin_porte`).

## Pas fait
Retours des corniches autour des poutres et des poteaux ; plafonds en pente et murs arrondis (étape « atypique » du plan) ; colonnes rondes ;
un ornement unique reproduit à l'identique (son dessin en chiffres n'en donne que l'allure) ; moulures des portes de placard (chantier 84) ; mesure automatique du profil sans lecture (la lumière sur chaque trait dit sa pente : à essayer).
