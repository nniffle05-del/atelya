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

## État au 04/12/2026 17:30

NT a délégué le choix des actions et de la méthode (4/12). **RÉFÉRENCE : essai n2b = 64,0/100, juge 0.5.0, réglages par
défaut** (app-001 65,7 ; app-002 66,7 ; app-004 72,3 ; app-005 63,1 ; app-006 52,3 ; n1, avant le 9a restreint : 63,3).
jour16 N'EST PAS une référence. La note est répétable à 0,1 près (n3 : quatre logements à +0,0 après une chaîne complète).
Outils (outils/atelya/) : note_d_ensemble.py rendre | noter | comparer (écrit le VERDICT) ; tableau « où partent les
points » dans note/bilan.txt ; planche_de_la_note.py ; pires_objets.py ; **paires_a_l_aveugle.py faire <A> <B> | verdict
<B> 1 2 p …** (contrôle du juge par NT au point hebdomadaire : aucune paire jugée par NT dans l'historique). Nuits :
pc/semaine/nuit.sh <essai> <avant> [logements] (tout, ~50 min) ; pc/semaine/nuit_depuis.sh <essai> <source> <étape |
images> (~36 min). Lancer par pc/verification/lancer_detache.ps1 … -BesoinGo 8 -Relances 1 ; vrai journal : `<journal>.essai`.

Gardé aujourd'hui : 9a restreint (commit 4440efe). **Chantier 11 NON gardé (n3 : 63,7)** : fusion 2cbf9a6 et lecture O13
de la photo 02 d'app-006 RETIRÉES de semaine-autonome (deux « Revert ») ; le code de semaine-autonome = celui de n2b. Le
travail reste sur la branche `chantier-11` (locale et origin). Pour le reprendre : `git checkout chantier-11`,
`git merge semaine-autonome`, puis `git revert` des deux commits « Revert » (cela remet le code et la lecture O13).
Ce qu'on sait d'app-006 : photo 02 (rangée sejour_1) est PRISE de la salle à manger (sejour_2), vraie place ≈ x 3,6-4,0,
y 5,4-6,0, cap 30-36 ; n3 la met à (3,99 ; 6,51 ; cap 23) : presque bon. Photo 03 (sejour_2) : PAS mal placée de 2,5 m
(estimation à la main fausse, corrigée à 17 h 40) : vraie place ≈ (3,2 ; 7,9), cap −50, dans l'ouverture du dégagement ;
n2b (3,29 ; 7,02 ; −56), n3 (3,04 ; 7,39 ; −50). La baisse de la photo 03 dans n3 = meubles du bord droit (bibliothèque
n° 1, fauteuil n° 7) tombés derrière le mur ouest et JETÉS par moteur/photos_lues.py `au_sol_d_une_photo` (les `continue`
après DERRIERE_LE_MUR_M = 0,6). O13 : 1,75 m sur le plan lu, ~1,2-1,45 m d'après la photo 03 (lecture du plan à revoir ?).
Diagnostic prêt : scratchpad diag_jetes.py <essai> [logements] (rejoue l'étape meubles, dit chaque meuble au sol lu et non
posé, et pourquoi ; demande la carte graphique : pas pendant une nuit).

## Prochaine action

1. **n4 (chantier 3, photo recollée)** : `ATELYA_PHOTO_RECOLLEE=1 bash pc/semaine/nuit_depuis.sh n4 n2b meubles`, lancé
   détaché (journal ../atelya/b2/semaine/n4-nuit.log.essai). Verdict : monte sans recul d'une famille → devient le défaut
   (interrupteur retiré, n4 = référence, CLAUDE.md § 5 et CHANTIERS à jour) ; sinon → l'essai est RETIRÉ du code
   (outils/atelya/de_l_ecran_au_film.py ligne ~364 et ce qui ne sert qu'à lui). Ne pas toucher à moteur/ pendant la nuit.
2. Après n4 : lancer diag_jetes.py n2b (compte et raisons des meubles lus jetés à la première étape), puis chantier 9d :
   ne plus les jeter (les ramener dans la pièce le long du regard), mesuré par nuit_depuis.sh <essai> n2b meubles.
3. Ensuite : reprendre la branche chantier-11 (voir plus haut), mesurer app-006 SEUL :
   `bash pc/semaine/nuit.sh c11b n2b app-006` (~12 min) ; ne fusionner que si app-006 monte nettement (> 52,3) et
   lancer alors une nuit complète. Règle d'arrêt : 6/12 au soir.
4. Ensuite : chantier 3 (retirer les ~20 interrupteurs `ATELYA_…` des essais gardés), puis chantier 10 (forme : chaises
   et rangements ; meuble télé d'app-005).
5. Au prochain point avec NT : référence 64,0 ; les 10 paires à l'aveugle ; l'API de Claude attend son accord écrit ;
   dossier vide C:\atelya ; points juridiques avant la vente.
