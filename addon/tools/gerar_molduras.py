#!/usr/bin/env python3
"""Gera as MOLDURAS da VULPUS: a invisível (todos os membros) e as 12 Kitsune, uma para cada tema de bandeira.

A moldura é uma entidade (`vulpus:moldura`) que segura o item na mão e fica presa na parede. A invisível não mostra borda nenhuma
quando tem item (só o item aparece) e mostra um contorno fraquinho quando está vazia, para dar para achar. As Kitsune têm borda com a
paleta de cada estilo de bandeira.

Uso, a partir da pasta addon/:   python tools/gerar_molduras.py        (idempotente; reescreve os arquivos abaixo)
Escreve: vulpus_bp/entities/moldura.json, vulpus_bp/items/moldura_*.json, vulpus_bp/recipes/moldura_invisivel.json,
         vulpus_rp/entity/moldura.entity.json, vulpus_rp/models/entity/moldura.geo.json, vulpus_rp/render_controllers/moldura.render_controllers.json,
         vulpus_rp/textures/vulpus/{entidades,itens}/moldura_*.png, vulpus_rp/textures/item_texture.json, vulpus_rp/texts/*.lang e
         vulpus_bp/scripts/textos/loja_molduras.js (catálogo da loja e dos estilos).
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"

# estilo (igual a ESTILOS_BANDEIRA em cla_dados.js, na mesma ordem) -> (nome, borda, realce, sombra, preço, conquista exigida)
ESTILOS = [
    ("caudas", "Nove Caudas", "#F3F1F7", "#FFFFFF", "#C9C2E0", 1500, ""),
    ("sakura", "Sakura", "#F29BBC", "#FFD4E4", "#C96A92", 1500, ""),
    ("lunar", "Lunar", "#B8C4E8", "#E8EEFF", "#6E7BA8", 1800, ""),
    ("espirito", "Espírito", "#3E7BE0", "#8FE7FF", "#1E3F8F", 2200, ""),
    ("brasa", "Brasa", "#E8642A", "#FFC25A", "#8E2A10", 2600, "procurado_2"),
    ("aurora", "Aurora", "#3FD6B0", "#C58BFF", "#1D7A6B", 2400, ""),
    ("estelar", "Estelar", "#2B2F6B", "#FFE27A", "#14173D", 3200, "procurado_3"),
    ("sombra", "Sombra", "#4A2A70", "#E04BFF", "#22123A", 2600, "procurado_1"),
    ("ditadora", "Ditadora", "#FFB36B", "#FFF0D6", "#C77B3A", 3000, "passos"),
    ("amanhecer", "Amanhecer", "#FF9F7A", "#FFE08A", "#C25E4A", 1800, ""),
    ("mare", "Maré", "#2F9BD8", "#BFF0FF", "#175C8A", 1800, ""),
    ("nevasca", "Nevasca", "#CFE9F7", "#FFFFFF", "#7FA9C4", 1800, ""),
    # exclusiva de Booster (sem bandeira correspondente): só a loja vende, e só para quem tem a tag vulpus:booster
    ("booster", "Booster", "#FF7EB6", "#FFD6E8", "#B83F78", 800, ""),
]
PRECO_INVISIVEL_CRAFT = "frame + glass_pane (sem custo em Caudas)"
TEX = 64  # lado da textura da entidade (box UV)

# cubos da borda: (nome, origem, tamanho, uv)
PROF = 1.2
CUBOS = [
    ("topo", (-8, 14, -PROF / 2), (16, 2, PROF), (0, 0)),
    ("base", (-8, 0, -PROF / 2), (16, 2, PROF), (0, 8)),
    ("esq", (-8, 2, -PROF / 2), (2, 12, PROF), (0, 16)),
    ("dir", (6, 2, -PROF / 2), (2, 12, PROF), (0, 32)),
]
# AJUSTE DA MÃO: onde o item segurado aparece em relação à moldura (único lugar para acertar depois de ver no jogo)
ITEM_POS = (0, 8, 0.2)
ITEM_ROT = (0, 0, 0)
ITEM_ESCALA = 1.0


def hx(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def escrever(p: Path, conteudo: str | bytes) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(conteudo, bytes):
        p.write_bytes(conteudo)
    else:
        p.write_text(conteudo, encoding="utf-8")


def json_(p: Path, d) -> None:
    escrever(p, json.dumps(d, indent=2, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ geometria
def geometria() -> dict:
    cubos = []
    for _, o, s, uv in CUBOS:
        cubos.append({"origin": list(o), "size": list(s), "uv": list(uv)})
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [
            {
                "description": {"identifier": "geometry.vulpus.moldura", "texture_width": TEX, "texture_height": TEX, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0.5, 0]},
                "bones": [
                    {"name": "root", "pivot": [0, 0, 0]},
                    {"name": "borda", "parent": "root", "pivot": [0, 8, 0], "cubes": cubos},
                    # o item segurado sai deste osso (nome que o jogo usa para a mão direita)
                    {"name": "rightArm", "parent": "root", "pivot": [0, 8, 0], "rotation": [0, 0, 0]},
                    {"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_POS), "rotation": list(ITEM_ROT)},
                ],
            }
        ],
    }


# ------------------------------------------------------------------ texturas
def textura_borda(borda: str, realce: str, sombra: str, vazia: bool) -> Image.Image:
    """Textura 64x64 dos cubos da borda. `vazia`: contorno cinza clarinho e quase transparente (moldura invisível sem item)."""
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rnd = random.Random(borda + realce)
    b, r, s = hx(borda), hx(realce), hx(sombra)
    alfa = 70 if vazia else 255
    for _, _, (w, h, p), (u, v) in CUBOS:
        # área do box UV: (2p + 2w) x (p + h)
        W, H = int(2 * p + 2 * w) + 2, int(p + h) + 2
        for y in range(H):
            for x in range(W):
                t = y / max(H - 1, 1)
                cor = tuple(int(b[i] * (1 - t * 0.25) + s[i] * t * 0.25) for i in range(3))
                if rnd.random() < 0.10:
                    cor = tuple(min(255, c + 14) for c in cor)
                if y == 0 or x == 0:
                    cor = r  # fio de luz na quina
                if vazia:
                    cor = (190, 190, 200)
                d.point((int(u) + x, int(v) + y), fill=cor + (alfa,))
    return img


def icone_item(borda: str, realce: str, sombra: str, invisivel: bool) -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    b, r, s = hx(borda), hx(realce), hx(sombra)
    if invisivel:
        d.rectangle([2, 2, 13, 13], outline=(200, 205, 220, 255))
        d.rectangle([3, 3, 12, 12], fill=(200, 215, 240, 70))
        d.line([(3, 4), (6, 3)], fill=(255, 255, 255, 230))
        d.line([(9, 12), (12, 9)], fill=(255, 255, 255, 160))
        return img
    d.rectangle([1, 1, 14, 14], fill=s + (255,))
    d.rectangle([2, 2, 13, 13], fill=b + (255,))
    d.rectangle([4, 4, 11, 11], fill=(30, 28, 40, 255))
    d.rectangle([4, 4, 11, 11], outline=s + (255,))
    d.line([(2, 2), (13, 2)], fill=r + (255,))
    d.line([(2, 2), (2, 13)], fill=r + (255,))
    d.point((7, 7), fill=r + (255,))
    d.point((8, 8), fill=r + (200,))
    return img


# ------------------------------------------------------------------ arquivos
def main() -> None:
    json_(RP / "models/entity/moldura.geo.json", geometria())

    texturas = {"t0": "textures/vulpus/entidades/moldura_0", "tv": "textures/vulpus/entidades/moldura_vazia"}
    for i, (_, _, b, r, s, _, _) in enumerate(ESTILOS, 1):
        texturas[f"t{i}"] = f"textures/vulpus/entidades/moldura_{i}"
        textura_borda(b, r, s, False).save(RP / f"textures/vulpus/entidades/moldura_{i}.png")
    textura_borda("#C8C8D4", "#FFFFFF", "#9A9AA8", True).save(RP / "textures/vulpus/entidades/moldura_vazia.png")
    Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0)).save(RP / "textures/vulpus/entidades/moldura_0.png")  # invisível com item: nada

    json_(RP / "entity/moldura.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "vulpus:moldura",
                "materials": {"default": "entity_alphatest"},
                "textures": texturas,
                "geometry": {"default": "geometry.vulpus.moldura"},
                "render_controllers": ["controller.render.vulpus.moldura"],
            }
        },
    })
    # a textura vem do estilo (0 = invisível) e, na invisível sem item, do contorno fraquinho
    arranjo = ["Texture.t0"] + [f"Texture.t{i}" for i in range(1, len(ESTILOS) + 1)]
    json_(RP / "render_controllers/moldura.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {
            "controller.render.vulpus.moldura": {
                "arrays": {"textures": {"Array.estilo": arranjo}},
                "geometry": "Geometry.default",
                "materials": [{"*": "Material.default"}],
                "textures": ["query.property('vulpus:estilo') == 0 && query.property('vulpus:vazia') ? Texture.tv : Array.estilo[query.property('vulpus:estilo')]"],
            }
        },
    })

    json_(BP / "entities/moldura.json", {
        "format_version": "1.26.0",
        "minecraft:entity": {
            "description": {
                "identifier": "vulpus:moldura",
                "is_experimental": False,
                "is_summonable": True,
                "is_spawnable": False,
                "properties": {
                    "vulpus:estilo": {"type": "int", "range": [0, len(ESTILOS)], "default": 0, "client_sync": True},
                    "vulpus:vazia": {"type": "bool", "default": True, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["vulpus_moldura", "inanimate"]},
                "minecraft:collision_box": {"width": 0.9, "height": 0.9},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": {"cause": "all", "deals_damage": "no"}},
                "minecraft:knockback_resistance": {"value": 1.0},
                "minecraft:fire_immune": {},
                "minecraft:nameable": {"allow_name_tag_renaming": False},
                "minecraft:persistent": {},
                "minecraft:equippable": {"slots": [{"slot": 0, "accepted_items": [], "item": ""}]},
            },
        },
    })

    # itens
    nomes_pt, nomes_en, tex_itens = [], [], {}
    pecas = [("invisivel", "Moldura Invisível", "Invisible Frame", ("#C8C8D4", "#FFFFFF", "#9A9AA8"), True)]
    pecas += [(e, f"Moldura {nome}", f"{nome} Frame", (b, r, s), False) for e, nome, b, r, s, _, _ in ESTILOS]
    for ident, pt, en, (b, r, s), inv in pecas:
        json_(BP / f"items/moldura_{ident}.json", {
            "format_version": "1.21.60",
            "minecraft:item": {
                "description": {"identifier": f"vulpus:moldura_{ident}", "menu_category": {"category": "construction"}},
                "components": {
                    "minecraft:icon": {"textures": {"default": f"vulpus_moldura_{ident}"}},
                    "minecraft:display_name": {"value": f"item.vulpus:moldura_{ident}.name"},
                    "minecraft:max_stack_size": 64,
                },
            },
        })
        icone_item(b, r, s, inv).save(RP / f"textures/vulpus/itens/moldura_{ident}.png")
        tex_itens[f"vulpus_moldura_{ident}"] = {"textures": f"textures/vulpus/itens/moldura_{ident}"}
        nomes_pt.append(f"item.vulpus:moldura_{ident}.name={'§f' if inv else '§d'}{pt}")
        nomes_en.append(f"item.vulpus:moldura_{ident}.name={'§f' if inv else '§d'}{en}")

    json_(BP / "recipes/moldura_invisivel.json", {
        "format_version": "1.20.10",
        "minecraft:recipe_shapeless": {
            "description": {"identifier": "vulpus:moldura_invisivel"},
            "tags": ["crafting_table"],
            "unlock": [{"item": "minecraft:frame"}, {"item": "minecraft:glass_pane"}],  # receitas 1.20+ pedem o que desbloqueia
            "ingredients": [{"item": "minecraft:frame"}, {"item": "minecraft:glass_pane"}],
            "result": {"item": "vulpus:moldura_invisivel", "count": 1},
        },
    })

    p = RP / "textures/item_texture.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["texture_data"] = {k: v for k, v in d["texture_data"].items() if not k.startswith("vulpus_moldura_")}
    d["texture_data"].update(tex_itens)
    json_(p, d)
    for lang, nomes in (("pt_BR", nomes_pt), ("en_US", nomes_en)):
        p = RP / f"texts/{lang}.lang"
        linhas = [l for l in p.read_text(encoding="utf-8").split("\n") if not l.startswith("item.vulpus:moldura_")]
        while linhas and not linhas[-1].strip():
            linhas.pop()
        escrever(p, "\n".join(linhas + nomes) + "\n")

    # catálogo para o jogo (loja e estilos)
    linhas = ["// @ts-check", "// GERADO por tools/gerar_molduras.py (não edite à mão).", "// Molduras da LOJA DECORATIVA: a invisível é de todos (receita); as 12 Kitsune são compradas com Caudas, algumas pedem conquista.", "",
              "/** @typedef {{ id: string, estilo: number, nome: string, preco: number, icone: string, conquista: string, soBooster: boolean, dica: string }} Moldura */", "",
              "/** @type {readonly Moldura[]} */", "export const MOLDURAS = Object.freeze(["]
    for i, (e, nome, b, r, s, preco, conq) in enumerate(ESTILOS, 1):
        linhas.append(f'  {{ id: "vulpus:moldura_{e}", estilo: {i}, nome: "Moldura {nome}", preco: {preco}, icone: "textures/vulpus/itens/moldura_{e}", conquista: "{conq}", soBooster: {"true" if e == "booster" else "false"}, dica: "{"Borda rosa exclusiva de quem impulsiona o servidor." if e == "booster" else "Borda no tema " + nome + " da bandeira."}" }},')
    linhas += ["]);", "", 'export const ID_INVISIVEL = "vulpus:moldura_invisivel";', ""]
    escrever(BP / "scripts/textos/loja_molduras.js", "\n".join(linhas))
    print("ok:", len(ESTILOS), "molduras Kitsune + 1 invisível")


if __name__ == "__main__":
    main()
