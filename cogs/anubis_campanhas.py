"""Campanhas de parceria da ANÚBIS, executadas pela Kiza (a única que fala com os parceiros: nada de segundo bot nem segunda persona).

O site da ANÚBIS (repositório SITEANUBIS) guarda o cadastro e as campanhas; a equipe prévia e AUTORIZA lá. A Kiza só executa o que está autorizado:
- a cada 5 min pergunta ao site as campanhas autorizadas (chamada assinada com HMAC, nonce novo, janela de 2 min);
- só publica em servidor onde ela JÁ tem uma parceria ativa (mega só para mega), no canal de parceria que já existe, com as checagens de sempre
  (canal existe, ela pode ver/enviar/incorporar) e sem mencionar ninguém;
- nunca repete: o estado da campanha é gravado ANTES do envio; uma campanha que ficou "enviando" por queda é reportada como falha, não reenviada;
- no máximo 1 campanha por servidor a cada 20 h (freio local, além do limite de 7 dias por parceiro e projeto que o site já aplica);
- depois informa o resultado ao site (assinado) e a cada 6 h manda a lista de parcerias dela para o cadastro, sem duplicar.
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
import discord
from discord.ext import commands, tasks

import config

log = logging.getLogger("kiza.anubis_campanhas")

DIRECAO = "anubis_campanha"
FREIO_POR_SERVIDOR_S = 20 * 3600
SINCRONIA_S = 6 * 3600
PROJETOS = ("anubis", "vulpus", "sonhe")


# ---------------------------------------------------------------- protocolo (igual ao do site)
def assinar(segredo: str, metodo: str, caminho: str, ts: int, nonce: str, corpo: bytes) -> str:
    base = f"{metodo.upper()}\n{caminho}\n{ts}\n{nonce}\n".encode() + corpo
    return hmac.new(segredo.encode(), base, hashlib.sha256).hexdigest()


def cabecalhos(segredo: str, metodo: str, caminho: str, corpo: bytes, agora: float) -> dict[str, str]:
    ts, nonce = int(agora), secrets.token_hex(12)
    return {"Content-Type": "application/json", "X-Anubis-Ts": str(ts), "X-Anubis-Nonce": nonce,
            "X-Anubis-Assinatura": assinar(segredo, metodo, caminho, ts, nonce, corpo)}


def montar_embed(msg: dict) -> discord.Embed:
    """Embed a partir da mensagem que o site entrega (título, descrição, campos, rodapé, cor). Tudo cortado nos limites do Discord."""
    try:
        cor = int(str(msg.get("cor", "")).lstrip("#"), 16)
    except ValueError:
        cor = config.COR_PRINCIPAL
    e = discord.Embed(title=str(msg.get("titulo", ""))[:250], description=str(msg.get("descricao", ""))[:1900], color=cor)
    for par in list(msg.get("campos") or [])[:6]:
        if isinstance(par, (list, tuple)) and len(par) == 2:
            e.add_field(name=str(par[0])[:250], value=str(par[1])[:900], inline=False)
    if msg.get("rodape"):
        e.set_footer(text=str(msg["rodape"])[:200])
    return e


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
            log.info("Campanhas da Anúbis desligadas (faltam ANUBIS_SITE_URL e ANUBIS_SITE_SEGREDO)")
            return
        self.ciclo.start()
        self.sincronia.start()

    async def cog_unload(self) -> None:
        self.ciclo.cancel()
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

    # ---------------------------------------------------------------- execução
    async def processar(self, c: dict) -> tuple[bool, str]:
        """Executa UMA campanha autorizada. Devolve (deu_certo, detalhe). Nunca levanta; nunca envia duas vezes."""
        banco = self.bot.banco
        cid = int(c["id"])
        chave = f"anubis_camp_{cid}"
        antes = await banco.estado_get(chave)
        if antes == "ok":
            return True, "já enviada antes (confirmação reenviada)"
        if antes is not None:
            return False, "envio interrompido antes de terminar: confira o canal e recrie a campanha se faltou"
        try:
            if c.get("projeto") not in PROJETOS:
                return False, "projeto desconhecido"
            gid = int(c.get("guild_id") or 0)
            p = await banco.parceria_viva_do_servidor(gid) if gid else None
            if p is None or p["status"] != "ativa":
                return False, "a Kiza não tem parceria ativa com esse servidor"
            if c.get("modalidade") == "mega" and p["modalidade"] != "mega":
                return False, "campanha mega exige mega parceria ativa"
            ultimo = await banco.estado_get(f"anubis_camp_guild_{gid}")
            if ultimo and time.time() - float(ultimo) < FREIO_POR_SERVIDOR_S:
                return False, "freio: esse servidor já recebeu uma campanha nas últimas 20 h"
            parcerias = self.bot.get_cog("Parcerias")
            if parcerias is None:
                return False, "módulo de parcerias indisponível"
            canal, motivo = await parcerias._resolver_canal({"direcao": "vulpus_no_parceiro"}, p)
            if canal is None:
                return False, motivo
            e = montar_embed(c.get("mensagem") or {})
            await banco.estado_set(chave, "enviando")  # gravado ANTES: queda no meio nunca vira reenvio
            msg, erro = await parcerias._enviar(canal, embed=e)
            if msg is None:
                await banco.estado_set(chave, f"erro:{erro[:80]}")
                await banco.envio_registrar(p["id"], DIRECAO, gid, canal.id, f"campanha_{cid}", "erro", erro)
                return False, f"o Discord recusou o envio ({erro})"
            await banco.estado_set(chave, "ok")
            await banco.estado_set(f"anubis_camp_guild_{gid}", str(time.time()))
            await banco.envio_registrar(p["id"], DIRECAO, gid, canal.id, f"campanha_{cid}", "ok")
            return True, f"enviada em #{getattr(canal, 'name', canal.id)}"
        except Exception:
            log.exception("Erro ao executar a campanha %s", cid)
            return False, "erro interno da Kiza (veja o log)"

    async def rodada(self) -> int:
        """Uma rodada: pede as autorizadas, executa e informa. Devolve quantas foram enviadas."""
        enviadas = 0
        async with self._lock:
            r = await self._chamar("GET", "/api/bot/campanhas/pendentes")
            if r is None:
                self._falhas += 1
                return 0
            self._falhas = 0
            for c in (r.get("campanhas") or [])[:5]:
                ok, detalhe = await self.processar(c)
                enviadas += 1 if ok else 0
                if await self._chamar("POST", f"/api/bot/campanhas/{int(c['id'])}/resultado", {"ok": ok, "detalhe": detalhe}) is None:
                    log.warning("Resultado da campanha %s não chegou ao site; a confirmação é refeita na próxima rodada", c.get("id"))
        return enviadas

    async def itens_de_sincronia(self) -> list[dict[str, Any]]:
        linhas = await self.bot.banco._todos(  # type: ignore[attr-defined]
            "SELECT guild_id, nome, modalidade, status, aprovado_em FROM parcerias WHERE guild_id <> 0 AND status IN ('ativa', 'pausada', 'encerrada')"
        )
        return [{"guild_id": str(r["guild_id"]), "nome": r["nome"], "modalidade": r["modalidade"], "status": r["status"], "aprovado_em": r["aprovado_em"] or 0}
                for r in linhas]

    async def sincronizar(self) -> Optional[dict]:
        return await self._chamar("POST", "/api/bot/parcerias/sincronizar", {"parcerias": await self.itens_de_sincronia()})

    # ---------------------------------------------------------------- loops
    @tasks.loop(minutes=5)
    async def ciclo(self) -> None:
        if self._falhas >= 5:  # disjuntor: depois de 5 falhas seguidas, espera 5 ciclos
            self._falhas -= 1
            return
        try:
            await self.rodada()
        except Exception:
            log.exception("Erro na rodada de campanhas")

    @tasks.loop(seconds=SINCRONIA_S)
    async def sincronia(self) -> None:
        try:
            await self.sincronizar()
        except Exception:
            log.exception("Erro ao sincronizar parcerias com o site")

    @ciclo.before_loop
    @sincronia.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot) -> None:
    await bot.add_cog(AnubisCampanhas(bot))
