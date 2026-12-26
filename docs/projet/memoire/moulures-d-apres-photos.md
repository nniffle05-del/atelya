# Les moulures dessinées d'après les photos (26/12/2026)

**Décision de NT (26/12/2026, 11 h 35)** : « dessine les moulures d'après les photos […] il faut apprendre à [Atelya] à savoir reproduire
tout type de moulures ». Donc une méthode GÉNÉRALE, pas des modèles pour nos cinq logements. Rien n'entre dans son vrai app-004 sans son accord.
**16 h 17** : « Oui, mets la corniche dessinée dans mon app-004 ». La corniche du séjour et de la chambre, et elle seule : la plinthe attend une autre phrase.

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
| `moteur/redresser_appareil.py` | une photo mal orientée se redresse sur ses moulures : leurs lignes doivent être droites le long de chaque mur |
| `moteur/coupe_moulure.py` | les lignes d'une bande ; la COUPE calculée d'après les lignes nommées, pour toutes les photos à la fois |
| `moteur/mesure_motifs.py` | les motifs qui se répètent : trouvés, comptés, leur image moyenne, un dessin proposé |
| `moteur/place_rosace.py` | une rosace JAMAIS VUE : d'où chaque photo la regarde, combien de fois son dessin se répète |
| `moteur/relief_photo.py` | son relief, point par point, trouvé par comparaison avec les photos |
| `outils/lecture_photos/relief_rosace.py` | les morceaux de photo autour de chaque rosace dite par l'œil, leur relevé, la rosace posée là où les photos la montrent |
| `moteur/relief_frise.py` | le relief d'une FRISE jamais vue, trouvé de la même façon le long des murs |
| `outils/lecture_photos/relief_frise.py` | les bandes de photo le long de chaque corniche, leur relevé, la frise dans la lecture |
| `moteur/clarte_moulure.py` | la clarté moyenne en travers d'une corniche, et celle que montrerait sa coupe |
| `outils/lecture_photos/clarte_corniche.py` | les deux courbes à regarder, mur par mur ; la coupe, ses lignes replacées |
| `moteur/moulures_photos.py` | ce que dit la lecture (« moulures-photos/0.1 »), son contrôle, ce qu'elle change au logement |
| `outils/lecture_photos/preparer_moulures.py` | les images à lire, puis la lecture dessinée dessus |
| `outils/lecture_photos/finir_moulures.py` | **LA commande** : de la lecture à ce qui se pose, tout ce qui précède dans l'ordre |
| `outils/lecture_photos/poser_moulures_lues.py` | une COPIE d'un logement déjà fait, avec ses moulures |

Dans la chaîne : `lectures_a_faire.py` demande `moulures.json` pour chaque pièce photographiée, puis ce qui cache chaque rosace ; l'étape « murs » lance
`finir_moulures.py` et pose `moulures/moulures-finies.json`. `vers_unreal.py` pose ce même fichier, et s'arrête si la lecture n'est pas finie. Sans lecture : les
profils courants (`PAR_DEFAUT` : « simple » = une gorge de 7 × 6 cm, « moulure » = une corniche à ressauts de 13 × 11 cm).

## Lire une moulure : l'œil dit la SUITE des traits et NOMME les lignes, l'ordinateur en calcule les TAILLES
Le long d'un mur, une corniche est une suite de lignes droites et couchées. Une photo seule ne dit pas si une ligne avance ou si elle descend ; vue de
deux endroits, ou par la tranche dans un angle, elle le dit.

1. `preparer_moulures.py <logement.json> <cameras-photos.json> <sortie> [pièces…]` : redresse chaque photo, puis montre chaque mur (`…-haut-1.jpg` : l'angle
   DÉPLIÉ, sa courbe de clarté, ses lignes et leurs centimètres) et chaque angle (`…-haut-coin-1.jpg` : la photo de près, graduée en pixels).
2. Lire (la consigne est dans `liste.json`) : la suite des traits du MUR vers le PLAFOND (une plinthe : du mur vers le sol), le nom de la ligne où finit
   chacun, puis où tombe chaque nom sur trois ou quatre murs et dans les angles.
3. `finir_moulures.py <logement.json> <cameras-photos.json> <dossier de la lecture>` : UNE commande (deux à dix minutes ; rien n'est refait si rien n'a changé). Elle
   MESURE (un calcul pour toutes les photos, la corniche ET la plinthe : la coupe, la vraie place et le vrai zoom des appareils, les murs et le plafond qui ne sont pas où dit le plan ;
   l'œil ne pèse que là où les photos ne disent rien), prend le RELIEF des frises et des rosaces « a_relever », écrit `moulures/moulures-finies.json` (ce qui se pose) et
   `moulures/a-regarder/`. Elle dit les lignes à relire et ce qui n'est pas comme sur le plan (à dire à NT, jamais à corriger seul).
4. REGARDER `a-regarder/`, corriger la lecture, relancer la même commande :
   - `…-controle-…` : la coupe dessinée sur chaque mur et dans chaque angle. Un angle où elle tombe à côté et qu'on n'avait pas lu : le lire ; c'est lui qui apprend le plus.
   - `clarte-…` : la clarté MOYENNE en travers de la moulure, mur par mur, la photo en bleu et ce que montrerait la coupe en rouge. Une même bosse, l'une à côté de l'autre, sur plusieurs
     murs : un coin est mal placé ; le dire dans `« replacees » : {"3": sa place en mm sur l'image}`. Une ligne se lit ainsi à 1 ou 2 mm près, contre 6 à 9 pour un pixel. Une corniche
     dont toutes les lignes suivaient pourtant la photo « à un pixel » avait sa frise 1 cm trop bas. Une plinthe se lit de même : ses bandes sont vues comme dans un miroir posé au sol,
     qui y tient la place du plafond.
   - `frise-…`, `rosace-…` : la photo et le relief trouvé, l'un à côté de l'autre.
5. `poser_moulures_lues.py <logement.json> <moulures-finies.json> <sortie.json>` : une COPIE du logement avec ses moulures ; puis comparer photo et rendu À LA MÊME NETTETÉ.

**Une corniche qui ne fait pas le tour** (logement refait : les vieux murs la portent, pas les cloisons ajoutées ni la cuisine) : `« murs » : [3, 4, 5]`, les numéros des seuls côtés
qui la portent, comme dans les titres des images. Elle finit net au bout de ces murs ; rideaux, encadrements et pilastres n'en tiennent compte que là où elle court.
**Une grande gorge qui descend jusqu'aux fenêtres** : elle passe devant leur haut, sans coupure, dès qu'il reste 2 cm de mur au-dessus. Le rideau, qui n'a plus de place dessous, pend DEVANT elle,
pas plus haut que là où elle avance plus que lui (`moulures_du_logement.la_corniche_et_le_tissu`).

**Quand la photo et le plan ne vont pas ensemble** (zoom de la fiche faux d'un quart, pièce plus petite que sur le plan) :
- le calcul retrouve le zoom avec la coupe (`coupe_moulure`, septième inconnue de chaque appareil ; essayé à 0,76 et 1,3 fois le vrai : 1 à 3 mm sur la coupe) ; mais une photo SEULE dans sa
  pièce peut le tromper : il lui faut deux photos, ou un angle saillant ;
- une bande dépliée de travers ne se lit pas en centimètres : y donner chaque ligne par DEUX POINTS de la photo, `{"nez": [[x, y], [x, y]]}` ;
- sinon la coupe se lit à la main, sans l'appareil. Le meilleur endroit : **là où la moulure vient mourir contre un mur vu de face**, on voit sa vraie coupe, par la tranche, à l'échelle de
  ce mur. Ensuite : un angle SAILLANT (sa silhouette, large de √2 fois ce qu'elle avance). La hauteur sous plafond donne l'échelle. Puis la clarté (étape 4) départage deux coupes.

**Ce que vaut la mesure**, sur des photos fabriquées dont on connaît la vraie moulure (six formes de corniche et de plinthe, appareils faux de 6 à
13 cm et d'un degré, tailles lues à l'œil fausses de 30 %) : 1,5 mm sur les hauteurs ; 4 mm sur les avancées, jusqu'à 8 mm quand la pièce n'a aucun
angle saillant et que toutes les photos sont prises de loin. L'allure vue de la photo, elle, est juste à un ou deux pixels.

**Erreurs payées (app-004, 26/12/2026).** Deux corniches fausses avant la bonne, trois fois trop peu avancées : la première mesurée sur la clarté du mur, la
seconde sur un angle redressé à la place que dit le PLAN. Or le coffre de cheminée est deux fois plus profond que sur le plan, et deux appareils étaient
tournés de 3 à 6° : trois erreurs qui se cachaient l'une l'autre, avec un « accord » élevé pris pour bon. D'où un seul calcul pour tout, et REGARDER la
coupe posée sur la photo avant de croire un nombre.

**Un motif qui se répète** est cherché tout seul à l'étape 1 (`<pièce>-haut-motifs.jpg`, « motifs » dans `liste.json`) : le pas qui superpose tous les motifs
du mur, puis leur moyenne. À 9 mm par pixel, un ove est une tache ; la moyenne de 60 oves est nette, et le pas juste à 0,5 % près sur de fausses photos.
Reconnaître un genre sur la moyenne, sinon reprendre le dessin proposé (clair = en relief : une hypothèse, vraie sous la lumière d'une pièce, à
regarder). Un dessin s'écrit comme il se voit, de gauche à droite (jusqu'au 26/12/2026, il était posé à l'envers le long des murs).

**Une rosace, simple ou à dessin : on n'en reconnaît pas le modèle, on en prend le RELIEF** (NT, 26/12/2026, 17 h 07 : Atelya « va se confronter à des milliers de types de rosaces
différents […] c'est vraiment sur la manière de faire »). L'œil dit seulement OÙ elle est, dans la liste « moulures » de la pièce : `{"sorte": "rosace", "a_relever": true, "vues":
[{"photo", "centre": [x, y], "bord": [x, y], "cache": [tours]}]}`, en pixels de la photo, lus sur `<pièce>-plafond-photo-…` ; puis, sur `…-rosace-…`, de près, il entoure ce qui la cache (la
lampe, son fil). Pas besoin de luminaire connu. Deux rosaces au même dessin se disent ensemble : leurs photos s'ajoutent. `finir_moulures.py` fait le reste. Ce qui le permet :
1. *La rosace sert de mire à elle-même.* Le calage des photos met la même rosace jusqu'à 30 cm plus loin d'une photo à l'autre. Son bord, puis ses anneaux (vus de la bonne place,
   ce sont des cercles autour du même axe), puis son dessin (il ne se répète un nombre ENTIER de fois que vu de sa vraie place) rendent à chaque photo sa place.
2. *Une photo en vaut huit* : chaque répétition du dessin est éclairée et vue d'un autre côté.
3. *Par comparaison* : une carte des hauteurs, éclairée, photographiée de la même place, comparée, corrigée ; du plus gros au plus fin (12, 8, 5,5 mm).
La forme (`Rosace.releve` : deux chiffres de 0 à f par point, une seule répétition) se construit au point près. Sous la lampe, on ne voit rien : anneau lisse, c'est supposé.
**Ce que cela vaut**, sur 22 rosaces inventées dont on connaît la vraie forme, trois ou quatre photos chacune, appareils faux de 1,5 cm et 0,3° : le nombre de
répétitions est juste 22 fois sur 22 (de 1 à 36) ; le dessin ressemble de 0,89 à 0,98 pour 20 d'entre elles (1 = pareil), 0,76 pour une rosace d'un mètre à 16 feuilles, 0,74
pour un dessin qui ne se répète pas. Profil à 1 à 5 mm près, diamètre à 5 % près. Le relief trouvé vaut 0,87 du vrai (le calcul lisse) : `ecrire` le rend. Des plis serrés et très
profonds sortent à leur place, mais bien trop plats (0,18). Deux à quatre minutes par rosace ; douze pour un mètre et quatre photos.
**Compter les répétitions** : sur le spectre autour du centre, des pointes à N, 2N, 3N ET des creux entre elles. Deux nombres presque à égalité : on cherche les deux reliefs, le
meilleur gagne ; l'œil qui a compté l'écrit (`"nombre"`). La profondeur a deux départs, celle que disent les anneaux et celle du comptage : là où il n'y a pas
d'anneau (des plis jusqu'au bord), les anneaux ne disent rien.
**Plus pâle que la photo ?** C'est la lumière de notre pièce blanche (mesuré), pas le relief : ne pas le grossir.
**Le bord** : la carte ne sait pas tomber d'un coup, elle fait une rampe de la marche du bord ; la rosace s'arrête au milieu de cette rampe (`_bord`). Avant cela, le
diamètre était 6 à 10 % trop grand, avec une bande plate que la photo ne montre pas.
**Limites connues** : une rosace ovale ; une photo où elle fait moins de 45 pixels. La taille vient de la hauteur de l'appareil sous le plafond : à 5 % près. Une photo qui ne la montre pas est écartée ;
une rosace qu'aucune ne montre assez n'est pas posée, et c'est dit. REGARDER `rosace-….png`.

**Une frise à dessin : pareil, son RELIEF se prend sur les photos** (26/12/2026). L'œil dit le trait qui la porte : `"motif": {"a_relever": true, "pas": 0.2}`. À quatre mètres, un motif
de 20 cm tient sur 25 pixels de long et 5 de haut, mais chaque photo le montre dix ou vingt fois. Ce qui le permet :
1. *Suivre la frise motif par motif* : l'appareil n'est connu qu'à une fraction de degré près, et une frise se pose par morceaux. Chaque bande a son pas et sa place en travers.
2. *Ne garder que ce qui se répète* (1 à 14 fois par pas) ; le reste n'est pas le dessin. Une bande où rien ne se répète, ou à un autre pas que les autres, est écartée toute seule.
3. *Les fenêtres du plan disent d'où vient le jour* : sans elles, une bosse éclairée de gauche et un creux éclairé de droite se ressemblent. Ce que la pièce renvoie est cherché.
4. *Toutes les photos à la fois*, chacune jugée sur ce que les AUTRES en disent (au-dessous de 0,3 : écartée ; au-dessous de 0,5 presque partout : elle n'est pas posée, sa bande reste lisse).
5. *Un fond plat et des formes aux bords nets* : ce que les photos sont trop floues pour montrer vient de là. Des bords doux donnaient une pâte sans dessin.
6. *La profondeur* : celle dont la photo calculée aurait le contraste des vraies, creux qui se renvoient la lumière compris (le plâtre blanc rend 80 % de ce qu'il reçoit : un creux
   deux fois plus profond n'est pas deux fois plus sombre). Puis, à chaque hauteur, des creux plus profonds là où la frise est plus sombre EN MOYENNE : les trous trop fins d'un
   feuillage ne se voient pas un par un, mais ils assombrissent leur rangée.
**Ce que cela vaut**, sur quatre frises inventées (rinceaux, acanthe, oves, une palme et un bouton), sept ou trois bandes, appareils faux de 1 cm et 0,3° : pas à 1 % près ; dessin
ressemblant de 0,84 à 0,98 (1 = pareil, détails de moins de 7 mm mis à part) ; profondeur de 0,86 à 1,18 fois la vraie. Une minute par corniche.
**Limites connues** : tout le mur éclairé du même côté sur toutes les photos (les formes s'allongent dans le sens du jour) ; un dessin plus fin que 14 par pas ; une frise qui tourne
dans les angles (le motif y est coupé net).
**Essayé et écarté** : régler la COUPE d'une corniche toute seule sur sa clarté (quatre variantes, neuf corniches inventées) : la clarté s'accorde à 1 %, les lignes n'en sont pas mieux
placées (1 à 5 mm avant, 2 à 6 mm après) : plusieurs coupes donnent la même clarté. Ce qui marche : l'œil, avec les courbes (étape 4 ci-dessus).
**Pour comparer un rendu à une photo** : l'affichage de Blender (AgX) resserre les contrastes 2,2 fois plus qu'une photo ordinaire ; une frise juste y paraît plate. Comparer le rendu
LINÉAIRE, développé comme une photo (sRVB), même clarté du mur, même netteté.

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
un ornement unique reproduit à l'identique (son dessin en chiffres n'en donne que l'allure) ; moulures des portes de placard (chantier 84) ; nommer
les lignes sans lecture (essayer chaque famille et garder celle dont les lignes tombent sur celles des photos).
