"""LE SENS DES PORTES D'APRÈS LES PHOTOS (7/12/2026).

(Depuis le 26/12/2026, c'est le PLAN qui le dit d'abord, son dessin : moteur/arcs_du_plan.py. Ici, ce qui reste : les portes qu'il ne
dessine pas ouvertes, et les logements lus avant. Un sens déjà dit n'est pas touché.)

Pourquoi : le plan lu ne disait pas de quel côté s'ouvre chaque porte. La maquette l'ouvrait donc « vers la plus petite pièce,
gonds au début du mur » (moteur/cinema/navigation.py), ou dans le dos de l'appareil quand la photo est prise sur le seuil. Or
les photos montrent souvent le battant ouvert (salle d'eau et cuisine d'app-002 : il occupe tout un bord de l'image) : la
lecture des photos le donne comme « porte », avec son rectangle, et la maquette ne l'avait pas (note d'ensemble : « absent »,
7 portes sur 23 lues le 7/12).

Comment : pour chaque « porte » lue sur une photo, on essaie les portes du logement que l'appareil peut voir et, pour
chacune, la porte FERMÉE et ses QUATRE battants possibles (gonds au début ou à la fin, ouvert à angle droit d'un côté ou de
l'autre du mur). Chaque cas est projeté dans la photo par l'appareil placé, comme le fait le juge. Le cas dont le rectangle
recouvre le mieux celui de la lecture l'emporte ; si c'est un battant ouvert, assez recouvrant et nettement meilleur que
toute porte fermée, c'est une voix pour ce sens. Les voix de toutes les photos s'additionnent ; le sens gagnant est écrit
sur la porte (`sens` : charniere, ouvre_vers), que suivent la maquette (portes ouvertes de chaque vue), le juge et le film.
Une porte dont le sens est déjà dit (écran de vérification) n'est pas touchée.

CE QUE LES PHOTOS DISENT « CONTRE » (7/12/2026, au soir). Une porte qu'aucune photo ne montre ouverte gardait le sens par
défaut, même quand ce battant ouvert tombait EN PLEIN dans une photo qui n'en montre pas (séjour d'app-002 : un battant de
17 % de l'image là où la photo montre un mur nu ; cuisine : 35 %). Pour chaque façon d'ouvrir, `contre` additionne la part
d'image que le battant ouvert tiendrait dans les photos où aucune « porte » lue ne le recouvre. Une porte sans voix dont le
sens par défaut est ainsi contredit prend une autre façon de s'ouvrir que les photos ne contredisent pas (et qui ne barre pas
un passage). Si les quatre façons sont contredites, rien n'est changé : c'est un doute (porte sans battant ?).

UN SENS VU SUR UNE PHOTO NE BARRE PAS NON PLUS UN PASSAGE (9/12/2026). App-002 refait avec le plan et les appareils de NT :
la porte du séjour, « vue ouverte » sur la photo 07, a pris des gonds au bout du mur et son battant ouvert s'est posé contre
le mur du fond de l'entrée, en plein devant la seule porte de la cuisine (photo 02 : une porte fermée au bout du couloir là
où la photo montre le passage ouvert). Une voix dont le battant ferait perdre plus de PASSAGE_M2 de sol atteignable (par
rapport à la façon habituelle d'ouvrir cette porte) est écartée : on prend la voix suivante, sinon la porte reste sans sens.
"""
from __future__ import annotations

import copy

import numpy as np

from moteur import fidelite_photos as fp
from moteur.camera_photo import camera_depuis_dict
from moteur.cinema import navigation

RECOUVREMENT_MIN = 0.30  # part commune (sur la réunion) du rectangle lu et du battant projeté, pour compter comme une voix
AVANCE = 0.10  # … et le battant ouvert recouvre mieux que la meilleure porte FERMÉE, d'au moins cela
HAUTEUR_PORTE = 2.04
CONTRE_PART = 0.03  # un battant ouvert qui tiendrait au moins cette part de l'image d'une photo…
CONTRE_SANS_PORTE = 0.10  # … sans qu'une « porte » lue sur cette photo le recouvre d'au moins cela : la photo dit qu'il n'est pas là
CONTRE_MAX = 0.05  # somme de ces parts à partir de laquelle une façon d'ouvrir est contredite par les photos
PASSAGE_M2 = 0.5  # une façon d'ouvrir choisie ainsi ne retire pas plus que cela au sol atteignable (elle ne barre pas un passage)


def _points(depart, bout, haut: float) -> np.ndarray:
    """Les points d'un rectangle debout, du point `depart` au point `bout` (vus de dessus), du sol à `haut`."""
    depart, bout = np.asarray(depart, float), np.asarray(bout, float)
    return np.array([(*(depart + (bout - depart) * s), z) for s in np.linspace(0.0, 1.0, 7) for z in np.linspace(0.0, haut, 7)])


def cas_d_une_porte(logement: dict, o: dict) -> list[dict]:
    """La porte fermée et ses quatre battants ouverts : {gauche, au_debut (None, None = fermée), points, centre}. Une porte à deux
    battants (moteur/dessin_portes.py) : chacun fait la moitié de l'ouverture, « au_debut » dit lequel."""
    (gauche_p, droite_p), a, d, n_gauche, _ = navigation._cotes(logement, o)
    haut = float(o.get("hauteur") or HAUTEUR_PORTE)
    p0, p1 = a + d * float(o["position"]), a + d * (float(o["position"]) + float(o["largeur"]))
    long = float(o["largeur"]) / (2 if navigation._nombre_de_battants(o) == 2 else 1)
    sortie = [{"gauche": None, "au_debut": None, "points": _points(p0, p1, haut), "centre": (p0 + p1) / 2}]
    for gauche in (True, False):
        for au_debut in (True, False):
            b = navigation._battant(o, a, d, n_gauche, gauche, au_debut, "")
            gond = np.asarray(b["gond"], float)
            bout = gond + (n_gauche if gauche else -n_gauche) * long
            sortie.append({"gauche": gauche, "au_debut": au_debut, "points": _points(gond, bout, haut), "centre": (gond + bout) / 2})
    return sortie


def _avec_battant(logement: dict) -> list[dict]:
    """Les portes du logement, sans les passages où les photos ne montrent aucun battant (moteur/dessin_portes.py, 26/12/2026)."""
    return [o for o in logement.get("ouvertures", []) if o.get("type") == "porte" and navigation._nombre_de_battants(o)]


def lire(logement: dict, fiche: dict, objets: dict[str, list[dict]]) -> list[dict]:
    """Les voix : une par « porte » lue sur une photo et reconnue comme le battant OUVERT d'une porte du logement.
    {photo, numero, porte, gauche, au_debut, recouvrement, fermee (le meilleur recouvrement d'une porte fermée)}."""
    portes = _avec_battant(logement)
    murs = fp._murs_et_trous(logement)
    cas = {o["id"]: cas_d_une_porte(logement, o) for o in portes}
    voix = []
    for nom, liste in sorted(objets.items()):
        c = (fiche.get("cameras") or {}).get(nom)
        lues = [x for x in liste if x.get("sorte") == "porte" and x.get("boite")]
        if c is None or not lues:
            continue
        cam, largeur, hauteur = camera_depuis_dict(c["camera"]), int(c["largeur"]), int(c["hauteur"])
        vus = []  # (porte, cas, rectangle dans la photo) de tout ce que l'appareil peut voir
        for o in portes:
            for k in cas[o["id"]]:
                if fp.cache_par_un_mur(cam[:2], k["centre"], murs, sauf=o["mur"]):
                    continue
                boite = fp.rectangle_dans_la_photo(k["points"], cam, largeur, hauteur)
                if boite is not None:
                    vus.append((o, k, boite))
        for x in lues:
            notes = [(fp.recouvrement(x["boite"], boite), o, k) for o, k, boite in vus]
            fermee = max((r for r, _, k in notes if k["gauche"] is None), default=0.0)
            ouverts = [(r, o, k) for r, o, k in notes if k["gauche"] is not None]
            if not ouverts:
                continue
            r, o, k = max(ouverts, key=lambda t: t[0])
            if r >= RECOUVREMENT_MIN and r >= fermee + AVANCE:
                voix.append({"photo": nom, "numero": x.get("numero"), "porte": o["id"], "gauche": k["gauche"], "au_debut": k["au_debut"],
                             "recouvrement": round(r, 3), "fermee": round(fermee, 3)})
    return voix


def contre(logement: dict, fiche: dict, objets: dict[str, list[dict]]) -> list[dict]:
    """Ce que les photos disent CONTRE chaque façon d'ouvrir chaque porte : {porte, gauche, au_debut, part (somme des parts
    d'image que le battant ouvert tiendrait là où la photo n'en montre pas), photos}. Seules les photos LUES comptent ; un
    battant est « visible » si aucun mur plein ne passe entre l'appareil et lui (sa porte laisse voir à travers)."""
    murs = fp._murs_et_trous(logement)
    sortie = []
    for o in _avec_battant(logement):
        for k in cas_d_une_porte(logement, o)[1:]:
            part, photos = 0.0, []
            for nom, liste in sorted(objets.items()):
                c = (fiche.get("cameras") or {}).get(nom)
                if c is None:
                    continue
                cam, largeur, hauteur = camera_depuis_dict(c["camera"]), int(c["largeur"]), int(c["hauteur"])
                au_sol = k["points"][::7, :2]  # sept points le long du battant, du gond au bout
                if sum(not fp.cache_par_un_mur(cam[:2], q, murs) for q in au_sol[1:]) < 4:
                    continue
                boite = fp.rectangle_dans_la_photo(k["points"], cam, largeur, hauteur)
                if boite is None:
                    continue
                p = (boite[2] - boite[0]) * (boite[3] - boite[1]) / (largeur * hauteur)
                lues = [x["boite"] for x in liste if x.get("sorte") == "porte" and x.get("boite")]
                if p >= CONTRE_PART and all(fp.recouvrement(b, boite) < CONTRE_SANS_PORTE for b in lues):
                    part += p
                    photos.append(nom)
            sortie.append({"porte": o["id"], "gauche": k["gauche"], "au_debut": k["au_debut"], "part": round(part, 3), "photos": photos})
    return sortie


def _retourner(logement: dict, contres: list[dict], journal=None) -> list[dict]:
    """Les portes SANS sens dit dont le battant, ouvert comme d'habitude, est contredit par les photos : elles prennent la
    façon de s'ouvrir la moins contredite (sous CONTRE_MAX), en essayant d'abord le même côté avec les gonds à l'autre bout,
    et sans barrer un passage. Écrit `sens` sur ces portes (logement modifié sur place) ; rend les changements."""
    from moteur.cinema.reglages import VOL_HAUTEUR_M

    parts = {(c["porte"], c["gauche"], c["au_debut"]): c for c in contres}
    par_id = {o["id"]: o for o in logement.get("ouvertures", [])}
    changements = []
    toutes = navigation._portes(logement, None, navigation.sens_des_battants(logement, VOL_HAUTEUR_M))
    for i, porte in enumerate(toutes):
        o = par_id[porte["id"]]
        gauche, au_debut = porte["_sens"]
        actuel = parts.get((o["id"], gauche, au_debut))
        if o.get("sens") or actuel is None or actuel["part"] < CONTRE_MAX:
            continue
        (gauche_p, droite_p), a, d, n_gauche, _ = navigation._cotes(logement, o)
        base = navigation.sol_atteignable(logement, toutes, VOL_HAUTEUR_M)
        mieux = None
        for g, deb in ((gauche, not au_debut), (not gauche, au_debut), (not gauche, not au_debut)):
            c = parts.get((o["id"], g, deb))
            if c is None or c["part"] >= CONTRE_MAX or (mieux is not None and c["part"] >= mieux[0]["part"]):
                continue
            essai = {**navigation._battant(o, a, d, n_gauche, g, deb, (gauche_p if g else droite_p)["id"]), "_sens": (g, deb)}
            if navigation.sol_atteignable(logement, toutes[:i] + [essai] + toutes[i + 1:], VOL_HAUTEUR_M) >= base - PASSAGE_M2:
                mieux = (c, essai)
        if mieux is None:
            if journal:
                journal(f"{o['id']} : ouvert comme d'habitude, son battant tiendrait {100 * actuel['part']:.0f} % d'image sur "
                        f"{', '.join(actuel['photos'])} qui n'en montre(nt) pas, et aucune autre façon de l'ouvrir ne convient : rien changé")
            continue
        g, deb = mieux[1]["_sens"]
        toutes[i] = mieux[1]
        o["sens"] = {"charniere": "debut" if deb else "fin", "ouvre_vers": "gauche" if g else "droite"}
        changements.append({"porte": o["id"], "sens": o["sens"], "contre": actuel["photos"], "part": actuel["part"]})
        if journal:
            journal(f"{o['id']} : battant retourné (gonds au {'début' if deb else 'bout'} de la porte, ouvert vers la {o['sens']['ouvre_vers']} "
                    f"du mur) : ouvert comme d'habitude, il tiendrait {100 * actuel['part']:.0f} % d'image sur {', '.join(actuel['photos'])}, "
                    "qui n'en montre(nt) pas")
    return changements


def _barre_un_passage(logement: dict, o: dict, gauche: bool, au_debut: bool) -> bool:
    """Ouverte ainsi, la porte `o` ferait-elle perdre plus de PASSAGE_M2 de sol atteignable, par rapport à sa façon habituelle
    de s'ouvrir (les autres portes ouvertes comme dans la maquette) ?"""
    from moteur.cinema.reglages import VOL_HAUTEUR_M

    toutes = navigation._portes(logement, None, navigation.sens_des_battants(logement, VOL_HAUTEUR_M))
    i = next((k for k, p in enumerate(toutes) if p["id"] == o["id"]), None)
    if i is None:
        return False  # porte palière ou vers dehors : jamais ouverte dans la maquette
    if toutes[i]["_sens"] == (gauche, au_debut):
        return False
    (gauche_p, droite_p), a, d, n_gauche, _ = navigation._cotes(logement, o)
    essai = {**navigation._battant(o, a, d, n_gauche, gauche, au_debut, (gauche_p if gauche else droite_p)["id"]), "_sens": (gauche, au_debut)}
    base = navigation.sol_atteignable(logement, toutes, VOL_HAUTEUR_M)
    return navigation.sol_atteignable(logement, toutes[:i] + [essai] + toutes[i + 1:], VOL_HAUTEUR_M) < base - PASSAGE_M2


def appliquer(logement: dict, voix: list[dict], journal=None, contres: list[dict] | None = None) -> tuple[dict, list[dict]]:
    """Écrit sur chaque porte le sens qui a le plus de voix (somme des recouvrements), sauf s'il barre un passage (alors la
    voix suivante) ; puis, si `contres` est donné
    (voir `contre`), retourne les portes sans voix dont le battant ouvert est contredit par les photos.
    Rend (logement, changements)."""
    logement = copy.deepcopy(logement)
    changements = []
    for o in logement.get("ouvertures", []):
        siennes = [v for v in voix if v["porte"] == o["id"]]
        if not siennes or o.get("type") != "porte":
            continue
        poids: dict[tuple, float] = {}
        for v in siennes:
            poids[(v["gauche"], v["au_debut"])] = poids.get((v["gauche"], v["au_debut"]), 0.0) + v["recouvrement"]
        choix = None
        for (g, deb), _ in sorted(poids.items(), key=lambda t: -t[1]):
            if not _barre_un_passage(logement, o, g, deb):
                choix = (g, deb)
                break
            if journal:
                journal(f"{o['id']} : vu ouvert (gonds au {'début' if deb else 'bout'}, vers la {'gauche' if g else 'droite'}), mais ce "
                        "battant barrerait un passage : écarté")
        if choix is None:
            continue
        gauche, au_debut = choix
        sens = {"charniere": "debut" if au_debut else "fin", "ouvre_vers": "gauche" if gauche else "droite"}
        photos = sorted({v["photo"] for v in siennes if (v["gauche"], v["au_debut"]) == (gauche, au_debut)})
        if o.get("sens"):
            if journal and dict(o["sens"]) != sens:
                journal(f"{o['id']} : sens déjà dit ({o['sens']}), les photos ({', '.join(photos)}) diraient {sens} : rien changé")
            continue
        o["sens"] = sens
        changements.append({"porte": o["id"], "sens": sens, "photos": photos})
        if journal:
            journal(f"{o['id']} : gonds au {'début' if au_debut else 'bout'} de la porte, battant ouvert vers la {sens['ouvre_vers']} "
                    f"du mur (vu ouvert sur {', '.join(photos)})")
    if contres:
        changements += _retourner(logement, contres, journal)
    return logement, changements
