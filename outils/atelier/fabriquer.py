r"""FABRIQUER UN MEUBLE D'APRÈS LA PHOTO DU CLIENT, EN DIFFÉRÉ (choix de NT du 18/12/2026, « Oui, juste après les suggestions »).

    ..\atelya\.venv\Scripts\python.exe outils\atelier\fabriquer.py <logement> [<photo>|<numéro> ...]
        sans meuble nommé : ceux que NT a marqués dans l'atelier (<atelier>\<logement>\a-fabriquer.json)

Pour chaque meuble : l'atelier choisit la photo où il est LE PLUS ENTIER (un meuble coupé par le bord est recopié coupé par
TRELLIS.2 : essai du 16/11/2026, canapé de la photo 01) ; le meuble est détouré (sa découpe, moteur/masques.py), le filigrane de
l'agence effacé (moteur/filigrane.py, puis pc/essais-meubles-photo/effacer_filigrane.py sur le meuble seul) ; TRELLIS.2 le
fabrique dans ComfyUI, l'OUTIL D'ESSAI déjà sur le PC (D:\Atelya-Essais\comfyui, accord écrit de NT du 16/11/2026 ; export de
ComfyUI, sans nvdiffrast ; rien ne sort du PC). Compter 11 à 15 minutes par meuble sur la RTX 2070.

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
TEMP_ALERTE = 88  # °C : au-delà, on le note (la carte montait à 82-86 °C en novembre)
UNIQUES = ("canape", "lit", "table", "suspension", "meuble_tv", "tapis", "bureau", "bibliotheque", "commode")


def journal(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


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
    """La vue où le meuble est le plus entier. Pour un meuble seul de sa sorte dans la pièce (canapé, lit, table…), toutes les
    photos de la pièce sont regardées ; pour une chaise ou une lampe, seulement celle que NT a cliquée (on ne sait pas laquelle
    des quatre chaises c'est sur les autres photos). Rend (photo, objet, avertissements)."""
    choisi = next(o for o in objets[photo] if str(o.get("numero")) == str(numero))
    sorte = choisi.get("categorie") or choisi.get("sorte")
    piece = atelier["photos"][photo].get("piece")
    candidats = [(photo, choisi)]
    if sorte in UNIQUES:
        candidats = [(n, o) for n, liste in objets.items() if atelier["photos"].get(n, {}).get("piece") == piece
                     for o in liste if (o.get("categorie") or o.get("sorte")) == sorte]

    def note(c):
        n, o = c
        w, h = atelier["photos"][n]["camera"]["format"]
        x0, y0, x1, y1 = o["boite"]
        vis = part_visible(o)
        return (entier(o, w, h), vis is None or vis >= CACHE_MIN_PART, (x1 - x0) * (y1 - y0))

    n, o = max(candidats, key=note)
    w, h = atelier["photos"][n]["camera"]["format"]
    x0, y0, x1, y1 = o["boite"]
    avis = []
    if not entier(o, w, h):
        avis.append("coupé par le bord de toutes les photos : il risque d'être fabriqué coupé")
    if (x1 - x0) * (y1 - y0) < TAILLE_MIN:
        avis.append("vu trop petit sur les photos : le résultat risque d'être flou")
    vis = part_visible(o)
    if vis is not None and vis < CACHE_MIN_PART:
        avis.append("en grande partie caché sur les photos : la partie cachée sera inventée")
    return n, o, avis


def image_detouree(L: str, photo: str, o: dict, sortie: Path) -> str:
    """Le meuble seul, fond transparent, filigrane effacé ; rend le détourage à demander à ComfyUI (alpha ou birefnet)."""
    import cv2

    from moteur import filigrane
    from moteur.images import ecrire_image, lire_image

    fiche = json.loads((ATELIER / L / "atelier.json").read_text(encoding="utf-8"))
    f = Path(fiche["photos"][photo]["fichier"])
    noms = sorted(p.stem for p in f.parent.iterdir() if p.is_file() and p.suffix == f.suffix)
    marques = filigrane.des_photos(f.parent, "{nom}" + f.suffix, noms)
    bgr = filigrane.effacer(lire_image(f), marques.get(photo))
    h, w = bgr.shape[:2]
    x0, y0, x1, y1 = (int(round(v)) for v in o["boite"])
    mx, my = int((x1 - x0) * 0.08), int((y1 - y0) * 0.08)
    X0, Y0, X1, Y1 = max(0, x0 - mx), max(0, y0 - my), min(w, x1 + mx), min(h, y1 + my)
    morceau = bgr[Y0:Y1, X0:X1]
    m = o.get("masque")
    if m is not None and np.asarray(m).shape[:2] == (h, w):
        alpha = (np.asarray(m)[Y0:Y1, X0:X1] > 0).astype(np.uint8) * 255
        alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        rgba = np.dstack([morceau, alpha])
        # le grossir : TRELLIS.2 voit mieux un meuble de ~500 points de côté
        k = max(1.0, 520.0 / max(rgba.shape[:2]))
        rgba = cv2.resize(rgba, (int(rgba.shape[1] * k), int(rgba.shape[0] * k)), interpolation=cv2.INTER_CUBIC)
        brut = sortie.with_name(sortie.stem + "-brut.png")
        ecrire_image(brut, rgba)
        r = subprocess.run([sys.executable, str(RACINE / "pc" / "essais-meubles-photo" / "effacer_filigrane.py"), str(brut), str(sortie)],
                           cwd=RACINE, capture_output=True, text=True, errors="replace")
        if r.returncode != 0 or not sortie.is_file():
            shutil.copy(brut, sortie)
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


def fabriquer_un(L, photo, numero, atelier, objets) -> dict:
    n, o, avis = meilleure_vue(L, photo, numero, atelier, objets)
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
    p = subprocess.Popen([sys.executable, str(RACINE / "pc" / "essais-meubles-photo" / "comfyui_trellis2.py"), nom_entree, prefixe,
                          "--detourage", detourage], cwd=RACINE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         errors="replace")
    sortie_texte = []
    while p.poll() is None:
        t, m = carte()
        temp_max, mem_max = max(temp_max, t), max(mem_max, m)
        if t >= TEMP_ALERTE:
            journal(f"  carte chaude : {t} °C")
        time.sleep(20)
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
        journal(f"  RATÉ {cle} en {secondes} s")
        return fiche
    glb = ici / f"{cle}.glb"
    shutil.copy(sorties[-1], glb)
    dims = dimensions_du_glb(glb)
    if dims and min(dims) < 0.04 * max(dims):  # essai du 18/12 : la table de chevet est sortie en « affiche » plate
        fiche["rate"] = f"résultat plat ({dims}) : TRELLIS.2 n'a pas compris la forme"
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
    raccourci = "--depuis-le-raccourci" in sys.argv
    if raccourci:
        print(f"\n{len(demandes)} meuble(s) à fabriquer d'après les photos : environ {13 * len(demandes)} minutes.\n"
              "Laissez cette fenêtre ouverte. Ne rouvrez pas l'atelier avant la fin.\n", flush=True)
    if "--voir" in sys.argv:
        for photo, numero in demandes:
            n, o, avis = meilleure_vue(L, photo, numero, atelier, objets)
            cle = f"{n}-{o.get('numero')}"
            (ATELIER / L / "fabriques").mkdir(parents=True, exist_ok=True)
            det = image_detouree(L, n, o, ATELIER / L / "fabriques" / f"{cle}.png")
            journal(f"{photo}|{numero} → vue {cle}, détourage {det}, avertissements : {avis or 'aucun'}")
        return 0
    while blender_ouvert():
        journal("Blender est ouvert : j'attends qu'il soit fermé (je ne le ferme jamais)")
        time.sleep(60)
    comfy = lancer_comfyui()
    fab_f = ATELIER / L / "fabriques.json"
    faits = json.loads(fab_f.read_text(encoding="utf-8")) if fab_f.is_file() else {}
    try:
        for photo, numero in demandes:
            if blender_ouvert():
                journal("Blender vient d'être rouvert : je m'arrête là (le reste sera fait à la prochaine fermeture)")
                break
            f = fabriquer_un(L, photo, numero, atelier, objets)
            faits[f"{photo}|{numero}"] = f
            fab_f.write_text(json.dumps(faits, ensure_ascii=False, indent=1), encoding="utf-8")
            if a_faire_f.is_file():
                reste = [x for x in json.loads(a_faire_f.read_text(encoding="utf-8")) if x != f"{photo}|{numero}"]
                a_faire_f.write_text(json.dumps(reste, ensure_ascii=False), encoding="utf-8")
    finally:
        if comfy is not None:
            comfy.terminate()
            journal("ComfyUI arrêté")
    if raccourci:
        faits_ici = [f for k, f in faits.items() if any(k == f"{p}|{n}" for p, n in demandes)]
        bons = sum(1 for f in faits_ici if f.get("glb"))
        input(f"\nFini : {bons} meuble(s) fabriqué(s) sur {len(demandes)}. Ils seront posés à leur place à la prochaine "
              "ouverture de l'atelier.\nAppuyez sur Entrée pour fermer cette fenêtre.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
