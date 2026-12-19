r"""FABRIQUER UN MEUBLE D'APRÈS LA PHOTO DU CLIENT, EN DIFFÉRÉ (choix de NT du 18/12/2026, « Oui, juste après les suggestions »).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\fabriquer.py <logement> [<photo>|<numéro> ...]
        sans meuble nommé : ceux que NT a marqués dans l'atelier (<atelier>\<logement>\a-fabriquer.json)

Pour chaque meuble : UNE VERSION PAR PHOTO où il est entier et assez grand (3 au plus ; un meuble coupé par le bord est recopié
coupé par TRELLIS.2 : essai du 16/11/2026), puis LES PHOTOS CHOISISSENT la version la plus juste (photos_juges.py ; essai du
canapé, 19/12/2026 ; mélanger les photos dans un seul calcul n'apportait rien) ; toutes les versions sont gardées. Le meuble est détouré (sa découpe, moteur/masques.py), le filigrane de
l'agence effacé (moteur/filigrane.py, puis pc/essais-meubles-photo/effacer_filigrane.py sur le meuble seul) ; TRELLIS.2 le
fabrique dans ComfyUI, l'OUTIL D'ESSAI déjà sur le PC (D:\Atelya-Essais\comfyui, accord écrit de NT du 16/11/2026 ; export de
ComfyUI, sans nvdiffrast ; rien ne sort du PC). Compter 11 à 15 minutes par VERSION sur la RTX 2070.

Règles : Blender doit être FERMÉ (16 Go de mémoire et 8 Go de carte ne suffisent pas aux deux) ; si un Blender est ouvert, on
ATTEND qu'il soit fermé (on ne le ferme jamais). La carte est surveillée (température, mémoire) pendant le calcul. Le résultat
va dans <atelier>\<logement>\fabriques\ et fabriques.json ; l'atelier le pose à la réouverture, à la place et à la taille de la
première suggestion du meuble.

Juridique (avant toute vente) : l'œil de TRELLIS.2 est DINOv3, sous licence Meta (lue) : avis d'un juriste demandé (CHANTIERS).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(RACINE / "outils" / "lecture_photos"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vues_du_meuble import UNE_SEULE_VERSION, cache_par, est_important, vues_a_fabriquer  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ATELIER = RACINE.parent / "atelya" / "atelier"
LECTURES = RACINE.parent / "atelya" / "lectures-photos"
COMFY = Path("D:/Atelya-Essais/comfyui/ComfyUI_windows_portable")
SERVICE = "http://127.0.0.1:8188"
BORD = 4  # un rectangle à moins de 4 points du bord de la photo : meuble coupé
TAILLE_MIN = 9000  # en dessous (en points de photo), le meuble est trop petit pour être fabriqué proprement
CACHE_MAX = 0.45  # si sa découpe couvre moins de 45 % de son rectangle… (CACHE_MIN_PART) il est probablement à moitié caché
CACHE_MIN_PART = 0.30
MARGE_CATALOGUE = 0.02  # les notes de forme se répètent à 1 ou 2 points près
TEMP_ALERTE = 88  # °C : au-delà, on le note (la carte montait à 82-86 °C en novembre)
NOMS = {"canape": "Canapé", "meuble_tv": "Meuble TV", "table_de_chevet": "Table de chevet", "table_basse": "Table basse",
        "table_d_appoint": "Table d'appoint", "bibliotheque": "Bibliothèque"}
_JOURNAL = {}  # le détail technique va dans fabriques/journal.log ; la fenêtre ne dit que l'utile, en français simple


def journal(*a):
    ligne = " ".join([time.strftime("%H:%M:%S"), *map(str, a)])
    if _JOURNAL.get("fichier"):
        with open(_JOURNAL["fichier"], "a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    if not _JOURNAL.get("discret"):
        print(ligne, flush=True)


def dire(texte=""):
    if _JOURNAL.get("discret"):
        print(texte, flush=True)
    if texte.strip():
        muet, _JOURNAL["discret"] = _JOURNAL.get("discret"), True
        journal(texte.strip())
        _JOURNAL["discret"] = muet


def nom_simple(o) -> str:
    s = o.get("categorie") or o.get("sorte") or "meuble"
    return NOMS.get(s, s.replace("_", " ").capitalize())


def blender_ouvert() -> bool:
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe"], capture_output=True, text=True, errors="replace")
    return "blender.exe" in r.stdout.lower()


def carte() -> tuple[int, int]:
    r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu,memory.used", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True)
    try:
        t, m = (int(v) for v in r.stdout.strip().split(","))
        return t, m
    except ValueError:
        return -1, -1


def entier(o, w, h) -> bool:
    x0, y0, x1, y1 = o["boite"]
    return x0 > BORD and y0 > BORD and x1 < w - BORD and y1 < h - BORD


def part_visible(o) -> float | None:
    m = o.get("masque")
    if m is None:
        return None
    x0, y0, x1, y1 = (int(v) for v in o["boite"])
    aire = max(1, (x1 - x0) * (y1 - y0))
    return float(np.asarray(m).sum()) / aire


def meilleure_vue(L: str, photo: str, numero, atelier: dict, objets: dict):
    """La meilleure vue du meuble parmi TOUTES les photos où il a été retrouvé (« vues », memes_meubles.py : la meilleure
    d'abord = ses points vraiment visibles, moins s'il est coupé). TRELLIS.2 part d'UNE image. Rend (photo, objet, avis)."""
    choisi = next(o for o in objets[photo] if str(o.get("numero")) == str(numero))
    n, o = photo, choisi
    if choisi.get("vues"):
        n, k = choisi["vues"][0]
        o = next(x for x in objets[n] if x.get("numero") == k)
    w, h = atelier["photos"][n]["camera"]["format"]
    x0, y0, x1, y1 = o["boite"]
    avis = []
    if not entier(o, w, h):
        avis.append("coupé par le bord de sa meilleure photo : il risque d'être fabriqué coupé")
    if (x1 - x0) * (y1 - y0) < TAILLE_MIN:
        avis.append("vu trop petit sur les photos : le résultat risque d'être flou")
    vis = part_visible(o)
    if vis is not None and vis < CACHE_MIN_PART:
        avis.append("en grande partie caché sur les photos : la partie cachée sera inventée")
    return n, o, avis


def nettoyer_logo(bgr, masque, logo):
    """Le logo de l'agence effacé SUR LE MEUBLE SEUL : seules les lettres sont rebouchées (pas tout leur voisinage), et rien qu'avec
    le tissu du meuble, jamais avec le mur (essai du canapé, 19/12). Rend (image, part du meuble rebouchée). Sans logo repéré sur
    les photos, rien n'est touché."""
    import cv2

    m = (np.asarray(masque) > 0).astype(np.uint8)
    if logo is None or not (np.asarray(logo) > 0).any():
        return bgr, 0.0
    pres = cv2.dilate((np.asarray(logo) > 0).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    if not (pres & (m > 0)).any():
        return bgr, 0.0
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
    clair = cv2.morphologyEx(hsv[..., 2], cv2.MORPH_TOPHAT, e)
    terne = cv2.morphologyEx(hsv[..., 1], cv2.MORPH_BLACKHAT, e)
    ici = pres & (m > 0)
    # des traits fins, plus clairs que le tissu juste à côté ; et moins colorés, quand le meuble a une vraie couleur
    if float(np.median(hsv[..., 1][ici])) > 60:
        lettres = ici & (clair > 14) & (terne > 22)
    else:
        lettres = ici & (clair > 22)
    lettres = cv2.dilate(lettres.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    x, y, w, h = cv2.boundingRect(m)
    z = slice(max(0, y - 6), y + h + 6), slice(max(0, x - 6), x + w + 6)
    trou = ((cv2.erode(m, np.ones((3, 3), np.uint8))[z] == 0) | lettres[z]).astype(np.uint8) * 255
    propre = cv2.inpaint(np.ascontiguousarray(bgr[z]), trou, 5, cv2.INPAINT_TELEA)
    sortie = bgr.copy()
    garde = (m[z] > 0) & ~lettres[z]
    sortie[z] = np.where(garde[..., None], bgr[z], propre)
    return sortie, float((lettres & (m > 0)).sum()) / max(1, int(m.sum()))


def image_detouree(L: str, photo: str, o: dict, sortie: Path, marques: dict | None = None) -> str:
    """Le meuble seul, fond transparent, filigrane effacé ; rend le détourage à demander à ComfyUI (alpha ou birefnet)."""
    import cv2

    from moteur import filigrane
    from moteur.images import ecrire_image, lire_image

    fiche = json.loads((ATELIER / L / "atelier.json").read_text(encoding="utf-8"))
    f = Path(fiche["photos"][photo]["fichier"])
    if marques is None:
        noms = sorted(p.stem for p in f.parent.iterdir() if p.is_file() and p.suffix == f.suffix)
        marques = filigrane.des_photos(f.parent, "{nom}" + f.suffix, noms)
    m = o.get("masque")
    if m is not None and np.asarray(m).shape[:2] == lire_image(f).shape[:2]:
        m = cv2.morphologyEx((np.asarray(m) > 0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        bgr, part = nettoyer_logo(lire_image(f), m, marques.get(photo))
        journal(f"  logo rebouché sur {100 * part:.1f} % du meuble ({photo})")
    else:
        m, bgr = None, filigrane.effacer(lire_image(f), marques.get(photo))
    h, w = bgr.shape[:2]
    x0, y0, x1, y1 = (int(round(v)) for v in o["boite"])
    mx, my = int((x1 - x0) * 0.08), int((y1 - y0) * 0.08)
    X0, Y0, X1, Y1 = max(0, x0 - mx), max(0, y0 - my), min(w, x1 + mx), min(h, y1 + my)
    morceau = bgr[Y0:Y1, X0:X1]
    if m is not None:
        alpha = m[Y0:Y1, X0:X1] * 255
        # le grossir (comme à l'essai) : 960 points de côté, un contour net, un peu de vide autour
        k = max(1.0, 960.0 / max(morceau.shape[:2]))
        image = cv2.resize(morceau, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        alpha = cv2.GaussianBlur(cv2.resize(alpha, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), k)
        alpha = np.clip((alpha.astype(float) - 100) * 4.6, 0, 255).astype(np.uint8)
        ecrire_image(sortie, cv2.copyMakeBorder(np.dstack([image, alpha]), 32, 32, 32, 32, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)))
        return "alpha"
    k = max(1.0, 520.0 / max(morceau.shape[:2]))
    ecrire_image(sortie, cv2.resize(morceau, (int(morceau.shape[1] * k), int(morceau.shape[0] * k)), interpolation=cv2.INTER_CUBIC))
    return "birefnet"


def dimensions_du_glb(glb: Path) -> list[float] | None:
    """Largeur, hauteur, profondeur du maillage d'après l'en-tête du .glb (min et max de ses sommets), sans Blender."""
    import struct
    try:
        b = glb.read_bytes()
        n = struct.unpack_from("<I", b, 12)[0]
        g = json.loads(b[20:20 + n])
        mins, maxs = [], []
        for m in g.get("meshes", []):
            for pr in m.get("primitives", []):
                a = g["accessors"][pr["attributes"]["POSITION"]]
                mins.append(a["min"]); maxs.append(a["max"])
        return [round(max(x[k] for x in maxs) - min(x[k] for x in mins), 3) for k in range(3)]
    except Exception:
        return None


def service_pret() -> bool:
    try:
        with urllib.request.urlopen(f"{SERVICE}/system_stats", timeout=5):
            return True
    except Exception:
        return False


def lancer_comfyui() -> subprocess.Popen | None:
    if service_pret():
        return None
    journal("ComfyUI : démarrage (outil d'essai, 127.0.0.1 seulement)")
    log = open(ATELIER / "comfyui.log", "a", encoding="utf-8", errors="replace")
    p = subprocess.Popen([str(COMFY / "python_embeded" / "python.exe"), "-s", "ComfyUI\\main.py", "--windows-standalone-build",
                          "--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch"],
                         cwd=COMFY, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(120):
        if service_pret():
            return p
        if p.poll() is not None:
            raise SystemExit("PLANTÉ : ComfyUI ne démarre pas (voir comfyui.log)")
        time.sleep(2)
    p.terminate()
    raise SystemExit("PLANTÉ : ComfyUI ne répond pas après 4 minutes")


def duree_habituelle(faits: dict) -> int:
    d = [f.get("secondes_par_version") or f["secondes"] for f in faits.values() if f.get("secondes", 0) > 120]
    return round(sum(d) / len(d)) if d else 780


def versions_prevues(L, photo, numero, atelier, objets) -> list:
    """[(photo, objet, avis)] : une version par photo qui en vaut la peine (vues_du_meuble.py, 3 au plus) si le meuble est
    important (case du panneau), une seule sinon ; la meilleure d'abord."""
    choisi = next(o for o in objets[photo] if str(o.get("numero")) == str(numero))
    vues = [(n, next(x for x in objets[n] if x.get("numero") == k)) for n, k in choisi.get("vues") or [[photo, choisi["numero"]]]]
    f = ATELIER / L / "importants.json"
    important = est_important(vues, json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {})
    sortie = []
    for n, o in vues_a_fabriquer(vues)[:None if important else 1]:
        # (les avis de meilleure_vue, sur CETTE photo)
        avis = meilleure_vue(L, n, o["numero"], atelier, {n: [{**x, "vues": None} for x in objets[n]]})[2]
        qui = cache_par(o, objets[n])
        if qui:
            avis.append(f"en partie caché par {qui['sorte'].replace('_', ' ')} : ce morceau manquera ou sera inventé")
        sortie.append((n, o, avis))
    return sortie


def fabriquer_un(L, photo, numero, atelier, objets, rang=1, combien=1, duree=780) -> dict:
    """Toutes les versions d'un meuble, puis les photos choisissent. Rend la fiche de la meilleure (« versions » : toutes)."""
    prevues = versions_prevues(L, photo, numero, atelier, objets)
    versions = []
    for i, (n, o, avis) in enumerate(prevues):
        if i and blender_ouvert():
            dire("     L'atelier vient d'être rouvert : je garde les versions déjà faites.")
            break
        versions.append(fabriquer_une_version(L, photo, numero, n, o, avis, rang + i, combien, duree))
    bonnes = [v for v in versions if v.get("glb")]
    if not bonnes:
        return versions[0] | {"secondes": sum(v["secondes"] for v in versions), "secondes_par_version": versions[0]["secondes"]}
    catalogue = []
    if len(bonnes) > 1 or prevues[0][1].get("categorie") not in UNE_SEULE_VERSION:
        dire("     Les photos comparent le résultat aux modèles du catalogue (environ une minute)…")
        catalogue = departager(L, photo, numero, atelier, objets, bonnes)
    meilleure = max(bonnes, key=lambda v: (v.get("jugement") or {}).get("note", 0.0))  # (à égalité : la meilleure photo, en tête)
    if len(bonnes) > 1 and meilleure.get("jugement"):
        dire("     " + " ; ".join(f"{v['photo'].replace('-', ' ')} : {100 * v['jugement']['note']:.0f} %" for v in bonnes if v.get("jugement"))
             + f" → je garde celle de la {meilleure['photo'].replace('-', ' ')}")
    resume = [{k: v.get(k) for k in ("cle", "photo", "glb", "raison", "secondes", "jugement", "avertissements")} for v in versions]
    # (essai de la chaise, 19/12) trois versions fausses : la moins mauvaise ne doit pas être posée. Un meuble fabriqué qui
    # ressemble moins au vrai que ce que le catalogue propose déjà est refusé (gardé à côté, « glb_ecarte »)
    if catalogue and meilleure.get("jugement") and meilleure["jugement"]["note"] < max(catalogue) - MARGE_CATALOGUE:
        n = catalogue.index(max(catalogue)) + 1
        meilleure = meilleure | {"glb": None, "glb_ecarte": meilleure["glb"], "mieux_au_catalogue": n,
                                 "rate": f"forme {meilleure['jugement']['note']}, catalogue {max(catalogue)}",
                                 "raison": f"n°{n} du catalogue plus ressemblant"}
        journal(f"  REFUSÉ {meilleure['cle']} : {meilleure['rate']}")
    return meilleure | {"versions": resume, "notes_du_catalogue": catalogue, "secondes": sum(v["secondes"] for v in versions),
                        "secondes_par_version": round(sum(v["secondes"] for v in versions) / len(versions))}


def departager(L, photo, numero, atelier, objets, bonnes) -> list[float]:
    """Met « jugement » sur chaque version ; rend les notes des trois modèles du catalogue proposés pour ce meuble. Un ennui ici ne perd pas la fabrication : on garde alors celle de la meilleure photo."""
    try:
        import photos_juges

        choisi = next(o for o in objets[photo] if str(o.get("numero")) == str(numero))
        vues = [(n, next(x for x in objets[n] if x.get("numero") == k)) for n, k in choisi.get("vues") or [[photo, choisi["numero"]]]]
        piece = next((p for p in atelier["pieces"] if p["id"] == atelier["photos"][vues[0][0]].get("piece")), {})
        niveau = float(piece.get("niveau", 0.0))
        plafond = niveau + float(atelier.get("hauteur_sous_plafond") or 2.5) if choisi.get("categorie") == "suspension" else None
        cameras = {n: p["camera"] for n, p in atelier["photos"].items()}
        for v in bonnes:
            v["jugement"] = photos_juges.noter(v["glb"], vues, cameras, objets, v.get("taille_du_catalogue") or [0.8, 0.8, 0.8],
                                               niveau, plafond)
            journal(f"  jugement {v['cle']} : {v['jugement']}")
        notes = []
        for s in (choisi.get("suggestions") or [])[:3]:
            j = photos_juges.noter(s["fichier"], vues, cameras, objets, s["taille"], niveau, plafond)
            notes.append(j["note"] if j else 0.0)
            journal(f"  catalogue {s['id']} : {notes[-1]}")
        return notes
    except Exception as e:
        journal(f"  les photos n'ont pas pu départager : {type(e).__name__} {e}")
        for v in bonnes:
            v.pop("jugement", None)
        return []


def fabriquer_une_version(L, photo, numero, n, o, avis, rang=1, combien=1, duree=780) -> dict:
    cle = f"{n}-{o.get('numero')}"
    ici = ATELIER / L / "fabriques"
    ici.mkdir(parents=True, exist_ok=True)
    image = ici / f"{cle}.png"
    detourage = image_detouree(L, n, o, image)
    nom_entree = f"atelya-{L}-{cle}.png"
    shutil.copy(image, COMFY / "ComfyUI" / "input" / nom_entree)
    prefixe = f"atelya/{L}-{cle}"
    for a in avis:
        journal(f"  ATTENTION {cle} : {a}")
    journal(f"fabrication de {o.get('categorie')} ({cle}, demandé : {photo} n°{numero}), détourage {detourage}…")
    debut, temp_max, mem_max = time.time(), 0, 0
    nom = nom_simple(o)
    dire(f"\n[{rang} sur {combien}] {nom}, d'après la {n.replace('-', ' ')} : commencé à {time.strftime('%H h %M')}")
    for a in avis:
        dire(f"     Attention : {a}")
    minute = 0
    p = subprocess.Popen([sys.executable, str(RACINE / "pc" / "essais-meubles-photo" / "comfyui_trellis2.py"), nom_entree, prefixe,
                          "--detourage", detourage], cwd=RACINE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         errors="replace")
    sortie_texte = []
    while p.poll() is None:
        t, m = carte()
        temp_max, mem_max = max(temp_max, t), max(mem_max, m)
        if t >= TEMP_ALERTE:
            journal(f"  carte chaude : {t} °C")
        if (time.time() - debut) // 60 > minute:
            minute = int((time.time() - debut) // 60)
            reste = max(0, duree - (time.time() - debut)) / 60 + (combien - rang) * duree / 60
            dire(f"     {nom} : en cours depuis {minute} min, " + (f"encore environ {max(1, round(reste))} min en tout" if reste > 0.5
                                                                   else "bientôt fini (un peu plus long que d'habitude)"))
        for _ in range(20):
            if p.poll() is not None:
                break
            time.sleep(1)
    sortie_texte = (p.stdout.read() or "").strip().splitlines()
    secondes = round(time.time() - debut)
    for l in sortie_texte[-4:]:
        journal("  " + l[:300])
    fiche = {"cle": cle, "demande": f"{photo}|{numero}", "photo": n, "numero": o.get("numero"),
             "categorie": o.get("categorie"), "avertissements": avis, "secondes": secondes, "carte_max_degres": temp_max,
             "carte_max_mo": mem_max, "image": str(image)}
    sorties = sorted((COMFY / "ComfyUI" / "output" / "atelya").glob(f"{L}-{cle}*.glb"), key=lambda f: f.stat().st_mtime)
    if p.returncode != 0 or not sorties or sorties[-1].stat().st_mtime < debut:
        fiche["rate"] = "\n".join(sortie_texte[-3:])[:600]
        fiche["raison"] = "le calcul s'est arrêté en route"
        journal(f"  RATÉ {cle} en {secondes} s")
        return fiche
    glb = ici / f"{cle}.glb"
    shutil.copy(sorties[-1], glb)
    dims = dimensions_du_glb(glb)
    plat = 0.02 if o.get("categorie") in ("miroir", "television", "tapis") else 0.12
    if dims and min(dims) < plat * max(dims):  # essai du 18/12 : la table de chevet est sortie en « affiche » plate
        fiche["rate"] = f"résultat plat ({dims}) : TRELLIS.2 n'a pas compris la forme"
        fiche["raison"] = "sorti tout plat, la photo ne suffit pas"
        journal(f"  RATÉ {cle} : résultat plat {dims}")
        return fiche
    fiche["glb"] = str(glb)
    sug = (o.get("suggestions") or [None])[0]
    if sug:  # la taille : celle du modèle du catalogue le plus ressemblant (sa largeur ; les proportions sont celles du fabriqué)
        fiche["taille_du_catalogue"] = sug["taille"]
        fiche["suggestion"] = sug["id"]
    journal(f"  fait {cle} en {secondes} s, carte {temp_max} °C au plus, {mem_max} Mo")
    return fiche


def main() -> int:
    L = sys.argv[1]
    raccourci = "--depuis-le-raccourci" in sys.argv
    attente = ATELIER / L / "a-fabriquer.json"
    marque = ATELIER / L / "rouvrir-apres.txt"
    rouvrir = marque.is_file()
    marque.unlink(missing_ok=True)
    if raccourci and not (attente.is_file() and json.loads(attente.read_text(encoding="utf-8"))):
        return 0
    if raccourci:
        (ATELIER / L / "fabriques").mkdir(parents=True, exist_ok=True)
        _JOURNAL.update(discret=True, fichier=ATELIER / L / "fabriques" / "journal.log")
        dire("\n  Des meubles sont à fabriquer : un instant, je regarde les photos…")
    atelier = json.loads((ATELIER / L / "atelier.json").read_text(encoding="utf-8"))
    import poser_photos_lues as ppl

    objets_sugg = json.loads((ATELIER / L / "objets-des-photos.json").read_text(encoding="utf-8"))
    # les découpes : relues (elles ne sont pas gardées dans objets-des-photos.json)
    d = RACINE.parent / "atelya" / "b2" / "semaine" / atelier["essai"] / L
    fiche = json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8"))
    lus = ppl.objets_des_photos(fiche, LECTURES / L)
    ppl.joindre_les_decoupes(lus, LECTURES / L)
    objets = {}
    for n, liste in objets_sugg.items():
        par_num = {str(o.get("numero")): o for o in lus.get(n, [])}
        objets[n] = [{**o, "masque": par_num.get(str(o.get("numero")), {}).get("masque")} for o in liste]
    demandes = [a.split("|") for a in sys.argv[2:] if not a.startswith("--")]
    a_faire_f = ATELIER / L / "a-fabriquer.json"
    if not demandes and a_faire_f.is_file():
        demandes = [d.split("|") for d in json.loads(a_faire_f.read_text(encoding="utf-8"))]
    if not demandes:
        journal("rien à fabriquer")
        return 0
    if "--voir" in sys.argv:
        for photo, numero in demandes:
            for n, o, avis in versions_prevues(L, photo, numero, atelier, objets):
                cle = f"{n}-{o.get('numero')}"
                (ATELIER / L / "fabriques" / "vues").mkdir(parents=True, exist_ok=True)
                det = image_detouree(L, n, o, ATELIER / L / "fabriques" / "vues" / f"{cle}.png")
                journal(f"{photo}|{numero} → vue {cle}, détourage {det}, avertissements : {avis or 'aucun'}")
        return 0
    fab_f = ATELIER / L / "fabriques.json"
    faits = json.loads(fab_f.read_text(encoding="utf-8")) if fab_f.is_file() else {}
    duree, lot = duree_habituelle(faits), time.strftime("%Y-%m-%d %H:%M:%S")
    dire("\n=====================================================================")
    dire("  ATELYA FABRIQUE VOS MEUBLES D'APRÈS LES PHOTOS")
    dire("=====================================================================")
    prevu = {}
    for i, (photo, numero) in enumerate(demandes, 1):
        o = next((o for o in objets.get(photo, []) if str(o.get("numero")) == str(numero)), {})
        v = versions_prevues(L, photo, numero, atelier, objets)
        prevu[(photo, numero)] = len(v)
        dire(f"  {i}. {nom_simple(o)} : {len(v)} version(s), d'après " + ", ".join(n.replace("-", " ") for n, _o, _a in v))
    total, fait = sum(prevu.values()), 0
    dire(f"\n  Durée : environ {round(total * duree / 60) + 2} minutes en tout ({round(duree / 60)} par version).")
    dire("  LAISSEZ CETTE FENÊTRE OUVERTE, et n'ouvrez pas l'atelier avant la fin.")
    dire("  (Si vous la fermez, rien n'est perdu : les meubles restent en attente.)")
    prevenu = False
    while blender_ouvert():
        if not prevenu:
            dire("\n  Blender est encore ouvert : j'attends que vous le fermiez.")
            prevenu = True
        time.sleep(5)
    dire("\n  Préparation de l'outil (1 à 2 minutes)…")
    comfy = lancer_comfyui()
    try:
        for i, (photo, numero) in enumerate(demandes, 1):
            if blender_ouvert():
                dire("\n  L'atelier vient d'être rouvert : je m'arrête là, le reste sera fait à la prochaine fermeture.")
                break
            f = fabriquer_un(L, photo, numero, atelier, objets, fait + 1, total, duree)
            fait += prevu[(photo, numero)]
            f["lot"] = lot
            dire(f"     {'FABRIQUÉ' if f.get('glb') else 'RATÉ'} en {round(f['secondes'] / 60)} min"
                 + ("" if f.get("glb") else f" : {f.get('raison')}"))
            faits[f"{photo}|{numero}"] = f
            fab_f.write_text(json.dumps(faits, ensure_ascii=False, indent=1), encoding="utf-8")
            if a_faire_f.is_file():
                reste = [x for x in json.loads(a_faire_f.read_text(encoding="utf-8")) if x != f"{photo}|{numero}"]
                a_faire_f.write_text(json.dumps(reste, ensure_ascii=False), encoding="utf-8")
    finally:
        if comfy is not None:
            comfy.terminate()
            journal("ComfyUI arrêté")
    faits_ici = [f for f in faits.values() if f.get("lot") == lot]
    bons = sum(1 for f in faits_ici if f.get("glb"))
    dire(f"\n  FINI : {bons} meuble(s) fabriqué(s) sur {len(demandes)}, à regarder de près. Ils seront posés à leur place à l'ouverture de l'atelier.")
    if raccourci:
        if rouvrir:
            dire("  L'atelier se rouvre tout seul…")
            return 10  # (le raccourci .bat relance l'atelier sur ce code)
        input("\n  Appuyez sur Entrée pour fermer cette fenêtre.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
