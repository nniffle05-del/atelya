r"""APERÇU D'UN OBJET 3D (GLB) SUR LE PROCESSEUR SEUL (1/12/2026) : regarder un meuble fabriqué par TRELLIS.2 pendant que la carte
graphique est occupée (Blender et TRELLIS.2 ensemble sur la carte de 8 Go ont déjà planté). Rien d'installé : le GLB est lu à la
main (en-tête JSON + bloc binaire), les points du maillage prennent la couleur de leur texture, et sont projetés de face, de
trois quarts et de côté, avec un tampon de profondeur (le plus proche gagne).

    ..\atelya\.venv\Scripts\python.exe pc\essais-meubles-photo\apercu_glb.py <objet.glb> <image.jpg> [--photo <détouré.png>]

L'avant de l'objet est pris vers −Y après le passage au repère de Blender (comme les modèles du catalogue) : glTF (y en haut,
+z vers l'avant) → x, −z, y.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from moteur.images import ecrire_image, lire_image  # noqa: E402

TYPES = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
TAILLES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def lire_glb(chemin: Path):
    brut = chemin.read_bytes()
    magie, _, _ = struct.unpack_from("<III", brut, 0)
    if magie != 0x46546C67:
        raise SystemExit("PLANTÉ : ce n'est pas un GLB")
    lj, _ = struct.unpack_from("<II", brut, 12)
    gltf = json.loads(brut[20:20 + lj])
    debut_bin = 20 + lj
    lb, _ = struct.unpack_from("<II", brut, debut_bin)
    binaire = brut[debut_bin + 8:debut_bin + 8 + lb]

    def acces(i):
        a = gltf["accessors"][i]
        v = gltf["bufferViews"][a["bufferView"]]
        dt, n = TYPES[a["componentType"]], TAILLES[a["type"]]
        depart = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        pas = v.get("byteStride", 0)
        if pas and pas != np.dtype(dt).itemsize * n:
            brut_v = np.frombuffer(binaire, np.uint8, count=pas * a["count"], offset=depart).reshape(a["count"], pas)
            return brut_v[:, :np.dtype(dt).itemsize * n].copy().view(dt).reshape(a["count"], n)
        x = np.frombuffer(binaire, dt, count=a["count"] * n, offset=depart).reshape(a["count"], n)
        if a.get("normalized") and dt != np.float32:
            x = x.astype(np.float32) / np.iinfo(dt).max
        return x

    def image(i):
        im = gltf["images"][i]
        v = gltf["bufferViews"][im["bufferView"]]
        octets = binaire[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        return cv2.imdecode(np.frombuffer(octets, np.uint8), cv2.IMREAD_COLOR)

    points, couleurs = [], []
    for maillage in gltf.get("meshes", []):
        for p in maillage["primitives"]:
            pos = acces(p["attributes"]["POSITION"]).astype(np.float32)
            c = np.full((len(pos), 3), 180, np.uint8)
            mat = gltf["materials"][p["material"]] if "material" in p else {}
            tex = (mat.get("pbrMetallicRoughness") or {}).get("baseColorTexture")
            if tex is not None and "TEXCOORD_0" in p["attributes"]:
                uv = acces(p["attributes"]["TEXCOORD_0"]).astype(np.float32)
                img = image(gltf["textures"][tex["index"]]["source"])
                h, w = img.shape[:2]
                xs = np.clip((uv[:, 0] % 1.0) * (w - 1), 0, w - 1).astype(int)
                ys = np.clip((uv[:, 1] % 1.0) * (h - 1), 0, h - 1).astype(int)
                c = img[ys, xs]
            elif "COLOR_0" in p["attributes"]:
                c = (np.clip(acces(p["attributes"]["COLOR_0"])[:, :3], 0, 1) * 255).astype(np.uint8)[:, ::-1]
            points.append(pos)
            couleurs.append(c)
    return np.concatenate(points), np.concatenate(couleurs)


def vue(points, couleurs, angle_deg, cote=420):
    """Projection orthographique, l'appareil tourné de `angle_deg` autour de la verticale, un peu plongeant."""
    x, y, z = points[:, 0], -points[:, 2], points[:, 1]  # repère de Blender : z en haut, avant vers −Y
    a = np.radians(angle_deg)
    xr = x * np.cos(a) + y * np.sin(a)
    prof = -x * np.sin(a) + y * np.cos(a)  # vers l'appareil : petit = proche
    t = np.radians(15)
    zr = z * np.cos(t) + prof * np.sin(t)
    prof = prof * np.cos(t) - z * np.sin(t)
    etendue = max(np.ptp(xr), np.ptp(zr)) * 1.08
    u = ((xr - (xr.max() + xr.min()) / 2) / etendue + 0.5) * (cote - 1)
    v = (0.5 - (zr - (zr.max() + zr.min()) / 2) / etendue) * (cote - 1)
    ui, vi = np.round(u).astype(int), np.round(v).astype(int)
    ordre = np.argsort(-prof)  # du plus loin au plus proche : le plus proche écrit en dernier
    toile = np.full((cote, cote, 3), 235, np.uint8)
    for d in (1, 0):  # points un peu grossis pour boucher les trous
        for dy in range(-d, d + 1):
            for dx in range(-d, d + 1):
                uu, vv = np.clip(ui[ordre] + dx, 0, cote - 1), np.clip(vi[ordre] + dy, 0, cote - 1)
                toile[vv, uu] = couleurs[ordre]
    return toile


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("glb", type=Path)
    ap.add_argument("sortie", type=Path)
    ap.add_argument("--photo", type=Path)
    a = ap.parse_args()
    points, couleurs = lire_glb(a.glb)
    if len(points) > 1_500_000:
        garde = np.random.default_rng(0).choice(len(points), 1_500_000, replace=False)
        points, couleurs = points[garde], couleurs[garde]
    images = [vue(points, couleurs, angle) for angle in (0, 35, 90, 180)]
    if a.photo is not None:
        p = lire_image(a.photo, cv2.IMREAD_UNCHANGED)
        al = p[..., 3:4].astype(float) / 255 if p.shape[2] == 4 else 1.0
        p = (p[..., :3] * al + 235 * (1 - al)).astype(np.uint8)
        images = [cv2.resize(p, (420, 420))] + images
    ecrire_image(a.sortie, np.concatenate(images, 1))
    print(f"{a.glb.name} : {len(points)} points → {a.sortie}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
