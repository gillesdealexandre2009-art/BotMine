"""/limpeza: relatório de quem SERIA removido por inatividade. SÓ RELATÓRIO: este módulo não tem nenhum caminho de expulsão, aviso em massa ou DM.

A equipe vê os números e uma amostra (ephemeral) e pode marcar pessoas como isentas. Ligar a remoção de verdade é uma mudança futura, com outra aprovação.
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils import limpeza as L
from utils.helpers import responder
from utils.permissoes import exigir_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)
PERMISSAO = "partnerships.manage"  # a mesma permissão de equipe das parcerias (nível Staff)


class LimpezaInativos(commands.Cog):
    limpeza = app_commands.Group(name="limpeza", description="(Equipe) Relatório de inativos. Só relatório: nunca remove ninguém.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def montar_candidatos(self, guild: discord.Guild) -> list[L.Candidato]:
        banco = self.bot.banco
        ativ = await banco.limpeza_atividade(guild.id)
        isentos, avisados, vinculados = await banco.limpeza_isentos(guild.id), await banco.limpeza_avisados(guild.id), await banco.limpeza_vinculados(guild.id)
        basicos = {await banco.get_config_int(guild.id, "cargo_membro"), await banco.get_config_int(guild.id, "cargo_visitante"), guild.id}
        saida = []
        for m in guild.members:
            especial = any(r.id not in basicos for r in m.roles)
            saida.append(L.Candidato(
                user_id=m.id, bot=m.bot, entrou_em=int(m.joined_at.timestamp()) if m.joined_at else 0, ativo_em=ativ.get(m.id, 0),
                cargo_especial=especial, vinculado_mc=m.id in vinculados, isento=m.id in isentos, avisado=m.id in avisados,
            ))
        return saida

    async def relatorio(self, guild: discord.Guild) -> str:
        dias = await self.bot.banco.ajuste(guild.id, "limpeza_dias")
        agora = int(time.time())
        cands = await self.montar_candidatos(guild)
        r = L.resumir(cands, agora, dias)
        ativos_30 = sum(1 for c in cands if not c.bot and c.ativo_em and agora - c.ativo_em < 30 * 86400)
        texto = L.texto_relatorio(r, dias, ativos_30)
        if r["amostra"]:
            texto += "\nAmostra (só para você olhar): " + ", ".join(f"<@{i}>" for i in r["amostra"])  # type: ignore[union-attr]
        return texto

    @limpeza.command(name="relatorio", description="Mostra quantos membros seriam removidos por inatividade e por quê (não faz nada com ninguém).")
    @exigir_permissao(PERMISSAO)
    async def cmd_relatorio(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if interaction.guild is None:
            return
        await responder(interaction, await self.relatorio(interaction.guild))

    @limpeza.command(name="isentar", description="Marca alguém para NUNCA entrar na lista de inativos.")
    @exigir_permissao(PERMISSAO)
    async def cmd_isentar(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        await self.bot.banco.limpeza_isentar(interaction.guild.id, membro.id, interaction.user.id, True)  # type: ignore[union-attr]
        await responder(interaction, f"🦊 {membro.mention} ficou isento da limpeza.")

    @limpeza.command(name="liberar", description="Tira a isenção de alguém.")
    @exigir_permissao(PERMISSAO)
    async def cmd_liberar(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        await self.bot.banco.limpeza_isentar(interaction.guild.id, membro.id, interaction.user.id, False)  # type: ignore[union-attr]
        await responder(interaction, f"🦊 {membro.mention} voltou a ser contado no relatório.")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(LimpezaInativos(bot))
