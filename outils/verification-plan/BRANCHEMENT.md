# Brancher l'écran de vérification dans le site interne

*Fiche pour l'associé (plateforme interne). Rien n'est à changer côté moteur : l'écran est déjà prêt.*

## En une phrase

Quand Atelya a lu un plan et qu'il reste des **vérifications humaines** à faire, l'onglet du site
affiche l'écran de vérification dans un cadre (`<iframe>`), lui envoie la lecture d'Atelya et l'image
du plan, puis récupère le **logement.json corrigé** quand la personne clique « Terminer ».

```
Site (onglet « Plans à vérifier »)                 Écran de vérification (iframe)
──────────────────────────────────                 ─────────────────────────────
                                   ◄── pret ──────  (l'écran a fini de charger)
  ouvrir {verification, plan} ────────────────►     affiche le plan + doutes en orange
                                                    … la personne corrige …
                                   ◄── valide {resultat}   (bouton « Terminer »)
                              ou   ◄── abandon            (bouton « Abandonner »)
```

## 1. Héberger les fichiers de l'écran

Copier le dossier `outils/verification-plan/` (sauf `tests/` et `exemples/`) sur le site,
par exemple sous `/outils/verification/`. Ce sont des fichiers fixes (HTML + JavaScript),
**sans aucune dépendance** ni installation, qui fonctionnent sans Internet.

## 2. Afficher l'écran dans l'onglet

```html
<iframe id="ecran-verification"
        src="/outils/verification/index.html?origine=https://ADRESSE-DU-SITE"
        style="width:100%;height:85vh;border:0"></iframe>
```

`origine` = l'adresse du site (protocole + domaine, sans chemin). Par sécurité, l'écran n'écoute
et ne répond **qu'à cette adresse**. S'il est servi depuis le même domaine que le site, on peut l'omettre.

## 3. Se parler par messages (`window.postMessage`)

```js
const ecran = document.getElementById("ecran-verification");
const ORIGINE_ECRAN = new URL(ecran.src, location.href).origin;

window.addEventListener("message", (ev) => {
  if (ev.origin !== ORIGINE_ECRAN || ev.source !== ecran.contentWindow) return;
  const m = ev.data || {};

  if (m.type === "atelya-verification:pret") {
    ecran.contentWindow.postMessage({
      type: "atelya-verification:ouvrir",
      verification: lectureAtelya,   // le contenu de verification.json (objet JS)
      plan: imageDuPlan,             // un Blob/File, une adresse d'image, ou une data URL
    }, ORIGINE_ECRAN);
  }
  if (m.type === "atelya-verification:valide") {
    enregistrer(m.resultat);         // voir § 5 ; m.resultat.logement = le logement.json corrigé
  }
  if (m.type === "atelya-verification:abandon") {
    /* la personne a fermé sans valider : le plan reste « à vérifier » */
  }
});
```

Une page de démonstration complète fait exactement cela : `exemples/site-demo.html`
(à ouvrir via un petit serveur web, ex. `python3 -m http.server`, puis
`http://localhost:8000/outils/verification-plan/exemples/site-demo.html`).

Autre façon, sans messages : `index.html?verification=/chemin/lecture.json&plan=/chemin/plan.png`
(les deux fichiers sur le même domaine que l'écran). Dans ce cas, « Terminer » télécharge le fichier.

## 4. Ce que le site envoie : `verification/0.1`

Produit par le moteur (côté Atelya) pour chaque plan à vérifier.

```json
{
  "schema": "verification/0.1",
  "plan": "nom de l'image (pour info)",
  "calage": {"px_par_m": 100, "origine_px": [210, 760]},
  "echelle": {"etat": "lue", "source": "cotes"},
  "logement": { "schema": "logement/0.1", "...": "la lecture d'Atelya" },
  "doutes": [
    {"element": "chambre", "raison": "Atelya hésite entre bureau et chambre",
     "propositions": [{"libelle": "Chambre", "action": {"type": "renommer", "id": "chambre", "nom": "Chambre"}}]},
    {"element": null, "zone_px": [815, 630, 40, 100], "raison": "porte oubliée ?"}
  ]
}
```

- `calage` : comment poser les mètres sur l'image (ou `{"matrice": 3×3}` pour une photo de biais).
- `echelle.etat` : `"a_verifier"` affiche un bandeau orange en haut de l'écran.
- `doutes` : facultatif ; l'écran ajoute aussi ses propres doutes (confiance < 70 %, mur très court…).

## 5. Ce que l'écran renvoie : `resultat-verification/0.1`

```json
{
  "schema": "resultat-verification/0.1",
  "projet_id": "CAS-TEST-00",
  "statut": "valide",
  "logement": { "schema": "logement/0.1", "...": "le logement corrigé, à envoyer vers la 3D" },
  "rapport": {
    "date": "2026-10-31T12:30:00Z",
    "corrections": 4,
    "elements_verifies": 4,
    "doutes_restants": [],
    "echelle": {"etat": "lue", "source": "cotes"}
  }
}
```

- `statut` : `"valide"` (plus aucun doute) ou `"valide_avec_doutes"` (la personne a validé quand même ;
  les doutes restants sont listés dans `rapport.doutes_restants`).
- `logement` est toujours **cohérent** : l'écran refuse de valider un logement que le moteur ne saurait pas lire.
- Les éléments corrigés par la personne ont `confiance: 1` et une `source` qui finit par `+verification`.
  À garder : ces logements corrigés pourront plus tard servir à réentraîner Atelya
  (avec l'accord des clients, à prévoir dans les conditions d'utilisation).
- `rapport.journal` (facultatif, depuis le 9/12/2026) : la liste des gestes de la personne, dans l'ordre,
  `[{"heure": "…Z", "quoi": "la phrase que l'écran a dite", "element": "M5", "pieces_avant": [...],
  "pieces_apres": [...], "photo": "photo-03.jpg"}]` (seuls `heure` et `quoi` sont toujours là ; les pièces
  seulement quand le geste les a changées). Il sert à comprendre après coup une correction inattendue
  (deux pièces réunies, par exemple). Un site qui ne le lit pas peut l'ignorer.

## 6. Le plan 2D propre à livrer au client (PDF)

Une fois le plan validé, le moteur dessine la page à livrer : marque Atelya, titre, adresse, date,
plan à l'échelle (1/50, 1/75, 1/100…), nom, surface et dimensions de chaque pièce, surface habitable
indicative, barre d'échelle, et la mention « surfaces indicatives, pas un mesurage Carrez ».

```bash
python -m moteur.plan_propre resultat.json --sortie plan.pdf \
       --titre "Appartement T3" --adresse "12 rue des Lilas|75011 Paris"
```

- `resultat.json` = le `resultat-verification/0.1` renvoyé par l'écran (§ 5), tel quel.
- Le site peut aussi y glisser un objet `infos` facultatif, repris sur la page :
  `{"titre": "...", "adresse": "ligne 1\nligne 2", "reference": "...", "nord_deg": 20}`.
  L'adresse vient de la commande du client (Atelya ne peut pas la deviner). `nord_deg` (angle du nord
  depuis le haut de la page, sens horaire) n'est à donner que si on le connaît : sans lui, pas de flèche.
- Garde-fou : un logement qui n'est pas passé par « Terminer » sort avec « BROUILLON, NON VÉRIFIÉ »
  en travers de la page.
- Sorties : `plan.pdf` (A4 ou A3, 300 points par pouce) et `plan.png` (aperçu).

## Ce qui reste à faire côté moteur

Le moteur ne produit pas encore `verification.json` à partir d'une vraie lecture d'Atelya
(il faut y ajouter le calage image ↔ mètres). C'est la prochaine étape côté moteur ; d'ici là,
le format ci-dessus est figé et l'exemple `exemples/exemple-cas-test-00.verification.json` permet d'essayer.

## Photos du client : « d'où est prise cette photo ? » (ajout du 15/11/2026, facultatif)

Le fichier de vérification peut porter, EN PLUS, un champ `photos` ; sans lui l'écran se comporte exactement comme avant
(le format `verification/0.1` ne change pas pour le reste).

```json
"photos": {
  "seules": true,
  "questions": [
    {"nom": "photo-14", "image": "data:image/jpeg;base64,…", "largeur": 1000, "hauteur": 667,
     "question": "Atelya hésite entre « Chambre 2 » et « Chambre 3 ». Pointez d'où la photo est prise.",
     "piece": "chambre_2", "hesite_avec": ["chambre_1"], "proposition": {"x": 13.2, "y": 4.4, "cap": -62.0}}
  ]
}
```

- `questions` : une question par photo qu'Atelya ne sait pas ranger. `image` est la photo elle-même (data URL) ; `proposition`
  (ou `null`) est la place qu'Atelya propose sans en être sûr, dessinée en orange.
- `seules` : `true` quand le plan a déjà été vérifié ; l'écran ne repose alors aucune question sur le plan.
- À l'écran (refait le 8/12/2026) : quand Atelya hésite entre des pièces (`sorte` `"piece"`), un gros bouton par pièce
  possible (`piece` et `hesite_avec`), « Une autre pièce… » (on la touche sur le plan) et « Je ne sais pas ». Sinon, la
  pièce vue depuis la place d'Atelya est PEINTE sur la photo (sol, murs, portes, fenêtres), fondue avec elle par une
  réglette ; sur le plan, l'appareil et son champ de vision : on le fait glisser, on le tourne par son rond, la pièce
  peinte suit. Boutons « Oui, c'est bon » / « Non, je la corrige », puis « Valider cette place ».
- (ajout du 8/12/2026, facultatif aussi) Chaque question peut porter `sorte` et `appareil` :
  - `sorte` : `"piece"` (Atelya ne sait pas dans quelle pièce), `"endroit"` (pièce sûre, place douteuse) ou `"controle"`
    (photo rangée seule par Atelya, montrée pour un coup d'œil). Sans réponse, une photo `"endroit"` ou `"controle"` garde
    la place proposée : elle n'est pas laissée de côté, et l'écran ne la compte pas dans « il reste N photos sans réponse »
    (`"controle"`).
  - `appareil` : `{"x", "y", "z", "cap", "tangage", "f", "u0", "v0"}` (mètres et degrés ; `f`, `u0`, `v0` en pixels de
    l'`image` donnée), ou `null`. L'écran peint avec lui, PAR-DESSUS la photo, la pièce vue depuis la place choisie (sol,
    plafond, murs, portes et fenêtres) ; cette peinture suit l'appareil quand la personne le déplace.
    Sans `appareil`, l'écran suppose une hauteur de 1,40 m, de niveau, et le grand angle courant des photos d'annonce.
  Le résultat ne change pas de forme (`endroits`, `passees`, et `pieces` décrit plus bas).

Le résultat porte alors, EN PLUS, à sa racine (jamais dans `logement`) :

```json
"photos": {"endroits": {"photo-14": [13.13, 4.14, -58.1]}, "passees": ["photo-13"]}
```

- `endroits` : pour chaque photo pointée, `[x, y, cap]` en mètres du plan ; `cap` en degrés (0 = vers la droite du plan, 90 =
  vers le haut) ; `[x, y]` seulement si la personne a cliqué sans tirer.
- `passees` : les photos pour lesquelles la personne a répondu « Je ne sais pas ».
- `pieces` (FACULTATIF, ajout du 8/12/2026 ; absent si aucune) : `{"photo-10": "chambre_2"}`, la pièce (son `id` dans
  `logement.pieces`) choisie d'un bouton quand Atelya hésitait. Atelya place ensuite la photo dans cette pièce et la
  remontre à regarder.
- Écran ouvert seul : le bouton « Terminer » télécharge `<projet>-photos.json` (`{"schema": "reponses-photos/0.1",
  "projet_id", "photos"}`), à donner à `outils\habillage\questions_photos.py ranger`. Dans le site : le champ `photos` est
  dans le `resultat` du message `atelya-verification:valide`.

## Le plan, PUIS les photos, dans le même écran (ajout du 15/11/2026, facultatif)

Quand le client a déposé des photos, l'écran peut tout enchaîner : la personne vérifie le plan, clique « Terminer le plan »,
attend pendant qu'Atelya range les photos sur le plan vérifié (environ une minute), puis répond dans la MÊME page aux questions
« d'où est prise cette photo ? » (ou lit « Aucune question à vous poser »). Sans le champ ci-dessous, rien ne change.

```
Site                                                Écran de vérification (iframe)
  ouvrir {verification avec photos.a_suivre} ───►   étape « 1 · Le plan »
                                   ◄── valide {resultat}          (« Terminer le plan » : le plan vérifié)
  … le site remet le plan à Atelya …                l'écran affiche « Atelya range vos photos »
  photos {etat: calcul}  (facultatif, répété) ──►   la barre avance
  photos {etat: questions} ─────────────────────►   étape « 2 · Les photos » : les questions
                                   ◄── valide {resultat avec photos}   (« Terminer les photos » : les réponses)
  photos {etat: fini} ──────────────────────────►   « C'est terminé », les photos montrées sur le plan
```

1. À l'ouverture, le site ajoute au fichier de vérification : `"photos": {"a_suivre": true, "nombre": 15}` (`nombre` = photos
   déposées par le client).
2. Le premier message `atelya-verification:valide` porte le plan vérifié (pas de champ `photos` dans `resultat`). L'écran ne
   se ferme pas : il attend.
3. Le site dit à l'écran où en est Atelya par le message `{type: "atelya-verification:photos", etat: {...}}` :

```json
{"etape": "calcul", "total": 15, "faites": 6, "detail": "Il regarde la photo 7 sur 15…", "secondes": 21, "tour": 1}
{"etape": "questions", "total": 15, "rangees": 9, "photos": {"questions": [ … comme au paragraphe précédent … ]}}
{"etape": "fini", "total": 15, "rangees": 15, "laissees": 0, "tour": 2,
 "places": [{"nom": "photo-01", "x": 3.1, "y": 2.4, "cap": 35.0}]}
{"etape": "erreur", "erreur": "ce qui s'est passé, en clair", "retour": "plan"}
```

   - `calcul` est facultatif (il fait avancer la barre) ; `tour` vaut 1 après le plan, 2 après des réponses.
   - `questions` sans aucune question, ou `fini` : l'écran affiche « C'est terminé » ; `places` (facultatif) = où chaque
     photo est rangée, dessiné sur le plan.
   - `erreur` : l'écran l'affiche et revient à l'étape `retour` (`"plan"` ou `"questions"`) : on peut recliquer « Terminer ».
4. Le second message `atelya-verification:valide` porte les réponses (`resultat.photos`, voir plus haut). Le site les remet à
   Atelya, qui replace les photos, puis répond `fini` (ou de nouvelles `questions`).
   (8/12/2026) Ce second message porte aussi `resultat.logement` : pendant les photos, la personne peut CORRIGER LE PLAN (en
   touchant une porte ou un mur sur la photo, ou avec le plan en grand), par exemple une porte murée vue seulement sur une
   photo. Si `resultat.logement` diffère du plan remis au premier message, il le remplace : Atelya l'enregistre comme plan
   vérifié, replace les photos dessus et remontre celles des pièces touchées (`moteur/service_verification.py`,
   `pieces_touchees`). Rien ne change pour un site qui l'ignore : le format est le même qu'au premier message.
   (8/12/2026, champ FACULTATIF) `resultat.photos.appareils` = `{photo: {x, y, z, cap, tangage, f, u0, v0, largeur}}` : l'appareil
   ENTIER de chaque place validée : celui de la pièce peinte qu'on a vue (réglé à l'écran : zoom, hauteur, inclinaison,
   coins ; déplacé sur le plan ; ou celui d'Atelya confirmé) ; f, u0, v0 en pixels de l'image montrée, large de `largeur`.
   Atelya le garde tel quel (`photos_verification.imposer_appareils`) et ne remontre pas la photo (pas de second tour pour
   elle). Un site qui l'ignore perd seulement ce réglage : Atelya repart alors de `endroits` comme avant.

Côté Atelya, sans site (essais, PC seul) : `outils\atelya\verifier_plan_et_photos.py <dossier de lecture> <dossier des photos>`
fait exactement ce rôle sur le PC (petit service local, adresse 127.0.0.1 ; l'écran lui parle par `?service=/atelya`) ; les mêmes
états sont produits par `moteur/service_verification.py` (`Enchainement.etat()`), à reprendre tel quel côté serveur du site.
Essai du parcours « dans un site » sans vrai site : `pc\verification\scenario_site.py`.
