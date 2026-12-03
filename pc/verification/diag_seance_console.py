"""Script lu par Unreal (diagnostic du 28/11/2026) : passe une commande de console à l'éditeur.   args : <commande…>"""
import sys

import unreal

commande = " ".join(a for a in sys.argv[1:])
unreal.SystemLibrary.execute_console_command(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(), commande)
unreal.log(f"ATELYA niveau console : {commande}")
