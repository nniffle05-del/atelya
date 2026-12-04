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

## État au 04/12/2026 13:42

NT a délégué le choix des actions et de la méthode (4/12). Fait ce jour : analyse et plan, CLAUDE.md rangé, CHANTIERS.md
ouverte, **la note d'ensemble (juge 0.4.0, FIGÉ)** : outils/atelya/note_d_ensemble.py (rendre | noter | comparer |
etalonner), moteur/note_d_ensemble.py, 7 tests, planche annotée outils/atelya/planche_de_la_note.py.
**Référence : jour16 = 62,8/100** (points perdus par famille dans CHANTIERS.md : forme 11,4 ; absents 10,9 ; murs et sols
5,6 ; mal placés 5,0 ; couleur 3,4 ; en trop 0,9). Contrôles sûrs réussis sur les cinq logements. NE PLUS TOUCHER AU JUGE sans
renoter jour16 (et dire à NT que la règle a changé). Erreur dite au journal : « 86 meubles en trop » annoncés à NT avec le
juge 0.2 étaient faux (il en reste 14) : À LUI REDIRE au prochain message.

**CALCUL EN COURS : la nuit « n1 »** lancée à 13 h 30, détachée (pc/semaine/nuit.sh n1 jour16 ; journal
..\atelya\b2\semaine\n1-nuit.log ; ~1 h 30). Même code que jour16 : elle mesure la STABILITÉ de la note (attendu : moins
d'un point d'écart par logement). ATTENTION : la note de jour16 a été faite sur les images des planches
(tmp-blender, options --rendus / --fiches) ; n1 fait ses propres images (n1\<logement>\vues-blender).

## Prochaine action

1. Quand n1 est finie (dernière ligne du journal : « code=0 ») : lire n1\note\bilan.txt et la comparaison avec jour16.
   L'écart par logement = le bruit de fond de la note ; l'écrire dans CHANTIERS.md (un gain plus petit que ce bruit ne compte
   pas). S'il dépasse 1,5 point : chercher d'où il vient (chaîne non répétable ? grain des images ?) avant tout.
   Faire la planche annotée de n1 (planche_de_la_note.py n1).
2. Chantier 1, fin : paires au verdict connu de NT (refaire les images de jour10 et jour11 par note_d_ensemble.py rendre,
   logement app-004 : recul des chaises ; l'état des lieux du 30/11 contre jour16 : doit monter).
3. Chantier 10 (la FORME des meubles, premier poste : 7,3 points) : D'ABORD comprendre sur les planches annotées et dans
   bilan.json : quelles sortes perdent le plus (ressemblance basse × poids), sur les cinq logements ; pour les 20 pires
   objets, regarder photo contre maquette : mauvais modèle du catalogue alors qu'un meilleur existe ? catalogue sans modèle
   proche ? meuble dessiné trop pauvre ? Puis la correction la plus générale ; gardée seulement si la note monte (nuit).
4. Chantier 9 (objets absents, 10,9 points) : même méthode (100 objets : pourquoi chacun manque).
5. Chantier 4, fin : verser dans CHANTIERS.md § F les restes ouverts de
   docs/projet/historique/restes-extraits-2026-12-04.md. Chantier 3 : trancher par la note puis retirer les essais éteints.
