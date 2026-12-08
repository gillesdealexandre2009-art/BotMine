"""Canal de publicações: cole só o LINK do seu vídeo (YouTube, TikTok, Instagram...) e a Kiza baixa o vídeo com o título e compartilha aqui.
Só vale se o vídeo tiver alguma coisa sobre a VULPUS (título, descrição, hashtags, nome do canal ou legenda). Aprovado, a pessoa ganha o cargo
de Criador (degradê) e o da plataforma (utils/criadores.py). Link de vídeo que não fala da VULPUS é apagado (e deixa de contar para a fidelidade);
se o vídeo for bom mas não der para baixar, o link fica. Texto puro e imagens seguem como antes. O link também pode vir pelo botão do painel."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Optional, Protocol

import discord
from discord.ext import commands

import config
import textos
from cogs.fidelidade import ids_canais
from utils import criadores as cr
from utils import publicacao_video as pv
from utils.permissoes import eh_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.publicacao_video")
VAGAS_DOWNLOAD = 2
TEMPO_INFO_S = 60
TEMPO_DOWNLOAD_S = 240
SEGUNDOS_DO_AVISO = 40


# ------------------------------------------------------------------ por onde a Kiza responde (mensagem no canal ou botão do painel)
class Saida(Protocol):
    async def reagir(self, emoji: str, tirar: Optional[str] = None) -> None: ...
    async def recusar(self, motivo: str) -> None: ...
    async def avisar(self, texto: str) -> None: ...
    async def concluir(self) -> None: ...


class SaidaMensagem:
    def __init__(self, bot: "Kiza", mensagem: discord.Message) -> None:
        self.bot, self.m = bot, mensagem

    async def reagir(self, emoji: str, tirar: Optional[str] = None) -> None:
        try:
            if tirar and self.bot.user:
                await self.m.remove_reaction(tirar, self.bot.user)
            await self.m.add_reaction(emoji)
        except discord.HTTPException:
            pass

    async def recusar(self, motivo: str) -> None:
        """Apaga o link (isso também tira o ponto da fidelidade) e explica no canal por uns segundos."""
        try:
            await self.m.channel.send(
                textos.PUBVID_RECUSADO.format(quem=self.m.author.mention, motivo=motivo),
                delete_after=SEGUNDOS_DO_AVISO, allowed_mentions=discord.AllowedMentions(users=[self.m.author]),
            )
        except discord.HTTPException:
            log.warning("Não consegui explicar a recusa do link", exc_info=True)
        try:
            await self.m.delete()
        except discord.HTTPException:
            log.warning("Não consegui apagar o link recusado de %s", self.m.author.id, exc_info=True)

    async def avisar(self, texto: str) -> None:
        try:
            await self.m.reply(texto, delete_after=SEGUNDOS_DO_AVISO, mention_author=False)
        except discord.HTTPException:
            pass

    async def concluir(self) -> None:
        try:  # o vídeo agora está no canal: tira a prévia do link para não aparecer duas vezes (o ponto da fidelidade continua na mensagem do link)
            await self.m.edit(suppress=True)
        except discord.HTTPException:
            pass


class SaidaBotao:
    """Link enviado pelo botão do painel: só a própria pessoa vê as respostas (ninguém postou mensagem)."""

    def __init__(self, interaction: discord.Interaction) -> None:
        self.i = interaction

    async def reagir(self, emoji: str, tirar: Optional[str] = None) -> None:
        return None

    async def recusar(self, motivo: str) -> None:
        await self.avisar(textos.PUBVID_RECUSADO_PRIVADO.format(motivo=motivo))

    async def avisar(self, texto: str) -> None:
        try:
            await self.i.followup.send(texto, ephemeral=True)
        except discord.HTTPException:
            pass

    async def concluir(self) -> None:
        await self.avisar(textos.PUBVID_ENVIADO)


class LinkModal(discord.ui.Modal):
    def __init__(self, cog: "PublicacaoVideo") -> None:
        super().__init__(title=textos.PUBVID_MODAL_TITULO, timeout=300)
        self.cog = cog
        self.link = discord.ui.TextInput(label=textos.PUBVID_MODAL_LABEL, placeholder="https://www.tiktok.com/@voce/video/...", max_length=300)
        self.add_item(self.link)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.enviar_pelo_botao(interaction, str(self.link.value))


class PublicacaoVideo(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._vagas = asyncio.Semaphore(VAGAS_DOWNLOAD)

    # ------------------------------------------------------------------ canais
    async def _canais(self, guild: discord.Guild) -> set[int]:
        """Os canais de publicação (fidelidade) e o da Central de Divulgação: no servidor da VULPUS os dois são o #publicações."""
        cfg = await self.bot.banco.cfg(guild.id)
        canais = ids_canais(cfg.get("canais_publicacao"))
        canais |= ids_canais(cfg.get("canal_publicacoes") or str(config.CANAL_PUBLICACOES_ID))
        canais |= ids_canais(cfg.get("canal_divulgacao") or str(config.CANAL_DIVULGACAO_ID))
        return canais

    def _limite_bytes(self, guild: discord.Guild, mb: int) -> int:
        return max(1024 * 1024, min(int(guild.filesize_limit), mb * 1024 * 1024) - pv.MARGEM_UPLOAD)

    # ------------------------------------------------------------------ mensagem com link no canal
    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.guild is None or mensagem.author.bot or not isinstance(mensagem.author, discord.Member):
            return
        if mensagem.type not in (discord.MessageType.default, discord.MessageType.reply):
            return
        url = pv.achar_link(mensagem.content)
        if url is None:
            return
        try:
            if mensagem.channel.id not in await self._canais(mensagem.guild):
                return
            if await self.bot.banco.ajuste(mensagem.guild.id, "publicacoes_video") != 1:
                return
            if not await eh_membro(self.bot, mensagem.author):
                return
            await self.processar(mensagem.guild, mensagem.channel, mensagem.author, url, SaidaMensagem(self.bot, mensagem))
        except Exception:  # um link com problema nunca derruba o canal
            log.exception("Falha ao tratar o link de publicação %s", url)

    # ------------------------------------------------------------------ link pelo botão do painel
    async def enviar_pelo_botao(self, interaction: discord.Interaction, texto: str) -> None:
        guild, autor = interaction.guild, interaction.user
        if guild is None or not isinstance(autor, discord.Member) or not isinstance(interaction.channel, discord.abc.Messageable):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        url = pv.achar_link(texto)
        if url is None:
            await interaction.followup.send(textos.PUBVID_LINK_INVALIDO, ephemeral=True)
            return
        if await self.bot.banco.ajuste(guild.id, "publicacoes_video") != 1:
            await interaction.followup.send(textos.PUBVID_DESLIGADO, ephemeral=True)
            return
        if not await eh_membro(self.bot, autor):
            await interaction.followup.send(textos.PUBVID_SO_MEMBRO, ephemeral=True)
            return
        try:
            await self.processar(guild, interaction.channel, autor, url, SaidaBotao(interaction))
        except Exception:
            log.exception("Falha ao tratar o link do botão %s", url)
            await interaction.followup.send(textos.PUBVID_SEM_LEITURA, ephemeral=True)

    # ------------------------------------------------------------------ o fluxo
    async def processar(self, guild: discord.Guild, canal: discord.abc.Messageable, autor: discord.Member, url: str, saida: Saida) -> None:
        banco = self.bot.banco
        chave = cr.chave_do_link(url)
        if await banco.criador_video_existe(guild.id, chave):
            await saida.recusar(textos.PUBVID_REPETIDO)
            return
        await saida.reagir("⏳")
        max_min = await banco.ajuste(guild.id, "publicacoes_video_min")
        mb = await banco.ajuste(guild.id, "publicacoes_video_mb")
        try:
            info = await asyncio.wait_for(asyncio.to_thread(pv.ler_info, url), TEMPO_INFO_S)
        except Exception:
            log.info("Não consegui ler o link %s", url, exc_info=True)
            await saida.reagir("⚠️", tirar="⏳")
            await saida.avisar(textos.PUBVID_SEM_LEITURA)
            return
        if info.duracao_s and info.duracao_s > max_min * 60:
            await saida.recusar(textos.PUBVID_LONGO.format(minutos=max_min))
            return
        achou = pv.cita_vulpus(*info.textos())
        if not achou and info.legendas:
            achou = pv.cita_vulpus(await asyncio.to_thread(pv.ler_legenda, info))
        if not achou:
            await saida.recusar(textos.PUBVID_SEM_VULPUS)
            return

        # aprovado: registra (nunca duas vezes) e dá os cargos de criador
        plataforma = cr.plataforma_do_link(url)
        if not await banco.criador_registrar(guild.id, autor.id, plataforma, chave, url, info.titulo, False):
            await saida.recusar(textos.PUBVID_REPETIDO)
            return
        ganhos: list[discord.Role] = []
        try:
            ganhos = await cr.conceder(self.bot, autor, await banco.criador_plataformas(guild.id, autor.id))
        except Exception:
            log.exception("Não consegui dar os cargos de criador a %s", autor.id)
        linha_cargos = textos.PUBVID_CARGOS.format(cargos=" ".join(r.mention for r in ganhos)) if ganhos else ""

        limite = self._limite_bytes(guild, mb)
        try:
            async with self._vagas:
                with pv.pasta_temporaria() as tmp:
                    arquivo = await asyncio.wait_for(asyncio.to_thread(pv.baixar, url, Path(tmp), limite), TEMPO_DOWNLOAD_S)
                    legenda = textos.PUBVID_LEGENDA.format(titulo=info.titulo[:200] or "Vídeo", quem=autor.mention, autor=info.autor[:60] or "?", url=url)
                    anexo = discord.File(arquivo, filename=pv.nome_de_arquivo(info.titulo, arquivo.suffix or ".mp4"))
                    try:
                        await canal.send(legenda + ("\n" + linha_cargos if linha_cargos else ""), file=anexo, allowed_mentions=discord.AllowedMentions.none())
                    finally:
                        anexo.close()
        except Exception:
            log.info("Não consegui baixar/compartilhar %s", url, exc_info=True)
            await saida.reagir("🔗", tirar="⏳")
            await saida.avisar(textos.PUBVID_SEM_DOWNLOAD + ("\n" + linha_cargos if linha_cargos else ""))
            return
        await banco.criador_baixado(guild.id, chave)
        await saida.reagir("✅", tirar="⏳")
        await saida.concluir()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PublicacaoVideo(bot))
