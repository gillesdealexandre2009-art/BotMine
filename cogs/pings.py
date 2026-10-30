"""Pings: cargos que a pessoa escolhe para receber avisos (avisos, changelogs, eventos, boas-vindas, chamar para jogar, enquetes, sorteios,
lore e bump). Cada ping ligado soma no /daily do Discord e na diária do Minecraft (+Caudas e +XP por ping, valores em /ajustes), e acumula.

* O painel fica no canal de pings (função "pings" do /setup, ou um canal com "pings" no nome): um botão por ping.
* `/pings configurar` (Admin) cria os cargos que faltam e publica o painel. O bump usa o cargo antigo `cargo_bump`.
* O bônus é pago UMA vez por origem ('dc' = /daily do Discord, 'mc' = diária do jogo) e por dia (tabela ping_bonus).
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
from utils.helpers import canal_da_funcao, com_banner, embed, formatar_moeda, nivel_por_xp, pode_gerenciar_cargo, publicar_ou_editar, responder
from utils.permissoes import checar_membro, eh_membro, exigir_nivel

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.pings")
COR_CARGO = discord.Color.from_rgb(185, 166, 240)  # lilás
CHAVES = tuple(p[0] for p in config.PINGS)


# ------------------------------------------------------------------ funções puras (testáveis)
def pings_ligados(cargos_do_membro: set[int], ids_por_ping: dict[str, int]) -> list[str]:
    """Chaves dos pings que a pessoa tem ligados, na ordem de config.PINGS. Ping sem cargo criado não conta."""
    return [chave for chave in CHAVES if ids_por_ping.get(chave) and ids_por_ping[chave] in cargos_do_membro]


def bonus_do_daily(n_pings: int, caudas_por_ping: int, xp_por_ping: int) -> tuple[int, int]:
    """(Caudas, XP) que `n_pings` somam em cada daily. Cada ping vale o mesmo e o resultado acumula (n vezes)."""
    n = max(0, n_pings)
    return n * max(0, caudas_por_ping), n * max(0, xp_por_ping)


def nome_do_ping(chave: str) -> str:
    return next((nome for c, _e, nome, _d in config.PINGS if c == chave), chave)


# ------------------------------------------------------------------ botão (sobrevive a reinício)
class BotaoPing(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:ping:(?P<chave>[a-z_]+)"):
    def __init__(self, chave: str, rotulo: str = "", emoji: Optional[str] = None) -> None:
        super().__init__(
            discord.ui.Button(label=(rotulo or chave)[:80], emoji=emoji, style=discord.ButtonStyle.secondary, custom_id=f"kiza:ping:{chave}")
        )
        self.chave = chave

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoPing":  # type: ignore[override]
        return cls(match["chave"], item.label or "", str(item.emoji) if item.emoji else None)

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Pings")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.alternar(interaction, self.chave)


def view_pings() -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    for chave, emoji, nome, _desc in config.PINGS:
        view.add_item(BotaoPing(chave, nome, emoji))
    return view


class Pings(commands.Cog):
    grupo = app_commands.Group(name="pings", description="Escolha os avisos que você recebe (e ganhe bônus no daily).", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoPing)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ dados
    async def ids_cargos(self, guild_id: int) -> dict[str, int]:
        out: dict[str, int] = {}
        for chave in CHAVES:
            cargo_id = await self.bot.banco.get_config_int(guild_id, config.chave_cargo_ping(chave))
            if cargo_id:
                out[chave] = cargo_id
        return out

    async def ligados_do_membro(self, membro: discord.Member) -> list[str]:
        ids = await self.ids_cargos(membro.guild.id)
        return pings_ligados({r.id for r in membro.roles}, ids)

    async def valores(self, guild_id: int) -> tuple[bool, int, int]:
        """(ligado, Caudas por ping, XP por ping)."""
        b = self.bot.banco
        return (
            bool(await b.ajuste(guild_id, "ping_ligado")),
            await b.ajuste(guild_id, "ping_daily_caudas"),
            await b.ajuste(guild_id, "ping_daily_xp"),
        )

    async def canal_pings(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        canal = await canal_da_funcao(self.bot, guild, "pings")
        return canal if isinstance(canal, discord.TextChannel) else None

    async def mencao_canal(self, guild: discord.Guild) -> str:
        canal = await self.canal_pings(guild)
        return canal.mention if canal else "**o canal de pings**"

    # ------------------------------------------------------------------ bônus do daily
    async def aplicar_bonus_daily(self, guild: discord.Guild, membro: discord.Member, origem: str, dia: str) -> Optional[dict[str, int]]:
        """Paga o bônus de pings de um daily ('dc' ou 'mc'), uma vez por dia e origem. Devolve {n, caudas, xp, saldo, xp_depois} ou None
        (sem pings, bônus desligado ou já pago hoje)."""
        ligado, por_c, por_x = await self.valores(guild.id)
        if not ligado:
            return None
        n = len(await self.ligados_do_membro(membro))
        caudas, xp = bonus_do_daily(n, por_c, por_x)
        if n == 0 or (caudas == 0 and xp == 0):
            return None
        r = await self.bot.banco.ping_bonus_aplicar(guild.id, membro.id, origem, dia, n, caudas, xp)
        if r is None:
            return None
        if xp:
            antes, depois = nivel_por_xp(r["xp_antes"])[0], nivel_por_xp(r["xp_depois"])[0]
            cog = self.bot.get_cog("XP")
            if cog is not None and depois > antes:
                try:
                    await cog.aplicar_cargo_nivel(membro, depois)  # type: ignore[attr-defined]
                    await cog.premiar_niveis(membro, antes, depois)  # type: ignore[attr-defined]
                except Exception:
                    log.exception("Não apliquei o nível vindo do bônus de pings")
        return {"n": n, "caudas": caudas, "xp": xp, "saldo": r["saldo"], "xp_depois": r["xp_depois"]}

    async def dica_sem_pings(self, guild: discord.Guild, membro: discord.Member) -> str:
        """Frase de incentivo para o /daily de quem não tem nenhum ping ('' se o bônus está desligado ou a pessoa já tem pings)."""
        ligado, por_c, por_x = await self.valores(guild.id)
        if not ligado or (por_c == 0 and por_x == 0) or await self.ligados_do_membro(membro):
            return ""
        return textos.DAILY_DICA_PINGS.format(canal=await self.mencao_canal(guild), caudas=formatar_moeda(por_c), xp=por_x)

    # ------------------------------------------------------------------ ligar e desligar
    async def alternar(self, interaction: discord.Interaction, chave: str) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not isinstance(membro, discord.Member) or chave not in CHAVES:
            return
        ligado, por_c, por_x = await self.valores(guild.id)
        if not ligado:
            await responder(interaction, textos.PINGS_DESLIGADOS)
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, textos.CARGOS_SO_MEMBROS)
            return
        cargo_id = (await self.ids_cargos(guild.id)).get(chave)
        cargo = guild.get_role(cargo_id) if cargo_id else None
        if cargo is None:
            await responder(interaction, textos.PING_SEM_CARGO)
            return
        if not pode_gerenciar_cargo(guild, cargo):
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=cargo.name))
            return
        tinha = cargo in membro.roles
        try:
            if tinha:
                await membro.remove_roles(cargo, reason="Kiza: ping desligado")
            else:
                await membro.add_roles(cargo, reason="Kiza: ping ligado")
        except discord.Forbidden:
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=cargo.name))
            return
        # o cache do membro ainda pode estar velho: recalcula pelo estado que acabamos de aplicar
        ids = await self.ids_cargos(guild.id)
        atuais = {r.id for r in membro.roles}
        atuais = (atuais - {cargo.id}) if tinha else (atuais | {cargo.id})
        n = len(pings_ligados(atuais, ids))
        caudas, xp = bonus_do_daily(n, por_c, por_x)
        modelo = textos.PING_DESLIGADO if tinha else textos.PING_LIGADO
        await responder(interaction, modelo.format(nome=nome_do_ping(chave), n=n, caudas=formatar_moeda(caudas), xp=xp))

    # ------------------------------------------------------------------ painel
    async def publicar_painel(self, guild: discord.Guild) -> tuple[bool, str]:
        canal = await self.canal_pings(guild)
        if canal is None:
            return False, textos.PINGS_SEM_CANAL
        _lig, por_c, por_x = await self.valores(guild.id)
        total = len(config.PINGS)
        e = embed(
            textos.PINGS_TITULO,
            textos.PINGS_DESC.format(caudas=formatar_moeda(por_c), xp=por_x, total=total, total_c=formatar_moeda(por_c * total), total_x=por_x * total),
        )
        e.add_field(
            name=textos.PINGS_CAMPO_LISTA,
            value="\n".join(f"{emoji} **{nome}**: {desc}" for _c, emoji, nome, desc in config.PINGS),
            inline=False,
        )
        e.set_footer(text=textos.PINGS_RODAPE)
        embeds, arquivos = com_banner("pings", [e])
        try:
            await publicar_ou_editar(self.bot, guild, canal, "pings", embeds=embeds, view=view_pings(), arquivos=arquivos)
        except discord.HTTPException:
            log.warning("Falha ao publicar o painel de pings", exc_info=True)
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="configurar", description="(Admin) Cria os cargos de ping que faltam e publica o painel no canal de pings.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def configurar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        if await self.canal_pings(guild) is None:
            await interaction.response.send_message(textos.PINGS_SEM_CANAL, ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        criados = 0
        for chave, emoji, nome, _desc in config.PINGS:
            chave_cfg = config.chave_cargo_ping(chave)
            atual = await self.bot.banco.get_config_int(guild.id, chave_cfg)
            if atual and guild.get_role(atual):
                continue
            try:
                cargo = await guild.create_role(name=f"{emoji} {nome}", mentionable=True, color=COR_CARGO, reason="Kiza: cargo de ping")
            except discord.HTTPException:
                log.warning("Não consegui criar o cargo do ping %s", chave, exc_info=True)
                await interaction.followup.send(textos.PINGS_SEM_PERMISSAO, ephemeral=True)
                return
            await self.bot.banco.set_config(guild.id, chave_cfg, str(cargo.id))
            criados += 1
        ok, onde = await self.publicar_painel(guild)
        await interaction.followup.send(textos.PINGS_CONFIGURADO.format(criados=criados, canal=onde) if ok else onde, ephemeral=True)

    @grupo.command(name="painel", description="(Admin) Publica de novo o painel de pings (edita a mensagem que já existe).")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def painel(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        ok, onde = await self.publicar_painel(guild)
        await interaction.followup.send(onde if not ok else f"Painel atualizado em {onde}.", ephemeral=True)

    @grupo.command(name="meus", description="Mostra os pings que você tem ligados e quanto eles já renderam.")
    async def meus(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        assert guild is not None and isinstance(membro, discord.Member)
        _lig, por_c, por_x = await self.valores(guild.id)
        ligados = await self.ligados_do_membro(membro)
        if not ligados:
            await responder(interaction, textos.PINGS_NENHUM.format(canal=await self.mencao_canal(guild), caudas=formatar_moeda(por_c), xp=por_x))
            return
        caudas, xp = bonus_do_daily(len(ligados), por_c, por_x)
        c_total, x_total = await self.bot.banco.ping_bonus_total(guild.id, membro.id)
        lista = ", ".join(nome_do_ping(c) for c in ligados)
        await responder(
            interaction,
            textos.PINGS_MEUS.format(lista=lista, n=len(ligados), caudas=formatar_moeda(caudas), xp=xp, c_total=formatar_moeda(c_total), x_total=x_total),
        )


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Pings(bot))
