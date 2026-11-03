"""Painel do líder no canal do clã: só o líder usa, nomes seguros, limite de canais extras e tudo auditado."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from cogs_minecraft import clas_painel as cp
from database import Banco

G, CAT, LIDER_ROLE, MEMBRO_ROLE = 1, 500, 11, 12


def com_banco(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


async def clan(b, extras=None):
    await b.cla_dc_criar(G, "k1", "RAP", "Raposas", "Luiz")
    await b.cla_dc_atualizar(G, "k1", categoria_id=CAT, cargo_lider=LIDER_ROLE, cargo_membro=MEMBRO_ROLE, canais={"chat": 1, "avisos": 2, "painel": 3, **(extras or {})})
    return await b.cla_dc_obter(G, "k1")


def interacao(user_roles, categoria=CAT):
    u = MagicMock(spec=discord.Member)
    u.id = 42
    u.roles = [SimpleNamespace(id=r) for r in user_roles]
    u.__str__ = lambda s: "lider#0001"  # type: ignore[method-assign]
    i = MagicMock()
    i.guild = MagicMock(spec=discord.Guild)
    i.guild.id = G
    i.channel = SimpleNamespace(category_id=categoria)
    i.user = u
    i.response.send_message = AsyncMock()
    i.followup.send = AsyncMock()
    i.response.is_done = lambda: False
    return i


def test_nome_seguro_de_canal():
    assert cp.nome_canal("Treino de Guerra!!", voz=False) == "treino-de-guerra"
    assert cp.nome_canal("Sala  VIP 🔥", voz=True) == "Sala  VIP"
    assert cp.nome_canal("@everyone <#1>", voz=False) == "everyone-1"  # sem símbolo de menção
    assert cp.nome_canal("!!!", voz=False) == ""
    assert len(cp.nome_canal("a" * 80, voz=False)) == 30


def test_so_o_lider_do_clan_passa_e_a_tentativa_fica_na_auditoria():
    async def corpo(b):
        await clan(b)
        bot = SimpleNamespace(banco=b)
        assert (await cp.lider_do_clan(bot, interacao([LIDER_ROLE]))) is not None
        # membro comum (tem o cargo do clã, não o de líder)
        assert (await cp.lider_do_clan(bot, interacao([MEMBRO_ROLE]))) is None
        regs = await b.auditoria_listar(G)
        assert regs[0]["acao"] == "painel_cla_negado" and regs[0]["resultado"] == "negado"
        # categoria que não é de nenhum clã
        assert (await cp.lider_do_clan(bot, interacao([LIDER_ROLE], categoria=999))) is None
        # clã arquivado deixa de responder
        await b.cla_dc_atualizar(G, "k1", estado="arquivado")
        assert (await cp.lider_do_clan(bot, interacao([LIDER_ROLE]))) is None

    com_banco(corpo)


def test_resumo_guarda_e_le_a_foto_do_cla():
    async def corpo(b):
        await clan(b)
        p = {"nivel": 7, "dono": {"nome": "Luiz"}, "membros": [{"id": "p1", "nome": "Luiz"}, {"id": "p2", "nome": "Ana"}]}
        await b.cla_dc_atualizar(G, "k1", resumo=cp.resumo_de(p, ["Ana"], []))
        r = cp.ler_resumo(await b.cla_dc_obter(G, "k1"))
        assert r["nivel"] == 7 and r["dono"] == "Luiz" and r["membros"] == ["Luiz", "Ana"] and r["sem_vinculo"] == ["Ana"] and r["ts"] > 0
        assert cp.ler_resumo({"resumo": "lixo{"}) == {}  # resumo corrompido nunca derruba o painel

    com_banco(corpo)


def test_extras_so_contam_canais_extra_e_o_limite_e_tres():
    async def corpo(b):
        linha = await clan(b, {"extra1": 71, "extra2": 72})
        assert cp.extras_de(linha) == {"extra1": 71, "extra2": 72}  # chat, avisos, voz e painel nunca entram
        assert cp.MAX_EXTRAS == 3

    com_banco(corpo)


def test_painel_idempotente_edita_a_mensagem_existente():
    async def corpo(b):
        linha = await clan(b)
        bot = SimpleNamespace(banco=b)
        canal = MagicMock(spec=discord.TextChannel)
        msg = SimpleNamespace(id=900, edit=AsyncMock())
        canal.send = AsyncMock(return_value=msg)
        canal.fetch_message = AsyncMock(return_value=msg)
        guild = SimpleNamespace(id=G)
        await cp.garantir_painel(bot, guild, linha, canal)  # primeira vez: posta
        assert canal.send.await_count == 1
        linha = await b.cla_dc_obter(G, "k1")
        assert cp.canais_de(linha)["painel_msg"] == 900 and cp.canais_de(linha)["chat"] == 1  # não apagou o resto
        await cp.garantir_painel(bot, guild, linha, canal)  # segunda: só edita
        assert canal.send.await_count == 1 and msg.edit.await_count == 1

    com_banco(corpo)


def test_botoes_tem_custom_id_estavel_para_sobreviver_ao_reinicio():
    async def corpo():
        v = cp.PainelLider(SimpleNamespace(banco=None))
        ids = {c.custom_id for c in v.children}
        assert ids == {"cladc:resumo", "cladc:aviso", "cladc:novo", "cladc:renomear", "cladc:apagar"}
        assert v.timeout is None
        assert len(cp.ClasPainel(SimpleNamespace()).views_persistentes()) == 1

    asyncio.run(corpo())
