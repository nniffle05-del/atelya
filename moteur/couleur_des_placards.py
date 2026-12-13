"""LA COULEUR D'UN PLACARD BÂTI RÉGLÉE À L'IMAGE (13/12/2026, chantier 89).

Pourquoi : la couleur d'un placard bâti vient d'un MOT de la lecture (« taupe » → 168, 153, 138), jamais comparé à l'image.
Dans l'essai n70, le dressing taupe d'app-001 sort (179, 174, 169), gris clair, quand la photo le montre (190, 176, 167),
chaud, à côté de murs blancs plus clairs que ceux de la maquette : un mot ne dit ni la clarté ni la chaleur d'une teinte, et
le réglage de l'appareil (balance des blancs) retire à l'image le ton chaud que le parquet et le placard donnent à la pièce.

Comment : comme un mur peint (moteur/couleur_des_murs.py). Une fois les placards posés et contrôlés (moteur/bati.py), la
base est rendue en petit depuis les photos de la pièce du placard ; des points posés sur sa FAÇADE sont lus aux mêmes
endroits sur la photo et sur l'image (hors des autres objets lus : un lit devant lui, une niche nommée par la lecture). Le
repère est le blanc des murs, lu de même sur les deux (moteur/blanc_vise.rapports_d_une_vue, sans les points de mur que le
placard cache) : la façade doit être, à côté des murs blancs de la maquette, ce qu'elle est à côté des murs blancs de sa photo.
Sa peinture est corrigée d'un tour à l'autre (couleur_des_murs.corriger : même teinte que la photo, mêmes bornes).

Deux clés, « rien en cas de doute » : seul un placard que la lecture dit DE COULEUR est réglé (un placard blanc suit le blanc
des murs, réglé pour tout le logement), et seulement si la photo le montre bien autre que blanc à côté de ses murs.

    a_regler(logement)                         → les placards bâtis de couleur
    points_de_la_facade(m)                     → points 3D (N, 3) devant ses portes
    devant(m, cam)                             → l'appareil est-il en face de la façade ?
    derriere(placards)                         → fonction : les points de mur que ces placards cachent
    boites_des_autres(objets lus)              → les rectangles des objets lus qui ne sont pas un placard bâti
    paires(m, piece, photo, image, …)          → la façade lue aux mêmes points sur la photo et sur l'image (lumière linéaire)
    blanc_sur_la_photo(façade, blanc)          → la photo montre-t-elle ce placard aussi blanc que ses murs ?
"""
from __future__ import annotations

import math

import numpy as np

from moteur import blanc_vise as bv
from moteur.bati import est_un_placard_bati
from moteur.sol_a_plat import visibles_depuis

BLANC_DIT = 220      # un placard dont la couleur dite est aussi claire que cela (les trois canaux) est blanc : il n'est pas réglé
PAS_M = 0.08         # un point tous les 8 cm le long de la façade …
PAS_Z = 0.12         # … et tous les 12 cm en hauteur (comme les murs peints)
BORD = 0.12          # on reste à cette distance de ses bords (plinthe, corniche, angle avec le mur voisin)
DEVANT_M = 0.03      # les points sont posés à 3 cm devant le corps du placard : sur ses portes (2 cm)
RECUL_MIN_M = 0.30   # l'appareil doit être à plus de 30 cm devant la façade pour la voir
AUTOUR_M = 0.15      # un point de mur à moins de 15 cm de l'emprise d'un placard est caché par lui


def de_couleur(m: dict) -> bool:
    """Un placard bâti que la lecture dit d'une couleur autre que blanc."""
    c = m.get("couleur")
    return est_un_placard_bati(m) and bool(c) and min(float(v) for v in c) < BLANC_DIT


def a_regler(logement: dict) -> list[dict]:
    return [m for m in logement.get("meubles", []) if de_couleur(m)]


def _repere(m: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Le centre du placard, la direction de sa face et celle de sa largeur (à plat)."""
    a = math.radians(float(m.get("face", 0.0)))
    return np.asarray(m["position"], float)[:2], np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])


def points_de_la_facade(m: dict) -> np.ndarray:
    """Points 3D (N, 3) sur la façade du placard, à l'écart de ses bords."""
    centre, f, t = _repere(m)
    largeur, profondeur, hauteur = (float(v) for v in m["dimensions"])
    z0 = float(m.get("altitude") or 0.0)
    xs = np.arange(-largeur / 2 + BORD, largeur / 2 - BORD + 1e-9, PAS_M)
    zs = np.arange(z0 + BORD, z0 + hauteur - BORD + 1e-9, PAS_Z)
    if not len(xs) or not len(zs):
        return np.zeros((0, 3))
    devant_ = centre + f * (profondeur / 2 + DEVANT_M)
    return np.array([(*(devant_ + t * x), z) for x in xs for z in zs], float)


def devant(m: dict, cam) -> bool:
    """L'appareil (x, y, …) est-il en face de la façade, assez loin pour la voir ?"""
    centre, f, _ = _repere(m)
    return float((np.asarray(cam[:2], float) - centre) @ f) - float(m["dimensions"][1]) / 2 > RECUL_MIN_M


def derriere(placards: list[dict]):
    """Une fonction (points (N, 3)) → masque des points que ces placards cachent : ceux de leur mur, derrière eux, et ceux des
    murs voisins contre lesquels ils butent. Sert à lire le blanc des murs sans y mêler la façade d'un placard."""
    def cache(pts: np.ndarray) -> np.ndarray:
        masque = np.zeros(len(pts), bool)
        for m in placards:
            centre, f, t = _repere(m)
            d = np.asarray(pts, float)[:, :2] - centre
            masque |= ((np.abs(d @ t) <= float(m["dimensions"][0]) / 2 + AUTOUR_M)
                       & (np.abs(d @ f) <= float(m["dimensions"][1]) / 2 + AUTOUR_M))
        return masque
    return cache


def boites_des_autres(objets: list[dict] | None) -> list | None:
    """Les rectangles des objets lus sur une photo qui ne sont PAS un placard bâti : ce qui peut cacher une façade, ou n'a pas
    sa couleur (une niche, un écran, un miroir nommés par la lecture). None si la photo n'a pas été lue."""
    from moteur.meubles_photos import placard_bati

    if objets is None:
        return None
    return [o["boite"] for o in objets if not placard_bati(o.get("sorte"), o.get("dit"))]


def paires(m: dict, piece: dict, photo: np.ndarray, image: np.ndarray, cam_photo, cam_image,
           autres: list | None = None) -> tuple[np.ndarray, np.ndarray]:
    """La façade lue aux MÊMES points sur la photo et sur l'image de la maquette (RGB 0-255, chacune avec son appareil) :
    deux tableaux (N, 3) en lumière linéaire. Vides si l'appareil n'est pas en face. `autres` : les rectangles des autres
    objets lus sur la photo ; un point qui y tombe n'est pas lu."""
    vide = (np.zeros((0, 3)), np.zeros((0, 3)))
    if not devant(m, cam_photo):
        return vide
    pts = points_de_la_facade(m)
    if not len(pts):
        return vide
    pts = pts[visibles_depuis(pts[:, 0], pts[:, 1], (float(cam_photo[0]), float(cam_photo[1])), piece["contour"])]
    pts = bv.hors_des_objets(pts, cam_photo, autres)
    lues = [(a, b) for a, b in zip(bv._lire(photo, cam_photo, pts), bv._lire(image, cam_image, pts))
            if a is not None and b is not None and float(a @ bv.POIDS) > bv.SOMBRE and float(b @ bv.POIDS) > bv.SOMBRE]
    if not lues:
        return vide
    return np.array([a for a, _ in lues]), np.array([b for _, b in lues])


def blanc_sur_la_photo(facade, blanc) -> bool:
    """La photo montre-t-elle cette façade aussi claire et aussi neutre que ses murs blancs (lumière linéaire) ? Alors le
    placard n'est pas « de couleur » pour elle : doute, rien n'est réglé (la règle des murs peints, moteur/murs_photos.est_blanc)."""
    from moteur import murs_photos as mp

    return mp.est_blanc(np.asarray(facade, float) / np.maximum(np.asarray(blanc, float), 1e-4) * mp.BLANC)
