"""Métricas de visualizações das plataformas: uma camada independente, com provedores oficiais e verificação manual de reserva.

O que existe de verdade (conferido em outubro de 2026):
* YouTube Shorts: API oficial do YouTube Data v3 (`videos.list`, parte `statistics`, campo `viewCount`). Vídeo público se consulta só com
  uma chave de API (`YOUTUBE_API_KEY`); custa 1 unidade de cota por chamada, com até 50 vídeos de uma vez (cota padrão: 10.000 por dia).
* TikTok: a Display API só devolve dados de quem autorizou o app (login do dono da conta + revisão do app pela TikTok), nunca de um vídeo
  qualquer. Não há consulta pública oficial: fica manual até o dono ligar a conta oficial.
* Instagram: a Graph API só dá a métrica `views` de Reels de contas profissionais ligadas ao app (a da VULPUS, se o dono autorizar, com
  `instagram_manage_insights`). Também não é consulta pública: fica manual até lá.

Por isso a Kiza NUNCA inventa número: sem provedor para a plataforma, a campanha espera a verificação manual do dono, e cada leitura
guarda a origem ('api' ou 'manual'). Nada de raspar páginas (viola os termos das plataformas e quebra toda hora).
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import aiohttp

import config

log = logging.getLogger("kiza.metricas")

URL_YOUTUBE = "https://www.googleapis.com/youtube/v3/videos"
LOTE_YOUTUBE = 50
TEMPO_LIMITE_S = 15


class MetricaIndisponivel(Exception):
    """A plataforma não respondeu como deveria (cota, rede, chave): a Kiza tenta de novo na próxima rodada. A mensagem NUNCA leva a chave."""


class ProvedorMetricas:
    plataforma = ""
    configurado = False

    async def consultar(self, ids: list[str]) -> dict[str, int]:  # pragma: no cover - interface
        """{id_do_video: visualizações}. Vídeo que a plataforma não devolveu (privado, removido) simplesmente não aparece."""
        raise NotImplementedError

    async def fechar(self) -> None:
        return None


class YouTubeShorts(ProvedorMetricas):
    plataforma = "youtube"

    def __init__(self, chave: str, sessao: Optional[aiohttp.ClientSession] = None) -> None:
        self._chave = chave
        self._sessao = sessao
        self.configurado = bool(chave)

    async def _sessao_viva(self) -> aiohttp.ClientSession:
        if self._sessao is None or self._sessao.closed:
            self._sessao = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TEMPO_LIMITE_S))
        return self._sessao

    async def consultar(self, ids: list[str]) -> dict[str, int]:
        if not self.configurado:
            raise MetricaIndisponivel("sem_chave")
        unicos = list(dict.fromkeys(i for i in ids if i))
        resultado: dict[str, int] = {}
        for i in range(0, len(unicos), LOTE_YOUTUBE):
            lote = unicos[i:i + LOTE_YOUTUBE]
            try:
                sessao = await self._sessao_viva()
                async with sessao.get(
                    URL_YOUTUBE, params={"part": "statistics", "id": ",".join(lote), "maxResults": str(LOTE_YOUTUBE), "key": self._chave}
                ) as r:
                    if r.status in (403, 429):
                        raise MetricaIndisponivel("cota_ou_chave")
                    if r.status != 200:
                        raise MetricaIndisponivel(f"http_{r.status}")
                    corpo: Any = await r.json(content_type=None)
            except MetricaIndisponivel:
                raise
            except (aiohttp.ClientError, TimeoutError, ValueError) as e:
                raise MetricaIndisponivel(type(e).__name__) from None  # o texto do erro do aiohttp leva a URL (e a chave): não repassa
            for item in corpo.get("items", []) if isinstance(corpo, dict) else []:
                try:
                    resultado[str(item["id"])] = max(0, int(item["statistics"]["viewCount"]))
                except (KeyError, TypeError, ValueError):
                    continue  # vídeo sem contagem pública: fica sem número (nada de inventar)
        return resultado

    async def fechar(self) -> None:
        if self._sessao is not None and not self._sessao.closed:
            await self._sessao.close()


def provedores_configurados() -> dict[str, ProvedorMetricas]:
    """Só as plataformas com consulta oficial pronta e chave configurada. O resto é verificação manual."""
    provedores: dict[str, ProvedorMetricas] = {}
    if config.YOUTUBE_API_KEY:
        provedores["youtube"] = YouTubeShorts(config.YOUTUBE_API_KEY)
    return provedores
