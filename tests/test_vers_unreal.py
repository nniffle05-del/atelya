"""L'atelier des meubles vers Unreal (21/12/2026) : ce qui a été posé à la main entre dans le logement."""
import copy

from moteur.logement import Logement
from outils.atelier import vers_unreal as v

BASE = {"schema": "logement/0.1", "projet_id": "essai", "unites": "m", "hauteur_sous_plafond": 2.5,
        "murs": [{"id": f"M{i}", "debut": a, "fin": b, "epaisseur": 0.2, "statut": "estime", "source": "essai"}
                 for i, (a, b) in enumerate((([0, 0], [4, 0]), ([4, 0], [4, 3]), ([4, 3], [0, 3]), ([0, 3], [0, 0])), 1)],
        "pieces": [{"id": "p", "nom": "Pièce", "contour": [[0.1, 0.1], [3.9, 0.1], [3.9, 2.9], [0.1, 2.9]], "statut": "estime", "source": "essai"}]}
CLOISON = {"extremites": [[2.0, 2.895], [2.0, 1.5]], "epaisseur": 0.07, "hauteur": 2.5}


def test_la_cloison_devient_un_mur_raccorde_a_son_voisin():
    avant = copy.deepcopy(BASE)
    d = v.logement_meuble(BASE, [CLOISON], [{"meuble": "Canapé 1"}], [])
    assert BASE == avant  # le logement de départ n'est pas touché
    m = d["murs"][-1]
    assert m["statut"] == "ajoute" and "hauteur" not in m
    assert m["debut"] == [2.0, 3.0]  # le bout qui touche le mur rejoint son axe
    assert m["fin"] == [2.0, 1.5]  # le bout libre ne bouge pas
    assert Logement(**d).atelier["meubles"] == [{"meuble": "Canapé 1"}]


def test_une_cloison_basse_garde_sa_hauteur():
    assert v.logement_meuble(BASE, [{**CLOISON, "hauteur": 1.1}], [], [])["murs"][-1]["hauteur"] == 1.1


def test_un_paquet_avec_une_image_vide_est_vu(tmp_path):
    """21/12/2026 : le « : » du nom de la matière donnait un fichier vide, et la cuisine sortait blanche dans Unreal."""
    import ast
    import json
    import re
    import urllib.parse
    from pathlib import Path

    source = (Path(__file__).parents[1] / "moteur/blender/exporter_gltf.py").read_text(encoding="utf-8")
    espace = {"re": re, "json": json, "urllib": urllib, "Path": Path}
    for n in ast.parse(source).body:  # (le module importe Blender : seules ces deux fonctions sont lues)
        if isinstance(n, ast.FunctionDef) and n.name in ("nom_de_fichier", "images_vides"):
            exec(compile(ast.Module([n], []), "exporter_gltf", "exec"), espace)
    assert espace["nom_de_fichier"]("Cuisine_bois:CBAA80_base") == "Cuisine_bois_CBAA80_base"
    (tmp_path / "pleine é.png").write_bytes(b"x")
    (tmp_path / "vide.png").write_bytes(b"")
    images = [{"uri": u} for u in ("pleine%20%C3%A9.png", "vide.png", "absente.png")]
    (tmp_path / "maquette.gltf").write_text(json.dumps({"images": images}), encoding="utf-8")
    assert espace["images_vides"](tmp_path) == ["vide.png", "absente.png"]
