r"""L'ÉTAT DES LIEUX (29/11/2026) : CHAQUE photo du client à côté de l'image du FILM prise du même endroit, une image par photo.

    ..\atelya\.venv\Scripts\python.exe pc\verification\planches_etat_des_lieux.py [app-001 app-002 app-004]

Lit ..\atelya\b2\etat-des-lieux\<logement>\ (sorties de pc/verification/etat_des_lieux.sh : la chaîne d'Atelya puis les vues
depuis la place des photos) ; écrit ..\atelya\b2\etat-des-lieux\planches\<logement>-<photo>.jpg (la photo | l'image du film)
et, par logement, <logement>-toutes.jpg. Une photo qu'Atelya n'a pas su placer avec certitude n'a pas d'image du film :
sa case le dit (c'est un constat de l'état des lieux, pas un oubli).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from moteur.images import ecrire_image, lire_image  # noqa: E402

S = RACINE.parent / "atelya" / "b2" / "etat-des-lieux"
LARGEUR = 900


def texte(image, mots, x, y, taille=0.6, couleur=(60, 60, 60), gras=1):
    cv2.putText(image, mots, (x, y), cv2.FONT_HERSHEY_SIMPLEX, taille, couleur, gras, cv2.LINE_AA)


def _case(film: np.ndarray | None, h: int, raison: str) -> np.ndarray:
    if film is not None:
        return cv2.resize(film, (LARGEUR, h), interpolation=cv2.INTER_AREA)
    case = np.full((h, LARGEUR, 3), 235, np.uint8)
    texte(case, "pas d'image du film :", 30, h // 2 - 16, 0.8, (40, 40, 200), 2)
    texte(case, raison[:70], 30, h // 2 + 20, 0.6, (40, 40, 200), 1)
    return case


def paire(cas: str, nom: str, photo: np.ndarray, film: np.ndarray | None, piece: str, raison: str,
          avant: np.ndarray | None = None, trois: bool = False) -> np.ndarray:
    """Deux colonnes (la photo | le film), ou trois avec `trois` (la photo | le film AVANT | le film aujourd'hui)."""
    h = int(round(photo.shape[0] * LARGEUR / photo.shape[1]))
    blanc = np.full((h, 10, 3), 255, np.uint8)
    colonnes = [cv2.resize(photo, (LARGEUR, h), interpolation=cv2.INTER_AREA)]
    titres = [f"{cas}  {nom}  ({piece})    la photo du client (le modele)"]
    if trois:
        colonnes += [blanc, _case(avant, h, "pas d'image d'avant pour cette photo")]
        titres.append("le film AVANT")
    colonnes += [blanc, _case(film, h, raison)]
    titres.append("le film AUJOURD'HUI" if trois else "l'image du FILM d'Atelya, prise du meme endroit")
    bandeau = np.full((34, len(titres) * LARGEUR + 10 * (len(titres) - 1), 3), 255, np.uint8)
    for k, titre in enumerate(titres):
        texte(bandeau, titre, 6 + k * (LARGEUR + 10), 23)
    return np.concatenate([bandeau, np.concatenate(colonnes, 1)], 0)


def main() -> int:
    # --dossier <tournage de la semaine> : au lieu de l'état des lieux du 29/11 ; --avant <autre dossier, même rangement> : trois
    # colonnes « la photo | le film AVANT | le film aujourd'hui » (la planche du message du jour à NT)
    arguments = sys.argv[1:]
    base, avant_d = S, None
    for option in ("--dossier", "--avant"):
        if option in arguments:
            k = arguments.index(option)
            valeur = Path(arguments[k + 1]).resolve()
            base, avant_d = (valeur, avant_d) if option == "--dossier" else (base, valeur)
            del arguments[k:k + 2]
    cas_demandes = arguments or ["app-001", "app-002", "app-004"]
    sortie = base / "planches"
    sortie.mkdir(parents=True, exist_ok=True)
    for cas in cas_demandes:
        d = base / cas
        fiche_f = d / "cameras-photos-affinees.json"
        fiche = json.loads((fiche_f if fiche_f.is_file() else d / "cameras-photos-seul.json").read_text(encoding="utf-8"))
        dossier = RACINE / fiche["photos"]
        photos = sorted(p for p in dossier.iterdir() if p.stem.startswith("photo-") and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        toutes, faites = [], 0
        for p in photos:
            nom = p.stem
            vue = d / "vues" / f"vue-{nom}.png"
            film = lire_image(vue) if vue.is_file() else None
            camera = fiche["cameras"].get(nom) or {}
            piece = camera.get("piece") or "piece inconnue"
            if nom in fiche["cameras"]:
                raison = "vue pas encore tournee"
            else:
                raison = "Atelya n'a pas su placer cette photo avec certitude"
            vue_avant = avant_d / cas / "vues" / f"vue-{nom}.png" if avant_d is not None else None
            image = paire(cas, nom, lire_image(p), film, str(piece), raison,
                          avant=lire_image(vue_avant) if vue_avant is not None and vue_avant.is_file() else None, trois=avant_d is not None)
            ecrire_image(sortie / f"{cas}-{nom}.jpg", image)
            toutes.append(image)
            faites += film is not None
        large = max(i.shape[1] for i in toutes)
        ecrire_image(sortie / f"{cas}-toutes.jpg", np.concatenate([i if i.shape[1] == large else cv2.copyMakeBorder(
            i, 0, 0, 0, large - i.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for i in toutes], 0))
        print(f"{cas} : {len(photos)} photos, {faites} avec leur image du film : {sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
