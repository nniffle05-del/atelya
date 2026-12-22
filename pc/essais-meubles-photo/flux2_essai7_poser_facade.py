# Essai 7 : les façades montées par le coordinateur (1 cm par point, sans IA), posées sur les toiles d'Unreal.
# Une version par pièce, calée par échelle + translation (par axe) sur la fenêtre au reflet de la projection de SA photo :
#   séjour (photo 07) : cadre de la fenêtre au reflet, toile à 3 cm : gauche 964,1, droite 1005,0, haut 787,5, appui 865,0
#   chambre (photo 12) : gauche 916,1, droite 961,1, haut 802,5, appui 869,4  (lu à la loupe le 22/12, ± 1 point)
#   façade (1 cm) : gauche 1850, droite 1985, haut 1116,5, appui 1319,5
import sys, json
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier")
from pathlib import Path
import numpy as np, cv2
from PIL import Image
from moteur import vue_dehors

E = Path("C:/Atelya-Essais/vue-ia/essai7"); T = E / "toiles-ia"; T.mkdir(parents=True, exist_ok=True)
F = 2  # toile à 1,5 cm par point
H3, W3 = 1067, 1862
FACADE = {"coin": [1857.65, -3084.9, 2600.0], "largeur_cm": 5584.9, "hauteur_cm": 3200.0}
REPERES = {"sejour": (964.1, 1005.0, 787.5, 865.0)}
# la chambre prend la MÊME place et la même échelle que le séjour (la place de l'appareil de la photo 12 est fausse de
# 1,4 m ; contrôle par le calcul depuis la photo 12 : bord gauche de la fenêtre au reflet à +0,09 de la vitre de droite)
REPERES["chambre"] = REPERES["sejour"]
U = (1850.0, 1985.0, 1116.5, 1319.5)


def coder(rvb: np.ndarray) -> np.ndarray:
    h, w = rvb.shape[:2]
    out = np.zeros((h, w, 4), np.uint8)
    for i in range(0, h, 256):  # par bandes (mémoire)
        b = rvb[i:i + 256].reshape(-1, 3).astype(np.float32) / 255
        lin = vue_dehors.couleur_avant_pellicule(b).reshape(-1, w, 3)
        out[i:i + 256, :, :3] = vue_dehors._srgb(lin / vue_dehors.FORCE_TOILE)
    out[..., 3] = 255
    return out


def toile(version: str) -> np.ndarray:
    fac = np.asarray(Image.open(E / f"vue7-facade-{version}.jpg").convert("RGB"))
    cL, cR, rT, rS = REPERES[version]
    sx, sy = (U[1] - U[0]) / (cR - cL), (U[3] - U[2]) / (rS - rT)
    cc, rr = np.meshgrid((np.arange(W3 * F) + 0.5) / F - 0.5, (np.arange(H3 * F) + 0.5) / F - 0.5)
    mu = (U[0] + sx * (cc - cL)).astype(np.float32); mv = (U[2] + sy * (rr - rT)).astype(np.float32)
    print(version, f"échelle {sx:.2f} x {sy:.2f} cm par point de 3 cm ; façade de la colonne {cL - U[0] / sx:.0f} à "
          f"{cL + (fac.shape[1] - U[0]) / sx:.0f}, bas à la ligne {rT + (fac.shape[0] - U[2]) / sy:.0f}", flush=True)
    return cv2.remap(fac, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


SEULES = sys.argv[1:]  # ex. « chambre » : ne recoder que cette version
for version, noms in (("sejour", ["toile-facade-est.png", "toile-facade-est-par-O6.png"]), ("chambre", ["toile-facade-est-par-O7.png"])):
    if SEULES and version not in SEULES:
        continue
    vue = toile(version)
    Image.fromarray(vue).resize((W3, H3)).save(E / f"toile-{version}-affichee.jpg", quality=85)
    rvba = coder(vue)
    for n in noms:
        Image.fromarray(rvba, "RGBA").save(T / n)
for i in ("facade-est-par-O6", "facade-est-par-O7"):
    (T / f"{i}.json").write_text(json.dumps(FACADE), encoding="utf-8")
if SEULES:
    sys.exit(0)
# la rue : bitume, un trottoir gris clair contre chaque façade (ligne 0 = notre immeuble, dernière = celui d'en face)
h, w = 334, 1862
rue = np.zeros((h, w, 3), np.uint8); rue[:] = (95, 97, 100)
rue[:45] = (150, 150, 152); rue[-60:] = (150, 150, 152); rue[-62:-60] = (120, 120, 122); rue[45:47] = (120, 120, 122)
Image.fromarray(coder(rue), "RGBA").save(T / "toile-rue-est.png")
print("fini", flush=True)
