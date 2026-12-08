"""Logs: entradas/saídas, mensagens editadas/apagadas, mudanças de cargo e apelido. Cada tipo vai para o seu canal da categoria de logs (utils.helpers.TIPOS_DE_LOG)."""
from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

import discord
from discord.ext import commands

import config
import textos
from utils.helpers import canal_de_log, embed, enviar_log, truncar
from utils.saida import descobrir

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.logs")


class Logs(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def _canal_de_log(self, guild: discord.Guild, canal_id: int) -> bool:
        """True se o canal é um dos canais de log (evita loops de log sobre log)."""
        cfg = await self.bot.banco.cfg(guild.id)
        return str(canal_id) in (cfg.get("canal_logs_mod"), cfg.get("canal_logs_gerais"))

    async def _log(self, guild: discord.Guild, e: discord.Embed, tipo: str = "diversos") -> None:
        e.timestamp = discord.utils.utcnow()
        await enviar_log(self.bot, guild, "logs_gerais", embed=e, tipo=tipo)

    async def _pode_logar_mensagem(self, guild: discord.Guild, origem: object) -> bool:
        """O log de mensagens é lido por helpers, então NÃO registra mensagem de canal que algum leitor do log não enxerga (staff, admin, dono...).
        Também ignora os próprios canais de log (evita log sobre log). Sem canal de log de mensagens, vale o comportamento de sempre."""
        destino = await canal_de_log(self.bot, guild, "mensagens")
        if destino is None:
            return True
        if getattr(origem, "id", 0) == destino.id or getattr(origem, "category_id", None) == destino.category_id:
            return False
        leitores = [alvo for alvo, ow in destino.overwrites.items() if isinstance(alvo, discord.Role) and not alvo.is_default() and not alvo.managed and ow.view_channel is True]
        return all(origem.permissions_for(r).view_channel for r in leitores)  # type: ignore[attr-defined]

    async def _quem_apagou(self, mensagem: discord.Message) -> str:
        """Quem apagou a mensagem, quando foi outra pessoa (o Discord só registra apagamentos feitos por quem tem poder de moderar). Vazio se não achar."""
        try:
            await asyncio.sleep(1.2)  # o registro de auditoria chega um instante depois do evento
            async for entrada in mensagem.guild.audit_logs(limit=6, action=discord.AuditLogAction.message_delete):  # type: ignore[union-attr]
                recente = (discord.utils.utcnow() - entrada.created_at).total_seconds() < 15
                canal_ok = getattr(entrada.extra, "channel", None) is not None and entrada.extra.channel.id == mensagem.channel.id
                if recente and canal_ok and entrada.target is not None and entrada.target.id == mensagem.author.id and entrada.user is not None:
                    return entrada.user.mention
        except (discord.Forbidden, discord.HTTPException, AttributeError):
            pass
        return ""

    # ------------------------------------------------------------------ membros
    @commands.Cog.listener()
    async def on_member_join(self, membro: discord.Member) -> None:
        criada = int(membro.created_at.timestamp())
        e = embed("📥 Entrou no servidor", f"{membro.mention} (`{membro.id}`)", config.COR_OK)
        e.add_field(name="Conta criada", value=f"<t:{criada}:R>")
        e.set_thumbnail(url=membro.display_avatar.url)
        await self._log(membro.guild, e, "entradas")

    @commands.Cog.listener()
    async def on_member_remove(self, membro: discord.Member) -> None:
        saida = await descobrir(self.bot, membro.guild, membro)
        titulo = {"saiu": "📤 Saiu do servidor", "banido": "🔨 Foi banido(a)"}.get(saida.tipo) or textos.ADEUS_MOTIVOS[saida.tipo][0]
        e = embed(titulo, f"{membro.mention} (`{membro.id}`)", config.COR_AVISO)
        if saida.tipo != "saiu":
            e.add_field(name="Motivo da saída", value=textos.ADEUS_MOTIVOS[saida.tipo][0], inline=False)
            if saida.executor_id:
                e.add_field(name="Por", value=f"<@{saida.executor_id}>")
            if saida.motivo:
                e.add_field(name="Registro de auditoria", value=truncar(saida.motivo, 500), inline=False)
        if membro.joined_at is not None:
            e.add_field(name="Entrou", value=f"<t:{int(membro.joined_at.timestamp())}:R>")
        await self._log(membro.guild, e, "entradas")

    @commands.Cog.listener()
    async def on_member_update(self, antes: discord.Member, depois: discord.Member) -> None:
        adicionados = set(depois.roles) - set(antes.roles)
        removidos = set(antes.roles) - set(depois.roles)
        if adicionados or removidos:
            e = embed("🎭 Cargos alterados", f"{depois.mention} (`{depois.id}`)", config.COR_INFO)
            if adicionados:
                e.add_field(name="Adicionados", value=" ".join(r.mention for r in adicionados), inline=False)
            if removidos:
                e.add_field(name="Removidos", value=" ".join(r.mention for r in removidos), inline=False)
            await self._log(depois.guild, e, "cargos")
        if antes.nick != depois.nick:
            e = embed("✏️ Apelido alterado", f"{depois.mention} (`{depois.id}`)", config.COR_INFO)
            e.add_field(name="Antes", value=antes.nick or "*nenhum*")
            e.add_field(name="Depois", value=depois.nick or "*nenhum*")
            await self._log(depois.guild, e, "cargos")

    # ------------------------------------------------------------------ mensagens
    @commands.Cog.listener()
    async def on_message_edit(self, antes: discord.Message, depois: discord.Message) -> None:
        if antes.guild is None or antes.author.bot or antes.content == depois.content:
            return
        if await self._canal_de_log(antes.guild, antes.channel.id) or not await self._pode_logar_mensagem(antes.guild, antes.channel):
            return
        e = embed("✏️ Mensagem editada", f"{antes.author.mention} em {antes.channel.mention}  [ir]({depois.jump_url})", config.COR_INFO)  # type: ignore[union-attr]
        e.add_field(name="Antes", value=truncar(antes.content, 1000) or "*vazio*", inline=False)
        e.add_field(name="Depois", value=truncar(depois.content, 1000) or "*vazio*", inline=False)
        e.set_footer(text=f"ID do autor: {antes.author.id}")
        await self._log(antes.guild, e, "mensagens")

    @commands.Cog.listener()
    async def on_message_delete(self, mensagem: discord.Message) -> None:
        if mensagem.guild is None or mensagem.author.bot:
            return
        if await self._canal_de_log(mensagem.guild, mensagem.channel.id) or not await self._pode_logar_mensagem(mensagem.guild, mensagem.channel):
            return
        if not mensagem.content and not mensagem.attachments:
            return
        e = embed("🗑️ Mensagem apagada", f"{mensagem.author.mention} em {mensagem.channel.mention}", config.COR_ERRO)  # type: ignore[union-attr]
        if mensagem.content:
            e.add_field(name="Conteúdo", value=truncar(mensagem.content, 1000), inline=False)
        if mensagem.attachments:
            e.add_field(name="Anexos", value=truncar("\n".join(a.filename for a in mensagem.attachments), 500), inline=False)
        quem = await self._quem_apagou(mensagem)
        if quem:
            e.add_field(name="Apagada por", value=quem)
        e.set_footer(text=f"ID do autor: {mensagem.author.id}")
        await self._log(mensagem.guild, e, "mensagens")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Logs(bot))
