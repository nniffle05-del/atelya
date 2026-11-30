"""SAM 2.1 (moteur/sam2.py), le découpeur d'objets : les mesures et le chargement strict, sans les poids, sur un réseau
miniature ; le vrai réseau (variante « base_plus », sur le processeur) si ses poids sont là."""
import numpy as np
import pytest
import torch

from moteur import sam2

POIDS = sam2.dossier_poids() / sam2.VARIANTES["base_plus"]["fichier"]

# Un réseau de la même forme que le vrai, mais minuscule : image de 128 px, 5 blocs, largeurs de 16 à 128.
# (Les blocs « globaux » ne doivent pas être ceux qui réduisent la grille, comme dans les vraies variantes.)
MINIATURE = dict(embed_dim=16, num_heads=1, stages=(1, 1, 2, 1), global_att_blocks=(3,),
                 window_pos_embed_bkg_spatial_size=(4, 4), window_spec=(8, 4, 4, 2), taille=128, d_model=64)


def _miniature():
    torch.manual_seed(0)
    return sam2._Reseau(**MINIATURE)


def test_le_rectangle_va_au_reseau_et_revient():
    boite = [100.0, 50.0, 300.0, 200.0]
    coins = sam2.boite_vers_reseau(boite, hauteur=400, largeur=800)
    # la photo est étirée au carré : × 1024 / 800 en largeur, × 1024 / 400 en hauteur
    assert np.allclose(coins, [[128.0, 128.0], [384.0, 512.0]])
    assert np.allclose(sam2.boite_vers_photo(coins, hauteur=400, largeur=800), boite, atol=1e-3)
    # une photo déjà carrée de 1024 px ne bouge pas
    assert np.allclose(sam2.boite_vers_reseau(boite, 1024, 1024).reshape(4), boite)


def test_les_variantes_ont_les_reglages_des_configurations_officielles():
    grand, base = sam2.VARIANTES["large"], sam2.VARIANTES["base_plus"]
    assert (grand["embed_dim"], grand["stages"], grand["global_att_blocks"]) == (144, (2, 6, 36, 4), (23, 33, 43))
    assert (base["embed_dim"], base["stages"], base["global_att_blocks"]) == (112, (2, 3, 16, 3), (12, 16, 20))
    oeil = sam2._Hiera(embed_dim=112, num_heads=2)  # les défauts de Hiera = « base_plus »
    assert oeil.channel_list == [896, 448, 224, 112] and oeil.q_pool_blocks == [2, 5, 21]
    # la fenêtre « retarde d'un bloc » : le premier bloc d'un étage garde celle de l'étage d'avant
    assert [oeil.blocks[i].window_size for i in (0, 2, 3, 5, 6, 12, 21, 22)] == [8, 8, 4, 4, 14, 0, 14, 7]


def test_reseau_miniature_formes_des_sorties():
    d = sam2.Decoupeur(_miniature(), "cpu")
    rgb = np.random.default_rng(0).integers(0, 255, (60, 90, 3), dtype=np.uint8)
    etat = d.preparer(rgb)
    assert tuple(etat["empreinte"].shape) == (1, 64, 8, 8)
    assert [tuple(f.shape) for f in etat["fines"]] == [(1, 8, 32, 32), (1, 16, 16, 16)]
    r = d.decouper(etat, [10, 5, 70, 50])
    assert r["masque"].shape == (60, 90) and r["masque"].dtype == bool and 0.0 <= r["note"] <= 1.0
    # rectangle + un point dedans et un point dehors, puis des points seuls
    r = d.decouper(etat, [10, 5, 70, 50], points=[[40, 30], [85, 55]], etiquettes=[1, 0])
    assert r["masque"].shape == (60, 90)
    r = d.decouper(etat, None, points=[[40, 30]], etiquettes=[1])
    assert r["masque"].shape == (60, 90)
    tous = sam2.decouper_les_boites(d, rgb, [[10, 5, 70, 50], [0, 0, 30, 30]])
    assert len(tous) == 2 and all(t["masque"].shape == (60, 90) for t in tous)
    with pytest.raises(ValueError):
        d.decouper(etat, None)
    with pytest.raises(ValueError):
        d.decouper(etat, [10, 5, 70, 50], points=[[40, 30]])  # un point sans son étiquette
    with pytest.raises(ValueError):
        d.preparer(rgb.astype(np.float32))


def test_chargement_strict_tout_est_lu_et_rien_ne_manque():
    source = _miniature()
    poids = dict(source.state_dict())
    video = {"memory_attention.layers.0.norm1.weight": torch.zeros(3), "maskmem_tpos_enc": torch.zeros(1),
             "obj_ptr_proj.layers.0.weight": torch.zeros(2), "obj_ptr_tpos_proj.weight": torch.zeros(2),
             "no_mem_pos_enc": torch.zeros(1), "no_obj_ptr": torch.zeros(1), "no_obj_embed_spatial": torch.zeros(1),
             "mask_downsample.weight": torch.zeros(1), "memory_encoder.fuser.layers.0.gamma": torch.zeros(1)}
    cible = sam2._Reseau(**MINIATURE)
    compte = sam2.remplir(cible, {**poids, **video})
    assert compte["utilises"] == len(poids) and compte["laisses"] == len(video)
    assert compte["total"] == len(poids) + len(video)
    assert "memory_attention" in compte["prefixes_laisses"] and "image_encoder" not in compte["prefixes_laisses"]
    for nom, valeur in cible.state_dict().items():
        assert torch.equal(valeur, poids[nom]), nom
    # un nom inconnu dans le fichier arrête tout
    with pytest.raises(ValueError):
        sam2.trier_les_poids({**poids, "module_jamais_vu.weight": torch.zeros(1)})
    # un réglage du réseau absent du fichier aussi (chargement strict)
    incomplet = {n: v for n, v in poids.items() if n != "no_mem_embed"}
    with pytest.raises(RuntimeError):
        sam2.remplir(sam2._Reseau(**MINIATURE), incomplet)


def test_masque_unique_garde_s_il_est_stable_sinon_la_meilleure_variante():
    masques = torch.full((1, 4, 8, 8), -5.0)
    masques[0, 0, :4] = 5.0  # masque unique net : stable
    masques[0, 2, :2] = 5.0
    notes = torch.tensor([[0.5, 0.1, 0.9, 0.3]])
    m, n = sam2.choisir_le_masque(masques, notes)
    assert torch.equal(m[0, 0], masques[0, 0]) and float(n) == 0.5
    masques[0, 0] = 0.01  # masque unique au ras du seuil : tout bascule quand le seuil bouge de 0,05
    masques[0, 0, :1] = 5.0
    m, n = sam2.choisir_le_masque(masques, notes)
    assert torch.equal(m[0, 0], masques[0, 2]) and abs(float(n) - 0.9) < 1e-6
    m, n = sam2.choisir_le_masque(masques, notes, dict(active=False))
    assert torch.equal(m[0, 0], masques[0, 0]) and float(n) == 0.5


@pytest.mark.skipif(not POIDS.is_file(), reason="poids SAM 2.1 « base_plus » absents")
def test_vrai_reseau_un_rectangle_uni_sur_fond_uni():
    fils = torch.get_num_threads()
    torch.set_num_threads(min(4, fils))
    try:
        d = sam2.charger("base_plus", appareil="cpu")
        assert d.compte["utilises"] == len(d.reseau.state_dict()) and d.compte["laisses"] > 0
        rgb = np.full((240, 320, 3), (200, 200, 200), np.uint8)
        x0, y0, x1, y1 = 90, 60, 230, 170
        rgb[y0:y1, x0:x1] = (40, 70, 160)
        r = sam2.decouper_les_boites(d, rgb, [[x0, y0, x1, y1]])[0]
    finally:
        torch.set_num_threads(fils)
    vrai = np.zeros((240, 320), bool)
    vrai[y0:y1, x0:x1] = True
    masque = r["masque"]
    assert masque.shape == (240, 320)
    assert (masque & vrai).sum() / vrai.sum() > 0.9, "le masque ne recouvre pas le rectangle"
    assert (masque & vrai).sum() / (masque | vrai).sum() > 0.85, "le masque déborde du rectangle"
    assert r["note"] > 0.8
