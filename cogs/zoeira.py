"""Zoeira: anúncios DESCONTRAÍDOS, completamente separados dos avisos oficiais.

* Canal próprio (função "zoeira" do /setup) e cargo próprio, opcional: ninguém é marcado se não pedir (botão do painel ou `/zoeira receber`).
* `/zoeira anunciar` (permissão `zoeira.anunciar`, padrão Staff): a única menção possível é a do cargo da zoeira (nunca @everyone, @here, pessoas ou
  outros cargos); sem links nem convites; com intervalo entre anúncios (geral e por autor) e teto diário; tudo na auditoria.
* Cada anúncio leva um botão 🗑️ que a staff usa para apagar conteúdo inadequado (também auditado).
* O canal da zoeira NUNCA pode ser o mesmo de outra função do /setup (avisos, changelog, regras...): comunicado oficial não se mistura com piada.
"""
from __future__ import annotations

import logging
import re
import time
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
from utils.helpers import canal_da_funcao, embed, pode_gerenciar_cargo, publicar_ou_editar, responder
from utils.permissoes import checar_membro, eh_membro, exigir_nivel, exigir_permissao, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.zoeira")

CHAVE_CANAL = "zoeira"
CHAVE_CARGO = "cargo_zoeira"
ACAO_ANUNCIO = "zoeira_anuncio"
MAX_TEXTO = 400
INTERVALO_GERAL_S = 30 * 60  # no máximo um anúncio a cada 30 minutos, de qualquer autor
INTERVALO_AUTOR_S = 60 * 60  # e no máximo um por hora por pessoa
LIMITE_DIA = 6  # teto de anúncios por dia (24 h móveis)
COR_ZOEIRA = 0xF39C12
_MENCAO = re.compile(r"<(?:@[!&]?|#)\d+>")
_LINK = re.compile(r"(?:https?://|www\.|discord\.gg/|discord(?:app)?\.com/invite)", re.IGNORECASE)


# ------------------------------------------------------------------ regras puras (testáveis)
def limpar_texto(texto: str) -> str:
    """Texto do anúncio: sem menções (pessoas, cargos, canais, @everyone/@here), espaços e quebras em ordem, no máximo MAX_TEXTO."""
    sem_mencoes = _MENCAO.sub("", texto)
    sem_mencoes = sem_mencoes.replace("@everyone", "everyone").replace("@here", "here")  # fica legível, mas sem marcar ninguém
    linhas = [" ".join(linha.split()) for linha in sem_mencoes.splitlines()]
    juntas = "\n".join(l for l in linhas if l)[: MAX_TEXTO * 2]
    return juntas.strip()[:MAX_TEXTO]


def tem_link(texto: str) -> bool:
    return bool(_LINK.search(texto))


def motivo_de_espera(agora: float, anuncios: list[tuple[int, str]], autor_id: str) -> Optional[str]:
    """Por que NÃO pode anunciar agora (texto pronto), ou None. `anuncios` = (timestamp, autor) dos anúncios recentes (24 h), mais novos primeiro."""
    if len(anuncios) >= LIMITE_DIA:
        return textos.ZOEIRA_LIMITE_DIA.format(limite=LIMITE_DIA)
    if anuncios:
        resto_geral = int(anuncios[0][0] + INTERVALO_GERAL_S - agora)
        if resto_geral > 0:
            return textos.ZOEIRA_ESPERA_GERAL.format(minutos=max(1, -(-resto_geral // 60)))
    for ts, autor in anuncios:
        if autor == autor_id:
            resto = int(ts + INTERVALO_AUTOR_S - agora)
            if resto > 0:
                return textos.ZOEIRA_ESPERA_AUTOR.format(minutos=max(1, -(-resto // 60)))
            break
    return None


# ------------------------------------------------------------------ botões (sobrevivem a reinício)
class BotaoReceber(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:zoeira:receber"):
    def __init__(self) -> None:
        super().__init__(discord.ui.Button(label="Receber a zoeira", emoji="🤪", style=discord.ButtonStyle.secondary, custom_id="kiza:zoeira:receber"))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoReceber":  # type: ignore[override]
        return cls()

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Zoeira")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.alternar(interaction)


class BotaoApagar(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:zoeira:apagar"):
    def __init__(self) -> None:
        super().__init__(discord.ui.Button(label="Apagar (staff)", emoji="🗑️", style=discord.ButtonStyle.danger, custom_id="kiza:zoeira:apagar"))

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoApagar":  # type: ignore[override]
        return cls()

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Zoeira")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.apagar(interaction)


def view_painel() -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoReceber())
    return view


def view_anuncio() -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoApagar())
    return view


class Zoeira(commands.Cog):
    grupo = app_commands.Group(name="zoeira", description="Anúncios descontraídos (separados dos avisos oficiais).", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoReceber, BotaoApagar)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ dados
    async def canal(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        canal = await canal_da_funcao(self.bot, guild, CHAVE_CANAL)
        return canal if isinstance(canal, discord.TextChannel) else None

    async def canal_misturado(self, guild: discord.Guild, canal: discord.TextChannel) -> Optional[str]:
        """Nome da função oficial que usa o MESMO canal da zoeira (None = separado). Comunicado oficial não se mistura com piada."""
        for chave in config.CANAIS_CONFIG:
            if chave == CHAVE_CANAL:
                continue
            if await self.bot.banco.get_config_int(guild.id, f"canal_{chave}") == canal.id:
                return config.CANAIS_CONFIG[chave]
        return None

    async def cargo(self, guild: discord.Guild) -> Optional[discord.Role]:
        cargo_id = await self.bot.banco.get_config_int(guild.id, CHAVE_CARGO)
        return guild.get_role(cargo_id) if cargo_id else None

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="anunciar", description="Publica um anúncio descontraído no canal da zoeira (marca só quem pediu para receber).")
    @app_commands.describe(texto="O que você quer anunciar (sem links; até 400 letras)")
    @exigir_permissao("zoeira.anunciar")
    async def anunciar(self, interaction: discord.Interaction, texto: app_commands.Range[str, 3, 600]) -> None:
        guild, autor = interaction.guild, interaction.user
        assert guild is not None and isinstance(autor, discord.Member)
        canal = await self.canal(guild)
        if canal is None:
            await responder(interaction, textos.ZOEIRA_SEM_CANAL)
            return
        misturado = await self.canal_misturado(guild, canal)
        if misturado:
            await responder(interaction, textos.ZOEIRA_CANAL_MISTURADO.format(funcao=misturado))
            return
        limpo = limpar_texto(texto)
        if len(limpo) < 3:
            await responder(interaction, textos.ZOEIRA_TEXTO_VAZIO)
            return
        if tem_link(limpo):
            await responder(interaction, textos.ZOEIRA_SEM_LINK)
            return
        desde = int(time.time()) - 24 * 3600
        anuncios = [(int(l["ts"]), str(l["ator_id"])) for l in await self.bot.banco.auditoria_da_acao(guild.id, ACAO_ANUNCIO, desde)]
        espera = motivo_de_espera(time.time(), anuncios, str(autor.id))
        if espera:
            await responder(interaction, espera)
            return
        cargo = await self.cargo(guild)
        pode_marcar = cargo is not None and cargo.mentionable
        e = embed(textos.ZOEIRA_TITULO, limpo, COR_ZOEIRA)
        e.set_footer(text=textos.ZOEIRA_RODAPE.format(autor=autor.display_name))
        permitidas = discord.AllowedMentions(everyone=False, users=False, roles=[cargo] if pode_marcar and cargo is not None else False)
        try:
            await canal.send(content=cargo.mention if pode_marcar and cargo is not None else None, embed=e, view=view_anuncio(), allowed_mentions=permitidas)
        except discord.HTTPException as erro:
            log.warning("Não consegui publicar o anúncio da zoeira (HTTP %s, código %s)", erro.status, erro.code, exc_info=True)
            await bot_auditar(self.bot, guild, autor, "falha", limpo, f"HTTP {erro.status}")
            await responder(interaction, textos.ZOEIRA_ERRO_PUBLICAR)
            return
        await bot_auditar(self.bot, guild, autor, "ok", limpo, canal.mention)
        await responder(interaction, textos.ZOEIRA_PUBLICADO.format(canal=canal.mention, marcou="marcando o cargo" if pode_marcar else "sem marcar ninguém"))

    @grupo.command(name="receber", description="Liga ou desliga o aviso dos anúncios da zoeira (você escolhe, ninguém é marcado à força).")
    async def receber(self, interaction: discord.Interaction) -> None:
        await self.alternar(interaction)

    @grupo.command(name="painel", description="(Admin) Cria o cargo da zoeira (se faltar) e publica o painel para quem quiser receber os avisos.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def painel(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        canal = await self.canal(guild)
        if canal is None:
            await interaction.response.send_message(textos.ZOEIRA_SEM_CANAL, ephemeral=True)
            return
        misturado = await self.canal_misturado(guild, canal)
        if misturado:
            await interaction.response.send_message(textos.ZOEIRA_CANAL_MISTURADO.format(funcao=misturado), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        cargo = await self.cargo(guild)
        if cargo is None:
            try:
                cargo = await guild.create_role(name="🤪 Zoeira", mentionable=True, color=discord.Color(COR_ZOEIRA), reason="Kiza: cargo opcional da zoeira")
            except discord.HTTPException:
                log.warning("Não consegui criar o cargo da zoeira", exc_info=True)
                await interaction.followup.send(textos.ZOEIRA_SEM_PERMISSAO, ephemeral=True)
                return
            await self.bot.banco.set_config(guild.id, CHAVE_CARGO, str(cargo.id))
        e = embed(textos.ZOEIRA_PAINEL_TITULO, textos.ZOEIRA_PAINEL_DESC, COR_ZOEIRA)
        try:
            await publicar_ou_editar(self.bot, guild, canal, "zoeira", embeds=[e], view=view_painel())
        except discord.HTTPException:
            log.warning("Não consegui publicar o painel da zoeira", exc_info=True)
            await interaction.followup.send(textos.SETUP_ERRO_PUBLICAR, ephemeral=True)
            return
        await interaction.followup.send(textos.ZOEIRA_PAINEL_OK.format(canal=canal.mention, cargo=cargo.mention), ephemeral=True)

    # ------------------------------------------------------------------ ações dos botões
    async def alternar(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not isinstance(membro, discord.Member):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, textos.CARGOS_SO_MEMBROS)
            return
        cargo = await self.cargo(guild)
        if cargo is None:
            await responder(interaction, textos.ZOEIRA_SEM_CARGO)
            return
        if not pode_gerenciar_cargo(guild, cargo):
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=cargo.name))
            return
        tinha = cargo in membro.roles
        try:
            if tinha:
                await membro.remove_roles(cargo, reason="Kiza: zoeira desligada")
            else:
                await membro.add_roles(cargo, reason="Kiza: zoeira ligada")
        except discord.Forbidden:
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=cargo.name))
            return
        await responder(interaction, textos.ZOEIRA_DESLIGADA if tinha else textos.ZOEIRA_LIGADA)

    async def apagar(self, interaction: discord.Interaction) -> None:
        """Botão 🗑️: só a staff apaga um anúncio (conteúdo inadequado). Confere o nível NO BACKEND e audita."""
        guild, autor, mensagem = interaction.guild, interaction.user, interaction.message
        if guild is None or not isinstance(autor, discord.Member) or mensagem is None:
            return
        if await nivel_do_membro(self.bot, autor) < config.NIVEL_STAFF:
            await responder(interaction, textos.ZOEIRA_SO_STAFF_APAGA)
            return
        try:
            await mensagem.delete()
        except discord.NotFound:
            pass  # já tinha sumido
        except discord.HTTPException as erro:
            log.warning("Não consegui apagar o anúncio da zoeira (HTTP %s, código %s)", erro.status, erro.code, exc_info=True)
            await responder(interaction, textos.ZOEIRA_ERRO_APAGAR)
            return
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=autor.id, ator_nome=str(autor), acao="zoeira_apagar", alvo_tipo="mensagem", alvo_id=mensagem.id,
            alvo_nome="anúncio da zoeira", resultado="ok",
        )
        await responder(interaction, textos.ZOEIRA_APAGADO)


async def bot_auditar(bot: "Kiza", guild: discord.Guild, autor: discord.Member, resultado: str, texto: str, depois: str) -> None:
    """Registra o anúncio (ou a falha). A auditoria nunca levanta erro: o anúncio já saiu, o registro é só o rastro (e a conta do intervalo)."""
    await bot.banco.auditar(
        guild.id, ator_tipo="discord", ator_id=autor.id, ator_nome=str(autor), acao=ACAO_ANUNCIO, alvo_tipo="canal", alvo_nome="zoeira", depois=depois,
        motivo=texto, resultado=resultado,
    )


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Zoeira(bot))
