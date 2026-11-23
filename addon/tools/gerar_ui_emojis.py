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
def botao_emoji(glyph_var: str = "$emoji_code") -> dict:
    """Um emoji: uma caixa de texto ligada à caixa de mensagem do chat; ao tocar, junta o emoji ao que está escrito."""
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
        "pressed_control": "press",
        "size": [CEL, CEL],
        "$emoji_code|default": "",
        "$rotulo|default": "",
        "button_mappings": [
            {"from_button_id": "button.menu_select", "to_button_id": "button.menu_select", "handle_select": True, "handle_deselect": False, "consume_event": False, "mapping_type": "pressed"},
            {"from_button_id": "button.menu_select", "to_button_id": "button.menu_select", "handle_select": False, "handle_deselect": True, "mapping_type": "global", "consume_event": False},
        ],
        "layer": 3,
        "controls": [
            {"normal": {"type": "image", "texture": "textures/vulpus/ui/emoji_cel"}},
            {"hover": {"type": "image", "texture": "textures/vulpus/ui/emoji_cel_hover"}},
            {"press": {"type": "image", "texture": "textures/vulpus/ui/emoji_cel_press"}},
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


def pagina(idx: int, itens: list[str], largura: int) -> dict:
    """Uma página: grade de tamanho fixo no canto do painel; só aparece quando a aba dela está marcada."""
    linhas = []
    for r in range(0, len(itens), COLUNAS):
        celulas = []
        for c, g in enumerate(itens[r : r + COLUNAS]):
            celulas.append({f"e{r + c}@vulpus_emoji.botao_emoji": {"$emoji_code": g, "$rotulo": g, "offset": [c * (CEL + DELE), 0], "anchor_from": "top_left", "anchor_to": "top_left"}})
        linhas.append({f"linha{r // COLUNAS}": {"type": "panel", "size": [COLUNAS * (CEL + DELE), CEL + DELE], "anchor_from": "top_left", "anchor_to": "top_left", "offset": [0, (r // COLUNAS) * (CEL + DELE)], "controls": celulas}})
    return {
        f"pagina_{idx}": {
            "type": "panel",
            "size": [COLUNAS * (CEL + DELE), LINHAS * (CEL + DELE)],
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "offset": [6, 30],
            "controls": linhas,
            "bindings": [{"binding_type": "view", "source_control_name": "grupo_abas", "resolve_sibling_scope": True, "source_property_name": f"#p{idx}", "target_property_name": "#visible"}],
        }
    }


def interface() -> dict:
    todos = emojis()
    paginas = [todos[i : i + POR_PAGINA] for i in range(0, len(todos), POR_PAGINA)]
    largura = COLUNAS * (CEL + DELE) + 12
    altura = LINHAS * (CEL + DELE) + 40 + CEL + 10
    estilo_botao = {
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
    abas = []
    for i, pg in enumerate(paginas):
        abas.append({
            f"aba{i}@vulpus_emoji.alternador_icone": {
                **estilo_botao,
                "$button_content": "vulpus_emoji.aba_icone",
                "$aba_glyph": pg[0],
                "$toggle_name": "vulpus_emoji_pagina",
                "$radio_toggle_group": True,
                "$toggle_group_forced_index": i,
                "$toggle_default_state": i == 0,
                "$toggle_view_binding_name": f"vulpus_emoji_p{i}",
                "size": [17, 17],
            }
        })
    d: dict = {"namespace": "vulpus_emoji"}
    d["alternador@common_toggles.light_text_toggle"] = {}
    d["alternador_icone@common_toggles.light_content_toggle"] = {}
    # o emoji da aba, centralizado (como label de texto ele virava "...", por ser mais largo que o botão)
    d["aba_icone"] = {"type": "label", "text": "$aba_glyph", "localize": False, "shadow": False, "layer": 5, "size": [17, 17], "text_alignment": "center", "anchor_from": "center", "anchor_to": "center"}
    d["botao_emoji"] = botao_emoji()
    # Botão de comando: insere /vulpus:hud na caixa de mensagem (é só enviar). Esconde ou mostra o placar lateral em QUALQUER aparelho,
    # inclusive no PC, onde o mouse não alcança a tela de jogo.
    d["botao_ocultar_painel@vulpus_emoji.botao_emoji"] = {"size": [96, CEL], "$emoji_code": "/vulpus:hud", "$rotulo": "Ocultar painel", "anchor_from": "bottom_left", "anchor_to": "bottom_left", "offset": [6, -6]}
    d["raiz"] = {
        "type": "panel",
        "size": ["100%", "100%"],
        "layer": 30,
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
        **estilo_botao,
        "$button_text": "",
        "$toggle_name": "vulpus_emoji_abrir",
        "$toggle_view_binding_name": "vulpus_emoji_estado",
        "size": [24, 24],
        "anchor_from": "bottom_right",
        "anchor_to": "bottom_right",
        "offset": [-4, -30],
    }
    grupo_abas = {
        "grupo_abas": {
            "type": "panel",
            "size": [largura, 24],
            "anchor_from": "top_left",
            "anchor_to": "top_left",
            "layer": 2,
            "property_bag": {f"#p{i}": i == 0 for i in range(len(paginas))},
            "controls": [{"abas": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", 17], "anchor_from": "top_right", "anchor_to": "top_right", "offset": [-4, 4], "controls": abas}}],
            "bindings": [{"binding_type": "view", "source_control_name": f"vulpus_emoji_p{i}", "source_property_name": "#toggle_state", "target_property_name": f"#p{i}"} for i in range(len(paginas))],
        }
    }
    d["painel"] = {
        "type": "panel",
        "size": [largura, altura],
        "anchor_from": "bottom_right",
        "anchor_to": "bottom_right",
        "offset": [-4, -58],
        "layer": 30,
        "bindings": [{"binding_type": "view", "source_control_name": "grupo_abrir", "resolve_sibling_scope": True, "source_property_name": "#aberto", "target_property_name": "#visible"}],
        "controls": [
            {"fundo": {"type": "image", "texture": "textures/vulpus/ui/painel", "alpha": 0.95, "layer": 1}},
            {"titulo": {"type": "label", "text": "Emojis", "shadow": True, "anchor_from": "top_left", "anchor_to": "top_left", "offset": [8, 8], "layer": 2}},
            grupo_abas,
            {"ocultar@vulpus_emoji.botao_ocultar_painel": {}},
            *[{k: v} for p in (pagina(i, pg, largura) for i, pg in enumerate(paginas)) for k, v in p.items()],
        ],
    }
    return d


def chat_screen() -> dict:
    return {
        "namespace": "chat",
        "chat_screen_content": {"modifications": [{"array_name": "controls", "operation": "insert_back", "value": [{"vulpus_emoji@vulpus_emoji.raiz": {}}]}]},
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
    n = len(emojis())
    print(f"interface de emojis pronta: {n} emojis em {-(-n // POR_PAGINA)} páginas")


if __name__ == "__main__":
    main()
