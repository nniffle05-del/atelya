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
