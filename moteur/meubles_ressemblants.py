r"""LE MEUBLE DU CATALOGUE QUI RESSEMBLE LE PLUS À CELUI DE LA PHOTO (semaine en autonomie, 30/11/2026).

Pourquoi : à l'état des lieux du 29/11/2026, « les meubles ne sont pas les mêmes » était le défaut le plus gênant à l'image
(~32 vues sur 39). Un meuble du catalogue (7 641 modèles ABO) est choisi par sa sorte, sa taille et sa couleur moyenne
(moteur/meubles.choisir), sans jamais être REGARDÉ : un canapé gris de la bonne taille, quel qu'il soit. Ici le choix se fait
À L'ŒIL : l'œil DINOv2 (déjà dans Atelya, moteur/oeil_dinov2.py) décrit le meuble tel que la photo le montre (son rectangle,
recadré) et chaque modèle du catalogue tel que sa vignette le montre (outils/bibliotheque/vignettes_meubles.py : trois quarts
et face) ; parmi les modèles de la bonne SORTE et d'une TAILLE compatible, on prend celui dont l'empreinte est la plus proche.
Ce n'est pas « le même meuble » (le catalogue ne l'a pas forcément) : c'est son sosie le plus proche, propre et complet, qui
tient sous tous les angles. La fabrication d'après la photo (TRELLIS.2) viendra en plus, pour les meubles bien vus.

Garde-fous : la SORTE reste celle que la lecture a dite ; la TAILLE reste celle qu'Atelya a mesurée (le modèle est mis à ces
dimensions à la pose : on écarte donc les modèles dont les proportions en sont trop loin, qui sortiraient déformés) ; seules les
vues ENTIÈRES d'un meuble comptent (un rectangle coupé par le cadre ou approché montre autre chose) ; sans vue utilisable,
le choix d'avant ne change pas. Un meuble dont le modèle a été choisi par une personne n'est jamais touché.

    empreintes_du_catalogue(dossier des vignettes, œil)  → {"ids", "vecteurs" (N, 2, D)}, gardées dans empreintes-<œil>.npz
    empreinte_d_un_rectangle(œil, photo, rectangle)      → (D,)
    choisir(sorte, dimensions, empreintes des vues, liste du catalogue, empreintes du catalogue) → {"id", "note", …} | None
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

VERSION = "0.1.0"
COTE = 224  # côté de l'image donnée à l'œil (16 carrés de 14 px)
MARGE = 0.06  # part du rectangle ajoutée autour du meuble
TAILLE_MAX = 0.45  # écart de proportions toléré entre le modèle et la taille mesurée (moteur.meubles.ecart : logarithmes)
RETENUS_MIN = 12  # on regarde au moins ce nombre de modèles de la sorte, les plus proches en taille
FOND = 190  # le gris du fond des vignettes tel que Blender l'écrit (MESURÉ sur les images : 190 ; j'avais écrit 209 sans regarder,
# et la couleur de chaque modèle était lue sur le fond) ; le recadrage d'une photo est complété de ce gris
# LA COULEUR D'ABORD, LA FORME ENSUITE (30/11/2026, premier essai sur le canapé bleu d'app-004 : l'œil trouvait la bonne forme —
# accoudoirs ronds, coussins — mais sur un canapé GRIS ; il décrit les formes, très peu les couleurs). Quand la couleur du meuble
# est connue, on ne regarde que les modèles dont la couleur en est proche, et on prend le plus ressemblant parmi eux.
COULEUR_MAX = 26.0  # écart de couleur toléré (CIELAB, la clarté comptant pour POIDS_CLARTE : l'éclairage d'une photo n'est pas celui d'une vignette)
VIVE, COULEUR_MAX_VIVE = 40.0, 16.0  # « vivacité » (chroma CIELAB) au-delà de laquelle une couleur est vive ; sa tolérance
POIDS_CLARTE = 0.75  # (à 0,5 un canapé blanc passait pour « de la couleur » d'un canapé gris : logement A, 30/11/2026)
# LA FORME VUE DE DESSUS : un meuble nettement plus long que large (une table rectangulaire) ne reçoit pas un modèle carré ou rond,
# ni l'inverse (logement A : table rectangulaire blanche → table ronde blanche). Écart toléré entre les rapports longueur / largeur.
EMPRISE_MAX = 0.30
POIDS_COULEUR = 0.002  # ce que coûte, en ressemblance, chaque point d'écart de couleur (10 points = 0,02) : de quoi départager deux
# modèles presque aussi ressemblants, pas de quoi écarter le seul qui ressemble (à 0,004 les lustres en rotin d'app-004, dont
# la couleur se mesure mal à contre-jour, recevaient un lustre blanc)
COULEUR_MIN_CANDIDATS = 6  # s'il n'y a AUCUN modèle de cette couleur : les 6 plus proches en couleur
FOND_TOLERANCE = 7  # un pixel de vignette à moins de 7 niveaux du gris du fond est du fond
# L'ÉTALON DES VIGNETTES (30/11/2026, MESURÉ). La couleur lue sur une vignette n'est pas celle de la matière : Blender éclaire
# et « développe » l'image. Comparée à la vraie couleur des textures de 1 300 modèles (couleurs-mesurees.json, moteur.meubles.
# couleur_texture), une vignette sort trop CLAIRE dans les sombres et les moyens (55 lu pour 29 vrai, 104 pour 75, 135 pour 109),
# juste vers 170, trop sombre au-delà (190 pour 200). La table ci-dessous (ces médianes, canal par canal) ramène l'écart de
# couleur médian de 10,0 à 5,5. (Un premier étalon « au jugé », d'après le seul gris du fond, allait dans le mauvais sens :
# écart doublé ; le canapé gris clair d'app-001 recevait un canapé anthracite, vu dans le film.) Quand la vraie couleur d'un
# modèle a déjà été mesurée sur sa texture, c'est elle qui sert.
ETALON_LU = (0, 55, 77, 104, 135, 168, 190, 215, 255)
ETALON_VRAI = (0, 29, 49, 75, 109, 158, 200, 235, 255)
CLE_COULEURS = "couleurs_etalonnees_2"  # (les couleurs des essais précédents, sous d'autres clés, ne servent plus)


def _vraie_couleur(rgb) -> list[int]:
    return [int(round(v)) for v in np.interp(np.asarray(rgb, np.float64), ETALON_LU, ETALON_VRAI)]


def _lab(rgb) -> np.ndarray:
    import cv2

    return cv2.cvtColor(np.asarray(rgb, np.float32).reshape(1, -1, 3) / 255.0, cv2.COLOR_RGB2Lab)[0]


def ecart_de_couleur(a, b) -> float:
    """Écart entre deux couleurs [r, g, b] (0 à 255) : distance CIELAB où la clarté compte pour POIDS_CLARTE."""
    d = _lab(a)[0] - _lab(b)[0]
    return float(np.sqrt((POIDS_CLARTE * d[0]) ** 2 + d[1] ** 2 + d[2] ** 2))


def couleur_d_une_vignette(rgb: np.ndarray) -> list[int]:
    """La couleur du meuble d'une vignette : la médiane de ses pixels qui ne sont pas le gris du fond (un meuble du même gris
    que le fond rend ce gris, ce qui est juste)."""
    p = np.asarray(rgb).reshape(-1, 3).astype(np.int16)
    meuble = p[np.abs(p - FOND).max(1) > FOND_TOLERANCE]
    if len(meuble) < 0.02 * len(p):
        return _vraie_couleur([FOND, FOND, FOND])
    return _vraie_couleur(np.median(meuble, axis=0))


def carre(rgb: np.ndarray, boite, marge: float = MARGE, masque: np.ndarray | None = None) -> np.ndarray:
    """Le rectangle de la photo recadré et posé au milieu d'un carré gris de COTE pixels, sans le déformer.
    Avec `masque` (la découpe du meuble, moteur/masques.py) : le meuble SEUL sur le gris du fond des vignettes, comme un
    modèle du catalogue sur sa vignette (plus de parquet, de mur ni de voisin dans la comparaison)."""
    import cv2

    h, w = rgb.shape[:2]
    morceau = None
    if masque is not None:
        from moteur import masques

        morceau = masques.detourer(rgb, masque, fond=FOND, marge=marge)
    if morceau is None:
        x0, y0, x1, y1 = (float(v) for v in boite)
        dx, dy = (x1 - x0) * marge, (y1 - y0) * marge
        x0, y0, x1, y1 = max(0, int(x0 - dx)), max(0, int(y0 - dy)), min(w, int(round(x1 + dx))), min(h, int(round(y1 + dy)))
        morceau = rgb[y0:y1, x0:x1]
    if morceau.size == 0:
        return np.full((COTE, COTE, 3), FOND, np.uint8)
    k = COTE / max(morceau.shape[:2])
    petit = cv2.resize(morceau, (max(1, int(round(morceau.shape[1] * k))), max(1, int(round(morceau.shape[0] * k)))), interpolation=cv2.INTER_AREA)
    sortie = np.full((COTE, COTE, 3), FOND, np.uint8)
    oy, ox = (COTE - petit.shape[0]) // 2, (COTE - petit.shape[1]) // 2
    sortie[oy:oy + petit.shape[0], ox:ox + petit.shape[1]] = petit
    return sortie


def empreinte_d_un_rectangle(oeil, rgb: np.ndarray, boite, masque: np.ndarray | None = None) -> np.ndarray:
    from moteur.oeil_dinov2 import empreintes

    return empreintes(oeil, carre(rgb, boite, masque=masque)[None])[0]


def empreintes_du_catalogue(vignettes: Path, oeil=None, nom_oeil: str = "vitb14") -> dict:
    """L'empreinte de chaque modèle qui a ses deux vignettes (<id>-a.jpg, <id>-b.jpg) : {"ids": [...], "vecteurs": (N, 2, D)}.
    Gardées dans <vignettes>/empreintes-<œil>.npz ; recalculées seulement pour les modèles nouveaux."""
    import cv2

    from moteur.images import lire_image
    from moteur.oeil_dinov2 import charger, empreintes

    vignettes = Path(vignettes)
    fichier = vignettes / f"empreintes-{nom_oeil}.npz"
    connus: dict[str, np.ndarray] = {}
    couleurs: dict[str, list] = {}
    if fichier.is_file():
        z = np.load(fichier, allow_pickle=False)
        connus = {str(i): v for i, v in zip(z["ids"], z["vecteurs"])}
        if CLE_COULEURS in z.files:
            couleurs = {str(i): [int(x) for x in c] for i, c in zip(z["ids"], z[CLE_COULEURS])}
    presents = sorted(p.name[:-6] for p in vignettes.glob("*-a.jpg") if (vignettes / (p.name[:-6] + "-b.jpg")).is_file())
    nouveaux = [i for i in presents if i not in connus]
    if nouveaux:
        oeil = oeil or charger(nom_oeil)
        for debut in range(0, len(nouveaux), 128):
            lot = nouveaux[debut:debut + 128]
            images = []
            for ident in lot:
                for suffixe in ("a", "b"):
                    image = lire_image(vignettes / f"{ident}-{suffixe}.jpg")
                    images.append(cv2.resize(image[:, :, ::-1], (COTE, COTE), interpolation=cv2.INTER_AREA))
            e = empreintes(oeil, np.stack(images))
            for k, ident in enumerate(lot):
                connus[ident] = e[2 * k:2 * k + 2]
    sans_couleur = [i for i in connus if i not in couleurs and (vignettes / f"{i}-a.jpg").is_file()]
    if sans_couleur:
        import json

        mesurees = vignettes.parent / "couleurs-mesurees.json"  # la vraie couleur des textures déjà mesurées (moteur.construire)
        vraies = json.loads(mesurees.read_text(encoding="utf-8")) if mesurees.is_file() else {}
        for ident in sans_couleur:  # la couleur de chaque modèle : mesurée sur sa texture, sinon lue sur sa vignette et étalonnée
            couleurs[ident] = ([int(round(float(c))) for c in vraies[ident]] if vraies.get(ident)
                               else couleur_d_une_vignette(lire_image(vignettes / f"{ident}-a.jpg")[:, :, ::-1]))
    if nouveaux or sans_couleur:
        ids = sorted(connus)
        np.savez(fichier, ids=np.array(ids), vecteurs=np.stack([connus[i] for i in ids]).astype(np.float32),
                 **{CLE_COULEURS: np.array([couleurs.get(i, [FOND, FOND, FOND]) for i in ids], np.int16)})
    la = set(presents)
    ids = [i for i in sorted(connus) if i in la]
    return {"ids": ids, "vecteurs": np.stack([connus[i] for i in ids]).astype(np.float32) if ids else np.zeros((0, 2, 1), np.float32),
            "couleurs": {i: couleurs[i] for i in ids if i in couleurs}}


# la FORME dite par la lecture (« ronde », « rectangulaire ») écarte les modèles dont le NOM dit le contraire
NOMS_CONTRAIRES = {"rond": ("rectang", "square"), "anguleux": ("round", "oval", "circular", "circle")}
FORMES_DITES = {"ronde": "rond", "rond": "rond", "ovale": "rond", "rectangulaire": "anguleux", "carrée": "anguleux", "carré": "anguleux"}


# (2/12/2026) LES MOTS DE LA LECTURE choisissent parmi les modèles : ce que la lecture des photos dit de la MATIÈRE ou du STYLE
# d'un meuble (« capitonné », « cuir », « plateau de verre ») et les mots anglais du titre des modèles du catalogue (ABO) qui le
# disent. Avant, la lecture disait « chaise rouge, médaillon » et Atelya choisissait sur la seule ressemblance de l'image (NT,
# 1/12 : « les meubles ne sont pas les mêmes »). Un mot sans aucun modèle de la sorte (« médaillon ») ne change rien.
MOTS_DITS = {
    "capitonn": ("tufted", "chesterfield", "button"),
    "cuir": ("leather",),
    "velours": ("velvet",),
    "rotin": ("rattan", "wicker", "cane"),
    "osier": ("wicker", "rattan"),
    "cann": ("cane", "rattan"),
    "verre": ("glass",),
    "laiton": ("brass",),
    "marbre": ("marble",),
    "filaire": ("wire",),
    r"club\b": ("club",),
    "chesterfield": ("chesterfield",),
    # (3/12/2026) pas « mid-century » : aucun titre du catalogue ne dit « scandinavian » ni « danish », et les « Mid-Century »
    # (Rivet) sont pour la plupart des chaises TAPISSÉES dont le titre ne le dit pas (app-004 : chaise blanche en bois devenue
    # chaise de tissu gris)
    "scandinave": ("scandinavian", "danish", "nordic"),
    "industriel": ("industrial",),
    "laqu": ("lacquer", "glossy", "gloss"),
    r"lin\b": ("linen",),  # le mot exact : pas « linge »
    "bouclette": ("boucle", "sherpa", "teddy"),
    "fer forgé": ("wrought iron",),
    # (3/12/2026) des mots de FORME que les titres du catalogue portent (compté : fauteuils « wingback » 30, « swivel » 3 chaises…)
    "pivotant": ("swivel",),
    r"oreilles|bergère": ("wingback",),
    r"rustique|campagne": ("rustic", "farmhouse"),
    r"ancien|ancienne|louis": ("antique", "traditional", "vintage", "french"),
    "coque": ("shell", "molded", "plastic"),
    r"tissu|tapissé": ("upholstered", "fabric"),
    r"latt": ("slat", "slatted"),  # (3/12/2026) banc « à lattes » de la salle d'eau d'app-002
    # (3/12/2026) « pieds bois clair » des chaises d'app-001 et d'app-004 : les titres disent « Wood Legs », « White / Natural »
    r"pieds? (?:en )?bois": ("wood leg", "wooden leg", "natural"),
}
MOTS_MIN = 1  # il suffit d'un modèle de la sorte qui porte le mot pour que le mot décide

# (2/12/2026) CE QUI SAUTE AUX YEUX ET QUE LA LECTURE N'A PAS DIT : un capitonnage, du rotin se voient de loin ; la lecture qui
# décrit un meuble sans les nommer dit qu'il n'en a pas (lit de la chambre 1 d'app-002 : « tête de lit haute en panneau blanc »,
# le catalogue posait une tête de lit capitonnée). Les modèles qui portent ces mots sont alors écartés (s'il en reste d'autres).
MARQUANTS = {
    r"capitonn|chesterfield": ("tufted", "chesterfield", "button"),
    r"rotin|osier|cann": ("rattan", "wicker", "cane"),
}
# (3/12/2026) … et PAR SORTE : une CHAISE (un tabouret, un banc) décrite sans aucun mot de garniture n'est pas rembourrée
# (app-004 : « chaise blanche, scandinave, pieds bois clair » recevait une chaise tapissée de tissu gris, « scandinave » = les
# « mid-century » du catalogue, rembourrées pour la plupart ; app-005 : chaise en contreplaqué devenue chaise tapissée)
MARQUANTS_PAR_SORTE = {
    ("chaise", "tabouret", "banc"): {
        r"tissu|tapiss|rembourr|garni|velours|bouclette|lin\b|cuir|simili|capitonn|coussin|ray[ée]|toile": (
            "upholstered", "fabric", "velvet", "felt", "leather", "cushion", "padded", "linen", "boucle")},
}  # (les titres disent souvent la garniture sans « upholstered » : « Felt Grey », « Faux Leather », « Wide Cushion » ; pas « canvas » : la toile tendue sur cadre métal d’app-005 est la plus proche de son contreplaqué)


def mots_absents(phrases, categorie: str | None = None) -> list[str]:
    """Les mots anglais des modèles à écarter : ce qui se remarque et que la lecture, qui DÉCRIT le meuble, ne dit pas
    (MARQUANTS, et ceux de la sorte du meuble : MARQUANTS_PAR_SORTE)."""
    import re

    texte = " ".join(str(p or "").lower() for p in phrases).strip()
    if not texte:  # aucune description : on ne sait rien
        return []
    marquants = dict(MARQUANTS)
    for sortes, m in MARQUANTS_PAR_SORTE.items():
        if categorie in sortes:
            marquants.update(m)
    return [a for fr, anglais in marquants.items() if not re.search(r"\b(?:" + fr + ")", texte) for a in anglais]


def sans_les_mots(modeles: list[dict], absents) -> list[dict]:
    """Les modèles dont le titre ne porte aucun des mots `absents` (mot entier au début) ; tous s'il n'en resterait aucun."""
    import re

    if not absents:
        return modeles
    motif = re.compile(r"\b(?:" + "|".join(map(re.escape, absents)) + ")")
    restent = [e for e in modeles if not motif.search((e.get("name") or "").lower())]
    return restent or modeles


def mots_anglais(phrases) -> list[tuple[str, ...]]:
    """Les mots anglais à chercher dans les titres du catalogue, d'après les phrases de la lecture ([] si rien d'utile)."""
    import re

    texte = " ".join(str(p or "").lower() for p in phrases)
    return [anglais for fr, anglais in MOTS_DITS.items() if re.search(r"\b" + fr, texte)]  # (les clés sont des motifs)


def mots_sans_modele(modeles: list[dict], groupes_de_mots: list[tuple[str, ...]]) -> list[tuple[str, ...]]:
    """Les mots dits qu'AUCUN des `modeles` ne porte dans son titre (3/12/2026) : le catalogue n'a pas ce que la lecture
    décrit (aucun banc « à lattes »)."""
    return [g for g in groupes_de_mots if not any(a in (e.get("name") or "").lower() for e in modeles for a in g)]


def avec_les_mots(modeles: list[dict], groupes_de_mots: list[tuple[str, ...]]) -> list[dict]:
    """Les modèles dont le titre porte LE PLUS des mots dits (un mot que AUCUN modèle ne porte ne compte pas) ; tous si aucun
    n'en porte. (3/12/2026) Avant : les mots étaient appliqués l'un après l'autre dans l'ordre de MOTS_DITS, et le premier
    décidait seul (app-001 : « grise, tissu, coque, pieds bois » → « coque » d'abord → chaise en plastique, alors qu'une chaise
    « Upholstered … Wood Legs, Gray » portait deux des mots dits)."""
    if not groupes_de_mots:
        return modeles
    compte = [sum(any(a in (e.get("name") or "").lower() for a in anglais) for anglais in groupes_de_mots) for e in modeles]
    plus = max(compte, default=0)
    if plus == 0:
        return modeles
    portent = [e for e, n in zip(modeles, compte) if n == plus]
    return portent if len(portent) >= MOTS_MIN else modeles


def choisir(categorie: str, dimensions, vues: np.ndarray, liste: list[dict], catalogue: dict, exclure=(), couleur=None,
            forme: str | None = None, mots=(), absents=()) -> dict | None:
    """Le modèle de la sorte `categorie` qui ressemble le plus aux `vues` du meuble (k, D : une empreinte par vue entière),
    parmi ceux dont les proportions vont avec `dimensions` et, si la `couleur` du meuble est donnée ([r, g, b] vue sur la
    photo), dont la couleur en est proche (COULEUR_MAX ; s'il n'y en a aucun, les COULEUR_MIN_CANDIDATS plus proches). Rend {"id", "note"
    (ressemblance, de −1 à 1), "taille" (écart de proportions), "candidats" (combien ont été regardés), "second" (note du
    suivant), "couleur" (écart de couleur du modèle choisi)} ; None sans vue ni candidat."""
    from moteur.meubles import candidats, ecart

    if vues is None or len(vues) == 0 or not catalogue["ids"]:
        return None
    rang = {ident: k for k, ident in enumerate(catalogue["ids"])}
    c = [e for e in candidats(categorie, liste) if e["id"] in rang and e["id"] not in exclure]
    contraires = NOMS_CONTRAIRES.get(FORMES_DITES.get(forme or "", ""), ())
    if contraires:
        c = [e for e in c if not any(mot in (e.get("name") or "").lower() for mot in contraires)]
    c = sans_les_mots(c, absents)
    if not c:
        return None
    # la forme vue de dessus d'abord (ABO : size_metres = [largeur, hauteur, profondeur]) ; sans modèle de cette forme : rien
    long_large = lambda l, p: abs(math.log(max(l, 1e-3) / max(p, 1e-3)))  # noqa: E731
    voulue = long_large(float(dimensions[0]), float(dimensions[1]))
    c = [e for e in c if abs(long_large(e["size_metres"][0], e["size_metres"][2]) - voulue) <= EMPRISE_MAX]
    if not c:
        return None
    c.sort(key=lambda e: (ecart(e, dimensions), e["id"]))
    retenus = [e for e in c if ecart(e, dimensions) <= TAILLE_MAX]
    if len(retenus) < RETENUS_MIN:
        retenus = c[:RETENUS_MIN]
    par_les_mots = par_la_couleur = False
    if mots:  # la matière ou le style dits par la lecture : d'abord parmi les modèles de la bonne taille, sinon de la sorte
        dits = avec_les_mots(retenus, list(mots))
        if dits is retenus:
            plus_large = avec_les_mots(c, list(mots))
            dits = plus_large if plus_large is not c else retenus
        par_les_mots = dits is not retenus  # les mots ont décidé : même un ou deux modèles valent un choix
        retenus = dits
    ecarts = {}
    connues = catalogue.get("couleurs") or {}
    if couleur is not None and connues:
        ecarts = {e["id"]: ecart_de_couleur(connues[e["id"]], couleur) for e in retenus if e["id"] in connues}
        # UNE COULEUR VIVE se remarque plus que la forme (fauteuil jaune d'app-001 sorti crème, 30/11/2026) : la tolérance est
        # alors plus étroite. Un gris, un blanc, un bois gardent la tolérance large (leur clarté dépend de l'éclairage).
        a_, b_ = _lab(couleur)[0][1:]
        seuil = COULEUR_MAX_VIVE if float(np.hypot(a_, b_)) >= VIVE else COULEUR_MAX
        de_la_couleur = [e for e in retenus if ecarts.get(e["id"], np.inf) <= seuil]
        # (2/12/2026) quelques modèles SEULEMENT de cette couleur : ce sont les bons (le fauteuil jaune moutarde d'app-001, seul de
        # sa couleur au catalogue, était refusé faute de « trois modèles à comparer » et sortait en cuir brun par défaut)
        par_la_couleur = bool(de_la_couleur) and len(de_la_couleur) < len(retenus)
        if not de_la_couleur:  # aucun modèle de cette couleur : les plus proches (un seul bleu vaut mieux que cinq gris)
            de_la_couleur = sorted((e for e in retenus if e["id"] in ecarts), key=lambda e: (ecarts[e["id"]], e["id"]))[:COULEUR_MIN_CANDIDATS]
        retenus = de_la_couleur or retenus
    v = catalogue["vecteurs"][[rang[e["id"]] for e in retenus]]  # (n, 2, D)
    # chaque vue du meuble contre les deux vignettes du modèle : la meilleure des deux ; puis la moyenne sur les vues
    notes = np.einsum("nvd,kd->nvk", v, np.asarray(vues, np.float32)).max(1).mean(1)
    # parmi les modèles « de la couleur », l'écart de couleur qui reste pèse encore : à ressemblance voisine, le plus proche en
    # couleur gagne (le canapé gris d'app-001 recevait un canapé crème, 4 millièmes plus « ressemblant » que des gris)
    classement = notes - POIDS_COULEUR * np.array([ecarts.get(e["id"], 0.0) for e in retenus]) if ecarts else notes
    ordre = np.argsort(-classement)
    meilleur = retenus[int(ordre[0])]
    return {"id": meilleur["id"], "note": round(float(notes[ordre[0]]), 4), "taille": round(float(ecart(meilleur, dimensions)), 3),
            "candidats": len(retenus), "par_les_mots": (bool(mots) and par_les_mots) or par_la_couleur, "second": round(float(notes[ordre[1]]), 4) if len(ordre) > 1 else None,
            "couleur": round(ecarts[meilleur["id"]], 1) if meilleur["id"] in ecarts else None,
            "nom": (meilleur.get("name") or "")[:80]}
