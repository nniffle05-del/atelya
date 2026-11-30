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

## Où j'en suis (mis à jour le 30/11 à 9 h 26)

PAUSE LEVÉE le 30/11 vers 9 h 10 : NT a envoyé les cinq logements et son message (pleine autonomie, dans le cadre des six
accords : `docs/projet/memoire/semaine-autonome-2026-12.md`). Réveil CronCreate recréé (3743d682, à :17) : s'il a disparu
(nouvelle session), le recréer avec le même texte. Leçon : un « Oui » à « voulez-vous X, et si oui, quand ? » ne dit pas quand.

- **Point en cours : 1. Lire toutes les photos et enchaîner les lectures.** Presque fini sur app-001, 002, 004.
- **Trois règles nouvelles sur les meubles, EN ATTENTE DU BANC** (toutes nées du séjour d'app-002, où lire une photo de plus
  avait fait disparaître un canapé puis déplacé l'autre de 0,8 m) :
  (1) `ranger_meubles` règle 3 : deux meubles de même sorte qu'une même photo montre ensemble (clé privée `_photos`) ne sont
  plus « le même vu deux fois » ; (2) `meubles_photos.PLACE_SANS_VUES_COUPEES` : la place d'un meuble ne suit plus ses vues
  coupées par le bas de la photo s'il en a d'entières ; (3) `meubles_photos.CLARTE_AUTRE_MEUBLE` = 70 : un meuble très clair et
  un très foncé ne sont jamais réunis. Trace des vues de chaque meuble : `<sortie>\logement-meuble.trace.json`.
- Calcul en cours (tâche de fond de la conversation, pas détachée) : le banc officiel
  `pc/verification/essai_lecture_photos.py ../atelya/b2/semaine/point1/banc --cas app-001 app-002 app-004 --versions a c`
  (sortie `..telya2\semaine\point1anc.txt`, bilan `bancilan.txt`). Référence d'avant : CLAUDE.md § 5 (table de
  chevet, 29/11) : app-001 en service 27 / 20 / 9 ; avec la lecture 37 / 37 / 8 sur 44, sols 91 %, accrochés 10/10 ;
  app-002 21 / 14 / 3 et 25 / 23 / 3 sur 30, accrochés 7/8 ; app-004 18 et 35 objets ; 0 collision. Ancien bilan :
  `..telya\lectures-photos\chevet\jugeilan.txt`. S'il a disparu : le relancer (~20 min).
- **Prochaine action** : lire le bilan du banc. Aucun recul → garder les trois règles (commit), refaire les trois logements
  jusqu'aux meubles (`bash pc/semaine/chaine_des_logements.sh point1 meubles`), planche Blender d'app-002 (photos 06, 07, 10,
  11 ; la salle d'eau, sans fenêtre, sort NOIRE dans Blender : elle se juge dans le film), puis tournage des trois logements
  (détaché) = le nouvel « avant » de la semaine. Un recul → isoler la règle fautive (interrupteurs ci-dessus), la retirer.
- **Logements nouveaux** : app-005 (« A ») : plan LU et traduit (`verites/app-005/lecture_du_plan.py`,
  `..telya\lectures-claudepp-005\`, 6 pièces, surfaces à 1 % près), photos rangées
  (`..telya\photos-clientspp-005\photos\`, 12 photos dont 3 prises sur le balcon, sans pièce),
  `pieces-des-photos.json` écrit par Claude. RESTE pour app-005 : retraduire avec `--photos` (hauteur sous plafond, il faut
  la carte graphique libre), lancer la chaîne (elle s'arrêtera : LECTURES ATTENDUES), lire ses photos
  (`verites/app-005/lecture_des_photos.py`) et ses fenêtres, l'ajouter à `pc/semaine/chaine_des_logements.sh`. Le nord est à
  gauche du plan (façade du balcon au sud) : soleil réel possible. app-006 (« B », 20 images dans
  `..telya\photos-clientspp-006\depot\`) : RIEN de fait (trouver le plan, ranger, lire).
  **app-006 VU le 30/11 (planche `..\atelya\b2\semaine\depots\app-006-mosaique.jpg`) : c'est une MAISON SUR QUATRE NIVEAUX**
  (sous-sol, rez-de-chaussée, 1er, 2e étage) dessinés côte à côte sur UNE image de 1 206 × 616 px (IMG_2660 : chaque niveau
  ~250 px de large, donc peu précis), 19 photos dont 4 de jardin / terrasse. La chaîne ne construit qu'UN niveau. DÉCISION
  (pilote) : app-006 n'entre PAS tout de suite dans les logements de travail ; les logements de travail sont app-001, 002,
  004, 005. Vers le milieu de la semaine, s'en servir pour le chemin « un niveau = un logement » (lire le rez-de-chaussée,
  qui a le plus de photos : salle à manger, séjour, cuisine ; `niveau_lu` / `autres_niveaux` du format) : un des trois
  logements d'examen peut être une maison, il faut que la chaîne sache au moins en faire un niveau proprement et le DIRE.
  app-007, 008, 009 : FERMÉS (`depot-de-nt.zip`), ne pas ouvrir avant le dernier jour.
- Intérêt d'app-005 pour le point 2 (les murs) : mur vert dans la chambre, murs bleu canard et carrelage dans la salle d'eau,
  cheminée, crédence, corniches.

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
