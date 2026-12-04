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

## État au 04/12/2026 13:31

NT a délégué le choix des actions et de la méthode (4/12). Fait ce jour : analyse et plan, CLAUDE.md rangé, CHANTIERS.md
ouverte, **la note d'ensemble écrite (juge 0.2.0)** : `outils/atelya/note_d_ensemble.py` (rendre | noter | comparer |
etalonner), `moteur/note_d_ensemble.py`, 5 tests. **Première mesure : jour16 = 54,6/100** (points perdus par famille dans
CHANTIERS.md). Contrôles sûrs réussis (photo parfaite > maquette > image d'une autre photo > maquette vide).

**CALCUL EN COURS : la nuit « n1 »** lancée à 13 h 30, détachée (`pc/semaine/nuit.sh n1 jour16` ; journal
`..\atelya\b2\semaine\n1-nuit.log` ; ~1 h 30 : chaîne des cinq logements, images Blender, note). Même code que jour16 : elle
mesure la STABILITÉ de la note d'un calcul à l'autre (attendu : écart de moins d'un point par logement).

## Prochaine action

1. Quand n1 est finie (`tail ..\atelya\b2\semaine\n1-nuit.log` → « code=0 ») : lire `n1\note\bilan.txt` et la comparaison avec
   jour16. Écart par logement = le bruit de fond de la note ; l'écrire dans CHANTIERS.md (un gain plus petit que ce bruit ne
   compte pas). Si l'écart dépasse 1,5 point : chercher d'où il vient (chaîne non répétable ? grain des images ?) avant tout.
2. Chantier 1, fin : (a) une planche annotée par photo (photo | maquette, rectangles vert = présent, rouge = absent, bleu = en
   trop, note de chaque objet) pour comprendre une note ; (b) contrôle sur des paires au verdict connu de NT (refaire les
   images de jour10 et jour11 par `note_d_ensemble.py rendre` : recul des chaises d'app-004 ; état des lieux du 30/11 contre
   jour16 : doit monter).
3. Chantier 8 (meubles en trop, 5,9 points) et chantier 9 (ouvertures absentes, 4,8 points) : D'ABORD comprendre, sur les
   cinq logements, avec la planche annotée : quels objets, pourquoi (doublon, appareil mal placé, vu à travers un mur,
   lecture incomplète, juge trop sévère). Corriger la cause la plus fréquente ; garder seulement si la note monte.
4. Chantier 4, fin : verser dans CHANTIERS.md § F les restes ouverts de
   `docs/projet/historique/restes-extraits-2026-12-04.md` (chacun dans un chantier, ou gelé, ou rayé).
5. Chantier 3 : trancher par la note puis retirer les essais éteints (photo recollée, cuisine neuve, meubles fabriqués).
