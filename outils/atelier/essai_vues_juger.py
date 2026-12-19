"""ESSAI, étape 3 : LES PHOTOS JUGENT. Chaque canapé (fabriqué ou du catalogue) est posé sur le sol de la pièce, on cherche LA place,
L'angle et LA taille (la même sur toutes les photos) où sa silhouette recouvre le mieux celle du vrai canapé, vue depuis l'appareil de
chaque photo. Note = recouvrement (intersection / union). Ce qu'un autre objet cache (la chaise, photo 07) ne compte pas.
Même liberté pour tous : place, angle, une seule échelle. Sans Blender, sur le processeur.

    python outils/atelier/essai_vues_juger.py            (tout : fabriqués présents + canapés du catalogue)
"""
import json
import math
import struct
import sys
import time
from pathlib import Path

import cv2
import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RACINE), str(RACINE / "outils" / "atelier")]
import essai_plusieurs_vues as ev  # noqa: E402
import fabriquer as fab  # noqa: E402
from memes_meubles import _rotation  # noqa: E402

ICI = ev.ICI
R = 4  # la recherche se fait sur des photos 4 fois plus petites ; la note finale à la taille réelle
TYPES = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}


def points_du_glb(f, n=250000, graine=0):
    """n points tirés au hasard sur la surface du modèle (hauteur = z, posé à 0, centré)."""
    b = Path(f).read_bytes()
    lj = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + lj])
    bloc = b[28 + lj:]

    def lire(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        t = np.dtype(TYPES[a["componentType"]])
        deb, pas = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", k * t.itemsize)
        if pas == k * t.itemsize:
            return np.frombuffer(bloc, t, a["count"] * k, deb).reshape(-1, k)
        brut = np.frombuffer(bloc, np.uint8, (a["count"] - 1) * pas + k * t.itemsize, deb)
        idx = np.arange(a["count"])[:, None] * pas + np.arange(k * t.itemsize)[None]
        return brut[idx].copy().view(t).reshape(-1, k)

    tris = []

    def noeud(i, M):
        nd = g["nodes"][i]
        if "matrix" in nd:
            m = np.array(nd["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = nd.get("rotation", (0, 0, 0, 1))
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            m = np.eye(4)
            m[:3, :3] = r * np.array(nd.get("scale", (1, 1, 1)))
            m[:3, 3] = nd.get("translation", (0, 0, 0))
        M = M @ m
        if "mesh" in nd:
            for p in g["meshes"][nd["mesh"]]["primitives"]:
                if p.get("extensions"):
                    raise ValueError("modèle comprimé")
                v = lire(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
                idx = lire(p["indices"]).ravel().astype(int) if "indices" in p else np.arange(len(v))
                tris.append(v[idx.reshape(-1, 3)])
        for e in nd.get("children", []):
            noeud(e, M)

    for i in g["scenes"][g.get("scene", 0)]["nodes"]:
        noeud(i, np.eye(4))
    t = np.concatenate(tris)
    aire = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
    rng = np.random.default_rng(graine)
    k = rng.choice(len(t), n, p=aire / aire.sum())
    a, c = rng.random(n), rng.random(n)
    s = a + c > 1
    a[s], c[s] = 1 - a[s], 1 - c[s]
    p = t[k, 0] + a[:, None] * (t[k, 1] - t[k, 0]) + c[:, None] * (t[k, 2] - t[k, 0])
    p = np.column_stack([p[:, 0], -p[:, 2], p[:, 1]])  # y vers le haut → z vers le haut
    bas, haut = t[..., 1].min(), t[..., 1].max()
    mi, ma = p.min(0), p.max(0)
    return p - np.array([(mi[0] + ma[0]) / 2, (mi[1] + ma[1]) / 2, bas]), np.array([ma[0] - mi[0], ma[1] - mi[1], haut - bas])


class Vue:
    def __init__(self, nom, o, autres, cam, toutes_sortes=False):
        self.nom, self.w, self.h = nom, *cam["format"]
        self.rot, self.pos = _rotation(cam["rotation_deg"]), np.array(cam["position"])
        self.f, self.d = cam["focale_mm"] / cam["capteur_mm"], cam["decentrement"]
        vrai = (np.asarray(o["masque"]) > 0)
        ignore = np.zeros_like(vrai)
        for x in autres:
            if x.get("masque") is not None and (toutes_sortes or x.get("sorte") in ("chaise", "table", "table_basse", "fauteuil")):  # devant, pas derrière
                ignore |= np.asarray(x["masque"]) > 0
        ignore &= ~vrai
        self.vrai, self.compte = {1: vrai}, {1: ~ignore}
        t = (self.w // R, self.h // R)
        self.vrai[R] = cv2.resize(vrai.astype(np.uint8), t, interpolation=cv2.INTER_AREA) > 0
        self.compte[R] = cv2.resize((~ignore).astype(np.uint8), t, interpolation=cv2.INTER_NEAREST) > 0

    def silhouette(self, pts, r):
        p = (pts - self.pos) @ self.rot
        p = p[p[:, 2] < -0.05]
        z = -p[:, 2]
        h, w = self.vrai[r].shape
        u = (self.w * (0.5 + self.f * p[:, 0] / z - self.d[0]) / r).astype(int)
        v = ((self.h / 2 - self.w * (self.f * p[:, 1] / z - self.d[1])) / r).astype(int)
        ok = (u >= 0) & (u < w) & (v >= 0) & (v < h)
        m = np.zeros((h, w), np.uint8)
        m[v[ok], u[ok]] = 1
        return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0

    def note(self, pts, r):
        s = self.silhouette(pts, r)
        c, v = self.compte[r], self.vrai[r]
        return (s & v & c).sum() / max(1, ((s | v) & c).sum())


def poser(p, q):
    x, y, a, k = q
    c, s = math.cos(a), math.sin(a)
    return np.column_stack([k * (p[:, 0] * c - p[:, 1] * s) + x, k * (p[:, 0] * s + p[:, 1] * c) + y, k * p[:, 2]])


def chercher(p, dims, vues, depart, largeur=1.65, angles=16):
    """La meilleure place : départs tous les 22°, puis pas de plus en plus fins."""
    petit = p[:9000]
    k0 = largeur / max(dims[:2])

    def val(q):
        if not 0.6 * k0 < q[3] < 1.5 * k0:
            return -1.0
        w = poser(petit, q)
        return float(np.mean([v.note(w, R) for v in vues]))

    def monter(q, pas, tours):
        q, n = list(q), val(q)
        for _ in range(tours):
            mieux = False
            for i in range(4):
                for s in (1, -1):
                    e = list(q)
                    e[i] += s * pas[i]
                    m = val(e)
                    if m > n:
                        q, n, mieux = e, m, True
            if not mieux:
                pas = [x / 2 for x in pas]
        return n, q

    departs = [monter((depart[0], depart[1], 2 * math.pi * i / angles, k0), [0.16, 0.16, 0.2, 0.1 * k0], 6) for i in range(angles)]
    departs.sort(reverse=True, key=lambda t: t[0])
    return max((monter(q, [0.06, 0.06, 0.08, 0.04 * k0], 22) for _n, q in departs[:4]), key=lambda t: t[0])


def preparer():
    vues, atelier = [], None
    tous = {}
    import poser_photos_lues as ppl
    for n, o, atelier in ev.vues():
        tous[n] = o
    d = RACINE.parent / "atelya" / "b2" / "semaine" / atelier["essai"] / ev.L
    lus = ppl.objets_des_photos(json.loads((d / "vues-blender" / "fiche.json").read_text(encoding="utf-8")), fab.LECTURES / ev.L)
    ppl.joindre_les_decoupes(lus, fab.LECTURES / ev.L)
    for n, o in tous.items():
        vues.append(Vue(n, o, [x for x in lus[n] if x.get("numero") != o["numero"]], atelier["photos"][n]["camera"]))
    return vues, atelier


def main():
    vues, _a = preparer()
    for v in vues:
        print(v.nom, "points ignorés (cachés par autre chose) :", int((~v.compte[1]).sum()), flush=True)
    pose = json.loads((fab.ATELIER / ev.L / "meubles-poses.json").read_text(encoding="utf-8"))["meubles"][0]
    cat = json.loads((fab.ATELIER / ev.L / "atelier.json").read_text(encoding="utf-8"))["catalogue"]["canape"]["modeles"]
    a_juger = {f"fabriqué {f.stem[7:]}": f for f in sorted(ICI.glob("canape-*.glb"))}
    a_juger["fabriqué ancien (photo 07, avant ce soir)"] = fab.ATELIER / ev.L / "fabriques" / "photo-07-2.glb"
    if "--sans-catalogue" not in sys.argv:
        a_juger |= {f"catalogue {m['id']}": m["fichier"] for m in cat}
        # et surtout ceux que l'atelier propose vraiment pour ce canapé (ils ne sont pas tous dans les 40 du menu)
        objets = json.loads((fab.ATELIER / ev.L / "objets-des-photos.json").read_text(encoding="utf-8"))
        groupe = next(o for o in objets["photo-07"] if o["numero"] == 2)["vues"]
        a_juger |= {f"catalogue {s['id']}": s["fichier"] for n, k in groupe for o in objets[n] if o["numero"] == k for s in o["suggestions"]}
    f_res = ICI / "notes.json"
    res = json.loads(f_res.read_text(encoding="utf-8")) if f_res.is_file() else {}
    for nom, f in a_juger.items():
        date = Path(f).stat().st_mtime
        if res.get(nom, {}).get("date") == date:
            continue
        t0 = time.time()
        try:
            p, dims = points_du_glb(f)
        except Exception as e:
            print("illisible", nom, e, flush=True)
            continue
        _n, q = chercher(p, dims, vues, (pose["x"], pose["y"]))
        w = poser(p, q)
        notes = {v.nom: round(float(v.note(w, 1)), 3) for v in vues}
        res[nom] = {"fichier": str(f), "date": date, "note": round(float(np.mean(list(notes.values()))), 3), "par_photo": notes,
                    "x": q[0], "y": q[1], "angle_deg": round(math.degrees(q[2]) % 360, 1), "echelle": q[3],
                    "taille_m": [round(float(d * q[3]), 2) for d in dims]}
        print(nom, res[nom]["note"], notes, res[nom]["angle_deg"], res[nom]["taille_m"], f"{q[3]:.2f}", f"{time.time() - t0:.0f} s", flush=True)
        f_res.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nCLASSEMENT")
    for nom, r in sorted(res.items(), key=lambda t: -t[1]["note"])[:12]:
        print(r["note"], nom, r["par_photo"], r["angle_deg"], r["taille_m"])


if __name__ == "__main__":
    main()
