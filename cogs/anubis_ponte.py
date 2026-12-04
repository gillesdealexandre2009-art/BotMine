"""Sinal de vida para a Solaris (Anúbis): a cada minuto manda versão, latência e tempo no ar, assinados com HMAC.
Só circulam esses três números/textos curtos: nunca nome, id de usuário, mensagem ou conteúdo da comunidade (mesmo protocolo de nucleo/ponte.py do repositório ANUBIS).
Desligado enquanto ANUBIS_URL e ANUBIS_SEGREDO não existirem no ambiente. Falha de rede nunca derruba nem atrasa o bot."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time

import aiohttp
from discord.ext import commands, tasks

import config
import textos_novidades

log = logging.getLogger("kiza.anubis_ponte")
PROJETO = "vulpus"


def assinar(segredo: str, projeto: str, ts: int, nonce: str, corpo: bytes) -> str:
    return hmac.new(segredo.encode(), f"{projeto}.{ts}.{nonce}.".encode() + corpo, hashlib.sha256).hexdigest()


def montar_pedido(segredo: str, projeto: str, versao: str, ping_ms: int, uptime_s: int, agora: float) -> tuple[bytes, dict]:
    """Corpo e cabeçalhos do heartbeat (nonce novo a cada chamada: a Solaris recusa repetição)."""
    corpo = json.dumps({"versao": versao[:80], "ping_ms": max(0, min(int(ping_ms), 10**6)), "uptime_s": max(0, int(uptime_s))},
                       separators=(",", ":"), sort_keys=True).encode()
    ts, nonce = int(agora), secrets.token_hex(12)
    return corpo, {"Content-Type": "application/json", "X-Anubis-Projeto": projeto, "X-Anubis-Ts": str(ts), "X-Anubis-Nonce": nonce,
                   "X-Anubis-Assinatura": assinar(segredo, projeto, ts, nonce, corpo)}


_PERIGOSO = re.compile(r"[@<>]|https?:|discord\.gg", re.I)


def curto(texto: str) -> str:
    """Texto aceito pela ponte: sem @ < > nem links, até 80 caracteres."""
    return _PERIGOSO.sub("", texto).strip()[:80]


def montar_evento(segredo: str, projeto: str, tipo: str, codigo: str, detalhe: str, agora: float) -> tuple[bytes, dict]:
    """Corpo e cabeçalhos de um evento (mesma assinatura do heartbeat)."""
    corpo = json.dumps({"tipo": tipo, "codigo": curto(codigo), "detalhe": curto(detalhe)}, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()
    ts, nonce = int(agora), secrets.token_hex(12)
    return corpo, {"Content-Type": "application/json", "X-Anubis-Projeto": projeto, "X-Anubis-Ts": str(ts), "X-Anubis-Nonce": nonce,
                   "X-Anubis-Assinatura": assinar(segredo, projeto, ts, nonce, corpo)}


class AnubisPonte(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.url = (os.environ.get("ANUBIS_URL") or "").strip().rstrip("/")
        self._segredo = (os.environ.get("ANUBIS_SEGREDO") or "").strip()
        self.inicio = time.time()
        self._sessao: aiohttp.ClientSession | None = None
        self._falhas = 0
        self._anunciada = False

    @property
    def ligado(self) -> bool:
        return bool(self.url and self._segredo)

    async def cog_load(self) -> None:
        if not self.ligado:
            log.info("Ponte com a Anúbis desligada (faltam ANUBIS_URL e ANUBIS_SEGREDO)")
            return
        self.enviar.start()

    async def cog_unload(self) -> None:
        self.enviar.cancel()
        if self._sessao is not None:
            await self._sessao.close()

    @tasks.loop(seconds=60)
    async def enviar(self) -> None:
        if self._falhas >= 5:  # disjuntor: depois de 5 falhas seguidas, espera 5 ciclos
            self._falhas -= 1
            return
        try:
            if self._sessao is None:
                self._sessao = aiohttp.ClientSession()
            corpo, cab = montar_pedido(self._segredo, PROJETO, config.VERSAO, round((self.bot.latency or 0) * 1000), time.time() - self.inicio, time.time())
            async with self._sessao.post(f"{self.url}/anubis/v1/heartbeat", data=corpo, headers=cab, timeout=aiohttp.ClientTimeout(total=5)) as r:
                if r.status == 200:
                    self._falhas = 0
                    if not self._anunciada:
                        await self._anunciar_versao()
                    return
                log.warning("Solaris recusou o heartbeat (HTTP %s)", r.status)
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
            log.info("heartbeat: falha de rede (%s)", type(e).__name__)
        self._falhas += 1

    async def _anunciar_versao(self) -> None:
        """Avisa a Solaris da versão no ar (ela publica no mural e não repete). Tenta de novo no próximo ciclo se falhar."""
        try:
            corpo, cab = montar_evento(self._segredo, PROJETO, "novidade", f"VULPUS v{config.VERSAO}", textos_novidades.MANCHETE_INFO, time.time())
            async with self._sessao.post(f"{self.url}/anubis/v1/evento", data=corpo, headers=cab, timeout=aiohttp.ClientTimeout(total=5)) as r:
                if r.status == 200:
                    self._anunciada = True
                else:
                    log.warning("Solaris recusou o aviso de versão (HTTP %s)", r.status)
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as e:
            log.info("aviso de versão: falha de rede (%s)", type(e).__name__)

    @enviar.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot) -> None:
    await bot.add_cog(AnubisPonte(bot))
