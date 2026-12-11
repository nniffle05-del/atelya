"""Le relief des sols réglé à l'image (moteur/relief_des_sols.py) : la mesure du motif, photo contre maquette, et la correction."""
import numpy as np

from moteur import calibrage_sols as cs
from moteur import relief_des_sols as rs

PARQUET = {"matiere": "parquet_sur_mesure", "parquet": {"pose": "lames", "largeur": 0.09, "longueur": 0.7, "nuance": 0.08,
                                                       "chaleur": 0.02, "joint_mm": 0.8, "bois": "chene_clair"}}
LOGEMENT = {"hauteur_sous_plafond": 2.5,
            "murs": [{"id": "M1", "debut": [0, 0], "fin": [6, 0]}, {"id": "M2", "debut": [6, 0], "fin": [6, 6]},
                     {"id": "M3", "debut": [6, 6], "fin": [0, 6]}, {"id": "M4", "debut": [0, 6], "fin": [0, 0]}],
            "ouvertures": [], "meubles": [],
            "pieces": [{"id": "sejour", "contour": [[0, 0], [6, 0], [6, 6], [0, 6]], "sol": PARQUET}]}
CAM = [0.5, 3.0, 1.4, 0.0, -20.0, 400.0, 400.0, 300.0]  # au bord ouest, tourné vers l'est, penché vers le sol


def _image(ampleur: float, graine: int = 1, tache: bool = False) -> np.ndarray:
    """Une image grise dont la clarté change d'un pavé de 12 pixels à l'autre, de ± `ampleur` (part de la clarté)."""
    alea = np.random.default_rng(graine)
    paves = alea.normal(0.0, ampleur, (50, 67))
    clarte = 150.0 * (1.0 + np.kron(paves, np.ones((12, 12)))[:600, :800])
    if tache:  # une tache de soleil sur un cinquième du sol : elle ne doit presque pas compter
        clarte[420:520, 250:600] *= 1.6
    return np.clip(np.repeat(clarte[:, :, None], 3, axis=2), 0, 255).astype(np.uint8)


def test_le_relief_se_mesure_aux_memes_endroits_et_resiste_a_une_tache_de_soleil():
    groupes = cs.parquets(LOGEMENT)
    (cle,) = groupes
    m = rs.mesurer(LOGEMENT, [(CAM, 800, 600, _image(0.06), _image(0.03, graine=2), [])], groupes)[cle]
    assert m["points"] >= rs.POINTS_MIN and m["vues"] == 1
    assert 0.4 < m["rendu"] / m["photo"] < 0.6  # la maquette a un motif deux fois plus plat
    avec = rs.mesurer(LOGEMENT, [(CAM, 800, 600, _image(0.06, tache=True), _image(0.03, graine=2), [])], groupes)[cle]
    assert abs(avec["photo"] / m["photo"] - 1.0) < 0.2  # la tache de soleil ne gonfle presque pas le relief de la photo
    # un objet lu sur la photo cache son rectangle : ce sol-là n'est mesuré ni sur la photo ni sur la maquette
    cache = rs.mesurer(LOGEMENT, [(CAM, 800, 600, _image(0.06), _image(0.03, graine=2), [[0, 300, 800, 600]])], groupes)
    assert cle not in cache or cache[cle]["points"] < m["points"] / 2


def test_seul_un_parquet_dessine_se_regle():
    assert rs.reglable([PARQUET]) and rs.nuance([PARQUET]) == 0.08
    assert not rs.reglable([{"matiere": "carrelage_photo", "motif": {"famille": "carres"}}])
    assert not rs.reglable([])


def test_la_nuance_suit_le_relief_des_photos_entre_ses_bornes():
    # motif deux fois trop plat : la nuance monte, sans dépasser 12 %
    assert rs.corriger(0.08, 0.08, 0.02, 0.04) == rs.NUANCES[1]
    assert 0.08 < rs.corriger(0.08, 0.08, 0.036, 0.04) < 0.10
    # motif trop marqué : elle descend
    assert rs.corriger(0.08, 0.08, 0.05, 0.04) < 0.08
    # une nuance dite par la lecture au-dessus de 12 % (lames « marquées ») : permise jusqu'à sa valeur, pas plus
    assert rs.corriger(0.14, 0.14, 0.02, 0.04) == 0.14
    assert rs.corriger(0.001, 0.08, 0.05, 0.04) == rs.NUANCES[0]
    # le gain mesuré d'un tour à l'autre : le relief a monté moitié moins que la nuance (en logarithme)
    assert abs(rs.gain_mesure(0.08, 0.02, 0.16, 0.02 * 2 ** 0.5) - 0.5) < 1e-6
    assert rs.gain_mesure(0.08, 0.02, 0.081, 0.03) == rs.GAIN  # nuance presque inchangée : rien à en dire
    assert rs.ecart(0.04, 0.04) == 0.0 and abs(rs.ecart(0.02, 0.04) - np.log(2)) < 1e-9


def test_la_nuance_reglee_est_ecrite_dans_le_parquet():
    sols = [{**PARQUET, "parquet": dict(PARQUET["parquet"])}, {**PARQUET, "parquet": dict(PARQUET["parquet"]), "source": "photos"}]
    rs.poser(sols, 0.1134, "nuance réglée à l'image")
    assert all(s["parquet"]["nuance"] == 0.113 and s["parquet"]["largeur"] == 0.09 for s in sols)
    assert sols[0]["source"] == "nuance réglée à l'image" and sols[1]["source"] == "photos ; nuance réglée à l'image"
    rs.poser(sols, 0.1, "nuance réglée à l'image")
    assert sols[1]["source"].count("nuance réglée") == 1
    assert PARQUET["parquet"]["nuance"] == 0.08  # (le parquet d'origine n'est pas touché)
