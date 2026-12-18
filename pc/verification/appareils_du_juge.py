r"""LES APPAREILS D'OÙ LE JUGE REGARDE (14/12/2026, juge 0.8.5 ; chantier 59).

    python pc/verification/appareils_du_juge.py <essai> [logements]        (depuis la racine du dépôt)
    python pc/verification/appareils_du_juge.py <essai> --endroits [logements]   (seulement les places pointées, ajoutées)
    python pc/verification/appareils_du_juge.py <essai> app-002:photo-13 …      (seulement des photos reprises à l'écran)

Pourquoi : depuis le juge 0.8.4, la maquette est rendue et notée depuis les appareils que NT a réglés à l'écran de
vérification (..\atelya\appareils-verifies\<logement>\pieces-des-photos.json). Réglés à l'œil, ils tombent souvent à 10-35 px
des murs, du plafond et des fenêtres de la photo (mesuré le 14/12 : app-004 photo 11, 36,9 px) : le juge compare alors la
photo à une vue un peu décalée. Affinés par Atelya en partant d'eux, ils tombent à 3-6 px.

Ce que fait l'outil : chaque appareil réglé par NT est affiné par Atelya (moteur.affiner_appareils, mêmes lignes du plafond et du
sol, mêmes caches, même zoom du lot et mêmes fenêtres lues qu'à la chaîne) SANS QUITTER SA PLACE (40 cm et 15° au plus :
moteur.affiner_appareils.hors_du_point), et n'est gardé que s'il colle à la photo (moteur.affiner_appareils.accepte) ET
qu'aucune famille de repères (plafond, sol, fenêtres lues) n'en recule (RECUL_PX) ; sinon l'appareil réglé reste tel quel. Le résultat est écrit dans ..\atelya\appareils-verifies\<logement>\appareils-du-juge.json,
au format des « appareils » de l'écran ; outils/atelya/note_d_ensemble.py le lit (moteur.photos_verification.appareils_du_juge).

LES PLACES SEULEMENT POINTÉES (15/12/2026, juge 0.8.6). Pour deux photos d'app-002 (08, la cuisine ; 13, la salle de bains),
NT a pointé à l'écran la place du photographe et son regard (« endroits ») sans régler l'appareil entier : le juge les
regardait depuis l'appareil d'Atelya, à 0,6 et 1 m de là, au fond de la pièce (photo 13 : le battant de la porte, au bord de
l'image, ne pouvait pas y être). L'appareil d'Atelya est donc REMIS À LA PLACE POINTÉE (x, y, cap de NT ; hauteur, inclinaison
et zoom d'Atelya), affiné de la même façon sans quitter cette place, et la pose fine gardée aux mêmes conditions ; sinon la
place pointée telle quelle. --endroits : ne calcule que ces photos-là et les AJOUTE au fichier figé (les autres poses ne sont
pas refaites).

CALCULÉ UNE FOIS, PUIS FIGÉ : le juge ne doit pas changer de point de vue selon la maquette qu'il juge. Les lignes viennent de
la PHOTO ; les murs et les fenêtres, du logement de l'essai donné (la maquette de référence). Ne le refaire que si NT règle de
nouveau des appareils à l'écran, ou si le plan change ; et alors renoter la référence (changer le juge = renoter).

LES PHOTOS REPRISES (16/12/2026, juge 0.8.7) : quand NT reprend quelques appareils à l'écran
(pc/verification/reprendre_des_appareils.py), seules ces photos sont recalculées (« logement:photo ») ; leur ancienne pose
est remplacée, celles des autres photos restent telles quelles.
"""
from __future__ import annotations

import copy
import json
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PC = RACINE.parent / "atelya"
SEMAINE = PC / "b2" / "semaine"
VERIFIES = PC / "appareils-verifies"
LOGEMENTS = ("app-001", "app-002", "app-004", "app-005", "app-006")
# Une pose fine n'est gardée que si AUCUNE famille de repères (lignes du plafond, du sol, fenêtres lues) ne s'en éloigne de plus
# de ce nombre de pixels (photo de ~1200 px de large). Mesuré le 14/12/2026 : sans cette règle, six appareils se calaient sur
# une famille au prix d'une autre (app-005 photo 07 : fenêtres lues 23 → 10 px, mais sol 4 → 12 px, et le mur vert décalé
# de 130 px sur l'image) : un compromis entre des repères qui se contredisent n'est pas une meilleure place que celle de NT.
RECUL_PX = 3.0


def sans_recul(ecart: dict | None) -> bool:
    """La pose fine rapproche-t-elle toutes les familles de repères, ou du moins n'en éloigne-t-elle aucune de plus de
    RECUL_PX ? ecart : {famille: [avant, après]} en pixels (champ « affine » → « ecart » de moteur.affiner_appareils)."""
    return all(apres - avant <= RECUL_PX for avant, apres in (ecart or {}).values())


def pose_fine(camera: dict, comment: str, largeur: int, ecart: dict | None) -> dict:
    """L'appareil affiné, au format des « appareils » de l'écran (pixels d'une image de `largeur` px)."""
    a = {k: round(float(camera[k]), 3) for k in ("x", "y", "z", "cap", "tangage", "f", "u0", "v0")}
    a["largeur"] = int(largeur)
    a["comment"] = comment
    if ecart:
        a["ecart"] = ecart
    return a


def un_logement(essai: Path, L: str, reseau, owl, endroits_seuls: bool = False, seules: set | None = None) -> dict | None:
    import cv2

    from moteur import affiner_appareils as aa
    from moteur import caler_photos as cp
    from moteur import fuites
    from moteur import photos_verification as pv
    from moteur.images import lire_image

    verifies_f = VERIFIES / L / "pieces-des-photos.json"
    d = essai / L
    if not verifies_f.is_file() or not (d / "logement-depart.json").is_file() or not (d / "cameras-photos-affinees.json").is_file():
        print(f"{L} : pas d'appareils réglés à l'écran, ou pas dans cet essai : passé", flush=True)
        return None
    logement = json.loads((d / "logement-depart.json").read_text(encoding="utf-8"))
    logement = logement.get("logement", logement)
    fiche = json.loads((d / "cameras-photos-affinees.json").read_text(encoding="utf-8"))
    verifies = json.loads(verifies_f.read_text(encoding="utf-8"))
    regles = copy.deepcopy(fiche)
    retenus = [] if endroits_seuls else pv.vue_depuis_les_appareils_verifies(regles, verifies, logement)
    pointes = {n: v for n, v in (verifies.get("endroits") or {}).items() if n not in (verifies.get("appareils") or {})}
    if seules is not None:  # (16/12/2026) seulement les photos reprises à l'écran
        retenus = [n for n in retenus if n in seules]
        pointes = {n: v for n, v in pointes.items() if n in seules}
    lecture = json.loads((d / "vitrages.json").read_text(encoding="utf-8")) if (d / "vitrages.json").is_file() else {}
    lus = {n: aa.reperes_lus(logement, f) for n, f in (lecture.get("photos") or {}).items()}
    dossier, modele = RACINE / str(fiche.get("photos") or ""), fiche.get("fichier", "{nom}.png")
    photos = {}
    for bloc in ("cameras", "a_verifier", "incertaines"):
        for n in fiche.get(bloc) or {}:
            image = lire_image(dossier / modele.format(nom=n))
            if image is not None:
                photos[n] = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    zoom = fuites.zoom_du_lot({n: {**fuites.mesurer(rgb), "largeur": rgb.shape[1]} for n, rgb in photos.items()})
    cameras = {}
    for n in retenus:
        r = regles["cameras"].get(n)
        if r is None or n not in photos:
            continue
        c = r["camera"]
        # la pièce où se tient l'appareil (pas celle qu'il montre) ; la place et le sens réglés tiennent l'affinage
        cameras[n] = {"camera": dict(c), "piece": r.get("piece_de_l_appareil") or r.get("piece"),
                      "pointe": [float(c["x"]), float(c["y"]), float(c["cap"])]}
    places = {}  # (juge 0.8.6) les places seulement pointées : l'appareil d'Atelya remis à la place et au regard pointés
    for n, (x, y, cap) in sorted(pointes.items()):
        r = next((fiche.get(b, {}).get(n) for b in ("cameras", "a_verifier", "incertaines") if n in (fiche.get(b) or {})), None)
        if r is None or n not in photos:
            continue
        c = {**r["camera"], "x": float(x), "y": float(y), "cap": float(cap)}
        places[n] = pose_fine(c, "place pointée", photos[n].shape[1], None)
        dedans = [p["id"] for p in logement.get("pieces", []) if len(p.get("contour", [])) >= 3 and pv._dans((x, y), p["contour"])]
        cameras[n] = {"camera": dict(c), "piece": dedans[0] if dedans else r.get("piece"), "pointe": [float(x), float(y), float(cap)]}
    mesures = {n: cp.mesurer(reseau, photos[n]) for n in cameras}
    bilan = aa.affiner_les_appareils(logement, photos, cameras, mesures, owl=owl, zoom_du_lot=zoom, lus=lus,
                                     journal=lambda *t: print(*t, flush=True))
    fins, laisses = {}, {}
    for n, comment in sorted(bilan.items()):
        ecart = cameras[n].get("affine", {}).get("ecart")
        if comment == "depart" or not sans_recul(ecart):
            laisses[n] = {"pourquoi": "ne colle pas à la photo" if comment == "depart" else "une famille de repères recule",
                          "ecart": ecart}
            if n in places:  # une place seulement pointée : le juge regarde de là, telle quelle
                fins[n] = {**places[n], "ecart": ecart}
            continue
        fins[n] = pose_fine(cameras[n]["camera"], comment, photos[n].shape[1], ecart)
    return {"juge": "0.8.6" if pointes else "0.8.5", "calcule_sur": essai.name, "le": time.strftime("%d/%m/%Y %H:%M"),
            "pourquoi": "appareils réglés à l'écran, affinés par Atelya sans quitter leur place (40 cm, 15°), gardés s'ils "
                        "collent à la photo sans qu'aucune famille de repères ne recule ; les autres restent tels que réglés. "
                        "Figé : ne pas refaire sans renoter la référence.",
            "appareils": fins, "laisses_tels_que_regles": laisses}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    essai = Path(sys.argv[1]) if Path(sys.argv[1]).is_dir() else SEMAINE / sys.argv[1]
    if not essai.is_dir():
        print(f"PLANTÉ : essai introuvable : {essai}", flush=True)
        return 2
    endroits_seuls = "--endroits" in sys.argv[2:]
    args = [x for x in sys.argv[2:] if x != "--endroits"]
    reprises: dict[str, set] = {}  # « app-002:photo-13 » : seulement ces photos, remises dans le fichier figé
    for x in args:
        if ":" in x:
            reprises.setdefault(x.split(":")[0], set()).add(x.split(":", 1)[1])
    logements = list(reprises) or args or list(LOGEMENTS)
    import torch

    from moteur import moge
    from moteur.pas_du_sol import charger as charger_pds

    appareil = "cuda" if torch.cuda.is_available() else "cpu"
    reseau = moge.charger(appareil)
    owl = charger_pds(appareil, avec_dino=False).owl
    from moteur.note_d_ensemble import VERSION as JUGE

    for L in logements:
        print(f"{L} :", flush=True)
        r = un_logement(essai, L, reseau, owl, endroits_seuls, reprises.get(L))
        if r is None:
            continue
        sortie = VERIFIES / L / "appareils-du-juge.json"
        if L in reprises:  # (16/12/2026, juge 0.8.7 ; la version du juge en cours depuis le 18/12) les photos reprises à l'écran remplacent leur ancienne pose, les autres restent
            ancien = json.loads(sortie.read_text(encoding="utf-8")) if sortie.is_file() else {"appareils": {}, "laisses_tels_que_regles": {}}
            for bloc in ("appareils", "laisses_tels_que_regles"):
                ancien[bloc] = {n: v for n, v in (ancien.get(bloc) or {}).items() if n not in reprises[L]}
                ancien[bloc].update(r[bloc])
            if "places_pointees" in ancien:  # une place pointée devenue un appareil réglé n'en est plus une
                ancien["places_pointees"]["photos"] = [n for n in ancien["places_pointees"].get("photos", []) if n not in reprises[L]]
            ancien.setdefault("reprises", []).append({"le": r["le"], "calcule_sur": r["calcule_sur"], "juge": JUGE,
                                                     "photos": sorted(reprises[L])})
            ancien["juge"] = JUGE
            r = ancien
        elif endroits_seuls:  # ajoutées au fichier figé, sans refaire les autres poses
            if not r["appareils"] and not r["laisses_tels_que_regles"]:
                print(f"{L} : aucune place seulement pointée", flush=True)
                continue
            ancien = json.loads(sortie.read_text(encoding="utf-8")) if sortie.is_file() else {"appareils": {}, "laisses_tels_que_regles": {}}
            ancien["appareils"] = {**ancien.get("appareils", {}), **r["appareils"]}
            ancien["laisses_tels_que_regles"] = {**ancien.get("laisses_tels_que_regles", {}), **r["laisses_tels_que_regles"]}
            ancien["places_pointees"] = {"calcule_sur": r["calcule_sur"], "le": r["le"], "juge": "0.8.6",
                                         "photos": sorted(r["appareils"])}
            r = ancien
        sortie.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{L} : {len(r['appareils'])} appareil(s) dans leur pose fine, {len(r['laisses_tels_que_regles'])} laissé(s) tel(s) "
              f"que réglé(s) → {sortie}", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"PLANTÉ : {type(e).__name__} : {e}", flush=True)
        raise
