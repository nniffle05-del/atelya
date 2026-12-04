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
  modifier un script .sh en cours ; **ne pas modifier `moteur/` pendant qu'une nuit tourne** ; lire l'horloge avant d'écrire
  une heure (`date +%H:%M`).
- Dans l'outil Bash, une barre oblique inverse dans un texte Python est mangée : écrire les fichiers avec Write.
- Journal pour NT : `docs/projet/semaine/journal.md`, court. Un point par semaine à NT (note, trois images, décisions).

## État au 04/12/2026 14:25

NT a délégué le choix des actions et de la méthode (4/12). La note d'ensemble existe (juge 0.4.0) : **jour16 = 62,8/100**.
Outils : outils/atelya/note_d_ensemble.py (rendre | noter | comparer | etalonner), planche_de_la_note.py (planche annotée),
**pires_objets.py** (photo | maquette des pires objets : `<essai>\note\pires-formes.jpg`, `pires-absents.jpg`).
Ce que les planches ont montré (écrit dans CHANTIERS.md) : ~20 objets LUS puis JETÉS par la chaîne (« retiré », « non posé ») ;
appareils mal placés d'app-006 ; DEUX erreurs du juge (rideaux lus pan par pan, vantail des portes).

**CALCUL EN COURS : la nuit « n1 »** (lancée 13 h 30, détachée ; vrai journal : ..\atelya\b2\semaine\n1-nuit.log.essai ;
fin vers 15 h : « nuit finie »). Même code que jour16 : mesure la STABILITÉ. NE PAS toucher moteur/ ni les .sh avant sa fin.

**DEUX CORRECTIONS PRÊTES, PAS ENCORE APPLIQUÉES** (branches locales, faites dans une copie à part ; tests réussis) :
- `juge-0-5` (67ea892) : juge 0.5.0 = rideaux jugés pan par pan + voilage, vantail des portes ouvertes. Essai à blanc sur
  jour16 : 9 rideaux « absents » sur 10 retrouvés, 1 porte sur 7.
- `chantier-9a` (b586f6b, posée sur juge-0-5) : un objet lu n'est plus jeté (meuble cherché jusqu'à 2 m, équipement jusqu'à
  4 m, accroché jusqu'à 2,5 m, télévision sur le meuble porteur le plus proche à 1,5 m).

## Prochaine action

1. n1 finie : lire n1\note\bilan.txt et la comparaison avec jour16 (même juge 0.4.0) = le bruit de fond de la note ; l'écrire
   dans CHANTIERS.md. Au-delà de 1,5 point par logement : en chercher la cause avant tout.
2. `git merge --ff-only juge-0-5` ; tests ; renoter jour16 ET n1 avec le juge 0.5 (jour16 : options --rendus / --fiches vers
   tmp-blender, voir journal) : nouvelle référence ; mettre à jour CLAUDE.md § 5, CHANTIERS.md, journal (dire à NT que la
   règle a changé une fois).
3. `git merge --ff-only chantier-9a` ; essai « n2 » = copie de n1 refaite DEPUIS l'étape meubles (12 s par logement :
   --depuis meubles) puis rendre + noter + comparer à n1. Lire dans les journaux quels objets sont maintenant gardés. Gardé
   seulement si la note monte sans recul d'une famille ; sinon retirer le changement.
4. Chantier 11 (appareils mal placés : app-006 photos 02 et 04 d'abord), puis chantier 10 (forme des meubles).
5. Chantier 1, fin : paires au verdict connu de NT. Chantier 3 : interrupteurs recensés dans CHANTIERS.md.
