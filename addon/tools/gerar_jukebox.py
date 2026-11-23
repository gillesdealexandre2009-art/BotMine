#!/usr/bin/env python3
"""Gera a JUKEBOX VULPUS (vitrola clássica de 2 blocos de altura, no estilo das jukeboxes dos anos 50: arco de neon laranja e amarelo,
grade verde, painel cromado, vitral verde no pé).

Duas partes, como as máquinas do Arcade: `vulpus:jukebox_baixo` (o item que o jogador coloca) e `vulpus:jukebox_topo` (colocada sozinha
pelo script em cima). A frente do desenho olha para onde o jogador olhava ao colocar (`minecraft:cardinal_direction`).

Uso, a partir de addon/:   python tools/gerar_jukebox.py
Escreve: vulpus_bp/blocks/jukebox_*.json, vulpus_bp/loot_tables/vulpus/jukebox.json, vulpus_rp/models/blocks/jukebox.geo.json,
         vulpus_rp/textures/blocks/jukebox.png, terrain_texture.json e as linhas tile.* dos .lang.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"
TEX = 128

CORES = {
    "madeira": (74, 44, 28), "madeira2": (112, 70, 44), "base": (24, 21, 24), "cromo": (206, 210, 216), "cromo2": (128, 132, 140),
    "laranja": (255, 150, 30), "amarelo": (255, 224, 70), "vermelho": (224, 44, 44), "verde": (90, 255, 160), "vidro": (16, 66, 52),
}
SW = {nome: (i * 4, 120) for i, nome in enumerate(CORES)}
# regiões pintadas à mão (x, y, largura, altura em pixels da textura)
JANELA = (0, 0, 36, 48)   # vitral do pé: 9 x 12 unidades
PAINEL = (40, 0, 36, 32)  # painel de controle: 9 x 8 unidades
GRADE = (80, 0, 36, 20)   # grade do alto-falante: 9 x 5 unidades


def textura() -> Image.Image:
    im = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for nome, (x, y) in SW.items():
        d.rectangle((x, y, x + 3, y + 3), fill=CORES[nome] + (255,))
    # --- vitral verde do pé: moldura cromada em arco, losangos e o disco aceso embaixo
    x0, y0, w, h = JANELA
    d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), fill=CORES["cromo2"] + (255,))
    for yy in range(3, h - 2):
        for xx in range(3, w - 3):
            dentro = True
            if yy < 14:  # arco no topo
                cx, cy, r = w / 2, 14, w / 2 - 3
                dentro = (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
            if dentro:
                brilho = 0.55 + 0.45 * abs(math.sin((xx + yy) * 0.55)) * abs(math.sin((xx - yy) * 0.55))
                d.point((x0 + xx, y0 + yy), fill=(int(30 * brilho), int(190 * brilho + 40), int(110 * brilho + 40), 255))
    d.ellipse((x0 + w / 2 - 8, y0 + 28, x0 + w / 2 + 8, y0 + 44), fill=CORES["cromo"] + (255,))
    d.ellipse((x0 + w / 2 - 6, y0 + 30, x0 + w / 2 + 6, y0 + 42), fill=(120, 255, 190, 255))
    d.ellipse((x0 + w / 2 - 2, y0 + 34, x0 + w / 2 + 2, y0 + 38), fill=(235, 255, 245, 255))
    for xx in (2, w - 3):  # tubos de neon verde dos lados
        d.rectangle((x0 + xx - 1, y0 + 12, x0 + xx, y0 + h - 3), fill=(120, 255, 190, 255))
    # --- painel de controle cromado: visor, botões vermelhos, três botões giratórios e a boca da moeda
    x0, y0, w, h = PAINEL
    d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), fill=CORES["cromo"] + (255,))
    d.rectangle((x0 + 2, y0 + 3, x0 + w - 3, y0 + 9), fill=(30, 36, 34, 255))
    d.rectangle((x0 + 4, y0 + 5, x0 + w - 5, y0 + 7), fill=(150, 255, 190, 255))
    for i in range(6):
        d.rectangle((x0 + 3 + i * 5, y0 + 12, x0 + 5 + i * 5, y0 + 14), fill=CORES["vermelho"] + (255,))
        d.rectangle((x0 + 3 + i * 5, y0 + 16, x0 + 5 + i * 5, y0 + 18), fill=CORES["amarelo"] + (255,))
    for i in range(3):
        d.ellipse((x0 + 7 + i * 8, y0 + 21, x0 + 12 + i * 8, y0 + 26), fill=(40, 40, 44, 255))
        d.point((x0 + 9 + i * 8, y0 + 22), fill=(220, 220, 230, 255))
    d.rectangle((x0 + 14, y0 + 28, x0 + 21, y0 + 29), fill=(36, 36, 40, 255))
    # --- grade do alto-falante: células verde-claras e escuras
    x0, y0, w, h = GRADE
    for yy in range(h):
        for xx in range(w):
            claro = ((xx // 4) + (yy // 3)) % 2 == 0
            d.point((x0 + xx, y0 + yy), fill=((170, 255, 200, 255) if claro else (60, 190, 120, 255)))
    d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), outline=CORES["cromo2"] + (255,))
    return im


def uv_swatch(nome: str) -> dict:
    x, y = SW[nome]
    return {"uv": [x + 1, y + 1], "uv_size": [1, 1]}


def faces(nome: str) -> dict:
    return {f: uv_swatch(nome) for f in ("north", "south", "east", "west", "up", "down")}


def cubo(origem, tam, nome: str, **extra) -> dict:
    f = faces(nome)
    f.update(extra)
    return {"origin": origem, "size": tam, "uv": f}


def pintada(regiao) -> dict:
    x, y, w, h = regiao
    return {"north": {"uv": [x, y], "uv_size": [w, h]}}


def geometrias() -> dict:
    baixo = [{"name": "jukebox", "pivot": [0, 0, 0], "cubes": [
        cubo([-7, 0, -6], [14, 3, 12], "base"),                                # sapata escura
        cubo([-6.5, 3, -5.2], [13, 13, 10.4], "madeira"),                      # corpo
        cubo([-4.5, 3.5, -5.6], [9, 12, 0.5], "cromo2", **pintada(JANELA)),    # vitral verde
        cubo([-6.2, 4, -5.6], [1.2, 11.5, 0.9], "verde"),                      # neon verde esquerdo
        cubo([5.0, 4, -5.6], [1.2, 11.5, 0.9], "verde"),                       # neon verde direito
        cubo([-6.8, 3, -5.0], [0.8, 13, 10], "cromo2"),                        # frisos cromados das laterais
        cubo([6.0, 3, -5.0], [0.8, 13, 10], "cromo2"),
    ]}]
    topo = [{"name": "jukebox", "pivot": [0, 0, 0], "cubes": [
        cubo([-6.5, 0, -5.2], [13, 8, 10.4], "madeira"),                       # corpo do painel
        cubo([-4.5, 0, -5.7], [9, 8, 0.5], "cromo", **pintada(PAINEL)),        # painel de controle
        cubo([-6.8, 0, -5.4], [0.9, 8, 1.0], "laranja"),                       # neon das colunas
        cubo([5.9, 0, -5.4], [0.9, 8, 1.0], "laranja"),
        # coroa em arco (degraus), com o neon amarelo e laranja contornando por fora
        cubo([-7, 8, -5.0], [14, 3, 10], "madeira2"),
        cubo([-6.2, 11, -5.0], [12.4, 2, 10], "madeira2"),
        cubo([-4.8, 13, -5.0], [9.6, 1.5, 10], "madeira2"),
        cubo([-3.0, 14.5, -5.0], [6, 1.0, 10], "madeira2"),
        cubo([-4.5, 8.4, -5.5], [9, 5, 0.5], "cromo2", **pintada(GRADE)),      # grade do alto-falante
        cubo([-7.4, 8, -5.5], [1.0, 3, 1.0], "amarelo"),
        cubo([-6.6, 11, -5.5], [1.0, 2, 1.0], "amarelo"),
        cubo([-5.4, 13, -5.5], [1.0, 1.6, 1.0], "laranja"),
        cubo([-3.6, 14.4, -5.5], [1.0, 1.0, 1.0], "laranja"),
        cubo([-2.6, 15.2, -5.5], [5.2, 0.8, 1.0], "amarelo"),
        cubo([2.6, 14.4, -5.5], [1.0, 1.0, 1.0], "laranja"),
        cubo([4.4, 13, -5.5], [1.0, 1.6, 1.0], "laranja"),
        cubo([5.6, 11, -5.5], [1.0, 2, 1.0], "amarelo"),
        cubo([6.4, 8, -5.5], [1.0, 3, 1.0], "amarelo"),
        cubo([-1.0, 12.2, -5.7], [2.0, 1.4, 0.4], "vermelho"),                 # jóia vermelha no topo
    ]}]
    # o "topo" (parte de cima) começa em y=0 do próprio bloco, que fica a 16 unidades do chão
    return {"format_version": "1.12.0", "minecraft:geometry": [
        {"description": {"identifier": "geometry.vulpus_jukebox_baixo", "texture_width": TEX, "texture_height": TEX}, "bones": baixo},
        {"description": {"identifier": "geometry.vulpus_jukebox_topo", "texture_width": TEX, "texture_height": TEX}, "bones": topo},
    ]}


ROTACOES = {"north": 0, "west": 90, "south": 180, "east": 270}


def bloco(parte: str, menu: bool) -> dict:
    descricao: dict = {"identifier": f"vulpus:jukebox_{parte}", "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]}}}
    if menu:
        descricao["menu_category"] = {"category": "items", "group": "vulpus:itemGroup.name.vulpus_utilitarios"}
    comps = {
        "minecraft:geometry": f"geometry.vulpus_jukebox_{parte}",
        "minecraft:material_instances": {"*": {"texture": "vulpus_jukebox", "render_method": "opaque", "ambient_occlusion": False, "face_dimming": True}},
        "minecraft:selection_box": {"origin": [-7, 0, -7], "size": [14, 16, 14]},
        "minecraft:collision_box": {"origin": [-7, 0, -7], "size": [14, 16, 14]},
        "minecraft:light_emission": 10,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 2.0},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 30},
        "minecraft:map_color": "#8a5a36",
    }
    if parte == "topo":
        comps["minecraft:loot"] = "loot_tables/vulpus/jukebox.json"  # quebrar a parte de cima também devolve a jukebox
    return {
        "format_version": "1.21.100",
        "minecraft:block": {
            "description": descricao, "components": comps,
            "permutations": [{"condition": f"q.block_state('minecraft:cardinal_direction') == '{k}'", "components": {"minecraft:transformation": {"rotation": [0, r, 0]}}}
                             for k, r in ROTACOES.items()],
        },
    }


def escrever(p: Path, conteudo) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(conteudo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    textura().save(RP / "textures" / "blocks" / "jukebox.png")
    escrever(RP / "models" / "blocks" / "jukebox.geo.json", geometrias())
    escrever(BP / "blocks" / "jukebox_baixo.json", bloco("baixo", True))
    escrever(BP / "blocks" / "jukebox_topo.json", bloco("topo", False))
    escrever(BP / "loot_tables" / "vulpus" / "jukebox.json", {"pools": [{"rolls": 1, "entries": [{"type": "item", "name": "vulpus:jukebox_baixo", "weight": 1}]}]})
    tt = RP / "textures" / "terrain_texture.json"
    d = json.loads(tt.read_text(encoding="utf-8"))
    d["texture_data"]["vulpus_jukebox"] = {"textures": "textures/blocks/jukebox"}
    escrever(tt, d)
    for lang, nome in (("pt_BR", "Jukebox Vulpus"), ("en_US", "Vulpus Jukebox")):
        c = RP / "texts" / f"{lang}.lang"
        t = c.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in t else "\n"
        linhas = [x for x in t.replace("\r\n", "\n").split("\n") if not x.startswith("tile.vulpus:jukebox_")]
        while linhas and linhas[-1] == "":
            linhas.pop()
        linhas += [f"tile.vulpus:jukebox_baixo.name={nome}", f"tile.vulpus:jukebox_topo.name={nome}"]
        c.write_bytes((nl.join(linhas) + nl).encode("utf-8"))
    print("jukebox escrita")


if __name__ == "__main__":
    main()
