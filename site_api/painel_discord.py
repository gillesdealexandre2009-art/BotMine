"""Painel da Kiza: ferramentas VISUAIS do Discord. Nada é inventado: canais, cargos e membros vêm do servidor de verdade, filtrados pelo que a Kiza enxerga e pode usar.

- Seletores: `/canais` (nome, tipo, categoria e se a Kiza pode enviar), `/cargos` (nome, cor, e se a Kiza consegue dar o cargo) e `/membros?q=` (busca de verdade no servidor).
- Embeds: criar, editar, apagar, validar com os limites do Discord e publicar num canal escolhido.
- Toda rota confere a sessão e a permissão Gerenciar Servidor AO VIVO (a mesma regra do resto do painel) e tem limite de uso.
"""
from __future__ import annotations

import json
import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from aiohttp import web

from site_api import Limitador
from utils import embed_kiza as EK
from utils import modelos_embed as ME
from utils import variaveis as VAR

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel
    from site_api.painel_kiza import PainelKiza

log = logging.getLogger("kiza.painel_discord")
TIPOS = {
    discord.ChannelType.text: "texto", discord.ChannelType.news: "anúncios", discord.ChannelType.voice: "voz", discord.ChannelType.stage_voice: "palco",
    discord.ChannelType.forum: "fórum", discord.ChannelType.category: "categoria",
}
ENVIAVEIS = (discord.ChannelType.text, discord.ChannelType.news)


def cor_hex(cor: Any) -> str:
    v = int(getattr(cor, "value", cor) or 0)
    return f"#{v:06x}" if v else "#99aab5"


class PainelDiscord:
    def __init__(self, bot: "Kiza", painel: "Painel", k: "PainelKiza") -> None:
        self.bot, self.painel, self.k = bot, painel, k
        self.limite_busca = Limitador(40, 60)
        self.limite_publicar = Limitador(10, 60)
        self._gerais = Limitador(120, 60)

    # ------------------------------------------------------------------ entrada comum
    async def _guilda(self, request: web.Request, escrita: bool = False, corpo: Optional[dict[str, Any]] = None) -> tuple[Optional[Any], Optional[discord.Guild], Optional[int], Optional[web.Response]]:
        s, erro = await self.k._entrada(request, escrita=escrita)
        if erro:
            return None, None, None, erro
        bruto = (corpo or {}).get("guild_id") if corpo is not None else request.query.get("guild_id", "")
        try:
            gid = int(str(bruto))
        except (TypeError, ValueError):
            return None, None, None, self.k._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.k.pode_gerir(int(s["user_id"]), gid):
            return None, None, None, self.k._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        guild = self.bot.get_guild(gid)
        if guild is None:
            return None, None, None, self.k._erro(409, "kiza_ausente", "A Kiza não está nesse servidor. Convide-a primeiro.")
        return s, guild, gid, None

    # ------------------------------------------------------------------ seletores
    async def canais(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        todos = request.query.get("tipo", "texto") == "todos"
        eu = guild.me
        itens = []
        for c in guild.channels:
            if c.type == discord.ChannelType.category:
                continue
            if not todos and c.type not in ENVIAVEIS:
                continue
            perms = c.permissions_for(eu) if eu is not None else None
            if perms is None or not perms.view_channel:
                continue  # a Kiza nem enxerga: não aparece
            faltas = []
            if c.type in ENVIAVEIS:
                for attr, nome in (("send_messages", "Enviar Mensagens"), ("embed_links", "Incorporar Links")):
                    if not getattr(perms, attr, False):
                        faltas.append(nome)
            categoria = c.category.name if getattr(c, "category", None) else ""
            itens.append({"id": str(c.id), "nome": c.name, "tipo": TIPOS.get(c.type, str(c.type.name)), "categoria": categoria, "posicao": c.position,
                          "pode_enviar": c.type in ENVIAVEIS and not faltas, "faltas": faltas})
        itens.sort(key=lambda x: (x["categoria"].lower(), x["posicao"], x["nome"].lower()))
        return self.painel.json({"canais": itens})

    async def cargos(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        topo = guild.me.top_role.position if guild.me is not None else 0
        pode_gerir_cargos = bool(guild.me and guild.me.guild_permissions.manage_roles)
        itens = []
        for r in guild.roles:
            if r.is_default():
                continue
            itens.append({"id": str(r.id), "nome": r.name, "cor": cor_hex(r.colour), "posicao": r.position,
                          "gerenciavel": bool(pode_gerir_cargos and not r.managed and r.position < topo)})
        itens.sort(key=lambda x: -x["posicao"])
        return self.painel.json({"cargos": itens, "kiza_gerencia_cargos": pode_gerir_cargos})

    async def membros(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        if not self.limite_busca.permitir(f"m{s['user_id']}"):
            return self.k._erro(429, "muitos_pedidos", "Muitas buscas seguidas. Espere um pouco.")
        q = request.query.get("q", "").strip()
        if len(q) < 2:
            return self.painel.json({"membros": [], "dica": "Digite pelo menos 2 letras."})
        try:
            achados = await guild.query_members(query=q[:32], limit=10)
        except Exception:
            ql = q.lower()
            achados = [m for m in guild.members if ql in m.display_name.lower() or ql in m.name.lower()][:10]
        return self.painel.json({"membros": [
            {"id": str(m.id), "nome": m.display_name, "usuario": m.name, "bot": bool(m.bot), "avatar": str(m.display_avatar.url) if getattr(m, "display_avatar", None) else None}
            for m in achados
        ]})

    # ------------------------------------------------------------------ variáveis e modelos prontos
    async def variaveis(self, request: web.Request) -> web.Response:
        """A tabela "Quais variáveis posso usar?" com valores REAIS: o servidor é o de verdade e a pessoa de exemplo é quem está logada no painel."""
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        membro = guild.get_member(int(s["user_id"]))
        valores = VAR.valores_membro(guild, membro) if membro is not None else VAR.exemplo_sem_pessoa(guild)
        return self.painel.json({
            "variaveis": [{"chave": c, "descricao": d, "de_pessoa": p, "valor": valores.get(c, "")} for c, d, p in VAR.DOC],
            "exemplo": valores, "so_link": list(VAR.SO_LINK),
        })

    async def modelos(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        return self.painel.json({"modelos": ME.listar()})

    # ------------------------------------------------------------------ embeds
    async def embeds_listar(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        linhas = await self.bot.banco.kiza_embeds_listar(gid)
        itens = []
        for r in linhas:
            try:
                d = json.loads(r["dados"])
            except ValueError:
                d = {}
            itens.append({"id": int(r["id"]), "nome": r["nome"], "titulo": d.get("titulo", ""), "cor": d.get("cor", "#e5731c"), "atualizado_em": int(r["atualizado_em"])})
        return self.painel.json({"embeds": itens})

    async def embed_ver(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request)
        if erro:
            return erro
        try:
            eid = int(request.match_info["id"])
        except ValueError:
            return self.k._erro(400, "id_invalido", "Embed inválido.")
        r = await self.bot.banco.kiza_embed_obter(gid, eid)
        if r is None:
            return self.k._erro(404, "nao_existe", "Esse embed não existe mais.")
        return self.painel.json({"id": eid, "nome": r["nome"], "dados": json.loads(r["dados"] or "{}")})

    async def embed_salvar(self, request: web.Request) -> web.Response:
        try:
            corpo = await request.json()
            assert isinstance(corpo, dict)
        except Exception:
            return self.k._erro(400, "pedido_invalido", "Pedido inválido.")
        s, guild, gid, erro = await self._guilda(request, escrita=True, corpo=corpo)
        if erro:
            return erro
        nome = str(corpo.get("nome") or "").strip()[: EK.LIMITES["nome_salvo"]]
        if not nome:
            return self.painel.json({"erro": "invalido", "erros": {"nome": "dê um nome ao embed (só você vê)"}}, 400)
        limpo, erros = EK.validar(corpo.get("dados"))
        erros.pop("vazio", None) if corpo.get("rascunho") else None
        if erros:
            return self.painel.json({"erro": "invalido", "erros": erros}, 400)
        try:
            eid = int(corpo.get("id") or 0)
        except (TypeError, ValueError):
            eid = 0
        novo_id = await self.bot.banco.kiza_embed_salvar(gid, eid, nome, json.dumps(limpo, ensure_ascii=False), int(s["user_id"]))
        if not novo_id:
            return self.k._erro(409, "limite", "Não deu para salvar (limite de 100 embeds ou embed que não existe mais).")
        return self.painel.json({"ok": True, "id": novo_id, "dados": limpo})

    async def embed_apagar(self, request: web.Request) -> web.Response:
        s, guild, gid, erro = await self._guilda(request, escrita=True)
        if erro:
            return erro
        try:
            eid = int(request.match_info["id"])
        except ValueError:
            return self.k._erro(400, "id_invalido", "Embed inválido.")
        ok = await self.bot.banco.kiza_embed_apagar(gid, eid)
        # se alguma função usava esse embed, ela volta a mandar só o texto (o módulo confere na hora de enviar)
        return self.painel.json({"ok": ok})

    async def embed_publicar(self, request: web.Request) -> web.Response:
        try:
            corpo = await request.json()
            assert isinstance(corpo, dict)
        except Exception:
            return self.k._erro(400, "pedido_invalido", "Pedido inválido.")
        s, guild, gid, erro = await self._guilda(request, escrita=True, corpo=corpo)
        if erro:
            return erro
        if not self.limite_publicar.permitir(f"p{s['user_id']}"):
            return self.k._erro(429, "muitos_pedidos", "Muitas publicações seguidas. Espere um minuto.")
        try:
            canal = guild.get_channel(int(str(corpo.get("canal_id"))))
        except (TypeError, ValueError):
            canal = None
        if canal is None or canal.type not in ENVIAVEIS:
            return self.k._erro(400, "canal_invalido", "Escolha um canal de texto ou de anúncios do servidor.")
        perms = canal.permissions_for(guild.me)
        faltas = [n for a, n in (("view_channel", "Ver Canal"), ("send_messages", "Enviar Mensagens"), ("embed_links", "Incorporar Links")) if not getattr(perms, a, False)]
        if faltas:
            return self.painel.json({"erro": "sem_permissao_no_canal", "mensagem": "A Kiza não consegue publicar nesse canal (faltam: " + ", ".join(faltas) + ").", "faltas": faltas}, 400)
        if corpo.get("embed_id"):
            r = await self.bot.banco.kiza_embed_obter(gid, int(corpo["embed_id"]))
            if r is None:
                return self.k._erro(404, "nao_existe", "Esse embed não existe mais.")
            dados = json.loads(r["dados"] or "{}")
        else:
            dados = corpo.get("dados")
        limpo, erros = EK.validar(dados)
        if erros:
            return self.painel.json({"erro": "invalido", "erros": erros}, 400)
        valores = VAR.valores_servidor(guild)  # publicar à mão não tem "quem entrou": as variáveis de pessoa viram "membro"
        valores.update({c: "membro" for c, _d, p in VAR.DOC if p and c not in VAR.SO_LINK})
        valores.update({c: "" for c in VAR.SO_LINK if c == "{user.avatar}"})
        conteudo = EK.trocar_variaveis(str(corpo.get("conteudo") or "")[:1800], valores) or None
        try:
            msg = await canal.send(content=conteudo, embed=EK.montar(limpo, valores), allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Painel: não consegui publicar o embed", exc_info=True)
            return self.k._erro(502, "discord_recusou", "O Discord recusou a mensagem. Confira as permissões e os links do embed.")
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=int(s["user_id"]), ator_nome=str(s["nome"]), acao="painel_embed_publicado", alvo_tipo="canal", depois=str(canal.id))
        return self.painel.json({"ok": True, "link": msg.jump_url, "mensagem_id": str(msg.id)})


def registrar(app: web.Application, bot: "Kiza", painel: "Painel", k: "PainelKiza") -> PainelDiscord:
    d = PainelDiscord(bot, painel, k)
    base = "/painel/api/kiza"
    app.add_routes([
        web.get(f"{base}/canais", d.canais),
        web.get(f"{base}/cargos", d.cargos),
        web.get(f"{base}/membros", d.membros),
        web.get(f"{base}/variaveis", d.variaveis),
        web.get(f"{base}/modelos", d.modelos),
        web.get(f"{base}/embeds", d.embeds_listar),
        web.get(f"{base}/embeds/{{id}}", d.embed_ver),
        web.put(f"{base}/embeds", d.embed_salvar),
        web.delete(f"{base}/embeds/{{id}}", d.embed_apagar),
        web.post(f"{base}/embeds/publicar", d.embed_publicar),
    ])
    return d
