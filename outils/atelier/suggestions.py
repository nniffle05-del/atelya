r"""LES TROIS SUGGESTIONS DE L'ATELIER : pour chaque meuble lu sur les photos du client, les trois modèles du catalogue qui lui
ressemblent le plus (demande de NT après son premier essai de l'atelier, 18/12/2026 : « en cliquant sur un meuble […] qu'il y
ait trois suggestions, le meuble qui se rapproche le plus en termes de forme »).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\suggestions.py <essai> <logement>     (appelé par preparer.py)

Réutilise ce qu'Atelya sait déjà faire : les objets lus sur les photos et leurs rectangles (outils/lecture_photos/
poser_photos_lues.objets_des_photos, découpes comprises), l'œil DINOv2 et les empreintes des vignettes du catalogue
(moteur/meubles_ressemblants.py), la couleur du meuble sur lui seul (moteur/photos_lues._couleur). On cherche dans TOUT le
catalogue de la sorte (pas seulement les 40 modèles montrés dans le panneau) ; la couleur départage, sauf pour un meuble
mince ou un luminaire (on y voit surtout ce qu'il y a derrière). Rien ne se calcule dans Blender : le clic répond tout de suite.

Écrit <atelier>/<logement>/objets-des-photos.json et l'aperçu de chaque meuble (photos-objets/<photo>-<numéro>.jpg).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SEMAINE = RACINE.parent / "atelya" / "b2" / "semaine"
ATELIER = RACINE.parent / "atelya" / "atelier"
BIBLIO = RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo"
LECTURES = RACINE.parent / "atelya" / "lectures-photos"
COMBIEN = 3
# sorte lue sur la photo → sorte du catalogue ; ce qui n'est pas ici fait partie de la base (porte, fenêtre, cuisine…)
SORTES = {s: s for s in ("canape", "fauteuil", "chaise", "tabouret_haut", "table_basse", "table_d_appoint", "table", "bureau",
                         "chaise_de_bureau", "lit", "table_de_chevet", "commode", "rangement", "bibliotheque", "meuble_tv",
                         "banc", "tapis", "lampadaire", "lampe", "suspension", "miroir", "plante", "television")}
SORTES.update({"etagere": "bibliotheque", "buffet": "rangement", "armoire": "rangement"})
MINCES_OU_LUMINEUX = ("chaise", "tabouret_haut", "chaise_de_bureau", "table", "table_basse", "table_d_appoint", "bureau",
                      "lampe", "lampadaire", "suspension")
POIDS_COULEUR = 0.006  # un écart de couleur de 30 (CIELAB) coûte 0,18 de ressemblance (les notes vont de 0,3 à 0,8)


def poids_de_la_vue(o: dict) -> float:
    """Ce que vaut une vue du meuble : ses points vraiment visibles, moins s'il est coupé par le bord de la photo."""
    x0, y0, x1, y1 = o["boite"]
    visible = o.get("part_visible")
    return (x1 - x0) * (y1 - y0) * (visible if visible is not None else 0.4) * (1.0 if o.get("entier") else 0.45)


def suggerer(categorie: str, vues: list[tuple], liste: list[dict], catalogue: dict, fichiers: dict) -> list[dict]:
    """vues : [(empreinte, couleur, poids)], toutes les vues du même meuble ; chacune compte selon ce qu'on y voit."""
    from moteur import meubles_ressemblants as mr
    from moteur.meubles import candidats

    rang = {i: k for k, i in enumerate(catalogue["ids"])}
    c = [e for e in candidats(categorie, liste) if e["id"] in rang and e["id"] in fichiers]
    if not c:
        return []
    v = catalogue["vecteurs"][[rang[e["id"]] for e in c]]  # (n, 2, D) : trois quarts et face
    poids = np.array([max(p, 1.0) for _v, _c, p in vues]) ** 1.0
    poids = poids / poids.sum()
    notes = sum(k * (v @ vue.astype(np.float32)).max(1) for k, (vue, _c, _p) in zip(poids, vues))
    connues = catalogue.get("couleurs") or {}
    colorees = [(k, coul) for k, (_v, coul, _p) in zip(poids, vues) if coul is not None]
    if colorees and categorie not in MINCES_OU_LUMINEUX:
        total = sum(k for k, _c in colorees)
        for k, coul in colorees:
            notes = notes - POIDS_COULEUR * k / total * np.array(
                [mr.ecart_de_couleur(connues[e["id"]], coul) if e["id"] in connues else 30.0 for e in c])
    ordre = np.argsort(-notes)[:COMBIEN]
    return [{"id": c[k]["id"], "nom": (c[k].get("name") or "")[:80], "fichier": str(fichiers[c[k]["id"]]),
             "vignette": str(BIBLIO / "vignettes" / f"{c[k]['id']}-a.jpg"), "taille": c[k]["size_metres"],
             "note": round(float(notes[k]), 3)} for k in ordre]


def main() -> int:
    essai, L = sys.argv[1], sys.argv[2]
    import poser_photos_lues as ppl

    from moteur import meubles_ressemblants as mr
    from moteur.images import ecrire_image, lire_image
    from moteur.meubles import charger_liste
    from moteur.oeil_dinov2 import charger
    from moteur.photos_lues import _couleur
    from retouches import couleurs_du_meuble
    from vues_du_meuble import cache_par

    d = SEMAINE / essai / L
    fiche = json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8"))
    dossier_photos = (RACINE / str(fiche.get("photos") or "")).resolve()
    modele_nom = fiche.get("fichier", "{nom}.jpg")
    objets = ppl.objets_des_photos(fiche, LECTURES / L)
    ppl.joindre_les_decoupes(objets, LECTURES / L)
    liste = charger_liste(BIBLIO)
    catalogue = mr.empreintes_du_catalogue(BIBLIO / "vignettes")
    fichiers = {p.stem: p for p in BIBLIO.glob("*/*.glb")}
    oeil = charger("vitb14")
    ici = ATELIER / L
    (ici / "photos-objets").mkdir(parents=True, exist_ok=True)
    sortie, n_meubles, vu = {}, 0, {}
    # le filigrane de l'agence effacé d'abord (comme dans la chaîne : moteur/filigrane.py), sinon le logo entre dans l'aperçu
    from moteur import filigrane
    noms_annonce = sorted(f.stem for f in dossier_photos.iterdir() if f.is_file() and f.name == modele_nom.format(nom=f.stem))
    filigranes = filigrane.des_photos(dossier_photos, modele_nom, noms_annonce)
    precise = LECTURES / L / "precisions-des-meubles.json"  # « photo-10|5 » → des mots que la première lecture n'avait pas écrits
    precise = json.loads(precise.read_text(encoding="utf-8")) if precise.is_file() else {}
    for nom, liste_o in sorted(objets.items()):
        rgb = lire_image(dossier_photos / modele_nom.format(nom=nom))
        if rgb is None:
            continue
        rgb = filigrane.effacer(rgb, filigranes.get(nom))
        rgb = rgb[:, :, ::-1].copy()  # (lire_image rend du BGR, comme OpenCV)
        h, w = rgb.shape[:2]
        rangee = []
        for o in liste_o:
            x0, y0, x1, y1 = (int(round(v)) for v in o["boite"])
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
            if x1 - x0 < 4 or y1 - y0 < 4:
                continue
            fiche_o = {"numero": o.get("numero"), "sorte": o.get("sorte"), "boite": [x0, y0, x1, y1], 
                       "dit": ", ".join(t for t in (o.get("dit"), precise.get(f"{nom}|{o.get('numero')}")) if t) or None,
                       # pour la fabrication d'après la photo : vu entier ? quelle part de son rectangle est le meuble ?
                       "entier": bool(x0 > 4 and y0 > 4 and x1 < w - 4 and y1 < h - 4)}
            if o.get("masque") is not None:
                fiche_o["part_visible"] = round(float(np.asarray(o["masque"]).sum()) / max(1, (x1 - x0) * (y1 - y0)), 3)
            cat = SORTES.get(o.get("sorte") or "")
            qui = cache_par({**o, "categorie": cat}, liste_o)
            if qui:
                fiche_o["cache_par"] = qui  # l'objet posé devant : le panneau prévient avant de fabriquer
            if cat is not None:
                masque = o.get("masque")
                vue = mr.empreinte_d_un_rectangle(oeil, rgb, o["boite"], masque)
                couleur = _couleur(rgb, o["boite"], masque)
                fiche_o["categorie"] = cat
                vu[(nom, o.get("numero"))] = (fiche_o, vue, couleur)
                if masque is not None and np.asarray(masque).shape[:2] == rgb.shape[:2]:  # pour « Modifier » : ses vraies couleurs
                    fiche_o["couleurs"] = couleurs_du_meuble(rgb[np.asarray(masque) > 0].astype(np.float32) / 255)
                fiche_o["suggestions"] = suggerer(cat, [(vue, couleur, 1.0)], liste, catalogue, fichiers)
                apercu = ici / "photos-objets" / f"{nom}-{o.get('numero')}.jpg"
                ecrire_image(apercu, rgb[y0:y1, x0:x1, ::-1])
                fiche_o["apercu"] = str(apercu)
                n_meubles += 1
            rangee.append(fiche_o)
        sortie[nom] = rangee
    # le même meuble sur toutes les photos (demande de NT, 22 h 27) : ses vues, la meilleure d'abord, et trois suggestions
    # calculées d'après toutes ces vues ensemble
    from memes_meubles import regrouper

    atelier = json.loads((ici / "atelier.json").read_text(encoding="utf-8"))
    for groupe in regrouper(sortie, atelier):
        groupe = sorted(groupe, key=lambda k: -poids_de_la_vue(vu[k][0]))
        if len(groupe) > 1:
            ensemble = suggerer(vu[groupe[0]][0]["categorie"], [(vu[k][1], vu[k][2], poids_de_la_vue(vu[k][0])) for k in groupe],
                                liste, catalogue, fichiers)
        for k in groupe:
            vu[k][0]["vues"] = [list(x) for x in groupe]
            if len(groupe) > 1:
                # les trois d'après toutes les vues, puis celles que cette photo seule proposait en plus (une très bonne vue a
                # parfois raison contre les autres : le canapé bleu canard de la photo 07)
                vu[k][0]["suggestions"] = ensemble + [s for s in vu[k][0]["suggestions"] if s["id"] not in {e["id"] for e in ensemble}]
    (ici / "objets-des-photos.json").write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{L} : {sum(len(v) for v in sortie.values())} objet(s) lus sur {len(sortie)} photo(s), {n_meubles} meuble(s) avec "
          f"leurs {COMBIEN} suggestions → {ici / 'objets-des-photos.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
