"""API do PAINEL DA KIZA (base): módulos por servidor (todos DESLIGADOS por padrão), registro de alterações e endpoint de SAÚDE.

Segurança (seção 15 do diagnóstico):
- Quem muda um módulo precisa ter Gerenciar Servidor, conferido AO VIVO no Discord quando a Kiza está no servidor (a lista do login pode ter até 7 dias).
- Toda escrita grava, na mesma transação, quem mudou o quê (antes e depois, sem segredos). A configuração passa por `utils.painel_modulos.validar_config`.
- O endpoint de saúde (`/painel/api/saude`) só responde com o token `KIZA_SAUDE_TOKEN` no cabeçalho `X-Saude-Token` (é o "painel do Claude Code": diagnóstico sem acesso aos logs).
  Ele nunca devolve chaves, tokens, textos de mensagens nem dados de membros: só versão, laços, contagens e erros recentes já limpos de segredos.
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import re
import time
from collections import deque
from typing import TYPE_CHECKING, Any, Optional

from aiohttp import web

import config
from site_api import Limitador
from utils import painel_modulos as PM
from utils.permissoes import nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza
    from site_api import Painel

log = logging.getLogger("kiza.painel_kiza")
INICIO = time.time()
_SEGREDO = re.compile(r"(ptlc_[A-Za-z0-9]+|sk-[A-Za-z0-9_-]{8,}|Bearer\s+[A-Za-z0-9._-]+|[A-Za-z0-9_-]{24,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{20,})")


def limpar_segredos(texto: str) -> str:
    """Tira de uma linha de log o que parece chave, token ou senha (nunca devolvemos isso em endpoint nenhum)."""
    return _SEGREDO.sub("[segredo]", str(texto))[:300]


class ErrosRecentes(logging.Handler):
    """Guarda os últimos erros (nível ERROR ou acima) já sem segredos, só em memória, para o endpoint de saúde."""

    def __init__(self, maximo: int = 30) -> None:
        super().__init__(level=logging.ERROR)
        self.itens: deque[dict[str, Any]] = deque(maxlen=maximo)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.itens.append({"em": int(record.created), "logger": record.name[:40], "mensagem": limpar_segredos(record.getMessage())})
        except Exception:  # um erro de log nunca derruba nada
            pass


class PainelKiza:
    def __init__(self, bot: "Kiza", painel: "Painel") -> None:
        self.bot, self.painel = bot, painel
        self.limite_escrita = Limitador(30, 60)
        self.erros = ErrosRecentes()
        self._teste_bv: dict[int, float] = {}
        logging.getLogger().addHandler(self.erros)

    def _erro(self, status: int, erro: str, mensagem: str) -> web.Response:
        return self.painel.json({"erro": erro, "mensagem": mensagem}, status)

    async def _entrada(self, request: web.Request, escrita: bool = False) -> tuple[Optional[Any], Optional[web.Response]]:
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return None, self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos. Espere um pouco.")
        s = await self.painel.sessao(request)
        if s is None:
            return None, self._erro(401, "sem_sessao", "Sua sessão acabou. Entre com o Discord de novo.")
        if escrita and not self.limite_escrita.permitir(f"k{s['user_id']}"):
            return None, self._erro(429, "muitos_pedidos", "Calma: muitas alterações seguidas.")
        return s, None

    async def pode_gerir(self, user_id: int, guild_id: int) -> bool:
        """Gerenciar Servidor, conferido AO VIVO quando a Kiza está no servidor (e a lista do login só quando ela não está)."""
        banco = self.bot.banco
        if not await banco.ug_gerencia(user_id, guild_id):
            return False
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return True
        membro = guild.get_member(user_id)
        if membro is None:
            try:
                membro = await guild.fetch_member(user_id)
            except Exception:
                return False
        perms = getattr(membro, "guild_permissions", None)
        return bool(perms and (perms.manage_guild or perms.administrator))

    async def eh_equipe(self, user_id: int) -> bool:
        casa = self.painel.guild()
        membro = casa.get_member(user_id) if casa else None
        return bool(membro is not None and await nivel_do_membro(self.bot, membro) >= config.NIVEL_STAFF)

    # ------------------------------------------------------------------ módulos
    @staticmethod
    def _saida_modulos(guild_id: int, estado: dict[str, dict[str, Any]], escopo: str) -> list[dict[str, Any]]:
        saida = []
        for chave, m in PM.catalogo(escopo).items():
            e = estado.get(chave)
            saida.append({
                "chave": chave, "nome": m["nome"], "aviso": m["aviso"], "disponivel": m["disponivel"], "escopo": m["escopo"],
                "ligada": bool(e and e["ligada"]), "config": {**PM.padrao(chave), **(e["config"] if e else {})},
                "campos": {n: {"tipo": c[0], "padrao": c[1], "min": c[2], "max": c[3]} for n, c in m["campos"].items()},
                "atualizado_em": e["atualizado_em"] if e else None,
            })
        return saida

    async def servidores(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        banco = self.bot.banco
        casa = self.painel.guild()
        itens = []
        for r in await banco.ug_gerenciados(int(s["user_id"])):
            gid = int(r["guild_id"])
            itens.append({"guild_id": str(gid), "nome": r["nome"], "icone": r["icone"] or None, "kiza_presente": self.bot.get_guild(gid) is not None, "casa": bool(casa and casa.id == gid)})
        return self.painel.json({"servidores": itens, "equipe": await self.eh_equipe(int(s["user_id"]))})

    async def modulos(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        try:
            gid = int(request.query.get("guild_id", ""))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        uid = int(s["user_id"])
        if not await self.pode_gerir(uid, gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        casa = self.painel.guild()
        escopo = "equipe" if (casa and casa.id == gid and await self.eh_equipe(uid)) else "servidor"
        return self.painel.json({"guild_id": str(gid), "modulos": self._saida_modulos(gid, await self.bot.banco.kiza_modulos(gid), escopo), "padrao": "tudo desligado"})

    async def salvar_modulo(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
            gid = int(str(corpo.get("guild_id", "")))
            chave = str(corpo.get("chave", ""))
            ligada = corpo.get("ligada")
        except Exception:
            return self._erro(400, "pedido_invalido", "Pedido inválido.")
        if chave not in PM.MODULOS or not isinstance(ligada, bool):
            return self._erro(400, "pedido_invalido", "Módulo ou estado inválido.")
        uid = int(s["user_id"])
        if not await self.pode_gerir(uid, gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        m = PM.MODULOS[chave]
        casa = self.painel.guild()
        if m["escopo"] == "equipe" and not (casa and casa.id == gid and await self.eh_equipe(uid)):
            return self._erro(403, "so_equipe", "Esse módulo é só da equipe da casa.")
        if ligada and not m["disponivel"]:
            return self._erro(409, "em_breve", "Esse módulo ainda não está disponível.")
        if self.bot.get_guild(gid) is None and ligada:
            return self._erro(409, "kiza_ausente", "Convide a Kiza para o servidor antes de ligar uma função.")
        if chave == "ia_propria" and ligada:
            reg = await self.bot.banco.kiza_chave_obter(gid)
            if reg is None or reg["estado"] != "ok":
                return self._erro(409, "sem_chave", "Cole e teste a sua chave de IA antes de ligar o modo IA.")
        atual = await self.bot.banco.kiza_modulo_config(gid, chave)
        base = atual if atual is not None else {}
        nova, erros = PM.validar_config(chave, {**base, **(corpo.get("config") if isinstance(corpo.get("config"), dict) else {})})
        if erros:
            return self.painel.json({"erro": "invalido", "erros": erros}, 400)
        await self.bot.banco.kiza_modulo_salvar(gid, chave, ligada, nova, uid)
        cog = self.bot.get_cog("Antivacuo")
        if cog is not None and chave == "antivacuo":
            cog.esquecer(gid)  # vale já na próxima mensagem
        return self.painel.json({"ok": True, "chave": chave, "ligada": ligada, "config": nova})

    async def auditoria(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        try:
            gid = int(request.query.get("guild_id", ""))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.pode_gerir(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        linhas = await self.bot.banco.kiza_auditoria(gid)
        return self.painel.json({"registros": [{"chave": r["chave"], "quem": str(r["user_id"]), "quando": int(r["quando"]), "antes": r["antes"], "depois": r["depois"]} for r in linhas]})

    # ------------------------------------------------------------------ boas-vindas: prévia (sem enviar) e mensagem de teste (1 por minuto)
    async def boas_vindas_previa(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        try:
            gid = int(request.query.get("guild_id", ""))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.pode_gerir(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        from cogs.boas_vindas_servidor import montar_mensagem
        from utils import variaveis as VAR

        guild = self.bot.get_guild(gid)
        cfg = {**PM.padrao("boas_vindas"), **(await self.bot.banco.kiza_modulo_config(gid, "boas_vindas") or {})}
        quem = guild.get_member(int(s["user_id"])) if guild else None
        valores = VAR.valores_membro(guild, quem) if (guild and quem) else (VAR.exemplo_sem_pessoa(guild) if guild else {})
        texto = montar_mensagem(str(cfg.get("mensagem") or ""), valores)
        embed = None
        if int(cfg.get("embed_id") or 0):
            r = await self.bot.banco.kiza_embed_obter(gid, int(cfg["embed_id"]))
            if r is not None:
                embed = json.loads(r["dados"] or "{}")
        return self.painel.json({"previa": texto, "embed": embed, "canal_id": cfg.get("canal_id"), "cargo_id": cfg.get("cargo_id")})

    async def bump_teste(self, request: web.Request) -> web.Response:
        """Manda UM lembrete de teste no canal escolhido, SEM chamar o cargo (para não acordar ninguém à toa)."""
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
            gid = int(str(corpo.get("guild_id", "")))
        except Exception:
            return self._erro(400, "pedido_invalido", "Pedido inválido.")
        if not await self.pode_gerir(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        guild = self.bot.get_guild(gid)
        cog = self.bot.get_cog("BumpServidor")
        if guild is None or cog is None:
            return self._erro(409, "kiza_ausente", "A Kiza não está nesse servidor.")
        agora = time.time()
        if agora - self._teste_bv.get(f"b{gid}", 0) < 60:
            return self._erro(429, "cedo_demais", "Espere um minuto para outro teste.")
        cfg = await self.bot.banco.kiza_modulo_config(gid, "bump") or {}
        if not await cog.lembrar(guild, cfg, chamar_cargo=False):
            return self._erro(409, "sem_canal", "Escolha e salve um canal que a Kiza consiga usar primeiro.")
        self._teste_bv[f"b{gid}"] = agora
        return self.painel.json({"ok": True, "mensagem": "Lembrete de teste enviado no canal (sem chamar o cargo)."})

    async def boas_vindas_teste(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
            gid = int(str(corpo.get("guild_id", "")))
        except Exception:
            return self._erro(400, "pedido_invalido", "Pedido inválido.")
        uid = int(s["user_id"])
        if not await self.pode_gerir(uid, gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        guild = self.bot.get_guild(gid)
        if guild is None:
            return self._erro(409, "kiza_ausente", "A Kiza não está nesse servidor.")
        agora = time.time()
        if agora - self._teste_bv.get(gid, 0) < 60:
            return self._erro(429, "cedo_demais", "Espere um minuto para outro teste.")
        cfg = await self.bot.banco.kiza_modulo_config(gid, "boas_vindas") or {}
        canal = guild.get_channel(int(cfg.get("canal_id") or 0))
        if canal is None or not hasattr(canal, "send"):
            return self._erro(409, "sem_canal", "Escolha e salve um canal de boas-vindas primeiro.")
        from cogs.boas_vindas_servidor import montar_mensagem
        from utils import variaveis as VAR
        import discord

        quem = guild.get_member(uid)
        valores = VAR.valores_membro(guild, quem) if quem is not None else VAR.exemplo_sem_pessoa(guild)
        texto = "Teste das boas-vindas:\n" + montar_mensagem(str(cfg.get("mensagem") or ""), valores)
        embed = None
        if int(cfg.get("embed_id") or 0):
            r = await self.bot.banco.kiza_embed_obter(gid, int(cfg["embed_id"]))
            if r is not None:
                from utils import embed_kiza as EK

                limpo, erros = EK.validar(json.loads(r["dados"] or "{}"))
                if not erros:
                    embed = EK.montar(limpo, valores)
        try:
            await canal.send(texto, embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            return self._erro(409, "sem_permissao_canal", "Não consegui enviar nesse canal. Confira as permissões da Kiza.")
        self._teste_bv[gid] = agora
        return self.painel.json({"ok": True, "mensagem": "Mensagem de teste enviada no canal."})

    # ------------------------------------------------------------------ chave de IA própria (só aqui, nunca no Discord)
    def ia(self) -> Any:
        from utils.ia_servidor import IaServidor

        if getattr(self, "_ia", None) is None:
            self._ia = IaServidor(self.bot)
        return self._ia

    async def ia_estado(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request)
        if erro:
            return erro
        try:
            gid = int(request.query.get("guild_id", ""))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        if not await self.pode_gerir(int(s["user_id"]), gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        from utils import cofre
        from utils.ia_servidor import mes_atual

        reg = await self.bot.banco.kiza_chave_obter(gid)
        uso = await self.bot.banco.kiza_ia_uso_mes(gid, mes_atual())
        cfg = {**PM.padrao("ia_propria"), **(await self.bot.banco.kiza_modulo_config(gid, "ia_propria") or {})}
        return self.painel.json({
            "cofre_disponivel": cofre.disponivel(), "tem_chave": reg is not None, "provedor": reg["provedor"] if reg else None,
            "ultimos4": reg["ultimos4"] if reg else None, "estado": reg["estado"] if reg else None, "salva_em": int(reg["salvo_em"]) if reg else None,
            "gasto_mes_centavos": round(uso["centavos"], 4), "respostas_mes": int(uso["respostas"]),
            "limite_mes_centavos": cfg["limite_mes_centavos"], "max_pessoa_dia": cfg["max_pessoa_dia"],
            "aviso": "Estimativa feita aqui; confira o preço e o saldo no site do provedor. A chave nunca volta para esta tela.",
        })

    async def ia_salvar_chave(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            corpo = await request.json()
            gid = int(str(corpo.get("guild_id", "")))
            chave = corpo.get("chave", "")
            provedor = str(corpo.get("provedor", "anthropic"))
        except Exception:
            return self._erro(400, "pedido_invalido", "Pedido inválido.")
        if not isinstance(chave, str) or not chave:
            return self._erro(400, "pedido_invalido", "Cole a chave.")
        uid = int(s["user_id"])
        if not await self.pode_gerir(uid, gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        ok, estado, mensagem = await self.ia().testar_e_salvar(gid, provedor, chave, uid)
        chave = ""  # não fica na memória do pedido
        if ok:  # registra a troca no histórico; o módulo só liga por escolha
            cfg = await self.bot.banco.kiza_modulo_config(gid, "ia_propria") or PM.padrao("ia_propria")
            ligada = await self.bot.banco.kiza_modulo_ligado(gid, "ia_propria")
            await self.bot.banco.kiza_modulo_salvar(gid, "ia_propria", ligada, cfg, uid)
        return self.painel.json({"ok": ok, "estado": estado, "mensagem": mensagem}, 200 if ok else 400)

    async def ia_apagar_chave(self, request: web.Request) -> web.Response:
        s, erro = await self._entrada(request, escrita=True)
        if erro:
            return erro
        try:
            gid = int(request.query.get("guild_id", ""))
        except ValueError:
            return self._erro(400, "guild_invalido", "Servidor inválido.")
        uid = int(s["user_id"])
        if not await self.pode_gerir(uid, gid):
            return self._erro(403, "sem_permissao", "Você precisa ter a permissão Gerenciar Servidor nesse servidor.")
        await self.bot.banco.kiza_chave_apagar(gid)
        cfg = await self.bot.banco.kiza_modulo_config(gid, "ia_propria") or PM.padrao("ia_propria")
        await self.bot.banco.kiza_modulo_salvar(gid, "ia_propria", False, cfg, uid)  # sem chave, o modo IA desliga
        return self.painel.json({"ok": True, "mensagem": "Chave apagada. O modo IA foi desligado."})

    # ------------------------------------------------------------------ saúde
    async def coletar_saude(self) -> dict[str, Any]:
        """Só contagens e estados. Nada de segredo, texto de mensagem ou dado de membro."""
        banco = self.bot.banco
        lacos = {}
        for nome, cog in self.bot.cogs.items():
            for attr in dir(type(cog)):
                laco = getattr(cog, attr, None)
                if laco is not None and laco.__class__.__name__ == "Loop" and hasattr(laco, "is_running"):
                    lacos[f"{nome}.{attr}"] = {"rodando": bool(laco.is_running()), "falhou": bool(laco.failed()) if hasattr(laco, "failed") else False}
        parcerias = {r["status"]: int(r["n"]) for r in await banco._todos("SELECT status, COUNT(*) AS n FROM parcerias GROUP BY status")}  # type: ignore[attr-defined]
        destinos = await banco._um("SELECT SUM(pausado) AS pausados, COUNT(*) AS total, MIN(CASE WHEN pausado = 0 AND proximo_em > 0 THEN proximo_em END) AS proxima FROM parceria_destinos")  # type: ignore[attr-defined]
        versao_banco = await banco._um("PRAGMA user_version")  # type: ignore[attr-defined]
        casa = self.painel.guild()
        gasto = ""
        if casa is not None:
            gasto = (await banco.get_config(casa.id, "cerebro_gasto")) or ""
        modulos_ligados = await banco._um("SELECT COUNT(*) AS n FROM kiza_modulos WHERE ligada = 1")  # type: ignore[attr-defined]
        return {
            "versao": config.VERSAO, "ligado_ha_s": int(time.time() - INICIO), "migracao": int(versao_banco[0]) if versao_banco else None,
            "servidores": len(self.bot.guilds), "latencia_ms": round(float(getattr(self.bot, "latency", 0) or 0) * 1000),
            "lacos": lacos, "parcerias": parcerias,
            "divulgacao": {"destinos": int(destinos["total"] or 0) if destinos else 0, "pausados": int(destinos["pausados"] or 0) if destinos else 0,
                           "proxima": int(destinos["proxima"]) if destinos and destinos["proxima"] else None},
            "ia": {"modelo": getattr(config, "CEREBRO_MODELO", ""), "gasto_hoje": gasto.split("|")[-1] if "|" in gasto else None},
            "modulos_ligados_em_servidores": int(modulos_ligados["n"]) if modulos_ligados else 0,
            "erros_recentes": list(self.erros.itens)[-15:],
        }

    async def saude(self, request: web.Request) -> web.Response:
        """Com o token (`KIZA_SAUDE_TOKEN`): diagnóstico completo para o Claude Code. Sem a variável configurada, o endpoint nem existe (404)."""
        esperado = os.getenv("KIZA_SAUDE_TOKEN", "")
        if not esperado:
            return self._erro(404, "nao_existe", "Não encontrado.")
        if not self.painel.limite_api.permitir(self.painel.ip(request)):
            return self._erro(429, "muitos_pedidos", "Muitos pedidos seguidos.")
        enviado = request.headers.get("X-Saude-Token", "")
        if not hmac.compare_digest(enviado.encode(), esperado.encode()):
            return self._erro(401, "nao_autorizado", "Token inválido.")
        return self.painel.json(await self.coletar_saude())

    async def saude_equipe(self, request: web.Request) -> web.Response:
        """A mesma saúde, para dono e staff logados (painel da equipe)."""
        s, erro = await self._entrada(request)
        if erro:
            return erro
        if not await self.eh_equipe(int(s["user_id"])):
            return self._erro(403, "so_equipe", "Só a equipe vê isso.")
        return self.painel.json(await self.coletar_saude())


def registrar(app: web.Application, bot: "Kiza", painel: "Painel") -> PainelKiza:
    k = PainelKiza(bot, painel)
    base = "/painel/api/kiza"
    app.add_routes([
        web.get(f"{base}/servidores", k.servidores),
        web.get(f"{base}/modulos", k.modulos),
        web.put(f"{base}/modulos", k.salvar_modulo),
        web.get(f"{base}/auditoria", k.auditoria),
        web.get(f"{base}/boas_vindas/previa", k.boas_vindas_previa),
        web.post(f"{base}/boas_vindas/teste", k.boas_vindas_teste),
        web.post(f"{base}/bump/teste", k.bump_teste),
        web.get(f"{base}/ia", k.ia_estado),
        web.put(f"{base}/ia/chave", k.ia_salvar_chave),
        web.delete(f"{base}/ia/chave", k.ia_apagar_chave),
        web.get(f"{base}/equipe/saude", k.saude_equipe),
        web.get("/painel/api/saude", k.saude),
        web.options(f"{base}/{{qualquer:.*}}", painel.preflight),  # sem isto o navegador do site não consegue falar com o painel (CORS)
    ])
    from site_api import painel_discord

    k.discord = painel_discord.registrar(app, bot, painel, k)  # seletores reais e editor de embeds
    return k
