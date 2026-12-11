r"""LA COULEUR DES SOLS RÉGLÉE À L'IMAGE, DANS BLENDER (7/12/2026) : étape de la chaîne, juste après « sols ».

    ..\atelya\.venv\Scripts\python.exe outils\atelya\regler_sols.py <fiche des photos> <logement-sols.json> <lecture.json> <dossier de travail>
        [--tours 3] [--echantillons 32] [--taille 50]

Pourquoi et comment : moteur/calibrage_sols.py. La lecture des photos dit la couleur de chaque sol ; la maquette VIDE est
rendue en petit depuis la place de chaque photo ; la teinte de chaque parquet est corrigée jusqu'à ce que son image ait la
couleur lue. Le logement est récrit avec les teintes réglées ; le détail de chaque tour va dans <dossier de travail>\reglage-sols.json.
Sans couleur lue (ancienne lecture), rien ne change.
LE BLANC DES MURS (10/12/2026, moteur/blanc_vise.py) : dans les mêmes images, les murs blancs sont comparés à ceux des photos,
aux mêmes points ; la clarté et la teinte des murs visées par la maquette sont corrigées après les 2 premiers tours, et celle du dernier
tour est écrite dans la fiche des photos (« blanc_vise »), que suivent ensuite toutes les images de la maquette.
LES MURS PEINTS (11/12/2026, moteur/couleur_des_murs.py) : dans les mêmes images, chaque mur peint est comparé à sa couleur
mesurée sur la photo (`couleur_mesuree` du pan), prise à côté des murs blancs de la maquette ; sa peinture est corrigée d'un
tour à l'autre jusqu'à ce que l'image la montre.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "atelya"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import blanc_vise as bv  # noqa: E402
from moteur import calibrage_sols as cs  # noqa: E402
from moteur import couleur_des_murs as cm  # noqa: E402
from moteur.camera_photo import camera_depuis_dict  # noqa: E402
from moteur.images import lire_image  # noqa: E402

lire = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
TOLERANCE_BLANC = 0.03  # le blanc des murs n'est plus corrigé quand il s'écarte de moins que cela des photos
TOURS_DU_BLANC = 2  # le blanc des murs se corrige après les 2 premiers tours, puis reste fixe : la couleur des sols gardée
                    # est mesurée sous CE blanc (essai n54 : sols choisis sous un autre blanc que le final, recul des sols)
ecran = lambda lin: [int(round(255 * float(v))) for v in np.where(np.asarray(lin) <= 0.0031308, np.asarray(lin) * 12.92,
                                                                   1.055 * np.clip(lin, 0, 1) ** (1 / 2.4) - 0.055)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("fiche", type=Path)
    ap.add_argument("logement", type=Path)
    ap.add_argument("lecture", type=Path)
    ap.add_argument("travail", type=Path)
    ap.add_argument("--tours", type=int, default=4)
    ap.add_argument("--echantillons", type=int, default=32)
    ap.add_argument("--taille", type=int, default=50, help="taille des images de réglage, en % de la photo")
    a = ap.parse_args()
    from note_d_ensemble import maquette_et_vues

    brut = lire(a.logement)
    logement = brut.get("logement", brut)
    releve = lire(a.fiche)
    releve.pop("blanc_vise", None)  # le blanc des murs se règle de nouveau, depuis le blanc par défaut
    groupes = cs.parquets(logement)
    cibles = cs.cibles_par_parquet(groupes, cs.cibles(lire(a.lecture), releve, logement))
    murs = cm.pans_peints(logement)  # les murs peints dont la couleur a été mesurée sur une photo
    if not cibles and not murs:
        print("aucune couleur de sol dans la lecture des photos, aucun mur peint : rien à régler")
        return 0
    from moteur.eclairages import AMBIANCES
    clarte_defaut = next(x["clarte_murs"] for x in AMBIANCES if x["id"] == "jour_voile")
    vise = {"clarte_murs": clarte_defaut, "teinte_visee": [1.0, 1.0, 1.0]}
    blancs = []  # (écart aux photos, blanc visé) de chaque tour
    avant = None  # (blanc visé, rapports des vues) du tour d'avant : de combien l'image suit une correction
    pieces = {p["id"]: p for p in logement.get("pieces", [])}
    dossier_photos, modele = RACINE / str(releve.get("photos") or ""), releve.get("fichier", "{nom}.png")
    depart = {cle: np.asarray(groupes[cle][0].get("teinte") or [1.0, 1.0, 1.0], float) for cle in cibles}
    courant = {cle: t.copy() for cle, t in depart.items()}
    essais: dict[str, list] = {cle: [] for cle in cibles}
    histoire: dict[str, list] = {cle: [] for cle in cibles}  # (teinte, couleur vue) de chaque tour mesuré
    nom_de = {cle: f"{groupes[cle][0].get('matiere')} ({cs.famille_du_sol(groupes[cle][0])}, {len(groupes[cle])} sol(s))" for cle in cibles}
    depart_m = {cle: cm.mesuree(pans) for cle, pans in murs.items()}  # la peinture de départ : la couleur mesurée
    courant_m = {cle: p.copy() for cle, p in depart_m.items()}
    essais_m: dict[str, list] = {cle: [] for cle in murs}
    histoire_m: dict[str, list] = {cle: [] for cle in murs}  # (peinture, couleur vue) de chaque tour mesuré
    a.travail.mkdir(parents=True, exist_ok=True)
    vide_f = a.fiche.parent / "logement-reglage-sols.json"  # à côté de la fiche des photos : la vue par les fenêtres s'y fabrique
    for tour in range(max(1, a.tours)):
        debut = time.time()
        for cle in cibles:
            cs.poser(groupes[cle], courant[cle])
        for cle in murs:
            cm.poser(murs[cle], courant_m[cle])
        vide = {**logement, "meubles": []}
        vide_f.write_text(json.dumps(vide, ensure_ascii=False), encoding="utf-8")
        vise_du_tour = dict(vise)
        rendu = maquette_et_vues(vide_f, vide, {**releve, "blanc_vise": vise}, a.travail, a.echantillons, a.taille)
        if rendu is None:
            print("PLANTÉ : la maquette de réglage n'a pas pu être construite (voir " + str(a.travail / "construction.log") + ")")
            return 1
        libre, images = rendu
        reglages_f = a.travail / "rendus" / "reglages-des-vues.json"
        reglages = lire(reglages_f) if reglages_f.is_file() else {}
        vues, rapports, vues_m, blancs_m = [], [], [], []
        for f in images:
            nom = f.stem.removeprefix("vue-")
            c = libre["cameras"].get(nom)
            image = lire_image(f)
            if c is None or image is None:
                continue
            if c.get("piece") in pieces and (reglages.get(nom) or {}).get("exposition", 0.0) < cs.EXPOSITION_AU_BOUT:
                # les murs peints se lisent sur TOUTES les images assez claires, même sans mur blanc (une salle d'eau toute en
                # couleur) : c'est l'image que la maquette montrera, c'est elle qui doit avoir la couleur de la photo
                cam_i = list(camera_depuis_dict(c["camera"]))
                s_i = image.shape[1] / float(c.get("largeur") or image.shape[1])
                vues_m.append({"piece": c["piece"], "cam": cam_i[:5] + [cam_i[5] * s_i, cam_i[6] * s_i, cam_i[7] * s_i],
                               "image": image[:, :, 2::-1]})
            part = (reglages.get(nom) or {}).get("part_de_blanc")
            if part is not None and part < cs.BLANC_SUR:  # trop peu de blanc : exposition et balance de cette image pas sûres
                if tour == 0:
                    print(f"   {nom} : image non utilisée (du blanc sur {100 * part:.0f} % seulement)", flush=True)
                continue
            if (reglages.get(nom) or {}).get("exposition", 0.0) >= cs.EXPOSITION_AU_BOUT:  # image restée trop sombre
                if tour == 0:
                    print(f"   {nom} : image non utilisée (trop sombre : l'exposition est au bout de sa course)", flush=True)
                continue
            vues.append((camera_depuis_dict(c["camera"]), int(c["largeur"]), int(c["hauteur"]), image[:, :, 2::-1]))
            photo = lire_image(dossier_photos / modele.format(nom=nom)) if c.get("piece") in pieces else None
            if photo is not None:  # le blanc des murs, aux mêmes points sur la photo et sur l'image de la maquette
                cam_p = list(camera_depuis_dict(c["camera"]))
                if c.get("largeur") and photo.shape[1] != c["largeur"]:
                    s = photo.shape[1] / c["largeur"]
                    cam_p = cam_p[:5] + [cam_p[5] * s, cam_p[6] * s, cam_p[7] * s]
                s = image.shape[1] / photo.shape[1]
                cam_r = cam_p[:5] + [cam_p[5] * s, cam_p[6] * s, cam_p[7] * s]
                r = bv.rapports_d_une_vue(photo[:, :, 2::-1], image[:, :, 2::-1], cam_p, cam_r, logement, pieces[c["piece"]])
                if r is not None:
                    rapports.append(r)
                    blancs_m.append((c["piece"], r["blanc_rendu"]))
        blancs.append((bv.ecart(rapports), dict(vise)))
        print(f"   tour {tour + 1}, blanc des murs : clarté visée {vise['clarte_murs']:.3f}, teinte {vise['teinte_visee']}, "
              f"écart aux photos {100 * blancs[-1][0]:.0f} % ({len(rapports)} vue(s))", flush=True)
        suivant = bv.corriger(vise, rapports, clarte_defaut, avant)
        avant = (dict(vise), rapports)
        mesures = cs.mesurer(logement, vues, groupes)
        encore = False
        for cle, cible in cibles.items():
            m = mesures.get(cle)
            if m is None:
                continue
            e = cs.ecart(m["couleur"], cible)
            essais[cle].append({"tour": tour + 1, "teinte": [round(float(v), 3) for v in courant[cle]], "vu": ecran(m["couleur"]),
                                "vise": ecran(cible), "ecart": round(e, 3), "points": m["points"], "vues": m["vues"],
                                "blanc": vise_du_tour})
            print(f"   tour {tour + 1}, {nom_de[cle]} : vu {ecran(m['couleur'])}, visé {ecran(cible)}, écart {100 * e:.0f} %", flush=True)
            histoire[cle].append((courant[cle].copy(), np.asarray(m["couleur"], float)))
            if e > cs.TOLERANCE and tour + 1 < a.tours:
                gain = cs.gain_mesure(*histoire[cle][-2], *histoire[cle][-1]) if len(histoire[cle]) > 1 else cs.GAIN
                courant[cle] = cs.corriger(courant[cle], depart[cle], m["couleur"], cible, gain)
                encore = True
        for cle, m in cm.mesurer(logement, vues_m, murs).items():
            blanc_image = cm.blanc_de_l_image(blancs_m, cm.piece_de(cle))
            if blanc_image is None:  # aucun mur blanc lu sur les images de ce tour : pas de repère, ce mur attend
                continue
            vise_mur = cm.cible(murs[cle], blanc_image)  # sa couleur mesurée, à côté du blanc des images de ce tour
            e = cm.ecart(m["couleur"], vise_mur)
            essais_m[cle].append({"tour": tour + 1, "peinture": cm.ecran(courant_m[cle]), "vu": cm.ecran(m["couleur"]),
                                  "vise": cm.ecran(vise_mur), "ecart": round(e, 3), "points": m["points"], "vues": m["vues"],
                                  "blanc": vise_du_tour})
            print(f"   tour {tour + 1}, mur peint {cle} : peinture {cm.ecran(courant_m[cle])}, vu {cm.ecran(m['couleur'])}, "
                  f"visé {cm.ecran(vise_mur)}, écart {100 * e:.0f} %", flush=True)
            histoire_m[cle].append((courant_m[cle].copy(), np.asarray(m["couleur"], float)))
            if e > cm.TOLERANCE and tour + 1 < a.tours:
                gain = cm.gain_mesure(*histoire_m[cle][-2], *histoire_m[cle][-1]) if len(histoire_m[cle]) > 1 else cm.GAIN
                courant_m[cle] = cm.corriger(courant_m[cle], depart_m[cle], m["couleur"], vise_mur, gain)
                encore = True
        print(f"   tour {tour + 1} : {len(vues)} vue(s) en {time.time() - debut:.0f} s", flush=True)
        if suivant is not None and tour + 1 < min(a.tours, TOURS_DU_BLANC + 1) and bv.ecart(rapports) > TOLERANCE_BLANC:
            vise, encore = suivant, True
            histoire = {cle: [] for cle in cibles}  # sous un autre blanc, l'élan mesuré des sols ne vaut plus (n55 : rebond)
            histoire_m = {cle: [] for cle in murs}
        if not encore:
            break
    regles = 0
    for cle in cibles:
        if not essais[cle]:
            cs.poser(groupes[cle], depart[cle])  # jamais vu dans les images : la teinte de départ, telle quelle
            print(f"   {nom_de[cle]} : pas assez vu dans les images, teinte inchangée")
            continue
        sous_ce_blanc = [t for t in essais[cle] if t["blanc"] == vise_du_tour] or essais[cle]  # mesurées sous le blanc final
        meilleur = min(sous_ce_blanc, key=lambda t: t["ecart"])  # une teinte MESURÉE, la plus proche de la cible
        cs.poser(groupes[cle], meilleur["teinte"],
                 f"couleur réglée à l'image d'après la lecture (visé {meilleur['vise']}, vu {meilleur['vu']} au tour {meilleur['tour']})")
        regles += 1
    regles_m = 0
    for cle, pans in murs.items():
        if not essais_m[cle]:
            cm.poser(pans, depart_m[cle])  # jamais assez vu dans les images : la couleur mesurée, telle quelle
            print(f"   mur peint {cle} : pas assez vu dans les images, peinture = couleur mesurée")
            continue
        sous_ce_blanc = [t for t in essais_m[cle] if t["blanc"] == vise_du_tour] or essais_m[cle]
        meilleur = min(sous_ce_blanc, key=lambda t: t["ecart"])  # une peinture MESURÉE, la plus proche de la photo
        cm.poser(pans, cm.lineaire(np.asarray(meilleur["peinture"], float)),
                 f"peinture réglée à l'image (visé {meilleur['vise']}, vu {meilleur['vu']} au tour {meilleur['tour']})")
        regles_m += 1
    a.logement.write_text(json.dumps(brut, ensure_ascii=False, indent=1), encoding="utf-8")
    if blancs and np.isfinite(blancs[-1][0]):  # le blanc du dernier tour : celui sous lequel les sols ont été choisis
        a.fiche.write_text(json.dumps({**releve, "blanc_vise": vise_du_tour}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"blanc des murs visé : clarté {vise_du_tour['clarte_murs']:.3f}, teinte {vise_du_tour['teinte_visee']} → {a.fiche}")
    (a.travail / "reglage-sols.json").write_text(json.dumps({"version": cs.VERSION, "parquets": [{"parquet": nom_de[c], "essais": essais[c]} for c in cibles],
                                                             "murs_peints": [{"mur": c, "essais": essais_m[c]} for c in murs]},
                                                            ensure_ascii=False, indent=1), encoding="utf-8")
    vide_f.unlink(missing_ok=True)
    print(f"couleur des sols réglée à l'image : {regles} parquet(s) sur {len(cibles)}, {regles_m} mur(s) peint(s) sur {len(murs)} → {a.logement}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
