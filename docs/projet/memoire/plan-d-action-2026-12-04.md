# Analyse du projet et plan d'action proposé à NT (4/12/2026, 13 h)

Demande de NT (4/12/2026) : « J'ai l'impression ces dernières semaines qu'on rame […] Analyse tout le projet depuis le début
[…] mets en place un plan d'action concret […] moi je ne m'y connais pas en code, tu vas sûrement approuver ce que je dis
alors qu'au final c'est une très mauvaise solution. » STATUT : NT a répondu le 4/12 « Je veux qu'à partir de ton analyse tu choisisses toi-même les actions et comment mener à bien ce projet » → Claude a décidé (CLAUDE.md § 000, docs/projet/CHANTIERS.md) : V1 = meubles du même genre ; fondations d'abord ; API : attend toujours l'accord écrit de NT (dépense).

## 1. Constat (vérifié)

- 15/11 : app-004, premier logement jamais vu, de A à Z : ~45/100.
- 29/11 : même logement estimé ~60/100 à l'œil après deux semaines de corrections ; MAIS le 30/11, refaits par la chaîne
  d'Atelya SEULE : app-001 ~38, app-002 ~50, app-004 ~58. Une partie des progrès n'existait que dans des maquettes
  assemblées par des scripts de vérification.
- 30/11 → 3/12 : 215 enregistrements en 4 jours, 16 essais complets (jour0 … jour16), aucune note d'ensemble remesurée.
- Acquis réels : chaîne du plan au film sans geste, place des photos, sols, fenêtres, rideaux, équipements, lectures
  enchaînées.

## 2. Causes

1. Pas de note d'ensemble : plus d'une centaine d'outils de mesure (`pc/verification/`), chacun pour une étape ; progrès
   locaux (tringle 0,23 → 0,03) sans effet sur la note du logement.
2. Les détails avant le gros : plus d'une semaine sur fenêtres et rideaux alors que le défaut n° 1 de l'état des lieux est
   « meubles pas les mêmes » (~32 vues sur 39), puis sols, puis murs.
3. Deux chaînes en parallèle (scripts de vérification contre chaîne officielle).
4. Deux moteurs d'image (Blender → Unreal le 18/11 → Blender le 3/12) : sens des parquets corrigé trois fois, vue par les
   fenêtres, géométrie simplifiée ; un film = 3 h.
5. Mémoire = journal (CLAUDE.md : 320 000 caractères) ; les « restes » de chaque étape écrits en prose, jamais repris dans
   l'ordre → oubliés puis recorrigés.
6. NT choisit les méthodes et Claude suit (CGTrader, photo recollée, parquet sur mesure) ; règle 24 pas assez appliquée.
7. Cible « chaque meuble identique » = problème de recherche (8 Go de carte, licences) ; pendant ce temps la lecture
   automatique du plan (cœur de la promesse) n'a pas bougé depuis le 8/11 : Claude lit plans et photos à la main.

## 3. Plan d'action

1. Définir la V1 vendable (décision NT). Recommandation : meubles « du même genre » (sorte, taille, place, couleur, style
   proche) ; murs, sols, fenêtres, cuisine, salle de bains justes ; meuble identique = V2. Seuil de note pour revenir au film.
2. Note d'ensemble automatique chaque nuit (3-4 jours) : inventaire vérifié une fois par logement de travail (sols, murs,
   fenêtres, chaque meuble, cuisine, salle de bains) ; chaque nuit la chaîne refait tout seule, note objet par objet
   (présent / sorte / place / couleur) ; note /100 par logement et par famille ; un changement gardé seulement si la note
   d'ensemble monte sans recul. Remplace les petits juges.
3. Une seule chaîne, une seule liste : plus d'essai monté à côté de la chaîne ; CLAUDE.md réduit aux règles et à l'état
   (histoire en archives) ; UNE liste des chantiers (gain attendu en points, coût en jours, statut) où entre chaque reste.
4. Retirer la main : lecture du plan et des photos par l'API de Claude (décision de lancement du 8/11 et du 16/11), coût
   mesuré ; puis app-007 dans la chaîne sans Claude. Accord NT : clé hors dépôt, plafond de dépense.
5. Travail par impact : chaque lundi les 2-3 chantiers en tête ; arrêt d'un chantier qui ne fait pas monter la note en
   2 jours. Ordre probable : meubles du même genre (catalogue par ressemblance), cuisines et salles de bains, couleur des
   sols et des murs, petits objets.
6. Examen toutes les deux semaines sur des logements jamais vus (app-007, 008, 009 fermés jusque-là).
- Blender seul atelier (§ 00) ; Unreal au seuil fixé en 1.

## 4. Rôles

NT : le quoi (cible, grandes priorités, dépenses, accords), juge une fois par semaine sur planche fixe + note. Claude : le
comment ; dit non chiffre à l'appui avant de faire ; idées de méthode de NT = essais mesurés. Un point par semaine au lieu
d'une validation par étape.

## 5. Questions posées à NT

1. V1 = meubles du même genre, identique plus tard ? (recommandé : oui)
2. Accord de principe pour l'API de Claude (plan + photos), plafond de dépense ?
3. Commencer par les points 2 et 3 (une semaine sans gain visible à l'image, pour pouvoir enfin mesurer l'avancée) ?
