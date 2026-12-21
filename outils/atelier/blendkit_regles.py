"""Les règles des meubles BlenderKit qui se calculent sans Blender (essayées par tests/test_blendkit.py).

Un modèle BlenderKit arrive tel que son auteur l'a fait : parfois la tête en bas (une suspension posée sur son socle de plafond),
couché (un cadre à plat), ou dans une autre unité. Rien n'est inventé ici : on remet debout, et à une taille de meuble.
"""
import re

# la plus grande largeur (vue de dessus) crédible par sorte, en mètres : (la plus petite, la plus grande)
LARGEURS = {"canape": (1.0, 5.0), "fauteuil": (0.45, 1.6), "chaise": (0.3, 1.0), "tabouret_haut": (0.25, 0.8), "table_basse": (0.35, 2.2),
            "table_d_appoint": (0.2, 1.2), "table": (0.6, 4.5), "bureau": (0.6, 3.0), "chaise_de_bureau": (0.4, 1.1), "lit": (0.8, 3.2),
            "table_de_chevet": (0.2, 1.1), "commode": (0.4, 2.6), "rangement": (0.3, 4.0), "bibliotheque": (0.3, 4.5),
            "meuble_tv": (0.6, 4.0), "banc": (0.4, 2.6), "tapis": (0.4, 6.0), "lampadaire": (0.15, 2.0), "lampe": (0.06, 0.9),
            "suspension": (0.08, 2.5), "miroir": (0.15, 2.5), "plante": (0.08, 2.5), "television": (0.4, 2.6)}
AU_MUR = ("miroir", "tableau")  # accrochés, dos au mur
SUR_UN_MEUBLE = ("lampe", "television", "plante")  # posés sur le meuble qui est dessous, s'il y en a un
PAS_UN_SUPPORT = ("cloison", "canape", "fauteuil", "chaise", "chaise_de_bureau", "tabouret_haut", "lit", "tapis", "suspension", "lampadaire", "lampe",
                  "miroir", "tableau", "television", "plante")
UNITES = (0.001, 0.01, 0.0254, 0.1, 0.3048, 3.28084, 10.0, 39.3701, 100.0, 1000.0)


def largeur_corrigee(sorte, taille, largeur_attendue=None):
    """La largeur (x) à donner au modèle si sa taille est invraisemblable, sinon None. taille : (x, y, z) en mètres."""
    mini, maxi = LARGEURS.get(sorte, (0.03, 8.0))
    grande = max(taille[0], taille[1])
    if grande <= 0 or mini / 2 <= grande <= maxi * 2:  # (un peu grand ou petit : le choix de NT, pas une erreur)
        return None
    bonnes = [u for u in UNITES if mini <= grande * u <= maxi]
    if bonnes:  # une erreur d'unité (centimètres lus comme des mètres…) : la plus proche de ce qu'on attend
        cible = largeur_attendue or (mini * maxi) ** 0.5
        u = min(bonnes, key=lambda u: max(grande * u / cible, cible / (grande * u)))
        return taille[0] * u
    return taille[0] * (largeur_attendue or (mini * maxi) ** 0.5) / grande


def debout(sorte, taille):
    """Les degrés dont tourner le modèle autour de sa largeur pour qu'il soit dans le bon sens : 90 (relever), -90 (coucher), 0."""
    x, y, z = taille
    if sorte in AU_MUR + ("television",) and z < 0.35 * min(x, y) and z < 0.2:
        return 90
    if sorte == "tapis" and z > 0.5 and y < 0.2:
        return -90
    return 0


def tete_en_bas(points):
    """Une suspension arrivée à l'envers : le fil (étroit) part du bas et l'abat-jour (large) est en haut.
    points : [(distance à l'axe, hauteur)]. Un abat-jour seul, sans fil, ne se devine pas : False."""
    if len(points) < 20:
        return False
    bas, haut = min(p[1] for p in points), max(p[1] for p in points)
    if haut - bas < 0.05:
        return False
    tranches = [0.0] * 20
    for r, z in points:
        k = min(19, int((z - bas) / (haut - bas) * 20))
        tranches[k] = max(tranches[k], r)
    large = max(tranches)
    fil = [k for k in range(1, 19) if tranches[k] < 0.15 * large]  # (une tranche sans aucun point : le fil, droit, n'en a qu'aux bouts)
    if len(fil) < 3:
        return False
    abat_jour = [k for k in range(20) if tranches[k] > 0.6 * large]
    return sum(abat_jour) / len(abat_jour) > sum(fil) / len(fil)


def licence_en_clair(code):
    return {"royalty_free": "Royalty Free", "cc_zero": "CC0 (domaine public)"}.get(code or "", code or "non affichée")


def page_du_modele(asset_base_id):
    return f"https://www.blendkit.com/asset-gallery-detail/{asset_base_id}/"


def fiche_du_logement(donnees, fichier, sorte, date):
    """La trace d'un modèle, à partir de ce que le module BlenderKit a écrit sur l'objet arrivé."""
    auteur = donnees.get("author") or {}
    nom = auteur.get("fullName") or " ".join(x for x in (auteur.get("firstName"), auteur.get("lastName")) if x)
    return {"id": "bk-" + str(donnees.get("assetBaseId")), "nom": donnees.get("displayName") or donnees.get("name") or "meuble BlenderKit",
            "nom_du_fichier": donnees.get("name") or "", "auteur": nom or "inconnu", "source": "BlenderKit",
            "identifiant": donnees.get("assetBaseId"), "version": donnees.get("id"), "page": page_du_modele(donnees.get("assetBaseId")),
            "licence": licence_en_clair(donnees.get("license")), "date": date, "sorte": sorte, "fichier": fichier, "remplace": []}


def collection_a_prendre(noms, voulu):
    """Le nom de la collection du modèle dans son fichier (BlenderKit lui donne le nom du modèle)."""
    propre = lambda s: re.sub(r"\s+", " ", s or "").strip().lower()  # noqa: E731
    return next((n for n in noms if propre(n) == propre(voulu)), None) or (noms[0] if noms else None)


def mots_blendkit(mots, sorte):
    """« blue fabric sofa » → « blue sofa » : un seul mot avant la sorte (avec deux, BlenderKit n'a presque plus rien à montrer), et
    « dining chair », car « chair » seul rend surtout des sièges de bureau."""
    avant = mots.removesuffix(sorte).split() if sorte else mots.split()
    return " ".join(avant[:1] + [{"chair": "dining chair"}.get(sorte, sorte)]).strip()
