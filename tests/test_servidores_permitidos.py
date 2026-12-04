"""Lista de servidores permitidos: fora da casa a Kiza não age (loops, listeners, comandos, IA); a casa segue como sempre."""
import asyncio
import importlib
import inspect
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from discord.ext import commands

import config
from database import Banco
from parcerias_fakes import CASA, PARC1, PARC2, FakeBot, FakeGuild
from utils import servidores


@pytest.fixture(autouse=True)
def limpo():
    servidores.descarregar()
    yield
    servidores.descarregar()


def rodar(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


def msg(gid):
    return SimpleNamespace(guild=SimpleNamespace(id=gid) if gid else None)


def test_sem_lista_carregada_tudo_continua_permitido_nao_quebra_a_producao():
    assert not servidores.carregado()
    assert servidores.servidor_permitido(PARC1) and servidores.servidor_permitido(CASA) and servidores.evento_permitido("message", [msg(PARC1)])
    assert servidores.comando_permitido(PARC1, "ping")


def test_servidor_permitido_so_casa():
    servidores.carregar({CASA: "casa", PARC1: "parceiro", PARC2: "pendente"})
    assert servidores.servidor_permitido(CASA)
    assert not servidores.servidor_permitido(PARC1) and not servidores.servidor_permitido(PARC2)
    assert not servidores.servidor_permitido(999)  # desconhecido conta como pendente
    assert servidores.servidor_permitido(None)  # DM não é decidido aqui
    assert servidores.tipo_do_servidor(999) == "pendente"


def test_comandos_fora_da_casa_so_os_de_parceria():
    servidores.carregar({CASA: "casa", PARC1: "parceiro", PARC2: "pendente"})
    assert servidores.comando_permitido(CASA, "daily") and servidores.comando_permitido(CASA, "parceria listar")
    assert servidores.comando_permitido(PARC1, "parceria vincular") and servidores.comando_permitido(PARC1, "parceria editar")
    assert servidores.comando_permitido(PARC1, "parceria canal") and servidores.comando_permitido(PARC1, "parceria status")
    assert not servidores.comando_permitido(PARC1, "daily") and not servidores.comando_permitido(PARC1, "parceria listar")
    assert not servidores.comando_permitido(PARC1, "parceria aprovar") and not servidores.comando_permitido(PARC1, "setup")
    # pendente: só vincular e sair
    assert servidores.comando_permitido(PARC2, "parceria vincular") and servidores.comando_permitido(PARC2, "parceria sair")
    assert not servidores.comando_permitido(PARC2, "parceria editar") and not servidores.comando_permitido(PARC2, "xp")


def test_eventos_de_servidor_nao_permitido_sao_descartados():
    servidores.carregar({CASA: "casa", PARC1: "parceiro"})
    for nome in ("message", "member_join", "raw_reaction_add", "voice_state_update", "member_update", "thread_create"):
        assert servidores.evento_permitido(nome, [msg(CASA)])
        assert not servidores.evento_permitido(nome, [msg(PARC1)]), nome
    assert not servidores.evento_permitido("raw_reaction_add", [SimpleNamespace(guild_id=PARC1)])
    assert servidores.evento_permitido("raw_reaction_add", [SimpleNamespace(guild_id=CASA)])
    assert not servidores.evento_permitido("member_ban", [type("Guild", (), {"id": PARC1})()])
    assert not servidores.evento_permitido("reaction_add", [SimpleNamespace(message=msg(PARC1)), None])
    # a entrada e a saída do bot sempre passam (é por elas que o servidor vira pendente ou some)
    assert servidores.evento_permitido("guild_join", [SimpleNamespace(id=PARC1)]) and servidores.evento_permitido("guild_remove", [SimpleNamespace(id=PARC1)])
    assert servidores.evento_permitido("ready", [])
    assert servidores.evento_permitido("message", [msg(None)])  # DM


def test_todo_listener_de_cog_e_barrado_fora_da_casa():
    """Revisão de cada cog: nenhum listener (on_message, on_member_join, ...) recebe evento de servidor que não é da casa."""
    servidores.carregar({CASA: "casa", PARC1: "parceiro"})
    eventos = set()
    for nome in config.COGS:
        modulo = importlib.import_module(f"cogs.{nome}")
        for _n, classe in inspect.getmembers(modulo, inspect.isclass):
            if issubclass(classe, commands.Cog) and classe.__module__ == modulo.__name__:
                for _m, f in inspect.getmembers(classe, inspect.isfunction):
                    eventos.update(getattr(f, "__cog_listener_names__", []))
    assert {"on_message", "on_member_join", "on_raw_reaction_add"} <= eventos
    liberados = set()
    for ev in eventos:
        nome = ev[3:]
        if servidores.evento_permitido(nome, [SimpleNamespace(guild=SimpleNamespace(id=PARC1), guild_id=PARC1)]):
            liberados.add(nome)
    assert liberados <= {"ready", "guild_join", "guild_remove"} and "ready" in liberados  # guild_join/remove eram do cog de parcerias


def test_seed_unico_e_idempotente():
    async def corpo(b):
        assert await b.semear_casa([(CASA, "VULPUS"), (PARC1, "Outro")]) is True
        assert await b.servidores_tipos() == {CASA: "casa", PARC1: "casa"}  # adota todos os atuais
        await b.servidor_definir(PARC1, "parceiro")  # o dono ajustou depois
        assert await b.semear_casa([(CASA, "VULPUS"), (PARC1, "Outro"), (PARC2, "Novo")]) is False  # não roda de novo
        assert await b.servidores_tipos() == {CASA: "casa", PARC1: "parceiro"}

    rodar(corpo)


def test_seed_com_servidores_casa_explicito():
    async def corpo(b):
        await b.semear_casa([(CASA, "VULPUS"), (PARC1, "Outro")], [CASA])
        assert await b.servidores_tipos() == {CASA: "casa"}  # só o escolhido

    rodar(corpo)


def test_seed_com_id_explicito_errado_cai_para_adotar_todos():
    async def corpo(b):
        await b.semear_casa([(CASA, "VULPUS")], [424242])
        tipos = await b.servidores_tipos()
        assert tipos[CASA] == "casa" and tipos[424242] == "casa"  # a produção não fica sem casa

    rodar(corpo)


def test_adotar_atuais_e_carregar_do_banco():
    async def corpo(b):
        bot = FakeBot(b)
        bot._guilds = {CASA: FakeGuild(CASA, "VULPUS"), PARC1: FakeGuild(PARC1, "X")}
        # antes do seed: lista não vale
        assert await servidores.carregar_do_banco(b, []) is False and not servidores.carregado()
        novos = await servidores.adotar_atuais(bot, [])
        assert novos == [] and servidores.servidor_permitido(CASA) and servidores.servidor_permitido(PARC1)  # adotou todos como casa
        # reinício: carrega do banco, e o servidor que entrou com o bot desligado vira pendente
        servidores.descarregar()
        assert await servidores.carregar_do_banco(b, []) is True
        bot._guilds[PARC2] = FakeGuild(PARC2, "Novo")
        assert await servidores.adotar_atuais(bot, []) == [PARC2]
        assert not servidores.servidor_permitido(PARC2) and servidores.tipo_do_servidor(PARC2) == "pendente"
        # SERVIDORES_CASA sempre vira casa
        await servidores.carregar_do_banco(b, [PARC2])
        servidores.carregar(await b.servidores_tipos())
        assert servidores.servidor_permitido(PARC2)

    rodar(corpo)


# ------------------------------------------------------------------ com o bot de verdade
def bot_real(*guilds):
    from main import Kiza

    bot = Kiza()
    for g in guilds:
        bot._connection._guilds[g.id] = g
    return bot


def test_bot_guilds_so_devolve_a_casa_e_vida_continua_funcionando_na_casa():
    from cogs.vida import Vida

    async def c():
        bot = bot_real(FakeGuild(CASA, "VULPUS"), FakeGuild(PARC1, "Parceiro"))
        servidores.carregar({CASA: "casa", PARC1: "parceiro"})
        assert [g.id for g in bot.guilds] == [CASA] and {g.id for g in bot.todas_guilds} == {CASA, PARC1}
        vida = Vida(bot)
        vistos = []
        with patch.object(Vida, "_tique", new=AsyncMock(side_effect=lambda guild, agora: vistos.append(guild.id))):
            await Vida.relogio.coro(vida)  # o relógio das mensagens aleatórias (vida.py)
        assert vistos == [CASA]  # a casa segue com o relógio; o parceiro não ganha nada
        servidores.descarregar()
        vistos.clear()
        with patch.object(Vida, "_tique", new=AsyncMock(side_effect=lambda guild, agora: vistos.append(guild.id))):
            await Vida.relogio.coro(vida)
        assert sorted(vistos) == [CASA, PARC1]  # sem lista carregada: comportamento de sempre

    asyncio.run(c())


def test_todos_os_loops_dos_cogs_iteram_bot_guilds_filtrado():
    """Nenhum cog usa `todas_guilds`/`_connection.guilds` (que ignoram a lista): só `bot.guilds`, que já é filtrado."""
    import pathlib

    raiz = pathlib.Path(__file__).resolve().parent.parent
    permitido = {"parcerias.py", "perguntas_do_dia.py", "bump_servidor.py"}  # perguntas_do_dia e bump_servidor só agem onde o admin do parceiro ligou o módulo
    for pasta in ("cogs", "cogs_minecraft"):
        for arq in (raiz / pasta).rglob("*.py"):
            if arq.name in permitido:
                continue
            fonte = arq.read_text(encoding="utf-8")
            assert "todas_guilds" not in fonte and "_connection.guilds" not in fonte, arq


def test_dispatch_descarta_eventos_de_parceiro_e_entrega_os_da_casa():
    async def c():
        bot = bot_real(FakeGuild(CASA, "VULPUS"), FakeGuild(PARC1, "Parceiro"))
        bot.loop = asyncio.get_running_loop()
        servidores.carregar({CASA: "casa", PARC1: "parceiro"})
        vistos = []

        async def ouvinte(m):
            vistos.append(m.guild.id)

        bot.add_listener(ouvinte, "on_message")
        entradas = []

        async def entrou(g):
            entradas.append(g.id)

        bot.add_listener(entrou, "on_guild_join")
        bot.dispatch("message", msg(PARC1))
        bot.dispatch("message", msg(CASA))
        bot.dispatch("guild_join", SimpleNamespace(id=PARC1))
        await asyncio.sleep(0.05)
        assert vistos == [CASA] and entradas == [PARC1]

    asyncio.run(c())


def test_cerebro_xp_automod_saudade_nao_recebem_mensagem_de_parceiro_nem_gastam_ia():
    from cogs.cerebro import Cerebro
    from cogs.saudade import Saudade
    from cogs.xp import XP
    from cogs.automod import Automod

    async def c():
        bot = bot_real(FakeGuild(CASA, "VULPUS"), FakeGuild(PARC1, "Parceiro"))
        bot.loop = asyncio.get_running_loop()
        servidores.carregar({CASA: "casa", PARC1: "parceiro"})
        espioes = {}
        for classe in (Cerebro, Saudade, XP, Automod):
            espiao = AsyncMock()
            espioes[classe.__name__] = espiao

            async def ouvinte(m, _e=espiao):
                await _e(m)

            bot.add_listener(ouvinte, "on_message")
        api = AsyncMock()
        with patch.object(Cerebro, "_chamar_api", api):
            bot.dispatch("message", msg(PARC1))
            await asyncio.sleep(0.05)
        assert all(e.await_count == 0 for e in espioes.values()) and api.await_count == 0
        bot.dispatch("message", msg(CASA))
        await asyncio.sleep(0.05)
        assert all(e.await_count == 1 for e in espioes.values())

    asyncio.run(c())


def test_tree_barra_comando_fora_da_casa_menos_vincular():
    from main import KizaTree, ServidorNaoPermitido

    async def c():
        bot = bot_real(FakeGuild(CASA, "VULPUS"))
        servidores.carregar({CASA: "casa", PARC1: "parceiro", PARC2: "pendente"})
        tree = bot.tree
        assert isinstance(tree, KizaTree)

        def inter(gid, nome):
            return SimpleNamespace(guild_id=gid, command=SimpleNamespace(qualified_name=nome))

        assert await tree.interaction_check(inter(CASA, "daily"))
        assert await tree.interaction_check(inter(None, "daily"))  # DM
        assert await tree.interaction_check(inter(PARC1, "parceria vincular")) and await tree.interaction_check(inter(PARC2, "parceria vincular"))
        for gid, nome in ((PARC1, "daily"), (PARC1, "parceria listar"), (PARC2, "parceria editar"), (PARC2, "setup")):
            with pytest.raises(ServidorNaoPermitido):
                await tree.interaction_check(inter(gid, nome))

    asyncio.run(c())


def test_guild_join_vira_pendente_e_guild_remove_limpa():
    from cogs.parcerias import Parcerias

    async def corpo(b):
        bot = FakeBot(b)
        cog = Parcerias(bot)
        await b.semear_casa([(CASA, "VULPUS")])
        servidores.carregar(await b.servidores_tipos())
        novo = FakeGuild(PARC1, "Estranho")
        bot._guilds[PARC1] = novo
        await cog.on_guild_join(novo)
        assert servidores.tipo_do_servidor(PARC1) == "pendente" and await b.servidor_tipo(PARC1) == "pendente"
        await cog.on_guild_remove(novo)
        assert await b.servidor_tipo(PARC1) is None
        await cog.on_guild_remove(FakeGuild(CASA, "VULPUS"))  # a casa nunca some da lista
        assert await b.servidor_tipo(CASA) == "casa"

    rodar(corpo)


def test_comandos_do_dono_ajustam_a_lista():
    from cogs.parcerias import Parcerias
    from parcerias_fakes import DONO, ZE, FakeInteracao, FakeMembro

    async def corpo(b):
        bot = FakeBot(b)
        casa = FakeGuild(CASA, "VULPUS", dono=DONO)
        bot._guilds[CASA] = casa
        await b.semear_casa([(CASA, "VULPUS")])
        servidores.carregar(await b.servidores_tipos())
        cog = Parcerias(bot)
        it = FakeInteracao(bot, casa, FakeMembro(ZE, casa))
        await cog.casa_adicionar.callback(cog, it, str(PARC1))
        assert "Só o dono" in it.textos and not servidores.servidor_permitido(PARC1)
        it = FakeInteracao(bot, casa, FakeMembro(DONO, casa))
        await cog.casa_adicionar.callback(cog, it, str(PARC1))
        assert servidores.servidor_permitido(PARC1) and await b.servidor_tipo(PARC1) == "casa"
        await cog.casa_remover.callback(cog, it, str(PARC1))
        assert not servidores.servidor_permitido(PARC1)
        await cog.casa_remover.callback(cog, it, str(CASA))  # não tira o servidor onde está
        assert servidores.servidor_permitido(CASA)
        await cog.casa_listar.callback(cog, it)
        assert "VULPUS" in it.textos

    rodar(corpo)


def test_seed_adota_so_o_servidor_que_tem_canal_conhecido():
    import config

    class GuildComCanais(FakeGuild):
        def __init__(self, gid, nome, canais):
            super().__init__(gid, nome)
            self._canais = canais

        def get_channel(self, cid):
            return object() if cid in self._canais else None

    async def corpo(b):
        bot = FakeBot(b)
        bot._guilds = {CASA: GuildComCanais(CASA, "VULPUS", {config.CANAL_SEJA_KITSUNE_ID}), PARC1: GuildComCanais(PARC1, "Sonhe", set())}
        await servidores.adotar_atuais(bot, [])
        assert servidores.servidor_permitido(CASA)
        assert servidores.tipo_do_servidor(PARC1) == "pendente"  # o outro servidor não vira casa por estar com o bot

    rodar(corpo)
