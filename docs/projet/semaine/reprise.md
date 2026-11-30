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

**POINT 2 (les murs) : EN COURS** (mis à jour le 30/11 à 10 h 40).
- FAIT ET VU DANS BLENDER : la peinture de couleur. `Piece.revetements` (`RevetementMur`) → `habillage.revetements_des_murs`
  (peau de 3 mm, catégorie « menuiserie », « peinture#rrggbb ») ; lecture : champs `murs` et `blanc` des notes ;
  `moteur/murs_photos.py` (deux clés ; garde-fous : même pièce que la photo, blanc ni à l'ombre ni brûlé, mur mesuré blanc =
  doute ; `"partout": True` pour une petite pièce d'une seule teinte) ; étape « murs » de la chaîne. Planche :
  `..\atelya\b2\semaine\point2\blender-005\planches\planche-app-005-apres.jpg` (mur vert de la chambre au bon endroit).
- FAIT, PAS ENCORE VU EN IMAGE : le carrelage mural DESSINÉ SUR MESURE (`moteur/carrelage_sur_mesure.py` : carreau, pose
  droite / décalée, couleur, joint ; `RevetementMur.matiere = "carrelage_sur_mesure"` + champ `carrelage` ; matériau
  « csm_<clé>^<sens du mur> » ; dessiné par `moteur.construire` dans `<3d>/matieres-sur-mesure/` ; `murs_photos.carrelage_dit` :
  format d'après les mots de la lecture). 70 tests du sujet.
- Murs dits dans les notes de lecture : app-005 (vert, gris-vert, crédence, bleu canard partout), app-001 (gris clair de
  l'entrée, rouge brique et faïence beige de la salle d'eau), app-002 (grands carreaux beiges partout dans la salle d'eau, mur
  carrelé de la cuisine), app-004 (crédence métro blanche, marbre de la douche). PAS dits : la cloison bleue d'app-001 (pas
  sur le plan : son bleu partirait sur le mur de derrière → point 4), les crédences à MOTIF (cubes d'app-001).
- Calcul en cours (tâche de fond de la conversation) : `bash pc/semaine/chaine_des_logements.sh point2 maquette` (les quatre
  logements, sortie `..\atelya\b2\semaine\point2\`). **Ne pas modifier moteur/ pendant qu'il tourne.**
- **Prochaine action** : (1) lire le journal « murs » de chaque chaîne (`point2\<logement>-chaine.log`, étape « murs ») :
  combien de pans posés, combien de doutes, et pourquoi ; (2) planches Blender : app-004 photos 06 et 11, app-001 photos 07
  et 12, app-002 photo 09 (les salles d'eau SANS fenêtre sortent noires dans Blender : app-002 et app-005 se jugent dans le
  film) ; vérifier que les carreaux sont d'aplomb sur les murs (sens du placage) ; (3) non-recul : banc officiel
  `essai_lecture_photos.py <sortie> --cas app-001 app-002 app-004 --versions c` (les murs ne doivent rien changer aux
  meubles) + série complète des tests en fond ; (4) tournage du soir : `powershell -NoProfile -ExecutionPolicy Bypass -File
  pc\semaine\lancer_tournage.ps1 jour1 j1` ; pendant le tournage : rien de lourd, travail sur papier (lecture du plan
  d'app-006, licences des banques de photos pour le banc de variété) ; (5) le lendemain matin : planches
  `planches_etat_des_lieux.py <logements> --dossier ..\atelya\b2\semaine\jour1 --avant ..\atelya\b2\etat-des-lieux`
  (app-005 : `--avant ..\atelya\b2\semaine\jour0`) et message du jour à NT avec deux ou trois planches.
- Ensuite dans le point 2 : garde-fou « le mur du plan est-il bien à la distance que voit la photo ? » (relief MoGe-2 contre
  distance du rayon : une cloison absente du plan ne doit pas peindre le mur de derrière) ; corniches / rosaces / plinthes
  dites par la lecture (champs `corniche`, `plinthes` existants) ; crédences à motif ; veines de marbre ; boiseries.
- Vu dans le film d'app-005 tel quel (`..\atelya\b2\semaine\jour0\planches\`) : rideaux gris-brun au lieu de blancs ;
  salle d'eau filmée de l'intérieur d'un mur (appareil mal placé dans une petite pièce) ; vue de l'entrée fausse ; meubles pas
  « les mêmes ».

**LE PLAN DE LA SEMAINE (décidé le 30/11 à 11 h 20, pilote ; l'ordre convenu avec NT reste la base, adapté au résultat)** :
- Jour 1 (lundi 30/11) : points 1 et 2 (murs peints, carrelage sur mesure, corniches) ; tournage `jour1` des quatre logements.
- Jour 2 : point 3 (couleur des sols, carrelages à motif), point 4 (cloisons bâties absentes du plan, portes ouvertes), garde-fou
  « relief contre plan » des murs ; faire tourner LA NUIT les lots longs sur la carte graphique.
- Jours 3 et 4 : point 6, LES MEUBLES « les mêmes » (le défaut n° 1 de l'état des lieux : ~32 vues sur 39) : (a) catalogue par
  ressemblance (7 641 meubles ABO : une vignette rendue de chacun, œil DINOv2 déjà sur le PC, le plus ressemblant de sa sorte à
  la taille mesurée) ; (b) fabrication d'après la photo pour les meubles bien vus (TRELLIS.2 déjà installé,
  `D:\Atelya-Essais\comfyui`, ~15 min par meuble, marqué « essai », interrupteur) ; juges : planches et banc officiel.
- Jour 5 : point 5 (cuisines, salles d'eau : appareil mal placé dans les petites pièces), point 7 (tapis, cadres, plantes) ;
  app-006 (un niveau d'une maison, et le DIRE).
- Jours 6 et 7 : consolidation, série complète, état des lieux final des logements de travail (planches avant / après pour
  NT), puis L'EXAMEN : ouvrir app-007, 008, 009 (lire plan, pièces des photos, photos, fenêtres : compter une demi-journée de
  lecture), chaîne seule, tournage, note honnête, compte rendu.
- Chaque jour : un message court à NT avec deux ou trois planches ; journal ; série complète des tests une fois.

**État à 11 h 25 (30/11)** :
- Tournage `jour1` EN COURS depuis 11 h 16 (suffixe Unreal `j1`, copie figée `..\atelya-tournage` sur f164843 = murs peints
  + carrelages, SANS les corniches ; journal `..\atelya\b2\semaine\jour1\tournage.log` ; fin attendue vers 13 h 45).
  PENDANT LE TOURNAGE : ni chaîne, ni Blender, ni rien sur la carte graphique ; coder est permis (la copie est figée).
- Corniches par la lecture : codées, testées, enregistrées, PAS encore vues en image (tournage suivant).
- POINT 6 PRÉPARÉ (rien de branché, rien de jugé) : `outils/bibliotheque/vignettes_meubles.py` (une vignette de trois quarts
  et une de face de chaque modèle ABO, Blender par lots, reprenable ; À LANCER DE NUIT, détaché, après le tournage :
  `..\atelya\.venv\Scripts\python.exe outils\bibliotheque\vignettes_meubles.py` ; d'abord un essai `--limite 20` et
  REGARDER quelques vignettes) ; `moteur/meubles_ressemblants.py` + `outils/habillage/meubles_ressemblants.py <logement-meuble>
  <fiche> <dossier de lecture> --planche <image>` (écrit le champ `modele` des meubles ; `moteur.construire` le respecte).
  À faire ensuite : le brancher dans la chaîne après l'étape « meubles » (interrupteur éteint tant qu'il n'est pas jugé),
  le juger sur les planches et le banc.
- Série complète des tests lancée en fond à 11 h : résultat à lire (dernière connue : 1 290 réussis + 1 attendu ; depuis :
  + ~25 tests nouveaux).
- **Prochaine action** : à la fin du tournage, planches « photo | avant | aujourd'hui » des quatre logements
  (`planches_etat_des_lieux.py app-001 app-002 app-004 --dossier ..\atelya\b2\semaine\jour1 --avant
  ..\atelya\b2\etat-des-lieux` ; app-005 : `--avant ..\atelya\b2\semaine\jour0`), les REGARDER (murs peints, carrelages
  dans le film : couleur juste ? carreaux d'aplomb ? le photographe du film est-il dérangé par les murs de couleur ?), puis
  message du jour à NT (SendUserFile : deux ou trois planches) ; puis essai des vignettes, puis leur lot de nuit.

**À FAIRE DÈS LA FIN DU TOURNAGE `jour1` (noté à 14 h 30)** : RECUL vu dans le film : la salle d'eau SANS FENÊTRE d'app-002
(photos 12 et 13) sort NOIRE depuis que tous ses murs sont carrelés (plus de mur blanc pour le photographe du film → réglage du
logement). Correction écrite (`vues_photos_unreal.SONDE_PLAFOND` : coup d'œil à 60° vers le plafond de la pièce), PAS vérifiée.
Refilmer ces deux vues avec le code du dépôt principal (éditeur fermé, rien d'autre sur la carte graphique) :
`..\atelya\.venv\Scripts\python.exe outils\unreal\vues_photos_unreal.py ..\atelya\b2\semaine\jour1\app-002\3d app002j1
..\atelya\b2\semaine\jour1\app-002\cameras-photos-affinees.json ..\atelya\b2\semaine\point2\vues-sde-002 --photos photo-12 photo-13
--paquet D:/Atelya-Unreal/Paquets/app002j1 --sans-import --logement ..\atelya\b2\semaine\jour1\app-002\logement-meuble.json`,
puis REGARDER. Si c'est encore trop sombre ou brûlé : marquer aussi les peaux CLAIRES comme surfaces de mesure du photographe.
Vérifier de même les salles d'eau d'app-004 et d'app-005 (bleu canard partout ; elles ont une fenêtre) quand leurs vues sortent.
Séance d'Unreal : attente de 2 min ajoutée (plantage de 12 h 45, rattrapé par le gardien ; il ne lui reste AUCUNE relance :
si le tournage replante, le relancer par `lancer_tournage.ps1 jour1 j1`, il reprend où il en était).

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
- DISQUE (30/11, 11 h 25) : D est passé de 108 à 83 Go en une matinée ; 17 Go = les maquettes temporaires des planches Blender
  (`..telya2\semaine\point2lender-*`, deux maquettes par logement). DÉSORMAIS : donner TOUJOURS la même sortie à
  `planches_avant_apres.py` (`..telya2\semaine	mp-blender`, chaque passage remplace le précédent) et recopier la
  planche .jpg ailleurs ; ne pas lancer `du` sur D pendant un tournage (disque dur lent). Sous 30 Go : ménage de l'accord 5
  (d'abord `point1`, `point2lender-*`, puis `D:\Atelya-Unreal\Logements-ranges`).
- Série complète des tests à 11 h 28 le 30/11 : 1 306 réussis + 1 attendu (avant les tests des corniches et des meubles
  ressemblants : + 3).
- Leçon : lire l'HEURE du PC (`date +%H:%M`) avant de l'écrire dans le journal : je l'avais estimée, avec deux heures d'erreur.
- Leçon : arrêter un tournage détaché = arrêter les processus dont la ligne de commande contient le nom de l'essai (PowerShell,
  `Get-CimInstance Win32_Process | Where CommandLine -like '*semaine*<essai>*'`), pas le seul gardien ; un paramètre vide ou un
  tiret seul se perd en passant par PowerShell (mot « aucun » pour le suffixe du tournage).
- Leçon : toujours `bash -n <script>.sh` avant de lancer un nouveau script (une apostrophe dans `${1:?…}` a fait perdre 10 min).

## Décisions prises seul (à redire à NT)

(aucune encore)
