"""Painel de cargos (cores, gênero, DM, faixa etária) com menus persistentes e exclusividade por grupo."""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

import config
import textos
from utils.helpers import (
    canal_da_funcao,
    com_banner,
    embed,
    formatar_moeda,
    nivel_da_cor,
    nivel_por_xp,
    pode_gerenciar_cargo,
    publicar_ou_editar,
    responder,
    sem_acento,
)
from utils.permissoes import eh_membro
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.cargos")


class SelectGrupo(discord.ui.Select):
    """Menu de um grupo. As opções reais são gravadas na mensagem ao publicar."""

    def __init__(self, grupo: str, opcoes: Optional[list[discord.SelectOption]] = None) -> None:
        super().__init__(
            custom_id=f"kiza:cargos:{grupo}",
            placeholder=config.GRUPOS_CARGOS[grupo]["placeholder"],
            min_values=1,
            max_values=1,
            options=opcoes or [discord.SelectOption(label="—", value="0")],
        )
        self.grupo = grupo

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Cargos")
        if cog is None:
            return
        await cog.aplicar_escolha(interaction, self.grupo, self.values[0])  # type: ignore[attr-defined]


class PainelCargosView(BaseView):
    """Um menu por mensagem: cada grupo tem seu próprio embed com banner."""

    def __init__(self, grupo: str, opcoes: Optional[list[discord.SelectOption]] = None) -> None:
        super().__init__(timeout=None)
        self.add_item(SelectGrupo(grupo, opcoes))  # sem opções = registro no setup_hook (só custom_id importa)


class BotaoAvisosBump(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(
            custom_id="kiza:cargos:bump", label=textos.BUMP_PAINEL_BOTAO, emoji="🔔", style=discord.ButtonStyle.primary
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Bump")
        if cog is None:
            await responder(interaction, textos.FUNCAO_DESLIGADA)
            return
        await cog.alternar_avisos(interaction)  # type: ignore[attr-defined]


class PainelBumpView(BaseView):
    def __init__(self) -> None:
        super().__init__(timeout=None)
        self.add_item(BotaoAvisosBump())


def emoji_do_cargo(nome: str) -> Optional[str]:
    return config.EMOJIS_CARGOS.get(sem_acento(nome))


class Cargos(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._cores_conferidas: set[int] = set()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            if guild.id in self._cores_conferidas:
                continue
            self._cores_conferidas.add(guild.id)
            try:
                if await self.garantir_cores(guild):
                    await self.publicar_painel(guild)
            except Exception:
                log.exception("Falha ao criar as cores novas")

    async def garantir_cores(self, guild: discord.Guild) -> int:
        """Cria as cores de config.CORES_NOVAS que ainda não existem, logo abaixo das cores atuais, e põe no grupo "cores".
        Só age com o painel de cores já configurado. Devolve quantas criou."""
        grupos = await self.bot.banco.grupos_cargos(guild.id)
        atuais = [r for r in (guild.get_role(i) for i in grupos.get("cores", [])) if r is not None]
        if not atuais or not guild.me.guild_permissions.manage_roles:
            return 0
        por_nome = {sem_acento(r.name): r for r in guild.roles}
        novos: list[discord.Role] = []
        for nome, cor in config.CORES_NOVAS:
            existente = por_nome.get(sem_acento(nome))
            if existente is not None:
                if existente not in atuais:
                    novos.append(existente)
                continue
            try:
                novos.append(await guild.create_role(name=nome, colour=discord.Colour(cor), reason="Kiza: cores novas por nível"))
            except discord.HTTPException:
                log.warning("Não consegui criar a cor %s", nome, exc_info=True)
        if not novos:
            return 0
        # as novas ficam junto das cores atuais (logo abaixo da mais baixa), para a cor aparecer no nome
        base = min(r.position for r in atuais)
        try:
            await guild.edit_role_positions({r: max(1, base) for r in novos if r.position < guild.me.top_role.position}, reason="Kiza: cores novas")
        except discord.HTTPException:
            log.warning("Não consegui posicionar as cores novas", exc_info=True)
        await self.bot.banco.definir_grupo_cargos(guild.id, "cores", [r.id for r in atuais] + [r.id for r in novos])
        log.info("Cores novas no painel de %s: %s", guild.name, ", ".join(r.name for r in novos))
        return len(novos)

    def views_persistentes(self) -> list[discord.ui.View]:
        return [*(PainelCargosView(grupo) for grupo in config.GRUPOS_CARGOS), PainelBumpView()]

    async def aplicar_escolha(self, interaction: discord.Interaction, grupo: str, valor: str) -> None:
        await interaction.response.defer(ephemeral=True)
        guild, membro = interaction.guild, interaction.user
        if guild is None or not isinstance(membro, discord.Member):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, textos.CARGOS_SO_MEMBROS)
            return

        ids_grupo = set((await self.bot.banco.grupos_cargos(guild.id)).get(grupo, []))
        escolha = int(valor)
        novo = guild.get_role(escolha) if escolha else None
        if escolha and (escolha not in ids_grupo or novo is None):
            await responder(interaction, textos.CARGOS_INVALIDO)
            return
        if novo is not None and not pode_gerenciar_cargo(guild, novo):
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=novo.name))
            return
        if novo is not None and grupo == "cores":
            minimo = nivel_da_cor(novo.name)
            nivel = nivel_por_xp((await self.bot.banco.obter_perfil(guild.id, membro.id))["xp"])[0]
            if nivel < minimo:
                await responder(interaction, textos.CARGOS_COR_BLOQUEADA.format(cargo=novo.name, nivel=minimo, atual=nivel))
                return

        remover = [r for r in membro.roles if r.id in ids_grupo and r.id != escolha]
        try:
            if remover:
                await membro.remove_roles(*remover, reason="Kiza: painel de cargos")
            if novo is not None and novo not in membro.roles:
                await membro.add_roles(novo, reason="Kiza: painel de cargos")
        except discord.Forbidden:
            await responder(interaction, textos.CARGOS_ERRO_PERM.format(cargo=novo.name if novo else "?"))
            return
        if novo is None:
            await responder(interaction, textos.CARGOS_REMOVIDO)
        else:
            await responder(interaction, textos.CARGOS_ATUALIZADO.format(cargo=novo.name))

    async def publicar_painel(self, guild: discord.Guild) -> tuple[bool, str]:
        canal_id = await self.bot.banco.get_config_int(guild.id, "canal_painel_cargos")
        canal = guild.get_channel(canal_id) if canal_id else None
        if not isinstance(canal, discord.TextChannel):
            return False, textos.SETUP_SEM_CANAL

        grupos = await self.bot.banco.grupos_cargos(guild.id)
        publicados = 0
        for grupo, info in config.GRUPOS_CARGOS.items():  # ordem do config = ordem no canal
            cargos = [r for r in (guild.get_role(i) for i in grupos.get(grupo, [])) if r is not None]
            cargos.sort(key=lambda r: -r.position)
            if grupo == "cores":  # da cor de nível mais alto para as livres
                cargos.sort(key=lambda r: -nivel_da_cor(r.name))
            cargos = cargos[:24]
            if not cargos:
                continue
            opcoes, linhas = [], []
            for r in cargos:
                emoji = emoji_do_cargo(r.name)
                minimo = nivel_da_cor(r.name) if grupo == "cores" else 0
                trava = textos.CARGOS_TRAVA.format(nivel=minimo) if minimo else None
                opcoes.append(discord.SelectOption(label=r.name[:100], value=str(r.id), emoji=emoji, description=trava))
                linhas.append(f"{emoji or '•'} {r.mention}" + (f" · {trava}" if trava else ""))
            opcoes.append(discord.SelectOption(label=textos.CARGOS_NENHUM, value="0", emoji="🚫"))

            e = embed(info["titulo"], "\n".join(linhas))
            if grupo == "idade":
                e.set_footer(text=textos.CARGOS_RODAPE)
            embeds, arquivos = com_banner(grupo, [e])
            try:
                await publicar_ou_editar(
                    self.bot, guild, canal, f"painel_cargos_{grupo}", embeds=embeds,
                    view=PainelCargosView(grupo, opcoes), arquivos=arquivos,
                )
            except discord.HTTPException:
                return False, textos.SETUP_ERRO_PUBLICAR
            publicados += 1
        if not publicados:
            return False, textos.SETUP_SEM_CARGOS
        await self._publicar_bump(guild, canal)

        # Painel antigo (todos os grupos numa mensagem só) sai do canal.
        antigo = await self.bot.banco.get_config_int(guild.id, "msg_painel_cargos")
        if antigo:
            try:
                await (await canal.fetch_message(antigo)).delete()
            except discord.HTTPException:
                pass
            await self.bot.banco.set_config(guild.id, "msg_painel_cargos", "")
        return True, canal.mention

    async def _publicar_bump(self, guild: discord.Guild, canal: discord.TextChannel) -> None:
        """O convite de bump migrou para o canal de pings (cogs/pings.py). Se a mensagem antiga ainda existe aqui, vira um aviso
        apontando para lá e o botão antigo sai; nada novo é publicado no canal de cargos."""
        msg_id = await self.bot.banco.get_config_int(guild.id, "msg_painel_cargos_bump")
        if not msg_id:
            return
        pings = await canal_da_funcao(self.bot, guild, "pings")
        texto = textos.BUMP_MIGRADO.format(canal=pings.mention) if pings else textos.BUMP_MIGRADO_SEM_CANAL
        try:
            msg = await canal.fetch_message(msg_id)
            await msg.edit(embeds=[embed(textos.BUMP_PAINEL_TITULO, texto)], attachments=[], view=None)
        except discord.HTTPException:
            log.info("Mensagem antiga do convite de bump já não existe em %s", guild.id)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Cargos(bot))
