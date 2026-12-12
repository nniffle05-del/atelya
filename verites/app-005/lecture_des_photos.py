r"""APP-005 (« Appartement A », logement de travail de la semaine en autonomie) : LES PHOTOS LUES PAR CLAUDE, à la place du
service payant.

Lues le 30/11/2026 dans la conversation, une par une, sur les photos numérotées de ..\atelya\lectures-photos\app-005\envoi
(préparées par la chaîne elle-même : étape « lectures », outils/lecture_photos/lectures_a_faire.py). Aucun relevé à la main
n'existe pour ce logement. Format des notes : moteur/lecture_photos.fiche_depuis_notes.
Fiche écrite par : outils/lecture_photos/ecrire_lecture.py app-005

Le logement : séjour-cuisine sous trois portes-fenêtres à deux battants (ouverts vers l'intérieur sur les photos) donnant sur
un balcon à garde-corps en fer forgé ; cheminée de marbre noir et miroir trumeau ; cuisine blanche laquée le long du mur
opposé à la façade (colonnes, puis four, plaque, évier), mur gris-vert derrière ; chambre à mur vert foncé ; salle d'eau bleu
canard, faïence blanche en bandeaux ; parquet clair à lames partout, carreaux gris dans la salle d'eau.
À NOTER POUR LE POINT 2 (les murs), que ce format ne sait pas encore dire : mur vert foncé de la chambre (mur du lit, à
droite), murs bleu canard de la salle d'eau avec faïence blanche (douche et crédence du lavabo), mur gris-vert de la cuisine
et de la niche à étagères, corniche simple partout, plinthes blanches hautes.
"""
NOTES = {
    "photo-01": {"objets": "1 canape gris, tissu, accoudoirs droits, pieds métal ; 2 table_basse noire, laquée, ovale ; 3 table blanche, rectangulaire, pieds métal ; 4 chaise bois clair, contreplaqué, pieds métal, industriel ; "
                           "5 faux ; 6 rideaux blancs ; 7 chaise bois clair, contreplaqué, pieds métal, industriel ; 8 radiateur plat, blanc ; 9 meuble_tv bois clair, bas ; "
                           "10 fauteuil blanc, coque pivotante ; 11 rideaux blancs ; 12 faux ; 13 faux ; 14 tableau ; 15 tableau ; 16 faux ; "
                           "17 tableau ; 18 tableau",
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "manquants": "porte_fenetre 840,100,1150,470 ; porte_fenetre 520,160,700,440 ; porte_fenetre 310,195,440,450 ; "
                              "cheminee 1030,350,1206,676 marbre noir ; radiateur 455,355,525,440 plat, blanc", "corniche": "simple"},
    "photo-02": {"objets": "1 table_basse noire, laquée, ovale ; 2 faux ; 3 meuble_tv bois clair, bas ; 4 television ; 5 chaise bois clair, contreplaqué, pieds métal, industriel ; "
                           "6 faux ; 7 autre panier en fil ; 8 tableau ; 9 tableau ; 10 faux",
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "manquants": "porte_fenetre 20,130,190,470 ; porte_fenetre 440,135,620,465 ; porte_fenetre 800,135,945,455 ; "
                              "radiateur 225,375,395,490 plat, blanc ; radiateur 675,375,770,485 plat, blanc ; "
                              "rideaux 203,105,240,480 blancs ; rideaux 383,105,420,490 blancs ; rideaux 768,105,802,480 blancs", "corniche": "simple"},
    "photo-03": {"objets": "1 porte_fenetre ; 2 table_basse noire, laquée, ovale ; 3 porte blanche, moulurée ; 4 canape gris, tissu, accoudoirs droits, pieds métal ; 5 = 1 ; "
                           "6 cheminee marbre noir ; 7 miroir trumeau, cadre blanc mouluré ; 8 faux ; 9 faux ; 10 rideaux blancs ; "
                           "11 television ; 12 faux ; 13 meuble_tv bois clair, bas ; 14 tableau",
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "manquants": "porte_fenetre 410,95,500,440 ; autre 835,395,935,490 sculpture blanche en croix", "corniche": "simple"},
    "photo-04": {"objets": "1 table blanche, rectangulaire, pieds métal ; 2 chaise bois clair, contreplaqué, pieds métal, industriel ; 3 chaise bois clair, contreplaqué, pieds métal, industriel ; 4 chaise bois clair, contreplaqué, pieds métal, industriel ; "
                           "5 canape gris, tissu, accoudoirs droits, pieds métal ; 6 faux ; 7 fauteuil blanc, coque pivotante ; 8 rideaux blancs ; 9 table_basse noire, laquée, ovale ; "
                           "10 cheminee marbre noir ; 11 miroir trumeau, cadre blanc mouluré ; 12 porte blanche, moulurée ; "
                           "13 radiateur plat, blanc ; 14 television ; 15 autre sculpture blanche en croix ; 16 meuble_tv bois clair, bas ; "
                           "17 = 4 ; 18 tableau ; 19 = 10 ; 20 faux ; 21 faux",
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "manquants": "porte_fenetre 45,35,300,520 ; porte_fenetre 520,170,610,440", "corniche": "simple"},
    "photo-05": {"objets": "1 table blanche, rectangulaire, pieds métal ; 2 chaise bois clair, contreplaqué, pieds métal, industriel ; 3 meuble_cuisine_haut blanc, laqué ; "
                           "4 meuble_cuisine_bas blanc, laqué ; 5 colonne_cuisine blanche, laquée ; 6 chaise bois clair, contreplaqué, pieds métal, industriel ; "
                           "7 fauteuil blanc, coque pivotante ; 8 canape gris, tissu, accoudoirs droits, pieds métal ; 9 = 3 ; 10 four inox, encastré ; 11 meuble_cuisine_bas blanc, sous l'évier ; "
                           "12 cheminee marbre noir ; 13 miroir trumeau, cadre blanc mouluré ; 14 = 3 ; 15 television ; 16 porte blanche, moulurée ; "
                           "17 = 3 ; 18 = 3 ; 19 meuble_tv bois clair, bas ; 20 etagere_murale niche à étagères, fond gris ; 21 chaise bois clair, contreplaqué, pieds métal, industriel ; "
                           "22 plaque gaz ; 23 faux ; 24 evier",
                 # la rangée de la cuisine n'est pas dite ici (aucun de ses bouts ne touche un coin sur cette photo : les colonnes
                 # ont leur flanc libre côté séjour, les meubles bas sortent du cadre) : elle est dite par la photo 06
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "murs": [{"point": [520, 262], "sorte": "peinture", "couleur": "gris-vert", "corniche": "simple"},
                          {"point": [1000, 278], "sorte": "peinture", "couleur": "gris-vert", "etendue": "credence"}],
                 "blanc": [330, 300]},
    "photo-06": {"cuisine": "laquee barres plan=blanc", "objets": "1 table blanche, rectangulaire, pieds métal ; 2 colonne_cuisine blanche, laquée ; 3 meuble_cuisine_haut blanc, laqué ; "
                           "4 chaise bois clair, contreplaqué, pieds métal, industriel ; 5 = 2 ; 6 chaise bois clair, contreplaqué, pieds métal, industriel ; 7 rideaux blancs ; 8 porte_fenetre ; 9 rideaux blancs ; "
                           "10 etagere_murale niche sous un rampant, fond gris ; 11 lampadaire blanc, trépied ; 12 porte blanche, étroite, porte de placard ; "
                           "13 chaise bois clair, contreplaqué, pieds métal, industriel ; 14 meuble_cuisine_bas blanc, sous l'évier ; 15 = 2 ; 16 four inox, encastré ; 17 canape gris, tissu, accoudoirs droits, pieds métal ; "
                           "18 meuble_cuisine_bas blanc, étroit ; 19 faux ; 20 tableau ; 21 tableau ; 22 = 14 ; 23 plaque gaz ; 24 faux",
                 "sol": "lames", "sol_couleur": [190, 168, 140], "manquants": "evier 290,300,340,360",
                 "murs": [{"point": [300, 322], "sorte": "peinture", "couleur": "gris-vert", "etendue": "credence"}],
                 "blanc": [700, 150],
                 # le même mur vu de l'autre bout : les colonnes sortent de la photo à gauche, les meubles bas vont jusqu'au coin
                 "rangees": "vers16 : cadre colonnex2(2) bas*(18,16,14) coin", "corniche": "simple"},
    "photo-07": {"objets": "1 fenetre haute, deux battants, garde-corps en fer forgé ; 2 lit double, tête de lit beige capitonnée, linge blanc ; "
                           "3 autre échelle décorative en bois ; 4 radiateur plat, blanc ; 5 table_de_chevet bois foncé ; 6 rideaux blancs ; "
                           "7 rideaux blancs ; 8 tableau ; 9 tableau ; 10 tableau",
                 "sol": "lames", "sol_couleur": [190, 168, 140],
                 "manquants": "fenetre 505,185,565,370 ; table_de_chevet 590,388,662,412 bois foncé ; lampadaire 1010,355,1105,560 trépied bois",
                 "murs": [{"point": [1075, 250], "sorte": "peinture", "couleur": "vert foncé"}],
                 "blanc": [940, 320], "corniche": "moulure"},
    "photo-08": {"objets": "1 lavabo plan vasque blanc sur piètement chromé ; 2 miroir cadre chromé ; 3 douche à l'italienne, paroi vitrée ; "
                           "4 faux ; 5 faux ; 6 autre porte-savon ; 7 = 3 ; 8 faux",
                 "sol": "carreaux", "sol_couleur": [170, 166, 163], "manquants": "fenetre 495,175,555,430",
                 "murs": [{"point": [215, 300], "sorte": "peinture", "couleur": "bleu canard", "partout": True, "corniche": "aucune"},
                          # RELU LE 12/12/2026 : carreaux couchés d'environ 30 × 15 cm (deux rangs font la hauteur du robinet,
                          # 15 cm, deux fois), posés droit, les joints les uns au-dessus des autres
                          {"point": [1000, 400], "sorte": "faience", "couleur": "blanche", "etendue": "credence",
                           "carreaux": {"largeur_m": 0.30, "hauteur_m": 0.15, "pose": "droite"}},
                          {"point": [440, 330], "sorte": "faience", "couleur": "blanche",
                           "carreaux": {"largeur_m": 0.30, "hauteur_m": 0.15, "pose": "droite"}}],
                 "blanc": [1000, 400]},
    # photo-09 : prise de l'entrée ; à gauche la salle d'eau par sa porte, au fond la chambre par la sienne, à droite le séjour
    "photo-09": {"objets": "1 lavabo plan vasque blanc sur piètement chromé ; 2 table_basse noire, laquée, ovale ; 3 faux ; 4 porte blanche, moulurée ; "
                           "5 canape gris, tissu, accoudoirs droits, pieds métal ; 6 = 1 ; 7 rideaux blancs ; 8 radiateur sèche-serviettes, chromé ; 9 autre échelle décorative en bois ; "
                           "10 faux ; 11 tableau ; 12 faux ; 13 faux",
                 "sol": "lames", "sol_couleur": [190, 168, 140], "corniche": "simple"},
}
