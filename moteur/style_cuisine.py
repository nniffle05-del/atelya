"""LE STYLE DE LA CUISINE lu sur les photos (3/12/2026, semaine en autonomie ; NT : « les cuisines […] vraiment horribles »).

La lecture des photos dit, pour une photo de cuisine, `cuisine` = {"facade": "lisse" | "cadre" | "laquee" | "vitree",
"poignees": "barres" | "boutons" | "profil" | "aucune", "plan": un mot de couleur (« bois clair », « noir », « blanc »…)}.
Atelya donne ce style à tous les éléments de cuisine de la pièce de la photo (et de l'espace ouvert sur elle) ; quand plusieurs
photos le disent, chaque trait est celui que disent le plus de photos. Blender (moteur/blender/cuisine.py) dessine les façades,
les poignées et le plan de travail d'après lui ; sans style lu, un style courant.
"""
from __future__ import annotations

from collections import Counter

VERSION = "0.1.0"
FACADES = ("lisse", "cadre", "laquee", "vitree")
POIGNEES = ("barres", "boutons", "profil", "aucune")
CUISINE = ("meuble_cuisine_bas", "meuble_cuisine_haut", "colonne_cuisine", "ilot")


def style_valide(s) -> dict:
    """Ne garde que les traits connus."""
    if not isinstance(s, dict):
        return {}
    r = {}
    if s.get("facade") in FACADES:
        r["facade"] = s["facade"]
    if s.get("poignees") in POIGNEES:
        r["poignees"] = s["poignees"]
    if isinstance(s.get("plan"), str) and s["plan"].strip():
        r["plan"] = s["plan"].strip().lower()
    return r


def styles_par_piece(lecture: dict, fiche: dict) -> dict[str, dict]:
    """{pièce: style} d'après les photos placées dont la lecture dit un style ; trait par trait, le plus dit."""
    votes: dict[str, dict[str, Counter]] = {}
    for nom, f in (lecture.get("photos") or {}).items():
        s = style_valide(f.get("cuisine"))
        piece = ((fiche.get("cameras") or {}).get(nom) or {}).get("piece")
        if not s or not piece:
            continue
        v = votes.setdefault(piece, {})
        for k, val in s.items():
            v.setdefault(k, Counter())[val] += 1
    return {p: {k: c.most_common(1)[0][0] for k, c in v.items()} for p, v in votes.items()}


def appliquer(logement: dict, lecture: dict, fiche: dict, ouverts: dict[str, set] | None = None) -> int:
    """Donne le champ `cuisine` aux éléments de cuisine du logement ; rend combien en ont reçu un."""
    styles = styles_par_piece(lecture, fiche)
    if not styles:
        return 0
    n = 0
    for m in logement.get("meubles") or []:
        if m.get("categorie") not in CUISINE or m.get("cuisine"):
            continue
        pieces = [m.get("piece")] + sorted((ouverts or {}).get(m.get("piece"), set()) - {m.get("piece")})
        s = next((styles[p] for p in pieces if p in styles), None)
        if s:
            m["cuisine"] = dict(s)
            n += 1
    return n
