"""/ajuda e /status."""
from __future__ import annotations

import logging
import platform
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

import io

import config
import textos
from utils.helpers import embed, formatar_duracao
from utils.permissoes import exigir_nivel, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.geral")


class Geral(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @app_commands.command(name="ajuda", description="Mostra o que a Kiza sabe fazer.")
    @app_commands.guild_only()
    async def ajuda(self, interaction: discord.Interaction) -> None:
        nivel = 0
        if isinstance(interaction.user, discord.Member):
            nivel = await nivel_do_membro(self.bot, interaction.user)
        e = embed(textos.AJUDA_TITULO, textos.AJUDA_INTRO)
        chaves = ["membro", "diversao", "suporte"]
        if nivel >= config.NIVEL_HELPER:
            chaves.append("helper")
        if nivel >= config.NIVEL_STAFF:
            chaves.append("staff")
        if nivel >= config.NIVEL_ADMIN:
            chaves.append("admin")
        for chave in chaves:
            nome, valor = textos.AJUDA_CAMPOS[chave]
            e.add_field(name=nome, value=valor.replace("{moeda}", config.MOEDA_NOME), inline=False)
        e.set_footer(text=f"{textos.NOME_BOT} v{config.VERSAO}")
        await interaction.response.send_message(embed=e, ephemeral=True)

    @app_commands.command(name="status", description="Mostra como a Kiza está (latência, tempo online, versão).")
    @app_commands.checks.cooldown(1, 10.0)
    async def status(self, interaction: discord.Interaction) -> None:
        uptime = int((discord.utils.utcnow() - self.bot.iniciou_em).total_seconds())
        banco_ms = await self.bot.banco.ping()
        e = embed(textos.STATUS_TITULO)
        e.add_field(name="Latência", value=f"{round(self.bot.latency * 1000)} ms")
        e.add_field(name="Banco de dados", value=f"{banco_ms:.1f} ms")
        e.add_field(name="Online há", value=formatar_duracao(uptime))
        e.add_field(name="Versão", value=config.VERSAO)
        e.add_field(name="Servidores", value=str(len(self.bot.guilds)))
        e.add_field(name="Python / discord.py", value=f"{platform.python_version()} / {discord.__version__}")
        cerebro = self.bot.get_cog("Cerebro")
        if cerebro is not None:
            e.add_field(name="🧠 Cérebro", value=cerebro.resumo_status(), inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True)

    @app_commands.command(name="gorgify", description="Ajuste pontual de comunicação.")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    @app_commands.describe(
        mensagem="O conteúdo.",
        canal="Destino, se necessário.",
    )
    async def gorgify(
        self,
        interaction: discord.Interaction,
        mensagem: app_commands.Range[str, 1, 2000],
        canal: discord.TextChannel | None = None,
    ) -> None:
        """Publica o texto fornecido pela conta oficial da Kiza."""
        # O comando fica restrito ao proprietário da aplicação, além da permissão padrão.
        if not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message(
                "Esse atalho não está disponível.", ephemeral=True
            )
            return

        destino = canal or interaction.channel
        if not isinstance(destino, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message(
                "Não encontrei um canal de texto válido para publicar.",
                ephemeral=True,
            )
            return

        if interaction.guild is None or destino.guild.id != interaction.guild.id:
            await interaction.response.send_message(
                "O destino precisa pertencer a este servidor.", ephemeral=True
            )
            return

        texto = str(mensagem).strip()
        if not texto:
            await interaction.response.send_message(
                "A mensagem não pode ficar vazia.", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await destino.send(
                texto,
                allowed_mentions=discord.AllowedMentions(
                    everyone=False,
                    roles=False,
                    users=True,
                    replied_user=False,
                ),
            )
        except discord.Forbidden:
            log.warning(
                "Sem permissão para publicar via /gorgify: guild=%s canal=%s autor=%s",
                interaction.guild_id,
                destino.id,
                interaction.user.id,
            )
            await interaction.followup.send(
                "Não consegui publicar nesse canal. Confira minhas permissões.",
                ephemeral=True,
            )
            return
        except discord.HTTPException:
            log.exception(
                "Falha HTTP ao publicar via /gorgify: guild=%s canal=%s autor=%s",
                interaction.guild_id,
                destino.id,
                interaction.user.id,
            )
            await interaction.followup.send(
                "A publicação falhou. Tente novamente em instantes.",
                ephemeral=True,
            )
            return

        await interaction.followup.send("Pronto.", ephemeral=True)

    @app_commands.command(name="cargo-lista", description="(Admin) Lista os apelidos de quem tem um cargo, um por linha (@nick).")
    @app_commands.describe(cargo="O cargo que você quer listar")
    @app_commands.guild_only()
    @exigir_nivel(config.NIVEL_ADMIN)
    async def cargo_lista(self, interaction: discord.Interaction, cargo: discord.Role) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        if not guild.chunked:
            await guild.chunk()  # garante que todos os membros estão na memória
        nomes = sorted((m.nick or m.global_name or m.name for m in cargo.members), key=str.lower)
        if not nomes:
            await interaction.followup.send(textos.CARGO_LISTA_VAZIO.format(cargo=cargo.name), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            return
        texto = "\n".join(f"@{n}" for n in nomes)
        cabecalho = textos.CARGO_LISTA_TOTAL.format(cargo=cargo.name, n=len(nomes))
        if len(texto) <= 1800:
            await interaction.followup.send(f"{cabecalho}\n```\n{texto}\n```", ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
        else:  # lista grande: vai como arquivo de texto (o Discord corta mensagens com mais de 2000 caracteres)
            await interaction.followup.send(
                cabecalho, file=discord.File(io.BytesIO(texto.encode("utf-8")), filename="cargo.txt"), ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Geral(bot))
