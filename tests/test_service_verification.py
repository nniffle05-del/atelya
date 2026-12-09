"""L'écran de vérification enchaîné, côté Atelya (moteur/service_verification.py) : le plan, puis les photos.
Le calage des photos est remplacé par un faux : ces tests ne chargent aucun réseau."""
import json
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest

from moteur import service_verification as sv
from moteur.images import ecrire_image

LOGEMENT = {"schema": "logement/0.1", "projet_id": "essai", "murs": [{"id": "m1", "debut": [0, 0], "fin": [4, 0], "epaisseur": 0.2}],
            "pieces": [{"id": "chambre_1", "nom": "Chambre 2"}, {"id": "chambre_2", "nom": "Chambre 3"}, {"id": "sejour_1", "nom": "Séjour"}]}


def _dossiers(tmp_path, n=3):
    lecture, photos = tmp_path / "lecture", tmp_path / "photos"
    lecture.mkdir(); photos.mkdir()
    (lecture / "verification.json").write_text(json.dumps({"schema": "verification/0.1", "calage": {"px_par_m": 100, "origine_px": [0, 0]},
                                                           "logement": LOGEMENT, "doutes": [{"element": "m1", "raison": "mur douteux"}]}), encoding="utf-8")
    ecrire_image(lecture / "plan.png", np.full((50, 80, 3), 255, np.uint8))
    for i in range(1, n + 1):
        ecrire_image(photos / f"photo-0{i}.jpg", np.full((60, 90, 3), 60 * i, np.uint8))
    return lecture, photos


def _faux_calage(photos, journal_des_appels):
    """Comme le vrai : sûr de la photo 1 ; hésite pour les autres tant qu'aucun endroit n'est pointé pour elles."""
    def ranger(logement, journal):
        fichier = photos / sv.PIECES_DES_PHOTOS
        lu = json.loads(fichier.read_text(encoding="utf-8")) if fichier.is_file() else {}
        endroits, confirmees = lu.get("endroits", {}), lu.get("confirmees", [])
        journal_des_appels.append({"logement": logement, "endroits": dict(endroits), "confirmees": list(confirmees)})
        noms = sorted(p.stem for p in photos.glob("*.jpg"))
        cam = {"x": 1.0, "y": 2.0, "cap": 90.0}
        sures = [n for n in noms if n == "photo-01" or n in endroits or n in confirmees]
        for n in noms:
            journal(f"  {n} : mesurée (meubles : lit)")
        journal("  groupes : " + "+".join(noms))
        return {"fichier": "{nom}.jpg", "cameras": {n: {"camera": cam, "piece": "chambre_1"} for n in sures},
                "incertaines": {n: {"camera": cam, "piece": "chambre_1", "hesite_avec": ["chambre_2"]} for n in noms if n not in sures},
                "a_verifier": {}, "non_calees": {},
                "a_pointer": {n: "Atelya hésite entre chambre_1 et chambre_2. Pointez d'où la photo est prise." for n in noms if n not in sures}}
    return ranger


def test_avancement_en_phrases_simples():
    assert sv.avancement([], 3) == (0, "Atelya se prépare…")
    assert sv.avancement(["Photos calées seules (3 photos…) :", "  photo-01 : mesurée (meubles : lit)"], 3) == (1, "Il regarde la photo 2 sur 3…")
    lignes = ["  photo-01 : mesurée (meubles : lit)", "  photo-02 : trop peu de murs visibles, photo laissée de côté", "  photo-03 : mesurée (meubles : rien de net)"]
    assert sv.avancement(lignes, 3) == (3, "Il compare les photos entre elles…")
    assert sv.avancement(lignes + ["  groupes : photo-01+photo-03"], 3) == (3, "Il pose chaque pièce sur le plan…")


def test_le_plan_puis_les_questions_puis_la_fin(tmp_path):
    lecture, photos = _dossiers(tmp_path)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    v = e.verification()
    assert v["photos"] == {"a_suivre": True, "nombre": 3} and v["doutes"] and e.etat()["etape"] == "plan"
    with pytest.raises(sv.Refus):  # pas de réponses sur les photos avant le plan
        e.photos_repondues({"photos": {"endroits": {}}})
    with pytest.raises(sv.Refus):  # un plan sans logement lisible
        e.plan_valide({"logement": {"schema": "logement/0.1", "murs": []}})

    corrige = {**LOGEMENT, "murs": LOGEMENT["murs"] + [{"id": "m2", "debut": [4, 0], "fin": [4, 3], "epaisseur": 0.2}]}
    e.plan_valide({"schema": "resultat-verification/0.1", "projet_id": "essai", "statut": "valide", "logement": corrige})
    e.attendre(10)
    assert appels[0]["logement"] == corrige                         # les photos sont rangées sur le plan VÉRIFIÉ
    assert json.loads((lecture / "logement-verifie.json").read_text(encoding="utf-8")) == corrige
    s = e.etat()
    assert s["etape"] == "questions" and s["rangees"] == 1 and s["total"] == 3 and s["tour"] == 1
    # les deux questions, puis la photo rangée sans question : montrée quand même, à contrôler (8/12/2026)
    assert [(q["nom"], q["sorte"]) for q in s["photos"]["questions"]] == [("photo-02", "piece"), ("photo-03", "piece"), ("photo-01", "controle")]
    assert "« Chambre 2 »" in s["photos"]["questions"][0]["question"]  # les noms affichés à l'écran, pas les identifiants
    assert "« Chambre 2 »" in s["photos"]["questions"][2]["question"]
    assert e.verification()["logement"] == corrige and e.verification()["doutes"] == []  # page rouverte : le plan vérifié
    assert not e.fin_vue.is_set()
    with pytest.raises(sv.Refus):  # le plan est déjà terminé
        e.plan_valide({"logement": corrige})

    # une photo pointée, une « je ne sais pas », et une photo qui n'était pas demandée (ignorée)
    e.photos_repondues({"photos": {"endroits": {"photo-02": [1.5, 2.25, 45.0], "photo-09": [9, 9, 0]}, "passees": ["photo-03"]}})
    e.attendre(10)
    rangement = json.loads((photos / sv.PIECES_DES_PHOTOS).read_text(encoding="utf-8"))
    assert rangement["endroits"] == {"photo-02": [1.5, 2.25, 45.0]} and appels[1]["endroits"] == rangement["endroits"]
    s = e.etat()
    # la photo CORRIGÉE est remontrée une fois, pour voir où Atelya l'a mise ; la photo passée n'est pas redemandée
    assert s["etape"] == "questions" and s["rangees"] == 2 and s["tour"] == 2
    assert [(q["nom"], q["sorte"]) for q in s["photos"]["questions"]] == [("photo-02", "controle")]
    e.photos_repondues({"photos": {"endroits": {}, "passees": []}})   # rien à redire : pas de nouveau calcul
    e.attendre(10)
    s = e.etat()
    assert len(appels) == 2 and s["etape"] == "fini" and s["rangees"] == 2 and s["laissees"] == 1 and s["tour"] == 3
    temps = json.loads((lecture / "temps-verification.json").read_text(encoding="utf-8"))   # le chronomètre de la personne
    assert set(temps) == {"plan_s", "photos_s"} and all(0 <= v < 30 for v in temps.values())
    assert s["places"] == [{"nom": n, "x": 1.0, "y": 2.0, "cap": 90.0, "piece": "chambre_1"} for n in ("photo-01", "photo-02")]  # dessinées sur le plan
    assert e.fin_vue.is_set()


def test_aucune_question_la_photo_est_montree_a_controler(tmp_path):
    lecture, photos = _dossiers(tmp_path, n=1)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    s = e.etat()
    assert s["etape"] == "questions" and s["rangees"] == 1 and s["total"] == 1
    assert [(q["nom"], q["sorte"]) for q in s["photos"]["questions"]] == [("photo-01", "controle")]
    e.photos_repondues({"photos": {"endroits": {"photo-01": [1.0, 2.0, 90.0]}}})   # « c'est bien là » : gardé, sans nouveau calcul
    e.attendre(10)
    s = e.etat()
    assert len(appels) == 1 and s["etape"] == "fini" and s["rangees"] == 1 and s["laissees"] == 0 and "photos" not in s
    assert json.loads((photos / sv.PIECES_DES_PHOTOS).read_text(encoding="utf-8"))["endroits"] == {"photo-01": [1.0, 2.0, 90.0]}


def test_la_piece_choisie_d_un_bouton(tmp_path):
    """(8/12/2026, demande de NT) Atelya hésite entre deux chambres : la personne choisit la pièce, sans pointer l'appareil ;
    Atelya place la photo dans cette pièce puis la remontre à contrôler."""
    lecture, photos = _dossiers(tmp_path, n=2)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    assert [(q["nom"], q["sorte"]) for q in e.etat()["photos"]["questions"]] == [("photo-02", "piece"), ("photo-01", "controle")]
    e.photos_repondues({"photos": {"endroits": {}, "pieces": {"photo-02": "chambre_2", "photo-07": "sejour_1"}, "passees": []}})
    e.attendre(10)
    rangement = json.loads((photos / sv.PIECES_DES_PHOTOS).read_text(encoding="utf-8"))
    assert rangement["pieces"] == {"photo-02": "chambre_2"} and rangement["confirmees"] == ["photo-02"] and "endroits" not in rangement
    s = e.etat()
    assert len(appels) == 2 and appels[1]["confirmees"] == ["photo-02"] and s["etape"] == "questions"
    assert [(q["nom"], q["sorte"]) for q in s["photos"]["questions"]] == [("photo-02", "controle")]
    e.photos_repondues({"photos": {"endroits": {}, "passees": []}})
    e.attendre(10)
    assert e.etat()["etape"] == "fini" and e.etat()["rangees"] == 2


def test_le_plan_corrige_pendant_les_photos(tmp_path):
    """(8/12/2026, demande de NT) Une porte murée vue sur une photo : le plan se corrige pendant les photos ; Atelya garde le
    nouveau plan, replace les photos dessus et remontre celles des pièces touchées."""
    lecture, photos = _dossiers(tmp_path, n=1)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    lg = {**LOGEMENT, "pieces": [{**LOGEMENT["pieces"][0], "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]}, {**LOGEMENT["pieces"][1], "contour": [[5, 5], [6, 5], [6, 6]]}],
          "ouvertures": [{"id": "P1", "mur": "m1", "type": "porte", "position": 1, "largeur": 0.9}]}
    e.plan_valide({"logement": lg})
    e.attendre(10)
    assert [(q["nom"], q["sorte"]) for q in e.etat()["photos"]["questions"]] == [("photo-01", "controle")]
    sans_porte = {**lg, "ouvertures": []}
    e.photos_repondues({"logement": sans_porte, "photos": {"endroits": {}, "passees": []}})
    e.attendre(10)
    assert len(appels) == 2 and appels[1]["logement"] == sans_porte          # les photos sont replacées sur le plan corrigé
    assert json.loads((lecture / "logement-verifie.json").read_text(encoding="utf-8")) == sans_porte
    assert [(q["nom"], q["sorte"]) for q in e.etat()["photos"]["questions"]] == [("photo-01", "controle")]  # sa pièce (chambre_1) est touchée
    e.photos_repondues({"logement": sans_porte, "photos": {"endroits": {}, "passees": []}})   # même plan, rien à redire : fini
    e.attendre(10)
    assert len(appels) == 2 and e.etat()["etape"] == "fini"


def test_pieces_touchees_par_une_correction():
    lg = {"murs": [{"id": "m1", "debut": [0, 0], "fin": [4, 0], "epaisseur": 0.2}],
          "pieces": [{"id": "a", "contour": [[0, 0], [4, 0], [4, 3], [0, 3]]}, {"id": "b", "contour": [[10, 10], [12, 10], [12, 12]]}],
          "ouvertures": [{"id": "P1", "mur": "m1", "type": "porte", "position": 1, "largeur": 0.9}]}
    assert sv.pieces_touchees(lg, lg) == set()
    assert sv.pieces_touchees(lg, {**lg, "ouvertures": []}) == {"a"}                       # la porte enlevée touche la pièce a, pas b
    assert sv.pieces_touchees(lg, {**lg, "pieces": [lg["pieces"][0], {"id": "b", "contour": [[10, 10], [13, 10], [13, 12]]}]}) == {"b"}


def test_rien_de_place_rien_a_montrer(tmp_path):
    lecture, photos = _dossiers(tmp_path, n=1)
    e = sv.Enchainement(lecture, photos, lambda logement, journal: {"fichier": "{nom}.jpg", "cameras": {}, "a_pointer": {}}, journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    s = e.etat()
    assert s["etape"] == "fini" and s["rangees"] == 0 and "photos" not in s


def test_endroit_rendu_ailleurs_que_la_proposition():
    p = {"x": 1.0, "y": 2.0, "cap": 90.0}
    assert not sv._ailleurs([1.0, 2.0, 90.0], p) and not sv._ailleurs([1.0, 2.0], p) and not sv._ailleurs([1.004, 2.0, 90.3], p)
    assert sv._ailleurs([1.3, 2.0, 90.0], p) and sv._ailleurs([1.0, 2.0, 60.0], p) and sv._ailleurs([1.0, 2.0, 90.0], None)
    assert not sv._ailleurs([1.0, 2.0, -270.0], p)


def test_le_calcul_plante_on_peut_recommencer(tmp_path):
    lecture, photos = _dossiers(tmp_path)
    bon, essais = _faux_calage(photos, []), []

    def ranger(logement, journal):
        essais.append(1)
        if len(essais) == 1:
            raise RuntimeError("carte graphique occupée")
        return bon(logement, journal)
    e = sv.Enchainement(lecture, photos, ranger, journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    s = e.etat()
    assert s["etape"] == "erreur" and "carte graphique occupée" in s["erreur"] and s["retour"] == "plan" and not e.fin_vue.is_set()
    e.plan_valide({"logement": LOGEMENT})  # « Terminer le plan » une seconde fois
    e.attendre(10)
    assert e.etat()["etape"] == "questions"


def test_dossiers_incomplets(tmp_path):
    lecture, photos = _dossiers(tmp_path)
    vide = tmp_path / "vide"; vide.mkdir()
    with pytest.raises(FileNotFoundError):
        sv.Enchainement(lecture, vide, lambda *a: {})
    with pytest.raises(FileNotFoundError):
        sv.Enchainement(vide, photos, lambda *a: {})


def test_le_service_par_le_navigateur(tmp_path):
    """Les mêmes échanges par le petit serveur local, comme les fait la page de l'écran."""
    lecture, photos = _dossiers(tmp_path)
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, []), journal=lambda *a: None)
    serveur, adresse = sv.servir(e, port=0)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    try:
        def lire(chemin, corps=None, entetes=None):
            r = urllib.request.Request(adresse.rstrip("/") + chemin, data=None if corps is None else json.dumps(corps).encode("utf-8"),
                                       headers={"Content-Type": "application/json", **(entetes or {})})
            try:
                with urllib.request.urlopen(r, timeout=10) as f:
                    return f.status, f.read()
            except urllib.error.HTTPError as x:
                return x.code, x.read()

        code, page = lire("/index.html")
        assert code == 200 and b"fond-attente" in page
        assert lire("/verification.js")[0] == 200 and lire("/calculs-verif.js")[0] == 200
        assert lire("/atelya/plan.png")[1][:4] == b"\x89PNG"
        assert json.loads(lire("/atelya/verification.json")[1])["photos"] == {"a_suivre": True, "nombre": 3}
        assert json.loads(lire("/atelya/etat")[1])["etape"] == "plan"
        assert lire("/../CLAUDE.md")[0] == 404 and lire("/tests/verif.test.js")[0] == 404  # rien d'autre que l'écran n'est donné

        assert lire("/atelya/plan", {"logement": LOGEMENT}, {"Origin": "https://ailleurs.example"})[0] == 403  # un autre site : refusé
        assert lire("/atelya/etat", entetes={"Host": "ailleurs.example"})[0] == 403
        assert lire("/atelya/plan", {"logement": {}})[0] == 409
        assert json.loads(lire("/atelya/etat")[1])["etape"] == "plan"
        assert lire("/atelya/plan", {"logement": LOGEMENT}, {"Origin": adresse.rstrip("/")})[0] == 202
        e.attendre(10)
        s = json.loads(lire("/atelya/etat")[1])
        assert s["etape"] == "questions" and len(s["photos"]["questions"]) == 3 and s["photos"]["questions"][0]["image"].startswith("data:image/jpeg")
        assert lire("/atelya/photos", {"photos": {"endroits": {"photo-02": [1, 2, 3], "photo-03": [2, 2]}}})[0] == 202
        e.attendre(10)
        s = json.loads(lire("/atelya/etat")[1])
        assert s["etape"] == "questions" and s["rangees"] == 3 and [q["sorte"] for q in s["photos"]["questions"]] == ["controle", "controle"]
        assert lire("/atelya/photos", {"photos": {"endroits": {}}})[0] == 202   # les deux photos corrigées sont revues : rien à redire
        s = json.loads(lire("/atelya/etat")[1])
        assert s["etape"] == "fini" and s["rangees"] == 3 and e.fin_vue.is_set()
    finally:
        serveur.shutdown()
        serveur.server_close()


def test_endroit_douteux_demande_une_fois_et_garde_sa_place(tmp_path):
    """La pièce est sûre mais pas la place : la photo est rangée ET demandée (« est-ce le bon endroit ? »). Sans réponse elle
    garde sa place ; la question n'est posée qu'au premier passage."""
    lecture, photos = _dossiers(tmp_path)
    cam = {"x": 1.0, "y": 2.0, "cap": 90.0}

    def ranger(logement, journal):
        fichier = photos / sv.PIECES_DES_PHOTOS
        endroits = json.loads(fichier.read_text(encoding="utf-8")).get("endroits", {}) if fichier.is_file() else {}
        douteuse = lambda n: n in ("photo-01", "photo-02") and n not in endroits  # une photo pointée n'est plus douteuse
        return {"fichier": "{nom}.jpg", "incertaines": {}, "a_verifier": {}, "non_calees": {},
                "cameras": {n: {"camera": cam, "piece": "sejour_1", **({"endroit_douteux": "une autre place irait presque aussi bien"} if douteuse(n) else {})}
                            for n in ("photo-01", "photo-02", "photo-03")},
                "a_pointer": {n: "Atelya a rangé cette photo dans sejour_1, mais il n'est pas sûr de l'endroit." for n in ("photo-01", "photo-02") if douteuse(n)}}
    e = sv.Enchainement(lecture, photos, ranger, journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    s = e.etat()
    assert s["etape"] == "questions" and s["rangees"] == 1                        # « rangées » = sans question en attente
    assert [(q["nom"], q["sorte"], q["proposition"]) for q in s["photos"]["questions"]] == [("photo-01", "endroit", cam), ("photo-02", "endroit", cam),
                                                                                            ("photo-03", "controle", cam)]
    assert "« Séjour »" in s["photos"]["questions"][0]["question"]
    e.photos_repondues({"photos": {"endroits": {"photo-02": [1.0, 2.0, 90.0]}, "passees": []}})  # photo-02 confirmée, photo-01 sans réponse
    e.attendre(10)
    s = e.etat()
    assert s["etape"] == "fini" and s["rangees"] == 3 and s["laissees"] == 0      # photo-01 garde sa place, elle n'est pas redemandée
    assert len(s["places"]) == 3


def test_appareil_regle_garde_sans_second_tour(tmp_path):
    """(8/12/2026) Une photo validée avec son appareil réglé (zoom, hauteur…) : l'appareil passe dans le fichier des pièces,
    Atelya recalcule pour l'appliquer, et NE REMONTRE PAS la photo (NT : « si j'ai validé […] c'est que je pensais que
    c'était bon »). Une pièce choisie sans place, elle, revient : Atelya l'a placée seul."""
    lecture, photos = _dossiers(tmp_path, n=2)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    a = {"x": 1.0, "y": 2.0, "z": 1.6, "cap": 90.0, "tangage": -5.0, "f": 70.0, "u0": 45.0, "v0": 30.0, "largeur": 90}
    e.photos_repondues({"photos": {"endroits": {"photo-01": [1.0, 2.0, 90.0]}, "appareils": {"photo-01": a, "photo-09": a},
                                   "pieces": {"photo-02": "chambre_2"}, "passees": []}})
    e.attendre(10)
    rangement = json.loads((photos / sv.PIECES_DES_PHOTOS).read_text(encoding="utf-8"))
    assert list(rangement["appareils"]) == ["photo-01"] and rangement["appareils"]["photo-01"]["z"] == 1.6
    assert len(appels) == 2 and [q["nom"] for q in e.etat()["photos"]["questions"]] == ["photo-02"]


def test_tout_valide_avec_appareils_c_est_fini(tmp_path):
    """(8/12/2026) Toutes les photos validées avec leur appareil (réglé ou non) : pas de second tour, c'est terminé."""
    lecture, photos = _dossiers(tmp_path, n=2)
    appels = []
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, appels), journal=lambda *a: None)
    e.plan_valide({"logement": LOGEMENT})
    e.attendre(10)
    a = {"x": 1.0, "y": 2.0, "z": 1.6, "cap": 90.0, "tangage": -5.0, "f": 70.0, "u0": 45.0, "v0": 30.0, "largeur": 90}
    e.photos_repondues({"photos": {"endroits": {"photo-01": [1.0, 2.0, 90.0], "photo-02": [3.0, 1.0, 10.0]},
                                   "appareils": {"photo-01": a, "photo-02": {**a, "x": 3.0, "y": 1.0, "cap": 10.0}}, "passees": []}})
    e.attendre(10)
    assert e.etat()["etape"] == "fini" and e.etat()["rangees"] == 2


def test_le_journal_des_gestes_garde_a_chaque_terminer(tmp_path):
    """(9/12/2026) Les gestes sur les photos sont gardés même quand le plan n'a pas changé pendant les photos."""
    lecture, photos = _dossiers(tmp_path, n=2)
    e = sv.Enchainement(lecture, photos, _faux_calage(photos, []), journal=lambda *a: None)
    un = [{"heure": "2026-12-09T20:00:00Z", "quoi": "Noté."}]
    e.plan_valide({"logement": LOGEMENT, "rapport": {"journal": un}})
    e.attendre(10)
    assert json.loads((lecture / sv.JOURNAL_DES_GESTES).read_text(encoding="utf-8")) == un
    deux = un + [{"heure": "2026-12-09T20:01:00Z", "quoi": "Geste sur une photo", "photo": "photo-02"}]
    e.photos_repondues({"logement": LOGEMENT, "photos": {"endroits": {}, "passees": []}, "rapport": {"journal": deux}})
    e.attendre(10)
    assert json.loads((lecture / sv.JOURNAL_DES_GESTES).read_text(encoding="utf-8")) == deux
