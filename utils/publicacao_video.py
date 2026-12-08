"""Canal de publicações: a pessoa posta o vídeo onde quiser (YouTube, TikTok, Instagram...) e cola só o LINK. A Kiza baixa o vídeo com o título e
compartilha no canal, mas só se o vídeo tiver alguma coisa sobre a VULPUS (título, descrição, hashtags, nome do canal ou legenda).
Aqui ficam as partes sem Discord (achar o link, conferir o texto, baixar com o yt-dlp); o cog está em cogs/publicacao_video.py."""
from __future__ import annotations

import logging
import os
import re
import tempfile
import unicodedata
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

log = logging.getLogger("kiza.publicacao_video")

RE_URL = re.compile(r"https?://[^\s<>()\[\]]+", re.IGNORECASE)
# Só sites de vídeo conhecidos: nunca baixa de endereço qualquer (evita o bot ser usado para acessar rede interna ou site estranho).
DOMINIOS = (
    "youtube.com", "youtu.be", "tiktok.com", "instagram.com", "x.com", "twitter.com", "facebook.com", "fb.watch", "twitch.tv", "kick.com",
    "reddit.com", "streamable.com", "medal.tv", "vimeo.com", "dailymotion.com", "bsky.app",
)
PALAVRA = "vulpus"
LIMITE_LEGENDA_BYTES = 400_000
MARGEM_UPLOAD = 512 * 1024


def sem_acento_minusculo(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn").lower()


def dominio_aceito(host: str) -> bool:
    host = (host or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in DOMINIOS)


def achar_link(texto: str) -> Optional[str]:
    """O primeiro link de site de vídeo aceito no texto (sem pontuação colada no fim), ou None."""
    for achado in RE_URL.findall(texto or ""):
        url = achado.rstrip(".,;:!?'\"*_~|")
        try:
            partes = urlparse(url)
        except ValueError:
            continue
        if partes.scheme in ("http", "https") and partes.hostname and dominio_aceito(partes.hostname):
            return url
    return None


def cita_vulpus(*textos: Optional[str]) -> bool:
    """Algum dos textos fala da VULPUS (maiúscula, hashtag, @ ou colado em outra palavra, como #vulpusmc)."""
    return any(PALAVRA in sem_acento_minusculo(t or "") for t in textos)


def texto_da_legenda(vtt: str) -> str:
    """Tira os tempos e as marcas de um arquivo de legenda (vtt/srt) e deixa só a fala."""
    linhas = []
    for linha in (vtt or "").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith(("WEBVTT", "NOTE", "Kind:", "Language:")) or "-->" in linha or linha.isdigit():
            continue
        linhas.append(re.sub(r"<[^>]+>", "", linha))
    return " ".join(linhas)


@dataclass
class InfoVideo:
    url: str
    titulo: str
    descricao: str = ""
    autor: str = ""
    duracao_s: int = 0
    tags: list[str] = field(default_factory=list)
    legendas: dict[str, Any] = field(default_factory=dict)

    def textos(self) -> list[str]:
        return [self.titulo, self.descricao, self.autor, " ".join(self.tags)]


def _arquivo_de_cookies() -> Optional[str]:
    """Cookies do navegador (formato Netscape) para sites que barram servidor, como o YouTube ("confirme que não é um robô").
    `YTDLP_COOKIES_FILE` = caminho do arquivo, ou `YTDLP_COOKIES` = o conteúdo (vira um arquivo temporário). Sem nenhum, não usa cookie."""
    caminho = os.environ.get("YTDLP_COOKIES_FILE", "").strip()
    if caminho and Path(caminho).is_file():
        return caminho
    conteudo = os.environ.get("YTDLP_COOKIES", "").strip()
    if not conteudo:
        return None
    destino = Path(tempfile.gettempdir()) / "kiza_ytdlp_cookies.txt"
    destino.write_text(conteudo.replace("\\n", "\n") + "\n", encoding="utf-8")
    return str(destino)


def _opcoes_base() -> dict[str, Any]:
    opcoes: dict[str, Any] = {"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 20, "retries": 2, "extractor_retries": 1}
    cookies = _arquivo_de_cookies()
    if cookies:
        opcoes["cookiefile"] = cookies
    return opcoes


def ler_info(url: str) -> InfoVideo:
    """Só lê os dados do vídeo (título, descrição, hashtags), sem baixar. Bloqueante: chamar em thread."""
    import yt_dlp  # só aqui: o bot sobe mesmo sem a biblioteca

    with yt_dlp.YoutubeDL({**_opcoes_base(), "skip_download": True}) as ydl:
        d = ydl.extract_info(url, download=False)
    if d is None:
        raise ValueError("sem dados")
    if d.get("entries"):  # lista: usa o primeiro
        d = next((e for e in d["entries"] if e), d)
    legendas: dict[str, Any] = {}
    for fonte in ("subtitles", "automatic_captions"):
        for lingua, formatos in (d.get(fonte) or {}).items():
            if lingua.split("-")[0] in ("pt", "en") and lingua not in legendas:
                legendas[lingua] = formatos
    return InfoVideo(
        url=url,
        titulo=str(d.get("title") or d.get("fulltitle") or "").strip(),
        descricao=str(d.get("description") or "")[:4000],
        autor=str(d.get("uploader") or d.get("channel") or "").strip(),
        duracao_s=int(d.get("duration") or 0),
        tags=[str(t) for t in (d.get("tags") or [])][:60],
        legendas=legendas,
    )


def ler_legenda(info: InfoVideo) -> str:
    """Texto da fala do vídeo, quando o site oferece legenda (YouTube costuma ter). Bloqueante; qualquer falha devolve vazio."""
    for formatos in info.legendas.values():
        for f in formatos or []:
            if f.get("ext") in ("vtt", "srt") and f.get("url"):
                try:
                    pedido = urllib.request.Request(f["url"], headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(pedido, timeout=20) as r:
                        return texto_da_legenda(r.read(LIMITE_LEGENDA_BYTES).decode("utf-8", "ignore"))
                except Exception:
                    log.info("Não consegui ler a legenda de %s", info.url, exc_info=True)
    return ""


def baixar(url: str, pasta: Path, limite_bytes: int) -> Path:
    """Baixa o vídeo (mp4 quando dá) para `pasta`, sem passar de `limite_bytes`. Bloqueante: chamar em thread. Levanta erro se não couber."""
    import yt_dlp

    lim = int(limite_bytes)
    opcoes = {
        **_opcoes_base(),
        "format": f"best[ext=mp4][filesize<{lim}]/best[ext=mp4][filesize_approx<{lim}]/best[filesize<{lim}]/best[height<=720]/best",
        "outtmpl": str(pasta / "video.%(ext)s"),
        "max_filesize": lim,
        "merge_output_format": "mp4",
    }
    with yt_dlp.YoutubeDL(opcoes) as ydl:
        ydl.download([url])
    arquivos = sorted(p for p in pasta.iterdir() if p.is_file() and p.stat().st_size > 0 and p.suffix not in (".part", ".ytdl"))
    if not arquivos:
        raise FileNotFoundError("nada baixado")
    melhor = arquivos[0]
    if melhor.stat().st_size > lim:
        raise ValueError("arquivo maior que o limite")
    return melhor


def pasta_temporaria() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix="kiza_pub_", ignore_cleanup_errors=True)


def nome_de_arquivo(titulo: str, ext: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", sem_acento_minusculo(titulo)).strip("._")[:60] or "video"
    return f"{base}{ext}"
