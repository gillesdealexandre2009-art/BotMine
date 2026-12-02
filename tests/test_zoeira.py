"""Zoeira: anúncios descontraídos separados dos oficiais. Menção só ao cargo opcional, sem links, com intervalo, teto diário e auditoria.
Discord simulado (fakes); o banco é de verdade."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import discord

import config
import textos
from cogs import zoeira
from cogs.zoeira import Zoeira
from database import Banco
from utils import permissoes

G, CANAL, CARGO = 1, 500, 600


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


def canal_falso(id=CANAL):
    c = MagicMock(spec=discord.TextChannel)
    c.id, c.mention = id, f"<#{id}>"
    c.send = AsyncMock()
    return c


def cargo_falso(mencionavel=True):
    r = MagicMock(spec=discord.Role)
    r.id, r.name, r.mention, r.mentionable = CARGO, "🤪 Zoeira", f"<@&{CARGO}>", mencionavel
    return r


def guild_falso(canal=None, cargo=None):
    g = MagicMock(spec=discord.Guild)
    g.id = G
    g.get_channel = lambda i: canal if canal is not None and i == canal.id else None
    g.get_role = lambda i: cargo if cargo is not None and i == cargo.id else None
    g.channels = [canal] if canal is not None else []
    return g


def membro_falso(uid=7, nome="Staff Lu"):
    m = MagicMock(spec=discord.Member)
    m.id, m.display_name, m.roles = uid, nome, []
    m.__str__ = lambda self: nome  # type: ignore[method-assign]
    m.add_roles, m.remove_roles = AsyncMock(), AsyncMock()
    return m


def interacao(guild, autor):
    return SimpleNamespace(guild=guild, user=autor, message=None, client=None)


def cog_para(banco):
    return Zoeira(SimpleNamespace(banco=banco))  # type: ignore[arg-type]


async def anunciar(cog, inter, texto):
    with patch.object(zoeira, "responder", AsyncMock()) as resp:
        await Zoeira.anunciar.callback(cog, inter, texto)
    return resp.await_args.args[1] if resp.await_args else ""


# ------------------------------------------------------------------ regras puras
def test_texto_sem_mencoes_nem_everyone_e_no_limite():
    sujo = "oi <@123> <@&456> <#789> @everyone @here   galera\n\n\nbora    jogar"
    limpo = zoeira.limpar_texto(sujo)
    assert "<@" not in limpo and "<#" not in limpo and "@everyone" not in limpo and "@here" not in limpo
    assert limpo == "oi everyone here galera\nbora jogar"
    assert len(zoeira.limpar_texto("a" * 5000)) == zoeira.MAX_TEXTO


def test_links_e_convites_sao_barrados():
    for t in ("veja https://exemplo.com", "www.exemplo.com", "entra discord.gg/abc", "discord.com/invite/abc", "HTTP://X.COM"):
        assert zoeira.tem_link(t), t
    assert not zoeira.tem_link("bora jogar hoje à noite")


def test_intervalos_geral_por_autor_e_teto_diario():
    agora = 1_000_000.0
    assert zoeira.motivo_de_espera(agora, [], "1") is None
    recente = [(int(agora - 60), "2")]
    assert "min" in zoeira.motivo_de_espera(agora, recente, "1")  # outro autor anunciou há 1 min: espera geral
    meia_hora = [(int(agora - zoeira.INTERVALO_GERAL_S - 5), "1")]
    assert zoeira.motivo_de_espera(agora, meia_hora, "2") is None  # passou o intervalo geral e é outro autor
    assert zoeira.motivo_de_espera(agora, meia_hora, "1") is not None  # mas a mesma pessoa ainda espera 1 h
    velho = [(int(agora - zoeira.INTERVALO_AUTOR_S - 5), "1")]
    assert zoeira.motivo_de_espera(agora, velho, "1") is None
    cheio = [(int(agora - 3600 * (i + 1)), "9") for i in range(zoeira.LIMITE_DIA)]
    assert str(zoeira.LIMITE_DIA) in zoeira.motivo_de_espera(agora, cheio, "1")


def test_permissao_e_canal_estao_registrados():
    assert "zoeira.anunciar" in permissoes.PERMISSOES and "zoeira.anunciar" in permissoes.PERMISSOES_APLICADAS
    assert permissoes.PERMISSOES["zoeira.anunciar"][0] == config.NIVEL_STAFF
    assert "zoeira" in config.CANAIS_CONFIG and "zoeira" in config.COGS_PADRAO
    assert len(permissoes.PERMISSOES_APLICADAS) <= 25  # cabe no menu de seleção do /permissoes
    assert [c.name for c in Zoeira.grupo.commands] == ["anunciar", "receber", "painel"]
    assert Zoeira.anunciar.checks  # a permissão granular guarda o comando


# ------------------------------------------------------------------ fluxo
def test_anuncio_marca_so_o_cargo_e_vai_para_a_auditoria():
    async def corpo(b):
        canal, cargo = canal_falso(), cargo_falso()
        g = guild_falso(canal, cargo)
        await b.set_config(G, "canal_zoeira", str(CANAL))
        await b.set_config(G, "cargo_zoeira", str(CARGO))
        r = await anunciar(cog_para(b), interacao(g, membro_falso()), "Sexta tem <@99> e @everyone no servidor!")
        assert "Anúncio publicado" in r and "marcando o cargo" in r
        kw = canal.send.await_args.kwargs
        assert kw["content"] == f"<@&{CARGO}>"
        assert kw["allowed_mentions"].everyone is False and kw["allowed_mentions"].users is False and kw["allowed_mentions"].roles == [cargo]
        desc = kw["embed"].description
        assert "<@99>" not in desc and "@everyone" not in desc
        assert kw["view"] is not None  # botão de apagar da staff
        aud = await b.auditoria_listar(G)
        assert aud[0]["acao"] == zoeira.ACAO_ANUNCIO and aud[0]["resultado"] == "ok" and aud[0]["ator_id"] == "7"

    com_banco(corpo)


def test_sem_cargo_ninguem_e_marcado():
    async def corpo(b):
        canal = canal_falso()
        g = guild_falso(canal, None)
        await b.set_config(G, "canal_zoeira", str(CANAL))
        r = await anunciar(cog_para(b), interacao(g, membro_falso()), "Anúncio sem cargo")
        assert "sem marcar ninguém" in r
        kw = canal.send.await_args.kwargs
        assert kw["content"] is None and kw["allowed_mentions"].roles is False

    com_banco(corpo)


def test_canal_inexistente_misturado_com_oficial_link_e_texto_vazio_sao_recusados():
    async def corpo(b):
        canal = canal_falso()
        g = guild_falso(canal, None)
        cog, autor = cog_para(b), membro_falso()
        assert await anunciar(cog, interacao(g, autor), "oi gente") == textos.ZOEIRA_SEM_CANAL
        await b.set_config(G, "canal_zoeira", str(CANAL))
        await b.set_config(G, "canal_changelog", str(CANAL))  # o mesmo canal do changelog oficial
        r = await anunciar(cog, interacao(g, autor), "oi gente")
        assert "mesmo da função" in r and "Changelog" in r
        canal.send.assert_not_called()
        await b.set_config(G, "canal_changelog", "")
        assert await anunciar(cog, interacao(g, autor), "olha https://golpe.com") == textos.ZOEIRA_SEM_LINK
        assert await anunciar(cog, interacao(g, autor), "<@1> <@2>") == textos.ZOEIRA_TEXTO_VAZIO
        canal.send.assert_not_called()

    com_banco(corpo)


def test_intervalo_sobrevive_a_reinicio_e_falha_de_envio_nao_conta():
    async def corpo(b):
        canal = canal_falso()
        g = guild_falso(canal, None)
        await b.set_config(G, "canal_zoeira", str(CANAL))
        autor = membro_falso()
        cog = cog_para(b)
        canal.send.side_effect = discord.HTTPException(SimpleNamespace(status=403, reason="Forbidden"), "sem permissão")
        assert await anunciar(cog, interacao(g, autor), "primeiro") == textos.ZOEIRA_ERRO_PUBLICAR
        canal.send.side_effect = None
        assert "publicado" in await anunciar(cog, interacao(g, autor), "segundo")  # a falha não contou no intervalo
        novo_cog = cog_para(b)  # o bot reiniciou: o intervalo vem do banco
        r = await anunciar(novo_cog, interacao(g, membro_falso(uid=8, nome="Outra")), "terceiro")
        assert "min" in r and canal.send.await_count == 2  # tentativa com erro + o que saiu

    com_banco(corpo)


def test_botao_apagar_so_para_a_staff_e_audita():
    async def corpo(b):
        cog = cog_para(b)
        msg = MagicMock(spec=discord.Message)
        msg.id, msg.delete = 77, AsyncMock()
        g = guild_falso()
        inter = SimpleNamespace(guild=g, user=membro_falso(), message=msg)
        with patch.object(zoeira, "responder", AsyncMock()) as resp, patch.object(zoeira, "nivel_do_membro", AsyncMock(return_value=config.NIVEL_HELPER)):
            await cog.apagar(inter)
            msg.delete.assert_not_called()  # nível abaixo de Staff
            assert resp.await_args.args[1] == textos.ZOEIRA_SO_STAFF_APAGA
        with patch.object(zoeira, "responder", AsyncMock()) as resp, patch.object(zoeira, "nivel_do_membro", AsyncMock(return_value=config.NIVEL_STAFF)):
            await cog.apagar(inter)
            msg.delete.assert_awaited_once()
            assert resp.await_args.args[1] == textos.ZOEIRA_APAGADO
        aud = await b.auditoria_listar(G)
        assert aud[0]["acao"] == "zoeira_apagar" and aud[0]["alvo_id"] == "77"

    com_banco(corpo)


def test_receber_liga_e_desliga_o_cargo_opcional():
    async def corpo(b):
        cargo = cargo_falso()
        g = guild_falso(None, cargo)
        await b.set_config(G, "cargo_zoeira", str(CARGO))
        membro = membro_falso()
        cog = cog_para(b)
        with patch.object(zoeira, "responder", AsyncMock()) as resp, patch.object(zoeira, "eh_membro", AsyncMock(return_value=True)), patch.object(
            zoeira, "pode_gerenciar_cargo", return_value=True
        ):
            await cog.alternar(interacao(g, membro))
            membro.add_roles.assert_awaited_once()
            assert resp.await_args.args[1] == textos.ZOEIRA_LIGADA
            membro.roles = [cargo]
            await cog.alternar(interacao(g, membro))
            membro.remove_roles.assert_awaited_once()
            assert resp.await_args.args[1] == textos.ZOEIRA_DESLIGADA

    com_banco(corpo)
