"""API do PORTAL DO PARCEIRO (site): rascunho salvo, upload de imagem, checagem ao vivo, envio do pedido, status e painel do parceiro ativo.

Contrato em docs/API_PARCERIAS.md. Toda a lógica de negócio está em cogs/parcerias_portal.py (e cogs/parcerias.py); aqui só se confere a
sessão, a permissão (Gerenciar Servidor no servidor pedido, vinda do OAuth do login) e o formato do que chegou.
"""
from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, Optional

from aiohttp import web

from site_api import Limitador
from utils import portal as P

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

log = logging.getLogger("kiza.portal")
STATUS_PUBLICO = {"solicitada": "em_analise", "aguardando_vinculo": "em_analise", "em_analise": "em_analise", "ativa": "ativa", "pausada": "pausada",
                  "recusada": "recusada", "encerrada": "encerrada", "expirada": "encerrada"}


class Portal:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self.limite_upload = Limitador(12, 60)
        self.limite_escrita = Limitador(40, 60)
        self.limite_enviar = Limitador(6, 300)

    # ------------------------------------------------------------------ utilidades
    def _erro(self, status: int, erro: str, mensagem: str, **extra: Any) -> web.Response:
        return self.painel.json({"erro": erro, "mensagem": mensagem, **extra}, status)

    def cog(self) -> Any:
        return self.bot.get_cog("Parcerias")

    async def _entrada(self, request: web.Request, escrita: bool = False) -> tuple[Optional[Any], Optional[web.Response]]:
        """Sessão válida + limite de pedidos. Devolve (sessão, None) ou (None, resposta de erro)."""
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return None, self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos. Espere um pouco.")
        s = await self.painel.sessao(request)
        if s is None:
            return None, self._erro(401, "sem_sessao", "Sua sessão acabou. Entre com o Discord de novo.")
        if escrita and not self.limite_escrita.permitir(f"u{s['user_id']}"):
            return None, self._erro(429, "muitos_pedidos", "Calma: muitas alterações seguidas. Tente de novo em instantes.")
        if self.cog() is None:
            return None, self._erro(503, "indisponivel", "O sistema de parcerias não está disponível agora.")
        return s, None

    async def _guild_gerenciada(self, request: web.Request, s: Any, origem: str = "query") -> tuple[Optional[int], Optional[web.Response]]:
        bruto: Any = request.query.get("guild_id", "")
        if origem == "corpo":
            try:
                corpo = await request.json()
                bruto = corpo.get("guild_id", "") if isinstance(corpo, dict) else ""
            except Exception:
                bruto = ""
        try:
            gid = int(str(bruto))
        except ValueError:
            return None, self._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.bot.banco.ug_gerencia(int(s["user_id"]), gid):
            return None, self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor (entre de novo se acabou de receber).")
        return gid, None

    async def _corpo(self, request: web.Request) -> tuple[dict[str, Any], Optional[web.Response]]:
        try:
            corpo = await request.json()
        except Exception:
            return {}, self._erro(400, "json_invalido", "Pedido inválido.")
        if not isinstance(corpo, dict):
            return {}, self._erro(400, "json_invalido", "Pedido inválido.")
        return corpo, None

    @staticmethod
    def _resumo_parceria(p: Any) -> dict[str, Any]:
        return {
            "id": int(p["id"]), "status": STATUS_PUBLICO.get(p["status"], p["status"]), "modalidade": p["modalidade"] if p["status"] in ("ativa", "pausada") else p["modalidade_pedida"],
            "modalidade_pedida": p["modalidade_pedida"], "mensagem_equipe": (p["motivo"] or None), "atualizado_em": int(max(p["aprovado_em"] or 0, p["vinculado_em"] or 0, p["criado_em"] or 0)),
        }

    # ------------------------------------------------------------------ GET /portal
    async def portal(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        banco, cog = self.bot.banco, self.cog()
        casa = cog.guild_casa()
        a = await cog.ajustes(casa.id) if casa else {}
        servidores = []
        for r in await banco.ug_gerenciados(int(s["user_id"])):
            gid = int(r["guild_id"])
            if casa is not None and gid == casa.id:
                continue
            p = await banco.parceria_do_servidor(gid)
            rasc = await banco.rascunho_obter(gid)
            parceria = self._resumo_parceria(p) if p is not None else ({"id": 0, "status": "rascunho", "modalidade": rasc["dados"].get("modalidade_pedida", "normal"), "modalidade_pedida": rasc["dados"].get("modalidade_pedida", "normal"),
                                                                         "mensagem_equipe": None, "atualizado_em": rasc["atualizado_em"]} if rasc is not None else None)
            servidores.append({"guild_id": str(gid), "nome": r["nome"], "icone": r["icone"] or None, "kiza_presente": self.bot.get_guild(gid) is not None, "parceria": parceria})
        return self.painel.json({
            "usuario": {"id": str(s["user_id"]), "nome": s["nome"]}, "convite_kiza": cog.link_kiza(),
            "requisitos": {"normal": {"membros": a.get("parceria_normal_membros"), "dias": a.get("parceria_normal_dias")}, "mega": {"membros": a.get("parceria_mega_membros"), "dias": a.get("parceria_mega_dias")},
                           "teto_mega": a.get("parceria_mega_max"), "mega_ativas": await banco.parcerias_mega_ativas()},
            "servidores": servidores,
        })

    # ------------------------------------------------------------------ rascunho
    @staticmethod
    def _rascunho_saida(gid: int, r: Optional[dict[str, Any]]) -> dict[str, Any]:
        dados, _ = P.validar_rascunho({}, r["dados"] if r else None)
        faltando = P.faltando_para_enviar(dados)
        return {**dados, "guild_id": str(gid), "id": gid, "atualizado_em": r["atualizado_em"] if r else None, "pronto_para_enviar": not faltando, "faltando": faltando}

    async def rascunho_ler(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        r = await self.bot.banco.rascunho_obter(gid)
        return self.painel.json(self._rascunho_saida(gid, r) if r else None)

    async def rascunho_salvar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        casa = self.cog().guild_casa()
        if casa is not None and gid == casa.id:
            return self._erro(400, "servidor_da_casa", "Esse é o servidor da própria VULPUS.")
        banco = self.bot.banco
        if (v := await banco.parceria_viva_do_servidor(gid)) is not None and v["status"] in ("em_analise",):
            return self._erro(409, "em_analise", "O pedido já foi enviado e está em análise. Aguarde a resposta da equipe.")
        atual = await banco.rascunho_obter(gid)
        dados, erros = P.validar_rascunho(corpo, atual["dados"] if atual else None)
        # imagens: só valem se foram enviadas para ESTE servidor por esta pessoa
        for chave in ("banner_id", "logo_id"):
            ident = dados.get(chave)
            if ident and ident != (atual["dados"].get(chave) if atual else None):
                img = await banco.imagem_obter(ident)
                if img is None or int(img["guild_id"]) != gid or int(img["user_id"]) != int(s["user_id"]):
                    erros[chave] = "Imagem não encontrada: envie de novo."
                    dados[chave] = atual["dados"].get(chave) if atual else None
        if erros:
            await banco.rascunho_salvar(gid, int(s["user_id"]), dados, dados["etapa"])  # o que estava certo é salvo mesmo assim
            return self.painel.json({"erro": "invalido", "mensagem": "Corrija os campos marcados.", "erros": erros, **self._rascunho_saida(gid, await banco.rascunho_obter(gid))}, 400)
        await banco.rascunho_salvar(gid, int(s["user_id"]), dados, dados["etapa"])
        return self.painel.json(self._rascunho_saida(gid, await banco.rascunho_obter(gid)))

    # ------------------------------------------------------------------ imagens
    async def imagem_enviar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        if not self.limite_upload.permitir(f"u{s['user_id']}"):
            return self._erro(429, "muitos_pedidos", "Muitos envios seguidos. Espere um minuto.")
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        tipo = request.query.get("tipo", "")
        if tipo not in P.LADO_MAX:
            return self._erro(400, "tipo_invalido", "Tipo de imagem inválido (banner ou logo).")
        banco = self.bot.banco
        if await banco.imagens_do_servidor(gid) >= 12:
            return self._erro(429, "imagens_demais", "Esse servidor já tem imagens demais guardadas. Use as que já enviou.")
        try:
            leitor = await request.multipart()
            campo = await leitor.next()
            if campo is None or campo.name != "arquivo":
                return self._erro(400, "sem_arquivo", "Envie o arquivo no campo 'arquivo'.")
            bruto = bytearray()
            while True:
                pedaco = await campo.read_chunk(64 * 1024)
                if not pedaco:
                    break
                bruto += pedaco
                if len(bruto) > P.MAX_IMAGEM_BYTES:
                    return self._erro(413, "grande_demais", "A imagem passa de 3 MB. Reduza e tente de novo.")
        except Exception:
            return self._erro(400, "envio_invalido", "Não consegui ler o arquivo enviado.")
        try:
            mime, dados, tamanho = P.processar_imagem(bytes(bruto), tipo)
        except P.ImagemInvalida as e:
            return self._erro(400, "imagem_invalida", str(e))
        ident = P.novo_id_imagem()
        await banco.imagem_salvar(ident, gid, int(s["user_id"]), tipo, mime, dados)
        return self.painel.json({"imagem_id": ident, "url": f"/painel/api/parceiros/imagem/{ident}", "largura": tamanho[0], "altura": tamanho[1]})

    async def imagem_ver(self, request: web.Request) -> web.Response:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        ident = request.match_info.get("id", "")
        if not P._ID_IMAGEM.match(ident):
            return self._erro(404, "nao_achei", "Imagem não encontrada.")
        img = await self.bot.banco.imagem_obter(ident)
        if img is None:
            return self._erro(404, "nao_achei", "Imagem não encontrada.")
        # o id tem 96 bits aleatórios (é o segredo): serve para o <img> do site mostrar a prévia antes da aprovação, sem precisar de cabeçalho
        cab = {"Content-Type": img["mime"], "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "default-src 'none'", "Cross-Origin-Resource-Policy": "cross-origin",
               "Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=86400" if img["aprovada"] else "private, max-age=300"}
        return web.Response(body=bytes(img["dados"]), headers=cab)

    async def imagem_apagar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        ident = request.match_info.get("id", "")
        img = await self.bot.banco.imagem_obter(ident) if P._ID_IMAGEM.match(ident) else None
        if img is None or int(img["user_id"]) != int(s["user_id"]) or img["aprovada"]:
            return self._erro(404, "nao_achei", "Imagem não encontrada.")
        await self.bot.banco.imagem_apagar(ident)
        return self.painel.json({"ok": True})

    # ------------------------------------------------------------------ checagem, canal, envio, status
    async def checagem(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        return self.painel.json(await self.cog().portal_checagem(gid))

    async def canal(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        try:
            gid = int(str(corpo.get("guild_id", "")))
            canal_id = int(str(corpo.get("canal_id", "")))
        except ValueError:
            return self._erro(400, "invalido", "Servidor ou canal inválido.")
        if not await self.bot.banco.ug_gerencia(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        guild = self.bot.get_guild(gid)
        canal = guild.get_channel(canal_id) if guild is not None else None
        if canal is None:
            return self._erro(400, "canal_invalido", "Não achei esse canal. A Kiza precisa estar no servidor.")
        faltas = self.cog().faltas_no_canal(guild, canal)
        if faltas:
            return self._erro(400, "sem_permissao_no_canal", "A Kiza não consegue falar nesse canal (faltam: " + ", ".join(faltas) + ").")
        banco = self.bot.banco
        p = await banco.parceria_viva_do_servidor(gid)
        if p is not None:
            await banco.parceria_atualizar(p["id"], canal_parceiro_id=canal_id)
            for d in await banco.destinos_da_parceria(p["id"]):
                if d["direcao"] == "vulpus_no_parceiro":
                    await banco.destino_definir_canal(d["id"], canal_id)
        atual = await banco.rascunho_obter(gid)
        dados, _ = P.validar_rascunho({"canal_id": str(canal_id)}, atual["dados"] if atual else None)
        await banco.rascunho_salvar(gid, int(s["user_id"]), dados, dados["etapa"])
        return self.painel.json({"ok": True})

    async def canal_kiza(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        try:
            gid = int(str(corpo.get("guild_id", "")))
            canal_id = int(str(corpo.get("canal_id", "")))
        except ValueError:
            return self._erro(400, "invalido", "Servidor ou canal inválido.")
        if not await self.bot.banco.ug_gerencia(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        ok, texto = await self.cog().definir_canal_kiza(gid, canal_id)
        return self.painel.json({"ok": ok, "mensagem": texto}, 200 if ok else 400)

    async def enviar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        if not self.limite_enviar.permitir(f"u{s['user_id']}"):
            return self._erro(429, "muitos_pedidos", "Muitos envios seguidos. Espere alguns minutos.")
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        try:
            gid = int(str(corpo.get("guild_id", "")))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        status, saida = await self.cog().portal_enviar(int(s["user_id"]), s["nome"], gid)
        return self.painel.json(saida, status)

    async def status(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        banco = self.bot.banco
        p = await banco.parceria_do_servidor(gid)
        hist = [{"quando": int(h["quando"]), "texto": h["texto"]} for h in await banco.phist_lista(gid, 20)]
        if p is None:
            rasc = await banco.rascunho_obter(gid)
            return self.painel.json({"status": "rascunho" if rasc else "nenhuma", "modalidade": None, "historico": hist, "mensagem_equipe": None, "pendencias": []})
        pend = json.loads(p["cartao_pendente"] or "{}")
        pendencias = [n for n, c in (("descricao", "descricao"), ("texto", "texto"), ("banner", "banner_id"), ("logo", "logo_id"), ("cor", "cor")) if c in pend and pend.get(c) != json.loads(p["cartao"] or "{}").get(c)] if p["status"] != "em_analise" else []
        r = self._resumo_parceria(p)
        return self.painel.json({"status": r["status"], "modalidade": r["modalidade"], "historico": hist, "mensagem_equipe": r["mensagem_equipe"], "pendencias": pendencias, "id": r["id"]})

    # ------------------------------------------------------------------ painel do parceiro ativo
    async def _parceria_do_parceiro(self, request: web.Request, s: Any, corpo: bool = True) -> tuple[Optional[Any], Optional[web.Response]]:
        gid, erro = await self._guild_gerenciada(request, s, "corpo" if corpo else "query")
        if erro:
            return None, erro
        p = await self.bot.banco.parceria_viva_do_servidor(gid)
        if p is None:
            return None, self._erro(404, "sem_parceria", "Esse servidor não tem parceria em andamento.")
        return p, None

    async def acao(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        nome = request.match_info["acao"]
        p, erro = await self._parceria_do_parceiro(request, s)
        if erro:
            return erro
        cog, uid = self.cog(), int(s["user_id"])
        if nome == "renovar":
            status, saida = await cog.portal_renovar(p)
            return self.painel.json(saida, status)
        if nome == "enviar_agora":
            ok, texto = await cog.enviar_agora(p["id"], uid, "parceiro")
            return self.painel.json({"ok": ok, "mensagem": texto.replace("🦊 ", "")}, 200 if ok else 429)
        if nome == "pausar":
            ok, texto = await cog.pausar(p["id"], uid, "pausada pelo próprio parceiro no portal")
        elif nome == "reativar":
            ok, texto = await cog.reativar(p["id"], uid)
        else:  # sair
            ok, texto = await cog.encerrar(p["id"], uid, "o parceiro saiu pelo portal")
        return self.painel.json({"ok": ok, "mensagem": texto.replace("🦊 ", "")}, 200 if ok else 409)

    async def editar(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        corpo, erro = await self._corpo(request)
        if erro:
            return erro
        try:
            gid = int(str(corpo.get("guild_id", "")))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.bot.banco.ug_gerencia(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        p = await self.bot.banco.parceria_viva_do_servidor(gid)
        if p is None:
            return self._erro(404, "sem_parceria", "Esse servidor não tem parceria em andamento.")
        for chave in ("banner_id", "logo_id"):  # imagem nova precisa ter sido enviada por esta pessoa para este servidor
            ident = corpo.get(chave)
            if ident:
                img = await self.bot.banco.imagem_obter(ident) if isinstance(ident, str) and P._ID_IMAGEM.match(ident) else None
                if img is None or int(img["guild_id"]) != gid or int(img["user_id"]) != int(s["user_id"]):
                    return self._erro(400, "invalido", "Imagem não encontrada: envie de novo.", erros={chave: "Imagem não encontrada: envie de novo."})
        status, saida = await self.cog().portal_editar(int(s["user_id"]), p, corpo)
        return self.painel.json(saida, status)

    async def estatisticas(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        p, erro = await self._parceria_do_parceiro(request, s, corpo=False)
        if erro:
            return erro
        return self.painel.json(await self.cog().portal_estatisticas(p))

    async def previa(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        gid, erro = await self._guild_gerenciada(request, s)
        if erro:
            return erro
        return self.painel.json(await self.cog().portal_previa(gid))


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Portal:
    p = Portal(bot, painel)
    base = "/painel/api/parceiros"
    app.add_routes(
        [
            web.get(f"{base}/portal", p.portal),
            web.get(f"{base}/rascunho", p.rascunho_ler),
            web.put(f"{base}/rascunho", p.rascunho_salvar),
            web.post(f"{base}/imagem", p.imagem_enviar),
            web.get(f"{base}/imagem/{{id}}", p.imagem_ver),
            web.delete(f"{base}/imagem/{{id}}", p.imagem_apagar),
            web.get(f"{base}/checagem", p.checagem),
            web.post(f"{base}/canal", p.canal),
            web.post(f"{base}/canal_kiza", p.canal_kiza),
            web.post(f"{base}/enviar", p.enviar),
            web.get(f"{base}/status", p.status),
            web.post(f"{base}/{{acao:renovar|pausar|reativar|sair|enviar_agora}}", p.acao),
            web.put(f"{base}/editar", p.editar),
            web.get(f"{base}/estatisticas", p.estatisticas),
            web.get(f"{base}/previa", p.previa),
            web.options(f"{base}/{{qualquer:.*}}", painel.preflight),
        ]
    )
    return p
