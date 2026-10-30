"""Kitsune perdido: banido COM PROVAS = perde o Kitsune, sem revogação e sem devolução. Sem provas, nada muda."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import textos
from cogs import apoio, moderacao
from cogs_minecraft.ponte import Ponte
from database import Banco

G, U, STAFF = 1, 10, 99


def rodar(c):
    return asyncio.run(c())


def com_banco(corpo):
    async def c():
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    rodar(c)


def guild_falso(membro=None):
    g = MagicMock(spec=discord.Guild)
    g.id = G
    g.owner_id = 1234
    g.me = SimpleNamespace(guild_permissions=SimpleNamespace(ban_members=True))
    g.get_member = lambda i: membro if membro is not None and membro.id == i else None
    g.get_role = lambda i: None
    g.ban = AsyncMock()
    return g


def interacao(guild):
    i = MagicMock()
    i.guild = guild
    i.user = SimpleNamespace(id=STAFF, mention=f"<@{STAFF}>")
    i.response.defer = AsyncMock()
    i.followup.send = AsyncMock()
    return i


# ------------------------------------------------------------------ banco e migração
def test_migracao_cria_a_tabela_e_a_coluna_de_prova():
    async def corpo(b):
        cols = [r["name"] for r in await b._todos("PRAGMA table_info(casos)")]
        assert "prova" in cols
        tabela = await b._um("SELECT name FROM sqlite_master WHERE type='table' AND name='kitsune_perdido'")
        assert tabela is not None
        assert (await b._um("SELECT MAX(versao) AS v FROM schema_versao"))["v"] >= 26

    com_banco(corpo)


def test_marca_bloqueia_o_registro_do_selo_por_qualquer_caminho_e_liberar_destrava():
    async def corpo(b):
        antes, depois = await b.mc_kitsune_registrar(G, U, True, 0)
        assert depois["ativo"] is True
        await b.kitsune_perdido_marcar(G, U, 7, STAFF, "xray", "Anexo: http://x")
        assert (await b.kitsune_perdido_de(G, U))["caso_numero"] == 7
        for ate in (0, 4_000_000_000_000):  # compra, prêmio ou jogo: nenhum consegue ativar
            _a, d = await b.mc_kitsune_registrar(G, U, True, ate)
            assert d == {"ativo": False, "ate": 0}
        assert (await b.mc_kitsune_de(G, U))["ativo"] == 0
        assert await b.kitsune_perdido_liberar(G, U, STAFF, "erro da staff") is True
        assert await b.kitsune_perdido_de(G, U) is None
        assert (await b.kitsune_perdido_registro(G, U))["liberado_por"] == STAFF  # fica o histórico
        _a, d = await b.mc_kitsune_registrar(G, U, True, 0)
        assert d["ativo"] is True
        assert await b.kitsune_perdido_liberar(G, U, STAFF, "de novo") is False

    com_banco(corpo)


# ------------------------------------------------------------------ /ban
def _ban(banco, anexo=None, texto=None):
    cog = moderacao.Moderacao(SimpleNamespace(banco=banco, user=SimpleNamespace(id=5), get_cog=lambda _n: None))
    guild = guild_falso()
    inter = interacao(guild)
    usuario = SimpleNamespace(id=U, __str__=lambda s: "alvo")
    return cog, guild, inter, usuario


def test_ban_com_prova_revoga_registra_no_caso_e_bloqueia():
    async def corpo(b):
        await b.mc_kitsune_registrar(G, U, True, 0)
        cog, guild, inter, usuario = _ban(b)
        anexo = SimpleNamespace(url="https://cdn.exemplo/prova.png")
        with patch.object(moderacao, "enviar_log", AsyncMock()):
            await moderacao.Moderacao.ban.callback(cog, inter, usuario, "usou xray", 0, anexo, None)
        guild.ban.assert_awaited_once()
        caso = await b.obter_caso(G, 1)
        assert caso["prova"] and "prova.png" in caso["prova"] and "sem reembolso" in caso["motivo"].lower()
        assert (await b.kitsune_perdido_de(G, U))["caso_numero"] == 1
        assert (await b.mc_kitsune_de(G, U))["ativo"] == 0
        enviado = inter.followup.send.await_args.args[0]
        assert "perdido" in enviado and "sem reembolso" in enviado

    com_banco(corpo)


def test_ban_com_texto_de_prova_tambem_conta():
    async def corpo(b):
        cog, guild, inter, usuario = _ban(b)
        with patch.object(moderacao, "enviar_log", AsyncMock()):
            await moderacao.Moderacao.ban.callback(cog, inter, usuario, "golpe", 0, None, "https://prints/123")
        assert await b.kitsune_perdido_de(G, U) is not None

    com_banco(corpo)


def test_ban_sem_prova_nao_tira_o_kitsune():
    async def corpo(b):
        await b.mc_kitsune_registrar(G, U, True, 0)
        cog, guild, inter, usuario = _ban(b)
        with patch.object(moderacao, "enviar_log", AsyncMock()):
            await moderacao.Moderacao.ban.callback(cog, inter, usuario, "motivo simples", 0, None, None)
        guild.ban.assert_awaited_once()
        assert await b.kitsune_perdido_de(G, U) is None
        assert (await b.mc_kitsune_de(G, U))["ativo"] == 1
        assert "Sem prova" in inter.followup.send.await_args.args[0]

    com_banco(corpo)


def test_so_admin_libera_e_a_liberacao_vai_para_o_log():
    async def corpo(b):
        await b.kitsune_perdido_marcar(G, U, 3, STAFF, "m", "p")
        cog, guild, inter, _ = _ban(b)
        with patch.object(moderacao, "enviar_log", AsyncMock()) as log:
            await moderacao.Moderacao.kitsune_banido_liberar.callback(cog, inter, str(U), "revisão da diretoria")
            log.assert_awaited_once()
        assert await b.kitsune_perdido_de(G, U) is None
        # sem marca ativa: nada a liberar
        inter2 = interacao(guild)
        with patch.object(moderacao, "enviar_log", AsyncMock()), patch.object(moderacao, "responder", AsyncMock()) as resp:
            await moderacao.Moderacao.kitsune_banido_liberar.callback(cog, inter2, str(U), "de novo mesmo")
        assert textos.KITSUNE_PERDA_CMD_LIBERAR_NADA == resp.await_args.args[1]

    com_banco(corpo)


# ------------------------------------------------------------------ compra, entrega e ponte
def test_compra_de_kitsune_e_recusada_antes_de_gerar_cobranca():
    async def corpo(b):
        await b.kitsune_perdido_marcar(G, U, 4, STAFF, "m", "p")
        fake = SimpleNamespace(bot=SimpleNamespace(banco=b), pode_apoiar=AsyncMock(return_value=True), _dizer=AsyncMock(), cobrar=AsyncMock())
        inter = MagicMock()
        inter.guild = SimpleNamespace(id=G)
        inter.user = SimpleNamespace(id=U)
        await apoio.Apoio.cobrar_kitsune(fake, inter, 1)
        fake.cobrar.assert_not_awaited()  # nenhuma cobrança nasce: ninguém paga à toa
        assert "perdido por banimento com provas" in fake._dizer.await_args.args[1]
        # quem não perdeu continua comprando
        fake2 = SimpleNamespace(bot=SimpleNamespace(banco=b), pode_apoiar=AsyncMock(return_value=True), _dizer=AsyncMock(), _resultado_cobranca=AsyncMock(), cobrar=AsyncMock(return_value=("ok", {})))
        inter2 = MagicMock()
        inter2.guild = SimpleNamespace(id=G)
        inter2.user = SimpleNamespace(id=U + 1)
        inter2.response.defer = AsyncMock()
        await apoio.Apoio.cobrar_kitsune(fake2, inter2, 1)
        fake2.cobrar.assert_awaited_once()

    com_banco(corpo)


def test_pagamento_aprovado_de_quem_perdeu_nao_concede_e_avisa_a_staff():
    async def corpo(b):
        await b.kitsune_perdido_marcar(G, U, 4, STAFF, "m", "p")
        ponte = SimpleNamespace(receber_kitsune=AsyncMock())
        fake = SimpleNamespace(
            bot=SimpleNamespace(banco=b, get_cog=lambda _n: ponte), _avisar_staff=AsyncMock(), _dm=AsyncMock(), _mural=AsyncMock()
        )
        pg = {"id": 8, "user_id": U, "kitsune_ate": 4_000_000_000_000}
        await apoio.Apoio._aplicar_kitsune(fake, SimpleNamespace(id=G), None, pg)
        ponte.receber_kitsune.assert_not_awaited()
        fake._mural.assert_not_awaited()
        assert "não concedi" in fake._avisar_staff.await_args.args[1] and "não devolvi" in fake._avisar_staff.await_args.args[1]
        assert "não é devolvido" in fake._dm.await_args.args[1]

    com_banco(corpo)


def test_receber_kitsune_da_ponte_respeita_a_perda():
    async def corpo(b):
        await b.kitsune_perdido_marcar(G, U, 4, STAFF, "m", "p")
        fake = SimpleNamespace(bot=SimpleNamespace(banco=b, get_guild=lambda _g: None), kitsune_vale=Ponte.kitsune_vale)
        await Ponte.receber_kitsune(fake, G, U, "Jogador", True, 0)  # o jogo diz "ativo", mas a perda vale
        assert (await b.mc_kitsune_de(G, U))["ativo"] == 0

    com_banco(corpo)


def test_sync_do_jogo_nao_entrega_compras_nem_premios_de_quem_perdeu():
    import inspect

    fonte = inspect.getsource(Ponte.rota_sync)
    assert "kitsune_perdido_de" in fonte and "and not perdido" in fonte and "kitsune_perdido" in fonte


# ------------------------------------------------------------------ textos
def test_textos_da_regra_estao_em_todo_lugar():
    titulos = [t for t, _ in textos.REGRAS]
    assert textos.KITSUNE_PERDA_REGRA_TITULO in titulos
    regra = dict(textos.REGRAS)[textos.KITSUNE_PERDA_REGRA_TITULO]
    assert "banido com provas" in regra and "sem direito a revogação" in regra and "sem devolução" in regra
    for t, v in textos.REGRAS:
        assert len(t) <= 256 and len(v) <= 1024
    for texto in (textos.APOIO_DESC, textos.APOIO_ESCOLHA_DESC, textos.KITSUNE_DESC, textos.PIX_DESC_KITSUNE):
        assert "com provas" in texto and "sem devolução" in texto
    assert "devolução" in textos.PAGO_KITSUNE_DM
    assert any(n == textos.KITSUNE_PERDA_CAMPO for n, _ in textos.KITSUNE_CAMPOS)
    assert any(p == textos.KITSUNE_PERDA_DUVIDA for p, _ in textos.DUVIDAS_CAMPOS)
    assert "{valor}" in textos.PIX_DESC_KITSUNE and "{expira}" in textos.PIX_DESC_KITSUNE
    assert len(textos.APOIO_ESCOLHA_DESC) < 4000 and len(textos.KITSUNE_DESC) < 4000
