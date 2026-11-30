# Carnet de reprise de la semaine en autonomie (écrit par Claude, pour Claude)

À LIRE À CHAQUE RÉVEIL, avant toute action. Le tenir à jour à chaque changement d'état (un calcul lancé, un point fini).

## Les règles de la semaine, en bref

- Accords et limites : `docs/projet/memoire/semaine-autonome-2026-12.md` (à relire si un doute).
- Branche `semaine-autonome`. Sauvegarder (commit + push) après chaque changement gardé. Rien dans `main`.
- Chaque changement : jugé sur TOUS les logements de travail (aspect dans le film, places dans Blender), gardé seulement sans
  recul ; sinon écarté et noté. Interrupteur pour chaque comportement nouveau.
- Journal pour NT : `docs/projet/semaine/journal.md`, en français simple, à chaque pas (fait / décidé seul / écarté / attend NT).
- Un message court par jour à NT avec des images avant / après (il n'a pas à répondre).
- Avant un long calcul : `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\sante.ps1` (0 alerte), puis
  `pc\verification\lancer_detache.ps1 <script.sh> ..\atelya\b2\semaine\<nom>\tournage.log`. Rien de lourd à côté d'un tournage.
  Ne jamais modifier un script .sh en cours d'exécution.
- Un point qui bloque : le noter, passer au suivant.
- Ne pas ouvrir app-007, app-008, app-009 avant le dernier jour.
- Ménage du disque seulement sous 30 Go (accord 5). Téléchargements : accord 4 (licence lue en entier, registre, 15 Go au plus).
- Sorties de la semaine : `..\atelya\b2\semaine\`.
- Être économe du quota : pas de relecture de gros fichiers, pas de série complète des tests à chaque pas (les tests du
  sujet touché à chaque pas ; la série complète une fois par jour, lancée en fond).

## Où j'en suis (mis à jour le 30/11 à 10 h 15 ; lire l'heure : `date +%H:%M`)

NT a donné la pleine autonomie le 30/11 vers 9 h 10 (dans le cadre des six accords : `docs/projet/memoire/semaine-autonome-2026-12.md`).
Réveil CronCreate 3743d682 (à :17) : s'il a disparu (nouvelle session), le recréer avec le même texte.

**Logements de travail : app-001, app-002, app-004, app-005.** app-006 = maison sur quatre niveaux (plus tard, voir plus bas).
app-007, 008, 009 : FERMÉS (`..telya\photos-clientspp-00x\depot-de-nt.zip`), ne pas ouvrir avant le dernier jour.

**POINT 1 (lire toutes les photos, enchaîner les lectures) : FAIT** sur les quatre logements (étape « lectures » de la chaîne ;
lecture des photos par défaut ; deux règles de meubles gardées, une écartée ; banc officiel identique à la veille).
Restes du point 1, notés pour plus tard : la pièce de chaque photo encore dite à la main ; les photos prises DEHORS (balcon)
qu'Atelya range à tort dans une pièce (app-005 : mises de côté dans `photos\dehors\`) ; la hauteur sous plafond d'après les
photos compte les photos de dehors ; `planche_lecture_photos.py` et `planches_avant_apres.py` ne connaissent pas les logements
nouveaux (ils lisent `banc_ressemblance.CAS`) : la planche « photo | maquette » sort quand même
(`<sortie>\planches\planche-<logement>-apres.jpg`).

**POINT 2 (les murs) : EN COURS.** Première brique écrite et testée (55 tests), PAS ENCORE VUE EN IMAGE :
- format : `Piece.revetements` (`RevetementMur` : `de`, `a` = deux points sur le contour, `bas`, `haut`, `matiere` « peinture »
  ou une matière, `couleur`, statut, source) ;
- maquette : `habillage.revetements_des_murs` (peau de 3 mm, catégorie « menuiserie », matériau « peinture#rrggbb », découpée
  par tranches de hauteur autour des portes et fenêtres) ; Blender : `materiaux.couleur_de_peinture` ; fiche Unreal :
  `export_unreal.fiche_materiau` ; les peaux ne sont PAS dans `surfaces_blanches` (le photographe du film ne s'y règle pas) ;
- lecture : champs `murs` (liste de `{"point": [x, y], "sorte", "couleur", "etendue": "credence" | "soubassement", "de", "a",
  "partout": True}`) et `blanc` ([x, y], un blanc BIEN ÉCLAIRÉ) dans les notes `verites/<logement>/lecture_des_photos.py` ;
- mesure : `moteur/murs_photos.py` (`lire`, `appliquer` ; garde-fous : jamais dans une autre pièce que celle de la photo,
  blanc à l'ombre refusé, mur mesuré blanc = doute) ; étape « murs » de la chaîne (après baies / appareils, avant sols) ;
- app-005 dit : mur vert foncé de la chambre [84, 90, 83], gris-vert du séjour-cuisine, crédence gris-vert, salle d'eau bleu
  canard [53, 94, 123] partout ; faïence blanche RELEVÉE mais pas posée (matière à venir).
- **Prochaine action** : dès que le tournage `jour0` (app-005 tel quel, son « avant ») est fini : (1) regarder ses vues
  (`..telya2\semaine\jour0pp-005ues\`, planche par `pc/verification/planches_etat_des_lieux.py` à généraliser) ;
  (2) refaire app-005 par la chaîne depuis « murs » jusqu'à la maquette dans `..telya2\semaine\point2pp-005` et
  regarder dans Blender (photos 05, 06, 07) ; (3) lire les murs d'app-001 (mur gris, mur rouge ; la cloison bleue n'est pas
  sur le plan : point 4), d'app-002 et d'app-004 en revoyant leurs photos ; (4) non-recul : sans `murs` dans la lecture rien
  ne change (vérifié par les tests) ; (5) tournage du soir des quatre logements par
  `powershell -File pc\semaine\lancer_tournage.ps1 jour1 j1` (copie figée du code dans `..telya-tournage`).
- Ensuite dans le point 2 : faïence / carrelage mural (matières CC0 à choisir ou télécharger selon l'accord 4), crédences
  (derrière un plan de travail), corniches / rosaces / plinthes dites par la lecture (champs `corniche`, `plinthes` existants),
  boiseries. Rideaux d'app-005 gris au lieu de blancs dans Blender : à voir dans le film.

**Outils de la semaine** : `pc/semaine/sante.ps1`, `chaine_des_logements.sh <essai> <meubles|maquette|import|film> [logements]`,
`tournage.sh` (chaîne jusqu'à l'import + une image du film par photo), `lancer_tournage.ps1` (depuis la copie figée),
`outils/lecture_photos/lectures_a_faire.py`, `outils/lecture_claude/agrandir_plan.py`. Sorties : `..telya2\semaine\`.

**app-006** (planche `..telya2\semaine\depotspp-006-mosaique.jpg`) : MAISON sur quatre niveaux dessinés côte à côte
sur une image de 1 206 × 616 px (IMG_2660), 19 photos dont 4 de jardin. Vers le milieu de la semaine : chemin « un niveau =
un logement » (lire le rez-de-chaussée ; `niveau_lu` / `autres_niveaux`), pour que la chaîne sache faire un niveau d'une
maison et le DIRE : un des trois logements d'examen peut en être une.

## Point 1, le détail

Constat de départ (30/11) : photos jamais lues : app-001 photo 09 (montage de gros plans, non placée) ; app-002 photos 06, 11,
12, 13. Lecture des fenêtres (vitrages) : faite sur 6, 9 et 9 photos. Les lectures sont écrites par
`verites/<logement>/lecture_des_photos.py` et `lecture_des_vitrages.py`, après `outils/lecture_photos/preparer_photos.py`
(rectangles numérotés) et `preparer_vitrages.py` ; rangées dans `..\atelya\lectures-photos\<logement>\`.

À faire :
1. [x] photos manquantes d'app-002 (06, 11, 12, 13) lues (`verites/app-002/lecture_des_photos.py`) ; app-001 photo 09 : non
   placée (montage de gros plans), une lecture n'y servirait à rien : laissée ;
2. [x] étape « lectures » de la chaîne (`outils/lecture_photos/lectures_a_faire.py`, code 4 = des lectures attendent,
   `--depuis lectures` pour reprendre, `--sans-attendre-les-lectures`) ; les dix fenêtres qu'elle a signalées sont lues
   (`verites/app-00x/lecture_des_vitrages.py`) ;
3. [x] lecture des photos PAR DÉFAUT hors des bancs (`--sans-lecture-photos` = l'ancien) ; reste à MESURER le non-recul ;
4. [ ] refaire les trois logements par la chaîne, juger (Blender pour les places ; film pour la salle d'eau d'app-002).

Appris : pour lire une fenêtre, les notes sont dans `verites/<logement>/lecture_des_vitrages.py` ; traverse = [y gauche
haut, y gauche bas, y droite haut, y droite bas] ; une lecture minimale valable : `{"baie": "O4", "vue": "non"}` ou
`{"baie": "O10", "vue": "voilee"}` ; ne PAS redonner `sol` / `plafond` d'une baie déjà mesurée (risque de « doute »).
Heredocs avec des barres obliques inverses : fragiles → modifier les fichiers avec l'outil Edit, ou un script dans $TEMP.

## Point 2 (les murs), l'idée de construction notée le 30/11 (pas commencé)

- Aujourd'hui : toute brique « mur » a la matière `mur_blanc` (`habillage.materiau_de`) ; un mur est une boîte commune à deux
  pièces. Plinthes (`Plinthes.choix` bois / carrelage / aucune) et corniches (`Corniche.choix` aucune / simple / moulure,
  `habillage.corniches`, profils `PROFILS_CORNICHE`) sont décidées PAR PIÈCE, mais jamais lues sur les photos par la lecture.
- Piste la plus générale : une PEAU de 2-3 mm posée sur la face d'un mur côté pièce (dérivée des briques « mur » qui longent
  le contour de la pièce, mêmes hauteurs, donc déjà découpée autour des portes et fenêtres), avec sa matière : peinture de
  couleur, carrelage mural (salle d'eau, du sol au plafond ou à mi-hauteur), crédence (bande 0,9-1,5 m derrière un plan de
  travail), boiserie de soubassement. Nouveau champ par pièce (revêtements de murs : côté du contour ou mur, bas, haut,
  matière, couleur, statut, source). Blender, paquet et Unreal suivent sans rien changer (ce sont des briques).
- DEUX CLÉS : la lecture dit QUEL mur a quoi (repère « vers n », comme les rangées de cuisine) ; Atelya MESURE la couleur sur
  la photo (face du mur projetée par l'appareil, hors des rectangles d'objets, rapportée au blanc du plafond comme
  `moteur/teinte_photo.py`) ; rien n'est posé si les deux ne s'accordent pas (une ombre ne doit pas peindre un mur en gris).
- Corniche / rosace / plinthes : la lecture dit la sorte par photo (aucune / simple / moulure ; rosace ; plinthe haute, blanche
  ou bois) → champs existants `corniche`, `plinthes` de la pièce, statut « estime ». Vu le 30/11 : app-002 séjour = corniche
  ornée + rosace au plafonnier ; salle d'eau d'app-002 = grands carreaux beiges du sol au plafond.

## Fait

- 30/11 matin : garde-fous (sante.ps1, température au gardien, réveil CronCreate 5b791366 à :17, journal, carnet), branche.
- Leçon : lire l'HEURE du PC (`date +%H:%M`) avant de l'écrire dans le journal : je l'avais estimée, avec deux heures d'erreur.
- Leçon : arrêter un tournage détaché = arrêter les processus dont la ligne de commande contient le nom de l'essai (PowerShell,
  `Get-CimInstance Win32_Process | Where CommandLine -like '*semaine*<essai>*'`), pas le seul gardien ; un paramètre vide ou un
  tiret seul se perd en passant par PowerShell (mot « aucun » pour le suffixe du tournage).
- Leçon : toujours `bash -n <script>.sh` avant de lancer un nouveau script (une apostrophe dans `${1:?…}` a fait perdre 10 min).

## Décisions prises seul (à redire à NT)

(aucune encore)
