r"""LA COULEUR DES PLACARDS BÂTIS RÉGLÉE À L'IMAGE, DANS BLENDER (13/12/2026) : étape de la chaîne, après la pose des placards.

    ..\atelya\.venv\Scripts\python.exe outils\atelya\regler_placards.py <fiche des photos> <logement-meuble.json> <dossier de la lecture> <dossier de travail>
        [--tours 4] [--echantillons 32] [--taille 50]

Pourquoi et comment : moteur/couleur_des_placards.py. La base (placards posés) est rendue en petit depuis les photos de la
pièce de chaque placard bâti DE COULEUR ; sa façade est lue aux mêmes points sur la photo et sur l'image ; sa peinture est
corrigée jusqu'à ce qu'elle soit, à côté des murs blancs de l'image, ce qu'elle est à côté des murs blancs de la photo.
Le logement est récrit avec la peinture réglée ; le détail de chaque tour va dans <dossier de travail>\reglage-placards.json.
Sans placard bâti de couleur, rien n'est rendu et rien ne change.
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
from moteur import couleur_des_placards as cp  # noqa: E402
from moteur import lecture_photos  # noqa: E402
from moteur.camera_photo import camera_depuis_dict  # noqa: E402
from moteur.images import lire_image  # noqa: E402

lire = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def piece_de(c: dict):
    p = c.get("piece")
    return (p[0] if p else None) if isinstance(p, (list, tuple)) else p


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("fiche", type=Path)
    ap.add_argument("logement", type=Path)
    ap.add_argument("lecture", type=Path, help="le dossier de la lecture des photos (lecture.json, envoi)")
    ap.add_argument("travail", type=Path)
    ap.add_argument("--tours", type=int, default=4)
    ap.add_argument("--echantillons", type=int, default=32)
    ap.add_argument("--taille", type=int, default=50, help="taille des images de réglage, en % de la photo")
    a = ap.parse_args()

    brut = lire(a.logement)
    logement = brut.get("logement", brut)
    placards = cp.a_regler(logement)
    if not placards:
        print("aucun placard bâti de couleur : rien à régler")
        return 0
    releve = lire(a.fiche)
    pieces = {p["id"]: p for p in logement.get("pieces", [])}
    cameras = {nom: c for nom, c in releve["cameras"].items() if piece_de(c) in {m.get("piece") for m in placards}}
    if not cameras:
        print("aucune photo sûre prise dans la pièce d'un placard bâti de couleur : rien à régler")
        return 0
    from note_d_ensemble import maquette_et_vues

    lecture = lire(a.lecture / "lecture.json")
    dossier_photos, modele = RACINE / str(releve.get("photos") or ""), releve.get("fichier", "{nom}.png")
    lus: dict[str, list | None] = {}  # les objets lus sur chaque photo

    def objets_de(nom: str) -> list | None:
        if nom not in lus:
            envoi_f = a.lecture / "envoi" / f"{nom}.json"
            lue = (lecture.get("photos") or {}).get(nom)
            lus[nom] = lecture_photos.objets_lus(lue, lire(envoi_f)) if lue is not None and envoi_f.is_file() else None
        return lus[nom]

    depart = {m["id"]: cm.lineaire(np.asarray(m["couleur"], float)) for m in placards}
    d_ecran = {m["id"]: list(m["couleur"]) for m in placards}
    courant = {k: v.copy() for k, v in depart.items()}
    essais: dict[str, list] = {m["id"]: [] for m in placards}
    histoire: dict[str, list] = {m["id"]: [] for m in placards}  # (peinture, couleur vue) de chaque tour mesuré
    ecartes: dict[str, str] = {}  # les placards qui ne sont pas réglés, et pourquoi
    a.travail.mkdir(parents=True, exist_ok=True)
    essai_f = a.fiche.parent / "logement-reglage-placards.json"  # à côté de la fiche des photos : la vue par les fenêtres s'y fabrique
    for tour in range(max(1, a.tours)):
        debut = time.time()
        for m in placards:
            m["couleur"] = cm.ecran(courant[m["id"]])
        essai_f.write_text(json.dumps(logement, ensure_ascii=False), encoding="utf-8")
        rendu = maquette_et_vues(essai_f, logement, {**releve, "cameras": cameras}, a.travail, a.echantillons, a.taille)
        if rendu is None:
            print("PLANTÉ : la maquette de réglage n'a pas pu être construite (voir " + str(a.travail / "construction.log") + ")")
            return 1
        libre, images = rendu
        reglages_f = a.travail / "rendus" / "reglages-des-vues.json"
        reglages = lire(reglages_f) if reglages_f.is_file() else {}
        blancs, facades = {}, {m["id"]: [] for m in placards}  # le blanc de chaque vue ; (vue, façade photo, façade image)
        for f in images:
            nom = f.stem.removeprefix("vue-")
            c = libre["cameras"].get(nom)
            image = lire_image(f)
            photo = lire_image(dossier_photos / modele.format(nom=nom))
            if c is None or image is None or photo is None or piece_de(c) not in pieces:
                continue
            if (reglages.get(nom) or {}).get("exposition", 0.0) >= cs.EXPOSITION_AU_BOUT:  # image restée trop sombre
                if tour == 0:
                    print(f"   {nom} : image non utilisée (trop sombre : l'exposition est au bout de sa course)", flush=True)
                continue
            cam_p = list(camera_depuis_dict(c["camera"]))
            if c.get("largeur") and photo.shape[1] != c["largeur"]:
                s = photo.shape[1] / c["largeur"]
                cam_p = cam_p[:5] + [cam_p[5] * s, cam_p[6] * s, cam_p[7] * s]
            s = image.shape[1] / photo.shape[1]
            cam_r = cam_p[:5] + [cam_p[5] * s, cam_p[6] * s, cam_p[7] * s]
            photo_rvb, image_rvb = photo[:, :, 2::-1], image[:, :, 2::-1]
            objets = objets_de(nom)
            ici = [m for m in placards if m.get("piece") == piece_de(c)]
            # le blanc des murs de cette vue, sans les points de mur que les placards bâtis de la pièce cachent
            r = bv.rapports_d_une_vue(photo_rvb, image_rvb, cam_p, cam_r, logement, pieces[piece_de(c)],
                                      [o["boite"] for o in objets] if objets is not None else None, bv.POINTS_PEU,
                                      sauf=cp.derriere([m for m in logement.get("meubles", []) if cp.est_un_placard_bati(m)
                                                        and m.get("piece") == piece_de(c)]))
            if r is not None:
                blancs[nom] = r
            for m in ici:
                if m["id"] in ecartes:
                    continue
                p, q = cp.paires(m, pieces[m["piece"]], photo_rvb, image_rvb, cam_p, cam_r, cp.boites_des_autres(objets))
                if len(p):
                    facades[m["id"]].append((nom, p, q))
        rapports, _ = cm.rapports_des_blancs(blancs)  # blanc des murs : image / photo, vue par vue
        encore = False
        for m in placards:
            ident = m["id"]
            if ident in ecartes:
                continue
            # seules comptent les vues qui montrent aussi du mur blanc : sans lui, pas de repère (« rien en cas de doute »)
            vues = [v for v in facades[ident] if v[0] in rapports]
            if sum(len(p) for _, p, _ in vues) < cm.POINTS_MIN:
                ecartes[ident] = ("pas de mur blanc à côté de sa façade sur ses photos" if facades[ident] and not vues
                                  else "façade pas assez vue sur les images")
                continue
            if tour == 0:  # deuxième clé : la photo le montre-t-elle bien autre que blanc à côté de ses murs ?
                sur_photo = np.median(np.vstack([p / np.maximum(blancs[nom]["blanc_photo"], 1e-4) for nom, p, _ in vues]), axis=0)
                if cp.blanc_sur_la_photo(sur_photo, np.ones(3)):
                    ecartes[ident] = "dit de couleur, mais la photo le montre aussi blanc que ses murs : doute"
                    continue
            vise = np.median(np.vstack([p * rapports[nom] for nom, p, _ in vues]), axis=0)
            vu = np.median(np.vstack([q for _, _, q in vues]), axis=0)
            e = cm.ecart(vu, vise)
            essais[ident].append({"tour": tour + 1, "peinture": cm.ecran(courant[ident]), "vu": cm.ecran(vu), "vise": cm.ecran(vise),
                                  "ecart": round(e, 3), "oeil": round(cs.ecart_a_l_oeil(vu, vise), 2),
                                  "points": int(sum(len(p) for _, p, _ in vues)), "vues": [nom for nom, _, _ in vues]})
            print(f"   tour {tour + 1}, placard bâti {ident} ({m.get('piece')}) : peinture {cm.ecran(courant[ident])}, vu {cm.ecran(vu)}, "
                  f"visé {cm.ecran(vise)}, écart {100 * e:.0f} %", flush=True)
            histoire[ident].append((courant[ident].copy(), np.asarray(vu, float)))
            if e > cm.TOLERANCE and tour + 1 < a.tours:
                gain = cm.gain_mesure(*histoire[ident][-2], *histoire[ident][-1]) if len(histoire[ident]) > 1 else cm.GAIN
                courant[ident] = cm.corriger(courant[ident], depart[ident], vu, vise, gain)
                encore = True
        print(f"   tour {tour + 1} : {len(images)} vue(s) en {time.time() - debut:.0f} s", flush=True)
        if not encore:
            break
    regles = 0
    for m in placards:
        ident = m["id"]
        if not essais[ident]:
            m["couleur"] = d_ecran[ident]  # jamais mesuré : la couleur dite, telle quelle
            print(f"   placard bâti {ident} : couleur inchangée ({ecartes.get(ident, 'pas mesuré')})")
            continue
        meilleur = min(essais[ident], key=lambda t: t["oeil"])  # une peinture MESURÉE, la plus proche de la photo pour l'œil
        m["couleur"] = list(meilleur["peinture"])
        note = f"couleur réglée à l'image (visé {meilleur['vise']}, vu {meilleur['vu']} au tour {meilleur['tour']})"
        if "couleur réglée à l'image" not in str(m.get("source") or ""):
            m["source"] = (str(m.get("source") or "") + " ; " + note).lstrip(" ;")
        regles += 1
    a.logement.write_text(json.dumps(brut, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.travail / "reglage-placards.json").write_text(json.dumps(
        {"placards": [{"placard": m["id"], "piece": m.get("piece"), "depart": d_ecran[m["id"]], "essais": essais[m["id"]],
                       "ecarte": ecartes.get(m["id"])} for m in placards]}, ensure_ascii=False, indent=1), encoding="utf-8")
    essai_f.unlink(missing_ok=True)
    print(f"couleur des placards bâtis réglée à l'image : {regles} placard(s) sur {len(placards)} → {a.logement}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
