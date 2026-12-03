"""La même matière pour toute la cuisine (3/12/2026) : un élément sans prélèvement prend celle d'un élément de même teinte."""
from moteur import matiere_photo as mp

CUISINE = ("meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine")


def test_meme_teinte_meme_matiere_mais_pas_les_facades_blanches():
    colonne = {"id": "c", "categorie": "colonne_cuisine", "couleur": [221, 183, 145], "matiere_photo": {"image": "x"}}
    bas_ombre = {"id": "b", "categorie": "meuble_cuisine_bas", "couleur": [128, 94, 68]}  # le même chêne, à l'ombre
    blanc = {"id": "w", "categorie": "meuble_cuisine_bas", "couleur": [221, 223, 229]}
    chaise = {"id": "s", "categorie": "chaise", "couleur": [130, 95, 70]}
    sortie = mp.partager([colonne, bas_ombre, blanc, chaise], CUISINE)
    assert [m["id"] for m, _ in sortie] == ["b"]
    assert bas_ombre["matiere_photo"] == {"image": "x"} and "matiere_photo" not in blanc and "matiere_photo" not in chaise


def test_rien_sans_source():
    bas = {"id": "b", "categorie": "meuble_cuisine_bas", "couleur": [128, 94, 68]}
    assert mp.partager([bas], CUISINE) == [] and "matiere_photo" not in bas
