/*
 * Calculs de l'écran de vérification : passage mètres → pixels du plan,
 * formes à dessiner (murs, ouvertures, pièces), repérage des doutes.
 *
 * Aucun dessin ici, seulement des calculs : on peut donc les tester seuls
 * (voir tests/verif.test.js, lancé avec Node.js).
 *
 * Deux repères (mêmes conventions que la page de saisie de l'étape 3) :
 * - les PIXELS de l'image du plan : x vers la droite, y vers le BAS ;
 * - les MÈTRES du logement : x vers l'est, y vers le NORD (vers le haut),
 *   origine au coin intérieur sud-ouest.
 *
 * Le « calage » dit comment poser les mètres sur l'image. Deux façons de l'écrire :
 * - simple (plan à plat) : {"px_par_m": 100, "origine_px": [210, 760]} ;
 * - générale : {"matrice": [[a,b,c],[d,e,f],[g,h,i]]}, qui donne pour un point (x, y)
 *   en mètres le pixel (u/w, v/w) avec [u, v, w] = matrice × [x, y, 1].
 *   Elle couvre aussi un plan tourné ou une photo prise de biais.
 *
 * 08/11/2026 : le doute « plusieurs_niveaux » (moteur/doutes.py 0.2.0 : l'image dessine plusieurs niveaux
 * ou logements, un seul a été lu) devient le PREMIER point à vérifier, avant même l'échelle, avec les parties
 * non lues entourées (`blocs_px`, en pixels de l'image). Sans lui, rien ne disait qu'un étage manquait.
 */
(function (racine) {
  "use strict";

  const VERSION_VERIFICATION = "verification/0.1";
  const SEUIL_CONFIANCE = 0.7; // en dessous, Atelya hésite : l'élément passe en orange
  const MUR_COURT = 0.3; // m
  const PORTE_ETROITE = 0.55; // m
  const OUVERTURE_LARGE = 3.0; // m
  const RECOUVREMENT_TOLERE = 0.01; // m : même tolérance que moteur/geometrie.py entre deux ouvertures voisines

  function arrondi(valeur, decimales = 2) {
    const f = 10 ** decimales;
    return Math.round(valeur * f) / f + 0;
  }

  // ---------- Calage ----------

  /** Transforme un calage (simple ou général) en matrice 3 × 3. */
  function matriceDuCalage(calage) {
    if (!calage) throw new Error("calage absent");
    if (calage.matrice) {
      const m = calage.matrice;
      if (m.length !== 3 || m.some((l) => l.length !== 3 || l.some((v) => !Number.isFinite(v)))) {
        throw new Error("la matrice du calage doit avoir 3 lignes de 3 nombres");
      }
      return m.map((l) => l.slice());
    }
    const s = calage.px_par_m;
    const o = calage.origine_px;
    if (!(s > 0) || !Array.isArray(o) || o.length !== 2) {
      throw new Error("calage incomplet : il faut px_par_m et origine_px, ou une matrice");
    }
    return [
      [s, 0, o[0]],
      [0, -s, o[1]],
      [0, 0, 1],
    ];
  }

  /** Un point en mètres → le pixel correspondant sur l'image du plan. */
  function versPixel(m, p) {
    const u = m[0][0] * p[0] + m[0][1] * p[1] + m[0][2];
    const v = m[1][0] * p[0] + m[1][1] * p[1] + m[1][2];
    const w = m[2][0] * p[0] + m[2][1] * p[1] + m[2][2];
    if (Math.abs(w) < 1e-12) throw new Error("point hors du calage");
    return [u / w, v / w];
  }

  // ---------- Formes (en mètres) ----------

  function longueur(a, b) {
    return Math.hypot(b[0] - a[0], b[1] - a[1]);
  }

  /** Direction unitaire d'un mur, et sa normale (vers la gauche). */
  function axes(mur) {
    const l = longueur(mur.debut, mur.fin);
    const d = [(mur.fin[0] - mur.debut[0]) / l, (mur.fin[1] - mur.debut[1]) / l];
    return { l, d, n: [-d[1], d[0]] };
  }

  /** Rectangle d'un morceau de mur, de `de` à `a` mètres le long de l'axe, épaisseur `ep`. */
  function bande(mur, de, a, ep) {
    const { d, n } = axes(mur);
    const h = ep / 2;
    const p = (t, s) => [mur.debut[0] + d[0] * t + n[0] * s, mur.debut[1] + d[1] * t + n[1] * s];
    return [p(de, -h), p(a, -h), p(a, h), p(de, h)];
  }

  /** Le mur dessiné : son rectangle, rallongé d'une demi-épaisseur à chaque bout pour fermer les angles. */
  function polygoneMur(mur) {
    const { l } = axes(mur);
    const h = mur.epaisseur / 2;
    return bande(mur, -h, l + h, mur.epaisseur);
  }

  /**
   * Le mur tel que l'écran le DESSINE (9/12/2026, NT : « plein de traits qui dépassent ») : chaque bout n'est rallongé que
   * s'il touche un autre mur, et seulement de la demi-épaisseur de CE mur (il s'arrête à sa face d'en face) ; un bout libre
   * n'est pas rallongé. polygoneMur (rallongé de sa propre demi-épaisseur) reste pour le reste des calculs.
   */
  function polygoneMurDessine(lg, mur) {
    const { l } = axes(mur);
    const rallonge = (bout) => {
      let r = 0;
      for (const o of lg.murs) {
        if (o === mur || o.id === mur.id) continue;
        if (projection(bout, o.debut, o.fin).dist <= o.epaisseur / 2 + 0.02) r = Math.max(r, o.epaisseur / 2);
      }
      return r;
    };
    return bande(mur, -rallonge(mur.debut), l + rallonge(mur.fin), mur.epaisseur);
  }

  /** L'ouverture dessinée : un rectangle un peu plus épais que son mur, à sa place. */
  function polygoneOuverture(ouverture, mur) {
    return bande(mur, ouverture.position, ouverture.position + ouverture.largeur, mur.epaisseur * 1.6);
  }

  function surfacePolygone(points) {
    let total = 0;
    for (let i = 0; i < points.length; i++) {
      const [x1, y1] = points[i];
      const [x2, y2] = points[(i + 1) % points.length];
      total += x1 * y2 - x2 * y1;
    }
    return Math.abs(total) / 2;
  }

  /** Point où écrire le nom d'une pièce : le centre de son contour (centre de gravité). */
  function centrePolygone(points) {
    let a = 0, cx = 0, cy = 0;
    for (let i = 0; i < points.length; i++) {
      const [x1, y1] = points[i];
      const [x2, y2] = points[(i + 1) % points.length];
      const k = x1 * y2 - x2 * y1;
      a += k; cx += (x1 + x2) * k; cy += (y1 + y2) * k;
    }
    if (Math.abs(a) < 1e-12) {
      const n = points.length;
      return [points.reduce((s, p) => s + p[0], 0) / n, points.reduce((s, p) => s + p[1], 0) / n];
    }
    return [cx / (3 * a), cy / (3 * a)];
  }

  // ---------- Doutes ----------

  /**
   * La liste des doutes à montrer en orange.
   * Deux sources : ceux qu'Atelya a écrits dans le fichier (`doutes`), et ceux
   * que la page repère seule (confiance basse, mur très court, porte très étroite…).
   * Chaque doute : {element (id ou null), zone_px (rectangle [x, y, l, h] ou null), raison}.
   */
  function trouverDoutes(verification) {
    const lg = verification.logement;
    const doutes = [];
    const deja = new Set();
    const verifies = new Set(verification.verifies || []);
    const resolus = new Set(verification.resolus || []);
    const ajouter = (element, raison, zone_px = null, propositions = null, origine = null) => {
      const cle = `${element}|${raison}`;
      if (deja.has(cle) || resolus.has(cle) || (element != null && verifies.has(element))) return;
      deja.add(cle);
      const doute = { cle, element, zone_px, raison, propositions: propositions || propositionsAuto(lg, element) };
      if (origine && origine.code) doute.code = origine.code;
      if (origine && origine.gravite) doute.gravite = origine.gravite;
      if (origine && Array.isArray(origine.blocs_px)) doute.blocs_px = origine.blocs_px;
      doutes.push(doute);
    };

    const ids = new Set([...lg.murs, ...(lg.ouvertures || []), ...(lg.pieces || []), ...(lg.meubles || [])].map((e) => e.id));
    for (const d of verification.doutes || []) {
      if (d.element != null && !ids.has(d.element)) continue; // élément supprimé entre-temps
      ajouter(d.element ?? null, d.raison || "à vérifier", d.zone_px ?? null, d.propositions || null, d);
    }

    const murs = new Map(lg.murs.map((m) => [m.id, m]));
    const dejaEcrits = new Set((verification.doutes || []).map((d) => d.element).filter((x) => x != null));
    for (const e of [...lg.murs, ...(lg.ouvertures || []), ...(lg.pieces || [])]) {
      if (dejaEcrits.has(e.id)) continue; // Atelya a déjà expliqué son doute sur cet élément
      const c = e.confiance ?? 1;
      if (c < SEUIL_CONFIANCE) ajouter(e.id, `Atelya hésite (sûr à ${Math.round(c * 100)} %)`);
    }
    for (const m of lg.murs) {
      if (longueur(m.debut, m.fin) < MUR_COURT) ajouter(m.id, "mur très court : vrai mur ou tache ?");
    }
    for (const o of lg.ouvertures || []) {
      if (!murs.has(o.mur)) ajouter(o.id, `posée sur un mur inconnu (${o.mur})`);
      if (o.type === "porte" && o.largeur < PORTE_ETROITE) ajouter(o.id, `porte très étroite (${String(arrondi(o.largeur)).replace(".", ",")} m)`);
      if (o.largeur > OUVERTURE_LARGE) ajouter(o.id, `ouverture très large (${String(arrondi(o.largeur)).replace(".", ",")} m)`);
    }
    for (const p of lg.pieces || []) {
      if (p.surface != null && Math.abs(p.surface - surfacePolygone(p.contour)) > 0.05 * p.surface) {
        ajouter(p.id, "la surface écrite ne correspond pas au contour lu");
      }
    }
    return doutes;
  }

  /** Les propositions en un clic quand Atelya n'en a pas écrit : garder, ou supprimer ce qui est en trop. */
  function propositionsAuto(lg, element) {
    if (element == null) return [{ libelle: "Rien à corriger ici", action: { type: "resoudre" } }];
    const garder = { libelle: "C'est juste", action: { type: "confirmer", id: element } };
    if (lg.murs.some((m) => m.id === element)) {
      return [garder, { libelle: "Supprimer ce mur", action: { type: "supprimer", id: element } }];
    }
    if ((lg.ouvertures || []).some((o) => o.id === element)) {
      return [garder, { libelle: "Supprimer", action: { type: "supprimer", id: element } }];
    }
    return [garder];
  }

  // ---------- Corrections ----------
  //
  // Chaque correction prend le fichier de vérification et en renvoie une COPIE corrigée :
  // l'original n'est jamais modifié, ce qui rend le bouton « Annuler » très simple
  // (on garde les copies successives).
  //
  // Un élément touché par la personne est noté « vérifié » : il sort de la liste des doutes,
  // sa confiance passe à 1 et sa source devient « atelya+verification ».

  const NOMS_PIECES = ["Séjour", "Cuisine", "Chambre", "Salle d'eau", "Salle de bains", "WC", "Entrée",
    "Dégagement", "Placard", "Buanderie", "Bureau", "Escalier"];
  const LARGEURS = { porte: 0.83, fenetre: 1.2, porte_fenetre: 1.4 };
  const HAUTEURS = { porte: [2.04, 0], fenetre: [1.25, 0.95], porte_fenetre: [2.15, 0] };
  const PRES = 0.02; // m : deux points plus proches que ça sont « le même point »

  const copie = (v) => JSON.parse(JSON.stringify(v));

  function marquer(v, e) {
    if (!e) return;
    e.confiance = 1;
    if (e.source && !e.source.includes("verification")) e.source = `${e.source}+verification`;
    v.verifies = [...new Set([...(v.verifies || []), e.id])];
  }

  function trouver(lg, id) {
    for (const [genre, liste] of [["mur", lg.murs], ["ouverture", lg.ouvertures || []], ["piece", lg.pieces || []], ["meuble", lg.meubles || []]]) {
      const e = liste.find((x) => x.id === id);
      if (e) return { genre, e };
    }
    return null;
  }

  function nouvelId(lg, prefixe) {
    const ids = new Set([...lg.murs, ...(lg.ouvertures || []), ...(lg.pieces || []), ...(lg.meubles || [])].map((e) => e.id));
    let k = 1;
    while (ids.has(`${prefixe}${k}`)) k++;
    return `${prefixe}${k}`;
  }

  const ar = (p) => [arrondi(p[0], 3), arrondi(p[1], 3)];

  /** Distance d'un point à un segment, et la position (en m depuis a) de son pied sur le segment. */
  function projection(p, a, b) {
    const l = longueur(a, b);
    if (l === 0) return { dist: longueur(p, a), t: 0 };
    const d = [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
    const t = (p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1];
    const tt = Math.max(0, Math.min(l, t));
    return { dist: longueur(p, [a[0] + d[0] * tt, a[1] + d[1] * tt]), t, tt };
  }

  /**
   * Déplace un mur perpendiculairement à lui-même (un mur ne glisse pas dans sa longueur).
   * Suivent avec lui : les bouts des murs qui s'y accrochent et les coins des pièces qui le bordent.
   */
  function deplacerMur(v0, id, delta) {
    const v = copie(v0);
    const lg = v.logement;
    const mur = lg.murs.find((m) => m.id === id);
    if (!mur) throw new Error(`mur inconnu : ${id}`);
    const { l, n } = axes(mur);
    const k = delta[0] * n[0] + delta[1] * n[1];
    const dep = [n[0] * k, n[1] * k];
    if (Math.abs(k) < 1e-9) return v0;
    const bouge = (p) => ar([p[0] + dep[0], p[1] + dep[1]]);
    const ancien = { debut: mur.debut.slice(), fin: mur.fin.slice() };
    const touche = (p, marge) => {
      const pr = projection(p, ancien.debut, ancien.fin);
      return pr.dist <= marge && pr.t >= -marge && pr.t <= l + marge;
    };
    const dm = axes(mur).d;
    for (const m of lg.murs) {
      if (m === mur) continue;
      const { d } = axes(m);
      if (Math.abs(d[0] * dm[0] + d[1] * dm[1]) > 0.9) continue; // mur parallèle : il ne suit pas
      const marge = mur.epaisseur / 2 + m.epaisseur / 2 + PRES;
      if (touche(m.debut, marge)) {
        // Le début recule ou avance : les portes de ce mur gardent leur place réelle.
        const s = dep[0] * d[0] + dep[1] * d[1];
        for (const o of lg.ouvertures || []) if (o.mur === m.id) o.position = arrondi(Math.max(0, o.position - s), 3);
        m.debut = bouge(m.debut);
      }
      if (touche(m.fin, marge)) m.fin = bouge(m.fin);
    }
    for (const p of lg.pieces || []) {
      let change = false;
      p.contour = p.contour.map((q) => (touche(q, mur.epaisseur / 2 + PRES) ? ((change = true), bouge(q)) : q));
      if (change) delete p.surface; // la surface écrite ne correspond plus
    }
    mur.debut = bouge(mur.debut);
    mur.fin = bouge(mur.fin);
    marquer(v, mur);
    return v;
  }

  /** Donne à un mur sa vraie longueur (cote lue sur le plan) : son début reste en place, sa fin bouge. */
  function longueurMur(v0, id, nouvelle) {
    if (!(nouvelle > 0)) throw new Error("la longueur doit être positive");
    const v = copie(v0);
    const mur = v.logement.murs.find((m) => m.id === id);
    if (!mur) throw new Error(`mur inconnu : ${id}`);
    const { d } = axes(mur);
    mur.fin = ar([mur.debut[0] + d[0] * nouvelle, mur.debut[1] + d[1] * nouvelle]);
    marquer(v, mur);
    return v;
  }

  /**
   * Corrige l'échelle de tout le plan : toutes les longueurs sont multipliées par `k`
   * (ex. un mur lu à 3,90 m qui mesure 4,00 m sur la cote → k = 4,00 / 3,90).
   * Le calage suit, pour que la lecture reste posée au même endroit sur l'image.
   */
  function mettreAEchelle(v0, k) {
    if (!(k > 0)) throw new Error("le facteur d'échelle doit être positif");
    const v = copie(v0);
    const lg = v.logement;
    const fois = (p) => ar([p[0] * k, p[1] * k]);
    for (const m of lg.murs) { m.debut = fois(m.debut); m.fin = fois(m.fin); m.epaisseur = arrondi(m.epaisseur * k, 3); }
    for (const o of lg.ouvertures || []) { o.position = arrondi(o.position * k, 3); o.largeur = arrondi(o.largeur * k, 3); }
    for (const p of lg.pieces || []) { p.contour = p.contour.map(fois); if (p.surface != null) p.surface = arrondi(p.surface * k * k, 2); }
    const m = matriceDuCalage(v.calage);
    v.calage = { matrice: m.map((ligne) => [ligne[0] / k, ligne[1] / k, ligne[2]]) };
    v.echelle = { ...(v.echelle || {}), etat: "corrigee", facteur: arrondi(k * ((v0.echelle && v0.echelle.facteur) || 1), 5) };
    return v;
  }

  function ajouterMur(v0, debut, fin, epaisseur) {
    if (longueur(debut, fin) < 0.05) throw new Error("mur trop court");
    const v = copie(v0);
    const lg = v.logement;
    const mur = { id: nouvelId(lg, "M_v"), debut: ar(debut), fin: ar(fin), epaisseur, statut: "estime", source: "verification", confiance: 1 };
    lg.murs.push(mur);
    v.verifies = [...(v.verifies || []), mur.id];
    return v;
  }

  /**
   * « Retracer un mur » (9/12/2026, NT : un mur en biais lu en morceaux « fait des trous » quand on le corrige pièce par pièce) :
   * les angles cliqués sur le dessin du plan deviennent une suite de murs. Les murs qui LONGENT ce tracé (cinq points de chacun à
   * moins de `marge` du tracé, ou de son épaisseur) sont retirés ; leurs portes et fenêtres sont reposées, au même endroit, sur
   * le nouveau morceau le plus proche. Les nouveaux murs prennent l'épaisseur des murs remplacés (sinon `epaisseur`).
   * Les pièces sont recalculées ensuite par apresMurs (comme après tout changement de murs).
   */
  function retracerMurs(v0, points, epaisseur = 0.1, marge = 0.3) {
    const pts = (points || []).map(ar).filter((p, i, l) => i === 0 || longueur(p, l[i - 1]) >= 0.05);
    if (pts.length < 2) throw new Error("il faut au moins deux angles");
    const v = copie(v0);
    const lg = v.logement;
    const segments = pts.slice(1).map((b, i) => [pts[i], b]);
    const auTrace = (p) => Math.min(...segments.map(([a, b]) => projection(p, a, b).dist));
    const longe = (m) => [0, 0.25, 0.5, 0.75, 1].every((s) => auTrace([m.debut[0] + (m.fin[0] - m.debut[0]) * s,
      m.debut[1] + (m.fin[1] - m.debut[1]) * s]) <= Math.max(marge, m.epaisseur));
    const remplaces = lg.murs.filter(longe);
    const eps = remplaces.map((m) => m.epaisseur).sort((a, b) => a - b);
    const ep = eps.length ? eps[Math.floor(eps.length / 2)] : epaisseur;
    const partis = new Set(remplaces.map((m) => m.id));
    const ouvertures = (lg.ouvertures || []).filter((o) => partis.has(o.mur)).map((o) => {
      const m = remplaces.find((x) => x.id === o.mur);
      const l = longueur(m.debut, m.fin), s = (o.position + o.largeur / 2) / l;
      return { o, centre: [m.debut[0] + (m.fin[0] - m.debut[0]) * s, m.debut[1] + (m.fin[1] - m.debut[1]) * s] };
    });
    lg.murs = lg.murs.filter((m) => !partis.has(m.id));
    const nouveaux = segments.map(([a, b]) => {
      const mur = { id: nouvelId(lg, "M_v"), debut: ar(a), fin: ar(b), epaisseur: ep, statut: "estime", source: "verification", confiance: 1 };
      lg.murs.push(mur);
      return mur;
    });
    v.verifies = [...(v.verifies || []).filter((id) => !partis.has(id)), ...nouveaux.map((m) => m.id)];
    for (const { o, centre } of ouvertures) {
      let mieux = null;
      for (const m of nouveaux) {
        const pr = projection(centre, m.debut, m.fin);
        if (!mieux || pr.dist < mieux.pr.dist) mieux = { m, pr };
      }
      const l = longueur(mieux.m.debut, mieux.m.fin);
      o.largeur = arrondi(Math.min(o.largeur, l - 1e-3), 3);
      o.mur = mieux.m.id;
      o.position = arrondi(Math.max(0, Math.min(l - o.largeur, mieux.pr.tt - o.largeur / 2)), 3);
    }
    return v;
  }

  /** Ajoute une porte (ou fenêtre…) centrée sur le point du mur où l'on a cliqué. */
  function ajouterOuverture(v0, murId, type, centre, largeur = LARGEURS[type]) {
    const v = copie(v0);
    const lg = v.logement;
    const mur = lg.murs.find((m) => m.id === murId);
    if (!mur) throw new Error(`mur inconnu : ${murId}`);
    const l = longueur(mur.debut, mur.fin);
    const larg = Math.min(largeur, l);
    const position = Math.max(0, Math.min(l - larg, centre - larg / 2));
    const [hauteur, allege] = HAUTEURS[type];
    const o = { id: nouvelId(lg, "O_v"), type, mur: murId, position: arrondi(position, 3), largeur: arrondi(larg - 1e-6, 3),
      hauteur, allege, statut: "estime", source: "verification", confiance: 1 };
    lg.ouvertures = [...(lg.ouvertures || []), o];
    v.verifies = [...(v.verifies || []), o.id];
    return v;
  }

  /** Change des champs d'une ouverture (type, largeur, position) ; la hauteur suit le type. */
  function modifierOuverture(v0, id, champs) {
    const v = copie(v0);
    const o = (v.logement.ouvertures || []).find((x) => x.id === id);
    if (!o) throw new Error(`ouverture inconnue : ${id}`);
    if (champs.type && champs.type !== o.type) {
      o.type = champs.type;
      [o.hauteur, o.allege] = HAUTEURS[o.type];
    }
    if (champs.largeur != null) o.largeur = arrondi(champs.largeur, 3);
    if (champs.position != null) o.position = arrondi(champs.position, 3);
    marquer(v, o);
    return v;
  }

  // ---------- Portes et fenêtres malléables à la souris (10/11/2026, demande NT : « rendre quelque chose de malléable ») ----------

  const LARGEUR_MIN = 0.4; // m : une ouverture plus étroite n'est plus une porte
  const AIMANT_OUVERTURE = 0.08; // m : un bord à moins de 8 cm d'un angle ou d'une autre ouverture s'y colle

  /**
   * Les morceaux LIBRES d'un mur, en mètres depuis son début : tout le mur sauf ses angles (la demi-épaisseur des murs qui
   * s'y accrochent), l'endroit où un autre mur vient s'appuyer sur lui, et les autres ouvertures (sauf `sauf`).
   */
  function morceauxLibres(lg, mur, sauf) {
    const { l } = axes(mur);
    const pris = [];
    for (const m of lg.murs) {
      if (m.id === mur.id) continue;
      for (const b of [m.debut, m.fin]) {
        const pr = projection(b, mur.debut, mur.fin);
        if (pr.dist <= mur.epaisseur / 2 + m.epaisseur / 2 + 0.02 && pr.t >= -m.epaisseur && pr.t <= l + m.epaisseur) {
          pris.push([pr.t - m.epaisseur / 2, pr.t + m.epaisseur / 2]);
        }
      }
    }
    for (const o of lg.ouvertures || []) {
      if (o.mur === mur.id && o.id !== sauf) pris.push([o.position, o.position + o.largeur]);
    }
    pris.sort((a, b) => a[0] - b[0]);
    const libres = [];
    let curseur = 0;
    for (const [a, b] of pris) {
      if (a > curseur + 1e-6) libres.push([curseur, Math.min(a, l)]);
      curseur = Math.max(curseur, b);
    }
    if (curseur < l - 1e-6) libres.push([curseur, l]);
    return libres.filter(([a, b]) => b - a > 1e-6);
  }

  /** Pose l'ouverture `o` (largeur fixée) au plus près de `debutVoulu` dans un morceau libre de `mur`, bords aimantés. */
  function poserDansLibre(lg, mur, o, debutVoulu) {
    const libres = morceauxLibres(lg, mur, o.id).filter(([a, b]) => b - a >= o.largeur - 1e-6);
    if (!libres.length) throw new Error("pas assez de place libre sur ce mur pour cette ouverture");
    const centre = debutVoulu + o.largeur / 2;
    const distance = ([a, b]) => (centre < a ? a - centre : centre > b ? centre - b : 0);
    const [a, b] = libres.reduce((x, y) => (distance(y) < distance(x) ? y : x));
    let debut = Math.max(a, Math.min(b - o.largeur, debutVoulu));
    if (debut - a < AIMANT_OUVERTURE) debut = a;
    else if (b - (debut + o.largeur) < AIMANT_OUVERTURE) debut = b - o.largeur;
    o.position = arrondi(debut, 3);
  }

  /**
   * Fait glisser une ouverture jusqu'au point `p` (en m) : le long de son mur, ou sur un autre mur si le point en est
   * nettement plus près (à moins de `tolerance` de ce mur et plus loin du sien). Elle ne déborde jamais dans un angle ni sur
   * une autre ouverture ; ses bords s'aimantent aux angles et aux ouvertures voisines.
   */
  function deplacerOuverture(v0, id, p, tolerance = 0.3) {
    const v = copie(v0);
    const lg = v.logement;
    const o = (lg.ouvertures || []).find((x) => x.id === id);
    if (!o) throw new Error(`ouverture inconnue : ${id}`);
    let mur = lg.murs.find((m) => m.id === o.mur);
    const surLeSien = projection(p, mur.debut, mur.fin).dist - mur.epaisseur / 2;
    const proche = murLePlusProche(lg, p, tolerance);
    if (proche && proche.id !== o.mur && surLeSien > tolerance) {
      mur = lg.murs.find((m) => m.id === proche.id);
      o.mur = mur.id;
      o.largeur = arrondi(Math.min(o.largeur, Math.max(...morceauxLibres(lg, mur, o.id).map(([a, b]) => b - a), 0)), 3);
      if (o.largeur < LARGEUR_MIN) throw new Error("pas assez de place libre sur ce mur pour cette ouverture");
    }
    poserDansLibre(lg, mur, o, projection(p, mur.debut, mur.fin).t - o.largeur / 2);
    marquer(v, o);
    return v;
  }

  /**
   * Tire un bord d'une ouverture (bord 0 = côté début du mur, 1 = côté fin) jusqu'au point `p` : l'autre bord ne bouge pas,
   * la largeur reste ≥ LARGEUR_MIN et l'ouverture dans son morceau libre ; le bord tiré s'aimante à l'angle ou à la voisine.
   */
  function etirerOuverture(v0, id, bord, p) {
    const v = copie(v0);
    const lg = v.logement;
    const o = (lg.ouvertures || []).find((x) => x.id === id);
    if (!o) throw new Error(`ouverture inconnue : ${id}`);
    const mur = lg.murs.find((m) => m.id === o.mur);
    const libre = morceauxLibres(lg, mur, o.id).find(([a, b]) => a <= o.position + 1e-6 && o.position + o.largeur <= b + 1e-6)
      || [o.position, o.position + o.largeur];
    const t = projection(p, mur.debut, mur.fin).t;
    let debut = o.position, fin = o.position + o.largeur;
    if (bord === 0) {
      debut = Math.max(libre[0], Math.min(fin - LARGEUR_MIN, t));
      if (debut - libre[0] < AIMANT_OUVERTURE) debut = libre[0];
    } else {
      fin = Math.min(libre[1], Math.max(debut + LARGEUR_MIN, t));
      if (libre[1] - fin < AIMANT_OUVERTURE) fin = libre[1];
    }
    o.position = arrondi(debut, 3);
    o.largeur = arrondi(fin - debut, 3);
    marquer(v, o);
    return v;
  }

  // ---------- Murs alignés qui se chevauchent (10/11/2026) ----------

  /**
   * Deux murs presque PARALLÈLES (moins d'1°), presque sur la même ligne (moins d'une demi-épaisseur) et qui se RECOUVRENT
   * (plus d'1 cm) ne sont qu'un : une lecture qui dessine deux fois le même mur, ou un mur rallongé par-dessus un autre. Il
   * en reste un seul (le premier), couvrant les deux, de l'épaisseur la plus grande ; les ouvertures de l'autre passent dessus
   * à leur vraie place. Deux murs alignés qui se touchent seulement bout à bout ne sont pas touchés.
   */
  function fusionnerMursAlignes(v0) {
    let v = v0;
    for (let tour = 0; tour < 200; tour++) {
      const lg = v.logement;
      let paire = null;
      for (let i = 0; i < lg.murs.length && !paire; i++) {
        const a = lg.murs[i], A = axes(a);
        for (let j = i + 1; j < lg.murs.length; j++) {
          const b = lg.murs[j], B = axes(b);
          if (Math.abs(A.d[0] * B.d[1] - A.d[1] * B.d[0]) > Math.sin(Math.PI / 180)) continue;
          const pb0 = projection(b.debut, a.debut, a.fin), pb1 = projection(b.fin, a.debut, a.fin);
          const ecart = (q) => Math.abs((q[0] - a.debut[0]) * A.n[0] + (q[1] - a.debut[1]) * A.n[1]);
          if (Math.max(ecart(b.debut), ecart(b.fin)) > Math.max(a.epaisseur, b.epaisseur) / 2) continue;
          const tMin = Math.min(pb0.t, pb1.t), tMax = Math.max(pb0.t, pb1.t);
          if (Math.min(A.l, tMax) - Math.max(0, tMin) <= 0.01) continue;
          paire = { a, b, tMin, tMax, A };
          break;
        }
      }
      if (!paire) return v;
      v = v === v0 ? copie(v0) : v;
      const lg2 = v.logement;
      const a = lg2.murs.find((m) => m.id === paire.a.id), b = lg2.murs.find((m) => m.id === paire.b.id);
      const { A } = paire;
      const de = Math.min(0, paire.tMin), a_ = Math.max(A.l, paire.tMax);
      const point = (t) => [a.debut[0] + A.d[0] * t, a.debut[1] + A.d[1] * t];
      // les ouvertures : positions réelles (bords en mètres) avant de toucher aux murs
      const bordsAvant = new Map((lg2.ouvertures || []).filter((o) => o.mur === a.id || o.mur === b.id)
        .map((o) => [o.id, bordsOuverture(lg2, o)]));
      const nouveauDebut = point(de), nouvelleFin = point(a_);
      a.debut = ar(nouveauDebut);
      a.fin = ar(nouvelleFin);
      a.epaisseur = Math.max(a.epaisseur, b.epaisseur);
      lg2.murs = lg2.murs.filter((m) => m.id !== b.id);
      for (const o of lg2.ouvertures || []) {
        if (!bordsAvant.has(o.id)) continue;
        const [p0, p1] = bordsAvant.get(o.id);
        const t0 = projection(p0, a.debut, a.fin).t, t1 = projection(p1, a.debut, a.fin).t;
        o.mur = a.id;
        o.position = arrondi(Math.max(0, Math.min(t0, t1)), 3);
      }
      marquer(v, a);
      v.verifies = (v.verifies || []).filter((id) => id !== b.id);
    }
    return v;
  }

  // ---------- Pièces malléables et limites invisibles (10/11/2026, NT : « redimensionner la pièce à la souris ») ----------

  /** Les deux faces de chaque mur (segments en m), rallongées d'une demi-épaisseur pour rejoindre les angles. */
  function facesDesMurs(lg) {
    const faces = [];
    for (const m of lg.murs) {
      const { l, d, n } = axes(m);
      const h = m.epaisseur / 2;
      for (const s of [-1, 1]) {
        const p = (t) => [m.debut[0] + d[0] * t + n[0] * s * h, m.debut[1] + d[1] * t + n[1] * s * h];
        faces.push({ a: p(-h), b: p(l + h), d });
      }
    }
    return faces;
  }

  function intersectionDroites(p, d1, q, d2) {
    const det = d1[0] * d2[1] - d1[1] * d2[0];
    if (Math.abs(det) < 1e-9) return null;
    const t = ((q[0] - p[0]) * d2[1] - (q[1] - p[1]) * d2[0]) / det;
    return [p[0] + d1[0] * t, p[1] + d1[1] * t];
  }

  /**
   * Aimante un coin de pièce : sur un coin d'une autre pièce s'il est tout près, sinon sur la face intérieure d'un mur, et
   * dans l'angle de deux faces s'il est près des deux.
   */
  function aimanterCoin(lg, p, rayon, saufPiece) {
    let best = null;
    for (const piece of lg.pieces || []) {
      if (piece.id === saufPiece) continue;
      for (const q of piece.contour) {
        const dd = longueur(p, q);
        if (dd < rayon && (!best || dd < best.d)) best = { d: dd, q };
      }
    }
    if (best && best.d < rayon / 2) return ar(best.q);
    const faces = facesDesMurs(lg).map((f) => ({ ...f, pr: projection(p, f.a, f.b) })).filter((f) => f.pr.dist < rayon)
      .sort((x, y) => x.pr.dist - y.pr.dist);
    if (!faces.length) return best ? ar(best.q) : ar(p);
    const f1 = faces[0];
    const sur = [f1.a[0] + f1.d[0] * f1.pr.tt, f1.a[1] + f1.d[1] * f1.pr.tt];
    for (const f2 of faces.slice(1)) {
      if (Math.abs(f1.d[0] * f2.d[1] - f1.d[1] * f2.d[0]) < Math.sin((10 * Math.PI) / 180)) continue;
      const coin = intersectionDroites(f1.a, f1.d, f2.a, f2.d);
      if (coin && longueur(coin, p) < rayon * 1.5) return ar(coin);
    }
    return ar(sur);
  }

  function pieceManuelle(v, id) {
    v.contours_manuels = [...new Set([...(v.contours_manuels || []), id])];
  }

  /** Tire le coin n° k d'une pièce jusqu'au point p (aimanté). Le contour devient « fait à la main » : gardé au recalcul. */
  function deplacerCoinPiece(v0, id, k, p, rayon = 0.15) {
    const v = copie(v0);
    const piece = (v.logement.pieces || []).find((x) => x.id === id);
    if (!piece) throw new Error(`pièce inconnue : ${id}`);
    piece.contour[k] = aimanterCoin(v.logement, p, rayon, id);
    if (surfacePolygone(piece.contour) < 0.2) throw new Error("la pièce deviendrait trop petite");
    pieceManuelle(v, id);
    marquer(v, piece);
    return v;
  }

  /**
   * Pousse le côté n° k d'une pièce (du coin k au coin k+1) parallèlement à lui-même jusqu'au point p ; il se colle sur la face
   * d'un mur parallèle à moins de `rayon`.
   */
  function deplacerCotePiece(v0, id, k, p, rayon = 0.15) {
    const v = copie(v0);
    const piece = (v.logement.pieces || []).find((x) => x.id === id);
    if (!piece) throw new Error(`pièce inconnue : ${id}`);
    const c = piece.contour, a = c[k], b = c[(k + 1) % c.length];
    const l = longueur(a, b);
    if (l < 1e-6) return v0;
    const d = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], n = [-d[1], d[0]];
    let s = (p[0] - a[0]) * n[0] + (p[1] - a[1]) * n[1];
    let meilleur = rayon;
    for (const f of facesDesMurs(v.logement)) {
      if (Math.abs(d[0] * f.d[1] - d[1] * f.d[0]) > Math.sin((2 * Math.PI) / 180)) continue;
      const sf = (f.a[0] - a[0]) * n[0] + (f.a[1] - a[1]) * n[1];
      if (Math.abs(sf - s) < meilleur) { meilleur = Math.abs(sf - s); s = sf; }
    }
    c[k] = ar([a[0] + n[0] * s, a[1] + n[1] * s]);
    c[(k + 1) % c.length] = ar([b[0] + n[0] * s, b[1] + n[1] * s]);
    if (surfacePolygone(c) < 0.2) throw new Error("la pièce deviendrait trop petite");
    pieceManuelle(v, id);
    marquer(v, piece);
    return v;
  }

  function distanceAuContour(p, contour) {
    let d = Infinity;
    for (let i = 0; i < contour.length; i++) d = Math.min(d, projection(p, contour[i], contour[(i + 1) % contour.length]).dist);
    return d;
  }

  /** Ce qui cloche dans le contour d'une pièce : un mur qui la traverse, une autre pièce qu'elle chevauche. */
  function alertesPiece(lg, id) {
    const piece = (lg.pieces || []).find((x) => x.id === id);
    if (!piece) return [];
    const alertes = [];
    for (const m of lg.murs) {
      const { l, d } = axes(m);
      for (let t = m.epaisseur; t <= l - m.epaisseur; t += 0.1) {
        const q = [m.debut[0] + d[0] * t, m.debut[1] + d[1] * t];
        if (dansPolygone(q, piece.contour) && distanceAuContour(q, piece.contour) > m.epaisseur / 2 + 0.03) {
          alertes.push("elle passe à travers un mur");
          break;
        }
      }
      if (alertes.length) break;
    }
    const xs = piece.contour.map((q) => q[0]), ys = piece.contour.map((q) => q[1]);
    for (const autre of lg.pieces || []) {
      if (autre.id === id) continue;
      let n = 0;
      for (let x = Math.min(...xs) + 0.05; x < Math.max(...xs); x += 0.1) {
        for (let y = Math.min(...ys) + 0.05; y < Math.max(...ys); y += 0.1) {
          if (dansPolygone([x, y], piece.contour) && dansPolygone([x, y], autre.contour)) n++;
        }
      }
      if (n * 0.01 >= 0.1) alertes.push(`elle chevauche « ${autre.nom} » sur ${arrondi(n * 0.01, 1)} m²`);
    }
    return alertes;
  }

  /**
   * Une LIMITE INVISIBLE entre deux pièces d'un même espace ouvert (séjour et coin nuit sans cloison) : elle compte comme une
   * cloison pour le calcul des pièces, mais n'est pas un mur (rien n'est construit en 3D). Bouts aimantés aux murs.
   */
  function ajouterLimite(v0, a, b, rayon = 0.15) {
    const v = copie(v0);
    const p = aimanterCoin(v.logement, a, rayon), q = aimanterCoin(v.logement, b, rayon);
    if (longueur(p, q) < 0.3) throw new Error("limite trop courte");
    v.limites = [...(v.limites || []), { debut: p, fin: q }];
    return apresMurs(v).v;
  }

  function supprimerLimite(v0, k) {
    const v = copie(v0);
    v.limites = (v.limites || []).filter((_, i) => i !== k);
    return apresMurs(v).v;
  }

  // ---------- Meubles à l'écran (10/11/2026) : voir, déplacer, tourner, taille, type, ajouter, supprimer ----------

  // Les catégories de moteur/meubles.py (CATEGORIES), dans le même ordre (test : tests/test_ecran_verification.py).
  const MEUBLES = {
    canape: "Canapé", fauteuil: "Fauteuil", chaise: "Chaise", tabouret_haut: "Tabouret haut", table_basse: "Table basse",
    table_d_appoint: "Table d'appoint", table: "Table de repas", bureau: "Bureau", chaise_de_bureau: "Chaise de bureau",
    lit: "Lit", lit_superpose: "Lit superposé ou mezzanine", table_de_chevet: "Table de chevet", commode: "Commode",
    rangement: "Meuble de rangement", etagere_cubes: "Étagère à cases", bibliotheque: "Bibliothèque", meuble_tv: "Meuble télé",
    banc: "Banc", tapis: "Tapis", lampadaire: "Lampadaire", lampe: "Lampe à poser", suspension: "Suspension",
    tableau: "Tableau", miroir: "Miroir", horloge: "Horloge murale", plante: "Plante", coussin: "Coussin", vase: "Vase",
    meuble_cuisine_bas: "Meubles bas de cuisine", meuble_cuisine_haut: "Meubles hauts de cuisine",
    colonne_cuisine: "Colonne de cuisine (four, frigo)", ilot: "Îlot de cuisine", caisson: "Caisson, cloison meuble", muret: "Muret, demi-cloison (tablette dessus)",
    placard: "Placard, dressing", television: "Télévision",
    cheminee: "Cheminée", radiateur: "Radiateur, sèche-serviettes", refrigerateur: "Réfrigérateur",
    four: "Four ou micro-ondes encastré", plaque: "Plaque de cuisson", hotte: "Hotte", evier: "Évier",
    electromenager: "Lave-linge, lave-vaisselle", lavabo: "Lavabo, vasque", baignoire: "Baignoire", douche: "Douche", wc: "WC",
    applique: "Applique murale", plafonnier: "Plafonnier, spots", rosace: "Rosace de plâtre au plafond",
    etagere_murale: "Étagères murales, niche",
    porte_de_placard: "Porte de placard à fleur de mur",
  };
  // Taille d'un meuble courant (largeur, profondeur, hauteur en m) et hauteur du bas pour ceux qui sont au mur ou au plafond.
  const TAILLES_MEUBLES = {
    canape: [2.1, 0.9, 0.85], fauteuil: [0.75, 0.8, 0.85], chaise: [0.45, 0.5, 0.85], table: [1.4, 0.8, 0.75],
    table_basse: [1.0, 0.6, 0.4], bureau: [1.2, 0.6, 0.75], lit: [1.6, 2.05, 1.0], table_de_chevet: [0.45, 0.4, 0.55],
    commode: [1.0, 0.5, 0.85], rangement: [1.2, 0.45, 0.9], bibliotheque: [0.9, 0.35, 1.9], meuble_tv: [1.6, 0.4, 0.5],
    tapis: [2.0, 1.4, 0.02], meuble_cuisine_bas: [2.4, 0.6, 0.9], meuble_cuisine_haut: [2.4, 0.35, 0.7],
    colonne_cuisine: [0.6, 0.6, 2.1], ilot: [1.8, 0.9, 0.9], placard: [1.8, 0.6, 2.4], television: [1.2, 0.08, 0.7],
    tableau: [0.8, 0.04, 0.6], miroir: [0.6, 0.04, 0.9],
    cheminee: [1.3, 0.35, 1.15], radiateur: [0.9, 0.1, 0.6], refrigerateur: [0.6, 0.65, 1.8], four: [0.6, 0.03, 0.6],
    plaque: [0.6, 0.52, 0.01], hotte: [0.7, 0.45, 0.5], evier: [0.8, 0.5, 0.02], electromenager: [0.6, 0.6, 0.85],
    lavabo: [0.7, 0.48, 0.88], baignoire: [1.7, 0.75, 0.58], douche: [0.9, 0.9, 2.0], wc: [0.38, 0.66, 0.8],
    applique: [0.2, 0.12, 0.25], plafonnier: [0.4, 0.4, 0.1], rosace: [0.5, 0.5, 0.035], etagere_murale: [0.9, 0.25, 1.2],
    porte_de_placard: [0.7, 0.04, 2.04],
  };
  const ALTITUDES_MEUBLES = { tableau: 1.3, miroir: 1.1, horloge: 1.6, meuble_cuisine_haut: 1.45, television: 0.6,
    radiateur: 0.12, four: 0.85, plaque: 0.9, hotte: 1.6, evier: 0.9, applique: 1.7, plafonnier: 2.4, rosace: 2.465, etagere_murale: 1.0 };

  /** L'emprise au sol d'un meuble : rectangle tourné ; « face » = la direction de son avant (0° = +x, 90° = +y). */
  function empreinteMeuble(m) {
    const a = (m.face * Math.PI) / 180;
    const av = [Math.cos(a), Math.sin(a)], cote = [-Math.sin(a), Math.cos(a)];
    const [l, p] = m.dimensions;
    return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sl, sp]) => [
      m.position[0] + (sl * l) / 2 * cote[0] + (sp * p) / 2 * av[0],
      m.position[1] + (sl * l) / 2 * cote[1] + (sp * p) / 2 * av[1],
    ]);
  }

  /** Le meuble sous le point (le plus petit d'abord : une chaise posée sur un tapis se choisit). */
  function meubleSous(lg, p) {
    const sous = (lg.meubles || []).filter((m) => dansPolygone(p, empreinteMeuble(m)));
    sous.sort((a, b) => a.dimensions[0] * a.dimensions[1] - b.dimensions[0] * b.dimensions[1]);
    return sous.length ? sous[0] : null;
  }

  function pieceDuPoint(lg, p) {
    return (lg.pieces || []).find((x) => dansPolygone(p, x.contour)) || null;
  }

  /**
   * Fait glisser un meuble de `delta` (m). S'il arrive dos contre un mur (moins de `rayon`), il s'y colle ; il change de pièce
   * s'il passe dans une autre.
   */
  function deplacerMeuble(v0, id, delta, rayon = 0.15) {
    const v = copie(v0);
    const m = (v.logement.meubles || []).find((x) => x.id === id);
    if (!m) throw new Error(`meuble inconnu : ${id}`);
    const pos = [m.position[0] + delta[0], m.position[1] + delta[1]];
    const a = (m.face * Math.PI) / 180, av = [Math.cos(a), Math.sin(a)];
    const dos = [pos[0] - av[0] * m.dimensions[1] / 2, pos[1] - av[1] * m.dimensions[1] / 2];
    let meilleur = rayon, decalage = null;
    for (const f of facesDesMurs(v.logement)) {
      if (Math.abs(av[0] * f.d[0] + av[1] * f.d[1]) > Math.sin((5 * Math.PI) / 180)) continue; // face parallèle au dos
      const pr = projection(dos, f.a, f.b);
      if (pr.dist < meilleur && pr.t >= 0 && pr.t <= longueur(f.a, f.b)) {
        const s = (f.a[0] - dos[0]) * av[0] + (f.a[1] - dos[1]) * av[1];
        meilleur = pr.dist;
        decalage = s;
      }
    }
    if (decalage !== null) { pos[0] += av[0] * decalage; pos[1] += av[1] * decalage; }
    m.position = ar(pos);
    const piece = pieceDuPoint(v.logement, m.position);
    if (piece) m.piece = piece.id;
    marquer(v, m);
    m.statut = "mesure";
    return v;
  }

  /** La poignée de rotation : devant le meuble, à 30 cm de son avant. */
  function poigneeRotation(m) {
    const a = (m.face * Math.PI) / 180;
    const d = m.dimensions[1] / 2 + 0.3;
    return [m.position[0] + Math.cos(a) * d, m.position[1] + Math.sin(a) * d];
  }

  /** Tourne un meuble pour que son avant regarde le point p : par crans de 15°, et pile à l'angle droit à moins de 7°. */
  function tournerMeuble(v0, id, p) {
    const v = copie(v0);
    const m = (v.logement.meubles || []).find((x) => x.id === id);
    if (!m) throw new Error(`meuble inconnu : ${id}`);
    let face = (Math.atan2(p[1] - m.position[1], p[0] - m.position[0]) * 180) / Math.PI;
    const droit = Math.round(face / 90) * 90;
    face = Math.abs(face - droit) <= 7 ? droit : Math.round(face / 15) * 15;
    m.face = arrondi(((face + 540) % 360) - 180, 1);
    marquer(v, m);
    m.statut = "mesure";
    return v;
  }

  /** Change la catégorie, les dimensions [largeur, profondeur, hauteur], la face ou l'altitude d'un meuble. */
  function modifierMeuble(v0, id, champs) {
    const v = copie(v0);
    const m = (v.logement.meubles || []).find((x) => x.id === id);
    if (!m) throw new Error(`meuble inconnu : ${id}`);
    if (champs.categorie && champs.categorie !== m.categorie) {
      if (!MEUBLES[champs.categorie]) throw new Error(`catégorie inconnue : ${champs.categorie}`);
      m.categorie = champs.categorie;
      delete m.modele; // un autre meuble : Atelya rechoisira le modèle 3D
      if (champs.categorie !== "lit") delete m.literie;
    }
    if (champs.dimensions) {
      if (champs.dimensions.some((x) => !(x > 0))) throw new Error("les dimensions doivent être des nombres positifs");
      m.dimensions = champs.dimensions.map((x) => arrondi(x, 3));
    }
    if (champs.face != null) m.face = arrondi(champs.face, 1);
    if (champs.altitude != null) m.altitude = arrondi(Math.max(0, champs.altitude), 3);
    if (m.altitude + m.dimensions[2] > v.logement.hauteur_sous_plafond + 1e-6) throw new Error("le meuble dépasserait le plafond");
    marquer(v, m);
    m.statut = "mesure";
    return v;
  }

  /** Ajoute un meuble de taille courante au point p (dans une pièce), l'avant vers le milieu de la pièce. */
  function ajouterMeuble(v0, categorie, p) {
    const v = copie(v0);
    const lg = v.logement;
    const piece = pieceDuPoint(lg, p);
    if (!piece) throw new Error("cliquez à l'intérieur d'une pièce");
    if (!MEUBLES[categorie]) throw new Error(`catégorie inconnue : ${categorie}`);
    const c = centrePolygone(piece.contour);
    const face = longueur(c, p) > 0.05 ? arrondi((Math.atan2(c[1] - p[1], c[0] - p[0]) * 180) / Math.PI, 1) : 0;
    const m = { id: nouvelId(lg, "meuble_v"), categorie, piece: piece.id, position: ar(p), face,
      dimensions: (TAILLES_MEUBLES[categorie] || [0.8, 0.5, 0.8]).slice(), altitude: ALTITUDES_MEUBLES[categorie] || 0,
      statut: "mesure", source: "verification", confiance: 1 };
    lg.meubles = [...(lg.meubles || []), m];
    v.verifies = [...(v.verifies || []), m.id];
    return v;
  }

  // ---------- Murs : redresser, épaisseur à la poignée (10/11/2026) ----------

  const PRESQUE_DROIT_DEG = 5; // un mur à moins de 5° de l'horizontale ou de la verticale peut être redressé

  /** L'écart (degrés) d'un mur à l'horizontale ou à la verticale la plus proche. */
  function ecartDroit(mur) {
    const a = (Math.atan2(mur.fin[1] - mur.debut[1], mur.fin[0] - mur.debut[0]) * 180) / Math.PI;
    const r = ((a % 90) + 90) % 90;
    return Math.min(r, 90 - r);
  }

  /**
   * Rend un mur presque droit exactement horizontal ou vertical, en le tournant autour de son milieu ; les bouts des murs qui
   * s'y accrochaient suivent ; ses portes gardent leur place le long du mur.
   */
  function redresserMur(v0, id) {
    const mur = v0.logement.murs.find((m) => m.id === id);
    if (!mur) throw new Error(`mur inconnu : ${id}`);
    const e = ecartDroit(mur);
    if (e < 1e-6) return v0;
    if (e > PRESQUE_DROIT_DEG) throw new Error(`ce mur penche de ${arrondi(e, 1)}° : c'est sans doute un vrai mur en biais`);
    const v = copie(v0);
    const m = v.logement.murs.find((x) => x.id === id);
    const milieu = [(m.debut[0] + m.fin[0]) / 2, (m.debut[1] + m.fin[1]) / 2];
    const l = longueur(m.debut, m.fin) / 2;
    const horizontal = Math.abs(m.fin[0] - m.debut[0]) >= Math.abs(m.fin[1] - m.debut[1]);
    const s = horizontal ? Math.sign(m.fin[0] - m.debut[0]) || 1 : Math.sign(m.fin[1] - m.debut[1]) || 1;
    const nouveau = {
      debut: horizontal ? [milieu[0] - s * l, milieu[1]] : [milieu[0], milieu[1] - s * l],
      fin: horizontal ? [milieu[0] + s * l, milieu[1]] : [milieu[0], milieu[1] + s * l],
    };
    for (const bout of ["debut", "fin"]) {
      const ancien = m[bout];
      for (const autre of v.logement.murs) {
        if (autre.id === id) continue;
        for (const b2 of ["debut", "fin"]) if (longueur(autre[b2], ancien) < Math.max(0.03, m.epaisseur / 2)) autre[b2] = ar(nouveau[bout]);
      }
      m[bout] = ar(nouveau[bout]);
    }
    marquer(v, m);
    return v;
  }

  /** Redresse tous les murs presque droits (moins de PRESQUE_DROIT_DEG) ; les vrais murs en biais ne bougent pas. */
  function redresserTousLesMurs(v0) {
    let v = v0;
    for (const m of v0.logement.murs) {
      const e = ecartDroit(m);
      if (e > 1e-6 && e <= PRESQUE_DROIT_DEG) v = redresserMur(v, m.id);
    }
    return v;
  }

  /** La poignée d'épaisseur d'un mur : au milieu d'une de ses faces. */
  function poigneeEpaisseur(mur) {
    const { l, d, n } = axes(mur);
    return [mur.debut[0] + d[0] * l / 2 + n[0] * mur.epaisseur / 2, mur.debut[1] + d[1] * l / 2 + n[1] * mur.epaisseur / 2];
  }

  /** Épaisseur réglée en tirant la poignée jusqu'au point p : deux fois la distance de p à l'axe (de 3 à 80 cm, au cm). */
  function epaisseurDepuisPoignee(mur, p) {
    const { n } = axes(mur);
    const s = Math.abs((p[0] - mur.debut[0]) * n[0] + (p[1] - mur.debut[1]) * n[1]);
    return arrondi(Math.min(0.8, Math.max(0.03, 2 * s)), 2);
  }

  /** La pièce reprend le contour calculé depuis les murs (on oublie la retouche à la main). */
  function oublierContourManuel(v0, id) {
    const v = copie(v0);
    v.contours_manuels = (v.contours_manuels || []).filter((x) => x !== id);
    return apresMurs(v).v;
  }

  /** La limite sous le point p (n°), ou -1. */
  function limiteSous(v, p, tolerance) {
    return (v.limites || []).findIndex((lim) => projection(p, lim.debut, lim.fin).dist <= tolerance);
  }

  /**
   * Ce que l'écran fait SEUL après chaque changement de murs (règle NT n° 21 : le bon résultat sans bouton à penser) :
   * murs alignés qui se chevauchent fusionnés, puis pièces recalculées depuis les murs (noms, types, sols, plinthes gardés ;
   * une pièce qui n'est plus fermée est gardée telle quelle et signalée). Rend {v, ouvertes, reunies, nouvelles}.
   * Les pièces recalculées ne sont PAS marquées « vérifiées » : ce n'est pas une personne qui les a regardées.
   */
  function apresMurs(v0) {
    const f = fusionnerMursAlignes(v0);
    const r = piecesRecalculees(f);
    const v = f === v0 ? copie(v0) : f;
    v.logement.pieces = r.pieces;
    return { v, ouvertes: r.ouvertes, reunies: r.reunies, nouvelles: r.nouvelles };
  }

  /** Les pièces recalculées depuis les murs ET les limites invisibles ; une pièce retouchée à la main garde son contour. */
  function piecesRecalculees(v) {
    const r = piecesDepuisMurs(v.logement, v.limites || []);
    const manuels = new Set(v.contours_manuels || []);
    if (manuels.size) {
      const avant = new Map((v.logement.pieces || []).map((p) => [p.id, p]));
      for (const id of manuels) {
        const ancienne = avant.get(id);
        if (!ancienne) continue;
        const i = r.pieces.findIndex((p) => p.id === id);
        if (i >= 0) r.pieces[i] = { ...r.pieces[i], contour: ancienne.contour.map((q) => q.slice()) };
        else r.pieces.push(copie(ancienne));
      }
    }
    return r;
  }

  // ---------- Sens d'ouverture des portes (10/11/2026) ----------

  const LARGEUR_PORTE_ARC = 1.3; // m : au-delà, c'est une façade de placard ou une baie, pas une porte qui pivote

  /** Plus une pièce est « de passage » (entrée, dégagement), moins une porte s'ouvre vers elle. */
  function intimite(nom) {
    const n = sansAccents(nom || "").toLowerCase();
    if (/entree|degagement|deg\b|couloir|palier|hall|circulation/.test(n)) return 0;
    if (/sejour|salon|living|salle a manger/.test(n)) return 1;
    return 2;
  }

  /**
   * Le sens d'une porte : celui réglé ; sinon le défaut le plus courant en France : gonds au début du mur, et la porte s'ouvre
   * VERS LA PIÈCE (pas vers l'entrée ni le dégagement). `regle` dit si une personne l'a choisi.
   */
  function sensPorte(o, lg) {
    let defaut = "gauche";
    const mur = lg && lg.murs.find((m) => m.id === o.mur);
    if (mur && !(o.sens && o.sens.ouvre_vers)) {
      const { d, n } = axes(mur);
      const t = o.position + o.largeur / 2;
      const cote = (signe) => {
        const q = [mur.debut[0] + d[0] * t + n[0] * signe * (mur.epaisseur / 2 + 0.3), mur.debut[1] + d[1] * t + n[1] * signe * (mur.epaisseur / 2 + 0.3)];
        const piece = (lg.pieces || []).find((x) => dansPolygone(q, x.contour));
        return piece ? intimite(piece.nom) : -1;
      };
      if (cote(-1) > cote(1)) defaut = "droite";
    }
    return { charniere: (o.sens && o.sens.charniere) || "debut", ouvre_vers: (o.sens && o.sens.ouvre_vers) || defaut, regle: !!o.sens };
  }

  /** Inverse les gonds (« charniere ») ou le côté d'ouverture (« ouvre_vers ») d'une porte. */
  function inverserSens(v0, id, quoi) {
    const v = copie(v0);
    const o = (v.logement.ouvertures || []).find((x) => x.id === id);
    if (!o) throw new Error(`ouverture inconnue : ${id}`);
    const s = sensPorte(o, v.logement);
    if (quoi === "charniere") s.charniere = s.charniere === "debut" ? "fin" : "debut";
    else s.ouvre_vers = s.ouvre_vers === "gauche" ? "droite" : "gauche";
    o.sens = { charniere: s.charniere, ouvre_vers: s.ouvre_vers };
    marquer(v, o);
    return v;
  }

  /** L'arc d'ouverture d'une porte (en m) : le pivot (gonds), le bout du battant fermé et le bout du battant ouvert. */
  function arcPorte(lg, o) {
    const mur = lg.murs.find((m) => m.id === o.mur);
    if (!mur) return null;
    if (o.largeur > LARGEUR_PORTE_ARC) return null; // façade de placard, baie : pas d'arc
    const { d, n } = axes(mur);
    const s = sensPorte(o, lg);
    const cote = s.ouvre_vers === "gauche" ? 1 : -1;
    const face = (t) => [mur.debut[0] + d[0] * t + n[0] * cote * mur.epaisseur / 2,
      mur.debut[1] + d[1] * t + n[1] * cote * mur.epaisseur / 2];
    const tGonds = s.charniere === "debut" ? o.position : o.position + o.largeur;
    const tBout = s.charniere === "debut" ? o.position + o.largeur : o.position;
    const pivot = face(tGonds);
    return { pivot, ferme: face(tBout), ouvert: [pivot[0] + n[0] * cote * o.largeur, pivot[1] + n[1] * cote * o.largeur], regle: s.regle };
  }

  /** Les deux bords d'une ouverture, en mètres (pour dessiner ses poignées). */
  function bordsOuverture(lg, o) {
    const mur = lg.murs.find((m) => m.id === o.mur);
    if (!mur) return null;
    const { d } = axes(mur);
    const a = [mur.debut[0] + d[0] * o.position, mur.debut[1] + d[1] * o.position];
    return [a, [a[0] + d[0] * o.largeur, a[1] + d[1] * o.largeur]];
  }

  function modifierMur(v0, id, champs) {
    const v = copie(v0);
    const m = v.logement.murs.find((x) => x.id === id);
    if (!m) throw new Error(`mur inconnu : ${id}`);
    if (champs.epaisseur != null) m.epaisseur = arrondi(champs.epaisseur, 3);
    marquer(v, m);
    return v;
  }

  function renommerPiece(v0, id, nom) {
    const v = copie(v0);
    const p = (v.logement.pieces || []).find((x) => x.id === id);
    if (!p) throw new Error(`pièce inconnue : ${id}`);
    if (!nom || !nom.trim()) throw new Error("le nom ne peut pas être vide");
    p.nom = nom.trim();
    // Ce qu'Atelya avait supposé d'après l'ancien nom (sol, plinthes, portes de placard) est oublié : il le supposera de nouveau
    // d'après le nouveau nom (un « Bureau » devenu « Salle d'eau » n'a pas de parquet). Ce que la personne a choisi reste.
    for (const k of ["sol", "plinthes", "placard", "corniche"]) if (p[k] && p[k].statut === "ajoute") delete p[k];
    marquer(v, p);
    return v;
  }

  const CHOIX_PLINTHES = ["bois", "carrelage", "aucune"];
  const CHOIX_CORNICHE = ["moulure", "simple", "aucune"];

  /** La corniche d'une pièce (moulure du plafond), choisie par la personne : « moulure », « simple » ou « aucune ». */
  function reglerCorniche(v0, id, choix) {
    if (!CHOIX_CORNICHE.includes(choix)) throw new Error(`corniche inconnue : ${choix}`);
    const v = copie(v0);
    const p = (v.logement.pieces || []).find((x) => x.id === id);
    if (!p) throw new Error(`pièce inconnue : ${id}`);
    p.corniche = { choix, statut: "mesure", source: "verification", confiance: 1 };
    marquer(v, p);
    return v;
  }

  /** Les plinthes d'une pièce, choisies par la personne (B2) : « bois », « carrelage » ou « aucune ». */
  function reglerPlinthes(v0, id, choix) {
    if (!CHOIX_PLINTHES.includes(choix)) throw new Error(`plinthes inconnues : ${choix}`);
    const v = copie(v0);
    const p = (v.logement.pieces || []).find((x) => x.id === id);
    if (!p) throw new Error(`pièce inconnue : ${id}`);
    p.plinthes = { choix, statut: "mesure", source: "verification", confiance: 1 };
    marquer(v, p);
    return v;
  }

  // B2-3 : les sols qu'Atelya sait poser (même liste, même ordre que moteur/matieres.py ; un test le vérifie).
  const SOLS = {
    parquet_chene_lames: "Parquet chêne, lames droites",
    parquet_batons_rompus: "Parquet bâtons rompus",
    point_de_hongrie: "Parquet point de Hongrie",
    stratifie: "Stratifié",
    chene_clair_moderne: "Chêne clair moderne",
    chene_grise: "Chêne grisé",
    chene_noeuds: "Chêne à nœuds, larges lames",
    chene_clair_photo: "Chêne clair, larges lames",
    chene_naturel_photo: "Chêne naturel",
    vieux_parquet: "Vieux parquet",
    hongrie_naturel: "Point de Hongrie naturel",
    hongrie_grise: "Point de Hongrie grisé",
    batons_rompus_clair: "Bâtons rompus clair",
    batons_rompus_tres_clair: "Bâtons rompus très clair",
    carrelage_interieur: "Carrelage beige",
    carreaux_ciment: "Carreaux de ciment",
    tomettes: "Tomettes",
    damier_pierre: "Damier de pierre",
    pierre_beige: "Dalles de pierre beige",
    parquet_diagonal: "Parquet posé en diagonale",
    parquet_rectangulaire: "Parquet à fines lames",
    lames_parquet_1: "Parquet à lames brunes",
    lames_parquet_2: "Parquet à lames miel",
    parquet_use: "Parquet usé",
    lames_bois: "Plancher à lames courtes",
    stratifie_2: "Stratifié (2)",
    lames_foncees_2: "Lames de bois foncées",
    ciment_motifs_1: "Carreaux décorés bleus (1)",
    ciment_motifs_2: "Carreaux décorés bleus (2)",
    ciment_motifs_3: "Carreaux décorés bleus (3)",
    ciment_motifs_4: "Carreaux décorés bleus (4)",
    ciment_motifs_5: "Carreaux décorés bleus (5)",
    ciment_motifs_6: "Carreaux décorés bleus (6)",
    damier_marbre_noir_blanc: "Damier de marbre noir et blanc",
    damier_marbre_jaune: "Damier de marbre clair et ocre",
    marbre_motif_noir_blanc: "Grands carreaux de marbre noir et blanc",
    marbre_motif_bleu: "Marbre bleu nuit et gris",
    marbre_blanc_veine: "Marbre blanc veiné de gris",
    damier_marbre: "Petit damier noir et blanc",
    mosaique_hexa_blanche: "Mosaïque hexagonale blanche",
    mosaique_hexa_noire: "Mosaïque hexagonale noire",
    tomettes_hexa_orange: "Tomettes hexagonales orange",
    tomettes_hexa_brunes: "Tomettes hexagonales brunes",
    granito_beige: "Granito beige",
    granito_beige_2: "Granito beige (2)",
    granito_blanc: "Granito blanc",
    granito_gris: "Granito gris",
    granito_colore: "Granito à éclats colorés",
    granito_colore_2: "Granito à gros éclats",
    pierre_damier_claire: "Pierre claire",
    marbre_dalles: "Dalles de marbre noir et beige",
    grands_carreaux_gris: "Grandes dalles grises",
    carrelage_blanc_moderne: "Carrelage blanc moderne",
    pastilles_rondes: "Pastilles rondes noires",
    pastilles_rondes_2: "Pastilles rondes grèges",
    mosaique_marbre: "Mosaïque de marbre brune",
    carreaux_longs_blancs: "Carreaux longs blancs",
    carreaux_carres: "Petits carreaux sombres",
    granit: "Dalles de granit",
    vieux_carrelage: "Vieux carrelage",
    carreaux_cubes: "Carreaux de ciment en cubes (losanges)",
    petits_carreaux_clairs: "Petits carreaux clairs, 10 cm",
    lames_chene_miel: "Chêne miel, lames à l'anglaise",
    lames_chene_clair: "Chêne clair, lames à l'anglaise",
    lames_chene_dore: "Chêne doré, lames à l'anglaise",
    lames_miel_fines: "Parquet miel, lames fines",
    lames_miel_moyennes: "Parquet miel, lames moyennes",
    pin_clair_larges: "Pin clair, larges lames",
    lames_chene_anglaise: "Chêne à l'anglaise, lames de 10 cm",
  };

  /** Le sol d'une pièce, choisi par la personne. */
  function reglerSol(v0, id, matiere) {
    if (!(matiere in SOLS)) throw new Error(`sol inconnu : ${matiere}`);
    const v = copie(v0);
    const p = (v.logement.pieces || []).find((x) => x.id === id);
    if (!p) throw new Error(`pièce inconnue : ${id}`);
    p.sol = { matiere, statut: "mesure", source: "verification", confiance: 1 };
    marquer(v, p);
    return v;
  }

  const CHOIX_PLACARD = ["coulissantes", "battantes", "aucune"];
  // Même règle que moteur/habillage.py (est_placard) : le nom dit placard, et c'est petit (un grand dressing est une pièce).
  const MOTS_PLACARD = /placard|rangement|dressing|penderie/;
  const PLACARD_MAX = 4.0; // m²

  function sansAccents(texte) {
    return texte.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  /** Cette pièce est-elle un placard (portes à choisir) ? */
  function estPlacard(p) {
    return !!p.placard || (MOTS_PLACARD.test(sansAccents(p.nom || "")) && surfacePolygone(p.contour) <= PLACARD_MAX);
  }

  /** Les portes d'un placard, choisies par la personne (B2-2) : « coulissantes », « battantes » ou « aucune ». */
  function reglerPlacard(v0, id, choix) {
    if (!CHOIX_PLACARD.includes(choix)) throw new Error(`portes de placard inconnues : ${choix}`);
    const v = copie(v0);
    const p = (v.logement.pieces || []).find((x) => x.id === id);
    if (!p) throw new Error(`pièce inconnue : ${id}`);
    p.placard = { choix, statut: "mesure", source: "verification", confiance: 1 };
    marquer(v, p);
    return v;
  }

  /** Supprime un élément ; un mur emporte ses portes et fenêtres. */
  function supprimer(v0, id) {
    const v = copie(v0);
    const lg = v.logement;
    const t = trouver(lg, id);
    if (!t) throw new Error(`élément inconnu : ${id}`);
    if (t.genre === "mur") {
      if (lg.murs.length === 1) throw new Error("impossible de supprimer le dernier mur");
      lg.murs = lg.murs.filter((m) => m.id !== id);
      lg.ouvertures = (lg.ouvertures || []).filter((o) => o.mur !== id);
    } else if (t.genre === "ouverture") {
      lg.ouvertures = lg.ouvertures.filter((o) => o.id !== id);
    } else if (t.genre === "meuble") {
      lg.meubles = lg.meubles.filter((m) => m.id !== id);
    } else {
      lg.meubles = (lg.meubles || []).filter((m) => m.piece !== id); // une pièce supprimée emporte ses meubles
      lg.pieces = lg.pieces.filter((p) => p.id !== id);
    }
    return v;
  }

  function confirmer(v0, id) {
    const v = copie(v0);
    const t = trouver(v.logement, id);
    if (!t) throw new Error(`élément inconnu : ${id}`);
    marquer(v, t.e);
    return v;
  }

  function resoudre(v0, cle) {
    const v = copie(v0);
    v.resolus = [...new Set([...(v.resolus || []), cle])];
    return v;
  }

  /**
   * Applique une proposition en un clic (écrite par Atelya dans le fichier, ou proposée par la page).
   * `doute` sert pour « resoudre » : on range la clé de ce doute parmi les doutes réglés.
   */
  function appliquerAction(v, action, doute = null) {
    switch (action.type) {
      case "confirmer": return confirmer(v, action.id);
      case "supprimer": return supprimer(v, action.id);
      case "renommer": return renommerPiece(v, action.id, action.nom);
      case "ajouter_ouverture": {
        const w = ajouterOuverture(v, action.mur, action.ouverture, action.position + action.largeur / 2, action.largeur);
        return doute ? resoudre(w, doute.cle) : w;
      }
      case "resoudre": return resoudre(v, doute ? doute.cle : action.cle);
      default: throw new Error(`proposition inconnue : ${action.type}`);
    }
  }

  // ---------- Réunir des morceaux de pièce ----------

  const CELLULE_FUSION = 0.04; // m : finesse du calcul de la forme réunie
  const FERMETURE_FUSION = 2; // cellules : petits trous bouchés entre deux morceaux
  const TOLERANCE_CONTOUR = 0.06; // m : un contour réuni garde ses vrais angles, pas ses dents de scie

  function simplifier(points, tolerance) {
    if (points.length < 3) return points;
    let iMax = 0, dMax = 0;
    const a = points[0], b = points[points.length - 1];
    for (let i = 1; i < points.length - 1; i++) {
      const d = projection(points[i], a, b).dist;
      if (d > dMax) { dMax = d; iMax = i; }
    }
    if (dMax <= tolerance) return [a, b];
    return [...simplifier(points.slice(0, iMax + 1), tolerance).slice(0, -1), ...simplifier(points.slice(iMax), tolerance)];
  }

  /** Le contour extérieur de plusieurs polygones qui se touchent, calculé sur une grille fine. */
  function contourReuni(contours) {
    const tous = contours.flat();
    const x0 = Math.min(...tous.map((q) => q[0])), y0 = Math.min(...tous.map((q) => q[1]));
    const x1 = Math.max(...tous.map((q) => q[0])), y1 = Math.max(...tous.map((q) => q[1]));
    const c = Math.max(CELLULE_FUSION, Math.max(x1 - x0, y1 - y0) / 500);
    const marge = FERMETURE_FUSION + 2;
    const l = Math.ceil((x1 - x0) / c) + 2 * marge, h = Math.ceil((y1 - y0) / c) + 2 * marge;
    const X = (i) => x0 + (i - marge) * c, Y = (j) => y0 + (j - marge) * c;
    let grille = new Uint8Array(l * h);
    for (const contour of contours) {
      const ys = contour.map((q) => q[1]);
      const jMin = Math.max(0, Math.floor((Math.min(...ys) - y0) / c) + marge - 1), jMax = Math.min(h - 1, Math.ceil((Math.max(...ys) - y0) / c) + marge + 1);
      for (let j = jMin; j <= jMax; j++) {
        const yc = Y(j + 0.5), coupes = [];
        for (let k = 0, n = contour.length; k < n; k++) {
          const [xa, ya] = contour[k], [xb, yb] = contour[(k + 1) % n];
          if ((ya > yc) !== (yb > yc)) coupes.push(xa + ((yc - ya) * (xb - xa)) / (yb - ya));
        }
        coupes.sort((u, v) => u - v);
        for (let k = 0; k + 1 < coupes.length; k += 2) {
          const iA = Math.max(0, Math.round((coupes[k] - x0) / c) + marge), iB = Math.min(l, Math.round((coupes[k + 1] - x0) / c) + marge);
          grille.fill(1, j * l + iA, j * l + iB);
        }
      }
    }
    for (let k = 0; k < FERMETURE_FUSION; k++) grille = voisinageGrille(grille, l, h, 1);
    for (let k = 0; k < FERMETURE_FUSION; k++) grille = voisinageGrille(grille, l, h, 0);
    return bordDeLaGrille(grille, l, h, X, Y);
  }

  /** Étend (valeur 1) ou rétrécit (valeur 0) d'une cellule ce qui est plein dans la grille. */
  function voisinageGrille(entree, l, h, valeur) {
    const sortie = new Uint8Array(l * h);
    for (let j = 0; j < h; j++) for (let i = 0; i < l; i++) {
      let v = valeur === 0 ? 1 : 0;
      for (let dj = -1; dj <= 1 && v !== valeur; dj++) for (let di = -1; di <= 1; di++) {
        const u = i + di, w = j + dj;
        const e = u >= 0 && w >= 0 && u < l && w < h ? entree[w * l + u] : 0;
        if (e === valeur) { v = valeur; break; }
      }
      sortie[j * l + i] = v;
    }
    return sortie;
  }

  /** Le contour extérieur, simplifié, de ce qui est plein dans la grille (en mètres, grâce à X et Y). */
  function bordDeLaGrille(grille, l, h, X, Y) {
    // Le bord : chaque côté de cellule pleine qui touche une cellule vide, relié au suivant.
    const suivants = new Map();
    const lien = (a, b) => { if (!suivants.has(a)) suivants.set(a, []); suivants.get(a).push(b); };
    const P = (i, j) => j * (l + 1) + i;
    const plein = (i, j) => i >= 0 && j >= 0 && i < l && j < h && grille[j * l + i] === 1;
    for (let j = 0; j < h; j++) for (let i = 0; i < l; i++) {
      if (!plein(i, j)) continue;
      if (!plein(i, j - 1)) lien(P(i, j), P(i + 1, j));
      if (!plein(i + 1, j)) lien(P(i + 1, j), P(i + 1, j + 1));
      if (!plein(i, j + 1)) lien(P(i + 1, j + 1), P(i, j + 1));
      if (!plein(i - 1, j)) lien(P(i, j + 1), P(i, j));
    }
    let meilleure = [];
    while (suivants.size) {
      const depart = suivants.keys().next().value;
      const boucle = [];
      let q = depart;
      while (suivants.has(q)) {
        boucle.push(q);
        const liste = suivants.get(q);
        const r = liste.shift();
        if (!liste.length) suivants.delete(q);
        q = r;
        if (q === depart) break;
      }
      if (boucle.length > meilleure.length) meilleure = boucle;
    }
    const brut = meilleure.map((q) => [X(q % (l + 1)), Y(Math.floor(q / (l + 1)))]);
    if (brut.length < 3) throw new Error("ces pièces ne peuvent pas être réunies");
    // Pour simplifier une boucle fermée : on la coupe en deux au point le plus loin de son départ.
    let loin = 0;
    brut.forEach((q, i) => { if (longueur(q, brut[0]) > longueur(brut[loin], brut[0])) loin = i; });
    const moitie1 = simplifier(brut.slice(0, loin + 1), TOLERANCE_CONTOUR);
    const moitie2 = simplifier([...brut.slice(loin), brut[0]], TOLERANCE_CONTOUR);
    return [...moitie1.slice(0, -1), ...moitie2.slice(0, -1)].map(ar);
  }

  /** Réunit des pièces en une seule, qui garde le nom donné (par défaut, celui de la plus grande). */
  function fusionnerPieces(v0, ids, nom = null) {
    const v = copie(v0);
    const lg = v.logement;
    const pieces = (lg.pieces || []).filter((p) => ids.includes(p.id));
    if (pieces.length < 2) throw new Error("il faut au moins deux pièces à réunir");
    pieces.sort((a, b) => surfacePolygone(b.contour) - surfacePolygone(a.contour));
    const garde = pieces[0];
    garde.contour = contourReuni(pieces.map((p) => p.contour));
    delete garde.surface;
    if (nom && nom.trim()) garde.nom = nom.trim();
    lg.pieces = lg.pieces.filter((p) => p === garde || !ids.includes(p.id));
    marquer(v, garde);
    return v;
  }

  const CONTACT_MAX = 0.18; // m : deux morceaux de pièce à moins de ça, sans mur entre eux, se touchent
  const CONTACT_MIN = 0.4; // m : un contact plus court (un coin) ne compte pas

  function presDUnMur(lg, p) {
    return lg.murs.some((m) => projection(p, m.debut, m.fin).dist <= m.epaisseur / 2 + 0.005);
  }

  /** Longueur (m) le long de laquelle deux pièces se touchent sans qu'un mur les sépare. */
  function contactSansMur(lg, a, b) {
    const boite = (c) => [Math.min(...c.map((q) => q[0])), Math.min(...c.map((q) => q[1])), Math.max(...c.map((q) => q[0])), Math.max(...c.map((q) => q[1]))];
    const A = boite(a.contour), B = boite(b.contour);
    if (A[0] > B[2] + CONTACT_MAX || B[0] > A[2] + CONTACT_MAX || A[1] > B[3] + CONTACT_MAX || B[1] > A[3] + CONTACT_MAX) return 0;
    const contacts = [];
    for (let i = 0, n = a.contour.length; i < n; i++) {
      const q = a.contour[i], r = a.contour[(i + 1) % n];
      const pas = Math.max(1, Math.ceil(longueur(q, r) / 0.1));
      for (let k = 0; k < pas; k++) {
        const s = [q[0] + ((r[0] - q[0]) * k) / pas, q[1] + ((r[1] - q[1]) * k) / pas];
        let best = null;
        for (let j = 0, m = b.contour.length; j < m; j++) {
          const u = b.contour[j], w = b.contour[(j + 1) % m];
          const pr = projection(s, u, w);
          if (!best || pr.dist < best.dist) {
            const l = longueur(u, w) || 1;
            best = { dist: pr.dist, pied: [u[0] + ((w[0] - u[0]) * pr.tt) / l, u[1] + ((w[1] - u[1]) * pr.tt) / l] };
          }
        }
        if (best.dist <= CONTACT_MAX && !presDUnMur(lg, [(s[0] + best.pied[0]) / 2, (s[1] + best.pied[1]) / 2])) contacts.push(s);
      }
    }
    if (contacts.length < 2) return 0;
    const b2 = boite(contacts);
    return Math.hypot(b2[2] - b2[0], b2[3] - b2[1]);
  }

  /** Les groupes de pièces (2 ou plus) qui semblent n'être qu'une seule pièce : aucun mur ne les sépare. */
  function morceauxDePieces(lg) {
    const pieces = lg.pieces || [];
    const parent = pieces.map((_, i) => i);
    const racineDe = (i) => (parent[i] === i ? i : (parent[i] = racineDe(parent[i])));
    for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) {
      if (contactSansMur(lg, pieces[i], pieces[j]) >= CONTACT_MIN) parent[racineDe(i)] = racineDe(j);
    }
    const groupes = new Map();
    pieces.forEach((p, i) => { const r = racineDe(i); if (!groupes.has(r)) groupes.set(r, []); groupes.get(r).push(p.id); });
    return [...groupes.values()].filter((g) => g.length >= 2);
  }

  // ---------- Retoucher les murs ----------

  /** Change un bout de mur de place. Les portes et fenêtres gardent leur place réelle sur le plan. */
  function deplacerBout(v0, id, bout, point) {
    const v = copie(v0);
    const mur = v.logement.murs.find((m) => m.id === id);
    if (!mur) throw new Error(`mur inconnu : ${id}`);
    const { d } = axes(mur);
    const places = (v.logement.ouvertures || []).filter((o) => o.mur === id).map((o) => ({
      o, depart: [mur.debut[0] + d[0] * o.position, mur.debut[1] + d[1] * o.position],
    }));
    mur[bout] = ar(point);
    const l = longueur(mur.debut, mur.fin);
    if (l < 0.05) throw new Error("ce mur serait trop court");
    const n = axes(mur).d;
    for (const { o, depart } of places) {
      const t = (depart[0] - mur.debut[0]) * n[0] + (depart[1] - mur.debut[1]) * n[1];
      if (t < -0.02 || t + o.largeur > l + 0.02) throw new Error("une porte ou une fenêtre empêche de raccourcir ce mur autant : déplacez-la ou supprimez-la d'abord");
      o.position = arrondi(Math.max(0, Math.min(l - o.largeur - 1e-3, t)), 3);
    }
    marquer(v, mur);
    return v;
  }

  /**
   * Où poser un bout de mur que l'on fait glisser près du point `p` (m). Par ordre de préférence : sur le bout d'un
   * autre mur ; là où le mur prolongé tout droit rencontre un autre mur ; sur le côté d'un autre mur ; tout droit.
   * Rend {point, accroche} ; `accroche` : ce qui a retenu le bout (null si rien).
   */
  function accrocherBout(lg, id, bout, p, rayon) {
    const mur = lg.murs.find((m) => m.id === id);
    const fixe = bout === "fin" ? mur.debut : mur.fin;
    const vers = bout === "fin" ? mur.fin : mur.debut;
    const l = longueur(fixe, vers) || 1;
    const dir = [(vers[0] - fixe[0]) / l, (vers[1] - fixe[1]) / l];
    const autres = lg.murs.filter((m) => m.id !== id);
    let meilleur = null, dist = rayon;
    for (const m of autres) for (const b of [m.debut, m.fin]) {
      const e = longueur(p, b);
      if (e < dist) { dist = e; meilleur = b; }
    }
    if (meilleur) return { point: ar(meilleur), accroche: "bout" };
    dist = rayon * 1.5;
    for (const m of autres) {
      const e = [m.fin[0] - m.debut[0], m.fin[1] - m.debut[1]];
      const croix = dir[0] * e[1] - dir[1] * e[0];
      if (Math.abs(croix) < 0.05) continue;
      const w = [m.debut[0] - fixe[0], m.debut[1] - fixe[1]];
      const t = (w[0] * e[1] - w[1] * e[0]) / croix;
      const u = (w[0] * dir[1] - w[1] * dir[0]) / croix;
      const marge = m.epaisseur / (longueur(m.debut, m.fin) || 1);
      if (t <= 0.05 || u < -marge || u > 1 + marge) continue;
      const q = [fixe[0] + dir[0] * t, fixe[1] + dir[1] * t];
      const ecart = longueur(p, q);
      if (ecart < dist) { dist = ecart; meilleur = q; }
    }
    if (meilleur) return { point: ar(meilleur), accroche: "mur" };
    dist = rayon;
    for (const m of autres) {
      const pr = projection(p, m.debut, m.fin);
      if (pr.dist < dist) {
        const lm = longueur(m.debut, m.fin) || 1;
        dist = pr.dist;
        meilleur = [m.debut[0] + ((m.fin[0] - m.debut[0]) * pr.tt) / lm, m.debut[1] + ((m.fin[1] - m.debut[1]) * pr.tt) / lm];
      }
    }
    if (meilleur) return { point: ar(meilleur), accroche: "mur" };
    const t = (p[0] - fixe[0]) * dir[0] + (p[1] - fixe[1]) * dir[1];
    const q = [fixe[0] + dir[0] * t, fixe[1] + dir[1] * t];
    if (t > 0 && longueur(p, q) <= t * Math.tan((6 * Math.PI) / 180)) return { point: ar(q), accroche: null }; // il reste bien droit
    return { point: ar(p), accroche: null };
  }

  const pointSurMur = (m, t) => { const { d } = axes(m); return ar([m.debut[0] + d[0] * t, m.debut[1] + d[1] * t]); };

  /**
   * Une position le long d'un mur, au centimètre, retenue près d'un repère utile : le bord d'une porte ou d'une fenêtre,
   * ou l'endroit où un autre mur arrive. Rend {t, repere}.
   */
  function aimanterSurMur(lg, id, t, rayon) {
    const mur = lg.murs.find((m) => m.id === id);
    const { l, d } = axes(mur);
    const reperes = [];
    for (const o of lg.ouvertures || []) if (o.mur === id) reperes.push(o.position, o.position + o.largeur);
    for (const m of lg.murs) {
      if (m.id === id) continue;
      for (const b of [m.debut, m.fin]) {
        const pr = projection(b, mur.debut, mur.fin);
        if (pr.dist <= mur.epaisseur / 2 + m.epaisseur / 2 + PRES) reperes.push((b[0] - mur.debut[0]) * d[0] + (b[1] - mur.debut[1]) * d[1]);
      }
    }
    let meilleur = null, dist = rayon;
    for (const r of reperes) if (r > 0 && r < l && Math.abs(r - t) < dist) { dist = Math.abs(r - t); meilleur = r; }
    return meilleur === null ? { t: arrondi(Math.max(0, Math.min(l, t)), 2), repere: false } : { t: arrondi(meilleur, 3), repere: true };
  }

  /** Coupe un mur en deux à `t` mètres de son début : chaque morceau peut ensuite se retoucher ou se supprimer à part. */
  function couperMur(v0, id, t) {
    const v = copie(v0);
    const lg = v.logement;
    const mur = lg.murs.find((m) => m.id === id);
    if (!mur) throw new Error(`mur inconnu : ${id}`);
    const l = longueur(mur.debut, mur.fin);
    if (t < 0.03 || t > l - 0.03) throw new Error("trop près du bout du mur pour le couper");
    const ouvertures = (lg.ouvertures || []).filter((o) => o.mur === id);
    if (ouvertures.some((o) => o.position < t && o.position + o.largeur > t)) throw new Error("cet endroit tombe sur une porte ou une fenêtre : coupez à côté");
    const coupe = pointSurMur(mur, t);
    const second = { ...copie(mur), id: nouvelId(lg, "M_v"), debut: coupe };
    mur.fin = coupe;
    lg.murs.splice(lg.murs.indexOf(mur) + 1, 0, second);
    for (const o of ouvertures) if (o.position >= t) { o.mur = second.id; o.position = arrondi(o.position - t, 3); }
    marquer(v, mur);
    marquer(v, second);
    return v;
  }

  /** Enlève le morceau de mur entre `a` et `b` (m depuis son début), ainsi que les portes et fenêtres qui s'y trouvent. */
  function enleverMorceau(v0, id, a, b) {
    const t0 = Math.min(a, b), t1 = Math.max(a, b);
    if (t1 - t0 < 0.03) throw new Error("le morceau à enlever est trop petit");
    const mur0 = v0.logement.murs.find((m) => m.id === id);
    if (!mur0) throw new Error(`mur inconnu : ${id}`);
    const l = longueur(mur0.debut, mur0.fin);
    const coupeFin = t1 <= l - 0.03, coupeDebut = t0 >= 0.03;
    const dedans = (o) => o.position + o.largeur > t0 && o.position < t1;
    const traverse = (o) => (o.position < t0 && o.position + o.largeur > t0) || (o.position < t1 && o.position + o.largeur > t1);
    if ((v0.logement.ouvertures || []).some((o) => o.mur === id && traverse(o))) throw new Error("ce morceau coupe une porte ou une fenêtre : commencez ou finissez à côté");
    let v = copie(v0);
    v.logement.ouvertures = (v.logement.ouvertures || []).filter((o) => o.mur !== id || !dedans(o));
    if (!coupeDebut && !coupeFin) return supprimer(v, id);
    if (!coupeDebut) return deplacerBout(v, id, "debut", pointSurMur(mur0, t1));
    if (!coupeFin) return deplacerBout(v, id, "fin", pointSurMur(mur0, t0));
    v = couperMur(v, id, t1);
    return deplacerBout(v, id, "fin", pointSurMur(mur0, t0));
  }

  /** Relie deux bouts de murs : ils se prolongent jusqu'à se rejoindre, ou un petit mur comble le trou s'ils sont alignés. */
  function relierMurs(v0, idA, boutA, idB, boutB) {
    if (idA === idB) throw new Error("choisissez les bouts de deux murs différents");
    const A = v0.logement.murs.find((m) => m.id === idA), B = v0.logement.murs.find((m) => m.id === idB);
    if (!A || !B) throw new Error("mur inconnu");
    const pA = A[boutA], pB = B[boutB];
    const ecart = longueur(pA, pB);
    if (ecart < 0.005) throw new Error("ces deux bouts sont déjà reliés");
    const da = axes(A).d, db = axes(B).d;
    const croix = da[0] * db[1] - da[1] * db[0];
    if (Math.abs(croix) >= 0.1) {
      const w = [pB[0] - pA[0], pB[1] - pA[1]];
      const t = (w[0] * db[1] - w[1] * db[0]) / croix;
      const I = ar([pA[0] + da[0] * t, pA[1] + da[1] * t]);
      if (longueur(I, pA) + longueur(I, pB) <= 2 * ecart + 0.5) return deplacerBout(deplacerBout(v0, idA, boutA, I), idB, boutB, I);
    }
    return ajouterMur(v0, pA, pB, Math.min(A.epaisseur, B.epaisseur));
  }

  /** Le bout de mur le plus proche d'un point : {id, bout, point}, ou null. */
  function boutLePlusProche(lg, p, rayon, sauf = null) {
    let best = null, dist = rayon;
    for (const m of lg.murs) for (const bout of ["debut", "fin"]) {
      if (sauf && m.id === sauf) continue;
      const e = longueur(p, m[bout]);
      if (e < dist) { dist = e; best = { id: m.id, bout, point: m[bout] }; }
    }
    return best;
  }

  // ---------- Refaire les pièces à partir des murs ----------

  const PIECE_MIN = 0.25; // m² : plus petit, ce n'est pas une pièce mais un vide entre deux murs

  /**
   * Les pièces, déduites des murs : chaque espace entièrement fermé par des murs devient une pièce, qui garde le nom de
   * la pièce qu'elle recouvre le plus. Une ancienne pièce qui n'est plus fermée (il manque un mur) reste telle quelle et
   * est signalée dans `ouvertes`. Rend {pieces, ouvertes, reunies, nouvelles}.
   */
  function piecesDepuisMurs(lg, limites = []) {
    const tous = lg.murs.flatMap((m) => polygoneMur(m));
    const x0 = Math.min(...tous.map((q) => q[0])), y0 = Math.min(...tous.map((q) => q[1]));
    const x1 = Math.max(...tous.map((q) => q[0])), y1 = Math.max(...tous.map((q) => q[1]));
    const c = Math.max(CELLULE_FUSION, Math.max(x1 - x0, y1 - y0) / 700);
    const marge = 3;
    const l = Math.ceil((x1 - x0) / c) + 2 * marge, h = Math.ceil((y1 - y0) / c) + 2 * marge;
    const X = (i) => x0 + (i - marge) * c, Y = (j) => y0 + (j - marge) * c;
    const remplir = (grille, contour, valeur = 1) => {
      const ys = contour.map((q) => q[1]);
      const jMin = Math.max(0, Math.floor((Math.min(...ys) - y0) / c) + marge - 1), jMax = Math.min(h - 1, Math.ceil((Math.max(...ys) - y0) / c) + marge + 1);
      for (let j = jMin; j <= jMax; j++) {
        const yc = Y(j + 0.5), coupes = [];
        for (let k = 0, n = contour.length; k < n; k++) {
          const [xa, ya] = contour[k], [xb, yb] = contour[(k + 1) % n];
          if ((ya > yc) !== (yb > yc)) coupes.push(xa + ((yc - ya) * (xb - xa)) / (yb - ya));
        }
        coupes.sort((u, v) => u - v);
        for (let k = 0; k + 1 < coupes.length; k += 2) {
          const iA = Math.max(0, Math.floor((coupes[k] - x0) / c) + marge), iB = Math.min(l, Math.ceil((coupes[k + 1] - x0) / c) + marge);
          grille.fill(valeur, j * l + iA, j * l + iB);
        }
      }
    };
    let murs = new Uint8Array(l * h);
    for (const m of lg.murs) remplir(murs, polygoneMur(m));
    for (const lim of limites) remplir(murs, polygoneMur({ debut: lim.debut, fin: lim.fin, epaisseur: Math.max(0.03, c * 1.5) }));
    murs = voisinageGrille(murs, l, h, 1); // bouche les jours minuscules entre deux murs qui se touchent presque

    // Numérote les espaces vides ; celui qui touche le bord de la grille est l'extérieur.
    const etiquettes = new Int32Array(l * h).fill(-1);
    const espaces = [];
    for (let depart = 0; depart < l * h; depart++) {
      if (murs[depart] || etiquettes[depart] >= 0) continue;
      const pile = [depart], cellules = [];
      etiquettes[depart] = espaces.length;
      let exterieur = false;
      while (pile.length) {
        const q = pile.pop();
        cellules.push(q);
        const i = q % l, j = (q - i) / l;
        if (i === 0 || j === 0 || i === l - 1 || j === h - 1) { exterieur = true; continue; }
        for (const r of [q - 1, q + 1, q - l, q + l]) if (!murs[r] && etiquettes[r] < 0) { etiquettes[r] = espaces.length; pile.push(r); }
      }
      espaces.push({ cellules, exterieur });
    }

    const anciennes = lg.pieces || [];
    const recouvrement = anciennes.map((p) => {
      const g = new Uint8Array(l * h);
      remplir(g, p.contour);
      const parEspace = new Map();
      for (let q = 0; q < l * h; q++) if (g[q] && etiquettes[q] >= 0) parEspace.set(etiquettes[q], (parEspace.get(etiquettes[q]) || 0) + 1);
      return parEspace;
    });
    const pieces = [], gardees = new Set();
    let idsPris = { murs: lg.murs, ouvertures: lg.ouvertures, pieces: [] };
    espaces.forEach((e, k) => {
      if (e.exterieur) return;
      // L'ancienne pièce qui a le plus de surface dans cet espace donne son nom ; la plus grande en cas de morceaux.
      let meilleure = null, plus = 0;
      anciennes.forEach((p, i) => { const n = recouvrement[i].get(k) || 0; if (n > plus) { plus = n; meilleure = p; } });
      // Un tout petit espace n'est une pièce que si une pièce lue l'occupe (9/12/2026, app-001 : un placard de 0,3 m²
      // disparaissait dès que NT touchait un mur, pris pour un vide entre deux murs).
      if (e.cellules.length * c * c < PIECE_MIN && !(meilleure && plus >= e.cellules.length / 2)) return;
      const grille = new Uint8Array(l * h);
      for (const q of e.cellules) grille[q] = 1;
      const contour = bordDeLaGrille(voisinageGrille(grille, l, h, 1), l, h, X, Y); // rend la cellule prise par le rebouchage
      const piece = meilleure && !gardees.has(meilleure.id)
        ? { ...copie(meilleure), contour }
        : { id: null, nom: meilleure ? meilleure.nom : "Pièce", contour, statut: "estime", source: "verification", confiance: 1 };
      if (meilleure) gardees.add(meilleure.id);
      delete piece.surface;
      if (!piece.id) { idsPris.pieces = [...anciennes, ...pieces]; piece.id = nouvelId(idsPris, "P_v"); }
      pieces.push(piece);
    });
    // Une ancienne pièce sans espace fermé à elle : il manque sans doute un mur, on ne la perd pas sans le dire.
    const ouvertes = anciennes.filter((p, i) => {
      if (gardees.has(p.id)) return false;
      let ferme = 0, total = 0;
      recouvrement[i].forEach((n, k) => { total += n; if (!espaces[k].exterieur && n * c * c >= 0) ferme += n; });
      return total === 0 || ferme / total < 0.5;
    });
    const reunies = anciennes.length - gardees.size - ouvertes.length;
    return { pieces: [...pieces, ...ouvertes.map(copie)], ouvertes: ouvertes.map((p) => p.nom), reunies,
      nouvelles: pieces.filter((x) => !anciennes.some((a) => a.id === x.id)).length,
      fuites: ouvertes.map((p) => fuiteDePiece(lg, p)) };
  }

  const FUITE_MIN = 0.25; // m : un passage plus court le long d'un contour n'est pas un trou dans les murs
  const FUITE_LIBRE = 0.15; // m : plus loin que ça d'un mur, le contour n'est plus bordé par un mur

  /**
   * Où une pièce n'est pas fermée : le plus long passage de son contour qu'aucun mur ne borde, de préférence celui qui
   * donne sur l'extérieur du logement. Rend {piece, nom, a, b, longueur, mur} ; `mur` : le mur qui fermerait ce trou,
   * d'un bout de mur voisin à l'autre, s'il y en a ; a et b sont null si le passage n'a pas pu être situé.
   */
  function fuiteDePiece(lg, piece) {
    const contour = piece.contour;
    const prochDUnMur = (q, marge) => lg.murs.some((m) => projection(q, m.debut, m.fin).dist <= m.epaisseur / 2 + marge);
    const passages = [];
    let courant = null;
    const fermer = () => { if (courant && longueur(courant.a, courant.b) >= FUITE_MIN) passages.push(courant); courant = null; };
    for (let i = 0, n = contour.length; i < n; i++) {
      const q = contour[i], r = contour[(i + 1) % n];
      const l = longueur(q, r);
      const pas = Math.max(1, Math.ceil(l / 0.05));
      for (let k = 0; k <= pas; k++) {
        const s0 = [q[0] + ((r[0] - q[0]) * k) / pas, q[1] + ((r[1] - q[1]) * k) / pas];
        if (prochDUnMur(s0, FUITE_LIBRE)) { fermer(); continue; }
        if (!courant) courant = { a: s0, b: s0, cote: [q, r] };
        else courant.b = s0;
      }
      fermer();
    }
    const tous = lg.murs.flatMap((m) => [m.debut, m.fin]);
    const x0 = Math.min(...tous.map((q) => q[0])) - 1, x1 = Math.max(...tous.map((q) => q[0])) + 1;
    const y0 = Math.min(...tous.map((q) => q[1])) - 1, y1 = Math.max(...tous.map((q) => q[1])) + 1;
    const donneDehors = (f) => {
      const m = [(f.a[0] + f.b[0]) / 2, (f.a[1] + f.b[1]) / 2];
      const lf = longueur(f.cote[0], f.cote[1]) || 1;
      let n = [-(f.cote[1][1] - f.cote[0][1]) / lf, (f.cote[1][0] - f.cote[0][0]) / lf];
      if (dansPolygone([m[0] + n[0] * 0.05, m[1] + n[1] * 0.05], contour)) n = [-n[0], -n[1]];
      for (let t = 0.05; t < 60; t += 0.1) {
        const q = [m[0] + n[0] * t, m[1] + n[1] * t];
        if (q[0] < x0 || q[0] > x1 || q[1] < y0 || q[1] > y1) return true;
        if (prochDUnMur(q, 0)) return false;
      }
      return true;
    };
    const classes = passages.map((f) => ({ f, l: longueur(f.a, f.b), dehors: donneDehors(f) }));
    classes.sort((u, w) => (w.dehors - u.dehors) || (w.l - u.l));
    if (!classes.length) return { piece: piece.id, nom: piece.nom, a: null, b: null, longueur: 0, mur: null };
    const { f, l } = classes[0];
    const a = ar(f.a), b = ar(f.b);
    const boutProche = (q, sauf) => {
      let best = null, d = 0.7;
      for (const m of lg.murs) for (const c of [m.debut, m.fin]) {
        if (sauf && longueur(c, sauf.point) < 0.2) continue;
        const e = longueur(q, c);
        if (e < d) { d = e; best = { point: c, epaisseur: m.epaisseur }; }
      }
      return best;
    };
    const u = boutProche(a, null);
    const w = u && boutProche(b, u);
    const mur = u && w ? { debut: u.point, fin: w.point, epaisseur: Math.max(u.epaisseur, w.epaisseur) } : null;
    return { piece: piece.id, nom: piece.nom, a, b, longueur: arrondi(l), mur };
  }

  /** Remplace les pièces par celles que dessinent les murs. Le détail reste calculable par piecesDepuisMurs. */
  function recalculerPieces(v0) {
    const v = copie(v0);
    const r = piecesRecalculees(v);
    const ids = new Set(r.pieces.map((p) => p.id));
    v.logement.pieces = r.pieces;
    v.verifies = [...new Set([...(v.verifies || []), ...ids])];
    return v;
  }

  // ---------- Les points à vérifier, un par un ----------
  //
  // Les doutes restent ceux d'Atelya, sans aucun seuil changé : on les présente seulement autrement.
  // Ce qui revient au même (morceaux d'une pièce, morceaux de mur voisins, petites hésitations) forme un seul point.

  const REGROUPER_ZONE_M = 0.6; // m : deux doutes de mur plus proches que ça sont le même endroit du plan
  const CODES_ZONE = new Set(["carte", "epaisseur", "zone_douteuse"]);
  const fr = (v, d = 2) => v.toFixed(d).replace(".", ",");

  function boitePixels(points) {
    const xs = points.map((q) => q[0]), ys = points.map((q) => q[1]);
    const x = Math.min(...xs), y = Math.min(...ys);
    return [x, y, Math.max(...xs) - x, Math.max(...ys) - y];
  }

  function unirBoites(boites) {
    return boitePixels(boites.flatMap(([x, y, l, h]) => [[x, y], [x + l, y + h]]));
  }

  function nomSimple(lg, id) {
    const t = trouver(lg, id);
    if (!t) return "cet élément";
    if (t.genre === "piece") return `« ${t.e.nom} »`;
    if (t.genre === "ouverture") return { porte: "cette porte", fenetre: "cette fenêtre", porte_fenetre: "cette porte-fenêtre" }[t.e.type];
    return "ce mur";
  }

  /** Remplace, dans une phrase écrite par Atelya, les codes internes (chambre_1) par les noms des pièces. */
  function phraseLisible(lg, raison) {
    let t = raison;
    for (const p of lg.pieces || []) t = t.split(p.id).join(`« ${p.nom} »`);
    return t.charAt(0).toUpperCase() + t.slice(1);
  }

  function pointSeul(lg, d) {
    const t = trouver(lg, d.element);
    const garder = (libelle) => ({ libelle, action: { type: "regler" }, principal: false });
    const enlever = (libelle) => ({ libelle, action: { type: "supprimer_tout" }, danger: true });
    let titre = "À vérifier", texte = phraseLisible(lg, d.raison), actions = [garder("C'est juste")];
    if (t && t.genre === "ouverture") {
      const genre = { porte: ["Porte", "La"], fenetre: ["Fenêtre", "La"], porte_fenetre: ["Porte-fenêtre", "La"] }[t.e.type];
      titre = genre[0];
      actions = [garder(`${genre[1]} garder`), enlever(`${genre[1]} supprimer`)];
      if (d.code === "largeur_porte" || d.code === "largeur_fenetre") {
        const cm = /(\d+)\s*cm/.exec(d.raison);
        const largeur = cm ? `${cm[1]} cm` : `${fr(t.e.largeur)} m`;
        texte = `${nomSimple(lg, d.element).replace(/^c/, "C")} fait ${largeur} de large : cela paraît ${t.e.largeur < 0.6 ? "très étroit" : "inhabituel"}.`;
      } else if (d.code === "fenetre_interieure") {
        texte = `${nomSimple(lg, d.element).replace(/^c/, "C")} semble donner à l'intérieur du logement, pas vers l'extérieur.`;
      }
    } else if (t && t.genre === "piece") {
      const surface = surfacePolygone(t.e.contour);
      titre = `Pièce ${t.e.nom}`;
      actions = [garder("La garder"), enlever("La supprimer")];
      if (d.code === "surface") texte = `Cette pièce ne ferait que ${fr(surface)} m² : cela paraît ${surface < 2 ? "très petit" : "inhabituel"}.`;
      if (d.code === "sans_acces") {
        texte = `Aucune porte ni passage trouvés pour entrer dans cette pièce.`;
        actions = [{ libelle: "Ajouter une porte", action: { type: "outil", outil: "porte" }, principal: true }, garder("C'est normal")];
      }
      if (d.code === "type_hesitant") actions = [garder("Le nom est bon")];
    } else if (t && t.genre === "mur") {
      titre = "Mur";
      actions = [garder("Il est juste"), enlever("Le supprimer")];
    } else if (d.code === "coloriage_douteux") {
      titre = "Lecture difficile";
      texte = "Ce plan a été difficile à lire : regardez-le avec un peu plus d'attention.";
      actions = [garder("Compris")];
    }
    return { cle: `seul|${d.cle}`, genre: "element", titre, texte, elements: d.element ? [d.element] : [], doutes: [d], zone_px: d.zone_px || null, actions };
  }

  /** Tout ce que la personne doit regarder, dans l'ordre, chaque point étant expliqué en français. */
  function pointsAVerifier(v, options = {}) {
    const lg = v.logement;
    const enDetail = new Set(options.detail || []); // les doutes que la personne veut voir un par un
    const m = matriceDuCalage(v.calage);
    const px = (q) => versPixel(m, q);
    const murs = new Map(lg.murs.map((x) => [x.id, x]));
    const verifies = new Set(v.verifies || []);
    const resolus = new Set(v.resolus || []);
    const points = [];
    let doutes = trouverDoutes(v);
    // 0. Un niveau entier non lu, avant tout le reste : le reste ne sert à rien si la moitié du logement manque.
    //    Le texte est la phrase d'Atelya telle quelle (déjà écrite pour la personne, sans code de pièce).
    for (const d of doutes.filter((x) => x.code === "plusieurs_niveaux")) {
      points.push({ cle: `niveaux|${d.cle}`, genre: "niveaux", titre: "Plusieurs niveaux sur cette image",
        texte: d.raison, elements: [], doutes: [d], zone_px: d.zone_px || null, zones_px: d.blocs_px || null,
        actions: [{ libelle: "Compris, je continue", action: { type: "regler" }, principal: true }] });
    }
    doutes = doutes.filter((x) => x.code !== "plusieurs_niveaux");
    // 0 bis. UNE PIÈCE DU PLAN LU A DISPARU (9/12/2026 : sur deux logements, NT a vu la Cuisine et l'Entrée, puis le Séjour,
    //    se fondre dans une autre pièce sans s'en rendre compte : « j'ai juste fait la vérification normale »). Dès qu'une
    //    pièce de la lecture n'existe plus, on le dit, à son endroit, et on propose de remettre la séparation.
    for (const d of piecesDisparues(v, options.lecture)) {
      const cle = `disparue|${d.piece.id}`;
      if (resolus.has(cle)) continue;
      points.push({ cle, genre: "disparue", titre: `« ${d.piece.nom} » n'est plus une pièce à part`, doutes: [],
        texte: d.dans
          ? `Sur le plan lu, « ${d.piece.nom} » était une pièce à part. Elle est maintenant réunie à « ${d.dans.nom} » : il n'y a plus de mur ni de séparation entre elles. Est-ce voulu ?`
          : `Sur le plan lu, « ${d.piece.nom} » était une pièce à part. Elle n'existe plus. Est-ce voulu ?`,
        elements: d.dans ? [d.dans.id] : [], zone_px: boitePixels(d.piece.contour.map(px)),
        actions: [{ libelle: "Non, remettre la séparation", action: { type: "remettre", piece: d.piece, murs: d.murs, limites: d.limites }, principal: true },
          { libelle: "Oui, c'est voulu", action: { type: "regler" } }] });
    }
    if (options.fermeture) {
      // Après un recalcul des pièces : ce qui n'est pas fermé, montré à son endroit exact, avant tout le reste.
      for (const f of piecesDepuisMurs(lg, v.limites || []).fuites) {
        const cle = `fuite|${f.piece}`;
        if (resolus.has(cle)) continue;
        const situe = f.a !== null;
        const taille = situe ? `${fr(f.longueur)} m` : "";
        points.push({ cle, genre: "fuite", titre: `« ${f.nom} » n'est pas fermée`, doutes: [],
          texte: situe
            ? `Aucun mur ne ferme cette pièce à l'endroit marqué en rouge, sur ${taille}. Atelya ne peut donc pas la calculer. S'il y a une porte d'entrée à cet endroit, fermez avec un mur, puis ajoutez la porte dessus.`
            : "Cette pièce touche l'extérieur, mais Atelya ne trouve pas où. Regardez son contour et ajoutez le mur manquant.",
          elements: [f.piece], trait_m: situe ? [f.a, f.b] : null, mur_propose: f.mur,
          zone_px: situe ? boitePixels([px(f.a), px(f.b)]) : boitePixels(trouver(lg, f.piece).e.contour.map(px)),
          actions: [...(f.mur ? [{ libelle: "Ajouter le mur manquant", action: { type: "fermer", ...f.mur }, principal: true }] : []),
            { libelle: "C'est normal (balcon, ouvert)", action: { type: "regler" } }] });
      }
      for (const n of (lg.pieces || []).filter((x) => x.nom === "Pièce" && !resolus.has(`nouvelle|${x.id}`))) {
        points.push({ cle: `nouvelle|${n.id}`, genre: "nouvelle", titre: "Nouvelle pièce", doutes: [],
          texte: `Les murs ferment un nouvel espace de ${fr(surfacePolygone(n.contour))} m², entouré en orange. Donnez-lui un nom, ou corrigez les murs si c'est une erreur.`,
          elements: [n.id], zone_px: boitePixels(n.contour.map(px)),
          actions: [{ libelle: "C'est une vraie pièce, garder ce nom", action: { type: "regler" } }] });
      }
    }

    const zoneDe = (id, d = null) => {
      if (d && d.zone_px) return d.zone_px;
      const t = trouver(lg, id);
      if (!t) return null;
      if (t.genre === "mur") return boitePixels(polygoneMur(t.e).map(px));
      if (t.genre === "piece") return boitePixels(t.e.contour.map(px));
      return murs.has(t.e.mur) ? boitePixels(polygoneOuverture(t.e, murs.get(t.e.mur)).map(px)) : null;
    };

    // 1. L'échelle d'abord : une erreur d'échelle ne se voit pas sur le dessin, puisqu'il reste posé sur le plan.
    const etatEchelle = (v.echelle || {}).etat;
    const doutesEchelle = doutes.filter((d) => d.code === "echelle");
    doutes = doutes.filter((d) => d.code !== "echelle");
    const grande = [...(lg.pieces || [])].sort((a, b) => surfacePolygone(b.contour) - surfacePolygone(a.contour))[0];
    const mesure = grande ? (() => {
      const xs = grande.contour.map((q) => q[0]), ys = grande.contour.map((q) => q[1]);
      return { piece: grande.id, nom: grande.nom, x: arrondi(Math.max(...xs) - Math.min(...xs)), y: arrondi(Math.max(...ys) - Math.min(...ys)),
        surface: surfacePolygone(grande.contour) };
    })() : null;
    if (etatEchelle === "a_verifier" && !resolus.has("echelle")) {
      points.push({ cle: "echelle", genre: "echelle", titre: "Les mesures sont à contrôler",
        texte: mesure
          ? `Je n'ai pas trouvé l'échelle du plan : mes mesures sont approximatives. D'après ma lecture, « ${mesure.nom} » fait ${fr(mesure.surface, 1)} m² (au plus large, ${fr(mesure.x)} m sur ${fr(mesure.y)} m). Quelle surface ou quelle longueur le plan écrit-il pour cette pièce ?`
          : "Atelya n'a pas pu lire l'échelle : ses mesures sont approximatives. Cliquez sur un mur dont le plan donne la longueur, puis tapez cette longueur.",
        elements: mesure ? [mesure.piece] : [], doutes: doutesEchelle, zone_px: null, mesure,
        actions: [...(mesure ? [{ libelle: "Je donne la vraie mesure", action: { type: "mesurer" }, principal: true }] : []), { libelle: "Les mesures sont bonnes", action: { type: "regler" } }] });
    } else if (etatEchelle !== "corrigee" && !resolus.has("controle-echelle") && mesure) {
      points.push({ cle: "controle-echelle", genre: "echelle", titre: "Vérifiez une mesure",
        texte: `D'après ma lecture, « ${mesure.nom} » fait ${fr(mesure.surface, 1)} m² (au plus large, ${fr(mesure.x)} m sur ${fr(mesure.y)} m). Le plan écrit-il à peu près la même surface pour cette pièce ?`,
        elements: [mesure.piece], doutes: doutesEchelle, zone_px: null, mesure,
        actions: [{ libelle: "Oui, c'est bon", action: { type: "regler" }, principal: true }, { libelle: "Non, je corrige", action: { type: "mesurer" } }] });
    }

    // 1 bis. Deux ouvertures l'une sur l'autre : le moteur ne saura pas construire, il faut en supprimer une.
    const parMur = new Map();
    for (const o of lg.ouvertures || []) { if (!parMur.has(o.mur)) parMur.set(o.mur, []); parMur.get(o.mur).push(o); }
    for (const liste of parMur.values()) {
      liste.sort((a, b) => a.position - b.position);
      for (let i = 1; i < liste.length; i++) {
        const a = liste[i - 1], b = liste[i];
        if (a.position + a.largeur - b.position <= 0.01 || resolus.has(`recouvrement|${a.id}+${b.id}`)) continue;
        const nomA = nomSimple(lg, a.id).replace(/^cette /, ""), nomB = nomSimple(lg, b.id).replace(/^cette /, "");
        points.push({ cle: `recouvrement|${a.id}+${b.id}`, genre: "recouvrement", titre: "Deux ouvertures l'une sur l'autre",
          texte: `Une ${nomA} de ${fr(a.largeur)} m et une ${nomB} de ${fr(b.largeur)} m se chevauchent sur le même mur. Le plan n'en a sûrement qu'une : laquelle garder ?`,
          elements: [a.id, b.id], doutes: doutes.filter((d) => d.element === a.id || d.element === b.id), zone_px: unirBoites([zoneDe(a.id), zoneDe(b.id)].filter(Boolean)),
          actions: [{ libelle: `Garder la ${nomA} (${fr(a.largeur)} m)`, action: { type: "garder_une", garder: a.id, supprimer: b.id }, principal: a.largeur >= b.largeur },
            { libelle: `Garder la ${nomB} (${fr(b.largeur)} m)`, action: { type: "garder_une", garder: b.id, supprimer: a.id }, principal: b.largeur > a.largeur }] });
      }
    }

    // 2. Les pièces coupées en morceaux.
    const dansUnGroupe = new Set();
    for (const groupe of morceauxDePieces(lg)) {
      if (groupe.every((id) => verifies.has(id))) continue;
      groupe.forEach((id) => dansUnGroupe.add(id));
      const pieces = groupe.map((id) => trouver(lg, id).e);
      const liste = pieces.map((p) => `${p.nom} (${fr(surfacePolygone(p.contour), 1)} m²)`).join(", ");
      points.push({ cle: `morceaux|${[...groupe].sort().join("+")}`, genre: "morceaux", titre: "Une seule pièce ?",
        texte: `Aucun mur ne sépare ces ${groupe.length} morceaux : ${liste}. S'il s'agit d'une seule pièce, réunissez-les.`,
        elements: groupe, doutes: doutes.filter((d) => groupe.includes(d.element)), zone_px: unirBoites(groupe.map((id) => zoneDe(id))),
        actions: [{ libelle: "Les réunir", action: { type: "fusionner" }, principal: true }, { libelle: "Ce sont des pièces séparées", action: { type: "regler" } }] });
    }
    doutes = doutes.filter((d) => !dansUnGroupe.has(d.element));

    // 3. Les petites hésitations : un seul point, à la fin (sauf si la personne a demandé à les voir une par une).
    const legers = doutes.filter((d) => d.gravite === "faible" && !enDetail.has(d.cle));
    doutes = doutes.filter((d) => d.gravite !== "faible" || enDetail.has(d.cle));

    // 4. Les doutes sur les murs et les zones : ceux qui sont au même endroit ne font qu'un point.
    const estZone = (d) => !enDetail.has(d.cle) && (CODES_ZONE.has(d.code) || (d.element && murs.has(d.element)));
    const zones = doutes.filter(estZone);
    const seuls = doutes.filter((d) => !estZone(d));
    for (const d of seuls) {
      const point = pointSeul(lg, d);
      if (!point.zone_px && d.element) point.zone_px = zoneDe(d.element);
      if (d.code === "carte" && d.element) point.texte = `Atelya n'est pas sûr de ${nomSimple(lg, d.element)}. Existe-t-il vraiment sur le plan ?`;
      if (d.code === "epaisseur" && d.element) point.texte = `L'épaisseur de ${nomSimple(lg, d.element)} paraît inhabituelle.`;
      points.push(point);
    }
    const a = px([0, 0]), b = px([1, 0]), c = px([0, 1]);
    const pxParM = (Math.hypot(b[0] - a[0], b[1] - a[1]) + Math.hypot(c[0] - a[0], c[1] - a[1])) / 2;
    const seuil = REGROUPER_ZONE_M * pxParM;
    const boites = zones.map((d) => zoneDe(d.element, d));
    const parent = zones.map((_, i) => i);
    const racineDe = (i) => (parent[i] === i ? i : (parent[i] = racineDe(parent[i])));
    for (let i = 0; i < zones.length; i++) for (let j = i + 1; j < zones.length; j++) {
      const A = boites[i], B = boites[j];
      if (!A || !B) continue;
      if (A[0] <= B[0] + B[2] + seuil && B[0] <= A[0] + A[2] + seuil && A[1] <= B[1] + B[3] + seuil && B[1] <= A[1] + A[3] + seuil) parent[racineDe(i)] = racineDe(j);
    }
    const paquets = new Map();
    zones.forEach((d, i) => { const r = racineDe(i); if (!paquets.has(r)) paquets.set(r, []); paquets.get(r).push(i); });
    const pointsZones = [...paquets.values()].map((indices) => {
      const ds = indices.map((i) => zones[i]);
      const elements = [...new Set(ds.map((d) => d.element).filter(Boolean))];
      const nb = elements.length;
      let texte, actions;
      if (!nb) {
        texte = "Atelya n'est pas sûr de ce qu'il voit à cet endroit. Regardez s'il manque quelque chose.";
        actions = [{ libelle: "Rien à corriger", action: { type: "regler" }, principal: true }];
      } else if (nb === 1) {
        const d = ds.find((x) => x.element);
        const t = trouver(lg, d.element);
        texte = d.code === "epaisseur" ? `L'épaisseur de ${nomSimple(lg, d.element)} paraît inhabituelle.`
          : d.code === "bloc" ? `${nomSimple(lg, d.element)} est un bloc plein : sans doute une gaine technique ou un poteau. C'est bien ça ?`
          : `Atelya n'est pas sûr de ${nomSimple(lg, d.element)}. Existe-t-il vraiment sur le plan ?`;
        if (t && t.genre === "mur" && longueur(t.e.debut, t.e.fin) < MUR_COURT) texte = "Ce mur est très court : vrai mur, ou simple tache ?";
        actions = [{ libelle: "C'est juste", action: { type: "regler" } }, { libelle: "Le supprimer", action: { type: "supprimer_tout" }, danger: true }];
      } else {
        texte = `Atelya n'est pas sûr de ces ${nb} morceaux, tous à cet endroit. Existent-ils vraiment sur le plan ?`;
        actions = [{ libelle: "Tout est juste", action: { type: "regler" } }, { libelle: "Non : les voir un par un", action: { type: "detail" } }, { libelle: "Tout supprimer", action: { type: "supprimer_tout" }, danger: true }];
      }
      return { cle: `zone|${ds.map((d) => d.cle).sort().join("+")}`, genre: "zone", titre: nb === 1 ? "Mur douteux" : nb ? "Zone douteuse" : "Zone douteuse", texte,
        elements, doutes: ds, zone_px: unirBoites(indices.map((i) => boites[i]).filter(Boolean)), actions };
    });
    pointsZones.sort((x, y) => y.elements.length - x.elements.length);
    points.push(...pointsZones);

    if (legers.length) {
      const elements = [...new Set(legers.map((d) => d.element).filter(Boolean))];
      const boitesL = legers.map((d) => zoneDe(d.element, d)).filter(Boolean);
      points.push({ cle: "legers", genre: "legers", titre: "Petites hésitations",
        texte: `Atelya hésite un peu sur ${legers.length > 1 ? `ces ${legers.length} éléments, entourés en orange` : "cet élément, entouré en orange"}. Si cela vous paraît juste, vous pouvez passer.`,
        elements, doutes: legers, zone_px: boitesL.length ? unirBoites(boitesL) : null,
        actions: [{ libelle: "Tout est juste", action: { type: "regler" }, principal: true }, ...(legers.length > 1 ? [{ libelle: "Non : les voir un par un", action: { type: "detail" } }] : [])] });
    }
    return points;
  }

  /** Applique le choix fait sur un point. Renvoie une copie corrigée. */
  /**
   * Les pièces du plan LU (`lecture` : la vérification de départ) qui n'existent plus dans `v`, avec la pièce où elles sont
   * tombées (celle qui contient leur centre) et ce qu'il faudrait remettre : les murs et les séparations de la lecture qui
   * longeaient leur contour et qui ont disparu depuis.
   */
  function piecesDisparues(v, lecture) {
    if (!lecture || !lecture.logement) return [];
    const ici = new Set((v.logement.pieces || []).flatMap((p) => [p.id, `nom|${p.nom}`])); // même pièce, ou une pièce qui a repris son nom
    const longe = (a, b, contour, marge) => {
      const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      return contour.some((q, i) => projection(m, q, contour[(i + 1) % contour.length]).dist <= marge);
    };
    const memeLimite = (x, y) => (longueur(x.debut, y.debut) < 0.02 && longueur(x.fin, y.fin) < 0.02) || (longueur(x.debut, y.fin) < 0.02 && longueur(x.fin, y.debut) < 0.02);
    const actuels = new Map(v.logement.murs.map((m) => [m.id, m]));
    const bouge = (m) => { const a = actuels.get(m.id); return !a || longueur(a.debut, m.debut) > 0.02 || longueur(a.fin, m.fin) > 0.02; };
    return (lecture.logement.pieces || []).filter((p) => !ici.has(p.id) && !ici.has(`nom|${p.nom}`) && p.contour && p.contour.length >= 3).map((p) => {
      const centre = centrePolygone(p.contour);
      return {
        piece: copie(p),
        dans: (v.logement.pieces || []).find((q) => q.contour && dansPolygone(centre, q.contour)) || null,
        // les murs de son contour supprimés OU déplacés depuis la lecture (un déplacé reprend sa place lue)
        murs: lecture.logement.murs.filter((m) => bouge(m) && longe(m.debut, m.fin, p.contour, m.epaisseur / 2 + 0.2)).map(copie),
        limites: (lecture.limites || []).filter((l) => !(v.limites || []).some((x) => memeLimite(x, l)) && longe(l.debut, l.fin, p.contour, 0.2)).map(copie),
      };
    });
  }

  /**
   * Les côtés d'un contour de pièce qui ne longent aucun mur ni aucune limite, en limites sans mur. Chacune entre de
   * jusqu'au mur qu'elle rejoint à chaque bout, et 4 cm dedans (au plus 30 cm en tout), pour fermer la pièce sans jour.
   */
  function limitesOuvertes(v, contour) {
    const murs = v.logement.murs, limites = v.limites || [];
    const surMur = (q, marge) => murs.some((m) => projection(q, m.debut, m.fin).dist <= m.epaisseur / 2 + marge);
    const libre = (q) => !surMur(q, 0.08) && !limites.some((l) => projection(q, l.debut, l.fin).dist <= 0.05);
    const sortie = [];
    contour.forEach((a, i) => {
      const b = contour[(i + 1) % contour.length], L = longueur(a, b);
      if (L < 0.3) return;
      const d = [(b[0] - a[0]) / L, (b[1] - a[1]) / L], pt = (s) => [a[0] + d[0] * s, a[1] + d[1] * s];
      const pas = [];
      for (let s = 0; s <= L + 1e-9; s += 0.02) pas.push(s);
      for (let k = 0; k < pas.length; k++) {
        if (!libre(pt(pas[k]))) continue;
        let j = k;
        while (j + 1 < pas.length && libre(pt(pas[j + 1]))) j++;
        if (pas[j] - pas[k] >= 0.3) {
          // jusqu'au mur qu'elle rejoint, puis 4 cm dedans (au plus 30 cm en tout)
          let s0 = pas[k], s1 = pas[j];
          while (pas[k] - s0 < 0.3 && !surMur(pt(s0), 0)) s0 -= 0.01;
          while (s1 - pas[j] < 0.3 && !surMur(pt(s1), 0)) s1 += 0.01;
          s0 -= 0.04; s1 += 0.04;
          const r3 = (q) => q.map((x) => Math.round(x * 1000) / 1000);
          sortie.push({ debut: r3(pt(s0)), fin: r3(pt(s1)) });
        }
        k = j;
      }
    });
    return sortie;
  }

  /**
   * L'écran à l'ouverture : les pièces recalculées depuis les murs (apresMurs), SANS perdre une pièce lue. Une pièce que la
   * lecture ne fermait ni par des murs ni par des limites reçoit des limites sans mur le long de ses côtés ouverts (9/12/2026,
   * app-006 : le séjour et le dégagement, ouverts sur la salle à manger, y fondaient dès l'ouverture, avant tout geste de NT).
   */
  function ouvertureSansPerte(v0) {
    let r = apresMurs(v0);
    const perdues = piecesDisparues(r.v, v0);
    if (!perdues.length) return r.v;
    const v = copie(v0);
    v.limites = [...(v.limites || [])];
    for (const d of perdues) v.limites.push(...limitesOuvertes(v, d.piece.contour));
    r = apresMurs(v);
    return r.v;
  }

  /** « Remettre la séparation » : les murs et séparations de la lecture qui manquent, puis la pièce reprend son nom. */
  function remettrePiece(v0, action) {
    const v = copie(v0);
    const remis = new Map((action.murs || []).map((m) => [m.id, m]));
    v.logement.murs = [...v.logement.murs.map((m) => (remis.has(m.id) ? { ...m, debut: remis.get(m.id).debut.slice(), fin: remis.get(m.id).fin.slice() } : m)),
      ...[...remis.values()].filter((m) => !v.logement.murs.some((x) => x.id === m.id)).map(copie)];
    v.limites = [...(v.limites || []), ...(action.limites || []).map(copie)];
    // en tête : à surface égale, l'espace retrouvé reprend CETTE pièce plutôt que celle où elle était tombée
    v.logement.pieces = [copie(action.piece), ...(v.logement.pieces || [])];
    let r = apresMurs(v);
    const perdue = (r) => r.ouvertes.includes(action.piece.nom) || !r.v.logement.pieces.some((p) => p.id === action.piece.id);
    if (perdue(r)) {
      // La lecture ne la fermait pas par des murs (9/12/2026, app-006 : séjour ouvert sur la salle à manger, rien entre
      // les deux) : une limite sans mur le long de chaque côté de son contour qui ne longe aucun mur.
      v.limites = [...v.limites, ...limitesOuvertes(v, action.piece.contour)];
      r = apresMurs(v);
    }
    if (perdue(r)) {
      throw new Error(`Atelya ne retrouve pas seul la séparation de « ${action.piece.nom} » : tracez-la avec l'outil « Limite entre deux pièces (sans mur) » ou « Mur », dans la barre de gauche.`);
    }
    return r.v;
  }

  function reglerPoint(v0, point, action, nom = null) {
    let v = v0;
    if (action.type === "remettre") {
      v = copie(remettrePiece(v, action));
      v.resolus = [...new Set([...(v.resolus || []), point.cle])];
      return v;
    }
    if (action.type === "fusionner") return fusionnerPieces(v, point.elements, nom);
    if (action.type === "fermer") return recalculerPieces(ajouterMur(v, action.debut, action.fin, action.epaisseur));
    if (action.type === "garder_une") {
      v = confirmer(supprimer(v, action.supprimer), action.garder);
      v = copie(v);
      v.resolus = [...new Set([...(v.resolus || []), point.cle])];
      return v;
    }
    if (action.type === "supprimer_tout") {
      for (const id of point.elements) if (trouver(v.logement, id)) v = supprimer(v, id);
    } else if (action.type === "regler") {
      for (const id of point.elements) if (trouver(v.logement, id)) v = confirmer(v, id);
    } else throw new Error(`choix inconnu : ${action.type}`);
    v = copie(v);
    v.resolus = [...new Set([...(v.resolus || []), point.cle, ...point.doutes.filter((d) => d.element == null).map((d) => d.cle)])];
    return v;
  }

  // ---------- Reprendre un travail ----------

  const VERSION_TRAVAIL = "travail-verification/0.1";

  /** Tout ce qu'il faut pour reprendre une vérification plus tard (l'image du plan n'y est pas : elle reste à part). */
  function travail(v, { detail = [], fermeture = false, murs_calcules = null, quand = new Date().toISOString(), journal = [] } = {}) {
    return { schema: VERSION_TRAVAIL, date: quand, projet_id: v.logement.projet_id, verification: v, detail: [...detail], fermeture, murs_calcules, journal: [...journal] };
  }

  /**
   * Repart d'un fichier enregistré : un travail, un résultat de vérification, ou un simple logement.json corrigé.
   * Ce dernier n'a ni calage ni liste de ce qui a été vérifié : on les retrouve à partir de la lecture de départ (`base`) ;
   * si l'échelle a été corrigée, les murs qui existent des deux côtés donnent la correction.
   */
  function reprendreTravail(base, contenu) {
    if (!contenu || typeof contenu !== "object") throw new Error("ce fichier n'est pas un travail de vérification");
    const projet = base.logement.projet_id;
    const mauvaisPlan = (id) => new Error(`ce fichier concerne le plan « ${id} », pas « ${projet} »`);
    if (contenu.schema === VERSION_TRAVAIL) {
      if (contenu.projet_id !== projet) throw mauvaisPlan(contenu.projet_id);
      const erreurs = verifierFichier(contenu.verification);
      if (erreurs.length) throw new Error(erreurs.join(" ; "));
      return { v: copie(contenu.verification), detail: contenu.detail || [], fermeture: !!contenu.fermeture, murs_calcules: contenu.murs_calcules || null,
        journal: Array.isArray(contenu.journal) ? copie(contenu.journal) : [] };
    }
    const lg = contenu.schema === VERSION_RESULTAT ? contenu.logement : contenu;
    if (!lg || lg.schema !== "logement/0.1" || !Array.isArray(lg.murs) || !lg.murs.length) throw new Error("ce fichier n'est pas un travail de vérification");
    if (lg.projet_id !== projet) throw mauvaisPlan(lg.projet_id);
    const v = copie(base);
    v.logement = copie(lg);
    const anciens = new Map(base.logement.murs.map((m) => [m.id, m]));
    const rapports = lg.murs.filter((m) => anciens.has(m.id) && longueur(anciens.get(m.id).debut, anciens.get(m.id).fin) > 0.5)
      .map((m) => longueur(m.debut, m.fin) / longueur(anciens.get(m.id).debut, anciens.get(m.id).fin)).sort((a, b) => a - b);
    const k = rapports.length ? rapports[Math.floor(rapports.length / 2)] : 1;
    if (Math.abs(k - 1) > 1e-4) {
      const m = matriceDuCalage(v.calage);
      v.calage = { matrice: m.map((ligne) => [ligne[0] / k, ligne[1] / k, ligne[2]]) };
      v.echelle = { ...(v.echelle || {}), etat: "corrigee", facteur: arrondi(k, 5) };
    }
    const touches = [...lg.murs, ...(lg.ouvertures || []), ...(lg.pieces || [])].filter((e) => e.source && e.source.includes("verification"));
    v.verifies = touches.map((e) => e.id);
    delete v.resolus;
    return { v, detail: [], fermeture: true, murs_calcules: null }; // montre tout de suite ce qui n'est pas fermé
  }

  // ---------- Viser avec la souris ----------

  function inverse(m) {
    const [[a, b, c], [d, e, f], [g, h, i]] = m;
    const A = e * i - f * h, B = -(d * i - f * g), Cc = d * h - e * g;
    const det = a * A + b * B + c * Cc;
    if (Math.abs(det) < 1e-15) throw new Error("calage impossible à inverser");
    return [
      [A / det, -(b * i - c * h) / det, (b * f - c * e) / det],
      [B / det, (a * i - c * g) / det, -(a * f - c * d) / det],
      [Cc / det, -(a * h - b * g) / det, (a * e - b * d) / det],
    ];
  }

  function dansPolygone(p, poly) {
    let dedans = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [xi, yi] = poly[i], [xj, yj] = poly[j];
      if ((yi > p[1]) !== (yj > p[1]) && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) dedans = !dedans;
    }
    return dedans;
  }

  /** L'élément sous un point (en m) : d'abord les ouvertures, puis les murs, puis les pièces. */
  function elementSous(lg, p, tolerance) {
    const murs = new Map(lg.murs.map((m) => [m.id, m]));
    for (const o of lg.ouvertures || []) {
      const m = murs.get(o.mur);
      if (m && dansPolygone(p, polygoneOuverture(o, m))) return { genre: "ouverture", id: o.id };
      if (m) {
        const { d } = axes(m);
        const a = [m.debut[0] + d[0] * o.position, m.debut[1] + d[1] * o.position];
        const b = [a[0] + d[0] * o.largeur, a[1] + d[1] * o.largeur];
        if (projection(p, a, b).dist <= tolerance) return { genre: "ouverture", id: o.id };
      }
    }
    const meuble = meubleSous(lg, p);
    if (meuble) return { genre: "meuble", id: meuble.id };
    let meilleur = null;
    for (const m of lg.murs) {
      const dist = projection(p, m.debut, m.fin).dist - m.epaisseur / 2;
      if (dist <= tolerance && (!meilleur || dist < meilleur.dist)) meilleur = { genre: "mur", id: m.id, dist };
    }
    if (meilleur) return { genre: "mur", id: meilleur.id };
    for (const piece of lg.pieces || []) if (dansPolygone(p, piece.contour)) return { genre: "piece", id: piece.id };
    return null;
  }

  /** Le mur le plus proche d'un point (pour poser une porte) et la position du point le long de ce mur. */
  function murLePlusProche(lg, p, tolerance) {
    let best = null;
    for (const m of lg.murs) {
      const pr = projection(p, m.debut, m.fin);
      if (pr.dist <= m.epaisseur / 2 + tolerance && (!best || pr.dist < best.dist)) best = { id: m.id, dist: pr.dist, le_long: pr.tt };
    }
    return best;
  }

  /**
   * Aimante le bout d'un nouveau mur : sur un bout de mur existant s'il est proche,
   * puis d'équerre (horizontal ou vertical) avec le point de départ.
   */
  function aimanter(lg, p, depart, rayon) {
    let q = p.slice();
    let best = rayon;
    for (const m of lg.murs) for (const b of [m.debut, m.fin]) {
      const d = longueur(p, b);
      if (d < best) { best = d; q = b.slice(); }
    }
    if (depart && best === rayon) {
      if (Math.abs(q[0] - depart[0]) > Math.abs(q[1] - depart[1])) q[1] = depart[1];
      else q[0] = depart[0];
    }
    return ar(q);
  }

  // ---------- Cohérence (mêmes règles que moteur/logement.py) ----------

  /** Les incohérences qui empêcheraient le moteur de lire le logement.json (vide si tout va bien). */
  function verifierCoherence(lg) {
    const erreurs = [];
    const tous = [...lg.murs, ...(lg.ouvertures || []), ...(lg.pieces || []), ...(lg.meubles || [])].map((e) => e.id);
    const doublons = [...new Set(tous.filter((id, i) => tous.indexOf(id) !== i))].sort();
    if (doublons.length) erreurs.push(`identifiants en double : ${doublons.join(", ")}`);
    if (!lg.murs.length) erreurs.push("aucun mur");
    const murs = new Map(lg.murs.map((m) => [m.id, m]));
    for (const m of lg.murs) {
      if (longueur(m.debut, m.fin) === 0) erreurs.push(`le mur ${m.id} a un début et une fin identiques`);
      if (!(m.epaisseur > 0)) erreurs.push(`le mur ${m.id} a une épaisseur nulle`);
    }
    for (const o of lg.ouvertures || []) {
      const m = murs.get(o.mur);
      if (!m) { erreurs.push(`l'ouverture ${o.id} désigne un mur inconnu : ${o.mur}`); continue; }
      const l = longueur(m.debut, m.fin);
      if (o.position < 0) erreurs.push(`l'ouverture ${o.id} commence avant le début du mur ${m.id}`);
      if (!(o.largeur > 0)) erreurs.push(`l'ouverture ${o.id} a une largeur nulle`);
      if (o.position + o.largeur > l + 1e-9) {
        erreurs.push(`l'ouverture ${o.id} dépasse du mur ${m.id} (${(o.position + o.largeur).toFixed(2)} m pour un mur de ${l.toFixed(2)} m)`);
      }
      const h = m.hauteur || lg.hauteur_sous_plafond;
      if (o.allege + o.hauteur > h + 1e-9) erreurs.push(`l'ouverture ${o.id} dépasse le haut du mur ${m.id}`);
    }
    // Deux ouvertures qui se chevauchent sur le même mur : le moteur refuse de construire (moteur/geometrie.py).
    const parMur = new Map();
    for (const o of lg.ouvertures || []) { if (!parMur.has(o.mur)) parMur.set(o.mur, []); parMur.get(o.mur).push(o); }
    for (const liste of parMur.values()) {
      liste.sort((a, b) => a.position - b.position);
      for (let i = 1; i < liste.length; i++) {
        const a = liste[i - 1], b = liste[i];
        const recouvrement = a.position + a.largeur - b.position;
        if (recouvrement > RECOUVREMENT_TOLERE) erreurs.push(`les ouvertures ${a.id} et ${b.id} se chevauchent de ${Math.round(recouvrement * 100)} cm sur le mur ${a.mur}`);
      }
    }
    for (const p of lg.pieces || []) {
      if (!p.nom || !p.nom.trim()) erreurs.push(`la pièce ${p.id} n'a pas de nom`);
      if (p.contour.length < 3) erreurs.push(`la pièce ${p.id} a moins de 3 coins`);
      if (p.surface != null && Math.abs(p.surface - surfacePolygone(p.contour)) > 0.01) {
        erreurs.push(`la pièce ${p.id} annonce ${p.surface.toFixed(2)} m² mais son contour mesure ${surfacePolygone(p.contour).toFixed(2)} m²`);
      }
    }
    const pieces = new Set((lg.pieces || []).map((p) => p.id));
    for (const m of lg.meubles || []) { // mêmes règles que Meuble dans moteur/logement.py
      if (m.piece != null && !pieces.has(m.piece)) erreurs.push(`le meuble ${m.id} est dans une pièce inconnue : ${m.piece}`);
      if ((m.altitude || 0) + m.dimensions[2] > lg.hauteur_sous_plafond + 1e-9) erreurs.push(`le meuble ${m.id} dépasse le plafond`);
    }
    return erreurs;
  }

  // ---------- Valider ----------

  const VERSION_RESULTAT = "resultat-verification/0.1";

  /**
   * Le résultat de la vérification : le logement.json corrigé, prêt pour le moteur,
   * et un petit rapport (qui a été corrigé, ce qui restait en doute).
   * Lève une erreur si le logement n'est pas lisible par le moteur.
   */
  function resultat(v, { quand = new Date().toISOString(), corrections = 0, journal = null } = {}) {
    const lg = copie(v.logement);
    const erreurs = verifierCoherence(lg);
    if (erreurs.length) throw new Error("le logement n'est pas encore cohérent : " + erreurs.join(" ; "));
    const restants = trouverDoutes(v);
    return {
      schema: VERSION_RESULTAT,
      projet_id: lg.projet_id,
      statut: restants.length ? "valide_avec_doutes" : "valide",
      logement: lg,
      rapport: {
        date: quand,
        corrections,
        elements_verifies: (v.verifies || []).length,
        doutes_restants: restants.map((d) => ({ element: d.element, raison: d.raison })),
        echelle: v.echelle || null,
        ...(journal && journal.length ? { journal: copie(journal) } : {}), // (9/12/2026) facultatif : les gestes, datés
      },
    };
  }

  // ---------- Photos du client : « d'où est prise cette photo ? » ----------

  /** L'endroit pointé pour une photo : on clique là où se tenait le photographe (`depart`, en m) et on tire vers ce qu'il
   *  regardait (`point`, en m). Rend [x, y, cap] : cap en degrés, 0 = vers les x croissants, sens inverse des aiguilles
   *  (le haut du plan = 90). Geste plus court que `seuil` mètres : pas de sens, [x, y] seulement. */
  function endroitPointe(depart, point, seuil = 0.15) {
    const dx = point[0] - depart[0], dy = point[1] - depart[1];
    const ici = [arrondi(depart[0], 3), arrondi(depart[1], 3)];
    if (Math.hypot(dx, dy) < seuil) return ici;
    return [...ici, arrondi(Math.atan2(dy, dx) * 180 / Math.PI, 1)];
  }

  /** L'appareil supposé quand Atelya n'a pas pu placer la photo : tenu à 1,40 m, de niveau, avec le grand angle courant
   *  des photos d'annonce (focale = la moitié de la largeur de l'image : environ 90° de champ), centre au milieu. */
  function appareilParDefaut(largeur, hauteur) {
    return { z: 1.4, tangage: 0, f: 0.5 * largeur, u0: largeur / 2, v0: hauteur / 2 };
  }

  /** LA PIÈCE DESSINÉE SUR LA PHOTO (8/12/2026) : les murs de la pièce où se tient l'appareil, vus par lui. Lignes du sol et
   *  du plafond le long de son contour, angles des murs, et le cadre de ses portes et fenêtres. Si ces traits tombent sur
   *  les murs de la photo, la place est bonne ; sinon on le voit d'un coup d'œil, et ils suivent le geste de la personne
   *  pendant qu'elle montre la bonne place sur le plan.
   *  appareil = {x, y, cap (degrés), et, s'ils sont connus : z, tangage, f, u0, v0 (pixels de l'image)} ; même projection
   *  que moteur/camera_photo.py (cap 0 = vers les x croissants, sens inverse des aiguilles ; tangage > 0 = vers le haut).
   *  Rend {piece (id), traits: [{a: [u, v], b: [u, v], sorte: "sol" | "plafond" | "angle" | "ouverture"}]}. */
  const PRES_APPAREIL = 0.05; // m : ce qui est plus près de l'appareil (ou derrière lui) est coupé

  /** L'appareil complété (valeurs supposées pour ce qu'Atelya ne sait pas), la pièce où il se tient, et la projection
   *  d'un point du logement (m) dans son repère puis sur l'image. null si l'appareil ou la pièce manque. */
  function regardDeLAppareil(lg, appareil, largeur, hauteur) {
    const a = { ...appareilParDefaut(largeur, hauteur) };
    for (const [k, v] of Object.entries(appareil || {})) if (v !== null && v !== undefined) a[k] = v;
    const pieces = (lg && lg.pieces || []).filter((p) => Array.isArray(p.contour) && p.contour.length >= 3);
    const ici = [a.x, a.y];
    const piece = pieces.find((p) => dansPolygone(ici, p.contour))
      || pieces.slice().sort((p, q) => distanceAuContour(ici, p.contour) - distanceAuContour(ici, q.contour))[0];
    if (!piece || !Number.isFinite(a.x) || !Number.isFinite(a.y) || !Number.isFinite(a.cap)) return null;
    const hsp = lg.hauteur_sous_plafond || 2.5;
    const r = Math.PI / 180, c = Math.cos(a.cap * r), s = Math.sin(a.cap * r), ct = Math.cos(a.tangage * r), st = Math.sin(a.tangage * r);
    const vue = [c * ct, s * ct, st], droite = [s, -c, 0];
    const haut = [droite[1] * vue[2], -droite[0] * vue[2], droite[0] * vue[1] - droite[1] * vue[0]];
    const repere = (P) => {
      const d = [P[0] - a.x, P[1] - a.y, P[2] - a.z];
      const pt = (w) => d[0] * w[0] + d[1] * w[1] + d[2] * w[2];
      return [pt(droite), pt(haut), pt(vue)];
    };
    const image = (q) => [arrondi(a.u0 + a.f * q[0] / q[2], 1), arrondi(a.v0 - a.f * q[1] / q[2], 1)];
    return { a, piece, hsp, repere, image, droite, haut, vue };
  }

  /** Les ouvertures (portes, fenêtres) de la pièce vue : leurs deux pieds sur la face du mur tournée vers l'appareil. */
  function ouverturesVues(lg, a, piece) {
    const murs = new Map((lg.murs || []).map((m) => [m.id, m]));
    const vues = [];
    for (const ov of lg.ouvertures || []) {
      const m = murs.get(ov.mur);
      if (!m || !(ov.largeur > 0)) continue;
      const { d, n: nm } = axes(m);
      const cote = Math.sign(nm[0] * (a.x - m.debut[0]) + nm[1] * (a.y - m.debut[1])) || 1; // la face du mur tournée vers l'appareil
      const e = cote * (m.epaisseur || 0) / 2;
      const pied = (t) => [m.debut[0] + d[0] * t + nm[0] * e, m.debut[1] + d[1] * t + nm[1] * e];
      const g = pied(ov.position), h = pied(ov.position + ov.largeur), milieu = pied(ov.position + ov.largeur / 2);
      if (!dansPolygone(milieu, piece.contour) && distanceAuContour(milieu, piece.contour) > 0.15) continue; // pas une baie de cette pièce
      vues.push({ ov, g, h, milieu });
    }
    return vues;
  }

  function squelettePhoto(lg, appareil, largeur, hauteur) {
    const R = regardDeLAppareil(lg, appareil, largeur, hauteur);
    if (!R) return { piece: null, traits: [] };
    const { a, piece, hsp, repere, image } = R;
    const PRES = PRES_APPAREIL;
    const traits = [];
    const trait = (P, Q, sorte) => {
      let p = repere(P), q = repere(Q);
      if (p[2] < PRES && q[2] < PRES) return;
      const coupe = (x, y) => { const t = (PRES - x[2]) / (y[2] - x[2]); return x.map((v, i) => v + (y[i] - v) * t); };
      if (p[2] < PRES) p = coupe(p, q);
      else if (q[2] < PRES) q = coupe(q, p);
      traits.push({ a: image(p), b: image(q), sorte });
    };
    const K = piece.contour, n = K.length;
    for (let i = 0; i < n; i++) {
      const p = K[i], q = K[(i + 1) % n], o = K[(i + n - 1) % n];
      trait([p[0], p[1], 0], [q[0], q[1], 0], "sol");
      trait([p[0], p[1], hsp], [q[0], q[1], hsp], "plafond");
      const u = [p[0] - o[0], p[1] - o[1]], w = [q[0] - p[0], q[1] - p[1]]; // un vrai angle (pas un point posé sur un côté droit)
      const sinus = Math.abs(u[0] * w[1] - u[1] * w[0]) / ((Math.hypot(...u) * Math.hypot(...w)) || 1);
      if (sinus > 0.17) trait([p[0], p[1], 0], [p[0], p[1], hsp], "angle");
    }
    for (const { ov, g, h } of ouverturesVues(lg, a, piece)) {
      const bas = ov.allege || 0, dessus = Math.min(hsp, bas + (ov.hauteur || 2.1));
      trait([g[0], g[1], bas], [h[0], h[1], bas], "ouverture");
      trait([g[0], g[1], dessus], [h[0], h[1], dessus], "ouverture");
      trait([g[0], g[1], bas], [g[0], g[1], dessus], "ouverture");
      trait([h[0], h[1], bas], [h[0], h[1], dessus], "ouverture");
    }
    return { piece: piece.id, traits };
  }

  /** CE QUE L'APPAREIL VOIT DU LOGEMENT, POINT PAR POINT (16/12/2026, NT : « il y a certaines photos où moi-même j'arrive pas
   *  à bien le placer, vu que l'espace rendu n'est pas très bien fait »). Jusque-là, seule la pièce de l'appareil était peinte
   *  et chaque côté de son contour devenait un mur : un côté OUVERT (cuisine ouverte sur l'entrée d'app-004, salle à manger
   *  ouverte sur le salon d'app-006) était peint comme un mur plein, et la pièce voisine que la photo montre n'existait pas.
   *  Ici, chaque point de l'image suit son rayon dans TOUT le logement : les vrais murs (épaisseur comprise), leurs portes et
   *  fenêtres (peintes comme telles, à leur place dans le mur), le sol et le plafond de chaque pièce (une pièce surélevée,
   *  « niveau » en m, a son sol plus haut et sa contremarche). Le plus proche l'emporte.
   *  rayonDansLeLogement : le premier élément touché par le rayon de l'image (u, v), ou null :
   *  {sorte: "sol" | "plafond" | "mur" | "porte" | "fenetre" | "porte_fenetre", P: [x, y, z] (m), clair (0 à 1 : un mur sur deux
   *  plus sombre, pour qu'on voie les angles), cle (le même nombre sur toute une face : les bords se dessinent là où il change),
   *  id (porte ou fenêtre seulement)}. */
  function sceneDuLogement(lg) {
    const hsp = lg.hauteur_sous_plafond || 2.5;
    const pieces = (lg.pieces || []).filter((p) => Array.isArray(p.contour) && p.contour.length >= 3).map((p) => {
      const xs = p.contour.map((q) => q[0]), ys = p.contour.map((q) => q[1]);
      return { id: p.id, contour: p.contour, niveau: Number(p.niveau) > 0 ? Number(p.niveau) : 0,
        x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
    });
    const parMur = new Map();
    for (const o of lg.ouvertures || []) if (o.largeur > 0) (parMur.get(o.mur) || parMur.set(o.mur, []).get(o.mur)).push(o);
    const murs = [];
    for (const m of lg.murs || []) {
      const { l, d, n } = axes(m);
      if (!(l > 1e-6)) continue;
      murs.push({ bx: m.debut[0], by: m.debut[1], dx: d[0], dy: d[1], nx: n[0], ny: n[1], l, e: (m.epaisseur || 0.1) / 2,
        trous: (parMur.get(m.id) || []).map((o) => ({ t0: o.position, t1: o.position + o.largeur, z0: o.allege || 0,
          z1: Math.min(hsp, (o.allege || 0) + (o.hauteur || 2.1)), sorte: o.type || "porte", id: o.id })) });
    }
    const niveaux = [...new Set([0, ...pieces.map((p) => p.niveau)])];
    const contremarches = []; // les côtés d'une pièce surélevée, de 0 à son niveau
    for (const p of pieces) {
      if (!p.niveau) continue;
      const K = p.contour;
      for (let i = 0; i < K.length; i++) contremarches.push({ a: K[i], b: K[(i + 1) % K.length], haut: p.niveau });
    }
    return { hsp, pieces, murs, niveaux, contremarches };
  }

  const MARGE_DU_SOL = 0.3; // m : un sol vu juste au pied d'un mur, hors du contour lu de sa pièce, reste un sol
  const clairDe = (nx, ny) => 0.72 + 0.28 * Math.abs(0.6 * nx + 0.8 * ny); // la lumière vient d'en haut à gauche du plan

  /** La pièce dont le sol (ou le plafond) est au point (x, y) : celle qui le contient, sinon la plus proche à moins de
   *  MARGE_DU_SOL (au pied d'un mur, entre le contour lu et le mur) ; -1 sinon. */
  function pieceSous(S, x, y) {
    const P = S.pieces;
    for (let j = 0; j < P.length; j++) {
      const q = P[j];
      if (x >= q.x0 && x <= q.x1 && y >= q.y0 && y <= q.y1 && dansPolygone([x, y], q.contour)) return j;
    }
    let ou = -1, mieux = MARGE_DU_SOL;
    for (let j = 0; j < P.length; j++) {
      const q = P[j];
      if (x < q.x0 - mieux || x > q.x1 + mieux || y < q.y0 - mieux || y > q.y1 + mieux) continue;
      const d = distanceAuContour([x, y], q.contour);
      if (d < mieux) { mieux = d; ou = j; }
    }
    return ou;
  }

  function rayonDansLeLogement(S, ox, oy, oz, Dx, Dy, Dz) {
    let s = Infinity, sorte = null, clair = 1, cle = 0, id = null;
    // les murs : la boîte de chacun (sa longueur, son épaisseur, toute la hauteur) ; on entre par un côté ou par un bout
    const M = S.murs;
    for (let i = 0; i < M.length; i++) {
      const w = M[i];
      const rx = ox - w.bx, ry = oy - w.by;
      const t0 = rx * w.dx + ry * w.dy, dt = Dx * w.dx + Dy * w.dy;
      const n0 = rx * w.nx + ry * w.ny, dn = Dx * w.nx + Dy * w.ny;
      let entree, sortie, par;
      if (Math.abs(dt) < 1e-12) { if (t0 < 0 || t0 > w.l) continue; entree = -Infinity; sortie = Infinity; par = -1; }
      else { const a = -t0 / dt, b = (w.l - t0) / dt; entree = Math.min(a, b); sortie = Math.max(a, b); par = 0; }
      if (Math.abs(dn) < 1e-12) { if (n0 < -w.e || n0 > w.e) continue; }
      else {
        const a = (-w.e - n0) / dn, b = (w.e - n0) / dn, lo = Math.min(a, b), hi = Math.max(a, b);
        if (lo > entree) { entree = lo; par = 1; }
        if (hi < sortie) sortie = hi;
      }
      if (!(entree < sortie) || entree < PRES_APPAREIL || entree >= s || par < 0) continue; // manqué, derrière, ou dans le mur
      const z = oz + Dz * entree;
      if (z < 0 || z > S.hsp) continue;
      s = entree; id = null;
      let trou = -1;
      if (par === 1) {
        const t = t0 + dt * entree;
        trou = w.trous.findIndex((o) => t >= o.t0 && t <= o.t1 && z >= o.z0 && z <= o.z1);
      }
      if (trou >= 0) { const o = w.trous[trou]; sorte = o.sorte; clair = 1; cle = 100000 + i * 64 + trou; id = o.id; }
      else {
        const cote = par === 1 ? (n0 >= 0 ? 1 : -1) : (t0 >= w.l / 2 ? 1 : -1); // la face vue : celle tournée vers l'appareil
        sorte = "mur";
        clair = par === 1 ? clairDe(w.nx * cote, w.ny * cote) : clairDe(w.dx * cote, w.dy * cote);
        cle = 1 + i * 4 + par * 2 + (cote > 0 ? 1 : 0);
      }
    }
    // les contremarches d'une pièce surélevée
    const C2 = S.contremarches;
    for (let i = 0; i < C2.length; i++) {
      const c = C2[i], ex = c.b[0] - c.a[0], ey = c.b[1] - c.a[1];
      const den = Dx * ey - Dy * ex;
      if (Math.abs(den) < 1e-12) continue;
      const ax = c.a[0] - ox, ay = c.a[1] - oy;
      const k = (ax * ey - ay * ex) / den, t = (ax * Dy - ay * Dx) / den;
      if (k < PRES_APPAREIL || k >= s || t < 0 || t > 1) continue;
      const z = oz + Dz * k;
      if (z < 0 || z > c.haut) continue;
      const l = Math.hypot(ex, ey) || 1;
      s = k; sorte = "mur"; clair = clairDe(-ey / l, ex / l); cle = 50000 + i; id = null;
    }
    // les sols (à chaque niveau, celui de la pièce qui est à ce niveau) et les plafonds
    if (Math.abs(Dz) > 1e-12) {
      const hauteurs = Dz < 0 ? S.niveaux : [S.hsp];
      for (const h of hauteurs) {
        const k = (h - oz) / Dz;
        if (k < PRES_APPAREIL || k >= s) continue;
        const x = ox + Dx * k, y = oy + Dy * k, j = pieceSous(S, x, y);
        if (j < 0 || (Dz < 0 && S.pieces[j].niveau !== h)) continue;
        s = k; sorte = Dz < 0 ? "sol" : "plafond"; clair = 1; cle = (Dz < 0 ? 200000 : 300000) + j; id = null;
      }
    }
    return sorte ? { sorte, P: [ox + Dx * s, oy + Dy * s, oz + Dz * s], clair, cle, id } : null;
  }

  /** Les axes de l'appareil : regard, droite et haut de l'image (même projection que regardDeLAppareil). */
  function axesDeLAppareil(a) {
    const r = Math.PI / 180, c = Math.cos(a.cap * r), s = Math.sin(a.cap * r), ct = Math.cos(a.tangage * r), st = Math.sin(a.tangage * r);
    const vue = [c * ct, s * ct, st], droite = [s, -c, 0];
    return { vue, droite, haut: [droite[1] * vue[2], -droite[0] * vue[2], droite[0] * vue[1] - droite[1] * vue[0]] };
  }

  function appareilComplet(appareil, largeur, hauteur) {
    const a = { ...appareilParDefaut(largeur, hauteur) };
    for (const [k, v] of Object.entries(appareil || {})) if (v !== null && v !== undefined) a[k] = v;
    return Number.isFinite(a.x) && Number.isFinite(a.y) && Number.isFinite(a.cap) ? a : null;
  }

  /** LA PHOTO PEINTE PAR ATELYA : l'image (largeur × hauteur) vue depuis l'appareil, un point tous les `pas` pixels. Rend
   *  {l, h, pas, sortes: [sorte ou null par point, ligne après ligne], clair, cles, ids} (tableaux de l × h), ou null. */
  function vuePhoto(lg, appareil, largeur, hauteur, pas = Math.max(2, Math.round(largeur / 500))) {
    const a = appareilComplet(appareil, largeur, hauteur);
    if (!a || !(lg && Array.isArray(lg.murs))) return null;
    const S = sceneDuLogement(lg);
    const { vue, droite, haut } = axesDeLAppareil(a);
    const l = Math.ceil(largeur / pas), h = Math.ceil(hauteur / pas);
    const sortes = new Array(l * h).fill(null), clair = new Float32Array(l * h), cles = new Int32Array(l * h), ids = new Array(l * h).fill(null);
    for (let j = 0; j < h; j++) {
      const y = -((j + 0.5) * pas - a.v0) / a.f;
      for (let i = 0; i < l; i++) {
        const x = ((i + 0.5) * pas - a.u0) / a.f;
        const t = rayonDansLeLogement(S, a.x, a.y, a.z, droite[0] * x + haut[0] * y + vue[0], droite[1] * x + haut[1] * y + vue[1],
          haut[2] * y + vue[2]);
        if (!t) continue;
        const k = j * l + i;
        sortes[k] = t.sorte; clair[k] = t.clair; cles[k] = t.cle; ids[k] = t.id;
      }
    }
    return { l, h, pas, sortes, clair, cles, ids };
  }

  /** CE QUE LA PERSONNE TOUCHE SUR LA PHOTO (8/12/2026, demande de NT : corriger le plan d'après les photos, « des portes qui
   *  ont été enlevées […] je peux le voir qu'à l'étape des photos »). (u, v) en pixels de l'image ; le premier élément du
   *  logement sur ce rayon (voir rayonDansLeLogement). Rend {sorte: "ouverture", id, type} pour une porte ou une fenêtre ;
   *  {sorte: "mur", point: [x, y] (m, sur la face du mur), z} pour un mur ; {sorte: "sol" | "plafond", point} ; ou null. */
  function pointDeLaPhoto(lg, appareil, largeur, hauteur, u, v) {
    const a = appareilComplet(appareil, largeur, hauteur);
    if (!a || !(lg && Array.isArray(lg.murs))) return null;
    const { vue, droite, haut } = axesDeLAppareil(a);
    const x = (u - a.u0) / a.f, y = -(v - a.v0) / a.f;
    const t = rayonDansLeLogement(sceneDuLogement(lg), a.x, a.y, a.z, droite[0] * x + haut[0] * y + vue[0],
      droite[1] * x + haut[1] * y + vue[1], haut[2] * y + vue[2]);
    if (!t) return null;
    if (t.id) return { sorte: "ouverture", id: t.id, type: t.sorte };
    const point = [arrondi(t.P[0], 3), arrondi(t.P[1], 3)];
    return t.sorte === "mur" ? { sorte: "mur", point, z: arrondi(t.P[2], 3) } : { sorte: t.sorte, point };
  }

  /** LA MAQUETTE 3D DU LOGEMENT, vue d'en haut et de biais (8/12/2026) : chaque pièce (son sol), chaque mur monté à sa
   *  hauteur, percé de ses portes et fenêtres (une fenêtre : le mur sous l'allège et au-dessus, une vitre entre les deux ;
   *  une porte : le mur au-dessus seulement). Vue « à plat » (sans perspective) : vue = {cap (degrés : d'où l'on regarde,
   *  90 = depuis le bas du plan), pente (degrés, 90 = d'au-dessus), echelle (pixels par mètre), centre: [x, y] (m),
   *  ecran: [l, h] (pixels), decalage: [dx, dy] (pixels, facultatif)}. Rend les faces à peindre dans l'ordre (du plus loin au plus proche) :
   *  [{sorte: "sol" | "mur" | "dessus" | "vitre", points: [[x, y] pixels], clair (0 à 1), piece}]. */
  function maquette3D(lg, vue) {
    const hsp = lg.hauteur_sous_plafond || 2.5;
    const r = Math.PI / 180, cap = vue.cap * r, pente = vue.pente * r;
    const regard = [Math.cos(cap) * Math.cos(pente), Math.sin(cap) * Math.cos(pente), -Math.sin(pente)];
    const droite = [Math.sin(cap), -Math.cos(cap), 0];
    const haut = [droite[1] * regard[2] - droite[2] * regard[1], droite[2] * regard[0] - droite[0] * regard[2], droite[0] * regard[1] - droite[1] * regard[0]];
    const [cx, cy] = vue.centre, [L, H] = vue.ecran, k = vue.echelle, [ox, oy] = vue.decalage || [0, 0];
    const pt = (d, w) => d[0] * w[0] + d[1] * w[1] + d[2] * w[2];
    const ecran = (P) => { const d = [P[0] - cx, P[1] - cy, P[2]]; return [arrondi(L / 2 + ox + k * pt(d, droite), 1), arrondi(H / 2 + oy - k * pt(d, haut), 1)]; };
    const profondeur = (P) => pt([P[0] - cx, P[1] - cy, P[2]], regard);
    const lumiere = [-0.45, -0.6, 0.66];
    const faces = [];
    const face = (P3, sorte, extra = {}) => {
      const n = (() => { const [A, B, C2] = P3, e1 = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], e2 = [C2[0] - A[0], C2[1] - A[1], C2[2] - A[2]];
        const m = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]; const l = Math.hypot(...m) || 1; return m.map((x) => x / l); })();
      if (sorte === "mur" && pt(n, regard) > 0) return; // face tournée vers l'arrière : cachée
      const clair = arrondi(0.62 + 0.38 * Math.abs(pt(n, lumiere)), 3);
      const z = P3.reduce((s, P) => s + profondeur(P), 0) / P3.length;
      faces.push({ sorte, points: P3.map(ecran), clair, z, ...extra });
    };
    for (const p of lg.pieces || []) {
      if (!Array.isArray(p.contour) || p.contour.length < 3) continue;
      const sol = surfacePolygone(p.contour) >= 0 ? p.contour : p.contour.slice().reverse();
      faces.push({ sorte: "sol", points: sol.map((q) => ecran([q[0], q[1], 0])), clair: 1, z: Infinity, piece: p.id });
    }
    const ouvertures = lg.ouvertures || [];
    for (const m of lg.murs || []) {
      const { l, d, n } = axes(m);
      if (!(l > 1e-6)) continue;
      const e = (m.epaisseur || 0.1) / 2;
      const boite = (t0, t1, z0, z1) => { // un morceau de mur plein : ses quatre côtés et son dessus
        if (t1 - t0 < 1e-3 || z1 - z0 < 1e-3) return;
        const c = (t, s) => [m.debut[0] + d[0] * t + n[0] * e * s, m.debut[1] + d[1] * t + n[1] * e * s];
        const [a0, a1, b1, b0] = [c(t0, -1), c(t1, -1), c(t1, 1), c(t0, 1)];
        const q = (A, B) => [[A[0], A[1], z0], [B[0], B[1], z0], [B[0], B[1], z1], [A[0], A[1], z1]];
        face(q(a0, a1), "mur"); face(q(a1, b1), "mur"); face(q(b1, b0), "mur"); face(q(b0, a0), "mur");
        if (z1 >= hsp - 1e-6) face([[a0[0], a0[1], z1], [a1[0], a1[1], z1], [b1[0], b1[1], z1], [b0[0], b0[1], z1]], "dessus");
      };
      const trous = ouvertures.filter((o) => o.mur === m.id && o.largeur > 0)
        .map((o) => ({ o, t0: Math.max(0, o.position), t1: Math.min(l, o.position + o.largeur) })).sort((x, y) => x.t0 - y.t0);
      let t = 0;
      for (const { o, t0, t1 } of trous) {
        boite(t, t0, 0, hsp);
        const bas = o.allege || 0, dessus = Math.min(hsp, bas + (o.hauteur || 2.1));
        boite(t0, t1, 0, bas);
        boite(t0, t1, dessus, hsp);
        if (o.type !== "porte") { // la vitre, au milieu de l'épaisseur
          const g = [m.debut[0] + d[0] * t0, m.debut[1] + d[1] * t0], h = [m.debut[0] + d[0] * t1, m.debut[1] + d[1] * t1];
          const z = [[g[0], g[1], bas], [h[0], h[1], bas], [h[0], h[1], dessus], [g[0], g[1], dessus]];
          faces.push({ sorte: "vitre", points: z.map(ecran), clair: 1, z: z.reduce((s, P) => s + profondeur(P), 0) / 4 });
        }
        t = Math.max(t, t1);
      }
      boite(t, l, 0, hsp);
    }
    faces.sort((x, y) => (y.z === Infinity) - (x.z === Infinity) || y.z - x.z);
    return faces.map(({ z, ...f }) => f);
  }

  /** La vue de la maquette qui montre tout le logement dans un écran de [l, h] pixels. */
  function vueDeLaMaquette(lg, ecran, cap = 90, pente = 52) {
    const pts = (lg.murs || []).flatMap((m) => [m.debut, m.fin]);
    if (!pts.length) return { cap, pente, echelle: 40, centre: [0, 0], ecran };
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
    const centre = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
    const essai = { cap, pente, echelle: 1000, centre, ecran: [0, 0] }; // grand, pour que l'arrondi au dixième de pixel ne compte pas
    const coins = maquette3D(lg, essai).flatMap((f) => f.points.map((q) => [q[0] / 1000, q[1] / 1000]));
    const x0 = Math.min(...coins.map((q) => q[0])), x1 = Math.max(...coins.map((q) => q[0]));
    const y0 = Math.min(...coins.map((q) => q[1])), y1 = Math.max(...coins.map((q) => q[1]));
    const echelle = arrondi(0.86 * Math.min(ecran[0] / ((x1 - x0) || 1), ecran[1] / ((y1 - y0) || 1)), 3);
    return { cap, pente, echelle, centre, ecran, decalage: [arrondi(-echelle * (x0 + x1) / 2, 1), arrondi(-echelle * (y0 + y1) / 2, 1)] }; // le logement au milieu
  }

  /** UN POINT DU LOGEMENT VU PAR L'APPAREIL (8/12/2026) : [u, v] en pixels de l'image, ou null s'il est derrière l'appareil.
   *  Même projection que regardDeLAppareil, sans arrondi (pour le calcul de l'appareil d'après les coins posés). */
  function projeter(a, P) {
    const r = Math.PI / 180, c = Math.cos(a.cap * r), s = Math.sin(a.cap * r), ct = Math.cos(a.tangage * r), st = Math.sin(a.tangage * r);
    const vue = [c * ct, s * ct, st], droite = [s, -c, 0];
    const haut = [droite[1] * vue[2], -droite[0] * vue[2], droite[0] * vue[1] - droite[1] * vue[0]];
    const d = [P[0] - a.x, P[1] - a.y, P[2] - a.z];
    const pt = (w) => d[0] * w[0] + d[1] * w[1] + d[2] * w[2];
    const Z = pt(vue);
    if (Z < PRES_APPAREIL) return null;
    return [a.u0 + (a.f * pt(droite)) / Z, a.v0 - (a.f * pt(haut)) / Z];
  }

  /** LES COINS DE LA PIÈCE PEINTE QU'ON PEUT ATTRAPER SUR LA PHOTO (8/12/2026, NT : « peu importe où je place la caméra, la
   *  pièce […] est fondamentalement plus petite ») : chaque coin du contour de la pièce, au sol et au plafond, et les quatre
   *  coins de chaque porte ou fenêtre, s'ils sont devant l'appareil et dans l'image (ou tout près du bord).
   *  Rend [{P: [x, y, z] (m), uv: [u, v] (pixels), sorte: "sol" | "plafond" | "ouverture"}]. */
  function coinsPeints(lg, appareil, largeur, hauteur) {
    const R = regardDeLAppareil(lg, appareil, largeur, hauteur);
    if (!R) return [];
    const marge = 0.03 * largeur, coins = [];
    const ajouter = (P, sorte) => {
      const uv = projeter(R.a, P);
      if (!uv || uv[0] < -marge || uv[0] > largeur + marge || uv[1] < -marge || uv[1] > hauteur + marge) return;
      if (R.repere(P)[2] < 0.3) return; // trop près de l'appareil : un coin pareil ne se pose pas
      coins.push({ P: P.map((x) => arrondi(x, 3)), uv: uv.map((x) => arrondi(x, 1)), sorte });
    };
    for (const p of R.piece.contour) { ajouter([p[0], p[1], 0], "sol"); ajouter([p[0], p[1], R.hsp], "plafond"); }
    for (const { ov, g, h } of ouverturesVues(lg, R.a, R.piece)) {
      const bas = ov.allege || 0, dessus = Math.min(R.hsp, bas + (ov.hauteur || 2.1));
      for (const q of [g, h]) for (const z of [bas, dessus]) if (z > 0.02 && z < R.hsp - 0.02) ajouter([q[0], q[1], z], "ouverture");
    }
    return coins;
  }

  /** L'APPAREIL D'APRÈS LES COINS POSÉS SUR LA PHOTO (8/12/2026). `epingles` = [{P: [x, y, z] (m), uv: [u, v] (pixels)}] :
   *  des points du logement et l'endroit de la photo où ils sont vraiment. On cherche l'appareil complet (place x, y, hauteur
   *  z, cap, tangage, zoom f) qui les y pose au mieux, sans s'éloigner sans raison de `depart` (l'appareil avant les coins) :
   *  avec un ou deux coins, ce qui bouge le moins possible ; avec trois ou quatre, tout se règle. u0, v0 (le centre de
   *  l'image) ne bougent pas. Moindres carrés pondérés (Levenberg-Marquardt, dérivées par petits écarts). Rend l'appareil
   *  {x, y, z, cap, tangage, f, u0, v0} et l'écart moyen restant en pixels : {appareil, ecart}. */
  function calerSurEpingles(depart, epingles, largeur, hauteur, hsp = 2.5) {
    const a0 = { ...appareilParDefaut(largeur, hauteur), ...depart };
    const sigmaPx = Math.max(1.5, 0.005 * largeur);
    const vers = (p) => ({ ...a0, x: p[0], y: p[1], z: p[2], cap: p[3], tangage: p[4], f: Math.exp(p[5]) });
    const p0 = [a0.x, a0.y, a0.z, a0.cap, a0.tangage, Math.log(a0.f)];
    // ce qu'on accepte de bouger sans raison : m, m, m, degrés, degrés, zoom (log). La place a déjà été montrée sur le plan :
    // c'est surtout le zoom, la hauteur et l'inclinaison, que le plan ne montre pas, qui se règlent ici.
    const sigmas = [0.4, 0.4, 0.3, 15, 8, 0.4];
    const ecartCap = (c) => ((((c - a0.cap) % 360) + 540) % 360) - 180;
    const residus = (p) => {
      const a = vers(p), r = [];
      for (const e of epingles) {
        const uv = projeter(a, e.P);
        if (!uv) { r.push(50, 50); continue; } // derrière l'appareil : très mauvais, mais fini
        r.push((uv[0] - e.uv[0]) / sigmaPx, (uv[1] - e.uv[1]) / sigmaPx);
      }
      r.push((p[0] - p0[0]) / sigmas[0], (p[1] - p0[1]) / sigmas[1], (p[2] - p0[2]) / sigmas[2], ecartCap(p[3]) / sigmas[3],
        (p[4] - p0[4]) / sigmas[4], (p[5] - p0[5]) / sigmas[5]);
      return r;
    };
    const somme = (r) => r.reduce((s, x) => s + x * x, 0);
    const borner = (p) => [p[0], p[1], Math.min(hsp - 0.1, Math.max(0.3, p[2])), p[3], Math.min(50, Math.max(-50, p[4])),
      Math.min(Math.log(3 * largeur), Math.max(Math.log(0.2 * largeur), p[5]))];
    let p = p0.slice(), r = residus(p), cout = somme(r), lambda = 1e-2;
    const pas = [1e-4, 1e-4, 1e-4, 1e-3, 1e-3, 1e-5];
    for (let iter = 0; iter < 60; iter++) {
      const J = pas.map((h, k) => { const q = p.slice(); q[k] += h; return residus(q).map((x, i) => (x - r[i]) / h); }); // J[k][i]
      const n = p.length, A = [...Array(n)].map(() => Array(n).fill(0)), g = Array(n).fill(0);
      for (let i = 0; i < r.length; i++) for (let k = 0; k < n; k++) {
        g[k] += J[k][i] * r[i];
        for (let l = 0; l < n; l++) A[k][l] += J[k][i] * J[l][i];
      }
      let mieux = false;
      for (let essai = 0; essai < 8 && !mieux; essai++) {
        const M = A.map((ligne, k) => ligne.map((x, l) => x + (k === l ? lambda * (A[k][k] + 1e-9) : 0)));
        const d = resoudreLineaire(M, g.map((x) => -x));
        if (!d) { lambda *= 10; continue; }
        const q = borner(p.map((x, k) => x + d[k])), rq = residus(q), cq = somme(rq);
        if (cq < cout) { p = q; r = rq; mieux = cout - cq > 1e-9 * cout; cout = cq; lambda = Math.max(1e-6, lambda / 3); if (!mieux) break; }
        else lambda *= 10;
      }
      if (!mieux) break;
    }
    const a = vers(p);
    a.cap = arrondi(((a.cap % 360) + 540) % 360 - 180, 2);
    const ecarts = epingles.map((e) => { const uv = projeter(a, e.P); return uv ? Math.hypot(uv[0] - e.uv[0], uv[1] - e.uv[1]) : Infinity; });
    const appareil = { x: arrondi(a.x, 3), y: arrondi(a.y, 3), z: arrondi(a.z, 3), cap: a.cap, tangage: arrondi(a.tangage, 2),
      f: arrondi(a.f, 2), u0: a.u0, v0: a.v0 };
    return { appareil, ecart: ecarts.length ? arrondi(ecarts.reduce((s, x) => s + x, 0) / ecarts.length, 1) : 0 };
  }

  /** Le zoom d'un appareil dit en clair : l'angle de vue de gauche à droite (degrés) pour un zoom f (pixels) et une image
   *  large de `largeur` pixels, et l'inverse. Grand angle ≈ 100°, serré ≈ 45°. */
  const angleDeVue = (f, largeur) => (2 * Math.atan(largeur / (2 * f)) * 180) / Math.PI;
  const zoomPourAngle = (angle, largeur) => largeur / (2 * Math.tan((angle * Math.PI) / 360));

  /** Un petit système linéaire M x = b (élimination de Gauss avec pivot) ; null s'il n'a pas de solution. */
  function resoudreLineaire(M, b) {
    const n = b.length, A = M.map((l, i) => [...l, b[i]]);
    for (let c = 0; c < n; c++) {
      let piv = c;
      for (let i = c + 1; i < n; i++) if (Math.abs(A[i][c]) > Math.abs(A[piv][c])) piv = i;
      if (Math.abs(A[piv][c]) < 1e-12) return null;
      [A[c], A[piv]] = [A[piv], A[c]];
      for (let i = c + 1; i < n; i++) { const k = A[i][c] / A[c][c]; for (let j = c; j <= n; j++) A[i][j] -= k * A[c][j]; }
    }
    const x = Array(n).fill(0);
    for (let i = n - 1; i >= 0; i--) { let s = A[i][n]; for (let j = i + 1; j < n; j++) s -= A[i][j] * x[j]; x[i] = s / A[i][i]; }
    return x;
  }

  function distanceAuSegment(m, p, q) {
    const u = [q[0] - p[0], q[1] - p[1]], l2 = u[0] * u[0] + u[1] * u[1] || 1;
    const t = Math.max(0, Math.min(1, ((m[0] - p[0]) * u[0] + (m[1] - p[1]) * u[1]) / l2));
    return Math.hypot(p[0] + u[0] * t - m[0], p[1] + u[1] * t - m[1]);
  }

  /** Ce que l'écran rend pour les photos : les endroits pointés, les photos passées (« je ne sais pas ») et celles qui
   *  restent sans réponse. Seules les photos des questions comptent ; une photo pointée n'est plus « passée ». */
  function reponsesPhotos(questions, endroits = {}, passees = [], pieces = {}) {
    const noms = (questions || []).map((q) => q.nom);
    const gardes = {}, choisies = {};
    for (const n of noms) if (Array.isArray(endroits[n]) && endroits[n].length >= 2) gardes[n] = endroits[n];
    // (8/12/2026) la pièce choisie d'un bouton quand Atelya hésite : une réponse à part entière
    for (const n of noms) if (typeof (pieces || {})[n] === "string" && pieces[n] && !(n in gardes)) choisies[n] = pieces[n];
    const laissees = noms.filter((n) => passees.includes(n) && !(n in gardes) && !(n in choisies));
    const sans = noms.filter((n) => !(n in gardes) && !(n in choisies) && !laissees.includes(n));
    // « endroit douteux » : la photo est déjà rangée ; sans réponse, elle garde la place proposée (elle n'est pas laissée de côté)
    const dEndroit = new Set((questions || []).filter((q) => q.sorte === "endroit").map((q) => q.nom));
    // « controle » (8/12/2026) : photo rangée seule par Atelya, montrée pour un coup d'œil ; sans réponse, elle garde sa place
    const aControler = new Set((questions || []).filter((q) => q.sorte === "controle").map((q) => q.nom));
    return { endroits: gardes, pieces: choisies, passees: laissees, sans_reponse: sans, sans_reponse_endroit: sans.filter((n) => dEndroit.has(n)),
      sans_reponse_controle: sans.filter((n) => aControler.has(n)) };
  }

  // ---------- Le plan, puis les photos : l'enchaînement ----------

  const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;

  /** Ce que l'écran montre pendant qu'Atelya range les photos sur le plan qui vient d'être vérifié, d'après ce qu'Atelya
   *  dit de son travail : s = {etape: "plan" | "calcul" | "questions" | "fini" | "erreur", total (photos du client),
   *  faites (photos déjà regardées), rangees, laissees (« je ne sais pas »), tour (1 = après le plan, 2 = après des
   *  réponses), detail, secondes, erreur, retour (où revenir après une erreur), photos: {questions}}.
   *  Rend {phase, titre, texte, part (0 à 1, ou null), questions}. */
  function suitePhotos(s) {
    s = s || {};
    const total = s.total || 0, rangees = s.rangees || 0, laissees = s.laissees || 0, tour = s.tour || 1;
    const questions = (s.photos && Array.isArray(s.photos.questions)) ? s.photos.questions : [];
    if (s.etape === "calcul") {
      return {
        phase: "calcul", questions: [],
        titre: "Atelya range vos photos",
        texte: tour > 1 ? "Il replace les photos avec vos réponses. Comptez environ une minute."
          : `Il cherche d'où ${total > 1 ? `est prise chacune des ${total} photos` : "est prise la photo"}, sur le plan que vous venez de vérifier. Comptez environ une minute.`,
        part: total ? Math.max(0, Math.min(1, (s.faites || 0) / total)) : null,
      };
    }
    if (s.etape === "questions" && questions.length) {
      const controles = questions.filter((q) => q.sorte === "controle").length; // rangées seules : un coup d'œil
      const vraies = questions.length - controles;
      if (!vraies) {
        return {
          phase: "questions", questions, part: null,
          titre: tour > 1 ? "Vos photos replacées" : pluriel(controles, "photo") + " à regarder",
          texte: tour > 1 ? "Atelya a replacé les photos corrigées. Regardez si leur place est bonne."
            : `Atelya a placé seul ${pluriel(rangees, "photo")} sur ${total}. Regardez si chaque place est bonne.`,
        };
      }
      return {
        phase: "questions", questions, part: null,
        titre: pluriel(vraies, "question") + " sur les photos",
        texte: `Atelya a placé seul ${pluriel(rangees, "photo")} sur ${total}. Il lui reste ${pluriel(vraies, "question")}`
          + (controles ? `, puis ${pluriel(controles, "photo")} à regarder.` : "."),
      };
    }
    if (s.etape === "fini" || s.etape === "questions") {
      const tout = rangees >= total;
      return {
        phase: "fini", questions: [], part: 1,
        titre: "C'est terminé",
        texte: (tour > 1 ? "Merci pour vos réponses. " : "Aucune question à vous poser. ")
          + (tout ? (total > 1 ? `Les ${total} photos sont rangées.` : "La photo est rangée.") : `${pluriel(rangees, "photo")} sur ${total} ${rangees > 1 ? "sont rangées" : "est rangée"}`
            + (laissees ? ` ; ${laissees > 1 ? `${laissees} sont laissées` : "1 est laissée"} de côté (« je ne sais pas »).` : ".")),
      };
    }
    if (s.etape === "erreur") {
      return { phase: "erreur", questions: [], part: null, titre: "Atelya n'a pas pu ranger les photos", texte: s.erreur || "Erreur inconnue.", retour: s.retour === "questions" ? "questions" : "plan" };
    }
    return { phase: "plan", questions: [], part: null, titre: "", texte: "" };
  }

  // ---------- Lecture du fichier ----------

  /** Vérifie la forme d'un fichier de vérification et renvoie la liste des problèmes (vide si tout va bien). */
  function verifierFichier(v) {
    const erreurs = [];
    if (!v || typeof v !== "object") return ["le fichier n'est pas un objet JSON"];
    if (v.schema !== VERSION_VERIFICATION) erreurs.push(`schéma attendu « ${VERSION_VERIFICATION} »`);
    try { matriceDuCalage(v.calage); } catch (e) { erreurs.push(e.message); }
    const lg = v.logement;
    if (!lg || lg.schema !== "logement/0.1") erreurs.push("logement absent ou pas au format logement/0.1");
    else if (!Array.isArray(lg.murs) || lg.murs.length === 0) erreurs.push("le logement n'a aucun mur");
    return erreurs;
  }

  const CalculsVerif = {
    VERSION_VERIFICATION,
    SEUIL_CONFIANCE,
    arrondi,
    matriceDuCalage,
    versPixel,
    longueur,
    polygoneMur,
    polygoneMurDessine,
    polygoneOuverture,
    surfacePolygone,
    centrePolygone,
    trouverDoutes,
    verifierFichier,
    endroitPointe,
    appareilParDefaut,
    squelettePhoto,
    vuePhoto,
    projeter,
    coinsPeints,
    angleDeVue,
    zoomPourAngle,
    calerSurEpingles,
    pointDeLaPhoto,
    maquette3D,
    vueDeLaMaquette,
    reponsesPhotos,
    suitePhotos,
    VERSION_RESULTAT,
    resultat,
    NOMS_PIECES,
    LARGEURS,
    deplacerMur,
    longueurMur,
    mettreAEchelle,
    ajouterMur,
    piecesDisparues,
    remettrePiece,
    ouvertureSansPerte,
    retracerMurs,
    ajouterOuverture,
    modifierOuverture,
    deplacerOuverture,
    etirerOuverture,
    bordsOuverture,
    sensPorte,
    inverserSens,
    arcPorte,
    morceauxLibres,
    fusionnerMursAlignes,
    apresMurs,
    deplacerCoinPiece,
    deplacerCotePiece,
    alertesPiece,
    ajouterLimite,
    supprimerLimite,
    limiteSous,
    oublierContourManuel,
    redresserMur,
    MEUBLES,
    TAILLES_MEUBLES,
    empreinteMeuble,
    meubleSous,
    deplacerMeuble,
    poigneeRotation,
    tournerMeuble,
    modifierMeuble,
    ajouterMeuble,
    redresserTousLesMurs,
    ecartDroit,
    poigneeEpaisseur,
    epaisseurDepuisPoignee,
    PRESQUE_DROIT_DEG,
    aimanterCoin,
    LARGEUR_MIN,
    modifierMur,
    renommerPiece,
    reglerPlinthes,
    CHOIX_PLINTHES,
    reglerCorniche,
    CHOIX_CORNICHE,
    reglerSol,
    SOLS,
    reglerPlacard,
    CHOIX_PLACARD,
    estPlacard,
    supprimer,
    confirmer,
    resoudre,
    appliquerAction,
    travail,
    reprendreTravail,
    fusionnerPieces,
    deplacerBout,
    accrocherBout,
    aimanterSurMur,
    couperMur,
    enleverMorceau,
    relierMurs,
    boutLePlusProche,
    piecesDepuisMurs,
    recalculerPieces,
    morceauxDePieces,
    pointsAVerifier,
    reglerPoint,
    inverse,
    dansPolygone,
    elementSous,
    murLePlusProche,
    aimanter,
    verifierCoherence,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = CalculsVerif;
  else racine.CalculsVerif = CalculsVerif;
})(this);
