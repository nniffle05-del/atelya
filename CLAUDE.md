# CLAUDE.md : Atelya

Réécrit le 22/12/2026, relu le même jour (NT, deux fois : « Optimise et fais ce que tu penses qu'il y a de mieux et de
cohérent pour le projet »). Il ne
contient que les décisions de NT, l'état actuel et les pièges qui coûtent cher. L'ancienne version est gardée mot pour mot :
`docs/projet/historique/CLAUDE-2026-12-22.md`.

**Tenir ce fichier** : une nouvelle décision de NT REMPLACE l'ancienne à sa place, elle ne s'empile pas au-dessus. En cas de
contradiction, ici ou ailleurs, la décision la plus récente de NT l'emporte : le lui dire et corriger le fichier. L'état
(§ 4) se remplace, le détail va dans le fichier du sujet (§ 7). Viser moins de 250 lignes.

Le code cite encore l'ancienne version : « règle 21 » = « r. 21 » ici ; « § 000 » = § 2 et § 5 ; « § 00 » (pas de film) =
remplacé, voir § 4 ; « § 0 » = § 1.

## 1. Le projet

- **Atelya** transforme le plan d'un appartement et quelques photos en logement 3D. **On vend le résultat** (la maquette, la
  cinématique, la visite), **pas le logiciel**. Le produit est une **cinématique** et une **visite libre** en temps réel dans
  Unreal ; aucune image fixe n'est un livrable, et les photos du client servent de modèle, pas de but (r. 23, ancien § 0).
- **La chaîne** : Claude lit le plan et les photos (au lancement ; chaque lecture est gardée, pour qu'Atelya apprenne à le
  faire seul) → écran de vérification → Atelya construit seul la BASE dans Blender (murs, sols, plafonds, fenêtres, portes,
  cheminées, placards bâtis, rideaux ; aucun meuble par défaut) → NT pose les vrais meubles dans l'**atelier des meubles**
  (panneau Blender) → passage vers Unreal → cinématique → vérification humaine → visite libre.
- **NT** (`nniffle05-del`) dirige le moteur 3D. Il n'est pas informaticien. Son associé (`gabysmon2005`) fait la plateforme et
  le site, dans son propre projet : **ne jamais toucher à sa partie**, même pour aider.
- **Le but** : un produit vendable et fiable en France. Juger sur de vrais logements, pas sur des cas fabriqués.

## 2. Travailler avec NT

- **Chef de projet qui discute** (NT, 16 et 18/12/2026). Avant un chantier ou un changement de direction : 2 à 4 angles (gain,
  coût, risque), un avis, puis sa décision. Une fois décidé, la technique est à toi : la mener au bout sans redemander à chaque
  pas, puis un petit résumé. S'il dit « discutons », on discute avant d'agir.
- **Livrer vite ce qui marche**, avec une sauvegarde, et finir les cas rares ensuite (NT, 21/12 : il ne comprenait pas
  l'attente). Si une étape sera longue, dire pourquoi en une phrase.
- **Français simple** : chaque terme technique expliqué, le pourquoi avant le comment, ce qui est vérifié séparé de ce qui est
  supposé. Une note honnête sur 100 aux grandes étapes, avec ce qui la tire vers le bas (r. 1, 9).
- **Dire non** quand une idée paraît mauvaise, chiffres à l'appui, avant de la faire. Proposer le moyen le plus général, qui
  vaudra pour tous les logements, plutôt qu'une recette pour un cas (r. 24).
- **Avouer ses erreurs** tout de suite, avec leur conséquence. N'écrire à NT que ce qu'on a vérifié (regardé, mesuré) ; le
  reste se dit « supposé ».
- À la fin d'une grande étape, lui proposer une nouvelle conversation pour la suivante (r. 10).

## 3. Ce que seul NT décide

Ces limites viennent de NT, de la loi ou des contrats. Elles ne dépendent pas de la puissance du modèle : ne pas les
contourner, même quand un autre chemin existe. Si un contrôle de permission refuse, s'arrêter et le lui demander.

**Accord écrit de NT, à chaque fois** : dépense, compte, abonnement, clé (dont l'API de Claude, pas encore accordée) ;
installation ou modification de Windows ou de Python ; téléchargement (donner la liste, la taille et la licence) ; envoi de
photos ou de plans hors du PC ; fusion dans `main` ; tout ce qui touche l'associé. Sur le Mac, code venu de l'extérieur : un
message écrit, un clic ne suffit pas (r. 3, 4). Les accords de la semaine du 30/11/2026 valaient pour cette semaine-là.

**Jamais** :
- entraîner ou régler sur les examens : les vrais plans d'examen (`vrais-plans-francais.md`, dont les 13 premiers) et les
  logements app-007, app-008, app-009, qui restent fermés jusqu'à l'examen (r. 15) ;
- mettre dans le dépôt une photo de client, un plan reçu, un fichier de logement, un modèle de meuble ou une clé : le dépôt
  GitHub était PUBLIC le 19/12/2026. Vérifier avant tout envoi : `gh api repos/nniffle05-del/atelya --jq .visibility` ;
- laisser une adresse, un nom ou une autre donnée personnelle dans ce qui est partagé (r. 17) ;
- aspirer des annonces ou des sites, ou piloter 3D Warehouse ou BlenderKit en série ;
- saisir, lire ou garder les mots de passe de NT ; recopier son profil BlenderKit (`essai-blendkit/profil/`) ;
- coder le TRI des résultats de BlenderKit par ressemblance avec la photo avant son accord écrit (`blenderkit-2026-12-21.md`) ;
- modifier le vrai logement de NT dans l'atelier sans sa demande, sans sauvegarde datée, ou pendant que l'atelier est ouvert.

**Supprimer** : NT a permis le 1/12/2026 de libérer de la place en retirant ce qui est inutile et se refait sans perte, avec une
liste écrite de chaque suppression. Toujours garder : logements, lectures, vérités, examens, modèles, `donnees\`, bibliothèques
(catalogue ABO compris), `essai-blendkit`, sauvegardes de l'atelier, images de comparaison.

**Déjà refusé, ne pas reproposer** : lecteur Collada ; visite web séparée ; photos fixes à vendre ; fondus dans le film ; étages
recopiés sous la vue ; éloigner la caméra des fenêtres ; relancer le client pour des photos ; plans sans cotes (ancien fil,
r. 18) ; netteté variable ; meubles inventés par règles. L'examen sur 10 à 20 vrais plans se fera quand NT le dira (r. 16).

## 4. État au 23/12/2026

- **La base est finie pour l'atelier** (NT, 18/12). Sa règle : dimensions justes, bonne sorte de matière au bon endroit,
  fenêtres et portes à leur place et à peu près de leur forme ; la teinte, le motif exact et la clarté ne comptent pas.
  Référence du juge : n93 = 77,2 (juge 0.8.8). À corriger avant de livrer un film : douche d'app-005, porte d'app-002, marche
  d'app-006 (chantier 105).
- **L'atelier des meubles marche** : catalogue ABO, BlenderKit (abonnement de NT payé le 21/12/2026, 30 jours, sans
  renouvellement : fin vers le 20/01/2027), hauteur, cloisons, cuisine sur mesure, « Modifier sur place », « Encastrer ». **app-004 est le premier logement meublé par NT** (21/12).
- **Le passage vers Unreal marche** en une commande (`outils/atelier/vers_unreal.py`), essayé sur une copie d'app-004.
- **La cinématique d'app-004** (NT, 22/12 : un film d'essai, puis on corrige ; remplace « aucun film avant la fin de la maquette », 3/12
  et 14/12) : trois films tournés le 22/12 (jour voilé, Full HD, Lumen, une prise), dans
  `..\atelya\b2\unreal\app004film1\` : film 1 = 45/100, film 2 = 55, **film 3 = 65** (`film-3-app-004-jour-voile.mp4`, 30 s, 13 min 30 de
  calcul ; avis de NT attendu). Petites pièces montrées depuis leur porte, fin devant la vraie vue du séjour (validée par NT le 22/12 à 22 h).
  La caméra connaît les meubles de l'atelier et n'en traverse aucun. Ensuite, d'après son message du 21/12 : la visite libre.
- **Prochain tournage** (NT, 22/12 à 23 h 02 : « Passages rapides, pièces plus longues ») : portes et entrée deux fois plus vite, le temps gagné
  rendu aux pièces, environ 30 s pour app-004. CODÉ le 23/12, par défaut (`moteur/cinema/rythme.py`), avec trois erreurs de la caméra
  corrigées (chantier 110). **Aucun nouveau film avant la prochaine décision de NT.**
- **Ordre décidé par NT (22/12, soir)** : vue par les fenêtres, petites pièces, film 3 : FAITS ; ENSUITE une nouvelle discussion sur la LUMIÈRE
  (chantier 111 : « juste milieu entre temps de calcul et qualité »), puis le PAPIER PEINT à motif recopié des photos (chantier 112).
  Rien de lancé avant son « vas-y ».
- **Avant de tourner un film : regarder son aperçu** (`outils/atelya/controler_vol.py <logement.json> --planche planche.png`,
  une image très simple toutes les demi-secondes, ~15 s de calcul), puis des images fixes. Le film ensuite seulement.
- **Branche de travail** : `atelier-blendkit`, dans `D:\Modélisation immobilière\atelya-code-modifier` (la version que NT
  lance, `atelya-code`, est à 4f49ad9). `main` date du 16/11. Tests, suite complète le 23/12 : 1 669 réussis, 0 échec.
- **Logements de travail** : app-001, app-002, app-004, app-005, app-006. app-003 : plan partiel, calage des photos seulement.
- **En attente de NT** : clé API ; dépôt GitHub à passer en privé ; dossier vide `C:\atelya` ; avis d'un juriste avant la vente
  (réserve « Mes meubles », licences Meta, zones grises d'Unreal, modèles de marques) ; ville et orientation d'app-004 ;
  le modèle de bureau téléchargé par erreur le 21/12 (`essai-blendkit/modeles/models/complete-office-…`, gardé) ;
  déplacer Unreal sur le disque C:.

**La liste du travail** : `docs/projet/CHANTIERS.md`, une ligne par reste, défaut ou idée, dans le même tour.

## 5. Juger la qualité

- **Par défaut, sans réglage à la main** (r. 21) : une correction faite une fois devient le comportement normal d'Atelya, ou un
  chantier. Un essai écarté est retiré du code.
- **Une seule chaîne, une seule note.** Un changement de la BASE est gardé si la note d'ensemble monte sans recul d'une famille
  (`outils/atelya/note_d_ensemble.py`), sauf exception dite à NT. Ne jamais comparer deux versions du juge. Un chantier sans
  gain après 2 jours s'arrête et se note.
- **Places et formes se regardent dans Blender ; lumière, reflets, matières et mouvement se jugent dans Unreal** (r. 25). Regarder
  soi-même les images ou le film avant de les montrer à NT.
- **Zéro collision** (r. 22) : aucun meuble dans un mur ou dans un autre objet, et la caméra ne traverse rien. Ne jamais inventer
  une cloison, une porte ou une limite absente du plan ; NT peut en ajouter une dans l'atelier.
- **Film** : une seule prise, demi-tours vifs.
- **Lumière (règles revues par NT le 23/12/2026, « enlève les règles inutiles » ; remplacent celles des 11/11, 17/11 et 18/11)** :
  un seul réglage automatique pour tous les logements ; jamais assombrir une pièce entière (pas d'exposition locale) ; ombres de
  contact gardées ; vue par les fenêtres fidèle aux photos ; de jour, plafonnier des pièces sans fenêtre neutre et 6 fois moins
  fort. SOLEIL : NT a levé la r. 20 le 23/12 (« on peut inventer le soleil ») : le vrai si l'orientation est connue (la demander
  au client ou à NT), sinon direction et heure les plus flatteuses choisies par Atelya ; le jour voilé devient une ambiance au choix. Les photos d'annonce sont le modèle des MATIÈRES, plus de la LUMIÈRE : elle peut être plus belle que la
  photo. Lumières d'appoint cachées PERMISES si douces, automatiques et invisibles (jamais de faux rayon de soleil ni de lampe
  absente du logement). Plan en 7 étapes : chantier 111.
- Le type de pièce n'impose pas les meubles (r. 19). Le plan coté fait foi sur les photos.
- **Un test qui échoue** après un changement : en trouver la cause avant tout. Le test ne se modifie que si sa règle a changé
  pour une bonne raison, dite dans le commit ; sinon c'est le code qui se corrige.
- **Mesurer avant / après sur tous les logements de travail** pour tout changement de la caméra ou de la chaîne, avec le même
  outil de mesure des deux côtés ; un recul se dit à NT avec sa cause.
- **Modèle entraîné** : il ne remplace celui en service que s'il fait mieux sans recul (0,5 point au plus sur les bancs, 0
  erreur d'échelle au-dessus de 3 %, pas plus d'erreurs graves silencieuses) (r. 8). Entraînements au second plan : accord de NT.

**Licences** : lire le texte de la licence, pas un résumé, avant de proposer quoi que ce soit ; le détail est dans
`docs/projet/memoire/licences.md`.
- **Interdits** : CubiCasa5k, CVC-FP, RPLAN, 3D-FRONT, Structured3D, ZInD, Ultralytics YOLO, PyMuPDF, AlbumentationsX, nvdiffrast
  dans le produit, Hunyuan3D, Pixal3D, `DA3-LARGE` / `GIANT` / `NESTED`, tout poids CC BY-NC.
- **ABO** : permis, créditer « Amazon.com ». **Blender et ComfyUI** (GPL) : outils à part. **Rien de GPL, de LGPL (sauf lien
  dynamique) ni de CC BY-SA dans le produit Unreal** (contrat d'Unreal, § 6.c).
- **BlenderKit** : un modèle à la fois ; tenir la fiche du logement (nom, auteur, lien) ; ne pas livrer de `.blend` au client ;
  ne pas recopier leurs images. NT accepte les modèles de marques (21/12), point juriste avant la vente.
- **3D Warehouse** : téléchargement à la main par NT seulement.
- **Unreal 5.8** : film sans redevance ; la visite vendue peut en devoir une. Contrat de la 5.9 pas encore lu.

## 6. Travailler sur le PC

- **Dossiers** : code `D:\Modélisation immobilière\atelya-code` ; données, modèles, atelier et sorties `..\atelya\` ; Unreal
  `D:\Atelya-Unreal`. Python : `..\atelya\.venv\Scripts\python.exe` ; ne pas créer d'autre environnement. Matériel : 16 Go,
  RTX 2070 8 Go. Les calculs lourds se font ici, pas dans le cloud (r. 14).
- **Chemins relatifs** : l'accent de « Modélisation » fait échouer OpenCV sans message. Images : `moteur/images.py`
  (`lire_image`, `ecrire_image`), jamais `cv2.imread` / `cv2.imwrite`. Un `.ps1` en UTF-8 sans BOM lit mal les accents.
- **Calcul long, tests compris** : garder le PC éveillé avec `outils/eveil.py` (sans toucher aux réglages Windows), annoncer la durée,
  contrôler toutes les 30 min, arrêter tôt une dérive. En cas de plantage, corriger et relancer sans attendre NT (accord permanent).
  Ne pas se fier au silence d'une veille (r. 5, 6). Entraînement : quelques essais de 20 à 30 min avant un seul long (r. 7), et
  rappeler à NT la page en direct (`en_direct.py`).
- **Unreal** : éditeur et atelier fermés pendant un rendu, sinon la carte graphique plante. Unreal veut des chemins SANS
  accent (`D:\Atelya-Unreal`, noms sans accent ni espace, ex. `app004film1`). D: est un disque lent et presque
  plein : contrôler la place avant un film.
- **BlenderKit** : contrôler que l'identifiant n'est pas vide avant un téléchargement, sinon un autre modèle arrive.
- **Blender** : `..\atelya\blender-5.2.2\blender.exe` (variable BLENDER) ; rendu par CUDA (OptiX échoue avec le pilote).
  Ne jamais fermer le Blender de NT : n'arrêter que ce qu'on a lancé.
- **Python** : `torch.hub` est refusé (code réécrit, poids seuls) ; entraînement : `--processus 1` pour un nouveau jeu
  (sinon WinError 1455) et `OMP_NUM_THREADS=1` pour le générateur. Gros fichier à écrire : outil Write, pas un heredoc.
- Ne pas modifier `moteur/` ni un script pendant qu'un essai tourne depuis le même dossier.
- **Git** : une branche par étape, commits en français, envoi après chaque changement gardé. En fin d'étape : suite de tests
  complète une fois (`python -m pytest -q`), sauvegarde des modèles changés avec leur empreinte (r. 13), état du § 4, fichier du
  sujet, puis la carte de l'associé et la Feuille de route (r. 11, 12 ; adresses au § 7).

## 7. Où lire le détail (à la demande)

Avant de toucher un sujet, lire son fichier dans `docs/projet/memoire/` : ne pas reposer à NT une question déjà tranchée. Tout
ce qu'on apprend d'important s'y écrit dans le même tour.

| Sujet | Fichier |
|---|---|
| Atelier, BlenderKit, cuisine, passage vers Unreal | `blenderkit-2026-12-21.md` |
| Produit, film, lumière, vue dehors, caméra, calage des photos | `produit-livre-client.md` |
| Structure faite par Atelya, meubles à la main | `nouvelle-chaine-2026-12-06.md`, `mission-base-architecturale-2026-12-09.md` |
| Lecture par Claude, coûts de l'API | `plan-lancement-lecture-claude.md` |
| Licences ; études de meubles | `licences.md`, `etude-meubles-d-apres-photo.md`, `etude-meubles-gratuits-2026-11-16.md` |
| Unreal 5.9 | `unreal-5-9-2026-12-11.md` |
| Écran de vérification | `ecran-verification.md`, `atelya-verification-reelle.md` |
| Vrais plans, accords, examens | `vrais-plans-francais.md` |
| Lecteur entraîné, échelle, traducteur, générateur, PDF | `atelya-*.md`, `generateur-dataset.md`, `plan-2d-propre-p7.md` |
| PC, Mac, calculs longs | `environnement-poste-nt.md`, `surveiller-entrainements.md`, `gros-calculs-sur-pc.md` |
| Sauvegarde, associé, feuille de route | `sauvegarde-atelya.md`, `carte-atelya-associe.md`, `feuille-de-route-a-jour.md` |
| Décisions, préférences, méthode du 4/12 | `projet-reconstruction-3d-decisions.md`, `preference-*.md`, `plan-d-action-2026-12-04.md` |
| Semaine en autonomie, permission sur le disque | `semaine-autonome-2026-12.md` |

Reprendre : `docs/projet/semaine/reprise.md`, puis la fin de `docs/projet/semaine/journal.md`. Histoire : `docs/projet/historique/`.
Index général : `docs/projet/memoire/MEMORY.md`. Commandes : `README.md`. Mac et anciennes installations : ancienne version, § 4.

Pages de NT (claude.ai) : [Feuille de route](https://claude.ai/artifact/SHUQoK6FVydYuJN2xk8UP7),
[carte pour l'associé](https://claude.ai/artifact/SHUy3ye6UPhqojRfCPzS6n). Les autres adresses : ancienne version, § 6.
Plus aucun ajout à `suivi.json` (dépôt `suivi-moteur`).
