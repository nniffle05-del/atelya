"""Les photos du client à l'ÉCRAN DE VÉRIFICATION : « d'où est prise cette photo ? » (15/11/2026, décision NT « en deux temps »).

POURQUOI : le client nomme la pièce de chaque photo ; pour celles qu'Atelya ne sait pas ranger (deux chambres jumelles, une
photo qui ne colle pas à la pièce nommée), l'écran de vérification montre la photo et pose la question ; NT clique sur le plan
là où se tenait le photographe et tire vers ce qu'il regardait. Ce module fait les deux bouts côté Atelya :
  - `questions_pour_l_ecran` : la fiche du calage (moteur/caler_photos.py, outils/habillage/caler_photos_seul.py) → le bloc
    « photos » donné à l'écran (une question par photo à pointer, avec la photo réduite et la place qu'Atelya propose) ;
  - `ranger_les_reponses` : ce que l'écran rend → le fichier « pieces-des-photos.json » complété (« endroits »), que le
    calage relit tout seul.
(8/12/2026, accord de NT) L'écran montre aussi les photos qu'Atelya a rangées SANS question (`sorte` = "controle") : la
place d'un appareil se trompe sans le savoir, et c'est elle qui décide de tout ce qui est posé d'après la photo. Chaque
question porte l'APPAREIL complet (`appareil`) : l'écran dessine avec lui les murs de la pièce sur la photo, et ce dessin
suit le geste de la personne. Un dessin qui ne tombe pas sur les murs = une place fausse, visible d'un coup d'œil.
Format (ajout FACULTATIF au format verification/0.1, qui ne change pas pour le reste) :
  verification["photos"] = {"questions": [{"nom", "image" (data URL), "question", "piece", "hesite_avec", "proposition":
                                           {"x", "y", "cap"} ou None, "largeur", "hauteur", "sorte": "piece" | "endroit" |
                                           "controle", "appareil": {"x", "y", "z", "cap", "tangage", "f", "u0", "v0"} ou
                                           None (f, u0, v0 en pixels de l'image donnée)}]}
  resultat["photos"]     = {"endroits": {nom: [x, y, cap]}, "passees": [nom]}   (mètres du plan ; cap en degrés, 0 = vers les
                                                                                 x croissants, sens inverse des aiguilles)
                           + "pieces": {nom: identifiant de pièce} (FACULTATIF, 8/12/2026, demande de NT : quand Atelya hésite
                             entre deux pièces, la personne CHOISIT la pièce d'un bouton au lieu de pointer l'appareil ;
                             Atelya place ensuite la photo dans cette pièce et la remontre à contrôler)
"""
from __future__ import annotations

import base64
import re
from pathlib import Path

import cv2

from .images import lire_image

VERSION = "0.1.0"
LARGEUR_PHOTO = 1000  # la photo montrée à l'écran : assez grande pour reconnaître la pièce, assez légère pour tenir dans la page


def _photo_reduite(chemin: Path, largeur: int = LARGEUR_PHOTO) -> tuple[str, int, int]:
    """La photo en data URL JPEG, réduite à `largeur` pixels de large au plus → (data URL, largeur, hauteur)."""
    im = lire_image(chemin)
    if im is None:
        raise FileNotFoundError(chemin)
    h, w = im.shape[:2]
    if w > largeur:
        im = cv2.resize(im, (largeur, round(h * largeur / w)), interpolation=cv2.INTER_AREA)
    ok, jpg = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 82])
    if not ok:
        raise ValueError(f"photo illisible : {chemin}")
    return "data:image/jpeg;base64," + base64.b64encode(jpg.tobytes()).decode("ascii"), im.shape[1], im.shape[0]


def avec_les_noms(texte: str, logement: dict | None) -> str:
    """Le même texte, les identifiants des pièces (« chambre_1 ») remplacés par leur NOM, tel que l'écran l'affiche sur le plan
    (« Chambre 2 ») : c'est ce nom-là que la personne qui vérifie a sous les yeux."""
    for p in sorted((logement or {}).get("pieces", []), key=lambda p: -len(p["id"])):
        if p.get("nom"):
            texte = re.sub(rf"(?<![\w]){re.escape(p['id'])}(?![\w])", f"« {p['nom']} »", texte)
    return texte


def appareil_a_l_ecran(cam: dict | None, largeur_calee: float | None, largeur_montree: int) -> dict | None:
    """L'appareil de la fiche, ramené aux pixels de l'image MONTRÉE à l'écran (elle est plus petite que celle du calage)."""
    if not cam or not all(k in cam for k in ("x", "y", "cap", "f", "u0", "v0")):
        return None
    k = largeur_montree / float(largeur_calee or 2.0 * cam["u0"])  # (fiche ancienne sans « largeur » : le centre est au milieu)
    return {"x": cam["x"], "y": cam["y"], "z": cam.get("z", 1.4), "cap": cam["cap"], "tangage": cam.get("tangage", 0.0),
            "f": round(cam["f"] * k, 2), "u0": round(cam["u0"] * k, 2), "v0": round(cam["v0"] * k, 2)}


def doute_sur_la_place(d: dict) -> tuple:
    """Pour trier les photos à contrôler, les moins sûres d'abord : celles que l'affinage dans l'image n'a pas pu améliorer
    (l'appareil est resté à sa place de départ), puis celles placées d'après une photo voisine, puis celles qui collent le
    moins bien au plan."""
    comment = (d.get("affine") or {}).get("comment", "depart")
    return (0 if comment == "depart" else 1 if "rangees" in comment else 2, float(d.get("colle", 1.0)))


def questions_pour_l_ecran(fiche: dict, dossier: Path, largeur: int = LARGEUR_PHOTO, logement: dict | None = None, endroits: bool = True,
                           controles=False) -> dict:
    """La fiche du calage → le bloc « photos » de l'écran de vérification. Une question par photo de `fiche["a_pointer"]`,
    dans l'ordre : d'abord celles où Atelya hésite entre des pièces qui se ressemblent, puis les doutes, puis les autres, et
    à la fin les « endroits douteux » (15/11/2026 : la pièce est sûre, pas la place dans la pièce ; `sorte` = "endroit" : la
    photo est déjà rangée, sans réponse elle garde la place proposée). endroits=False : sans ces dernières.
    controles : True = à la suite, une photo « à contrôler » (`sorte` = "controle") par AUTRE photo rangée, les moins sûres
    d'abord ; une liste de noms = seulement celles-là ; False = aucune. Sans réponse, une photo contrôlée garde sa place.
    logement : pour écrire les questions avec les NOMS des pièces affichés à l'écran plutôt qu'avec leurs identifiants."""
    modele = fiche.get("fichier", "{nom}.jpg")
    douteuses = {n: d for n, d in fiche.get("cameras", {}).items() if d.get("endroit_douteux")}
    connues = {**douteuses, **fiche.get("incertaines", {}), **fiche.get("a_verifier", {})}
    rang = lambda n: 3 if n in douteuses else 0 if connues.get(n, {}).get("hesite_avec") else 1 if connues.get(n, {}).get("a_verifier") else 2
    questions = []
    for nom in sorted(fiche.get("a_pointer", {}), key=lambda n: (rang(n), (douteuses[n].get("piece") or "") if n in douteuses else "", n)):
        if nom in douteuses and not endroits:
            continue
        d = connues.get(nom, {})
        image, w, h = _photo_reduite(Path(dossier) / modele.format(nom=nom), largeur)
        cam = d.get("camera")
        questions.append({"nom": nom, "image": image, "largeur": w, "hauteur": h, "question": avec_les_noms(fiche["a_pointer"][nom], logement),
                          "piece": d.get("piece"), "hesite_avec": d.get("hesite_avec", []), "sorte": "endroit" if nom in douteuses else "piece",
                          "proposition": {"x": cam["x"], "y": cam["y"], "cap": cam["cap"]} if cam else None,
                          "appareil": appareil_a_l_ecran(cam, d.get("largeur"), w)})
    posees = {q["nom"] for q in questions}
    rangees = fiche.get("cameras", {})
    a_controler = [n for n in rangees if n not in posees and (controles is True or n in (controles or ()))]  # (une douteuse non reposée : montrée à contrôler)
    for nom in sorted(a_controler, key=lambda n: (doute_sur_la_place(rangees[n]), n)):
        d = rangees[nom]
        image, w, h = _photo_reduite(Path(dossier) / modele.format(nom=nom), largeur)
        cam = d["camera"]
        texte = f"Atelya a rangé cette photo dans {d['piece']}." if d.get("piece") else "Atelya a rangé cette photo ici."
        questions.append({"nom": nom, "image": image, "largeur": w, "hauteur": h, "question": avec_les_noms(texte, logement),
                          "piece": d.get("piece"), "hesite_avec": [], "sorte": "controle",
                          "proposition": {"x": cam["x"], "y": cam["y"], "cap": cam["cap"]}, "appareil": appareil_a_l_ecran(cam, d.get("largeur"), w)})
    return {"questions": questions}


CHAMPS_APPAREIL = ("x", "y", "z", "cap", "tangage", "f", "u0", "v0", "largeur")


def _dans(p, contour) -> bool:
    """Le point p est-il dans le polygone (tracé d'un rayon) ?"""
    x, y, dedans = p[0], p[1], False
    for i in range(len(contour)):
        (x1, y1), (x2, y2) = contour[i][:2], contour[i - 1][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dedans = not dedans
    return dedans


def imposer_appareils(fiche: dict, appareils: dict | None, tailles: dict, logement: dict | None = None) -> dict:
    """(8/12/2026) Les appareils réglés à l'écran (coins de la pièce posés sur la photo) remplacent ceux du calage : Atelya les
    garde TELS QUELS (place, hauteur, inclinaison, zoom), sans les refaire bouger. appareils : {photo: {x, y, z, cap, tangage,
    f, u0, v0, largeur}} en pixels de l'image montrée (« largeur ») ; tailles : {photo: (largeur, hauteur)} des photos du
    calage, pour remettre f, u0, v0 à leur échelle. La photo passe dans « cameras » (sûre) et sort des questions."""
    for nom, a in (appareils or {}).items():
        if nom not in tailles:
            continue
        W, H = tailles[nom]
        k = W / float(a["largeur"])
        avant = next((fiche.get(b, {}).get(nom) for b in ("cameras", "a_verifier", "incertaines") if nom in fiche.get(b, {})), None) or {}
        for b in ("cameras", "a_verifier", "incertaines"):
            fiche.get(b, {}).pop(nom, None)
        for b in ("a_pointer", "non_calees"):
            if isinstance(fiche.get(b), dict):
                fiche[b].pop(nom, None)
            elif isinstance(fiche.get(b), list):
                fiche[b] = [x for x in fiche[b] if x != nom and not (isinstance(x, dict) and x.get("nom") == nom)]
        piece = avant.get("piece")
        if logement:
            dedans = [p["id"] for p in logement.get("pieces", []) if len(p.get("contour", [])) >= 3 and _dans((a["x"], a["y"]), p["contour"])]
            piece = dedans[0] if dedans else piece
        entree = {k2: v for k2, v in avant.items() if k2 not in ("camera", "a_verifier", "hesite_avec", "endroit_douteux", "affine")}
        entree.update({"camera": {"x": a["x"], "y": a["y"], "z": a["z"], "cap": a["cap"], "tangage": a["tangage"],
                                  "f": round(a["f"] * k, 2), "u0": round(a["u0"] * k, 2), "v0": round(a["v0"] * k, 2)},
                       "largeur": W, "hauteur": H, "piece": piece, "impose": True, "affine": {"comment": "donne"}})
        fiche.setdefault("cameras", {})[nom] = entree
    return fiche


def garder_les_pieces_montrees(fiche: dict, pieces: dict | None, confirmees, logement: dict) -> list[str]:
    """(14/12/2026) La pièce d'une photo, dans la fiche, est celle qu'elle MONTRE : c'est d'après elle que le sol lu, les murs
    lus et les marches lues sont rangés. Quand la pièce dite pour la photo a été CONFIRMÉE à l'écran et que l'appareil,
    pointé ou réglé à l'écran, se tient dans une AUTRE pièce (photo prise de la pièce d'à côté, par un grand passage), la
    pièce confirmée reste celle de la photo ; l'appareil ne bouge pas, et la pièce où il se tient est gardée à côté
    (« piece_de_l_appareil »). app-006 photo 02 : prise de la salle à manger, elle montre le séjour surélevé ; rangée
    « salle à manger », ses deux marches lues surélevaient la mauvaise pièce (essai n74). Rend les photos touchées."""
    ids = {p["id"] for p in logement.get("pieces", [])}
    touchees = []
    for nom, d in (fiche.get("cameras") or {}).items():
        dite = (pieces or {}).get(nom)
        if nom in set(confirmees or ()) and dite in ids and d.get("piece") in ids and d["piece"] != dite:
            d["piece_de_l_appareil"], d["piece"] = d["piece"], dite
            touchees.append(nom)
    return touchees


def vue_depuis_les_appareils_verifies(fiche: dict, verifies: dict | None, logement: dict) -> list[str]:
    """(14/12/2026) Pour REGARDER une maquette (images rendues, note) : les appareils qu'un humain a réglés à l'écran de
    vérification (`verifies` : le fichier « pieces-des-photos.json » que l'écran a rendu, avec ses « appareils ») remplacent
    ceux de la fiche, EN PLACE, pour les photos que la fiche connaît ; la pièce confirmée d'une photo reste celle qu'elle
    montre (garder_les_pieces_montrees). La fiche calée qui a servi à CONSTRUIRE la maquette n'est pas concernée : donner
    ici une copie. Rend les photos regardées depuis un appareil vérifié."""
    appareils = (verifies or {}).get("appareils") or {}
    tailles = {nom: (d["largeur"], d["hauteur"]) for bloc in ("cameras", "a_verifier", "incertaines")
               for nom, d in (fiche.get(bloc) or {}).items() if d.get("largeur") and d.get("hauteur")}
    retenus = {nom: a for nom, a in appareils.items() if nom in tailles}
    imposer_appareils(fiche, retenus, tailles, logement)
    garder_les_pieces_montrees(fiche, (verifies or {}).get("pieces"), (verifies or {}).get("confirmees"), logement)
    return sorted(retenus)


def appareils_du_juge(verifies: dict | None, juge: dict | None) -> dict | None:
    """(14/12/2026, juge 0.8.5) Les appareils d'où le JUGE regarde : ceux réglés à l'écran (`verifies`), remplacés, photo par
    photo, par leur pose fine quand elle existe (`juge` : le fichier « appareils-du-juge.json » de
    pc/verification/appareils_du_juge.py : l'appareil réglé, affiné par Atelya sans quitter sa place, quand il colle à la
    photo). Seules les photos réglées à l'écran sont touchées. Rend une copie de `verifies` (ou `verifies` sans pose fine).
    (15/12/2026, juge 0.8.6) … et celles dont la place a seulement été POINTÉE à l'écran (« endroits », sans appareil réglé) :
    le juge les regarde depuis cette place (l'appareil d'Atelya remis là, affiné sans la quitter quand il colle)."""
    regles = (verifies or {}).get("appareils") or {}
    pointees = (verifies or {}).get("endroits") or {}
    fins = {n: a for n, a in ((juge or {}).get("appareils") or {}).items() if n in regles or n in pointees}
    if not fins:
        return verifies
    return {**verifies, "appareils": {**regles, **fins}}


def construire_depuis_les_appareils_verifies(fiche: dict, verifies: dict | None, juge: dict | None, logement: dict) -> list[str]:
    """(15/12/2026, chantier 94) Pour CONSTRUIRE la maquette : chaque photo prend l'appareil d'où le JUGE la regarde
    (appareils_du_juge : l'appareil réglé à l'écran, ou sa pose fine quand elle colle à la photo), à la place de celui du
    calage. Un objet, une fenêtre, un sol lus sur la photo sont ainsi posés depuis le même appareil que celui d'où on les juge.
    La PIÈCE de chaque photo reste celle que le calage lui a donnée (la pièce qu'elle MONTRE : c'est là que son sol, ses murs,
    ses marches sont rangés), même quand l'appareil se tient dans la pièce d'à côté (app-004 photo 11 : prise de l'entrée,
    elle montre la salle d'eau), sauf quand la pièce a été CONFIRMÉE à l'écran (garder_les_pieces_montrees). Une photo sans
    appareil réglé ni place pointée (app-001 photo 09, un montage de deux photos « passé » à l'écran) garde son sort du calage
    (« incertaine » : elle ne sert pas). `fiche` est modifiée sur place. Rend les photos qui ont pris l'appareil vérifié."""
    avant = {n: d.get("piece") for bloc in ("cameras", "a_verifier", "incertaines") for n, d in (fiche.get(bloc) or {}).items()}
    regardees = vue_depuis_les_appareils_verifies(fiche, appareils_du_juge(verifies, juge), logement)
    ids = {p["id"] for p in logement.get("pieces", [])}
    confirmees, dites = set((verifies or {}).get("confirmees") or ()), (verifies or {}).get("pieces") or {}
    for nom in regardees:
        d = fiche["cameras"][nom]
        if nom in confirmees and dites.get(nom) in ids:
            continue  # la pièce confirmée à l'écran fait foi
        if avant.get(nom) in ids and d.get("piece") != avant[nom]:
            d.setdefault("piece_de_l_appareil", d.get("piece"))
            d["piece"] = avant[nom]
    return regardees


def ranger_les_reponses(pieces: dict | None, reponses: dict | None) -> dict:
    """Le fichier « pieces-des-photos.json » (ou None) complété par ce que l'écran a rendu (`resultat["photos"]`) : les
    endroits pointés s'ajoutent à « endroits » (un nouvel endroit remplace l'ancien) ; une pièce choisie remplace celle du
    client et passe dans « confirmees ». Une photo « passée » à l'écran reste sans endroit : Atelya la laissera de côté.
    (8/12/2026) « appareils » : l'appareil ENTIER réglé à l'écran (coins posés sur la photo, ou place d'Atelya confirmée) ;
    rangé dans « appareils », Atelya le garde tel quel (imposer_appareils). Un nouvel endroit sans appareil, ou une pièce
    choisie, efface l'ancien appareil de cette photo."""
    d = dict(pieces or {})
    if not isinstance(d.get("pieces"), dict):  # forme courte {photo: pièce} → forme longue
        d = {"pieces": d}
    endroits = dict(d.get("endroits", {}))
    for nom, v in ((reponses or {}).get("endroits") or {}).items():
        if not isinstance(v, (list, tuple)) or len(v) < 2:
            raise ValueError(f"endroit mal formé pour {nom} : {v!r}")
        endroits[nom] = [round(float(x), 3) for x in v[:3]]
    appareils = dict(d.get("appareils", {}))
    donnes = (reponses or {}).get("appareils") or {}
    for nom in ((reponses or {}).get("endroits") or {}):
        if nom not in donnes:
            appareils.pop(nom, None)
    for nom, a in donnes.items():
        if not isinstance(a, dict) or any(not isinstance(a.get(k), (int, float)) or a[k] != a[k] for k in CHAMPS_APPAREIL):
            raise ValueError(f"appareil mal formé pour {nom} : {a!r}")
        if a["f"] <= 0 or a["largeur"] <= 0:
            raise ValueError(f"appareil mal formé pour {nom} : {a!r}")
        appareils[nom] = {k: round(float(a[k]), 3 if k in ("x", "y", "z") else 2) for k in CHAMPS_APPAREIL}
    choisies = {}
    for nom, v in ((reponses or {}).get("pieces") or {}).items():
        if not isinstance(v, str) or not v:
            raise ValueError(f"pièce mal formée pour {nom} : {v!r}")
        choisies[nom] = v
    if choisies:  # la pièce choisie à l'écran remplace celle du client et devient sûre ; un ancien endroit pointé ailleurs ne vaut plus
        d["pieces"] = {**d.get("pieces", {}), **choisies}
        d["confirmees"] = sorted(set(d.get("confirmees", [])) | set(choisies))
        for nom in choisies:
            if nom not in ((reponses or {}).get("endroits") or {}):
                endroits.pop(nom, None)
                appareils.pop(nom, None)
    if appareils:
        d["appareils"] = appareils
    else:
        d.pop("appareils", None)
    if endroits:
        d["endroits"] = endroits
    else:
        d.pop("endroits", None)
    return d
