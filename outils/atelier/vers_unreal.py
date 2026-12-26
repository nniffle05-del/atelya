"""Le logement meublé dans l'atelier devient un paquet pour Unreal, en une commande (21/12/2026).

    python outils/atelier/vers_unreal.py <dossier de l'atelier d'un logement> <dossier de sortie> [--depuis maquette|meubles|paquet]

1. LE LOGEMENT : `logement-base.json` + les cloisons ajoutées (de vrais murs, statut « ajoute ») + les meubles et la cuisine posés
   (rubrique « atelier » ; après l'étape des meubles, s'y ajoute la boîte de chaque meuble posé, pour la caméra du film), et ses portes
   et ses moulures dessinées d'après les photos (moteur/dessin_portes.py, moteur/moulures_photos.py) → <sortie>/logement-meuble.json ;
2. LA MAQUETTE : le moteur reconstruit le logement (moteur/construire.py), cloisons, plinthes et vue par les fenêtres comprises ;
3. LES MEUBLES : le panneau de l'atelier y repose tout, avec les retouches, puis les matières sont rendues lisibles par glTF ;
4. LE PAQUET : outils/unreal/exporter_pour_unreal.py → <sortie>/export.
Le dossier de l'atelier n'est que LU : ses fichiers sont recopiés dans la sortie avant de servir."""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
ICI = Path(__file__).resolve().parent
ETAPES = ("logement", "maquette", "meubles", "paquet")
PRES = 0.06  # un bout de cloison à moins de 6 cm de la face d'un mur s'y raccorde


def raccorder(p, murs):
    """Le bout `p` d'une cloison, amené sur l'axe du mur qu'il touche (comme les autres murs du plan)."""
    x, y = p
    for m in murs:
        (ax, ay), (bx, by) = m["debut"], m["fin"]
        long = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / long, (by - ay) / long
        t = (x - ax) * ux + (y - ay) * uy
        ecart = (x - ax) * -uy + (y - ay) * ux
        if -0.02 <= t <= long + 0.02 and abs(ecart) <= m["epaisseur"] / 2 + PRES:
            return [round(ax + t * ux, 4), round(ay + t * uy, 4)]
    return [round(x, 4), round(y, 4)]


def cloison_en_mur(c, rang, murs):
    a, b = (raccorder(p, murs) for p in c["extremites"])
    m = {"id": f"M_ajoutee_{rang}", "debut": a, "fin": b, "epaisseur": round(c["epaisseur"], 4), "statut": "ajoute",
         "source": "cloison ajoutée à la main dans l'atelier des meubles"}
    return m | ({"hauteur": round(c["hauteur"], 4)} if c.get("hauteur") else {})


def logement_meuble(base, cloisons, poses, cuisine):
    """Le logement complet. `base` n'est pas modifié. Une cloison basse garde sa hauteur ; pleine hauteur : celle du plafond."""
    d = json.loads(json.dumps(base))
    hsp = d["hauteur_sous_plafond"]
    ajoutees = [cloison_en_mur({**c, "hauteur": None if abs(c.get("hauteur", hsp) - hsp) < 0.02 else c["hauteur"]}, i, base["murs"])
                for i, c in enumerate(cloisons, 1)]
    d["murs"] += ajoutees
    d["atelier"] = {"meubles": poses, "cuisine": cuisine}
    return d


# CE QUE LA CHAÎNE A LU SUR LES PHOTOS, rangé à côté du logement (22/12/2026). Avant, seul le logement passait : la vue par les
# fenêtres ne trouvait ni la fiche des photos placées (vue absente de la maquette Blender) ni la lecture des fenêtres
# (vitrages.json : chaque photo ne peint la vue que par ses vitres nues, F2 validé par NT le 20/11) ; les films 1 et 2
# d'app-004 avaient ainsi des montants, un battant et un pan de rideau peints dans la vue.
A_COTE_DU_LOGEMENT = ("vitrages.json", "cameras-photos-affinees.json", "cameras-photos-seul.json", "cameras-photos.json")


def dossier_de_la_chaine(fiche_atelier: dict) -> Path | None:
    """Le dossier de la chaîne d'où vient le logement de l'atelier (b2/semaine/<essai>/<logement>), ou None."""
    if not fiche_atelier.get("essai") or not fiche_atelier.get("logement"):
        return None
    d = RACINE.parent / "atelya" / "b2" / "semaine" / fiche_atelier["essai"] / fiche_atelier["logement"]
    return d if d.is_dir() else None


def fichiers_de_la_chaine(chaine: Path | None, sortie: Path) -> list[str]:
    """Recopie à côté du logement meublé ce que la chaîne a lu sur les photos. Rend les noms recopiés. S'ARRÊTE si les photos
    sont placées sans lecture de leurs fenêtres : la vue serait peinte avec les montants et les rideaux."""
    if chaine is None:
        return []
    copies = []
    for nom in A_COTE_DU_LOGEMENT:
        if (chaine / nom).is_file():
            shutil.copy2(chaine / nom, sortie / nom)
            copies.append(nom)
    if any(n.startswith("cameras-photos") for n in copies) and "vitrages.json" not in copies:
        raise SystemExit(f"PLANTÉ : {chaine} a des photos placées mais pas la lecture de leurs fenêtres (vitrages.json) : "
                         "la vue par les fenêtres serait peinte avec les montants et les rideaux. Faire la lecture d'abord.")
    return copies


def dessiner_les_portes(d: dict, fiche_atelier: dict, sortie: Path, journal=print) -> dict:
    """Le logement avec ses portes dessinées d'après les photos (décision de NT, 26/12/2026). Un logement déjà meublé dans l'atelier a été
    construit avant la lecture de ses portes : sa maquette est refaite ici, donc ses portes aussi, sans toucher aux meubles. Sans lecture,
    les portes déjà dessinées par la chaîne restent ; s'il n'y en a pas, ce sont des portes courantes."""
    sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
    import poser_portes_lues

    lues = RACINE.parent / "atelya" / "lectures-photos" / str(fiche_atelier.get("logement") or "") / "portes.json"
    cameras = next((sortie / n for n in A_COTE_DU_LOGEMENT if n.startswith("cameras-photos") and (sortie / n).is_file()), None)
    if lues.is_file() and cameras is not None:
        return poser_portes_lues.poser(d, cameras, lues, journal=journal)[0]
    if any(o.get("dessin_porte") for o in d.get("ouvertures", [])):
        return d
    return poser_portes_lues.poser(d, sortie, None, journal=journal)[0]


def dessiner_les_moulures(d: dict, fiche_atelier: dict, journal=print) -> dict:
    """Le logement avec ses moulures dessinées d'après les photos : même raison que ses portes (la corniche d'app-004 n'est que dans la maquette de
    l'atelier, et celle-ci est refaite ici). La lecture ne dit que ce que NT a accepté pour ce logement ; outils/lecture_photos/finir_moulures.py en a mesuré
    les tailles. Sans lecture : celles que la chaîne a posées."""
    sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
    import finir_moulures
    import poser_moulures_lues

    dossier = RACINE.parent / "atelya" / "lectures-photos" / str(fiche_atelier.get("logement") or "")
    lues, finies = dossier / finir_moulures.LUE, dossier / finir_moulures.FINIES
    if lues.is_file() and not finies.is_file():
        raise SystemExit(f"PLANTÉ : les moulures de {lues} ne sont pas mesurées ; lancer d'abord outils/lecture_photos/finir_moulures.py sur ce logement.")
    return poser_moulures_lues.poser(d, finies, journal=journal)[0] if lues.is_file() else d


def _lire(f, cle):
    return json.loads(f.read_text(encoding="utf-8")).get(cle, []) if f.is_file() else []


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("atelier")
    p.add_argument("sortie")
    p.add_argument("--depuis", choices=ETAPES, default="logement")
    p.add_argument("--verifier", action="store_true")
    a = p.parse_args()
    from moteur.construire import construire, lancer_blender
    from moteur.logement import charger_logement

    source, sortie = Path(a.atelier).resolve(), Path(a.sortie).resolve()
    copie, d3 = sortie / "atelier", sortie / "3d"
    copie.mkdir(parents=True, exist_ok=True)
    reste, debut = ETAPES[ETAPES.index(a.depuis):], time.time()

    def dit(texte):
        print(f"[{time.time() - debut:5.0f} s] {texte}", flush=True)

    os.environ.setdefault("BLENDER", str(RACINE.parent / "atelya" / "blender-5.2.2" / "blender.exe"))
    if "logement" in reste:
        for f in source.glob("*.json"):
            shutil.copy2(f, copie / f.name)
        if (source / "retouches").is_dir():
            shutil.copytree(source / "retouches", copie / "retouches", dirs_exist_ok=True)
        base = json.loads((copie / "logement-base.json").read_text(encoding="utf-8"))
        d = logement_meuble(base, _lire(copie / "cloisons-ajoutees.json", "cloisons"), _lire(copie / "meubles-poses.json", "meubles"),
                            _lire(copie / "cuisine-ajoutee.json", "cuisine"))
        fiche_atelier = json.loads((copie / "atelier.json").read_text(encoding="utf-8"))
        copies = fichiers_de_la_chaine(dossier_de_la_chaine(fiche_atelier), sortie)
        dit(f"lu sur les photos, recopié à côté du logement : {', '.join(copies) or 'rien'}")
        d = dessiner_les_portes(d, fiche_atelier, sortie, journal=lambda s: dit("porte " + s))
        d = dessiner_les_moulures(d, fiche_atelier, journal=lambda s: dit("moulure : " + s))
        (sortie / "logement-meuble.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        charger_logement(sortie / "logement-meuble.json")
        dit(f"logement : {len(d['murs']) - len(base['murs'])} cloison(s) ajoutée(s) au plan, {len(d['atelier']['meubles'])} meubles, "
            f"{len(d['atelier']['cuisine'])} éléments de cuisine")
    if "maquette" in reste:
        construire(sortie / "logement-meuble.json", d3)
        shutil.copy2(d3 / "maquette.blend", d3 / "maquette-sans-meubles.blend")
        dit("maquette reconstruite")
    if "meubles" in reste:
        if (d3 / "maquette-sans-meubles.blend").is_file():
            shutil.copy2(d3 / "maquette-sans-meubles.blend", d3 / "maquette.blend")
        fiche = json.loads((copie / "atelier.json").read_text(encoding="utf-8"))
        fiche.update(maquette=str(d3 / "maquette.blend"), poses=str(copie / "meubles-poses.json"), gestes=str(copie / "gestes.json"),
                     objets=str(copie / "objets-des-photos.json"))
        (copie / "atelier.json").write_text(json.dumps(fiche, ensure_ascii=False, indent=1), encoding="utf-8")
        cl = copie / "cloisons-ajoutees.json"
        if cl.is_file():  # (elles sont déjà dans les murs)
            cl.replace(copie / "cloisons-devenues-des-murs.json")
        remettre = str(ICI / "remettre_les_meubles.py")
        lancer_blender(str(d3 / "maquette.blend"), "--python", remettre, "--python", str(ICI / "panneau.py"), "--python", remettre,
                       "--", str(copie / "atelier.json"))
        bilan = json.loads((copie / "meubles-remis.json").read_text(encoding="utf-8"))
        dit(f"meubles remis : {bilan['poses']} sur {bilan['voulus']}")
        if bilan["manquants"]:
            print(f"PLANTÉ : meubles manquants : {bilan['manquants']}")
            return 1
        # la boîte de chaque meuble posé, mesurée dans Blender, entre au logement : la caméra du film les contourne
        lm = sortie / "logement-meuble.json"
        d = json.loads(lm.read_text(encoding="utf-8"))
        voulus = {m["meuble"]: m for m in d.get("atelier", {}).get("meubles", []) + d.get("atelier", {}).get("cuisine", [])}
        d.setdefault("atelier", {})["boites"] = [b | {k: voulus[b["meuble"]][k] for k in ("piece", "sorte")
                                                      if k in voulus.get(b["meuble"], {})} for b in bilan.get("boites", [])]
        lm.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        dit(f"boîtes des meubles écrites au logement : {len(d['atelier']['boites'])}")
    if "paquet" in reste:
        r = subprocess.run([sys.executable, "-X", "utf8", str(RACINE / "outils" / "unreal" / "exporter_pour_unreal.py"), str(d3),
                            str(sortie / "export"), *(["--verifier"] if a.verifier else [])], cwd=RACINE)
        if r.returncode:
            print("PLANTÉ : export du paquet")
            return r.returncode
        dit(f"paquet prêt : {sortie / 'export'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
