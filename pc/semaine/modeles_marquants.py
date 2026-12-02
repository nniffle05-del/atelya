"""Les meubles d'un logement meublé dont le MODÈLE porte un mot « marquant » (capitonné, rotin…) que la lecture ne dit pas
(2/12/2026) : ce que la règle `meubles_ressemblants.MARQUANTS` changera, sans rien recalculer (léger : lisible pendant un tournage).

    python pc/semaine/modeles_marquants.py <logement-meuble.json> <dossier de la lecture des photos> <nom>
"""
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import meubles_ressemblants as mr  # noqa: E402

meuble, lecture, nom = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
liste = {e["id"]: e for e in json.loads((RACINE.parent / "atelya/bibliotheque/meubles-abo/liste.json").read_text(encoding="utf-8"))}
lus = json.loads((lecture / "lecture.json").read_text(encoding="utf-8"))["photos"]  # (pas lectures-a-faire.json)
tous = " ".join(json.dumps(v, ensure_ascii=False) for v in lus.values()).lower()
n = 0
for m in json.loads(meuble.read_text(encoding="utf-8"))["meubles"]:
    titre = (liste.get(m.get("modele")) or {}).get("name", "")
    if not titre:
        continue
    for fr, anglais in mr.MARQUANTS.items():
        if re.search(r"\b(?:" + "|".join(anglais) + ")", titre.lower()):
            n += 1
            dit = "DIT quelque part dans la lecture" if re.search(r"\b(?:" + fr + ")", tous) else "jamais dit"
            print(f"  {nom} {m['id']:14s} {m['categorie']:12s} {titre[:60]}  ({dit})")
print(f"{nom} : {n} meuble(s) au modèle marquant")
