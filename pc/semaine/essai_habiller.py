"""Essai « la forme du catalogue, l'habillage de la photo » sans Blender (2/12/2026) : pour les meubles des logements d'un film,
le modèle repeint de la couleur vue sur la photo ; planche image du modèle avant | après | couleur visée.

    python pc/semaine/essai_habiller.py <dossier du film (…\\b2\\semaine\\jour8)> <sortie> [logements…]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import habiller_meubles as hm  # noqa: E402
from moteur.meubles import chemin_modele  # noqa: E402

film, sortie = Path(sys.argv[1]), Path(sys.argv[2])
logements = sys.argv[3:] or ["app-001", "app-002", "app-004", "app-005", "app-006"]
biblio = (RACINE.parent / "atelya/bibliotheque/meubles-abo").resolve()
memoire_f = biblio / "couleurs-mesurees.json"
memoire = json.loads(memoire_f.read_text(encoding="utf-8")) if memoire_f.is_file() else {}
sortie.mkdir(parents=True, exist_ok=True)


def image_de(glb: Path) -> np.ndarray | None:
    doc, binaire = hm.lire_glb(glb.read_bytes())
    for mat in doc.get("materials", []):
        tex = (mat.get("pbrMetallicRoughness") or {}).get("baseColorTexture")
        if tex is None:
            continue
        v = doc["bufferViews"][doc["images"][doc["textures"][tex["index"]]["source"]]["bufferView"]]
        o = v.get("byteOffset", 0)
        img = cv2.imdecode(np.frombuffer(binaire[o:o + v["byteLength"]], np.uint8), cv2.IMREAD_COLOR)
        return cv2.resize(img, (320, 320), interpolation=cv2.INTER_AREA)
    return None


lignes = []
for lg in logements:
    f = film / lg / "logement-meuble.json"
    if not f.is_file():
        continue
    plan = json.loads(f.read_text(encoding="utf-8"))
    for m in plan["meubles"]:
        if m.get("modele") and not m.get("fichier"):
            c = chemin_modele(biblio, m["modele"])
            if c is not None:
                m["fichier"] = str(c)
    plan["meubles"] = [m for m in plan["meubles"] if m.get("fichier")]
    journal = []
    n = hm.habiller(plan, sortie / lg, memoire, journal=journal.append)
    print(f"{lg} : {n} meuble(s) repeint(s) sur {len(plan['meubles'])} du catalogue")
    for j in journal:
        print("   ", j)
    for m in plan["meubles"]:
        if not m.get("fichier_catalogue"):
            continue
        a, b = image_de(Path(m["fichier_catalogue"])), image_de(Path(m["fichier"]))
        if a is None or b is None:
            continue
        pastille = np.zeros_like(a)
        pastille[:] = np.array(m["couleur"][::-1], np.uint8)
        ligne = np.hstack([a, b, pastille])
        cv2.putText(ligne, f"{lg} {m['id']} {m['categorie']}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        lignes.append(ligne)
for k in range(0, len(lignes), 8):
    ok, octets = cv2.imencode(".jpg", np.vstack(lignes[k:k + 8]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    (sortie / f"planche-{k // 8 + 1}.jpg").write_bytes(octets.tobytes())
print(f"{len(lignes)} meubles sur les planches → {sortie}")
