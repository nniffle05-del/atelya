r"""LE JUGE « MÊMES IMAGES » du chantier « accélérer le film » (28/11/2026) : deux tournages de la même vue, point par point.

    python pc/verification/comparer_vues_point_par_point.py <dossier A> <dossier B> [--planche sortie.jpg] [--photos photo-09 …]
    python pc/verification/comparer_vues_point_par_point.py <plan A> <plan B> --motif "image-*.png" --pas 12   (un plan en mouvement)

Pourquoi : tourner plus vite ne doit RIEN changer à l'image. Pour chaque vue-<photo>.png présente dans les deux dossiers :
l'écart moyen et l'écart au pire entre les deux images (sur 255), la part des points qui diffèrent de plus de 2 et de plus
de 8 sur 255, et l'écart de clarté d'ensemble. L'étalon : deux tournages faits de la MÊME manière (le bruit de fond du
calcul de la lumière) ; une nouvelle manière de tourner est « la même image » si elle ne s'écarte pas plus que cet étalon.
--planche : A | B | écart ×8, pour regarder où les images diffèrent.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.images import ecrire_image, lire_image  # noqa: E402


def comparer(a: np.ndarray, b: np.ndarray) -> dict:
    d = np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2)
    return {"moyen": float(d.mean()), "pire": int(d.max()), "plus_de_2": float((d > 2).mean() * 100),
            "plus_de_8": float((d > 8).mean() * 100), "clarte": float(b.mean() - a.mean())}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--planche", type=Path)
    ap.add_argument("--photos", nargs="*")
    ap.add_argument("--motif", default="vue-*.png", help="les images à comparer (« image-*.png » : un plan en mouvement)")
    ap.add_argument("--pas", type=int, default=1, help="une image sur N (plans en mouvement)")
    args = ap.parse_args()
    noms = sorted(p.name for p in args.a.glob(args.motif) if (args.b / p.name).is_file()
                  and (not args.photos or p.stem[4:] in args.photos))[::max(1, args.pas)]
    if not noms:
        print(f"PLANTÉ : aucune vue commune entre {args.a} et {args.b}")
        return 1
    print(f"{'vue':16} {'écart moyen':>12} {'au pire':>8} {'points > 2':>11} {'points > 8':>11} {'clarté':>8}   (sur 255 ; parts en %)")
    lignes, bilans = [], []
    for nom in noms:
        a, b = lire_image(args.a / nom), lire_image(args.b / nom)
        if a is None or b is None or a.shape != b.shape:
            print(f"{nom[4:-4]:16} tailles différentes ou image illisible : {None if a is None else a.shape} / {None if b is None else b.shape}")
            continue
        r = comparer(a, b)
        bilans.append(r)
        print(f"{nom[4:-4]:16} {r['moyen']:12.3f} {r['pire']:8d} {r['plus_de_2']:10.2f}% {r['plus_de_8']:10.2f}% {r['clarte']:+8.3f}")
        if args.planche:
            ecart = np.clip(np.abs(a.astype(np.int16) - b.astype(np.int16)) * 8, 0, 255).astype(np.uint8)
            lignes.append(np.concatenate([a, np.full((a.shape[0], 8, 3), 255, np.uint8), b, np.full((a.shape[0], 8, 3), 255, np.uint8), ecart], 1))
    if bilans:
        print(f"{'ENSEMBLE':16} {np.mean([r['moyen'] for r in bilans]):12.3f} {max(r['pire'] for r in bilans):8d} "
              f"{np.mean([r['plus_de_2'] for r in bilans]):10.2f}% {np.mean([r['plus_de_8'] for r in bilans]):10.2f}%")
    if args.planche and lignes:
        largeur = max(l.shape[1] for l in lignes)
        lignes = [np.pad(l, ((0, 6), (0, largeur - l.shape[1]), (0, 0)), constant_values=255) for l in lignes]
        args.planche.parent.mkdir(parents=True, exist_ok=True)
        ecrire_image(args.planche, np.concatenate(lignes, 0))
        print(f"planche (A | B | écart ×8) : {args.planche}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
