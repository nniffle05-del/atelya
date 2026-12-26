# Les portes dessinées d'après les photos (décision de NT, 26/12/2026)

**Ce que NT a demandé** (22/12, 18 h 16) : la porte posée par Atelya garde sa place, sa taille et son sens ; elle prend le style de celle du
client (moulures, vitrage, couleur, poignée). **Décision** (26/12, 1 h 27, « Oui ») : Atelya DESSINE chaque porte d'après la photo (façon 1),
les portes d'abord, sur app-004 et au moins un autre logement, jugées sur des images à côté des photos ; les moulures ensuite. La porte
prise dans un catalogue reste une solution de secours, à la main, dans l'atelier. **But : on reconnaît ses portes à côté de la photo.**

## Comment ça marche

1. **La lecture** (moteur/portes_photos.py, `portes.json` dans `..\atelya\lectures-photos\<logement>\`, jamais dans le dépôt : elle décrit les
   serrures d'un vrai logement). Deux passages, sur des images préparées par `outils/lecture_photos/preparer_portes.py` :
   - **le tour**, sur la photo agrandie : quelle porte du plan, les quatre coins de son battant, le côté de ses gonds, sa couleur ;
   - **le dessin**, sur le battant redressé, vu de face, avec une règle de 0 à 100 : panneaux, vitres, rainures, poignée, serrures, encadrement.
     Une moulure blanche sur une porte blanche ne se voit que sur l'image de droite (contraste renforcé).
2. **Le dessin de chaque porte** (moteur/dessin_portes.py) : en parts du battant, compté des gonds vers la poignée et du bas vers le haut ;
   rangé comme une vraie porte (bords alignés, marges égales) ; plusieurs photos accordées. Le champ `dessin_porte` de l'ouverture.
3. **Une porte qu'aucune photo ne montre** : d'abord celle dite « comme » elle, puis le STYLE du logement (ce que montrent le plus de ses
   portes intérieures), puis une porte courante (plate, blanc cassé). Statut « ajoute », source « supposé … ». Une vitre n'est pas prêtée.
   La porte d'entrée supposée est claire : le gris foncé d'avant était faux sur les trois portes d'entrée que l'on voit.
4. **La forme** (moteur/forme_portes.py) : battant en relief, panneaux de 6 sortes, 6 poignées, encadrement plat ou mouluré ; construite dans
   Blender (moteur/blender/portes.py), emportée dans Unreal, ouverte dans le film.

Dans la chaîne : étape « lectures » (les portes à lire sont dites, la chaîne s'arrête), étape « baies » (dessin, puis sens). Un logement déjà
meublé dans l'atelier prend ses portes au passage vers Unreal (`vers_unreal.py`), sans toucher aux meubles.

## Lire les portes d'un logement

    py outils\lecture_photos\preparer_portes.py <logement.json> <cameras-photos.json> <sortie> [photo-03 …]      (le tour : regarder les images, écrire portes.json)
    py outils\lecture_photos\preparer_portes.py redresser <logement.json> <cameras.json> <portes.json> <sortie>    (le dessin : compléter portes.json)
    py outils\lecture_photos\preparer_portes.py controle  <logement.json> <cameras.json> <portes.json> <sortie>    (REGARDER les images ; code 1 = défaut)
    py outils\lecture_photos\poser_portes_lues.py <logement.json> <cameras.json> <portes.json> <copie.json>        (essai : une copie du logement)

À savoir :
- le trait jaune d'une porte tombe souvent à côté d'elle (la place de l'appareil est approchée) : se fier à l'image et au petit plan ;
- lire le battant de FACE d'abord ; un battant très de biais : dire seulement ce qui se voit, et « comme » s'il est du même modèle ;
- battant coupé par le bord de la photo, d'UN côté : « coupee », les coins manquants sont calculés (exact à 0,1 pixel près sur 15 000 cas
  fabriqués ; en vrai, la focale connue à 4 % près donne 4 % d'erreur : une vue entière passe toujours devant) ;
- le blanc se DIT, il ne se mesure pas (un battant ouvert est toujours à l'ombre ou en pleine lumière) ; une autre couleur se mesure à côté
  d'un mur blanc voisin, et reste près du mot ;
- « battants » : 0 seulement si l'on voit les deux bords du passage sans aucune charnière (un battant rabattu laisse voir les siennes).
Appris sur les vraies photos (app-004 et app-005, 26/12) :
- une porte ancienne à grands panneaux a presque toujours une moulure qui DÉPASSE (« grand_cadre ») ; lue « creux », son dessin ne se voyait
  presque plus dans la maquette ;
- la LARGEUR de la moulure se voit de loin et fait reconnaître la porte : la lire (« moulure », en centièmes de la largeur du battant). Sans
  elle : 1,3 cm autour d'un panneau en retrait, 4 cm pour une moulure ancienne. Le relief suit la largeur (1,8 cm de saillie au plus) ;
- le blanc de comparaison se prend dans la même pièce : pris dans le séjour au soleil, à travers la porte ouverte, il faussait la couleur de
  la porte d'entrée ; et dans la MÊME OMBRE, tout contre la porte (voir ci-dessous) ;
- relire la liste des portes photo par photo : une porte vue ouverte ici est parfois fermée, de face, au fond d'une autre photo.

CINQ PORTES SUR SEPT MAL LUES (relecture du 26/12 à 7 h 50, chaque dessin à côté de sa photo). Le dessin était bon, la lecture non. Ce qui a changé :
- une porte GRANDE OUVERTE DANS L'AUTRE PIÈCE se lit facilement « fermée » (chambre d'app-004 : la maquette l'ouvrait dans le séjour, poignée du
  mauvais côté). La consigne dit ce qui la trahit, et Atelya le CONTRÔLE : d'après la perspective des quatre coins, il cherche la façon de placer
  le battant (fermé, ou ouvert d'un des quatre côtés, de 15° à 180°) qui leur ressemble le plus ; si ce que dit la lecture ne va pas, c'est un
  DOUTE « à relire » (affiché par « controle » et dans le bilan de la chaîne), et ce sens n'est pas posé (`dessin_portes.sens_retenu`).
  Essayé sur 2 000 portes fabriquées, appareil faussé exprès (12 cm, 0,8°, focale 2,5 %, coins à 3 pixels) : une porte ouverte lue
  « fermée » est signalée 997 fois sur 1 000, une porte bien lue mise en doute 3 fois sur 1 000 ;
- une porte BLANCHE À L'OMBRE est beige sur la photo (entrées d'app-004 et d'app-002) : ma consigne demandait un blanc « pas à l'ombre », la porte
  sortait donc trop foncée. Le blanc se prend maintenant tout contre la porte, éclairé comme elle ; dite beige, crème ou gris clair mais aussi
  claire que ce blanc, elle est posée blanc cassé, et c'est dit ;
- chercher les CHARNIÈRES sur les deux bords (entrée d'app-001 : trois à droite, la poignée était posée à droite) ; une entrée à LAMES se lit au
  contraste renforcé (app-002) ; un logo qui traverse la porte n'est pas une séparation de panneaux (app-001).

LE SENS D'OUVERTURE SE LIT D'ABORD SUR LE PLAN (26/12, moteur/arcs_du_plan.py). Le plan d'app-004 dessinait l'arc de la porte de la chambre, dans
la chambre ; personne ne le lisait, et le sens avait été déduit d'un rectangle sur une photo (0,43 contre 0,31 : une voix faible). Ordre désormais :
1. le DESSIN du plan (le battant et son arc, cherchés à leur place par Atelya) ; 2. le « battant » que Claude lit sur le plan (champ facultatif de la fiche, `lecture_claude` 0.2.0) ; 3. les gonds vus sur
   les photos (`dessin_portes`) ; 4. les rectangles des photos (`sens_des_portes`) ; 5. vers la plus petite pièce.
Un plan lu aujourd'hui arrive à l'écran avec l'arc de chaque porte, plein, posé sur celui du plan : la personne le retourne si besoin. Un logement
lu avant : `py outils\lecture_claude\sens_du_plan.py <dossier de lecture> --planche planche.png` (REGARDER la planche), puis `--sortie copie.json`.

ESSAYÉ SUR DE VRAIS PLANS, LA PREMIÈRE VERSION SE TROMPAIT (26/12, 5 logements de travail et 20 plans d'entraînement, 238 portes, jugées à l'œil,
jamais les examens). Sur les plans fabriqués : aucune faute. Sur les vrais : une porte sur huit fausse. Leçon : les plans fabriqués ne montraient
que NOTRE façon de dessiner une porte. Ce que les vrais montrent en plus : deux demi-arcs (porte double), un battant de biais à 45° sans arc, une
flèche, la ligne de marche d'un escalier tournant, un placard coulissant, des traits très pâles, un texte sur l'arc, des hachures au sol.
La deuxième version les connaissait (un trait ISOLÉ, pas seulement de l'encre) : une seule faute sur les vrais plans au lieu de quinze, mais
elle se taisait pour 127 portes dessinées, dont 66 que la première lisait (presque toutes des arcs bien nets). Cause, lue dans les nombres du banc : vue de l'autre
montant, la corde d'un arc passait pour un battant de biais, presque aussi fort que l'arc lui-même (0,85 à 0,97 des deux côtés), donc aucun ne
l'emportait. Troisième version (moteur/arcs_du_plan.py) : un battant de biais doit être DROIT (sa flèche est mesurée) ; la porte est cherchée
jusqu'à 15 cm de la place lue (une lecture se trompe souvent de 10 cm) ; un petit plan est agrandi, un trait épais accepté ; une porte de
placard est lue comme une autre. Plans fabriqués : une faute sur 2 882 portes, 95 à 98 % des arcs lus, même 15 cm à côté. Toute nouvelle version
passe d'abord sur le BANC des vrais plans, sur le PC : `py outils\lecture_claude\banc_sens_du_plan.py ..\atelya\b2\portes\sens-du-plan\verite
--reference <banc précédent>`. LEÇON : demander au banc les NOMBRES (`indices`) des portes ratées avant de toucher un seuil ; ici, aucun seuil
n'était en cause.
Troisième version sur les 238 vraies portes : 134 justes, 2 fausses (deux escaliers tournants), 66 muettes. Quatrième version : les arcs en
pointillé se referment, un arc dont l'intérieur porte des marches en éventail n'est pas une porte, et le seuil monte (note 0,65, arc 0,60). Sur des
plans fabriqués petits et en pointillé, 8 fausses au lieu de 64. Sur les 238 vraies portes, ses seuils plus sévères perdaient 2 réponses justes ;
avec ceux de la troisième version (note 0,55, arc 0,50) : 137 justes, 1 double lue simple, 2 fausses, 63 muettes. C'EST CELLE QUI EST EN SERVICE
(26/12/2026) ; ses seuils ne se règlent plus sur ce banc, qui a déjà servi à choisir.
Pas encore fait : écrire sur la porte le NOMBRE de battants que le plan montre (le dessin le lit, le format n'a pas de place pour lui).

LE TRAJET DE LA CAMÉRA DÉPEND DU SENS DES PORTES (26/12, moteur/cinema/planificateur.py, trajectoire.py, promeneur.py). La porte de la chambre
d'app-004 remise dans son vrai sens, le vol perdait 4 points : le chemin ne tournait plus que de 117° au cœur du séjour (un arrêt demandait 120°),
la caméra n'y entrait plus et frôlait le montant. Corrigé pour tous : chaque ordre de visite est aussi essayé avec un arrêt dès 60° de virage
(`VIRAGE_DEG`), la courbe garde 27 cm du montant d'une porte (`MONTANT_M`), et le meilleur vol est essayé aussi avec la courbe d'avant ; le
contrôleur garde la meilleure note. Mesuré sur 73 logements (6 de travail, 20 d'entraînement, et leurs copies aux portes ouvertes au hasard) :
+1,9 point en moyenne, 42 mieux, 1 moins bien (-1,2) ; portes frôlées 49 -> 14 s. Le calcul du trajet prend une fois et demie plus de temps.

Essai du 26/12 sur quatre fausses photos d'un logement fabriqué, appareil faussé exprès (25 cm, 1,5°, focale 4 %) : panneaux et poignées
retrouvés à 1 % près, gonds et sens justes, crème trop clair de 5 %.

## Limites connues

- Portes de PLACARD : comme avant (chantier 84). Un placard que le plan n'appelle que « Pl. » est reconnu à son identifiant (« placard_2 »),
  sinon sa porte prenait le dessin d'une porte de chambre (app-005, 26/12). Charnières non dessinées. Deux faces de couleurs différentes : possible à la main
  (`couleur_autre_face`), pas lue.
- Le juge (`note_d_ensemble.battants_ouverts`) ne connaît pas les portes à deux battants (il attend un vantail de toute la largeur).
- Un sens lu sur les photos ouvre la porte d'équerre même si un meuble posé à la main est dans sa course : à regarder sur les images.
  Ouverte « en grand » dans le film, elle s'arrête avant les meubles et avant le mur, poignée comprise (`navigation.POIGNEE_DEPASSE_M`). Là où
  seule la poignée touche, la porte se referme de 5° en 5° : passer d'un coup à 90° changeait l'ordre de visite d'app-001 (77,1 → 75,0).
- Verre dépoli, partie vitrée au-dessus, deux battants : essayés sur des portes fabriquées, jamais vus sur les photos des cinq logements.
