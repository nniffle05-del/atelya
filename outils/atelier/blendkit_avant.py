"""Avant d'ouvrir l'atelier : l'envoi de statistiques de BlenderKit reste coupé.

Le petit programme de BlenderKit garde ce choix dans son propre fichier et l'impose au module à chaque départ (vu le 20/12/2026 :
allumé une minute au tout premier lancement). On l'écrit donc « non » ici, avant Blender ; blendkit_a_l_ecran.py le revérifie
chaque seconde une fois Blender ouvert. Ce programme ne lit et n'écrit rien d'autre (ni compte ni clé).

    python outils/atelier/blendkit_avant.py <dossier local du module>
"""
import json
import sys
from pathlib import Path


def couper(local):
    """Écrit « pas de statistiques » pour toutes les versions installées ; rend le nombre de fichiers changés."""
    n = 0
    for dossier in sorted(Path(local).glob("blendkit_client/bin/v*")):
        f = dossier / "bk_client-settings.json"
        try:
            tout = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
        except ValueError:
            continue
        version = dossier.name[1:]
        tout.setdefault("current_version", version)
        tout.setdefault("versions", {}).setdefault(version, {})
        avant = json.dumps(tout)
        for v in tout["versions"].values():
            v.setdefault("shared", {})["usage_data_opt_out"] = True
        if json.dumps(tout) != avant:
            f.write_text(json.dumps(tout, indent=2), encoding="utf-8")
            n += 1
    return n


if __name__ == "__main__":
    couper(sys.argv[1])
