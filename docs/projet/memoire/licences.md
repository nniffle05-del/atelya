# Licences : le détail (déplacé de CLAUDE.md, § 3, le 22/12/2026, mot pour mot)

À lire avant d'utiliser, de télécharger ou de proposer une bibliothèque, un modèle, une donnée ou un meuble. Le résumé est
dans CLAUDE.md. BlenderKit (21/12/2026) : `blenderkit-2026-12-21.md`.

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
