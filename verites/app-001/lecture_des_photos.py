r"""APP-001 : LES PHOTOS LUES PAR CLAUDE, à la place du service payant (essai du 16/11/2026, accord de NT).

Lues dans la conversation, une par une, sur les photos numérotées de ..\atelya\lectures-photos\app-001\envoi
(outils/lecture_photos/preparer_photos.py). RÉSERVE : avant cette lecture, la liste des SORTES du relevé à la main
(verites/app-001/meubles.json : « 4 tabourets hauts, 2 îlots, 1 étagère à cases, 1 horloge, 1 lit superposé… ») était passée
à l'écran ; les places, elles, n'ont pas été regardées. La lecture d'app-001 est donc un peu flattée ; celle d'app-002 ne l'est pas.
LES BOUTS DES GRANDS MEUBLES (17/11/2026, « vas-y » de NT ; lecture-photos/0.3) : les repères entre accolades ({g=… d=… pied}) disent
où un meuble adossé finit vraiment de chaque côté de l'image (coin du mur, bord d'un autre rectangle, abscisse, cadre de la photo)
et si son pied est caché. Relus sur les mêmes photos numérotées, SANS regarder le relevé des meubles ni le plan.
LES RANGÉES DE CUISINE (17/11/2026, « travaille tous ces points-là » de NT) : la clé "rangees" dit la suite des éléments le long de
chaque mur garni, de la gauche vers la droite de l'image (moteur/rangees.py). Écrites d'après les seules photos.
LA BAIE DERRIÈRE UN VOILAGE (20/11/2026, étape F1 : la largeur des fenêtres d'après les photos) : « baie sur toute la largeur » est
ajouté à un voilage quand on VOIT, à travers le tissu, les menuiseries de la fenêtre d'un bord à l'autre du voilage (vérifié sur des
agrandissements contrastés : photos 01, 03, 04 ; rien sur la photo 02, où le voilage est blanc de lumière) ; la fenêtre du coin repas,
sur allège derrière son voilage (photo 04 : l'appui et le muret se voient sous les vitres), est ajoutée aux manquants. RÉSERVE : relu en
sachant que le plan dessine cette fenêtre trop étroite (1,21 m).
LA COULEUR DU PARQUET, REMESURÉE (8/12/2026) : dite [160, 104, 52] le 7/12, à l'œil. Mesurée le 8/12 dans onze rectangles de
parquet nu, sans reflet ni tapis (photos 01, 02, 03, 04, 07, 08, 10, 11 ; de [137, 91, 49] dans l'ombre à [180, 122, 71] en pleine
lumière) : médiane [159, 112, 65]. La couleur dite était donc un peu trop rouge (vert 104 pour 112, bleu 52 pour 65) : [160, 112, 64].
Format des notes : moteur/lecture_photos.fiche_depuis_notes. Fiche écrite par : outils/lecture_photos/ecrire_lecture.py app-001
"""
NOTES = {
    "photo-01": {"objets": "1 rideaux voilages blancs, baie sur toute la largeur ; 2 canape gris clair ; 3 table_basse ovale, bois ; 4 suspension grande, noire, filaire ; "
                           "5 porte blanche ; 6 fauteuil jaune ; 7 television ; 8 meuble_tv blanc ; 9 bibliotheque bois, haute ; "
                           "10 miroir verrière, cadre noir ; 11 rangement buffet bois et blanc, dans la salle à manger ; "
                           "12 table blanche, dans la salle à manger ; 13 etagere_cubes blanc ; 14 rideaux voilages blancs, ceux de la salle à manger ;"
                           "15 chaise grise, tissu, coque, scandinave, pieds bois clair ; 16 chaise grise, tissu, coque, scandinave, pieds bois clair ; 17 suspension petite, noire ; 18 rangement petit meuble, bois",
                 "sol": "point_de_hongrie", "sol_couleur": [160, 112, 64], "manquants": "fauteuil 0,520,350,804 jaune ; caisson 228,10,605,575 volume bleu", "corniche": "simple"},
    "photo-02": {"objets": "1 rideaux voilages blancs ; 2 tapis rond, crème ; 3 canape gris clair ; 4 fauteuil jaune ; 5 ilot bar blanc ; "
                           "6 suspension grande, noire, filaire ; 7 tabouret_haut jaune ; 8 suspension cage noire ; 9 fauteuil jaune ; "
                           "10 porte blanche ; 11 etagere_cubes blanc ; 12 table_basse ovale, bois ; 13 lampadaire trépied doré ; "
                           "14 bibliotheque bois, haute ; 15 fauteuil jaune ; 16 television ; 17 rangement buffet bois et blanc ; "
                           "18 miroir verrière, cadre noir ; 19 chaise grise, tissu, coque, scandinave, pieds bois clair ; 20 chaise grise, tissu, coque, scandinave, pieds bois clair ; 21 suspension petite, noire ; "
                           "22 rangement buffet de l'entrée, bois",
                 "sol": "point_de_hongrie + lames", "sol_couleur": [160, 112, 64], "sol_couleur_autre": [160, 112, 64],
                 "manquants": "horloge 435,312,475,378 ; fenetre 250,215,310,390 ; caisson 495,193,725,500 volume bleu ; "
                              "table 728,405,800,470 blanche", "corniche": "simple"},
    "photo-03": {"objets": "1 canape gris clair ; 2 suspension grande, noire, filaire ; 3 table_basse ovale, bois ; 4 rideaux voilages blancs, baie sur toute la largeur ; "
                           "5 tableau grand, bleu ; 6 rideaux voilages blancs, baie sur toute la largeur ; 7 meuble_tv blanc ; 8 television ; "
                           "9 table_d_appoint ronde, blanche ; 10 bibliotheque bois, haute ; 11 fauteuil jaune ; "
                           "12 lampadaire trépied doré ; 13 chaise grise, tissu, coque, scandinave, pieds bois clair, dans la salle à manger ; 14 rangement petit meuble, bois",
                 "sol": "point_de_hongrie", "sol_couleur": [160, 112, 64], "manquants": "fauteuil 705,570,1206,804 jaune ; caisson 0,0,190,570 volume bleu", "corniche": "simple",
                 "sol_sens": "fond"},  # LU LE 10/12/2026 : les rangs de chevrons partent vers les fenêtres du fond
    "photo-04": {"objets": "1 rideaux voilages blancs, baie sur toute la largeur ; 2 bibliotheque grand meuble mural à cases, bois et blanc ; 3 table blanche, pied central ; "
                           "4 chaise grise, tissu, coque, scandinave, pieds bois clair ; 5 rangement buffet blanc et bois ; 6 chaise grise, tissu, coque, scandinave, pieds bois clair ; 7 chaise grise, tissu, coque, scandinave, pieds bois clair ; "
                           "8 rangement buffet bois et blanc ; 9 chaise grise, tissu, coque, scandinave, pieds bois clair ; 10 suspension noire, filaire ; 11 = 3",
                 "sol": "point_de_hongrie", "sol_couleur": [160, 112, 64], "manquants": "fenetre 755,45,1206,432 sur allège, derrière le voilage", "corniche": "simple",
                 "sol_sens": "fond"},  # LU LE 10/12/2026 : les rangs de chevrons partent vers le meuble du fond, le long des fenêtres
    "photo-05": {"cuisine": "lisse profil plan=blanc", "objets": "1 ilot bar gris, plan blanc ; 2 tabouret_haut jaune ; 3 colonne_cuisine grise ; 4 colonne_cuisine grise ; "
                           "5 tabouret_haut jaune ; 6 tabouret_haut jaune ; 7 tabouret_haut jaune ; 8 = 3 ; 9 etagere_cubes blanc ; 10 = 1 ; "
                           "11 = 3 ; 12 meuble_cuisine_haut gris ; 13 fenetre ; 14 = 12 ; 15 electromenager four encastré ; "
                           "16 suspension cage noire ; 17 suspension cage noire ; 18 suspension cage noire ; 19 = 12 ; 20 = 12 ; 21 = 12 ; "
                           "22 = 12 ; 23 electromenager plaque de cuisson ; 24 meuble_cuisine_bas gris, linéaire du fond {g=d4 d=coin pied}",
                 "sol": "lames + carreaux", "sol_couleur": [160, 112, 64], "manquants": "fenetre 735,95,860,345",
                 # mur du fond : une colonne dans le coin de gauche, puis le meuble bas jusqu'au mur de la fenêtre (on voit le plan de
                 # travail le toucher) ; mur de gauche : deux colonnes visibles (dont celle du four), le reste sort de la photo
                 "rangees": "vers12 : coin colonne(4) bas*(24) coin ; gauche12 : cadre colonne(3) colonne angle", "corniche": "simple",
                 # LU LE 1/12/2026 (semaine en autonomie : les carrelages à motif) : la crédence du mur du fond, en cubes
                 "murs": [{"point": [420, 320], "de": [330, 320], "a": [700, 320], "sorte": "faience",
                           "couleur": "cubes blancs, gris et ocre", "etendue": "credence"}],
                 "blanc": [722, 245]},
    "photo-06": {"cuisine": "lisse profil plan=blanc", "objets": "1 colonne_cuisine grise ; 2 ilot bar gris, plan blanc ; 3 tabouret_haut jaune ; 4 tabouret_haut jaune ; 5 = 1 ; "
                           "6 etagere_cubes blanc ; 7 tabouret_haut jaune ; 8 meuble_cuisine_bas gris {d=coin} ; 9 meuble_cuisine_haut gris ; 10 = 9 ; "
                           "11 = 9 ; 12 = 8 ; 13 = 2 ; 14 = 9 ; 15 = 9 ; 16 suspension cage noire ; 17 suspension cage noire ; 18 = 9 ; "
                           "19 fenetre ; 20 = 19 ; 21 = 9 ; 22 = 8 ; 23 = 9 ; 24 autre petit électroménager posé ; 25 = 9 ; 26 = 2 ; "
                           "27 electromenager plaque de cuisson",
                 "sol": "carreaux + lames", "sol_couleur_autre": [160, 112, 64], "manquants": "fenetre 640,150,790,360 ; tabouret_haut 850,400,940,600 jaune",
                 "rangees": "vers9 : cadre colonne(1) bas*(8) coin", "corniche": "simple",
                 # LU LE 1/12/2026 (les carrelages à motif) : la crédence, en cubes, du cadre jusqu'au coin de la fenêtre
                 "murs": [{"point": [300, 330], "de": [215, 330], "a": [590, 330], "sorte": "faience",
                           "couleur": "cubes blancs, gris et ocre", "etendue": "credence"}],
                 "blanc": [625, 280]},
    # (RELU LE 12/12/2026) la porte blanche 2 est sur le petit mur de façade entre les deux fenêtres : elle ne peut mener à
    # aucune pièce, c'est une PORTE DE PLACARD (le plan ne la dessine pas)
    "photo-07": {"objets": "1 etagere_cubes blanc ; 2 porte blanche, porte de placard ; 3 rangement buffet bois et blanc ; 4 banc noir, à chaussures ; "
                           "5 colonne_cuisine grise, vue par l'ouverture ; 6 fenetre ; 7 fenetre",
                 "sol": "lames", "sol_couleur": [160, 112, 64],
                 "manquants": "horloge 838,110,1075,308 grande, noire et dorée ; applique 588,170,618,210 ; applique 765,238,783,262",
                 # LU LE 30/11/2026 (semaine en autonomie, point 2 : les murs)
                 "murs": [{"point": [1000, 420], "sorte": "peinture", "couleur": "gris clair", "corniche": "simple"},
                          {"point": [790, 400], "sorte": "peinture", "couleur": "gris clair"}],
                 "blanc": [60, 300]},
    "photo-08": {"objets": "1 lit double, beige ; 2 rideaux beige, avec voilages ; 3 placard dressing toute hauteur, taupe, portes lisses sans poignée {g=bord d=cadre} ; 4 table_de_chevet noire ; "
                           "5 rideaux beige, avec voilages ; 6 = 3 ; 7 lampadaire ; 8 fauteuil noir ; 9 radiateur",
                 # RELU LE 13/12/2026 (agrandi) : la niche blanche prise dans le dressing (elle n'a pas sa couleur : nommée pour
                 # que la couleur de la façade se mesure à côté d'elle, moteur/couleur_des_placards.py)
                 "sol": "lames", "sol_couleur": [160, 112, 64],
                 "manquants": "applique 243,312,300,395 ; applique 490,338,530,385 ; autre 990,28,1102,380 niche blanche du dressing",
                 "corniche": "simple"},
    "photo-10": {"objets": "1 chaise_de_bureau blanche ; 2 tapis gris, étoiles ; 3 bureau bois clair ; 4 rideaux mauve, avec voilages ; "
                           "5 chaise_de_bureau blanche ; 6 = 11 ; 7 rideaux mauve, avec voilages ; 8 commode colonne à tiroirs, blanche ; "
                           "9 etagere_cubes blanc, bacs en tissu ; 10 bureau bois ; 11 placard armoire blanche à deux portes ; "
                           "12 autre panneau de liège ; 13 suspension boule en papier ; 14 radiateur ; 15 autre tablette sur pied ; "
                           "16 lampe fine, blanche",
                 "sol": "lames", "sol_couleur": [160, 112, 64], "manquants": "bibliotheque 0,385,30,680 blanche ; placard 1015,0,1206,470 armoire bois", "corniche": "simple"},
    "photo-11": {"objets": "1 tapis gris, étoiles ; 2 placard armoire bois, portes miroir ; 3 = 2 ; 4 = 2 ; 5 chaise_de_bureau blanche ; 6 = 2 ; "
                           "7 faux reflet ; 8 suspension boule en papier ; 9 chaise_de_bureau blanche ; 10 bureau bois ; 11 = 12 ; "
                           "12 porte blanche ; 13 faux reflet ; 14 faux reflet ; 15 tableau ; 16 autre boîte posée sur l'armoire ; 17 tableau ; "
                           "18 tableau ; 19 faux reflet ; 20 = 10 ; 21 faux reflet ; 22 faux reflet ; 23 autre livres ; 24 autre livres ; "
                           "25 autre coussin",
                 "sol": "lames", "sol_couleur": [160, 112, 64], "manquants": "lit_superpose 730,300,1206,640 bois", "corniche": "simple"},
    "photo-12": {"objets": "1 rangement meuble vasque blanc, à tiroirs ; 2 baignoire pare-baignoire vitré ; 3 miroir forme galet, cadre blanc ; "
                           "4 autre pommeau de douche sur la baignoire ; 5 faux filigrane ; 6 miroir ; 7 autre niche murale ; "
                           "8 faux filigrane ; 9 lavabo ; 10 lavabo ; 11 faux reflet",
                 "sol": "carreaux", "sol_couleur": [158, 148, 137], "manquants": "suspension 808,55,848,125 ampoule nue ; fenetre 0,0,150,300",
                 # RELU LE 7/12/2026 (agrandi) : petits carreaux CARRÉS d'environ 12 cm, crème pour la plupart, gris-beige pour un sur cinq
                 "sol_carreaux": "carres 12 nuances",
                 # LU LE 30/11/2026 (point 2 : les murs)
                 "murs": [{"point": [1050, 300], "sorte": "peinture", "couleur": "rouge brique", "corniche": "aucune"},
                          # RELU LE 12/12/2026 (NT : « les carrés sont trop gros ») : petits carreaux d'environ 10 cm (la niche
                          # aux flacons, 30 cm, en compte trois), unis et à motif mêlés ; le mur de la fenêtre, à gauche, est
                          # carrelé aussi, en carreaux unis d'environ 12 cm, beiges et gris clair
                          {"point": [640, 300], "sorte": "faience", "couleur": "beige",
                           "carreaux": {"largeur_m": 0.10, "hauteur_m": 0.10, "nuances": True}},
                          {"point": [60, 440], "sorte": "faience", "couleur": "beige et gris clair",
                           "carreaux": {"largeur_m": 0.12, "hauteur_m": 0.12, "nuances": True}}],
                 "blanc": [900, 640]},
    # LU LE 9/12/2026 (soir) : la photo 09, jamais placée par Atelya seul, rangée par NT à l'écran dans la salle d'eau. RÉSERVE :
    # c'est un MONTAGE de deux photos côte à côte (à gauche la douche, à droite le meuble vasque) ; un seul appareil ne peut
    # pas voir les deux à la fois : la moitié droite seule est cohérente avec la place réglée par NT. Pas de sol dit : on ne
    # voit que le fond de la douche (petits chevrons blancs), pas le sol de la pièce.
    "photo-09": {"objets": "1 douche à l'italienne, paroi vitrée ; 2 rangement meuble vasque bleu marine, à tiroirs ; 3 = 1 ; "
                           "4 miroir forme galet, cadre blanc ; 5 autre niches murales ; 6 lavabo vasque à poser, blanche ; "
                           "7 autre banquette maçonnée dans la douche ; 8 faux reflet ; 9 autre boîte blanche",
                 "murs": [{"point": [150, 420], "sorte": "faience", "couleur": "gris anthracite, motif de triangles"},
                          {"point": [1100, 250], "sorte": "peinture", "couleur": "gris béton"}],
                 "blanc": [660, 515]},
}
