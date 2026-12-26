r"""LES MOULURES LUES SUR LES PHOTOS : ce qu'on demande à la lecture, son contrôle, et ce qu'elle change au logement (26/12/2026).

Pourquoi. Décision de NT, 26/12/2026 : « dessine les moulures d'après les photos ». L'œil dit la SUITE des traits et NOMME les lignes qu'il voit ; Atelya
en calcule les tailles (outils/lecture_photos/preparer_moulures.py, moteur/coupe_moulure.py). Une taille lue à l'œil sur une seule photo est fausse : les deux
premières corniches d'app-004 l'étaient, trois fois trop peu avancées.

Format « moulures-photos/0.1 » : {"format": …, "pieces": {"sejour_1": {"corniche": {…}, "plinthes": {…}, "moulures": [{…}]}}}. Chaque
chose a les champs du logement (moteur/logement.py : Corniche, Plinthes, Cimaise, Cadres, Lambris, CadrePlafond, Caissons, Rosace, Encadrement,
Pilastre, Ornement), sans « statut » ni « source », et en plus :
    photos      les photos où on la voit ; confiance (0 à 1) ; note (texte libre)
et, pour une corniche ou une plinthe dont on dit les traits :
    au_bout     dans un trait : le nom de la ligne où il finit, s'il finit sur une ligne qui se voit
    lignes      {"photo-03 cote 9": {nom : centimètres sur l'angle déplié}} : où tombe chaque ligne nommée le long de ce mur ; ou deux de ses points,
                [[x, y], [x, y]], en pixels de la photo, quand la bande dépliée est de travers
    coins       {"photo-08 angle 10": {"bord": x, "points": {nom : [x, y]}}} : où elle tombe dans cet angle, en pixels de la photo
    comme       le nom d'une autre pièce : le même profil qu'elle (seuls « lignes » et « coins » sont alors à dire ici)
    replacees   {numéro du coin : millimètres} : ses coins remis à leur place sur la clarté moyenne (outils/lecture_photos/clarte_corniche.py)
    murs        d'une corniche : [3, 4, 5], les numéros des seuls côtés de la pièce qui la portent (absent : tous)
et, pour ce dont le relief se prend sur les photos, sans modèle connu : « a_relever » : true
    dans le motif d'un trait (une frise ; son « pas » à côté) : outils/lecture_photos/relief_frise.py
    dans une rosace, avec « vues » : [{"photo", "centre", "bord", "cache"}] (pixels de la photo) : outils/lecture_photos/relief_rosace.py
Deux noms sont réservés : « mur », la ligne où la moulure quitte le mur ; « plafond » (« sol » pour une plinthe), celle où elle y finit.
Une pièce ou un champ absent : pas vu. {"choix": "aucune"} : vu, il n'y en a pas.

    controler(lecture, logement) → ses défauts ;  appliquer(logement, lecture) → (logement, ce qui a été posé)
"""
from __future__ import annotations

import copy

from pydantic import TypeAdapter, ValidationError

from moteur import habillage
from moteur.coupe_moulure import AU_BOUT, AU_MUR
from moteur.logement import Corniche, MoulurePosee, Plinthes
from moteur.moulures import BAGUETTES, CORNICHES, MOTIFS, PLINTHES, ROSACES
from moteur.ornements import ORNEMENTS

VERSION = "0.4.0"
FORMAT = "moulures-photos/0.1"
DE_LA_LECTURE = ("photos", "note", "confiance", "lignes", "coins", "comme", "mesure", "replacees", "vues")  # ce que la lecture (et sa mesure) dit en plus des champs du logement
LOIN = 60.0  # cm : une ligne plus loin de l'angle n'est pas de cette moulure


def consigne() -> str:
    return (
        "Les images d'UNE pièce. Le but : la FORME de chaque moulure, assez juste pour qu'on la reconnaisse à côté de la photo. Tu dis la suite de ses traits et tu "
        "NOMMES les lignes que tu vois ; Atelya calcule les tailles.\n"
        "1. LES ANGLES D'ABORD, « …-haut-coin-… » (corniche) et « …-bas-coin-… » (plinthe) : la photo telle quelle, de près, là où deux murs se rencontrent, puis la "
        "même au contraste renforcé. Sur un angle SAILLANT (un coffre de cheminée), le bord de la moulure se découpe : c'est sa COUPE, vue par la tranche. Sur un "
        "angle rentrant, chaque ligne d'un mur fait un coude pour rejoindre celle de l'autre : les coudes, reliés, sont la coupe. Y lire la suite des ressauts, "
        "des gorges et des baguettes. Attention : une baguette peut PENDRE du plafond, loin du mur, au bout d'une grande gorge. Mieux encore, dans un logement refait : là où la "
        "moulure vient MOURIR contre un mur vu de face (une cloison ajoutée, le bout d'un placard), c'est sa vraie coupe, à l'échelle de ce mur ; un bord saillant, lui, l'élargit de 1,4.\n"
        "2. LES MURS, « …-haut-1 »… et « …-bas-1 »… : l'angle du mur et du plafond (du sol) déplié le long d'un mur. Trait rouge : l'angle lui-même, le plus souvent "
        "caché derrière la moulure. Centimètres négatifs : sur le mur ; positifs : sur le plafond (le sol). De gauche à droite : la photo, sa moyenne le long du mur, la "
        "même au contraste renforcé, la courbe de clarté, puis chaque ligne trouvée et ses centimètres : lignes sombres (bleu : une rainure, un creux sous un "
        "filet), bords (gris : une face claire en touche une sombre), lignes claires (orange : une arête qui accroche la lumière). Il y en a trop : tu choisis. "
        "Les mêmes nombres sont dans « lignes », à côté des noms des images. Un point qui avance de 10 cm sous le plafond et un point du mur 4 cm plus bas peuvent tomber "
        "au même endroit : ces centimètres ne sont donc PAS des tailles, il faut plusieurs murs, ou un angle, pour les séparer.\n"
        "3. NOMMER. La même suite de lignes revient sur tous les murs d'une moulure. Donner un nom court à chacune de celles que tu reconnais (« rainure du bas », « bord de "
        "la baguette »…), et le même nom partout où tu la revois : « lignes » : {\"photo-03 cote 9\" (le début du titre de l'image) : {nom : centimètres, recopiés}}, "
        "sur au moins trois murs, vus de près et de loin. Une bande dont les lignes sont de travers : son appareil était mal connu ; y dire plutôt deux points de la ligne, "
        "[[x, y], [x, y]], en pixels de la photo, lus sur les deux règles des images d'angle, loin l'un de l'autre. « coins » : {\"photo-08 angle 10\" : {\"bord\" : x de l'arête verticale des deux murs, \"points\" : {nom : [x, y]}}}, en pixels "
        "de la photo, lus sur les deux règles, au demi-pixel si possible : sur un angle saillant, le point du bord de la coupe où cette ligne finit. Noms réservés : « mur », la ligne "
        "où la moulure quitte le mur ; « plafond » (« sol » pour une plinthe), celle où elle y finit. Une ligne dont tu n'es pas sûr : ne pas la nommer à cet endroit. "
        "Mieux vaut six lignes sûres sur quatre murs que quinze sur un seul.\n"
        "4. LES TRAITS. « profil » : {\"traits\" : […], \"hauteur\", \"avancee\" (en mètres, à peu près)}. Une corniche se dit du MUR (en bas) au PLAFOND, une plinthe du MUR (en haut) "
        "au SOL ; chaque trait : {\"forme\", \"long\" : de combien il avance le long du mur (négatif : il revient en arrière, comme le dedans d'une baguette qui pend du plafond), "
        "\"avance\" : de combien il s'écarte du mur, \"au_bout\" : le nom de la ligne où il finit, s'il finit sur une ligne nommée}, dans une unité quelconque. Formes : « droit » "
        "(long = 0 : un dessous plat ; avance = 0 : une bande debout ; les deux : un biseau), « creux » (quart de rond qui rentre), « bombe » (quart de rond qui dépasse), "
        "« doucine » (un S : bombé contre le mur, creux à son bord), « talon » (le S inverse), « boudin » (demi-rond qui dépasse), « scotie » (demi-rond creusé). Un ressaut "
        "ordinaire : un droit couché, puis un droit debout. Le profil commence par quitter le mur (un trait couché) et finit au plafond (au sol). Une rainure fine : un droit qui "
        "rentre de 2 mm, un droit de 2 mm, un droit qui ressort. Entre deux lignes nommées, les traits gardent leurs proportions : les soigner. Si l'on voit seulement "
        f"qu'elle est moulurée, « famille » à la place des traits : {', '.join(CORNICHES)} (plinthe : {', '.join(PLINTHES)}). La même moulure qu'une autre pièce : "
        "« comme » : cette pièce, avec les « lignes » et les « coins » d'ici : elles seront mesurées ensemble, et c'est bien plus sûr.\n"
        "5. VÉRIFIER : « finir_moulures.py » mesure et dessine tout ; REGARDER « moulures/a-regarder ». « …-controle-… » : les arêtes dessinées doivent suivre celles de la photo, dans "
        "les angles surtout. Une ligne « à relire » est mal nommée ; une ligne de la photo sans arête : il manque un trait. Un angle où la coupe tombe à côté, et que tu n'avais pas "
        "relevé : y relever les mêmes lignes ; c'est lui qui apprend le plus. « clarte-… » : la clarté moyenne en travers de la moulure, la photo et la coupe l'une sur l'autre ; un coin "
        "qui tombe à côté : « replacees », à côté de « profil » : {\"3\" (le numéro du coin) : sa nouvelle place, en millimètres sur l'image}. Puis la même commande.\n"
        "Pour chaque pièce, dire seulement ce qui se voit :\n"
        "- corniche : « choix » : « aucune » (angle vif), « simple » (une bande ou une gorge unie), « moulure » (plusieurs ressauts, une frise) ; « profil », « lignes », « coins ». Dans un "
        "logement refait, elle ne court souvent que sur les murs anciens : si un mur qu'on voit bien n'en a pas (une cloison ajoutée, un coin cuisine), « murs » : [3, 4, 5], les numéros des "
        "seuls côtés qui la portent (« cote 3 » dans le titre des images) ; un mur jamais vu : comme celui qu'il prolonge.\n"
        "- plinthes : « choix » : « bois » (peinte ou non), « carrelage », « aucune » ; « profil », « lignes », « coins » ; « couleur » [r, v, b] si elle n'est pas blanche. Elle avance "
        "de 1 à 2 cm ; vue d'en haut, son dessus se voit.\n"
        "- motif : sur le trait qui le porte (ou sur le profil d'une famille), quand un dessin se répète le long de la moulure : « genre » : "
        f"{', '.join(MOTIFS)} ; « pas » : d'un motif au suivant, en mètres (en compter dix). Un motif qui ne ressemble à aucun : « dessin » : UN pas, en "
        "lignes de chiffres du haut vers le bas et de gauche à droite, 0 au fond, 9 le plus en relief, une colonne tous les 3 à 5 mm. Les images « …-motifs » et "
        "« motifs », à côté des noms des images : ce qu'Atelya a trouvé qui se répète, où, son pas mesuré (le reprendre), la photo de près, la moyenne "
        "de tous les motifs (bien plus nette qu'un seul) et un dessin proposé : clair = en relief. Reconnaître un genre sur la moyenne ; sinon reprendre le "
        "dessin proposé, corrigé à l'œil. Rien n'a été trouvé et l'on voit une frise : la dire quand même. Une frise à feuillage, à rinceaux, ou qui ne ressemble à aucun genre : ne pas la "
        "dessiner ; dire son « pas » et « a_relever » : true, sur le trait qui la porte : son vrai relief se prend sur les photos, quel que soit le modèle.\n"
        "- moulures : une liste ; « sorte » : « cimaise » (moulure couchée sur le mur : « bas », sa hauteur depuis le sol ; « profil »), « cadres » (des "
        "rectangles de moulure sur les murs : « bas », « haut », « largeur » ou « largeurs » (leur rythme), « ecart », « marge », « coins » : droits, "
        "rentrants, creux ou arrondis ; « profil » : du dehors du cadre vers le dedans), « lambris » (lames de bois : « bas », « haut », « pas »), "
        "« cadre_plafond » (« retrait » des murs), « caissons » (« colonnes », « rangs », « poutre »), « encadrement » (autour des fenêtres : « bas » : sol, appui ou tour ; "
        "« profil » du dehors vers la fenêtre ; « ouvertures » si ce n'est pas toutes), « pilastre » (montant plat en relief : « places », des points du plan au pied du mur ; « largeur », « avancee », « socle », "
        "« chapiteau », « cannelures » : leur nombre), « ornement » (une pièce de staff seule : « sur » : mur ou plafond ; « places » ; « bas » au mur ; "
        f"« largeur », « hauteur » ; « genre » : {', '.join(ORNEMENTS)}, ou « dessin » en lignes de chiffres comme un motif). "
        f"Le profil d'une cimaise, d'un cadre ou d'un encadrement : « traits », ou « famille » : {', '.join(BAGUETTES)}. Si seul un mur en porte : « de » "
        "et « a », deux points du plan à ses bouts. « …-murs » : chaque mur vu de face, gradué en mètres (cadres, cimaise, pilastres, encadrements) ; « …-plafond » : le "
        "plafond vu de face, en mètres dans le repère du plan.\n"
        "- une ROSACE au plafond, simple ou à dessin (feuillage, godrons, fleurs…) : dans la même liste, « sorte » : « rosace ». N'en chercher NI le modèle NI les anneaux : son vrai "
        "relief se prend sur les photos. « a_relever » : true ; « vues » : [{« photo », « centre » : [x, y], son milieu ; « bord » : [x, y], un point de son contour ; « cache »}], en "
        "pixels de la photo, lus sur les deux règles des images « …-plafond-photo-… » : toutes les photos où elle fait plus de 45 pixels. Deux rosaces au même dessin : dans la "
        "même liste de vues. « cache » : le tour de ce qui la cache (la lampe, son fil, sa coupelle), [[[x, y], …], …], ou [] ; ne le dire que lorsqu'une image « …-rosace-… », la "
        "photo de près, te le demande. « nombre » : combien de fois son dessin se répète, si tu l'as compté. Trop petite ou trop floue partout : sans « a_relever », les mêmes "
        f"« vues », « diametre », « epaisseur » (en mètres) et « famille » : {', '.join(ROSACES)}.\n"
        "- photos : où on la voit ; confiance : 0 à 1. Ne rien inventer : un reflet, une ombre, une tringle, un câble ne sont pas des moulures."
    )


def completer(lecture: dict) -> dict:
    """La même lecture, où chaque corniche ou plinthe dite « comme » celle d'une autre pièce en porte le profil."""
    lecture = copy.deepcopy(lecture)
    pieces = lecture.get("pieces") or {}
    for dit in pieces.values():
        for champ in ("corniche", "plinthes"):
            modele = ((pieces.get((dit.get(champ) or {}).get("comme")) or {}).get(champ)) or {}
            if modele.get("profil") and not dit[champ].get("profil"):
                dit[champ] = {**{k: copy.deepcopy(modele[k]) for k in ("choix", "profil", "couleur") if k in modele}, **dit[champ]}
    return lecture


def _lignes_nommees(nom: str, d: dict) -> list[str]:
    """Les défauts des lignes que la lecture nomme."""
    if d.get("comme") and not d.get("profil"):
        return [f"{nom} : « comme » {d['comme']} : cette pièce n'a pas de profil à donner"]
    releves = {**(d.get("lignes") or {}), **{ou: (q.get("points") or {}) for ou, q in (d.get("coins") or {}).items()}}
    bouts = [t["au_bout"] for t in ((d.get("profil") or {}).get("traits") or []) if t.get("au_bout")]
    defauts = [f"{nom} : « {n} » finit deux traits" for n in sorted({b for b in bouts if bouts.count(b) > 1})]
    if releves and not bouts:
        defauts.append(f"{nom} : des lignes sont relevées, mais aucun trait ne dit où il finit (« au_bout »)")
    vus = {n for q in releves.values() for n in q}
    defauts += [f"{nom} : « {n} » finit un trait mais n'est relevée nulle part" for n in dict.fromkeys(bouts) if n not in vus]
    defauts += [f"{nom} : « {n} » est relevée mais ne finit aucun trait" for n in sorted(vus - {*bouts, *AU_MUR, *AU_BOUT})] if bouts else []
    nombre = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)  # noqa: E731
    point = lambda p: isinstance(p, (list, tuple)) and len(p) == 2 and all(nombre(c) for c in p)  # noqa: E731
    deux = lambda q: isinstance(q, (list, tuple)) and len(q) == 2 and all(point(p) for p in q) and max(abs(a - b) for a, b in zip(*q)) >= 20  # noqa: E731
    defauts += [f"{nom}, {ou} : « {n} » : des centimètres depuis l'angle, {LOIN:.0f} au plus ; ou deux points de la photo, [[x, y], [x, y]], à 20 pixels au moins l'un de l'autre"
                for ou, q in (d.get("lignes") or {}).items() for n, cm in q.items() if not (deux(cm) or nombre(cm) and abs(cm) <= LOIN)]
    for ou, q in (d.get("lignes") or {}).items():
        range_ = sorted((cm, n) for n, cm in q.items() if nombre(cm))
        defauts += [f"{nom}, {ou} : « {a} » et « {b} » sont la même ligne ({x} cm) : n'en nommer qu'une ici" for (x, a), (y, b) in zip(range_, range_[1:]) if y - x < 0.15]
    defauts += [f"{nom}, {ou} : « {n} » : deux pixels, [x, y]" for ou, q in (d.get("coins") or {}).items() for n, xy in (q.get("points") or {}).items() if not point(xy)]
    return defauts


def _vues_de_la_rosace(nom: str, m: dict) -> list[str]:
    """Les défauts de ce que l'œil dit de la place d'une rosace sur les photos."""
    point = lambda p: isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in p)  # noqa: E731
    vues = m.get("vues")
    if not isinstance(vues, list) or not vues or not all(isinstance(q, dict) for q in vues):
        return [f"{nom} : « vues » : la liste des photos où on la voit, [{{photo, centre, bord, cache}}]"]
    defauts = []
    for q in vues:
        ou = f"{nom}, {q.get('photo')}"
        if not isinstance(q.get("photo"), str) or not point(q.get("centre")) or not (q.get("bord") is None or point(q["bord"])):
            defauts.append(f"{ou} : « photo », « centre » et « bord » : un nom et deux points, [x, y] en pixels de la photo")
        if not isinstance(q.get("cache", []), list) or not all(isinstance(tour, list) and len(tour) >= 3 and all(point(p) for p in tour) for tour in q.get("cache", [])):
            defauts.append(f"{ou} : « cache » : une liste de tours, chacun d'au moins trois points [x, y] ; [] si rien ne la cache")
    return defauts


def _sans_les_mots_de_la_lecture(d: dict) -> dict:
    """Ce que garde le logement. Une frise « a_relever » dont le relief n'a pas (encore) été pris sur les photos : sa bande reste lisse."""
    q = {**{k: v for k, v in d.items() if k not in DE_LA_LECTURE}, "statut": "estime", "source": _source(d), "confiance": d.get("confiance", 0.7)}
    if isinstance(q.get("profil"), dict) and q["profil"].get("traits"):
        q["profil"] = {**q["profil"], "traits": [{k: v for k, v in t.items() if k != "au_bout" and not (k == "motif" and isinstance(v, dict) and v.get("a_relever"))}
                                                 for t in q["profil"]["traits"]]}
    return q


def des_numeros(murs) -> bool:
    """« murs » est-il encore dit par des numéros de côtés, comme sur les images ? (preparer_moulures.mesurer les écrit en points)"""
    return isinstance(murs, list) and bool(murs) and all(isinstance(r, int) and not isinstance(r, bool) and r >= 0 for r in murs)


def _source(d: dict) -> str:
    return f"photos ({', '.join(d['photos'])})" if d.get("photos") else "photos"


def controler(lecture: dict, logement: dict) -> list[str]:
    """Les défauts d'une lecture des moulures (liste vide = bonne)."""
    defauts = [] if lecture.get("format") == FORMAT else [f"format {lecture.get('format')!r} au lieu de {FORMAT!r}"]
    connues, lecture = {p["id"] for p in logement["pieces"]}, completer(lecture)
    formes = {"corniche": TypeAdapter(Corniche), "plinthes": TypeAdapter(Plinthes)}
    for piece, dit in (lecture.get("pieces") or {}).items():
        if piece not in connues:
            defauts.append(f"{piece} : pièce inconnue du logement")
        if autres := sorted(set(dit) - {*formes, "moulures", "note"}):
            defauts.append(f"{piece} : champ(s) inconnu(s) : {', '.join(autres)}")
        a_voir = [(f"{piece}, {champ}", forme, dit[champ]) for champ, forme in formes.items() if dit.get(champ)]
        defauts += [q for champ in formes if dit.get(champ) for q in _lignes_nommees(f"{piece}, {champ}", dit[champ])]
        for k, m in enumerate(dit.get("moulures") or [], start=1):
            if m.get("sorte") == "rosace" and ("vues" in m or m.get("a_relever")):
                defauts += _vues_de_la_rosace(f"{piece}, moulure {k}", m)
            if not (m.get("sorte") == "rosace" and m.get("a_relever")):
                a_voir.append((f"{piece}, moulure {k}", TypeAdapter(MoulurePosee), m))
        for nom, forme, valeur in a_voir:
            try:
                forme.validate_python({k: v for k, v in _sans_les_mots_de_la_lecture(valeur).items() if k != "murs" or not des_numeros(v)})
            except ValidationError as e:
                defauts += [f"{nom} : {'.'.join(str(x) for x in d['loc']) or 'forme'} : {d['msg']}" for d in e.errors()]
    return defauts


def appliquer(logement: dict, lecture: dict, journal=lambda *_: None) -> tuple[dict, list[dict]]:
    """Le logement avec les moulures lues. Une corniche ou une plinthe choisie par une personne (« mesure ») n'est jamais remplacée. Le
    PROFIL vu dans une pièce sert aux autres pièces du logement qui ont la même sorte de corniche ou de plinthe sans que leur profil se voie
    (dans un appartement, elles sont du même bois et du même plâtre) : c'est dit, « supposé »."""
    logement, poses = copy.deepcopy(logement), []
    lues = completer(lecture).get("pieces") or {}
    for piece in logement["pieces"]:
        dit = lues.get(piece["id"]) or {}
        for champ in ("corniche", "plinthes"):
            if dit.get(champ) and (piece.get(champ) or {}).get("statut") != "mesure":
                piece[champ] = _sans_les_mots_de_la_lecture(dit[champ])
                poses.append({"piece": piece["id"], "quoi": champ, "choix": piece[champ]["choix"], "statut": "estime", "source": piece[champ]["source"]})
        if "moulures" in dit:
            vues_ici = [m for m in dit["moulures"] if not m.get("a_relever")]  # (une rosace dont le relief n'a pas pu être pris : pas posée)
            piece["moulures"] = [m for m in piece.get("moulures") or [] if m.get("statut") == "mesure"] + [_sans_les_mots_de_la_lecture(m) for m in vues_ici]
            poses += [{"piece": piece["id"], "quoi": m["sorte"], "statut": "estime", "source": _source(m)} for m in vues_ici]
    for champ in ("corniche", "plinthes"):
        vues: dict[str, tuple[float, dict, dict]] = {}  # choix → (confiance, pièce, ce qui y est posé), la mieux vue
        for piece in logement["pieces"]:
            f = piece.get(champ) or {}
            if f.get("profil") and f["confiance"] > vues.get(f["choix"], (-1.0,))[0]:
                vues[f["choix"]] = (f["confiance"], piece, f)
        for piece in logement["pieces"]:
            f = piece.get(champ) or ({"statut": "ajoute", "source": habillage.REGLE_PAR_DEFAUT, "confiance": 0.5} if champ == "plinthes" else {})
            if champ == "plinthes" and f["source"].startswith(habillage.REGLE_PAR_DEFAUT):  # (jamais vues : elles vont avec le sol)
                f = {**f, "choix": habillage.plinthes_par_defaut(piece.get("nom", ""), (piece.get("sol") or {}).get("matiere"))}
            if f.get("profil") or f.get("choix") not in vues or f.get("statut") == "mesure":
                continue
            _, modele, vue = vues[f["choix"]]
            source = f"{f['source']} ; profil supposé, comme {modele.get('nom') or modele['id']}"
            piece[champ] = {**f, "profil": copy.deepcopy(vue["profil"]), "source": source,
                            **({"couleur": vue["couleur"]} if vue.get("couleur") and not f.get("couleur") else {})}
            poses.append({"piece": piece["id"], "quoi": champ, "choix": f["choix"], "statut": "ajoute", "source": source})
    for p in poses:
        journal(f"{p['quoi']} de {p['piece']}{' : ' + p['choix'] if p.get('choix') else ''} ({p['source']})")
    return logement, poses
