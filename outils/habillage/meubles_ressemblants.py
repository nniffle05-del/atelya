r"""Donner à chaque meuble du logement le modèle du catalogue qui RESSEMBLE le plus à celui de la photo (30/11/2026).

    ..\atelya\.venv\Scripts\python.exe outils\habillage\meubles_ressemblants.py <logement-meuble.json> <fiche des photos placées>
        <dossier de lecture (envoi\<photo>.json)> [--sortie <logement>] [--planche <image>]

Entrées : le logement meublé de la chaîne et sa TRACE (<logement-meuble>.trace.json, écrite par poser_photos_lues.py : pour
chaque meuble trouvé, les rectangles des photos qui l'ont montré), les photos, les rectangles numérotés. Pour chaque meuble du
commerce posé d'après les photos : ses vues ENTIÈRES (ni coupées par le cadre, ni approchées) sont décrites par l'œil DINOv2,
et le modèle de sa sorte et de sa taille qui leur ressemble le plus est écrit dans son champ `modele` (moteur/
meubles_ressemblants.py). Les meubles identiques (même sorte, mêmes dimensions, même couleur : les chaises d'une table)
choisissent ENSEMBLE, sur toutes leurs vues. Sans vue utilisable, sans vignette : rien ne change (le choix par taille et
couleur de moteur.construire reste). Écrit aussi <sortie>.modeles.json (ce qui a été choisi, avec sa note) et, avec
--planche, une image « le meuble sur la photo | le modèle choisi | le modèle d'avant » à REGARDER.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import meubles_ressemblants as mr  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402
from moteur.meubles import SUR_MESURE, charger_liste, choisir  # noqa: E402

BIBLIOTHEQUE = RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo"
# un MIROIR reflète la pièce : son rectangle montre autre chose que lui (app-002 : miroir sans cadre -> miroir à cadre de bois)
SANS_RESSEMBLANCE = ("miroir",)
LUMINAIRES = ("suspension", "lampe", "lampadaire")  # (lustres en rotin d'app-004 : choisis blancs quand la couleur comptait)
DESSINABLES = ("table", "bureau", "table_basse", "table_d_appoint", "commode", "rangement", "meuble_tv", "banc")  # meubles simples qu'Atelya sait dessiner lui-même (commode, buffet, meuble télé : 2/12/2026 ; banc : 3/12/2026)
# (3/12/2026) ce que les dessins d'Atelya savent rendre : un mot dit qu'aucun modèle de la sorte ne porte fait alors DESSINER le
# meuble (lattes d'un banc, plateau de verre, façades laquées) au lieu de poser un modèle qui ne l'a pas
DESSIN_SAIT = ("slat", "glass", "lacquer")
SANS_MODELE_DE_CETTE_COULEUR = 30.0  # écart de couleur du meilleur modèle au-delà duquel « le catalogue n'a pas cette couleur »
DESSIN = "atelya-dessin"  # « modèle » d'un meuble dessiné : aucun fichier ne porte ce nom, la maquette le dessine
BORD_PHOTO_PX = 4  # un rectangle ajouté par la lecture qui touche le bord de la photo est un meuble coupé : sa vue ne compte pas
CANDIDATS_MIN = 3  # en dessous, « le plus ressemblant » ne veut rien dire (logement A : une seule table possible, note 0,22)
MINCES = ("chaise", "tabouret_haut", "chaise_de_bureau", "table", "table_basse", "table_d_appoint", "bureau", "lampe", "lampadaire")
# (2/12/2026) les mots de la lecture (matière, style) choisissent parmi les modèles (moteur.meubles_ressemblants.MOTS_DITS) ;
# ATELYA_MOTS_DITS=0 = comme avant, pour comparer
import os  # noqa: E402

MOTS_DITS = os.environ.get("ATELYA_MOTS_DITS", "1") != "0"


def seuil_du_dessin(rgb) -> float:
    """L'écart de couleur au-delà duquel le catalogue « n'a pas cette couleur » et un meuble simple est dessiné par Atelya. Pour une
    couleur VIVE, la même tolérance étroite que dans le choix (moteur.meubles_ressemblants.COULEUR_MAX_VIVE) : la commode rouge
    laquée d'app-006 recevait une commode en bois jaune clair, à 26,9 d'écart, « assez proche » au seuil large (2/12/2026)."""
    a_, b_ = mr._lab(list(rgb))[0][1:]
    return mr.COULEUR_MAX_VIVE if float(np.hypot(a_, b_)) >= mr.VIVE else SANS_MODELE_DE_CETTE_COULEUR


def main() -> int:
    ap = argparse.ArgumentParser(description="Le modèle du catalogue qui ressemble le plus à chaque meuble des photos")
    ap.add_argument("logement", type=Path)
    ap.add_argument("fiche", type=Path)
    ap.add_argument("lecture", type=Path)
    ap.add_argument("--sortie", type=Path)
    ap.add_argument("--planche", type=Path)
    a = ap.parse_args()
    vignettes = BIBLIOTHEQUE / "vignettes"
    trace_f = a.logement.with_suffix(".trace.json")
    if not trace_f.is_file() or not vignettes.is_dir():
        print(f"rien à faire : {'pas de trace des vues' if not trace_f.is_file() else 'pas de vignettes du catalogue'}")
        return 0
    from moteur.oeil_dinov2 import charger

    oeil = charger("vitb14")
    catalogue = mr.empreintes_du_catalogue(vignettes, oeil)
    if not catalogue["ids"]:
        print("rien à faire : aucune vignette du catalogue")
        return 0
    logement = json.loads(a.logement.read_text(encoding="utf-8"))
    fiche = json.loads(a.fiche.read_text(encoding="utf-8"))
    trace = {t["id"]: t for t in json.loads(trace_f.read_text(encoding="utf-8"))}
    liste = charger_liste(BIBLIOTHEQUE)
    dossier, fichier = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    photos: dict[str, np.ndarray] = {}
    boites: dict[str, dict] = {}

    # LA COULEUR DITE par la lecture (« bleu », « bois clair » : champ couleur de chaque objet lu) contrôle la couleur MESURÉE sur
    # le rectangle : pour un meuble mince (une chaise), le rectangle montre surtout la table et le sol derrière lui. Si les
    # deux se contredisent (plus de mr.COULEUR_MAX d'écart), c'est la couleur dite qui sert au choix.
    from moteur.equipements import COULEURS

    lecture_f = a.lecture / "lecture.json"
    lus = json.loads(lecture_f.read_text(encoding="utf-8")).get("photos", {}) if lecture_f.is_file() else {}

    def couleur_dite(vues: list) -> list | None:
        voix: dict[str, int] = {}
        for nom, _, numero in vues:
            mot = ((lus.get(nom, {}).get("objets") or {}).get(str(numero)) or {}).get("couleur")
            if mot in COULEURS:
                voix[mot] = voix.get(mot, 0) + 1
        return list(COULEURS[max(sorted(voix), key=voix.get)]) if voix else None

    # LES DÉCOUPES (moteur/masques.py) : ESSAI, ATELYA_DECOUPES=1 — le meuble est comparé SEUL aux images du catalogue
    import os

    from moteur import masques

    avec_decoupes = os.environ.get("ATELYA_DECOUPES", "1") != "0"
    rangees: dict[str, dict] = {}

    def decoupe_de(nom: str, numero: int, boite):
        if not avec_decoupes or not numero:
            return None
        if nom not in rangees:
            rangees[nom] = masques.lire(a.lecture / "masques", nom)
        d = rangees[nom].get(numero)
        if numero < 0 and (d is None or not masques.meme_boite(d.get("boite"), boite)):  # un objet ajouté par la lecture
            return None
        return d["masque"] if masques.sur(d, boite) else None

    def forme_dite(vues: list) -> str | None:
        voix: dict[str, int] = {}
        for nom, _, numero in vues:
            if numero < 0:
                ajoutes = lus.get(nom, {}).get("manquants") or []
                mot = ajoutes[-numero - 1].get("forme") if -numero <= len(ajoutes) else None
            else:
                mot = ((lus.get(nom, {}).get("objets") or {}).get(str(numero)) or {}).get("forme")
            if mot:
                voix[mot] = voix.get(mot, 0) + 1
        return max(sorted(voix), key=voix.get) if voix else None

    def phrases_dites(vues: list) -> list[str]:
        """Ce que la lecture a dit de ce meuble sur chacune de ses vues (« rouge, médaillon, assise rayée ») (2/12/2026)."""
        dits = []
        for nom, _, numero in vues:
            if numero < 0:
                ajoutes = lus.get(nom, {}).get("manquants") or []
                o = ajoutes[-numero - 1] if -numero <= len(ajoutes) else {}
            else:
                o = (lus.get(nom, {}).get("objets") or {}).get(str(numero)) or {}
            if o.get("note"):
                dits.append(o["note"])
        return dits

    def vues_de(ident: str) -> list[tuple[str, list, int]]:
        t = trace.get(ident) or trace.get(ident.rstrip("b"))
        sortie = []
        for m in (t or {}).get("membres", []):
            nom, numero = m.get("photo"), m.get("numero")
            if isinstance(nom, str) and m.get("boite"):  # un objet accroché : sa vue porte son rectangle
                sortie.append((nom, m["boite"], 0))
                continue
            if isinstance(nom, str) and isinstance(numero, int) and numero < 0 and not m.get("coupe"):
                # un objet AJOUTÉ PAR LA LECTURE (rectangle tracé à l'œil) : sa vue compte quand sa découpe existe — le meuble
                # y est comparé seul, le rectangle approché ne gêne plus (1/12/2026 ; avant : jamais comparé, modèle par défaut)
                ajoutes = lus.get(nom, {}).get("manquants") or []
                if -numero <= len(ajoutes):
                    b = ajoutes[-numero - 1]["boite"]
                    d = decoupe_de(nom, numero, b)
                    # … sauf s'il est coupé par le bord de la photo (un éclat de fauteuil ne dit pas quel fauteuil c'est)
                    if d is not None and b[0] > BORD_PHOTO_PX and b[1] > BORD_PHOTO_PX and b[2] < d.shape[1] - BORD_PHOTO_PX and b[3] < d.shape[0] - BORD_PHOTO_PX:
                        sortie.append((nom, b, numero))
                continue
            if not isinstance(nom, str) or not isinstance(numero, int) or numero <= 0 or m.get("coupe") or m.get("approche"):
                continue
            if nom not in boites:
                f = a.lecture / "envoi" / f"{nom}.json"
                boites[nom] = {o["numero"]: o["boite"] for o in json.loads(f.read_text(encoding="utf-8"))} if f.is_file() else {}
            if numero in boites[nom]:
                sortie.append((nom, boites[nom][numero], numero))
        return sortie

    def numero_d_un_rectangle(nom: str, b) -> int | None:
        """Le numéro (liste envoyée à la lecture) du rectangle `b` de la photo `nom` : un objet accroché ne garde que son
        rectangle dans la trace."""
        if nom not in boites:
            f = a.lecture / "envoi" / f"{nom}.json"
            boites[nom] = {o["numero"]: o["boite"] for o in json.loads(f.read_text(encoding="utf-8"))} if f.is_file() else {}
        for n, bb in boites[nom].items():
            if all(abs(float(x) - float(y)) <= 1.0 for x, y in zip(bb, b)):
                return n
        ajoutes = lus.get(nom, {}).get("manquants") or []
        for k, o in enumerate(ajoutes, start=1):
            if o.get("boite") and all(abs(float(x) - float(y)) <= 1.0 for x, y in zip(o["boite"], b)):
                return -k
        return None

    # (2/12/2026) LES MIROIRS DESSINÉS PAR ATELYA d'après la lecture (forme, cadre, verrière, armoire de toilette) : avant, un
    # miroir du catalogue choisi sur sa seule taille (le miroir « forme galet » d'app-001 sortait rectangulaire et gris)
    for m in logement.get("meubles", []):
        if m.get("categorie") != "miroir" or m.get("modele") or m.get("image") or m.get("statut") == "mesure":
            continue
        membres = (trace.get(m["id"]) or {}).get("membres", [])
        vues_m = [(mb["photo"], None, numero_d_un_rectangle(mb["photo"], mb["boite"])) for mb in membres
                  if isinstance(mb.get("photo"), str) and mb.get("boite")]
        vues_m += [(mb["photo"], None, mb["numero"]) for mb in membres if isinstance(mb.get("photo"), str) and isinstance(mb.get("numero"), int)]
        dits = " ; ".join(dict.fromkeys(phrases_dites([v for v in vues_m if v[2] is not None])))
        m["modele"] = DESSIN
        m["description"] = "miroir dessiné par Atelya" + (f" : {dits}" if dits else "")
        print(f"  miroir {m['id']:14s} : DESSINÉ par Atelya ({dits or 'sans description'})")

    # les meubles identiques choisissent ensemble (comme moteur.construire.choisir_modeles : même sorte, dimensions, couleur)
    groupes: dict[tuple, list[dict]] = {}
    for m in logement.get("meubles", []):
        if m.get("categorie") in SUR_MESURE or m.get("categorie") in SANS_RESSEMBLANCE or m.get("modele") or m.get("image") or (
                str(m.get("id", "")) not in trace and str(m.get("id", "")).rstrip("b") not in trace):
            continue
        groupes.setdefault((m["categorie"], tuple(round(float(d), 2) for d in m["dimensions"]), tuple(m.get("couleur") or ())), []).append(m)
    choisis, pris, lignes = [], {}, []
    for (categorie, dimensions, couleur), meubles in groupes.items():
        vues = [v for m in meubles for v in vues_de(m["id"])]
        if not vues:
            # (2/12/2026) AUCUNE VUE ENTIÈRE (le meuble n'est vu que coupé par le bord de la photo) : rien à comparer ; mais si sa
            # couleur mesurée est connue et que le catalogue n'a aucun modèle de sa sorte de cette couleur, un meuble simple est
            # DESSINÉ à cette couleur (la commode rouge laquée d'app-006 sortait en bloc brun foncé, le modèle par défaut)
            if categorie in DESSINABLES and categorie not in MINCES and couleur and catalogue.get("couleurs"):
                from moteur.meubles import candidats as _candidats
                connues = catalogue["couleurs"]
                proches = [mr.ecart_de_couleur(connues[e["id"]], list(couleur)) for e in _candidats(categorie, liste) if e["id"] in connues]
                if not proches or min(proches) > seuil_du_dessin(couleur):
                    # ce que la lecture en a dit, même sur une vue coupée (« laquée » : façades brillantes)
                    dits = " ; ".join(dict.fromkeys(phrases_dites([(mb.get("photo"), None, mb.get("numero")) for m in meubles
                                                                    for mb in (trace.get(m["id"]) or {}).get("membres", [])
                                                                    if isinstance(mb.get("photo"), str) and isinstance(mb.get("numero"), int)])))
                    for m in meubles:
                        m["modele"] = DESSIN
                        m["description"] = "dessiné par Atelya (aucune vue entière, aucun modèle de cette couleur)" + (f" : {dits}" if dits else "")
                    print(f"  {categorie:18s} ×{len(meubles)} : DESSINÉ par Atelya, couleur {list(couleur)} (vu seulement coupé ; "
                          f"le modèle le plus proche est à {min(proches) if proches else '-'} d'écart)")
            membres = [(mb.get("photo"), None, mb.get("numero")) for m in meubles for mb in (trace.get(m["id"]) or {}).get("membres", [])
                       if isinstance(mb.get("photo"), str) and isinstance(mb.get("numero"), int)]
            mots_coupes = mr.mots_anglais(phrases_dites(membres)) if MOTS_DITS else []
            if mots_coupes and categorie not in SANS_RESSEMBLANCE and not any(m.get("modele") for m in meubles):
                # (2/12/2026) la MATIÈRE dite par la lecture décide aussi pour un meuble vu seulement coupé (la table de verre de
                # la cuisine d'app-006 recevait une table de bois blanc) : le modèle de la bonne taille qui porte ce mot
                from moteur.meubles import candidats as _candidats, ecart as _ecart
                tous = _candidats(categorie, liste)
                c = [e for e in tous if _ecart(e, dimensions) <= mr.TAILLE_MAX]
                dits = mr.avec_les_mots(c, mots_coupes)
                if dits is c:  # aucun modèle de la bonne taille ne porte le mot : parmi tous ceux de la sorte (le plus proche en taille)
                    c = tous
                    dits = mr.avec_les_mots(c, mots_coupes)
                if c and dits is not c:
                    e = min(dits, key=lambda e: (_ecart(e, dimensions), e["id"]))
                    for m in meubles:
                        m["modele"] = e["id"]
                    print(f"  {categorie:18s} ×{len(meubles)} : {e['id']} (vu seulement coupé : la matière dite, {mots_coupes}) | "
                          f"{(e.get('name') or '')[:60]}")
                elif categorie in DESSINABLES:  # le catalogue n'a pas cette matière : Atelya dessine le meuble (plateau de verre…)
                    dits_ = " ; ".join(dict.fromkeys(phrases_dites(membres)))
                    for m in meubles:
                        m["modele"] = DESSIN
                        m["description"] = f"dessiné par Atelya (aucun modèle de cette matière) : {dits_}"
                    print(f"  {categorie:18s} ×{len(meubles)} : DESSINÉ par Atelya ({dits_} : aucun modèle de cette matière)")
            if (categorie not in SANS_RESSEMBLANCE and categorie not in MINCES and categorie not in LUMINAIRES and couleur
                    and catalogue.get("couleurs") and not any(m.get("modele") for m in meubles)):
                # (pas un meuble mince — table, chaise, lampe — : sa couleur mesurée est surtout ce qu'il y a derrière lui)
                # … sinon, le modèle de la bonne taille dont la COULEUR est la plus proche (avant : le modèle par défaut de la
                # sorte, choisi sans la couleur à la construction)
                from moteur.meubles import candidats as _candidats, ecart as _ecart
                connues = catalogue["couleurs"]
                c = [e for e in _candidats(categorie, liste) if e["id"] in connues and _ecart(e, dimensions) <= mr.TAILLE_MAX]
                if c:
                    e = min(c, key=lambda e: (mr.ecart_de_couleur(connues[e["id"]], list(couleur)), e["id"]))
                    for m in meubles:
                        m["modele"] = e["id"]
                    print(f"  {categorie:18s} ×{len(meubles)} : {e['id']} (vu seulement coupé : le plus proche en couleur, "
                          f"{mr.ecart_de_couleur(connues[e['id']], list(couleur)):.1f} d'écart) | {(e.get('name') or '')[:60]}")
            continue
        vecteurs = []
        for nom, boite, numero in vues:
            if nom not in photos:
                photos[nom] = lire_image(dossier / fichier.format(nom=nom))[:, :, ::-1]
            vecteurs.append(mr.empreinte_d_un_rectangle(oeil, photos[nom], boite, decoupe_de(nom, numero, boite)))
        vue, dite = list(couleur) or None, couleur_dite(vues)
        if dite is not None:
            # (3/12/2026) LA COULEUR SÛRE pour le repeint du modèle (moteur/habiller_meubles.py, à la construction, sans la
            # lecture) : la couleur mesurée quand le mot de la lecture la confirme (chaises « brun » d'app-002 mesurées brun
            # foncé, comme sur la photo), sinon le mot ; avant, seule une couleur vive ou égale à un mot était repeinte
            juste = list(couleur) if couleur and mr.ecart_de_couleur(dite, list(couleur)) <= mr.COULEUR_MAX else dite
            for m in meubles:
                m["couleur_dite"] = [int(v) for v in juste]
        # un meuble MINCE (chaise, table, lampe…) : son rectangle montre surtout ce qui est derrière lui, la couleur dite fait foi
        if dite is not None and (vue is None or categorie in MINCES or mr.ecart_de_couleur(dite, vue) > mr.COULEUR_MAX):
            vue = dite
        # (pas d'exclusion : deux meubles qui se ressemblent — deux lustres en rotin — peuvent prendre le même modèle ; essai du
        # 30/11/2026 : le second lustre en rotin d'app-004, privé du modèle en rotin déjà pris, recevait un lustre noir)
        if categorie in LUMINAIRES:  # allumé, ou à contre-jour devant le plafond : sa couleur se mesure mal, la forme décide seule
            vue = None
        dites = phrases_dites(vues)
        mots = mr.mots_anglais(dites) if MOTS_DITS else []
        absents = mr.mots_absents(dites, categorie) if MOTS_DITS else []
        choix = mr.choisir(categorie, dimensions, np.stack(vecteurs), liste, catalogue, couleur=vue, forme=forme_dite(vues), mots=mots,
                           absents=absents)
        from moteur.meubles import candidats as _cands
        manque = ([g for g in mr.mots_sans_modele(_cands(categorie, liste), mots) if g[0] in DESSIN_SAIT]
                  if categorie in DESSINABLES else [])
        # AUCUN MODÈLE DE LA BONNE COULEUR (1/12/2026) : pour un meuble SIMPLE (table, bureau, table basse), Atelya le dessine
        # lui-même à la couleur et à la taille vues (moteur/blender/equipements.table) plutôt que de poser un modèle d'une
        # autre couleur (table blanche du logement A sortie en bois brut : le modèle le plus proche était à 45 d'écart).
        if (categorie in DESSINABLES and vue is not None
                and (manque or choix is None or choix.get("couleur") is None or choix["couleur"] > seuil_du_dessin(vue))):
            forme = forme_dite(vues)
            for m in meubles:
                m["modele"] = DESSIN
                m["couleur"] = [int(v) for v in vue]
                # (2/12/2026) ce que la lecture en a dit suit : « laquée » donne des façades brillantes
                dits = " ; ".join(dict.fromkeys(phrases_dites(vues)))
                m["description"] = "dessiné par Atelya" + (f" ({forme})" if forme else "") + (f" : {dits}" if dits else "")
            choisis.append({"meubles": [m["id"] for m in meubles], "categorie": categorie, "vues": len(vues), "id": DESSIN,
                            "note": None, "couleur": None if choix is None else choix.get("couleur"), "nom": "dessiné par Atelya"})
            print(f"  {categorie:18s} ×{len(meubles)} : DESSINÉ par Atelya, couleur {list(vue)} ("
                  + (f"aucun modèle ne porte {[g[0] for g in manque]}" if manque else
                     f"aucun modèle de cette couleur ; le plus proche : {'aucun' if choix is None else choix.get('couleur')}") + ")")
            continue
        if choix is None or (choix["candidats"] < CANDIDATS_MIN and not choix.get("par_les_mots")):  # trop peu de modèles à comparer : le choix d'avant reste
            # (2/12/2026) dit dans le journal : un fauteuil jaune d'app-001 restait sans modèle sans que rien ne le signale
            print(f"  {categorie:18s} ×{len(meubles)} ({len(vues)} vue(s)) : AUCUN CHOIX ("
                  f"{'aucun modèle' if choix is None else str(choix['candidats']) + ' modèle(s) seulement'}) : modèle par défaut à la construction")
            continue
        ancien = choisir(categorie, dimensions, list(couleur) or None, liste, exclure=pris.get(categorie, set()))
        pris.setdefault(categorie, set()).add(choix["id"])
        for m in meubles:
            m["modele"] = choix["id"]
        choisis.append({"meubles": [m["id"] for m in meubles], "categorie": categorie, "vues": len(vues), **choix,
                        "avant": ancien["id"] if ancien else None})
        lignes.append(((vues[0][0], vues[0][1], decoupe_de(*[vues[0][0], vues[0][2], vues[0][1]])), choix["id"], ancien["id"] if ancien else None, f"{categorie} ×{len(meubles)}  note {choix['note']:.2f}"))
        print(f"  {categorie:18s} ×{len(meubles)} ({len(vues)} vue(s)) : {choix['id']} note {choix['note']:.2f} couleur {choix['couleur']} "
              f"(suivant {choix['second']}, {choix['candidats']} regardés) ; avant : {ancien['id'] if ancien else '—'}  | {choix['nom']}")
    sortie = a.sortie or a.logement
    sortie.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
    sortie.with_suffix(".modeles.json").write_text(json.dumps(choisis, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(choisis)} groupe(s) de meubles ont leur modèle choisi par ressemblance ({sum(len(c['meubles']) for c in choisis)} meubles) : {sortie}")
    if a.planche and lignes:
        import cv2

        def vignette(ident):
            image = lire_image(vignettes / f"{ident}-a.jpg") if ident and (vignettes / f"{ident}-a.jpg").is_file() else None
            return cv2.resize(image, (224, 224)) if image is not None else np.full((224, 224, 3), 235, np.uint8)

        rangs = []
        for (nom, boite, masque), nouveau, ancien, texte in lignes:
            ligne = np.concatenate([mr.carre(photos[nom], boite, masque=masque)[:, :, ::-1], vignette(nouveau), vignette(ancien)], 1)
            cv2.putText(ligne, texte, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 200), 1, cv2.LINE_AA)
            rangs.append(ligne)
        colonnes = 3
        while len(rangs) % colonnes:
            rangs.append(np.full_like(rangs[0], 255))
        planche = np.concatenate([np.concatenate(rangs[i:i + colonnes], 1) for i in range(0, len(rangs), colonnes)], 0)
        a.planche.parent.mkdir(parents=True, exist_ok=True)
        ecrire_image(a.planche, planche)
        print(f"planche (photo | modèle choisi | modèle d'avant) : {a.planche}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
