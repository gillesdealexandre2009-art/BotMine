"""/perfil unificado (tudo do /info + Instagram aprovado + frase + mortes em geral) e /perfilconfig."""
import asyncio
from io import BytesIO

from PIL import Image

import textos_perfil as TP
from cogs.info import resumo_para_perfil
from cogs.perfil_config import limpar_bio
from cogs_minecraft.ponte import validar_evento
from database import Banco
from utils.cartao_perfil import renderizar_cartao_perfil

G, U = 1, 10


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ frase do perfil
def test_limpar_bio_tira_links_convites_mencoes_e_corta():
    r, cortada = limpar_bio("oi <@123> @everyone https://discord.gg/abc veja site.com/x e www.golpe.com   fim")
    assert r == "oi veja e fim" and not cortada
    assert limpar_bio("a" * 300) == ("a" * 100, True)
    assert limpar_bio(None) == ("", False)
    assert limpar_bio("x‮texto​") == ("x texto", False)  # caracteres de controle e de inversão de texto saem
    assert limpar_bio("https://so-link.com") == ("", False)  # sobra nada: o comando recusa


# ------------------------------------------------------------------ banco
def test_perfil_config_padrao_e_mudancas_parciais(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            assert await b.perfil_config_obter(G, U) == {"bio": "", "mostrar_instagram": 1, "mostrar_jogo": 1}  # quem nunca configurou: tudo à mostra
            assert (await b.perfil_config_definir(G, U, bio="minha frase"))["bio"] == "minha frase"
            r = await b.perfil_config_definir(G, U, mostrar_jogo=False)  # só muda o que veio
            assert r == {"bio": "minha frase", "mostrar_instagram": 1, "mostrar_jogo": 0}
            r = await b.perfil_config_definir(G, U, mostrar_instagram=False, bio="")
            assert r == {"bio": "", "mostrar_instagram": 0, "mostrar_jogo": 0}
            assert await b.perfil_config_obter(G, 99) == {"bio": "", "mostrar_instagram": 1, "mostrar_jogo": 1}  # por pessoa
            assert len((await b.perfil_config_definir(G, U, bio="b" * 300))["bio"]) == 100
        finally:
            await b.fechar()

    rodar(c)


def test_mortes_em_geral_total_do_jogo_e_causa_mais_comum(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            assert await b.mc_mortes_de(G, "Raposa") is None  # ainda sem registro
            await b.mc_morte_registrar(G, "Raposa", 37, "queda")  # o jogo guarda 37 mortes: o total vale
            await b.mc_morte_registrar(G, "  raposa ", 38, "queda")  # mesmo nick (maiúscula e espaços não importam)
            await b.mc_morte_registrar(G, "Raposa", 39, "lava")
            m = await b.mc_mortes_de(G, "RAPOSA")
            assert m is not None and m["total"] == 39 and m["comum"] == "queda" and m["comum_n"] == 2 and m["ultima"] == "lava"
            await b.mc_morte_registrar(G, "Raposa", 0, "fogo")  # o jogo não mandou o total: a conta daqui segue (+1) e nunca volta atrás
            assert (await b.mc_mortes_de(G, "Raposa"))["total"] == 40  # type: ignore[index]
            await b.mc_morte_registrar(G, "Lobo", 0, "vazio")
            assert (await b.mc_mortes_de(G, "Lobo"))["total"] == 1 and await b.mc_mortes_de(2, "Lobo") is None  # type: ignore[index]
        finally:
            await b.fechar()

    rodar(c)


def test_evento_de_morte_leva_o_total_do_jogo():
    ev = validar_evento({"t": "morte", "nome": "Raposa", "causa": "queda", "mortes": 37})
    assert ev is not None and ev["mortes"] == 37 and ev["causa"] == "queda"
    assert validar_evento({"t": "morte", "nome": "Raposa", "causa": "queda"})["mortes"] == 0  # type: ignore[index]  # jogo antigo: sem o total
    assert validar_evento({"t": "morte", "nome": "Raposa", "causa": "queda", "mortes": -5})["mortes"] == 0  # type: ignore[index]
    assert validar_evento({"t": "morte", "nome": "Raposa", "mortes": "lixo"})["mortes"] == 0  # type: ignore[index]


# ------------------------------------------------------------------ cartão
def test_linha_de_mortes():
    assert TP.linha_mortes(1, "queda", 1) == "1 morte"
    assert TP.linha_mortes(37, "explosao", 12) == "37 mortes · mais comum: explosão (12)"
    assert TP.linha_mortes(5, "causa_nova", 3) == "5 mortes · mais comum: causa_nova (3)"  # causa que não conhecemos aparece como veio


def test_resumo_para_perfil():
    dados = {
        "vinculo": {"mc_nome": "Raposa"}, "nick": "Raposa", "tempo": object(), "total_s": 3600, "maior_s": 1800, "sessao_s": 60, "visto_em": 0,
        "online": True, "voz_min": 90, "posicoes": {"total": (12, 87, 0), "call": (3, 60, 0)},
    }
    r = resumo_para_perfil(dados)
    assert r is not None and r["nick"] == "Raposa" and r["agora"] and r["visto"] is None and r["call"]
    assert r["posicoes"] == {"total": "#12 de 87", "call": "#3 de 60"}
    assert resumo_para_perfil({**dados, "vinculo": None}) is None and resumo_para_perfil({**dados, "tempo": None}) is None
    off = resumo_para_perfil({**dados, "online": False, "voz_min": 0})
    assert off is not None and off["agora"] is None and off["visto"] and off["call"] is None


def _png(**extras):
    base = dict(nome="[KNT] Shebutler", titulo="Raposa Lunar", saldo=205, nivel=17, xp_total=16700, sequencia=3)
    base.update(extras)
    img = Image.open(BytesIO(renderizar_cartao_perfil(**base)))
    assert img.format == "PNG" and img.size == (1672, 941)
    return img


def test_cartao_completo_e_todos_os_casos_de_borda():
    jogo = {"nick": "Shebutler", "total": "42 h 10 min", "maior": "5 h", "call": "12 h", "agora": None, "visto": "há 3 h", "posicoes": {"total": "#12 de 87"}}
    completo = _png(instagram="shebutler.mc", bio="Construindo a toca mais bonita!", jogo=jogo, mortes=TP.linha_mortes(37, "queda", 12), kitsune=True)
    vazio = _png()  # sem nada novo: continua saindo (compatível com o cartão antigo)
    assert completo.tobytes() != vazio.tobytes()  # o conteúdo novo muda mesmo a imagem
    _png(jogo_msg=TP.JOGO_SEM_VINCULO_VOCE)
    _png(instagram="um_perfil_com_nome_bem_comprido_aaaaaa", bio="x" * 400)  # etiqueta não cabe ao lado do título: vai para a linha de baixo
    _png(nome="N" * 80, titulo="T" * 80, instagram="a" * 30, bio="ç" * 100, mortes="9" * 90)
    _png(jogo={"nick": "x", "total": None, "maior": None, "call": None, "agora": "5 min"}, mortes=None)
