"""Forgotten Depths: o que liga a partida às regras do Daily e da economia (usado pela API do site e pela rotina de limpeza).

Daily Aventura = o MESMO Daily de sempre (Caudas base com sequência + Jornada/Shards), só que o dia é "gasto" jogando a partida. O Daily
tradicional é pago UMA vez, ao FECHAR a partida (extração, vitória ou morte): quem morre não perde a sequência nem o Daily, perde só as
Caudas temporárias da aventura. Escolher uma modalidade consome a outra (o resgate do Discord fica bloqueado enquanto a partida de hoje
está ativa, e depois dela já consta como resgatado). Nada é pago em dobro: Jornada e Caudas têm trava própria por dia.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

from utils import aventura as A
from utils.helpers import TZ

if TYPE_CHECKING:  # pragma: no cover
    import discord

    from main import Kiza

log = logging.getLogger("kiza.aventura")
PADRAO_HP = 6  # meio-corações: 3 corações


def hoje_iso() -> str:
    return datetime.now(TZ).date().isoformat()


async def configuracao(bot: "Kiza", guild_id: int) -> dict[str, int]:
    b = bot.banco
    return {
        "ligado": await b.ajuste(guild_id, "aventura_ativa"), "limite_dia": await b.ajuste(guild_id, "aventura_limite_dia"),
        "bonus_vitoria": await b.ajuste(guild_id, "aventura_bonus_vitoria"), "duracao_min": await b.ajuste(guild_id, "aventura_duracao_min"),
    }


async def daily_resgatado_hoje(bot: "Kiza", guild_id: int, user_id: int) -> bool:
    """O Daily de hoje já foi levado (Caudas ou Jornada) por qualquer modalidade."""
    hoje = hoje_iso()
    perfil = await bot.banco.obter_perfil(guild_id, user_id)
    jornada = await bot.banco.jornada_perfil(guild_id, user_id)
    return perfil["daily_ultimo"] == hoje or str(jornada["ultimo_dia"]) == hoje


async def liquidar_daily(bot: "Kiza", guild: "discord.Guild", user_id: int, p: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Paga o Daily tradicional (Jornada + Caudas base) da partida de Daily já fechada. Idempotente: cada parte tem trava própria no dia.

    Devolve o resumo do que foi pago agora, ou None se não deu (pessoa fora do servidor: tenta de novo depois)."""
    membro = guild.get_member(user_id)
    if membro is None:
        return None
    from cogs.jornada import hoje_sp

    resumo: dict[str, Any] = {"caudas_base": 0, "streak_caudas": None, "shards": 0, "streak_jornada": None, "conquistas": []}
    jr = await bot.banco.jornada_resgatar(guild.id, user_id, hoje_sp())
    if jr is not None:
        resumo.update(shards=int(jr["shards_ganhos"]), streak_jornada=int(jr["streak"]), conquistas=list(jr["conquistas"]))
    economia = bot.get_cog("Economia")
    if economia is not None and hasattr(economia, "resgatar_caudas_info"):
        cr = await economia.resgatar_caudas_info(guild, membro)
        if cr is not None:
            resumo.update(caudas_base=int(cr[0]["valor"]), streak_caudas=int(cr[0]["streak"]))
    await bot.banco.aventura_daily_liquidado(p["id"])
    return resumo


async def encerrar(bot: "Kiza", guild: "discord.Guild", user_id: int, partida_id: str, desfecho: str) -> tuple[Optional[str], Optional[dict[str, Any]], Optional[dict[str, Any]]]:
    """Fecha a partida (paga as Caudas garantidas, atômico) e liquida o Daily tradicional se for a de Daily. Devolve (erro, partida, resumo do Daily)."""
    banco = bot.banco
    cfg = await configuracao(bot, guild.id)
    atual = await banco.aventura_obter(partida_id)
    chefe_limpo = bool(atual) and A.gerar(atual["semente"])["chefe"] in atual["limpas"]
    erro, p, fechou = await banco.aventura_encerrar(partida_id, guild.id, user_id, desfecho, cfg["limite_dia"], cfg["bonus_vitoria"], chefe_limpo)
    if erro or p is None:
        return erro, p, None
    daily = None
    if p["modo"] == "daily" and not p["daily_liquidado"]:
        try:
            daily = await liquidar_daily(bot, guild, user_id, p)
        except Exception:
            log.exception("Falha ao liquidar o Daily da partida %s (a rotina tenta de novo)", partida_id)
    perfil = await banco.aventura_perfil(guild.id, user_id) if fechou else None
    novas = A.conquistas_novas(perfil, set(perfil["conquistas"])) if perfil else []
    if novas:
        await banco.aventura_conquistas_dar(guild.id, user_id, novas)
    return None, {**p, "conquistas_novas": novas}, daily


async def varrer(bot: "Kiza") -> int:
    """Rotina: fecha as partidas vencidas (como morte: perdem as Caudas temporárias, o Daily é pago) e refaz liquidações que falharam. Devolve quantas mexeu."""
    n = 0
    for p in await bot.banco.aventura_expiradas():
        guild = bot.get_guild(p["guild_id"])
        if guild is None:
            continue
        try:
            await encerrar(bot, guild, p["user_id"], p["id"], "expirada")
            n += 1
        except Exception:
            log.exception("Falha ao fechar a partida vencida %s", p["id"])
    for p in await bot.banco.aventura_daily_pendentes():
        guild = bot.get_guild(p["guild_id"])
        if guild is None:
            continue
        try:
            await liquidar_daily(bot, guild, p["user_id"], p)
            n += 1
        except Exception:
            log.exception("Falha ao liquidar o Daily pendente %s", p["id"])
    return n
