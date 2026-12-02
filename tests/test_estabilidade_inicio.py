"""Inicialização: módulo que não carrega e comandos que não sincronizam não podem passar em silêncio (aviso à administração e diagnóstico).
Tudo simulado: nada aqui fala com o Discord."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import main
from cogs.seguranca import Seguranca


def bot_para_teste():
    bot = main.Kiza()
    bot.banco = SimpleNamespace(conectar=AsyncMock(), reembolsar_jogos_pendentes=AsyncMock(return_value=[]), fechar=AsyncMock())
    return bot


def erro_http(status=400):
    return discord.HTTPException(SimpleNamespace(status=status, reason="Bad Request"), "falhou")


def inicializar(bot, falhas_de_cog=(), sync=None, minecraft=False, minecraft_falha=False):
    async def carregar(nome):
        if nome.split(".")[-1] in falhas_de_cog or (nome == "cogs_minecraft" and minecraft_falha):
            raise RuntimeError("quebrou ao importar")

    carregador = AsyncMock(side_effect=carregar)
    with patch.object(main.servidores, "carregar_do_banco", AsyncMock()), patch.object(main.config, "COGS", ["moderacao", "xp", "ticket"]), patch.object(
        main.config, "ENABLE_MINECRAFT", minecraft
    ), patch.object(main.config, "DEV_GUILD_ID", 0), patch.object(bot, "load_extension", carregador), patch.object(bot.tree, "sync", sync or AsyncMock()):
        asyncio.run(bot.setup_hook())
    return carregador


def test_inicializacao_limpa_nao_registra_problema():
    bot = bot_para_teste()
    inicializar(bot)
    assert bot.problemas_de_inicio == []


def test_modulo_que_nao_carrega_nao_derruba_os_outros_e_fica_registrado():
    bot = bot_para_teste()
    carregador = inicializar(bot, falhas_de_cog={"xp"})
    assert [p[0] for p in bot.problemas_de_inicio] == ["cog_xp"]
    chave, titulo, explicacao, sugestao = bot.problemas_de_inicio[0]
    assert "xp" in titulo and "RuntimeError" in titulo and "log do Railway" in sugestao
    assert carregador.await_count == 3  # os outros módulos foram carregados mesmo assim


def test_sincronizacao_de_comandos_que_falha_e_comunicada_com_o_codigo_real():
    bot = bot_para_teste()
    inicializar(bot, sync=AsyncMock(side_effect=erro_http(429)))
    assert [p[0] for p in bot.problemas_de_inicio] == ["sync_comandos"]
    assert "429" in bot.problemas_de_inicio[0][1]  # o status que o Discord devolveu, sem inventar código


def test_ponte_do_minecraft_que_nao_carrega_fica_registrada():
    bot = bot_para_teste()
    inicializar(bot, minecraft=True, minecraft_falha=True)
    assert [p[0] for p in bot.problemas_de_inicio] == ["cogs_minecraft"]


def test_aviso_vai_para_os_logs_gerais_so_quando_ha_problema():
    async def c():
        bot = bot_para_teste()
        guilds = [SimpleNamespace(id=1)]
        with patch.object(type(bot), "guilds", property(lambda self: guilds)), patch.object(main, "enviar_log", AsyncMock(return_value=True)) as enviar:
            await bot._avisar_problemas_de_inicio()
            enviar.assert_not_called()  # sem problema, sem barulho
            bot.problemas_de_inicio.append(("cog_xp", "O módulo «xp» não carregou", "fora do ar", "ver o log"))
            await bot._avisar_problemas_de_inicio()
            enviar.assert_awaited_once()
            assert enviar.await_args.args[2] == "logs_gerais"
            assert "xp" in enviar.await_args.kwargs["embed"].fields[0].name

    asyncio.run(c())


def test_falha_ao_avisar_nao_derruba_a_inicializacao():
    async def c():
        bot = bot_para_teste()
        bot.problemas_de_inicio.append(("x", "t", "e", "s"))
        with patch.object(type(bot), "guilds", property(lambda self: [SimpleNamespace(id=1)])), patch.object(main, "enviar_log", AsyncMock(side_effect=RuntimeError("canal sumiu"))):
            await bot._avisar_problemas_de_inicio()  # não levanta

    asyncio.run(c())


def test_auditoria_de_seguranca_mostra_os_problemas_de_inicio():
    async def c():
        banco = SimpleNamespace(
            cfg=AsyncMock(return_value={}), grupos_cargos=AsyncMock(return_value={}), listar_cargos_xp=AsyncMock(return_value=[]), mapa_niveis=AsyncMock(return_value={})
        )
        bot = SimpleNamespace(banco=banco, problemas_de_inicio=[("cog_xp", "O módulo «xp» não carregou", "fora do ar", "ver o log")])
        cog = Seguranca.__new__(Seguranca)
        cog.bot = bot
        with patch("cogs.seguranca.seg.auditar", return_value=[]), patch("cogs.seguranca.ids_header", AsyncMock(return_value=(0, 0))), patch(
            "cogs.seguranca.problemas_de_moderacao", return_value=[]
        ):
            riscos = await cog.rodar_auditoria(MagicMock(spec=discord.Guild, id=1))
        assert [r.codigo for r in riscos] == ["cog_xp"] and riscos[0].gravidade == "alta"

    asyncio.run(c())
