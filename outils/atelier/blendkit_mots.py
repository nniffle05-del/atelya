"""Les mots que NT écrit en français, mis en anglais pour BlenderKit (demande de NT, 21/12/2026) : « chaise blanche bois » →
« white wooden chair ». Un petit dictionnaire à nous, rien en ligne. Un mot inconnu part tel quel et le panneau le dit
(`non_traduits`) ; des mots déjà en anglais
partent sans changement. Se calcule sans Blender (essayé par tests/test_blendkit.py)."""
import difflib
import re
import unicodedata

# l'ordre anglais : taille et forme, couleur, style, matière, pièce (ou mot inconnu), puis le meuble, et ses pieds derrière lui
FORME, COULEUR, STYLE, MATIERE, PIECE, MEUBLE, PIEDS = range(7)

# français (sans accent, au singulier ; plusieurs façons de le dire séparées par des virgules) : anglais
MOTS = {
    FORME: {
        "grand,grande": "large", "petit,petite": "small", "rond,ronde": "round", "carre,carree": "square", "ovale": "oval",
        "rectangulaire": "rectangular", "long,longue": "long", "haut,haute": "tall", "bas,basse": "low", "mural,murale": "wall",
        "d angle,angle": "corner", "double": "double", "simple": "single", "pliant,pliante": "folding", "suspendu,suspendue": "hanging",
        "2 place,deux place": "2 seater", "3 place,trois place": "3 seater", "convertible": "sleeper", "ouvert,ouverte": "open",
        "pied central": "pedestal", "trepied": "tripod", "globe,boule": "globe", "etroit,etroite": "narrow", "octogonal,octogonale": "octagonal"},
    COULEUR: {
        "blanc,blanche": "white", "noir,noire": "black", "gris,grise": "grey", "beige": "beige", "creme,ecru": "cream", "bleu,bleue": "blue",
        "vert,verte": "green", "rouge": "red", "jaune": "yellow", "rose": "pink", "orange": "orange", "marron,brun,brune": "brown",
        "violet,violette": "purple", "taupe": "taupe", "dore,doree": "gold", "argente,argentee": "silver", "clair,claire": "light",
        "fonce,foncee,sombre": "dark", "bleu marine": "navy blue", "bleu clair": "light blue", "bleu fonce": "dark blue",
        "vert fonce": "dark green", "vert clair": "light green", "gris clair": "light grey", "gris fonce,anthracite,gris anthracite": "dark grey", "blanc casse": "off white",
        "bordeaux": "burgundy", "terracotta": "terracotta", "bois clair": "light wood", "bois fonce,bois sombre": "dark wood"},
    STYLE: {
        "moderne": "modern", "contemporain,contemporaine": "contemporary", "scandinave": "scandinavian", "ancien,ancienne": "antique",
        "classique": "classic", "industriel,industrielle": "industrial", "rustique": "rustic", "vintage": "vintage", "retro": "retro",
        "minimaliste": "minimalist", "boheme": "boho", "japonais,japonaise": "japanese", "design": "designer", "luxe": "luxury",
        "art deco": "art deco", "haussmannien,haussmannienne": "parisian", "oriental,orientale": "oriental", "berbere": "berber",
        "medaillon": "medallion", "club": "club", "chevron": "chevron", "laque,laquee": "lacquered", "moulure,mouluree": "ornate",
        "sculpte,sculptee": "carved", "etoile": "star"},
    MATIERE: {
        "bois,en bois": "wooden", "chene": "oak", "noyer": "walnut", "pin": "pine", "hetre": "beech", "teck": "teak", "tissu": "fabric",
        "cuir": "leather", "velours": "velvet", "lin": "linen", "laine": "wool", "coton": "cotton", "metal": "metal", "acier": "steel",
        "fer": "iron", "fer forge": "wrought iron", "laiton": "brass", "cuivre": "copper", "inox": "stainless steel", "verre": "glass",
        "marbre": "marble", "pierre": "stone", "beton": "concrete", "ceramique": "ceramic", "porcelaine": "porcelain",
        "plastique": "plastic", "rotin": "rattan", "osier": "wicker", "cannage,canne": "cane", "bambou": "bamboo", "papier": "paper",
        "fourrure": "fur", "capitonne,capitonnee": "tufted", "bouclette": "boucle", "raye,rayee": "striped", "chrome,chromee": "chrome", "filaire": "wire", "a latte,latte": "slatted",
        "cadre bois": "wood frame", "cadre blanc": "white frame", "cadre noir": "black frame", "cadre chrome": "chrome frame",
        "cadre dore": "gold frame", "vitre,vitree,en verre": "glass", "carrelage,carrele,carrelee,faience": "tiled", "parquet": "parquet"},
    PIECE: {
        "salon,sejour": "living room", "chambre": "bedroom", "cuisine": "kitchen", "salle de bain,salle bain": "bathroom",
        "salle a manger": "dining", "entree": "entryway", "jardin,exterieur": "outdoor", "balcon,terrasse": "patio", "enfant": "kids",
        "bebe": "baby"},
    MEUBLE: {
        "canape": "sofa", "canape d angle": "corner sofa", "canape lit": "sofa bed", "fauteuil": "armchair", "chaise": "chair",
        "chaise longue,meridienne": "chaise longue", "chaise de bureau,fauteuil de bureau": "office chair", "chaise haute": "high chair",
        "chaise de salle a manger,chaise salle a manger": "dining chair", "tabouret": "stool",
        "tabouret haut,tabouret de bar,tabouret bar,chaise de bar": "bar stool", "pouf": "pouf", "banc": "bench", "banquette": "bench",
        "table": "table", "table basse": "coffee table", "table d appoint,bout de canape": "side table",
        "table a manger,table de salle a manger,table salle a manger": "dining table", "table de chevet,chevet,table de nuit": "nightstand",
        "table de cuisine": "kitchen table", "bureau": "desk", "console": "console table", "coiffeuse": "vanity table",
        "lit": "bed", "lit double": "double bed", "lit simple": "single bed", "lit superpose": "bunk bed", "lit tiroir,lit a tiroir,lit avec tiroir,lit coffre": "storage bed", "berceau,lit bebe": "crib",
        "matelas": "mattress", "tete de lit": "headboard", "couette": "duvet", "couverture,plaid": "blanket", "oreiller": "pillow",
        "coussin": "cushion", "commode": "dresser", "armoire,penderie": "wardrobe", "placard": "closet", "buffet,enfilade": "sideboard",
        "vaisselier": "china cabinet", "rangement": "cabinet", "bibliotheque": "bookcase", "etagere": "shelf", "etagere murale": "wall shelf",
        "meuble": "furniture", "meuble tv,meuble tele,meuble television": "tv stand", "meuble a chaussure,meuble chaussure": "shoe cabinet",
        "meuble de salle de bain,meuble salle de bain": "bathroom vanity", "porte manteau": "coat rack", "tapis": "rug",
        "television,tele,televiseur,ecran tv,ecran plat": "tv", "tele murale,television murale,tv murale": "wall mounted tv",
        "ordinateur": "computer", "ordinateur portable": "laptop", "enceinte": "speaker", "lampe": "lamp",
        "lampe de table,lampe a poser,lampe de chevet": "table lamp", "lampe de bureau": "desk lamp",
        "lampadaire,lampe sur pied": "floor lamp", "suspension,luminaire suspendu,luminaire": "pendant light", "lustre": "chandelier",
        "plafonnier": "ceiling lamp", "ampoule": "light bulb", "trumeau": "trumeau mirror", "armoire de toilette": "medicine cabinet", "applique": "wall lamp", "spot": "spotlight", "bougie": "candle", "miroir,glace": "mirror",
        "tableau,cadre": "picture frame", "affiche": "poster", "horloge,pendule": "clock", "vase": "vase", "plante": "plant",
        "plante verte": "potted plant", "fleur": "flowers", "pot": "pot", "livre": "books", "panier": "basket", "sculpture,statue": "sculpture",
        "decoration,deco": "decoration", "rideau": "curtain", "voilage": "sheer curtain", "store": "blinds", "cheminee": "fireplace",
        "radiateur": "radiator", "porte": "door", "fenetre": "window", "evier": "kitchen sink", "lavabo,vasque": "washbasin",
        "robinet": "faucet", "baignoire": "bathtub", "douche": "shower", "toilette,wc": "toilet", "refrigerateur,frigo": "refrigerator",
        "four": "oven", "micro onde": "microwave", "plaque de cuisson": "cooktop", "hotte": "range hood", "lave linge,machine a laver": "washing machine",
        "lave vaisselle": "dishwasher", "bouilloire": "kettle", "cafetiere,machine a cafe": "coffee machine", "grille pain": "toaster",
        "assiette": "plate", "verre a vin": "wine glass", "poubelle": "trash can", "serviette": "towel", "velo": "bicycle",
        "piano": "piano",
        # salle de bains (« complete shower » ramène des lits « complete » : une douche complète se dit cabine)
        "douche complete,douche complet,cabine de douche,cabine douche,douche vitree,douche vitre,douche en verre,douche fermee": "shower cabin",
        "paroi de douche,paroi douche,vitre de douche,vitre douche,porte de douche": "shower door",
        "douche italienne,douche a l italienne": "walk in shower", "receveur de douche,bac de douche,bac a douche,receveur": "shower tray",
        "pommeau de douche,pomme de douche,pommeau": "shower head", "colonne de douche": "shower set",
        "rideau de douche": "shower curtain", "pare baignoire": "bathtub screen", "baignoire ilot": "freestanding bathtub",
        "baignoire d angle": "corner bathtub", "baignoire avec douche,baignoire douche,douche baignoire": "bathtub shower",
        "meuble vasque,meuble sous vasque,meuble lavabo,meuble double vasque": "bathroom vanity", "double vasque": "double washbasin",
        "vasque a poser": "vessel sink", "lave main": "small washbasin", "mitigeur,robinetterie": "faucet",
        "robinet de cuisine,mitigeur de cuisine": "kitchen faucet", "robinet de salle de bain,robinet salle de bain": "bathroom faucet",
        "robinet de baignoire": "bathtub faucet", "toilette suspendu,wc suspendu": "wall hung toilet", "bidet": "bidet",
        "abattant": "toilet seat", "papier toilette,papier wc": "toilet paper", "brosse wc,brosse a toilette": "toilet brush",
        "seche serviette,radiateur seche serviette": "towel radiator", "porte serviette": "towel rack", "tapis de bain": "bath mat",
        "miroir de salle de bain,miroir salle de bain": "bathroom mirror", "porte savon": "soap dish", "savon,distributeur de savon": "soap dispenser",
        "panier a linge": "laundry basket", "accessoire de salle de bain,accessoire salle de bain": "bathroom accessories",
        # cuisine
        "cuisine equipee,cuisine amenagee,cuisine complete": "kitchen set", "ilot,ilot de cuisine,ilot central": "kitchen island",
        "meuble de cuisine,meuble cuisine,element de cuisine": "kitchen cabinet", "meuble haut": "wall cabinet", "plan de travail": "countertop",
        "credence": "backsplash", "plaque,plaque induction,plaque a induction,table de cuisson": "cooktop", "gaziniere,cuisiniere": "stove",
        "congelateur": "freezer", "cave a vin": "wine cooler", "electromenager": "kitchen appliances", "casserole": "saucepan", "poele": "frying pan",
        "couvert": "cutlery", "tasse": "cup", "bol": "bowl", "vaisselle": "dishes", "bouteille": "bottle", "planche a decouper": "cutting board",
        "corbeille de fruit,coupe de fruit,fruit": "fruit bowl", "epice": "spices", "blender,mixeur": "blender",
        # entrée, bureau, buanderie, balcon
        "patere": "wall hook", "porte parapluie": "umbrella stand", "paillasson": "doormat", "chaussure": "shoes", "vestiaire": "coat rack",
        "cle": "keys", "cintre": "hanger", "dressing": "walk in closet", "ecran,ecran ordinateur": "monitor", "clavier": "keyboard",
        "imprimante": "printer", "caisson": "drawer unit", "caisson de bureau": "office drawer unit", "seche linge": "dryer", "fer a repasser": "iron",
        "table a repasser,planche a repasser": "ironing board", "etendoir": "clothes drying rack", "aspirateur": "vacuum cleaner",
        "chauffe eau,ballon d eau chaude": "water heater", "climatisation,climatiseur": "air conditioner", "ventilateur": "fan",
        "table de jardin": "garden table", "chaise de jardin": "garden chair", "salon de jardin": "outdoor furniture set", "transat": "sun lounger",
        "parasol": "parasol", "barbecue": "barbecue grill", "jardiniere,bac a fleur": "planter", "garde corps,rambarde": "railing",
        # décoration, luminaires, bâti
        "cadre photo": "photo frame", "toile,peinture": "painting", "bouquet": "flower bouquet", "bougeoir": "candle holder",
        "plateau": "tray", "corbeille": "basket", "bibelot,objet deco,objet de decoration": "decorative object", "palmier": "palm plant",
        "cactus": "cactus", "olivier": "olive tree", "monstera": "monstera", "pot de fleur,cache pot": "plant pot", "abat jour": "lampshade",
        "guirlande,guirlande lumineuse": "string lights", "led,bandeau led,ruban led": "led strip", "rail de spot": "track light",
        "tringle,tringle a rideau": "curtain rod", "coffre": "chest", "paravent": "room divider", "valise": "suitcase",
        "magazine,revue": "magazines", "console de jeu": "game console", "barre de son": "soundbar", "interrupteur": "light switch",
        "prise,prise electrique": "power outlet", "poignee,poignee de porte": "door handle", "porte vitree": "glass door", "porte d entree": "front door",
        "porte coulissante": "sliding door", "porte fenetre": "french door", "verriere": "glass partition", "baie vitree": "sliding glass door",
        "velux,fenetre de toit": "roof window", "volet": "shutters", "moulure": "molding", "plinthe": "baseboard", "poutre": "beam",
        "rosace": "ceiling rose", "poele a bois": "wood stove", "tabouret pliant": "folding stool", "marche pied": "step stool", "guitare": "guitar", "jouet": "toy", "escalier": "stairs"},
    PIEDS: {"pied bois,pied en bois,pied bois clair,pied en bois clair": "wooden legs", "pied metal,pied en metal": "metal legs", "pied fin": "thin legs"}}
VIDES = {"de", "du", "des", "d", "l", "le", "la", "les", "un", "une", "a", "au", "aux", "en", "avec", "et", "pour", "sur", "style", "type",
         "couleur", "tres", "pied", "dans", "complet", "complete", "entier", "entiere", "beau", "belle", "joli", "jolie", "je", "cherche", "veux", "ou"}


def _singulier(mot):
    return mot[:-1] if len(mot) > 3 and mot[-1] in "sx" else mot


TOURNURES = {tuple(map(_singulier, f.split())): (rang, en) for rang, liste in MOTS.items() for fr, en in liste.items() for f in fr.split(",")}
PLUS_LONGUE = max(map(len, TOURNURES))
ANGLAIS = {m for liste in MOTS.values() for en in liste.values() for m in map(_singulier, en.split())}
LONGS = sorted({m for t in TOURNURES for m in t if len(m) > 4})

# la sorte de meuble que disent des mots anglais, les plus précis d'abord (elle décide de la taille crédible et du mur)
SORTES = (("office chair", "chaise_de_bureau"), ("desk chair", "chaise_de_bureau"), ("bar stool", "tabouret_haut"), ("coffee table", "table_basse"),
          ("side table", "table_d_appoint"), ("tv stand", "meuble_tv"), ("tv cabinet", "meuble_tv"), ("table lamp", "lampe"), ("desk lamp", "lampe"),
          ("floor lamp", "lampadaire"), ("ceiling lamp", "suspension"), ("pendant", "suspension"), ("chandelier", "suspension"),
          ("nightstand", "table_de_chevet"), ("bedside table", "table_de_chevet"), ("armchair", "fauteuil"), ("sofa bed", "canape"),
          ("sofa", "canape"), ("couch", "canape"), ("bookcase", "bibliotheque"), ("bookshelf", "bibliotheque"), ("dresser", "commode"),
          ("wardrobe", "rangement"), ("cabinet", "rangement"), ("sideboard", "rangement"), ("chair", "chaise"), ("bench", "banc"),
          ("bed", "lit"), ("desk", "bureau"), ("rug", "tapis"), ("carpet", "tapis"), ("mirror", "miroir"), ("picture frame", "tableau"),
          ("painting", "tableau"), ("plant", "plante"), ("tv", "television"), ("television", "television"), ("dining table", "table"),
          ("table", "table"), ("lamp", "lampe"))


def _mots(texte):
    sans = "".join(c for c in unicodedata.normalize("NFD", texte.lower().replace("œ", "oe")) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", sans)


CONNUS = {m for t in TOURNURES for m in t}


def _mots_corriges(texte):
    """Les mots, une faute de frappe corrigée (« armoir » → « armoire »), et sans ce qui suit « sans » (BlenderKit ne sait pas
    exclure : « lit sans tête » ramènerait des têtes)."""
    sortie, saute = [], False
    for m in _mots(texte):
        if saute or m == "sans":
            saute = m == "sans"
            continue
        s = _singulier(m)
        if len(s) > 4 and m not in VIDES and s not in CONNUS and s not in ANGLAIS:
            m = next(iter(difflib.get_close_matches(s, LONGS, 1, 0.88)), m)
        sortie.append(m)
    return sortie


def non_traduits(texte):
    """Les mots que le dictionnaire ne connaît pas, dans une recherche écrite en français : le panneau les montre à NT."""
    envoyes = en_anglais(texte)
    if envoyes == " ".join(texte.split()) and not any(_singulier(m) in CONNUS - ANGLAIS for m in _mots(texte)):
        inconnus = [m for m in _mots(texte) if m not in VIDES and _singulier(m) not in CONNUS | ANGLAIS]
        return inconnus if len(inconnus) == len(_mots(texte)) else []
    return [m for m in _mots_corriges(texte) if m in envoyes.split() and _singulier(m) not in CONNUS | ANGLAIS]


def en_anglais(texte):
    """Les mots à envoyer à BlenderKit."""
    mots, trouves, i, francais = _mots_corriges(texte), [], 0, "sans" in _mots(texte)
    while i < len(mots):
        for n in range(min(PLUS_LONGUE, len(mots) - i), 0, -1):
            morceau = tuple(map(_singulier, mots[i:i + n]))
            t = TOURNURES.get(morceau)
            if t is not None:
                trouves.append((t[0], len(trouves), t[1]))
                francais |= " ".join(morceau) != " ".join(map(_singulier, t[1].split()))
                i += n
                break
        else:
            if mots[i] not in VIDES:
                trouves.append((PIECE, len(trouves), mots[i]))
            i += 1
    if not francais:  # (« table lamp » : déjà de l'anglais, son ordre est le bon)
        return " ".join(texte.split())
    if not any(r == MEUBLE for r, _k, _e in trouves):
        return " ".join(e for _r, _k, e in sorted(trouves)).replace("wooden", "wood")
    return " ".join(e for _r, _k, e in sorted(trouves))


# --------------------------------------------------------------------- le rayon où chercher

RAYONS = (("toilet paper", None), ("toilet brush", None), ("bathroom mirror", None), ("shower curtain", None), ("bath mat", None),
          ("towel radiator", "towel-rail"), ("towel rack", "towel-rail"), ("bathroom vanity", "bathroom"), ("bathroom faucet", "bathroom"),
          ("bathtub faucet", "bathroom"), ("bathtub", "bathhub"), ("shower", "shower"), ("washbasin", "wash-basin"), ("vessel sink", "wash-basin"),
          ("toilet", "toilet-bidet"), ("bidet", "toilet-bidet"),
          ("kitchen", "kitchen"), ("faucet", "interior"), ("refrigerator", "kitchen"), ("freezer", "kitchen"), ("oven", "kitchen"),
          ("cooktop", "kitchen"), ("range hood", "kitchen"), ("dishwasher", "kitchen"), ("microwave", "kitchen"),
          ("chandelier", "lighting"), ("pendant light", "lighting"), ("lamp", "lighting"), ("spotlight", "lighting"), ("track light", "lighting"),
          ("office chair", "office"), ("high chair", None), ("lounge chair", None), ("garden", None), ("sofa bed", "sofa"), ("sofa", "sofa"),
          ("armchair", "interior"), ("chair", "chair"), ("bar stool", "chair"), ("nightstand", "interior"), ("coffee table", "table"),
          ("side table", "table"), ("dining table", "table"), ("vanity table", "interior"), ("console table", "interior"),
          ("tv stand", "interior"), ("bookcase", "interior"), ("shelf", "interior"), ("wardrobe", "interior"), ("sideboard", "interior"),
          ("dresser", "interior"), ("cabinet", "interior"), ("bed", "bed"), ("headboard", "interior"), ("desk", "office"),
          ("table", "table"), ("stool", "interior"), ("bench", "interior"), ("pouf", "pouf"),
          ("window", "window"), ("door", "door"), ("plant", "plant"), ("rug", "decoration"), ("curtain", "decoration"),
          ("mirror", None))


def rayon(anglais):
    """Le rayon de BlenderKit où chercher, ou None. BlenderKit garde tout ce qui a UN des mots : « black shower cabin » ramène des
    chiens et des valises « black » (vu le 21/12/2026) ; dans le bon rayon, la couleur ne fait plus que trier. Un mot seul n'en a
    pas besoin. Un rayon large quand les auteurs rangent la même chose à plusieurs endroits."""
    mots = " ".join(map(_singulier, anglais.lower().split()))
    if len(mots.split()) < 2:
        return None
    return next((r for m, r in RAYONS if re.search(rf"\b{re.escape(' '.join(map(_singulier, m.split())))}\b", mots)), None)


# --------------------------------------------------------------------- les mots proposés, d'après la lecture des photos

NOMS = {"canape": "canapé", "fauteuil": "fauteuil", "chaise": "chaise de salle à manger", "tabouret_haut": "tabouret de bar",
        "table_basse": "table basse", "table_d_appoint": "table d'appoint", "table": "table de salle à manger", "bureau": "bureau",
        "chaise_de_bureau": "chaise de bureau", "lit": "lit", "table_de_chevet": "table de chevet", "commode": "commode",
        "rangement": "rangement", "bibliotheque": "bibliothèque", "meuble_tv": "meuble TV", "banc": "banc", "tapis": "tapis",
        "lampadaire": "lampadaire", "lampe": "lampe de table", "suspension": "suspension", "miroir": "miroir", "plante": "plante",
        "television": "télévision", "mes_meubles": "meuble"}
# une sorte plus précise, quand la lecture la nomme
PRECIS = {"rangement": (("vasque", "meuble de salle de bain"), ("armoire", "armoire"), ("buffet", "buffet"), ("meuble bas", "buffet")),
          "bibliotheque": (("vaisselier", "vaisselier"), ("murale", "étagère murale")),
          "suspension": (("plafonnier", "plafonnier"), ("pampille", "lustre")), "miroir": (("trumeau", "trumeau"), ("toilette", "armoire de toilette")),
          "lit": (("tiroir", "lit avec tiroirs"), ("une place", "lit simple"), ("double", "lit double")), "canape": (("angle", "canapé d'angle"),),
          "banc": (("chaussure", "meuble à chaussures"),)}
FEMININS = ("chaise", "table", "commode", "bibliothèque", "lampe", "suspension", "plante", "télévision", "armoire", "étagère")
A_COTE = ("dans", "celle", "celui", "vu", "vue", "pose", "posee", "sous", "sur", "coussin", "assise", "tete", "linge", "enceinte", "accoudoir",
          "dossier", "le", "la")  # ce qui parle d'autre chose que du meuble entier
COMBIEN_DE_PRECISIONS = 1  # (BlenderKit garde ce qui a UN des mots : « white nightstand » donne des chevets, « white nightstand metal
# legs » toutes sortes de choses blanches ; vu le 21/12/2026)


def _parties(dit):
    return [p for p in ((" ".join(_mots(p)), p.strip()) for p in (dit or "").split(",")) if p[0]]


def _termes(clair, ecrit):
    """[(sorte de mot, le mot tel qu'il est écrit)] : ce que le dictionnaire reconnaît dans un bout de phrase."""
    mots, d_origine, i, sortie = clair.split(), re.findall(r"\w+", ecrit), 0, []
    if len(mots) != len(d_origine):
        d_origine = mots
    while i < len(mots):
        for n in range(min(3, len(mots) - i), 0, -1):
            t = TOURNURES.get(tuple(map(_singulier, mots[i:i + n])))
            if t is not None:
                sortie.append((t[0], " ".join(d_origine[i:i + n]).lower(), t[1]))
                i += n
                break
        else:
            i += 1
    return sortie


def couleur_mesuree(couleurs):
    """Le mot d'une couleur mesurée sur la découpe, seulement si elle ne fait aucun doute (rien pour les gris et les tons de bois :
    un blanc à l'ombre est gris, du rotin est beige)."""
    if not couleurs or couleurs[0].get("part", 0) < 0.6:
        return None
    r, v, b = couleurs[0]["couleur"]
    haut, bas = max(r, v, b), min(r, v, b)
    if haut < 0.17:
        return "noir"
    if haut - bas < 0.07:
        return "blanc" if bas > 0.72 else None
    if haut < 0.15 or (haut - bas) / haut < 0.4:
        return None
    if b == haut and b > 1.15 * v:
        return "bleu"
    if v == haut:
        return "vert"
    if r == haut and v < 0.45 * r and b < 0.45 * r:
        return "rouge"
    return None


def precisions(categorie, vues):
    """(le nom du meuble, ses précisions de la plus sûre à la moins sûre). vues : [{"dit", "couleurs"}], toutes les vues du même
    meuble. Un mot faux gêne plus qu'un mot absent : seulement ce que la lecture des photos a écrit, et une couleur mesurée quand
    la lecture n'en dit aucune."""
    tout = " ".join(" ".join(_mots(v.get("dit") or "")) for v in vues)
    nom = next((n for m, n in PRECIS.get(categorie, ()) if m in tout), NOMS.get(categorie) or categorie.replace("_", " "))
    votes, pieds = {}, []
    for v in vues:
        vus = {}
        for clair, ecrit in _parties(v.get("dit")):
            debut = _singulier(clair.split()[0])
            if debut in map(_singulier, A_COTE):
                continue
            if debut == "pied":
                if "central" in clair:
                    vus.setdefault(FORME, ("pied central", "pedestal"))
                elif "bois" in clair or "metal" in clair:
                    pieds.append("pieds bois" if "bois" in clair else "pieds métal")
                continue
            for rang, mot, anglais in _termes(clair, ecrit):
                if rang in (FORME, COULEUR, STYLE, MATIERE) and anglais not in ("wall", "double"):
                    vus.setdefault(rang, (mot, anglais))
        for rang, m in vus.items():
            votes.setdefault(rang, []).append(m)
    gardes = {}
    for rang, liste in votes.items():
        meilleur = max({a for _m, a in liste}, key=lambda a: sum(a == x for _m, x in liste))
        gardes[rang] = next(m for m, a in liste if a == meilleur)
    if COULEUR not in gardes and MATIERE not in gardes and categorie not in ("lit", "miroir", "television", "plante", "tapis"):
        lues = [c for c in (couleur_mesuree(v.get("couleurs")) for v in vues) if c]
        if lues and len(set(lues)) == 1:
            gardes[COULEUR] = ({"blanc": "blanche"}.get(lues[0], lues[0] + "e").replace("rougee", "rouge") if nom.split()[0] in FEMININS
                               else lues[0])
    sures = [(r, gardes[r]) for r in ((FORME, COULEUR, MATIERE, STYLE) if categorie in ("table", "table_basse", "canape") else
                                      (COULEUR, MATIERE, FORME, STYLE)) if r in gardes]
    if pieds and categorie not in ("lit", "tapis"):
        sures.append((PIEDS, max(set(pieds), key=pieds.count)))
    return nom, sures[:COMBIEN_DE_PRECISIONS]


def phrase(nom, sures):
    """« chaise de salle à manger blanche scandinave pieds bois »."""
    return " ".join([nom, *(m for _r, m in sorted(sures, key=lambda t: t[0]))])


def moins_de_mots(anglais):
    """La même recherche avec un mot de moins, le moins sûr d'abord (pieds, style, forme, matière, couleur) ; None s'il ne reste que
    le meuble. Un mot que le dictionnaire ne connaît pas (« chesterfield », « eames ») est gardé le plus longtemps possible."""
    mots, reste = anglais.lower().split(), []
    connus = {tuple(en.split()): rang for rang, liste in MOTS.items() for en in liste.values()}
    i = 0
    while i < len(mots):
        for n in range(min(4, len(mots) - i), 0, -1):
            rang = connus.get(tuple(mots[i:i + n]))
            if rang is not None or n == 1:
                reste.append((rang if rang is not None else PIECE, " ".join(mots[i:i + n])))
                i += n
                break
    if len(reste) < 2:
        return None
    for rang in (PIEDS, STYLE, FORME, MATIERE, COULEUR, PIECE):
        trouve = next((k for k, (r, _m) in enumerate(reste) if r == rang), None)
        if trouve is not None:
            del reste[trouve]
            return " ".join(m for _r, m in reste)
    return None


def sorte_des_mots(anglais):
    """La sorte de meuble que nomment ces mots anglais, ou None."""
    propre = " " + " ".join(re.findall(r"[a-z0-9]+", anglais.lower())) + " "
    return next((s for m, s in SORTES if f" {m} " in propre or f" {m}s " in propre), None)
