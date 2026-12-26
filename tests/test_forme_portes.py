"""La forme d'une porte d'après son dessin (moteur/forme_portes.py) : des pièces fermées, du relief, sans Blender."""
import pytest

from moteur import forme_portes as fp

L, H = 0.82, 2.03


def panneau(debut, fin, bas, haut, genre="creux", **plus):
    return {"debut": debut, "fin": fin, "bas": bas, "haut": haut, "genre": genre, **plus}


BATTANTS = {
    "plat": {},
    "deux panneaux": {"panneaux": [panneau(.15, .85, .08, .42), panneau(.15, .85, .52, .93)]},
    "trois panneaux": {"panneaux": [panneau(.14, .86, .05, .34), panneau(.14, .86, .38, .48), panneau(.14, .86, .52, .94)]},
    "quatre panneaux anciens": {"panneaux": [panneau(a, b, c, d, "plate_bande") for a, b in ((.13, .46), (.54, .87))
                                             for c, d in ((.08, .42), (.52, .93))]},
    "grand cadre": {"panneaux": [panneau(.13, .87, .08, .42, "grand_cadre"), panneau(.13, .87, .52, .93, "grand_cadre")]},
    "baguette": {"panneaux": [panneau(.15, .85, .08, .93, "baguette")]},
    "moulures larges": {"panneaux": [panneau(.13, .87, .05, .30, "grand_cadre", moulure=.09), panneau(.13, .87, .36, .50, "plate_bande", moulure=.04),
                                     panneau(.13, .87, .56, .94, "creux", moulure=.05)]},
    "moulure fine": {"panneaux": [panneau(.13, .87, .08, .42, "grand_cadre", moulure=.02), panneau(.13, .87, .52, .93, "vitre", moulure=.03)]},
    "vitrée à petits bois": {"panneaux": [panneau(.13, .87, .08, .36), panneau(.13, .87, .42, .94, "vitre", montants=[(.48, .52)],
                                                                             traverses=[(.58, .60), (.76, .78)])]},
    "cintrée": {"panneaux": [panneau(.13, .87, .42, .94, cintre=.08)]},
    "plein cintre dépoli": {"panneaux": [panneau(.13, .87, .42, .94, "vitre_depolie", cintre=.5)]},
    "rainures debout": {"debout": (.1, .2, .3, .4, .5, .6, .7, .8, .9)},
    "rainures couchées": {"couchees": (.2, .4, .6, .8)},
}


@pytest.mark.parametrize("nom", BATTANTS)
def test_un_battant_est_ferme_et_plein(nom):
    """Chaque arête sert à deux faces (pas de fente par où passerait la lumière) et les faces regardent dehors (volume positif)."""
    dessin = BATTANTS[nom]
    formes = fp.battant(dessin.get("panneaux", []), L, H, dessin.get("debout", ()), dessin.get("couchees", ()))
    for quoi, faces in formes.items():
        if not faces:
            continue
        points, suites, _ = fp.coudre(faces)
        assert fp.aretes_ouvertes(suites) == 0, quoi
        assert fp.volume(points, suites) > 0, quoi
        assert all(-1e-9 <= u <= L + 1e-9 and -1e-9 <= v <= H + 1e-9 for u, v, _ in points), quoi
    plein = L * H * fp.EPAISSEUR
    points, suites, _ = fp.coudre(formes["battant"])
    assert 0.3 * plein < fp.volume(points, suites) <= plein * 1.03  # (une moulure « grand cadre » dépasse un peu)


def test_une_vitre_remplace_la_matiere_et_ses_petits_bois_la_coupent():
    dessin = BATTANTS["vitrée à petits bois"]["panneaux"]
    formes = fp.battant(dessin, L, H)
    assert formes["vitre"] and not formes["vitre_depolie"]
    points, suites, _ = fp.coudre(formes["vitre"])
    assert len(suites) == 6 * 6  # six carreaux (deux colonnes, trois rangs), chacun une petite plaque fermée
    assert {round(w, 4) for _, _, w in points} == {-0.0025, 0.0025}


def test_une_moulure_a_la_largeur_lue_et_son_relief_suit():
    """Lue plus large sur la photo : la même en plus grand, relief compris, sans jamais percer un battant de 4 cm."""
    def etendue(genre, moulure=0.0):
        p = fp._profil(genre, .60, .80, moulure)
        return round(p[-1][0], 4), round(max(h for _, h in p), 4), round(min(h for _, h in p), 4)

    assert etendue("grand_cadre") == (.04, .011, -.0105)
    assert etendue("grand_cadre", .055) == (.055, round(.011 * .055 / .04, 4), -.0135)
    assert etendue("grand_cadre", .09) == (.09, fp.SAILLIE_MAX, -fp.CREUX_MAX)
    assert etendue("grand_cadre", .02) == (.02, .0055, -.0053)
    assert etendue("creux", .03)[0] == pytest.approx(.03) and etendue("creux", .03)[2] == -fp.CREUX_MAX
    pente = [d for d, _ in fp._profil("plate_bande", .60, .80, .027)]  # la moulure double, la pente du panneau garde sa largeur
    assert pente[-1] - .027 == pytest.approx(fp.PROFILS["plate_bande"][-1][0] - .0135)
    assert etendue("grand_cadre", .5)[0] == pytest.approx(.16)  # (une lecture absurde est tenue)
    assert fp._profil("grand_cadre", .10, .80, .09)[-1][0] == pytest.approx(.042)  # un panneau étroit serre sa moulure
    vitre = panneau(.13, .87, .42, .94, "vitre", moulure=.05)
    assert [p["moulure"] for p in fp.panneaux_en_metres([vitre], L, H)] == [pytest.approx(.05 * L)]
    assert {p["moulure"] for p in fp.panneaux_en_metres([{**vitre, "montants": [(.48, .52)]}], L, H)} == {0.0}  # (petits bois : fine)


def test_les_panneaux_trop_petits_et_les_bords_sont_tenus():
    """Une lecture à 2 % près ne casse rien : un panneau de quelques centimètres est laissé, aucun ne touche le bord."""
    garde = fp.panneaux_en_metres([panneau(0.0, 1.0, 0.0, .4), panneau(.5, .52, .5, .9)], L, H)
    assert len(garde) == 1
    assert garde[0]["u0"] == fp.BORD_MIN and garde[0]["u1"] == L - fp.BORD_MIN and garde[0]["v0"] == fp.BORD_MIN


@pytest.mark.parametrize("genre", ["bequille", "bequille_plaque", "bouton_rond", "bouton_ovale", "barre", "cuvette"])
def test_une_poignee_est_fermee_et_posee_sur_le_battant(genre):
    points, suites, _ = fp.coudre(fp.poignee(genre))
    assert fp.aretes_ouvertes(suites) == 0 and fp.volume(points, suites) > 0
    assert min(w for _, _, w in points) == pytest.approx(0.0)  # elle part de la face du battant
    assert max(w for _, _, w in points) < 0.08
    if genre.startswith("bequille"):  # la béquille file vers les gonds (u négatif), à hauteur de son axe
        assert min(u for u, _, _ in points) < -0.10 and max(u for u, _, _ in points) < 0.03


def test_la_serrure_et_le_judas():
    for faces in (fp.serrure(), fp.judas()):
        points, suites, _ = fp.coudre(faces)
        assert fp.aretes_ouvertes(suites) == 0 and fp.volume(points, suites) > 0
        assert max(w for _, _, w in points) < 0.015
    assert fp.poignee("aucune") == []


@pytest.mark.parametrize("genre", fp.HAUTEUR_DES_POIGNEES)
def test_une_serrure_ne_touche_ni_la_poignee_ni_une_autre_serrure(genre):
    """Leurs hauteurs sont lues à un ou deux centimètres près : elles sont poussées juste ce qu'il faut, chacune de son côté."""
    axe, faces = 1.0, fp.poignee(genre)
    dessous, dessus = (-min(v for f in faces for _, v, _ in f), max(v for f in faces for _, v, _ in f)) if faces else (0.0, 0.0)
    rayon = max(u for f in fp.serrure() for u, _, _ in f)
    for lues in ([0.99], [0.95, 0.94], [1.02, 1.05, 0.97], [0.6, 1.6]):
        posees = fp.a_l_ecart(genre, axe, lues)
        assert sum(s > axe for s in posees) == sum(s > axe for s in lues)
        pieces = sorted([(axe - dessous, axe + dessus)] * bool(faces) + [(s - rayon, s + rayon) for s in posees])
        assert all(b[0] - a[1] > 0.003 for a, b in zip(pieces, pieces[1:]))
    assert fp.a_l_ecart(genre, axe, [0.6, 1.6]) == [0.6, 1.6]  # loin l'une de l'autre : rien ne bouge


@pytest.mark.parametrize("genre", ["plat", "moulure"])
def test_un_encadrement_est_ferme_et_suit_ses_largeurs(genre):
    points, suites, _ = fp.coudre(fp.chambranle(genre, (0.0, 0.86), 2.05, 0.0, (0.09, 0.05, 0.08)))
    assert fp.aretes_ouvertes(suites) == 0 and fp.volume(points, suites) > 0
    us, vs, ws = zip(*points)
    assert (min(us), max(us)) == pytest.approx((-0.09, 0.91)) and (min(vs), max(vs)) == pytest.approx((0.0, 2.13))
    assert min(ws) == 0.0 and 0.015 < max(ws) < 0.03


def test_poser_garde_les_faces_tournees_vers_dehors():
    """Quel que soit le sens du mur et le côté des gonds, la forme posée dans le logement reste pleine (volume positif)."""
    faces = fp.battant(BATTANTS["deux panneaux"]["panneaux"], L, H)["battant"]
    for du in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.6, 0.8)):
        for signe in (1, -1):
            dw = (-du[1] * signe, du[0] * signe)
            points, suites, _ = fp.coudre(fp.poser(faces, (3.0, 2.0, 0.01), du, dw))
            assert fp.aretes_ouvertes(suites) == 0 and fp.volume(points, suites) > 0
            assert min(z for _, _, z in points) == pytest.approx(0.01)


def test_une_piece_dit_ses_matieres_face_par_face():
    faces = fp.battant([], L, H)["battant"]
    p = fp.piece("O1__battant", "O1", faces, ["porte#ffffff", "porte#203040"])
    assert len(p["matieres"]) == len(p["faces"]) and set(p["matieres"]) == {0, 1}
    seule = fp.piece("O1__battant", "O1", [f for f, _ in faces], ["porte#ffffff"])
    assert "matieres" not in seule and seule["element"] == "O1"
