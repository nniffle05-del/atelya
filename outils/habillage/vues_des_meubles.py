r"""Préparer la PHOTO RECOLLÉE de chaque meuble (3/12/2026) : écrit le champ `photo_vue` des meubles du logement meublé
(moteur/recoller_photo.py) ; Blender colle ensuite l'image sur les faces tournées vers l'appareil (moteur/blender/recoller.py).

    ..\atelya\.venv\Scripts\python.exe outils\habillage\vues_des_meubles.py <logement-meuble.json> <fiche des photos placées>
        <dossier de lecture (envoi\<photo>.json)> [--planche <image>]

Entrées : le logement meublé et sa TRACE (<logement-meuble>.trace.json : pour chaque meuble, les rectangles des photos qui
l'ont montré). Les meubles identiques (les chaises d'une table) prennent la MÊME vue, la meilleure de toutes les leurs : ils
gardent ainsi un seul aspect. Avec --planche : les images préparées, à REGARDER.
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

from moteur import masques, recoller_photo as rp  # noqa: E402
from moteur.bati import est_un_placard_bati  # noqa: E402
from moteur.images import lire_image  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("logement", type=Path)
    ap.add_argument("fiche", type=Path)
    ap.add_argument("lecture", type=Path)
    ap.add_argument("--planche", type=Path)
    a = ap.parse_args()
    trace_f = a.logement.with_suffix(".trace.json")
    if not trace_f.is_file():
        print("rien à faire : pas de trace des vues")
        return 0
    logement = json.loads(a.logement.read_text(encoding="utf-8"))
    fiche = json.loads(a.fiche.read_text(encoding="utf-8"))
    cameras = fiche.get("cameras") or {}
    trace = {t["id"]: t for t in json.loads(trace_f.read_text(encoding="utf-8"))}
    tous = [mb for t in trace.values() for mb in t.get("membres", [])]
    dossier, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    lecture_f = a.lecture / "lecture.json"
    lus = json.loads(lecture_f.read_text(encoding="utf-8")).get("photos", {}) if lecture_f.is_file() else {}
    boites: dict[str, dict] = {}

    def boite_de(photo: str, numero):
        if not isinstance(numero, int):
            return None
        if numero < 0:  # un objet ajouté par la lecture : son rectangle tracé à l'œil
            ajoutes = lus.get(photo, {}).get("manquants") or []
            return (ajoutes[-numero - 1] if -numero <= len(ajoutes) else {}).get("boite")
        if photo not in boites:
            f = a.lecture / "envoi" / f"{photo}.json"
            boites[photo] = {o["numero"]: o["boite"] for o in json.loads(f.read_text(encoding="utf-8"))} if f.is_file() else {}
        return boites[photo].get(numero)

    photos: dict[str, np.ndarray] = {}
    # LE FILIGRANE DE L'AGENCE (3/12/2026) : repéré une fois sur toutes les photos de l'annonce, effacé de chaque photo avant d'en
    # tirer une image (canapé bleu d'app-004 : « Junot » imprimé sur l'assise dans le film jour14)
    from moteur import filigrane

    noms = sorted(f.stem for f in dossier.iterdir() if f.is_file() and f.name == modele.format(nom=f.stem))
    filigranes = filigrane.des_photos(dossier, modele, noms)
    print(f"filigrane de l'agence repéré sur {len(filigranes)} photo(s) sur {len(noms)}")

    def photo_rgb(p):
        if p not in photos:
            import cv2

            bgr = filigrane.effacer(lire_image(dossier / modele.format(nom=p)), filigranes.get(p))
            photos[p] = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        return photos[p]

    # LES CUISINES (3/12/2026) : pas la photo collée (ses joints et poignées tomberaient à côté de ceux dessinés par Atelya) mais
    # un carré de la matière de leurs façades, prélevé sur la photo (moteur/matiere_photo.py)
    from moteur import matiere_photo, style_cuisine

    prelevees = 0
    for m in logement.get("meubles") or []:
        if m["categorie"] not in style_cuisine.CUISINE or m["id"] not in trace:
            continue
        essais = []
        for mb in trace[m["id"]].get("membres", []):
            p, n = mb.get("photo"), mb.get("numero")
            b = boite_de(p, n) if p in cameras else None
            if b and not mb.get("coupe"):
                essais.append(((b[2] - b[0]) * (b[3] - b[1]), p, n, b))
        for _, p, n, b in sorted(essais, key=lambda e: -e[0]):
            rgb, fc = photo_rgb(p), cameras[p]
            cam = rp.camera_de(fc)
            f = cam[5] * (rgb.shape[1] / fc["largeur"] if fc.get("largeur") else 1.0)
            dist = float(np.hypot(m["position"][0] - cam[0], m["position"][1] - cam[1]))
            decoupe = masques.lire(a.lecture / "masques", p).get(n) if isinstance(n, int) else None
            masque = decoupe["masque"] if masques.sur(decoupe, b) else None
            if masque is not None and masque.shape[:2] != rgb.shape[:2]:
                import cv2

                masque = cv2.resize(masque.astype(np.uint8), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
            if m["categorie"] == "meuble_cuisine_bas":  # le plan de travail, l'évier, la plaque sont en haut du rectangle
                b = [b[0], b[1] + 0.3 * (b[3] - b[1]), b[2], b[3]]
            e = matiere_photo.echantillon(rgb, b, masque, dist / max(f, 1.0))
            if e and not matiere_photo.accorde(e, m.get("couleur_dite") or m.get("couleur")):
                print(f"{m['categorie']:<20} {m['id']} : carré de {p} écarté (pas la couleur du meuble)")
                e = None
            if e:
                m["matiere_photo"] = e
                prelevees += 1
                print(f"{m['categorie']:<20} {m['id']} : matière prélevée sur {p} (rectangle {n}), {e['taille_m'][0]} m")
                break
    print(f"matière des façades de cuisine prélevée pour {prelevees} élément(s)")
    # (3/12/2026) LA MÊME MATIÈRE POUR TOUTE LA CUISINE : une façade à cadre (moulures, boutons : app-002) n'offre aucun carré de
    # bois sans bord, et seule la colonne, à panneau plat, était prélevée ; les meubles bas restaient brun rouge (leur couleur
    # mesurée à l'ombre du plan de travail). Un élément sans prélèvement prend la matière d'un élément de la cuisine dont la
    # TEINTE vue sur les photos est la même (clarté ignorée : l'ombre ne change que la clarté), s'il n'est pas d'une couleur
    # neutre (blanc, gris : une autre façade)
    partagees = matiere_photo.partager(logement.get("meubles") or [], style_cuisine.CUISINE)
    for m, source in partagees:
        print(f"{m['categorie']:<20} {m['id']} : matière de {source['id']} (même teinte)")

    # les meubles identiques choisissent ensemble (même sorte, même modèle, mêmes dimensions, même couleur)
    groupes: dict[tuple, list] = {}
    for m in logement.get("meubles") or []:
        if m["categorie"] in style_cuisine.CUISINE:
            continue
        if not rp.recollable(m["categorie"]) or "trellis" in str(m.get("modele") or "") or m["id"] not in trace:
            continue
        if est_un_placard_bati(m):  # (13/12/2026) un placard bâti est PEINT comme son mur, sa couleur réglée à l'image
            continue                #  (moteur/couleur_des_placards.py) : la photo, avec sa lumière, n'est pas recollée sur lui
        cle = (m["categorie"], m.get("modele"), tuple(round(d, 2) for d in m["dimensions"]), tuple(m.get("couleur") or ()))
        groupes.setdefault(cle, []).append(m)
    faits = []
    for cle, meubles in groupes.items():
        membres = [mb for m in meubles for mb in trace[m["id"]].get("membres", []) if mb.get("photo") in cameras]
        vue = rp.choisir_vue(membres, boite_de, tous)
        if vue is None:
            continue
        p = vue["photo"]
        rgb = photo_rgb(p)
        fc = cameras[p]
        cam = rp.camera_de(fc)
        if fc.get("largeur") and rgb.shape[1] != fc["largeur"]:  # photo d'une autre taille que celle du calage
            s = rgb.shape[1] / fc["largeur"]
            cam = cam[:5] + [cam[5] * s, cam[6] * s, cam[7] * s]
        masque = None
        decoupe = masques.lire(a.lecture / "masques", p).get(vue["numero"]) if isinstance(vue["numero"], int) else None
        if masques.sur(decoupe, vue["boite"]):
            masque = decoupe["masque"]
            if masque.shape[:2] != rgb.shape[:2]:
                import cv2

                masque = cv2.resize(masque.astype(np.uint8), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        champ = {"photo": p, **rp.preparer(rgb, vue["boite"], vue["devant"], cam, masque)}
        champ_contour = masque is not None
        for m in meubles:
            m["photo_vue"] = champ
        faits.append((cle[0], [m["id"] for m in meubles], p, vue["cache"], champ))
        print(f"{cle[0]:<20} {len(meubles)} meuble(s) : {p}, caché {vue['cache']:.0%}, "
              + ("contour SAM 2" if champ_contour else "RECTANGLE (pas de contour sûr)"))
    a.logement.write_text(json.dumps(logement, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"photo recollée préparée pour {sum(len(f[1]) for f in faits)} meuble(s) ({len(faits)} vue(s))")
    if a.planche and faits:
        import base64

        import cv2
        from PIL import Image, ImageDraw

        C = 240
        L = 6
        pl = Image.new("RGB", (L * C, ((len(faits) + L - 1) // L) * (C + 30)), "white")
        d = ImageDraw.Draw(pl)
        for i, (sorte, ids, p, cache, champ) in enumerate(faits):
            octets = base64.b64decode(champ["image"].split("base64,", 1)[1])
            im = Image.fromarray(cv2.cvtColor(cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB))
            dd = ImageDraw.Draw(im)
            dd.rectangle(champ["boite"], outline=(255, 0, 0), width=2)
            im.thumbnail((C, C))
            x, y = (i % L) * C, (i // L) * (C + 30)
            pl.paste(im, (x, y))
            d.text((x + 3, y + C + 3), f"{sorte} ×{len(ids)} {p} caché {cache:.0%}", fill="black")
        a.planche.parent.mkdir(parents=True, exist_ok=True)
        pl.save(a.planche, quality=88)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
