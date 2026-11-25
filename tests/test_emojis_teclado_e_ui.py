"""Emojis do teclado (glyph_E5), emojis do servidor menores e nítidos (glyph_E4 em 1024) e a interface (botão de emoji e botão do painel lateral)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image

ADDON = Path(__file__).resolve().parent.parent / "addon"
RP = ADDON / "vulpus_rp"


def test_folhas_256_com_emoji_do_tamanho_do_jogo():
    """No Bedrock 1 pixel desenhado = 1 unidade de tela: folha 256 (células de 16) e desenho de até 14 px (a letra tem 8)."""
    for nome in ("glyph_E4", "glyph_E5"):
        folha = Image.open(RP / f"font/{nome}.png")
        assert folha.size == (256, 256)
        for r in range(16):
            for c in range(16):
                caixa = folha.crop((c * 16, r * 16, c * 16 + 16, r * 16 + 16)).getchannel("A").getbbox()
                if caixa:
                    assert caixa[2] - caixa[0] <= 15 and caixa[3] - caixa[1] <= 15, (nome, r, c, caixa)


def test_conversao_nos_dois_sentidos_e_nos_dois_packs():
    if not shutil.which("node"):
        pytest.skip("node não instalado")
    entrada = "oi " + chr(0x1F600) + " " + chr(0x2764) + chr(0xFE0F) + " " + chr(0x1F98A) + " :kidilia: fim"
    for pack in ("vulpus_bp", "vulpus_chat_bp"):
        uri = (ADDON / pack / "scripts/emojis.js").as_uri()
        js = 'import { comEmojis, semEmojis } from "%s"; const a = comEmojis(%s); console.log(JSON.stringify([a, semEmojis(a)]));' % (uri, json.dumps(entrada))
        r = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ADDON, capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, r.stderr
        ida, volta = json.loads(r.stdout)
        assert chr(0x1F600) not in ida and chr(0x2764) not in ida and ":kidilia:" not in ida  # tudo virou glyph
        # volta para emoji e :nome: (o coração perde só o seletor de variação)
        volta = re.sub(chr(0xA7) + ".", "", volta)  # a ponte tira os códigos de cor logo depois (limpar)
        assert volta == entrada.replace(chr(0x2764) + chr(0xFE0F), chr(0x2764))
        assert all(0xE400 <= ord(ch) <= 0xE5FF for ch in ida if ord(ch) >= 0xE000)


def test_ponte_manda_emoji_de_verdade_para_o_discord():
    js = (ADDON / "vulpus_bp/scripts/sistemas/ponte_chat.js").read_text(encoding="utf-8")
    assert "semEmojis(t)" in js and 'import { comEmojis, semEmojis } from "../emojis.js"' in js


def test_interface_do_chat_e_do_painel_lateral():
    ui = RP / "ui"
    defs = json.loads((ui / "_ui_defs.json").read_text(encoding="utf-8"))["ui_defs"]
    assert "ui/vulpus/vulpus_emoji.json" in defs
    chat = json.loads((ui / "chat_screen.json").read_text(encoding="utf-8"))
    entrada = chat["chat_screen_content"]["modifications"][0]["value"][0]["vulpus_emoji@vulpus_emoji.raiz"]
    assert entrada["variables"] == [{"requires": "$touch", "$botao": "vulpus_emoji.botao_emoji_touch"}]  # no celular o botão é o do toque
    assert chat["chat_bottom_panel"]["modifications"][0]["control_name"] == "text_box"
    emoji = json.loads((ui / "vulpus/vulpus_emoji.json").read_text(encoding="utf-8"))
    textos = re.findall(r'"\$emoji_code": "(.)"', json.dumps(emoji, ensure_ascii=False))
    assert len(textos) >= 270 and len(set(textos)) == len(textos)  # padrão + servidor, sem repetir
    assert emoji["botao_emoji"]["text_box_name"] == "#message_text_box"
    hud = json.loads((ui / "vulpus/vulpus_hud.json").read_text(encoding="utf-8"))
    assert hud["botao_painel"]["type"] == "toggle" and hud["botao_painel"]["toggle_default_state"] is True  # interruptor que reagiu ao toque no celular
    mapeamentos = emoji["botao_emoji"]["button_mappings"]
    assert not any(m["from_button_id"] == "button.menu_ok" for m in mapeamentos)  # um toque, uma seleção (antes saíam dois emojis)
    toque = emoji["botao_emoji_touch@vulpus_emoji.botao_emoji"]["button_mappings"]
    assert toque[0]["to_button_id"] == "button.keyboard_toggle" and toque[0]["handle_select"] is True  # toque: o mapeamento do addon de referência
    assert emoji["botao_emoji"]["pressed_control"] == "normal"  # sem visual de "preso" depois de soltar o dedo
    assert '"$emoji_code": "/vulpus:hud"' in json.dumps(emoji, ensure_ascii=False)  # esconde o painel pelo chat, em qualquer aparelho
    assert emoji["painel"]["size"][0] <= 300 and emoji["painel"]["size"][1] <= 160  # painel compacto (antes 152x169+ e abas largas demais)
    b = hud["conteudo_painel"]["bindings"][0]  # um salto só: o conteúdo liga no #toggle_state do próprio interruptor
    assert b["source_control_name"] == "vulpus_painel_estado" and b["source_property_name"] == "#toggle_state" and b["target_property_name"] == "#visible"
    assert hud["botao_painel"]["sound_name"] == "random.click" and hud["botao_painel"]["size"][0] <= 30  # alavanca pequena, com som de clique
    for tex in ("emoji_botao", "emoji_cel", "alavanca_trilho", "alavanca_manopla_on", "alavanca_manopla_off"):
        assert (RP / f"textures/vulpus/ui/{tex}.png").exists()
