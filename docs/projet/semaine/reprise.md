# Carnet de reprise (écrit par Claude, pour Claude) — COURT : l'état, la prochaine action

À LIRE À CHAQUE RÉVEIL. Le REMPLACER à chaque changement d'état (ne pas l'allonger). L'ancien carnet de la semaine :
`docs/projet/historique/reprise-semaine-2026-11-30--12-03.md`.

## Les règles, en bref

- **NOUVELLE CHAÎNE (décision de NT, 6/12/2026)** : CLAUDE.md § 000 point 4 et `docs/projet/memoire/nouvelle-chaine-2026-12-06.md`.
  Atelya = la STRUCTURE juste (tout sauf les meubles) + des MEUBLES DE BASE (sorte, place, dimensions) ; les VRAIS meubles à
  la main dans un atelier Blender simple À CONSTRUIRE ; puis film et vérification humaine. Plus de temps sur la ressemblance
  des meubles. Le travail : `docs/projet/CHANTIERS.md` § 0 (chantiers 40 à 53).
- La méthode : CLAUDE.md § 000 (une note, une seule chaîne, une seule liste). Un changement gardé = la note monte sans recul.
- Branche `semaine-autonome` ; commit + push après chaque changement gardé ; rien dans `main` ; rien chez l'associé.
- AUCUN tournage Unreal (§ 00) tant qu'un logement n'a pas été fini à la main et jugé bon par NT.
- Accord écrit de NT toujours requis : dépense, compte, clé, installation, envoi de photo hors du PC, fusion dans `main`.
- Ne pas ouvrir app-007, app-008, app-009 avant le chantier 30.
- Avant un long calcul : `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\sante.ps1` (0 alerte) ; ne jamais
  modifier un script .sh en cours ; **ne pas modifier `moteur/` pendant qu'une nuit tourne** ; lire l'horloge avant d'écrire
  une heure (`date +%H:%M`).
- Dans l'outil Bash, une barre oblique inverse dans un texte Python est mangée : écrire les fichiers avec Write.
- Le 6/12 au soir, le lancement détaché (`lancer_detache.ps1`) a été REFUSÉ par le contrôle des permissions de la session :
  les nuits se lancent par l'outil Bash en tâche de fond (`bash pc/semaine/nuit_depuis.sh … > <journal>.essai 2>&1`), elles
  meurent si la session se ferme. Ne pas chercher à contourner ; le dire à NT si cela gêne.
- Journal pour NT : `docs/projet/semaine/journal.md`, court, sans jargon. Un point par semaine à NT.

## État au 06/12/2026 21:30

- **NT a ARRÊTÉ Claude parti seul, puis l'ordre a été décidé AVEC lui** : LA BASE D'ABORD (murs, sols, fenêtres et leurs
  mesures, rideaux, vue par les fenêtres), jugée VIDE (maquette sans meubles à côté de chaque photo) et PAR NT ; les meubles
  et l'atelier ENSUITE seulement ; pas de vérification humaine séparée de la base. **Quand NT dit « discutons », on discute :
  proposer, attendre son « vas-y », puis agir. Un réveil automatique ne vaut jamais « vas-y ».**
- **RÉFÉRENCE : n6 = 64,5/100, juge 0.5.0** (app-001 66,2 ; app-002 66,9 ; app-004 72,8 ; app-005 63,3 ; app-006 53,1).
  Familles de la base sur 100 : ouvertures 55 à 79, sol 44 à 66, murs 61 à 86 (tableau : CHANTIERS.md § 0).
- Le code de semaine-autonome = celui de n6 (la fusion du 9d a été RETIRÉE, jamais mesurée ; elle reste sur la branche
  `chantier-9d`, worktree `../atelya-code-9d`). Un essai n7 à moitié fait traîne dans `../atelya/b2/semaine/n7` : à supprimer.
- **Commande nouvelle** : `note_d_ensemble.py base <essai> [logements]` = la maquette SANS AUCUN MEUBLE vue depuis chaque
  photo (`<essai>/<logement>/base-vide/rendus/`) et une planche photo | base par photo (`<essai>/base/<logement>-<photo>.jpg`).
- **CALCUL EN COURS : l'état des lieux** = `note_d_ensemble.py base n6`, lancé à 21 h 26 par l'outil Bash en fond, journal
  `../atelya/b2/semaine/n6-base.log` (fin vers 22 h 15). Ne pas toucher à `moteur/` ni à l'outil d'ici là.
- Ce qui existe déjà pour la base : plinthes (bois, carrelage, aucune) et corniches (aucune, simple, moulure) lues sur les
  photos et posées pièce par pièce (`moteur/habillage.py`, `moteur/murs_photos.py`) ; faïence et carrelage de mur posés ;
  boiserie, papier peint, brique, pierre, miroir : LUS mais pas encore posés ; sens des lames : `moteur/sens_des_lames.py`.

## Prochaine action

1. **État des lieux fini** (`code=0` à la fin du journal) : REGARDER chaque planche de `../atelya/b2/semaine/n6/base/`, une à
   une, et écrire dans CHANTIERS.md (chantier 39) la liste de ce qui est faux dans la base, logement par logement : fenêtres
   (sorte, place, taille), rideaux, vue dehors, sols (matière, sens, couleur), murs (couleur, habillage), plinthes, moulures.
   Dire d'abord ce qui est faux. Journal pour NT.
2. **MONTRER À NT** (c'est lui qui juge la base) : les planches les plus parlantes et la liste. **S'ARRÊTER LÀ et attendre
   ce qu'il en dit** : l'ordre des corrections se décide avec lui. Ne pas commencer les chantiers 40 à 43 de son propre chef.
   (Un réveil automatique qui arrive à ce stade : ne rien lancer de plus, redire à NT que les images l'attendent.)
3. Rien sur les meubles ni sur l'atelier (chantiers 45, 50) tant que NT n'a pas dit que la base est bonne.
4. À demander à NT quand il regardera : cuisine et salle de bains, dans la base ou à la main ? Ce qui le gêne dans l'écran
   de vérification du plan ? (Plus tard : qui fait l'atelier et en combien de temps, d'où viennent les vrais meubles ; l'API
   de Claude attend toujours son accord écrit ; dossier vide C:/atelya ; points juridiques.)
