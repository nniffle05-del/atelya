"""Une lampe à poser va SUR son meuble, et un voisin se décale de quelques centimètres plutôt que de voir un meuble rétréci ou
retiré (moteur/ranger_meubles.py, moteur/collisions.py, 29/11/2026 : la table de chevet d'app-004 perdue pour 1,7 cm)."""
import math

from moteur import collisions as co
from moteur import ranger_meubles as rm
from tests.test_collisions import logement, meuble, par_id


def chambre(lit_fixe: bool = False, manque: float = 0.045) -> list[dict]:
    """Un lit contre le mur sud, à `manque` près de laisser 43 cm (un chevet de 40 et ses jeux) entre lui et le mur est ; un chevet
    et sa lampe dans cet intervalle ; un second chevet de l'autre côté, avec 30 cm de libre."""
    bord_du_lit = 5.0 - 0.43 + manque
    lit = meuble("lit", "lit", [bord_du_lit - 0.8, 1.05], 90.0, [1.6, 2.05, 1.0])
    if lit_fixe:
        lit.update(statut="mesure", source="relevé à la main")
    return [lit,
            meuble("chevet_est", "table_de_chevet", [4.78, 0.23], 90.0, [0.4, 0.4, 0.55], source="repérage par lecture des photos (1 photo(s))"),
            meuble("lampe_est", "lampe", [4.85, 0.3], 90.0, [0.3, 0.3, 0.5], source="repérage par lecture des photos (1 photo(s))"),
            meuble("chevet_ouest", "table_de_chevet", [bord_du_lit - 1.6 - 0.55, 0.23], 90.0, [0.45, 0.4, 0.55],
                   source="repérage par lecture des photos (2 photo(s))")]


def sur_le_plateau(lampe: dict, chevet: dict) -> bool:
    x, y = rm._dans_le_repere(lampe["position"], chevet)
    return (abs(x) <= (chevet["dimensions"][0] - lampe["dimensions"][0]) / 2 + 1e-6
            and abs(y) <= (chevet["dimensions"][1] - lampe["dimensions"][1]) / 2 + 1e-6
            and abs(float(lampe["altitude"]) - float(chevet["dimensions"][2])) < 1e-6)


def test_une_lampe_a_poser_va_sur_le_meuble_pres_duquel_elle_est_vue():
    meubles = chambre()
    ranges, actions = rm.ranger(meubles, logement(meubles))
    m = {x["id"]: x for x in ranges}
    assert sur_le_plateau(m["lampe_est"], m["chevet_est"])
    assert [(a["id"], a["action"]) for a in actions if a["id"] == "lampe_est"] == [("lampe_est", "posé sur son meuble")]
    # loin de tout meuble (plus de 30 cm), elle reste où elle est
    seule = [meuble("lampe", "lampe", [2.5, 3.0], 0.0, [0.3, 0.3, 0.5]), meuble("commode", "commode", [0.3, 2.0], 0.0, [0.9, 0.45, 0.85])]
    assert float(rm.ranger(seule, logement(seule))[0][0].get("altitude") or 0.0) == 0.0
    # jamais sur une armoire (plus de 1,25 m de haut)
    armoire = [meuble("lampe", "lampe", [0.5, 2.0], 0.0, [0.3, 0.3, 0.5]), meuble("armoire", "armoire", [0.33, 2.0], 0.0, [1.0, 0.6, 2.0])]
    assert all(not rm.pose(x) for x in rm.ranger(armoire, logement(armoire))[0])


def test_le_lit_se_decale_de_quelques_centimetres_pour_laisser_sa_place_au_chevet():
    meubles = chambre()
    ranges, _ = rm.ranger(meubles, logement(meubles))
    lg, actions = co.reparer(logement(ranges))
    m = par_id(lg)
    assert co.mesurer(lg) == []
    assert set(m) == {"lit", "chevet_est", "lampe_est", "chevet_ouest"}  # rien n'est retiré
    assert m["chevet_est"]["dimensions"][0] == 0.4  # … ni rétréci
    recul = math.dist(m["lit"]["position"], meubles[0]["position"])
    assert 0.03 < recul <= co.POUSSE_MAX
    assert sur_le_plateau(m["lampe_est"], m["chevet_est"])  # la lampe a suivi son chevet
    assert any(a["id"] == "lit" and "pour faire place" in a["raison"] for a in actions)


def test_un_lit_place_par_quelqu_un_ne_bouge_pas_le_chevet_retrecit_avec_sa_lampe():
    meubles = chambre(lit_fixe=True)
    ranges, _ = rm.ranger(meubles, logement(meubles))
    lg, _ = co.reparer(logement(ranges))
    m = par_id(lg)
    assert co.mesurer(lg) == []
    assert m["lit"]["position"] == meubles[0]["position"]
    assert "chevet_est" in m and m["chevet_est"]["dimensions"][0] < 0.4
    assert sur_le_plateau(m["lampe_est"], m["chevet_est"])


def test_un_manque_trop_grand_ne_deplace_pas_le_voisin():
    meubles = chambre(manque=0.25)  # il manquerait 25 cm : le lit ne part pas, le chevet rétrécit ou cherche une autre place
    ranges, _ = rm.ranger(meubles, logement(meubles))
    lg, actions = co.reparer(logement(ranges))
    assert co.mesurer(lg) == []
    assert not any(a["id"] == "lit" and "pour faire place" in a["raison"] for a in actions)
