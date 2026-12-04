"""Le juge contrôlé par NT (outils/atelya/paires_a_l_aveugle.py) : choix des paires, côté tiré au hasard, accord."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelya"))

import paires_a_l_aveugle as pa  # noqa: E402


def test_les_paires_sont_les_plus_grands_ecarts_dans_les_deux_sens():
    a = {"app-001": {"photo-01": 60.0, "photo-02": 50.0, "photo-03": 70.0, "photo-04": 40.0}, "app-002": {"photo-01": 55.0}}
    b = {"app-001": {"photo-01": 61.0, "photo-02": 65.0, "photo-03": 58.0, "photo-04": 44.0}, "app-002": {"photo-01": 30.0}, "app-009": {"photo-01": 1.0}}
    choix = pa.choisir(a, b, 4)
    assert {(L, n) for L, n, _ in choix} == {("app-001", "photo-02"), ("app-001", "photo-04"), ("app-001", "photo-03"), ("app-002", "photo-01")}
    assert len(pa.choisir(a, b, 10)) == 5  # jamais plus que ce que les deux essais ont en commun


def test_le_cote_est_tire_au_hasard_mais_toujours_le_meme():
    cotes = [pa.cote_de_b("app-001", f"photo-{k:02d}", "n1", "n2") for k in range(1, 41)]
    assert set(cotes) == {1, 2} and cotes == [pa.cote_de_b("app-001", f"photo-{k:02d}", "n1", "n2") for k in range(1, 41)]


def test_accord_entre_nt_et_la_note():
    assert pa.accord("1", 1, +8.0) and not pa.accord("2", 1, +8.0)   # B est montré en 1 et la note le dit meilleur
    assert pa.accord("2", 1, -8.0) and not pa.accord("1", 1, -8.0)   # la note dit A meilleur : A est en 2
    assert pa.accord("p", 2, +1.0) and not pa.accord("p", 2, +8.0)   # « pareil » : seulement si la note bouge à peine
