"""Guarda de identidade: quem entra ou troca de apelido para algo parecido com o nome de alguém da equipe (ou de um membro antigo) é pego.

Ninguém espera nada: o membro de verdade entra e fala normalmente. Só dispara com nome parecido de verdade (utils/identidade_nome.py):
- parecido com alguém da EQUIPE: o apelido do servidor vira "Membro novo" (a pessoa pode trocar para outro nome) e a staff recebe o aviso;
- parecido com um MEMBRO ANTIGO (mais de 30 dias no servidor): só o aviso, para a staff olhar (pode ser homônimo).
A equipe e quem tem cargo de staff nunca são alvo. Liga/desliga em /ajustes (identidade_guarda_ligada).
"""
from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

import config
import textos
from utils import seguranca as seg
from utils.helpers import embed
from utils.identidade_nome import quem_imita
from utils.permissoes import nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.identidade")
ANTIGO_DIAS = 30
CACHE_S = 600
NOME_NOVO = "Membro novo"


class GuardaIdentidade(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._equipe: dict[int, tuple[float, dict[int, tuple[str, str]]]] = {}  # guild -> (quando, {id: (apelido, nome de usuário)})
        self._avisados: dict[tuple[int, int], float] = {}  # (guild, membro) -> quando avisou (não repete)

    # ------------------------------------------------------------------ listas de referência
    async def _nomes_da_equipe(self, guild: discord.Guild) -> dict[int, tuple[str, str]]:
        feito, nomes = self._equipe.get(guild.id, (0.0, {}))
        if time.monotonic() - feito < CACHE_S:
            return nomes
        nomes = {}
        for m in guild.members:
            if m.bot:
                continue
            if await nivel_do_membro(self.bot, m) >= config.NIVEL_STAFF:
                nomes[m.id] = (m.display_name, m.name)
        self._equipe[guild.id] = (time.monotonic(), nomes)
        return nomes

    @staticmethod
    def _antigos(guild: discord.Guild, ignorar: int) -> dict[int, str]:
        limite = discord.utils.utcnow() - timedelta(days=ANTIGO_DIAS)
        return {m.id: m.display_name for m in guild.members if not m.bot and m.id != ignorar and m.joined_at is not None and m.joined_at < limite}

    # ------------------------------------------------------------------ eventos
    @commands.Cog.listener()
    async def on_member_join(self, membro: discord.Member) -> None:
        await self._conferir(membro)

    @commands.Cog.listener()
    async def on_member_update(self, antes: discord.Member, depois: discord.Member) -> None:
        if antes.display_name != depois.display_name:
            await self._conferir(depois)

    async def _conferir(self, membro: discord.Member) -> None:
        try:
            if membro.bot or await self.bot.banco.ajuste(membro.guild.id, "identidade_guarda_ligada") != 1:
                return
            if await nivel_do_membro(self.bot, membro) >= config.NIVEL_STAFF:
                return
            guild = membro.guild
            equipe = await self._nomes_da_equipe(guild)
            nomes = {membro.display_name, membro.name}
            alvo = next((a for n in nomes for ref in (0, 1) for a in quem_imita(n, {i: v[ref] for i, v in equipe.items()}, membro.id)), None)
            if alvo is not None:
                await self._agir(membro, guild.get_member(alvo), equipe=True)
                return
            antigos = self._antigos(guild, membro.id)
            alvo = next((a for n in nomes for a in quem_imita(n, antigos, membro.id)), None)
            if alvo is not None:
                await self._agir(membro, guild.get_member(alvo), equipe=False)
        except Exception:  # segurança nunca derruba o bot
            log.exception("Falha na guarda de identidade (membro %s)", getattr(membro, "id", "?"))

    async def _agir(self, membro: discord.Member, imitado: Optional[discord.Member], equipe: bool) -> None:
        chave = (membro.guild.id, membro.id)
        if time.monotonic() - self._avisados.get(chave, -1e9) < 3600:
            return
        self._avisados[chave] = time.monotonic()
        trocou = False
        if equipe and membro.nick != NOME_NOVO:
            try:
                await membro.edit(nick=NOME_NOVO, reason=textos.IDENTIDADE_MOTIVO)
                trocou = True
            except discord.HTTPException:
                log.warning("Não consegui trocar o apelido de %s", membro.id, exc_info=True)
        quem = imitado.mention if imitado else "alguém do servidor"
        e = embed(
            textos.IDENTIDADE_TITULO_EQUIPE if equipe else textos.IDENTIDADE_TITULO_ANTIGO,
            textos.IDENTIDADE_DESC.format(membro=membro.mention, quem=quem, conta=f"<t:{int(membro.created_at.timestamp())}:R>")
            + ("\n" + textos.IDENTIDADE_TROCOU if trocou else ""),
            config.COR_AVISO,
        )
        await seg.enviar_alerta(self.bot, membro.guild, e, marcar_staff=equipe)
        if trocou:
            try:
                await membro.send(textos.IDENTIDADE_DM)
            except discord.HTTPException:
                pass


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(GuardaIdentidade(bot))
