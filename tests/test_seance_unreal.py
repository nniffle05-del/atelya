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


def test_la_seance_est_par_defaut_et_zero_rend_l_ancienne_maniere(monkeypatch, tmp_path):
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    monkeypatch.delenv("ATELYA_SEANCE", raising=False)
    assert seance_unreal.demandee()  # par défaut depuis le 29/11/2026 (accord de NT)
    assert seance_unreal.mode() == "scripts"  # … pour les préparations ; les rendus restent lancés à part (mêmes images)
    monkeypatch.setenv("ATELYA_SEANCE", "1")
    assert seance_unreal.demandee() and seance_unreal.mode() == "complete"  # en réserve : les rendus aussi dans la séance
    monkeypatch.setenv("ATELYA_SEANCE", "0")
    assert not seance_unreal.demandee() and seance_unreal.mode() == ""
    assert not seance_unreal.active()
    assert seance_unreal.ouvrir_si_demandee() is False  # (rien n'est lancé)


def test_le_premier_besoin_ouvre_la_seance_sauf_si_on_la_refuse(monkeypatch, tmp_path):
    """cinematique_unreal._seance : la séance s'ouvre au premier appel à Unreal, une seule fois ; jamais avec ATELYA_SEANCE=0
    ni quand NT a l'éditeur ouvert (les scripts passent alors par son éditeur, comme avant)."""
    import cinematique_unreal as cu
    ouvertures = []
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    monkeypatch.setattr(seance_unreal, "ouvrir", lambda: ouvertures.append(1))
    monkeypatch.setattr(cu.atexit, "register", lambda f: None)
    monkeypatch.setenv("ATELYA_SEANCE", "0")
    monkeypatch.setattr(cu, "editeur_ouvert", lambda: False)
    assert cu._seance() is False and not ouvertures
    monkeypatch.delenv("ATELYA_SEANCE")
    monkeypatch.setattr(cu, "editeur_ouvert", lambda: True)
    assert cu._seance() is False and not ouvertures
    monkeypatch.setattr(cu, "editeur_ouvert", lambda: False)
    assert cu._seance() is True and ouvertures == [1]
    monkeypatch.setattr(seance_unreal, "active", lambda: True)  # une séance ouverte sert telle quelle
    assert cu._seance() is True and ouvertures == [1]


def test_une_seance_dont_unreal_est_parti_n_est_pas_active(tmp_path, monkeypatch):
    monkeypatch.setattr(seance_unreal, "DOSSIER", tmp_path)
    (tmp_path / "seance.json").write_text(json.dumps({"pid": 999999, "numero": 0}), encoding="utf-8")
    (tmp_path / "pret.json").write_text("{}", encoding="utf-8")
    assert not seance_unreal.active()


def test_les_rendus_ne_passent_par_la_seance_que_si_elle_a_ete_ouverte_pour_cela(seance):
    assert not seance_unreal.rend_les_images()  # (séance ouverte « pour les préparations » : les rendus sont lancés à part)
    fiche = json.loads((seance / "seance.json").read_text(encoding="utf-8"))
    (seance / "seance.json").write_text(json.dumps({**fiche, "mode": "complete"}), encoding="utf-8")
    assert seance_unreal.rend_les_images()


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


def test_unreal_parti_en_route_la_seance_est_rouverte_et_la_demande_rejouee(seance, monkeypatch):
    """Unreal s'arrête parfois de lui-même (29/11/2026) : la séance se rouvre et la même demande repart."""
    (seance / "seance.json").write_text(json.dumps({"pid": 999999, "numero": 4}), encoding="utf-8")
    ouvertures = []

    def rouvrir():
        ouvertures.append(1)
        (seance / "seance.json").write_text(json.dumps({"pid": os.getpid(), "numero": 0}), encoding="utf-8")

    monkeypatch.setattr(seance_unreal, "ouvrir", rouvrir)
    vues, fin = [], threading.Event()
    agent = threading.Thread(target=_faux_agent, args=(seance, [{"ok": True, "lignes": [], "erreur": "", "duree_s": 0.1}], vues, fin),
                             daemon=True)
    agent.start()
    try:
        assert seance_unreal.rendre("parquet004q", "Rendu")["ok"]
    finally:
        fin.set()
        agent.join(timeout=2)
    assert ouvertures == [1]
    assert vues == [{"genre": "rendre", "nom": "parquet004q", "reglage": "Rendu"}]


def test_unreal_qui_s_arrete_a_chaque_fois_arrete_net(seance, monkeypatch):
    (seance / "seance.json").write_text(json.dumps({"pid": 999999, "numero": 4}), encoding="utf-8")
    ouvertures = []
    monkeypatch.setattr(seance_unreal, "ouvrir", lambda: ouvertures.append(1))  # (rouverte, mais Unreal repart aussitôt)
    with pytest.raises(SystemExit) as e:
        seance_unreal.rendre("parquet004q", "Rendu")
    assert "PLANTÉ" in str(e.value)
    assert len(ouvertures) == seance_unreal.RELANCES
