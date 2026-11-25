"""Emoji antes do nome (Kitsune): escolha no menu "Mudar", tag para o chat, nome sobre a cabeça e sem brecha para glyph de fora da folha."""
import json
import re
from pathlib import Path

BS = chr(92)
RAIZ = Path(__file__).resolve().parent.parent
BP = RAIZ / "addon" / "vulpus_bp" / "scripts"
CHAT = RAIZ / "addon" / "vulpus_chat_bp" / "scripts"


def ler(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def test_dados_menu_nome_e_reset():
    db, kit = ler(BP / "core/db.js"), ler(BP / "sistemas/kitsune.js")
    assert "emojiNome" in db and "[" + BS + "uE400-" + BS + "uE5FF]" in db  # só glyph da nossa folha é aceito ao ler os dados
    assert "BOTAO_EMOJI" in kit and "menuEmojiNome" in kit and "definirEmojiNome" in kit
    assert 'd.emojiNome = ""' in kit  # a staff que reseta o visual também tira o emoji
    assert "const emoji = emojiNomeDe(player)" in kit  # nome sobre a cabeça, chat e placar usam nomeExibido
    assert "if (!temSelo(player) && !ehDono(player)) return \"\"" in kit  # só com o selo Kitsune ou dono


def test_tag_do_chat_e_linha():
    canal, fmt, ident = ler(CHAT / "canal.js"), ler(CHAT / "formato.js"), ler(BP / "sistemas/identidade.js")
    assert "vulpus:emo:" in ident and "TAG_EMO" in ident
    assert r"/^vulpus:emo:(e[4-5][0-9a-f]{2})$/" in canal  # só a faixa E400 a E5FF
    assert "identidade.emoji" in fmt and fmt.index("emojiNome + (pintar(") > 0
    # a linha do chat: o emoji vem imediatamente antes do nome (depois da tag do clã)
    assert fmt.index("${cla}${nomeFinal}") > 0


def test_grupos_do_menu_batem_com_a_folha():
    js = ler(BP / "scripts/emojis_grupos.js") if (BP / "scripts/emojis_grupos.js").exists() else ler(BP / "emojis_grupos.js")
    glyphs = re.findall(re.escape(BS) + "u(E[45][0-9A-F]{2})", js)
    padrao = json.loads(ler(RAIZ / "addon/tools/emojis_padrao.json"))
    assert len(glyphs) == len(padrao) and all(0xE500 <= int(g, 16) <= 0xE5FF for g in glyphs)
