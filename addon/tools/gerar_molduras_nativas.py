#!/usr/bin/env python3
"""Gera a camada visual (PELE) das molduras NATIVAS da VULPUS.

A moldura é a do próprio jogo (`minecraft:frame`): ela guarda e desenha o item, gira, solta e tem as regras de sempre. A VULPUS só põe, por
cima dela, uma entidade fina (`vulpus:moldura_pele_<face>`) que desenha a borda e o fundo no tema de cada bandeira (as 13 peles de
`gerar_molduras.py`). Uma entidade por face (6), com a geometria já virada para aquele lado: assim não há rotação de entidade para errar.
A moldura INVISÍVEL é a `minecraft:glow_frame`, escondida no servidor inteiro por um `blocks.json` do resource pack.

Medidas em pixels. A geometria é CENTRADA NO FUNDO da moldura (o fundo fica na origem do modelo) e a entidade é colocada, pelo script, exatamente
onde o fundo da moldura nativa fica (`profundidade do fundo`, abaixo, a partir do centro do bloco, em direção ao apoio). Assim a posição não depende
da convenção de giro do desenho das entidades. O fundo da moldura nativa fica 0,55 px para dentro da face do bloco e a madeira dela tem cerca de
1 px de espessura (medido no jogo; o teto desenha o fundo 0,1 px mais fundo que as outras faces).

Uso, a partir da pasta addon/:   python tools/gerar_molduras_nativas.py     (idempotente)
Escreve: vulpus_bp/entities/moldura_pele_<face>.json, vulpus_rp/{entity/moldura_pele_<face>.entity.json, models/entity/moldura_pele.geo.json,
         render_controllers/moldura_pele.render_controllers.json, textures/vulpus/entidades/moldura_pele_<n>.png, blocks.json}
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from gerar_molduras import ESTILOS, hx  # noqa: E402  (a paleta das 13 peles)

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"

# índice = `facing_direction` da moldura nativa
FACES = ["down", "up", "north", "south", "west", "east"]

# Medidas do modelo canônico (frente para o NORTE; o apoio fica em +z).
AVANCO = 0.12  # a pele fica 0,12 px à frente do fundo da nativa (no mesmo plano, as duas texturas brigariam: z-fighting)
FUNDO_Z = 7.45 - AVANCO  # plano do fundo da pele (o da moldura nativa fica em 7,45)
FUNDO_Z_TETO = 7.35 - AVANCO  # no teto o fundo da nativa fica um pouco mais fundo
ANEL_FRENTE = 6.85  # um pouco à frente da madeira nativa (não briga com ela)
ANEL_FUNDO = 8.0  # até a face do bloco
FORA = 6.05  # meia largura externa do anel (a nativa tem 12 px)
LARG = 1.05  # largura do anel
PLACA = 5.0  # meia largura do fundo (10 x 10 px)
LIP_FORA = 6.95  # meia largura externa do friso de fora (a "moldura" aparenta ter 2 px de borda, em degraus)
LIP_FRENTE = 7.3  # o friso de fora fica um degrau atrás do anel
STUD = 3.0  # lado dos rebites de canto
STUD_FRENTE = 6.45  # os rebites saem à frente do anel
STUD_CENTRO = 6.3  # centro dos rebites (nos cantos)
LADO_TEX = 32  # textura 32x32: quatro blocos de 16x16 (anel, friso, rebite e fundo)
BLOCOS = {"anel": (0, 0), "lip": (16, 0), "stud": (0, 16), "fundo": (16, 16)}


def profundidade_do_fundo(face: str) -> float:
    """Distância, em px, do centro do bloco até o fundo da moldura nativa (em direção ao apoio)."""
    return FUNDO_Z_TETO if face == "down" else FUNDO_Z


def cubos_canonicos(face: str) -> list[tuple[str, tuple[float, float, float], tuple[float, float, float], str]]:
    """(nome, origem, tamanho, material) no modelo canônico, com a origem NO FUNDO da moldura. Ordem: anel (4), friso (4), rebites (4), fundo."""
    z_placa = profundidade_do_fundo(face)
    frente = ANEL_FRENTE - z_placa  # negativo: à frente do fundo
    prof = ANEL_FUNDO - ANEL_FRENTE
    miolo = 2 * FORA - 2 * LARG
    lip_frente = LIP_FRENTE - z_placa
    lip_prof = ANEL_FUNDO - LIP_FRENTE
    lip_larg = LIP_FORA - FORA
    lip_miolo = 2 * FORA
    stud_frente = STUD_FRENTE - z_placa
    stud_prof = ANEL_FUNDO - STUD_FRENTE
    cubos = [
        ("topo", (-FORA, FORA - LARG, frente), (2 * FORA, LARG, prof), "anel"),
        ("base", (-FORA, -FORA, frente), (2 * FORA, LARG, prof), "anel"),
        ("esq", (-FORA, -FORA + LARG, frente), (LARG, miolo, prof), "anel"),
        ("dir", (FORA - LARG, -FORA + LARG, frente), (LARG, miolo, prof), "anel"),
        ("lip_topo", (-LIP_FORA, FORA, lip_frente), (2 * LIP_FORA, lip_larg, lip_prof), "lip"),
        ("lip_base", (-LIP_FORA, -LIP_FORA, lip_frente), (2 * LIP_FORA, lip_larg, lip_prof), "lip"),
        ("lip_esq", (-LIP_FORA, -FORA, lip_frente), (lip_larg, lip_miolo, lip_prof), "lip"),
        ("lip_dir", (FORA, -FORA, lip_frente), (lip_larg, lip_miolo, lip_prof), "lip"),
    ]
    for nome, sx, sy in (("nw", -1, 1), ("ne", 1, 1), ("sw", -1, -1), ("se", 1, -1)):
        cubos.append((f"rebite_{nome}", (sx * STUD_CENTRO - STUD / 2, sy * STUD_CENTRO - STUD / 2, stud_frente), (STUD, STUD, stud_prof), "stud"))
    cubos.append(("fundo", (-PLACA, -PLACA, -0.01), (2 * PLACA, 2 * PLACA, 0.02), "fundo"))
    return cubos


def girar(face: str, p: tuple[float, float, float]) -> tuple[float, float, float]:
    """Leva um ponto do modelo canônico (apoio em +z) para a face pedida (o apoio vai para o lado oposto ao que ela olha)."""
    x, y, z = p
    return {
        "north": (x, y, z),  # olha para o norte (-z); apoio ao sul (+z)
        "south": (-x, y, -z),  # olha para o sul; apoio ao norte
        "west": (z, y, -x),  # olha para oeste (-x); apoio a leste (+x)
        "east": (-z, y, x),  # olha para leste; apoio a oeste
        "up": (x, -z, y),  # olha para cima; apoio embaixo (-y)
        "down": (x, z, -y),  # olha para baixo; apoio em cima (+y)
    }[face]


def caixa(face: str, origem, tamanho) -> tuple[list[float], list[float]]:
    a = girar(face, origem)
    b = girar(face, tuple(origem[i] + tamanho[i] for i in range(3)))
    menor = [round(min(a[i], b[i]), 4) for i in range(3)]
    maior = [round(max(a[i], b[i]), 4) for i in range(3)]
    return menor, [round(maior[i] - menor[i], 4) for i in range(3)]


def uv_do_material(material: str, tamanho) -> dict:
    """Região de cada face: o centro do bloco 16x16 do material, no tamanho da face (sem esticar). `tamanho` = (x, y, z) da caixa final."""
    bx, by = BLOCOS[material]
    dx, dy, dz = tamanho
    dims = {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}
    saida = {}
    for lado, (w, h) in dims.items():
        w, h = min(max(w, 0.02), 16.0), min(max(h, 0.02), 16.0)
        saida[lado] = {"uv": [round(bx + (16 - w) / 2, 3), round(by + (16 - h) / 2, 3)], "uv_size": [round(w, 3), round(h, 3)]}
    return saida
def geometria(face: str) -> dict:
    cubos = []
    for _nome, origem, tamanho, material in cubos_canonicos(face):
        o, s = caixa(face, origem, tamanho)
        cubos.append({"origin": o, "size": s, "uv": uv_do_material(material, s)})
    return {
        "description": {
            "identifier": f"geometry.vulpus.moldura_pele_{face}",
            "texture_width": LADO_TEX,
            "texture_height": LADO_TEX,
            "visible_bounds_width": 2,
            "visible_bounds_height": 2,
            "visible_bounds_offset": [0, 0, 0],
        },
        "bones": [{"name": "pele", "pivot": [0, 0, 0], "cubes": cubos}],
    }


def _mais(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def textura(borda: str, realce: str, sombra: str) -> Image.Image:
    """32x32 em quatro blocos 16x16: anel (claro, com uma linha de incrustação), friso de fora (escuro), rebite de canto e fundo (veludo)."""
    img = Image.new("RGBA", (LADO_TEX, LADO_TEX), (0, 0, 0, 0))
    rnd = random.Random(borda + realce)
    b, r, s = hx(borda), hx(realce), hx(sombra)

    def pintar(bx, by, f):
        for y in range(16):
            for x in range(16):
                img.putpixel((bx + x, by + y), tuple(f(x, y)) + (255,))

    def anel(x, y):  # linha de incrustação no meio (vale para a barra horizontal e a vertical) e pontinhos de luz
        c = b
        if rnd.random() < 0.12:
            c = _mais(b, 1.12)
        if y in (7, 8) or x in (7, 8):
            c = r if (x + y) % 4 else _mais(r, 0.82)
        if y in (6, 9) and x not in (7, 8):
            c = _mais(b, 0.82)
        return c

    def friso(x, y):
        c = _mais(s, 0.9)
        if rnd.random() < 0.15:
            c = _mais(s, 1.12)
        if y in (7, 8) or x in (7, 8):
            c = _mais(b, 0.8) if (x + y) % 3 else _mais(s, 0.65)
        return c

    def rebite(x, y):  # gema de 4x4 no centro do bloco (o rebite mostra o miolo)
        if 6 <= x <= 9 and 6 <= y <= 9:
            if (x, y) in ((7, 7),):
                return (255, 255, 255)
            if x in (7, 8) and y in (7, 8):
                return r
            return _mais(b, 0.85) if (x in (6, 9) and y in (6, 9)) else _mais(r, 0.9)
        return _mais(s, 0.7)

    def fundo(x, y):
        c = _mais(s, 0.34)
        if rnd.random() < 0.1:
            c = _mais(s, 0.42)
        if min(x, y, 15 - x, 15 - y) in (2, 3):
            c = _mais(s, 0.26)
        if (x in (3, 12) and y in (3, 12)) or ((x, y) in ((4, 4), (11, 4), (4, 11), (11, 11))):
            c = _mais(b, 0.55)
        return c

    pintar(*BLOCOS["anel"], anel)
    pintar(*BLOCOS["lip"], friso)
    pintar(*BLOCOS["stud"], rebite)
    pintar(*BLOCOS["fundo"], fundo)
    return img




def escrever(p: Path, conteudo: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(conteudo, encoding="utf-8")


def json_(p: Path, d) -> None:
    escrever(p, json.dumps(d, indent=2, ensure_ascii=False) + "\n")


def entidade_bp(face: str) -> dict:
    return {
        "format_version": "1.26.0",
        "minecraft:entity": {
            "description": {
                "identifier": f"vulpus:moldura_pele_{face}",
                "is_experimental": False,
                "is_summonable": True,
                "is_spawnable": False,
                "properties": {"vulpus:pele": {"type": "int", "range": [0, len(ESTILOS)], "default": 0, "client_sync": True}},
            },
            "components": {
                "minecraft:type_family": {"family": ["vulpus_moldura_pele", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": "no"}},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:persistent": {},
            },
        },
    }


def cliente(face: str) -> dict:
    texturas = {f"p{i}": f"textures/vulpus/entidades/moldura_pele_{i}" for i in range(len(ESTILOS) + 1)}  # p0 = transparente (marcador da invisível)
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"vulpus:moldura_pele_{face}",
                "materials": {"default": "entity_alphatest"},
                "textures": texturas,
                "geometry": {"default": f"geometry.vulpus.moldura_pele_{face}"},
                "render_controllers": ["controller.render.vulpus.moldura_pele"],
            }
        },
    }


def main() -> None:
    json_(RP / "models/entity/moldura_pele.geo.json", {"format_version": "1.12.0", "minecraft:geometry": [geometria(f) for f in FACES]})
    json_(
        RP / "render_controllers/moldura_pele.render_controllers.json",
        {
            "format_version": "1.8.0",
            "render_controllers": {
                "controller.render.vulpus.moldura_pele": {
                    "arrays": {"textures": {"Array.pele": [f"Texture.p{i}" for i in range(len(ESTILOS) + 1)]}},
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Array.pele[query.property('vulpus:pele')]"],
                }
            },
        },
    )
    for face in FACES:
        json_(BP / f"entities/moldura_pele_{face}.json", entidade_bp(face))
        json_(RP / f"entity/moldura_pele_{face}.entity.json", cliente(face))
    for i, (_e, _nome, b, r, s, _preco, _conq) in enumerate(ESTILOS, 1):
        destino = RP / f"textures/vulpus/entidades/moldura_pele_{i}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        textura(b, r, s).save(destino)
    marcador = RP / "textures/vulpus/entidades/moldura_pele_0.png"  # a invisível não desenha nada, mas a entidade-marcador diz que a moldura é da VULPUS
    Image.new("RGBA", (LADO_TEX, LADO_TEX), (0, 0, 0, 0)).save(marcador)
    # a moldura invisível é a brilhante do jogo, sem a madeira (vale para o servidor inteiro; o item continua sendo desenhado pelo jogo)
    json_(RP / "blocks.json", {"glow_frame": {"blockshape": "invisible", "textures": "itemframe_background", "sound": "itemframe"}})
    print(f"ok: {len(FACES)} faces, {len(ESTILOS)} peles")


if __name__ == "__main__":
    main()
