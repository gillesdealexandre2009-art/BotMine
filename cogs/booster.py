"""Boosters: anuncia quem impulsiona o servidor, guarda o histórico e diz ao jogo quem é Booster.

- Quando alguém começa a impulsionar (`premium_since` aparece), a Kiza anuncia no canal dos apoiadores (💖・apoiadores-amo-vcs).
- O jogo recebe `booster: true/false` na soma do vínculo (cogs_minecraft/ponte.py) e liga o selo, as casas extras e a Moldura Booster.
- Tudo cosmético e de conforto, sem vantagem em combate ou na economia. O painel do canal seja-um-kitsune explica (cogs/vitrine.py).
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

import config
import textos
from utils.helpers import embed

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.booster")


def eh_booster(membro: Optional[discord.Member]) -> bool:
    """Está impulsionando o servidor agora?"""
    return bool(membro is not None and getattr(membro, "premium_since", None) is not None)


class Booster(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_update(self, antes: discord.Member, depois: discord.Member) -> None:
        try:
            if depois.bot or eh_booster(antes) == eh_booster(depois):
                return
            if eh_booster(depois):
                await self._comecou(depois)
            else:
                await self.bot.banco.booster_acabou(depois.guild.id, depois.id)
        except Exception:  # nunca derruba o bot
            log.exception("Falha no registro de boosters (membro %s)", getattr(depois, "id", "?"))

    async def _comecou(self, membro: discord.Member) -> None:
        guild = membro.guild
        if not await self.bot.banco.booster_comecou(guild.id, membro.id):
            return  # o anúncio desse período já saiu
        canal = guild.get_channel(config.CANAL_APOIADORES_ID)
        if not isinstance(canal, discord.TextChannel):
            apoio = self.bot.get_cog("Apoio")  # o canal de doações, como nos avisos de apoio
            canal = await apoio._canal_apoiadores(guild) if apoio is not None else None  # type: ignore[attr-defined]
        if not isinstance(canal, discord.TextChannel):
            log.warning("Sem canal para anunciar o booster %s", membro.id)
            return
        painel = guild.get_channel(config.CANAL_SEJA_KITSUNE_ID)
        e = embed(
            textos.BOOSTER_ANUNCIO_TITULO,
            textos.BOOSTER_ANUNCIO_DESC.format(mencao=membro.mention, painel=painel.mention if painel else "#seja-um-kitsune"),
            config.COR_AVISO,
        )
        e.set_thumbnail(url=membro.display_avatar.url)
        try:
            await canal.send(embed=e, allowed_mentions=discord.AllowedMentions(users=[membro]))
        except discord.HTTPException:
            log.warning("Não consegui anunciar o booster %s", membro.id, exc_info=True)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        """Pega quem já impulsionava antes de a Kiza ter este registro (sem anunciar de novo)."""
        for guild in self.bot.guilds:
            try:
                ja = {int(b["user_id"]) for b in await self.bot.banco.boosters_ativos(guild.id)}
                for m in guild.members:
                    if eh_booster(m) and m.id not in ja:
                        await self.bot.banco.booster_comecou(guild.id, m.id)  # só registra: nenhum anúncio para quem já era
            except Exception:
                log.exception("Falha ao sincronizar os boosters de %s", guild.id)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Booster(bot))
