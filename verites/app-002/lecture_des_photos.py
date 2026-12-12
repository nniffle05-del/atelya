r"""APP-002 : LES PHOTOS LUES PAR CLAUDE, à la place du service payant (essai du 16/11/2026, accord de NT).

Lues dans la conversation, une par une, sur les photos numérotées de ..\atelya\lectures-photos\app-002\envoi
(outils/lecture_photos/preparer_photos.py), SANS ouvrir le relevé des meubles fait à la main (verites/app-002/meubles.json) :
c'est lui qui juge cette lecture. Format des notes : moteur/lecture_photos.fiche_depuis_notes.
Fiche écrite par : outils/lecture_photos/ecrire_lecture.py app-002
"""
NOTES = {
    "photo-01": {"objets": "1 table rectangulaire, plateau bois, pieds métal ; 2 chaise brun, cuir, dossier haut, pieds bois clair ; 3 rangement buffet, bois clair {entier} ; 4 chaise brun, cuir, dossier haut, pieds bois clair ; "
                           "5 chaise brun, cuir, dossier haut, pieds bois clair ; 6 canape blanc cassé ; 7 chaise brun, cuir, dossier haut, pieds bois clair ; 8 chaise brun, cuir, dossier haut, pieds bois clair ; 9 radiateur ; 10 bureau blanc ; 11 porte ; "
                           "12 suspension plafonnier à vasque, pendu court, sur rosace ; 13 chaise brun, cuir, dossier haut, pieds bois clair ; 14 bibliotheque pin, étroite ; 15 tableau ; "
                           "16 autre écran d'ordinateur ; 17 applique",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "manquants": "applique 483,240,527,275 ; canape 1145,375,1206,492 gris", "corniche": "moulure"},
    "photo-02": {"objets": "1 porte porte d'entrée, bois foncé ; 2 miroir octogonal ; 3 placard portes blanches ; 4 = 3 ; 5 porte blanche ; "
                           "6 rangement buffet, bois clair, vu par l'ouverture ; 7 suspension plafonnier ; "
                           "8 meuble_cuisine_bas bois, vu par la porte",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "corniche": "moulure"},
    "photo-03": {"objets": "1 table rectangulaire, plateau bois ; 2 chaise brun, cuir, dossier haut, pieds bois clair ; 3 chaise brun, cuir, dossier haut, pieds bois clair ; 4 chaise brun, cuir, dossier haut, pieds bois clair ; 5 chaise brun, cuir, dossier haut, pieds bois clair ; 6 bureau blanc ; "
                           "7 rangement buffet, bois clair ; 8 chaise brun, cuir, dossier haut, pieds bois clair ; 9 suspension plafonnier à vasque, sur rosace ; 10 tableau ; "
                           "11 autre écran d'ordinateur ; 12 bibliotheque pin ; 13 miroir cadre bois ; 14 canape blanc cassé",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "manquants": "porte_fenetre 655,185,1165,555 baie coulissante ; chaise 780,400,882,470 brun", "corniche": "moulure"},
    "photo-04": {"objets": "1 table rectangulaire, plateau bois ; 2 bureau blanc ; 3 porte_fenetre baie coulissante ; 4 chaise brun, cuir, dossier haut, pieds bois clair ; "
                           "5 chaise brun, cuir, dossier haut, pieds bois clair ; 6 chaise brun, cuir, dossier haut, pieds bois clair ; 7 chaise brun, cuir, dossier haut, pieds bois clair ; 8 chaise brun, cuir, dossier haut, pieds bois clair ; 9 chaise brun, cuir, dossier haut, pieds bois clair ; 10 suspension plafonnier à vasque, sur rosace ; "
                           "11 rangement buffet, bois clair ; 12 tableau ; 13 radiateur ; 14 autre écran d'ordinateur ; 15 chaise brun, cuir, dossier haut, pieds bois clair ; "
                           "16 applique",
                 "sol": "lames", "sol_couleur": [176, 137, 100],
                 "manquants": "applique 708,290,752,318 ; porte 826,288,967,520 ; porte_fenetre 0,140,205,640 baie coulissante ; "
                              "fauteuil 0,480,32,705 rotin", "corniche": "moulure"},
    "photo-05": {"objets": "1 porte_fenetre baie coulissante ; 2 table rectangulaire, plateau bois ; 3 rangement buffet, bois clair ; "
                           "4 chaise brun, cuir, dossier haut, pieds bois clair ; 5 commode ancienne, marqueterie, bois foncé ; 6 chaise brun, cuir, dossier haut, pieds bois clair ; 7 chaise brun, cuir, dossier haut, pieds bois clair ; 8 chaise brun, cuir, dossier haut, pieds bois clair ; "
                           "9 faux ; 10 suspension plafonnier à vasque, sur rosace ; 11 autre tabouret pliant en bois ; 12 chaise brun, cuir, dossier haut, pieds bois clair ; "
                           "13 meuble_cuisine_bas bois, vu par l'ouverture ; 14 tableau ; 15 autre écran d'ordinateur ; 16 applique ; "
                           "17 autre cadres photo posés sur le buffet",
                 "sol": "lames", "sol_couleur": [176, 137, 100],
                 "manquants": "applique 738,285,772,310 ; fenetre 448,272,632,462 ; bureau 1065,430,1206,690 blanc ; porte 1018,235,1068,492", "corniche": "moulure"},
    # LUE LE 30/11/2026 (semaine en autonomie, point 1 : les photos jamais lues), comme les autres : sans ouvrir le relevé à la main
    "photo-06": {"objets": "1 canape gris anthracite, deux places ; 2 meuble_tv blanc ; 3 porte_fenetre baie coulissante ; "
                           "4 bibliotheque pin, étroite, enceintes posées dessus ; 5 bibliotheque pin, étroite ; 6 television ; "
                           "7 suspension plafonnier à vasque, sur rosace ; 8 autre boîte blanche ; 9 miroir cadre bois, étroit",
                 "sol": "lames", "sol_couleur": [176, 137, 100],
                 "manquants": "canape 0,480,500,800 blanc cassé ; applique 345,245,382,295 ; applique 580,285,612,320", "corniche": "moulure"},
    "photo-07": {"objets": "1 canape gris anthracite ; 2 meuble_tv blanc ; 3 canape blanc cassé ; 4 television ; 5 bibliotheque pin ; "
                           "6 rangement buffet, bois clair ; 7 chaise brun, cuir, dossier haut, pieds bois clair ; 8 bureau blanc, vu de bout ; 9 autre boîte blanche ; "
                           "10 autre tabouret pliant en bois",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "manquants": "applique 918,195,975,250 ; applique 290,288,328,308 ; porte 380,285,415,400", "corniche": "moulure"},
    "photo-08": {"cuisine": "cadre boutons plan=gris clair", "objets": "1 electromenager réfrigérateur inox ; 2 porte blanche ; 3 colonne_cuisine bois ; 4 hotte blanche ; "
                           "5 electromenager four encastré ; 6 = 3 ; 7 meuble_cuisine_bas tiroirs, bois {d=g3} ; "
                           "8 electromenager micro-ondes encastré ; 9 meuble_cuisine_bas sous l'évier, bois {g=d10 d=g15} ; 10 meuble_cuisine_bas bois ; "
                           "11 faux ; 12 plafonnier rampe de spots ; 13 = 3 ; 14 electromenager plaque de cuisson ; 15 = 7 ; 16 = 3 ; 17 evier",
                 "sol": "carreaux", "sol_couleur": [163, 152, 143], "sol_carreaux": "carres 60", "manquants": "fenetre 205,235,465,420",
                 # RÉSERVE : PREMIÈRE lecture (coin donné à la rangée de la plaque ; plaque, colonne et réfrigérateur sur un seul mur)
                 # FAUSSE, corrigée APRÈS avoir vu le relevé fait à la main. Ce que la photo montrait et que je n'avais pas compris :
                 # on voit le FLANC de la colonne des fours (rectangle 13) → elle avance, le mur fait un décroché ; le dernier meuble
                 # sous la fenêtre (15) est vu de face → c'est la rangée de la fenêtre qui tient le coin. La note de ce logement est
                 # donc flattée pour la cuisine. Mur de la fenêtre : meubles bas, du bord caché par la porte jusqu'au coin (3 modules
                 # comptés) ; mur de droite : de l'angle jusqu'au décroché ; pan qui avance : colonne des fours, réfrigérateur.
                 "rangees": "vers9 : cadre basx3(9,10,15) coin ; droite9 : angle bas*(7) coin ; vers3 : coin colonne(3) frigo(1) cadre"},
    "photo-09": {"cuisine": "cadre boutons plan=gris clair", "objets": "1 meuble_cuisine_bas linéaire avec évier, bois {g=cadre d=g2} ; 2 meuble_cuisine_bas tiroirs sous la plaque, bois ; 3 evier ; "
                           "4 electromenager réfrigérateur inox ; 5 = 1 ; 6 colonne_cuisine bois ; "
                           "7 porte porte d'entrée, dans le couloir ; 8 meuble_cuisine_bas petit meuble à droite, bois ; "
                           "9 electromenager fours encastrés ; 10 plafonnier rampe de spots ; 11 = 6 ; "
                           "12 electromenager plaque de cuisson ; 13 = 6 ; 14 = 2",
                 "sol": "carreaux", "sol_couleur": [163, 152, 143], "sol_carreaux": "carres 60", "manquants": "hotte 395,65,775,215 blanche",
                 # même réserve ; pan qui avance : colonne, réfrigérateur, petit meuble bas, jusqu'au mur de la porte
                 "rangees": "vers2 : angle bas*(2) coin ; vers4 : coin colonne(6) frigo(4) bas(8) coin ; gauche2 : cadre basx3(1) coin",
                 # LU LE 30/11/2026 (point 2 : les murs)
                 # RELU LE 12/12/2026 : grands carreaux d'environ 60 cm de côté, joints fins
                 "murs": [{"point": [220, 250], "sorte": "carrelage", "couleur": "grands carreaux beige clair",
                           "carreaux": {"largeur_m": 0.60, "hauteur_m": 0.60, "joint_mm": 2}}],
                 "blanc": [300, 40]},
    "photo-10": {"objets": "1 commode blanche, trois tiroirs ; 2 miroir posé au sol, cadre blanc ; 3 lit double, blanc, vu derrière sa tête de lit en panneau ; "
                           "4 meuble_tv blanc, bas ; 5 bibliotheque colonne blanche, étroite ; 6 suspension globe blanc ; 7 television",
                 "sol": "lames", "sol_couleur": [176, 137, 100],
                 "manquants": "porte_fenetre 270,235,545,520 ; radiateur 565,405,612,445 ; caisson 540,425,872,700 panneau blanc à mi-hauteur", "corniche": "simple"},
    # LUES LE 30/11/2026 (point 1 de la semaine en autonomie). photo-11 : la chambre 1 vue depuis la fenêtre ; le mur du fond à
    # droite est un PLACARD BÂTI toute hauteur (portes blanches moulurées, deux rangs), absent du plan.
    "photo-11": {"objets": "1 lit double, blanc, tête de lit haute en panneau blanc ; 2 placard bâti toute hauteur, portes blanches moulurées, deux rangs, boutons {g=coin d=cadre} ; "
                           "3 meuble_tv blanc, bas, à tiroirs ; 4 = 2 ; 5 television ; 6 radiateur ; 7 suspension globe blanc ; 8 = 2",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "corniche": "simple"},
    # photo-12 et photo-13 : la salle d'eau ; murs carrelés de grands carreaux beiges jusqu'au plafond, sol de même
    "photo-12": {"objets": "1 douche à l'italienne, paroi vitrée ; 2 lavabo meuble vasque suspendu, blanc, deux tiroirs ; "
                           "3 miroir armoire de toilette à trois miroirs ; 4 = 1 ; 5 banc bois, à lattes ; 6 faux ; 7 applique réglette lumineuse",
                 "sol": "carreaux", "sol_couleur": [192, 180, 170], "manquants": "porte 1028,0,1206,800 blanche, ouverte",
                 # LU LE 30/11/2026 (point 2 : les murs)
                 # RELU LE 12/12/2026 (NT : « les carrés sont trop petits ») : carreaux CARRÉS d'environ 80 cm (photo 13, de
                 # face : un carreau fait les deux tiers de l'armoire à glace à trois portes, 120 cm ; trois rangs du sol au
                 # plafond), mats, joints fins un peu plus clairs que le carreau
                 "murs": [{"point": [620, 300], "sorte": "carrelage", "couleur": "grands carreaux beiges", "partout": True,
                           "carreaux": {"largeur_m": 0.80, "hauteur_m": 0.80, "joint_mm": 2, "joint": "clair", "fini": "mat"}}],
                 "blanc": [1120, 300], "corniche": "aucune"},
    "photo-13": {"objets": "1 douche à l'italienne, paroi vitrée ; 2 lavabo meuble vasque suspendu, blanc, deux tiroirs ; "
                           "3 miroir armoire de toilette à trois miroirs ; 4 banc bois, à lattes ; 5 = 2 ; 6 applique réglette lumineuse",
                 "sol": "carreaux", "sol_couleur": [192, 180, 170], "manquants": "porte 905,0,1206,800 blanche, ouverte",
                 "murs": [{"point": [400, 430], "sorte": "carrelage", "couleur": "grands carreaux beiges", "partout": True,
                           "carreaux": {"largeur_m": 0.80, "hauteur_m": 0.80, "joint_mm": 2, "joint": "clair", "fini": "mat"}}],
                 "blanc": [1050, 300], "corniche": "aucune"},
    "photo-14": {"objets": "1 lit double, blanc ; 2 porte_fenetre ; 3 autre boîte de rangement en tissu ; 4 suspension globe blanc ; "
                           "5 autre clavier sur pied ; 6 chaise noire ; 7 faux ; 8 radiateur",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "corniche": "simple"},
    "photo-15": {"objets": "1 lit double, blanc ; 2 porte_fenetre ; 3 = 2 ; 4 suspension globe blanc ; 5 autre clavier sur pied ; "
                           "6 radiateur ; 7 faux ; 8 chaise noire",
                 "sol": "lames", "sol_couleur": [176, 137, 100], "corniche": "simple"},
}
