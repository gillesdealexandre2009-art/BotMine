"""Exportação das parcerias antigas da Kiza para o cadastro da ANÚBIS (o site). Só isso.

Quem executa as campanhas de parceria é a Solaris (a bot do centro da rede; a Kiza fica só com a VULPUS). Este módulo continua apenas
mandando, a cada 6 h e de forma assinada (HMAC, nonce novo, janela de 2 min), a lista das parcerias que a Kiza já tinha (servidor, canal de
publicação, modalidade e situação), sem duplicar e sem dados privados, para o cadastro central absorver. Quando o cadastro estiver completo
este módulo pode sair.
Desligado enquanto ANUBIS_SITE_URL e ANUBIS_SITE_SEGREDO não existirem. Falha de rede nunca derruba o bot."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import secrets
import time
from typing import Any, Optional

import aiohttp
from discord.ext import commands, tasks


log = logging.getLogger("kiza.anubis_campanhas")

SINCRONIA_S = 6 * 3600


# ---------------------------------------------------------------- protocolo (igual ao do site)
def assinar(segredo: str, metodo: str, caminho: str, ts: int, nonce: str, corpo: bytes) -> str:
    base = f"{metodo.upper()}\n{caminho}\n{ts}\n{nonce}\n".encode() + corpo
    return hmac.new(segredo.encode(), base, hashlib.sha256).hexdigest()


def cabecalhos(segredo: str, metodo: str, caminho: str, corpo: bytes, agora: float) -> dict[str, str]:
    ts, nonce = int(agora), secrets.token_hex(12)
    return {"Content-Type": "application/json", "X-Anubis-Ts": str(ts), "X-Anubis-Nonce": nonce,
            "X-Anubis-Assinatura": assinar(segredo, metodo, caminho, ts, nonce, corpo)}


class AnubisCampanhas(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.url = (os.environ.get("ANUBIS_SITE_URL") or "").strip().rstrip("/")
        self._segredo = (os.environ.get("ANUBIS_SITE_SEGREDO") or "").strip()
        self._sessao: Optional[aiohttp.ClientSession] = None
        self._lock = asyncio.Lock()
        self._falhas = 0

    @property
    def ligado(self) -> bool:
        return bool(self.url and self._segredo)

    async def cog_load(self) -> None:
        if not self.ligado:
            log.info("Exportação de parcerias desligada (faltam ANUBIS_SITE_URL e ANUBIS_SITE_SEGREDO)")
            return
        self.sincronia.start()

    async def cog_unload(self) -> None:
        self.sincronia.cancel()
        if self._sessao is not None:
            await self._sessao.close()

    # ---------------------------------------------------------------- rede
    async def _chamar(self, metodo: str, caminho: str, dados: Optional[dict] = None) -> Optional[dict]:
        corpo = json.dumps(dados, separators=(",", ":"), ensure_ascii=False).encode() if dados is not None else b""
        if self._sessao is None:
            self._sessao = aiohttp.ClientSession()
        cab = cabecalhos(self._segredo, metodo, caminho, corpo, time.time())
        try:
            async with self._sessao.request(metodo, self.url + caminho, data=corpo or None, headers=cab, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status == 200:
                    return await r.json(content_type=None)
                log.warning("Site da Anúbis recusou %s %s (HTTP %s)", metodo, caminho, r.status)
        except (aiohttp.ClientError, asyncio.TimeoutError, OSError, ValueError) as e:
            log.info("Site da Anúbis indisponível (%s)", type(e).__name__)
        return None

    async def itens_de_sincronia(self) -> list[dict[str, Any]]:
        linhas = await self.bot.banco._todos(  # type: ignore[attr-defined]
            "SELECT guild_id, nome, modalidade, status, aprovado_em, canal_parceiro_id FROM parcerias WHERE guild_id <> 0 AND status IN ('ativa', 'pausada', 'encerrada')"
        )
        return [{"guild_id": str(r["guild_id"]), "nome": r["nome"], "modalidade": r["modalidade"], "status": r["status"], "aprovado_em": r["aprovado_em"] or 0, "canal_id": str(r["canal_parceiro_id"] or "")}
                for r in linhas]

    async def sincronizar(self) -> Optional[dict]:
        return await self._chamar("POST", "/api/bot/parcerias/sincronizar", {"parcerias": await self.itens_de_sincronia()})

    # ---------------------------------------------------------------- loops
    @tasks.loop(seconds=SINCRONIA_S)
    async def sincronia(self) -> None:
        try:
            await self.sincronizar()
        except Exception:
            log.exception("Erro ao sincronizar parcerias com o site")

    @sincronia.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot) -> None:
    await bot.add_cog(AnubisCampanhas(bot))
