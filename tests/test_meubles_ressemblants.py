"""Le meuble du catalogue qui ressemble le plus à celui de la photo (semaine en autonomie, 30/11/2026)."""
import numpy as np

from moteur import meubles_ressemblants as mr


def test_le_rectangle_est_recadre_sans_etre_deforme():
    photo = np.zeros((300, 600, 3), np.uint8)
    photo[100:200, 100:500] = (200, 50, 50)  # un meuble large et bas
    c = mr.carre(photo, (100, 100, 500, 200), marge=0.0)
    assert c.shape == (mr.COTE, mr.COTE, 3)
    assert tuple(c[mr.COTE // 2, mr.COTE // 2]) == (200, 50, 50) and tuple(c[5, mr.COTE // 2]) == (mr.FOND,) * 3  # bandes grises en haut et en bas
    assert tuple(mr.carre(photo, (700, 0, 800, 10))[0, 0]) == (mr.FOND,) * 3  # un rectangle hors de la photo : un carré gris


def _catalogue(vecteurs: dict) -> dict:
    ids = sorted(vecteurs)
    return {"ids": ids, "vecteurs": np.stack([np.stack([vecteurs[i], vecteurs[i]]) for i in ids]).astype(np.float32)}


def test_le_plus_ressemblant_de_la_bonne_sorte_et_de_la_bonne_taille():
    liste = [{"id": "CANAPE_A", "name": "sofa gris", "product_type": "sofa", "size_metres": [2.0, 0.85, 0.9]},
             {"id": "CANAPE_B", "name": "sofa bleu", "product_type": "sofa", "size_metres": [2.1, 0.85, 0.9]},
             {"id": "CANAPE_GEANT", "name": "sofa d'angle", "product_type": "sofa", "size_metres": [5.0, 0.85, 3.0]},
             {"id": "CHAISE", "name": "chair", "product_type": "chair", "size_metres": [0.5, 0.9, 0.5]}]
    e = {"CANAPE_A": np.array([1.0, 0.0, 0.0]), "CANAPE_B": np.array([0.0, 1.0, 0.0]), "CANAPE_GEANT": np.array([0.6, 0.8, 0.0]),
         "CHAISE": np.array([0.0, 0.95, 0.3])}
    catalogue = _catalogue(e)
    vues = np.array([[0.1, 0.99, 0.0], [0.0, 1.0, 0.1]], np.float32)  # le meuble de la photo ressemble au canapé bleu
    choix = mr.choisir("canape", [2.0, 0.9, 0.85], vues, liste, catalogue)
    assert choix["id"] == "CANAPE_B" and choix["note"] > choix["second"]
    assert mr.choisir("canape", [2.0, 0.9, 0.85], vues, liste, catalogue, exclure={"CANAPE_B"})["id"] != "CANAPE_B"
    assert mr.choisir("canape", [2.0, 0.9, 0.85], np.zeros((0, 3), np.float32), liste, catalogue) is None  # aucune vue entière
    assert mr.choisir("canape", [2.0, 0.9, 0.85], vues, liste, {"ids": [], "vecteurs": np.zeros((0, 2, 1))}) is None  # pas de vignettes


def test_la_couleur_d_abord_la_forme_ensuite():
    """Un canapé bleu ne devient pas gris parce qu'un canapé gris a la même forme (premier essai du 30/11/2026)."""
    liste = [{"id": f"GRIS_{k}", "name": "sofa", "product_type": "sofa", "size_metres": [2.0, 0.85, 0.9]} for k in range(8)]
    liste += [{"id": "BLEU_ROND", "name": "sofa", "product_type": "sofa", "size_metres": [2.0, 0.85, 0.9]},
              {"id": "BLEU_DROIT", "name": "sofa", "product_type": "sofa", "size_metres": [2.0, 0.85, 0.9]}]
    e = {f"GRIS_{k}": np.array([1.0, 0.0, 0.0]) for k in range(8)}  # les gris ont exactement la forme du meuble de la photo
    e["BLEU_ROND"], e["BLEU_DROIT"] = np.array([0.9, 0.3, 0.0]), np.array([0.2, 0.9, 0.0])
    catalogue = _catalogue(e)
    catalogue["couleurs"] = {**{f"GRIS_{k}": [150, 150, 150] for k in range(8)}, "BLEU_ROND": [40, 60, 110], "BLEU_DROIT": [50, 90, 160]}
    vues = np.array([[1.0, 0.0, 0.0]], np.float32)
    assert mr.choisir("canape", [2.0, 0.9, 0.85], vues, liste, catalogue)["id"].startswith("GRIS")  # sans couleur : la forme seule
    choix = mr.choisir("canape", [2.0, 0.9, 0.85], vues, liste, catalogue, couleur=[40, 87, 121])
    assert choix["id"] == "BLEU_ROND" and choix["couleur"] < mr.COULEUR_MAX  # parmi les bleus, le plus ressemblant


def test_la_couleur_d_une_vignette_n_est_pas_celle_du_fond():
    image = np.full((64, 64, 3), mr.FOND, np.uint8)
    image[20:44, 10:54] = (40, 60, 110)
    vue = mr.couleur_d_une_vignette(image)
    assert vue[2] > vue[1] > vue[0] and vue[2] < 110  # toujours bleu ; une vignette sombre est lue trop claire : ramenée (étalon mesuré)
    fond = mr.couleur_d_une_vignette(np.full((64, 64, 3), mr.FOND, np.uint8))  # un meuble du gris du fond
    assert fond[0] == fond[1] == fond[2] == 200
    assert mr._vraie_couleur([0, 168, 255]) == [0, 158, 255]
    assert mr.ecart_de_couleur([40, 60, 110], [40, 60, 110]) == 0.0
    assert mr.ecart_de_couleur([40, 60, 110], [150, 150, 150]) > mr.COULEUR_MAX
