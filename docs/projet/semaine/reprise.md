# Carnet de reprise (écrit par Claude, pour Claude) — COURT : l'état, la prochaine action

À LIRE À CHAQUE RÉVEIL. Le REMPLACER à chaque changement d'état (ne pas l'allonger). L'ancien carnet de la semaine :
`docs/projet/historique/reprise-semaine-2026-11-30--12-03.md`.

## Les règles, en bref

- La méthode : CLAUDE.md § 000 (une note d'ensemble, une seule chaîne, une seule liste `docs/projet/CHANTIERS.md`).
- Branche `semaine-autonome` ; commit + push après chaque changement gardé ; rien dans `main` ; rien chez l'associé.
- AUCUN tournage Unreal (§ 00). Tout se juge dans Blender, par la chaîne seule.
- Accord écrit de NT toujours requis : dépense, compte, clé, installation, envoi de photo hors du PC, fusion dans `main`.
- Ne pas ouvrir app-007, app-008, app-009 avant le chantier 30.
- Avant un long calcul : `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\sante.ps1` (0 alerte) ; ne jamais
  modifier un script .sh en cours ; lire l'horloge avant d'écrire une heure (`date +%H:%M`).
- Journal pour NT : `docs/projet/semaine/journal.md`, court. Un point par semaine à NT (note, trois images, décisions).

## État au 04/12/2026 13:11

NT a délégué le choix des actions et de la méthode (4/12). Fait ce jour : analyse et plan
(`docs/projet/memoire/plan-d-action-2026-12-04.md`), CLAUDE.md rangé (histoire en archive), liste CHANTIERS.md ouverte.
Aucun calcul ne tourne. Dernier essai des maquettes : `..\atelya\b2\semaine\jour16\`.

## Prochaine action : CHANTIER 1, la note d'ensemble

1. Écrire `outils/atelya/note_d_ensemble.py` (+ `moteur/note_d_ensemble.py`, tests) : pour chaque photo placée d'un essai
   (`..\atelya\b2\semaine\<essai>\<logement>\`), la vérité = la lecture de la photo (`..\atelya\lectures-photos\<logement>\` :
   rectangles numérotés, sorte, couleur, masques SAM 2) ; la maquette = ses objets projetés dans l'appareil de la photo + le
   rendu Blender du même endroit (ceux des planches). Par objet lu : présent ? à sa place (recouvrement des rectangles) ? à sa
   taille ? de sa couleur (découpe de la photo contre découpe du rendu) ? ressemblant (œil DINOv2 sur les deux découpes) ?
   + sol, murs, fenêtres ; + objets de la maquette en trop. Sortie : /100 par logement et par famille, tableau, JSON.
   Bases à relire avant : `outils/atelya/banc_fidelite.py`, `pc/semaine/planches_deux_essais.sh`.
2. Contrôler le juge sur des paires dont le verdict de NT est connu (jour10 → jour16 : cuisine d'app-002 mieux ; photo
   recollée d'app-001 du 3/12 : pire ; chaises blanches d'app-004 jour11 : recul…) : il doit pencher du même côté 8 fois sur 10.
3. Première mesure sur jour16 → l'écrire dans CHANTIERS.md et CLAUDE.md § 5, reclasser la section B.
4. Verser dans CHANTIERS.md § F les restes de `docs/projet/historique/restes-extraits-2026-12-04.md` quand l'extraction est finie.
