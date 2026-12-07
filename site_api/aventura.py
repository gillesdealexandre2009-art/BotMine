"""API de VULPUS: Forgotten Depths (Daily Aventura): /painel/api/aventura/*.

O navegador joga; o servidor decide. Aqui só se confere a sessão, o formato do pedido e o limite de pedidos. As regras (masmorra da
semente, vizinhança, tempo mínimo, teto diário, pagamento atômico) ficam em utils/aventura.py, utils/aventura_servico.py e database/aventura.py.
Contrato e limitações: docs/AVENTURA.md.
"""
from __future__ import annotations

import secrets
import time
from typing import TYPE_CHECKING, Any, Optional

from aiohttp import web

from site_api import Limitador
from utils import aventura as A
from utils import aventura_servico as S

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

MENSAGENS = {
    "ja_ativa": "Você já tem uma partida em andamento. Termine ou pare por aqui antes de começar outra.",
    "daily_feito": "O Daily de hoje já foi levado (pela Aventura ou pelo /daily). Você ainda pode treinar, sem Caudas.",
    "desligado": "A Aventura está desligada pela equipe agora.",
    "partida_inexistente": "Essa partida não existe.",
    "partida_encerrada": "Essa partida já terminou.",
    "expirada": "Essa partida passou do tempo máximo e foi encerrada.",
    "sala_invalida": "Sala inválida.",
    "sala_repetida": "Essa sala já foi limpa.",
    "sala_inacessivel": "Essa sala ainda não está ao alcance.",
    "rapido_demais": "A sala foi dada como limpa rápido demais. Tente de novo.",
    "reliquia_invalida": "Relíquia inválida para essa sala.",
    "chefe_vivo": "O Guardião ainda está de pé.",
    "desfecho_invalido": "Pedido inválido.",
    "confirmacao": "Falta confirmar que quer parar por aqui.",
}


def partida_json(p: dict[str, Any], agora_s: Optional[int] = None) -> dict[str, Any]:
    agora_s = int(time.time()) if agora_s is None else agora_s
    return {
        "id": p["id"], "modo": p["modo"], "estado": p["estado"], "semente": p["semente"], "limpas": p["limpas"], "reliquias": p["reliquias"], "hp": p["hp"], "hp_max": p["hp_max"],
        "inimigos": p["inimigos"], "tesouros": p["tesouros"], "acumulado": p["acumulado"], "garantido": p["garantido"], "perdido": p["perdido"], "limitado": p["limitado"],
        "criado_em": p["criado_em"], "encerrado_em": p["encerrado_em"], "expira_em": p["expira_em"], "restante_s": max(0, p["expira_em"] - agora_s) if p["estado"] == "ativa" else 0,
        "salas_limpas": len(p["limpas"]),
    }


class Aventura:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self.limite_leitura = Limitador(60, 60)
        self.limite_escrita = Limitador(90, 60)  # uma sala limpa por vez; 90/min cobre o jogo inteiro com folga
        self.limite_inicio = Limitador(12, 300)

    def _erro(self, status: int, erro: str, **extra: Any) -> web.Response:
        return self.painel.json({"ok": False, "erro": erro, "mensagem": MENSAGENS.get(erro, "Não foi possível."), **extra}, status)

    async def _entrada(self, request: web.Request, escrita: bool = False, inicio: bool = False) -> tuple[Optional[Any], Any, Optional[web.Response]]:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return None, None, self._erro(429, "muitos_pedidos")
        s = await self.painel.sessao(request)
        if s is None:
            return None, None, self._erro(401, "sem_sessao")
        lim = self.limite_inicio if inicio else (self.limite_escrita if escrita else self.limite_leitura)
        if not lim.permitir(f"u{s['user_id']}"):
            return None, None, self._erro(429, "muitos_pedidos")
        guild = self.bot.get_guild(int(s["guild_id"]))
        if guild is None or guild.get_member(int(s["user_id"])) is None:
            return None, None, self._erro(403, "nao_membro")
        return s, guild, None

    async def _corpo(self, request: web.Request) -> dict[str, Any]:
        try:
            c = await request.json()
        except Exception:
            return {}
        return c if isinstance(c, dict) else {}

    async def _assentar(self, guild: Any, uid: int) -> None:
        """Antes de qualquer resposta: fecha a partida vencida da pessoa e refaz Daily que ficou pendente."""
        agora_s = int(time.time())
        ativa = await self.bot.banco.aventura_ativa(guild.id, uid)
        if ativa is not None and ativa["expira_em"] < agora_s:
            await S.encerrar(self.bot, guild, uid, ativa["id"], "expirada")
        for p in await self.bot.banco.aventura_daily_pendentes():
            if p["user_id"] == uid and p["guild_id"] == guild.id:
                await S.liquidar_daily(self.bot, guild, uid, p)

    # ------------------------------------------------------------------ GET estado
    async def estado(self, request: web.Request) -> web.Response:
        s, guild, erro = await self._entrada(request)
        if erro:
            return erro
        uid = int(s["user_id"])
        banco = self.bot.banco
        await self._assentar(guild, uid)
        cfg = await S.configuracao(self.bot, guild.id)
        hoje = S.hoje_iso()
        ativa = await banco.aventura_ativa(guild.id, uid)
        feito = await S.daily_resgatado_hoje(self.bot, guild.id, uid)
        perfil = await banco.aventura_perfil(guild.id, uid)
        novas = A.conquistas_novas(perfil, set(perfil["conquistas"]))
        if novas:
            await banco.aventura_conquistas_dar(guild.id, uid, novas)
            perfil["conquistas"] += novas
        usado = await banco.aventura_dia_usado(guild.id, uid, hoje)
        economia = await banco.obter_perfil(guild.id, uid)
        jornada = await banco.jornada_perfil(guild.id, uid)
        motivo = None if not feito else "resgatado"
        if ativa is not None and ativa["modo"] == "daily":
            motivo = "em_andamento"
        if not cfg["ligado"]:
            motivo = "desligado"
        masmorra = None
        if ativa is not None:
            m = A.gerar(ativa["semente"])
            masmorra = {"salas": [{k: sl[k] for k in ("id", "x", "y", "viz", "tipo", "inimigos", "valor", "dist")} for sl in m["salas"]], "chefe": m["chefe"]}
        return self.painel.json({
            "ok": True, "ligado": bool(cfg["ligado"]), "hoje": hoje,
            "daily": {"disponivel": motivo is None, "motivo": motivo, "sequencia": int(economia["daily_streak"]), "sequencia_jornada": int(jornada["streak"]), "resgatado_hoje": feito},
            "limite": {"dia": cfg["limite_dia"], "usado": usado, "restante": max(0, cfg["limite_dia"] - usado), "bonus_vitoria": cfg["bonus_vitoria"]},
            "ativa": partida_json(ativa) if ativa else None, "masmorra": masmorra,
            "perfil": {k: v for k, v in perfil.items() if k != "conquistas"},
            "conquistas": [{"id": k, "nome": n[0], "texto": n[1], "ok": k in perfil["conquistas"]} for k, n in A.NOMES_CONQUISTAS.items()],
            "historico": [partida_json(p) | {"dia": p["dia"]} for p in await banco.aventura_historico(guild.id, uid, 8)],
            "config": {"duracao_min": cfg["duracao_min"]},
        })

    # ------------------------------------------------------------------ POST iniciar
    async def iniciar(self, request: web.Request) -> web.Response:
        s, guild, erro = await self._entrada(request, escrita=True, inicio=True)
        if erro:
            return erro
        uid = int(s["user_id"])
        corpo = await self._corpo(request)
        modo = corpo.get("modo")
        if modo not in ("daily", "livre"):
            return self._erro(400, "modo_invalido")
        cfg = await S.configuracao(self.bot, guild.id)
        if not cfg["ligado"]:
            return self._erro(403, "desligado")
        await self._assentar(guild, uid)
        if modo == "daily" and await S.daily_resgatado_hoje(self.bot, guild.id, uid):
            return self._erro(409, "daily_feito")
        er, p = await self.bot.banco.aventura_criar(guild.id, uid, secrets.token_hex(12), modo, S.hoje_iso(), secrets.randbits(32), cfg["duracao_min"] * 60, S.PADRAO_HP)
        if er or p is None:
            return self._erro(409, er or "invalida")
        m = A.gerar(p["semente"])
        usado = await self.bot.banco.aventura_dia_usado(guild.id, uid, S.hoje_iso())
        return self.painel.json({
            "ok": True, "partida": partida_json(p), "limite": {"dia": cfg["limite_dia"], "usado": usado, "restante": max(0, cfg["limite_dia"] - usado), "bonus_vitoria": cfg["bonus_vitoria"]},
            "masmorra": {"salas": [{k: sl[k] for k in ("id", "x", "y", "viz", "tipo", "inimigos", "valor", "dist")} for sl in m["salas"]], "chefe": m["chefe"]},
        })

    # ------------------------------------------------------------------ POST sala
    async def sala(self, request: web.Request) -> web.Response:
        s, guild, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        uid = int(s["user_id"])
        c = await self._corpo(request)
        pid, sala_id, hp, hp_max, rel = c.get("id"), c.get("sala"), c.get("hp"), c.get("hp_max"), c.get("reliquia")
        ints = all(isinstance(x, int) and not isinstance(x, bool) for x in (sala_id, hp, hp_max))
        if not isinstance(pid, str) or len(pid) > 40 or not ints or not (rel is None or isinstance(rel, str)):
            return self._erro(400, "pedido_invalido")

        def validar(p: dict[str, Any], decorrido_ms: int) -> tuple[Optional[str], Optional[dict[str, Any]]]:
            return A.validar_sala(A.gerar(p["semente"]), p["limpas"], sala_id, decorrido_ms, rel)

        er, p = await self.bot.banco.aventura_sala(pid, guild.id, uid, validar, int(time.time() * 1000), hp, hp_max, [], rel)
        if er:
            if er == "expirada":
                await S.encerrar(self.bot, guild, uid, pid, "expirada")
            extra: dict[str, Any] = {}
            if er == "rapido_demais" and p is not None and isinstance(sala_id, int) and 0 <= sala_id < len(A.gerar(p["semente"])["salas"]):  # diz quanto falta, para o jogo tentar de novo sozinho
                falta = A.tempo_minimo_ms(A.gerar(p["semente"])["salas"][sala_id]) - (int(time.time() * 1000) - p["ultimo_ckpt"])
                extra["espere_ms"] = max(200, min(falta, 60000))
            return self._erro(409 if er not in ("partida_inexistente",) else 404, er, partida=partida_json(p) if p else None, **extra)
        return self.painel.json({"ok": True, "partida": partida_json(p) if p else None})

    # ------------------------------------------------------------------ POST finalizar
    async def finalizar(self, request: web.Request) -> web.Response:
        s, guild, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        uid = int(s["user_id"])
        c = await self._corpo(request)
        pid, des = c.get("id"), c.get("desfecho")
        if not isinstance(pid, str) or len(pid) > 40 or des not in ("extrair", "morte", "vitoria"):
            return self._erro(400, "pedido_invalido")
        if des == "extrair" and c.get("confirmar") is not True:
            return self._erro(400, "confirmacao")
        er, p, daily = await S.encerrar(self.bot, guild, uid, pid, {"extrair": "extraida"}.get(des, des))
        if er or p is None:
            return self._erro(409 if er != "partida_inexistente" else 404, er or "invalida")
        cfg = await S.configuracao(self.bot, guild.id)
        usado = await self.bot.banco.aventura_dia_usado(guild.id, uid, p["dia"])
        economia = await self.bot.banco.obter_perfil(guild.id, uid)
        return self.painel.json({
            "ok": True, "partida": partida_json(p), "daily": daily, "novas_conquistas": [{"id": k, "nome": A.NOMES_CONQUISTAS[k][0]} for k in p.get("conquistas_novas", [])],
            "limite": {"dia": cfg["limite_dia"], "usado": usado, "restante": max(0, cfg["limite_dia"] - usado)},
            "sequencia": int(economia["daily_streak"]), "saldo": int(economia["saldo"]),
        })


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> Aventura:
    a = Aventura(bot, painel)
    base = "/painel/api/aventura"
    app.add_routes([
        web.get(f"{base}/estado", a.estado),
        web.post(f"{base}/iniciar", a.iniciar),
        web.post(f"{base}/sala", a.sala),
        web.post(f"{base}/finalizar", a.finalizar),
        web.options(f"{base}/{{qualquer:.*}}", painel.preflight),
    ])
    return a
