"""/infolastupdate: o guia da última atualização (o que mudou e como usar), em seções navegáveis por um menu. Só a equipe vê.

Os textos ficam em textos_novidades.py: para a próxima atualização basta reescrevê-lo. Nada de IA e nada de banco: é só texto pronto.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos_novidades as T
from utils.helpers import embed
from utils.permissoes import exigir_nivel

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.novidades")
SECOES = {s[0]: s for s in T.SECOES}


def embed_da_secao(chave: str) -> discord.Embed:
    _chave, _rotulo, _desc, titulo, texto = SECOES.get(chave, T.SECOES[0])
    e = embed(titulo[:256], texto[:4000], config.COR_INFO)
    e.set_footer(text=f"Versão {T.VERSAO_INFO} · escolha outra seção no menu")
    return e


class MenuNovidades(discord.ui.Select):
    def __init__(self, atual: str) -> None:
        super().__init__(
            placeholder="Escolha uma seção",
            options=[discord.SelectOption(label=s[1][:100], value=s[0], description=s[2][:100], default=s[0] == atual) for s in T.SECOES],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        chave = self.values[0]
        nova = ViewNovidades(chave, self.view.autor_id)  # type: ignore[union-attr]
        await interaction.response.edit_message(embed=embed_da_secao(chave), view=nova)


class ViewNovidades(discord.ui.View):
    def __init__(self, atual: str = "resumo", autor_id: Optional[int] = None) -> None:
        super().__init__(timeout=900)
        self.autor_id = autor_id
        self.add_item(MenuNovidades(atual))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.autor_id is not None and interaction.user.id != self.autor_id:
            await interaction.response.send_message("🦊 Esse guia é de quem abriu o comando. Use `/infolastupdate` para abrir o seu.", ephemeral=True)
            return False
        return True


class Novidades(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @app_commands.command(name="infolastupdate", description="O que mudou na última atualização e como usar as novidades (só a equipe).")
    @app_commands.guild_only()
    @app_commands.describe(secao="Ir direto para uma seção")
    @app_commands.choices(secao=[app_commands.Choice(name=s[1], value=s[0]) for s in T.SECOES[:25]])
    @exigir_nivel(config.NIVEL_STAFF)
    @app_commands.checks.cooldown(1, 5.0)
    async def infolastupdate(self, interaction: discord.Interaction, secao: Optional[app_commands.Choice[str]] = None) -> None:
        chave = secao.value if secao else "resumo"
        await interaction.response.send_message(embed=embed_da_secao(chave), view=ViewNovidades(chave, interaction.user.id), ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Novidades(bot))
