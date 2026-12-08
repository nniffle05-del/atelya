"""Essai de l'écran de vérification (le plan, puis les photos) SANS calcul lourd : une fiche d'appareils déjà faite tient
lieu de calage. Tout est copié dans <dossier d'essai> : les vraies données ne sont pas touchées. Service sur 127.0.0.1.

    python pc/verification/essai_ecran_photos.py <dossier de lecture> <dossier des photos> <fiche .json> <dossier d'essai> [port]

<dossier de lecture> : verification.json et plan.png (ex. ..\\atelya\\b2\\app-002\\ecran-enchaine) ; <fiche> : une fiche
du calage (cameras-photos-seul.json ou cameras-photos-affinees.json d'un essai). S'arrête seul quand l'écran a fini.
"""
import json
import shutil
import sys
import threading
import time
from pathlib import Path

DEPOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DEPOT))
from moteur import service_verification as sv  # noqa: E402


def main() -> int:
    source, source_photos, chemin_fiche, ici = (Path(a) for a in sys.argv[1:5])
    port = int(sys.argv[5]) if len(sys.argv) > 5 else 8790
    fiche = json.loads(chemin_fiche.read_text(encoding="utf-8"))
    lecture, photos = ici / "lecture", ici / "photos"
    if ici.exists():
        shutil.rmtree(ici)
    lecture.mkdir(parents=True)
    shutil.copytree(source_photos, photos)
    for f in ("verification.json", "plan.png"):
        shutil.copyfile(source / f, lecture / f)

    def ranger(logement, journal):
        journal("  (essai : une fiche déjà faite tient lieu de calage)")
        time.sleep(1)
        return fiche

    e = sv.Enchainement(lecture, photos, ranger, journal=lambda *a: print(*a, flush=True))
    serveur, adresse = sv.servir(e, port)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    print("ADRESSE", adresse, flush=True)
    while not (e.etape == "fini" and e.fin_vue.is_set()):
        time.sleep(0.5)
    time.sleep(3)
    serveur.shutdown()
    print("FINI", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
