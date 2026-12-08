"""Canal de publicações: cole só o LINK do seu vídeo (YouTube, TikTok, Instagram...) e a Kiza baixa o vídeo com o título e compartilha aqui.
Só vale se o vídeo tiver alguma coisa sobre a VULPUS (título, descrição, hashtags, nome do canal ou legenda). Link de vídeo que não fala da
VULPUS é apagado (e deixa de contar para a fidelidade); se o vídeo for bom mas não der para baixar, o link fica. Texto puro e imagens seguem como antes."""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

import config
import textos
from cogs.fidelidade import ids_canais
from utils import publicacao_video as pv
from utils.permissoes import eh_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.publicacao_video")
VAGAS_DOWNLOAD = 2
TEMPO_INFO_S = 60
TEMPO_DOWNLOAD_S = 240
SEGUNDOS_DO_AVISO = 40
VISTOS_MAX = 300


class PublicacaoVideo(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._vagas = asyncio.Semaphore(VAGAS_DOWNLOAD)
        self._vistos: dict[tuple[int, str], int] = {}  # (servidor, link) -> id da mensagem que já o compartilhou (some no reinício)

    # ------------------------------------------------------------------ canais
    async def _canais(self, guild: discord.Guild) -> set[int]:
        banco = self.bot.banco
        cfg = await banco.cfg(guild.id)
        canais = ids_canais(cfg.get("canais_publicacao"))
        canais |= ids_canais(cfg.get("canal_publicacoes") or str(config.CANAL_PUBLICACOES_ID))
        central = int(cfg.get("canal_divulgacao") or config.CANAL_DIVULGACAO_ID)
        canais.discard(central)
        return canais

    def _limite_bytes(self, guild: discord.Guild, mb: int) -> int:
        return max(1024 * 1024, min(int(guild.filesize_limit), mb * 1024 * 1024) - pv.MARGEM_UPLOAD)

    # ------------------------------------------------------------------ mensagem com link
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
            await self._processar(mensagem, url)
        except Exception:  # um link com problema nunca derruba o canal
            log.exception("Falha ao tratar o link de publicação %s", url)

    async def _reagir(self, mensagem: discord.Message, emoji: str, tirar: Optional[str] = None) -> None:
        try:
            if tirar and self.bot.user:
                await mensagem.remove_reaction(tirar, self.bot.user)
            await mensagem.add_reaction(emoji)
        except discord.HTTPException:
            pass

    async def _recusar(self, mensagem: discord.Message, motivo: str) -> None:
        """Apaga o link (isso também tira o ponto da fidelidade) e explica no canal por uns segundos."""
        try:
            await mensagem.channel.send(
                textos.PUBVID_RECUSADO.format(quem=mensagem.author.mention, motivo=motivo),
                delete_after=SEGUNDOS_DO_AVISO, allowed_mentions=discord.AllowedMentions(users=[mensagem.author]),
            )
        except discord.HTTPException:
            log.warning("Não consegui explicar a recusa do link", exc_info=True)
        try:
            await mensagem.delete()
        except discord.HTTPException:
            log.warning("Não consegui apagar o link recusado de %s", mensagem.author.id, exc_info=True)

    async def _processar(self, mensagem: discord.Message, url: str) -> None:
        guild, banco = mensagem.guild, self.bot.banco
        assert guild is not None
        chave = (guild.id, url.split("?")[0].rstrip("/").lower())
        if chave in self._vistos:
            await self._recusar(mensagem, textos.PUBVID_REPETIDO)
            return
        await self._reagir(mensagem, "⏳")
        max_min = await banco.ajuste(guild.id, "publicacoes_video_min")
        mb = await banco.ajuste(guild.id, "publicacoes_video_mb")
        try:
            info = await asyncio.wait_for(asyncio.to_thread(pv.ler_info, url), TEMPO_INFO_S)
        except Exception:
            log.info("Não consegui ler o link %s", url, exc_info=True)
            await self._reagir(mensagem, "⚠️", tirar="⏳")
            await self._aviso(mensagem, textos.PUBVID_SEM_LEITURA)
            return
        if info.duracao_s and info.duracao_s > max_min * 60:
            await self._recusar(mensagem, textos.PUBVID_LONGO.format(minutos=max_min))
            return
        achou = pv.cita_vulpus(*info.textos())
        if not achou and info.legendas:
            legenda = await asyncio.to_thread(pv.ler_legenda, info)
            achou = pv.cita_vulpus(legenda)
        if not achou:
            await self._recusar(mensagem, textos.PUBVID_SEM_VULPUS)
            return
        limite = self._limite_bytes(guild, mb)
        try:
            async with self._vagas:
                with pv.pasta_temporaria() as tmp:
                    arquivo = await asyncio.wait_for(asyncio.to_thread(pv.baixar, url, Path(tmp), limite), TEMPO_DOWNLOAD_S)
                    legenda_msg = textos.PUBVID_LEGENDA.format(titulo=info.titulo[:200] or "Vídeo", quem=mensagem.author.mention, autor=info.autor[:60] or "?", url=url)
                    anexo = discord.File(arquivo, filename=pv.nome_de_arquivo(info.titulo, arquivo.suffix or ".mp4"))
                    try:
                        await mensagem.channel.send(legenda_msg, file=anexo, allowed_mentions=discord.AllowedMentions.none())
                    finally:
                        anexo.close()
        except Exception:
            log.info("Não consegui baixar/compartilhar %s", url, exc_info=True)
            await self._reagir(mensagem, "🔗", tirar="⏳")
            await self._aviso(mensagem, textos.PUBVID_SEM_DOWNLOAD)
            return
        self._vistos[chave] = mensagem.id
        while len(self._vistos) > VISTOS_MAX:
            self._vistos.pop(next(iter(self._vistos)))
        await self._reagir(mensagem, "✅", tirar="⏳")
        try:  # o vídeo agora está no canal: tira a prévia do link para não aparecer duas vezes (o ponto da fidelidade continua na mensagem do link)
            await mensagem.edit(suppress=True)
        except discord.HTTPException:
            pass

    async def _aviso(self, mensagem: discord.Message, texto: str) -> None:
        try:
            await mensagem.reply(texto, delete_after=SEGUNDOS_DO_AVISO, mention_author=False)
        except discord.HTTPException:
            pass


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PublicacaoVideo(bot))
