"""Le DÉCOR du film d'un logement dans Unreal : ce qu'on voit par les fenêtres et autour (18/11/2026).

Un seul endroit décide de ce décor, pour le film entier (outils/unreal/balade_unreal.py) ET pour les vues de mesure prises depuis
la place des photos du client (outils/unreal/vues_photos_unreal.py, pc/verification/panoramique_lumiere.py). Pourquoi : jusqu'au
18/11/2026 les vues de mesure étaient tournées SANS la vue par les fenêtres, sans les balcons, avec la vitre d'origine : on jugeait
la lumière sur des images qui n'étaient pas celles du film livré (remarque de NT : « il n'y a plus de vue »).

Le décor :
- la VRAIE VUE par les fenêtres, tirée des photos du client (outils/unreal/vue_dehors_photos.py), aux moments de jour seulement,
  et la vitre claire qui va avec ;
- les BALCONS du plan ;
- à défaut de vraie vue : le ciel photographié de l'éclairage, posé sur l'image (moteur/cinema/ciels.py).
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from moteur.cinema import ciels  # noqa: E402

STUDIO = Path("D:/Atelya-Unreal")
# La VRAIE VUE (étape 5, 13/11/2026) n'est posée qu'aux moments de JOUR : les photos d'annonce sont prises de jour.
MOMENTS_VUE = ("jour_soleil", "jour_voile")
BIBLIOTHEQUE_CIELS = RACINE.parent / "atelya" / "bibliotheque" / "ciels"


def ciel_photo(ambiance_id: str) -> dict | None:
    """Le ciel photographié de cet éclairage (moteur/cinema/ciels.py), copié au besoin dans un dossier SANS ACCENT pour Unreal."""
    reglage = ciels.ciel_photo(ambiance_id, (STUDIO / "Paquets" / "ciels").as_posix())
    if reglage is None:
        return None
    cible = Path(reglage["image"])
    if not cible.is_file():
        source = BIBLIOTHEQUE_CIELS / cible.name
        if not source.is_file():
            print(f"   (pas de ciel photographié : {source} absent)", flush=True)
            return None
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, cible)
    return reglage


def vues_par_les_fenetres(logement_json: Path, photos_json: Path | None, ambiance_id: str, dossier_vues: Path) -> list[dict]:
    """Les toiles de la vraie vue ([] hors des moments de jour, sans photos, ou si aucune photo ne voit dehors). <dossier_vues>
    doit être SANS ACCENT (Unreal y lit les images) et ne pas être effacé avant le rendu."""
    if not photos_json or ambiance_id not in MOMENTS_VUE:
        return []
    import vue_dehors_photos

    vues = vue_dehors_photos.preparer(Path(logement_json), Path(photos_json), Path(dossier_vues))
    # ESSAI (22/12/2026, FLUX.2) : des toiles refaites à part (même nom, même taille) remplacent celles qu'on vient de faire
    import os
    import shutil
    dossier_ia = os.environ.get("ATELYA_VUE_TOILES_IA")
    if dossier_ia:
        for v in vues:
            ia = Path(dossier_ia) / Path(v["image"]).name
            if ia.is_file():
                shutil.copyfile(ia, v["image"])
            # une toile refaite peut aussi changer de PLACE et de TAILLE (<id>.json : coin, largeur_cm, hauteur_cm), par
            # exemple une toile de fenêtre aussi grande que la façade entière (essai 7 de la vue d'app-004)
            geometrie = Path(dossier_ia) / f"{v.get('id')}.json"
            if geometrie.is_file():
                import json
                v.update({k: x for k, x in json.loads(geometrie.read_text(encoding="utf-8")).items()
                          if k in ("coin", "largeur_cm", "hauteur_cm")})
    return vues + tours_des_vues(json.loads(Path(logement_json).read_text(encoding="utf-8")), vues)


def tours_des_vues(logement: dict, vues: list[dict]) -> list[dict]:
    """L'épaisseur du mur et de la menuiserie autour de chaque vue, à la clarté de cette vue (moteur/vue_dehors.py, « le tour de la
    vue », 22/12/2026) : éclairée en plein par le ciel, elle sortait brûlée, une bande blanche au bord des vitres."""
    import cv2

    from moteur import vue_dehors
    from moteur.images import lire_image

    if not vue_dehors.TOUR_DE_LA_VUE_PEINT:
        return []
    lues: dict[str, float | None] = {}

    def clarte(vue: dict) -> float | None:
        if vue["image"] not in lues:
            image = lire_image(vue["image"], cv2.IMREAD_UNCHANGED)
            lues[vue["image"]] = (vue_dehors.clarte_de_la_vue(cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA))
                                  if image is not None and image.ndim == 3 and image.shape[2] == 4 else None)
        return lues[vue["image"]]

    ouvertures = {o["id"]: o for o in logement.get("ouvertures", [])}
    res = []
    for o in vue_dehors.ouvertures_vitrees(logement):
        siennes = [v for v in vues if str(v.get("id")).endswith(f"-par-{vue_dehors.nom_de_fichier(o['id'])}")]
        if any(str(v["id"]).startswith("lueur") for v in siennes):
            continue  # un voilage : sa lueur remplit la vitre
        dedans = (-float(o["n"][0]), float(o["n"][1]))  # la normale vers le logement, dans le repère d'Unreal
        communes = [v for v in vues if not v.get("fenetre")
                    and v["normale_vers_logement"][0] * dedans[0] + v["normale_vers_logement"][1] * dedans[1] > 0.9]
        for vue in siennes + communes:
            c = clarte(vue)
            if c is not None:
                res += vue_dehors.tour_vers_unreal(o, ouvertures[o["id"]], c)
                break
    return res


def reglage_du_decor(logement: dict, vues: list[dict], ambiance_id: str) -> dict:
    """Les réglages de la préparation Unreal (moteur/unreal/preparer_cinematique.py) qui posent ce décor."""
    return {"vues_dehors": vues, "verre_clair": bool(vues),
            # les BALCONS du plan (logement.json : balcons), construits dans la scène (13/11/2026)
            "balcons": logement.get("balcons", []), "hauteur_etage": logement.get("hauteur_sous_plafond", 2.5),
            # le ciel photographié est posé SUR L'IMAGE à la place de tout ce qui est « ciel » : il passait par-dessus la vraie vue
            # (translucide) et lui retirait ses couleurs (arbres gris, 13/11/2026) ; avec la vraie vue, pas de ciel photographié
            "ciel_photo": None if vues else ciel_photo(ambiance_id)}


def decor_du_film(logement_json: Path, photos_json: Path | None, ambiance_id: str, dossier_vues: Path) -> dict:
    """Tout le décor d'un coup, pour les vues de mesure : les mêmes réglages que le film entier."""
    logement = json.loads(Path(logement_json).read_text(encoding="utf-8"))
    vues = vues_par_les_fenetres(logement_json, photos_json, ambiance_id, dossier_vues)
    return reglage_du_decor(logement, vues, ambiance_id)
