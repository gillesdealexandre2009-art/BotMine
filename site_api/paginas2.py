"""Páginas v2 (parte 1): gerenciador de mídia, analytics, endereços (aliases), QR e imagem de compartilhamento, explorar, favoritos, mural e SEO.

Segurança, em uma frase: o que a pessoa envia é conferido pelos BYTES, regravado quando é imagem, guardado com id aleatório de 96 bits e servido com
Content-Type fixo + nosniff + CSP sem script. Analytics guarda só contagens (nada de IP). Nada aqui executa conteúdo de quem montou a página.
"""
from __future__ import annotations

import asyncio
import hashlib
import io
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote, urlparse

import aiohttp
import discord
from aiohttp import web

import config
from site_api import Limitador, origem_site, url_painel, url_site
from utils import badges as B
from utils import midia as M
from utils import musica_link as ML
from utils import pagina_v2 as V
from utils import portal as P
from utils.permissoes import eh_kitsune, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from site_api.paginas import Paginas

log = logging.getLogger("kiza.paginas2")

MAX_ALIASES = 3
RE_BOT = re.compile(r"bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|curl|wget|python|aiohttp|java/|go-http|okhttp|node-fetch|axios|libwww|scrapy|headless", re.I)
MURAL_LIMITE_TEXTO = 200
MURAL_ESPERA_S = 60
MURAL_POR_DIA = 5
_RE_LINK = re.compile(r"https?:|www\.|\.gg/|@everyone|@here|<@|\.com\b|\.net\b|\.org\b|\.br\b", re.I)


def dispositivo(ua: str) -> str:
    u = ua.lower()
    if "ipad" in u or "tablet" in u or ("android" in u and "mobile" not in u):
        return "tablet"
    if "mobi" in u or "iphone" in u or "android" in u:
        return "celular"
    return "computador"


def host_ref(ref: Any, proprio: str) -> str:
    """Só o domínio de quem mandou a visita (sem caminho nem parâmetros). Visita vinda do próprio site vira 'direto'."""
    try:
        h = (urlparse(str(ref or "")).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""
    if not h or h == proprio or not re.fullmatch(r"[a-z0-9.-]{3,80}", h):
        return ""
    return h


async def baixar_url(url: str, limite: int) -> Optional[tuple[str, bytes]]:
    """GET curto (6 s), SEM seguir redirecionamento e com teto de bytes: (tipo de conteúdo, bytes) ou None. Só recebe endereços já validados por utils/musica_link."""
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6, connect=3)) as sessao:
            async with sessao.get(url, allow_redirects=False, headers={"User-Agent": "Mozilla/5.0 (compatible; VulpusKiza/1.0)"}) as r:
                if r.status != 200:
                    return None
                dados = bytearray()
                async for pedaco in r.content.iter_chunked(16384):
                    dados += pedaco
                    if len(dados) > limite:
                        return None
                return r.headers.get("Content-Type", ""), bytes(dados)
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        return None


class PaginasV2:
    def __init__(self, base: "Paginas") -> None:
        self.p, self.bot, self.painel = base, base.bot, base.painel
        self.limite_upload = Limitador(20, 60)
        self.limite_link = Limitador(10, 60)
        self.baixar = baixar_url  # troca nos testes (nada de rede de verdade)
        self.limite_midia = Limitador(300, 60)
        self.limite_beacon = Limitador(120, 60)
        self.limite_explorar = Limitador(60, 60)
        self.limite_mural = Limitador(10, 60)
        self.limite_qr = Limitador(30, 60)
        self._og_cache: dict[str, tuple[int, bytes]] = {}
        self._conta_beacons = 0

    # ------------------------------------------------------------------ utilidades
    def _erro(self, status: int, erro: str, msg: str, **extra: Any) -> web.Response:
        return self.p._erro(status, erro, msg, **extra)

    async def _mapa_midias(self, uid: int) -> dict[str, str]:
        return {r["id"]: r["tipo"] for r in await self.bot.banco.midias_da_pessoa(uid)}

    async def _limites_do_plano(self, s: Any) -> Optional[dict[str, Any]]:
        """Limites de quem tem página pessoal só pelo nível (plano "membro"); None para Kitsune, equipe e quem também edita a página de uma parceria."""
        lim = await self.p._limites((await self.p._plano(s))[0])
        if lim is None:
            return None
        for g in await self.bot.banco.ug_gerenciados(int(s["user_id"])):
            if (await self.p._pode(s, "parceiro", int(g["guild_id"])))[0]:
                return None
        return lim

    async def _pode_enviar_midia(self, s: Any) -> bool:
        """Quem pode editar alguma página (Kitsune, nível mínimo, equipe ou responsável por parceria ativa) pode ter mídias."""
        if (await self.p._pode(s, "kitsune", 0))[0]:
            return True
        for g in await self.bot.banco.ug_gerenciados(int(s["user_id"])):
            if (await self.p._pode(s, "parceiro", int(g["guild_id"])))[0]:
                return True
        return False

    async def _linha_do_dono(self, request: web.Request, s: Any, corpo: Optional[dict[str, Any]] = None) -> tuple[Optional[Any], Optional[web.Response]]:
        tipo, gid, erro = self.p._parametros(request, corpo)
        if erro:
            return None, erro
        pode, motivo = await self.p._pode(s, tipo, gid)
        if not pode:
            return None, self._erro(403, "sem_permissao", motivo)
        linha = await self.bot.banco.pagina_da_pessoa(tipo, int(s["user_id"]), gid)
        if linha is None:
            return None, self._erro(400, "sem_pagina", "Salve a página primeiro.")
        return linha, None

    async def _corpo(self, request: web.Request) -> tuple[dict[str, Any], Optional[web.Response]]:
        try:
            c = await request.json()
        except Exception:
            return {}, self._erro(400, "json_invalido", "Pedido inválido.")
        if not isinstance(c, dict):
            return {}, self._erro(400, "json_invalido", "Pedido inválido.")
        return c, None

    @staticmethod
    def url_midia(ident: str) -> str:
        return f"{url_painel()}/site/midia/{ident}"

    def _saida_midia(self, r: Any, em_uso: Optional[bool] = None) -> dict[str, Any]:
        d = {"id": r["id"], "tipo": r["tipo"], "nome": r["nome"], "pasta": r["pasta"], "mime": r["mime"], "tamanho": int(r["tamanho"]), "largura": int(r["largura"]), "altura": int(r["altura"]),
             "url": self.url_midia(r["id"]), "criada_em": int(r["criada_em"])}
        if em_uso is not None:
            d["em_uso"] = em_uso
        return d

    # ------------------------------------------------------------------ mídia: enviar, listar, editar, substituir, apagar, servir
    async def _ler_arquivo(self, request: web.Request, tipo: str) -> tuple[Optional[bytes], Optional[web.Response]]:
        limite = M.LIMITE_BYTES[tipo]
        try:
            if request.content_length and request.content_length > limite + 64 * 1024:
                return None, self._erro(413, "grande_demais", f"O arquivo passa do limite de {limite // 1024} KB para esse tipo.")
            leitor = await request.multipart()
            campo = await leitor.next()
            if campo is None or campo.name != "arquivo":
                return None, self._erro(400, "sem_arquivo", "Envie o arquivo no campo 'arquivo'.")
            bruto = bytearray()
            while True:
                pedaco = await campo.read_chunk(64 * 1024)
                if not pedaco:
                    break
                bruto += pedaco
                if len(bruto) > limite:
                    return None, self._erro(413, "grande_demais", f"O arquivo passa do limite de {limite // 1024} KB para esse tipo.")
        except Exception:
            return None, self._erro(400, "envio_invalido", "Não consegui ler o arquivo enviado.")
        return bytes(bruto), None

    async def midia_enviar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        uid = int(s["user_id"])
        if not self.limite_upload.permitir(f"u{uid}"):
            return self._erro(429, "muitos_pedidos", "Muitos envios seguidos. Espere um minuto.")
        if not await self._pode_enviar_midia(s):
            return self._erro(403, "sem_permissao", "Enviar mídia é para quem pode ter página (Kitsune, quem chegou ao nível mínimo, equipe ou parceiro).")
        tipo = request.query.get("tipo", "")
        if tipo not in M.TIPOS:
            return self._erro(400, "tipo_invalido", "Tipo de mídia inválido.")
        lim = await self._limites_do_plano(s)
        if tipo == "video" and lim is not None and not lim["video"]:
            return self._erro(403, "sem_permissao", "Enviar vídeo é um benefício do programa Kitsune.")
        banco = self.bot.banco
        n, usado = await banco.midia_total(uid)
        if n >= M.MAX_ARQUIVOS_POR_PESSOA:
            return self._erro(429, "arquivos_demais", f"Você chegou a {M.MAX_ARQUIVOS_POR_PESSOA} arquivos. Apague algum para enviar outro.")
        bruto, erro = await self._ler_arquivo(request, tipo)
        if erro:
            return erro
        if usado + len(bruto) > M.LIMITE_TOTAL_POR_PESSOA:
            return self._erro(413, "espaco_cheio", f"Seu espaço de {M.LIMITE_TOTAL_POR_PESSOA // (1024 * 1024)} MB está cheio. Apague arquivos que não usa mais.")
        try:
            r = await asyncio.get_running_loop().run_in_executor(None, M.validar, bruto, tipo)
        except M.MidiaInvalida as e:
            return self._erro(400, "midia_invalida", str(e))
        if usado + len(r["dados"]) > M.LIMITE_TOTAL_POR_PESSOA:
            return self._erro(413, "espaco_cheio", "Seu espaço está cheio. Apague arquivos que não usa mais.")
        ident = M.novo_id()
        nome = M.nome_limpo(request.query.get("nome") or "arquivo")
        pasta = M.pasta_valida(request.query.get("pasta"))
        try:
            arquivo = await asyncio.get_running_loop().run_in_executor(None, M.salvar_arquivo, config.MIDIA_DIR, ident, r["dados"])
        except OSError:
            log.error("Não consegui gravar a mídia no volume", exc_info=True)
            return self._erro(500, "sem_gravar", "Não consegui guardar o arquivo agora. Tente de novo.")
        await banco.midia_criar(ident, uid, tipo, r["mime"], nome, pasta, len(r["dados"]), r["largura"], r["altura"], arquivo)
        return self.painel.json(self._saida_midia(await banco.midia_obter(ident), False))

    async def musica_link(self, request: web.Request) -> web.Response:
        """A pessoa cola um link do YouTube ou do Spotify: devolve título, artista e a capa (já guardada como mídia dela) para virar uma faixa."""
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        uid = int(s["user_id"])
        if not self.limite_link.permitir(f"u{uid}"):
            return self._erro(429, "muitos_pedidos", "Muitos links seguidos. Espere um minuto.")
        if not await self._pode_enviar_midia(s):
            return self._erro(403, "sem_permissao", "Adicionar música é para quem pode ter página (Kitsune, quem chegou ao nível mínimo, equipe ou parceiro).")
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        info = ML.identificar(corpo.get("url"))
        if info is None:
            return self._erro(400, "link_invalido", "Use o link de uma música ou vídeo do YouTube ou do Spotify.")
        meta = await ML.ler_oembed(info, self.baixar)
        if meta is None:
            return self._erro(422, "link_sem_dados", "Não consegui ler esse link. O vídeo ou a música pode ser privado, ter sido removido ou não permitir incorporação.")
        capa_id = await self._guardar_capa(uid, info, meta["capa_url"])
        return self.painel.json({"fonte": info["fonte"], "ext_id": info["ext_id"], "ext_tipo": info["ext_tipo"], "externo": info["url"], "titulo": meta["titulo"], "artista": meta["artista"],
                                 "capa": capa_id, "capa_url": self.url_midia(capa_id) if capa_id else None})

    async def _guardar_capa(self, uid: int, info: dict[str, str], capa_url: str) -> Optional[str]:
        """Baixa a capa (CDN conhecida), reabre e regrava como imagem (rotina das mídias) e guarda como mídia da pessoa; reaproveita se a mesma música já tem capa."""
        if not capa_url:
            return None
        banco = self.bot.banco
        nome = M.nome_limpo(f"capa {info['fonte']} {info['ext_id']}")
        for m in await banco.midias_da_pessoa(uid, "imagem", None):
            if m["nome"] == nome:
                return str(m["id"])
        bruto = await ML.ler_capa(capa_url, self.baixar)
        if not bruto:
            return None
        try:
            r = await asyncio.get_running_loop().run_in_executor(None, M.validar, bruto, "imagem")
        except M.MidiaInvalida:
            return None
        n, usado = await banco.midia_total(uid)
        if n >= M.MAX_ARQUIVOS_POR_PESSOA or usado + len(r["dados"]) > M.LIMITE_TOTAL_POR_PESSOA:
            return None
        ident = M.novo_id()
        try:
            arquivo = await asyncio.get_running_loop().run_in_executor(None, M.salvar_arquivo, config.MIDIA_DIR, ident, r["dados"])
        except OSError:
            log.error("Não consegui gravar a capa da música no volume", exc_info=True)
            return None
        await banco.midia_criar(ident, uid, "imagem", r["mime"], nome, M.pasta_valida("Capas de músicas"), len(r["dados"]), r["largura"], r["altura"], arquivo)
        return ident

    async def midia_listar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        uid = int(s["user_id"])
        tipo = request.query.get("tipo") or None
        pasta = request.query.get("pasta")
        if tipo and tipo not in M.TIPOS:
            return self._erro(400, "tipo_invalido", "Tipo de mídia inválido.")
        banco = self.bot.banco
        linhas = await banco.midias_da_pessoa(uid, tipo, M.pasta_valida(pasta) if pasta is not None else None)
        usadas = await self._ids_em_uso(uid)
        n, usado = await banco.midia_total(uid)
        pastas = sorted({r["pasta"] for r in await banco.midias_da_pessoa(uid) if r["pasta"]})
        return self.painel.json({"midias": [self._saida_midia(r, r["id"] in usadas) for r in linhas], "pastas": pastas,
                                 "uso": {"arquivos": n, "bytes": usado, "max_arquivos": M.MAX_ARQUIVOS_POR_PESSOA, "max_bytes": M.LIMITE_TOTAL_POR_PESSOA},
                                 "limites": {t: M.LIMITE_BYTES[t] for t in M.TIPOS}})

    async def _ids_em_uso(self, uid: int) -> set[str]:
        usados: set[str] = set()
        for r in await self.bot.banco._todos("SELECT dados FROM paginas WHERE user_id = ?", (uid,)):  # type: ignore[attr-defined]
            d = json.loads(r["dados"] or "{}")
            for parte in ("rascunho", "publicado"):
                v2 = (d.get(parte) or {}).get("v2")
                if isinstance(v2, dict):
                    try:
                        usados |= V.midias_usadas(v2)
                    except (KeyError, TypeError, AttributeError):
                        pass
        return usados

    async def _midia_dono(self, request: web.Request, s: Any) -> tuple[Optional[Any], Optional[web.Response]]:
        ident = request.match_info.get("id", "")
        r = await self.bot.banco.midia_obter(ident) if M.id_valido(ident) else None
        if r is None or int(r["user_id"]) != int(s["user_id"]):
            return None, self._erro(404, "nao_achei", "Mídia não encontrada.")
        return r, None

    async def midia_editar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        r, erro = await self._midia_dono(request, s)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        nome = M.nome_limpo(corpo["nome"]) if "nome" in corpo else None
        pasta = M.pasta_valida(corpo["pasta"]) if "pasta" in corpo else None
        await self.bot.banco.midia_editar(r["id"], int(s["user_id"]), nome, pasta)
        return self.painel.json(self._saida_midia(await self.bot.banco.midia_obter(r["id"])))

    async def midia_substituir(self, request: web.Request) -> web.Response:
        """Troca o arquivo mantendo o id: a página continua apontando para o mesmo lugar."""
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        r, erro = await self._midia_dono(request, s)
        if erro:
            return erro
        if not self.limite_upload.permitir(f"u{s['user_id']}"):
            return self._erro(429, "muitos_pedidos", "Muitos envios seguidos. Espere um minuto.")
        bruto, erro = await self._ler_arquivo(request, r["tipo"])
        if erro:
            return erro
        n, usado = await self.bot.banco.midia_total(int(s["user_id"]))
        try:
            nova = await asyncio.get_running_loop().run_in_executor(None, M.validar, bruto, r["tipo"])
        except M.MidiaInvalida as e:
            return self._erro(400, "midia_invalida", str(e))
        if usado - int(r["tamanho"]) + len(nova["dados"]) > M.LIMITE_TOTAL_POR_PESSOA:
            return self._erro(413, "espaco_cheio", "Seu espaço está cheio.")
        await asyncio.get_running_loop().run_in_executor(None, M.salvar_arquivo, config.MIDIA_DIR, r["id"], nova["dados"])
        await self.bot.banco._exec("UPDATE midias SET mime = ?, tamanho = ?, largura = ?, altura = ? WHERE id = ?", (nova["mime"], len(nova["dados"]), nova["largura"], nova["altura"], r["id"]))  # type: ignore[attr-defined]
        return self.painel.json(self._saida_midia(await self.bot.banco.midia_obter(r["id"])))

    async def midia_apagar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        r, erro = await self._midia_dono(request, s)
        if erro:
            return erro
        if r["id"] in await self._ids_em_uso(int(s["user_id"])) and request.query.get("forcar") != "1":
            return self._erro(409, "em_uso", "Essa mídia está sendo usada em uma página. Tire-a da página primeiro ou confirme para apagar mesmo assim.", em_uso=True)
        await self.bot.banco.midia_apagar(r["id"], int(s["user_id"]))
        await asyncio.get_running_loop().run_in_executor(None, M.apagar_arquivo, config.MIDIA_DIR, r["id"])
        return self.painel.json({"ok": True})

    async def midia_ver(self, request: web.Request) -> web.StreamResponse:
        if not self.limite_midia.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        ident = request.match_info.get("id", "")
        r = await self.bot.banco.midia_obter(ident) if M.id_valido(ident) else None
        caminho = M.caminho(config.MIDIA_DIR, ident) if r is not None else None
        if r is None or caminho is None or not caminho.is_file():
            return self._erro(404, "nao_achei", "Mídia não encontrada.")
        tamanho = caminho.stat().st_size
        cab = {"Content-Type": r["mime"], "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "default-src 'none'; sandbox", "Cross-Origin-Resource-Policy": "cross-origin",
               "Access-Control-Allow-Origin": "*", "Accept-Ranges": "bytes", "Cache-Control": "public, max-age=3600", "Content-Disposition": "inline"}
        ini, fim, status = 0, tamanho - 1, 200
        faixa = request.headers.get("Range", "")
        if faixa:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", faixa.strip())
            if not m or (not m.group(1) and not m.group(2)):
                return web.Response(status=416, headers={**cab, "Content-Range": f"bytes */{tamanho}"})
            if m.group(1):
                ini = int(m.group(1))
                fim = min(int(m.group(2)), tamanho - 1) if m.group(2) else tamanho - 1
            else:  # últimos N bytes
                ini = max(0, tamanho - int(m.group(2)))
            if ini > fim or ini >= tamanho:
                return web.Response(status=416, headers={**cab, "Content-Range": f"bytes */{tamanho}"})
            status = 206
            cab["Content-Range"] = f"bytes {ini}-{fim}/{tamanho}"

        def ler() -> bytes:
            with open(caminho, "rb") as f:
                f.seek(ini)
                return f.read(fim - ini + 1)

        corpo = await asyncio.get_running_loop().run_in_executor(None, ler)
        return web.Response(status=status, body=corpo, headers=cab)

    # ------------------------------------------------------------------ analytics
    async def _linha_publica(self, slug_ou_alias: str) -> Optional[Any]:
        ok, slug = P.slug_valido(slug_ou_alias)
        if not ok:
            return None
        banco = self.bot.banco
        linha = await banco.pagina_publica(slug)
        if linha is None:
            real = await banco.alias_resolver(slug)
            linha = await banco.pagina_publica(real) if real else None
        return linha

    async def visita(self, request: web.Request) -> web.Response:
        ip = self.painel.ip(request)
        if not self.limite_beacon.permitir(ip):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        ua = request.headers.get("User-Agent", "")[:300]
        linha = await self._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        resp = self.painel.json({"ok": True})
        if not ua or RE_BOT.search(ua):
            return resp  # robôs e prévias de link não contam como visita
        s = None
        if request.headers.get("Authorization"):
            s = await self.painel.sessao(request)
        if s is not None and int(s["user_id"]) == int(linha["user_id"]):
            return resp  # o dono vendo a própria página não conta
        try:
            corpo = await request.json()
        except Exception:
            corpo = {}
        ref = host_ref((corpo or {}).get("ref") if isinstance(corpo, dict) else "", urlparse(url_site()).hostname or "")
        dia = datetime.now().date().isoformat()
        sal = os.getenv("DISCORD_CLIENT_SECRET") or "vulpus"
        h = hashlib.sha256(f"{ip}|{ua}|{dia}|{sal}".encode()).hexdigest()[:20]
        await self.bot.banco.visita_registrar(linha["slug"], h, ref, dispositivo(ua))
        self._conta_beacons += 1
        if self._conta_beacons % 500 == 0:
            await self.bot.banco.analytics_podar()
        return resp

    async def clique(self, request: web.Request) -> web.Response:
        ip = self.painel.ip(request)
        if not self.limite_beacon.permitir(ip):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        ua = request.headers.get("User-Agent", "")
        if not ua or RE_BOT.search(ua):
            return self.painel.json({"ok": True})
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        v2 = (json.loads(linha["dados"] or "{}").get("publicado") or {}).get("v2") or {}
        ids = {l["id"] for l in v2.get("links", []) if not l.get("oculto")}
        alvo = str(corpo.get("link", ""))
        if alvo not in ids:  # só conta clique em link que existe e está visível na página no ar
            return self._erro(400, "link_invalido", "Link desconhecido.")
        await self.bot.banco.clique_registrar(linha["slug"], alvo)
        return self.painel.json({"ok": True})

    async def estatisticas(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s)
        if erro:
            return erro
        try:
            dias = int(request.query.get("dias", "30"))
        except ValueError:
            dias = 30
        dias = dias if dias in (7, 14, 30, 90) else 30
        e = await self.bot.banco.estatisticas(linha["slug"], dias)
        v2 = (json.loads(linha["dados"] or "{}").get("publicado") or {}).get("v2") or {}
        nomes = {l["id"]: l["titulo"] for l in v2.get("links", [])}
        for l in e["links"]:
            l["titulo"] = nomes.get(l["id"], l["id"])
            l["ctr"] = round(100 * l["cliques"] / e["atual"]["views"], 1) if e["atual"]["views"] else 0.0
        e["paises"] = None
        e["metodologia"] = (
            "Visualização = uma abertura da sua página no ar por um navegador de verdade (robôs, prévias de link e você mesmo não contam). "
            "Visitante único = o mesmo aparelho no mesmo dia, reconhecido por um código embaralhado que some em 2 dias: não guardamos IP nem quem visitou. "
            "Clique = toque em um link da página (taxa de cliques = cliques ÷ visualizações). Origem = só o domínio de onde a pessoa veio. "
            "País: o servidor não recebe a localização dos visitantes, então não mostramos (e não inventamos)."
        )
        e["slug"] = linha["slug"]
        return self.painel.json(e)

    # ------------------------------------------------------------------ endereços (aliases) e QR
    async def _slug_ocupado(self, slug: str, ignorar: Optional[tuple[str, int, int]] = None) -> bool:
        banco = self.bot.banco
        if not await banco.pagina_slug_livre(slug, ignorar):
            return True
        return await banco.alias_resolver(slug) is not None

    def _ender_saida(self, linha: Any, aliases: list[str]) -> dict[str, Any]:
        base = url_site()
        return {"principal": linha["slug"], "aliases": aliases, "max_aliases": MAX_ALIASES, "url": f"{base}/p/?u={linha['slug']}", "url_curta": f"{url_painel()}/p/{linha['slug']}",
                "urls_aliases": [f"{url_painel()}/p/{a}" for a in aliases], "dominio_proprio": "Domínio próprio depende da hospedagem (Railway) e de DNS; veja o guia na documentação."}

    async def enderecos(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s)
        if erro:
            return erro
        return self.painel.json(self._ender_saida(linha, await self.bot.banco.aliases_da_pagina(linha["slug"])))

    async def endereco_novo(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s, corpo)
        if erro:
            return erro
        banco = self.bot.banco
        aliases = await banco.aliases_da_pagina(linha["slug"])
        if len(aliases) >= MAX_ALIASES:
            return self._erro(400, "aliases_demais", f"Você pode ter até {MAX_ALIASES} endereços extras.")
        ok, alias = P.slug_valido(corpo.get("alias"))
        if not ok:
            return self._erro(400, "alias_invalido", alias, erros={"alias": alias})
        if await self._slug_ocupado(alias):
            return self._erro(409, "alias_ocupado", "Esse endereço já está em uso.", erros={"alias": "Esse endereço já está em uso."})
        await banco.alias_criar(alias, linha["slug"])
        return self.painel.json(self._ender_saida(linha, await banco.aliases_da_pagina(linha["slug"])))

    async def endereco_apagar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s)
        if erro:
            return erro
        banco = self.bot.banco
        await banco.alias_apagar(request.query.get("alias", ""), linha["slug"])
        return self.painel.json(self._ender_saida(linha, await banco.aliases_da_pagina(linha["slug"])))

    async def endereco_principal(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s, corpo)
        if erro:
            return erro
        banco = self.bot.banco
        if not await banco.alias_trocar_principal(linha["slug"], str(corpo.get("alias", ""))):
            return self._erro(400, "alias_invalido", "Esse endereço extra não existe.")
        nova = await banco.pagina_obter(str(corpo["alias"]))
        return self.painel.json(self._ender_saida(nova, await banco.aliases_da_pagina(nova["slug"])))

    async def qr(self, request: web.Request) -> web.Response:
        if not self.limite_qr.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        import segno

        png = request.query.get("formato") == "png"
        buf = io.BytesIO()
        qr = segno.make(f"{url_site()}/p/?u={linha['slug']}", error="m")
        if png:
            qr.save(buf, kind="png", scale=10, border=3, dark="#1c1410", light="#ffffff")
        else:
            qr.save(buf, kind="svg", scale=8, border=3, dark="#1c1410", light="#ffffff", xmldecl=False)
        return web.Response(body=buf.getvalue(), content_type="image/png" if png else "image/svg+xml", headers={
            "Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "*", "Cross-Origin-Resource-Policy": "cross-origin",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})

    # ------------------------------------------------------------------ imagem de compartilhamento (1200x630) gerada no servidor
    def _desenhar_og(self, titulo: str, bio: str, cor: str, fundo: str, avatar: Optional[bytes]) -> bytes:
        from PIL import Image, ImageDraw, ImageFont, ImageOps

        def rgb(h: str) -> tuple[int, int, int]:
            return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)

        img = Image.new("RGB", (1200, 630), rgb(fundo))
        d = ImageDraw.Draw(img)
        for y in range(630):  # degradê suave do fundo para a cor de destaque
            t = y / 630 * 0.32
            base, alvo = rgb(fundo), rgb(cor)
            d.line([(0, y), (1200, y)], fill=tuple(int(base[i] * (1 - t) + alvo[i] * t) for i in range(3)))
        fonte = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fonts", "Fredoka.ttf")
        try:
            f_t, f_b, f_m = ImageFont.truetype(fonte, 84), ImageFont.truetype(fonte, 40), ImageFont.truetype(fonte, 30)
        except OSError:
            f_t = f_b = f_m = ImageFont.load_default()
        x = 90
        if avatar:
            try:
                av = ImageOps.fit(Image.open(io.BytesIO(avatar)).convert("RGB"), (220, 220))
                mascara = Image.new("L", (220, 220), 0)
                ImageDraw.Draw(mascara).ellipse((0, 0, 219, 219), fill=255)
                d.ellipse((x - 8, 195 - 8, x + 228, 195 + 228), fill=rgb(cor))
                img.paste(av, (x, 195), mascara)
                x += 270
            except Exception:
                pass
        d.text((x, 180), titulo[:28], font=f_t, fill=(255, 245, 230))
        linhas, atual = [], ""
        for palavra in bio.split():
            teste = f"{atual} {palavra}".strip()
            if d.textlength(teste, font=f_b) > 1200 - x - 90 and atual:
                linhas.append(atual)
                atual = palavra
            else:
                atual = teste
        if atual:
            linhas.append(atual)
        for i, l in enumerate(linhas[:3]):
            d.text((x, 295 + i * 54), l + ("…" if i == 2 and len(linhas) > 3 else ""), font=f_b, fill=(235, 220, 200))
        d.text((90, 540), "VULPUS", font=f_m, fill=rgb(cor))
        saida = io.BytesIO()
        img.save(saida, "PNG", optimize=True)
        return saida.getvalue()

    async def og_imagem(self, request: web.Request) -> web.Response:
        if not self.limite_qr.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        chave = linha["slug"]
        versao = int(linha["publicada_em"] or linha["atualizado_em"])
        if chave in self._og_cache and self._og_cache[chave][0] == versao:
            png = self._og_cache[chave][1]
        else:
            d = json.loads(linha["dados"] or "{}").get("publicado") or {}
            v2 = d.get("v2") or {}
            avatar = None
            mid = (v2.get("visual", {}).get("avatar") or {}).get("midia")
            if mid and M.id_valido(mid):
                try:
                    avatar = M.caminho(config.MIDIA_DIR, mid).read_bytes()
                except OSError:
                    avatar = None
            cor = V._cor((v2.get("visual", {}).get("cores") or {}).get("destaque"), P.cor_valida(d.get("cor")))
            fundo = V._cor((v2.get("visual", {}).get("fundo") or {}).get("cor"), "#1c1410")
            seo = v2.get("seo") or {}
            png = await asyncio.get_running_loop().run_in_executor(None, self._desenhar_og, seo.get("titulo") or d.get("titulo") or linha["slug"], seo.get("descricao") or d.get("bio") or "Página na VULPUS.", cor, fundo, avatar)
            if len(self._og_cache) > 200:
                self._og_cache.clear()
            self._og_cache[chave] = (versao, png)
        return web.Response(body=png, content_type="image/png", headers={"Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff", "Access-Control-Allow-Origin": "*",
                                                                          "Cross-Origin-Resource-Policy": "cross-origin"})

    # ------------------------------------------------------------------ selos
    async def selos_automaticos(self, linha: Any) -> set[str]:
        uid = int(linha["user_id"])
        achados: set[str] = set()
        casa = self.painel.guild()
        membro = casa.get_member(uid) if casa else None
        try:
            if membro is not None:
                if await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER:
                    achados.add("staff")
                if await eh_kitsune(self.bot, membro):
                    achados.add("kitsune")
                if membro.joined_at and (discord.utils.utcnow() - membro.joined_at).days >= 365:
                    achados.add("veterano")
        except Exception:
            log.warning("Falha ao calcular selos de %s", uid, exc_info=True)
        if linha["tipo"] == "parceiro" and linha["guild_id"]:
            p = await self.bot.banco.parceria_viva_do_servidor(int(linha["guild_id"]))
            if p is not None and p["status"] == "ativa":
                achados.add("mega-parceiro" if p["modalidade"] == "mega" else "parceiro")
        return achados

    async def medalhas(self, linha: Any) -> list[dict[str, Any]]:
        """Medalhas = cargos que a equipe configurou no /setup e que a pessoa TEM agora no Discord (se perder o cargo, perde a medalha)."""
        casa = self.painel.guild()
        membro = casa.get_member(int(linha["user_id"])) if casa else None
        if casa is None or membro is None:
            return []
        meus = {r.id for r in membro.roles}
        return [{"id": f"medalha-{m['role_id']}", "rotulo": m["rotulo"], "emoji": m["emoji"], "descricao": m["descricao"] or f"Medalha {m['rotulo']} da VULPUS.", "categoria": "medalha", "verificado": True}
                for m in await self.bot.banco.medalhas_listar(casa.id) if int(m["role_id"]) in meus]

    async def selos(self, linha: Any, v2: dict[str, Any]) -> list[dict[str, Any]]:
        b = v2.get("badges") or {}
        concedidos = await self.bot.banco.badges_da_pessoa(int(linha["user_id"]))
        lista = B.montar(await self.selos_automaticos(linha), concedidos, b.get("ocultos", []), b.get("mostrar", True))
        if b.get("mostrar", True):
            lista += [m for m in await self.medalhas(linha) if m["id"] not in set(b.get("ocultos", []))]
        if b.get("mostrar", True):
            lista += [{"id": f"proprio-{i}", "rotulo": x["texto"], "emoji": x["emoji"], "descricao": "Selo escrito pela própria pessoa (não verificado).", "categoria": "proprio", "verificado": False}
                      for i, x in enumerate(b.get("proprios", []))]
        return lista

    # ------------------------------------------------------------------ v2 público (mídias viram URLs; selos e mural)
    async def publico(self, v2: dict[str, Any], linha: Any) -> dict[str, Any]:
        banco = self.bot.banco
        mapa: dict[str, Any] = {}
        for ident in V.midias_usadas(v2):
            r = await banco.midia_obter(ident)
            if r is not None and int(r["user_id"]) == int(linha["user_id"]):
                mapa[ident] = {"url": self.url_midia(ident), "tipo": r["tipo"], "mime": r["mime"], "largura": int(r["largura"]), "altura": int(r["altura"])}
        out = {**v2, "midias": mapa, "selos": await self.selos(linha, v2), "url_qr": f"{url_painel()}/site/pagina/{linha['slug']}/qr.svg", "url_og": f"{url_painel()}/site/pagina/{linha['slug']}/og.png"}
        if v2.get("mostrar_visitas"):
            out["visitas"] = (await banco.estatisticas(linha["slug"], 7))["total_geral"]
        return out

    # ------------------------------------------------------------------ explorar e favoritos
    async def _cartao(self, linha: Any) -> dict[str, Any]:
        d = json.loads(linha["dados"] or "{}").get("publicado") or {}
        v2 = d.get("v2") or {}
        avatar = None
        mid = (v2.get("visual", {}).get("avatar") or {}).get("midia")
        if mid and (r := await self.bot.banco.midia_obter(mid)) is not None and int(r["user_id"]) == int(linha["user_id"]):
            avatar = self.url_midia(mid)
        galeria = next((f"{url_site()}/{f['arquivo']}" for f in self.p_fundos() if f["id"] == d.get("fundo")), None)
        return {"slug": linha["slug"], "tipo": linha["tipo"], "titulo": d.get("titulo") or linha["slug"], "bio": (d.get("bio") or "")[:140], "cor": (v2.get("visual", {}).get("cores") or {}).get("destaque") or d.get("cor") or "#e5731c",
                "avatar": avatar, "fundo": galeria, "layout": v2.get("layout", "classico"), "publicada_em": int(linha["publicada_em"] or 0), "curtidas": await self.bot.banco.favoritos_total(linha["slug"])}

    @staticmethod
    def p_fundos() -> list[dict[str, str]]:
        from site_api.paginas import FUNDOS

        return FUNDOS

    async def explorar(self, request: web.Request) -> web.Response:
        if not self.limite_explorar.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        q = " ".join(request.query.get("q", "").split())[:40]
        ordem = request.query.get("ordem", "novas")
        ordem = ordem if ordem in ("novas", "aleatorio", "destaques", "curtidas") else "novas"
        tipo = request.query.get("tipo", "")
        try:
            pag = max(0, int(request.query.get("p", "0")))
        except ValueError:
            pag = 0
        if q:  # busca no título, na bio e no endereço (não no JSON inteiro, senão "tema" casaria com tudo)
            achadas = []
            for l in await self.bot.banco.paginas_para_explorar("", ordem, 500, 0, tipo):
                c = await self._cartao(l)
                if q.lower() in f"{c['slug']} {c['titulo']} {c['bio']}".lower():
                    achadas.append(c)
            cartoes, tem_mais = achadas[pag * 24:(pag + 1) * 24], len(achadas) > (pag + 1) * 24
        else:
            linhas = await self.bot.banco.paginas_para_explorar("", ordem, 25, pag * 24, tipo)
            cartoes, tem_mais = [await self._cartao(l) for l in linhas[:24]], len(linhas) > 24
        resp = self.painel.json({"paginas": cartoes, "pagina": pag, "tem_mais": tem_mais})
        resp.headers["Cache-Control"] = "public, max-age=30" if ordem != "aleatorio" else "no-store"
        return resp

    async def visibilidade(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        linha, erro = await self._linha_do_dono(request, s, corpo)
        if erro:
            return erro
        quer = bool(corpo.get("publico"))
        if quer and linha["status"] != "publicada":
            return self._erro(400, "nao_publicada", "Publique a página antes de aparecer em Explorar.")
        await self.bot.banco.pagina_definir_publico(linha["slug"], quer)
        return self.painel.json({"ok": True, "publico": quer})

    async def favoritar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        linha = await self._linha_publica(str(corpo.get("slug", "")))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        if int(linha["user_id"]) == int(s["user_id"]):
            return self._erro(400, "propria", "Essa é a sua página.")
        fav = await self.bot.banco.favorito_alternar(int(s["user_id"]), linha["slug"])
        return self.painel.json({"favorito": fav, "curtida": fav, "total": await self.bot.banco.favoritos_total(linha["slug"])})

    async def favoritos(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        banco = self.bot.banco
        saida = []
        for slug in await banco.favoritos_da_pessoa(int(s["user_id"])):
            linha = await banco.pagina_publica(slug)
            if linha is not None:
                saida.append(await self._cartao(linha))
        return self.painel.json({"paginas": saida})

    async def sou_favorito(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        linha = await self._linha_publica(request.query.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        uid = int(s["user_id"])
        casa = self.painel.guild()
        membro = casa.get_member(uid) if casa else None
        equipe = membro is not None and await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER
        return self.painel.json({"curtida": linha["slug"] in await self.bot.banco.favoritos_da_pessoa(uid), "total": await self.bot.banco.favoritos_total(linha["slug"]), "favorito": linha["slug"] in await self.bot.banco.favoritos_da_pessoa(uid), "propria": uid == int(linha["user_id"]), "pode_moderar": uid == int(linha["user_id"]) or equipe})

    # ------------------------------------------------------------------ mural
    def _mural_saida(self, r: Any) -> dict[str, Any]:
        return {"id": int(r["id"]), "autor": r["autor_nome"], "texto": r["texto"], "em": int(r["criado_em"])}

    async def mural_ler(self, request: web.Request) -> web.Response:
        if not self.limite_midia.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        v2 = (json.loads(linha["dados"] or "{}").get("publicado") or {}).get("v2") or {}
        ativo = bool((v2.get("mural") or {}).get("ativo"))
        msgs = await self.bot.banco.mural_lista(linha["slug"]) if ativo else []
        return self.painel.json({"ativo": ativo, "mensagens": [self._mural_saida(r) for r in msgs]})

    async def mural_enviar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        uid = int(s["user_id"])
        if not self.limite_mural.permitir(f"u{uid}"):
            return self._erro(429, "muitos_pedidos", "Calma: muitas mensagens seguidas.")
        linha = await self._linha_publica(str(corpo.get("slug", "")))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        v2 = (json.loads(linha["dados"] or "{}").get("publicado") or {}).get("v2") or {}
        if not (v2.get("mural") or {}).get("ativo"):
            return self._erro(403, "mural_fechado", "Essa página não tem mural.")
        texto = " ".join(str(corpo.get("texto", "")).split())
        if len(texto) < 2:
            return self._erro(400, "texto_curto", "Escreva uma mensagem.")
        if len(texto) > MURAL_LIMITE_TEXTO:
            return self._erro(400, "texto_longo", f"No máximo {MURAL_LIMITE_TEXTO} caracteres.")
        if _RE_LINK.search(texto) or any(p in texto.lower() for p in P.PALAVRAS_BLOQUEADAS):
            return self._erro(400, "texto_bloqueado", "O mural não aceita links, menções em massa nem conteúdo de golpe.")
        banco = self.bot.banco
        agora = int(time.time())
        if await banco.mural_recente_do_autor(linha["slug"], uid, agora - MURAL_ESPERA_S):
            return self._erro(429, "espere", f"Espere {MURAL_ESPERA_S} segundos entre mensagens.")
        if await banco.mural_recente_do_autor(linha["slug"], uid, agora - 86400) >= MURAL_POR_DIA:
            return self._erro(429, "limite_dia", f"Você já deixou {MURAL_POR_DIA} recados hoje nessa página.")
        await banco.mural_add(linha["slug"], uid, str(s["nome"]), texto)
        return self.painel.json({"mensagens": [self._mural_saida(r) for r in await banco.mural_lista(linha["slug"])]})

    async def mural_apagar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        linha = await self._linha_publica(request.query.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        uid = int(s["user_id"])
        casa = self.painel.guild()
        membro = casa.get_member(uid) if casa else None
        equipe = membro is not None and await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER
        if uid != int(linha["user_id"]) and not equipe:
            return self._erro(403, "sem_permissao", "Só a dona ou o dono da página (ou a equipe) pode apagar recados.")
        try:
            mid = int(request.query.get("id", "0"))
        except ValueError:
            mid = 0
        if not await self.bot.banco.mural_ocultar(mid, linha["slug"]):
            return self._erro(404, "nao_achei", "Recado não encontrado.")
        return self.painel.json({"ok": True})

    # ------------------------------------------------------------------ SEO: sitemap das páginas que pediram para ser indexadas
    async def sitemap(self, request: web.Request) -> web.Response:
        if not self.limite_explorar.permitir(self.painel.ip(request)):
            return web.Response(status=429, text="Muitos pedidos.")
        urls = []
        for l in await self.bot.banco.paginas_para_explorar("", "novas", 500, 0, ""):
            v2 = (json.loads(l["dados"] or "{}").get("publicado") or {}).get("v2") or {}
            if (v2.get("seo") or {}).get("indexavel"):
                urls.append(f"<url><loc>{url_painel()}/p/{quote(l['slug'])}</loc></url>")
        corpo = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(urls) + "</urlset>"
        return web.Response(text=corpo, content_type="application/xml", headers={"Cache-Control": "public, max-age=600", "X-Content-Type-Options": "nosniff"})


def registrar(app: web.Application, base: "Paginas") -> PaginasV2:
    v = PaginasV2(base)
    pre = v.painel.preflight
    app.add_routes([
        web.post("/painel/api/pagina/midia", v.midia_enviar),
        web.get("/painel/api/pagina/midia", v.midia_listar),
        web.put("/painel/api/pagina/midia/{id}", v.midia_editar),
        web.post("/painel/api/pagina/midia/{id}/substituir", v.midia_substituir),
        web.delete("/painel/api/pagina/midia/{id}", v.midia_apagar),
        web.get("/site/midia/{id}", v.midia_ver),
        web.post("/site/pagina/{slug}/visita", v.visita),
        web.post("/site/pagina/{slug}/clique", v.clique),
        web.get("/painel/api/pagina/estatisticas", v.estatisticas),
        web.get("/painel/api/pagina/enderecos", v.enderecos),
        web.post("/painel/api/pagina/enderecos", v.endereco_novo),
        web.delete("/painel/api/pagina/enderecos", v.endereco_apagar),
        web.post("/painel/api/pagina/enderecos/principal", v.endereco_principal),
        web.get("/site/pagina/{slug}/qr.svg", v.qr),
        web.get("/site/pagina/{slug}/og.png", v.og_imagem),
        web.get("/site/explorar", v.explorar),
        web.put("/painel/api/pagina/visibilidade", v.visibilidade),
        web.post("/painel/api/pagina/favoritar", v.favoritar),
        web.post("/painel/api/pagina/musica/link", v.musica_link),
        web.get("/painel/api/pagina/favoritos", v.favoritos),
        web.get("/painel/api/pagina/favorito", v.sou_favorito),
        web.get("/site/pagina/{slug}/mural", v.mural_ler),
        web.post("/painel/api/pagina/mural", v.mural_enviar),
        web.delete("/painel/api/pagina/mural", v.mural_apagar),
        web.get("/site/paginas-sitemap.xml", v.sitemap),
        web.options("/site/midia/{qualquer:.*}", pre),
    ])
    return v
