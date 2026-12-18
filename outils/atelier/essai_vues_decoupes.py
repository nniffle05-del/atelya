"""ESSAI, étape 1 bis : découpes propres du canapé (photos 07, 02, 04). Le logo blanc de l'agence est rebouché avec le SEUL tissu
(jamais le mur), et ce que la chaise (07) ou le bas de la photo (02) cache est complété à la main : INVENTÉ, noté ici."""
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RACINE), str(RACINE / "outils" / "atelier")]
from essai_plusieurs_vues import ICI, vues  # noqa: E402
from moteur import filigrane  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

# en points de la photo : polygone du tissu caché, pieds copiés (boîte du pied modèle, où poser son haut, agrandissement)
COMPLEMENTS = {
    "photo-07": {"tissu": [(540, 694), (640, 742), (728, 682), (722, 630), (560, 650)],
                 "pied": (408, 622, 425, 654), "poses": [((646, 736), 1.35), ((719, 680), 1.0)]},
    "photo-02": {"tissu": [(297, 771), (424, 886), (548, 789), (560, 740), (300, 740)],
                 "pied": (703, 660, 719, 694), "poses": [((424, 880), 1.7), ((303, 776), 1.3)]},
}


def main():
    cartes = []
    for n, o, atelier in vues():
        if n not in ("photo-07", "photo-02", "photo-04"):
            continue
        f = Path(atelier["photos"][n]["fichier"])
        noms = sorted(p.stem for p in f.parent.iterdir() if p.is_file() and p.suffix == f.suffix)
        logo = filigrane.des_photos(f.parent, "{nom}" + f.suffix, noms)[n]
        bgr = lire_image(f)
        m = (np.asarray(o["masque"]) > 0).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        bas = 180
        bgr = cv2.copyMakeBorder(bgr, 0, bas, 0, 0, cv2.BORDER_REPLICATE)
        m, logo = (cv2.copyMakeBorder(x.astype(np.uint8), 0, bas, 0, 0, cv2.BORDER_CONSTANT) for x in (m, logo))
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(int)
        pres = cv2.dilate(logo, np.ones((25, 25), np.uint8)) > 0
        e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
        V, S = hsv[..., 2].astype(np.uint8), hsv[..., 1].astype(np.uint8)
        # les lettres : des traits fins, plus clairs ET moins colorés que le tissu juste à côté
        lettres = pres & (m > 0) & (cv2.morphologyEx(V, cv2.MORPH_TOPHAT, e) > 14) & (cv2.morphologyEx(S, cv2.MORPH_BLACKHAT, e) > 22)
        lettres = cv2.dilate(lettres.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
        c = COMPLEMENTS.get(n)
        tissu = m.copy()
        if c:
            poly = np.array(c["tissu"], np.int32)
            cv2.fillPoly(tissu, [poly], 1)
        # on ne rebouche qu'avec le meuble : tout le dehors est « à remplir » lui aussi
        bord = cv2.erode(m, np.ones((3, 3), np.uint8))
        x, y, w, h = cv2.boundingRect(tissu)
        z = slice(max(0, y - 6), y + h + 70), slice(max(0, x - 6), x + w + 6)
        trou = ((bord[z] == 0) | lettres[z]).astype(np.uint8) * 255
        propre = cv2.inpaint(np.ascontiguousarray(bgr[z]), trou, 5, cv2.INPAINT_TELEA)
        garde = (m[z] > 0) & ~lettres[z]
        image = np.where(garde[..., None], bgr[z], propre)
        if c:  # le tissu caché : la couleur du bas du canapé, juste au-dessus
            cache = (tissu[z] > 0) & (m[z] == 0)
            pres_ = (cv2.dilate(cache.astype(np.uint8), np.ones((81, 81), np.uint8)) > 0) & garde & (S[z] > 90) & (hsv[z][..., 0] > 90)
            image[cache] = (np.percentile(bgr[z][pres_], 60, axis=0)).astype(np.uint8)
            doux = cv2.GaussianBlur(image, (0, 0), 3)
            joint = (cv2.dilate(cache.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & (tissu[z] > 0)
            image[joint] = doux[joint]
        alpha = tissu[z].astype(np.uint8) * 255
        if c:
            x0, y0, x1, y1 = c["pied"]
            pied, pm = bgr[y0:y1, x0:x1], (m[y0:y1, x0:x1] > 0) & (hsv[y0:y1, x0:x1, 0] < 35)
            pm = pm.astype(np.uint8)
            for (px, py), k in c["poses"]:
                p2 = cv2.resize(pied, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
                pm2 = cv2.resize(pm, (p2.shape[1], p2.shape[0]), interpolation=cv2.INTER_NEAREST)
                a, b = py - z[0].start, px - z[1].start - p2.shape[1] // 2
                ici = (pm2 > 0) & (alpha[a:a + p2.shape[0], b:b + p2.shape[1]] == 0)
                image[a:a + p2.shape[0], b:b + p2.shape[1]][ici] = p2[ici]
                alpha[a:a + p2.shape[0], b:b + p2.shape[1]][ici] = 255
        ys, xs = np.where(alpha > 0)
        image, alpha = image[ys.min():ys.max() + 1, xs.min():xs.max() + 1], alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k = 960 / max(alpha.shape)
        image = cv2.resize(image, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        alpha = cv2.GaussianBlur(cv2.resize(alpha, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), k)
        alpha = np.clip((alpha.astype(float) - 100) * 4.6, 0, 255).astype(np.uint8)
        rgba = cv2.copyMakeBorder(np.dstack([image, alpha]), 32, 32, 32, 32, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        ecrire_image(ICI / f"canape-{n}.png", rgba)
        print(n, rgba.shape, "complété (inventé) : %.1f %% du meuble" % (100 * (tissu.sum() - m.sum()) / tissu.sum()),
              "; logo : %.1f %%" % (100 * lettres.sum() / m.sum()))
        a = rgba[..., 3:] / 255.0
        t = np.full((1024, 1024, 3), 255, np.uint8)
        t[:rgba.shape[0], :rgba.shape[1]] = (rgba[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
        cartes.append(cv2.resize(t, (640, 640), interpolation=cv2.INTER_AREA))
    ecrire_image(ICI / "decoupes-propres.jpg", np.hstack(cartes))


main()
