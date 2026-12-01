r"""LE RELEVÉ DES ÉPAISSEURS (2/12/2026, semaine en autonomie) : ce qu'aucun juge ne regardait.

    ..\atelya\.venv\Scripts\python.exe pc\verification\releve_epaisseurs.py <logement-meuble.json> [<autre> …]

Pourquoi : le 1/12 au soir NT a vu dans le film des épaisseurs fausses (le muret de la cuisine d'app-006 construit comme un
meuble de cuisine de 60 cm ; des « murs » de 60 à 80 cm sur app-002) ; aucun juge ne les comptait. Ce relevé liste, logement par
logement :
- les MURS de moins de MUR_MIN ou de plus de MUR_MAX, avec les pièces qu'ils séparent (une cloison de 5 cm ou un mur de 80 cm
  est presque toujours une erreur de lecture : un trait fin pris pour une cloison, une gaine ou un placard dessiné plein) ;
- les objets dont l'épaisseur ou la profondeur est restée la TAILLE PAR DÉFAUT de leur sorte alors que la sorte varie beaucoup
  d'un logement à l'autre (meubles de cuisine, rangements, bibliothèques, placards, buffets…) : ce sont ceux à regarder dans le
  film.
Ne juge PAS l'épaisseur au centimètre sur les photos (bruit de 5 à 10 cm) : il dit où regarder.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))

MUR_MIN, MUR_MAX = 0.06, 0.40
# sortes dont la profondeur varie beaucoup d'un logement à l'autre (la taille par défaut est souvent fausse)
A_REGARDER = ("meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine", "ilot", "rangement", "bibliotheque", "placard",
              "commode", "meuble_tv", "etagere_murale", "etagere_cubes", "caisson", "buffet")


def _dans(pt, contour) -> bool:
    x, y = pt
    dedans = False
    for (x0, y0), (x1, y1) in zip(contour, contour[1:] + contour[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            dedans = not dedans
    return dedans


def pieces_de_part_et_d_autre(mur: dict, pieces: list) -> list[str]:
    (x0, y0), (x1, y1) = mur["debut"], mur["fin"]
    L = math.hypot(x1 - x0, y1 - y0) or 1.0
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    d = mur["epaisseur"] / 2 + 0.08
    noms = []
    for s in (1, -1):
        p = (mx + s * d * nx, my + s * d * ny)
        n = next((q.get("nom") or q["id"] for q in pieces if q.get("contour") and _dans(p, q["contour"])), "dehors")
        noms.append(n)
    return noms


def releve(chemin: Path) -> dict:
    from moteur.meubles_photos import TAILLES

    l = json.loads(chemin.read_text(encoding="utf-8"))
    murs = []
    for m in l["murs"]:
        e = float(m["epaisseur"])
        if e < MUR_MIN or e > MUR_MAX:
            L = math.dist(m["debut"], m["fin"])
            murs.append({"id": m["id"], "epaisseur_m": round(e, 3), "longueur_m": round(L, 2),
                         "entre": pieces_de_part_et_d_autre(m, l["pieces"]), "statut": m.get("statut")})
    objets = []
    for o in l.get("meubles") or []:
        c = o.get("categorie")
        if c not in A_REGARDER or "dimensions" not in o:
            continue
        defaut = (TAILLES.get(c) or (None,))[0]
        prof = float(o["dimensions"][1])
        par_defaut = defaut is not None and abs(prof - float(defaut[1])) < 0.005
        objets.append({"id": o["id"], "sorte": c, "piece": o.get("piece"), "dimensions": o["dimensions"],
                       "profondeur_par_defaut": par_defaut, "source": (o.get("source") or "")[:70]})
    return {"logement": str(chemin), "murs_suspects": murs, "objets_a_regarder": objets}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for a in sys.argv[1:]:
        r = releve(Path(a))
        print(f"== {a}")
        print(f"   murs hors de {MUR_MIN:.2f}-{MUR_MAX:.2f} m : {len(r['murs_suspects'])}")
        for m in r["murs_suspects"]:
            print(f"     {m['id']:5s} {m['epaisseur_m']:.3f} m d'épaisseur, {m['longueur_m']:.2f} m de long, entre {m['entre'][0]} et {m['entre'][1]}")
        d = [o for o in r["objets_a_regarder"] if o["profondeur_par_defaut"]]
        print(f"   objets à la profondeur par défaut de leur sorte : {len(d)} sur {len(r['objets_a_regarder'])}")
        for o in d:
            print(f"     {o['id']:28s} {o['sorte']:20s} {o['piece']:14s} {o['dimensions']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
