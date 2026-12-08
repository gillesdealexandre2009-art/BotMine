"""Pendência única (pedido do dono, 07/12/2026): uma pessoa foi banida por tempo sem a punição ter sido aplicada antes do ban.

1. Ao ligar, a Kiza DESBANE essa pessoa (lista do jogo e Discord) uma única vez.
2. Na primeira conta do Minecraft que ela ligar ao Discord (ou, se já tinha uma ligada), entra na fila do jogo um `limpeza_completa`
   (inventário, armadura e mão secundária; o baú do End o jogo não alcança). Vale quando a conta estiver online. Acontece uma vez só.

O estado fica em `config_guild` (chaves `pendencia_clear_desbanida` e `pendencia_clear_feita`), então sobrevive a reinícios.
Depois de cumprida, a pendência não faz mais nada e este arquivo pode ser apagado.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.pendencia_clear")

USER_ID = 1462594229263143144
NICK_DECLARADO = "StrongRecord793"  # o nick que ela disse ter; a regra vale para QUALQUER conta que ela ligar
CHAVE_DESBAN = "pendencia_clear_desbanida"
CHAVE_CLEAR = "pendencia_clear_feita"
MOTIVO = "Punição (limpeza do inventário) não aplicada antes do ban temporário; pedido do dono"


def mesma_conta(nome_ligado: str, declarado: str = NICK_DECLARADO) -> bool:
    return (nome_ligado or "").strip().lower() == declarado.lower()


class PendenciaClear(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._rodou: set[int] = set()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            if guild.id in self._rodou:
                continue
            self._rodou.add(guild.id)
            try:
                await self._desbanir(guild)
                vinculo = await self.bot.banco.mc_vinculo_de_usuario(guild.id, USER_ID)
                if vinculo is not None:  # já tinha conta ligada: a limpeza vale nela
                    await self.ao_vincular(guild, USER_ID, str(vinculo["mc_nome"]))
            except Exception:
                log.exception("Falha na pendência única de %s", guild.id)

    async def _desbanir(self, guild: discord.Guild) -> None:
        banco = self.bot.banco
        if await banco.get_config(guild.id, CHAVE_DESBAN):
            return
        from cogs.moderacao import desbanir_unificado  # import aqui: evita ciclo no carregamento dos cogs

        r = await desbanir_unificado(
            self.bot, guild, user_id=USER_ID, nick=NICK_DECLARADO, por="Kiza", por_id=self.bot.user.id if self.bot.user else 0,
            motivo="Desban a pedido do dono (a punição será aplicada na conta que ela ligar)", origem="sistema",
        )
        if r.get("discord_falhou"):
            log.warning("Desban da pendência: o Discord recusou; tentarei de novo no próximo início")
            return
        await banco.set_config(guild.id, CHAVE_DESBAN, "1")
        log.info("Pendência única: desban concluído (%s)", r.get("estado"))

    async def ao_vincular(self, guild: discord.Guild, user_id: int, nome_mc: str) -> Optional[int]:
        """Chamado quando alguém liga uma conta. Só age para a pessoa da pendência, uma vez. Devolve o ID da ação criada."""
        if user_id != USER_ID or not nome_mc:
            return None
        banco = self.bot.banco
        if await banco.get_config(guild.id, CHAVE_CLEAR):
            return None
        aid = await banco.acao_criar(guild.id, tipo="limpeza_completa", alvo_nome=nome_mc, dados={"motivo": MOTIVO})
        await banco.set_config(guild.id, CHAVE_CLEAR, str(aid))
        aviso = "" if mesma_conta(nome_mc) else f" (atenção: ela disse ter **{NICK_DECLARADO}**, mas ligou **{nome_mc}**)"
        await banco.auditar(guild.id, ator_tipo="bot", ator_nome="Kiza", acao="pendencia_clear", alvo_tipo="jogador", alvo_id=user_id, alvo_nome=nome_mc,
                            depois=f"limpeza completa na fila do jogo (ação #{aid})", motivo=MOTIVO)
        ponte = self.bot.get_cog("Ponte")
        enviar = getattr(ponte, "_enviar", None)
        if enviar is not None:
            try:
                await enviar(guild.id, "mc_vinculos", texto=f"🧹 Limpeza de inventário na fila do jogo para **{nome_mc}** (ação #{aid}); vale quando a conta estiver online.{aviso}")
            except Exception:
                log.warning("Não consegui avisar o canal de logs da pendência", exc_info=True)
        log.info("Pendência única: limpeza_completa na fila para %s (ação %s)", nome_mc, aid)
        return aid


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PendenciaClear(bot))
