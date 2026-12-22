# Essai 6, 2e manière : la façade est construite en RÉPÉTANT la travée de la photo 12 (une fenêtre, son garde-corps, ses
# bandeaux, un étage de 3,1 m), à la taille exacte de la photo ; le centre des photos reste intact. L'IA ne fait ensuite
# qu'une passe légère (débruitage partiel) pour varier et unifier, sans changer la taille des étages.
import sys
F = "D:/Modélisation immobilière/atelya-code-modifier/pc/essais-meubles-photo/flux2_essai6_centre_photos.py"
src = open(F, encoding="utf-8").read()
tete, _, _ = src.partition('if "--centre" in sys.argv:')
g = {"__name__": "essai6"}
exec(tete, g)
np, Image, O, cv2 = g["np"], g["Image"], g["O"], g["cv2"]
H, W = g["H"], g["W"]
Y0, Y1, X0, X1 = g["Y0"], g["Y1"], g["X0"], g["X1"]
p12, centre, mc = g["p12"], g["centre"], g["mc"]

R0, R1, C0, C1 = [int(x) for x in sys.argv[1:5]]  # la travée dans la toile (lignes, colonnes)
LARGEUR = int(sys.argv[5])  # pas horizontal des fenêtres (points de 3 cm)
t = p12[R0:R1, C0:C1].astype(np.float32)
mur = np.median(t.reshape(-1, 3)[t.reshape(-1, 3).sum(1) > 600], 0)
mod = np.tile(mur, (R1 - R0, LARGEUR, 1)).astype(np.float32)
d = (LARGEUR - (C1 - C0)) // 2
mod[:, d:d + C1 - C0] = t
# les bandeaux (lignes horizontales de la travée) prolongés sur toute la largeur du module
for r in range(R1 - R0):
    ligne = t[r]
    if ligne.mean() < mur.mean() - 12 and ligne.std() < 25:
        mod[r] = ligne.mean(0)
hauteur = R1 - R0
facade = np.zeros((H, W, 3), np.float32)
for r in range(-hauteur, H + hauteur, hauteur):
    for c in range(-LARGEUR, W + LARGEUR, LARGEUR):
        rr, cc = r + (R0 % hauteur), c + ((C0 - d) % LARGEUR)
        a0, a1 = max(0, rr), min(H, rr + hauteur); b0, b1 = max(0, cc), min(W, cc + LARGEUR)
        if a1 > a0 and b1 > b0:
            facade[a0:a1, b0:b1] = mod[a0 - rr:a1 - rr, b0 - cc:b1 - cc]
garde = cv2.GaussianBlur(cv2.erode((mc > 0).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2)
facade = facade * (1 - garde[..., None]) + centre.astype(np.float32) * garde[..., None]
Image.fromarray(facade[Y0:Y1, X0:X1].astype(np.uint8)).save(O / "travee-brute.png")
np.save(O / "garde-centre.npy", garde)
print("mur", mur.round(), "module", mod.shape, flush=True)
