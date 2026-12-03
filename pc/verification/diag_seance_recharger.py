"""Script lu par Unreal (diagnostic du 28/11/2026, « accélérer le film ») : recharge le niveau DEPUIS LE DISQUE dans l'éditeur
(un niveau vide d'abord, pour être sûr qu'il est relu), comme le fait un Unreal relancé.   args : <nom du niveau>"""
import sys

import unreal

nom = [a for a in sys.argv[1:] if not a.startswith("-")][0]
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
ok = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f"/Game/Logements/{nom}/Carte")
unreal.log(f"ATELYA niveau rechargé depuis le disque : {ok}")
if not ok:
    raise RuntimeError("PLANTÉ : niveau non rechargé")
