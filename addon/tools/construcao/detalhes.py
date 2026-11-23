"""Blocos pequenos e finos como geometria EXATA (em pixels de textura, 0..16), para o renderizador `camera.py`.

A grade do raycast tem 4 células por bloco; tocha (2 px), corrente (3 px), vidraça (2 px), tapete (1 px) e planta em cruz não cabem nela.
Aqui cada um vira uma lista de primitivas (caixas e planos cruzados) com a textura oficial e é desenhado por cima da imagem, com teste de
profundidade contra o que o raycast principal já achou (ver `camera._sobrepor`).

Primitivas:
  Caixa(x0,y0,z0,x1,y1,z1, faces, emissivo, mistura)   caixa alinhada aos eixos, em px do bloco
  Cruz(face)                                              dois planos diagonais (planta)
  faces = {"up": Face, "down": Face, "side": Face}
  Face(tex, modo="bloco"|"caixa", corte=(u0, v0, larg, alt))
      modo "bloco": a textura é lida pela posição dentro do BLOCO (como o jogo faz em tocha, escada de mão, tapete);
      modo "caixa": a textura é esticada sobre a face da caixa, opcionalmente só no recorte `corte` (lanterna, corrente).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from construcao.texturas_mc import _imagem, faces as _faces_mc


@dataclass
class Face:
    tex: np.ndarray                      # 16x16x4 float 0..1
    modo: str = "bloco"
    corte: tuple[int, int, int, int] | None = None


@dataclass
class Caixa:
    x0: float
    y0: float
    z0: float
    x1: float
    y1: float
    z1: float
    faces: dict[str, Face]
    emissivo: bool = False
    mistura: bool = False                # vidraça: mistura com o que está atrás em vez de recortar


@dataclass
class Cruz:
    face: Face
    brilho: float = 0.95


@dataclass
class Detalhe:
    pos: tuple[int, int, int]
    prims: list = field(default_factory=list)


NOVOS = {"chest", "trapped_chest", "ender_chest", "bed", "flower_pot", "lever", "campfire", "soul_campfire", "cake", "cactus", "enchanting_table",
         "wall_banner", "standing_banner", "skull", "skeleton_skull", "zombie_head", "creeper_head", "player_head", "dragon_head", "wither_skeleton_skull",
         "wooden_door", "iron_door", "rail", "golden_rail", "detector_rail", "activator_rail"}
INVISIVEIS = ("light_block", "barrier", "structure_void", "structure_block", "allow", "deny", "border_block", "jigsaw", "air")
FLORES = {"dandelion", "poppy", "blue_orchid", "allium", "azure_bluet", "red_tulip", "orange_tulip", "white_tulip", "pink_tulip", "oxeye_daisy",
          "cornflower", "lily_of_the_valley", "wither_rose", "torchflower", "sunflower", "lilac", "rose_bush", "peony", "double_plant",
          "yellow_flower", "red_flower", "short_grass", "tall_grass", "fern", "large_fern", "deadbush", "dead_bush", "red_mushroom",
          "brown_mushroom", "wheat", "carrots", "potatoes", "beetroot", "sweet_berry_bush", "reeds", "sugar_cane", "nether_sprouts",
          "bamboo_sapling", "sea_pickle", "pitcher_crop", "torchflower_crop", "hanging_roots", "spore_blossom", "short_dry_grass", "tall_dry_grass",
          "bush", "firefly_bush", "cactus_flower", "azalea", "flowering_azalea", "double_plant_upper", "web", "amethyst_cluster", "large_amethyst_bud",
          "medium_amethyst_bud", "small_amethyst_bud", "pointed_dripstone", "cave_vines", "cave_vines_head_with_berries", "cave_vines_body_with_berries",
          "glow_berries", "weeping_vines", "twisting_vines", "bamboo"}
TOCHAS = ("torch", "redstone_torch", "soul_torch", "copper_torch", "colored_torch")
PLACAS = ("pressure_plate",)


def _eh_cruz(n: str) -> bool:
    if n in FLORES:
        return True
    return n.endswith(("_sapling", "_tulip", "_roots", "_fungus", "_mushroom", "_propagule")) and "block" not in n


def eh_detalhe(n: str) -> bool:
    if n in INVISIVEIS or n.startswith("light_block"):
        return True
    if _eh_cruz(n) or n.endswith("torch") or "torch" in n.split("_"):
        return True
    if n in NOVOS or n.endswith(("_wall_sign", "_standing_sign", "_chest", "_door", "_trapdoor", "rail")) or n in ("chest", "wall_sign", "standing_sign", "rail"):
        return True
    return (n.endswith(("glass_pane", "_pane")) or n in ("iron_bars", "glass_pane", "chain", "iron_chain", "lantern", "soul_lantern", "ladder", "end_rod",
            "moss_carpet", "snow_layer", "vine", "glow_lichen") or n.endswith(("_carpet", "_candle", "_pressure_plate", "copper_chain")) or n == "candle")


def _ou(*opcoes):
    """Primeiro que não é None (com arrays numpy `a or b` NÃO funciona: 'truth value is ambiguous')."""
    for o in opcoes:
        if o is not None:
            return o
    return None


def _tex(nome: str, face: str = "side") -> np.ndarray | None:
    f = _faces_mc(nome)
    return None if f is None else f[face]


def _png(caminho: str) -> np.ndarray | None:
    im = _imagem(caminho)
    return None if im is None else np.asarray(im, dtype=np.float32) / 255.0


def _bbox_opaco(tex: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(tex[..., 3] > 0.4)
    if len(xs) == 0:
        return (0, 0, 16, 16)
    return int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)


def _solida(cor, escuro: float = 1.0) -> np.ndarray:
    a = np.ones((16, 16, 4), np.float32)
    a[..., :3] = np.array(cor, np.float32) / 255.0 * escuro
    return a


def _tres(face: Face) -> dict[str, Face]:
    return {"up": face, "down": face, "side": face}


def primitivas(n: str, props: dict, pos: tuple[int, int, int], blocos: dict, solidos: set, nome_de) -> list:
    """Primitivas do bloco `n` em `pos` (lista vazia = nada para desenhar)."""
    if n in INVISIVEIS or n.startswith("light_block"):
        return []
    x, y, z = pos

    if "torch" in n.split("_") or n.endswith("torch"):
        t = _ou(_tex(n), _png("textures/blocks/torch_on"))
        if t is None:
            return []
        return [Caixa(7, 0, 7, 9, 10, 9, _tres(Face(t)), emissivo=True)]

    if _eh_cruz(n):
        t = _tex(n)
        if t is None:
            return []
        return [Cruz(Face(t, "bloco"))]

    if n in ("lantern", "soul_lantern"):
        lit = _png("textures/blocks/" + ("soul_lantern" if n == "soul_lantern" else "lantern"))
        if lit is None:
            return []
        pend = props.get("hanging") is True
        dy = 1 if pend else 0
        corpo = Face(lit, "caixa", (0, 2, 6, 7))
        topo = Face(lit, "caixa", (0, 9, 6, 6))
        lateral_cap = Face(_solida((58, 60, 70)), "caixa")
        return [
            Caixa(5, 0 + dy, 5, 11, 7 + dy, 11, {"up": topo, "down": topo, "side": corpo}, emissivo=True),
            Caixa(6, 7 + dy, 6, 10, 9 + dy, 10, _tres(lateral_cap)),
            Caixa(7.5, 9 + dy, 7.5, 8.5, 10 + dy, 8.5, _tres(lateral_cap)),
        ]

    if n in ("chain", "iron_chain", "copper_chain") or n.endswith("_chain"):
        a = _png("textures/blocks/chain1")
        b = _ou(_png("textures/blocks/chain2"), a)
        if a is None:
            return []
        eixo = props.get("pillar_axis", "y")
        fa, fb = Face(a, "caixa", (0, 0, 3, 16)), Face(b, "caixa", (0, 0, 3, 16))
        if eixo == "y":
            return [Caixa(6.5, 0, 7.8, 9.5, 16, 8.2, _tres(fa)), Caixa(7.8, 0, 6.5, 8.2, 16, 9.5, _tres(fb))]
        if eixo == "x":
            return [Caixa(0, 6.5, 7.8, 16, 9.5, 8.2, _tres(fa)), Caixa(0, 7.8, 6.5, 16, 8.2, 9.5, _tres(fb))]
        return [Caixa(6.5, 7.8, 0, 9.5, 8.2, 16, _tres(fa)), Caixa(7.8, 6.5, 0, 8.2, 9.5, 16, _tres(fb))]

    if n == "end_rod":
        return [Caixa(7, 0, 7, 9, 16, 9, _tres(Face(_solida((250, 245, 255)))), emissivo=True)]

    if n == "ladder":
        t = _tex(n)
        if t is None:
            return []
        d = int(props.get("facing_direction", 2))
        caixa = {2: (0, 0, 15, 16, 16, 16), 3: (0, 0, 0, 16, 16, 1), 4: (15, 0, 0, 16, 16, 16), 5: (0, 0, 0, 1, 16, 16)}.get(d, (0, 0, 15, 16, 16, 16))
        return [Caixa(*caixa, _tres(Face(t)))]

    if n.endswith("_carpet") or n == "moss_carpet" or n == "carpet":
        t = _tex(n)
        return [Caixa(0, 0, 0, 16, 1, 16, _tres(Face(t)))] if t is not None else []

    if n == "snow_layer":
        t = _ou(_tex("snow"), _tex("snow_block"))
        alt = (int(props.get("height", 0)) + 1) * 2
        return [Caixa(0, 0, 0, 16, alt, 16, _tres(Face(t)))] if t is not None else []

    if n.endswith("pressure_plate"):
        t = _tex(n)
        return [Caixa(1, 0, 1, 15, 1, 15, _tres(Face(t)))] if t is not None else []

    if n == "candle" or n.endswith("_candle"):
        t = _tex(n)
        if t is None:
            return []
        qtd = int(props.get("candles", 0)) + 1
        f = Face(t, "caixa", _bbox_opaco(t))
        base = [(7, 7)] if qtd == 1 else [(5, 7), (9, 7)] if qtd == 2 else [(5, 5), (9, 7), (6, 9)] if qtd == 3 else [(5, 5), (9, 5), (5, 9), (9, 9)]
        return [Caixa(a, 0, b, a + 2, 6, b + 2, _tres(f), emissivo=props.get("lit") is True) for a, b in base]

    if n.endswith("glass_pane") or n.endswith("_pane") or n == "iron_bars":
        t = _tex(n)
        if t is None:
            return []
        borda = _tex("glass_pane_top") if "glass" in n else t
        f = Face(t)
        topo = Face(borda if borda is not None else t, "caixa")
        faces = {"up": topo, "down": topo, "side": f}
        mistura = "glass" in n
        familia = lambda nn: nn.endswith("glass_pane") or nn.endswith("_pane") or nn == "iron_bars"  # noqa: E731
        prims = [Caixa(7, 0, 7, 9, 16, 9, faces, mistura=mistura)]
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = (x + dx, y, z + dz)
            if v in blocos and (familia(nome_de(blocos[v])) or v in solidos):
                if dx:
                    prims.append(Caixa(9 if dx > 0 else 0, 0, 7, 16 if dx > 0 else 7, 16, 9, faces, mistura=mistura))
                else:
                    prims.append(Caixa(7, 0, 9 if dz > 0 else 0, 9, 16, 16 if dz > 0 else 7, faces, mistura=mistura))
        return prims

    if n in ("vine", "glow_lichen"):
        t = _tex(n)
        if t is None:
            return []
        bits = int(props.get("vine_direction_bits", props.get("multi_face_direction_bits", 0)))
        lados = {1: (0, 0, 15, 16, 16, 16), 2: (0, 0, 0, 1, 16, 16), 4: (0, 0, 0, 16, 16, 1), 8: (15, 0, 0, 16, 16, 16)}
        sel = [v for k, v in lados.items() if bits & k] or [lados[4]]
        return [Caixa(*c, _tres(Face(t))) for c in sel]
    # ---- peças maiores/irregulares --------------------------------------------------------------------------------------------
    madeira = lambda: _ou(_tex("oak_planks"), _tex("planks_oak"))  # noqa: E731

    def planks_de(nome_bloco: str):
        tipo = nome_bloco.replace("_wall_sign", "").replace("_standing_sign", "").replace("wall_sign", "oak").replace("standing_sign", "oak")
        return _ou(_tex(f"{tipo}_planks"), madeira())

    if n in ("chest", "trapped_chest", "ender_chest") or n.endswith("_chest"):
        t = _tex("obsidian") if n == "ender_chest" else madeira()
        if t is None:
            return []
        escuro = np.clip(t * np.array([0.82, 0.82, 0.82, 1.0], np.float32), 0, 1)
        return [Caixa(1, 0, 1, 15, 14, 15, {"up": Face(t), "down": Face(escuro), "side": Face(escuro)})]

    if n == "bed":
        topo = _ou(_tex("red_wool"), _tex("wool_colored_red"))
        lado = madeira()
        if topo is None or lado is None:
            return []
        return [Caixa(0, 3, 0, 16, 9, 16, {"up": Face(topo), "down": Face(lado), "side": Face(lado)}), Caixa(0, 0, 0, 3, 3, 3, _tres(Face(lado))),
                Caixa(13, 0, 13, 16, 3, 16, _tres(Face(lado)))]

    if n == "flower_pot":
        t = _ou(_tex("flower_pot"), _tex("terracotta"), _tex("hardened_clay"))
        return [Caixa(5, 0, 5, 11, 6, 11, _tres(Face(t)))] if t is not None else []

    if n == "lever":
        base, cabo = _tex("cobblestone"), madeira()
        if base is None or cabo is None:
            return []
        return [Caixa(5, 0, 4, 11, 3, 12, _tres(Face(base))), Caixa(7, 3, 7, 9, 11, 9, _tres(Face(cabo)))]

    if n in ("campfire", "soul_campfire"):
        f = _faces_mc(n)
        if f is None:
            return []
        return [Caixa(0, 0, 0, 16, 7, 16, {"up": Face(f["up"]), "down": Face(f["down"]), "side": Face(f["side"])})]

    if n == "cake":
        f = _faces_mc("cake")
        return [Caixa(1, 0, 1, 15, 8, 15, {"up": Face(f["up"]), "down": Face(f["down"]), "side": Face(f["side"])})] if f else []

    if n == "cactus":
        f = _faces_mc("cactus")
        return [Caixa(1, 0, 1, 15, 16, 15, {"up": Face(f["up"]), "down": Face(f["down"]), "side": Face(f["side"])})] if f else []

    if n == "enchanting_table":
        f = _faces_mc("enchanting_table")
        return [Caixa(0, 0, 0, 16, 12, 16, {"up": Face(f["up"]), "down": Face(f["down"]), "side": Face(f["side"])})] if f else []

    if n.endswith("wall_sign"):
        t = planks_de(n)
        d = int(props.get("facing_direction", 2))
        caixa = {2: (0, 4.5, 14, 16, 12.5, 16), 3: (0, 4.5, 0, 16, 12.5, 2), 4: (14, 4.5, 0, 16, 12.5, 16), 5: (0, 4.5, 0, 2, 12.5, 16)}.get(d, (0, 4.5, 14, 16, 12.5, 16))
        return [Caixa(*caixa, _tres(Face(t)))] if t is not None else []

    if n.endswith("standing_sign"):
        t = planks_de(n)
        if t is None:
            return []
        return [Caixa(0, 8, 7, 16, 16, 9, _tres(Face(t))), Caixa(7, 0, 7, 9, 8, 9, _tres(Face(t)))]

    if n.endswith("rail") or n == "rail":
        f = _faces_mc(n)
        return [Caixa(0, 0, 0, 16, 1, 16, _tres(Face(f["up"])))] if f else []

    if n in ("wooden_door", "iron_door") or n.endswith("_door"):
        f = _faces_mc(n)
        if f is None:
            return []
        tex = f["down"] if props.get("upper_block_bit") is not True else f["side"]  # blocks.json: down = parte de baixo, side = parte de cima
        # a porta fica no plano da parede: se há parede em x (vizinhos leste/oeste sólidos) o painel é fino em z, senão fino em x
        parede_x = ((x + 1, y, z) in solidos) or ((x - 1, y, z) in solidos)
        parede_z = ((x, y, z + 1) in solidos) or ((x, y, z - 1) in solidos)
        fino_em_z = parede_x or not parede_z
        if props.get("open_bit") is True:
            fino_em_z = not fino_em_z
        face = Face(tex)
        return [Caixa(0, 0, 6.5, 16, 16, 9.5, _tres(face))] if fino_em_z else [Caixa(6.5, 0, 0, 9.5, 16, 16, _tres(face))]

    if n.endswith("_trapdoor") or n == "trapdoor":
        f = _faces_mc(n)
        if f is None:
            return []
        face = Face(f["up"])
        topo = props.get("upside_down_bit") is True
        if props.get("open_bit") is True:
            d = int(props.get("direction", 0))
            caixa = {0: (13, 0, 0, 16, 16, 16), 1: (0, 0, 0, 3, 16, 16), 2: (0, 0, 13, 16, 16, 16), 3: (0, 0, 0, 16, 16, 3)}.get(d, (0, 0, 0, 16, 16, 3))
        else:
            caixa = (0, 13, 0, 16, 16, 16) if topo else (0, 0, 0, 16, 3, 16)
        return [Caixa(*caixa, _tres(face))]
    return []
