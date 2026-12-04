"""Rede Anúbis na Kiza: lista pública, canal achado pelo nome ou pelo /setup, publicar sem duplicar e erros explicados."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import config
import textos
import textos_novidades
from cogs import rede
from database import Banco
from utils.helpers import canal_da_funcao

G = 1


def rodar(c):
    return asyncio.run(c())


def test_a_lista_mostra_so_sonhe_e_vulpus_no_ar_sem_convites_nem_istar():
    t = rede.texto_rede()
    for nome in ("ANÚBIS", "SONHE", "PCTC", "VULPUS"):
        assert nome in t
    assert "ISTAR" not in t and t.count("🟢 no ar") == 2 and t.count("🕯️ em breve") == 2
    assert "http" not in t and "discord.gg" not in t and "@" not in t
    assert rede.NOME_CANAL == "♊☏-servidores-☏♊" and len(rede.montar_embed().description) < 1500


def test_configuracao_cog_e_canal_registrados_e_versao_documentada():
    assert "rede" in config.COGS and "servidores" in config.CANAIS_CONFIG and config.CANAIS_POR_NOME["servidores"] == "servidores"
    assert all(len(b) <= 25 for b in config.blocos_de_canais()) and len(config.CANAIS_CONFIG) <= 50
    assert config.VERSAO == textos.CHANGELOG[0][0] == textos_novidades.VERSAO_INFO
    assert any("/rede publicar" in linha for c in textos.CHANGELOG if c[0] == "1.44.0" for linha in c[2])


def _canal(nome="♊☏-servidores-☏♊"):
    c = MagicMock(spec=discord.TextChannel)
    c.id, c.name, c.position, c.mention = 777, nome, 3, "<#777>"
    return c


def test_o_canal_com_o_nome_da_rede_e_achado_sem_configurar_o_setup():
    canal, outro = _canal(), _canal("chat-geral")
    guild = MagicMock()
    guild.channels = [outro, canal]
    guild.get_channel = lambda cid: None
    bot = SimpleNamespace(banco=SimpleNamespace(get_config_int=AsyncMock(return_value=None)))

    async def c():
        assert await canal_da_funcao(bot, guild, "servidores") is canal

    rodar(c)


def _interacao(guild):
    return SimpleNamespace(
        guild=guild, user=SimpleNamespace(id=5, __str__=lambda s: "dono"),
        response=SimpleNamespace(is_done=lambda: False, send_message=AsyncMock()), followup=SimpleNamespace(send=AsyncMock()),
    )


def _textos(inter) -> str:
    chamadas = inter.response.send_message.await_args_list + inter.followup.send.await_args_list
    return " ".join(str(c.kwargs.get("content") or (c.args[0] if c.args else "")) for c in chamadas)


def test_publicar_posta_uma_vez_e_depois_edita_a_mesma_mensagem(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            canal = _canal()
            msg = SimpleNamespace(id=4040, edit=AsyncMock(), jump_url="https://discord.com/channels/1/777/4040")
            canal.send = AsyncMock(return_value=msg)
            canal.fetch_message = AsyncMock(return_value=msg)
            guild = MagicMock(id=G, channels=[canal])
            guild.get_channel = lambda cid: None
            cog = rede.Rede(SimpleNamespace(banco=banco))
            inter = _interacao(guild)
            await cog.publicar.callback(cog, inter)
            assert canal.send.await_count == 1 and await banco.get_config_int(G, "msg_servidores") == 4040
            embed = canal.send.await_args.kwargs["embeds"][0]
            assert embed.title == rede.TITULO and "SONHE" in embed.description
            assert canal.send.await_args.kwargs["allowed_mentions"].everyone is False
            assert "Lista publicada" in _textos(inter)
            inter2 = _interacao(guild)
            await cog.publicar.callback(cog, inter2)
            assert canal.send.await_count == 1 and msg.edit.await_count == 1, "segunda vez edita, não duplica"
        finally:
            await banco.fechar()

    rodar(c)


def test_sem_canal_ou_sem_acesso_explica_e_nao_quebra(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            cog = rede.Rede(SimpleNamespace(banco=banco))
            vazio = MagicMock(id=G, channels=[])
            vazio.get_channel = lambda cid: None
            inter = _interacao(vazio)
            await cog.publicar.callback(cog, inter)
            assert "/setup" in _textos(inter)
            canal = _canal()
            canal.send = AsyncMock(side_effect=discord.Forbidden(SimpleNamespace(status=403, reason="x"), "Missing Access"))
            guild = MagicMock(id=G, channels=[canal])
            guild.get_channel = lambda cid: None
            inter2 = _interacao(guild)
            await cog.publicar.callback(cog, inter2)
            assert "Não consegui escrever" in _textos(inter2)
            auditoria = await banco.auditoria_listar(G, limite=5) if hasattr(banco, "auditoria_listar") else None
            assert auditoria is None or any(a["acao"] == "rede_publicar" and a["resultado"] == "falha" for a in auditoria)
        finally:
            await banco.fechar()

    rodar(c)


def test_publicar_exige_a_permissao_de_configuracao():
    assert rede.Rede.publicar.checks, "/rede publicar precisa de checagem de permissão"
