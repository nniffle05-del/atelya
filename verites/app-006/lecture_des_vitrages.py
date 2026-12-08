r"""APP-006 (maison de NT, rez-de-chaussée seul ; logement de travail) : LE DESSIN DES FENÊTRES LU PAR CLAUDE, à la place du service
payant.

Lu le 1/12/2026 au soir dans la conversation, sur les images agrandies et graduées de ..\atelya\lectures-photos\app-006\
envoi-vitrages (préparées par l'étape « lectures » de la chaîne) et sur les photos entières. Format : moteur/vitrages.py 0.4.
Fiche écrite par : outils/lecture_photos/ecrire_vitrages.py app-006 ; à REGARDER avec « preparer_vitrages.py controle ».

La salle à manger : DEUX portes-fenêtres (O13 au nord, O14 au sud, plan relu le 1/12 à 23 h), chacune à DEUX battants (une vitre chacun), grands ouverts vers l'intérieur sur la terrasse ;
O13 lue sur la photo 03 (la plus de face), O14 sur la photo 01 ; dessin dit FERMÉ (deux vantaux qui se partagent l'ouverture).
Depuis le 7/12/2026 (demande de NT) elles sont dites « ouverte » : la maquette ouvre leurs battants vers la pièce.
O14 n'est vue en entier sur aucune photo : elle est dite « comme » O13 (le même modèle, à deux battants). Pas de garde-corps
(rez-de-chaussée). Le haut est sous un coffre de volet roulant : le plafond n'est pas dit.
La cuisine : la fenêtre du fond (O11), un seul vantail, vue sur la maison voisine et une haie.
NON LUES, et pourquoi : photo 02 « O12 » : l'image montre en réalité, à mon avis, la porte-fenêtre de la SALLE À MANGER (juste
après le placard), pas celle du séjour : appareil probablement mal tourné, la lire apprendrait une erreur ; photo 04 « O9 » :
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
        {"baie": "O14", "ouverte": True, "comme": "O13", "coins": [[925, 222], [1206, 185], [1206, 625], [925, 560]]},
    ],
    # O13 (demandée le 8/12/2026, quand la photo 02 est placée dans la salle à manger) : à l'endroit attendu l'image montre le
    # mur, la porte du placard et le BATTANT ouvert ; la baie est juste à droite et sort de la photo : non lue ici (elle
    # l'est sur la photo 03)
    "photo-02": [{"baie": "O12", "vue": "non"}, {"baie": "O13", "vue": "non"}],
    "photo-03": [
        # O13 : les deux battants grands ouverts ; le dessin dit fermé, chaque vantail prend la moitié de l'ouverture
        {"baie": "O13", "ouverte": True, "coins": [[296, 232], [370, 233], [370, 509], [296, 525]],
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
