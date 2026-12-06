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

## État au 06/12/2026 21:15

- **RÉFÉRENCE : n6 = 64,5/100, juge 0.5.0** (app-001 66,2 ; app-002 66,9 ; app-004 72,8 ; app-005 63,3 ; app-006 53,1).
  Familles de la structure sur 100 : ouvertures 55 à 79, sol 44 à 66, murs 61 à 86 (tableau : CHANTIERS.md § 0).
- Outils (outils/atelya/) : note_d_ensemble.py rendre | noter | comparer ; planche_de_la_note.py ; pires_objets.py ;
  paires_a_l_aveugle.py. Nuits : pc/semaine/nuit.sh <essai> <avant> [logements] ; pc/semaine/nuit_depuis.sh <essai> <source>
  <étape | images> (~40 min).
- **Chantier 9d FUSIONNÉ dans semaine-autonome (commit de fusion, PAS encore poussé tant que non mesuré) ; CALCUL EN COURS :
  n7** = `nuit_depuis.sh n7 n6 meubles`, lancé à 21 h 11 par l'outil Bash en fond, journal
  `../atelya/b2/semaine/n7-nuit.log.essai` (fin vers 21 h 50). NE PAS toucher à `moteur/` ni aux .sh d'ici là.
- Branche `chantier-11` (passage ouvert, places par les lignes) : non gardée le 4/12 (n3 63,7), à reprendre au chantier 45
  (`git checkout chantier-11`, `git merge semaine-autonome`, `git revert` des deux « Revert »), à mesurer sur app-006 seul.
- Ce qui existe déjà pour la structure : plinthes (bois, carrelage, aucune) et corniches (aucune, simple, moulure) lues sur
  les photos et posées pièce par pièce (`moteur/habillage.py`, `moteur/murs_photos.py`) ; faïence et carrelage de mur posés ;
  boiserie, papier peint, brique, pierre, miroir : LUS mais pas encore posés ; sens des lames : `moteur/sens_des_lames.py`.

## Prochaine action

1. **n7 fini** : lire le VERDICT à la fin du journal. Monte sans recul d'une famille → 9d GARDÉ, n7 = référence, pousser,
   mettre à jour CLAUDE.md § 5 et CHANTIERS.md ; sinon `git revert -m 1 <fusion>` et le noter. Puis
   `git worktree remove ../atelya-code-9d` et supprimer la branche chantier-9d (locale et origin).
2. **Chantier 40, la note de la structure et des places (juge 0.6)** dans `moteur/note_d_ensemble.py` : deux notes écrites
   côte à côte, STRUCTURE (ouvertures et rideaux, sol, murs ; y ajouter ce que le juge ne regarde pas encore : sens des
   lames, plinthes, moulures, habillages lus) et PLACES (meubles, cuisine, salle d'eau, accrochés, décor : présent, place,
   taille seulement ; ni forme ni couleur). Renoter la référence (mode `noter`, sans refaire les images). Sortir le tableau
   « ce qui est faux dans la structure », logement par logement, et regarder les pires images une à une.
3. **Chantier 50, l'atelier des meubles** : premier jet sur app-004 (la meilleure maquette). Maquette rangée (structure
   verrouillée, meubles par pièce), panneau « Atelya » en français (liste des meubles de la pièce, remplacer, glisser au sol,
   tourner, coller au mur, voir comme sur la photo, contrôle des collisions, « j'ai fini »), gestes gardés dans un fichier.
   Blender du PC : `..\\atelya\\blender-5.2.2\\blender.exe`, lancé avec un script (rien d'installé). Le montrer à NT dès qu'il
   tient debout : c'est LUI qui doit s'en servir, chronomètre en main.
4. Ensuite, par points perdus : 41 (fenêtres, portes, rideaux absents ou décalés), 42 (sols : couleur, sens, motifs),
   43 (murs, habillages lus non posés), 45 (meubles de base : chantier-11).
5. **Au prochain point avec NT** : la référence 64,5 ; ses trois décisions (qui fait l'étape à la main et en combien de
   temps ; d'où viennent les vrais meubles ; cuisine et salle de bains) ; ce qui le gêne dans l'écran de vérification du
   plan (chantier 51) ; l'API de Claude attend toujours son accord écrit ; dossier vide C:\\atelya ; points juridiques.
