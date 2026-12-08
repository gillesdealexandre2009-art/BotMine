"""Categoria de logs: cada tipo de log vai para o seu canal; o log de mensagens (lido por helpers) nunca mostra canais que helpers não enxergam."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from cogs.logs import Logs
from utils.helpers import TIPOS_DE_LOG, canal_de_log, enviar_log


def _canal(nome, cid, categoria=1, overwrites=None, enxerga=None):
    c = MagicMock(spec=discord.TextChannel)
    c.name, c.id, c.category_id = nome, cid, categoria
    c.mention = f"<#{cid}>"
    c.send = AsyncMock()
    c.overwrites = overwrites or {}
    c.permissions_for = lambda alvo: SimpleNamespace(send_messages=True, view_channel=(enxerga is None or alvo in enxerga))
    return c


def _guild(*canais):
    return SimpleNamespace(id=1, channels=list(canais), me=SimpleNamespace(id=999))


def test_canal_de_log_acha_pelo_nome_e_so_com_a_palavra_log():
    g = _guild(_canal("🎨⧽﹎cargos", 1), _canal("🎭・log-cargos-apelidos", 2), _canal("📝・log-mensagens", 3), _canal("💬・mensagens-soltas", 4), _canal("🚪・log-entradas-saidas", 5))
    achar = lambda t: asyncio.run(canal_de_log(None, g, t))
    assert achar("cargos").id == 2 and achar("mensagens").id == 3 and achar("entradas").id == 5  # "cargos" e "mensagens" soltos não valem sem "log"
    assert achar("financeiro") is None
    assert set(TIPOS_DE_LOG) == {"mensagens", "entradas", "minecraft", "vinculos", "cargos", "moderacao", "financeiro", "diversos"}


def test_enviar_log_vai_para_o_canal_do_tipo_e_sem_canal_cai_no_geral():
    async def corpo():
        fin, msgs = _canal("💳・log-financeiro", 10), _canal("📝・log-mensagens", 11)
        g = _guild(fin, msgs)
        bot = SimpleNamespace(banco=SimpleNamespace(get_config_int=AsyncMock(return_value=0)))
        e = discord.Embed(title="💳 Apoio")
        assert await enviar_log(bot, g, "logs_gerais", embed=e, tipo="financeiro") is True
        fin.send.assert_awaited_once()
        assert msgs.send.await_count == 0
        # moderação sem canal dedicado e sem config: nada (comportamento antigo), sem erro
        assert await enviar_log(bot, g, "logs_mod", embed=e) is False
        # "logs_gerais" sem tipo vai para o canal "diversos", se existir
        div = _canal("🧾・log-diversos", 12)
        g.channels.append(div)
        assert await enviar_log(bot, g, "logs_gerais", embed=e) is True
        div.send.assert_awaited_once()

    asyncio.run(corpo())


def test_log_de_mensagens_pula_canais_que_algum_leitor_nao_enxerga():
    async def corpo():
        helper = MagicMock(spec=discord.Role); helper.is_default = lambda: False; helper.managed = False
        admin = MagicMock(spec=discord.Role); admin.is_default = lambda: False; admin.managed = False
        kiza = MagicMock(spec=discord.Role); kiza.is_default = lambda: False; kiza.managed = True
        ow = {helper: discord.PermissionOverwrite(view_channel=True), admin: discord.PermissionOverwrite(view_channel=True), kiza: discord.PermissionOverwrite(view_channel=True)}
        destino = _canal("📝・log-mensagens", 20, categoria=7, overwrites=ow)
        g = _guild(destino)
        cog = Logs(SimpleNamespace())
        publico = _canal("💬・chat", 30, categoria=2)  # todos enxergam
        so_admin = _canal("🔒・admin", 31, categoria=3, enxerga=[admin])  # helper não enxerga
        assert await cog._pode_logar_mensagem(g, publico) is True
        assert await cog._pode_logar_mensagem(g, so_admin) is False
        assert await cog._pode_logar_mensagem(g, destino) is False  # não loga o próprio canal de log
        assert await cog._pode_logar_mensagem(g, _canal("📜・outro-log", 32, categoria=7)) is False  # nem a categoria de logs
        assert await cog._pode_logar_mensagem(_guild(), publico) is True  # sem categoria de logs: comportamento antigo

    asyncio.run(corpo())
