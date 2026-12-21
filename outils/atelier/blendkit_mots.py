"""Les mots que NT écrit en français, mis en anglais pour BlenderKit (demande de NT, 21/12/2026) : « chaise blanche bois » →
« white wooden chair ». Un petit dictionnaire à nous, rien en ligne. Un mot inconnu part tel quel ; des mots déjà en anglais
partent sans changement. Se calcule sans Blender (essayé par tests/test_blendkit.py)."""
import re
import unicodedata

# l'ordre anglais : taille et forme, couleur, style, matière, pièce (ou mot inconnu), puis le meuble
FORME, COULEUR, STYLE, MATIERE, PIECE, MEUBLE = range(6)

# français (sans accent, au singulier ; plusieurs façons de le dire séparées par des virgules) : anglais
MOTS = {
    FORME: {
        "grand,grande": "large", "petit,petite": "small", "rond,ronde": "round", "carre,carree": "square", "ovale": "oval",
        "rectangulaire": "rectangular", "long,longue": "long", "haut,haute": "tall", "bas,basse": "low", "mural,murale": "wall",
        "d angle,angle": "corner", "double": "double", "simple": "single", "pliant,pliante": "folding", "suspendu,suspendue": "hanging",
        "2 place,deux place": "2 seater", "3 place,trois place": "3 seater", "convertible": "sleeper", "ouvert,ouverte": "open"},
    COULEUR: {
        "blanc,blanche": "white", "noir,noire": "black", "gris,grise": "grey", "beige": "beige", "creme,ecru": "cream", "bleu,bleue": "blue",
        "vert,verte": "green", "rouge": "red", "jaune": "yellow", "rose": "pink", "orange": "orange", "marron,brun,brune": "brown",
        "violet,violette": "purple", "taupe": "taupe", "dore,doree": "gold", "argente,argentee": "silver", "clair,claire": "light",
        "fonce,foncee,sombre": "dark", "bleu marine": "navy blue", "bleu clair": "light blue", "bleu fonce": "dark blue",
        "vert fonce": "dark green", "vert clair": "light green", "gris clair": "light grey", "gris fonce,anthracite": "dark grey",
        "bordeaux": "burgundy", "terracotta": "terracotta", "bois clair": "light wood", "bois fonce,bois sombre": "dark wood"},
    STYLE: {
        "moderne": "modern", "contemporain,contemporaine": "contemporary", "scandinave": "scandinavian", "ancien,ancienne": "antique",
        "classique": "classic", "industriel,industrielle": "industrial", "rustique": "rustic", "vintage": "vintage", "retro": "retro",
        "minimaliste": "minimalist", "boheme": "boho", "japonais,japonaise": "japanese", "design": "designer", "luxe": "luxury",
        "art deco": "art deco", "haussmannien,haussmannienne": "parisian", "oriental,orientale": "oriental", "berbere": "berber"},
    MATIERE: {
        "bois,en bois": "wooden", "chene": "oak", "noyer": "walnut", "pin": "pine", "hetre": "beech", "teck": "teak", "tissu": "fabric",
        "cuir": "leather", "velours": "velvet", "lin": "linen", "laine": "wool", "coton": "cotton", "metal": "metal", "acier": "steel",
        "fer": "iron", "fer forge": "wrought iron", "laiton": "brass", "cuivre": "copper", "inox": "stainless steel", "verre": "glass",
        "marbre": "marble", "pierre": "stone", "beton": "concrete", "ceramique": "ceramic", "porcelaine": "porcelain",
        "plastique": "plastic", "rotin": "rattan", "osier": "wicker", "cannage,canne": "cane", "bambou": "bamboo", "papier": "paper",
        "fourrure": "fur", "capitonne,capitonnee": "tufted", "bouclette": "boucle", "raye,rayee": "striped"},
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
        "lit": "bed", "lit double": "double bed", "lit simple": "single bed", "lit superpose": "bunk bed", "berceau,lit bebe": "crib",
        "matelas": "mattress", "tete de lit": "headboard", "couette": "duvet", "couverture,plaid": "blanket", "oreiller": "pillow",
        "coussin": "cushion", "commode": "dresser", "armoire,penderie": "wardrobe", "placard": "closet", "buffet,enfilade": "sideboard",
        "vaisselier": "china cabinet", "rangement": "cabinet", "bibliotheque": "bookcase", "etagere": "shelf", "etagere murale": "wall shelf",
        "meuble": "furniture", "meuble tv,meuble tele,meuble television": "tv stand", "meuble a chaussure,meuble chaussure": "shoe cabinet",
        "meuble de salle de bain,meuble salle de bain": "bathroom vanity", "porte manteau": "coat rack", "tapis": "rug",
        "television,tele,televiseur,ecran tv,ecran plat": "tv", "tele murale,television murale,tv murale": "wall mounted tv",
        "ordinateur": "computer", "ordinateur portable": "laptop", "enceinte": "speaker", "lampe": "lamp",
        "lampe de table,lampe a poser,lampe de chevet": "table lamp", "lampe de bureau": "desk lamp",
        "lampadaire,lampe sur pied": "floor lamp", "suspension,luminaire suspendu,luminaire": "pendant light", "lustre": "chandelier",
        "plafonnier": "ceiling lamp", "applique": "wall lamp", "spot": "spotlight", "bougie": "candle", "miroir,glace": "mirror",
        "tableau,cadre": "picture frame", "affiche": "poster", "horloge,pendule": "clock", "vase": "vase", "plante": "plant",
        "plante verte": "potted plant", "fleur": "flowers", "pot": "pot", "livre": "books", "panier": "basket", "sculpture,statue": "sculpture",
        "decoration,deco": "decoration", "rideau": "curtain", "voilage": "sheer curtain", "store": "blinds", "cheminee": "fireplace",
        "radiateur": "radiator", "porte": "door", "fenetre": "window", "evier": "kitchen sink", "lavabo,vasque": "washbasin",
        "robinet": "faucet", "baignoire": "bathtub", "douche": "shower", "toilette,wc": "toilet", "refrigerateur,frigo": "refrigerator",
        "four": "oven", "micro onde": "microwave", "plaque de cuisson": "cooktop", "hotte": "range hood", "lave linge,machine a laver": "washing machine",
        "lave vaisselle": "dishwasher", "bouilloire": "kettle", "cafetiere,machine a cafe": "coffee machine", "grille pain": "toaster",
        "assiette": "plate", "verre a vin": "wine glass", "poubelle": "trash can", "serviette": "towel", "velo": "bicycle",
        "piano": "piano", "guitare": "guitar", "jouet": "toy", "escalier": "stairs"}}
VIDES = {"de", "du", "des", "d", "l", "le", "la", "les", "un", "une", "a", "au", "aux", "en", "avec", "et", "pour", "sur", "style", "type",
         "couleur", "tres", "pied", "dans"}


def _singulier(mot):
    return mot[:-1] if len(mot) > 3 and mot[-1] in "sx" else mot


TOURNURES = {tuple(map(_singulier, f.split())): (rang, en) for rang, liste in MOTS.items() for fr, en in liste.items() for f in fr.split(",")}
PLUS_LONGUE = max(map(len, TOURNURES))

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


def en_anglais(texte):
    """Les mots à envoyer à BlenderKit."""
    mots, trouves, i, francais = _mots(texte), [], 0, False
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


def sorte_des_mots(anglais):
    """La sorte de meuble que nomment ces mots anglais, ou None."""
    propre = " " + " ".join(re.findall(r"[a-z0-9]+", anglais.lower())) + " "
    return next((s for m, s in SORTES if f" {m} " in propre or f" {m}s " in propre), None)
