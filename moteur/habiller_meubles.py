r"""LA FORME DU CATALOGUE, L'HABILLAGE DE LA PHOTO (2/12/2026, semaine en autonomie, accord de NT : « on pourrait essayer cette
technique pour voir ce que cela donne »).

Pourquoi : un meuble du catalogue (ABO, ~6 400 modèles) garde SON tissu et SA couleur ; quand aucun modèle n'a la couleur vue sur
la photo du client, le film montre un meuble d'une autre couleur (fauteuil jaune d'app-001 longtemps sorti crème). L'œil reconnaît
un meuble d'abord à sa couleur et à sa matière, ensuite à sa forme exacte. On garde donc la FORME du modèle choisi et on le
REPEINT de la couleur vue sur la photo.

Comment (couche 1, la couleur) : 198 modèles ABO sur 200 n'ont qu'une matière, faite d'UNE image (mesuré le 2/12). Dans cette
image, les couleurs sont rangées en quelques familles (k-moyennes, espace Lab) ; la famille du TISSU est celle de la couleur
dominante du modèle (la même mesure que `moteur.meubles.couleur_texture`) ; ses pixels sont multipliés, en lumière linéaire, par
le rapport « couleur de la photo / couleur de cette famille » : ombres, plis et grain gardés, pieds et cadre d'une autre couleur
laissés tels quels (fondu doux entre les deux). Le modèle repeint est écrit à part (le fichier du catalogue n'est jamais touché),
et le meuble du plan reçoit son chemin : Blender, le paquet et Unreal suivent sans rien changer.

Pas encore : la matière (velours, cuir, lin : couche 2), le motif pris sur la photo (couche 3).
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

import numpy as np

VERSION = "0.1.3"
ECART_MIN = 10.0  # écart de couleur (Lab) sous lequel le modèle est déjà de la bonne couleur : on n'y touche pas
FAMILLES = 4  # familles de couleurs cherchées dans l'image du modèle
MEME_MATIERE = 24.0  # deux familles à moins de cet écart (Lab) sont deux nuances d'une même matière
TAILLE_MAX = 2048  # Blender lit de toute façon les images à 2048 points (moteur/blender/poser_meubles.TEXTURE_RENDU)
ECART_COULEUR_GARDE = 0.5  # part des écarts de couleur (pas de clarté) de l'image d'origine gardée autour de la nouvelle couleur
ALBEDO_MAX = 0.88  # aucun tissu ne renvoie plus de 88 % de la lumière
DOSSIER = "meubles-habilles"
# les luminaires : leur couleur sur la photo est surtout celle de leur lumière (ou du plafond à contre-jour) ; on ne les repeint pas
# (même règle que le choix des modèles ressemblants, outils/habillage/meubles_ressemblants.LUMINAIRES)
NON_REPEINTS = ("suspension", "lampe", "lampadaire", "applique", "plafonnier", "lustre", "spots",
                "tableau", "miroir", "horloge")  # (une image, un reflet, un cadran : pas une couleur de matière)
# UNE COULEUR SÛRE SEULEMENT (2/12/2026, vu dans Blender sur app-001) : la couleur « vue » d'un meuble de deux matières (bureau en
# bois clair et blanc) est la moyenne des deux, un gris-beige que le meuble n'a nulle part ; repeint de cette moyenne, le bureau
# sortait grisâtre. On ne repeint donc que d'une couleur SÛRE : dite par la lecture (« blanc », « jaune », « bois foncé » :
# moteur.equipements.COULEURS), ou nettement colorée (vivacité ≥ VIVE_SURE, chroma Lab : un jaune moutarde, un rouge).
VIVE_SURE = 35.0


def couleur_sure(rvb) -> bool:
    from moteur.equipements import COULEURS

    if tuple(int(c) for c in rvb) in {tuple(v) for v in COULEURS.values()}:
        return True
    lab = _lab(rvb)[0]
    return float(np.hypot(lab[1], lab[2])) >= VIVE_SURE


def _lin(srgb01):
    c = np.asarray(srgb01, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _srgb(lin):
    c = np.clip(np.asarray(lin, float), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _lab(rvb255) -> np.ndarray:
    import cv2

    a = np.asarray(rvb255, np.float32).reshape(-1, 1, 3) / 255.0
    return cv2.cvtColor(a, cv2.COLOR_RGB2LAB).reshape(-1, 3)


def ecart(rvb_a, rvb_b) -> float:
    return float(np.linalg.norm(_lab(rvb_a)[0] - _lab(rvb_b)[0]))


# ---------------------------------------------------------------------------------------------------------------- le fichier glb
def lire_glb(donnees: bytes) -> tuple[dict, bytes]:
    if donnees[:4] != b"glTF":
        raise ValueError("pas un fichier glb")
    n_json = struct.unpack_from("<I", donnees, 12)[0]
    doc = json.loads(donnees[20:20 + n_json])
    binaire = b""
    pos = 20 + n_json
    if pos + 8 <= len(donnees):
        n_bin = struct.unpack_from("<I", donnees, pos)[0]
        binaire = donnees[pos + 8:pos + 8 + n_bin]
    return doc, binaire


def ecrire_glb(doc: dict, binaire: bytes) -> bytes:
    j = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    j += b" " * (-len(j) % 4)
    binaire += b"\0" * (-len(binaire) % 4)
    total = 12 + 8 + len(j) + 8 + len(binaire)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j
            + struct.pack("<I4s", len(binaire), b"BIN\0") + binaire)


def remplacer_vues(doc: dict, binaire: bytes, nouvelles: dict[int, bytes]) -> bytes:
    """Le morceau binaire refait, les vues `nouvelles` ({indice de la vue: octets}) remplacées ; les décalages des vues sont
    recalculés (alignés sur 4 octets). Les « accessors » gardent leur décalage DANS leur vue : rien d'autre à changer."""
    vues = doc.get("bufferViews", [])
    morceaux = []
    pos = 0
    for k, v in enumerate(vues):
        if v.get("buffer", 0) != 0:
            continue
        octets = nouvelles.get(k)
        if octets is None:
            debut = v.get("byteOffset", 0)
            octets = binaire[debut:debut + v["byteLength"]]
        pad = -pos % 4
        morceaux.append(b"\0" * pad)
        pos += pad
        v["byteOffset"] = pos
        v["byteLength"] = len(octets)
        morceaux.append(octets)
        pos += len(octets)
    sortie = b"".join(morceaux)
    if doc.get("buffers"):
        doc["buffers"][0]["byteLength"] = len(sortie)
    return sortie


# ------------------------------------------------------------------------------------------------------------- repeindre une image
def familles(pixels_rvb255: np.ndarray, k: int = FAMILLES, graine: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Les k familles de couleurs (centres Lab) d'un ensemble de pixels, et l'appartenance de chacun."""
    import cv2

    lab = _lab(pixels_rvb255)
    rng = np.random.default_rng(graine)
    echant = lab[rng.choice(len(lab), size=min(len(lab), 20000), replace=False)]
    k = max(1, min(k, len(echant)))
    critere = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
    cv2.setRNGSeed(graine)
    _, _, centres = cv2.kmeans(echant.astype(np.float32), k, None, critere, 3, cv2.KMEANS_PP_CENTERS)
    d = np.linalg.norm(lab[:, None, :] - centres[None, :, :], axis=2)
    return centres, d


def repeindre_image(img_rvb255: np.ndarray, cible_rvb255) -> tuple[np.ndarray, dict]:
    """L'image (h, w, 3, RVB 0-255) dont la famille de couleur DOMINANTE prend la couleur `cible`, ombres et grain gardés.
    Rend (image, détail)."""
    h, w = img_rvb255.shape[:2]
    px = img_rvb255.reshape(-1, 3).astype(np.float32)
    utiles = px.sum(1) > 0.06 * 255 * 3 / 3  # les zones noires inutilisées de l'image (comme `couleur_texture`)
    if utiles.sum() < 50:
        return img_rvb255, {"change": False, "raison": "image vide"}
    centres, d = familles(px[utiles])
    appart = d.argmin(1)
    parts = np.bincount(appart, minlength=len(centres)) / len(appart)
    # la famille du tissu : celle de la couleur dominante (médiane), comme la couleur que le choix du modèle a comparée
    lin_utiles = _lin(px[utiles] / 255.0)
    mediane = _srgb(np.median(lin_utiles, 0)) * 255
    tissu = int(np.argmin(np.linalg.norm(centres - _lab(mediane)[0], axis=1)))
    if parts[tissu] < 0.15:  # la médiane tombe entre deux familles : la plus grande
        tissu = int(np.argmax(parts))
    # les familles PROCHES de celle du tissu en sont des nuances (veines claires et sombres d'un même bois : l'étagère d'app-001
    # n'était repeinte qu'à moitié, 2/12/2026) : elles comptent avec elle
    du_tissu = [j for j in range(len(centres)) if np.linalg.norm(centres[j] - centres[tissu]) <= MEME_MATIERE]
    autres = [j for j in range(len(centres)) if j not in du_tissu]
    # poids : 1 pour un pixel nettement du tissu, 0 pour une autre famille, fondu entre les deux
    proche = d[:, du_tissu].min(1)
    autre = d[:, autres].min(1) if autres else np.full(len(d), 1e9)
    ratio = proche / np.maximum(autre, 1e-3)
    poids_utiles = np.clip((1.4 - ratio) / 0.6, 0.0, 1.0)  # ratio ≤ 0,8 → 1 ; ≥ 1,4 → 0
    poids = np.zeros(len(px), np.float32)
    poids[utiles] = poids_utiles
    # Le transfert se fait en Lab (clarté, deux axes de couleur) : chaque pixel garde son ÉCART à la couleur de la famille
    # (ombres, plis, veines du bois), la famille prend la couleur visée. Un gain multiplicatif exagérait le grain d'un bois
    # sombre repeint en clair (étagère d'app-001 : veines noires sur fond blanc, 2/12/2026) ; ici l'écart de clarté est gardé tel
    # quel en éclaircissant, réduit en assombrissant (un fond foncé ne peut pas porter un relief clair), et les écarts de
    # couleur sont adoucis (un tissu peint d'une couleur unie ne garde pas les reflets colorés de l'ancien).
    francs = poids_utiles > 0.9
    lab_utiles = _lab(px[utiles])
    base_lab = np.median(lab_utiles[francs] if francs.sum() > 20 else lab_utiles, 0)
    cible_srgb = _srgb(np.minimum(_lin(np.asarray(cible_rvb255, float) / 255.0), ALBEDO_MAX)) * 255
    cible_lab = _lab(cible_srgb)[0]
    k_clarte = float(np.clip(cible_lab[0] / max(base_lab[0], 1.0), 0.35, 1.0))
    lab = _lab(px)
    nouv = np.empty_like(lab)
    nouv[:, 0] = cible_lab[0] + (lab[:, 0] - base_lab[0]) * k_clarte
    nouv[:, 1:] = cible_lab[1:] + (lab[:, 1:] - base_lab[1:]) * ECART_COULEUR_GARDE
    nouv[:, 0] = np.clip(nouv[:, 0], 0.0, 100.0)
    melange = lab + poids[:, None] * (nouv - lab)
    import cv2

    rvb = cv2.cvtColor(melange.reshape(h, w, 3).astype(np.float32), cv2.COLOR_LAB2RGB)
    sortie = np.clip(rvb * 255 + 0.5, 0, 255).astype(np.uint8)
    return sortie, {"change": True, "part_du_tissu": round(float(poids_utiles.mean()), 3),
                    "base": [round(float(v), 1) for v in base_lab], "cible": [round(float(v), 1) for v in cible_lab]}


# ----------------------------------------------------------------------------------------------------------- repeindre un modèle
def repeindre_modele(fichier: Path, cible_rvb255, sortie: Path) -> dict:
    """Écrit `sortie` = le modèle glb `fichier` repeint (image de couleur de chaque matière). Rend le détail."""
    import cv2

    doc, binaire = lire_glb(Path(fichier).read_bytes())
    nouvelles: dict[int, bytes] = {}
    details = []
    for mat in doc.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness") or {}
        tex = pbr.get("baseColorTexture")
        if tex is None:  # une matière sans image : sa couleur unie prend la cible
            lin = np.minimum(_lin(np.asarray(cible_rvb255, float) / 255.0), ALBEDO_MAX)
            pbr["baseColorFactor"] = [float(v) for v in lin] + [float((pbr.get("baseColorFactor") or [1, 1, 1, 1])[3])]
            mat["pbrMetallicRoughness"] = pbr
            details.append({"matiere": mat.get("name"), "couleur_unie": True})
            continue
        image = doc["images"][doc["textures"][tex["index"]]["source"]]
        if "bufferView" not in image:
            continue
        vue = doc["bufferViews"][image["bufferView"]]
        debut = vue.get("byteOffset", 0)
        img = cv2.imdecode(np.frombuffer(binaire[debut:debut + vue["byteLength"]], np.uint8), cv2.IMREAD_UNCHANGED)
        if img is None:
            continue
        alpha = img[:, :, 3:] if img.ndim == 3 and img.shape[2] == 4 else None
        rvb = cv2.cvtColor(img[:, :, :3] if img.ndim == 3 else cv2.cvtColor(img, cv2.COLOR_GRAY2BGR), cv2.COLOR_BGR2RGB)
        if max(rvb.shape[:2]) > TAILLE_MAX:
            k = TAILLE_MAX / max(rvb.shape[:2])
            rvb = cv2.resize(rvb, (int(rvb.shape[1] * k), int(rvb.shape[0] * k)), interpolation=cv2.INTER_AREA)
            if alpha is not None:
                alpha = cv2.resize(alpha, (rvb.shape[1], rvb.shape[0]), interpolation=cv2.INTER_AREA)[:, :, None]
        # le facteur de couleur de la matière multiplie l'image : on le neutralise dans la cible
        facteur = np.asarray((pbr.get("baseColorFactor") or [1, 1, 1, 1])[:3], float)
        cible = _srgb(_lin(np.asarray(cible_rvb255, float) / 255.0) / np.maximum(facteur, 1e-3)) * 255
        neuve, detail = repeindre_image(rvb, cible)
        bgr = cv2.cvtColor(neuve, cv2.COLOR_RGB2BGR)
        if alpha is not None:
            bgr = np.concatenate([bgr, alpha.reshape(bgr.shape[0], bgr.shape[1], 1)], axis=2)
            ok, octets = cv2.imencode(".png", bgr)
            image["mimeType"] = "image/png"
        else:
            ok, octets = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 92])
            image["mimeType"] = "image/jpeg"
        if ok:
            nouvelles[image["bufferView"]] = octets.tobytes()
            details.append({"matiere": mat.get("name"), **detail})
    nouveau = remplacer_vues(doc, binaire, nouvelles)
    sortie = Path(sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_bytes(ecrire_glb(doc, nouveau))
    return {"matieres": details}


def habiller(plan: dict, dossier: Path, memoire: dict | None = None, journal=lambda *_: None) -> int:
    """Pour chaque meuble du plan qui a un modèle du catalogue (`fichier`) et une couleur vue sur la photo (`couleur`) : si le
    modèle est d'une autre couleur (écart > ECART_MIN), il est repeint (<dossier>/meubles-habilles/…) et le meuble prend ce
    fichier. `memoire` = couleurs mesurées des modèles ({identifiant: [r, v, b]}). Rend le nombre de meubles habillés."""
    from moteur.meubles import couleur_texture

    memoire = {} if memoire is None else memoire
    faits: dict[str, str] = {}
    n = 0
    for m in plan.get("meubles") or []:
        # (3/12/2026) la couleur confirmée par la lecture des photos (`couleur_dite`) d'abord : elle est sûre par définition
        dite = m.get("couleur_dite")
        fichier, couleur = m.get("fichier"), (dite or m.get("couleur"))
        if not fichier or not couleur or m.get("sur_mesure") or not str(fichier).lower().endswith(".glb"):
            continue
        if "trellis" in str(m.get("modele") or ""):  # fabriqué d'après la photo : il en a déjà les couleurs
            continue
        if m.get("categorie") in NON_REPEINTS or not (dite or couleur_sure(couleur)):
            continue
        actuelle = memoire.get(m.get("modele"))
        if actuelle is None:
            actuelle = couleur_texture(fichier)
            memoire[m.get("modele")] = list(actuelle) if actuelle else None
        if actuelle is None or ecart(actuelle, couleur) <= ECART_MIN:
            continue
        cle = hashlib.sha1(f"{fichier}|{tuple(int(c) for c in couleur)}|{VERSION}".encode()).hexdigest()[:12]
        sortie = Path(dossier) / DOSSIER / f"{Path(fichier).stem}-{cle}.glb"
        if cle not in faits:
            if not sortie.is_file():
                try:
                    repeindre_modele(Path(fichier), couleur, sortie)
                except (ValueError, OSError, KeyError) as e:
                    journal(f"{m['id']} : pas repeint ({e})")
                    continue
            faits[cle] = str(sortie.resolve())
        m["fichier_catalogue"] = fichier
        m["fichier"] = faits[cle]
        m["source"] = str(m.get("source") or "") + f" ; repeint de la couleur de la photo ({tuple(actuelle)} → {tuple(couleur)})"
        journal(f"{m['id']} ({m['categorie']}) : {tuple(actuelle)} → {tuple(couleur)}")
        n += 1
    return n
