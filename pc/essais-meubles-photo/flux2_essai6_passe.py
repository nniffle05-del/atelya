# Essai 6 : passe légère de l'IA sur la façade construite en travées ; le centre des photos est recollé intact ensuite.
import sys
sys.path.insert(0, "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo")
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import flux2_completer_vue as fc
import flux2_restaurer_vue as fr

O = Path("C:/Atelya-Essais/vue-ia/essai6")
Y0, Y1, X0, X1 = 430, 1067, 300, 1290
CONSIGNE = ("Make this a realistic straight-on photograph of the plain Parisian apartment building across a narrow street, soft "
            "overcast daylight. Keep every floor, band, window and railing exactly where it is and the same size. Give each "
            "window its own natural variety: some curtains, some shutters half closed, different reflections, a few plants, "
            "slight weathering of the off-white plaster. Make the lowest floor a ground floor with plain doors and windows on "
            "a grey pavement. No consoles, no long balconies, no trees, no signs, no text, no people, no cars.")
brut = Image.open(O / "travee-brute.png").convert("RGB")
brut.resize((1392, 896), Image.LANCZOS).save(fc.ENTREES / "atelya-essai6-travee.png")
garde = np.load(O / "garde-centre.npy")[Y0:Y1, X0:X1]
zone = np.asarray(brut).astype(np.float32)
for arg in sys.argv[1:]:
    graine, d = arg.split(":"); graine, d = int(graine), float(d)
    im, t = fr.tirer("atelya-essai6-travee.png", 1392, 896, graine, CONSIGNE, d)
    im = np.asarray(Image.fromarray(im).resize((X1 - X0, Y1 - Y0), Image.LANCZOS)).astype(np.float32)
    out = im * (1 - garde[..., None]) + zone * garde[..., None]
    Image.fromarray(out.astype(np.uint8)).save(O / f"travee-g{graine}-d{int(d * 100)}.png")
    print(graine, d, round(t), flush=True)
