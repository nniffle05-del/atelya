"""Le passage vers Unreal emporte ce que la chaîne a lu sur les photos (22/12/2026 : vitrages.json perdu, vue mal nettoyée)."""
import importlib.util
import json
from pathlib import Path

import pytest

ICI = Path(__file__).resolve().parents[1] / "outils" / "atelier" / "vers_unreal.py"
spec = importlib.util.spec_from_file_location("vers_unreal", ICI)
vu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vu)


def test_la_lecture_des_fenetres_suit_le_logement(tmp_path):
    chaine, sortie = tmp_path / "chaine", tmp_path / "sortie"
    chaine.mkdir(); sortie.mkdir()
    (chaine / "vitrages.json").write_text(json.dumps({"photos": {}}), encoding="utf-8")
    (chaine / "cameras-photos-affinees.json").write_text("{}", encoding="utf-8")
    copies = vu.fichiers_de_la_chaine(chaine, sortie)
    assert set(copies) == {"vitrages.json", "cameras-photos-affinees.json"}
    assert (sortie / "vitrages.json").is_file()


def test_photos_sans_lecture_des_fenetres_arrete(tmp_path):
    chaine, sortie = tmp_path / "chaine", tmp_path / "sortie"
    chaine.mkdir(); sortie.mkdir()
    (chaine / "cameras-photos.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="vitrages.json"):
        vu.fichiers_de_la_chaine(chaine, sortie)


def test_sans_chaine_rien(tmp_path):
    assert vu.fichiers_de_la_chaine(None, tmp_path) == []
