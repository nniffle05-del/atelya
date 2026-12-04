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

## État au 04/12/2026 16:31

NT a délégué le choix des actions et de la méthode (4/12). **RÉFÉRENCE : essai n2b = 64,0/100, juge 0.5.0, réglages par
défaut** (app-001 65,7 ; app-002 66,7 ; app-004 72,3 ; app-005 63,1 ; app-006 52,3 ; n1, avant le 9a restreint : 63,3).
jour16 N'EST PAS une référence. La note est répétable à 0,1 près.
Outils (outils/atelya/) : note_d_ensemble.py rendre | noter | comparer (écrit le VERDICT) ; tableau « où partent les
points » dans note/bilan.txt ; planche_de_la_note.py ; pires_objets.py ; **paires_a_l_aveugle.py faire <A> <B> | verdict
<B> 1 2 p …** (contrôle du juge par NT au point hebdomadaire : aucune paire jugée par NT dans l'historique). Nuits :
pc/semaine/nuit.sh <essai> <avant> [logements] (tout, ~1 h 15) ; pc/semaine/nuit_depuis.sh <essai> <source> <étape |
images> (~40 min). Lancer par pc/verification/lancer_detache.ps1 … -BesoinGo 8 -Relances 1 ; vrai journal : `<journal>.essai`.

Gardé aujourd'hui : 9a restreint (commit 4440efe). Dans le code mais PAS ENCORE MESURÉ : chantier 11 (fusion 2cbf9a6 de la
branche `chantier-11`) : passage ouvert là où un mur s'arrête (caler_photos.py `_morceaux`, SANS_MUR_M, MUR_ABSENT_M,
COTE_OUVERT_M 4,0) ; « autres_places » du calage essayées par l'affinage quand les lignes refusent la place choisie.

**CALCUL EN COURS : n3** (nuit complète, lancée 16 h 30, détachée ; journal ../atelya/b2/semaine/n3-nuit.log.essai ;
ordre app-006, 001, 002, 004, 005 ; fin ~17 h 50) = toute la chaîne avec le chantier 11, comparée à n2b.
NE PAS toucher à moteur/ ni aux .sh d'ici là.

## Prochaine action

1. n3 fini : lire le VERDICT, puis dans chaque <logement>-chaine.log de n3 les lignes « refusent la place du calage »
   (chaque photo déplacée se regarde : planche_de_la_note.py n3, et la paire n2b / n3 de la photo). Monte sans recul d'une
   famille → chantier 11 GARDÉ, n3 = référence (CLAUDE.md § 5, CHANTIERS.md, planches). Sinon : `git revert -m 1 2cbf9a6`
   (ou ne retirer que la moitié qui coûte : passage ouvert d'un côté, autres places de l'autre : les mesurer séparément),
   noter dans CHANTIERS.md. Supprimer ensuite la branche chantier-11 (locale et distante).
2. Chantier 3 : photo recollée seule depuis la référence (ATELYA_PHOTO_RECOLLEE=1 bash pc/semaine/nuit_depuis.sh n4
   <référence> meubles) ; si elle monte sans recul → défaut, interrupteur retiré. Meubles fabriqués = gelés (V2). Puis
   retirer les ~20 interrupteurs ATELYA_….
3. Chantier 10 (forme et taille) : chaises (3,1 points) et rangements (2,8) d'abord ; meuble télé d'app-005 fait trop
   petit (cube de 40 cm : la télévision posée dessus est une barre) ; relire note/pires-formes.jpg de la référence.
4. Absents restants (pires-absents.jpg de n2b) : portes des petites pièces d'eau (appareils mal placés), appareils de
   cuisine (four, micro-ondes, évier), lavabos d'app-005 (famille salle d'eau à 15).
5. Au prochain point avec NT : la référence et ce qui a été gardé ; les 10 paires à l'aveugle (paires_a_l_aveugle.py
   faire <deux essais bien différents>) ; l'API de Claude attend son accord écrit ; dossier vide C:/atelya à supprimer.
