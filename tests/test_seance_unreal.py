"""La séance d'Unreal (outils/unreal/seance_unreal.py) : le dialogue par fichiers avec l'agent, sans lancer Unreal."""
import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "unreal"))
import seance_unreal  # noqa: E402


@pytest.fixture
def seance(tmp_path, monkeypatch):
    """Une séance ouverte « pour de faux » : son Unreal est ce processus de test (il tourne), le recensement est fini."""
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    (tmp_path / "seance.json").write_text(json.dumps({"pid": os.getpid(), "debut": time.time(), "numero": 0}), encoding="utf-8")
    (tmp_path / "pret.json").write_text(json.dumps({"recensement_s": 1.0, "pid": os.getpid()}), encoding="utf-8")
    return tmp_path


def _faux_agent(dossier: Path, reponses: list, vues: list, fin: threading.Event):
    """Répond aux commandes comme moteur/unreal/seance.py : une à la fois, dans l'ordre de leur numéro."""
    while not fin.is_set():
        commandes = sorted(dossier.glob("commande-*.json"), key=lambda p: int(p.stem.split("-")[1]))
        if commandes and reponses:
            c = commandes[0]
            numero = int(c.stem.split("-")[1])
            vues.append(json.loads(c.read_text(encoding="utf-8")))
            c.unlink()
            (dossier / f"reponse-{numero}.json").write_text(json.dumps(reponses.pop(0)), encoding="utf-8")
        time.sleep(0.02)


def test_sans_la_variable_rien_ne_change(monkeypatch, tmp_path):
    monkeypatch.delenv("ATELYA_SEANCE", raising=False)
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    assert not seance_unreal.demandee()
    assert not seance_unreal.active()
    assert seance_unreal.ouvrir_si_demandee() is False  # (rien n'est lancé)
    monkeypatch.setenv("ATELYA_SEANCE", "0")
    assert not seance_unreal.demandee()
    monkeypatch.setenv("ATELYA_SEANCE", "1")
    assert seance_unreal.demandee()


def test_une_seance_dont_unreal_est_parti_n_est_pas_active(tmp_path, monkeypatch):
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    (tmp_path / "seance.json").write_text(json.dumps({"pid": 999999, "numero": 0}), encoding="utf-8")
    (tmp_path / "pret.json").write_text("{}", encoding="utf-8")
    assert not seance_unreal.active()


def test_une_seance_pas_encore_prete_n_est_pas_active(seance):
    (seance / "pret.json").unlink()
    assert not seance_unreal.active()


def test_scripts_et_rendus_passent_dans_l_ordre(seance, monkeypatch):
    monkeypatch.setenv("ATELYA_SEANCE", "1")
    assert seance_unreal.active()
    assert seance_unreal.ouvrir_si_demandee() is False  # déjà ouverte : ce n'est pas à cet appel de la refermer
    reponses = [{"ok": True, "lignes": ["ATELYA prépare {}"], "erreur": "", "duree_s": 0.1},
                {"ok": True, "lignes": [], "erreur": "", "duree_s": 0.2},
                {"ok": False, "lignes": [], "erreur": "RuntimeError: PLANTÉ : niveau introuvable", "duree_s": 0.0}]
    vues, fin = [], threading.Event()
    agent = threading.Thread(target=_faux_agent, args=(seance, reponses, vues, fin), daemon=True)
    agent.start()
    try:
        r = seance_unreal.script(Path("D:/Atelya-Unreal/AtelyaStudio/Scripts/preparer_cinematique.py"), "paquet", "nom", "trajet.json")
        assert r["ok"] and r["lignes"] == ["ATELYA prépare {}"]
        assert seance_unreal.rendre("parquet004q", "Essai")["ok"]
        assert not seance_unreal.script(Path("x.py"))["ok"]
    finally:
        fin.set()
        agent.join(timeout=2)
    assert [v["genre"] for v in vues] == ["script", "rendre", "script"]
    assert vues[0]["args"] == ["paquet", "nom", "trajet.json"] and vues[0]["script"].endswith("preparer_cinematique.py")
    assert vues[1] == {"genre": "rendre", "nom": "parquet004q", "reglage": "Essai"}
    assert json.loads((seance / "seance.json").read_text(encoding="utf-8"))["numero"] == 3  # les numéros se suivent


def test_unreal_parti_en_route_arrete_net(seance):
    (seance / "seance.json").write_text(json.dumps({"pid": 999999, "numero": 4}), encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        seance_unreal.rendre("parquet004q", "Rendu")
    assert "PLANTÉ" in str(e.value)
