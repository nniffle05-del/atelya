# Essai 6 : complétion en deux cercles autour du centre des photos (le centre reste intact).
import sys
F = "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo/flux2_essai6_centre_photos.py"
src = open(F, encoding="utf-8").read()
tete, _, reste = src.partition('if "--centre" in sys.argv:')
fonction = reste[reste.index("def cercle("):]
g = {"__name__": "essai6"}
exec(tete + "\n" + fonction, g)
np, Image, O = g["np"], g["Image"], g["O"]
g["fc"].CONSIGNE = g["CONSIGNE"]
etape = sys.argv[1]
graines = [int(x) for x in sys.argv[2:]]
H, W = g["H"], g["W"]
if etape == "1":
    base = g["centre"]; garde = g["mc"]
    g["cercle"](base, garde, (665, 985, 560, 1300), (1408, 608), graines, "cercle1")
else:
    choix = int(sys.argv[2]); graines = [int(x) for x in sys.argv[3:]]
    c1 = np.asarray(Image.open(O / f"cercle1-g{choix}.png").convert("RGB"))
    base = g["centre"].copy(); base[665:985, 560:1300] = c1
    garde = np.zeros((H, W), np.float32); garde[665:985, 560:1300] = 1
    garde[g["mc"] > 0] = 1
    Y0, Y1, X0, X1 = g["Y0"], g["Y1"], g["X0"], g["X1"]
    res = g["cercle"](base, garde, (Y0, Y1, X0, X1), (1392, 896), graines, "cercle2")
