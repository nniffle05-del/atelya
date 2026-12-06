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

## Prochaine action (état 22 h 40)

**NT a dit OUI (6/12, 22 h) : les SOLS d'abord (chantier 42), puis la SORTE DES FENÊTRES (41) ; cheminées, placards
encastrés, radiateurs, marches = dans la base (chantier 44).** L'état des lieux : CHANTIERS.md § 0 ; planches
`../atelya/b2/semaine/n6/base/`. Rien sur les meubles ni sur l'atelier tant que NT n'a pas dit que la base est bonne.

**CALCUL EN COURS : n8** = `ATELYA_CALIBRAGE_SOLS=0 bash pc/semaine/nuit_depuis.sh n8 n6 sols` puis
`note_d_ensemble.py base n8`, lancé à 22 h 37 par l'outil Bash en fond (journaux `../atelya/b2/semaine/n8-nuit.log.essai`
et `n8-base.log` ; fin vers 23 h 40). NE PAS toucher à `moteur/` ni aux .sh d'ici là.

Ce qu'on sait des sols (trouvé le 6/12 au soir) :
- **Cause 1 (en mesure par n8)** : `moteur/calibrage_sols.py` multiplie la teinte du sol de chaque pièce par un facteur
  mesuré dans un ANCIEN FILM UNREAL (`<lecture>/calibrage-sols.json`, jusqu'à ×1,8 ou ×0,6 par canal ; seulement les pièces
  vues par ce film). Dans Blender, où tout se juge depuis le § 00, cela fausse la couleur et la rend différente d'une pièce à
  l'autre (app-002 chambre_1 ×[0,86 ; 0,94 ; 1,56] = violacé ; app-006 séjours ×1,3 à 1,8 = blond ; cuisine d'app-006 ×0,6).
- **Cause 2** : un carrelage lu « carreaux, uniforme » sans « motif net » ne reçoit AUCUN sol (`sol: null` dans
  logement-sols.json : cuisine et salle de bains d'app-004, salles d'eau d'app-002) → sol par défaut de `moteur/habillage.py`
  (beige à cabochons), sans la couleur de la photo. À suivre : `moteur/reconnaitre_sols.py` vers les lignes 500-520 et
  860-905, `moteur/motif_photo.py`.
- **Cause 3** : matière de carrelage mal choisie (tomettes de la cuisine d'app-006 → « pierre_damier_claire » ; cuisine
  d'app-002 → « pierre_beige »). Les hexagones blancs d'app-004 sont LUS « carreaux, uniforme » (la lecture n'a pas le mot).
- **Cause 4** : veinage du bois artificiel (parquet sur mesure : grosses veines, lames en damier de teintes).

1. **n8 fini** : lire le VERDICT (famille « sol » surtout) et REGARDER les planches `../atelya/b2/semaine/n8/base/` contre
   celles de n6, pièce par pièce. Si les sols montent sans recul : retirer le calibrage d'après le film de la chaîne
   (`outils/atelya/de_l_ecran_au_film.py` vers la ligne 320 ; noter au chantier 53 que la couleur des sols sera à régler côté
   Unreal quand le film reviendra), n8 = référence, pousser. Sinon comprendre.
2. Puis la cause 2 (carrelages unis sans sol), mesurée de la même façon (`nuit_depuis.sh <essai> <référence> sols`).
3. Montrer à NT les sols avant / après (planches), et attendre son regard avant de passer aux fenêtres.
