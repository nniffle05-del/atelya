"""Les NICHES des fours encastrés (3/12/2026 ; NT : « là où il y a le four, ce n'est pas enfoncé »).

Un four ou un micro-ondes lu sur les photos est posé par moteur/equipements.encastrer DEVANT la façade de son meuble (objet mince
de 3 cm, 2 cm devant les portes) : dans le film il dépassait de la colonne au lieu d'y être logé. Ici (sans bpy, testable) : chaque
four est rattaché au meuble de cuisine qui le porte (même orientation, centre dans sa largeur, juste devant sa façade) ; le
meuble reçoit `niches` (place dans SON repère : x, largeur, bas et haut) et le four `enfonce` (de combien reculer son dessin
pour que sa face soit RECUL_FOUR derrière les portes). Les places du logement ne changent pas (contrôle des collisions
inchangé) : seul le dessin de Blender recule.
"""
import math

PORTEURS = ("colonne_cuisine", "meuble_cuisine_bas")
ENCASTRES = ("four", "micro_ondes")
RECUL_FOUR = 0.025  # la face du four, 2,5 cm derrière la face des portes
AVANT_FACADES = 0.02  # la face des portes est à 2 cm devant le caisson (cuisine.py : 1 mm + 19 mm)
DEVANT_MAX = 0.15
JOUE = 0.019  # les côtés du meuble restent pleins autour de la niche : on ne voit pas le four par le flanc


def rattacher(meubles: list[dict]) -> int:
    """Pose `niches` sur les meubles porteurs et `enfonce` sur les fours ; rend le nombre de fours logés."""
    n = 0
    for f in meubles:
        if f.get("categorie") not in ENCASTRES:
            continue
        lf, pf, hf = (float(v) for v in f["dimensions"])
        meilleur = None
        for c in meubles:
            if c.get("categorie") not in PORTEURS:
                continue
            if abs((float(f.get("face", 0.0)) - float(c.get("face", 0.0)) + 180.0) % 360.0 - 180.0) > 5.0:
                continue
            a = math.radians(float(c.get("face", 0.0)))
            dx, dy = f["position"][0] - c["position"][0], f["position"][1] - c["position"][1]
            x = dx * -math.sin(a) + dy * math.cos(a)
            y = dx * math.cos(a) + dy * math.sin(a)  # vers l'avant du meuble
            L, P, H = (float(v) for v in c["dimensions"])
            if abs(x) > L / 2 or not (P / 2 - 0.05 <= y <= P / 2 + DEVANT_MAX):
                continue
            z0 = float(f.get("altitude", 0.0)) - float(c.get("altitude", 0.0))
            if z0 < 0 or z0 + hf > H + 0.01:
                continue
            if meilleur is None or abs(y - P / 2) < abs(meilleur[1] - meilleur[0]["dimensions"][1] / 2):
                meilleur = (c, y, x, z0)
        if meilleur is None:
            continue
        c, y, x, z0 = meilleur
        L, P = float(c["dimensions"][0]), float(c["dimensions"][1])
        x0, x1 = max(x - lf / 2, -L / 2 + JOUE), min(x + lf / 2, L / 2 - JOUE)
        x, lf = (x0 + x1) / 2, x1 - x0
        c.setdefault("niches", []).append({"x": round(x, 4), "l": round(lf, 4), "z0": round(z0, 4), "z1": round(z0 + hf, 4)})
        f["l_niche"] = round(lf, 4)
        f["enfonce"] = round((y + pf / 2) - (P / 2 + AVANT_FACADES - RECUL_FOUR), 4)
        n += 1
    return n


def bandes(bas: float, haut: float, trous: list[tuple[float, float]], plus_petite: float = 0.06) -> list[tuple[float, float]]:
    """[bas, haut] moins les trous ; les morceaux de moins de `plus_petite` sont laissés (pas de porte de 2 cm)."""
    morceaux = [(bas, haut)]
    for t0, t1 in sorted(trous):
        suite = []
        for a, b in morceaux:
            if t1 <= a or t0 >= b:
                suite.append((a, b))
                continue
            if t0 > a:
                suite.append((a, t0))
            if t1 < b:
                suite.append((t1, b))
        morceaux = suite
    return [(a, b) for a, b in morceaux if b - a >= plus_petite]
