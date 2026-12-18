"""ESSAI, étape 2 : les 4 canapés (un par photo, puis le mélange des trois). S'arrête au premier échec."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RACINE), str(RACINE / "outils" / "atelier")]
import fabriquer as fab  # noqa: E402

ICI = fab.ATELIER / "app-004" / "fabriques" / "essai-plusieurs-photos"
ESSAIS = {"photo-07": ["photo-07"], "melange": ["photo-07", "photo-02", "photo-04"], "photo-02": ["photo-02"], "photo-04": ["photo-04"]}


def noter(t):
    with open(ICI / "journal.txt", "a", encoding="utf-8") as f:
        f.write(time.strftime("%d/%m %H:%M ") + t + "\n")
    print(t, flush=True)


def main():
    voulus = sys.argv[1:] or list(ESSAIS)
    comfy = fab.lancer_comfyui()
    try:
        for cle in voulus:
            while fab.blender_ouvert():
                noter("Blender est ouvert : j'attends qu'il soit fermé")
                time.sleep(60)
            noms = []
            for v in ESSAIS[cle]:
                noms.append(f"essai-canape-{v}.png")
                shutil.copy(ICI / f"canape-{v}.png", fab.COMFY / "ComfyUI" / "input" / noms[-1])
            debut, tmax, mmax = time.time(), 0, 0
            log = ICI / f"calcul-{cle}.log"
            with open(log, "w", encoding="utf-8") as f:
                p = subprocess.Popen([sys.executable, "pc/essais-meubles-photo/comfyui_trellis2.py", ",".join(noms),
                                      f"atelya/essai-canape-{cle}"], cwd=RACINE, stdout=f, stderr=subprocess.STDOUT)
                while p.poll() is None:
                    t, m = fab.carte()
                    tmax, mmax = max(tmax, t), max(mmax, m)
                    time.sleep(5)
            sorties = sorted((fab.COMFY / "ComfyUI" / "output" / "atelya").glob(f"essai-canape-{cle}_*.glb"), key=lambda f: f.stat().st_mtime)
            if p.returncode != 0 or not sorties or sorties[-1].stat().st_mtime < debut:
                noter(f"PLANTÉ canapé {cle} après {time.time() - debut:.0f} s, code={p.returncode} (voir {log.name})")
                return 1
            shutil.copy(sorties[-1], ICI / f"canape-{cle}.glb")
            noter(f"canapé {cle} fini en {time.time() - debut:.0f} s, dimensions {fab.dimensions_du_glb(ICI / f'canape-{cle}.glb')}, "
                  f"carte {tmax} °C au plus, {mmax} Mo")
        noter("code=0")
        return 0
    finally:
        if comfy is not None:
            comfy.terminate()


sys.exit(main())
