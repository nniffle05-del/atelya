r"""APP-006 (maison de NT, rez-de-chaussée seul ; logement de travail) : LE DESSIN DES FENÊTRES LU PAR CLAUDE, à la place du service
payant.

Lu le 1/12/2026 au soir dans la conversation, sur les images agrandies et graduées de ..\atelya\lectures-photos\app-006\
envoi-vitrages (préparées par l'étape « lectures » de la chaîne) et sur les photos entières. Format : moteur/vitrages.py 0.3.
Fiche écrite par : outils/lecture_photos/ecrire_vitrages.py app-006 ; à REGARDER avec « preparer_vitrages.py controle ».

La salle à manger : grande porte-fenêtre à DEUX battants (une vitre chacun), grands ouverts vers l'intérieur sur la terrasse ;
lue sur la photo 03 (la plus de face) ; dessin dit FERMÉ (deux vantaux qui se partagent l'ouverture). Pas de garde-corps
(rez-de-chaussée). Le haut est sous un coffre de volet roulant : le plafond n'est pas dit.
La cuisine : la fenêtre du fond (O11), un seul vantail, vue sur la maison voisine et une haie.
NON LUES, et pourquoi : photo 02 « O12 » : l'image montre en réalité, à mon avis, la porte-fenêtre de la SALLE À MANGER (juste
après le placard), pas celle du séjour : appareil probablement mal tourné, la lire apprendrait une erreur ; photo 04 « O9 » :
l'image tombe sur un mur nu (la fenêtre est à côté) ; photo 01 « O12 » : le séjour au loin, trop petit ; photo 01 « O13 » :
même baie que la photo 03, vue de biais.
"""
VITRAGES = {
    "photo-01": [{"baie": "O12", "vue": "non"}, {"baie": "O13", "vue": "non"}],
    "photo-02": [{"baie": "O12", "vue": "non"}],
    "photo-03": [
        # O13 : les deux battants grands ouverts ; le dessin dit fermé, chaque vantail prend la moitié de l'ouverture
        {"baie": "O13", "coins": [[296, 232], [370, 233], [370, 509], [296, 525]],
         # pas de « sol » : le pied du mur à gauche de la baie est peut-être celui du placard, pas de la façade
         "cadre": [[285, 222], [455, 226], [455, 498], [285, 532]]},
        {"baie": "O13", "coins": [[372, 233], [445, 234], [445, 492], [372, 508]]},
    ],
    "photo-04": [
        {"baie": "O9", "vue": "non"},
        # O11 : la fenêtre du fond de la cuisine, au-dessus du plan de travail ; un seul vantail
        {"baie": "O11", "coins": [[143, 239], [209, 236], [209, 370], [143, 371]],
         "cadre": [[137, 230], [222, 228], [222, 377], [137, 378]]},
    ],
}
