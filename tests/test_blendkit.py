"""Les meubles BlenderKit dans l'atelier : remettre debout, à une taille de meuble, garder la trace, statistiques coupées."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils" / "atelier"))
import blendkit_avant as A  # noqa: E402
import blendkit_mots as M  # noqa: E402
import blendkit_regles as R  # noqa: E402


def lampe(a_l_envers):
    """Un socle de plafond, un fil droit (des points aux deux bouts seulement) et un abat-jour rond."""
    pts = [(0.05, 0.9), (0.05, 0.88)] * 5 + [(0.005, 0.88), (0.005, 0.35)] + [(0.35, 0.05 + k * 0.01) for k in range(25)]
    return [(r, 0.9 - z if a_l_envers else z) for r, z in pts]


def test_une_suspension_a_l_envers_se_voit():
    assert R.tete_en_bas(lampe(True)) and not R.tete_en_bas(lampe(False))


def test_un_abat_jour_seul_ne_se_retourne_pas():
    assert not R.tete_en_bas([(0.2 + k * 0.005, k * 0.01) for k in range(30)])


def test_une_taille_de_meuble_ne_bouge_pas():
    assert R.largeur_corrigee("canape", (1.6, 0.7, 0.88), 1.65) is None
    assert R.largeur_corrigee("tapis", (3.0, 2.0, 0.01)) is None
    assert R.largeur_corrigee("table_de_chevet", (1.2, 0.4, 0.34), 0.5) is None  # un meuble TV pris comme chevet


def test_des_centimetres_lus_comme_des_metres():
    assert abs(R.largeur_corrigee("canape", (180.0, 90.0, 80.0), 1.65) - 1.8) < 1e-6
    assert abs(R.largeur_corrigee("chaise", (0.0045, 0.005, 0.009), 0.5) - 0.45) < 1e-6


def test_un_miroir_a_plat_est_releve_un_tapis_non():
    assert R.debout("miroir", (0.8, 1.1, 0.02)) == 90
    assert R.debout("tapis", (1.5, 0.8, 0.01)) == 0
    assert R.debout("canape", (1.6, 0.7, 0.88)) == 0


def test_la_trace_dit_l_auteur_la_page_et_la_licence():
    f = R.fiche_du_logement({"assetBaseId": "abc", "id": "v1", "name": "Milano sofa", "license": "royalty_free",
                             "author": {"fullName": "Quelqu'un"}}, "x/y.blend", "canape", "2026-12-21 14:00")
    assert (f["id"], f["auteur"], f["licence"], f["remplace"]) == ("bk-abc", "Quelqu'un", "Royalty Free", [])
    assert f["page"].endswith("/abc/")


def test_les_mots_de_la_recherche():
    assert R.mots_blendkit("blue fabric sofa", "sofa") == "blue sofa"
    assert R.mots_blendkit("white scandinavian chair", "chair") == "white dining chair"
    assert R.mots_blendkit("bed", "bed") == "bed"


def test_les_statistiques_sont_coupees_avant_l_ouverture(tmp_path):
    d = tmp_path / "blendkit_client" / "bin" / "v1.2.3"
    d.mkdir(parents=True)
    (d / "bk_client-settings.json").write_text(json.dumps({"versions": {"1.2.3": {"shared": {"usage_data_opt_out": False, "server": "s"}}}}))
    assert A.couper(tmp_path) == 1 and A.couper(tmp_path) == 0
    s = json.loads((d / "bk_client-settings.json").read_text())["versions"]["1.2.3"]["shared"]
    assert s == {"usage_data_opt_out": True, "server": "s"}


def test_les_mots_de_nt_partent_en_anglais():
    for fr, en in {"chaise blanche bois": "white wooden chair", "Canapés bleus en velours": "blue velvet sofa", "table basse ronde en bois":
                   "round wooden coffee table", "chaise de bureau noire": "black office chair", "canapé d’angle gris foncé": "dark grey corner sofa",
                   "télé murale": "wall mounted tv", "canapé chesterfield marron": "brown chesterfield sofa", "bois": "wood"}.items():
        assert M.en_anglais(fr) == en


def test_des_mots_anglais_ou_inconnus_ne_changent_pas():
    for t in ("table lamp", "white dining chair", "tv wall mounted", "double bed", "zorglub", ""):
        assert M.en_anglais(t) == t


def test_la_sorte_vient_des_mots():
    assert [M.sorte_des_mots(t) for t in ("white wooden chair", "round coffee table", "tv", "table lamps", "wood tv stand", "blue vase")] == [
        "chaise", "table_basse", "television", "lampe", "meuble_tv", None]


def test_les_mots_proposes_viennent_de_la_lecture_des_photos():
    dit = lambda c, *t: M.en_anglais(M.phrase(*M.precisions(c, [{"dit": x} for x in t])))  # noqa: E731
    assert dit("chaise", "blanche, scandinave, pieds bois clair") == "white dining chair"
    assert dit("table", "ronde, bois, pieds métal noirs", "ronde, celle du séjour") == "round dining table"
    assert dit("suspension", None, "rotin", "dans la chambre") == "rattan pendant light"
    assert dit("lit", "double, bois clair, à tiroirs") == "light wood storage bed"
    assert dit("rangement", "meuble vasque bleu marine, à tiroirs") == "navy blue bathroom vanity"


def test_ce_qui_n_est_pas_sur_n_est_pas_dit():
    assert M.phrase(*M.precisions("fauteuil", [{"dit": "assise rouge, tête de lit beige"}])) == "fauteuil"
    gris, blanc, bleu = ([{"couleur": c, "part": 0.9}] for c in ([0.6, 0.59, 0.58], [0.8, 0.79, 0.78], [0.1, 0.2, 0.5]))
    assert [M.couleur_mesuree(c) for c in (gris, blanc, bleu, [{"couleur": [0.65, 0.55, 0.45], "part": 0.9}], None)] == [None, "blanc", "bleu", None, None]
    assert M.phrase(*M.precisions("table_de_chevet", [{"dit": None, "couleurs": blanc}])) == "table de chevet blanche"
    assert M.phrase(*M.precisions("lit", [{"dit": None, "couleurs": blanc}])) == "lit"  # (le linge, pas le lit)


def test_moins_de_mots_le_moins_sur_d_abord():
    mots, suite = "white scandinavian dining chair wooden legs", []
    while mots:
        suite.append(mots)
        mots = M.moins_de_mots(mots)
    assert suite[1:] == ["white scandinavian dining chair", "white dining chair", "dining chair"]


def test_salle_de_bains_et_mots_inconnus():
    for fr, en in (("douche complète", "shower cabin"), ("douche complet vitre baignoire", "glass shower cabin bathtub"), ("vasque", "washbasin"),
                   ("sèche-serviettes", "towel radiator"), ("armoir blanche", "white wardrobe"), ("lit sans tete", "bed"), ("îlot de cuisine", "kitchen island")):
        assert (M.en_anglais(fr), M.non_traduits(fr)) == (en, [])
    assert M.non_traduits("fauteuil zorglub") == ["zorglub"] and M.non_traduits("lounge chair") == []


def test_le_rayon_ou_chercher():
    assert [M.rayon(t) for t in ("black shower cabin", "white nightstand", "rattan pendant light", "shower", "zorglub red")] \
        == ["shower", "interior", "lighting", None, None]
