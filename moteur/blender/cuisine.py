"""Script lu par Blender (importé par sur_mesure.py) : LA GAMME D'ÉLÉMENTS DE CUISINE (3/12/2026, semaine en autonomie ; NT :
« les cuisines, je les trouve vraiment horribles […] pas bien faites du tout »).

Pourquoi : la cuisine d'avant (sur_mesure.cuisine_basse / cuisine_haute / colonnes) était faite de portes plates sans poignée,
d'un plan de travail mince et d'un socle : de loin une maquette. Une vraie cuisine se reconnaît à ses façades (à cadre ou
lisses), à ses poignées (boutons, barres, profil), à ses tiroirs, à un plan de travail épais qui déborde, à une plinthe en
retrait et à des jours réguliers entre les portes. On ne pose pas une cuisine toute faite (elle n'aurait jamais les mesures des
murs du client) : Atelya assemble, aux mesures de chaque rangée, des éléments dessinés comme ceux d'un cuisiniste.

Le STYLE vient de la lecture des photos (champ `cuisine` du meuble : façade, poignées, plan de travail, couleurs) ; sans lecture,
un style courant : façades lisses à barres inox, plan de travail clair. Les couleurs des façades restent celle vue sur la photo
(`couleur` du meuble) ; la photo recollée (recoller.py) peut ensuite poser la vraie image sur les façades.

Repère local (celui de sur_mesure) : largeur le long de x (centrée), avant vers -y, hauteur le long de z (0 = sol). Le corps
« Bloc_<id> » garde les dimensions exactes du meuble (mesures et tests s'y fient).
"""
from niches import bandes
from sur_mesure import boite as _boite, materiau


def boite(*args, **kwargs):
    """La boîte de sur_mesure, avec sa carte UV « une image par face » (matière prélevée sur la photo)."""
    return _avec_uv(_boite(*args, **kwargs))

JOUR = 0.003  # m entre deux façades
EP_FACADE = 0.019
CADRE = 0.065  # largeur des montants d'une façade à cadre
RETRAIT_PANNEAU = 0.006  # le panneau d'une façade à cadre est en retrait
PLINTHE, RETRAIT_PLINTHE = 0.12, 0.06
EP_PLAN, DEBORD_PLAN = 0.038, 0.02
MODULE = 0.6
NICHE_P = 0.045  # profondeur de la niche d'un four encastré, derrière la face du caisson
TEINTES_PLAN = {"blanc cassé": (236, 232, 222), "blanc": (238, 237, 233), "noir": (34, 34, 36), "gris clair": (200, 199, 195),
                "gris anthracite": (70, 72, 76), "gris": (145, 145, 143), "beige": (214, 200, 175), "crème": (235, 226, 205),
                "bois clair": (205, 170, 125), "bois foncé": (95, 65, 45), "bois": (176, 128, 82), "marbre": (232, 230, 226),
                "inox": (188, 190, 193)}
STYLE_COURANT = {"facade": "lisse", "poignees": "barres", "plan": "blanc"}


def style(m) -> dict:
    s = dict(STYLE_COURANT)
    s.update({k: v for k, v in (m.get("cuisine") or {}).items() if v})
    return s


def materiau_facade(m, rgb, rugosite):
    """La matière des façades : le carré prélevé sur la photo (`matiere_photo`, moteur/matiere_photo.py) répété à sa taille
    réelle sur toutes les faces (coordonnées de l'objet → rotation → échelle → image en projection boîte : la chaîne que
    l'export vers Unreal sait reproduire, exporter_gltf.placage_photo) ; sans prélèvement, la couleur vue."""
    mp = m.get("matiere_photo")
    if not mp:
        return materiau(f"Facade_{m['id']}", rgb, rugosite)
    import base64
    import tempfile
    from pathlib import Path

    import bpy

    nom = f"Facade_photo_{m['id']}"
    if bpy.data.materials.get(nom):
        return bpy.data.materials[nom]
    fichier = Path(tempfile.gettempdir()) / f"atelya-facade-{m['id']}.jpg"
    fichier.write_bytes(base64.b64decode(mp["image"].split("base64,", 1)[-1]))
    image = bpy.data.images.load(str(fichier), check_existing=False)
    image.name = nom
    image.pack()
    mat = bpy.data.materials.new(nom)
    mat.use_nodes = True
    noeuds, liens = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next(n for n in noeuds if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rugosite
    # chaque face reçoit l'image une fois, étirée (UV posés par uv_par_face) : pas de répétition visible
    tex = noeuds.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "EXTEND"
    liens.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def uv_par_face(o):
    """Une carte UV où chaque face d'une boîte va de 0 à 1 (l'image posée une fois par face, droite : u vers la droite vue de
    face, v vers le haut). Sans effet visible pour une matière sans image."""
    me = o.data
    xs = [v.co for v in me.vertices]
    bas = [min(c[i] for c in xs) for i in range(3)]
    tailles = [max(max(c[i] for c in xs) - bas[i], 1e-6) for i in range(3)]
    uv = me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        n = f.normal
        axe = max(range(3), key=lambda i: abs(n[i]))
        a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[axe]
        for li in f.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            u, v = (c[a] - bas[a]) / tailles[a], (c[b] - bas[b]) / tailles[b]
            if (axe == 0 and n[0] < 0) or (axe == 1 and n[1] > 0):
                u = 1 - u  # vue de ce côté, la droite est dans l'autre sens
            uv.data[li].uv = (u, v)


def _avec_uv(objet):
    if objet is not None and getattr(objet, "type", None) == "MESH":
        uv_par_face(objet)
    return objet


def _corps(m, rgb):
    """Le caisson (vu aux bouts d'une rangée, dans les jours entre les portes) : la matière de la photo s'il y en a une."""
    if m.get("matiere_photo"):
        return materiau_facade(m, rgb, 0.4)
    return materiau(f"Corps_{m['id']}", _assombrir(rgb), 0.6)


def _assombrir(rgb, k=0.88):
    return tuple(int(v * k) for v in rgb)


def teinte_du_plan(mot) -> tuple:
    if isinstance(mot, (list, tuple)):
        return tuple(int(v) for v in mot)
    mot = (mot or "").lower()
    for cle in sorted(TEINTES_PLAN, key=len, reverse=True):  # « bois clair » avant « bois »
        if cle in mot:
            return TEINTES_PLAN[cle]
    return TEINTES_PLAN["gris clair"]


def caisson(m, racine, collection, mat, z0=0.0, z1=None):
    """Le caisson « Bloc_<id> » : toute la largeur et la profondeur, de z0 à z1 (sous le plan, au-dessus de la plinthe). Avec des
    NICHES (fours encastrés, niches.py) : le caisson est creusé de NICHE_P à leur place, le fond de la niche est sombre."""
    largeur, profondeur, hauteur = m["dimensions"]
    z1 = hauteur if z1 is None else z1
    niches = m.get("niches") or []
    if not niches:
        return boite("Bloc_" + m["id"], (0, 0, z0), (largeur, profondeur, z1 - z0), mat, racine, collection, biseau=0.0)
    xs = {-largeur / 2, largeur / 2}
    zs = {z0, z1}
    for n in niches:
        xs |= {min(max(n["x"] - n["l"] / 2, -largeur / 2), largeur / 2), min(max(n["x"] + n["l"] / 2, -largeur / 2), largeur / 2)}
        zs |= {min(max(n["z0"], z0), z1), min(max(n["z1"], z0), z1)}
    xs, zs = sorted(xs), sorted(zs)
    fond = materiau("Fond_niche", (38, 37, 36), 0.7)
    premier = True
    for xa, xb in zip(xs, xs[1:]):
        for za, zb in zip(zs, zs[1:]):
            if xb - xa < 1e-3 or zb - za < 1e-3:
                continue
            xm, zm = (xa + xb) / 2, (za + zb) / 2
            creuse = any(n["x"] - n["l"] / 2 <= xm <= n["x"] + n["l"] / 2 and n["z0"] <= zm <= n["z1"] for n in niches)
            if creuse:
                boite(f"Niche_{m['id']}_{xa:.2f}_{za:.2f}", ((xa + xb) / 2, NICHE_P / 2, za), (xb - xa, profondeur - NICHE_P, zb - za), fond,
                      racine, collection, biseau=0.0)
            else:
                boite(("Bloc_" + m["id"]) if premier else f"Caisson_{m['id']}_{xa:.2f}_{za:.2f}", ((xa + xb) / 2, 0, za),
                      (xb - xa, profondeur, zb - za), mat, racine, collection, biseau=0.0)
                premier = False


def _trous(m, cx, l):
    """Les niches (bas, haut) qui tombent dans l'élément centré en cx, de largeur l."""
    return [(n["z0"], n["z1"]) for n in m.get("niches") or [] if abs(n["x"] - cx) < l / 2]


def _facades_autour(m, cx, l, bas, haut, trous, y0, s, mat, metal, racine, collection, prefixe):
    """Les portes d'un élément autour de ses niches : une porte par morceau restant."""
    for k, (a, b) in enumerate(bandes(bas, haut, trous)):
        facade(f"{prefixe}_{m['id']}_{k}", cx, a + JOUR / 2, l - JOUR, b - a - JOUR, y0, s, mat, metal, racine, collection,
               poignee_en="bas" if a > 1.4 else "haut", sens="vertical" if b - a > 1.0 else "horizontal")


def plinthe(m, racine, collection, rgb):
    """La plinthe EN RETRAIT sous les portes (l'ombre qu'elle fait sous les façades : c'est elle qui « pose » la cuisine au sol)."""
    largeur, profondeur, _ = m["dimensions"]
    boite(f"Socle_{m['id']}", (0, RETRAIT_PLINTHE / 2, 0), (largeur - 0.004, profondeur - RETRAIT_PLINTHE, PLINTHE),
          materiau(f"Plinthe_{m['id']}", _assombrir(rgb, 0.55), 0.5), racine, collection, biseau=0.0)


def facade(nom, cx, z0, l, h, y_avant, s, mat, mat_poignee, racine, collection, poignee_en="haut", sens="horizontal"):
    """Une façade (porte ou tiroir) de largeur l, hauteur h, bas à z0, centrée en cx ; sa face avant à y_avant."""
    y = y_avant + EP_FACADE / 2
    if s["facade"] in ("cadre", "vitree") and min(l, h) > 3 * CADRE:
        panneau = mat if s["facade"] == "cadre" else materiau("Vitre_cuisine", (70, 76, 80), 0.05)
        # le cadre (4 montants) et le panneau en retrait : les ombres du retrait font la façade « à l'ancienne »
        boite(f"{nom}_panneau", (cx, y + RETRAIT_PANNEAU, z0 + CADRE), (l - 2 * CADRE + 0.004, EP_FACADE - RETRAIT_PANNEAU, h - 2 * CADRE),
              panneau, racine, collection, biseau=0.0015)
        for k, (ccx, cz, ll, hh) in enumerate(((cx - l / 2 + CADRE / 2, z0, CADRE, h), (cx + l / 2 - CADRE / 2, z0, CADRE, h),
                                                (cx, z0, l - 2 * CADRE, CADRE), (cx, z0 + h - CADRE, l - 2 * CADRE, CADRE))):
            boite(f"{nom}_cadre{k}", (ccx, y, cz), (ll, EP_FACADE, hh), mat, racine, collection, biseau=0.002)
    else:
        boite(nom, (cx, y, z0), (l, EP_FACADE, h), mat, racine, collection, biseau=0.0015)
    p = s["poignees"]
    devant = y_avant - 0.008  # la poignée (16 mm d'épaisseur) touche la porte
    if p == "profil":  # une prise en aluminium le long du bord de la porte
        zp = z0 + h - 0.018 if poignee_en == "haut" else z0
        boite(f"{nom}_profil", (cx, y_avant - 0.003, zp), (l - 0.004, 0.006, 0.018), mat_poignee, racine, collection, biseau=0.0)
    elif p == "barres":
        if sens == "horizontal":
            zp = z0 + h - 0.06 if poignee_en == "haut" else z0 + 0.04
            boite(f"{nom}_poignee", (cx, devant, zp), (min(0.16, l * 0.5), 0.016, 0.012), mat_poignee, racine, collection, biseau=0.0)
        else:
            xp = cx + l / 2 - 0.05
            boite(f"{nom}_poignee", (xp, devant, z0 + h * 0.4), (0.012, 0.016, min(0.2, h * 0.4)), mat_poignee, racine, collection,
                  biseau=0.0)
    elif p == "boutons":
        zp = z0 + h - 0.07 if poignee_en == "haut" else z0 + 0.06
        xp = cx if sens == "horizontal" else cx + l / 2 - 0.05
        boite(f"{nom}_bouton", (xp, devant + 0.002, zp - 0.012), (0.024, 0.016, 0.024), mat_poignee, racine, collection, biseau=0.006)


def _decoupe(largeur: float) -> list[float]:
    """Largeurs des éléments d'une rangée : des modules de 60 cm, le reste réparti (comme un cuisiniste : 40, 45, 50, 80…)."""
    n = max(1, round(largeur / MODULE))
    return [largeur / n] * n


def _sans_vitre(s):
    return {**s, "facade": "lisse"} if s["facade"] == "vitree" else s


def cuisine_basse(m, racine, collection):
    largeur, profondeur, hauteur = m["dimensions"]
    s = _sans_vitre(style(m))
    rgb = tuple(m.get("couleur") or (225, 222, 215))
    caisson(m, racine, collection, _corps(m, rgb), PLINTHE, hauteur - EP_PLAN)
    plinthe(m, racine, collection, rgb)
    mat = materiau_facade(m, rgb, 0.15 if s["facade"] == "laquee" else 0.4)
    metal = materiau("Poignee_inox", (190, 190, 192), 0.25, 1.0)
    y0 = -profondeur / 2 - 0.001 - EP_FACADE  # avant des façades (1 mm devant le caisson)
    haut_facades = hauteur - EP_PLAN
    note = (m.get("description") or "").lower()
    x = -largeur / 2
    for i, l in enumerate(_decoupe(largeur)):
        cx = x + l / 2
        # un élément sur deux à tiroirs quand la lecture dit « tiroirs » ; sinon une porte (deux au-delà de 70 cm)
        tiroirs = "tiroir" in note and (i % 2 == 1 or len(_decoupe(largeur)) == 1)
        trous = _trous(m, cx, l)
        if trous:  # un four encastré sous le plan : sa niche, et une façade sous lui s'il reste de la place
            _facades_autour(m, cx, l, PLINTHE, haut_facades, trous, y0, s, mat, metal, racine, collection, f"Porte_{i}")
        elif tiroirs:
            hauts = [0.5, 0.25, 0.25]  # du bas vers le haut : grand tiroir, deux petits
            z = PLINTHE
            for k, part in enumerate(hauts):
                hh = (haut_facades - PLINTHE) * part
                facade(f"Tiroir_{m['id']}_{i}_{k}", cx, z + JOUR / 2, l - JOUR, hh - JOUR, y0, s, mat, metal, racine, collection)
                z += hh
        else:
            n = 2 if l > 0.7 else 1
            for k in range(n):
                ccx = cx - l / 2 + (k + 0.5) * l / n
                facade(f"Porte_{m['id']}_{i}_{k}", ccx, PLINTHE + JOUR / 2, l / n - JOUR, haut_facades - PLINTHE - JOUR, y0, s,
                       mat, metal, racine, collection)
        x += l
    teinte = teinte_du_plan(s["plan"])
    boite(f"Plan_{m['id']}", (0, -(EP_FACADE + DEBORD_PLAN) / 2, hauteur - EP_PLAN),
          (largeur + 0.004, profondeur + EP_FACADE + DEBORD_PLAN, EP_PLAN + 0.001),
          materiau(f"Plan_{'_'.join(str(v) for v in teinte)}", teinte, 0.3), racine, collection, biseau=0.003)


def cuisine_haute(m, racine, collection):
    largeur, profondeur, hauteur = m["dimensions"]
    s = style(m)
    rgb = tuple(m.get("couleur") or (225, 222, 215))
    caisson(m, racine, collection, _corps(m, rgb))
    mat = materiau_facade(m, rgb, 0.15 if s["facade"] == "laquee" else 0.4)
    metal = materiau("Poignee_inox", (190, 190, 192), 0.25, 1.0)
    y0 = -profondeur / 2 - 0.001 - EP_FACADE
    x = -largeur / 2
    for i, l in enumerate(_decoupe(largeur)):
        facade(f"Porte_{m['id']}_{i}", x + l / 2, JOUR / 2, l - JOUR, hauteur - JOUR, y0, s, mat, metal, racine, collection,
               poignee_en="bas")
        x += l


def colonnes(m, racine, collection):
    largeur, profondeur, hauteur = m["dimensions"]
    s = _sans_vitre(style(m))
    rgb = tuple(m.get("couleur") or (225, 222, 215))
    caisson(m, racine, collection, _corps(m, rgb), PLINTHE)
    plinthe(m, racine, collection, rgb)
    mat = materiau_facade(m, rgb, 0.15 if s["facade"] == "laquee" else 0.4)
    metal = materiau("Poignee_inox", (190, 190, 192), 0.25, 1.0)
    noir = materiau("Four_verre", (22, 22, 24), 0.06)
    inox = materiau("Four_inox", (175, 175, 178), 0.3, 1.0)
    y0 = -profondeur / 2 - 0.001 - EP_FACADE
    avec_four = "sans four" not in (m.get("description") or "").lower()
    x = -largeur / 2
    for i, l in enumerate(_decoupe(largeur)):
        cx = x + l / 2
        trous = _trous(m, cx, l)
        if trous:  # four et micro-ondes lus sur les photos : leurs niches, des portes autour
            _facades_autour(m, cx, l, PLINTHE, hauteur, trous, y0, s, mat, metal, racine, collection, f"Porte_c{i}")
        elif i == 0 and hauteur > 1.8 and avec_four and not m.get("niches"):
            four_bas, four_haut = 0.85, 1.45
            facade(f"Porte_{m['id']}_c{i}_b", cx, PLINTHE + JOUR / 2, l - JOUR, four_bas - PLINTHE - JOUR, y0, s, mat, metal, racine,
                   collection)
            # le four : bandeau inox en haut, porte en verre noir, poignée
            boite(f"Four_{m['id']}", (cx, y0 + EP_FACADE / 2, four_bas + 0.01), (l - 0.02, EP_FACADE, four_haut - four_bas - 0.09),
                  noir, racine, collection, biseau=0.002)
            boite(f"Bandeau_{m['id']}", (cx, y0 + EP_FACADE / 2, four_haut - 0.075), (l - 0.02, EP_FACADE, 0.07), inox, racine,
                  collection, biseau=0.002)
            boite(f"Four_poignee_{m['id']}", (cx, y0 - 0.02, four_haut - 0.11), (l * 0.8, 0.02, 0.015), inox, racine, collection,
                  biseau=0.0)
            facade(f"Porte_{m['id']}_c{i}_h", cx, four_haut + JOUR / 2, l - JOUR, hauteur - four_haut - JOUR, y0, s, mat, metal, racine,
                   collection, poignee_en="bas")
        else:
            coupe = min(hauteur - 0.4, 1.8)
            facade(f"Porte_{m['id']}_c{i}_b", cx, PLINTHE + JOUR / 2, l - JOUR, coupe - PLINTHE - JOUR, y0, s, mat, metal, racine,
                   collection, sens="vertical")
            facade(f"Porte_{m['id']}_c{i}_h", cx, coupe + JOUR / 2, l - JOUR, hauteur - coupe - JOUR, y0, s, mat, metal, racine,
                   collection, poignee_en="bas")
        x += l
