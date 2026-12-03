r"""LA COLLECTION DE RIDEAUX D'ATELYA : la forme des plis, d'après ce que montrent les photos des clients.

    python outils\bibliotheque\fabriquer_rideaux.py <sortie> [sorte …]
    ..\atelya\blender-5.2.2\blender.exe --background --python outils\bibliotheque\fabriquer_rideaux.py -- <sortie> [sorte …] --apercu

Histoire. Les rideaux de la maquette étaient une feuille ondulée régulière (une tôle). NT, 19/11/2026 : « comment avoir de
beaux rideaux fidèles ? je ne les trouve pas fous ». Du 19 au 29/11/2026 la forme venait d'une simulation de Blender (un tissu
froncé à sa tringle qu'on laisse tomber). Mesuré le 29/11/2026, photo contre film (pc/verification/mesurer_rideaux_film.py) :
les plis du film étaient 2,5 fois plus faibles que ceux des photos. Ce que les photos montrent, et que la bande simulée
n'avait pas :
  - un rideau épais a une TÊTE FRONCÉE : un ruban d'une dizaine de centimètres où le tissu est serré en petits plis ;
  - sous la tête, des plis SERRÉS (7 à 9 cm ; la bande en avait 13) et NETS : des dos ronds tournés vers la pièce, séparés par
    des creux étroits et sombres, qui restent réguliers jusqu'en bas ;
  - un voilage a des plis plus LARGES et doux (10 à 12 cm ; la bande en avait 7,5, d'aspect froissé) ;
  - un rideau ramassé sur le côté a des plis profonds dès la tringle (pas de tête visible).
La simulation ne sait pas tenir cette forme : avec des plis serrés aux creux étroits le tissu s'envole (plis de 50 cm, essai du
29/11/2026), et, mesuré sur l'ancienne collection, elle n'apportait presque rien (même pas et même profondeur du haut en bas).
Depuis le 29/11/2026 la forme est donc CONSTRUITE, par règle, sans simulation : chaque pli a sa largeur et sa profondeur (un
peu inégales), les plis dérivent doucement en descendant (aucun n'est une colonne parfaite), et le tissu n'est jamais étiré
(chaque ligne a la même longueur de tissu). C'est immédiat, toujours pareil, et vérifiable sans Blender ; plus tard, chaque
rideau pourra recevoir le pas de plis mesuré sur SA photo.

Trois sortes (SORTES) : « voilage » (tissu fin, plis larges et doux), « rideau » (tissu épais tiré devant la fenêtre, tête
froncée, plis serrés et nets), « rideau_ouvert » (le même tissu, ramassé sur le côté : plis profonds dès la tringle). Chacune
est une BANDE longue (« tringle » mètres) : la maquette y découpe la largeur qu'il lui faut (moteur/blender/tissus.py).

Sortie : <sortie>/<sorte>.npz : « points » (lignes × colonnes × 3, mètres : x le long de la tringle, y = profondeur des plis
autour de 0, + vers la pièce, z de 0 en bas à HAUTEUR_M en haut), « tissu » (abscisse de chaque colonne sur le tissu À PLAT, en
mètres : pour poser un tissage sans l'étirer). --apercu (dans Blender seulement) : une image <sortie>/<sorte>.png (outil de
travail, pas un juge). Rien n'est téléchargé. La collection rangée dans moteur/modeles/rideaux/ est celle du dépôt.
"""
import math
import sys
from pathlib import Path

import numpy as np

try:
    import bpy
except ImportError:  # hors de Blender : la collection se fabrique quand même (seul l'aperçu a besoin de lui)
    bpy = None

HAUTEUR_M = 2.6
# tringle : largeur de la bande ; ampleur : mètres de tissu par mètre de tringle ; pas : distance entre deux plis ;
# maille : taille d'un carreau (le long du tissu à plat, en hauteur) ;
# tete : hauteur (m) de la TÊTE FRONCÉE (0 : pas de tête, les grands plis partent de la tringle) ;
# creux : forme d'un pli (1 : creux en V ; plus petit : dos plus large et plus rond vers la pièce, creux plus étroit) ;
# derive : de combien les plis se déplacent de côté en descendant (part du pas, tout en bas) ; desordre : ondulation lente de
# tout le tissu, d'avant en arrière, tout en bas (m).
SORTES = {
    "voilage": {"tringle": 4.0, "ampleur": 1.6, "pas": 0.11, "maille": (0.011, 0.04), "tete": 0.07, "creux": 0.85,
                "derive": 0.16, "desordre": 0.006},
    "rideau": {"tringle": 3.2, "ampleur": 2.3, "pas": 0.085, "maille": (0.010, 0.04), "tete": 0.09, "creux": 0.7,
               "derive": 0.12, "desordre": 0.010},
    "rideau_ouvert": {"tringle": 1.6, "ampleur": 3.2, "pas": 0.085, "maille": (0.010, 0.04), "tete": 0.0, "creux": 0.7,
                      "derive": 0.12, "desordre": 0.010},
}
PETITS_PLIS = 3  # dans la tête froncée, chaque pli est serré en autant de petits plis (la même longueur de tissu)
FONDU_TETE = 0.14  # m : sous la tête, les petits plis s'ouvrent en grands plis sur cette hauteur
MAILLE_HAUT = 0.015  # m : hauteur d'un carreau dans la tête et son fondu (plus fin que le reste du tissu)
FIN = 240  # points de calcul par pli, le long de la tringle


def profil(x: np.ndarray, bords: np.ndarray, force: np.ndarray, a: float, creux: float, petits: int = 1) -> np.ndarray:
    """La profondeur du tissu le long de la tringle. `bords` : les creux (un pli entre deux bords), `force` : la profondeur
    relative de chaque pli, `a` : la demi-profondeur d'un pli moyen. Chaque pli est un dos rond vers la pièce (+) entre deux
    creux étroits vers le mur (−a pour tous : les creux sont alignés). `petits` : chaque pli coupé en autant de petits plis
    `petits` fois moins profonds (la tête froncée : la même longueur de tissu, serrée)."""
    k = np.clip(np.searchsorted(bords, x, side="right") - 1, 0, len(bords) - 2)
    largeur = bords[k + 1] - bords[k]
    t = (x - bords[k]) / largeur
    dos = np.abs(np.sin(np.pi * t * petits)) ** creux
    moyen = float(np.mean(np.diff(bords)))
    return (-a + 2 * a * force[k] * (largeur / moyen) * dos) / petits


def longueur(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])


def _lente(rng, n: int, d: np.ndarray) -> np.ndarray:
    """n fonctions lentes de la descente d (0 sous la tête, 1 en bas), nulles en haut, d'ampleur ~1 en bas : (n, lignes)."""
    f = np.zeros((n, len(d)))
    for ondes, poids in ((0.6, 1.0), (1.3, 0.5)):
        phase = rng.uniform(0, 2 * np.pi, (n, 1))
        f += poids * (np.sin(2 * np.pi * ondes * d[None, :] + phase) - np.sin(phase))
    return f / 1.5 * np.sqrt(np.clip(d, 0, 1))[None, :]


def bande(sorte: str, graine: int = 7):
    """La bande de tissu d'une sorte : (points lignes × colonnes × 3, abscisses des colonnes sur le tissu à plat)."""
    r = SORTES[sorte]
    rng = np.random.default_rng(graine)
    n_plis = max(2, int(round(r["tringle"] / r["pas"])))
    largeurs = 1.0 + 0.18 * rng.uniform(-1, 1, n_plis)
    bords = np.concatenate([[0.0], np.cumsum(largeurs)]) * (r["tringle"] / largeurs.sum())
    force = 1.0 + 0.2 * rng.uniform(-1, 1, n_plis)
    fin = np.linspace(0.0, r["tringle"], n_plis * FIN + 1)
    # la demi-profondeur qui donne l'ampleur voulue (mètres de tissu par mètre de tringle)
    bas, haut = 0.0, 1.0
    for _ in range(40):
        a = (bas + haut) / 2
        if longueur(fin, profil(fin, bords, force, a, r["creux"]))[-1] / r["tringle"] < r["ampleur"]:
            bas = a
        else:
            haut = a
    tissu_m = r["ampleur"] * r["tringle"]
    colonnes = int(round(tissu_m / r["maille"][0])) + 1
    s = np.linspace(0.0, 1.0, colonnes)  # la place de chaque colonne sur le tissu (part de sa longueur)
    tete = float(r.get("tete", 0.0))
    fin_du_fin = tete + FONDU_TETE if tete else 0.0
    zs = [HAUTEUR_M]
    while zs[-1] > 1e-6:
        zs.append(max(0.0, zs[-1] - (MAILLE_HAUT if HAUTEUR_M - zs[-1] < fin_du_fin + 0.05 else r["maille"][1])))
    zs = np.array(zs)  # ligne 0 = la tringle
    lignes = len(zs)
    descente = np.clip((HAUTEUR_M - tete - zs) / (HAUTEUR_M - tete), 0.0, 1.0)  # 0 sous la tête, 1 en bas
    # en descendant, chaque creux dérive un peu de côté et chaque pli change un peu de profondeur (jamais une colonne parfaite)
    derive = r["derive"] * r["pas"] * _lente(rng, n_plis + 1, descente)
    derive[0] = derive[-1] = 0.0  # les deux bords de la bande restent droits
    souffle = 1.0 + 0.15 * _lente(rng, n_plis, descente)
    # la tête : les mêmes plis, chacun serré en petits plis
    y_tete = profil(fin, bords, force, a, r["creux"], PETITS_PLIS)
    arc = longueur(fin, y_tete)
    xt, yt = np.interp(s, arc / arc[-1], fin), np.interp(s, arc / arc[-1], y_tete)
    # part des grands plis : 0 dans la tête, 1 sous le fondu
    w = np.clip((HAUTEUR_M - zs - tete) / FONDU_TETE, 0.0, 1.0) if tete else np.ones(lignes)
    w = w * w * (3 - 2 * w)
    # une ondulation lente de tout le tissu, qui grandit vers le bas
    lisse = np.cumsum(rng.normal(0, 1, colonnes))
    lisse = np.convolve(lisse - lisse.mean(), np.ones(25) / 25, mode="same")
    lisse /= max(float(np.abs(lisse).max()), 1e-6)
    P = np.zeros((lignes, colonnes, 3), np.float32)
    for i in range(lignes):
        y_plis = profil(fin, bords + derive[:, i], force * souffle[:, i], a, r["creux"])
        arc = longueur(fin, y_plis)
        xs, ys = np.interp(s, arc / arc[-1], fin), np.interp(s, arc / arc[-1], y_plis)  # même part du tissu : jamais étiré
        P[i, :, 0] = (1 - w[i]) * xt + w[i] * xs
        P[i, :, 1] = (1 - w[i]) * yt + w[i] * ys + r["desordre"] * lisse * descente[i] ** 2
    P[..., 2] = zs[:, None]
    return P, (s * tissu_m).astype(np.float32)


def apercu(points: np.ndarray, sorte: str, chemin: Path) -> None:
    """Une image de la bande, de face un peu en biais (outil de travail ; dans Blender seulement)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lignes, colonnes = points.shape[:2]
    faces = [(i * colonnes + j, i * colonnes + j + 1, (i + 1) * colonnes + j + 1, (i + 1) * colonnes + j)
             for i in range(lignes - 1) for j in range(colonnes - 1)]
    me = bpy.data.meshes.new(sorte)
    me.from_pydata(points.reshape(-1, 3).tolist(), [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(sorte, me)
    scene.collection.objects.link(o)
    largeur = float(points[..., 0].max())
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.location = (largeur / 2 + 1.2, 4.2, 1.5)  # du côté de la pièce (+y)
    cam.rotation_euler = (math.radians(88), 0.0, math.radians(180 - 14))
    cam.data.lens = 32
    scene.camera = cam
    mat = bpy.data.materials.new("tissu")
    mat.diffuse_color = (0.8, 0.78, 0.72, 1.0)
    me.materials.append(mat)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 1400, 800
    scene.render.filepath = str(chemin)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ([] if bpy is not None else sys.argv[1:])
    if not args:
        print(__doc__)
        return
    sortie = Path(args[0]).resolve()  # chemin entier : Blender écrit ses images ailleurs avec un chemin relatif (vu le 19/11/2026)
    sortie.mkdir(parents=True, exist_ok=True)
    voulu = [a for a in args[1:] if not a.startswith("--")] or list(SORTES)
    for sorte in voulu:
        points, s = bande(sorte)
        points[..., 1] -= float(np.median(points[..., 1]))  # la profondeur centrée
        np.savez_compressed(sortie / f"{sorte}.npz", points=points.astype(np.float16), tissu=s.astype(np.float32),
                            hauteur=np.float32(HAUTEUR_M))
        print(f"ATELYA rideau {sorte} : {points.shape[1]} x {points.shape[0]} points, tringle {points[0, :, 0].max():.2f} m, "
              f"profondeur des plis {np.ptp(points[..., 1]):.3f} m, largeur en bas {np.ptp(points[-1, :, 0]):.2f} m", flush=True)
        if "--apercu" in args and bpy is not None:
            apercu(points, sorte, sortie / f"{sorte}.png")


if __name__ == "__main__":
    main()
