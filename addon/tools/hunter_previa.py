"""Prévia isométrica do lobby e da floresta do Hunter (desenho aproximado: cada bloco vira um cubo com a cor média da textura).

Uso:
    node tools/hunter_previa.mjs <pasta_json>
    python tools/hunter_previa.py <pasta_json> <pasta_png>

Serve para conferir o desenho (proporção, luz, ponto focal) ANTES de montar no jogo; não substitui olhar no Minecraft. O lobby sai sem o teto
e sem as duas paredes mais perto da câmera (para ver dentro); a floresta sai inteira e também um recorte da praça.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CORES = {
    "deepslate_bricks": (70, 70, 74), "deepslate_tiles": (54, 54, 58), "cracked_deepslate_bricks": (66, 66, 70), "polished_deepslate": (72, 72, 76),
    "deepslate": (80, 80, 84), "polished_blackstone": (53, 48, 56), "dark_oak_planks": (66, 43, 20), "stripped_dark_oak_log": (73, 57, 36),
    "crimson_planks": (101, 48, 70), "moss_block": (89, 109, 45), "mossy_stone_bricks": (115, 121, 105), "mossy_cobblestone": (110, 118, 94),
    "cobblestone": (127, 127, 127), "stone_bricks": (122, 121, 122), "cracked_stone_bricks": (118, 117, 118), "stone": (125, 125, 125),
    "polished_andesite": (132, 134, 133), "stone_brick_slab": (122, 121, 122), "chiseled_stone_bricks": (119, 118, 119), "iron_bars": (140, 142, 146),
    "light_blue_concrete": (36, 137, 199), "red_concrete": (142, 33, 33), "cyan_terracotta": (86, 91, 91), "light_blue_stained_glass": (110, 170, 220),
    "red_stained_glass": (190, 70, 70), "green_stained_glass": (90, 150, 80), "cyan_stained_glass": (90, 170, 180), "sea_lantern": (170, 200, 190),
    "lantern": (255, 190, 90), "soul_lantern": (90, 220, 230), "shroomlight": (240, 146, 70), "crying_obsidian": (60, 20, 100),
    "moss_carpet": (89, 109, 45), "iron_chain": (60, 62, 70), "red_candle": (200, 50, 50), "grass_block": (98, 150, 60), "podzol": (91, 63, 24),
    "coarse_dirt": (119, 85, 59), "dirt": (134, 96, 67), "fern": (80, 130, 50), "short_grass": (90, 140, 55), "oak_log": (109, 85, 50),
    "oak_leaves": (60, 120, 40), "azalea_leaves": (90, 125, 50), "dark_oak_log": (60, 46, 26), "dark_oak_leaves": (30, 80, 30), "birch_log": (216, 215, 210),
    "birch_leaves": (110, 160, 60), "spruce_log": (58, 37, 16), "spruce_leaves": (40, 70, 40), "mossy_cobblestone_wall": (110, 118, 94),
    "brown_mushroom": (150, 110, 80), "red_mushroom": (200, 50, 50),
}
LUZ = {"topo": 1.0, "esq": 0.78, "dir": 0.62}


def cor(t: str) -> tuple[int, int, int]:
    return CORES.get(t, (255, 0, 255))


def desenhar(dados: dict, destino: Path, esc: float, corte, rotulo: str | None = None) -> None:
    blocos = {(x, y, z): t for x, y, z, t in dados["blocos"] if corte(x, y, z)}
    visiveis = [(x, y, z, t) for (x, y, z), t in blocos.items() if (x, y + 1, z) not in blocos or (x + 1, y, z) not in blocos or (x, y, z + 1) not in blocos]
    visiveis.sort(key=lambda b: (b[0] + b[2], b[1], b[0]))
    W, H = 1100, 800
    img = Image.new("RGB", (W, H), (22, 26, 34))
    d = ImageDraw.Draw(img)
    ox, oy = W // 2, H // 2 + 150

    def proj(x: float, y: float, z: float) -> tuple[float, float]:
        return ox + (x - z) * esc, oy + (x + z) * esc * 0.5 - y * esc * 1.15

    for x, y, z, t in visiveis:
        c = cor(t)
        plano = t.endswith(("_slab", "carpet"))
        altura = 0.5 if t.endswith("_slab") else 0.12 if plano else 1.0
        fino = t in ("lantern", "soul_lantern", "fern", "short_grass", "red_candle", "iron_chain", "brown_mushroom", "red_mushroom") or t.endswith("_wall") or t == "iron_bars"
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
    d.text((18, 14), rotulo or m["nome"], fill=(255, 225, 150), font=fonte)
    d.text((18, 44), m["desc"], fill=(220, 220, 230), font=menor)
    img.save(destino)


def main() -> None:
    origem, saida = Path(sys.argv[1]), Path(sys.argv[2])
    saida.mkdir(parents=True, exist_ok=True)
    lobby = json.loads((origem / "lobby.json").read_text(encoding="utf-8"))
    desenhar(lobby, saida / "hunter_lobby.png", 11, lambda x, y, z: y <= 11 and x <= 20 and z <= 20, "Lobby do Hunter (sem teto e sem as paredes leste e sul)")
    floresta = json.loads((origem / "floresta.json").read_text(encoding="utf-8"))
    desenhar(floresta, saida / "hunter_floresta.png", 7, lambda x, y, z: y <= 26, "Floresta silenciosa (inteira)")
    desenhar(floresta, saida / "hunter_praca.png", 18, lambda x, y, z: abs(x) <= 14 and -14 <= z <= 14 and y <= 12, "Praça, portão e câmara de fuga")
    print("ok")


if __name__ == "__main__":
    main()
