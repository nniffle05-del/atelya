"""Essai de l'écran des photos SANS calcul lourd : la fiche des appareils de l'essai n30 tient lieu de calage.
Tout est copié dans le dossier temporaire ; le service tourne sur 127.0.0.1 seulement.
    python essai_ecran.py <logement> <dossier d'essai> [port]"""
import json
import shutil
import sys
import threading
import time
from pathlib import Path

DEPOT = Path(r"D:/Modélisation immobilière/atelya-code-carrelage")
sys.path.insert(0, str(DEPOT))
from moteur import service_verification as sv  # noqa: E402

L, ici = sys.argv[1], Path(sys.argv[2])
port = int(sys.argv[3]) if len(sys.argv) > 3 else 8790
ATELYA = Path(r"D:/Modélisation immobilière/atelya")
fiche = json.loads((ATELYA / f"b2/semaine/n30/{L}/cameras-photos-affinees.json").read_text(encoding="utf-8"))
logement = json.loads((ATELYA / f"b2/semaine/n30/{L}/logement-depart.json").read_text(encoding="utf-8"))
source_photos = Path(fiche["photos"]) if Path(fiche["photos"]).is_absolute() else (ATELYA / "b2" / fiche["photos"].split("b2/", 1)[1])
lecture, photos = ici / "lecture", ici / "photos"
if ici.exists():
    shutil.rmtree(ici)
lecture.mkdir(parents=True)
photos.mkdir()
for n in fiche["cameras"]:
    shutil.copyfile(source_photos / fiche["fichier"].format(nom=n), photos / fiche["fichier"].format(nom=n))
v = json.loads((ATELYA / f"b2/{L}/ecran-enchaine/verification.json").read_text(encoding="utf-8"))
v.update(logement=logement, doutes=[])
(lecture / "verification.json").write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
shutil.copyfile(ATELYA / f"b2/{L}/ecran-enchaine/plan.png", lecture / "plan.png")


def ranger(lg, journal):
    journal("  (essai : la fiche de n30 tient lieu de calage)")
    time.sleep(1)
    return fiche


e = sv.Enchainement(lecture, photos, ranger, journal=lambda *a: print(*a, flush=True))
serveur, adresse = sv.servir(e, port)
threading.Thread(target=serveur.serve_forever, daemon=True).start()
print("ADRESSE", adresse, flush=True)
while e.etape != "fini" or not e.fin_vue.is_set():
    time.sleep(0.5)
time.sleep(3)
serveur.shutdown()
print("FINI", flush=True)
