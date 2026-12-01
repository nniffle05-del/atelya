"""Les rosaces de plâtre au plafond, dites par la lecture autour d'un luminaire (moteur/photos_lues.rosaces, 1/12/2026)."""
from moteur import collisions
from moteur import photos_lues as pl


def _luminaire(ident, dits, largeur=0.4):
    return {"id": ident, "categorie": "suspension", "piece": "sejour_1", "position": [2.0, 3.0], "dimensions": [largeur, largeur, 0.3],
            "altitude": 2.2, "_vues": [{"photo": f"photo-{k:02d}", "boite": [0, 0, 1, 1], "dit": d} for k, d in enumerate(dits, 1)]}


def test_une_rosace_sous_le_luminaire_que_la_lecture_dit_sur_rosace():
    logement = {"hauteur_sous_plafond": 2.5}
    poses = pl.rosaces([_luminaire("s1", ["plafonnier à vasque, sur rosace", "plafonnier à vasque", "plafonnier, sur rosace"]),
                        _luminaire("s2", ["globe blanc", "globe blanc"]),
                        _luminaire("s3", ["vasque", "vasque", "vasque, sur rosace", "vasque"])], logement, "lecture")
    assert [m["id"] for m in poses] == ["rosace_s1"]  # s3 : une vue sur quatre seulement
    r = poses[0]
    assert r["categorie"] == "rosace" and r["position"] == [2.0, 3.0]
    assert abs(r["altitude"] + r["dimensions"][2] - 2.5) < 1e-6  # collée au plafond
    assert pl.ROSACE_DIAMETRE_M <= r["dimensions"][0] <= pl.ROSACE_DIAMETRE_MAX_M
    assert pl.rosaces([_luminaire("s4", ["sur rosace"], largeur=1.2)], logement, "lecture")[0]["dimensions"][0] == pl.ROSACE_DIAMETRE_MAX_M


def test_une_rosace_ne_heurte_pas_son_luminaire():
    m = pl.rosaces([_luminaire("s1", ["sur rosace"])], {"hauteur_sous_plafond": 2.5}, "lecture")[0]
    assert collisions.famille(m) == "plat"
