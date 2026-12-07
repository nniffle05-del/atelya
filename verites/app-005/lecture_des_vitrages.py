r"""APP-005 (« Appartement A », logement de travail) : LE DESSIN DES FENÊTRES LU PAR CLAUDE, à la place du service payant.

Lu le 30/11/2026 dans la conversation, sur les images agrandies et graduées de ..\atelya\lectures-photos\app-005\
envoi-vitrages (préparées par l'étape « lectures » de la chaîne) et sur les photos entières. Format : moteur/vitrages.py 0.4.
Fiche écrite par : outils/lecture_photos/ecrire_vitrages.py app-005 ; à REGARDER avec « preparer_vitrages.py controle ».

Le séjour : trois portes-fenêtres à deux battants de trois carreaux, OUVERTES vers l'intérieur sur toutes les photos : on voit
le dehors sans vitre. Elles sont lues sur la photo 02, prise face à la façade ; leur dessin est dit FERMÉ (deux vantaux qui se
partagent l'ouverture, deux traverses chacun aux hauteurs vues sur les battants ouverts) ; depuis le 7/12/2026 (demande de
NT) elles sont dites « ouverte » : la maquette ouvre leurs battants vers la pièce, comme sur les photos.
Sous chacune, un seuil d'une trentaine de centimètres ; devant, le garde-corps en fer forgé du balcon (frise en haut, barreaux
tournés), dit ici comme un garde-corps de fenêtre : le balcon lui-même n'a pas encore de place dans la maquette.
La chambre : la grande fenêtre à deux battants de trois carreaux, fermée, blanche de lumière (« lueur »), garde-corps en fer
forgé à volutes ; l'image agrandie tombait à côté (appareil mal placé) : lue sur la photo entière, à 5 px près.
Les autres vues des mêmes fenêtres (de biais, coupées, ou derrière un battant ouvert) sont dites « non » : une seule photo par
fenêtre sert, la mieux placée.
"""
_SOL_02, _PLAFOND_02 = [[350, 513], [690, 513]], [[300, 97], [900, 97]]  # photo 02 : le pied et le haut du mur de la façade, vus de face

VITRAGES = {
    "photo-01": [{"baie": "O10", "vue": "non"}, {"baie": "O11", "vue": "non"}, {"baie": "O12", "vue": "non"}],
    "photo-02": [
        # O10, à gauche : son battant de gauche et le volet replié cachent le bord gauche ; une chaise passe devant, en bas
        {"baie": "O10", "ouverte": True, "coins": [[34, 138], [104, 138], [104, 461], [34, 461]], "traverses": [[226, 230, 226, 230], [343, 347, 343, 347]],
         "caches": [[22, 130, 66, 470], [48, 372, 100, 470]], "garde_corps": [319, 319], "genre_garde_corps": "fer_forge",
         "cadre": [[22, 130], [188, 130], [188, 466], [22, 466]], "sol": _SOL_02, "plafond": _PLAFOND_02},
        {"baie": "O10", "coins": [[108, 138], [176, 138], [176, 461], [108, 461]], "traverses": [[226, 230, 226, 230], [343, 347, 343, 347]],
         "garde_corps": [319, 319]},
        # O11, au milieu : grande ouverte ; sur le balcon une table et deux chaises de bistrot (ce n'est pas le dehors lointain)
        {"baie": "O11", "ouverte": True, "coins": [[450, 138], [522, 138], [522, 460], [450, 460]], "traverses": [[226, 230, 226, 230], [342, 346, 342, 346]],
         "caches": [[470, 345, 600, 462]], "garde_corps": [308, 308], "genre_garde_corps": "fer_forge",
         "cadre": [[442, 130], [606, 130], [606, 465], [442, 465]], "sol": _SOL_02, "plafond": _PLAFOND_02},
        {"baie": "O11", "coins": [[526, 138], [598, 138], [598, 460], [526, 460]], "traverses": [[226, 230, 226, 230], [342, 346, 342, 346]],
         "caches": [[470, 345, 600, 462]], "garde_corps": [308, 308]},
        # O12, à droite : le battant de gauche (ouvert) passe devant le bord gauche, le volet et le battant de droite devant le droit
        {"baie": "O12", "ouverte": True, "coins": [[816, 138], [890, 138], [890, 456], [816, 456]], "traverses": [[225, 229, 225, 229], [340, 344, 340, 344]],
         "caches": [[800, 130, 834, 520]], "garde_corps": [309, 309], "genre_garde_corps": "fer_forge",
         "cadre": [[808, 130], [975, 130], [975, 466], [808, 466]], "sol": _SOL_02, "plafond": _PLAFOND_02},
        {"baie": "O12", "coins": [[894, 138], [968, 138], [968, 456], [894, 456]], "traverses": [[225, 229, 225, 229], [340, 344, 340, 344]],
         "caches": [[924, 130, 985, 470]], "garde_corps": [309, 309]},
    ],
    "photo-03": [{"baie": "O11", "vue": "non"}, {"baie": "O12", "vue": "non"}],
    "photo-04": [{"baie": "O10", "vue": "non"}, {"baie": "O11", "vue": "non"}],
    "photo-06": [{"baie": "O10", "vue": "non"}],
    "photo-07": [
        {"baie": "O8", "vue": "lueur", "coins": [[13, 52], [123, 68], [123, 470], [13, 492]],
         "traverses": [[203, 208, 206, 211], [341, 346, 338, 343]], "garde_corps": [362, 366], "genre_garde_corps": "fer_forge",
         "cadre": [[3, 40], [290, 98], [290, 478], [3, 500]],
         # 7/12/2026 : sa hauteur n'était pas mesurée (0,95 à 2,20 m par défaut : bien trop petite sur la planche). Le pied du
         # mur se voit net sous la fenêtre (relu sur la photo agrandie) ; le haut du mur se fond dans le plafond : pas dit
         "sol": [[10, 594], [310, 522]]},
        {"baie": "O8", "vue": "lueur", "coins": [[150, 75], [262, 95], [262, 452], [150, 465]],
         "traverses": [[210, 215, 214, 219], [336, 341, 333, 338]], "garde_corps": [367, 370]},
        {"baie": "O7", "vue": "non"},  # la seconde fenêtre, loin et derrière un rideau
    ],
    "photo-09": [{"baie": "O11", "vue": "non"}],
}
