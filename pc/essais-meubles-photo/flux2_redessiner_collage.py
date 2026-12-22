# Essai 5, passe B : la zone du collage (tout ce qui vient des photos, élargi) est REDESSINÉE d'un seul tenant, sous un masque
# large et progressif ; le reste de la façade (déjà cohérent) reste tel quel. On part du collage (débruitage < 1) : l'IA garde
# à peu près les fenêtres et balcons des photos, mais aligne les étages et les corniches sur la façade qui l'entoure.
import sys, json, time, uuid
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo")
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier")
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import flux2_completer_vue as fc
import flux2_restaurer_vue as fr

O = Path("C:/Atelya-Essais/vue-ia/essai5"); O.mkdir(parents=True, exist_ok=True)
T = "C:/Atelya-Essais/vue-ia/essai3/d10/"
y0, y1, x0, x1 = json.load(open("C:/Atelya-Essais/vue-ia/essai4/toiles-ia/zone.json"))["zone"]
L, H = 1392, 896
CONSIGNE = ("One single coherent facade of a Parisian Haussmann apartment building across the street, seen straight on, soft "
            "overcast daylight. Redraw the middle part so that it belongs to the same building: its floors, continuous "
            "horizontal cornices and balconies line up exactly with the rest of the facade, same window size and spacing, "
            "every window complete with frame and sill, crisp wrought-iron balconies. Warm cream limestone, sharp details. "
            "No patches, no white halos, no cut windows, no floating pieces, no sky, no people, no text, no signs, no cars.")


def masque_collage() -> np.ndarray:
    """Où sont les morceaux tirés des photos (la partie non floue de la toile de l'essai 3 à 10 m), élargie et fondue."""
    zone = fr.affichee(np.asarray(Image.open(T + "toile-facade-est.png").convert("RGBA")))[y0:y1, x0:x1]
    g = cv2.cvtColor(zone, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    m = cv2.blur(g, (9, 9)); d = np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - m * m, 0))
    flou = cv2.dilate(cv2.morphologyEx((d < 0.02).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)), np.ones((9, 9), np.uint8)) > 0
    photo = cv2.resize((~flou).astype(np.uint8), (L, H), interpolation=cv2.INTER_NEAREST)
    # ne garder que le gros morceau (pas les points isolés), puis un rectangle élargi de ~2 m autour, bords fondus
    n, lab, st, _ = cv2.connectedComponentsWithStats(photo)
    gros = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x, y, w, h = st[gros, :4]
    marge = int(0.12 * L)
    r = np.zeros((H, L), np.float32)
    r[max(0, y - marge):min(H, y + h + marge), max(0, x - marge):min(L, x + w + marge)] = 1
    r = cv2.GaussianBlur(r, (0, 0), marge / 3)
    return np.clip(r * 1.3, 0, 1), (x, y, w, h)


def tirer(nom_src: str, nom_masque: str, graine: int, d: float, refs: tuple = ()) -> tuple[np.ndarray, float]:
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": CONSIGNE, "clip": ["2", 0]}},
        "5": {"class_type": "LoadImage", "inputs": {"image": nom_src}},
        "6": {"class_type": "LoadImageMask", "inputs": {"image": nom_masque, "channel": "red"}},
        "7": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "8": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["4", 0], "latent": ["7", 0]}},
        "9": {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["7", 0], "mask": ["6", 0]}},
    }
    cond = ["8", 0]
    for k, nom in enumerate(refs):
        a, b, c = f"20{k}", f"21{k}", f"22{k}"
        g[a] = {"class_type": "LoadImage", "inputs": {"image": nom}}
        g[b] = {"class_type": "VAEEncode", "inputs": {"pixels": [a, 0], "vae": ["3", 0]}}
        g[c] = {"class_type": "ReferenceLatent", "inputs": {"conditioning": cond, "latent": [b, 0]}}
        cond = [c, 0]
    g.update({
        "10": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "11": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": cond, "negative": ["10", 0],
                                                    "latent_image": ["9", 0], "seed": graine, "steps": 8, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": d}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "atelya-essai5"}},
    })
    debut = time.time()
    ident = fc.lire(f"{fc.SERVICE}/prompt", {"prompt": g, "client_id": "atelya"})["prompt_id"]
    while True:
        h = fc.lire(f"{fc.SERVICE}/history/{ident}")
        if ident in h:
            s = h[ident]["outputs"]["13"]["images"][0]
            break
        time.sleep(1.5)
    return np.asarray(Image.open(fc.SORTIES / s.get("subfolder", "") / s["filename"]).convert("RGB")), time.time() - debut


if __name__ == "__main__":
    src = sys.argv[1]
    m, boite = masque_collage()
    print("morceau des photos (x, y, l, h) :", boite, flush=True)
    Image.fromarray((m * 255).astype(np.uint8)).save(fc.ENTREES / "atelya-essai5-masque.png")
    Image.fromarray((m * 255).astype(np.uint8)).save(O / "masque.png")
    base = np.asarray(Image.open(src).convert("RGB").resize((L, H), Image.LANCZOS)).astype(np.float32)
    # le collage est FONDU (flou) dans le guide : l'IA y voit où sont les fenêtres claires et sombres, pas les morceaux à recopier
    flou = cv2.GaussianBlur(base, (0, 0), 10)
    guide = base * (1 - m[..., None]) + flou * m[..., None]
    Image.fromarray(guide.astype(np.uint8)).save(fc.ENTREES / "atelya-essai5-src.png")
    Image.fromarray(guide.astype(np.uint8)).save(O / "guide-flou.png")
    refs = ()
    if "--photos" in sys.argv:
        for n in ("photo-07", "photo-12"):
            im = Image.open(f"C:/Atelya-Essais/vue-ia/essai3/photos-ia/{n}.png").convert("RGB")
            im.save(fc.ENTREES / f"atelya-essai5-{n}.png"); refs += (f"atelya-essai5-{n}.png",)
    suffixe = "-photos" if refs else ""
    for g_, d in [(int(a), float(b)) for a, b in (x.split(":") for x in sys.argv[2:] if ":" in x)]:
        im, t = tirer("atelya-essai5-src.png", "atelya-essai5-masque.png", g_, d, refs)
        im = im.astype(np.float32)
        out = (base * (1 - m[..., None]) + im * m[..., None]).astype(np.uint8)  # hors masque : exactement l'image de départ
        Image.fromarray(out).save(O / f"flou-g{g_}-d{int(d * 100)}{suffixe}.png")
        print(g_, d, round(t), flush=True)
