"""`/permissoes` (só o DONO do servidor): quem pode o quê na administração, por cargo.

O padrão de cada permissão é o nível de antes (Helper, Staff, Admin). Aqui o Dono pode CONCEDER a um cargo uma permissão que ele não teria, ou NEGAR
uma que teria. Nenhum cargo muda as próprias permissões: só o Dono mexe, e cada mudança vai para a auditoria com o estado anterior e o novo.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.helpers import embed, responder
from utils.permissoes import PERMISSOES, PERMISSOES_APLICADAS

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

NIVEL_NOME = {config.NIVEL_HELPER: "Helper", config.NIVEL_STAFF: "Staff", config.NIVEL_ADMIN: "Admin"}
ESCOLHAS = [app_commands.Choice(name=f"{k} · {v[1]}"[:100], value=k) for k, v in list(PERMISSOES.items())[:25]]


def so_dono():
    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild is None or interaction.user.id != interaction.guild.owner_id:
            raise app_commands.CheckFailure("Só o Dono do servidor gerencia permissões.")
        return True

    return app_commands.check(predicate)


class PermissoesAdm(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    grupo = app_commands.Group(name="permissoes", description="(Dono) Permissões da administração por cargo.", guild_only=True)

    async def _mudar(self, interaction: discord.Interaction, cargo: discord.Role, permissao: str, efeito: str | None) -> None:
        guild = interaction.guild
        assert guild is not None
        if cargo.is_default():
            await responder(interaction, "⚠️ Não é possível definir permissões para @everyone.")
            return
        atuais = await self.bot.banco.perm_dos_cargos(guild.id, [cargo.id], permissao)
        antes = next(iter(atuais), "padrão")
        if efeito is None:
            await self.bot.banco.perm_limpar(guild.id, cargo.id, permissao)
            depois = "padrão"
        else:
            await self.bot.banco.perm_definir(guild.id, cargo.id, permissao, efeito, str(interaction.user))
            depois = efeito
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="permissao_alterada", alvo_tipo="cargo",
            alvo_id=cargo.id, alvo_nome=cargo.name, antes=f"{permissao}: {antes}", depois=f"{permissao}: {depois}",
        )
        aviso = "" if permissao in PERMISSOES_APLICADAS else "\nℹ️ Esta permissão ainda não protege nenhum comando; ela está no catálogo para os próximos módulos."
        await responder(interaction, f"✅ `{permissao}` para {cargo.mention}: **{antes}** → **{depois}**.{aviso}")

    @grupo.command(name="conceder", description="Concede a um cargo uma permissão (mesmo abaixo do nível padrão).")
    @app_commands.choices(permissao=ESCOLHAS)
    @so_dono()
    async def conceder(self, interaction: discord.Interaction, cargo: discord.Role, permissao: app_commands.Choice[str]) -> None:
        await self._mudar(interaction, cargo, permissao.value, "conceder")

    @grupo.command(name="negar", description="Nega a um cargo uma permissão (mesmo que o nível padrão a desse).")
    @app_commands.choices(permissao=ESCOLHAS)
    @so_dono()
    async def negar(self, interaction: discord.Interaction, cargo: discord.Role, permissao: app_commands.Choice[str]) -> None:
        await self._mudar(interaction, cargo, permissao.value, "negar")

    @grupo.command(name="limpar", description="Volta o cargo ao padrão para essa permissão.")
    @app_commands.choices(permissao=ESCOLHAS)
    @so_dono()
    async def limpar(self, interaction: discord.Interaction, cargo: discord.Role, permissao: app_commands.Choice[str]) -> None:
        await self._mudar(interaction, cargo, permissao.value, None)

    @grupo.command(name="ver", description="Mostra o catálogo de permissões e as exceções por cargo.")
    @so_dono()
    async def ver(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        linhas = [f"`{k}` · padrão **{NIVEL_NOME.get(v[0], v[0])}** · {v[1]}" + ("" if k in PERMISSOES_APLICADAS else " _(catálogo)_") for k, v in PERMISSOES.items()]
        excecoes = await self.bot.banco.perm_do_servidor(guild.id)
        ex = "\n".join(f"<@&{r['role_id']}> · `{r['permissao']}` · **{r['efeito']}**" for r in excecoes) or "Nenhuma."
        e = embed("🔐 Permissões da administração", "\n".join(linhas)[:3800], config.COR_INFO)
        e.add_field(name="Exceções por cargo", value=ex[:1000], inline=False)
        e.set_footer(text="O Dono sempre pode tudo. _(catálogo)_ = ainda não guarda nenhum comando.")
        await interaction.response.send_message(embed=e, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PermissoesAdm(bot))
