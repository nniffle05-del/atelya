r"""ESSAI (accord 3 de la semaine en autonomie, NT 30/11/2026) : FABRIQUER D'APRÈS LA PHOTO les meubles que le catalogue rend mal.

    ..\atelya\.venv\Scripts\python.exe outils\habillage\fabriquer_meubles.py preparer <dossier de la chaîne> <dossier de lecture> <essai>
        [--max 6]
    ..\atelya\.venv\Scripts\python.exe outils\habillage\fabriquer_meubles.py fabriquer <essai>       (ComfyUI doit tourner : 127.0.0.1:8188)
    ..\atelya\.venv\Scripts\python.exe outils\habillage\fabriquer_meubles.py poser <logement-meuble.json> <essai> <sortie .json>

Lancer ComfyUI TOUJOURS avec `--disable-auto-launch` (dans D:\Atelya-Essais\comfyui :
    python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build --listen 127.0.0.1 --port 8188 --disable-auto-launch).
Sans cette option il ouvre de lui-même sa page dans le navigateur ; le 2/12/2026 cette page, restée ouverte et invisible après
l'arrêt de ComfyUI, a pris 8 Go de mémoire et bloqué le film du soir pendant des heures.

Pourquoi : le meuble « qui ressemble » est pris dans un catalogue (ABO, ~6 400 modèles) ; quand aucun ne ressemble (cinq
tabourets jaunes d'app-001 : le plus proche est à 33 d'écart de couleur ; une commode ornée d'app-002 ; un lit…), le film
montre un autre meuble. TRELLIS.2 (Microsoft, MIT, outil d'essai installé sur le PC le 16/11/2026, rien ne sort du PC)
fabrique un objet 3D d'après UNE image détourée. Ce qu'il invente (le dos, ce qui est caché) reste une supposition.

- preparer : les groupes de meubles dont le choix du catalogue est FAIBLE (note de ressemblance < NOTE_FAIBLE, ou écart de
  couleur > COULEUR_LOIN), d'une sorte qu'il vaut la peine de fabriquer, qui ont une vue NETTE : une découpe SAM 2 sûre
  (moteur/masques.py), entière (loin des bords de la photo), assez grande. Écrit <essai>\<ident>.png (le meuble seul sur fond
  transparent, carré) et <essai>\candidats.json. Rien n'est fabriqué.
- fabriquer : pour chaque candidat sans objet, fait fabriquer l'objet par TRELLIS.2 dans ComfyUI (~15 min chacun sur la RTX
  2070, 5,2 Go de mémoire de carte), puis le range comme un modèle de la bibliothèque des meubles, sous un nom marqué
  « essai_trellis_… » (<bibliothèque>\essais-trellis\<ident>.glb).
- poser : le logement meublé, où chaque meuble du groupe prend l'objet fabriqué comme modèle (la maquette l'importe comme un
  modèle du catalogue, à la taille de sa boîte ; avant = −Y). Source marquée « essai TRELLIS.2 ». Interrupteur : rien de tout
  cela n'est fait par la chaîne ; on le fait à la main, pour juger.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur import masques  # noqa: E402
from moteur.images import ecrire_image, lire_image  # noqa: E402

NOTE_FAIBLE = 0.50  # note de ressemblance (DINOv2) du modèle choisi en dessous de laquelle le catalogue « ne l'a pas »
COULEUR_LOIN = 20.0  # écart de couleur du modèle choisi au-delà duquel il n'a « pas la bonne couleur »
# (1/12/2026) PAS les lits : toujours cachés en partie par la couette sur les photos (lit d'app-001 fabriqué flottant, dessous
# bizarre), et Atelya dessine déjà lui-même la literie (couette, oreillers, plaid) aux couleurs de la photo
FABRICABLES = ("canape", "fauteuil", "chaise", "tabouret_haut", "table", "table_basse", "table_de_chevet", "commode", "rangement",
               "meuble_tv", "bureau", "lampadaire", "lampe", "suspension", "banc", "etagere_cubes", "bibliotheque")
BORD_PX = 6  # une découpe à moins de 6 points d'un bord de la photo : meuble coupé, pas une vue nette
POINTS_MIN = 12000  # une découpe nette a au moins 12 000 points…
HAUTEUR_MIN_PX = 120  # … et au moins 120 points de haut
MORCEAU_PRINCIPAL = 0.85  # … et tient presque toute en un seul morceau
CACHE_MAX = 0.25  # … et pas plus d'un quart de son rectangle n'est couvert par des objets plus près de l'appareil
COTE_IMAGE = 768  # l'image donnée à TRELLIS.2 : carrée, le meuble au milieu
MARGE = 0.10
PREFIXE = "essai_trellis_"
GAIN_CLARTE = (0.6, 2.5)  # bornes du gain de clarté d'un objet fabriqué ramené à la photo
METALLIQUES = ()  # sortes de meubles dont l'objet fabriqué garde le métal estimé (aucune pour l'instant : la lecture le dira)
ALLONGES = ("canape", "lit", "rangement", "commode", "meuble_tv", "table_basse", "table", "bureau", "banc", "bibliotheque")
ALLONGE_MIN = 1.2  # un meuble allongé dont la profondeur dépasse 1,2 fois la largeur est de travers
# hauteur / largeur vraisemblable, vu de face, des meubles BAS (vus d'en haut sur les photos)
MORCEAU_OBJET = 0.92  # part de la silhouette d'un objet fabriqué qui doit tenir en un seul morceau
# (un lit : matelas sur cadre, 45 à 60 cm de haut pour 1,4 à 2 m de large → au moins 0,25 ; une couette seule n'y arrive pas)
BAS = {"table_basse": (0.12, 0.7), "table": (0.25, 1.1), "lit": (0.25, 0.9), "canape": (0.25, 0.9), "banc": (0.15, 1.0),
       "meuble_tv": (0.15, 0.8)}
PROFONDEUR_MIN = 0.25  # profondeur / largeur minimale d'un meuble fabriqué (en dessous : une plaque)
PROPORTIONS_MAX = 1.6  # écart de hauteur/largeur permis entre l'objet fabriqué (de face) et le meuble sur la photo
RETROUVE_M = 0.6  # un meuble d'un logement refait est « le même » s'il est de la même sorte à moins de 60 cm
COMFYUI = Path("D:/Atelya-Essais/comfyui/ComfyUI_windows_portable/ComfyUI")
BIBLIOTHEQUE = RACINE.parent / "atelya" / "bibliotheque" / "meubles-abo"


def vues_du_groupe(trace: dict, ident: str, boites: dict) -> list[dict]:
    """Les vues (photo, numéro du rectangle, rectangle) du meuble `ident`, d'après la trace de la pose ; le rectangle vient de la
    liste envoyée de la photo (`boites` : {photo: {numéro: rectangle}})."""
    t = trace.get(ident) or trace.get(ident.rstrip("b")) or {}
    sortie = []
    for m in t.get("membres", []):
        photo, numero = m.get("photo"), m.get("numero")
        if not isinstance(photo, str) or not isinstance(numero, int) or m.get("approche") or m.get("coupe"):
            continue
        boite = (boites.get(photo) or {}).get(numero)
        if boite:
            sortie.append({"photo": photo, "numero": numero, "boite": boite})
    return sortie


def cache_devant(vue: dict, autres: list) -> float:
    """La part du rectangle d'une vue couverte par les rectangles des AUTRES objets de la même photo qui sont plus près de
    l'appareil (leur bas est plus bas dans l'image) : des chaises devant un buffet, un chevet devant un lit."""
    x0, y0, x1, y1 = vue["boite"]
    aire = max((x1 - x0) * (y1 - y0), 1.0)
    couvert = np.zeros((int(y1 - y0) + 1, int(x1 - x0) + 1), bool)
    for b in autres:
        if b is vue["boite"] or list(b) == list(vue["boite"]) or b[3] <= y1:
            continue
        a0, a1 = int(max(b[0], x0) - x0), int(min(b[2], x1) - x0)
        c0, c1 = int(max(b[1], y0) - y0), int(min(b[3], y1) - y0)
        if a1 > a0 and c1 > c0:
            couvert[c0:c1, a0:a1] = True
    return float(couvert.sum()) / aire


def vue_nette(vue: dict, decoupe: dict | None, forme: tuple[int, int], autres: list = ()) -> float | None:
    """La valeur d'une vue pour fabriquer le meuble (le nombre de points de sa découpe), ou None si elle n'est pas nette."""
    if decoupe is None or not masques.sur(decoupe, vue["boite"]):
        return None
    if cache_devant(vue, list(autres)) > CACHE_MAX:
        return None
    m = decoupe["masque"]
    ys, xs = np.nonzero(m)
    if len(ys) < POINTS_MIN or ys.max() - ys.min() < HAUTEUR_MIN_PX:
        return None
    h, w = forme
    if xs.min() < BORD_PX or ys.min() < BORD_PX or xs.max() > w - 1 - BORD_PX or ys.max() > h - 1 - BORD_PX:
        return None
    # une découpe ÉCLATÉE en morceaux : le meuble est vu à travers autre chose (un buffet derrière des chaises), ce que TRELLIS.2
    # recollerait en inventant le reste
    nb, _, stats, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if nb > 1 and stats[1:, cv2.CC_STAT_AREA].max() < MORCEAU_PRINCIPAL * len(ys):
        return None
    return float(len(ys)) * float(decoupe.get("note", 1.0))


def detoure(bgr: np.ndarray, masque: np.ndarray) -> np.ndarray:
    """Le meuble seul, sur fond transparent, dans une image carrée (BGRA), avec une marge."""
    ys, xs = np.nonzero(masque)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    cote = int(max(y1 - y0, x1 - x0) * (1 + 2 * MARGE))
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
    toile = np.zeros((cote, cote, 4), np.uint8)
    sy0, sx0 = cy - cote // 2, cx - cote // 2
    ty0, tx0 = max(0, -sy0), max(0, -sx0)
    sy, sx = max(0, sy0), max(0, sx0)
    ey, ex = min(bgr.shape[0], sy0 + cote), min(bgr.shape[1], sx0 + cote)
    toile[ty0:ty0 + ey - sy, tx0:tx0 + ex - sx, :3] = bgr[sy:ey, sx:ex]
    alpha = (masque[sy:ey, sx:ex] * 255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.8)  # un bord à peine adouci
    toile[ty0:ty0 + ey - sy, tx0:tx0 + ex - sx, 3] = alpha
    # SOUS la transparence, un fond BLANC UNI : l'enchaînement de TRELLIS.2 se sert des couleurs, pas seulement de la
    # transparence ; avec le fond de la photo dessous, il fabriquait aussi le mur et le sol autour du meuble (1/12/2026)
    a = toile[..., 3:4].astype(np.float32) / 255.0
    toile[..., :3] = (toile[..., :3].astype(np.float32) * a + 255.0 * (1.0 - a)).astype(np.uint8)
    return cv2.resize(toile, (COTE_IMAGE, COTE_IMAGE), interpolation=cv2.INTER_AREA if cote > COTE_IMAGE else cv2.INTER_CUBIC)


def preparer(a) -> int:
    chaine, lecture, essai = a.chaine, a.lecture, a.essai
    fiche = json.loads((chaine / "cameras-photos-affinees.json").read_text(encoding="utf-8"))
    trace = {t["id"]: t for t in json.loads((chaine / "logement-meuble.trace.json").read_text(encoding="utf-8"))}
    choix = json.loads((chaine / "logement-meuble.modeles.json").read_text(encoding="utf-8"))
    dossier_photos, modele = RACINE / fiche["photos"], fiche.get("fichier", "{nom}.png")
    essai.mkdir(parents=True, exist_ok=True)
    meubles_du_logement = {m["id"]: m for m in json.loads((chaine / "logement-meuble.json").read_text(encoding="utf-8"))
                           .get("logement", {}).get("meubles", [])} or {
        m["id"]: m for m in json.loads((chaine / "logement-meuble.json").read_text(encoding="utf-8")).get("meubles", [])}
    candidats, photos, decoupes = [], {}, {}
    boites = {f.stem: {int(o["numero"]): o["boite"] for o in json.loads(f.read_text(encoding="utf-8"))}
              for f in (lecture / "envoi").glob("*.json")}
    for c in choix:
        faible = (c.get("note") is not None and c["note"] < a.note_faible) or (c.get("couleur") is not None and c["couleur"] > a.couleur_loin)
        if c["categorie"] not in FABRICABLES or not faible:
            continue
        meilleure = None
        for ident in c["meubles"]:
            for v in vues_du_groupe(trace, ident, boites):
                if v["photo"] not in photos:
                    photos[v["photo"]] = lire_image(dossier_photos / modele.format(nom=v["photo"]))
                    decoupes[v["photo"]] = masques.lire(lecture / "masques", v["photo"])
                bgr = photos[v["photo"]]
                valeur = vue_nette(v, decoupes[v["photo"]].get(v["numero"]), bgr.shape[:2], boites.get(v["photo"], {}).values())
                if valeur is not None and (meilleure is None or valeur > meilleure[0]):
                    meilleure = (valeur, v)
        raison = f"note {c.get('note')}, écart de couleur {c.get('couleur')} ({c.get('nom', '')[:50]})"
        if meilleure is None:
            print(f"  {c['categorie']:16s} ×{len(c['meubles'])} : faible ({raison}) mais AUCUNE vue nette : pas fabriqué")
            continue
        v = meilleure[1]
        # nommé d'après la photo et le rectangle d'où il vient : stable d'un passage de la chaîne à l'autre (les numéros des
        # meubles changent) ; un objet déjà fabriqué pour cette vue n'est jamais refait
        ident = f"{PREFIXE}{a.nom}_{v['photo']}_n{v['numero']}".replace("-", "")
        image = detoure(photos[v["photo"]], decoupes[v["photo"]][v["numero"]]["masque"])
        ecrire_image(essai / f"{ident}.png", image)
        places = [{"id": i, "categorie": meubles_du_logement[i]["categorie"], "position": meubles_du_logement[i]["position"],
                   "piece": meubles_du_logement[i].get("piece")} for i in c["meubles"] if i in meubles_du_logement]
        candidats.append({"ident": ident, "meubles": c["meubles"], "places": places, "categorie": c["categorie"], "photo": v["photo"],
                          "numero": v["numero"], "points": int(meilleure[0]), "raison": raison, "image": f"{ident}.png"})
        print(f"  {c['categorie']:16s} ×{len(c['meubles'])} : candidat ({raison}) ; vue {v['photo']} n°{v['numero']}")
    candidats.sort(key=lambda c: -c["points"] * len(c["meubles"]))
    candidats = candidats[:a.max]
    (essai / "candidats.json").write_text(json.dumps(candidats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(candidats)} candidat(s) → {essai / 'candidats.json'}")
    return 0


def sans_metal(glb: Path) -> int:
    """Un meuble fabriqué est MAT, non métallique (1/12/2026) : TRELLIS.2 estime du métal un peu partout (14 à 46 % en moyenne
    sur nos objets : une chaise en plastique, une bibliothèque en bois), et un métal sans reflet à renvoyer sort SOMBRE dans le
    film (chaises jaunes d'app-001 olive, bibliothèque blanche d'app-002 grise). Le réglage « métal » de chaque matière du GLB est
    mis à 0 (la rugosité estimée est gardée). Rend le nombre de matières changées."""
    import struct

    brut = glb.read_bytes()
    lj, _ = struct.unpack_from("<II", brut, 12)
    gltf = json.loads(brut[20:20 + lj])
    n = 0
    for m in gltf.get("materials", []):
        pbr = m.setdefault("pbrMetallicRoughness", {})
        if pbr.get("metallicFactor", 1.0) != 0.0:
            pbr["metallicFactor"] = 0.0
            n += 1
    if n:
        texte = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        texte += b" " * ((4 - len(texte) % 4) % 4)
        reste = brut[20 + lj:]
        total = 12 + 8 + len(texte) + len(reste)
        glb.write_bytes(struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(texte), 0x4E4F534A) + texte + reste)
    return n


def _lineaire(c) -> np.ndarray:
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(lin) -> np.ndarray:
    c = np.clip(np.asarray(lin, np.float32), 0.0, 1.0)
    return (np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def a_la_clarte_de_la_photo(glb: Path, image: Path) -> float:
    """La CLARTÉ de l'objet fabriqué ramenée à celle du meuble sur la photo (1/12/2026) : TRELLIS.2 rend souvent l'objet plus
    sombre que sur la photo (chaises gris clair d'app-001 fabriquées gris foncé). Un seul gain de clarté (en lumière linéaire,
    borné à GAIN_CLARTE), mesuré entre la médiane des points du meuble détouré et la médiane de la texture vue par les points
    de l'objet, appliqué à l'image de couleur du GLB (le bloc binaire est reconstruit). Rend le gain appliqué (1 = rien)."""
    import struct

    sys.path.insert(0, str(RACINE / "pc" / "essais-meubles-photo"))
    from apercu_glb import lire_glb

    photo = lire_image(image, cv2.IMREAD_UNCHANGED)
    dedans = photo[..., 3] > 200
    if dedans.sum() < 500:
        return 1.0
    clarte = lambda rgb: float(np.median(_lineaire(rgb).mean(-1)))  # noqa: E731
    vise = clarte(photo[..., :3][dedans][:, ::-1])
    _, couleurs = lire_glb(glb)  # (BGR, comme OpenCV)
    actuel = clarte(couleurs[:, ::-1])
    if actuel <= 1e-4:
        return 1.0
    gain = float(np.clip(vise / actuel, *GAIN_CLARTE))
    if abs(gain - 1.0) < 0.05:
        return 1.0
    brut, lj, gltf = _lire_json_glb(glb)
    debut_bin = 20 + lj
    lb, _ = struct.unpack_from("<II", brut, debut_bin)
    binaire = bytearray(brut[debut_bin + 8:debut_bin + 8 + lb])
    sources = set()
    for m in gltf.get("materials", []):
        tex = (m.get("pbrMetallicRoughness") or {}).get("baseColorTexture")
        if tex is not None:
            sources.add(gltf["textures"][tex["index"]]["source"])
    remplaces = {}
    for s in sources:
        im = gltf["images"][s]
        v = gltf["bufferViews"][im["bufferView"]]
        o = v.get("byteOffset", 0)
        bgr = cv2.imdecode(np.frombuffer(bytes(binaire[o:o + v["byteLength"]]), np.uint8), cv2.IMREAD_UNCHANGED)
        couleur = bgr[..., :3]
        couleur = _srgb(_lineaire(couleur) * gain)
        if bgr.shape[-1] == 4:
            couleur = np.concatenate([couleur, bgr[..., 3:]], -1)
        format_ = ".png" if im.get("mimeType", "image/png") == "image/png" else ".jpg"
        remplaces[im["bufferView"]] = cv2.imencode(format_, couleur)[1].tobytes()
    # le bloc binaire refait : chaque vue à la suite, alignée sur 4 octets
    nouveau = bytearray()
    for i, v in sorted(enumerate(gltf["bufferViews"]), key=lambda iv: iv[1].get("byteOffset", 0)):
        o = v.get("byteOffset", 0)
        octets = remplaces.get(i, bytes(binaire[o:o + v["byteLength"]]))
        nouveau += b"\0" * ((4 - len(nouveau) % 4) % 4)
        v["byteOffset"], v["byteLength"] = len(nouveau), len(octets)
        nouveau += octets
    nouveau += b"\0" * ((4 - len(nouveau) % 4) % 4)
    gltf["buffers"][0]["byteLength"] = len(nouveau)
    gltf.setdefault("asset", {}).setdefault("extras", {})["atelya_gain_clarte"] = round(gain, 3)
    texte = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    texte += b" " * ((4 - len(texte) % 4) % 4)
    total = 12 + 8 + len(texte) + 8 + len(nouveau)
    glb.write_bytes(struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(texte), 0x4E4F534A) + texte
                    + struct.pack("<II", len(nouveau), 0x004E4942) + bytes(nouveau))
    return gain


def fabriquer(a) -> int:
    essai = a.essai
    candidats = json.loads((essai / "candidats.json").read_text(encoding="utf-8"))
    rangement = BIBLIOTHEQUE / "essais-trellis"
    rangement.mkdir(parents=True, exist_ok=True)
    for c in candidats:
        cible = rangement / f"{c['ident']}.glb"
        if cible.is_file():
            print(f"  {c['ident']} : déjà fabriqué")
            continue
        shutil.copyfile(essai / c["image"], COMFYUI / "input" / c["image"])
        avant = set((COMFYUI / "output").rglob("*.glb"))
        debut = time.time()
        # détourage par BiRefNet DANS l'enchaînement (MIT, installé avec ComfyUI) : la transparence de notre image n'y est pas
        # suivie (essais du 1/12/2026 : le mur, le sol ou le fond blanc étaient fabriqués avec le meuble)
        r = subprocess.run([sys.executable, str(RACINE / "pc" / "essais-meubles-photo" / "comfyui_trellis2.py"), c["image"], c["ident"],
                            "--detourage", "birefnet"],
                           cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace")
        (essai / f"{c['ident']}.log").write_text(r.stdout + r.stderr + f"\ncode={r.returncode}\n", encoding="utf-8")
        nouveaux = sorted(set((COMFYUI / "output").rglob("*.glb")) - avant, key=lambda f: f.stat().st_mtime)
        if r.returncode != 0 or not nouveaux:
            print(f"PLANTÉ : {c['ident']} : voir {essai / (c['ident'] + '.log')}", flush=True)
            return 1
        shutil.copyfile(nouveaux[-1], cible)
        if c["categorie"] not in METALLIQUES:
            sans_metal(cible)
        # (a_la_clarte_de_la_photo : EN RÉSERVE, 1/12/2026 : gains mesurés de 0,6 à 2,5, faussés par les parties cachées de
        # l'objet et ce qui encombre le meuble sur la photo ; à juger d'abord dans le film avec les objets mats)
        print(f"  {c['ident']} : fabriqué en {time.time() - debut:.0f} s → {cible}", flush=True)
    return 0


def _lire_json_glb(glb: Path):
    import struct

    brut = glb.read_bytes()
    lj, _ = struct.unpack_from("<II", brut, 12)
    return brut, lj, json.loads(brut[20:20 + lj])


def _ecrire_json_glb(glb: Path, brut: bytes, lj: int, gltf: dict) -> None:
    import struct

    texte = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    texte += b" " * ((4 - len(texte) % 4) % 4)
    reste = brut[20 + lj:]
    glb.write_bytes(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(texte) + len(reste)) + struct.pack("<II", len(texte), 0x4E4F534A)
                    + texte + reste)


def _quart_de_tour(gltf: dict) -> bool:
    return bool((gltf.get("asset", {}).get("extras") or {}).get("atelya_quart_de_tour"))


def dimensions_de_l_objet(glb: Path) -> tuple[float, float, float]:
    """(largeur, profondeur, hauteur) de l'objet fabriqué, d'après 98 % de ses points (une poussière isolée ne compte pas) ;
    un objet qu'Atelya a tourné d'un quart de tour (`orienter`) a sa largeur et sa profondeur échangées."""
    sys.path.insert(0, str(RACINE / "pc" / "essais-meubles-photo"))
    from apercu_glb import lire_glb

    points, _ = lire_glb(glb)  # glTF : x largeur, y hauteur, z profondeur
    etendue = lambda v: float(np.percentile(v, 99) - np.percentile(v, 1))  # noqa: E731
    largeur, profondeur, hauteur = etendue(points[:, 0]), etendue(points[:, 2]), etendue(points[:, 1])
    if _quart_de_tour(_lire_json_glb(glb)[2]):
        largeur, profondeur = profondeur, largeur
    return largeur, profondeur, hauteur


def orienter(glb: Path, categorie: str) -> bool:
    """Un meuble ALLONGÉ (canapé, lit, buffet, table basse…) a son avant sur son GRAND côté : s'il est fabriqué de travers
    (profondeur nettement plus grande que la largeur : canapé d'app-002, 1/12/2026), il est tourné d'un quart de tour autour de
    la verticale (rotation du nœud racine du GLB ; marque `atelya_quart_de_tour`). Rend vrai s'il a été tourné."""
    if categorie not in ALLONGES:
        return False
    largeur, profondeur, _ = dimensions_de_l_objet(glb)
    brut, lj, gltf = _lire_json_glb(glb)
    if _quart_de_tour(gltf) or profondeur <= ALLONGE_MIN * largeur:
        return False
    # le SENS du quart de tour : le côté le plus HAUT (dossier d'un canapé, tête d'un lit) va vers l'arrière (−z du glTF, +Y de
    # Blender : l'avant des modèles est vers −Y). Quart de tour de +90° : z' = −x (le côté +x passe à l'arrière).
    sys.path.insert(0, str(RACINE / "pc" / "essais-meubles-photo"))
    from apercu_glb import lire_glb

    points, _ = lire_glb(glb)
    hauts = points[points[:, 1] >= np.percentile(points[:, 1], 85)]
    milieu = (np.percentile(points[:, 0], 99) + np.percentile(points[:, 0], 1)) / 2
    plus = float(hauts[:, 0].mean()) >= milieu
    s = 0.7071067811865476
    for i in (gltf.get("scenes") or [{}])[gltf.get("scene", 0)].get("nodes", []):
        noeud = gltf["nodes"][i]
        if "matrix" in noeud:
            return False  # (jamais vu sur un objet de TRELLIS.2 : on ne touche pas)
        noeud["rotation"] = [0.0, s if plus else -s, 0.0, s]
    gltf.setdefault("asset", {}).setdefault("extras", {})["atelya_quart_de_tour"] = True
    _ecrire_json_glb(glb, brut, lj, gltf)
    return True


def part_du_morceau_principal(glb: Path) -> float:
    """La part de la silhouette de l'objet (vue de face ET de côté, la plus faible des deux) qui tient en UN morceau. Des pieds
    éparpillés sous une table, un objet en miettes : un meuble vu à travers d'autres meubles, recollé de travers (table du
    logement A, 1/12/2026)."""
    sys.path.insert(0, str(RACINE / "pc" / "essais-meubles-photo"))
    from apercu_glb import lire_glb

    points, _ = lire_glb(glb)
    parts = []
    for horizontal in (0, 2):  # de face (x, y), de côté (z, y)
        u, v = points[:, horizontal], points[:, 1]
        etendue = max(float(np.ptp(u)), float(np.ptp(v)), 1e-6)
        cote = 300
        iu = np.clip(((u - u.min()) / etendue * (cote - 1)).astype(int), 0, cote - 1)
        iv = np.clip(((v.max() - v) / etendue * (cote - 1)).astype(int), 0, cote - 1)
        image = np.zeros((cote, cote), np.uint8)
        image[iv, iu] = 1
        image = cv2.dilate(image, np.ones((3, 3), np.uint8))
        nb, _, stats, _ = cv2.connectedComponentsWithStats(image, 8)
        aires = stats[1:, cv2.CC_STAT_AREA]
        parts.append(float(aires.max()) / float(aires.sum()) if len(aires) else 0.0)
    return min(parts)


def proportions_de_face(glb: Path) -> float | None:
    """Hauteur / largeur de l'objet fabriqué vu de face (repère de Blender : avant vers −Y, z en haut)."""
    largeur, _, hauteur = dimensions_de_l_objet(glb)
    return hauteur / largeur if largeur > 1e-6 else None


def proportions_de_la_photo(image: Path) -> float | None:
    """Hauteur / largeur du meuble détouré (la partie opaque de l'image donnée à TRELLIS.2)."""
    im = lire_image(image, cv2.IMREAD_UNCHANGED)
    ys, xs = np.nonzero(im[..., 3] > 127)
    return float(np.ptp(ys) + 1) / float(np.ptp(xs) + 1) if len(xs) else None


def objet_fidele(glb: Path, image: Path, categorie: str = "") -> tuple[bool, str]:
    """CONTRÔLE avant de poser (1/12/2026) : vu de face, l'objet fabriqué a-t-il à peu près les proportions du meuble sur la
    photo ? (une bibliothèque haute et étroite fabriquée en panneau carré : refusée, le modèle du catalogue reste). La photo
    est vue de trois quarts : l'écart permis est large (PROPORTIONS_MAX)."""
    o, p = proportions_de_face(glb), proportions_de_la_photo(image)
    if o is None or p is None:
        return False, "proportions illisibles"
    rapport = max(o, p) / min(o, p)
    largeur, profondeur, _ = dimensions_de_l_objet(glb)
    plaque = profondeur < PROFONDEUR_MIN * largeur  # une plaque mince n'est pas un meuble (bibliothèque sans étagères)
    entier = part_du_morceau_principal(glb)
    if entier < MORCEAU_OBJET:
        return False, f"objet en morceaux : {entier:.0%} seulement tient en un morceau"
    texte = f"hauteur/largeur : photo {p:.2f}, objet {o:.2f} (rapport {rapport:.2f}) ; profondeur/largeur {profondeur / max(largeur, 1e-6):.2f}"
    if categorie in BAS:
        # un meuble BAS est vu d'en haut sur la photo (on voit son dessus) : ses proportions sur l'image ne disent rien de sa
        # hauteur (table basse d'app-001 refusée à tort) ; on vérifie qu'elles sont vraisemblables pour sa sorte
        bas, haut = BAS[categorie]
        return bas <= o <= haut and not plaque, texte + f" ; vraisemblable pour un(e) {categorie} : {bas}-{haut}"
    return rapport <= PROPORTIONS_MAX and not plaque, texte


def poser(a) -> int:
    donnees = json.loads(a.logement.read_text(encoding="utf-8"))
    logement = donnees.get("logement", donnees)
    candidats = json.loads((a.essai / "candidats.json").read_text(encoding="utf-8"))
    rangement = BIBLIOTHEQUE / "essais-trellis"
    # les meubles du groupe, retrouvés dans CE logement : par leur identifiant, ou (logement refait depuis, les numéros ont pu
    # changer) par leur sorte et leur place dans le logement d'où viennent les candidats (`--reference`), à moins de RETROUVE_M
    reference = None
    if a.reference is not None:
        r = json.loads(a.reference.read_text(encoding="utf-8"))
        reference = {m["id"]: m for m in r.get("logement", r)["meubles"]}
    elif all(c.get("places") for c in candidats):
        reference = {p["id"]: p for c in candidats for p in c["places"]}
    pris = set()
    poses = 0
    for c in candidats:
        if not (rangement / f"{c['ident']}.glb").is_file():
            continue
        if c["categorie"] not in FABRICABLES:  # (une sorte retirée depuis la préparation : les lits, 1/12/2026)
            print(f"  {c['categorie']:14s} {c['ident']} : sorte qui n'est plus fabriquée : le modèle du catalogue reste")
            continue
        orienter(rangement / f"{c['ident']}.glb", c["categorie"])
        fidele, pourquoi = objet_fidele(rangement / f"{c['ident']}.glb", a.essai / c["image"], c["categorie"])
        if not fidele:
            print(f"  {c['categorie']:14s} {c['ident']} : REFUSÉ ({pourquoi}) : le modèle du catalogue reste")
            continue
        cibles = []
        for ident in c["meubles"]:
            if reference is None:
                cibles += [m for m in logement["meubles"] if m["id"] == ident]
                continue
            r = reference.get(ident)
            if r is None:
                continue
            proches = [m for m in logement["meubles"] if m["categorie"] == r["categorie"] and m["id"] not in pris
                       and float(np.hypot(*(np.asarray(m["position"]) - np.asarray(r["position"])))) < RETROUVE_M]
            if not proches:  # (meubles identiques déplacés par un autre calage : même sorte, même pièce, le plus proche)
                proches = [m for m in logement["meubles"] if m["categorie"] == r["categorie"] and m["id"] not in pris
                           and m.get("piece") == r.get("piece")]
            if proches:
                choisi = min(proches, key=lambda m: float(np.hypot(*(np.asarray(m["position"]) - np.asarray(r["position"])))))
                cibles.append(choisi)
                pris.add(choisi["id"])
        for m in cibles:
            pris.add(m["id"])
            m["modele"] = c["ident"]
            m["source"] = f"{m.get('source', '')} ; modèle : essai TRELLIS.2 d'après {c['photo']}"
            poses += 1
        print(f"  {c['categorie']:14s} {c['ident']} → {[m['id'] for m in cibles]}")
    a.sortie.parent.mkdir(parents=True, exist_ok=True)
    a.sortie.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{poses} meuble(s) avec un objet fabriqué → {a.sortie}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sous = ap.add_subparsers(dest="action", required=True)
    p = sous.add_parser("preparer")
    p.add_argument("chaine", type=Path)
    p.add_argument("lecture", type=Path)
    p.add_argument("essai", type=Path)
    p.add_argument("--max", type=int, default=6)
    p.add_argument("--note-faible", type=float, default=NOTE_FAIBLE)
    p.add_argument("--couleur-loin", type=float, default=COULEUR_LOIN)
    p.add_argument("--nom", default="", help="préfixe du logement dans le nom des objets (ex. app001)")
    p = sous.add_parser("fabriquer")
    p.add_argument("essai", type=Path)
    p = sous.add_parser("poser")
    p.add_argument("logement", type=Path)
    p.add_argument("essai", type=Path)
    p.add_argument("sortie", type=Path)
    p.add_argument("--reference", type=Path, help="le logement meublé d'où viennent les candidats (si le logement a été refait)")
    a = ap.parse_args()
    return {"preparer": preparer, "fabriquer": fabriquer, "poser": poser}[a.action](a)


if __name__ == "__main__":
    sys.exit(main())
