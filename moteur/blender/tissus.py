"""Le calcul des nappes de tissu (voilages, rideaux), sans Blender : numpy seul, pour pouvoir le tester hors de Blender.
Importé par rideaux.py (script lu par Blender) ; les tests l'importent comme moteur.blender.tissus.

- `bande` : la bande calculée d'une sorte de tissu (moteur/modeles/rideaux/*.npz, outils/bibliotheque/fabriquer_rideaux.py).
- `nappe` : un pan découpé dans sa bande : les points du tissu (x le long du mur, y distance au mur, z hauteur).
- `passer_devant` (23/11/2026) : un rideau ne passe JAMAIS derrière son voilage. Le voilage pend à 10 cm du mur et le rideau à
  16 cm, mais leurs plis (± 3 et ± 5 cm) se croisaient par endroits, de quelques millimètres : dans le film, des points clairs
  dans le rideau (vus sur les grands rideaux tirés des chambres d'app-001). Là où le voilage arrive à moins de JEU_TISSUS du
  rideau, le pli du rideau est repoussé vers la pièce, de ce qu'il faut seulement.
- 29/11/2026, LA FORME DES PLIS (mesuré : dans le film les plis étaient 2,5 fois plus faibles que sur les photos, et la
  maquette n'en gardait que la MOITIÉ de la profondeur calculée) :
  · `_dans_sa_boite` : les plis prennent toute la profondeur de leur sorte. Avant, la bande était aplatie d'après son point
    le plus profond (un seul pli de travers de 11 cm aplatissait tout le pan de moitié) ;
  · `EVENTAIL` : un rideau ramassé sur le côté est serré à sa tringle et s'ouvre en descendant (il n'est plus un panneau droit) ;
  · `reculer_derriere` : derrière un rideau, là où on ne le voit pas, le voilage se range du côté du mur : le rideau garde
    ses creux au lieu de les perdre contre lui.
"""
import zlib
from pathlib import Path

import numpy as np

COLLECTION = Path(__file__).resolve().parents[1] / "modeles" / "rideaux"
# la bande de la collection pour chaque nappe, et la demi-profondeur gardée pour ses plis (les mêmes que moteur/collisions.py :
# PLIS_VOILAGE, PLIS_RIDEAUX ; la bande calculée est plus profonde, on l'aplatit pour que rien ne touche le mur ni un meuble)
BANDES = {"voilage": ("voilage", 0.03), "rideaux": ("rideau_ouvert", 0.05), "rideaux_tires": ("rideau", 0.05)}
JEU_TISSUS = 0.012  # m : le rideau reste au moins à cette distance devant le voilage
# un rideau ramassé sur le côté (« rideaux ») : (sa largeur à la tringle, en part de la largeur du pan ; la part de sa hauteur,
# depuis le haut, où il atteint toute sa largeur). La largeur d'un pan, mesurée sur les photos, est sa plus grande largeur.
EVENTAIL = {"rideaux": (0.6, 0.5)}
GENOU = 0.85  # au-delà de cette part de la demi-profondeur permise, un pli trop profond est arrondi (jamais coupé net)
RECUL_VOILAGE = 0.45  # derrière un rideau, le voilage ne garde que cette part de sa profondeur, du côté du mur
# LE JOUR À TRAVERS UN RIDEAU CLAIR (7/12/2026). Un rideau blanc ou écru n'arrête pas tout le jour : devant sa fenêtre il est
# éclairé par derrière et reste clair ; opaque, il sortait gris-beige à contre-jour (les rideaux blancs du séjour d'app-005).
# La part du jour qui traverse le tissu (en se diffusant) grandit avec sa clarté : rien pour un tissu plus sombre que
# CLARTE_OPAQUE (clarté de la couleur, de 0 à 1, en lumière et non en valeur d'écran), JOUR_MAX pour un tissu blanc.
CLARTE_OPAQUE, JOUR_MAX = 0.30, 0.40
_bandes = {}


def part_de_jour(rgb) -> float:
    """La part du jour qui traverse un rideau de cette couleur (0 à JOUR_MAX) : voir CLARTE_OPAQUE."""
    lin = [((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92 for v in rgb[:3]]
    clarte = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return round(JOUR_MAX * min(1.0, max(0.0, (clarte - CLARTE_OPAQUE) / (1.0 - CLARTE_OPAQUE))), 3)


def bande(sorte):
    """La bande calculée d'une sorte : (points lignes × colonnes × 3, abscisses sur le tissu à plat, hauteur) ; None sans collection."""
    nom = BANDES.get(sorte, (None,))[0]
    if nom not in _bandes:
        chemin = COLLECTION / f"{nom}.npz"
        try:
            d = np.load(str(chemin))
            _bandes[nom] = (d["points"].astype("float32"), d["tissu"].astype("float32"), float(d["hauteur"]))
        except Exception:  # noqa: BLE001 : collection absente ou illisible : l'ancienne surface ondulée
            _bandes[nom] = None
    return _bandes[nom]


def _dans_sa_boite(profondeur, demi):
    """Les plis d'un pan ramenés dans ± `demi` autour de leur milieu : mis à l'échelle d'après l'étendue de presque tous les
    points (du 1er au 99e centième, jamais agrandis), les rares points qui dépassent encore arrondis sous `demi`."""
    bas, haut = np.percentile(profondeur, 1), np.percentile(profondeur, 99)
    genou = GENOU * demi
    v = (profondeur - (bas + haut) / 2) * min(1.0, genou / max(float(haut - bas) / 2, 1e-6))
    trop = np.abs(v) > genou
    return np.where(trop, np.sign(v) * (genou + (demi - genou) * np.tanh((np.abs(v) - genou) / (demi - genou))), v)


def nappe(nom, x0, x1, y, z0, z1, sorte):
    """Un pan découpé dans la bande calculée de sa sorte : de x0 à x1 le long du mur, à la distance y du mur, de z0 à z1.
    L'endroit de la bande dépend du nom du pan (toujours le même pour un même pan, différent d'une fenêtre à l'autre).
    Renvoie {"x", "y", "z" (lignes × colonnes), "u" (abscisse sur le tissu à plat, par colonne)} ; None si la collection manque."""
    b = bande(sorte)
    if b is None:
        return None
    points, tissu, hauteur = b
    tringle = points[0, :, 0]
    largeur, dispo = x1 - x0, float(tringle.max() - tringle.min())
    echelle = max(1.0, largeur / (dispo - 0.02))  # un pan plus large que la bande : étiré (jamais vu : bande de 3 m et plus)
    besoin = largeur / echelle
    depart = float(tringle.min()) + (zlib.crc32(nom.encode("utf-8")) % 1000) / 1000.0 * max(0.0, dispo - besoin)
    cols = np.nonzero((tringle >= depart) & (tringle <= depart + besoin))[0]
    if len(cols) < 4:
        return None
    p = points[:, cols[0]:cols[-1] + 1, :]
    x = x0 + (p[..., 0] - depart) * echelle
    if sorte in EVENTAIL:  # ramassé : serré à la tringle, il s'ouvre en descendant, autour de son milieu
        en_haut, portee = EVENTAIL[sorte]
        t = np.clip((hauteur - p[..., 2]) / (portee * hauteur), 0.0, 1.0)
        x = (x0 + x1) / 2 + (x - (x0 + x1) / 2) * (en_haut + (1.0 - en_haut) * t * t * (3 - 2 * t))
    return {"x": x.astype("float32"),
            "y": (y + _dans_sa_boite(p[..., 1], BANDES[sorte][1])).astype("float32"),
            "z": z0 + p[..., 2] * ((z1 - z0) / hauteur),
            "u": (tissu[cols[0]:cols[-1] + 1] - tissu[cols[0]]) * echelle}


def reculer_derriere(voilage, pans, y, bord=0.05):
    """Le voilage rangé du côté du mur derrière les rideaux. `pans` : les (x0, x1) des pans de rideaux épais de la même
    fenêtre, `y` : la distance du voilage au mur. Là où un pan le cache (à `bord` près de ses bords, en fondu), le voilage ne
    garde que RECUL_VOILAGE de sa profondeur, du côté du mur. Change `voilage["y"]` sur place ; renvoie le nombre de points
    rangés."""
    demi = BANDES["voilage"][1]
    cache = np.zeros(voilage["x"].shape, dtype="float64")
    for x0, x1 in pans:
        t = np.clip(np.minimum(voilage["x"] - x0, x1 - voilage["x"]) / bord, 0.0, 1.0)
        cache = np.maximum(cache, t * t * (3 - 2 * t))
    mur = y - demi
    voilage["y"] = (mur + (voilage["y"] - mur) * (1.0 - (1.0 - RECUL_VOILAGE) * cache)).astype(voilage["y"].dtype)
    return int((cache > 0).sum())


def _le_plus_loin_du_mur(derriere, x, z, autour=0.015):
    """Pour chaque point (x, z) : la plus grande distance au mur de la nappe de derrière à cet endroit (dans les deux lignes de
    mailles qui encadrent sa hauteur, et à `autour` près le long du mur) ; −inf là où cette nappe ne pend pas."""
    hauteurs = derriere["z"].mean(axis=1)
    ordre = np.argsort(hauteurs)
    hauteurs = hauteurs[ordre]
    loin = np.full(x.shape, -np.inf, dtype="float64")
    for i in range(x.shape[0]):
        k = int(np.searchsorted(hauteurs, float(z[i].mean())))
        for ligne in {min(max(k - 1, 0), len(ordre) - 1), min(k, len(ordre) - 1)}:
            xs, ys = derriere["x"][ordre[ligne]], derriere["y"][ordre[ligne]]
            rang = np.argsort(xs)
            xs, ys = xs[rang], ys[rang]
            for pas in (-autour, -autour / 2, 0.0, autour / 2, autour):
                ici = x[i] + pas
                loin[i] = np.maximum(loin[i], np.where((ici >= xs[0]) & (ici <= xs[-1]), np.interp(ici, xs, ys), -np.inf))
    return loin


def passer_devant(devant, derriere, jeu=JEU_TISSUS):
    """La nappe `devant` (un rideau) repoussée vers la pièce là où la nappe `derriere` (son voilage) arrive à moins de `jeu`
    d'elle. Change `devant["y"]` sur place ; renvoie le nombre de points déplacés."""
    seuil = _le_plus_loin_du_mur(derriere, devant["x"], devant["z"]) + jeu
    trop_pres = devant["y"] < seuil
    devant["y"] = np.where(trop_pres, seuil, devant["y"]).astype(devant["y"].dtype)
    return int(trop_pres.sum())


def ecart_au_pire(devant, derriere):
    """La plus petite distance (m) entre la nappe de devant et celle de derrière, le long de y, là où les deux pendent
    (négative : elles se traversent) ; None si elles ne se recouvrent pas. Pour les contrôles."""
    loin = _le_plus_loin_du_mur(derriere, devant["x"], devant["z"], autour=0.0)
    ecart = (devant["y"] - loin)[np.isfinite(loin)]
    return float(ecart.min()) if ecart.size else None
