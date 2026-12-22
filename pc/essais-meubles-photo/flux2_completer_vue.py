"""ESSAI SEULEMENT (accord écrit de NT, carte du 22/12/2026, 13 h 04 : « Compléter avec une IA d'image ») : FLUX.2 [klein] 4B
(Black Forest Labs, Apache 2.0, fp8) complète une TOILE de la vue par les fenêtres là où les photos du client ne montrent rien
(derrière les montants, sur les côtés, en bas) ou sont brûlées en blanc. Tout se fait sur le PC, par ComfyUI (outil à part,
GPL-3, D:\\Atelya-Essais\\comfyui), qui doit déjà tourner (127.0.0.1:8188, `--disable-auto-launch`). Rien ne sort du PC.

RÈGLES (NT et coordinateur, 22/12) : les vrais pixels de la photo sont RECOLLÉS par-dessus le résultat (l'IA ne change jamais ce
que la photo montre : contrôlé par mesure) ; même immeuble, mêmes teintes ; rien de flatteur ajouté ; pas de texte, d'enseigne,
de personne ni de plaque lisible (dit dans la consigne).

    python pc/essais-meubles-photo/flux2_completer_vue.py <toile.png> <sortie.png> [--etapes 4] [--graine 1]

La toile (moteur/vue_dehors : RVB = clarté avant pellicule / FORCE_TOILE, A = vue par une photo) est d'abord mise en couleurs
affichées (pellicule d'Unreal, comme le film), complétée par morceaux carrés de la hauteur de la toile (chaque morceau voit ce que les
précédents ont complété), puis remise dans le codage des toiles (vue_dehors.couleur_avant_pellicule).
"""
import argparse
import io
import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
SERVICE = "http://127.0.0.1:8188"
ENTREES = Path("D:/Atelya-Essais/comfyui/ComfyUI_windows_portable/ComfyUI/input")
SORTIES = Path("D:/Atelya-Essais/comfyui/ComfyUI_windows_portable/ComfyUI/output")
BRULE = 0.96  # un pixel affiché plus clair que ça sur ses trois couleurs : brûlé, la couleur n'y est pas connue
CONSIGNE = ("Realistic photograph of the facade of a Parisian Haussmann-style apartment building across a narrow street, seen "
            "straight on from a window on the upper floor, overcast daylight, soft even light, cream limestone walls, tall windows "
            "with white frames and black wrought-iron balconies, grey zinc roof. Same building, same floors, same colours as the "
            "visible parts. No people, no text, no signs, no logos, no trees, no sky change.")


def lire(url, corps=None, delai=120):
    donnees = None if corps is None else json.dumps(corps).encode("utf-8")
    req = urllib.request.Request(url, data=donnees, headers={"Content-Type": "application/json"} if donnees else {})
    with urllib.request.urlopen(req, timeout=delai) as r:
        return json.loads(r.read().decode("utf-8"))


def graphe(image: str, masque: str, etapes: int, graine: int) -> dict:
    """L'enchaînement de ComfyUI : modèles, consigne, image de départ en référence, bruit seulement sous le masque."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": CONSIGNE, "clip": ["2", 0]}},
        "5": {"class_type": "LoadImage", "inputs": {"image": image}},
        "6": {"class_type": "LoadImageMask", "inputs": {"image": masque, "channel": "red"}},
        "7": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "8": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["4", 0], "latent": ["7", 0]}},
        "9": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["7", 0], "mask": ["6", 0]}},
        "10": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "11": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["10", 0],
                                                    "latent_image": ["9", 0], "seed": graine, "steps": etapes, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "atelya-vue"}},
    }


def completer_un_morceau(rvb: np.ndarray, trou: np.ndarray, etapes: int, graine: int) -> tuple[np.ndarray, float]:
    """Un morceau carré (RVB 8 bits, trou booléen) → le même, complété sous le trou. Rend aussi le temps (s)."""
    nom = f"atelya-{uuid.uuid4().hex[:8]}"
    Image.fromarray(rvb).save(ENTREES / f"{nom}.png")
    Image.fromarray((trou * 255).astype(np.uint8)).save(ENTREES / f"{nom}-masque.png")
    debut = time.time()
    reponse = lire(f"{SERVICE}/prompt", {"prompt": graphe(f"{nom}.png", f"{nom}-masque.png", etapes, graine),
                                        "client_id": "atelya"})
    ident = reponse["prompt_id"]
    while True:
        h = lire(f"{SERVICE}/history/{ident}")
        if ident in h:
            sortie = h[ident]["outputs"]["13"]["images"][0]
            break
        time.sleep(2)
    duree = time.time() - debut
    image = np.asarray(Image.open(SORTIES / sortie.get("subfolder", "") / sortie["filename"]).convert("RGB"))
    if image.shape[:2] != rvb.shape[:2]:
        image = np.asarray(Image.fromarray(image).resize((rvb.shape[1], rvb.shape[0]), Image.LANCZOS))
    return image, duree


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("toile", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--etapes", type=int, default=4)
    ap.add_argument("--graine", type=int, default=1)
    ap.add_argument("--cote", type=int, default=1024, help="côté des morceaux carrés (multiple de 16)")
    ap.add_argument("--cotes", type=float, default=0.0, help="agrandir de chaque côté, en part de la largeur")
    ap.add_argument("--bas", type=float, default=0.0, help="agrandir vers le bas, en part de la hauteur")
    a = ap.parse_args()
    from moteur import vue_dehors

    rvba = np.asarray(Image.open(a.toile).convert("RGBA"))
    if a.cotes or a.bas:  # agrandir la toile : de chaque côté (part de sa largeur) et vers le bas (part de sa hauteur), à compléter
        h0, w0 = rvba.shape[:2]
        dx, dy = int(round(w0 * a.cotes)), int(round(h0 * a.bas))
        grand = np.zeros((h0 + dy, w0 + 2 * dx, 4), np.uint8)
        grand[:h0, dx:dx + w0] = rvba
        rvba = grand
    from moteur import pellicule_unreal, photographe
    lin = vue_dehors._lineaire(rvba[..., :3]) * vue_dehors.FORCE_TOILE
    aff = pellicule_unreal.affiche(lin.reshape(-1, 3), photographe.PELLICULE, **photographe.PELLICULE_COULEURS)
    rvb0 = (np.clip(np.asarray(aff).reshape(rvba.shape[0], rvba.shape[1], 3), 0, 1) * 255 + 0.5).astype(np.uint8)
    vue = rvba[..., 3] >= 250
    brule = (rvb0.astype(np.float32) / 255.0).min(2) >= BRULE
    trou = ~vue | brule
    h, w = trou.shape
    echelle = a.cote / h
    W = int(round(w * echelle / 16)) * 16
    petit = np.asarray(Image.fromarray(rvb0).resize((W, a.cote), Image.LANCZOS))
    petit_trou = np.asarray(Image.fromarray((trou * 255).astype(np.uint8)).resize((W, a.cote), Image.NEAREST)) > 127
    travail = petit.copy()
    reste = petit_trou.copy()
    temps = []
    pas = a.cote * 3 // 4
    for x0 in list(range(0, max(1, W - a.cote) + 1, pas)) + ([W - a.cote] if W > a.cote and (W - a.cote) % pas else []):
        x0 = max(0, min(x0, W - a.cote))
        morceau, t = travail[:, x0:x0 + a.cote], reste[:, x0:x0 + a.cote]
        if not t.any():
            continue
        fait, duree = completer_un_morceau(morceau, t, a.etapes, a.graine)
        temps.append(duree)
        travail[:, x0:x0 + a.cote] = np.where(t[..., None], fait, morceau)
        reste[:, x0:x0 + a.cote] = False
        print(f"morceau x={x0} : {duree:.0f} s", flush=True)
    grand = np.asarray(Image.fromarray(travail).resize((w, h), Image.LANCZOS))
    # LES VRAIS PIXELS DE LA PHOTO, RECOLLÉS : l'IA ne change rien de ce que la photo montre
    final = np.where(trou[..., None], grand, rvb0).astype(np.uint8)
    ecart = float(np.abs(final[~trou].astype(int) - rvb0[~trou].astype(int)).max()) if (~trou).any() else 0.0
    lin = vue_dehors.couleur_avant_pellicule(final.reshape(-1, 3).astype(np.float32) / 255.0).reshape(h, w, 3)
    codee = np.dstack([vue_dehors._srgb(lin / vue_dehors.FORCE_TOILE), np.full((h, w), 255, np.uint8)])
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(codee.astype(np.uint8), "RGBA").save(a.sortie)
    Image.fromarray(final).save(a.sortie.with_name(a.sortie.stem + "-affichee.png"))
    Image.fromarray(rvb0).save(a.sortie.with_name(a.sortie.stem + "-avant-affichee.png"))
    bilan = {"toile": str(a.toile), "taille": [w, h], "part_completee": round(float(trou.mean()), 3),
             "part_brulee": round(float((brule & vue).mean()), 3), "morceaux": len(temps),
             "temps_par_morceau_s": [round(t, 1) for t in temps], "ecart_max_sur_les_pixels_de_la_photo": ecart}
    a.sortie.with_suffix(".json").write_text(json.dumps(bilan, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bilan, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
