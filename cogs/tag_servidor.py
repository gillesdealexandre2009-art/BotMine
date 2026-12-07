"""Tag da Toca: incentivo a usar a tag do servidor no perfil do Discord.

Quem está com a tag da VULPUS (e ela ligada) ganha o cargo "Gaturno" (preto e branco, ícone de dois gatinhos em yin e yang) enquanto usar
e um presente único (caudas e XP). Tirar a tag tira o cargo; o presente não é cobrado de volta. O cargo é só visual (sem permissões) e fica
na parte de baixo da lista, para qualquer cor de nome que a pessoa escolheu continuar valendo.
A Kiza confere quando o perfil da pessoa muda, a cada 15 minutos e quando alguém toca em "Conferir agora" (botão no Ateliê).
"""
from __future__ import annotations

import base64
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands, tasks
from discord.http import Route

import config
import textos_tag as T
from utils.helpers import embed, responder
from utils.permissoes import eh_membro
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.tag")

NOME_CARGO = "🐈‍⬛ Gaturno"
ICONE = Path(__file__).resolve().parent.parent / "assets" / "tag" / "gaturno.png"
# preto e branco com tons que ainda se leem no tema escuro (o preto puro sumiria): cinza claro para cinza médio
CORES = {"primary_color": 0xF2F4F7, "secondary_color": 0x8B949E, "tertiary_color": None}
TAG_PADRAO = "キツネ"


# ------------------------------------------------------------------ função pura (testável)
def estado_da_tag(membro: Any, guild_id: int) -> str:
    """'usa' (tag da Toca ligada), 'desligada' (escolheu a da Toca mas está desligada), 'outra' (tag de outro servidor) ou 'nao'."""
    pg = getattr(membro, "primary_guild", None)
    if pg is None or not getattr(pg, "id", None):
        return "nao"
    if pg.id != guild_id:
        return "outra"
    return "usa" if pg.identity_enabled and pg.tag else "desligada"


class ConferirView(BaseView):
    def __init__(self) -> None:
        super().__init__(timeout=600)

    @discord.ui.button(label=T.BOTAO_CONFERIR, emoji="🔎", style=discord.ButtonStyle.success)
    async def conferir(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("TagServidor")
        if cog is not None:
            await cog.conferir_pedido(interaction)  # type: ignore[attr-defined]


class PainelTagView(BaseView):
    """Botão do aviso no canal seja-um-kitsune (persistente): abre a conferência da tag."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label=T.BOTAO_CONFERIR, emoji="🏷️", style=discord.ButtonStyle.success, custom_id="kiza:tag:abrir")
    async def abrir(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("TagServidor")
        if cog is not None:
            await cog.abrir(interaction)  # type: ignore[attr-defined]


class TagServidor(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._pronto = False

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelTagView()]

    async def cog_load(self) -> None:
        self.varredura.start()

    async def cog_unload(self) -> None:
        self.varredura.cancel()

    # ---------------------------------------------------------------- cargo e presente
    async def _cargo(self, guild: discord.Guild, criar: bool) -> Optional[discord.Role]:
        rid = await self.bot.banco.get_config_int(guild.id, "cargo_tag")
        cargo = guild.get_role(rid) if rid else None
        if cargo is None:
            cargo = next((r for r in guild.roles if r.name == NOME_CARGO and not r.managed), None)
        if cargo is None and criar:
            cargo = await self._criar_cargo(guild)
            if cargo is None:
                return None
        if cargo is not None and cargo.id != rid:
            await self.bot.banco.set_config(guild.id, "cargo_tag", str(cargo.id))
        return cargo

    async def _criar_cargo(self, guild: discord.Guild) -> Optional[discord.Role]:
        """Cria o Gaturno: sem permissões, degradê preto e branco, ícone dos gatinhos, bem embaixo na lista."""
        payload: dict[str, Any] = {"name": NOME_CARGO, "permissions": "0", "hoist": False, "mentionable": False, "colors": dict(CORES)}
        if "ROLE_ICONS" in guild.features and ICONE.exists():
            payload["icon"] = "data:image/png;base64," + base64.b64encode(ICONE.read_bytes()).decode()
        if "ENHANCED_ROLE_COLORS" not in guild.features:
            payload["colors"] = {"primary_color": CORES["primary_color"], "secondary_color": None, "tertiary_color": None}
        try:
            dados = await self.bot.http.request(Route("POST", "/guilds/{guild_id}/roles", guild_id=guild.id), json=payload, reason="Kiza: Tag da Toca (cargo Gaturno)")
        except discord.HTTPException:
            log.warning("Não consegui criar o cargo da tag", exc_info=True)
            return None
        rid = int(dados["id"])
        cargo = guild.get_role(rid)
        try:
            await guild.edit_role_positions({discord.Object(id=rid): 1}, reason="Kiza: Tag da Toca (Gaturno fica embaixo)")
        except discord.HTTPException:
            log.warning("Não consegui posicionar o cargo da tag", exc_info=True)
        return cargo or guild.get_role(rid)

    async def _presente(self, guild: discord.Guild, membro: discord.Member) -> bool:
        """Entrega o presente uma vez só. True se entregou agora."""
        if not await self.bot.banco.tag_bonus_registrar(guild.id, membro.id):
            return False
        await self.bot.banco.creditar(guild.id, membro.id, config.TAG_BONUS_CAUDAS, "tag_servidor")
        await self.bot.banco.adicionar_xp(guild.id, membro.id, config.TAG_BONUS_XP)
        try:
            await membro.send(T.DM_PRESENTE.format(caudas=config.TAG_BONUS_CAUDAS, moeda=config.MOEDA_NOME, xp=config.TAG_BONUS_XP))
        except (discord.Forbidden, discord.HTTPException):
            pass  # DM fechada: sem problema, o presente já está na conta
        return True

    async def conferir(self, membro: discord.Member) -> str:
        """Ajusta o cargo e o presente conforme a tag. Devolve 'novo' (acabou de ganhar), 'ja' (usa e já tinha), ou o estado ('nao', 'outra', 'desligada')."""
        guild = membro.guild
        estado = estado_da_tag(membro, guild.id)
        if estado == "usa":
            cargo = await self._cargo(guild, criar=True)
            if cargo is not None and cargo not in membro.roles:
                try:
                    await membro.add_roles(cargo, reason="Kiza: usa a tag da Toca")
                except discord.HTTPException:
                    log.warning("Não consegui dar o cargo da tag a %s", membro.id, exc_info=True)
            return "novo" if await self._presente(guild, membro) else "ja"
        cargo = await self._cargo(guild, criar=False)
        if cargo is not None and cargo in membro.roles:
            try:
                await membro.remove_roles(cargo, reason="Kiza: deixou de usar a tag da Toca")
            except discord.HTTPException:
                log.warning("Não consegui tirar o cargo da tag de %s", membro.id, exc_info=True)
        return estado

    # ---------------------------------------------------------------- gatilhos
    @commands.Cog.listener()
    async def on_user_update(self, antes: discord.User, depois: discord.User) -> None:
        try:
            if getattr(antes, "_primary_guild", None) == getattr(depois, "_primary_guild", None):
                return
            for guild in self.bot.guilds:
                membro = guild.get_member(depois.id)
                if membro is not None and not membro.bot and await eh_membro(self.bot, membro):
                    await self.conferir(membro)
        except Exception:
            log.exception("Falha ao conferir a tag de %s", depois.id)

    @tasks.loop(minutes=15)
    async def varredura(self) -> None:
        for guild in self.bot.guilds:
            try:
                for membro in list(guild.members):
                    if membro.bot:
                        continue
                    # só mexe em quem usa a tag ou ainda tem o cargo (o resto não gasta nem uma consulta)
                    if estado_da_tag(membro, guild.id) == "usa" or any(r.name == NOME_CARGO for r in membro.roles):
                        await self.conferir(membro)
            except Exception:
                log.exception("Falha na varredura da tag em %s", guild.id)

    @varredura.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()

    # ---------------------------------------------------------------- tela do Ateliê
    async def abrir(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, T.SO_MEMBROS)
            return
        tag = next((m.primary_guild.tag for m in guild.members if estado_da_tag(m, guild.id) == "usa"), None) or TAG_PADRAO
        usam = sum(1 for m in guild.members if not m.bot and estado_da_tag(m, guild.id) == "usa")
        estado = estado_da_tag(membro, guild.id)
        cargo = await self._cargo(guild, criar=True)
        status = {"usa": T.STATUS_USA, "nao": T.STATUS_NAO, "outra": T.STATUS_OUTRA, "desligada": T.STATUS_DESLIGADA}[estado]
        e = embed(T.TITULO, T.EXPLICA.format(tag=f"**{tag}**", cargo=cargo.mention if cargo is not None else f"**{NOME_CARGO}**", caudas=config.TAG_BONUS_CAUDAS, moeda=config.MOEDA_NOME,
                                             xp=config.TAG_BONUS_XP, servidor=guild.name))
        e.add_field(name="Você", value=status, inline=False)
        if usam:
            e.set_footer(text=T.CONTAGEM.format(n=usam))
        await responder(interaction, embed=e, view=ConferirView())

    async def conferir_pedido(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        await interaction.response.defer(ephemeral=True)
        # o objeto da interação pode estar com o perfil antigo: usa o membro do cache, que o gateway mantém atualizado
        atual = guild.get_member(membro.id) or membro
        r = await self.conferir(atual)  # type: ignore[arg-type]
        cargo = NOME_CARGO
        if r == "novo":
            msg = T.CONFERIDO_NOVO.format(cargo=cargo, caudas=config.TAG_BONUS_CAUDAS, moeda=config.MOEDA_NOME, xp=config.TAG_BONUS_XP)
        elif r == "ja":
            msg = T.CONFERIDO_JA.format(cargo=cargo, caudas=config.TAG_BONUS_CAUDAS, moeda=config.MOEDA_NOME)
        else:
            msg = {"outra": T.STATUS_OUTRA, "desligada": T.STATUS_DESLIGADA}.get(r, T.CONFERIDO_NAO)
        await responder(interaction, msg)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(TagServidor(bot))
