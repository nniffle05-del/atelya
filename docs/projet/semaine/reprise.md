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

## État au 04/12/2026 15:15

NT a délégué le choix des actions et de la méthode (4/12). **RÉFÉRENCE : essai n1 = 63,3/100, juge 0.5.0, réglages par
défaut** (app-001 65,8 ; app-002 66,9 ; app-004 72,2 ; app-005 61,9 ; app-006 49,5). jour16 N'EST PAS la référence (lancé
le 3/12 avec ATELYA_MEUBLES_FABRIQUES et ATELYA_PHOTO_RECOLLEE=1 : 63,9). La note est répétable à 0,1 près (n1bis).
Outils (outils/atelya/) : note_d_ensemble.py rendre | noter | comparer (écrit le VERDICT) | etalonner ; le tableau « où
partent les points » est dans note\bilan.txt ; planche_de_la_note.py ; pires_objets.py. Nuits : pc/semaine/nuit.sh (tout,
~1 h 15) ; **pc/semaine/nuit_depuis.sh <essai> <source> <étape | images>** (depuis une étape, ~40 min ; « images » = refaire
images et note d'un essai déjà là). Lancer par pc\verification\lancer_detache.ps1 … -BesoinGo 8 -Relances 1 ; le vrai journal
est `<journal>.essai`.
Dans le code depuis cet après-midi : juge 0.5 (rideaux par pan, vantail des portes) ; chantier 9a (un objet lu n'est plus
jeté : moteur/ranger_meubles.py LOIN, equipements.py LOIN_MUR_M, collisions.py LOIN_M et TV_PRES_M).

**CALCUL EN COURS : n2** (lancé 15 h 13, détaché ; journal ..\atelya\b2\semaine\n2-images.log.essai ; fin ~15 h 50) =
n1 refait depuis « meubles » avec le chantier 9a, puis images, note, comparaison à n1.

## Prochaine action

1. n2 fini : lire le VERDICT (fin du journal). Monte sans recul d'une famille → 9a GARDÉ, n2 devient la référence
   (CLAUDE.md § 5, CHANTIERS.md, planches : planche_de_la_note.py n2, pires_objets.py n2). Sinon : comprendre sur
   pires-absents.jpg quel objet « posé loin » coûte, restreindre (par ex. ne garder que télévision et équipements), ou
   retirer le changement du code.
2. Chantier 3, trancher par la note, UN essai à la fois, depuis la référence : n3 = photo recollée seule
   (ATELYA_PHOTO_RECOLLEE=1 bash pc/semaine/nuit_depuis.sh n3 <référence> meubles) : si elle monte sans recul, elle devient le
   défaut et son interrupteur est retiré. Les meubles fabriqués restent gelés (version 2). Puis retirer les interrupteurs.
3. Chantier 11 : l'appareil essayé aussi dans les pièces qui communiquent par un passage ouvert (app-006 photo 02) ; vues
   bouchées (app-002 photo 08, app-001 photo 03).
4. Chantier 10 (forme des meubles), en relisant d'abord n1\note\pires-formes.jpg.
5. Chantier 1, fin : paires au verdict connu de NT. À dire à NT au prochain point : référence 63,3 ; les erreurs corrigées
   (journal du 4/12) ; l'API de Claude attend toujours son accord écrit.
