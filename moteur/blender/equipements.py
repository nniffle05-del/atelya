"""Script lu par Blender (importé par sur_mesure.py) : les ÉQUIPEMENTS du logement dessinés par Atelya (16/11/2026).

Pourquoi : une cheminée, un radiateur, un évier, une baignoire, un WC ne sont ni des murs ni des meubles de catalogue ; sans
eux, la cuisine et la salle de bains de la maquette sont vides et le séjour n'a pas sa cheminée (demande de NT du 16/11/2026 :
« dessiner les équipements que la lecture a compris », sans rien télécharger). Chaque sorte a sa forme, faite de boîtes et de
cylindres aux dimensions du meuble (moteur/equipements.py décide la place et la taille ; ici on ne fait que dessiner).

Repère local, comme sur_mesure.py : largeur le long de x (centrée), profondeur le long de y (l'avant vers -y, le dos — le mur —
vers +y), hauteur le long de z (0 = bas de l'objet). Le premier morceau de chaque équipement s'appelle « Bloc_<id> ».
"""
import math

import bpy

from sur_mesure import JOINT, boite, materiau

BLANC = (238, 238, 234)
INOX = (196, 198, 201)
# Un métal « pur » (métal = 1) ne renvoie que ce qui l'entoure : dans une cuisine sans fenêtre, l'évier et le réfrigérateur
# sortaient NOIRS (vu sur app-004 le 16/11/2026). Un inox brossé garde donc une part de couleur propre (métal 0,55, peu brillant).
METAL_INOX, RUGOSITE_INOX = 0.55, 0.42
NOIR = (22, 22, 24)


def _teinte(m, defaut):
    return tuple(m.get("couleur") or defaut)


def prisme(nom, centre, rayons, z, mat, racine, collection, cotes=28, pied=1.0):
    """Un cylindre droit à base ovale (centre x, y ; rayons le long de x et de y ; z du bas et du haut) ; `pied` < 1 resserre le
    bas (une cuvette, un abat-jour)."""
    (cx, cy), (rx, ry), (z0, z1) = centre, rayons, z
    sommets = []
    for k in range(cotes):
        a = 2 * math.pi * k / cotes
        sommets.append((cx + rx * pied * math.cos(a), cy + ry * pied * math.sin(a), z0))
    for k in range(cotes):
        a = 2 * math.pi * k / cotes
        sommets.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z1))
    faces = [tuple(reversed(range(cotes))), tuple(range(cotes, 2 * cotes))]
    faces += [(k, (k + 1) % cotes, cotes + (k + 1) % cotes, cotes + k) for k in range(cotes)]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, [], faces)
    me.update()
    for f in me.polygons[2:]:
        f.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(nom, me)
    o.parent = racine
    collection.objects.link(o)
    return o


def disque_de_face(nom, centre, rayon, y, mat, racine, collection, cotes=28):
    """Un disque debout, tourné vers l'avant (centre x, z ; de y[0] à y[1] dans la profondeur) : un hublot, un bouton."""
    (cx, cz), (y0, y1) = centre, y
    sommets = []
    for yy in (y0, y1):
        for k in range(cotes):
            a = 2 * math.pi * k / cotes
            sommets.append((cx + rayon * math.cos(a), yy, cz + rayon * math.sin(a)))
    faces = [tuple(range(cotes)), tuple(reversed(range(cotes, 2 * cotes)))]
    faces += [(k, cotes + k, cotes + (k + 1) % cotes, (k + 1) % cotes) for k in range(cotes)]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, [], faces)
    me.update()
    me.materials.append(mat)
    o = bpy.data.objects.new(nom, me)
    o.parent = racine
    collection.objects.link(o)
    return o


def _inox():
    return materiau("Inox", INOX, RUGOSITE_INOX, METAL_INOX)


def _ceramique():
    return materiau("Ceramique", (244, 244, 241), 0.12)


def _chrome():
    return materiau("Chrome", (214, 216, 219), 0.2, 0.8)


def _robinet(ident, x, y, z, racine, collection, hauteur=0.22, portee=0.14):
    """Un mitigeur : un fût debout et un bec qui avance vers l'avant (-y)."""
    chrome = _chrome()
    prisme(f"Robinet_{ident}_fut", (x, y), (0.014, 0.014), (z, z + hauteur), chrome, racine, collection, cotes=12)
    boite(f"Robinet_{ident}_bec", (x, y - portee / 2, z + hauteur - 0.022), (0.022, portee, 0.022), chrome, racine, collection, biseau=0.004)


# ------------------------------------------------------------------ séjour, chambres
def cheminee(m, racine, collection):
    """Une cheminée à manteau : deux jambages, un linteau, une tablette qui dépasse, le foyer noir, la plaque de sol devant."""
    L, P, H = m["dimensions"]
    pierre = materiau(f"Cheminee_{m['id']}", _teinte(m, (232, 229, 222)), 0.3)
    jambage, tablette = min(0.2, L * 0.16), 0.045
    linteau = min(0.24, H * 0.2)
    boite("Bloc_" + m["id"], (0, 0, H - tablette - linteau), (L, P, linteau), pierre, racine, collection, biseau=0.004)
    for cote in (-1, 1):
        boite(f"Jambage_{m['id']}_{'g' if cote < 0 else 'd'}", (cote * (L - jambage) / 2, 0, 0), (jambage, P, H - tablette - linteau),
              pierre, racine, collection, biseau=0.004)
    boite(f"Tablette_{m['id']}", (0, -0.02, H - tablette), (L + 0.08, P + 0.04, tablette), pierre, racine, collection, biseau=0.006)
    suie = materiau("Foyer", (16, 15, 14), 0.9)
    boite(f"Foyer_{m['id']}", (0, 0.03, 0), (L - 2 * jambage, P - 0.06, H - tablette - linteau), suie, racine, collection, biseau=0.0)
    boite(f"Atre_{m['id']}", (0, -P / 2 - 0.2, 0), (L - 2 * jambage + 0.1, 0.4, 0.012), materiau("Atre", (58, 54, 50), 0.4), racine,
          collection, biseau=0.002)


RADIATEUR_PLAT = ("plat", "panneau", "lisse", "convecteur")  # mots de la lecture qui disent un radiateur sans éléments


def radiateur(m, racine, collection):
    """Un radiateur à eau : un corps plat et ses éléments verticaux ; haut et étroit (plus de 1 m) : un sèche-serviettes, deux
    montants et des barreaux."""
    L, P, H = m["dimensions"]
    email = materiau("Radiateur", _teinte(m, (240, 240, 237)), 0.3)
    if H > 1.0:
        boite("Bloc_" + m["id"], (-L / 2 + 0.02, 0, 0), (0.04, min(P, 0.04), H), email, racine, collection, biseau=0.006)
        boite(f"Montant_{m['id']}", (L / 2 - 0.02, 0, 0), (0.04, min(P, 0.04), H), email, racine, collection, biseau=0.006)
        n = max(4, int(H / 0.09))
        for k in range(n):
            if k % 6 == 5:
                continue  # un vide tous les cinq barreaux, où pend la serviette
            boite(f"Barreau_{m['id']}_{k + 1}", (0, -0.012, 0.05 + k * (H - 0.1) / max(n - 1, 1) - 0.011), (L - 0.06, 0.022, 0.022), email,
                  racine, collection, biseau=0.006)
        return
    if any(mot in str(m.get("description") or "").lower() for mot in RADIATEUR_PLAT):
        # un radiateur PLAT (panneau lisse, électrique ou à eau : ce que la lecture de la photo a dit) : une façade unie aux
        # bords arrondis, décollée du mur, et la grille sombre de son dessus (30/11/2026 ; avant : toujours à éléments)
        epais = min(P, 0.07)
        boite("Bloc_" + m["id"], (0, -P / 2 + epais / 2, 0), (L, epais, H), email, racine, collection, biseau=0.012)
        boite(f"Grille_{m['id']}", (0, -P / 2 + epais / 2, H - 0.002), (L * 0.92, epais * 0.5, 0.004), materiau("Grille_radiateur", (150, 150, 150), 0.5),
              racine, collection, biseau=0.0)
        return
    boite("Bloc_" + m["id"], (0, P * 0.2, 0.02), (L, P * 0.6, H - 0.04), email, racine, collection, biseau=0.004)
    n = max(3, round(L / 0.075))
    pas = L / n
    for k in range(n):
        boite(f"Element_{m['id']}_{k + 1}", (-L / 2 + (k + 0.5) * pas, -P * 0.2, 0), (pas * 0.62, P * 0.6, H), email, racine, collection,
              biseau=0.008)


def applique(m, racine, collection):
    """Une applique murale : une platine au mur, un abat-jour clair devant."""
    L, P, H = m["dimensions"]
    boite("Bloc_" + m["id"], (0, P / 2 - 0.012, H * 0.3), (min(0.09, L * 0.6), 0.024, H * 0.4), materiau("Platine", (150, 150, 152), 0.35, 0.6),
          racine, collection, biseau=0.003)
    prisme(f"Abat_jour_{m['id']}", (0, -P * 0.1), (L / 2, P * 0.4), (H * 0.1, H * 0.9), materiau("Abat_jour", _teinte(m, (244, 238, 222)), 0.7),
           racine, collection, pied=0.8)


def plafonnier(m, racine, collection):
    """Un plafonnier collé au plafond (un disque opalin) ; très allongé : une rampe de spots."""
    L, P, H = m["dimensions"]
    if L > 2.2 * P:
        metal = materiau("Rampe", _teinte(m, (236, 236, 233)), 0.35)
        boite("Bloc_" + m["id"], (0, 0, H - 0.03), (L, min(P, 0.06), 0.03), metal, racine, collection, biseau=0.004)
        n = max(2, round(L / 0.35))
        for k in range(n):
            x = -L / 2 + (k + 0.5) * L / n
            prisme(f"Spot_{m['id']}_{k + 1}", (x, 0), (0.04, 0.04), (0.0, H - 0.03), metal, racine, collection, cotes=16, pied=1.15)
        return
    prisme("Bloc_" + m["id"], (0, 0), (L / 2, P / 2), (0.0, H), materiau("Opalin", (247, 245, 238), 0.5), racine, collection, pied=0.86)


def rosace(m, racine, collection):
    """Une ROSACE de plâtre collée au plafond : des anneaux étagés, du plus large (contre le plafond) au plus petit (le
    culot), et une couronne de feuilles en relief, du même blanc que le plafond (1/12/2026)."""
    L, P, H = m["dimensions"]
    platre = materiau("Rosace", _teinte(m, (246, 245, 241)), 0.75)
    r = L / 2
    # du plafond vers le bas : le fond, une gorge, la couronne, un tore, le culot
    gradins = [(1.00, 0.30), (0.86, 0.45), (0.72, 0.62), (0.55, 0.78), (0.34, 0.92), (0.16, 1.00)]
    for k, (part, profondeur) in enumerate(gradins):
        z0 = H * (1.0 - profondeur)
        prisme(f"Rosace_{m['id']}_{k + 1}", (0, 0), (r * part, r * part), (z0, H), platre, racine, collection, cotes=48)
    n = 16  # la couronne de feuilles
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = math.cos(a) * r * 0.64, math.sin(a) * r * 0.64
        prisme(f"Feuille_{m['id']}_{k + 1}", (x, y), (r * 0.09, r * 0.09), (H * 0.32, H * 0.5), platre, racine, collection, cotes=8)


def etagere_murale(m, racine, collection):
    """Des étagères au mur (ou une niche à étagères) : un fond, deux joues, des tablettes tous les 30-35 cm."""
    L, P, H = m["dimensions"]
    rgb = _teinte(m, (240, 239, 235))
    bois = materiau(f"Etagere_{m['id']}", rgb, 0.45)
    fond = materiau(f"Etagere_fond_{m['id']}", tuple(int(v * 0.88) for v in rgb), 0.6)
    ep = 0.022
    boite("Bloc_" + m["id"], (0, P / 2 - 0.006, 0), (L, 0.012, H), fond, racine, collection, biseau=0.0)
    for cote in (-1, 1):
        boite(f"Joue_{m['id']}_{'g' if cote < 0 else 'd'}", (cote * (L - ep) / 2, 0, 0), (ep, P, H), bois, racine, collection, biseau=0.002)
    n = max(2, round(H / 0.33) + 1)
    for k in range(n):
        boite(f"Tablette_{m['id']}_{k + 1}", (0, 0, k * (H - ep) / (n - 1)), (L - 2 * ep, P, ep), bois, racine, collection, biseau=0.002)


def porte_de_placard(m, racine, collection):
    """Une porte de placard prise dans un mur (12/12/2026) : un vantail plat de la couleur dite (blanc sinon), son cadre fin sur
    trois côtés, le trait sombre du jeu entre les deux, un bouton. Les mots de la lecture : « sans cadre », « invisible »,
    « à fleur » → pas de cadre (un simple trait dans le mur) ; « sans poignée », « à pousser » → pas de bouton."""
    L, P, H = m["dimensions"]
    dit = str(m.get("description") or "").lower()
    laque = materiau(f"Porte_de_placard_{m['id']}", _teinte(m, BLANC), 0.4)
    ombre = materiau("Porte_de_placard_jeu", (58, 56, 54), 0.9)
    cadre = 0.0 if any(mot in dit for mot in ("sans cadre", "invisible", "fleur")) else min(0.05, L * 0.08)
    jeu, sous = 0.003, 0.008
    # le fond sombre, contre le mur : il ne se voit que par le jeu de 3 mm autour du vantail et par le jour sous la porte
    boite(f"Jeu_{m['id']}", (0, P / 2 - 0.002, 0), (min(L, L - 2 * cadre + 0.002), 0.004, min(H, H - cadre + 0.001)), ombre, racine, collection,
          biseau=0.0)
    boite("Bloc_" + m["id"], (0, P / 2 - 0.013, sous), (L - 2 * cadre - 2 * jeu, 0.018, H - cadre - jeu - sous), laque, racine, collection,
          biseau=0.002)
    if cadre:
        for nom, cote in (("g", -1), ("d", 1)):
            boite(f"Montant_{m['id']}_{nom}", (cote * (L - cadre) / 2, P / 2 - 0.014, 0), (cadre, 0.028, H), laque, racine, collection, biseau=0.003)
        boite(f"Traverse_{m['id']}", (0, P / 2 - 0.014, H - cadre), (L - 2 * cadre, 0.028, cadre), laque, racine, collection, biseau=0.003)
    if not any(mot in dit for mot in ("sans poign", "pousser")):
        disque_de_face(f"Bouton_{m['id']}", (L / 2 - cadre - 0.06, min(1.0, H * 0.5)), 0.014, (-P / 2, P / 2 - 0.022),
                       materiau("Porte_de_placard_bouton", (176, 178, 180), 0.35, 0.6), racine, collection)


# ------------------------------------------------------------------ cuisine
def refrigerateur(m, racine, collection):
    """Un réfrigérateur posé : un corps, deux portes (congélateur en bas), deux poignées."""
    L, P, H = m["dimensions"]
    rgb = _teinte(m, INOX)
    metal = METAL_INOX if max(rgb) - min(rgb) < 12 and 150 < sum(rgb) / 3 < 215 else 0.0  # un gris neutre moyen : de l'inox
    boite("Bloc_" + m["id"], (0, 0.012, 0), (L, P - 0.024, H), materiau(f"Frigo_corps_{m['id']}", tuple(int(v * 0.85) for v in rgb), 0.5, metal),
          racine, collection, biseau=0.0)
    porte = materiau(f"Frigo_{m['id']}", rgb, 0.4, metal)
    coupe = H * 0.36
    y = -P / 2 + 0.012
    for k, (z0, z1) in enumerate(((0.05, coupe), (coupe, H)), start=1):
        boite(f"Porte_{m['id']}_{k}", (0, y, z0 + JOINT / 2), (L - JOINT, 0.024, z1 - z0 - JOINT), porte, racine, collection, biseau=0.006)
    poignee = materiau("Poignee_frigo", (120, 121, 124), 0.35, 0.6)
    boite(f"Poignee_{m['id']}_1", (-L / 2 + 0.05, y - 0.03, coupe - 0.32), (0.02, 0.03, 0.28), poignee, racine, collection, biseau=0.004)
    boite(f"Poignee_{m['id']}_2", (-L / 2 + 0.05, y - 0.03, coupe + 0.06), (0.02, 0.03, 0.5), poignee, racine, collection, biseau=0.004)


def four(m, racine, collection):
    """La façade d'un four (ou d'un micro-ondes) encastré : un bandeau de commande en inox, une porte en verre noir, une
    poignée. L'objet est mince (il est posé SUR la façade du meuble qui le porte)."""
    L, P, H = m["dimensions"]
    e = float(m.get("enfonce") or 0.0)  # (3/12/2026) logé dans la niche de son meuble (niches.py) : le dessin recule d'autant
    L = min(L, float(m.get("l_niche") or L) + 0.004)  # et tient entre les côtés du meuble
    bandeau = min(0.1, H * 0.2)
    boite("Bloc_" + m["id"], (0, e, 0), (L - 0.006, P, H - bandeau), materiau("Four", (25, 25, 27), 0.08), racine, collection, biseau=0.003)
    boite(f"Bandeau_{m['id']}", (0, e, H - bandeau), (L - 0.006, P, bandeau - 0.003), _inox(), racine, collection,
          biseau=0.003)
    boite(f"Poignee_{m['id']}", (0, e - P / 2 - 0.022, H - bandeau - 0.06), (L * 0.8, 0.018, 0.018), _inox(), racine,
          collection, biseau=0.006)
    for k in (-1, 1):
        disque_de_face(f"Bouton_{m['id']}_{'g' if k < 0 else 'd'}", (k * L * 0.32, H - bandeau / 2), min(0.018, bandeau * 0.3),
                       (e - P / 2 - 0.012, e - P / 2), materiau("Bouton", (60, 60, 62), 0.3, 0.8), racine, collection, cotes=16)


def plaque(m, racine, collection):
    """Une plaque de cuisson : une dalle de verre noir sur le plan de travail, quatre foyers marqués."""
    L, P, H = m["dimensions"]
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, H), materiau("Plaque", (14, 14, 16), 0.06), racine, collection, biseau=0.002)
    foyer = materiau("Foyer_plaque", (52, 52, 55), 0.25)
    for (sx, sy, r) in ((-1, 1, 0.095), (1, 1, 0.075), (-1, -1, 0.075), (1, -1, 0.095)):
        prisme(f"Foyer_{m['id']}_{'g' if sx < 0 else 'd'}{'h' if sy > 0 else 'b'}", (sx * L * 0.24, sy * P * 0.22), (min(r, L * 0.2), min(r, P * 0.2)),
               (H, H + 0.0012), foyer, racine, collection, cotes=24)


def hotte(m, racine, collection):
    """Une hotte : un caisson bas qui avance au-dessus de la plaque, et son conduit jusqu'au plafond s'il y a la hauteur."""
    L, P, H = m["dimensions"]
    rgb = _teinte(m, INOX)
    metal = METAL_INOX if max(rgb) - min(rgb) < 12 and 150 < sum(rgb) / 3 < 215 else 0.0
    mat = materiau(f"Hotte_{m['id']}", rgb, 0.3, metal)
    caisson = min(H, 0.09)
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, caisson), mat, racine, collection, biseau=0.004)
    boite(f"Filtre_{m['id']}", (0, 0, -0.004), (L - 0.08, P - 0.08, 0.004), materiau("Filtre_hotte", (120, 121, 124), 0.45, 0.5), racine,
          collection, biseau=0.0)
    if H > caisson + 0.1:
        cote = min(0.28, L * 0.5)
        boite(f"Conduit_{m['id']}", (0, P / 2 - cote / 2, caisson), (cote, cote, H - caisson), mat, racine, collection, biseau=0.004)


def evier(m, racine, collection):
    """Un évier encastré dans le plan de travail : son rebord en inox, la cuve (plus sombre, 1 mm sous le rebord), la bonde, le
    mitigeur. La cuve n'est pas creusée : à l'image, un rectangle plus sombre cerné d'inox se lit comme une cuve."""
    L, P, H = m["dimensions"]
    inox = _inox()
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, 0.006), inox, racine, collection, biseau=0.002)
    egouttoir = L > 0.75
    cuve_l = L * (0.52 if egouttoir else 0.86)
    cx = -L / 2 + 0.04 + cuve_l / 2
    boite(f"Cuve_{m['id']}", (cx, -0.015, 0.006), (cuve_l, P - 0.13, 0.0015), materiau("Cuve", (150, 152, 155), 0.35, METAL_INOX), racine, collection,
          biseau=0.0)
    prisme(f"Bonde_{m['id']}", (cx, -0.015), (0.03, 0.03), (0.0075, 0.009), materiau("Bonde", (70, 70, 72), 0.35, 0.6), racine, collection, cotes=16)
    if egouttoir:
        for k in range(5):
            boite(f"Rainure_{m['id']}_{k + 1}", (L / 2 - 0.06 - k * (L * 0.34 / 5), -0.015, 0.006), (0.008, P - 0.16, 0.0015),
                  materiau("Cuve", (150, 152, 155), 0.35, METAL_INOX), racine, collection, biseau=0.0)
    _robinet(m["id"], cx, P / 2 - 0.045, 0.006, racine, collection, hauteur=0.26, portee=0.17)


def electromenager(m, racine, collection):
    """Un lave-linge ou un lave-vaisselle posé : une caisse blanche, un bandeau de commande, un hublot."""
    L, P, H = m["dimensions"]
    email = materiau(f"Electromenager_{m['id']}", _teinte(m, BLANC), 0.3)
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, H), email, racine, collection, biseau=0.008)
    boite(f"Bandeau_{m['id']}", (0, -P / 2 - 0.002, H - 0.13), (L - 0.03, 0.004, 0.1), materiau("Bandeau", (214, 214, 212), 0.3), racine,
          collection, biseau=0.0)
    disque_de_face(f"Hublot_{m['id']}_cercle", (0, H * 0.45), min(L, H) * 0.3, (-P / 2 - 0.02, -P / 2), _inox(), racine,
                   collection)
    disque_de_face(f"Hublot_{m['id']}", (0, H * 0.45), min(L, H) * 0.23, (-P / 2 - 0.024, -P / 2 - 0.02), materiau("Four", (25, 25, 27), 0.08),
                   racine, collection)


# ------------------------------------------------------------------ salle de bains
def _plan_vasque(m, dit, racine, collection):
    """UN PLAN VASQUE dit par la lecture (2/12/2026) : la vasque est CREUSÉE dans un plan de céramique épais, pas un bol posé
    dessus (salle d'eau d'app-002 : « meuble vasque suspendu, deux tiroirs », rendu en bol sur un meuble à portes). Sous le plan :
    un meuble SUSPENDU (à 30 cm du sol) à tiroirs ou à portes, ou un PIÈTEMENT chromé (quatre pieds fins, app-005)."""
    L, P, H = m["dimensions"]
    blanc = _ceramique()
    ep = 0.12  # épaisseur du plan vasque
    haut = H
    if any(w in dit for w in ("piètement", "pietement")):
        chrome = _chrome()
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), start=1):
            prisme(f"Pied_{m['id']}_{k}", (sx * (L / 2 - 0.05), sy * (P / 2 - 0.05)), (0.012, 0.012), (0.0, haut - ep), chrome, racine,
                   collection, cotes=12)
        boite(f"Barre_{m['id']}", (0, P / 2 - 0.05, 0.25), (L - 0.1, 0.02, 0.02), chrome, racine, collection, biseau=0.0)
    else:
        rgb = _teinte(m, (236, 235, 231))
        mat = materiau(f"Meuble_vasque_{m['id']}", rgb, 0.4)
        bas = 0.3 if "suspendu" in dit else 0.1
        corps = haut - ep - bas
        boite(f"Meuble_{m['id']}", (0, 0.01, bas), (L, P - 0.02, corps), mat, racine, collection, biseau=0.003)
        if bas < 0.2:
            boite(f"Socle_{m['id']}", (0, 0.03, 0), (L - 0.04, P - 0.08, bas), materiau("Socle_meuble", (50, 48, 46), 0.6), racine, collection,
                  biseau=0.0)
        if "tiroir" in dit:
            n = 3 if "trois" in dit else 2
            for k in range(n):
                z0 = bas + k * corps / n
                boite(f"Tiroir_{m['id']}_{k + 1}", (0, -P / 2 + 0.008, z0 + JOINT / 2), (L - 0.008, 0.018, corps / n - JOINT), mat, racine,
                      collection, biseau=0.003)
        else:
            n = 1 if L < 0.55 else 2
            for k in range(n):
                boite(f"Porte_{m['id']}_{k + 1}", (-L / 2 + (k + 0.5) * L / n, -P / 2 + 0.008, bas + 0.005), (L / n - JOINT, 0.018, corps - 0.01),
                      mat, racine, collection, biseau=0.003)
    # le plan, épais, et la vasque creusée dedans (un creux gris clair, ovale, et sa bonde)
    boite("Bloc_" + m["id"], (0, -0.005, haut - ep), (L + 0.01, P + 0.01, ep), blanc, racine, collection, biseau=0.01)
    rx, ry = min(L * 0.34, 0.26), min(P * 0.3, 0.16)
    prisme(f"Creux_{m['id']}", (0, -0.03), (rx, ry), (haut - 0.002, haut + 0.0005), materiau("Creux_vasque", (205, 207, 209), 0.12), racine,
           collection, cotes=36)
    prisme(f"Bonde_{m['id']}", (0, -0.03), (0.02, 0.02), (haut + 0.0005, haut + 0.0015), _chrome(), racine, collection, cotes=14)
    _robinet(m["id"], 0, min(P / 2 - 0.05, ry + 0.06), haut, racine, collection, hauteur=0.18, portee=0.14)


def lavabo(m, racine, collection):
    """Un lavabo. Haut (plus de 50 cm) : un meuble vasque à deux portes, son plan et sa vasque ; bas : la vasque seule, posée
    sur le meuble qui la porte. Dans les deux cas un mitigeur derrière la vasque."""
    L, P, H = m["dimensions"]
    blanc = _ceramique()
    z = 0.0
    dit = str(m.get("description") or "").lower()
    if H > 0.5 and any(w in dit for w in ("meuble vasque", "plan vasque", "intégr", "integr", "suspendu", "piètement", "pietement")):
        _plan_vasque(m, dit, racine, collection)
        return
    if H > 0.5:
        rgb = _teinte(m, (236, 235, 231))
        corps_h = H - 0.14
        boite("Bloc_" + m["id"], (0, 0.01, 0.12), (L, P - 0.02, corps_h - 0.12), materiau(f"Meuble_vasque_{m['id']}", rgb, 0.4), racine,
              collection, biseau=0.003)
        n = 1 if L < 0.55 else 2
        for k in range(n):
            boite(f"Porte_{m['id']}_{k + 1}", (-L / 2 + (k + 0.5) * L / n, -P / 2 + 0.008, 0.125), (L / n - JOINT, 0.018, corps_h - 0.13),
                  materiau(f"Meuble_vasque_{m['id']}", rgb, 0.4), racine, collection, biseau=0.003)
        boite(f"Plan_{m['id']}", (0, -0.005, corps_h), (L + 0.01, P + 0.01, 0.025), blanc, racine, collection, biseau=0.004)
        z = corps_h + 0.025
    vasque_h = 0.115 if H > 0.5 else max(min(H, 0.14), 0.06)
    rx, ry = min(L * 0.36, 0.26), min(P * 0.36, 0.19)
    nom = f"Vasque_{m['id']}" if H > 0.5 else "Bloc_" + m["id"]
    prisme(nom, (0, -0.02), (rx, ry), (z, z + vasque_h), blanc, racine, collection, pied=0.72)
    prisme(f"Creux_{m['id']}", (0, -0.02), (rx - 0.018, ry - 0.018), (z + vasque_h, z + vasque_h + 0.001), materiau("Creux_vasque", (196, 198, 200), 0.1),
           racine, collection)
    prisme(f"Bonde_{m['id']}", (0, -0.02), (0.02, 0.02), (z + vasque_h + 0.001, z + vasque_h + 0.002), _chrome(), racine, collection, cotes=14)
    _robinet(m["id"], 0, min(P / 2 - 0.04, ry + 0.03), z, racine, collection, hauteur=vasque_h + 0.12, portee=0.13)


def baignoire(m, racine, collection):
    """Une baignoire : quatre bords et un fond (on voit le creux), un mitigeur au bout."""
    L, P, H = m["dimensions"]
    blanc = _ceramique()
    bord, fond = 0.055, 0.14
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, fond), blanc, racine, collection, biseau=0.0)
    for cote in (-1, 1):
        boite(f"Bord_{m['id']}_{'av' if cote < 0 else 'ar'}", (0, cote * (P - bord) / 2, fond), (L, bord, H - fond), blanc, racine, collection,
              biseau=0.012)
        boite(f"Bout_{m['id']}_{'g' if cote < 0 else 'd'}", (cote * (L - bord * 1.6) / 2, 0, fond), (bord * 1.6, P - 2 * bord, H - fond), blanc,
              racine, collection, biseau=0.012)
    prisme(f"Bonde_{m['id']}", (L / 2 - 0.3, 0), (0.025, 0.025), (fond, fond + 0.002), _chrome(), racine, collection, cotes=14)
    _robinet(m["id"], L / 2 - 0.045, 0.0, H, racine, collection, hauteur=0.16, portee=0.12)
    dit = str(m.get("description") or "").lower()
    if any(mot in dit for mot in ("pare-baignoire", "pare baignoire", "paroi", "vitr")):
        # (2/12/2026) un PARE-BAIGNOIRE vitré, dit par la lecture (salle de bains d'app-001) : une vitre de 80 cm × 1,40 m posée
        # sur le bord avant, au bout du robinet, avec son profilé chromé contre le mur
        verre = bpy.data.materials.get("verre") or materiau("Verre_douche", (225, 235, 235), 0.02)
        large = min(0.8, L * 0.5)
        boite(f"PareBaignoire_{m['id']}", (L / 2 - large / 2, -(P - bord) / 2, H), (large, 0.008, 1.4), verre, racine, collection, biseau=0.0)
        _cadre_de_paroi(m["id"], large, -(P - bord) / 2, H, H + 1.4, racine, collection, x0=L / 2 - large)
        # la colonne de douche au mur, au-dessus du robinet
        prisme(f"Colonne_{m['id']}", (L / 2 - 0.045, P / 2 - 0.04), (0.012, 0.012), (H + 0.3, H + 1.35), _chrome(), racine, collection, cotes=12)
        prisme(f"Pomme_{m['id']}", (L / 2 - 0.2, P / 2 - 0.2), (0.1, 0.1), (H + 1.33, H + 1.345), _chrome(), racine, collection, cotes=20)


def _cadre_de_paroi(ident, L, y, z0, z1, racine, collection, x0=None):
    """Le CADRE CHROMÉ d'une paroi de verre (2/12/2026) : seule, une vitre est invisible dans le film (douches d'app-002 et
    d'app-005 : on ne voyait que la colonne) ; sur les photos on la voit par ses profilés et sa poignée. Deux montants, une
    barre en haut, une poignée verticale."""
    chrome = _chrome()
    gauche = -L / 2 if x0 is None else x0
    for k, x in enumerate((gauche + 0.01, gauche + L - 0.01)):
        boite(f"Montant_{ident}_{k + 1}", (x, y, z0), (0.02, 0.022, z1 - z0), chrome, racine, collection, biseau=0.0)
    boite(f"Barre_{ident}", (gauche + L / 2, y, z1 - 0.02), (L, 0.022, 0.02), chrome, racine, collection, biseau=0.0)
    boite(f"PoigneeParoi_{ident}", (gauche + L * 0.8, y - 0.03, z0 + 0.85), (0.018, 0.018, 0.4), chrome, racine, collection, biseau=0.0)


def douche(m, racine, collection):
    """Une douche : un receveur, une paroi de verre devant, une colonne de douche au mur."""
    L, P, H = m["dimensions"]
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, 0.05), _ceramique(), racine, collection, biseau=0.006)
    verre = bpy.data.materials.get("verre") or materiau("Verre_douche", (225, 235, 235), 0.02)
    boite(f"Paroi_{m['id']}", (0, -P / 2 + 0.01, 0.05), (L, 0.008, H - 0.05), verre, racine, collection, biseau=0.0)
    chrome = _chrome()
    _cadre_de_paroi(m["id"], L, -P / 2 + 0.01, 0.05, H, racine, collection)
    prisme(f"Colonne_{m['id']}", (L * 0.25, P / 2 - 0.04), (0.012, 0.012), (0.9, H - 0.05), chrome, racine, collection, cotes=12)
    prisme(f"Pomme_{m['id']}", (L * 0.25, P / 2 - 0.2), (0.11, 0.11), (H - 0.07, H - 0.055), chrome, racine, collection, cotes=20)
    boite(f"Bras_{m['id']}", (L * 0.25, P / 2 - 0.12, H - 0.06), (0.02, 0.18, 0.02), chrome, racine, collection, biseau=0.004)


def wc(m, racine, collection):
    """Un WC : la cuvette (ovale, resserrée vers le bas), l'abattant, le réservoir adossé au mur et son bouton."""
    L, P, H = m["dimensions"]
    blanc = _ceramique()
    assise = min(0.41, H * 0.52)
    reservoir_p = min(0.19, P * 0.3)
    cy = -reservoir_p / 2
    ry = (P - reservoir_p) / 2
    prisme("Bloc_" + m["id"], (0, cy), (L / 2, ry), (0.0, assise), blanc, racine, collection, pied=0.68)
    prisme(f"Abattant_{m['id']}", (0, cy), (L / 2 + 0.008, ry + 0.008), (assise, assise + 0.024), materiau("Abattant", (248, 248, 246), 0.2), racine,
           collection)
    boite(f"Reservoir_{m['id']}", (0, P / 2 - reservoir_p / 2, assise - 0.03), (L - 0.02, reservoir_p, H - assise + 0.03), blanc, racine,
          collection, biseau=0.012)
    prisme(f"Bouton_{m['id']}", (0, P / 2 - reservoir_p / 2), (0.03, 0.03), (H, H + 0.006), _chrome(), racine, collection, cotes=16)


def table(m, racine, collection):
    """UNE TABLE DESSINÉE PAR ATELYA (1/12/2026) : un plateau à la taille et à la couleur vues sur les photos, sur quatre pieds
    (ou un pied central si elle est ronde : `description` contient « rond »). Sert quand le catalogue n'a aucun modèle de la
    bonne couleur (la table blanche du logement A recevait une table de bois brut), et à la place du bloc gris quand le
    fichier d'un modèle manque. Vaut pour une table, un bureau, une table basse, une table d'appoint : seule la taille change."""
    L, P, H = m["dimensions"]
    plateau = materiau("Plateau_" + m["id"], _teinte(m, (236, 234, 228)), 0.35)
    pieds = materiau("Pieds_" + m["id"], _teinte(m, (236, 234, 228)), 0.45)
    if "verre" in str(m.get("description") or "").lower():
        # (2/12/2026) un PLATEAU DE VERRE dit par la lecture (table de la cuisine d'app-006 : elle sortait en plateau blanc) ;
        # sa couleur mesurée est celle de ce qu'on voit à travers : les pieds prennent un métal clair
        plateau = bpy.data.materials.get("verre") or materiau("Verre_table", (225, 235, 235), 0.02)
        pieds = materiau("Pieds_metal_" + m["id"], (190, 190, 192), 0.3)
    ep = min(0.04, H * 0.12)
    if any(f in str(m.get("description") or "").lower() for f in ("rond", "ovale")):  # (2/12 : « ovale » aussi)
        prisme("Bloc_" + m["id"], (0, 0), (L / 2, P / 2), (H - ep, H), plateau, racine, collection, cotes=40)
        prisme(f"Pied_{m['id']}", (0, 0), (0.05, 0.05), (0.02, H - ep), pieds, racine, collection, cotes=16)
        prisme(f"Socle_{m['id']}", (0, 0), (min(L, P) * 0.28, min(L, P) * 0.28), (0, 0.025), pieds, racine, collection, cotes=32)
        return
    boite("Bloc_" + m["id"], (0, 0, H - ep), (L, P, ep), plateau, racine, collection, biseau=0.004)
    cote = min(0.05, L * 0.08, P * 0.12)
    retrait = cote / 2 + 0.03
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), start=1):
        boite(f"Pied_{m['id']}_{k}", (sx * (L / 2 - retrait), sy * (P / 2 - retrait), 0), (cote, cote, H - ep), pieds, racine, collection, biseau=0.003)
    if H > 0.6:  # une ceinture sous le plateau (les quatre traverses d'une table ou d'un bureau)
        boite(f"Ceinture_{m['id']}_av", (0, -(P / 2 - retrait), H - ep - 0.07), (L - 2 * retrait, 0.02, 0.07), pieds, racine, collection, biseau=0.0)
        boite(f"Ceinture_{m['id']}_ar", (0, P / 2 - retrait, H - ep - 0.07), (L - 2 * retrait, 0.02, 0.07), pieds, racine, collection, biseau=0.0)


def ovale_de_face(nom, centre, rayons, y, mat, racine, collection, cotes=40, galet=0.0):
    """Une plaque ovale debout, tournée vers l'avant (centre x, z ; rayons le long de x et de z ; de y[0] à y[1] dans la
    profondeur). `galet` > 0 : le bord ondule doucement (un miroir « forme galet »)."""
    (cx, cz), (rx, rz), (y0, y1) = centre, rayons, y
    sommets = []
    for yy in (y0, y1):
        for k in range(cotes):
            a = 2 * math.pi * k / cotes
            f = 1.0 + galet * math.sin(2 * a + 0.7) + 0.5 * galet * math.sin(3 * a)
            sommets.append((cx + rx * f * math.cos(a), yy, cz + rz * f * math.sin(a)))
    faces = [tuple(range(cotes)), tuple(reversed(range(cotes, 2 * cotes)))]
    faces += [(k, cotes + k, cotes + (k + 1) % cotes, (k + 1) % cotes) for k in range(cotes)]
    me = bpy.data.meshes.new(nom)
    me.from_pydata(sommets, [], faces)
    me.update()
    me.materials.append(mat)
    o = bpy.data.objects.new(nom, me)
    o.parent = racine
    collection.objects.link(o)
    return o


COULEURS_DE_CADRE = (("noir", (24, 24, 24)), ("blanc", (240, 239, 235)), ("bois", (150, 104, 64)), ("doré", (196, 158, 74)),
                     ("laiton", (190, 150, 80)), ("or ", (196, 158, 74)), ("gris", (120, 120, 122)))


def miroir(m, racine, collection):
    """UN MIROIR DESSINÉ D'APRÈS LA LECTURE (2/12/2026) : avant, un miroir du catalogue choisi sur sa seule taille (le miroir
    « forme galet » de la salle de bains d'app-001 sortait rectangulaire et gris). La forme (rond, ovale, galet, octogonal,
    sinon rectangulaire), le cadre (noir, blanc, bois, doré, chromé ; « mouluré », « trumeau » : large ; « sans cadre »), une
    VERRIÈRE (petits bois noirs), une ARMOIRE DE TOILETTE (caisson et trois portes-miroirs) ; à la taille posée."""
    L, P, H = m["dimensions"]
    dit = str(m.get("description") or "").lower()
    glace = materiau("Miroir", (235, 235, 235), 0.02, 1.0)
    cadre_rgb = next((c for mot, c in COULEURS_DE_CADRE if mot in dit), None)
    cadre = _chrome() if "chrom" in dit else materiau("Cadre_miroir_" + m["id"], cadre_rgb or (200, 200, 202), 0.4)
    large = 0.0 if "sans cadre" in dit else (0.065 if any(w in dit for w in ("moulur", "trumeau")) else 0.025)
    avant = -P / 2
    if "armoire de toilette" in dit or "armoire à pharmacie" in dit:
        prof = max(P, 0.13)
        boite("Bloc_" + m["id"], (0, prof / 2 - P / 2, 0), (L, prof, H), materiau("Caisson_" + m["id"], cadre_rgb or (240, 239, 235), 0.4),
              racine, collection, biseau=0.003)
        n = 3 if L > 0.75 else 2
        for k in range(n):
            cx = -L / 2 + (k + 0.5) * L / n
            boite(f"Porte_miroir_{m['id']}_{k + 1}", (cx, avant - 0.006, 0.005), (L / n - 0.006, 0.012, H - 0.01), glace, racine, collection,
                  biseau=0.0)
        return
    if any(w in dit for w in ("rond", "ovale", "galet", "octogon")):
        cotes = 8 if "octogon" in dit else 48
        rx, rz = (min(L, H) / 2,) * 2 if "rond" in dit and "ovale" not in dit else (L / 2, H / 2)
        ondule = 0.05 if "galet" in dit else 0.0
        ovale_de_face("Bloc_" + m["id"], (0, H / 2), (rx, rz), (avant + 0.012, P / 2), cadre if large else glace, racine, collection,
                      cotes=cotes, galet=ondule)
        if large:
            ovale_de_face(f"Glace_{m['id']}", (0, H / 2), (rx - large, rz - large), (avant, avant + 0.012), glace, racine, collection,
                          cotes=cotes, galet=ondule)
        return
    boite("Bloc_" + m["id"], (0, 0, 0), (L, P, H), cadre if large else glace, racine, collection, biseau=0.004 if large else 0.0)
    if large:
        boite(f"Glace_{m['id']}", (0, avant - 0.002, large), (L - 2 * large, 0.004, H - 2 * large), glace, racine, collection, biseau=0.0)
    if "verrière" in dit or "verriere" in dit:  # des petits bois noirs, un tous les ~30 cm
        noir = materiau("Verriere_" + m["id"], (24, 24, 24), 0.4)
        nx, nz = max(1, round(L / 0.3)), max(1, round(H / 0.4))
        for k in range(1, nx):
            boite(f"Montant_{m['id']}_{k}", (-L / 2 + k * L / nx, avant - 0.006, large), (0.018, 0.008, H - 2 * large), noir, racine, collection,
                  biseau=0.0)
        for k in range(1, nz):
            boite(f"Traverse_{m['id']}_{k}", (0, avant - 0.006, k * H / nz - 0.009), (L - 2 * large, 0.008, 0.018), noir, racine, collection,
                  biseau=0.0)


def meuble_bas(m, racine, collection):
    """UN MEUBLE BAS DESSINÉ PAR ATELYA (2/12/2026) : commode, buffet, meuble télé, à la taille et à la couleur vues sur les
    photos, quand le catalogue n'a aucun modèle de cette couleur (la commode rouge laquée d'app-006 sortait en bloc brun). Un
    corps, des façades séparées par des joints (tiroirs pour une commode, portes sinon), une poignée par façade, un socle en
    retrait ; « laqué » dans la description : façades brillantes."""
    L, P, H = m["dimensions"]
    rgb = _teinte(m, (226, 220, 208))
    dit = str(m.get("description") or "").lower()
    # (2/12) laqué = satiné 0,3 : à 0,12 la façade renvoyait le ciel des baies et la commode rouge d'app-006 sortait rose orangé
    brillant = 0.3 if "laqu" in dit else 0.45
    corps_ = materiau("Corps_" + m["id"], tuple(int(v * 0.92) for v in rgb), 0.5)
    facade = materiau("Facade_" + m["id"], rgb, brillant)
    socle = min(0.08, H * 0.12)
    boite("Bloc_" + m["id"], (0, 0, socle), (L, P, H - socle), corps_, racine, collection, biseau=0.003)
    boite(f"Socle_{m['id']}", (0, 0.02, 0), (L - 0.04, P - 0.06, socle), materiau("Socle_meuble", (50, 48, 46), 0.6), racine, collection,
          biseau=0.0)
    poignee = materiau("Poignee_meuble", (60, 58, 56), 0.3)
    y = -(P / 2 + 0.009)
    joint = 0.004
    if m["categorie"] == "commode":  # des tiroirs sur toute la largeur, un tous les ~20 cm
        n = max(2, round((H - socle) / 0.2))
        pas = (H - socle) / n
        for k in range(n):
            z0 = socle + k * pas
            boite(f"Tiroir_{m['id']}_{k + 1}", (0, y, z0 + joint / 2), (L - 0.01, 0.018, pas - joint), facade, racine, collection)
            boite(f"Poignee_{m['id']}_{k + 1}", (0, y - 0.016, z0 + pas * 0.55), (min(0.16, L * 0.3), 0.015, 0.015), poignee,
                  racine, collection, biseau=0.0)
        return
    n = max(1, round(L / 0.5))  # des portes de ~50 cm
    pas = L / n
    for k in range(n):
        cx = -L / 2 + (k + 0.5) * pas
        boite(f"Porte_{m['id']}_{k + 1}", (cx, y, socle + joint / 2), (pas - joint, 0.018, H - socle - joint), facade, racine, collection)
        bord = cx + (pas / 2 - 0.04) * (1 if k % 2 == 0 else -1)
        boite(f"Poignee_{m['id']}_{k + 1}", (bord, y - 0.016, socle + (H - socle) * 0.6), (0.015, 0.015, min(0.12, H * 0.25)), poignee,
              racine, collection, biseau=0.0)


def banc(m, racine, collection):
    """UN BANC DESSINÉ PAR ATELYA (3/12/2026) : à la taille et à la couleur vues sur les photos, quand le catalogue n'a pas ce
    que la lecture en dit (le banc « bois, à lattes » de la salle d'eau d'app-002 recevait un banc rembourré bleu : le catalogue
    n'a aucun banc à lattes). Une assise (des lattes dans le sens de la longueur si la lecture dit « lattes », sinon une
    planche), quatre pieds et deux traverses basses ; « métal » dans la description : pieds et traverses en métal sombre."""
    L, P, H = m["dimensions"]
    dit = str(m.get("description") or "").lower()
    bois = materiau("Assise_" + m["id"], _teinte(m, (170, 130, 90)), 0.5)
    pieds = materiau("Pieds_metal_" + m["id"], (45, 45, 47), 0.35) if any(w in dit for w in ("métal", "metal", "fer")) else bois
    ep = min(0.035, H * 0.1)
    if "latte" in dit:
        n = max(2, round(P / 0.08))  # des lattes d'environ 7 cm, séparées de ~1 cm
        jour = 0.01
        large = (P - (n - 1) * jour) / n
        for k in range(n):
            cy = -P / 2 + large / 2 + k * (large + jour)
            boite("Bloc_" + m["id"] if k == 0 else f"Latte_{m['id']}_{k + 1}", (0, cy, H - ep), (L, large, ep), bois, racine, collection,
                  biseau=0.003)
        sous = H - ep - 0.05  # deux tasseaux sous les lattes, qui les portent
        for k, sx in enumerate((-1, 1), start=1):
            boite(f"Tasseau_{m['id']}_{k}", (sx * (L / 2 - 0.08), 0, sous), (0.04, P - 0.02, 0.05), pieds, racine, collection, biseau=0.002)
    else:
        boite("Bloc_" + m["id"], (0, 0, H - ep), (L, P, ep), bois, racine, collection, biseau=0.004)
    cote = min(0.045, P * 0.15)
    retrait = cote / 2 + 0.04
    bas = H - ep - (0.05 if "latte" in dit else 0.0)
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1)), start=1):
        boite(f"Pied_{m['id']}_{k}", (sx * (L / 2 - retrait), sy * (P / 2 - retrait), 0), (cote, cote, bas), pieds, racine, collection, biseau=0.002)
    for k, sy in enumerate((-1, 1), start=1):
        boite(f"Traverse_{m['id']}_{k}", (0, sy * (P / 2 - retrait), 0.08), (L - 2 * retrait, 0.02, 0.035), pieds, racine, collection, biseau=0.0)


DESSINS = {"table": table, "bureau": table, "table_basse": table, "table_d_appoint": table, "banc": banc,
           "commode": meuble_bas, "rangement": meuble_bas, "meuble_tv": meuble_bas, "miroir": miroir,
           "cheminee": cheminee, "radiateur": radiateur, "applique": applique, "plafonnier": plafonnier, "etagere_murale": etagere_murale, "rosace": rosace,
           "refrigerateur": refrigerateur, "four": four, "plaque": plaque, "hotte": hotte, "evier": evier, "electromenager": electromenager,
           "lavabo": lavabo, "baignoire": baignoire, "douche": douche, "wc": wc, "porte_de_placard": porte_de_placard}
