r"""LE JUGE DANS LE FILM : la photo du client à côté d'une image du FILM Unreal prise du même endroit (18/11/2026).

    python outils/unreal/vues_photos_unreal.py <dossier 3d> <nom> <fiche des caméras> <sortie> [--photos photo-01 photo-07]
        [--eclairage jour_voile] [--sans-export] [--sans-import] [--paquet <paquet déjà fait>] [options du film…]

Pourquoi : le produit d'Atelya est la cinématique et la visite dans Unreal, pas des images fixes de Blender (CLAUDE.md § 0).
On juge donc là où le client regardera : pour chaque photo du client, la caméra du film est posée à la place de l'appareil
(même endroit, même direction, même angle de champ, MÊME CADRE : moteur/juge_lumiere.cadre_du_film) et le film y tourne trois
images, avec les réglages du film (lumière, exposition du « photographe »). Les photos ne sont qu'un modèle pour comparer.
--paquet : reprendre un paquet pour Unreal déjà fait (essais de lumière sur la même maquette : rien n'est refait ni réimporté
si --sans-import). Les options inconnues ici sont passées telles quelles au film (outils/unreal/cinematique_unreal.py :
--moteur path_tracer, --force-ciel 2, --exposition-fixe -5…).
<dossier 3d> : la maquette faite par Atelya (maquette.blend, construction.json…) ; <nom> : nom court sans accent du niveau Unreal.
1. le paquet pour Unreal est refait (outils/unreal/exporter_pour_unreal.py), sauf --sans-export ;
2. pour chaque photo : un trajet immobile à la place de l'appareil, rendu par outils/unreal/cinematique_unreal.py (la maquette
   est importée au premier, sauf --sans-import) ;
3. <sortie>/vue-<photo>.png (l'image du film) et <sortie>/film-contre-photos.jpg (la photo | l'image du film).
L'éditeur Unreal doit être FERMÉ pendant le calcul. S'arrête au premier plantage.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.cadre_film import cadre_du_film  # noqa: E402  (module léger : pas de PyTorch dans ce script, il vit tout le tournage)

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seance_unreal  # noqa: E402  (Unreal ouvert UNE fois pour tout le tournage ; ATELYA_SEANCE=0 : l'ancienne manière)

STUDIO = Path("D:/Atelya-Unreal")
SCENES = {"jour_voile": "2 Jour voilé", "jour_soleil": "1 Jour ensoleillé"}
# Le coup d'œil vers le plafond (degrés au-dessus de l'horizontale) d'une vue sans mur blanc ; 0 = ne pas le faire
SONDE_PLAFOND = float(os.environ.get("ATELYA_SONDE_PLAFOND", "60"))
# les vues depuis la place des photos ouvrent les mêmes portes que le film entier (0 = seulement la porte du seuil, comme avant)
PORTES_COMME_LE_FILM = os.environ.get("ATELYA_PORTES_DES_VUES", "1") != "0"


def lancer(commande: list, journal: Path, quoi: str) -> None:
    r = subprocess.run([str(c) for c in commande], cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    with journal.open("a", encoding="utf-8") as f:
        f.write(f"\n===== {quoi}\n" + r.stdout + r.stderr)
    if r.returncode != 0:
        print(f"PLANTÉ : {quoi} (code {r.returncode}) : voir {journal}", flush=True)
        sys.exit(r.returncode or 1)


DECOR_A_PART = ("import json, sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); import decor_film; "
                "d = decor_film.decor_du_film(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5])); "
                "Path(sys.argv[6]).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')")


def decor_a_part(logement: Path, fiche: Path, eclairage: str, dossier_vues: Path, sortie: Path, code: str = DECOR_A_PART) -> dict:
    """Le décor du film (outils/unreal/decor_film.py) préparé dans un processus À PART, qui écrit `sortie` (decor.json) et rend
    toute sa mémoire avant que le film tourne. Jusqu'au 25/11/2026 il était préparé ici même, et ce script gardait 1 à 1,6 Go
    (réseaux, photos) pendant tout le rendu d'Unreal : le 25/11 le PC est tombé à 0,5 Go de mémoire libre pendant une vue du
    séjour d'app-001, et un tournage a planté le matin, mémoire pleine."""
    r = subprocess.run([sys.executable, "-c", code, str(Path(__file__).resolve().parent), str(logement), str(fiche), eclairage,
                        str(dossier_vues), str(sortie)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})  # (ses messages portent des accents et des flèches)
    if r.returncode != 0 or not sortie.is_file():
        print(f"PLANTÉ : décor du film (code {r.returncode}) : {(r.stderr or r.stdout).strip()[-800:]}", flush=True)
        sys.exit(r.returncode or 1)
    return json.loads(sortie.read_text(encoding="utf-8"))


def photographe_essais_max() -> int:
    from moteur import photographe
    return photographe.ESSAIS_MAX


def photographe_tolerance() -> float:
    from moteur import photographe
    return photographe.TOLERANCE


def pieces_sans_fenetre(logement: dict, tolerance: float = 0.4) -> list[str]:
    """Les pièces qui ne reçoivent pas le jour : aucune fenêtre ni porte-fenêtre sur leur pourtour (à `tolerance` près, comme
    moteur.realisateur.Scene.a_une_fenetre). Les placards n'en sont pas."""
    import numpy as np

    murs = {m["id"]: m for m in logement.get("murs", [])}
    centres = []
    for o in logement.get("ouvertures", []):
        m = murs.get(o.get("mur"))
        if m is None or o.get("type") not in ("fenetre", "porte_fenetre"):
            continue
        p, q = np.asarray(m["debut"], float), np.asarray(m["fin"], float)
        longueur = float(np.linalg.norm(q - p))
        if longueur > 1e-6:
            centres.append(p + (q - p) / longueur * (float(o.get("position", 0.0)) + float(o.get("largeur", 0.0)) / 2))
    sortie = []
    for piece in logement.get("pieces", []):
        if "placard" in str(piece.get("id", "")):
            continue
        contour = np.asarray(piece["contour"], float)
        eclairee = False
        for c in centres:
            for i in range(len(contour)):
                p, q = contour[i], contour[(i + 1) % len(contour)]
                t = float(np.clip(np.dot(c - p, q - p) / max(float(np.dot(q - p, q - p)), 1e-12), 0.0, 1.0))
                if float(np.linalg.norm(c - (p + t * (q - p)))) <= tolerance:
                    eclairee = True
                    break
            if eclairee:
                break
        if not eclairee:
            sortie.append(piece["id"])
    return sortie


def trajet_de_la_photo(d: dict, eclairage: str) -> dict:
    """Le trajet immobile qui met la caméra du film à la place de l'appareil de la photo, AU CADRE EXACT de la photo : l'appareil
    regarde à l'horizontale avec un horizon décalé dans l'image ; le film est tourné sur une image plus grande, centrée sur
    l'horizon, puis rogné au cadre de la photo (« rognage »). Jusqu'au 18/11/2026 la caméra était penchée vers le centre de la
    photo : cadrage plus plongeant, verticales qui fuyaient."""
    c = d["camera"]
    cadre = cadre_du_film(d)
    a = math.radians(float(c["cap"]))
    p0 = [float(c["x"]), float(c["y"]), float(c["z"]), float(c["cap"]), cadre["tangage"]]
    p1 = [p0[0] + 0.01 * math.cos(a), p0[1] + 0.01 * math.sin(a), *p0[2:]]  # un centimètre : immobile à l'œil
    return {"points": [p0, p1], "images": 3, "focale_mm": cadre["focale_mm"], "format": cadre["format"],
            "cadre": "photo", "rognage": cadre["rognage"], "scene": SCENES.get(eclairage, eclairage)}


def main() -> int:
    """Par défaut, Unreal est ouvert une fois pour toutes les préparations des vues (outils/unreal/seance_unreal.py : les rendus
    restent lancés à part, mêmes images qu'avant) et refermé à la fin, même après un plantage ; ATELYA_SEANCE=0 : Unreal est
    relancé pour chaque préparation aussi, comme avant le 29/11/2026."""
    ouverte_ici = []
    try:
        return _vues(lambda: ouverte_ici.append(seance_unreal.ouvrir_si_demandee()))
    finally:
        if any(ouverte_ici):
            seance_unreal.fermer()


def _vues(ouvrir_la_seance) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dossier_3d", type=Path)
    ap.add_argument("nom")
    ap.add_argument("fiche", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--photos", nargs="*")
    ap.add_argument("--eclairage", default="jour_voile")
    ap.add_argument("--sans-export", action="store_true")
    ap.add_argument("--sans-import", action="store_true")
    ap.add_argument("--paquet", type=Path, help="un paquet pour Unreal déjà fait (essais de lumière sur la même maquette)")
    ap.add_argument("--logement", type=Path,
                    help="le logement.json de la maquette : les vues sont tournées avec le DÉCOR du film entier (vraie vue par "
                         "les fenêtres d'après les photos de la fiche, balcons, vitre claire, ciel ; outils/unreal/decor_film.py)")
    ap.add_argument("--fiche-decor", type=Path,
                    help="la fiche des PHOTOS DU CLIENT d'où tirer la vue par les fenêtres, quand `fiche` ne donne que des places de "
                         "caméra (par exemple des instants d'un film) : sans elle, la vue serait tirée des images de `fiche`")
    ap.add_argument("--reglage-par-piece", action="store_true",
                    help="un seul réglage de clarté par pièce (celui de sa première vue réussie), les autres vues d'un rendu")
    a, pour_le_film = ap.parse_known_args()
    a.sortie.mkdir(parents=True, exist_ok=True)
    journal = a.sortie / "journal.txt"
    py = sys.executable
    paquet = a.paquet or a.sortie / "paquet"
    if not a.sans_export and a.paquet is None:
        debut = time.time()
        lancer([py, "outils/unreal/exporter_pour_unreal.py", a.dossier_3d, paquet], journal, "paquet pour Unreal")
        print(f"paquet pour Unreal fait en {time.time() - debut:.0f} s", flush=True)
    fiche = json.loads(a.fiche.read_text(encoding="utf-8"))
    cameras = {n: d for n, d in fiche["cameras"].items() if not a.photos or n in a.photos}
    importee = a.sans_import
    faites = []
    decor, logement = None, None
    if a.logement:
        # hors du dossier du paquet dans le studio : il est refait à chaque vue ; dans un processus à part (decor_a_part)
        a.sortie.mkdir(parents=True, exist_ok=True)
        decor = decor_a_part(a.logement, a.fiche_decor or a.fiche, a.eclairage, STUDIO / "Paquets" / "vues" / a.nom, a.sortie / "decor.json")
        # pour le juge (outils/unreal/juger_lumiere.py, la vue par les fenêtres) : le logement de la maquette et les meubles
        # que les photos montrent devant les fenêtres
        boites = STUDIO / "Paquets" / "vues" / a.nom / "meubles-devant-fenetres.json"
        (a.sortie / "contexte.json").write_text(json.dumps({
            "logement": str(a.logement.resolve()),
            "caches": json.loads(boites.read_text(encoding="utf-8"))["boites"] if boites.is_file() else {}}, ensure_ascii=False),
            encoding="utf-8")
        logement = json.loads(a.logement.read_text(encoding="utf-8"))
        # UNE PIÈCE SANS FENÊTRE A SON PLAFONNIER ALLUMÉ, comme dans le film entier (balade_unreal : « lampes_pieces ») et comme
        # sur la photo du client. Oublié ici jusqu'au 30/11/2026 : la salle d'eau d'app-002, filmée dans le noir, que le
        # photographe ne pouvait pas éclaircir (exposition à sa borne) — gris sale tant que ses murs étaient blancs, noire
        # une fois carrelés.
        sans_fenetre = pieces_sans_fenetre(logement)
        if sans_fenetre:
            decor["lampes_pieces"] = sans_fenetre
            (a.sortie / "decor.json").write_text(json.dumps(decor, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"pièces sans fenêtre, plafonnier allumé : {', '.join(sans_fenetre)}", flush=True)
        print(f"décor du film : {len(decor['vues_dehors'])} toile(s) de vraie vue, {len(decor['balcons'])} balcon(s), "
              f"ciel photographié {'oui' if decor['ciel_photo'] else 'non'}", flush=True)
    if logement is not None:
        # UNE CAMÉRA N'EST JAMAIS DANS UN MEUBLE NI DANS UN MUR (moteur/appareil_libre.py, 29/11/2026) : celle qui y tombe est
        # déplacée le moins possible jusqu'à une place libre d'où le regard n'est pas bouché ; les autres ne sont pas touchées
        from moteur import appareil_libre

        libres, raisons = appareil_libre.liberer_la_fiche({"cameras": cameras}, logement)
        cameras = libres["cameras"]
        for nom, raison in raisons.items():
            print(f"{nom} : la caméra du film n'est pas à la place de l'appareil : {raison}", flush=True)
    ouvrir_la_seance()  # (après le paquet et le décor : rien n'attend pendant qu'Unreal est ouvert)
    bilans: dict[str, dict] = {}

    def tourner(nom: str, d: dict, impose: list[str] | None = None, sonde: float | None = None) -> int:
        """`sonde` (degrés) : un COUP D'ŒIL VERS LE PLAFOND depuis la même place (l'appareil levé de cet angle), pour le seul
        réglage du photographe : son bilan est rangé sous « <nom>-plafond », aucune image n'est gardée."""
        nonlocal importee
        debut = time.time()
        trajet = a.sortie / (f"trajet-{nom}.json" if sonde is None else f"trajet-{nom}-plafond.json")
        le_trajet = trajet_de_la_photo(d, a.eclairage)
        if sonde is not None:
            for point in le_trajet["points"]:
                point[4] = float(sonde)
        trajet.write_text(json.dumps(le_trajet, ensure_ascii=False, indent=1), encoding="utf-8")
        suffixe = f"-{nom}" if sonde is None else f"-{nom}-plafond"
        du_decor = []
        if decor is not None:
            # la porte dont l'appareil occupe l'embrasure est OUVERTE (le photographe se tenait sur le seuil) : sinon son
            # battant fermé cache l'image (moteur/cinema/navigation.portes_du_seuil)
            # PORTES COMME DANS LE FILM (30/11/2026) : en plus, les portes que le film entier ouvre (entre deux pièces que
            # l'on montre) sont ouvertes ici aussi, sauf celle dont le battant boucherait la vue de l'appareil : c'est ce que
            # le client verra, et ce que les photos montrent presque toujours (navigation.portes_pour_une_photo)
            from moteur.cinema.navigation import portes_du_seuil, portes_pour_une_photo

            choisir = portes_pour_une_photo if PORTES_COMME_LE_FILM else portes_du_seuil
            portes = choisir(logement, float(d["camera"]["x"]), float(d["camera"]["y"]), cap=float(d["camera"]["cap"]))
            reglage = a.sortie / ("decor.json" if not portes else f"decor-{nom}.json")
            if portes:
                reglage.write_text(json.dumps({**decor, "portes_ouvertes": portes}, ensure_ascii=False, indent=1), encoding="utf-8")
                print(f"{nom} : porte(s) ouverte(s) : {[p['id'] for p in portes]}", flush=True)
            du_decor = ["--reglage-fichier", str(reglage.resolve())]
        lancer([py, "outils/unreal/cinematique_unreal.py", paquet, a.nom, trajet, "--eclairages", a.eclairage, f"--suffixe={suffixe}"]
               + (["--sans-import"] if importee else []) + du_decor + pour_le_film + (impose or []), journal,
               f"film depuis la place de {nom}" + (" (réglage de sa pièce)" if impose else ""))
        importee = True
        dossiers = [p for p in (STUDIO / "Paquets" / "rendus" / a.nom).glob(f"*{suffixe}") if p.stat().st_mtime >= debut - 1
                    and list(p.glob("image-*.png"))]
        if not dossiers:
            print(f"PLANTÉ : aucune image du film pour {nom} : voir {journal}", flush=True)
            return 1
        rendu = max(dossiers, key=lambda p: p.stat().st_mtime)
        images = sorted(rendu.glob("image-*.png"))
        if not impose and (rendu / "rendu-unreal.json").is_file():
            bilans[nom if sonde is None else f"{nom}-plafond"] = json.loads((rendu / "rendu-unreal.json").read_text(encoding="utf-8"))
        if sonde is not None:
            return 0
        from moteur.images import ecrire_image, lire_image

        x, y, w, h = json.loads(trajet.read_text(encoding="utf-8"))["rognage"]
        grande = lire_image(images[len(images) // 2])
        if grande is None or grande.shape[0] < y + h or grande.shape[1] < x + w:
            print(f"PLANTÉ : image du film de {nom} illisible ou trop petite pour le cadre de la photo : voir {journal}", flush=True)
            return 1
        ecrire_image(a.sortie / f"vue-{nom}.png", grande[y:y + h, x:x + w])
        if nom not in faites:
            faites.append(nom)
        print(f"{nom} : image du film prise en {time.time() - debut:.0f} s", flush=True)
        return 0

    # UN RÉGLAGE DE CLARTÉ PAR PIÈCE (--reglage-par-piece, 22/12/2026) : la première vue réussie d'une pièce donne son
    # exposition et sa couleur aux suivantes, prises d'un seul rendu au lieu de 2 ou 3 essais (le réglage prenait 58 % du
    # temps : 23 min sur 41 pour 18 vues d'app-004). Comme un photographe qui ne refait pas sa mesure à chaque pas.
    regle_de: dict[str, dict] = {}
    for nom, d in cameras.items():
        impose = None
        piece = (d.get("piece") or None) if a.reglage_par_piece else None
        if piece in regle_de:
            c = regle_de[piece]
            impose = [f"--exposition-fixe={c['exposition_unreal']:.3f}", "--gain-fixe=" + ",".join(f"{g:.4f}" for g in c["gain"])]
            print(f"{nom} : réglage de clarté de sa pièce ({piece}, exposition {c['exposition_unreal']:+.2f})", flush=True)
        if tourner(nom, d, impose):
            return 1
        if piece and piece not in regle_de and nom in bilans and bilans[nom].get("controles"):
            e = bilans[nom].get("essais") or []
            if not (len(e) >= photographe_essais_max() and abs(e[-1]["correction"]) > photographe_tolerance()):
                regle_de[piece] = bilans[nom]["controles"][-1]
    # UNE VUE QUE LE PHOTOGRAPHE N'A PAS SU RÉGLER PREND LE RÉGLAGE DE SA PIÈCE (29/11/2026). Le photographe règle l'exposition
    # et la couleur sur les murs qu'il voit ; dans une vue presque sans mur (cuisine d'app-004, photo 05 : des meubles plein
    # cadre, un bout de mur à l'ombre), il n'arrive pas à tomber juste (5 essais, exposition à sa borne) et l'image sort
    # brûlée et jaune. Un vrai photographe garde alors le réglage de la pièce : ici la médiane des vues RÉUSSIES de la même
    # pièce (à défaut, du logement). Une vue réglée normalement n'est jamais touchée.
    from moteur import photographe

    def en_echec(b: dict) -> bool:
        e = b.get("essais") or []
        return len(e) >= photographe.ESSAIS_MAX and abs(e[-1]["correction"]) > photographe.TOLERANCE

    def piece_de_la_vue(nom: str):
        e = cameras[nom]
        if e.get("piece"):
            return e["piece"]
        if logement is None:
            return None
        from moteur.sol_a_plat import piece_de

        cam = e.get("camera") or e
        p = piece_de([float(cam["x"]), float(cam["y"])], logement.get("pieces", []))
        return None if p is None else p["id"]

    reussies = [n for n in faites if n in bilans and not en_echec(bilans[n]) and bilans[n].get("controles")]
    for nom in [n for n in faites if n in bilans and en_echec(bilans[n])]:
        memes = [n for n in reussies if piece_de_la_vue(nom) is not None and piece_de_la_vue(n) == piece_de_la_vue(nom)]
        memes = memes if len(memes) >= 2 else []  # (une seule vue de la pièce, un gros plan par exemple, ne fait pas un réglage)
        # LE PLAFOND DE SA PIÈCE (30/11/2026) : sans autre vue réglée de la même pièce, le photographe lève l'appareil vers le
        # plafond, depuis la même place, et se règle dessus. Une salle d'eau SANS FENÊTRE aux murs entièrement carrelés
        # (app-002) n'a plus aucun mur blanc : avec le réglage du reste du logement, éclairé par le jour, elle sortait NOIRE.
        plafond = None
        if not memes and SONDE_PLAFOND and tourner(nom, cameras[nom], sonde=SONDE_PLAFOND) == 0:
            b = bilans.get(f"{nom}-plafond")
            if b and not en_echec(b) and b.get("controles"):
                plafond = b["controles"][-1]
        if plafond is None and not reussies:
            print(f"{nom} : le photographe n'a pas su régler cette vue (ni sur son plafond), et aucune autre vue n'est réglée : "
                  "gardée telle quelle", flush=True)
            continue
        source = memes or reussies
        derniers = [plafond] if plafond else [bilans[n]["controles"][-1] for n in source]
        exposition = float(np.median([c["exposition_unreal"] for c in derniers]))
        gain = [float(np.median([c["gain"][k] for c in derniers])) for k in range(3)]
        print(f"{nom} : le photographe n'a pas su régler cette vue (presque pas de mur) : elle prend le réglage "
              + (f"du PLAFOND de sa pièce (exposition {exposition:+.2f})" if plafond else
                 f"{'de sa pièce' if memes else 'du logement'} ({len(source)} vue(s) : exposition {exposition:+.2f})"), flush=True)
        if tourner(nom, cameras[nom], [f"--exposition-fixe={exposition:.3f}", "--gain-fixe=" + ",".join(f"{g:.4f}" for g in gain)]):
            return 1
    # la planche : la photo | l'image du film
    import cv2

    from moteur.images import ecrire_image, lire_image

    largeur, lignes = 760, []
    for nom in faites:
        photo = lire_image(RACINE / fiche["photos"] / fiche.get("fichier", "{nom}.png").format(nom=nom))
        film = lire_image(a.sortie / f"vue-{nom}.png")
        if photo is None or film is None:  # une vue sans photo du client (une place du film, un regard de côté) : pas de paire
            continue
        h = int(round(photo.shape[0] * largeur / photo.shape[1]))
        paire = np.concatenate([cv2.resize(photo, (largeur, h), interpolation=cv2.INTER_AREA), np.full((h, 10, 3), 255, np.uint8),
                                cv2.resize(film, (largeur, h), interpolation=cv2.INTER_AREA)], 1)
        bandeau = np.full((30, paire.shape[1], 3), 255, np.uint8)
        cv2.putText(bandeau, f"{a.nom}  {nom}", (6, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (90, 90, 90), 1, cv2.LINE_AA)
        lignes += [bandeau, paire]
    if lignes:
        titre = np.full((44, lignes[0].shape[1], 3), 255, np.uint8)
        cv2.putText(titre, "la photo du client (le modele)", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2, cv2.LINE_AA)
        cv2.putText(titre, "l'image du FILM Unreal, prise du meme endroit", (largeur + 16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2, cv2.LINE_AA)
        ecrire_image(a.sortie / "film-contre-photos.jpg", np.concatenate([titre] + lignes, 0))
        print(f"planche : {a.sortie / 'film-contre-photos.jpg'}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
