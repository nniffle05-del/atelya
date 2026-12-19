r"""LES IMAGES DE RÉFÉRENCE DES MEUBLES, pour la recherche par image de 3D Warehouse (demande de NT, 19/12/2026).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\references.py <logement>     (appelé par preparer.py)

Chaque meuble des photos, découpé seul sur fond blanc, logo de l'agence effacé : <atelier>/<logement>/photos-reference/
<photo>-<numéro>.jpg. Quand son contour n'a pas été lu, le rectangle de la photo est gardé tel quel (un peu du décor autour) et le
nom finit par « -decor ». Rien n'est envoyé : l'atelier met l'image dans le presse-papiers, et c'est NT qui la colle sur le site
(les conditions de 3D Warehouse, § 2.6 c, interdisent d'y aller par programme).
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from vues_du_meuble import nom_de_reference  # noqa: E402


def sur_fond_blanc(bgra: np.ndarray) -> np.ndarray:
    a = bgra[..., 3:].astype(np.float32) / 255
    return np.round(bgra[..., :3] * a + 255 * (1 - a)).astype(np.uint8)


def main() -> int:
    import cv2
    import fabriquer as fab
    from poser_photos_lues import joindre_les_decoupes, objets_des_photos

    from moteur import filigrane
    from moteur.images import ecrire_image, lire_image

    L = sys.argv[1]
    ici = fab.ATELIER / L
    atelier = json.loads((ici / "atelier.json").read_text(encoding="utf-8"))
    objets = json.loads((ici / "objets-des-photos.json").read_text(encoding="utf-8"))
    d = RACINE.parent / "atelya" / "b2" / "semaine" / atelier["essai"] / L
    lus = objets_des_photos(json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8")), fab.LECTURES / L)
    joindre_les_decoupes(lus, fab.LECTURES / L)
    f = Path(next(iter(atelier["photos"].values()))["fichier"])
    noms = sorted(p.stem for p in f.parent.iterdir() if p.is_file() and p.suffix == f.suffix)
    marques = filigrane.des_photos(f.parent, "{nom}" + f.suffix, noms)
    sortie = ici / "photos-reference"
    sortie.mkdir(exist_ok=True)
    seuls = decor = 0
    with tempfile.TemporaryDirectory() as t:
        for photo, liste in objets.items():
            if photo not in atelier["photos"]:
                continue
            for o in liste:
                if not o.get("categorie"):
                    continue
                masque = next((x.get("masque") for x in lus.get(photo, []) if x.get("numero") == o.get("numero")), None)
                brut = Path(t) / "meuble.png"
                seul = fab.image_detouree(L, photo, {**o, "masque": masque}, brut, marques) == "alpha"
                image = lire_image(brut, cv2.IMREAD_UNCHANGED) if seul else lire_image(brut)
                for x in (True, False):  # (une seule des deux, même après une nouvelle lecture des photos)
                    (sortie / nom_de_reference(photo, o.get("numero"), x)).unlink(missing_ok=True)
                ecrire_image(sortie / nom_de_reference(photo, o.get("numero"), seul), sur_fond_blanc(image) if seul else image)
                seuls, decor = seuls + seul, decor + (not seul)
    print(f"{L} : {seuls} meuble(s) découpés sur fond blanc, {decor} avec un peu de décor → {sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
