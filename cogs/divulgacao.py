"""Central de Divulgação / Publicações. O PAINEL do canal agora é o das PUBLICAÇÕES POR LINK (cogs/publicacao_video.py): a pessoa posta o vídeo na rede dela,
cola o link, a Kiza baixa e compartilha se falar da VULPUS, e dá os cargos de Criador (utils/criadores.py). O fluxo antigo abaixo (vídeo para a conta
oficial) segue só pelos comandos (/divulgar, /divulgacao ...), sem botão no painel.

Fluxo antigo: Postar vídeo (plataforma e autoria, formulário, depois /divulgar com o arquivo) -> a equipe aprova, recusa ou pede alterações ->
o dono publica À MÃO na conta oficial e registra o link -> nasce uma campanha de 30 dias (prazo gravado no banco) -> as visualizações são
conferidas (consulta oficial onde existe, hoje o YouTube; verificação manual no resto) -> bateu a meta, o dono confirma e a recompensa
(Kitsune acumulável) é entregue. Nada é automático depois do envio: a Kiza não publica, não inventa número e não dá prêmio sozinha.

Privacidade: pedidos e arquivos só vão para quem aprova (canal privado configurado ou mensagem privada). Quem aprova é o dono do
servidor mais os ids de DIVULGACAO_APROVADORES e do /divulgacao aprovadores; administradores comuns NÃO entram. Toda permissão é conferida
aqui, no servidor, a cada comando e a cada botão (esconder comando não protege).
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_divulgacao as T
from pathlib import Path

from utils import criadores as CR
from utils import divulgacao as R
from utils.helpers import embed as criar_embed
from utils.helpers import publicar_ou_editar, responder
from utils.metricas import MetricaIndisponivel, ProvedorMetricas, provedores_configurados
from utils.permissoes import SoAprovador, checar_membro
from utils.views import BaseView, DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.divulgacao")

CHAVE_PAINEL = "divulgacao_painel"  # a mensagem fica guardada em config como msg_divulgacao_painel
CFG_CANAL = "canal_divulgacao"
CFG_CANAL_ADMIN = "canal_divulgacao_admin"
CFG_CARGO_INFLUENCER = "cargo_influencer_divulgacao"
CFG_APROVADORES = "div_aprovadores"
CFG_REGRAS = "div_regras"
CFG_HASH = "div_painel_hash"
CFG_REC_PADRAO = "div_recompensa_padrao"
VERSAO_PAINEL = "3"  # muda quando os botões do painel mudam (força atualizar a mensagem)
MIB = 1024 * 1024
ARQUIVO_LOGO = Path(__file__).resolve().parent.parent / "assets" / "criadores" / "logo.png"
NOME_LOGO = "criadores_logo.png"
LIMITE_DM = 10 * MIB  # o que o bot consegue anexar numa mensagem privada


def agora_s() -> int:
    return int(time.time())


def _tam(n: int) -> str:
    return f"{n / MIB:.1f} MB" if n >= MIB else f"{max(1, n // 1024)} KB"


# =============================================================================================== embeds (puros)
def embed_painel(dias: int, cargos: Optional[dict[str, Any]] = None, minutos: int = 5) -> discord.Embed:
    """O painel das publicações: como funciona e a lista dos cargos de Criador (com a menção, se o cargo já existe)."""
    e = criar_embed(T.PAINEL_TITULO, T.PAINEL_DESC.format(minutos=minutos), config.COR_PRINCIPAL)
    linhas = []
    for c in CR.CARGOS:
        role = (cargos or {}).get(c.chave)
        linhas.append(f"{c.emoji} {role.mention if role is not None else '**' + c.nome.split(' ', 1)[1] + '**'} · {c.como}")
    e.add_field(name=T.PAINEL_CARGOS_TITULO, value="\n".join(linhas) + "\n\n" + T.PAINEL_CARGOS_RODAPE, inline=False)
    e.set_thumbnail(url=f"attachment://{NOME_LOGO}")
    e.set_footer(text=T.PAINEL_RODAPE)
    return e


def embed_regras(texto: Optional[str], dias: int, minutos: int = 5) -> discord.Embed:
    corpo = (texto or T.REGRAS_PADRAO).replace("{dias}", str(dias)).replace("{minutos}", str(minutos))
    return criar_embed(T.REGRAS_TITULO, corpo[:4000], config.COR_INFO)


def embed_premios(recompensas: list[Any], dias: int, suas: Optional[dict[str, int]] = None) -> discord.Embed:
    linhas = []
    for r in recompensas:
        premio = R.descrever_recompensa(r["tipo"], int(r["valor"]))
        if int(r["meta_views"]) <= 0:
            linhas.append(T.PREMIOS_LINHA_AO_PUBLICAR.format(nome=r["nome"], premio=premio))
        else:
            linhas.append(T.PREMIOS_LINHA_META.format(nome=r["nome"], premio=premio, meta=R.formatar_numero(int(r["meta_views"])), dias=dias))
    corpo = "\n".join(linhas) if linhas else T.PREMIOS_SEM
    if linhas:
        corpo += T.PREMIOS_LEGENDA
    if suas is not None:
        corpo += T.PREMIOS_SUAS.format(**suas)
    return criar_embed(T.PREMIOS_TITULO, corpo[:4000], config.COR_OK)


def _corte(texto: str, n: int) -> str:
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def embed_pedido(sub: Any, titulo: Optional[str] = None, cor: Optional[int] = None) -> discord.Embed:
    """O pedido como a equipe vê (com o arquivo na mesma mensagem). Nada disso vai para canal público."""
    plataforma = R.PLATAFORMAS.get(sub["plataforma"], sub["plataforma"])
    e = criar_embed(titulo or T.ADM_TITULO.format(id=sub["id"]), None, config.COR_AVISO if cor is None else cor)
    e.add_field(name=T.ADM_CAMPO_PARTICIPANTE, value=f"<@{sub['user_id']}> (`{sub['user_tag']}`)", inline=True)
    e.add_field(name=T.ADM_CAMPO_PLATAFORMA, value=f"{R.EMOJI_PLATAFORMA.get(sub['plataforma'], '')} {plataforma}", inline=True)
    e.add_field(name=T.ADM_CAMPO_ESTADO, value=R.ESTADOS_SUBMISSAO.get(sub["estado"], sub["estado"]), inline=True)
    e.add_field(name=T.ADM_CAMPO_AUTORIA, value=T.ADM_AUTORIA_PROPRIA if sub["autoria"] == "propria" else T.ADM_AUTORIA_AUTORIZADA, inline=False)
    if sub["criador"]:
        e.add_field(name=T.ADM_CAMPO_CRIADOR, value=sub["criador"], inline=True)
    if sub["usuario_plataforma"]:
        e.add_field(name=T.ADM_CAMPO_USUARIO, value=f"@{sub['usuario_plataforma'].lstrip('@')}", inline=True)
    e.add_field(name=T.ADM_CAMPO_LEGENDA, value=_corte(sub["legenda"] or "—", 1000), inline=False)
    if sub["hashtags"]:
        e.add_field(name=T.ADM_CAMPO_HASHTAGS, value=_corte(sub["hashtags"], 500), inline=False)
    if sub["musica"]:
        e.add_field(name=T.ADM_CAMPO_MUSICA, value=_corte(sub["musica"], 200), inline=True)
    if int(sub["meta_desejada"]):
        e.add_field(name=T.ADM_CAMPO_META, value=R.formatar_numero(int(sub["meta_desejada"])), inline=True)
    if sub["observacoes"]:
        e.add_field(name=T.ADM_CAMPO_OBS, value=_corte(sub["observacoes"], 500), inline=False)
    arquivo = sub["arquivo_link"] or (f"`{sub['arquivo_nome']}` ({_tam(int(sub['arquivo_tamanho']))})" if sub["arquivo_nome"] else "—")
    e.add_field(name=T.ADM_CAMPO_ARQUIVO, value=_corte(arquivo, 500), inline=False)
    if sub["motivo"]:
        e.add_field(name="Motivo", value=_corte(sub["motivo"], 800), inline=False)
    e.set_footer(text=T.ADM_RODAPE.format(id=sub["id"]))
    return e


def embeds_kit(sub: Any, dias: int, link_arquivo: str = "", aviso: str = "") -> list[discord.Embed]:
    """Tudo o que o dono precisa para publicar à mão: legenda pronta para copiar, hashtags, créditos, áudio, capa e o arquivo."""
    e = criar_embed(T.ADM_KIT_TITULO.format(id=sub["id"]), T.ADM_KIT_DESC.format(dias=dias), config.COR_OK)
    e.add_field(name=T.ADM_CAMPO_PLATAFORMA, value=R.PLATAFORMAS.get(sub["plataforma"], sub["plataforma"]), inline=True)
    e.add_field(name=T.ADM_CAMPO_PARTICIPANTE, value=f"<@{sub['user_id']}>", inline=True)
    if sub["usuario_plataforma"]:
        e.add_field(name=T.ADM_CAMPO_USUARIO, value=f"@{sub['usuario_plataforma'].lstrip('@')}", inline=True)
    if sub["criador"]:
        e.add_field(name=T.ADM_CAMPO_CRIADOR, value=T.ADM_KIT_CREDITOS.format(criador=sub["criador"]), inline=False)
    e.add_field(name=T.ADM_CAMPO_HASHTAGS, value=sub["hashtags"] or T.ADM_KIT_SEM, inline=False)
    e.add_field(name=T.ADM_CAMPO_MUSICA, value=sub["musica"] or T.ADM_KIT_SEM, inline=True)
    if sub["capa_nome"]:
        e.add_field(name="Capa", value=T.ADM_KIT_CAPA.format(nome=sub["capa_nome"]), inline=True)
    if sub["arquivo_link"]:
        e.add_field(name=T.ADM_CAMPO_ARQUIVO, value=T.ADM_KIT_ARQUIVO_LINK.format(link=sub["arquivo_link"]), inline=False)
    elif link_arquivo:
        e.add_field(name=T.ADM_CAMPO_ARQUIVO, value=T.ADM_KIT_ARQUIVO.format(link=link_arquivo), inline=False)
    texto = R.montar_legenda(sub["legenda"], sub["hashtags"], sub["criador"])
    aviso = aviso or R.aviso_tamanho(sub["plataforma"], texto)
    if aviso:
        e.add_field(name="⚠️", value=T.ADM_KIT_AVISO_TAMANHO.format(aviso=aviso), inline=False)
    legenda = criar_embed(T.ADM_KIT_LEGENDA_TITULO, f"```\n{texto[:3900]}\n```", config.COR_INFO)
    return [e, legenda]


def _estado_campanha(c: Any) -> str:
    return R.ESTADOS_CAMPANHA.get(c["estado"], c["estado"])


def _recompensa_texto(c: Any) -> str:
    return R.descrever_recompensa(c["recompensa_tipo"], int(c["recompensa_valor"])) if c["recompensa_tipo"] else T.SEM_RECOMPENSA


def _origem(o: str) -> str:
    return T.CAMP_ORIGEM.get(o, o)


def embed_campanha_usuario(c: Any, agora: int) -> discord.Embed:
    """A campanha como o PARTICIPANTE vê (só a dele): progresso nunca passa de 100%, dias que faltam e a data da última métrica."""
    views, meta = int(c["views_atuais"]), int(c["meta_views"])
    e = criar_embed(
        T.MEUS_TITULO_CAMPANHA.format(emoji=R.EMOJI_PLATAFORMA.get(c["plataforma"], "🎬"), id=c["id"], plataforma=R.PLATAFORMAS.get(c["plataforma"], c["plataforma"])),
        None, config.COR_PRINCIPAL,
    )
    e.add_field(name="Link", value=T.MEUS_LINK.format(url=c["url"]), inline=False)
    if int(c["metrica_em"]):
        atual = (T.MEUS_VIEWS.format(views=R.formatar_numero(views), meta=R.formatar_numero(meta), pct=R.progresso(views, meta), barra=R.barra(R.progresso(views, meta)))
                 if meta > 0 else T.MEUS_VIEWS_SEM_META.format(views=R.formatar_numero(views)))
    else:
        atual = T.MEUS_NUNCA_VERIFICADO
    e.add_field(name="Visualizações", value=atual, inline=True)
    restante = R.dias_restantes(int(c["fim"]), agora)
    e.add_field(name="Dias restantes", value=T.MEUS_DIAS.format(dias=restante, fim=int(c["fim"])) if int(c["fim"]) > agora else T.MEUS_ENCERRADA, inline=True)
    e.add_field(name="Última atualização", value=T.MEUS_ATUALIZADO.format(quando=int(c["metrica_em"]), origem=_origem(c["metrica_origem"])) if int(c["metrica_em"]) else T.MEUS_NUNCA_VERIFICADO, inline=True)
    e.add_field(name="Estado", value=_estado_campanha(c), inline=True)
    e.add_field(name="Recompensa", value=_recompensa_texto(c), inline=True)
    e.add_field(name="Estado da recompensa", value=R.ESTADOS_RECOMPENSA.get(c["estado_recompensa"], c["estado_recompensa"]), inline=True)
    return e


def embed_pedido_usuario(s: Any) -> discord.Embed:
    e = criar_embed(
        T.MEUS_TITULO_PEDIDO.format(id=s["id"], plataforma=R.PLATAFORMAS.get(s["plataforma"], s["plataforma"])), None, config.COR_AVISO
    )
    e.add_field(name="Estado", value=R.ESTADOS_SUBMISSAO.get(s["estado"], s["estado"]), inline=True)
    e.add_field(name="Enviado", value=f"<t:{int(s['enviada_em'])}:R>" if int(s["enviada_em"]) else "—", inline=True)
    e.add_field(name="Legenda", value=_corte(s["legenda"] or "—", 300), inline=False)
    if s["motivo"] and s["estado"] in ("recusada", "alteracoes_solicitadas"):
        e.add_field(name=T.MEUS_MOTIVO, value=_corte(s["motivo"], 800), inline=False)
    return e


def embed_campanha_admin(c: Any, metricas: list[Any], concessao: Any = None) -> discord.Embed:
    e = criar_embed(f"📊 Campanha #{c['id']} · {R.PLATAFORMAS.get(c['plataforma'], c['plataforma'])}", None, config.COR_INFO)
    e.add_field(name="Participante", value=f"<@{c['user_id']}> · pedido #{c['submissao_id']}", inline=True)
    e.add_field(name="Estado", value=_estado_campanha(c), inline=True)
    e.add_field(name="Link", value=c["url"], inline=False)
    e.add_field(name="Prazo", value=f"<t:{int(c['inicio'])}:f> → <t:{int(c['fim'])}:f>", inline=False)
    meta = int(c["meta_views"])
    e.add_field(name="Meta", value=R.formatar_numero(meta) if meta else T.SEM_META, inline=True)
    e.add_field(name="Máximo registrado", value=R.formatar_numero(int(c["views_max"])), inline=True)
    e.add_field(name="Recompensa (fixada no registro)", value=f"{_recompensa_texto(c)}\n{R.ESTADOS_RECOMPENSA.get(c['estado_recompensa'], c['estado_recompensa'])}", inline=False)
    if metricas:
        linhas = [f"• **{R.formatar_numero(int(m['views']))}** · {_origem(m['origem'])} · <t:{int(m['criada_em'])}:R>" + (f" · {m['fonte']}" if m["fonte"] else "") for m in metricas[:5]]
        e.add_field(name="Últimas verificações", value=_corte("\n".join(linhas), 1000), inline=False)
    else:
        e.add_field(name="Últimas verificações", value=T.CAMP_SEM_METRICA, inline=False)
    if concessao is not None:
        e.add_field(name="Kitsune concedido", value=f"até <t:{int(concessao['kitsune_ate']) // 1000}:f> · aprovado por <@{concessao['aprovado_por']}>", inline=False)
    if c["observacoes"]:
        e.add_field(name="Observações", value=_corte(c["observacoes"], 500), inline=False)
    return e


# =============================================================================================== botões e telas
class BotaoAdmin(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:div:adm:(?P<acao>aprovar|recusar|alterar):(?P<id>\d+)"):
    def __init__(self, sub_id: int, acao: str, rotulo: str = "", estilo: discord.ButtonStyle = discord.ButtonStyle.secondary, desligado: bool = False) -> None:
        super().__init__(discord.ui.Button(label=rotulo or acao, style=estilo, custom_id=f"kiza:div:adm:{acao}:{sub_id}", disabled=desligado))
        self.sub_id, self.acao = sub_id, acao

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoAdmin":  # type: ignore[override]
        return cls(int(match["id"]), match["acao"], item.label or "")

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Divulgacao")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.clicou_pedido(interaction, self.sub_id, self.acao)


class BotaoPublicar(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:div:pub:(?P<id>\d+)"):
    def __init__(self, sub_id: int, desligado: bool = False) -> None:
        super().__init__(discord.ui.Button(label=T.ADM_BOTAO_PUBLICAR, emoji="📌", style=discord.ButtonStyle.primary, custom_id=f"kiza:div:pub:{sub_id}", disabled=desligado))
        self.sub_id = sub_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoPublicar":  # type: ignore[override]
        return cls(int(match["id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Divulgacao")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.clicou_publicar(interaction, self.sub_id)


class BotaoRecompensa(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:div:rec:(?P<acao>aprovar|recusar|entregar):(?P<id>\d+)"):
    def __init__(self, campanha_id: int, acao: str, rotulo: str = "", estilo: discord.ButtonStyle = discord.ButtonStyle.secondary) -> None:
        super().__init__(discord.ui.Button(label=rotulo or acao, style=estilo, custom_id=f"kiza:div:rec:{acao}:{campanha_id}"))
        self.campanha_id, self.acao = campanha_id, acao

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoRecompensa":  # type: ignore[override]
        return cls(int(match["id"]), match["acao"], item.label or "")

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Divulgacao")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.clicou_recompensa(interaction, self.campanha_id, self.acao)


class BotaoReenviar(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:div:reenviar:(?P<id>\d+)"):
    def __init__(self, sub_id: int) -> None:
        super().__init__(discord.ui.Button(label=T.DM_BOTAO_REENVIAR, emoji="🔁", style=discord.ButtonStyle.primary, custom_id=f"kiza:div:reenviar:{sub_id}"))
        self.sub_id = sub_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoReenviar":  # type: ignore[override]
        return cls(int(match["id"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Divulgacao")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.clicou_reenviar(interaction, self.sub_id)


def view_pedido(sub_id: int, estado: str) -> discord.ui.View:
    """Botões da mensagem do pedido: decidir (enquanto espera) ou registrar a publicação (depois de aprovado)."""
    view = discord.ui.View(timeout=None)
    if estado == "aguardando_analise":
        view.add_item(BotaoAdmin(sub_id, "aprovar", T.ADM_BOTAO_APROVAR, discord.ButtonStyle.success))
        view.add_item(BotaoAdmin(sub_id, "alterar", T.ADM_BOTAO_ALTERAR, discord.ButtonStyle.secondary))
        view.add_item(BotaoAdmin(sub_id, "recusar", T.ADM_BOTAO_RECUSAR, discord.ButtonStyle.danger))
    return view


def view_publicar(sub_id: int, desligado: bool = False) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoPublicar(sub_id, desligado))
    return view


def view_recompensa(campanha_id: int, estado_rec: str) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    if estado_rec == "aguardando_aprovacao":
        view.add_item(BotaoRecompensa(campanha_id, "aprovar", T.ADM_BOTAO_REC_APROVAR, discord.ButtonStyle.success))
        view.add_item(BotaoRecompensa(campanha_id, "recusar", T.ADM_BOTAO_REC_RECUSAR, discord.ButtonStyle.danger))
    elif estado_rec == "aprovada":
        view.add_item(BotaoRecompensa(campanha_id, "entregar", T.ADM_BOTAO_ENTREGAR, discord.ButtonStyle.primary))
    return view


class PainelView(BaseView):
    """O painel fixo do canal. Botões com custom_id fixos: continuam funcionando depois de reiniciar o bot."""

    def __init__(self, cog: "Divulgacao") -> None:
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(label=T.BOTAO_ENVIAR, emoji="🔗", style=discord.ButtonStyle.success, custom_id="kiza:div:painel:link")
    async def enviar_link(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await self.cog.abrir_link(interaction)

    @discord.ui.button(label=T.BOTAO_CARGOS, emoji="🏅", style=discord.ButtonStyle.primary, custom_id="kiza:div:painel:cargos")
    async def cargos(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await self.cog.mostrar_cargos(interaction)

    @discord.ui.button(label=T.BOTAO_MEUS, emoji="📋", style=discord.ButtonStyle.secondary, custom_id="kiza:div:painel:meus")
    async def meus(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await self.cog.mostrar_meus(interaction)

    @discord.ui.button(label=T.BOTAO_REGRAS, emoji="📜", style=discord.ButtonStyle.secondary, custom_id="kiza:div:painel:regras")
    async def regras(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await self.cog.mostrar_regras(interaction)


class EscolhasView(DonoView):
    """Passo 1 do envio: plataforma e autoria (menus), depois o botão que abre o formulário."""

    def __init__(self, cog: "Divulgacao", dono_id: int) -> None:
        super().__init__(dono_id, timeout=600)
        self.cog = cog
        self.plataforma: Optional[str] = None
        self.autoria: Optional[str] = None
        self.sel_plataforma = discord.ui.Select(
            placeholder=T.ENVIO_SEL_PLATAFORMA,
            options=[discord.SelectOption(label=nome, value=chave, emoji=R.EMOJI_PLATAFORMA[chave]) for chave, nome in R.PLATAFORMAS.items()],
        )
        self.sel_autoria = discord.ui.Select(
            placeholder=T.ENVIO_SEL_AUTORIA, options=[discord.SelectOption(label=rotulo, value=chave) for chave, rotulo in R.AUTORIAS.items()]
        )
        self.botao = discord.ui.Button(label=T.ENVIO_BOTAO_PREENCHER, emoji="✏️", style=discord.ButtonStyle.success, disabled=True)
        self.sel_plataforma.callback = self._escolheu_plataforma  # type: ignore[method-assign]
        self.sel_autoria.callback = self._escolheu_autoria  # type: ignore[method-assign]
        self.botao.callback = self._abrir  # type: ignore[method-assign]
        for item in (self.sel_plataforma, self.sel_autoria, self.botao):
            self.add_item(item)

    def _atualizar(self) -> None:
        for sel, valor in ((self.sel_plataforma, self.plataforma), (self.sel_autoria, self.autoria)):
            for op in sel.options:
                op.default = op.value == valor
        self.botao.disabled = not (self.plataforma and self.autoria)

    async def _escolheu_plataforma(self, interaction: discord.Interaction) -> None:
        self.plataforma = self.sel_plataforma.values[0]
        self._atualizar()
        await interaction.response.edit_message(view=self)

    async def _escolheu_autoria(self, interaction: discord.Interaction) -> None:
        self.autoria = self.sel_autoria.values[0]
        self._atualizar()
        await interaction.response.edit_message(view=self)

    async def _abrir(self, interaction: discord.Interaction) -> None:
        if self.plataforma and self.autoria:
            await interaction.response.send_modal(DadosModal(self.cog, self.plataforma, self.autoria))


class DadosModal(discord.ui.Modal):
    """Passo 2: os dados da publicação (limite do Discord: 5 campos por formulário)."""

    def __init__(self, cog: "Divulgacao", plataforma: str, autoria: str) -> None:
        super().__init__(title=T.ENVIO_MODAL_TITULO, timeout=900)
        self.cog, self.plataforma, self.autoria = cog, plataforma, autoria
        self.usuario = discord.ui.TextInput(label=T.ENVIO_CAMPO_USUARIO, required=False, max_length=R.MAX_USUARIO + 1, placeholder="@seuperfil")
        self.legenda = discord.ui.TextInput(label=T.ENVIO_CAMPO_LEGENDA, style=discord.TextStyle.paragraph, required=True, min_length=3, max_length=R.MAX_LEGENDA)
        self.hashtags = discord.ui.TextInput(label=T.ENVIO_CAMPO_HASHTAGS, required=False, max_length=R.MAX_HASHTAGS, placeholder="#vulpus #minecraft")
        self.musica = discord.ui.TextInput(label=T.ENVIO_CAMPO_MUSICA, required=False, max_length=R.MAX_MUSICA)
        obrigatorio = autoria == "autorizada"
        self.criador = discord.ui.TextInput(
            label=(T.ENVIO_CAMPO_CRIADOR_OBRIGATORIO if obrigatorio else T.ENVIO_CAMPO_CRIADOR)[:45], required=obrigatorio, max_length=R.MAX_USUARIO + 1, placeholder="@criador"
        )
        for campo in (self.usuario, self.legenda, self.hashtags, self.musica, self.criador):
            self.add_item(campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.dados_enviados(
            interaction, self.plataforma, self.autoria, str(self.usuario.value), str(self.legenda.value), str(self.hashtags.value),
            str(self.musica.value), str(self.criador.value),
        )

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        log.exception("Erro no formulário da divulgação", exc_info=error)
        await responder(interaction, "Algo deu errado no formulário. Tente de novo. 🦊")


class ExtrasView(DonoView):
    def __init__(self, cog: "Divulgacao", dono_id: int, sub_id: int) -> None:
        super().__init__(dono_id, timeout=3600)
        self.cog, self.sub_id = cog, sub_id

    @discord.ui.button(label=T.ENVIO_BOTAO_EXTRAS, emoji="📝", style=discord.ButtonStyle.secondary)
    async def extras(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        await interaction.response.send_modal(ExtrasModal(self.cog, self.sub_id))


class ExtrasModal(discord.ui.Modal):
    def __init__(self, cog: "Divulgacao", sub_id: int) -> None:
        super().__init__(title=T.ENVIO_EXTRAS_TITULO, timeout=900)
        self.cog, self.sub_id = cog, sub_id
        self.obs = discord.ui.TextInput(label=T.ENVIO_CAMPO_OBS, style=discord.TextStyle.paragraph, required=False, max_length=R.MAX_OBS)
        self.meta = discord.ui.TextInput(label=T.ENVIO_CAMPO_META, required=False, max_length=10, placeholder="ex.: 1000")
        self.add_item(self.obs)
        self.add_item(self.meta)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.extras_enviados(interaction, self.sub_id, str(self.obs.value), str(self.meta.value))


class MotivoModal(discord.ui.Modal):
    """Motivo escrito por quem aprova (recusar, pedir alterações, recusar recompensa): fica no histórico e a pessoa lê."""

    def __init__(self, cog: "Divulgacao", tipo: str, ref_id: int, titulo: str) -> None:
        super().__init__(title=titulo[:45], timeout=600)
        self.cog, self.tipo, self.ref_id = cog, tipo, ref_id
        self.motivo = discord.ui.TextInput(label=T.ADM_MOTIVO_CAMPO, style=discord.TextStyle.paragraph, required=True, min_length=R.MOTIVO_MIN, max_length=R.MOTIVO_MAX)
        self.add_item(self.motivo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.motivo_enviado(interaction, self.tipo, self.ref_id, str(self.motivo.value))


class PublicacaoModal(discord.ui.Modal):
    def __init__(self, cog: "Divulgacao", sub_id: int) -> None:
        super().__init__(title=T.ADM_PUB_TITULO, timeout=900)
        self.cog, self.sub_id = cog, sub_id
        self.link = discord.ui.TextInput(label=T.ADM_PUB_LINK, required=True, max_length=300)
        self.data = discord.ui.TextInput(label=T.ADM_PUB_DATA[:45], required=False, max_length=20, placeholder=T.ADM_PUB_DATA_DICA)
        self.meta = discord.ui.TextInput(label=T.ADM_PUB_META[:45], required=False, max_length=10)
        self.obs = discord.ui.TextInput(label=T.ADM_PUB_OBS, style=discord.TextStyle.paragraph, required=False, max_length=R.MAX_OBS)
        for campo in (self.link, self.data, self.meta, self.obs):
            self.add_item(campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.publicacao_enviada(interaction, self.sub_id, str(self.link.value), str(self.data.value), str(self.meta.value), str(self.obs.value))


class ReenvioModal(discord.ui.Modal):
    """O participante corrige o que a equipe pediu. O arquivo que ele já mandou continua valendo."""

    def __init__(self, cog: "Divulgacao", sub: Any) -> None:
        super().__init__(title="Reenviar com ajustes", timeout=900)
        self.cog, self.sub_id, self.autoria = cog, int(sub["id"]), sub["autoria"]
        self.usuario = discord.ui.TextInput(label=T.ENVIO_CAMPO_USUARIO, required=False, max_length=R.MAX_USUARIO + 1, default=sub["usuario_plataforma"] or None)
        self.legenda = discord.ui.TextInput(label=T.ENVIO_CAMPO_LEGENDA, style=discord.TextStyle.paragraph, required=True, min_length=3, max_length=R.MAX_LEGENDA, default=sub["legenda"])
        self.hashtags = discord.ui.TextInput(label=T.ENVIO_CAMPO_HASHTAGS, required=False, max_length=R.MAX_HASHTAGS, default=sub["hashtags"] or None)
        self.musica = discord.ui.TextInput(label=T.ENVIO_CAMPO_MUSICA, required=False, max_length=R.MAX_MUSICA, default=sub["musica"] or None)
        self.criador = discord.ui.TextInput(
            label=T.ENVIO_CAMPO_CRIADOR[:45], required=sub["autoria"] == "autorizada", max_length=R.MAX_USUARIO + 1, default=sub["criador"] or None
        )
        for campo in (self.usuario, self.legenda, self.hashtags, self.musica, self.criador):
            self.add_item(campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.reenvio_enviado(
            interaction, self.sub_id, str(self.usuario.value), str(self.legenda.value), str(self.hashtags.value), str(self.musica.value), str(self.criador.value)
        )


class RegrasModal(discord.ui.Modal):
    def __init__(self, cog: "Divulgacao", atual: str) -> None:
        super().__init__(title=T.CMD_REGRAS_TITULO, timeout=900)
        self.cog = cog
        self.texto = discord.ui.TextInput(label=T.CMD_REGRAS_CAMPO[:45], style=discord.TextStyle.paragraph, required=False, max_length=4000, default=atual[:4000] or None)
        self.add_item(self.texto)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.regras_salvas(interaction, str(self.texto.value))


class MeusView(DonoView):
    """Páginas dos vídeos da própria pessoa. Os embeds já vêm prontos (montados com o id de quem clicou): nenhum botão consulta id nenhum."""

    def __init__(self, dono_id: int, embeds: list[discord.Embed]) -> None:
        super().__init__(dono_id, timeout=600)
        self.embeds, self.pagina = embeds, 0
        self._ajustar()

    def _ajustar(self) -> None:
        self.anterior.disabled = self.pagina <= 0
        self.proximo.disabled = self.pagina >= len(self.embeds) - 1

    def atual(self) -> discord.Embed:
        e = self.embeds[self.pagina]
        e.set_footer(text=T.MEUS_RODAPE.format(n=self.pagina + 1, total=len(self.embeds)))
        return e

    @discord.ui.button(label=T.MEUS_ANTERIOR, style=discord.ButtonStyle.secondary)
    async def anterior(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        self.pagina = max(0, self.pagina - 1)
        self._ajustar()
        await interaction.response.edit_message(embed=self.atual(), view=self)

    @discord.ui.button(label=T.MEUS_PROXIMO, style=discord.ButtonStyle.secondary)
    async def proximo(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        self.pagina = min(len(self.embeds) - 1, self.pagina + 1)
        self._ajustar()
        await interaction.response.edit_message(embed=self.atual(), view=self)


def exigir_aprovador():
    """Decorator de comando: só quem aprova a divulgação (conferido no servidor a cada uso)."""

    async def predicate(interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            raise app_commands.NoPrivateMessage()
        cog = interaction.client.get_cog("Divulgacao")  # type: ignore[attr-defined]
        if cog is None or not await cog.eh_aprovador(interaction.guild.id, interaction.user.id):
            raise SoAprovador()
        return True

    return app_commands.check(predicate)


# =============================================================================================== o cog
class Divulgacao(commands.Cog):
    divulgacao = app_commands.Group(name="divulgacao", description="(Aprovadores) Central de Divulgação: pedidos, campanhas e recompensas.", guild_only=True)
    recompensa = app_commands.Group(name="recompensa", description="(Aprovadores) Recompensas da Central de Divulgação.", parent=divulgacao)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.provedores: dict[str, ProvedorMetricas] = {}
        self._painel_ocupado = False

    # ------------------------------------------------------------------ vida do cog
    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoAdmin, BotaoPublicar, BotaoRecompensa, BotaoReenviar)
        if not self.provedores:
            self.provedores = provedores_configurados()
        self.rodada_loop.start()
        self.painel_loop.start()

    async def cog_unload(self) -> None:
        self.rodada_loop.cancel()
        self.painel_loop.cancel()
        for p in self.provedores.values():
            try:
                await p.fechar()
            except Exception:  # pragma: no cover
                log.warning("Erro ao fechar um provedor de métricas", exc_info=True)

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelView(self)]

    # ------------------------------------------------------------------ configuração e permissões
    async def eh_aprovador(self, guild_id: int, user_id: int) -> bool:
        """O dono do servidor, os ids do ambiente (DIVULGACAO_APROVADORES) e os de /divulgacao aprovadores. Administrador comum NÃO entra."""
        return user_id in await self.aprovadores(guild_id)

    async def aprovadores(self, guild_id: int) -> list[int]:
        ids = list(config.DIVULGACAO_APROVADORES)
        ids += R.ids_de(await self.bot.banco.get_config(guild_id, CFG_APROVADORES, "") or "")
        guild = self.bot.get_guild(guild_id)
        if guild is not None and guild.owner_id:
            ids.append(guild.owner_id)
        return list(dict.fromkeys(ids))

    async def dias(self, guild_id: int) -> int:
        return await self.bot.banco.ajuste(guild_id, "div_dias")

    async def canal_painel(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        canal_id = await self.bot.banco.get_config_int(guild.id, CFG_CANAL) or config.CANAL_DIVULGACAO_ID
        canal = guild.get_channel(canal_id) if canal_id else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def canal_admin(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        canal_id = await self.bot.banco.get_config_int(guild.id, CFG_CANAL_ADMIN)
        canal = guild.get_channel(canal_id) if canal_id else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def _so_aprovador(self, interaction: discord.Interaction, guild_id: int) -> bool:
        if await self.eh_aprovador(guild_id, interaction.user.id):
            return True
        await responder(interaction, T.SO_APROVADOR)
        return False

    async def _membro_ok(self, interaction: discord.Interaction) -> bool:
        try:
            return await checar_membro(interaction)
        except app_commands.CheckFailure as erro:
            await self.bot.tree.on_error(interaction, erro)
            return False

    # ------------------------------------------------------------------ painel fixo
    async def garantir_painel(self, guild: discord.Guild, forcar: bool = False) -> tuple[Optional[discord.Message], str]:
        """Publica o painel (ou o atualiza, ou o recria se a mensagem foi apagada). Nunca duplica: a mensagem fica guardada e é editada.
        Devolve (mensagem, 'criado' | 'atualizado' | 'ok' | 'sem_canal' | 'sem_permissao')."""
        canal = await self.canal_painel(guild)
        if canal is None:
            return None, "sem_canal"
        perms = canal.permissions_for(guild.me)
        if not (perms.view_channel and perms.send_messages and perms.embed_links):
            return None, "sem_permissao"
        banco = self.bot.banco
        await banco.div_semear(guild.id)  # a recompensa inicial já existe quando o primeiro participante clicar em Recompensas
        dias = await self.dias(guild.id)
        try:  # os cargos de Criador (degradê) são criados aqui na primeira vez, para o painel já mostrar a menção de cada um
            cargos = await CR.garantir_cargos(self.bot, guild)
        except Exception:
            log.exception("Não consegui garantir os cargos de Criador")
            cargos = {}
        e = embed_painel(dias, cargos, await self.bot.banco.ajuste(guild.id, "publicacoes_video_min"))
        assinatura = hashlib.sha1(json.dumps([VERSAO_PAINEL, e.to_dict()], sort_keys=True).encode()).hexdigest()[:16]
        msg_id = await banco.get_config_int(guild.id, f"msg_{CHAVE_PAINEL}")
        existe: Optional[discord.Message] = None
        if msg_id:
            try:
                existe = await canal.fetch_message(msg_id)
            except (discord.NotFound, discord.Forbidden):
                existe = None
        if existe is not None and not forcar and await banco.get_config(guild.id, CFG_HASH) == assinatura:
            return existe, "ok"
        arquivos = [discord.File(ARQUIVO_LOGO, filename=NOME_LOGO)] if ARQUIVO_LOGO.is_file() else None
        if arquivos is None:
            e.set_thumbnail(url=None)
        msg = await publicar_ou_editar(self.bot, guild, canal, CHAVE_PAINEL, embeds=[e], view=PainelView(self), arquivos=arquivos)
        await banco.set_config(guild.id, CFG_HASH, assinatura)
        return msg, "atualizado" if existe is not None else "criado"

    @tasks.loop(minutes=30)
    async def painel_loop(self) -> None:
        """De vez em quando confere se o painel ainda existe e está em dia (reiniciar o bot NÃO cria outro: só edita ou recria se sumiu)."""
        for guild in self.bot.guilds:
            try:
                await self.garantir_painel(guild)
            except discord.HTTPException:
                log.warning("Não consegui conferir o painel da divulgação em %s", guild.id, exc_info=True)
            except Exception:
                log.exception("Erro ao conferir o painel da divulgação")

    @painel_loop.before_loop
    async def _antes_do_painel(self) -> None:
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent) -> None:
        """Apagaram o painel: recria na hora."""
        if payload.guild_id is None:
            return
        guard = await self.bot.banco.get_config_int(payload.guild_id, f"msg_{CHAVE_PAINEL}")
        if guard != payload.message_id or self._painel_ocupado:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        self._painel_ocupado = True
        try:
            await self.garantir_painel(guild, forcar=True)
        except Exception:
            log.warning("Não consegui recriar o painel apagado", exc_info=True)
        finally:
            self._painel_ocupado = False

    # ------------------------------------------------------------------ botões do painel
    async def mostrar_regras(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        texto = await self.bot.banco.get_config(gid, CFG_REGRAS, None)
        await responder(interaction, embed=embed_regras(texto, await self.dias(gid), await self.bot.banco.ajuste(gid, "publicacoes_video_min")))

    async def abrir_link(self, interaction: discord.Interaction) -> None:
        """O botão "Enviar link": abre o formulário e entrega o link ao cog que baixa e compartilha."""
        pub = self.bot.get_cog("PublicacaoVideo")
        if pub is None:
            await responder(interaction, "Esse recurso está indisponível agora. 🦊")
            return
        from cogs.publicacao_video import LinkModal

        await interaction.response.send_modal(LinkModal(pub))

    async def mostrar_cargos(self, interaction: discord.Interaction) -> None:
        """Os cargos de Criador e o que a pessoa já tem (só ela vê)."""
        guild, membro = interaction.guild, interaction.user
        if guild is None or not isinstance(membro, discord.Member):
            return
        cargos = await CR.garantir_cargos(self.bot, guild)
        plats = await self.bot.banco.criador_plataformas(guild.id, membro.id)
        devidos = set(CR.cargos_devidos(plats))
        linhas = []
        for c in CR.CARGOS:
            role = cargos.get(c.chave)
            tem = role is not None and role in membro.roles
            marca = T.CARGOS_PRIVADO_TEM if tem else T.CARGOS_PRIVADO_FALTA
            linhas.append(f"{marca} {c.emoji} {role.mention if role is not None else c.nome} · {c.como}")
        corpo = "\n".join(linhas)
        if not plats:
            corpo += "\n\n" + T.CARGOS_PRIVADO_SEM
        elif devidos:
            corpo += "\n\n" + ("Redes dos seus vídeos: " + ", ".join(CR.ROTULOS.get(p, p) for p in sorted(plats)))
        await responder(interaction, embed=criar_embed(T.CARGOS_PRIVADO_TITULO, corpo, config.COR_INFO))

    async def mostrar_premios(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        banco = self.bot.banco
        await banco.div_semear(gid)
        recompensas = list(await banco.div_recompensas(gid))
        suas = {"previstas": 0, "aguardando": 0, "entregues": 0}
        for c in await banco.div_campanhas_do_usuario(gid, interaction.user.id):  # só as dela
            suas["previstas"] += c["estado_recompensa"] == "prevista"
            suas["aguardando"] += c["estado_recompensa"] in ("aguardando_aprovacao", "aprovada")
            suas["entregues"] += c["estado_recompensa"] == "entregue"
        await responder(interaction, embed=embed_premios(recompensas, await self.dias(gid), suas))

    async def mostrar_meus(self, interaction: discord.Interaction) -> None:
        """SÓ as campanhas e pedidos de quem clicou: a consulta usa interaction.user.id, nunca um id vindo da interface."""
        gid, uid = interaction.guild_id or 0, interaction.user.id
        banco = self.bot.banco
        agora = agora_s()
        videos = await banco.criador_videos(gid, uid, 8)
        embeds: list[discord.Embed] = []
        if videos:
            linhas = [
                T.VIDEOS_LINHA.format(emoji=CR.POR_CHAVE.get(v["plataforma"], CR.POR_CHAVE["criador"]).emoji, titulo=(v["titulo"] or "Vídeo")[:70].replace("]", ")").replace("[", "("), url=v["url"], quando=int(v["criado_em"]))
                for v in videos
            ]
            embeds.append(criar_embed(T.VIDEOS_TITULO, "\n".join(linhas), config.COR_PRINCIPAL))
        embeds += [embed_campanha_usuario(c, agora) for c in await banco.div_campanhas_do_usuario(gid, uid)]  # campanhas do fluxo antigo, se ela tem
        embeds += [embed_pedido_usuario(s) for s in await banco.div_subs_do_usuario(gid, uid) if s["estado"] != "publicada"]
        if not embeds:
            await responder(interaction, T.VIDEOS_VAZIO)
            return
        view = MeusView(uid, embeds[:50])
        await responder(interaction, embed=view.atual(), view=view)

    # ------------------------------------------------------------------ envio: passo 1 e 2
    async def iniciar_envio(self, interaction: discord.Interaction) -> None:
        if not await self._membro_ok(interaction):
            return
        await responder(interaction, T.ENVIO_ESCOLHA, view=EscolhasView(self, interaction.user.id))

    async def dados_enviados(
        self, interaction: discord.Interaction, plataforma: str, autoria: str, usuario: str, legenda: str, hashtags: str, musica: str, criador: str
    ) -> None:
        if plataforma not in R.PLATAFORMAS or autoria not in R.AUTORIAS or interaction.guild_id is None:
            await responder(interaction, T.ENVIO_SEM_RASCUNHO)
            return
        legenda_limpa = R.limpar_multilinha(legenda, R.MAX_LEGENDA)
        if len(legenda_limpa) < 3:
            await responder(interaction, T.ENVIO_LEGENDA_CURTA)
            return
        usuario_limpo = R.normalizar_arroba(usuario) if usuario.strip() else ""
        if usuario.strip() and not usuario_limpo:
            await responder(interaction, T.ENVIO_USUARIO_INVALIDO)
            return
        criador_limpo = R.normalizar_arroba(criador) if criador.strip() else ""
        if criador.strip() and not criador_limpo:
            await responder(interaction, T.ENVIO_CRIADOR_INVALIDO)
            return
        if autoria == "autorizada" and not criador_limpo:
            await responder(interaction, T.ENVIO_CRIADOR_OBRIGATORIO)
            return
        sub_id = await self.bot.banco.div_rascunho_salvar(
            interaction.guild_id, interaction.user.id, str(interaction.user),
            {"plataforma": plataforma, "autoria": autoria, "usuario_plataforma": usuario_limpo.lstrip("@"), "legenda": legenda_limpa,
             "hashtags": R.normalizar_hashtags(hashtags), "musica": R.limpar_linha(musica, R.MAX_MUSICA), "criador": criador_limpo},
        )
        await responder(interaction, T.ENVIO_DADOS_OK, view=ExtrasView(self, interaction.user.id, sub_id))

    async def extras_enviados(self, interaction: discord.Interaction, sub_id: int, obs: str, meta: str) -> None:
        meta_n = 0
        if meta.strip():
            lida = R.parse_numero(meta)
            if lida is None:
                await responder(interaction, T.ENVIO_META_INVALIDA)
                return
            meta_n = lida
        ok = await self.bot.banco.div_rascunho_atualizar(sub_id, interaction.user.id, observacoes=R.limpar_multilinha(obs, R.MAX_OBS), meta_desejada=meta_n)
        await responder(interaction, T.ENVIO_EXTRAS_OK if ok else T.ENVIO_SEM_RASCUNHO)

    # ------------------------------------------------------------------ envio: passo 3 (/divulgar)
    @app_commands.command(name="divulgar", description="Anexe o vídeo do pedido que você preparou na Central de Divulgação.")
    @app_commands.describe(
        arquivo="O vídeo (mp4, mov, m4v ou webm)", link="Link https do vídeo, se for grande demais para o Discord", capa="Imagem de capa (opcional)"
    )
    @app_commands.guild_only()
    async def divulgar(
        self, interaction: discord.Interaction, arquivo: Optional[discord.Attachment] = None, link: Optional[str] = None, capa: Optional[discord.Attachment] = None
    ) -> None:
        if not await self._membro_ok(interaction):
            return
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        banco = self.bot.banco
        sub = await banco.div_rascunho_de(guild.id, interaction.user.id)
        if sub is None:
            await interaction.followup.send(T.ENVIO_SEM_RASCUNHO, ephemeral=True)
            return
        pendentes, por_dia = await banco.ajuste(guild.id, "div_max_pendentes"), await banco.ajuste(guild.id, "div_max_por_dia")
        barrado = await banco.div_pode_enviar(guild.id, interaction.user.id, pendentes, por_dia)
        if barrado:
            await interaction.followup.send(self._texto_limite(barrado, pendentes, por_dia), ephemeral=True)
            return
        link_ok = ""
        if link and link.strip():
            link_ok = R.validar_link_do_arquivo(link)
            if not link_ok:
                await interaction.followup.send(T.ENVIO_LINK_INVALIDO, ephemeral=True)
                return
        if arquivo is None and not link_ok:
            await interaction.followup.send(T.ENVIO_SEM_ARQUIVO, ephemeral=True)
            return
        dados: bytes = b""
        nome = ""
        if arquivo is not None:
            if not R.arquivo_de_video_ok(arquivo.filename, arquivo.content_type):
                await interaction.followup.send(T.ENVIO_ARQUIVO_INVALIDO, ephemeral=True)
                return
            limite = await self._limite_de_arquivo(guild)
            if arquivo.size > limite:
                await interaction.followup.send(T.ENVIO_ARQUIVO_GRANDE.format(tamanho=_tam(arquivo.size), limite=_tam(limite)), ephemeral=True)
                return
            nome = R.nome_de_arquivo_seguro(arquivo.filename)
        capa_dados, capa_nome = b"", ""
        if capa is not None:
            if not R.arquivo_de_imagem_ok(capa.filename, capa.content_type) or capa.size > R.MAX_CAPA_BYTES:
                await interaction.followup.send(T.ENVIO_CAPA_INVALIDA, ephemeral=True)
                return
            capa_nome = R.nome_de_arquivo_seguro(capa.filename, "capa.png")
        try:
            if arquivo is not None:
                dados = await arquivo.read()
            if capa is not None:
                capa_dados = await capa.read()
        except (discord.HTTPException, discord.NotFound):
            await interaction.followup.send(T.ENVIO_FALHA_LER, ephemeral=True)
            return
        resultado, linha = await banco.div_enviar(
            int(sub["id"]), interaction.user.id, nome or "(link)", len(dados), link_ok, capa_nome, pendentes, por_dia
        )
        if resultado != "ok":
            texto = T.ENVIO_SEM_RASCUNHO if resultado == "sem_rascunho" else self._texto_limite(resultado, pendentes, por_dia)
            await interaction.followup.send(texto, ephemeral=True)
            return
        try:
            situacao = await self.encaminhar(guild, linha, dados, nome, capa_dados, capa_nome, arquivo.url if arquivo is not None else "")
        except Exception:
            log.exception("Falha ao entregar um pedido da divulgação à equipe")
            situacao = "erro"
        if situacao in ("sem_destino", "erro"):
            await banco.div_desfazer_envio(int(linha["id"]))
            await interaction.followup.send(T.ENVIO_SEM_DESTINO if situacao == "sem_destino" else T.ENVIO_FALHA_ENCAMINHAR, ephemeral=True)
            return
        texto = T.ENVIO_OK.format(id=linha["id"])
        if situacao == "arquivo_perdido":
            texto += T.ENVIO_AVISO_ARQUIVO_PERDIDO
        await interaction.followup.send(texto, ephemeral=True)

    @staticmethod
    def _texto_limite(resultado: str, pendentes: int, por_dia: int) -> str:
        if resultado == "limite_pendentes":
            return T.ENVIO_LIMITE_PENDENTES.format(n=pendentes)
        if resultado == "limite_dia":
            return T.ENVIO_LIMITE_DIA.format(n=por_dia)
        return T.ENVIO_SEM_RASCUNHO

    async def _limite_de_arquivo(self, guild: discord.Guild) -> int:
        """Tamanho máximo aceito: o ajuste do servidor, limitado pelo que o Discord deixa o bot re-enviar (canal da equipe ou mensagem privada)."""
        ajuste = await self.bot.banco.ajuste(guild.id, "div_max_mb") * MIB
        teto = guild.filesize_limit - 4096 if await self.canal_admin(guild) is not None else min(LIMITE_DM, guild.filesize_limit - 4096)
        return max(1, min(ajuste, teto))

    # ------------------------------------------------------------------ entrega do pedido a quem aprova
    async def _destinos(self, guild: discord.Guild) -> list[discord.abc.Messageable]:
        """Canal privado da equipe (se configurado e de fato privado) ou a mensagem privada de cada aprovador. NUNCA um canal público."""
        canal = await self.canal_admin(guild)
        if canal is not None:
            if canal.permissions_for(guild.default_role).view_channel:
                log.warning("O canal da equipe da divulgação (%s) é visível para todos: usando mensagens privadas", canal.id)
            else:
                return [canal]
        destinos: list[discord.abc.Messageable] = []
        for uid in await self.aprovadores(guild.id):
            usuario: Any = guild.get_member(uid)
            if usuario is None:
                try:
                    usuario = await self.bot.fetch_user(uid)
                except discord.HTTPException:
                    continue
            if not getattr(usuario, "bot", False):
                destinos.append(usuario)
        return destinos

    async def _enviar_aprovadores(
        self, guild: discord.Guild, *, content: Optional[str] = None, embeds: Optional[list[discord.Embed]] = None, view: Optional[discord.ui.View] = None,
        arquivos: Optional[list[tuple[bytes, str]]] = None, referencia: Optional[discord.Message] = None,
    ) -> Optional[discord.Message]:
        """Manda para o destino privado. Devolve a primeira mensagem enviada (None se não havia para quem mandar ou se tudo falhou)."""
        primeira: Optional[discord.Message] = None
        for destino in await self._destinos(guild):
            kwargs: dict[str, Any] = {"allowed_mentions": discord.AllowedMentions.none()}
            if content:
                kwargs["content"] = content
            if embeds:
                kwargs["embeds"] = embeds
            if view is not None:
                kwargs["view"] = view
            if arquivos:
                kwargs["files"] = [discord.File(io.BytesIO(dados), filename=nome) for dados, nome in arquivos]
            if referencia is not None and getattr(destino, "id", None) == getattr(referencia.channel, "id", None):
                kwargs["reference"] = referencia.to_reference(fail_if_not_exists=False)
            try:
                msg = await destino.send(**kwargs)
            except discord.HTTPException as erro:
                if arquivos and erro.status == 413:  # arquivo grande demais para esse destino: manda sem ele
                    kwargs.pop("files", None)
                    try:
                        msg = await destino.send(**kwargs)
                    except discord.HTTPException:
                        continue
                else:
                    log.warning("Não consegui mandar uma mensagem da divulgação a um aprovador", exc_info=True)
                    continue
            if primeira is None:
                primeira = msg
        return primeira

    async def encaminhar(
        self, guild: discord.Guild, sub: Any, dados: bytes, nome: str, capa: bytes, capa_nome: str, url_arquivo: str = ""
    ) -> str:
        """Entrega o pedido completo (com o arquivo) para quem aprova. Devolve 'ok', 'arquivo_perdido', 'sem_destino' ou 'erro'."""
        arquivos = [(dados, nome)] if dados else []
        if capa:
            arquivos.append((capa, capa_nome))
        e = embed_pedido(sub)
        perdido = False
        if dados:
            tamanho_total = len(dados) + len(capa)
            destinos = await self._destinos(guild)
            if destinos and tamanho_total > min(guild.filesize_limit, LIMITE_DM if await self.canal_admin(guild) is None else guild.filesize_limit):
                perdido = True
                arquivos = []
                e.add_field(name="Arquivo (link temporário do Discord)", value=_corte(url_arquivo or "—", 900), inline=False)
        msg = await self._enviar_aprovadores(guild, embeds=[e], view=view_pedido(int(sub["id"]), "aguardando_analise"), arquivos=arquivos or None)
        if msg is None:
            return "sem_destino" if not await self._destinos(guild) else "erro"
        await self.bot.banco.div_admin_msg(int(sub["id"]), msg.channel.id, msg.id)
        return "arquivo_perdido" if perdido else "ok"

    async def _msg_do_pedido(self, sub: Any) -> Optional[discord.Message]:
        if not int(sub["admin_msg_id"]):
            return None
        try:
            canal = self.bot.get_channel(int(sub["admin_canal_id"])) or await self.bot.fetch_channel(int(sub["admin_canal_id"]))
            return await canal.fetch_message(int(sub["admin_msg_id"]))  # type: ignore[union-attr]
        except (discord.HTTPException, AttributeError):
            return None

    def _link_da_msg(self, sub: Any) -> str:
        canal = self.bot.get_channel(int(sub["admin_canal_id"]))
        guild_id = getattr(getattr(canal, "guild", None), "id", None)
        return f"https://discord.com/channels/{guild_id or '@me'}/{sub['admin_canal_id']}/{sub['admin_msg_id']}" if int(sub["admin_msg_id"]) else ""

    # ------------------------------------------------------------------ mensagens para o participante
    async def _dm(self, user_id: int, *, content: Optional[str] = None, view: Optional[discord.ui.View] = None) -> bool:
        try:
            usuario = self.bot.get_user(user_id) or await self.bot.fetch_user(user_id)
            kwargs: dict[str, Any] = {"content": content, "allowed_mentions": discord.AllowedMentions.none()}
            if view is not None:
                kwargs["view"] = view
            await usuario.send(**kwargs)
            return True
        except (discord.Forbidden, discord.NotFound, discord.HTTPException):
            return False

    # ------------------------------------------------------------------ decisão sobre o pedido
    async def clicou_pedido(self, interaction: discord.Interaction, sub_id: int, acao: str) -> None:
        sub = await self.bot.banco.div_sub(sub_id)
        if sub is None:
            await responder(interaction, T.ADM_SEM_MSG)
            return
        if not await self._so_aprovador(interaction, int(sub["guild_id"])):
            return
        if acao == "aprovar":
            await self.decidir(interaction, sub_id, "aprovada", "")
        elif acao == "recusar":
            await interaction.response.send_modal(MotivoModal(self, "recusar", sub_id, T.ADM_MOTIVO_TITULO_RECUSAR))
        elif acao == "alterar":
            await interaction.response.send_modal(MotivoModal(self, "alterar", sub_id, T.ADM_MOTIVO_TITULO_ALTERAR))

    async def motivo_enviado(self, interaction: discord.Interaction, tipo: str, ref_id: int, motivo: str) -> None:
        if tipo == "recusar":
            await self.decidir(interaction, ref_id, "recusada", motivo)
        elif tipo == "alterar":
            await self.decidir(interaction, ref_id, "alteracoes_solicitadas", motivo)
        elif tipo == "rec_recusar":
            await self.decidir_recompensa(interaction, ref_id, False, motivo)

    async def decidir(self, interaction: discord.Interaction, sub_id: int, novo: str, motivo: str) -> None:
        """Aprovar, recusar ou pedir alterações. O banco confere o estado de agora (clique repetido não faz nada) e registra na auditoria."""
        banco = self.bot.banco
        sub0 = await banco.div_sub(sub_id)
        if sub0 is None or not await self._so_aprovador(interaction, int(sub0["guild_id"])):
            return
        ok, erro, sub = await banco.div_decidir_sub(sub_id, novo, interaction.user.id, motivo)
        if not ok:
            texto = T.ADM_JA_DECIDIDO.format(estado=R.ESTADOS_SUBMISSAO.get(sub["estado"], sub["estado"])) if sub is not None and erro in ("transicao", "mesmo_estado") else (
                T.CAMP_REC_ERROS["falta_motivo"] if erro == "falta_motivo" else T.ADM_SEM_MSG)
            await responder(interaction, texto)
            return
        guild = self.bot.get_guild(int(sub["guild_id"]))
        dias = await self.dias(int(sub["guild_id"]))
        cor = {"aprovada": config.COR_OK, "recusada": config.COR_ERRO, "alteracoes_solicitadas": config.COR_AVISO}[novo]
        e = embed_pedido(sub, cor=cor)
        e.description = T.ADM_ESTADO_ARQUIVADO.format(estado=R.ESTADOS_SUBMISSAO[novo], ator=interaction.user.id, quando=int(sub["decidido_em"]))
        msg = interaction.message or await self._msg_do_pedido(sub)
        if msg is not None:
            try:
                await msg.edit(embeds=[e] + msg.embeds[1:], view=view_pedido(sub_id, novo))
            except discord.HTTPException:
                log.warning("Não consegui atualizar a mensagem do pedido %s", sub_id, exc_info=True)
        await responder(interaction, T.ADM_DECISAO_OK.format(id=sub_id, estado=R.ESTADOS_SUBMISSAO[novo]))
        # avisa a pessoa, em privado
        if novo == "aprovada":
            await self._dm(int(sub["user_id"]), content=T.DM_APROVADO.format(id=sub_id, dias=dias))
            if guild is not None:
                await self._enviar_aprovadores(guild, embeds=embeds_kit(sub, dias, self._link_da_msg(sub)), view=view_publicar(sub_id), referencia=msg)
        elif novo == "recusada":
            await self._dm(int(sub["user_id"]), content=T.DM_RECUSADO.format(id=sub_id, motivo=sub["motivo"]))
        else:
            await self._dm(int(sub["user_id"]), content=T.DM_ALTERACOES.format(id=sub_id, motivo=sub["motivo"]), view=_view_reenviar(sub_id))

    # ------------------------------------------------------------------ reenvio (alterações pedidas)
    async def clicou_reenviar(self, interaction: discord.Interaction, sub_id: int) -> None:
        sub = await self.bot.banco.div_sub(sub_id)
        if sub is None or int(sub["user_id"]) != interaction.user.id:  # só o dono do pedido
            await responder(interaction, T.SO_DO_DONO_DO_PEDIDO)
            return
        if sub["estado"] != "alteracoes_solicitadas":
            await responder(interaction, T.ADM_JA_DECIDIDO.format(estado=R.ESTADOS_SUBMISSAO.get(sub["estado"], sub["estado"])))
            return
        await interaction.response.send_modal(ReenvioModal(self, sub))

    async def reenvio_enviado(self, interaction: discord.Interaction, sub_id: int, usuario: str, legenda: str, hashtags: str, musica: str, criador: str) -> None:
        banco = self.bot.banco
        sub = await banco.div_sub(sub_id)
        if sub is None or int(sub["user_id"]) != interaction.user.id:
            await responder(interaction, T.SO_DO_DONO_DO_PEDIDO)
            return
        legenda_limpa = R.limpar_multilinha(legenda, R.MAX_LEGENDA)
        usuario_limpo = R.normalizar_arroba(usuario) if usuario.strip() else ""
        criador_limpo = R.normalizar_arroba(criador) if criador.strip() else ""
        if len(legenda_limpa) < 3:
            await responder(interaction, T.ENVIO_LEGENDA_CURTA)
            return
        if (usuario.strip() and not usuario_limpo) or (criador.strip() and not criador_limpo):
            await responder(interaction, T.ENVIO_USUARIO_INVALIDO)
            return
        if sub["autoria"] == "autorizada" and not criador_limpo:
            await responder(interaction, T.ENVIO_CRIADOR_OBRIGATORIO)
            return
        ok, erro, nova = await banco.div_reenviar(
            sub_id, interaction.user.id,
            {"usuario_plataforma": usuario_limpo.lstrip("@"), "legenda": legenda_limpa, "hashtags": R.normalizar_hashtags(hashtags),
             "musica": R.limpar_linha(musica, R.MAX_MUSICA), "criador": criador_limpo},
        )
        if not ok:
            await responder(interaction, T.ADM_JA_DECIDIDO.format(estado=R.ESTADOS_SUBMISSAO.get(sub["estado"], sub["estado"])))
            return
        guild = self.bot.get_guild(int(nova["guild_id"]))
        msg = await self._msg_do_pedido(nova)
        if msg is not None:
            try:
                await msg.edit(embeds=[embed_pedido(nova, T.ADM_REENVIO.format(id=sub_id, rev=nova["revisoes"]))] + msg.embeds[1:], view=view_pedido(sub_id, "aguardando_analise"))
            except discord.HTTPException:
                log.warning("Não consegui atualizar o pedido reenviado %s", sub_id, exc_info=True)
        if guild is not None:
            await self._enviar_aprovadores(guild, content=T.ADM_REENVIO.format(id=sub_id, rev=nova["revisoes"]), referencia=msg)
        await responder(interaction, f"🔁 Reenviado! O pedido **#{sub_id}** voltou para a análise.")

    # ------------------------------------------------------------------ publicação e campanha
    async def clicou_publicar(self, interaction: discord.Interaction, sub_id: int) -> None:
        sub = await self.bot.banco.div_sub(sub_id)
        if sub is None:
            await responder(interaction, T.ADM_PUB_ERROS["inexistente"])
            return
        if not await self._so_aprovador(interaction, int(sub["guild_id"])):
            return
        await interaction.response.send_modal(PublicacaoModal(self, sub_id))

    async def publicacao_enviada(self, interaction: discord.Interaction, sub_id: int, link: str, data: str, meta: str, obs: str) -> None:
        await self.registrar_publicacao(interaction, sub_id, link, data, meta, obs, None)

    async def registrar_publicacao(
        self, interaction: discord.Interaction, sub_id: int, link: str, data: str, meta: str, obs: str, recompensa_id: Optional[int]
    ) -> None:
        banco = self.bot.banco
        sub = await banco.div_sub(sub_id)
        if sub is None:
            await responder(interaction, T.ADM_PUB_ERROS["inexistente"])
            return
        if not await self._so_aprovador(interaction, int(sub["guild_id"])):
            return
        valido = R.validar_link(link, sub["plataforma"])
        if valido is None:
            await responder(interaction, T.ADM_PUB_LINK_INVALIDO.format(plataforma=R.PLATAFORMAS.get(sub["plataforma"], sub["plataforma"])))
            return
        agora = agora_s()
        quando, erro_data = R.parse_data_br(data, agora)
        if quando is None:
            await responder(interaction, T.ADM_PUB_DATA_ERROS[erro_data])
            return
        meta_n = 0
        if meta.strip():
            lida = R.parse_numero(meta)
            if lida is None:
                await responder(interaction, T.ADM_PUB_META_INVALIDA)
                return
            meta_n = lida
        gid = int(sub["guild_id"])
        await banco.div_semear(gid)
        if recompensa_id is None:
            recompensa_id = await banco.get_config_int(gid, CFG_REC_PADRAO) or 0
            rec = await banco.div_recompensa(recompensa_id) if recompensa_id else None
            if rec is None or not int(rec["ativa"]):
                recompensa_id = 0
        plataforma, url, video_id = valido
        ok, erro, camp = await banco.div_registrar_publicacao(sub_id, interaction.user.id, url, plataforma, video_id, quando, meta_n, recompensa_id, obs, await self.dias(gid))
        if not ok:
            await responder(interaction, T.ADM_PUB_ERROS.get(erro, T.ADM_PUB_ERROS["inexistente"]))
            return
        meta_txt = R.formatar_numero(int(camp["meta_views"])) if int(camp["meta_views"]) else T.SEM_META
        texto = T.ADM_PUB_OK.format(
            id=camp["id"], plataforma=R.PLATAFORMAS.get(plataforma, plataforma), inicio=int(camp["inicio"]), fim=int(camp["fim"]), dias=await self.dias(gid),
            meta=meta_txt, recompensa=_recompensa_texto(camp),
        )
        if camp["estado"] == "aguardando_recompensa":
            texto += T.ADM_PUB_OK_IMEDIATA
        await responder(interaction, texto)
        if interaction.message is not None:  # tira o botão "Registrar publicação" do kit
            try:
                await interaction.message.edit(view=view_publicar(sub_id, desligado=True))
            except discord.HTTPException:
                pass
        await self._dm(int(sub["user_id"]), content=T.DM_PUBLICADO.format(
            id=sub_id, url=url, inicio=int(camp["inicio"]), fim=int(camp["fim"]), dias=await self.dias(gid), meta=meta_txt, recompensa=_recompensa_texto(camp)))
        if camp["estado"] == "aguardando_recompensa":
            await self.notificar_meta(camp, ao_publicar=True)

    # ------------------------------------------------------------------ métricas, meta e recompensa
    async def aplicar_metrica(
        self, campanha_id: int, views: int, origem: str, fonte: str, responsavel_id: int = 0, reavaliar: bool = False
    ) -> dict[str, Any]:
        resultado = await self.bot.banco.div_registrar_metrica(campanha_id, views, origem, fonte, responsavel_id, reavaliar=reavaliar)
        if resultado["ok"] and resultado["meta_atingida"]:
            await self.notificar_meta(resultado["campanha"])
        return resultado

    async def notificar_meta(self, camp: Any, ao_publicar: bool = False) -> bool:
        """Avisa quem aprova UMA vez (a marca é tomada ANTES, então dois caminhos ao mesmo tempo não duplicam) e a pessoa, em privado."""
        banco = self.bot.banco
        guild = self.bot.get_guild(int(camp["guild_id"]))
        if guild is None or not await banco.div_marcar_aviso_meta(int(camp["id"])):
            return False
        recompensa = _recompensa_texto(camp)
        descricao = (T.CAMP_AO_PUBLICAR_DESC.format(user=camp["user_id"], recompensa=recompensa) if ao_publicar else T.CAMP_META_ATINGIDA_DESC.format(
            user=camp["user_id"], views=R.formatar_numero(int(camp["views_max"])), meta=R.formatar_numero(int(camp["meta_views"])),
            plataforma=R.PLATAFORMAS.get(camp["plataforma"], camp["plataforma"]), recompensa=recompensa))
        e = criar_embed(T.CAMP_META_ATINGIDA_TITULO.format(id=camp["id"]), descricao, config.COR_OK)
        e.add_field(name="Link", value=camp["url"], inline=False)
        enviada = await self._enviar_aprovadores(guild, embeds=[e], view=view_recompensa(int(camp["id"]), "aguardando_aprovacao"))
        if enviada is None:
            await banco.div_desmarcar_aviso_meta(int(camp["id"]))  # ninguém recebeu: tenta de novo na próxima rodada
            return False
        if not ao_publicar:
            await self._dm(int(camp["user_id"]), content=T.DM_META.format(id=camp["id"], views=R.formatar_numero(int(camp["views_max"]))))
        return True

    async def clicou_recompensa(self, interaction: discord.Interaction, campanha_id: int, acao: str) -> None:
        camp = await self.bot.banco.div_campanha(campanha_id)
        if camp is None:
            await responder(interaction, T.CAMP_REC_ERROS["inexistente"])
            return
        if not await self._so_aprovador(interaction, int(camp["guild_id"])):
            return
        if acao == "recusar":
            await interaction.response.send_modal(MotivoModal(self, "rec_recusar", campanha_id, T.ADM_MOTIVO_TITULO_REC))
        elif acao == "aprovar":
            await self.decidir_recompensa(interaction, campanha_id, True, "")
        elif acao == "entregar":
            await self.entregar_pendente(interaction, campanha_id)

    async def decidir_recompensa(self, interaction: discord.Interaction, campanha_id: int, aprovar: bool, motivo: str) -> None:
        banco = self.bot.banco
        camp0 = await banco.div_campanha(campanha_id)
        if camp0 is None or not await self._so_aprovador(interaction, int(camp0["guild_id"])):
            return
        r = await banco.div_decidir_recompensa(campanha_id, aprovar, interaction.user.id, motivo)
        if not r["ok"]:
            await responder(interaction, T.CAMP_REC_ERROS.get(r["erro"], T.CAMP_REC_ERROS["estado_invalido"]))
            return
        camp = r["campanha"]
        if not aprovar:
            await self._fechar_botoes_recompensa(interaction, camp)
            await responder(interaction, T.CAMP_REC_DECISAO_OK.format(id=campanha_id, estado=R.ESTADOS_RECOMPENSA["recusada"]))
            await self._dm(int(camp["user_id"]), content=T.DM_REC_RECUSADA.format(id=campanha_id, motivo=motivo))
            return
        ok, detalhe = await self.entregar(camp, r["concessao"])
        await self._fechar_botoes_recompensa(interaction, camp, entrega_pendente=not ok)
        if ok:
            await responder(interaction, T.CAMP_REC_ENTREGA_OK.format(recompensa=camp["recompensa_nome"], user=camp["user_id"], ate=int(r["concessao"]["kitsune_ate"]) // 1000))
        else:
            await responder(interaction, T.CAMP_REC_ENTREGA_FALHOU.format(motivo=detalhe))

    async def _fechar_botoes_recompensa(self, interaction: discord.Interaction, camp: Any, entrega_pendente: bool = False) -> None:
        msg = interaction.message
        if msg is None:
            return
        try:
            await msg.edit(view=view_recompensa(int(camp["id"]), "aprovada" if entrega_pendente else "nenhuma"))
        except discord.HTTPException:
            pass

    async def entregar_pendente(self, interaction: discord.Interaction, campanha_id: int) -> None:
        banco = self.bot.banco
        camp = await banco.div_campanha(campanha_id)
        conc = await banco.div_concessao(campanha_id)
        if camp is None or conc is None or camp["estado_recompensa"] != "aprovada":
            await responder(interaction, T.CMD_ENTREGAR_NADA)
            return
        if not await self._so_aprovador(interaction, int(camp["guild_id"])):
            return
        ok, detalhe = await self.entregar(camp, conc)
        await self._fechar_botoes_recompensa(interaction, camp, entrega_pendente=not ok)
        await responder(interaction, T.CAMP_REC_ENTREGA_OK.format(recompensa=camp["recompensa_nome"], user=camp["user_id"], ate=int(conc["kitsune_ate"]) // 1000) if ok
                        else T.CAMP_REC_ENTREGA_FALHOU.format(motivo=detalhe))

    async def entregar(self, camp: Any, concessao: Any) -> tuple[bool, str]:
        """Põe o Kitsune acumulado na conta (cargo no Discord e selo, que o jogo recebe na próxima sincronização) e SÓ ENTÃO marca a campanha
        como premiada. Se falhar, a recompensa fica 'aprovada' e o dono manda tentar de novo (nada duplica: o prazo já está gravado)."""
        banco = self.bot.banco
        guild = self.bot.get_guild(int(camp["guild_id"]))
        if guild is None:
            return False, "servidor indisponível"
        try:
            ate = int(concessao["kitsune_ate"])
            membro = guild.get_member(int(camp["user_id"]))
            vinculo = await banco.mc_vinculo_de_usuario(guild.id, int(camp["user_id"]))
            nome_mc = vinculo["mc_nome"] if vinculo is not None else (membro.display_name if membro else str(camp["user_id"]))
            ponte = self.bot.get_cog("Ponte")
            if ponte is not None:
                await ponte.receber_kitsune(guild.id, int(camp["user_id"]), nome_mc, True, ate)  # type: ignore[attr-defined]
            else:  # sem a ponte do Minecraft: guarda o prazo e põe o cargo direto
                await banco.mc_kitsune_registrar(guild.id, int(camp["user_id"]), True, ate)
                cargo = guild.get_role(await banco.get_config_int(guild.id, "cargo_kitsune") or config.CARGO_KITSUNE_PADRAO)
                if membro is not None and cargo is not None and cargo not in membro.roles and await banco.kitsune_perdido_de(guild.id, int(camp["user_id"])) is None:
                    await membro.add_roles(cargo, reason="Kitsune ganho na Central de Divulgação")
        except Exception as erro:
            log.exception("Falha ao entregar a recompensa da campanha %s", camp["id"])
            return False, type(erro).__name__
        tag_dada = False
        try:  # a tag de influencer é um bônus: se falhar (cargo acima da Kiza, por exemplo), o Kitsune já entregue não é desfeito
            id_tag = await banco.get_config_int(guild.id, CFG_CARGO_INFLUENCER)
            tag = guild.get_role(id_tag) if id_tag else None
            if membro is not None and tag is not None and tag not in membro.roles:
                await membro.add_roles(tag, reason="Vídeo de sucesso na Central de Divulgação")
            tag_dada = tag is not None and membro is not None and tag in membro.roles
        except Exception:
            log.exception("Falha ao dar a tag de influencer (campanha %s)", camp["id"])
        if await banco.div_concessao_aplicada(int(camp["id"])):
            await self._dm(int(camp["user_id"]), content=T.DM_PREMIADO.format(
                id=camp["id"], recompensa=camp["recompensa_nome"], extra=T.DM_PREMIADO_KITSUNE.format(ate=ate // 1000) + (T.DM_PREMIADO_TAG if tag_dada else "")))
        return True, ""

    async def _avisar_fim(self, camp: Any) -> None:
        if await self.bot.banco.div_marcar_aviso_fim(int(camp["id"])):
            await self._dm(int(camp["user_id"]), content=T.DM_EXPIROU.format(id=camp["id"], views=R.formatar_numero(int(camp["views_max"])), meta=R.formatar_numero(int(camp["meta_views"]))))

    # ------------------------------------------------------------------ a rodada automática
    @tasks.loop(minutes=10)
    async def rodada_loop(self) -> None:
        try:
            await self.rodada()
        except Exception:
            log.exception("Erro na rodada da Central de Divulgação")

    @rodada_loop.before_loop
    async def _antes_da_rodada(self) -> None:
        await self.bot.wait_until_ready()

    async def rodada(self, ts: Optional[int] = None) -> dict[str, int]:
        """Encerra campanhas vencidas, reenvia avisos que não chegaram e consulta as visualizações onde há API oficial. Tudo parte das datas
        gravadas no banco, então reiniciar o bot não muda nada. Devolve contagens (para o teste e o log)."""
        banco = self.bot.banco
        agora = agora_s() if ts is None else ts
        resumo = {"expiradas": 0, "avisos_meta": 0, "consultadas": 0, "falhas": 0}
        for c in await banco.div_expirar_vencidas(agora):
            resumo["expiradas"] += 1
            await self._avisar_fim(c)
        for c in await banco.div_campanhas_aguardando_aviso_meta():
            resumo["avisos_meta"] += await self.notificar_meta(c)
        for c in await banco.div_campanhas_aguardando_aviso_fim():
            await self._avisar_fim(c)
        for guild in self.bot.guilds:
            intervalo = await banco.ajuste(guild.id, "div_horas_conferir") * 3600
            for plataforma, provedor in self.provedores.items():
                pendentes = [c for c in await banco.div_campanhas_para_conferir(guild.id, agora, intervalo) if c["plataforma"] == plataforma and c["video_id"]]
                if not pendentes:
                    continue
                try:
                    lidas = await provedor.consultar([c["video_id"] for c in pendentes])
                except MetricaIndisponivel as erro:
                    resumo["falhas"] += 1
                    log.warning("Consulta de %s indisponível (%s); tento de novo na próxima rodada", plataforma, erro)
                    await banco.div_tentativa([int(c["id"]) for c in pendentes], agora)
                    continue
                for c in pendentes:
                    if c["video_id"] in lidas:
                        await self.aplicar_metrica(int(c["id"]), lidas[c["video_id"]], "api", f"{R.PLATAFORMAS[plataforma]} (API oficial)")
                        resumo["consultadas"] += 1
                    else:
                        await banco.div_tentativa([int(c["id"])], agora)  # privado, removido ou sem número público: não inventa
        return resumo

    # ------------------------------------------------------------------ comandos dos aprovadores
    async def _autocompletar_aprovadas(self, interaction: discord.Interaction, atual: str) -> list[app_commands.Choice[int]]:
        if interaction.guild is None or not await self.eh_aprovador(interaction.guild.id, interaction.user.id):
            return []
        subs = await self.bot.banco.div_subs_aprovadas_sem_campanha(interaction.guild.id)
        sem_campanha = [s for s in subs if await self.bot.banco.div_campanha_da_sub(int(s["id"])) is None]
        return [app_commands.Choice(name=f"#{s['id']} · {R.PLATAFORMAS.get(s['plataforma'], s['plataforma'])} · {_corte(s['legenda'], 40)}"[:100], value=int(s["id"]))
                for s in sem_campanha if atual in str(s["id"]) or not atual][:25]

    async def _autocompletar_recompensas(self, interaction: discord.Interaction, atual: str) -> list[app_commands.Choice[int]]:
        if interaction.guild is None or not await self.eh_aprovador(interaction.guild.id, interaction.user.id):
            return []
        return [app_commands.Choice(name=f"#{r['id']} · {r['nome']}"[:100], value=int(r["id"])) for r in await self.bot.banco.div_recompensas(interaction.guild.id)][:25]

    @divulgacao.command(name="painel", description="(Aprovadores) Publica ou atualiza o painel no canal da Central de Divulgação.")
    @exigir_aprovador()
    async def cmd_painel(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        await self.bot.banco.div_semear(guild.id)
        msg, situacao = await self.garantir_painel(guild, forcar=True)
        canal = await self.canal_painel(guild)
        if situacao == "sem_canal":
            await interaction.followup.send(T.CMD_PAINEL_SEM_CANAL, ephemeral=True)
        elif situacao == "sem_permissao":
            await interaction.followup.send(T.CMD_PAINEL_SEM_PERMISSAO.format(canal=canal.mention if canal else "?"), ephemeral=True)
        else:
            await self.bot.banco.div_auditar(guild.id, interaction.user.id, "painel", "canal", canal.id if canal else 0, situacao)
            await interaction.followup.send(T.CMD_PAINEL_OK.format(acao=situacao, canal=canal.mention if canal else "?"), ephemeral=True)

    @divulgacao.command(name="cargos", description="(Aprovadores) Cria ou conserta os cargos de Criador (degradê, ícone e posição) e atualiza o painel.")
    @exigir_aprovador()
    async def cmd_cargos(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        cargos = await CR.garantir_cargos(self.bot, guild, reposicionar=True)
        await self.garantir_painel(guild, forcar=True)
        faltam = [c.nome for c in CR.CARGOS if c.chave not in cargos]
        texto = "✅ Cargos de Criador: " + " ".join(r.mention for r in cargos.values())
        if faltam:
            texto += "\n⚠️ Não consegui criar: " + ", ".join(faltam) + " (falta **Gerenciar Cargos** ou o cargo da Kiza está abaixo?)"
        await interaction.followup.send(texto, ephemeral=True)

    @divulgacao.command(name="pendentes", description="(Aprovadores) Lista os pedidos esperando análise.")
    @exigir_aprovador()
    async def cmd_pendentes(self, interaction: discord.Interaction) -> None:
        subs = await self.bot.banco.div_subs_por_estado(interaction.guild_id or 0, "aguardando_analise")
        if not subs:
            await responder(interaction, T.CMD_SEM_PENDENTES)
            return
        linhas = []
        for s in subs:
            link = self._link_da_msg(s)
            linhas.append(f"• **#{s['id']}** · <@{s['user_id']}> · {R.PLATAFORMAS.get(s['plataforma'], s['plataforma'])} · <t:{int(s['enviada_em'])}:R>" + (f" · [abrir]({link})" if link else ""))
        await responder(interaction, embed=criar_embed(T.CMD_PENDENTES_TITULO, "\n".join(linhas)[:4000], config.COR_AVISO))

    @divulgacao.command(name="registrar", description="(Aprovadores) Registra a publicação feita à mão: começa o prazo da campanha.")
    @app_commands.describe(
        pedido="O pedido aprovado", link="Link público da publicação", publicado_em="dd/mm/aaaa hh:mm (Brasília); em branco = agora",
        meta="Meta de visualizações (em branco = a da recompensa)", recompensa="Recompensa desta campanha (em branco = a padrão)", observacoes="Notas da equipe",
    )
    @app_commands.autocomplete(pedido=_autocompletar_aprovadas, recompensa=_autocompletar_recompensas)
    @exigir_aprovador()
    async def cmd_registrar(
        self, interaction: discord.Interaction, pedido: int, link: str, publicado_em: Optional[str] = None, meta: Optional[app_commands.Range[int, 0, R.MAX_META]] = None,
        recompensa: Optional[int] = None, observacoes: Optional[str] = None,
    ) -> None:
        await self.registrar_publicacao(interaction, pedido, link, publicado_em or "", str(meta) if meta else "", observacoes or "", recompensa)

    @divulgacao.command(name="verificar", description="(Aprovadores) Registra à mão o número de visualizações de uma campanha (com a evidência).")
    @app_commands.describe(campanha="Número da campanha", visualizacoes="Visualizações vistas na plataforma", evidencia="De onde veio o número (ex.: print do TikTok Studio)")
    @exigir_aprovador()
    async def cmd_verificar(self, interaction: discord.Interaction, campanha: int, visualizacoes: app_commands.Range[int, 0, R.MAX_META], evidencia: str) -> None:
        camp = await self.bot.banco.div_campanha(campanha)
        if camp is None or int(camp["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        r = await self.aplicar_metrica(campanha, visualizacoes, "manual", R.limpar_linha(evidencia, 300), interaction.user.id)
        texto = T.CAMP_METRICA_OK.format(id=campanha, views=R.formatar_numero(visualizacoes), origem=_origem("manual"))
        if r["meta_atingida"]:
            texto += T.CAMP_METRICA_META
        elif not r["no_prazo"] and camp["estado"] == "expirada":
            texto += T.CAMP_METRICA_FORA_DO_PRAZO
        await responder(interaction, texto)

    @divulgacao.command(name="reavaliar", description="(Aprovadores) Reavalia uma campanha expirada ou suspensa com uma evidência de erro.")
    @app_commands.describe(campanha="Número da campanha", visualizacoes="Visualizações comprovadas dentro do prazo", evidencia="A evidência (obrigatória)")
    @exigir_aprovador()
    async def cmd_reavaliar(self, interaction: discord.Interaction, campanha: int, visualizacoes: app_commands.Range[int, 0, R.MAX_META], evidencia: str) -> None:
        camp = await self.bot.banco.div_campanha(campanha)
        if camp is None or int(camp["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        if len(evidencia.strip()) < R.MOTIVO_MIN:
            await responder(interaction, T.CAMP_REC_ERROS["falta_motivo"])
            return
        r = await self.aplicar_metrica(campanha, visualizacoes, "manual", R.limpar_linha(evidencia, 300), interaction.user.id, reavaliar=True)
        texto = T.CAMP_METRICA_OK.format(id=campanha, views=R.formatar_numero(visualizacoes), origem=_origem("manual"))
        await responder(interaction, texto + (T.CAMP_METRICA_META if r["meta_atingida"] else ""))

    @divulgacao.command(name="suspender", description="(Aprovadores) Suspende uma campanha para análise (suspeita de fraude, por exemplo).")
    @app_commands.describe(campanha="Número da campanha", motivo="Motivo (fica no histórico)")
    @exigir_aprovador()
    async def cmd_suspender(self, interaction: discord.Interaction, campanha: int, motivo: str) -> None:
        c = await self.bot.banco.div_campanha(campanha)
        if c is None or int(c["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        ok, erro = await self.bot.banco.div_suspender(campanha, interaction.user.id, motivo)
        await responder(interaction, T.CAMP_ESTADO_OK.format(id=campanha, estado=R.ESTADOS_CAMPANHA["suspensa"]) if ok else T.CAMP_ERROS.get(erro, T.CAMP_ERROS["estado_invalido"]))

    @divulgacao.command(name="retomar", description="(Aprovadores) Tira uma campanha da suspensão.")
    @app_commands.describe(campanha="Número da campanha")
    @exigir_aprovador()
    async def cmd_retomar(self, interaction: discord.Interaction, campanha: int) -> None:
        c = await self.bot.banco.div_campanha(campanha)
        if c is None or int(c["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        ok, erro, novo = await self.bot.banco.div_retomar(campanha, interaction.user.id)
        await responder(interaction, T.CAMP_ESTADO_OK.format(id=campanha, estado=R.ESTADOS_CAMPANHA.get(novo or "", novo or "")) if ok else T.CAMP_ERROS.get(erro, T.CAMP_ERROS["estado_invalido"]))

    @divulgacao.command(name="entregar", description="(Aprovadores) Tenta entregar de novo uma recompensa já aprovada que não chegou.")
    @app_commands.describe(campanha="Número da campanha")
    @exigir_aprovador()
    async def cmd_entregar(self, interaction: discord.Interaction, campanha: int) -> None:
        c = await self.bot.banco.div_campanha(campanha)
        if c is None or int(c["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        await self.entregar_pendente(interaction, campanha)

    @divulgacao.command(name="campanha", description="(Aprovadores) Detalhes de uma campanha, com as últimas verificações.")
    @app_commands.describe(campanha="Número da campanha")
    @exigir_aprovador()
    async def cmd_campanha(self, interaction: discord.Interaction, campanha: int) -> None:
        banco = self.bot.banco
        c = await banco.div_campanha(campanha)
        if c is None or int(c["guild_id"]) != interaction.guild_id:
            await responder(interaction, T.CAMP_ERROS["inexistente"])
            return
        await responder(interaction, embed=embed_campanha_admin(c, list(await banco.div_metricas_da_campanha(campanha)), await banco.div_concessao(campanha)))

    @divulgacao.command(name="campanhas", description="(Aprovadores) Lista as campanhas por estado.")
    @app_commands.describe(estado="Qual estado (em branco = em andamento)")
    @app_commands.choices(estado=[app_commands.Choice(name=nome, value=chave) for chave, nome in R.ESTADOS_CAMPANHA.items()])
    @exigir_aprovador()
    async def cmd_campanhas(self, interaction: discord.Interaction, estado: Optional[str] = None) -> None:
        estado = estado or "em_andamento"
        lista = await self.bot.banco.div_campanhas_por_estado(interaction.guild_id or 0, (estado,))
        if not lista:
            await responder(interaction, T.CMD_SEM_CAMPANHAS)
            return
        linhas = [
            f"• **#{c['id']}** · <@{c['user_id']}> · {R.PLATAFORMAS.get(c['plataforma'], c['plataforma'])} · {R.formatar_numero(int(c['views_max']))}/"
            f"{R.formatar_numero(int(c['meta_views'])) if int(c['meta_views']) else '—'} · termina <t:{int(c['fim'])}:d>"
            for c in lista
        ]
        await responder(interaction, embed=criar_embed(f"Campanhas: {R.ESTADOS_CAMPANHA[estado]}", "\n".join(linhas)[:4000], config.COR_INFO))

    @divulgacao.command(name="historico", description="(Aprovadores) Auditoria: quem decidiu o quê e quando.")
    @app_commands.describe(tipo="Filtrar por tipo", numero="Número do pedido ou da campanha")
    @app_commands.choices(tipo=[app_commands.Choice(name="Pedido", value="submissao"), app_commands.Choice(name="Campanha", value="campanha")])
    @exigir_aprovador()
    async def cmd_historico(self, interaction: discord.Interaction, tipo: Optional[str] = None, numero: Optional[int] = None) -> None:
        filtro = (tipo, numero) if tipo and numero else (None, None)
        linhas = [
            f"<t:{int(a['ts'])}:R> · {'<@' + str(a['ator_id']) + '>' if int(a['ator_id']) else 'Kiza'} · **{a['acao']}** · {a['alvo_tipo']} #{a['alvo_id']}"
            + (f" · {_corte(a['detalhe'], 80)}" if a["detalhe"] else "")
            for a in await self.bot.banco.div_auditoria(interaction.guild_id or 0, 15, filtro[0], filtro[1])
        ]
        await responder(interaction, "\n".join(linhas)[:1900] if linhas else T.CMD_HISTORICO_VAZIO)

    @divulgacao.command(name="canal-admin", description="(Aprovadores) Escolhe o canal PRIVADO que recebe os pedidos (em branco = mensagem privada).")
    @app_commands.describe(canal="Canal privado da equipe; em branco, os pedidos vão por mensagem privada para quem aprova")
    @exigir_aprovador()
    async def cmd_canal_admin(self, interaction: discord.Interaction, canal: Optional[discord.TextChannel] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        if canal is not None and canal.permissions_for(guild.default_role).view_channel:
            await responder(interaction, T.CMD_CANAL_PUBLICO)
            return
        await self.bot.banco.set_config(guild.id, CFG_CANAL_ADMIN, str(canal.id) if canal else None)
        await self.bot.banco.div_auditar(guild.id, interaction.user.id, "canal_admin", "canal", canal.id if canal else 0, "")
        await responder(interaction, T.CMD_CANAL_ADMIN_OK.format(canal=canal.mention) if canal else T.CMD_CANAL_ADMIN_LIMPO)

    @divulgacao.command(name="canal-painel", description="(Aprovadores) Escolhe o canal onde fica o painel da Central.")
    @exigir_aprovador()
    async def cmd_canal_painel(self, interaction: discord.Interaction, canal: discord.TextChannel) -> None:
        await self.bot.banco.set_config(interaction.guild_id or 0, CFG_CANAL, str(canal.id))
        await self.bot.banco.div_auditar(interaction.guild_id or 0, interaction.user.id, "canal_painel", "canal", canal.id, "")
        await responder(interaction, T.CMD_CANAL_PAINEL_OK.format(canal=canal.mention))

    @divulgacao.command(name="cargo-influencer", description="(Aprovadores) Cargo de influencer dado a quem recebe a recompensa. Sem cargo = desliga.")
    @exigir_aprovador()
    async def cmd_cargo_influencer(self, interaction: discord.Interaction, cargo: Optional[discord.Role] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        await self.bot.banco.set_config(guild.id, CFG_CARGO_INFLUENCER, str(cargo.id) if cargo else "")
        await self.bot.banco.div_auditar(guild.id, interaction.user.id, "cargo_influencer", "cargo", cargo.id if cargo else 0, "")
        await responder(interaction, T.CMD_CARGO_INFLUENCER_OK.format(cargo=cargo.mention) if cargo else T.CMD_CARGO_INFLUENCER_LIMPO)

    @divulgacao.command(name="aprovadores", description="(Aprovadores) Quem pode aprovar e ver os pedidos. Só o dono do servidor muda a lista.")
    @app_commands.describe(acao="O que fazer", usuario="A pessoa (para adicionar ou remover)")
    @app_commands.choices(acao=[app_commands.Choice(name=n, value=v) for v, n in (("listar", "Listar"), ("adicionar", "Adicionar"), ("remover", "Remover"))])
    @exigir_aprovador()
    async def cmd_aprovadores(self, interaction: discord.Interaction, acao: str, usuario: Optional[discord.Member] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        atuais = R.ids_de(await self.bot.banco.get_config(guild.id, CFG_APROVADORES, "") or "")
        if acao == "listar":
            lista = ", ".join(f"<@{i}>" for i in await self.aprovadores(guild.id))
            await responder(interaction, T.CMD_APROVADORES_LISTA.format(lista=lista))
            return
        if interaction.user.id != guild.owner_id:
            await responder(interaction, T.SO_APROVADOR)
            return
        if usuario is None or usuario.bot:
            await responder(interaction, T.CMD_APROVADORES_INVALIDO)
            return
        novos = [i for i in atuais if i != usuario.id] + ([usuario.id] if acao == "adicionar" else [])
        await self.bot.banco.set_config(guild.id, CFG_APROVADORES, ",".join(str(i) for i in novos) or None)
        await self.bot.banco.div_auditar(guild.id, interaction.user.id, f"aprovador_{acao}", "usuario", usuario.id, "")
        await responder(interaction, T.CMD_APROVADORES_OK.format(lista=", ".join(f"<@{i}>" for i in await self.aprovadores(guild.id))))

    @divulgacao.command(name="regras", description="(Aprovadores) Edita o texto das regras que o botão Regras mostra.")
    @exigir_aprovador()
    async def cmd_regras(self, interaction: discord.Interaction) -> None:
        atual = await self.bot.banco.get_config(interaction.guild_id or 0, CFG_REGRAS, None) or T.REGRAS_PADRAO
        await interaction.response.send_modal(RegrasModal(self, atual))

    async def regras_salvas(self, interaction: discord.Interaction, texto: str) -> None:
        gid = interaction.guild_id or 0
        if not await self._so_aprovador(interaction, gid):
            return
        limpo = R.limpar_multilinha(texto, 4000)
        await self.bot.banco.set_config(gid, CFG_REGRAS, limpo or None)
        await self.bot.banco.div_auditar(gid, interaction.user.id, "regras_editadas", "config", 0, "padrão" if not limpo else f"{len(limpo)} caracteres")
        await responder(interaction, T.CMD_REGRAS_OK if limpo else T.CMD_REGRAS_PADRAO_OK)

    @recompensa.command(name="criar", description="(Aprovadores) Cria uma recompensa de Kitsune (dias que acumulam).")
    @app_commands.describe(nome="Nome da recompensa", dias="Dias de Kitsune", meta="Visualizações para ganhar (0 = ao publicar, com a sua confirmação)")
    @exigir_aprovador()
    async def cmd_rec_criar(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 3, 80], dias: app_commands.Range[int, 1, 365], meta: app_commands.Range[int, 0, R.MAX_META] = 0
    ) -> None:
        novo = await self.bot.banco.div_recompensa_criar(interaction.guild_id or 0, R.limpar_linha(nome, 80), meta, dias)
        await responder(interaction, T.CMD_REC_CRIADA.format(id=novo, nome=nome))

    @recompensa.command(name="lista", description="(Aprovadores) Mostra as recompensas configuradas.")
    @exigir_aprovador()
    async def cmd_rec_lista(self, interaction: discord.Interaction) -> None:
        await self.bot.banco.div_semear(interaction.guild_id or 0)
        lista = await self.bot.banco.div_recompensas(interaction.guild_id or 0, so_ativas=False)
        if not lista:
            await responder(interaction, T.CMD_REC_LISTA_VAZIA)
            return
        linhas = [f"{'✅' if r['ativa'] else '⛔'} **#{r['id']}** · {r['nome']} · {R.descrever_recompensa(r['tipo'], int(r['valor']))} · meta {R.formatar_numero(int(r['meta_views'])) if int(r['meta_views']) else 'ao publicar'}" for r in lista]
        await responder(interaction, embed=criar_embed("Recompensas", "\n".join(linhas)[:4000], config.COR_OK))

    @recompensa.command(name="ativar", description="(Aprovadores) Liga ou desliga uma recompensa (campanhas já criadas não mudam).")
    @app_commands.describe(recompensa="Número da recompensa", ativa="Ligar ou desligar")
    @exigir_aprovador()
    async def cmd_rec_ativar(self, interaction: discord.Interaction, recompensa: int, ativa: bool) -> None:
        ok = await self.bot.banco.div_recompensa_ativar(interaction.guild_id or 0, recompensa, ativa)
        if ok:
            await self.bot.banco.div_auditar(interaction.guild_id or 0, interaction.user.id, "recompensa_ativa" if ativa else "recompensa_inativa", "recompensa", recompensa, "")
        await responder(interaction, T.CMD_REC_ATIVADA.format(id=recompensa, estado="ligada" if ativa else "desligada") if ok else T.CMD_REC_NAO_ACHOU)


def _view_reenviar(sub_id: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoReenviar(sub_id))
    return view


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Divulgacao(bot))
