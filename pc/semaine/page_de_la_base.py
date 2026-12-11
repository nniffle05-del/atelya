r"""LA PAGE DE LA BASE (12/12/2026) : toutes les vues d'un essai sur UNE page, « la photo du client | la maquette d'Atelya vue
du même endroit », logement par logement. Rien n'est recalculé : les images sont celles de l'essai.

    ..\atelya\.venv\Scripts\python.exe pc\semaine\page_de_la_base.py <essai> [logements…]

Sortie : ..\atelya\b2\semaine\<essai>\regard\index.html (à ouvrir d'un double-clic) et, à côté, une planche par photo.

Pourquoi : la base se juge VIDE, à côté de chaque photo, et PAR NT (CLAUDE.md § 000, point 4) ; il lui faut un outil simple,
pas Blender ni un dossier d'images à ouvrir une à une. Depuis le 10/12/2026 la chaîne ne pose plus aucun meuble : la maquette
d'un essai EST la base. Les photos du client ne quittent pas le PC : la page ne contient que des fichiers locaux.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE))
ATELYA = RACINE.parent / "atelya"
LOGEMENTS = ["app-001", "app-002", "app-004", "app-005", "app-006"]
HAUTEUR = 720  # hauteur d'une planche (pixels) : deux images de cette hauteur côte à côte
ECART = 12  # blanc entre la photo et la maquette
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from moteur.images import lire_image  # noqa: E402


def _image(chemin: Path):
    from PIL import Image

    im = lire_image(chemin)
    return None if im is None else Image.fromarray(im[:, :, 2::-1].copy())


def _lire(chemin: Path) -> dict:
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.is_file() else {}


def pieces_des_photos(dossier: Path) -> dict[str, str]:
    """{nom de la photo : nom de la pièce où elle est prise} d'un logement d'un essai (vide si l'essai ne le dit pas)."""
    cameras = (_lire(dossier / "cameras-photos-affinees.json") or _lire(dossier / "cameras-photos-seul.json")).get("cameras") or {}
    logement = _lire(dossier / "logement-meuble.json") or _lire(dossier / "logement-sols.json") or _lire(dossier / "logement-depart.json")
    noms = {p["id"]: p.get("nom") or p["id"] for p in logement.get("pieces") or []}
    return {photo: noms[c["piece"]] for photo, c in cameras.items() if c.get("piece") in noms}


def vues(dossier: Path) -> list[tuple[str, Path]]:
    """[(nom de la photo, image de la maquette)] d'un logement d'un essai, dans l'ordre des photos."""
    return [(f.stem[len("vue-"):], f) for f in sorted((dossier / "vues-blender" / "rendus").glob("vue-photo-*.png"))]


def photo_du_client(photos: Path, nom: str) -> Path | None:
    return next((f for f in sorted(photos.glob(nom + ".*")) if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")), None)


def planche(photo, rendu):
    """La photo du client et la maquette côte à côte, à la même taille (celle de la maquette, ramenée à HAUTEUR)."""
    from PIL import Image

    largeur = max(1, round(rendu.width * HAUTEUR / rendu.height))
    feuille = Image.new("RGB", (2 * largeur + ECART, HAUTEUR), (255, 255, 255))
    feuille.paste(photo.resize((largeur, HAUTEUR), Image.LANCZOS), (0, 0))
    feuille.paste(rendu.resize((largeur, HAUTEUR), Image.LANCZOS), (largeur + ECART, 0))
    return feuille


STYLE = """body{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f4f2ee;color:#222}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ccc;padding:10px 24px;z-index:2}
header a{margin-right:18px;color:#0b5cad;text-decoration:none;font-weight:600}
main{max-width:1500px;margin:0 auto;padding:8px 24px 60px}
h1{font-size:24px;margin:14px 0 6px}h2{font-size:22px;margin:44px 0 4px;border-top:3px solid #222;padding-top:14px}
h3{font-size:16px;margin:26px 0 6px}p.aide{max-width:980px;line-height:1.5}
.cotes{display:flex;justify-content:space-around;max-width:100%;font-size:13px;color:#555;margin:0 0 2px}
img{width:100%;height:auto;display:block;border:1px solid #bbb;background:#fff}"""


def page(essai: str, sections: list[tuple[str, list[tuple[str, str, str]]]]) -> str:
    """La page : `sections` = [(logement, [(titre de la vue, fichier de la planche, ancre)])]."""
    e = html.escape
    liens = "".join(f'<a href="#{e(lg)}">{e(lg)} ({len(v)} vues)</a>' for lg, v in sections)
    corps = []
    for lg, liste in sections:
        corps.append(f'<h2 id="{e(lg)}">{e(lg)}</h2>')
        for titre, fichier, ancre in liste:
            corps.append(f'<h3 id="{e(ancre)}">{e(titre)}</h3><div class="cotes"><span>la photo du client</span>'
                         f'<span>la maquette d\'Atelya, du même endroit</span></div>'
                         f'<a href="{e(fichier)}" target="_blank"><img loading="lazy" src="{e(fichier)}" alt="{e(titre)}"></a>')
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>La base d\'Atelya, essai {e(essai)}</title>'
            f'<style>{STYLE}</style></head><body><header>{liens}</header><main>'
            f'<h1>La base d\'Atelya à côté de chaque photo (essai {e(essai)})</h1>'
            '<p class="aide">À gauche, la photo du client. À droite, la maquette faite par Atelya seul, vue du même endroit, '
            '<b>sans aucun meuble</b> : c\'est voulu. Ce qu\'il faut regarder : <b>les sols, les murs, le plafond, les fenêtres, '
            'les portes et les cheminées</b> (leur place, leur taille, leur couleur). La cuisine, la salle de bains et les meubles '
            'ne sont pas posés. Un clic sur une image l\'ouvre en grand.</p>'
            + "".join(corps) + '</main></body></html>')


def faire(dossier_essai: Path, photos_clients: Path, logements: list[str], journal=print) -> Path | None:
    """Fabrique les planches et la page d'un essai ; rend le chemin de la page (None si aucune vue)."""
    sortie = dossier_essai / "regard"
    sections = []
    for lg in logements:
        dossier = dossier_essai / lg
        noms = pieces_des_photos(dossier)
        liste = []
        for nom, f in vues(dossier):
            source = photo_du_client(photos_clients / lg / "photos", nom)
            photo, rendu = (_image(source) if source else None), _image(f)
            if photo is None or rendu is None:
                journal(f"   {lg} {nom} : {'photo du client' if photo is None else 'image de la maquette'} introuvable, vue sautée")
                continue
            sortie.mkdir(parents=True, exist_ok=True)
            fichier = f"{lg}-{nom}.jpg"
            planche(photo, rendu).save(sortie / fichier, quality=88)
            numero = nom.replace("photo-", "")
            liste.append((f"Photo {numero}" + (f" : {noms[nom]}" if nom in noms else ""), fichier, f"{lg}-{nom}"))
        if liste:
            sections.append((lg, liste))
            journal(f"{lg} : {len(liste)} vue(s)")
    if not sections:
        return None
    (sortie / "index.html").write_text(page(dossier_essai.name, sections), encoding="utf-8")
    return sortie / "index.html"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("essai")
    ap.add_argument("logements", nargs="*")
    a = ap.parse_args()
    dossier = ATELYA / "b2" / "semaine" / a.essai
    if not dossier.is_dir():
        print(f"PLANTÉ : essai introuvable : {dossier}")
        return 1
    fait = faire(dossier, ATELYA / "photos-clients", a.logements or [lg for lg in LOGEMENTS if (dossier / lg).is_dir()])
    if fait is None:
        print("PLANTÉ : aucune vue dans cet essai")
        return 1
    print(f"la page : {fait}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
