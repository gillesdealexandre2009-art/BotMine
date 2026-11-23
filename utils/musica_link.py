"""Música por link (YouTube e Spotify): a pessoa cola o link e a página já pega o título, o artista e a capa.

Regras de segurança (nada que vem do navegador é confiável):
 * o link é interpretado do ZERO aqui (só https/http, sem usuário/senha, só os hosts conhecidos); o id da música é RECALCULADO a partir do link, nunca lido do pedido;
 * o servidor só consulta o oEmbed público dos dois serviços (endereços FIXOS montados aqui) e só baixa capa de CDN conhecida; sem seguir redirecionamentos;
 * o texto vindo de fora é limpo (sem caracteres de controle, tamanho limitado) e a capa é reaberta e regravada como imagem pela mesma rotina das mídias.
Funções puras; a rede entra por uma função `buscar` injetada (em produção, `aiohttp`; nos testes, uma falsa).
"""
from __future__ import annotations

import json
import re
from typing import Any, Awaitable, Callable, Optional
from urllib.parse import parse_qs, quote, urlparse

HOSTS_YOUTUBE = frozenset({"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"})
HOST_SPOTIFY = "open.spotify.com"
TIPOS_SPOTIFY = ("track", "album", "playlist", "episode")
_ID_YT = re.compile(r"^[A-Za-z0-9_-]{11}$")
_ID_SP = re.compile(r"^[A-Za-z0-9]{22}$")
_CONTROLE = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]")
HOSTS_CAPA = frozenset({"i.ytimg.com", "img.youtube.com", "i.scdn.co", "mosaic.scdn.co"})
SUFIXOS_CAPA = (".spotifycdn.com", ".scdn.co")
LIMITE_OEMBED = 64 * 1024
LIMITE_CAPA = 2 * 1024 * 1024

# (url, limite de bytes) -> (tipo de conteúdo, bytes) ou None se falhar/não for 200
Buscar = Callable[[str, int], Awaitable[Optional[tuple[str, bytes]]]]


def identificar(url: Any) -> Optional[dict[str, str]]:
    """{"fonte", "ext_id", "ext_tipo", "url"} (url canônica) para um link do YouTube ou do Spotify; None para qualquer outra coisa."""
    if not isinstance(url, str) or not url.strip() or len(url) > 300:
        return None
    try:
        u = urlparse(url.strip())
        host = (u.hostname or "").lower()
        porta = u.port
    except ValueError:
        return None
    if u.scheme not in ("http", "https") or u.username or u.password or porta not in (None, 80, 443):
        return None
    partes = [p for p in u.path.split("/") if p]
    if host in HOSTS_YOUTUBE:
        ident = ""
        if host == "youtu.be":
            ident = partes[0] if partes else ""
        elif partes and partes[0] == "watch":
            ident = (parse_qs(u.query).get("v") or [""])[0]
        elif len(partes) >= 2 and partes[0] in ("shorts", "embed", "live", "v"):
            ident = partes[1]
        if not _ID_YT.match(ident):
            return None
        return {"fonte": "youtube", "ext_id": ident, "ext_tipo": "video", "url": f"https://www.youtube.com/watch?v={ident}"}
    if host == HOST_SPOTIFY:
        if partes and partes[0].startswith("intl-"):
            partes = partes[1:]
        if partes and partes[0] == "embed":
            partes = partes[1:]
        if len(partes) >= 2 and partes[0] in TIPOS_SPOTIFY and _ID_SP.match(partes[1]):
            return {"fonte": "spotify", "ext_id": partes[1], "ext_tipo": partes[0], "url": f"https://open.spotify.com/{partes[0]}/{partes[1]}"}
    return None


def url_oembed(info: dict[str, str]) -> str:
    """Endereço FIXO do oEmbed público de cada serviço (só muda a música pedida, já validada)."""
    if info["fonte"] == "youtube":
        return f"https://www.youtube.com/oembed?url={quote(info['url'], safe='')}&format=json"
    return f"https://open.spotify.com/oembed?url={quote(info['url'], safe='')}"


def capa_permitida(url: Any) -> bool:
    """Só CDN conhecida do YouTube e do Spotify, em https e sem usuário/porta."""
    if not isinstance(url, str) or len(url) > 400:
        return False
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
        porta = u.port
    except ValueError:
        return False
    return u.scheme == "https" and not u.username and not u.password and porta in (None, 443) and (host in HOSTS_CAPA or host.endswith(SUFIXOS_CAPA))


def limpo(valor: Any, limite: int = 60) -> str:
    """Texto de fora: sem controle nem invisíveis, espaços arrumados, tamanho limitado."""
    if not isinstance(valor, str):
        return ""
    return " ".join(_CONTROLE.sub(" ", valor).split())[:limite].strip()


async def ler_oembed(info: dict[str, str], buscar: Buscar) -> Optional[dict[str, str]]:
    """{"titulo", "artista", "capa_url"} lidos do oEmbed, ou None (privado, removido, sem permissão de incorporar, serviço fora do ar...)."""
    r = await buscar(url_oembed(info), LIMITE_OEMBED)
    if r is None:
        return None
    try:
        d = json.loads(r[1].decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(d, dict):
        return None
    titulo = limpo(d.get("title"))
    if not titulo:
        return None
    artista = limpo(d.get("author_name")) if info["fonte"] == "youtube" else ""
    if artista.endswith(" - Topic"):
        artista = artista[: -len(" - Topic")].strip()
    capa = d.get("thumbnail_url")
    return {"titulo": titulo, "artista": artista, "capa_url": capa if capa_permitida(capa) else ""}


async def ler_capa(capa_url: str, buscar: Buscar) -> Optional[bytes]:
    """Bytes da capa (só de CDN conhecida e só se o servidor disse que é imagem); a rotina das mídias valida e regrava depois."""
    if not capa_permitida(capa_url):
        return None
    r = await buscar(capa_url, LIMITE_CAPA)
    if r is None or not r[0].lower().startswith("image/"):
        return None
    return r[1]
