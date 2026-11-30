r"""APP-005 (« Appartement A » de NT, logement de TRAVAIL de la semaine en autonomie) : la LECTURE DU PLAN par Claude, à la place
de l'appel payant à l'API.

Lue le 30/11/2026 sur l'image exacte qu'on enverrait (935 × 687 px, ..\atelya\lectures-claude\app-005\envoi.png), à l'œil sur
quatre agrandissements × 4 quadrillés tous les 10 px (outils/lecture_claude/agrandir_plan.py). Tout est en PIXELS de cette
image ; aucun mètre n'est calculé ici (seule l'échelle PROPOSÉE est donnée, comme le demande le format).
Réserve : la planche de vignettes des photos de ce dépôt avait été vue AVANT (pour trouver le plan parmi les images) : les
trois baies de la façade sur balcon sont dites « porte_fenetre » en le sachant. Ce logement est un logement de travail, pas
un examen.

    ..\atelya\.venv\Scripts\python.exe verites\app-005\lecture_du_plan.py ..\atelya\lectures-claude\app-005-fiche.json

Le plan : agence, murs gris cernés d'un trait, surfaces écrites dans chaque pièce, pas de cotes ; rose des vents (le nord
est à GAUCHE de l'image) ; un balcon filant sur toute la façade de droite (donc au sud).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# ---------------------------------------------------------------- les murs : axe (x0, y0, x1, y1), épaisseur
MURS = {
    # le pourtour
    "m_haut": ((272.5, 145.25, 790.0, 145.25), 8.5),
    "m_gauche": ((276.75, 141.0, 276.75, 477.0), 8.5),  # le mur des fenêtres de la chambre et de la salle d'eau (au nord)
    "m_facade": ((772.0, 141.0, 772.0, 662.0), 36.0),  # le mur épais des trois baies sur le balcon (au sud)
    "m_bas_sejour": ((502.0, 596.5, 790.0, 596.5), 8.0),
    "m_bas_entree": ((430.0, 662.5, 507.0, 662.5), 5.0),  # le mur de la porte d'entrée
    # le pourtour en gradins de la salle d'eau (un grand plein gris : gaines, cage d'escalier ou voisin)
    "m_sde_g1": ((272.5, 477.0, 314.0, 477.0), 8.0),
    "m_sde_g2": ((306.0, 473.0, 306.0, 504.0), 8.0),
    "m_sde_g3": ((302.0, 504.0, 325.0, 504.0), 8.0),
    "m_sde_g4": ((317.0, 500.0, 317.0, 551.0), 8.0),
    "m_sde_g5": ((313.0, 551.0, 347.0, 551.0), 8.0),
    "m_sde_g6": ((339.0, 547.0, 339.0, 602.0), 8.0),
    "m_sde_g7": ((335.0, 602.0, 392.0, 602.0), 8.0),
    # les cloisons
    "m_chambre_sejour": ((502.25, 141.0, 502.25, 662.5), 8.5),  # entre la chambre (puis l'entrée) et le séjour
    "m_placard_portes": ((277.0, 398.25, 432.5, 398.25), 6.5),  # les portes coulissantes du placard de la chambre
    "m_placard_droit": ((430.25, 395.0, 430.25, 438.0), 4.5),
    "m_placard_sde": ((277.0, 436.75, 432.5, 436.75), 4.0),
    "m_chambre_entree": ((430.0, 437.5, 502.0, 437.5), 6.0),  # le mur de la porte de la chambre
    "m_sde_entree": ((432.75, 437.0, 432.75, 662.5), 5.0),  # entre la salle d'eau (puis le petit placard) et l'entrée
    "m_pl_haut": ((388.0, 565.0, 433.0, 565.0), 4.0),  # le petit placard « Pl. » de l'entrée
    "m_pl_gauche": ((390.0, 563.0, 390.0, 617.0), 4.0),
    "m_pl_bas": ((388.0, 615.0, 433.0, 615.0), 4.0),
    # les pleins dessinés dans les pièces
    "m_plein_chambre": ((281.0, 159.0, 403.0, 159.0), 19.0),  # surépaisseur du mur du haut de la chambre
    "m_plein_sejour": ((573.0, 161.5, 754.0, 161.5), 24.0),  # surépaisseur du mur du haut du séjour (un placard de 0,22 m² y est creusé)
    "m_saillie_sejour": ((600.0, 582.75, 662.0, 582.75), 19.5),  # plein qui avance dans le séjour, contre le mur du bas (conduit ?)
    "m_retour_sejour": ((506.5, 332.5, 546.0, 332.5), 4.0),  # trait fin qui avance dans le séjour depuis le mur de la chambre
}

# ---------------------------------------------------------------- les ouvertures : type, bords, mur
OUVERTURES = {
    "o_entree": ("porte", (437.0, 662.5, 492.5, 662.5), "m_bas_entree"),
    "o_sejour": ("porte", (502.25, 508.5, 502.25, 563.0), "m_chambre_sejour"),
    "o_sde": ("porte", (432.75, 509.5, 432.75, 565.5), "m_sde_entree"),
    "o_chambre": ("porte", (437.0, 437.5, 491.5, 437.5), "m_chambre_entree"),
    "o_placard": ("porte", (285.0, 398.25, 426.0, 398.25), "m_placard_portes"),  # portes coulissantes (flèches)
    "o_pl": ("porte", (432.75, 572.0, 432.75, 616.0), "m_sde_entree"),  # porte du petit placard
    "f_chambre_1": ("fenetre", (276.75, 186.5, 276.75, 242.5), "m_gauche"),
    "f_chambre_2": ("fenetre", (276.75, 302.0, 276.75, 358.0), "m_gauche"),
    "f_sde": ("fenetre", (276.75, 438.0, 276.75, 474.0), "m_gauche"),
    "f_sejour_1": ("porte_fenetre", (772.0, 208.5, 772.0, 282.0), "m_facade"),
    "f_sejour_2": ("porte_fenetre", (772.0, 326.5, 772.0, 437.5), "m_facade"),  # la grande, au milieu (flèches)
    "f_sejour_3": ("porte_fenetre", (772.0, 491.5, 772.0, 565.0), "m_facade"),
}

# ---------------------------------------------------------------- les pièces : nom écrit, type, point, contour intérieur
PIECES = {
    "p_chambre": ("Chambre", "chambre", (390.0, 300.0),
                  [(281.0, 168.5), (403.0, 168.5), (403.0, 149.5), (498.0, 149.5), (498.0, 434.5), (432.5, 434.5),
                   (432.5, 395.0), (281.0, 395.0)]),
    "p_placard": ("Placard", "placard", (350.0, 418.0),
                  [(281.0, 401.5), (428.0, 401.5), (428.0, 434.75), (281.0, 434.75)]),
    "p_sde": ("Salle d'eau / WC", "salle_d_eau", (380.0, 520.0),
              [(281.0, 438.75), (430.25, 438.75), (430.25, 563.0), (392.0, 563.0), (392.0, 598.0), (343.0, 598.0),
               (343.0, 547.0), (321.0, 547.0), (321.0, 500.0), (310.0, 500.0), (310.0, 473.0), (281.0, 473.0)]),
    "p_entree": ("Entrée", "entree", (466.0, 600.0),
                 [(435.25, 440.5), (498.0, 440.5), (498.0, 660.0), (435.25, 660.0)]),
    "p_pl": ("Pl.", "placard", (410.0, 590.0),
             [(392.0, 567.0), (430.25, 567.0), (430.25, 613.0), (392.0, 613.0)]),
    "p_sejour": ("Séjour / Cuisine", "sejour", (640.0, 330.0),
                 [(506.5, 149.5), (573.0, 149.5), (573.0, 173.5), (754.0, 173.5), (754.0, 592.5), (662.0, 592.5),
                  (662.0, 573.0), (600.0, 573.0), (600.0, 592.5), (506.5, 592.5)]),
}

# ---------------------------------------------------------------- les surfaces écrites : texte, valeur, cadre, pièce
SURFACES = [
    ("14,14 m²", 14.14, (360.0, 280.0, 424.0, 299.0), "p_chambre"),
    ("1,49 m²", 1.49, (298.0, 418.0, 378.0, 440.0), "p_placard"),
    ("4,34 m²", 4.34, (341.0, 485.0, 398.0, 509.0), "p_sde"),
    ("3,59 m²", 3.59, (438.0, 541.0, 492.0, 561.0), "p_entree"),
    ("0,54 m²", 0.54, (396.0, 576.0, 426.0, 612.0), "p_pl"),
    ("27,32 m² au sol", 27.32, (591.0, 395.0, 692.0, 410.0), "p_sejour"),  # écrit aussi « 27,19 m² » (loi Carrez) juste au-dessus
    ("51,51 m²", 51.51, (211.0, 85.0, 264.0, 103.0), None),  # « Superficie loi Carrez totale : 51,51 m² » ; au sol : 51,64 m²
]

DOUTES = [
    ("Les trois baies de la façade donnent sur un balcon filant : lues comme des portes-fenêtres (le plan ne le dit pas ; "
     "celle du milieu porte des flèches d'ouverture).", "faible", (750.0, 200.0, 795.0, 570.0), "f_sejour_2"),
    ("Un balcon est dessiné sur toute la façade de droite (écrit « Balcon ») : il n'a pas de place dans cette fiche.",
     "faible", (790.0, 141.0, 852.0, 663.0), None),
    ("Trait fin qui avance dans le séjour depuis le mur de la chambre (environ 40 px) : cloisonnette, retour de meuble ou bout de "
     "plan de travail ? Lu comme une cloison fine.", "faible", (504.0, 326.0, 550.0, 339.0), "m_retour_sejour"),
    ("Dans la surépaisseur du mur du haut de la chambre, une niche et un trait fin (tablette ?) : non lus ; la chambre va "
     "jusqu'au mur fin à cet endroit.", "faible", (400.0, 147.0, 500.0, 162.0), "p_chambre"),
    ("Un placard de 0,22 m² est creusé dans la surépaisseur du mur du haut du séjour (portes vers le séjour) : lu comme un plein.",
     "faible", (708.0, 147.0, 757.0, 176.0), "m_plein_sejour"),
    ("Plein qui avance dans le séjour contre le mur du bas (conduit, cheminée ?) : lu comme un plein de toute la hauteur.",
     "faible", (597.0, 570.0, 665.0, 595.0), "m_saillie_sejour"),
    ("Le pourtour en gradins de la salle d'eau borde un grand plein gris : ses murs sont posés sur ce bord, épaisseur supposée.",
     "faible", (272.0, 470.0, 395.0, 606.0), "p_sde"),
    ("Le nord est à gauche de l'image (rose des vents) : la façade du balcon regarde le sud.", "faible", (95.0, 370.0, 165.0, 430.0), None),
    ("Aucune hauteur sous plafond écrite sur le plan.", "faible", None, None),
]


def fiche() -> dict:
    return {
        "schema": "lecture-claude/0.1",
        "image": {"nom": "envoi.png", "largeur": 935, "hauteur": 687},
        "murs": [{"id": i, "axe": list(a), "epaisseur_px": e} for i, (a, e) in MURS.items()],
        "ouvertures": [{"id": i, "type": t, "bords": list(b), "mur": m} for i, (t, b, m) in OUVERTURES.items()],
        "pieces": [{"id": i, "nom": n, "type": t, "point": list(p), "contour": [list(q) for q in c]}
                   for i, (n, t, p, c) in PIECES.items()],
        "cotes": [],
        "surfaces": [{"texte": t, "valeur_m2": v, "cadre": list(c), "piece": p} for t, v, c, p in SURFACES],
        "textes": [],
        "echelle_proposee": {"px_par_m": 61.7, "source": "surfaces",
                             "explication": "Aucune cote ni barre d'échelle. Le séjour (27,32 m² au sol), la chambre (14,14 m²) et "
                                            "l'entrée (3,59 m²) donnent la même échelle, entre 61,5 et 62,1 px par mètre."},
        "niveau_lu": None,
        "autres_niveaux": [],
        "doutes": [{"raison": r, "gravite": g, "cadre": list(c) if c else None, "element": e} for r, g, c, e in DOUTES],
    }


if __name__ == "__main__":
    sortie = Path(sys.argv[1])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(fiche(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fiche écrite : {sortie}", flush=True)
