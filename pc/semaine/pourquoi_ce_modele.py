"""Pourquoi tel modèle et pas un autre : les filtres de `meubles_ressemblants.choisir` pas à pas, pour une sorte, une taille
et une couleur (3/12/2026). Sans œil (pas de ressemblance) : seulement qui passe chaque filtre.
    python pc/semaine/pourquoi_ce_modele.py <sorte> <larg> <prof> <haut> <r> <g> <b> "<description lue>" [id à suivre…]"""
import math
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.stdout.reconfigure(encoding="utf-8")
from moteur import meubles_ressemblants as mr  # noqa: E402
from moteur.meubles import candidats, charger_liste, ecart  # noqa: E402

sorte, l, p, h, r, g, b, dit = sys.argv[1:9]
suivis = sys.argv[9:]
dims, couleur = [float(l), float(p), float(h)], [int(r), int(g), int(b)]
liste = charger_liste(RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo")
z = np.load(RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo" / "vignettes" / "empreintes-vitb14.npz")
connues = {str(i): [int(x) for x in c] for i, c in zip(z["ids"], z[mr.CLE_COULEURS])}
ids = set(map(str, z["ids"]))


def montre(titre, c):
    print(f"{titre} : {len(c)}")
    for s in suivis:
        print(f"   {s} {'oui' if any(e['id'] == s for e in c) else 'NON'}")


c = [e for e in candidats(sorte, liste) if e["id"] in ids]
montre("de la sorte, avec vignettes", c)
absents = mr.mots_absents([dit], sorte)
c = mr.sans_les_mots(c, absents)
montre(f"sans {absents}", c)
ll = lambda a, b: abs(math.log(max(a, 1e-3) / max(b, 1e-3)))  # noqa: E731
c = [e for e in c if abs(ll(e["size_metres"][0], e["size_metres"][2]) - ll(dims[0], dims[1])) <= mr.EMPRISE_MAX]
montre("emprise", c)
c.sort(key=lambda e: (ecart(e, dims), e["id"]))
ret = [e for e in c if ecart(e, dims) <= mr.TAILLE_MAX] or []
if len(ret) < mr.RETENUS_MIN:
    ret = c[:mr.RETENUS_MIN]
montre("taille", ret)
mots = mr.mots_anglais([dit])
if mots:
    d = mr.avec_les_mots(ret, mots)
    if d is ret:
        pl = mr.avec_les_mots(c, mots)
        d = pl if pl is not c else ret
    ret = d
montre(f"mots {mots}", ret)
for e in ret:
    print(f"   {e['id']} écart couleur {mr.ecart_de_couleur(connues.get(e['id'], [0, 0, 0]), couleur):5.1f}  {e['name'][:90]}")
for s in suivis:
    e = next((x for x in liste if x["id"] == s), None)
    if e:
        print(f"suivi {s} : taille {ecart(e, dims):.2f} emprise {e['size_metres']} couleur {connues.get(s)} {e['name'][:80]}")
