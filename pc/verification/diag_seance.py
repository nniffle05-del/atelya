r"""DIAGNOSTIC (28/11/2026, « accélérer le film ») : pourquoi la même vue sort-elle un peu plus sombre en séance ?

    python pc/verification/diag_seance.py <sortie> [variantes…]      (par pc/verification/film_accelerer.sh diag)

La vue de référence (app-004, niveau parquet004q, photo 09) est rejouée dans UNE séance aux réglages EXACTS du film de
référence tourné à l'ancienne (exposition et balance imposées : aucun essai du photographe), en plusieurs variantes :
  v0  préparation puis rendu ;                      v1  le même rendu une seconde fois ;
  v2  niveau RECHARGÉ depuis le disque puis rendu ;  v3  le même après 60 s d'attente ;
  nanite0  la géométrie fine (Nanite) coupée dans la séance (l'ancienne manière y renonce pour 65 matières sans le dire).
Chaque image est comparée point par point à la référence à l'ancienne.
"""
import json
import shutil
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "unreal"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np  # noqa: E402

import seance_unreal as s  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

NOM, PHOTO = "parquet004q", "photo-09"
L = RACINE.parent / "atelya" / "b2" / "lumiere-film" / "accelerer"
REFERENCE = L / "ancienne" / "app-004" / f"vue-{PHOTO}.png"
ANCIEN_FILM = {"exposition": -5.129, "gain": [0.9943, 0.9966, 1.0537]}  # (journal de la référence : la préparation du film)
PAQUET = s.STUDIO / "Paquets" / NOM
DOSSIER = f"jour_voile-lumen_max-{PHOTO}"
RENDUS = s.STUDIO / "Paquets" / "rendus" / NOM
SCRIPTS = s.PROJET.parent / "Scripts"


def vue(sortie: Path, nom: str) -> None:
    x, y, w, h = json.loads((PAQUET / "trajet.json").read_text(encoding="utf-8"))["rognage"]
    images = sorted((RENDUS / DOSSIER).glob("image-*.png"))
    image = lire_image(images[len(images) // 2])[y:y + h, x:x + w]
    ecrire_image(sortie / f"{nom}.png", image)
    ref = lire_image(REFERENCE)
    d = np.abs(ref.astype(int) - image.astype(int)).max(2)
    print(f"{nom} : écart moyen {d.mean():.3f}, au pire {d.max()}, points > 2 : {100 * (d > 2).mean():.2f} %, > 8 : "
          f"{100 * (d > 8).mean():.2f} %, clarté {image.mean() - ref.mean():+.3f}", flush=True)


def ok(r: dict, quoi: str) -> None:
    for l in r.get("lignes", []):
        if "ATELYA niveau" in l:
            print("   ", l)
    if not r["ok"]:
        raise SystemExit(f"PLANTÉ : {quoi} : {r['erreur'][-1200:]}")


def rendre(sortie: Path, nom: str) -> None:
    for ancienne in (RENDUS / DOSSIER).glob("image-*.png"):
        ancienne.unlink()
    debut = time.time()
    ok(s.rendre(NOM, "Rendu"), f"rendu {nom}")
    print(f"   rendu en {time.time() - debut:.0f} s")
    vue(sortie, nom)


def main() -> int:
    sortie = Path(sys.argv[1])
    variantes = sys.argv[2:] or ["v0", "v1", "v2", "v3"]
    sortie.mkdir(parents=True, exist_ok=True)
    shutil.copy2(L / "nouvelle" / "app-004" / f"trajet-{PHOTO}.json", PAQUET / "trajet.json")
    reglage = RENDUS / f"reglage-{DOSSIER}.json"
    reglage.write_text(json.dumps({**json.loads(reglage.read_text(encoding="utf-8")), **ANCIEN_FILM}, indent=1), encoding="utf-8")
    for f in ("preparer_cinematique.py",):
        shutil.copy2(RACINE / "moteur" / "unreal" / f, SCRIPTS / f)
    shutil.copy2(Path(__file__).with_name("diag_seance_recharger.py"), SCRIPTS / "diag_seance_recharger.py")
    shutil.copy2(Path(__file__).with_name("diag_seance_console.py"), SCRIPTS / "diag_seance_console.py")
    s.ouvrir()
    try:
        ok(s.script(SCRIPTS / "preparer_cinematique.py", PAQUET.as_posix(), NOM, (PAQUET / "trajet.json").as_posix(), reglage.as_posix()),
           "préparation")
        if "v0" in variantes:
            rendre(sortie, "v0")
        if "v1" in variantes:
            rendre(sortie, "v1")
        if "nanite0" in variantes:  # la géométrie fine (Nanite) coupée : tous les objets en version simplifiée
            ok(s.script(SCRIPTS / "diag_seance_console.py", "r.Nanite", "0"), "console")
            rendre(sortie, "nanite0")
            ok(s.script(SCRIPTS / "diag_seance_console.py", "r.Nanite", "1"), "console")
        if "v2" in variantes or "v3" in variantes:
            ok(s.script(SCRIPTS / "diag_seance_recharger.py", NOM), "rechargement")
            if "v2" in variantes:
                rendre(sortie, "v2")
            if "v3" in variantes:
                time.sleep(60)
                rendre(sortie, "v3")
    finally:
        s.fermer()
    return 0


if __name__ == "__main__":
    sys.exit(main())
