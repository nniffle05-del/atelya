# CLAUDE.md : Atelya (à lire en entier avant toute action)

> **16/12/2026 : NT REPREND LE PROJET DANS CLAUDE DESKTOP (onglet Code), POUR DISCUTER ET DÉCIDER ENSEMBLE.** Avant toute
> chose, lire `docs/projet/REPRISE-CLAUDE-DESKTOP.md` : ce que NT attend (un chef de projet qui discute des angles
> d'attaque avant d'agir), où en est le projet, les décisions à prendre avec lui. Ne rien lancer avant d'en avoir parlé.

Ce fichier est lu automatiquement par Claude Code à chaque démarrage. **Rangé le 4/12/2026** : il ne contient plus que les
RÈGLES et L'ÉTAT ACTUEL. L'histoire (chaque étape, chaque chiffre) est en archive, à lire À LA DEMANDE :
`docs/projet/historique/` (ancienne section 5, mot pour mot) et `docs/projet/memoire/` (un fichier par sujet, tableau au § 10).
**Le travail à faire est dans UNE liste : `docs/projet/CHANTIERS.md`.** L'endroit où reprendre : `docs/projet/semaine/reprise.md`.

---

## 000. LA MÉTHODE DE TRAVAIL DEPUIS LE 4/12/2026 (prime sur la règle 2 ; décidée par Claude à la demande de NT)

NT, 4/12/2026 : « j'ai l'impression qu'on rame, qu'on travaille des points, qu'on oublie, qu'on retravaille […] à chaque fois
c'est moi qui te donne une manière de faire, mais je ne m'y connais pas en code […] pose-toi, analyse, et reviens avec un plan
d'action ». Puis, devant l'analyse (`docs/projet/memoire/plan-d-action-2026-12-04.md`) : **« Je veux qu'à partir de ton analyse
tu choisisses toi-même les actions et comment mener à bien ce projet. »** Donc Claude CHOISIT les actions et la méthode, et en
répond. Ce qui suit est sa décision ; NT peut tout annuler d'un mot.

1. **UNE NOTE D'ENSEMBLE fait foi** (« la note d'Atelya », `outils/atelya/note_d_ensemble.py`, `moteur/note_d_ensemble.py`, juge 0.5.1 ; ne jamais comparer deux notes de juges différents ; changer le juge = renoter l'essai de référence). Elle est calculée sur TOUS les logements de travail, refaits par la chaîne d'Atelya SEULE, dans Blender, photo par
   photo, objet par objet (présent, à sa place, à sa taille, de sa couleur, ressemblant) + sols, murs, fenêtres. **Un changement
   n'est gardé que si la note d'ensemble monte, sans recul d'une famille.** Un juge particulier (rideaux, tringle…) ne sert plus
   qu'à comprendre un défaut, jamais à déclarer un progrès. Le juge lui-même est contrôlé : sur des paires avant / après dont on
   connaît le verdict de NT, il doit pencher du même côté.
2. **UNE SEULE CHAÎNE** : seul compte ce que fait la chaîne d'Atelya de bout en bout (`outils/atelya/de_l_ecran_au_film.py`,
   lancée pour tous les logements par `pc/semaine/chaine_des_logements.sh`). Plus de maquette assemblée par un script de
   vérification. Un réglage gardé devient le défaut ; un essai écarté est retiré du code (pas d'interrupteur qui traîne).
3. **UNE SEULE LISTE** : `docs/projet/CHANTIERS.md`, classée par gain attendu sur la note. Tout « reste », tout défaut vu, toute
   idée y entre en UNE ligne, dans le même tour ; plus de restes écrits en prose. On travaille le haut de la liste. **Règle
   d'arrêt : un chantier qui n'a pas fait monter la note en 2 jours est arrêté et noté.**
4. **LA CIBLE = LA NOUVELLE CHAÎNE (décision de NT, 6/12/2026 ; remplace la cible du 4/12 ; ses mots et le détail :
   `docs/projet/memoire/nouvelle-chaine-2026-12-06.md`)** : Atelya fait SEUL et JUSTE la STRUCTURE = tout ce qui n'est pas
   meuble (dimensions, murs et leur couleur, fenêtres et portes-fenêtres : sorte, place, taille ; rideaux ; parquet, son SENS,
   sa couleur ; plinthes ; moulures ; habillage des murs), puis pose des **MEUBLES DE BASE** (bonne sorte, bonne place, bonnes
   dimensions : « mâcher le travail »). **Les VRAIS meubles sont posés À LA MAIN par NT et les siens**, dans une nouvelle étape
   dans Blender (« l'atelier des meubles »), puis viennent Unreal, le film, et une nouvelle vérification humaine du film.
   Donc : ne plus passer de temps sur la RESSEMBLANCE des meubles (forme, couleur, meuble fabriqué d'après la photo) ; le
   temps va à la structure, à la présence et à la place des meubles, et aux OUTILS HUMAINS, qui doivent être INTUITIFS (NT :
   Blender nu est pour les spécialistes ; cela vaut pour toutes les étapes de vérification, l'écran du plan compris). La
   règle 22 (zéro collision) reste entière ; la règle 21 et « NT ne choisit rien » ne valent plus que pour la structure.
   **ORDRE décidé avec NT (6/12 au soir) : LA BASE D'ABORD** (murs, sols, fenêtres et leurs mesures, rideaux, vues ; et, NT le 7/12
   au soir, « c'est une base je pense » : LA PLACE DES APPAREILS des photos, chantier 11, limité à 2 jours), jugée
   VIDE (la maquette sans meubles à côté de chaque photo : `note_d_ensemble.py base <essai>`) et PAR NT ; les meubles et
   l'atelier ne commencent qu'ensuite. Pas de vérification humaine séparée de la base : elle se corrige dans l'atelier.
   **Quand NT dit « discutons », on discute : proposer, attendre son « vas-y », puis agir.**
   **10/12/2026 (NT) : PLUS AUCUN MEUBLE PAR DÉFAUT** (« fais juste les bases, et celles-ci doivent être bien faites ») : la
   chaîne ne pose que le bâti (cuisine, sanitaires, cheminées, radiateurs), la note ne juge que la base (juge 0.7.0).
   **10/12/2026 AU SOIR (NT) : « arrête de meubler, aussi dans la salle de bain, les cuisines ; la base, qui est sol, mur,
   plafond, fenêtre, porte »**, puis « je rajouterais à cela les cheminées, que tu peux laisser » : plus de cuisine, de
   sanitaires ni de radiateur ; seuls murets, rosaces et cheminées (`moteur/bati.est_de_la_base`), rideaux gardés avec les
   fenêtres ; juge 0.8.1 = cheminées, ouvertures, sol, murs.
   **12/12/2026 (NT, après son regard sur la base : « dans l'ensemble, c'est très bien et je suis très content ») :**
   les PLACARDS BÂTIS et les PORTES DE PLACARD entrent dans la base, « mais à condition que ça soit bien maîtrisé » ;
   une construction EXCEPTIONNELLE (le volume bleu d'app-001) ne s'apprend pas à Atelya : « ça sera à nous de le faire
   après, nous-mêmes » (détail et ses cinq défauts : `docs/projet/memoire/nouvelle-chaine-2026-12-06.md`).
   **LA RÈGLE DE NT POUR LA BASE (18/12/2026) : elle est finie quand les dimensions sont justes, que la bonne SORTE de matière est au bon endroit (parquet où il y a du parquet, carrelage ou faïence où il y en a) et que fenêtres et portes sont à leur place, à peu près de leur forme ; la teinte exacte, le motif précis et la clarté des murs ne comptent pas pour lui (ses mots : « tant que la place et les placements sont respectés »). Le juge est plus sévère : ses points de couleur et de clarté ne sont plus des défauts de la base. Le 18/12, NT juge la base FINIE POUR L'ATELIER, et choisit l'atelier des meubles en PANNEAU DANS BLENDER, PAR ÉTAPES (première version simple sur un logement, qu'il essaie, puis améliorée).**
5. **BLENDER SEUL ATELIER** (§ 00). Le film Unreal reviendra quand NT le dira ; depuis le 6/12, Claude le lui proposera
   quand un premier logement aura été fini À LA MAIN dans l'atelier des meubles et jugé bon par NT.
   **14/12/2026 (NT) : Claude DIT de lui-même à NT quand il juge l'étape « maquette Blender » bonne pour passer à Unreal**
   (« il faudrait que tu me dises […] quand tu penses que la maquette Blender est bien et qu'on peut passer sur du Unreal ») :
   son avis, ses raisons, ce qui manque encore ; NT décide, et aucun tournage ne part sans son « vas-y ».
   Le même jour, NT a refusé un court film d'essai (« on finit d'abord cette étape bien Blender ») : ne plus proposer de
   tournage, même un essai, avant que la maquette soit finie.
6. **EXAMEN** sur un logement jamais vu (app-007, puis 008, puis 009, fermés jusque-là) seulement quand la note d'ensemble
   existe et que la chaîne est unique ; sa note est la seule vraie note. Ne rien régler dessus.
7. **AVEC NT** : il décide du QUOI (cible, dépenses, accords) ; Claude du COMMENT. Une idée de méthode de NT est un ESSAI
   MESURÉ, pas un ordre : dire non, chiffre à l'appui, AVANT de la faire si elle paraît mauvaise. **Un point par semaine** (la
   note, trois images, les décisions à prendre), au lieu d'une validation par étape. En semaine : journal court
   (`docs/projet/semaine/journal.md`).
8. **CE QUI DEMANDE TOUJOURS L'ACCORD ÉCRIT DE NT** : toute dépense, tout compte, toute clé (dont l'API de Claude pour lire plans
   et photos sans Claude dans la conversation : proposé le 4/12, PAS encore accordé), toute installation qui modifie Windows ou
   Python, tout envoi de photo hors du PC, la fusion dans `main`, tout ce qui touche l'associé. Téléchargements : accord 4 de la
   semaine (`docs/projet/memoire/semaine-autonome-2026-12.md`).
9. **MÉMOIRE** : ce fichier reste court (règles + état). Ne plus y ajouter de récit : l'état actuel va au § 5 (remplacé, pas
   allongé), le détail dans le fichier du sujet (§ 10), le travail dans CHANTIERS.md.
10. **CHEF DE PROJET QUI DISCUTE (NT, 16/12/2026, en passant à Claude Desktop)** : « j'aimerais vraiment plus discuter avec
   lui pour prendre des décisions et vraiment avoir cette direction chef de projet dans lequel on discute de tous les angles
   d'attaque ». Avant tout chantier ou changement de direction : 2 à 4 angles d'attaque (gain, coût, risque), une
   recommandation, puis la décision de NT ; le « comment » technique reste à Claude. Prime sur le point 7 et sur la
   délégation du 4/12 pour la DIRECTION. Détail : `docs/projet/REPRISE-CLAUDE-DESKTOP.md`.

## 00. EN VIGUEUR DEPUIS LE 3/12/2026 ET PRIME SUR LE § 0 ET LES RÈGLES 23 ET 25 : LA MAQUETTE BLENDER D'ABORD, PLUS DE FILM

NT, 3/12/2026 (redit après plusieurs oublis) : « ça ne sert à rien de lancer un film si le modèle 3D Blender n'est pas fini. Il
faut qu'on se base sur le modèle 3D pour l'instant, voir si les placements sont bien, les textures sont bonnes avant de lancer
un film. » Donc, TANT QUE NT NE DIT PAS QUE LA MAQUETTE EST FINIE :
- **AUCUN tournage Unreal** (ni film, ni vues du film, ni « confirmation dans le film »). Ne pas en proposer.
- **Places ET textures se jugent dans Blender** : chaîne d'Atelya jusqu'aux meubles puis planches « photo | maquette d'avant |
  maquette du jour » de toutes les photos (`pc/semaine/maquettes_du_jour.sh`, `planches_deux_essais.sh`, `planches_avant_apres.py`).
- **Ce qui n'existe que dans Unreal doit être porté dans la maquette Blender** pour pouvoir y être jugé (ex. la VUE PAR LES
  FENÊTRES : ses toiles sont peintes d'après les photos sans Unreal, mais n'étaient posées que dans la scène Unreal). Avant tout
  changement de méthode, se demander : « qu'est-ce qui manquera alors à ce que je regarde ? »
  Précision de NT (3/12/2026) : ce n'est pas une priorité à part, c'est une partie normale du LOGEMENT : quand Atelya fait un
  logement, sa maquette Blender doit déjà avoir tout ce que le film aura (vue par les fenêtres comprise).
- Le produit reste la cinématique et la visite (§ 0) : le film reviendra quand la maquette sera jugée finie par NT.

## 0. À RELIRE À CHAQUE MESSAGE : LE PRODUIT EST LA VISITE 3D ET LA CINÉMATIQUE, PAS DES PHOTOS

**Règle écrite à la demande de NT le 18/11/2026** (« qu'on sache bien que ça soit de la visite 3D et des cinématiques, et qu'on
arrête, vu que ça fait plusieurs fois, sur plusieurs discussions, que tu essayes de te concentrer que sur des photos »).

- **Ce qu'Atelya livre** : une CINÉMATIQUE (un film du logement) et une VISITE LIBRE en 3D, en temps réel, dans Unreal. **Aucune
  image fixe n'est un livrable.** Blender est l'atelier qui construit et exporte ; ses images fixes ne sont pas le produit.
- **Les photos du client ne sont qu'un MODÈLE** : elles servent à reconnaître les sols, les meubles, les couleurs, et à comparer.
  Elles ne sont jamais le but. Ne pas chercher à « refaire la photo ».
- (SUSPENDU par le § 00 depuis le 3/12/2026 : la maquette Blender d'abord.) **Tout progrès se juge dans le film ou la visite** : sur des images du film Unreal (prises, pour comparer, depuis la place des
  photos du client), et en mouvement. Pas sur des rendus fixes de Blender. Un chiffre ou une image fixe qui progresse sans que
  le film change n'est pas un progrès.
- **Tout ce qu'on fabrique doit tenir quand la caméra bouge** : vu de près, de loin, sous tous les angles. Des matières « à plat »
  (pas de lumière ni de reflet peints dedans : la lumière vient du moteur), de vraies images qui passent dans Unreal, des objets
  complets (pas seulement la face vue sur la photo).
- **Avant de proposer ou de commencer un travail**, se poser la question : « est-ce que cela se verra dans le film ou dans la
  visite ? » Si cela ne sert qu'à une image fixe, ne pas le faire et le dire à NT.
- **Dans les messages à NT**, parler du film et de la visite ; ne pas décrire le produit avec des mots de photographie.

(Rappels : recadrage de NT du 10/11/2026, fin du § 1 ; le 18/11/2026, une journée entière sur les parquets a été jugée sur des
images fixes de Blender, sans regarder une seule fois le résultat dans Unreal.)

---

## 1. Qui, quoi, pourquoi

- **NT** (GitHub `nniffle05-del`) = associé 2. Il construit le moteur 3D **Atelya**. Il n'est **pas
  informaticien**.
- **Associé 1** (GitHub `gabysmon2005`) = plateforme interne, site, dashboard. Il travaille dans **son
  propre projet Claude**, séparé. **Ne jamais toucher à sa partie** (son code, son site, son dépôt), même
  pour « aider ». Si un jour il faut adapter son site : accord de l'associé, puis son dépôt ajouté
  exprès, puis branche relue. C'est l'écran de vérification d'Atelya qui s'adapte au site, pas l'inverse.
- **Atelya** = le LOGICIEL COMPLET (nom décidé par NT le 24/10/2026), une seule offre client. Briques :
  lecteur de plans (le U-Net entraîné, « le coloriage »), traducteur coloriage → `logement.json`, échelle,
  doutes, écran de vérification, 3D + rendu Blender, plan 2D propre ; plus tard brique photos,
  bibliothèques de matières et de meubles.
- **Objectif** : un logiciel AUTONOME, sans LLM dedans, qui lit un plan d'appartement et modélise le
  logement dans Blender. Claude = copilote de développement, jamais un composant du logiciel. Le client
  dépose juste son plan (+ 5-6 photos de pièces, max 10) → lecture AUTOMATIQUE → vérification humaine
  ~2 min → 3D. NT veut une lecture PERFORMANTE AVANT les premiers clients.
  **Changement du 08/11/2026** : au lancement, la LECTURE est faite par Claude via l'API ; l'autonomie complète (sans LLM)
  reste le but à terme (voir § 5 et `docs/projet/memoire/plan-lancement-lecture-claude.md`).
  **Décision du 16/11/2026** : pareil pour les PHOTOS. Claude lit le plan ET les photos au lancement ; il est le « professeur »
  jusqu'à la version finale et indépendante d'Atelya (chaque lecture est gardée : ce seront ses leçons). La géométrie reste à Atelya.
- **But commun (NT, 01/11/2026)** : tout optimiser globalement pour rendre Atelya très performant et
  **vendable**, une vraie solution sur le marché. Juger chaque étape sur les **vrais plans**, pas
  seulement sur les plans fabriqués. Toujours choisir ce qui sert le plus ce but.
- Décisions de fond (22/10/2026) : le **plan coté fait foi**, les photos servent de contrôle et
  d'habillage (pas de photogrammétrie) ; **Blender d'abord**, Unreal plus tard ; format intermédiaire JSON
  avec statut mesuré / estimé / ajouté. NT travaillera **en France** : ne pas biaiser le moteur vers les
  plans suisses.
- **PRODUIT (recadrage NT du 10/11/2026, PRIME sur tout le reste)** : le cœur d'Atelya est le TEMPS RÉEL : une
  CINÉMATIQUE pour le client et une VISITE LIBRE du logement. AUCUNE photo fixe à produire : le client a déjà ses
  photos (elles servent seulement à Atelya pour reconnaître sols, meubles, couleurs). Moteur visé : Unreal Engine 5
  (Lumen, Sequencer) ; Blender = atelier automatique qui construit et exporte. Ne plus investir dans ce qui ne sert
  qu'aux images fixes Cycles. (Avant, 01/11 : « photos fixes d'annonce → Blender Cycles » — ABANDONNÉ.) Visite web
  séparée REPORTÉE « bien plus tard » : ne pas la reproposer.

## 2. Règles de NT (toutes obligatoires)

1. **Français**, simple. NT n'est pas informaticien : expliquer **chaque terme technique** en une phrase
   avec un exemple tiré des appartements, et toujours dire **POURQUOI** on fait une étape avant le comment.
2. **Une étape à la fois**, et **attendre sa validation** avant de passer à la suivante. Distinguer les
   faits (vérifiés) des hypothèses.
3. **AUCUNE installation sans accord écrit de NT** (logiciel, bibliothèque Python, `uv add`, `pip`,
   `winget`, pilote, extension, modèle téléchargé…). Donner la liste exacte, la taille et la licence, puis
   attendre son « oui ». Pas non plus de création de dépôt ou de dossiers importants sans accord.
4. **Copier / lancer du code venu de l'extérieur** sur le Mac exige un accord écrit (« vas-y »). Un clic
   sur une carte ne suffit pas, il faut un message écrit.
5. **Entraînements longs** : surveiller **toutes les 30 min** (lire les journaux : perte, « nan », lots
   sautés, IoU anciens/photos, `code=1`, `Traceback`) et **arrêter/corriger tôt** si ça dérive, au lieu
   d'attendre la fin. (Cause : l'essai 7 a dérivé à la 50e minute et a tourné 2 h pour rien.) Ne pas
   déranger NT si tout va bien. Rappeler à NT la page en direct (`en_direct.py`) avant chaque long calcul.
6. **Plantage** (calcul, mesure, script) : **reprendre la main IMMÉDIATEMENT et corriger, sans attendre
   que NT le demande** (accord permanent pour corriger puis relancer l'étape plantée), dans le respect des
   autres règles (pas d'installation sans accord ; Mac = « vas-y » écrit). Les scripts `.ps1` doivent
   **s'arrêter au premier code ≠ 0** avec une ligne claire « PLANTÉ … ». Ne jamais se fier au silence
   d'une veille : vérifier soi-même.
7. **Méthode d'essai** : d'abord plusieurs **petits essais de 20-30 min** pour comparer les réglages,
   puis UN seul long essai. La durée se fixe en minutes (`--minutes`), pas en pas.
8. **Règle de mise en service d'un modèle** : le modèle en service reste tant qu'un nouveau ne fait pas
   **mieux sans recul** : ≤ 0,5 point de recul sur les bancs anciens et photos, **0 erreur d'échelle
   > 3 %**, pas plus d'erreurs silencieuses graves (A1). Sinon on le garde « en réserve ».
9. **Note honnête /100** à chaque fin d'étape : séparer « prêt client », « plans fabriqués » et « vrais
   plans » ; dire ce qui tire la note vers le bas et ce qui la ferait monter. Ne pas enjoliver.
10. **Fin d'étape** : proposer d'ouvrir une **nouvelle conversation** pour l'étape suivante (voir § 8 pour
    la liste complète de fin d'étape).
11. **Feuille de route** : chaque élément fini (12 cas, A1-A6, P1-P8, R1-R5) doit être marqué « fait » sur
    la Feuille de route, visible par NT.
12. **Carte de l'associé** : la tenir à jour à chaque fin d'étape (même lien). **Ne plus ajouter d'entrée
    à `suivi.json`** (dépôt `suivi-moteur`, règle caduque depuis le 02/11/2026).
13. **Sauvegarde** après chaque étape : le code sur GitHub (`nniffle05-del/atelya`), les modèles `.pt`
    sauvegardés aussi (voir § 6).
14. **Gros calculs = sur le PC** (RTX 2070) : bancs de notation, coloriages, entraînements. Le code léger
    peut s'écrire ailleurs.
15. **Les 13 vrais plans français = EXAMEN UNIQUEMENT. Ne JAMAIS entraîner dessus**, ni s'en servir pour
    régler un seuil à la main. Plus tard, ~50 vrais plans de plus (corrigés brouillon par Claude + validés
    par NT à l'écran de vérification) pourront servir à l'entraînement ; les 13 restent l'examen.
16. **Test sur 10-20 vrais plans** : NT dit « on le fera le moment venu ». Ne pas insister.
17. **Données personnelles** : retirer adresses et noms des plans (RGPD). Aucune donnée privée (e-mail,
    chemins perso) dans ce qui est partagé avec l'associé.
18. **Fil « Lire les plans sans cotes »** arrêté par NT le 24/10 : ne pas le reprendre sans son accord
    (travail gardé dans `moteur-sans-cotes/travail-interrompu.diff` du dossier partagé). Les étapes
    6-10 et 6-11 ont depuis repris l'idée avec son accord.
19. Ameublement : le type de pièce n'impose pas les meubles (maisons atypiques). Le type est une
    proposition, modifiable à l'écran de vérification.
20. Rendu : lumière fidèle à la réalité (moment flatteur oui, soleil inventé non).
21. **Réglages PAR DÉFAUT** (NT, 10/11/2026) : « si à chaque fois tu dois passer par une correction, ce n'est pas correct ».
    Une correction faite à la main une fois (option, réglage, retouche d'un logement) devient le comportement par défaut
    d'Atelya, ou un chantier pour l'automatiser ; le bon résultat doit sortir SEUL de la chaîne, sans option à ajouter.

22. **Zéro collision, et « le même que sur la photo »** (NT, 16/11/2026) : dans une maquette, aucun meuble n'entre dans un mur ni
    dans un autre objet (« ça tu devrais le savoir ») : le mesurer sur TOUS les logements avant de montrer des images. Le but de la
    maquette : que chaque meuble, chaque plinthe, chaque mur, chaque rideau soit le même que sur la photo du client ; juger chaque
    progrès objet par objet, photo contre maquette. (État mesuré le 16/11 et voies possibles : fin de `produit-livre-client.md`.)

23. **Le produit est la visite 3D et la cinématique, pas des photos** (NT, 18/11/2026) : voir le § 0, à relire à chaque message.
    Juger dans le film Unreal, jamais sur les seules images fixes de Blender.

24. **Quand NT pose un problème, proposer le MEILLEUR MOYEN** (NT, 18/11/2026 : « je n'ai pas forcément la meilleure solution. À
    toi de réfléchir pour me donner les meilleurs moyens ») : le moyen le plus court et le plus GÉNÉRAL, qui vaut pour tous les
    logements (« à grande échelle »), pas une recette par motif, par pièce ou par logement ; le dire même si cela contredit le
    plan de la veille.

25. (REMPLACÉE par le § 00 depuis le 3/12/2026 : places ET textures dans Blender, aucun film.) **Les PLACES se regardent dans Blender, l'ASPECT se juge dans le film** (accord de NT, 28/11/2026 : « Si tu considères que
    c'est plus optimal alors oui » ; il attendait 3 heures de tournage Unreal pour voir un lit déplacé). Places et formes (meuble
    déplacé, tourné, retiré ; fenêtre agrandie ; appareil d'une photo dans un meuble) : une image de Blender depuis la place de la
    photo, à chaque changement, en quelques minutes (`pc/verification/planches_avant_apres.py`), montrée à NT. Aspect (sols,
    couleurs, lumière, rideaux, vue par les fenêtres) : toujours dans le film Unreal. **Le film ne se refait que si quelque chose
    PEUT changer entre Blender et Unreal** (précision de NT, 28/11/2026, soir : « s'il peut y avoir des changements entre le
    passage de Blender et Unreal, oui, il y a un intérêt. Si rien ne change, pas besoin de refaire le film ») : une étape qui ne
    touche qu'aux places se valide sur la planche Blender, SANS tournage ; un tournage reste nécessaire dès que l'aspect change,
    ou qu'une sorte d'objet, une matière ou un passage vers Unreal est nouveau. C'est un assouplissement voulu du § 0 et de la
    règle 23, limité aux places : ne jamais conclure sur l'aspect d'après Blender. Rien dans Blender pendant un tournage Unreal.

## 3. Licences (vendre Atelya exige des licences commerciales)

- **INTERDITS** : CubiCasa5k, CVC-FP, RPLAN (recherche seulement ; NT pense que l'entraînement n'est pas
  commercial → on lui a conseillé de demander l'accord des auteurs), **Ultralytics YOLO (AGPL)**,
  **PyMuPDF (AGPL)**, AlbumentationsX (AGPL), 3D-FRONT / Structured3D / ZInD (non commerciaux), poids
  CC BY-NC (Raster2Seq, MASt3R…), Hunyuan3D-2 (exclut l'UE). **Aspiration d'annonces REFUSÉE.**
- **OK** : Swiss Dwellings (CC BY 4.0), DINOv2 (Apache 2.0, code réécrit dans `oeil.py`, seuls les poids
  téléchargés), PyTorch (BSD), OpenCV, RapidOCR + onnxruntime (Apache/MIT), pydantic, Pillow, Kornia
  (Apache), SAM 2 (Apache), pypdfium2 (Apache/BSD) ou pdfplumber (MIT) pour les PDF, ezdxf (MIT),
  IfcOpenShell (LGPL), matières/meubles CC0 (ambientCG, Poly Haven), polices libres (`moteur/polices/`).
- **À faire vérifier** : ResPlan (CC BY 4.0 mais annonces aspirées → avis juridique).
- **Meubles 3D (lus le 08/11/2026, envoyés par NT)** : ABO, Amazon Berkeley Objects = OK (CC BY 4.0, texte de la licence lu,
  aucune clause ajoutée ; ~7 900 meubles réels en glTF avec textures PBR 4K ; 154 Go en tout ; créditer « Amazon.com », ne pas
  utiliser les marques ; préférer la source officielle au réenvoi `codepawl/abo-glb`, qui ne cite pas sa source). Sand3D =
  code Apache 2.0, objets CC BY 4.0 ; le lot `sand3d-objaverse` garde la licence d'origine de chaque objet (`source_license`,
  `attribution`) : filtrer objet par objet et lire la section Licence avant tout téléchargement. Téléchargement = accord NT.
- **OWLv2 (Google, détecteur d'objets « on lui dit quoi chercher »), lu le 10/11/2026** : OK commercial. README officiel
  `scenic/projects/owl_vit` § License : « Both the code and the model checkpoints are licensed under the Apache 2.0 license » ;
  fichier LICENSE de scenic lu en entier = Apache 2.0 standard (+ BSD pour `projects/must3r/utils/colmap_lib`, non utilisé).
  Fiche Hugging Face `google/owlv2-base-patch16-ensemble` : apache-2.0 (« intended use : research » = souhait, pas une clause).
  Entraîné sur COCO/LVIS/Objects365/VG/WebLI : même règle que DINOv2 et SAM 2 (c'est la licence des POIDS qui compte).
  Tailles : base B/16 `model.safetensors` 619,92 Mo ; large L/14 1 750,52 Mo ; + `vocab.json` 1,06 Mo, `merges.txt` 0,52 Mo.
  Route sans installation : code réécrit dans Atelya (comme `oeil.py`), poids lus à la main (safetensors), pas de `transformers`.
  Téléchargement = accord écrit NT.
- **MoGe-2 (Microsoft, profondeur en mètres d'une seule photo), lu le 14/11/2026** : OK commercial. Fichier LICENSE du dépôt lu en entier = MIT
  (+ Apache 2.0 pour la partie DINOv2) ; poids `Ruicheng/moge-2-vitb-normal` MIT, 419 Mo, téléchargés avec l'accord écrit de NT dans
  `..\atelya\modeles-externes\moge-2-vitb-normal`. Réécrit dans `moteur/moge.py`, aucune installation. Sert aux essais « caméras des photos
  calées seules » (pas encore en service).
- **UNREAL ENGINE 5 — CLUF lu EN ENTIER le 10/11/2026** (PDF de la page officielle fourni par NT, 44 p., rangé dans
  `..\atelya\licences\unreal-engine-eula-2026-11-10.pdf` ; sites d'Epic bloqués aux robots). Utilisable commercialement :
  (a) CINÉMATIQUE = « rendered video files » = Non-Engine Product (§4.a.i) : AUCUNE redevance, à quiconque ; (b) VISITE
  interactive vendue et diffusée au public (fichier ou streaming : « make its functionality available on a network » =
  Distribute) = très probablement « Royalty Product » (§4.b) : 5 % du revenu directement généré, mais RIEN sur le 1er million $
  de chaque produit (addendum §4(b)(ii)) ni sur un trimestre < 10 000 $ ; formulaire unrealengine.com/release AVANT diffusion
  payante ; (c) postes (« seats ») pour le reste SAUF exception indie : société + groupe < 1 000 000 $ de revenu brut sur 12 mois,
  levées de fonds COMPRISES (§6.b.i) ; prix des postes absent du CLUF ; (d) INTERDIT de mêler au produit Unreal du code ou contenu
  GPL, LGPL (sauf lien dynamique), CC BY-SA (§6.c) : Blender (GPL) reste un OUTIL à part, ses exports sont à nous ; ABO CC BY 4.0 et
  CC0 OK ; IfcOpenShell (LGPL) seulement en lien dynamique ; (e) mentions obligatoires au générique si le produit en a (§7.a) ;
  (f) pas de location d'Unreal lui-même (§6.e) ; contrat avec Epic Games Commerce GmbH, droit de New York, renonciation aux actions
  de groupe (opt-out possible 30 jours après acceptation). ZONES GRISES à faire confirmer (Epic ou juriste) : chaque visite = un
  produit distinct ? visite payée par l'agence puis montrée gratuitement aux acheteurs = revenu « direct » (§4.a.ii) ?
- **CLUF UNREAL DU 10/12/2026 (sorti avec UE 5.9) : PAS ENCORE LU** (pages d'Epic fermées aux robots : NT doit fournir le PDF).
  D'après la presse seulement : seuil de revenu de la société porté à 10 M$ pour se passer de postes, films et images sans poste ;
  rien de dit sur la redevance de 5 % de la visite. Ne vaut qu'à partir de la 5.9 ; notre 5.8.4 reste sous le CLUF lu le 10/11.
  À lire en entier avant de s'y fier ; détail et ce que 5.9 apporterait : `docs/projet/memoire/unreal-5-9-2026-12-11.md`.
- **OUTILS DE DÉVELOPPEMENT pour Unreal (accord écrit NT « Oui je suis d'accord », 11/11/2026), jamais dans le produit** :
  Node.js 26.13.0 LTS PORTABLE (MIT ; zip nodejs.org, SHA256 vérifié ; `D:\Atelya-Unreal\outils\node`, 112 Mo, sans droits
  administrateur ni changement de Windows) ; MCP `@runreal/unreal-mcp` 0.1.4 (MIT, fichier LICENSE lu ; 97 modules npm, tous
  MIT / MIT-0 / ISC / BSD, 21 Mo, `D:\Atelya-Unreal\outils\mcp-unreal`), déclaré dans `.mcp.json` du dépôt (non suivi par Git) ;
  il pilote l'éditeur Unreal OUVERT via la « Remote Execution » Python (127.0.0.1 seulement, réglée dans le projet).
- **OUTIL D'ESSAI ComfyUI + TRELLIS.2 (accord écrit NT « Ok », 16/11/2026), jamais dans le produit** : `D:\Atelya-Essais\comfyui` (10,9 Go
  téléchargés, vérifiés par SHA256 ; liste exacte au § 9 de `docs/projet/memoire/etude-meubles-d-apres-photo.md`). ComfyUI = GPL-3 (outil à part,
  comme Blender) ; TRELLIS.2 = MIT ; œil DINOv3 = licence Meta (lue en entier) ; BiRefNet = MIT. Tourne en local (127.0.0.1), rien ne sort du PC.
- **GeoCalib (ETH Zurich, zoom et verticale d'une photo), lu le 15/11/2026** : OK commercial. `LICENSE` = Apache 2.0 et `LICENSE-WEIGHTS` = CC BY 4.0,
  comparés mot à mot aux textes officiels (seul ajout : « Copyright 2024 ETH Zurich ») ; README : code Apache 2.0, poids `geocalib-pinhole` et
  `geocalib-distorted` CC BY 4.0 (créditer). Poids 116 Mo chacun. PAS téléchargé (gain mesuré faible, voir § 5). Téléchargement = accord écrit NT.
- **Depth Anything 3 (ByteDance, place et zoom des appareils d'un LOT de photos), lu le 14/11/2026** : code Apache 2.0 (`LICENSE` comparé mot à mot au
  texte officiel ; « Copyright 2025 The Depth Anything 3 Team » ; ni NOTICE ni licence de poids à part). Poids OK : `depth-anything/DA3-BASE` Apache 2.0,
  541 Mo, et `DA3-SMALL` Apache 2.0, 137 Mo. **INTERDITS : `DA3-LARGE`, `DA3-GIANT`, `DA3NESTED-*` (CC BY-NC).** `DA3-BASE` téléchargé le 14/11/2026 avec
  l'accord écrit de NT (« Oui ») dans `..\atelya\modeles-externes\da3-base` (SHA256 e01067dc…bdae78b5, identique à celui de l'éditeur) ; réécrit dans
  `moteur/da3.py`, aucune installation. `DA3-SMALL` non téléchargé.
- **MapAnything (Meta), lu le 14/11/2026** : code Apache 2.0 ; poids `facebook/map-anything-apache` Apache 2.0, 4,9 Go (OK) ; `facebook/map-anything` CC BY-NC
  (INTERDIT). Variante « apache » téléchargée le 14/11/2026 avec l'accord écrit de NT (« oui pour tout tant que c'est le meilleur pour Atelya », puis
  « continue ») dans `..\atelya\modeles-externes\map-anything-apache` (4 914 062 480 octets, SHA256 fa06c0fd…b9fd5201, identique à celui de l'éditeur). Sa
  bibliothèque UniCeption (dépôt `castacks/UniCeption`) : BSD 3 clauses, texte lu (créditer « AirLab Stacks »). Aucune installation : réécriture. Mesuré sans gain puis SUPPRIMÉ du PC le 14/11/2026 à la demande de NT ; re-télécharger = nouvel accord écrit. **VGGT (Meta)** : licence particulière, point de contrôle commercial derrière un formulaire → non retenu.
- **Fabriquer un meuble 3D d'après sa photo (étude du 16/11/2026, RIEN téléchargé ; détail et liens : `docs/projet/memoire/etude-meubles-d-apres-photo.md`)**.
  Lu par un agent de recherche, relu en partie par la session (TRELLIS.2 : MIT mot à mot ; nvdiffrast : non commercial ; Stability Community
  License : gratuit sous 1 M$ de revenu, inscription obligatoire ; licence SAM : lue EN ENTIER le 16/11 au soir, voir plus bas). **Dépendances à relire avant tout essai.**
  Candidats : SAM 3D Objects (Meta, « SAM License » sans clause non commerciale ni territoriale d'après l'agent ; 32 Go de carte, Linux ; poids sur
  demande) ; TRELLIS.2 (Microsoft, MIT ; 24 Go ; son export officiel passe par nvdiffrast = NON COMMERCIAL → autre chemin d'export obligatoire) ;
  SPAR3D / Stable Fast 3D (Stability, 6-7 Go : les seuls sous 8 Go). **INTERDITS ou écartés** : Hunyuan3D 2.x (licence hors UE), Pixal3D (téléchargement
  fermé à l'UE : avis juridique), InstantMesh (Zero123++ CC BY-NC), PartPacker et Amodal3R (non commerciaux), nvdiffrast dans le produit. Services
  payants : Tripo (0,30 $ ; droit de Hong Kong), Meshy (≈ 0,57 € ; entraîne sur les images envoyées par défaut), Rodin (réutilise entrées et sorties).
  Tout essai = accord écrit de NT (compte, dépense, envoi de photos hors du PC : RGPD).
- **Meubles « le même que sur la photo », solutions GRATUITES (étude du 16/11/2026 au soir, six recherches + rapport ; RIEN téléchargé ; rapport :
  `docs/projet/memoire/etude-meubles-gratuits-2026-11-16.md`, notes et citations : `docs/projet/etapes/etude-meubles-gratuits-notes-2026-11-16/`,
  textes de licences datés : `..\atelya\licences\`)**. LUS EN ENTIER PAR LA SESSION : **SAM License** (Meta, 19/11/2025, celle de SAM 3D Objects) et
  **DINOv3 License** (Meta, 19/08/2025, nécessaire à TRELLIS.2) = usage commercial permis, Europe comprise (contractant Meta Platforms Ireland),
  sorties non revendiquées ; obligations : garantir Meta contre les réclamations de tiers (§ 5.b), droit de Californie, redistribution sous la même
  licence, pas d'usage militaire, **Meta peut modifier le texte avec effet immédiat (§ 8)** → avis d'un juriste avant la production. Aussi lus :
  TripoSG = MIT (sa fiche demande PLUS de 8 Go), Infinigen = BSD 3 clauses, SAM 2 = Apache 2.0, Grounding DINO (code) = Apache 2.0, VGGT : seul le
  point de contrôle `VGGT-1B-Commercial` est commercial, sur formulaire. **Pixal3D** : fiche officielle `license: mit` ET
  `extra_gated_eu_disallowed: true` → reste écarté. **DA3-LARGE-1.1** : fiche Hugging Face « Apache 2.0 », tableau officiel GitHub « CC BY-NC 4.0 » →
  reste INTERDIT tant que l'éditeur n'a pas confirmé par écrit. Lus par les agents seulement (à relire avant usage) : pièges de SAM 3D Objects
  (peau par nvdiffrast par défaut → imposer PyTorch3D ; paquet `smplx` et dossier « non_commercial » de Kaolin à ne pas charger ; poids sur formulaire
  nominatif), TRELLIS.2 propre seulement par les nœuds natifs de ComfyUI (GPL : outil à part ; retirer Pixal3D de son enchaînement), détoureurs RMBG de
  BRIA non commerciaux, accessoires de TripoSG à retirer (RMBG-1.4, `diso` CC BY-NC, pymeshlab GPL), FreeSplatter « pas pour l'UE », programmes de
  gaussiennes sous licence Inria / DUSt3R / MASt3R / VGGT-Omega / FLUX.1 Fill et Kontext / pix2gestalt non commerciaux, Kaggle réservé à l'usage
  personnel. Briques libres utilisables : Open3D, xatlas, trimesh (MIT), gsplat (Apache), LaMa (Apache), BiRefNet (MIT), Marigold. Catalogues : seul
  ABO est un « modèle exact » licite et gratuit ; IKEA, enseignes, BIMobject, pCon, 3D Warehouse (comme catalogue) = non sans autorisation écrite ;
  Objaverse (CC BY / CC0 à trier objet par objet), Poly Haven (CC0, 85 meubles). Tout téléchargement, compte, formulaire, location = accord écrit de NT.
- **3D Warehouse (SketchUp, Trimble), lu le 18/12/2026 par Claude** (conditions d'utilisation v2.0 du 30/09/2026 : PDF envoyé par NT,
  `..\atelya\licences\3d-warehouse-conditions-2026-09-30.pdf` ; licence des modèles du 18/03/2015 lue sur le site, résumé daté :
  `..\atelya\licences\3d-warehouse-licence-des-modeles-lue-2026-12-18.md`) : un modèle téléchargé À LA MAIN peut entrer dans un
  livrable vendu à un client (« Combined Work », contenu substantiel en plus) ; INTERDITS : tout téléchargement par robot ou programme
  (§ 2.6 c), le modèle vendu seul, l'agrégation pour redistribuer ou une réserve qui concurrence 3D Warehouse (réutiliser d'un client
  à l'autre = avis d'un juriste) ; compte obligatoire (à créer par NT). **DÉCISION DE NT (18/12, 19 h 27)** : « recherche poussée » À LA MAIN
  ACCORDÉE (bouton qui ouvre la recherche, NT télécharge lui-même avec son compte, bouton d'import), et le meuble importé RESTE dans
  une réserve privée « Mes meubles » pour les logements suivants (`..\atelya\bibliotheque\mes-meubles\`, jamais sur GitHub ni
  partagée hors des maquettes livrées, trace de chaque modèle : nom, auteur, page, date, logements). La licence permet l'usage dans un
  travail livré et un nombre raisonnable de copies ; elle interdit le modèle seul, l'agrégation pour redistribuer, un service
  concurrent. NT prévenu : avis d'un juriste conseillé sur la réserve d'un client à l'autre avant la vente (CHANTIERS 106).
- Toute nouvelle bibliothèque ou donnée : **lire sa licence** (le fichier, pas un résumé) avant de la
  proposer à NT. Détail : `docs/projet/memoire/audit-technologique-2026-10-31.md`.

## 4. Machines et chemins

### PC Windows 11 portable (la station de calcul)
- i7-8750H 6 cœurs, 16 Go, **RTX 2070 8 Go** (pilote 555.97, CUDA 12.5). Utilisateur Windows `nniff`.
  GPU à **86 °C en charge** : surélever le PC.
- **Dossier de travail historique : `D:\Modélisation immobilière\atelya`** (pas un dépôt Git, à NE PAS
  écraser) : projet uv avec `.venv` (Python 3.13.17 dans `atelya\.pythons`, torch 2.14.1+cu126,
  torchvision 0.29.1, numpy, pillow, opencv-python-headless 5.0.0.93, rapidocr 3.10.0, onnxruntime 1.31.1,
  pydantic 2.14.1, pytest 9.2.0 (installé le 03/11/2026 avec l'accord de NT), pdfplumber 0.11.10 + pdfminer.six + pypdfium2 5.14.0 + cryptography (A2, accord NT 03/11/2026)), `UV_CACHE_DIR` / `UV_PYTHON_INSTALL_DIR` → `atelya\.cache-uv` /
  `.pythons`. Contient : `donnees\` (9,7 Go de plans fabriqués, régénérables, dont `jeu-10000` et son cache
  `cache-atelya-768px`), `resultats-essai-*\` (modèles et bilans), `code-6-13` … `code-6-19`, `code-a1`,
  `code-a3`, `code-a3b` (copies du moteur posées à chaque étape), `depot-*`, `vrais-plans\`
  (`lot-2026-10-31` = les 13 plans d'examen + coloriages), `modeles-externes\` (poids DINOv2 vits14 et
  vitb14), `banc-*` (bancs et caches), `analyse-a3b\`, `en_direct.py`, scripts `.ps1`.
- Blender 5.2.2 (04/11/2026, archive, sans droits administrateur) : `atelya\blender-5.2.2\blender.exe`, variable utilisateur BLENDER. Rendu : CUDA (OptiX échoue avec le pilote 555.97).
- Dossiers de travail que NT peut supprimer (déjà sauvegardés) : `sauvegarde-pc-2026-11-02`,
  `modeles-a-envoyer`, `modeles-pour-github-2026-11-02`.
- Souvent sur le **partage iPhone** (172.20.10.x) → ne voit pas le Mac. Le PC peut se mettre en **veille**
  et couper un calcul : désactiver la veille avant un long calcul.
- **Le dépôt Git cloné** (depuis le passage à VS Code) : `D:\Modélisation immobilière\atelya-code`, à côté
  de l'ancien dossier. Depuis lui, l'ancien dossier se rejoint par le chemin relatif `..\atelya\` (sans
  accent, donc sans le piège ci-dessous).

### Mac M4 16 Go (Blender)
- Blender 5.2.2 (Python 3.13 intégré, serveur MCP « Blender » local actif), uv, Git (nniffle05-del), Xcode
  CLI. **Pas** d'identifiants GitHub en ligne de commande, ni `gh`, ni Node.js.
- Dépôt `~/Documents/reconstruction-3d/moteur-3d` (branche `main`, Python 3.13 via uv ; pydantic, OpenCV 5,
  RapidOCR + onnxruntime). `main` du Mac = **20ce703** (A3), 314 tests.
- Pour mettre le code du Mac sur GitHub : `git bundle create ~/Desktop/atelya.bundle --all` puis
  pousser le bundle (le Mac ne peut pas pousser lui-même).
- Claude Code sur le Mac : **plus tard**, pour les étapes photos / habillage / Blender.

### Pièges connus (à respecter)
- **Chemins avec accent** (« Modélisation immobilière ») : `cv2.imread`/`cv2.imwrite` ne lisent/n'écrivent RIEN et ne signale rien
  dans un chemin absolu accentué ; un `.ps1` UTF-8 sans BOM sous PowerShell 5.1 lit mal le chemin en dur.
  → **toujours des chemins RELATIFS** (`..\donnees\…`), vérifier que le fichier existe, arrêter sinon.
  Depuis le 03/11/2026 (branche `correctif-chemins-accents`), le moteur et les tests passent par
  `moteur/images.py` (`lire_image` / `ecrire_image`, octets lus par Python puis décodés par OpenCV) : plus
  de piège là. Tout nouveau code doit les utiliser au lieu de `cv2.imread` / `cv2.imwrite`. Les anciens
  scripts du PC (`..\atelya\`, `pc/`) ne sont pas corrigés : chemins relatifs toujours.
- `--processus 6` à l'entraînement → `WinError 1455` (fichier d'échange) : `--processus 1` pour charger un
  nouveau jeu (cache ensuite).
- `OMP_NUM_THREADS=1` pour le générateur multi-processus.
- `torch.hub` (télécharger puis exécuter du code d'internet) est refusé par le filtre de sécurité : code
  réécrit localement, poids seuls téléchargés (`torch.load(weights_only=True)`).
- Remote Control (ancienne méthode) : ne peut ni tuer de processus ni supprimer de fichiers ni changer la
  veille ; le 1er lancement échoue souvent.

## 5. État d'Atelya au 4 décembre 2026 (REMPLACER ce bloc, ne pas l'allonger ; l'histoire : `docs/projet/historique/`)

**DEPUIS LE 6/12/2026 : NOUVELLE CHAÎNE décidée par NT** (§ 000 point 4) : structure par Atelya, vrais meubles à la main dans
un atelier Blender à construire, film ensuite. Le juge 0.5.1 ci-dessous note encore la ressemblance des meubles : il est à
remplacer par une note de la STRUCTURE et des PLACES (chantier 40).

**NOTE DE LA BASE DE RÉFÉRENCE (juge 0.8.2, 11/12/2026 à 16 h 41, essai n61 = n58 + murs peints, papier peint et faïences unies réglés à l'image (`moteur/couleur_des_murs.py`), exposition et vue par les fenêtres réparées, garde-corps recopiés remplis à l'endroit, meilleur tour du réglage des sols, dessin des parquets réglé (`moteur/relief_des_sols.py`) ; base = sol, murs, plafond, fenêtres, portes, cheminées ; depuis le 12/12 aussi placards bâtis, portes de placard et marches) : 76,4/100** (app-001 78,9 ; app-002 73,4 ; app-004 86,8 ; app-005 76,2 ; app-006 66,5 ; n58, référence d'avant, renotée par le juge 0.8.2 : 75,3 (elle valait 74,5 avec le 0.8.1, qui comptait absents des rideaux présents) ; points perdus de n61 : ouvertures 8,2 (absents 4,4, mal placés 3,2 : surtout des APPAREILS mal placés, chantier 11), murs 8,0, sol 7,2, cheminées 0,2). **Essai SOURCE pour la suite : n63 (76,1)** = n61 + carrelages et papier peint réglés à l'image (n62 : 76,6, sous la marge) + crédence et peinture du même mur + coin en biais fermé (trou du séjour d'app-001) ; gardé PAR EXCEPTION dite au journal du 11/12 à 19 h 40 : son seul recul est le mur du lavabo d'app-005, photo 08, que le juge regarde au mauvais endroit (appareil mal placé) alors qu'à l'image il devient bleu comme sur la photo ; regard de NT attendu. Le 12/12 à 0 h 20 : n67 (75,9) = n64 (76,0) + le carrelage d'une cuisine ouverte poussé jusqu'au mur. **Depuis le 12/12 à 19 h 46 : essai SOURCE = n70 (76,0, juge 0.8.3)** = n67 + les cinq défauts du regard de NT (carreaux des murs lus en centimètres ; sens du parquet dit par un trait à la lecture ; tomettes ; pièce surélevée et sa marche, `moteur/niveaux.py`) + placards bâtis et portes de placard dans la base (gardés seulement s'ils passent leur contrôle) + teinte des murs réglés gardée + largeur des lames contre la lecture + parquets rendus à leur pleine finesse ; 76,0 contre 75,9, sol +0,3, murs +0,3, aucune famille en recul (app-001 79,9 ; app-002 73,5 ; app-004 87,0 ; app-005 73,3 ; app-006 66,5 ; journal du 12/12 à 19 h 46) ; le juge 0.8.3 ne diffère du 0.8.2 que pour une pièce surélevée (n61 et n67 renotés : 76,4 et 75,9, bilans identiques) ; comparer les essais suivants à n70. **Le 14/12 à 3 h 40 : n76 = 75,9 (juge 0.8.4)** = n70 + dressing taupe d'app-001 réglé à l'image (`moteur/couleur_des_placards.py`) + mur voisin d'un placard blanc (n73 = 76,1 contre 76,0 avec le juge 0.8.3) ; le juge 0.8.4 est le même juge, mais la maquette est RENDUE ET NOTÉE depuis les appareils que NT a réglés à l'écran quand ils existent (`..\atelya\appareils-verifies\<logement>\pieces-des-photos.json`) : la même maquette vaut 75,9 vue de là (app-001 79,0 ; app-002 73,0 ; app-004 83,3 ; app-005 72,7 ; app-006 71,3 ; points perdus : murs 8,6, sol 7,7, ouvertures 7,4, cheminées 0,4) ; ne plus comparer aux notes d'avant ; la chaîne CONSTRUIT toujours avec les appareils d'Atelya (chantier 94 ; journal du 14/12 à 3 h 40). **Depuis le 14/12 à 5 h 10 : essai SOURCE et note à battre = n78 = 76,1 (juge 0.8.4)** = n76 + carrelages dessinés au grain de la base de matières quand la lecture nomme la matière (`moteur/grain_des_carreaux.py`), tirage des carreaux mêlé, cuisine d'app-006 relue (app-001 79,0 ; app-002 73,0 ; app-004 83,4 ; app-005 72,7 ; app-006 72,5 ; points perdus : murs 8,6, sol 7,4, ouvertures 7,4, cheminées 0,4) . **Depuis le 14/12 à 9 h 25 : essai SOURCE = n79 = 76,1** = n78 + la limite basse du réglage des sols à 0,12 (choix de NT devant les planches : parquets dorés ; sol −0,4 selon le juge, exception voulue par NT ; chantiers 95 et 96). n80 = 76,1 (juge 0.8.4) = n79 + la fenêtre dépolie d'app-004 relue (deux battants, garde-corps). **Depuis le 14/12 à 15 h : JUGE 0.8.5, essai SOURCE et note à battre = n83 = 76,6** = la maquette de n80 regardée depuis la POSE FINE des appareils de NT (affinés par Atelya sans quitter leur place, 40 cm et 15°, gardés s'ils collent sans qu'aucune famille de repères ne recule ; calculés une fois puis figés : `..\atelya\appareils-verifies\<logement>\appareils-du-juge.json`, `pc/verification/appareils_du_juge.py`, 31 sur 50 ; ne plus comparer aux notes du 0.8.4). **Depuis le 15/12 à 21 h 15 : JUGE 0.8.6 (un objet qui tient 3 % de l'image compte même en partie hors du cadre), essai n87 = 77,1** = la chaîne CONSTRUIT depuis les appareils de NT dans leur pose fine (chantier 94, par défaut) + côtés de pièce en partie ouverts (app-006) (n84, même juge : 76,6). **Depuis le 16/12 à 2 h : essai SOURCE et note à battre = n90 = 77,2** = n87 + le blanc des vues (teinte prise au logement, clarté à la vue : `couleur_des_murs.rapports_des_blancs` ; carreaux de la cuisine d'app-002 de nouveau crème), gardé PAR EXCEPTION (+0,1, aucun recul) ; app-001 80,8 ; app-002 73,4 ; app-004 85,3 ; app-005 74,6 ; app-006 72,0 ; points perdus : murs 8,0, sol 7,3, ouvertures 7,3, cheminées 0,2. **Depuis le 18/12 à 18 h 30 : JUGE 0.8.8** (app-004 photo 06 reprise par NT à l'écran) : **note à battre et essai SOURCE = n93 = 77,2** = n92 (la chaîne d'aujourd'hui, 77,2 ; n90 renotée = 77,4) + le sol de l'entrée d'app-004 (chantier 102), GARDÉ PAR EXCEPTION avec le « oui » de NT du 18/12 (sa règle : le parquet est la bonne matière ; sol −0,4 selon le juge ; teinte du parquet à revoir plus tard) ; app-001 80,8 ; app-002 73,3 ; app-004 85,4 ; app-005 74,5 ; app-006 72,0 (journal du 18/12). **Décision de NT du 18/12 au soir : LA BASE EST FINIE POUR L'ATELIER** (sa règle, § 000 point 4 ; les 3 défauts visibles, douche d'app-005, porte ouverte d'app-002, marche d'app-006, seront corrigés avant le film, une journée au plus) ; **prochaine étape : l'atelier des meubles (chantier 50), un panneau dans Blender par étapes (choix de NT), EN COURS sur la branche `atelier-des-meubles`.** **Pour le regard de NT sur la base** : `..\atelya\b2\semaine\n90\regard\index.html` (les 52 vues, photo du client | maquette ; refaite par `pc/semaine/page_de_la_base.py <essai>`). Les notes ci-après (juges 0.5 et 0.6) comptaient les meubles : ne plus les comparer.

**Notes honnêtes** : plans fabriqués ~93/100 ; vrais plans ~53/100 (lecteur entraîné ; au lancement c'est Claude qui lit) ;
**produit entier, par la chaîne seule (30/11/2026, à l'œil) : app-001 ~38, app-002 ~50, app-004 ~58**. **JUGE 0.6.0 DEPUIS LE 9/12/2026 au soir (demande de NT : un meuble ne compte plus que par sa présence, sa place et sa taille) : n30 = 75,5/100** (app-001 79,6 ; app-002 75,4 ; app-004 81,2 ; app-005 74,7 ; app-006 66,4 ; notes du 0.5.1 gardées dans `note-juge-0.5.1`). Ancienne référence : **NOTE D'ENSEMBLE DE RÉFÉRENCE (juge 0.5.1, essai n15 du 7/12/2026, chaîne seule, réglages par défaut) : 64,9/100** (app-001 66,5 ; app-002 66,6 ; app-004 73,0 ; app-005 65,0 ;
app-006 53,4 ; points perdus 35,1 : forme 12,2, absents 8,4, mal placé 4,7, couleur 3,5, sols et murs 5,3 ; **familles de la STRUCTURE, sur 100 : ouvertures 55 à 82, sol 46 à 66, murs 63 à 85** : pas encore « parfaite » ; juge 0.5.1 depuis le 7/12 au soir = le 0.5.0 où une fenêtre a pour rectangle son CADRE lu : la même maquette valait 64,7 avec le 0.5.0, notes d'avant gardées dans `note-avant-cadres` ; essai SOURCE pour la suite : n30 (64,9) = n29 + couleur du parquet d'app-001 mesurée sur les photos ; n29 (64,8) = n25 + placards bâtis dans la base (8/12 : jusqu'au plafond, tout leur mur, fixes ; pas de meuble en double devant un placard du plan ; note stable, gardé par exception dite au journal, regard de NT attendu) ; n25 = n15 + sens des portes (battants vus ouverts, et battants que les photos contredisent retournés) + portes intérieures qui ne passent plus pour des portes d'entrée + planchers de l'immeuble sans chevauchement, 64,9 aussi ; essais n16 à n20 du 7/12 sur la clarté : NON gardés, CHANTIERS 55) ; où partent les points : CHANTIERS.md. `bash pc/semaine/nuit.sh <essai> <essai d'avant>` refait tout et note ; `bash pc/semaine/nuit_depuis.sh <essai> <source> <étape>` refait depuis une étape. (jour16 n'est PAS la référence : il avait deux essais allumés.)

**Branche de travail : `semaine-autonome`** (née de `etape-app-004` le 30/11 ; rien dans `main` depuis le 16/11 ; tout poussé).

**Logements** (`..\atelya\photos-clients\`) : de travail app-001, app-002, app-004, app-005, app-006 (maison, 4 niveaux) ;
app-003 = plan partiel (ne sert qu'au calage des photos) ; **examens FERMÉS : app-007, app-008, app-009**.

**La chaîne, telle qu'elle tourne** : plan lu par Claude dans la conversation (`verites/<logement>/lecture_du_plan.py`) → écran
de vérification → photos placées seules (pièce de chaque photo dite par le client) → étape « lectures » (photos et fenêtres lues
par Claude dans la conversation ; la chaîne s'arrête et dit lesquelles manquent) → baies, appareils affinés, murs (peinture,
carrelage), sols (parquet et carrelage d'après la photo), équipements, cuisines rangées, meubles (catalogue ABO par
ressemblance + meubles dessinés, repeints d'après la photo), zéro collision → maquette Blender (vue par les fenêtres comprise) →
[Unreal : SUSPENDU, § 00]. Tous les logements : `bash pc/semaine/chaine_des_logements.sh <essai> meubles` (26 min pour cinq) ;
planches photo | avant | jour : `bash pc/semaine/maquettes_du_jour.sh <avant> <jour>` (~1 h 35 en tout). Essai de référence :
`..\atelya\b2\semaine\n61\` (note, tableau des points perdus et planches annotées dans `note\` ; images dans `<logement>\vues-blender\rendus\` ; la base vide se refait par `note_d_ensemble.py base <essai>` : un essai relancé depuis une étape ne la recopie plus, celles de n59 à n63, copies de n58, ont été retirées le 11/12).

**En service, à savoir** : lecteur de plans entraîné e5 / e7b en secours (inchangé depuis le 8/11) ; lecture des photos PAR
DÉFAUT dans la chaîne depuis le 30/11 ; photo recollée et cuisine neuve EN SERVICE depuis le 4/12 (interrupteurs retirés) ;
meubles fabriqués TRELLIS.2 : gelés (la ressemblance des meubles est passée à la main, 6/12).

**Ce qui est faux aujourd'hui, dans l'ordre de la nouvelle chaîne** : STRUCTURE : fenêtres, portes et rideaux lus mais absents
ou décalés (4,5 points), sols (2,1 : parquets pâles, sol à petits hexagones d'app-004, sens des lames à contrôler), murs (3,1 :
cloisons absentes du plan (les placards bâtis sont posés depuis le 12/12), boiserie, papier peint, brique, pierre et miroir lus mais pas encore posés) ;
MEUBLES DE BASE : 8,7 points d'objets absents, 4,8 de mal placés, vues bouchées (app-002 photos 02 et 08, app-004 photo 06) ;
OUTILS HUMAINS : l'atelier des meubles n'existe pas encore. Détail et ordre : CHANTIERS.md.

**À redire à NT** : supprimer le dossier vide `C:\atelya` ; points juridiques avant la vente (licence DINOv3 de Meta : TRELLIS.2
sert à l'atelier depuis le 18/12 ; réserve « Mes meubles » de 3D Warehouse d'un client à l'autre ; CLUF Unreal : zones grises) ; l'API de Claude attend son accord (§ 000, point 8).

## 6. Où se trouve chaque chose

- **Ce dépôt** `nniffle05-del/atelya` (privé) : code du moteur (`moteur/`), tests (`tests/`, 37 fichiers),
  outils (`outils/atelya/` entraînement et coloriage, `outils/saisie-plan/`, `outils/verification-plan/`),
  `pc/` = sauvegarde des scripts et copies du PC (`pc/a3/` : `oeil.py`, `entrainer_essai7b.py`,
  `en_direct.py`, scripts de mesure), `pc/MODELES.txt` = SHA256 des modèles, `docs/projet/` = journal.
  `README.md` = mode d'emploi des commandes. `lancer_tests.py` = lance les tests sans pytest.
- **Modèles** : release GitHub `modeles-2026-11-02` (essais 2, 3, 4, 5, 6e, 6e-dernier) ; branche
  orpheline `sauvegarde-modeles` (essai 7b, `.pt` coupés en morceaux de 40 Mo, LISEZMOI pour les recoller).
- **Projet claude.ai « Modélisation immobilière »** : il reste en place (mémoire, Feuille de route, carte,
  fils). Son dossier partagé contient les livrables de chaque étape (plans, diffs, bilans).
- **Pages (claude.ai, privées à NT)** :
  - Feuille de route (12 cas, A1-A6, P1-P8, R1-R5) : https://claude.ai/artifact/SHUQoK6FVydYuJN2xk8UP7
  - Carte d'Atelya pour l'associé : https://claude.ai/artifact/SHUy3ye6UPhqojRfCPzS6n
  - Audit techno global : https://claude.ai/artifact/WGSFGjdDD2qfD8SFHTfVzS
  - Ce qu'on peut ajouter à Atelya : https://claude.ai/artifact/MToWqm1wXF2JptDt9s41PX
  - Analyse de 5 dépôts : https://claude.ai/artifact/SLY5nbE3ELTycrkJQmE8vX
  - Catalogue des styles de plans FR/US/UK : https://claude.ai/artifact/XgfA55ptzti5UdRXkiEuS8
  - Guide des plans français : https://claude.ai/artifact/9fWqMwWYaXX9YQc67BGkNy
  - Sources de vrais plans : https://claude.ai/artifact/HBjgQUKk6JBeHdp7KJLmoL
  - Analyse lecture des plans : https://claude.ai/artifact/8h5aQyKBZqMW4pKtYVj1RC
  - Audit initial et architecture : https://claude.ai/artifact/3LffV1yEj28nrqSm2toYqa
  - Récap simple : https://claude.ai/artifact/Aq3wDm7VWikvXyTB6PoW5F
  - Fiche étape 3 : https://claude.ai/artifact/MHfapB2bmSdv2xjD1hP5nj
- **Dépôt `nniffle05-del/suivi-moteur`** : ancien suivi pour l'associé (`suivi.json`). Plus d'ajouts. Les
  PR #3 à #21 y sont ouvertes, chacune posée sur la précédente : NT doit les fusionner dans l'ordre.

## 7. Travailler sur le PC avec Claude Code

- Ouvrir le dossier du dépôt cloné dans VS Code. Le Python du PC (avec PyTorch et la carte graphique) est
  celui de l'ancien dossier : `"D:\Modélisation immobilière\atelya\.venv\Scripts\python.exe"`.
  Ne pas créer un autre environnement sans l'accord de NT (ce serait une installation de ~8 Go).
- Lancer les tests : `<python> -m pytest -q` (367 OK + 6 Blender sautés au 03/11/2026, fin A2). `lancer_tests.py` = ancien secours sans pytest.
  Les tests Blender sont sautés sur le PC.
- Données, modèles et bancs restent dans `D:\Modélisation immobilière\atelya\` ; y accéder par des
  **chemins relatifs** (`..\atelya\donnees\…`, `..\atelya\resultats-essai-5\…`) quand un outil écrit
  des images.
- Page en direct pendant un calcul : `<python> en_direct.py` (depuis `pc/a3/` ou la copie à la racine de
  l'ancien dossier) ouvre `direct\index.html`, rafraîchie toutes les 2 s, bandeau rouge si plantage.
- Git : travailler sur une **branche** par étape, commits clairs en français, pousser sur GitHub ;
  fusionner dans `main` seulement avec l'accord de NT. Ne jamais pousser de données lourdes (`donnees/`,
  `sorties/`, `.venv`).
- Avant de lancer un long calcul : désactiver la veille, prévenir NT de la durée, programmer la
  surveillance toutes les 30 min (règle 5).

## 8. À faire à chaque fin d'étape

1. Tests verts (nombre de tests donné à NT), commit + push sur GitHub (sauvegarde).
2. Si un modèle change : sauvegarde du `.pt` (release ou branche `sauvegarde-modeles`) + SHA256.
3. Note honnête /100 (prêt client / fabriqués / vrais plans).
4. Feuille de route et carte de l'associé : Claude Code local ne peut pas modifier ces pages claude.ai →
   **demander à NT de le faire faire dans le projet claude.ai** (en donnant le texte exact à reporter),
   ou le faire depuis ce projet si on y a accès.
5. Mettre à jour la section 5 de ce fichier (état d'Atelya) et le journal `docs/projet/`.
6. Pour le Mac (tant qu'il n'a pas Claude Code) : préparer un paquet (`.patch`/`.mbox`) que NT télécharge,
   puis l'appliquer après son « vas-y » écrit.
7. Proposer une nouvelle conversation pour l'étape suivante.

## 9. Journal détaillé (`docs/projet/`)

- `docs/projet/memoire/` : la mémoire complète du projet claude.ai au 03/11/2026, recopiée telle quelle
  (`MEMORY.md` = l'index ; un fichier par sujet : règles, machines, chaque étape, licences, produit…).
- `docs/projet/etapes/` : les plans d'étape (`*-plan.md`), le détail de l'étape A3
  (`memoire-a3-detail-2026-11-02.md`), les résultats 6-15, le rapport qualité du générateur, les
  README des étapes 1 à 5c, la fiche de pose et le prompt pour le site de l'associé.
- Ces fichiers datent du 03/11/2026 : les chemins `/mnt/project-files/…` y désignent le dossier partagé du
  projet claude.ai, et `RC` = session Remote Control (ancienne méthode). Les chiffres et règles y sont
  à jour ; l'état d'Atelya fait foi en section 5 ci-dessus.

## 10. Mémoire à la demande (allégée le 06/11/2026, décision de NT)

**Pourquoi** : charger toute la mémoire coûtait ~157 000 tokens à chaque agent et à chaque démarrage, soit ~70 % de ce qu'il relit à chaque tour, pour un travail qui n'en utilise presque rien. NT a dit « oui » le 06/11/2026 : ce budget sert mieux à la qualité (réflexion maximale, double tracé). **Rien n'est supprimé.** À la fin du chantier des 105 vrais plans, **proposer à NT de remettre la mémoire complète** : le texte d'origine est dans `docs/projet/memoire/SECTION-10-COMPLETE.txt`.

**Règle** : avant de toucher un sujet ci-dessous, LIRE son fichier dans `docs/projet/memoire/` : ne pas deviner, ne pas reposer à NT une question dont la réponse y est. `MEMORY.md` est l'index général. Les chiffres et règles de ce CLAUDE.md suffisent pour le reste.

| Sujet | Fichier(s) |
|---|---|
| Vrais plans, accords, lots, coupe, vérités, coût des agents | `vrais-plans-francais.md` |
| Écran de vérification, lecture complète, 3D d'un vrai plan, vérités (outils) | `atelya-verification-reelle.md`, `ecran-verification.md` |
| Échelle | `atelya-echelle-vrais-plans.md`, `atelya-echelle-cotes.md`, `atelya-echelle-fine.md`, `atelya-barre-echelle.md`, `atelya-barre-coupee.md`, `atelya-surfaces.md` |
| Traducteur, murs en trop, petites pièces | `atelya-murs-en-trop.md`, `atelya-petites-pieces.md`, `atelya-modele.md` |
| Entraînements et modèles | `atelya-modele.md`, `atelya-essai-3.md`, `atelya-essai-4.md`, `atelya-photos-realistes.md`, `atelya-styles-monde.md`, `atelya-dinov2-biais-a3.md`, `../etapes/memoire-a3-detail-2026-11-02.md` |
| Surveillance des calculs, PC | `surveiller-entrainements.md`, `gros-calculs-sur-pc.md`, `calculs-sur-pc.md`, `environnement-poste-nt.md`, `passage-vscode.md` |
| Générateur | `generateur-dataset.md`, `atelya-styles-monde.md`, `../etapes/catalogue-styles-lot2.md` |
| Photos de biais, redressement | `atelya-redressement.md`, `atelya-biais-sans-cotes.md`, `atelya-verification.md` |
| Doutes, PDF, plan 2D | `atelya-doutes-a1.md`, `atelya-pdf-a2.md`, `plan-2d-propre-p7.md` |
| Licences, technologies | `audit-technologique-2026-10-31.md` |
| **Lecture des plans par Claude au lancement (décision 08/11/2026)**, écran branché sur la lecture de Claude | `plan-lancement-lecture-claude.md` (+ `lecture-par-api-claude.md` sur la branche `origin/claude/project-thread-qtyplp` : coûts, conditions) |
| Produit, objectifs, décisions | `objectif-global-nt.md`, `produit-livre-client.md`, `projet-reconstruction-3d-decisions.md`, `sujets-produit-non-traites.md` |
| **Zéro collision (contrôle et réparation), « le même que sur la photo », voie B (meuble 3D d'après sa photo)** | fin de `produit-livre-client.md`, `etude-meubles-d-apres-photo.md`, `etude-meubles-gratuits-2026-11-16.md` (solutions gratuites, classement, accords à demander) |
| Sauvegarde, feuille de route, carte, associé | `sauvegarde-atelya.md`, `feuille-de-route-a-jour.md`, `carte-atelya-associe.md`, `suivi-moteur-associe.md` |
| **La semaine en autonomie (30/11/2026)** : les six accords écrits de NT, les limites, les gestes sur le PC | `semaine-autonome-2026-12.md` |
| **L'histoire d'Atelya du 3/11 au 3/12/2026 (ancienne section 5, mot pour mot)**, les restes qui en sont extraits | `../historique/etat-d-atelya-2026-11-03--2026-12-03.md`, `../historique/restes-extraits-2026-12-04.md`, `../historique/reprise-semaine-2026-11-30--12-03.md` |
| **Analyse du projet et plan d'action (4/12/2026)**, la méthode du § 000 | `plan-d-action-2026-12-04.md`, `../CHANTIERS.md` |
| **LA NOUVELLE CHAÎNE (décision de NT, 6/12/2026)** : structure par Atelya, vrais meubles à la main, outils humains intuitifs | `nouvelle-chaine-2026-12-06.md` |
| **Unreal Engine 5.9 (sorti le 10/12/2026)** : ce qu'il apporterait, nouveau CLUF pas encore lu ; rien d'installé | `unreal-5-9-2026-12-11.md` |
| **MISSION PRIORITAIRE (NT, 9/12/2026 au soir) : la meilleure base architecturale 3D** (tout le bâti sauf les meubles mobiles ; audit intégral puis refonte profonde) | `mission-base-architecturale-2026-12-09.md` |
| **Reprise dans Claude Desktop, chef de projet qui discute (16/12/2026)** | `../REPRISE-CLAUDE-DESKTOP.md` |
| **BlenderKit dans l'atelier des meubles (décision de NT, 21/12/2026)** | `blenderkit-2026-12-21.md` |
| Façon de parler à NT, note /100 | `preference-explications-simples.md`, `preference-note-realiste.md` |

Règle inchangée : tout ce que tu apprends d'important (décision de NT, règle, chiffre, piège, état d'une étape) s'écrit dans le fichier de `docs/projet/memoire/` qui couvre le sujet (ou un nouveau, ajouté à ce tableau et à `MEMORY.md`), dans le même tour, puis se pousse sur GitHub avec le reste.
