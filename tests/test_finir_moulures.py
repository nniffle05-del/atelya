"""UNE SEULE COMMANDE POUR TOUTES LES MOULURES D'UN LOGEMENT (outils/lecture_photos/finir_moulures.py, 26/12/2026), sur la pièce inventée
de tests/piece_moulee.py : ce que l'œil a lu, puis ce qui se pose."""
import json

import numpy as np
import pytest

import piece_moulee as inventee
from moteur import moulures_photos
from moteur.habillage import plan_habille
from moteur.logement import Logement
from piece_moulee import pm
from test_lecture_des_moulures import CORNICHE, PLINTHE, _fins

import finir_moulures  # noqa: E402 (piece_moulee ouvre le dossier des outils)


def test_de_la_lecture_a_ce_qui_se_pose_en_une_commande(tmp_path, capsys, monkeypatch):
    hasard, dossier, toutes = np.random.default_rng(1), tmp_path / "lecture", finir_moulures.frises.lire_les_bandes
    monkeypatch.setattr(finir_moulures.frises, "lire_les_bandes", lambda ici, f: toutes(ici, f)[:2])  # (les deux mieux vues suffisent ici)
    logement, cameras, fiches = inventee.ecrire(tmp_path, CORNICHE, PLINTHE, hasard)
    assert finir_moulures.finir(logement, cameras, dossier) is None  # (personne n'a encore lu ses moulures)
    lecture = inventee.lire(pm.preparer(logement, cameras, tmp_path / "a-lire"), fiches, CORNICHE, PLINTHE, hasard)
    corniche = lecture["pieces"]["sejour"]["corniche"]
    e, d = inventee.fins(CORNICHE, True)["t2"]
    corniche["replacees"] = {"3": round(1000 * (e - d) / 2 ** .5, 1)}  # l'œil a vu, sur la courbe de clarté, où tombe vraiment le troisième coin
    corniche["profil"]["traits"][3]["motif"] = {"a_relever": True, "pas": 0.12}  # il a cru voir une frise sur la gorge : ces photos n'en montrent aucune
    dossier.mkdir()
    (dossier / "moulures.json").write_text(json.dumps(lecture), encoding="utf-8")

    finies = finir_moulures.finir(logement, cameras, dossier)
    posee = json.loads(finies.read_text(encoding="utf-8"))["pieces"]["sejour"]
    vraies, trouvees = inventee.fins(CORNICHE, True), _fins(posee["corniche"], True)
    assert 1000 * np.abs([np.subtract(trouvees[n], vraies[n]) for n in vraies]).mean() < 4
    assert (trouvees["t2"][0] - trouvees["t2"][1]) == pytest.approx(e - d, abs=.0015)
    assert "PAS SURE : elle ne sera pas posée" in capsys.readouterr().out
    assert {"clarte-sejour.png", "clarte-plinthe-sejour.png", "sejour-haut-controle-1.jpg", "sejour-bas-controle-1.jpg"} <= {f.name for f in (dossier / "moulures" / "a-regarder").iterdir()}
    pose = moulures_photos.appliquer(json.loads(logement.read_text(encoding="utf-8")), json.loads(finies.read_text(encoding="utf-8")))[0]
    assert not any(t.get("motif") for t in pose["pieces"][0]["corniche"]["profil"]["traits"])  # une frise qu'on n'a pas vue assez bien reste une bande lisse
    assert {m["id"].split("__")[0] for m in plan_habille(Logement.model_validate(pose))["moulures"]} == {"corniche", "plinthe"}

    quand = finies.stat().st_mtime_ns
    assert finir_moulures.finir(logement, cameras, dossier) == finies and finies.stat().st_mtime_ns == quand and "rien n'a changé" in capsys.readouterr().out
    lecture["pieces"]["sejour"]["corniche"]["lignes"]["photo-01 cote 9"] = {"mur": -12.0}  # la lecture change, et elle a un défaut : rien n'est posé en silence
    (dossier / "moulures.json").write_text(json.dumps(lecture), encoding="utf-8")
    with pytest.raises(SystemExit, match="est à corriger"):
        finir_moulures.finir(logement, cameras, dossier)
