"""Níveis de permissão (0 membro, 1 helper, 2 staff, 3 admin) e checks de comando.

A autorização é SEMPRE decidida aqui, em código, a partir dos cargos mapeados no /setup.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands

import config

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza


class SemPermissao(app_commands.CheckFailure):
    def __init__(self, nivel: int) -> None:
        self.nivel = nivel
        super().__init__(f"nível {nivel} necessário")


class NaoEMembro(app_commands.CheckFailure):
    pass


class NaoConfigurado(app_commands.CheckFailure):
    pass


class SoAprovador(app_commands.CheckFailure):
    """Comando ou botão da Central de Divulgação usado por quem não é aprovador."""


async def ids_header(bot: "Kiza", guild_id: int) -> tuple[Optional[int], Optional[int]]:
    """Ids dos cargos Header Staff e Header Helper do /setup (None = não configurado)."""
    banco = bot.banco
    return await banco.get_config_int(guild_id, "cargo_header_staff"), await banco.get_config_int(guild_id, "cargo_header_helper")


async def nivel_do_membro(bot: "Kiza", membro: discord.Member) -> int:
    """Maior nível entre os cargos do membro. Dono e quem tem Administrador do Discord contam como 3.
    Header Staff conta como Staff (2) e Header Helper como Helper (1), mesmo sem o cargo base."""
    if membro.guild.owner_id == membro.id or membro.guild_permissions.administrator:
        return 3
    mapa = await bot.banco.mapa_niveis(membro.guild.id)
    nivel = 0
    for cargo in membro.roles:
        nivel = max(nivel, mapa.get(cargo.id, 0))
    header_staff, header_helper = await ids_header(bot, membro.guild.id)
    ids = {cargo.id for cargo in membro.roles}
    if header_staff in ids:
        nivel = max(nivel, config.NIVEL_STAFF)
    if header_helper in ids:
        nivel = max(nivel, config.NIVEL_HELPER)
    return nivel


async def tipo_de_header(bot: "Kiza", membro: discord.Member) -> Optional[str]:
    """"staff" ou "helper" se a pessoa tem o cargo Header (o de Staff vence); None se não tem nenhum."""
    header_staff, header_helper = await ids_header(bot, membro.guild.id)
    ids = {cargo.id for cargo in membro.roles}
    if header_staff in ids:
        return "staff"
    if header_helper in ids:
        return "helper"
    return None


def escolher_cargo_do_jogo(header_staff: bool, staff: bool, header_helper: bool, helper: bool) -> Optional[str]:
    """Cargo que a pessoa leva para o jogo, pelo maior dos cargos do Discord: staff_header > staff > helper_header > helper.
    Admin não vem do Discord: é decidido só dentro do jogo."""
    if header_staff:
        return "staff_header"
    if staff:
        return "staff"
    if header_helper:
        return "helper_header"
    if helper:
        return "helper"
    return None


async def cargo_do_jogo(bot: "Kiza", membro: discord.Member) -> Optional[str]:
    """Cargo do jogo (staff_header, staff, helper_header, helper) que o Discord diz que a pessoa tem; None se nenhum."""
    mapa = await bot.banco.mapa_niveis(membro.guild.id)
    header_staff, header_helper = await ids_header(bot, membro.guild.id)
    ids = {cargo.id for cargo in membro.roles}
    niveis = {mapa.get(i, 0) for i in ids}
    return escolher_cargo_do_jogo(
        header_staff in ids,
        config.NIVEL_STAFF in niveis,
        header_helper in ids,
        config.NIVEL_HELPER in niveis,
    )


async def cargos_do_jogo_configurados(bot: "Kiza", guild_id: int) -> bool:
    """O /setup já definiu algum cargo de Helper, Staff ou Header? Sem isso o Discord não diz nada sobre cargos do jogo."""
    header_staff, header_helper = await ids_header(bot, guild_id)
    if header_staff or header_helper:
        return True
    return any(n in (config.NIVEL_HELPER, config.NIVEL_STAFF) for n in (await bot.banco.mapa_niveis(guild_id)).values())


async def eh_membro(bot: "Kiza", membro: discord.Member) -> bool:
    """Tem o cargo Membro, Kitsune, ou algum cargo mapeado a um nível (helper/staff/admin/membro)."""
    if await nivel_do_membro(bot, membro) >= 1:
        return True
    cfg = await bot.banco.cfg(membro.guild.id)
    ids = {int(cfg[c]) for c in ("cargo_membro", "cargo_kitsune") if cfg.get(c, "").isdigit()}
    mapa = await bot.banco.mapa_niveis(membro.guild.id)
    return any(cargo.id in ids or cargo.id in mapa for cargo in membro.roles)


async def cargo_membro_configurado(bot: "Kiza", guild: discord.Guild) -> bool:
    return await bot.banco.get_config_int(guild.id, "cargo_membro") is not None


def exigir_nivel(minimo: int):
    """Decorator de slash command: exige nível mínimo."""

    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            raise app_commands.NoPrivateMessage()
        nivel = await nivel_do_membro(interaction.client, interaction.user)  # type: ignore[arg-type]
        if nivel < minimo:
            raise SemPermissao(minimo)
        return True

    return app_commands.check(predicate)


def exigir_header():
    """Decorator de slash command: só Header (Staff ou Helper) e Admin."""

    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            raise app_commands.NoPrivateMessage()
        bot = interaction.client
        if await nivel_do_membro(bot, interaction.user) >= config.NIVEL_ADMIN:  # type: ignore[arg-type]
            return True
        if await tipo_de_header(bot, interaction.user) is None:  # type: ignore[arg-type]
            raise SemPermissao(config.NIVEL_HEADER)
        return True

    return app_commands.check(predicate)


async def checar_membro(interaction: discord.Interaction) -> bool:
    """Usado por `Cog.interaction_check` nos módulos só para membros."""
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        raise app_commands.NoPrivateMessage()
    bot = interaction.client
    nivel = await nivel_do_membro(bot, interaction.user)  # type: ignore[arg-type]
    if nivel >= 3:
        return True
    if not await cargo_membro_configurado(bot, interaction.guild):  # type: ignore[arg-type]
        raise NaoConfigurado()
    if not await eh_membro(bot, interaction.user):  # type: ignore[arg-type]
        raise NaoEMembro()
    return True


async def eh_kitsune(bot: "Kiza", membro: discord.Member) -> bool:
    """Tem o cargo Kitsune (VIP cosmético com bônus pequenos)."""
    cargo_id = await bot.banco.get_config_int(membro.guild.id, "cargo_kitsune")
    return cargo_id is not None and any(r.id == cargo_id for r in membro.roles)
