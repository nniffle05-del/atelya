r"""APP-001 : LA HAUTEUR DES FENÊTRES LUE PAR CLAUDE, à la place du service payant (23/11/2026).

Lu dans la conversation sur les images agrandies de ..\atelya\lectures-photos\app-001\envoi-vitrages (outils/lecture_photos/
preparer_vitrages.py : la fenêtre, et ses images « -haut » et « -bas » au contraste renforcé). Format : moteur/vitrages.py
0.3. Fiche écrite par : outils/lecture_photos/ecrire_vitrages.py app-001 ; contrôlée par pc/verification/
sonde_hauteur_baies.py app-001 --images (les lignes redessinées sur la photo) et par le relief de chaque photo.

Ce logement n'avait pas de lecture des fenêtres (presque toutes sont derrière un voilage). Ici on ne dit que ce qui sert à
mesurer le BAS et le HAUT (moteur/hauteur_baies.py) :
  - cuisine (O5, O6) : fenêtres CLAIRES, dites en « tour seul » (`cadre`, `sol`, `plafond`, sans `coins` ni `vue`) : leur
    dessin (vantaux, garde-corps) et leur vue restent À LIRE ;
  - coin repas (O11) : derrière le voilage on voit l'appui de la fenêtre (son bas) et ses vitres jusqu'au haut du tissu :
    bas lu, haut « au moins » ;
  - séjour (O10) et chambres (O8, O9) : on voit les vitres jusqu'au haut du tissu, pas le bas : haut « au moins », bas caché.
"""
VITRAGES = {
    "photo-01": [{"baie": "O10", "vue": "voilee", "cadre": [[870, 128], [1190, 28], [1190, 520], [870, 500]],
                  "haut_au_moins": True, "bas_cache": True,
                  "sol": [[950, 523], [1025, 534]], "plafond": [[875, 95], [1100, 15]]},
                 # LU LE 9/12/2026 : avec le plan de NT, le coin repas (O11) tombe dans la photo ; derrière son voilage et une
                 # bibliothèque, rien de plus à mesurer que sur la photo 04
                 {"baie": "O11", "vue": "voilee"}],  # sol (O10) : le bas du voilage
    "photo-04": [{"baie": "O11", "vue": "voilee", "cadre": [[755, 125], [975, -19], [975, 447], [755, 415]], "haut_au_moins": True,
                  "sol": [[790, 512], [1000, 590]], "plafond": [[705, 115], [845, 5]]}],  # sol : là où le voilage touche le sol
    # LU LE 30/11/2026 (semaine en autonomie, point 1 : la chaîne dit elle-même quelles fenêtres attendent leur lecture).
    # photo-02 et photo-03 : le séjour (O10) et le coin repas (O11) derrière leurs voilages ; rien de plus à mesurer que sur
    # les photos 01 et 04 (on ne redit pas leur tour : une seconde mesure moins nette ferait douter de la première).
    "photo-02": [{"baie": "O10", "vue": "voilee"},
                 {"baie": "O11", "vue": "non"},  # vue par la tranche, derrière une bibliothèque
                 # LU LE 1/12/2026 : depuis le calage en deux temps, l'appareil placé fait tomber O6 (cuisine) dans la photo ;
                 # l'image agrandie ne montre que le mur, un boîtier et la suspension : la fenêtre n'y est pas
                 {"baie": "O6", "vue": "non"}],
    "photo-03": [{"baie": "O10", "vue": "voilee"}, {"baie": "O11", "vue": "voilee"}],
    "photo-05": [{"baie": "O5", "cadre": [[731, 160], [867, 110], [867, 351], [731, 349]],
                  "sol": [[900, 540], [1005, 570]], "plafond": [[740, 123], [975, 27]]},
                 {"baie": "O6", "vue": "non"}],  # coupée par le bord de la photo : on n'en voit qu'un montant
    "photo-06": [{"baie": "O5", "cadre": [[645, 165], [783, 142], [783, 355], [645, 358]], "sol": [912, 521],
                  "plafond": [[625, 163], [910, 77]]},
                 {"baie": "O6", "cadre": [[972, 104], [1100, 110], [1100, 352], [972, 351]], "sol": [928, 522],
                  "plafond": [[920, 76], [1060, 78]]}],
    # photo-07 : les deux fenêtres de la cuisine, CLAIRES : deux battants, un petit bois en haut de chaque vitre ; les vitres
    # sont blanches de lumière (on ne voit rien du dehors) : « lueur ». O6 est vue de face, O7 de biais (haut lu sur l'image
    # « -haut »). La hauteur d'O6 est déjà mesurée par la photo 06 ; celle d'O7 ne l'était pas (corrigé le 7/12).
    "photo-07": [
        {"baie": "O6", "vue": "lueur", "coins": [[222, 96], [263, 96], [263, 339], [222, 339]],
         "traverses": [[133, 137, 133, 137]], "cadre": [[203, 79], [352, 81], [352, 351], [203, 349]]},  # bord droit estimé (hors de l'image agrandie)
        {"baie": "O6", "vue": "lueur", "coins": [[293, 97], [334, 98], [334, 340], [293, 340]], "traverses": [[134.5, 138.5, 135.5, 139.5]]},
        {"baie": "O7", "vue": "lueur", "coins": [[652, 52], [686, 73], [687, 330], [652, 322]],
         "traverses": [[104, 108, 116, 120]], "cadre": [[632, 6], [742, 98], [745, 345], [632, 338]],
         # 7/12/2026 : la hauteur d'O7 n'était PAS mesurée (elle restait de 0,95 à 2,20 m : trop basse et trop petite sur la
         # planche) : pied de son mur (plinthe à gauche du meuble, puis au coin du mur de l'horloge) et haut de son mur
         # (la ligne du plafond, juste au-dessus de la menuiserie), relus sur la photo agrandie
         "sol": [[553, 592], [790, 491]], "plafond": [[650, 25], [788, 122]]},
        {"baie": "O7", "vue": "lueur", "coins": [[703, 88], [728, 103], [730, 332], [704, 327]], "traverses": [[129, 133, 142, 146]]},
    ],
    "photo-08": [{"baie": "O8", "vue": "voilee", "cadre": [[752, 122], [855, 109], [855, 480], [752, 470]],
                  "haut_au_moins": True, "bas_cache": True}],
    "photo-10": [{"baie": "O9", "vue": "voilee", "cadre": [[680, 192], [860, 138], [860, 560], [680, 550]],
                  "haut_au_moins": True, "bas_cache": True}],
}
