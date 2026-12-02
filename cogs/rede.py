"""Rede Anúbis: a lista das comunidades irmãs no canal ♊☏-servidores-☏♊ (`/rede publicar`).

A lista é só um mural público (nome, estado e uma frase): nada de dentro de cada comunidade, nenhum convite e nenhuma ligação entre bots.
A Kiza continua exclusiva da VULPUS; cada comunidade tem a própria equipe, regras e memória.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.helpers import canal_da_funcao, embed, publicar_ou_editar, responder
from utils.permissoes import exigir_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.rede")

NOME_CANAL = "♊☏-servidores-☏♊"
TITULO = "♊ A rede Anúbis ♊"
ESTADOS = {"ativo": "🟢 no ar", "em_breve": "🕯️ em breve"}
# (comunidade, estado, descrição). Igual à lista do repositório ANUBIS (nucleo/rede.py): ao ligar um projeto, troque o estado nos dois lugares.
REDE = [
    ("ANÚBIS", "em_breve", "a Matriz: o farol que mostra se a luz de cada projeto está acesa."),
    ("SONHE", "ativo", "expedição, registros e a atmosfera onírica do Subúrbio."),
    ("PCTC", "em_breve", "o salão elegante e intenso da comunidade brasileira."),
    ("VULPUS", "ativo", "comunidade de Minecraft Bedrock: raposas, clãs e Kitsune."),
    ("ISTAR", "oculto", "a rua à noite: papo solto, sem pressa."),
]
RODAPE = "Cada comunidade tem a própria equipe, regras e memória. Para entrar, peça o convite à equipe do servidor."
SEM_CANAL = "🦊 Não achei o canal da lista. Escolha-o no `/setup` (função **Servidores**) ou crie um canal com «servidores» no nome e rode de novo."
SEM_ACESSO = "🦊 Não consegui escrever nesse canal. Confira se eu posso **ver**, **enviar mensagens** e **inserir links** nele."


def texto_rede() -> str:
    linhas = [f"**{nome}** · {ESTADOS[estado]} — {desc}" for nome, estado, desc in REDE if estado in ESTADOS]
    return "\n".join(linhas) + f"\n\n{RODAPE}"


def montar_embed() -> discord.Embed:
    return embed(TITULO, texto_rede(), config.COR_INFO)


class Rede(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    grupo = app_commands.Group(name="rede", description="Lista das comunidades da rede Anúbis", guild_only=True)

    @grupo.command(name="publicar", description="Publica (ou atualiza) a lista das comunidades no canal ♊☏-servidores-☏♊")
    @exigir_permissao("settings.manage")
    async def publicar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        canal = await canal_da_funcao(self.bot, guild, "servidores")
        if canal is None:
            return await responder(interaction, SEM_CANAL)
        try:
            msg = await publicar_ou_editar(self.bot, guild, canal, "servidores", embeds=[montar_embed()])
        except (discord.Forbidden, discord.HTTPException) as e:
            await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="rede_publicar",
                                         alvo_tipo="canal", alvo_id=canal.id, resultado="falha", motivo=type(e).__name__)
            return await responder(interaction, SEM_ACESSO)
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="rede_publicar",
                                     alvo_tipo="canal", alvo_id=canal.id, resultado="ok")
        await responder(interaction, f"🦊 Lista publicada em {canal.mention}: {msg.jump_url}")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Rede(bot))
