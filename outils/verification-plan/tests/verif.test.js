// Tests des calculs de l'écran de vérification.
// Lancement (nécessite Node.js) : node --test outils/verification-plan/tests/verif.test.js
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../calculs-verif.js");

const proche = (a, b, tol = 1e-6) => assert.ok(Math.abs(a - b) <= tol, `${a} ≠ ${b}`);
const procheP = (p, q, tol = 1e-6) => { proche(p[0], q[0], tol); proche(p[1], q[1], tol); };
const copieJ = (x) => JSON.parse(JSON.stringify(x));

const murs = [
  { id: "M1", debut: [0, 0], fin: [4, 0], epaisseur: 0.2, statut: "estime", source: "atelya" },
  { id: "M2", debut: [4, 0], fin: [4, 3], epaisseur: 0.2, statut: "estime", source: "atelya" },
];
const fichier = (extra = {}) => ({
  schema: "verification/0.1",
  calage: { px_par_m: 100, origine_px: [210, 760] },
  logement: { schema: "logement/0.1", projet_id: "T", unites: "m", hauteur_sous_plafond: 2.5, murs, ouvertures: [], pieces: [] },
  ...extra,
});

test("calage simple : l'origine tombe sur son pixel, le nord monte sur l'image", () => {
  const m = C.matriceDuCalage({ px_par_m: 100, origine_px: [210, 760] });
  procheP(C.versPixel(m, [0, 0]), [210, 760]);
  procheP(C.versPixel(m, [8, 5.4]), [1010, 220]); // coin nord-est du cas test n°0
});

test("calage par matrice : une photo de biais (perspective) est prise en compte", () => {
  const m = C.matriceDuCalage({ matrice: [[100, 0, 10], [0, -100, 500], [0, 0.1, 1]] });
  procheP(C.versPixel(m, [0, 0]), [10, 500]);
  procheP(C.versPixel(m, [1, 1]), [110 / 1.1, 400 / 1.1]);
  assert.throws(() => C.matriceDuCalage({ matrice: [[1, 0], [0, 1]] }));
  assert.throws(() => C.matriceDuCalage({ px_par_m: 0, origine_px: [0, 0] }));
});

test("mur dessiné : rallongé d'une demi-épaisseur aux deux bouts pour fermer les angles", () => {
  const p = C.polygoneMur(murs[0]);
  procheP(p[0], [-0.1, -0.1]);
  procheP(p[2], [4.1, 0.1]);
});

test("ouverture dessinée : à sa place le long du mur", () => {
  const p = C.polygoneOuverture({ position: 1, largeur: 0.9 }, murs[1]);
  const ys = p.map((q) => q[1]);
  proche(Math.min(...ys), 1);
  proche(Math.max(...ys), 1.9);
});

test("surface et centre d'une pièce", () => {
  const c = [[0, 0], [4, 0], [4, 3], [0, 3]];
  proche(C.surfacePolygone(c), 12);
  procheP(C.centrePolygone(c), [2, 1.5]);
  const l = [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2], [0, 2]]; // une pièce en L
  proche(C.surfacePolygone(l), 3);
});

test("doutes : confiance basse, mur très court, porte étroite, doutes écrits par Atelya", () => {
  const v = fichier({ doutes: [{ zone_px: [0, 0, 10, 10], raison: "tache" }] });
  v.logement.murs = [...murs, { id: "M3", debut: [1, 1], fin: [1.2, 1], epaisseur: 0.1, statut: "estime", source: "atelya" }];
  v.logement.ouvertures = [{ id: "O1", type: "porte", mur: "M1", position: 1, largeur: 0.4, hauteur: 2, statut: "estime", source: "atelya" }];
  v.logement.pieces = [{ id: "p1", nom: "Bureau", contour: [[0, 0], [4, 0], [4, 3], [0, 3]], statut: "estime", source: "atelya", confiance: 0.55 }];
  const d = C.trouverDoutes(v);
  const ids = d.map((x) => x.element);
  assert.deepEqual(ids, [null, "p1", "M3", "O1"]);
  assert.match(d[1].raison, /55 %/);
});

test("doutes : rien à signaler quand Atelya est sûr de tout", () => {
  assert.deepEqual(C.trouverDoutes(fichier()), []);
});

test("fichier : les erreurs de forme sont expliquées", () => {
  assert.deepEqual(C.verifierFichier(fichier()), []);
  assert.equal(C.verifierFichier(fichier({ schema: "autre" })).length, 1);
  assert.equal(C.verifierFichier(fichier({ calage: {} })).length, 1);
  assert.ok(C.verifierFichier(null).length > 0);
});

test("l'exemple livré est un fichier valide, avec ses 4 doutes", () => {
  const v = require("../exemples/exemple-cas-test-00.verification.json");
  assert.deepEqual(C.verifierFichier(v), []);
  assert.equal(C.trouverDoutes(v).length, 4);
});

// ---------- Étape B : corrections ----------

const exemple = () => JSON.parse(JSON.stringify(require("../exemples/exemple-cas-test-00.verification.json")));
const mur = (v, id) => v.logement.murs.find((m) => m.id === id);

test("une correction ne touche jamais l'original (c'est ce qui permet « Annuler »)", () => {
  const v = exemple();
  const avant = JSON.stringify(v);
  C.renommerPiece(v, "chambre", "Chambre");
  C.deplacerMur(v, "C_sejour", [0.2, 0]);
  C.supprimer(v, "M_tache");
  assert.equal(JSON.stringify(v), avant);
});

test("plinthes choisies à l'écran : la pièce les garde, marquées « mesure » (vu par la personne)", () => {
  const v = exemple();
  const w = C.reglerPlinthes(v, "chambre", "aucune");
  const p = w.logement.pieces.find((x) => x.id === "chambre");
  assert.deepEqual(p.plinthes, { choix: "aucune", statut: "mesure", source: "verification", confiance: 1 });
  assert.ok(w.verifies.includes("chambre"));
  assert.equal(v.logement.pieces.find((x) => x.id === "chambre").plinthes, undefined); // l'original ne bouge pas
  assert.throws(() => C.reglerPlinthes(v, "chambre", "marbre"));
  assert.throws(() => C.reglerPlinthes(v, "inconnue", "bois"));
});

test("portes de placard choisies à l'écran ; un placard se reconnaît à son nom et à sa petite taille", () => {
  const v = exemple();
  const w = C.reglerPlacard(v, "chambre", "battantes");
  const p = w.logement.pieces.find((x) => x.id === "chambre");
  assert.deepEqual(p.placard, { choix: "battantes", statut: "mesure", source: "verification", confiance: 1 });
  assert.ok(C.estPlacard(p)); // un choix écrit suffit
  assert.throws(() => C.reglerPlacard(v, "chambre", "miroir"));
  const carre = (c) => [[0, 0], [c, 0], [c, c], [0, c]];
  assert.ok(C.estPlacard({ nom: "Placard 1", contour: carre(1) }));
  assert.ok(C.estPlacard({ nom: "Pièce 4 (rangement)", contour: carre(1) }));
  assert.ok(!C.estPlacard({ nom: "Dressing", contour: carre(3) })); // 9 m² : une vraie pièce
  assert.ok(!C.estPlacard({ nom: "Chambre", contour: carre(1) }));
});

test("sol choisi à l'écran ; un changement de nom oublie seulement ce qu'Atelya avait supposé", () => {
  const v = exemple();
  const w = C.reglerSol(v, "chambre", "tomettes");
  assert.deepEqual(w.logement.pieces.find((x) => x.id === "chambre").sol,
    { matiere: "tomettes", statut: "mesure", source: "verification", confiance: 1 });
  assert.throws(() => C.reglerSol(v, "chambre", "moquette"));
  const suppose = { matiere: "parquet_chene_lames", statut: "ajoute", source: "regle_par_defaut", confiance: 0.5 };
  v.logement.pieces.find((x) => x.id === "sejour").sol = suppose;
  const r = C.renommerPiece(C.reglerSol(v, "chambre", "tomettes"), "sejour", "Salle d'eau");
  assert.equal(r.logement.pieces.find((x) => x.id === "sejour").sol, undefined);
  const r2 = C.renommerPiece(C.reglerSol(v, "chambre", "tomettes"), "chambre", "Bureau");
  assert.equal(r2.logement.pieces.find((x) => x.id === "chambre").sol.matiere, "tomettes");
});

test("propositions en un clic : la porte oubliée est ajoutée et le doute disparaît", () => {
  let v = exemple();
  const d = C.trouverDoutes(v).find((x) => x.element === null);
  v = C.appliquerAction(v, d.propositions[0].action, d);
  const o = v.logement.ouvertures.find((x) => x.mur === "C_sdb");
  assert.equal(o.type, "porte");
  proche(o.position, 0.4, 1e-3);
  proche(o.largeur, 0.8, 1e-3);
  assert.equal(o.source, "verification");
  assert.ok(!C.trouverDoutes(v).some((x) => x.element === null));
});

test("renommer la pièce douteuse : elle sort des doutes, confiance 1, trace de la vérification", () => {
  let v = exemple();
  const d = C.trouverDoutes(v).find((x) => x.element === "chambre");
  assert.equal(d.propositions[0].libelle, "Chambre");
  v = C.appliquerAction(v, d.propositions[0].action, d);
  const p = v.logement.pieces.find((x) => x.id === "chambre");
  assert.equal(p.nom, "Chambre");
  assert.equal(p.confiance, 1);
  assert.equal(p.source, "atelya+verification");
  assert.ok(!C.trouverDoutes(v).some((x) => x.element === "chambre"));
});

test("tous les doutes de l'exemple se règlent en 4 clics, et le logement reste cohérent", () => {
  let v = exemple();
  for (let i = 0; i < 4; i++) {
    const d = C.trouverDoutes(v)[0];
    v = C.appliquerAction(v, d.propositions[0].action, d);
  }
  assert.deepEqual(C.trouverDoutes(v), []);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
});

test("déplacer une cloison : les murs et les pièces qui la touchent suivent", () => {
  const v = C.deplacerMur(exemple(), "C_sdb", [0.3, 0.05]); // la composante le long du mur est ignorée
  procheP(mur(v, "C_sdb").debut, [6.55, 0]);
  procheP(mur(v, "C_sdb").fin, [6.55, 2.1]);
  const sdb = v.logement.pieces.find((p) => p.id === "sdb");
  proche(C.surfacePolygone(sdb.contour), 1.4 * 2.1, 1e-6); // 1,70 → 1,40 m de large
  const entree = v.logement.pieces.find((p) => p.id === "entree");
  proche(C.surfacePolygone(entree.contour), 1.6 * 2.1, 1e-6);
  // Le mur sud (parallèle à rien ici, perpendiculaire) ne bouge pas : la cloison ne s'y accroche que par un bout.
  procheP(mur(v, "M_sud").debut, [-0.1, -0.1]);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
});

test("déplacer un mur dont un autre part : les portes de l'autre gardent leur place réelle", () => {
  // C_chambre part du mur C_sejour (x = 4,85) ; sa porte est à 0,30 m de son début.
  const v0 = exemple();
  const avant = v0.logement.ouvertures.find((o) => o.id === "P_chambre");
  const v = C.deplacerMur(v0, "C_sejour", [-0.25, 0]);
  const apres = v.logement.ouvertures.find((o) => o.id === "P_chambre");
  procheP(mur(v, "C_chambre").debut, [4.65, 2.15]);
  proche(apres.position, avant.position + 0.25, 1e-6);
});

test("corriger une cote : ce mur seulement, ou l'échelle de tout le plan", () => {
  const v1 = C.longueurMur(exemple(), "M_sud", 8.5);
  proche(C.longueur(mur(v1, "M_sud").debut, mur(v1, "M_sud").fin), 8.5, 1e-3);

  const v0 = exemple();
  const k = 8.2 / 8.0;
  const v2 = C.mettreAEchelle(v0, k);
  proche(C.longueur(mur(v2, "M_sud").debut, mur(v2, "M_sud").fin), 8.2 * k, 2e-3);
  const sej0 = v0.logement.pieces[0], sej2 = v2.logement.pieces[0];
  proche(C.surfacePolygone(sej2.contour), C.surfacePolygone(sej0.contour) * k * k, 1e-2);
  // Sur l'image, rien ne bouge : un coin du logement retombe sur le même pixel.
  const pt = mur(v0, "M_est").fin;
  procheP(C.versPixel(C.matriceDuCalage(v2.calage), mur(v2, "M_est").fin), C.versPixel(C.matriceDuCalage(v0.calage), pt), 0.5);
  assert.equal(v2.echelle.etat, "corrigee");
});

test("ajouter un mur et des ouvertures ; supprimer un mur emporte ses portes", () => {
  let v = C.ajouterMur(exemple(), [1, 1], [4, 1], 0.1);
  const id = v.logement.murs.at(-1).id;
  assert.equal(id, "M_v1");
  v = C.ajouterOuverture(v, id, "porte", 2.5);
  const o = v.logement.ouvertures.at(-1);
  proche(o.position, 2.5 - 0.83 / 2, 1e-3);
  assert.equal(o.hauteur, 2.04);
  v = C.ajouterOuverture(v, id, "fenetre", 0.1); // trop près du bout : elle est ramenée dans le mur
  assert.equal(v.logement.ouvertures.at(-1).position, 0);
  v = C.modifierOuverture(v, o.id, { type: "porte_fenetre" });
  assert.equal(v.logement.ouvertures.find((x) => x.id === o.id).hauteur, 2.15);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
  v = C.supprimer(v, id);
  assert.ok(!v.logement.ouvertures.some((x) => x.mur === id));
  assert.throws(() => C.supprimer(v, "inconnu"));
});

test("cohérence : une porte qui dépasse de son mur est signalée, comme dans moteur/logement.py", () => {
  const v = C.modifierOuverture(exemple(), "P_entree", { largeur: 5 });
  assert.match(C.verifierCoherence(v.logement)[0], /dépasse du mur M_sud/);
  assert.throws(() => C.renommerPiece(exemple(), "sejour", "  "));
});

test("viser : la souris trouve la porte, puis le mur, puis la pièce", () => {
  const lg = exemple().logement;
  assert.deepEqual(C.elementSous(lg, [5.65, -0.1], 0.05), { genre: "ouverture", id: "P_entree" });
  assert.deepEqual(C.elementSous(lg, [2, -0.1], 0.05), { genre: "mur", id: "M_sud" });
  assert.deepEqual(C.elementSous(lg, [2, 2], 0.05), { genre: "piece", id: "sejour" });
  const m = C.murLePlusProche(lg, [6.27, 0.8], 0.05);
  assert.equal(m.id, "C_sdb");
  proche(m.le_long, 0.8);
  const inv = C.inverse(C.matriceDuCalage(exemple().calage));
  procheP(C.versPixel(inv, [210, 760]), [0, 0]);
  procheP(C.aimanter(lg, [7.6, 2.3], [4.9, 2.15], 0.1), [7.6, 2.15]); // remis d'équerre
  procheP(C.aimanter(lg, [8.05, 2.2], [4.9, 2.15], 0.1), [8, 2.15]); // accroché au bout d'un mur
});

// ---------- Étape C : valider ----------

test("valider : le résultat contient le logement corrigé et le rapport", () => {
  let v = exemple();
  for (let i = 0; i < 4; i++) {
    const d = C.trouverDoutes(v)[0];
    v = C.appliquerAction(v, d.propositions[0].action, d);
  }
  const r = C.resultat(v, { quand: "2026-10-31T12:00:00Z", corrections: 4 });
  assert.equal(r.schema, "resultat-verification/0.1");
  assert.equal(r.statut, "valide");
  assert.equal(r.logement.schema, "logement/0.1");
  assert.equal(r.logement.pieces.find((p) => p.id === "chambre").nom, "Chambre");
  assert.equal(r.rapport.corrections, 4);
  assert.deepEqual(r.rapport.doutes_restants, []);
  // Le logement rendu ne garde que les champs du format logement/0.1 (rien de propre à l'écran).
  assert.deepEqual(Object.keys(r.logement).sort(), ["hauteur_sous_plafond", "murs", "ouvertures", "pieces", "projet_id", "schema", "unites"]);
});

test("valider : avec des doutes restants, c'est noté ; avec une incohérence, c'est refusé", () => {
  const r = C.resultat(exemple());
  assert.equal(r.statut, "valide_avec_doutes");
  assert.equal(r.rapport.doutes_restants.length, 4);
  const casse = C.modifierOuverture(exemple(), "P_entree", { largeur: 9 });
  assert.throws(() => C.resultat(casse), /pas encore cohérent/);
});

// ---------- Points à vérifier et pièces réunies ----------

const rectangle = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
const fichierPieces = (pieces, mursEnPlus = [], extra = {}) => fichier({
  echelle: { etat: "corrigee" },
  logement: { schema: "logement/0.1", projet_id: "T", unites: "m", hauteur_sous_plafond: 2.5, murs: [...murs, ...mursEnPlus], ouvertures: [], pieces },
  ...extra,
});

test("morceaux d'une pièce : sans mur entre eux, ils sont groupés ; avec un mur, non", () => {
  const pieces = [
    { id: "a", nom: "Chambre", contour: rectangle(0, 0, 2, 3) },
    { id: "b", nom: "Chambre 2", contour: rectangle(2, 0, 4, 3) },
  ];
  assert.deepEqual(C.morceauxDePieces(fichierPieces(pieces).logement), [["a", "b"]]);
  const cloison = { id: "C", debut: [2, 0], fin: [2, 3], epaisseur: 0.1, statut: "estime", source: "atelya" };
  const separees = [{ ...pieces[0], contour: rectangle(0, 0, 1.95, 3) }, { ...pieces[1], contour: rectangle(2.05, 0, 4, 3) }];
  assert.deepEqual(C.morceauxDePieces(fichierPieces(separees, [cloison]).logement), []);
});

test("réunir deux pièces : une seule reste, avec la bonne surface et le nom choisi", () => {
  const v = fichierPieces([
    { id: "a", nom: "Chambre", contour: rectangle(0, 0, 2, 3) },
    { id: "b", nom: "Séjour 2", contour: rectangle(2, 0, 4, 3) },
  ]);
  const w = C.fusionnerPieces(v, ["a", "b"], "Chambre 1");
  assert.equal(w.logement.pieces.length, 1);
  assert.equal(w.logement.pieces[0].nom, "Chambre 1");
  proche(C.surfacePolygone(w.logement.pieces[0].contour), 12, 0.3);
  assert.ok(w.logement.pieces[0].contour.length <= 6, `${w.logement.pieces[0].contour.length} coins`);
  assert.equal(v.logement.pieces.length, 2); // l'original n'est pas touché
  assert.deepEqual(C.verifierCoherence(w.logement), []);
});

test("réunir des morceaux en L garde la forme en L", () => {
  const v = fichierPieces([
    { id: "a", nom: "Cuisine", contour: rectangle(0, 0, 4, 2) },
    { id: "b", nom: "Coin", contour: rectangle(0, 2, 2, 4) },
  ]);
  const w = C.fusionnerPieces(v, ["a", "b"]);
  assert.equal(w.logement.pieces[0].nom, "Cuisine"); // sans nom donné : celui de la plus grande
  proche(C.surfacePolygone(w.logement.pieces[0].contour), 12, 0.3);
});

test("les doutes voisins sur des murs ne font qu'un point ; les légers sont réunis à la fin", () => {
  const ms = [0, 1, 2].map((i) => ({ id: `Z${i}`, debut: [10 + i * 0.5, 0], fin: [10.4 + i * 0.5, 0], epaisseur: 0.1, statut: "estime", source: "atelya" }));
  const v = fichierPieces([], ms, { doutes: [
    { element: "Z0", code: "carte", gravite: "fort", raison: "mur Z0 : hésite" },
    { element: "Z1", code: "carte", gravite: "fort", raison: "mur Z1 : hésite" },
    { element: "Z2", code: "carte", gravite: "fort", raison: "mur Z2 : hésite" },
    { element: "M1", code: "carte", gravite: "faible", raison: "mur M1 : hésite un peu" },
    { element: "M2", code: "carte", gravite: "faible", raison: "mur M2 : hésite un peu" },
  ] });
  const points = C.pointsAVerifier(v);
  assert.deepEqual(points.map((p) => p.genre), ["zone", "legers"]);
  assert.equal(points[0].elements.length, 3);
  assert.equal(points[1].elements.length, 2);
  assert.equal(C.trouverDoutes(v).length, 5); // les doutes eux-mêmes ne changent pas
});

test("régler un point le fait disparaître, et rien n'est perdu pour le rapport", () => {
  const v = fichierPieces([], [], { doutes: [
    { element: "M1", code: "carte", gravite: "fort", raison: "mur M1 : hésite" },
    { element: null, code: "zone_douteuse", gravite: "fort", raison: "zone", zone_px: [0, 0, 10, 10] },
  ] });
  let w = v;
  for (const point of C.pointsAVerifier(v)) w = C.reglerPoint(w, point, point.actions[0].action);
  assert.equal(C.pointsAVerifier(w).length, 0);
  assert.equal(C.resultat(w).statut, "valide");
  assert.equal(C.resultat(v).statut, "valide_avec_doutes");
});

test("échelle lue : on demande de contrôler une mesure ; une fois corrigée, plus de question", () => {
  const pieces = [{ id: "a", nom: "Séjour", contour: rectangle(0, 0, 5, 4) }];
  const lue = fichierPieces(pieces, [], { echelle: { etat: "lue", source: "cotes" } });
  const [point] = C.pointsAVerifier(lue);
  assert.equal(point.cle, "controle-echelle");
  assert.ok(point.texte.includes("fait 20,0 m² (au plus large, 5,00 m sur 4,00 m)"), point.texte); // la surface d'abord, comme sur le plan (9/12/2026)
  assert.equal(C.pointsAVerifier(C.reglerPoint(lue, point, point.actions[0].action)).length, 0);
  assert.equal(C.pointsAVerifier(C.mettreAEchelle(lue, 1.1)).length, 0);
  const absente = fichierPieces(pieces, [], { echelle: { etat: "a_verifier" } });
  assert.equal(C.pointsAVerifier(absente)[0].cle, "echelle");
});

test("plusieurs niveaux sur l'image : premier point, avant l'échelle, parties non lues entourées ; réglé, il disparaît", () => {
  const pieces = [{ id: "a", nom: "Séjour", contour: rectangle(0, 0, 5, 4) }];
  const doute = { element: null, code: "plusieurs_niveaux", gravite: "fort", zone_px: [900, 100, 300, 400],
    blocs_px: [[900, 100, 300, 400]], raison: "Cette image contient plusieurs niveaux ou logements : un seul a été lu. Vérifiez qu'aucun niveau ne manque." };
  const v = fichierPieces(pieces, [], { echelle: { etat: "a_verifier" }, doutes: [doute] });
  const points = C.pointsAVerifier(v);
  assert.equal(points[0].genre, "niveaux");
  assert.equal(points[1].cle, "echelle");
  assert.match(points[0].texte, /plusieurs niveaux ou logements/);
  assert.deepEqual(points[0].zone_px, [900, 100, 300, 400]);
  assert.deepEqual(points[0].zones_px, [[900, 100, 300, 400]]);
  assert.equal(points[0].elements.length, 0);
  assert.equal(points.filter((p) => p.genre === "niveaux").length, 1, "un seul point, pas aussi un point « À vérifier »");
  const w = C.reglerPoint(v, points[0], points[0].actions[0].action);
  assert.ok(!C.pointsAVerifier(w).some((p) => p.genre === "niveaux"));
  assert.ok(!C.pointsAVerifier(fichierPieces(pieces, [], { echelle: { etat: "a_verifier" } })).some((p) => p.genre === "niveaux"));
});

test("les textes ne montrent jamais les codes internes", () => {
  const pieces = [{ id: "chambre_1", nom: "Chambre", contour: rectangle(0, 0, 2, 2) }, { id: "chambre_2", nom: "Bureau", contour: rectangle(5, 5, 7, 7) }];
  const v = fichierPieces(pieces, [], { doutes: [{ element: "chambre_1", code: "chevauchement", gravite: "fort", raison: "les pièces chambre_1 et chambre_2 se chevauchent" }] });
  const [point] = C.pointsAVerifier(v);
  assert.ok(!/chambre_\d/.test(point.texte), point.texte);
  assert.match(point.texte, /« Chambre » et « Bureau »/);
});

// ---------- Retoucher les murs ----------

const logementCarre = () => {
  const mur = (id, debut, fin) => ({ id, debut, fin, epaisseur: 0.2, statut: "estime", source: "atelya" });
  return fichier({
    echelle: { etat: "corrigee" },
    logement: {
      schema: "logement/0.1", projet_id: "T", unites: "m", hauteur_sous_plafond: 2.5,
      murs: [mur("S", [0, 0], [6, 0]), mur("E", [6, 0], [6, 4]), mur("N", [6, 4], [0, 4]), mur("O", [0, 4], [0, 0]), mur("C", [3, 0], [3, 4])],
      ouvertures: [{ id: "P", type: "porte", mur: "S", position: 1, largeur: 0.8, hauteur: 2.04, allege: 0, statut: "estime", source: "atelya" }],
      pieces: [{ id: "a", nom: "Séjour", contour: rectangle(0.1, 0.1, 2.9, 3.9), statut: "estime", source: "atelya" }, { id: "b", nom: "Chambre", contour: rectangle(3.1, 0.1, 5.9, 3.9), statut: "estime", source: "atelya" }],
    },
  });
};
const murDe = (v, id) => v.logement.murs.find((m) => m.id === id);

test("rallonger un mur par son début : la porte garde sa vraie place", () => {
  const v = C.deplacerBout(logementCarre(), "S", "debut", [-1, 0]);
  assert.deepEqual(murDe(v, "S").debut, [-1, 0]);
  proche(v.logement.ouvertures[0].position, 2, 1e-3);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
  assert.throws(() => C.deplacerBout(logementCarre(), "S", "fin", [1.2, 0]), /porte ou une fenêtre/);
});

test("un bout de mur s'accroche : au bout voisin, puis au mur rencontré en allant tout droit, sinon reste droit", () => {
  const v = logementCarre();
  const lg = C.deplacerBout(v, "C", "fin", [3, 3]).logement; // la cloison s'arrête à 1 m du mur nord
  assert.deepEqual(C.accrocherBout(lg, "C", "fin", [3.05, 3.9], 0.3), { point: [3, 4], accroche: "mur" });
  assert.deepEqual(C.accrocherBout(lg, "S", "fin", [6.1, 0.1], 0.3), { point: [6, 0], accroche: "bout" });
  const libre = C.accrocherBout(lg, "C", "fin", [3.05, 3.3], 0.1);
  assert.equal(libre.accroche, null);
  assert.deepEqual(libre.point, [3, 3.3]);
});

test("couper un mur en deux : chaque porte suit son morceau ; on ne coupe pas à travers une porte", () => {
  const v = C.couperMur(logementCarre(), "S", 0.5);
  assert.equal(v.logement.murs.length, 6);
  const o = v.logement.ouvertures[0];
  assert.notEqual(o.mur, "S");
  proche(o.position, 0.5, 1e-3);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
  assert.throws(() => C.couperMur(logementCarre(), "S", 1.3), /porte ou une fenêtre/);
});

test("enlever un morceau de mur : deux morceaux restent, la porte du morceau part avec", () => {
  const v = C.enleverMorceau(logementCarre(), "S", 0.5, 2.5);
  assert.equal(v.logement.murs.length, 6);
  assert.equal(v.logement.ouvertures.length, 0);
  assert.deepEqual(murDe(v, "S").fin, [0.5, 0]);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
  const bout = C.enleverMorceau(logementCarre(), "N", 0, 2);
  assert.deepEqual(murDe(bout, "N").debut, [4, 4]);
  assert.equal(C.enleverMorceau(logementCarre(), "C", 0, 4).logement.murs.length, 4);
  assert.throws(() => C.enleverMorceau(logementCarre(), "S", 1.2, 3), /porte ou une fenêtre/);
});

test("relier deux bouts : en angle, ils se rejoignent ; alignés, un petit mur comble le trou", () => {
  const base = logementCarre();
  base.logement.murs = [{ ...murDe(base, "E"), debut: [6, 1], fin: [6, 4] }, { ...murDe(base, "S"), fin: [5, 0] }];
  base.logement.ouvertures = [];
  base.logement.pieces = [];
  const coin = C.relierMurs(base, "E", "debut", "S", "fin");
  assert.deepEqual(murDe(coin, "E").debut, [6, 0]);
  assert.deepEqual(murDe(coin, "S").fin, [6, 0]);
  const alignes = fichier({ logement: { ...base.logement, murs: [{ ...murDe(base, "S"), id: "A", debut: [0, 0], fin: [2, 0] }, { ...murDe(base, "S"), id: "B", debut: [3, 0], fin: [5, 0] }] } });
  const comble = C.relierMurs(alignes, "A", "fin", "B", "debut");
  assert.equal(comble.logement.murs.length, 3);
  assert.deepEqual(comble.logement.murs[2].debut, [2, 0]);
  assert.deepEqual(comble.logement.murs[2].fin, [3, 0]);
  assert.throws(() => C.relierMurs(base, "S", "debut", "S", "fin"), /deux murs différents/);
});

test("recalculer les pièces : deux espaces fermés, les noms sont gardés, les surfaces viennent des murs", () => {
  const v = C.recalculerPieces(logementCarre());
  assert.deepEqual(v.logement.pieces.map((p) => p.nom).sort(), ["Chambre", "Séjour"]);
  for (const p of v.logement.pieces) proche(C.surfacePolygone(p.contour), 2.8 * 3.8, 0.6);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
});

test("recalculer après avoir supprimé la cloison : une seule pièce, au nom de la plus grande", () => {
  const sans = C.supprimer(logementCarre(), "C");
  const r = C.piecesDepuisMurs(sans.logement);
  assert.equal(r.pieces.length, 1);
  assert.equal(r.reunies, 1);
  proche(C.surfacePolygone(r.pieces[0].contour), 5.8 * 3.8, 0.8);
});

test("recalculer avec un trou dans les murs : les pièces ouvertes ne sont pas perdues et sont signalées", () => {
  const troue = C.enleverMorceau(logementCarre(), "N", 1, 3); // trou dans le mur nord, côté chambre
  const r = C.piecesDepuisMurs(troue.logement);
  assert.deepEqual(r.ouvertes, ["Chambre"]);
  assert.equal(r.pieces.length, 2);
  assert.deepEqual(r.pieces.find((p) => p.nom === "Chambre").contour, rectangle(3.1, 0.1, 5.9, 3.9));
});

test("une nouvelle cloison dans une pièce : deux espaces, le second reçoit un identifiant libre", () => {
  const v = C.ajouterMur(logementCarre(), [0, 2], [3, 2], 0.1);
  const w = C.recalculerPieces(v);
  assert.equal(w.logement.pieces.length, 3);
  assert.equal(new Set(w.logement.pieces.map((p) => p.id)).size, 3);
  assert.deepEqual(C.verifierCoherence(w.logement), []);
});

test("couper au centimètre, avec arrêt sur le bord d'une porte et sur un mur qui arrive", () => {
  const lg = logementCarre().logement;
  assert.deepEqual(C.aimanterSurMur(lg, "S", 2.5271, 0.03), { t: 2.53, repere: false });
  assert.deepEqual(C.aimanterSurMur(lg, "S", 1.81, 0.03), { t: 1.8, repere: true }); // le bord de la porte
  assert.deepEqual(C.aimanterSurMur(lg, "S", 3.02, 0.03), { t: 3, repere: true }); // là où arrive la cloison
});

test("répondre non : le point de mesure propose de corriger, les points groupés se voient un par un", () => {
  const pieces = [{ id: "a", nom: "Séjour", contour: rectangle(0, 0, 5, 5.58) }];
  const [point] = C.pointsAVerifier(fichierPieces(pieces, [], { echelle: { etat: "lue" } }));
  assert.deepEqual(point.actions.map((a) => a.action.type), ["regler", "mesurer"]);
  assert.deepEqual({ ...point.mesure, surface: Math.round(point.mesure.surface * 10) / 10 }, { piece: "a", nom: "Séjour", x: 5, y: 5.58, surface: 27.9 });

  const ms = [0, 1, 2].map((i) => ({ id: `Z${i}`, debut: [10 + i * 0.5, 0], fin: [10.4 + i * 0.5, 0], epaisseur: 0.1, statut: "estime", source: "atelya" }));
  const v = fichierPieces([], ms, { doutes: ms.map((m) => ({ element: m.id, code: "carte", gravite: "fort", raison: `mur ${m.id} : hésite` })) });
  const groupe = C.pointsAVerifier(v);
  assert.equal(groupe.length, 1);
  assert.ok(groupe[0].actions.some((a) => a.action.type === "detail"));
  const detail = C.pointsAVerifier(v, { detail: groupe[0].doutes.map((d) => d.cle) });
  assert.equal(detail.length, 3);
  assert.ok(detail.every((x) => x.elements.length === 1 && x.zone_px));
  assert.ok(!/Z\d/.test(detail[0].texte), detail[0].texte);
});

test("une pièce non fermée : l'écran montre le trou et propose le mur qui le ferme", () => {
  const troue = C.enleverMorceau(logementCarre(), "N", 1, 3); // trou de 2 m dans le mur nord, côté chambre
  const [f] = C.piecesDepuisMurs(troue.logement).fuites;
  assert.equal(f.piece, "b");
  proche(f.a[1], 3.9, 0.01);
  assert.ok(f.longueur > 1.2 && f.longueur < 2.2, `${f.longueur}`);
  assert.ok(f.mur, "un mur proposé");
  const points = C.pointsAVerifier(troue, { fermeture: true });
  const point = points.find((x) => x.genre === "fuite");
  assert.equal(point.cle, "fuite|b");
  assert.equal(point.trait_m.length, 2);
  assert.ok(point.zone_px[2] > 0);
  assert.ok(!/\bb\b/.test(point.titre));
  assert.ok(!C.pointsAVerifier(troue).some((x) => x.genre === "fuite"), "seulement après un recalcul");
  const ferme = C.reglerPoint(troue, point, point.actions[0].action);
  assert.deepEqual(C.piecesDepuisMurs(ferme.logement).ouvertes, []);
  assert.deepEqual(C.verifierCoherence(ferme.logement), []);
  assert.ok(!C.pointsAVerifier(ferme, { fermeture: true }).some((x) => x.genre === "fuite"));
});

test("une pièce vraiment ouverte peut rester ouverte, et un nouvel espace est signalé", () => {
  const troue = C.enleverMorceau(logementCarre(), "N", 1, 3);
  const point = C.pointsAVerifier(troue, { fermeture: true }).find((x) => x.genre === "fuite");
  const garde = C.reglerPoint(troue, point, { type: "regler" });
  assert.ok(!C.pointsAVerifier(garde, { fermeture: true }).some((x) => x.genre === "fuite"));
  const cloison = C.recalculerPieces(C.ajouterMur(logementCarre(), [3, 2], [6, 2], 0.1));
  const noms = cloison.logement.pieces.map((x) => x.nom);
  assert.equal(noms.length, 3);
  assert.deepEqual(C.pointsAVerifier(cloison, { fermeture: true }).filter((x) => x.genre === "fuite"), []);
});

// ---------- Reprendre un travail ----------

test("reprendre un travail : tout revient, y compris ce qui a été vérifié et les doutes vus un par un", () => {
  const base = logementCarre();
  const corrige = C.confirmer(C.supprimer(base, "C"), "S");
  const t = C.travail(corrige, { detail: ["x"], fermeture: true, murs_calcules: "abc", quand: "2026-11-04" });
  const r = C.reprendreTravail(base, JSON.parse(JSON.stringify(t)));
  assert.deepEqual(r.v, corrige);
  assert.deepEqual(r.detail, ["x"]);
  assert.equal(r.fermeture, true);
  assert.equal(r.murs_calcules, "abc");
});

test("reprendre un logement.json enregistré : le calage et la correction d'échelle sont retrouvés", () => {
  const base = logementCarre();
  const corrige = C.supprimer(C.mettreAEchelle(base, 1.1), "C");
  const r = C.reprendreTravail(base, JSON.parse(JSON.stringify(corrige.logement)));
  assert.deepEqual(r.v.logement, corrige.logement);
  const a = C.matriceDuCalage(r.v.calage), b = C.matriceDuCalage(corrige.calage);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) proche(a[i][j], b[i][j], 1e-3);
  assert.equal(r.v.echelle.etat, "corrigee");
  const resultat = C.resultat(C.renommerPiece(base, "a", "Salon"));
  const r2 = C.reprendreTravail(base, resultat);
  assert.deepEqual(r2.v.verifies, ["a"].filter((id) => resultat.logement.pieces.find((x) => x.id === id).source.includes("verification")));
  assert.equal(r2.v.echelle.etat, "corrigee"); // celle de logementCarre, inchangée
});

test("reprendre : un fichier d'un autre plan ou sans rapport est refusé", () => {
  const base = logementCarre();
  const autre = JSON.parse(JSON.stringify(base.logement));
  autre.projet_id = "Autre";
  assert.throws(() => C.reprendreTravail(base, autre), /concerne le plan « Autre »/);
  assert.throws(() => C.reprendreTravail(base, { a: 1 }), /pas un travail/);
  assert.throws(() => C.reprendreTravail(base, C.travail({ ...base, logement: autre })), /concerne le plan/);
});

test("deux ouvertures l'une sur l'autre : incohérence pour le moteur, et un point qui propose d'en garder une", () => {
  const v = logementCarre();
  v.logement.ouvertures.push({ id: "F", type: "fenetre", mur: "S", position: 1.5, largeur: 1.0, hauteur: 1.2, allege: 0.9, statut: "estime", source: "atelya" });
  assert.ok(C.verifierCoherence(v.logement).some((e) => /chevauchent de 30 cm/.test(e)));
  const point = C.pointsAVerifier(v).find((p) => p.genre === "recouvrement");
  assert.deepEqual(point.elements, ["P", "F"]);
  assert.match(point.texte, /porte de 0,80 m et une fenêtre de 1,00 m/);
  const w = C.reglerPoint(v, point, point.actions[1].action); // garder la fenêtre
  assert.deepEqual(w.logement.ouvertures.map((o) => o.id), ["F"]);
  assert.deepEqual(C.verifierCoherence(w.logement), []);
  assert.ok(!C.pointsAVerifier(w).some((p) => p.genre === "recouvrement"));
});

// ---------- Portes et fenêtres malléables (10/11/2026) ----------
// Une pièce de 4 × 3 m : M1 au sud (0,0)→(4,0), M2 à l'est, M3 au nord, M4 à l'ouest ; un mur intérieur M5 s'appuie sur M1 à x = 2.
const salle = () => ({
  schema: "verification/0.1",
  calage: { px_par_m: 100, origine_px: [210, 760] },
  logement: {
    schema: "logement/0.1", projet_id: "T", unites: "m", hauteur_sous_plafond: 2.5,
    murs: [
      { id: "M1", debut: [0, 0], fin: [4, 0], epaisseur: 0.2, statut: "estime", source: "atelya" },
      { id: "M2", debut: [4, 0], fin: [4, 3], epaisseur: 0.2, statut: "estime", source: "atelya" },
      { id: "M3", debut: [4, 3], fin: [0, 3], epaisseur: 0.2, statut: "estime", source: "atelya" },
      { id: "M4", debut: [0, 3], fin: [0, 0], epaisseur: 0.2, statut: "estime", source: "atelya" },
      { id: "M5", debut: [2, 0], fin: [2, 3], epaisseur: 0.1, statut: "estime", source: "atelya" },
    ],
    ouvertures: [
      { id: "P1", type: "porte", mur: "M1", position: 0.5, largeur: 0.8, hauteur: 2.04, allege: 0, statut: "estime", source: "atelya" },
      { id: "F1", type: "fenetre", mur: "M3", position: 1.0, largeur: 1.0, hauteur: 1.25, allege: 0.95, statut: "estime", source: "atelya" },
    ],
    pieces: [],
  },
});

test("morceaux libres d'un mur : sans ses angles, sans l'appui d'un autre mur", () => {
  const lg = salle().logement;
  const libres = C.morceauxLibres(lg, lg.murs[0], "P1");
  assert.equal(libres.length, 2);
  procheP(libres[0], [0.1, 1.95]); // angle ouest (demi-épaisseur de M4) puis l'appui de M5 (5 cm de chaque côté)
  procheP(libres[1], [2.05, 3.9]);
});

test("glisser une porte : elle suit la souris le long du mur, sans déborder dans un angle", () => {
  let v = C.deplacerOuverture(salle(), "P1", [1.2, 0.05]);
  let p = v.logement.ouvertures.find((o) => o.id === "P1");
  proche(p.position, 0.8); // centrée sous la souris
  v = C.deplacerOuverture(salle(), "P1", [0.2, 0]);
  p = v.logement.ouvertures.find((o) => o.id === "P1");
  proche(p.position, 0.1); // calée contre l'angle, pas dedans
  v = C.deplacerOuverture(salle(), "P1", [1.9, 0]);
  p = v.logement.ouvertures.find((o) => o.id === "P1");
  proche(p.position + p.largeur, 1.95); // arrêtée contre le mur intérieur M5
  assert.equal(p.mur, "M1");
  assert.ok(v.verifies.includes("P1"));
});

test("aimant : un bord à moins de 8 cm d'un angle s'y colle", () => {
  const v = C.deplacerOuverture(salle(), "P1", [0.65, 0]); // bord à 0,25 m : loin de l'angle, pas d'aimant
  proche(v.logement.ouvertures[0].position, 0.25);
  const w = C.deplacerOuverture(salle(), "P1", [0.56, 0]); // bord à 0,16 m : à 6 cm de l'angle (0,1) → collé
  proche(w.logement.ouvertures[0].position, 0.1);
});

test("glisser une porte jusqu'à un autre mur : elle change de mur", () => {
  const v = C.deplacerOuverture(salle(), "P1", [4.0, 1.5], 0.3);
  const p = v.logement.ouvertures.find((o) => o.id === "P1");
  assert.equal(p.mur, "M2");
  proche(p.position, 1.1); // centrée à 1,5 m le long de M2
});

test("une porte ne passe pas sur une autre ouverture", () => {
  const v = C.deplacerOuverture(salle(), "P1", [1.5, 3.0], 0.3); // vers M3, sur la fenêtre F1 (de x = 3 à x = 2 le long de M3)
  const p = v.logement.ouvertures.find((o) => o.id === "P1");
  const f = v.logement.ouvertures.find((o) => o.id === "F1");
  assert.equal(p.mur, "M3");
  assert.ok(p.position + p.largeur <= f.position + 1e-6 || p.position >= f.position + f.largeur - 1e-6);
});

test("tirer un bord : la largeur change, l'autre bord ne bouge pas, jamais moins de 40 cm ni dans l'angle", () => {
  let v = C.etirerOuverture(salle(), "P1", 1, [1.6, 0]);
  let p = v.logement.ouvertures[0];
  proche(p.position, 0.5); proche(p.largeur, 1.1);
  v = C.etirerOuverture(salle(), "P1", 0, [-1, 0]);
  p = v.logement.ouvertures[0];
  proche(p.position, 0.1); proche(p.largeur, 1.2); // arrêté à l'angle
  v = C.etirerOuverture(salle(), "P1", 1, [0.6, 0]);
  proche(v.logement.ouvertures[0].largeur, C.LARGEUR_MIN);
});

test("le logement reste cohérent après les gestes", () => {
  let v = C.deplacerOuverture(salle(), "P1", [3, 0]);
  v = C.etirerOuverture(v, "P1", 0, [2.2, 0]);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
});

// ---------- Murs alignés qui se chevauchent, pièces recalculées seules (10/11/2026) ----------

test("deux murs alignés qui se chevauchent n'en font qu'un ; la porte de l'autre garde sa vraie place", () => {
  const v0 = salle();
  // M1 lu deux fois : un second morceau de 3 à 5 m, 3 cm plus haut, qui porte une fenêtre de 4 à 4,5 m
  v0.logement.murs.push({ id: "M1b", debut: [3, 0.03], fin: [5, 0.03], epaisseur: 0.2, statut: "estime", source: "atelya" });
  v0.logement.ouvertures.push({ id: "F2", type: "fenetre", mur: "M1b", position: 1.0, largeur: 0.5, hauteur: 1.25, allege: 0.95, statut: "estime", source: "atelya" });
  const v = C.fusionnerMursAlignes(v0);
  assert.equal(v.logement.murs.filter((m) => m.id.startsWith("M1")).length, 1);
  const m1 = v.logement.murs.find((m) => m.id === "M1");
  procheP(m1.debut, [0, 0]); procheP(m1.fin, [5, 0]);
  const f2 = v.logement.ouvertures.find((o) => o.id === "F2");
  assert.equal(f2.mur, "M1"); proche(f2.position, 4.0, 1e-3);
  proche(v.logement.ouvertures.find((o) => o.id === "P1").position, 0.5);
  assert.equal(v0.logement.murs.length, 6); // l'original n'est pas touché
});

test("deux murs alignés bout à bout, ou parallèles mais éloignés, ne sont pas fusionnés", () => {
  const v0 = salle();
  v0.logement.murs.push({ id: "M6", debut: [4, 0], fin: [6, 0], epaisseur: 0.2, statut: "estime", source: "atelya" }); // bout à bout
  v0.logement.murs.push({ id: "M7", debut: [0, 0.5], fin: [4, 0.5], epaisseur: 0.1, statut: "estime", source: "atelya" }); // 50 cm plus haut
  assert.equal(C.fusionnerMursAlignes(v0), v0);
});

test("après un changement de murs, les pièces sont recalculées seules et gardent leur nom", () => {
  const v0 = salle();
  v0.logement.pieces = [
    { id: "A", nom: "Chambre", contour: [[0.1, 0.1], [1.9, 0.1], [1.9, 2.9], [0.1, 2.9]], statut: "estime", source: "atelya", sol: { matiere: "chene_naturel_photo", statut: "ajoute", source: "t" } },
    { id: "B", nom: "Bureau", contour: [[3, 1], [3.5, 1], [3.5, 1.5], [3, 1.5]], statut: "estime", source: "atelya" }, // zone coloriée mal placée
  ];
  const r = C.apresMurs(v0);
  const a = r.v.logement.pieces.find((p) => p.id === "A"), b = r.v.logement.pieces.find((p) => p.id === "B");
  proche(C.surfacePolygone(a.contour), 1.85 * 2.8, 0.05); // collée aux faces des murs
  proche(C.surfacePolygone(b.contour), 1.85 * 2.8, 0.05); // la zone mal placée remplit maintenant SA pièce
  assert.equal(a.sol.matiere, "chene_naturel_photo"); // ce qui avait été réglé est gardé
  assert.deepEqual(r.ouvertes, []);
});

// ---------- Pièces malléables et limites invisibles (10/11/2026) ----------
const sallePieces = () => {
  const v = salle();
  v.logement.pieces = [
    { id: "A", nom: "Chambre", contour: [[0.1, 0.1], [1.95, 0.1], [1.95, 2.9], [0.1, 2.9]], statut: "estime", source: "atelya" },
    { id: "B", nom: "Bureau", contour: [[2.05, 0.1], [3.9, 0.1], [3.9, 2.9], [2.05, 2.9]], statut: "estime", source: "atelya" },
  ];
  return v;
};

test("tirer un coin de pièce : il se colle dans l'angle des faces des murs", () => {
  const v = C.deplacerCoinPiece(sallePieces(), "A", 2, [1.88, 2.84], 0.15);
  procheP(v.logement.pieces[0].contour[2], [1.95, 2.9]);
  assert.ok(v.contours_manuels.includes("A"));
});

test("pousser un côté de pièce : il reste parallèle et se colle à la face d'un mur", () => {
  const v0 = sallePieces();
  v0.logement.pieces[0].contour = [[0.1, 0.1], [1.5, 0.1], [1.5, 2.9], [0.1, 2.9]]; // côté est trop court de 45 cm
  const v = C.deplacerCotePiece(v0, "A", 1, [1.9, 1.5], 0.15);
  const c = v.logement.pieces[0].contour;
  proche(c[1][0], 1.95); proche(c[2][0], 1.95); proche(c[1][1], 0.1); proche(c[2][1], 2.9);
});

test("alertes : une pièce qui passe à travers un mur ou chevauche une autre est signalée", () => {
  const v0 = sallePieces();
  v0.logement.pieces[0].contour = [[0.1, 0.1], [3.0, 0.1], [3.0, 2.9], [0.1, 2.9]];
  const a = C.alertesPiece(v0.logement, "A");
  assert.ok(a.some((x) => x.includes("à travers un mur")));
  assert.ok(a.some((x) => x.includes("Bureau")));
  assert.deepEqual(C.alertesPiece(sallePieces().logement, "A"), []);
});

test("un contour fait à la main est gardé quand les pièces se recalculent après un changement de mur", () => {
  let v = C.deplacerCoinPiece(sallePieces(), "A", 2, [1.5, 2.5], 0.01);
  const voulu = v.logement.pieces[0].contour.map((q) => q.slice());
  v = C.apresMurs(C.modifierMur(v, "M3", { epaisseur: 0.25 })).v;
  assert.deepEqual(v.logement.pieces.find((p) => p.id === "A").contour, voulu);
  v = C.oublierContourManuel(v, "A");
  proche(C.surfacePolygone(v.logement.pieces.find((p) => p.id === "A").contour), 1.85 * 2.775, 0.2); // calcul sur grille : quelques cm rognés
});

test("limite invisible : un espace ouvert devient deux pièces, sans aucun mur ajouté ; l'enlever les réunit", () => {
  const v0 = salle();
  v0.logement.murs = v0.logement.murs.filter((m) => m.id !== "M5"); // un seul espace de 4 × 3 m
  v0.logement.pieces = [{ id: "S", nom: "Séjour", contour: [[0.1, 0.1], [3.9, 0.1], [3.9, 2.9], [0.1, 2.9]], statut: "estime", source: "atelya" }];
  const v = C.ajouterLimite(v0, [2.5, 0.12], [2.5, 2.88], 0.15);
  assert.equal(v.logement.murs.length, 4);
  assert.equal(v.logement.pieces.length, 2);
  assert.ok(v.logement.pieces.some((p) => p.nom === "Séjour"));
  const total = v.logement.pieces.reduce((s, p) => s + C.surfacePolygone(p.contour), 0);
  proche(total, 3.8 * 2.8, 0.3); // la limite occupe une bande de 3 cm, et le calcul sur grille rogne un peu
  const w = C.supprimerLimite(v, 0);
  assert.equal(w.logement.pieces.length, 1);
});

// ---------- Murs : redresser, épaisseur (10/11/2026) ----------
test("rendre droit un mur qui penche de 1° : les murs accrochés suivent, un vrai biais est refusé", () => {
  const v0 = salle();
  v0.logement.murs[2].fin = [0, 3.07]; // M3 (4,3)→(0,3,07) : penche de ~1°
  v0.logement.murs[3].debut = [0, 3.07]; // M4 accroché à ce bout
  const v = C.redresserMur(v0, "M3");
  const m3 = v.logement.murs[2], m4 = v.logement.murs[3];
  proche(m3.debut[1], m3.fin[1]);
  procheP(m4.debut, m3.fin);
  proche(C.ecartDroit(m3), 0);
  const v1 = salle();
  v1.logement.murs[2].fin = [0, 3.8]; // 11° : un vrai biais
  assert.throws(() => C.redresserMur(v1, "M3"));
  assert.equal(C.redresserTousLesMurs(v1), v1);
});

test("poignée d'épaisseur : deux fois la distance à l'axe, bornée de 3 à 80 cm", () => {
  const m = salle().logement.murs[0];
  procheP(C.poigneeEpaisseur(m), [2, 0.1]);
  proche(C.epaisseurDepuisPoignee(m, [2, 0.12]), 0.24);
  proche(C.epaisseurDepuisPoignee(m, [2, 2]), 0.8);
  proche(C.epaisseurDepuisPoignee(m, [2, 0.001]), 0.03);
});

// ---------- Meubles à l'écran (10/11/2026) ----------
const salleMeublee = () => {
  const v = sallePieces();
  v.logement.meubles = [
    { id: "lit1", categorie: "lit", piece: "A", position: [1.0, 1.5], face: 0, dimensions: [1.6, 2.05, 1.0], altitude: 0, statut: "estime", source: "repérage photos" },
    { id: "tapis1", categorie: "tapis", piece: "B", position: [3.0, 1.5], face: 0, dimensions: [1.4, 1.0, 0.02], altitude: 0, statut: "estime", source: "repérage photos" },
    { id: "chaise1", categorie: "chaise", piece: "B", position: [3.0, 1.5], face: 90, dimensions: [0.45, 0.5, 0.85], altitude: 0, statut: "estime", source: "repérage photos" },
  ];
  return v;
};

test("meubles : l'emprise suit la face ; la souris prend la chaise posée sur le tapis", () => {
  const lg = salleMeublee().logement;
  const e = C.empreinteMeuble(lg.meubles[0]); // face 0 : l'avant vers +x, la largeur (1,6) le long de y
  procheP(e[0], [1.0 - 1.025, 1.5 - 0.8]); // coin arrière droit (vu de face)
  assert.equal(C.elementSous(lg, [3.0, 1.5], 0.05).id, "chaise1");
  assert.equal(C.elementSous(lg, [3.4, 2.0], 0.05).id, "tapis1");
});

test("glisser un meuble : il se colle dos au mur, et change de pièce s'il y passe", () => {
  // le lit (avant vers +x) recule vers le mur ouest : son dos (à 1,025 m derrière son milieu) se colle à la face x = 0,1
  let v = C.deplacerMeuble(salleMeublee(), "lit1", [0.05, 0], 0.15);
  proche(v.logement.meubles[0].position[0], 0.1 + 1.025);
  v = C.deplacerMeuble(salleMeublee(), "chaise1", [-2.0, 0], 0.01);
  assert.equal(v.logement.meubles.find((m) => m.id === "chaise1").piece, "A");
  assert.equal(v.logement.meubles.find((m) => m.id === "chaise1").statut, "mesure");
});

test("tourner un meuble : crans de 15°, pile à l'angle droit à moins de 7°", () => {
  let v = C.tournerMeuble(salleMeublee(), "lit1", [1.1, 3.5]); // presque plein nord
  proche(v.logement.meubles[0].face, 90);
  v = C.tournerMeuble(salleMeublee(), "lit1", [2.0, 2.0]); // 26,6° → 30°
  proche(v.logement.meubles[0].face, 30);
});

test("modifier, ajouter, supprimer un meuble ; une pièce supprimée emporte ses meubles", () => {
  let v = C.modifierMeuble(salleMeublee(), "tapis1", { categorie: "canape", dimensions: [2.1, 0.9, 0.85] });
  assert.equal(v.logement.meubles[1].categorie, "canape");
  assert.throws(() => C.modifierMeuble(salleMeublee(), "lit1", { dimensions: [1.6, 2, 3.0] })); // dépasse le plafond
  v = C.ajouterMeuble(salleMeublee(), "table", [0.8, 0.8]);
  const t = v.logement.meubles[v.logement.meubles.length - 1];
  assert.equal(t.piece, "A"); assert.deepEqual(t.dimensions, [1.4, 0.8, 0.75]);
  assert.throws(() => C.ajouterMeuble(salleMeublee(), "table", [9, 9]));
  v = C.supprimer(v, t.id);
  assert.equal(v.logement.meubles.length, 3);
  v = C.supprimer(v, "B");
  assert.deepEqual(v.logement.meubles.map((m) => m.id), ["lit1"]);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
});

// ---------- Sens d'ouverture des portes (10/11/2026) ----------
test("sens d'une porte : par défaut gonds au début et ouverture à gauche ; inverser l'un ou l'autre", () => {
  const v0 = salle();
  let a = C.arcPorte(v0.logement, v0.logement.ouvertures[0]); // P1 sur M1 (0,0)→(4,0) : gauche = vers +y (dans la pièce)
  procheP(a.pivot, [0.5, 0.1]); procheP(a.ferme, [1.3, 0.1]); procheP(a.ouvert, [0.5, 0.9]);
  assert.equal(a.regle, false);
  let v = C.inverserSens(v0, "P1", "charniere");
  a = C.arcPorte(v.logement, v.logement.ouvertures[0]);
  procheP(a.pivot, [1.3, 0.1]);
  assert.deepEqual(v.logement.ouvertures[0].sens, { charniere: "fin", ouvre_vers: "gauche" });
  v = C.inverserSens(v, "P1", "ouvre_vers");
  a = C.arcPorte(v.logement, v.logement.ouvertures[0]);
  procheP(a.pivot, [1.3, -0.1]); procheP(a.ouvert, [1.3, -0.9]);
  assert.equal(a.regle, true);
});

test("sens par défaut : la porte s'ouvre vers la pièce, pas vers l'entrée ; une façade de placard n'a pas d'arc", () => {
  const v = sallePieces();
  v.logement.pieces[0].nom = "Entrée"; // A : x de 0,1 à 1,95 ; B « Bureau » : de 2,05 à 3,9
  v.logement.ouvertures.push({ id: "P2", type: "porte", mur: "M5", position: 1.0, largeur: 0.8, hauteur: 2.04, allege: 0, statut: "estime", source: "atelya" });
  // M5 (2,0)→(2,3) : sa gauche est vers −x (l'entrée), sa droite vers +x (le bureau) → s'ouvre à droite, vers le bureau
  assert.equal(C.sensPorte(v.logement.ouvertures[2], v.logement).ouvre_vers, "droite");
  const a = C.arcPorte(v.logement, v.logement.ouvertures[2]);
  assert.ok(a.ouvert[0] > 2.0);
  v.logement.ouvertures[2].largeur = 2.0;
  assert.equal(C.arcPorte(v.logement, v.logement.ouvertures[2]), null);
});

test("photo du client : on clique où se tenait le photographe, on tire vers ce qu'il regardait", () => {
  assert.deepEqual(C.endroitPointe([2, 3], [4, 3]), [2, 3, 0]);            // vers les x croissants
  assert.deepEqual(C.endroitPointe([2, 3], [2, 5]), [2, 3, 90]);           // vers le haut du plan
  assert.deepEqual(C.endroitPointe([2, 3], [1, 2]), [2, 3, -135]);
  assert.deepEqual(C.endroitPointe([2.12345, 3], [2.13, 3.01]), [2.123, 3]); // geste trop court : l'endroit, sans le sens
  assert.deepEqual(C.endroitPointe([0, 0], [0.3, 0], 0.5), [0, 0]);          // le seuil suit le zoom de l'écran
});

test("photos du client : ce que l'écran rend (endroits, « je ne sais pas », sans réponse)", () => {
  const questions = [{ nom: "photo-02" }, { nom: "photo-07" }, { nom: "photo-09" }];
  const r = C.reponsesPhotos(questions, { "photo-02": [7, 2, 90], "photo-99": [1, 1, 0], "photo-07": [3] }, ["photo-07", "photo-02", "photo-50"]);
  assert.deepEqual(r.endroits, { "photo-02": [7, 2, 90] });   // une photo qui n'est pas dans les questions ne sort pas
  assert.deepEqual(r.passees, ["photo-07"]);                   // une photo pointée n'est plus « passée »
  assert.deepEqual(r.sans_reponse, ["photo-09"]);
  assert.deepEqual(C.reponsesPhotos(null), { endroits: {}, pieces: {}, passees: [], sans_reponse: [], sans_reponse_endroit: [], sans_reponse_controle: [] });
});

test("photos du client : « endroit douteux », la photo sans réponse garde la place proposée", () => {
  const questions = [{ nom: "photo-10", sorte: "piece" }, { nom: "photo-08", sorte: "endroit" }, { nom: "photo-09", sorte: "endroit" }, { nom: "photo-12" }];
  const r = C.reponsesPhotos(questions, { "photo-09": [2, 6, 180] }, []);
  assert.deepEqual(r.sans_reponse, ["photo-10", "photo-08", "photo-12"]);
  assert.deepEqual(r.sans_reponse_endroit, ["photo-08"]);        // celle-ci n'est pas laissée de côté : Atelya garde sa place
  const s = C.suitePhotos({ etape: "questions", total: 15, rangees: 11, photos: { questions } });
  assert.equal(s.texte, "Atelya a placé seul 11 photos sur 15. Il lui reste 4 questions.");
});

test("le plan, puis les photos : ce que l'écran dit pendant qu'Atelya range les photos", () => {
  assert.equal(C.suitePhotos({ etape: "plan", total: 15 }).phase, "plan");
  assert.equal(C.suitePhotos(null).phase, "plan");
  const calcul = C.suitePhotos({ etape: "calcul", total: 15, faites: 6, tour: 1 });
  assert.equal(calcul.phase, "calcul");
  assert.equal(calcul.part, 0.4);
  assert.match(calcul.texte, /chacune des 15 photos, sur le plan que vous venez de vérifier/);
  assert.match(C.suitePhotos({ etape: "calcul", total: 15, faites: 99, tour: 2 }).texte, /avec vos réponses/);
  assert.equal(C.suitePhotos({ etape: "calcul", total: 15, faites: 99 }).part, 1);
  assert.equal(C.suitePhotos({ etape: "calcul" }).part, null);

  const questions = [{ nom: "photo-10" }, { nom: "photo-14" }];
  const q = C.suitePhotos({ etape: "questions", total: 15, rangees: 13, photos: { questions } });
  assert.equal(q.phase, "questions");
  assert.deepEqual(q.questions, questions);
  assert.match(q.texte, /placé seul 13 photos sur 15\. Il lui reste 2 questions/);
  assert.equal(C.suitePhotos({ etape: "questions", total: 2, rangees: 1, photos: { questions: [{ nom: "a" }] } }).texte, "Atelya a placé seul 1 photo sur 2. Il lui reste 1 question.");
});

test("le plan, puis les photos : la fin, avec ou sans question", () => {
  const sans = C.suitePhotos({ etape: "fini", total: 15, rangees: 15, tour: 1 });
  assert.equal(sans.phase, "fini");
  assert.equal(sans.texte, "Aucune question à vous poser. Les 15 photos sont rangées.");
  assert.equal(C.suitePhotos({ etape: "questions", total: 1, rangees: 1, photos: { questions: [] } }).texte, "Aucune question à vous poser. La photo est rangée.");
  assert.equal(C.suitePhotos({ etape: "fini", total: 15, rangees: 15, tour: 2 }).texte, "Merci pour vos réponses. Les 15 photos sont rangées.");
  assert.equal(C.suitePhotos({ etape: "fini", total: 15, rangees: 14, laissees: 1, tour: 2 }).texte,
    "Merci pour vos réponses. 14 photos sur 15 sont rangées ; 1 est laissée de côté (« je ne sais pas »).");
  assert.equal(C.suitePhotos({ etape: "fini", total: 15, rangees: 12, laissees: 3, tour: 2 }).texte,
    "Merci pour vos réponses. 12 photos sur 15 sont rangées ; 3 sont laissées de côté (« je ne sais pas »).");
  const e = C.suitePhotos({ etape: "erreur", erreur: "carte graphique occupée", retour: "questions" });
  assert.deepEqual([e.phase, e.texte, e.retour], ["erreur", "carte graphique occupée", "questions"]);
  assert.equal(C.suitePhotos({ etape: "erreur" }).retour, "plan");
});

test("photos du client : la pièce dessinée sur la photo, vue depuis la place choisie (8/12/2026)", () => {
  // une pièce de 4 × 3 m, 2,50 m sous plafond ; mur est (face intérieure en x = 4) percé d'une porte ; une autre pièce à côté
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "sejour_1", contour: [[0, 0], [4, 0], [4, 3], [0, 3]] }, { id: "chambre_1", contour: [[4.2, 0], [7, 0], [7, 3], [4.2, 3]] }],
    murs: [{ id: "M2", debut: [4.1, 0], fin: [4.1, 3], epaisseur: 0.2 }, { id: "M9", debut: [7.1, 0], fin: [7.1, 3], epaisseur: 0.2 }],
    ouvertures: [{ id: "P1", mur: "M2", type: "porte", position: 1, largeur: 1, allege: 0, hauteur: 2.1 },
      { id: "F9", mur: "M9", type: "fenetre", position: 1, largeur: 1, allege: 1, hauteur: 1.2 }],
  };
  const appareil = { x: 1, y: 1.5, z: 1.3, cap: 0, tangage: 0, f: 500, u0: 500, v0: 300 }; // regarde le mur est, de niveau
  const s = C.squelettePhoto(lg, appareil, 1000, 600);
  assert.equal(s.piece, "sejour_1");
  const sol = s.traits.filter((t) => t.sorte === "sol");
  // le pied du mur est, à 3 m devant l'appareil : de (750 ; 516,7) à (250 ; 516,7) — même calcul que moteur/camera_photo.py
  assert.ok(sol.some((t) => Math.abs(t.a[0] - 750) < 0.2 && Math.abs(t.a[1] - 516.7) < 0.2 && Math.abs(t.b[0] - 250) < 0.2 && Math.abs(t.b[1] - 516.7) < 0.2));
  const plafond = s.traits.filter((t) => t.sorte === "plafond");
  assert.ok(plafond.some((t) => Math.abs(t.a[1] - 100) < 0.2 && Math.abs(t.b[1] - 100) < 0.2));
  assert.equal(sol.length, 3);                                       // le mur ouest est DERRIÈRE l'appareil : pas dessiné
  assert.equal(s.traits.filter((t) => t.sorte === "ouverture").length, 4); // le cadre de la porte de CETTE pièce, pas la fenêtre d'à côté
  assert.ok(s.traits.every((t) => [...t.a, ...t.b].every(Number.isFinite)));
  // le geste tourne l'appareil vers le nord : le mur est sort de la vue, le mur nord y entre
  const nord = C.squelettePhoto(lg, { ...appareil, cap: 90 }, 1000, 600);
  assert.ok(!nord.traits.some((t) => t.sorte === "sol" && Math.abs(t.a[1] - 516.7) < 0.2 && Math.abs(t.b[1] - 516.7) < 0.2 && Math.abs(t.a[0] - 750) < 0.2));
  assert.ok(nord.traits.some((t) => t.sorte === "sol" && Math.abs(t.a[1] - t.b[1]) < 0.2 && Math.abs(t.a[1] - (300 + 500 * 1.3 / 1.5)) < 0.3));
  // sans appareil d'Atelya (photo non placée) : hauteur, zoom et centre supposés
  assert.deepEqual(C.appareilParDefaut(1000, 600), { z: 1.4, tangage: 0, f: 500, u0: 500, v0: 300 });
  assert.ok(C.squelettePhoto(lg, { x: 1, y: 1.5, cap: 0 }, 1000, 600).traits.length > 0);
  assert.ok(C.squelettePhoto(lg, { x: 1, y: 1.5, cap: 0, z: null, f: undefined }, 1000, 600).traits.length > 0);
  // un point hors de toute pièce : la pièce la plus proche ; pas de cap : rien
  assert.equal(C.squelettePhoto(lg, { x: 4.12, y: 1.5, cap: 0 }, 1000, 600).piece !== null, true);
  assert.deepEqual(C.squelettePhoto(lg, { x: 1, y: 1.5 }, 1000, 600), { piece: null, traits: [] });
  assert.deepEqual(C.squelettePhoto({ pieces: [] }, appareil, 1000, 600), { piece: null, traits: [] });
});

test("photos du client : les photos rangées seules, à contrôler d'un coup d'œil (8/12/2026)", () => {
  const questions = [{ nom: "photo-02", sorte: "piece" }, { nom: "photo-05", sorte: "controle" }, { nom: "photo-06", sorte: "controle" }];
  const r = C.reponsesPhotos(questions, { "photo-05": [1, 2, 3] }, []);
  assert.deepEqual(r.sans_reponse, ["photo-02", "photo-06"]);
  assert.deepEqual(r.sans_reponse_controle, ["photo-06"]);          // sans réponse, elle garde sa place
  const m = C.suitePhotos({ etape: "questions", total: 6, rangees: 5, photos: { questions } });
  assert.equal(m.titre, "1 question sur les photos");
  assert.equal(m.texte, "Atelya a placé seul 5 photos sur 6. Il lui reste 1 question, puis 2 photos à regarder.");
  const seules = C.suitePhotos({ etape: "questions", total: 4, rangees: 4, photos: { questions: [{ nom: "a", sorte: "controle" }, { nom: "b", sorte: "controle" }] } });
  assert.equal(seules.titre, "2 photos à regarder");
  assert.equal(seules.texte, "Atelya a placé seul 4 photos sur 4. Regardez si chaque place est bonne.");
  const apres = C.suitePhotos({ etape: "questions", total: 4, rangees: 4, tour: 2, photos: { questions: [{ nom: "a", sorte: "controle" }] } });
  assert.equal(apres.titre, "Vos photos replacées");
  assert.equal(apres.texte, "Atelya a replacé les photos corrigées. Regardez si leur place est bonne.");
});

test("photos du client : la pièce choisie d'un bouton quand Atelya hésite (8/12/2026)", () => {
  const questions = [{ nom: "photo-10", sorte: "piece" }, { nom: "photo-11", sorte: "piece" }, { nom: "photo-05", sorte: "controle" }];
  const r = C.reponsesPhotos(questions, {}, ["photo-10"], { "photo-10": "chambre_2", "photo-99": "sejour_1", "photo-11": "" });
  assert.deepEqual(r.pieces, { "photo-10": "chambre_2" });       // une pièce choisie n'est plus « passée » ; une pièce vide ne compte pas
  assert.deepEqual(r.passees, []);
  assert.deepEqual(r.sans_reponse, ["photo-11", "photo-05"]);
  const e = C.reponsesPhotos(questions, { "photo-10": [1, 2, 3] }, [], { "photo-10": "chambre_2" });
  assert.deepEqual([e.endroits, e.pieces], [{ "photo-10": [1, 2, 3] }, {}]); // un endroit pointé l'emporte sur la pièce
});

test("photos du client : ce que l'appareil voit de tout le logement, point par point (16/12/2026)", () => {
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "sejour_1", contour: [[0, 0], [4, 0], [4, 3], [0, 3]] }],
    murs: [{ id: "M2", debut: [4.1, 0], fin: [4.1, 3], epaisseur: 0.2 }],
    ouvertures: [{ id: "F1", mur: "M2", type: "fenetre", position: 1, largeur: 1, allege: 1, hauteur: 1.2 }],
  };
  const appareil = { x: 1, y: 1.5, z: 1.3, cap: 0, tangage: 0, f: 500, u0: 500, v0: 300 }; // regarde le mur est
  const v = C.vuePhoto(lg, appareil, 1000, 600, 10);
  assert.deepEqual([v.l, v.h, v.pas], [100, 60, 10]);
  const ici = (u, w) => v.sortes[Math.floor(w / 10) * v.l + Math.floor(u / 10)];
  assert.equal(ici(500, 300), "fenetre");                          // droit devant : la fenêtre, à sa place dans le mur
  assert.equal(ici(300, 300), "mur");                              // à côté : le mur
  assert.equal(ici(500, 560), "sol");
  assert.equal(ici(500, 20), "plafond");
  assert.ok(v.ids[Math.floor(300 / 10) * v.l + 50] === "F1" && v.ids[Math.floor(300 / 10) * v.l + 30] === null);
  assert.ok([...v.clair].every((c) => c >= 0 && c <= 1));
  assert.equal(C.vuePhoto(lg, { x: 1, y: 1.5 }, 1000, 600), null); // sans regard : rien
});

test("photos du client : un côté OUVERT n'est pas peint comme un mur, la pièce voisine se voit (16/12/2026)", () => {
  // NT, 16/12/2026 : « l'espace rendu n'est pas très bien fait ». Le séjour s'ouvre sur la cuisine sans cloison (x = 4) ;
  // le mur du fond de la cuisine (face en x = 7) a une porte ; la cuisine est surélevée d'une marche de 16 cm.
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "sejour_1", contour: [[0, 0], [4, 0], [4, 3], [0, 3]] }, { id: "cuisine_1", contour: [[4, 0], [7, 0], [7, 3], [4, 3]], niveau: 0.16 }],
    murs: [{ id: "M9", debut: [7.1, 0], fin: [7.1, 3], epaisseur: 0.2 }],
    ouvertures: [{ id: "P9", mur: "M9", type: "porte", position: 2, largeur: 0.8, allege: 0, hauteur: 2.04 }],
  };
  const appareil = { x: 1, y: 1.5, z: 1.3, cap: 0, tangage: 0, f: 500, u0: 500, v0: 300 };
  const mur = C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 300); // droit devant : le mur du fond de la cuisine, à 6 m
  assert.equal(mur.sorte, "mur");
  assert.ok(Math.abs(mur.point[0] - 7) < 1e-3, JSON.stringify(mur));
  assert.deepEqual(C.pointDeLaPhoto(lg, appareil, 1000, 600, 430, 350), { sorte: "ouverture", id: "P9", type: "porte" }); // sa porte
  const solHaut = C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 400); // le sol de la cuisine, à 16 cm : 5,7 m devant
  assert.equal(solHaut.sorte, "sol");
  assert.ok(Math.abs(solHaut.point[0] - (1 + 500 * (1.3 - 0.16) / 100)) < 1e-3, JSON.stringify(solHaut));
  const marche = C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 505); // la contremarche, en x = 4 (de 0 à 16 cm)
  assert.equal(marche.sorte, "mur");
  assert.ok(Math.abs(marche.point[0] - 4) < 1e-3 && marche.z > 0 && marche.z < 0.16, JSON.stringify(marche));
  assert.equal(C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 560).sorte, "sol"); // le sol du séjour, au pied de la marche
});

test("photos du client : ce qu'on touche sur la photo (une fenêtre, un mur, le sol) (8/12/2026)", () => {
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "sejour_1", contour: [[0, 0], [4, 0], [4, 3], [0, 3]] }],
    murs: [{ id: "M2", debut: [4.1, 0], fin: [4.1, 3], epaisseur: 0.2 }],
    ouvertures: [{ id: "F1", mur: "M2", type: "fenetre", position: 1, largeur: 1, allege: 1, hauteur: 1.2 }],
  };
  const appareil = { x: 1, y: 1.5, z: 1.3, cap: 0, tangage: 0, f: 500, u0: 500, v0: 300 }; // regarde le mur est (x = 4)
  assert.deepEqual(C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 300), { sorte: "ouverture", id: "F1", type: "fenetre" }); // droit devant : la fenêtre
  const mur = C.pointDeLaPhoto(lg, appareil, 1000, 600, 300, 300); // à gauche de la fenêtre : le mur, 1,20 m plus au nord
  assert.equal(mur.sorte, "mur");
  assert.ok(Math.abs(mur.point[0] - 4) < 1e-3 && Math.abs(mur.point[1] - 2.7) < 1e-3 && Math.abs(mur.z - 1.3) < 1e-3);
  const sol = C.pointDeLaPhoto(lg, appareil, 1000, 600, 500, 550); // vers le bas : le sol, 2,60 m devant l'appareil
  assert.equal(sol.sorte, "sol");
  assert.ok(Math.abs(sol.point[0] - 3.6) < 1e-3 && Math.abs(sol.point[1] - 1.5) < 1e-3);
  assert.equal(C.pointDeLaPhoto(lg, { x: 1, y: 1.5 }, 1000, 600, 500, 300), null);
});

test("la maquette 3D du logement : sols, murs percés, vitres, du plus loin au plus proche (8/12/2026)", () => {
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "p1", contour: [[0, 0], [4, 0], [4, 3], [0, 3]] }],
    murs: [{ id: "M1", debut: [0, 0], fin: [4, 0], epaisseur: 0.2 }, { id: "M2", debut: [4, 0], fin: [4, 3], epaisseur: 0.2 }],
    ouvertures: [{ id: "F1", mur: "M1", type: "fenetre", position: 1, largeur: 1, allege: 1, hauteur: 1.2 },
      { id: "P1", mur: "M2", type: "porte", position: 1, largeur: 0.9, allege: 0, hauteur: 2.1 }],
  };
  const vue = C.vueDeLaMaquette(lg, [800, 600]);
  assert.deepEqual(vue.centre, [2, 1.5]);
  const f = C.maquette3D(lg, vue);
  assert.equal(f[0].sorte, "sol");                                   // les sols d'abord, les murs ensuite
  assert.equal(f.filter((x) => x.sorte === "vitre").length, 1);       // la fenêtre a une vitre ; la porte, non
  assert.ok(f.filter((x) => x.sorte === "dessus").length >= 4);      // le dessus des murs pleins (et des linteaux)
  const xs = f.flatMap((x) => x.points.map((q) => q[0])), ys = f.flatMap((x) => x.points.map((q) => q[1]));
  assert.ok(Math.min(...xs) > 0 && Math.max(...xs) < 800 && Math.min(...ys) > 0 && Math.max(...ys) < 600); // tout tient dans l'écran
  assert.ok(Math.abs((Math.min(...ys) + Math.max(...ys)) / 2 - 300) < 1);                                  // et au milieu
  // vu d'au-dessus, un mur ne montre que son dessus : ses côtés verticaux sont vus par la tranche
  const dessus = C.maquette3D(lg, { ...vue, pente: 90 });
  assert.ok(dessus.filter((x) => x.sorte === "dessus").every((x) => x.points.every((q) => Number.isFinite(q[0]))));
});

test("photos du client : l'appareil retrouvé d'après les coins posés sur la photo, zoom compris (8/12/2026)", () => {
  const lg = {
    hauteur_sous_plafond: 2.5,
    pieces: [{ id: "sdb", contour: [[0, 0], [2.5, 0], [2.5, 2.5], [0, 2.5]] }],
    murs: [{ id: "M1", debut: [2.6, 0], fin: [2.6, 2.5], epaisseur: 0.2 }],
    ouvertures: [{ id: "F1", mur: "M1", type: "fenetre", position: 0.8, largeur: 1, allege: 1, hauteur: 1.2 }],
  };
  // le vrai appareil : à l'entrée de la salle de bains, assez serré (zoom 600 pour une image de 1000)
  const vrai = { x: 0.3, y: 0.4, z: 1.5, cap: 20, tangage: -6, f: 600, u0: 500, v0: 333 };
  const coins = C.coinsPeints(lg, vrai, 1000, 666);
  assert.ok(coins.length >= 6, `des coins visibles : ${coins.length}`);
  assert.ok(coins.every((c) => c.uv[0] > -40 && c.uv[0] < 1040));
  // Atelya s'est trompé : grand angle (zoom 450), un peu à côté, plus bas
  const atelya = { x: 0.5, y: 0.6, z: 1.2, cap: 28, tangage: 0, f: 450, u0: 500, v0: 333 };
  const epingles = coins.map((c) => ({ P: c.P, uv: c.uv }));
  const r = C.calerSurEpingles(atelya, epingles, 1000, 666, 2.5);
  assert.ok(r.ecart < 2, `les coins tombent sur la photo (écart ${r.ecart} px)`);
  // (coins presque tous sur un même mur : reculer ou zoomer se ressemblent ; le zoom se rapproche nettement du vrai)
  assert.ok(r.appareil.f > 530, `le zoom retrouvé : ${r.appareil.f}`);
  assert.ok(Math.hypot(r.appareil.x - 0.3, r.appareil.y - 0.4) < 0.2 && Math.abs(r.appareil.z - 1.5) < 0.1, JSON.stringify(r.appareil));
  // un seul coin : l'appareil bouge peu, mais ce coin vient se poser où on l'a mis
  const un = C.calerSurEpingles(atelya, [{ P: coins[0].P, uv: [coins[0].uv[0] + 40, coins[0].uv[1] - 20] }], 1000, 666, 2.5);
  assert.ok(un.ecart < 3);
  assert.ok(Math.hypot(un.appareil.x - 0.5, un.appareil.y - 0.6) < 0.5);
  // derrière l'appareil : pas de point
  assert.equal(C.projeter(vrai, [-2, -2, 1]), null);
});

test("photos du client : le zoom de la réglette (angle de vue en degrés ↔ f en pixels) (8/12/2026)", () => {
  assert.equal(Math.round(C.angleDeVue(500, 1000)), 90);
  assert.equal(Math.round(C.zoomPourAngle(90, 1000)), 500);
  for (const a of [35, 60, 100]) assert.ok(Math.abs(C.angleDeVue(C.zoomPourAngle(a, 1206), 1206) - a) < 1e-9);
});

test("retracer un mur : les angles cliqués remplacent les morceaux qui le longent, portes reposées (9/12/2026)", () => {
  const v0 = salle();
  const lg0 = v0.logement;
  // le mur du bas, en biais, lu en DEUX morceaux qui se chevauchent (comme la salle de bains d'app-004) ; la porte sur le premier
  lg0.murs[0] = { id: "Ma", debut: [0, 0], fin: [2.2, 0.42], epaisseur: 0.2, statut: "estime", source: "atelya" };
  lg0.murs.push({ id: "Mb", debut: [1.8, 0.3], fin: [4, 0.08], epaisseur: 0.2, statut: "estime", source: "atelya" });
  lg0.ouvertures[0].mur = "Ma";
  const v = C.retracerMurs(v0, [[0, 0], [2, 0.4], [4, 0]]);
  const ids = v.logement.murs.map((m) => m.id);
  assert.ok(!ids.includes("Ma") && !ids.includes("Mb"), "les deux morceaux lus sont partis");
  for (const id of ["M2", "M3", "M4", "M5"]) assert.ok(ids.includes(id), `${id} reste`);
  const neufs = v.logement.murs.filter((m) => m.source === "verification");
  assert.equal(neufs.length, 2);
  assert.ok(neufs.every((m) => m.epaisseur === 0.2), "l'épaisseur des murs remplacés");
  const p1 = v.logement.ouvertures.find((o) => o.id === "P1");
  assert.equal(p1.mur, neufs[0].id); // reposée sur le premier morceau, au même endroit
  proche(p1.position, 0.5 * Math.hypot(2, 0.4) / Math.hypot(2.2, 0.42), 0.06);
  assert.equal(p1.largeur, 0.8);
  assert.deepEqual(C.verifierCoherence(v.logement), []);
  C.apresMurs(v); // ne doit pas lever d'erreur
  // un tracé loin de tout mur : un mur ajouté, rien d'enlevé ; deux angles au moins
  assert.equal(C.retracerMurs(salle(), [[1, 1], [1, 2]]).logement.murs.length, 6);
  assert.throws(() => C.retracerMurs(salle(), [[1, 1]]));
});

test("le mur dessiné s'arrête à la face du mur qu'il touche ; un bout libre n'est pas rallongé (9/12/2026)", () => {
  const lg = { murs: [
    { id: "A", debut: [0, 0], fin: [4, 0], epaisseur: 0.3 }, // mur épais
    { id: "B", debut: [0, 0], fin: [0, 3], epaisseur: 0.1 }, // cloison fine, en angle avec A
  ] };
  const xs = C.polygoneMurDessine(lg, lg.murs[0]).map((q) => q[0]);
  assert.ok(Math.abs(Math.min(...xs) + 0.05) < 1e-9, "A s'arrête à la face extérieure de B (0,05), pas à 0,15");
  assert.ok(Math.abs(Math.max(...xs) - 4) < 1e-9, "le bout libre de A n'est pas rallongé");
  const ys = C.polygoneMurDessine(lg, lg.murs[1]).map((q) => q[1]);
  assert.ok(Math.abs(Math.min(...ys) + 0.15) < 1e-9, "B va jusqu'à la face extérieure de A");
});

test("une pièce lue qui disparaît : la question, puis « remettre la séparation » la rend (9/12/2026)", () => {
  const mur = (id, a, b) => ({ id, debut: a, fin: b, epaisseur: 0.1, statut: "estime", source: "atelya" });
  const boite = [mur("M1", [0, 0], [6, 0]), mur("M2", [6, 0], [6, 3]), mur("M3", [6, 3], [0, 3]), mur("M4", [0, 3], [0, 0])];
  const A = { id: "pA", nom: "Chambre", contour: [[0.05, 0.05], [2.95, 0.05], [2.95, 2.95], [0.05, 2.95]], statut: "estime", source: "atelya" };
  const B = { id: "pB", nom: "Bureau", contour: [[3.05, 0.05], [5.95, 0.05], [5.95, 2.95], [3.05, 2.95]], statut: "estime", source: "atelya" };
  const noms = (v) => v.logement.pieces.map((p) => p.nom).sort();
  for (const [quoi, avecMur] of [["cloison retirée", true], ["pièces ouvertes l'une sur l'autre, sans mur lu", false]]) {
    const lecture = fichier();
    lecture.logement = { ...lecture.logement, murs: [...boite, ...(avecMur ? [mur("M5", [3, 0], [3, 3])] : [])], pieces: [A, B] };
    const v = C.apresMurs({ ...copieJ(lecture), logement: { ...copieJ(lecture.logement), murs: boite } }).v;
    assert.equal(v.logement.pieces.length, 1, quoi);
    const [point] = C.pointsAVerifier(v, { lecture }).filter((p) => p.genre === "disparue");
    assert.ok(point, quoi);
    assert.ok(point.texte.includes("réunie à"), quoi);
    const remise = C.reglerPoint(v, point, point.actions[0].action);
    assert.deepEqual(noms(remise), ["Bureau", "Chambre"], quoi);
    assert.equal(C.pointsAVerifier(remise, { lecture }).filter((p) => p.genre === "disparue").length, 0, quoi);
    const voulu = C.reglerPoint(v, point, point.actions[1].action); // « Oui, c'est voulu »
    assert.equal(C.pointsAVerifier(voulu, { lecture }).filter((p) => p.genre === "disparue").length, 0, quoi);
  }
});

test("un tout petit placard lu reste une pièce quand on touche aux murs (9/12/2026)", () => {
  const mur = (id, a, b, e = 0.1) => ({ id, debut: a, fin: b, epaisseur: e, statut: "estime", source: "atelya" });
  const v = fichier();
  v.logement.murs = [mur("M1", [0, 0], [4, 0]), mur("M2", [4, 0], [4, 3]), mur("M3", [4, 3], [0, 3]), mur("M4", [0, 3], [0, 0]),
    mur("M5", [3.4, 3], [3.4, 2.4], 0.06), mur("M6", [3.4, 2.4], [4, 2.4], 0.06)];
  v.logement.pieces = [{ id: "p1", nom: "Chambre", contour: [[0.05, 0.05], [3.95, 0.05], [3.95, 2.37], [3.37, 2.37], [3.37, 2.95], [0.05, 2.95]] },
    { id: "p2", nom: "Placard", contour: [[3.43, 2.43], [3.95, 2.43], [3.95, 2.95], [3.43, 2.95]] }];
  assert.ok(C.surfacePolygone(v.logement.pieces[1].contour) < 0.3);
  assert.deepEqual(C.apresMurs(v).v.logement.pieces.map((p) => p.nom).sort(), ["Chambre", "Placard"]);
});

test("le journal des gestes suit le travail enregistré et part avec le résultat (9/12/2026)", () => {
  const v = fichier();
  const journal = [{ heure: "2026-12-09T20:00:00Z", quoi: "Mur supprimé.", element: "M5", pieces_avant: ["A", "B"], pieces_apres: ["A"] }];
  const t = C.travail(v, { journal });
  assert.deepEqual(C.reprendreTravail(v, JSON.parse(JSON.stringify(t))).journal, journal);
  assert.deepEqual(C.reprendreTravail(v, C.travail(v)).journal, []);
  assert.deepEqual(C.resultat(v, { journal }).rapport.journal, journal);
  assert.equal("journal" in C.resultat(v).rapport, false); // facultatif : absent s'il n'y a rien
});

test("à l'ouverture, une pièce lue ouverte sur sa voisine (sans mur) ne s'y fond pas (9/12/2026)", () => {
  const mur = (id, a, b) => ({ id, debut: a, fin: b, epaisseur: 0.1, statut: "estime", source: "atelya" });
  const lecture = fichier();
  lecture.logement = { ...lecture.logement, murs: [mur("M1", [0, 0], [6, 0]), mur("M2", [6, 0], [6, 3]), mur("M3", [6, 3], [0, 3]), mur("M4", [0, 3], [0, 0])],
    pieces: [{ id: "pA", nom: "Séjour", contour: [[0.05, 0.05], [2.95, 0.05], [2.95, 2.95], [0.05, 2.95]] },
      { id: "pB", nom: "Salle à manger", contour: [[3.05, 0.05], [5.95, 0.05], [5.95, 2.95], [3.05, 2.95]] }] };
  assert.equal(C.apresMurs(lecture).v.logement.pieces.length, 1); // ce que faisait l'écran
  const v = C.ouvertureSansPerte(lecture);
  assert.deepEqual(v.logement.pieces.map((p) => p.nom).sort(), ["Salle à manger", "Séjour"]);
  assert.equal(v.limites.length, 1);
});
