# Essai 6 : le VRAI immeuble des photos. Le centre = les vues nettoyées des photos 12 (chambre) et 07 (séjour), recalées
# l'une sur l'autre (la même fenêtre d'en face, une seule fois), INTACT ; l'IA dessine seulement autour.
# Décalage 07 - 12 mesuré à la main sur la fenêtre au reflet (toile à 10 m, 3 cm par point) : dx +48, dy -10.
import sys, json
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo")
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier")
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import flux2_completer_vue as fc
import flux2_restaurer_vue as fr

E3 = "C:/Atelya-Essais/vue-ia/essai3/"
O = Path("C:/Atelya-Essais/vue-ia/essai6"); O.mkdir(parents=True, exist_ok=True)
H, W = 1067, 1862
DX, DY = 48, -10  # la vue de la photo 07 est à (+48, -10) points de celle de la photo 12 pour le même objet
Y0, Y1, X0, X1 = 430, 1067, 300, 1290  # la zone que la caméra voit (essai 4)
L, Hh = 1392, 896
CONSIGNE = ("Realistic straight-on photograph of the facade of the plain Parisian apartment building across a narrow street, "
            "soft overcast daylight, even light. Continue exactly the building that is visible: smooth off-white plaster, thin "
            "flat horizontal bands and fine cornices at every floor, one vertical white rain pipe, tall white French windows "
            "with two casements and one transom, low black wrought-iron railings in front of the windows, same floor height "
            "everywhere, same window size and spacing. Below the lowest visible windows there is one more floor, then the ground "
            "floor with plain doors and windows, meeting a grey pavement at the very bottom edge of the image. No consoles, no "
            "long balconies, no cut stone, no trees, no plants, no signs, no text, no people, no cars, no sky, no roof.")


def piece(dossier: str, nom: str, coin: tuple[int, int], decal=(0, 0)):
    """La vue d'une photo vue par sa fenêtre (toile « par-Ox »), posée dans le repère de la toile commune, alpha rogné."""
    a = np.asarray(Image.open(E3 + dossier + "/" + nom).convert("RGBA"))
    rvb = fr.affichee(a)
    # seulement ce que la photo montre NETTEMENT (la toile de fenêtre prolonge aussi la vue en flou autour)
    g = cv2.cvtColor(rvb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    mu = cv2.blur(g, (9, 9)); sd = np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - mu * mu, 0))
    net = cv2.morphologyEx((sd > 0.02).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    net = cv2.morphologyEx(net, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    al = cv2.erode(((a[..., 3] > 128) & (net > 0)).astype(np.uint8), np.ones((17, 17), np.uint8)).astype(np.float32)
    big = np.zeros((H, W, 3), np.uint8); m = np.zeros((H, W), np.float32)
    c0, r0 = coin[0] + decal[0], coin[1] + decal[1]
    big[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = rvb
    m[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = al
    return big, m


p12, m12 = piece("d10-12", "toile-facade-est-par-O7.png", (834, 690))
p07, m07 = piece("d10-07", "toile-facade-est-par-O6.png", (865, 664), (-DX, -DY))
centre = np.where(m12[..., None] > 0, p12, p07)
mc = np.maximum(m12, m07 * (m12 == 0))
# couleur : la vue de la 07 amenée sur celle de la 12 là où elles se recouvrent (mêmes murs)
both = (m12 > 0) & (m07 > 0)
if both.sum() > 500:
    seul07 = (m07 > 0) & (m12 == 0)
    for c in range(3):
        k = p12[..., c][both].astype(float).mean() / max(1.0, p07[..., c][both].astype(float).mean())
        centre[..., c][seul07] = np.clip(p07[..., c][seul07] * k, 0, 255)
print("recouvrement 07/12 :", int(both.sum()), "points ; centre :", int((mc > 0).sum()), "points", flush=True)
Image.fromarray(centre[Y0:Y1, X0:X1]).save(O / "centre.png")
np.save(O / "masque-centre.npy", mc)

if "--centre" in sys.argv:
    sys.exit(0)
# l'IA dessine autour : le centre est gardé (masque 0), bords fondus de 8 points vers l'intérieur
zone = centre[Y0:Y1, X0:X1].copy()
mz = mc[Y0:Y1, X0:X1]
dedans = cv2.erode((mz > 0).astype(np.uint8), np.ones((17, 17), np.uint8)).astype(np.float32)
garde = cv2.GaussianBlur(dedans, (0, 0), 4)
fond = np.full_like(zone, 238)
guide = (zone * (mz[..., None] > 0) + fond * (mz[..., None] == 0)).astype(np.uint8)
g_big = np.asarray(Image.fromarray(guide).resize((L, Hh), Image.LANCZOS))
trou = 1.0 - np.asarray(Image.fromarray((garde * 255).astype(np.uint8)).resize((L, Hh), Image.LANCZOS)).astype(np.float32) / 255
fc.CONSIGNE = CONSIGNE
for graine in [int(x) for x in sys.argv[1:] if x.isdigit()]:
    im, t = fc.completer_un_morceau(g_big, (trou > 0.5), 4, graine)
    im = np.asarray(Image.fromarray(im).resize((X1 - X0, Y1 - Y0), Image.LANCZOS)).astype(np.float32)
    out = zone * garde[..., None] + im * (1 - garde[..., None])  # le centre des photos : INTACT
    Image.fromarray(out.astype(np.uint8)).save(O / f"facade-g{graine}.png")
    print(graine, round(t), flush=True)


def cercle(base: np.ndarray, garde_m: np.ndarray, boite, taille, graines, nom):
    """Un cercle : la boîte (lignes, colonnes de la toile) est complétée à part, agrandie, pour que l'IA voie les étages
    gardés en GRAND et les prolonge à la même taille ; ce qui est gardé reste intact."""
    r0, r1, c0, c1 = boite
    z = base[r0:r1, c0:c1].copy(); g = garde_m[r0:r1, c0:c1]
    dedans = cv2.erode((g > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)
    garde = cv2.GaussianBlur(dedans, (0, 0), 3)
    guide = np.where(g[..., None] > 0, z, 238).astype(np.uint8)
    gb = np.asarray(Image.fromarray(guide).resize(taille, Image.LANCZOS))
    trou = np.asarray(Image.fromarray((garde * 255).astype(np.uint8)).resize(taille, Image.LANCZOS)) < 128
    res = {}
    for graine in graines:
        im, t = fc.completer_un_morceau(gb, trou, 4, graine)
        im = np.asarray(Image.fromarray(im).resize((c1 - c0, r1 - r0), Image.LANCZOS)).astype(np.float32)
        out = z * garde[..., None] + im * (1 - garde[..., None])
        Image.fromarray(out.astype(np.uint8)).save(O / f"{nom}-g{graine}.png")
        print(nom, graine, round(t), flush=True)
        res[graine] = out.astype(np.uint8)
    return res
