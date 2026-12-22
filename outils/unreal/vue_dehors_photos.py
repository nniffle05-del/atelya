"""La VRAIE VUE par les fenêtres, tirée des photos du client : fabrique les toiles de chaque côté de l'immeuble (cinématique,
étape 5, 13/11/2026 ; méthode : moteur/vue_dehors.py).

    python outils/unreal/vue_dehors_photos.py <logement.json> <cameras-photos.json> <dossier de sortie> [--distance 35]

Distance des immeubles d'en face : MESURÉE SEULE sur les photos, côté par côté (moteur/distance_dehors.py : les étages d'en
face, étape 6, 13/11/2026) ; un côté non mesuré garde la distance par défaut (vue_dehors.DISTANCE_M) ; --distance l'impose
partout (ancien comportement). Le détail est dans <sortie>/distances-dehors.json, les étages trouvés dessinés sur les photos
dans <sortie>/distances-etages.jpg.

<cameras-photos.json> : la caméra de chaque photo du client (moteur/camera_photo.py ; « photos » = dossier des photos,
« fichier » = modèle de nom, « cameras » = {nom: {camera, qualite, …}}). Les meubles posés devant les fenêtres (chaises, télé…)
sont repérés par OWLv2 (moteur/owlv2.py, déjà en service pour les meubles) et écartés : ils ne sont pas peints sur la vue ;
le repérage est gardé dans <sortie>/meubles-devant-fenetres.json (refait seulement si les photos changent).
Sorties : <sortie>/toile-<côté>.png (RVBA : immeubles d'en face « facade-… » et rue à leurs pieds « rue-… ») et <sortie>/vues-dehors.json (la liste à donner à Unreal : coin, axes, taille, image,
force ; moteur/unreal/preparer_cinematique.poser_vues_dehors) + une planche toiles.jpg pour l'œil.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
from moteur import camera_photo, distance_dehors, vue_dehors  # noqa: E402
from moteur import vitrages as dessin_des_fenetres  # noqa: E402
from moteur.images import lire_image  # noqa: E402

SEUIL_MEUBLES = 0.2
GARDER = ("a television", "a lamp")  # « autre » pour le repérage des meubles, mais bien devant les fenêtres


def _photos(cameras: dict, base: Path) -> dict[str, Path]:
    """Les photos du client : « photos » est relatif à la racine du dépôt (comme dans verites/*/cameras-photos.json) ou, à défaut,
    au dossier du fichier des caméras."""
    dossier = Path(cameras.get("photos", "."))
    if not dossier.is_absolute():
        dossier = (RACINE / dossier) if (RACINE / dossier).is_dir() else (base / dossier)
    # sans « fichier » dans la fiche : .png (la règle des autres outils, ex. verites/app-001) puis .jpg ; avant le 18/11/2026
    # seul .jpg était essayé, et la vraie vue d'app-001 plantait dès qu'on la demandait
    modeles = [cameras["fichier"]] if cameras.get("fichier") else ["{nom}.png", "{nom}.jpg"]
    res = {}
    for nom in cameras["cameras"]:
        chemin = next((dossier / m.format(nom=nom) for m in modeles if (dossier / m.format(nom=nom)).is_file()),
                      dossier / modeles[0].format(nom=nom))
        if not chemin.is_file():
            sys.exit(f"PLANTÉ : photo introuvable {chemin}")
        res[nom] = chemin
    return res


def meubles_devant(photos: dict[str, Path], cache: Path) -> dict[str, list]:
    """Rectangles (pixels) des meubles de chaque photo, repérés par OWLv2 ; gardés dans `cache` (empreinte des photos)."""
    empreinte = hashlib.sha256(b"".join(p.read_bytes() for p in photos.values())).hexdigest()[:16]
    if cache.is_file():
        d = json.loads(cache.read_text(encoding="utf-8"))
        if d.get("empreinte") == empreinte:
            return d["boites"]
    from moteur import owlv2
    from moteur.pas_du_sol import NOMS, REQUETES
    modele = owlv2.charger()
    requetes = modele.textes(NOMS)
    boites = {}
    for nom, chemin in photos.items():
        rvb = cv2.cvtColor(lire_image(str(chemin)), cv2.COLOR_BGR2RGB)
        h, w = rvb.shape[:2]
        objets = owlv2.objets(modele.detecter(rvb, requetes), NOMS, seuil=SEUIL_MEUBLES, recouvrement_max=0.7)
        garde = [o["boite"] for o in objets
                 if (REQUETES[o["nom"]] not in ("autre", "tapis") or o["nom"] in GARDER)
                 and (o["boite"][2] - o["boite"][0]) * (o["boite"][3] - o["boite"][1]) < 0.5 * w * h]
        boites[nom] = garde
    cache.write_text(json.dumps({"empreinte": empreinte, "boites": boites}), encoding="utf-8")
    return boites


def mesurer_distances(logement: dict, photos: list[dict], sortie: Path) -> dict:
    """Distance de chaque côté mesurée sur les photos (distance_dehors) ; écrit distances-dehors.json et la planche
    distances-etages.jpg (étages trouvés dessinés : vert = retenu, orange = seul, écarté)."""
    mesure = distance_dehors.mesurer_logement(logement, photos)
    (sortie / "distances-dehors.json").write_text(json.dumps(
        {"version": distance_dehors.VERSION, "hauteur_etage_m": distance_dehors.HAUTEUR_ETAGE_M,
         "par_defaut_m": vue_dehors.DISTANCE_M, "cotes": mesure}, indent=1, ensure_ascii=False), encoding="utf-8")
    vignettes = []
    for ph in photos:
        ms = [m for r in mesure.values() for m in r["par_photo"].get(ph["nom"], [])]
        if ms:
            im = distance_dehors.dessiner(ph["image"], ms, ph["cam"])
            cv2.putText(im, ph["nom"], (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
            vignettes.append(cv2.resize(im, (603, int(im.shape[0] * 603 / im.shape[1]))))
    if vignettes:
        h = max(v.shape[0] for v in vignettes)
        vignettes = [np.pad(v, ((0, h - v.shape[0]), (0, 0), (0, 0))) for v in vignettes]
        if len(vignettes) % 2:
            vignettes.append(np.zeros_like(vignettes[0]))
        planche = np.vstack([np.hstack(vignettes[i:i + 2]) for i in range(0, len(vignettes), 2)])
        cv2.imencode(".jpg", cv2.cvtColor(planche, cv2.COLOR_RGB2BGR))[1].tofile(str(sortie / "distances-etages.jpg"))
    return mesure


def lire_vitrages(logement_json: Path, vitrages_json: Path | None = None) -> dict | None:
    """Le dessin des fenêtres lu sur les photos (moteur/vitrages.py) : le fichier donné, sinon « vitrages.json » rangé À CÔTÉ du
    logement (la chaîne l'y copie quand la lecture des photos en a un). None s'il n'y en a pas : ancien comportement."""
    chemin = Path(vitrages_json) if vitrages_json else Path(logement_json).with_name("vitrages.json")
    if not chemin.is_file():
        return None
    lecture = json.loads(chemin.read_text(encoding="utf-8"))
    defauts = dessin_des_fenetres.controler(lecture)
    if defauts:
        sys.exit(f"PLANTÉ : dessin des fenêtres à corriger ({chemin}) : " + " ; ".join(defauts))
    return lecture


def preparer(logement_json: Path, cameras_json: Path, sortie: Path, distance: float | None = None,
             par_les_fenetres: bool | None = None, vitrages_json: Path | None = None) -> list[dict]:
    """Fabrique les toiles et renvoie la liste des vues à poser dans Unreal ([] si aucune photo ne voit dehors)."""
    logement = json.loads(logement_json.read_text(encoding="utf-8"))
    cameras = json.loads(cameras_json.read_text(encoding="utf-8"))
    sortie.mkdir(parents=True, exist_ok=True)
    fichiers = _photos(cameras, cameras_json.parent)
    caches = meubles_devant(fichiers, sortie / "meubles-devant-fenetres.json")
    ouvertures = vue_dehors.ouvertures_vitrees(logement)
    # LE DESSIN DES FENÊTRES lu sur les photos (F2, 20/11/2026) : chaque photo ne peint la vue que par ses vitres nues ; un
    # vitrage dépoli ne montre qu'une lueur, comme un voilage
    lecture = lire_vitrages(logement_json, vitrages_json)
    depolies = dessin_des_fenetres.depolies(lecture)
    for o in ouvertures:
        if o["id"] in depolies:
            o["voilee"] = True
    murs = vue_dehors.murs_et_trous(logement)
    photos = []
    pour_mesure = []
    # ESSAI (22/12/2026, FLUX.2, décision de NT : l'IA repeint la vue en gardant le même immeuble) : un dossier de PHOTOS
    # REPEINTES (<nom>.png, même taille que la photo, la vue par la fenêtre refaite). Une photo repeinte voit dehors par tout le
    # vitrage de ses fenêtres (plus de montants, de rideau ni de garde-corps) ; les autres photos ne peignent plus ces fenêtres.
    dossier_ia = os.environ.get("ATELYA_VUE_PHOTOS_IA")
    repeintes = {n: Path(dossier_ia) / f"{n}.png" for n in fichiers} if dossier_ia else {}
    repeintes = {n: c for n, c in repeintes.items() if c.is_file()}
    fenetres_ia = set()
    for n in repeintes:
        c = cameras["cameras"][n]
        fenetres_ia |= {i for i, v in dessin_des_fenetres.d_une_photo(lecture, n, (c["largeur"], c["hauteur"])).items()
                        if v["vue"] == "oui"}

    def vitrages_de(nom, taille):
        lu = dessin_des_fenetres.d_une_photo(lecture, nom, taille)
        if not repeintes:
            return lu
        res = {}
        for i, v in lu.items():
            if nom in repeintes and v["vue"] == "oui":
                vide = np.zeros_like(v["vitrage"])
                # à l'intérieur du vitrage seulement, avec une marge : l'IA laisse parfois un bout de cadre sur son bord
                # (trait sombre vertical, essai 3 du 22/12)
                marge = max(3, int(round(0.012 * taille[0])))
                dedans = cv2.erode(v["vitrage"].astype(np.uint8), np.ones((2 * marge + 1, 2 * marge + 1), np.uint8))
                res[i] = {**v, "vitres": dedans.astype(v["vitrage"].dtype), "debout": vide, "couchees": vide, "garde_corps": vide}
            elif nom not in repeintes and i in fenetres_ia:
                res[i] = {**v, "vue": "non"}
            else:
                res[i] = v
        return res

    for nom, chemin in fichiers.items():
        c = cameras["cameras"][nom]
        rvb = cv2.cvtColor(lire_image(str(repeintes.get(nom, chemin))), cv2.COLOR_BGR2RGB)
        pour_mesure.append({"nom": nom, "image": rvb, "cam": camera_photo.camera_depuis_dict(c["camera"]),
                            "qualite": c.get("qualite", "bonne"), "caches": caches.get(nom, []),
                            "ecart_px": float(c.get("ecart_moyen_px", 3.0))})
        ph = vue_dehors.preparer_photo(rvb, camera_photo.camera_depuis_dict(c["camera"]), ouvertures, c.get("qualite", "bonne"),
                                       murs, caches.get(nom, []), ecart_px=float(c.get("ecart_moyen_px", 3.0)),
                                       balcons=logement.get("balcons"),
                                       vitrages=vitrages_de(nom, (rvb.shape[1], rvb.shape[0])))
        if ph is not None:
            ph["nom"] = nom
            photos.append(ph)
    if distance is None and os.environ.get("ATELYA_VUE_DISTANCES"):
        # ESSAI (22/12/2026) : distances imposées par côté, ex. {"facade-est": 10.0} (app-004 : la même fenêtre d'en face, vue
        # par deux photos, tombe au même endroit à 10 m ; à 15-18 m, la mesure, elle était peinte deux fois, 4 m l'une de l'autre)
        distance = json.loads(os.environ["ATELYA_VUE_DISTANCES"])
    distances, mesure, marches = distance, {}, None
    if distance is None:
        mesure = mesurer_distances(logement, pour_mesure, sortie)
        distances = {cote: m["distance_m"] for cote, m in mesure.items() if m["distance_m"] is not None}
        # un côté aux immeubles à plusieurs distances : décor qui SUIT LA RUE (une toile par distance, en biais entre deux)
        marches = {cote: m["marches"] for cote, m in mesure.items() if len(m.get("marches") or []) >= 2}
    vues, bilan, apercus = [], [], []
    toiles = vue_dehors.facades(logement, distances, marches)
    immeubles = [t for t in toiles if t["genre"] == "immeubles"]
    rues = {r["id"]: r for r in vue_dehors.rues(toiles)}

    def ecrire(plan, res, f):
        png = sortie / f"toile-{plan['id']}.png"
        cv2.imencode(".png", cv2.cvtColor(res["rvba"], cv2.COLOR_RGBA2BGRA))[1].tofile(str(png))
        vues.append({**vue_dehors.vers_unreal(plan), "id": plan["id"], "image": png.as_posix(), "force": vue_dehors.FORCE_TOILE})
        bilan.append({"cote": plan["id"], "distance_m": plan["distance"],
                      "distance": ("imposée" if distance is not None
                                   else mesure.get(f["cote"], {}).get("statut", "non_mesuree")),
                      "fenetres": plan["fenetres"], "part_couverte": res["couverte"], "photos": res["parts"]})
        a = res["rvba"][..., 3:4] / 255.0
        apercus.append((res["rvba"][..., :3] * a + np.array([60, 60, 60]) * (1 - a)).astype(np.uint8))

    couleurs, faits = {}, {}
    communes, par_fenetre = [], []
    # ce qu'une photo voit à travers un VOILAGE n'est pas le dehors : cela ne peint pas la toile commune
    claires = vue_dehors.sans_fenetres_voilees(photos, ouvertures)
    for f in immeubles:
        # une photo ne peint pas sur une toile ce qui est caché derrière une autre toile du même côté (décor qui suit la rue)
        ecrans = [g for g in immeubles if g["cote"] == f["cote"] and g is not f]
        r = vue_dehors.composer(f, claires, ecrans=ecrans)
        faits[f["id"]] = r
        communes.append((f, {"rvba": r["rvba"], "_gagnant": r["_gagnant"], "_noms": r["_noms"]}))
        if r["couverte"] > 0:
            couleurs[f["id"]] = np.median(r["_couleur"][r["_vu"]], axis=0)
    # la RUE au pied des immeubles d'en face : sol au niveau de la rue, UNIE (les photos ne voient pas la chaussée ; ce qu'elles
    # montrent sous les fenêtres est le sol des BALCONS, qui collé sur la rue y faisait des plaques beiges, 13/11/2026), d'UNE
    # seule couleur par côté (moyenne des pieds des toiles vues, pondérée par leur part vue) : avec un décor qui suit la rue,
    # une couleur par toile faisait des coins de teintes différentes
    rue_cote, couverture = {}, []
    for cote in {f["cote"] for f in immeubles}:
        cs = [(vue_dehors.couleur_de_la_rue(f, faits[f["id"]]), faits[f["id"]]["couverte"] * f["longueur_u"])
              for f in immeubles if f["cote"] == cote and faits[f["id"]]["couverte"] > 0]
        if cs:
            rue_cote[cote] = (np.sum([c * w for c, w in cs], axis=0) / sum(w for _, w in cs)).astype(np.float32)
    for f in immeubles:
        r = faits[f["id"]]
        if f["cote"] not in rue_cote:
            continue
        if r["couverte"] <= 0:
            # une toile qu'aucune photo ne voit : couleur unie de ses voisines (sinon un trou dans la rue)
            voisines = [couleurs[g["id"]] for g in immeubles if g["cote"] == f["cote"] and g["id"] in couleurs]
            r = vue_dehors.composer(f, [], defaut=np.median(voisines, axis=0))
        else:
            # ce qui est SOUS la vue (jamais photographié) : gardé en petit pour que la caméra du film l'évite
            sous = vue_dehors.sous_la_vue(r, f)
            png = sortie / f"sous-la-vue-{f['id']}.png"
            petit = cv2.resize(sous.astype(np.uint8) * 255, (max(1, sous.shape[1] // 8), max(1, sous.shape[0] // 8)),
                               interpolation=cv2.INTER_AREA)
            cv2.imencode(".png", petit)[1].tofile(str(png))
            couverture.append({"id": f["id"], "n": [float(x) for x in f["n"]], "decalage": float(f["decalage"]),
                               "origine": [float(x) for x in f["origine"]], "axe_u": [float(x) for x in f["axe_u"]],
                               "longueur_u": float(f["longueur_u"]), "longueur_v": float(f["longueur_v"]),
                               "sous_la_vue": png.as_posix()})
            r = vue_dehors.fondre_le_bas(r, f, rue_cote[f["cote"]])
        rue = rues[f["id"].replace("facade-", "rue-")]
        ecrire(f, r, f)
        if rue["longueur_u"] > 0.1 and rue["longueur_v"] > 0.1:  # deux côtés qui se coupent peuvent ne laisser aucune rue
            ecrire(rue, vue_dehors.composer(rue, [], defaut=rue_cote[f["cote"]]), f)
    # UNE VUE PAR FENÊTRE : chaque fenêtre a ses toiles, peintes par les seules photos qui regardent à travers elle, posées
    # devant la toile commune et visibles seulement à travers elle (vue_dehors, « une vue par fenêtre », 18/11/2026)
    if par_les_fenetres is None:
        par_les_fenetres = vue_dehors.VUE_PAR_FENETRE
    if par_les_fenetres:
        for o in ouvertures:
            siennes = vue_dehors.photos_de_la_fenetre(photos, o["id"])
            if siennes and o.get("voilee"):
                # derrière un voilage (ou un vitrage dépoli) : seulement la LUEUR, d'une seule couleur, sur un rectangle posé juste
                # dehors (elle remplit la vitre même vue de biais)
                res = vue_dehors.lueur_des_photos(siennes)
                if res is not None:
                    toile = vue_dehors.toile_de_lueur(o)
                    ident = f"lueur-par-{vue_dehors.nom_de_fichier(o['id'])}"
                    png = sortie / f"toile-{ident}.png"
                    cv2.imencode(".png", cv2.cvtColor(res["rvba"], cv2.COLOR_RGBA2BGRA))[1].tofile(str(png))
                    vues.append({**vue_dehors.vers_unreal(toile), "id": ident, "image": png.as_posix(),
                                 "force": vue_dehors.FORCE_TOILE, "fenetre": vue_dehors.fenetre_vers_unreal(o), "priorite": 1})
                    bilan.append({"cote": ident, "distance_m": toile["distance"], "fenetre": o["id"], "voilee": True,
                                  "taille_m": [round(toile["longueur_u"], 2), round(toile["longueur_v"], 2)],
                                  "photos": res["parts"], "lueur": res["couleur"]})
                    par_fenetre.append((toile, res, o["id"]))
                continue
            for f in immeubles if siennes else []:
                if o["id"] not in f["fenetres"]:
                    continue
                ecrans = [g for g in immeubles if g["cote"] == f["cote"] and g is not f]
                # distance du dehors non mesurée de ce côté : deux photos ne se recollent pas, celle qui voit le mieux peint seule
                mesuree = distance is not None or mesure.get(f["cote"], {}).get("statut") == "mesuree"
                siennes_ici = siennes if mesuree else vue_dehors.photo_principale(siennes)
                image = vue_dehors.composer(f, siennes_ici, remplir=False, ecrans=ecrans,
                                            prolonge=vue_dehors.PROLONGE_FENETRE * f["distance"])
                rogne = vue_dehors.rogner(f, image)
                if rogne is None:
                    continue
                toile, res = rogne
                ident = f"{f['id']}-par-{vue_dehors.nom_de_fichier(o['id'])}"
                png = sortie / f"toile-{ident}.png"
                cv2.imencode(".png", cv2.cvtColor(res["rvba"], cv2.COLOR_RGBA2BGRA))[1].tofile(str(png))
                vues.append({**vue_dehors.vers_unreal(toile), "id": ident, "image": png.as_posix(),
                             "force": vue_dehors.FORCE_TOILE, "fenetre": vue_dehors.fenetre_vers_unreal(o), "priorite": 1})
                bilan.append({"cote": ident, "distance_m": f["distance"], "fenetre": o["id"], "voilee": False,
                              "taille_m": [round(toile["longueur_u"], 2), round(toile["longueur_v"], 2)],
                              "photos": res["parts"]})
                par_fenetre.append((toile, res, o["id"]))
    # le juge : depuis la place de chaque photo, quelle photo a peint ce que le film montre (avant = la toile commune seule)
    qui = {ph["nom"]: {"avant": vue_dehors.qui_peint(ph, communes),
                       "apres": vue_dehors.qui_peint(ph, communes, par_fenetre)} for ph in photos}
    (sortie / "vues-dehors.json").write_text(json.dumps({"vues": vues, "bilan": bilan, "couverture": couverture,
                                                          "niveau_rue_m": vue_dehors.Z_BAS_M,
                                                          "photos_utilisees": [p["nom"] for p in photos],
                                                          "une_vue_par_fenetre": bool(par_les_fenetres), "qui_peint": qui,
                                                          "dessin_des_fenetres": ({p["nom"]: p.get("lues", []) for p in photos}
                                                                                  if lecture else None)},
                                                         indent=1, ensure_ascii=False), encoding="utf-8")
    if apercus:
        h = 600
        planche = np.hstack([cv2.resize(x, (max(1, int(x.shape[1] * h / x.shape[0])), h)) for x in apercus])
        cv2.imencode(".jpg", cv2.cvtColor(planche, cv2.COLOR_RGB2BGR))[1].tofile(str(sortie / "toiles.jpg"))
    return vues


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("logement")
    p.add_argument("cameras")
    p.add_argument("sortie")
    p.add_argument("--distance", type=float, default=None, help="impose la distance des immeubles d'en face partout (défaut : mesurée sur les photos, "
                   f"{vue_dehors.DISTANCE_M} m pour un côté non mesuré)")
    a = p.parse_args()
    vues = preparer(Path(a.logement), Path(a.cameras), Path(a.sortie), a.distance)
    bilan = json.loads((Path(a.sortie) / "vues-dehors.json").read_text(encoding="utf-8"))["bilan"]
    for b in bilan:
        if "fenetre" in b:  # la toile d'une fenêtre
            print(f"{b['cote']} : {b['distance_m']} m, fenêtre {b['fenetre']}" + (", voilée (lueur unie)" if b.get("voilee") else "")
                  + f", photos {b['photos']}")
        else:
            print(f"{b['cote']} : {b['distance_m']} m ({b['distance']}), fenêtres {b['fenetres']}, couverte {b['part_couverte']}, photos {b['photos']}")
    print(f"{len(vues)} toile(s) dans {a.sortie}")


if __name__ == "__main__":
    main()
