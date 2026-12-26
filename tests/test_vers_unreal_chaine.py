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


def test_un_logement_deja_meuble_prend_ses_portes_sans_perdre_ses_meubles(tmp_path, monkeypatch):
    """(26/12/2026) app-004 a été meublé avant la lecture de ses portes : elles sont dessinées au passage vers Unreal."""
    d = json.loads((ICI.parents[2] / "exemples" / "cas-test-00" / "logement.json").read_text(encoding="utf-8"))
    d["atelier"] = {"meubles": [{"meuble": "canape"}], "cuisine": []}

    def portes(x: dict) -> dict:
        return {o["id"]: o.get("dessin_porte") for o in x["ouvertures"] if o["type"] == "porte"}

    monkeypatch.setattr(vu, "RACINE", tmp_path / "code")
    monkeypatch.syspath_prepend(str(ICI.parents[1] / "lecture_photos"))
    sortie, lectures = tmp_path / "sortie", tmp_path / "atelya" / "lectures-photos" / "app-004"
    sortie.mkdir(); lectures.mkdir(parents=True)
    courantes = vu.dessiner_les_portes(d, {"logement": "app-004"}, sortie, journal=lambda *_: None)  # aucune lecture
    assert {p["statut"] for p in portes(courantes).values()} == {"ajoute"} and courantes["atelier"] == d["atelier"]
    (sortie / "cameras-photos-affinees.json").write_text(json.dumps({"photos": str(tmp_path), "cameras": {}}), encoding="utf-8")
    fiche = {"porte": "P_sejour", "coins": [[100, 50], [300, 60], [300, 640], [100, 650]], "gonds": "gauche", "rainures": {"sens": "debout", "nombre": 5}}
    (lectures / "portes.json").write_text(json.dumps({"format": "portes-photos/0.1", "photos": {"photo-01": [fiche]}}), encoding="utf-8")
    lues = vu.dessiner_les_portes(courantes, {"logement": "app-004"}, sortie, journal=lambda *_: None)
    assert portes(lues)["P_sejour"]["statut"] == "estime" and len(portes(lues)["P_sejour"]["rainures_debout"]) == 5
    (lectures / "portes.json").unlink()  # la lecture n'est plus là : celles que la chaîne avait dessinées restent
    assert vu.dessiner_les_portes(lues, {"logement": "app-004"}, sortie, journal=lambda *_: None) == lues


def test_un_logement_deja_meuble_prend_ses_moulures_sans_perdre_ses_meubles(tmp_path, monkeypatch):
    """(26/12/2026) la corniche d'app-004 a été dessinée après ses meubles : elle est posée au passage vers Unreal, elle aussi."""
    d = json.loads((ICI.parents[2] / "exemples" / "cas-test-00" / "logement.json").read_text(encoding="utf-8"))
    d["atelier"] = {"meubles": [{"meuble": "canape"}], "cuisine": []}
    monkeypatch.setattr(vu, "RACINE", tmp_path / "code")
    monkeypatch.syspath_prepend(str(ICI.parents[1] / "lecture_photos"))
    lectures = tmp_path / "atelya" / "lectures-photos" / "app-004"
    lectures.mkdir(parents=True)
    assert vu.dessiner_les_moulures(d, {"logement": "app-004"}, journal=lambda *_: None) == d  # aucune lecture
    piece = d["pieces"][0]["id"]
    profil = {"traits": [{"forme": "droit", "long": 0, "avance": 10}, {"forme": "creux", "long": 60, "avance": 50}], "hauteur": 0.06, "avancee": 0.06}
    lue = json.dumps({"format": "moulures-photos/0.1", "pieces": {piece: {"corniche": {"choix": "moulure", "profil": profil}}}})
    (lectures / "moulures.json").write_text(lue, encoding="utf-8")
    with pytest.raises(SystemExit, match="finir_moulures"):  # lue, pas encore mesurée
        vu.dessiner_les_moulures(d, {"logement": "app-004"}, journal=lambda *_: None)
    (lectures / "moulures").mkdir()
    (lectures / "moulures" / "moulures-finies.json").write_text(lue, encoding="utf-8")
    pose = vu.dessiner_les_moulures(d, {"logement": "app-004"}, journal=lambda *_: None)
    assert next(p for p in pose["pieces"] if p["id"] == piece)["corniche"]["profil"] == profil and pose["atelier"] == d["atelier"]
