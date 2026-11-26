"""/perfilconfig: cada pessoa escolhe o que aparece no próprio cartão do /perfil (frase, Instagram aprovado, tempo de jogo).

A frase é texto livre mostrado num cartão PÚBLICO: por isso sem links, convites nem menções, até 100 letras, e a equipe pode apagar a de qualquer pessoa.
"""
from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos_perfil as T
from utils.helpers import embed, responder
from utils.permissoes import checar_membro, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.perfil_config")
BIO_MAX = 100
_LINK = re.compile(r"(?:https?://|www\.)\S+|\b\S+\.(?:com|net|org|gg|io|br|me|tv|xyz)(?:/\S*)?\b", re.I)
_CONVITE = re.compile(r"discord(?:app)?\.(?:gg|com/invite)/\S+", re.I)
_MENCAO = re.compile(r"<[@#][!&]?\d+>|@everyone|@here", re.I)
_CONTROLE = re.compile(r"[\x00-\x1f\x7f​-‏‪-‮⁦-⁩]")


# ------------------------------------------------------------------ funções puras (testáveis)
def limpar_bio(texto: Optional[str]) -> tuple[str, bool]:
    """(frase limpa, foi_cortada). Tira links, convites, menções e caracteres de controle; junta espaços; corta em 100 letras."""
    t = _CONTROLE.sub(" ", texto or "")
    t = _LINK.sub("", t)  # links primeiro (leva o https:// junto)
    t = _CONVITE.sub("", t)
    t = _MENCAO.sub("", t)
    t = " ".join(t.split())
    cortada = len(t) > BIO_MAX
    return t[:BIO_MAX].rstrip(), cortada


class PerfilConfig(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    @app_commands.command(name="perfilconfig", description="Escolha o que aparece no seu /perfil (frase, Instagram, tempo de jogo).")
    @app_commands.guild_only()
    @app_commands.describe(
        bio="Sua frase no cartão (até 100 letras, sem links nem menções)",
        limpar_bio="Apaga a frase",
        instagram="Mostrar ou ocultar o seu Instagram aprovado no cartão",
        jogo="Mostrar ou ocultar o tempo de jogo no cartão",
        membro="(Equipe) de quem apagar a frase; só vale com limpar_bio",
    )
    @app_commands.choices(
        instagram=[app_commands.Choice(name="mostrar", value="mostrar"), app_commands.Choice(name="ocultar", value="ocultar")],
        jogo=[app_commands.Choice(name="mostrar", value="mostrar"), app_commands.Choice(name="ocultar", value="ocultar")],
    )
    @app_commands.checks.cooldown(1, 3.0)
    async def perfilconfig(
        self,
        interaction: discord.Interaction,
        bio: Optional[str] = None,
        limpar_bio: Optional[bool] = None,
        instagram: Optional[app_commands.Choice[str]] = None,
        jogo: Optional[app_commands.Choice[str]] = None,
        membro: Optional[discord.Member] = None,
    ) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        banco = self.bot.banco
        if membro is not None and membro.id != interaction.user.id:
            if not limpar_bio or await nivel_do_membro(self.bot, interaction.user) < config.NIVEL_STAFF:
                return await responder(interaction, T.SO_EQUIPE_MEMBRO)
            await banco.perfil_config_definir(guild.id, membro.id, bio="")
            return await responder(interaction, T.BIO_LIMPA_DE.format(pessoa=membro.mention))
        avisos: list[str] = []
        nova_bio: Optional[str] = None
        if limpar_bio:
            nova_bio = ""
        elif bio is not None:
            nova_bio, cortada = limpar_bio_texto(bio)
            if not nova_bio:
                return await responder(interaction, T.BIO_VAZIA_DEPOIS)
            if cortada:
                avisos.append(T.BIO_MUITO_LONGA)
        mudou = nova_bio is not None or instagram is not None or jogo is not None
        cfg = await banco.perfil_config_definir(
            guild.id,
            interaction.user.id,
            bio=nova_bio,
            mostrar_instagram=None if instagram is None else instagram.value == "mostrar",
            mostrar_jogo=None if jogo is None else jogo.value == "mostrar",
        ) if mudou else await banco.perfil_config_obter(guild.id, interaction.user.id)
        vinculo = await banco.insta_vinculo(guild.id, interaction.user.id)
        if vinculo is None:
            insta = T.INSTA_NADA
        elif vinculo["estado"] == "aprovado":
            insta = T.INSTA_APROVADO.format(usuario=vinculo["usuario"], estado=T.MOSTRA if cfg["mostrar_instagram"] else T.OCULTO)
        else:
            insta = T.INSTA_PENDENTE.format(usuario=vinculo["usuario"], codigo=vinculo["codigo"])
        e = embed(T.TITULO, ("\n".join(avisos) + "\n\n" if avisos else "") + (T.SALVO if mudou else T.NADA_MUDOU))
        e.add_field(name=T.CAMPO_BIO, value=f"“{cfg['bio']}”" if cfg["bio"] else T.SEM_BIO, inline=False)
        e.add_field(name=T.CAMPO_INSTA, value=insta, inline=False)
        e.add_field(name=T.CAMPO_JOGO, value=T.MOSTRA if cfg["mostrar_jogo"] else T.OCULTO, inline=False)
        if not mudou:
            e.add_field(name="Como mudar", value=T.CORPO, inline=False)
        await responder(interaction, embed=e)


def limpar_bio_texto(texto: Optional[str]) -> tuple[str, bool]:
    """Atalho (o parâmetro `limpar_bio` do comando esconde o nome da função dentro dele)."""
    return limpar_bio(texto)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PerfilConfig(bot))
