"""Les mots de la lecture (matière, style) choisissent parmi les modèles du catalogue (2/12/2026)."""
from moteur import meubles_ressemblants as mr


def test_mots_anglais():
    assert mr.mots_anglais(["fauteuil marron, cuir, club"]) == [("leather",), ("club",)]
    assert mr.mots_anglais(["tête de lit capitonnée"]) == [("tufted", "chesterfield", "button")]
    assert mr.mots_anglais(["linge blanc"]) == []  # « lin » : le mot exact seulement
    assert mr.mots_anglais(["rideaux de lin"]) == [("linen",)]
    assert mr.mots_anglais(["chaise rouge, médaillon"]) == []


def test_avec_les_mots():
    modeles = [{"name": "Tufted Velvet Sofa"}, {"name": "Leather Club Chair"}, {"name": "Modern Sofa"}]
    assert [m["name"] for m in mr.avec_les_mots(modeles, [("leather",)])] == ["Leather Club Chair"]
    assert mr.avec_les_mots(modeles, [("rattan",)]) is modeles  # aucun modèle ne porte le mot : rien ne change
    assert [m["name"] for m in mr.avec_les_mots(modeles, [("tufted",), ("rattan",)])] == ["Tufted Velvet Sofa"]


def test_ce_qui_se_remarque_et_n_est_pas_dit():
    assert mr.mots_absents([]) == []  # pas de description : on ne sait rien
    absents = mr.mots_absents(["lit double, blanc, tête de lit haute en panneau blanc"])
    assert "tufted" in absents and "rattan" in absents
    assert "tufted" not in mr.mots_absents(["tête de lit capitonnée"])
    assert "rattan" not in mr.mots_absents(["fauteuil en rotin"])
    modeles = [{"name": "Tufted Upholstered Bed"}, {"name": "Panel Bed"}, {"name": "Hurricane Lamp"}]
    assert [m["name"] for m in mr.sans_les_mots(modeles, ["tufted", "cane"])] == ["Panel Bed", "Hurricane Lamp"]
    seuls = [{"name": "Tufted Bed"}]
    assert mr.sans_les_mots(seuls, ["tufted"]) is seuls  # rien d'autre : on garde


def test_un_mot_qu_aucun_modele_ne_porte():
    """Le banc « à lattes » : aucun banc du catalogue n'en a ; le mot est repéré pour que le banc soit dessiné (3/12/2026)."""
    from moteur import meubles_ressemblants as mr

    modeles = [{"name": "Upholstered Bench, Blue"}, {"name": "Wooden Entryway Bench"}]
    mots = mr.mots_anglais(["bois, à lattes"])
    assert ("slat", "slatted") in mots
    assert mr.mots_sans_modele(modeles, mots) == [("slat", "slatted")]
    assert mr.mots_sans_modele(modeles, [("wood", "wooden")]) == []


def test_la_couleur_n_est_pas_celle_des_pieds():
    from moteur import lecture_photos as lp

    f = lp.fiche_depuis_notes("1 chaise brun, cuir, dossier haut, pieds bois clair ; 2 table rectangulaire, plateau bois, pieds métal")
    assert f["objets"]["1"]["couleur"] == "brun" and "pieds bois clair" in f["objets"]["1"]["note"]
    assert f["objets"]["2"]["couleur"] == "bois"


def test_une_chaise_sans_garniture_n_est_pas_rembourree():
    # (3/12/2026) app-004 : « chaise blanche, scandinave, pieds bois clair » recevait une chaise tapissée de tissu gris
    assert "upholstered" in mr.mots_absents(["chaise blanche, scandinave, pieds bois clair"], "chaise")
    assert "upholstered" not in mr.mots_absents(["chaise brun, cuir, dossier haut"], "chaise")
    assert "upholstered" not in mr.mots_absents(["chaise rouge, médaillon, assise rayée"], "chaise")
    assert "upholstered" not in mr.mots_absents(["canape bleu, accoudoirs ronds"], "canape")  # un canapé : pas cette règle
    assert "upholstered" not in mr.mots_absents(["chaise blanche"])  # sorte inconnue : comme avant


def test_les_garnitures_que_le_catalogue_nomme_autrement():
    absents = mr.mots_absents(["chaise blanche, scandinave, pieds bois clair"], "chaise")
    titres = [{"name": "Rivet Ricky Mid-Century Modern Set of 2 Kitchen Dining Room Table Chairs, Felt Grey"},
              {"name": "Rivet Ray Mid-Century Modern Kitchen Dining Room Chairs, Charcoal Faux Leather"},
              {"name": "Stone & Beam Mid-Century Wishbone Dining Chair, White / Natural"}]
    assert [e["name"] for e in mr.sans_les_mots(titres, absents)] == [titres[2]["name"]]


def test_scandinave_n_est_pas_mid_century():
    # (3/12/2026) « scandinave » ne doit pas choisir les « Mid-Century » du catalogue (chaises tapissées pour la plupart)
    mots = mr.mots_anglais(["chaise blanche, scandinave, pieds bois clair"])
    assert all("mid-century" not in groupe for groupe in mots)
