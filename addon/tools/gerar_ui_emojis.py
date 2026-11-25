#!/usr/bin/env python3
"""Gera a interface dos emojis no chat e o botão que esconde o painel lateral (JSON UI do RP).

* Botão de emoji no canto do chat: abre um painel paginado (7 colunas) com os emojis padrão e os do servidor. Tocar num emoji junta ele ao que já
  está escrito na caixa de mensagem. (A técnica é a mesma de outros addons de emoji: o botão é uma caixa de texto ligada à caixa de mensagem do chat
  vanilla, `#message_text_box`; o código é nosso.)
* Botão do painel lateral: um botãozinho no canto da tela que liga e desliga o placar do lado, só no aparelho (não precisa de comando nem do servidor).

Escreve: vulpus_rp/ui/vulpus/vulpus_emoji.json, vulpus_rp/ui/chat_screen.json, as texturas em vulpus_rp/textures/vulpus/ui/emoji_*.png|json,
e acrescenta o arquivo em vulpus_rp/ui/_ui_defs.json. Antes rode tools/emojis_mc.py e tools/emojis_padrao.py (as tabelas vêm deles).

Uso, a partir da pasta addon/:   python tools/gerar_ui_emojis.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

ADDON = Path(__file__).resolve().parent.parent
RP = ADDON / "vulpus_rp"
COLUNAS = 7
LINHAS = 5
POR_PAGINA = COLUNAS * LINHAS
CEL = 19  # lado de cada botão de emoji
DELE = 1  # espaço entre eles


def escrever_json(p: Path, d) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def emojis() -> list[str]:
    """Todos os caracteres de glyph, na ordem do painel: padrão por grupo, depois os do servidor."""
    padrao = [t["glyph"] for t in json.loads((ADDON / "tools/emojis_padrao.json").read_text(encoding="utf-8"))]
    js = (ADDON / "vulpus_bp/scripts/emojis.js").read_text(encoding="utf-8")
    servidor = [chr(int(h, 16)) for h in re.findall(r'"\\u([0-9A-Fa-f]{4})",\n', js.split("export const EMOJIS")[1].split("});")[0])]
    return padrao + servidor


# ------------------------------------------------------------------ texturas (pequenas, com bordas fatiadas)
def texturas() -> None:
    d = RP / "textures/vulpus/ui"
    d.mkdir(parents=True, exist_ok=True)

    def botao(nome: str, fundo, borda) -> None:
        img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        dr.rectangle([0, 0, 7, 7], fill=borda)
        dr.rectangle([1, 1, 6, 6], fill=fundo)
        img.save(d / f"{nome}.png")
        (d / f"{nome}.json").write_text(json.dumps({"nineslice_size": 2, "base_size": [8, 8]}), encoding="utf-8")

    botao("emoji_botao", (24, 26, 40, 215), (120, 128, 170, 255))
    botao("emoji_botao_hover", (60, 66, 104, 235), (255, 255, 255, 255))
    botao("emoji_botao_press", (255, 154, 60, 235), (255, 255, 255, 255))
    botao("emoji_cel", (0, 0, 0, 0), (0, 0, 0, 0))
    botao("emoji_cel_hover", (255, 255, 255, 70), (255, 255, 255, 120))
    botao("emoji_cel_press", (255, 154, 60, 140), (255, 255, 255, 160))
    # ícone do painel lateral (três tracinhos num quadrado) ligado e desligado
    for nome, cor in (("painel_on", (255, 154, 60, 255)), ("painel_off", (150, 154, 175, 255))):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        dr.rectangle([1, 1, 14, 14], outline=cor)
        dr.rectangle([9, 3, 12, 12], fill=cor if nome == "painel_on" else (0, 0, 0, 0), outline=cor)
        img.save(d / f"{nome}.png")


# ------------------------------------------------------------------ interface
# Redesenhada depois de estudar dois addons de emoji prontos (Emojis! V-3.1 e Emoji-In-Chat). O que mudou e por quê:
#  * No CELULAR o botão é outro: toque mapeado para `button.keyboard_toggle` (o mapeamento que o addon de referência usa no toque), senão o
#    toque na caixa de texto abre o teclado e o botão fica "preso" apertado depois de soltar o dedo.
#  * Nenhum estado visual de "apertado" nas células: a caixa de texto fica selecionada depois do toque, e o estado apertado ficava aceso.
#  * O painel é compacto (5 colunas x 4 linhas, células de 22) e nasce no canto de CIMA, longe do teclado do celular. Antes eram 9 abas de 17
#    numa fileira só (mais largas que o painel).
#  * Abas são as categorias (carinhas, gestos, comida...); dentro de cada uma, páginas numeradas pequenas.
#  * No chat, a caixa de texto do celular ganha o mesmo arranjo do addon de referência (chat_bottom_panel).
COLUNAS = 5
LINHAS = 4
POR_PAGINA = COLUNAS * LINHAS
CEL = 22
DELE = 2
TOPO_ABAS = 6
ALT_ABA = 17
ALT_PAG = 15
LARG = COLUNAS * (CEL + DELE) + 12
Y_PAGINAS = TOPO_ABAS + ALT_ABA + 3
Y_GRADE = Y_PAGINAS + ALT_PAG + 3
ALT = Y_GRADE + LINHAS * (CEL + DELE) + 6


def categorias() -> list[tuple[str, list[str]]]:
    """(nome, emojis) na ordem do painel: os padrão por grupo e, por último, os do servidor."""
    padrao = json.loads((ADDON / "tools/emojis_padrao.json").read_text(encoding="utf-8"))
    ordem: dict[str, list[str]] = {}
    for t in padrao:
        ordem.setdefault(t["grupo"], []).append(t["glyph"])
    js = (ADDON / "vulpus_bp/scripts/emojis.js").read_text(encoding="utf-8")
    servidor = [chr(int(h, 16)) for h in re.findall(r'"\\u([0-9A-Fa-f]{4})",\n', js.split("export const EMOJIS")[1].split("});")[0])]
    out = list(ordem.items())
    if servidor:
        out.append(("Vulpus", servidor))
    return out


def botao_emoji_base(touch: bool) -> dict:
    """Um emoji: caixa de texto ligada à caixa de mensagem do chat; ao tocar, junta o emoji ao que está escrito."""
    toque = {"from_button_id": "button.menu_select", "to_button_id": "button.keyboard_toggle", "handle_select": True, "handle_deselect": False, "mapping_type": "pressed"}
    selecionar = {"from_button_id": "button.menu_select", "to_button_id": "button.menu_select", "handle_select": True, "handle_deselect": False, "consume_event": False, "mapping_type": "pressed"}
    soltar = {"from_button_id": "button.menu_select", "to_button_id": "button.menu_select", "handle_select": False, "handle_deselect": True, "mapping_type": "global", "consume_event": False}
    return {
        "type": "edit_box",
        "text_box_name": "#message_text_box",
        "max_length": 2147483647,
        "can_be_deselected": True,
        "always_listening": True,
        "focus_enabled": True,
        "consume_hover_events": False,
        "text_control": "text_control",
        "default_control": "normal",
        "hover_control": "hover",
        "pressed_control": "normal",  # sem visual de apertado: a caixa fica selecionada depois do toque e o botão parecia preso
        "size": [CEL, CEL],
        "$emoji_code|default": "",
        "$rotulo|default": "",
        "button_mappings": [toque, soltar] if touch else [selecionar, soltar],
        "layer": 3,
        "controls": [
            {"normal": {"type": "image", "texture": "textures/vulpus/ui/emoji_cel"}},
            {"hover": {"type": "image", "texture": "textures/vulpus/ui/emoji_cel_hover"}},
            {"figura": {"type": "label", "text": "$rotulo", "layer": 4, "shadow": False, "localize": False, "size": ["100%", "100%"], "text_alignment": "center", "anchor_from": "center", "anchor_to": "center"}},
            {
                "text_control": {
                    "type": "panel",
                    "property_bag": {"#property_field": "#item_name"},
                    "bindings": [
                        {"binding_type": "global", "binding_condition": "visible", "binding_name": "#message_text_box_content", "binding_name_override": "#texto_atual"},
                        {"binding_type": "view", "source_property_name": "(#texto_atual + $emoji_code)", "target_property_name": "#item_name"},
                    ],
                }
            },
        ],
    }


def botao_emoji() -> dict:
    return botao_emoji_base(False)


def botao_emoji_touch() -> dict:
    return botao_emoji_base(True)


def estilo_botao() -> dict:
    return {
        "$default_texture": "textures/vulpus/ui/emoji_botao",
        "$hover_texture": "textures/vulpus/ui/emoji_botao_hover",
        "$pressed_texture": "textures/vulpus/ui/emoji_botao_press",
        "$pressed_no_hover_texture": "textures/vulpus/ui/emoji_botao_press",
        "$default_border_visible": False,
        "$hover_border_visible": False,
        "$default_text_color": "$light_toggle_hover_text_color",
        "$hover_text_color": "$light_toggle_hover_text_color",
        "$default_checked_text_color": "$light_toggle_hover_text_color",
        "$hover_checked_text_color": "$light_toggle_hover_text_color",
    }


def grade(cat: int, pag: int, itens: list[str]) -> dict:
    """Uma página: grade fixa de COLUNAS x LINHAS; só aparece quando a página dela está marcada na categoria ativa."""
    celulas = []
    for n, g in enumerate(itens):
        r, c = divmod(n, COLUNAS)
        celulas.append({f"e{n}@$botao": {"$emoji_code": g, "$rotulo": g, "anchor_from": "top_left", "anchor_to": "top_left", "offset": [c * (CEL + DELE), r * (CEL + DELE)]}})
    return {
        f"pagina_{pag}": {
            "type": "panel",
            "size": [COLUNAS * (CEL + DELE), LINHAS * (CEL + DELE)],
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "offset": [6, Y_GRADE],
            "controls": celulas,
            "bindings": [{"binding_type": "view", "source_control_name": f"grupo_pag{cat}", "resolve_sibling_scope": True, "source_property_name": f"#q{pag}", "target_property_name": "#visible"}],
        }
    }


def categoria(cat: int, itens: list[str]) -> dict:
    paginas = [itens[i : i + POR_PAGINA] for i in range(0, len(itens), POR_PAGINA)]
    botoes_pag = []
    for j in range(len(paginas)):
        botoes_pag.append({
            f"pg{j}@vulpus_emoji.alternador_texto": {
                **estilo_botao(),
                "$button_text": str(j + 1),
                "$toggle_name": f"vulpus_emoji_pg{cat}",
                "$radio_toggle_group": True,
                "$toggle_group_forced_index": j,
                "$toggle_default_state": j == 0,
                "$toggle_view_binding_name": f"vulpus_emoji_c{cat}_p{j}",
                "size": [18, ALT_PAG],
            }
        })
    grupo_pag = {
        "grupo_pag%d" % cat: {
            "type": "panel",
            "size": [LARG, ALT_PAG],
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "offset": [6, Y_PAGINAS],
            "property_bag": {f"#q{j}": j == 0 for j in range(len(paginas))},
            "controls": [{"pags": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", ALT_PAG], "anchor_from": "top_left", "anchor_to": "top_left", "controls": botoes_pag}}],
            "bindings": [{"binding_type": "view", "source_control_name": f"vulpus_emoji_c{cat}_p{j}", "source_property_name": "#toggle_state", "target_property_name": f"#q{j}"} for j in range(len(paginas))],
        }
    }
    return {
        f"cat{cat}": {
            "type": "panel",
            "size": ["100%", "100%"],
            "bindings": [{"binding_type": "view", "source_control_name": "grupo_abas", "resolve_sibling_scope": True, "source_property_name": f"#c{cat}", "target_property_name": "#visible"}],
            "controls": [
                grupo_pag,
                # Botão de comando: insere /vulpus:hud na caixa de mensagem (é só enviar). Esconde ou mostra o placar lateral em QUALQUER aparelho.
                {"ocultar@$botao": {"size": [52, ALT_PAG], "$emoji_code": "/vulpus:hud", "$rotulo": "Painel", "anchor_from": "top_right", "anchor_to": "top_right", "offset": [-4, Y_PAGINAS]}},
                *[{k: v} for p in (grade(cat, j, pg) for j, pg in enumerate(paginas)) for k, v in p.items()],
            ],
        }
    }


def interface() -> dict:
    cats = categorias()
    abas = []
    for i, (_nome, itens) in enumerate(cats):
        abas.append({
            f"aba{i}@vulpus_emoji.alternador_icone": {
                **estilo_botao(),
                "$button_content": "vulpus_emoji.aba_icone",
                "$aba_glyph": itens[0],
                "$toggle_name": "vulpus_emoji_cat",
                "$radio_toggle_group": True,
                "$toggle_group_forced_index": i,
                "$toggle_default_state": i == 0,
                "$toggle_view_binding_name": f"vulpus_emoji_cat{i}",
                "size": [ALT_ABA, ALT_ABA],
            }
        })
    d: dict = {"namespace": "vulpus_emoji"}
    d["alternador_texto@common_toggles.light_text_toggle"] = {}
    d["alternador_icone@common_toggles.light_content_toggle"] = {}
    d["aba_icone"] = {"type": "label", "text": "$aba_glyph", "localize": False, "shadow": False, "layer": 5, "size": [ALT_ABA, ALT_ABA], "text_alignment": "center", "anchor_from": "center", "anchor_to": "center"}
    d["botao_emoji"] = botao_emoji()
    d["botao_emoji_touch@vulpus_emoji.botao_emoji"] = {"button_mappings": botao_emoji_touch()["button_mappings"]}
    d["raiz"] = {
        "type": "panel",
        "size": ["100%", "100%"],
        "layer": 30,
        "$botao|default": "vulpus_emoji.botao_emoji",
        "controls": [
            {"painel@vulpus_emoji.painel": {}},
            {
                "grupo_abrir": {
                    "type": "panel",
                    "size": ["100%", "100%"],
                    "property_bag": {"#aberto": False},
                    "controls": [{"botao_abrir@vulpus_emoji.botao_abrir": {}}],
                    "bindings": [{"binding_type": "view", "source_control_name": "vulpus_emoji_estado", "source_property_name": "#toggle_state", "target_property_name": "#aberto"}],
                }
            },
        ],
    }
    d["botao_abrir@common_toggles.light_text_toggle"] = {
        **estilo_botao(),
        "$button_text": cats[0][1][0],
        "$toggle_name": "vulpus_emoji_abrir",
        "$toggle_view_binding_name": "vulpus_emoji_estado",
        "size": [24, 24],
        "anchor_from": "top_right",
        "anchor_to": "top_right",
        "offset": [-5, 28],
    }
    grupo_abas = {
        "grupo_abas": {
            "type": "panel",
            "size": [LARG, ALT_ABA + 6],
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "layer": 2,
            "property_bag": {f"#c{i}": i == 0 for i in range(len(cats))},
            "controls": [{"abas": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", ALT_ABA], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [6, TOPO_ABAS], "controls": abas}}],
            "bindings": [{"binding_type": "view", "source_control_name": f"vulpus_emoji_cat{i}", "source_property_name": "#toggle_state", "target_property_name": f"#c{i}"} for i in range(len(cats))],
        }
    }
    d["painel"] = {
        "type": "panel",
        "size": [LARG, ALT],
        "anchor_from": "top_right",
        "anchor_to": "top_right",
        "offset": [-5, 56],
        "layer": 30,
        "bindings": [{"binding_type": "view", "source_control_name": "grupo_abrir", "resolve_sibling_scope": True, "source_property_name": "#aberto", "target_property_name": "#visible"}],
        "controls": [
            {"fundo": {"type": "image", "texture": "textures/vulpus/ui/painel", "alpha": 0.95, "layer": 1}},
            grupo_abas,
            *[{k: v} for c in (categoria(i, itens) for i, (_n, itens) in enumerate(cats)) for k, v in c.items()],
        ],
    }
    return d


def chat_screen() -> dict:
    return {
        "namespace": "chat",
        "chat_screen_content": {
            "modifications": [{
                "array_name": "controls", "operation": "insert_back",
                "value": [{"vulpus_emoji@vulpus_emoji.raiz": {"variables": [{"requires": "$touch", "$botao": "vulpus_emoji.botao_emoji_touch"}]}}],
            }]
        },
        # arranjo da caixa de texto no celular (o mesmo do addon de referência): sem ele o toque nos emojis não mexia direito no texto
        "chat_bottom_panel": {
            "modifications": [{
                "array_name": "controls", "operation": "replace", "control_name": "text_box",
                "value": [
                    {"text_box@chat.text_edit_box": {"ignored": "$touch"}},
                    {"text_box": {"ignored": "(not $touch)", "type": "stack_panel", "orientation": "horizontal", "size": ["fill", "100%c"],
                                  "controls": [{"_text_box@chat.text_edit_box": {}}, {"0": {"type": "panel", "size": [0, 0]}}]}},
                ],
            }]
        },
    }


def main() -> None:
    texturas()
    escrever_json(RP / "ui/vulpus/vulpus_emoji.json", interface())
    escrever_json(RP / "ui/chat_screen.json", chat_screen())
    p = RP / "ui/_ui_defs.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for f in ("ui/vulpus/vulpus_emoji.json",):
        if f not in d["ui_defs"]:
            d["ui_defs"].append(f)
    escrever_json(p, d)
    cats = categorias()
    total = sum(len(i) for _n, i in cats)
    print(f"interface de emojis pronta: {total} emojis em {len(cats)} categorias ({ALT}x{LARG} unidades)")


if __name__ == "__main__":
    main()
