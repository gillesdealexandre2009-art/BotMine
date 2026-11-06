#!/usr/bin/env python3
"""Gera as MÁQUINAS DE FLIPERAMA do Arcade (blocos de 2 partes: baixo = pé e painel de controle, topo = tela e letreiro).

Três temas: skybound (rosa-pêssego/azul-céu), backrooms (amarelo desbotado), hunter (madeira escura e vermelho). Cada tema tem a sua tela
desenhada em pixel art (cenário do jogo) e o letreiro com o nome. As partes são blocos separados (`vulpus:maquina_<tema>_baixo` e `_topo`),
colocados um sobre o outro pela estrutura do salão; o script do Arcade abre o menu ao interagir com qualquer uma das duas.
Orientação: `minecraft:cardinal_direction` = para onde a FRENTE da máquina olha (o mesmo desenho do bloco Estátua de Raposa).

Uso, a partir da pasta addon/:   python tools/gerar_maquinas.py
Escreve: vulpus_bp/blocks/maquina_*.json, vulpus_rp/models/blocks/maquina.geo.json, vulpus_rp/textures/blocks/maquina_*.png,
         terrain_texture.json e as linhas tile.* dos .lang.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"
TEX = 128

# nome, título do letreiro, corpo, neon, tela_cima, tela_baixo, texto do letreiro, fundo do letreiro, "em breve"?
TEMAS = {
    "skybound": dict(nome="Máquina Skybound", titulo="SKYBOUND", corpo=(236, 226, 250), neon=(255, 140, 190), neon2=(130, 200, 255), painel=(70, 60, 110), letreiro=((255, 190, 200), (150, 210, 255)), texto=(90, 40, 110), breve=False, luz=8),
    "backrooms": dict(nome="Máquina The Backrooms", titulo="THE BACKROOMS", corpo=(196, 178, 104), neon=(240, 220, 120), neon2=(150, 130, 60), painel=(88, 78, 40), letreiro=((222, 204, 120), (190, 170, 90)), texto=(80, 70, 20), breve=True, luz=5),
    "hunter": dict(nome="Máquina The Hunter", titulo="THE HUNTER", corpo=(58, 40, 30), neon=(220, 40, 40), neon2=(60, 110, 60), painel=(30, 24, 22), letreiro=((20, 20, 24), (40, 14, 14)), texto=(230, 50, 50), breve=True, luz=5),
}

# amostras de cor (swatches) no canto da textura: 4x4 px cada, em (x, 100 + ...)
SW = {"corpo": (0, 120), "neon": (8, 120), "neon2": (16, 120), "painel": (24, 120), "botao_a": (32, 120), "botao_b": (40, 120), "escuro": (48, 120), "metal": (56, 120)}
TELA = (0, 0, 40, 32)  # x, y, w, h da tela na textura
LETREIRO = (48, 0, 48, 16)


def hexclaro(c, f):
    return tuple(min(255, int(v * f)) for v in c)


# fonte de pixel 3x5 só para "EM BREVE" (texto de 6 px com antialias vira borrão)
LETRAS = {
    "E": ("111", "100", "111", "100", "111"), "M": ("101", "111", "111", "101", "101"), "B": ("110", "101", "110", "101", "110"),
    "R": ("110", "101", "110", "101", "101"), "V": ("101", "101", "101", "101", "010"), " ": ("000",) * 5,
}


def texto_pixel(d: ImageDraw.ImageDraw, x: int, y: int, texto: str, cor: tuple) -> None:
    for ch in texto:
        for yy, linha in enumerate(LETRAS[ch]):
            for xx, bit in enumerate(linha):
                if bit == "1":
                    d.point((x + xx, y + yy), fill=cor)
        x += 4


def fonte(tam: int) -> ImageFont.ImageFont:
    for nome in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def tela_skybound(d: ImageDraw.ImageDraw, w: int, h: int) -> None:
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((120, 185, 255), (255, 205, 205))))
    rnd = random.Random(3)
    for _ in range(14):
        x, y = rnd.randint(0, w - 1), rnd.randint(0, h // 2)
        d.point((x, y), fill=(255, 255, 255))
    for (cx, cy, r) in ((8, 8, 4), (26, 5, 3), (32, 14, 4), (14, 20, 3)):
        for dx in range(-r, r + 1):
            for dy in range(-r // 2, r // 2 + 1):
                if dx * dx / (r * r) + dy * dy / (max(1, r // 2) ** 2) <= 1:
                    d.point((cx + dx, cy + dy), fill=(255, 255, 255))
    # ilha em gota com cerejeira
    ix, iy = w // 2, h - 9
    for dy in range(0, 7):
        meia = max(0, 9 - dy * 1.4)
        d.line([(ix - meia, iy + dy), (ix + meia, iy + dy)], fill=(110, 80, 60) if dy else (90, 170, 80))
    d.rectangle([ix - 1, iy - 5, ix, iy], fill=(120, 80, 60))
    for (dx, dy) in ((-3, -9), (-2, -8), (0, -9), (1, -8), (2, -9), (-1, -7), (3, -7), (-4, -7), (0, -6)):
        d.point((ix + dx, iy + dy), fill=(255, 170, 205))


def tela_backrooms(d: ImageDraw.ImageDraw, w: int, h: int) -> None:
    d.rectangle([0, 0, w, h], fill=(196, 176, 90))
    # corredor em perspectiva: teto, piso, paredes com listras, luzes fluorescentes
    cx, cy = w // 2, h // 2
    for i in range(0, 12):
        t = i / 12
        x0, y0, x1, y1 = int(cx - (w / 2) * (1 - t)), int(cy - (h / 2) * (1 - t)), int(cx + (w / 2) * (1 - t)), int(cy + (h / 2) * (1 - t))
        cor = tuple(int(c * (0.55 + 0.45 * (1 - t))) for c in (214, 196, 104))
        d.rectangle([x0, y0, x1, y1], outline=cor)
    d.polygon([(0, 0), (w, 0), (cx + 4, cy - 3), (cx - 4, cy - 3)], fill=(222, 214, 150))
    d.polygon([(0, h), (w, h), (cx + 4, cy + 3), (cx - 4, cy + 3)], fill=(150, 124, 60))
    for k in range(-3, 4):
        d.line([(cx + k * 3, cy - 3), (cx + k * 12, 0)], fill=(170, 150, 70))
    for (yy, ww) in ((2, 8), (cy - 5, 4)):
        d.rectangle([cx - ww // 2, yy, cx + ww // 2, yy + 1], fill=(255, 255, 230))
    d.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(40, 34, 14))  # a porta ao fundo


def tela_hunter(d: ImageDraw.ImageDraw, w: int, h: int) -> None:
    for y in range(h):
        t = y / (h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((10, 24, 24), (30, 50, 40))))
    d.ellipse([w - 12, 3, w - 6, 9], fill=(225, 230, 210))
    rnd = random.Random(7)
    for i in range(0, w, 3):
        alt = rnd.randint(8, 18)
        d.polygon([(i, h), (i + 1, h - alt), (i + 2, h)], fill=(6, 12, 10))
    for i in range(0, w, 2):
        d.line([(i, h - 9), (i + 1, h - 9)], fill=(120, 140, 130)) if i % 4 == 0 else None
    d.rectangle([4, h - 5, w - 4, h - 3], fill=(150, 170, 160))  # névoa
    d.ellipse([w // 2 - 1, 8, w // 2 + 1, 9], fill=(235, 40, 40))   # olhos vermelhos entre as árvores
    d.ellipse([w // 2 + 3, 8, w // 2 + 5, 9], fill=(235, 40, 40))


TELAS = {"skybound": tela_skybound, "backrooms": tela_backrooms, "hunter": tela_hunter}


def textura(tema: str, cfg: dict, parte: str) -> Image.Image:
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for nome, (x, y) in SW.items():
        cor = {"corpo": cfg["corpo"], "neon": cfg["neon"], "neon2": cfg["neon2"], "painel": cfg["painel"], "botao_a": (230, 60, 70), "botao_b": (70, 150, 255), "escuro": (18, 16, 24), "metal": (150, 150, 165)}[nome]
        d.rectangle([x, y, x + 6, y + 6], fill=cor + (255,))
    if parte == "topo":
        tx, ty, tw, th = TELA
        tela = Image.new("RGBA", (tw, th), (0, 0, 0, 255))
        TELAS[tema](ImageDraw.Draw(tela), tw, th)
        if cfg["breve"]:
            dt = ImageDraw.Draw(tela)
            dt.rectangle([0, th - 8, tw, th], fill=(0, 0, 0, 255))
            texto_pixel(dt, (tw - 31) // 2, th - 7, "EM BREVE", (255, 255, 255))
        # grade de varredura sutil (cara de monitor antigo)
        px = tela.load()
        for yy in range(0, th, 2):
            for xx in range(tw):
                r, g, b, a = px[xx, yy]
                px[xx, yy] = (int(r * 0.88), int(g * 0.88), int(b * 0.88), a)
        img.paste(tela, (tx, ty))
        lx, ly, lw, lh = LETREIRO
        letreiro = Image.new("RGBA", (lw, lh), (0, 0, 0, 255))
        dl = ImageDraw.Draw(letreiro)
        c1, c2 = cfg["letreiro"]
        for xx in range(lw):
            t = xx / (lw - 1)
            dl.line([(xx, 0), (xx, lh)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))
        dl.rectangle([0, 0, lw - 1, lh - 1], outline=cfg["neon"])
        titulo = cfg["titulo"]
        linhas = [titulo]
        tam = 12
        while tam > 5:
            f = fonte(tam)
            if max(dl.textlength(l, font=f) for l in linhas) <= lw - 6:
                break
            tam -= 1
        if tam <= 6 and " " in titulo:  # título longo: duas linhas
            a, _, b = titulo.partition(" ")
            linhas = [a, b]
            tam = 9
            while tam > 5 and max(dl.textlength(l, font=fonte(tam)) for l in linhas) > lw - 6:
                tam -= 1
        f = fonte(tam)
        altura = len(linhas)
        for i, linha in enumerate(linhas):
            dl.text((lw // 2, int(lh * (i + 0.5) / altura)), linha, fill=cfg["texto"], font=f, anchor="mm")
        img.paste(letreiro, (lx, ly))
    return img


def faces(swatch: str) -> dict:
    x, y = SW[swatch]
    f = {"uv": [x + 1, y + 1], "uv_size": [4, 4]}
    return {k: f for k in ("north", "south", "east", "west", "up", "down")}


def cubo(origem, tam, swatch: str, **extra_faces) -> dict:
    f = faces(swatch)
    f.update(extra_faces)
    return {"origin": origem, "size": tam, "uv": f}


def geometrias() -> dict:
    tx, ty, tw, th = TELA
    lx, ly, lw, lh = LETREIRO
    baixo = [
        {"name": "corpo", "pivot": [0, 0, 0], "cubes": [
            cubo([-6, 2, -6], [12, 14, 12], "corpo"),
            cubo([-6.5, 0, -6.5], [13, 2, 13], "escuro"),
            cubo([-6.1, 5, -6.1], [0.2, 9, 12.2], "neon"),
            cubo([5.9, 5, -6.1], [0.2, 9, 12.2], "neon"),
        ]},
        {"name": "painel", "pivot": [0, 12, -6], "rotation": [-22, 0, 0], "cubes": [
            cubo([-6, 11, -10], [12, 2, 5], "painel"),
            cubo([-3.5, 13, -9], [1, 1.2, 1], "botao_a"), cubo([-1.5, 13, -9], [1, 1.2, 1], "botao_b"),
            cubo([0.5, 13, -9], [1, 1.2, 1], "botao_a"), cubo([2.5, 13, -9], [1, 1.2, 1], "botao_b"),
            cubo([-3.5, 13, -7.4], [1, 1.2, 1], "botao_b"), cubo([-1.5, 13, -7.4], [1, 1.2, 1], "botao_a"),
            cubo([4.5, 13, -8.4], [0.6, 2, 0.6], "metal"), cubo([4.2, 15, -8.7], [1.2, 1.2, 1.2], "botao_a"),
        ]},
    ]
    tela_cara = {"uv": [tx, ty], "uv_size": [tw, th]}
    letreiro_cara = {"uv": [lx, ly], "uv_size": [lw, lh]}
    topo = [
        {"name": "corpo", "pivot": [0, 0, 0], "cubes": [
            cubo([-6, 0, -5], [12, 12, 10], "corpo"),
            cubo([-6.1, 0, -5.1], [0.2, 12, 10.2], "neon"),
            cubo([5.9, 0, -5.1], [0.2, 12, 10.2], "neon"),
            # moldura escura e a tela (cara da frente com o desenho)
            cubo([-5.5, 1.5, -5.4], [11, 9, 0.6], "escuro"),
            cubo([-5, 2, -5.8], [10, 8, 0.6], "escuro", north=tela_cara),
        ]},
        {"name": "letreiro", "pivot": [0, 12, 0], "cubes": [
            cubo([-6.5, 12, -6.5], [13, 4, 13], "corpo", north=letreiro_cara),
            cubo([-6.5, 15.6, -6.5], [13, 0.4, 13], "neon"),
        ]},
    ]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {"description": {"identifier": "geometry.vulpus_maquina_baixo", "texture_width": TEX, "texture_height": TEX}, "bones": baixo},
            {"description": {"identifier": "geometry.vulpus_maquina_topo", "texture_width": TEX, "texture_height": TEX}, "bones": topo},
        ],
    }


def bloco(tema: str, parte: str, luz: int) -> dict:
    caixa = {"origin": [-7, 0, -7], "size": [14, 16, 14]}
    rot = {"north": 0, "west": 90, "south": 180, "east": 270}
    perms = [{"condition": f"q.block_state('minecraft:cardinal_direction') == '{k}'", "components": {"minecraft:transformation": {"rotation": [0, v, 0]}}} for k, v in rot.items()]
    comp = {
        "minecraft:geometry": f"geometry.vulpus_maquina_{parte}",
        "minecraft:material_instances": {"*": {"texture": f"vulpus_maquina_{tema}_{parte}", "render_method": "opaque", "ambient_occlusion": False, "face_dimming": True}},
        "minecraft:selection_box": caixa,
        "minecraft:collision_box": caixa,
        "minecraft:destructible_by_mining": False,
        "minecraft:destructible_by_explosion": False,
        "minecraft:light_dampening": 0,
    }
    if parte == "topo":
        comp["minecraft:light_emission"] = luz
    return {
        "format_version": "1.21.100",
        "minecraft:block": {
            "description": {"identifier": f"vulpus:maquina_{tema}_{parte}", "menu_category": {"category": "construction"}, "traits": {"minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]}}},
            "components": comp,
            "permutations": perms,
        },
    }


def escrever(p: Path, conteudo) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(conteudo, bytes):
        p.write_bytes(conteudo)
    else:
        p.write_text(conteudo, encoding="utf-8")


def json_(p: Path, d) -> None:
    escrever(p, json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    json_(RP / "models/blocks/maquina.geo.json", geometrias())
    terrain, pt, en = {}, [], []
    for tema, cfg in TEMAS.items():
        for parte in ("baixo", "topo"):
            textura(tema, cfg, parte).save(RP / f"textures/blocks/maquina_{tema}_{parte}.png")
            terrain[f"vulpus_maquina_{tema}_{parte}"] = {"textures": f"textures/blocks/maquina_{tema}_{parte}"}
            json_(BP / f"blocks/maquina_{tema}_{parte}.json", bloco(tema, parte, cfg["luz"]))
            sufixo = " (pé)" if parte == "baixo" else " (tela)"
            pt.append(f"tile.vulpus:maquina_{tema}_{parte}.name=§d{cfg['nome']}{sufixo}")
            en.append(f"tile.vulpus:maquina_{tema}_{parte}.name=§d{cfg['nome']}{sufixo}")
    p = RP / "textures/terrain_texture.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["texture_data"] = {k: v for k, v in d["texture_data"].items() if not k.startswith("vulpus_maquina_")}
    d["texture_data"].update(terrain)
    json_(p, d)
    for lang, nomes in (("pt_BR", pt), ("en_US", en)):
        p = RP / f"texts/{lang}.lang"
        linhas = [l for l in p.read_text(encoding="utf-8").split("\n") if not l.startswith("tile.vulpus:maquina_")]
        while linhas and not linhas[-1].strip():
            linhas.pop()
        escrever(p, "\n".join(linhas + nomes) + "\n")
    # prévia das telas e letreiros (conferir o desenho sem abrir o jogo)
    prev = Image.new("RGBA", (3 * 180, 140), (30, 28, 40, 255))
    for i, tema in enumerate(TEMAS):
        t = textura(tema, TEMAS[tema], "topo")
        tela = t.crop((0, 0, 40, 32)).resize((160, 128), Image.NEAREST)
        let = t.crop((48, 0, 96, 16)).resize((144, 48), Image.NEAREST)
        prev.alpha_composite(tela, (i * 180 + 10, 6))
        prev.alpha_composite(let, (i * 180 + 10, 88)) if False else None
    prev.save(Path(__file__).resolve().parent / "construcao" / ".saida" / "maquinas_telas.png") if (Path(__file__).resolve().parent / "construcao" / ".saida").exists() else None
    print("ok: 3 máquinas (6 blocos)")


if __name__ == "__main__":
    main()
