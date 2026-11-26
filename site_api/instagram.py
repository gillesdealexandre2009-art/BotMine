"""Rotas do login do Instagram (fora do /painel): `/instagram/entrar` leva a pessoa ao login do Instagram e `/instagram/callback` recebe a volta.
O endereço `<PAINEL_URL>/instagram/callback` precisa estar em "OAuth redirect URIs" do app do Instagram (Meta for Developers).
Nada de segredo aparece na página: ela só diz se deu certo."""
from __future__ import annotations

import html
import logging
import os
from typing import TYPE_CHECKING

from aiohttp import web

import textos_instagram as T
from site_api import url_painel
from utils import instagram_api as API

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.site_instagram")

PAGINA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Instagram · Vulpus</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#241a12;color:#fbeed6;font:18px/1.5 system-ui,sans-serif}
main{max-width:30rem;margin:1rem;padding:2rem;border-radius:1rem;background:#3a2a1c;box-shadow:0 8px 30px #0008;text-align:center}
h1{margin:.2rem 0 1rem;font-size:1.5rem;color:#ff9a3c}p{margin:.5rem 0}</style></head>
<body><main><h1>%(titulo)s</h1><p>%(texto)s</p><p>Você já pode fechar esta página e voltar ao Discord.</p></main></body></html>"""


def pagina(titulo: str, texto: str, status: int = 200) -> web.Response:
    corpo = PAGINA % {"titulo": html.escape(titulo), "texto": html.escape(texto.replace("**", "").replace("`", ""))}
    return web.Response(text=corpo, status=status, content_type="text/html", headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


class SiteInstagram:
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def entrar(self, request: web.Request) -> web.StreamResponse:
        state = request.query.get("s", "")
        app_id = os.getenv("INSTAGRAM_APP_ID", "").strip()
        if not app_id or not state or await self.bot.banco.insta_oauth_ler(state) is None:
            return pagina("Link inválido", T.STATE_INVALIDO, 400)
        raise web.HTTPFound(API.url_autorizacao(app_id, f"{url_painel()}/instagram/callback", state))

    async def callback(self, request: web.Request) -> web.Response:
        state = request.query.get("state", "")
        if request.query.get("error"):  # a pessoa cancelou ou o Instagram recusou
            await self.bot.banco.insta_oauth_consumir(state)
            return pagina("Conexão cancelada", T.CANCELOU)
        dono = await self.bot.banco.insta_oauth_consumir(state)
        codigo = request.query.get("code", "")
        if dono is None or not codigo:
            return pagina("Link inválido", T.STATE_INVALIDO, 400)
        cog = self.bot.get_cog("Instagram")
        if cog is None:
            return pagina("Indisponível", T.AUTO_DESLIGADO_SERVIDOR, 503)
        guild_id, user_id = dono
        ok, mensagem = await cog.conectar_conta(guild_id, user_id, codigo)
        if ok:
            guild = self.bot.get_guild(guild_id)
            membro = guild.get_member(user_id) if guild else None
            if membro is not None:
                try:
                    await membro.send(mensagem)
                except Exception:  # DM fechada: a página já avisou
                    pass
        return pagina("Instagram conectado" if ok else "Não deu certo", mensagem, 200 if ok else 400)


def registrar(app: web.Application, bot: "Kiza") -> SiteInstagram:
    s = SiteInstagram(bot)
    app.add_routes([web.get("/instagram/entrar", s.entrar), web.get("/instagram/callback", s.callback)])
    return s
