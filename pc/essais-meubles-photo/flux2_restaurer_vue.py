"""ESSAI SEULEMENT, 2e passe (décision de NT, carte du 22/12/2026, 15 h 17 : « Oui, en gardant le même immeuble » : l'IA repeint
AUSSI ce que les photos montrent ; on contrôle que les étages, fenêtres et balcons visibles restent à leur place ; les couleurs
sont supposées). FLUX.2 [klein] 4B dans ComfyUI (outil à part, sur le PC, 127.0.0.1:8188). Rien ne sort du PC.

1. GUIDE : la toile d'une fenêtre (déjà redressée de face par moteur/vue_dehors, ce que la vitre laisse voir), en couleurs
   affichées, trous des montants bouchés (OpenCV), tons clairs assombris et contraste local relevé pour faire ressortir les lignes.
2. RESTAURER au même cadrage : le guide en image de référence, plusieurs tirages (graines).
3. CONTRÔLER : profils des lignes horizontales (étages, corniches, balcons) et verticales (fenêtres) du tirage contre ceux du guide,
   sur ce que la photo voit. Un tirage dont les lignes ne suivent pas le guide est rejeté.
4. ÉTENDRE le meilleur tirage vers les côtés, le bas et le haut (morceaux recouvrants, masque), sans cadre de fenêtre.
5. Rendre la toile dans le codage d'Unreal (moteur/vue_dehors : clarté avant pellicule / FORCE_TOILE), à la taille de la toile,
   ou plus grande (marges dites dans le .json, en points de toile).

    python pc/essais-meubles-photo/flux2_restaurer_vue.py <toile.png> <dossier de sortie> [--tirages 8] [--cotes 0.5] [--bas 0.4]
        [--haut 0.15] [--clarte 0.80] [--saturation 1.15]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(ICI))
import flux2_completer_vue as fc  # noqa: E402

RESTAURER = ("Restore this photograph of the facade of the Parisian apartment building across the street, seen straight on. Keep "
             "exactly the same building: same number of floors, same floor heights, same windows, balconies and cornices at the same "
             "places as in the reference image. Remove any window frame, mullion, curtain or railing in the foreground. Normal "
             "exposure, soft overcast daylight, sharp realistic photo, natural colours of cream limestone and grey zinc. No people, "
             "no text, no signs, no logos, no plates.")
ETENDRE = ("Realistic photograph of the facade of a Parisian apartment building across a street, seen straight on, overcast "
           "daylight, cream limestone, tall windows with wrought-iron balconies. Continue the same building with the same floors, "
           "colours and light. No window frame, no foreground, no people, no text, no signs, no logos, no plates, no trees.")


def affichee(rvba: np.ndarray) -> np.ndarray:
    from moteur import pellicule_unreal, photographe, vue_dehors
    lin = vue_dehors._lineaire(rvba[..., :3]) * vue_dehors.FORCE_TOILE
    a = pellicule_unreal.affiche(lin.reshape(-1, 3), photographe.PELLICULE, **photographe.PELLICULE_COULEURS)
    return (np.clip(np.asarray(a).reshape(rvba.shape[0], rvba.shape[1], 3), 0, 1) * 255 + 0.5).astype(np.uint8)


def guide(rvb: np.ndarray, vu: np.ndarray) -> np.ndarray:
    """Trous bouchés, clairs assombris (gamma), contraste local (CLAHE sur la clarté)."""
    trous = (~vu).astype(np.uint8) * 255
    plein = cv2.inpaint(rvb, trous, 5, cv2.INPAINT_TELEA)
    f = (plein.astype(np.float32) / 255.0) ** 2.2
    f = (f - f.min()) / max(1e-6, f.max() - f.min())
    lab = cv2.cvtColor((f * 255).astype(np.uint8), cv2.COLOR_RGB2LAB)
    lab[..., 0] = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(6, 6)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)


def profils(rvb: np.ndarray, poids: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    g = cv2.cvtColor(rvb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1)) * poids
    gx = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) * poids
    lig = gy.sum(1) / np.maximum(poids.sum(1), 1)
    col = gx.sum(0) / np.maximum(poids.sum(0), 1)
    return lig, col


def accord(a: np.ndarray, b: np.ndarray, decal_max: int) -> tuple[float, int]:
    """Corrélation des deux profils au décalage 0, et le décalage (en points) qui les accorde le mieux."""
    a = (a - a.mean()) / (a.std() + 1e-6)
    b = (b - b.mean()) / (b.std() + 1e-6)
    n = len(a)
    meilleurs = []
    for d in range(-decal_max, decal_max + 1):
        x, y = (a[max(0, d):n + min(0, d)], b[max(0, -d):n - max(0, d)])
        meilleurs.append((float((x * y).mean()), d))
    zero = next(c for c, d in meilleurs if d == 0)
    return zero, max(meilleurs)[1]


def tirer(image_ref: str, l: int, h: int, graine: int, consigne: str, debruitage: float = 1.0) -> tuple[np.ndarray, float]:
    """debruitage < 1 : on PART du guide (son cadrage est gardé) ; 1 : image neuve, le guide n'est qu'une référence
    (passe 1 du 22/12 : l'IA dessinait alors un immeuble entier, recadré, aucun tirage ne suivait les lignes)."""
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-4b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_4b.safetensors", "type": "flux2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": consigne, "clip": ["2", 0]}},
        "5": {"class_type": "LoadImage", "inputs": {"image": image_ref}},
        "7": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "8": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["4", 0], "latent": ["7", 0]}},
        "9": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": l, "height": h, "batch_size": 1}},
        "10": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "11": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["8", 0], "negative": ["10", 0],
                                                    "latent_image": ["9", 0] if debruitage >= 1 else ["7", 0], "seed": graine,
                                                    "steps": 4 if debruitage >= 1 else 8, "cfg": 1.0,
                                                    "sampler_name": "euler", "scheduler": "simple", "denoise": debruitage}},
        "12": {"class_type": "VAEDecode", "inputs": {"samples": ["11", 0], "vae": ["3", 0]}},
        "13": {"class_type": "SaveImage", "inputs": {"images": ["12", 0], "filename_prefix": "atelya-restaure"}},
    }
    debut = time.time()
    ident = fc.lire(f"{fc.SERVICE}/prompt", {"prompt": g, "client_id": "atelya"})["prompt_id"]
    while True:
        hist = fc.lire(f"{fc.SERVICE}/history/{ident}")
        if ident in hist:
            s = hist[ident]["outputs"]["13"]["images"][0]
            break
        time.sleep(1.5)
    im = np.asarray(Image.open(fc.SORTIES / s.get("subfolder", "") / s["filename"]).convert("RGB"))
    return im, time.time() - debut


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("toile", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--tirages", type=int, default=8)
    ap.add_argument("--largeur", type=int, default=1024)
    ap.add_argument("--cotes", type=float, default=0.5)
    ap.add_argument("--bas", type=float, default=0.4)
    ap.add_argument("--haut", type=float, default=0.15)
    ap.add_argument("--clarte", type=float, default=0.80, help="clarté affichée visée pour la médiane de la vue")
    ap.add_argument("--saturation", type=float, default=1.15)
    ap.add_argument("--choix", type=int, default=None, help="la graine retenue (sinon : le meilleur accord)")
    ap.add_argument("--debruitage", type=float, nargs="*", default=[1.0],
                    help="une valeur par tirage, répétée en boucle (< 1 : partir du guide)")
    a = ap.parse_args()
    from moteur import vue_dehors
    o = a.sortie
    o.mkdir(parents=True, exist_ok=True)
    rvba = np.asarray(Image.open(a.toile).convert("RGBA"))
    h0, w0 = rvba.shape[:2]
    vu = rvba[..., 3] >= 250
    rvb = affichee(rvba)
    gd = guide(rvb, vu)
    L = a.largeur
    H = int(round(L * h0 / w0 / 16)) * 16
    Image.fromarray(gd).save(o / "guide.png")
    Image.fromarray(gd).resize((L, H), Image.LANCZOS).save(fc.ENTREES / "atelya-guide.png")
    poids = cv2.resize(vu.astype(np.float32), (L, H), interpolation=cv2.INTER_AREA)
    pl, pc = profils(np.asarray(Image.fromarray(gd).resize((L, H), Image.LANCZOS)), poids)
    bilan = {"toile": str(a.toile), "taille_toile": [w0, h0], "taille_ia": [L, H], "tirages": []}
    temps = []
    for graine in range(1, a.tirages + 1):
        db = a.debruitage[(graine - 1) % len(a.debruitage)]
        deja = o / f"tirage-{graine}.png"
        if deja.exists():  # un tirage déjà fait (même graine, même réglage) : relu, pas refait
            im, t = np.asarray(Image.open(deja).convert("RGB")), 0.0
        else:
            im, t = tirer("atelya-guide.png", L, H, graine, RESTAURER, db)
        temps.append(t)
        if im.shape[:2] != (H, L):
            im = np.asarray(Image.fromarray(im).resize((L, H), Image.LANCZOS))
        Image.fromarray(im).save(o / f"tirage-{graine}.png")
        tl, tc = profils(im, poids)
        cl, dl = accord(pl, tl, H // 25)
        cc, dc = accord(pc, tc, L // 25)
        passe = cl >= 0.5 and cc >= 0.5 and abs(dl) <= H // 50 and abs(dc) <= L // 50
        bilan["tirages"].append({"graine": graine, "lignes": round(cl, 2), "decalage_lignes_px": dl, "colonnes": round(cc, 2),
                                 "decalage_colonnes_px": dc, "passe": passe, "temps_s": round(t, 1), "debruitage": db})
        print(bilan["tirages"][-1], flush=True)
    bons = [t for t in bilan["tirages"] if t["passe"]]
    choix = a.choix or max(bons or bilan["tirages"], key=lambda t: t["lignes"] + t["colonnes"])["graine"]
    bilan["retenu"] = choix
    coeur = np.asarray(Image.open(o / f"tirage-{choix}.png").convert("RGB"))
    # 4. ÉTENDRE (en points de l'image de l'IA), puis revenir aux points de la toile
    dx, db, dh = int(round(L * a.cotes)), int(round(H * a.bas)), int(round(H * a.haut))
    dx, db, dh = (v // 16 * 16 for v in (dx, db, dh))
    grand = np.zeros((dh + H + db, dx + L + dx, 3), np.uint8)
    trou = np.ones(grand.shape[:2], bool)
    grand[dh:dh + H, dx:dx + L] = coeur
    trou[dh:dh + H, dx:dx + L] = False
    # ce que la toile ne montre qu'EN FLOU (prolongement de la photo, montants bouchés) et qu'un tirage à demi débruité garde tel
    # quel (22/12, passe 2) : clair et sans détail -> à compléter aussi, comme le dehors de la toile
    gris = cv2.cvtColor(coeur, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    m1 = cv2.blur(gris, (9, 9))
    detail = np.sqrt(np.maximum(cv2.blur(gris * gris, (9, 9)) - m1 * m1, 0))
    flou = (detail < 0.025) & (m1 > 0.6)
    flou = cv2.morphologyEx(flou.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    flou = cv2.dilate(flou, np.ones((15, 15), np.uint8)) > 0
    trou[dh:dh + H, dx:dx + L] = flou
    bilan["part_floue_du_coeur"] = round(float(flou.mean()), 3)
    fc.CONSIGNE = ETENDRE
    cote = 1024
    GH, GW = grand.shape[:2]
    t0 = time.time()
    # par fenêtres carrées de 1024 qui recouvrent la moitié de l'image déjà faite : d'abord les côtés, puis le bas et le haut
    pas = cote // 2
    ys = sorted({0, max(0, GH - cote)} | set(range(0, max(1, GH - cote), pas)))
    xs = sorted({0, max(0, GW - cote)} | set(range(0, max(1, GW - cote), pas)))
    for y0 in ys:
        for x0 in xs:
            m = trou[y0:y0 + cote, x0:x0 + cote]
            if not m.any():
                continue
            morceau = grand[y0:y0 + cote, x0:x0 + cote]
            ph, pw = morceau.shape[:2]
            fait, _ = fc.completer_un_morceau(np.ascontiguousarray(morceau), m, 4, 7)
            if fait.shape[:2] != (ph, pw):
                fait = np.asarray(Image.fromarray(fait).resize((pw, ph), Image.LANCZOS))
            grand[y0:y0 + cote, x0:x0 + cote] = np.where(m[..., None], fait, morceau)
            trou[y0:y0 + cote, x0:x0 + cote] = False
    bilan["temps_extension_s"] = round(time.time() - t0, 1)
    bilan["temps_tirages_s"] = [round(t, 1) for t in temps]
    Image.fromarray(grand).save(o / "facade-ia.png")
    # 5. clarté et couleur, puis codage des toiles, aux points de la toile
    k = w0 / L
    tw, th = int(round(GW * k)), int(round(GH * k))
    pt = np.asarray(Image.fromarray(grand).resize((tw, th), Image.LANCZOS)).astype(np.float32) / 255.0
    lin = vue_dehors._lineaire((pt * 255).astype(np.uint8))
    y = np.median(lin @ np.array([0.2126, 0.7152, 0.0722]))
    vise = vue_dehors._lineaire(np.array([[int(a.clarte * 255)] * 3], np.uint8))[0, 0]
    gain = float(vise / max(y, 1e-4))
    aff = np.clip(vue_dehors._srgb(lin * gain).astype(np.float32) / 255.0, 0, 1)
    aff = vue_dehors.doser_la_vue(aff.reshape(-1, 3), densite=1.0, saturation=a.saturation).reshape(th, tw, 3)
    Image.fromarray((aff * 255 + 0.5).astype(np.uint8)).save(o / "facade-ia-dosee.png")
    lin_t = vue_dehors.couleur_avant_pellicule(aff.reshape(-1, 3)).reshape(th, tw, 3)
    code = np.dstack([vue_dehors._srgb(lin_t / vue_dehors.FORCE_TOILE), np.full((th, tw), 255, np.uint8)])
    Image.fromarray(code.astype(np.uint8), "RGBA").save(o / "toile-ia-grande.png")
    mx, mh = int(round(dx * k)), int(round(dh * k))
    Image.fromarray(code[mh:mh + h0, mx:mx + w0].astype(np.uint8), "RGBA").save(o / "toile-ia.png")
    bilan.update({"marges_toile_px": {"cotes": mx, "haut": mh, "bas": th - mh - h0}, "gain_clarte": round(gain, 3)})
    (o / "bilan.json").write_text(json.dumps(bilan, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: bilan[k] for k in ("retenu", "temps_extension_s", "marges_toile_px", "gain_clarte")}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
