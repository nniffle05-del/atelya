"""Les modèles retenus pour chaque meuble dans deux logements meublés (même pose) : ce qui a changé (2/12/2026)."""
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

a, b, nom = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
liste = {e["id"]: e for e in json.loads((Path(__file__).resolve().parents[2].parent / "atelya/bibliotheque/meubles-abo/liste.json")
                                       .read_text(encoding="utf-8"))}
A = {m["id"]: m for m in json.loads(a.read_text(encoding="utf-8"))["meubles"]}
B = {m["id"]: m for m in json.loads(b.read_text(encoding="utf-8"))["meubles"]}
changes = 0
for i, m in B.items():
    av, ap = (A.get(i) or {}).get("modele"), m.get("modele")
    if av != ap:
        changes += 1
        n = lambda x: (liste.get(x) or {}).get("name", x or "-")[:70]  # noqa: E731
        print(f"  {nom} {i:14s} {m['categorie']:12s} {n(av)}\n  {'':30s}→ {n(ap)}")
print(f"{nom} : {changes} meuble(s) changent de modèle sur {len(B)}")
