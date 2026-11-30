"""SAM 2.1 de Meta : le DÉCOUPEUR. On lui montre un rectangle autour d'un objet, il rend son contour exact (30/11/2026).

Pourquoi : le détecteur d'Atelya (OWLv2) rend un RECTANGLE autour de chaque meuble. Dans ce rectangle il y a le meuble,
mais aussi du mur, du sol, un coussin, le bras du fauteuil d'à côté. Pour Atelya il faut le meuble SEUL :
  - mesurer sa couleur sur lui et non sur le mur derrière lui ;
  - choisir dans le catalogue le modèle « qui ressemble » en comparant sa silhouette ;
  - fabriquer un meuble d'après sa photo (le fabricant de formes 3D veut un objet détouré, sans décor).
SAM 2 (« Segment Anything Model ») fait ce découpage : on lui donne la photo et le rectangle, il rend le MASQUE de
l'objet (pour chaque point de la photo : dans l'objet, oui ou non) et la note de qualité qu'il prédit pour ce masque.

Licence : Apache 2.0 pour le code ET pour les poids (README officiel facebookresearch/sam2, § License ; texte rangé
dans ..\\atelya\\licences\\sam2-2026-11-30\\). Poids téléchargés le 30/11/2026 dans le cadre de l'accord écrit de NT sur
les téléchargements à licence libre et commerciale (..\\atelya\\modeles-externes\\sam2.1\\ : « large » 898 Mo,
« base_plus » 324 Mo).

Aucune installation et aucun code venu d'internet n'est lancé : le réseau est RÉÉCRIT ici d'après l'implémentation de
référence (facebookresearch/sam2, Apache 2.0, © Meta Platforms ; copie À LIRE dans le dossier « reference-officielle »
à côté des poids), avec les MÊMES NOMS de réglages que les poids : ils se chargent sans table de correspondance, et le
chargement est STRICT (aucun nombre du fichier ignoré par erreur, aucun réglage du réseau laissé au hasard). Seuls les
poids sont lus (`torch.load(weights_only=True)` : aucun code ne peut s'y cacher).

Le chemin suivi est celui de `SAM2ImagePredictor` (une image, pas de vidéo) :
  1. la photo est ÉTIRÉE à 1024 × 1024 (sans bandes grises), couleurs centrées à la manière d'ImageNet ;
  2. l'ŒIL « Hiera » la découpe en carrés de 4 px et la lit en quatre étages de plus en plus grossiers (256, 128, 64
     puis 32 cases de côté). La plupart de ses blocs ne regardent que de petites FENÊTRES (8, 4, 14 ou 16 cases) ;
     quelques blocs « globaux » regardent toute l'image. Entre deux étages la grille est réduite de moitié (« q_pool ») ;
  3. le COU (« FPN ») ramène chaque étage à 256 canaux ; seul l'étage à 64 cases reçoit, en plus, l'étage du dessous
     agrandi ; l'étage à 32 cases est ensuite laissé de côté (« scalp ») ;
  4. l'INVITE : le rectangle devient deux points, son coin haut-gauche et son coin bas-droit (plus, si on veut, des
     points « dedans » / « dehors »), chacun codé par sa place (sinus et cosinus de fréquences tirées au hasard à
     l'entraînement, gardées dans les poids) et par une étiquette apprise ;
  5. le DÉCODEUR de masques : un petit transformeur à deux sens (les invites regardent l'image, l'image regarde les
     invites), puis le masque est agrandi à 256 × 256 en reprenant les deux étages fins de l'œil, pour un bord net ;
  6. le masque est remis à la taille de la photo (interpolation bilinéaire) et coupé à zéro.
Le réseau propose toujours quatre masques (un « unique » et trois variantes) : pour un rectangle on prend l'unique,
sauf s'il est INSTABLE (son contour change beaucoup quand on déplace un peu le seuil) : on prend alors la variante la
mieux notée. Cette règle (« dynamic_multimask_via_stability », seuils 0,05 et 0,98) est celle que le constructeur
officiel `build_sam2` active par défaut ; son fichier (build_sam.py) n'est pas dans la copie de référence : les trois
valeurs viennent de la lecture du dépôt officiel, voir STABILITE.

Ce qui n'est PAS repris : la vidéo (mémoire des images précédentes, suivi d'un objet : `memory_attention`,
`memory_encoder`, pointeurs d'objet), le masque donné en entrée, le générateur automatique de masques, et le
post-traitement « cc_torch » (boucher les petits trous : éteint par défaut dans le prédicteur d'images officiel).
L'encodage de position en sinus du cou (PositionEmbeddingSine) n'est pas calculé : le chemin « image » ne s'en sert
pas (il ne sert qu'à la mémoire vidéo). La note « y a-t-il un objet ? » est calculée par le réseau mais, comme dans le
prédicteur officiel, elle ne change pas le masque.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

VERSION = "0.1.0"

POIDS_PC = Path(__file__).resolve().parents[2] / "atelya" / "modeles-externes" / "sam2.1"
TAILLE = 1024  # côté de l'image vue par le réseau
MOYENNE = (0.485, 0.456, 0.406)  # centrage des couleurs « ImageNet » (SAM2Transforms)
ECART = (0.229, 0.224, 0.225)

# Réglages de chaque variante, recopiés des deux configurations officielles (sam2.1_hiera_l.yaml, sam2.1_hiera_b+.yaml ;
# pour « base_plus » les valeurs absentes du .yaml sont les valeurs par défaut de la classe Hiera).
VARIANTES = {
    "large": dict(fichier="sam2.1_hiera_large.pt", embed_dim=144, num_heads=2, stages=(2, 6, 36, 4),
                  global_att_blocks=(23, 33, 43), window_pos_embed_bkg_spatial_size=(7, 7), window_spec=(8, 4, 16, 8)),
    "base_plus": dict(fichier="sam2.1_hiera_base_plus.pt", embed_dim=112, num_heads=2, stages=(2, 3, 16, 3),
                      global_att_blocks=(12, 16, 20), window_pos_embed_bkg_spatial_size=(14, 14),
                      window_spec=(8, 4, 14, 7)),
}

# La règle « masque unique instable → meilleure variante » (build_sam2, apply_postprocessing=True, le défaut officiel).
STABILITE = dict(active=True, delta=0.05, seuil=0.98)

# Ce que nous lisons dans le fichier de poids, et ce que nous y laissons (tout ce qui sert à la vidéo).
_NOM_SEUL = "no_mem_embed"
_UTILISES = ("image_encoder.", "sam_prompt_encoder.", "sam_mask_decoder.")
_LAISSES = ("memory_attention.", "memory_encoder.", "maskmem_tpos_enc", "obj_ptr_proj.", "obj_ptr_tpos_proj.",
            "mask_downsample.", "no_mem_pos_enc", "no_obj_ptr", "no_obj_embed_spatial")


def dossier_poids() -> Path:
    return Path(os.environ.get("ATELYA_SAM2", POIDS_PC))


# ---------------------------------------------------------------- petites briques communes
class _MLP(nn.Module):
    """Quelques couches pleines à la suite (« MLP » de sam2_utils) ; `sigmoid_output` ramène la sortie entre 0 et 1."""

    def __init__(self, entree: int, cachee: int, sortie: int, couches: int, activation=nn.ReLU,
                 sigmoid_output: bool = False):
        super().__init__()
        self.num_layers = couches
        h = [cachee] * (couches - 1)
        self.layers = nn.ModuleList(nn.Linear(a, b) for a, b in zip([entree] + h, h + [sortie]))
        self.sigmoid_output = sigmoid_output
        self.act = activation()

    def forward(self, x):
        for i, couche in enumerate(self.layers):
            x = self.act(couche(x)) if i < self.num_layers - 1 else couche(x)
        return torch.sigmoid(x) if self.sigmoid_output else x


class _NormeCanaux(nn.Module):
    """« LayerNorm2d » : chaque point de l'image est centré et réduit sur ses canaux."""

    def __init__(self, canaux: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(canaux))
        self.bias = nn.Parameter(torch.zeros(canaux))
        self.eps = eps

    def forward(self, x):
        u = x.mean(1, keepdim=True)
        s = (x - u).pow(2).mean(1, keepdim=True)
        x = (x - u) / torch.sqrt(s + self.eps)
        return self.weight[:, None, None] * x + self.bias[:, None, None]


# ---------------------------------------------------------------- l'œil : Hiera
def _en_fenetres(x, fenetre: int):
    """(B, H, W, C) → les fenêtres (B × nombre, fenetre, fenetre, C). La grille est complétée de zéros en bas et à
    droite si sa taille n'est pas un multiple de la fenêtre ; on rend aussi la taille complétée."""
    b, h, w, c = x.shape
    plus_h = (fenetre - h % fenetre) % fenetre
    plus_w = (fenetre - w % fenetre) % fenetre
    if plus_h or plus_w:
        x = F.pad(x, (0, 0, 0, plus_w, 0, plus_h))
    hp, wp = h + plus_h, w + plus_w
    x = x.view(b, hp // fenetre, fenetre, wp // fenetre, fenetre, c)
    return x.permute(0, 1, 3, 2, 4, 5).reshape(-1, fenetre, fenetre, c), (hp, wp)


def _hors_fenetres(fenetres, fenetre: int, complete, taille):
    """L'inverse de `_en_fenetres` : les fenêtres recollées en (B, H, W, C), le complément retiré."""
    hp, wp = complete
    h, w = taille
    b = fenetres.shape[0] // (hp * wp // fenetre // fenetre)
    x = fenetres.reshape(b, hp // fenetre, wp // fenetre, fenetre, fenetre, -1)
    x = x.permute(0, 1, 3, 2, 4, 5).reshape(b, hp, wp, -1)
    return x[:, :h, :w, :] if (hp > h or wp > w) else x


def _reduire(x, reduction):
    """(B, H, W, C) réduit de moitié par le plus grand de chaque carré de 2 × 2 (« do_pool »)."""
    if reduction is None:
        return x
    return reduction(x.permute(0, 3, 1, 2)).permute(0, 2, 3, 1)


class _Regard(nn.Module):
    """« MultiScaleAttention » : chaque case regarde les autres cases de sa fenêtre. Au changement d'étage, seules les
    QUESTIONS (q) sont réduites de moitié : la sortie a deux fois moins de cases de côté."""

    def __init__(self, dim: int, dim_out: int, num_heads: int, q_pool=None):
        super().__init__()
        self.num_heads = num_heads
        self.q_pool = q_pool
        self.qkv = nn.Linear(dim, dim_out * 3)
        self.proj = nn.Linear(dim_out, dim_out)

    def forward(self, x):
        b, h, w, _ = x.shape
        qkv = self.qkv(x).reshape(b, h * w, 3, self.num_heads, -1)
        q, k, v = torch.unbind(qkv, 2)
        if self.q_pool is not None:
            q = _reduire(q.reshape(b, h, w, -1), self.q_pool)
            h, w = q.shape[1:3]
            q = q.reshape(b, h * w, self.num_heads, -1)
        x = F.scaled_dot_product_attention(q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2))
        return self.proj(x.transpose(1, 2).reshape(b, h, w, -1))


class _Bloc(nn.Module):
    """« MultiScaleBlock » : un regard (par fenêtres, ou global si window_size = 0) puis un MLP, avec raccourcis."""

    def __init__(self, dim: int, dim_out: int, num_heads: int, q_stride=None, window_size: int = 0):
        super().__init__()
        self.dim, self.dim_out = dim, dim_out
        self.norm1 = nn.LayerNorm(dim, eps=1e-6)
        self.window_size = window_size
        self.q_stride = q_stride
        self.pool = nn.MaxPool2d(kernel_size=q_stride, stride=q_stride, ceil_mode=False) if q_stride else None
        self.attn = _Regard(dim, dim_out, num_heads, self.pool)
        self.norm2 = nn.LayerNorm(dim_out, eps=1e-6)
        self.mlp = _MLP(dim_out, int(dim_out * 4.0), dim_out, 2, activation=nn.GELU)
        if dim != dim_out:
            self.proj = nn.Linear(dim, dim_out)

    def forward(self, x):
        raccourci = x
        x = self.norm1(x)
        if self.dim != self.dim_out:  # changement d'étage : le raccourci change de largeur et de taille lui aussi
            raccourci = _reduire(self.proj(x), self.pool)
        fenetre = self.window_size
        if fenetre > 0:
            h, w = x.shape[1], x.shape[2]
            x, complete = _en_fenetres(x, fenetre)
        x = self.attn(x)
        if self.q_stride:  # les fenêtres sortent deux fois plus petites
            fenetre = self.window_size // self.q_stride[0]
            h, w = raccourci.shape[1:3]
            complete = (h + (fenetre - h % fenetre) % fenetre, w + (fenetre - w % fenetre) % fenetre)
        if self.window_size > 0:
            x = _hors_fenetres(x, fenetre, complete, (h, w))
        x = raccourci + x
        return x + self.mlp(self.norm2(x))


class _Pastilles(nn.Module):
    """« PatchEmbed » : l'image découpée en carrés (noyau 7, pas de 4)."""

    def __init__(self, embed_dim: int):
        super().__init__()
        self.proj = nn.Conv2d(3, embed_dim, kernel_size=(7, 7), stride=(4, 4), padding=(3, 3))

    def forward(self, x):
        return self.proj(x).permute(0, 2, 3, 1)  # (B, H, W, C)


class _Hiera(nn.Module):
    """L'œil hiérarchique (https://arxiv.org/abs/2306.00989). Rend la sortie de chacun de ses quatre étages."""

    def __init__(self, embed_dim=96, num_heads=1, q_pool=3, q_stride=(2, 2), stages=(2, 3, 16, 3), dim_mul=2.0,
                 head_mul=2.0, window_pos_embed_bkg_spatial_size=(14, 14), window_spec=(8, 4, 14, 7),
                 global_att_blocks=(12, 16, 20)):
        super().__init__()
        assert len(stages) == len(window_spec)
        self.window_spec = tuple(window_spec)
        profondeur = sum(stages)
        self.stage_ends = [sum(stages[:i]) - 1 for i in range(1, len(stages) + 1)]
        self.q_pool_blocks = [x + 1 for x in self.stage_ends[:-1]][:q_pool]
        self.patch_embed = _Pastilles(embed_dim)
        self.global_att_blocks = tuple(global_att_blocks)
        # La place de chaque case : une carte grossière (agrandie à la taille de la grille) + un motif répété par fenêtre.
        self.pos_embed = nn.Parameter(torch.zeros(1, embed_dim, *window_pos_embed_bkg_spatial_size))
        self.pos_embed_window = nn.Parameter(torch.zeros(1, embed_dim, self.window_spec[0], self.window_spec[0]))
        etage = 1
        self.blocks = nn.ModuleList()
        for i in range(profondeur):
            dim_out = embed_dim
            # La fenêtre « retarde d'un bloc » : le premier bloc d'un étage garde la fenêtre de l'étage d'avant
            # (il travaille encore sur l'ancienne grille, c'est lui qui la réduit).
            fenetre = self.window_spec[etage - 1]
            if i in self.global_att_blocks:
                fenetre = 0
            if i - 1 in self.stage_ends:
                dim_out = int(embed_dim * dim_mul)
                num_heads = int(num_heads * head_mul)
                etage += 1
            self.blocks.append(_Bloc(embed_dim, dim_out, num_heads,
                                     q_stride=tuple(q_stride) if i in self.q_pool_blocks else None,
                                     window_size=fenetre))
            embed_dim = dim_out
        self.channel_list = [self.blocks[i].dim_out for i in self.stage_ends[::-1]]

    def _places(self, hw):
        h, w = hw
        fenetre = self.pos_embed_window
        carte = F.interpolate(self.pos_embed, size=(h, w), mode="bicubic")
        carte = carte + fenetre.tile([x // y for x, y in zip(carte.shape, fenetre.shape)])
        return carte.permute(0, 2, 3, 1)

    def forward(self, x):
        x = self.patch_embed(x)
        x = x + self._places(x.shape[1:3])
        sorties = []
        for i, bloc in enumerate(self.blocks):
            x = bloc(x)
            if i in self.stage_ends:
                sorties.append(x.permute(0, 3, 1, 2))
        return sorties  # du plus fin (pas de 4) au plus grossier (pas de 32)


class _Cou(nn.Module):
    """« FpnNeck » : chaque étage ramené à d_model canaux ; seuls les étages de `fpn_top_down_levels` reçoivent en plus
    l'étage plus grossier agrandi deux fois (au plus proche voisin). convs[0] est l'étage le PLUS GROSSIER."""

    def __init__(self, d_model: int, backbone_channel_list, fpn_top_down_levels=(2, 3)):
        super().__init__()
        self.backbone_channel_list = list(backbone_channel_list)
        self.convs = nn.ModuleList()
        for dim in backbone_channel_list:
            courant = nn.Sequential()
            courant.add_module("conv", nn.Conv2d(dim, d_model, kernel_size=1))
            self.convs.append(courant)
        self.fpn_top_down_levels = list(fpn_top_down_levels)

    def forward(self, xs):
        assert len(xs) == len(self.convs)
        sorties = [None] * len(self.convs)
        precedent = None
        n = len(self.convs) - 1
        for i in range(n, -1, -1):  # du plus grossier au plus fin
            lateral = self.convs[n - i](xs[i])
            if i in self.fpn_top_down_levels and precedent is not None:
                precedent = lateral + F.interpolate(precedent.float(), scale_factor=2.0, mode="nearest")
            else:
                precedent = lateral
            sorties[i] = precedent
        return sorties


class _EncodeurImage(nn.Module):
    """« ImageEncoder » : l'œil, le cou, puis les `scalp` étages les plus grossiers laissés de côté."""

    def __init__(self, trunk: _Hiera, neck: _Cou, scalp: int = 1):
        super().__init__()
        assert trunk.channel_list == neck.backbone_channel_list, "l'œil et le cou n'ont pas les mêmes largeurs"
        self.trunk, self.neck, self.scalp = trunk, neck, scalp

    def forward(self, x):
        niveaux = self.neck(self.trunk(x))
        return niveaux[:-self.scalp] if self.scalp > 0 else niveaux


# ---------------------------------------------------------------- l'invite : rectangle et points
class _PlaceAuHasard(nn.Module):
    """« PositionEmbeddingRandom » : la place d'un point codée par les sinus et cosinus de fréquences tirées au hasard
    (une fois pour toutes, à l'entraînement : elles sont dans les poids)."""

    def __init__(self, n: int):
        super().__init__()
        self.register_buffer("positional_encoding_gaussian_matrix", torch.randn((2, n)))

    def coder(self, xy01):  # xy entre 0 et 1, (..., 2) → (..., 2n)
        c = (2 * xy01 - 1) @ self.positional_encoding_gaussian_matrix
        c = 2 * np.pi * c
        return torch.cat([torch.sin(c), torch.cos(c)], dim=-1)

    def grille(self, taille):  # le centre de chaque case d'une grille (h, w) → (2n, h, w)
        h, w = taille
        un = torch.ones((h, w), device=self.positional_encoding_gaussian_matrix.device, dtype=torch.float32)
        y = (un.cumsum(dim=0) - 0.5) / h
        x = (un.cumsum(dim=1) - 0.5) / w
        return self.coder(torch.stack([x, y], dim=-1)).permute(2, 0, 1)


class _EncodeurInvites(nn.Module):
    """« PromptEncoder ». Étiquettes des points : 1 dedans, 0 dehors, 2 coin haut-gauche du rectangle, 3 coin
    bas-droit, −1 « pas un point » (un point de remplissage que le prédicteur officiel ajoute toujours)."""

    def __init__(self, embed_dim: int, image_embedding_size, input_image_size, mask_in_chans: int = 16):
        super().__init__()
        self.embed_dim = embed_dim
        self.image_embedding_size = tuple(image_embedding_size)
        self.input_image_size = tuple(input_image_size)
        self.pe_layer = _PlaceAuHasard(embed_dim // 2)
        self.point_embeddings = nn.ModuleList(nn.Embedding(1, embed_dim) for _ in range(4))
        self.not_a_point_embed = nn.Embedding(1, embed_dim)
        # Le codage d'un masque donné en entrée : non utilisé par Atelya, gardé pour que le chargement reste strict.
        self.mask_downscaling = nn.Sequential(
            nn.Conv2d(1, mask_in_chans // 4, kernel_size=2, stride=2), _NormeCanaux(mask_in_chans // 4), nn.GELU(),
            nn.Conv2d(mask_in_chans // 4, mask_in_chans, kernel_size=2, stride=2), _NormeCanaux(mask_in_chans),
            nn.GELU(), nn.Conv2d(mask_in_chans, embed_dim, kernel_size=1))
        self.no_mask_embed = nn.Embedding(1, embed_dim)

    def places_de_l_image(self):
        """« get_dense_pe » : la place de chaque case des empreintes de l'image, (1, C, h, w)."""
        return self.pe_layer.grille(self.image_embedding_size).unsqueeze(0)

    def forward(self, points, etiquettes):
        """points (B, N, 2) en pixels de l'image du réseau, etiquettes (B, N) → invites (B, N + 1, C) et le fond
        « pas de masque donné » (B, C, h, w)."""
        points = points + 0.5  # le centre du pixel
        points = torch.cat([points, torch.zeros((points.shape[0], 1, 2), device=points.device)], dim=1)
        etiquettes = torch.cat([etiquettes, -torch.ones((etiquettes.shape[0], 1), device=etiquettes.device,
                                                        dtype=etiquettes.dtype)], dim=1)
        xy = points.clone()
        xy[:, :, 0] = xy[:, :, 0] / self.input_image_size[1]
        xy[:, :, 1] = xy[:, :, 1] / self.input_image_size[0]
        e = self.pe_layer.coder(xy.float())
        e = torch.where((etiquettes == -1).unsqueeze(-1), torch.zeros_like(e) + self.not_a_point_embed.weight, e)
        for valeur in range(4):
            e = torch.where((etiquettes == valeur).unsqueeze(-1), e + self.point_embeddings[valeur].weight, e)
        fond = self.no_mask_embed.weight.reshape(1, -1, 1, 1).expand(
            points.shape[0], -1, self.image_embedding_size[0], self.image_embedding_size[1])
        return e, fond


# ---------------------------------------------------------------- le décodeur de masques
class _Attention(nn.Module):
    """Attention à plusieurs têtes dont la largeur interne peut être réduite (`downsample_rate`)."""

    def __init__(self, embedding_dim: int, num_heads: int, downsample_rate: int = 1):
        super().__init__()
        self.internal_dim = embedding_dim // downsample_rate
        self.num_heads = num_heads
        assert self.internal_dim % num_heads == 0
        self.q_proj = nn.Linear(embedding_dim, self.internal_dim)
        self.k_proj = nn.Linear(embedding_dim, self.internal_dim)
        self.v_proj = nn.Linear(embedding_dim, self.internal_dim)
        self.out_proj = nn.Linear(self.internal_dim, embedding_dim)

    def _tetes(self, x):
        b, n, c = x.shape
        return x.reshape(b, n, self.num_heads, c // self.num_heads).transpose(1, 2)

    def forward(self, q, k, v):
        x = F.scaled_dot_product_attention(self._tetes(self.q_proj(q)), self._tetes(self.k_proj(k)),
                                           self._tetes(self.v_proj(v)))
        b, _, n, _ = x.shape
        return self.out_proj(x.transpose(1, 2).reshape(b, n, -1))


class _BlocDeuxSens(nn.Module):
    """« TwoWayAttentionBlock » : les invites se regardent entre elles, regardent l'image, passent par un MLP, puis
    c'est l'image qui regarde les invites."""

    def __init__(self, embedding_dim: int, num_heads: int, mlp_dim: int, attention_downsample_rate: int,
                 skip_first_layer_pe: bool):
        super().__init__()
        self.self_attn = _Attention(embedding_dim, num_heads)
        self.norm1 = nn.LayerNorm(embedding_dim)
        self.cross_attn_token_to_image = _Attention(embedding_dim, num_heads, attention_downsample_rate)
        self.norm2 = nn.LayerNorm(embedding_dim)
        self.mlp = _MLP(embedding_dim, mlp_dim, embedding_dim, 2, activation=nn.ReLU)
        self.norm3 = nn.LayerNorm(embedding_dim)
        self.norm4 = nn.LayerNorm(embedding_dim)
        self.cross_attn_image_to_token = _Attention(embedding_dim, num_heads, attention_downsample_rate)
        self.skip_first_layer_pe = skip_first_layer_pe

    def forward(self, invites, image, place_invites, place_image):
        if self.skip_first_layer_pe:
            invites = self.self_attn(q=invites, k=invites, v=invites)
        else:
            q = invites + place_invites
            invites = invites + self.self_attn(q=q, k=q, v=invites)
        invites = self.norm1(invites)
        q = invites + place_invites
        k = image + place_image
        invites = self.norm2(invites + self.cross_attn_token_to_image(q=q, k=k, v=image))
        invites = self.norm3(invites + self.mlp(invites))
        q = invites + place_invites
        k = image + place_image
        image = self.norm4(image + self.cross_attn_image_to_token(q=k, k=q, v=invites))
        return invites, image


class _DeuxSens(nn.Module):
    """« TwoWayTransformer » : deux blocs à deux sens, puis un dernier regard des invites sur l'image."""

    def __init__(self, depth: int, embedding_dim: int, num_heads: int, mlp_dim: int,
                 attention_downsample_rate: int = 2):
        super().__init__()
        self.layers = nn.ModuleList(
            _BlocDeuxSens(embedding_dim, num_heads, mlp_dim, attention_downsample_rate, skip_first_layer_pe=(i == 0))
            for i in range(depth))
        self.final_attn_token_to_image = _Attention(embedding_dim, num_heads, attention_downsample_rate)
        self.norm_final_attn = nn.LayerNorm(embedding_dim)

    def forward(self, image, place_image, invites_entree):
        image = image.flatten(2).permute(0, 2, 1)  # (B, C, h, w) → (B, h × w, C)
        place_image = place_image.flatten(2).permute(0, 2, 1)
        invites = invites_entree
        for couche in self.layers:
            invites, image = couche(invites, image, invites_entree, place_image)
        q = invites + invites_entree
        k = image + place_image
        invites = self.norm_final_attn(invites + self.final_attn_token_to_image(q=q, k=k, v=image))
        return invites, image


class _DecodeurMasques(nn.Module):
    """« MaskDecoder », avec les réglages de SAM 2.1 : empreintes fines (use_high_res_features), note de qualité
    ramenée entre 0 et 1 (iou_prediction_use_sigmoid), note « y a-t-il un objet ? » par un MLP (pred_obj_scores,
    pred_obj_scores_mlp)."""

    def __init__(self, transformer_dim: int, transformer: nn.Module, num_multimask_outputs: int = 3,
                 iou_head_depth: int = 3, iou_head_hidden_dim: int = 256):
        super().__init__()
        self.transformer_dim = transformer_dim
        self.transformer = transformer
        self.iou_token = nn.Embedding(1, transformer_dim)
        self.num_mask_tokens = num_multimask_outputs + 1
        self.mask_tokens = nn.Embedding(self.num_mask_tokens, transformer_dim)
        self.obj_score_token = nn.Embedding(1, transformer_dim)
        self.output_upscaling = nn.Sequential(
            nn.ConvTranspose2d(transformer_dim, transformer_dim // 4, kernel_size=2, stride=2),
            _NormeCanaux(transformer_dim // 4), nn.GELU(),
            nn.ConvTranspose2d(transformer_dim // 4, transformer_dim // 8, kernel_size=2, stride=2), nn.GELU())
        self.conv_s0 = nn.Conv2d(transformer_dim, transformer_dim // 8, kernel_size=1, stride=1)
        self.conv_s1 = nn.Conv2d(transformer_dim, transformer_dim // 4, kernel_size=1, stride=1)
        self.output_hypernetworks_mlps = nn.ModuleList(
            _MLP(transformer_dim, transformer_dim, transformer_dim // 8, 3) for _ in range(self.num_mask_tokens))
        self.iou_prediction_head = _MLP(transformer_dim, iou_head_hidden_dim, self.num_mask_tokens, iou_head_depth,
                                        sigmoid_output=True)
        self.pred_obj_score_head = _MLP(transformer_dim, transformer_dim, 1, 3)

    def forward(self, empreinte, place_image, invites, fond, fines):
        """Rend les QUATRE masques (B, 4, 4h, 4w) en valeurs brutes (positif = dans l'objet), leurs notes de qualité
        (B, 4) et la note brute « il y a un objet » (B, 1). Le masque 0 est le masque « unique »."""
        jetons = torch.cat([self.obj_score_token.weight, self.iou_token.weight, self.mask_tokens.weight], dim=0)
        jetons = torch.cat((jetons.unsqueeze(0).expand(invites.size(0), -1, -1), invites), dim=1)
        assert empreinte.shape[0] == jetons.shape[0]
        src = empreinte + fond
        place = torch.repeat_interleave(place_image, jetons.shape[0], dim=0)
        b, c, h, w = src.shape
        hs, src = self.transformer(src, place, jetons)
        jeton_note = hs[:, 1, :]
        jetons_masques = hs[:, 2:2 + self.num_mask_tokens, :]
        src = src.transpose(1, 2).view(b, c, h, w)
        dc1, ln1, act1, dc2, act2 = self.output_upscaling
        fin0, fin1 = fines
        agrandi = act1(ln1(dc1(src) + fin1))
        agrandi = act2(dc2(agrandi) + fin0)
        hyper = torch.stack([self.output_hypernetworks_mlps[i](jetons_masques[:, i, :])
                             for i in range(self.num_mask_tokens)], dim=1)
        b, c, h, w = agrandi.shape
        masques = (hyper @ agrandi.view(b, c, h * w)).view(b, -1, h, w)
        return masques, self.iou_prediction_head(jeton_note), self.pred_obj_score_head(hs[:, 0, :])


def choisir_le_masque(masques, notes, stabilite: dict = STABILITE):
    """Des quatre masques au masque rendu (multimask_output=False). On prend le masque « unique » (le n° 0), sauf
    s'il est instable : la part de sa surface qui reste quand on monte le seuil de −delta à +delta est sous `seuil` ;
    on prend alors, parmi les trois variantes, la mieux notée (« _dynamic_multimask_via_stability »).
    masques (B, 4, h, w), notes (B, 4) → masque (B, 1, h, w), note (B, 1)."""
    unique, note_unique = masques[:, 0:1], notes[:, 0:1]
    if not stabilite.get("active", True):
        return unique, note_unique
    variantes, notes_variantes = masques[:, 1:], notes[:, 1:]
    meilleure = torch.argmax(notes_variantes, dim=-1)
    lots = torch.arange(notes_variantes.size(0), device=notes.device)
    a_plat = unique.flatten(-2)
    dedans = torch.sum(a_plat > stabilite["delta"], dim=-1).float()
    autour = torch.sum(a_plat > -stabilite["delta"], dim=-1).float()
    stable = torch.where(autour > 0, dedans / autour, torch.ones_like(autour)) >= stabilite["seuil"]  # (B, 1)
    masque = torch.where(stable[..., None, None].expand_as(unique), unique, variantes[lots, meilleure].unsqueeze(1))
    note = torch.where(stable.expand_as(note_unique), note_unique, notes_variantes[lots, meilleure].unsqueeze(1))
    return masque, note


# ---------------------------------------------------------------- le réseau entier
class _Reseau(nn.Module):
    """Les trois morceaux de SAM 2 qui servent pour une image, sous les noms qu'ils portent dans les poids."""

    def __init__(self, embed_dim: int, num_heads: int, stages, global_att_blocks, window_pos_embed_bkg_spatial_size,
                 window_spec, taille: int = TAILLE, d_model: int = 256, **_):
        super().__init__()
        self.taille = taille
        oeil = _Hiera(embed_dim=embed_dim, num_heads=num_heads, stages=stages, global_att_blocks=global_att_blocks,
                      window_pos_embed_bkg_spatial_size=window_pos_embed_bkg_spatial_size, window_spec=window_spec)
        self.image_encoder = _EncodeurImage(oeil, _Cou(d_model, oeil.channel_list, fpn_top_down_levels=(2, 3)), 1)
        self.no_mem_embed = nn.Parameter(torch.zeros(1, 1, d_model))  # « pas de mémoire » : ajouté aux empreintes
        cases = taille // 16
        self.sam_prompt_encoder = _EncodeurInvites(d_model, (cases, cases), (taille, taille), mask_in_chans=16)
        self.sam_mask_decoder = _DecodeurMasques(d_model, _DeuxSens(depth=2, embedding_dim=d_model, num_heads=8,
                                                                    mlp_dim=2048))


def trier_les_poids(poids: dict) -> tuple[dict, list[str]]:
    """Sépare les nombres du fichier officiel : ceux que nous chargeons, et les noms de ceux que nous laissons (la
    vidéo). Un nom qui n'est ni dans une liste ni dans l'autre arrête tout : on ne laisse rien de côté sans le savoir."""
    gardes, laisses = {}, []
    for nom, valeur in poids.items():
        if nom == _NOM_SEUL or nom.startswith(_UTILISES):
            gardes[nom] = valeur
        elif nom in _LAISSES or nom.startswith(tuple(p for p in _LAISSES if p.endswith("."))):
            laisses.append(nom)
        else:
            raise ValueError(f"SAM 2 : nom inconnu dans le fichier de poids : {nom}")
    return gardes, laisses


def remplir(reseau: _Reseau, poids: dict) -> dict:
    """Charge STRICTEMENT les poids officiels dans le réseau et rend le compte : combien de tableaux de nombres ont
    servi, combien sont laissés et sous quels noms. Deux contrôles en plus de celui de PyTorch : tout ce que nous
    gardons du fichier est entré dans le réseau, et le réseau n'a aucun réglage que le fichier n'a pas rempli."""
    gardes, laisses = trier_les_poids(poids)
    reseau.load_state_dict(gardes, strict=True)
    attendus = set(reseau.state_dict())
    assert set(gardes) == attendus, (sorted(set(gardes) - attendus)[:5], sorted(attendus - set(gardes))[:5])
    prefixes = sorted({n.split(".")[0] for n in laisses})
    return {"utilises": len(gardes), "laisses": len(laisses), "prefixes_laisses": prefixes, "total": len(poids)}


# ---------------------------------------------------------------- les mesures : de la photo au réseau et retour
def boite_vers_reseau(boite, hauteur: int, largeur: int, taille: int = TAILLE) -> np.ndarray:
    """Un rectangle [x0, y0, x1, y1] en pixels de la photo → ses deux coins [[x0, y0], [x1, y1]] en pixels de l'image
    du réseau. La photo est ÉTIRÉE au carré : x et y n'ont pas le même facteur."""
    coins = np.asarray(boite, np.float32).reshape(2, 2)
    return coins * np.array([taille / largeur, taille / hauteur], np.float32)


def boite_vers_photo(coins, hauteur: int, largeur: int, taille: int = TAILLE) -> np.ndarray:
    """L'inverse de `boite_vers_reseau` : rend [x0, y0, x1, y1] en pixels de la photo."""
    coins = np.asarray(coins, np.float32).reshape(2, 2)
    return (coins * np.array([largeur / taille, hauteur / taille], np.float32)).reshape(4)


class Decoupeur:
    """Le réseau chargé, prêt à découper. `preparer` coûte cher (l'œil lit la photo) et se fait UNE fois par photo ;
    `decouper` est léger et se répète pour chaque rectangle."""

    def __init__(self, reseau: _Reseau, appareil: str = "cpu", variante: str = "", compte: dict | None = None):
        self.reseau = reseau.to(appareil).eval()
        self.appareil = appareil
        self.variante = variante
        self.compte = compte or {}  # ce que le chargement a lu et laissé (voir `remplir`)
        self._moyenne = torch.tensor(MOYENNE, device=appareil).view(1, 3, 1, 1)
        self._ecart = torch.tensor(ECART, device=appareil).view(1, 3, 1, 1)
        with torch.no_grad():
            self._places = self.reseau.sam_prompt_encoder.places_de_l_image()  # ne dépend pas de la photo

    @torch.no_grad()
    def preparer(self, rgb: np.ndarray) -> dict:
        """Les « empreintes » d'une photo (H, W, 3, uint8, RGB) : ce que l'œil en a retenu, à garder pour tous les
        rectangles de cette photo."""
        if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
            raise ValueError("SAM 2 : il faut une image (H, W, 3) en uint8, couleurs dans l'ordre rouge, vert, bleu")
        hauteur, largeur = rgb.shape[:2]
        t = self.reseau.taille
        x = torch.from_numpy(np.ascontiguousarray(rgb)).to(self.appareil).permute(2, 0, 1)[None].float() / 255.0
        # Étirement simple au carré, lissé quand on réduit (« antialias ») : c'est le Resize de torchvision.
        x = F.interpolate(x, size=(t, t), mode="bilinear", align_corners=False, antialias=True)
        x = (x - self._moyenne) / self._ecart
        fin0, fin1, gros = self.reseau.image_encoder(x)  # pas de 4, de 8, de 16
        decodeur = self.reseau.sam_mask_decoder
        return {"hauteur": hauteur, "largeur": largeur,
                "empreinte": gros + self.reseau.no_mem_embed.view(1, -1, 1, 1),
                "fines": [decodeur.conv_s0(fin0), decodeur.conv_s1(fin1)]}

    @torch.no_grad()
    def decouper(self, etat: dict, boite, points=None, etiquettes=None) -> dict:
        """Le masque de l'objet désigné par `boite` = [x0, y0, x1, y1] en pixels de la photo (None = points seuls),
        avec si l'on veut des `points` [[x, y], …] et leurs `etiquettes` (1 = dans l'objet, 0 = hors de l'objet).
        Rend {"masque": booléens (H, W) à la taille de la photo, "note": la qualité que le réseau prédit, 0 à 1}."""
        hauteur, largeur = etat["hauteur"], etat["largeur"]
        t = self.reseau.taille
        echelle = np.array([t / largeur, t / hauteur], np.float32)
        xy, marques = [], []
        if boite is not None:  # le rectangle d'abord : deux points, étiquettes 2 et 3
            xy.append(boite_vers_reseau(boite, hauteur, largeur, t))
            marques += [2, 3]
        if points is not None:
            pts = np.asarray(points, np.float32).reshape(-1, 2)
            if etiquettes is None or len(etiquettes) != len(pts):
                raise ValueError("SAM 2 : une étiquette (1 dedans, 0 dehors) par point")
            xy.append(pts * echelle)
            marques += [int(e) for e in etiquettes]
        if not xy:
            raise ValueError("SAM 2 : il faut un rectangle ou des points")
        xy = torch.from_numpy(np.concatenate(xy, 0)).to(self.appareil)[None]
        marques = torch.tensor([marques], dtype=torch.int, device=self.appareil)
        invites, fond = self.reseau.sam_prompt_encoder(xy, marques)
        masques, notes, _ = self.reseau.sam_mask_decoder(etat["empreinte"], self._places, invites, fond, etat["fines"])
        masque, note = choisir_le_masque(masques, notes)
        masque = F.interpolate(masque.float(), (hauteur, largeur), mode="bilinear", align_corners=False)
        return {"masque": (masque[0, 0] > 0.0).cpu().numpy(), "note": float(note[0, 0])}


def charger(variante: str = "large", appareil: str | None = None, dossier: Path | None = None) -> Decoupeur:
    """Le découpeur prêt à servir. variante : « large » (le plus juste, 898 Mo) ou « base_plus » (324 Mo, plus rapide).
    appareil : « cuda » si une carte graphique est disponible, sinon « cpu »."""
    if variante not in VARIANTES:
        raise ValueError(f"SAM 2 : variante inconnue « {variante} » (connues : {', '.join(VARIANTES)})")
    reglages = VARIANTES[variante]
    chemin = Path(dossier) if dossier is not None else dossier_poids()
    chemin = chemin / reglages["fichier"]
    if not chemin.is_file():
        raise FileNotFoundError(f"SAM 2 : poids introuvables : {chemin}")
    if appareil is None:
        appareil = "cuda" if torch.cuda.is_available() else "cpu"
    reseau = _Reseau(**reglages)
    compte = remplir(reseau, torch.load(chemin, map_location="cpu", weights_only=True)["model"])
    return Decoupeur(reseau, appareil, variante, compte)


def decouper_les_boites(decoupeur: Decoupeur, rgb: np.ndarray, boites) -> list[dict]:
    """Commodité : la photo est préparée une fois, puis chaque rectangle est découpé."""
    etat = decoupeur.preparer(rgb)
    return [decoupeur.decouper(etat, boite) for boite in boites]
