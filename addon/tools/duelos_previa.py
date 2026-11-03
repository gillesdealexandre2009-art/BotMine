"""Prévia isométrica das arenas de duelo (desenho aproximado: cada bloco vira um cubo com a cor média da textura).

Uso:
    node tools/duelos_previa.mjs <pasta_json>
    python tools/duelos_previa.py <pasta_json> <pasta_png>

Serve para conferir o desenho (proporção, cobertura, simetria, cenário) ANTES de montar no jogo; não substitui olhar no Minecraft.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CORES = {
    "gold_block": (246, 208, 61), "chiseled_sandstone": (216, 202, 155), "orange_terracotta": (161, 83, 37), "cut_sandstone": (217, 206, 159),
    "sandstone": (216, 203, 155), "smooth_sandstone": (223, 214, 170), "sandstone_slab": (216, 203, 155), "sandstone_wall": (210, 196, 148),
    "red_carpet": (160, 39, 34), "lantern": (255, 200, 90), "soul_lantern": (90, 220, 230), "gilded_blackstone": (80, 60, 40),
    "red_nether_brick": (69, 7, 9), "polished_blackstone": (53, 48, 56), "polished_blackstone_bricks": (48, 42, 49),
    "cracked_polished_blackstone_bricks": (44, 38, 44), "moss_block": (89, 109, 45), "blackstone": (42, 36, 41),
    "polished_blackstone_brick_slab": (48, 42, 49), "polished_blackstone_wall": (53, 48, 56), "stripped_crimson_stem": (137, 57, 90),
    "crimson_planks": (101, 48, 70), "crimson_slab": (101, 48, 70), "blackstone_slab": (42, 36, 41), "cherry_log": (54, 33, 44),
    "cherry_leaves": (229, 172, 194), "pink_petals": (240, 160, 190), "mossy_cobblestone": (110, 118, 94), "cobblestone": (127, 127, 127),
    "coarse_dirt": (119, 85, 59), "grass_block": (98, 150, 60), "dirt": (134, 96, 67), "cracked_stone_bricks": (118, 117, 118),
    "mossy_stone_bricks": (115, 121, 105), "mossy_stone_brick_slab": (115, 121, 105), "fern": (80, 130, 50), "short_grass": (90, 140, 55),
    "oak_log": (109, 85, 50), "oak_leaves": (60, 120, 40), "azalea_leaves_flowered": (110, 130, 70), "azalea": (95, 125, 50),
    "shroomlight": (240, 146, 70), "nether_brick": (44, 21, 26), "cracked_nether_bricks": (40, 20, 24), "chiseled_nether_bricks": (47, 23, 28),
    "nether_brick_fence": (44, 21, 26), "netherrack": (97, 38, 38), "polished_basalt": (88, 88, 92), "basalt": (80, 80, 86), "magma": (142, 63, 31),
    "lava": (230, 100, 20), "crimson_nylium": (130, 31, 31), "crimson_fungus": (160, 40, 30), "crimson_roots": (126, 8, 41),
    "calcite": (223, 224, 220), "polished_diorite": (192, 193, 194), "snow": (249, 254, 254), "stone": (125, 125, 125),
    "spruce_fence": (114, 84, 48), "stripped_spruce_log": (115, 89, 52), "spruce_planks": (114, 84, 48), "packed_ice": (141, 180, 250),
    "snow_layer": (249, 254, 254), "spruce_log": (58, 37, 16), "spruce_leaves": (40, 70, 40), "stone_bricks": (122, 121, 122),
}
LUZ = {"topo": 1.0, "esq": 0.78, "dir": 0.62}
ESC = 6  # pixels por meio bloco


def cor(t: str) -> tuple[int, int, int]:
    return CORES.get(t, (255, 0, 255))


def desenhar(dados: dict, destino: Path) -> None:
    # corte: tira o cenário dos dois lados mais perto da câmera para ver o miolo da arena
    blocos = {(x, y, z): t for x, y, z, t in dados["blocos"] if not (y >= 1 and (x > 22 or z > 22))}
    visiveis = []
    for (x, y, z), t in blocos.items():
        if (x, y + 1, z) not in blocos or (x + 1, y, z) not in blocos or (x, y, z + 1) not in blocos:
            visiveis.append((x, y, z, t))
    visiveis.sort(key=lambda b: (b[0] + b[2], b[1], b[0]))
    W, H = 900, 720
    img = Image.new("RGB", (W, H), (28, 30, 46))
    d = ImageDraw.Draw(img)
    ox, oy = W // 2, H // 2 + 120

    def proj(x: float, y: float, z: float) -> tuple[float, float]:
        return ox + (x - z) * ESC * 1.0, oy + (x + z) * ESC * 0.5 - y * ESC * 1.15

    for x, y, z, t in visiveis:
        c = cor(t)
        plano = t.endswith(("_slab", "carpet", "snow_layer", "pink_petals"))
        altura = 0.5 if t.endswith("_slab") else 0.12 if plano else 1.0
        fino = t in ("lantern", "soul_lantern", "fern", "short_grass", "crimson_fungus", "crimson_roots", "azalea") or t.endswith(("_fence", "_wall"))
        a = 0.3 if fino else 0.0
        x0, x1, z0, z1 = x + a, x + 1 - a, z + a, z + 1 - a
        topo = [proj(x0, y + altura, z0), proj(x1, y + altura, z0), proj(x1, y + altura, z1), proj(x0, y + altura, z1)]
        esq = [proj(x0, y + altura, z1), proj(x1, y + altura, z1), proj(x1, y, z1), proj(x0, y, z1)]
        dir_ = [proj(x1, y + altura, z0), proj(x1, y + altura, z1), proj(x1, y, z1), proj(x1, y, z0)]
        for face, poli in (("esq", esq), ("dir", dir_), ("topo", topo)):
            f = LUZ[face]
            d.polygon(poli, fill=tuple(min(255, int(v * f)) for v in c))
    m = dados["mapa"]
    try:
        fonte = ImageFont.truetype("arial.ttf", 22)
        menor = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        fonte = menor = ImageFont.load_default()
    d.text((18, 14), m["nome"], fill=(255, 225, 150), font=fonte)
    d.text((18, 44), m["desc"], fill=(220, 220, 230), font=menor)
    img.save(destino)


def main() -> None:
    origem, saida = Path(sys.argv[1]), Path(sys.argv[2])
    saida.mkdir(parents=True, exist_ok=True)
    for arq in sorted(origem.glob("*.json")):
        desenhar(json.loads(arq.read_text(encoding="utf-8")), saida / f"duelo_{arq.stem}.png")
        print("ok", arq.stem)


if __name__ == "__main__":
    main()
