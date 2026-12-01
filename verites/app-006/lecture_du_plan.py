r"""APP-006 (maison de NT, logement de TRAVAIL de la semaine en autonomie) : la LECTURE DU PLAN par Claude, à la place de l'appel
payant à l'API. UN SEUL NIVEAU LU : le REZ-DE-CHAUSSÉE (la maison en a quatre, dessinés côte à côte sur la même image).

Lue le 1/12/2026 au soir sur l'image exacte qu'on enverrait (1 206 × 616 px, ..\atelya\lectures-claude\app-006\envoi.png), à l'œil
sur des agrandissements quadrillés (× 3 et × 5, outils/lecture_claude/agrandir_plan.py, ..\atelya\lectures-claude\app-006\zoom\).
Tout est en PIXELS de cette image ; seule l'échelle PROPOSÉE est donnée.
Réserve : la planche de vignettes des photos de ce dépôt avait été vue AVANT (pour trouver le plan et répartir les photos par
niveau) : les deux baies de la façade de la terrasse sont dites « porte_fenetre » en le sachant. Logement de travail, pas un examen.

    ..\atelya\.venv\Scripts\python.exe verites\app-006\lecture_du_plan.py ..\atelya\lectures-claude\app-006-fiche.json

Le plan : agence, murs gris cernés d'un trait, surfaces écrites dans chaque pièce (loi Carrez, et « au sol » pour l'entrée et le
palier qui ont des escaliers), pas de cotes ; rose des vents en haut (le nord semble à GAUCHE de l'image) ; une terrasse de
33,60 m² (hors Carrez) devant la façade de droite. Le rez-de-chaussée est petit sur l'image (~28 px par mètre) : les murs se lisent
à ±1 px (±4 cm).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# ---------------------------------------------------------------- les murs : axe (x0, y0, x1, y1), épaisseur
MURS = {
    # le pourtour
    "m_haut": ((375.0, 152.5, 591.3, 152.5), 6.0),
    "m_gauche": ((378.3, 149.5, 378.3, 543.7), 6.7),  # la façade de la porte d'entrée, du WC et de la cuisine
    "m_droite": ((588.0, 149.5, 588.0, 525.0), 6.5),  # la façade de la terrasse (séjour, salle à manger)
    "m_bas_sam": ((447.0, 521.7, 591.3, 521.7), 7.0),
    "m_cuisine_droite": ((452.3, 518.2, 452.3, 543.7), 5.5),  # la cuisine avance plus bas que la salle à manger
    "m_cuisine_bas": ((375.0, 541.0, 455.0, 541.0), 5.7),
    # les cloisons
    "m_entree_palier": ((437.7, 152.5, 437.7, 296.8), 2.7),
    "m_palier_escalier": ((488.3, 152.5, 488.3, 296.8), 2.7),  # l'escalier droit qui descend au sous-sol (fermé des deux côtés)
    "m_escalier_sejour": ((515.3, 152.5, 515.3, 296.8), 2.5),
    "m_entree_bas": ((378.3, 292.0, 437.7, 292.0), 3.4),
    "m_palier_bas": ((437.7, 296.8, 516.3, 296.8), 3.2),
    "m_wc_dgt": ((413.2, 292.0, 413.2, 369.5), 2.4),
    "m_wc_haut": ((378.3, 318.3, 413.2, 318.3), 2.4),  # entre le WC et le petit placard au-dessus
    "m_dgt_cuisine": ((378.3, 369.5, 464.5, 369.5), 2.7),
    "m_dgt_sam": ((464.5, 296.8, 464.5, 310.3), 3.0),  # bout de mur : le dégagement s'ouvre ensuite sur la salle à manger
    "m_cuisine_sam": ((464.5, 358.7, 464.5, 434.0), 3.0),
    "m_cuisine_ressaut": ((450.5, 434.0, 464.5, 434.0), 2.6),
    "m_cuisine_sam_bas": ((450.5, 434.0, 450.5, 521.7), 3.0),
    # le petit placard contre la façade, entre le séjour et la salle à manger
    "m_placard_sam_g": ((571.8, 295.7, 571.8, 332.3), 3.4),
    "m_placard_sam_haut": ((570.1, 295.7, 588.0, 295.7), 2.7),
    "m_placard_sam_bas": ((570.1, 332.3, 588.0, 332.3), 2.7),
    # le plein dessiné dans la cuisine contre la façade (conduit ?)
    "m_plein_cuisine": ((378.3, 429.5, 396.3, 429.5), 11.6),
}

# ---------------------------------------------------------------- les ouvertures : type, bords, mur
OUVERTURES = {
    "o_entree": ("porte", (378.3, 252.0, 378.3, 277.0), "m_gauche"),  # la flèche d'entrée du plan la montre
    "o_entree_dgt": ("porte", (414.0, 292.0, 433.0, 292.0), "m_entree_bas"),
    "o_palier_dgt": ("porte", (441.0, 296.8, 458.0, 296.8), "m_palier_bas"),
    "o_wc": ("porte", (413.2, 330.0, 413.2, 350.0), "m_wc_dgt"),
    "o_placard": ("porte", (385.0, 318.3, 409.0, 318.3), "m_wc_haut"),  # deux petits battants
    "o_cuisine": ("porte", (432.0, 369.5, 452.0, 369.5), "m_dgt_cuisine"),
    "o_placard_sam": ("porte", (571.8, 300.0, 571.8, 322.0), "m_placard_sam_g"),
    "f_wc": ("fenetre", (378.3, 333.0, 378.3, 349.0), "m_gauche"),
    "f_cuisine_1": ("fenetre", (378.3, 390.0, 378.3, 419.0), "m_gauche"),
    "f_cuisine_2": ("fenetre", (378.3, 451.0, 378.3, 471.0), "m_gauche"),
    "f_cuisine_bas": ("fenetre", (401.0, 541.0, 433.0, 541.0), "m_cuisine_bas"),
    "f_sejour": ("porte_fenetre", (588.0, 193.0, 588.0, 271.0), "m_droite"),
    # (relu le 1/12 à 23 h, après avoir vu les photos : les petits traits du plan à y ≈ 413 et 447 séparent deux baies par un pan
    # de mur de ~1,2 m — celui du tableau sur les photos 01 et 03 ; première lecture : une seule baie de 360 à 498)
    "f_sam_1": ("porte_fenetre", (588.0, 364.0, 588.0, 413.0), "m_droite"),
    "f_sam_2": ("porte_fenetre", (588.0, 447.0, 588.0, 486.0), "m_droite"),
}

# ---------------------------------------------------------------- les pièces : nom écrit, type, point, contour intérieur
PIECES = {
    "p_entree": ("Entrée", "entree", (410.0, 262.0),
                 [(381.7, 155.5), (436.3, 155.5), (436.3, 290.3), (381.7, 290.3)]),
    "p_palier": ("Palier", "degagement", (463.0, 262.0),
                 [(439.0, 155.5), (487.0, 155.5), (487.0, 295.2), (439.0, 295.2)]),
    "p_escalier": (None, "escalier", (502.0, 225.0),
                   [(489.7, 155.5), (514.0, 155.5), (514.0, 295.2), (489.7, 295.2)]),
    "p_sejour": ("Séjour", "sejour", (550.0, 250.0),
                 [(516.6, 155.5), (584.7, 155.5), (584.7, 294.3), (516.6, 294.3)]),
    "p_sam": ("Salle à manger", "sejour", (525.0, 440.0),
              [(466.0, 298.4), (516.6, 298.4), (516.6, 294.3), (570.1, 294.3), (570.1, 334.0), (584.7, 334.0),
               (584.7, 518.2), (452.0, 518.2), (452.0, 435.3), (466.0, 435.3)]),
    "p_dgt": ("Dgt", "degagement", (440.0, 340.0),
              [(414.4, 293.7), (436.3, 293.7), (436.3, 298.4), (463.0, 298.4), (463.0, 368.1), (414.4, 368.1)]),
    "p_wc": ("WC", "wc", (397.0, 350.0),
             [(381.7, 319.5), (412.0, 319.5), (412.0, 368.1), (381.7, 368.1)]),
    "p_placard": (None, "placard", (397.0, 305.0),
                  [(381.7, 293.7), (412.0, 293.7), (412.0, 317.1), (381.7, 317.1)]),
    "p_cuisine": ("Cuisine", "cuisine", (415.0, 490.0),
                  [(381.7, 370.8), (463.0, 370.8), (463.0, 432.7), (449.0, 432.7), (449.0, 538.2), (381.7, 538.2),
                   (381.7, 435.3), (396.3, 435.3), (396.3, 423.7), (381.7, 423.7)]),
    "p_placard_sam": (None, "placard", (579.0, 314.0),
                      [(573.5, 297.0), (584.7, 297.0), (584.7, 331.0), (573.5, 331.0)]),
}

# ---------------------------------------------------------------- les surfaces écrites : texte, valeur, cadre, pièce
SURFACES = [
    ("6,77 m² au sol", 6.77, (396.0, 255.0, 428.0, 276.0), "p_entree"),  # « 2,65 m² » en loi Carrez juste au-dessus
    ("5,14 m² au sol", 5.14, (451.0, 255.0, 481.0, 276.0), "p_palier"),  # « 3,47 m² » en loi Carrez juste au-dessus
    ("13,75 m²", 13.75, (525.0, 227.0, 573.0, 240.0), "p_sejour"),
    ("4,60 m²", 4.60, (422.0, 322.0, 457.0, 333.0), "p_dgt"),
    ("1,60 m²", 1.60, (385.0, 339.0, 407.0, 368.0), "p_wc"),
    ("30,95 m²", 30.95, (502.0, 412.0, 549.0, 425.0), "p_sam"),
    ("15,04 m²", 15.04, (395.0, 457.0, 442.0, 470.0), "p_cuisine"),
]

TEXTES = [
    ("Rez-de-chaussée", (500.0, 133.0, 612.0, 147.0), "autre"),
]

DOUTES = [
    ("L'image dessine QUATRE niveaux d'une maison (sous-sol, rez-de-chaussée, 1er et 2e étages) : seul le rez-de-chaussée est lu ; "
     "les escaliers mènent aux autres niveaux.", "fort", (365.0, 125.0, 615.0, 550.0), None),
    ("Entrée et palier : leurs surfaces « au sol » (6,77 et 5,14 m²) sont plus petites que leur dessin (~9 et ~8,5 m² à l'échelle des "
     "autres pièces) : les escaliers dessinés dedans ne sont probablement pas comptés. Les escaliers ne sont pas lus comme des murs.",
     "faible", (380.0, 155.0, 490.0, 296.0), "p_palier"),
    ("L'escalier droit entre le palier et le séjour (il descend au sous-sol) est fermé des deux côtés par un trait : on ne voit pas "
     "par où l'on y entre ; lu comme une pièce « escalier » sans porte.", "faible", (488.0, 155.0, 516.0, 298.0), "p_escalier"),
    ("Séjour et salle à manger ne sont séparés par aucun mur : limite posée dans le prolongement du mur du palier.",
     "faible", (516.0, 285.0, 585.0, 305.0), "p_sam"),
    ("Le dégagement s'ouvre sur la salle à manger sans porte (entre les deux bouts de mur).", "faible",
     (460.0, 305.0, 470.0, 362.0), "p_dgt"),
    ("Façade de la terrasse : une baie au séjour et deux à la salle à manger, lues comme portes-fenêtres ; les deux de la salle à "
     "manger sont séparées par un court pan de mur marqué de petits traits (lu comme un mur). En haut à droite du séjour, un trait "
     "clair dans le mur (petite fenêtre ?) : non lu.", "faible", (580.0, 155.0, 596.0, 500.0), "f_sam_1"),
    ("Le mur du bas de la salle à manger a une coupure sans arc de porte (vers x 540) : là où la ligne de la terrasse le croise ; "
     "non lue.", "faible", (528.0, 515.0, 552.0, 528.0), "m_bas_sam"),
    ("Petit rectangle au-dessus du WC avec deux petits battants côté WC : lu comme un placard.", "faible",
     (380.0, 292.0, 414.0, 320.0), "p_placard"),
    ("Petit rectangle contre la façade, avec une porte vers la salle à manger : lu comme un placard (conduit de cheminée ?).",
     "faible", (568.0, 292.0, 590.0, 336.0), "p_placard_sam"),
    ("Plein dessiné dans la cuisine contre la façade : lu comme un plein de toute la hauteur.", "faible",
     (380.0, 422.0, 398.0, 437.0), "m_plein_cuisine"),
    ("La rose des vents est en haut au milieu ; le nord semble à gauche de l'image : la terrasse regarderait le sud.", "faible",
     (565.0, 10.0, 615.0, 55.0), None),
    ("Aucune hauteur sous plafond écrite sur le plan.", "faible", None, None),
]

AUTRES_NIVEAUX = [
    ((40.0, 125.0, 365.0, 535.0), "Sous-sol"),
    ((660.0, 125.0, 945.0, 545.0), "1er étage"),
    ((940.0, 125.0, 1175.0, 505.0), "2e étage"),
]


def fiche() -> dict:
    return {
        "schema": "lecture-claude/0.1",
        "image": {"nom": "envoi.png", "largeur": 1206, "hauteur": 616},
        "murs": [{"id": i, "axe": list(a), "epaisseur_px": e} for i, (a, e) in MURS.items()],
        "ouvertures": [{"id": i, "type": t, "bords": list(b), "mur": m} for i, (t, b, m) in OUVERTURES.items()],
        "pieces": [{"id": i, "nom": n, "type": t, "point": list(p), "contour": [list(q) for q in c]}
                   for i, (n, t, p, c) in PIECES.items()],
        "cotes": [],
        "surfaces": [{"texte": t, "valeur_m2": v, "cadre": list(c), "piece": p} for t, v, c, p in SURFACES],
        "textes": [{"texte": t, "cadre": list(c), "genre": g} for t, c, g in TEXTES],
        "echelle_proposee": {"px_par_m": 28.0, "source": "surfaces",
                             "explication": "Aucune cote ni barre d'échelle. La cuisine (15,04 m²), la salle à manger (30,95 m²), "
                                            "le dégagement (4,60 m²) et le séjour (13,75 m²) donnent entre 26,9 et 29,7 px par "
                                            "mètre ; l'entrée et le palier (escaliers) sont écartés."},
        "niveau_lu": "Rez-de-chaussée",
        "autres_niveaux": [{"cadre": list(c), "nom": n} for c, n in AUTRES_NIVEAUX],
        "doutes": [{"raison": r, "gravite": g, "cadre": list(c) if c else None, "element": e} for r, g, c, e in DOUTES],
    }


if __name__ == "__main__":
    sortie = Path(sys.argv[1])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(fiche(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"fiche écrite : {sortie}", flush=True)
