# Les chantiers d'Atelya : LA liste (ouverte le 4/12/2026)

Règles (CLAUDE.md § 000) : on travaille le HAUT de la liste ; tout reste, défaut vu ou idée entre ici en UNE ligne, dans le même
tour ; un chantier qui n'a pas fait monter la note d'ensemble en 2 jours est ARRÊTÉ et noté ; un changement n'est gardé que si
la note d'ensemble monte sans recul d'une famille. États : À FAIRE, EN COURS, FAIT (date, gain mesuré), ARRÊTÉ (date, pourquoi),
GELÉ (pas avant la version 1).

**Cible depuis le 6/12/2026 : LA NOUVELLE CHAÎNE (décision de NT ; ses mots : `memoire/nouvelle-chaine-2026-12-06.md`)** :
Atelya fait SEUL et JUSTE la STRUCTURE (tout ce qui n'est pas meuble) et pose des MEUBLES DE BASE (bonne sorte, bonne place,
bonnes dimensions) ; les VRAIS meubles sont posés À LA MAIN dans « l'atelier des meubles » (Blender, outil simple à faire) ;
puis Unreal, le film, et une vérification humaine du film. **Le travail à faire est au § 0 ci-dessous ; les sections A à F
restent pour l'histoire et les restes.** Le film revient quand un premier logement a été fini à la main et jugé bon par NT.
(Cible d'avant, du 4/12, REMPLACÉE : « meubles du même genre par Atelya seul », seuil 75 / 65 pour le film.)

**RÉFÉRENCE AU 6/12 : essai n6 = 64,5/100** (juge 0.5.0, chaîne seule, réglages par défaut ; photo recollée et cuisine neuve
en service) : app-001 66,2 ; app-002 66,9 ; app-004 72,8 ; app-005 63,3 ; app-006 53,1. n2b → n6 : +0,4, aucune famille en
recul (cuisine +1,9). Le juge 0.5.0 note encore la ressemblance des meubles : à remplacer (chantier 40).

**Référence d'avant : 64,0/100** (essai **n2b**, 4/12/2026, juge **0.5.0**, chaîne seule, réglages par défaut) :
app-001 65,7 ; app-002 66,7 ; app-004 72,3 ; app-005 63,1 ; app-006 52,3. (Avant le 9a restreint : n1 = 63,3 : app-001
65,8 ; app-002 66,9 ; app-004 72,2 ; app-005 61,9 ; app-006 49,5.) Points perdus de n2b : 36,0 = absent 8,7 ; en trop 1,1 ;
mal placé 4,8 ; couleur 3,6 ; forme 12,5 ; fond 5,3 (le tableau ci-dessous est celui de n1). Refaire : `bash pc/semaine/nuit.sh <essai> <essai
d'avant>` (tout, ~1 h 15) ou `bash pc/semaine/nuit_depuis.sh <essai> <essai source> <étape>` (depuis une étape, ~40 min).
**La note est répétable à 0,1 point près** (mesuré le 4/12 : les maquettes d'app-005 et d'app-006 rendues et notées deux fois : 61,9 et 61,9 ; 49,5 et 49,5 ; la chaîne elle-même redonne les mêmes meubles aux mêmes places). Un écart de 0,3 point est donc un vrai écart ; `note_d_ensemble.py comparer <A> <B>` écrit le VERDICT (monte ou non, familles en recul).
On ne compare jamais deux notes de juges différents. Histoire des chiffres du 4/12, pour ne pas s'y perdre : jour16 a valu 54,6
(juge 0.2), 58,6 (0.3), 62,8 (0.4) puis 63,9 (0.5) ; MAIS jour16 n'était pas « la chaîne par défaut » : il avait été lancé le
3/12 avec deux essais allumés (meubles fabriqués d'après photo sur app-001 et app-002 ; photo recollée sur les cuisines).
La première nuit n1 a d'abord donné 60,9 à cause d'une erreur de l'outil (images rendues sans l'éclairage « jour voilé ») :
corrigée, images refaites.

**Où partent les 36,7 points perdus** (n1, moyenne des cinq logements ; tableau écrit à chaque note dans `note\bilan.txt`) :

| Famille | Total | absent | en trop | mal placé | couleur | forme (ressemblance) | fond |
|---|---|---|---|---|---|---|---|
| Meubles | 14,6 | 2,8 | 0,4 | 1,7 | 2,0 | **7,6** | |
| Accrochés (luminaires, tableaux, miroirs, télévisions) | 5,0 | 1,9 | 0,1 | 0,7 | 0,5 | 1,7 | |
| Ouvertures (fenêtres, portes, rideaux) | 4,4 | 2,3 | | 1,7 | 0,4 | | |
| Cuisine | 4,1 | 1,5 | 0,2 | 0,4 | 0,4 | 1,7 | |
| Murs | 3,4 | | | | | | 3,4 |
| Sol | 2,2 | | | | | | 2,2 |
| Décor (tapis, plantes, cheminée, radiateurs) | 2,1 | 1,1 | 0,1 | 0,1 | 0,1 | 0,7 | |
| Salle d'eau | 0,9 | 0,4 | 0,1 | 0,1 | | 0,2 | |
| **Total** | **36,7** | **10,1** | **0,9** | **4,7** | **3,5** | **11,9** | **5,7** |

**Ce que la note dit déjà des essais éteints** (jour16, essais allumés, contre n1, par défaut ; même juge) : +0,6 point
d'ensemble ; la cuisine monte sur les CINQ logements (+0,9 à +3,1 dans sa famille : façades à la matière de la photo) ; les
meubles d'app-001 montent de 2,8 (meubles fabriqués). À trancher au chantier 3, une fois le bruit de la note connu.
Les pires photos : app-006 02 (20), app-005 09 (35), app-002 08 (40), app-005 08 (40), app-001 10 (48).
Planches annotées : `<essai>/note/planche-<logement>.jpg` (`outils/atelya/planche_de_la_note.py`).
Les pires objets côte à côte, photo | maquette : `<essai>/note/pires-formes.jpg` et `pires-absents.jpg` (`outils/atelya/pires_objets.py`).

**Ce que ces planches montrent (4/12, regardées une à une ; à relire avant de choisir un chantier)** :
- *Absents (100)* : (a) une vingtaine d'objets LUS puis JETÉS par la chaîne, chacun vu sur 1 à 4 photos : « retiré » par le zéro
  collision (télévision d'app-005 : 4 photos ; chevets d'app-004 ; fauteuils, caisson, étagère, tableau, meubles hauts de cuisine)
  ou « non posé » (les deux cheminées d'app-006, radiateurs d'app-002 et 005, évier et micro-ondes d'app-006) ; (b) appareils mal
  placés (app-006 photos 02 et 04 : la maquette regarde ailleurs) ; (c) petits objets jamais posés (lampes, tableaux, tabourets) ;
  (d) DEUX ERREURS DU JUGE : un rideau lu pan par pan (gauche, droite) face à UN rideau par fenêtre dans la maquette (un pan sur
  deux « absent », l'autre « mal placé ») ; une porte lue = son VANTAIL ouvert près de l'appareil, que le juge ne connaît pas (7).
- *Forme (11,4 points)* : la ressemblance vaut 0 quand le meuble de la maquette ne ressemble pas plus à celui de la photo qu'un
  meuble quelconque de la même sorte (109 objets sur 420). Trois causes mêlées : meuble du même genre mais d'un autre style
  (chaises, tables, lits nus, tables basses : le gros) ; vue bouchée (réfrigérateur d'app-002 photo 08, cloison bleue d'app-001
  photo 03, bloc saumon d'app-006 photo 03 : une commode peinte d'après un livre rouge posé devant) ; sorte fausse (bibliothèque
  ronde, radiateur plat pour un radiateur en fonte). En version 1 (« du même genre ») ce poste ne se regagne qu'en partie.

## 0. LA NOUVELLE CHAÎNE (6/12/2026) : l'ordre de travail

**Où partent les 35,5 points perdus de n6, relus pour la nouvelle chaîne** (moyenne des cinq logements) :

| Qui s'en charge désormais | Points perdus | Détail |
|---|---|---|
| **La main** (atelier des meubles) | 15,2 | forme 12,1 ; couleur des meubles et objets 3,1 |
| **Atelya : la structure** | 9,7 | ouvertures (fenêtres, portes, rideaux) 4,5 dont absentes 2,3 et mal placées 1,7 ; murs 3,1 ; sol 2,1 |
| **Atelya : les meubles de base** (présents, à leur place) | 10,6 | absents 6,4 ; mal placés 3,1 ; en trop 1,1 |

**Les familles de la structure, sur 100, par logement (n6)** : la structure n'est PAS encore « parfaite ».

| | app-001 | app-002 | app-004 | app-005 | app-006 |
|---|---|---|---|---|---|
| Ouvertures | 73,7 | 66,9 | 79,5 | 78,2 | 55,5 |
| Sol | 66,3 | 54,9 | 44,0 | 46,4 | 45,4 |
| Murs | 85,7 | 80,2 | 86,2 | 61,3 | 66,7 |

Ouvertures lues → présentes : app-001 20/23 ; app-002 16/20 ; app-004 19/20 ; app-005 28/31 ; app-006 9/12.

**L'ORDRE (décidé avec NT le 6/12 au soir) : LA BASE D'ABORD, les meubles et l'atelier ENSUITE.** « La base » = volumes,
murs (couleur, plinthes, moulures, habillage), sols (matière, SENS du parquet, couleur), fenêtres et portes-fenêtres (sorte,
place, hauteur, largeur, rideaux), vue par les fenêtres. **Elle se juge VIDE** : la maquette sans aucun meuble, vue depuis chaque
photo, à côté de la photo (`note_d_ensemble.py base <essai>` → `<essai>\base\`). **C'est NT qui dit « la base de ce logement
est bonne »** ; la note ne sert qu'à avancer entre deux de ses regards. **Pas de vérification humaine séparée de la base** (NT) :
ce qui en resterait faux se corrige dans l'atelier, en même temps que les meubles (l'atelier devra donc savoir corriger la base).

| n° | Chantier | Fini quand | État |
|---|---|---|---|
| 39 | **L'état des lieux de la base** : la base vide des cinq logements à côté des photos, regardée image par image ; la liste de ce qui est faux, par logement | la liste est écrite ici et montrée à NT | FAIT (6/12 : liste ci-dessous ; montrée à NT ; ATTEND ce qu'il en dit) |
| 40 | **La note de la base** (juge 0.6) : fenêtres (sorte, place, taille), rideaux, sol (couleur, SENS des lames, motif), murs (couleur, habillage), plinthes, moulures ; jugée sur la base vide. Les meubles n'y comptent plus que pour « présent, place, taille », à part | n6 renoté ; la note penche comme NT sur la base | À FAIRE (après 39 : d'après ce que les images montrent) ; ne pas compter comme sol un tapis ou du linge de la photo. **7/12 7 h 04, ESSAI DE MESURE** : le juge actuel lancé sur la base vide (`noter --rendus …/base-vide/rendus --fiches …/base-vide/fiche.json --sans-oeil`) : sol n6→n12 app-001 +2,0 ; 002 −1,2 ; 004 +2,1 ; 005 +2,3 ; 006 +8,2. MAIS la couleur du sol prise SUR LA PHOTO par la seule géométrie est fausse sur une dizaine de photos sur 32 (linge de lit, tapis, meubles blancs non encadrés : app-002 photos 03, 10, 14 ; app-004 04, 07 ; app-005 01, 02) : ces photos décident du signe. VOIE PROPOSÉE : la lecture désigne sur chaque photo un rectangle de SOL NU (hors reflets, hors ombres) ; la couleur du sol de la photo est mesurée dans ses pixels (plus de couleur estimée à l'œil), le juge de la base et le réglage des sols s'en servent tous les deux **7/12, 8 h 45 : VOIE ESSAYÉE ET ÉCARTÉE.** Rectangle de sol nu désigné à la main sur 13 photos (app-005, app-006), couleur prise dans ses pixels : le MÊME parquet du séjour d'app-005 sort de [130, 108, 87] à [242, 229, 207] selon la photo (contre-jour, reflets, ombre), les tomettes d'app-006 sortent presque blanches : la lumière de chaque photo pèse plus que la différence entre deux sols. La couleur dite par la lecture « hors reflets et ombres » (une seule par sol) reste la meilleure cible ; le rectangle ne servirait qu'à dire OÙ est le sol nu (pour ne pas juger un tapis), pas sa couleur. Rien n'a été écrit dans le code |
| 41 | **Fenêtres, portes-fenêtres, portes, rideaux, vue** : aucune ouverture lue absente ; sorte, place, hauteur, largeur justes | NT dit bon sur les cinq logements | **EN COURS depuis le 7/12, 7 h 40 : NT a donné son accord pour passer aux fenêtres (« Tu as mon accord »), les restes des sols se corrigent au fil de l'eau** (4,5 points ; app-006 55,5). **FENÊTRES OUVERTES (demande de NT, 7/12, « Vas y ») : une fenêtre que la photo montre ouverte est ouverte dans la maquette** (« cela rajoute le même charme » ; vu sur app-005, photos 01 à 04) : (1) la lecture dit pour chaque fenêtre si elle est ouverte ; (2) la maquette pose les battants ouverts vers l'intérieur, comme pour les portes ; (3) photos en désaccord : ouverte dès qu'une photo la montre ouverte ; (4) zéro collision (règle 22) : un battant ouvert ne touche ni meuble ni rideau, sinon la fenêtre reste fermée ; refermable à la main dans l'atelier ; (5) la vue par la fenêtre se voit alors sans vitre : la regarder de près. **FAIT SUR ESSAI le 7/12, 8 h 01 (branche `fenetres`, commit eb5e99e, pas encore dans la chaîne en service : entre dans n14)** : lecture des vitrages 0.4 (« ouverte »), `Ouverture.ouverte`, battants ouverts dans `moteur/habillage._battants_ouverts`, rideaux écartés (`pans_rideaux.devant_une_fenetre_ouverte`), battants = obstacles dans `moteur/collisions` (fenêtre refermée plutôt que meuble retiré) ; app-005 O10, O11, O12 dites ouvertes, essai en image bon (`..\atelya\b2\semaine\essai-fenetres`, à supprimer). Ajouté à 8 h 10 (commit 23f8110) : app-006, les deux portes-fenêtres de la salle à manger (O13, O14) dites ouvertes ; un battant de plus d'un mètre n'existe pas (dessin incomplet : la fenêtre reste fermée) ; une fenêtre mal vue peut être dite « comme » une autre (O14 comme O13) et prend son dessin. Restes : (la pose « trop près de la face intérieure des murs épais », notée le 7/12 au matin, est RETIRÉE : vérifié sur la photo 02 d'app-005, les fenêtres y sont bien au nu intérieur, l'épaisseur du mur est dehors, avec les volets) ; **LARGEUR : chantier 50** ; une baie COULISSANTE ouverte (app-002, photo 05) n'est pas ouverte dans la maquette (pas de battant : à faire avec la sorte « coulissante ») ; **hauteur des fenêtres : 13 sur 35 mesurées sur photo, 22 à la hauteur par défaut** (la lecture ne dit pas le pied et le haut de leur mur ; cuisine d'app-006 relue : le défaut y est juste à 10 cm près) : relire seulement celles que les planches montrent fausses. **Fait le 7/12, 8 h 28 (dans n14)** : relues app-002 O9 et O14 (seuil 17 à 20 cm), app-001 O7 (1,19 à 2,99 m), app-005 O8 (0,35 à 2,39 m, « sol et relief ») ; cuisine d'app-002 déjà juste. DOUTE gardé : app-005 O9 (douche) : lignes 0,96 à 2,21 m, relief 1,62 à 2,55 m (paroi vitrée, pied du mur caché par un banc) : rien changé, lecture retirée. Les 10 fenêtres lues « sans baie du plan » sont toutes des baies qui existent (appareil mal placé ou seuil de rayons) : aucune baie absente des plans (battants trop avancés) ; zones blanches de la vue mieux visibles sans vitre ; battants à faire contourner par la caméra quand le film reviendra ; relire les autres logements pour dire leurs fenêtres ouvertes. **ÉTAT DES LIEUX des fenêtres lues (n12, 48 lues)** : 10 ne trouvent AUCUNE baie du plan (app-001 photos 02 et 12 ; app-002 photo 05, baie coulissante ; app-004 photo 04 ; app-005 photos 06 et 08 ; app-006 photo 03 et deux sur la photo 04) : à regarder une à une (fenêtre d'une autre pièce vue par une porte, appareil mal placé, ou vraie baie absente du plan) ; les « portes-fenêtres » lues sur des « fenêtres » du plan (app-004 O5, O6, O7 ; app-005 O10 à O12) ont en fait un seuil de 30 à 40 cm bien posé : pas un défaut visible |
| 42 | **Sols** (ex-14) : couleur de chaque sol contre sa photo, SENS du parquet (« très important », NT), petits motifs (hexagones d'app-004) | NT dit bon sur les cinq logements | EN COURS depuis le 6/12 (2,1 points ; quatre logements sous 55). n8 (sans réglage du film) 64,4 RÉFUTÉ ; images plus vives RÉFUTÉ ; n9 (facteur par parquet, photo contre image Blender) 64,6, sol +3,0, pas gardé (cible piégée par les pixels des photos). 7/12 1 h 14 : NOUVELLE VOIE EN MESURE (n10) = couleur du sol DITE PAR LA LECTURE, atteinte à l'image dans la maquette vide, par parquet (`moteur/calibrage_sols.py`, `outils/atelya/regler_sols.py`). Ensuite : pièces sans sol (cause 2), matière des carrelages (3), veinage (4) ; alléger le réglage (~6 min par logement : ne changer que la teinte au lieu de reconstruire) **7/12 4 h 14 : n10 = 64,6 (sol +2,3), n11 = 64,5 (sol +2,7 ; recul « salle d'eau » : app-002 orangée, voir 48).** n11 = n10 + balance prudente + SOLS DITS par la lecture (`moteur/sols_dits.py` : parquet des pièces de vie dans les entrées, dégagements, placards ; carrelages dessinés d'après la lecture : hexagones d'app-004, cuisine et salle d'eau d'app-002). Le juge 0.5.0 ne voit pas ces sols (trop peu de sol sur ces photos) et se trompe sur d'autres (tapis, dessus-de-lit) : c'est le regard de NT sur les planches de la base vide qui tranche. **7/12 5 h 58 : n12 = 64,7 (sol +4,4 contre n6 ; reculs dits par le juge : salle d'eau −1,7, murs −0,7, non vus à l'image).** PLANCHES POUR NT : `..\atelya\b2\semaine\n12\base-avant-apres\` ; ATTEND SON REGARD. Restes vus : chambre 1 d'app-001 trop rouge-orangé ; tomettes de la maison trop petites et trop régulières ; veinage (cause 4) ; pièces d'eau sans photo ; alléger le réglage. **7/12 6 h 39 : LAMES EN « DAMIER »** (nuance mesurée gonflée par les reflets : 0,16 à 0,19 sur app-001 chambres, app-002, app-004 séjour) : nuance PLAFONNÉE à 0,08 (`moteur/parquet_sur_mesure.BORNES`), essayé sur les trois logements (base vide à 50 %), plus proche des photos ; n13 EN COURS (depuis « sols » de n12), planches à refaire contre n6. SENS DES LAMES contrôlé à l'œil : pas d'erreur vue sur app-001, 002 (photos 01–04, 13–15), 004 (01–04), 006 ; restent app-005 et le reste de 002 / 004. Restes ajoutés : chambre 1 d'app-001 rougie par ses rideaux bruns (beiges sur la photo) ; LAMES NON MESURÉES dans app-005 et app-006 (parquet clair : tout est supposé, 9 × 70 cm, alors que les photos d'app-005 montrent des lames larges et longues) : faire dire à la lecture si les lames sont étroites, moyennes ou larges ; séjour d'app-004 : 10,5 cm mesurés, à contrôler sur la photo ; une mesure de nuance qui résiste aux reflets (médiane au lieu d'écart type) rendrait le plafond inutile. **REGARD DE NT sur n12 (7/12, 7 h 22) : « c'était déjà beaucoup mieux, par contre […] encore un peu de mal avec le carrelage, comme sur la salle de bain de l'app 001 »** (pas encore « bon »). Salle d'eau d'app-001, vu sur la planche : (a) toute l'image tire sur le bleu (sol lu [158,148,137] gris chaud, rendu [135,147,146]) ; (b) carreaux tous de la même couleur alors que la photo mêle blanc, beige et gris ; (c) carreaux un peu rectangulaires (8 × 12 cm) pour des carrés ; (d) faïence beige à motifs rendue blanche unie (chantier 43). NT demande si la base manque de sols : NON pour les carrelages unis (ils sont DESSINÉS d'après la photo, pas pris au catalogue) ; OUI plus tard pour les carreaux à motifs, marbres, terrazzo (matières CC0 à proposer avec la liste, la taille et la licence, au moment des habillages de murs) |
| 43 | **Murs, plinthes, moulures, habillages** (ex-15) : couleurs restantes ; cloisons et placards bâtis absents du plan ; habillages LUS mais pas encore posés (boiserie, papier peint, brique, pierre, miroir : `moteur/murs_photos.py`) | NT dit bon sur les cinq logements | À FAIRE (3,1 points ; app-005 61,3) |
| 44 | **Le bâti qui n'est pas sur le plan** (NT, 6/12 : dans la base) : cheminées, placards et bibliothèques encastrés, radiateurs, marches, poutres ; lus sur les photos, posés par Atelya | NT dit bon sur les cinq logements | À FAIRE (après 42 et 41) |
| — | **ENSUITE SEULEMENT, quand NT a dit que la base est bonne** | | |
| 45 | **Meubles de base présents et à leur place** (ex-9, 9d, 11) : aucun meuble lu jeté ; appareils des photos bien placés ; taille mesurée | ≥ 95 % des meubles lus présents | ATTEND la base (9d : écrit, testé, PAS mesuré, gardé sur la branche `chantier-9d` ; 11 : branche `chantier-11`) |
| 47 | **Test Blender en échec** : `tests/test_blender.py::test_meubles_sur_mesure_poses_tournes_et_mesures` (une porte de meuble haut de cuisine, « Porte_haut_t_av2 », n'est plus trouvée) et `tests/test_ecran_verification.py::test_calculs_de_l_ecran_dans_edge` (« Edge n'a rien rendu » ; à relancer PC au repos) ; vus le 7/12 sur 1 411 tests, sans rapport avec les sols | tests verts | À FAIRE (petit) |
| 48 | **Lumière des pièces sans fenêtre, et image réglée sur trop peu de blanc.** TROUVÉ et CORRIGÉ le 7/12 (fusionné 4 h 48, d384afb) : (a) de jour, le plafonnier des pièces sans fenêtre éclairait en blanc CHAUD et 4 à 16 fois PLUS FORT que le jour des autres pièces (salle d'eau d'app-002 orangée, cuisine vue depuis l'entrée = trou noir) → blanc neutre, six fois moins fort ; (b) quand on voit moins de 20 % de mur blanc (salle d'eau vide d'app-001 : le seul mur blanc est à contre-jour, exposition au maximum, rouge délavé en rose), l'exposition et le blanc se règlent aussi sur l'image entière. Essayé en petit sur app-001 et 002 : bon ; RESTE : faïence d'app-001 encore un peu bleutée | NT dit bon sur les salles d'eau et les entrées vides | FAIT dans n12 (vu sur les planches : salle d'eau d'app-002 beige gris, cuisine visible depuis l'entrée, mur rouge d'app-001 rouge) ; ATTEND le regard de NT ; QUAND LE FILM REVIENDRA : porter dans Unreal (`moteur/photographe.py`, force des lampes de jour) la règle de l'image entière et les lampes de jour ÷ 6, qui ne sont faites que dans Blender |
| 49 | **Base vide : vue NOIRE** (app-005 photo 09, depuis n6). CAUSE TROUVÉE (7/12, 3 h 30) : la porte entrée / séjour est ouverte et son battant passe à 40 cm DEVANT l'appareil (la règle ne refermait la porte que sous 30 cm) : l'image ne montre que le dos du battant ; l'image meublée est bonne par hasard (appareil déplacé de 20 cm hors d'un radiateur, donc à 26 cm du battant) | aucune vue noire sur les planches de la base | FAIT dans n12 (l'image montre le séjour) ; RESTE : cet appareil n'est pas à la place de la photo (prise depuis l'entrée) : une porte dont le battant ouvert bouche plus du tiers de ce que l'appareil regarde, à moins de 1,2 m, reste fermée ; sur les cinq logements cela ne change QUE cette vue (aucune image meublée) ; et le réglage des sols n'utilise plus une image dont l'exposition est au bout de sa course |
| 50 | **Fenêtres plus LARGES sur le plan que sur les photos** (vu le 7/12, 8 h 40, séjour d'app-005) : le plan d'agence, sans cotes, dessine la fenêtre du milieu à 1,83 m et les deux autres à 1,21 m ; les photos 02 et 04 les montrent toutes les trois pareilles, d'environ 1 m (mesures de la chaîne, baie vue entière : 1,09 et 0,92 m pour celle du milieu ; 0,89 et 0,89 m pour celle de gauche). Dans la maquette la fenêtre du milieu est donc presque 2 fois trop large et les trumeaux trop étroits. La règle actuelle (accord de NT du 20/11) ne permet que d'ÉLARGIR une fenêtre d'après les photos, jamais de la rétrécir (« le plan fait foi »). Proposition : rétrécir seulement quand AU MOINS DEUX photos voient la baie entière, sont d'accord entre elles à 25 cm près et la voient plus étroite d'au moins 30 cm, en gardant son milieu ; sur les cinq logements cela ne toucherait aujourd'hui que ces fenêtres d'app-005 (les autres mesures « plus étroites » ne viennent que d'UNE photo et sont trop peu sûres : 0,30 m, 0,45 m). | la fenêtre du milieu d'app-005 à la largeur de la photo, aucune autre fenêtre abîmée | **ACCORD DE NT (« Ok », 7/12, 8 h 46). ÉCRIT ET TESTÉ sur la branche `fenetres` (c2dc3b5, `largeur_baies.retrecir`, avec la règle de la « jumelle ») : sur les mesures de n13, seules O10, O11, O12 d'app-005 changent (1,83 → 1,01 m ; 1,21 → 0,89 m deux fois). À MESURER dans le prochain essai (n15, depuis « baies »)** |
| 51 | **Toute l'image de la maquette est plus GRISE que les photos** (mesuré le 7/12, 10 h 30, sur les 52 photos et la base vide de n14) : la clarté des trois quarts les plus clairs de l'image vaut 178 sur 255 dans la maquette (à peu près partout : c'est la clarté visée pour les murs blancs, `clarte_murs` 0,55 de `moteur/eclairages.py`, réglée le jour de B2-4) contre 200 de médiane sur les photos (165 à 234 ; app-005 et app-006 : 210 à 234). D'où des murs gris clair là où la photo a des murs blancs, et des sols qui paraissent plus sombres que sur la photo alors que leur rapport au mur est juste (app-005 photo 02 : sol / mur 0,90 sur la photo, 0,89 dans la maquette). Autre biais vu : la couleur de sol DITE par la lecture est trop sombre pour app-001 ([160, 104, 52] dit ; [180, 123, 74] mesuré sur la photo 07, éclairée également). ESSAI À FAIRE (n16, après n15) : monter la clarté visée des murs de jour pour qu'ils sortent vers 200, refaire depuis « sols » (le réglage des sols suit), garder si les familles « murs » et « sol » montent et si c'est mieux à l'œil ; relire ensuite les couleurs de sol dites trop sombres. | murs blancs aussi clairs que sur les photos ; note des murs et des sols en hausse | À FAIRE (essai n16) |
| 46 | **Cuisine et salle de bains** : dans la base ou à la main ? | à trancher avec NT | À DEMANDER |
| 50 | **L'atelier dans Blender** (étape humaine NOUVELLE, la seule après le plan) : vrais meubles ET corrections de la base ; maquette rangée ; panneau « Atelya » en français, peu de boutons ; chaque geste gardé | NT finit un logement à la main, chronomètre en main, sans aide | ATTEND la base |
| 51 | **L'écran de vérification du plan, plus intuitif** (demande de NT du 6/12 : « même celles qu'on a déjà faites ») | NT vérifie un plan seul, sans explication | À FAIRE (lui demander ce qui le gêne) |
| 52 | **La vérification du film** (étape humaine NOUVELLE) | NT valide ou renvoie un film en quelques clics | quand le film revient |
| 53 | **Le retour du film** (Unreal) sur le premier logement fini à la main | | ATTEND 50 et le mot de NT (§ 00) ; au retour : régler la couleur des sols dans Unreal sur la même cible lue (`sol.couleur`), l'ancien réglage d'après le film est retiré |

**ÉTAT DES LIEUX DE LA BASE (chantier 39, 6/12/2026 au soir : les 52 planches « photo | base vide » de n6 regardées une à
une ; `..\atelya\b2\semaine\n6\base\`). Ce qui est FAUX, du plus répandu au moins répandu :**

1. **SOLS, le plus faux.** (a) *Couleur du parquet* fausse dans la majorité des pièces, et DIFFÉRENTE d'une pièce à l'autre
   d'un même logement alors que le vrai parquet est le même partout : trop pâle (app-006 tout le rez-de-chaussée : blond pour
   un chêne brun ; app-004 chambre ; app-002 chambre 2), trop rouge ou rosé (app-001 chambres ; app-005 chambre), brun violacé
   (app-002 chambre 1). (b) *Veinage* artificiel (grosses veines, lames en damier de teintes). (c) *Carrelages* faux : app-004
   cuisine et salle de bains (beige à cabochons pour du gris clair et des hexagones blancs), app-006 cuisine (gris pour des
   tomettes rouge-brun), app-002 cuisine (rosé pour du gris clair) et salle d'eau (cabochons), app-001 salle de bains.
   (d) JUSTE : les chevrons là où il y en a (app-001 séjour et salle à manger, app-004 chambre) ; le sens des lames paraît
   bon sur les vues regardées (à mesurer).
2. **FENÊTRES : la SORTE est souvent fausse.** Des PORTES-FENÊTRES (vitrage jusqu'au sol) sont faites en fenêtres sur un
   muret : app-002 baies coulissantes du séjour et de la chambre 1 ; app-005 les trois portes-fenêtres du séjour (faites en
   châssis fixes à traverse) et celle de la chambre ; app-004 salle de bains (et sans son garde-corps). JUSTE : app-004
   séjour et chambre (fenêtres, garde-corps en fer, rideaux, vue), app-001 ; la vue dehors est là presque partout.
3. **MURS.** Couleurs fortes : justes pour le mur gris de l'entrée d'app-001 et le mur vert sombre de la chambre d'app-005 ;
   trop pâles pour le rouge de la salle de bains d'app-001 (rose) et le bleu pétrole de la salle d'eau d'app-005 (bleu
   clair, plafond bleu oublié) ; ABSENTES pour la cloison bleue d'app-001 (blanche), le mur saumon du salon d'app-006, le
   mur gris à relief de la salle de bains d'app-004. Carrelages de mur : crédences justes (app-001, app-004) ; faux dans
   la cuisine d'app-002 (mur entier carrelé au lieu de la seule crédence) et la salle de bains d'app-001 (blanc uni pour un
   beige à motif). Moulures de plafond : justes là où il y en a (app-002, app-004).
4. **PORTES.** app-002 : deux portes gris anthracite dans le séjour (fausses) et la porte d'entrée acajou faite grise ;
   des battants ouverts devant l'appareil bouchent la vue (app-002 photos 02, 03, 06).
5. **CE QUI EST BÂTI MAIS PAS SUR LE PLAN (absent partout ; NT, 6/12 : OUI, cela fait partie de la base → chantier 44)** : cheminées (app-004,
   app-005, app-006), placards et bibliothèques encastrés (app-001 chambre, app-002 entrée et chambre, app-004 niches),
   radiateurs, les deux marches du salon d'app-006, les poutres du plafond d'app-001.
6. **APPAREILS MAL PLACÉS (la vue ne montre pas la pièce)** : app-005 photo 09 (image NOIRE), app-006 photo 02, app-002
   photos 12 et 13 (salle d'eau), app-004 photo 06, app-005 photo 08.

**Arrêtés par la décision du 6/12** (ne plus y travailler) : 10 (forme des meubles : passée à la main), 16 (faces cachées des
meubles), 17 (petits objets : à la main), la part « ressemblance » de 12 et 13, les meubles fabriqués d'après la photo.
**Restent ouverts** : 20 (API de Claude : attend l'accord écrit de NT), 21, 30 (examen sur app-007 : après 40, avec la nouvelle note).

## A. Les fondations (d'abord : sans elles on ne sait pas si on avance)

| n° | Chantier | Fini quand | Coût | État |
|---|---|---|---|---|
| 1 | **La note d'ensemble** : par photo, chaque objet LU sur la photo comparé à la maquette vue du même endroit (présent, place, taille, couleur, ressemblance de la découpe), + sol, murs, fenêtres, + objets en trop ; par famille et /100 par logement | elle tourne sur les 5 logements, et elle penche comme NT sur ≥ 8 paires avant / après connues sur 10 | 3-4 j | EN COURS (4/12 : juge 0.2.0 écrit, testé, juge 0.4.0 figé : jour16 = 62,8 ; contrôles sûrs réussis sur les 5 logements : photo parfaite > maquette > image d'une autre photo > maquette vide ; planche annotée faite ; juge 0.5.0 le 4/12 après-midi : rideaux jugés pan par pan, vantail des portes ouvertes ; référence n1 = 63,3 ; note répétable à 0,1 près ; tableau des points perdus et verdict de comparaison écrits par l'outil ; RESTE : paires au verdict connu de NT) |
| 2 | **La nuit automatique** : chaque nuit chaîne + planches + note sur tous les logements ; le matin un tableau (note, familles, ce qui a monté ou baissé) | un tableau par matin sans geste | 0,5 j | EN COURS (4/12 : `pc/semaine/nuit.sh <essai> <essai d'avant>` écrit, première nuit « n1 » lancée ; reste le tableau du matin et le lancement sans geste) |
| 3 | **Une seule chaîne** : trancher par la note puis RETIRER du code les essais éteints (photo recollée, cuisine neuve, meubles fabriqués → V2) ; ranger à part les outils de mesure qui ne servent plus (`pc/verification/`, plus de 100) | plus aucun interrupteur d'essai dans la chaîne ; liste courte des outils gardés | 1 j | À FAIRE (après 1). Recensé le 4/12 : 4 essais ÉTEINTS à trancher par la note puis retirer (cuisine neuve, photo recollée, place sans vues coupées, meubles fabriqués) ; une vingtaine d'essais GARDÉS dont l'interrupteur `ATELYA_…` traîne encore dans le code (découpes, sol juste, zoom commun, vus ensemble, formes entières, mots dits…) : retirer l'interrupteur, garder le comportement |
| 4 | **La mémoire rangée** : CLAUDE.md court (320 000 → 46 000 caractères), histoire en archive, restes extraits de l'histoire et versés ici | fait + restes triés dans cette liste | 0,5 j | FAIT (4/12 : CLAUDE.md court, histoire en archive, restes rangés par famille au § F) |

## B. La maquette (reclassée le 4/12 d'après les points perdus, juge 0.4.0, puis d'après les planches des pires objets ; premier : le 9a, puis le 10, puis murs et sols)

| n° | Chantier | Ce qu'on voit de faux | État |
|---|---|---|---|
| 10 | **Meubles du même genre : la FORME** (7,3 points + 1,7 accrochés + 1,5 cuisine = le premier poste) : le modèle du catalogue le plus proche en FORME (pas seulement la sorte), à la taille mesurée, à la couleur de la photo ; là où le catalogue est maigre (lits, chevets, tables, chaises simples), meubles dessinés par Atelya d'après la forme dite par la lecture | ~32 vues sur 39 (30/11) ; lit à cadre métallique noir (app-002 photo 14) ; lampes, chevets ; **par sorte (n1, 4/12) : chaises 3,1 points, rangements 2,8, tables 1,9, cuisine 1,7, luminaires 1,0, lits 0,9 ; canapés déjà bons (0,78)** ; meuble télé d'app-005 : cube de 40 cm au lieu d'un meuble long et bas, et tourné d'un quart de tour (dos à la cheminée ; la télévision posée dessus le suit : vue par la tranche sur la photo 05) | À FAIRE : chaises et rangements d'abord |
| 9 | **Objets absents** (10,9 points). **9a : ne plus JETER un objet lu** (zéro collision qui « retire », équipement « non posé » faute de mur à moins d'un mètre) : lui trouver la place libre la plus proche, même plus loin ; une cheminée, un radiateur vont au mur le plus proche de leur pièce. 9b : appareils mal placés d'app-006 (photos 02 et 04). 9c : petits objets jamais posés (chantier 17) | une vingtaine d'objets jetés sur les cinq logements (journaux de la chaîne : « retiré », « non posé ») : télévision d'app-005, cheminées d'app-006, chevets d'app-004 | 9a FAIT le 4/12 (restreint, n2b : +0,8 ; voir le journal de la liste). 9b = chantier 11, 9c = chantier 17 : EN COURS. Histoire : 9a entier (essai n2) : 63,3 → 63,5, absents 10,1 → 9,0 mais décor −3,0 → PAS gardé tel quel. Paient : télévision sur son meuble, étagère, fauteuils, caisson, tableau. Coûtent : radiateurs et cheminées « posés loin » (5, tous « en trop », aucun présent), meuble haut de cuisine déplacé de 1,1 m, chevet cherché loin qui prend la place de l'autre (app-004). 9a RESTREINT (pose loin des équipements RETIRÉE du code, pas d'élément de cuisine accroché cherché loin, pas à la place d'un meuble de la même sorte) : mesuré par n2b. Restent absents faute de bon appareil : chantier 11 |
| 11 | **Appareils mal placés, vues bouchées** : l'appareil d'une photo au mauvais endroit (la maquette regarde ailleurs : tout y devient « absent » ou « mal placé »), ou un meuble posé devant lui | app-006 photos 02 (19/100) et 04 ; app-001 photo 03 (cloison bleue) ; app-002 photos 02 et 08 (réfrigérateur) ; app-004 photo 06 ; app-006 photo 03 (bloc saumon) ; app-005 photo 09 (35/100 : prise depuis l'entrée, appareil mis dans le séjour, note de calage 0,21 ; d'où un LAVABO posé dans le séjour, « en trop » sur la photo 03) et photo 08 (lavabo de la salle d'eau hors du champ) ; portes des petites pièces d'eau d'app-002 (photos 08, 12, 13) et d'app-001 | À FAIRE (16 restes de l'histoire : famille « Place des photos »). Vu le 4/12 sur app-006 photo 02 (plan et photo regardés) : la photo MONTRE le séjour mais elle est PRISE depuis la salle à manger, par le grand passage ouvert avec une marche ; rangée « séjour », l'appareil est enfermé dans une pièce de 2,4 m de large. DEUX CAUSES trouvées le 4/12 (branche `chantier-11` ; MESURÉ par la nuit n3 : 64,0 → 63,7, PAS gardé, RETIRÉ de la chaîne le 4/12, le code reste sur la branche ; suite : placer juste la photo 03 d'app-006, voir le journal de la liste) : (1) le passage n'était pas reconnu ouvert (contours des deux pièces à 9 cm, mur interrompu) → un côté de pièce où le mur manque sur 60 cm ou plus avec une pièce derrière = passage ouvert, et on photographie jusqu'à 4 m d'un côté ouvert ; (2) la note du calage préfère encore de peu la fausse place (0,47 contre 0,40) mais les LIGNES de la photo départagent (37 px contre 8 px) → l'affinage essaie les autres places du calage quand les lignes refusent la place choisie. Écarté, mesure à l'appui : « même taille pour toutes les photos d'un logement » (0,72 à 1,04 dans chaque logement). Enjeu : photo 02 = 11 absents sur 14, environ un quart de la note d'app-006 |
| 12 | **Cuisines** : une recette cohérente (linéaires, façades d'une seule matière, plan de travail, crédence, four et plaque encastrés, hotte) | cuisines pauvres ou fausses sur tous les logements ; app-001 grise | À FAIRE (essai « cuisine neuve » à trancher : chantier 3) |
| 13 | **Salles de bains** : meuble vasque, lavabo arrondi, tablier de baignoire, paroi, faïence à motif | toutes les salles d'eau | À FAIRE |
| 14 | **Sols** : petits motifs (hexagones d'app-004), couleur de chaque sol contre sa photo | salle de bains d'app-004 ; parquets pâles | À FAIRE |
| 15 | **Murs et bâti** : cloisons et placards bâtis absents du plan, couleurs restantes, portes (couleur, porte d'entrée acajou d'app-002) | cloison bleue d'app-001, placards d'app-002 | À FAIRE |
| 16 | **Faces cachées des meubles** en « suite logique » (demande de NT) | dos et côtés jamais vus | À FAIRE |
| 17 | **Petits objets** : tapis, cadres, plantes, coussins | absents presque partout | À FAIRE |

## C. Sans la main (pour qu'Atelya tourne sans Claude dans la conversation)

| n° | Chantier | État |
|---|---|---|
| 20 | **Lecture du plan, des photos et des fenêtres par l'API de Claude** (décisions de NT des 8 et 16/11) ; prix mesuré par logement | ATTEND L'ACCORD ÉCRIT DE NT (clé hors dépôt, plafond de dépense) |
| 21 | La pièce de chaque photo, encore écrite à la main à la place du client ; photos prises dehors rangées à tort dans une pièce | À FAIRE |
| 22 | Hauteur sous plafond figée à la traduction ; orientation (soleil) jamais demandée | À FAIRE |

## D. L'examen

| n° | Chantier | État |
|---|---|---|
| 30 | **app-007 par la chaîne seule, noté** (puis 008, 009, un toutes les deux semaines) | À FAIRE quand 1, 2 et 3 sont finis |

## E. Gelé jusqu'à la version 1 (ne pas y travailler, ne pas le proposer)

Film et vues Unreal (§ 00), vol de la caméra, visite libre, meubles identiques fabriqués d'après la photo (TRELLIS.2, SAM 3D,
machine louée), lecteur de plans autonome (essai 8, 105 vrais plans, lot 2), pose sur le Mac, plan 2D propre, plusieurs niveaux
sur une image, restes fins des rideaux et des fenêtres (grain du tissu, imposte, finesse du fer).

## F. Les restes de l'histoire, rangés (4/12/2026)

Les 169 restes ouverts et les 42 inconnus sortis de l'histoire (`docs/projet/historique/restes-extraits-2026-12-04.md`, une
ligne chacun, par famille) ne sont PAS des chantiers de plus : chaque famille appartient à un chantier ci-dessus. On relit la
famille quand on ouvre son chantier ; un reste n'est travaillé que s'il fait monter la note d'ensemble ; un « inconnu » se
tranche en regardant la planche annotée, pas en relisant le journal.

| Famille de restes | ouverts + inconnus | Va dans |
|---|---|---|
| Place des photos (appareils) | 16 + 2 | chantier 11 (vues bouchées, appareils mal placés) |
| Meubles (sorte, taille, place, ressemblance) | 17 + 5 | chantiers 9 et 10 |
| Objets accrochés, luminaires, petits objets | 6 + 3 | chantiers 9 et 17 |
| Fenêtres, rideaux, vue par les fenêtres | 17 + 3 | chantier 15 pour les baies ; le fin des rideaux : section E |
| Murs et bâti | 12 + 6 | chantier 15 |
| Sols | 9 + 4 | chantier 14 |
| Cuisines | 9 + 1 | chantier 12 |
| Salles d'eau | 5 + 2 | chantier 13 |
| Lecture des photos et des fenêtres (faite à la main) | 7 + 4 | chantiers 20 et 21 |
| Lecture du plan et échelle | 13 + 3 | chantier 20 ; lecteur entraîné : section E |
| Écran de vérification | 7 + 2 | chantier 22 |
| Juges et relevés à la main | 12 + 3 | chantier 1 (la note d'ensemble les remplace ; les anciens juges ne servent plus qu'à comprendre) |
| Chaîne et outils | 9 + 0 | chantiers 2 et 3 |
| Lumière et réglages d'image | 4 + 2 | section E (se juge dans le film) |
| Film, vol de la caméra, Unreal | 8 + 1 | section E |
| Licences et juridique | 7 + 0 | avant la vente : à redire à NT (CLAUDE.md § 3 et § 5) |
| Choses à redire ou à demander à NT | 11 + 1 | le point de la semaine |

## Journal de la liste (une ligne par décision)

- 6/12/2026 (22 h) : état des lieux de la base montré à NT (liste au § 0). **NT : oui aux deux points** : ORDRE = les sols d'abord (chantier 42), puis la sorte des fenêtres (41) ; cheminées, placards encastrés, radiateurs, marches = dans la base (chantier 44 ouvert).
- 6/12/2026 (21 h 30) : **ordre refait AVEC NT** (il m'a arrêté : j'étais parti seul) : la base d'abord, jugée VIDE à côté des photos, par NT ; meubles et atelier ensuite ; pas de vérification humaine séparée de la base (elle se corrige dans l'atelier). Fusion du 9d RETIRÉE de la chaîne (jamais mesurée ; gardée sur sa branche). Commande `note_d_ensemble.py base` écrite ; état des lieux lancé sur n6.
- 6/12/2026 (21 h 15) : **NOUVELLE CHAÎNE décidée par NT** : structure juste par Atelya seul (murs, fenêtres, rideaux, parquet et son sens, couleurs, plinthes, moulures, habillages), meubles de base posés par Atelya, VRAIS meubles posés à la main dans un atelier Blender simple à construire, puis film et vérification humaine du film ; toutes les étapes humaines doivent être intuitives. Liste refaite (§ 0, chantiers 40 à 53) ; chantiers 10, 16, 17 arrêtés. **n6 = référence : 64,5** (n2b 64,0 ; aucun recul). Chantier 9d fusionné, en mesure (n7 contre n6).
- 4/12/2026 (18 h 49) : **photo recollée + cuisine neuve GARDÉES ensemble : n2b 64,0 → n5 64,4, aucune famille en recul.** Photo recollée seule (n4) : +0,28 (meubles +0,6 ; 9 photos montent, 3 baissent) ; cuisine neuve en plus (n5) : +0,1, famille cuisine +1,9, positive sur les CINQ logements (+1,1 à +3,1). Chacune seule est sous le seuil de 0,3 ; ensemble elles le passent, et les images le confirment (bois, portes à cadre, poignées, four encastré). Interrupteurs `ATELYA_PHOTO_RECOLLEE` et `ATELYA_CUISINE_NEUVE` RETIRÉS (défaut), outils de l'essai retirés. n5 a été préparé par un script : la confirmation par la chaîne seule = essai n6 (en cours) ; n6 deviendra la référence s'il redonne ~64,4. **Réserves écrites** : (1) la photo recollée peint la lumière de la photo dans la matière et la note ne regarde que depuis la place des photos, donc depuis l'angle qui l'avantage → À REJUGER au retour du film ; (2) le bois des cuisines neuves sort trop clair (app-002, app-004) → chantier couleur. Reste éteint à trancher : « place sans vues coupées » ; meubles fabriqués TRELLIS.2 = gelés (V2).
- 4/12/2026 (18 h 49) : **chantier 9d ouvert** (branche `chantier-9d`, écrit et testé, 1408 tests) : 19 meubles au sol lus sur 300 étaient jetés par la première étape de pose parce que leur place calculée tombait derrière un mur plein (ou leur pied au-dessus de l'horizon) ; règle : ce qu'on voit n'est jamais derrière un mur plein → ramené devant le mur de son regard. À mesurer après n6 (`nuit_depuis.sh n7 n6 meubles`).

- 4/12/2026 (17 h 30) : **chantier 11 (passage ouvert + autres places essayées par les lignes) NON gardé : n2b 64,0 → n3 63,7.** Quatre logements à +0,0 (la règle n'y déplace aucune photo) ; app-006 52,3 → 50,5 : photo 02 +9,1 (26,9 → 36,0 : porte-fenêtre et voilage enfin là), mais photo 03 −8,2 (51,7 → 43,5 : bibliothèque, fauteuil, chaise, rideaux perdus, trois objets en trop), famille meubles −7,5. (CORRIGÉ à 17 h 40, après avoir regardé de près photos et plan : la photo 03 N'EST PAS à 2,5 m de sa vraie place, mon estimation à la main était fausse ; elle est à moins d'un mètre dans les deux essais, vraie place vers x 3,2, y 7,9, tournée de −50°, dans l'ouverture du dégagement.) Ce qui fait baisser la photo 03 : son appareil recule de 25 cm vers l'ouest (x 3,29 → 3,04, pile sur la ligne du mur), et les meubles du bord droit de la photo (bibliothèque de droite, poids 0,27 ; fauteuil de cuir) tombent alors derrière le mur et sont JETÉS sans rien dire par la première étape de pose ; une chaise et les rideaux d'O14 suivent. Autre chose vue : la porte-fenêtre O13 fait 1,75 m sur le plan lu, mais ~1,2 à 1,45 m d'après la photo 03 (le plan dessine un seul vitrage de 4,9 m, coupé en deux baies à l'œil le 1/12) : ses lignes lues tirent l'appareil de travers. Les deux moitiés ne se séparent pas : sans le passage ouvert, la bonne place de la 02 est interdite. Fusion et lecture O13 de la photo 02 retirées de `semaine-autonome` (code = celui de n2b) ; le travail reste sur la branche `chantier-11`. **Suite : d'abord le chantier 9d (ne plus jeter à la première étape un meuble lu qui tombe derrière un mur : voir la ligne suivante du journal), qui rend la note moins sensible à 25 cm d'écart d'appareil ; puis remesurer le chantier 11 sur app-006 seul.** Règle d'arrêt : commencé le 4/12, à arrêter le 6/12 au soir si app-006 n'a pas monté.

- 4/12/2026 (16 h 31) : **9a restreint GARDÉ : n1 63,3 → n2b 64,0** (meubles +0,8 ; accrochés +2,5 ; absents 10,1 → 8,7 ; app-006 +2,8 ; app-005 +1,2). Décor −0,3, au seuil : vérifié objet par objet, aucun objet de décor perdu ni ajouté (la cheminée d'app-005 est en partie cachée par la télévision maintenant posée). n2b = référence. Vu sur les paires : le meuble télé d'app-005 est fait trop petit (cube de 40 cm), la télévision posée dessus est une barre étroite → chantier 10 (taille des rangements). Forme par sorte (n1) : chaises 3,1 points, rangements 2,8, tables 1,9, cuisine 1,7, luminaires 1,0, lits 0,9 ; canapés déjà bons (0,78). Nuit complète n3 lancée (chantier 11 contre n2b).
- 4/12/2026 (15 h 58) : chantier 1, fin : l'historique a été relu en entier (recherche du 4/12) : AUCUNE paire de deux essais nommés ne porte un verdict de NT lui-même (toutes les comparaisons de la semaine sont de Claude ; les paroles de NT portent sur un essai seul : « on dirait la même » pour la commode recollée d'app-002, « horribles » pour cuisines et salles de bains). Le contrôle du juge se fera donc au point hebdomadaire : 10 paires d'images (même photo, deux essais, sans dire lequel est lequel ni ce que dit la note), NT dit laquelle est la plus proche de la photo ; le juge doit pencher comme lui sur 8 au moins.
- 4/12/2026 (15 h 54) : 9a entier NON gardé (n2 : +0,2, décor −3,0) ; pose « loin » des radiateurs et cheminées RETIRÉE du code (5 cas, 5 objets en trop, 0 présent) ; 9a restreint en mesure (n2b). Chantier 11 : deux causes de la photo 02 d'app-006 trouvées, correction écrite sur la branche `chantier-11`, à mesurer par une nuit complète après n2b.
- 4/12/2026 (15 h 14) : juge 0.5.0 ; référence = n1 = 63,3 (réglages par défaut) ; jour16 écarté comme référence (deux essais allumés) ; note répétable à 0,1 près ; test de l'écran dans Edge en échec ce jour, sans lien avec les changements (« Edge n'a rien rendu », pareil sur le code d'avant) : à revoir au chantier 22.
- 4/12/2026 (13 h 49) : planches des pires objets regardées. Ordre changé : le chantier 9a (objets lus puis jetés par la chaîne) passe DEVANT le 10 (forme) : il est général, court, et entièrement regagnable en version 1 ; la forme ne l'est qu'en partie. Deux erreurs du juge notées (rideaux par pan, vantail des portes) : révision 0.5 après n1.
- 4/12/2026 : juge corrigé deux fois dans l'après-midi (0.3 : présent mais décalé ; 0.4 : en trop jugé sur le logement) puis FIGÉ : jour16 = 62,8. Le chantier « meubles en trop » (86 annoncés à NT) est RAYÉ : c'était le juge, il en reste 14. Premier poste : la forme des meubles.
- 4/12/2026 : première note d'ensemble 54,6 (juge 0.2) ; section B reclassée par points perdus (meubles 19, accrochés 7,4, ouvertures 6,1, cuisine 4,4, murs 3,1, décor 2,5, sol 2,0, salle d'eau 0,9).
- 4/12/2026 : liste ouverte ; cible V1 « meubles du même genre » décidée par Claude (délégation de NT du 4/12) ; examens
  app-007 à 009 repoussés après les fondations (sans note d'ensemble, un logement jamais vu serait dépensé pour rien).
- 6/12/2026 (23 h 43) : sols. n8 = sans le réglage d'après l'ancien film : 64,4 contre 64,5, recul du sol (app-001 −10,4, app-005 −6,1, app-006 +11,0) : pas gardé. Prévision « images plus vives » : 64,3 / 63,6 / 64,4 : écartée. Mesure sur la base vide : l'erreur de couleur est propre à chaque parquet. n9 lancé : un facteur par parquet mesuré dans Blender.
