r"""L'ATELIER DES MEUBLES (chantier 50, choix de NT du 18/12/2026 : « panneau dans Blender, par étapes »).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\preparer.py [essai] [logement]      (défaut : n93 app-004)

Prépare l'atelier d'UN logement, dans ..\atelya\atelier\<logement>\ :
- 3d\maquette.blend : la BASE du logement (sols, murs, plafonds, fenêtres, portes, cheminées, placards bâtis), refaite depuis
  l'essai donné, sans aucun meuble ;
- atelier.json : ce que lit le panneau (pièces et leur contour, photos du client et l'appareil de chacune, catalogue en images) ;
- et, à côté, « Atelier des meubles - <logement>.bat », le raccourci à double-cliquer : il ouvre la maquette dans le Blender du
  PC avec le panneau « Atelya » (outils\atelier\panneau.py). Rien n'est installé dans Blender ni dans Windows.

Ce que NT pose est écrit par le panneau dans meubles-poses.json (l'état) et gestes.json (chaque geste : les leçons d'Atelya).
Refaire la préparation ne touche pas à ces deux fichiers.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PC = RACINE.parent / "atelya"
SEMAINE = PC / "b2" / "semaine"
ATELIER = PC / "atelier"
BLENDER = PC / "blender-5.2.2" / "blender.exe"
BIBLIO = PC / "bibliotheque" / "meubles-abo"
PAR_SORTE = 40  # modèles proposés par sorte de meuble (les plus légers d'abord : ils s'ouvrent vite)
# l'ordre des sortes dans le panneau : les grands meubles d'abord
ORDRE = ("canape", "fauteuil", "table", "chaise", "table_basse", "table_d_appoint", "lit", "table_de_chevet", "commode",
         "rangement", "bibliotheque", "etagere_cubes", "meuble_tv", "bureau", "chaise_de_bureau", "banc", "tabouret_haut",
         "tapis", "lampadaire", "lampe", "suspension", "miroir", "tableau", "plante", "coussin", "vase", "horloge",
         "lit_superpose")


def catalogue() -> dict:
    from moteur import meubles as mb

    liste = mb.charger_liste(BIBLIO)
    fichiers = {p.stem: p for p in BIBLIO.glob("*/*.glb")}
    vignettes = BIBLIO / "vignettes"
    sortie = {}
    for cat in ORDRE:
        if cat not in mb.CATEGORIES or mb.CATEGORIES[cat][1] is None:
            continue
        choix = []
        for e in sorted(mb.candidats(cat, liste), key=lambda e: e.get("source_bytes") or 1e12):
            v = vignettes / f"{e['id']}-a.jpg"
            if e["id"] not in fichiers or not v.is_file():
                continue
            choix.append({"id": e["id"], "nom": (e.get("name") or "")[:80], "fichier": str(fichiers[e["id"]]),
                          "vignette": str(v), "taille": e.get("size_metres")})
            if len(choix) >= PAR_SORTE:
                break
        if choix:
            sortie[cat] = {"libelle": mb.CATEGORIES[cat][0], "modeles": choix}
    return sortie


# (21/12/2026) BlenderKit : l'atelier ouvre Blender avec le profil où le module est installé et où NT est connecté, à part du profil
# normal de Blender ; ses statistiques sont coupées avant l'ouverture. Sans ce dossier, l'atelier s'ouvre comme avant, sans BlenderKit.
BLENDKIT = ["setlocal", 'set "BK=%~dp0..\\essai-blendkit"', 'if not exist "%BK%\\profil\\extensions\\user_default\\blenderkit" goto sans_blendkit',
            '"%~dp0..\\.venv\\Scripts\\python.exe" "%~dp0..\\..\\atelya-code\\outils\\atelier\\blendkit_avant.py" "%BK%\\local"',
            'set "BLENDER_USER_RESOURCES=%BK%\\profil"', 'set "LOCALAPPDATA=%BK%\\local"', 'set "TEMP=%BK%\\local"', 'set "TMP=%BK%\\local"',
            ":sans_blendkit"]


def main() -> int:
    essai = sys.argv[1] if len(sys.argv) > 1 else "n93"
    L = sys.argv[2] if len(sys.argv) > 2 else "app-004"
    d = SEMAINE / essai / L
    ici = ATELIER / L
    (ici / "3d").mkdir(parents=True, exist_ok=True)
    from moteur.bati import est_de_la_base

    logement = json.loads((d / "logement-meuble.json").read_text(encoding="utf-8"))
    logement["meubles"] = [m for m in logement.get("meubles", []) if est_de_la_base(m)]
    base_f = ici / "logement-base.json"
    base_f.write_text(json.dumps(logement, ensure_ascii=False), encoding="utf-8")
    maquette = ici / "3d" / "maquette.blend"
    if not maquette.is_file() or "--refaire" in sys.argv:
        print(f"{L} : construction de la base (quelques minutes)…", flush=True)
        env = {**os.environ, "BLENDER": str(BLENDER), "PYTHONIOENCODING": "utf-8"}
        r = subprocess.run([sys.executable, "-m", "moteur.construire", str(base_f), str(ici / "3d"), "--sans-images"],
                           cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        (ici / "construction.log").write_text(r.stdout + r.stderr, encoding="utf-8")
        if r.returncode != 0 or not maquette.is_file():
            print(f"PLANTÉ : construction de la base (voir {ici / 'construction.log'})")
            return 1
    fiche = json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8"))
    cams = json.loads((d / "vues-blender" / "cameras-blender.json").read_text(encoding="utf-8"))
    dossier_photos = (RACINE / str(fiche.get("photos") or "")).resolve()
    modele = fiche.get("fichier", "{nom}.jpg")
    photos = {}
    for bloc in ("cameras", "a_verifier", "incertaines"):
        for n, c in (fiche.get(bloc) or {}).items():
            f = dossier_photos / modele.format(nom=n)
            if n in cams and f.is_file():
                photos[n] = {"fichier": str(f), "piece": c.get("piece"), "camera": cams[n]}
    pieces = [{"id": p["id"], "nom": p.get("nom") or p["id"], "contour": p["contour"], "niveau": float(p.get("niveau") or 0.0)}
              for p in logement["pieces"] if len(p.get("contour") or []) >= 3]
    cat = catalogue()
    atelier = {"logement": L, "essai": essai, "maquette": str(maquette), "hauteur_sous_plafond": logement.get("hauteur_sous_plafond"),
               "pieces": pieces, "photos": dict(sorted(photos.items())), "catalogue": cat,
               "poses": str(ici / "meubles-poses.json"), "gestes": str(ici / "gestes.json"),
               "objets": str(ici / "objets-des-photos.json")}
    # les trois suggestions de chaque meuble des photos, préparées ici pour que le clic réponde tout de suite
    (ici / "atelier.json").write_text(json.dumps(atelier, ensure_ascii=False, indent=1), encoding="utf-8")  # (les vues s'en servent)
    r = subprocess.run([sys.executable, str(RACINE / "outils" / "atelier" / "suggestions.py"), essai, L], cwd=RACINE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    print((r.stdout or "").strip()[-300:] or (r.stderr or "").strip()[-600:])
    (ici / "atelier.json").write_text(json.dumps(atelier, ensure_ascii=False, indent=1), encoding="utf-8")
    for outil in ("references.py", "contours.py"):  # les meubles découpés (3D Warehouse), et leurs contours sur la photo
        r = subprocess.run([sys.executable, str(RACINE / "outils" / "atelier" / outil), L], cwd=RACINE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        print((r.stdout or "").strip()[-300:] or (r.stderr or "").strip()[-600:])
    # le raccourci : chemins RELATIFS au raccourci (les accents du dossier ne passent pas partout)
    bat = ATELIER / f"Atelier des meubles - {L}.bat"
    # (18/12/2026) le raccourci ATTEND que l'atelier soit fermé, puis fabrique les meubles marqués « à fabriquer d'après la
    # photo » (outils/atelier/fabriquer.py : Blender fermé, 11 à 15 minutes par meuble) ; rien à fabriquer : il se ferme
    lignes = ["@echo off", "chcp 65001 >nul", "set PYTHONIOENCODING=utf-8", "title Atelya - atelier des meubles", ":ouvrir",
              "echo Ouverture de l'atelier des meubles (une minute)...",
              *BLENDKIT,
              f'start "" /wait "%~dp0..\\blender-5.2.2\\blender.exe" "%~dp0{L}\\3d\\maquette.blend" --python '
              f'"%~dp0..\\..\\atelya-code\\outils\\atelier\\panneau.py" -- "%~dp0{L}\\atelier.json"',
              "endlocal",
              f'"%~dp0..\\.venv\\Scripts\\python.exe" "%~dp0..\\..\\atelya-code\\outils\\atelier\\fabriquer.py" {L} --depuis-le-raccourci',
              "if %errorlevel%==10 goto ouvrir",  # « Fabriquer maintenant » : l'atelier se rouvre tout seul à la fin
              "if errorlevel 1 pause"]  # un plantage reste lisible au lieu de fermer la fenêtre
    bat.write_text("\r\n".join(lignes) + "\r\n", encoding="ascii", newline="")
    print(f"{L} : {len(pieces)} pièce(s), {len(photos)} photo(s), {len(cat)} sorte(s) de meubles, "
          f"{sum(len(c['modeles']) for c in cat.values())} modèle(s) → {ici}")
    print(f"à double-cliquer : {bat}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
