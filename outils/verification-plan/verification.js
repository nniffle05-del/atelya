/*
 * L'écran de vérification : le plan d'origine, la lecture d'Atelya par-dessus, et les points
 * à vérifier présentés un par un, avec les corrections.
 * Les calculs (et toutes les corrections) sont dans calculs-verif.js ; ici, seulement
 * les clics, le panneau de droite et le dessin.
 *
 * 08/11/2026 : un point peut montrer plusieurs zones (`zones_px` : les niveaux non lus d'une image à
 * plusieurs niveaux, voir calculs-verif.js) ; chacune est entourée en orange, et tant que ce point est en
 * cours, le cadrage (ajuster) montre le logement lu ET ces parties.
 */
(function () {
  "use strict";

  const C = window.CalculsVerif;
  // Sur fond sombre (8/12/2026) : le plan déposé est montré en clair sur sombre. PLUS SOBRE (9/12/2026, NT : « le mélange
  // de plein de couleurs, des murs très gros ») : la lecture d'Atelya en UNE couleur et en contour fin (on voit le trait du
  // plan à travers) ; portes et fenêtres reconnues à leur FORME (arc, trait au milieu), plus à leur couleur ; l'orange pour
  // la question en cours ; le blanc pour ce que la souris survole ou ce qu'on a choisi.
  const COULEURS = {
    mur: "#7aa2ff",
    vise: "#ffffff",
    murLecture: "#aab4c4",
    pieceBord: "rgba(140, 160, 200, 0.55)",
    pieceLecture: "#1a2030",
    doute: "#f5a524",
    douteFond: "rgba(245, 165, 36, 0.12)",
    choisi: "#ffffff",
    meuble: "#d6a46a",
    meubleFond: "rgba(214, 164, 106, 0.22)",
  };

  const NOMS_OUVERTURES = { porte: "Porte", fenetre: "Fenêtre", porte_fenetre: "Porte-fenêtre" };
  const CONSIGNES = {
    mur: "Cliquez le premier bout du mur, puis le second.",
    retracer: "Cliquez les angles du mur sur le dessin du plan, l'un après l'autre : Atelya remplace les morceaux qui le longent. Pour finir : « Terminer le tracé », Entrée, ou recliquez le dernier angle.",
    porte: "Cliquez sur un mur, à l'endroit de la porte.",
    fenetre: "Cliquez sur un mur, à l'endroit de la fenêtre.",
    porte_fenetre: "Cliquez sur un mur, à l'endroit de la porte-fenêtre.",
    couper: "Cliquez sur un mur, là où il faut le couper. Vous pourrez ajuster au centimètre.",
    morceau: "Cliquez sur un mur au début du morceau à enlever, puis à sa fin. Vous pourrez ajuster au centimètre.",
    relier: "Cliquez sur le bout d'un mur, puis sur le bout de l'autre.",
    meuble: "Cliquez dans une pièce pour y poser un meuble, puis choisissez ce que c'est dans sa fiche.",
    limite: "Une limite SANS mur entre deux pièces d'un même espace : cliquez ses deux bouts (ils se collent aux murs). Cliquez sur une limite existante pour l'enlever.",
    photo: "",
  };
  const VISEE = 8; // pixels d'écran : à quelle distance un clic « touche » un élément

  const etat = {
    v: null, // le fichier de vérification en cours (corrigé au fil des clics)
    image: null,
    matrice: null,
    inverse: null,
    doutes: [],
    points: [], // les points à vérifier, dans l'ordre
    rangPoint: 0, // le point affiché
    photos: null, // les photos du client à pointer : {questions, seules, rang, endroits: {nom: [x, y, cap]}, passees: [nom]}
    suite: null, // « le plan, puis les photos » : {nombre de photos, phase: "plan" | "calcul" | "questions" | "fini", tour}
    resultat: null, // le dernier résultat validé
    choisi: null, // id de l'élément choisi
    outil: "choisir",
    affichage: "deux", // "plan" : le plan seul ; "lecture" : la lecture seule ; "deux" : l'une sur l'autre
    depart: null, // premier bout d'un mur en cours d'ajout (m)
    trace: null, // ce qu'on va couper ou enlever : {id, t: [une ou deux positions en m depuis le début du mur]}
    detail: new Set(), // les doutes que la personne a demandé à voir un par un
    mesure: null, // la clé du point dont le formulaire de mesure est ouvert
    fermeture: false, // true après un recalcul des pièces : on montre ce qui n'est pas fermé
    deplacementPropose: null, // en cm : ce qu'il manque d'après la mesure donnée
    relier: null, // premier bout à relier : {id, bout, point}
    accroche: null, // le point où un bout de mur vient de s'accrocher (m)
    fait: null, // le point qu'on vient de régler, à regarder avant de passer au suivant : {titre, texte, zone_px}
    depart_lecture: null, // la lecture d'Atelya, telle qu'à l'ouverture
    pastilles: [], // où sont dessinées les pastilles : {rang, x, y} en pixels d'écran
    references: new WeakMap(), // pour chaque version du plan : ses murs quand les pièces ont été calculées (suit « Annuler »)
    souris: null, // position de la souris (m)
    glisse: null, // {genre: "vue"|"mur", ...}
    apercu: null, // copie corrigée affichée pendant qu'on glisse un mur
    historique: [],
    gestes: [], // chaque geste, du plan ({genre: "plan"}) ou d'une photo ({genre: "photo", avant, nom}), pour « Revenir en arrière »
    gestesRefaire: [],
    refaire: [],
    journal: [], // (9/12/2026) chaque geste de la personne, daté, rendu avec le résultat : {heure, quoi, element?, pieces_avant?, pieces_apres?}
    vue: { zoom: 1, dx: 0, dy: 0 },
    fondu: 55, // photos : la pièce d'Atelya fondue avec la photo (0 = la photo seule, 100 = la pièce seule)
    survol: null, // photos : la pièce survolée parmi les choix
    imageSombre: null, // le plan déposé, en clair sur fond sombre (calculé une fois)
    imageSombreDe: null,
    pleinPlan: false, // photos : le plan en grand (la photo passe dans le coin) au lieu de la photo en grand
    survolPhoto: null, // photos : la porte ou la fenêtre survolée sur la photo
    vise: null, // le plan : le mur, la porte ou la pièce sous la souris (ressort en blanc)
    disposition: null, // la dernière disposition de l'écran (pour recadrer quand elle change)
    vue3d: null, // la vue 3D : {cap, pente, zoom, dx, dy, echelle}
  };
  window.Verification = { etat, choisir, reprendre, corriger: (f, t) => corriger(f, t) }; // pour les tests automatiques

  // ---------- Branchement au site interne ----------
  //
  // L'écran peut être ouvert seul (double-clic sur index.html) ou DANS une page du site
  // (balise <iframe>). Dans ce cas, le site et l'écran se parlent par messages
  // (window.postMessage), voir BRANCHEMENT.md :
  //   écran → site : {type: "atelya-verification:pret"}
  //   site → écran : {type: "atelya-verification:ouvrir", verification, plan}
  //   écran → site : {type: "atelya-verification:valide", resultat}  ou  {type: "atelya-verification:abandon"}
  //   site → écran : {type: "atelya-verification:photos", etat}  (le plan, puis les photos : où en est Atelya, ses questions)
  // Par sécurité, l'écran n'écoute et ne répond qu'à l'adresse du site donnée dans ?origine=…
  const PREFIXE = "atelya-verification:";
  const parametres = new URLSearchParams(window.location.search);
  const integre = window.parent !== window;
  const service = parametres.get("service"); // Atelya à l'écoute à côté de l'écran, sur le même site (outils/atelya/verifier_plan_et_photos.py)
  const origineSite = (() => {
    if (parametres.get("origine")) return parametres.get("origine");
    try { return document.referrer ? new URL(document.referrer).origin : null; } catch (e) { return null; }
  })();

  function versSite(message) {
    if (integre && origineSite) window.parent.postMessage(message, origineSite);
  }

  const $ = (id) => document.getElementById(id);
  const canvas = $("plan");
  const ctx = canvas.getContext("2d");
  const formatM = (v, d = 2) => v.toFixed(d).replace(".", ",");
  const lireNombre = (texte) => parseFloat(String(texte).replace(",", "."));

  // ---------- Ouvrir ----------

  function ouvrir(verification, image) {
    const erreurs = C.verifierFichier(verification);
    if (erreurs.length) {
      message("Fichier de vérification refusé : " + erreurs.join(" ; "), true);
      return;
    }
    // Les photos du client à pointer restent À PART du plan corrigé : elles sont lourdes (ni historique ni sauvegarde du plan).
    const { photos, ...sansPhotos } = verification;
    verification = sansPhotos;
    etat.photos = photos && Array.isArray(photos.questions) && photos.questions.length
      ? { questions: photos.questions, seules: !!photos.seules, rang: 0, endroits: {}, passees: [], pieces: {}, appareils: {}, epingles: {} } : null;
    // « a_suivre » : le client a déposé des photos ; après « Terminer » sur le plan, Atelya les range et pose ses questions ici même.
    clearTimeout(veille);
    etat.suite = photos && photos.a_suivre && (service || integre) ? { nombre: photos.nombre || 0, phase: "plan", tour: 1 } : null;
    montrerAttente(null);
    document.body.classList.toggle("avec-photos", !!etat.photos); // avant de cadrer le plan : le panneau des photos est plus large
    // Dès l'ouverture, les zones coloriées collent aux murs (règle NT n° 21) : murs alignés fusionnés, pièces recalculées.
    let depart = verification;
    try { depart = C.ouvertureSansPerte(verification); } catch (e) { depart = verification; }
    etat.v = depart;
    etat.image = image;
    etat.historique = [];
    etat.refaire = [];
    etat.gestes = [];
    etat.gestesRefaire = [];
    etat.journal = [];
    etat.choisi = null;
    etat.rangPoint = 0;
    etat.fait = null;
    etat.detail = new Set();
    etat.fermeture = false;
    etat.mesure = null;
    etat.deplacementPropose = null;
    etat.references.set(depart, empreinteMurs(depart));
    etat.depart_lecture = depart;
    if (etat.photos) { reprendrePhotos(); etat.outil = "photo"; } else if (etat.outil === "photo") etat.outil = "choisir";
    $("accueil").style.display = "none";
    message("");
    recalculer();
    ajuster();
    rafraichir();
    proposerReprise();
    visiteSiPremiereFois();
    if (etat.suite && service) surveiller(); // page rouverte en cours de route : Atelya dit où il en est
  }

  // ---------- Garder le travail ----------
  //
  // Chaque correction s'enregistre dans le navigateur. Dans le site interne, c'est le site qui garde les fichiers.

  const cleSauvegarde = () => `atelya-verification|${etat.depart_lecture.logement.projet_id}`;
  const heure = (date) => new Date(date).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });

  function photoDuTravail() {
    return C.travail(etat.v, { detail: [...etat.detail], fermeture: etat.fermeture, murs_calcules: etat.references.get(etat.v) || null, journal: etat.journal });
  }

  /** Le journal des gestes (NT, 9/12/2026 : savoir après coup ce qui a réuni deux pièces) : la phrase que l'écran a dite,
   *  l'élément choisi, et les pièces avant / après quand elles ont changé. */
  function noter(quoi, plus = {}) {
    etat.journal.push({ heure: new Date().toISOString(), quoi, ...plus });
    if (etat.journal.length > 3000) etat.journal.splice(0, etat.journal.length - 3000);
  }
  const nomsDesPieces = (v) => (v.logement.pieces || []).map((p) => p.nom);

  function sauvegarder() {
    if (integre || !etat.v) return;
    try {
      localStorage.setItem(cleSauvegarde(), JSON.stringify(photoDuTravail()));
      $("sauvegarde").textContent = "✓ Enregistré";
    } catch (e) {
      $("sauvegarde").textContent = "Non enregistré : téléchargez votre travail";
    }
  }

  function proposerReprise() {
    $("reprise").hidden = true;
    if (integre) return;
    let t = null;
    try { t = JSON.parse(localStorage.getItem(cleSauvegarde())); } catch (e) { return; }
    if (!t || !t.verification || JSON.stringify(t.verification.logement) === JSON.stringify(etat.v.logement)) return;
    $("reprise-texte").textContent = `Vous avez déjà travaillé sur ce plan (le ${heure(t.date)}).`;
    $("reprise").hidden = false;
    $("reprise-oui").onclick = () => reprendre(t);
    $("reprise-non").onclick = repartir;
  }

  /** Repart d'un travail enregistré (dans le navigateur ou dans un fichier). */
  function reprendre(contenu) {
    try {
      const r = C.reprendreTravail(etat.depart_lecture, contenu);
      etat.v = r.v;
      etat.historique = [];
      etat.refaire = [];
      etat.gestes = [];
      etat.gestesRefaire = [];
      etat.journal = [...(r.journal || []), { heure: new Date().toISOString(), quoi: "Travail repris" }];
      etat.detail = new Set(r.detail);
      etat.fermeture = r.fermeture;
      etat.references.set(r.v, r.murs_calcules || empreinteMurs(r.v));
      etat.choisi = null;
      etat.rangPoint = 0;
      etat.mesure = null;
      etat.fait = null;
      $("reprise").hidden = true;
      recalculer();
      ajuster();
      message("Travail repris.");
      rafraichir();
      sauvegarder();
    } catch (e) {
      message("Reprise impossible : " + e.message, true);
    }
  }

  function repartir() {
    try { localStorage.removeItem(cleSauvegarde()); } catch (e) { /* rien à effacer */ }
    etat.v = JSON.parse(JSON.stringify(etat.depart_lecture));
    etat.references.set(etat.v, empreinteMurs(etat.v));
    etat.historique = [];
    etat.refaire = [];
    etat.gestes = [];
    etat.gestesRefaire = [];
    etat.journal = [{ heure: new Date().toISOString(), quoi: "Reparti de la lecture" }];
    etat.detail = new Set();
    etat.fermeture = false;
    etat.choisi = null;
    etat.rangPoint = 0;
    etat.mesure = null;
    etat.fait = null;
    $("reprise").hidden = true;
    $("sauvegarde").textContent = "";
    recalculer();
    ajuster();
    message("Vous repartez de la lecture d'Atelya.");
    rafraichir();
  }

  // ---------- Photos du client : « dans quelle pièce ? » et « la place est-elle bonne ? » ----------
  //
  // Refait le 8/12/2026 d'après NT (« pourquoi ne pas juste mettre […] un choix », « les traits 3D […] c'est une bonne idée
  // […] mais je n'y comprends rien »). Deux sortes de questions, une par photo :
  //   - Atelya hésite entre des pièces (sorte "piece") : de gros boutons, un par pièce possible (ou on touche la pièce sur
  //     le plan). Atelya place ensuite la photo dans cette pièce et la remontre.
  //   - Atelya a placé la photo (sortes "endroit" et "controle") : la pièce vue depuis sa place est peinte sur la photo
  //     (sol, murs, fenêtres et portes), fondue avec elle ; sur le plan, l'appareil et ce qu'il voit (un cône). Si la pièce
  //     peinte se pose sur la photo, c'est bon ; sinon on fait glisser l'appareil, on le tourne par son rond, et la pièce
  //     peinte suit.
  // Les réponses sortent à part du logement : resultat.photos = {endroits: {nom: [x, y, cap]}, pieces: {nom: id},
  // passees: [nom]} (voir BRANCHEMENT.md).

  const clePhotos = () => `atelya-verification-photos|${etat.depart_lecture.logement.projet_id}`;
  const questionPhoto = () => (etat.photos ? etat.photos.questions[etat.photos.rang] : null);
  const bilanPhotos = () => C.reponsesPhotos(etat.photos.questions, etat.photos.endroits, etat.photos.passees, etat.photos.pieces);
  const choixDePiece = (q) => q.sorte === "piece";
  const COULEURS_PHOTO = { sol: [91, 140, 255], plafond: [226, 230, 238], mur: [196, 202, 214], porte: [52, 211, 153], fenetre: [56, 189, 248], porte_fenetre: [192, 132, 252] };
  const NOMS_PHOTO = { sol: "Sol", mur: "Murs", fenetre: "Fenêtres", porte: "Portes", porte_fenetre: "Portes-fenêtres" };
  const LONGUEUR_CONE = 2.2; // m : ce que l'appareil regarde, dessiné sur le plan

  /** À l'ouverture : les réponses déjà données dans ce navigateur, et la première photo sans réponse. */
  function reprendrePhotos() {
    const ph = etat.photos;
    ph.pieces = ph.pieces || {};
    if (!integre) {
      try {
        const t = JSON.parse(localStorage.getItem(clePhotos()));
        if (t && (t.endroits || t.pieces)) {
          ph.endroits = t.endroits || {}; ph.passees = t.passees || []; ph.pieces = t.pieces || {};
          ph.appareils = t.appareils || {}; ph.epingles = t.epingles || {};
        }
      } catch (e) { /* rien d'enregistré */ }
    }
    const r = bilanPhotos();
    ph.endroits = r.endroits;
    ph.passees = r.passees;
    ph.pieces = r.pieces;
    ph.appareils = ph.appareils || {};
    ph.epingles = ph.epingles || {};
    for (const n of Object.keys(ph.appareils)) if (!(n in r.endroits)) { delete ph.appareils[n]; delete ph.epingles[n]; }
    ph.rang = Math.max(0, ph.questions.findIndex((q) => r.sans_reponse.includes(q.nom)));
    ph.cadree = null;
    ph.autre = false;
    etat.photosAvant = instantanePhotos();
  }

  /** Ce qu'on a répondu sur les photos, en texte (pour l'enregistrer, et pour revenir en arrière). */
  function instantanePhotos() {
    const ph = etat.photos;
    return JSON.stringify({ endroits: ph.endroits, passees: ph.passees, pieces: ph.pieces, appareils: ph.appareils, epingles: ph.epingles });
  }

  /** Après chaque geste sur une photo (réglette lâchée, coin posé, place déplacée, réponse…) : il est enregistré, et la façon
   *  d'avant est gardée pour « Revenir en arrière » (NT, 9/12/2026 : « revenir en arrière sur chaque micro-action »). */
  function garderPhotos() {
    if (!etat.photos) return;
    const maintenant = instantanePhotos();
    if (etat.photosAvant !== undefined && etat.photosAvant !== maintenant) {
      etat.gestes.push({ genre: "photo", avant: etat.photosAvant, nom: (questionPhoto() || {}).nom });
      etat.gestesRefaire = [];
      etat.refaire = [];
      noter("Geste sur une photo", { photo: (questionPhoto() || {}).nom || null });
    }
    etat.photosAvant = maintenant;
    if (integre) return;
    try { localStorage.setItem(clePhotos(), maintenant); } catch (e) { /* tant pis */ }
  }

  const pieceDe = (id) => (etat.v.logement.pieces || []).find((p) => p.id === id) || null;
  const nomPiece = (id) => (pieceDe(id) ? pieceDe(id).nom : id);
  /** Les pièces entre lesquelles Atelya hésite pour cette photo (celle qu'il pense d'abord en premier). */
  const piecesPossibles = (q) => [q.piece, ...(q.hesite_avec || [])].filter((id, i, l) => id && l.indexOf(id) === i && pieceDe(id));

  /** La place de départ de l'appareil : celle d'Atelya, sinon le milieu de la pièce dite par le client. */
  function placeDAtelya(q) {
    if (q.proposition) return [q.proposition.x, q.proposition.y, q.proposition.cap];
    const p = pieceDe(q.piece);
    if (!p) return null;
    const c = C.centrePolygone(p.contour);
    return [c[0], c[1], 90];
  }

  /** La place montrée : la réponse donnée (ou en cours de geste), sinon celle d'Atelya. */
  const placeMontree = (q) => etat.photos.endroits[q.nom] || placeDAtelya(q);

  function placeChangee(q) {
    const e = etat.photos.endroits[q.nom], d = placeDAtelya(q);
    if (!e) return false;
    if ((etat.photos.appareils || {})[q.nom]) return true; // coins posés sur la photo : hauteur, inclinaison ou zoom réglés
    if (!d || !q.proposition) return true;
    const ecartCap = Math.abs((((e[2] ?? d[2]) - d[2]) % 360 + 540) % 360 - 180);
    return Math.hypot(e[0] - d[0], e[1] - d[1]) > 0.01 || ecartCap > 0.5;
  }

  /** Oublie ce que les coins posés sur la photo avaient réglé (hauteur, inclinaison, zoom). */
  function oublierReglage(nom) {
    const ph = etat.photos;
    if (ph.appareils) delete ph.appareils[nom];
    if (ph.epingles) delete ph.epingles[nom];
  }

  /** Les appareils à garder tels quels : pour chaque place validée, l'appareil exact de la pièce peinte qu'on a vue (réglé
   *  à l'écran, déplacé sur le plan, ou celui d'Atelya confirmé) ; Atelya ne le fait plus bouger et ne le redemande pas
   *  (NT, 8/12 : « si j'ai validé […] c'est que je pensais que c'était bon »). {nom: {x, y, z, cap, tangage, f, u0, v0, largeur}}. */
  function appareilsDonnes(endroits) {
    const ph = etat.photos, rendu = {};
    for (const q of ph.questions) {
      const e = endroits[q.nom];
      if (!e || e.length < 3) continue;
      const regle = (ph.appareils || {})[q.nom];
      if (!regle && !(q.appareil && Number.isFinite(q.appareil.f))) continue; // (sans appareil d'Atelya : il replace lui-même)
      const a = { ...C.appareilParDefaut(q.largeur, q.hauteur), ...(q.appareil || {}), ...(regle || {}), x: e[0], y: e[1], cap: e[2] };
      if (![a.x, a.y, a.z, a.cap, a.tangage, a.f, a.u0, a.v0].every(Number.isFinite)) continue;
      rendu[q.nom] = { x: a.x, y: a.y, z: a.z, cap: a.cap, tangage: a.tangage, f: a.f, u0: a.u0, v0: a.v0, largeur: q.largeur };
    }
    return rendu;
  }

  /** Où en est une photo : pour la bande des vignettes et le badge posé sur la photo. */
  function etatPhoto(q) {
    const ph = etat.photos;
    if (ph.pieces[q.nom]) return { classe: "repondu", texte: nomPiece(ph.pieces[q.nom]) };
    if (ph.endroits[q.nom]) return { classe: "repondu", texte: placeChangee(q) ? "Place corrigée" : "Bonne place" };
    if (ph.passees.includes(q.nom)) return { classe: "passee", texte: "Passée" };
    return { classe: q.sorte === "controle" ? "" : "question", texte: "" };
  }

  /** L'appareil complet pour peindre la pièce sur la photo : la place montrée, et d'Atelya ce que le plan ne montre pas
   *  (hauteur, inclinaison, zoom). */
  function appareilMontre(q) {
    const e = placeMontree(q);
    if (!e) return null;
    const base = { ...(q.appareil || {}), ...((etat.photos.appareils || {})[q.nom] || {}) };
    const cap = e.length > 2 && e[2] !== null && e[2] !== undefined ? e[2] : base.cap;
    return cap === null || cap === undefined ? null : { ...base, x: e[0], y: e[1], cap };
  }

  /** Les touches du clavier montrées sur les boutons (1, 2, 3 pour les pièces ; O et N pour la place). */
  const touche = (t) => el("kbd", { texte: t });

  /** La photo en cours, EN GRAND au milieu (8/12/2026 au soir, NT : « un truc pro […] intuitif, beau ») ; le plan devient une
   *  petite carte dans le coin (un clic les échange) ; le panneau de droite pose la question. */
  function afficherPhoto() {
    const q = questionPhoto();
    const ph = etat.photos;
    $("photos").hidden = !q;
    $("scene-photo").hidden = !q;
    if (!q) etat.pleinPlan = false;
    document.body.classList.toggle("avec-photos", !!q);
    document.body.classList.toggle("phase-photos", !!q);
    document.body.classList.toggle("plan-en-grand", !!q && etat.pleinPlan);
    $("point").hidden = planFini();
    $("etape-compte").textContent = "";
    disposer();
    if (!q) { $("legende-plan").hidden = true; return; }
    const n = ph.questions.length;
    const faites = n - bilanPhotos().sans_reponse.length;
    $("photo-numero").textContent = `Photo ${ph.rang + 1} sur ${n}`;
    $("etape-compte").textContent = `${faites}/${n}`;
    $("photo-progres").firstElementChild.style.width = `${Math.round((100 * faites) / n)}%`;
    afficherBande();
    const img = $("scene-image");
    if (img.getAttribute("src") !== q.image) {
      img.classList.remove("arrive");
      void img.offsetWidth; // (relance l'animation d'arrivée)
      img.classList.add("arrive");
      img.src = q.image;
      fermerBulle();
      etat.survolPhoto = null;
    }
    const st = etatPhoto(q);
    $("scene-badge").textContent = st.texte ? "✓ " + st.texte : st.classe === "question" ? "À regarder" : "";
    $("scene-badge").className = st.classe === "repondu" ? "ok" : "";
    const choix = choixDePiece(q);
    $("photo-fondu").hidden = choix;
    $("photo-legende").hidden = choix;
    const zoneChoix = $("photo-choix"), actions = $("photo-actions"), raccourcis = $("photo-raccourcis");
    zoneChoix.innerHTML = "";
    actions.innerHTML = "";
    raccourcis.innerHTML = "";
    $("legende-plan").hidden = !etat.pleinPlan || etat.outil !== "photo" || etat.affichage === "3d";
    if (choix) {
      const possibles = piecesPossibles(q);
      $("photo-titre").textContent = "Dans quelle pièce ?";
      $("photo-aide").textContent = ph.autre ? "Touchez la bonne pièce sur le plan."
        : possibles.length > 1 ? "Atelya hésite entre ces pièces. Choisissez la bonne."
          : possibles.length ? "Atelya n'est pas sûr de la pièce. Est-ce bien celle-ci ?" : "Touchez la pièce sur le plan.";
      $("legende-plan").textContent = "Touchez la pièce où la photo est prise";
      possibles.forEach((id, k) => {
        const choisie = ph.pieces[q.nom] === id;
        zoneChoix.append(el("button", { class: "bouton" + (choisie ? " choisie" : ""), "data-touche": String(k + 1), onclick: () => choisirPiece(id),
          onmouseenter: () => { etat.survol = id; dessiner(); }, onmouseleave: () => { etat.survol = null; dessiner(); } },
        (choisie ? "✓ " : "") + nomPiece(id), ...(k < 9 ? [touche(String(k + 1))] : [])));
      });
      const autreChoisie = ph.pieces[q.nom] && !possibles.includes(ph.pieces[q.nom]);
      zoneChoix.append(el("button", { class: "bouton autre" + (autreChoisie ? " choisie" : ""),
        texte: autreChoisie ? "✓ " + nomPiece(ph.pieces[q.nom]) : "Une autre pièce…",
        onclick: () => { ph.autre = true; planEnGrand(true, "photo"); message("Touchez la bonne pièce sur le plan."); } }));
      raccourcis.append(touche("1"), possibles.length > 1 ? ` à ${Math.min(9, possibles.length)} pour choisir · ` : " pour choisir · ", touche("←"), " ", touche("→"), " photos");
    } else {
      const changee = placeChangee(q);
      const aPlacer = !q.proposition;
      const corrige = ph.corriger === q.nom;
      $("photo-titre").textContent = aPlacer ? "D'où est prise cette photo ?" : "La place est-elle bonne ?";
      $("photo-aide").textContent = aPlacer
        ? "Sur le plan, faites glisser l'appareil là où se tenait le photographe, puis tournez-le par son rond."
        : etat.pleinPlan
          ? "Faites glisser l'appareil sur le plan et tournez-le par son rond : la pièce peinte suit sur la photo. Arrêtez-vous quand elle se pose dessus."
          : corrige || changee
            ? "Réglez le zoom, la hauteur et l'inclinaison jusqu'à ce que la pièce peinte se pose sur la photo (la molette sur la photo règle aussi le zoom). La place et la direction : « Déplacer sur le plan »."
            : "Atelya a peint la pièce vue depuis sa place. Si la peinture se pose sur la photo (sol, murs, fenêtres), la place est bonne.";
      $("legende-plan").textContent = "Glissez l'appareil pour le déplacer · tirez son rond pour le tourner";
      if (changee || aPlacer || etat.pleinPlan || corrige) {
        actions.append(
          // (8/12/2026, NT bloqué : « je ne peux plus valider cette place ») rien n'a bougé : Valider garde la place d'Atelya
          el("button", { class: "bouton principal", "data-touche": "o", onclick: () => (changee ? validerPlace() : repondrePhoto(placeDAtelya(q), false, true)),
            ...(changee || !aPlacer ? {} : { disabled: "" }) }, "✓ Valider cette place", touche("O")),
          ...(aPlacer ? (etat.pleinPlan ? [] : [el("button", { class: "bouton", "data-touche": "n", onclick: () => planEnGrand(true, "photo") }, "Placer sur le plan", touche("N"))])
            : [...(etat.pleinPlan ? [] : [el("button", { class: "bouton", "data-touche": "n", onclick: () => planEnGrand(true, "photo") }, "Déplacer sur le plan", touche("N"))]),
              el("button", { class: "bouton", onclick: () => { delete ph.endroits[q.nom]; oublierReglage(q.nom); garderPhotos(); rafraichir(); }, ...(changee ? {} : { disabled: "" }) }, "Place d'Atelya")]));
      } else {
        actions.append(
          el("button", { class: "bouton principal", "data-touche": "o", onclick: () => repondrePhoto(placeDAtelya(q), false, true) }, "✓ Oui, c'est bon", touche("O")),
          el("button", { class: "bouton", "data-touche": "n", onclick: () => { ph.corriger = q.nom; rafraichir(); } }, "Non, je la corrige", touche("N")));
      }
      raccourcis.append(touche("O"), " oui · ", touche("N"), " non · ", touche("←"), " ", touche("→"), " photos");
      afficherLegende(q);
    }
    afficherReglages(q);
    $("photo-passer").textContent = ph.passees.includes(q.nom) ? "Passée (je ne sais pas)" : "Je ne sais pas";
    $("photo-passer").disabled = ph.passees.includes(q.nom);
    $("photo-precedente").disabled = ph.rang === 0;
    $("photo-suivante").disabled = ph.rang === n - 1;
    $("fondu").value = etat.fondu;
    const plan = $("photo-plan");
    plan.querySelector("h3").textContent = etat.pleinPlan ? "Le plan en grand" : "Le plan ne correspond pas à la photo ?";
    plan.querySelector("p").textContent = etat.pleinPlan
      ? "Corrigez avec les outils à gauche du plan. La photo, en haut à droite, suit chaque correction."
      : "Une porte murée, une fenêtre en plus : touchez-la sur la photo. Ou corrigez le plan en grand.";
    $("corriger-plan").textContent = etat.pleinPlan ? "Revenir à la photo en grand" : "Corriger le plan en grand";
    if (ph.cadree !== q.nom) { ph.cadree = q.nom; cadrerPhoto(); }
    placerScene();
    dessinerSquelette();
  }

  /** « Valider cette place » (après avoir déplacé l'appareil) : notée, la photo revient en grand, puis la suivante. */
  function validerPlace() {
    garderPhotos();
    etat.pleinPlan = false;
    etat.photos.cadree = null;
    toast("✓ Place notée");
    if (etat.outil !== "photo") etat.outil = "photo";
    allerALaSuivante();
  }

  /** Après un changement de disposition (photo en grand ↔ plan en grand, fenêtre redimensionnée) : tout se recadre. */
  function disposer() {
    const cle = [document.body.className, window.innerWidth, window.innerHeight].join("|");
    if (cle === etat.disposition) return;
    etat.disposition = cle;
    requestAnimationFrame(() => { placerScene(); ajuster(); });
  }

  /** La taille de la photo à l'écran (au pixel près, pour que la pièce peinte s'y pose exactement) et celle de la petite
   *  carte. Si la place le permet, la photo se range à gauche de la carte au lieu d'être cachée par elle. */
  function placerScene() {
    const q = questionPhoto();
    if (!q || $("scene-photo").hidden) return;
    const P = $("principal"), W = P.clientWidth, H = P.clientHeight;
    const cl = Math.round(Math.max(250, Math.min(400, 0.27 * W))), ch = Math.round(0.72 * cl);
    document.body.style.setProperty("--carte-l", cl + "px");
    document.body.style.setProperty("--carte-h", ch + "px");
    const r = q.largeur / q.hauteur;
    const tient = (l, h) => (l / h > r ? [h * r, h] : [l, l / r]);
    const cadre = $("scene-cadre");
    let taille, gauche = 0;
    if (etat.pleinPlan) taille = tient(Math.min(440, 0.34 * W), 0.42 * H);
    else {
      const hors = $("scene-cadre-hors");
      const L = hors.clientWidth - 36, Hh = hors.clientHeight - 26;
      const plein = tient(L, Hh), libre = document.body.classList.contains("carte-cachee") ? 0 : L - cl - 20;
      const serre = libre > 240 ? tient(libre, Hh) : [0, 0];
      if (serre[0] * serre[1] >= 0.72 * plein[0] * plein[1]) { taille = serre; gauche = Math.max(0, (libre - serre[0]) / 2); }
      else { taille = plein; gauche = Math.max(0, (L - plein[0]) / 2); }
    }
    cadre.style.width = Math.floor(taille[0]) + "px";
    cadre.style.height = Math.floor(taille[1]) + "px";
    cadre.style.marginLeft = Math.floor(gauche) + "px";
  }

  /** Les vignettes de toutes les photos : un clic y va ; la pastille dit où en est chacune. */
  function afficherBande() {
    const ph = etat.photos, bande = $("bande-photos");
    if (bande.childElementCount !== ph.questions.length || bande.dataset.de !== ph.questions.map((q) => q.nom).join("|")) {
      bande.innerHTML = "";
      bande.dataset.de = ph.questions.map((q) => q.nom).join("|");
      ph.questions.forEach((q, i) => {
        const b = el("button", { title: `Photo ${i + 1}`, onclick: () => { ph.rang = i; ph.autre = false; message(""); rafraichir(); } });
        b.style.backgroundImage = `url("${q.image}")`;
        bande.append(b);
      });
    }
    [...bande.children].forEach((b, i) => {
      const q = ph.questions[i];
      b.className = etatPhoto(q).classe + (i === ph.rang ? " ici" : "");
      if (i === ph.rang) b.scrollIntoView({ block: "nearest", inline: "nearest" });
    });
  }

  /** Sous la photo : ce que représente chaque couleur de la pièce peinte (seulement celles qu'on voit). */
  function afficherLegende(q) {
    const a = appareilMontre(q);
    const vue = a ? C.vuePhoto(etat.v.logement, a, q.largeur, q.hauteur, Math.max(6, Math.round(q.largeur / 150))) : null;
    const sortes = new Set(vue ? vue.sortes.filter(Boolean) : []);
    const leg = $("photo-legende");
    leg.innerHTML = "";
    for (const s of ["sol", "mur", "fenetre", "porte_fenetre", "porte"]) {
      if (!sortes.has(s)) continue;
      const pastille = el("i", { class: "pastille" });
      pastille.style.background = `rgb(${COULEURS_PHOTO[s].join(",")})`;
      leg.append(el("span", {}, pastille, NOMS_PHOTO[s]));
    }
  }

  /** Peint ce que l'appareil voit du logement (C.vuePhoto, 16/12/2026 : tout le logement, plus seulement la pièce fermée sur
   *  elle-même) sur un calque de la taille de la photo : chaque point de la couleur de ce qu'il touche, un trait blanc là où
   *  l'on passe d'une face à une autre (les angles, le pied des murs, le cadre des portes et fenêtres) ; la porte ou la
   *  fenêtre survolée (ou choisie) ressort, plus claire. */
  function peindre(cv, q, vue, survol = null) {
    if (cv.width !== q.largeur || cv.height !== q.hauteur) { cv.width = q.largeur; cv.height = q.hauteur; }
    const cx = cv.getContext("2d");
    cx.clearRect(0, 0, cv.width, cv.height);
    if (!vue) return;
    const { l, h, sortes, clair, cles, ids } = vue;
    const img = cx.createImageData(l, h), px = img.data;
    for (let k = 0; k < l * h; k++) {
      const s = sortes[k];
      if (!s) continue;
      const i = k % l, o = 4 * k;
      const bord = (i + 1 < l && sortes[k + 1] && cles[k + 1] !== cles[k]) || (k + l < l * h && sortes[k + l] && cles[k + l] !== cles[k]);
      const vise = ids[k] && (ids[k] === survol || ids[k] === etat.choisi);
      const [r, g, b] = COULEURS_PHOTO[s] || COULEURS_PHOTO.mur;
      const m = (c) => (bord ? 255 : Math.round(vise ? c + (255 - c) * 0.35 : c * clair[k]));
      px[o] = m(r); px[o + 1] = m(g); px[o + 2] = m(b); px[o + 3] = 255;
    }
    const petit = etat.calquePetit || (etat.calquePetit = document.createElement("canvas"));
    petit.width = l; petit.height = h;
    petit.getContext("2d").putImageData(img, 0, 0);
    cx.imageSmoothingEnabled = false;
    cx.drawImage(petit, 0, 0, l * vue.pas, h * vue.pas);
  }

  /** La pièce peinte sur la photo en grand, redessinée à chaque mouvement de l'appareil et à chaque correction du plan.
   *  Tout le calque est fondu avec la photo (réglette) ; il ressort quand on survole une porte ou une fenêtre. */
  function dessinerSquelette() {
    const q = etat.photos && etat.v ? questionPhoto() : null;
    if (!q) return;
    const a = !choixDePiece(q) ? appareilMontre(q) : null;
    const cv = $("scene-calque");
    peindre(cv, q, a ? C.vuePhoto(etat.v.logement, a, q.largeur, q.hauteur) : null, etat.survolPhoto);
    cv.style.opacity = String((etat.survolPhoto ? Math.max(etat.fondu, 75) : etat.fondu) / 100);
    dessinerPoignees(q, a);
  }

  // ---------- Le zoom, la hauteur et l'inclinaison de l'appareil (8/12/2026, NT : « il faudrait pouvoir régler le zoom ») ----------
  //
  // Trois réglettes sous les boutons, quand on corrige une place : ce que le plan ne montre pas. La molette sur la photo règle
  // aussi le zoom. Le réglage part avec les réponses (photos.appareils) : Atelya le garde tel quel.

  const enCorrection = (q) => !!q && !choixDePiece(q) && (etat.photos.corriger === q.nom || placeChangee(q));

  /** L'appareil complet de la photo (avec ce que l'écran règle), ou null s'il n'a pas encore de place. */
  function appareilComplet(q) {
    const a = appareilMontre(q);
    return a ? { ...C.appareilParDefaut(q.largeur, q.hauteur), ...a } : null;
  }

  function afficherReglages(q) {
    const bloc = $("photo-reglages"), a = q && appareilComplet(q);
    bloc.hidden = !a || !enCorrection(q);
    if (bloc.hidden) return;
    const hsp = hautPlafond();
    $("regle-zoom").value = String(130 - C.angleDeVue(a.f, q.largeur));
    $("regle-hauteur").max = String(Math.round((hsp - 0.1) * 100) / 100);
    $("regle-hauteur").value = String(a.z);
    $("regle-inclinaison").value = String(a.tangage);
    $("valeur-hauteur").textContent = formatM(a.z) + " m";
  }

  /** Une réglette bouge (ou la molette) : l'appareil de la photo prend ce réglage, la pièce est repeinte aussitôt. */
  function reglerAppareil(champ, valeur, garder = false) {
    const q = questionPhoto(), a = q && appareilComplet(q);
    if (!a) return;
    const ph = etat.photos;
    ph.endroits[q.nom] = placeMontree(q).slice(0, 3);
    if (ph.endroits[q.nom].length < 3 || ph.endroits[q.nom][2] === undefined) ph.endroits[q.nom][2] = a.cap;
    ph.appareils = ph.appareils || {};
    ph.appareils[q.nom] = { z: a.z, tangage: a.tangage, f: a.f, u0: a.u0, v0: a.v0, [champ]: valeur };
    if (ph.epingles) delete ph.epingles[q.nom]; // les coins posés ne tiennent plus
    ph.corriger = q.nom;
    if (champ === "z") $("valeur-hauteur").textContent = formatM(valeur) + " m";
    dessinerSquelette();
    dessiner();
    if (garder) { garderPhotos(); rafraichir(); }
  }

  // ---------- Régler l'appareil en posant les coins sur la photo (8/12/2026, NT : « peu importe où je place la caméra, […] la
  // pièce […] est fondamentalement plus petite que prévu ») ----------
  //
  // Le plan ne montre ni la hauteur de l'appareil, ni son inclinaison, ni son zoom. Les coins de la pièce peinte (sol, plafond,
  // fenêtres) sont des ronds blancs : on en glisse deux ou trois sur les vrais coins de la photo, et Atelya recalcule tout
  // l'appareil (C.calerSurEpingles). Un coin posé devient un point vert ; double-clic dessus pour l'enlever. L'appareil réglé
  // part avec les réponses (photos.appareils) : Atelya le garde tel quel.

  const RAYON_POIGNEE = 16; // px à l'écran : la distance où l'on attrape un coin

  const memeCoin = (c, d) => JSON.stringify(c.P) === JSON.stringify(d.P);
  const hautPlafond = () => etat.v.logement.hauteur_sous_plafond || 2.5;

  /** Les coins qu'on peut glisser sur la photo en cours (vide si la photo n'est pas en grand ou demande une pièce). */
  function poigneesDe(q, a) {
    if (!q || !a || choixDePiece(q) || etat.pleinPlan || $("scene-photo").hidden || !enCorrection(q)) return { coins: [], posees: [] };
    const posees = ((etat.photos.epingles || {})[q.nom] || {}).liste || [];
    const coins = C.coinsPeints(etat.v.logement, a, q.largeur, q.hauteur).filter((c) => !posees.some((e) => memeCoin(e, c)));
    return { coins, posees };
  }

  function dessinerPoignees(q, a) {
    const cv = $("scene-poignees");
    if (!cv) return;
    if (cv.width !== q.largeur || cv.height !== q.hauteur) { cv.width = q.largeur; cv.height = q.hauteur; }
    const cx = cv.getContext("2d");
    cx.clearRect(0, 0, cv.width, cv.height);
    const { coins, posees } = poigneesDe(q, a);
    const r = $("scene-calque").getBoundingClientRect();
    const k = r.width ? q.largeur / r.width : 1; // pixels de la photo par pixel d'écran
    const tire = etat.tireCoin && etat.tireCoin.nom === q.nom ? etat.tireCoin : null;
    const forme = (c, r) => { cx.beginPath(); cx.arc(c.uv[0], c.uv[1], r, 0, 2 * Math.PI); };
    for (const c of coins) {
      if (tire && memeCoin(tire.poignee, c)) continue;
      forme(c, 6 * k);
      cx.lineWidth = 2.5 * k;
      cx.strokeStyle = "rgba(0, 0, 0, .55)";
      cx.stroke();
      cx.lineWidth = 1.6 * k;
      cx.strokeStyle = "#fff";
      cx.stroke();
    }
    const vertes = tire ? [...posees.filter((e) => !memeCoin(e, tire.poignee)), { ...tire.poignee, uv: tire.uv }] : posees;
    for (const e of vertes) {
      forme(e, 6.5 * k);
      cx.fillStyle = "#34d399";
      cx.fill();
      cx.lineWidth = 2 * k;
      cx.strokeStyle = "#fff";
      cx.stroke();
    }
  }

  /** Le coin sous le doigt : un point vert déjà posé d'abord, sinon un rond blanc ; null si rien à moins de RAYON_POIGNEE. */
  function poigneeSous(ev) {
    const q = questionPhoto();
    const a = q && !choixDePiece(q) ? appareilMontre(q) : null;
    const { coins, posees } = poigneesDe(q, a);
    if (!coins.length && !posees.length) return null;
    const r = $("scene-calque").getBoundingClientRect();
    if (!r.width) return null;
    const k = q.largeur / r.width;
    const u = (ev.clientX - r.left) * k, v = (ev.clientY - r.top) * k;
    let mieux = null, dmin = RAYON_POIGNEE * k;
    for (const [liste, posee] of [[posees, true], [coins, false]]) {
      for (const c of liste) {
        const d = Math.hypot(c.uv[0] - u, c.uv[1] - v);
        if (d < dmin) { dmin = d; mieux = { poignee: { P: c.P }, uv: c.uv, posee }; }
      }
      if (mieux) break;
    }
    return mieux ? { ...mieux, q, a, u, v } : null;
  }

  /** Recalcule l'appareil d'après les coins posés (« base » = l'appareil d'avant le premier coin) et le montre. */
  function caleAppareil(q, base, liste) {
    const ph = etat.photos;
    if (!liste.length) {
      oublierReglage(q.nom);
      ph.endroits[q.nom] = [base.x, base.y, base.cap];
      if (q.proposition && !placeChangee(q)) delete ph.endroits[q.nom];
      return;
    }
    const { appareil: s } = C.calerSurEpingles(base, liste, q.largeur, q.hauteur, hautPlafond());
    const r = (x, n) => Math.round(x * 10 ** n) / 10 ** n;
    ph.endroits[q.nom] = [r(s.x, 3), r(s.y, 3), r(((s.cap % 360) + 360) % 360, 1)];
    ph.appareils = ph.appareils || {};
    ph.appareils[q.nom] = { z: r(s.z, 3), tangage: r(s.tangage, 2), f: r(s.f, 1), u0: r(s.u0, 1), v0: r(s.v0, 1) };
  }

  function appuiCoin(ev) {
    if (ev.button !== 0) return;
    const t = poigneeSous(ev);
    if (!t) return;
    ev.preventDefault();
    ev.stopPropagation();
    const ph = etat.photos;
    const ep = (ph.epingles || {})[t.q.nom];
    const base = ep && ep.base ? ep.base : { ...C.appareilParDefaut(t.q.largeur, t.q.hauteur), ...t.a };
    const autres = ep ? ep.liste.filter((e) => !memeCoin(e, t.poignee)) : [];
    etat.tireCoin = { nom: t.q.nom, poignee: t.poignee, uv: t.uv, base, autres, depart: [ev.clientX, ev.clientY], bouge: false };
    ph.corriger = t.q.nom;
    fermerBulle();
    $("scene-calque").setPointerCapture(ev.pointerId);
    $("scene-calque").style.cursor = "grabbing";
  }

  function glisseCoin(ev) {
    const g = etat.tireCoin, q = questionPhoto();
    if (!g || !q || q.nom !== g.nom) return false;
    if (Math.hypot(ev.clientX - g.depart[0], ev.clientY - g.depart[1]) < 3 && !g.bouge) return true;
    g.bouge = true;
    const r = $("scene-calque").getBoundingClientRect(), k = q.largeur / r.width;
    g.uv = [Math.round((ev.clientX - r.left) * k * 10) / 10, Math.round((ev.clientY - r.top) * k * 10) / 10];
    if (!g.attente) {
      g.attente = requestAnimationFrame(() => {
        g.attente = null;
        if (etat.tireCoin !== g) return;
        caleAppareil(q, g.base, [...g.autres, { ...g.poignee, uv: g.uv }]);
        dessinerSquelette();
        dessiner();
      });
    }
    return true;
  }

  function relacheCoin() {
    const g = etat.tireCoin, q = questionPhoto();
    if (!g) return false;
    etat.tireCoin = null;
    if (g.attente) cancelAnimationFrame(g.attente);
    etat.ignorerClic = true;
    if (!g.bouge || !q || q.nom !== g.nom) { dessinerSquelette(); return true; }
    const liste = [...g.autres, { ...g.poignee, uv: g.uv }];
    caleAppareil(q, g.base, liste);
    etat.photos.epingles = etat.photos.epingles || {};
    etat.photos.epingles[q.nom] = { base: g.base, liste };
    garderPhotos();
    rafraichir();
    return true;
  }

  /** Double-clic sur un point vert : ce coin est enlevé, l'appareil se recalcule avec les autres. */
  function enleverCoin(ev) {
    const t = poigneeSous(ev);
    if (!t || !t.posee) return;
    const ep = etat.photos.epingles[t.q.nom];
    ep.liste = ep.liste.filter((e) => !memeCoin(e, t.poignee));
    caleAppareil(t.q, ep.base, ep.liste);
    if (!ep.liste.length) delete etat.photos.epingles[t.q.nom];
    garderPhotos();
    rafraichir();
    toast("Coin enlevé");
  }

  // ---------- Corriger le plan en touchant la photo (8/12/2026, NT : « des portes qui ont été […] enlevées […] je peux le
  // voir qu'à l'étape des photos ») ----------
  //
  // Une porte ou une fenêtre peinte : la toucher ouvre une bulle « Enlever » / « C'est une fenêtre »… Un mur peint : « Ajouter
  // ici une porte, une fenêtre, une porte-fenêtre », posée à l'endroit touché. Le plan corrigé part avec les réponses ; Atelya
  // replace alors les photos des pièces touchées et les remontre.

  /** Ce qui est sous le doigt sur la photo en grand (voir C.pointDeLaPhoto), ou null. */
  function pointSurPhoto(ev) {
    const q = questionPhoto();
    if (!q || choixDePiece(q) || etat.pleinPlan) return null;
    const a = appareilMontre(q);
    if (!a) return null;
    const r = $("scene-calque").getBoundingClientRect();
    if (!r.width || !r.height) return null;
    const u = ((ev.clientX - r.left) * q.largeur) / r.width, v = ((ev.clientY - r.top) * q.hauteur) / r.height;
    return C.pointDeLaPhoto(etat.v.logement, a, q.largeur, q.hauteur, u, v);
  }

  function fermerBulle() {
    $("photo-bulle").hidden = true;
  }

  /** Une correction faite depuis la photo : on le dit, et on rappelle qu'Atelya replacera les photos. */
  function corrigeDepuisLaPhoto(correction, texte) {
    const ok = corriger(correction, texte);
    fermerBulle();
    toast(ok ? `${texte} Atelya replacera les photos quand vous terminerez.` : $("message").textContent || "Correction impossible ici.");
    return ok;
  }

  function ouvrirBulle(t, ev) {
    const b = $("photo-bulle"), r = $("scene-photo").getBoundingClientRect();
    b.innerHTML = "";
    const fermer = el("button", { class: "fermer", title: "Fermer", "aria-label": "Fermer", texte: "×", onclick: fermerBulle });
    if (t.sorte === "ouverture") {
      const o = (etat.v.logement.ouvertures || []).find((x) => x.id === t.id);
      if (!o) return;
      etat.choisi = o.id;
      const nom = NOMS_OUVERTURES[o.type] || "Ouverture";
      b.append(fermer, el("h4", { texte: `${nom} de ${formatM(o.largeur)} m` }), el("div", { class: "ligne" },
        el("button", { class: "bouton danger", texte: "Enlever", onclick: () => { if (corrigeDepuisLaPhoto((x) => C.supprimer(x, o.id), `${nom} enlevée.`)) etat.choisi = null; } }),
        ...Object.entries(NOMS_OUVERTURES).filter(([k]) => k !== o.type).map(([k, autre]) => el("button", { class: "bouton", texte: `C'est une ${autre.toLowerCase()}`,
          onclick: () => corrigeDepuisLaPhoto((x) => C.modifierOuverture(x, o.id, { type: k }), `Changée en ${autre.toLowerCase()}.`) }))));
    } else {
      etat.choisi = null;
      b.append(fermer, el("h4", { texte: "Ajouter sur ce mur, ici :" }), el("div", { class: "ligne" },
        ...Object.entries(NOMS_OUVERTURES).map(([k, nom]) => el("button", { class: "bouton", texte: nom, onclick: () => {
          const m = C.murLePlusProche(etat.v.logement, t.point, 0.6);
          if (!m) { fermerBulle(); toast("Pas de mur du plan à cet endroit."); return; }
          if (corrigeDepuisLaPhoto((x) => C.ajouterOuverture(x, m.id, k, m.le_long), `${nom} ajoutée.`)) {
            const os = etat.v.logement.ouvertures;
            etat.choisi = os[os.length - 1].id;
            rafraichir();
          }
        } }))));
    }
    const x = Math.max(150, Math.min(r.width - 150, ev.clientX - r.left)), y = ev.clientY - r.top;
    b.classList.toggle("dessous", y < 170);
    b.style.left = x + "px";
    b.style.top = y + "px";
    b.hidden = false;
    rafraichir(); // la porte ou la fenêtre touchée s'allume aussi sur le plan
  }

  /** Le plan en grand (la photo passe dans le coin, toujours peinte) ou la photo en grand (le plan en petite carte). */
  function planEnGrand(oui, outil = "photo") {
    if (!etat.photos) return;
    etat.pleinPlan = oui;
    fermerBulle();
    if (!oui) { etat.choisi = null; etat.photos.cadree = null; if (etat.affichage === "3d" || etat.affichage === "plan") etat.affichage = "deux"; }
    changerOutil(oui ? outil : "photo");
  }

  let minuterieToast = null;
  /** Un court message en bas de l'écran (« ✓ Noté »), qui s'efface seul. */
  function toast(texte) {
    const t = $("toast");
    t.textContent = texte;
    t.classList.add("vu");
    clearTimeout(minuterieToast);
    minuterieToast = setTimeout(() => t.classList.remove("vu"), 2800);
  }

  // ---------- Toutes les photos d'un coup ----------

  /** Les photos placées par Atelya et pas encore regardées : « Les autres sont bonnes » garde leur place. */
  const aConfirmer = () => {
    const sans = new Set(bilanPhotos().sans_reponse);
    return etat.photos.questions.filter((q) => sans.has(q.nom) && !choixDePiece(q) && q.proposition);
  };

  function ouvrirEnsemble() {
    const ph = etat.photos;
    if (!ph) return;
    fermerBulle();
    const grille = $("ensemble-grille");
    grille.innerHTML = "";
    ph.questions.forEach((q, i) => {
      const st = etatPhoto(q);
      const cv = el("canvas");
      const a = choixDePiece(q) ? null : appareilMontre(q);
      if (a) peindre(cv, q, C.vuePhoto(etat.v.logement, a, q.largeur, q.hauteur, Math.max(4, Math.round(q.largeur / 200))));
      const etiquette = st.texte ? "✓ " + st.texte : choixDePiece(q) ? "Quelle pièce ?" : "À regarder";
      grille.append(el("div", { class: "carte-photo", title: `Photo ${i + 1}`, onclick: () => { $("ensemble").hidden = true; ph.rang = i; ph.autre = false; message(""); rafraichir(); } },
        el("img", { src: q.image, alt: `Photo ${i + 1}` }), cv, el("span", { class: st.classe === "repondu" ? "ok" : "question", texte: `${i + 1} · ${etiquette}` })));
    });
    const n = aConfirmer().length;
    $("ensemble-toutes").disabled = !n;
    $("ensemble-toutes").textContent = !n ? "✓ Toutes les places ont une réponse" : n === 1 ? "✓ La place non regardée est bonne" : `✓ Les ${n} places non regardées sont bonnes`;
    $("ensemble-texte").textContent = "Sur chaque photo, la pièce peinte par Atelya. Si elle se pose sur la photo, sa place est bonne. Cliquez une photo pour la regarder en grand.";
    $("ensemble").hidden = false;
  }

  function toutesBonnes() {
    const liste = aConfirmer();
    for (const q of liste) etat.photos.endroits[q.nom] = placeDAtelya(q);
    garderPhotos();
    $("ensemble").hidden = true;
    toast(liste.length > 1 ? `✓ ${liste.length} places notées bonnes` : "✓ Place notée bonne");
    allerALaSuivante();
  }

  // ---------- La visite guidée, au premier passage ----------

  const CLE_VISITE = "atelya-visite-vue";
  const VISITE = [
    { titre: "Le plan", texte: "Atelya a lu votre plan. Les pastilles orange sont ses doutes : regardez-les une par une et corrigez sur le plan (les outils sont à gauche). Puis « Terminer le plan »." },
    { titre: "Les photos", texte: "Chaque photo s'affiche en grand, avec la pièce peinte telle qu'Atelya la voit. Si la peinture se pose sur la photo, « Oui » (touche O). Sinon « Non » : vous déplacez l'appareil sur le plan." },
    { titre: "Le plan ne colle pas à la photo ?", texte: "Une porte murée, une fenêtre en plus : touchez-la sur la photo pour l'enlever ou en ajouter une. Atelya replace les photos quand vous terminez." },
  ];

  function visite(k = 0) {
    if (k >= VISITE.length) {
      $("visite").hidden = true;
      try { localStorage.setItem(CLE_VISITE, "1"); } catch (e) { /* tant pis */ }
      return;
    }
    $("visite-numero").textContent = `${k + 1} sur ${VISITE.length}`;
    $("visite-titre").textContent = VISITE[k].titre;
    $("visite-texte").textContent = VISITE[k].texte;
    $("visite-points").innerHTML = "";
    VISITE.forEach((_, i) => $("visite-points").append(el("i", { class: i === k ? "ici" : "" })));
    $("visite-suite").textContent = k === VISITE.length - 1 ? "C'est parti" : "Suivant";
    $("visite-suite").onclick = () => visite(k + 1);
    $("visite").hidden = false;
  }

  function visiteSiPremiereFois() {
    let vue = true;
    try { vue = !!localStorage.getItem(CLE_VISITE); } catch (e) { /* pas de mémoire : pas de visite */ }
    if (!vue) visite(0);
  }

  // ---------- Le logement en 3D (8/12/2026) : dessiné ici, sans bibliothèque ; glisser pour tourner autour ----------

  function vue3D() {
    const r = canvas.getBoundingClientRect();
    const v3 = etat.vue3d || (etat.vue3d = { cap: 62, pente: 42, zoom: 1, dx: 0, dy: 0, echelle: null });
    const base = C.vueDeLaMaquette(etat.v.logement, [r.width, r.height], v3.cap, v3.pente);
    if (!v3.echelle) v3.echelle = base.echelle; // la taille reste la même quand on tourne
    const k = v3.echelle * v3.zoom, f = k / base.echelle;
    return { ...base, echelle: k, decalage: [base.decalage[0] * f + v3.dx, base.decalage[1] * f + v3.dy] };
  }

  function dessiner3D(dpr) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const r = canvas.getBoundingClientRect();
    const fond = ctx.createLinearGradient(0, 0, 0, r.height);
    fond.addColorStop(0, "#161b25");
    fond.addColorStop(1, "#0b0e13");
    ctx.fillStyle = fond;
    ctx.fillRect(0, 0, r.width, r.height);
    const lg = etat.v.logement;
    const sols = new Map((lg.pieces || []).map((p) => [p.id, p.sol && /parquet/.test(p.sol.matiere || "") ? [200, 164, 118] : [214, 210, 202]]));
    const teinte = (c, k) => `rgb(${c.map((x) => Math.round(x * k)).join(",")})`;
    const faces = C.maquette3D(lg, vue3D());
    ctx.lineJoin = "round";
    const centres = new Map();
    for (const f of faces) {
      chemin(f.points);
      ctx.fillStyle = f.sorte === "sol" ? teinte(sols.get(f.piece) || [214, 210, 202], etat.survol === f.piece ? 1.12 : 0.95)
        : f.sorte === "mur" ? teinte([236, 239, 244], f.clair) : f.sorte === "dessus" ? "#6f7889" : "rgba(125, 211, 252, .5)";
      ctx.fill();
      ctx.lineWidth = 1;
      ctx.strokeStyle = f.sorte === "vitre" ? "rgba(186, 230, 253, .85)" : f.sorte === "sol" ? "rgba(60, 50, 40, .35)" : "rgba(20, 25, 35, .4)";
      ctx.stroke();
      if (f.sorte === "sol") centres.set(f.piece, f.points.reduce((s, p) => [s[0] + p[0] / f.points.length, s[1] + p[1] / f.points.length], [0, 0]));
    }
    ctx.font = '600 12px "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif';
    const places = [];
    for (const p of [...(lg.pieces || [])].sort((a, b) => C.surfacePolygone(b.contour) - C.surfacePolygone(a.contour))) {
      const c = centres.get(p.id);
      if (!c) continue;
      const larg = ctx.measureText(p.nom).width + 16, rect = [c[0] - larg / 2, c[1] - 11, larg, 22];
      if (places.some((q) => rect[0] < q[0] + q[2] && q[0] < rect[0] + rect[2] && rect[1] < q[1] + q[3] && q[1] < rect[1] + rect[3])) continue;
      places.push(rect);
      etiquette(rect, [p.nom], false);
    }
  }

  // ---------- Les actions de l'élément choisi, à côté de lui sur le plan ----------

  function afficherActions() {
    const boite = $("actions-element");
    boite.innerHTML = "";
    const t = etat.choisi && etat.v && trouverElement(etat.choisi);
    const visible = !!t && t.genre !== "piece" && etat.outil === "choisir" && etat.affichage !== "plan" && etat.affichage !== "3d" && !(etat.photos && !etat.pleinPlan);
    boite.hidden = !visible;
    if (!visible) return;
    const { genre, e } = t;
    const b = (texte, f, classe = "bouton") => el("button", { class: classe, texte, onclick: f });
    if (genre === "ouverture") {
      boite.append(...Object.entries(NOMS_OUVERTURES).map(([k, nom]) => {
        const x = b(nom, () => corriger((v) => C.modifierOuverture(v, e.id, { type: k }), `C'est une ${nom.toLowerCase()}.`));
        x.setAttribute("aria-pressed", String(k === e.type));
        return x;
      }), b("Enlever", supprimerChoisi, "bouton danger"));
    } else if (genre === "mur") {
      boite.append(el("span", { texte: `Mur de ${formatM(C.longueur(e.debut, e.fin))} m` }), b("Couper", () => changerOutil("couper")),
        b("Enlever un morceau", () => changerOutil("morceau")), b("Supprimer", supprimerChoisi, "bouton danger"));
    } else if (genre === "meuble") {
      const tourner = (pas) => corriger((x) => C.modifierMeuble(x, e.id, { face: ((e.face + pas + 540) % 360) - 180 }), "Meuble tourné.");
      boite.append(el("span", { texte: C.MEUBLES[e.categorie] || "Meuble" }), b("↺ 90°", () => tourner(90)), b("↻ 90°", () => tourner(-90)),
        b("Supprimer", supprimerChoisi, "bouton danger"));
    }
    placerActions();
  }

  /** Les actions suivent l'élément quand on déplace ou zoome le plan ; cachées pendant qu'on le fait glisser. */
  function placerActions() {
    const boite = $("actions-element");
    if (boite.hidden || !etat.v) return;
    const f = etat.choisi && formeDe(etat.choisi);
    let pts = f ? f.points : null;
    if (!pts) { const m = (etat.v.logement.meubles || []).find((x) => x.id === etat.choisi); pts = m ? C.empreinteMeuble(m).map(px) : null; }
    if (!pts || etat.glisse) { boite.style.visibility = "hidden"; return; }
    const r = rectangleDe(pts), z = etat.vue.zoom;
    const x = (r[0] + r[2] / 2) * z + etat.vue.dx, haut = r[1] * z + etat.vue.dy, bas = (r[1] + r[3]) * z + etat.vue.dy;
    const dessous = haut < 80;
    boite.style.visibility = "";
    const demi = boite.offsetWidth / 2 + 10;
    boite.style.left = Math.max(72 + demi, Math.min(canvas.clientWidth - demi, x)) + "px";
    boite.style.top = (dessous ? bas + 12 : haut - 12) + "px";
    boite.style.transform = dessous ? "translate(-50%, 0)" : "translate(-50%, -100%)";
  }

  /** Cadre le plan sur ce qui compte pour la photo en cours : les pièces possibles, ou la pièce de l'appareil. */
  function cadrerPhoto() {
    const q = questionPhoto();
    if (!q || !etat.image || (etat.outil !== "photo" && !etat.pleinPlan)) return false;
    let pts = [];
    if (choixDePiece(q)) pts = piecesPossibles(q).flatMap((id) => pieceDe(id).contour);
    else {
      const e = placeMontree(q);
      const p = e && (etat.v.logement.pieces || []).find((x) => C.dansPolygone([e[0], e[1]], x.contour));
      pts = p ? p.contour : pieceDe(q.piece) ? pieceDe(q.piece).contour : e ? [[e[0] - 2, e[1] - 2], [e[0] + 2, e[1] + 2]] : [];
    }
    if (!pts.length) return false;
    cadrer(rectangleDe(pts.map(px)), etat.pleinPlan ? 7 : 3);
    return true;
  }

  function allerALaPhoto(sens) {
    const ph = etat.photos;
    if (!ph) return;
    ph.rang = Math.min(ph.questions.length - 1, Math.max(0, ph.rang + sens));
    ph.autre = false;
    message("");
    if (etat.outil !== "photo") changerOutil("photo"); else rafraichir();
  }

  /** Après une réponse : la photo suivante qui attend encore une réponse (sinon on reste, et on le dit). */
  function allerALaSuivante() {
    const ph = etat.photos;
    const sans = new Set(bilanPhotos().sans_reponse);
    const ordre = [...ph.questions.keys()].map((k) => (ph.rang + 1 + k) % ph.questions.length);
    const i = ordre.find((k) => sans.has(ph.questions[k].nom));
    ph.autre = false;
    ph.corriger = null;
    if (i === undefined) { message("Toutes les photos ont une réponse : cliquez sur « Terminer les photos »."); rafraichir(); return; }
    ph.rang = i;
    message("");
    rafraichir();
  }

  /** La réponse pour la photo en cours : un endroit [x, y, cap], « je ne sais pas » (passer), ou rien (effacer). */
  function repondrePhoto(endroit, passer = false, suivante = false) {
    const q = questionPhoto();
    if (!q) return;
    const ph = etat.photos;
    delete ph.endroits[q.nom];
    delete ph.pieces[q.nom];
    oublierReglage(q.nom);
    ph.passees = ph.passees.filter((n) => n !== q.nom);
    if (endroit) ph.endroits[q.nom] = endroit;
    else if (passer) ph.passees.push(q.nom);
    garderPhotos();
    if (suivante) toast(endroit ? "✓ Noté" : "Photo passée");
    if (suivante) allerALaSuivante(); else rafraichir();
  }

  /** Atelya hésitait : la pièce choisie (bouton ou plan). Un court instant pour voir le choix, puis la photo suivante. */
  function choisirPiece(id) {
    const q = questionPhoto();
    if (!q || !pieceDe(id)) return;
    const ph = etat.photos;
    delete ph.endroits[q.nom];
    oublierReglage(q.nom);
    ph.passees = ph.passees.filter((n) => n !== q.nom);
    ph.pieces[q.nom] = id;
    ph.autre = false;
    etat.pleinPlan = false;
    garderPhotos();
    rafraichir();
    message("");
    toast(`✓ ${nomPiece(id)}`);
    const nom = q.nom;
    setTimeout(() => { if (questionPhoto() && questionPhoto().nom === nom) allerALaSuivante(); }, 450);
  }

  /** L'appareil de la photo en cours, sur l'écran : son corps, et le rond qui sert à le tourner (pixels d'écran). */
  function appareilALEcran() {
    const q = questionPhoto();
    if (!q || choixDePiece(q) || etat.outil !== "photo") return null;
    const e = placeMontree(q);
    if (!e) return null;
    const cap = (e[2] ?? 90) * Math.PI / 180;
    const ecran = (m) => { const p = px(m); return [p[0] * etat.vue.zoom + etat.vue.dx, p[1] * etat.vue.zoom + etat.vue.dy]; };
    return { e, corps: ecran([e[0], e[1]]), rond: ecran([e[0] + LONGUEUR_CONE * Math.cos(cap), e[1] + LONGUEUR_CONE * Math.sin(cap)]) };
  }

  /** Ce que touche un appui sur le plan pendant les photos : le rond (tourner), le corps (déplacer), ou rien. */
  function toucheAppareil(ev) {
    const a = appareilALEcran();
    if (!a) return null;
    const r = canvas.getBoundingClientRect();
    const x = ev.clientX - r.left, y = ev.clientY - r.top;
    if (Math.hypot(a.rond[0] - x, a.rond[1] - y) <= 14) return "tourner";
    if (Math.hypot(a.corps[0] - x, a.corps[1] - y) <= 18) return "deplacer";
    return null;
  }

  /** Sur le plan, pendant les photos : les pièces possibles (choix de pièce), ou l'appareil et ce qu'il voit (un cône),
   *  avec, en pâle, la place d'Atelya quand la personne l'a déplacé. À la fin : où Atelya a rangé chaque photo. */
  function dessinerPhotos(trait) {
    if (etat.photos) dessinerSquelette();
    const ph = etat.photos;
    const places = etat.suite && etat.suite.phase === "fini" ? etat.suite.places || [] : [];
    const appareil = (e, couleur, opacite, q) => {
      const cap = (e[2] ?? 90) * Math.PI / 180;
      const base = (q && q.appareil) || {};
      const l = q ? q.largeur : 1000, f = base.f || 0.5 * l, u0 = base.u0 ?? l / 2;
      const demi = Math.max(Math.atan2(u0, f), Math.atan2(l - u0, f)); // le demi-champ de l'appareil
      const L = LONGUEUR_CONE;
      const o = px([e[0], e[1]]);
      const cote = (s) => px([e[0] + L * Math.cos(cap + s * demi), e[1] + L * Math.sin(cap + s * demi)]);
      ctx.save();
      ctx.globalAlpha = opacite;
      const g = cote(1), d = cote(-1);
      ctx.beginPath();
      ctx.moveTo(o[0], o[1]);
      ctx.lineTo(g[0], g[1]);
      ctx.lineTo(d[0], d[1]);
      ctx.closePath();
      const degrade = ctx.createRadialGradient(o[0], o[1], 0, o[0], o[1], Math.hypot(g[0] - o[0], g[1] - o[1]));
      degrade.addColorStop(0, `rgba(${couleur}, .55)`);
      degrade.addColorStop(1, `rgba(${couleur}, .08)`);
      ctx.fillStyle = degrade;
      ctx.fill();
      ctx.lineWidth = 1.5 * trait;
      ctx.strokeStyle = `rgba(${couleur}, .9)`;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(o[0], o[1], 9 * trait, 0, 2 * Math.PI);
      ctx.fillStyle = `rgb(${couleur})`;
      ctx.fill();
      ctx.lineWidth = 2.5 * trait;
      ctx.strokeStyle = "#0d1015";
      ctx.stroke();
      ctx.restore();
    };
    for (const p of places) { // à la fin de l'enchaînement : où Atelya a rangé chaque photo, avec son numéro
      appareil([p.x, p.y, p.cap], "52, 211, 153", 0.85, null);
      const a = px([p.x, p.y]);
      const numero = (String(p.nom).match(/(\d+)\D*$/) || [null, String(p.nom)])[1].replace(/^0+(?=\d)/, "");
      ctx.font = `700 ${10 * trait}px "Segoe UI", sans-serif`;
      ctx.textAlign = "center";
      ctx.fillStyle = "#06281c";
      ctx.fillText(numero, a[0], a[1] + 3.5 * trait);
    }
    if (!ph) return;
    const q = questionPhoto();
    if (!q) return;
    if (choixDePiece(q)) {
      const possibles = new Set(piecesPossibles(q));
      for (const p of etat.v.logement.pieces || []) {
        const choisie = ph.pieces[q.nom] === p.id, survolee = etat.survol === p.id;
        if (!possibles.has(p.id) && !choisie && !survolee) continue;
        chemin(p.contour.map(px));
        ctx.fillStyle = choisie ? "rgba(52, 211, 153, .30)" : survolee ? "rgba(91, 140, 255, .38)" : "rgba(91, 140, 255, .16)";
        ctx.fill();
        ctx.lineWidth = (choisie || survolee ? 3 : 2) * trait;
        ctx.strokeStyle = choisie ? "#34d399" : "#5b8cff";
        ctx.stroke();
      }
      return;
    }
    const e = placeMontree(q);
    if (!e) return;
    const d = placeDAtelya(q);
    if (d && placeChangee(q) && q.proposition) appareil(d, "245, 165, 36", 0.45, q); // la place d'Atelya, en pâle
    appareil(e, placeChangee(q) ? "52, 211, 153" : "91, 140, 255", 1, q);
    const cap = (e[2] ?? 90) * Math.PI / 180;
    const bout = px([e[0] + LONGUEUR_CONE * Math.cos(cap), e[1] + LONGUEUR_CONE * Math.sin(cap)]);
    ctx.beginPath(); // le rond pour tourner l'appareil
    ctx.arc(bout[0], bout[1], 7 * trait, 0, 2 * Math.PI);
    ctx.fillStyle = "#fff";
    ctx.fill();
    ctx.lineWidth = 2.5 * trait;
    ctx.strokeStyle = placeChangee(q) ? "#34d399" : "#5b8cff";
    ctx.stroke();
  }

  // ---------- Le plan, puis les photos : l'enchaînement ----------
  //
  // Quand le client a déposé des photos (verification.photos.a_suivre), « Terminer » sur le plan ne ferme rien : l'écran
  // remet le plan vérifié à Atelya, attend pendant qu'il range les photos dessus (environ une minute), puis affiche ses
  // questions (« d'où est prise cette photo ? ») ou dit qu'il n'y en a pas. Atelya parle soit par le service à côté de
  // l'écran (?service=…, interrogé chaque seconde), soit par le site (message « photos »). Textes : C.suitePhotos.

  let veille = null; // la prochaine question « où en es-tu ? » posée à Atelya
  let rates = 0;     // demandes restées sans réponse, à la suite
  const planFini = () => !!(etat.photos && etat.photos.seules) || !!(etat.suite && etat.suite.phase !== "plan");

  async function parler(chemin, corps) {
    const r = await fetch(service + chemin, corps === undefined ? { cache: "no-store" }
      : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.erreur || `Atelya a répondu ${r.status}`);
    return d;
  }

  function surveiller() {
    clearTimeout(veille);
    if (!service || !etat.suite) return;
    parler("/etat").then((s) => { rates = 0; suiteRecue(s); }, () => {
      if (++rates < 6) veille = setTimeout(surveiller, 1000);
      else suiteRecue({ etape: "erreur", retour: etat.suite.phase === "plan" ? "plan" : "questions", sans_reponse: true,
                        erreur: "Atelya ne répond plus. Sa fenêtre a peut-être été fermée : relancez-le, puis rouvrez cette page." });
    });
  }

  /** Le panneau d'attente : `a` vient de C.suitePhotos (null = le fermer). */
  function montrerAttente(a, s = {}) {
    $("fond-attente").hidden = !a;
    if (!a) return;
    $("attente").className = a.phase === "fini" ? "fini" : a.phase === "erreur" ? "erreur" : "";
    $("attente-titre").textContent = a.titre;
    $("attente-texte").textContent = a.texte;
    $("attente-barre").hidden = a.phase !== "calcul" || a.part === null;
    $("attente-part").style.width = Math.round(100 * (a.part || 0)) + "%";
    const depuis = s.secondes ? ` · ${Math.round(s.secondes)} s` : "";
    $("attente-detail").textContent = a.phase === "calcul" ? (s.detail || "Atelya se prépare…") + depuis : "";
    $("attente-fermer").hidden = a.phase === "calcul";
    $("attente-fermer").textContent = a.phase === "erreur" ? "Fermer" : (etat.suite && (etat.suite.places || []).length) ? "Voir les photos sur le plan" : "Revoir le plan";
  }

  /** Atelya dit où il en est (s : voir C.suitePhotos) : on attend, on pose ses questions, ou c'est fini. */
  function suiteRecue(s) {
    if (!etat.suite || !etat.v) return;
    const a = C.suitePhotos(s);
    if (a.phase === "plan") return;
    clearTimeout(veille);
    const st = etat.suite;
    if (s.total) st.nombre = s.total;
    if (s.tour) st.tour = s.tour;
    if (a.phase === "erreur") {
      if (!s.sans_reponse || st.phase === "calcul") st.phase = a.retour;
      montrerAttente(a);
      recalculer();
      rafraichir();
      return;
    }
    st.phase = a.phase;
    etat.choisi = null;
    etat.fait = null;
    if (a.phase === "questions") {
      etat.photos = { questions: a.questions, seules: true, rang: 0, endroits: {}, passees: [], pieces: {}, appareils: {}, epingles: {} };
      reprendrePhotos();
      etat.outil = "photo";
      etat.pleinPlan = false;
      if (etat.affichage === "3d") etat.affichage = "deux";
      if (etat.affichage === "plan") etat.affichage = "deux";
      montrerAttente(null);
      message(a.texte);
    } else {
      if (a.phase === "fini") {
        etat.photos = null;
        if (etat.outil === "photo") etat.outil = "choisir";
        st.places = Array.isArray(s.places) ? s.places : []; // où Atelya a rangé chaque photo : dessiné sur le plan
      }
      message(a.phase === "fini" ? a.texte + (st.places.length ? " Sur le plan, chaque appareil vert est une photo, avec son numéro." : "") : "");
      montrerAttente(a, s);
      if (a.phase === "calcul" && service) veille = setTimeout(surveiller, 1000);
    }
    document.body.classList.toggle("avec-photos", !!etat.photos);
    recalculer();
    rafraichir();
    if (a.phase !== "calcul") ajuster(); // le panneau des photos change la place laissée au plan
  }

  /** « Terminer » pendant l'enchaînement : le plan vérifié (puis les réponses sur les photos) est remis à Atelya, et on attend. */
  async function remettreAAtelya(r) {
    const st = etat.suite, phase = st.phase;
    $("valider").disabled = true;
    try {
      if (service) await parler(phase === "plan" ? "/plan" : "/photos", r);
      else versSite({ type: PREFIXE + "valide", resultat: r });
    } catch (e) {
      $("valider").disabled = false;
      message("Envoi à Atelya impossible : " + e.message, true);
      return;
    }
    if (phase === "questions") { try { localStorage.removeItem(clePhotos()); } catch (e) { /* rien à effacer */ } }
    suiteRecue({ etape: "calcul", total: st.nombre, faites: 0, tour: phase === "plan" ? 1 : st.tour + 1 });
  }

  const empreinteMurs = (v) => JSON.stringify(v.logement.murs.map((m) => [m.debut, m.fin, m.epaisseur]));

  function recalculer() {
    etat.matrice = C.matriceDuCalage(etat.v.calage);
    etat.inverse = C.inverse(etat.matrice);
    etat.doutes = C.trouverDoutes(etat.v);
    etat.points = C.pointsAVerifier(etat.v, { detail: etat.detail, fermeture: etat.fermeture, lecture: etat.depart_lecture });
    if (planFini()) etat.points = []; // le plan a déjà été vérifié (page des photos seules, ou plan terminé dans l'enchaînement)
    etat.rangPoint = Math.min(etat.rangPoint, Math.max(0, etat.points.length - 1));
    if (etat.choisi && !trouverElement(etat.choisi)) etat.choisi = null;
  }

  function lireTexte(fichier) {
    return new Promise((ok, ko) => {
      const r = new FileReader();
      r.onload = () => ok(r.result);
      r.onerror = () => ko(r.error);
      r.readAsText(fichier);
    });
  }

  function chargerImage(source) {
    return new Promise((ok, ko) => {
      const img = new Image();
      img.onload = () => ok(img);
      img.onerror = () => ko(new Error("image illisible"));
      img.src = source;
    });
  }

  async function ouvrirFichiers(fichiers) {
    const liste = [...fichiers];
    const json = liste.find((f) => f.name.toLowerCase().endsWith(".json"));
    const img = liste.find((f) => f.type.startsWith("image/"));
    if (!json || !img) {
      message("Il faut choisir les deux fichiers ensemble : le .json de vérification et l'image du plan.", true);
      return;
    }
    try {
      const v = JSON.parse(await lireTexte(json));
      const image = await chargerImage(URL.createObjectURL(img));
      ouvrir(v, image);
    } catch (e) {
      message("Ouverture impossible : " + e.message, true);
    }
  }

  async function ouvrirExemple() {
    const ex = window.EXEMPLE_VERIFICATION;
    if (!ex) return message("Exemple introuvable (fichier exemples/exemple-cas-test-00.js).", true);
    ouvrir(JSON.parse(JSON.stringify(ex.verification)), await chargerImage(ex.image));
  }

  // ---------- Corriger, annuler, rétablir ----------

  /** Applique une correction (une fonction qui renvoie une copie corrigée) et la garde pour « Annuler ». */
  function corriger(correction, texte) {
    if (!etat.v) return false;
    try {
      const nouveau = correction(etat.v);
      if (nouveau === etat.v) return false;
      const pointAvant = etat.fait ? null : etat.points[etat.rangPoint];
      const avant = nomsDesPieces(etat.v), apres = nomsDesPieces(nouveau);
      noter(texte || "Correction du plan", { ...(etat.choisi ? { element: etat.choisi } : {}),
        ...(JSON.stringify(avant) !== JSON.stringify(apres) ? { pieces_avant: avant, pieces_apres: apres } : {}) });
      etat.historique.push(etat.v);
      etat.refaire = [];
      etat.gestes.push({ genre: "plan" });
      etat.gestesRefaire = [];
      etat.references.set(nouveau, etat.references.get(etat.v));
      etat.v = nouveau;
      recalculer();
      if (pointAvant && !etat.points.some((x) => x.cle === pointAvant.cle)) {
        etat.fait = { titre: pointAvant.titre, texte: texte || "C'est fait.", zone_px: pointAvant.zone_px };
        message("");
      } else message(texte || "");
      rafraichir();
      sauvegarder();
      return true;
    } catch (e) {
      message(e.message, true);
      return false;
    }
  }

  /**
   * Une correction qui touche aux MURS : ensuite, sans rien demander, les murs alignés qui se chevauchent sont fusionnés et
   * les pièces recalculées depuis les murs (noms, types, sols gardés). Si une pièce n'est plus fermée, on le dit.
   */
  /** « Rendre droit » : pour un mur à moins de 5° de l'horizontale ou de la verticale, et pour tous ceux-là d'un coup. */
  function boutonsRedresser(mur) {
    const e = C.ecartDroit(mur);
    if (e < 0.05 || e > C.PRESQUE_DROIT_DEG) return [];
    const un = el("button", { class: "bouton", texte: `Rendre droit (il penche de ${formatM(e, 1)}°)` });
    un.addEventListener("click", () => corrigerMurs((x) => C.redresserMur(x, mur.id), "Mur redressé ; les murs qui s'y accrochaient ont suivi."));
    const tous = el("button", { class: "bouton", texte: "Redresser tous les murs presque droits" });
    tous.addEventListener("click", () => corrigerMurs((x) => C.redresserTousLesMurs(x), "Murs presque droits redressés (les vrais murs en biais n'ont pas bougé)."));
    return [el("div", { class: "ligne" }, un), el("div", { class: "ligne" }, tous)];
  }

  function corrigerMurs(correction, texte) {
    let suite = "";
    const ok = corriger((x) => {
      const y = correction(x);
      if (y === x) return x;
      const r = C.apresMurs(y);
      suite = r.ouvertes.length ? ` Attention : ${r.ouvertes.join(", ")} n'est plus fermée — un mur manque (voir le point en haut).`
        : (r.nouvelles ? ` ${r.nouvelles} nouvelle(s) pièce(s).` : "") + (r.reunies ? ` ${r.reunies} pièce(s) réunie(s) à une voisine.` : "");
      return r.v;
    }, texte);
    if (ok) {
      etat.fermeture = true;
      etat.references.set(etat.v, empreinteMurs(etat.v));
      if (suite) message((texte || "") + suite, suite.includes("Attention"));
      recalculer();
      rafraichir();
    }
    return ok;
  }

  /** Remet les réponses sur les photos telles qu'elles étaient (un instantané), sans en faire un geste, et montre la photo
   *  touchée (en correction si son appareil y était réglé). */
  function remettrePhotos(texte, nom) {
    const ph = etat.photos, t = JSON.parse(texte);
    ph.endroits = t.endroits || {}; ph.passees = t.passees || []; ph.pieces = t.pieces || {};
    ph.appareils = t.appareils || {}; ph.epingles = t.epingles || {};
    etat.photosAvant = texte;
    etat.tireCoin = null;
    if (!integre) { try { localStorage.setItem(clePhotos(), texte); } catch (e) { /* tant pis */ } }
    const i = nom ? ph.questions.findIndex((q) => q.nom === nom) : -1;
    if (i >= 0) { ph.rang = i; ph.autre = false; }
    const q = questionPhoto();
    ph.corriger = q && (ph.appareils[q.nom] || ph.epingles[q.nom] || ph.endroits[q.nom]) ? q.nom : null;
  }

  /** « Revenir en arrière » : défait le DERNIER geste, sur le plan ou sur une photo ; autant de fois qu'on veut. */
  function annuler() {
    const g = etat.gestes.pop();
    if (!g) return;
    noter(g.genre === "plan" ? "Revenir en arrière (plan)" : "Revenir en arrière (photo)", g.nom ? { photo: g.nom } : {});
    if (g.genre === "plan") {
      if (!etat.historique.length) return;
      etat.refaire.push(etat.v);
      etat.v = etat.historique.pop();
      etat.fait = null;
      recalculer();
      message("Dernière correction du plan défaite.");
      sauvegarder();
      etat.gestesRefaire.push(g);
    } else if (etat.photos) {
      etat.gestesRefaire.push({ genre: "photo", avant: instantanePhotos(), nom: g.nom });
      remettrePhotos(g.avant, g.nom);
      message("");
      toast("↶ Geste défait");
    }
    rafraichir();
  }

  /** « Rétablir » : refait le dernier geste défait. */
  function refaire() {
    const g = etat.gestesRefaire.pop();
    if (!g) return;
    noter(g.genre === "plan" ? "Rétablir (plan)" : "Rétablir (photo)", g.nom ? { photo: g.nom } : {});
    if (g.genre === "plan") {
      if (!etat.refaire.length) return;
      etat.historique.push(etat.v);
      etat.v = etat.refaire.pop();
      etat.fait = null;
      recalculer();
      message("Correction rétablie.");
      sauvegarder();
      etat.gestes.push(g);
    } else if (etat.photos) {
      etat.gestes.push({ genre: "photo", avant: instantanePhotos(), nom: g.nom });
      remettrePhotos(g.avant, g.nom);
      message("");
      toast("Geste rétabli");
    }
    rafraichir();
  }

  // ---------- Vue ----------

  function pixelsParMetre() {
    const a = px([0, 0]), b = px([1, 0]), c = px([0, 1]);
    return (Math.hypot(b[0] - a[0], b[1] - a[1]) + Math.hypot(c[0] - a[0], c[1] - a[1])) / 2;
  }

  /** Montre tout le logement, cadré sur ses murs avec un peu de marge pour voir les cotes autour. */
  function ajuster(tout = false) {
    if (!etat.image) return;
    if (etat.affichage === "3d") { etat.vue3d = null; dessiner(); return; }
    if (tout !== true && cadrerPhoto()) return; // pendant les photos : cadré sur la pièce de la photo en cours
    const r = canvas.getBoundingClientRect();
    let rect = [0, 0, etat.image.naturalWidth, etat.image.naturalHeight];
    if (etat.v) {
      let b = rectangleDe(formes(etat.v).murs.flatMap((m) => m.points));
      // Point « plusieurs niveaux » en cours : on cadre aussi les parties non lues, pour voir d'un coup ce qui a été lu et ce qui manque.
      const point = etat.points && etat.points[etat.rangPoint];
      if (point && point.genre === "niveaux" && point.zone_px) {
        const [zx, zy, zl, zh] = point.zone_px;
        const x0 = Math.min(b[0], zx), y0 = Math.min(b[1], zy);
        b = [x0, y0, Math.max(b[0] + b[2], zx + zl) - x0, Math.max(b[1] + b[3], zy + zh) - y0];
      }
      const marge = Math.max(0.08 * Math.max(b[2], b[3]), pixelsParMetre());
      const x0 = Math.max(0, b[0] - marge), y0 = Math.max(0, b[1] - marge);
      rect = [x0, y0, Math.min(etat.image.naturalWidth, b[0] + b[2] + marge) - x0, Math.min(etat.image.naturalHeight, b[1] + b[3] + marge) - y0];
    }
    const z = Math.min(r.width / rect[2], r.height / rect[3]) * 0.97;
    etat.vue = { zoom: z, dx: r.width / 2 - (rect[0] + rect[2] / 2) * z, dy: r.height / 2 - (rect[1] + rect[3] / 2) * z };
    dessiner();
  }

  function zoomer(facteur, centre) {
    if (etat.affichage === "3d") {
      if (etat.vue3d) etat.vue3d.zoom = Math.min(8, Math.max(0.3, etat.vue3d.zoom * facteur));
      dessiner();
      return;
    }
    const r = canvas.getBoundingClientRect();
    const c = centre || [r.width / 2, r.height / 2];
    const z = Math.min(40, Math.max(0.05, etat.vue.zoom * facteur));
    const f = z / etat.vue.zoom;
    etat.vue = { zoom: z, dx: c[0] - (c[0] - etat.vue.dx) * f, dy: c[1] - (c[1] - etat.vue.dy) * f };
    dessiner();
  }

  /** Centre la vue sur un rectangle de pixels du plan [x, y, l, h], avec environ 1,5 m autour pour se repérer. */
  function cadrer(rect, metres = 3) {
    const r = canvas.getBoundingClientRect();
    const marge = metres * pixelsParMetre();
    const z = Math.min(r.width / (rect[2] + marge), r.height / (rect[3] + marge));
    etat.vue = { zoom: z, dx: r.width / 2 - (rect[0] + rect[2] / 2) * z, dy: r.height / 2 - (rect[1] + rect[3] / 2) * z };
    dessiner();
  }

  function ecranVersImage(ev) {
    const r = canvas.getBoundingClientRect();
    return [(ev.clientX - r.left - etat.vue.dx) / etat.vue.zoom, (ev.clientY - r.top - etat.vue.dy) / etat.vue.zoom];
  }

  const ecranVersMetres = (ev) => C.versPixel(etat.inverse, ecranVersImage(ev));
  const px = (p) => C.versPixel(etat.matrice, p);

  /** Combien de mètres font `n` pixels d'écran, autour d'un point (m). */
  function metresPour(n, p) {
    const a = px(p), b = px([p[0] + 1, p[1]]), c = px([p[0], p[1] + 1]);
    const pxParM = (Math.hypot(b[0] - a[0], b[1] - a[1]) + Math.hypot(c[0] - a[0], c[1] - a[1])) / 2;
    return n / (etat.vue.zoom * pxParM);
  }

  // ---------- Formes en pixels ----------

  function formes(v) {
    const lg = v.logement;
    const murs = new Map(lg.murs.map((m) => [m.id, m]));
    return {
      murs: lg.murs.map((m) => ({ id: m.id, points: C.polygoneMurDessine(lg, m).map(px) })),
      ouvertures: (lg.ouvertures || []).filter((o) => murs.has(o.mur)).map((o) => ({
        id: o.id, type: o.type, points: C.polygoneOuverture(o, murs.get(o.mur)).map(px),
      })),
      pieces: (lg.pieces || []).map((p) => ({
        id: p.id, nom: p.nom, surface: C.surfacePolygone(p.contour),
        points: p.contour.map(px), centre: px(C.centrePolygone(p.contour)),
      })),
    };
  }

  function rectangleDe(points) {
    const xs = points.map((p) => p[0]);
    const ys = points.map((p) => p[1]);
    const x = Math.min(...xs), y = Math.min(...ys);
    return [x, y, Math.max(...xs) - x, Math.max(...ys) - y];
  }

  function formeDe(id) {
    const f = formes(etat.v);
    return [...f.murs, ...f.ouvertures, ...f.pieces].find((x) => x.id === id) || null;
  }

  function trouverElement(id) {
    const lg = etat.v.logement;
    for (const [genre, liste] of [["mur", lg.murs], ["ouverture", lg.ouvertures || []], ["piece", lg.pieces || []], ["meuble", lg.meubles || []]]) {
      const e = liste.find((x) => x.id === id);
      if (e) return { genre, e };
    }
    return null;
  }

  // ---------- Dessin ----------

  function chemin(points) {
    ctx.beginPath();
    points.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
    ctx.closePath();
  }

  /** Le plan déposé en clair sur fond sombre : le papier devient sombre, l'encre claire (calculé une fois par plan). */
  function planSombre() {
    if (etat.imageSombreDe === etat.image) return etat.imageSombre || etat.image;
    etat.imageSombreDe = etat.image;
    etat.imageSombre = null;
    try {
      const l = etat.image.naturalWidth, h = etat.image.naturalHeight;
      const cv = document.createElement("canvas");
      cv.width = l; cv.height = h;
      const cx = cv.getContext("2d");
      cx.drawImage(etat.image, 0, 0);
      const d = cx.getImageData(0, 0, l, h), px4 = d.data;
      const papier = [19, 24, 33], encre = [196, 205, 220];
      for (let k = 0; k < px4.length; k += 4) {
        const t = 1 - (0.3 * px4[k] + 0.59 * px4[k + 1] + 0.11 * px4[k + 2]) / 255; // la part d'encre
        px4[k] = papier[0] + (encre[0] - papier[0]) * t;
        px4[k + 1] = papier[1] + (encre[1] - papier[1]) * t;
        px4[k + 2] = papier[2] + (encre[2] - papier[2]) * t;
      }
      cx.putImageData(d, 0, 0);
      etat.imageSombre = cv;
    } catch (e) { /* image d'un autre site : on la garde telle quelle */ }
    return etat.imageSombre || etat.image;
  }

  function dessiner() {
    const dpr = window.devicePixelRatio || 1;
    const r = canvas.getBoundingClientRect();
    if (canvas.width !== Math.round(r.width * dpr) || canvas.height !== Math.round(r.height * dpr)) {
      canvas.width = Math.round(r.width * dpr);
      canvas.height = Math.round(r.height * dpr);
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!etat.image) return;
    if (etat.affichage === "3d" && etat.v) { dessiner3D(dpr); etat.pastilles = []; return; }
    const z = etat.vue.zoom;
    ctx.setTransform(dpr * z, 0, 0, dpr * z, dpr * etat.vue.dx, dpr * etat.vue.dy);
    if (etat.affichage === "lecture") {
      ctx.fillStyle = "#121722";
      ctx.fillRect(0, 0, etat.image.naturalWidth, etat.image.naturalHeight);
    } else if (etat.affichage === "plan") {
      ctx.drawImage(etat.image, 0, 0); // le plan tel qu'il a été déposé
    } else if (etat.photos) { // pendant les photos : un plan propre (la lecture d'Atelya), le plan déposé à peine visible dessous
      ctx.fillStyle = "#121722";
      ctx.fillRect(0, 0, etat.image.naturalWidth, etat.image.naturalHeight);
      ctx.globalAlpha = 0.28;
      ctx.drawImage(planSombre(), 0, 0);
      ctx.globalAlpha = 1;
    } else {
      ctx.drawImage(planSombre(), 0, 0); // en clair sur sombre : la lecture d'Atelya ressort sans cacher le plan
    }
    if (etat.affichage === "plan") return;

    const seule = etat.affichage === "lecture";
    const propre = seule || !!etat.photos; // murs pleins, pièces teintées
    const v = etat.apercu || etat.v;
    const f = formes(v);
    const trait = 1 / z; // un pixel d'écran
    const point = etat.fait ? null : etat.points[etat.rangPoint];
    const enCours = new Set(point ? point.elements : []);

    const vise = etat.outil === "choisir" && !etat.glisse ? etat.vise : null; // ce que la souris survole ressort en blanc
    for (const p of f.pieces) {
      chemin(p.points);
      if (propre) { ctx.fillStyle = seule ? COULEURS.pieceLecture : "rgba(36, 46, 68, .62)"; ctx.fill(); }
      if (enCours.has(p.id)) { ctx.fillStyle = COULEURS.douteFond; ctx.fill(); }
      if (!propre && p.id !== vise) continue; // sur le plan, une pièce n'a pas de trait à elle : ses murs suffisent
      ctx.lineWidth = (propre ? 1 : 2) * trait;
      ctx.strokeStyle = propre ? COULEURS.pieceBord : COULEURS.vise;
      ctx.stroke();
    }
    if (propre) {
      for (const m of f.murs) { chemin(m.points); ctx.fillStyle = COULEURS.murLecture; ctx.fill(); }
    } else {
      // Sur le plan : le contour de l'ENSEMBLE des murs, pas celui de chaque morceau (9/12/2026, NT : « plein de traits qui
      // dépassent ») : chaque morceau est rallongé pour fermer les angles, et ses bouts se voyaient dans le mur voisin. On trace
      // tous les contours sur une couche à part, puis on efface ce qui tombe à l'intérieur d'un mur : il reste le bord extérieur.
      const couche = etat.coucheMurs || (etat.coucheMurs = document.createElement("canvas"));
      if (couche.width !== canvas.width || couche.height !== canvas.height) { couche.width = canvas.width; couche.height = canvas.height; }
      const cc = couche.getContext("2d");
      const trace = (points) => { cc.beginPath(); points.forEach((q, i) => (i ? cc.lineTo(q[0], q[1]) : cc.moveTo(q[0], q[1]))); cc.closePath(); };
      cc.setTransform(1, 0, 0, 1, 0, 0);
      cc.clearRect(0, 0, couche.width, couche.height);
      cc.setTransform(ctx.getTransform());
      cc.lineWidth = 2 * trait;
      cc.strokeStyle = COULEURS.mur;
      for (const m of f.murs) { trace(m.points); cc.stroke(); }
      cc.globalCompositeOperation = "destination-out";
      for (const m of f.murs) { trace(m.points); cc.fill(); }
      cc.globalCompositeOperation = "source-over";
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(couche, 0, 0);
      ctx.restore();
      const murVise = f.murs.find((m) => m.id === vise);
      if (murVise) { chemin(murVise.points); ctx.lineWidth = 2 * trait; ctx.strokeStyle = COULEURS.vise; ctx.stroke(); }
    }
    // Portes et fenêtres : le trou dans le mur, à l'épaisseur du mur ; une fenêtre a un trait au milieu, une porte-fenêtre
    // deux, une porte son arc (plus bas).
    const mursParId = new Map(v.logement.murs.map((m) => [m.id, m]));
    for (const o of v.logement.ouvertures || []) {
      const m = mursParId.get(o.mur);
      if (!m) continue;
      const { l, d } = sensMur(m);
      if (!l) continue;
      const e = m.epaisseur, n = [-d[1], d[0]];
      const a = [m.debut[0] + d[0] * o.position, m.debut[1] + d[1] * o.position];
      const b = [a[0] + d[0] * o.largeur, a[1] + d[1] * o.largeur];
      chemin(C.polygoneMur({ debut: a, fin: b, epaisseur: e }).map(px));
      if (propre) { ctx.fillStyle = "#121722"; ctx.fill(); }
      ctx.lineWidth = (o.id === vise ? 2 : 1.2) * trait;
      ctx.strokeStyle = o.id === vise ? COULEURS.vise : COULEURS.mur;
      ctx.stroke();
      const decalages = o.type === "fenetre" ? [0] : o.type === "porte_fenetre" ? [-e / 5, e / 5] : [];
      for (const k of decalages) {
        const [pa, pb] = [a, b].map((q) => px([q[0] + n[0] * k, q[1] + n[1] * k]));
        ctx.beginPath();
        ctx.moveTo(pa[0], pa[1]);
        ctx.lineTo(pb[0], pb[1]);
        ctx.stroke();
      }
    }
    // Le sens d'ouverture des portes : le battant ouvert et son arc (pointillés tant que personne ne l'a réglé).
    for (const o of v.logement.ouvertures || []) {
      if (o.type !== "porte") continue;
      const a = C.arcPorte(v.logement, o);
      if (!a) continue;
      const [pv, pf, po] = [a.pivot, a.ferme, a.ouvert].map(px);
      const r = Math.hypot(pf[0] - pv[0], pf[1] - pv[1]);
      const a1 = Math.atan2(pf[1] - pv[1], pf[0] - pv[0]), a2 = Math.atan2(po[1] - pv[1], po[0] - pv[0]);
      let delta = a2 - a1;
      while (delta > Math.PI) delta -= 2 * Math.PI;
      while (delta < -Math.PI) delta += 2 * Math.PI;
      ctx.beginPath();
      ctx.moveTo(pv[0], pv[1]);
      ctx.lineTo(po[0], po[1]);
      ctx.arc(pv[0], pv[1], r, a2, a1, delta > 0);
      ctx.lineWidth = 1.2 * trait;
      ctx.strokeStyle = o.id === vise ? COULEURS.vise : COULEURS.mur;
      ctx.setLineDash(a.regle ? [] : [4 * trait, 3 * trait]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    // Les meubles : leur emprise au sol, l'avant en trait épais.
    for (const m of v.logement.meubles || []) {
      const coins = C.empreinteMeuble(m).map(px);
      chemin(coins);
      ctx.fillStyle = COULEURS.meubleFond;
      ctx.fill();
      ctx.lineWidth = (etat.choisi === m.id ? 2.5 : 1.2) * trait;
      ctx.strokeStyle = etat.choisi === m.id ? COULEURS.choisi : COULEURS.meuble;
      ctx.stroke();
      ctx.beginPath(); // l'avant : le côté entre les coins 2 et 3 (vers « face »)
      ctx.moveTo(coins[2][0], coins[2][1]);
      ctx.lineTo(coins[3][0], coins[3][1]);
      ctx.lineWidth = 3 * trait;
      ctx.stroke();
    }

    // Le point en cours : ses éléments entourés d'orange, et sa zone s'il n'est lié à aucun élément.
    for (const e of [...f.murs, ...f.ouvertures, ...f.pieces]) {
      if (!enCours.has(e.id)) continue;
      chemin(e.points);
      ctx.lineWidth = 3 * trait;
      ctx.strokeStyle = COULEURS.doute;
      ctx.stroke();
    }
    if (point && point.zone_px && !point.elements.length) {
      // Plusieurs parties à montrer (niveaux non lus) : chacune entourée ; sinon la zone du point.
      for (const [x, y, l, h] of (point.zones_px && point.zones_px.length ? point.zones_px : [point.zone_px])) {
        const m = 6 * trait;
        ctx.fillStyle = COULEURS.douteFond;
        ctx.fillRect(x, y, l, h);
        ctx.lineWidth = 3 * trait;
        ctx.strokeStyle = COULEURS.doute;
        ctx.setLineDash([8 * trait, 5 * trait]);
        ctx.strokeRect(x - m, y - m, l + 2 * m, h + 2 * m);
        ctx.setLineDash([]);
      }
    }

    // Le point qu'on vient de régler : l'endroit reste entouré en vert, le temps de regarder le résultat.
    if (etat.fait && etat.fait.zone_px) {
      const [x, y, l, h] = etat.fait.zone_px;
      const m = 8 * trait;
      ctx.lineWidth = 3 * trait;
      ctx.strokeStyle = "#34d399";
      ctx.setLineDash([8 * trait, 5 * trait]);
      ctx.strokeRect(x - m, y - m, l + 2 * m, h + 2 * m);
      ctx.setLineDash([]);
    }

    // L'élément qu'on est en train de corriger.
    const choisi = etat.choisi && [...f.murs, ...f.ouvertures, ...f.pieces].find((x) => x.id === etat.choisi);
    if (choisi) {
      chemin(choisi.points);
      ctx.lineWidth = 2.5 * trait;
      ctx.strokeStyle = COULEURS.choisi;
      ctx.stroke();
    }

    // Le mur en cours de tracé (« Retracer un mur ») : les angles cliqués, et le morceau jusqu'à la souris.
    if (etat.outil === "retracer" && etat.retrace && etat.retrace.length) {
      const t = etat.retrace, souris = etat.souris ? C.aimanter(etat.v.logement, etat.souris, null, metresPour(VISEE * 1.5, etat.souris)) : null;
      const suite = souris && C.longueur(souris, t[t.length - 1]) > 0.01 ? [...t, souris] : t;
      for (let i = 1; i < suite.length; i++) {
        chemin(C.polygoneMur({ debut: suite[i - 1], fin: suite[i], epaisseur: 0.12 }).map(px));
        ctx.fillStyle = i < t.length ? "rgba(52, 211, 153, 0.75)" : "rgba(52, 211, 153, 0.35)";
        ctx.fill();
      }
      for (const q of t) {
        const c = px(q);
        ctx.beginPath();
        ctx.arc(c[0], c[1], 5 * trait, 0, 2 * Math.PI);
        ctx.fillStyle = "#34d399";
        ctx.fill();
        ctx.lineWidth = 1.5 * trait;
        ctx.strokeStyle = "#fff";
        ctx.stroke();
      }
    }

    // Le mur en cours d'ajout.
    if (etat.outil === "mur" && etat.depart && etat.souris) {
      const fin = C.aimanter(etat.v.logement, etat.souris, etat.depart, metresPour(VISEE * 1.5, etat.souris));
      if (C.longueur(etat.depart, fin) > 0.01) {
        chemin(C.polygoneMur({ debut: etat.depart, fin, epaisseur: epaisseurNouveauMur() }).map(px));
        ctx.fillStyle = "rgba(91, 140, 255, 0.5)";
        ctx.fill();
      }
    }

    // Les poignées : à chaque bout du mur choisi, ou de tous les murs pour l'outil « relier ».
    const rond = (q, couleur, rayon = 6) => {
      const c = px(q);
      ctx.beginPath();
      ctx.arc(c[0], c[1], rayon * trait, 0, 2 * Math.PI);
      ctx.fillStyle = couleur;
      ctx.fill();
      ctx.lineWidth = 1.5 * trait;
      ctx.strokeStyle = "#fff";
      ctx.stroke();
    };
    const murChoisi = etat.outil === "choisir" && etat.choisi && v.logement.murs.find((m) => m.id === etat.choisi);
    if (murChoisi) {
      rond(murChoisi.debut, COULEURS.choisi);
      rond(murChoisi.fin, COULEURS.choisi);
      rond(C.poigneeEpaisseur(murChoisi), "#f59e0b", 4); // à tirer pour changer l'épaisseur
    }
    // Les limites invisibles (pas des murs) : pointillés violets.
    for (const lim of v.limites || []) {
      const [la, lb] = [lim.debut, lim.fin].map(px);
      ctx.beginPath();
      ctx.moveTo(la[0], la[1]);
      ctx.lineTo(lb[0], lb[1]);
      ctx.lineWidth = 1.5 * trait;
      ctx.strokeStyle = COULEURS.mur;
      ctx.setLineDash([8 * trait, 6 * trait]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    if (etat.outil === "limite" && etat.depart) rond(etat.depart, COULEURS.mur, 6);
    const meubleChoisi = etat.outil === "choisir" && etat.choisi && (v.logement.meubles || []).find((q) => q.id === etat.choisi);
    if (meubleChoisi) { // le rond devant le meuble : à tourner autour de lui
      const [mc, pr] = [meubleChoisi.position, C.poigneeRotation(meubleChoisi)].map(px);
      ctx.beginPath();
      ctx.moveTo(mc[0], mc[1]);
      ctx.lineTo(pr[0], pr[1]);
      ctx.lineWidth = 1.5 * trait;
      ctx.strokeStyle = COULEURS.choisi;
      ctx.stroke();
      rond(C.poigneeRotation(meubleChoisi), COULEURS.choisi, 6);
    }
    const pieceChoisie = etat.outil === "choisir" && etat.choisi && (v.logement.pieces || []).find((q) => q.id === etat.choisi);
    if (pieceChoisie) { // coins (gros ronds) et milieux des côtés (petits ronds) : à tirer pour redimensionner la pièce
      const c = pieceChoisie.contour;
      c.forEach((q, k) => {
        const r2 = c[(k + 1) % c.length];
        rond([(q[0] + r2[0]) / 2, (q[1] + r2[1]) / 2], "#93c5fd", 4);
      });
      for (const q of c) rond(q, COULEURS.choisi, 5);
    }
    const ouvertureChoisie = etat.outil === "choisir" && etat.choisi && (v.logement.ouvertures || []).find((o) => o.id === etat.choisi);
    if (ouvertureChoisie) { // ses deux bords : à tirer pour changer la largeur
      const bords = C.bordsOuverture(v.logement, ouvertureChoisie);
      if (bords) { rond(bords[0], COULEURS.choisi, 5); rond(bords[1], COULEURS.choisi, 5); }
    }
    if (etat.outil === "relier") {
      for (const m of v.logement.murs) { rond(m.debut, "#94a3b8", 4); rond(m.fin, "#94a3b8", 4); }
      if (etat.relier) rond(etat.relier.point, COULEURS.choisi, 7);
    }
    if (etat.accroche) rond(etat.accroche, "#34d399", 8);
    if (point && point.trait_m) { // le trou dans les murs : un trait rouge à l'endroit exact, et le mur proposé en vert
      const [ta, tb] = point.trait_m.map(px);
      ctx.beginPath();
      ctx.moveTo(ta[0], ta[1]);
      ctx.lineTo(tb[0], tb[1]);
      ctx.lineWidth = 5 * trait;
      ctx.strokeStyle = "#f87171";
      ctx.setLineDash([10 * trait, 6 * trait]);
      ctx.stroke();
      ctx.setLineDash([]);
      if (point.mur_propose) {
        const [ma, mb] = [point.mur_propose.debut, point.mur_propose.fin].map(px);
        ctx.beginPath();
        ctx.moveTo(ma[0], ma[1]);
        ctx.lineTo(mb[0], mb[1]);
        ctx.lineWidth = 3 * trait;
        ctx.strokeStyle = "#34d399";
        ctx.stroke();
        rond(point.mur_propose.debut, "#34d399", 5);
        rond(point.mur_propose.fin, "#34d399", 5);
      }
    }
    dessinerTrace(v, trait);
    dessinerPhotos(trait);

    dessinerEtiquettes(f, enCours, dpr);
    dessinerPastilles(f, dpr);
    placerActions();
  }

  /** Une pastille numérotée pour chaque point à vérifier. Le point en cours est plus grand et plus foncé. */
  function dessinerPastilles(f, dpr) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const formesParId = new Map([...f.murs, ...f.ouvertures, ...f.pieces].map((e) => [e.id, e]));
    const places = [];
    etat.points.forEach((point, rang) => {
      let rect = point.zone_px;
      if (!rect) {
        const pts = point.elements.flatMap((id) => (formesParId.get(id) ? formesParId.get(id).points : []));
        if (!pts.length) return;
        rect = rectangleDe(pts);
      }
      let x = (rect[0] + rect[2] / 2) * etat.vue.zoom + etat.vue.dx, y = (rect[1] + rect[3] / 2) * etat.vue.zoom + etat.vue.dy;
      while (places.some((q) => Math.hypot(q.x - x, q.y - y) < 22)) x += 22; // à côté de la voisine, jamais dessus
      places.push({ rang, x, y });
    });
    etat.pastilles = places;
    ctx.textAlign = "center";
    for (const { rang, x, y } of places) {
      const actuel = rang === etat.rangPoint && !etat.fait;
      ctx.beginPath();
      ctx.arc(x, y, actuel ? 13 : 10, 0, 2 * Math.PI);
      ctx.fillStyle = actuel ? "#ffc266" : COULEURS.doute;
      ctx.fill();
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#0d1015";
      ctx.stroke();
      ctx.fillStyle = "#1a1205";
      ctx.font = '700 11px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
      ctx.fillText(String(rang + 1), x, y + 4);
    }
  }

  function pastilleSous(ev) {
    const r = canvas.getBoundingClientRect();
    const x = ev.clientX - r.left, y = ev.clientY - r.top;
    return etat.affichage === "plan" || etat.affichage === "3d" || etat.outil !== "choisir" ? null : etat.pastilles.find((q) => Math.hypot(q.x - x, q.y - y) <= 12) || null;
  }

  const sensMur = (m) => { const l = C.longueur(m.debut, m.fin); return { l, d: [(m.fin[0] - m.debut[0]) / l, (m.fin[1] - m.debut[1]) / l] }; };

  /** La position sous la souris sur le mur visé : {id, t}, ou null. */
  function viseeSurMur(lg) {
    if (!etat.souris) return null;
    const m = C.murLePlusProche(lg, etat.souris, metresPour(VISEE * 2, etat.souris));
    return m ? { id: m.id, t: C.aimanterSurMur(lg, m.id, m.le_long, metresPour(VISEE, etat.souris)).t } : null;
  }

  /** Les repères de coupe : le trait à l'endroit visé, les distances aux deux bouts, et le morceau qui va partir. */
  function dessinerTrace(v, trait) {
    if (etat.outil !== "couper" && etat.outil !== "morceau") return;
    const lg = v.logement;
    const marque = (id, t, couleur) => {
      const m = lg.murs.find((x) => x.id === id);
      if (!m) return;
      const { d } = sensMur(m);
      const n = [-d[1], d[0]], c = [m.debut[0] + d[0] * t, m.debut[1] + d[1] * t], h = Math.max(m.epaisseur, 0.15);
      const a = px([c[0] + n[0] * h, c[1] + n[1] * h]), b = px([c[0] - n[0] * h, c[1] - n[1] * h]);
      ctx.beginPath();
      ctx.moveTo(a[0], a[1]);
      ctx.lineTo(b[0], b[1]);
      ctx.lineWidth = 2.5 * trait;
      ctx.strokeStyle = couleur;
      ctx.stroke();
    };
    const tr = etat.trace;
    if (tr && tr.t.length === 2) {
      const m = lg.murs.find((x) => x.id === tr.id);
      if (m) {
        const { d } = sensMur(m);
        const a = px([m.debut[0] + d[0] * tr.t[0], m.debut[1] + d[1] * tr.t[0]]), b = px([m.debut[0] + d[0] * tr.t[1], m.debut[1] + d[1] * tr.t[1]]);
        ctx.beginPath();
        ctx.moveTo(a[0], a[1]);
        ctx.lineTo(b[0], b[1]);
        ctx.lineWidth = 5 * trait;
        ctx.strokeStyle = "#f87171";
        ctx.stroke();
      }
    }
    if (tr) for (const t of tr.t) marque(tr.id, t, "#f87171");
    const vise = viseeSurMur(lg);
    if (!vise) return;
    marque(vise.id, vise.t, "#a78bfa");
    const m = lg.murs.find((x) => x.id === vise.id);
    const { l, d } = sensMur(m);
    const c = px([m.debut[0] + d[0] * vise.t, m.debut[1] + d[1] * vise.t]);
    const z = etat.vue.zoom, dpr = window.devicePixelRatio || 1;
    const x = c[0] * z + etat.vue.dx, y = c[1] * z + etat.vue.dy;
    const texte = `${formatM(vise.t)} m  |  ${formatM(l - vise.t)} m`;
    ctx.save();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.font = '600 13px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
    const larg = ctx.measureText(texte).width + 14;
    ctx.fillStyle = "#232a37";
    ctx.beginPath();
    const haut = y - 40 < 64 ? y + 16 : y - 40; // sous le mur s'il passerait derrière la consigne
    ctx.roundRect(x - larg / 2, haut, larg, 24, 5);
    ctx.fill();
    ctx.fillStyle = "#fff";
    ctx.textAlign = "center";
    ctx.fillText(texte, x, haut + 17);
    ctx.restore();
  }

  /** Les noms des pièces, écrits à taille fixe et sans jamais se chevaucher : ceux qui n'ont plus la place attendent un zoom. */
  function dessinerEtiquettes(f, enCours, dpr) {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const places = [];
    const avecPlace = [...f.pieces].sort((a, b) => (enCours.has(b.id) - enCours.has(a.id)) || (b.surface - a.surface));
    for (const p of avecPlace) {
      const x = p.centre[0] * etat.vue.zoom + etat.vue.dx, y = p.centre[1] * etat.vue.zoom + etat.vue.dy;
      const lignes = [p.nom];
      ctx.font = '600 12px "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif';
      const larg = Math.max(...lignes.map((l) => ctx.measureText(l).width)) + 16, haut = 22;
      const essais = [[0, 0], [0, -haut], [0, haut], [larg, 0], [-larg, 0]];
      const place = essais.map(([a, b]) => [x + a - larg / 2, y + b - haut / 2, larg, haut])
        .find((r) => !places.some((q) => r[0] < q[0] + q[2] && q[0] < r[0] + r[2] && r[1] < q[1] + q[3] && q[1] < r[1] + r[3]));
      if (!place) continue;
      places.push(place);
      etiquette(place, lignes, enCours.has(p.id));
    }
  }

  function etiquette([x, y, larg, haut], lignes, doute) {
    ctx.textAlign = "center";
    ctx.fillStyle = doute ? "rgba(58, 40, 10, 0.92)" : "rgba(13, 16, 21, 0.82)";
    ctx.strokeStyle = doute ? COULEURS.doute : "rgba(255, 255, 255, 0.14)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(x, y, larg, haut, haut / 2);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = doute ? "#ffc266" : "#dfe4ec";
    lignes.forEach((l, i) => {
      ctx.font = `${i ? 400 : 600} 12px "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif`;
      ctx.fillText(l, x + larg / 2, y + 15 + i * 14);
    });
  }

  // ---------- Panneau de droite ----------

  function nomDe(id) {
    const t = trouverElement(id);
    if (!t) return "Élément";
    if (t.genre === "piece") return `La pièce « ${t.e.nom} »`;
    if (t.genre === "ouverture") return `${NOMS_OUVERTURES[t.e.type]}`;
    if (t.genre === "meuble") return C.MEUBLES[t.e.categorie] || "Le meuble";
    return "Le mur";
  }

  function el(balise, attributs = {}, ...enfants) {
    const e = document.createElement(balise);
    for (const [k, val] of Object.entries(attributs)) {
      if (k.startsWith("on")) e.addEventListener(k.slice(2), val);
      else if (k === "texte") e.textContent = val;
      else e.setAttribute(k, val);
    }
    e.append(...enfants);
    return e;
  }

  function rafraichir() {
    const v = etat.v;
    $("annuler").disabled = !etat.gestes.length;
    const phase = etat.suite ? etat.suite.phase : null;
    $("valider").disabled = !etat.v || phase === "calcul" || phase === "fini";
    $("valider").textContent = !phase ? "Terminer" : phase === "plan" ? "Terminer le plan" : "Terminer les photos";
    $("valider").title = !phase ? "Enregistrer le logement corrigé" : phase === "plan" ? "Le plan est bon : Atelya range ensuite les photos, puis pose ses questions ici"
      : "Envoyer vos réponses sur les photos";
    $("etapes").hidden = !phase;
    $("etape-plan").className = phase === "plan" ? "ici" : "fait";
    $("etape-photos").className = phase === "plan" ? "" : phase === "fini" ? "fait" : "ici";
    $("refaire").hidden = !etat.gestesRefaire.length;
    document.querySelectorAll("[data-vue]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.vue === etat.affichage)));
    const outilActif = etat.outil !== "choisir" && etat.outil !== "photo"; // photos : la consigne est dans le panneau
    $("consigne-outil").hidden = !outilActif;
    if (outilActif) $("consigne").textContent = CONSIGNES[etat.outil];
    $("arreter-outil").textContent = etat.outil === "retracer" && etat.retrace && etat.retrace.length >= 2 ? "Terminer le tracé" : "Arrêter";
    canvas.style.cursor = outilActif ? "crosshair" : "grab";
    document.querySelectorAll("[data-outil]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.outil === etat.outil)));
    document.querySelector('[data-outil="photo"]').hidden = !etat.photos;
    if (!etat.photos) {
      etat.pleinPlan = false;
      document.body.classList.remove("phase-photos", "plan-en-grand");
      $("legende-plan").hidden = true;
      $("scene-photo").hidden = true;
    }
    if (!v) return;
    const lg = v.logement;
    $("titre").textContent = lg.projet_id;
    $("bandeau").textContent = etat.affichage === "plan" ? "Le plan tel qu'il a été déposé. Pour corriger, revenez sur « Les deux »."
      : etat.affichage === "3d" ? "Le logement en 3D : glissez pour tourner autour, Maj + glisser pour le déplacer, molette pour vous approcher, double-clic pour recadrer." : "";

    afficherPoint();
    afficherPrecision();
    afficherFiche();
    afficherPhoto();
    afficherActions();
    $("alerte-pieces").hidden = empreinteMurs(v) === etat.references.get(v);

    const tb = $("pieces");
    tb.innerHTML = "";
    const douteuses = new Set(etat.points.flatMap((p) => p.elements));
    let total = 0;
    for (const p of lg.pieces || []) {
      const s = C.surfacePolygone(p.contour);
      total += s;
      const tr = el("tr", { onclick: () => { choisir(p.id); cadrer(rectangleDe(p.contour.map(px))); } }, el("td", { texte: p.nom }), el("td", { class: "nb", texte: `${formatM(s, 1)} m²` }));
      if (douteuses.has(p.id)) tr.className = "douteux";
      tb.append(tr);
    }
    $("ouvrir-pieces").textContent = `Pièces (${(lg.pieces || []).length})`;
    const nbP = (lg.ouvertures || []).filter((o) => o.type === "porte").length;
    const nbF = (lg.ouvertures || []).length - nbP;
    $("resume").textContent = `Total ${formatM(total, 1)} m² · ${nbP} portes · ${nbF} fenêtres et portes-fenêtres`;
    dessiner();
  }

  /** Le point en cours : ce qu'il faut regarder, en français, et les choix possibles. */
  function afficherPoint() {
    const sec = $("point");
    const actions = $("point-actions");
    actions.innerHTML = "";
    const n = etat.points.length;
    const point = etat.points[etat.rangPoint];
    if (etat.fait) {
      sec.classList.add("fini");
      $("point-nav").hidden = true;
      $("point-numero").textContent = "✓ C'est fait";
      $("point-titre").textContent = etat.fait.titre;
      $("point-texte").textContent = `${etat.fait.texte} Regardez le résultat sur le plan, puis continuez. Si ce n'est pas bon, annulez.`;
      actions.append(
        el("button", { class: "bouton principal", id: "fait-suivant", texte: n ? "C'est bon, point suivant ›" : "C'est bon, voir la fin ›", onclick: montrerPoint }),
        el("button", { class: "bouton", id: "fait-annuler", texte: "↶ Annuler cette correction", onclick: annuler }));
      return;
    }
    sec.classList.toggle("fini", !n);
    $("point-nav").hidden = n < 2;
    $("point-precedent").disabled = etat.rangPoint === 0;
    $("point-suivant").disabled = etat.rangPoint >= n - 1;
    if (!point) {
      $("point-numero").textContent = "Tout est vérifié";
      $("point-titre").textContent = "Plus aucun point";
      const erreurs = C.verifierCoherence(etat.v.logement);
      $("point-texte").textContent = erreurs.length
        ? `À corriger avant de terminer : ${erreurs.join(" ; ")}.`
        : "Jetez un dernier coup d'œil au plan : Atelya peut s'être trompé sans le savoir. Puis cliquez sur « Terminer ».";
      return;
    }
    $("point-numero").textContent = `Point ${etat.rangPoint + 1} sur ${n}`;
    $("point-titre").textContent = point.titre;
    $("point-texte").textContent = point.texte;
    let nom = null;
    if (point.genre === "morceaux") {
      const pieces = etat.v.logement.pieces.filter((p) => point.elements.includes(p.id));
      const grande = [...pieces].sort((a, b) => C.surfacePolygone(b.contour) - C.surfacePolygone(a.contour))[0];
      const sansNumero = grande.nom.replace(/\s+\d+$/, "");
      nom = el("select", { "aria-label": "Nom de la pièce réunie" }, ...[...new Set([sansNumero, ...pieces.map((p) => p.nom), ...C.NOMS_PIECES])].map((x) => el("option", { value: x, texte: `Nom : ${x}` })));
      actions.append(nom);
    }
    if (etat.mesure === point.cle && point.mesure) return afficherMesure(point);
    for (const a of point.actions) {
      actions.append(el("button", {
        class: `bouton${a.principal ? " principal" : ""}${a.danger ? " danger" : ""}`,
        texte: a.libelle,
        onclick: () => choisirPourLePoint(point, a, nom && nom.value),
      }));
    }
    if (point.elements.length === 1 && point.genre !== "echelle" && !point.actions.some((a) => a.action.type === "outil")) {
      actions.append(el("button", { class: "bouton", texte: "Non, je corrige", onclick: () => choisir(point.elements[0]) }));
    }
  }

  /** « Non » sur une mesure : la vraie taille, puis la bonne correction : tout le plan, ou un seul mur mal placé. */
  function afficherMesure(point) {
    const actions = $("point-actions");
    const { mesure } = point;
    const champX = el("input", { type: "text", id: "m-x", value: formatM(mesure.x), inputmode: "decimal" });
    const champY = el("input", { type: "text", id: "m-y", value: formatM(mesure.y), inputmode: "decimal" });
    const conseil = el("div", { id: "m-conseil" });
    const lire = () => {
      const x = lireNombre(champX.value), y = lireNombre(champY.value);
      return x > 0 && y > 0 ? { x, y, kx: x / mesure.x, ky: y / mesure.y } : null;
    };
    const toutLePlan = (k) => {
      if (corriger((v) => C.mettreAEchelle(v, k), "Toutes les mesures du plan sont corrigées.")) {
        etat.mesure = null;
        rafraichir();
      }
    };
    const verifier = () => {
      conseil.innerHTML = "";
      const m = lire();
      if (!m) return message("Tapez deux nombres en mètres, par exemple 5,68.", true);
      message("");
      if (Math.abs(m.kx - 1) < 0.002 && Math.abs(m.ky - 1) < 0.002) return message("Ces mesures sont déjà celles d'Atelya : il n'y a rien à corriger.");
      if (Math.abs(m.kx / m.ky - 1) <= 0.01) return toutLePlan((m.kx + m.ky) / 2);
      // Un côté juste et l'autre faux : l'échelle n'y est pour rien, c'est un mur mal placé.
      const sensFaux = Math.abs(m.ky - 1) > Math.abs(m.kx - 1) ? "y" : "x";
      const ecartCm = Math.round(Math.abs(m[sensFaux] - mesure[sensFaux]) * 100);
      conseil.append(el("p", { texte: `Les deux côtés ne sont pas faux de la même façon : il y a ${ecartCm} cm d'écart ${sensFaux === "y" ? "dans le sens haut-bas" : "dans le sens gauche-droite"}. C'est sans doute un seul mur mal placé.` }),
        el("button", { class: "bouton principal", id: "m-mur", texte: "Déplacer le mur", onclick: () => {
          etat.deplacementPropose = ecartCm;
          etat.mesure = null;
          const piece = etat.v.logement.pieces.find((x) => x.id === mesure.piece);
          cadrer(rectangleDe(piece.contour.map(px)));
          message(`Cliquez sur le mur à déplacer de ${ecartCm} cm : la fiche à droite vous laisse choisir le sens.`);
          rafraichir();
        } }),
        el("button", { class: "bouton", id: "m-tout", texte: "Corriger tout le plan quand même", onclick: () => toutLePlan((m.kx + m.ky) / 2) }));
    };
    actions.append(el("div", { id: "mesure" },
      el("label", { texte: `« ${mesure.nom} », d'après le plan, en mètres` }),
      el("div", { class: "deux-colonnes" },
        el("div", {}, el("label", { texte: "Gauche-droite" }), champX),
        el("div", {}, el("label", { texte: "Haut-bas" }), champY)),
      el("button", { class: "bouton principal", id: "m-appliquer", texte: "Corriger", onclick: verifier }),
      el("button", { class: "bouton", texte: "Revenir", onclick: () => { etat.mesure = null; rafraichir(); } }),
      conseil));
  }

  /** Couper ou enlever un morceau : la position au centimètre, à taper ou à reprendre en cliquant de nouveau sur le mur. */
  function afficherPrecision() {
    const sec = $("precision");
    sec.innerHTML = "";
    const tr = etat.trace;
    const m = tr && etat.v.logement.murs.find((x) => x.id === tr.id);
    sec.hidden = !m || (etat.outil !== "couper" && etat.outil !== "morceau");
    if (sec.hidden) return;
    const { l } = sensMur(m);
    const a = px(m.debut), b = px(m.fin);
    const couche = Math.abs(b[0] - a[0]) >= Math.abs(b[1] - a[1]);
    const nomBout = couche ? (a[0] <= b[0] ? "gauche" : "droit") : (a[1] <= b[1] ? "haut" : "bas");
    const champ = (id, rang, texte) => {
      const c = el("input", { type: "text", id, value: formatM(tr.t[rang]), inputmode: "decimal" });
      const lireChamp = () => {
        const n = lireNombre(c.value);
        if (!(n >= 0) || n > l) return message(`Tapez une distance entre 0 et ${formatM(l)} m.`, true);
        tr.t[rang] = n;
        message("");
        rafraichir();
      };
      c.addEventListener("keydown", (ev) => ev.key === "Enter" && lireChamp());
      c.addEventListener("change", lireChamp);
      return [el("label", { texte }), c];
    };
    if (etat.outil === "couper") {
      sec.append(el("h2", { texte: "Couper ce mur" }), el("p", { texte: `Il mesure ${formatM(l)} m. Tapez la position, ou cliquez ailleurs sur le mur.` }),
        ...champ("f-t1", 0, `Distance depuis le bout ${nomBout} (m)`),
        el("button", { class: "bouton principal", id: "couper-ici", texte: "Couper ici", onclick: () => {
          if (corrigerMurs((x) => C.couperMur(x, tr.id, tr.t[0]), "Mur coupé en deux : chaque morceau se retouche à part.")) changerOutil("choisir");
        } }));
      return;
    }
    sec.append(el("h2", { texte: "Enlever ce morceau de mur" }));
    if (tr.t.length < 2) {
      sec.append(el("p", { texte: "Cliquez maintenant à la fin du morceau, sur le même mur." }), ...champ("f-t1", 0, `Début, depuis le bout ${nomBout} (m)`));
      return;
    }
    sec.append(el("p", { texte: `Morceau de ${formatM(Math.abs(tr.t[1] - tr.t[0]))} m, sur un mur de ${formatM(l)} m.` }),
      ...champ("f-t1", 0, `Début, depuis le bout ${nomBout} (m)`), ...champ("f-t2", 1, `Fin, depuis le bout ${nomBout} (m)`),
      el("button", { class: "bouton principal", id: "enlever-ici", texte: "Enlever ce morceau", onclick: () => {
        if (corrigerMurs((x) => C.enleverMorceau(x, tr.id, tr.t[0], tr.t[1]), "Morceau de mur enlevé.")) changerOutil("choisir");
      } }));
  }

  function choisirPourLePoint(point, choix, nom) {
    if (choix.action.type === "outil") return changerOutil(choix.action.outil);
    if (choix.action.type === "mesurer") { etat.mesure = point.cle; return rafraichir(); }
    if (choix.action.type === "detail") {
      for (const d of point.doutes) etat.detail.add(d.cle);
      recalculer();
      return montrerPoint();
    }
    const fait = { regler: "Noté.", supprimer_tout: "Supprimé.", fusionner: "Pièces réunies.", fermer: "Mur ajouté et pièces recalculées.",
      remettre: "Séparation remise : la pièce est revenue." }[choix.action.type];
    if (corriger((x) => C.reglerPoint(x, point, choix.action, nom), fait)) {
      if (choix.action.type === "fermer" || choix.action.type === "remettre") { etat.references.set(etat.v, empreinteMurs(etat.v)); sauvegarder(); }
      etat.choisi = null;
      rafraichir(); // on reste au même endroit : le résultat se regarde avant de passer au suivant
    }
  }

  /** Amène le plan sur le point en cours. */
  function montrerPoint() {
    etat.fait = null;
    const point = etat.points[etat.rangPoint];
    if (point && point.zone_px && point.genre !== "niveaux") cadrer(point.zone_px);
    else ajuster(); // « plusieurs niveaux » : le logement lu ET les parties non lues (voir ajuster)
    rafraichir();
  }

  function allerAuPoint(sens) {
    etat.rangPoint = Math.max(0, Math.min(etat.points.length - 1, etat.rangPoint + sens));
    etat.choisi = null;
    etat.mesure = null;
    montrerPoint();
  }

  /** La fiche de l'élément cliqué : ce qu'on peut y corriger. */
  function afficherFiche() {
    const sec = $("choix");
    const fiche = $("fiche");
    fiche.innerHTML = "";
    const t = etat.choisi && trouverElement(etat.choisi);
    const cachee = !!(etat.photos && !etat.pleinPlan);
    sec.hidden = !t || cachee;
    if (!t || cachee) return;
    const { genre, e } = t;
    const supprimerBouton = (texte) => el("button", { class: "bouton danger", texte, onclick: () => supprimerChoisi() });

    if (genre === "piece") {
      $("choix-titre").textContent = `${e.nom} · ${formatM(C.surfacePolygone(e.contour), 1)} m²`;
      const liste = el("select", { id: "f-nom" }, ...[...new Set([e.nom, ...C.NOMS_PIECES])].map((n) => el("option", { value: n, texte: n })));
      liste.value = e.nom;
      liste.addEventListener("change", () => corriger((x) => C.renommerPiece(x, e.id, liste.value), `Pièce renommée « ${liste.value} ».`));
      const libre = el("input", { type: "text", id: "f-nom-libre", placeholder: "ou tapez un autre nom puis Entrée" });
      libre.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") corriger((x) => C.renommerPiece(x, e.id, libre.value), `Pièce renommée « ${libre.value.trim()} ».`);
      });
      const autres = (etat.v.logement.pieces || []).filter((p) => p.id !== e.id);
      const avec = el("select", { id: "f-fusion" }, el("option", { value: "", texte: "Réunir avec une autre pièce…" }), ...autres.map((p) => el("option", { value: p.id, texte: `${p.nom} (${formatM(C.surfacePolygone(p.contour), 1)} m²)` })));
      avec.addEventListener("change", () => {
        if (avec.value && corriger((x) => C.fusionnerPieces(x, [e.id, avec.value], e.nom), "Pièces réunies.")) rafraichir();
      });
      // B2 : les plinthes de la pièce. Atelya les suppose (règle par défaut) ou les voit sur une photo ; la personne tranche.
      const NOMS_PLINTHES = { bois: "Plinthes en bois", carrelage: "Plinthes en carrelage (comme le sol)", aucune: "Pas de plinthes" };
      const plinthes = el("select", { id: "f-plinthes" },
        ...(e.plinthes ? [] : [el("option", { value: "", texte: "Au choix d'Atelya (rien de vu)" })]),
        ...C.CHOIX_PLINTHES.map((k) => el("option", { value: k, texte: NOMS_PLINTHES[k] })));
      plinthes.value = e.plinthes ? e.plinthes.choix : "";
      plinthes.addEventListener("change", () => {
        if (plinthes.value) corriger((x) => C.reglerPlinthes(x, e.id, plinthes.value), `${NOMS_PLINTHES[plinthes.value]}.`);
      });
      const origineDe = (f) => !f ? "" : f.statut === "mesure" ? "Choisi à l'écran."
        : f.statut === "estime" ? `Vu par Atelya sur la photo (${f.source}).`
        : "Supposé par Atelya : personne ne l'a vu. À changer si besoin.";
      const origine = origineDe(e.plinthes);
      // B2 temps 2 : la corniche (moulure du plafond), même principe que les plinthes.
      const NOMS_CORNICHE = { moulure: "Corniche moulurée (gradins)", simple: "Corniche simple (une bande)", aucune: "Pas de corniche" };
      const corniche = el("select", { id: "f-corniche" },
        ...(e.corniche ? [] : [el("option", { value: "", texte: "Au choix d'Atelya (rien de vu)" })]),
        ...C.CHOIX_CORNICHE.map((k) => el("option", { value: k, texte: NOMS_CORNICHE[k] })));
      corniche.value = e.corniche ? e.corniche.choix : "";
      corniche.addEventListener("change", () => {
        if (corniche.value) corriger((x) => C.reglerCorniche(x, e.id, corniche.value), `${NOMS_CORNICHE[corniche.value]}.`);
      });
      // B2-2 : les portes d'un placard, même principe que les plinthes.
      const placard = [];
      if (C.estPlacard(e)) {
        const NOMS_PLACARD = { coulissantes: "Portes coulissantes", battantes: "Portes battantes (comme une armoire)", aucune: "Pas de portes (placard ouvert)" };
        const portes = el("select", { id: "f-placard" },
          ...(e.placard ? [] : [el("option", { value: "", texte: "Au choix d'Atelya (rien de vu)" })]),
          ...C.CHOIX_PLACARD.map((k) => el("option", { value: k, texte: NOMS_PLACARD[k] })));
        portes.value = e.placard ? e.placard.choix : "";
        portes.addEventListener("change", () => {
          if (portes.value) corriger((x) => C.reglerPlacard(x, e.id, portes.value), `${NOMS_PLACARD[portes.value]}.`);
        });
        placard.push(el("label", { texte: "Portes du placard" }), portes, el("p", { class: "aide", texte: origineDe(e.placard) }));
      }
      // B2-3 : le sol de la pièce.
      const sol = el("select", { id: "f-sol" },
        ...(e.sol ? [] : [el("option", { value: "", texte: "Au choix d'Atelya (rien de vu)" })]),
        // le parquet dessiné sur mesure d'après les photos (moteur/parquet_sur_mesure.py) : montré tel quel, remplaçable
        ...(e.sol && e.sol.matiere === "parquet_sur_mesure" ? [el("option", { value: "parquet_sur_mesure",
          texte: `Parquet sur mesure, d'après vos photos${e.sol.parquet ? ` (lames de ${Math.round(e.sol.parquet.largeur * 100)} cm)` : ""}` })] : []),
        // le carrelage dont le motif est recopié des photos (moteur/motif_photo.py) : montré tel quel, remplaçable
        ...(e.sol && e.sol.matiere === "carrelage_photo" ? [el("option", { value: "carrelage_photo",
          texte: "Carrelage recopié de vos photos" })] : []),
        ...Object.entries(C.SOLS).map(([k, n]) => el("option", { value: k, texte: n })));
      sol.value = e.sol ? e.sol.matiere : "";
      sol.addEventListener("change", () => {
        if (sol.value && sol.value in C.SOLS) corriger((x) => C.reglerSol(x, e.id, sol.value), `Sol : ${C.SOLS[sol.value]}.`);
      });
      const manuelle = (etat.v.contours_manuels || []).includes(e.id);
      const alertesP = C.alertesPiece(etat.v.logement, e.id);
      const contourBouton = el("button", { class: "bouton", texte: "Revenir au contour calculé depuis les murs" });
      contourBouton.addEventListener("click", () => corriger((x) => C.oublierContourManuel(x, e.id), "Contour recalculé depuis les murs."));
      fiche.append(el("p", { class: "info", texte: "À la souris : tirez un coin (gros rond) ou poussez un côté (petit rond au milieu) ; "
          + "ils se collent contre les murs. Pour couper un espace ouvert en deux pièces sans mur : l'outil « Limite », à gauche du plan." }),
        ...(alertesP.length ? [el("p", { class: "erreur", texte: "Attention : " + alertesP.join(" ; ") + "." })] : []),
        ...(manuelle ? [el("div", { class: "ligne" }, contourBouton)] : []));
      fiche.append(el("label", { texte: "Nom de la pièce" }), liste, libre,
        el("label", { texte: "Sol" }), sol, el("p", { class: "aide", texte: origineDe(e.sol) }),
        el("label", { texte: "Plinthes (la planche au pied des murs)" }), plinthes, el("p", { class: "aide", texte: origine }), ...placard,
        el("label", { texte: "Corniche (la moulure autour du plafond)" }), corniche, el("p", { class: "aide", texte: origineDe(e.corniche) }),
        el("label", { texte: "Une seule pièce avec une autre ?" }), avec,
        el("div", { class: "ligne" }, supprimerBouton("Supprimer cette pièce")));
    } else if (genre === "meuble") {
      $("choix-titre").textContent = C.MEUBLES[e.categorie] || "Meuble";
      const cat = el("select", { id: "f-categorie" }, ...Object.entries(C.MEUBLES).map(([k, n]) => el("option", { value: k, texte: n })));
      cat.value = e.categorie;
      cat.addEventListener("change", () => {
        etat.categorieNouveau = cat.value;
        const taille = C.TAILLES_MEUBLES[cat.value];
        corriger((x) => C.modifierMeuble(x, e.id, { categorie: cat.value, ...(taille ? { dimensions: taille.slice() } : {}) }),
          `C'est : ${C.MEUBLES[cat.value]}.`);
      });
      const champs = ["Largeur", "Profondeur", "Hauteur"].map((nom, i) => {
        const c = el("input", { type: "text", value: formatM(e.dimensions[i]) });
        c.addEventListener("keydown", (ev) => {
          if (ev.key !== "Enter") return;
          const d = e.dimensions.slice();
          d[i] = lireNombre(c.value);
          corriger((x) => C.modifierMeuble(x, e.id, { dimensions: d }), `${nom} : ${formatM(d[i])} m.`);
        });
        return [el("label", { texte: `${nom} (m), puis Entrée` }), c];
      }).flat();
      const tourner = (pas) => corriger((x) => C.modifierMeuble(x, e.id, { face: ((e.face + pas + 540) % 360) - 180 }), "Meuble tourné.");
      fiche.append(el("p", { class: "info", texte: "À la souris : faites-le glisser (dos contre un mur, il s'y colle) ; "
          + "tournez-le avec le rond violet devant lui. Le trait épais est son avant." }),
        el("label", { texte: "C'est…" }), cat, ...champs,
        el("div", { class: "ligne" },
          el("button", { class: "bouton", texte: "↺ 90°", onclick: () => tourner(90) }),
          el("button", { class: "bouton", texte: "↻ 90°", onclick: () => tourner(-90) })),
        el("div", { class: "ligne" }, supprimerBouton("Supprimer ce meuble")));
    } else if (genre === "ouverture") {
      $("choix-titre").textContent = `${NOMS_OUVERTURES[e.type]} de ${formatM(e.largeur)} m`;
      const type = el("select", { id: "f-type" }, ...Object.entries(NOMS_OUVERTURES).map(([k, n]) => el("option", { value: k, texte: n })));
      type.value = e.type;
      type.addEventListener("change", () => corriger((x) => C.modifierOuverture(x, e.id, { type: type.value }), "Type changé."));
      const larg = el("input", { type: "text", id: "f-largeur", value: formatM(e.largeur) });
      const pos = el("input", { type: "text", id: "f-position", value: formatM(e.position) });
      const appliquer = () => {
        const l = lireNombre(larg.value), p = lireNombre(pos.value);
        if (!(l > 0) || !(p >= 0)) return message("Tapez un nombre en mètres, par exemple 0,83.", true);
        corriger((x) => C.modifierOuverture(x, e.id, { largeur: l, position: p }), "Mesures corrigées.");
      };
      for (const champ of [larg, pos]) champ.addEventListener("keydown", (ev) => ev.key === "Enter" && appliquer());
      fiche.append(el("p", { class: "info", texte: "À la souris : faites-la glisser le long du mur (ou jusqu'à un autre mur) ; "
          + "tirez un des ronds à ses bords pour changer sa largeur. Elle se colle seule contre un angle à moins de 8 cm." }),
        el("label", { texte: "C'est…" }), type,
        ...(e.type === "porte" ? [el("label", { texte: "Sens d'ouverture (l'arc vert sur le plan)" }), el("div", { class: "ligne" },
          el("button", { class: "bouton", texte: "⇆ Gonds de l'autre côté",
            onclick: () => corriger((x) => C.inverserSens(x, e.id, "charniere"), "Gonds passés de l'autre côté.") }),
          el("button", { class: "bouton", texte: "⇅ S'ouvre de l'autre côté",
            onclick: () => corriger((x) => C.inverserSens(x, e.id, "ouvre_vers"), "La porte s'ouvre maintenant de l'autre côté.") }))] : []),
        el("label", { texte: "Largeur en mètres, puis Entrée" }), larg,
        el("details", {}, el("summary", { texte: "La déplacer le long du mur" }), el("label", { texte: "Distance depuis le bout du mur (m), puis Entrée" }), pos),
        el("div", { class: "ligne" }, supprimerBouton("Supprimer")));
    } else {
      const l = C.longueur(e.debut, e.fin);
      $("choix-titre").textContent = `Mur de ${formatM(l)} m`;
      const cote = el("input", { type: "text", id: "f-cote", placeholder: `lue : ${formatM(l)} m` });
      const ep = el("input", { type: "text", id: "f-epaisseur", value: formatM(e.epaisseur) });
      const pasEpaisseur = (delta) => {
        const n = Math.round((e.epaisseur + delta) * 1000) / 1000;
        if (n >= 0.02) corrigerMurs((x) => C.modifierMur(x, e.id, { epaisseur: n }), `Épaisseur : ${formatM(n)} m.`);
      };
      const lue = () => {
        const n = lireNombre(cote.value);
        if (!(n > 0)) { message("Tapez la longueur en mètres, par exemple 4,80.", true); return null; }
        return n;
      };
      ep.addEventListener("keydown", (ev) => {
        if (ev.key !== "Enter") return;
        const n = lireNombre(ep.value);
        if (n > 0) corrigerMurs((x) => C.modifierMur(x, e.id, { epaisseur: n }), "Épaisseur corrigée.");
      });
      fiche.append(el("label", { texte: "Sa vraie longueur d'après le plan (m)" }), cote,
        el("div", { class: "ligne" },
          el("button", { class: "bouton principal", texte: "Tout mettre à la bonne taille", title: "Toutes les mesures du plan sont corrigées dans la même proportion",
            onclick: () => { const n = lue(); if (n) corriger((x) => C.mettreAEchelle(x, n / l), "Toutes les mesures du plan sont corrigées."); } }),
          el("button", { class: "bouton", texte: "Ce mur seulement", onclick: () => { const n = lue(); if (n) corriger((x) => C.longueurMur(x, e.id, n), "Longueur du mur corrigée."); } })),
        ...deplacementPrecis(e),
        el("label", { texte: "Épaisseur en mètres" }),
        el("div", { class: "reglage" },
          el("button", { class: "bouton", id: "f-ep-moins", texte: "−", title: "1 cm de moins", onclick: () => pasEpaisseur(-0.01) }), ep,
          el("button", { class: "bouton", id: "f-ep-plus", texte: "+", title: "1 cm de plus", onclick: () => pasEpaisseur(0.01) })),
        el("p", { class: "info", texte: "Pour le rallonger : tirez un des ronds à ses bouts. Pour le déplacer : faites-le glisser. "
          + "Pour changer son épaisseur : tirez le petit rond orange au milieu de sa face." }),
        ...boutonsRedresser(e),
        el("div", { class: "ligne" },
          el("button", { class: "bouton", texte: "Le couper", onclick: () => changerOutil("couper") }),
          el("button", { class: "bouton", texte: "Enlever un morceau", onclick: () => changerOutil("morceau") })),
        el("div", { class: "ligne" }, supprimerBouton("Supprimer ce mur")));
    }
  }

  /** Déplacer un mur d'une distance exacte, dans un sens clair à l'écran. */
  function deplacementPrecis(e) {
    const { d } = sensMur(e);
    const n = [-d[1], d[0]];
    const milieu = [(e.debut[0] + e.fin[0]) / 2, (e.debut[1] + e.fin[1]) / 2];
    const a = px(milieu), b = px([milieu[0] + n[0], milieu[1] + n[1]]);
    const couche = Math.abs(b[1] - a[1]) >= Math.abs(b[0] - a[0]); // la normale va vers le haut ou le bas de l'écran
    const positif = couche ? (b[1] < a[1] ? "↑ Haut" : "↓ Bas") : (b[0] > a[0] ? "→ Droite" : "← Gauche");
    const negatif = couche ? (b[1] < a[1] ? "↓ Bas" : "↑ Haut") : (b[0] > a[0] ? "← Gauche" : "→ Droite");
    const champ = el("input", { type: "text", id: "f-deplace", inputmode: "decimal", placeholder: "en centimètres", value: etat.deplacementPropose == null ? "" : String(etat.deplacementPropose) });
    const pousser = (signe) => {
      const cm = lireNombre(champ.value);
      if (!(cm > 0)) return message("Tapez le déplacement en centimètres, par exemple 10.", true);
      const k = (signe * cm) / 100;
      if (corrigerMurs((x) => C.deplacerMur(x, e.id, [n[0] * k, n[1] * k]), `Mur déplacé de ${cm} cm.`)) etat.deplacementPropose = null;
      rafraichir();
    };
    const boutons = [[positif, 1], [negatif, -1]].sort((u, w) => (u[0] < w[0] ? -1 : 1));
    return [el("label", { texte: "Le déplacer exactement de (cm)" }), champ,
      el("div", { class: "ligne" }, ...boutons.map(([t, signe]) => el("button", { class: "bouton", texte: t, "data-sens": String(signe), onclick: () => pousser(signe) })))];
  }

  function choisir(id) {
    etat.choisi = id;
    rafraichir();
  }

  function supprimerChoisi() {
    if (!etat.choisi) return;
    const nom = nomDe(etat.choisi);
    const estMur = etat.v.logement.murs.some((m) => m.id === etat.choisi);
    if ((estMur ? corrigerMurs : corriger)((x) => C.supprimer(x, etat.choisi), `${nom} : supprimé.`)) etat.choisi = null;
    rafraichir();
  }

  /** Fin du tracé de « Retracer un mur » : les angles cliqués remplacent les morceaux de mur qui les longent. */
  function terminerRetrace() {
    const t = etat.retrace || [];
    if (t.length < 2) { message("Cliquez au moins deux angles.", true); return; }
    const avant = etat.v.logement.murs.length;
    if (corrigerMurs((x) => C.retracerMurs(x, t, epaisseurNouveauMur()), `Mur retracé en ${t.length - 1} morceau${t.length > 2 ? "x" : ""}.`)) {
      etat.retrace = null;
      changerOutil("choisir");
      if (etat.v.logement.murs.length >= avant + t.length - 1) message("Mur tracé : aucun morceau n'a été remplacé (le tracé ne longeait aucun mur). « Revenir en arrière » pour l'enlever.");
    }
  }

  function epaisseurNouveauMur() {
    return 0.1; // une cloison ; à corriger ensuite dans la fiche si c'est un mur porteur
  }

  function changerOutil(outil) {
    etat.outil = outil;
    etat.depart = null;
    etat.retrace = null;
    etat.trace = null;
    etat.relier = null;
    if (outil !== "choisir" && (etat.affichage === "plan" || etat.affichage === "3d")) etat.affichage = "deux";
    rafraichir();
  }

  function message(texte, erreur = false) {
    const m = $("message");
    m.textContent = texte;
    m.className = erreur ? "erreur" : "info";
  }

  // ---------- Souris ----------

  function appui(ev) {
    if (!etat.v) return;
    canvas.setPointerCapture(ev.pointerId);
    if (etat.affichage === "3d") { etat.glisse = { genre: "orbite", dernier: [ev.clientX, ev.clientY], deplacer: ev.shiftKey || ev.button === 2 }; return; }
    const p = ecranVersMetres(ev);
    const tol = metresPour(VISEE, p);
    const lg = etat.v.logement;

    if (etat.outil === "photo") { // photos : l'appareil se glisse (corps) et se tourne (rond) ; ailleurs, on déplace le plan
      const touche = etat.photos && etat.affichage !== "plan" ? toucheAppareil(ev) : null;
      const q = questionPhoto();
      if (touche && q) {
        const e = placeMontree(q);
        etat.glisse = { genre: "appareil", touche, decalage: [e[0] - p[0], e[1] - p[1]] };
        etat.photos.corriger = q.nom;
        if (etat.photos.epingles) delete etat.photos.epingles[q.nom];
      } else etat.glisse = { genre: "vue", dernier: [ev.clientX, ev.clientY], debut: [ev.clientX, ev.clientY], clic: p };
      dessiner();
      return;
    }

    // Une poignée du mur choisi passe avant une pastille posée au même endroit.
    const murPoignee = etat.choisi && lg.murs.find((m) => m.id === etat.choisi);
    const surPoignee = murPoignee && ["debut", "fin"].some((b) => C.longueur(p, murPoignee[b]) <= metresPour(VISEE * 1.5, p));
    const pastille = surPoignee ? null : pastilleSous(ev);
    if (pastille) {
      etat.rangPoint = pastille.rang;
      etat.choisi = null;
      etat.mesure = null;
      montrerPoint();
      return;
    }
    if (etat.affichage === "plan") { // le plan seul : on ne fait que le regarder
      etat.glisse = { genre: "vue", dernier: [ev.clientX, ev.clientY] };
      return;
    }
    if (etat.outil === "retracer") {
      const r = metresPour(VISEE * 1.5, p), q = C.aimanter(lg, p, null, r);
      const t = etat.retrace || (etat.retrace = []);
      if (t.length >= 2 && C.longueur(q, t[t.length - 1]) <= r) { terminerRetrace(); return; }
      if (!t.length || C.longueur(q, t[t.length - 1]) > 0.05) t.push(q);
      rafraichir();
      return;
    }
    if (etat.outil === "mur") {
      const q = C.aimanter(lg, p, etat.depart, metresPour(VISEE * 1.5, p));
      if (!etat.depart) { etat.depart = q; dessiner(); return; }
      if (corrigerMurs((x) => C.ajouterMur(x, etat.depart, q, epaisseurNouveauMur()), "Mur ajouté (cloison de 10 cm).")) {
        etat.choisi = etat.v.logement.murs[etat.v.logement.murs.length - 1].id;
        changerOutil("choisir");
      }
      return;
    }
    if (etat.outil in NOMS_OUVERTURES) {
      const m = C.murLePlusProche(lg, p, tol * 2);
      if (!m) return message("Cliquez sur un mur (ou tout près).", true);
      if (corriger((x) => C.ajouterOuverture(x, m.id, etat.outil, m.le_long), `${NOMS_OUVERTURES[etat.outil]} ajoutée.`)) {
        const o = etat.v.logement.ouvertures;
        etat.choisi = o[o.length - 1].id;
        changerOutil("choisir");
      }
      return;
    }
    if (etat.outil === "couper" || etat.outil === "morceau") {
      const m = C.murLePlusProche(lg, p, tol * 2);
      if (!m) return message("Cliquez sur un mur (ou tout près).", true);
      const t = C.aimanterSurMur(lg, m.id, m.le_long, metresPour(VISEE, p)).t;
      const tr = etat.trace;
      if (!tr || tr.id !== m.id) etat.trace = { id: m.id, t: [t] };
      else if (etat.outil === "couper") tr.t = [t];
      else if (tr.t.length < 2) tr.t.push(t);
      else tr.t[Math.abs(t - tr.t[0]) <= Math.abs(t - tr.t[1]) ? 0 : 1] = t; // reprend la marque la plus proche
      message("");
      rafraichir();
      return;
    }
    if (etat.outil === "relier") {
      const b = C.boutLePlusProche(lg, p, metresPour(VISEE * 2, p), etat.relier && etat.relier.id);
      if (!b) return message(etat.relier ? "Cliquez sur le bout de l'autre mur." : "Cliquez sur le bout d'un mur (un des petits ronds).", true);
      if (!etat.relier) { etat.relier = b; message("Cliquez maintenant sur le bout de l'autre mur."); dessiner(); return; }
      const a = etat.relier;
      if (corrigerMurs((x) => C.relierMurs(x, a.id, a.bout, b.id, b.bout), "Murs reliés.")) changerOutil("choisir");
      return;
    }
    const murOuvert = etat.choisi && lg.murs.find((m) => m.id === etat.choisi);
    if (murOuvert && etat.outil === "choisir" && C.longueur(p, C.poigneeEpaisseur(murOuvert)) <= metresPour(VISEE, p)) {
      etat.glisse = { genre: "epaisseur", id: murOuvert.id, bouge: false };
      return;
    }
    if (murOuvert) {
      const rayon = metresPour(VISEE * 1.5, p);
      for (const bout of ["debut", "fin"]) {
        if (C.longueur(p, murOuvert[bout]) <= rayon) {
          etat.glisse = { genre: "bout", id: murOuvert.id, bout, bouge: false };
          return;
        }
      }
    }
    if (etat.outil === "meuble") {
      if (corriger((x) => C.ajouterMeuble(x, etat.categorieNouveau || "commode", p), "Meuble posé : choisissez ce que c'est dans sa fiche.")) {
        const ms = etat.v.logement.meubles;
        changerOutil("choisir");
        etat.choisi = ms[ms.length - 1].id;
        rafraichir();
      }
      return;
    }
    const meubleOuvert = etat.choisi && (lg.meubles || []).find((q) => q.id === etat.choisi);
    if (meubleOuvert && etat.outil === "choisir" && C.longueur(p, C.poigneeRotation(meubleOuvert)) <= metresPour(VISEE * 1.3, p)) {
      etat.glisse = { genre: "rotation", id: meubleOuvert.id, bouge: false };
      return;
    }
    if (etat.outil === "limite") {
      const k = C.limiteSous(etat.v, p, tol);
      if (k >= 0 && !etat.depart) {
        corriger((x) => C.supprimerLimite(x, k), "Limite enlevée : les deux pièces n'en font plus qu'une.");
        return;
      }
      if (!etat.depart) { etat.depart = C.aimanterCoin(lg, p, metresPour(VISEE * 1.5, p)); dessiner(); return; }
      const a = etat.depart;
      etat.depart = null;
      if (corriger((x) => C.ajouterLimite(x, a, p, metresPour(VISEE * 1.5, p)),
        "Limite ajoutée : l'espace est partagé en deux pièces (sans mur). Donnez un nom à la nouvelle pièce.")) changerOutil("choisir");
      return;
    }
    const pieceOuverte = etat.choisi && (lg.pieces || []).find((q) => q.id === etat.choisi);
    if (pieceOuverte && etat.outil === "choisir") {
      const c = pieceOuverte.contour, rayon = metresPour(VISEE * 1.2, p);
      const k = c.findIndex((q) => C.longueur(p, q) <= rayon);
      if (k >= 0) { etat.glisse = { genre: "coin", id: pieceOuverte.id, k, bouge: false }; return; }
      const m = c.findIndex((q, i) => { const r2 = c[(i + 1) % c.length]; return C.longueur(p, [(q[0] + r2[0]) / 2, (q[1] + r2[1]) / 2]) <= rayon; });
      if (m >= 0) { etat.glisse = { genre: "cote", id: pieceOuverte.id, k: m, bouge: false }; return; }
    }
    const ouvertureOuverte = etat.choisi && (lg.ouvertures || []).find((o) => o.id === etat.choisi);
    if (ouvertureOuverte) {
      const bords = C.bordsOuverture(lg, ouvertureOuverte);
      const rayon = metresPour(VISEE * 1.2, p);
      for (const bord of [0, 1]) {
        if (bords && C.longueur(p, bords[bord]) <= rayon) {
          etat.glisse = { genre: "bord", id: ouvertureOuverte.id, bord, bouge: false };
          return;
        }
      }
    }
    const sous = C.elementSous(lg, p, tol);
    if (sous) {
      etat.choisi = sous.id;
      if (sous.genre === "mur") etat.glisse = { genre: "mur", id: sous.id, depart: p, bouge: false };
      if (sous.genre === "ouverture") etat.glisse = { genre: "ouverture", id: sous.id, depart: p, bouge: false };
      if (sous.genre === "meuble") etat.glisse = { genre: "meuble", id: sous.id, depart: p, bouge: false };
      rafraichir();
    } else {
      etat.choisi = null;
      etat.glisse = { genre: "vue", dernier: [ev.clientX, ev.clientY] };
      rafraichir();
    }
  }

  function mouvement(ev) {
    if (!etat.v) return;
    const p = ecranVersMetres(ev);
    etat.souris = p;
    if (!etat.glisse && etat.outil === "choisir") canvas.style.cursor = pastilleSous(ev) ? "pointer" : "grab";
    if (!etat.glisse) {
      const s = etat.outil === "choisir" && !etat.photos && etat.affichage !== "plan" && etat.affichage !== "3d"
        ? C.elementSous(etat.v.logement, p, metresPour(VISEE, p)) : null;
      etat.vise = s ? s.id : null;
    }
    if (!etat.glisse && etat.outil === "photo" && etat.photos) {
      const touche = toucheAppareil(ev), q = questionPhoto();
      canvas.style.cursor = touche === "tourner" ? "alias" : touche ? "move"
        : q && choixDePiece(q) && (etat.v.logement.pieces || []).some((x) => C.dansPolygone(p, x.contour)) ? "pointer" : "grab";
    }
    const g = etat.glisse;
    if (etat.affichage === "3d") canvas.style.cursor = g ? "grabbing" : "grab";
    if (g && g.genre === "orbite") {
      const v3 = etat.vue3d, dx = ev.clientX - g.dernier[0], dy = ev.clientY - g.dernier[1];
      g.dernier = [ev.clientX, ev.clientY];
      if (v3 && g.deplacer) { v3.dx += dx; v3.dy += dy; }
      else if (v3) { v3.cap = (v3.cap - dx * 0.4 + 360) % 360; v3.pente = Math.max(12, Math.min(89, v3.pente + dy * 0.3)); }
    } else if (g && g.genre === "vue") {
      etat.vue.dx += ev.clientX - g.dernier[0];
      etat.vue.dy += ev.clientY - g.dernier[1];
      g.dernier = [ev.clientX, ev.clientY];
    } else if (g && g.genre === "appareil") {
      const q = questionPhoto(), e = placeMontree(q);
      if (q && e) {
        const r3 = (x) => Math.round(x * 1000) / 1000;
        etat.photos.endroits[q.nom] = g.touche === "tourner"
          ? [e[0], e[1], Math.round(Math.atan2(p[1] - e[1], p[0] - e[0]) * 1800 / Math.PI) / 10]
          : [r3(p[0] + g.decalage[0]), r3(p[1] + g.decalage[1]), e[2] ?? 90];
      }
    } else if (g && g.genre === "bout") {
      const a = C.accrocherBout(etat.v.logement, g.id, g.bout, p, metresPour(VISEE * 1.5, p));
      etat.accroche = a.accroche ? a.point : null;
      try {
        etat.apercu = C.deplacerBout(etat.v, g.id, g.bout, a.point);
        g.point = a.point;
        g.erreur = null;
      } catch (e) {
        g.erreur = e.message; // on garde l'aperçu précédent
      }
    } else if (g && g.genre === "meuble") {
      const delta = [p[0] - g.depart[0], p[1] - g.depart[1]];
      if (Math.hypot(...delta) > metresPour(3, p)) g.bouge = true;
      if (g.bouge) {
        g.delta = delta;
        g.rayon = metresPour(VISEE * 1.5, p);
        try { etat.apercu = C.deplacerMeuble(etat.v, g.id, delta, g.rayon); } catch (e) { /* aperçu précédent */ }
      }
    } else if (g && g.genre === "rotation") {
      g.bouge = true;
      g.point = p;
      try { etat.apercu = C.tournerMeuble(etat.v, g.id, p); } catch (e) { /* aperçu précédent */ }
    } else if (g && g.genre === "epaisseur") {
      g.bouge = true;
      const mur = etat.v.logement.murs.find((m) => m.id === g.id);
      g.epaisseur = C.epaisseurDepuisPoignee(mur, p);
      try { etat.apercu = C.modifierMur(etat.v, g.id, { epaisseur: g.epaisseur }); } catch (e) { /* aperçu précédent */ }
      message(`Épaisseur : ${Math.round(g.epaisseur * 100)} cm`);
    } else if (g && (g.genre === "coin" || g.genre === "cote")) {
      g.bouge = true;
      try {
        const rayon = metresPour(VISEE * 1.5, p);
        etat.apercu = g.genre === "coin" ? C.deplacerCoinPiece(etat.v, g.id, g.k, p, rayon) : C.deplacerCotePiece(etat.v, g.id, g.k, p, rayon);
        g.point = p;
        g.rayon = rayon;
      } catch (e) { /* on garde l'aperçu précédent */ }
    } else if (g && (g.genre === "ouverture" || g.genre === "bord")) {
      if (g.genre === "bord" || C.longueur(p, g.depart) > metresPour(3, p)) g.bouge = true;
      if (g.bouge) {
        try {
          etat.apercu = g.genre === "bord" ? C.etirerOuverture(etat.v, g.id, g.bord, p)
            : C.deplacerOuverture(etat.v, g.id, p, metresPour(VISEE * 2, p));
          g.point = p;
          g.erreur = null;
        } catch (e) { g.erreur = e.message; } // on garde l'aperçu précédent
      }
    } else if (g && g.genre === "mur") {
      const delta = [p[0] - g.depart[0], p[1] - g.depart[1]];
      if (Math.hypot(...delta) > metresPour(3, p)) g.bouge = true;
      if (g.bouge) {
        try { etat.apercu = C.deplacerMur(etat.v, g.id, delta); g.delta = delta; } catch (e) { /* on garde l'aperçu précédent */ }
      }
    }
    dessiner();
  }

  function relache() {
    const g = etat.glisse;
    etat.glisse = null;
    etat.apercu = null;
    etat.accroche = null;
    if (g && g.genre === "appareil") {
      const q = questionPhoto();
      if (q) { delete etat.photos.pieces[q.nom]; etat.photos.passees = etat.photos.passees.filter((n) => n !== q.nom); }
      garderPhotos();
      rafraichir();
      return;
    }
    if (g && g.genre === "vue" && g.clic && etat.outil === "photo" && etat.photos && Math.hypot(g.dernier[0] - g.debut[0], g.dernier[1] - g.debut[1]) < 5) {
      const q = questionPhoto(); // un simple clic sur le plan : la pièce choisie, ou l'appareil posé là
      const piece = (etat.v.logement.pieces || []).find((x) => C.dansPolygone(g.clic, x.contour));
      if (q && choixDePiece(q)) { if (piece) choisirPiece(piece.id); }
      else if (q && placeMontree(q) && piece) {
        etat.photos.endroits[q.nom] = [Math.round(g.clic[0] * 1000) / 1000, Math.round(g.clic[1] * 1000) / 1000, placeMontree(q)[2] ?? 90];
        etat.photos.corriger = q.nom;
        if (etat.photos.epingles) delete etat.photos.epingles[q.nom];
        garderPhotos();
        rafraichir();
      }
      return;
    }
    if (g && g.genre === "bout") {
      if (g.erreur) message(g.erreur, true);
      if (g.point) corrigerMurs((x) => C.deplacerBout(x, g.id, g.bout, g.point), "Bout du mur déplacé.");
      else dessiner();
    } else if (g && g.genre === "meuble" && g.bouge && g.delta) {
      corriger((x) => C.deplacerMeuble(x, g.id, g.delta, g.rayon), "Meuble déplacé (il se colle dos au mur s'il en est tout près).");
    } else if (g && g.genre === "rotation" && g.bouge && g.point) {
      corriger((x) => C.tournerMeuble(x, g.id, g.point), "Meuble tourné.");
    } else if (g && g.genre === "epaisseur" && g.bouge && g.epaisseur) {
      corrigerMurs((x) => C.modifierMur(x, g.id, { epaisseur: g.epaisseur }), `Épaisseur du mur : ${Math.round(g.epaisseur * 100)} cm.`);
    } else if (g && (g.genre === "coin" || g.genre === "cote") && g.bouge && g.point) {
      const faire = g.genre === "coin" ? (x) => C.deplacerCoinPiece(x, g.id, g.k, g.point, g.rayon) : (x) => C.deplacerCotePiece(x, g.id, g.k, g.point, g.rayon);
      if (corriger(faire, "Pièce redimensionnée à la main (ce contour sera gardé).")) {
        const alertes = C.alertesPiece(etat.v.logement, g.id);
        if (alertes.length) message("Attention : " + alertes.join(" ; ") + ".", true);
      }
    } else if (g && g.genre === "ouverture" && g.bouge && g.point) {
      if (g.erreur) message(g.erreur, true);
      corriger((x) => C.deplacerOuverture(x, g.id, g.point, metresPour(VISEE * 2, g.point)),
        "Ouverture déplacée (elle reste dans le mur, sans déborder dans un angle).");
    } else if (g && g.genre === "bord" && g.bouge && g.point) {
      corriger((x) => C.etirerOuverture(x, g.id, g.bord, g.point), "Largeur de l'ouverture changée.");
    } else if (g && g.genre === "mur" && g.bouge && g.delta) {
      corrigerMurs((x) => C.deplacerMur(x, g.id, g.delta), "Mur déplacé (les murs et pièces qui le touchent ont suivi).");
    } else dessiner();
  }

  // ---------- Valider ----------

  function demander(titre, texte) {
    return new Promise((reponse) => {
      $("confirmation-titre").textContent = titre;
      $("confirmation-texte").textContent = texte;
      $("fond-confirmation").hidden = false;
      const fin = (oui) => { $("fond-confirmation").hidden = true; reponse(oui); };
      $("confirmation-oui").onclick = () => fin(true);
      $("confirmation-non").onclick = () => fin(false);
    });
  }

  async function valider() {
    if (!etat.v) return;
    const erreurs = C.verifierCoherence(etat.v.logement);
    if (erreurs.length) {
      message("Impossible de terminer : " + erreurs.join(" ; "), true);
      return;
    }
    if (empreinteMurs(etat.v) !== etat.references.get(etat.v)) {
      const ok = await demander("Les pièces ne sont pas à jour",
        "Vous avez changé des murs sans recalculer les pièces : leurs surfaces peuvent être fausses. Revenez cliquer sur « Recalculer les pièces », ou terminez quand même.");
      if (!ok) return;
    }
    if (etat.points.length) {
      const ok = await demander(`Il reste ${etat.points.length} point(s) à vérifier`,
        "Vous pouvez revenir les vérifier, ou terminer quand même : ce qui reste en doute sera noté dans le rapport.");
      if (!ok) return;
    }
    if (etat.photos && bilanPhotos().sans_reponse.length > bilanPhotos().sans_reponse_controle.length) { // (une photo à contrôler sans réponse garde sa place : rien à demander)
      const b = bilanPhotos(), reste = b.sans_reponse.length - b.sans_reponse_controle.length, gardees = b.sans_reponse_endroit.length;
      const ok = await demander(`Il reste ${reste} photo${reste > 1 ? "s" : ""} sans réponse`,
        "Vous pouvez y revenir, ou terminer quand même : " + (gardees === reste ? "Atelya gardera la place qu'il propose pour ces photos."
          : gardees ? "Atelya laissera de côté les photos qu'il n'a pas su ranger, et gardera sa place pour celles dont il doutait seulement de l'endroit."
            : "Atelya laissera ces photos de côté."));
      if (!ok) return;
    }
    noter(etat.suite && etat.suite.phase === "plan" ? "Terminer le plan" : "Valider");
    const r = C.resultat(etat.v, { corrections: etat.historique.length, journal: etat.journal });
    if (etat.photos) {
      const b = bilanPhotos();
      r.photos = { endroits: b.endroits, passees: b.passees };
      const appareils = appareilsDonnes(b.endroits);
      if (Object.keys(appareils).length) r.photos.appareils = appareils; // (8/12/2026) l'appareil entier, réglé par les coins
      if (Object.keys(b.pieces).length) r.photos.pieces = b.pieces; // (8/12/2026) la pièce choisie quand Atelya hésitait
    }
    etat.resultat = r;
    if (etat.suite && (etat.suite.phase === "plan" || etat.suite.phase === "questions")) return remettreAAtelya(r);
    if (integre && origineSite) {
      versSite({ type: PREFIXE + "valide", resultat: r });
      message("Vérification envoyée au site.");
    } else {
      if (!r.photos || etat.historique.length) telecharger(`${r.projet_id}-logement.json`, r.logement);
      if (r.photos) telecharger(`${r.projet_id}-photos.json`, { schema: "reponses-photos/0.1", projet_id: r.projet_id, photos: r.photos });
      message(r.photos ? "Réponses sur les photos enregistrées (dossier Téléchargements)." : "Logement corrigé enregistré (dossier Téléchargements).");
    }
  }

  function telecharger(nom, objet) {
    const blob = new Blob([JSON.stringify(objet, null, 2) + "\n"], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = nom;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  async function ouvrirDepuisSite(verification, plan) {
    try {
      const source = plan instanceof Blob ? URL.createObjectURL(plan) : plan;
      ouvrir(verification, await chargerImage(source));
    } catch (e) {
      message("Ouverture impossible : " + e.message, true);
    }
  }

  window.addEventListener("message", (ev) => {
    if (!integre || ev.source !== window.parent || ev.origin !== origineSite) return; // messages d'ailleurs : ignorés
    const m = ev.data || {};
    if (m.type === PREFIXE + "ouvrir") ouvrirDepuisSite(m.verification, m.plan);
    if (m.type === PREFIXE + "photos") suiteRecue(m.etat);
  });

  // ---------- Événements ----------

  $("fichiers").addEventListener("change", (ev) => ouvrirFichiers(ev.target.files));
  $("exemple").addEventListener("click", ouvrirExemple);
  $("zoom-plus").addEventListener("click", () => zoomer(1.25));
  $("zoom-moins").addEventListener("click", () => zoomer(0.8));
  $("zoom-ajuster").addEventListener("click", () => ajuster(true));
  $("annuler").addEventListener("click", annuler);
  $("valider").addEventListener("click", valider);
  document.querySelectorAll("[data-vue]").forEach((b) => b.addEventListener("click", () => {
    etat.affichage = b.dataset.vue;
    etat.choisi = null;
    if (etat.outil !== "choisir" && etat.outil !== "photo") changerOutil("choisir");
    rafraichir();
  }));
  function refairePieces() {
    if (!etat.v) return;
    const r = C.piecesDepuisMurs(etat.v.logement, etat.v.limites || []);
    const parties = [`${r.pieces.length} pièce(s)`];
    if (r.reunies) parties.push(`${r.reunies} réunie(s) à une voisine`);
    if (r.nouvelles) parties.push(`${r.nouvelles} nouvelle(s)`);
    if (r.ouvertes.length) parties.push(`${r.ouvertes.length} pas fermée(s) : suivez les points ci-dessus`);
    etat.fermeture = true;
    if (corriger((x) => C.recalculerPieces(x), parties.join(" ; ") + ".")) {
      etat.references.set(etat.v, empreinteMurs(etat.v));
      etat.rangPoint = 0;
      etat.choisi = null;
      montrerPoint();
      sauvegarder();
    }
  }
  $("telecharger-travail").addEventListener("click", () => {
    if (etat.v) telecharger(`${etat.v.logement.projet_id}-travail.json`, photoDuTravail());
  });
  $("fichier-travail").addEventListener("change", async (ev) => {
    const f = ev.target.files[0];
    ev.target.value = "";
    if (!f || !etat.v) return;
    try { reprendre(JSON.parse(await lireTexte(f))); } catch (e) { message("Ce fichier est illisible : " + e.message, true); }
  });
  $("repartir").addEventListener("click", repartir);
  $("recalculer-pieces").addEventListener("click", refairePieces);
  $("recalculer-pieces-2").addEventListener("click", refairePieces);
  $("point-precedent").addEventListener("click", () => allerAuPoint(-1));
  $("point-suivant").addEventListener("click", () => allerAuPoint(1));
  $("photo-precedente").addEventListener("click", () => allerALaPhoto(-1));
  $("photo-suivante").addEventListener("click", () => allerALaPhoto(1));
  $("photo-passer").addEventListener("click", () => { repondrePhoto(null, true, true); });
  $("fondu").addEventListener("input", (ev) => { etat.fondu = Number(ev.target.value); dessinerSquelette(); });
  $("plan-en-grand").addEventListener("click", () => planEnGrand(true, "photo"));
  // La petite carte des photos : cachée ou montrée d'un clic, et gardée ainsi d'une photo à l'autre et d'une visite à l'autre.
  const cacherCarte = (oui) => {
    document.body.classList.toggle("carte-cachee", oui);
    try { localStorage.setItem("atelya-carte-cachee", oui ? "1" : "0"); } catch (e) { /* navigateur sans mémoire */ }
    disposer();
  };
  $("cacher-carte").addEventListener("click", () => cacherCarte(true));
  $("bouton-montrer-carte").addEventListener("click", () => cacherCarte(false));
  try { if (localStorage.getItem("atelya-carte-cachee") === "1") document.body.classList.add("carte-cachee"); } catch (e) { /* idem */ }
  $("corriger-plan").addEventListener("click", () => planEnGrand(!etat.pleinPlan, "choisir"));
  $("vue-ensemble").addEventListener("click", ouvrirEnsemble);
  $("ensemble-fermer").addEventListener("click", () => { $("ensemble").hidden = true; });
  $("ensemble-toutes").addEventListener("click", toutesBonnes);
  $("revoir-visite").addEventListener("click", () => visite(0));
  $("visite-passer").addEventListener("click", () => visite(VISITE.length));
  const arrondiR = (x, n) => Math.round(x * 10 ** n) / 10 ** n;
  const surReglette = (id, champ, valeur) => {
    $(id).addEventListener("input", (ev) => reglerAppareil(champ, valeur(Number(ev.target.value))));
    $(id).addEventListener("change", (ev) => reglerAppareil(champ, valeur(Number(ev.target.value)), true));
  };
  surReglette("regle-zoom", "f", (v) => arrondiR(C.zoomPourAngle(130 - v, questionPhoto().largeur), 1));
  surReglette("regle-hauteur", "z", (v) => arrondiR(v, 3));
  surReglette("regle-inclinaison", "tangage", (v) => arrondiR(v, 2));
  let molette = null;
  $("scene-photo").addEventListener("wheel", (ev) => { // la molette sur la photo : le zoom
    const q = questionPhoto(), a = q && !choixDePiece(q) && !etat.pleinPlan ? appareilComplet(q) : null;
    if (!a) return;
    ev.preventDefault();
    const f = Math.min(3 * q.largeur, Math.max(0.25 * q.largeur, a.f * Math.exp(-ev.deltaY / 1500)));
    reglerAppareil("f", arrondiR(f, 1));
    afficherReglages(q);
    clearTimeout(molette);
    molette = setTimeout(() => { garderPhotos(); rafraichir(); }, 350);
  }, { passive: false });
  const calque = $("scene-calque");
  calque.addEventListener("pointerdown", appuiCoin);
  calque.addEventListener("pointerup", relacheCoin);
  calque.addEventListener("pointercancel", relacheCoin);
  calque.addEventListener("dblclick", enleverCoin);
  calque.addEventListener("pointermove", (ev) => {
    if (glisseCoin(ev)) return;
    const coin = !etat.pleinPlan ? poigneeSous(ev) : null;
    if (coin) {
      calque.style.cursor = "grab";
      calque.title = coin.posee ? "Posé : glissez-le encore, ou double-cliquez pour l'enlever" : "Glissez ce coin de la pièce sur le vrai coin de la photo";
      if (etat.survolPhoto) { etat.survolPhoto = null; dessinerSquelette(); }
      return;
    }
    const t = pointSurPhoto(ev);
    const id = t && t.sorte === "ouverture" ? t.id : null;
    calque.style.cursor = etat.pleinPlan ? "pointer" : t && (t.sorte === "ouverture" || t.sorte === "mur") ? "pointer" : "default";
    calque.title = etat.pleinPlan ? "Remettre la photo en grand" : id ? "Toucher pour l'enlever ou la changer" : t && t.sorte === "mur" ? "Toucher pour ajouter une porte ou une fenêtre ici" : "";
    if (id !== etat.survolPhoto) { etat.survolPhoto = id; dessinerSquelette(); }
  });
  calque.addEventListener("pointerleave", () => { if (etat.survolPhoto) { etat.survolPhoto = null; dessinerSquelette(); } });
  $("scene-photo").addEventListener("click", (ev) => {
    if (etat.pleinPlan) { planEnGrand(false); return; }
    if (ev.target !== calque) return;
    if (etat.ignorerClic) { etat.ignorerClic = false; return; }
    if (poigneeSous(ev)) return; // un coin : il se glisse, il ne s'ouvre pas
    const t = pointSurPhoto(ev);
    if (t && (t.sorte === "ouverture" || t.sorte === "mur")) ouvrirBulle(t, ev);
    else { fermerBulle(); if (etat.choisi) { etat.choisi = null; rafraichir(); } }
  });
  $("attente-fermer").addEventListener("click", () => montrerAttente(null));
  $("fermer-choix").addEventListener("click", () => choisir(null));
  $("arreter-outil").addEventListener("click", () => (etat.outil === "retracer" && etat.retrace && etat.retrace.length >= 2 ? terminerRetrace() : changerOutil("choisir")));
  const volet = (bouton, cible) => $(bouton).addEventListener("click", () => {
    const ouvert = $(cible).hidden;
    $(cible).hidden = !ouvert;
    $(bouton).setAttribute("aria-expanded", String(ouvert));
    if (ouvert) $(cible).scrollIntoView({ block: "start" });
  });
  volet("ouvrir-pieces", "liste-pieces");
  volet("ouvrir-aide", "aide");
  $("abandonner").addEventListener("click", () => { versSite({ type: PREFIXE + "abandon" }); message("Vérification abandonnée."); });
  $("refaire").addEventListener("click", refaire);
  document.querySelectorAll("[data-outil]").forEach((b) => b.addEventListener("click", () => changerOutil(b.dataset.outil)));

  const zone = $("zone");
  zone.addEventListener("dragover", (ev) => { ev.preventDefault(); zone.classList.add("depot"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("depot"));
  zone.addEventListener("drop", (ev) => { ev.preventDefault(); zone.classList.remove("depot"); ouvrirFichiers(ev.dataTransfer.files); });

  canvas.addEventListener("pointerdown", appui);
  canvas.addEventListener("pointermove", mouvement);
  canvas.addEventListener("pointerleave", () => { if (etat.vise) { etat.vise = null; dessiner(); } });
  canvas.addEventListener("pointerup", relache);
  canvas.addEventListener("pointercancel", relache);
  canvas.addEventListener("dblclick", () => { if (etat.affichage === "3d") { etat.vue3d = null; dessiner(); } });
  canvas.addEventListener("contextmenu", (ev) => { if (etat.affichage === "3d") ev.preventDefault(); });
  canvas.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    if (etat.affichage === "3d") { zoomer(Math.exp(-ev.deltaY / 300)); return; }
    const r = canvas.getBoundingClientRect();
    zoomer(Math.exp(-ev.deltaY / (ev.ctrlKey ? 100 : 300)), [ev.clientX - r.left, ev.clientY - r.top]);
  }, { passive: false });
  window.addEventListener("keydown", (ev) => {
    const dansChamp = ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName);
    const cmd = ev.metaKey || ev.ctrlKey;
    if (cmd && ev.key.toLowerCase() === "z") { ev.preventDefault(); ev.shiftKey ? refaire() : annuler(); return; }
    if (cmd && ev.key.toLowerCase() === "y") { ev.preventDefault(); refaire(); return; }
    if (!$("visite").hidden) { // la visite guidée : Entrée pour la suite, Échap pour la passer
      if (ev.key === "Enter" || ev.key === "ArrowRight") { ev.preventDefault(); $("visite-suite").click(); }
      if (ev.key === "Escape") $("visite-passer").click();
      return;
    }
    if (!$("ensemble").hidden) { if (ev.key === "Escape") $("ensemble").hidden = true; return; }
    if (dansChamp) return;
    if (ev.key === "Enter" && etat.outil === "retracer") { ev.preventDefault(); terminerRetrace(); return; }
    if (ev.key === "Escape") {
      if (!$("photo-bulle").hidden) { fermerBulle(); return; }
      etat.depart = null;
      etat.choisi = null;
      changerOutil(etat.photos && (!etat.pleinPlan || etat.outil === "photo") ? "photo" : "choisir");
      return;
    }
    if (etat.photos && questionPhoto() && !cmd && !ev.altKey) { // photos : ← → pour changer de photo ; 1 2 3, O, N, Entrée = les boutons
      if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); allerALaPhoto(ev.key === "ArrowLeft" ? -1 : 1); return; }
      const k = ev.key === "Enter" ? "o" : ev.key.toLowerCase();
      const b = document.querySelector(`#photo-choix [data-touche="${k}"], #photo-actions [data-touche="${k}"]`);
      if (b && !b.disabled) { ev.preventDefault(); b.click(); return; }
    }
    if ((ev.key === "Delete" || ev.key === "Backspace") && etat.choisi) { ev.preventDefault(); supprimerChoisi(); }
    if (ev.key === "+" || ev.key === "=") zoomer(1.25);
    if (ev.key === "-") zoomer(0.8);
  });
  window.addEventListener("resize", () => { if (etat.vue3d) etat.vue3d.echelle = null; placerScene(); dessiner(); });
  window.Verification.appareilALEcran = appareilALEcran;
  window.Verification.planEnGrand = planEnGrand; // pour les essais automatiques // pour les tests : où sont le corps et le rond de l'appareil
  rafraichir();

  // Au démarrage : dans le site, on se cache des boutons inutiles et on prévient qu'on est prêt.
  if (integre) {
    $("abandonner").hidden = false;
    $("accueil").textContent = "En attente du plan envoyé par le site…";
    if (!origineSite) message("Adresse du site inconnue : ajoutez ?origine=https://… à l'adresse de l'écran.", true);
    versSite({ type: PREFIXE + "pret", version: C.VERSION_VERIFICATION });
  }
  // Ou bien : ?verification=…&plan=… (adresses des deux fichiers, sur le même site que l'écran).
  if (parametres.get("verification") && parametres.get("plan")) {
    fetch(parametres.get("verification"))
      .then((r) => { if (!r.ok) throw new Error(`fichier de vérification introuvable (${r.status})`); return r.json(); })
      .then((v) => ouvrirDepuisSite(v, parametres.get("plan")))
      .catch((e) => message("Ouverture impossible : " + e.message, true));
  }
})();

