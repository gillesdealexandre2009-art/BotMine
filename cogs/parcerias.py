"""Parcerias da VULPUS: pedido, código de vínculo, análise com pontuação, aprovação SEMPRE humana, divulgação ocasional, revisão e relatório.

NÃO usa IA (nenhuma chamada ao cérebro): as mensagens vêm de textos_parcerias.py e as regras são determinísticas (utils/parcerias.py).
Não substitui nem conta como divulgação o sistema de mensagens aleatórias (cogs/vida.py).

Modalidades:
  * Parceria (normal): registro + mensagem oficial de apresentação; sem divulgação recorrente da Kiza e sem página no site.
  * Mega Parceria: divulgação recíproca ocasional (agendada no banco), convite próprio rastreado, relatório mensal, mural e página no site.
Fora da casa (servidor parceiro ou pendente) a Kiza só atende os comandos de parceria (veja utils/servidores.py e main.py).
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import time
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_parcerias as tp
from database.util import agora
from utils import parcerias as regras
from utils import servidores
from utils.helpers import embed, enviar_log, responder, truncar
from utils.permissoes import exigir_permissao, tem_permissao
from cogs.parcerias_portal import PortalParcerias
from cogs.parcerias_v2 import ParceriasV2, avaliar_movimento
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.parcerias")

PERMISSAO = "partnerships.manage"
PERMISSOES_DO_CONVITE_DA_KIZA = 1024 + 2048 + 16384  # só ver o canal, enviar mensagens e incorporar links (o mínimo para divulgar)
TOLERANCIA_ATRASO_S = 15 * 60  # um envio atrasado além disto não sai: é reagendado a partir de agora
ESPACO_ENVIOS_S = 5.0  # pausa entre dois envios na mesma rodada (rate limit do Discord)
MAX_ENVIOS_POR_RODADA = 3
TENTATIVAS_CODIGO = (5, 600)  # 5 códigos errados em 10 min por pessoa
MAX_DESCRICAO = 300
STATUS_ROTULO = {
    "solicitada": "pedido recebido", "aguardando_vinculo": "aguardando vínculo", "em_analise": "em análise", "ativa": "ativa",
    "pausada": "pausada", "recusada": "recusada", "encerrada": "encerrada", "expirada": "expirada",
}


class M:
    """Respostas operacionais (comandos). O que vai para o parceiro/mural está em textos_parcerias.py."""
    SEM_CASA = "🦊 Não achei o servidor da casa configurado."
    SEM_PARCERIA = "🦊 Não achei essa parceria."
    SO_ADMIN = "🦊 Só quem tem a permissão **Gerenciar Servidor** pode usar isso aqui."
    SO_CASA = "🦊 Isso só funciona dentro da VULPUS."
    SO_PARCEIRO = "🦊 Isso é para usar no servidor do parceiro."
    SEM_PARCERIA_AQUI = "🦊 Este servidor não tem parceria registrada."
    CODIGO_INVALIDO = "🦊 Esse código não confere. Confira se copiou inteiro (`VULP-XXXX-XXXX`) ou peça outro para a equipe."
    CODIGO_USADO = "🦊 Esse código já foi usado. Cada código vale uma vez só; peça outro para a equipe."
    CODIGO_EXPIRADO = "🦊 Esse código venceu. Peça outro para a equipe da VULPUS."
    MUITAS_TENTATIVAS = "🦊 Muitas tentativas erradas seguidas. Espere uns minutos e tente de novo."
    DUPLICADO = "🦊 Este servidor já tem um pedido ou parceria em andamento. Não precisa vincular de novo."
    SERVIDOR_DA_CASA = "🦊 Este é o próprio servidor da VULPUS, não dá para fazer parceria consigo mesmo."
    CONVITE_OUTRO = "🦊 Esse convite é de outro servidor. Use um convite permanente **deste** servidor."
    CANAL_INVALIDO = "🦊 Não consigo enviar mensagens nesse canal (preciso de Ver Canal, Enviar Mensagens e Incorporar Links). Ajuste e tente de novo."
    STATUS_ERRADO = "🦊 Essa parceria não está num estado que permite isso ({status})."
    MEGA_CHEIA = "🦊 Já temos {n} Mega Parcerias ativas (o limite). Libere uma vaga antes de aprovar outra."
    KIZA_FORA = "🦊 Eu não estou mais no servidor do parceiro. Ele precisa me convidar e vincular de novo."
    SEM_EQUIPE_CANAL = "🦊 Configure o canal **Parcerias da equipe** em /setup para os pedidos chegarem à equipe."
    SO_DONO = "🦊 Só o dono do servidor (ou do bot) mexe na lista de servidores da casa."
    REQUISITOS = "🦊 O servidor não atinge os requisitos: {lista}. Só o dono da VULPUS pode forçar a aprovação (`/parceria forcar`)."
    VETOS_FORCAR = "🦊 Nem o dono pode forçar com vetos declarados (idioma ou conteúdo). Peça ao parceiro para refazer o vínculo corrigido."
    CONVITE_INVALIDO_FORCAR = "🦊 O convite do parceiro não está válido (ou é de outro servidor). Ele precisa de um convite permanente deste servidor, via `/parceria editar`."
    SO_DONO_FORCAR = "🦊 Só o dono do servidor da VULPUS pode forçar uma parceria."
    FORCAR_SEM_VINCULO = "🦊 O servidor precisa estar vinculado por código (status em análise) antes. Gere o código e peça para ele usar `/parceria vincular`."


# ------------------------------------------------------------------ views
class ViewAprovacao(BaseView):
    """Botões do canal privado da equipe. Persistente: acha a parceria pelo id da mensagem."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Aprovar", emoji="✅", style=discord.ButtonStyle.success, custom_id="kiza:parceria:aprovar")
    async def aprovar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is not None:
            await cog.clique_aprovar(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label="Recusar", emoji="⛔", style=discord.ButtonStyle.danger, custom_id="kiza:parceria:recusar")
    async def recusar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is not None:
            await cog.clique_recusar(interaction)  # type: ignore[attr-defined]


class ViewEdicao(BaseView):
    """Aprovar ou recusar a mudança de descrição/convite pedida pelo parceiro."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Aprovar edição", emoji="✅", style=discord.ButtonStyle.success, custom_id="kiza:parceria:edicao_ok")
    async def ok(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is not None:
            await cog.clique_edicao(interaction, True)  # type: ignore[attr-defined]

    @discord.ui.button(label="Recusar edição", emoji="⛔", style=discord.ButtonStyle.danger, custom_id="kiza:parceria:edicao_no")
    async def nao(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is not None:
            await cog.clique_edicao(interaction, False)  # type: ignore[attr-defined]


class ViewPedir(BaseView):
    """Painel público "Pedir parceria": formulário ou ticket de Parceria (reaproveita cogs/tickets.py)."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label="Pedir parceria", emoji="📨", style=discord.ButtonStyle.primary, custom_id="kiza:parceria:pedir")
    async def pedir(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(ModalPedido("normal"))  # o botão antigo (painéis já publicados) continua valendo: Parceria normal

    @discord.ui.button(label="Pedir Mega Parceria", emoji="🦊", style=discord.ButtonStyle.success, custom_id="kiza:parceria:pedir_mega")
    async def pedir_mega(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(ModalPedido("mega"))

    @discord.ui.button(label="Falar com a equipe (ticket)", emoji="🎫", style=discord.ButtonStyle.secondary, custom_id="kiza:parceria:ticket")
    async def ticket(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        tickets = interaction.client.get_cog("Tickets")
        if tickets is None:
            await responder(interaction, "🦊 Os tickets estão fora do ar agora. Tente de novo mais tarde.")
            return
        await tickets.abrir_ticket(interaction, "parceria")  # type: ignore[attr-defined]


class ModalPedido(discord.ui.Modal, title="Pedir parceria"):
    """A modalidade vem do BOTÃO que abriu o formulário (nunca digitada): `normal` ou `mega`."""

    nome = discord.ui.TextInput(label="Nome do servidor", max_length=80)
    convite = discord.ui.TextInput(label="Link de convite permanente", placeholder="https://discord.gg/...", max_length=100)
    membros = discord.ui.TextInput(label="Quantos membros o servidor tem?", max_length=7)
    declaracao = discord.ui.TextInput(
        label="Equipe ativa? Tem algum veto?", style=discord.TextStyle.paragraph, required=False, max_length=300,
        placeholder="Ex.: equipe ativa, em português, sem conteúdo adulto/golpe/ódio/raid",
    )

    def __init__(self, modalidade: str = "normal") -> None:
        super().__init__(title="Pedir Mega Parceria" if modalidade == "mega" else "Pedir parceria")
        self.modalidade = "mega" if modalidade == "mega" else "normal"

    async def on_submit(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is None:
            await responder(interaction, "🦊 O sistema de parcerias está fora do ar agora.")
            return
        await cog.receber_pedido(  # type: ignore[attr-defined]
            interaction, str(self.nome), str(self.convite), str(self.membros), self.modalidade, str(self.declaracao)
        )

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        log.exception("Erro no formulário de parceria", exc_info=error)
        await responder(interaction, "🦊 Tropecei aqui. Tente de novo em instantes.")


class ModalRecusa(discord.ui.Modal, title="Recusar parceria"):
    motivo = discord.ui.TextInput(label="Motivo (opcional, o parceiro pode ver)", required=False, max_length=200)

    def __init__(self, parceria_id: int) -> None:
        super().__init__()
        self.parceria_id = parceria_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Parcerias")
        if cog is not None:
            await cog.executar_recusa(interaction, self.parceria_id, str(self.motivo))  # type: ignore[attr-defined]


def _json_cartao(p: Any) -> bool:
    """True se há um cartão pendente (edição pelo portal) na parceria."""
    try:
        return bool(json.loads(p["cartao_pendente"] or "{}"))
    except (TypeError, ValueError):
        return False


def _agora_utc() -> datetime:
    return datetime.now(timezone.utc)


class Parcerias(PortalParcerias, ParceriasV2, commands.Cog):
    parceria = app_commands.Group(name="parceria", description="Parcerias da VULPUS.", guild_only=True)
    prospectar = app_commands.Group(name="prospectar", description="(Equipe) Funil de prospecção de parceiros.", parent=parceria)
    casa = app_commands.Group(name="casa", description="(Dono) Lista de servidores onde a Kiza age por inteiro.", parent=parceria)
    # o grupo /parceria já está no limite de 25 subcomandos do Discord: os recursos novos ficam neste grupo irmão
    extra = app_commands.Group(name="parceria-extra", description="(Equipe) Envio imediato, cartão nos dois lados e movimento do canal.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.rng = random.Random()
        self.token = uuid.uuid4().hex  # identifica ESTE processo nas reivindicações atômicas
        self._lock_div = asyncio.Lock()
        self._tentativas: dict[int, list[float]] = {}
        self._semeado = False

    # ------------------------------------------------------------------ ciclo de vida
    async def cog_load(self) -> None:
        self.divulgar.start()
        self.manutencao.start()

    async def cog_unload(self) -> None:
        self.divulgar.cancel()
        self.manutencao.cancel()

    def views_persistentes(self) -> list[discord.ui.View]:
        return [ViewAprovacao(), ViewEdicao(), ViewPedir()]

    def view_pedir(self) -> discord.ui.View:
        return ViewPedir()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        """Primeira execução: adota os servidores atuais como casa (seed único). Depois: servidor desconhecido vira pendente."""
        try:
            novos = await servidores.adotar_atuais(self.bot, config.SERVIDORES_CASA)
            self._semeado = True
            if novos:
                log.info("Servidores desconhecidos marcados como pendentes: %s", novos)
        except Exception:
            log.exception("Falha ao adotar os servidores atuais")

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        """Entrou num servidor novo: fica PENDENTE e não faz nada; sai sozinha se ninguém vincular com um código."""
        if guild.id in config.SERVIDORES_CASA:
            await self.bot.banco.servidor_definir(guild.id, servidores.CASA, guild.name, "config")
            servidores.definir(guild.id, servidores.CASA)
            return
        if await self.bot.banco.servidor_inserir_se_novo(guild.id, servidores.PENDENTE, guild.name, "guild_join"):
            servidores.definir(guild.id, servidores.PENDENTE)
        if await self.bot.banco.rascunho_obter(guild.id) is not None or await self.bot.banco.parceria_viva_do_servidor(guild.id) is not None:
            # quem tem pedido em andamento pelo portal convidou a Kiza de propósito: não é desconhecido, não sai sozinha
            await self.bot.banco.servidor_definir(guild.id, servidores.PARCEIRO, guild.name, "portal")
            servidores.definir(guild.id, servidores.PARCEIRO)
        log.info("Entrei no servidor %s como pendente", guild.id)

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        banco = self.bot.banco
        if await banco.servidor_tipo(guild.id) == servidores.CASA:
            return  # nunca esquece a casa
        await banco.servidor_remover(guild.id)
        servidores.definir(guild.id, None)
        await banco.kiza_apagar_servidor(guild.id)  # privacidade: as chaves e o registro do painel daquele servidor somem quando a Kiza sai
        p = await banco.parceria_viva_do_servidor(guild.id)
        if p is not None and p["status"] in ("ativa", "pausada") and p["kiza_presente"]:
            await banco.parceria_mudar_status(p["id"], ("ativa",), "pausada", motivo="a Kiza saiu ou foi removida do servidor")
            await self._avisar_equipe(f"A Kiza não está mais no servidor da parceria #{p['id']} (**{p['nome']}**). Pausei a parceria.")
            await self.atualizar_mural()

    # ------------------------------------------------------------------ utilidades
    def guild_casa(self) -> Optional[discord.Guild]:
        casas = self.bot.guilds
        return casas[0] if casas else None

    async def ajustes(self, guild_id: int) -> dict[str, int]:
        return {k: await self.bot.banco.ajuste(guild_id, k) for k in config.AJUSTES if k.startswith("parceria_")}

    async def _canal_cfg(self, guild: Any, chave: str) -> Optional[Any]:
        """Canal escolhido no /setup (config `canal_<chave>`). Só vale se ainda existe e dá para enviar nele."""
        canal_id = await self.bot.banco.get_config_int(guild.id, f"canal_{chave}")
        canal = guild.get_channel(canal_id) if canal_id else None
        return canal if canal is not None and hasattr(canal, "send") else None

    async def canal_equipe(self, guild: Optional[discord.Guild] = None) -> Optional[discord.TextChannel]:
        guild = guild or self.guild_casa()
        if guild is None:
            return None
        return await self._canal_cfg(guild, "parcerias_equipe")

    async def _enviar(self, canal: Any, **kw: Any) -> tuple[Optional[discord.Message], str]:
        """Envia sem mencionar ninguém. Devolve (mensagem, erro): erro vazio se deu certo."""
        kw.setdefault("allowed_mentions", discord.AllowedMentions.none())
        try:
            return await canal.send(**kw), ""
        except discord.HTTPException as e:
            return None, f"{getattr(e, 'status', '?')}: {truncar(str(getattr(e, 'text', '') or e), 120)}"

    async def _avisar_equipe(self, texto: str, **kw: Any) -> Optional[discord.Message]:
        canal = await self.canal_equipe()
        if canal is None:
            log.warning("Aviso de parceria sem canal da equipe: %s", texto)
            return None
        msg, erro = await self._enviar(canal, content=texto, **kw)
        if erro:
            log.warning("Falha ao avisar a equipe: %s", erro)
        return msg

    async def _log(self, titulo: str, desc: str) -> None:
        """Log das operações importantes no canal de logs gerais (sem dados privados: só id, nome do servidor e quem fez)."""
        guild = self.guild_casa()
        if guild is not None:
            try:
                await enviar_log(self.bot, guild, "logs_gerais", embed=embed(titulo, desc, config.COR_INFO))
            except Exception:
                log.warning("Falha ao registrar o log de parceria", exc_info=True)

    @staticmethod
    def faltas_no_canal(guild: discord.Guild, canal: Any) -> list[str]:
        if guild.me is None or not hasattr(canal, "permissions_for"):
            return ["Ver Canal"]
        perms = canal.permissions_for(guild.me)
        faltam = []
        for attr, nome in (("view_channel", "Ver Canal"), ("send_messages", "Enviar Mensagens"), ("embed_links", "Incorporar Links")):
            if not getattr(perms, attr, False):
                faltam.append(nome)
        return faltam

    async def _pode_gerenciar(self, interaction: discord.Interaction) -> bool:
        """Checa a permissão NO SERVIDOR, a cada comando e a cada botão (o que o Discord mostra ou esconde não vale)."""
        if interaction.guild is None or not servidores.servidor_permitido(interaction.guild.id) or getattr(interaction.user, 'guild', None) is None:
            return False
        return await tem_permissao(self.bot, interaction.user, PERMISSAO)

    @staticmethod
    def _eh_admin_parceiro(membro: Any) -> bool:
        p = membro.guild_permissions
        return bool(p.manage_guild or p.administrator or membro.guild.owner_id == membro.id)

    def link_kiza(self) -> str:
        cid = getattr(self.bot, "application_id", None) or getattr(getattr(self.bot, "user", None), "id", 0)
        return f"https://discord.com/oauth2/authorize?client_id={cid}&scope=bot+applications.commands&permissions={PERMISSOES_DO_CONVITE_DA_KIZA}"

    def pagina_parceiros(self) -> str:
        return config.MC_SITE_URL.rstrip("/") + "/seja-parceiro/"

    async def convite_vulpus(self, guild: discord.Guild) -> str:
        """Convite geral da VULPUS (config `parceria_convite_vulpus`); se não houver, cria um permanente e guarda."""
        banco = self.bot.banco
        url = await banco.get_config(guild.id, "parceria_convite_vulpus")
        if url:
            return url
        canal = await self._canal_para_convite(guild)
        if canal is None:
            return ""
        try:
            novo = await canal.create_invite(max_age=0, max_uses=0, reason="Kiza: convite geral para parcerias")
        except discord.HTTPException:
            return ""
        await banco.set_config(guild.id, "parceria_convite_vulpus", novo.url)
        return novo.url

    async def _canal_para_convite(self, guild: discord.Guild) -> Optional[Any]:
        eu = guild.me
        pref = [await self._canal_cfg(guild, "parcerias_divulgacao"), guild.rules_channel, guild.system_channel, *guild.text_channels]
        for canal in pref:
            if canal is not None and eu is not None and canal.permissions_for(eu).create_instant_invite:
                return canal
        return None

    async def _requisitos_texto(self, guild_id: int) -> str:
        a = await self.ajustes(guild_id)
        return tp.renderizar(
            "REQUIREMENTS", normal_membros=a["parceria_normal_membros"], normal_dias=a["parceria_normal_dias"],
            mega_membros=a["parceria_mega_membros"], mega_dias=a["parceria_mega_dias"],
        )

    def _embed_parceria(self, p: Any, detalhado: bool = False) -> discord.Embed:
        e = embed(f"Parceria #{p['id']} — {p['nome']}", None)
        e.add_field(name="Modalidade", value=tp.NOME_MODALIDADE[p["modalidade"] if p["status"] in ("ativa", "pausada") else p["modalidade_pedida"]], inline=True)
        e.add_field(name="Status", value=STATUS_ROTULO.get(p["status"], p["status"]), inline=True)
        if p["promocao_pendente"]:
            e.add_field(name="Promoção", value="pedido de Mega Parceria aguardando aprovação", inline=False)
        if p["aprovado_em"]:
            e.add_field(name="Parceira desde", value=regras.data_curta(p["aprovado_em"]), inline=True)
        if detalhado and p["forcada"]:
            e.add_field(name="🔶 Forçada", value=f"pelo dono em {regras.data_curta(p['forcada_em'])}: {truncar(p['forcada_motivo'], 150)}", inline=False)
        if detalhado and p["status"] == "em_analise" and self.requisitos_faltando(p):
            e.add_field(name="Requisitos não atingidos", value=truncar("; ".join(self.requisitos_faltando(p)), 400) + "\nSó o dono pode forçar (/parceria forcar).", inline=False)
        if p["motivo"]:
            e.add_field(name="Motivo", value=truncar(p["motivo"], 200), inline=False)
        if detalhado:
            resumo = json.loads(p["resumo"] or "{}")
            if p["guild_id"]:
                e.add_field(name="Servidor", value=f"`{p['guild_id']}`", inline=True)
            if p["pontuacao"]:
                e.add_field(name="Pontuação", value=f"{p['pontuacao']}%", inline=True)
            if resumo.get("itens"):
                e.add_field(name="Checklist", value=truncar(regras.formatar_checklist(regras.Avaliacao([regras.ItemChecklist(**{k: i[k] for k in ("chave", "rotulo", "ok", "peso", "detalhe")}) for i in resumo["itens"]], p["pontuacao"], resumo.get("vetos", []))), 1000), inline=False)
            if resumo.get("vetos"):
                e.add_field(name="Atenção", value=truncar("\n".join(resumo["vetos"]), 500), inline=False)
            if p["descricao_pendente"]:
                e.add_field(name="Descrição proposta", value=truncar(p["descricao_pendente"], 300), inline=False)
            if p["descricao"]:
                e.add_field(name="Descrição aprovada", value=truncar(p["descricao"], 300), inline=False)
            if p["convite_pendente"]:
                e.add_field(name="Convite proposto", value=p["convite_pendente"], inline=False)
            if p["convite"]:
                e.add_field(name="Convite aprovado", value=p["convite"], inline=False)
        return e

    # ------------------------------------------------------------------ envio de avisos ao lado do parceiro
    async def _canal_do_parceiro(self, p: Any) -> Optional[Any]:
        if not p["guild_id"] or not p["canal_parceiro_id"]:
            return None
        g = self.bot.get_guild(p["guild_id"])
        return g.get_channel(p["canal_parceiro_id"]) if g is not None else None

    async def _avisar_parceiro(self, p: Any, **kw: Any) -> bool:
        canal = await self._canal_do_parceiro(p)
        if canal is None:
            return False
        _msg, erro = await self._enviar(canal, **kw)
        return not erro

    async def _sair_do_servidor(self, guild_id: int, motivo: str) -> None:
        """A Kiza sai de um servidor que NÃO é da casa. A casa nunca é abandonada, mesmo se alguém pedir."""
        if servidores.tipo_do_servidor(guild_id) == servidores.CASA or guild_id in servidores.servidores_da_casa():
            return
        g = self.bot.get_guild(guild_id)
        if g is None:
            return
        try:
            await g.leave()
        except discord.HTTPException:
            log.warning("Não consegui sair do servidor %s (%s)", guild_id, motivo, exc_info=True)

    # ================================================================== fluxo: solicitar e gerar código
    async def _criar_codigo_para(self, nome: str, modalidade: str, user_id: int, responsavel: int, ticket_id: int, guild_id: int) -> tuple[int, str]:
        a = await self.ajustes(guild_id)
        codigo = regras.gerar_codigo()
        pid = await self.bot.banco.parceria_criar(
            nome, modalidade, user_id, responsavel, ticket_id, regras.hash_codigo(codigo), a["parceria_codigo_horas"] * 3600
        )
        return pid, codigo

    @parceria.command(name="solicitar", description="(Equipe) Cria um pedido de parceria e gera o código de vínculo (uso único).")
    @app_commands.describe(nome="Nome do servidor parceiro", modalidade="Parceria ou Mega Parceria", responsavel="Quem responde pelo servidor (opcional)")
    @app_commands.choices(modalidade=[app_commands.Choice(name="Parceria", value="normal"), app_commands.Choice(name="Mega Parceria", value="mega")])
    @exigir_permissao(PERMISSAO)
    async def solicitar(self, interaction: discord.Interaction, nome: app_commands.Range[str, 2, 80], modalidade: str = "normal", responsavel: Optional[discord.Member] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        if await self.bot.banco.parceria_duplicada(nome):
            await responder(interaction, tp.renderizar("PEDIDO_DUPLICADO"))
            return
        ticket_id = 0
        ticket = await self.bot.banco.obter_ticket_por_canal(interaction.channel_id) if interaction.channel_id else None
        if ticket is not None and ticket["categoria"] == "parceria":
            ticket_id = int(ticket["id"])
            if responsavel is None:
                responsavel_id = int(ticket["autor_id"])
            else:
                responsavel_id = responsavel.id
        else:
            responsavel_id = responsavel.id if responsavel else 0
        pid, codigo = await self._criar_codigo_para(nome.strip(), modalidade, interaction.user.id, responsavel_id, ticket_id, guild.id)
        a = await self.ajustes(guild.id)
        await responder(
            interaction,
            f"🦊 Pedido **#{pid}** criado para **{nome}** ({tp.NOME_MODALIDADE[modalidade]}).\n"
            f"Código (uso único, vale por {a['parceria_codigo_horas']} h, só aparece agora): `{codigo}`\n"
            f"Convite da Kiza para o servidor deles: {self.link_kiza()}\n"
            f"O admin do servidor roda `/parceria vincular` com o código.",
        )
        await self._log("🤝 Pedido de parceria criado", f"#{pid} **{nome}** ({modalidade}) por {interaction.user.mention}")

    # ------------------------------------------------------------------ pedido pelo painel público
    async def receber_pedido(self, interaction: discord.Interaction, nome: str, convite: str, membros: str, modalidade: str, declaracao: str) -> None:
        banco = self.bot.banco
        await interaction.response.defer(ephemeral=True)
        nome = nome.strip()
        codigo = regras.extrair_codigo_convite(convite)
        url = regras.url_convite(codigo) if codigo else ""
        guild_conv_id: Optional[int] = None
        if codigo:
            try:
                inv = await self.bot.fetch_invite(codigo)
                guild_conv_id = getattr(getattr(inv, "guild", None), "id", None)
            except discord.HTTPException:
                guild_conv_id = None
        if not url:
            await responder(interaction, "🦊 Não entendi esse convite. Cole o link inteiro, tipo `https://discord.gg/xxxx`.")
            return
        casa = self.guild_casa()
        if guild_conv_id is not None and casa is not None and guild_conv_id == casa.id:
            await responder(interaction, M.SERVIDOR_DA_CASA)
            return
        if await banco.parceria_duplicada(nome, url, guild_conv_id):
            await responder(interaction, tp.renderizar("PEDIDO_DUPLICADO"))
            return
        mod = "mega" if modalidade == "mega" else "normal"
        try:
            n_membros = int("".join(ch for ch in membros if ch.isdigit()) or 0)
        except ValueError:
            n_membros = 0
        resumo = json.dumps({"solicitacao": {"membros_declarados": n_membros, "declaracao": declaracao.strip()[:300]}})
        pid = await banco.parceria_solicitar(nome, mod, interaction.user.id, url, resumo)
        e = self._embed_parceria(await banco.parceria_obter(pid), True)
        e.title = f"Pedido de parceria #{pid} — {nome}"
        e.add_field(name="Quem pediu", value=interaction.user.mention, inline=True)
        e.add_field(name="Membros (declarado)", value=str(n_membros), inline=True)
        e.add_field(name="Convite", value=url, inline=False)
        if declaracao.strip():
            e.add_field(name="Declaração (equipe ativa / vetos)", value=truncar(declaracao.strip(), 300), inline=False)
        e.set_footer(text="Aprovar gera o código de vínculo; a Kiza nunca aprova sozinha.")
        canal = await self.canal_equipe()
        if canal is None:
            await responder(interaction, tp.renderizar("PEDIDO_RECEBIDO"))
            log.warning("Pedido de parceria #%s sem canal da equipe configurado", pid)
            return
        msg, erro = await self._enviar(canal, embed=e, view=ViewAprovacao())
        if msg is not None:
            await banco.parceria_atualizar(pid, aprovacao_canal_id=canal.id, aprovacao_msg_id=msg.id)
        await responder(interaction, tp.renderizar("PEDIDO_RECEBIDO"))

    async def _parceria_da_mensagem(self, interaction: discord.Interaction):
        if interaction.message is None:
            return None
        linha = await self.bot.banco._um("SELECT * FROM parcerias WHERE aprovacao_msg_id = ?", (interaction.message.id,))  # type: ignore[attr-defined]
        return linha

    async def clique_aprovar(self, interaction: discord.Interaction) -> None:
        if not await self._pode_gerenciar(interaction):
            await responder(interaction, "🦊 Só quem gerencia as parcerias pode aprovar.")
            return
        p = await self._parceria_da_mensagem(interaction)
        if p is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        await interaction.response.defer(ephemeral=True)
        ok, texto = await self.aprovar(int(p["id"]), interaction.user.id)
        await responder(interaction, texto)
        if ok:
            await self._marcar_mensagem(interaction.message, int(p["id"]), f"Decidido por {interaction.user.display_name}")

    async def clique_recusar(self, interaction: discord.Interaction) -> None:
        if not await self._pode_gerenciar(interaction):
            await responder(interaction, "🦊 Só quem gerencia as parcerias pode recusar.")
            return
        p = await self._parceria_da_mensagem(interaction)
        if p is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        await interaction.response.send_modal(ModalRecusa(int(p["id"])))

    async def executar_recusa(self, interaction: discord.Interaction, parceria_id: int, motivo: str) -> None:
        if not await self._pode_gerenciar(interaction):
            await responder(interaction, "🦊 Só quem gerencia as parcerias pode recusar.")
            return
        await interaction.response.defer(ephemeral=True)
        ok, texto = await self.recusar(parceria_id, interaction.user.id, motivo)
        await responder(interaction, texto)
        if ok and interaction.message is not None:
            await self._marcar_mensagem(interaction.message, parceria_id, f"Recusado por {interaction.user.display_name}")

    async def _marcar_mensagem(self, msg: Any, parceria_id: int, rodape: str) -> None:
        """Tira os botões da mensagem de aprovação depois da decisão."""
        try:
            p = await self.bot.banco.parceria_obter(parceria_id)
            e = self._embed_parceria(p, True)
            e.set_footer(text=rodape)
            await msg.edit(embed=e, view=None)
        except discord.HTTPException:
            log.warning("Não consegui atualizar a mensagem de aprovação", exc_info=True)

    # ================================================================== aprovar, recusar, pausar, encerrar (núcleo, testável)
    @staticmethod
    def requisitos_faltando(p: Any) -> list[str]:
        """Requisitos DUROS que o servidor não atinge (membros, idade, equipe ativa), segundo o checklist guardado no vínculo."""
        resumo = json.loads(p["resumo"] or "{}")
        return [f"{i['rotulo']} ({i['detalhe']})" if i.get("detalhe") else i["rotulo"] for i in resumo.get("itens", []) if i["chave"] in ("membros", "idade", "equipe") and not i["ok"]]

    async def aprovar(self, parceria_id: int, por_id: int, forcar: bool = False, ignorar_teto: bool = False, motivo_forca: str = "") -> tuple[bool, str]:
        """A decisão é SEMPRE de uma pessoa (quem chama já foi checado). Cobre: pedido solicitado (gera código), em análise e promoção.
        `forcar` (só o dono, via /parceria forcar) pula os requisitos de tamanho; vetos, vínculo, duplicidade, canal e convite continuam valendo."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None:
            return False, M.SEM_PARCERIA if p is None else M.SEM_CASA
        a = await self.ajustes(casa.id)
        if p["status"] == "solicitada":
            codigo = regras.gerar_codigo()
            if not await banco.parceria_liberar_solicitacao(parceria_id, regras.hash_codigo(codigo), por_id, a["parceria_codigo_horas"] * 3600):
                return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
            await self._log("🤝 Pedido de parceria liberado", f"#{parceria_id} **{p['nome']}**")
            enviado = False
            if p["responsavel_id"]:
                try:
                    user = self.bot.get_user(p["responsavel_id"]) or await self.bot.fetch_user(p["responsavel_id"])
                    await user.send(
                        f"🦊 O pedido de parceria **{p['nome']}** foi aceito para a próxima etapa!\n"
                        f"1) Convide a Kiza: {self.link_kiza()}\n2) Quem tem **Gerenciar Servidor** roda `/parceria vincular` com o código `{codigo}` "
                        f"(uso único, vale por {a['parceria_codigo_horas']} h)."
                    )
                    enviado = True
                except (discord.HTTPException, AttributeError):
                    enviado = False
            extra = "Mandei o código por mensagem privada para quem pediu." if enviado else "Não consegui mandar mensagem privada: passe o código para a pessoa."
            return True, f"🦊 Código gerado: `{codigo}` (só aparece agora). {extra}\nConvite da Kiza: {self.link_kiza()}"

        promocao = p["status"] == "ativa" and p["promocao_pendente"]
        if p["status"] != "em_analise" and not promocao:
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        modalidade = p["modalidade_pedida"]
        faltam = self.requisitos_faltando(p)
        if faltam and not forcar:
            return False, M.REQUISITOS.format(lista="; ".join(faltam))
        if forcar and json.loads(p["resumo"] or "{}").get("vetos"):
            return False, M.VETOS_FORCAR
        if modalidade == "mega" and not (forcar and ignorar_teto):
            ocupadas = await banco.parcerias_mega_ativas()
            if ocupadas >= a["parceria_mega_max"]:
                return False, M.MEGA_CHEIA.format(n=ocupadas) + (" (o dono pode ultrapassar com `ignorar_teto`)" if not forcar else "")
        parceiro = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
        if parceiro is None and (modalidade == "mega" or p["kiza_presente"] or forcar):
            return False, M.KIZA_FORA  # na Parceria normal pedida pelo portal a Kiza pode nem ter entrado: nesse caso segue sem ela
        if forcar and parceiro is not None:  # o que o forçar NÃO pula: canal válido com permissão da Kiza e convite válido
            canal = await self._canal_do_parceiro(p)
            if canal is None or self.faltas_no_canal(parceiro, canal):
                return False, M.CANAL_INVALIDO
            _u, valido, _perm, outro = await self._checar_convite(p["convite_pendente"] or p["convite"], parceiro.id)
            if not valido or outro:
                return False, M.CONVITE_INVALIDO_FORCAR
        quando = agora()
        campos = dict(
            modalidade=modalidade, modalidade_pedida=modalidade, aprovado_em=p["aprovado_em"] or quando, aprovado_por=por_id,
            promocao_pendente=0, revisao_proxima=quando + a["parceria_revisao_dias"] * 86400, revisado_em=quando,
            descricao=p["descricao_pendente"] or p["descricao"], descricao_pendente="", convite=p["convite_pendente"] or p["convite"], convite_pendente="",
            icone=(str(parceiro.icon.url) if parceiro is not None and parceiro.icon else p["icone"]), motivo="",
        )
        if forcar:
            campos.update(forcada=1, forcada_por=por_id, forcada_em=quando, forcada_motivo=motivo_forca[:200])
        if promocao:
            ok = await banco.parceria_mudar_status(parceria_id, ("ativa",), "ativa", onde="promocao_pendente = 1", **campos)
        else:
            ok = await banco.parceria_mudar_status(parceria_id, ("em_analise",), "ativa", **campos)
        if not ok:
            return False, M.STATUS_ERRADO.format(status="já decidido")
        p = await self.aplicar_cartao(await banco.parceria_obter(parceria_id))
        if modalidade == "mega":
            await self._ativar_mega(casa, parceiro, p, a)
            p = await banco.parceria_obter(parceria_id)
        if parceiro is not None:
            await self._mensagens_de_aprovacao(casa, parceiro, p)
        await self._marcar_parceiro(p, True)
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, f"A equipe aprovou: {tp.NOME_MODALIDADE[modalidade]}. Seu cartão já está no canal de parcerias.")
        await self.publicar_post(parceria_id)
        await banco.prospeccao_avancar(parceria_id, ("contatado", "interessado", "em_analise"), "fechado")
        await self.atualizar_mural()
        await self._log("🤝 Parceria aprovada", f"#{parceria_id} **{p['nome']}** ({modalidade}) por <@{por_id}>")
        if modalidade == "normal" and not p["kiza_presente"] and parceiro is not None:
            await self._sair_do_servidor(parceiro.id, "parceria normal sem Kiza presente")
        elif not promocao:
            await self.dm_parceria_ativa(await banco.parceria_obter(parceria_id))  # uma DM, só para quem pediu; falhou: vai para o histórico do portal
        return True, f"🦊 Parceria #{parceria_id} aprovada ({tp.NOME_MODALIDADE[modalidade]})."

    async def _cargo_parceiro(self, casa: discord.Guild, criar: bool = True) -> Optional[discord.Role]:
        """O cargo "Parceiro" da casa: o do /setup (`cargo_parceiro`) ou, se não houver, criado na primeira vez (sem permissões, laranja)."""
        rid = await self.bot.banco.get_config_int(casa.id, "cargo_parceiro")
        cargo = casa.get_role(rid) if rid else None
        if cargo is None and criar:
            cargo = await casa.create_role(name="🤝 Parceiro", colour=discord.Colour(0xE5731C), hoist=True, mentionable=False, reason="Kiza: cargo de parceiro")
            await self.bot.banco.set_config(casa.id, "cargo_parceiro", str(cargo.id))
        return cargo

    async def _marcar_parceiro(self, p: Any, pôr: bool) -> None:
        """Dá o cargo a quem responde pela parceria (se estiver na VULPUS) ou tira quando não resta nenhuma parceria viva dele. Nunca derruba o fluxo."""
        casa = self.guild_casa()
        uid = int(p["responsavel_id"] or 0)
        if casa is None or not uid:
            return
        try:
            membro = casa.get_member(uid)
            if membro is None:
                return
            if not pôr:
                if any(int(o["responsavel_id"] or 0) == uid for o in await self.bot.banco.parcerias_ativas() if o["id"] != p["id"]):
                    return  # ainda tem outra parceria ativa
            cargo = await self._cargo_parceiro(casa, criar=pôr)
            if cargo is None:
                return
            if pôr and cargo not in membro.roles:
                await membro.add_roles(cargo, reason="Parceria aprovada")
            elif not pôr and cargo in membro.roles:
                await membro.remove_roles(cargo, reason="Parceria encerrada")
        except Exception:  # discord.HTTPException ou qualquer outra: o cargo é um extra, nunca derruba a aprovação
            log.warning("Não consegui ajustar o cargo de parceiro de %s", uid, exc_info=True)
            await self._log("🤝 Cargo de parceiro", f"Não consegui {'dar' if pôr else 'tirar'} o cargo de <@{uid}> (confira Gerenciar Cargos e a posição do cargo da Kiza).")

    async def _mensagens_de_aprovacao(self, casa: discord.Guild, parceiro: discord.Guild, p: Any) -> None:
        canal = await self._canal_do_parceiro(p)
        if canal is None:
            return
        campos = dict(servidor=p["nome"], modalidade=tp.NOME_MODALIDADE[p["modalidade"]], aprovado_em=regras.data_curta(p["aprovado_em"]))
        _vid, aprovada = tp.texto("PARTNERSHIP_APPROVED", rng=self.rng, **campos)
        if p["modalidade"] == "mega":
            _v, extra = tp.texto("MEGA_PARTNERSHIP", rng=self.rng, **campos)
            await self._enviar(canal, embed=embed("Mega Parceria", f"{aprovada}\n\n{extra}"))
        else:
            convite = await self.convite_vulpus(casa)
            _v, apresentacao = tp.texto("NORMAL_PARTNERSHIP", rng=self.rng, convite=convite, site=config.MC_SITE_URL, **campos)
            await self._enviar(canal, embed=embed("Parceria", aprovada))
            await self._enviar(canal, content=apresentacao)

    async def _ativar_mega(self, casa: discord.Guild, parceiro: discord.Guild, p: Any, a: dict[str, int]) -> None:
        """Convite próprio rastreado + os dois destinos agendados (um logo depois do outro, nunca juntos)."""
        banco = self.bot.banco
        codigo = p["convite_vulpus_codigo"]
        if not codigo:
            canal = await self._canal_para_convite(casa)
            if canal is not None:
                try:
                    convite = await canal.create_invite(max_age=0, max_uses=0, unique=True, reason=f"Kiza: convite rastreado da parceria #{p['id']}")
                    codigo = convite.code
                    await banco.parceria_atualizar(p["id"], convite_vulpus_codigo=codigo)
                    conv = self.bot.get_cog("Convites")
                    if conv is not None:
                        conv._usos.setdefault(casa.id, {})[codigo] = 0  # type: ignore[attr-defined]
                except discord.HTTPException:
                    log.warning("Não consegui criar o convite rastreado da parceria %s", p["id"], exc_info=True)
        quando = agora()
        a1 = regras.sortear_proximo(quando, a["parceria_intervalo_min_h"], a["parceria_intervalo_max_h"], a["parceria_hora_ini"], a["parceria_hora_fim"], self.rng)
        a2 = regras.ajustar_janela(a1 + a["parceria_intervalo_min_h"] * 1800, a["parceria_hora_ini"], a["parceria_hora_fim"], self.rng)
        canal_vulpus = await self._canal_cfg(casa, "parcerias_divulgacao")
        await banco.destino_salvar(p["id"], "vulpus_no_parceiro", parceiro.id, p["canal_parceiro_id"], a1)
        await banco.destino_salvar(p["id"], "parceiro_na_vulpus", casa.id, p["canal_vulpus_id"] or (canal_vulpus.id if canal_vulpus else 0), a2)

    async def recusar(self, parceria_id: int, por_id: int, motivo: str = "") -> tuple[bool, str]:
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None:
            return False, M.SEM_PARCERIA
        motivo = motivo.strip()[:200]
        if p["status"] == "ativa" and p["promocao_pendente"]:
            await banco.parceria_atualizar(parceria_id, promocao_pendente=0, modalidade_pedida=p["modalidade"])
            return True, "🦊 Promoção recusada; a parceria continua como está."
        if not await banco.parceria_mudar_status(parceria_id, ("solicitada", "aguardando_vinculo", "em_analise"), "recusada", motivo=motivo, encerrado_em=agora()):
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        _v, texto = tp.texto("PARTNERSHIP_REJECTED", rng=self.rng, servidor=p["nome"], motivo=tp.motivo_texto(motivo))
        avisou = await self._avisar_parceiro(p, embed=embed("Parceria", texto))
        if not avisou and p["responsavel_id"]:
            try:
                user = self.bot.get_user(p["responsavel_id"]) or await self.bot.fetch_user(p["responsavel_id"])
                await user.send(texto)
            except (discord.HTTPException, AttributeError):
                pass
        await banco.prospeccao_avancar(parceria_id, ("contatado", "interessado", "em_analise"), "descartado")
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, "A equipe recusou o pedido." + (f" Motivo: {motivo}" if motivo else ""))
            await self._sair_do_servidor(p["guild_id"], "parceria recusada")
        await self._log("🤝 Parceria recusada", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
        return True, f"🦊 Parceria #{parceria_id} recusada."

    async def pausar(self, parceria_id: int, por_id: int, motivo: str = "") -> tuple[bool, str]:
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None:
            return False, M.SEM_PARCERIA
        if not await banco.parceria_mudar_status(parceria_id, ("ativa",), "pausada", motivo=motivo.strip()[:200]):
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        _v, texto = tp.texto("PARTNERSHIP_PAUSED", rng=self.rng, servidor=p["nome"], motivo=tp.motivo_texto(motivo))
        await self._avisar_parceiro(p, embed=embed("Parceria", texto))
        await self.remover_post(p)  # pausada não fica anunciada no canal de parcerias
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, "A parceria foi pausada." + (f" Motivo: {motivo.strip()[:150]}" if motivo.strip() else ""))
        await self.atualizar_mural()
        await self._log("🤝 Parceria pausada", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
        return True, f"🦊 Parceria #{parceria_id} pausada."

    async def reativar(self, parceria_id: int, por_id: int) -> tuple[bool, str]:
        """Volta ao normal: confere os canais de novo, retoma só os destinos que estavam pausados e reagenda tudo a partir de agora."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None:
            return False, M.SEM_PARCERIA if p is None else M.SEM_CASA
        if p["status"] != "pausada":
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        problemas = []
        if p["modalidade"] == "mega":
            for d in await banco.destinos_da_parceria(parceria_id):
                canal, motivo = await self._resolver_canal(d, p)
                if canal is None:
                    problemas.append(f"{regras.ROTULO_DIRECAO[d['direcao']]}: {motivo}")
        elif p["guild_id"] and self.bot.get_guild(p["guild_id"]) is None and p["kiza_presente"]:
            problemas.append("a Kiza não está mais no servidor do parceiro")
        if problemas:
            return False, "🦊 Ainda não dá para reativar:\n- " + "\n- ".join(problemas)
        if not await banco.parceria_mudar_status(parceria_id, ("pausada",), "ativa", motivo=""):
            return False, M.STATUS_ERRADO.format(status="já reativada")
        a = await self.ajustes(casa.id)
        for i, d in enumerate(await banco.destinos_da_parceria(parceria_id)):
            quando = regras.sortear_proximo(agora(), a["parceria_intervalo_min_h"], a["parceria_intervalo_max_h"], a["parceria_hora_ini"], a["parceria_hora_fim"], self.rng)
            await banco.destino_retomar(d["id"], quando)
        _v, texto = tp.texto("PARTNERSHIP_RESUMED", rng=self.rng, servidor=p["nome"])
        await self._avisar_parceiro(p, embed=embed("Parceria", texto))
        await self.publicar_post(parceria_id)  # volta ao canal de parcerias
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, "A parceria foi reativada.")
        await self.atualizar_mural()
        await self._log("🤝 Parceria reativada", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
        return True, f"🦊 Parceria #{parceria_id} reativada."

    async def encerrar(self, parceria_id: int, por_id: int, motivo: str = "") -> tuple[bool, str]:
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None:
            return False, M.SEM_PARCERIA
        if not await banco.parceria_mudar_status(parceria_id, ("ativa", "pausada", "em_analise"), "encerrada", motivo=motivo.strip()[:200], encerrado_em=agora()):
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        await banco.destinos_apagar(parceria_id)
        await self.remover_post(p)
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, "A parceria foi encerrada." + (f" Motivo: {motivo.strip()[:150]}" if motivo.strip() else ""))
        await self._marcar_parceiro(p, False)
        _v, texto = tp.texto("PARTNERSHIP_REMOVED", rng=self.rng, servidor=p["nome"], motivo=tp.motivo_texto(motivo))
        await self._avisar_parceiro(p, embed=embed("Parceria", texto))
        if p["guild_id"]:
            await self._sair_do_servidor(p["guild_id"], "parceria encerrada")
        await self.atualizar_mural()
        await self._log("🤝 Parceria encerrada", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
        return True, f"🦊 Parceria #{parceria_id} encerrada."

    async def mudar_modalidade(self, parceria_id: int, nova: str, por_id: int) -> tuple[bool, str]:
        """Normal -> Mega só PEDE a promoção (passa pela mesma aprovação humana). Mega -> Normal vale na hora (é uma pessoa que decide)."""
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None:
            return False, M.SEM_PARCERIA if p is None else M.SEM_CASA
        if p["status"] != "ativa":
            return False, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"]))
        if nova == p["modalidade"]:
            return False, "🦊 Ela já está nessa modalidade."
        if nova == "normal":
            await banco.parceria_atualizar(parceria_id, modalidade="normal", modalidade_pedida="normal", convite_vulpus_codigo="", promocao_pendente=0)
            await banco.destinos_apagar(parceria_id)
            await self.atualizar_mural()
            await self._log("🤝 Parceria virou normal", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
            return True, f"🦊 Parceria #{parceria_id} agora é Parceria normal (sem divulgação recorrente e fora do site)."
        a = await self.ajustes(casa.id)
        parceiro = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
        if parceiro is None:
            return False, M.KIZA_FORA
        dados = await self._ler_dados(parceiro, self._canal_do_parceiro_sync(parceiro, p), p["convite"], True, True, True)
        av = regras.avaliar_requisitos(regras.Requisitos.de_ajustes("mega", a), dados)
        resumo = json.dumps(av.como_dict())
        await banco.parceria_atualizar(parceria_id, modalidade_pedida="mega", promocao_pendente=1, pontuacao=av.pontuacao, resumo=resumo, motivo="")
        canal = await self.canal_equipe(casa)
        if canal is not None:
            p = await banco.parceria_obter(parceria_id)
            e = self._embed_parceria(p, True)
            e.title = f"Promoção para Mega Parceria #{parceria_id} — {p['nome']}"
            msg, _erro = await self._enviar(canal, embed=e, view=ViewAprovacao())
            if msg is not None:
                await banco.parceria_atualizar(parceria_id, aprovacao_canal_id=canal.id, aprovacao_msg_id=msg.id)
        return True, f"🦊 Pedido de promoção enviado para aprovação (pontuação {av.pontuacao}%)."

    @staticmethod
    def _canal_do_parceiro_sync(guild: discord.Guild, p: Any) -> Optional[Any]:
        return guild.get_channel(p["canal_parceiro_id"]) if p["canal_parceiro_id"] else None

    # ================================================================== leitura de dados reais do Discord
    async def _checar_convite(self, texto: str, guild_id: int) -> tuple[str, bool, bool, bool]:
        """(url, valido, permanente, de_outro_servidor). Vazio/ilegível = inválido; falha de rede conta como inválido (a equipe vê)."""
        codigo = regras.extrair_codigo_convite(texto)
        if not codigo:
            return "", False, False, False
        url = regras.url_convite(codigo)
        try:
            inv = await self.bot.fetch_invite(codigo)
        except discord.NotFound:
            return url, False, False, False
        except discord.HTTPException:
            return url, False, False, False
        gid = getattr(getattr(inv, "guild", None), "id", None)
        if gid is not None and gid != guild_id:
            return url, True, False, True
        permanente = getattr(inv, "expires_at", None) is None and not getattr(inv, "temporary", False)
        return url, True, permanente, False

    async def _ler_dados(self, guild: discord.Guild, canal: Any, convite: str, idioma: bool, sem_vetos: bool, equipe: bool) -> regras.DadosServidor:
        url, valido, permanente, outro = await self._checar_convite(convite, guild.id) if convite else ("", False, False, False)
        criado = guild.created_at if guild.created_at.tzinfo else guild.created_at.replace(tzinfo=timezone.utc)
        return regras.DadosServidor(
            membros=int(guild.member_count or 0), idade_dias=max(0, (_agora_utc() - criado).days), verificacao=int(getattr(guild.verification_level, "value", guild.verification_level) or 0),
            convite_valido=valido and not outro, convite_permanente=permanente and not outro,
            permissoes_faltando=self.faltas_no_canal(guild, canal) if canal is not None else ["canal"],
            idioma_ptbr=idioma, sem_vetos=sem_vetos, equipe_ativa=equipe,
        )

    # ================================================================== comandos do PARCEIRO
    def _registrar_tentativa_errada(self, user_id: int) -> bool:
        """True se ainda pode tentar. Conta só as ERRADAS."""
        n, janela = TENTATIVAS_CODIGO
        agora_m = time.monotonic()
        marcas = [t for t in self._tentativas.get(user_id, []) if agora_m - t < janela]
        self._tentativas[user_id] = marcas
        return len(marcas) < n

    @parceria.command(name="vincular", description="(Admin do servidor parceiro) Vincula este servidor com o código que a equipe da VULPUS enviou.")
    @app_commands.describe(
        codigo="O código de uso único (VULP-XXXX-XXXX)", canal="Canal onde a Kiza pode falar", convite="Convite PERMANENTE deste servidor",
        idioma_ptbr="Confirmo: o servidor é em português (Brasil)", sem_vetos="Confirmo: sem conteúdo adulto, golpe, ódio ou raid",
        equipe_ativa="Confirmo: a equipe do servidor está ativa", descricao="Descrição curta do servidor (até 300 caracteres)",
        manter_kiza="Parceria normal: a Kiza fica no servidor depois da aprovação?",
    )
    async def vincular(
        self, interaction: discord.Interaction, codigo: str, canal: discord.TextChannel, convite: str, idioma_ptbr: bool, sem_vetos: bool,
        equipe_ativa: bool, descricao: Optional[str] = None, manter_kiza: bool = True,
    ) -> None:
        guild, membro = interaction.guild, interaction.user
        assert guild is not None
        if getattr(membro, 'guild', None) is None or not self._eh_admin_parceiro(membro):
            await responder(interaction, M.SO_ADMIN)
            return
        if servidores.servidor_permitido(guild.id) and servidores.carregado():
            await responder(interaction, M.SERVIDOR_DA_CASA)
            return
        await interaction.response.defer(ephemeral=True)
        banco = self.bot.banco
        if not self._registrar_tentativa_errada(membro.id):
            await responder(interaction, M.MUITAS_TENTATIVAS)
            return
        estado, linha = await banco.parceria_codigo_buscar(regras.hash_codigo(codigo))
        if estado != "ok":
            if estado == "invalido":
                self._tentativas.setdefault(membro.id, []).append(time.monotonic())
            await responder(interaction, {"invalido": M.CODIGO_INVALIDO, "usado": M.CODIGO_USADO, "expirado": M.CODIGO_EXPIRADO}[estado])
            return
        p = await banco.parceria_obter(int(linha["parceria_id"]))
        if p is None or p["status"] != "aguardando_vinculo":
            await responder(interaction, M.CODIGO_USADO)
            return
        casa = self.guild_casa()
        if casa is not None and guild.id == casa.id:
            await responder(interaction, M.SERVIDOR_DA_CASA)
            return
        if await banco.parceria_viva_do_servidor(guild.id) is not None:
            await responder(interaction, M.DUPLICADO)
            return
        url, valido, permanente, outro = await self._checar_convite(convite, guild.id)
        if outro:
            await responder(interaction, M.CONVITE_OUTRO)
            return
        modalidade = p["modalidade_pedida"]
        a = await self.ajustes(casa.id if casa else guild.id)
        dados = await self._ler_dados(guild, canal, convite, idioma_ptbr, sem_vetos, equipe_ativa)
        av = regras.avaliar_requisitos(regras.Requisitos.de_ajustes(modalidade, a), dados)
        kiza = 1 if modalidade == "mega" else int(manter_kiza)
        resumo = {**av.como_dict(), "declarado": {"idioma_ptbr": idioma_ptbr, "sem_vetos": sem_vetos, "equipe_ativa": equipe_ativa}, "membros": dados.membros, "idade_dias": dados.idade_dias}
        r = await banco.parceria_vincular(
            int(linha["id"]), p["id"], membro.id,
            dict(
                guild_id=guild.id, nome=guild.name[:80], icone=str(guild.icon.url) if guild.icon else "", canal_parceiro_id=canal.id,
                convite_pendente=url if valido else "", descricao_pendente=regras.limpar_texto_publico(descricao or "", MAX_DESCRICAO),
                pontuacao=av.pontuacao, resumo=json.dumps(resumo), membros_base=dados.membros, kiza_presente=kiza,
                responsavel_id=membro.id,
            ),
        )
        if r != "ok":
            await responder(interaction, M.DUPLICADO if r == "duplicado" else M.CODIGO_USADO)
            return
        await banco.servidor_definir(guild.id, servidores.PARCEIRO, guild.name, "vinculo")
        servidores.definir(guild.id, servidores.PARCEIRO)
        await banco.prospeccao_avancar(p["id"], ("contatado", "interessado"), "em_analise")
        p = await banco.parceria_obter(p["id"])
        # pedido para a equipe (canal privado) com o resumo, a pontuação e os botões
        e = self._embed_parceria(p, True)
        e.title = f"Parceria #{p['id']} para aprovar — {p['nome']}"
        e.add_field(name="Quem vinculou", value=f"{membro.mention} ({membro})", inline=False)
        e.add_field(name="Membros", value=str(dados.membros), inline=True)
        e.add_field(name="Idade", value=f"{dados.idade_dias} dias", inline=True)
        e.set_footer(text="A decisão é de uma pessoa da equipe; a pontuação só ajuda.")
        canal_eq = await self.canal_equipe(casa)
        if canal_eq is not None:
            msg, _erro = await self._enviar(canal_eq, embed=e, view=ViewAprovacao())
            if msg is not None:
                await banco.parceria_atualizar(p["id"], aprovacao_canal_id=canal_eq.id, aprovacao_msg_id=msg.id)
        else:
            log.warning("Parceria #%s em análise sem canal da equipe configurado", p["id"])
        _v, boas = tp.texto("WELCOME", rng=self.rng, horas=a["parceria_pendente_horas"])
        _v2, pendente = tp.texto("PARTNERSHIP_PENDING", rng=self.rng, servidor=guild.name, pontuacao=av.pontuacao)
        _msg, erro = await self._enviar(canal, embed=embed("Kiza, da VULPUS", f"{boas}\n\n{pendente}"))
        extra = "" if not erro else f"\n⚠️ Não consegui escrever em {canal.mention}. Confira minhas permissões nesse canal."
        await responder(interaction, f"🦊 {pendente}\n\n{regras.formatar_checklist(av)}{extra}")
        await self._log("🤝 Servidor vinculado", f"#{p['id']} **{guild.name}** ({modalidade}), pontuação {av.pontuacao}%")

    async def _parceria_do_parceiro(self, interaction: discord.Interaction):
        guild = interaction.guild
        assert guild is not None
        if getattr(interaction.user, 'guild', None) is None or not self._eh_admin_parceiro(interaction.user):
            await responder(interaction, M.SO_ADMIN)
            return None
        p = await self.bot.banco.parceria_do_servidor(guild.id)
        if p is None:
            await responder(interaction, M.SEM_PARCERIA_AQUI)
        return p

    @parceria.command(name="canal", description="Define o canal onde a Kiza divulga (parceiro: neste servidor; equipe: informe a parceria).")
    @app_commands.describe(canal="O canal", parceria_id="(Equipe da VULPUS) número da parceria, para trocar o canal dela na VULPUS")
    async def canal(self, interaction: discord.Interaction, canal: discord.TextChannel, parceria_id: Optional[int] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        banco = self.bot.banco
        if servidores.servidor_permitido(guild.id):  # lado da VULPUS
            if not await self._pode_gerenciar(interaction):
                await responder(interaction, "🦊 Só quem gerencia as parcerias pode mudar isso.")
                return
            p = await banco.parceria_obter(parceria_id) if parceria_id else None
            if p is None:
                await responder(interaction, M.SEM_PARCERIA)
                return
            faltas = self.faltas_no_canal(guild, canal)
            if faltas:
                await responder(interaction, M.CANAL_INVALIDO)
                return
            await banco.parceria_atualizar(p["id"], canal_vulpus_id=canal.id)
            d = await banco.destino_obter(p["id"], "parceiro_na_vulpus")
            if d is not None:
                await banco.destino_definir_canal(d["id"], canal.id)
            await responder(interaction, f"🦊 Canal da parceria #{p['id']} na VULPUS: {canal.mention}. Se o destino estava pausado, use `/parceria reativar`.")
            return
        p = await self._parceria_do_parceiro(interaction)
        if p is None:
            return
        if self.faltas_no_canal(guild, canal):
            await responder(interaction, M.CANAL_INVALIDO)
            return
        await banco.parceria_atualizar(p["id"], canal_parceiro_id=canal.id)
        d = await banco.destino_obter(p["id"], "vulpus_no_parceiro")
        retomou = False
        if d is not None:
            await banco.destino_definir_canal(d["id"], canal.id)
            if d["pausado"] and p["status"] == "ativa":
                casa = self.guild_casa()
                a = await self.ajustes(casa.id) if casa else {k: v[0] for k, v in config.AJUSTES.items() if k.startswith("parceria_")}
                await banco.destino_retomar(d["id"], regras.sortear_proximo(agora(), a["parceria_intervalo_min_h"], a["parceria_intervalo_max_h"], a["parceria_hora_ini"], a["parceria_hora_fim"], self.rng))
                retomou = True
        await responder(interaction, f"🦊 Canal da parceria: {canal.mention}." + (" Voltei a divulgar por lá." if retomou else ""))
        if retomou:
            await self._avisar_equipe(f"O parceiro **{p['nome']}** (#{p['id']}) corrigiu o canal e a divulgação voltou.")

    @parceria.command(name="editar", description="(Admin do servidor parceiro) Muda a descrição ou o convite. Fica pendente até a equipe aprovar.")
    @app_commands.describe(descricao="Descrição curta (até 300 caracteres)", convite="Novo convite permanente deste servidor")
    async def editar(self, interaction: discord.Interaction, descricao: Optional[app_commands.Range[str, 1, 300]] = None, convite: Optional[str] = None) -> None:
        p = await self._parceria_do_parceiro(interaction)
        if p is None:
            return
        guild = interaction.guild
        assert guild is not None
        if p["status"] not in ("em_analise", "ativa", "pausada"):
            await responder(interaction, M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"])))
            return
        await interaction.response.defer(ephemeral=True)
        campos: dict[str, Any] = {}
        if descricao:
            campos["descricao_pendente"] = regras.limpar_texto_publico(descricao, MAX_DESCRICAO)
        if convite:
            url, valido, permanente, outro = await self._checar_convite(convite, guild.id)
            if outro:
                await responder(interaction, M.CONVITE_OUTRO)
                return
            if not valido or not permanente:
                await responder(interaction, "🦊 Esse convite não está válido ou não é permanente. Crie um convite sem validade e tente de novo.")
                return
            campos["convite_pendente"] = url
        campos["icone"] = str(guild.icon.url) if guild.icon else ""  # o ícone sempre vem do próprio servidor
        await self.bot.banco.parceria_atualizar(p["id"], **campos)
        if not (descricao or convite):
            await responder(interaction, "🦊 Ícone atualizado. Para mudar a descrição ou o convite, informe os campos.")
            return
        if p["status"] != "em_analise":
            novo = await self.bot.banco.parceria_obter(p["id"])
            e = self._embed_parceria(novo, True)
            e.title = f"Edição pedida — parceria #{p['id']} — {p['nome']}"
            canal = await self.canal_equipe()
            if canal is not None:
                msg, _erro = await self._enviar(canal, embed=e, view=ViewEdicao())
                if msg is not None:
                    await self.bot.banco.estado_set(f"edicao_msg:{msg.id}", str(p["id"]))
        await responder(interaction, "🦊 Pedido de mudança enviado. Enquanto a equipe não aprovar, continua valendo o texto e o convite anteriores.")

    async def clique_edicao(self, interaction: discord.Interaction, aprovar: bool) -> None:
        if not await self._pode_gerenciar(interaction):
            await responder(interaction, "🦊 Só quem gerencia as parcerias pode decidir isso.")
            return
        if interaction.message is None:
            return
        banco = self.bot.banco
        pid = await banco.estado_get(f"edicao_msg:{interaction.message.id}")
        p = await banco.parceria_obter(int(pid)) if pid else None
        if p is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        await interaction.response.defer(ephemeral=True)
        ok, texto = await self.decidir_edicao(p["id"], aprovar, interaction.user.id)
        await responder(interaction, texto)
        if ok:
            try:
                await interaction.message.edit(view=None)
            except discord.HTTPException:
                pass

    async def decidir_edicao(self, parceria_id: int, aprovar: bool, por_id: int) -> tuple[bool, str]:
        banco = self.bot.banco
        p = await banco.parceria_obter(parceria_id)
        if p is None:
            return False, M.SEM_PARCERIA
        if not (p["descricao_pendente"] or p["convite_pendente"] or _json_cartao(p)):
            return False, "🦊 Não há edição pendente (alguém já decidiu)."
        if aprovar:
            await banco.parceria_atualizar(
                parceria_id, descricao=p["descricao_pendente"] or p["descricao"], convite=p["convite_pendente"] or p["convite"],
                descricao_pendente="", convite_pendente="",
            )
            novo = await self.aplicar_cartao(await banco.parceria_obter(parceria_id))
            if novo["status"] == "ativa":
                await self.publicar_post(parceria_id)  # edita o post no lugar; renovar é outro botão
            if p["guild_id"]:
                await banco.phist_add(int(p["guild_id"]), parceria_id, "A equipe aprovou a sua edição.")
            await self.atualizar_mural()
            await self._log("🤝 Edição de parceiro aprovada", f"#{parceria_id} **{p['nome']}** por <@{por_id}>")
            return True, "🦊 Edição aprovada e publicada."
        await banco.parceria_atualizar(parceria_id, descricao_pendente="", convite_pendente="", cartao_pendente="{}")
        if p["guild_id"]:
            await banco.phist_add(int(p["guild_id"]), parceria_id, "A equipe não aprovou a edição. Continua valendo o que estava antes.")
        await self._avisar_parceiro(p, embed=embed("Parceria", "A equipe da VULPUS não aprovou a mudança pedida. Continua valendo o que estava antes."))
        return True, "🦊 Edição recusada."

    @parceria.command(name="status", description="(Admin do servidor parceiro) Mostra como está a parceria deste servidor.")
    async def status(self, interaction: discord.Interaction) -> None:
        p = await self._parceria_do_parceiro(interaction)
        if p is None:
            return
        e = embed(f"Parceria — {p['nome']}", None)
        mod = p["modalidade"] if p["status"] in ("ativa", "pausada") else p["modalidade_pedida"]
        e.add_field(name="Modalidade", value=tp.NOME_MODALIDADE[mod])
        e.add_field(name="Status", value=STATUS_ROTULO.get(p["status"], p["status"]))
        if p["aprovado_em"]:
            e.add_field(name="Desde", value=regras.data_curta(p["aprovado_em"]))
        if p["descricao_pendente"] or p["convite_pendente"]:
            e.add_field(name="Mudança pendente", value="aguardando a equipe da VULPUS", inline=False)
        if p["motivo"] and p["status"] == "pausada":
            e.add_field(name="Motivo da pausa", value=truncar(p["motivo"], 200), inline=False)
        d = await self.bot.banco.destino_obter(p["id"], "vulpus_no_parceiro")
        if d is not None and d["pausado"]:
            e.add_field(name="Divulgação aqui", value="pausada: confira o canal com `/parceria canal`", inline=False)
        await responder(interaction, embed=e)

    @parceria.command(name="pausar-kiza", description="(Admin do servidor parceiro) A Kiza para de divulgar neste servidor até você pedir de novo.")
    async def pausar_kiza(self, interaction: discord.Interaction) -> None:
        p = await self._parceria_do_parceiro(interaction)
        if p is None:
            return
        banco = self.bot.banco
        d = await banco.destino_obter(p["id"], "vulpus_no_parceiro")
        if d is None:
            await responder(interaction, "🦊 Aqui eu não faço divulgação recorrente (parceria normal), então não tem o que pausar.")
            return
        if await banco.destino_pausar(d["id"], "pedido do parceiro", "pausado pelo parceiro"):
            await self._avisar_equipe(f"O parceiro **{p['nome']}** (#{p['id']}) pausou a divulgação da Kiza no servidor dele.")
        await responder(interaction, "🦊 Pausei a divulgação neste servidor. Para voltar, use `/parceria canal` escolhendo o canal.")

    @parceria.command(name="sair", description="(Admin do servidor parceiro) Encerra a parceria e a Kiza sai do servidor.")
    async def sair(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        if getattr(interaction.user, 'guild', None) is None or not self._eh_admin_parceiro(interaction.user):
            await responder(interaction, M.SO_ADMIN)
            return
        banco = self.bot.banco
        p = await banco.parceria_do_servidor(guild.id)
        await responder(interaction, "🦊 Tudo bem. Parceria encerrada; estou saindo. Obrigada!")
        if p is not None and p["status"] in ("ativa", "pausada", "em_analise", "aguardando_vinculo", "solicitada"):
            await banco.parceria_mudar_status(p["id"], ("ativa", "pausada", "em_analise", "aguardando_vinculo", "solicitada"), "encerrada", motivo="pedido do parceiro", encerrado_em=agora())
            await banco.destinos_apagar(p["id"])
            await self._avisar_equipe(f"O parceiro **{p['nome']}** (#{p['id']}) encerrou a parceria e a Kiza saiu do servidor.")
            await self.atualizar_mural()
            await self._log("🤝 Parceria encerrada pelo parceiro", f"#{p['id']} **{p['nome']}**")
        await self._sair_do_servidor(guild.id, "pedido do parceiro")

    # ================================================================== comandos da EQUIPE
    @parceria.command(name="listar", description="(Equipe) Lista as parcerias, com filtro de modalidade e status.")
    @app_commands.choices(
        modalidade=[app_commands.Choice(name="Parceria", value="normal"), app_commands.Choice(name="Mega Parceria", value="mega")],
        status=[app_commands.Choice(name=n, value=v) for v, n in STATUS_ROTULO.items()],
    )
    @exigir_permissao(PERMISSAO)
    async def listar(self, interaction: discord.Interaction, modalidade: Optional[str] = None, status: Optional[str] = None) -> None:
        linhas = await self.bot.banco.parceria_listar(modalidade, status, 25)
        if not linhas:
            await responder(interaction, "🦊 Nenhuma parceria com esse filtro.")
            return
        texto = "\n".join(
            f"`#{p['id']}` **{truncar(p['nome'], 40)}** · {tp.NOME_MODALIDADE[p['modalidade_pedida']]} · {STATUS_ROTULO.get(p['status'], p['status'])}" + (" · 🔶 forçada" if p["forcada"] else "") for p in linhas
        )
        await responder(interaction, embed=embed("Parcerias", truncar(texto, 3900)))

    @parceria.command(name="ver", description="(Equipe) Detalhes de uma parceria.")
    @exigir_permissao(PERMISSAO)
    async def ver(self, interaction: discord.Interaction, parceria_id: int) -> None:
        p = await self.bot.banco.parceria_obter(parceria_id)
        if p is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        e = self._embed_parceria(p, True)
        for d in await self.bot.banco.destinos_da_parceria(parceria_id):
            prox = f"<t:{d['proximo_em']}:R>" if d["proximo_em"] else "-"
            ult = f"<t:{d['ultimo_envio']}:R>" if d["ultimo_envio"] else "nunca"
            estado = f"PAUSADO ({d['pausa_motivo']})" if d["pausado"] else f"próximo {prox}"
            e.add_field(name=f"Divulgação: {regras.ROTULO_DIRECAO[d['direcao']]}", value=f"{estado} · último {ult}", inline=False)
        await responder(interaction, embed=e)

    @parceria.command(name="aprovar", description="(Equipe) Aprova um pedido (ou gera o código, se ainda for só um pedido).")
    @exigir_permissao(PERMISSAO)
    async def cmd_aprovar(self, interaction: discord.Interaction, parceria_id: int) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.aprovar(parceria_id, interaction.user.id)
        await responder(interaction, texto)

    @parceria.command(name="forcar", description="(Só o dono) Aprova uma parceria ignorando os requisitos de tamanho. Fica registrado.")
    @app_commands.describe(
        parceria_id="Número do pedido (o servidor já precisa ter vinculado com o código)", motivo="Por que está forçando (fica no registro)",
        modalidade="Modalidade a aprovar", ignorar_teto="Também ultrapassar o limite de Mega Parcerias ativas",
    )
    @app_commands.choices(modalidade=[app_commands.Choice(name="Mega Parceria", value="mega"), app_commands.Choice(name="Parceria", value="normal")])
    async def cmd_forcar(
        self, interaction: discord.Interaction, parceria_id: int, motivo: app_commands.Range[str, 3, 200], modalidade: str = "mega", ignorar_teto: bool = False
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        # só o DONO do servidor da VULPUS, por id: nem partnerships.manage nem administrador comum valem
        if not servidores.servidor_permitido(guild.id) or guild.owner_id != interaction.user.id:
            await self.bot.banco.auditar(
                guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="parceria_forcar_negado",
                alvo_tipo="parceria", alvo_id=str(parceria_id), resultado="negado", motivo="não é o dono",
            )
            await responder(interaction, M.SO_DONO_FORCAR)
            return
        await interaction.response.defer(ephemeral=True)
        p = await self.bot.banco.parceria_obter(parceria_id)
        if p is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        if p["status"] != "em_analise":
            await responder(interaction, M.FORCAR_SEM_VINCULO if p["status"] in ("aguardando_vinculo", "solicitada") else M.STATUS_ERRADO.format(status=STATUS_ROTULO.get(p["status"], p["status"])))
            return
        await self.bot.banco.parceria_atualizar(parceria_id, modalidade_pedida=modalidade)
        ok, texto = await self.aprovar(parceria_id, interaction.user.id, forcar=True, ignorar_teto=ignorar_teto, motivo_forca=motivo)
        if not ok:
            await self.bot.banco.parceria_atualizar(parceria_id, modalidade_pedida=p["modalidade_pedida"])  # nada mudou: volta como estava
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="parceria_forcada" if ok else "parceria_forcar_barrado",
            alvo_tipo="parceria", alvo_id=str(parceria_id), alvo_nome=p["nome"], depois=f"{modalidade}{' (teto ignorado)' if ignorar_teto else ''}",
            motivo=motivo, resultado="ok" if ok else "falha",
        )
        if ok:
            await self._log("🤝 Parceria FORÇADA pelo dono", f"#{parceria_id} **{p['nome']}** ({modalidade}) por {interaction.user.mention}. Motivo: {motivo}")
        await responder(interaction, texto + ("\n(marcada como forçada: o selo aparece só na listagem da equipe)" if ok else ""))

    @parceria.command(name="recusar", description="(Equipe) Recusa um pedido de parceria.")
    @exigir_permissao(PERMISSAO)
    async def cmd_recusar(self, interaction: discord.Interaction, parceria_id: int, motivo: Optional[str] = None) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.recusar(parceria_id, interaction.user.id, motivo or "")
        await responder(interaction, texto)

    @parceria.command(name="modalidade", description="(Equipe) Troca a modalidade. Normal para Mega passa por aprovação.")
    @app_commands.choices(nova=[app_commands.Choice(name="Parceria", value="normal"), app_commands.Choice(name="Mega Parceria", value="mega")])
    @exigir_permissao(PERMISSAO)
    async def cmd_modalidade(self, interaction: discord.Interaction, parceria_id: int, nova: str) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.mudar_modalidade(parceria_id, nova, interaction.user.id)
        await responder(interaction, texto)

    @extra.command(name="enviar_agora", description="(Equipe) Manda agora as divulgações de uma parceria (Mega) ou renova o cartão (normal).")
    @exigir_permissao(PERMISSAO)
    async def cmd_enviar_agora(self, interaction: discord.Interaction, parceria_id: int) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.enviar_agora(parceria_id, interaction.user.id, "equipe")
        await responder(interaction, texto)

    @extra.command(name="dois_lados", description="(Equipe) Liga ou desliga o cartão da VULPUS também no canal do parceiro (renova junto).")
    @app_commands.choices(acao=[app_commands.Choice(name="Ligar", value="ligar"), app_commands.Choice(name="Desligar", value="desligar")])
    @exigir_permissao(PERMISSAO)
    async def cmd_dois_lados(self, interaction: discord.Interaction, parceria_id: int, acao: str) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.ligar_dois_lados(parceria_id, acao == "ligar", interaction.user.id)
        await responder(interaction, texto)

    @extra.command(name="aviso", description="(Equipe) Aviso das novidades aos parceiros atuais: prévia (padrão) ou enviar (1 vez por parceria).")
    @app_commands.choices(acao=[app_commands.Choice(name="Só prévia (não envia nada)", value="previa"), app_commands.Choice(name="Enviar agora", value="enviar")])
    @exigir_permissao(PERMISSAO)
    async def cmd_aviso(self, interaction: discord.Interaction, acao: str = "previa") -> None:
        await interaction.response.defer(ephemeral=True)
        linhas, enviados = await self.aviso_parceiros(acao == "enviar")
        cab = f"🦊 Enviei para {enviados} parceria(s)." if acao == "enviar" else "🦊 Prévia (nada foi enviado):"
        await responder(interaction, truncar(cab + "\n" + ("\n".join(linhas) or "Nenhuma parceria ativa."), 1900))

    @extra.command(name="canal_kiza", description="(Equipe) Define o canal da Kiza (conversa) de uma parceria.")
    @exigir_permissao(PERMISSAO)
    async def cmd_canal_kiza(self, interaction: discord.Interaction, parceria_id: int, canal_id: str) -> None:
        await interaction.response.defer(ephemeral=True)
        p = await self.bot.banco.parceria_obter(parceria_id)
        if p is None or not p["guild_id"] or not canal_id.strip().isdigit():
            await responder(interaction, "🦊 Parceria ou canal inválido (use o id numérico do canal).")
            return
        _ok, texto = await self.definir_canal_kiza(int(p["guild_id"]), int(canal_id))
        await responder(interaction, "🦊 " + texto)

    @extra.command(name="movimento", description="(Equipe) Conta mensagens e pessoas do canal do parceiro (só contagem; não avisa ninguém).")
    @exigir_permissao(PERMISSAO)
    async def cmd_movimento(self, interaction: discord.Interaction, parceria_id: int) -> None:
        await interaction.response.defer(ephemeral=True)
        p = await self.bot.banco.parceria_obter(parceria_id)
        casa = self.guild_casa()
        if p is None or casa is None:
            await responder(interaction, M.SEM_PARCERIA)
            return
        dias = await self.bot.banco.ajuste(casa.id, "parceria_movimento_dias")
        cont = await self.contar_movimento(p, dias)
        if cont is None:
            await responder(interaction, "🦊 Não consegui ver o canal do parceiro (canal não definido, apagado ou sem permissão de ler o histórico).")
            return
        minimo_m = await self.bot.banco.ajuste(casa.id, "parceria_movimento_min_msgs")
        minimo_p = await self.bot.banco.ajuste(casa.id, "parceria_movimento_min_pessoas")
        ok, resumo = avaliar_movimento(cont, minimo_m, minimo_p)
        await responder(interaction, f"🦊 Parceria #{parceria_id}: {resumo} nos últimos {dias} dias. {'Tem movimento.' if ok else f'Abaixo do piso ({minimo_m} mensagens de {minimo_p} pessoas).'} Só contei; não li nem guardei texto.")

    @parceria.command(name="pausar", description="(Equipe) Pausa uma parceria (sem divulgação até reativar).")
    @exigir_permissao(PERMISSAO)
    async def cmd_pausar(self, interaction: discord.Interaction, parceria_id: int, motivo: Optional[str] = None) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.pausar(parceria_id, interaction.user.id, motivo or "")
        await responder(interaction, texto)

    @parceria.command(name="reativar", description="(Equipe) Reativa uma parceria pausada, conferindo os canais.")
    @exigir_permissao(PERMISSAO)
    async def cmd_reativar(self, interaction: discord.Interaction, parceria_id: int) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.reativar(parceria_id, interaction.user.id)
        await responder(interaction, texto)

    @parceria.command(name="encerrar", description="(Equipe) Encerra uma parceria; a Kiza sai do servidor do parceiro.")
    @exigir_permissao(PERMISSAO)
    async def cmd_encerrar(self, interaction: discord.Interaction, parceria_id: int, motivo: Optional[str] = None) -> None:
        await interaction.response.defer(ephemeral=True)
        _ok, texto = await self.encerrar(parceria_id, interaction.user.id, motivo or "")
        await responder(interaction, texto)

    @parceria.command(name="historico", description="(Equipe) Últimas divulgações de uma parceria.")
    @exigir_permissao(PERMISSAO)
    async def historico(self, interaction: discord.Interaction, parceria_id: int) -> None:
        linhas = await self.bot.banco.envios_da_parceria(parceria_id, 15)
        if not linhas:
            await responder(interaction, "🦊 Ainda não houve divulgação dessa parceria.")
            return
        texto = "\n".join(
            f"<t:{r['criado_em']}:d> {regras.ROTULO_DIRECAO.get(r['direcao'], r['direcao'])} · {r['template']} · **{r['resultado']}**" + (f" ({r['erro']})" if r["erro"] else "")
            for r in linhas
        )
        await responder(interaction, embed=embed(f"Histórico — parceria #{parceria_id}", truncar(texto, 3900)))

    @parceria.command(name="erros", description="(Equipe) Erros de divulgação de uma parceria.")
    @exigir_permissao(PERMISSAO)
    async def erros(self, interaction: discord.Interaction, parceria_id: int) -> None:
        linhas = await self.bot.banco.envios_da_parceria(parceria_id, 15, so_erros=True)
        destinos = [d for d in await self.bot.banco.destinos_da_parceria(parceria_id) if d["pausado"]]
        if not linhas and not destinos:
            await responder(interaction, "🦊 Sem erros nessa parceria.")
            return
        partes = [f"PAUSADO: {regras.ROTULO_DIRECAO[d['direcao']]} ({d['pausa_motivo']}: {d['erro_ultimo']})" for d in destinos]
        partes += [f"<t:{r['criado_em']}:d> {regras.ROTULO_DIRECAO.get(r['direcao'], r['direcao'])}: {r['erro']}" for r in linhas]
        await responder(interaction, embed=embed(f"Erros — parceria #{parceria_id}", truncar("\n".join(partes), 3900)))

    @parceria.command(name="convite-vulpus", description="(Equipe) Define o convite geral da VULPUS usado na apresentação das parcerias normais.")
    @exigir_permissao(PERMISSAO)
    async def cmd_convite_vulpus(self, interaction: discord.Interaction, link: str) -> None:
        codigo = regras.extrair_codigo_convite(link)
        if not codigo or interaction.guild is None:
            await responder(interaction, "🦊 Cole o link de convite inteiro.")
            return
        await self.bot.banco.set_config(interaction.guild.id, "parceria_convite_vulpus", regras.url_convite(codigo))
        await responder(interaction, "🦊 Convite geral guardado.")

    # ------------------------------------------------------------------ kit de apresentação
    @parceria.command(name="kit", description="(Equipe) Textos prontos para copiar: convite, requisitos, benefícios e passos.")
    @app_commands.choices(tipo=[app_commands.Choice(name=n, value=n) for n in ("convite", "requisitos", "beneficios", "passos")])
    @exigir_permissao(PERMISSAO)
    async def kit(self, interaction: discord.Interaction, tipo: str) -> None:
        guild = interaction.guild
        assert guild is not None
        a = await self.ajustes(guild.id)
        texto = tp.KIT[tipo].format(
            normal_membros=a["parceria_normal_membros"], normal_dias=a["parceria_normal_dias"], mega_membros=a["parceria_mega_membros"], mega_dias=a["parceria_mega_dias"]
        )
        await responder(interaction, f"```\n{texto}\n```")

    # ------------------------------------------------------------------ prospecção
    @prospectar.command(name="adicionar", description="(Equipe) Registra um servidor que você contatou para propor parceria.")
    @app_commands.describe(
        nome="Nome do servidor", contato_por="Quem da equipe fez o contato", canal_contato="Onde foi o contato (texto livre curto)",
        nota="Anotação", lembrete_dias="Daqui a quantos dias lembrar de retornar",
    )
    @exigir_permissao(PERMISSAO)
    async def pros_adicionar(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 2, 80], contato_por: app_commands.Range[str, 1, 60],
        canal_contato: app_commands.Range[str, 1, 60], nota: Optional[app_commands.Range[str, 1, 300]] = None,
        lembrete_dias: Optional[app_commands.Range[int, 1, 90]] = None,
    ) -> None:
        lembrete = agora() + lembrete_dias * 86400 if lembrete_dias else 0
        pid = await self.bot.banco.prospeccao_criar(nome.strip(), contato_por.strip(), canal_contato.strip(), (nota or "").strip(), lembrete, interaction.user.id)
        await responder(interaction, f"🦊 Contato **#{pid}** registrado ({nome}). Status: contatado." + (f" Lembrete <t:{lembrete}:R>." if lembrete else ""))

    @prospectar.command(name="listar", description="(Equipe) Lista os contatos do funil, por status.")
    @app_commands.choices(status=[app_commands.Choice(name=s.replace("_", " "), value=s) for s in ("contatado", "interessado", "em_analise", "fechado", "descartado")])
    @exigir_permissao(PERMISSAO)
    async def pros_listar(self, interaction: discord.Interaction, status: Optional[str] = None) -> None:
        linhas = await self.bot.banco.prospeccao_listar(status, 25)
        if not linhas:
            await responder(interaction, "🦊 Nenhum contato com esse filtro.")
            return
        texto = "\n".join(
            f"`#{p['id']}` **{truncar(p['nome'], 40)}** · {p['status'].replace('_', ' ')} · por {truncar(p['contato_por'], 20)} via {truncar(p['canal_contato'], 20)}"
            + (f" · lembrete <t:{p['lembrete_em']}:R>" if p["lembrete_em"] and not p["lembrete_enviado_em"] else "")
            for p in linhas
        )
        await responder(interaction, embed=embed("Prospecção", truncar(texto, 3900)))

    @prospectar.command(name="status", description="(Equipe) Muda o status de um contato (e a nota ou o lembrete).")
    @app_commands.choices(novo_status=[app_commands.Choice(name=s.replace("_", " "), value=s) for s in ("contatado", "interessado", "em_analise", "fechado", "descartado")])
    @exigir_permissao(PERMISSAO)
    async def pros_status(
        self, interaction: discord.Interaction, contato_id: int, novo_status: str, nota: Optional[app_commands.Range[str, 1, 300]] = None,
        lembrete_dias: Optional[app_commands.Range[int, 1, 90]] = None,
    ) -> None:
        ok = await self.bot.banco.prospeccao_atualizar(contato_id, novo_status, nota, agora() + lembrete_dias * 86400 if lembrete_dias else None)
        await responder(interaction, "🦊 Contato atualizado." if ok else "🦊 Não achei esse contato.")

    @parceria.command(name="convidar", description="(Equipe) De um contato do funil: gera o código e a mensagem pronta para copiar e enviar.")
    @app_commands.describe(contato_id="Número do contato em /parceria prospectar listar", modalidade="Qual modalidade propor")
    @app_commands.choices(modalidade=[app_commands.Choice(name="Parceria", value="normal"), app_commands.Choice(name="Mega Parceria", value="mega")])
    @exigir_permissao(PERMISSAO)
    async def convidar(self, interaction: discord.Interaction, contato_id: int, modalidade: str = "normal") -> None:
        guild = interaction.guild
        assert guild is not None
        banco = self.bot.banco
        c = await banco.prospeccao_obter(contato_id)
        if c is None:
            await responder(interaction, "🦊 Não achei esse contato.")
            return
        if c["status"] not in ("interessado", "em_analise"):
            await responder(interaction, "🦊 Só dá para convidar contatos **interessados** ou **em análise**. Atualize o status antes.")
            return
        a = await self.ajustes(guild.id)
        codigo = regras.gerar_codigo()
        existente = await banco.parceria_obter(c["parceria_id"]) if c["parceria_id"] else None
        if existente is not None and existente["status"] == "aguardando_vinculo":
            await banco.parceria_novo_codigo(existente["id"], regras.hash_codigo(codigo), interaction.user.id, a["parceria_codigo_horas"] * 3600)  # o código antigo deixa de valer
            pid = existente["id"]
        elif existente is not None and existente["status"] in ("em_analise", "ativa", "pausada"):
            await responder(interaction, "🦊 Esse contato já vinculou o servidor; a parceria dele está em andamento.")
            return
        else:
            pid = await banco.parceria_criar(c["nome"], modalidade, interaction.user.id, 0, 0, regras.hash_codigo(codigo), a["parceria_codigo_horas"] * 3600)
            await banco.prospeccao_ligar(contato_id, pid)
        mensagem = tp.texto(
            "CONVITE_PROSPECTO", rng=self.rng, nome=c["nome"], codigo=codigo, dias=max(1, a["parceria_codigo_horas"] // 24),
            requisitos=await self._requisitos_texto(guild.id), link_kiza=self.link_kiza(), site_parceiro=self.pagina_parceiros(),
        )[1]
        await responder(
            interaction,
            f"🦊 Pedido **#{pid}** ligado ao contato **{c['nome']}**. Código de uso único (só aparece agora). "
            f"A mensagem abaixo é para você copiar e enviar; eu não envio nada sozinha.\n```\n{mensagem}\n```",
        )
        await self._log("🤝 Convite de prospecção gerado", f"contato #{contato_id} → parceria #{pid} por {interaction.user.mention}")

    # ------------------------------------------------------------------ lista de servidores da casa (só o dono)
    async def _eh_dono(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        if guild is not None and guild.owner_id == interaction.user.id:
            return True
        try:
            return bool(await self.bot.is_owner(interaction.user))
        except Exception:
            return False

    @casa.command(name="listar", description="(Dono) Servidores e o tipo de cada um (casa, parceiro, pendente).")
    async def casa_listar(self, interaction: discord.Interaction) -> None:
        if not await self._eh_dono(interaction) or not servidores.servidor_permitido(interaction.guild_id):
            await responder(interaction, M.SO_DONO)
            return
        linhas = await self.bot.banco.servidores_todos()
        texto = "\n".join(f"`{r['guild_id']}` **{truncar(r['nome'] or '?', 40)}** · {r['tipo']}" for r in linhas) or "(vazio)"
        await responder(interaction, embed=embed("Servidores", truncar(texto, 3900)))

    @casa.command(name="adicionar", description="(Dono) Marca um servidor como da casa: a Kiza passa a agir por inteiro lá.")
    async def casa_adicionar(self, interaction: discord.Interaction, servidor_id: str) -> None:
        if not await self._eh_dono(interaction) or not servidores.servidor_permitido(interaction.guild_id):
            await responder(interaction, M.SO_DONO)
            return
        if not servidor_id.strip().isdigit():
            await responder(interaction, "🦊 Informe o id do servidor (só números).")
            return
        gid = int(servidor_id)
        g = self.bot.get_guild(gid)
        await self.bot.banco.servidor_definir(gid, servidores.CASA, g.name if g else "", "dono")
        servidores.definir(gid, servidores.CASA)
        await responder(interaction, f"🦊 Servidor `{gid}` agora é da casa.")

    @casa.command(name="remover", description="(Dono) Tira um servidor da casa (vira pendente: a Kiza para de agir lá).")
    async def casa_remover(self, interaction: discord.Interaction, servidor_id: str) -> None:
        if not await self._eh_dono(interaction) or not servidores.servidor_permitido(interaction.guild_id):
            await responder(interaction, M.SO_DONO)
            return
        if not servidor_id.strip().isdigit():
            await responder(interaction, "🦊 Informe o id do servidor (só números).")
            return
        gid = int(servidor_id)
        if gid == interaction.guild_id:
            await responder(interaction, "🦊 Não vou tirar o servidor onde você está agora (você ficaria sem a Kiza). Faça isso de outro servidor da casa.")
            return
        await self.bot.banco.servidor_definir(gid, servidores.PENDENTE, origem="dono")
        servidores.definir(gid, servidores.PENDENTE)
        await responder(interaction, f"🦊 Servidor `{gid}` saiu da casa (ficou pendente).")

    # ================================================================== mural
    async def texto_mural(self) -> str:
        linhas = []
        for p in await self.bot.banco.parcerias_ativas():
            desc = truncar(p["descricao"], 140) if p["descricao"] else ""
            nome = f"**{p['nome']}**" + (" · Mega" if p["modalidade"] == "mega" else "")
            link = f" · [entrar]({p['convite']})" if p["convite"] else ""
            linhas.append(f"• {nome}{(' — ' + desc) if desc else ''}{link}")
        return truncar("\n".join(linhas), 2500)

    async def atualizar_mural(self) -> None:
        """Edita o painel do mural (não reenvia). Sem canal configurado, não faz nada."""
        casa = self.guild_casa()
        vitrine = self.bot.get_cog("Vitrine")
        if casa is None or vitrine is None:
            return
        try:
            await vitrine.publicar_parcerias(casa)  # type: ignore[attr-defined]
        except Exception:
            log.warning("Falha ao atualizar o mural de parceiros", exc_info=True)

    # ================================================================== divulgação (um único loop, claim atômico)
    @tasks.loop(seconds=60)
    async def divulgar(self) -> None:
        try:
            await self.rodada_divulgacao()
        except Exception:
            log.exception("Erro na rodada de divulgação de parcerias")

    @divulgar.before_loop
    async def _antes_divulgar(self) -> None:
        await self.bot.wait_until_ready()

    async def _resolver_canal(self, d: Any, p: Any) -> tuple[Optional[Any], str]:
        """O canal de um destino AGORA (confere de novo que existe e que a Kiza pode enviar). (canal, motivo_do_erro)."""
        casa = self.guild_casa()
        if d["direcao"] == "vulpus_no_parceiro":
            guild = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
            canal_id = p["canal_parceiro_id"]
            if guild is None:
                return None, "a Kiza não está mais no servidor do parceiro"
        else:
            guild = casa
            canal_id = p["canal_vulpus_id"]
            if not canal_id and guild is not None:
                c = await self._canal_cfg(guild, "parcerias_divulgacao")
                canal_id = c.id if c else 0
            if guild is None:
                return None, "servidor da casa indisponível"
        if not canal_id:
            return None, "canal não configurado"
        canal = guild.get_channel(canal_id)
        if canal is None:
            return None, "o canal não existe mais"
        faltas = self.faltas_no_canal(guild, canal)
        if faltas:
            return None, "falta permissão: " + ", ".join(faltas)
        return canal, ""

    def _montar_divulgacao(self, d: Any, p: Any, casa: discord.Guild, ultimos: list[str]) -> tuple[str, discord.Embed]:
        if d["direcao"] == "vulpus_no_parceiro":
            convite = f"https://discord.gg/{p['convite_vulpus_codigo']}" if p["convite_vulpus_codigo"] else ""
            vid, texto = tp.texto("VULPUS_ADVERTISEMENT", ultimos, self.rng, convite=convite, site=config.MC_SITE_URL, servidor=p["nome"])
            e = embed("VULPUS", texto)
            if casa.icon:
                e.set_thumbnail(url=str(casa.icon.url))
            return vid, e
        vid, texto = tp.texto(
            "PARTNER_ADVERTISEMENT", ultimos, self.rng, servidor=p["nome"], descricao=p["descricao"], convite=p["convite"],
            aprovado_em=regras.data_curta(p["aprovado_em"]),
        )
        e = embed(p["nome"], texto)
        if p["icone"]:
            e.set_thumbnail(url=p["icone"])
        return vid, e

    async def rodada_divulgacao(self, agora_ts: Optional[int] = None) -> int:
        """Pega os destinos devidos (um por vez, de forma atômica) e envia. Devolve quantos envios deram certo. Nunca em rajada."""
        enviados = 0
        async with self._lock_div:
            for i in range(MAX_ENVIOS_POR_RODADA):
                quando = agora() if agora_ts is None else agora_ts
                d = await self.bot.banco.destino_reivindicar(self.token, quando)
                if d is None:
                    break
                if await self._processar_destino(d, quando):
                    enviados += 1
                    if i + 1 < MAX_ENVIOS_POR_RODADA:
                        await asyncio.sleep(ESPACO_ENVIOS_S)
        return enviados

    async def _processar_destino(self, d: Any, quando: int) -> bool:
        banco = self.bot.banco
        p = await banco.parceria_obter(d["parceria_id"])
        casa = self.guild_casa()
        if p is None or casa is None:
            await banco.destino_concluir(d["id"], self.token, proximo_em=quando + 3600)
            return False
        a = await self.ajustes(casa.id)
        ini, fim = a["parceria_hora_ini"], a["parceria_hora_fim"]
        # atrasado (bot ficou fora do ar): NÃO sai em rajada, recomeça de agora
        if quando - d["proximo_em"] > TOLERANCIA_ATRASO_S:
            await banco.destino_concluir(d["id"], self.token, proximo_em=regras.reagendar_atrasado(quando, ini, fim, self.rng))
            return False
        if not regras.esta_na_janela(quando, ini, fim):
            await banco.destino_concluir(d["id"], self.token, proximo_em=regras.ajustar_janela(quando, ini, fim, self.rng))
            return False
        if await banco.envios_ok_desde(regras.inicio_do_dia(quando)) >= a["parceria_teto_dia"]:
            amanha = regras.inicio_do_dia(quando) + 86400
            await banco.destino_concluir(d["id"], self.token, proximo_em=regras.ajustar_janela(amanha + 3600, ini, fim, self.rng))
            return False
        canal, motivo = await self._resolver_canal(d, p)
        if canal is None:
            await self._pausar_destino(d, p, motivo, "canal")
            return False
        ultimos = json.loads(d["ultimos_templates"] or "[]")
        vid, e = self._montar_divulgacao(d, p, casa, ultimos)
        erro, tipo = "", ""
        for tentativa in range(3):
            try:
                await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
                erro = ""
                break
            except discord.HTTPException as exc:
                tipo = regras.classificar_erro(exc)
                erro = f"{getattr(exc, 'status', '?')}: {truncar(str(getattr(exc, 'text', '') or exc), 120)}"
                if tipo != "temporario":
                    break
                if tentativa < 2:
                    await asyncio.sleep(regras.backoff_segundos(tentativa))
        guild_dest_id = canal.guild.id if getattr(canal, "guild", None) is not None else 0
        if not erro:
            await banco.envio_registrar(p["id"], d["direcao"], guild_dest_id, canal.id, vid, "ok")
            proximo = regras.sortear_proximo(quando, a["parceria_intervalo_min_h"], a["parceria_intervalo_max_h"], ini, fim, self.rng)
            await banco.destino_concluir(d["id"], self.token, proximo_em=proximo, ultimo_envio=quando, templates=[*ultimos, vid])
            # a outra direção nunca cai logo depois: é isso que alterna VULPUS->parceiro e parceiro->VULPUS
            await banco.destino_adiar_outro(p["id"], d["direcao"], quando + a["parceria_intervalo_min_h"] * 1800)
            return True
        await banco.envio_registrar(p["id"], d["direcao"], guild_dest_id, canal.id, vid, "erro", erro)
        if tipo in ("canal", "rejeitado"):
            await self._pausar_destino(d, p, erro, tipo)
        else:
            await banco.destino_concluir(d["id"], self.token, proximo_em=quando + 1800)  # erro passageiro: tenta de novo daqui a 30 min
        return False

    async def _pausar_destino(self, d: Any, p: Any, motivo: str, tipo: str) -> None:
        """Pausa SÓ este destino (a parceria e o outro lado seguem). A equipe é avisada uma vez, e só volta quando corrigirem."""
        banco = self.bot.banco
        if await banco.destino_pausar(d["id"], "erro_canal", motivo):
            await banco.envio_registrar(p["id"], d["direcao"], d["guild_id"], d["canal_id"], "", "erro", f"destino pausado: {motivo}")
            comando = "/parceria canal" if d["direcao"] == "vulpus_no_parceiro" else "/parceria canal parceria_id:" + str(p["id"])
            aviso = tp.renderizar("DESTINO_PAUSADO", canal=regras.ROTULO_DIRECAO[d["direcao"]], motivo=motivo, comando=comando)
            await self._avisar_equipe(f"**{p['nome']}** (#{p['id']}): {aviso}")

    # ================================================================== manutenção: saída de pendentes, expiração, revisão, relatório, lembretes
    @tasks.loop(minutes=10)
    async def manutencao(self) -> None:
        for nome, fn in (
            ("pendentes", self.sair_de_pendentes), ("expiracao", self.expirar_codigos), ("revisao", self.rodada_revisao),
            ("relatorio", self.rodada_relatorios), ("lembretes", self.rodada_lembretes), ("posts", self.renovar_posts_vencidos), ("movimento", self.rodada_movimento),
        ):
            try:
                await fn()
            except Exception:
                log.exception("Erro na manutenção de parcerias (%s)", nome)

    @manutencao.before_loop
    async def _antes_manutencao(self) -> None:
        await self.bot.wait_until_ready()

    async def sair_de_pendentes(self, agora_ts: Optional[int] = None) -> list[int]:
        """Servidor que entrou sem código e ficou pendente além do prazo: a Kiza sai, sem ter feito nada nesse meio tempo."""
        casa = self.guild_casa()
        horas = (await self.ajustes(casa.id))["parceria_pendente_horas"] if casa else config.AJUSTES["parceria_pendente_horas"][0]
        limite = (agora() if agora_ts is None else agora_ts) - horas * 3600
        saiu = []
        for r in await self.bot.banco.servidores_pendentes_antigos(limite):
            gid = int(r["guild_id"])
            g = self.bot.get_guild(gid)
            if g is not None:
                try:
                    await g.leave()
                except discord.HTTPException:
                    log.warning("Não consegui sair do servidor pendente %s", gid, exc_info=True)
                    continue
            await self.bot.banco.servidor_remover(gid)
            servidores.definir(gid, None)
            saiu.append(gid)
        return saiu

    async def expirar_codigos(self, agora_ts: Optional[int] = None) -> int:
        n = 0
        for p in await self.bot.banco.parcerias_codigo_expirado(agora() if agora_ts is None else agora_ts):
            if await self.bot.banco.parceria_mudar_status(p["id"], ("aguardando_vinculo",), "expirada", encerrado_em=agora()):
                n += 1
                _v, texto = tp.texto("PARTNERSHIP_EXPIRED", rng=self.rng, servidor=p["nome"])
                await self._avisar_equipe(f"#{p['id']}: {texto}")
        return n

    async def rodada_revisao(self, agora_ts: Optional[int] = None) -> int:
        """Revisão automática (a cada 30 dias por padrão): servidor ainda existe e a Kiza está nele, convite válido, membros não despencaram."""
        banco = self.bot.banco
        quando = agora() if agora_ts is None else agora_ts
        casa = self.guild_casa()
        if casa is None:
            return 0
        a = await self.ajustes(casa.id)
        feitas = 0
        for p in await banco.parcerias_para_revisar(quando):
            if not await banco.parceria_reivindicar_revisao(p["id"], p["revisao_proxima"], quando + a["parceria_revisao_dias"] * 86400):
                continue  # outro processo pegou
            problemas = []
            g = self.bot.get_guild(p["guild_id"]) if p["guild_id"] else None
            if g is None:
                if p["modalidade"] == "mega" or p["kiza_presente"]:
                    problemas.append("a Kiza não está mais no servidor")
            else:
                if p["membros_base"] and g.member_count is not None and g.member_count < p["membros_base"] * (100 - a["parceria_queda_pct"]) / 100:
                    queda = f"os membros caíram de {p['membros_base']} para {g.member_count}"
                    if p["forcada"]:  # forçada pelo dono: a revisão avisa, mas não pausa por tamanho
                        await self._avisar_equipe(f"Revisão da parceria forçada #{p['id']} (**{p['nome']}**): {queda}. Não pausei porque ela foi forçada pelo dono.")
                    else:
                        problemas.append(queda)
                if p["convite"]:
                    _url, valido, permanente, outro = await self._checar_convite(p["convite"], g.id)
                    if not valido or outro:
                        problemas.append("o convite não vale mais")
                    elif not permanente:
                        problemas.append("o convite deixou de ser permanente")
                    await asyncio.sleep(1)
            feitas += 1
            if problemas:
                motivo = "; ".join(problemas)
                if await banco.parceria_mudar_status(p["id"], ("ativa",), "pausada", motivo=f"revisão: {motivo}"[:200]):
                    _v, aviso = tp.texto("REVISAO_FALHOU", rng=self.rng, servidor=p["nome"], motivo=motivo)
                    await self._avisar_equipe(f"#{p['id']}: {aviso}")
                    _v2, pausada = tp.texto("PARTNERSHIP_PAUSED", rng=self.rng, servidor=p["nome"], motivo=tp.motivo_texto(motivo))
                    await self._avisar_parceiro(p, embed=embed("Parceria", pausada))
                    await self.atualizar_mural()
            else:
                await banco.parceria_atualizar(
                    p["id"], revisado_em=quando, membros_base=int(g.member_count or p["membros_base"]) if g else p["membros_base"],
                    icone=str(g.icon.url) if g is not None and g.icon else p["icone"],
                )
        return feitas

    async def rodada_relatorios(self, agora_ts: Optional[int] = None) -> int:
        """Relatório mensal de entradas pelo convite da Mega Parceria, uma vez por mês e por lado, só com contagens. Cada lado é
        reivindicado ANTES de enviar: repetir a rodada ou reiniciar o bot não duplica."""
        banco = self.bot.banco
        quando = agora() if agora_ts is None else agora_ts
        casa = self.guild_casa()
        if casa is None:
            return 0
        a = await self.ajustes(casa.id)
        if not regras.esta_na_janela(quando, a["parceria_hora_ini"], a["parceria_hora_fim"]):
            return 0
        mes = regras.mes_anterior(quando)
        enviados = 0
        for p in await banco.parceria_listar("mega", None, 200):
            if p["status"] not in ("ativa", "pausada") or p["modalidade"] != "mega" or p["aprovado_em"] >= regras.inicio_do_mes_seguinte(mes):
                continue
            entradas = await banco.entradas_do_mes(p["id"], mes)
            _v, texto = tp.texto("RELATORIO_MENSAL", rng=self.rng, mes=regras.nome_do_mes(mes), entradas=entradas, servidor=p["nome"])
            for lado in ("equipe", "parceiro"):
                if not await banco.relatorio_reivindicar(p["id"], mes, lado, entradas):
                    continue
                canal = await self.canal_equipe(casa) if lado == "equipe" else await self._canal_do_parceiro(p)
                _msg, erro = await self._enviar(canal, embed=embed("Relatório mensal de convites", texto)) if canal is not None else (None, "sem canal")
                if not erro:
                    enviados += 1
                    continue
                if lado == "parceiro":
                    # canal do parceiro sumiu: não fica tentando para sempre; a equipe fica sabendo
                    await self._avisar_equipe(f"Não consegui entregar o relatório de {regras.nome_do_mes(mes)} ao parceiro **{p['nome']}** (#{p['id']}): {erro}")
                else:
                    await banco.relatorio_desfazer(p["id"], mes, lado)  # tenta de novo na próxima rodada
        return enviados

    async def rodada_lembretes(self, agora_ts: Optional[int] = None) -> int:
        """Lembretes de retorno do funil de prospecção, para a equipe. Marca antes de enviar (uma vez só)."""
        banco = self.bot.banco
        n = 0
        for c in await banco.prospeccao_lembretes_devidos(agora() if agora_ts is None else agora_ts):
            if not await banco.prospeccao_lembrete_marcar(c["id"]):
                continue
            await self._avisar_equipe(f"Lembrete de prospecção: retornar ao contato **{c['nome']}** (#{c['id']}, {c['status'].replace('_', ' ')}). Contato por {c['contato_por']} via {c['canal_contato']}.")
            n += 1
        return n

    # ------------------------------------------------------------------ rastreio do convite de cada Mega Parceria
    async def entrada_pelo_convite(self, codigo: str) -> bool:
        """Chamado por cogs/convites.py quando alguém entra: se o convite é de uma Mega Parceria, só CONTA (nada pessoal é guardado)."""
        p = await self.bot.banco.parceria_por_convite_vulpus(codigo)
        if p is None:
            return False
        await self.bot.banco.entrada_registrar(p["id"], regras.mes_de(agora()))
        return True


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Parcerias(bot))
