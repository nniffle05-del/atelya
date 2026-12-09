# Mission prioritaire : la meilleure base architecturale 3D possible (NT, 9/12/2026, soir)

**Décision de NT** (message long, écrit, 9/12/2026 vers 21 h 30) : « consacrer tes efforts à améliorer fondamentalement la qualité
de la maquette 3D générée automatiquement par Atelya […] une base architecturale extrêmement précise, détaillée, cohérente et
fidèle au logement réel », « refonte qualitative approfondie du moteur de construction 3D, si cela s'avère nécessaire ».
Elle prolonge la nouvelle chaîne du 6/12 (`nouvelle-chaine-2026-12-06.md`) : la STRUCTURE par Atelya, les vrais meubles à la main.

## Périmètre (tout le bâti, sauf les meubles mobiles)
- A. Géométrie : murs extérieurs, cloisons, épaisseurs réelles, hauteur sous plafond, dimensions, angles et raccords (aucun
  chevauchement ni jour), décrochements, renfoncements, poteaux, poutres, faux plafonds, niveaux, marches, escaliers, passages.
- B. Sols : vraies lames (sens, largeur, longueur, joints, nuances, motifs droit / chevron / Hongrie), carrelages (taille, joints,
  motif, orientation), pierre, marbre, béton, vinyle ; transitions et seuils. « Jamais une simple surface colorée ».
- C. Plinthes : présence lue, hauteur, épaisseur, couleur, matière, onglets, arrêts aux portes, ouvertures et placards.
- D. Murs : peinture par pan, papier peint, boiseries, moulures, soubassements, panneaux, brique, pierre, parements, miroirs.
- E. Fenêtres : place, largeur, hauteur, allège, cadres, montants, traverses, types d'ouverture, matière, couleur, poignées,
  portes-fenêtres, baies, fenêtres de toit ; INTÉGRÉES dans le mur.
- F. Portes : intérieures, entrée, coulissantes, vitrées, encadrements, chambranles, poignées, sens, seuils, portes de placards.
- G. Rideaux : tringle, hauteur, largeur, longueur, couleur, matière, plis, opacité, voilages, doubles rideaux.
- H. Plafonds : faux plafonds, corniches, moulures, rosaces, poutres, retombées, spots encastrés.
- I. Éléments fixes : placards et dressings encastrés, niches, étagères intégrées, plans de travail, cuisine fixe, éviers, meubles
  de salle de bains fixés, baignoires, douches, receveurs, parois, WC, radiateurs, sanitaires ; DISTINGUÉS des meubles mobiles.

## Hors périmètre
Les meubles mobiles : seulement présence, place, taille approximative, zéro collision. Ni forme, ni couleur, ni matière.

## Exigences de méthode (mots de NT, résumés)
- Comprendre avant de construire : chaque élément cohérent avec les autres (plinthe qui s'arrête à la porte, parquet dans les
  limites de la pièce, fenêtre dans son trou, rideau par rapport à la fenêtre, revêtement dans sa surface, placard contre son mur).
- Améliorer le MOTEUR, pas le résultat d'un logement : composants indépendants, réutilisables, robustes ; une famille améliorable
  sans déstabiliser les autres ; pas de conditions propres à un appartement.
- Une information incertaine est SIGNALÉE (demander à l'humain) plutôt qu'inventée.
- Ce qu'on voit par les ouvertures et les fenêtres : sans géométrie incohérente.
- Travailler en profondeur, tester sur app-001, 002, 004, 005, 006 ; examens 007-009 fermés.
- Garder la note sur 100 et ses règles : garder un changement seulement si la qualité monte sans recul d'une famille ; ne pas
  gonfler la note. « Je préfère une amélioration technique profonde qui demande du temps plutôt qu'une succession de petites
  corrections superficielles. »
- Étudier les meilleures approches (modélisation procédurale Blender, reconstruction architecturale, reconnaissance visuelle,
  matières) sans multiplier les technologies sans gain réel.
- Ordre demandé : AUDIT INTÉGRAL du moteur de construction, puis améliorations prioritaires, puis implémentation.
- Ne pas toucher au projet de l'associé 1.
- Les règles du CLAUDE.md restent (accords écrits pour toute installation, téléchargement, dépense ; Blender seul atelier ;
  pas de film).

## Suite
Audit lancé le 9/12/2026 au soir (six volets : bâti et niveaux, sols, ouvertures et rideaux, plinthes / murs / plafonds,
éléments fixes, inventaire visuel de la base vide d'n30). Résultat et plan : à ajouter ici et dans CHANTIERS.md.

## Bilan de l'audit (9/12/2026, 21 h 45 ; six volets, cinq sur le code, un sur les 53 photos contre la base vide de n30)

**Le moteur, en une phrase** : tout le bâti est fait de « briques » (un polygone monté tout droit entre deux altitudes,
`moteur/geometrie.py`), habillées par `moteur/habillage.py` (sols, plinthes, corniches, peaux de murs, menuiseries) et posées
une à une par `moteur/blender/poser_briques.py` ; les éléments fixes (cuisine, sanitaires, radiateurs, cheminées, placards bâtis)
passent par la chaîne des MEUBLES (`moteur/photos_lues.py`, `moteur/equipements.py`, `moteur/collisions.py`).

**Les faiblesses de fond** (lues dans le code, vues sur les images) :
1. **Le modèle est trop pauvre** (`moteur/logement.py`) : un seul sol à z = 0 et une seule hauteur sous plafond pour tout le
   logement ; ni marche, ni sol surélevé, ni poutre, ni retombée, ni poteau, ni faux plafond, ni escalier, ni niveaux ; ni sorte
   ni couleur de menuiserie ; ni hauteur ni couleur de plinthe ; murs d'une seule matière sur leurs deux faces.
2. **Pas de règle unique fixe / mobile** : trois règles qui se contredisent (`collisions.mobile`, `ranger_meubles._fixe`,
   `BATI_DE_LA_BASE`) ; la réparation des collisions retire en premier un évier ou une plaque, même contre une chaise (app-004
   photo 06, n36) ; le bâti est posé APRÈS et AUTOUR des meubles mobiles ; tailles de baignoire, douche, WC fixes ; four inventé
   dans les colonnes ; niche en saillie au lieu d'en creux. La base vide n'a ni cuisine ni sanitaires.
3. **Deux géométries des murs** : les trous sont percés dans les murs recalés, les fenêtres et les portes posées d'après les murs
   d'origine (`habillage.menuiseries` lit `logement.murs`) ; porte avec allège mal faite ; passe-plats qui glissent au raccord.
4. **Des valeurs inventées sans le dire** : seuil gris sous chaque porte, plinthe blanche de 10 cm partout, menuiseries toutes
   blanches, porte d'entrée sombre supposée, rideaux (écart, longueur, opacité), angle du point de Hongrie, taille des carreaux.
5. **Ce qui est lu mais pas posé** : papier peint, boiserie, brique, pierre, miroir, mur à deux couleurs ; hauteurs de crédence.
6. **Vu sur les images** (classé) : couleur des parquets fausse sur trois logements sur cinq (~35 photos) ; point de Hongrie
   d'app-001 tourné d'un quart de tour et trop large (vérifié) ; volume bleu du séjour d'app-001 absent ; bibliothèques, niches et
   trumeaux encastrés absents (9 photos) ; faïences fausses (motif, couleur, étendue) ; portes plates, grises ou posées là où la
   photo montre un passage ; garde-corps blancs au lieu de fer noir (app-005) ; baies de la maison en châssis opaques ; papier peint,
   marches et poutres absents. Justes : fenêtres à la française et ferronnerie d'app-004, murs de couleur, carrelages, corniches,
   rosaces, rideaux d'app-001.

**Ressources sans installation** : shapely et pyclipper sont déjà dans le Python du PC (unions et découpes de polygones exactes).

## L'ordre des travaux (choisi par Claude, § 000)
- **Lot 1, les fondations** (une seule vérité, des défauts francs) : (a) un seul champ `bati` pour tout élément fixe, posé AVANT
  les meubles mobiles, jamais retiré au profit d'un meuble mobile ; la base vide garde cuisine et sanitaires ; (b) une seule
  géométrie des murs pour les trous ET les menuiseries ; porte avec allège ; passe-plats ; (c) seuils dans la matière du sol ;
  (d) plinthes et peaux de murs qui ne sautent plus un mur fin, pas de plinthe devant une faïence.
- **Lot 2, les sols** : sens et largeur du point de Hongrie, limites entre deux parquets droites, couleur (app-001, 002, 006),
  largeur et longueur des lames dites par la lecture quand elles ne se mesurent pas, règles de pose, chanfrein, transitions ;
  pierre, marbre, béton, tomettes ; puis un ESSAI MESURÉ de vraies lames en géométrie contre la texture actuelle.
- **Lot 3, le modèle étendu** : hauteur et niveau de sol par pièce (marches), poutres, retombées, poteaux, faux plafonds,
  couleur du plafond ; lus sur le plan et les photos ; une information incertaine devient une question à l'écran.
- **Lot 4, les menuiseries** : sorte (battant, coulissant, fixe), couleur lue, dormant et ouvrant séparés, portes doubles,
  moulurées, vitrées, passages sans porte, volets intérieurs, garde-corps de la bonne couleur.
- **Lot 5, les murs et l'encastré** : poser papier peint, brique, boiserie, miroir, trumeau ; faïence à la bonne étendue ;
  bibliothèques et niches EN CREUX ; placards (couleur, moulures) ; plinthes (hauteur, couleur) ; corniche continue.
- **Lot 6, le maillage** : murs en un seul tenant par union exacte des emprises (shapely), UV en mètres, petits chanfreins,
  matières par face (fin des « peaux » de 3 mm).
**Mesure** : la note d'ensemble (sans recul d'une famille) ET la note de la base vide (`note_d_ensemble.py base`) ; ce que le
juge ne voit pas (profil des plinthes, joints, chanfreins) se juge sur les planches « photo | base avant | base après » par NT.
