r"""LA LECTURE DES PHOTOS PAR CLAUDE : le format de ce qu'il rend (lecture-photos/0.1), essai du 16/11/2026.

Pourquoi (accord de NT du 16/11/2026 : « je veux bien qu'on teste avec cette technique, et on verra par la suite ») : mesurer,
sans rien dépenser, ce que la maquette gagnerait si Claude COMPRENAIT les photos à la place des petits détecteurs. Le partage
est le même que pour le plan (moteur/lecture_claude.py) : Claude donne le SENS, Atelya garde la GÉOMÉTRIE.

Ce qu'Atelya envoie : chaque photo avec les rectangles de son détecteur NUMÉROTÉS (outils/lecture_photos/preparer_photos.py).
Ce que Claude rend, par photo :
- `objets` : pour chaque numéro, ce que c'est vraiment — une `sorte` de la liste fermée SORTES (une catégorie de meuble de la
  maquette, ou un équipement qu'elle ne sait pas encore porter, ou « faux » si le rectangle ne montre rien de tel, ou
  « autre ») ; `meme_que` si le rectangle montre le même objet qu'un autre numéro ; `forme` et `couleur` en clair, facultatifs ;
- `sol` : la famille du sol de la pièce que la photo MONTRE (celle où se tient le photographe, ou celle qu'il photographie depuis le seuil) (lames, point_de_hongrie, batons_rompus, carreaux), s'il est
  le même partout (`uniforme`) et, sinon, l'autre famille que la pièce montre (`autre_famille`) ; depuis le 7/12/2026, sa
  COULEUR (`couleur`, et `couleur_autre` pour le second sol) : [r, v, b] de 0 à 255, la couleur du sol tel qu'on le voit sur une
  image normalement exposée, hors reflets et ombres (moteur/calibrage_sols.py règle le sol de la maquette sur elle) ; et,
  pour un sol carrelé, la FORME de ses carreaux (`carreaux` : pose « carres » ou « hexagones », taille en mètres, `nuances`
  si les carreaux ne sont pas tous de la même clarté) : moteur/sols_dits.py dessine ce carrelage là où Atelya n'a pas pu
  mesurer le motif (sol trop peu vu) ;
- `manquants` : ce que la photo montre et qu'aucun rectangle n'encadre (sorte + rectangle approché) ;
- depuis la 0.3 (17/11/2026), pour un grand meuble adossé dont le rectangle ne montre qu'un morceau : `gauche`, `droite`
  (où il finit vraiment : des repères, voir BOUT plus bas) et `pied_cache`. Règle apprise à l'essai : « coin » seulement si on
  VOIT le meuble toucher le coin ; ne rien dire quand on ne sait pas (4 repères trop affirmatifs sur 15 ont fait reculer).
Claude ne donne AUCUNE place en mètres. Une fenêtre qui descend jusqu'au sol se dit « porte_fenetre ».

Ce module contrôle la fiche (sortes connues, numéros existants) et la traduit pour le reste d'Atelya (moteur/photos_lues.py).
Les lectures faites à la main dans la conversation, à la place du service payant : verites/<logement>/lecture_des_photos.py.
"""
from __future__ import annotations

import re

from moteur.meubles import NOMS_MEUBLES

SCHEMA = "lecture-photos/0.3"  # 0.2 (16/11/2026) : sortes précises des appareils de cuisine ; 0.3 (17/11/2026) : les BOUTS d'un
# grand meuble adossé (« gauche », « droite », « pied_cache ») ; les fiches 0.1 et 0.2 se lisent pareil
# Les bouts d'un meuble adossé (essai du 17/11/2026, « vas-y » de NT) : le détecteur n'encadre que ce qu'il VOIT d'un meuble ;
# un linéaire de cuisine derrière un îlot, un buffet derrière une table, un dressing qui file jusqu'au fond sortent en petit
# morceau. Claude dit où le meuble finit vraiment, de chaque côté de l'image, avec des REPÈRES et non des mètres :
#   « coin »  : il va jusqu'au bout de son mur de ce côté ;
#   « d<n> »  : il s'arrête au bord DROIT du rectangle n (il touche l'objet n, qui est à sa gauche) ; « g<n> » : à son bord gauche ;
#   « u<px> » : il s'arrête à peu près à cette abscisse de l'image (bout caché, deviné d'après ce qui dépasse) ;
#   « bord »  : le bord du rectangle est bien le vrai bout (la lecture le confirme : cette vue montre le meuble jusque-là) ;
#   « cadre » : il sort du cadre de la photo de ce côté (on n'en voit pas le bout) ;
#   rien      : la lecture ne dit rien, le bord du rectangle est pris tel quel.
# « pied_cache » : le bas du rectangle n'est pas le pied du meuble (caché par ce qui est devant) : sa place vient de son mur.
BOUT = re.compile(r"^(coin|bord|cadre|[gd]\d+|u\d+)$")
# Les RANGÉES de cuisine (17/11/2026, moteur/rangees.py) : par photo, `rangees` = [{"mur": {"repere": "vers" | "gauche" | "droite",
# "numero": n}, "suite": [{"sorte": "coin" | "angle" | "cadre" | "colonne_cuisine" | "meuble_cuisine_bas" | "refrigerateur" | "vide",
# "modules": 2, "reste": true, "numeros": [4, 7]}]}] — la suite des éléments d'un mur, de la gauche vers la droite de l'image.
# Notes courtes : « vers12 : coin colonne(4) bas*(24) coin ; gauche12 : cadre colonne(3) colonne angle » ; « bas x3(7) ».
SORTES_DE_RANGEE = {"coin": "coin", "angle": "angle", "cadre": "cadre", "colonne": "colonne_cuisine", "bas": "meuble_cuisine_bas",
                    "frigo": "refrigerateur", "vide": "vide"}
MUR_DE_RANGEE = re.compile(r"^(vers|gauche|droite)(\d+)(?:\+(\d))?$")  # « droite6+1 » : le mur d'après, passé un pilier
ELEMENT_DE_RANGEE = re.compile(r"^(coin|angle|cadre|colonne|bas|frigo|vide)(\*)?(?:x(\d+(?:\.\d+)?))?(?:\(([\d,]+)\))?$")
# ce que la maquette ne sait pas encore porter, mais que Claude doit pouvoir nommer (compté « vu, pas représenté »)
# les équipements du logement, que Claude nomme et qu'Atelya pose et dessine depuis le 16/11/2026 (moteur/equipements.py).
# « electromenager » seul reste accepté (fiches 0.1 : la note dit lequel, « electromenager four encastré ») ; depuis la 0.2 la
# consigne demande la sorte précise : refrigerateur, four, micro_ondes, plaque, lave_linge, lave_vaisselle.
EQUIPEMENTS = ("cheminee", "radiateur", "baignoire", "douche", "wc", "lavabo", "evier", "electromenager", "refrigerateur", "four",
               "micro_ondes", "plaque", "lave_linge", "lave_vaisselle", "hotte", "applique", "plafonnier", "passe_plat", "etagere_murale",
               "rideaux", "store")
OUVERTURES = ("fenetre", "porte_fenetre", "porte")
SORTES = tuple(dict.fromkeys((*NOMS_MEUBLES, *EQUIPEMENTS, *OUVERTURES, "autre", "faux")))
NUANCES_DES_LAMES = ("unies", "marquees")  # (10/12/2026) des lames presque pareilles, ou nettement du clair au foncé
SENS_DU_SOL = ("fond", "travers")  # (10/12/2026) le sens d'un parquet dit sur la photo, par rapport au regard
TRAIT_MIN_PX = 20.0  # (12/12/2026) le trait posé sur le bord d'une lame : au moins 20 pixels de long
MARCHES_MAX = 6  # (12/12/2026) une pièce surélevée de plus de marches que cela est un autre étage (moteur/niveaux.py)
FAMILLES_DE_SOL = ("lames", "point_de_hongrie", "batons_rompus", "carreaux")
COULEURS_DITES = ("blanc cassé", "bois clair", "bois foncé", "gris clair", "gris anthracite", "blanc", "blanche", "noir", "noire", "gris",
                  "grise", "bleu", "bleue", "jaune", "beige", "crème", "rouge", "vert", "verte", "rose", "mauve", "brun", "marron",
                  "doré", "inox", "bois", "pin", "rotin")
FINIS_DE_CARREAUX = ("mat", "satine", "brillant")  # (12/12/2026) un carreau de terre cuite est mat, une faïence brillante
# (14/12/2026) la MATIÈRE des carreaux d'un sol, quand elle se voit : le dessin vient de la photo, le grain de la base de
# matières (moteur/grain_des_carreaux.py) ; un grès, une faïence, un carreau de ciment ne se disent pas (carreau plat)
MATIERES_DE_CARREAUX = ("terre_cuite", "marbre", "pierre", "granito")
TONS_DE_JOINT = ("clair", "sombre")  # le joint, à côté des carreaux qu'il sépare
JOINTS_MM = (1.0, 20.0)
POSES_DE_CARREAUX = ("carres", "hexagones")  # les formes de carreaux qu'Atelya sait dessiner d'après la lecture (moteur/sols_dits.py)
FORMES_DITES = ("ronde", "rond", "ovale", "rectangulaire", "carrée", "carré", "d'angle", "octogonal", "une place", "double")


def consigne() -> str:
    """Le texte qui dirait à Claude quoi remplir (envoyé plus tard par l'API avec chaque photo ; rien n'est envoyé ici)."""
    return f"""Tu regardes une photo d'un logement. Des rectangles numérotés y encadrent ce qu'un détecteur automatique a repéré ;
il se trompe souvent sur ce que c'est. Tu remplis une fiche JSON au format {SCHEMA} :

{{"objets": {{"<numéro>": {{"sorte": "…", "meme_que": <numéro>, "forme": "…", "couleur": "…", "note": "…",
                          "gauche": "…", "droite": "…", "pied_cache": true}}, …}},
 "sol": {{"famille": "…", "uniforme": true, "autre_famille": "…", "couleur": [r, v, b], "couleur_autre": [r, v, b],
         "carreaux": {{"pose": "…", "taille_m": 0.2, "nuances": false}}, "sens": "fond", "trait": [[x1, y1], [x2, y2]],
         "lames": {{"largeur_m": 0.07, "nuances": "marquees"}}}},
 "manquants": [{{"sorte": "…", "boite": [x0, y0, x1, y1]}}]}}

- Pour CHAQUE numéro, « sorte » dit ce que le rectangle montre vraiment, parmi : {", ".join(SORTES)}.
  « faux » : le rectangle ne montre rien de tel (un reflet, un morceau de mur, un filigrane). « autre » : un objet hors de la liste.
  Une fenêtre dont la vitre descend jusqu'au sol est une « porte_fenetre » ; sur allège (un mur dessous), une « fenetre ».
  Une armoire ou un placard à portes est un « placard » ; une porte de placard PRISE DANS UN MUR (étroite, à fleur du mur,
  souvent sans chambranle) reste une « porte », avec « porte de placard » dans sa note ; un buffet est un « rangement » ; les meubles de cuisine sont
  « meuble_cuisine_bas », « meuble_cuisine_haut » ou « colonne_cuisine » ; un luminaire qui pend du plafond est une
  « suspension », collé au plafond un « plafonnier », fixé au mur une « applique ». Un écran d'ordinateur n'est pas une « television ».
  Une « cheminee » est BÂTIE : un manteau ou un foyer pris dans le mur, avec son conduit. Une cheminée électrique ou décorative
  POSÉE sur un socle, un meuble ou le sol, sans conduit (on peut la déplacer), est un objet mobile : « autre », avec ce qu'elle
  est dans la note.
  Un appareil de cuisine se nomme précisément : « refrigerateur », « four », « micro_ondes », « plaque », « lave_vaisselle »,
  « lave_linge » ; un radiateur porte-serviettes : « radiateur » avec la note « sèche-serviettes » ; des voilages (rideaux fins
  qui laissent passer le jour) : « rideaux » avec la note « voilages » (des rideaux épais DEVANT un voilage : « rideaux » avec
  leur couleur et la note « avec voilages ») ; une ouverture à mi-hauteur entre deux pièces, sans
  vitre : « passe_plat ».
  Un voilage derrière lequel tu VOIS, à travers le tissu, les menuiseries de la fenêtre d'un bord à l'autre du voilage : ajoute à
  sa note « baie sur toute la largeur » (Atelya en tire la largeur de la fenêtre ; ne le dis pas si le voilage est blanc de
  lumière ou si la fenêtre ne tient qu'une partie du voilage). Et si tu vois que cette fenêtre est sur allège ou descend
  jusqu'au sol, ajoute-la aux « manquants » (« fenetre » ou « porte_fenetre », le rectangle de ses vitres).
- « meme_que » : seulement si ce rectangle montre le MÊME objet qu'un autre numéro (un morceau, ou deux rectangles pour un meuble).
- « forme » (ronde, rectangulaire…) et « couleur » (bleu, blanc, bois clair…) : en un ou deux mots, si c'est net.
- Pour chaque MEUBLE (siège, table, lit, canapé, rangement), « note » décrit ce qui le distingue d'un meuble ordinaire de sa
  sorte, en quelques mots : la MATIÈRE (cuir, tissu, velours, lin, bois, métal, verre, rotin, laqué…), les PIEDS (bois, métal,
  fil, aucun), le DOSSIER et les ACCOUDOIRS (haut, bas, médaillon, capitonné, à oreilles, coque…), le STYLE (ancien, scandinave,
  industriel, rustique…) et ce qui se voit (à lattes, pivotant, vitré, à tiroirs). Ne nomme un capitonnage, du rotin ou du
  cannage que si tu le vois : Atelya écarte ces modèles quand la note décrit le meuble sans les nommer.
- « sol » : la famille du sol de la pièce que la photo MONTRE (celle où se tient le photographe, ou celle qu'il photographie depuis le seuil), parmi {", ".join(FAMILLES_DE_SOL)} ; « uniforme » : faux si
  cette pièce montre deux sols différents (un tapis n'est pas un sol), et alors « autre_famille » dit le second.
  « couleur » : la couleur de ce sol, [rouge, vert, bleu] de 0 à 255, telle qu'on la verrait sur une image normalement exposée :
  regarde le sol NU, loin des fenêtres, hors des reflets, des taches de soleil et des ombres, jamais un tapis. Deux pièces qui ont
  le même parquet reçoivent la même couleur. Si le sol ne se voit pas assez pour le dire, n'écris pas « couleur ».
  « couleur_autre » : de même pour le second sol.
  « sens » (seulement pour un parquet : lames, point_de_hongrie, batons_rompus) : « fond » si les lames (les rangs de chevrons
  pour un point de Hongrie) partent du photographe vers le fond de l'image, « travers » si elles vont de gauche à droite ; si le
  parquet est vu trop de biais pour le dire, n'écris pas « sens ».
  « trait » (même cas ; il passe avant « sens » et vaut aussi quand le parquet est vu de biais) : les deux bouts, en pixels de
  la photo, du bord LONG d'une lame bien visible du sol de cette pièce (pour un point de Hongrie : d'un long joint entre deux
  rangs de chevrons), [[x1, y1], [x2, y2]]. Ne suis jamais le bord d'une tache de soleil, d'une ombre, d'un tapis ou d'un
  meuble ; si aucune lame ne se distingue nettement, n'écris pas « trait ».
  « marches » (un nombre entier ; seulement si on le VOIT) : si le sol de la pièce que la photo montre est plus HAUT que
  celui de la pièce voisine d'où l'on y monte (séjour surélevé, estrade), le nombre de marches à monter, compté sur la photo
  (deux contremarches l'une au-dessus de l'autre : 2). Ne compte ni un escalier qui mène à un autre étage, ni un seuil de
  porte ; dans le doute, n'écris pas « marches ».
  « lames » (seulement pour des lames droites) : « largeur_m », la largeur d'une lame estimée d'après un objet voisin (une
  plinthe, un pied de chaise) ; « nuances » : « unies » si les lames ont presque toutes la même couleur, « marquees » si elles
  vont nettement du clair au foncé (parquet ancien, bois mélangés). Si les lames ne se voient pas assez, n'écris pas « lames ».
  « carreaux » (seulement si la famille est « carreaux ») : la forme des carreaux, parmi {", ".join(POSES_DE_CARREAUX)} (des
  tomettes carrées sont des « carres ») ; « taille_m » : la largeur d'un carreau en mètres, estimée d'après un objet voisin
  (une cuvette de WC fait 0,38 m de large, une porte 0,80 m) ; « nuances » : vrai si les carreaux n'ont pas tous la même
  clarté (terre cuite, pierre), et « nuances_fortes » : vrai s'ils vont du très clair au très foncé (vieilles tomettes) ;
  « joint_mm » : la largeur des joints (2 pour un joint fin, 8 à 10 pour un joint large) ; « joint » : « clair » ou « sombre »
  (plus clair ou plus sombre que les carreaux) ; « fini » : « mat » (terre cuite, pierre brute), « satine » ou « brillant » ;
  « matiere » : seulement si elle se reconnaît sans doute, parmi {", ".join(MATIERES_DE_CARREAUX)} (tomettes et carreaux
  de terre cuite : « terre_cuite » ; un granito est un sol semé de petits éclats de pierre) ; pour un grès, une faïence,
  un carreau de ciment ou dans le doute, n'écris pas « matiere ». N'écris que ce que tu vois.
- « manquants » : ce que la photo montre d'important et qu'aucun rectangle n'encadre (rectangle approché, en pixels).
  Dans la façade d'un placard BÂTI de couleur, nomme ainsi (sorte « autre ») ce qui n'a pas sa couleur : une niche, un
  écran, un miroir. La couleur du placard est mesurée sur sa façade, à côté d'eux (moteur/couleur_des_placards.py).
- Pour un GRAND MEUBLE ADOSSÉ à un mur (buffet, armoire, placard, bibliothèque, meuble télé, meubles et colonnes de cuisine) dont
  le rectangle ne montre qu'un morceau : « gauche » et « droite » disent où le meuble finit VRAIMENT de chaque côté de l'image :
  « coin » (il va jusqu'au bout de son mur), « d<n> » (il s'arrête au bord droit du rectangle n, qu'il touche), « g<n> » (au bord
  gauche du rectangle n), « u<abscisse en pixels> » (bout caché, à peu près là), « bord » (le bord du rectangle est bien le
  vrai bout : on voit le meuble finir là), « cadre » (le meuble sort de la photo de ce côté). Ne mets rien si tu ne sais pas.
  « pied_cache » : vrai si un autre objet cache le bas du meuble (un linéaire de cuisine derrière un îlot).
- Pour une CUISINE, ajoute « rangees » : pour chaque mur garni, {{"mur": {{"repere": "vers", "numero": n}}, "suite": […]}} où le mur
  est celui que touche le regard vers le rectangle n (ou « gauche » / « droite » : le mur voisin, au bout gauche / droit de celui-là
  à l'image ; avec « saut » : 1, le mur d'après, de l'autre côté d'un pilier) et la suite donne, de la GAUCHE vers la DROITE de l'image : « coin » (le bout du mur, seulement si tu VOIS la rangée
  le toucher), « angle » (le bout du mur, quand le coin est pris par la rangée du mur voisin), « cadre » (la rangée sort de la
  photo), puis chaque élément : « colonne_cuisine », « meuble_cuisine_bas », « refrigerateur », « vide », avec « numeros » (ses
  rectangles), « modules » (combien de largeurs de 60 cm, 1 par défaut) ou « reste » (il remplit ce qui reste du mur).
- Pour une CUISINE, ajoute aussi « cuisine » : {{"facade": « lisse » (portes unies), « cadre » (portes à cadre et panneau en
  retrait), « laquee » (unies et brillantes) ou « vitree » ; "poignees": « barres », « boutons », « profil » (une prise taillée
  dans la porte ou une gorge) ou « aucune » (portes à pousser) ; "plan": la couleur du plan de travail en deux mots (« bois clair »,
  « gris anthracite », « blanc », « noir »)}}. Ne dis que ce que tu vois.
- Les MURS QUI NE SONT PAS BLANCS : « murs » : pour chaque pan peint d'une couleur, carrelé, en faïence, en boiserie…,
  {{"point": [x, y] (un pixel bien au milieu de ce pan, loin des ombres, des reflets et des objets), "sorte" (peinture, faience,
  carrelage, boiserie, papier_peint, brique, pierre, miroir), "couleur" (deux mots : « vert foncé »)}} ; pour une faïence ou
  un carrelage, "carreaux": {{"largeur_m", "hauteur_m" (la taille d'UN carreau, comptée contre une hauteur connue : tant de
  rangs du sol au plafond, une porte de 2,04 m, un plan de travail à 0,90 m ; ne l'écris que si les joints se voient),
  "pose" (« droite » : joints alignés ; « decalee » : en briques), "nuances" (vrai si les carreaux n'ont pas tous le même
  ton), "joint_mm", "joint" et "fini" (comme pour un sol carrelé)}} ; si la couleur ne tient
  qu'un morceau du mur, ses deux bouts "de" et "a" (deux pixels, à la même hauteur) ; "etendue" : « credence » (la bande
  au-dessus d'un plan de travail) ou « soubassement » (le bas du mur) ; "partout": true si TOUS les murs de la pièce où se tient
  le photographe ont cette couleur (une petite salle d'eau peinte d'une seule teinte). Et « blanc » : [x, y], un pixel d'une surface BLANCHE de
  la même photo, la mieux ÉCLAIRÉE (un mur ou un plafond blanc en pleine lumière, une faïence blanche ; jamais une fenêtre, un
  reflet, une lampe, ni un blanc à l'ombre, ni un blanc brûlé par le soleil) : Atelya mesure la couleur par rapport à lui.
  Ne dis rien d'un mur blanc ou blanc cassé.
- Le PLAFOND et le BAS DES MURS de la pièce où se tient le photographe : « corniche » : « aucune » (le mur rejoint le plafond
  à angle vif), « simple » (une bande ou une gorge unie) ou « moulure » (un profil en plusieurs gradins, une frise) ;
  « plinthes » : « bois » (une plinthe, peinte ou non), « carrelage » (un carreau coupé) ou « aucune ». Ne dis que ce que tu vois.
- Ne donne aucune autre mesure en mètres. Ne recopie aucun nom ni aucune adresse.

Réponds uniquement par la fiche JSON."""


def controler(fiche: dict, numeros: set[int]) -> list[str]:
    """Les défauts d'une fiche de photo (liste vide = utilisable) : sorte inconnue, numéro inconnu ou oublié, « meme_que » inconnu."""
    defauts = []
    lus = fiche.get("objets") or {}
    for n, o in lus.items():
        if not str(n).isdigit() or int(n) not in numeros:
            defauts.append(f"numéro {n} inconnu")
            continue
        if o.get("meme_que") is not None:
            if int(o["meme_que"]) not in numeros or int(o["meme_que"]) == int(n):
                defauts.append(f"numéro {n} : « meme_que » {o['meme_que']} inconnu")
            elif (lus.get(str(o["meme_que"])) or {}).get("meme_que") is not None:
                defauts.append(f"numéro {n} : « meme_que » {o['meme_que']} renvoie lui-même à un autre numéro")
        elif o.get("sorte") not in SORTES:
            defauts.append(f"numéro {n} : sorte {o.get('sorte')!r} inconnue")
        defauts += [f"numéro {n} : {d}" for d in _defauts_des_bouts(o, numeros)]
    for n in sorted(numeros - {int(n) for n in lus if str(n).isdigit()}):
        defauts.append(f"numéro {n} oublié")
    sol = fiche.get("sol") or {}
    for cle in ("famille", "autre_famille"):
        if sol.get(cle) is not None and sol[cle] not in FAMILLES_DE_SOL:
            defauts.append(f"sol : {cle} {sol[cle]!r} inconnue")
    for cle in ("couleur", "couleur_autre"):
        c = sol.get(cle)
        if c is not None and not (isinstance(c, (list, tuple)) and len(c) == 3
                                  and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 255 for v in c)):
            defauts.append(f"sol : {cle} {c!r} n'est pas [rouge, vert, bleu] de 0 à 255")
    if sol.get("couleur_autre") is not None and not sol.get("autre_famille"):
        defauts.append("sol : « couleur_autre » sans « autre_famille »")
    lames = sol.get("lames")
    if lames is not None:
        if sol.get("famille") != "lames":
            defauts.append("sol : « lames » pour un sol qui n'est pas à lames droites")
        l = lames.get("largeur_m")
        if l is not None and not (isinstance(l, (int, float)) and 0.03 <= l <= 0.35):
            defauts.append(f"sol : largeur des lames {l!r} hors de 0,03 à 0,35 m")
        if lames.get("nuances") is not None and lames["nuances"] not in NUANCES_DES_LAMES:
            defauts.append(f"sol : nuances des lames {lames['nuances']!r} inconnues ({' ou '.join(NUANCES_DES_LAMES)})")
    if sol.get("sens") is not None and sol["sens"] not in SENS_DU_SOL:
        defauts.append(f"sol : sens {sol['sens']!r} inconnu ({' ou '.join(SENS_DU_SOL)})")
    if sol.get("trait") is not None:
        t = sol["trait"]
        if not (isinstance(t, (list, tuple)) and len(t) == 2 and all(
                isinstance(p, (list, tuple)) and len(p) == 2
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 for v in p) for p in t)):
            defauts.append(f"sol : trait {t!r} n'est pas [[x1, y1], [x2, y2]] en pixels de la photo")
        elif ((t[1][0] - t[0][0]) ** 2 + (t[1][1] - t[0][1]) ** 2) ** 0.5 < TRAIT_MIN_PX:
            defauts.append(f"sol : trait de moins de {TRAIT_MIN_PX:.0f} pixels (trop court pour dire un sens)")
        if sol.get("famille") not in ("lames", "point_de_hongrie", "batons_rompus"):
            defauts.append("sol : « trait » dit pour un sol qui n'est pas un parquet")
    if sol.get("marches") is not None:
        n = sol["marches"]
        if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= MARCHES_MAX):
            defauts.append(f"sol : marches {n!r} n'est pas un nombre entier de 1 à {MARCHES_MAX}")
    if sol.get("carreaux") is not None:
        c = sol["carreaux"]
        if sol.get("famille") != "carreaux":
            defauts.append("sol : « carreaux » dit pour un sol qui n'est pas carrelé")
        if not isinstance(c, dict) or c.get("pose") not in POSES_DE_CARREAUX:
            defauts.append(f"sol : pose de carreaux {c.get('pose') if isinstance(c, dict) else c!r} inconnue")
        elif c.get("taille_m") is not None and not 0.02 <= float(c["taille_m"]) <= 1.2:
            defauts.append(f"sol : taille de carreau {c['taille_m']} m hors de 0,02 à 1,2 m")
        if isinstance(c, dict):
            defauts += [f"sol : {d}" for d in defauts_des_joints_et_du_fini(c)]
            if c.get("matiere") is not None and c["matiere"] not in MATIERES_DE_CARREAUX:
                defauts.append(f"sol : matière de carreaux {c['matiere']!r} (attendu : {', '.join(MATIERES_DE_CARREAUX)})")
    for m in fiche.get("manquants") or []:
        if m.get("sorte") not in SORTES:
            defauts.append(f"manquant : sorte {m.get('sorte')!r} inconnue")
        if len(m.get("boite") or []) != 4:
            defauts.append(f"manquant {m.get('sorte')} : rectangle absent")
        defauts += [f"manquant {m.get('sorte')} : {d}" for d in _defauts_des_bouts(m, numeros)]
    for k, r in enumerate(fiche.get("rangees") or [], start=1):
        mur, suite = r.get("mur") or {}, r.get("suite") or []
        if mur.get("repere") not in ("vers", "gauche", "droite") or int(mur.get("numero", -1)) not in numeros:
            defauts.append(f"rangée {k} : mur {mur!r} illisible ou numéro inconnu")
        if not any(e.get("sorte") in ("coin", "angle") for e in suite[:1] + suite[-1:]):
            defauts.append(f"rangée {k} : aucun bout calé sur un coin")
        if not any(e.get("sorte") in ("colonne_cuisine", "meuble_cuisine_bas", "refrigerateur") for e in suite):
            defauts.append(f"rangée {k} : aucun élément")
        for e in suite:
            if e.get("sorte") not in SORTES_DE_RANGEE.values():
                defauts.append(f"rangée {k} : élément {e.get('sorte')!r} inconnu")
            defauts += [f"rangée {k} : numéro {n} inconnu" for n in e.get("numeros") or [] if int(n) not in numeros]
    if fiche.get("cuisine") is not None:
        from moteur.style_cuisine import style_valide

        c = fiche["cuisine"]
        if not isinstance(c, dict) or set(c) - {"facade", "poignees", "plan"} or len(style_valide(c)) != len(c):
            defauts.append(f"cuisine : {c!r} illisible (facade, poignees, plan)")
    return defauts


def defauts_des_joints_et_du_fini(c: dict) -> list[str]:
    """Les défauts des champs communs aux carreaux d'un sol et d'un mur : « joint_mm », « joint », « fini », « nuances_fortes »."""
    defauts = []
    j = c.get("joint_mm")
    if j is not None and (not isinstance(j, (int, float)) or isinstance(j, bool) or not JOINTS_MM[0] <= float(j) <= JOINTS_MM[1]):
        defauts.append(f"carreaux : joint de {j!r} mm (attendu : de {JOINTS_MM[0]:g} à {JOINTS_MM[1]:g})")
    if c.get("joint") is not None and c["joint"] not in TONS_DE_JOINT:
        defauts.append(f"carreaux : joint {c['joint']!r} (attendu : {' ou '.join(TONS_DE_JOINT)})")
    if c.get("fini") is not None and c["fini"] not in FINIS_DE_CARREAUX:
        defauts.append(f"carreaux : fini {c['fini']!r} (attendu : {', '.join(FINIS_DE_CARREAUX)})")
    if c.get("nuances_fortes") is not None and not isinstance(c["nuances_fortes"], bool):
        defauts.append("carreaux : « nuances_fortes » se dit par vrai ou faux")
    return defauts


def _defauts_des_bouts(o: dict, numeros: set[int]) -> list[str]:
    defauts = []
    for cote in ("gauche", "droite"):
        b = o.get(cote)
        if b is None:
            continue
        if not BOUT.match(str(b)):
            defauts.append(f"« {cote} » {b!r} illisible (coin, bord, cadre, g<n>, d<n> ou u<pixels>)")
        elif b[0] in "gd" and b[1:].isdigit() and int(b[1:]) not in numeros:
            defauts.append(f"« {cote} » renvoie au numéro {b[1:]}, inconnu")
    return defauts


def _bouts(o: dict, boites: dict[int, list[float]], propre: list[float]) -> dict | None:
    """Les bouts lus d'un meuble, prêts pour la géométrie : {"gauche": "coin" | "cadre" | abscisse en pixels, "droite": idem}.
    `propre` : le rectangle du meuble lui-même (« bord »)."""
    sortie = {}
    for cote in ("gauche", "droite"):
        b = o.get(cote)
        if b is None or not BOUT.match(str(b)):
            continue
        if b in ("coin", "cadre"):
            sortie[cote] = b
        elif b == "bord":
            sortie[cote] = float(propre[0 if cote == "gauche" else 2])
        elif b[0] == "u":
            sortie[cote] = float(b[1:])
        elif int(b[1:]) in boites:
            sortie[cote] = float(boites[int(b[1:])][0 if b[0] == "g" else 2])
    return sortie or None


def objets_lus(fiche: dict, liste: list[dict], manquants: bool = True, reunir: bool = True) -> list[dict]:
    """Les objets d'une photo tels que Claude les a compris : la liste numérotée d'Atelya (`liste` : numero, boite, note…)
    avec la sorte de Claude ; les « faux » et les doublons (« meme_que ») retirés ; les « manquants » ajoutés (rectangle
    approché : `approche` vrai, note 0,5). Un numéro que Claude n'a pas rempli garde ce que le détecteur croyait."""
    sortie = []
    lus = fiche.get("objets") or {}
    entieres: dict[int, list[float]] = {}
    for o in liste:
        l = lus.get(str(o["numero"])) or {}
        boite = list(o["boite"])
        if reunir and l.get("meme_que") is None:
            # les autres rectangles du MÊME objet (« meme_que ») en sont des morceaux : l'objet entier est leur réunion (un linéaire
            # de cuisine encadré en trois fois, un canapé en deux) — avant le 17/11/2026 ils étaient jetés et l'objet restait un bout
            for autre in liste:
                la = lus.get(str(autre["numero"])) or {}
                if la.get("meme_que") is not None and int(la["meme_que"]) == int(o["numero"]):
                    b = autre["boite"]
                    boite = [min(boite[0], b[0]), min(boite[1], b[1]), max(boite[2], b[2]), max(boite[3], b[3])]
        entieres[int(o["numero"])] = boite
    for o in liste:
        l = lus.get(str(o["numero"]))
        if l is None:
            sortie.append(objet_du_detecteur(o))
            continue
        if l.get("sorte") == "faux" or l.get("meme_que") is not None:
            continue
        lu = {"numero": o["numero"], "boite": entieres[int(o["numero"])], "note": o["note"], "sorte": l["sorte"], "forme": l.get("forme"),
              "couleur_dite": l.get("couleur"), "dit": l.get("note")}
        if (b := _bouts(l, entieres, lu["boite"])):
            lu["bouts"] = b
        if l.get("pied_cache"):
            lu["pied_cache"] = True
        sortie.append(lu)
    if manquants:
        for k, m in enumerate(fiche.get("manquants") or [], start=1):
            lu = {"numero": -k, "boite": [float(v) for v in m["boite"]], "note": 0.5, "sorte": m["sorte"], "forme": m.get("forme"),
                  "couleur_dite": m.get("couleur"), "dit": m.get("note"), "approche": True}
            if (b := _bouts(m, entieres, lu["boite"])):
                lu["bouts"] = b
            if m.get("pied_cache"):
                lu["pied_cache"] = True
            sortie.append(lu)
    return sortie


# ---------------------------------------------------------------- la fenêtre lue par son CADRE
BAIES = ("fenetre", "porte_fenetre")
MEME_FENETRE = 0.5  # part de la plus petite des deux surfaces (rectangle de l'objet, cadre lu) qu'elles ont en commun


def _surface(b) -> float:
    return max(0.0, float(b[2]) - float(b[0])) * max(0.0, float(b[3]) - float(b[1]))


def fenetres_par_leur_cadre(objets: list[dict], fenetres: list[dict], largeur: float | None = None, hauteur: float | None = None) -> list[dict]:
    """Les objets d'une photo, où chaque fenêtre dont la lecture des fenêtres (moteur/vitrages.py) a tracé le CADRE prend ce
    cadre pour rectangle (7/12/2026).

    Pourquoi : le rectangle d'une fenêtre vient le plus souvent du détecteur, qui n'en encadre qu'un morceau (un seul vantail,
    la vitre entre deux rideaux : 8 fenêtres sur 29 le 7/12/2026, ex. la chambre d'app-004, photo 12 : 87 px de large pour une
    fenêtre de 228 px). Ce rectangle sert de vérité au juge (la fenêtre de la maquette, juste, était notée « mal placée ») et
    de témoin à la largeur des baies. Le cadre, lui, est tracé à la main sur le tour de la menuiserie, coin par coin.

    Comment : pour chaque cadre lu, les objets « fenêtre » ou « porte-fenêtre » qui ont en commun avec lui au moins
    MEME_FENETRE de la plus petite des deux surfaces sont la même fenêtre : celui qui le recouvre le mieux prend le rectangle
    du cadre (borné à l'image ; l'ancien reste dans `boite_avant_cadre`), les autres, ses morceaux, sont retirés. Aucun objet
    n'est ajouté : une fenêtre que la lecture des objets n'a pas donnée reste hors de la liste. `objets` n'est pas modifié."""
    sortie = [dict(o) for o in objets]
    for f in fenetres or []:
        if not f.get("cadre"):
            continue
        xs, ys = [float(p[0]) for p in f["cadre"]], [float(p[1]) for p in f["cadre"]]
        r = [max(0.0, min(xs)), max(0.0, min(ys)), max(xs) if largeur is None else min(float(largeur), max(xs)),
             max(ys) if hauteur is None else min(float(hauteur), max(ys))]
        if _surface(r) <= 0:
            continue
        memes = []
        for o in sortie:
            if o.get("sorte") not in BAIES or o.get("par_le_cadre"):
                continue
            b = o["boite"]
            commun = _surface([max(b[0], r[0]), max(b[1], r[1]), min(b[2], r[2]), min(b[3], r[3])])
            if commun >= MEME_FENETRE * min(_surface(b), _surface(r)) > 0:
                memes.append((commun, o))
        if not memes:
            continue
        garde = max(memes, key=lambda t: t[0])[1]
        garde["boite_avant_cadre"], garde["boite"], garde["par_le_cadre"] = list(garde["boite"]), r, f.get("baie") or True
        sortie = [o for o in sortie if o is garde or not any(o is m for _, m in memes)]
    return sortie


# ---------------------------------------------------------------- sans Claude : ce que le détecteur croit (pour comparer)
# sorte du banc (moteur/fidelite_photos.VOCABULAIRE) → sorte de la lecture, quand la phrase du détecteur n'en dit pas plus
SORTE_DU_DETECTEUR = {"canape": "canape", "fauteuil": "fauteuil", "chaise": "chaise", "table": "table", "lit": "lit", "rangement": "rangement",
                      "tapis": "tapis", "lampe": "lampadaire", "plante": "plante", "luminaire": "suspension", "television": "television",
                      "tableau": "tableau", "miroir": "miroir", "cheminee": "cheminee", "radiateur": "radiateur", "rideaux": "rideaux",
                      "baie": "fenetre", "porte": "porte", "cuisine": "meuble_cuisine_bas", "electromenager": "electromenager",
                      "lavabo": "lavabo", "baignoire": "baignoire", "douche": "douche", "wc": "wc"}


def objet_du_detecteur(o: dict) -> dict:
    """Un objet de la liste numérotée, avec la sorte que le DÉTECTEUR lui donne (sa phrase si elle est précise, sinon sa sorte)."""
    from moteur.meubles_photos import CATEGORIE_DE

    sorte = CATEGORIE_DE.get(o.get("phrase")) or SORTE_DU_DETECTEUR.get(o.get("detecteur"), "autre")
    return {"numero": o["numero"], "boite": o["boite"], "note": o["note"], "sorte": sorte, "forme": None, "couleur_dite": None, "dit": None}


def objets_du_detecteur(liste: list[dict]) -> list[dict]:
    """La même liste SANS lecture de Claude : chaque rectangle garde ce que le détecteur croit (la référence de l'essai)."""
    return [objet_du_detecteur(o) for o in liste]


# ---------------------------------------------------------------- lectures notées à la main (à la place du service payant)
def _mots(texte: str, liste: tuple[str, ...]) -> str | None:
    bas = f" {texte.lower()} "
    return next((m for m in liste if re.search(rf"(?<![\w']){re.escape(m)}(?![\w])", bas)), None)


def _sans_les_pieds(dit: str) -> str:
    """La note sans ses morceaux qui parlent des PIEDS (« chaise brun, cuir, pieds bois clair » → « chaise brun, cuir ») : la
    couleur d'un meuble n'est jamais celle de ses pieds (3/12/2026 : la consigne demande maintenant les pieds)."""
    return ",".join(m for m in dit.split(",") if not re.match(r"\s*(sur\s+)?pieds?\b", m.lower()))


def _reperes(dit: str) -> tuple[str, dict]:
    """« gris, linéaire du fond {g=d4 d=coin pied} » → (« gris, linéaire du fond », {"gauche": "d4", "droite": "coin", "pied_cache": True})."""
    m = re.search(r"\{([^}]*)\}", dit)
    if not m:
        return dit.strip(), {}
    champs: dict = {}
    for mot in m.group(1).split():
        if mot == "pied":
            champs["pied_cache"] = True
        elif mot == "entier":  # le rectangle montre le meuble d'un bout à l'autre
            champs["gauche"] = champs["droite"] = "bord"
        elif mot[:2] in ("g=", "d="):
            champs["gauche" if mot[0] == "g" else "droite"] = mot[2:]
        else:
            raise ValueError(f"repère illisible : {mot!r} dans {dit!r}")
    return (dit[:m.start()] + dit[m.end():]).strip(), champs


def rangees_depuis_notes(texte: str) -> list[dict]:
    """« vers12 : coin colonne(4) bas*(24) coin ; gauche12 : cadre colonne(3) colonne angle » → le champ `rangees` d'une fiche."""
    sortie = []
    for morceau in (m.strip() for m in texte.split(";")):
        if not morceau:
            continue
        mur, _, reste = morceau.partition(":")
        m = MUR_DE_RANGEE.match(mur.strip())
        if not m:
            raise ValueError(f"mur de rangée illisible : {mur!r}")
        suite = []
        for mot in reste.split():
            e = ELEMENT_DE_RANGEE.match(mot)
            if not e:
                raise ValueError(f"élément de rangée illisible : {mot!r} dans {morceau!r}")
            el: dict = {"sorte": SORTES_DE_RANGEE[e.group(1)]}
            if e.group(2):
                el["reste"] = True
            if e.group(3):
                el["modules"] = float(e.group(3))
            if e.group(4):
                el["numeros"] = [int(v) for v in e.group(4).split(",")]
            suite.append(el)
        mur = {"repere": m.group(1), "numero": int(m.group(2))}
        if m.group(3):
            mur["saut"] = int(m.group(3))
        sortie.append({"mur": mur, "suite": suite})
    return sortie


CORNICHES_DITES = ("aucune", "simple", "moulure")
PLINTHES_DITES = ("aucune", "bois", "carrelage")
SORTES_DE_MURS = ("peinture", "faience", "carrelage", "boiserie", "papier_peint", "brique", "pierre", "miroir")
ETENDUES_DE_MURS = ("credence", "soubassement")
CARRELES = ("faience", "carrelage")  # les sortes de murs qui ont des carreaux
POSES_DE_CARREAUX_DE_MUR = ("droite", "decalee")
COTES_D_UN_CARREAU_M = (0.02, 1.2)


def defauts_des_carreaux_d_un_mur(m: dict) -> list[str]:
    """Les défauts du champ `carreaux` d'un mur lu ({"largeur_m", "hauteur_m", "pose", "nuances"} ; liste vide = bon)."""
    c = m.get("carreaux")
    if c is None:
        return []
    if not isinstance(c, dict):
        return ["« carreaux » : il faut {largeur_m, hauteur_m, pose, nuances}"]
    defauts = []
    if m.get("sorte", "peinture") not in CARRELES:
        defauts.append(f"« carreaux » ne se dit que d'une faïence ou d'un carrelage (ici : {m.get('sorte', 'peinture')})")
    lo, hi = COTES_D_UN_CARREAU_M
    for cote in ("largeur_m", "hauteur_m"):
        v = c.get(cote)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not lo <= float(v) <= hi:
            defauts.append(f"« carreaux » : {cote} {v!r} (attendu : un nombre de {lo} à {hi} m)")
    if c.get("pose") is not None and c["pose"] not in POSES_DE_CARREAUX_DE_MUR:
        defauts.append(f"« carreaux » : pose {c['pose']!r} (attendu : {', '.join(POSES_DE_CARREAUX_DE_MUR)})")
    if c.get("nuances") is not None and not isinstance(c["nuances"], bool):
        defauts.append("« carreaux » : « nuances » se dit par vrai ou faux")
    return defauts + defauts_des_joints_et_du_fini(c)


def defauts_des_murs(fiche: dict) -> list[str]:
    """Les défauts des champs `murs` et `blanc` d'une fiche (liste vide = bons). `murs` : les pans qui ne sont pas blancs,
    chacun {"point": [x, y] (un pixel du mur), "sorte", "couleur" (ses mots), "carreaux" (la taille lue des carreaux d'une
    faïence ou d'un carrelage : `defauts_des_carreaux_d_un_mur`), et s'il ne couvre qu'une partie du mur
    "de" / "a" (ses deux bouts, en pixels) ou "etendue" (« credence », « soubassement »)} ; `blanc` : [x, y], un pixel BLANC de
    la même photo (plafond ou mur blanc), l'étalon de la couleur (moteur/murs_photos.py)."""
    defauts = []
    if fiche.get("corniche") is not None and fiche["corniche"] not in CORNICHES_DITES:
        defauts.append(f"corniche {fiche['corniche']!r} (attendu : {', '.join(CORNICHES_DITES)})")
    if fiche.get("plinthes") is not None and fiche["plinthes"] not in PLINTHES_DITES:
        defauts.append(f"plinthes {fiche['plinthes']!r} (attendu : {', '.join(PLINTHES_DITES)})")
    def point(p) -> bool:
        return isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(v, (int, float)) for v in p)
    if fiche.get("blanc") is not None and not point(fiche["blanc"]):
        defauts.append("« blanc » : il faut un point [x, y]")
    for k, m in enumerate(fiche.get("murs") or [], start=1):
        if not isinstance(m, dict) or not point(m.get("point")):
            defauts.append(f"mur {k} : il faut un « point » [x, y]")
            continue
        if m.get("sorte", "peinture") not in SORTES_DE_MURS:
            defauts.append(f"mur {k} : sorte {m.get('sorte')!r} (attendu : {', '.join(SORTES_DE_MURS)})")
        if m.get("etendue") is not None and m["etendue"] not in ETENDUES_DE_MURS:
            defauts.append(f"mur {k} : étendue {m['etendue']!r} (attendu : {', '.join(ETENDUES_DE_MURS)})")
        if (m.get("de") is None) != (m.get("a") is None) or any(m.get(c) is not None and not point(m[c]) for c in ("de", "a")):
            defauts.append(f"mur {k} : « de » et « a » vont ensemble, chacun un point [x, y]")
        defauts += [f"mur {k} : {d}" for d in defauts_des_carreaux_d_un_mur(m)]
    if fiche.get("murs") and any(m.get("sorte", "peinture") == "peinture" for m in fiche["murs"] if isinstance(m, dict)) and not fiche.get("blanc"):
        defauts.append("des murs peints sont dits, mais aucun « blanc » n'est montré sur cette photo")
    return defauts


def fiche_depuis_notes(objets: str, sol: str | None = None, manquants: str = "", rangees: str = "", murs: list | None = None,
                       blanc: list | None = None, corniche: str | None = None, plinthes: str | None = None,
                       cuisine: dict | str | None = None, sol_couleur: list | None = None,
                       sol_couleur_autre: list | None = None, sol_carreaux: str | None = None, sol_sens: str | None = None,
                       sol_lames: str | None = None, sol_trait: list | None = None, sol_marches: int | None = None) -> dict:
    """Une fiche lecture-photos/0.1 depuis des notes courtes (verites/<logement>/lecture_des_photos.py) :
    - objets : « 1 canape bleu ; 2 table ronde, bois ; 3 = 1 ; 4 faux » (numéro, sorte, puis ce qu'on en dit ; « = n » : même objet) ;
    - sol : « lames », ou « lames + carreaux » si la pièce a deux sols ; sol_couleur, sol_couleur_autre : [r, v, b] de 0 à 255,
      la couleur du sol (et du second sol) hors reflets et ombres ; sol_carreaux : « hexagones 20 », « carres 60 »,
      « carres 16 nuances » (la forme des carreaux, leur largeur en centimètres, « nuances » s'ils ne sont pas tous pareils) ;
      sol_sens : « fond » ou « travers » ; sol_trait : [[x1, y1], [x2, y2]], les deux bouts du bord long d'une lame, en pixels ;
      sol_marches : de combien de marches le sol de la pièce montrée est plus haut que celui de la pièce voisine ;
    - manquants : « radiateur 0,600,215,790 ; canape 0,660,250,803 gris »."""
    fiche: dict = {"objets": {}, "sol": {"famille": None, "uniforme": True}, "manquants": []}
    for morceau in (m.strip() for m in objets.split(";")):
        if not morceau:
            continue
        numero, _, reste = morceau.partition(" ")
        reste = reste.strip()
        if reste.startswith("="):
            fiche["objets"][numero] = {"meme_que": int(reste[1:].strip())}
            continue
        sorte, _, dit = reste.partition(" ")
        dit, champs = _reperes(dit)
        o = {"sorte": sorte, **champs}
        if dit.strip():
            o["note"] = dit.strip()
            if (c := _mots(_sans_les_pieds(dit), COULEURS_DITES)):
                o["couleur"] = c
            if (f := _mots(dit, FORMES_DITES)):
                o["forme"] = f
        fiche["objets"][numero] = o
    if sol:
        familles = [f.strip() for f in sol.split("+")]
        fiche["sol"] = {"famille": familles[0], "uniforme": len(familles) == 1}
        if len(familles) > 1:
            fiche["sol"]["autre_famille"] = familles[1]
        if sol_couleur is not None:
            fiche["sol"]["couleur"] = list(sol_couleur)
        if sol_couleur_autre is not None:
            fiche["sol"]["couleur_autre"] = list(sol_couleur_autre)
        if sol_carreaux:
            fiche["sol"]["carreaux"] = carreaux_depuis_notes(sol_carreaux)
        if sol_sens:
            fiche["sol"]["sens"] = sol_sens
        if sol_trait:
            fiche["sol"]["trait"] = [[float(c) for c in p] for p in sol_trait]
        if sol_marches:
            fiche["sol"]["marches"] = sol_marches
        if sol_lames:  # « 7 marquees » : largeur en centimètres, puis « unies » ou « marquees » (facultatif)
            mots = sol_lames.split()
            fiche["sol"]["lames"] = {"largeur_m": round(float(mots[0].replace(",", ".")) / 100.0, 3),
                                     **({"nuances": mots[1]} if len(mots) > 1 else {})}
    for morceau in (m.strip() for m in manquants.split(";")):
        if not morceau:
            continue
        sorte, boite, *dit = morceau.split(" ", 2)
        champs: dict = {}
        if dit:
            dit[0], champs = _reperes(dit[0])
        m = {"sorte": sorte, "boite": [int(v) for v in boite.split(",")], **champs}
        if dit and dit[0].strip():
            m["note"] = dit[0].strip()
            if (c := _mots(_sans_les_pieds(dit[0]), COULEURS_DITES)):
                m["couleur"] = c
            if (f := _mots(dit[0], FORMES_DITES)):
                m["forme"] = f
        fiche["manquants"].append(m)
    if rangees.strip():
        fiche["rangees"] = rangees_depuis_notes(rangees)
    if murs:  # les pans de murs qui ne sont pas blancs, et le blanc qui sert d'étalon (moteur/murs_photos.py, 30/11/2026)
        fiche["murs"] = [dict(m) for m in murs]
    if blanc:
        fiche["blanc"] = list(blanc)
    if corniche:  # la moulure du plafond de la pièce du photographe, et ses plinthes (moteur/murs_photos.py)
        fiche["corniche"] = corniche
    if plinthes:
        fiche["plinthes"] = plinthes
    if cuisine:  # le style de la cuisine (moteur/style_cuisine.py) : « cadre boutons plan=bois clair » ou un dict
        fiche["cuisine"] = cuisine_depuis_notes(cuisine) if isinstance(cuisine, str) else dict(cuisine)
    return fiche


def carreaux_depuis_notes(texte: str) -> dict:
    """« hexagones 20 » → {"pose": "hexagones", "taille_m": 0.2} ; « carres 16 nuances » → {…, "nuances": True} ;
    « carres 20 nuances fortes mat joint:8 joint:clair » → {…, "nuances_fortes": True, "fini": "mat", "joint_mm": 8.0,
    "joint": "clair"} ; « carres 20 terre_cuite » → {…, "matiere": "terre_cuite"}."""
    c: dict = {}
    for mot in texte.split():
        if mot in POSES_DE_CARREAUX:
            c["pose"] = mot
        elif mot == "nuances":
            c["nuances"] = True
        elif mot == "fortes":
            c["nuances"] = c["nuances_fortes"] = True
        elif mot in FINIS_DE_CARREAUX:
            c["fini"] = mot
        elif mot in MATIERES_DE_CARREAUX:
            c["matiere"] = mot
        elif mot.startswith("joint:"):
            valeur = mot.partition(":")[2]
            if valeur.replace(",", ".").replace(".", "", 1).isdigit():
                c["joint_mm"] = float(valeur.replace(",", "."))
            else:
                c["joint"] = valeur  # un mot inconnu : le contrôle le dira
        elif mot.replace(",", ".").replace(".", "", 1).isdigit():
            c["taille_m"] = round(float(mot.replace(",", ".")) / 100.0, 3)
        else:
            c.setdefault("pose", mot)  # un mot inconnu : le contrôle le dira
    return c


def cuisine_depuis_notes(texte: str) -> dict:
    """« cadre boutons plan=bois clair » → {"facade": "cadre", "poignees": "boutons", "plan": "bois clair"}."""
    from moteur.style_cuisine import FACADES, POIGNEES

    s: dict = {}
    avant, _, plan = texte.partition("plan=")
    for mot in avant.split():
        if mot in FACADES:
            s["facade"] = mot
        elif mot in POIGNEES:
            s["poignees"] = mot
    if plan.strip():
        s["plan"] = plan.strip()
    return s


def lecture_depuis_notes(notes: dict[str, dict]) -> dict:
    """Toutes les photos d'un logement : {photo: {"objets": …, "sol": …, "manquants": …}} → {"schema", "photos": {photo: fiche}}."""
    return {"schema": SCHEMA, "photos": {nom: fiche_depuis_notes(n.get("objets", ""), n.get("sol"), n.get("manquants", ""), n.get("rangees", ""),
                                                                 murs=n.get("murs"), blanc=n.get("blanc"),
                                                                 corniche=n.get("corniche"), plinthes=n.get("plinthes"),
                                                                 cuisine=n.get("cuisine"), sol_couleur=n.get("sol_couleur"),
                                                                 sol_couleur_autre=n.get("sol_couleur_autre"),
                                                                 sol_carreaux=n.get("sol_carreaux"), sol_sens=n.get("sol_sens"),
                                                                 sol_lames=n.get("sol_lames"), sol_trait=n.get("sol_trait"),
                                                                 sol_marches=n.get("sol_marches"))
                                         for nom, n in notes.items()}}
