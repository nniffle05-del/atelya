r"""L'ÉTAT DES LIEUX (29/11/2026) : le DÉPÔT du client pour app-001 et app-002 (ses photos + la pièce de chaque photo).

    ..\atelya\.venv\Scripts\python.exe pc\verification\etat_des_lieux_depots.py

Pourquoi : au lancement, le client range chaque photo dans sa pièce au dépôt (décision de NT, 15/11/2026), dans le logiciel
interne. Ce logiciel n'existe pas ici : pour app-001 et app-002, ce fichier est écrit À LA MAIN à sa place (les pièces
désignées sur le plan, les mêmes que dans les bancs du 24 au 28/11 : pc/essais-cameras-seules/jumelles.py et
pieces_donnees.py). app-004 a son vrai dépôt (pièces dites par NT, 4 endroits pointés par lui à l'écran).
Écrit ..\atelya\b2\etat-des-lieux\depots\<logement>\ : copie des photos + pieces-des-photos.json. Les dossiers d'origine des
photos ne sont pas touchés (d'autres bancs s'en servent sans ce fichier : « Atelya seul »).
"""
import json
import shutil
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "pc" / "essais-cameras-seules"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PC = RACINE.parent / "atelya"
# la pièce de chaque photo, désignée sur le plan (photo-09 d'app-001 : un montage de gros plans, laissée sans pièce)
PIECES = {
    "app-001": {**{f"photo-{i:02d}": "sejour_1" for i in range(1, 8)}, "photo-08": "chambre_1", "photo-10": "chambre_2",
                "photo-11": "chambre_2", "photo-12": "salle_d_eau_1"},
    "app-002": {**{f"photo-{i:02d}": "sejour_1" for i in (1, 3, 4, 5, 6, 7)}, "photo-02": "entree_1", "photo-08": "cuisine_1",
                "photo-09": "cuisine_1", "photo-10": "chambre_1", "photo-11": "chambre_1", "photo-12": "salle_d_eau_2",
                "photo-13": "salle_d_eau_2", "photo-14": "chambre_2", "photo-15": "chambre_2"},
}


def main() -> int:
    for cas, pieces in PIECES.items():
        source, cible = PC / "photos-clients" / cas / "photos", PC / "b2" / "etat-des-lieux" / "depots" / cas
        cible.mkdir(parents=True, exist_ok=True)
        photos = sorted(p for p in source.iterdir() if p.stem.startswith("photo-") and p.suffix.lower() in (".png", ".jpg", ".jpeg"))
        for p in photos:
            shutil.copy2(p, cible / p.name)
        inconnues = [n for n in pieces if n not in {p.stem for p in photos}]
        if inconnues:
            print(f"PLANTÉ : {cas} : pièces données pour des photos absentes : {inconnues}")
            return 1
        (cible / "pieces-des-photos.json").write_text(
            json.dumps({"pieces": pieces, "confirmees": sorted(pieces)}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{cas} : {len(photos)} photos, pièce donnée pour {len(pieces)} : {cible}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
