"""Boas-vindas (marcando o Porteiro), adeus, autorole (Visitante), marcação na verificação, regras e verificação."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands, tasks

import config
import textos
from utils.saida import descobrir
from utils.helpers import canal_da_funcao, com_banner, marcar_ping, embed, enviar_log, pode_gerenciar_cargo, publicar_ou_editar, responder
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.entrada")


class VerificacaoView(BaseView):
    """Botão persistente 'Li e aceito'."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label=textos.VERIFICACAO_BOTAO, emoji="🦊", style=discord.ButtonStyle.success, custom_id="kiza:verificar"
    )
    async def aceitar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not isinstance(membro, discord.Member):
            return
        banco = interaction.client.banco  # type: ignore[attr-defined]

        id_membro = await banco.get_config_int(guild.id, "cargo_membro")
        cargo_membro = guild.get_role(id_membro) if id_membro else None
        if cargo_membro is None:
            await responder(interaction, textos.VERIFICACAO_SEM_CARGO)
            return
        if cargo_membro in membro.roles:
            await responder(interaction, textos.VERIFICACAO_JA)
            return

        id_visitante = await banco.get_config_int(guild.id, "cargo_visitante")
        cargo_visitante = guild.get_role(id_visitante) if id_visitante else None
        try:
            await membro.add_roles(cargo_membro, reason="Kiza: aceitou as regras")
            if cargo_visitante is not None and cargo_visitante in membro.roles:
                await membro.remove_roles(cargo_visitante, reason="Kiza: aceitou as regras")
        except discord.Forbidden:
            await responder(interaction, textos.VERIFICACAO_ERRO_PERM)
            return

        await responder(interaction, textos.VERIFICACAO_OK)
        e = embed("✅ Verificação concluída", f"{membro.mention} aceitou as regras.", config.COR_OK)
        await enviar_log(interaction.client, guild, "logs_gerais", embed=e, tipo="entradas")  # type: ignore[arg-type]


class Entrada(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.tirar_novatos.start()

    async def cog_unload(self) -> None:
        self.tirar_novatos.cancel()

    def views_persistentes(self) -> list[discord.ui.View]:
        return [VerificacaoView()]

    async def _canal(self, guild: discord.Guild, chave: str) -> Optional[discord.TextChannel]:
        canal_id = await self.bot.banco.get_config_int(guild.id, f"canal_{chave}")
        canal = guild.get_channel(canal_id) if canal_id else None
        return canal if isinstance(canal, discord.TextChannel) else None

    # ------------------------------------------------------------------ eventos
    @commands.Cog.listener()
    async def on_member_join(self, membro: discord.Member) -> None:
        if membro.bot:
            return
        guild, banco = membro.guild, self.bot.banco
        if await banco.get_config(guild.id, "raid_ativo") == "1":
            return  # o módulo de automod barra a entrada

        # autorole Visitante
        id_visitante = await banco.get_config_int(guild.id, "cargo_visitante")
        cargo = guild.get_role(id_visitante) if id_visitante else None
        if cargo is not None:
            if pode_gerenciar_cargo(guild, cargo):
                try:
                    await membro.add_roles(cargo, reason="Kiza: autorole")
                except discord.HTTPException:
                    log.warning("Falha ao dar o cargo Visitante a %s", membro.id, exc_info=True)
            else:
                log.warning("Não consigo gerenciar o cargo Visitante em %s (hierarquia)", guild.id)

        await self._dar_novato(membro)

        # boas-vindas primeiro: com muita gente entrando, a marcação da verificação não atrasa o aviso ao Porteiro
        await self._boas_vindas(membro)
        await self._ping_verificacao(membro)
        await self._dm_boas_vindas(membro)

    async def _cargo_novato(self, guild: discord.Guild) -> Optional[discord.Role]:
        id_novato = await self.bot.banco.get_config_int(guild.id, "cargo_novato")
        cargo = guild.get_role(id_novato) if id_novato else None
        if cargo is None or not pode_gerenciar_cargo(guild, cargo):
            return None
        return cargo

    async def _dar_novato(self, membro: discord.Member) -> None:
        """Cargo Novato por alguns dias (ajuste novato_dias; 0 desliga): a equipe e a galera reconhecem quem acabou de chegar."""
        if await self.bot.banco.ajuste(membro.guild.id, "novato_dias") <= 0:
            return
        cargo = await self._cargo_novato(membro.guild)
        if cargo is None:
            return
        try:
            await membro.add_roles(cargo, reason="Kiza: novato")
        except discord.HTTPException:
            log.warning("Falha ao dar o cargo Novato a %s", membro.id, exc_info=True)

    @tasks.loop(minutes=30)
    async def tirar_novatos(self) -> None:
        """Tira o cargo Novato de quem já passou do prazo (a cada 30 min, devagar para não bater no limite do Discord)."""
        try:
            for guild in self.bot.guilds:
                dias = await self.bot.banco.ajuste(guild.id, "novato_dias")
                cargo = await self._cargo_novato(guild)
                if cargo is None:
                    continue
                limite = discord.utils.utcnow() - timedelta(days=max(dias, 0))
                for membro in list(cargo.members)[:200]:
                    if dias > 0 and membro.joined_at is not None and membro.joined_at > limite:
                        continue
                    try:
                        await membro.remove_roles(cargo, reason="Kiza: acabou o prazo de novato")
                    except discord.HTTPException:
                        log.warning("Falha ao tirar o cargo Novato de %s", membro.id, exc_info=True)
                    await asyncio.sleep(1.5)
        except Exception:
            log.exception("Erro ao tirar o cargo Novato")

    @tirar_novatos.before_loop
    async def _antes_de_tirar_novatos(self) -> None:
        await self.bot.wait_until_ready()

    async def celebrar_vinculo(self, guild: discord.Guild, membro: discord.Member, nome_mc: str) -> None:
        """Primeira vez que a pessoa vincula a conta do jogo: avisa no canal de boas-vindas e deixa a reação 🦊 para a galera."""
        banco = self.bot.banco
        chave = f"festa_vinculo_{membro.id}"
        if await banco.get_config(guild.id, chave):
            return  # só a primeira vez (desvincular e vincular de novo não repete a festa)
        canal = await self._canal(guild, "boas_vindas")
        if canal is None:
            return
        await banco.set_config(guild.id, chave, "1")
        e = embed(textos.VINCULO_FESTA_TITULO, textos.VINCULO_FESTA_DESC.format(mencao=membro.mention, nome=discord.utils.escape_markdown(nome_mc)))
        e.set_thumbnail(url=membro.display_avatar.url)
        e.set_footer(text=textos.VINCULO_FESTA_RODAPE)
        try:
            msg = await canal.send(embed=e, allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[membro]))
            await msg.add_reaction("🦊")
        except discord.HTTPException:
            log.warning("Falha ao celebrar o vínculo de %s", membro.id, exc_info=True)

    async def _boas_vindas(self, membro: discord.Member) -> None:
        """Marca o novato e o Porteiro, para a equipe receber quem chegou."""
        guild, banco = membro.guild, self.bot.banco
        canal = await self._canal(guild, "boas_vindas")
        if canal is None:
            return
        id_porteiro = await banco.get_config_int(guild.id, "cargo_porteiro")
        porteiro = guild.get_role(id_porteiro) if id_porteiro else None
        id_regras = await banco.get_config_int(guild.id, "canal_regras")
        canal_regras = f"<#{id_regras}>" if id_regras else textos.BOAS_VINDAS_CANAL_REGRAS_PADRAO
        e = embed(
            textos.BOAS_VINDAS_TITULO,
            textos.BOAS_VINDAS_DESC.format(mencao=membro.mention, servidor=guild.name, canal_regras=canal_regras),
        )
        e.set_thumbnail(url=membro.display_avatar.url)
        e.set_footer(text=textos.BOAS_VINDAS_RODAPE.format(n=guild.member_count or "?"))
        embeds, arquivos = com_banner("boas_vindas", [e])
        ping, _ = await marcar_ping(self.bot, guild, "boas_vindas")  # só quem ligou o ping de gente nova
        texto = (
            textos.BOAS_VINDAS_PORTEIRO.format(mencao=membro.mention, porteiro=porteiro.mention) if porteiro else membro.mention
        )
        if ping:
            texto += f" || {ping.mention} ||"
        cargos = [c for c in (porteiro, ping) if c]
        try:
            await canal.send(
                content=texto,
                embeds=embeds,
                files=arquivos,
                allowed_mentions=discord.AllowedMentions(users=[membro], roles=cargos or False, everyone=False),
            )
        except discord.HTTPException:
            log.warning("Falha ao enviar boas-vindas em %s", guild.id, exc_info=True)

    async def _dm_boas_vindas(self, membro: discord.Member) -> None:
        """DM com o passo a passo para entrar no servidor de Minecraft. Cargo marcado aparece como 'desconhecido' em DM, então
        o nome do ping vai em texto e os canais vão em botões de link. DM fechada é normal: só registra e segue."""
        guild, banco = membro.guild, self.bot.banco
        if await banco.ajuste(guild.id, "dm_boas_vindas") != 1:
            return
        chave = f"dm_boas_vindas_{membro.id}"
        if await banco.get_config(guild.id, chave):
            return  # quem sai e volta não recebe de novo
        await banco.set_config(guild.id, chave, "1")
        _, ip, porta = config.MC_SERVIDORES[0] if config.MC_SERVIDORES else ("", "", "")
        e = embed(textos.DM_BEM_VINDO_TITULO, textos.DM_BEM_VINDO_DESC.format(nome=membro.display_name))
        for nome, valor in textos.DM_BEM_VINDO_CAMPOS:
            e.add_field(name=nome, value=valor.format(ip=ip, porta=porta), inline=False)
        e.set_footer(text=textos.DM_BEM_VINDO_RODAPE)
        view = discord.ui.View()
        if config.MC_SERVIDORES:
            from cogs_minecraft.embeds import botoes_ip

            for texto, url in botoes_ip()[:1]:
                view.add_item(discord.ui.Button(label=textos.DM_BOTAO_ABRIR, url=url, emoji="🦊"))
        canal_pings = await canal_da_funcao(self.bot, guild, "pings")
        if canal_pings:
            view.add_item(discord.ui.Button(label=textos.DM_BOTAO_PINGS, url=canal_pings.jump_url, emoji="🔔"))
        id_login = await banco.get_config_int(guild.id, "canal_mc_login") or config.MC_CANAIS_PADRAO.get("mc_login")
        if id_login:
            view.add_item(discord.ui.Button(label=textos.DM_BOTAO_LOGIN, url=f"https://discord.com/channels/{guild.id}/{id_login}", emoji="✅"))
        try:
            await membro.send(embed=e, view=view if view.children else None)
        except discord.HTTPException:
            log.info("DM de boas-vindas não entregue a %s (DMs fechadas)", membro.id)

    async def _ping_verificacao(self, membro: discord.Member) -> None:
        """Marca o novato no canal de verificação e apaga logo depois: a notificação fica e mostra o caminho."""
        if await self.bot.banco.ajuste(membro.guild.id, "ping_verificacao") != 1:
            return
        canal = await self._canal(membro.guild, "verificacao")
        if canal is None:
            return
        try:
            await canal.send(
                membro.mention,
                delete_after=config.PING_VERIFICACAO_SEG,
                allowed_mentions=discord.AllowedMentions(users=[membro]),
            )
        except discord.HTTPException:
            log.warning("Falha ao marcar %s no canal de verificação", membro.id, exc_info=True)

    @commands.Cog.listener()
    async def on_member_remove(self, membro: discord.Member) -> None:
        if membro.bot:
            return
        canal = await self._canal(membro.guild, "adeus")
        if canal is None:
            return
        saida = await descobrir(self.bot, membro.guild, membro)  # por que saiu: sozinho, expulso, banido, raid, canal-isca...
        titulo, texto, cor = textos.ADEUS_MOTIVOS.get(saida.tipo, textos.ADEUS_MOTIVOS["saiu"])
        e = embed(titulo, texto.format(nome=membro.display_name), cor)
        e.set_thumbnail(url=membro.display_avatar.url)
        try:
            await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Falha ao enviar adeus em %s", membro.guild.id, exc_info=True)

    # ------------------------------------------------------------------ publicação (usada pelo /setup)
    async def publicar_regras(self, guild: discord.Guild) -> tuple[bool, str]:
        canal = await self._canal(guild, "regras")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        e = embed(textos.REGRAS_TITULO, textos.REGRAS_INTRO)
        for titulo, texto in textos.REGRAS:
            e.add_field(name=titulo, value=texto, inline=False)
        e.set_footer(text=textos.REGRAS_RODAPE)
        embeds, arquivos = com_banner("regras", [e])
        try:
            await publicar_ou_editar(self.bot, guild, canal, "regras", embeds=embeds, arquivos=arquivos)
        except discord.HTTPException:
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    async def publicar_verificacao(self, guild: discord.Guild) -> tuple[bool, str]:
        canal = await self._canal(guild, "verificacao")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        e = embed(textos.VERIFICACAO_TITULO, textos.VERIFICACAO_DESC)
        embeds, arquivos = com_banner("verificacao", [e])
        try:
            await publicar_ou_editar(
                self.bot, guild, canal, "verificacao", embeds=embeds, view=VerificacaoView(), arquivos=arquivos
            )
        except discord.HTTPException:
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    async def publicar_aviso_status(self, guild: discord.Guild) -> tuple[bool, str]:
        """Publica um embed fixo e editável de 'em construção' (ex.: status de um addon futuro)."""
        canal = await self._canal(guild, "aviso_status")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        e = embed(textos.AVISO_STATUS_TITULO, textos.AVISO_STATUS_DESC, config.COR_AVISO)
        try:
            await publicar_ou_editar(self.bot, guild, canal, "aviso_status", embeds=[e])
        except discord.HTTPException:
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Entrada(bot))
