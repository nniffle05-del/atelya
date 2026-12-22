# Essai 5 : la toile commune de la façade est, d'après le tirage retenu.
# - la zone vue (essai 4) est remplacée par le tirage retenu (une seule façade, redessinée d'un seul tenant) ;
# - la toile est DEUX FOIS plus fine (1,5 cm par point au lieu de 3) : Unreal l'étire sur la même taille ;
# - mise en valeur de la vue SEULE : un peu plus chaude, plus contrastée (Unreal la rend plus plate : écart de clarté 21
#   contre 46 sur la toile), plus nette ; la clarté moyenne ne bouge pas (NT : l'éclairage est bon).
import sys, json
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo")
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier")
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import flux2_restaurer_vue as fr
from moteur import vue_dehors

T = "C:/Atelya-Essais/vue-ia/essai3/d10/"
O = Path("C:/Atelya-Essais/vue-ia/essai5/toiles-ia"); O.mkdir(parents=True, exist_ok=True)
y0, y1, x0, x1 = json.load(open("C:/Atelya-Essais/vue-ia/essai4/toiles-ia/zone.json"))["zone"]
F = 2
retenu = sys.argv[1]
CHAUD_B, CHAUD_A, CONTRASTE = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])

rvba = np.asarray(Image.open("C:/Atelya-Essais/vue-ia/essai4/toiles-ia/toile-facade-est.png").convert("RGBA"))
aff = fr.affichee(rvba)
H, W = aff.shape[:2]
grand = np.array(Image.fromarray(aff).resize((W * F, H * F), Image.LANCZOS))
zone = np.asarray(Image.open(retenu).convert("RGB").resize(((x1 - x0) * F, (y1 - y0) * F), Image.LANCZOS))
grand[y0 * F:y1 * F, x0 * F:x1 * F] = zone


def mettre_en_valeur(rvb: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(rvb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    m = float(np.median(L))
    # contraste autour de la médiane, les clairs comprimés en douceur (jamais brûlés : plafond 245)
    L2 = m + CONTRASTE * (L - m)
    haut = L2 > 225
    L2[haut] = 225 + (245 - 225) * np.tanh((L2[haut] - 225) / (245 - 225))
    lab[..., 0] = np.clip(L2, 0, 255)
    lab[..., 1] += CHAUD_A
    lab[..., 2] += CHAUD_B
    out = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)
    flou = cv2.GaussianBlur(out, (0, 0), 1.6)
    return np.clip(out + 0.6 * (out - flou), 0, 255).astype(np.uint8)  # netteté : masque flou léger


vue = mettre_en_valeur(grand)
Image.fromarray(vue).save(O / "facade-affichee.png")
h, w = vue.shape[:2]
lin = vue_dehors.couleur_avant_pellicule(vue.reshape(-1, 3).astype(np.float32) / 255).reshape(h, w, 3)
sortie = np.zeros((h, w, 4), np.uint8)
sortie[..., :3] = vue_dehors._srgb(lin / vue_dehors.FORCE_TOILE)
alpha = np.asarray(Image.fromarray(rvba[..., 3]).resize((w, h), Image.NEAREST))
sortie[..., 3] = alpha
Image.fromarray(sortie, "RGBA").save(O / "toile-facade-est.png")
for n in ("toile-facade-est-par-O6.png", "toile-facade-est-par-O7.png"):
    a = np.asarray(Image.open(T + n).convert("RGBA")).copy(); a[..., 3] = 0; Image.fromarray(a, "RGBA").save(O / n)
for nom, x in (("avant", grand), ("après", vue)):
    lab = cv2.cvtColor(x[y0 * F:y1 * F, x0 * F:x1 * F], cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
    print(nom, "clarté médiane %.0f, écart %.1f, teinte a %.1f b %.1f, part brûlée (L>250) %.2f %%"
          % (np.median(lab[:, 0]), lab[:, 0].std(), lab[:, 1].mean(), lab[:, 2].mean(), 100 * (lab[:, 0] > 250).mean()))
Image.fromarray(vue[y0 * F:y1 * F, x0 * F:x1 * F]).resize((1400, int(1400 * (y1 - y0) / (x1 - x0)))).save(O / "facade.jpg", quality=88)
