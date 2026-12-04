# Carnet de reprise de la semaine en autonomie (écrit par Claude, pour Claude)

À LIRE À CHAQUE RÉVEIL, avant toute action. Le tenir à jour à chaque changement d'état (un calcul lancé, un point fini).

## Les règles de la semaine, en bref

- Accords et limites : `docs/projet/memoire/semaine-autonome-2026-12.md` (à relire si un doute).
- Branche `semaine-autonome`. Sauvegarder (commit + push) après chaque changement gardé. Rien dans `main`.
- Chaque changement : jugé sur TOUS les logements de travail (aspect dans le film, places dans Blender), gardé seulement sans
  recul ; sinon écarté et noté. Interrupteur pour chaque comportement nouveau.
- Journal pour NT : `docs/projet/semaine/journal.md`, en français simple, à chaque pas (fait / décidé seul / écarté / attend NT).
- Un message court par jour à NT avec des images avant / après (il n'a pas à répondre).
- Avant un long calcul : `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\sante.ps1` (0 alerte), puis
  `pc\verification\lancer_detache.ps1 <script.sh> ..\atelya\b2\semaine\<nom>\tournage.log`. Rien de lourd à côté d'un tournage.
  Ne jamais modifier un script .sh en cours d'exécution.
- Un point qui bloque : le noter, passer au suivant.
- Ne pas ouvrir app-007, app-008, app-009 avant le dernier jour.
- Ménage du disque seulement sous 30 Go (accord 5). Téléchargements : accord 4 (licence lue en entier, registre, 15 Go au plus).
- Sorties de la semaine : `..\atelya\b2\semaine\`.
- Être économe du quota : pas de relecture de gros fichiers, pas de série complète des tests à chaque pas (les tests du
  sujet touché à chaque pas ; la série complète une fois par jour, lancée en fond).

## Où j'en suis (mis à jour le 30/11 à 16 h 20 ; lire l'heure : `date +%H:%M`)

**4/12 13 h : NT a demandé une analyse du projet et un plan d'action ; proposé (docs/projet/memoire/plan-d-action-2026-12-04.md). ATTENDRE SES TROIS RÉPONSES, ne rien lancer.**

NT a donné la pleine autonomie le 30/11 vers 9 h 10 (dans le cadre des six accords : `docs/projet/memoire/semaine-autonome-2026-12.md`).
Réveil CronCreate 3743d682 (à :17) : s'il a disparu (nouvelle session), le recréer avec le même texte.

**Logements de travail : app-001, app-002, app-004, app-005.** app-006 = maison sur quatre niveaux (plus tard, voir plus bas).
app-007, 008, 009 : FERMÉS (`..\atelya\photos-clients\app-00x\depot-de-nt.zip`), ne pas ouvrir avant le dernier jour.

**POINT 1 (lire toutes les photos, enchaîner les lectures) : FAIT** sur les quatre logements (étape « lectures » de la chaîne ;
lecture des photos par défaut ; deux règles de meubles gardées, une écartée ; banc officiel identique à la veille).
Restes du point 1, notés pour plus tard : la pièce de chaque photo encore dite à la main ; les photos prises DEHORS (balcon)
qu'Atelya range à tort dans une pièce (app-005 : mises de côté dans `photos\dehors\`) ; la hauteur sous plafond d'après les
photos compte les photos de dehors ; `planche_lecture_photos.py` et `planches_avant_apres.py` ne connaissent pas les logements
nouveaux (ils lisent `banc_ressemblance.CAS`) : la planche « photo | maquette » sort quand même
(`<sortie>\planches\planche-<logement>-apres.jpg`).

**POINT 2 (les murs) : EN COURS** (mis à jour le 30/11 à 10 h 40).
- FAIT ET VU DANS BLENDER : la peinture de couleur. `Piece.revetements` (`RevetementMur`) → `habillage.revetements_des_murs`
  (peau de 3 mm, catégorie « menuiserie », « peinture#rrggbb ») ; lecture : champs `murs` et `blanc` des notes ;
  `moteur/murs_photos.py` (deux clés ; garde-fous : même pièce que la photo, blanc ni à l'ombre ni brûlé, mur mesuré blanc =
  doute ; `"partout": True` pour une petite pièce d'une seule teinte) ; étape « murs » de la chaîne. Planche :
  `..\atelya\b2\semaine\point2\blender-005\planches\planche-app-005-apres.jpg` (mur vert de la chambre au bon endroit).
- FAIT, PAS ENCORE VU EN IMAGE : le carrelage mural DESSINÉ SUR MESURE (`moteur/carrelage_sur_mesure.py` : carreau, pose
  droite / décalée, couleur, joint ; `RevetementMur.matiere = "carrelage_sur_mesure"` + champ `carrelage` ; matériau
  « csm_<clé>^<sens du mur> » ; dessiné par `moteur.construire` dans `<3d>/matieres-sur-mesure/` ; `murs_photos.carrelage_dit` :
  format d'après les mots de la lecture). 70 tests du sujet.
- Murs dits dans les notes de lecture : app-005 (vert, gris-vert, crédence, bleu canard partout), app-001 (gris clair de
  l'entrée, rouge brique et faïence beige de la salle d'eau), app-002 (grands carreaux beiges partout dans la salle d'eau, mur
  carrelé de la cuisine), app-004 (crédence métro blanche, marbre de la douche). PAS dits : la cloison bleue d'app-001 (pas
  sur le plan : son bleu partirait sur le mur de derrière → point 4), les crédences à MOTIF (cubes d'app-001).
- Calcul en cours (tâche de fond de la conversation) : `bash pc/semaine/chaine_des_logements.sh point2 maquette` (les quatre
  logements, sortie `..\atelya\b2\semaine\point2\`). **Ne pas modifier moteur/ pendant qu'il tourne.**
- **Prochaine action** : (1) lire le journal « murs » de chaque chaîne (`point2\<logement>-chaine.log`, étape « murs ») :
  combien de pans posés, combien de doutes, et pourquoi ; (2) planches Blender : app-004 photos 06 et 11, app-001 photos 07
  et 12, app-002 photo 09 (les salles d'eau SANS fenêtre sortent noires dans Blender : app-002 et app-005 se jugent dans le
  film) ; vérifier que les carreaux sont d'aplomb sur les murs (sens du placage) ; (3) non-recul : banc officiel
  `essai_lecture_photos.py <sortie> --cas app-001 app-002 app-004 --versions c` (les murs ne doivent rien changer aux
  meubles) + série complète des tests en fond ; (4) tournage du soir : `powershell -NoProfile -ExecutionPolicy Bypass -File
  pc\semaine\lancer_tournage.ps1 jour1 j1` ; pendant le tournage : rien de lourd, travail sur papier (lecture du plan
  d'app-006, licences des banques de photos pour le banc de variété) ; (5) le lendemain matin : planches
  `planches_etat_des_lieux.py <logements> --dossier ..\atelya\b2\semaine\jour1 --avant ..\atelya\b2\etat-des-lieux`
  (app-005 : `--avant ..\atelya\b2\semaine\jour0`) et message du jour à NT avec deux ou trois planches.
- Ensuite dans le point 2 : garde-fou « le mur du plan est-il bien à la distance que voit la photo ? » (relief MoGe-2 contre
  distance du rayon : une cloison absente du plan ne doit pas peindre le mur de derrière) ; corniches / rosaces / plinthes
  dites par la lecture (champs `corniche`, `plinthes` existants) ; crédences à motif ; veines de marbre ; boiseries.
- Vu dans le film d'app-005 tel quel (`..\atelya\b2\semaine\jour0\planches\`) : rideaux gris-brun au lieu de blancs ;
  salle d'eau filmée de l'intérieur d'un mur (appareil mal placé dans une petite pièce) ; vue de l'entrée fausse ; meubles pas
  « les mêmes ».

**LE PLAN DE LA SEMAINE (décidé le 30/11 à 11 h 20, pilote ; l'ordre convenu avec NT reste la base, adapté au résultat)** :
- Jour 1 (lundi 30/11) : points 1 et 2 (murs peints, carrelage sur mesure, corniches) ; tournage `jour1` des quatre logements.
- Jour 2 : point 3 (couleur des sols, carrelages à motif), point 4 (cloisons bâties absentes du plan, portes ouvertes), garde-fou
  « relief contre plan » des murs ; faire tourner LA NUIT les lots longs sur la carte graphique.
- Jours 3 et 4 : point 6, LES MEUBLES « les mêmes » (le défaut n° 1 de l'état des lieux : ~32 vues sur 39) : (a) catalogue par
  ressemblance (7 641 meubles ABO : une vignette rendue de chacun, œil DINOv2 déjà sur le PC, le plus ressemblant de sa sorte à
  la taille mesurée) ; (b) fabrication d'après la photo pour les meubles bien vus (TRELLIS.2 déjà installé,
  `D:\Atelya-Essais\comfyui`, ~15 min par meuble, marqué « essai », interrupteur) ; juges : planches et banc officiel.
- Jour 5 : point 5 (cuisines, salles d'eau : appareil mal placé dans les petites pièces), point 7 (tapis, cadres, plantes) ;
  app-006 (un niveau d'une maison, et le DIRE).
- Jours 6 et 7 : consolidation, série complète, état des lieux final des logements de travail (planches avant / après pour
  NT), puis L'EXAMEN : ouvrir app-007, 008, 009 (lire plan, pièces des photos, photos, fenêtres : compter une demi-journée de
  lecture), chaîne seule, tournage, note honnête, compte rendu.
- Chaque jour : un message court à NT avec deux ou trois planches ; journal ; série complète des tests une fois.

**État à 16 h 20 (30/11, fin du jour 1)** :
- Tournage `jour1` FINI (48 vues, quatre logements, niveaux Unreal `app001j1`, `app002j1`, `app004j1`, `app005j1` ; sorties
  `..\atelya\b2\semaine\jour1\<logement>\`, planches `…\jour1\planches\`, planche envoyée à NT : `jour1-pour-nt.jpg`).
  Murs peints et carrelages VUS DANS LE FILM sur les quatre logements. La copie figée du tournage n'avait PAS les corniches.
- Salle d'eau sans fenêtre NOIRE dans les vues : RÉPARÉE ET VÉRIFIÉE (cause : le plafonnier des pièces sans fenêtre n'était
  allumé que dans le film entier, pas dans les vues depuis la place des photos ; `vues_photos_unreal.pieces_sans_fenetre`).
  Le coup d'œil au plafond (`SONDE_PLAFOND`) reste en secours du photographe.
- Séance d'Unreal : elle attend 2 minutes un Unreal qui finit de se fermer (plantage de 12 h 45).
- EN COURS depuis 16 h 18, DÉTACHÉ : les vignettes du catalogue (`pc/semaine/vignettes_du_catalogue.sh`, journal
  `..\atelya\b2\semaine\vignettes\vignettes.log` ; ~6 400 modèles, 2,2 s chacun : fin vers 20 h 30 ; puis les empreintes,
  `vignettes\empreintes-vitb14.npz`). Cadrage vérifié sur deux essais de 12 (canapés, chaises) : meuble entier, au plus près.
  **Tant qu'il tourne : pas de tournage Unreal, pas de chaîne avec Blender en rendu lourd** (la carte graphique) ; coder,
  lire, et de petites planches Blender sont permis. Ne PAS modifier `vignettes_du_catalogue.sh` pendant qu'il tourne.
- **Prochaines actions, dans l'ordre** :
  1. (pendant les vignettes) JOUR 2 commencé en avance, sur papier et en code : la couleur des parquets (point 3), le
     garde-fou « relief contre plan » des murs et les cloisons absentes du plan (point 4), les portes ouvertes.
  2. Quand les vignettes sont finies (ligne « VIGNETTES ET EMPREINTES FAITES ») : essai du choix par ressemblance sur
     app-004 et app-005 (`outils/habillage/meubles_ressemblants.py <logement-meuble> <fiche> <dossier de lecture> --planche
     <image>`), REGARDER la planche (le meuble choisi ressemble-t-il ?), puis le brancher dans la chaîne (interrupteur éteint
     tant qu'il n'est pas jugé).
  3. Tournage de nuit `jour2` (suffixe `j2`) avec tout ce qui est gardé à ce moment-là (corniches comprises) :
     `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\lancer_tournage.ps1 jour2 j2` ; planches le matin
     (`planches_etat_des_lieux.py <logements> --dossier ..\atelya\b2\semaine\jour2 --avant ..\atelya\b2\semaine\jour1`).
  4. Série complète des tests une fois par jour (dernière : 1 306 réussis + 1 attendu, le 30/11 à 11 h 28, avant les
     corniches et les meubles ressemblants) : la lancer quand rien de lourd ne tourne.
- Disque D : ~73 Go libres le 30/11 à 16 h (108 la veille : 17 Go de maquettes temporaires de Blender). Donner TOUJOURS la
  même sortie `..\atelya\b2\semaine\tmp-blender` aux planches Blender ; pas de `du` sur D pendant un calcul (disque dur lent).

**État à 16 h 55 (30/11) : fait depuis 16 h 20, TOUT ENREGISTRÉ, RIEN ENCORE VU DANS LE FILM** :
- **Teinte des sols perdue entre Blender et Unreal** (glTF borne chaque gain à 1) : cuite dans l'image à l'export
  (`moteur/blender/exporter_gltf.cuire_les_teintes`). Vérifié sur le paquet d'app-001 (rouge visé 0,538 ; avant 0,363 ; après
  0,539). C'est la cause du « parquet jaune-vert » et de la chambre d'app-004 trop foncée. À VOIR DANS LE FILM.
- **Portes** : les vues depuis les photos ouvrent les portes du film entier (`navigation.portes_pour_une_photo` ;
  `ATELYA_PORTES_DES_VUES=0` = comme avant). À VOIR DANS LE FILM (un battant devant l'appareil ?).
- **Volumes bâtis** (sorte « caisson ») mesurés sur leurs faces dans le relief (`meubles_photos.VOLUMES`,
  `photos_lues.points_du_dessus`, `reperer_meubles.volume_bati`) : cloison bleue d'app-001 1,2 × 0,3 × 1,2 → 2,22 × 1,27 × 3,0 m.
  Banc (boucle courte, `..\atelya\b2\semaine\point4\boucle-volumes`) : app-001 37/37/8, app-002 25/23/3, 0 collision.
  PAS VU EN IMAGE : la planche Blender a planté (carte graphique prise par les vignettes). À refaire quand la carte est libre :
  `planches_avant_apres.py ..\atelya\b2\semaine\point1\banc-2 ..\atelya\b2\semaine\point4\boucle-volumes
  ..\atelya\b2\semaine\tmp-blender app-001:photo-01,photo-02,photo-03 --titres "avant" "volume mesure"` ; regarder aussi
  ce qui est accroché à la cloison (télévision, miroir : flottent-ils encore ?).
- **Meubles par ressemblance** : la COULEUR d'abord (modèles à moins de 26 de la couleur vue sur la photo), la forme ensuite ;
  couleur de chaque modèle lue sur sa vignette (fond des vignettes = 190) ; branché dans la chaîne, ÉTEINT
  (`ATELYA_MEUBLES_RESSEMBLANTS=1`). Essai sur app-004 avec le catalogue partiel : canapé bleu nuit à accoudoirs ronds
  (`..\atelya\b2\semaine\point6\app-004-choix.jpg`). Point faible vu : la couleur d'une CHAISE mesurée sur son rectangle
  est celle de la table et du sol (piste : la couleur DITE par la lecture, champ `couleur` des notes).
- Juge de la lumière utilisable sur les vues de la chaîne : `outils/unreal/juger_lumiere.py <sortie> app-00x=<chaîne>\vues`.
  Jour 1, 38 vues : sol L 60,8 → 50,9, rouge 7,3 → 4,1 ; murs L 80,4 → 77,1 (`..\atelya\b2\semaine\jour1\juge-lumiere`).
- Série complète des tests lancée à 16 h 33 en fond (résultat à lire ; relancer les tests touchés depuis).
- **PLAN DE LA SOIRÉE** : (1) attendre « VIGNETTES ET EMPREINTES FAITES » (vers 18 h 35) ; (2) planche Blender de la cloison
  bleue ; (3) essai des meubles ressemblants sur les quatre logements (planches des choix, les REGARDER) ; (4) tournage
  `jour2` (suffixe `j2`) SANS les ressemblants : `lancer_tournage.ps1 jour2 j2` ; planches contre `jour1` ; juge de la
  lumière (le sol doit se rapprocher des photos) ; (5) si les choix sont bons : second tournage `jour2m` (suffixe `j2m`)
  avec `$env:ATELYA_MEUBLES_RESSEMBLANTS = "1"` posé avant `lancer_tournage.ps1` ; planches contre `jour2`.

**État à 17 h 25 (30/11) : fait depuis 16 h 55, enregistré, PAS ENCORE VU EN IMAGE** :
- **Tableaux recopiés de la photo** (`photos_lues.IMAGE_RECOPIEE`, `decoupe`, `redresser`, `hauteur_par_la_forme`,
  `image_en_texte` ; champ `image` du meuble = « data:image/jpeg;base64,… » ; `construire.ecrire_les_images` →
  `<3d>/images-meubles/<id>.jpg` ; `blender/poser_meubles.panneau_a_image`). Vérifié jusqu'au paquet (matériaux `Image_<id>`
  avec leur texture). Interrupteur `photos_lues.RECOPIER_LES_TABLEAUX`. Maquette d'essai : `..\atelya\b2\semaine	mp-blender\essai-app-001`.
- **Hauteur des objets accrochés** : lue sur le cœur du rectangle (un tiers trop petite). Corrigée pour les TABLEAUX seulement
  (`HAUTEUR_DU_RECTANGLE`). Miroirs, télévisions, meubles hauts : essayé et écarté (rectangles trop larges : télévision carrée,
  une télévision retirée) → il faut un juge (relever la hauteur de quelques miroirs et télévisions sur app-001 / app-002).
- **Seuil supposé des petites pièces d'eau** (`caler_photos.endroits_du_seuil`, `ATELYA_SEUIL_SUPPOSE=1`, ÉTEINT) : fiches
  d'essai `..\atelya\b2\semaine\point5\<logement>-seuil.json`. À REGARDER dans Blender (app-005 photo-08, app-001 photo-12,
  app-002 photo-13) avec `planches_avant_apres.py … --fiche <fiche seuil> --fiche-avant <fiche du jour1>` puis décider.
- **Porte du seuil** : s'ouvre dans le dos de l'appareil (`navigation.portes_du_seuil(cap=)`).
- Série complète des tests (16 h 33) : 1 311 réussis + 1 attendu. Tests ajoutés depuis : volumes bâtis, ressemblants (couleur),
  seuil supposé, portes des vues, tableaux recopiés (tous verts un par un).
- Leçon : pendant un lot détaché sur la carte graphique, PAS de rendu Cycles ni de construction lourde à côté (planche
  plantée à 16 h 44, mémoire tombée à 3,6 Go) ; les boucles courtes (`mesurer_place_taille.py`) et une construction sans
  images passent.

**Pistes notées le 30/11 au soir (pas commencées)** :
- app-001, appareils mal placés (photo 01 : la caméra du film est 1 à 2 m trop en avant) : la cloison bleue, absente du plan,
  est un grand « mur » que le calage et l'affinage essaient de poser sur les murs du plan. Maintenant que la lecture la
  nomme (rectangles « caisson »), l'écarter des lignes de mur dans l'étape « appareils » (comme les voilages et les meubles
  hauts écartés par le détecteur), puis rejuger (corrigé à la main d'app-001, repères, meubles).
- Miroirs et télévisions : hauteur un tiers trop petite (lue au cœur du rectangle) ; il faut un petit relevé (hauteur vraie
  de 5 ou 6 miroirs et télévisions d'app-001 / app-002) pour juger une correction.
- Moulures murales et rosaces de plafond (app-001, app-004 ?) : à dire par la lecture, à construire (détails demandés par NT).
- Niche à portes vitrées d'app-004 (sortie en étagères ouvertes), radiateur plat (sorti à ailettes).
- Tapis : plats eux aussi, on peut les recopier de la photo mise à plat (attention aux meubles posés dessus).
- Ne JAMAIS enchaîner « tests | tail && git commit » : le code de sortie est celui de tail (un commit est parti avec un
  test rouge à 17 h 27, corrigé au suivant).

**État à 19 h 30 (30/11) — TOURNAGE `jour2` EN COURS depuis 19 h 28** (TROISIÈME lancement : arrêté à 18 h 46 puis à 19 h 25 pour la couleur des meubles ressemblants ; suffixe Unreal `j2b`, copie figée sur d464ba3 ; le tournage arrêté est rangé dans `jour2-arrete-19h25`,
journal `..\atelya\b2\semaine\jour2\tournage.log`). Lancé avec DEUX ESSAIS ALLUMÉS par
l'environnement : `ATELYA_MEUBLES_RESSEMBLANTS=1` et `ATELYA_SEUIL_SUPPOSE=1` (pour relancer à l'identique :
`$env:ATELYA_MEUBLES_RESSEMBLANTS = "1"; $env:ATELYA_SEUIL_SUPPOSE = "1"; powershell -NoProfile -ExecutionPolicy Bypass
-File pc\semaine\lancer_tournage.ps1 jour2 j2b` ; il reprend où il en était). Fin attendue vers 23 h 15.
PENDANT LE TOURNAGE : rien sur la carte graphique, ni Blender, ni chaîne, ni boucle courte, ni série de tests ; coder est permis.
- Catalogue : 6 397 vignettes + empreintes (`..\atelya\bibliotheque\meubles-abo\vignettes\empreintes-vitb14.npz`, couleurs
  étalonnées sous la clé « couleurs_etalonnees »). Planches des choix : `..\atelya\b2\semaine\point6\<logement>\choix.jpg`.
- **À LA FIN DU TOURNAGE, dans l'ordre** :
  0. Rejouer le banc court (`pc\verification\mesurer_place_taille.py ..\atelya\b2\semaine\point1\banc-2
     ..\atelya\b2\semaine\point7\boucle-couleur-dite`) : la règle « couleur dite contre couleur mesurée » de la pose
     (`meubles_photos.couleur`, enregistrée à 19 h 30 SANS avoir été rejouée) ne doit déplacer aucun meuble ; lister les
     couleurs qui changent et les regarder.
  1. `planches_etat_des_lieux.py app-001 app-002 app-004 app-005 --dossier ..\atelya\b2\semaine\jour2 --avant
     ..\atelya\b2\semaine\jour1`, puis REGARDER toutes les planches : (a) sols : le parquet est-il miel et non plus
     jaune-vert ? carrelages clairs ? (b) portes ouvertes : un battant bouche-t-il une vue ? (c) tableaux recopiés :
     à l'endroit, bien cadrés ? (d) cloison bleue d'app-001 toute hauteur, ce qui y est accroché ; (e) corniches ;
     (f) meubles ressemblants : mieux ou moins bien, vue par vue ; (g) salles d'eau (app-001 photo-12, app-002 photos 12-13,
     app-005 photo-08) : la caméra est-elle mieux placée avec le seuil supposé ? (h) télévisions, radiateurs, rideaux blancs.
  2. Juge de la lumière : `outils\unreal\juger_lumiere.py ..\atelya\b2\semaine\jour2\juge-lumiere app-001=…\jour2\app-001\vues
     …` et comparer au jour 1 (38 vues : sol L 60,8 → 50,9, rouge 7,3 → 4,1) : le sol doit se rapprocher des photos.
  3. Décider, essai par essai : mettre PAR DÉFAUT ce qui est mieux partout (`ATELYA_MEUBLES_RESSEMBLANTS`,
     `ATELYA_SEUIL_SUPPOSE`), laisser éteint ou corriger le reste ; le noter au journal (décisions prises seul).
  4. Série complète des tests (rien d'autre à côté), puis message du matin à NT avec deux ou trois planches.
  5. Jour 2 : appareils d'app-001 (cloison bleue à écarter du calage), carrelages de sol à motif, moulures et rosaces,
     miroirs (hauteur), puis TRELLIS.2 pour les meubles bien vus (jours 3-4).

**SAM 2 EN TÊTE (décision de NT, 30/11 vers 21 h : « c'est une pièce manquante, il est donc d'urgence de l'installer »)** —
détail et registre : `docs/projet/memoire/semaine-autonome-2026-12.md` (fin).
- FAIT : licence relue (Apache 2.0, identique au texte du 16/11), poids téléchargés et vérifiés
  (`..\atelya\modeles-externes\sam2.1\sam2.1_hiera_base_plus.pt` et `sam2.1_hiera_large.pt`, 1,22 Go), code officiel à LIRE dans
  `…\sam2.1\reference-officielle\`, registre tenu.
- EN COURS (agent lancé à 21 h 05, sur le PROCESSEUR, pendant le tournage) : réécriture `moteur/sam2.py` (`charger`,
  `Decoupeur.preparer`, `Decoupeur.decouper`, `decouper_les_boites`) + `tests/test_sam2.py` ; images de contrôle attendues :
  `..\atelya\b2\semaine\sam2\essai\photo-07-masques.jpg` (app-004) et `photo-01-masques.jpg` (app-005). À SON RETOUR : relire
  le module, REGARDER les deux images, lancer `tests/test_sam2.py`, puis enregistrer.
- ENSUITE (dès que la carte graphique est libre) : (1) essai sur la carte, temps par photo ; (2) brancher le masque dans la
  MESURE DE COULEUR d'un meuble (`meubles_photos.mesurer` : médiane sur le masque au lieu du cœur du rectangle) et dans le
  recadrage du choix par ressemblance (`meubles_ressemblants.carre` : le meuble découpé sur le gris du fond des vignettes),
  avec un interrupteur ; (3) juger sur les quatre logements : planches des choix avant / après, banc (aucun meuble déplacé),
  couleurs qui changent ; (4) seulement alors par défaut. Mercredi-jeudi : le même masque pour TRELLIS.2.
- Les appareils d'app-001 (cloison bleue à écarter du calage) passent APRÈS.

**État à 22 h 30 (30/11) — c'est CE BLOC qui fait foi (les blocs « 18 h 50 / 19 h 30 » et « SAM 2 EN TÊTE » sont dépassés)** :
- Tournage `jour2` FINI à 22 h 11 (48 vues, niveaux Unreal `app00Xj2b`) : `..\atelya\b2\semaine\jour2\` ; planches (contre
  `jour1`) dans `…\jour2\planches\`. Vu : parquets miel / blonds, corniches, vrais tableaux du client, portes ouvertes, salles
  d'eau d'app-001 et du logement A enfin lisibles (seuil supposé), radiateur plat, lits et canapés mieux choisis. Défauts vus,
  corrigés APRÈS ce tournage : grand lustre d'app-001 grossi en coupole (borne ×1,6), miroirs mal choisis (exclus), lustres en
  rotin d'app-004 devenus blancs (luminaires choisis par la forme seule), chaises de cuir brun d'app-002 sorties beiges.
- **PAR DÉFAUT depuis 22 h 25 (enregistrement 6a1ee59)** : découpes des meubles (SAM 2.1 : `moteur/sam2.py`, `moteur/masques.py`,
  `outils/lecture_photos/decouper_photos.py`, étape « decoupes » de la chaîne ; découpes déjà rangées pour les quatre logements
  dans `..\atelya\lectures-photos\<logement>\masques\`), meubles choisis par ressemblance, seuil supposé des petites pièces
  d'eau. Retour arrière : `ATELYA_DECOUPES=0`, `ATELYA_MEUBLES_RESSEMBLANTS=0`, `ATELYA_SEUIL_SUPPOSE=0`.
  Banc court avec ces défauts : app-001 37/37/8 sur 44, app-002 25/23/3 sur 30, accrochés 17/18, 0 collision (identiques).
  SAM 2 sur la carte graphique : 13 photos en 25 s, mêmes notes que sur le processeur.
- **TOURNAGE `nuit1` EN COURS depuis 22 h 28** (suffixe Unreal `n1`, copie figée sur 6a1ee59, journal
  `..\atelya\b2\semaine\nuit1\tournage.log`, fin attendue vers 1 h 45). Pour le relancer à l'identique s'il plante :
  `powershell -NoProfile -ExecutionPolicy Bypass -File pc\semaine\lancer_tournage.ps1 nuit1 n1`.
  PENDANT : rien sur la carte graphique, ni Blender, ni chaîne, ni boucle, ni série de tests.
- **À LA FIN DE `nuit1`** : (1) planches `planches_etat_des_lieux.py app-001 app-002 app-004 app-005 --dossier
  ..\atelya\b2\semaine\nuit1 --avant ..\atelya\b2\semaine\jour1` (jour 1 = le film d'hier matin : c'est la comparaison du
  message à NT), les REGARDER toutes ; (2) juge de la lumière sur `nuit1` contre `jour1` (sols : L 60,8 → 50,9 et rouge
  7,3 → 4,1 au jour 1) ; (3) série complète des tests ; (4) message du matin à NT : trois planches parlantes + ce qui ne
  va pas ; (5) mettre à jour `CLAUDE.md` § 5 ? NON avant la fin de la semaine (un seul bilan).
- **JOUR 2 (mardi), dans l'ordre** : (a) appareils d'app-001 (la cloison bleue, absente du plan, fausse le calage : l'écarter
  des lignes de mur ; juge : corrigé à la main d'app-001, planches) ; (b) découpes pour les objets ACCROCHÉS et les tableaux
  (couleur, contour du tableau au lieu du rectangle) et pour les « manquants » de la lecture ; (c) couleur dite / mesurée :
  chaises brunes d'app-002 à revoir sur le film `nuit1` ; (d) carrelages de sol à motif, crédences à motif ; (e) moulures et
  rosaces ; (f) miroirs : hauteur (juge à faire). Mercredi-jeudi : TRELLIS.2 avec les découpes (meubles bien vus).
- Disque D : ~49 Go libres à 22 h (un tournage en prend ~7 à 10) : surveiller ; ménage permis seulement sous 30 Go (accord 5).

**Notes de 23 h 30 (30/11), pendant le tournage `nuit1`** :
- Vu sur les planches d'app-001 de `nuit1` : coupole géante disparue, îlot BLANC (couleur dite), tabourets jaunes, lit à tête
  capitonnée claire. RECUL : le fauteuil jaune du séjour sort CRÈME (il était jaune dans `jour2`) : avec les découpes la
  ressemblance compte plus et la couleur, tolérée à 26, a laissé passer un crème. Corrigé dans le code APRÈS le départ de
  `nuit1` (tolérance 16 pour une couleur VIVE : `meubles_ressemblants.VIVE`, `COULEUR_MAX_VIVE`), PAS ENCORE REJOUÉ : à la fin
  du tournage, refaire pose + choix d'app-001 (`poser_photos_lues.py` puis `meubles_ressemblants.py --planche`, entrées
  `..\atelya\b2\semaine\nuit1\app-001\`) et vérifier que le fauteuil redevient jaune sans rien casser d'autre (canapés,
  chaises), sur les quatre logements. Lustres de la cuisine d'app-001 toujours faux (pas de suspension « cage noire » au
  catalogue).
- DISQUE D : 41,6 Go à 23 h 24, ~6 Go de moins par logement tourné → il peut passer SOUS 30 Go vers la fin de `nuit1`.
  Accord 5 : ménage permis seulement alors, dans cet ordre, chaque suppression notée au journal : (a) mes essais non gardés :
  `..\atelya\b2\semaine\jour2-arrete-19h25`, `…\tmp-blender`, `…\tmp-paquet-teintes`, `…\soir1`, `…\soir2`, et dans le studio
  Unreal les imports d'essai `app001j2` (tournage arrêté) : `D:\Atelya-Unreal\AtelyaStudio\Content\Logements\app001j2` et
  `D:\Atelya-Unreal\Paquets\app001j2` ; (b) seulement si cela ne suffit pas : `D:\Atelya-Unreal\Logements-ranges` (29 Go).
  NE PAS supprimer `jour1`, `jour2`, `nuit1` (comparaisons pour NT) ni `jour0`.

**État à 1 h 20 (1/12) — FIN DU JOUR 1 ; c'est CE BLOC qui fait foi** :
- Tournage `nuit1` FINI (48 vues, niveaux Unreal `app00Xn1`) : `..\atelya\b2\semaine\nuit1\`, planches contre `jour1` dans
  `…\nuit1\planches\` (image envoyée à NT : `nuit1-pour-nt.jpg`), juge de la lumière `…\nuit1\juge-lumiere\` (38 vues :
  sol L −9,9 → −4,4 ; sol rouge −3,2 → −0,9 ; murs L −3,3 → −0,9 ; écart vue par vue 18,8 → 19,2).
- Série complète des tests lancée à 1 h 10 : résultat dans `..\atelya\b2\semaine\tests-2026-12-01-01h.txt` (dernière ligne
  « code=0 » attendue) ; À LIRE au réveil suivant ; tout échec se corrige avant le reste.
- Rien ne tourne sur la carte graphique. Disque D : 38 Go (ménage de l'accord 5 seulement sous 30 Go ; liste dans les
  « Notes de 23 h 30 »).
- **MARDI (jour 2), dans l'ordre** : (a) appareils d'app-001 : écarter la cloison bleue (rectangles « caisson » de la
  lecture) des lignes de mur dans l'étape « appareils », juger au corrigé à la main et sur planche Blender ; (b) rideaux
  blancs du logement A = voilages ? (regarder la photo, corriger la lecture) ; (c) découpes pour les tableaux (contour du
  tableau), les objets accrochés et les « manquants » ; (d) sols et crédences À MOTIF (cubes d'app-001) ; (e) moulures et
  rosaces ; (f) table blanche du logement A sortie en bois (couleur dite « blanche » : pourquoi pas suivie ?) ; (g) app-006
  si le temps le permet. Mercredi-jeudi : TRELLIS.2 avec les découpes pour les meubles bien vus (fauteuil jaune, lustres :
  ce que le catalogue n'a pas).
- Tournage : UN par nuit désormais (disque) ; dans la journée, les places se regardent dans Blender.

**État à 1 h 50 (1/12) — c'est CE BLOC qui fait foi pour la suite du JOUR 2** :
- Série complète des tests (1 h 10 → 1 h 32) : **1 331 réussis + 1 attendu**, aucun échec.
- **Appareils d'app-001 : hypothèse RÉFUTÉE.** Mesure de départ (`nuit1`, contre `verites/app-001/cameras-photos.json`) :
  médiane 0,72 m, au pire 2,92 m (photo-02, relevé « approchée »), photo-04 à 2,04 m, photos 03 / 06 / 07 à ~1 m ; l'affinage
  reste « depart » sur les photos 02, 03, 04. Essai `pc\semaine\essai_caches_appareils.py` : écarter la cloison bleue
  (rectangles « caisson » de la lecture) de l'affinage ne change RIEN (identique au centimètre). Le défaut est dans le PREMIER
  CALAGE des photos du grand séjour (bloc de 7 photos), pas dans l'affinage. `caches_de` reste dans `affiner_les_appareils`,
  non branché. NE PAS refaire cet essai.
- **Prochaines actions, dans l'ordre (jour 2)** :
  1. Appareils d'app-001, vraie cause : regarder le bloc du séjour (7 photos) — le journal du calage
     (`..\atelya\b2\semaine\nuit1\app-001\journaux\photos.txt`), la marge du bloc, les poses relatives de DA3 contre le relevé ;
     le zoom (photos 04, 05 : 630-650 pour 520-540 vrais) ; est-ce le bloc entier qui est mal posé (alors toutes ses photos
     sont décalées du même vecteur) ou des photos isolées ? Calculer ce vecteur avant d'écrire quoi que ce soit.
  2. Meubles sans modèle de la bonne couleur au catalogue (table blanche du logement A : 6 modèles regardés, le plus proche
     à 44,7 d'écart ; fauteuil jaune d'app-001 : jaune pâle à 25) : pour les meubles SIMPLES (table, bureau, console, banc,
     étagère), un dessin sur mesure d'Atelya à la couleur dite et à la taille mesurée (`moteur/blender/sur_mesure.DESSINS`,
     `poser_meubles.bloc` est déjà pris quand un meuble n'a pas de fichier) quand l'écart de couleur du meilleur modèle dépasse
     ~30 ; pour les autres (fauteuil, lustres) : TRELLIS.2 mercredi-jeudi.
  3. Découpes pour les tableaux (contour au lieu du rectangle), les objets accrochés, les « manquants ».
  4. Sols et crédences à motif ; moulures et rosaces ; rideaux blancs du logement A (voilages ?) ; app-006.
  5. Le soir : UN tournage (`lancer_tournage.ps1 jour3 j3`), puis ménage du disque s'il est sous 30 Go.

**Séjour d'app-001, mesuré à 1 h 45 (1/12) — action 1 du jour 2, à poursuivre** : appareil du CALAGE (avant affinage) contre
le relevé à la main, les 7 photos du séjour : décalage moyen (−0,70 ; −0,72) m, puis un reste de 0,1 à 2,0 m par photo ; le
rapport des distances entre appareils vaut 0,94 en médiane (0,15 à 1,44) : le groupe n'est pas seulement glissé, il est déformé.
Les ZOOMS du calage sont trop serrés (604 pour 487, 617 pour 520, 630 pour 540 ; défaut connu de MoGe-2) : un zoom trop serré
recule l'appareil ET resserre le champ, d'où l'impression « trop près » dans le film. L'affinage corrige le zoom quand il
trouve les lignes du mur (photo 01 : 505 puis 485 pour 487) mais échoue (« depart ») sur les photos 02, 03, 04, et se
trompe sur la 05 (634 pour 520). PISTES à mesurer, pas faites : (1) un zoom COMMUN aux photos d'un même logement (même
photographe, même objectif : relevé 487-540 sauf une à 621), pris sur les photos où l'affinage a réussi avec le meilleur
accord, puis imposé aux autres avant de recaler leur place ; (2) recaler la place avec ce zoom (`caler(..., zoom_par_fuites)`
existe « en réserve » : relire pourquoi il n'a pas été gardé le 15/11 — chambres jumelles — avant de retenter) ; juge :
ce même tableau + `pc\essais-place-appareils\juger.py` sur app-001, app-002, app-003, et le banc des jumelles.

**État à 2 h 50 (1/12) — action 1 du jour 2 FAITE (à confirmer dans le film de ce soir)** :
- **Calage EN DEUX TEMPS, par défaut** (`caler_photos.caler` → `_caler` ; `zoom_commun`, `ZOOMS_EN_DESACCORD` = 3 %,
  `ATELYA_ZOOM_COMMUN=0` = un seul calage) : quand les zooms affinés des photos d'un logement se contredisent, second calage
  au zoom commun (leur médiane). Dispersion mesurée : app-001 10,3 %, logement A 4,6 %, app-002 / 003 / 004 < 1 % (non
  déclenché). Outils : `pc\semaine\mesurer_zooms.py`, `essai_zoom_commun.py`, `meubles_selon_les_appareils.py`.
  app-001 contre le relevé à la main : place médiane 0,79 → 0,57 m, au pire 2,93 → 1,66 m, 8 photos sur 11 mieux, 1 moins bien
  (photo-06) ; meubles posés depuis ces appareils : NEUTRE (32 retrouvés sur 44 dans les deux cas ; bonne sorte 31 → 30,
  accrochés 9 → 8, écart 0,40 → 0,38 m) ; planche Blender `..\atelya\b2\semaine\tmp-blender\comparaison-app-001.jpg`
  (photos 01, 02, 04) : cadrages plus proches des photos (champ plus large, coin repas mieux composé).
  NON couvert par le banc des pièces jumelles (il tourne sans affinage : le second calage ne s'y déclenche pas).
  À VOIR dans le film `jour3` : séjour d'app-001, et le logement A (seul autre logement où il se déclenche, sans relevé).
- La cloison bleue reste trop massive dans les vues du séjour (bloc plein de 2,22 × 1,27 m) : son épaisseur vient des faces
  vues de côté ; en vrai c'est un « U » de cloisons minces. Piste : pour un volume bâti, ne garder comme épaisseur que ce que
  DEUX photos confirment, sinon l'épaisseur d'une cloison (12 cm) posée sur sa face la mieux vue.
- **Suite, dans l'ordre** : (2) meubles simples dessinés par Atelya quand le catalogue n'a pas la couleur (table blanche du
  logement A) ; (3) découpes pour tableaux, accrochés, « manquants » ; (4) sols et crédences à motif ; moulures et rosaces ;
  (5) ce soir UN tournage `lancer_tournage.ps1 jour3 j3` ; ménage du disque s'il passe sous 30 Go (37,9 Go à 2 h 20).

**État à 2 h 55 (1/12)** : action 2 FAITE — meubles simples DESSINÉS par Atelya (`moteur/blender/equipements.table` pour table,
bureau, table basse, table d'appoint ; règle dans `outils/habillage/meubles_ressemblants.py` : `DESSINABLES`,
`SANS_MODELE_DE_CETTE_COULEUR` = 30, modèle `atelya-dessin`). Sur les quatre logements : seule la table blanche du logement A
est dessinée ; vue dans Blender (`..\atelya\b2\semaine\tmp-blender\planches\app-005-table.jpg`). À voir dans le film `jour3`.
Idée abandonnée : amincir la cloison bleue (c'est bien un volume fermé vu de l'extérieur : le bloc plein est juste).
**Suite** : (3) découpes pour les tableaux (contour au lieu du rectangle), les objets accrochés et les « manquants » de la
lecture ; (4) sols et crédences à motif ; (5) moulures et rosaces ; (6) app-006 ; ce soir UN tournage `jour3` (suffixe `j3`).

**État à 3 h 40 (1/12)** : action 3 FAITE (commit 2e23b65) — les découpes servent à trois choses de plus :
- **coins des tableaux** lus sur leur découpe (`photos_lues.coins_du_masque`, `QUADRILATERE_MIN` = 0,92 ; `redresser(...,
  tels_quels=True)`) : 16 tableaux sur 18 (app-001, app-002, logement A) ; cadres mieux entiers, gain PETIT à l'image
  (`..\atelya\b2\semaine\point8\tableaux-coins.jpg` : ligne du haut avant, ligne du bas après) ;
- **objets ajoutés par la lecture** (« manquants », numéros négatifs) découpés aussi (`masques.rectangles_a_decouper`,
  `meme_boite` ; la boîte est rangée avec la découpe ; `decouper_photos.py` refait une photo dès qu'un rectangle voulu n'a pas
  SA découpe) : 80 faites, 64 utilisables (`..\atelya\b2\semaine\point10\manquants.jpg`) ; les découpes des quatre logements
  sont REFAITES dans `..\atelya\lectures-photos\<logement>\masques\` ;
- **couleur des accrochés et des éléments de cuisine** sur la découpe (`photos_lues._couleur(rgb, boite, masque)`).
- Choix par ressemblance : une vue ajoutée par la lecture compte si elle a sa découpe ET n'est pas coupée par le bord de la
  photo (`BORD_PHOTO_PX`) : un seul meuble change sur quatre logements (lampadaire à trois pieds du logement A) ; les autres
  objets ajoutés sont coupés par le bord (fauteuil jaune d'app-001 compris : pas de gain là).
- Banc court identique (62 / 60 / 11 sur 74, accrochés 17/18, 0 collision). Effet honnête : PETIT.
- Vu en route, PAS traité : filigrane de l'agence (arcs blancs) recopié sur des tableaux du logement A ; télévision un peu
  moins noire quand sa couleur est lue sur la découpe (reflets), sans effet connu sur son dessin.
**Suite** : (4) sols et crédences à motif ; (5) moulures et rosaces ; (6) app-006 ; ce soir UN tournage `jour3` (suffixe `j3`).

**État à 8 h 15 (1/12)** : (de 3 h 40 à 7 h 28 la conversation s'était arrêtée : rien n'a tourné ; 12 fausses alertes du contrôle
de santé = journaux de 3 h 30 sans ligne de fin, corrigé.) Action 4 « sols à motif » : **le carrelage recopié de la photo**, PAR
DÉFAUT (`ATELYA_MOTIF_PHOTO=0` = comme avant) — `moteur/motif_photo.py` 0.1.0 :
- sol carrelé mis à plat (`parquet_photo.sol_dans_le_sens`, dans le sens des murs de la pièce, `reconnaitre_sols.sens_des_murs`),
  bois franc écarté, lumière retirée, JOINTS (traits fins sombres) comparés à eux-mêmes décalés → RÉSEAU (deux pas, toutes
  directions) ; seule la part du sol qui se répète est gardée (`part_qui_se_repete`, tolérante à 2,5 px) ;
- la mise à plat n'est juste qu'à 10-15 % près (cubes d'app-001 mesurés 21 et 25 cm à 68°) : recopier les traits tels quels
  donnait une matière floue (essayé, écarté) → **familles de pose** (`forme_du_reseau` : carré / rectangle / triangle ; `poser` :
  carres, rectangles, hexagones, cubes, cubes_inverses), ajustées sur les joints vus (`famille_de_pose`, corrélation circulaire,
  `FAMILLE_MIN` 0,25), redessinées RÉGULIÈRES, remises d'équerre avec les murs (45° carrés, 90° triangles, au plus 12°) ;
- couleurs : relevées au CŒUR de chaque carreau vu (`CŒUR` 0,45), une PALETTE par forme avec les fréquences (poses mélangées :
  losanges blancs, gris, ocre posés au hasard) ; clarté ramenée à `couleur_photo` par un seul gain (pas de couleur : la zone peut
  mordre sur le parquet) ; matière dessinée carrée, sans couture (`cote_de_l_image`), tirage de chaque carreau fixé par sa place.
- Branché : `reconnaitre_sols.motifs_des_sols` → `sol_vers_logement` (matière `carrelage_photo`, champ `motif` du format `Sol`),
  `habillage.motifs_sur_mesure` / `matiere_d_un_sol` (« cph_… », sorte carrelage), `construire` (images dans
  `matieres-sur-mesure`, prises par Blender et le paquet Unreal comme un parquet sur mesure), écran de vérification (option
  « Carrelage recopié de vos photos »).
- Mesuré : sols des quatre logements identiques à hier SAUF les deux zones carrelées de la cuisine d'app-001 (cubes, pas 23 cm,
  ajustement 0,80 sur photo-06, 0,80 sur photo-05 : les deux photos d'accord). Cuisine d'app-002 (grands carreaux unis, joints
  dans un seul sens lisibles) : aucun motif net → catalogue (inchangé). Planches : `..\atelya\b2\semaine\point11\
  cubes-photo-aplat-matiere.jpg` (photo | sol mis à plat | matière) et Blender `…\point11\blender\planches\comparaison-app-001.jpg`.
- Tests : `tests/test_motif_photo.py` (5) ; série complète : 1 339 réussis + 1 attendu (avant la crédence ; tests ciblés et écran verts après).
- CRÉDENCE (8 h 30, commit b4ee31e) : lecture d'app-001 complétée (photos 05 et 06 : faïence en crédence « cubes blancs, gris
  et ocre », avec `blanc`) ; `motif_photo.mur_a_plat` (pan de mur de face, vu depuis la pièce) ; MAIS le motif lu sur le mur
  est FAUX (« rectangles 5 × 53 cm » : mur mis à plat étiré ~1,7 fois en hauteur, appareils devant) → `murs_photos.MOTIF_MUR`
  EN RÉSERVE (`ATELYA_MOTIF_MUR=1`). Par défaut : `reconnaitre_sols.motifs_aux_faiences` (deux clés : les mots de la lecture
  « cube » / « hexagon » / « damier » ET le motif mesuré au sol de la même pièce) → la crédence d'app-001 (3,05 m, 0,90-1,50 m)
  prend les cubes du sol. Nouvelle règle générale : un pan dont les bouts montrés tombent sur un AUTRE mur que son milieu =
  doute, rien n'est posé (photo-06 : appareil collé à un mur, 0,27 m). Planche Blender `…\point11\blender\planches2\`.
- RESTE : couleurs un peu pâles (ocre moins vif que la photo) ; grands carreaux unis (taille des carreaux) ; à juger dans le
  film `jour3`.
**Suite** : (5) moulures et rosaces, (6) app-006 ; ce soir UN tournage `jour3` (suffixe `j3`).

**État à 9 h 10 (1/12)** — fait depuis 8 h 30, tout enregistré et poussé :
- **Rosaces** (0296895) : `photos_lues.rosaces` (au moins un tiers des vues d'un luminaire disent « sur rosace » → rosace collée
  au plafond, centrée, 50-60 cm) ; le mot de la lecture suit le luminaire (`objets_accroches` : `dit` dans les vues) ; sorte
  « rosace » (équipement, `blender/equipements.rosace`), « à plat » pour les collisions. Lecture d'app-002 : rosace sur les photos
  01, 03, 04, 05, 06 (planche des 40 luminaires lus : `..\atelya\b2\semaine\point12\luminaires.jpg` : SEULE rosace des quatre
  logements). Banc court identique. Planche Blender `…\point12\blender\planches\comparaison-app-002.jpg`.
- **Moulures murales** : aucune photo n'en montre (corniches moulurées déjà construites) : rien à faire.
- **Mur de marbre** (6a3558b) : `murs_photos.pierre_dite` (« marbre » + « blanc » → `marbre_blanc_veine`), ambientCG Marble019
  téléchargé (CC0 lue et rangée `..\atelya\licences\ambientcg-2026-12-01\`, registre à jour, total semaine ~1,23 Go),
  `matieres.MURS_SEULEMENT` (jamais un sol). Seule la salle d'eau d'app-004 change. Pas vu dans Blender (appareil de la
  photo-11 sur le seuil, porte fermée dans Blender) : à voir dans le film.
- **Sol vu depuis un seuil** (0db49fd) : `sol_a_plat.piece_montree` ; 3 photos d'app-004 (salle d'eau, cuisine, séjour vus de
  l'entrée) ; salle d'eau et cuisine : sol enfin vu (1,5 et 1,6 m²) mais trop peu pour décider (sol par défaut, comme avant).
- **Ménage (accord 5a)** : D à 22,7 Go à 8 h 50 : mes maquettes Blender des planches du matin (point11 9 Go, point12 4,2 Go)
  → 24 fichiers .blend supprimés (planches gardées) → 35,8 Go. L'outil des planches efface désormais ses maquettes (8f4aa60).
- **Tournage `jour3` LANCÉ à 9 h 06** (copie 8f4aa60, suffixe `j3`), fin prévue ~12 h 30, journal
  `..\atelya\b2\semaine\jour3\tournage.log`. À faire à la fin : planches contre `nuit1`, juge de la lumière, regarder les vues
  des cuisines d'app-001 (cubes au sol et en crédence), du séjour d'app-002 (rosaces), de la salle d'eau d'app-004 (marbre),
  des tableaux (coins), du logement A (calage en deux temps, table dessinée).
- Piège : les journaux de mes essais doivent finir par une ligne `code=…`, sinon le contrôle de santé les croit en cours et
  REFUSE le tournage (arrivé deux fois aujourd'hui).
**Pendant le tournage (rien de lourd)** : préparer l'essai TRELLIS.2 de demain (meubles bien vus, découpes SAM 2), lire.
**Après** : planches, puis TRELLIS.2 ; (6) app-006 plus tard.

**9 h 20 (1/12)** : NT a ÉLARGI la permission du disque (mémoire `semaine-autonome-2026-12.md`) ; ménage fait : 204 Go libres
(liste `..\atelya\b2\semaine\menage-2026-12-01.txt`). Tournage `jour3` : app-001 SAUTÉ (lecture de fenêtre attendue : depuis le
calage en deux temps, la photo-02 « voit » O6 ; l'image agrandie ne montre que le mur → lue « non », `vitrages.json` récrit) ;
À RELANCER pour app-001 seul quand le tournage aura fini : `lancer_tournage.ps1 jour3 j3 app-001`. Préparé pendant le tournage :
`outils/habillage/fabriquer_meubles.py` (essai TRELLIS.2, accord 3) : 10 candidats sur les quatre logements, 7 bons à l'œil
(`..\atelya\b2\semaine\trellis\candidats.jpg`) ; écartés à la main pour l'essai : lit d'app-002, table du logement A (la règle
automatique les laisse encore passer).

**État à 11 h 40 (1/12)** : tournage `jour3` fini à 11 h 19 pour app-002, app-004, app-005 (aucun plantage) ; app-001 relancé
SEUL à 11 h 19 (même essai, suffixe `j3`) : veille en cours. Planches photo | nuit1 | jour3 : `..\atelya\b2\semaine\jour3\
planches\` (`pc/verification/planches_etat_des_lieux.py --dossier …\jour3 --avant …\nuit1 <logements>`). Vu :
- app-002 séjour : la rosace apparaît au plafond (discrète, blanc sur blanc) ; le lustre reste le mauvais modèle (bras) ;
- app-004 salle d'eau (photo-11) : mur en MARBRE veiné au lieu de grands carreaux unis ; veines trop fines et pâles → image du
  marbre posée à 2 m au lieu de 1,2 m (commit suivant, à voir au prochain film) ; sol toujours carreaux beiges (vrai : grands
  hexagones blancs) : la brique du motif ne trouve pas le réseau sur cette photo (barres de la paroi de douche et WC plus forts
  que les joints fins, 3-4 carreaux de large seulement) : LIMITE notée, pas réglée sur un seul cas ;
- logement A : table BLANCHE (dessinée par Atelya) comme sur la photo ; miroir au-dessus de la cheminée ; vue de l'entrée
  (photo-09) qui montre enfin le séjour (calage en deux temps) ; rien en recul vu.
**Ensuite** : planches d'app-001 (cubes au sol et en crédence, tableaux) quand son tournage finit, juge de la lumière sur les
quatre, message du jour à NT ; puis TRELLIS.2 sur les 7 candidats (`fabriquer_meubles.py fabriquer`, ComfyUI à lancer).

**État à 12 h 25 (1/12)** : app-001 filmé (fin 12 h 09, aucun plantage) ; planches `..\atelya\b2\semaine\jour3\planches\` ;
planche du message à NT (envoyée) `…\jour3\planches\jour3-pour-nt.jpg`. app-001 : CUBES au sol ET sur la crédence dans le
film, vue de la photo-06 débouchée. Juge de la lumière (48 vues, `…\jour3\juge-lumiere.log` ; nuit1 rejoué : `…\nuit1\
juge-lumiere-2.log`) : image d'ensemble inchangée ; écart de couleur du sol 19,3 → 17,5 ; murs 6,9 → 7,5 et dehors 9,1 → 10,7
(surtout app-001, dont les appareils ont bougé avec le calage en deux temps : vues pas prises au même endroit). ComfyUI lancé
(127.0.0.1:8188) ; FABRICATION TRELLIS.2 EN COURS de 7 meubles (journal `..\atelya\b2\semaine\trellis\fabrication.log`,
~15 min chacun) : app-001 tabourets, rangement, bibliothèque ; app-002 deux bibliothèques, buffet ; logement A table basse.
**Ensuite** : regarder chaque objet fabriqué (`pc/essais-meubles-photo/voir_objet.py`), les poser (`fabriquer_meubles.py poser`
sur le logement du jour3, en faisant correspondre les meubles par sorte et place), planches Blender depuis la place des photos.

**État à 15 h 05 (1/12) — ESSAI TRELLIS.2 (accord 3), fait** (`outils/habillage/fabriquer_meubles.py` preparer / fabriquer / poser ;
objets dans `..\atelya\bibliotheque\meubles-abo\essais-trellis\` ; aperçus sur le processeur `pc/essais-meubles-photo/apercu_glb.py`) :
- deux lots RATÉS par ma préparation : la transparence de l'image n'est PAS suivie par l'enchaînement (mur et sol fabriqués avec le
  meuble ; puis le fond blanc fabriqué en plateau) → **détourage par BiRefNet dans l'enchaînement** (`--detourage birefnet`) : bon ;
- 7 fabriqués (5 à 24 min chacun) ; CONTRÔLE automatique avant de poser (`objet_fidele` : proportions de face à 1,6 près de celles
  du meuble sur la photo, profondeur ≥ 0,25 de la largeur) : ACCEPTÉS 3 = tabourets jaunes d'app-001 (posés sur les 5), rangement
  damier d'app-001, bibliothèque blanche d'app-002 ; REFUSÉS 4 = bibliothèque étroite d'app-001 (panneau carré), bibliothèque bois
  d'app-002 (plaque sans étagères), buffet d'app-002 (plateau noir), table basse du logement A (grande plaque de côté) ;
- planches Blender `..\atelya\b2\semaine\trellis\blender\planches-001|002\` : tabourets et rangement nettement « les mêmes » que
  sur la photo (un peu plus bas et ternes) ; bibliothèque blanche d'app-002 présente ;
- branché dans la chaîne, ÉTEINT par défaut : `ATELYA_MEUBLES_FABRIQUES=<…\trellis>` (sous-dossier par logement) ;
- **tournage `jour4` LANCÉ à 15 h 00 AVEC l'essai allumé** (copie 3bee978, suffixe `j4`) : juger les meubles fabriqués dans le film
  (et le marbre agrandi à 2 m). Vérifier dans `jour4\app-001-chaine.log` que l'étape « fabriques » a tourné.
**Ensuite** : planches jour4 contre jour3 ; si c'est bon, fabriquer d'autres meubles (préparer avec `--max` plus grand) ; la nuit
TRELLIS.2 peut tourner pendant que rien d'autre n'occupe la carte.

**État à 18 h (1/12)** : tournage `jour4` (essai TRELLIS.2 allumé, `ATELYA_MEUBLES_FABRIQUES=…\b2\semaine\trellis`) FINI à 17 h 45,
aucun plantage ; planches `..\atelya\b2\semaine\jour4\planches\` (contre jour3) ; planche envoyée à NT `…\fabriques-app-001.jpg`.
Vu : chaises jaunes et rangement damier d'app-001 DANS LE FILM (chaises un peu olive et sombres) ; bibliothèque blanche d'app-002
neutre (grise et sombre) ; marbre d'app-004 à 2 m : veines un peu plus grandes mais encore fines (Marble019 a des veines fines :
un marbre aux veines plus marquées serait mieux, à voir).
- Cause des meubles sombres trouvée : TRELLIS.2 estime du MÉTAL (14 à 46 % en moyenne) → `sans_metal` (réglage métal à 0) appliqué
  par défaut à chaque objet fabriqué et aux 7 existants (e20bde1) ; à voir au prochain film.
- Objets nommés d'après leur photo et leur rectangle (`essai_trellis_<logement>_<photo>_n<numéro>`), stables d'un passage à
  l'autre ; seuils de sélection en options (`--note-faible`, `--couleur-loin`).
- **Second lot lancé à ~17 h 55** (ComfyUI relancé) : 9 meubles (chaise, lit, table basse d'app-001 ; canapé, lit, table,
  bibliothèque d'app-002 ; chevet et table du logement A) ; journal `..\atelya\b2\semaine\trellis\fabrication-2.log`. Aucun retrait à
  la main : le contrôle `objet_fidele` décide.
**Ensuite** : aperçus et contrôle ; arrêter ComfyUI ; planches Blender ; puis UN tournage de nuit des quatre logements avec l'essai
allumé (`jour5`, suffixe `j5`), série complète des tests avant ; ménage si besoin.

**État à 19 h 10 (1/12)** : second lot TRELLIS.2 fini (18 h 50, `trellis\fabrication-2.log`) ; 16 objets en tout. CONTRÔLE affiné
(`fabriquer_meubles.py`) : orientation des meubles allongés sur leur grand côté, dossier ou tête vers l'arrière (`orienter`,
canapé d'app-002) ; meubles BAS jugés sur des proportions vraisemblables pour leur sorte (`BAS`) ; « un seul morceau »
(`part_du_morceau_principal`, silhouettes de face et de côté, ≥ 0,92) ; plus de LITS fabriqués (`FABRICABLES`). Acceptés : app-001
tabourets, chaises grises, rangement damier, table basse ovale ; app-002 canapé, bibliothèque blanche ; tout le reste refusé.
Planches Blender `trellis\blender2\` : canapé d'app-002 nettement mieux, table basse mieux, chaises bonnes de forme mais gris FONCÉ
(photo gris clair). Clarté ramenée à la photo : écrite (`a_la_clarte_de_la_photo`) mais EN RÉSERVE (gains de 0,6 à 2,5, faussés par
les parties cachées et ce qui encombre les meubles) ; objets remis tels qu'avant.
**Ensuite** : série complète des tests (en cours, `tests-2026-12-01-19h.txt`), puis tournage de NUIT `jour5` (suffixe `j5`) des quatre
logements avec `ATELYA_MEUBLES_FABRIQUES` ; demain matin : planches jour5 contre jour3, juge de la lumière, message du jour.

**État à 20 h 40 (1/12)** : tournage `jour5` (suffixe `j5`, essai TRELLIS.2 allumé) LANCÉ à 19 h 29 (calcul 8488, journal
`..\atelya\b2\semaine\jour5\tournage.log`) ; app-001 : étape « fabriques » faite (11 meubles avec un objet fabriqué, bibliothèque
refusée, lit au catalogue, 0 collision), chaîne finie, vues en cours ; veille relancée toutes les 30 min.
**app-006, travail sur papier pendant le tournage (7b5859f)** : lecture du plan par Claude, REZ-DE-CHAUSSÉE SEUL
(`verites/app-006/lecture_du_plan.py` → `..\atelya\lectures-claude\app-006-fiche.json`, `niveau_lu` + trois `autres_niveaux`) ;
traduite sans photos (`..\atelya\lectures-claude\app-006\` : échelle lue par les surfaces, ~28 px/m, 22 murs, 13 ouvertures,
10 pièces ; doutes forts attendus : plusieurs niveaux, escalier sans porte, entrée et palier plus grands que leur surface « au
sol » à cause des escaliers, séjour −14 %). Photos rangées : `..\atelya\photos-clients\app-006\photos\` (01-04 = salle à manger,
séjour, salle à manger, cuisine ; `dehors\` 05-07 = jardin ; les 12 photos des autres niveaux écartées, liste dans
`photos-du-depot.json`). Chaîne et tournage connaissent `app-006`. Vu sur les photos : séjour SURÉLEVÉ d'une marche et séparé
de la salle à manger par une large ouverture (le plan ne dessine ni marche ni mur : laissé tel quel), sol de la cuisine en
tomettes.
**Prochaine action** : (1) attendre la fin du tournage (veille) ; (2) APRÈS le tournage (carte graphique libre) pour app-006 :
`traduire_fiche.py traduire ../atelya/photos-clients/app-006/app-006.jpg --fiche ../atelya/lectures-claude/app-006-fiche.json
--sortie ../atelya/lectures-claude --photos ../atelya/photos-clients/app-006/photos` (hauteur sous plafond), puis
`preparer_photos.py` et lecture des photos (`verites/app-006/lecture_des_photos.py`), puis calage + `preparer_vitrages.py` et
lecture des fenêtres, puis chaîne ; (3) demain matin : planches jour5 contre jour3, juge de la lumière, message du jour.

**État à 23 h (1/12)** : tournage `jour5` FINI à 22 h 29 (3 h, code 0, aucun plantage ; mémoire au pire ~8 Go libres) ;
planches `..\atelya\b2\semaine\jour5\planches\` (contre jour3) ; juge de la lumière `jour5\juge-lumiere.log` : identique à jour3
au bruit près (murs 79,26 pour 79,20 ; sol 56,96 pour 57,07 ; écart de couleur du sol 17,9 pour 17,5) : AUCUN RECUL. Vu : tabourets
fabriqués d'app-001 = la vraie forme (chaises ajourées), moins sombres qu'à jour4 (mat), encore un peu olive ; canapé fabriqué
d'app-002 = la bonne forme, mais GRIS au lieu de crème (couleur des objets fabriqués : à traiter).
**app-006 DE BOUT EN BOUT (premier passage, 22 h 45-23 h)** : HSP 2,70 m d'après les photos (4 sur 4) ; 4 photos sûres ; lectures
écrites (c9455c7 : 4 photos, 2 baies lues, 5 vues de fenêtres écartées avec leur raison) ; chaîne reprise `--depuis lectures` →
import en 6 min, 0 collision (`..\atelya\b2\semaine\app-006\chaine\`, niveau Unreal `app006`) ; vues
`…\chaine\vues\film-contre-photos.jpg`. CONSTATS : salle à manger reconnaissable (table, chaises rouges, grandes baies) mais vue
par les baies = aplat gris-vert (toile non peinte ?), chaises modernes au lieu de médaillons, table claire au lieu de foncée,
bibliothèque murale et vaisselier absents ; photo 02 : APPAREIL FAUX (face à une grande baie voilée au lieu du séjour surélevé ;
déjà soupçonné à la lecture des fenêtres : la pièce donnée « séjour » alors que le photographe est dans la salle à manger) ;
cuisine : péninsule et fenêtre là, table de verre rendue en table blanche, tomettes absentes.
**Prochaine action** : (1) demain matin : message du jour à NT (planches `jour5\planches\app-001-photo-05.jpg`,
`app-002-photo-07.jpg`, et `app-006\chaine\vues\film-contre-photos.jpg`) ; (2) app-006 : pourquoi la vue par les baies est un
aplat (toile, distance, photos voilées ?) ; la photo 02 (pièce donnée « séjour » vs photographe dans la salle à manger : dire
« salle à manger » ? le côté ouvert devrait le permettre — mesurer) ; tomettes (sol « carreaux » lu, rendu ?) ; (3) couleur des
meubles fabriqués (canapé crème sorti gris) ; puis cuisines et salles d'eau, petits objets.

**État à 23 h 45 (1/12)** : app-006 refait trois fois ce soir (maquette et niveau `app006` à jour :
`..\atelya\b2\semaine\app-006\chaine2\`, vues `…\chaine2\vues\film-contre-photos.jpg` ; versions d'avant `vues-1`, `vues-2`).
(a) VUE PAR LES BAIES en aplat gris-vert : cause = la baie de la salle à manger n'était peinte que d'après la photo 03 (petite) ;
la photo 01, où le jardin se voit en grand, était lue « non » par moi → lue (cc292ea). (b) PLAN RELU après avoir vu les photos :
les petits traits du plan à y ≈ 413 et 447 séparent DEUX portes-fenêtres par un pan de mur de ~1,2 m (le mur au tableau des
photos) ; avant : une seule baie de 4,8 m (cc292ea ; correction dite dans la lecture). Résultat dans le film : deux baies, pan
de mur avec son tableau, rideaux beiges, jardin par la baie de la photo 01 : nettement plus proche. (c) SOL DE LA CUISINE :
granit choisi, teinte bloquée [4, 4, 4] (gris pâle) → règle générale `reconnaitre_sols._atteignable` (040d470) : une matière qui
ne peut pas prendre la couleur de la photo n'est plus choisie ; vérifié qu'aucun autre logement n'avait de teinte bloquée (rien
ne change ailleurs) ; app-006 : carrelage clair et chaud, MAIS pas les tomettes (la couleur mesurée sur cette photo très claire
est elle-même pâle [0,59 ; 0,50 ; 0,49]). Restent sur app-006 : photo 02 (appareil faux : pièce donnée « séjour » alors que le
photographe est dans la salle à manger), chaises médaillon, table foncée, bibliothèque murale et vaisselier absents, table de
verre de la cuisine, marche du séjour.
**Prochaine action** : demain matin (2/12) : série complète des tests ; message du jour à NT (planches `jour5\planches\
app-001-photo-05.jpg`, `app-002-photo-07.jpg`, `app-006\chaine2\vues\film-contre-photos.jpg`) ; puis couleur des meubles
fabriqués (canapé crème sorti gris), cuisines et salles d'eau, petits objets ; tournage de midi `jour6` avec app-006 en plus
(`lancer_tournage.ps1 jour6 j6 app-001 app-002 app-004 app-005 app-006`).

**État à 1 h (2/12)** — NT a regardé les planches (1/12 au soir) : « il y a encore énormément de choses mal faites » ; épaisseurs
fausses (le comptoir de la cuisine d'app-006 en bloc de 60 cm au lieu d'un muret fin) ; « comment se fait-il qu'on n'ait jamais
travaillé ce point » ; puis « fais ce qu'il y a de plus optimal […] c'est toi le pilote ». Réponse franche donnée (aucun juge ne
mesurait les épaisseurs ; le plan pris pour vrai ; taille réelle mesurée pour 4 sortes seulement ; Claude mettait les progrès en
avant). Nouvelle règle de travail (mémoire `ce-qui-est-faux-d-abord`) : chercher ce qui est faux avant de parler de progrès.
Fait cette nuit (sans recul mesuré sur les 5 logements) :
- `pc/verification/releve_epaisseurs.py` : murs < 6 cm ou > 40 cm (app-002 : 2 cloisons de 4,7 cm, 3 blocs de 62-81 cm = gaines
  probables ; app-005 façade 62 cm vraisemblable) ; la plupart des objets « à la profondeur par défaut » ne sont pas faux (cuisine
  60 cm, bibliothèque 30 cm) : la vraie erreur = la SORTE lue.
- **sorte MURET** (0ff50ed) : demi-cloison ou comptoir, longueur et hauteur mesurées, épaisseur d'un muret (12 cm, jamais mesurée :
  bruit du relief), jamais jusqu'au plafond, tablette d'après les mots (« tablette bois ») ; app-006 : comptoir 1,69 m × 0,12 ×
  1,15 m, planche Blender `..\atelya\b2\semaine\app-006\planche-muret\images\`. Reste : le linéaire du fond de la cuisine d'app-006
  n'est pas posé (déjà le cas avant ; évier et micro-ondes non posés).
- **MOTS DE LA LECTURE** dans le choix du catalogue (19a7fea) : cuir, capitonné, verre, rotin, laqué, club… (titres anglais d'ABO) ;
  5 meubles changent, tous vers le dit ; un ou deux modèles suffisent quand les mots ont décidé. Le catalogue n'a PAS de chaise
  médaillon : seule la fabrication aidera.
- **meubles bas dessinés** (313c148) : commode, buffet, meuble télé dessinés par Atelya à la couleur vue quand le catalogue n'a pas
  la couleur ; un meuble vu seulement COUPÉ prend le modèle le plus proche en couleur (avant : modèle par défaut) ; meubles fins
  exclus. 12 meubles changent sur 5 logements par rapport au matin.
- **salles d'eau** (988b951) : cadre chromé + poignée des parois de douche (le verre seul invisible dans le film) ; pare-baignoire
  vitré quand la lecture le dit (lectures d'app-001 et app-004 complétées).
- Tournage `jour6` (j6) des CINQ logements (app-006 compris) LANCÉ à 1 h 00 (copie 988b951, essai TRELLIS allumé) ; veille.
**Prochaine action** : à la fin du tournage, planches jour6 contre jour5 (+ app-006 contre `app-006\chaine2\vues`), juge de la
lumière, regarder SURTOUT : comptoir d'app-006, parois de douche d'app-002 / app-005, pare-baignoire, commode rouge d'app-006 ;
message du jour à NT (ce qui est faux d'abord). Ensuite : salles d'eau (faïence à motif, petits carreaux, miroirs de forme),
cuisines (linéaire du fond d'app-006, façades bois d'app-002), lits (lit double lu à une place, têtes de lit), appareils mal
placés (app-002 photo 08, app-006 photo 02), puis app-006 : marche du séjour, papier peint.

**État à 4 h 15 (2/12)** : tournage `jour6` (5 logements, app-006 compris) FINI à 3 h 57 (3 h, code 0) ; planches
`..\atelya\b2\semaine\jour6\planches\` (contre jour5) ; juge de la lumière `jour6\juge-lumiere.log` (52 vues : murs 79,2, sol
58,2, écart de couleur du sol 17,2 : rien n'a bougé) ; collisions 0 sauf la rangée connue d'app-002. Planche envoyée à NT :
`jour6\jour6-pour-nt.jpg`.
VU DANS LE FILM : comptoir d'app-006 = muret fin à tablette bois (juste) ; paroi de douche d'app-002 enfin visible MAIS douche
adossée au mauvais mur (le point mesuré tombe près d'un angle : la vraie est contre le mur du fond, banc dedans) ; pare-baignoire
d'app-001 visible ; tables basses noires d'app-005 mais EN DOUBLE et rectangulaires ; commode rouge d'app-006 sortie en bois jaune.
CORRIGÉ APRÈS LE TOURNAGE (vus dans Blender, pas encore dans le film) : couleur vive = tolérance étroite avant de dessiner
(commode rouge laquée dessinée rouge, 3daf6fd) ; matière dite pour un meuble vu coupé, table dessinée à plateau de verre quand le
catalogue n'en a pas (table de la cuisine d'app-006) ; « ovale » dessiné ovale (b247db2) ; meubles UNIQUES vus en double réunis
(table basse d'app-005 2 → 1, rien d'autre sur 5 logements, bd2d54b + c5d5c07) ; lecture d'app-002 : lit double (1c8b00d).
PIÈGE : « pytest | tail » ne s'arrête pas sur un échec (un test faux est parti dans bd2d54b, corrigé aussitôt) : tester AVANT et
lire la ligne de bilan.
**Prochaine action** : (1) la douche adossée au bon mur (règle générale : le mur que la photo montre derrière la colonne, ou le
plus long côté libre de l'angle) ; (2) cuisines : linéaire du fond d'app-006 (meuble « 6 » perdu à la pose), façades bois
d'app-002 ; (3) appareils mal placés (app-002 photo 08, app-006 photo 02) ; (4) chaises en fil blanc et chaises médaillon :
fabrication TRELLIS (essai) ; (5) faïence à motif et petits carreaux d'app-001 ; puis tournage `jour7` à midi.

**État à 5 h 20 (2/12)** : depuis le film jour6, fait et jugé sur les 5 logements (rien d'autre ne bouge) :
- DOUCHE (688918e) : un banc ou un tabouret peut être DANS une douche (ni obstacle à sa pose, ni collision) ; app-002 : douche
  contre le mur du fond, banc dedans (avant : poussée contre le mur du lavabo).
- MEUBLES ADOSSÉS dont le pied tombe derrière le mur regardé : posés contre ce mur au lieu d'être écartés (42cde73) ; app-006 :
  linéaire du fond de la cuisine, vaisselier, commode du séjour posés ; vaisselier lu « bibliotheque » (haut). Le catalogue n'a
  pas de vaisselier : petite étagère ronde à la place (faux).
- MIROIRS DESSINÉS (5bd83e1) : forme (rond, ovale, galet, octogonal), cadre (noir, blanc, bois, doré, chromé), trumeau mouluré,
  verrière, armoire de toilette ; placés par le MUR AUTOUR d'eux (`objets_accroches.place_dans_la_photo(anneau=True)` : le relief
  de leur cœur est le reflet). Reste : miroir galet d'app-001 encore trop large (vu très de biais).
- FABRICATION de la maison (vaisselier, fauteuil club, bibliothèque blanche, `trellis\app-006\`, ~11 min chacun) : les 3 REFUSÉS
  par le contrôle ; le vaisselier ressemble mais est trop mince (profondeur 0,14 de la largeur) ; assouplir la règle laisserait
  passer la bibliothèque-plaque d'app-002 : NON changée. Chaises médaillon : aucune vue nette (elles se cachent entre elles).
- BANC OFFICIEL (relevés à la main, `..\atelya\b2\semaine\banc-miroirs.log`) : app-001 37 / 37 / 8 sur 44, accrochés 10/10 en trop 7,
  sols 91 % ; app-002 25 / 23 / 3 sur 30, accrochés 7/8 en trop 3, sols 100 % ; 0 collision : AUCUN RECUL.
- Tournage `jour7` (j7, 5 logements, copie 5bd83e1) LANCÉ à 5 h 19 ; veille.
Défauts connus à reprendre : appareil faux de la photo 02 d'app-006 (calage « sûr » à tort, 2 m et 55° à côté) ; appareil de la
cuisine d'app-002 (photo 08) collé au réfrigérateur ; chaises en fil blanc / médaillon (ni catalogue ni fabrication) ; faïence à
motif et petits carreaux d'app-001 ; vasque en bol au lieu d'un lavabo intégré ; marche et papier peint du séjour d'app-006.
**Prochaine action** : planches jour7 contre jour6 (et app-006), juge de la lumière, message à NT (ce qui est encore faux
d'abord) ; puis les vues prises du mauvais endroit (calage sûr à tort).

**État à 11 h (2/12)** : tournage `jour7` FINI à 10 h 29 (5 h 10 : vues plus lentes, 4-6 min chacune, mémoire presque pleine
par moments : creux passagers à 1,8-1,9 Go libres, aucun plantage ; Unreal en deux processus 9-10 + 4-5 Go). Planches
`jour7\planches\` (contre jour6) ; juge de la lumière (52 vues) stable : murs 79,3, sol 58,4, relief des murs 21,7 → 22,3 (photos
24,7) ; 0 collision sauf la rangée connue d'app-002. Planche envoyée à NT : `jour7\jour7-pour-nt.jpg`.
VU DANS LE FILM : salle d'eau d'app-002 comme la photo (douche au fond, banc dedans, armoire de toilette) sauf la vasque en bol ;
table basse d'app-005 unique (mais ronde sur pied, la vraie est ovale et basse) ; maison : table de verre, muret, commode laquée
mais ROSE ORANGÉ (1,7 fois trop claire : vernis presque miroir qui renvoie le ciel des baies — le simulateur de la pellicule montre
que la teinte n'est pas déplacée) ; miroir galet d'app-001 ovale à cadre blanc mais couché et trop grand ; lit de la chambre 1
d'app-002 toujours étroit.
CORRIGÉ CE MATIN (pas encore dans le film) : « lit double » = au moins 1,40 m (ba7ae33) ; laque satinée 0,3 au lieu de 0,12
(9085d69) ; choix des meubles : quand la COULEUR ne laisse qu'un ou deux modèles, ce sont les bons (5043a4e : fauteuil jaune
d'app-001 enfin jaune ; meuble télé blanc de la chambre d'app-002) ; le journal dit quand aucun modèle n'est choisi (42e6a0c).
**Prochaine action** : vues prises du mauvais endroit (photo 02 d'app-006 : calage « sûr » à tort ; photo 08 d'app-002 : appareil
contre le réfrigérateur) ; vasque intégrée au meuble (lavabo « plan vasque », « meuble vasque » : la vasque en bol ne convient
pas) ; miroir vu de biais (taille) ; chaises médaillon et en fil blanc ; faïence à motif d'app-001 ; puis tournage `jour8`.

**PAUSE (10 h 50 → 11 h 50, 2/12, demande de NT : « une pause d'une heure pour laisser au PC le temps de refroidir »)** : rien de
lourd. Fait juste avant : lavabos « plan vasque » (2d218e4). Au réveil : vues prises du mauvais endroit, puis tournage `jour8`.

**État à 11 h 55 (2/12)** : pause finie (carte 55 °C) ; tournage `jour8` (j8, 5 logements, copie 96b130f) LANCÉ (l'ancienne alerte
de mémoire de jour7 bloquait le lancement : fichier renommé `tournage.log.ALERTE.vu.txt`). Vues prises du mauvais endroit (photo 02
d'app-006, photo 08 d'app-002) : LIMITE CONNUE du calage (« sûr » à tort), non retouchée à l'aveugle ; dans le vrai parcours, l'écran
de vérification pose la question « d'où est prise cette photo ? » (désactivé cette semaine : `--sans-verification`).
**Prochaine action** : planches jour8 contre jour7 ; puis fabrication (carte libre) d'autres meubles bien vus ; faïence à motif.

**État à 17 h 05 (2/12)** : tournage `jour8` FINI à 16 h 56 (5 h, code 0 ; creux de mémoire jusqu'à 0,46 Go, sans plantage) ;
planches `jour8\planches\` ; juge de la lumière stable (murs 79,4, sol 58,7, écart de couleur du sol 16,8) ; planche envoyée
`jour8\jour8-pour-nt.jpg`. Vu : lit double, lavabo plan vasque, fauteuil jaune = JUSTES. Commode de la maison toujours corail
([225, 95, 68], identique au point près malgré la laque satinée) : la cause n'est pas le vernis ; probablement la pièce trop chaude
(parquet jaune-orangé clair, lumière renvoyée) → chantier « couleur des sols » (l'étape 4 de la lumière, jamais faite).
**Prochaine action** : couleur des sols, mesurée photo contre film sur TOUS les logements (le parquet de la maison et d'app-001
trop jaunes et clairs) ; puis tête de lit (panneau lisse), banc en bois ; fabrication (carte libre) ; tournage du soir `jour9`.

**État à 17 h 30 (2/12)** : CALIBRAGE DES SOLS d'après le film (e2c9daf) : `moteur/calibrage_sols.py`, `outils/atelya/calibrer_sols.py`,
branché dans la chaîne après l'étape « sols » (`calibrage-sols.json` dans le dossier de la lecture des photos ; ATELYA_CALIBRAGE_SOLS=0
= sans) ; calibrage écrit d'après `jour8\juge-lumiere\lumiere.json` pour les 5 logements. AU PROCHAIN JUGE : `--cumuler` (le film aura
été fait avec ce calibrage). Tournage `jour9` NON LANCÉ : Firefox 8,5 Go, 7,5 Go libres pour 11 (le lanceur a fermé Steam et la
conversation Claude du 29/11 18:52, sans suffire). Alertes de mémoire des jours 7 et 8 renommées `*.ALERTE.vu.txt`.
**Prochaine action** : dès 11 Go libres : `lancer_tournage.ps1 jour9 j9 app-001 app-002 app-004 app-005 app-006` (avec
ATELYA_MEUBLES_FABRIQUES), puis juge de la lumière (écart de couleur du sol par logement : 15,7 / 15,8 / 18,5 / 16,5 / 18,6 au
jour8), planches, et calibrage cumulé.

**État à 18 h 25 (2/12)** : le Firefox de 8 Go n'était PAS celui de NT : ouvert à 4 h 40 par MON lancement de ComfyUI (il ouvre
sa page tout seul ; arrêté sans la page). Fermé ; ComfyUI à lancer avec `--disable-auto-launch` (écrit dans `fabriquer_meubles.py`).
Tournage `jour9` LANCÉ à 17 h 35 (copie 232548a, 5 logements, ATELYA_MEUBLES_FABRIQUES=..\atelya\b2\semaine\trellis) ; app-001 :
calibrage des sols bien appliqué (6 sols), import fini, vues en cours. Veille : `veille_tournage.sh <journal> 30 <dossiers>`
(ARGUMENTS OBLIGATOIRES : minutes et dossiers).
**Prochaine action** : pendant le tournage (rien de lourd, rien dans Blender) : tête de lit en panneau lisse (app-002), banc en
bois ; à la fin : juge de la lumière, planches jour9 contre jour8, calibrage cumulé (`calibrer_sols.py … --cumuler`).

**19 h 30 (2/12)** : FAIT pendant le tournage : têtes de lit capitonnées écartées quand la lecture ne le dit pas (3ff8cc9) ;
ESSAI demandé par NT « la forme du catalogue, la couleur de la photo » : `moteur/habiller_meubles.py` (f209842), ÉTEINT par défaut,
`ATELYA_HABILLER_MEUBLES=1` dans `moteur.construire` ; contrôle sans Blender `pc/semaine/essai_habiller.py` (images des modèles
avant | après | couleur visée, `..\atelya\b2\semaine\habiller-essai1\`) : 49 meubles repeints sur 5 logements, bois et tissus
propres ; RISQUE : la couleur « vue sur la photo » n'est pas corrigée par le blanc des murs (bois vu gris-rose). CGTrader étudié
(rapport rendu à NT : licence « incorporé » OK pour film et visite chiffrée, abonnement inutilisable, pas de robot, achat à l'unité).
**Prochaine action** : à la fin de jour9 : planches Blender avec et sans `ATELYA_HABILLER_MEUBLES=1` sur les 5 logements (places
inchangées : seule la couleur bouge), puis un film (aspect) ; si mieux sans recul → par défaut. Puis couche 2 (matière).

**État à 21 h 15 (2/12)** : `jour9` FINI à 20 h 49 (code 0). Juge (`jour9\juge-lumiere\`) : écart de couleur du sol 16,8 → 15,1
(par logement 13,8 / 15,1 / 16,9 / 13,9 / 16,6 ; mieux partout), murs 79,3. Calibrage CUMULÉ écrit (plusieurs pièces à la borne
×1,8 : séjour d'app-004, salle d'eau). Planches `jour9\planches\` (contre jour8). EN COURS : `pc/semaine/planches_habiller.sh jour9
..\atelya\b2\semaine\habiller-planches` (journal `..\atelya\b2\semaine\habiller-planches.log`) ; `planches_avant_apres.py` sait
maintenant `--env-apres CLE=VALEUR` et lit `<essai>\<logement>\logement-meuble.json`.
**Prochaine action** : regarder les planches repeintes (5 logements) ; si mieux → tournage `jour10` avec ATELYA_HABILLER_MEUBLES=1
(+ têtes de lit, calibrage cumulé) et juger dans le film.

**État à 22 h 30 (2/12)** : planches repeintes faites (`..\atelya\b2\semaine\habiller-planches\`) ; règle « couleur sûre »
(dite ou chroma ≥ 35) ajoutée après un bureau grisâtre ; 8 / 2 / 1 / 0 / 11 meubles repeints, aucun recul vu, gain modeste.
Tournage `jour10` LANCÉ à 22 h 25 (copie 1bda8f3, ATELYA_HABILLER_MEUBLES=1 + ATELYA_MEUBLES_FABRIQUES).
**Prochaine action** : à la fin de jour10 : juge de la lumière (aucun recul attendu ; écart du sol après calibrage cumulé),
planches jour10 contre jour9 (têtes de lit d'app-002 et d'app-001, banc d'app-002, fauteuil de la maison, meubles repeints) ;
si le repeint tient dans le film → ATELYA_HABILLER_MEUBLES par défaut (code). Puis : FORME / STYLE des meubles (le vrai écart),
voir la discussion avec NT (CGTrader en achat ciblé, fabrication d'après la photo).

**État à 7 h 40 (3/12)** : jour10 jugé (journal 7 h 35) : repeint sans recul → PAR DÉFAUT ; sols : pas de 3e correction
cumulée (app-004 et la maison reculent) ; nouveau champ `couleur_dite` du meuble (écrit par `meubles_ressemblants.py`, repeint
par `habiller_meubles`). Série de tests lancée.
**Prochaine action** : tests verts → commit, push ; puis `ATELYA_MEUBLES_FABRIQUES=..\atelya\b2\semaine\trellis bash
pc/semaine/chaine_des_logements.sh jour11 maquette app-001 app-002 app-004 app-005 app-006` ; compter les meubles repeints
(chaises et banc d'app-002 attendus) ; planches Blender jour10 | jour11 ; puis enrichir la lecture (pieds, dossier, matière, style)
des gros meubles et un film jour11.

**Outils de la semaine** : `pc/semaine/sante.ps1`, `chaine_des_logements.sh <essai> <meubles|maquette|import|film> [logements]`,
`tournage.sh` (chaîne jusqu'à l'import + une image du film par photo), `lancer_tournage.ps1` (depuis la copie figée),
`outils/lecture_photos/lectures_a_faire.py`, `outils/lecture_claude/agrandir_plan.py`. Sorties : `..\atelya\b2\semaine\`.

**app-006** (planche `..\atelya\b2\semaine\depots\app-006-mosaique.jpg`) : MAISON sur quatre niveaux dessinés côte à côte
sur une image de 1 206 × 616 px (IMG_2660), 19 photos dont 4 de jardin. Vers le milieu de la semaine : chemin « un niveau =
un logement » (lire le rez-de-chaussée ; `niveau_lu` / `autres_niveaux`), pour que la chaîne sache faire un niveau d'une
maison et le DIRE : un des trois logements d'examen peut en être une.

## Point 1, le détail

Constat de départ (30/11) : photos jamais lues : app-001 photo 09 (montage de gros plans, non placée) ; app-002 photos 06, 11,
12, 13. Lecture des fenêtres (vitrages) : faite sur 6, 9 et 9 photos. Les lectures sont écrites par
`verites/<logement>/lecture_des_photos.py` et `lecture_des_vitrages.py`, après `outils/lecture_photos/preparer_photos.py`
(rectangles numérotés) et `preparer_vitrages.py` ; rangées dans `..\atelya\lectures-photos\<logement>\`.

À faire :
1. [x] photos manquantes d'app-002 (06, 11, 12, 13) lues (`verites/app-002/lecture_des_photos.py`) ; app-001 photo 09 : non
   placée (montage de gros plans), une lecture n'y servirait à rien : laissée ;
2. [x] étape « lectures » de la chaîne (`outils/lecture_photos/lectures_a_faire.py`, code 4 = des lectures attendent,
   `--depuis lectures` pour reprendre, `--sans-attendre-les-lectures`) ; les dix fenêtres qu'elle a signalées sont lues
   (`verites/app-00x/lecture_des_vitrages.py`) ;
3. [x] lecture des photos PAR DÉFAUT hors des bancs (`--sans-lecture-photos` = l'ancien) ; reste à MESURER le non-recul ;
4. [ ] refaire les trois logements par la chaîne, juger (Blender pour les places ; film pour la salle d'eau d'app-002).

Appris : pour lire une fenêtre, les notes sont dans `verites/<logement>/lecture_des_vitrages.py` ; traverse = [y gauche
haut, y gauche bas, y droite haut, y droite bas] ; une lecture minimale valable : `{"baie": "O4", "vue": "non"}` ou
`{"baie": "O10", "vue": "voilee"}` ; ne PAS redonner `sol` / `plafond` d'une baie déjà mesurée (risque de « doute »).
Heredocs avec des barres obliques inverses : fragiles → modifier les fichiers avec l'outil Edit, ou un script dans $TEMP.

## Point 2 (les murs), l'idée de construction notée le 30/11 (pas commencé)

- Aujourd'hui : toute brique « mur » a la matière `mur_blanc` (`habillage.materiau_de`) ; un mur est une boîte commune à deux
  pièces. Plinthes (`Plinthes.choix` bois / carrelage / aucune) et corniches (`Corniche.choix` aucune / simple / moulure,
  `habillage.corniches`, profils `PROFILS_CORNICHE`) sont décidées PAR PIÈCE, mais jamais lues sur les photos par la lecture.
- Piste la plus générale : une PEAU de 2-3 mm posée sur la face d'un mur côté pièce (dérivée des briques « mur » qui longent
  le contour de la pièce, mêmes hauteurs, donc déjà découpée autour des portes et fenêtres), avec sa matière : peinture de
  couleur, carrelage mural (salle d'eau, du sol au plafond ou à mi-hauteur), crédence (bande 0,9-1,5 m derrière un plan de
  travail), boiserie de soubassement. Nouveau champ par pièce (revêtements de murs : côté du contour ou mur, bas, haut,
  matière, couleur, statut, source). Blender, paquet et Unreal suivent sans rien changer (ce sont des briques).
- DEUX CLÉS : la lecture dit QUEL mur a quoi (repère « vers n », comme les rangées de cuisine) ; Atelya MESURE la couleur sur
  la photo (face du mur projetée par l'appareil, hors des rectangles d'objets, rapportée au blanc du plafond comme
  `moteur/teinte_photo.py`) ; rien n'est posé si les deux ne s'accordent pas (une ombre ne doit pas peindre un mur en gris).
- Corniche / rosace / plinthes : la lecture dit la sorte par photo (aucune / simple / moulure ; rosace ; plinthe haute, blanche
  ou bois) → champs existants `corniche`, `plinthes` de la pièce, statut « estime ». Vu le 30/11 : app-002 séjour = corniche
  ornée + rosace au plafonnier ; salle d'eau d'app-002 = grands carreaux beiges du sol au plafond.

## Fait

- 30/11 matin : garde-fous (sante.ps1, température au gardien, réveil CronCreate 5b791366 à :17, journal, carnet), branche.
- DISQUE (30/11, 11 h 25) : D est passé de 108 à 83 Go en une matinée ; 17 Go = les maquettes temporaires des planches Blender
  (`..\atelya\b2\semaine\point2\blender-*`, deux maquettes par logement). DÉSORMAIS : donner TOUJOURS la même sortie à
  `planches_avant_apres.py` (`..\atelya\b2\semaine	mp-blender`, chaque passage remplace le précédent) et recopier la
  planche .jpg ailleurs ; ne pas lancer `du` sur D pendant un tournage (disque dur lent). Sous 30 Go : ménage de l'accord 5
  (d'abord `point1`, `point2\blender-*`, puis `D:\Atelya-Unreal\Logements-ranges`).
- Série complète des tests à 11 h 28 le 30/11 : 1 306 réussis + 1 attendu (avant les tests des corniches et des meubles
  ressemblants : + 3).
- Leçon : lire l'HEURE du PC (`date +%H:%M`) avant de l'écrire dans le journal : je l'avais estimée, avec deux heures d'erreur.
- Leçon : arrêter un tournage détaché = arrêter les processus dont la ligne de commande contient le nom de l'essai (PowerShell,
  `Get-CimInstance Win32_Process | Where CommandLine -like '*semaine*<essai>*'`), pas le seul gardien ; un paramètre vide ou un
  tiret seul se perd en passant par PowerShell (mot « aucun » pour le suffixe du tournage).
- Leçon : toujours `bash -n <script>.sh` avant de lancer un nouveau script (une apostrophe dans `${1:?…}` a fait perdre 10 min).

## Promis à NT

- 3/12 matin : NT veut qu'on lui dise QUAND on se penche sur CGTrader. Réponse donnée : la liste d'achat ciblée (meubles qui
  restent « pas les mêmes » après lecture enrichie + repeint + dessin + fabrication), avec prix estimé, dès le film jour11
  jugé ; puis discussion ensemble (achat, compte = son accord écrit ; points de licence à faire relire).
- 3/12, 7 h 50 : NT prendra LUI-MÊME un abonnement CGTrader pour un ESSAI (payé une fois) : comparer « notre technique »,
  « CGTrader » et la COMBINAISON des deux. Dit à NT : abonnement = 25 modèles/mois, formule « Essentials » avec engagement d'un an
  (choisir une formule sans engagement si elle existe), licence « Royalty Free, No AI » à lire EN ENTIER avant usage, modèles
  valables pour les projets finis pendant l'abonnement (un essai : OK ; pas une bibliothèque pour les clients), téléchargement
  À LA MAIN par NT (robots interdits). Proposé : le MÊME logement en trois versions (app-002 et la maison), ≤ 25 modèles ;
  Claude prépare la liste (lien par meuble) après le film jour11.

## Décisions prises seul (à redire à NT)

- 2/12 : règle « couleur sûre » du repeint (après un bureau grisâtre) ; 3/12 : repeint des meubles PAR DÉFAUT (jugé dans le
  film jour10, sans recul) ; pas de 3e correction cumulée de la couleur des sols ; champ `couleur_dite` ajouté au format.

**État à 8 h 30 (3/12)** : commit 7cf977f poussé (repeint par défaut, `couleur_dite`, banc dessiné, consigne de forme, notes
enrichies d'app-001/002/004/005). Chaîne `jour11` jusqu'à la maquette faite (5 logements, 0 plantage) : banc d'app-002 DESSINÉ,
chaises d'app-002 → modèle en cuir déjà de la bonne couleur (écart 9 : pas repeint), app-001 8 / app-002 2 / app-004 2 /
app-005 1 meubles repeints. Planches Blender jour10 | jour11 en cours (`pc/semaine/planches_deux_essais.sh jour10 jour11`,
journal `..\atelya\b2\semaine\jour11-planches.log`, planches `…\jour11\planches-blender\`).
**Prochaine action** : regarder les planches ; si mieux (ou égal sans recul) → tournage `jour11` (film, ATELYA_MEUBLES_FABRIQUES)
depuis une copie figée ; puis préparer la liste CGTrader (≤ 25 modèles, app-002 et la maison) promise à NT.
- 3/12, 8 h 40 : NT : « 25 meubles c'est bien trop peu ». Compté (jour11) : modèles DIFFÉRENTS du catalogue par logement
  (six chaises identiques = un modèle) : app-001 30, app-002 18, app-004 15, app-005 9, la maison 12 ; 84 en tout. Proposé :
  un mois = app-002 entier (18) ; deux à quatre mois pour tout ; les modèles GRATUITS du site sont sans limite pour un abonné
  (§19A.2, licence de chacun à lire) ; pour les clients : achat à l'unité ou accord négocié, jamais l'abonnement.
- 3/12, 8 h 40 : liste de courses d'app-002 envoyée à NT (`pc/semaine/liste_cgtrader.py` → `..\atelya\b2\semaine\cgtrader\
  liste-app-002.jpg|.json|.md`) : 24 modèles, mots à chercher, critères (Royalty Free, FBX/GLB/OBJ avec textures, badge
  Essentials/Premium). NT range les fichiers dans `..\atelya\b2\semaine\cgtrader\app-002\<n°>-<nom>\`. À FAIRE côté Atelya quand
  ils arrivent : déballer, convertir en .glb (Blender), poser chaque modèle à la place et à la taille du meuble (même mécanisme
  que les meubles fabriqués, ATELYA_MEUBLES_FABRIQUES), planches Blender, puis film en trois versions.

**État à 10 h 40 (3/12)** : planches jour10 | jour11 regardées : places identiques, RECUL des chaises (app-004 bois blanc →
tissu gris, app-005 contreplaqué → tissu) → règle `MARQUANTS_PAR_SORTE` (chaise sans mot de garniture : pas de modèle
« upholstered / felt / leather / cushion / canvas / velvet… »). jour12 refait avec ATELYA_MEUBLES_FABRIQUES (comme jour11) :
changent seulement app-004 (chaise), app-005 (chaises), app-001 (banc). Planches jour11 | jour12 en cours (app-004 005 001).
CGTrader : NT ne veut rien choisir (mémoire `nt-ne-choisit-rien`) ; recherche des gratuits faite (15 liens moyens, 9 rien,
`..\atelya\b2\semaine\cgtrader\gratuits-app-002.md`) ; NT veut que Claude REGARDE chaque meuble : il faut relier Claude in
Chrome (`/chrome` puis `@browser`, côté NT) ; après téléchargement, planche Blender photo | CGTrader | nôtre pour chaque modèle.
**Prochaine action** : regarder les planches jour11 | jour12 ; si mieux sans recul → tournage jour12 (copie figée,
ATELYA_MEUBLES_FABRIQUES) puis juge de la lumière et planches photo | film ; sinon corriger la règle. Si Chrome est relié :
chercher les 24 meubles d'app-002 parmi les modèles INCLUS dans l'abonnement, en regardant les images.

**État à 11 h 25 (3/12)** : CGTrader : 25 meubles d'app-002 REGARDÉS dans Chrome → 17 modèles inclus dans l'abonnement
(`..\atelya\b2\semaine\cgtrader\a-telecharger-app-002.md`, envoyé à NT), aucun gratuit ressemblant, 8 sans mieux que le nôtre.
NT (11 h 10) : « je viens de faire ce que tu m'avais dit, je n'ai pas encore pris l'abonnement » ; RIEN trouvé sur le PC (ni
`cgtrader\app-002`, ni Téléchargements) → question posée : téléchargé ailleurs, ou bloqué faute d'abonnement ? (en attente,
NON bloquante). Chaises d'app-004 : cause trouvée = « scandinave » traduit par « mid-century » (aucun titre ne dit scandinavian ;
les Rivet Mid-Century sont tapissées sans le dire) → 7 candidats tous tapissés, Florence choisie ; retiré (test ajouté) ; chaîne
`jour13` (meubles, app-004 et app-001, les deux seuls logements où la lecture dit « scandinave ») en cours, journal
`..\atelya\b2\semaine\jour13.log`.
**Prochaine action** : comparer `jour13\<L>\journaux\ressemblants.txt` à jour12 (app-004 doit retrouver une chaise blanche en
bois ; app-001 : chaises grises « tissu, coque » ne doivent pas reculer) ; planches Blender jour12 | jour13 ; si mieux → tournage
jour13 des cinq logements (copie figée, ATELYA_MEUBLES_FABRIQUES). Si NT a des fichiers CGTrader : déballer, convertir, poser.

**État à 12 h 30 (3/12)** : jour13b (mots dits comptés ensemble, « pieds bois ») gardé et enregistré (3b1be54) : seules les
chaises changent (app-004 Wishbone blanc et bois, net gain ; app-001 gris à pieds bois, couleur mieux / forme moins ; app-005
cadre en boucle, forme mieux / métal au lieu de bois). CGTrader app-002 : recherche combinée (image + mots, 125 résultats
regardés par recherche) faite ; planches photo | modèle envoyées à NT (`..\atelya\b2\semaine\cgtrader\comparaison-app-002\`) ;
conseil donné : ne télécharger que 11 modèles vraiment proches (19, 18, 24, 07, 02, 22=16, 17, 05, 13, 16, 10), garder les
nôtres pour 01, 23, 14, 04, 21, 08, 20. Toujours aucun fichier CGTrader sur le PC.
**Prochaine action** : planches Blender jour12 | jour13b (app-004, app-001, app-005 ; `jour13b-planches.log`) ; si pas de recul
de place → tournage jour13b des cinq logements depuis la copie figée, AVEC `ATELYA_MEUBLES_FABRIQUES=..\atelya\b2\semaine\trellis`
(dernier film = jour10 : meubles fabriqués, choix des modèles et chaises jamais vus dans le film) ; puis juge de la lumière et
planches photo | film jour10 | jour13b. Si NT envoie des fichiers CGTrader : déballer, convertir, poser.

## État à 13 h 41 (3/12)
- CGTrader MIS DE CÔTÉ (NT). En cours : la PHOTO RECOLLÉE sur les meubles (essai, `ATELYA_PHOTO_RECOLLEE=1`), contour SAM 2.
  Vu dans Blender sur app-002 : commode (marqueterie), colonne de cuisine (chêne), chaises (cuir) nettement mieux ; bibliothèque :
  taches floues de l'ours retiré.
- Tournage jour14 lancé à 13 h 40 (`lancer_tournage.ps1 jour14 aucun`, avec ATELYA_MEUBLES_FABRIQUES et ATELYA_PHOTO_RECOLLEE=1),
  journal `..\atelya\b2\semaine\jour14\tournage.log`. Il remplace le tournage jour13b prévu (chaises comprises).
- Prochaine action : surveiller le tournage (vérifier l'étape « recollees » dans `jour14\<L>\journaux\recollees.txt`), puis juge
  de la lumière et planches photo | film jour10 | jour14 ; garder par défaut si pas de recul. PENDANT le tournage : rien dans
  Blender ; écrire (sans tester) la GAMME D'ÉLÉMENTS DE CUISINE (demande NT : cuisines et salles de bain « horribles »),
  puis salles de bain.
- Défaut à corriger à part : `couleur_dite` non transmise à Blender (`habillage.meubles_du_plan`).

## État à 13 h 55 (3/12)
- jour14 tourne (app-001 : étape « recollees » passée, paquet fait). Rien dans Blender tant qu'il tourne.
- Écrit pendant ce temps (rien de testé dans Blender) : CUISINE NEUVE `moteur/blender/cuisine.py` derrière
  `ATELYA_CUISINE_NEUVE=1` + style lu (`moteur/style_cuisine.py`, champ `cuisine` de la lecture, lu sur 8 photos des 5 logements
  dans `verites/<L>/lecture_des_photos.py`) ; `couleur_dite` transmise (PAR DÉFAUT, change le repeint) ; motif du carrelage
  cherché dans les petites pièces trop peu vues (PAR DÉFAUT, `ATELYA_MOTIF_PEU_VU=0` = avant ; PAS ENCORE ESSAYÉ sur les
  vrais logements : l'étape « sols » utilise la carte graphique).
- APRÈS jour14 : (1) juge + planches jour10 | jour14 (photo recollée) ; (2) `ecrire_lecture.py app-001 app-002 app-004 app-005
  app-006` (le style des cuisines entre dans lecture.json) ; (3) essai rapide de l'étape « sols » d'app-001 (salle d'eau 1 :
  motif trouvé ?) ; (4) planche Blender de la cuisine neuve ; (5) tournage jour15 avec ATELYA_CUISINE_NEUVE=1 (+ photo
  recollée si gardée).
- Salles de bain, défauts vus (photo | film jour10) : sols de petits carreaux / hexagones en grands carreaux beiges, carrelage
  mural à motif rendu uni, lavabo arrondi rendu carré, tablier de baignoire. Le banc à lattes est déjà corrigé (dessin du 3/12).

## État à 17 h 01 (3/12)
- Tournage jour14 FINI à 16 h 54 (app-001, 002, 004, 005 ; sans plantage). Juge de la lumière jour10 → jour14, mêmes 4 logements :
  identique (sol L 58,97 → 58,48, murs inchangés) : la photo recollée n'abîme pas la lumière.
- Photo recollée tranchée : meubles RIGIDES seulement (`recoller_photo.RIGIDES`) ; filigrane de l'agence effacé avant
  (`moteur/filigrane.py`). Toujours derrière ATELYA_PHOTO_RECOLLEE=1.
- Lectures récrites (`ecrire_lecture.py`, 5 logements) : le style des cuisines est dans lecture.json.
- Essai jour15pre (`pc/semaine/preparer_cuisine_neuve.py jour14 jour15pre`) : logements de jour14 + style de cuisine + images
  des meubles refaites ; planches Blender des cuisines en cours (`pc/semaine/planches_cuisine_neuve.sh`, journal
  `..\atelya\b2\semaine\jour15pre-planches.log`, planches `jour15pre\planches-blender\`).
- **Prochaine action** : regarder ces planches (four encastré, façades, plinthe, poignées) ; corriger ce qui est faux ; puis
  essai rapide de l'étape « sols » d'app-001 (motif dans la salle d'eau) ; puis tournage jour15 (cuisine neuve + photo
  recollée) des cinq logements par `lancer_tournage.ps1`.

## État à 17 h 25 (3/12)
- Tournage jour15 lancé à 17 h 25 (cinq logements ; ATELYA_CUISINE_NEUVE=1, ATELYA_PHOTO_RECOLLEE=1 meubles rigides,
  ATELYA_MEUBLES_FABRIQUES ; filigrane effacé par défaut). Journal ..\atelya\b2\semaine\jour15\tournage.log. Fin attendue ~21 h.
- **Prochaine action** : surveiller (toutes les 30 min) ; à la fin : planches photo | jour14 | jour15 des cuisines (app-001 05/06,
  app-002 08/09, app-004 05/06, app-005 06, app-006 04) et des meubles rigides recollés, juge de la lumière, puis décider ce qui
  passe PAR DÉFAUT (cuisine neuve, photo recollée rigide). Ensuite : salles d'eau (sol à petits carreaux : MOTIF_PEU_VU à
  vérifier dans le journal « sols » de jour15 ; faïence à motif ; meuble vasque).
- Rien dans Blender pendant le tournage.

## État à 17 h 44 (3/12) — REMPLACE les « prochaines actions » précédentes
- NT : LA MAQUETTE BLENDER D'ABORD, AUCUN FILM tant qu'il ne la juge pas finie (écrit en tête de CLAUDE.md, § 00). Tournage
  jour15 arrêté. En cours : `maquettes_du_jour.sh jour14 jour15` (chaîne jusqu'aux meubles + planches Blender, journal
  ..\atelya\b2\semaine\jour15-maquettes.log), puis app-006 contre jour10.
- **Prochaine action** : regarder les planches `jour15\planches-blender` (places et textures, photo par photo : ce qui est faux
  d'abord) ; puis PORTER LA VUE PAR LES FENÊTRES DANS LA MAQUETTE BLENDER (toiles de `vue_dehors` posées derrière les fenêtres
  comme dans Unreal), pour qu'elle se juge sur les planches ; puis salles d'eau (sol à petits carreaux, faïence, meuble vasque).
- Précision NT : la vue par les fenêtres n'est pas une priorité à part ; elle doit faire partie du logement fait par la chaîne
  (étape de la maquette Blender), comme le reste. À brancher dans la chaîne quand on y touche, pas en urgence.

## État à 20 h 58 (3/12) — ARRÊT DEMANDÉ PAR NT (il veut discuter) : ne rien lancer avant sa réponse
- Fait ce soir : portes ouvertes dans les vues Blender, sol lu rangé dans la pièce montrée, matière partagée des façades de
  cuisine, VUE PAR LES FENÊTRES DANS LA MAQUETTE BLENDER (étape de moteur.construire). jour16 fait, planches regardées.
