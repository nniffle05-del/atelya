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

## État au 04/12/2026 15:54

NT a délégué le choix des actions et de la méthode (4/12). **RÉFÉRENCE : essai n1 = 63,3/100, juge 0.5.0, réglages par
défaut** (app-001 65,8 ; app-002 66,9 ; app-004 72,2 ; app-005 61,9 ; app-006 49,5). jour16 N'EST PAS la référence. La note
est répétable à 0,1 près (n1bis).
Outils (outils/atelya/) : note_d_ensemble.py rendre | noter | comparer (écrit le VERDICT) ; tableau « où partent les
points » dans note/bilan.txt ; planche_de_la_note.py ; pires_objets.py. Nuits : pc/semaine/nuit.sh <essai> <avant>
[logements] (tout, ~1 h 15) ; pc/semaine/nuit_depuis.sh <essai> <source> <étape | images> (~40 min). Lancer par
pc/verification/lancer_detache.ps1 … -BesoinGo 8 -Relances 1 ; le vrai journal est `<journal>.essai`.

**Essai n2 (9a entier) : 63,5, recul du décor (−3,0) → PAS gardé tel quel.** Objet par objet : paient la télévision sur son
meuble (app-005), étagère, fauteuils, caisson, tableau ; coûtent les radiateurs et cheminées « posés loin » (5, tous « en
trop »), un meuble haut de cuisine déplacé de 1,1 m, et sur app-004 un chevet cherché plus loin qui prenait la place de
l'autre. **9a restreint (dans l'arbre de travail, PAS encore commité)** : equipements.py remis comme avant le 9a (plus de
LOIN_MUR_M) ; collisions.py PAS_PLUS_LOIN (meuble_cuisine_haut, hotte) ; ranger_meubles.py `sans_jumeau` ; 1 test en plus.

**CALCUL EN COURS : n2b** (lancé 15 h 53, détaché ; journal ../atelya/b2/semaine/n2b-nuit.log.essai ; fin ~16 h 35) = n1
refait depuis « meubles » avec le 9a restreint, images, note, comparaison à n1. NE PAS toucher à moteur/ d'ici là.

**Chantier 11, écrit et testé sur la branche `chantier-11` (un commit, poussée pour sauvegarde, pas mesurée)** : (1) passage
ouvert là où un mur s'arrête (caler_photos.py : `_morceaux`, SANS_MUR_M 0,6, MUR_ABSENT_M 0,30, COTE_OUVERT_M 4,0 : on
photographie une pièce jusqu'à 4 m d'un côté ouvert) ; (2) le calage garde pour chaque photo ses « autres_places », et
l'affinage (affiner_appareils.py) les essaie quand les lignes de la photo refusent la place choisie. Vérifié à la main sur
app-006 photo-02 : lignes 37 px à la fausse place (séjour), 8 px à la vraie (salle à manger, vers 3,8 ; 6,0, cap ~20-30).
Les quatre autres logements : mêmes côtés ouverts qu'avant (app-004 : un côté raccourci de 2,12 à 1,62 m). Idée écartée,
mesure à l'appui : « même taille pour toutes les photos d'un logement » (elles vont de 0,72 à 1,04 partout).

## Prochaine action

1. n2b fini : lire le VERDICT. Monte sans recul d'une famille → commit « 9a restreint », n2b devient la référence
   (CLAUDE.md § 5, CHANTIERS.md, planche_de_la_note.py n2b, pires_objets.py n2b). Sinon : regarder quelle famille recule,
   objet par objet (comparer les deux bilan.json), restreindre encore ou retirer.
2. Aussitôt après : `git merge chantier-11` (ou cherry-pick) dans semaine-autonome, tests, puis NUIT COMPLÈTE
   `nuit.sh n3 <référence> app-006 app-001 app-002 app-004 app-005` (le calage est au début de la chaîne). Lire dans les
   journaux de chaîne les lignes « refusent la place du calage » : chaque photo déplacée se regarde sur sa planche. Gardé
   seulement si la note monte sans recul ; sinon retirer (branche supprimée) et le noter dans CHANTIERS.md.
3. Chantier 3 : photo recollée seule depuis la référence (ATELYA_PHOTO_RECOLLEE=1 bash pc/semaine/nuit_depuis.sh n4
   <référence> meubles) ; si elle monte sans recul → défaut, interrupteur retiré. Meubles fabriqués = gelés (V2). Puis
   retirer les ~20 interrupteurs ATELYA_….
4. Chantier 10 (forme des meubles), en relisant note/pires-formes.jpg de la référence (vu le 4/12 : sur app-006, beaucoup
   de « formes » à 0 sont des appareils mal placés ; blocs saumon = meubles dessinés peints d'après un objet rouge).
5. Chantier 1, fin : paires au verdict connu de NT. À dire à NT au prochain point : référence ; erreurs corrigées (journal
   du 4/12) ; l'API de Claude attend toujours son accord écrit ; dossier vide C:/atelya à supprimer.
