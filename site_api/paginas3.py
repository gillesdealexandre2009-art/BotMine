"""Páginas v2 (parte 2): widgets com dados reais (busca no servidor, com cache), modelos da comunidade, selos e a lista de recursos do editor.

Os widgets nunca mandam o navegador do visitante falar com terceiros: o servidor busca em endereços FIXOS (a configuração só entra como parâmetro codificado),
guarda em cache por alguns minutos e devolve só os campos que a página mostra. Se o serviço de fora falhar, o widget diz "indisponível" (nada de dado inventado).
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
import time
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote

import aiohttp
from aiohttp import web

import config
from site_api import Limitador, url_painel, url_site
from utils import badges as B
from utils import midia as M
from utils import modelos as MD
from utils import modelos_oficiais as MO
from utils import pagina_v2 as V
from utils import portal as P

if TYPE_CHECKING:  # pragma: no cover
    from site_api.paginas import Paginas
    from site_api.paginas2 import PaginasV2

log = logging.getLogger("kiza.paginas3")

WMO = {0: ("Céu limpo", "☀️"), 1: ("Quase limpo", "🌤️"), 2: ("Parcialmente nublado", "⛅"), 3: ("Nublado", "☁️"), 45: ("Neblina", "🌫️"), 48: ("Neblina", "🌫️"), 51: ("Garoa fraca", "🌦️"),
       53: ("Garoa", "🌦️"), 55: ("Garoa forte", "🌧️"), 61: ("Chuva fraca", "🌧️"), 63: ("Chuva", "🌧️"), 65: ("Chuva forte", "🌧️"), 71: ("Neve fraca", "🌨️"), 73: ("Neve", "🌨️"),
       75: ("Neve forte", "❄️"), 80: ("Pancadas de chuva", "🌦️"), 81: ("Pancadas fortes", "🌧️"), 82: ("Pancadas violentas", "⛈️"), 95: ("Tempestade", "⛈️"), 96: ("Tempestade com granizo", "⛈️"),
       99: ("Tempestade com granizo", "⛈️")}
TTL = {"clima": 900, "github": 600, "roblox": 900, "youtube": 900, "discord_servidor": 600, "discord_presenca": 30, "lastfm": 60, "minecraft": 60, "visitas": 60}
ESTATICOS = ("relogio", "sobre", "projetos", "habilidades")
MAX_MODELOS_POR_PESSOA = 20
UA = "VULPUS-Paginas/1.0 (+https://github.com/Luzdoluar-br)"


class Indisponivel(Exception):
    """O serviço de fora não respondeu direito. A mensagem vai para a página (sem detalhe técnico)."""

    def __init__(self, motivo: str = "indisponivel", mensagem: str = "Serviço indisponível no momento.") -> None:
        super().__init__(mensagem)
        self.motivo, self.mensagem = motivo, mensagem


def recursos_widgets() -> list[dict[str, Any]]:
    tem_lastfm = bool(os.getenv("LASTFM_API_KEY"))
    nomes = {"relogio": "Relógio com fuso", "clima": "Clima da sua cidade", "github": "Perfil do GitHub", "roblox": "Perfil do Roblox", "youtube": "Últimos vídeos do YouTube",
             "discord_servidor": "Servidor do Discord (membros e online)", "discord_presenca": "Status do Discord / jogando / Spotify", "lastfm": "Last.fm (ouvindo agora)", "minecraft": "Cartão do Minecraft",
             "sobre": "Sobre mim", "projetos": "Projetos", "habilidades": "Habilidades", "visitas": "Contador de visitas"}
    avisos = {"discord_presenca": "Usa o Lanyard (serviço gratuito): para funcionar, entre uma vez no servidor discord.gg/lanyard com a mesma conta do Discord."}
    return [{"tipo": t, "rotulo": nomes[t], "disponivel": t != "lastfm" or tem_lastfm, "aviso": avisos.get(t) or (None if t != "lastfm" or tem_lastfm else "A VULPUS ainda não configurou a chave do Last.fm."),
             "estatico": t in ESTATICOS} for t in V.TIPOS_WIDGET]


class PaginasV3:
    def __init__(self, base: "Paginas", v2: "PaginasV2") -> None:
        self.p, self.v2, self.bot, self.painel = base, v2, base.bot, base.painel
        self.limite_widget = Limitador(90, 60)
        self._cache: dict[str, tuple[float, Any]] = {}
        self._oficiais_ok = False

    def _erro(self, status: int, erro: str, msg: str, **extra: Any) -> web.Response:
        return self.p._erro(status, erro, msg, **extra)

    # ------------------------------------------------------------------ busca externa (sobrescrita nos testes)
    async def _http(self, url: str, params: Optional[dict[str, str]] = None, headers: Optional[dict[str, str]] = None, metodo: str = "GET", json_corpo: Any = None, texto: bool = False) -> Any:
        cab = {"User-Agent": UA, "Accept": "application/json", **(headers or {})}
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6), headers=cab) as sessao:
                async with sessao.request(metodo, url, params=params, json=json_corpo, allow_redirects=False) as r:
                    if r.status == 404:
                        raise Indisponivel("nao_achei", "Não encontrei esse perfil.")
                    if r.status == 429 or r.status == 403:
                        raise Indisponivel("limite", "O serviço pediu para esperar um pouco. Tente de novo mais tarde.")
                    if r.status >= 300:
                        raise Indisponivel()
                    bruto = await r.content.read(400_000)
        except Indisponivel:
            raise
        except Exception:
            raise Indisponivel()
        txt = bruto.decode("utf-8", "replace")
        if texto:
            return txt
        try:
            return json.loads(txt)
        except ValueError:
            raise Indisponivel()

    def _guardado(self, chave: str, ttl: int) -> Optional[Any]:
        v = self._cache.get(chave)
        return v[1] if v and v[0] > time.monotonic() else None

    def _guardar(self, chave: str, ttl: int, dados: Any) -> None:
        if len(self._cache) > 1500:
            self._cache = {k: v for k, v in self._cache.items() if v[0] > time.monotonic()}
        self._cache[chave] = (time.monotonic() + ttl, dados)

    # ------------------------------------------------------------------ cada widget
    async def _clima(self, c: dict[str, Any]) -> dict[str, Any]:
        geo = self._guardado("geo:" + c["cidade"].lower(), 0)
        if geo is None:
            r = await self._http("https://geocoding-api.open-meteo.com/v1/search", {"name": c["cidade"], "count": "1", "language": "pt", "format": "json"})
            achados = (r or {}).get("results") or []
            if not achados:
                raise Indisponivel("nao_achei", "Não encontrei essa cidade.")
            geo = achados[0]
            self._guardar("geo:" + c["cidade"].lower(), 86400, geo)
        r = await self._http("https://api.open-meteo.com/v1/forecast", {"latitude": str(geo["latitude"]), "longitude": str(geo["longitude"]), "current": "temperature_2m,weather_code,wind_speed_10m,is_day",
                                                                       "temperature_unit": "fahrenheit" if c["unidade"] == "f" else "celsius", "timezone": "auto"})
        atual = (r or {}).get("current") or {}
        if "temperature_2m" not in atual:
            raise Indisponivel()
        desc, emoji = WMO.get(int(atual.get("weather_code", 0)), ("Tempo variável", "🌡️"))
        return {"cidade": geo.get("name"), "pais": geo.get("country"), "temperatura": round(float(atual["temperature_2m"])), "unidade": "F" if c["unidade"] == "f" else "C", "descricao": desc, "emoji": emoji,
                "vento_kmh": round(float(atual.get("wind_speed_10m", 0))), "dia": bool(atual.get("is_day", 1)), "fonte": "Open-Meteo"}

    async def _github(self, c: dict[str, Any]) -> dict[str, Any]:
        u = quote(c["usuario"], safe="")
        cab = {"Accept": "application/vnd.github+json"}
        if os.getenv("GITHUB_TOKEN"):
            cab["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        perfil = await self._http(f"https://api.github.com/users/{u}", headers=cab)
        repos = await self._http(f"https://api.github.com/users/{u}/repos", {"sort": "pushed", "per_page": "5", "type": "owner"}, headers=cab)
        return {"usuario": perfil.get("login"), "nome": perfil.get("name"), "avatar": perfil.get("avatar_url"), "bio": (perfil.get("bio") or "")[:200], "seguidores": perfil.get("followers"),
                "seguindo": perfil.get("following"), "repos_publicos": perfil.get("public_repos"), "url": perfil.get("html_url"),
                "repos": [{"nome": r.get("name"), "estrelas": r.get("stargazers_count"), "linguagem": r.get("language"), "url": r.get("html_url"), "descricao": (r.get("description") or "")[:100]} for r in (repos or [])[:5] if not r.get("fork")]}

    async def _roblox(self, c: dict[str, Any]) -> dict[str, Any]:
        r = await self._http("https://users.roblox.com/v1/usernames/users", metodo="POST", json_corpo={"usernames": [c["usuario"]], "excludeBannedUsers": True})
        achado = ((r or {}).get("data") or [None])[0]
        if not achado:
            raise Indisponivel("nao_achei", "Não encontrei esse usuário do Roblox.")
        uid = int(achado["id"])
        perfil = await self._http(f"https://users.roblox.com/v1/users/{uid}")
        try:
            amigos = (await self._http(f"https://friends.roblox.com/v1/users/{uid}/friends/count")).get("count")
        except Indisponivel:
            amigos = None
        return {"usuario": perfil.get("name"), "nome_exibicao": perfil.get("displayName"), "descricao": (perfil.get("description") or "")[:200], "amigos": amigos, "criado_em": (perfil.get("created") or "")[:10],
                "url": f"https://www.roblox.com/users/{uid}/profile"}

    async def _youtube(self, c: dict[str, Any]) -> dict[str, Any]:
        xml = await self._http("https://www.youtube.com/feeds/videos.xml", {"channel_id": c["canal_id"]}, texto=True)
        canal = re.search(r"<title>(.*?)</title>", xml, re.S)
        videos = []
        for e in re.findall(r"<entry>(.*?)</entry>", xml, re.S)[:4]:
            vid = re.search(r"<yt:videoId>([\w-]{11})</yt:videoId>", e)
            tit = re.search(r"<title>(.*?)</title>", e, re.S)
            pub = re.search(r"<published>(.*?)</published>", e)
            if vid and tit:
                videos.append({"id": vid.group(1), "titulo": html.unescape(tit.group(1))[:100], "publicado": (pub.group(1) if pub else "")[:10], "thumb": f"https://i.ytimg.com/vi/{vid.group(1)}/mqdefault.jpg",
                               "url": f"https://www.youtube.com/watch?v={vid.group(1)}"})
        if not videos:
            raise Indisponivel("nao_achei", "Esse canal não tem vídeos públicos ou não existe.")
        return {"canal": html.unescape(canal.group(1))[:80] if canal else "", "videos": videos, "url": f"https://www.youtube.com/channel/{c['canal_id']}"}

    async def _discord_servidor(self, c: dict[str, Any]) -> dict[str, Any]:
        r = await self._http(f"https://discord.com/api/v10/invites/{quote(c['convite'], safe='')}", {"with_counts": "true"})
        g = (r or {}).get("guild") or {}
        if not g:
            raise Indisponivel("nao_achei", "Convite inválido ou expirado.")
        icone = f"https://cdn.discordapp.com/icons/{g['id']}/{g['icon']}.png?size=128" if g.get("icon") else None
        return {"nome": g.get("name"), "icone": icone, "membros": r.get("approximate_member_count"), "online": r.get("approximate_presence_count"), "convite": f"https://discord.gg/{c['convite']}",
                "descricao": (g.get("description") or "")[:140]}

    async def _discord_presenca(self, uid: int) -> dict[str, Any]:
        try:
            r = await self._http(f"https://api.lanyard.rest/v1/users/{uid}")
        except Indisponivel as e:
            if e.motivo == "nao_achei":
                raise Indisponivel("lanyard", "Para mostrar seu status, entre no servidor discord.gg/lanyard com essa conta do Discord.")
            raise
        d = (r or {}).get("data") or {}
        if not (r or {}).get("success") or not d:
            raise Indisponivel("lanyard", "Para mostrar seu status, entre no servidor discord.gg/lanyard com essa conta do Discord.")
        ativ = [{"tipo": int(a.get("type", 0)), "nome": str(a.get("name", ""))[:60], "detalhe": str(a.get("details") or "")[:80], "estado": str(a.get("state") or "")[:80]} for a in d.get("activities", []) if a.get("type") in (0, 1, 2, 3, 5)][:3]
        sp = d.get("spotify")
        return {"status": d.get("discord_status", "offline"), "atividades": [a for a in ativ if a["tipo"] != 4],
                "spotify": {"musica": str(sp.get("song", ""))[:80], "artista": str(sp.get("artist", ""))[:80], "album": str(sp.get("album", ""))[:80], "capa": sp.get("album_art_url")} if sp else None}

    async def _lastfm(self, c: dict[str, Any]) -> dict[str, Any]:
        chave = os.getenv("LASTFM_API_KEY")
        if not chave:
            raise Indisponivel("sem_chave", "A VULPUS ainda não configurou a chave do Last.fm.")
        r = await self._http("https://ws.audioscrobbler.com/2.0/", {"method": "user.getrecenttracks", "user": c["usuario"], "api_key": chave, "format": "json", "limit": "1"})
        faixas = ((r or {}).get("recenttracks") or {}).get("track") or []
        if isinstance(faixas, dict):
            faixas = [faixas]
        if not faixas:
            raise Indisponivel("nao_achei", "Esse usuário não tem faixas recentes.")
        f = faixas[0]
        capa = next((i.get("#text") for i in reversed(f.get("image", [])) if i.get("#text")), None)
        return {"usuario": c["usuario"], "ouvindo_agora": (f.get("@attr") or {}).get("nowplaying") == "true", "musica": f.get("name"), "artista": (f.get("artist") or {}).get("#text"), "capa": capa,
                "url": f.get("url")}

    async def _dados_widget(self, w: dict[str, Any], linha: Any) -> dict[str, Any]:
        t, c = w["tipo"], w["config"]
        if t == "clima":
            return await self._clima(c)
        if t == "github":
            return await self._github(c)
        if t == "roblox":
            return await self._roblox(c)
        if t == "youtube":
            return await self._youtube(c)
        if t == "discord_servidor":
            return await self._discord_servidor(c)
        if t == "discord_presenca":
            return await self._discord_presenca(int(linha["user_id"]))
        if t == "lastfm":
            return await self._lastfm(c)
        if t == "minecraft":
            mc = await self.p._cartao_minecraft(int(linha["user_id"]))
            if mc is None:
                raise Indisponivel("privado", "O perfil do Minecraft não está público (ou a conta não foi ligada).")
            return mc
        if t == "visitas":
            e = await self.bot.banco.estatisticas(linha["slug"], 7)
            return {"total": e["total_geral"], "ultimos_7_dias": e["atual"]["views"]}
        raise Indisponivel("estatico", "Esse widget não busca dados.")

    async def _resolver(self, w: dict[str, Any], linha: Any) -> dict[str, Any]:
        """Dados do widget com cache; falha de fora vira {ok: False, ...} (nunca dado inventado)."""
        chave = f"{w['tipo']}:{json.dumps(w['config'], sort_keys=True)}" + (f":{linha['user_id']}" if w["tipo"] in ("discord_presenca", "minecraft") else (f":{linha['slug']}" if w["tipo"] == "visitas" else ""))
        ttl = TTL.get(w["tipo"], 300)
        dados = self._guardado(chave, ttl)
        if dados is None:
            try:
                dados = {"ok": True, "dados": await self._dados_widget(w, linha)}
            except Indisponivel as e:
                dados = {"ok": False, "motivo": e.motivo, "mensagem": e.mensagem}
            except Exception:
                log.warning("Widget %s falhou", w["tipo"], exc_info=True)
                dados = {"ok": False, "motivo": "indisponivel", "mensagem": "Serviço indisponível no momento."}
            self._guardar(chave, ttl if dados["ok"] else 60, dados)
        return dados

    async def widget_previa(self, request: web.Request) -> web.Response:
        """Pré-visualização do editor: busca os dados reais do widget com a configuração que a pessoa está digitando (ainda não publicada)."""
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        if not self.limite_widget.permitir(f"p{s['user_id']}"):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        corpo, erro = await self.v2._corpo(request)
        if erro:
            return erro
        tipo, gid, erro = self.p._parametros(request, corpo)
        if erro:
            return erro
        pode, motivo = await self.p._pode(s, tipo, gid)
        if not pode:
            return self._erro(403, "sem_permissao", motivo)
        wt = str(corpo.get("widget", ""))
        if wt not in V.TIPOS_WIDGET or wt in ESTATICOS:
            return self._erro(400, "widget_invalido", "Esse widget não busca dados.")
        from site_api.paginas import dominios_extras

        erros: dict[str, str] = {}
        cfg = V._config_widget(wt, corpo.get("config"), erros, "w", dominios_extras())
        if cfg is None:
            return self.painel.json({"ok": False, "motivo": "config", "mensagem": next(iter(erros.values()), "Complete a configuração do widget.")})
        linha = await self.bot.banco.pagina_da_pessoa(tipo, int(s["user_id"]), gid) or {"user_id": int(s["user_id"]), "tipo": tipo, "guild_id": gid, "slug": ""}
        return self.painel.json(await self._resolver({"tipo": wt, "config": cfg}, linha))

    async def widget(self, request: web.Request) -> web.Response:
        if not self.limite_widget.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self.v2._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        v2 = (json.loads(linha["dados"] or "{}").get("publicado") or {}).get("v2") or {}
        w = next((x for x in v2.get("widgets", []) if x["id"] == request.match_info.get("wid")), None)
        if w is None or w["tipo"] in ESTATICOS:
            return self._erro(404, "nao_achei", "Widget não encontrado.")
        ttl = TTL.get(w["tipo"], 300)
        dados = await self._resolver(w, linha)
        resp = self.painel.json({"id": w["id"], "tipo": w["tipo"], **dados})
        resp.headers["Cache-Control"] = f"public, max-age={min(ttl, 120)}"
        return resp

    # ------------------------------------------------------------------ recursos do editor e selos
    async def recursos(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        from site_api.paginas import FUNDOS

        lim = await self.v2._limites_do_plano(s)  # quem tem página só pelo nível (sem ser Kitsune) tem menos faixas e widgets e nada de vídeo
        limites = {"links": V.MAX_LINKS, "widgets": V.MAX_WIDGETS, "faixas": V.MAX_FAIXAS, "textos_digitacao": V.MAX_TEXTOS_DIGITACAO, "aliases": 3, "modelos": MAX_MODELOS_POR_PESSOA}
        tipos_midia = list(M.TIPOS)
        if lim is not None:
            limites["faixas"] = min(limites["faixas"], lim["faixas"])
            limites["widgets"] = min(limites["widgets"], lim["widgets"])
            if not lim["video"]:
                tipos_midia = [t for t in tipos_midia if t != "video"]
        return self.painel.json({
            "plano": (await self.p._plano(s))[0] or None, "layouts": [{"id": i, "rotulo": r} for i, r in (("classico", "Clássico"), ("moderno", "Moderno (duas abas)"), ("minimalista", "Minimalista"), ("elegante", "Elegante"), ("portfolio", "Portfólio"))],
            "redes": [{"id": k, "rotulo": v[0]} for k, v in V.REDES.items()], "widgets": recursos_widgets(), "partes_modelo": [{"id": k, "rotulo": v} for k, v in MD.PARTES.items()],
            "fundos": [{"id": f["id"], "rotulo": f["rotulo"], "url": f"{url_site()}/{f['arquivo']}"} for f in FUNDOS],
            "limites": limites,
            "midia": {"tipos": tipos_midia, "limites": M.LIMITE_BYTES, "max_arquivos": M.MAX_ARQUIVOS_POR_PESSOA, "max_bytes": M.LIMITE_TOTAL_POR_PESSOA},
            "v2_padrao": V.padrao(), "selos_catalogo": [B.descrever(i) for i in B.ORDEM], "fontes": list(V.FONTES_V2), "podem_enviar_midia": await self.v2._pode_enviar_midia(s),
        })

    async def selos_meus(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        tipo, gid, erro = self.p._parametros(request)
        if erro:
            return erro
        pode, motivo = await self.p._pode(s, tipo, gid)
        if not pode:
            return self._erro(403, "sem_permissao", motivo)
        # a página pode ainda nem existir (primeira visita ao editor): os selos vêm da pessoa e do servidor, não da página
        linha = await self.bot.banco.pagina_da_pessoa(tipo, int(s["user_id"]), gid) or {"user_id": int(s["user_id"]), "tipo": tipo, "guild_id": gid}
        concedidos = await self.bot.banco.badges_da_pessoa(int(s["user_id"]))
        tem = await self.v2.selos_automaticos(linha)
        return self.painel.json({"selos": B.montar(tem, concedidos, []) + await self.v2.medalhas(linha), "como_ganhar": [{**B.descrever(i), "automatico": B.CATALOGO[i][4]} for i in B.ORDEM]})

    # ------------------------------------------------------------------ modelos
    def _autor(self, uid: int) -> str:
        if uid == 0:
            return "VULPUS"
        casa = self.painel.guild()
        m = casa.get_member(uid) if casa else None
        return (getattr(m, "display_name", None) or "Alguém da VULPUS")[:30] if m else "Alguém da VULPUS"

    def _saida_modelo(self, t: Any, favoritos: set[int], uid: int, com_dados: bool = True) -> dict[str, Any]:
        d = {"id": int(t["id"]), "nome": t["nome"], "descricao": t["descricao"], "tags": json.loads(t["tags"] or "[]"), "visibilidade": t["visibilidade"], "autor": self._autor(int(t["user_id"])),
             "meu": int(t["user_id"]) == uid, "usos": int(t["usos"]), "favoritos": int(t["favs"]) if "favs" in t.keys() else 0, "favorito": int(t["id"]) in favoritos, "criado_em": int(t["criado_em"])}
        if com_dados:
            d["dados"] = json.loads(t["dados"] or "{}")
        return d

    async def _modelo_visivel(self, request: web.Request, s: Any) -> tuple[Optional[Any], Optional[web.Response]]:
        try:
            mid = int(request.match_info.get("id", "0"))
        except ValueError:
            mid = 0
        t = await self.bot.banco.template_obter(mid)
        if t is None or (t["visibilidade"] == "privado" and int(t["user_id"]) != int(s["user_id"])):
            return None, self._erro(404, "nao_achei", "Modelo não encontrado.")
        return t, None

    async def modelos_listar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        uid = int(s["user_id"])
        escopo = request.query.get("escopo", "publico")
        ordem = request.query.get("ordem", "novos")
        q = " ".join(request.query.get("q", "").split())[:40].replace("%", "").replace("_", "")
        tag = MD.tags_validas([request.query.get("tag", "")])
        try:
            pag = max(0, int(request.query.get("p", "0")))
        except ValueError:
            pag = 0
        banco = self.bot.banco
        if not self._oficiais_ok:
            await banco.templates_oficiais_semear(MO.montar())
            self._oficiais_ok = True
        linhas = await banco.templates_listar(q, tag[0] if tag else "", ordem if ordem in ("novos", "usos", "favoritos", "aleatorio") else "novos", uid, escopo == "meus", escopo == "favoritos", 13, pag * 12)
        favs = await banco.template_favoritos_ids(uid)
        return self.painel.json({"modelos": [self._saida_modelo(t, favs, uid) for t in linhas[:12]], "tem_mais": len(linhas) > 12, "pagina": pag})

    async def modelo_ler(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request)
        if erro:
            return erro
        t, erro = await self._modelo_visivel(request, s)
        if erro:
            return erro
        favs = await self.bot.banco.template_favoritos_ids(int(s["user_id"]))
        return self.painel.json(self._saida_modelo(t, favs, int(s["user_id"])))

    def _meta_modelo(self, corpo: dict[str, Any], erros: dict[str, str], atual: Optional[Any] = None) -> dict[str, Any]:
        nome = " ".join(str(corpo.get("nome", atual["nome"] if atual else "")).split())[:40]
        desc = " ".join(str(corpo.get("descricao", atual["descricao"] if atual else "")).split())[:140]
        if len(nome) < 3:
            erros["nome"] = "Dê um nome ao modelo (pelo menos 3 letras)."
        if any(p in f"{nome} {desc}".lower() for p in P.PALAVRAS_BLOQUEADAS):
            erros["nome"] = "Esse texto não é aceito."
        vis = corpo.get("visibilidade", atual["visibilidade"] if atual else "privado")
        if vis not in ("publico", "nao_listado", "privado"):
            erros["visibilidade"] = "Visibilidade inválida."
        return {"nome": nome, "descricao": desc, "tags": MD.tags_validas(corpo.get("tags", json.loads(atual["tags"]) if atual else [])), "visibilidade": vis}

    async def modelo_criar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self.v2._corpo(request)
        if erro:
            return erro
        linha, erro = await self.v2._linha_do_dono(request, s, corpo)
        if erro:
            return erro
        uid = int(s["user_id"])
        banco = self.bot.banco
        if len(await banco.templates_listar(user_id=uid, meus=True, limite=MAX_MODELOS_POR_PESSOA + 1)) >= MAX_MODELOS_POR_PESSOA:
            return self._erro(400, "modelos_demais", f"Você já tem {MAX_MODELOS_POR_PESSOA} modelos. Apague algum.")
        erros: dict[str, str] = {}
        meta = self._meta_modelo(corpo, erros)
        if erros:
            return self.painel.json({"erro": "invalido", "mensagem": "Corrija os campos marcados.", "erros": erros}, 400)
        rasc = json.loads(linha["dados"] or "{}").get("rascunho") or {}
        novo = await banco.template_criar(uid, meta["nome"], meta["descricao"], meta["tags"], meta["visibilidade"], MD.extrair(rasc))
        favs = await banco.template_favoritos_ids(uid)
        return self.painel.json(self._saida_modelo(await banco.template_obter(novo), favs, uid))

    async def modelo_editar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        t, erro = await self._modelo_visivel(request, s)
        if erro:
            return erro
        uid = int(s["user_id"])
        if int(t["user_id"]) != uid:
            return self._erro(403, "sem_permissao", "Só quem criou o modelo pode editar.")
        corpo, erro = await self.v2._corpo(request)
        if erro:
            return erro
        erros: dict[str, str] = {}
        meta = self._meta_modelo(corpo, erros, t)
        if erros:
            return self.painel.json({"erro": "invalido", "mensagem": "Corrija os campos marcados.", "erros": erros}, 400)
        banco = self.bot.banco
        campos: dict[str, Any] = dict(meta)
        if corpo.get("atualizar_design"):
            linha, erro = await self.v2._linha_do_dono(request, s, corpo)
            if erro:
                return erro
            campos["dados"] = MD.extrair(json.loads(linha["dados"] or "{}").get("rascunho") or {})
        await banco.template_atualizar(int(t["id"]), uid, **campos)
        favs = await banco.template_favoritos_ids(uid)
        return self.painel.json(self._saida_modelo(await banco.template_obter(int(t["id"])), favs, uid))

    async def modelo_apagar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        t, erro = await self._modelo_visivel(request, s)
        if erro:
            return erro
        if not await self.bot.banco.template_apagar(int(t["id"]), int(s["user_id"])):
            return self._erro(403, "sem_permissao", "Só quem criou o modelo pode apagar.")
        return self.painel.json({"ok": True})

    async def modelo_favoritar(self, request: web.Request) -> web.Response:
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        t, erro = await self._modelo_visivel(request, s)
        if erro:
            return erro
        return self.painel.json({"favorito": await self.bot.banco.template_fav_alternar(int(s["user_id"]), int(t["id"]))})

    async def modelo_aplicar(self, request: web.Request) -> web.Response:
        """Aplica SÓ as partes escolhidas ao rascunho (textos, links, músicas, mídias e widgets da pessoa nunca são tocados). `salvar: false` devolve só a prévia."""
        s, erro = await self.p._entrada(request, escrita=True)
        if erro:
            return erro
        t, erro = await self._modelo_visivel(request, s)
        if erro:
            return erro
        corpo, erro = await self.v2._corpo(request)
        if erro:
            return erro
        linha, erro = await self.v2._linha_do_dono(request, s, corpo)
        if erro:
            return erro
        partes = [p for p in (corpo.get("partes") if isinstance(corpo.get("partes"), list) else []) if p in MD.PARTES]
        if not partes:
            return self._erro(400, "sem_partes", "Escolha pelo menos uma parte do modelo para aplicar.")
        uid = int(s["user_id"])
        banco = self.bot.banco
        dados = json.loads(linha["dados"] or "{}")
        rasc = dados.get("rascunho") or {}
        novo = MD.aplicar(rasc, json.loads(t["dados"] or "{}"), partes)
        mapa = await self.v2._mapa_midias(uid)
        from site_api.paginas import FUNDOS, dominios_extras

        novo["v2"], _ = V.validar(novo.get("v2"), mapa, dominios_extras())
        if novo.get("tema") not in P.TEMAS:
            novo["tema"] = rasc.get("tema", "madeira")
        if novo.get("fonte") not in P.FONTES:
            novo["fonte"] = rasc.get("fonte", "alegreya")
        novo["cor"] = P.cor_valida(novo.get("cor"), rasc.get("cor", "#e5731c"))
        if novo.get("fundo") not in {f["id"] for f in FUNDOS}:
            novo["fundo"] = None
        salvar = corpo.get("salvar", True) is not False
        if salvar:
            await banco.pagina_salvar(linha["slug"], linha["tipo"], uid, int(linha["guild_id"]), {"rascunho": novo, "publicado": dados.get("publicado")})
            if int(t["user_id"]) != uid:
                await banco.template_usar(int(t["id"]))
        return self.painel.json({"pagina": novo, "salvo": salvar, "partes": partes})


def registrar(app: web.Application, base: "Paginas", v2: "PaginasV2") -> PaginasV3:
    v = PaginasV3(base, v2)
    app.add_routes([
        web.get("/site/pagina/{slug}/widget/{wid}", v.widget),
        web.post("/painel/api/pagina/widget-previa", v.widget_previa),
        web.get("/painel/api/pagina/recursos", v.recursos),
        web.get("/painel/api/pagina/selos", v.selos_meus),
        web.get("/painel/api/pagina/modelos", v.modelos_listar),
        web.post("/painel/api/pagina/modelos", v.modelo_criar),
        web.get("/painel/api/pagina/modelos/{id}", v.modelo_ler),
        web.put("/painel/api/pagina/modelos/{id}", v.modelo_editar),
        web.delete("/painel/api/pagina/modelos/{id}", v.modelo_apagar),
        web.post("/painel/api/pagina/modelos/{id}/favoritar", v.modelo_favoritar),
        web.post("/painel/api/pagina/modelos/{id}/aplicar", v.modelo_aplicar),
    ])
    return v
