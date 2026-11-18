"""Regras puras do portal do parceiro e das páginas: rascunho, imagem, páginas, links e slugs."""
import io

import pytest
from PIL import Image

from utils import portal as P


def _imagem(formato="PNG", tamanho=(400, 300), cor=(200, 80, 20)):
    b = io.BytesIO()
    Image.new("RGB", tamanho, cor).save(b, format=formato)
    return b.getvalue()


def test_rascunho_valida_e_mantem_o_que_ja_estava():
    dados, erros = P.validar_rascunho({"nome": "  Toca   do Lobo ", "convite": "discord.gg/abc123", "modalidade_pedida": "mega", "cor": "#AABBCC"})
    assert not erros and dados["nome"] == "Toca do Lobo" and dados["convite"] == "https://discord.gg/abc123" and dados["cor"] == "#aabbcc"
    depois, erros = P.validar_rascunho({"nome": "x", "descricao": "oi"}, dados)
    assert erros == {"nome": "O nome precisa ter de 2 a 80 caracteres."}
    assert depois["nome"] == "Toca do Lobo" and depois["descricao"] == "oi"  # o erro não apaga o valor antigo


def test_rascunho_rejeita_campos_ruins():
    _d, erros = P.validar_rascunho({"convite": "isso nao e convite!!!", "modalidade_pedida": "ultra", "cor": "vermelho", "banner_id": "../../etc", "etapa": 9, "equipe_ativa": "sim", "canal_id": "abc"})
    assert set(erros) == {"convite", "modalidade_pedida", "cor", "banner_id", "etapa", "equipe_ativa", "canal_id"}
    _d, erros = P.validar_rascunho({"texto": "a" * 4000, "descricao": "b" * 301})
    assert set(erros) == {"texto", "descricao"}


def test_pitch_mantem_quebras_e_tira_mencao_em_massa():
    t = P.limpar_pitch("Oi @everyone\r\n\r\n\r\n\r\nvem <@123> <@&9> pra cá @here\x00")
    assert "@everyone" not in t.replace("@​everyone", "") and "<@" not in t and "@here" not in t.replace("@​here", "") and "\n\n\n" not in t and "\x00" not in t


def test_faltando_para_enviar_depende_da_modalidade():
    base, _ = P.validar_rascunho({"nome": "Toca", "convite": "https://discord.gg/abc", "descricao": "d", "texto": "t", "sem_vetos": True})
    assert P.faltando_para_enviar(base) == []
    mega, _ = P.validar_rascunho({"modalidade_pedida": "mega"}, base)
    assert P.faltando_para_enviar(mega) == ["equipe_ativa", "canal_id"]


def test_imagem_valida_e_reencoda():
    mime, dados, tam = P.processar_imagem(_imagem("PNG", (3000, 1000)), "banner")
    assert mime == "image/webp" and max(tam) == 1600 and Image.open(io.BytesIO(dados)).format == "WEBP"
    assert P.processar_imagem(_imagem("JPEG"), "logo")[0] == "image/webp"


@pytest.mark.parametrize("bruto,tipo", [
    (b"", "banner"), (b"nao sou imagem" * 10, "banner"), (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "banner"),
    (_imagem("GIF"), "banner"), (_imagem("PNG", (10, 10)), "banner"), ("GRANDE", "banner"), (_imagem(), "capa"),
])
def test_imagem_invalida(bruto, tipo):
    if bruto == "GRANDE":
        bruto = b"x" * (P.MAX_IMAGEM_BYTES + 1)
    with pytest.raises(P.ImagemInvalida):
        P.processar_imagem(bruto, tipo)


def test_slug_regras_e_sugestao():
    assert P.slug_valido("Toca-do-Lobo") == (True, "toca-do-lobo")
    for ruim in ("ab", "-abc", "abc-", "a--b", "admin", "com espaço", "x" * 40, "../x"):
        assert P.slug_valido(ruim)[0] is False
    assert P.sugerir_slug("Toca do Lobo!", {"toca-do-lobo"}) == "toca-do-lobo-2"
    assert P.sugerir_slug("admin", set()) not in P.RESERVADOS


@pytest.mark.parametrize("url", [
    "http://exemplo.com", "javascript:alert(1)", "data:text/html,x", "https://bit.ly/abc", "https://sub.grabify.link/x", "https://user:senha@exemplo.com",
    "https://1.2.3.4/x", "https://exemplo", "https://exemplo.com:8443/x", "https://exemplo.com/ x", "//exemplo.com",
])
def test_links_inseguros_barrados(url):
    assert P.url_https_segura(url)[0] is False


def test_link_bom_e_extra_bloqueado():
    assert P.url_https_segura("https://www.youtube.com/@canal") == (True, "https://www.youtube.com/@canal")
    assert P.url_https_segura("https://ruim.example.com/x", frozenset({"example.com"}))[0] is False


def test_pagina_limpa_e_limita():
    entrada = {
        "tema": "inexistente", "fonte": "comic", "cor": "azul", "fundo": "../x", "titulo": "  Meu   canto  ", "bio": "oi",
        "blocos": [
            {"tipo": "texto", "titulo": "Sobre", "texto": "linha 1\n\n\n\nlinha 2 @everyone"},
            {"tipo": "links", "itens": [{"rotulo": "Canal", "url": "https://youtube.com/@x", "icone": "youtube"}, {"rotulo": "Ruim", "url": "javascript:alert(1)"}, {"rotulo": "", "url": "https://x.com/a"}]},
            {"tipo": "cartao_minecraft"}, {"tipo": "script"}, {"tipo": "separador"},
        ],
    }
    dados, erros = P.validar_pagina(entrada, "parceiro")
    assert dados["tema"] == "madeira" and dados["fonte"] == "alegreya" and dados["cor"] == "#e5731c" and dados["fundo"] is None and dados["titulo"] == "Meu canto"
    assert [b["tipo"] for b in dados["blocos"]] == ["texto", "links", "separador"]
    assert dados["blocos"][1]["itens"] == [{"rotulo": "Canal", "url": "https://youtube.com/@x", "icone": "youtube"}]
    assert {"blocos.1.itens.1", "blocos.1.itens.2", "blocos.2", "blocos.3"} <= set(erros)
    assert "@everyone" not in dados["blocos"][0]["texto"].replace("@​everyone", "")


def test_pagina_kitsune_aceita_cartao_minecraft_e_limites():
    dados, erros = P.validar_pagina({"blocos": [{"tipo": "cartao_minecraft"}] + [{"tipo": "separador"}] * 20}, "kitsune")
    assert dados["blocos"][0] == {"tipo": "cartao_minecraft"} and len(dados["blocos"]) == P.MAX_BLOCOS and "blocos" in erros
    _d, erros = P.validar_pagina({"titulo": "ganhe nitro gratis aqui"}, "kitsune")
    assert "titulo" in erros
    assert P.validar_pagina("não é dict", "kitsune")[1] == {"pagina": "Página inválida."}
