r"""APP-006 (maison de NT, rez-de-chaussée seul ; logement de travail) : LE DESSIN DES FENÊTRES LU PAR CLAUDE, à la place du service
payant.

Lu le 1/12/2026 au soir dans la conversation, sur les images agrandies et graduées de ..\atelya\lectures-photos\app-006\
envoi-vitrages (préparées par l'étape « lectures » de la chaîne) et sur les photos entières. Format : moteur/vitrages.py 0.3.
Fiche écrite par : outils/lecture_photos/ecrire_vitrages.py app-006 ; à REGARDER avec « preparer_vitrages.py controle ».

La salle à manger : DEUX portes-fenêtres (O13 au nord, O14 au sud, plan relu le 1/12 à 23 h), chacune à DEUX battants (une vitre chacun), grands ouverts vers l'intérieur sur la terrasse ;
O13 lue sur la photo 03 (la plus de face), O14 sur la photo 01 ; dessin dit FERMÉ (deux vantaux qui se partagent l'ouverture). Pas de garde-corps
(rez-de-chaussée). Le haut est sous un coffre de volet roulant : le plafond n'est pas dit.
La cuisine : la fenêtre du fond (O11), un seul vantail, vue sur la maison voisine et une haie.
Photo 02 : le 1/12, l'image dite « O12 » montrait en réalité la porte-fenêtre de la SALLE À MANGER (appareil mal placé) et n'avait
pas été lue ; le 4/12 l'appareil est juste, la baie s'appelle O13 et elle est lue (voir plus bas).
NON LUES, et pourquoi : photo 04 « O9 » :
l'image tombe sur un mur nu (la fenêtre est à côté) ; photo 01 « O12 » : le séjour au loin, trop petit. La photo 01 « O14 »
(de biais) est lue pour la VUE (la plus large du jardin), sans le tour de la menuiserie.
"""
VITRAGES = {
    "photo-01": [
        {"baie": "O12", "vue": "non"},
        {"baie": "O13", "vue": "non"},  # la baie du fond, derrière la suspension
        # O14, de biais, battants grands ouverts : la baie sort de la photo à droite (pas de « cadre ») ; c'est la vue la plus
        # large du jardin (la photo 03 ne le montre qu'en petit) : lue pour peindre la vue (1/12, 23 h : sans elle, la toile de
        # cette baie était presque toute remplie d'une couleur moyenne)
        {"baie": "O14", "coins": [[925, 222], [1206, 185], [1206, 625], [925, 560]]},
    ],
    "photo-02": [
        # (4/12/2026) l'appareil de cette photo est enfin placé dans la SALLE À MANGER (chantier 11 : passage ouvert, lignes de
        # la photo) : ce que la chaîne appelait « O12 » le 1/12 était bien la porte-fenêtre nord de la salle à manger, O13.
        # O12 (la fenêtre du séjour, au fond du passage, derrière ses rideaux) : trop petite et cachée pour montrer le dehors.
        {"baie": "O12", "vue": "non"},
        # O13, de biais, le battant de gauche grand ouvert vers l'intérieur : l'ouverture sort de la photo à droite (pas de
        # « cadre »). Lue pour la vue (le jardin : arbres, haie, terrasse) ; le seuil, de (925, 600) à (1190, 625), n'est pas dit : le format
        # ne prend le pied du mur qu'avec le tour de la menuiserie.
        {"baie": "O13", "coins": [[912, 199], [1206, 166], [1206, 626], [912, 598]]},
    ],
    "photo-03": [
        # O13 : les deux battants grands ouverts ; le dessin dit fermé, chaque vantail prend la moitié de l'ouverture
        {"baie": "O13", "coins": [[296, 232], [370, 233], [370, 509], [296, 525]],
         # pas de « sol » : le pied du mur à gauche de la baie est peut-être celui du placard, pas de la façade
         "cadre": [[285, 222], [455, 226], [455, 498], [285, 532]]},
        {"baie": "O13", "coins": [[372, 233], [445, 234], [445, 492], [372, 508]]},
        {"baie": "O14", "vue": "non"},  # la seconde baie, au fond, cachée en partie par la suspension
    ],
    "photo-04": [
        {"baie": "O9", "vue": "non"},
        # O11 : la fenêtre du fond de la cuisine, au-dessus du plan de travail ; un seul vantail
        {"baie": "O11", "coins": [[143, 239], [209, 236], [209, 370], [143, 371]],
         "cadre": [[137, 230], [222, 228], [222, 377], [137, 378]]},
    ],
}
