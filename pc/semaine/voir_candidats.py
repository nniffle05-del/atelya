"""Les titres des modèles du catalogue d'une sorte (avec un mot) : pour comprendre un choix (3/12/2026).
    python pc/semaine/voir_candidats.py <sorte> [mot anglais…]"""
import sys
from pathlib import Path
RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.stdout.reconfigure(encoding="utf-8")
from moteur.meubles import charger_liste, candidats  # noqa: E402
import outils.habillage.meubles_ressemblants as om  # noqa: E402
liste = charger_liste(om.BIBLIOTHEQUE)
c = candidats(sys.argv[1], liste)
mots = [m.lower() for m in sys.argv[2:]]
for e in c:
    n = (e.get("name") or "")
    if all(m in n.lower() for m in mots):
        print(e["id"], n[:150])
print(len(c), "modèles de la sorte")
