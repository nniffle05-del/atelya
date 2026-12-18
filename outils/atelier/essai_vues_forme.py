"""ESSAI : la NOTE DE FORME. Les appareils des photos ne sont pas retrouvés au centimètre (une même place ne peut pas coller partout :
chaque photo seule monte à 0,9, les six ensemble plafonnent à 0,8). Ici la TAILLE est la même pour toutes les photos, mais chaque
photo a le droit de décaler un peu la place (50 cm) et l'angle (15°) : ce qui reste de différence vient de la forme du meuble."""
import json
import math
import sys
import numpy as np
import essai_vues_juger as j


def forme(p, r, vues):
    petit = p[:12000]
    q0 = (r["x"], r["y"], math.radians(r["angle_deg"]))

    def monter(v, k):
        q, pas = list(q0), [0.12, 0.12, 0.08]
        n = v.note(j.poser(petit, (*q, k)), j.R)
        for _ in range(16):
            mieux = False
            for i in range(3):
                for s in (1, -1):
                    e = list(q)
                    e[i] += s * pas[i]
                    if abs(e[i] - q0[i]) > (0.26 if i == 2 else 0.5):
                        continue
                    m = v.note(j.poser(petit, (*e, k)), j.R)
                    if m > n:
                        q, n, mieux = e, m, True
            if not mieux:
                pas = [x / 2 for x in pas]
                if pas[0] < 0.008:
                    break
        return q

    mieux = None
    for f in (0.85, 0.92, 1.0, 1.08):
        k = r["echelle"] * f
        ns = {v.nom: round(float(v.note(j.poser(p, (*monter(v, k), k)), 1)), 3) for v in vues}
        n = float(np.mean(list(ns.values())))
        if mieux is None or n > mieux[0]:
            mieux = (n, ns, k)
    return mieux


if __name__ == "__main__":
    vues, _ = j.preparer()
    f_notes = j.ICI / "notes.json"
    f_forme = j.ICI / "notes-de-forme.json"
    faits = json.loads(f_forme.read_text(encoding="utf-8")) if f_forme.is_file() else {}
    notes = json.loads(f_notes.read_text(encoding="utf-8"))
    for nom, r in sorted(notes.items(), key=lambda t: (t[0].startswith("catalogue"), -t[1]["note"])):
        if faits.get(nom, {}).get("date") == r["date"]:
            continue
        p, dims = j.points_du_glb(r["fichier"])
        n, ns, k = forme(p, r, vues)
        faits[nom] = {"date": r["date"], "forme": round(n, 3), "par_photo": ns, "taille_m": [round(float(d * k), 2) for d in dims]}
        print(nom, faits[nom]["forme"], ns, faits[nom]["taille_m"], flush=True)
        f_forme.write_text(json.dumps(faits, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CLASSEMENT DE FORME")
    for nom, x in sorted(faits.items(), key=lambda t: -t[1]["forme"])[:8]:
        print(x["forme"], nom, x["taille_m"])
