"""Ponte Discord <-> Minecraft: servidor HTTP que o addon consulta, o chat e os eventos do jogo, o vínculo das contas e os painéis.

O addon (pack "Vulpus Ponte", no servidor dedicado) faz as chamadas; este módulo só responde e nunca chama o jogo.
Todas as rotas exigem `Authorization: Bearer <MC_BRIDGE_TOKEN>`. Sem o token a ponte não sobe (o resto da Kiza segue).

Rotas (JSON):
  POST /mc/vinculo  {id, nome}                    -> {vinculado, discord_id?, discord_nome?} ou {codigo, expira_em}
  POST /mc/sync     {id, nome, chave, caudas, xp, kitsune?, cla?, apelido?} -> {saldo, xp}  (diferenças desde a última vez; a chave evita somar duas vezes;
                    cla e apelido, em texto puro, viram o apelido do Discord `[TAG] Apelido`: veja nick_sinc.py)
  POST /mc/eventos  {eventos: [{t, nome, ...}]}   -> posta nos canais (veja embeds.TIPOS_EVENTO)
  POST /mc/status   {online: [nomes], max}        -> atualiza o painel do ip-e-porta
  GET  /mc/chat?desde=N                           -> mensagens do chat-bridge depois de N (-1 = só o marcador atual)
  GET  /mc/saude                                  -> {ok: true}
Canais (chaves de config.MC_CANAIS_PADRAO; o /setup pode trocar): mc_chat, mc_ip, mc_historico, mc_login.
Comandos no Discord: /minecraft vincular, conta, desvincular (staff), painel (admin). Painéis com botões no canal de login.
"""
from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
import secrets
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from aiohttp import web
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos
from cogs.feedback import mensagem_do_resultado
from cogs_minecraft import embeds
from cogs_minecraft.embeds import Contexto
from cogs_minecraft.proximidade import validar_pontos
from database.codigos import normalizar_codigo
from utils import incidentes as inc_regras
from utils import permissoes
from utils.divulgacao import ID_JOGO_BASE
from utils.emojis_mc import discord_para_jogo, jogo_para_discord, mapa_de_emojis
from utils.helpers import arquivo_banner, canal_de_log, formatar_moeda, formatar_numero, hoje_e_ontem, nivel_por_xp, publicar_ou_editar, responder
from utils.permissoes import checar_membro, exigir_nivel
from utils.pix import assinatura_valida

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.minecraft")

ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0, O, 1 e I
TAMANHO_CODIGO = 6
VALIDADE_CODIGO = 15 * 60
LIMITE_DELTA = 10_000_000
LIMITE_EVENTOS = 40
MAX_TEXTO_JOGO = 240
MAX_TEXTO_DISCORD = 240
COOLDOWN_KIZA_JOGO = 12.0  # segundos entre duas chamadas da mesma pessoa à Kiza no chat do jogo
RE_KIZA_JOGO = re.compile(r"@kiza" + chr(92) + "b", re.IGNORECASE)  # "@kiza" ou "@Kiza" escrito no chat do jogo
CONTROLE = re.compile(r"[\x00-\x1f\x7f]")
COR_JOGO = re.compile(r"§.")
CAUSA_VALIDA = re.compile(r"^[a-z_]{1,20}$")
TEMPO_FALHA_CODIGO = 60  # no máximo um aviso de código recusado por pessoa a cada minuto, no canal de login
MAX_CLAS_STATUS = 60
# Resumo público do site (/site/resumo): montado no máximo uma vez por minuto, por mais visitas que cheguem (não martela o banco)
RESUMO_SITE_TTL = 60
RESUMO_SITE_TOP = 5
CORS_SITE = {"Access-Control-Allow-Origin": "*"}
RE_CHAVE_EVENTO = re.compile(r"[A-Za-z0-9_-]{6,40}")  # chave única de um pedido do jogo (ban, desban, mute, desmute)
MAX_MUTE_S = 30 * 86400  # igual ao DURACAO_MAXIMA_S do addon (mute_regras.js)
AVISO_SILENCIADO_COOLDOWN = 60.0  # no máximo um aviso de "você está silenciado" por pessoa a cada minuto, no chat do Discord


def limpar_texto(texto: Any, limite: int) -> str:
    """Texto vindo de fora: sem códigos de cor do jogo nem caracteres de controle, em uma linha, no tamanho máximo."""
    bruto = COR_JOGO.sub("", str(texto)).replace("\n", " ").replace("\r", " ")
    return CONTROLE.sub("", bruto).strip()[:limite]


def novo_codigo() -> str:
    return "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(TAMANHO_CODIGO))


def valor_curto(n: int) -> str:
    """950, 1,2k, 14k, 1,5M (igual ao curto() do jogo)."""
    v = max(0, int(n))
    if v < 1000:
        return str(v)
    divisor, sufixo = (1000, "k") if v < 1_000_000 else (1_000_000, "M")
    x = v / divisor
    texto = f"{int(x * 10) / 10:.1f}".replace(".", ",").replace(",0", "") if x < 10 else str(int(x))
    return texto + sufixo


def _inteiro(valor: Any, limite: int = LIMITE_DELTA) -> Optional[int]:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor != valor:
        return None
    n = int(valor)
    return n if abs(n) <= limite else None


def validar_evento(bruto: Any) -> Optional[dict[str, Any]]:
    """Confere e limpa um evento do jogo. Devolve None se não presta (tipo desconhecido, campo faltando)."""
    if not isinstance(bruto, dict) or bruto.get("t") not in embeds.TIPOS_EVENTO:
        return None
    t = bruto["t"]
    txt = lambda campo, lim=40: limpar_texto(bruto.get(campo, ""), lim)  # noqa: E731
    num = lambda campo, lim=1_000_000: max(0, _inteiro(bruto.get(campo, 0), lim) or 0)  # noqa: E731
    ev: dict[str, Any] = {"t": t}
    if t in {"msg", "entrada", "saida", "morte", "streak", "streak_fim", "nivel", "conquista", "masmorra"}:
        ev["nome"] = txt("nome")
        if not ev["nome"]:
            return None
    if t == "msg":
        ev["texto"] = limpar_texto(bruto.get("texto", ""), MAX_TEXTO_JOGO)
        if not ev["texto"]:
            return None
        ev["cla"] = re.sub(r"[^\w]", "", txt("cla", 8)).upper()[:8]
        ev["recompensa"] = num("recompensa")
    elif t == "entrada":
        ev["novo"] = bruto.get("novo") is True
    elif t == "saida":
        ev["sessao"] = num("sessao", 10 * 24 * 3600)
    elif t == "morte":
        causa = str(bruto.get("causa", "outro"))
        ev["causa"] = causa if CAUSA_VALIDA.match(causa) else "outro"
        tipo = bruto.get("matador_tipo", "")
        ev["matador_tipo"] = tipo if tipo in {"jogador", "mob"} else ""
        ev["matador"] = txt("matador")
        ev["local"] = txt("local")
        ev["mortes"] = num("mortes", 10_000_000)  # total de mortes que o jogo guarda do jogador (0 = o jogo não mandou)
    elif t == "streak":
        ev["n"] = num("n", 10_000)
        if ev["n"] < 2:
            return None
    elif t == "streak_fim":
        ev["vitima"] = txt("vitima")
        ev["n"] = num("n", 10_000)
        if not ev["vitima"] or ev["n"] < 2:
            return None
    elif t == "nivel":
        ev["nivel"] = num("nivel", 1000)
        ev["rank"] = txt("rank", 30)
    elif t == "conquista":
        ev["conquista"] = txt("conquista", 60)
        if not ev["conquista"]:
            return None
    elif t == "masmorra":
        ev["chefe"] = txt("chefe", 30)
        if not ev["chefe"]:
            return None
        ev["andar"] = min(5, max(1, num("andar", 1000)))
        ev["tempo"] = num("tempo", 24 * 3600)
        ev["mortes"] = num("mortes", 1000)
        ev["posicao"] = num("posicao", 100)
        ev["primeiro"] = bruto.get("primeiro") is True
    elif t in {"cla_criado", "cla_extinto"}:
        ev["cla_tag"], ev["cla_nome"] = txt("cla_tag", 8), txt("cla_nome", 30)
        if not ev["cla_tag"] or not ev["cla_nome"]:
            return None
        if t == "cla_criado":
            ev["fundador"] = txt("fundador")
        else:
            ev["dias"], ev["membros"] = num("dias", 100_000), num("membros", 1000)
    elif t == "staff_modo":
        ev["nome"], ev["alvo"] = txt("nome"), txt("alvo")
        ev["acao"] = bruto.get("acao") if bruto.get("acao") in {"entrou", "saiu", "tp"} else ""
        ev["cargo"] = bruto.get("cargo") if bruto.get("cargo") in textos.ADM_CARGOS_NOME else ""
        ev["dur"] = num("dur", 7 * 24 * 3600)
        if not ev["nome"] or not ev["acao"] or (ev["acao"] == "tp" and not ev["alvo"]):
            return None
    elif t in {"ban", "desban"}:
        # ban/desban feito por STAFF no jogo: `k` é a chave do pedido (o addon repete até receber o aceite; repetir é inofensivo)
        ev["nome"], ev["id"], ev["por"] = txt("nome"), txt("id", 64), txt("por")
        ev["motivo"] = limpar_texto(bruto.get("motivo", ""), 300)
        ev["prova"] = limpar_texto(bruto.get("prova", ""), 500)
        ev["k"] = limpar_texto(bruto.get("k", ""), 40)
        ev["tipo"] = "exilio" if bruto.get("tipo") == "exilio" else "ban"  # exílio = só o Minecraft (+ cargo Exilado), temporário
        try:
            ev["dur"] = max(0, min(int(bruto.get("dur", 0)), 365 * 86400))
        except (TypeError, ValueError):
            ev["dur"] = 0
        if (not ev["nome"] and not ev["id"]) or not ev["k"]:
            return None
        if t == "ban" and not ev["motivo"]:
            ev["motivo"] = "Banimento pelo jogo"
    elif t in {"mute", "desmute"}:
        # silêncio aplicado pela STAFF no jogo (sistemas/mute.js): o bot só REGISTRA (caso, auditoria, log) e barra o chat do Discord para o jogo.
        # `k` é a chave única do pedido: o addon repete até receber o aceite (`mute_ok`) e o bot processa cada chave uma vez só.
        ev["nome"], ev["id"], ev["por"] = txt("nome"), txt("id", 64), txt("por")
        ev["motivo"] = limpar_texto(bruto.get("motivo", ""), 300)
        ev["k"] = limpar_texto(bruto.get("k", ""), 40)
        if not RE_CHAVE_EVENTO.fullmatch(ev["k"]):
            return None  # sem chave válida não há como evitar o processamento repetido
        try:
            ev["dur"] = max(0, min(int(bruto.get("dur", 0)), MAX_MUTE_S))
            ev["ate"] = max(0, min(int(bruto.get("ate", 0)), (int(time.time()) + MAX_MUTE_S) * 1000))
        except (TypeError, ValueError, OverflowError):
            return None
        if not ev["nome"] and not ev["id"]:
            return None
        if t == "mute" and ev["dur"] <= 0:
            return None  # silêncio sempre tem prazo
    elif t == "placar":
        # placar do jogo (sistemas/placar_ponte.js): cópia fiel dos números de kills e de duelos de cada jogador
        ev["inicio"] = bruto.get("ini") is True
        ev["temporada"] = num("tp", 10_000)

        def inteiro(x: Any, campo: str, lim: int) -> int:
            v = x.get(campo, 0)
            return max(0, min(int(v), lim)) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0

        ev["kills"], ev["duelos"] = [], []
        for x in (bruto.get("k") if isinstance(bruto.get("k"), list) else [])[:40]:
            if isinstance(x, dict) and limpar_texto(x.get("i", ""), 64) and limpar_texto(x.get("n", ""), 40):
                ev["kills"].append({"i": limpar_texto(x["i"], 64), "n": limpar_texto(x["n"], 40), "k": inteiro(x, "k", 10**7), "m": inteiro(x, "m", 10**7), "s": inteiro(x, "s", 10**6)})
        for x in (bruto.get("du") if isinstance(bruto.get("du"), list) else [])[:40]:
            if isinstance(x, dict) and limpar_texto(x.get("i", ""), 64) and limpar_texto(x.get("n", ""), 40):
                ev["duelos"].append({
                    "i": limpar_texto(x["i"], 64), "n": limpar_texto(x["n"], 40), "e": inteiro(x, "e", 5000), "v": inteiro(x, "v", 10**6),
                    "d": inteiro(x, "d", 10**6), "j": inteiro(x, "j", 10**6), "dv": limpar_texto(x.get("dv", ""), 40),
                })
    elif t == "duelo":
        # resultado de um duelo (sistemas/duelos.js): o jogo é a fonte da verdade do ELO; aqui só se guarda a foto
        modo = str(bruto.get("modo", ""))
        if modo not in {"rankeado", "casual", "desafio"}:
            return None
        ev["modo"] = modo
        ev["kit"], ev["mapa"], ev["motivo"] = txt("kit"), txt("mapa"), txt("motivo")
        ev["vencedor"] = bruto.get("vencedor") if bruto.get("vencedor") in {"a", "b"} else ""
        ev["treino"] = bruto.get("treino") is True
        ev["dur"] = num("dur", 3600)
        for lado in ("a", "b"):
            x = bruto.get(lado)
            if not isinstance(x, dict):
                return None
            try:
                elo = max(0, min(int(x.get("elo", 0)), 5000))
                delta = max(-200, min(int(x.get("d", 0)), 200))
                v, p = max(0, int(x.get("v", 0))), max(0, int(x.get("p", 0)))
            except (TypeError, ValueError):
                return None
            lid, nome = limpar_texto(x.get("id", ""), 64), limpar_texto(x.get("nome", ""), 40)
            if not lid or not nome:
                return None
            ev[lado] = {"id": lid, "nome": nome, "elo": elo, "d": delta, "v": v, "p": p, "div": limpar_texto(x.get("div", ""), 30)}
    elif t == "guerra_inicio":
        ev["a"], ev["b"] = txt("a", 8), txt("b", 8)
        if not ev["a"] or not ev["b"]:
            return None
        ev["aposta"], ev["ctf"] = num("aposta", 100_000_000), bruto.get("ctf") is True
    elif t == "guerra_fim":
        ev["a"], ev["b"] = txt("a", 8), txt("b", 8)
        if not ev["a"] or not ev["b"]:
            return None
        ev["pa"], ev["pb"] = num("pa", 100_000), num("pb", 100_000)
        ev["vencedor"], ev["motivo"] = txt("vencedor", 8), txt("motivo", 20)
        ev["premio"] = num("premio", 100_000_000)
        ev["cacador"], ev["cacador_n"] = txt("cacador"), num("cacador_n", 100_000)
        ev["capturas_a"], ev["capturas_b"] = num("capturas_a", 10_000), num("capturas_b", 10_000)
    return ev


def validar_clas(bruto: Any) -> Optional[list[dict[str, Any]]]:
    """Resumo dos clãs que o jogo manda junto do status. None se não veio (addon antigo) ou não é lista."""
    if not isinstance(bruto, list):
        return None
    clas: list[dict[str, Any]] = []
    for item in bruto[:MAX_CLAS_STATUS]:
        if not isinstance(item, dict):
            continue
        tag, nome = limpar_texto(item.get("tag", ""), 8), limpar_texto(item.get("nome", ""), 30)
        membros = max(0, _inteiro(item.get("membros"), 1000) or 0)
        if not tag or not nome or membros < 1:
            continue
        clas.append({"tag": tag, "nome": nome, "membros": membros, "nivel": max(1, _inteiro(item.get("nivel"), 100) or 1)})
    return clas


class PainelLoginView(discord.ui.View):
    """Botões do painel do canal de login (persistente: continua valendo depois de um reinício)."""

    def __init__(self, ponte: "Ponte") -> None:
        super().__init__(timeout=None)
        self.ponte = ponte
        self.vincular.label = textos.MC_BOTAO_VINCULAR
        self.conta.label = textos.MC_BOTAO_CONTA
        self.ajuda.label = textos.MC_BOTAO_AJUDA

    @discord.ui.button(custom_id="mc_login:vincular", style=discord.ButtonStyle.success, emoji="🔗")
    async def vincular(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await interaction.response.send_modal(VincularModal(self.ponte))

    @discord.ui.button(custom_id="mc_login:conta", style=discord.ButtonStyle.primary, emoji="👤")
    async def conta(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await self.ponte.responder_conta(interaction, interaction.user)

    @discord.ui.button(custom_id="mc_login:ajuda", style=discord.ButtonStyle.secondary, emoji="❓")
    async def ajuda(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await interaction.response.send_message(embed=embeds.montar_ajuda_login(), ephemeral=True)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)


class PainelIpView(discord.ui.View):
    """Botões de link do painel do ip-e-porta (abrem a página /entrar do site, que abre o Minecraft)."""

    def __init__(self) -> None:
        super().__init__(timeout=None)
        for texto, url in embeds.botoes_ip():
            self.add_item(discord.ui.Button(style=discord.ButtonStyle.link, label=texto, url=url, emoji="🎮"))


class VincularModal(discord.ui.Modal):
    def __init__(self, ponte: "Ponte") -> None:
        super().__init__(title=textos.MC_MODAL_TITULO)
        self.ponte = ponte
        self.codigo = discord.ui.TextInput(
            label=textos.MC_MODAL_CAMPO, placeholder=textos.MC_MODAL_DICA, min_length=4, max_length=12, required=True
        )
        self.add_item(self.codigo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.ponte.responder_vinculo(interaction, str(self.codigo.value))


def rota_publica_do_site(metodo: str, caminho: str) -> bool:
    """Rotas do SITE que não levam o token do Minecraft (cada uma só lê dados públicos ou valida o que recebe):
    GET /site/parceiros, /site/pagina/<slug>[/mural|/qr.svg|/og.png|/widget/<id>], /site/midia/<id>, /site/explorar, /site/paginas-sitemap.xml, /p/<slug>;
    POST /site/pagina/<slug>/(denunciar|visita|clique); e o OPTIONS (preflight) de /site/*."""
    if metodo == "OPTIONS" and caminho.startswith("/site/"):
        return True
    if metodo == "GET" and (caminho in ("/site/parceiros", "/site/explorar", "/site/paginas-sitemap.xml") or caminho.startswith(("/site/pagina/", "/site/midia/", "/p/"))):
        return True
    return metodo == "POST" and caminho.startswith("/site/pagina/") and caminho.endswith(("/denunciar", "/visita", "/clique"))


class Ponte(commands.Cog):
    grupo = app_commands.Group(name="minecraft", description="Ligue sua conta do Discord à do Minecraft.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.token = os.getenv("MC_BRIDGE_TOKEN", "")
        self._runner: Optional[web.AppRunner] = None
        self._falhas: dict[int, list[float]] = {}  # tentativas erradas de código por pessoa
        self._avisos_silencio: dict[int, float] = {}  # último aviso de "silenciado no jogo" por pessoa (limita o ruído no chat do Discord)
        self._ultimo_aviso_falha: dict[int, float] = {}
        self.status: Optional[dict[str, Any]] = None  # último status do servidor (online, max, ts)
        self._ip_publicado: Optional[str] = None  # o que está no painel do ip-e-porta agora (para só editar se mudar)
        self._trocas_contador: list[float] = []  # quando o nome do canal contador foi trocado (monotonic), só as da janela
        self._kiza_jogo: dict[str, float] = {}  # jogador -> quando chamou a Kiza no chat do jogo (espera entre chamadas)
        self._webhooks: dict[int, discord.Webhook] = {}  # webhook do chat-bridge por servidor (falar como o jogador)
        self._sessoes_modo: dict[tuple[int, str], tuple[embeds.SessaoModoStaff, discord.Message]] = {}  # sessão aberta do modo Staff e a mensagem dela
        self._mexendo: dict[int, float] = {}  # pessoas cujo cargo Kitsune o próprio bot está mudando agora (monotonic até quando)
        self._tarefas: set[asyncio.Task] = set()  # tarefas soltas (atualizar painel e contador depois de um status)
        self._resumo_site: Optional[tuple[float, dict[str, Any]]] = None  # (monotonic de quando montou, resumo)
        self._resumo_trava = asyncio.Lock()
        self.tps: Optional[dict[str, float]] = None  # último TPS que o servidor mandou no status (Central da Administração)

    # ------------------------------------------------------------------ ciclo de vida do servidor HTTP
    def criar_app(self) -> web.Application:
        app = web.Application(client_max_size=64 * 1024, middlewares=[self._autenticar])
        app.add_routes(
            [
                web.get("/mc/saude", self.rota_saude),
                web.post("/mc/vinculo", self.rota_vinculo),
                web.post("/mc/sync", self.rota_sync),
                web.post("/mc/eventos", self.rota_eventos),
                web.post("/mc/status", self.rota_status),
                web.post("/mc/reis/abate", self.rota_reis_abate),
                web.post("/mc/prox", self.rota_prox),
                web.post("/mc/codigo", self.rota_codigo),
                web.post("/mc/incidentes", self.rota_incidente),
                web.post("/mc/incidentes/avisos", self.rota_incidente_avisos),
                web.get("/mc/incidentes/abertos", self.rota_incidentes_abertos),
                web.post("/mc/blocos", self.rota_blocos),
                web.get("/mc/acoes", self.rota_acoes),
                web.post("/mc/acoes/resultado", self.rota_acao_resultado),
                web.post("/mc/cla/discord", self.rota_cla_discord),
                web.get("/mc/chat", self.rota_chat),
                web.post("/pix/webhook", self.rota_pix),
                web.get("/site/resumo", self.rota_site_resumo),
            ]
        )
        import site_api  # painel do site (login com Discord): site_api/__init__.py

        self.painel = site_api.registrar(app, self.bot)
        return app

    async def cog_load(self) -> None:
        self.atualizar_paineis.start()
        self.vencer_kitsune.start()
        if not self.token:
            log.warning("MC_BRIDGE_TOKEN não definido: a ponte com o Minecraft não sobe (os comandos /minecraft seguem).")
            return
        porta = int(os.getenv("PORT", "8080") or 8080)
        self._runner = web.AppRunner(self.criar_app())
        await self._runner.setup()
        await web.TCPSite(self._runner, "0.0.0.0", porta).start()
        log.info("Ponte com o Minecraft ouvindo na porta %d", porta)

    async def cog_unload(self) -> None:
        self.atualizar_paineis.cancel()
        self.vencer_kitsune.cancel()
        if self._runner is not None:
            await self._runner.cleanup()
            self._runner = None

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelLoginView(self)]

    # ------------------------------------------------------------------ utilidades
    def guild_id(self) -> Optional[int]:
        bruto = os.getenv("MC_GUILD_ID", "").strip()
        if bruto.isdigit():
            return int(bruto)
        if len(self.bot.guilds) == 1:
            return self.bot.guilds[0].id
        return None

    async def canal_mc(self, guild_id: int, chave: str) -> Optional[discord.abc.Messageable]:
        """Canal da ponte: o do /setup (canal_<chave>) ou o padrão de config.MC_CANAIS_PADRAO.

        "mc_log" (logins) e "mc_vinculos" (vínculos Discord/nick) são os registros da staff: usam os canais da categoria de logs ("log-minecraft", "log-vinculos") ou, sem eles, o de logs gerais do /setup."""
        if chave in ("mc_log", "mc_vinculos"):
            guild = self.bot.get_guild(guild_id)
            dedicado = await canal_de_log(self.bot, guild, "minecraft" if chave == "mc_log" else "vinculos") if guild is not None else None
            if dedicado is not None:  # categoria de logs: login no próprio canal; vínculos (Discord ligado ao nick) só para a administração
                return dedicado
            chave = "logs_gerais"
            canal_id = await self.bot.banco.get_config_int(guild_id, "canal_logs_gerais")
            return await self._buscar_canal(canal_id)
        canal_id = await self.bot.banco.get_config_int(guild_id, f"canal_{chave}") or config.MC_CANAIS_PADRAO.get(chave)
        return await self._buscar_canal(canal_id, qualquer=chave == "mc_online")

    async def _buscar_canal(self, canal_id: Optional[int], qualquer: bool = False) -> Optional[discord.abc.Messageable]:
        """`qualquer=True` aceita também categorias (o contador de online é uma categoria, que não recebe mensagens)."""
        if not canal_id:
            return None
        canal = self.bot.get_channel(canal_id)
        if canal is None:
            try:
                canal = await self.bot.fetch_channel(canal_id)
            except discord.HTTPException:
                return None
        return canal if qualquer or isinstance(canal, discord.abc.Messageable) else None  # type: ignore[return-value]

    async def _enviar(self, guild_id: int, chave: str, texto: Optional[str] = None, embed: Optional[discord.Embed] = None) -> bool:
        canal = await self.canal_mc(guild_id, chave)
        if canal is None:
            return False
        try:
            await canal.send(content=texto, embed=embed, allowed_mentions=discord.AllowedMentions.none())
            return True
        except discord.HTTPException:
            log.warning("Não consegui postar em %s", chave, exc_info=True)
            return False

    async def contexto_de(self, guild_id: int, nome_mc: str, com_perfil: bool = False) -> Contexto:
        """O que se sabe do jogador no Discord (a conta ligada pelo nome do jogo)."""
        vinculo = await self.bot.banco.mc_vinculo_por_nome(guild_id, nome_mc)
        if vinculo is None:
            return Contexto()
        guild = self.bot.get_guild(guild_id)
        membro = guild.get_member(vinculo["user_id"]) if guild else None
        ctx = Contexto(mencao=f"<@{vinculo['user_id']}>")
        selo = await self.bot.banco.mc_kitsune_de(guild_id, vinculo["user_id"])
        ctx.kitsune = selo is not None and self.kitsune_vale(bool(selo["ativo"]), int(selo["ate"]), int(time.time() * 1000))
        if membro is not None:
            ctx.discord_nome = membro.display_name
            ctx.avatar_url = membro.display_avatar.url
        if com_perfil:
            perfil = await self.bot.banco.obter_perfil(guild_id, vinculo["user_id"])
            ctx.nivel, ctx.saldo = nivel_por_xp(perfil["xp"])[0], perfil["saldo"]
        return ctx

    async def _webhook_do_chat(self, guild_id: int) -> Optional[discord.Webhook]:
        """Webhook do chat-bridge (cria na primeira vez): é ele que deixa a mensagem aparecer com o nome e a foto do jogador."""
        if guild_id in self._webhooks:
            return self._webhooks[guild_id]
        canal = await self.canal_mc(guild_id, "mc_chat")
        if not isinstance(canal, discord.TextChannel) or self.bot.user is None:
            return None
        try:
            for existente in await canal.webhooks():
                if existente.name == textos.MC_WEBHOOK_NOME and existente.user is not None and existente.user.id == self.bot.user.id and existente.token:
                    self._webhooks[guild_id] = existente
                    return existente
            criado = await canal.create_webhook(name=textos.MC_WEBHOOK_NOME, reason="Chat do Minecraft: mensagens com o nome e a foto do jogador")
        except discord.HTTPException:
            log.warning("Não consegui criar o webhook do chat-bridge (falta Gerenciar Webhooks?)", exc_info=True)
            return None
        self._webhooks[guild_id] = criado
        return criado

    @staticmethod
    def nome_com_marcas(ev: dict[str, Any]) -> str:
        """`[CLÃ][💀1,5k] Nome` (só o que existe): o nome da mensagem do jogo no Discord, em até 80 letras."""
        marcas = ""
        if ev.get("cla"):
            marcas += f"[{ev['cla']}]"
        if ev.get("recompensa", 0) > 0:
            marcas += f"[💀{valor_curto(int(ev['recompensa']))}]"
        return f"{marcas} {ev['nome']}" if marcas else ev["nome"]

    @staticmethod
    def nome_de_exibicao(nome: str) -> str:
        """O Discord recusa nomes de webhook com "discord" ou "clyde" e exige de 1 a 80 letras: um espaço sem largura quebra a palavra."""
        limpo = nome.strip()[:80] or "?"
        for proibida in ("discord", "clyde", "everyone", "here"):
            achou = re.search(proibida, limpo, flags=re.IGNORECASE)
            while achou:
                i = achou.start() + 1
                limpo = limpo[:i] + "\u200b" + limpo[i:]
                achou = re.search(proibida, limpo, flags=re.IGNORECASE)
        return limpo if len(limpo) >= 2 else limpo + "\u200b"

    async def _kiza_no_jogo(self, gid: int, ev: dict[str, Any], ctx: Contexto) -> None:
        """Alguém escreveu @kiza no chat do jogo: ela responde no jogo (fila do chat-bridge) e a resposta também aparece no canal do Discord."""
        try:
            nome = str(ev["nome"])
            agora = time.monotonic()
            if agora - self._kiza_jogo.get(nome.casefold(), -1e9) < COOLDOWN_KIZA_JOGO:
                return
            self._kiza_jogo[nome.casefold()] = agora
            if len(self._kiza_jogo) > 500:
                self._kiza_jogo = {k: v for k, v in self._kiza_jogo.items() if agora - v < 600}
            cerebro = self.bot.get_cog("Cerebro")
            guild = self.bot.get_guild(gid)
            if cerebro is None or guild is None or not await cerebro.ativo(gid):
                return
            vinculo = await self.bot.banco.mc_vinculo_por_nome(gid, nome)
            user_id = int(vinculo["user_id"]) if vinculo is not None else 0
            if not await cerebro._dentro_do_limite(gid, user_id):  # noqa: SLF001  mesmos tetos do chat do Discord (por dia, por pessoa e gasto)
                return
            baloes = await cerebro.responder_no_jogo(guild, user_id, nome, str(ev["texto"]), ctx.kitsune)
            if not baloes:
                return
            for b in baloes:
                texto = limpar_texto(b, MAX_TEXTO_DISCORD)
                if texto:
                    await self.bot.banco.mc_chat_enfileirar(gid, "Kiza", texto)
            canal = await self.canal_mc(gid, "mc_chat")
            if canal is not None:
                await canal.send(
                    "\n".join(discord.utils.escape_mentions(b) for b in baloes), allowed_mentions=discord.AllowedMentions.none()
                )
        except discord.HTTPException:
            log.warning("A Kiza não conseguiu mostrar a resposta do jogo no Discord", exc_info=True)
        except Exception:
            log.exception("Erro ao responder @kiza no chat do jogo")

    async def _falar_como_jogador(self, guild_id: int, ev: dict[str, Any], ctx: Contexto) -> bool:
        """Posta a mensagem do jogo como se a pessoa tivesse falado: nome do jogador e, se é Kitsune, a foto do Discord dela
        (os outros ganham uma cara cinza). Sem webhook ou se o Discord recusar, devolve False e a Kiza posta a linha normal."""
        webhook = await self._webhook_do_chat(guild_id)
        if webhook is None:
            return False
        avatar = ctx.avatar_url if ctx.kitsune and ctx.avatar_url else config.MC_AVATAR_PADRAO
        try:
            guild = self.bot.get_guild(guild_id)
            mapa = mapa_de_emojis(getattr(guild, "emojis", ()) or ())  # sem servidor ou sem emojis: o texto vai como está
            await webhook.send(
                content=jogo_para_discord(discord.utils.escape_mentions(ev["texto"]), mapa),  # :nome: escrito no jogo vira o emoji do servidor
                username=self.nome_de_exibicao(self.nome_com_marcas(ev)),
                avatar_url=avatar,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return True
        except discord.NotFound:
            self._webhooks.pop(guild_id, None)  # apagaram o webhook: na próxima mensagem cria de novo
            return False
        except discord.HTTPException:
            log.warning("O webhook do chat-bridge recusou a mensagem de %s", ev["nome"], exc_info=True)
            return False

    @web.middleware
    async def _autenticar(self, request: web.Request, handler):  # type: ignore[no-untyped-def]
        if request.path == "/pix/webhook":  # o aviso do Mercado Pago não tem o nosso token: quem confere é o cog de apoio, na API
            return await handler(request)
        if request.path == "/site/resumo" and request.method == "GET":  # o site público lê sem token: só leitura, só dados públicos
            return await handler(request)
        if request.path == "/painel" or request.path.startswith("/painel/"):  # painel do site: cada rota confere a sessão do login com Discord
            return await handler(request)
        if rota_publica_do_site(request.method, request.path):  # parceiros, páginas personalizadas e o /p/<slug> do Discord: públicos por natureza
            return await handler(request)
        enviado = request.headers.get("Authorization", "")
        esperado = f"Bearer {self.token}"
        if not self.token or not hmac.compare_digest(enviado.encode(), esperado.encode()):
            return web.json_response({"ok": False, "erro": "nao_autorizado"}, status=401)
        return await handler(request)

    @staticmethod
    async def _json(request: web.Request) -> dict[str, Any]:
        try:
            corpo = await request.json()
        except Exception:
            raise web.HTTPBadRequest(text='{"ok": false, "erro": "json_invalido"}', content_type="application/json")
        if not isinstance(corpo, dict):
            raise web.HTTPBadRequest(text='{"ok": false, "erro": "json_invalido"}', content_type="application/json")
        return corpo

    @staticmethod
    def _jogador(corpo: dict[str, Any]) -> tuple[str, str]:
        mc_id = limpar_texto(corpo.get("id", ""), 64)
        nome = limpar_texto(corpo.get("nome", ""), 40)
        if not mc_id or not nome:
            raise web.HTTPBadRequest(text='{"ok": false, "erro": "jogador_invalido"}', content_type="application/json")
        return mc_id, nome

    # ------------------------------------------------------------------ rotas
    async def rota_saude(self, request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "versao": config.VERSAO})

    async def rota_vinculo(self, request: web.Request) -> web.Response:
        corpo = await self._json(request)
        mc_id, nome = self._jogador(corpo)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        banco = self.bot.banco
        vinculo = await banco.mc_vinculo_de_jogador(gid, mc_id, nome)
        if vinculo is not None:
            guild = self.bot.get_guild(gid)
            membro = guild.get_member(vinculo["user_id"]) if guild else None
            nick = self.bot.get_cog("NickSinc")
            if nick is not None:
                nick.no_login(vinculo["user_id"])  # type: ignore[attr-defined]
            return web.json_response(
                {
                    "ok": True,
                    "vinculado": True,
                    "discord_id": str(vinculo["user_id"]),
                    "discord_nome": membro.display_name if membro else "",
                    # já houve sincronização desta pessoa: se o jogo perdeu a anotação, não pode fundir (somar) de novo
                    "ja_somou": await banco.mc_ja_sincronizou(gid, vinculo["user_id"]),
                }
            )
        codigo, expira = await banco.mc_criar_codigo(gid, mc_id, nome, VALIDADE_CODIGO, novo_codigo())
        return web.json_response({"ok": True, "vinculado": False, "codigo": codigo, "expira_em": expira})

    async def rota_prox(self, request: web.Request) -> web.Response:
        """Posições dos jogadores (chat de voz por proximidade). Responde na hora; o movimento nas calls acontece depois."""
        corpo = await self._json(request)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        prox = self.bot.get_cog("Proximidade")
        if prox is None:
            return web.json_response({"ok": True, "ativo": False})
        pontos = validar_pontos(corpo)
        tarefa = asyncio.create_task(prox.processar(gid, pontos))
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._tarefas.discard)
        return web.json_response({"ok": True, "ativo": True, "n": len(pontos)})

    async def rota_sync(self, request: web.Request) -> web.Response:
        corpo = await self._json(request)
        mc_id, nome = self._jogador(corpo)
        chave = limpar_texto(corpo.get("chave", ""), 64)
        d_caudas, d_xp = _inteiro(corpo.get("caudas")), _inteiro(corpo.get("xp"))
        if not chave or d_caudas is None or d_xp is None:
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        banco = self.bot.banco
        vinculo = await banco.mc_vinculo_de_jogador(gid, mc_id, nome)
        if vinculo is None:
            return web.json_response({"ok": False, "erro": "nao_vinculado"}, status=403)
        resultado = await banco.mc_aplicar_sync(gid, vinculo["user_id"], vinculo["mc_id"], chave, d_caudas, d_xp)
        if not resultado["repetido"] and d_xp > 0:
            await self._depois_do_xp(gid, vinculo["user_id"], resultado["xp_antes"], resultado["xp"])
        # Kitsune comprado por PIX: o jogo confirma o que já aplicou (kitsune_ok) e recebe o que ainda falta (kitsune_conceder)
        confirmados = corpo.get("kitsune_ok")
        if isinstance(confirmados, list):
            inteiros = [i for i in confirmados if isinstance(i, int) and not isinstance(i, bool)]
            await banco.pg_jogo_ok(gid, vinculo["user_id"], [i for i in inteiros if i < ID_JOGO_BASE])
            await banco.div_jogo_ok(gid, vinculo["user_id"], [i for i in inteiros if i >= ID_JOGO_BASE])  # prêmios da Central de Divulgação
        agora_ms = int(time.time() * 1000)
        perdido = await banco.kitsune_perdido_de(gid, vinculo["user_id"]) is not None  # banido com provas: nada de Kitsune, por caminho nenhum
        pendentes = await banco.pg_kitsune_pendentes_jogo(gid, vinculo["user_id"])
        conceder = [{"id": int(c["id"]), "ate": int(c["kitsune_ate"])} for c in pendentes if int(c["kitsune_ate"]) > agora_ms and not perdido]
        vencidas = [int(c["id"]) for c in pendentes if perdido or int(c["kitsune_ate"]) <= agora_ms]  # acabou antes de o jogo saber (ou perdido): nada a dar
        if vencidas:
            await banco.pg_jogo_ok(gid, vinculo["user_id"], vencidas)
        # Kitsune ganho na Central de Divulgação: mesmo caminho, com ids acima de ID_JOGO_BASE (nunca batem com os da tabela de pagamentos)
        premios = await banco.div_kitsune_pendentes_jogo(gid, vinculo["user_id"])
        conceder += [{"id": ID_JOGO_BASE + int(p["id"]), "ate": int(p["kitsune_ate"])} for p in premios if int(p["kitsune_ate"]) > agora_ms and not perdido]
        premios_vencidos = [ID_JOGO_BASE + int(p["id"]) for p in premios if perdido or int(p["kitsune_ate"]) <= agora_ms]
        if premios_vencidos:
            await banco.div_jogo_ok(gid, vinculo["user_id"], premios_vencidos)
        estado = self._selo_do_corpo(corpo.get("kitsune"))
        if estado is not None and not conceder:  # com compra por entregar, o selo que o jogo conta ainda está velho
            await self.receber_kitsune(gid, vinculo["user_id"], vinculo["mc_nome"], *estado)
        # clã e apelido do jogo (texto puro): o cog NickSinc calcula e muda o apelido do Discord fora desta requisição
        nick = self.bot.get_cog("NickSinc")
        if nick is not None and ("cla" in corpo or "apelido" in corpo):
            try:
                await nick.receber(gid, vinculo["user_id"], corpo.get("cla", ""), corpo.get("apelido", ""))  # type: ignore[attr-defined]
            except Exception:
                log.exception("Erro ao guardar clã e apelido do jogo")
        resposta: dict[str, Any] = {"ok": True, "saldo": resultado["saldo"], "xp": resultado["xp"]}
        if conceder:
            resposta["kitsune_conceder"] = conceder
        if perdido:
            resposta["kitsune_perdido"] = True  # o jogo pode tirar o selo local (o bot não concede nem espelha o cargo)
        # Bônus de pings na diária do jogo: o jogo manda o último dia em que resgatou (campo `diaria`); se é hoje, paga uma vez por dia.
        bonus = await self._bonus_pings_da_diaria(gid, vinculo["user_id"], corpo.get("diaria"))
        if bonus is not None:
            resposta["saldo"], resposta["xp"] = bonus["saldo"], bonus["xp_depois"]
            resposta["ping_bonus"] = {"n": bonus["n"], "caudas": bonus["caudas"], "xp": bonus["xp"]}
        # Cargo do jogo (staff_header, staff, helper_header, helper) que o Discord diz que a pessoa tem; null = nenhum.
        # Sem o campo, o jogo não mexe em nada (cargos não configurados no /setup, ou a pessoa nem está no servidor).
        guild = self.bot.get_guild(gid)
        membro = guild.get_member(vinculo["user_id"]) if guild else None
        if membro is not None and await permissoes.cargos_do_jogo_configurados(self.bot, gid):
            resposta["cargo"] = await permissoes.cargo_do_jogo(self.bot, membro)
        if membro is not None:
            resposta["booster"] = getattr(membro, "premium_since", None) is not None  # impulsiona o servidor: selo, casas e moldura no jogo
        # Árvore de Talentos (escolhida no site): o jogo manda os níveis das habilidades e recebe os talentos para aplicar
        try:
            from site_api.talentos import para_o_jogo

            resposta["talentos"] = await para_o_jogo(banco, gid, vinculo["user_id"], corpo.get("hab"))
        except Exception:
            log.exception("Erro nos talentos da soma")
        return web.json_response(resposta)

    async def _bonus_pings_da_diaria(self, gid: int, user_id: int, dia: Any) -> Optional[dict[str, int]]:
        """Paga o bônus de pings da diária do jogo, se `dia` (AAAA-MM-DD) é hoje no fuso de São Paulo. None se não houve pagamento."""
        if not isinstance(dia, str) or dia != hoje_e_ontem()[0]:
            return None
        pings = self.bot.get_cog("Pings")
        guild = self.bot.get_guild(gid)
        membro = guild.get_member(user_id) if guild else None
        if pings is None or membro is None:
            return None
        try:
            return await pings.aplicar_bonus_daily(guild, membro, "mc", dia)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Erro no bônus de pings da diária do jogo")
            return None

    async def rota_codigo(self, request: web.Request) -> web.Response:
        """Resgate de código pelo jogo: {id, nome, codigo} -> {ok, caudas, mensagem}. Exige vínculo; as Caudas vão para o saldo do Discord
        e chegam ao jogo no próximo sync."""
        corpo = await self._json(request)
        mc_id, nome = self._jogador(corpo)
        if corpo.get("acao") == "criar":
            return await self._criar_codigo(corpo, mc_id, nome)
        codigo = limpar_texto(corpo.get("codigo", ""), 40)
        if not codigo:
            return web.json_response({"ok": False, "mensagem": textos.CODIGO_RESPOSTAS["nao_existe"]})
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor", "mensagem": textos.CODIGO_RESGATAR_ERRO}, status=503)
        banco = self.bot.banco
        vinculo = await banco.mc_vinculo_de_jogador(gid, mc_id, nome)
        if vinculo is None:
            return web.json_response({"ok": False, "erro": "nao_vinculado", "mensagem": textos.CODIGO_RESPOSTAS["sem_vinculo"]}, status=403)
        r = await banco.resgatar_codigo(gid, vinculo["user_id"], vinculo["mc_nome"], codigo)
        if r.ok:
            feedback = self.bot.get_cog("Feedback")
            guild = self.bot.get_guild(gid)
            if feedback is not None and guild is not None:
                await feedback.avisar_resgate(guild, vinculo["user_id"], normalizar_codigo(codigo), r.caudas, vinculo["mc_nome"])  # type: ignore[attr-defined]
        return web.json_response(
            {"ok": r.ok, "status": r.status, "caudas": r.caudas, "saldo": r.saldo, "mensagem": mensagem_do_resultado(r)}
        )

    async def _criar_codigo(self, corpo: dict[str, Any], mc_id: str, nome: str) -> web.Response:
        """Painel do dono no jogo: {acao: "criar", id, nome, caudas, usos_max, dias, codigo?, motivo?}. Só quem tem a conta vinculada a um
        membro Admin (ou dono do Discord) cria; o bot confere, o jogo não é confiável. Responde {ok, codigo, ...} ou {ok: false, mensagem}."""
        gid = self.guild_id()
        guild = self.bot.get_guild(gid) if gid is not None else None
        if gid is None or guild is None:
            return web.json_response({"ok": False, "erro": "sem_servidor", "mensagem": "O bot não está no servidor agora."}, status=503)
        banco = self.bot.banco
        vinculo = await banco.mc_vinculo_de_jogador(gid, mc_id, nome)
        membro = guild.get_member(vinculo["user_id"]) if vinculo is not None else None
        if membro is None or await permissoes.nivel_do_membro(self.bot, membro) < config.NIVEL_ADMIN:
            return web.json_response({"ok": False, "erro": "sem_permissao", "mensagem": "Só Admin ou Dono com a conta vinculada cria códigos."}, status=403)
        caudas = _inteiro(corpo.get("caudas"), 1_000_000) or 0
        usos = max(0, _inteiro(corpo.get("usos_max"), 10_000) or 0)
        dias = max(0, _inteiro(corpo.get("dias"), 365) or 0)
        if caudas <= 0:
            return web.json_response({"ok": False, "erro": "dados_invalidos", "mensagem": "Caudas deve ser de 1 a 1.000.000."})
        pedido = normalizar_codigo(limpar_texto(corpo.get("codigo", ""), 40))
        if pedido and not re.fullmatch(r"[A-Z0-9-]{4,40}", pedido):
            return web.json_response({"ok": False, "erro": "dados_invalidos", "mensagem": "O código só pode ter letras, números e hífen (4 a 40)."})
        motivo = limpar_texto(corpo.get("motivo", ""), 120)
        criado = await banco.codigo_criar(
            gid, caudas, codigo=pedido or None, usos_max=usos, dias_validade=dias, criado_por=membro.id,
            motivo=f"Criado no jogo por {vinculo['mc_nome']}" + (f": {motivo}" if motivo else ""),
        )
        if criado is None:
            return web.json_response({"ok": False, "erro": "ja_existe", "mensagem": "Esse código já existe. Escolha outro ou deixe vazio."})
        log.info("Código %s (%s Caudas, %s usos, %s dias) criado no jogo por %s", criado, caudas, usos, dias, vinculo["mc_nome"])
        return web.json_response({"ok": True, "codigo": criado, "caudas": caudas, "usos_max": usos, "dias": dias})

    # ------------------------------------------------------------------ incidentes e histórico de blocos
    async def rota_incidente(self, request: web.Request) -> web.Response:
        """Denúncia de jogador ou alerta de detector. Valida tudo (o jogo é cliente não confiável), aplica os limites de frequência e anti-spam,
        grava e avisa a equipe no Discord. Nunca pune nada. Responde {ok, id, novo} ou {ok: false, erro}."""
        corpo = await self._json(request)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        inc, motivo = inc_regras.validar_incidente(corpo)
        if inc is None:
            return web.json_response({"ok": False, "erro": motivo})
        banco = self.bot.banco
        if inc["origem"] == "denuncia":
            if not await banco.ajuste(gid, "denuncia_ligada"):
                return web.json_response({"ok": False, "erro": "desligado"})
            agora_s = int(time.time())
            den, nome = inc["denunciante_id"], inc["denunciante_nome"]
            ultimo = await banco.inc_ultima_denuncia(gid, den)
            intervalo = await banco.ajuste(gid, "denuncia_intervalo_seg")
            if ultimo and agora_s - ultimo < intervalo:
                await banco.inc_registrar_abuso(gid, den, nome, "intervalo")
                return web.json_response({"ok": False, "erro": "intervalo", "espera": intervalo - (agora_s - ultimo)})
            if await banco.inc_contar_denuncias(gid, den, agora_s - 3600) >= await banco.ajuste(gid, "denuncia_limite_hora"):
                await banco.inc_registrar_abuso(gid, den, nome, "limite_hora")
                return web.json_response({"ok": False, "erro": "limite_hora"})
            repetida = await banco.inc_denuncia_repetida(gid, den, inc["alvo_id"], inc["categoria"], agora_s - 600) if inc["alvo_id"] else None
            if repetida:
                await banco.inc_registrar_abuso(gid, den, nome, "repetida")
                return web.json_response({"ok": False, "erro": "repetida", "id": repetida})
        incidente_id, novo = await banco.inc_criar(
            gid,
            inc["origem"],
            inc["categoria"],
            denunciante_id=inc["denunciante_id"],
            denunciante_nome=inc["denunciante_nome"],
            alvo_id=inc["alvo_id"],
            alvo_nome=inc["alvo_nome"],
            descricao=inc["descricao"],
            dados=inc["dados"],
            confianca=inc["confianca"],
            grupo=inc["grupo"],
        )
        cog = self.bot.get_cog("Incidentes")
        if cog is not None:
            try:
                await cog.anunciar(gid, incidente_id, novo)  # type: ignore[attr-defined]
            except Exception:
                log.exception("Erro ao anunciar o incidente %s", incidente_id)
        return web.json_response({"ok": True, "id": incidente_id, "novo": novo})

    async def rota_incidente_avisos(self, request: web.Request) -> web.Response:
        """{id} -> {avisos: [{id}]}: denúncias do jogador que a equipe já analisou e que ele ainda não soube. Só o número: o resultado e os detalhes
        da investigação não vão para o denunciante."""
        corpo = await self._json(request)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        jid = corpo.get("id")
        if not isinstance(jid, str) or not jid or len(jid) > 64:
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        pendentes = await self.bot.banco.inc_avisos_pendentes(gid, jid)
        await self.bot.banco.inc_marcar_avisados(int(p["id"]) for p in pendentes)
        return web.json_response({"ok": True, "avisos": [{"id": int(p["id"])} for p in pendentes]})

    async def rota_incidentes_abertos(self, request: web.Request) -> web.Response:
        """Os incidentes abertos mais novos (para a equipe ver dentro do jogo; quem decide é o Discord)."""
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        linhas = await self.bot.banco.inc_listar(gid, estados=inc_regras.ESTADOS_ABERTOS, limite=10)
        return web.json_response(
            {
                "ok": True,
                "incidentes": [
                    {
                        "id": int(r["id"]),
                        "origem": r["origem"],
                        "categoria": inc_regras.CATEGORIAS.get(r["categoria"], r["categoria"]),
                        "alvo": r["alvo_nome"],
                        "estado": inc_regras.ESTADOS[r["estado"]],
                        "confianca": inc_regras.CONFIANCAS.get(r["confianca"], ""),
                    }
                    for r in linhas
                ],
            }
        )

    async def rota_acoes(self, request: web.Request) -> web.Response:
        """Ações aprovadas pela equipe esperando o jogo (confisco, limpeza, prisão). O jogo só aplica as de quem está online e responde em /mc/acoes/resultado."""
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        linhas = await self.bot.banco.acoes_pendentes(gid, 20)
        acoes = []
        for r in linhas:
            try:
                dados = json.loads(r["dados"] or "{}")
            except ValueError:
                dados = {}
            acoes.append({"id": int(r["id"]), "tipo": r["tipo"], "alvo_nome": r["alvo_nome"], "dados": dados if isinstance(dados, dict) else {}})
        return web.json_response({"ok": True, "acoes": acoes})

    async def rota_acao_resultado(self, request: web.Request) -> web.Response:
        """O jogo diz o que fez: {id, estado: aplicada|falhou, resultado: {texto, itens: [{id, qtd}]}}. Resposta repetida não muda nada."""
        corpo = await self._json(request)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        try:
            aid = int(corpo.get("id"))
        except (TypeError, ValueError):
            return web.json_response({"ok": False, "erro": "id_invalido"}, status=400)
        estado = corpo.get("estado")
        if estado not in ("aplicada", "falhou"):
            return web.json_response({"ok": False, "erro": "estado_invalido"}, status=400)
        res = corpo.get("resultado") if isinstance(corpo.get("resultado"), dict) else {}
        texto = limpar_texto(res.get("texto", ""), 400)
        itens = []
        for i in (res.get("itens") if isinstance(res.get("itens"), list) else [])[:50]:
            if isinstance(i, dict) and isinstance(i.get("id"), str) and isinstance(i.get("qtd"), int) and not isinstance(i.get("qtd"), bool):
                itens.append({"id": limpar_texto(i["id"], 64), "qtd": max(0, min(i["qtd"], 100000))})
        acao = await self.bot.banco.acao_obter(aid)
        if acao is None or int(acao["guild_id"]) != gid:
            return web.json_response({"ok": False, "erro": "acao_desconhecida"}, status=404)
        mudou = await self.bot.banco.acao_resultado(aid, estado, texto, itens)
        if mudou:
            cog = self.bot.get_cog("Corte")
            guild = self.bot.get_guild(gid)
            if cog is not None and guild is not None:
                try:
                    await cog.resultado_acao(guild, await self.bot.banco.acao_obter(aid), estado, texto, itens)  # type: ignore[attr-defined]
                except Exception:
                    log.exception("Falha ao avisar a corte sobre a ação %s", aid)
        return web.json_response({"ok": True, "novo": bool(mudou)})

    async def rota_blocos(self, request: web.Request) -> web.Response:
        """Lote do histórico de blocos: {itens: [...]} (até 200). Item ruim é descartado; o que sobra é gravado."""
        corpo = await self._json(request)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        itens = inc_regras.validar_lote_blocos(corpo)
        gravados = await self.bot.banco.blocos_registrar(gid, itens)
        return web.json_response({"ok": True, "gravados": gravados})

    async def rota_pix(self, request: web.Request) -> web.Response:
        """Aviso do Mercado Pago ("pagamento mudou"). Não credita nada por conta própria: manda o cog de apoio conferir na API."""
        apoio = self.bot.get_cog("Apoio")
        if apoio is None:
            return web.json_response({"ok": False, "erro": "apoio_desligado"}, status=503)
        try:
            corpo = await request.json()
        except Exception:
            corpo = {}
        if not isinstance(corpo, dict):
            corpo = {}
        dados = corpo.get("data")
        data_id = str((dados.get("id") if isinstance(dados, dict) else None) or request.query.get("data.id") or request.query.get("id") or "")
        segredo = os.getenv("MERCADOPAGO_WEBHOOK_SECRET", "").strip()
        if segredo and not assinatura_valida(segredo, request.headers.get("x-signature", ""), request.headers.get("x-request-id", ""), data_id):
            return web.json_response({"ok": False, "erro": "assinatura"}, status=401)
        tipo = str(corpo.get("type") or request.query.get("topic") or request.query.get("type") or "payment")
        if tipo not in {"payment", "order"} or not re.fullmatch(r"[A-Za-z0-9]{4,40}", data_id):
            return web.json_response({"ok": True})
        tarefa = asyncio.create_task(apoio.processar_webhook(data_id))  # type: ignore[attr-defined]
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._tarefas.discard)
        return web.json_response({"ok": True})

    async def rota_eventos(self, request: web.Request) -> web.Response:
        corpo = await self._json(request)
        eventos = corpo.get("eventos")
        if not isinstance(eventos, list):
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        validados = [validar_evento(bruto) for bruto in eventos[:LIMITE_EVENTOS]]
        # placar do jogo: não depende do canal do chat (é dado, não mensagem)
        for ev in validados:
            if ev is not None and ev["t"] == "placar":
                try:
                    await self.bot.banco.placar_do_jogo(gid, ev["kills"], ev["duelos"], ev["temporada"], ev["inicio"])
                except Exception:
                    log.exception("Erro ao aplicar o placar do jogo")
                    return web.json_response({"ok": False, "erro": "placar"}, status=500)  # o jogo manda de novo
        validados = [ev for ev in validados if ev is None or ev["t"] != "placar"]
        if not any(ev is not None for ev in validados) and eventos and all(isinstance(b, dict) and b.get("t") == "placar" for b in eventos[:LIMITE_EVENTOS]):
            return web.json_response({"ok": True, "enviados": 0, "placar_ok": True})  # o jogo só dá por entregue com esta confirmação
        bans = [ev for ev in validados if ev is not None and ev["t"] in ("ban", "desban")]
        ban_ok = [ev["k"] for ev in bans if await self._processar_ban(gid, ev)]  # aceite: o jogo para de repetir só o que entrou aqui
        mutes = [ev for ev in validados if ev is not None and ev["t"] in ("mute", "desmute")]
        mute_ok = [ev["k"] for ev in mutes if await self._processar_mute(gid, ev)]  # idem: só o que foi registrado (ou já estava) é aceito
        if await self.canal_mc(gid, "mc_chat") is None:
            if bans or mutes:  # ban e mute não dependem do canal do chat
                resposta_curta: dict[str, Any] = {"ok": True, "enviados": 0}
                if bans:
                    resposta_curta["ban_ok"] = ban_ok
                if mutes:
                    resposta_curta["mute_ok"] = mute_ok
                return web.json_response(resposta_curta)
            return web.json_response({"ok": False, "erro": "sem_canal"}, status=503)
        enviados = 0
        for ev in validados:
            if ev is None or ev["t"] in ("ban", "desban", "mute", "desmute"):
                continue
            if ev["t"] == "msg" and await self._nick_silenciado(gid, ev["nome"]):
                continue  # segunda barreira: o pack do chat já barra quem está silenciado; se algo escapar, o bot não leva a mensagem ao Discord
            if ev["t"] == "duelo":
                await self._registrar_duelo(gid, ev)
                continue
            if ev["t"] == "staff_modo":
                await self.bot.banco.adm_registrar(gid, ev["nome"], ev["acao"], ev.get("alvo", ""), ev.get("dur", 0))
                if await self._sessao_modo_staff(gid, ev):  # uma mensagem por sessão, editada (não uma por entrada, visita e saída)
                    enviados += 1
                continue
            if ev["t"] == "morte":
                try:
                    await self.bot.banco.mc_morte_registrar(gid, ev["nome"], int(ev.get("mortes", 0)), str(ev.get("causa", "outro")))
                except Exception:  # contar a morte nunca impede o aviso no chat
                    log.exception("Não consegui registrar a morte de %s", ev.get("nome"))
            ctx = await self.contexto_de(gid, ev["nome"], com_perfil=ev["t"] == "entrada") if "nome" in ev else Contexto()
            if ev["t"] == "msg" and RE_KIZA_JOGO.search(ev["texto"]):
                self.bot.loop.create_task(self._kiza_no_jogo(gid, ev, ctx))  # a Kiza responde depois: não atrasa a entrega do chat
            if ev["t"] == "msg" and await self._falar_como_jogador(gid, ev, ctx):
                enviados += 1
                continue
            for chave, texto, embed in embeds.montar_evento(ev, ctx):
                if await self._enviar(gid, chave, texto, embed):
                    enviados += 1
        resposta: dict[str, Any] = {"ok": True, "enviados": enviados}
        if bans:
            resposta["ban_ok"] = ban_ok
        if mutes:
            resposta["mute_ok"] = mute_ok
        return web.json_response(resposta)

    async def _processar_mute(self, gid: int, ev: dict[str, Any]) -> bool:
        """Mute/desmute pedido pelo jogo: REGISTRA (lista, caso, auditoria, log). Não muta ninguém no Discord. False = o jogo repete mais tarde."""
        guild = self.bot.get_guild(gid)
        if guild is None:
            return False
        from cogs.moderacao import desmute_pelo_jogo, mute_pelo_jogo  # import tardio: moderacao importa a ponte indiretamente

        try:
            if ev["t"] == "mute":
                r = await mute_pelo_jogo(
                    self.bot, guild, chave=ev["k"], nick=ev["nome"], mc_id=ev["id"], motivo=ev["motivo"], por_nome=ev["por"], duracao_s=ev["dur"], ate_ms=ev["ate"]
                )
            else:
                r = await desmute_pelo_jogo(self.bot, guild, chave=ev["k"], nick=ev["nome"], mc_id=ev["id"], motivo=ev["motivo"], por_nome=ev["por"])
            return r["estado"] != "em_curso"
        except Exception:
            log.exception("Erro ao processar %s vindo do jogo (%s)", ev["t"], ev.get("nome"))
            return False

    async def _nick_silenciado(self, gid: int, nome: str) -> bool:
        """O nick tem silêncio em vigor? Falha do banco libera a mensagem (o pack do chat é a barreira principal) e fica no log."""
        try:
            return await self.bot.banco.mc_mute_ativo_de(gid, nome=nome) is not None
        except Exception:
            log.exception("Não consegui consultar os silêncios (%s)", nome)
            return False

    async def silencio_do_discord(self, gid: int, user_id: int):
        """Silêncio em vigor da pessoa do Discord: pela conta (user_id do mute) E pela identidade do jogo ligada a ela (id da conta e nick do vínculo).
        Nunca pelo apelido do Discord. None = pode falar. Falha do banco devolve None e fica no log."""
        try:
            vinculo = await self.bot.banco.mc_vinculo_de_usuario(gid, user_id)
            return await self.bot.banco.mc_mute_ativo_de(
                gid, user_id=user_id, mc_id=str(vinculo["mc_id"]) if vinculo else "", nome=str(vinculo["mc_nome"]) if vinculo else ""
            )
        except Exception:
            log.exception("Não consegui consultar o silêncio de %s", user_id)
            return None

    async def _sessao_modo_staff(self, gid: int, ev: dict[str, Any]) -> bool:
        """Entrou/visitou/saiu do modo Staff: cria ou edita a mensagem única da sessão no log da equipe."""
        canal = await self.canal_mc(gid, "adm_modo")
        if canal is None:
            return False
        chave = (gid, ev["nome"].casefold())
        ctx = await self.contexto_de(gid, ev["nome"])
        acao = ev["acao"]
        atual = self._sessoes_modo.get(chave)
        if acao == "entrou" or atual is None:
            # sessão nova (ou o bot reiniciou no meio de uma: aí o início é desconhecido)
            sessao = embeds.SessaoModoStaff(ev["nome"], ev.get("cargo", ""), int(time.time()) if acao == "entrou" else 0)
            mensagem: Optional[discord.Message] = None
        else:
            sessao, mensagem = atual
        if acao == "tp":
            sessao.visitou(ev.get("alvo", "?"))
        elif acao == "saiu":
            sessao.encerrar(ev.get("dur", 0))
        e = embeds.montar_sessao_modo(sessao, ctx)
        try:
            if mensagem is not None:
                try:
                    await mensagem.edit(embed=e, allowed_mentions=discord.AllowedMentions.none())
                except discord.NotFound:
                    mensagem = await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
            else:
                mensagem = await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Não consegui registrar a sessão do modo Staff", exc_info=True)
            return False
        if acao == "saiu":
            self._sessoes_modo.pop(chave, None)
        else:
            self._sessoes_modo[chave] = (sessao, mensagem)
        return True

    async def _registrar_duelo(self, gid: int, ev: dict[str, Any]) -> None:
        """Só o rankeado mexe no ELO; a foto dos dois vai para o /perfil e para o placar de duelos."""
        if ev["modo"] != "rankeado" or ev.get("treino"):
            return
        try:
            for lado in ("a", "b"):
                await self.bot.banco.duelo_registrar(gid, ev[lado])
        except Exception:
            log.exception("Erro ao registrar o duelo")

    async def _processar_ban(self, gid: int, ev: dict[str, Any]) -> bool:
        """Ban/desban pedido pelo jogo: entra na lista única e vai ao Discord (se a conta estiver ligada). False = tente de novo mais tarde."""
        guild = self.bot.get_guild(gid)
        if guild is None:
            return False
        from cogs.moderacao import _mod_id_do_jogo, ban_pelo_jogo, desbanir_unificado  # import tardio: moderacao importa a ponte indiretamente

        try:
            if ev["t"] == "ban":
                await ban_pelo_jogo(
                    self.bot, guild, nick=ev["nome"], mc_id=ev["id"], motivo=ev["motivo"], prova=ev["prova"], por_nome=ev["por"], tipo=ev.get("tipo", "ban"), duracao_s=ev.get("dur", 0)
                )
            else:
                por_id = await _mod_id_do_jogo(self.bot, gid, ev["por"])
                await desbanir_unificado(
                    self.bot, guild, nick=ev["nome"], mc_id=ev["id"], por=ev["por"] or "jogo", por_id=por_id,
                    motivo=ev["motivo"] or "Desbanimento pelo jogo", origem="jogo",
                )
            return True
        except Exception:
            log.exception("Erro ao processar %s vindo do jogo (%s)", ev["t"], ev.get("nome"))
            return False

    async def _somar_reis(self, gid: int, nomes: list[str], dims: Any) -> None:
        """THE THREE CROWNS: o addon manda `dims` (nick -> dimensão) só de quem está ATIVO e em uma das três dimensões do mundo.
        Addon antigo (sem `dims`) ou jogador AFK / em minigame / na introdução: não soma nada. Quem decide e soma é cogs/reis.py."""
        reis = self.bot.get_cog("Reis")
        if reis is None:
            return
        ativos = [(n, dims[n]) for n in nomes if isinstance(dims, dict) and isinstance(dims.get(n), str)]
        try:
            await reis.registrar_status(gid, ativos)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Erro ao somar o tempo dos reis")

    async def rota_reis_abate(self, request: web.Request) -> web.Response:
        """O jogo avisa: um jogador de FORA do time matou outro jogador (minigames e duelos já ficaram de fora). Se a vítima é rei, leva a metade do tempo."""
        corpo = await self._json(request)
        matador, vitima = limpar_texto(corpo.get("matador"), 40), limpar_texto(corpo.get("vitima"), 40)
        gid = self.guild_id()
        reis = self.bot.get_cog("Reis")
        if not matador or not vitima or gid is None or reis is None:
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        try:
            r = await reis.abate(gid, matador, vitima)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Erro ao processar o abate de rei")
            return web.json_response({"ok": False, "erro": "interno"}, status=500)
        return web.json_response({"ok": True, **r})

    async def rota_status(self, request: web.Request) -> web.Response:
        corpo = await self._json(request)
        online = corpo.get("online")
        if not isinstance(online, list):
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        nomes = [n for n in (limpar_texto(x, 40) for x in online[:50]) if n]
        maximo = _inteiro(corpo.get("max"), 1000) or config.MC_MAX_JOGADORES
        anterior = self.status
        self.status = {"online": nomes, "max": maximo, "ts": time.time()}
        mudou = anterior is None or anterior.get("online") != nomes or anterior.get("max") != maximo
        gid = self.guild_id()
        if gid is not None:
            await self.bot.banco.set_config(gid, "mc_status", json.dumps(self.status))
            await self.bot.banco.mc_tempo_registrar(gid, [(self.bot.banco.norm_mc(n), n) for n in nomes])
            await self._somar_reis(gid, nomes, corpo.get("dims"))
        # clãs e guerras do addon (opcionais – addons antigos não mandam)
        clas = validar_clas(corpo.get("clas"))
        guerras = _inteiro(corpo.get("guerras"), 10_000)
        if clas is not None:
            self.status["clas"] = clas
            self.status["guerras"] = guerras or 0
        await self._kitsunes_do_status(gid, corpo.get("kitsunes"))
        t = corpo.get("tps")
        if isinstance(t, dict):
            try:
                self.tps = {k: max(0.0, min(float(t.get(k, 0)), 20.0)) for k in ("atual", "media", "pior")}
            except (TypeError, ValueError):
                self.tps = None
        if mudou:
            self._depois_do_status()
        resposta: dict[str, Any] = {"ok": True}
        if gid is not None:  # a lista única de banidos: o addon expulsa quem estiver nela, em toda entrada (vale com ou sem vínculo)
            try:
                resposta["banidos"] = await self.bot.banco.ban_lista_jogo(gid)
            except Exception:
                log.exception("Erro ao montar a lista de banidos do jogo")
            reis = self.bot.get_cog("Reis")
            if reis is not None:  # THE THREE CROWNS: reis atuais, configuração e avisos de coroação/roubo para o chat do jogo
                try:
                    resposta["reis"] = await reis.para_o_jogo(gid)  # type: ignore[attr-defined]
                except Exception:
                    log.exception("Erro ao montar o estado dos reis para o jogo")
        return web.json_response(resposta)

    async def rota_cla_discord(self, request: web.Request) -> web.Response:
        """Canal Discord do clã (nível 7+): criar, sync e arquivar. Veja cogs_minecraft/clas_discord.py."""
        from cogs_minecraft import clas_discord

        corpo = await self._json(request)
        gid = self.guild_id()
        guild = self.bot.get_guild(gid) if gid is not None else None
        if guild is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        pedido = clas_discord.validar(corpo)
        if pedido is None:
            return web.json_response({"ok": False, "erro": "pedido_invalido"}, status=400)
        return web.json_response(await clas_discord.processar(self.bot, guild, pedido))

    async def rota_chat(self, request: web.Request) -> web.Response:
        gid = self.guild_id()
        if gid is None:
            return web.json_response({"ok": False, "erro": "sem_servidor"}, status=503)
        try:
            desde = int(request.query.get("desde", "-1"))
        except ValueError:
            return web.json_response({"ok": False, "erro": "dados_invalidos"}, status=400)
        banco = self.bot.banco
        if desde < 0:  # primeira consulta depois de ligar: só pega o marcador, sem repetir o passado
            return web.json_response({"ok": True, "ultimo": await banco.mc_chat_ultimo(gid), "mensagens": []})
        mensagens = await banco.mc_chat_desde(gid, desde, 10)
        ultimo = mensagens[-1]["id"] if mensagens else desde
        return web.json_response({"ok": True, "ultimo": ultimo, "mensagens": mensagens})

    # ------------------------------------------------------------------ resumo público para o site
    async def rota_site_resumo(self, request: web.Request) -> web.Response:
        """GET /site/resumo — dados públicos para o site, sem token. Cache de 60 s em memória."""
        try:
            resumo = await self._montar_resumo()
            return web.json_response(resumo, headers=CORS_SITE)
        except Exception:
            log.exception("Erro ao montar resumo do site")
            return web.json_response({"ok": False, "erro": "interno"}, status=503, headers=CORS_SITE)

    async def _montar_resumo(self) -> dict[str, Any]:
        agora = time.monotonic()
        if self._resumo_site and agora - self._resumo_site[0] < RESUMO_SITE_TTL:
            return self._resumo_site[1]
        async with self._resumo_trava:
            # outra corrotina pode ter preenchido enquanto esperava a trava
            if self._resumo_site and time.monotonic() - self._resumo_site[0] < RESUMO_SITE_TTL:
                return self._resumo_site[1]
            resumo = await self._resumo_fresco()
            self._resumo_site = (time.monotonic(), resumo)
            return resumo

    async def _resumo_fresco(self) -> dict[str, Any]:
        gid = self.guild_id()
        st = self.status or {}
        ts_status = st.get("ts", 0)
        online = ts_status > 0 and (time.time() - ts_status) < config.MC_STATUS_VALIDADE

        todos_nomes = st.get("online", []) if online else []
        jogando = todos_nomes[:12]  # no máximo 12 nicks no JSON público
        maximo = st.get("max", config.MC_MAX_JOGADORES) if online else 0

        enderecos = [{"nome": n, "host": h, "porta": p} for n, h, p in config.MC_SERVIDORES]

        # clãs (do último status, enviados pelo addon)
        clas_bruto = st.get("clas")
        clas = None
        guerras = 0
        if isinstance(clas_bruto, list) and clas_bruto:
            clas = sorted(clas_bruto, key=lambda c: c.get("membros", 0), reverse=True)[:RESUMO_SITE_TOP]
            guerras = st.get("guerras", 0)

        # rankings do banco — uma query por vez para não sobrecarregar
        rank_tempo = []
        rank_nivel = []
        if gid is not None:
            banco = self.bot.banco
            try:
                linhas_tempo = await banco.mc_tempo_ranking(gid, "total_s", RESUMO_SITE_TOP)
                rank_tempo = [{"nome": r["nome"], "horas": round(r["total_s"] / 3600, 1)} for r in linhas_tempo]
            except Exception:
                log.exception("Resumo: falha ao buscar ranking de tempo")
            try:
                linhas_nivel = await banco.mc_nivel_ranking(gid, RESUMO_SITE_TOP)
                rank_nivel = [
                    {"nome": r["nome"], "nivel": nivel_por_xp(r["xp"])[0], "rank": nivel_por_xp(r["xp"])[1]}
                    for r in linhas_nivel
                ]
            except Exception:
                log.exception("Resumo: falha ao buscar ranking de nível")

        return {
            "ok": True,
            "servidor": {"online": online, "jogando": len(todos_nomes), "max": maximo, "nicks": jogando},
            "enderecos": enderecos,
            "clas": {"ativos": len(clas_bruto) if isinstance(clas_bruto, list) else 0, "guerras": guerras, "top": clas} if clas else None,
            "ranking_tempo": rank_tempo or None,
            "ranking_nivel": rank_nivel or None,
            "atualizado": int(ts_status) if ts_status else None,
        }

    # ------------------------------------------------------------------ nível subiu pelo jogo: cargos e prêmio como no Discord
    async def _depois_do_xp(self, guild_id: int, user_id: int, antes: int, depois: int) -> None:
        nivel_antes, nivel_depois = nivel_por_xp(antes)[0], nivel_por_xp(depois)[0]
        if nivel_depois <= nivel_antes:
            return
        guild = self.bot.get_guild(guild_id)
        membro = guild.get_member(user_id) if guild else None
        cog = self.bot.get_cog("XP")
        if membro is None or cog is None:
            return
        try:
            await cog.aplicar_cargo_nivel(membro, nivel_depois)  # type: ignore[attr-defined]
            await cog.premiar_niveis(membro, nivel_antes, nivel_depois)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Não apliquei o nível vindo do Minecraft")

    # ------------------------------------------------------------------ chat do Discord para o jogo
    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.author.bot or mensagem.guild is None or mensagem.guild.id != self.guild_id():
            return
        canal_id = await self.bot.banco.get_config_int(mensagem.guild.id, "canal_mc_chat") or config.MC_CANAIS_PADRAO["mc_chat"]
        if mensagem.channel.id != canal_id:
            return
        texto = limpar_texto(discord_para_jogo(mensagem.clean_content), MAX_TEXTO_DISCORD)  # <:nome:id> vira :nome: (o jogo mostra o glyph)
        if mensagem.attachments:
            texto = f"{texto} {textos.MC_MSG_DISCORD_ANEXO}".strip()
        if not texto:
            return
        if await self.silencio_do_discord(mensagem.guild.id, mensagem.author.id) is not None:
            await self._avisar_silenciado(mensagem)  # silenciado no jogo: a mensagem fica no Discord e NÃO vai para o jogo
            return
        nome = limpar_texto(getattr(mensagem.author, "display_name", mensagem.author.name), 32) or mensagem.author.name
        await self.bot.banco.mc_chat_enfileirar(mensagem.guild.id, nome, texto)

    async def _avisar_silenciado(self, mensagem: discord.Message) -> None:
        """Marca a mensagem com 🔇 e, no máximo uma vez por minuto por pessoa, explica que ela não chegou ao jogo. Nunca levanta erro."""
        try:
            await mensagem.add_reaction("🔇")
        except discord.HTTPException:
            pass
        agora = time.monotonic()
        if agora - self._avisos_silencio.get(mensagem.author.id, -1e9) < AVISO_SILENCIADO_COOLDOWN:
            return
        self._avisos_silencio[mensagem.author.id] = agora
        if len(self._avisos_silencio) > 500:  # não cresce sem limite
            self._avisos_silencio = {k: v for k, v in self._avisos_silencio.items() if agora - v < AVISO_SILENCIADO_COOLDOWN}
        try:
            await mensagem.reply(textos.MC_SILENCIADO_DISCORD, delete_after=15, mention_author=False, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            pass

    # ------------------------------------------------------------------ vínculo (comando e botão usam o mesmo caminho)
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    def _bloqueado(self, user_id: int) -> bool:
        agora = time.monotonic()
        recentes = [t for t in self._falhas.get(user_id, []) if agora - t < 600]
        self._falhas[user_id] = recentes
        return len(recentes) >= 5

    async def _ctx_membro(self, guild_id: int, membro: discord.abc.User) -> Contexto:
        return Contexto(
            mencao=f"<@{membro.id}>",
            discord_nome=getattr(membro, "display_name", membro.name),
            avatar_url=membro.display_avatar.url,
        )

    async def vincular_conta(self, guild: discord.Guild, membro: discord.Member, codigo: str) -> tuple[str, Optional[str]]:
        """Tenta ligar a conta com o código. Devolve (resultado, nome do jogador) e avisa o canal de login."""
        if self._bloqueado(membro.id):
            return "muitas", None
        resultado, nome = await self.bot.banco.mc_vincular(guild.id, membro.id, codigo)
        ctx = await self._ctx_membro(guild.id, membro)
        if resultado == "ok":
            await self._enviar(guild.id, "mc_vinculos", embed=embeds.montar_vinculado(nome or "", ctx))
            entrada = self.bot.get_cog("Entrada")
            if entrada is not None:
                await entrada.celebrar_vinculo(guild, membro, nome or "")  # type: ignore[attr-defined]
            pendencia = self.bot.get_cog("PendenciaClear")  # pedido único do dono: limpeza na conta que uma pessoa específica ligar
            if pendencia is not None:
                try:
                    await pendencia.ao_vincular(guild, membro.id, nome or "")  # type: ignore[attr-defined]
                except Exception:
                    log.exception("Falha na pendência única ao vincular %s", membro.id)
        elif resultado == "codigo_invalido":
            self._falhas.setdefault(membro.id, []).append(time.monotonic())
            agora = time.monotonic()
            if agora - self._ultimo_aviso_falha.get(membro.id, -1e9) >= TEMPO_FALHA_CODIGO:
                self._ultimo_aviso_falha[membro.id] = agora
                await self._enviar(guild.id, "mc_vinculos", embed=embeds.montar_codigo_recusado(ctx))
        return resultado, nome

    async def responder_vinculo(self, interaction: discord.Interaction, codigo: str) -> None:
        guild, membro = interaction.guild, interaction.user
        assert guild is not None
        resultado, nome = await self.vincular_conta(guild, membro, codigo)
        n = discord.utils.escape_markdown(nome or "")
        if resultado == "ok":
            e = discord.Embed(title=textos.MC_OK_TITULO, description=textos.MC_VINCULO_OK.format(nome=n), color=config.COR_OK)
        else:
            texto = {
                "muitas": textos.MC_VINCULO_MUITAS,
                "codigo_invalido": textos.MC_VINCULO_INVALIDO,
                "ja_vinculado": textos.MC_VINCULO_JA.format(nome=n),
                "conta_em_uso": textos.MC_VINCULO_EM_USO.format(nome=n),
            }[resultado]
            e = discord.Embed(title=textos.MC_ERRO_TITULO, description=texto, color=config.COR_ERRO)
        await responder(interaction, embed=e, ephemeral=True)

    async def responder_conta(self, interaction: discord.Interaction, alvo: discord.abc.User) -> None:
        guild = interaction.guild
        assert guild is not None
        vinculo = await self.bot.banco.mc_vinculo_de_usuario(guild.id, alvo.id)
        if vinculo is None:
            if alvo.id == interaction.user.id:
                e = discord.Embed(title=textos.MC_CONTA_SEM_TITULO, description=textos.MC_CONTA_SEM_DESC, color=config.COR_AVISO)
            else:
                e = discord.Embed(description=textos.MC_CONTA_NENHUMA.format(alvo=f"<@{alvo.id}>"), color=config.COR_AVISO)
            await responder(interaction, embed=e, ephemeral=True)
            return
        perfil = await self.bot.banco.obter_perfil(guild.id, alvo.id)
        nivel = nivel_por_xp(perfil["xp"])[0]
        e = discord.Embed(title=textos.MC_CONTA_TITULO, color=config.COR_PRINCIPAL)
        e.description = textos.MC_CONTA_CORPO.format(
            alvo=f"<@{alvo.id}>",
            nome=discord.utils.escape_markdown(vinculo["mc_nome"]),
            nivel=nivel,
            saldo=formatar_moeda(perfil["saldo"]),
            xp=formatar_numero(perfil["xp"]),
        )
        e.set_thumbnail(url=alvo.display_avatar.url)
        await responder(interaction, embed=e, ephemeral=True)

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="vincular", description="Ligue sua conta do Minecraft com o código que aparece na tela do jogo.")
    @app_commands.describe(codigo="O código de 6 letras que aparece na tela preta do jogo")
    @app_commands.checks.cooldown(1, 3.0)
    async def vincular(self, interaction: discord.Interaction, codigo: str) -> None:
        await self.responder_vinculo(interaction, codigo)

    @app_commands.command(name="online", description="Mostra quem está jogando Minecraft agora.")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 10.0)
    async def online(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        if self.status is None:
            bruto = await self.bot.banco.get_config(guild.id, "mc_status")
            try:
                self.status = json.loads(bruto) if bruto else None
            except ValueError:
                self.status = None
        mencoes: dict[str, str] = {}
        if embeds.status_online(self.status, time.time()) and self.status is not None:
            for nome in self.status.get("online", []):
                vinculo = await self.bot.banco.mc_vinculo_por_nome(guild.id, nome)
                if vinculo is not None:
                    mencoes[nome] = f"<@{vinculo['user_id']}>"
        await interaction.response.send_message(
            embed=embeds.montar_online(self.status, time.time(), mencoes), allowed_mentions=discord.AllowedMentions.none()
        )

    @grupo.command(name="conta", description="Mostra a conta do Minecraft ligada à sua (ou à de outra pessoa).")
    @app_commands.describe(membro="Quem (deixe em branco para ver a sua)")
    async def conta(self, interaction: discord.Interaction, membro: Optional[discord.Member] = None) -> None:
        await self.responder_conta(interaction, membro or interaction.user)

    @grupo.command(name="desvincular", description="(Staff) Desliga a conta do Minecraft de alguém. O saldo e o XP ficam no Discord.")
    @app_commands.describe(membro="Quem")
    @exigir_nivel(config.NIVEL_STAFF)
    async def desvincular(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        guild = interaction.guild
        assert guild is not None
        nome = await self.bot.banco.mc_desvincular(guild.id, membro.id)
        if nome is None:
            await responder(interaction, textos.MC_DESVINCULO_NADA.format(alvo=membro.mention), ephemeral=True)
            return
        log.info("%s desvinculou %s (%s)", interaction.user, membro, nome)
        nick = self.bot.get_cog("NickSinc")
        if nick is not None:  # devolve o apelido de antes
            await nick.ao_desvincular(guild, membro.id)  # type: ignore[attr-defined]
        ctx = await self._ctx_membro(guild.id, membro)
        await self._enviar(guild.id, "mc_vinculos", embed=embeds.montar_desvinculado(nome, ctx, interaction.user.mention))
        await responder(
            interaction,
            textos.MC_DESVINCULO_OK.format(alvo=membro.mention, nome=discord.utils.escape_markdown(nome)),
            ephemeral=True,
        )

    @grupo.command(name="painel", description="(Admin) Publica de novo os painéis do ip-e-porta e do login.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def painel(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        ok = await self.garantir_paineis(forcar=True)
        await interaction.followup.send("Painéis atualizados. 🦊" if ok else "Não consegui publicar os painéis (confira os canais e minhas permissões).", ephemeral=True)

    # ------------------------------------------------------------------ Kitsune: o jogo manda, o cargo do Discord só espelha
    @staticmethod
    def _selo_do_corpo(bruto: Any) -> Optional[tuple[bool, int]]:
        """Lê {ativo, ate} que o jogo manda no sync. None se não veio ou veio estranho (nunca mexe no cargo por engano)."""
        if not isinstance(bruto, dict) or not isinstance(bruto.get("ativo"), bool):
            return None
        ate = bruto.get("ate", 0)
        if isinstance(ate, bool) or not isinstance(ate, (int, float)) or ate != ate or ate < 0 or ate > 4_000_000_000_000:
            return None
        return bruto["ativo"], int(ate)

    async def cargo_kitsune_id(self, guild_id: int) -> int:
        return await self.bot.banco.get_config_int(guild_id, "cargo_kitsune") or config.CARGO_KITSUNE_PADRAO

    @staticmethod
    def kitsune_vale(ativo: bool, ate: int, agora_ms: int) -> bool:
        """O selo vale agora? (tem no jogo e, se tem prazo, ainda não passou)"""
        return bool(ativo) and (ate == 0 or ate > agora_ms)

    async def _cargo_kitsune(self, guild: discord.Guild, membro: discord.Member, desejado: bool, motivo: str) -> bool:
        """Põe ou tira o cargo Kitsune para ele ficar como o jogo manda. True se mudou."""
        cargo = guild.get_role(await self.cargo_kitsune_id(guild.id))
        if cargo is None:
            log.warning("Cargo Kitsune não encontrado no servidor %s", guild.id)
            return False
        tem = cargo in membro.roles
        if tem == desejado:
            return False
        self._mexendo[membro.id] = time.monotonic() + 15
        try:
            if desejado:
                await membro.add_roles(cargo, reason=motivo)
            else:
                await membro.remove_roles(cargo, reason=motivo)
        except discord.HTTPException:
            log.warning("Não consegui mexer no cargo Kitsune de %s", membro, exc_info=True)
            return False
        return True

    async def receber_kitsune(self, guild_id: int, user_id: int, nome_mc: str, ativo: bool, ate: int) -> None:
        """O jogo disse como está o selo Kitsune da pessoa: guarda, ajusta o cargo e avisa quando mudou."""
        agora_ms = int(time.time() * 1000)
        desejado = self.kitsune_vale(ativo, ate, agora_ms)  # o que fica guardado já vale "agora": selo com prazo vencido é inativo
        antes, depois_guardado = await self.bot.banco.mc_kitsune_registrar(guild_id, user_id, desejado, ate)
        desejado = bool(depois_guardado["ativo"])  # quem perdeu o Kitsune (banido com provas) volta inativo, venha de onde vier o selo
        tinha = antes is not None and bool(antes["ativo"])
        guild = self.bot.get_guild(guild_id)
        membro = guild.get_member(user_id) if guild else None
        if guild is not None and membro is not None:
            await self._cargo_kitsune(guild, membro, desejado, "Kitsune do Minecraft")
        if desejado == tinha:
            return
        ctx = await self.contexto_de(guild_id, nome_mc)
        if desejado:
            await self._enviar(guild_id, "mc_historico", embed=embeds.montar_kitsune_dado(nome_mc, ctx, ate))
        else:
            expirou = ate > 0 and ate <= agora_ms
            await self._enviar(guild_id, "mc_historico", embed=embeds.montar_kitsune_fim(nome_mc, ctx, expirou))

    async def _kitsunes_do_status(self, guild_id: Optional[int], bruto: Any) -> None:
        """O jogo manda, junto do status, quem tem selo com prazo (também quem está offline): ajusta o cargo de quem ligou a conta."""
        if guild_id is None or not isinstance(bruto, list):
            return
        for item in bruto[:100]:
            if not isinstance(item, dict):
                continue
            nome = limpar_texto(item.get("nome", ""), 40)
            ate = _inteiro(item.get("ate"), 4_000_000_000_000)
            if not nome or ate is None or ate <= 0:
                continue
            vinculo = await self.bot.banco.mc_vinculo_por_nome(guild_id, nome)
            if vinculo is None:
                continue
            atual = await self.bot.banco.mc_kitsune_de(guild_id, vinculo["user_id"])
            if atual is not None and bool(atual["ativo"]) and int(atual["ate"]) == ate:
                continue  # nada mudou: não mexe
            await self.receber_kitsune(guild_id, vinculo["user_id"], vinculo["mc_nome"], True, ate)

    @tasks.loop(minutes=5)
    async def vencer_kitsune(self) -> None:
        """Selos com prazo que passaram: tira o cargo (o jogo também tira o dele; aqui vale mesmo se a pessoa estiver offline)."""
        try:
            for linha in await self.bot.banco.mc_kitsune_vencidos(int(time.time() * 1000)):
                vinculo = await self.bot.banco.mc_vinculo_de_usuario(linha["guild_id"], linha["user_id"])
                atual = await self.bot.banco.mc_kitsune_de(linha["guild_id"], linha["user_id"])
                nome = vinculo["mc_nome"] if vinculo is not None else "?"
                await self.receber_kitsune(linha["guild_id"], linha["user_id"], nome, False, int(atual["ate"]) if atual else 0)
        except Exception:
            log.exception("Erro ao vencer selos Kitsune")

    @vencer_kitsune.before_loop
    async def _antes_de_vencer(self) -> None:
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_member_update(self, antes: discord.Member, depois: discord.Member) -> None:
        """Mexeram no cargo Kitsune na mão? Para quem tem conta ligada e estado conhecido do jogo, ele volta ao que o jogo manda."""
        if depois.guild.id != self.guild_id():
            return
        cargo_id = await self.cargo_kitsune_id(depois.guild.id)
        tinha, tem = antes.get_role(cargo_id) is not None, depois.get_role(cargo_id) is not None
        if tinha == tem or time.monotonic() < self._mexendo.get(depois.id, 0.0):
            return
        estado = await self.bot.banco.mc_kitsune_de(depois.guild.id, depois.id)
        if estado is None:
            return  # o jogo ainda não disse nada sobre essa pessoa: não mexe
        desejado = self.kitsune_vale(bool(estado["ativo"]), int(estado["ate"]), int(time.time() * 1000))
        if tem != desejado and await self._cargo_kitsune(depois.guild, depois, desejado, "Kitsune só pelo jogo: voltei ao que o servidor manda"):
            log.info("Cargo Kitsune de %s voltou ao que o jogo manda (%s)", depois, "tem" if desejado else "não tem")

    @grupo.command(name="kitsune", description="(Staff) Mostra quem é Kitsune pelo jogo e quem tem o cargo sem o selo.")
    @exigir_nivel(config.NIVEL_STAFF)
    async def kitsune(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        banco = self.bot.banco
        agora_ms = int(time.time() * 1000)
        nomes = {linha["user_id"]: linha["mc_nome"] for linha in await banco.mc_vinculos_lista(guild.id)}
        com: list[str] = []
        ativos: set[int] = set()
        for linha in await banco.mc_kitsune_lista(guild.id):
            if self.kitsune_vale(bool(linha["ativo"]), int(linha["ate"]), agora_ms):
                ativos.add(linha["user_id"])
                prazo = embeds.texto_prazo(int(linha["ate"]), com_articulo=False)
                com.append(textos.MC_KITSUNE_CMD_LINHA.format(mencao=f"<@{linha['user_id']}>", mc=discord.utils.escape_markdown(nomes.get(linha["user_id"], "?")), prazo=prazo))
        so_cargo: list[str] = []
        cargo = guild.get_role(await self.cargo_kitsune_id(guild.id))
        for membro in (cargo.members if cargo else []):
            if membro.id in ativos:
                continue
            if membro.id in nomes:
                situacao = textos.MC_KITSUNE_CMD_SEM_SELO.format(mc=discord.utils.escape_markdown(nomes[membro.id]))
            else:
                situacao = textos.MC_KITSUNE_CMD_SEM_CONTA
            so_cargo.append(textos.MC_KITSUNE_CMD_SO_CARGO_LINHA.format(mencao=membro.mention, situacao=situacao))

        def bloco(linhas: list[str]) -> str:
            texto = "\n".join(linhas[:15]) if linhas else textos.MC_KITSUNE_CMD_NADA
            if len(linhas) > 15:
                texto += f"\n… e mais {len(linhas) - 15}"
            return texto[:1024]

        e = discord.Embed(title=textos.MC_KITSUNE_CMD_TITULO, color=config.COR_PRINCIPAL)
        e.add_field(name=textos.MC_KITSUNE_CMD_COM.format(n=len(com)), value=bloco(com), inline=False)
        e.add_field(name=textos.MC_KITSUNE_CMD_SO_CARGO.format(n=len(so_cargo)), value=bloco(so_cargo), inline=False)
        e.set_footer(text=textos.MC_KITSUNE_CMD_RODAPE)
        await responder(interaction, embed=e, ephemeral=True)

    # ------------------------------------------------------------------ painéis (ip-e-porta e log-in)
    async def _mencao_canal(self, guild_id: int, chave: str, padrao: str) -> str:
        canal_id = await self.bot.banco.get_config_int(guild_id, f"canal_{chave}") or config.MC_CANAIS_PADRAO.get(chave)
        return f"<#{canal_id}>" if canal_id else padrao

    async def garantir_paineis(self, forcar: bool = False) -> bool:
        """Publica (ou edita) os dois painéis. Só mexe se o conteúdo mudou, a não ser que `forcar`."""
        gid = self.guild_id()
        guild = self.bot.get_guild(gid) if gid else None
        if guild is None:
            return False
        if self.status is None:
            bruto = await self.bot.banco.get_config(guild.id, "mc_status")
            if bruto:
                try:
                    self.status = json.loads(bruto)
                except ValueError:
                    self.status = None
        feito = True
        # ip-e-porta
        canal_ip = await self.canal_mc(guild.id, "mc_ip")
        if isinstance(canal_ip, discord.TextChannel):
            arquivo = arquivo_banner("ip")  # a arte do painel (assets/banners/ip.webp) vai dentro do próprio embed
            e = embeds.montar_painel_ip(
                self.status,
                time.time(),
                await self._mencao_canal(guild.id, "mc_login", "#log-in"),
                arquivo.filename if arquivo else None,
            )
            assinatura = json.dumps(e.to_dict(), sort_keys=True)
            if forcar or assinatura != self._ip_publicado:
                try:
                    await publicar_ou_editar(
                        self.bot, guild, canal_ip, "mc_ip", embeds=[e], arquivos=[arquivo] if arquivo else None, view=PainelIpView()
                    )
                    self._ip_publicado = assinatura
                except discord.HTTPException:
                    log.warning("Falha ao publicar o painel do ip-e-porta", exc_info=True)
                    feito = False
        else:
            feito = False
        # log-in (só republica se forçado ou se ainda não existe: o texto não muda sozinho)
        canal_login = await self.canal_mc(guild.id, "mc_login")
        if isinstance(canal_login, discord.TextChannel):
            ja_existe = await self.bot.banco.get_config_int(guild.id, "msg_mc_login")
            if forcar or not ja_existe:
                try:
                    e = embeds.montar_painel_login(await self._mencao_canal(guild.id, "mc_chat", "#chat-bridge"))
                    await publicar_ou_editar(self.bot, guild, canal_login, "mc_login", embeds=[e], view=PainelLoginView(self))
                except discord.HTTPException:
                    log.warning("Falha ao publicar o painel de login", exc_info=True)
                    feito = False
        else:
            feito = False
        await self._limpar_canal_login(canal_login)
        return feito

    async def atualizar_contador(self, agora: Optional[float] = None, relogio: Optional[float] = None) -> bool:
        """Põe no nome do canal contador quantas pessoas jogam ("「💚」【⟬ Há 2 pessoas onlines! ⟭】"). True se trocou o nome.

        O Discord só deixa renomear um canal 2 vezes a cada 10 minutos: usa uma janela deslizante (MC_CONTADOR_LIMITE trocas em
        MC_CONTADOR_JANELA segundos). Quase sempre a troca é imediata; se a janela encheu, a mudança espera a próxima rodada."""
        gid = self.guild_id()
        canal = await self.canal_mc(gid, "mc_online") if gid is not None else None
        if canal is None or not hasattr(canal, "edit"):
            return False
        desejado = embeds.nome_canal_online(self.status, time.time() if agora is None else agora)
        if getattr(canal, "name", None) == desejado:
            return False
        relogio = time.monotonic() if relogio is None else relogio
        self._trocas_contador = [t for t in self._trocas_contador if relogio - t < config.MC_CONTADOR_JANELA]
        if len(self._trocas_contador) >= config.MC_CONTADOR_LIMITE:
            return False
        self._trocas_contador.append(relogio)  # conta já: se falhar, o limite do Discord pode ter estourado e não insistimos
        try:
            await canal.edit(name=desejado, reason="Contador de jogadores do Minecraft")  # type: ignore[attr-defined]
        except discord.HTTPException:
            log.warning("Não consegui renomear o canal contador", exc_info=True)
            return False
        return True

    def _depois_do_status(self) -> None:
        """O jogo acabou de mandar o status: atualiza o contador e o painel na hora, sem esperar a próxima rodada."""

        async def atualizar() -> None:
            try:
                await self.atualizar_contador()
                await self.garantir_paineis()
            except Exception:
                log.exception("Erro ao atualizar o contador depois do status")

        tarefa = asyncio.get_running_loop().create_task(atualizar())
        self._tarefas.add(tarefa)
        tarefa.add_done_callback(self._tarefas.discard)

    async def _limpar_canal_login(self, canal: Optional[discord.abc.Messageable]) -> None:
        """Uma vez só: apaga do canal de login os registros que o bot postou antes (ele fica só com o painel)."""
        gid = self.guild_id()
        if gid is None or not isinstance(canal, discord.TextChannel) or await self.bot.banco.get_config(gid, "mc_login_limpo") == "1":
            return
        painel_id = await self.bot.banco.get_config_int(gid, "msg_mc_login")
        if not painel_id:
            return  # o painel ainda não existe: nada seguro para preservar
        titulos = {textos.MC_LOGIN_ENTROU_TITULO, textos.MC_LOGIN_SAIU_TITULO, textos.MC_LOGIN_VINCULADO_TITULO, textos.MC_LOGIN_DESVINCULADO_TITULO, textos.MC_LOGIN_FALHA_TITULO}
        try:
            async for msg in canal.history(limit=200):
                if self.bot.user is None or msg.author.id != self.bot.user.id or msg.id == painel_id:
                    continue
                if any(e.title in titulos for e in msg.embeds):
                    await msg.delete()
            await self.bot.banco.set_config(gid, "mc_login_limpo", "1")
        except discord.HTTPException:
            log.warning("Não consegui limpar o canal de login", exc_info=True)

    @tasks.loop(seconds=60)
    async def atualizar_paineis(self) -> None:
        try:
            await self.garantir_paineis()
            await self.atualizar_contador()
        except Exception:
            log.exception("Erro ao atualizar os painéis do Minecraft")

    @atualizar_paineis.before_loop
    async def _antes_dos_paineis(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Ponte(bot))
