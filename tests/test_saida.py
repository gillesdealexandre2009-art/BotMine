"""Motivo da saída do servidor: classificação pelo registro de auditoria e mensagens do adeus."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import textos
from cogs.entrada import Entrada
from utils import saida as S


def test_classificar_cada_motivo():
    c = S.classificar
    assert c(None, False, "") == "saiu"
    assert c("kick", False, "") == "expulso" and c("kick", False, "spam") == "expulso"
    assert c("kick", True, "Fulano: spam no chat") == "expulso"  # /kick pela Kiza escreve "autor: motivo"
    assert c("kick", True, "") == "kiza" and c("kick", True, "Kiza: algo novo") == "kiza"
    assert c("kick", True, "Kiza: modo raid ligado") == "raid"
    assert c("kick", True, textos.SEG_RAID_KICK_MOTIVO.format(quem="Ana")) == "raid_equipe"
    assert c("kick", True, "Honeypot (canal): conta invadida") == "honeypot"
    assert c("ban", False, "regra 3") == "banido" and c("ban", True, "[staff / jogo] x") == "banido"
    assert set(textos.ADEUS_MOTIVOS) == set(S.TIPOS)
    for titulo, texto, cor in textos.ADEUS_MOTIVOS.values():
        assert "{nome}" in texto and titulo and isinstance(cor, int)


def _guild(entradas):
    async def audit_logs(limit, action):
        for e in entradas.get(action, []):
            yield e

    return SimpleNamespace(id=1, audit_logs=audit_logs)


def _entrada(alvo, executor, motivo):
    return SimpleNamespace(target=SimpleNamespace(id=alvo), user=SimpleNamespace(id=executor), reason=motivo, created_at=discord.utils.utcnow())


def test_descobrir_le_a_auditoria_e_guarda_por_um_minuto(monkeypatch):
    monkeypatch.setattr(S, "ESPERA_S", 0)
    S._cache.clear()
    bot = SimpleNamespace(user=SimpleNamespace(id=500))

    async def corpo():
        g = _guild({discord.AuditLogAction.kick: [_entrada(7, 500, "Honeypot (canal): x")], discord.AuditLogAction.ban: [_entrada(8, 9, "regra")]})
        r = await S.descobrir(bot, g, SimpleNamespace(id=7))
        assert r.tipo == "honeypot" and r.executor_id == 500 and "Honeypot" in r.motivo
        assert (await S.descobrir(bot, g, SimpleNamespace(id=8))).tipo == "banido"
        assert (await S.descobrir(bot, g, SimpleNamespace(id=99))).tipo == "saiu"  # sem registro: saiu sozinho
        g_sem_permissao = SimpleNamespace(id=1, audit_logs=MagicMock(side_effect=discord.Forbidden(SimpleNamespace(status=403, reason="x"), "x")))
        assert (await S.descobrir(bot, g_sem_permissao, SimpleNamespace(id=55))).tipo == "saiu"

    asyncio.run(corpo())


def test_adeus_explica_o_motivo_sem_mostrar_quem_puniu(monkeypatch):
    monkeypatch.setattr(S, "ESPERA_S", 0)
    S._cache.clear()
    enviados = []

    async def send(**kw):
        enviados.append(kw)

    canal = SimpleNamespace(send=send)
    bot = SimpleNamespace(user=SimpleNamespace(id=500))
    cog = Entrada.__new__(Entrada)
    cog.bot = bot
    cog._canal = AsyncMock(return_value=canal)

    async def corpo():
        g = _guild({discord.AuditLogAction.ban: [_entrada(8, 9, "regra 3: ofensas")]})
        g.id = 1
        m = SimpleNamespace(bot=False, id=8, display_name="Ana", guild=g, display_avatar=SimpleNamespace(url="https://x/a.png"))
        await cog.on_member_remove(m)
        e = enviados[-1]["embed"]
        assert "banida" in e.title and "Ana" in e.description
        assert "regra 3" not in e.description and "<@9>" not in e.description  # nem o motivo escrito nem quem baniu aparecem em público

    asyncio.run(corpo())
