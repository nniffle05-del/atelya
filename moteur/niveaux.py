"""Les NIVEAUX des sols d'après les photos (12/12/2026, NT devant la base d'app-006 : « il y a une sorte d'élévation entre
le fond de la pièce et le séjour […] un petit escalier. Celui-ci n'y est pas »).

Un plan dit rarement qu'une pièce est plus haute que sa voisine ; les photos, elles, montrent les marches. La lecture d'une
photo dit de combien de marches le sol de la pièce qu'elle montre est plus HAUT que celui de la pièce d'à côté (« marches »,
moteur/lecture_photos.py). Ici :
- marches_lues : ce que les photos disent, pièce par pièce ;
- poser_les_niveaux : la hauteur du sol de chaque pièce (Piece.niveau), et les portes et portes-fenêtres d'une pièce
  surélevée, qui partent de SON sol ;
- la maquette suit seule (moteur/geometrie.py : sol à sa hauteur, contremarche, marches ; moteur/habillage.py : plinthes,
  portes, meubles).
Le plafond ne bouge pas. Une seule règle pour tous les logements ; rien n'est réglé pour un logement."""
from __future__ import annotations

from moteur.lecture_photos import MARCHES_MAX  # au-delà, ce n'est plus une pièce surélevée mais un autre étage
BAIE_MIN_M = 1.60  # ce qu'il doit rester de hauteur à une porte-fenêtre dont le bas monte avec le sol
SOUS_LE_PLAFOND_M = 0.05  # le haut d'une ouverture reste à 5 cm au moins sous le plafond


def marches_lues(lecture: dict, releve: dict, logement: dict) -> dict[str, int]:
    """{id de pièce : nombre de marches dont son sol est plus haut que celui de la pièce voisine}, d'après la lecture des
    photos. La pièce d'une photo est celle qu'elle MONTRE (champ « piece » de la fiche des appareils), sinon celle où se
    tient son appareil (comme moteur.photos_lues.sols_lus). Plusieurs photos d'une même pièce : le nombre du milieu."""
    from moteur.camera_photo import camera_depuis_dict
    from moteur.sol_a_plat import piece_de_l_appareil

    ids = {p["id"] for p in logement["pieces"]}
    voix: dict[str, list[int]] = {}
    for nom, d in releve["cameras"].items():
        n = ((lecture["photos"].get(nom) or {}).get("sol") or {}).get("marches")
        if not n:
            continue
        pid = d.get("piece") if d.get("piece") in ids else None
        if pid is None:
            piece, _ = piece_de_l_appareil(camera_depuis_dict(d["camera"]), logement["pieces"])
            if piece is None:
                continue
            pid = piece["id"]
        voix.setdefault(pid, []).append(int(n))
    return {pid: sorted(v)[(len(v) - 1) // 2] for pid, v in voix.items()}


def poser_les_niveaux(logement: dict, marches: dict[str, int], journal=print) -> int:
    """Écrit dans le logement la hauteur du sol des pièces surélevées (« niveau », en mètres : HAUTEUR_DE_MARCHE par
    marche), et fait partir de ce sol les ouvertures qui partaient du niveau 0 : une porte garde sa hauteur (sous le
    plafond), une porte-fenêtre garde son HAUT (mesuré sur les photos ou aligné sur le plafond) tant qu'il lui reste
    BAIE_MIN_M. Rend le nombre de pièces surélevées. Refaire le calcul ne change rien (une ouverture déjà montée ne part
    plus de 0)."""
    from moteur.geometrie import HAUTEUR_DE_MARCHE, calculer_briques, pied_de_l_ouverture
    from moteur.logement import Logement

    hautes = 0
    for p in logement["pieces"]:
        n = min(int(marches.get(p["id"], 0)), MARCHES_MAX)
        if n >= 1:
            p["niveau"] = round(n * HAUTEUR_DE_MARCHE, 3)
            hautes += 1
            journal(f"niveaux : {p['id']} est plus haut de {n} marche(s) d'après les photos : son sol à {p['niveau']:.2f} m")
        else:
            p.pop("niveau", None)
    if not hautes:
        return 0
    modele = Logement.model_validate(logement)
    murs = {m.id: m for m in modele.murs}
    hsp = modele.hauteur_sous_plafond
    for brut, o in zip(logement["ouvertures"], modele.ouvertures):
        if o.allege > 1e-6:
            continue
        pied = pied_de_l_ouverture(murs[o.mur], o, modele)
        if pied <= 0:
            continue
        reste = o.hauteur - pied
        hauteur = reste if o.type != "porte" and reste >= BAIE_MIN_M else min(o.hauteur, hsp - SOUS_LE_PLAFOND_M - pied)
        brut["allege"], brut["hauteur"] = round(pied, 3), round(hauteur, 3)
        brut["source"] = f"{brut.get('source') or ''} ; pied monté de {pied:.2f} m avec le sol de sa pièce (marches)".lstrip(" ;")
        journal(f"niveaux : {o.id} ({o.type}) part du sol haut : de {pied:.2f} à {pied + hauteur:.2f} m")
    briques = calculer_briques(Logement.model_validate(logement))
    for b in briques:
        if b.id.startswith("marche__"):
            xs, ys = [x for x, _ in b.contour], [y for _, y in b.contour]
            journal(f"niveaux : une marche vers {b.element}, dessus à {b.z_haut:.2f} m, "
                    f"{max(xs) - min(xs):.2f} × {max(ys) - min(ys):.2f} m")
    fermes = sum(1 for b in briques if b.id.startswith("contremarche__") and b.id.endswith("_haut"))
    if not any(b.id.startswith("marche__") for b in briques):
        journal(f"niveaux : aucune marche posée ({fermes} bord(s) ouvert(s) fermé(s) par une contremarche)")
    return hautes
