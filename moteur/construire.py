"""Commande unique : d'un logement.json vérifié à la maquette Blender et ses images.

    uv run python -m moteur.construire exemples/cas-test-00/logement.json sorties/cas-test-00

Produit dans le dossier de sortie :
- construction.json : les briques calculées, avec leur matériau, les lampes
  et les caméras (lisible, utile pour vérifier) ;
- maquette.blend : la maquette habillée, à ouvrir dans Blender, avec une scène par éclairage (menu des scènes) ;
- images/vue-dessus.png et images/vue-<pièce>.png : les deux images rendues.

Options : --sans-images (maquette seulement, rapide) ; --brouillon (images
petites et vite calculées, pour essayer).

Blender est lancé « sans écran » (en arrière-plan). Pour utiliser un autre
Blender que celui installé dans Applications, définir la variable
d'environnement BLENDER avec son chemin.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from moteur.habillage import plan_habille
from moteur.logement import charger_logement

DOSSIER_SCRIPTS = Path(__file__).parent / "blender"
# LA TEINTE DES SOLS VUS SUR PHOTO (17/11/2026, étape 4 : parquets « trop foncés et trop rouges » sur tous les logements).
# La teinte calculée sur la photo (moteur/teinte_photo.py : le sol renvoie telle part de la lumière d'un mur blanc) est posée
# TELLE QUELLE. Avant, elle était « réglée au rendu » (moteur/blender/regler_teintes.py : petites images, sol comparé aux murs) :
# ce réglage se faisait au soleil, sans meubles, et gardait une correction non vérifiée → parquets deux fois trop foncés.
# Mesuré sur 12 photos de parquet de trois logements (pc/verification/essai_teintes.py ; clarté du sol rapportée aux murs blancs,
# maquette / photo ; puis écart de couleur, de clarté, de teinte) :
#   ancien réglage                      × 0,45 | écart 23,2 | clarté −19,2 | teinte −4,9° (plus rouge)
#   aucun réglage au rendu (1)          × 1,01 | écart 14,4 | clarté  −4,9 | teinte −2,0°
#   réglage refait, borné à × 2 (2)     × 0,87 | écart 14,2 | clarté  −8,3 | teinte −3,9°
#   réglage refait, sans borne          × 0,76 | écart 16,2 | clarté −10,2 | teinte −4,1° (trompé par le reflet des fenêtres au sol)
# → 1 par défaut : le plus juste en clarté et en teinte, et 1 à 5 minutes de moins par maquette. Une valeur > 1 rallume le réglage
# au rendu (refait le 17/11 : jour voilé, meubles en place, médiane, jamais plus loin que ce facteur de la teinte de départ).
BORNE_REGLAGE_TEINTES = 1.0
# B2-3 : la bibliothèque de matières (photos CC0, hors Git). Variable ATELYA_MATIERES, sinon à côté du dépôt sur le PC.
MATIERES_PC = Path(__file__).resolve().parents[2] / "atelya" / "bibliotheque" / "matieres"
BLENDER_MAC = "/Applications/Blender.app/Contents/MacOS/Blender"

# Qualité des images : (échantillons, pourcentage de la taille finale 1600 × 1000).
QUALITES = {"finale": (512, 100), "brouillon": (16, 25)}  # B2-4 : 512 passes, sinon la lumière du jour marbre les murs


def trouver_blender() -> str | None:
    """Le chemin de Blender, ou None s'il est introuvable."""
    for candidat in (os.environ.get("BLENDER"), shutil.which("blender"), BLENDER_MAC):
        if candidat and Path(candidat).is_file():
            return candidat
    return None


def trouver_matieres() -> Path | None:
    """Le dossier de la bibliothèque de matières, ou None (Blender dessine alors ses sols par calcul)."""
    for candidat in (os.environ.get("ATELYA_MATIERES"), MATIERES_PC):
        if candidat and (Path(candidat) / "matieres.json").is_file():
            return Path(candidat)
    return None


MEUBLES_PC = Path(__file__).resolve().parents[2] / "atelya" / "bibliotheque" / "meubles-abo"


def trouver_meubles() -> Path | None:
    """Le dossier de la bibliothèque de meubles ABO, ou None (Blender pose alors des blocs aux bonnes dimensions)."""
    for candidat in (os.environ.get("ATELYA_MEUBLES"), MEUBLES_PC):
        if candidat and (Path(candidat) / "liste.json").is_file():
            return Path(candidat)
    return None


def choisir_modeles(plan: dict, bibliotheque: Path | None) -> dict:
    """Pour chaque meuble du commerce du plan : le modèle ABO le plus proche (catégorie, dimensions, couleur) et son fichier.
    Deux meubles identiques (mêmes catégorie, dimensions et couleur, comme 4 chaises autour d'une table) prennent le même
    modèle ; deux meubles différents de même catégorie dans le logement évitent de prendre le même."""
    if bibliotheque is None or not plan.get("meubles"):
        return plan
    from moteur.meubles import chemin_modele, charger_liste, choisir
    liste = charger_liste(bibliotheque)
    fichier_memoire = bibliotheque / "couleurs-mesurees.json"  # vraie couleur des textures, mesurée une fois par modèle
    memoire = json.loads(fichier_memoire.read_text(encoding="utf-8")) if fichier_memoire.is_file() else {}
    avant = len(memoire)
    deja: dict[tuple, str] = {}
    pris: dict[str, set] = {}
    for m in plan["meubles"]:
        if m["sur_mesure"] or m.get("image"):  # (un tableau qui porte son image n'a pas besoin d'un modèle du catalogue)
            continue
        cle = (m["categorie"], tuple(round(d, 2) for d in m["dimensions"]), tuple(m["couleur"] or ()))
        ident = m.get("modele") or deja.get(cle)
        if ident is None:
            e = choisir(m["categorie"], m["dimensions"], m["couleur"], liste, exclure=pris.get(m["categorie"], set()),
                        bibliotheque=bibliotheque, memoire=memoire)
            ident = e["id"] if e else None
        if ident is None:
            continue
        deja[cle] = ident
        pris.setdefault(m["categorie"], set()).add(ident)
        fichier = chemin_modele(bibliotheque, ident)
        if fichier is not None:
            m["modele"], m["fichier"] = ident, str(fichier.resolve())
    if len(memoire) > avant:
        fichier_memoire.write_text(json.dumps(memoire), encoding="utf-8")
    return plan


def ecrire_les_images(plan: dict, dossier: Path) -> int:
    """Les objets plats qui portent une image recopiée de la photo du client (tableaux : champ `image` du meuble, un texte
    « data:image/jpeg;base64,… ») : l'image est écrite dans <dossier>/images-meubles/<id>.jpg et le meuble du plan reçoit son
    chemin (`fichier_image`) à la place du texte, pour Blender. Renvoie leur nombre."""
    import base64

    n = 0
    for m in plan.get("meubles") or []:
        texte = m.pop("image", None)
        if not texte or "base64," not in texte:
            continue
        fichier = dossier / "images-meubles" / f"{m['id']}.jpg"
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_bytes(base64.b64decode(texte.split("base64,", 1)[1]))
        m["fichier_image"] = str(fichier.resolve())
        n += 1
    return n


def lancer_blender(*arguments: str) -> None:
    blender = trouver_blender()
    if blender is None:
        raise FileNotFoundError("Blender introuvable (définir la variable BLENDER)")
    # -b : sans écran ; --factory-startup : sans les réglages ni modules perso ;
    # --python-exit-code 1 : signaler l'échec si le script plante.
    commande = [blender, "-b", "--factory-startup", "--python-exit-code", "1", *arguments]
    resultat = subprocess.run(commande, capture_output=True, text=True)
    if resultat.returncode != 0:
        raise RuntimeError(f"Blender a échoué :\n{resultat.stdout}\n{resultat.stderr}")


def dessiner_parquets(parquets: dict, matieres: Path | None, dossier: Path) -> dict:
    """Dessine les parquets SUR MESURE du logement (moteur/parquet_sur_mesure.py, 18/11/2026) dans
    <dossier>/matieres-sur-mesure/<nom>/ : de vraies images de matière (couleur, relief, brillance), que Blender pose comme
    une photo de la bibliothèque et que le paquet pour Unreal emporte. Rend {nom : fiche de matière, avec son dossier}.
    Sans la bibliothèque de matières (Mac, tests) : rien n'est dessiné, Blender retombe sur son parquet dessiné par calcul."""
    if not parquets or matieres is None:
        return {}
    from moteur import parquet_sur_mesure as psm

    return {nom: psm.ecrire(fiche, matieres, dossier / "matieres-sur-mesure") for nom, fiche in parquets.items()}


VUE_DANS_LA_MAQUETTE = os.environ.get("ATELYA_VUE_BLENDER", "1") != "0"
FICHES_DES_PHOTOS = ("cameras-photos-affinees.json", "cameras-photos-seul.json", "cameras-photos.json")


def poser_la_vue(chemin_logement: Path, dossier: Path, maquette: Path) -> int:
    """LA VUE PAR LES FENÊTRES DANS LA MAQUETTE (3/12/2026 ; NT : la maquette Blender doit déjà avoir tout ce que le film aura,
    « ça doit être fait quand on fait le logement ») : les toiles du film (outils/unreal/vue_dehors_photos.py), faites d'après la
    fiche des photos placées rangée à côté du logement, remises aux couleurs de la photo (vue_dehors.toile_affichee) et posées
    dans les scènes de jour (moteur/blender/poser_vue_dehors.py). Sans fiche des photos : rien (le ciel de la scène, comme
    avant). ATELYA_VUE_BLENDER=0 : comme avant. Rend le nombre de toiles posées."""
    fiche = next((chemin_logement.parent / f for f in FICHES_DES_PHOTOS if (chemin_logement.parent / f).is_file()), None)
    if not VUE_DANS_LA_MAQUETTE or fiche is None:
        return 0
    import numpy as np

    from moteur import vue_dehors
    from moteur.images import ecrire_image, lire_image

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "unreal"))
    import vue_dehors_photos

    sortie = dossier / "vue-dehors"
    vues = vue_dehors_photos.preparer(chemin_logement, fiche, sortie)
    if not vues:
        print("vue par les fenêtres : aucune photo ne voit dehors")
        return 0
    pour_blender = []
    for v in vues:
        png = Path(v["image"])
        rvba = lire_image(png, -1)  # BGRA
        if rvba is None or rvba.ndim != 3 or rvba.shape[2] != 4:
            continue
        rgba = np.ascontiguousarray(rvba[..., [2, 1, 0, 3]])
        affichee = vue_dehors.toile_affichee(rgba)
        nom = f"blender-{png.name}"
        ecrire_image(sortie / nom, np.ascontiguousarray(affichee[..., [2, 1, 0, 3]]))
        pour_blender.append({**vue_dehors.vers_blender(v), "image": nom})
    chemin = sortie / "vues-blender.json"
    pour_blender = vue_dehors.etager(pour_blender)  # (11/12/2026) deux toiles du même plan se brouillaient dans Blender
    chemin.write_text(json.dumps({"vues": pour_blender}, indent=1, ensure_ascii=False), encoding="utf-8")
    lancer_blender(str(maquette), "--python", str(DOSSIER_SCRIPTS / "poser_vue_dehors.py"), "--", str(chemin), str(maquette))
    print(f"vue par les fenêtres posée dans la maquette : {len(pour_blender)} toile(s) ({fiche.name})")
    return len(pour_blender)


def construire(chemin_logement: str | Path, dossier_sortie: str | Path) -> Path:
    """Lit et vérifie le logement, calcule et habille les briques, fait construire Blender."""
    logement = charger_logement(chemin_logement)
    dossier = Path(dossier_sortie)
    dossier.mkdir(parents=True, exist_ok=True)

    plan = dossier / "construction.json"
    contenu = choisir_modeles(plan_habille(logement), trouver_meubles())
    matieres = trouver_matieres()
    contenu["matieres_sur_mesure"] = dessiner_parquets(contenu.get("parquets_sur_mesure") or {}, matieres, dossier)
    # les carrelages muraux sur mesure (moteur/carrelage_sur_mesure.py, 30/11/2026) : dessinés par calcul, sans la bibliothèque ;
    # rangés avec les parquets sur mesure, Blender et le paquet pour Unreal les prennent de la même façon
    if contenu.get("carrelages_sur_mesure"):
        from moteur import carrelage_sur_mesure as csm

        contenu["matieres_sur_mesure"].update({nom: csm.ecrire(fiche, dossier / "matieres-sur-mesure")
                                               for nom, fiche in contenu["carrelages_sur_mesure"].items()})
    # les sols carrelés recopiés des photos (moteur/motif_photo.py, 1/12/2026) : dessinés par calcul, rangés de même
    if contenu.get("motifs_sur_mesure"):
        from moteur import motif_photo

        for nom_, fiche_ in contenu["motifs_sur_mesure"].items():
            ecrite = motif_photo.ecrire(fiche_, dossier / "matieres-sur-mesure", matieres)
            if ecrite:
                contenu["matieres_sur_mesure"][nom_] = ecrite
    ecrire_les_images(contenu, dossier)
    # ESSAI (2/12/2026, accord de NT « on pourrait essayer cette technique ») : la FORME du modèle du catalogue, la COULEUR de la
    # photo (moteur/habiller_meubles.py). PAR DÉFAUT depuis le 3/12/2026 (jugé dans le film jour10, sans recul) ; ATELYA_HABILLER_MEUBLES=0 = comme avant.
    if os.environ.get("ATELYA_HABILLER_MEUBLES", "1") != "0":
        from moteur import habiller_meubles

        biblio = trouver_meubles()
        f_mem = biblio / "couleurs-mesurees.json" if biblio else None
        memoire = json.loads(f_mem.read_text(encoding="utf-8")) if f_mem and f_mem.is_file() else {}
        n = habiller_meubles.habiller(contenu, dossier, memoire, journal=lambda t: print("   habillé :", t))
        print(f"meubles repeints de la couleur des photos : {n}")
    plan.write_text(json.dumps(contenu, indent=2, ensure_ascii=False), encoding="utf-8")

    maquette = dossier / "maquette.blend"
    lancer_blender("--python", str(DOSSIER_SCRIPTS / "poser_briques.py"),
                   "--", str(plan), str(maquette), *([str(matieres.resolve())] if matieres else []))
    if json.loads(plan.read_text(encoding="utf-8")).get("vues"):
        # B2 temps 2 (09/11/2026) : une scène Blender par éclairage (jour, voilé, fin de journée, soirée, nuit).
        from moteur.eclairages import poser as poser_eclairages
        poser_eclairages(plan, maquette, maquette)
        poser_la_vue(Path(chemin_logement), dossier, maquette)
    (dossier / "reglages_teinte.json").unlink(missing_ok=True)  # jamais le réglage d'une construction précédente (export Unreal)
    if BORNE_REGLAGE_TEINTES > 1.0 and json.loads(plan.read_text(encoding="utf-8")).get("reglages_teinte"):
        # Réglage de la teinte des sols AU RENDU (regler_teintes.py) : ÉTEINT par défaut depuis le 17/11/2026 (voir
        # BORNE_REGLAGE_TEINTES). S'il est rallumé : après la pose des éclairages, dans la scène « Jour voilé ».
        from moteur.eclairages import AMBIANCE_DE_REFERENCE
        lancer_blender(str(maquette), "--python", str(DOSSIER_SCRIPTS / "regler_teintes.py"),
                       "--", str(plan), str(dossier / "reglages_teinte.json"), AMBIANCE_DE_REFERENCE, str(BORNE_REGLAGE_TEINTES))
    return maquette


def rendre(maquette: str | Path, dossier_images: str | Path,
           qualite: str = "finale") -> list[Path]:
    """Fait calculer par Blender une image par caméra de la maquette."""
    dossier = Path(dossier_images)
    dossier.mkdir(parents=True, exist_ok=True)
    for ancienne in dossier.glob("vue-*.png"):
        ancienne.unlink()
    echantillons, pourcentage = QUALITES[qualite]
    lancer_blender(str(maquette), "--python", str(DOSSIER_SCRIPTS / "rendre.py"),
                   "--", str(dossier), str(echantillons), str(pourcentage))
    return sorted(dossier.glob("vue-*.png"))


def mesurer(maquette: str | Path, sortie_json: str | Path) -> dict:
    """Fait mesurer par Blender chaque objet de la maquette (utilisé par les tests)."""
    lancer_blender(str(maquette), "--python", str(DOSSIER_SCRIPTS / "mesurer.py"),
                   "--", str(sortie_json))
    return json.loads(Path(sortie_json).read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit la maquette Blender d'un logement.")
    parser.add_argument("logement", help="chemin du fichier logement.json")
    parser.add_argument("sortie", help="dossier où écrire construction.json, maquette.blend et images/")
    parser.add_argument("--sans-images", action="store_true", help="ne pas calculer les images")
    parser.add_argument("--brouillon", action="store_true", help="images petites et rapides")
    args = parser.parse_args()
    try:
        maquette = construire(args.logement, args.sortie)
        print(f"Maquette prête : {maquette}")
        if not args.sans_images:
            print("Calcul des images (quelques minutes)…")
            qualite = "brouillon" if args.brouillon else "finale"
            for image in rendre(maquette, Path(args.sortie) / "images", qualite):
                print(f"Image prête : {image}")
    except Exception as erreur:
        sys.exit(f"Échec : {erreur}")


if __name__ == "__main__":
    main()
