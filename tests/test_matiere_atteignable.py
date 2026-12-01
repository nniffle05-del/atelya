"""Une matière de sol qui ne peut pas prendre la couleur de la photo n'est pas choisie (1/12/2026, cuisine d'app-006)."""
from pathlib import Path

import numpy as np
from PIL import Image

from moteur import reconnaitre_sols as rs


def _matiere(dossier: Path, nom: str, rgb) -> None:
    (dossier / nom).mkdir(parents=True)
    Image.fromarray(np.full((8, 8, 3), rgb, np.uint8)).save(dossier / nom / "couleur.jpg")


def test_atteignable(tmp_path):
    _matiere(tmp_path, "sombre", (20, 20, 20))
    _matiere(tmp_path, "claire", (200, 190, 180))
    cible = [0.58, 0.50, 0.49]
    assert not rs._atteignable(tmp_path, "sombre", cible)
    assert rs._atteignable(tmp_path, "claire", cible)
    assert rs._atteignable(tmp_path, "absente", cible)  # illisible : rien ne change


def test_choix_ecarte_la_matiere_inatteignable(tmp_path, monkeypatch):
    _matiere(tmp_path, "sombre", (20, 20, 20))
    _matiere(tmp_path, "claire", (200, 190, 180))
    monkeypatch.setattr("moteur.matieres.NOMS_SOLS", {"sombre": "Sombre", "claire": "Claire"}, raising=False)
    monkeypatch.setattr(rs, "famille", lambda m: "carreaux")
    proto = {"sombre": np.array([1.0, 0.0]), "claire": np.array([0.6, 0.8])}
    vu = [1.0, 0.0]  # l'œil préfère la sombre
    assert rs.choisir_matiere("carreaux", vu, proto) == "sombre"
    assert rs.choisir_matiere("carreaux", vu, proto, couleur=[0.58, 0.50, 0.49], bibliotheque=tmp_path) == "claire"
