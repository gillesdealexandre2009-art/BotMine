"""Incidentes da equipe: denúncias do jogo, alertas dos detectores (anti-dupe, anti-xray) e investigações manuais, num só fluxo.

* Cada incidente vira um embed no canal da equipe (🚨・incidentes) com botões de estado. Quem conclui precisa escrever a justificativa.
* Um incidente é INFORMAÇÃO PARA INVESTIGAR, não prova. Nada aqui pune sozinho: a equipe decide, com a evidência e o motivo registrados.
* O que o denunciante escreveu e o que o servidor coletou aparecem em campos separados; indício, padrão suspeito e evidência confirmada
  são níveis diferentes (só a equipe confirma).
* `/incidente ...` consulta, anota, relaciona, encerra duplicadas e abre investigações manuais. `/incidente blocos` consulta o histórico de blocos.
* A retenção roda sozinha: histórico de blocos (ajuste blocos_retencao_dias) e anonimização de incidentes encerrados (incidente_retencao_dias).
"""
from __future__ import annotations

import json
import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
from database.blocos import LOTE_PURGA
from utils import incidentes as regras
from utils.helpers import embed
from utils.permissoes import checar_membro, exigir_nivel, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.incidentes")

COR_ESTADO = {
    "pendente": 0xF5C542,
    "em_analise": 0x6CB4EE,
    "evidencia_insuficiente": 0x95A5A6,
    "confirmada": 0xE5534B,
    "nao_confirmada": 0x57F287,
    "encerrada": 0x7F8C8D,
}
ICONE_ORIGEM = {"denuncia": "📣", "antidupe": "🧪", "antixray": "⛏️", "manual": "🕵️"}
BOTOES = (
    ("assumir", "Assumir", discord.ButtonStyle.primary),
    ("descartar", "Descartar", discord.ButtonStyle.success),  # triagem de alerta automático: falso positivo
    ("em_analise", "Em análise", discord.ButtonStyle.secondary),
    ("evidencia_insuficiente", "Evid. insuficiente", discord.ButtonStyle.secondary),
    ("confirmada", "Confirmada", discord.ButtonStyle.danger),
    ("nao_confirmada", "Não confirmada", discord.ButtonStyle.success),
    ("encerrada", "Encerrar", discord.ButtonStyle.secondary),
)
CHAVE_CANAL = "canal_adm_staff_incidentes"
HORAS_PURGA = 1


# ------------------------------------------------------------------ funções puras (testáveis)
def formatar_dados(dados_json: str) -> str:
    """O que o SERVIDOR coletou (dimensão, local aproximado, contexto e dados do detector), em linhas legíveis."""
    try:
        d = json.loads(dados_json or "{}")
    except ValueError:
        return "—"
    if not isinstance(d, dict) or not d:
        return "—"
    linhas = []
    if "dim" in d:
        local = f"{d.get('x', '?')}, {d.get('y', '?')}, {d.get('z', '?')}" if "x" in d else "local não informado"
        linhas.append(f"📍 `{d['dim']}` · {local}")
    if "alvo_x" in d:
        linhas.append(f"🎯 alvo perto de {d.get('alvo_x')}, {d.get('alvo_y', '?')}, {d.get('alvo_z', '?')}" + (f" (`{d['alvo_dim']}`)" if "alvo_dim" in d else ""))
    if d.get("ctx"):
        linhas.append(f"🧾 {d['ctx']}")
    det = d.get("detector")
    if isinstance(det, dict):
        linhas.append("🔎 " + " · ".join(f"{k}: {v}" for k, v in list(det.items())[:12]))
    return "\n".join(linhas)[:1000] or "—"


def embed_incidente(inc: Any, n_evidencias: int = 0, relacionados: Optional[list[int]] = None) -> discord.Embed:
    """Embed do incidente para o canal da equipe."""
    estado = inc["estado"]
    icone = ICONE_ORIGEM.get(inc["origem"], "🚨")
    e = embed(f"{icone} Incidente #{inc['id']} · {regras.titulo_do_incidente(inc['origem'], inc['categoria'], inc['alvo_nome'])}"[:250], None, COR_ESTADO.get(estado, config.COR_INFO))
    e.add_field(name="Estado", value=regras.ESTADOS.get(estado, estado), inline=True)
    e.add_field(name="Origem", value=regras.ORIGENS.get(inc["origem"], inc["origem"]), inline=True)
    if inc["confianca"]:
        e.add_field(name="Nível do alerta", value=regras.CONFIANCAS[inc["confianca"]], inline=True)
    alvo = inc["alvo_nome"] or "não identificado"
    if inc["alvo_id"]:
        alvo += f"\n`{inc['alvo_id']}`"
    e.add_field(name="Jogador alvo", value=alvo[:200], inline=True)
    if inc["origem"] == "denuncia":
        e.add_field(name="Denunciante", value=(inc["denunciante_nome"] or "(anonimizado)")[:100], inline=True)
    e.add_field(name="Responsável", value=f"<@{inc['responsavel_id']}>" if inc["responsavel_id"] else "ninguém ainda", inline=True)
    if inc["descricao"]:
        titulo = "Informado pelo denunciante (não confirmado)" if inc["origem"] == "denuncia" else "Motivo do alerta"
        e.add_field(name=titulo, value=inc["descricao"][:1000], inline=False)
    e.add_field(name="Coletado pelo servidor", value=formatar_dados(inc["dados"]), inline=False)
    extras = []
    if n_evidencias:
        extras.append(f"{n_evidencias} evidência(s)")
    if relacionados:
        extras.append("relacionados: " + ", ".join(f"#{i}" for i in relacionados[:8]))
    if inc["duplicado_de"]:
        extras.append(f"duplicada de #{inc['duplicado_de']}")
    if extras:
        e.add_field(name="Ligações", value=" · ".join(extras)[:300], inline=False)
    e.set_footer(text="Informação para investigar, não prova. Conclusões exigem justificativa. Use /incidente ver para os detalhes.")
    return e


def resumo_do_caso(inc: Any, nota: str, n_evidencias: int, link: str = "") -> discord.Embed:
    """Resumo de um caso CONCLUÍDO para o 📁・arquivo-de-casos: quem, o quê, conclusão, justificativa, responsável e onde está o caso."""
    estado = inc["estado"]
    e = embed(f"📁 Caso #{inc['id']} · {regras.titulo_do_incidente(inc['origem'], inc['categoria'], inc['alvo_nome'])}"[:250], None, COR_ESTADO.get(estado, config.COR_INFO))
    e.add_field(name="Conclusão", value=regras.ESTADOS.get(estado, estado), inline=True)
    e.add_field(name="Origem", value=regras.ORIGENS.get(inc["origem"], inc["origem"]), inline=True)
    e.add_field(name="Responsável", value=f"<@{inc['responsavel_id']}>" if inc["responsavel_id"] else "ninguém assumiu", inline=True)
    e.add_field(name="Justificativa", value=(nota or "—")[:1000], inline=False)
    ligacoes = [f"{n_evidencias} evidência(s) registrada(s)"]
    if link:
        ligacoes.append(f"[ver o caso e a thread de provas]({link})")
    e.add_field(name="Provas e histórico", value=" · ".join(ligacoes), inline=False)
    e.set_footer(text="Informação para consulta. A decisão e a justificativa são da Staff.")
    return e


def linha_historico(h: Any) -> str:
    quando = f"<t:{h['quando']}:f>"
    if h["acao"] == "estado":
        base = f"{regras.ESTADOS.get(h['de'], h['de'])} → **{regras.ESTADOS.get(h['para'], h['para'])}**"
    elif h["acao"] == "assumiu":
        base = f"assumiu (<@{h['para']}>)" if h["para"].isdigit() else "assumiu"
    else:
        base = h["acao"] + (f" {h['para']}" if h["para"] else "")
    nota = f"\n   ↳ {h['nota']}" if h["nota"] else ""
    return f"{quando} · **{h['ator']}** · {base}{nota}"


def linha_bloco(r: Any) -> str:
    quem = r["jogador_nome"] or ("autor desconhecido" if not r["jogador_id"] else r["jogador_id"])
    return f"<t:{r['ts']}:f> · **{quem}** {r['acao']} `{r['bloco']}` em `{r['dim']}` {r['x']}, {r['y']}, {r['z']}" + (f" ({r['extra']})" if r["extra"] else "")


def view_incidente(incidente_id: int, estado: str, origem: str = "") -> discord.ui.View:
    """Botões do incidente. Encerrados deixam só Em análise (reabrir). Os custom_id são estáveis (sobrevivem a reinício).
    "Descartar" só aparece na triagem (alerta automático ainda Pendente): falso positivo sem precisar escrever justificativa."""
    view = discord.ui.View(timeout=None)
    for acao, rotulo, estilo in BOTOES:
        if acao == "descartar" and not (origem in regras.ORIGENS_AUTOMATICAS and estado in regras.ESTADOS_TRIAGEM):
            continue
        item = BotaoIncidente(incidente_id, acao, rotulo, estilo)
        if acao == estado or (estado in ("encerrada", "nao_confirmada", "confirmada", "evidencia_insuficiente") and acao not in ("em_analise", "encerrada")):
            item.item.disabled = acao == estado or estado == "encerrada"
        view.add_item(item)
    return view


# ------------------------------------------------------------------ botões (persistentes) e justificativa
class BotaoIncidente(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:inc:(?P<acao>[a-z_]+):(?P<id>\d+)"):
    def __init__(self, incidente_id: int, acao: str, rotulo: str = "", estilo: discord.ButtonStyle = discord.ButtonStyle.secondary) -> None:
        super().__init__(discord.ui.Button(label=rotulo or acao, style=estilo, custom_id=f"kiza:inc:{acao}:{incidente_id}"))
        self.incidente_id, self.acao = incidente_id, acao

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoIncidente":  # type: ignore[override]
        return cls(int(match["id"]), match["acao"], item.label or "")

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Incidentes")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.clicou(interaction, self.incidente_id, self.acao)


class Justificativa(discord.ui.Modal):
    def __init__(self, cog: "Incidentes", incidente_id: int, estado: str) -> None:
        super().__init__(title=f"{regras.ESTADOS[estado]}: justifique"[:45], timeout=600)
        self.cog, self.incidente_id, self.estado = cog, incidente_id, estado
        self.nota = discord.ui.TextInput(
            label="Justificativa (fica no histórico)", style=discord.TextStyle.paragraph, min_length=5, max_length=regras.LIMITE_NOTA, required=True
        )
        self.add_item(self.nota)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.aplicar_estado(interaction, self.incidente_id, self.estado, str(self.nota.value))


class Incidentes(commands.Cog):
    grupo = app_commands.Group(name="incidente", description="Incidentes da equipe: denúncias, alertas e investigações.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoIncidente)
        self.retencao.start()

    async def cog_unload(self) -> None:
        self.retencao.cancel()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ canal e mensagem
    async def _canal(self, guild_id: int) -> Optional[discord.TextChannel]:
        canal_id = await self.bot.banco.get_config_int(guild_id, CHAVE_CANAL)
        canal = self.bot.get_channel(canal_id) if canal_id else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def _montar(self, incidente_id: int) -> Optional[tuple[discord.Embed, discord.ui.View]]:
        banco = self.bot.banco
        inc = await banco.inc_obter(incidente_id)
        if inc is None:
            return None
        evidencias = await banco.inc_evidencias(incidente_id)
        relacionados = [int(r["id"]) for r in await banco.inc_relacionados(incidente_id)]
        return embed_incidente(inc, len(evidencias), relacionados), view_incidente(incidente_id, inc["estado"], inc["origem"])

    async def anunciar(self, guild_id: int, incidente_id: int, novo: bool) -> None:
        """Posta o incidente no canal da equipe (ou atualiza o embed quando é um alerta repetido do mesmo grupo)."""
        canal = await self._canal(guild_id)
        if canal is None:
            log.info("Incidente %s criado, mas o canal da equipe não está configurado (/administracao setup).", incidente_id)
            return
        montado = await self._montar(incidente_id)
        if montado is None:
            return
        e, view = montado
        inc = await self.bot.banco.inc_obter(incidente_id)
        if not novo and inc is not None and inc["mensagem_id"]:
            try:
                msg = await canal.fetch_message(inc["mensagem_id"])
                await msg.edit(embed=e, view=view)
                return
            except (discord.NotFound, discord.Forbidden):
                pass
        msg = await canal.send(embed=e, view=view, allowed_mentions=discord.AllowedMentions.none())
        await self.bot.banco.inc_guardar_mensagem(incidente_id, canal.id, msg.id)

    async def atualizar_mensagem(self, incidente_id: int) -> None:
        inc = await self.bot.banco.inc_obter(incidente_id)
        if inc is None or not inc["canal_id"] or not inc["mensagem_id"]:
            return
        canal = self.bot.get_channel(inc["canal_id"])
        montado = await self._montar(incidente_id)
        if not isinstance(canal, discord.TextChannel) or montado is None:
            return
        try:
            msg = await canal.fetch_message(inc["mensagem_id"])
            await msg.edit(embed=montado[0], view=montado[1])
        except (discord.NotFound, discord.Forbidden):
            pass

    # ------------------------------------------------------------------ botões
    async def _eh_equipe(self, interaction: discord.Interaction) -> bool:
        membro = interaction.user
        if isinstance(membro, discord.Member) and await nivel_do_membro(self.bot, membro) >= config.NIVEL_STAFF:  # type: ignore[arg-type]
            return True
        msg = "🦊 Só a Staff mexe nos incidentes."
        if interaction.response.is_done():
            await interaction.followup.send(msg, ephemeral=True)
        else:
            await interaction.response.send_message(msg, ephemeral=True)
        return False

    async def clicou(self, interaction: discord.Interaction, incidente_id: int, acao: str) -> None:
        if not await self._eh_equipe(interaction):  # a permissão é conferida aqui, no servidor, não só escondendo o botão
            return
        banco = self.bot.banco
        if await banco.inc_obter(incidente_id) is None:
            await interaction.response.send_message("🦊 Esse incidente não existe mais.", ephemeral=True)
            return
        if acao == "assumir":
            await banco.inc_atribuir(incidente_id, interaction.user.id, interaction.user.display_name)
            await interaction.response.defer()
            await self.atualizar_mensagem(incidente_id)
            await self._garantir_thread(incidente_id)
            return
        if acao == "descartar":
            await self.aplicar_estado(interaction, incidente_id, "nao_confirmada", regras.NOTA_DESCARTE)
            return
        if acao in regras.ESTADOS_CONCLUSAO:
            await interaction.response.send_modal(Justificativa(self, incidente_id, acao))
            return
        await self.aplicar_estado(interaction, incidente_id, acao, "")

    async def aplicar_estado(self, interaction: discord.Interaction, incidente_id: int, estado: str, nota: str) -> None:
        if not await self._eh_equipe(interaction):
            return
        ok, motivo = await self.bot.banco.inc_mudar_estado(incidente_id, estado, interaction.user.display_name, nota)
        if not ok:
            texto = {
                "mesmo_estado": "Já está nesse estado.",
                "falta_justificativa": "Conclusões precisam de justificativa.",
                "nao_existe": "Esse incidente não existe mais.",
            }.get(motivo, "Não consegui mudar o estado.")
            await (interaction.followup if interaction.response.is_done() else interaction.response).send_message(f"🦊 {texto}", ephemeral=True)
            return
        if not interaction.response.is_done():
            await interaction.response.defer()
        await self.atualizar_mensagem(incidente_id)
        if estado in regras.ESTADOS_CONCLUSAO:
            await self._arquivar_caso(incidente_id, nota)
        elif estado == "em_analise":
            await self._garantir_thread(incidente_id)  # reaberto ou em análise: a thread de provas fica aberta

    # ------------------------------------------------------------------ thread de provas e arquivo de casos
    async def _mensagem_do_caso(self, incidente_id: int) -> Optional[discord.Message]:
        inc = await self.bot.banco.inc_obter(incidente_id)
        if inc is None or not inc["canal_id"] or not inc["mensagem_id"]:
            return None
        canal = self.bot.get_channel(inc["canal_id"])
        if not isinstance(canal, discord.TextChannel):
            return None
        try:
            return await canal.fetch_message(inc["mensagem_id"])
        except (discord.NotFound, discord.Forbidden):
            return None

    async def _garantir_thread(self, incidente_id: int) -> Optional[discord.Thread]:
        """A prova de um caso mora numa thread da própria mensagem do caso (a thread tem o mesmo id da mensagem). Cria se faltar; reabre se estava fechada."""
        try:
            msg = await self._mensagem_do_caso(incidente_id)
            inc = await self.bot.banco.inc_obter(incidente_id)
            if msg is None or inc is None:
                return None
            thread = msg.thread or (msg.guild.get_thread(msg.id) if msg.guild else None)
            if thread is not None:
                if thread.archived or thread.locked:
                    await thread.edit(archived=False, locked=False)
                return thread
            nome = f"Provas · #{incidente_id} · {inc['alvo_nome'] or 'sem alvo'}"[:100]
            thread = await msg.create_thread(name=nome, auto_archive_duration=10080)
            await thread.send(
                "📎 **Provas deste caso:** anexe aqui prints, vídeos, coordenadas e o histórico de mineração. Diga **quem**, **o quê** e **quando**.\n"
                "Tire dados pessoais antes de postar. Alerta é indício, não prova: a conclusão é da Staff, com justificativa.",
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return thread
        except discord.HTTPException:
            log.warning("Não consegui abrir a thread de provas do incidente %s", incidente_id, exc_info=True)
            return None

    async def _arquivar_caso(self, incidente_id: int, nota: str) -> None:
        """Caso concluído: resumo no 📁・arquivo-de-casos e a thread de provas fecha (reabre se o caso voltar para análise)."""
        banco = self.bot.banco
        try:
            inc = await banco.inc_obter(incidente_id)
            msg = await self._mensagem_do_caso(incidente_id)
            if inc is None:
                return
            guild = self.bot.get_guild(inc["guild_id"])
            if guild is None:
                return
            cid = await banco.get_config_int(inc["guild_id"], "canal_equipe_arquivo_de_casos")
            arquivo = guild.get_channel(cid) if cid else None
            if isinstance(arquivo, discord.TextChannel):
                evidencias = await banco.inc_evidencias(incidente_id)
                link = msg.jump_url if msg is not None else ""
                await arquivo.send(embed=resumo_do_caso(inc, nota, len(evidencias), link), allowed_mentions=discord.AllowedMentions.none())
            thread = (msg.thread or guild.get_thread(msg.id)) if msg is not None else None
            if thread is not None and not thread.archived:
                await thread.edit(archived=True, locked=True)
        except discord.HTTPException:
            log.warning("Não consegui arquivar o caso %s", incidente_id, exc_info=True)

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="ver", description="(Staff) Mostra os detalhes, as evidências e as ligações de um incidente.")
    @app_commands.describe(id="Número do incidente")
    @exigir_nivel(config.NIVEL_STAFF)
    async def ver(self, interaction: discord.Interaction, id: int) -> None:
        banco = self.bot.banco
        inc = await banco.inc_obter(id)
        if inc is None or inc["guild_id"] != interaction.guild_id:
            await interaction.response.send_message("🦊 Não achei esse incidente.", ephemeral=True)
            return
        evid = await banco.inc_evidencias(id)
        rel = await banco.inc_relacionados(id)
        e = embed_incidente(inc, len(evid), [int(r["id"]) for r in rel])
        if evid:
            linhas = [f"<t:{x['quando']}:f> · {x['fonte']} · {x['tipo']}: {x['conteudo'][:160]}" for x in evid[-8:]]
            e.add_field(name=f"Últimas evidências ({len(evid)})", value="\n".join(linhas)[:1000], inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True)

    @grupo.command(name="listar", description="(Staff) Lista incidentes, filtrando por estado, categoria, jogador e período.")
    @app_commands.describe(estado="Estado", categoria="Categoria (ex.: xray, dupe)", jogador="Nome do jogador alvo", dias="Últimos N dias (padrão 30)")
    @app_commands.choices(estado=[app_commands.Choice(name=v, value=k) for k, v in regras.ESTADOS.items()])
    @exigir_nivel(config.NIVEL_STAFF)
    async def listar(
        self, interaction: discord.Interaction, estado: Optional[str] = None, categoria: Optional[str] = None, jogador: Optional[str] = None, dias: int = 30
    ) -> None:
        desde = int(time.time()) - max(1, min(3650, dias)) * 86400
        linhas = await self.bot.banco.inc_listar(
            interaction.guild_id or 0, estados=[estado] if estado else None, categoria=categoria or "", alvo=jogador or "", desde=desde, limite=15
        )
        if not linhas:
            await interaction.response.send_message("🦊 Nenhum incidente com esse filtro.", ephemeral=True)
            return
        texto = "\n".join(
            f"**#{r['id']}** · {regras.ESTADOS[r['estado']]} · {regras.CATEGORIAS.get(r['categoria'], r['categoria'])} · {r['alvo_nome'] or '?'} · <t:{r['criado_em']}:R>"
            for r in linhas
        )
        await interaction.response.send_message(embed=embed("🚨 Incidentes", texto[:4000], config.COR_INFO), ephemeral=True)

    @grupo.command(name="historico", description="(Staff) Mostra o histórico de decisões de um incidente.")
    @app_commands.describe(id="Número do incidente")
    @exigir_nivel(config.NIVEL_STAFF)
    async def historico(self, interaction: discord.Interaction, id: int) -> None:
        linhas = await self.bot.banco.inc_historico(id)
        if not linhas:
            await interaction.response.send_message("🦊 Sem histórico (o incidente não existe?).", ephemeral=True)
            return
        await interaction.response.send_message(embed=embed(f"📜 Histórico do #{id}", "\n".join(linha_historico(h) for h in linhas)[-4000:], config.COR_INFO), ephemeral=True)

    @grupo.command(name="nota", description="(Staff) Anota uma observação no incidente.")
    @app_commands.describe(id="Número do incidente", texto="O que você quer registrar")
    @exigir_nivel(config.NIVEL_STAFF)
    async def nota(self, interaction: discord.Interaction, id: int, texto: str) -> None:
        ok = await self.bot.banco.inc_nota(id, interaction.user.display_name, texto)
        await interaction.response.send_message("✅ Anotado." if ok else "🦊 Não consegui anotar (o incidente existe e o texto não está vazio?).", ephemeral=True)
        if ok:
            await self.atualizar_mensagem(id)

    @grupo.command(name="relacionar", description="(Staff) Liga dois incidentes do mesmo caso, sem apagar nenhum.")
    @app_commands.describe(a="Um incidente", b="Outro incidente")
    @exigir_nivel(config.NIVEL_STAFF)
    async def relacionar(self, interaction: discord.Interaction, a: int, b: int) -> None:
        r = await self.bot.banco.inc_relacionar(a, b, interaction.user.display_name)
        textos = {"ok": "✅ Ligados.", "mesmo": "🦊 É o mesmo incidente.", "nao_existe": "🦊 Um deles não existe.", "ja_ligados": "🦊 Já estavam ligados."}
        await interaction.response.send_message(textos[r], ephemeral=True)
        if r == "ok":
            await self.atualizar_mensagem(a)
            await self.atualizar_mensagem(b)

    @grupo.command(name="duplicada", description="(Staff) Encerra um incidente como duplicado de outro, mantendo o vínculo.")
    @app_commands.describe(id="Incidente duplicado", original="Incidente original")
    @exigir_nivel(config.NIVEL_STAFF)
    async def duplicada(self, interaction: discord.Interaction, id: int, original: int) -> None:
        r = await self.bot.banco.inc_duplicada(id, original, interaction.user.display_name)
        textos = {"ok": f"✅ #{id} encerrado como duplicado de #{original}.", "mesmo": "🦊 É o mesmo incidente.", "nao_existe": "🦊 Um deles não existe."}
        await interaction.response.send_message(textos.get(r, "🦊 Não consegui."), ephemeral=True)
        if r == "ok":
            await self.atualizar_mensagem(id)
            await self.atualizar_mensagem(original)

    @grupo.command(name="abrir", description="(Staff) Abre uma investigação manual sobre um jogador.")
    @app_commands.describe(jogador="Nome do jogador", categoria="Categoria", descricao="O que motivou a investigação")
    @app_commands.choices(categoria=[app_commands.Choice(name=v, value=k) for k, v in regras.CATEGORIAS.items()])
    @exigir_nivel(config.NIVEL_STAFF)
    async def abrir(self, interaction: discord.Interaction, jogador: str, categoria: str, descricao: str) -> None:
        guild_id = interaction.guild_id or 0
        incidente_id, _ = await self.bot.banco.inc_criar(
            guild_id, "manual", categoria, denunciante_nome=interaction.user.display_name, alvo_nome=jogador, descricao=descricao
        )
        await self.anunciar(guild_id, incidente_id, True)
        await interaction.response.send_message(f"✅ Incidente #{incidente_id} aberto.", ephemeral=True)

    @grupo.command(name="blocos", description="(Staff) Consulta o histórico de blocos por jogador, período e região.")
    @app_commands.describe(
        jogador="Nome ou id do jogador", dias="Últimos N dias (padrão 3)", dimensao="Ex.: minecraft:overworld", x="Centro X da região", z="Centro Z da região",
        raio="Raio da região em blocos", acao="colocou, quebrou, interagiu, piston, explodiu ou abriu", bloco="Ex.: minecraft:chest",
    )
    @exigir_nivel(config.NIVEL_STAFF)
    async def blocos(
        self,
        interaction: discord.Interaction,
        jogador: Optional[str] = None,
        dias: int = 3,
        dimensao: Optional[str] = None,
        x: Optional[int] = None,
        z: Optional[int] = None,
        raio: int = 0,
        acao: Optional[str] = None,
        bloco: Optional[str] = None,
    ) -> None:
        if acao and acao not in regras.ACOES_BLOCO:
            await interaction.response.send_message(f"🦊 Ação inválida. Use: {', '.join(regras.ACOES_BLOCO)}.", ephemeral=True)
            return
        if not (jogador or (x is not None and z is not None and raio > 0)):
            await interaction.response.send_message("🦊 Informe um jogador, ou uma região (x, z e raio).", ephemeral=True)
            return
        desde = int(time.time()) - max(1, min(365, dias)) * 86400
        linhas = await self.bot.banco.blocos_consultar(
            interaction.guild_id or 0,
            jogador=jogador or "",
            dim=dimensao or "",
            centro=(x, z) if x is not None and z is not None else None,
            raio=max(0, min(2000, raio)),
            desde=desde,
            acao=acao or "",
            bloco=bloco or "",
            limite=25,
        )
        if not linhas:
            await interaction.response.send_message("🦊 Nada registrado com esse filtro (o histórico só guarda blocos relevantes e por tempo limitado).", ephemeral=True)
            return
        texto = "\n".join(linha_bloco(r) for r in linhas)
        e = embed("🧱 Histórico de blocos", texto[:4000], config.COR_INFO)
        e.set_footer(text="Registro de eventos, não prova. Autor desconhecido = a ação não diz quem foi (pistão, hopper, TNT).")
        await interaction.response.send_message(embed=e, ephemeral=True)

    @grupo.command(name="abusos", description="(Staff) Mostra as tentativas recentes de abusar do sistema de denúncias.")
    @exigir_nivel(config.NIVEL_STAFF)
    async def abusos(self, interaction: discord.Interaction) -> None:
        linhas = await self.bot.banco.inc_abusos(interaction.guild_id or 0, int(time.time()) - 7 * 86400, 20)
        if not linhas:
            await interaction.response.send_message("🦊 Nenhuma tentativa de abuso nos últimos 7 dias.", ephemeral=True)
            return
        texto = "\n".join(f"<t:{r['criado_em']}:f> · **{r['nome'] or r['jogador_id']}** · {r['motivo']}" for r in linhas)
        await interaction.response.send_message(embed=embed("🚫 Tentativas de abuso", texto[:4000], config.COR_AVISO), ephemeral=True)

    # ------------------------------------------------------------------ retenção
    @tasks.loop(hours=HORAS_PURGA)
    async def retencao(self) -> None:
        """Apaga o histórico de blocos velho (em lotes pequenos) e anonimiza incidentes encerrados antigos."""
        try:
            for guild in self.bot.guilds:
                banco = self.bot.banco
                antes_blocos = int(time.time()) - await banco.ajuste(guild.id, "blocos_retencao_dias") * 86400
                for _ in range(20):  # no máximo 100 mil linhas por rodada
                    if await banco.blocos_purgar(antes_blocos) < LOTE_PURGA:
                        break
                antes_inc = int(time.time()) - await banco.ajuste(guild.id, "incidente_retencao_dias") * 86400
                await banco.inc_anonimizar(antes_inc)
        except Exception:
            log.exception("Erro na retenção de incidentes e blocos")

    @retencao.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Incidentes(bot))
