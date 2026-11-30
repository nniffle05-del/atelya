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

## EN PAUSE (30/11/2026, ~10 h 15) : NT VEUT ENVOYER UN MESSAGE ET LES CINQ LOGEMENTS AVANT QUE LE TRAVAIL COMMENCE

Claude avait lancé la répétition aussitôt après son « Oui » (il pensait « cette nuit », et voulait d'abord écrire). NT :
« je ne t'ai pas encore envoyé les 5 logements, ainsi le fait que je voulais t'envoyer un message avant ». Le réveil
(CronCreate) est SUPPRIMÉ. Ne rien lancer, ne rien reprendre avant son message. À sa reprise : recréer le réveil.
Leçon : un « Oui » à « voulez-vous X, et si oui, quand ? » ne dit pas quand : redemander avant de démarrer.

## Où j'en suis

- **Point en cours : 1. Lire toutes les photos et enchaîner les lectures** (commencé le 30/11 à 8 h 30).
- Calcul en cours (30/11, 10 h 30) : `bash pc/semaine/chaine_des_logements.sh point1 meubles` (tâche de fond de la
  conversation, PAS détachée ; sortie `..\atelya\b2\semaine\point1\chaine-meubles.txt`, logements dans
  `..\atelya\b2\semaine\point1\<logement>\`). S'il a disparu (réveil sans résultat) : le relancer, il est court (~30 min).
- Prochaine action : quand il finit, comparer chaque `logement-meuble.json` à celui de l'état des lieux
  (`..\atelya\b2\etat-des-lieux\<logement>\logement-meuble.json`, outil `pc/verification/comparer_logements.py`) : app-001 et
  app-004 ne doivent changer que par les fenêtres nouvellement lues ; app-002 doit gagner la salle d'eau et le placard de la
  chambre 1 ; 0 collision partout. Puis planches Blender (`pc/verification/planches_avant_apres.py`, places : règle 25) des
  photos 11, 12, 13, 06 d'app-002, avant = état des lieux. Puis tests du sujet, commit, push, journal. Ensuite le film
  d'app-002 (salle d'eau : nouvelle sorte d'objets = l'aspect peut changer → un tournage, détaché) ; puis le point 2 (murs).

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
- Leçon : toujours `bash -n <script>.sh` avant de lancer un nouveau script (une apostrophe dans `${1:?…}` a fait perdre 10 min).

## Décisions prises seul (à redire à NT)

(aucune encore)
