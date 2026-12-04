r"""LE JUGE CONTRÔLÉ PAR NT (CLAUDE.md § 000, point 1 ; CHANTIERS.md, chantier 1) : des paires d'images À L'AVEUGLE.

La note d'ensemble ne vaut que si elle penche du même côté que NT. Aucune paire de l'historique ne porte son verdict (relu
le 4/12/2026) : on les lui montre donc au point hebdomadaire. Pour chaque paire : la photo du client, puis la maquette de deux
essais vue du même endroit, numérotées 1 et 2 au hasard, sans dire quel essai ni ce qu'en dit la note. NT répond « 1 », « 2 »
ou « pareil ».

    ..\atelya\.venv\Scripts\python.exe outils\atelya\paires_a_l_aveugle.py faire <essai A> <essai B> [--nombre 10]
        → <essai B>\note\paires-pour-nt\paire-01.jpg … (à montrer à NT) et <essai B>\note\paires-cle.json (à ne PAS montrer)
    ..\atelya\.venv\Scripts\python.exe outils\atelya\paires_a_l_aveugle.py verdict <essai B> 1 2 p 1 …
        → pour chaque paire, ce que NT a dit contre ce que dit la note, et le compte des accords (but : 8 sur 10 au moins)

Les paires choisies : les photos dont la note bouge le plus entre les deux essais, la moitié dans chaque sens quand il y en
a. Lit les deux bilan.json (aucune note recalculée, aucun réseau chargé). Les deux essais doivent avoir le même juge.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LARGEUR = 1400       # px : largeur d'une planche
PAREIL = 2.0         # points de la note d'une photo en dessous desquels la note dit « pareil »


def choisir(notes_a: dict, notes_b: dict, nombre: int) -> list[tuple[str, str, float]]:
    """Les (logement, photo, écart B − A) à montrer : les plus grands écarts, la moitié dans chaque sens s'il y en a."""
    ecarts = sorted(((L, n, notes_b[L][n] - v) for L, d in notes_a.items() if L in notes_b for n, v in d.items() if n in notes_b[L]),
                    key=lambda e: -abs(e[2]))
    monte, baisse = [e for e in ecarts if e[2] > 0], [e for e in ecarts if e[2] < 0]
    choix = monte[:nombre // 2] + baisse[:nombre - nombre // 2]
    for e in ecarts:  # un sens trop pauvre : on complète par les plus grands écarts restants
        if len(choix) >= nombre:
            break
        if e not in choix:
            choix.append(e)
    return sorted(choix, key=lambda e: (e[0], e[1]))


def cote_de_b(logement: str, photo: str, essai_a: str, essai_b: str) -> int:
    """1 ou 2 : le numéro sous lequel l'essai B est montré (au hasard, mais le même à chaque fois pour une paire donnée)."""
    return 1 + hashlib.sha256(f"{logement}|{photo}|{essai_a}|{essai_b}".encode()).digest()[0] % 2


def accord(dit: str, cote_b: int, ecart: float) -> bool:
    """NT (« 1 », « 2 », « p ») penche-t-il comme la note ? « pareil » s'accorde avec un écart de moins de PAREIL points."""
    if dit == "p":
        return abs(ecart) < PAREIL
    return (int(dit) == cote_b) == (ecart > 0) and abs(ecart) > 0


def _notes(bilan: dict) -> dict:
    return {L: {n: ph["bilan"]["note"] for n, ph in d["photos"].items()} for L, d in bilan["logements"].items()}


def faire(a) -> int:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    import note_d_ensemble as outil

    A, B = outil.dossier_de(a.essai_a), outil.dossier_de(a.essai_b)
    bilans = [json.loads((d / "note" / "bilan.json").read_text(encoding="utf-8")) for d in (A, B)]
    if bilans[0]["version"] != bilans[1]["version"]:
        print(f"PLANTÉ : juges différents ({bilans[0]['version']} et {bilans[1]['version']}) : renoter l'un des deux essais")
        return 1
    choix = choisir(_notes(bilans[0]), _notes(bilans[1]), a.nombre)
    sortie = B / "note" / "paires-pour-nt"
    sortie.mkdir(parents=True, exist_ok=True)
    for vieux in sortie.glob("paire-*.jpg"):
        vieux.unlink()
    try:
        police, petite = ImageFont.truetype("arialbd.ttf", 34), ImageFont.truetype("arial.ttf", 22)
    except OSError:
        police = petite = ImageFont.load_default()
    vide = argparse.Namespace(rendus=None, fiches=None)
    vues = {}
    for L in sorted({c[0] for c in choix}):
        for cle, essai in (("a", A), ("b", B)):
            lu = outil.photos_d_un_logement(essai, L, vide)
            if lu is None:
                print(f"PLANTÉ : {L} illisible dans {essai.name}")
                return 1
            vues[cle, L] = {v[0]: v for v in lu[1]}
    cle = {"essai_a": bilans[0]["essai"], "essai_b": bilans[1]["essai"], "juge": bilans[0]["version"], "paires": []}
    for k, (L, nom, ecart) in enumerate(choix, 1):
        va, vb = vues["a", L].get(nom), vues["b", L].get(nom)
        if va is None or vb is None:
            continue
        cote = cote_de_b(L, nom, cle["essai_a"], cle["essai_b"])
        gauche, droite = (vb[2], va[2]) if cote == 1 else (va[2], vb[2])
        photo = Image.fromarray(va[1])
        demi = LARGEUR // 2 - 6
        h_photo = int(photo.height * (LARGEUR * 0.6) / photo.width)
        h_rendu = int(photo.height * demi / photo.width)
        planche = Image.new("RGB", (LARGEUR, 60 + h_photo + 50 + h_rendu + 10), "white")
        d = ImageDraw.Draw(planche)
        d.text((10, 10), f"Paire {k} : laquelle des deux maquettes ressemble le plus à la photo ? 1, 2 ou pareil", fill="black", font=petite)
        planche.paste(photo.resize((int(LARGEUR * 0.6), h_photo)), (int(LARGEUR * 0.2), 50))
        y = 60 + h_photo
        for x, titre, image in ((0, "1", gauche), (LARGEUR // 2 + 6, "2", droite)):
            d.text((x + demi // 2 - 10, y), titre, fill="black", font=police)
            planche.paste(Image.fromarray(np.asarray(image)).resize((demi, h_rendu)), (x, y + 45))
        planche.save(sortie / f"paire-{k:02d}.jpg", quality=88)
        cle["paires"].append({"paire": k, "logement": L, "photo": nom, "cote_de_b": cote, "ecart_b_moins_a": round(ecart, 1)})
    (B / "note" / "paires-cle.json").write_text(json.dumps(cle, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(cle['paires'])} paire(s) pour NT : {sortie}  (la clé, à ne pas montrer : {B / 'note' / 'paires-cle.json'})")
    return 0


def verdict(a) -> int:
    import note_d_ensemble as outil

    f = outil.dossier_de(a.essai_b) / "note" / "paires-cle.json"
    cle = json.loads(f.read_text(encoding="utf-8"))
    if len(a.reponses) != len(cle["paires"]) or any(r not in ("1", "2", "p") for r in a.reponses):
        print(f"PLANTÉ : il faut {len(cle['paires'])} réponses, chacune « 1 », « 2 » ou « p » (pareil)")
        return 1
    bons = 0
    for p, dit in zip(cle["paires"], a.reponses):
        ok = accord(dit, p["cote_de_b"], p["ecart_b_moins_a"])
        bons += ok
        p["nt"] = dit
        mieux = "pareil" if abs(p["ecart_b_moins_a"]) < PAREIL else str(p["cote_de_b"] if p["ecart_b_moins_a"] > 0 else 3 - p["cote_de_b"])
        print(f"paire {p['paire']:2d} ({p['logement']} {p['photo']}) : NT dit {dit:1s}, la note dit {mieux} ({p['ecart_b_moins_a']:+.1f}) : {'accord' if ok else 'DÉSACCORD'}")
    cle["accords"] = bons
    f.write_text(json.dumps(cle, ensure_ascii=False, indent=1), encoding="utf-8")
    n = len(cle["paires"])
    print(f"ACCORDS : {bons} sur {n} (juge {cle['juge']}) : " + ("le juge penche comme NT" if bons >= 0.8 * n else "le juge NE penche PAS assez comme NT : à revoir avant de s'y fier"))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sous = ap.add_subparsers(dest="quoi", required=True)
    f = sous.add_parser("faire")
    f.add_argument("essai_a")
    f.add_argument("essai_b")
    f.add_argument("--nombre", type=int, default=10)
    v = sous.add_parser("verdict")
    v.add_argument("essai_b")
    v.add_argument("reponses", nargs="+")
    a = ap.parse_args()
    return faire(a) if a.quoi == "faire" else verdict(a)


if __name__ == "__main__":
    raise SystemExit(main())
