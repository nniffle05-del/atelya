"""La page de la base (pc/semaine/page_de_la_base.py) : chaque photo du client à côté de la maquette, sur une seule page."""
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("page_de_la_base", RACINE / "pc" / "semaine" / "page_de_la_base.py")
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)


def _essai(tmp_path: Path) -> tuple[Path, Path]:
    """Un essai « n1 » d'un logement à deux vues (la seconde sans photo du client) et le dossier des photos des clients."""
    essai, photos = tmp_path / "semaine" / "n1", tmp_path / "photos-clients"
    rendus = essai / "app-001" / "vues-blender" / "rendus"
    rendus.mkdir(parents=True)
    (photos / "app-001" / "photos").mkdir(parents=True)
    for nom in ("photo-01", "photo-02"):
        Image.fromarray(np.full((90, 120, 3), 200, np.uint8)).save(rendus / f"vue-{nom}.png")
    Image.fromarray(np.full((300, 400, 3), 90, np.uint8)).save(photos / "app-001" / "photos" / "photo-01.jpg")
    (essai / "app-001" / "cameras-photos-affinees.json").write_text(json.dumps({"cameras": {"photo-01": {"piece": "sejour_1"}}}), encoding="utf-8")
    (essai / "app-001" / "logement-meuble.json").write_text(json.dumps({"pieces": [{"id": "sejour_1", "nom": "Séjour"}]}), encoding="utf-8")
    return essai, photos


def test_la_page_montre_chaque_photo_a_cote_de_la_maquette(tmp_path):
    essai, photos = _essai(tmp_path)
    dits = []
    fait = pb.faire(essai, photos, ["app-001", "app-002"], journal=dits.append)
    assert fait == essai / "regard" / "index.html" and fait.is_file()
    texte = fait.read_text(encoding="utf-8")
    assert "Photo 01 : Séjour" in texte and 'src="app-001-photo-01.jpg"' in texte and "essai n1" in texte
    assert "photo-02" not in texte and any("photo-02" in d and "introuvable" in d for d in dits)  # vue sans photo : sautée, et dite
    feuille = Image.open(essai / "regard" / "app-001-photo-01.jpg")
    assert feuille.size == (2 * 960 + pb.ECART, pb.HAUTEUR)  # deux images de 960 × 720 (la forme de la maquette) et le blanc
    gauche, droite = np.asarray(feuille)[360, 100], np.asarray(feuille)[360, 960 + pb.ECART + 100]
    assert abs(int(gauche[0]) - 90) < 6 and abs(int(droite[0]) - 200) < 6  # la photo à gauche, la maquette à droite


def test_sans_aucune_vue_pas_de_page(tmp_path):
    (tmp_path / "semaine" / "n2").mkdir(parents=True)
    assert pb.faire(tmp_path / "semaine" / "n2", tmp_path / "photos-clients", ["app-001"], journal=lambda *_: None) is None
    assert not (tmp_path / "semaine" / "n2" / "regard").exists()
