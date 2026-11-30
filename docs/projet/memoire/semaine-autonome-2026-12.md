# La semaine en autonomie (demandée par NT le 30/11/2026)

**Demande de NT (30/11/2026)** : « J'aimerais te laisser travailler une semaine en autonomie afin d'atteindre une nette
amélioration d'ici la fin de la semaine. Il faudra que tu mettes en place plein de vérifications pour voir déjà si tu peux
tourner tout seul. […] quand je revienne, voir une nette amélioration sur tous les points, des choses qu'on n'a pas travaillé,
des plinthes, des moulures s'il y en a, vraiment tous les détails, tous les meubles, vraiment voir que le produit avance. »
Il a demandé ce dont Claude a besoin AVANT, puis a donné ses accords un par un.

## État du PC relevé le 30/11/2026 (faits)

- Sur secteur, veille et veille prolongée : jamais. Action à la fermeture du capot : non lisible → capot ouvert.
- Réseau : la Livebox (pas le partage de l'iPhone).
- Mémoire : 31,9 Go en tout (réserve agrandie en service). Disques libres : C 117 Go, D 108 Go.
- Mises à jour de Windows NON suspendues (heures actives 11 h → 2 h : redémarrage possible entre 2 h et 11 h) : à suspendre
  par NT (Paramètres → Windows Update → « Suspendre pendant 1 semaine »).
- `claude` absent de la ligne de commande : si la conversation se ferme, Claude ne peut pas se relancer seul.
- Réveil possible : CronCreate (propre à la session, ne sonne que quand Claude est au repos, perdu si la session se ferme).
- Catalogue ABO complet sur le PC : 7 641 meubles. Outil d'essai ComfyUI + TRELLIS.2 présent (`D:\Atelya-Essais\comfyui`).

## Les six accords écrits de NT (30/11/2026, donnés un par un, « Oui » à chacun)

1. **Règle « une étape à la fois, attendre la validation » SUSPENDUE pour la semaine seulement.** À la place : chaque changement
   jugé sur les trois logements (aspect dans le film, places dans Blender), gardé seulement sans recul, sauvegardé aussitôt, noté
   dans un journal de la semaine (fait, décidé seul et pourquoi, écarté) ; chaque décision prise seul reste annulable au retour.
   La règle habituelle reprend au retour de NT.
2. **L'ordre de travail**, par gêne à l'image : (1) lire toutes les photos et enchaîner les lectures ; (2) les murs : couleurs,
   crédences, carrelage mural, plinthes, corniches, moulures, rosaces d'après les photos ; (3) les sols : couleur des parquets,
   carrelages à motif ; (4) le bâti absent du plan (cloison toute hauteur, placards muraux) et les portes ouvertes ; (5) cuisines
   et salles d'eau ; (6) meubles « les mêmes » ; (7) petits objets (tapis, cadres, plantes, miroirs). Un point qui bloque : passer
   au suivant, y revenir, le dire au journal. Le vol de la caméra reste HORS de la semaine.
3. **Meubles fabriqués d'après la photo avec l'outil d'essai déjà installé** (TRELLIS.2 par ComfyUI) : seulement pour les meubles
   bien vus, les autres au catalogue ; chaque meuble fabriqué marqué « essai », interrupteur pour revenir au catalogue ; tout sur
   le PC. Réserve redite à NT : licence DINOv3 de Meta (modifiable par Meta) → avis d'un juriste avant la mise en vente ; l'accord
   vaut pour avancer et juger, pas encore pour vendre.
4. **Téléchargements** : NT a ÉLARGI la proposition (« Oui mais tu peux télécharger des choses qui ont une licence libre et
   commerciale si tu considères vraiment utiles »). Lecture de Claude, dite à NT : matières, objets 3D et modèles à licence libre
   ET commerciale, seulement si vraiment utiles au produit ; licence lue en entier (le texte) et rangée datée ; rien d'interdit à
   la vente, de fermé à l'Europe, ni derrière un compte, un formulaire ou un paiement ; chaque fichier vérifié et noté au registre
   (nom, taille, licence, usage) ; plafond que Claude se fixe : 15 Go ; RIEN qui modifie Windows ou l'environnement Python (un
   modèle est réécrit dans Atelya) ; un outil qui demanderait une vraie installation est noté au journal pour décision au retour.
   Aucune dépense, aucun envoi de photo hors du PC.
5. **Place sur le disque** : seulement si D descend sous 30 Go, supprimer dans l'ordre (a) les essais de la semaine non gardés
   (chiffres et images du juge conservés au journal), (b) les 37 anciens logements Unreal rangés le 29/11
   (`D:\Atelya-Unreal\Logements-ranges`, 29 Go). Rien d'autre ; chaque suppression notée au journal.
6. **Une branche à part pour la semaine**, créée depuis l'état du 30/11 ; la branche `etape-app-004` reste figée (comparaison
   avant / après) ; sauvegarde sur GitHub après chaque changement gardé ; rien dans `main` ; rien chez l'associé.

## Ce que Claude ne fera pas, même seul

Toucher à la partie de l'associé ; envoyer une photo hors du PC ; dépenser ; créer un compte ; régler quoi que ce soit sur un
logement d'examen ; fusionner dans `main` ; supprimer autre chose que ce que dit l'accord 5.

## Gestes de NT sur le PC avant de partir

Suspendre les mises à jour de Windows une semaine ; capot ouvert, PC surélevé, pièce aérée ; fermer Steam et les autres
conversations Claude ; laisser le mode d'autorisation tel qu'il était la nuit du 29 au 30/11 (aucun clic demandé en 4 h) ;
personne sur le PC, éditeur Unreal fermé.

## Logements nouveaux et banc de photos libres (décidé avec NT le 30/11/2026)

- **NT fournit CINQ logements complets** (plan + 5 à 10 photos + la pièce de chaque photo ; surface, hauteur sous plafond et
  orientation s'il les connaît ; pas d'adresse ni de nom ; variété demandée : ancien / récent, petit / grand, une maison si
  possible), un dossier par logement, `..\atelya\photos-clients\app-005` … `app-009`. Partage proposé par Claude (pas de
  réponse contraire de NT) : **app-005 et app-006 rejoignent le travail** (cinq logements de travail au lieu de trois) ;
  **app-007, app-008, app-009 restent FERMÉS jusqu'au dernier jour** (ni plan ni photos ouverts avant ; rien réglé dessus ;
  Atelya seul, sans vérification à l'écran : note un peu sévère, à redire). NT peut choisir lui-même lesquels restent fermés.
- **Idée de NT : des photos d'intérieurs en « open source »** pour voir des cas très variés (plafonds, murs et sols spéciaux).
  Avis donné et retenu : en COMPLÉMENT, pas à la place des logements complets (sans plan : ni maquette ni film, donc pas de
  vraie note). Un **banc de variété de 200 à 300 photos libres** monté en début de semaine (pas des milliers : Atelya est testé,
  il n'apprend pas en regardant ; la bonne réponse de chaque photo est dite par Claude), contrôle à chaque changement sur murs,
  sols, meubles, et catalogue de ce qu'Atelya doit savoir dessiner. Licences À LIRE EN ENTIER avant la première photo (pistes :
  Wikimedia Commons, Unsplash, Pexels ; AUCUNE lue au 30/11) ; jamais d'annonces aspirées ni de collection non commerciale.

## Le message de départ de NT (30/11/2026, avec les cinq logements) : pleine autonomie

Claude avait lancé la répétition trop tôt (aussitôt après le « Oui ») ; NT : « je ne t'ai pas encore envoyé les 5 logements,
ainsi le fait que je voulais t'envoyer un message avant ». Mis en pause, puis son message, mot pour mot :

> Pour cette semaine, je te laisse entièrement la main. Je souhaite que tu sois le véritable pilote : tu prends les décisions,
> gères les différentes questions et problématiques et coordonnes les actions nécessaires. Je te laisse une totale autonomie
> dans tes choix et tes arbitrages. Prends les initiatives que tu juges pertinentes, anticipe les difficultés et organise le
> travail de manière à obtenir le meilleur résultat possible. L'objectif est simple : que tu pilotes l'ensemble de la semaine
> de manière autonome et que tu mettes tout en œuvre pour atteindre le meilleur résultat possible.

Lecture de Claude : pleine autonomie sur les CHOIX et l'organisation (ordre, méthodes, arbitrages, ce qui est gardé ou écarté),
DANS le cadre des six accords et de leurs limites (pas de dépense, pas de compte, pas de photo hors du PC, rien chez l'associé,
rien dans `main`, téléchargements selon l'accord 4, ménage selon l'accord 5) : ce message ne les élargit pas.

**Les cinq dépôts reçus** (zips « Appartement A » … « E » : seulement des images IMG_xxxx.jpg, 13 / 20 / 20 / 27 / 20 ; ni
fichier « plan » à part, ni pièce de chaque photo, ni surface) : A → `app-005`, B → `app-006` (TRAVAIL, extraits dans
`..\atelya\photos-clients\app-00x\depot\`) ; C → `app-007`, D → `app-008`, E → `app-009` (EXAMEN : zip copié dans
`..\atelya\photos-clients\app-00x\depot-de-nt.zip`, NON OUVERT avant le dernier jour). La pièce de chaque photo n'étant pas
donnée, Claude la dit à la place du client (geste à la main, à noter dans la liste) ; NT n'a pas redit qu'il a les droits sur
ces images (à lui redemander au retour ; elles restent sur le PC).

## Restent à décider par NT (au 30/11/2026)

- La nuit de répétition avant le départ (réveil, absence de clic, mémoire, température, quota d'abonnement consommé en une nuit).
- Le quota de son abonnement : Claude ne peut pas le voir.

## Banc de variété de photos libres : Unsplash et Pexels ÉCARTÉS (30/11/2026, lu par un agent, à relire avant tout usage)

Pages lues le 30/11/2026 par un agent de lecture (citations courtes ; la session n'a PAS lu les textes entiers elle-même) :
licence et conditions d'Unsplash (unsplash.com/license, /terms), licence et conditions de Pexels (pexels.com/license,
/terms-of-service, « Last updated: October 20th, 2026 »).
- **Unsplash** : usage commercial permis, mais ses conditions interdisent d'accéder au service par des scripts hors de son API
  et d'utiliser les images « in connection with any machine learning and/or artificial intelligence datasets » ; la licence
  exclut de « compiler » des images pour un service semblable.
- **Pexels** : usage commercial permis, mais ses conditions interdisent la copie « bulk, large-scale or systematic » sans
  permission explicite, la collecte automatique « including without limitation for machine learning purposes », et l'accès
  « for purposes of performance benchmarking ».
- **Décision (pilote)** : ni l'un ni l'autre pour un jeu d'essai de 200 à 300 photos servant à éprouver un logiciel de vision ;
  rien n'a été téléchargé. Reste possible : Wikimedia Commons (licence à vérifier FICHIER PAR FICHIER : CC0, CC BY, CC BY-SA ;
  crédits à garder). Pas prioritaire cette semaine : la variété vient d'abord des cinq logements donnés par NT (une centaine
  de photos). À redire à NT au retour (c'était son idée du 30/11).
