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


def nivel_por_cargos(membro: discord.Member, mapa: dict[int, int], header_staff: Optional[int], header_helper: Optional[int]) -> int:
    """A regra do nível, SEM acesso ao banco (recebe o mapa de cargos já lido): dono e Administrador do Discord = 3; senão o maior nível dos
    cargos mapeados; Header Staff conta como Staff (2) e Header Helper como Helper (1), mesmo sem o cargo base."""
    if membro.guild.owner_id == membro.id or membro.guild_permissions.administrator:
        return 3
    nivel = 0
    for cargo in membro.roles:
        nivel = max(nivel, mapa.get(cargo.id, 0))
    ids = {cargo.id for cargo in membro.roles}
    if header_staff in ids:
        nivel = max(nivel, config.NIVEL_STAFF)
    if header_helper in ids:
        nivel = max(nivel, config.NIVEL_HELPER)
    return nivel


async def nivel_do_membro(bot: "Kiza", membro: discord.Member) -> int:
    """Maior nível entre os cargos do membro. Dono e quem tem Administrador do Discord contam como 3.
    Header Staff conta como Staff (2) e Header Helper como Helper (1), mesmo sem o cargo base."""
    if membro.guild.owner_id == membro.id or membro.guild_permissions.administrator:
        return 3
    header_staff, header_helper = await ids_header(bot, membro.guild.id)
    return nivel_por_cargos(membro, await bot.banco.mapa_niveis(membro.guild.id), header_staff, header_helper)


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


# ------------------------------------------------------------------ permissões granulares
# Cada permissão tem um nível PADRÃO (o mesmo de antes, nada muda para quem não configurou). Um cargo pode CONCEDER (quem tem o cargo passa
# a poder, mesmo abaixo do nível) ou NEGAR (quem tem o cargo deixa de poder). O Dono do servidor sempre pode tudo. A checagem é sempre
# feita aqui, no backend: o que o Discord mostra ou esconde não vale.
PERMISSOES: dict[str, tuple[int, str]] = {
    "player.view": (config.NIVEL_HELPER, "Ver ficha e histórico de jogadores"),
    "player.manage": (config.NIVEL_ADMIN, "Gerenciar contas ligadas e dados de jogadores"),
    "punishment.warn": (config.NIVEL_HELPER, "Aplicar aviso"),
    "punishment.exile": (config.NIVEL_STAFF, "Aplicar exílio"),
    "punishment.suspend": (config.NIVEL_STAFF, "Aplicar suspensão preventiva"),
    "punishment.ban": (config.NIVEL_ADMIN, "Aplicar banimento"),
    "punishment.revoke": (config.NIVEL_ADMIN, "Revogar punição"),
    "transparency.create": (config.NIVEL_ADMIN, "Redigir transparência"),
    "transparency.publish": (config.NIVEL_ADMIN, "Publicar e retificar transparência"),
    "tickets.manage": (config.NIVEL_STAFF, "Atender e transferir tíquetes"),
    "staff.manage": (config.NIVEL_ADMIN, "Gerenciar a equipe"),
    "clans.manage": (config.NIVEL_ADMIN, "Gerenciar clãs"),
    "partnerships.manage": (config.NIVEL_ADMIN, "Gerenciar parcerias"),
    "logs.view": (config.NIVEL_ADMIN, "Ver auditoria e a Central da Administração"),
    "security.manage": (config.NIVEL_ADMIN, "Configurar a segurança (honeypot e afins)"),
    "settings.manage": (config.NIVEL_ADMIN, "Alterar configurações do servidor"),
    "jornada.admin": (config.NIVEL_STAFF, "Administrar a Jornada Vulpus (Shards, selos, recompensas)"),
    # Moderação do Discord: os níveis padrão são os MESMOS de antes (nada muda para quem não configurou). Aviso usa `punishment.warn`.
    "moderation.timeout": (config.NIVEL_STAFF, "Aplicar timeout (/timeout, /mutar, /silenciar)"),
    "moderation.untimeout": (config.NIVEL_STAFF, "Remover timeout (/remover-timeout)"),
    "moderation.kick": (config.NIVEL_STAFF, "Expulsar do Discord (/kick)"),
    "moderation.purge": (config.NIVEL_STAFF, "Apagar mensagens em massa (/limpar)"),
    "zoeira.anunciar": (config.NIVEL_STAFF, "Publicar anúncio descontraído no canal da zoeira (/zoeira anunciar)"),
}
# Quais delas já são EXIGIDAS por algum comando hoje (as demais existem no catálogo, mas ainda não guardam nenhum comando).
PERMISSOES_APLICADAS = frozenset({
    "punishment.exile", "punishment.suspend", "punishment.warn", "player.view", "logs.view", "transparency.create", "transparency.publish", "security.manage",
    "settings.manage", "partnerships.manage", "jornada.admin", "moderation.timeout", "moderation.untimeout", "moderation.kick", "moderation.purge", "zoeira.anunciar",
})


async def tem_permissao(bot: "Kiza", membro: discord.Member, permissao: str) -> bool:
    """O membro pode? Dono sempre; cargo com 'negar' perde; cargo com 'conceder' ganha; senão vale o nível padrão."""
    if permissao not in PERMISSOES:
        return False  # permissão desconhecida nunca libera nada
    if membro.guild.owner_id == membro.id:
        return True
    efeitos = await bot.banco.perm_dos_cargos(membro.guild.id, [r.id for r in membro.roles], permissao)
    if "negar" in efeitos:
        return False
    if "conceder" in efeitos:
        return True
    return await nivel_do_membro(bot, membro) >= PERMISSOES[permissao][0]


def exigir_permissao(permissao: str):
    """Decorator de slash command: exige a permissão granular. Tentativa negada vai para a auditoria."""
    if permissao not in PERMISSOES:
        raise ValueError(f"permissão desconhecida: {permissao}")

    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild is None or not isinstance(interaction.user, discord.Member):
            raise app_commands.NoPrivateMessage()
        bot = interaction.client
        if await tem_permissao(bot, interaction.user, permissao):  # type: ignore[arg-type]
            return True
        await bot.banco.auditar(  # type: ignore[attr-defined]
            interaction.guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="acesso_negado",
            alvo_tipo="permissao", alvo_id=permissao, resultado="negado", motivo=f"comando /{interaction.command.qualified_name if interaction.command else '?'}",
        )
        raise SemPermissao(PERMISSOES[permissao][0])

    return app_commands.check(predicate)
