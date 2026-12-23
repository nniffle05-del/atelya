# Carnet de reprise (écrit par Claude, pour Claude) — COURT : l'état, la prochaine action

À LIRE À CHAQUE RÉVEIL. Le REMPLACER à chaque changement d'état (ne pas l'allonger). L'ancien carnet de la semaine :
`docs/projet/historique/reprise-semaine-2026-11-30--12-03.md`.

## Les règles

Elles sont dans CLAUDE.md (réécrit le 22/12/2026) : § 2 travailler avec NT, § 3 ce que seul NT décide, § 5 juger la qualité,
§ 6 travailler sur le PC. Ce carnet ne les recopie plus. Les blocs « État » ci-dessous, sauf le premier, sont de l'histoire :
plusieurs règles qu'ils citent (« aucun tournage », branche `semaine-autonome`) ne valent plus.

## État au 23/12/2026, 2 h (FAIT FOI ; l'état court : CLAUDE.md § 4)

- **Branche `atelier-blendkit`**, dossier `atelya-code-modifier`. Tests, suite complète le 22/12 au soir : 1 653 réussis, 0 échec (à refaire après la caméra du 23/12). Rien dans `main`.
- **Films 1, 2 et 3 d'app-004 tournés le 22/12** ; le 3 est montré à NT (65/100, page de visionnage privée), son avis est attendu.
- **La caméra du prochain film est prête** (chantier 110) : rythme demandé par NT, trois erreurs corrigées, mesurée sur les 6 logements.
- **Prochaine action : la discussion LUMIÈRE (chantier 111), dans une NOUVELLE conversation, quand NT dit « vas-y ».** Premier essai prêt : la lampe
  de jour 6 fois trop forte dans Unreal. Ensuite : papier peint à motif (112). Aucun film ni aucune lumière avant.

## État au 22/12/2026, 3 h (ancien)

- **Branche `atelier-blendkit`**, dossier `atelya-code-modifier`. Suite complète le 21/12 : 1 628 réussis, 0 échec. Rien dans `main`.
- **app-004 est meublé par NT dans l'atelier** (`..\atelya\atelier\app-004`, retouches du 21/12 avec son accord, sauvegarde
  `sauvegarde-2026-12-21-avant-retouches`). Le passage vers Unreal : `outils/atelier/vers_unreal.py <atelier> <sortie>`.
- **Décision de NT du 22/12 (carte) : « Film d'essai rapide, puis on corrige »**. Fait dans la nuit :
  - la caméra connaît les meubles de l'atelier : `remettre_les_meubles.py` mesure la boîte de chaque meuble posé,
    `vers_unreal.py` l'écrit dans `atelier.boites` du logement, `realisateur.meubles_du_logement` la donne au planificateur, au
    regard et au contrôleur ; trajets identiques sur les cinq logements sans cette rubrique ;
  - copie fraîche : `..\atelya\essai-blendkit\atelier-test\app-004-film-2026-12-22` → `..\atelya\b2\unreal\app004film1` →
    Unreal `app004film1` ; essai en 960×540 (`balade_unreal.py --format`), puis Full HD ;
  - film : `..\atelya\b2\unreal\app004film1\film-app-004-jour-voile.mp4` (40 s, 17 min de calcul ; images et bilans dans
    `D:\Atelya-Unreal\Paquets\rendus\app004film1\vol-jour_voile-full-hd`). Contrôleur 73/100, note honnête 45/100.
- **Prochaine action : l'avis de NT sur le film**, puis corriger le trajet (murs et portes trop près, séjour trop court, mur
  blanc plein cadre que le contrôleur ne voit pas), puis reflets, cuve d'évier, porte de douche. Ensuite la visite libre. Ne
  rien lancer avant son avis.
- Disque D: : environ 15 Go libres après le film.

## État au 18/12/2026, 18 h 30 (ancien)

- NT dirige depuis Claude Desktop (`docs/projet/REPRISE-CLAUDE-DESKTOP.md`) : proposer des angles d'attaque, attendre sa décision.
- **Décision de NT du 18/12 au soir : LA BASE EST FINIE (« oui ») ; les 3 défauts visibles (douche app-005, porte app-002, marche app-006) se corrigent avant le film, une journée au plus. Ensuite, l'ATELIER DES MEUBLES (NT posera les meubles lui-même
  dans Blender, avec un outil à lui coder). L'atelier se DISCUTE avec NT avant de commencer : ne rien lancer.**
- **Règle de NT pour la base (CLAUDE.md § 000 point 4)** : dimensions, bonne sorte de matière, ouvertures à leur place ; la
  teinte, le motif et la clarté ne comptent pas. **La base est FINIE POUR L'ATELIER.**
- **L'ATELIER DES MEUBLES : panneau dans Blender, par étapes (choix de NT, 18/12 18 h 31), EN COURS, branche
  `atelier-des-meubles`.** Première version simple sur un logement, essayée par NT, puis améliorée.
- Chantier 105 : douche d'app-005, porte d'app-002, marche d'app-006 AVANT LE FILM, une journée au plus.
- **JUGE 0.8.8, note à battre et essai SOURCE : n93 = 77,2** (= n92 + sol de l'entrée d'app-004 gardé par exception, « oui » de NT ;
  teinte du parquet à revoir). n92 = la chaîne d'aujourd'hui = 77,2. Ancienne ligne : **n92 = 77,2** (la chaîne d'aujourd'hui, cinq logements refaits depuis les baies avec les
  appareils vérifiés ; source des prochains essais). n90 renotée (n90s) = 77,4 ; l'écart est la douche d'app-005 photo 08.
- Séance 2026-12-16b ramenée (app-004 photo 06 reprise ; app-006 photo 02 validée telle quelle).
- Chantier 102 (sol de l'entrée d'app-004) : GARDÉ (« oui » de NT, 18/12), fusionné ; n93 = 77,2, sol −0,4 ; issu de `fenetres` (1da8a3c ; `fenetres`
  contient aussi la fusion du juge 0.8.8).
- Chantier 104 : bouton « vraiment pas sûr » à l'écran des photos (demande de NT).
- Disque : n93 retirable ; garder n90, n90r, n90s, n91, n92.

## État au 16/12/2026, 18 h 35 (ancien)

- **NT reprend dans Claude Desktop pour DISCUTER et décider ensemble : lire d'abord `docs/projet/REPRISE-CLAUDE-DESKTOP.md`.**
- **JUGE 0.8.7, note à battre : n90r = 77,4** (maquette n90 vue depuis les appareils repris par NT). n91 = la chaîne
  refaite depuis eux = 77,2 (app-005 photo 08 −9, murs) : non gardé ; ATTENTION, la chaîne construit désormais comme n91
  (appareils vérifiés changés) : en tenir compte au prochain essai.
- **NT a demandé de s'arrêter pour discuter** : ne rien lancer avant.
- Écrit mais pas fusionné ni mesuré : sol de l'entrée d'app-004 (chantier 102, 1da8a3c sur `fenetres`).
- Séance prête pour NT (app-006 photo 02, app-004 photo 06) : `..\atelya\reprise-appareils\2026-12-16b\`.

## État au 16/12/2026, 2 h (ancien)

- L'état complet : CLAUDE.md § 5 ; le travail : `docs/projet/CHANTIERS.md` ; le détail : fin de `docs/projet/semaine/journal.md`.
- **Note à battre et essai SOURCE : n90 = 77,2 (JUGE 0.8.6)** = n87 + le blanc des vues (teinte prise au logement, clarté à
  la vue : `couleur_des_murs.rapports_des_blancs`), gardé PAR EXCEPTION (+0,1, aucun recul ; carreaux de la cuisine d'app-002
  de nouveau crème). n87 = 77,1 = la chaîne construite depuis les appareils de NT (chantier 94) + côtés en partie ouverts.
  (n88 = avec un mur regardé depuis la pièce voisine : 77,1, retiré ; n89 = avec les portes à l'angle vu : 77,3, retiré,
  chantier 97 arrêté.)
- **PUIS** : chantier 100 (app-006 photo 02 : pourquoi le séjour surélevé ne se voit pas par le passage comme sur la photo) ;
  chantier 65 (faïence à la bonne étendue : douche d'app-005 photo 08 ; papier peint rose d'app-006).
- Les vues dont l'appareil réglé ne regarde pas comme la photo coûtent le plus (app-002 photos 12 et 13 : appareil sur le
  seuil, le battant ouvert hors de la vue ; app-005 photo 08 ; app-004 photo 06) : seul NT peut les reprendre à l'écran
  (puis renoter la référence) : question pour son point.
- Code : `semaine-autonome` = branche `fenetres` du worktree `..\atelya-code-carrelage` (les essais se lancent de là).
- **Page pour le regard de NT** : `D:\Modélisation immobilière\atelya\b2\semaine\n90\regard\index.html`
  (`pc/semaine/page_de_la_base.py <essai>`).
- **Attend NT** : la base de matières pour les murs (chantier 93) : liste, taille, licence à lui préparer.
- **À dire à NT de moi-même** (CLAUDE.md § 000 point 5) : quand je juge la maquette Blender FINIE ; pas de tournage avant.
- Limites connues : le juge ne voit ni placards ni portes de placard (chantier 86) ; il bouge de ±4 points pour un appareil
  déplacé de quelques centimètres ; sur les photos meublées, le sol de la photo est caché par les meubles (canapé, lit,
  tapis) et compte quand même ; app-001 photo 09 = montage de deux photos (reste « incertaine », sans appareil).
- Ne pas réessayer : la borne HAUTE du réglage des sols seule (n66) ; le traducteur « bouts libres » (chantier 80) ; les
  portes à l'angle vu (n85, n89) ; un mur regardé depuis la pièce voisine tant que la vue du passage est fausse (n88).
- À redire à NT : les mises à jour de Windows ne sont plus suspendues depuis le 12/12.
- Sur le disque (16/12) : retirables n88, n89 ; garder n61, n70, n73, n76, n78, n79, n80, n83, n84, n87, n90.

## État au 06/12/2026 21:30

- **NT a ARRÊTÉ Claude parti seul, puis l'ordre a été décidé AVEC lui** : LA BASE D'ABORD (murs, sols, fenêtres et leurs
  mesures, rideaux, vue par les fenêtres), jugée VIDE (maquette sans meubles à côté de chaque photo) et PAR NT ; les meubles
  et l'atelier ENSUITE seulement ; pas de vérification humaine séparée de la base. **Quand NT dit « discutons », on discute :
  proposer, attendre son « vas-y », puis agir. Un réveil automatique ne vaut jamais « vas-y ».**
- **RÉFÉRENCE : n6 = 64,5/100, juge 0.5.0** (app-001 66,2 ; app-002 66,9 ; app-004 72,8 ; app-005 63,3 ; app-006 53,1).
  Familles de la base sur 100 : ouvertures 55 à 79, sol 44 à 66, murs 61 à 86 (tableau : CHANTIERS.md § 0).
- Le code de semaine-autonome = celui de n6 (la fusion du 9d a été RETIRÉE, jamais mesurée ; elle reste sur la branche
  `chantier-9d`, worktree `../atelya-code-9d`). Un essai n7 à moitié fait traîne dans `../atelya/b2/semaine/n7` : à supprimer.
- **Commande nouvelle** : `note_d_ensemble.py base <essai> [logements]` = la maquette SANS AUCUN MEUBLE vue depuis chaque
  photo (`<essai>/<logement>/base-vide/rendus/`) et une planche photo | base par photo (`<essai>/base/<logement>-<photo>.jpg`).
- **CALCUL EN COURS : l'état des lieux** = `note_d_ensemble.py base n6`, lancé à 21 h 26 par l'outil Bash en fond, journal
  `../atelya/b2/semaine/n6-base.log` (fin vers 22 h 15). Ne pas toucher à `moteur/` ni à l'outil d'ici là.
- Ce qui existe déjà pour la base : plinthes (bois, carrelage, aucune) et corniches (aucune, simple, moulure) lues sur les
  photos et posées pièce par pièce (`moteur/habillage.py`, `moteur/murs_photos.py`) ; faïence et carrelage de mur posés ;
  boiserie, papier peint, brique, pierre, miroir : LUS mais pas encore posés ; sens des lames : `moteur/sens_des_lames.py`.

## Prochaine action (état 8/12, 17 h 16)

**REPRISE demandée par NT le 8/12 à 11 h 48.** Le réveil automatique reste ANNULÉ depuis 1 h 26 : le lui PROPOSER (fait à
11 h 50, sans réponse), ne pas le recréer sans son mot. **Tests (8/12, 17 h 16, série complète) : 1 446 réussis, 0 en échec (le test de l'écran passe par Chrome quand Edge ne rend rien).**

**LA PLACE DES APPAREILS (chantier 11) : partie AUTOMATIQUE ARRÊTÉE le 8/12 à 12 h 25, mesures à l'appui** (journal de
12 h 00 et de 12 h 25 ; CHANTIERS 11). Quatre mesures en mémoire, rien de changé au code : (1) contraintes levées : 2 photos
sur 18 ; (2) recherche partout : fausses places mieux notées que les vraies ; (3) « porte ouverte ou fermée » : 34 → 34,
idée fausse ; (4) tous les départs dans la pièce dite, règles gardées : rien. Vu à l'œil : une douzaine des 18 photos
« refusées » sont à peu près bien placées (ce sont les fenêtres du plan et les volumes absents du plan qui font le mauvais
chiffre) ; 5 ou 6 vraiment mal placées (app-002 09 et 02 ; app-006 02 et 03 ; app-005 09 ; app-004 01).
Scripts et images : `../atelya/b2/semaine/mesures-appareils/` (`voir_places.py` = le squelette de la pièce sur la photo,
`voir_jonctions.py` = les points de mesure, `mesure_*.py`).

**ESSAI n26 FINI (12 h 40) : 64,9 → 64,6, PAS GARDÉ** (mesure seule, rien dans la chaîne). = n25 sauf app-006 refait en entier
avec la photo 02 pointée dans la salle à manger (« endroits » [3.8, 5.0, 50.0], copie des entrées dans
`../atelya/b2/semaine/n26-entrees/`). app-006 53,5 → 52,2 (ouvertures +6,2, accrochés +5,9, sol −12,0, murs −11,7). Le
calage a déplacé le point de 1 m et tourné de 23° (`RAYON_POINTE` 1 m, `SENS_POINTE_DEG` 45°), l'affinage de 1 m encore
(il ne connaît pas l'endroit pointé) : appareil au milieu de la table, mur rose du séjour perdu. Mes estimations à la main
ne s'accordent pas non plus (cap 31°, 57°, 65°). **CHANTIER 11 ARRÊTÉ le 8/12 (règle d'arrêt) : ne pas y revenir sans NT.**

**RÉGLETTES ZOOM / HAUTEUR / INCLINAISON (8/12, 22 h 49)** : `#photo-reglages` (`afficherReglages`, `reglerAppareil`, molette sur
`#scene-photo`), `C.angleDeVue` / `C.zoomPourAngle` ; arêtes retirées (NT ne les comprenait pas) ; ronds des coins seulement
en correction (`enCorrection`). ATTEND : l'essai de NT.

**RÉGLER L'APPAREIL PAR LES COINS (8/12, 21 h 43)** : poignées sur la photo (`calculs-verif.js` `coinsPeints` : coins P ; `calerSurEpingles` : moindres carrés sur place, hauteur, cap, inclinaison, zoom, près de l'appareil de départ) ;
écran `verification.js` (`poigneesDe`, `appuiCoin`, `glisseCoin`, `relacheCoin`, `enleverCoin`, `appareilsDonnes`, état
`photos.appareils` / `photos.epingles`, canevas `#scene-poignees`). Réponse `photos.appareils` → `ranger_les_reponses`
(« appareils » du fichier des pièces) → `caler_photos_seul.fiche_ou_photos` → `photos_verification.imposer_appareils`
(gardé tel quel, `impose: true`). Une place confirmée part aussi avec son appareil (ne bouge plus). Essai des gestes :
`scratchpad/voir_coins.py`. ATTEND : l'essai de NT.

**ÉCRAN « PRO » ET PLAN CORRIGÉ DEPUIS LES PHOTOS (8/12, 21 h 04)** : photo en grand (`index.html` `#scene-photo`), plan en
petite carte (`body.phase-photos`, `plan-en-grand`), toucher la photo (`calculs-verif.js` `pointDeLaPhoto`, bulle
`ouvrirBulle`), barre d'outils `#barre-outils`, actions `#actions-element`, vue d'ensemble `#ensemble`, clavier, visite
guidée (`localStorage` `atelya-visite-vue`), 3D (`maquette3D`, `vueDeLaMaquette`, `dessiner3D`). Le plan corrigé pendant
les photos remplace le plan vérifié (`service_verification.py`, `pieces_touchees`). Essai des gestes : `scratchpad/voir_scene.py`.
ATTEND : le nouvel essai de NT.

**ÉCRAN REFAIT d'après l'essai de NT (8/12, 19 h 53)** : thème sombre (`index.html`), plan en clair sur sombre
(`verification.js` `planSombre`), noms seuls sur le plan ; choix de pièce par boutons quand Atelya hésite (réponse
`photos.pieces`, rangée par `photos_verification.ranger_les_reponses` dans `pieces` + `confirmees`, comptée comme correction
par `service_verification.photos_repondues`) ; pièce PEINTE sur la photo (`calculs-verif.js` `piecePhoto`, faces du plus loin
au plus proche) fondue par une réglette ; appareil + cône sur le plan, glissé / tourné (`appareilALEcran`, `toucheAppareil`) ;
vignettes. Essai des gestes : `scratchpad/gestes_refonte.py`. ATTEND : le nouvel essai de NT.

**ÉCRAN DES PHOTOS (chantiers 11 et 51), FAIT le 8/12 à 17 h 16** : toutes les photos à l'écran (questions, puis
« controle » : rangées seules, moins sûres d'abord : `photos_verification.questions_pour_l_ecran(controles=…)`,
`doute_sur_la_place`) ; chaque question porte `appareil` ; l'écran dessine la pièce sur la photo
(`calculs-verif.js` `squelettePhoto`, `verification.js` `dessinerSquelette`), qui suit le geste ; endroit pointé à la main
tenu à `RAYON_POINTE_MAIN` 0,4 m et `SENS_POINTE_MAIN_DEG` 15° (calage) et par l'affinage (`affiner_appareils.hors_du_point`,
champ `pointe` de la fiche) ; le service ne recalcule que si une place est corrigée, et remontre les photos corrigées une
fois. Essai vrai calage : photo 08 d'app-002 tenue à 0,34 m et 15°. Captures : scratchpad (`captures/`). Outil d'essai sans
calcul : `pc/verification/essai_ecran_photos.py`. ATTEND : l'essai de NT lui-même (raccourci dans `b2/app-002/ecran-enchaine`).

**RÉPONSE DE NT (16 h 00)** : placards bâtis « pas parfait mais assez bon » → GARDÉS ; **« vas-y » DONNÉ pour l'écran de vérification** (place de l'appareil de TOUTES les photos, squelette de la pièce sur la photo, endroit pointé respecté de près) : EN COURS ; « fais tout ce qui te semble mieux pour la suite ». Pas de réponse sur la porte hors plan ni sur le ménage : toujours en attente.

**ATTEND ENCORE LE MOT DE NT** : (1) [FAIT le 8/12, voir plus haut] son essai de l'écran des photos ; (2) le
réveil automatique ; (3) ajouter une porte ou une fenêtre hors plan ; (4) son regard sur les sols et sur la base vide (`n25/base/`, `n29/base/`) ; (5) le ménage refusé (s'y ajoutent n27 et n28) ; (6) son regard sur les placards bâtis (gardés alors que la note ne monte pas).

**FENÊTRES (chantier 41), REVUE DU 8/12 À 12 h 51 (journal)** : les 23 photos qui perdent des points sur une ouverture
regardées une à une (`voir_ouvertures.py`, copié dans `../atelya/b2/semaine/mesures-appareils/`) : presque tout vient de la
PLACE DE L'APPAREIL (app-002 photos 08, 12, 13 : prises du seuil, appareil mis 0,6 à 1 m dans la pièce, battant dans son
dos ; app-005 03, 06, 07, app-006 04, app-004 03, app-001 12 : ouverture présente mais 60 à 100 px à côté), d'une baie
lue en deux morceaux (app-002 04) ou d'une porte hors plan (app-001 07 et 01 : attend NT). Aucune fenêtre mal posée
trouvée avec un appareil bien placé : RIEN À RÉGLER SEUL sur les fenêtres. Sens des lames des chambres d'app-001 : BON.

**BASE VIDE** : elle garde le bâti lu (`BATI_DE_LA_BASE` de `outils/atelya/note_d_ensemble.py` : cheminée, radiateur,
muret, rosace) et tout meuble marqué `bati` (placards bâtis). Base de n25 FAITE (`n25/base/`, 52 planches) et regardée ;
base de n29 pour app-001 et app-002 lancée à 14 h 25 (`n29/base/`, journal `n29/base-vide.log`) : à regarder, à montrer à NT.

**PLACARDS BÂTIS (chantier 44), état 14 h 25, journal** : EN SERVICE par défaut. (1) `moteur.meubles_photos.placard_bati`
(mots de la lecture) → plafond, bout du mur côté « cadre » ou vu en enfilade, arrêt à la première ouverture du mur
(`photos_lues.contre_le_mur(bati=True)`), moins profond devant une baie du mur VOISIN
(`reperer_meubles.sans_couvrir_une_baie`), champ `bati` du meuble : fixe (`collisions.mobile`, `ranger_meubles._fixe`),
gardé dans la base vide ; (2) pas de meuble devant un placard du plan (`reperer_meubles.devant_un_placard_du_plan`) ;
(3) voilage resserré contre un objet fixe (`collisions.resserrer_le_voilage`, champs `debord_debut` / `debord_fin` des
rideaux, suivis par la maquette et le juge). Essais : n27 arrêté, n28 64,6 (rideaux d'app-001 retirés : corrigé),
**n29 = 64,8 (n25 64,9 ; aucune famille en recul ; app-001 +0,2, app-002 −0,3 = photo 02, placard du plan non compté par
le juge).** GARDÉ PAR EXCEPTION à la règle « la note monte » (raisons au journal) : ATTEND LE REGARD DE NT sur la planche
`n29-placards.jpg` (copiée dans `../atelya/b2/semaine/n29/`) ; s'il dit non : retirer les commits 8b81499, 3eac4ba, c24ccaf.
Restes : couleur et moulures des placards bâtis, niche du dressing d'app-001, panneau derrière le lit d'app-002 retiré
faute de place, bibliothèques encastrées, marches, poutres.

**PARQUET D'app-001 (chantier 42), 14 h 58** : couleur remesurée EN SERVICE (`lecture.json` refaite ; ancienne copie dans
`n29/lecture-app-001-avant-parquet.json`). **Essai n30 = n29 + app-001 refait depuis « sols » : 64,8 → 64,9** (app-001
66,5 → 66,7 : sol +1,6, décor +1,7 ; aucun recul) : GARDÉ (lecture corrigée, mieux à l'œil sur les photos 08, 04, 10 :
planche `n30/n30-parquet.jpg`). Les quatre parquets arrivent à moins de 4 % de la cible (avant : 31 % sur les chevrons,
le bleu butait sur la borne du réglage). ATTENTION, ne pas généraliser trop vite : la même mesure a été ÉCARTÉE le 7/12 pour app-005 et app-006 (CHANTIERS 40 : le même parquet sort de [130, 108, 87] à [242, 229, 207] selon la lumière de la photo). Elle a marché ici parce que les photos d'app-001 sont éclairées de façon régulière et que l'erreur portait sur la TEINTE (trop rouge), pas sur la clarté. Ailleurs : ne contrôler que la teinte, et seulement là où onze rectangles s'accordent.

**ENSUITE, sans attendre NT** : contrôler la TEINTE dite des sols des autres logements, avec la prudence dite plus haut (42) ; reste du chantier 44 (niches à étagères d'app-004 et app-005, marche du séjour d'app-006) ; 42 (sols : tolérance du réglage,
app-006 trop orangé, tomettes).

**ESSAI SOURCE : n30 = 64,9 (n25 + placards bâtis + parquet d'app-001 remesuré). Référence montrée à NT : n15 = 64,9.** Copie de travail `../atelya-code-carrelage` sur la branche `fenetres`.

**Où on en est**
- JUGE 0.5.1 (une fenêtre a pour rectangle son CADRE lu, `moteur/lecture_photos.fenetres_par_leur_cadre`). Ne comparer que
  des notes 0.5.1 : renoter un ancien essai avant de le comparer (`note_d_ensemble.py noter <essai>`, 1 minute, sans refaire
  les images) ; les notes 0.5.0 de n15 et n21 sont gardées dans `<essai>/note-avant-cadres`.
- RÉFÉRENCE montrée à NT : n15 = 64,9. Essai source jusqu'à 23 h 39 : n22 = 64,9 ; DEPUIS : n24 (voir ci-dessus) (= n15 + sens des portes + portes
  intérieures qui ne passent plus pour des portes d'entrée) : `bash pc/semaine/nuit_depuis.sh <essai> n22 <étape>`, comparer à n22.
  Base vide de n22 : `../atelya/b2/semaine/n22/base/` ; avec celle du matin : `n22/base-avant-apres/`.
- Tests : 1 427 verts ; 2 échecs connus sans rapport (chantier 47).

**Ce qui ATTEND LE MOT DE NT (ne pas le faire sans lui)**
1. (N'ATTEND PLUS : NT, 7/12 vers 23 h 50, « C'est une base je pense » = la place des appareils fait partie de la base ;
   à travailler MAINTENANT, 2 jours au plus, jusqu'au 9/12 au soir. Commencer par une MESURE : voir le journal de 23 h 50.)
   LA PLACE DES APPAREILS (chantier 11). Proposition chiffrée (CHANTIERS 11,
   journal de 21 h 13) : dans `moteur/affiner_appareils.affiner_une_photo`, essayer l'étage « fenêtres lues seules » quand
   les lignes de plafond et de sol sont refusées ; essai à blanc bon pour 6 photos sur 8. Aussi : app-006 photo 02 (prise
   depuis la salle à manger), app-002 photos 08, 12, 13 (appareil 30 à 50 cm trop en avant).
   ESSAYÉ À PART le 7/12 à 22 h 33 (branche `appareils-fenetres`, non fusionnée ; essai n23 = app-004 et app-006 seulement) :
   63,3 → 62,8, ÉCARTÉ tel quel (journal de 23 h 05). Ne pas le refaire. Leçon : l'appareil est tenu dans la pièce alors
   que la photo est prise sur le pas de la porte ; la vraie réparation = le laisser reculer dans une porte ouverte.
   n23 n'est PAS un essai source (deux logements seulement) ; la source reste n22.
2. AJOUTER une porte ou une fenêtre que le plan n'a pas quand une photo la montre (6 cas, environ 1 point ; journal de 21 h 15).
3. Son regard sur les SOLS (planches de 20 h 58 : app-001 photo 08, app-005 photo 02) et sur les deux planches d'app-002
   envoyées à 22 h 22.
À lui redire : le ménage refusé (dossiers n8, n9, n16 à n20, worktree `atelya-code-9d`, branches `chantier-9d`,
`chantier-11`), l'API de Claude, les points de CLAUDE.md § 5.

**Ce qui ne dépend pas de lui, dans l'ordre**
(a) chantier 41, restes vus sur la base vide de n22 : battant ouvert en plein dans l'image quand la photo n'en montre pas
    (app-002 photos 03 et 06 ; la règle du 30/11 ouvre toutes les portes entre pièces montrées : NE PAS la retourner sans
    mesure, une photo sur quatre montre les portes ouvertes) ; tranches de dalles noires vues par une baie : RÉPARÉ et fusionné (23 h 39, n24) ;
    sorte « coulissante » (app-002) ; doute app-005 O9 ; rideaux de la cuisine d'app-006.
(b) chantier 40 (le juge) : rideaux coupés par le bord de l'image comptés absents (app-004 photo 03, app-005 photos 06, 07) ;
    sol mal mesuré (tapis, linge, ombre ou soleil selon la zone). À faire EN UNE FOIS (un seul changement de numéro du juge).
(c) chantier 43 (murs) : rien à gagner avant la clarté et les appareils (classement fait à 20 h 59).
(d) chantier 42 (sols) : couleurs dites à relire avec une mesure régulière ; parquet d'app-001 trop rouge ; dessin du bois
    trop marqué, joints et nuances des lames (app-002) ; PUIS la clarté (55, arrêtée) en un seul essai.

**Mesuré, à ne pas refaire** : LA VUE PÂLE PAR LES FENÊTRES d'app-002 (photo 06, baie O14) vient surtout de la PHOTO
elle-même, dont le dehors est presque blanc (clarté médiane 237 sur 255, les sombres à 178) ; la toile peinte par Atelya la
suit (médiane 240) et l'image de la maquette aussi (229). Ce qui s'ajoute : le flou voulu là où aucune photo ne voit, et 6 %
de reflet de la vitre (`moteur/blender/materiaux._verre`). Ce n'est donc pas une faute de clarté à corriger.
ATTENTION, app-006 photo 02 (« voilage tiré devant une baie ouverte ») n'est pas un défaut de rideau mais d'appareil (chantier 11).
Une expérience SANS fusion est possible depuis la copie de travail à part (`../atelya-code-carrelage`, branche `fenetres`).

## (ancien) état 7/12, 20 h 55 à 22 h 22 (écrit par couches)

**Aucun calcul ne tourne. Tout est sauvegardé.**
**n21 (20 h 54) = 64,7, égale à n15 ; sens des portes GARDÉ comme réparation** (CHANTIERS 41, journal de 20 h 55).
**Référence montrée à NT : n15 (64,7). ESSAI SOURCE pour la suite : n21** (même note ; il porte le sens des portes, écrit
à l'étape « baies ») : `bash pc/semaine/nuit_depuis.sh <essai> n21 <étape>` et comparer à n21.
CE QUI ATTEND NT (ne pas le faire sans son mot) : (1) traiter la PLACE DES APPAREILS avec la base (chantier 11 : code du
4/12 = commit 6afdaf8, retiré par 8600687 ; app-006 photo 02 ; app-002 photos 08, 12, 13 où l'appareil est 30 à 50 cm trop
en avant, idée : le battant de porte lu au bord de l'image comme repère) : l'ordre du 6/12 la range avec les meubles ;
(2) son regard sur les SOLS de la base vide de n15 (app-001 trop rouge et foncé, app-005 trop orangé, à mon œil).
ÉTAT () : JUGE 0.5.1 (une fenêtre a pour rectangle son cadre lu ; fusion 52593f1 puis version). RÉFÉRENCE n15 = 64,9,
SOURCE n21 = 64,9 (64,7 tous deux avec le 0.5.0 ; anciennes notes : `<essai>/note-avant-cadres`). Ne comparer que des notes 0.5.1 :
renoter un ancien essai avant de le comparer (`note_d_ensemble.py noter <essai>`, 1 minute, sans refaire les images).
n22 FINI (21 h 59) : 64,9 = n21 (aucun recul), battant gris foncé devenu blanc (vu à l'œil) → GARDÉ comme réparation, fusionné
(4568cf2). **SOURCE pour la suite : n22** (`nuit_depuis.sh <essai> n22 <étape>`). Base vide de n22 FAITE (22 h 22) : `../atelya/b2/semaine/n22/base/` et `n22/base-avant-apres/` (n15 | n22). Deux planches envoyées
à NT (app-002 photos 06 et 03). Aucun calcul en cours. PROCHAINE ACTION : ce qui ne dépend pas de NT, plus bas.
RESTES vus sur app-002 photo 06 : battant ouvert en plein dans l'image (portes ouvertes par défaut dans chaque vue : à fermer
quand la photo ne montre aucun battant ?), vue par la baie pâle, dessin du bois trop marqué.
APPAREILS (chantier 11, ATTEND LE MOT DE NT, rien changé dans la chaîne) : mesure faite et écrite dans CHANTIERS 11 ; la
proposition = essayer l'étage « fenêtres lues seules » quand les lignes de plafond et de sol sont refusées
(`moteur/affiner_appareils.affiner_une_photo`), essai à blanc bon pour 6 photos sur 8.
Deux planches sur les sols envoyées à NT à 20 h 58 (app-001 photo 08, app-005 photo 02).
QUESTION POSÉE À NT (21 h 15, journal) : les photos peuvent-elles AJOUTER une porte ou une fenêtre que le plan n'a pas (6 cas,
environ 1 point) ? Ne rien ajouter sans son mot.
PUIS, ce qui ne dépend pas de lui, dans l'ordre : (a) chantier 41 : sorte « coulissante » pour une baie (app-002
photo 05), doute app-005 O9, rideaux de la cuisine d'app-006 ; (b) chantier 43 (murs : boiserie, papier peint, brique,
pierre, miroir lus mais pas posés) ; (c) chantier 40 (note de la base : le juge mesure mal les sols, tapis et
linge pris pour du sol) ; (d) faire la base vide de n21 seulement si une planche est à montrer.
Une expérience SANS fusion est possible en lançant la chaîne depuis la copie de travail à part
(`../atelya-code-carrelage`, branche `fenetres`) : elle écrit dans `../atelya/b2/semaine/<essai>`.
CHANTIER 55 (clarté) ARRÊTÉ à 19 h 30 : code remis comme pour n15, n15 = RÉFÉRENCE (64,7). Ne pas toucher à la clarté
avant que les couleurs de sol soient relues (42).
**PROCHAINE ACTION : la suite du chantier 41 (fenêtres)**, dans cet ordre : (a) sorte « coulissante » pour une baie
(app-002 photo 05 : le modèle ne la connaît que pour les placards) ; (b) doute app-005 O9 ; (c) app-006 : rideaux de la
cuisine, vue dehors pâle derrière les baies du séjour (panneau verdâtre vu sur la base vide, photos 01 et 03).
ATTENTION, app-006 photo 02 (« voilage tiré devant une baie ouverte ») N'EST PAS un défaut de rideau : l'appareil de la
photo est mis dans le séjour (x 4,78 ; y 9,71) alors que la photo est prise depuis la salle à manger, vers le salon rose
et la porte-fenêtre O13 ; le voilage vu de près est celui de O12 (fenêtre du salon). C'est le chantier 11 (essayé le
4/12, pas gardé : photo 02 +9,1 mais photo 03 −8,2). Plan vu de dessus fait à la main : script `$TEMP/plan006.py`.
ENSUITE : sols (42), avec la leçon ci-dessus.
Regard de NT toujours attendu sur n14 et n15. À lui redire : le ménage refusé (dossiers n8, n9, n16 à n20, worktree
`atelya-code-9d`…), l'API de Claude, les points de CLAUDE.md § 5.

## (ancien) état 7/12, 18 h 13

**n20 TOURNE (lancé à 18 h 13, tâche de fond `bxsaxff36`, ~1 h 15 ; journal `../atelya/b2/semaine/n20-lancement.log`)** :
`bash pc/semaine/nuit_depuis.sh n20 n15 sols` = réparation de la mesure d'exposition (photo d'essai par carrés, plafond 9,
image sans mur blanc) + clarté des murs 0,80 SANS contraste ajouté (fusion b0c8bcc ; `hors_contraste` retiré aussi).
n19 (contraste + 0,62) : 64,7 = égale à n15, sol −0,5, base vide pas mieux à l'œil → PAS GARDÉ (journal de 18 h 13).
NE RIEN MODIFIER dans `moteur/`, les `.sh`, les lectures tant que n20 tourne.
À LA FIN DE n20 (DERNIER essai du chantier 55, décidé d'avance) : note contre n15, famille par famille
(`mesures_du_juge.py n15 n20`) ; (1) EN HAUSSE (≥ 65,0) sans recul d'une famille → gardé : `note_d_ensemble.py base n20`,
planches n15 | n20, regarder, montrer à NT, n20 devient la référence (CLAUDE.md § 5) ; (2) ÉGALE sans famille en recul de
plus de 0,3 → gardé comme réparation (le dire : pas un progrès de note), base vide et planches quand même ; (3) SINON →
ARRÊT : remettre `moteur/` et les tests comme en n15 (`git revert` des fusions du 7/12 après-midi : 42c44dc, c069f46,
965b643, f988e32, 6cc1506, 72f7db4, b0c8bcc ; garder `pc/semaine/mesures_du_juge.py`), tests, pousser, noter le défaut de
mesure (photo d'essai granuleuse, plafond 6) en une ligne dans CHANTIERS, et passer à la suite du chantier 41 (app-006).
VU AU PASSAGE (pour le chantier 42, sols) : le parquet d'app-001 sort trop rouge (photo : miel) dans n15 comme dans n19.

## (ancien) état 7/12, 17 h 50

**n19 FINI (17 h 44) : 64,7 contre 64,7 (n15) = ÉGALE** (murs +1,2 ; sol −0,5 ; meubles −0,3). Détail : CHANTIERS 55 et
journal de 17 h 50. Le code de `semaine-autonome` est toujours celui de n19 (clarté 0,62, contraste, vue dehors compensée,
photo d'essai par carrés, plafond 9) : EN ESSAI, PAS GARDÉ.
**EN COURS (lancé à 17 h 49, tâche de fond `bh1gb6bzu`, ~20 min ; journal `../atelya/b2/semaine/n19-base.log`)** :
`note_d_ensemble.py base n19` puis `planches_base_deux_essais.py n15 n19` → `../atelya/b2/semaine/n19/base-avant-apres/`.
NE RIEN MODIFIER dans `moteur/`, les `.sh`, les lectures tant que cela tourne.
À LA FIN : regarder les planches n15 | n19 de la base VIDE (murs, sols, vue par les fenêtres), puis TRANCHER :
(a) nettement mieux à l'œil sur la base vide → garder, le dire à NT comme un choix fait à l'œil (la note est égale),
lui montrer 3 ou 4 planches, n19 devient la référence (CLAUDE.md § 5) ; (b) sinon → retirer clarté (retour 0,47 / 0,55),
contraste et `hors_contraste` (worktree `fenetres`, tests, fusion), garder photo d'essai par carrés + plafond 9 + image
sans mur blanc, vérifier par `nuit_depuis.sh n20 n15 sols` ; si n20 recule, tout retirer.
Les couleurs de sol dites ne sont PAS à changer à l'aveugle (app-005 mesuré : médiane 180 pour 171 dit).
ENSUITE : suite du chantier 41 (app-006), puis sols (42).

## (ancien) état 7/12, 16 h 29

**n19 TOURNE (lancé à 16 h 29, tâche de fond `b0sdmsvgt`, ~1 h 15 ; journal `../atelya/b2/semaine/n19-lancement.log`)** :
`bash pc/semaine/nuit_depuis.sh n19 n15 sols` = tout le chantier 55 avec la CIBLE DE CLARTÉ RÉGLÉE SUR LES MURS DES PHOTOS
(jour voilé 0,62 ; fusionné 72f7db4).
L'HISTOIRE DU JOUR (référence n15 = 64,7) : n16 64,4 (clarté 0,80 + contraste, plafond d'exposition à 6) ; n17 63,6
(plafond à 9 : images meublées brûlées) ; n18 64,3 puis 64,5 une fois corrigée la salle d'eau sans mur blanc (photo
d'essai lue par carrés : plus rien de brûlé, clarté régulière). Mesures du juge sur les murs des images meublées :
photos 192 (médiane), n15 178 à 192 au hasard, n18 201 à 207 → cible baissée à 0,62 pour viser 192.
NE RIEN MODIFIER dans `moteur/`, les `.sh`, les lectures tant que n19 tourne.
À LA FIN DE n19 : 1) note contre n15, famille par famille ; relancer le petit outil des mesures du juge (clarté des murs
et des sols, photo / n15 / n19 : `python pc/semaine/mesures_du_juge.py n15 n19` (lit `note/bilan.json`,
champ « fond » de chaque photo : `couleur_photo`, `couleur_rendu`) ; regarder des images meublées ; 2) GARDÉ si la note
monte (≥ 65,0) sans recul d'une famille → `note_d_ensemble.py base n19`, planches n15 | n19, regarder, montrer à NT,
journal, CHANTIERS 55, CLAUDE.md § 5 (note de référence) ; 3) ÉGALE (à 0,3 près) : dernier essai de ce chantier ; garder
la correction de mesure (photo d'essai par carrés, plafond 9, image sans mur blanc) avec la cible 0,62 si aucune famille
ne recule de plus de 0,3, le dire comme tel (pas un progrès de note), et PASSER AUX SOLS ; 4) EN BAISSE : retirer
clarté, contraste et `hors_contraste`, garder la correction de mesure à l'ancienne cible, à vérifier par un essai.
ENSUITE (sols) : couleurs dites trop sombres d'app-005 ([190,168,140], photos ≈ 201 de clarté) et d'app-006, à relire
sur les photos ; puis la suite du chantier 41 (app-006).
n15 reste gardé et montré à NT (11 h 41) ; son regard est attendu sur n14 et n15.

## (ancien) état 7/12, 10 h 05

**n15 TOURNE (lancé à 10 h 04, tâche de fond : `bash pc/semaine/nuit_depuis.sh n15 n14 baies`, journal
`../atelya/b2/semaine/n15-nuit.log.essai`, ~80 min).** n15 = n14 + la branche `fenetres` fusionnée (a141ffa) : fenêtres
RÉTRÉCIES d'après les photos (accord de NT « Ok », 8 h 46 : app-005 O10, O11, O12), fenêtre qui touche le plafond plus mise
en doute (app-001 O7), ESSAI des rideaux clairs qui laissent passer le jour (4ddcb42 : à garder seulement si c'est mieux à
l'œil ; sinon `git revert 4ddcb42` et refaire les images). À LA FIN : (1) lire la comparaison à n14 dans le journal de
l'essai ; vérifier dans `n15/<logement>/chaine.json` (`largeur_des_baies.retrecies`, `hauteur_des_baies`) que SEULES ces
fenêtres ont changé ; (2) `note_d_ensemble.py base n15` (~20 min) ; (3) `python pc/semaine/planches_base_deux_essais.py n14
n15 --titres "n14" "n15"` ; (4) REGARDER app-005 photos 01 à 04 et 07, app-001 photo 07, app-006 photos 01, 03, 04 (rideaux) ;
(5) montrer à NT les planches qui changent ; (6) journal, carnet, CHANTIERS.
**n14 (fini 9 h 44, note 64,4 contre 64,6 pour n13) : les 5 feuilles de la base vide ont été MONTRÉES À NT dans la discussion
à 10 h 05** ; son regard est attendu (fenêtres ouvertes, carrelage de la salle d'eau d'app-001, lames). Vu sur ces planches,
à dire et à traiter : parquets d'app-001 et d'app-006 plus ORANGE que les photos dans n14 (réglage de la couleur à
l'image) ; app-006 photo 02 : la baie ouverte de la photo est derrière un voilage tiré dans la maquette, et les deux niveaux
du salon (une marche) ne sont pas faits ; vue dehors pâle et floue derrière les portes-fenêtres d'app-006.

**APRÈS n15 : L'ESSAI DE CLARTÉ (chantier 55, préparé à 10 h 27, RIEN de lancé).** Constat mesuré : murs de la maquette à
178 sur 255 partout (clarté visée `clarte_murs` 0,55, pellicule AgX de Blender), photos à 200 de médiane (jusqu'à 234).
Table de la pellicule (clarté du mur → valeur d'écran) : AgX seul 0,55 → 174 ; 1,0 → 197 ; 1,5 → 209. AgX « Medium High
Contrast » 0,55 → 183 ; 0,8 → 199 ; 1,0 → 208. AgX « High Contrast » 0,55 → 191 ; 0,8 → 208. Trois candidats à rendre en
petit sur app-005 et app-001 puis à regarder à côté des photos : (A) AgX, clarté 1,0 ; (B) « AgX - Medium High Contrast »,
clarté 0,8 ; (C) « AgX - High Contrast », clarté 0,7. Outil : dans la copie de travail `../atelya-code-carrelage`, deux
crochets NON ENREGISTRÉS dans `moteur/blender/rendre.py` (variables d'environnement ATELYA_ESSAI_CLARTE et
ATELYA_ESSAI_LOOK : à RETIRER après l'essai, `git checkout moteur/blender/rendre.py`) et le script
`essai_clarte.py <logement> <nom>` (copie dans le scratchpad de la session ; il rend la base vide de n14 à 50 % dans
`../atelya/b2/semaine/essai-clarte/<nom>/<logement>/rendus`). Le candidat retenu devient le réglage par défaut
(`moteur/eclairages.py`, et le contraste dans `rendre.py`), puis essai complet n16 depuis « sols » ; gardé si les familles
« murs » et « sol » montent et si c'est mieux à l'œil. Ensuite : relire les couleurs de sol dites trop sombres (app-001 :
[160, 104, 52] dit, [180, 123, 74] mesuré sur la photo 07).

## (ancien) état 7/12, 8 h 28

**n14 TOURNE (lancé à 8 h 28, tâche de fond de la session : `bash pc/semaine/nuit_depuis.sh n14 n13 baies`, journal
`../atelya/b2/semaine/n14-nuit.log.essai`, ~80 min).** n14 = n13 + la branche `fenetres` fusionnée (commit a6d70d1) :
carrelage dit par la lecture + carte grise (app-001, app-002), fenêtres ouvertes (app-005 O10 à O12, app-006 O13 et O14),
hauteurs relues (app-002 O9 et O14, app-001 O7, app-005 O8). Lectures récrites : `lecture.json` d'app-001, `vitrages.json`
d'app-001, 002, 005, 006. À LA FIN, dans l'ordre : (1) `note_d_ensemble.py comparer n6 n14` et lire la comparaison à n13 ;
vérifier dans `n14/<logement>/chaine.json` que l'étape « baies » n'a changé QUE les fenêtres voulues ; (2)
`note_d_ensemble.py base n14` (~20 min) ; (3) `python pc/semaine/planches_base_deux_essais.py n6 n14 --titres "du 4/12 (n6)"
"du 7/12 (n14)"` ; (4) REGARDER les planches (fenêtres ouvertes, seuils, salle d'eau d'app-001, lames) ; (5) les MONTRER À
NT dans la discussion (les 5 feuilles `app-00x.jpg`, par SendUserFile) avec ce qui reste faux ; (6) journal, carnet, CHANTIERS.
n13 (lames à nuance plafonnée) : note 64,6 contre 64,7 (n12), famille sol -1,3 : gardé pour le regard de NT, écart à la
règle dit au journal ; s'il préfère avant : `git revert a01ba18` puis essai depuis « sols ».

**PRÉPARÉ PENDANT n14 (8 h 30 à 8 h 45), sur la branche `fenetres` (copie de travail `../atelya-code-carrelage`), PAS encore
fusionné ni essayé en image :** (a) 590a76a : une fenêtre qui touche le plafond n'est plus mise en doute par le relief lu
« au-dessus d'elle » (app-001 O7 : dans n14 elle est restée à la hauteur par défaut à cause de ce doute ; lue 1,19 à 2,99 m) ;
(b) 4ddcb42, ESSAI : un rideau clair laisse passer une part du jour (les rideaux blancs d'app-005 sortent gris-beige à
contre-jour) : à essayer en image sur app-005 photo 02 et app-006 photo 04 quand la carte graphique est libre, gardé seulement
si c'est mieux à l'œil. VU ET NOTÉ : chantier 54 (fenêtres du séjour d'app-005 presque 2 fois trop larges, le plan les dessine
ainsi : rétrécir d'après les photos = question pour NT) ; app-001 photo 07 : une porte dans le pan coupé absente de la maquette ;
la mesure de la couleur du sol dans les pixels d'un rectangle : essayée, écartée (chantier 40).

## (ancien) état 7/12, 7 h 02

**n13 TOURNE (lancé à 7 h 01, tâche de fond de la session : `bash pc/semaine/nuit_depuis.sh n13 n12 sols`, journal
`../atelya/b2/semaine/n13-nuit.log.essai`, ~70 min).** n13 = n12 + UN changement (commit a01ba18) : l'écart de clarté
entre lames (« nuance ») plafonné à 0,08 (`moteur/parquet_sur_mesure.BORNES`) ; la mesure sur photo sortait 0,16 à 0,19
(reflets) et les lames de la base vide faisaient un damier (app-001 chambres, app-002, app-004 séjour). Essayé avant sur
ces trois logements (base vide à 50 %, dossier `../atelya/b2/semaine/essai-nuance`, à supprimer) : plus proche des photos.
À LA FIN DE n13, dans l'ordre : (1) `note_d_ensemble.py comparer n6 n13` (le script compare à n12) ; (2)
`note_d_ensemble.py base n13` (~20 min) ; (3) planches `python pc/semaine/planches_base_deux_essais.py n6 n13 --titres
"du 4/12 (n6)" "du 7/12 (n13)"` ; (4) regarder les planches (lames, couleur) ; (5) journal + carnet + CHANTIERS : dire à
NT que les planches à regarder sont celles de n13 (`../atelya/b2/semaine/n13/base-avant-apres/`), ou rester sur n12 si
n13 est moins bon (alors retirer le plafond : `git revert a01ba18` pour le code).

**FENÊTRES OUVERTES : CODE PRÊT (8 h 01) sur la branche `fenetres` (même copie de travail `../atelya-code-carrelage`, commit
23f8110, née de `carrelage` : la fusionner fusionne les deux).** Aussi : app-006 O13 et O14 dites ouvertes (O14 « comme » O13), donc `ecrire_vitrages.py app-005 app-006`. Essai en image bon (séjour d'app-005, montré à NT). n14 se
lance donc DEPUIS « baies » (`bash pc/semaine/nuit_depuis.sh n14 n13 baies`), après : `git merge fenetres` dans le dépôt
principal, `ecrire_lecture.py app-001`, `ecrire_vitrages.py app-005`, tous les tests. Les deux changements touchent des
logements différents (carrelage et carte grise : app-001, app-002 ; fenêtres ouvertes : app-005) : la note se lit par
logement. Vérifier après l'étape « baies » que seules O10, O11, O12 d'app-005 ont changé par rapport à n13.

**ACCORD DE NT (7/12, 7 h 40) : « Tu as mon accord » pour PASSER AUX FENÊTRES (chantier 41, fenêtres ouvertes comprises).
Les sols ne sont pas « finis » : n14 (lames + carrelage + carte grise) reste à faire et à lui montrer, les restes des sols
se corrigent au fil de l'eau. Fenêtres : commencer par l'état des lieux (ce que la lecture dit de chaque fenêtre contre ce
que la maquette pose), dans une copie de travail à part tant qu'un essai tourne.**

**REGARD DE NT SUR n12 (7/12, 7 h 20) : « c'était déjà beaucoup mieux », mais « encore un peu de mal avec le carrelage,
comme sur la salle de bain de l'app 001 » : les sols ne sont PAS encore validés.** Correction PRÊTE sur la branche
`carrelage` (copie de travail `../atelya-code-carrelage`, commit 7f1a92d, tests des sols dits et du photographe verts) :
(1) `moteur/sols_dits.contredit` : un motif mesuré que la lecture contredit (autre forme, ou une seule couleur là où elle
lit des carreaux nuancés) est redessiné d'après la lecture, sens mesuré gardé ; (2) `verites/app-001` photo-12 :
« carres 12 nuances » ; (3) `moteur/blender/rendre._photo_de_la_carte_grise` : quand on voit moins de 20 % de mur blanc,
la balance des blancs se règle sur une boule blanche posée devant l'appareil (la couleur de la LUMIÈRE), plus sur la
couleur moyenne de l'image (fausse dans une pièce colorée : faïence beige d'app-001 sortie bleu pâle). Essayé à 50 % :
app-001 photo 12 nettement plus proche ; app-002 photos 02, 12, 13 inchangées (`../atelya/b2/semaine/essai-carrelage`).
**À FAIRE DÈS QUE n13 EST FINI (note comprise) : `git merge carrelage` ; `python outils/lecture_photos/ecrire_lecture.py
app-001` ; tous les tests ; puis n14 = `bash pc/semaine/nuit_depuis.sh n14 n13 sols` (au lieu de la base de n13) ; à la
fin : `comparer n6 n14`, `base n14`, planches n6 contre n14, les montrer à NT (SendUserFile : il l'a demandé le 7/12
« montre-moi directement sur cette discussion » ; les 5 feuilles par logement).** Ne PAS lancer ecrire_lecture ni
fusionner pendant que n13 tourne (la chaîne et la note lisent lecture.json et moteur/).

**NT, 7/12 vers 7 h 10 : fenêtres OUVERTES dans la maquette quand la photo les montre ouvertes (« Vas y ») : inscrit au
chantier 41, à faire avec la sorte des fenêtres, PAS avant son regard sur les sols.**

**ON ATTEND TOUJOURS LE REGARD DE NT sur les sols avant / après (planches de n12, bientôt de n13). Ne PAS passer aux
fenêtres (41) avant son mot. Ne rien déclarer « gagné ».**

Ménage REFUSÉ par le contrôle des permissions (7/12, 6 h 35) : `../atelya-code-9d`, branches `chantier-9d` et
`chantier-11`, essais n8 et n9 : ne pas réessayer, le demander à NT. Test `test_calculs_de_l_ecran_dans_edge` : échoue
quand Edge est déjà ouvert sur le PC (Edge ne rend rien) : environnement, pas le code. Test connu en échec : chantier 47.

**n12 (5 h 58) : 64,7 (n6 64,5 ; n10 64,6 ; n11 64,5) ; sol +4,4 contre n6 (app-001 68,9 ; 002 50,8 ; 004 47,1 ; 005 51,1 ;
006 61,2) ; le juge dit un recul « salle d'eau » (−1,7) et « murs » (−0,7), non vus à l'image.** n12 = la chaîne du jour
(d384afb + lecture d'app-006 relue) : couleur des sols dite par la lecture et réglée à l'image dans la maquette vide ;
sols dits par la lecture là où l'œil ne mesure pas ; lampes de jour des pièces sans fenêtre neutres et six fois moins
fortes ; exposition et blanc réglés aussi sur l'image entière quand on voit moins de 20 % de mur blanc ; porte dont le
battant boucherait la vue laissée fermée. Détail de chaque point : journal du 7/12 et CHANTIERS 42, 48, 49.

Restes vus sur les planches (dans CHANTIERS) : chambre 1 d'app-001 trop rouge-orangé (la chambre 2 est juste) ; tomettes de
la maison trop petites et trop régulières ; faïence de la salle d'eau vide d'app-001 un peu bleutée ; appareil de la photo
09 d'app-005 pas à sa place ; veinage des parquets ; sens des lames à mesurer.

**En attendant NT, ce qui peut se faire sans lui (dans l'ordre) :** (a) le juge de la BASE (chantier 40 : noter la base
vide, sol hors tapis et hors meubles, murs, ouvertures) ; (b) alléger le réglage des sols (ne changer que la teinte au
lieu de reconstruire la maquette à chaque tour) ; (c) ménage : `../atelya-code-9d`, branches `chantier-9d`, `chantier-11`,
dossiers d'essai n8 et n9. Si un changement touche aux images : nouvel essai et nouvelles planches contre n12.
Si NT juge n12 mauvais : revenir à 64968fb pour le réglage des sols, à d384afb^ pour la lumière.

(Ci-dessous : l'état d'avant, 2 h 48, gardé pour le détail de n10.)


**NT a dit OUI (6/12, 22 h) : les SOLS d'abord (chantier 42), puis la SORTE DES FENÊTRES (41) ; cheminées, placards
encastrés, radiateurs, marches = dans la base (chantier 44).** L'état des lieux : CHANTIERS.md § 0 ; planches
`../atelya/b2/semaine/n6/base/`. Rien sur les meubles ni sur l'atelier tant que NT n'a pas dit que la base est bonne.

**n10 FAIT (2 h 34) : 64,6 contre 64,5 (n6) et 64,4 (n8, la chaîne seule sans réglage) : « la note ne monte pas, sans recul
d'une famille ».** Sol +2,3 en moyenne : app-006 +15,5 ; app-005 +3,6 ; app-001 −1,8 ; app-002 −3,8 ; app-004 −2,1.
Le réglage lui-même marche : dans la maquette vide, chaque sol finit à 0–7 % de la couleur lue (app-001 : jusqu'à 24 %).
Ce que les images montrent (regardées une à une, `scratchpad/n10-*.jpg`) :
- app-002 chambre (photo 14) : n10 = chêne miel comme la photo, n6 = gris-brun ; le juge note pourtant n10 0,23 et n6 0,74
  parce que sa « zone de sol » de la photo est couverte par le dessus-de-lit gris. LE JUGE 0.5.0 SE TROMPE ICI ;
- app-001 salle d'eau (photo 12) : n10 = sol BRUN (faux, −0,44) : VRAI DÉFAUT. Cause : l'image de la pièce vide est
  BLEUTÉE (elle l'est aussi dans la base vide de n6 et de n9 : faïence bleu pâle, mur rouge devenu rose) ; le réglage du
  sol a compensé ce bleu. D'où vient le bleu : `moteur/blender/rendre.reglage_de_photographe` règle la balance des blancs
  sur les murs blancs visibles ; dans une petite pièce à mur rouge il n'en reste presque pas, ils sont rosés par le
  rebond, et la balance tire toute l'image vers le bleu ;
- les photos d'un même parquet n'ont pas la même exposition : un seul parquet ne peut pas égaler toutes les médianes.
**DÉCISION (Claude, 7/12)** : n10 n'est PAS déclaré « gain » (règle du § 000). Il n'est pas retiré non plus : l'autre
branche de l'alternative (le réglage d'après un film) ne peut pas marcher pour un logement neuf (règle 21). Suite :
1) corriger la balance des blancs trop forte (défaut de la base que NT verrait : salle d'eau bleue) ; 2) y joindre « les
sols dits par la lecture » (préparé sur la branche `sols-dits`, copie de travail `../atelya-code-sols`, commit 0f34592 :
`moteur/sols_dits.py`, `sol_carreaux` dans la lecture, branché dans `outils/habillage/sols_photos.py`, tests verts) ;
3) mesurer le tout (n11 contre n10 et n6) ; 4) montrer à NT les planches de la base vide avant / après : c'est SON regard
qui tranche pour la base (décision du 6/12), la note 0.5.0 étant donnée telle quelle, avec ses défauts connus.

**CE QUI A CHANGÉ DANS LE CODE (7/12 ; ni gardé ni retiré : voir la décision ci-dessus)** : la couleur des sols se règle À L'IMAGE, DANS BLENDER,
PAR LA CHAÎNE SEULE (règle 21), à la place du réglage d'après un film :
- la lecture des photos dit la couleur de chaque sol : `sol_couleur` (et `sol_couleur_autre`) dans
  `verites/<logement>/lecture_des_photos.py` → `sol.couleur` dans `lecture.json` (`moteur/lecture_photos.py` ; consigne
  écrite pour le futur lecteur par l'API). Lectures d'avant gardées : `lecture.avant-couleur-sols-2026-12-07.json` ;
- `moteur/calibrage_sols.py` (récrit, 0.2.0) + `outils/atelya/regler_sols.py` : après l'étape « sols », la maquette VIDE
  est rendue en petit (50 %, 32 échantillons) depuis chaque photo, le sol est repéré d'après le plan, et la teinte de
  chaque PARQUET (même matière, même dessin, même teinte de départ) est corrigée jusqu'à ce que son image ait la couleur
  lue ; 3 tours au plus, on garde la teinte d'un tour MESURÉ ; détail dans `<essai>/<logement>/reglage-sols/reglage-sols.json` ;
- l'image suit mal la teinte (teinte × 1,55 → image × 1,21 : Blender expose d'après les murs, sa pellicule tasse les
  clairs) : la correction prend le « gain » mesuré entre deux tours. Essai sur app-005 seul : écart 58 % → 15 % → 3 % ;
- retirés : le réglage d'après le film (`ATELYA_CALIBRAGE_SOLS`, `outils/atelya/calibrer_sols.py`, la lecture de
  `calibrage-sols.json`) ; `note_d_ensemble.maquette_et_vues` sert à la note, à la base vide et au réglage ;
- **si n10 est RÉFUTÉ** : `git checkout` des fichiers ci-dessus (le commit d'avant est 64968fb) et remettre les
  `calibrage-sols.film-2026-12-02.json` à la place des `calibrage-sols.json` (qui portent les facteurs de n9).
- Test qui échoue SANS RAPPORT (portes des meubles de cuisine) : `tests/test_blender.py::test_meubles_sur_mesure_poses_tournes_et_mesures`
  (chantier noté dans CHANTIERS.md).

Ce qu'on sait des sols (6 et 7/12) :
- **n8 (sans le réglage d'après l'ancien film) = 64,4 contre 64,5 : RÉFUTÉ tel quel.** Sol : app-001 −10,4 ; app-005 −6,1 ;
  app-006 +11,0 ; app-004 +1,3 ; app-002 −0,4.
- **Un réglage général « images plus vives / plus chaudes » : RÉFUTÉ** (64,3 ; 63,6 ; 64,4). L'erreur est PROPRE À CHAQUE
  PARQUET, dans les deux sens.
- **n9 (un facteur par parquet, mesuré dans Blender sur la base vide, photo contre image) = 64,6 : « ne monte pas, sans
  recul d'une famille »** ; sol +3,0 en tout (69,3 / 52,4 / 48,2 / 48,0 / 54,3 ; app-002 −2,5 : parquet devenu jaune-gris,
  à cause de photos piégées). PAS GARDÉ tel quel ; il a montré que régler par parquet dans Blender est la bonne voie et
  que la CIBLE ne doit pas venir des pixels des photos.
- **Pourquoi la couleur calculée sur la photo est fausse** : (a) `moteur/reconnaitre_sols.albedos_par_region` ne garde que
  les pixels « orangés » puis la moitié la plus vive : sur un parquet très clair (app-005) il reste des pieds de meubles
  et des ombres (couleur deux fois trop foncée) ; (b) un même bois change de couleur d'une pièce à l'autre avec la
  lumière (app-004 : séjour et chambre du même chêne miel, du simple au triple) ; (c) reflets et soleil : un même parquet
  va de [97, 67, 36] à [249, 239, 228] selon la photo ; (d) le réglage du film réglait par PIÈCE.
- Attention : mesurer sur les images MEUBLÉES ne vaut rien.
- **Cause 2** : pièce dont le sol est trop peu vu, ou sans photo → `sol: null` → sol passe-partout de `moteur/habillage.py`
  (cuisine et salle de bains d'app-004, salle d'eau, entrée et placards d'app-005…) : la couleur lue n'y sert pas encore.
  À faire : donner aux pièces sèches sans photo le parquet du logement, aux carrelages unis la couleur lue.
- **Cause 3** : matière de carrelage mal choisie (tomettes d'app-006 → « pierre_damier_claire » ; hexagones blancs
  d'app-004 lus « carreaux, uniforme »). **Cause 4** : veinage artificiel, lames en damier de teintes trop contrastées.
- Le juge 0.5.0 note mal les sols quand un TAPIS couvre le sol de la photo : à corriger dans le juge 0.6 (chantier 40).
- Coût : le réglage ajoute ~6 min par logement (la maquette est reconstruite à chaque tour : 75 s sur 125) ; à alléger en
  ne changeant que la teinte dans la maquette déjà construite (chantier 42, plus tard).

1. **n10 fini** : lire le VERDICT contre n6 (`../atelya/.venv/Scripts/python.exe <scratchpad>/familles.py n6=… n10=…`,
   famille « sol ») et REGARDER les planches `../atelya/b2/semaine/n10/base/` contre n6. Gardé si la note monte sans
   recul d'une famille ET que les planches sont meilleures ; sinon défaire (voir plus haut) et le noter.
2. Puis la cause 2, mesurée de la même façon (`nuit_depuis.sh <essai> <référence> sols`), puis 3 et 4.
3. Montrer à NT les sols avant / après (planches), et attendre son regard avant de passer aux fenêtres.
