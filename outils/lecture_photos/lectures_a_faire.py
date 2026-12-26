r"""LES LECTURES À FAIRE (30/11/2026, semaine en autonomie, point 1) : la chaîne dit ELLE-MÊME ce qui attend d'être lu.

    ..\atelya\.venv\Scripts\python.exe outils\lecture_photos\lectures_a_faire.py <logement.json> <fiche des photos placées> <dossier de lecture> [--sans-preparer]

Pourquoi : à l'état des lieux du 29/11/2026, la salle d'eau d'app-002 est sortie VIDE et ses placards absents parce que quatre
de ses photos n'avaient jamais été lues ; personne ne l'avait vu, car la préparation et l'écriture des lectures étaient des
commandes à la main, faites une fois sur les seules photos des anciens relevés. Ici, pour CHAQUE photo placée :
- la lecture des OBJETS (lecture.json, moteur/lecture_photos.py) : la photo est-elle lue ? Sinon ses rectangles numérotés sont
  préparés dans <dossier>/envoi (outils/lecture_photos/preparer_photos.py) ;
- la lecture des FENÊTRES (vitrages.json, moteur/vitrages.py) : chaque fenêtre que la photo montre (d'après le plan et la
  place de l'appareil) est-elle lue ? Sinon ses images agrandies sont préparées dans <dossier>/envoi-vitrages, liste dans
  a-lire.json ;
- la lecture des PORTES (portes.json, moteur/portes_photos.py ; décision de NT, 26/12/2026) : chaque photo qui peut montrer une porte
  est-elle lue (« tour » : où est le battant, sa couleur), et chaque battant trouvé a-t-il son « dessin » (panneaux, poignée) ? Sinon
  les images sont préparées dans <dossier>/envoi-portes (a-lire.json, puis dessin.json ; outils/lecture_photos/preparer_portes.py) ;
- la lecture des MOULURES (moulures.json, moteur/moulures_photos.py ; décision de NT, 26/12/2026) : chaque pièce où une photo a été
  prise a-t-elle la sienne (corniche, plinthe, murs, plafond) ? Sinon l'angle de ses murs et de son plafond est déplié dans
  <dossier>/envoi-moulures (liste.json ; outils/lecture_photos/preparer_moulures.py). Rien de lisible : {"note": "…"} suffit. Une rosace y a été
  vue : chaque photo qui la montre est agrandie là, pour que l'œil dise ce qui la cache (relief_rosace.py montrer).
Écrit <dossier>/lectures-a-faire.json ({"photos": […], "fenetres": [{"photo", "baie"}, …], "portes": [{"photo", "quoi"}, …], "moulures": [pièce, …],
"rosaces": [{"piece", "rosace", "photo", "image"}, …]}) et le dit. Code de sortie :
0 = tout est lu ; 4 = des lectures attendent (rien n'est planté : c'est une demande de lecture). Au lancement, c'est ici que
le service de lecture sera appelé ; aujourd'hui Claude lit dans la conversation (verites/<logement>/lecture_des_photos.py et
lecture_des_vitrages.py, puis ecrire_lecture.py et ecrire_vitrages.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

A_LIRE = 4  # le code de sortie « des lectures attendent »


def etat(logement_json: Path, fiche_json: Path, dossier: Path, preparer: bool = True) -> dict:
    """Ce qui manque aux lectures de ce logement ; prépare (sauf `preparer=False`) ce qu'il faut montrer au lecteur."""
    fiche = json.loads(fiche_json.read_text(encoding="utf-8"))
    placees = list(fiche["cameras"])
    dossier.mkdir(parents=True, exist_ok=True)

    # 1. les objets de chaque photo
    lecture_f = dossier / "lecture.json"
    lues = set(json.loads(lecture_f.read_text(encoding="utf-8"))["photos"]) if lecture_f.is_file() else set()
    photos = [n for n in placees if n not in lues]
    sans_envoi = {n for n in photos if not (dossier / "envoi" / f"{n}.json").is_file()}
    if sans_envoi and preparer:
        import preparer_photos  # le détecteur (carte graphique) n'est chargé que s'il y a quelque chose à préparer
        preparer_photos.preparer(fiche, dossier / "envoi", sans_envoi)

    # 2. les fenêtres que chaque photo montre
    import preparer_vitrages
    logement = json.loads(logement_json.read_text(encoding="utf-8"))
    montrees = preparer_vitrages.cadres(logement, fiche, fiche_json.parent, voilees=True)
    vitrages_f = dossier / "vitrages.json"
    deja = json.loads(vitrages_f.read_text(encoding="utf-8")).get("photos", {}) if vitrages_f.is_file() else {}
    lues_f = {(p, f["baie"]) for p, fs in deja.items() for f in fs}
    fenetres = [{"photo": c["photo"], "baie": c["baie"], "trou": c["trou"], **({"voilee": True} if c.get("voilee") else {})}
                for c in montrees if (c["photo"], c["baie"]) not in lues_f]
    if fenetres and preparer:
        preparer_vitrages.preparer(logement_json, fiche_json, dossier / "envoi-vitrages",
                                   seulement={(f["photo"], f["baie"]) for f in fenetres}, nom_de_la_liste="a-lire.json")

    # 3. les portes : leur tour sur la photo, puis leur dessin sur le battant redressé
    import preparer_portes
    from moteur.portes_photos import a_redresser
    portes_f = dossier / "portes.json"
    lues_p = json.loads(portes_f.read_text(encoding="utf-8")).get("photos") or {} if portes_f.is_file() else {}
    tours = [p for p in preparer_portes.photos_a_portes(logement, fiche) if p not in lues_p]
    dessins = [(p, f["porte"]) for p, fs in lues_p.items() for f in fs if a_redresser(f)]
    if tours and preparer:
        preparer_portes.preparer(logement_json, fiche_json, dossier / "envoi-portes", seulement=set(tours), nom_de_la_liste="a-lire.json")
    if dessins and preparer:
        preparer_portes.redresser(logement_json, fiche_json, portes_f, dossier / "envoi-portes", seulement=set(dessins))
    portes = [{"photo": p, "quoi": "tour"} for p in tours] + [{"photo": p, "porte": o, "quoi": "dessin"} for p, o in dessins]

    # 4. les moulures de chaque pièce photographiée
    import preparer_moulures
    moulures_f = dossier / "moulures.json"
    lecture_m = json.loads(moulures_f.read_text(encoding="utf-8")) if moulures_f.is_file() else {}
    moulures = [p for p in preparer_moulures.pieces_photographiees(logement, fiche) if p not in (lecture_m.get("pieces") or {})]
    if moulures and preparer:
        preparer_moulures.preparer(logement_json, fiche_json, dossier / "envoi-moulures", set(moulures))
    import relief_rosace
    rosaces = relief_rosace.a_lire(lecture_m)
    if rosaces and preparer:
        rosaces = relief_rosace.montrer(logement_json, fiche_json, moulures_f, dossier / "envoi-moulures")

    res = {"photos_placees": len(placees), "photos": photos, "fenetres_montrees": len(montrees), "fenetres": fenetres, "portes": portes,
           "moulures": moulures, "rosaces": rosaces}
    (dossier / "lectures-a-faire.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def main() -> int:
    arguments = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(arguments) != 3:
        print(__doc__)
        return 2
    res = etat(Path(arguments[0]), Path(arguments[1]), Path(arguments[2]), preparer="--sans-preparer" not in sys.argv)
    print(f"photos placées : {res['photos_placees']} ; photos à lire : {len(res['photos'])}"
          + (f" ({', '.join(res['photos'])})" if res["photos"] else ""))
    print(f"fenêtres montrées par les photos : {res['fenetres_montrees']} ; fenêtres à lire : {len(res['fenetres'])}"
          + (" (" + ", ".join(f"{f['photo']} {f['baie']}" for f in res["fenetres"]) + ")" if res["fenetres"] else ""))
    print(f"portes à lire : {len(res['portes'])}"
          + (" (" + ", ".join(f"{p['photo']} {p.get('porte', '')}".strip() for p in res["portes"]) + ")" if res["portes"] else ""))
    print(f"pièces dont les moulures sont à lire : {len(res['moulures'])}" + (f" ({', '.join(res['moulures'])})" if res["moulures"] else ""))
    print(f"rosaces dont ce qui les cache est à lire : {len(res['rosaces'])}"
          + (" (" + ", ".join(f"{r['piece']} {r['photo']}" for r in res["rosaces"]) + ")" if res["rosaces"] else ""))
    if any(res[quoi] for quoi in ("photos", "fenetres", "portes", "moulures", "rosaces")):
        print(f"LECTURES ATTENDUES : voir {Path(arguments[2]) / 'lectures-a-faire.json'}")
        return A_LIRE
    print("toutes les photos placées, leurs fenêtres, leurs portes et leurs moulures sont lues")
    return 0


if __name__ == "__main__":
    sys.exit(main())
