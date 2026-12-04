# Les chantiers d'Atelya : LA liste (ouverte le 4/12/2026)

Règles (CLAUDE.md § 000) : on travaille le HAUT de la liste ; tout reste, défaut vu ou idée entre ici en UNE ligne, dans le même
tour ; un chantier qui n'a pas fait monter la note d'ensemble en 2 jours est ARRÊTÉ et noté ; un changement n'est gardé que si
la note d'ensemble monte sans recul d'une famille. États : À FAIRE, EN COURS, FAIT (date, gain mesuré), ARRÊTÉ (date, pourquoi),
GELÉ (pas avant la version 1).

**Cible : la version 1 vendable** = volumes, ouvertures, sols, murs, fenêtres, rideaux, cuisine et salle de bains justes ;
meubles du même genre (sorte, place, taille, couleur, forme proche). **Seuil pour proposer à NT le retour du film** (provisoire,
à fixer à la première mesure) : note d'ensemble ≥ 75 sur les logements de travail ET ≥ 65 sur un logement jamais vu.

**Dernière note d'ensemble : 54,6/100** (essai jour16, juge 0.2.0, 4/12/2026) : app-001 57,2 ; app-002 59,1 ; app-004 66,6 ;
app-005 48,9 ; app-006 41,2. Stabilité de la note d'un calcul à l'autre : mesure en cours (nuit « n1 »).

**Où partent les 45 points perdus** (moyenne des cinq logements ; détail dans le bilan de la note de l'essai jour16) :

| Famille | Points perdus | dont absent | dont en trop | dont présent mais pas pareil (place, couleur, forme) |
|---|---|---|---|---|
| Meubles | 19,0 | 3,7 | 5,9 | 9,4 |
| Accrochés (luminaires, tableaux, miroirs, télévisions, lampes) | 7,4 | 3,2 | 2,1 | 2,1 |
| Ouvertures (fenêtres, portes, rideaux) | 6,1 | 4,8 | 0 | 1,2 |
| Cuisine | 4,4 | 1,9 | 0,7 | 1,8 |
| Murs | 3,1 | | | 3,1 |
| Décor (tapis, plantes, cheminée, radiateurs) | 2,5 | 1,2 | 0,6 | 0,8 |
| Sol | 2,0 | | | 2,0 |
| Salle d'eau | 0,9 | 0,4 | 0,2 | 0,3 |

Plafond actuel : avec la photo elle-même à la place de l'image de la maquette (aspect parfait), la note serait 58 à 80 selon
le logement : le reste se perd en objets absents, en trop ou déplacés. Les pires photos : app-002 08 (25), app-006 02 (19),
app-005 09 (18), app-001 10 et 03 (37-38).

## A. Les fondations (d'abord : sans elles on ne sait pas si on avance)

| n° | Chantier | Fini quand | Coût | État |
|---|---|---|---|---|
| 1 | **La note d'ensemble** : par photo, chaque objet LU sur la photo comparé à la maquette vue du même endroit (présent, place, taille, couleur, ressemblance de la découpe), + sol, murs, fenêtres, + objets en trop ; par famille et /100 par logement | elle tourne sur les 5 logements, et elle penche comme NT sur ≥ 8 paires avant / après connues sur 10 | 3-4 j | EN COURS (4/12 : juge 0.2.0 écrit, testé, première mesure 54,6 ; contrôles sûrs réussis sur les 5 logements : photo parfaite > maquette > image d'une autre photo > maquette vide ; RESTE : stabilité d'un calcul à l'autre, paires au verdict connu de NT, planche annotée par photo) |
| 2 | **La nuit automatique** : chaque nuit chaîne + planches + note sur tous les logements ; le matin un tableau (note, familles, ce qui a monté ou baissé) | un tableau par matin sans geste | 0,5 j | EN COURS (4/12 : `pc/semaine/nuit.sh <essai> <essai d'avant>` écrit, première nuit « n1 » lancée ; reste le tableau du matin et le lancement sans geste) |
| 3 | **Une seule chaîne** : trancher par la note puis RETIRER du code les essais éteints (photo recollée, cuisine neuve, meubles fabriqués → V2) ; ranger à part les outils de mesure qui ne servent plus (`pc/verification/`, plus de 100) | plus aucun interrupteur d'essai dans la chaîne ; liste courte des outils gardés | 1 j | À FAIRE (après 1) |
| 4 | **La mémoire rangée** : CLAUDE.md court (320 000 → 46 000 caractères), histoire en archive, restes extraits de l'histoire et versés ici | fait + restes triés dans cette liste | 0,5 j | EN COURS (4/12 : CLAUDE.md fait ; 169 restes ouverts et 42 inconnus extraits dans `historique/restes-extraits-2026-12-04.md` ; RESTE : les verser ici, § F) |

## B. La maquette (reclassée le 4/12 d'après les points perdus ; les n° 8 et 9 sont nouveaux, trouvés par la note)

| n° | Chantier | Ce qu'on voit de faux | État |
|---|---|---|---|
| 8 | **Meubles en trop** (5,9 points) : meubles de la maquette que la photo ne montre pas (doublons d'une photo à l'autre, meubles vus à travers un mur, appareil mal placé) : d'abord comprendre lesquels, sur les cinq logements | 86 meubles en trop pour 198 présents | À FAIRE (premier) |
| 9 | **Ouvertures absentes** (4,8 points) : fenêtres, portes et rideaux lus sur la photo et pas retrouvés à leur place dans la maquette (place de l'appareil ? portes ouvertes ? rideaux non posés ?) : comprendre d'abord | 64 présentes sur 106 lues | À FAIRE |
| 10 | **Meubles du même genre** (9,4 points) : le modèle du catalogue le plus proche en FORME (pas seulement la sorte), à la taille mesurée, à la couleur de la photo ; là où le catalogue est maigre (lits, chevets, tables, chaises simples), meubles dessinés par Atelya d'après la forme dite par la lecture | ~32 vues sur 39 (30/11) ; lit à cadre métallique noir (app-002 photo 14) ; lampes, chevets | À FAIRE |
| 11 | **Vues bouchées, petites pièces** : appareil ou meuble mal placé qui bouche la vue | app-002 photos 02 (panneaux gris) et 08 (réfrigérateur), app-004 photo 06 | À FAIRE |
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

## F. Petits restes en attente de tri

À verser ici depuis `docs/projet/historique/restes-extraits-2026-12-04.md` (extraction en cours le 4/12) : chacun rejoint un
chantier ci-dessus, ou la section E, ou est rayé.

## Journal de la liste (une ligne par décision)

- 4/12/2026 : première note d'ensemble 54,6 ; section B reclassée par points perdus (meubles 19, accrochés 7,4, ouvertures 6,1, cuisine 4,4, murs 3,1, décor 2,5, sol 2,0, salle d'eau 0,9).
- 4/12/2026 : liste ouverte ; cible V1 « meubles du même genre » décidée par Claude (délégation de NT du 4/12) ; examens
  app-007 à 009 repoussés après les fondations (sans note d'ensemble, un logement jamais vu serait dépensé pour rien).
