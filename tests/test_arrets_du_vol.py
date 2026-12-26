"""La caméra s'arrête au cœur d'une pièce même quand le chemin n'y fait qu'un virage, et ne frôle plus le bord des portes (26/12/2026).

Vu sur app-004 : la porte de la chambre remise dans son vrai sens, le chemin ne tournait plus que de 117° au cœur du séjour (la limite
d'un arrêt était à 120°) ; la caméra n'entrait plus dans la pièce principale et coupait le virage au ras du montant de la porte."""
import dataclasses

import numpy as np
import pytest

from moteur import promeneur as pm
from moteur import realisateur as rz
from moteur.cinema import controle, planificateur, trajectoire
from moteur.cinema.navigation import Carte
from moteur.cinema.reglages import MARGE_M, MONTANT_M


def _logement(charniere="debut", ouvre_vers="droite"):
    # une entrée à l'ouest, un séjour au nord-est, une chambre au sud-est ; la porte de la chambre est au bout ouest du séjour
    murs = [{"id": "Ms", "debut": [0, 0], "fin": [8, 0], "epaisseur": 0.2}, {"id": "Mn", "debut": [0, 6], "fin": [8, 6], "epaisseur": 0.2},
            {"id": "Mo", "debut": [0, 0], "fin": [0, 6], "epaisseur": 0.2}, {"id": "Me", "debut": [8, 0], "fin": [8, 6], "epaisseur": 0.2},
            {"id": "M1", "debut": [2, 0], "fin": [2, 6], "epaisseur": 0.1}, {"id": "M2", "debut": [2, 3], "fin": [8, 3], "epaisseur": 0.1}]
    ouvertures = [{"id": "Pal", "type": "porte", "mur": "Mo", "position": 4.0, "largeur": 0.9, "hauteur": 2.0},
                  {"id": "Psej", "type": "porte", "mur": "M1", "position": 4.2, "largeur": 0.9, "hauteur": 2.0,
                   "sens": {"charniere": "debut", "ouvre_vers": "gauche"}},
                  {"id": "Pch", "type": "porte", "mur": "M2", "position": 0.3, "largeur": 0.8, "hauteur": 2.0,
                   "sens": {"charniere": charniere, "ouvre_vers": ouvre_vers}},
                  {"id": "Fsej", "type": "fenetre", "mur": "Me", "position": 3.8, "largeur": 1.4, "hauteur": 1.4, "allege": 0.9},
                  {"id": "Fch", "type": "fenetre", "mur": "Me", "position": 0.8, "largeur": 1.4, "hauteur": 1.4, "allege": 0.9}]
    pieces = [{"id": "entree_1", "contour": [[0, 0], [2, 0], [2, 6], [0, 6]]},
              {"id": "sejour_1", "contour": [[2, 3], [8, 3], [8, 6], [2, 6]]},
              {"id": "chambre_1", "contour": [[2, 0], [8, 0], [8, 3], [2, 3]]}]
    return {"murs": murs, "ouvertures": ouvertures, "pieces": pieces, "meubles": [], "hauteur_sous_plafond": 2.5}


def test_un_virage_au_coeur_du_sejour_est_aussi_essaye_avec_un_arret():
    """Le même ordre de visite est proposé deux fois : en passant, et en s'arrêtant au cœur du séjour ; le contrôleur choisira."""
    plans = [p for p in planificateur.planifier(_logement(), rz.savoir_faire()) if p.ordre == ["sejour_1", "chambre_1"]]
    assert [[pv["piece"] for pv in p.pivots] for p in plans] == [[], ["sejour_1"]]
    arret = plans[1].pivots[0]
    assert plans[0].chemin == plans[1].chemin and arret["duree_s"] >= planificateur.PANORAMIQUE_MIN_S
    coeur = next(e for e in plans[1].etapes if e["piece"] == "sejour_1")
    assert arret["xy"] == coeur["xy"] and arret["cap"] == coeur["cap"]


@pytest.mark.parametrize("sens", [("debut", "droite"), ("fin", "gauche")])
def test_le_sejour_est_montre_quel_que_soit_le_sens_de_la_porte_d_a_cote(sens):
    """Avant : 92 des deux façons (une porte frôlée, le nez sur un mur), et jamais d'arrêt dans le séjour. Après : 100 ; 95,7 avec les
    réglages de caméra du PC (rythme égal, battants vus de plus près), qui donnaient 89,9 avant."""
    log = _logement(*sens)
    vol = pm.vol(log)
    c = controle.controler(log, vol)
    assert c["note"] >= 95 and "frole" not in c["resume"], c["defauts"]
    assert "sejour_1" in next(q["panoramiques"] for q in vol["candidats"] if q["retenu"])


def test_le_meilleur_vol_est_essaye_avec_les_deux_courbes(monkeypatch):
    """Au large des montants (défaut), puis au plus court : le film garde la mieux notée des deux."""
    essayes, construire = [], pm._construire
    monkeypatch.setattr(pm, "_construire", lambda lg, plan, *a: essayes.append(plan) or construire(lg, plan, *a))
    c = pm.vol(_logement())["candidats"]
    assert len(c) == len(essayes) and [p.montant_m for p in essayes[-2:]] == [MONTANT_M, MARGE_M]
    premier = max(range(len(c) - 1), key=lambda i: c[i]["note"])
    assert (essayes[-1].ordre, len(essayes[-1].pivots)) == (essayes[premier].ordre, len(essayes[premier].pivots))
    assert sum(q["retenu"] for q in c) == 1


def test_la_courbe_ne_se_colle_plus_au_montant_de_la_porte():
    """Un chemin en V qui franchit une porte de 80 cm : le lissage le tire vers le montant du côté du virage, mais il en reste à une
    vingtaine de centimètres et plus, comme le chemin d'avant lissage."""
    log = _logement()
    carte = Carte(log, [{"id": "Pch", "sans_battant": True}])
    porte = np.array([2.7, 3.0])
    chemin = np.concatenate([np.linspace([4.6, 4.6], porte + [0.0, 0.3], 30), np.linspace(porte + [0.0, 0.2], porte - [0.0, 0.3], 6),
                             np.linspace(porte - [0.0, 0.4], [5.2, 1.4], 30)])

    def au_plus_pres(courbe):
        return min(carte.distance[carte.case(q)] for q in courbe)
    lisse = trajectoire.lisser_vol(chemin, carte)
    assert au_plus_pres(lisse) >= MARGE_M + 0.03
    serree = trajectoire.lisser_vol(chemin, carte, montant_m=MARGE_M)  # (l'autre courbe essayée par promeneur.vol, celle d'avant)
    assert MARGE_M * 0.9 <= au_plus_pres(serree) < au_plus_pres(lisse)
    # elle reste une courbe : aucun virage sec d'un point au suivant (tous les 10 cm)
    pas = np.diff(lisse, axis=0)
    caps = np.degrees(np.unwrap(np.arctan2(pas[:, 1], pas[:, 0])))
    assert np.abs(np.diff(caps)).max() < 30


def test_un_passage_etroit_se_franchit_toujours():
    """Dans une porte de 60 cm, il n'y a pas 27 cm de chaque côté partout : la courbe garde ce que le chemin avait."""
    log = _logement()
    log["ouvertures"][2] |= {"position": 0.4, "largeur": 0.6}
    carte = Carte(log, [{"id": "Pch", "sans_battant": True}])
    porte = np.array([2.7, 3.0])
    chemin = np.concatenate([np.linspace([4.2, 4.6], porte + [0.0, 0.3], 26), np.linspace(porte + [0.0, 0.2], porte - [0.0, 0.3], 6),
                             np.linspace(porte - [0.0, 0.4], [4.8, 1.4], 26)])
    lisse = trajectoire.lisser_vol(chemin, carte)
    assert min(carte.distance[carte.case(q)] for q in lisse) >= MARGE_M * 0.9


def test_un_demi_tour_que_personne_n_a_voulu_ne_plante_plus():
    """fr-025 (26/12/2026) : un chemin qui revient sur ses pas, sans la place d'une boucle, et aucun arrêt voulu dans tout le film."""
    log = _logement()
    s = rz.savoir_faire()
    plan = planificateur.planifier(log, s)[0]
    aller = plan.carte.chemin(plan.chemin[0], plan.carte.case((1.0, 0.5)))
    demi_tour = dataclasses.replace(plan, chemin=aller + aller[::-1][1:] + plan.chemin[1:], pivots=[])
    vol = pm._construire(log, demi_tour, s, (1920, 1080), None)
    assert vol["duree_s"] > 5 and len(vol["trajet"]["points"]) > 10
