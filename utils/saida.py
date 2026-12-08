"""Por que alguém saiu do servidor: lê o registro de auditoria e classifica (saiu sozinho, expulso, banido, raid, honeypot...).

A mensagem pública do canal de adeus só mostra a CATEGORIA (sem nome de quem puniu nem o motivo escrito); os detalhes vão para o log da equipe.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

import discord

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

JANELA_S = 30  # o registro de auditoria precisa ser desse intervalo para valer
ESPERA_S = 2.0  # o Discord grava o registro um instante depois do evento de saída

TIPOS = ("saiu", "expulso", "banido", "raid", "raid_equipe", "honeypot", "kiza")


@dataclass(frozen=True)
class Saida:
    tipo: str = "saiu"
    executor_id: int = 0  # quem executou (0 = ninguém / não achei)
    motivo: str = ""  # texto do registro de auditoria (só para a equipe)


def classificar(acao: Optional[str], por_kiza: bool, motivo: str) -> str:
    """`acao`: 'kick', 'ban' ou None (sem registro = saiu sozinho). `por_kiza`: o executor é a própria Kiza."""
    m = (motivo or "").strip()
    if m.startswith("Kiza: modo raid"):
        return "raid"
    if m.startswith("Kiza: expulsão de contas do raid"):
        return "raid_equipe"
    if m.startswith("Honeypot"):
        return "honeypot"
    if acao == "ban":
        return "banido"
    if acao == "kick":
        if por_kiza:  # o /kick escreve "autor: motivo"; o que a Kiza faz sozinha começa com "Kiza" ou vem sem motivo
            return "kiza" if (not m or m.startswith("Kiza")) else "expulso"
        return "expulso"
    return "saiu"


_cache: dict[tuple[int, int], tuple[float, Saida]] = {}


async def descobrir(bot: "Kiza", guild: discord.Guild, membro: discord.abc.User) -> Saida:
    """Procura expulsão ou banimento recente de `membro`. Guarda o resultado por um minuto (o adeus e o log perguntam a mesma coisa)."""
    chave = (guild.id, membro.id)
    agora = time.monotonic()
    ja = _cache.get(chave)
    if ja and agora - ja[0] < 60:
        return ja[1]
    await asyncio.sleep(ESPERA_S)
    achado: Optional[tuple[str, discord.AuditLogEntry]] = None
    try:
        for acao, tipo in ((discord.AuditLogAction.ban, "ban"), (discord.AuditLogAction.kick, "kick")):
            async for entrada in guild.audit_logs(limit=6, action=acao):
                recente = (discord.utils.utcnow() - entrada.created_at).total_seconds() < JANELA_S
                if recente and entrada.target is not None and entrada.target.id == membro.id:
                    achado = (tipo, entrada)
                    break
            if achado:
                break
    except (discord.Forbidden, discord.HTTPException):
        achado = None
    if achado is None:
        saida = Saida()
    else:
        tipo, entrada = achado
        executor = entrada.user.id if entrada.user else 0
        saida = Saida(classificar(tipo, executor == bot.user.id, entrada.reason or ""), executor, entrada.reason or "")
    if len(_cache) > 200:
        _cache.clear()
    _cache[chave] = (agora, saida)
    return saida
