"""ESSAI SEULEMENT, 3e passe (décision de NT du 22/12/2026, 15 h 17 : l'IA repeint toute la vue en gardant le même immeuble).
FLUX.2 [klein] 4B dans ComfyUI (outil à part, sur le PC). Rien ne sort du PC.

Le GUIDE est la fenêtre entière découpée dans la photo du client (pixels d'origine, montants, rideau et garde-corps compris), et
non la toile déjà découpée (passe 2 : l'IA restaurait des traînées). L'IA retire NOTRE fenêtre et montre l'immeuble de derrière,
au même cadrage (modification d'image : le guide, et d'autres photos de la même fenêtre, en références ; image neuve).

    python pc/essais-meubles-photo/flux2_vue_par_la_fenetre.py <sortie> <guide principal> [<autres guides>...] [--tirages 8]
        [--multi 3]   (les `multi` derniers tirages prennent tous les guides en références, les autres le principal seul)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import flux2_completer_vue as fc  # noqa: E402

CONSIGNE = ("Remove the window frame, the mullions, the glass reflections, the curtain and the wrought-iron railing in the "
            "foreground, and show the facade of the building across the street behind them, as if photographed through an open "
            "window. Keep exactly the same framing and keep the building exactly as it is: same floors, same balconies, same "
            "windows, at the same places. Correct exposure, soft overcast daylight, natural colours, sharp realistic photo. No "
            "people, no text, no signs.")


def tirer(guides: list[str], l: int, h: int, graine: int) -> tuple[np.ndarray, float]:
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": CONSIGNE, "clip": ["2", 0]}},
    }
    cond = ["4", 0]
    for k, nom in enumerate(guides):
        a, b, c = f"20{k}", f"21{k}", f"22{k}"
        g[a] = {"class_type": "LoadImage", "inputs": {"image": nom}}
        g[b] = {"class_type": "VAEEncode", "inputs": {"pixels": [a, 0], "vae": ["3", 0]}}
        g[c] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": cond, "latent": [b, 0]}}
        cond = [c, 0]
    g.update({
        "9": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": l, "height": h, "batch_size": 1}},
        "10": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "11": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": cond, "negative": ["10", 0],
                                                    "latent_image": ["9", 0], "seed": graine, "steps": 4, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "atelya-fenetre"}},
    })
    debut = time.time()
    ident = fc.lire(f"{fc.SERVICE}/prompt", {"prompt": g, "client_id": "atelya"})["prompt_id"]
    while True:
        hist = fc.lire(f"{fc.SERVICE}/history/{ident}")
        if ident in hist:
            s = hist[ident]["outputs"]["13"]["images"][0]
            break
        time.sleep(1.5)
    return np.asarray(Image.open(fc.SORTIES / s.get("subfolder", "") / s["filename"]).convert("RGB")), time.time() - debut


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("sortie", type=Path)
    ap.add_argument("guides", type=Path, nargs="+")
    ap.add_argument("--tirages", type=int, default=8)
    ap.add_argument("--multi", type=int, default=3)
    a = ap.parse_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    noms = []
    for k, chemin in enumerate(a.guides):
        nom = f"atelya-fenetre-guide-{k}.png"
        Image.open(chemin).convert("RGB").save(fc.ENTREES / nom)
        noms.append(nom)
    l, h = Image.open(a.guides[0]).size
    bilan = []
    for graine in range(1, a.tirages + 1):
        refs = noms if graine > a.tirages - a.multi else noms[:1]
        im, t = tirer(refs, l, h, graine)
        if im.shape[:2] != (h, l):
            im = np.asarray(Image.fromarray(im).resize((l, h), Image.LANCZOS))
        Image.fromarray(im).save(a.sortie / f"tirage-{graine}.png")
        bilan.append({"graine": graine, "references": len(refs), "temps_s": round(t, 1)})
        print(bilan[-1], flush=True)
    (a.sortie / "bilan.json").write_text(json.dumps(bilan, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
