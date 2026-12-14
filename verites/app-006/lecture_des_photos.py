r"""APP-006 (maison de NT, logement de travail de la semaine en autonomie ; le REZ-DE-CHAUSSÉE seul) : LES PHOTOS LUES PAR CLAUDE, à
la place du service payant.

Lues le 1/12/2026 au soir dans la conversation, une par une, sur les photos numérotées de ..\atelya\lectures-photos\app-006\envoi
(préparées par la chaîne elle-même : étape « lectures », outils/lecture_photos/lectures_a_faire.py). Aucun relevé à la main
n'existe pour ce logement. Format des notes : moteur/lecture_photos.fiche_depuis_notes.
Fiche écrite par : outils/lecture_photos/ecrire_lecture.py app-006

Le niveau : une salle à manger blanche ouverte sur la terrasse par de grandes portes-fenêtres à deux battants (rideaux beiges),
grande table de bois foncé et chaises médaillon rouges à assise rayée, suspension chromée à pampilles de verre, bibliothèque
blanche murale et vaisselier sculpté au fond ; le SÉJOUR est SURÉLEVÉ d'une marche et s'ouvre sur la salle à manger par une
large baie sans porte (murs tendus de papier peint rose saumon, mobilier ancien : fauteuil doré, commode, bureau) ; une cheminée
électrique à vitre noire POSÉE sur un cube en miroir devant la porte du placard (RELUE LE 11/12/2026 : c'est un appareil mobile,
branché sur une prise, pas une cheminée bâtie : « autre », et non plus « cheminee » ; elle bouche une porte, rien ne peut la bâtir là) ; cuisine blanche en L avec retour en péninsule, sol de
tomettes, crédence de petits carreaux blancs, table de verre et chaises filaires blanches à coussins bleus.
À NOTER, que le format ne sait pas dire : la MARCHE entre la salle à manger et le séjour (le plan ne la dessine pas), le muret
de la péninsule de la cuisine.
"""
NOTES = {
    # photo-01 : prise dans la salle à manger, vers le séjour surélevé (au fond, par la large baie) ; la terrasse à droite
    "photo-01": {"objets": "1 table bois foncé, rectangulaire ; 2 suspension chromée, pampilles de verre ; 3 chaise rouge, médaillon, assise rayée ; "
                           "4 chaise rouge, médaillon, assise rayée ; 5 chaise rouge, médaillon, assise rayée ; 6 chaise rouge, médaillon, assise rayée ; "
                           "7 chaise rouge, médaillon, assise rayée ; 8 radiateur fonte, blanc ; 9 tableau ; 10 chaise rouge, médaillon, assise rayée ; "
                           "11 rideaux beiges ; 12 tableau ; 13 faux ; 14 fauteuil doré, médaillon, assise rouge ; 15 commode bois foncé ; 16 faux ; "
                           "17 table_basse dorée, plateau de verre ; 18 autre cheminée électrique posée sur un cube miroir, vitre noire (mobile) ; 19 tableau ; 20 tableau ; 21 faux ; "
                           "22 chaise rouge, médaillon, assise rayée ; 23 tableau ; 24 tableau",
                 "sol": "lames", "sol_couleur": [180, 145, 120], "sol_lames": "6 marquees",  # LU LE 10/12/2026 : lames étroites et courtes, du clair au brun
                 # LU LE 12/12/2026 (NT : « le sens du parquet n'est pas bon ») : le bord d'une lame, suivi sur la photo agrandie ;
                 # les lames filent le long de la façade aux portes-fenêtres, dans la salle à manger comme dans le séjour
                 "sol_trait": [[550, 700], [633, 747]],
                 "manquants": "porte_fenetre 870,150,1206,560",
                 "murs": [{"point": [300, 300], "sorte": "papier_peint", "couleur": "rose"}],
                 "blanc": [90, 330]},
    # photo-02 : prise dans la salle à manger, au pied de la marche du séjour ; à droite le placard (porte blanche), la cheminée
    # électrique sur son socle en miroir, puis une porte-fenêtre ouverte sur la terrasse
    "photo-02": {"objets": "1 porte_fenetre ; 2 commode bois foncé ; 3 autre cheminée électrique posée sur un cube miroir, vitre noire (mobile) ; 4 = 3 ; 5 table_basse dorée, plateau de verre ; "
                           "6 faux ; 7 fauteuil doré, médaillon, assise rouge ; 8 rideaux blancs, voilage fleuri ; 9 chaise bois clair ; 10 tableau ; "
                           "11 tableau ; 12 bureau bois clair, pieds fins ; 13 tableau ; 14 lampe ; 15 applique dorée ; 16 faux",
                 "sol": "lames", "sol_couleur": [180, 145, 120], "sol_lames": "6 marquees",  # LU LE 10/12/2026 : lames étroites et courtes, du clair au brun
                 # LU LE 12/12/2026 (NT : « le sens du parquet n'est pas bon ») : le bord d'une lame, suivi sur la photo agrandie ;
                 # les lames filent le long de la façade aux portes-fenêtres, dans la salle à manger comme dans le séjour
                 "sol_trait": [[252, 602], [346, 628]],
                 # (12/12/2026, NT : « il y a un petit escalier ») le séjour est plus haut que la salle à manger d'où la
                 # photo est prise : deux contremarches au premier plan (une blanche, une en bois), une marche entre elles
                 "sol_marches": 2,
                 "manquants": "fauteuil 0,460,115,740 blanc ; applique 75,250,105,280 dorée ; applique 560,195,590,235 chromée ; "
                              "lampadaire 795,285,825,420 chromé",
                 # RELU LE 11/12/2026 : le point montré (300, 170) tombait sur le PLAFOND (mesuré blanc, rien n'était posé) ;
                 # (120, 200) est sur le papier peint ; les deux murs du séjour que l'on voit en sont tendus : « partout »
                 "murs": [{"point": [120, 200], "sorte": "papier_peint", "couleur": "rose", "partout": True}],
                 "blanc": [680, 170]},
    # photo-03 : prise depuis le haut de la salle à manger (près du placard), vers le sud : la terrasse à gauche, la bibliothèque
    # blanche et le vaisselier au fond
    "photo-03": {"objets": "1 bibliotheque blanche, étagères ouvertes, murale ; 2 table bois foncé, rectangulaire ; 3 suspension chromée, pampilles de verre ; "
                           "4 commode rouge, laquée ; 5 bibliotheque bois foncé, vaisselier sculpté, vitré, haut ; 6 lampe orange, globe ; "
                           "7 fauteuil marron, cuir, club ; 8 porte_fenetre ; 9 chaise rouge, médaillon, assise rayée ; 10 chaise rouge, médaillon, assise rayée ; "
                           "11 bibliotheque blanche, étagères ouvertes, murale ; 12 autre cheminée électrique posée sur un cube miroir, vitre noire (mobile) ; 13 lampadaire chromé ; "
                           "14 chaise rouge, médaillon, assise rayée ; 15 chaise rouge, médaillon, assise rayée ; 16 chaise rouge, médaillon, assise rayée ; "
                           "17 chaise rouge, médaillon, assise rayée ; 18 table_d_appoint noire, métal ; 19 tableau ; 20 faux ; "
                           "21 chaise rouge, médaillon, assise rayée",
                 "sol": "lames", "sol_couleur": [180, 145, 120], "sol_lames": "6 marquees",  # LU LE 10/12/2026 : lames étroites et courtes, du clair au brun
                 # LU LE 12/12/2026 (NT : « le sens du parquet n'est pas bon ») : le bord d'une lame, suivi sur la photo agrandie ;
                 # les lames filent le long de la façade aux portes-fenêtres, dans la salle à manger comme dans le séjour
                 "sol_trait": [[50, 690], [247, 627]],
                 "manquants": "porte_fenetre 585,235,690,395 ; rideaux 490,210,525,480 beiges",
                 "blanc": [160, 300]},
    # photo-04 : prise dans la cuisine, vers la fenêtre du fond ; la péninsule (muret blanc, plan de travail bois) au milieu
    "photo-04": {"cuisine": "lisse boutons plan=bois clair", "objets": "1 table plateau de verre, rectangulaire ; 2 chaise blanche, filaire, coussin bleu ; 3 chaise blanche, filaire, coussin bleu ; "
                           "4 colonne_cuisine blanche ; 5 chaise blanche, filaire, coussin bleu ; 6 meuble_cuisine_bas blanc ; "
                           "7 chaise blanche, filaire, coussin bleu ; 8 plafonnier spots sur rail, blancs ; 9 rideaux beiges ; 10 rideaux beiges ; "
                           "11 fenetre ; 12 fenetre ; 13 meuble_cuisine_haut blanc ; 14 meuble_cuisine_haut blanc, vitré ; 15 = 14 ; 16 = 4 ; "
                           "17 lave_vaisselle inox ; 18 micro_ondes",
                 # couleur des tomettes HORS REFLETS (7/12/2026 : [196, 170, 158] était prise dans le reflet du premier plan,
                 # le sol sortait rose pâle) : médiane de trois sondes sans reflet (fond de la cuisine [138, 92, 65], sous la
                 # chaise [152, 116, 100], à droite du muret [188, 156, 140])
                 # RELU LE 12/12/2026 (NT : « pas ressemblant à celui de la photo ») : tomettes carrées d'environ 20 cm (deux
                 # fois la hauteur de la plinthe), MATES, de tons très mêlés (de l'orangé au brun rosé), joints de ciment
                 # larges et clairs
                 # RELU LE 14/12/2026, la photo à côté de la maquette agrandie : les tons étaient trop tranchés (un damier) et
                 # la photo montre le reflet de la fenêtre sur les carreaux : tomettes CIRÉES (fini d'office, satiné), tons
                 # voisins ; leur matière est dite (terre cuite : le grain vient de la base de matières)
                 "sol": "carreaux", "sol_couleur": [152, 116, 100], "sol_carreaux": "carres 20 nuances terre_cuite joint:8 joint:clair",
                 "manquants": "evier 430,362,490,402 ; muret 300,405,620,720 blanc, tablette bois ; fenetre 660,155,745,430",
                 "murs": [{"point": [470, 355], "sorte": "faience", "couleur": "blanche", "etendue": "credence",
                           "carreaux": {"largeur_m": 0.10, "hauteur_m": 0.10}}],  # RELU LE 12/12/2026 : petits carreaux de 10 cm
                 "blanc": [900, 250]},
}
