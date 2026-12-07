"""API do site da VULPUS (etapa 1: login com Discord e "Minha conta"). As PÁGINAS ficam no repositório do site (SiteMine, página
/conta/); o bot só faz o login e entrega os dados, porque é aqui que moram o perfil, o vínculo, as punições, as permissões e a auditoria.

Site e bot estão em endereços diferentes (dois serviços do Railway, que o navegador trata como sites diferentes), então a sessão NÃO usa
cookie: o login devolve um token de sessão para o site, que o guarda e manda no cabeçalho `Authorization: Bearer`. Assim:
  * não há cookie de terceiros (que o Safari e outros bloqueiam) nem risco de CSRF (o navegador não manda o token sozinho);
  * o token viaja no fragmento da URL (#sessao=...), que nunca vai para servidor nenhum nem para o Referer, e o site o tira da barra na hora;
  * o site cria um número aleatório antes do login e só aceita o token se ele voltar igual (ninguém "loga" outra pessoa na conta dele);
  * no banco fica só o hash do token; validade de 7 dias; "sair de todos os aparelhos" apaga tudo;
  * o Discord dá só o escopo `identify` (sem e-mail); o token do Discord é usado uma vez e descartado;
  * cargos e permissões vêm do Discord pelo bot, nunca do navegador; CORS só para o endereço do site; limite de pedidos por IP.

Configuração (Railway do bot): DISCORD_CLIENT_SECRET (obrigatória: Developer Portal › OAuth2), DISCORD_CLIENT_ID (padrão: id do
aplicativo), PAINEL_URL (endereço público do bot; padrão no config) e MC_SITE_URL (endereço do site; já existe no config). A URL de retorno
`<PAINEL_URL>/painel/callback` precisa estar em OAuth2 › Redirects.
"""
from __future__ import annotations

import logging
import os
import re
import secrets
import time
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import urlencode, urlparse

import aiohttp
import discord
from aiohttp import web

import config
from utils.helpers import nivel_por_xp, rank_do_nivel

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.painel")

VALIDADE_S = 7 * 86400
DISCORD_API = "https://discord.com/api/v10"
NOMES_NIVEL = {0: "Membro", 1: "Helper", 2: "Staff", 3: "Admin"}
_NONCE = re.compile(r"^[A-Za-z0-9_-]{16,64}$")
# o que uma sessão de VISITANTE (entrou pelo portal do parceiro sem ser membro da VULPUS) pode chamar
ROTAS_DE_VISITANTE = ("/painel/api/parceiros/", "/painel/api/pagina/", "/painel/api/kiza/", "/painel/api/sair")


def url_painel() -> str:
    return (os.getenv("PAINEL_URL") or config.PAINEL_URL_PADRAO).rstrip("/")


def url_site() -> str:
    return (os.getenv("MC_SITE_URL") or config.MC_SITE_URL).rstrip("/")


def origem_site() -> str:
    u = urlparse(url_site())
    return f"{u.scheme}://{u.netloc}"


class Limitador:
    """Limite simples por chave (IP): `maximo` pedidos por `janela_s`. Puro, testável."""

    def __init__(self, maximo: int, janela_s: float) -> None:
        self.maximo, self.janela = maximo, janela_s
        self._marcas: dict[str, list[float]] = {}

    def permitir(self, chave: str, agora: Optional[float] = None) -> bool:
        agora = time.monotonic() if agora is None else agora
        l = [t for t in self._marcas.get(chave, []) if agora - t < self.janela]
        if len(l) >= self.maximo:
            self._marcas[chave] = l
            return False
        l.append(agora)
        self._marcas[chave] = l
        if len(self._marcas) > 5000:
            self._marcas = {k: v for k, v in self._marcas.items() if v and agora - v[-1] < self.janela}
        return True


MANAGE_GUILD = 0x20
ADMINISTRATOR = 0x8


def servidores_gerenciados(guilds: list[dict[str, Any]]) -> list[tuple[int, str, str, bool]]:
    """(id, nome, ícone, gerencia) a partir de /users/@me/guilds. Gerencia = dono, Administrador ou Gerenciar Servidor."""
    saida: list[tuple[int, str, str, bool]] = []
    for g in guilds[:200]:
        try:
            gid = int(g["id"])
            perms = int(g.get("permissions") or 0)
        except (KeyError, TypeError, ValueError):
            continue
        icone = f"https://cdn.discordapp.com/icons/{gid}/{g['icon']}.png?size=128" if g.get("icon") else ""
        saida.append((gid, str(g.get("name") or "")[:100], icone, bool(g.get("owner")) or bool(perms & (MANAGE_GUILD | ADMINISTRATOR))))
    return saida


def avatar_url(usuario: dict[str, Any]) -> str:
    uid, av = str(usuario.get("id", "")), usuario.get("avatar")
    if av:
        return f"https://cdn.discordapp.com/avatars/{uid}/{av}.png?size=128"
    try:
        indice = (int(uid) >> 22) % 6
    except ValueError:
        indice = 0
    return f"https://cdn.discordapp.com/embed/avatars/{indice}.png"


async def montar_conta(bot: "Kiza", guild: discord.Guild, user_id: int, nome: str, avatar: str) -> dict[str, Any]:
    """Tudo o que a pessoa vê em "Minha conta". Só dados dela mesma; nada de outros jogadores."""
    from utils.permissoes import nivel_do_membro

    banco = bot.banco
    membro = guild.get_member(user_id)
    perfil = await banco.obter_perfil(guild.id, user_id)
    nivel, xp_no, xp_prox = nivel_por_xp(int(perfil["xp"]))
    emoji_rank, rank = rank_do_nivel(nivel)
    vinculo = await banco.mc_vinculo_de_usuario(guild.id, user_id)
    mc: dict[str, Any] = {"vinculado": False}
    duelos = abates = None
    restricao = None
    if vinculo is not None:
        tempo = await banco.mc_tempo_de(guild.id, str(vinculo["mc_nome"]))
        mc = {
            "vinculado": True, "nick": vinculo["mc_nome"], "desde": int(vinculo["vinculado_em"]),
            "tempo_total_s": int(tempo["total_s"]) if tempo else 0, "maior_sessao_s": int(tempo["maior_s"]) if tempo else 0,
        }
        d = await banco.duelo_de_jogador(guild.id, str(vinculo["mc_id"]), str(vinculo["mc_nome"]))
        if d is not None:
            duelos = {"divisao": d["divisao"], "elo": int(d["elo"]), "v": int(d["v"]), "d": int(d["d"])}
        a = await banco.abates_de(guild.id, str(vinculo["mc_nome"]))
        if a is not None:
            abates = {"kills": int(a["kills"]), "mortes": int(a["mortes"])}
        ban = await banco.ban_ativo_de(guild.id, user_id=user_id, mc_id=str(vinculo["mc_id"]), nome=str(vinculo["mc_nome"]))
        if ban is not None:
            restricao = {
                "tipo": "suspensao" if ban["preventiva"] else ban["tipo"], "motivo": ban["motivo"], "desde": int(ban["criado_em"]),
                "ate": int(ban["expira_em"]) or None,
            }
    casos = [
        {"numero": int(c["numero"]), "tipo": c["tipo"], "motivo": c["motivo"], "ativo": bool(c["ativo"]), "quando": int(c["criado_em"]), "duracao_s": c["duracao_s"]}
        for c in await banco.casos_do_alvo(guild.id, user_id, 20)
        if c["tipo"] not in ("limpar",)
    ]
    nivel_equipe = await nivel_do_membro(bot, membro) if isinstance(membro, discord.Member) else 0
    cargos = [{"nome": r.name, "cor": f"#{r.color.value:06x}" if r.color.value else ""} for r in reversed(membro.roles[1:])][:12] if membro else []
    return {
        "usuario": {"id": str(user_id), "nome": (membro.display_name if membro else nome), "avatar": avatar},
        "servidor": {"membro": membro is not None, "equipe": NOMES_NIVEL.get(nivel_equipe, "Membro"), "cargos": cargos, "desde": int(membro.joined_at.timestamp()) if membro and membro.joined_at else None},
        "perfil": {
            "caudas": int(perfil["saldo"]), "xp": int(perfil["xp"]), "nivel": nivel, "xp_no_nivel": xp_no, "xp_para_proximo": xp_prox,
            "rank": rank, "rank_emoji": emoji_rank, "sequencia_daily": int(perfil["daily_streak"]),
        },
        "minecraft": mc,
        "duelos": duelos,
        "abates": abates,
        "punicoes": casos,
        "restricao": restricao,
        "privacidade": {"publico": await banco.site_publico(guild.id, user_id)},
    }


class Painel:
    """As rotas da API do site. Uma instância por bot."""

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.limite_api = Limitador(90, 60)
        self.limite_login = Limitador(12, 60)
        self._estados: dict[str, tuple[float, str]] = {}  # state do Discord → (validade, número do site)

    # ------------------------------------------------------------------ utilidades
    @staticmethod
    def ip(request: web.Request) -> str:
        return (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "?")[:64]

    def guild(self) -> Optional[discord.Guild]:
        ponte = self.bot.get_cog("Ponte")
        gid = ponte.guild_id() if ponte is not None else (self.bot.guilds[0].id if self.bot.guilds else None)  # type: ignore[attr-defined]
        return self.bot.get_guild(gid) if gid else None

    @staticmethod
    def cors() -> dict[str, str]:
        return {
            "Access-Control-Allow-Origin": origem_site(), "Access-Control-Allow-Headers": "Authorization, Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS", "Access-Control-Max-Age": "600", "Vary": "Origin",
        }

    def json(self, dados: Any, status: int = 200) -> web.Response:
        return web.json_response(dados, status=status, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", **self.cors()})

    @staticmethod
    def token(request: web.Request) -> str:
        cab = request.headers.get("Authorization", "")
        return cab[7:].strip() if cab.startswith("Bearer ") else ""

    async def sessao(self, request: web.Request) -> Optional[Any]:
        t = self.token(request)
        s = await self.bot.banco.sessao_obter(t)
        if s is not None and s["csrf"] == "visitante" and not request.path.startswith(ROTAS_DE_VISITANTE):
            return None  # quem entrou só pelo portal (não é membro da VULPUS) vê apenas o portal e as páginas, nunca o resto da API
        if s is not None:
            await self.bot.banco.sessao_tocar(t)
        return s

    async def preflight(self, request: web.Request) -> web.Response:
        return web.Response(status=204, headers=self.cors())

    async def raiz(self, request: web.Request) -> web.StreamResponse:
        raise web.HTTPFound(f"{url_site()}/conta/")

    # ------------------------------------------------------------------ login
    async def login(self, request: web.Request) -> web.StreamResponse:
        if not self.limite_login.permitir(self.ip(request)):
            raise web.HTTPFound(f"{url_site()}/conta/?erro=muitas_tentativas")
        cliente = os.getenv("DISCORD_CLIENT_ID") or str(self.bot.application_id or "")
        if not cliente or not os.getenv("DISCORD_CLIENT_SECRET"):
            raise web.HTTPFound(f"{url_site()}/conta/?erro=nao_configurado")
        numero = request.query.get("n", "")
        if not _NONCE.match(numero):
            raise web.HTTPFound(f"{url_site()}/conta/?erro=login")
        portal = request.query.get("portal") == "1"  # login do Portal do parceiro: pede também a lista de servidores e aceita quem não é membro
        estado = secrets.token_urlsafe(24)
        agora = time.monotonic()
        self._estados = {k: v for k, v in self._estados.items() if v[0] > agora}
        self._estados[estado] = (agora + 600, numero, portal)
        url = "https://discord.com/oauth2/authorize?" + urlencode(
            {"client_id": cliente, "response_type": "code", "redirect_uri": f"{url_painel()}/painel/callback", "scope": "identify guilds" if portal else "identify", "state": estado, "prompt": "none"}
        )
        raise web.HTTPFound(url)

    async def callback(self, request: web.Request) -> web.StreamResponse:
        estado = request.query.get("state", "")
        codigo = request.query.get("code", "")
        valido, numero, portal = self._estados.pop(estado, (0.0, "", False))
        base = f"{url_site()}/parceiros/portal/" if portal else f"{url_site()}/conta/"
        if not estado or not codigo or valido < time.monotonic():
            raise web.HTTPFound(f"{base}?erro=login")
        guild = self.guild()
        if guild is None:
            raise web.HTTPFound(f"{base}?erro=servidor")
        try:
            usuario = await self._trocar_codigo(codigo, guilds=portal)
        except Exception:
            log.warning("Login do painel falhou na troca do código", exc_info=True)
            raise web.HTTPFound(f"{base}?erro=discord")
        uid = int(usuario["id"])
        membro = guild.get_member(uid) is not None
        if not membro and not portal:
            raise web.HTTPFound(f"{url_site()}/conta/?erro=nao_membro")
        token = secrets.token_urlsafe(32)
        nome = str(usuario.get("global_name") or usuario.get("username") or uid)
        if portal:
            await self.bot.banco.ug_salvar(uid, servidores_gerenciados(usuario.get("_guilds") or []))
        await self.bot.banco.sessao_criar(token, guild.id, uid, nome, avatar_url(usuario), "-" if membro else "visitante", VALIDADE_S)
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=uid, ator_nome=nome, acao="painel_login", alvo_tipo="site", depois=self.ip(request)[:20])
        # fragmento (#): não vai a servidor nenhum nem ao Referer; o site confere o número e tira da barra na hora
        raise web.HTTPFound(f"{base}#" + urlencode({"sessao": token, "n": numero}))

    async def _trocar_codigo(self, codigo: str, guilds: bool = False) -> dict[str, Any]:
        cliente = os.getenv("DISCORD_CLIENT_ID") or str(self.bot.application_id or "")
        dados = {
            "grant_type": "authorization_code", "code": codigo, "redirect_uri": f"{url_painel()}/painel/callback",
            "client_id": cliente, "client_secret": os.getenv("DISCORD_CLIENT_SECRET", ""),
        }
        timeout = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(f"{DISCORD_API}/oauth2/token", data=dados, headers={"Content-Type": "application/x-www-form-urlencoded"}) as r:
                r.raise_for_status()
                acesso = (await r.json())["access_token"]
            async with s.get(f"{DISCORD_API}/users/@me", headers={"Authorization": f"Bearer {acesso}"}) as r:
                r.raise_for_status()
                usuario = await r.json()
            if guilds:  # só no login do portal; o token do Discord continua sendo usado uma vez e descartado
                async with s.get(f"{DISCORD_API}/users/@me/guilds", headers={"Authorization": f"Bearer {acesso}"}) as r:
                    r.raise_for_status()
                    usuario["_guilds"] = await r.json()
            return usuario

    # ------------------------------------------------------------------ API
    async def eu(self, request: web.Request) -> web.Response:
        if not self.limite_api.permitir(self.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao", "login_configurado": bool(os.getenv("DISCORD_CLIENT_SECRET"))}, 401)
        guild = self.guild()
        if guild is None:
            return self.json({"ok": False, "erro": "servidor"}, 503)
        conta = await montar_conta(self.bot, guild, int(s["user_id"]), s["nome"], s["avatar"])
        return self.json({"ok": True, **conta})

    async def privacidade(self, request: web.Request) -> web.Response:
        if not self.limite_api.permitir(self.ip(request)):
            return self.json({"ok": False, "erro": "muitos_pedidos"}, 429)
        s = await self.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        try:
            corpo = await request.json()
            publico = corpo.get("publico") if isinstance(corpo, dict) else None
        except Exception:
            publico = None
        if not isinstance(publico, bool):
            return self.json({"ok": False, "erro": "pedido_invalido"}, 400)
        await self.bot.banco.site_definir_publico(int(s["guild_id"]), int(s["user_id"]), publico)
        await self.bot.banco.auditar(int(s["guild_id"]), ator_tipo="discord", ator_id=s["user_id"], ator_nome=s["nome"], acao="painel_privacidade", alvo_tipo="site", depois="público" if publico else "privado")
        return self.json({"ok": True, "publico": publico})

    async def sair(self, request: web.Request) -> web.Response:
        s = await self.sessao(request)
        if s is None:
            return self.json({"ok": False, "erro": "sem_sessao"}, 401)
        if request.query.get("todos") == "1":
            await self.bot.banco.sessoes_encerrar_de(int(s["user_id"]))
        else:
            await self.bot.banco.sessao_encerrar(self.token(request))
        return self.json({"ok": True})


def registrar(app: web.Application, bot: "Kiza") -> Painel:
    p = Painel(bot)
    app.add_routes(
        [
            web.get("/painel", p.raiz),
            web.get("/painel/", p.raiz),
            web.get("/painel/login", p.login),
            web.get("/painel/callback", p.callback),
            web.get("/painel/api/eu", p.eu),
            web.post("/painel/api/privacidade", p.privacidade),
            web.post("/painel/api/sair", p.sair),
            web.options("/painel/api/{qualquer}", p.preflight),
        ]
    )
    from site_api import comunidade

    p.comunidade = comunidade.registrar(app, bot, p)
    from site_api import talentos

    p.talentos = talentos.registrar(app, bot, p)
    from site_api import parceiros

    p.parceiros = parceiros.registrar(app, bot, p)

    from site_api import portal

    p.portal = portal.registrar(app, bot, p)

    from site_api import paginas

    p.paginas = paginas.registrar(app, bot, p)

    from site_api import painel_kiza

    p.kiza = painel_kiza.registrar(app, bot, p)

    from site_api import instagram

    p.instagram = instagram.registrar(app, bot)

    from site_api import aventura

    p.aventura = aventura.registrar(app, bot, p)
    return p
