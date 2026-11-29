"""Script lu par Unreal Engine (Python intégré) : importe le paquet d'une maquette d'Atelya dans un niveau (11/11/2026).

    UnrealEditor-Cmd.exe AtelyaStudio.uproject -run=pythonscript -script="importer_maquette.py <paquet> <nom>" -nullrhi -unattended

<paquet> : dossier fait par outils/unreal/exporter_pour_unreal.py (maquette.gltf, scene-atelya.json) ; <nom> : nom court du logement
(« app002 »). Crée le niveau /Game/Logements/<nom>/Carte, y importe toute la scène glTF (formes, matières, textures) dans
/Game/Logements/<nom>/Maquette, enregistre tout, puis écrit <paquet>/import-unreal.json : nombre d'acteurs, boîte englobante, et la
position Unreal de quelques meubles (pour vérifier le passage du repère d'Atelya au repère d'Unreal).
"""
import json
import os
import sys
import time
from pathlib import Path

import unreal


def _args():
    # -script="fichier.py arg1 arg2" : Unreal met les arguments dans sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    return Path(args[0]), args[1]


def formes_entieres(racine: str) -> dict:
    """LES OBJETS GARDENT LEUR FORME ENTIÈRE DANS LE FILM (29/11/2026). Unreal range chaque forme importée en « géométrie fine »
    (Nanite) avec, à côté, une version SIMPLIFIÉE de secours ; or le film n'a jamais affiché que cette version de secours (les
    matières de la maquette n'ont pas le droit « Nanite » dans un rendu lancé à part : 197 avertissements par rendu, jamais lus).
    Sondé le 29/11/2026 sur app-004 : un rideau affiché à 17 % de ses triangles (ses plis de 11 cm aplatis : mesurés 2,5 fois
    trop faibles contre les photos), une couette à 8 %, un meuble à 2,5 %, la ferronnerie à 30 %. Ici la géométrie fine est
    retirée de chaque forme : sa forme ordinaire redevient la forme ENTIÈRE.

    PAR DÉFAUT depuis le 29/11/2026 (ATELYA_FORMES_ENTIERES=0 : comme avant, pour comparer). Jugé sur les trois logements
    (13 vues) : la lumière ne recule pas (murs 79,7 → 79,8, relief des murs 18,8 → 19,5 pour 21,5 sur les photos), la
    ferronnerie est plus fine et les meubles retrouvent leurs détails. La mémoire : au premier essai Unreal avait pris 20,9 Go
    sur app-001 (0,5 Go de libre) parce que l'Unreal resté ouvert gardait tout le logement après l'import ; depuis qu'il est
    rouvert après un import (outils/unreal/cinematique_unreal.py), le même tournage tient en 10,9 Go (8,7 Go de libre).
    Rend le nombre de formes traitées et leurs triangles."""
    if os.environ.get("ATELYA_FORMES_ENTIERES", "1") == "0":
        return {"formes": 0, "raison": "ATELYA_FORMES_ENTIERES=0"}
    outil = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    n, triangles, echecs = 0, 0, 0
    for chemin in unreal.EditorAssetLibrary.list_assets(racine, recursive=True, include_folder=False):
        forme = unreal.EditorAssetLibrary.load_asset(chemin)
        if not isinstance(forme, unreal.StaticMesh):
            continue
        try:
            reglages = forme.get_editor_property("nanite_settings")
            if reglages.get_editor_property("enabled"):
                reglages.set_editor_property("enabled", False)
                outil.set_nanite_settings(forme, reglages, True)
            n += 1
            triangles += int(forme.get_num_triangles(0))
        except Exception as e:  # noqa: BLE001
            echecs += 1
            unreal.log_warning(f"ATELYA forme entière refusée pour {forme.get_name()} : {e}")
    unreal.log(f"ATELYA formes entières : {n} formes, {triangles} triangles affichés, {echecs} échec(s)")
    return {"formes": n, "triangles": triangles, "echecs": echecs}


def main():
    paquet, nom = _args()
    racine = f"/Game/Logements/{nom}"
    carte = f"{racine}/Carte"
    debut = time.time()
    niveaux = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(carte):
        unreal.EditorAssetLibrary.delete_directory(racine)
    unreal.EditorAssetLibrary.make_directory(racine)
    if not niveaux.new_level(carte):
        raise RuntimeError(f"PLANTÉ : niveau {carte} non créé")

    gestionnaire = unreal.InterchangeManager.get_interchange_manager_scripted()
    source = unreal.InterchangeManager.create_source_data(str(paquet / "maquette.gltf"))
    parametres = unreal.ImportAssetParameters()
    parametres.is_automated = True
    ok = gestionnaire.import_scene(f"{racine}/Maquette", source, parametres)
    unreal.log(f"ATELYA import_scene : {ok} en {time.time() - debut:.0f} s")

    entieres = formes_entieres(f"{racine}/Maquette")

    acteurs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    formes = [a for a in acteurs if isinstance(a, unreal.StaticMeshActor)]
    mini, maxi = [1e18] * 3, [-1e18] * 3
    for a in formes:
        origine, demi = a.get_actor_bounds(False)
        for i, (o, d) in enumerate(zip((origine.x, origine.y, origine.z), (demi.x, demi.y, demi.z))):
            mini[i], maxi[i] = min(mini[i], o - d), max(maxi[i], o + d)
    reperes = {}
    for a in acteurs:
        etiquette = a.get_actor_label()
        if etiquette.startswith("Meuble_") and len(reperes) < 6:
            p = a.get_actor_location()
            reperes[etiquette] = [round(p.x, 1), round(p.y, 1), round(p.z, 1)]
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.EditorAssetLibrary.save_directory(racine, only_if_is_dirty=False, recursive=True)
    bilan = {"carte": carte, "import_ok": bool(ok), "duree_s": round(time.time() - debut, 1), "acteurs": len(acteurs),
             "formes": len(formes), "boite_cm": {"min": [round(v, 1) for v in mini], "max": [round(v, 1) for v in maxi]},
             "meubles": reperes, "formes_entieres": entieres,
             "assets": len(unreal.EditorAssetLibrary.list_assets(racine, recursive=True, include_folder=False))}
    (paquet / "import-unreal.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    unreal.log("ATELYA bilan " + json.dumps(bilan, ensure_ascii=False))


main()
