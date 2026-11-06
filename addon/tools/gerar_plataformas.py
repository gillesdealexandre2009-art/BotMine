#!/usr/bin/env python3
"""Gera as PLATAFORMAS DE APRESENTAÇÃO (Kitsune e Booster): dois blocos baixos, com degrau e um desenho no topo, para o dono montar
vitrines no spawn (o kit completo sai com /vulpus:kit). Não entram na loja.

Uso, a partir da pasta addon/:   python tools/gerar_plataformas.py        (idempotente)
Escreve: vulpus_bp/blocks/plataforma_{kitsune,booster}.json, vulpus_rp/models/blocks/plataforma.geo.json,
         vulpus_rp/textures/blocks/plataforma_{kitsune,booster}.png, terrain_texture.json e as linhas tile.* dos .lang.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"
TEX = 32  # textura 32x32: topo 16x16 em (0,0) e lateral 16x16 em (16,0)
ESTILOS = [
    # id, nome pt, nome en, emissão de luz
    ("kitsune", "Plataforma Kitsune", "Kitsune Platform", 3),
    ("booster", "Plataforma Booster", "Booster Platform", 5),
]


def escrever(p: Path, conteudo: str | bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(conteudo, bytes):
        p.write_bytes(conteudo)
    else:
        p.write_text(conteudo, encoding="utf-8")


def json_(p: Path, d) -> None:
    escrever(p, json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def misturar(a: tuple, b: tuple, t: float) -> tuple:
    t = max(0.0, min(1.0, t))
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def topo_kitsune() -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    creme, creme2, laranja, escuro = (247, 238, 224), (232, 218, 198), (240, 130, 40), (110, 60, 36)
    for y in range(16):
        for x in range(16):
            d.point((x, y), fill=creme if (x + y) % 2 else creme2)
    d.rectangle([0, 0, 15, 15], outline=escuro)
    d.rectangle([1, 1, 14, 14], outline=laranja)
    # rosto de raposa no centro (orelhas, focinho e olhos)
    d.polygon([(4, 8), (4, 3), (7, 6)], fill=laranja)
    d.polygon([(11, 8), (11, 3), (8, 6)], fill=laranja)
    d.polygon([(4, 7), (11, 7), (9, 12), (6, 12)], fill=laranja)
    d.polygon([(6, 10), (9, 10), (7, 12)], fill=(255, 245, 232))
    d.point((6, 8), fill=escuro)
    d.point((9, 8), fill=escuro)
    d.point((7, 12), fill=escuro)
    return img


def topo_booster() -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    rosa, lilas, escuro = (255, 150, 205), (150, 100, 220), (70, 28, 110)
    for y in range(16):
        for x in range(16):
            t = math.hypot(x - 7.5, y - 7.5) / 11
            d.point((x, y), fill=misturar(rosa, lilas, t))
    d.rectangle([0, 0, 15, 15], outline=escuro)
    d.rectangle([1, 1, 14, 14], outline=(255, 226, 244))
    # estrela ✦ no centro e brilhos nos cantos
    for i in range(1, 6):
        for dx, dy in ((i, 0), (-i, 0), (0, i), (0, -i)):
            d.point((7 + dx, 7 + dy), fill=(255, 255, 255))
            d.point((8 + dx, 8 + dy), fill=(255, 255, 255))
    for dx, dy in ((1, 1), (-1, -1), (2, 2), (-2, -2)):
        d.point((8 + dx, 8 + dy), fill=(255, 236, 248))
        d.point((7 + dx, 7 + dy), fill=(255, 236, 248))
    for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
        d.point((x, y), fill=(255, 255, 255))
    d.rectangle([7, 7, 8, 8], fill=(255, 225, 120))
    return img


def lateral(base: tuple, filete: tuple, claro: tuple) -> Image.Image:
    img = Image.new("RGBA", (16, 16), base + (255,))
    d = ImageDraw.Draw(img)
    for y in range(16):
        for x in range(16):
            if (x * 7 + y * 13) % 11 == 0:
                d.point((x, y), fill=misturar(base, claro, 0.25) + (255,))
    d.line([(0, 0), (15, 0)], fill=claro + (255,))  # fio de luz em cima
    d.line([(0, 3), (15, 3)], fill=filete + (255,))  # filete (a divisa entre os degraus)
    d.line([(0, 15), (15, 15)], fill=misturar(base, (0, 0, 0), 0.4) + (255,))
    return img


def geometria() -> dict:
    """Dois degraus: 16x16x2 embaixo e 14x14x2 em cima. Topo do 2º degrau = desenho (0,0); laterais = (16,0)."""
    def faces(larg: float, alto: float, topo_uv: tuple, topo_tam: tuple) -> dict:
        lado = {"uv": [16, 0], "uv_size": [larg, alto]}
        return {
            "north": lado, "south": lado, "east": lado, "west": lado,
            "up": {"uv": list(topo_uv), "uv_size": list(topo_tam)},
            "down": {"uv": [16, 0], "uv_size": [larg, larg]},
        }
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": "geometry.vulpus_plataforma", "texture_width": TEX, "texture_height": TEX},
            "bones": [{"name": "plataforma", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-8, 0, -8], "size": [16, 2, 16], "uv": faces(16, 2, (16, 0), (16, 16))},
                {"origin": [-7, 2, -7], "size": [14, 2, 14], "uv": faces(14, 2, (1, 1), (14, 14))},
            ]}],
        }],
    }


def bloco(ident: str, luz: int) -> dict:
    caixa = {"origin": [-8, 0, -8], "size": [16, 4, 16]}
    return {
        "format_version": "1.21.100",
        "minecraft:block": {
            "description": {"identifier": f"vulpus:plataforma_{ident}", "menu_category": {"category": "construction"}},
            "components": {
                "minecraft:geometry": "geometry.vulpus_plataforma",
                "minecraft:material_instances": {"*": {"texture": f"vulpus_plataforma_{ident}", "render_method": "opaque", "ambient_occlusion": False, "face_dimming": True}},
                "minecraft:selection_box": caixa,
                "minecraft:collision_box": caixa,
                "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.6},
                "minecraft:destructible_by_explosion": {"explosion_resistance": 3},
                "minecraft:light_emission": luz,
                "minecraft:light_dampening": 0,
            },
        },
    }


def main() -> None:
    json_(RP / "models/blocks/plataforma.geo.json", geometria())
    terrain, nomes_pt, nomes_en = {}, [], []
    for ident, pt, en, luz in ESTILOS:
        topo = topo_kitsune() if ident == "kitsune" else topo_booster()
        lat = lateral((96, 64, 52), (240, 130, 40), (200, 150, 110)) if ident == "kitsune" else lateral((74, 40, 112), (255, 140, 205), (200, 150, 240))
        img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
        img.alpha_composite(topo, (0, 0))
        img.alpha_composite(lat, (16, 0))
        escrever(RP / f"textures/blocks/plataforma_{ident}.png", b"")
        img.save(RP / f"textures/blocks/plataforma_{ident}.png")
        terrain[f"vulpus_plataforma_{ident}"] = {"textures": f"textures/blocks/plataforma_{ident}"}
        json_(BP / f"blocks/plataforma_{ident}.json", bloco(ident, luz))
        nomes_pt.append(f"tile.vulpus:plataforma_{ident}.name={'§6' if ident == 'kitsune' else '§d'}{pt}")
        nomes_en.append(f"tile.vulpus:plataforma_{ident}.name={'§6' if ident == 'kitsune' else '§d'}{en}")
    p = RP / "textures/terrain_texture.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["texture_data"] = {k: v for k, v in d["texture_data"].items() if not k.startswith("vulpus_plataforma_")}
    d["texture_data"].update(terrain)
    json_(p, d)
    for lang, nomes in (("pt_BR", nomes_pt), ("en_US", nomes_en)):
        p = RP / f"texts/{lang}.lang"
        linhas = [l for l in p.read_text(encoding="utf-8").split("\n") if not l.startswith("tile.vulpus:plataforma_")]
        while linhas and not linhas[-1].strip():
            linhas.pop()
        escrever(p, "\n".join(linhas + nomes) + "\n")
    print("ok: plataformas Kitsune e Booster")


if __name__ == "__main__":
    main()
