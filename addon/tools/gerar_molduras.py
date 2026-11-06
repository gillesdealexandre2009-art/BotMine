#!/usr/bin/env python3
"""Gera as MOLDURAS da VULPUS: a invisível (todos os membros) e as 12 Kitsune, uma para cada tema de bandeira, mais a exclusiva de Booster.

A moldura é um BLOCO de verdade (`vulpus:moldura_<estilo>`): quebra e coloca como bloco, é pega com o botão do meio e tem a seleção de bloco.
Fica presa em qualquer lado (parede, chão ou teto) pela face clicada (`minecraft:block_face`). O item que ela mostra vive numa entidade de
exibição (`vulpus:moldura_item`: sem caixa, sem sombra, sem dano) criada e removida pelo script junto com o bloco. A invisível não mostra
borda nenhuma quando tem item (só o item aparece) e mostra um contorno fraquinho quando está vazia. As Kitsune têm borda com a paleta de
cada bandeira. A entidade antiga `vulpus:moldura` continua definida (arquivos antigos, não gerados aqui) só para o script converter as
molduras já colocadas no mundo em blocos.

Uso, a partir da pasta addon/:   python tools/gerar_molduras.py        (idempotente; reescreve os arquivos abaixo)
Escreve: vulpus_bp/blocks/moldura_*.json, vulpus_bp/entities/moldura_item.json, vulpus_bp/recipes/moldura_invisivel.json,
         vulpus_rp/models/blocks/moldura.geo.json, vulpus_rp/{entity,models/entity,animations,render_controllers}/moldura_item.*,
         vulpus_rp/textures/blocks/moldura_*.png, vulpus_rp/textures/vulpus/itens/moldura_*.png (ícones da loja), terrain_texture.json, *.lang
         e vulpus_bp/scripts/textos/loja_molduras.js (catálogo da loja e dos estilos).
"""
from __future__ import annotations

import json
import random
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
TEX = 128  # lado da textura do bloco (box UV de cada peça)

# ------------------------------------------------------------------ o bloco
# Medidas em pixels do bloco (16x16x16). O fundo da moldura (a parte colada na parede) fica em z = +8; a frente olha para -z (norte).
PROF = 1.6  # espessura da borda
CUBOS = [  # (nome, papel, origem, tamanho)
    ("topo", "borda", (-8, 14, 8 - PROF), (16, 2, PROF)),
    ("base", "borda", (-8, 0, 8 - PROF), (16, 2, PROF)),
    ("esq", "borda", (-8, 2, 8 - PROF), (2, 12, PROF)),
    ("dir", "borda", (6, 2, 8 - PROF), (2, 12, PROF)),
    # friso interno, um pouco mais saliente que a borda (dá relevo)
    ("topo_i", "friso", (-6, 13, 8 - PROF - 0.5), (12, 1, PROF + 0.5)),
    ("base_i", "friso", (-6, 2, 8 - PROF - 0.5), (12, 1, PROF + 0.5)),
    ("esq_i", "friso", (-6, 3, 8 - PROF - 0.5), (1, 10, PROF + 0.5)),
    ("dir_i", "friso", (5, 3, 8 - PROF - 0.5), (1, 10, PROF + 0.5)),
    # fundo (onde o item "encosta"); a invisível não tem
    ("fundo", "fundo", (-6, 3, 7.5), (12, 10, 0.5)),
]
SELECAO = {"origin": [-8, 0, 8 - PROF - 0.5], "size": [16, 16, PROF + 0.5]}
# O item mostrado: posição em relação ao centro do bloco, no sistema da ENTIDADE de exibição (frente = +z; o fundo da moldura = -z).
# AJUSTE DA MÃO: único lugar para acertar a pose do item depois de ver no jogo (posição em px, rotação em graus, escala).
ITEM_POS = (0, 0, -6.1)
ITEM_ROT = (0, 90, 0)  # o item na mão fica de lado (a face chata olha para o lado): 90 graus em Y vira para a frente da moldura
ITEM_ESCALA = 1.2
NOME_BLOCO = "geometry.vulpus_moldura_bloco"
NOME_ITEM = "geometry.vulpus.moldura_item"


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


def regioes() -> dict[str, tuple[int, int]]:
    """Posição (u, v) de cada peça na textura (box UV: largura 2p+2w, altura p+h), em prateleiras."""
    pos, x, y, altura = {}, 0, 0, 0
    for nome, _papel, _o, (w, h, p) in CUBOS:
        larg, alt = int(2 * p + 2 * w) + 3, int(p + h) + 3
        if x + larg > TEX:
            x, y, altura = 0, y + altura, 0
        pos[nome] = (x, y)
        x += larg
        altura = max(altura, alt)
    return pos


def geometria_bloco() -> dict:
    uv = regioes()
    cubos = [{"origin": list(o), "size": list(s), "uv": list(uv[nome])} for nome, _papel, o, s in CUBOS]
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": NOME_BLOCO, "texture_width": TEX, "texture_height": TEX},
            "bones": [{"name": "moldura", "pivot": [0, 0, 0], "cubes": cubos}],
        }],
    }


def textura_bloco(borda: str, realce: str, sombra: str, fraca: bool) -> Image.Image:
    """Textura do bloco. `fraca`: só um contorno cinza clarinho e quase transparente (invisível vazia); sem fundo."""
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rnd = random.Random(borda + realce)
    b, r, s = hx(borda), hx(realce), hx(sombra)
    uv = regioes()
    for nome, papel, _o, (w, h, p) in CUBOS:
        if fraca and papel == "fundo":
            continue
        u0, v0 = uv[nome]
        larg, alt = int(2 * p + 2 * w) + 2, int(p + h) + 2
        for y in range(alt):
            for x in range(larg):
                t = y / max(alt - 1, 1)
                if papel == "fundo":
                    cor = tuple(int(c * 0.35 + 18) for c in s)
                    if rnd.random() < 0.12:
                        cor = tuple(min(255, c + 10) for c in cor)
                else:
                    base = r if papel == "friso" else b
                    cor = tuple(int(base[i] * (1 - t * 0.25) + s[i] * t * 0.25) for i in range(3))
                    if rnd.random() < 0.10:
                        cor = tuple(min(255, c + 14) for c in cor)
                    if y == 0 or x == 0:
                        cor = r if papel == "borda" else tuple(min(255, c + 25) for c in r)
                    if papel == "friso" and (y == alt - 1 or x == larg - 1):
                        cor = s
                alfa = 255
                if fraca:
                    cor, alfa = (190, 190, 200), 70
                d.point((u0 + x, v0 + y), fill=cor + (alfa,))
    return img


def bloco_json(ident: str, invisivel: bool) -> dict:
    """Um bloco de moldura. Face clicada (`minecraft:block_face`) + direção do jogador (`minecraft:cardinal_direction`, só vale no chão e no teto)."""
    rot_horizontal = {"north": 0, "west": 90, "south": 180, "east": 270}  # a frente (-z) vira para a face clicada
    perm = []
    for face, giro in rot_horizontal.items():
        perm.append({"condition": f"q.block_state('minecraft:block_face') == '{face}'", "components": {"minecraft:transformation": {"rotation": [0, giro, 0]}}})
    for face, tomb in (("up", 90), ("down", 270)):
        for card, giro in rot_horizontal.items():
            perm.append({
                "condition": f"q.block_state('minecraft:block_face') == '{face}' && q.block_state('minecraft:cardinal_direction') == '{card}'",
                "components": {"minecraft:transformation": {"rotation": [tomb, giro, 0]}},
            })
    if invisivel:  # com item dentro a invisível some de vez: só o item aparece
        perm.append({"condition": "q.block_state('vulpus:cheia') == true", "components": {"minecraft:material_instances": {"*": {"texture": "vulpus_moldura_nada", "render_method": "blend", "ambient_occlusion": False, "face_dimming": False}}}})
    comp = {
        "minecraft:geometry": NOME_BLOCO,
        "minecraft:material_instances": {"*": {"texture": f"vulpus_moldura_{ident}", "render_method": "blend" if invisivel else "opaque", "ambient_occlusion": False, "face_dimming": True}},
        "minecraft:selection_box": SELECAO,
        "minecraft:collision_box": False,
        "minecraft:destructible_by_mining": {"seconds_to_destroy": 0.4},
        "minecraft:destructible_by_explosion": {"explosion_resistance": 1},
        "minecraft:light_dampening": 0,
    }
    return {
        "format_version": "1.21.100",
        "minecraft:block": {
            "description": {
                "identifier": f"vulpus:moldura_{ident}",
                "menu_category": {"category": "construction"},
                "states": {"vulpus:cheia": [False, True]},
                "traits": {
                    "minecraft:placement_position": {"enabled_states": ["minecraft:block_face"]},
                    "minecraft:placement_direction": {"enabled_states": ["minecraft:cardinal_direction"]},
                },
            },
            "components": comp,
            "permutations": perm,
        },
    }


# ------------------------------------------------------------------ a entidade que mostra o item
def entidade_item_bp() -> dict:
    return {
        "format_version": "1.26.0",
        "minecraft:entity": {
            "description": {
                "identifier": "vulpus:moldura_item",
                "is_experimental": False,
                "is_summonable": True,
                "is_spawnable": False,
                "properties": {
                    "vulpus:giro": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True},  # 0..7 = 45 graus cada
                    "vulpus:lado": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},  # 0 parede, 1 chão (olha para cima), 2 teto (olha para baixo)
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["vulpus_moldura_item", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},  # sem caixa: o clique passa direto para o bloco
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
    }


def geometria_item() -> dict:
    return {
        "format_version": "1.12.0",
        "minecraft:geometry": [{
            "description": {"identifier": NOME_ITEM, "texture_width": 16, "texture_height": 16, "visible_bounds_width": 2, "visible_bounds_height": 2, "visible_bounds_offset": [0, 0, 0]},
            "bones": [
                # o jogo procura a mão pelo caminho do esqueleto padrão (waist > body > rightArm > rightItem): com outro caminho o item não aparece
                {"name": "root", "pivot": [0, 0, 0]},
                {"name": "waist", "parent": "root", "pivot": [0, 12, 0]},
                {"name": "body", "parent": "waist", "pivot": [0, 24, 0]},
                {"name": "rightArm", "parent": "body", "pivot": [-5, 22, 0]},
                # o item segurado sai deste osso: a posição e a pose dele se acertam aqui
                {"name": "rightItem", "parent": "rightArm", "pivot": list(ITEM_POS), "rotation": list(ITEM_ROT)},
            ],
        }],
    }


def animacao_item() -> dict:
    return {
        "format_version": "1.8.0",
        "animations": {
            # o item gira no plano da moldura (45 graus por clique) e a moldura de chão/teto deita a entidade inteira
            "animation.vulpus.moldura_item.pose": {
                "loop": True,
                "bones": {
                    "root": {"rotation": ["query.property('vulpus:lado') == 1 ? -90 : (query.property('vulpus:lado') == 2 ? 90 : 0)", 0, 0]},
                    "rightItem": {"rotation": [0, 0, "query.property('vulpus:giro') * 45"], "scale": ITEM_ESCALA},
                },
            }
        },
    }


def cliente_item() -> dict:
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "vulpus:moldura_item",
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": "textures/vulpus/entidades/moldura_item"},
                "geometry": {"default": NOME_ITEM},
                "animations": {"pose": "animation.vulpus.moldura_item.pose"},
                "scripts": {"animate": ["pose"]},
                "render_controllers": ["controller.render.vulpus.moldura_item"],
            }
        },
    }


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
    json_(RP / "models/blocks/moldura.geo.json", geometria_bloco())
    json_(RP / "models/entity/moldura_item.geo.json", geometria_item())
    json_(RP / "animations/moldura_item.animation.json", animacao_item())
    json_(RP / "entity/moldura_item.entity.json", cliente_item())
    json_(RP / "render_controllers/moldura_item.render_controllers.json", {
        "format_version": "1.8.0",
        "render_controllers": {"controller.render.vulpus.moldura_item": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}},
    })
    escrever(RP / "textures/vulpus/entidades/moldura_item.png", b"")
    Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(RP / "textures/vulpus/entidades/moldura_item.png")  # a entidade não tem corpo: só segura o item
    json_(BP / "entities/moldura_item.json", entidade_item_bp())

    terrain = {"vulpus_moldura_nada": {"textures": "textures/blocks/moldura_nada"}}
    escrever(RP / "textures/blocks/moldura_nada.png", b"")
    Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0)).save(RP / "textures/blocks/moldura_nada.png")
    pecas = [("invisivel", "Moldura Invisível", "Invisible Frame", ("#C8C8D4", "#FFFFFF", "#9A9AA8"), True)]
    pecas += [(e, f"Moldura {nome}", f"{nome} Frame", (b, r, s), False) for e, nome, b, r, s, _, _ in ESTILOS]
    nomes_pt, nomes_en = [], []
    for ident, pt, en, (b, r, s), inv in pecas:
        textura_bloco(b, r, s, inv).save(RP / f"textures/blocks/moldura_{ident}.png")
        terrain[f"vulpus_moldura_{ident}"] = {"textures": f"textures/blocks/moldura_{ident}"}
        json_(BP / f"blocks/moldura_{ident}.json", bloco_json(ident, inv))
        antigo = BP / f"items/moldura_{ident}.json"  # o item agora é o próprio bloco: o arquivo de item antigo não pode existir (mesmo identificador)
        if antigo.exists():
            antigo.unlink()
        icone_item(b, r, s, inv).save(RP / f"textures/vulpus/itens/moldura_{ident}.png")  # ícone usado pela loja
        nomes_pt.append(f"tile.vulpus:moldura_{ident}.name={'§f' if inv else '§d'}{pt}")
        nomes_en.append(f"tile.vulpus:moldura_{ident}.name={'§f' if inv else '§d'}{en}")

    for arq in ("terrain_texture.json", "item_texture.json"):
        p = RP / "textures" / arq
        d = json.loads(p.read_text(encoding="utf-8"))
        d["texture_data"] = {k: v for k, v in d["texture_data"].items() if not k.startswith("vulpus_moldura_")}
        if arq == "terrain_texture.json":
            d["texture_data"].update(terrain)
        json_(p, d)
    for lang, nomes in (("pt_BR", nomes_pt), ("en_US", nomes_en)):
        p = RP / f"texts/{lang}.lang"
        linhas = [l for l in p.read_text(encoding="utf-8").split("\n") if not l.startswith(("item.vulpus:moldura_", "tile.vulpus:moldura_"))]
        while linhas and not linhas[-1].strip():
            linhas.pop()
        escrever(p, "\n".join(linhas + nomes) + "\n")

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

    # catálogo para o jogo (loja e estilos)
    linhas = ["// @ts-check", "// GERADO por tools/gerar_molduras.py (não edite à mão).", "// Molduras da LOJA DECORATIVA: a invisível é de todos (receita); as 12 Kitsune são compradas com Caudas, algumas pedem conquista.", "",
              "/** @typedef {{ id: string, estilo: number, nome: string, preco: number, icone: string, conquista: string, soBooster: boolean, dica: string }} Moldura */", "",
              "/** @type {readonly Moldura[]} */", "export const MOLDURAS = Object.freeze(["]
    for i, (e, nome, b, r, s, preco, conq) in enumerate(ESTILOS, 1):
        linhas.append(f'  {{ id: "vulpus:moldura_{e}", estilo: {i}, nome: "Moldura {nome}", preco: {preco}, icone: "textures/vulpus/itens/moldura_{e}", conquista: "{conq}", soBooster: {"true" if e == "booster" else "false"}, dica: "{"Borda rosa exclusiva de quem impulsiona o servidor." if e == "booster" else "Borda no tema " + nome + " da bandeira."}" }},')
    linhas += ["]);", "", 'export const ID_INVISIVEL = "vulpus:moldura_invisivel";', ""]
    escrever(BP / "scripts/textos/loja_molduras.js", "\n".join(linhas))
    print("ok:", len(ESTILOS), "molduras Kitsune + 1 invisível (blocos)")


if __name__ == "__main__":
    main()
