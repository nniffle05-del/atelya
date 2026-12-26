"""Format JSON d'un logement (version 0.1).

Ce module décrit, sous forme de règles, ce qu'un fichier « logement.json »
a le droit de contenir. Toutes les longueurs sont en mètres. Le repère est
vu de dessus : x vers l'est, y vers le nord, origine au coin intérieur
sud-ouest du logement.

Deux niveaux de contrôle :
1. la forme de chaque élément (types, nombres positifs, champs obligatoires),
   vérifiée automatiquement par la bibliothèque pydantic ;
2. la cohérence de l'ensemble (une fenêtre tient dans son mur, les
   identifiants sont uniques, la surface annoncée correspond au contour),
   vérifiée par les fonctions plus bas.
"""

from __future__ import annotations

import json
import math
from enum import Enum
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from moteur.matieres import CARRELAGE_PHOTO, NOMS_SOLS, SUR_MESURE
from moteur.meubles import NOMS_MEUBLES
from moteur.moulures import BAGUETTES, CORNICHES, FORMES, MOTIFS, PLINTHES, ROSACES, profil, se_croise
from moteur.ornements import ORNEMENTS

VERSION_SCHEMA = "logement/0.1"

# Écart toléré entre une surface annoncée et la surface calculée (m²).
TOLERANCE_SURFACE = 0.01

Longueur = Annotated[float, Field(gt=0, description="Longueur en mètres, strictement positive")]
Point = tuple[float, float]


class Statut(str, Enum):
    """D'où vient une information. C'est la base de la traçabilité."""

    MESURE = "mesure"  # lue sur une cote ou prise au mètre
    ESTIME = "estime"  # déduite d'une photo ou d'une hypothèse
    AJOUTE = "ajoute"  # ajoutée pour la décoration, n'existe pas forcément


class Element(BaseModel):
    """Ce que partagent tous les éléments : un identifiant et une provenance."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    statut: Statut
    source: str = Field(min_length=1, description="Ex. « cote_plan », « photo_07 »")
    confiance: float = Field(default=1.0, ge=0, le=1)


class Mur(Element):
    """Un mur, décrit par la ligne qui passe en son milieu (son axe)."""

    debut: Point
    fin: Point
    epaisseur: Longueur
    hauteur: Longueur | None = Field(default=None, description="Si absent : hauteur sous plafond")

    @property
    def longueur(self) -> float:
        return math.dist(self.debut, self.fin)

    @model_validator(mode="after")
    def _debut_different_de_fin(self) -> Mur:
        if self.longueur == 0:
            raise ValueError(f"le mur {self.id} a un début et une fin identiques")
        return self


Couleur = tuple[Annotated[int, Field(ge=0, le=255)], Annotated[int, Field(ge=0, le=255)], Annotated[int, Field(ge=0, le=255)]]


class PanDeRideau(BaseModel):
    """Un pan de rideau épais (19/11/2026) : de quel côté de la fenêtre il pend. « debut » = le bord de la fenêtre le plus
    proche du début de son mur, « fin » = l'autre (comme les gonds d'une porte, SensPorte). Depuis le 22/11/2026, ce que les
    photos en mesurent : sa largeur, la part qui pend devant la baie, et s'il est ramassé sur le côté ou tiré
    (moteur/pans_rideaux.py ; sans mesure : 45 cm, dont 30 devant la baie, ouvert)."""

    model_config = ConfigDict(extra="forbid")

    cote: Literal["debut", "fin"]
    largeur: Annotated[float, Field(gt=0, le=6)] | None = Field(default=None, description="Largeur du pan le long du mur (m), vue sur les photos.")
    recouvre: Annotated[float, Field(ge=0, le=6)] | None = Field(
        default=None, description="Part de la largeur qui pend DEVANT la baie, depuis le bord de la baie du côté du pan (m) ; le "
                                  "reste pend sur le mur, à côté de la fenêtre.")
    etat: Literal["ouvert", "tire"] | None = Field(
        default=None, description="« ouvert » : ramassé sur le côté (plis serrés) ; « tire » : déployé devant la fenêtre (plis larges).")


class Tringle(BaseModel):
    """La tringle d'une fenêtre habillée, vue sur les photos (23/11/2026) : sa hauteur au-dessus du sol et sa couleur. Sans
    mesure (champ absent) : 12 cm sous le plafond, métal sombre (moteur/pans_rideaux.py, moteur/blender/rideaux.py)."""

    model_config = ConfigDict(extra="forbid")

    hauteur: Annotated[float, Field(gt=0.5, le=6)] | None = Field(default=None, description="Hauteur de l'axe de la tringle au-dessus du sol (m).")
    couleur: Couleur | None = Field(default=None, description="Couleur de la tringle (sRGB), à côté d'un mur blanc bien exposé.")


class Rideaux(BaseModel):
    """Ce qui habille une fenêtre côté intérieur (B4, 09/11/2026) : un voilage (tissu fin qui laisse passer la lumière, tiré
    devant la vitre) et/ou des rideaux épais (deux pans ouverts sur les côtés, ou les pans de `pans`). Couleur sRGB vue sur
    photo ; None = absent."""

    model_config = ConfigDict(extra="forbid")

    voilage: Couleur | None = None
    rideaux: Couleur | None = None
    pans: Annotated[list[PanDeRideau], Field(min_length=1, max_length=2)] | None = Field(
        default=None, description="Les pans de rideaux épais vus sur les photos : un seul (et de quel côté) ou deux. Sans ce "
                                  "champ : deux pans, un de chaque côté (la supposition d'avant le 19/11/2026).")
    tringle: Tringle | None = Field(default=None, description="La tringle vue sur les photos : hauteur, couleur. Sans ce champ : "
                                                               "12 cm sous le plafond, métal sombre.")
    ecart: Annotated[float, Field(gt=0, le=0.5)] | None = Field(
        default=None, description="Distance au mur de la nappe du voilage (m) ; les rideaux pendent 6 cm plus loin. Par défaut 10 cm. "
                                  "Réglée par moteur/collisions.py pour passer DEVANT un radiateur.")
    bas: Annotated[float, Field(ge=0)] | None = Field(
        default=None, description="Hauteur du bas du tissu (m). Par défaut au ras du sol. Réglée par moteur/collisions.py quand "
                                  "le rideau s'arrête au-dessus de ce qui est bâti sous la fenêtre.")
    debord_debut: Annotated[float, Field(ge=0, le=0.15)] | None = Field(
        default=None, description="Ce dont le voilage dépasse le bord de la baie du côté du DÉBUT du mur (m). Par défaut 15 cm. "
                                  "Réduit par moteur/collisions.py quand un objet fixe (placard bâti) occupe ce bout.")
    debord_fin: Annotated[float, Field(ge=0, le=0.15)] | None = Field(
        default=None, description="Pareil du côté de la FIN du mur.")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class SensPorte(BaseModel):
    """Comment s'ouvre une porte (10/11/2026, écran de vérification malléable) : le bord où sont les GONDS (« debut » = le bord
    le plus proche du début du mur) et le côté du mur vers lequel le battant s'OUVRE (« gauche » / « droite » en regardant du
    début vers la fin du mur). Sans lui : gonds au début, battant au milieu du mur (comme avant)."""

    model_config = ConfigDict(extra="forbid")

    charniere: Literal["debut", "fin"] = "debut"
    ouvre_vers: Literal["gauche", "droite"] = "gauche"


Part = Annotated[float, Field(ge=0, le=1)]


class Vantail(BaseModel):
    """Un vantail d'une fenêtre (20/11/2026) : où est sa VITRE dans la largeur de la baie, et ses petits bois. Tout est en
    PARTS de la baie (0 à 1) : en largeur depuis le bord de la baie le plus proche du début du mur, en hauteur depuis son bas."""

    model_config = ConfigDict(extra="forbid")

    debut: Part = Field(description="Où commence sa vitre (part de la largeur de la baie)")
    fin: Part = Field(description="Où finit sa vitre")
    montants: list[tuple[Part, Part]] = Field(default_factory=list, description="Petits bois debout : (début, fin) en parts de la largeur")
    traverses: list[tuple[Part, Part]] = Field(default_factory=list, description="Petits bois couchés : (bas, haut) en parts de la hauteur")

    @model_validator(mode="after")
    def _dans_l_ordre(self) -> "Vantail":
        if not self.debut < self.fin:
            raise ValueError("un vantail finit après son début")
        return self


class MotifFerronnerie(BaseModel):
    """Le MOTIF d'une ferronnerie RECOPIÉ des photos du client (moteur/ferronnerie.py, 20/11/2026) : un module (un barreau et
    ses volutes) qui se répète le long du garde-corps. En parts : il vaut pour une fenêtre de n'importe quelle taille.
    Vu de la PIÈCE (comme sur la photo) : x de gauche à droite, y de bas en haut."""

    model_config = ConfigDict(extra="forbid")

    pas: float = Field(gt=0.03, le=3.0, description="Largeur du module, en parts de la hauteur du motif")
    contours: Annotated[list[Annotated[list[tuple[Part, Part]], Field(min_length=3)]], Field(min_length=1, max_length=400)] = Field(
        description="Contours fermés du fer, pleins et trous mêlés (un point est dans le fer s'il est dans un nombre impair de "
                    "contours) : (x en parts de la largeur du module, y en parts de sa hauteur)")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class GardeCorpsFenetre(BaseModel):
    """Le garde-corps posé DEHORS devant une fenêtre dont le bas est à moins d'un mètre du sol (20/11/2026)."""

    model_config = ConfigDict(extra="forbid")

    bas: Part = Field(default=0.0, description="Son pied (part de la hauteur de la baie)")
    haut: Part = Field(description="Le dessus de sa main courante (part de la hauteur de la baie)")
    genre: Literal["fer_forge", "barreaudage", "verre", "lisses"] = "barreaudage"
    motif: MotifFerronnerie | None = Field(default=None, description="Sa ferronnerie recopiée des photos ; sans elle : des "
                                           "barreaux droits")


class DessinFenetre(BaseModel):
    """Le DESSIN d'une fenêtre lu sur les photos du client (F2 pièce 3, 20/11/2026 ; moteur/dessin_fenetres.py) : ses vantaux,
    ses petits bois, la largeur vraie de son cadre, la partie pleine sous ses vitres, son garde-corps. En PARTS de la baie, pas
    en mètres : la fenêtre de la maquette peut être décalée ou d'une autre taille que la vraie, son dessin reste juste.
    Sans ce champ : le cadre par défaut (moteur.habillage._fenetre). Même provenance que Plinthes."""

    model_config = ConfigDict(extra="forbid")

    vantaux: Annotated[list[Vantail], Field(min_length=1, max_length=8)] = Field(description="Du début vers la fin du mur")
    vitrage_bas: Part = Field(description="Où commencent les vitres (part de la hauteur de la baie, depuis son bas)")
    vitrage_haut: Part = Field(description="Où finissent les vitres")
    soubassement: Part = Field(default=0.0, description="Partie PLEINE au bas de la baie, sous la menuiserie (allège basse, "
                               "marche) : part de la hauteur de la baie")
    garde_corps: GardeCorpsFenetre | None = None
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)

    @model_validator(mode="after")
    def _coherent(self) -> "DessinFenetre":
        if not self.soubassement <= self.vitrage_bas < self.vitrage_haut:
            raise ValueError("dessin de fenêtre : il faut soubassement ≤ vitrage_bas < vitrage_haut")
        for a, b in zip(self.vantaux, self.vantaux[1:]):
            if b.debut < a.fin:
                raise ValueError("dessin de fenêtre : deux vantaux se recouvrent")
        return self


class PanneauPorte(BaseModel):
    """Un PANNEAU d'un battant de porte (26/12/2026) : sa place et ce qu'il est. En PARTS du battant (0 à 1) : en largeur depuis
    le bord des GONDS vers celui de la poignée, en hauteur depuis le bas. Compté depuis les gonds, le dessin suit le battant
    quand quelqu'un change le côté des gonds, comme une vraie porte."""

    model_config = ConfigDict(extra="forbid")

    debut: Part = Field(description="Son bord du côté des gonds")
    fin: Part = Field(description="Son bord du côté de la poignée")
    bas: Part
    haut: Part
    genre: Literal["creux", "plate_bande", "grand_cadre", "baguette", "vitre", "vitre_depolie"] = Field(
        description="« creux » (panneau plat en retrait), « plate_bande » (en retrait, au centre bombé), « grand_cadre » (moulure "
                    "ancienne qui dépasse du battant), « baguette » (moulure rapportée sur une porte plate), ou une vitre")
    montants: list[tuple[Part, Part]] = Field(default_factory=list, description="Petits bois debout d'une vitre : (début, fin)")
    traverses: list[tuple[Part, Part]] = Field(default_factory=list, description="Petits bois couchés d'une vitre : (bas, haut)")
    cintre: Part = Field(default=0.0, description="Haut arrondi : la montée de l'arc, en part de la hauteur du battant (0 : droit)")
    moulure: Annotated[float, Field(gt=0, le=0.25)] | None = Field(
        default=None, description="Largeur de sa moulure vue de face, en part de la largeur du battant (absente : celle de son genre)")

    @model_validator(mode="after")
    def _dans_l_ordre(self) -> "PanneauPorte":
        if not (self.debut < self.fin and self.bas < self.haut):
            raise ValueError("un panneau de porte finit après son début, et son haut est au-dessus de son bas")
        if self.cintre > self.haut - self.bas:
            raise ValueError("l'arc d'un panneau de porte est plus haut que le panneau")
        return self


class PoigneePorte(BaseModel):
    """La poignée d'une porte (26/12/2026) : une sorte parmi quelques modèles, sa couleur, sa hauteur."""

    model_config = ConfigDict(extra="forbid")

    genre: Literal["bequille", "bequille_plaque", "bouton_rond", "bouton_ovale", "barre", "cuvette", "aucune"] = "bequille"
    couleur: Literal["metal", "laiton", "noir", "blanc", "bronze"] = "metal"
    hauteur: Part | None = Field(default=None, description="Son axe, en part de la hauteur du battant (absente : 1 m du sol)")


class EncadrementPorte(BaseModel):
    """L'encadrement posé autour d'une porte, sur les deux faces du mur (26/12/2026)."""

    model_config = ConfigDict(extra="forbid")

    genre: Literal["aucun", "plat", "moulure"] = "plat"
    largeur: Annotated[float, Field(gt=0, le=0.5)] | None = Field(
        default=None, description="Sa largeur vue de face, en part de la largeur d'un battant (absente : 6,5 cm)")
    couleur: Couleur | None = Field(default=None, description="Sa couleur (absente : le blanc des menuiseries)")


class ImpostePorte(BaseModel):
    """La partie vitrée au-dessus d'une porte, dans la même ouverture (26/12/2026)."""

    model_config = ConfigDict(extra="forbid")

    bas: Part = Field(description="Son bas, en part de la hauteur de l'ouverture")
    montants: list[tuple[Part, Part]] = Field(default_factory=list, description="Petits bois debout : (début, fin), du début vers "
                                              "la fin du mur, en parts de la largeur de l'ouverture")


class DessinPorte(BaseModel):
    """Le DESSIN d'une porte lu sur les photos du client (26/12/2026 ; décision de NT : « Atelya dessine chaque porte d'après la
    photo », moteur/dessin_portes.py) : ses panneaux, ses vitres, sa couleur, sa poignée, son encadrement. En PARTS du battant,
    pas en mètres : la porte du logement garde sa place, sa taille et son sens. Sans ce champ : la porte d'avant, plate
    (moteur.habillage._porte). Même provenance que Plinthes : « ajoute » (supposé : le style des autres portes du logement),
    « estime » (vu sur une photo), « mesure » (dit par une personne, jamais remplacé)."""

    model_config = ConfigDict(extra="forbid")

    battants: Literal[0, 1, 2] = Field(default=1, description="Aucun : un passage sans porte (les photos ne montrent ni battant ni "
                                       "charnière) ; deux : deux battants égaux, le second en miroir du premier")
    panneaux: Annotated[list[PanneauPorte], Field(max_length=24)] = Field(default_factory=list, description="Ceux d'UN battant ; aucun : porte plate")
    rainures_debout: Annotated[list[Part], Field(max_length=30)] = Field(
        default_factory=list, description="Fines rainures du haut en bas du battant : leur place, des gonds vers la poignée (une porte plate seulement)")
    rainures_couchees: Annotated[list[Part], Field(max_length=30)] = Field(
        default_factory=list, description="Fines rainures en travers du battant : leur hauteur (une porte plate seulement)")
    couleur: Couleur | None = Field(default=None, description="La couleur du battant (absente : le blanc cassé des portes)")
    couleur_autre_face: Couleur | None = Field(default=None, description="Celle de la face vue de la DROITE du mur, si elle est différente")
    matiere: Literal["peinture", "bois"] = "peinture"
    finition: Literal["mate", "satinee", "laquee"] = "satinee"
    poignee: PoigneePorte = Field(default_factory=PoigneePorte)
    serrures: Annotated[list[Part], Field(max_length=4)] = Field(
        default_factory=list, description="Rosettes de clé, de verrou ou de condamnation, à l'aplomb de la poignée : leur hauteur")
    judas: Part | None = Field(default=None, description="L'œil d'une porte d'entrée : sa hauteur, au milieu du battant")
    encadrement: EncadrementPorte = Field(default_factory=EncadrementPorte)
    imposte: ImpostePorte | None = None
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)

    @model_validator(mode="after")
    def _coherent(self) -> "DessinPorte":
        for i, a in enumerate(self.panneaux):
            for b in self.panneaux[i + 1:]:
                if min(a.fin, b.fin) - max(a.debut, b.debut) > 1e-6 and min(a.haut, b.haut) - max(a.bas, b.bas) > 1e-6:
                    raise ValueError("dessin de porte : deux panneaux se recouvrent")
        if bool(self.panneaux) + bool(self.rainures_debout) + bool(self.rainures_couchees) > 1:
            raise ValueError("dessin de porte : des panneaux, ou des rainures debout, ou des rainures couchées, pas ensemble")
        return self


class Ouverture(Element):
    """Une porte, une porte-fenêtre ou une fenêtre percée dans un mur."""

    type: Literal["porte", "porte_fenetre", "fenetre"]
    mur: str = Field(description="Identifiant du mur qui porte l'ouverture")
    position: Annotated[float, Field(ge=0)] = Field(
        description="Distance le long du mur, depuis son début jusqu'au premier bord de l'ouverture"
    )
    largeur: Longueur
    hauteur: Longueur
    allege: Annotated[float, Field(ge=0)] = Field(
        default=0, description="Hauteur entre le sol et le bas de l'ouverture"
    )
    rideaux: Rideaux | None = Field(default=None, description="Voilage et rideaux côté intérieur (fenêtres seulement)")
    sens: SensPorte | None = Field(default=None, description="Gonds et côté d'ouverture (portes) ; sinon, réglage par défaut")
    dessin: DessinFenetre | None = Field(default=None, description="Vantaux, petits bois, cadre et garde-corps lus sur les "
                                         "photos (fenêtres seulement) ; sinon, le cadre par défaut")
    dessin_porte: DessinPorte | None = Field(default=None, description="Panneaux, vitres, couleur, poignée et encadrement lus sur "
                                             "les photos (portes seulement) ; sinon, la porte plate par défaut")
    ouverte: bool = Field(default=False, description="Fenêtre ou porte-fenêtre que les photos montrent OUVERTE (7/12/2026) : ses "
                          "battants sont construits ouverts vers la pièce, à angle droit (moteur/habillage.py), si son dessin "
                          "est connu et s'il a un ou deux vantaux.")


class PassePlat(Element):
    """Un TROU dans un mur, sans menuiserie ni vitre (16/11/2026) : le passe-plat entre une cuisine et un séjour, une baie
    libre à mi-hauteur. Le plan ne le dessine presque jamais (NT, 15/11/2026 : « le plan ne veut pas tout dire ») : il est lu
    sur les photos (moteur/equipements.py). Ce n'est PAS une ouverture : on n'y passe pas, il n'a ni cadre ni vitre, il ne
    donne pas dehors ; le mur reste un mur pour tout le reste d'Atelya (place des photos, trajet de la caméra)."""

    mur: str = Field(description="Identifiant du mur percé")
    position: Annotated[float, Field(ge=0)] = Field(description="Distance le long du mur, de son début au premier bord du trou")
    largeur: Longueur
    hauteur: Longueur
    allege: Annotated[float, Field(ge=0)] = Field(default=1.0, description="Hauteur entre le sol et le bas du trou")


# LES MOULURES (26/12/2026, décision de NT : « dessine les moulures d'après les photos », et « tout type de moulures, peu importe le
# cas ») : un profil vu en coupe, un chemin, un motif qui se répète (moteur/moulures.py). Les noms sont ceux de ce module.
class MotifMoulure(BaseModel):
    """Ce qui se répète le long d'une moulure : un motif courant (`genre`) ; le DESSIN d'un pas d'après la photo, en lignes de chiffres du haut vers le bas (0 : au nu de
    la moulure, 9 : tout son relief) ; ou son relief RELEVÉ sur les photos (moteur/relief_frise.py), pareil mais plus fin : deux chiffres (0 à f) par point."""

    model_config = ConfigDict(extra="forbid")

    genre: Literal[tuple(MOTIFS)] | None = None
    dessin: Annotated[list[Annotated[str, Field(pattern=r"^[0-9]{2,48}$")]], Field(max_length=32)] = Field(default_factory=list)
    releve: Annotated[list[Annotated[str, Field(pattern=r"^([0-9a-f]{2}){2,200}$")]], Field(max_length=64)] = Field(default_factory=list)
    pas: Longueur | None = Field(default=None, description="De l'un au suivant, en mètres (absent : ordinaire pour cette largeur)")
    relief: Longueur | None = Field(default=None, description="De combien il dépasse de la moulure, en mètres (absent : ordinaire)")

    @model_validator(mode="after")
    def _coherent(self) -> "MotifMoulure":
        if (self.genre is not None) + bool(self.dessin) + bool(self.releve) != 1:
            raise ValueError("motif de moulure : un genre, un dessin ou un relevé")
        lignes = self.dessin or self.releve
        if lignes and (len(lignes) < 2 or len({len(ligne) for ligne in lignes}) > 1):
            raise ValueError("motif de moulure : au moins deux lignes de chiffres, toutes de la même longueur")
        return self


class TraitMoulure(BaseModel):
    """Un trait d'un profil : sa forme, de combien il avance le long du mur (négatif : il redescend, comme le dedans d'une baguette qui pend du
    plafond) et de combien il s'en écarte (négatif : il y revient), dans l'unité que l'on veut (la taille vraie est celle du profil)."""

    model_config = ConfigDict(extra="forbid")

    forme: Literal[FORMES]
    long: float
    avance: float = 0.0
    motif: MotifMoulure | None = None


class ProfilMoulure(BaseModel):
    """La forme d'une moulure vue en coupe : une famille courante, ou ses traits lus sur la photo ; une corniche se dit du mur (en bas)
    au plafond, une plinthe du mur (en haut) au sol, une baguette d'un bord à l'autre."""

    model_config = ConfigDict(extra="forbid")

    famille: Literal[tuple({**CORNICHES, **PLINTHES, **BAGUETTES})] | None = None
    traits: Annotated[list[TraitMoulure], Field(max_length=48)] = Field(default_factory=list)
    hauteur: Longueur = Field(description="Sur le mur, en mètres (d'un cadre au plafond : sa largeur)")
    avancee: Longueur = Field(description="De combien elle s'écarte du mur au plus, en mètres")
    motif: MotifMoulure | None = Field(default=None, description="Le motif d'une famille : posé sur sa partie la plus large")

    @model_validator(mode="after")
    def _coherent(self) -> "ProfilMoulure":
        if (self.famille is None) == (not self.traits):
            raise ValueError("profil de moulure : une famille, ou des traits")
        if self.traits and (sum(t.long for t in self.traits) <= 0 or self.motif is not None):
            raise ValueError("profil de moulure : des traits qui avancent le long du mur, chacun portant son motif")
        if any(t.long < 0 for t in self.traits) and se_croise(self.points()):
            raise ValueError("profil de moulure : ses traits se croisent (un trait redescend trop loin)")
        return self

    def points(self) -> list[tuple[float, float]]:
        """Le profil de ces traits, en mètres : (le long du mur, écart au mur)."""
        return profil([(t.forme, t.long, t.avance) for t in self.traits], self.hauteur, self.avancee)[0]


def finit_au_bout(p: ProfilMoulure | None) -> ProfilMoulure | None:
    """Une corniche finit au plafond, une plinthe au sol : rien de son profil ne passe au travers."""
    if p is not None and any(t.long < 0 for t in p.traits):
        places = [x for x, _ in p.points()]
        if max(places) > places[-1] + 1e-4:
            raise ValueError("profil de moulure : son dernier trait doit finir au plafond (une plinthe : au sol), rien ne passe au travers")
    return p


class _Moulure(BaseModel):
    """Ce que partagent les moulures posées sur les murs et au plafond : leur couleur (absente : celle du mur ou du plafond qui les porte)
    et leur provenance, avec les mots de Plinthes. `de` et `a` : le bout de mur concerné, deux points du contour de la pièce (absents : tous
    ses murs). Les hauteurs se comptent depuis le sol de la pièce."""

    model_config = ConfigDict(extra="forbid")

    couleur: Couleur | None = None
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class Cimaise(_Moulure):
    """Une moulure couchée le long des murs : cimaise, haut de soubassement, frise."""

    sorte: Literal["cimaise"]
    profil: ProfilMoulure
    bas: Annotated[float, Field(ge=0, description="La hauteur de son bord du bas")]
    de: Point | None = None
    a: Point | None = None


class Cadres(_Moulure):
    """Des cadres de moulures sur les murs, répartis également entre leurs bouts : chacun large de `largeur` à peu près, ou au rythme de
    `largeurs` (« étroit, large, étroit » : 0.5, 1.2, 0.5)."""

    sorte: Literal["cadres"]
    profil: ProfilMoulure
    bas: Annotated[float, Field(ge=0)]
    haut: Longueur
    largeur: Longueur = 0.9
    largeurs: Annotated[list[Longueur], Field(max_length=12)] = Field(default_factory=list)
    ecart: Longueur = Field(default=0.12, description="Entre deux cadres")
    marge: Longueur = Field(default=0.12, description="Entre un cadre et le bout du mur, une porte ou une fenêtre")
    coins: Literal["droits", "rentrants", "creux", "arrondis"] = "droits"
    taille_des_coins: Longueur = 0.08
    de: Point | None = None
    a: Point | None = None


class Lambris(_Moulure):
    """Un bas de mur en lames de bois debout."""

    sorte: Literal["lambris"]
    bas: Annotated[float, Field(ge=0)] = 0.0
    haut: Longueur = 1.0
    pas: Longueur = Field(default=0.10, description="La largeur d'une lame")
    epaisseur: Longueur = 0.012
    de: Point | None = None
    a: Point | None = None


class CadrePlafond(_Moulure):
    """Un cadre de moulure au plafond, à `retrait` des murs."""

    sorte: Literal["cadre_plafond"]
    profil: ProfilMoulure
    retrait: Longueur = 0.35
    coins: Literal["droits", "rentrants", "creux", "arrondis"] = "droits"
    taille_des_coins: Longueur = 0.15


class Caissons(_Moulure):
    """Un plafond à caissons : des poutres croisées, la moulure faisant le tour de chaque case."""

    sorte: Literal["caissons"]
    profil: ProfilMoulure
    colonnes: Annotated[int, Field(ge=1, le=12)] = 3
    rangs: Annotated[int, Field(ge=1, le=12)] = 3
    poutre: Longueur = Field(default=0.14, description="La largeur d'une poutre vue d'en dessous")


class RangRosace(BaseModel):
    """Un rang d'une rosace, du bord vers le centre : un trait de profil tourné autour du centre, et son motif."""

    model_config = ConfigDict(extra="forbid")

    largeur: Longueur = Field(description="Sa part du rayon (dans l'unité que l'on veut)")
    forme: Literal[FORMES] = "droit"
    monte: float = Field(default=0.0, description="De combien il s'éloigne du plafond (négatif : il s'en rapproche)")
    motif: MotifMoulure | None = None
    nombre: Annotated[int, Field(ge=3, le=120)] | None = Field(default=None, description="Combien de motifs sur le tour")


class ReleveRosace(BaseModel):
    """Le relief d'une rosace PRIS SUR LES PHOTOS (moteur/relief_photo.py), son modèle n'étant dans aucune liste : de combien le plâtre descend sous le plafond, point
    par point. Des lignes également espacées du centre au bord ; chacune fait le tour d'UNE répétition du dessin, deux chiffres (0 à f) par point : 00 au plafond, ff
    toute l'épaisseur. Une ligne près du centre a moins de points."""

    model_config = ConfigDict(extra="forbid")

    lignes: Annotated[list[Annotated[str, Field(pattern=r"^([0-9a-f]{2}){1,2000}$")]], Field(min_length=4, max_length=250)]
    nombre: Annotated[int, Field(ge=1, le=120)] = Field(default=1, description="Combien de fois le dessin se répète sur le tour (1 : jamais)")
    tourne: float = Field(default=0.0, description="Degrés : l'angle du premier point de chaque ligne, depuis l'axe x du plan")


class Rosace(_Moulure):
    """Une rosace de plâtre au plafond ; sans `centre` : autour du luminaire de la pièce, ou au milieu."""

    sorte: Literal["rosace"]
    famille: Literal[tuple(ROSACES)] | None = None
    rangs: Annotated[list[RangRosace], Field(max_length=16)] = Field(default_factory=list)
    releve: ReleveRosace | None = None
    diametre: Longueur
    epaisseur: Longueur = 0.05
    centre: Point | None = None
    second_diametre: Longueur | None = Field(default=None, description="D'une rosace ovale : l'autre diamètre, le long de y")
    festons: Annotated[int, Field(ge=0, le=48)] = Field(default=0, description="Le nombre de lobes de son bord (0 : un cercle)")

    @model_validator(mode="after")
    def _coherent(self) -> "Rosace":
        if (self.famille is not None) + bool(self.rangs) + (self.releve is not None) != 1:
            raise ValueError("rosace : une famille, des rangs, ou un relevé")
        return self


class Encadrement(_Moulure):
    """Une moulure autour des fenêtres et des portes-fenêtres (celle d'une porte est dans son dessin : DessinPorte.encadrement)."""

    sorte: Literal["encadrement"]
    profil: ProfilMoulure = Field(description="Du dehors vers la fenêtre ; sa « hauteur » est la largeur de l'encadrement")
    bas: Literal["sol", "appui", "tour"] = Field(default="appui", description="Où s'arrêtent ses montants : au sol, à l'appui, ou les quatre côtés")
    ouvertures: list[str] = Field(default_factory=list, description="Les fenêtres concernées (aucune : toutes celles de la pièce)")


class Pilastre(_Moulure):
    """Des montants plats en relief sur les murs, du sol à la corniche."""

    sorte: Literal["pilastre"]
    places: Annotated[list[Point], Field(min_length=1, max_length=24)] = Field(description="Le milieu de chacun, au pied du mur (points du plan)")
    largeur: Longueur = 0.20
    avancee: Longueur = 0.03
    haut: Longueur | None = Field(default=None, description="Absent : jusqu'au plafond")
    socle: Annotated[float, Field(ge=0, le=1.2)] = Field(default=0.18, description="La hauteur de son pied (0 : aucun)")
    chapiteau: Annotated[float, Field(ge=0, le=0.8)] = Field(default=0.14, description="La hauteur de sa tête (0 : aucune)")
    cannelures: Annotated[int, Field(ge=0, le=12)] = Field(default=0, description="Le nombre de creux debout sur sa face")


class Ornement(_Moulure):
    """Une pièce de staff posée seule (moteur/ornements.py) : son nom, ou son dessin en lignes de chiffres comme un motif."""

    sorte: Literal["ornement"]
    genre: Literal[tuple(ORNEMENTS)] | None = None
    dessin: Annotated[list[Annotated[str, Field(pattern=r"^[0-9]{2,96}$")]], Field(max_length=96)] = Field(default_factory=list)
    sur: Literal["mur", "plafond"]
    places: Annotated[list[Point], Field(max_length=24)] = Field(default_factory=list, description="Au mur : le milieu de chacun, au pied du mur ; au "
                                                                 "plafond : leurs centres ; un feuillage d'angle sans place : un dans chaque angle")
    bas: Annotated[float, Field(ge=0)] = Field(default=2.0, description="Au mur : la hauteur de son bord du bas")
    retrait: Longueur = Field(default=0.12, description="D'un feuillage d'angle : à combien des murs, ou de la corniche s'il y en a une")
    largeur: Longueur
    hauteur: Longueur | None = Field(default=None, description="Absente : la forme ordinaire de son genre")
    relief: Longueur | None = None

    @model_validator(mode="after")
    def _coherent(self) -> "Ornement":
        if (self.genre is None) == (not self.dessin):
            raise ValueError("ornement : un genre, ou un dessin")
        if self.dessin and (len(self.dessin) < 2 or len({len(ligne) for ligne in self.dessin}) > 1):
            raise ValueError("ornement : au moins deux lignes de chiffres, toutes de la même longueur")
        if not self.places and not (self.sur == "plafond" and self.genre == "feuillage_d_angle"):
            raise ValueError("ornement : ses places")
        return self


MoulurePosee = Annotated[Union[Cimaise, Cadres, Lambris, CadrePlafond, Caissons, Rosace, Encadrement, Pilastre, Ornement], Field(discriminator="sorte")]


class Plinthes(BaseModel):
    """Les plinthes d'une pièce (B2, 08/11/2026) : décidées pièce par pièce, pas une règle fixe pour tout le logement.

    Le plan n'en dit rien, d'où la provenance, avec les mêmes mots que le reste du format :
    - « ajoute » : supposé par la règle par défaut d'Atelya, personne ne l'a vu (source « regle_par_defaut ») ;
    - « estime » : vu par Atelya sur une photo du client (source « photo_07 », par exemple) ;
    - « mesure » : choisi ou confirmé par une personne à l'écran de vérification (source « verification »).
    """

    model_config = ConfigDict(extra="forbid")

    choix: Literal["bois", "carrelage", "aucune"]
    profil: Annotated[ProfilMoulure | None, AfterValidator(finit_au_bout)] = Field(default=None, description="Leur forme, lue sur la photo ; absente : une planche plate")
    couleur: Couleur | None = Field(default=None, description="La couleur d'une plinthe peinte (absente : le blanc des menuiseries)")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class PortesPlacard(BaseModel):
    """Les portes d'un placard (B2-2, 08/11/2026) : décidées pièce par pièce, comme les plinthes.

    « battantes » (des portes qui s'ouvrent comme une armoire), « coulissantes » (des panneaux qui glissent sur un rail) ou
    « aucune » (placard ouvert, une simple niche). Même provenance que Plinthes : « ajoute » (règle par défaut), « estime »
    (vu sur une photo), « mesure » (choisi à l'écran de vérification).
    """

    model_config = ConfigDict(extra="forbid")

    choix: Literal["battantes", "coulissantes", "aucune"]
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class Parquet(BaseModel):
    """Un parquet à lames droites fait SUR MESURE d'après les photos du client (18/11/2026) : ce qu'Atelya a mesuré sur les
    photos (moteur/parquet_photo.py) et qu'il dessine à la construction (moteur/parquet_sur_mesure.py).

    « supposes » liste les valeurs qui n'ont PAS pu être mesurées (sol trop peu vu) et sont donc des suppositions."""

    model_config = ConfigDict(extra="forbid")

    pose: Literal["lames", "point_de_hongrie"] = "lames"
    angle: Annotated[float, Field(ge=30, le=60)] | None = Field(
        default=None, description="Point de Hongrie : angle de coupe des lames (degrés), entre la lame et le rang de chevrons")
    largeur: Annotated[float, Field(ge=0.04, le=0.35)] = Field(description="Largeur d'une lame (m)")
    longueur: Annotated[float, Field(ge=0.25, le=2.5)] = Field(description="Longueur moyenne des lames (m) ; elles vont de la "
                                                                 "moitié à une fois et demie cette longueur")
    nuance: Annotated[float, Field(ge=0, le=0.25)] = Field(description="De combien la clarté change d'une lame à l'autre "
                                                           "(0,10 = des lames 10 % plus claires ou plus foncées que la moyenne)")
    chaleur: Annotated[float, Field(ge=0, le=0.12)] = Field(description="De combien la couleur change d'une lame à l'autre "
                                                            "(plus rousse ou plus grise)")
    joint_mm: Annotated[float, Field(ge=0, le=3.0)] = Field(description="Force du joint entre deux lames, en millimètres de "
                                                            "noir (0 = joint invisible, 2 = joint très marqué d'un vieux parquet)")
    bois: str = Field(default="chene_clair", min_length=1, description="La photo de bois de la bibliothèque dont les lames sont tirées")
    supposes: list[Literal["largeur", "longueur", "nuance", "chaleur", "joint_mm", "angle"]] = Field(default_factory=list)


class Sol(BaseModel):
    """Le revêtement du sol d'une pièce (B2-3, 08/11/2026) : une matière du catalogue (moteur/matieres.py), ou un parquet
    fait sur mesure d'après les photos (matière « parquet_sur_mesure », décrit par le champ « parquet »).

    Même provenance que Plinthes : « ajoute » (règle par défaut), « estime » (vu sur une photo), « mesure » (choisi à
    l'écran de vérification).
    """

    model_config = ConfigDict(extra="forbid")

    matiere: Literal[*NOMS_SOLS, SUR_MESURE, CARRELAGE_PHOTO]
    parquet: Parquet | None = Field(default=None, description="Le parquet sur mesure (obligatoire si la matière est "
                                    "« parquet_sur_mesure », ignoré sinon)")
    motif: dict | None = Field(default=None, description="Le carrelage recopié de la photo (obligatoire si la matière est "
                               "« carrelage_photo ») : la pose, ses pas, la palette de chaque forme de carreau, les joints "
                               "(moteur/motif_photo.fiche)")
    teinte: tuple[Annotated[float, Field(ge=0.02, le=4.0)], Annotated[float, Field(ge=0.02, le=4.0)],
                  Annotated[float, Field(ge=0.02, le=4.0)]] | None = Field(
        default=None, description="Correction de couleur (rouge, vert, bleu) qui rapproche la matière de la photo du client")
    couleur_photo: tuple[Annotated[float, Field(ge=0, le=1)], Annotated[float, Field(ge=0, le=1)],
                         Annotated[float, Field(ge=0, le=1)]] | None = Field(
        default=None, description="Part de lumière (rouge, vert, bleu) que renvoie ce sol sur la photo du client, un mur blanc de la "
        "même photo servant d'étalon (moteur/teinte_photo.py) : la cible du réglage de la teinte au rendu (moteur/blender/regler_teintes.py)")
    echelle: Annotated[float, Field(ge=0.3, le=3.0)] | None = Field(
        default=None, description="Taille du motif par rapport à la matière du catalogue (1,13 = chevrons 13 % plus grands)")
    sens: Annotated[float, Field(ge=0, lt=180)] | None = Field(
        default=None, description="Sens des lames de ce sol, en degrés dans le repère du logement (0 = le long de l'axe x, 90 = le "
        "long de l'axe y), lu sur les photos du client (moteur/sens_des_lames.py) ; absent : le sens général du logement")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)

    @model_validator(mode="after")
    def _sur_mesure_decrit(self) -> "Sol":
        if self.matiere == SUR_MESURE and self.parquet is None:
            raise ValueError("un sol « parquet_sur_mesure » doit décrire son parquet (champ « parquet »)")
        if self.matiere == CARRELAGE_PHOTO and not self.motif:
            raise ValueError("un sol « carrelage_photo » doit décrire son motif (champ « motif »)")
        return self


class Corniche(BaseModel):
    """La moulure de plâtre qui fait le tour du plafond d'une pièce (B2 temps 2, 09/11/2026 : app-001, NT « la jonction des
    murs est trop brute ») : « aucune », « simple » (une bande ou une gorge unie) ou « moulure » (plusieurs ressauts). Même
    provenance que Plinthes. `murs` : quand elle ne court que sur une partie de la pièce (27/12/2026 : une cloison ajoutée, un coin cuisine
    au plafond refait n'en ont pas)."""

    model_config = ConfigDict(extra="forbid")

    choix: Literal["aucune", "simple", "moulure"]
    profil: Annotated[ProfilMoulure | None, AfterValidator(finit_au_bout)] = Field(default=None, description="Sa forme, lue sur la photo ; absente : le profil courant de son choix")
    couleur: Couleur | None = Field(default=None, description="Absente : le blanc du plafond")
    murs: Annotated[list[Annotated[list[Point], Field(min_length=2)]], Field(min_length=1, max_length=12)] | None = Field(
        default=None, description="Les seuls murs qui la portent : des suites de points du contour de la pièce, elle va de l'un au suivant (absent : tous)")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)


class RevetementMur(BaseModel):
    """Ce qui habille UN PAN de mur d'une pièce quand il n'est pas blanc (semaine en autonomie, 30/11/2026 : « tous les murs
    sont blancs » était le troisième défaut le plus gênant de l'état des lieux) : une peinture de couleur, une faïence, un
    carrelage, une crédence, une boiserie.

    Le pan est dit par ses deux bouts, deux points posés sur le contour de la pièce (en mètres) ; il peut couvrir un côté
    entier ou un morceau. `bas` et `haut` : la hauteur habillée (une crédence : 0,90 → 1,50 m ; `haut` absent : jusqu'au plafond).
    La maquette pose une PEAU de quelques millimètres sur la face du mur, découpée autour des portes et des fenêtres
    (moteur.habillage.revetements_des_murs) ; l'autre face du mur, dans la pièce voisine, ne change pas.
    `matiere` : « peinture » (avec sa `couleur`), ou le nom d'une matière de la bibliothèque (moteur/matieres.py).
    Même provenance que Plinthes : « ajoute » (supposé), « estime » (vu sur une photo), « mesure » (dit par une personne)."""

    model_config = ConfigDict(extra="forbid")

    de: Point
    a: Point
    bas: float = Field(default=0.0, ge=0, description="Hauteur du bas de l'habillage, en mètres (0 = depuis le sol)")
    haut: Longueur | None = Field(default=None, description="Si absent : jusqu'au plafond")
    matiere: str = Field(default="peinture", min_length=1)
    couleur: Couleur | None = Field(default=None, description="La couleur d'une peinture (rouge, vert, bleu de 0 à 255)")
    couleurs_vues: list[dict] | None = Field(
        default=None, description="Ce que les photos MONTRENT de ce pan peint : [{\"photo\": nom, \"couleur\": [r, v, b]}], les "
                                  "pixels de la photo au point désigné par la lecture. La peinture (`couleur`) est réglée à "
                                  "l'image pour que le pan soit, à côté des murs blancs de la maquette, ce qu'il est à côté "
                                  "des murs blancs sur la photo (moteur/couleur_des_murs.py)")
    carrelage: dict | None = Field(
        default=None, description="Matière « carrelage_sur_mesure » : la fiche du carrelage dessiné par Atelya (format du carreau, "
                                  "pose, couleur, joint : moteur/carrelage_sur_mesure.py)")
    motif: dict | None = Field(
        default=None, description="Matière « carrelage_photo » : le motif recopié de la photo (pose, pas, palettes, joints : "
                                  "moteur/motif_photo.fiche)")
    statut: Statut
    source: str = Field(min_length=1)
    confiance: float = Field(default=1.0, ge=0, le=1)

    @model_validator(mode="after")
    def _coherent(self) -> RevetementMur:
        if self.matiere == "carrelage_sur_mesure" and not self.carrelage:
            raise ValueError("un carrelage sur mesure doit porter sa fiche (champ carrelage)")
        if self.matiere == "carrelage_photo" and not self.motif:
            raise ValueError("un carrelage recopié de la photo doit porter son motif (champ motif)")
        if math.dist(self.de, self.a) < 0.02:
            raise ValueError("un revêtement de mur a ses deux bouts au même endroit")
        if self.haut is not None and self.haut <= self.bas:
            raise ValueError("un revêtement de mur a son haut sous son bas")
        if self.matiere == "peinture" and self.couleur is None:
            raise ValueError("une peinture de mur doit dire sa couleur")
        return self


class ZoneSol(BaseModel):
    """Un morceau du sol d'une pièce posé dans un autre revêtement (B2 temps 2, 09/11/2026 : app-001, carreaux de ciment
    devant les meubles d'une cuisine ouverte sur un séjour en point de Hongrie).

    Ni mur, ni trait, ni plinthe : seul le revêtement change, la pièce reste UNE pièce (règle NT : jamais de limite absente du
    plan). Le contour est CONVEXE (un rectangle le plus souvent) ; ce qui sort de la pièce est coupé à la construction."""

    model_config = ConfigDict(extra="forbid")

    contour: list[Point] = Field(min_length=3)
    sol: Sol


class Piece(Element):
    """Une pièce, décrite par son contour intérieur."""

    nom: str = Field(min_length=1)
    contour: list[Point] = Field(min_length=3)
    surface: Longueur | None = Field(default=None, description="Surface annoncée, en m²")
    plinthes: Plinthes | None = Field(
        default=None, description="Si absent : la règle par défaut d'Atelya (moteur.habillage.plinthes_par_defaut)"
    )
    placard: PortesPlacard | None = Field(
        default=None, description="Portes d'un placard. Si absent : la règle par défaut (moteur.habillage.choix_placard)"
    )
    sol: Sol | None = Field(
        default=None, description="Revêtement du sol. Si absent : la règle par défaut (moteur.habillage.sol_par_defaut)"
    )
    corniche: Corniche | None = Field(
        default=None, description="Moulure du plafond. Si absent : la règle par défaut (moteur.habillage.CORNICHE_PAR_DEFAUT)"
    )
    moulures: list[MoulurePosee] = Field(
        default_factory=list, description="Les autres moulures de la pièce : cimaise, cadres, lambris, caissons, rosace, encadrement, pilastre, ornement"
    )
    zones_sol: list[ZoneSol] = Field(
        default_factory=list, description="Morceaux du sol dans un autre revêtement (cuisine ouverte…), sans mur ni trait"
    )
    revetements: list[RevetementMur] = Field(
        default_factory=list, description="Pans de murs qui ne sont pas blancs (peinture de couleur, faïence, crédence…)"
    )
    niveau: Annotated[float, Field(ge=0, le=1.5)] = Field(
        default=0.0, description="Hauteur du sol de la pièce au-dessus du niveau 0 du logement (m) : une pièce surélevée de "
                                 "quelques marches (séjour en estrade). Le plafond ne bouge pas (moteur/geometrie.py, les marches)"
    )

    @property
    def surface_calculee(self) -> float:
        """Surface du contour, par la formule du lacet (polygone simple)."""
        total = 0.0
        for (x1, y1), (x2, y2) in zip(self.contour, self.contour[1:] + self.contour[:1]):
            total += x1 * y2 - x2 * y1
        return abs(total) / 2


class Literie(BaseModel):
    """Le linge d'un lit (10/11/2026) : sur une vraie photo, un lit c'est surtout une couette (souvent blanche, plissée), des
    oreillers et parfois un plaid. Blender les pose sur le matelas du lit (moteur/blender/literie.py)."""

    model_config = ConfigDict(extra="forbid")

    couette: Couleur = Field(description="Couleur de la couette (sRGB)")
    oreillers: Annotated[int, Field(ge=0, le=4)] = 2
    couleur_oreillers: Couleur | None = Field(default=None, description="Par défaut, celle de la couette")
    plaid: Couleur | None = Field(default=None, description="Plaid replié au pied du lit, s'il y en a un")


class VuePhoto(BaseModel):
    """La meilleure vue d'un meuble sur une photo du client, préparée pour être recollée sur lui (3/12/2026) : l'image
    découpée autour du meuble (« data:image/jpeg;base64,… »), sa taille, le rectangle du meuble dans cette image et l'appareil
    de la photo exprimé dans cette image (x, y, z, cap, tangage, f, u0, v0 : moteur/camera_photo.py)."""

    model_config = ConfigDict(extra="forbid")

    photo: str
    image: str
    taille: tuple[int, int]
    boite: tuple[float, float, float, float]
    camera: tuple[float, float, float, float, float, float, float, float]
    masque: str | None = None  # le contour du meuble dans l'image (PNG) : seules les faces qui y tombent sont habillées


class MatierePhoto(BaseModel):
    """Un carré de matière prélevé sur la photo du client, répétable, à sa taille réelle (moteur/matiere_photo.py, 3/12/2026)."""
    model_config = ConfigDict(extra="forbid")

    image: str
    taille_m: tuple[float, float]


class StyleCuisine(BaseModel):
    """Le style d'une cuisine lu sur les photos (moteur/style_cuisine.py, 3/12/2026)."""
    model_config = ConfigDict(extra="forbid")

    facade: Literal["lisse", "cadre", "laquee", "vitree"] | None = None
    poignees: Literal["barres", "boutons", "profil", "aucune"] | None = None
    plan: str | None = Field(default=None, description="Couleur du plan de travail dite par la lecture (« bois clair », « noir »)")


class Meuble(Element):
    """Un meuble (B4, 09/11/2026), voir moteur/meubles.py : du commerce (choisi dans la bibliothèque ABO) ou sur mesure (bloc).

    `statut` : « estime » = vu sur une photo du client, « mesure » = placé à l'écran de vérification, « ajoute » = proposé par
    Atelya pour meubler (le type de pièce n'impose pas les meubles : règle NT n° 19)."""

    categorie: Literal[*NOMS_MEUBLES]
    piece: str | None = Field(default=None, description="Identifiant de la pièce où il se trouve")
    position: Point = Field(description="Milieu du pied du meuble au sol (m)")
    face: float = Field(default=0.0, description="Direction vers laquelle regarde l'avant (degrés, 0 = +x, 90 = +y)")
    dimensions: tuple[Longueur, Longueur, Longueur] = Field(description="Largeur (le long de l'avant), profondeur, hauteur (m)")
    altitude: Annotated[float, Field(ge=0)] = Field(default=0.0, description="Bas du meuble (m) : 0 = posé au sol")
    couleur: tuple[Annotated[int, Field(ge=0, le=255)], Annotated[int, Field(ge=0, le=255)],
                   Annotated[int, Field(ge=0, le=255)]] | None = Field(default=None, description="Couleur principale vue (sRGB)")
    couleur_dite: tuple[Annotated[int, Field(ge=0, le=255)], Annotated[int, Field(ge=0, le=255)],
                        Annotated[int, Field(ge=0, le=255)]] | None = Field(
        default=None, description="Couleur CONFIRMÉE par la lecture des photos (la mesurée si le mot de la lecture l'accorde, "
                                  "sinon celle du mot) : celle dont le modèle du catalogue est repeint (3/12/2026)")
    modele: str | None = Field(default=None, description="Modèle ABO imposé ; sinon Atelya choisit le plus proche")
    image: str | None = Field(default=None, description="Objet PLAT (tableau) : l'image qu'il porte, recopiée de la photo du "
                              "client (« data:image/jpeg;base64,… », dans le fichier même pour qu'elle suive le logement partout)")
    description: str | None = None
    bati: bool | None = Field(default=None, description="Vrai : BÂTI lu sur les photos (placard encastré, dressing toute hauteur) : "
                              "il fait partie de la BASE du logement (NT, 6/12/2026), ne se déplace pas et reste dans la base vide")
    literie: Literie | None = Field(default=None, description="Couette, oreillers, plaid (lits seulement)")
    photo_vue: VuePhoto | None = Field(default=None, description="La vue de la photo du client recollée sur les faces du "
                                       "meuble tournées vers l'appareil (moteur/recoller_photo.py, 3/12/2026)")
    matiere_photo: MatierePhoto | None = Field(default=None, description="Élément de cuisine : la matière de ses façades "
                                               "prélevée sur la photo (moteur/matiere_photo.py)")
    cuisine: StyleCuisine | None = Field(default=None, description="Élément de cuisine : façades, poignées, plan de travail "
                                         "lus sur les photos (moteur/style_cuisine.py)")


class GardeCorps(BaseModel):
    """Le garde-corps d'un balcon : une suite de côtés (segments du contour non adossés à la façade)."""

    model_config = ConfigDict(extra="forbid")

    cotes: list[tuple[Point, Point]] = Field(min_length=1, description="Segments [[x1, y1], [x2, y2]] du garde-corps")
    hauteur: Longueur = Field(default=1.0, description="Hauteur au-dessus du sol du balcon (m) ; 1 m minimum en France")
    genre: Literal["verre", "barreaudage", "plein"] = "verre"


class Balcon(Element):
    """Un balcon (ou une terrasse) : dalle dehors, au ras du logement, avec son garde-corps et ses éventuels murs de côté
    (« joues »). Ajouté le 13/11/2026 : les photos d'une annonce montrent le balcon sous les baies ; sans lui, tout ce qu'elles
    en montrent partait au loin dans la vraie vue (garde-corps peint sur les immeubles d'en face, carrelage sur la rue)."""

    nom: str = Field(default="Balcon", min_length=1)
    contour: list[Point] = Field(min_length=3)
    garde_corps: GardeCorps
    joues: list[tuple[Point, Point]] = Field(default_factory=list, description="Murs pleins sur un côté (axe, sur toute la "
                                             "hauteur d'un étage)")
    epaisseur_dalle: Longueur = Field(default=0.18)
    niveau: float = Field(default=-0.05, description="Dessus de la dalle par rapport au sol du logement (m)")

    @property
    def surface_calculee(self) -> float:
        total = 0.0
        for (x1, y1), (x2, y2) in zip(self.contour, self.contour[1:] + self.contour[:1]):
            total += x1 * y2 - x2 * y1
        return abs(total) / 2


class Logement(BaseModel):
    """Le logement complet, tel qu'il sera transmis à Blender."""

    model_config = ConfigDict(extra="forbid")

    schema_: Literal["logement/0.1"] = Field(alias="schema")
    projet_id: str = Field(min_length=1)
    unites: Literal["m"] = "m"
    hauteur_sous_plafond: Longueur
    murs: list[Mur] = Field(min_length=1)
    ouvertures: list[Ouverture] = Field(default_factory=list)
    pieces: list[Piece] = Field(default_factory=list)
    meubles: list[Meuble] = Field(default_factory=list)
    balcons: list[Balcon] = Field(default_factory=list)
    passe_plats: list[PassePlat] = Field(default_factory=list)
    atelier: dict | None = Field(default=None, description="Ce qui a été posé À LA MAIN dans l'atelier des meubles (21/12/2026) : "
                                 "« meubles » (place, taille, couleurs retouchées) et « cuisine » (rangées sur mesure), tels que l'atelier "
                                 "les enregistre ; les cloisons ajoutées, elles, sont dans « murs », statut « ajoute »")

    @model_validator(mode="after")
    def _coherence(self) -> Logement:
        erreurs = verifier_coherence(self)
        if erreurs:
            raise ValueError("incohérences : " + " ; ".join(erreurs))
        return self


def verifier_coherence(logement: Logement) -> list[str]:
    """Renvoie la liste des incohérences trouvées (vide si tout va bien)."""
    erreurs: list[str] = []

    tous_les_ids = [e.id for e in [*logement.murs, *logement.ouvertures, *logement.pieces, *logement.meubles,
                                   *logement.balcons, *logement.passe_plats]]
    doublons = sorted({i for i in tous_les_ids if tous_les_ids.count(i) > 1})
    if doublons:
        erreurs.append(f"identifiants en double : {', '.join(doublons)}")

    murs = {m.id: m for m in logement.murs}
    for o in [*logement.ouvertures, *logement.passe_plats]:
        mur = murs.get(o.mur)
        if mur is None:
            erreurs.append(f"l'ouverture {o.id} désigne un mur inconnu : {o.mur}")
            continue
        if o.position + o.largeur > mur.longueur + 1e-9:
            erreurs.append(
                f"l'ouverture {o.id} dépasse du mur {mur.id} "
                f"({o.position + o.largeur:.2f} m pour un mur de {mur.longueur:.2f} m)"
            )
        hauteur_mur = mur.hauteur or logement.hauteur_sous_plafond
        if o.allege + o.hauteur > hauteur_mur + 1e-9:
            erreurs.append(f"l'ouverture {o.id} dépasse le haut du mur {mur.id}")

    for p in logement.pieces:
        if p.surface is not None and abs(p.surface - p.surface_calculee) > TOLERANCE_SURFACE:
            erreurs.append(
                f"la pièce {p.id} annonce {p.surface:.2f} m² "
                f"mais son contour mesure {p.surface_calculee:.2f} m²"
            )
        for k, z in enumerate(p.zones_sol, start=1):
            if not _convexe(z.contour):
                erreurs.append(f"la zone de sol n° {k} de la pièce {p.id} n'est pas convexe (découper en rectangles)")

    pieces = {p.id for p in logement.pieces}
    for m in logement.meubles:
        if m.piece is not None and m.piece not in pieces:
            erreurs.append(f"le meuble {m.id} désigne une pièce inconnue : {m.piece}")
        if m.altitude + m.dimensions[2] > logement.hauteur_sous_plafond + 1e-9:
            erreurs.append(f"le meuble {m.id} dépasse le plafond")

    for b in logement.balcons:
        cx = sum(x for x, _ in b.contour) / len(b.contour)
        cy = sum(y for _, y in b.contour) / len(b.contour)
        dedans = next((p.id for p in logement.pieces if _dans_contour((cx, cy), p.contour)), None)
        if dedans is not None:
            erreurs.append(f"le balcon {b.id} est dans la pièce {dedans} (un balcon est dehors)")
        if b.surface_calculee < 0.5:
            erreurs.append(f"le balcon {b.id} est trop petit ({b.surface_calculee:.2f} m²)")

    return erreurs


def _dans_contour(point: Point, contour: list[Point]) -> bool:
    """Le point est-il dans le polygone (règle du rayon qui croise les côtés) ?"""
    x, y = point
    dedans = False
    n = len(contour)
    for i in range(n):
        (x1, y1), (x2, y2) = contour[i], contour[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            dedans = not dedans
    return dedans


def _convexe(contour: list[Point]) -> bool:
    """Vrai si le polygone tourne toujours du même côté (points alignés tolérés) et n'est pas plat."""
    signes = set()
    n = len(contour)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = contour[i], contour[(i + 1) % n], contour[(i + 2) % n]
        v = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if abs(v) > 1e-9:
            signes.add(v > 0)
    return len(signes) == 1


def charger_logement(chemin: str | Path) -> Logement:
    """Lit un fichier logement.json et le vérifie. Lève une erreur s'il est invalide."""
    donnees = json.loads(Path(chemin).read_text(encoding="utf-8"))
    return Logement.model_validate(donnees)
