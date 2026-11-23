"""API das PÁGINAS PERSONALIZADAS (parceiro e Kitsune): editor (sessão), página pública, denúncia e a rota /p/<slug> com OG para o Discord.

Contrato em docs/API_PARCERIAS.md. Nada de HTML livre: a página é uma lista de blocos com opções fixas, validada em utils/portal.py.
Cada página guarda `dados = {"rascunho": {...}, "publicado": {...}|None}`: o que está no ar só muda quando a pessoa publica (Kitsune) ou a equipe aprova (parceiro).
"""
from __future__ import annotations

import hashlib
import html
import json
import logging
import os
from typing import TYPE_CHECKING, Any, Optional

import discord
from aiohttp import web

import config
from site_api import Limitador, origem_site, url_painel, url_site
from utils import pagina_v2 as V
from utils import portal as P
from utils.helpers import nivel_por_xp
from utils.permissoes import eh_kitsune, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

log = logging.getLogger("kiza.paginas")

FUNDOS = [
    {"id": "cena-toca", "rotulo": "A toca", "arquivo": "img/cenas/toca.webp"},
    {"id": "cena-ponte", "rotulo": "A ponte", "arquivo": "img/cenas/ponte.webp"},
    {"id": "cena-mercado", "rotulo": "O mercado", "arquivo": "img/cenas/mercado.webp"},
    {"id": "cena-lago", "rotulo": "O lago", "arquivo": "img/cenas/lago.webp"},
    {"id": "cena-heroi", "rotulo": "A floresta (larga)", "arquivo": "img/cenas/heroi.webp"},
]
ROTULO_TEMA = {"madeira": "Madeira", "pergaminho": "Pergaminho", "noite": "Noite", "floresta": "Floresta", "brasa": "Brasa", "neve": "Neve"}
ROTULO_FONTE = {"alegreya": "Alegreya (clássica)", "fredoka": "Fredoka (redonda e suave)", "nunito": "Nunito (limpa)", "silkscreen": "Silkscreen (pixel)"}


def _json(texto: Any) -> dict[str, Any]:
    try:
        v = json.loads(texto or "{}")
    except (TypeError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


def dominios_extras() -> frozenset[str]:
    """A equipe pode estender a lista de bloqueio sem mexer no código: PAGINA_DOMINIOS_BLOQUEADOS=dominio1.com,dominio2.net."""
    return frozenset(d.strip().lower() for d in os.getenv("PAGINA_DOMINIOS_BLOQUEADOS", "").split(",") if d.strip())


class Paginas:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self.limite_publico = Limitador(60, 60)
        self.limite_denuncia = Limitador(4, 600)
        self.limite_escrita = Limitador(40, 60)

    def _erro(self, status: int, erro: str, mensagem: str, **extra: Any) -> web.Response:
        return self.painel.json({"erro": erro, "mensagem": mensagem, **extra}, status)

    async def _entrada(self, request: web.Request, escrita: bool = False) -> tuple[Optional[Any], Optional[web.Response]]:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return None, self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos. Espere um pouco.")
        s = await self.painel.sessao(request)
        if s is None:
            return None, self._erro(401, "sem_sessao", "Sua sessão acabou. Entre com o Discord de novo.")
        if escrita and not self.limite_escrita.permitir(f"u{s['user_id']}"):
            return None, self._erro(429, "muitos_pedidos", "Calma: muitas alterações seguidas.")
        return s, None

    # ------------------------------------------------------------------ quem pode ter página
    async def _plano(self, s: Any) -> tuple[str, str]:
        """Como a pessoa tem direito a uma página PESSOAL: ("equipe" | "kitsune" | "membro", "") ou ("", motivo do bloqueio).
        Kitsune e equipe têm sempre (Kitsune publica na hora e tem todos os recursos); quem chegou ao nível `pagina_nivel_min` (padrão 20), sem ser Kitsune,
        é "membro": página liberada, mas com limites e com a equipe aprovando a publicação (benefício que o Kitsune compra)."""
        banco = self.bot.banco
        casa = self.painel.guild()
        membro = casa.get_member(int(s["user_id"])) if casa else None
        if membro is None:
            return "", "As páginas pessoais são para quem está na VULPUS (entre no Discord da toca)."
        if await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER:
            return "equipe", ""
        if await eh_kitsune(self.bot, membro):
            return "kitsune", ""
        minimo = int(await banco.ajuste(casa.id, "pagina_nivel_min"))
        perfil = await banco.obter_perfil(casa.id, membro.id)
        nivel = nivel_por_xp(int(perfil["xp"]))[0] if perfil else 0
        if nivel >= minimo:
            return "membro", ""
        return "", f"Para ter uma página pessoal é preciso ser Kitsune ou chegar ao nível {minimo} (você está no nível {nivel}). Converse e jogue para subir."

    async def _limites(self, plano: str) -> Optional[dict[str, Any]]:
        """Limites do plano "membro" (os outros planos não têm)."""
        if plano != "membro":
            return None
        casa = self.painel.guild()
        a = self.bot.banco.ajuste
        return {"faixas": int(await a(casa.id, "pagina_membro_faixas")), "widgets": int(await a(casa.id, "pagina_membro_widgets")), "video": bool(await a(casa.id, "pagina_membro_video"))}

    async def _pode(self, s: Any, tipo: str, guild_id: int) -> tuple[bool, str]:
        """(pode editar, motivo do bloqueio). Pessoal ("kitsune" no banco): Kitsune, equipe ou nível mínimo (veja `_plano`). Parceiro: gerencia o servidor E há parceria ativa/pausada."""
        banco = self.bot.banco
        if tipo == "kitsune":
            plano, motivo = await self._plano(s)
            return plano != "", motivo
        if not await banco.ug_gerencia(int(s["user_id"]), guild_id):
            return False, "Você precisa ter a permissão Gerenciar Servidor nesse servidor."
        p = await banco.parceria_viva_do_servidor(guild_id)
        if p is None or p["status"] not in ("ativa", "pausada"):
            return False, "A página do parceiro fica disponível quando a parceria é aprovada."
        return True, ""

    def _parametros(self, request: web.Request, corpo: Optional[dict[str, Any]] = None) -> tuple[str, int, Optional[web.Response]]:
        fonte = corpo if corpo is not None else request.query
        tipo = str(fonte.get("tipo", ""))
        if tipo not in ("parceiro", "kitsune"):
            return "", 0, self._erro(400, "tipo_invalido", "Tipo de página inválido.")
        try:
            gid = int(str(fonte.get("guild_id") or 0)) if tipo == "parceiro" else 0
        except ValueError:
            return "", 0, self._erro(400, "guild_invalido", "Servidor inválido.")
        if tipo == "parceiro" and not gid:
            return "", 0, self._erro(400, "guild_invalido", "Informe o servidor da parceria.")
        return tipo, gid, None

    def _saida(self, linha: Optional[Any], pode: bool, motivo: str, tipo: str, plano: str = "", limites: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if linha is None:
            return {"slug": None, "tipo": tipo, "status": "nenhuma", "motivo": None, "pagina": None, "publicada": False, "pode_editar": pode, "motivo_bloqueio": motivo or None, "publico": False, "plano": plano or None, "limites_plano": limites}
        d = _json(linha["dados"])
        return {"slug": linha["slug"], "tipo": tipo, "status": linha["status"], "motivo": linha["motivo"] or None, "pagina": d.get("rascunho") or d.get("publicado"),
                "publicada": d.get("publicado") is not None, "pode_editar": pode, "motivo_bloqueio": motivo or None, "publico": bool(linha["publico"]), "plano": plano or None, "limites_plano": limites}

    # ------------------------------------------------------------------ editor
    async def minha_ler(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        tipo, gid, erro = self._parametros(request)
        if erro:
            return erro
        pode, motivo = await self._pode(s, tipo, gid)
        plano = (await self._plano(s))[0] if tipo == "kitsune" else ""
        linha = await self.bot.banco.pagina_da_pessoa(tipo, int(s["user_id"]), gid)
        out = self._saida(linha, pode, motivo, tipo, plano, await self._limites(plano))
        if linha is None:
            nome = s["nome"] if tipo == "kitsune" else ((await self.bot.banco.parceria_viva_do_servidor(gid)) or {"nome": ""})["nome"]
            ocupados = {r["slug"] for r in await self.bot.banco._todos("SELECT slug FROM paginas")}  # type: ignore[attr-defined]
            out["slug_sugerido"] = P.sugerir_slug(nome, ocupados)
        return self.painel.json(out)

    async def minha_salvar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
        except Exception:
            return self._erro(400, "json_invalido", "Pedido inválido.")
        if not isinstance(corpo, dict):
            return self._erro(400, "json_invalido", "Pedido inválido.")
        tipo, gid, erro = self._parametros(request, corpo)
        if erro:
            return erro
        pode, motivo = await self._pode(s, tipo, gid)
        if not pode:
            return self._erro(403, "sem_permissao", motivo)
        banco, uid = self.bot.banco, int(s["user_id"])
        plano = (await self._plano(s))[0] if tipo == "kitsune" else ""
        limites = await self._limites(plano)
        ok_slug, slug = P.slug_valido(corpo.get("slug"))
        erros: dict[str, str] = {}
        if not ok_slug:
            erros["slug"] = slug
        elif not await banco.pagina_slug_livre(slug, (tipo, uid, gid)) or await self._alias_de_outra(slug, tipo, uid, gid):
            erros["slug"] = "Esse endereço já está em uso."
        dados, erros_pagina = P.validar_pagina(corpo.get("pagina"), tipo, dominios_extras())
        erros.update(erros_pagina)
        existente = await banco.pagina_da_pessoa(tipo, uid, gid)
        antigo = _json(existente["dados"]) if existente else {}
        bruto = corpo.get("pagina") if isinstance(corpo.get("pagina"), dict) else {}
        if "v2" in bruto:  # editor novo: valida tudo do v2 (mídia só da própria pessoa, links https no domínio da rede, listas fechadas)
            v2, erros_v2 = V.validar(bruto["v2"], await self.v2._mapa_midias(uid), dominios_extras(), limites)
            erros.update({f"v2.{k}": m for k, m in erros_v2.items()})
            if v2["visual"]["fundo"]["galeria"] not in {f["id"] for f in FUNDOS}:
                v2["visual"]["fundo"]["galeria"] = None
            dados["v2"] = v2
        elif (antigo.get("rascunho") or {}).get("v2"):  # editor antigo (sem v2) não apaga o que já foi montado
            dados["v2"] = antigo["rascunho"]["v2"]
        # imagens do cartão/galeria só podem ser da lista fechada
        ids_fundo = {f["id"] for f in FUNDOS}
        if dados.get("fundo") and dados["fundo"] not in ids_fundo:
            dados["fundo"] = None
        for b in dados["blocos"]:
            if b["tipo"] == "galeria":
                b["itens"] = [i for i in b["itens"] if i in ids_fundo]
        if erros:
            return self.painel.json({"erro": "invalido", "mensagem": "Corrija os campos marcados.", "erros": erros}, 400)
        resultado = await banco.pagina_salvar(slug, tipo, uid, gid, {"rascunho": dados, "publicado": antigo.get("publicado")})
        if resultado in ("slug_ocupado",):
            return self._erro(409, "slug_ocupado", "Esse endereço já está em uso.", erros={"slug": "Esse endereço já está em uso."})
        if resultado == "slug_travado":
            return self._erro(409, "slug_travado", "Uma página que já está no ar não pode mudar de endereço (os links quebrariam). Despublique ou peça à equipe.", erros={"slug": "Endereço travado enquanto a página está no ar."})
        linha = await banco.pagina_da_pessoa(tipo, uid, gid)
        return self.painel.json(self._saida(linha, True, "", tipo, plano, limites))

    async def _alias_de_outra(self, slug: str, tipo: str, uid: int, gid: int) -> bool:
        """O endereço é alias de OUTRA página? (alias da própria página não conta)"""
        real = await self.bot.banco.alias_resolver(slug)
        if real is None:
            return False
        dona = await self.bot.banco.pagina_da_pessoa(tipo, uid, gid)
        return dona is None or dona["slug"] != real

    async def slug_livre(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        tipo, gid, erro = self._parametros(request)
        if erro:
            return erro
        ok, valor = P.slug_valido(request.query.get("valor", ""))
        if not ok:
            return self.painel.json({"livre": False, "motivo": valor, "sugestao": None})
        banco = self.bot.banco
        livre = await banco.pagina_slug_livre(valor, (tipo, int(s["user_id"]), gid)) and not await self._alias_de_outra(valor, tipo, int(s["user_id"]), gid)
        ocupados = {r["slug"] for r in await banco._todos("SELECT slug FROM paginas")}  # type: ignore[attr-defined]
        return self.painel.json({"livre": livre, "motivo": None if livre else "Esse endereço já está em uso.", "sugestao": None if livre else P.sugerir_slug(valor, ocupados)})

    async def publicar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
        except Exception:
            return self._erro(400, "json_invalido", "Pedido inválido.")
        if not isinstance(corpo, dict):
            return self._erro(400, "json_invalido", "Pedido inválido.")
        tipo, gid, erro = self._parametros(request, corpo)
        if erro:
            return erro
        pode, motivo = await self._pode(s, tipo, gid)
        if not pode:
            return self._erro(403, "sem_permissao", motivo)
        banco, uid = self.bot.banco, int(s["user_id"])
        linha = await banco.pagina_da_pessoa(tipo, uid, gid)
        if linha is None or not _json(linha["dados"]).get("rascunho"):
            return self._erro(400, "sem_pagina", "Salve a página antes de publicar.")
        if linha["status"] == "derrubada":
            return self._erro(403, "derrubada", "Essa página foi tirada do ar pela equipe. Fale com a equipe para restaurar.")
        plano = (await self._plano(s))[0] if tipo == "kitsune" else ""
        casa = self.painel.guild()
        revisar = plano == "membro" and bool(casa and await banco.ajuste(casa.id, "pagina_membro_aprovacao"))
        if tipo == "kitsune" and not revisar:
            await self.aplicar_rascunho(linha["slug"])
            await banco.pagina_mudar_status(linha["slug"], ("rascunho", "publicada", "pendente"), "publicada", publicar=True)
            await self._log("📄 Página publicada", f"**{linha['slug']}** ({'Kitsune' if plano == 'kitsune' else 'equipe'}) por <@{uid}>")
        else:
            if linha["status"] == "pendente":
                return self._erro(409, "pendente", "Já está aguardando a aprovação da equipe.")
            await banco.pagina_mudar_status(linha["slug"], ("rascunho", "publicada"), "pendente")
            await self._avisar_equipe(linha["slug"], s["nome"], "membro" if tipo == "kitsune" else "parceiro")
        nova = await banco.pagina_da_pessoa(tipo, uid, gid)
        return self.painel.json(self._saida(nova, True, "", tipo, plano, await self._limites(plano)))

    async def aplicar_rascunho(self, slug: str) -> None:
        """O que a pessoa montou passa a ser o que está no ar."""
        linha = await self.bot.banco.pagina_obter(slug)
        if linha is None:
            return
        d = _json(linha["dados"])
        if d.get("rascunho"):
            d["publicado"] = d["rascunho"]
            await self.bot.banco._exec("UPDATE paginas SET dados = ? WHERE slug = ?", (json.dumps(d, ensure_ascii=False), slug))  # type: ignore[attr-defined]

    async def _canal_equipe(self) -> Any:
        cog = self.bot.get_cog("Parcerias")
        return await cog.canal_equipe() if cog is not None else None

    async def _avisar_equipe(self, slug: str, nome: str, quem: str = "parceiro") -> None:
        canal = await self._canal_equipe()
        if canal is None:
            return
        try:
            await canal.send(content=f"📄 Página de {quem} **{slug}** aguardando aprovação (enviada por {nome[:40]}). Veja com `/pagina ver {slug}` e decida com `/pagina aprovar` ou `/pagina recusar`.",
                             allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Não consegui avisar a equipe sobre a página %s", slug, exc_info=True)

    async def _log(self, titulo: str, desc: str) -> None:
        cog = self.bot.get_cog("Parcerias")
        if cog is not None:
            await cog._log(titulo, desc)

    async def galeria(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        base = url_site()
        return self.painel.json({
            "fundos": [{"id": f["id"], "rotulo": f["rotulo"], "url": f"{base}/{f['arquivo']}"} for f in FUNDOS],
            "temas": [{"id": k, "rotulo": v} for k, v in ROTULO_TEMA.items()], "fontes": [{"id": k, "rotulo": v} for k, v in ROTULO_FONTE.items()],
            "icones": list(P.ICONES), "limites": {"blocos": P.MAX_BLOCOS, "links": P.MAX_LINKS},
        })

    # ------------------------------------------------------------------ público
    async def _publica(self, linha: Any) -> dict[str, Any]:
        d = _json(linha["dados"]).get("publicado") or {}
        base = {"slug": linha["slug"], "tipo": linha["tipo"], "tema": d.get("tema", "madeira"), "fonte": d.get("fonte", "alegreya"), "cor": d.get("cor", "#e5731c"),
                "fundo": next((f"{url_site()}/{f['arquivo']}" for f in FUNDOS if f["id"] == d.get("fundo")), None), "titulo": d.get("titulo", ""), "bio": d.get("bio", ""),
                "blocos": [], "atualizado_em": int(linha["publicada_em"] or linha["atualizado_em"]), "curtidas": await self.bot.banco.favoritos_total(linha["slug"])}
        galeria = {f["id"]: f"{url_site()}/{f['arquivo']}" for f in FUNDOS}
        for b in d.get("blocos", []):
            if b.get("tipo") == "galeria":
                b = {**b, "itens": [{"id": i, "url": galeria[i]} for i in b.get("itens", []) if i in galeria]}
            elif b.get("tipo") == "cartao_discord":
                p = await self.bot.banco.parceria_viva_do_servidor(int(linha["guild_id"])) if linha["guild_id"] else None
                if p is None or p["status"] != "ativa":
                    continue
                cartao = _json(p["cartao"])
                b = {"tipo": "cartao_discord", "nome": p["nome"], "icone": p["icone"] or None, "convite": cartao.get("convite") or p["convite"], "descricao": cartao.get("descricao") or p["descricao"],
                     "membros": int(p["membros_base"] or 0) or None}
            elif b.get("tipo") == "cartao_minecraft":
                mc = await self._cartao_minecraft(int(linha["user_id"]))
                if mc is None:
                    continue
                b = {"tipo": "cartao_minecraft", **mc}
            base["blocos"].append(b)
        if d.get("v2") and getattr(self, "v2", None) is not None:
            base["v2"] = await self.v2.publico(d["v2"], linha)
            gal = d["v2"].get("visual", {}).get("fundo", {}).get("galeria")
            base["v2"]["fundo_galeria_url"] = galeria.get(gal) if gal else None
        return base

    async def _cartao_minecraft(self, uid: int) -> Optional[dict[str, Any]]:
        """Dados PÚBLICOS do perfil (só se a pessoa deixou o perfil público e ligou o Minecraft)."""
        casa = self.painel.guild()
        com = getattr(self.painel, "comunidade", None)
        if casa is None or com is None:
            return None
        try:
            perfil = await com._perfil(casa, uid, "")
        except Exception:  # o cartão é um extra: se o perfil falhar, a página abre sem ele em vez de dar erro
            log.warning("Falha ao montar o cartão do Minecraft de %s", uid, exc_info=True)
            return None
        if not perfil or perfil.get("privado") or not perfil.get("minecraft"):
            return None
        mc, nivel = perfil["minecraft"], perfil.get("nivel") or {}
        return {"nick": mc.get("nick"), "nivel": nivel.get("nivel"), "rank": nivel.get("rank"), "tempo_total_s": mc.get("tempo_total_s"), "duelos": perfil.get("duelos"), "abates": perfil.get("abates"),
                "kitsune": bool(perfil.get("kitsune")), "avatar": perfil.get("avatar") or None}

    async def pagina_publica(self, request: web.Request) -> web.Response:
        if not self.limite_publico.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        linha = await self.v2._linha_publica(request.match_info.get("slug", ""))
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        resp = self.painel.json(await self._publica(linha))
        resp.headers["Cache-Control"] = "public, max-age=60"
        return resp

    async def denunciar(self, request: web.Request) -> web.Response:
        ip = self.painel.ip(request)
        if not self.limite_denuncia.permitir(ip):
            return self._erro(429, "muitos_pedidos", "Você já denunciou várias vezes seguidas. Tente mais tarde.")
        ok, slug = P.slug_valido(request.match_info.get("slug", ""))
        linha = await self.bot.banco.pagina_publica(slug) if ok else None
        if linha is None:
            return self._erro(404, "nao_achei", "Página não encontrada.")
        try:
            corpo = await request.json()
            motivo = " ".join(str(corpo.get("motivo", "")).split())[:200] if isinstance(corpo, dict) else ""
        except Exception:
            motivo = ""
        if len(motivo) < 3:
            return self._erro(400, "motivo_curto", "Conte em poucas palavras o que há de errado.")
        ip_hash = hashlib.sha256((ip + str(config.VERSAO) + (os.getenv("DISCORD_CLIENT_SECRET", "") or "x")).encode()).hexdigest()[:24]
        novo = await self.bot.banco.denuncia_add(slug, motivo, ip_hash)
        if novo:
            n = len(await self.bot.banco.denuncias_abertas(slug))
            canal = await self._canal_equipe()
            if canal is not None and n in (1, 3, 5, 10):
                try:
                    await canal.send(content=f"🚩 A página **{slug}** recebeu {n} denúncia(s). Veja com `/pagina denuncias {slug}`.", allowed_mentions=discord.AllowedMentions.none())
                except discord.HTTPException:
                    pass
        return self.painel.json({"ok": True, "mensagem": "Obrigada. A equipe vai olhar."})

    # ------------------------------------------------------------------ /p/<slug>: HTML gerado no servidor (SEO + prévia de link no Discord/WhatsApp/etc.)
    async def pagina_og(self, request: web.Request) -> web.Response:
        if not self.limite_publico.permitir(self.painel.ip(request)):
            return web.Response(status=429, text="Muitos pedidos.")
        ok, slug = P.slug_valido(request.match_info.get("slug", ""))
        linha = await self.v2._linha_publica(slug) if ok else None
        destino = f"{url_site()}/p/?u={slug}" if ok else f"{url_site()}/p/"
        if linha is None:
            return web.Response(status=404, text=_html_og("Página não encontrada", "Essa página não existe ou não está no ar.", "", destino, noindex=True), content_type="text/html")
        d = _json(linha["dados"]).get("publicado") or {}
        v2 = d.get("v2") or {}
        seo = v2.get("seo") or {}
        slug = linha["slug"]
        destino = f"{url_site()}/p/?u={slug}"
        titulo = seo.get("titulo") or d.get("titulo") or slug
        descricao = seo.get("descricao") or d.get("bio") or "Página na VULPUS."
        if seo.get("imagem"):
            imagem = self.v2.url_midia(seo["imagem"])
        elif v2:
            imagem = f"{url_painel()}/site/pagina/{slug}/og.png"
        else:
            imagem = next((f"{url_site()}/{f['arquivo']}" for f in FUNDOS if f["id"] == d.get("fundo")), f"{url_site()}/img/og.jpg")
        e = lambda v: html.escape(str(v), quote=True)  # noqa: E731
        extra = f'<link rel="canonical" href="{e(url_painel() + "/p/" + slug)}">'
        if seo.get("favicon"):
            extra += f'<link rel="icon" href="{e(self.v2.url_midia(seo["favicon"]))}">'
        if seo.get("cor_tema"):
            extra += f'<meta name="theme-color" content="{e(seo["cor_tema"])}">'
        extra += f'<meta property="og:url" content="{e(url_painel() + "/p/" + slug)}"><meta name="twitter:title" content="{e(titulo)}"><meta name="twitter:description" content="{e(descricao[:200])}">'
        extra += '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "ProfilePage", "name": titulo, "description": descricao[:200], "url": destino}, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        links = "".join(f'<li><a href="{e(l["url"])}" rel="nofollow noopener">{e(l["titulo"])}</a></li>' for l in v2.get("links", []) if l.get("url") and not l.get("oculto"))
        corpo = f'<h1>{e(titulo)}</h1><p>{e(d.get("bio") or "")}</p>' + (f"<ul>{links}</ul>" if links else "")
        robots = "index,follow" if seo.get("indexavel") else "noindex"
        return web.Response(text=_html_og(titulo, descricao, imagem, destino, robots=robots, extra_head=extra, corpo=corpo), content_type="text/html",
                            headers={"Cache-Control": "public, max-age=300", "X-Content-Type-Options": "nosniff"})


def _html_og(titulo: str, descricao: str, imagem: str, destino: str, noindex: bool = False, robots: str = "", extra_head: str = "", corpo: str = "") -> str:
    e = lambda v: html.escape(str(v), quote=True)  # noqa: E731
    robots = robots or ("noindex" if noindex else "")
    meta_robots = f'<meta name="robots" content="{e(robots)}">' if robots else ""
    return (
        '<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{e(titulo)} · VULPUS</title><meta name="description" content="{e(descricao[:200])}">{meta_robots}'
        f'<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descricao[:200])}">'
        '<meta property="og:type" content="website"><meta property="og:site_name" content="VULPUS">'
        + (f'<meta property="og:image" content="{e(imagem)}"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{e(imagem)}">' if imagem else "")
        + extra_head
        + f'<meta http-equiv="refresh" content="0;url={e(destino)}"></head>'
        + (f'<body style="font-family:sans-serif">{corpo}<p><a href="{e(destino)}">Abrir a página</a></p></body></html>' if corpo else f'<body style="font-family:sans-serif"><p>Abrindo <a href="{e(destino)}">{e(titulo)}</a>…</p></body></html>')
    )


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Paginas:
    p = Paginas(bot, painel)
    from site_api import paginas2, paginas3

    p.v2 = paginas2.registrar(app, p)
    p.v3 = paginas3.registrar(app, p, p.v2)
    app.add_routes(
        [
            web.get("/painel/api/pagina/minha", p.minha_ler),
            web.put("/painel/api/pagina/minha", p.minha_salvar),
            web.get("/painel/api/pagina/slug", p.slug_livre),
            web.post("/painel/api/pagina/publicar", p.publicar),
            web.get("/painel/api/pagina/galeria", p.galeria),
            web.get("/site/pagina/{slug}", p.pagina_publica),
            web.post("/site/pagina/{slug}/denunciar", p.denunciar),
            web.get("/p/{slug}", p.pagina_og),
            web.options("/painel/api/pagina/{qualquer:.*}", painel.preflight),
            web.options("/site/pagina/{qualquer:.*}", painel.preflight),
        ]
    )
    return p
