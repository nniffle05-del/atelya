"""La forme du catalogue, la couleur de la photo (2/12/2026)."""
import numpy as np

from moteur import habiller_meubles as hm


def _image():
    img = np.zeros((64, 64, 3), np.uint8)
    img[:, :48] = (200, 190, 160)  # le tissu beige, avec du grain
    img[::4, :48] = (185, 175, 145)
    img[:, 48:] = (60, 40, 25)  # les pieds en bois sombre
    return img


def test_le_tissu_prend_la_couleur_et_les_pieds_restent():
    neuve, detail = hm.repeindre_image(_image(), (40, 90, 60))
    assert detail["change"]
    tissu = neuve[1:4, :40].reshape(-1, 3).mean(0)
    assert hm.ecart(tissu, (40, 90, 60)) < 8
    assert np.abs(neuve[:, 52:].astype(int) - 60 * 0 - _image()[:, 52:].astype(int)).max() <= 2  # pieds inchangés
    assert neuve[0, 0].tolist() != neuve[1, 0].tolist()  # le grain reste


def test_un_glb_refait_se_relit():
    import cv2

    ok, jpg = cv2.imencode(".jpg", _image())
    sommets = np.zeros((3, 3), np.float32).tobytes()
    doc = {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 0}],
           "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(sommets)},
                           {"buffer": 0, "byteOffset": len(sommets), "byteLength": len(jpg)}],
           "images": [{"bufferView": 1, "mimeType": "image/jpeg"}], "textures": [{"source": 0}],
           "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}]}
    binaire = sommets + jpg.tobytes()
    doc["buffers"][0]["byteLength"] = len(binaire)
    doc2, bin2 = hm.lire_glb(hm.ecrire_glb(doc, binaire))
    assert bin2[:len(sommets)] == sommets and doc2["bufferViews"][1]["byteLength"] == len(jpg)
    nouveau = hm.remplacer_vues(doc2, bin2, {1: b"abcdef"})
    assert nouveau[:len(sommets)] == sommets
    v = doc2["bufferViews"][1]
    assert nouveau[v["byteOffset"]:v["byteOffset"] + v["byteLength"]] == b"abcdef"


def test_la_couleur_dite_par_la_lecture_est_repeinte(tmp_path, monkeypatch):
    """Un brun foncé terne n'est pas « sûr » seul ; confirmé par la lecture (`couleur_dite`), il est repeint (3/12/2026)."""
    assert not hm.couleur_sure((75, 54, 45))
    faits = []
    monkeypatch.setattr(hm, "repeindre_modele", lambda f, c, s: faits.append(tuple(c)))
    glb = tmp_path / "chaise.glb"
    glb.write_bytes(b"")
    plan = {"meubles": [
        {"id": "a", "categorie": "chaise", "fichier": str(glb), "modele": "X", "couleur": [75, 54, 45]},
        {"id": "b", "categorie": "chaise", "fichier": str(glb), "modele": "X", "couleur": [75, 54, 45], "couleur_dite": [75, 54, 45]},
    ]}
    n = hm.habiller(plan, tmp_path, memoire={"X": [200, 170, 120]})
    assert n == 1 and faits == [(75, 54, 45)]
    assert "fichier_catalogue" in plan["meubles"][1] and "fichier_catalogue" not in plan["meubles"][0]
