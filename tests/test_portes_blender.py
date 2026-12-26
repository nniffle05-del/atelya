"""Les portes dessinées d'après les photos, posées et ouvertes par Blender (moteur/blender/portes.py, rendre.ouvrir_portes).

Ce test lance Blender (sans écran, sans calcul d'image) ; il est sauté si Blender est introuvable."""
import json
from pathlib import Path

import numpy as np
import pytest

from moteur import habillage
from moteur.cinema import navigation
from moteur.construire import DOSSIER_SCRIPTS, lancer_blender, trouver_blender
from moteur.logement import Logement

pytestmark = pytest.mark.skipif(trouver_blender() is None, reason="Blender introuvable")

CAS = Path(__file__).parent.parent / "exemples" / "cas-test-00" / "logement.json"

SCRIPT = '''
import json, sys
args = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, args[0])
import bmesh, bpy
import exporter_gltf, portes, rendre
from materiaux import creer_materiaux

entree = json.load(open(args[1], encoding="utf-8"))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
materiaux = creer_materiaux()
nombre = portes.poser_portes(bpy.context.scene, entree["pieces"], materiaux)


def places():
    bpy.context.view_layer.update()
    return {o.name: [list(o.matrix_world @ v.co) for v in o.data.vertices] for o in bpy.data.objects}


formes = {}
for o in bpy.data.objects:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    formes[o.name] = {"volume": bm.calc_volume(signed=True), "ouvertes": sum(1 for e in bm.edges if len(e.link_faces) != 2),
                      "vives": sum(1 for e in o.data.edges if e.use_edge_sharp), "aretes": len(o.data.edges), "element": o["element"],
                      "matieres": [m.name for m in o.data.materials], "faces_par_matiere": sorted({p.material_index for p in o.data.polygons})}
fermees = places()
tournees = rendre.ouvrir_portes(entree["ouvertes"])
ouvertes = places()
rendre.ouvrir_portes([])
depoli = materiaux["verre_depoli"]
exporter_gltf.depoli_standard(depoli)
bsdf = next(n for n in depoli.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
json.dump({"nombre": nombre, "formes": formes, "fermees": fermees, "ouvertes": ouvertes, "refermees": places(), "tournees": tournees,
           "couleur": list(next(n for n in materiaux["porte#3f4a52"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value),
           "depoli": [bsdf.inputs["Alpha"].default_value, bsdf.inputs["Roughness"].default_value]},
          open(args[2], "w", encoding="utf-8"))
'''


@pytest.fixture(scope="module")
def resultat(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("portes")
    d = json.loads(CAS.read_text(encoding="utf-8"))
    dessins = {
        "P_chambre": {"couleur": [63, 74, 82], "panneaux": [{"debut": .14, "fin": .86, "bas": .05, "haut": .34, "genre": "creux"},
                                                            {"debut": .14, "fin": .86, "bas": .42, "haut": .94, "genre": "vitre_depolie",
                                                             "montants": [[.48, .52]]}]},
        "P_sejour": {"battants": 2, "couleur": [250, 250, 250], "couleur_autre_face": [30, 60, 90], "encadrement": {"genre": "moulure"}},
        "P_sdb": {"serrures": [.4], "poignee": {"genre": "bouton_rond", "couleur": "laiton"}},
    }
    for o in d["ouvertures"]:
        if o["id"] in dessins:
            o["dessin_porte"] = {"statut": "estime", "source": "photos (essai)", **dessins[o["id"]]}
    pieces = habillage.portes_du_plan(Logement.model_validate(d))
    choisis = {"P_chambre": (True, False)}  # personne n'a dit son sens : le film met ses gonds au bout du mur
    ouvertes = [navigation.sans_rectangles(p) | {"_sens": None} for p in navigation._portes(d, None, choisis, film=False)]
    entree, sortie, script = dossier / "entree.json", dossier / "sortie.json", dossier / "essai.py"
    entree.write_text(json.dumps({"pieces": pieces, "ouvertes": ouvertes}), encoding="utf-8")
    script.write_text(SCRIPT, encoding="utf-8")
    lancer_blender("--python", str(script), "--", str(DOSSIER_SCRIPTS), str(entree), str(sortie))
    return {p["id"]: p for p in pieces}, {p["id"]: p for p in ouvertes}, json.loads(sortie.read_text(encoding="utf-8"))


def test_chaque_piece_est_posee_fermee_et_a_sa_place(resultat):
    pieces, _, r = resultat
    assert r["nombre"] == len(pieces) and set(r["formes"]) == set(pieces)
    for nom, f in r["formes"].items():
        assert f["ouvertes"] == 0 and f["volume"] > 0, nom
        assert 0 < f["vives"], nom  # des arêtes franches
        assert f["matieres"] == pieces[nom]["materiaux"] and f["element"] == pieces[nom]["element"]
        assert np.allclose(r["fermees"][nom], pieces[nom]["sommets"], atol=1e-4)
    # … et des moulures lissées, là où il y en a (une porte plate, une vitre, une rosace n'ont que des arêtes vives ou presque)
    assert r["formes"]["P_chambre__battant"]["vives"] < r["formes"]["P_chambre__battant"]["aretes"]
    assert r["formes"]["P_sejour__battant"]["faces_par_matiere"] == [0, 1]  # deux couleurs : une par face


def test_les_matieres(resultat):
    _, _, r = resultat
    assert r["couleur"][:3] == pytest.approx([((v / 255 + 0.055) / 1.055) ** 2.4 for v in (63, 74, 82)], abs=1e-3)
    assert r["depoli"] == pytest.approx([0.6, 0.35])  # la vitre dépolie, telle que glTF et Unreal la lisent


def test_les_portes_s_ouvrent_et_se_referment(resultat):
    pieces, ouvertes, r = resultat
    assert r["tournees"] == sum(1 for nom in pieces if "__chambranle" not in nom)
    for nom, p in pieces.items():
        assert np.allclose(r["refermees"][nom], r["fermees"][nom], atol=1e-5)
        if "__chambranle" in nom:
            assert np.allclose(r["ouvertes"][nom], r["fermees"][nom], atol=1e-6)
            continue
        porte = ouvertes[p["element"]]
        gonds = porte["second"] if "_second" in nom else porte
        q = np.asarray(r["ouvertes"][nom])[:, :2] - np.asarray(gonds["gond"])
        largeur = max(abs(float(v)) for v in q.ravel())
        assert largeur < 1.0, nom  # il a tourné autour de SES gonds : il en reste à moins d'une largeur de porte
        if nom.endswith("__battant") or nom.endswith("_second"):
            assert min(np.ptp(q[:, 0]), np.ptp(q[:, 1])) < 0.08, nom  # d'équerre : il est debout sur le mur
