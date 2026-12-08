"""Corte: um canal por caso para a equipe e o acusado conversarem, anexarem provas e chegarem a uma sentença.

Fluxo: abrir (staff) -> provas e defesa -> proposta de sentença -> (se grave) aprovação de OUTRO administrador em #aprovacoes -> aplicação
-> encerrar com veredito e transcrição. Nada é aplicado sem motivo; punição grave exige prova registrada. O acusado entra no canal e pode se
defender; as notas internas e a aprovação ficam fora da vista dele. A permissão é conferida a CADA clique (esconder botão não é segurança).
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import utils.corte as regras
from cogs.moderacao import ban_pelo_jogo, registrar_caso, texto_do_ban_do_jogo
from utils.equipe_layout import cargos_que_veem
from utils.helpers import embed, enviar_log, formatar_duracao, parse_duracao, responder, truncar
from utils.incidentes import CATEGORIAS as INFRACOES
from utils.permissoes import exigir_nivel, ids_header, nivel_do_membro, tem_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.corte")
LIMITE_TRANSCRICAO = 1500

ROTULOS_BOTAO = {
    "prova": ("Anexar prova", "📎", discord.ButtonStyle.primary, 0),
    "convocar": ("Convocar", "👤", discord.ButtonStyle.secondary, 0),
    "nota": ("Nota interna", "📝", discord.ButtonStyle.secondary, 0),
    "notas": ("Ver notas", "📋", discord.ButtonStyle.secondary, 1),
    "sentenca": ("Propor sentença", "⚖️", discord.ButtonStyle.success, 1),
    "encerrar": ("Encerrar corte", "🔒", discord.ButtonStyle.danger, 1),
}


# ---------------------------------------------------------------- botões persistentes (um custom_id por corte ou sentença)
class CorteBotao(discord.ui.DynamicItem[discord.ui.Button], template=r"corte:(?P<acao>[a-z_]+):(?P<id>\d+)"):
    def __init__(self, acao: str, ident: int, rotulo: str, emoji: str, estilo: discord.ButtonStyle, row: Optional[int] = None) -> None:
        super().__init__(discord.ui.Button(label=rotulo, emoji=emoji, style=estilo, custom_id=f"corte:{acao}:{ident}", row=row))
        self.acao, self.ident = acao, ident

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match, /):  # type: ignore[override]
        return cls(match["acao"], int(match["id"]), item.label or "", str(item.emoji or ""), item.style, item.row)

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Corte")
        if cog is None:
            await responder(interaction, "⚠️ O módulo de cortes está desligado.")
            return
        await cog.despachar(interaction, self.acao, self.ident)  # type: ignore[attr-defined]


def painel_da_corte(corte_id: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    for acao, (rotulo, emoji, estilo, row) in ROTULOS_BOTAO.items():
        view.add_item(CorteBotao(acao, corte_id, rotulo, emoji, estilo, row))
    return view


def botoes_de_aprovacao(sentenca_id: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(CorteBotao("aprovar", sentenca_id, "Aprovar", "✅", discord.ButtonStyle.success))
    view.add_item(CorteBotao("recusar", sentenca_id, "Recusar", "⛔", discord.ButtonStyle.danger))
    return view


# ---------------------------------------------------------------- formulários
class ProvaModal(discord.ui.Modal, title="Anexar prova"):
    conteudo = discord.ui.TextInput(label="Link (vídeo/print) ou descrição da prova", style=discord.TextStyle.paragraph, min_length=5, max_length=900)

    def __init__(self, cog: "Corte", corte_id: int) -> None:
        super().__init__()
        self.cog, self.corte_id = cog, corte_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.adicionar_prova(interaction, self.corte_id, str(self.conteudo.value))


class ConvocarModal(discord.ui.Modal, title="Convocar para a corte"):
    quem = discord.ui.TextInput(label="ID do Discord ou @menção", min_length=5, max_length=40)

    def __init__(self, cog: "Corte", corte_id: int) -> None:
        super().__init__()
        self.cog, self.corte_id = cog, corte_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.convocar(interaction, self.corte_id, str(self.quem.value))


class NotaModal(discord.ui.Modal, title="Nota interna (só a equipe vê)"):
    texto = discord.ui.TextInput(label="Nota", style=discord.TextStyle.paragraph, min_length=3, max_length=900)

    def __init__(self, cog: "Corte", corte_id: int) -> None:
        super().__init__()
        self.cog, self.corte_id = cog, corte_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if not await self.cog.exigir_equipe(interaction):
            return
        await self.cog.bot.banco.nota_add(self.corte_id, interaction.user.id, str(self.texto.value).strip())
        await responder(interaction, "📝 Nota guardada. Só a equipe vê.")


class SentencaModal(discord.ui.Modal):
    def __init__(self, cog: "Corte", corte_id: int, medida: str) -> None:
        m = regras.MEDIDAS[medida]
        super().__init__(title=m.rotulo[:45])
        self.cog, self.corte_id, self.medida = cog, corte_id, medida
        self.motivo = discord.ui.TextInput(label="Motivo (fica registrado)", style=discord.TextStyle.paragraph, min_length=regras.MIN_MOTIVO, max_length=regras.MAX_MOTIVO)
        self.add_item(self.motivo)
        self.duracao: Optional[discord.ui.TextInput] = None
        self.detalhes: Optional[discord.ui.TextInput] = None
        if m.usa_duracao:
            self.duracao = discord.ui.TextInput(label="Duração (ex.: 2d, 12h, 30m)", max_length=12, required=m.exige_duracao)
            self.add_item(self.duracao)
        if m.exige_itens:
            self.detalhes = discord.ui.TextInput(label="Itens (ex.: diamond:64, netherite_ingot:5)", style=discord.TextStyle.paragraph, max_length=600)
            self.add_item(self.detalhes)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        seg = 0
        if self.duracao is not None and str(self.duracao.value).strip():
            seg = parse_duracao(str(self.duracao.value)) or 0
            if not seg:
                await responder(interaction, "⚠️ Duração inválida. Use algo como `3d`, `12h` ou `30m`.")
                return
        detalhes = str(self.detalhes.value).strip() if self.detalhes is not None else ""
        await self.cog.propor(interaction, self.corte_id, self.medida, seg, str(self.motivo.value).strip(), detalhes)


class RecusaModal(discord.ui.Modal, title="Recusar sentença"):
    nota = discord.ui.TextInput(label="Por que recusa?", style=discord.TextStyle.paragraph, min_length=5, max_length=400)

    def __init__(self, cog: "Corte", sentenca_id: int) -> None:
        super().__init__()
        self.cog, self.sentenca_id = cog, sentenca_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.decidir(interaction, self.sentenca_id, aprovar=False, nota=str(self.nota.value).strip())


class EncerrarModal(discord.ui.Modal, title="Encerrar corte"):
    veredito = discord.ui.TextInput(label="Veredito (resumo da decisão)", style=discord.TextStyle.paragraph, min_length=10, max_length=900)

    def __init__(self, cog: "Corte", corte_id: int) -> None:
        super().__init__()
        self.cog, self.corte_id = cog, corte_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.encerrar(interaction, self.corte_id, str(self.veredito.value).strip())


class EscolherMedida(discord.ui.View):
    """Menu efêmero com as medidas da escala; escolher uma abre o formulário dela."""

    def __init__(self, cog: "Corte", corte_id: int, autor_id: int) -> None:
        super().__init__(timeout=300)
        self.cog, self.corte_id, self.autor_id = cog, corte_id, autor_id
        opcoes = [discord.SelectOption(label=m.rotulo[:100], value=m.chave, description=(("⚠️ grave: 2º admin. " if m.grave else "") + m.descricao)[:100]) for m in regras.MEDIDAS.values()]
        select = discord.ui.Select(placeholder="Escolha a medida", options=opcoes, min_values=1, max_values=1)
        select.callback = self._escolhida  # type: ignore[assignment]
        self.add_item(select)

    async def _escolhida(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.autor_id:
            await responder(interaction, "Este menu não é seu.")
            return
        medida = str(interaction.data["values"][0])  # type: ignore[index]
        await interaction.response.send_modal(SentencaModal(self.cog, self.corte_id, medida))


# ---------------------------------------------------------------- cog
class Corte(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(CorteBotao)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(CorteBotao)

    # ------------------------------------------------------------ permissões
    async def exigir_equipe(self, interaction: discord.Interaction) -> bool:
        if isinstance(interaction.user, discord.Member) and await nivel_do_membro(self.bot, interaction.user) >= config.NIVEL_STAFF:
            return True
        await responder(interaction, "⛔ Só a equipe (Staff ou acima) pode fazer isso na corte.")
        return False

    async def _permite(self, membro: discord.abc.User, permissao: str) -> bool:
        return isinstance(membro, discord.Member) and await tem_permissao(self.bot, membro, permissao)

    # ------------------------------------------------------------ abrir
    async def _categoria(self, guild: discord.Guild) -> discord.CategoryChannel:
        banco = self.bot.banco
        cid = await banco.get_config_int(guild.id, "categoria_equipe_cortes")
        cat = guild.get_channel(cid) if cid else None
        if isinstance(cat, discord.CategoryChannel):
            return cat
        header_staff, header_helper = await ids_header(self.bot, guild.id)
        ow: dict = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
        if guild.me is not None:
            ow[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True, embed_links=True)
        for rid in cargos_que_veem(config.NIVEL_STAFF, await banco.cargos_por_nivel(guild.id), header_staff, header_helper):
            cargo = guild.get_role(rid)
            if cargo is not None:
                ow[cargo] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True, embed_links=True, manage_messages=True)
        cat = await guild.create_category("⚖️ CORTES", overwrites=ow, reason="Cortes da equipe")
        await banco.set_config(guild.id, "categoria_equipe_cortes", str(cat.id))
        return cat

    async def abrir_corte(self, guild: discord.Guild, autor: discord.Member, nick: str, infracao: str, resumo: str, incidente_id: int = 0) -> tuple[Optional[discord.TextChannel], str]:
        """Cria a corte. Devolve (canal, mensagem). Sem canal = a mensagem explica o erro."""
        banco = self.bot.banco
        nick = nick.strip()
        chave = regras.infracao_valida(infracao, INFRACOES)
        if chave is None:
            return None, "Infração inválida. Use: " + ", ".join(INFRACOES)
        if incidente_id and await banco.inc_obter(incidente_id) is None:
            return None, f"O incidente #{incidente_id} não existe."
        vinculo = await banco.mc_vinculo_por_nome(guild.id, nick)
        user_id = int(vinculo["user_id"]) if vinculo is not None else 0
        acusado = guild.get_member(user_id) if user_id else None
        corte_id, numero = await banco.corte_criar(guild.id, acusado_nick=nick, acusado_user_id=user_id, infracao=chave, resumo=resumo, aberta_por=autor.id, incidente_id=incidente_id)
        try:
            categoria = await self._categoria(guild)
            ow = dict(categoria.overwrites)
            if acusado is not None:  # o acusado entra para se defender
                ow[acusado] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True, embed_links=True)
            canal = await guild.create_text_channel(regras.nome_do_canal(numero, nick), category=categoria, overwrites=ow, topic=f"Corte #{numero} · {nick} · {INFRACOES[chave]}", reason=f"Corte #{numero}")
        except discord.HTTPException:
            log.exception("Não consegui criar o canal da corte #%s", numero)
            await banco.corte_atualizar(corte_id, estado="encerrada", veredito="Falha ao criar o canal.")
            return None, "Não consegui criar o canal (confira as permissões do bot: Gerenciar Canais)."
        await banco.corte_atualizar(corte_id, canal_id=canal.id)
        e = embed(f"⚖️ Corte #{numero} — {discord.utils.escape_markdown(nick)}", None, config.COR_PRINCIPAL)
        e.add_field(name="Infração", value=INFRACOES[chave])
        e.add_field(name="Aberta por", value=autor.mention)
        e.add_field(name="Acusado", value=acusado.mention if acusado is not None else f"{discord.utils.escape_markdown(nick)} (sem Discord ligado: a equipe o avisa dentro do jogo)")
        if resumo.strip():
            e.add_field(name="Resumo", value=truncar(resumo.strip(), 1000), inline=False)
        if incidente_id:
            inc = await banco.inc_obter(incidente_id)
            e.add_field(name=f"Incidente #{incidente_id}", value=truncar(f"{inc['descricao'] or '(sem descrição do denunciante)'}", 500), inline=False)
            await banco.inc_evidencia(incidente_id, "equipe", "corte", f"Corte #{numero} aberta por {autor}", ator=str(autor))
        e.add_field(
            name="Como funciona",
            value="1. Cada parte pode **anexar provas** e explicar sua versão aqui.\n2. A equipe delibera em particular e **propõe uma sentença**.\n3. Punições graves precisam da **aprovação de outro administrador**.\n4. A corte é **encerrada com um veredito** e a conversa fica registrada.\n\n_Suspeita não é prova: decide-se pelas provas._",
            inline=False,
        )
        msg = await canal.send(content=acusado.mention if acusado is not None else None, embed=e, view=painel_da_corte(corte_id), allowed_mentions=discord.AllowedMentions(users=True))
        try:
            await msg.pin()
        except discord.HTTPException:
            pass
        await banco.auditar(guild.id, ator_tipo="discord", ator_id=autor.id, ator_nome=str(autor), acao="corte_aberta", alvo_tipo="jogador", alvo_id=user_id or nick, alvo_nome=nick, depois=f"corte #{numero} ({chave})", motivo=resumo or "")
        return canal, f"⚖️ Corte #{numero} aberta: {canal.mention}"

    # ------------------------------------------------------------ cliques
    async def despachar(self, interaction: discord.Interaction, acao: str, ident: int) -> None:
        banco = self.bot.banco
        if acao in ("aprovar", "recusar"):
            if acao == "recusar":
                if await self._pode_decidir(interaction, ident):
                    await interaction.response.send_modal(RecusaModal(self, ident))
            else:
                await self.decidir(interaction, ident, aprovar=True)
            return
        corte = await banco.corte_obter(ident)
        if corte is None:
            await responder(interaction, "⚠️ Esta corte não existe mais.")
            return
        if corte["estado"] != "aberta" and acao != "notas":
            await responder(interaction, "🔒 Esta corte já foi encerrada.")
            return
        if acao == "prova":
            membro_ok = isinstance(interaction.user, discord.Member) and (interaction.user.id == corte["acusado_user_id"] or await nivel_do_membro(self.bot, interaction.user) >= config.NIVEL_STAFF)
            if not membro_ok:
                await responder(interaction, "⛔ Só a equipe e o acusado podem anexar provas.")
                return
            await interaction.response.send_modal(ProvaModal(self, ident))
            return
        if not await self.exigir_equipe(interaction):
            return
        if acao == "convocar":
            await interaction.response.send_modal(ConvocarModal(self, ident))
        elif acao == "nota":
            await interaction.response.send_modal(NotaModal(self, ident))
        elif acao == "notas":
            await self._ver_notas(interaction, ident)
        elif acao == "sentenca":
            await interaction.response.send_message("Escolha a medida da escala:", view=EscolherMedida(self, ident, interaction.user.id), ephemeral=True)
        elif acao == "encerrar":
            await interaction.response.send_modal(EncerrarModal(self, ident))

    async def _ver_notas(self, interaction: discord.Interaction, corte_id: int) -> None:
        banco = self.bot.banco
        notas = await banco.notas_listar(corte_id)
        provas = await banco.provas_listar(corte_id)
        sents = await banco.sentencas_listar(corte_id)
        e = embed("📋 Notas internas e situação (só a equipe vê)", None, config.COR_INFO)
        e.add_field(name=f"Notas ({len(notas)})", value=truncar("\n".join(f"<t:{n['criada_em']}:d> <@{n['autor_id']}>: {truncar(n['texto'], 150)}" for n in notas) or "Nenhuma.", 1000), inline=False)
        e.add_field(name=f"Provas ({len(provas)})", value=truncar("\n".join(f"#{p['id']} <@{p['autor_id']}>: {truncar(p['conteudo'], 100)}" for p in provas) or "Nenhuma.", 1000), inline=False)
        e.add_field(name=f"Sentenças ({len(sents)})", value=truncar("\n".join(f"#{s['id']} {regras.MEDIDAS[s['medida']].rotulo} · `{s['estado']}`" for s in sents) or "Nenhuma.", 1000), inline=False)
        await interaction.response.send_message(embed=e, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    async def adicionar_prova(self, interaction: discord.Interaction, corte_id: int, conteudo: str) -> None:
        banco = self.bot.banco
        corte = await banco.corte_obter(corte_id)
        if corte is None or corte["estado"] != "aberta" or not isinstance(interaction.user, discord.Member):
            await responder(interaction, "⚠️ Corte indisponível.")
            return
        eh_equipe = await nivel_do_membro(self.bot, interaction.user) >= config.NIVEL_STAFF
        if not eh_equipe and interaction.user.id != corte["acusado_user_id"]:
            await responder(interaction, "⛔ Só a equipe e o acusado podem anexar provas.")
            return
        conteudo = conteudo.strip()
        tipo = "link" if conteudo.lower().startswith(("http://", "https://")) else "texto"
        pid = await banco.prova_add(corte_id, interaction.user.id, tipo, conteudo)
        quem = "pela defesa" if not eh_equipe else "pela equipe"
        e = embed(f"📎 Prova #{pid} ({quem})", truncar(conteudo, 1500), config.COR_INFO)
        e.set_footer(text=f"Registrada por {interaction.user.display_name}")
        if interaction.channel is not None:
            await interaction.channel.send(embed=e, allowed_mentions=discord.AllowedMentions.none())  # type: ignore[union-attr]
        await responder(interaction, "✅ Prova registrada na corte.")

    async def convocar(self, interaction: discord.Interaction, corte_id: int, quem: str) -> None:
        guild = interaction.guild
        canal = interaction.channel
        if guild is None or not isinstance(canal, discord.TextChannel) or not await self.exigir_equipe(interaction):
            return
        digitos = "".join(ch for ch in quem if ch.isdigit())
        membro = guild.get_member(int(digitos)) if digitos else None
        if membro is None:
            await responder(interaction, "⚠️ Não encontrei essa pessoa no servidor.")
            return
        await canal.set_permissions(membro, view_channel=True, send_messages=True, read_message_history=True, attach_files=True, reason=f"Convocação para a corte (por {interaction.user})")
        await canal.send(f"👤 {membro.mention} foi convocado(a) para esta corte por {interaction.user.mention}.", allowed_mentions=discord.AllowedMentions(users=True))
        await responder(interaction, "✅ Convocação feita.")

    # ------------------------------------------------------------ sentença
    async def propor(self, interaction: discord.Interaction, corte_id: int, medida: str, duracao_s: int, motivo: str, detalhes: str) -> None:
        banco = self.bot.banco
        guild = interaction.guild
        corte = await banco.corte_obter(corte_id)
        if guild is None or corte is None or corte["estado"] != "aberta" or not await self.exigir_equipe(interaction):
            return
        m = regras.MEDIDAS[medida]
        provas = await banco.provas_listar(corte_id)
        erros = regras.validar_proposta(medida, duracao_s, motivo, detalhes, len(provas))
        if erros:
            await responder(interaction, "⚠️ " + "\n⚠️ ".join(erros))
            return
        grave = regras.e_grave(medida, duracao_s)
        if grave:
            canal_ap = await self._canal_aprovacoes(guild)
            if canal_ap is None:
                await responder(interaction, "⚠️ Punição grave precisa do canal #aprovacoes. Peça a um Admin para rodar `/administracao setup`.")
                return
        elif not await self._permite(interaction.user, m.permissao):
            await responder(interaction, f"⛔ Você não tem a permissão `{m.permissao}` para aplicar esta medida.")
            return
        sid = await banco.sentenca_criar(corte_id, medida=medida, duracao_s=duracao_s, detalhes=detalhes, motivo=motivo, grave=grave, proposta_por=interaction.user.id)
        if not grave:
            await banco.sentenca_decidir(sid, "aprovada", interaction.user.id, "aplicação direta (medida não grave)")
            await interaction.response.defer(ephemeral=True)
            texto = await self.aplicar(guild, corte, await banco.sentenca_obter(sid), interaction.user)
            await interaction.followup.send(f"✅ {m.rotulo}: {texto}", ephemeral=True)
            return
        e = self._embed_sentenca(corte, await banco.sentenca_obter(sid), len(provas))
        msg = await canal_ap.send(embed=e, view=botoes_de_aprovacao(sid), allowed_mentions=discord.AllowedMentions.none())  # type: ignore[union-attr]
        await banco.sentenca_atualizar(sid, msg_aprovacao_id=msg.id)
        canal_corte = guild.get_channel(corte["canal_id"])
        if isinstance(canal_corte, discord.TextChannel):
            await canal_corte.send(embed=embed("⏳ Sentença em análise", f"Uma medida grave (**{m.rotulo}**) foi proposta e espera a aprovação de outro administrador.", config.COR_AVISO))
        await responder(interaction, f"⏳ Medida grave enviada para aprovação em {canal_ap.mention}.")  # type: ignore[union-attr]

    def _embed_sentenca(self, corte, sent, n_provas: int) -> discord.Embed:
        m = regras.MEDIDAS[sent["medida"]]
        e = embed(f"⚖️ Aprovação — Corte #{corte['numero']}: {m.rotulo}", None, config.COR_AVISO)
        e.add_field(name="Acusado", value=discord.utils.escape_markdown(corte["acusado_nick"]))
        e.add_field(name="Proposta por", value=f"<@{sent['proposta_por']}>")
        e.add_field(name="Provas na corte", value=str(n_provas))
        if sent["duracao_s"]:
            e.add_field(name="Duração", value=formatar_duracao(sent["duracao_s"]))
        if sent["detalhes"] and m.exige_itens:
            itens, _ = regras.parse_itens(sent["detalhes"])
            e.add_field(name="Itens", value=regras.resumo_itens(itens))
        e.add_field(name="Motivo", value=truncar(sent["motivo"], 800), inline=False)
        e.add_field(name="Canal da corte", value=f"<#{corte['canal_id']}>", inline=False)
        e.set_footer(text="Precisa de OUTRO administrador (quem propôs não aprova). A decisão fica na auditoria.")
        return e

    async def _canal_aprovacoes(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        cid = await self.bot.banco.get_config_int(guild.id, "canal_equipe_aprovacoes")
        canal = guild.get_channel(cid) if cid else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def _pode_decidir(self, interaction: discord.Interaction, sentenca_id: int) -> bool:
        sent = await self.bot.banco.sentenca_obter(sentenca_id)
        if sent is None or sent["estado"] != "proposta":
            await responder(interaction, "ℹ️ Esta sentença já foi decidida.")
            return False
        m = regras.MEDIDAS[sent["medida"]]
        ok, motivo = regras.pode_aprovar(sent["proposta_por"], interaction.user.id, await self._permite(interaction.user, m.permissao))
        if not ok:
            await responder(interaction, f"⛔ {motivo}")
        return ok

    async def decidir(self, interaction: discord.Interaction, sentenca_id: int, *, aprovar: bool, nota: str = "") -> None:
        banco = self.bot.banco
        guild = interaction.guild
        if guild is None or not await self._pode_decidir(interaction, sentenca_id):
            return
        sent = await banco.sentenca_obter(sentenca_id)
        corte = await banco.corte_obter(sent["corte_id"])
        if corte is None or corte["estado"] != "aberta":
            await responder(interaction, "⚠️ A corte desta sentença já foi encerrada.")
            return
        if aprovar and sent["grave"] and not await banco.provas_listar(corte["id"]):
            await responder(interaction, "⚠️ Não há provas registradas na corte. Peça que sejam anexadas antes de aprovar.")
            return
        if not await banco.sentenca_decidir(sentenca_id, "aprovada" if aprovar else "recusada", interaction.user.id, nota):
            await responder(interaction, "ℹ️ Outra pessoa decidiu primeiro.")
            return
        await banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="corte_aprovacao" if aprovar else "corte_recusa", alvo_tipo="jogador", alvo_id=corte["acusado_user_id"] or corte["acusado_nick"], alvo_nome=corte["acusado_nick"], antes=f"{regras.MEDIDAS[sent['medida']].rotulo} (proposta por {sent['proposta_por']})", depois="aprovada" if aprovar else "recusada", motivo=nota or sent["motivo"])
        await interaction.response.defer(ephemeral=True)
        if aprovar:
            texto = await self.aplicar(guild, corte, await banco.sentenca_obter(sentenca_id), interaction.user)
        else:
            texto = "recusada"
            canal = guild.get_channel(corte["canal_id"])
            if isinstance(canal, discord.TextChannel):
                await canal.send(embed=embed("⛔ Sentença recusada", f"**{regras.MEDIDAS[sent['medida']].rotulo}** não foi aprovada.\n{truncar(nota, 400)}", config.COR_ERRO))
        if interaction.message is not None:
            e = interaction.message.embeds[0] if interaction.message.embeds else embed("Aprovação")
            e.color = discord.Colour(config.COR_OK if aprovar else config.COR_ERRO)
            e.set_footer(text=f"{'Aprovada' if aprovar else 'Recusada'} por {interaction.user} · {texto}"[:200])
            try:
                await interaction.message.edit(embed=e, view=None)
            except discord.HTTPException:
                pass
        await interaction.followup.send(f"{'✅' if aprovar else '⛔'} {texto}", ephemeral=True)

    async def aplicar(self, guild: discord.Guild, corte, sent, quem: discord.abc.User) -> str:
        """Aplica uma sentença já aprovada. Devolve o texto do resultado e atualiza o estado."""
        banco = self.bot.banco
        medida = sent["medida"]
        m = regras.MEDIDAS[medida]
        nick, user_id = corte["acusado_nick"], int(corte["acusado_user_id"] or 0)
        motivo = f"[Corte #{corte['numero']}] {sent['motivo']}"
        duracao = int(sent["duracao_s"] or 0)
        estado, texto = "aplicada", ""
        try:
            if medida == "advertencia":
                numero = await registrar_caso(self.bot, guild, "warn", user_id, quem.id, motivo)
                texto = f"advertência registrada (caso #{numero})"
            elif medida in ("restricao", "restauracao"):
                numero = await registrar_caso(self.bot, guild, medida, user_id, quem.id, motivo, duracao_s=duracao or None)
                texto = f"registrada (caso #{numero}); a staff executa a medida manualmente"
            elif medida in ("suspensao", "exilio", "ban"):
                provas = await banco.provas_listar(corte["id"])
                prova = f"Corte #{corte['numero']}: {len(provas)} prova(s) registrada(s)" if medida == "ban" and provas else ""
                r = await ban_pelo_jogo(self.bot, guild, nick=nick, motivo=motivo, prova=prova, por_nome=str(quem), origem="discord", tipo="ban" if medida == "ban" else "exilio", duracao_s=duracao, preventiva=medida == "suspensao")
                texto = texto_do_ban_do_jogo(r)
            else:  # fila para o jogo (o jogador precisa estar online para a ação valer)
                if medida == "liberar_prisao":
                    await banco.acao_cancelar_pendentes(guild.id, nick, "prisao")
                dados: dict = {"motivo": sent["motivo"], "corte": corte["numero"]}
                if medida == "confisco":
                    dados["itens"] = regras.parse_itens(sent["detalhes"])[0]
                if medida == "prisao":
                    dados["duracao_s"] = duracao
                aid = await banco.acao_criar(guild.id, tipo=medida, alvo_nome=nick, dados=dados, corte_id=corte["id"], sentenca_id=sent["id"])
                tipo_caso = {"confisco": "confisco", "prisao": "prisao", "liberar_prisao": "prisao"}.get(medida, "limpeza_jogo")
                await registrar_caso(self.bot, guild, tipo_caso, user_id, quem.id, motivo, duracao_s=duracao or None)
                estado, texto = "aprovada", f"na fila do jogo (ação #{aid}); vale quando {discord.utils.escape_markdown(nick)} estiver online"
        except Exception:
            log.exception("Falha ao aplicar a sentença %s", sent["id"])
            estado, texto = "falhou", "erro ao aplicar (veja os logs do bot); a sentença continua registrada"
        await banco.sentenca_atualizar(sent["id"], estado=estado, resultado=texto, aplicada_em=int(datetime.now().timestamp()) if estado == "aplicada" else 0)
        await banco.auditar(guild.id, ator_tipo="discord", ator_id=quem.id, ator_nome=str(quem), acao=f"corte_{medida}", alvo_tipo="jogador", alvo_id=user_id or nick, alvo_nome=nick, depois=texto, motivo=motivo, resultado="falha" if estado == "falhou" else "ok")
        canal = guild.get_channel(corte["canal_id"])
        if isinstance(canal, discord.TextChannel):
            cor = config.COR_ERRO if estado == "falhou" else config.COR_OK
            e = embed(f"⚖️ Sentença: {m.rotulo}", f"{truncar(sent['motivo'], 500)}\n\n**Resultado:** {texto}", cor)
            if duracao:
                e.add_field(name="Duração", value=formatar_duracao(duracao))
            await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        return texto

    async def resultado_acao(self, guild: discord.Guild, acao, estado: str, texto: str, itens: list) -> None:
        """O jogo respondeu a uma ação da fila: atualiza a sentença e avisa a corte."""
        banco = self.bot.banco
        if acao["sentenca_id"]:
            sent = await banco.sentenca_obter(acao["sentenca_id"])
            if sent is not None:
                await banco.sentenca_atualizar(sent["id"], estado="aplicada" if estado == "aplicada" else "falhou", resultado=truncar(texto, 450), aplicada_em=int(datetime.now().timestamp()))
        corte = await banco.corte_obter(acao["corte_id"]) if acao["corte_id"] else None
        if corte is not None:
            canal = guild.get_channel(corte["canal_id"])
            if isinstance(canal, discord.TextChannel):
                e = embed("🎮 Aplicado no jogo" if estado == "aplicada" else "⚠️ Falha no jogo", truncar(texto, 1500), config.COR_OK if estado == "aplicada" else config.COR_ERRO)
                if itens:
                    e.add_field(name="Itens removidos", value=truncar(regras.resumo_itens(itens), 900), inline=False)
                await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        await banco.auditar(guild.id, ator_tipo="jogo", ator_nome="addon", acao=f"jogo_{acao['tipo']}", alvo_tipo="jogador", alvo_nome=acao["alvo_nome"], depois=estado, motivo=truncar(texto, 400), resultado="ok" if estado == "aplicada" else "falha")

    # ------------------------------------------------------------ encerrar
    async def _transcricao(self, canal: discord.TextChannel, corte) -> str:
        linhas = [f"Corte #{corte['numero']} · acusado: {corte['acusado_nick']} · infração: {corte['infracao']} · canal: #{canal.name}", f"Gerado em {datetime.now():%d/%m/%Y %H:%M}", "-" * 60]
        n = 0
        async for msg in canal.history(limit=LIMITE_TRANSCRICAO, oldest_first=True):
            n += 1
            conteudo = msg.content or ("[embed] " + " | ".join(filter(None, (e.title or "" for e in msg.embeds))) if msg.embeds else "")
            linhas.append(f"[{msg.created_at:%d/%m/%Y %H:%M}] {msg.author} ({msg.author.id}): {conteudo} {' '.join(a.url for a in msg.attachments)}".rstrip())
        if n >= LIMITE_TRANSCRICAO:
            linhas.append(f"[transcrição limitada às primeiras {LIMITE_TRANSCRICAO} mensagens]")
        return "\n".join(linhas)

    async def encerrar(self, interaction: discord.Interaction, corte_id: int, veredito: str) -> None:
        banco = self.bot.banco
        guild = interaction.guild
        corte = await banco.corte_obter(corte_id)
        if guild is None or corte is None or not await self.exigir_equipe(interaction):
            return
        if not await banco.corte_encerrar(corte_id, interaction.user.id, veredito):
            await responder(interaction, "⚠️ Não dá para encerrar: há sentença esperando aprovação (ou a corte já foi encerrada).")
            return
        await interaction.response.defer(ephemeral=True)
        canal = guild.get_channel(corte["canal_id"])
        if isinstance(canal, discord.TextChannel):
            sents = await banco.sentencas_listar(corte_id)
            e = embed(f"🔒 Corte #{corte['numero']} encerrada", truncar(veredito, 1500), config.COR_OK)
            e.add_field(name="Sentenças", value=truncar("\n".join(f"{regras.MEDIDAS[s['medida']].rotulo}: `{s['estado']}`" for s in sents) or "Nenhuma (arquivada sem punição).", 900), inline=False)
            e.set_footer(text=f"Encerrada por {interaction.user}")
            await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
            try:
                texto = await self._transcricao(canal, corte)
                import io

                await enviar_log(self.bot, guild, "logs_mod", embed=embed(f"📜 Transcrição da corte #{corte['numero']}", f"Veredito: {truncar(veredito, 800)}", config.COR_INFO), arquivo=discord.File(io.BytesIO(texto.encode("utf-8")), filename=f"corte-{corte['numero']:03d}.txt"), espelho="decisoes")
            except Exception:
                log.warning("Falha ao gerar a transcrição da corte %s", corte_id, exc_info=True)
            try:  # o canal fica para consulta, mas ninguém escreve mais nele (a equipe segue lendo)
                for alvo, ov in list(canal.overwrites.items()):
                    if isinstance(alvo, discord.Member) and ov.send_messages:
                        await canal.set_permissions(alvo, overwrite=discord.PermissionOverwrite(view_channel=True, read_message_history=True, send_messages=False), reason="Corte encerrada")
                await canal.edit(name=f"encerrada-{canal.name}"[:100], reason="Corte encerrada")
            except discord.HTTPException:
                log.warning("Não consegui trancar o canal da corte %s", corte_id, exc_info=True)
        if corte["incidente_id"]:
            await banco.inc_evidencia(corte["incidente_id"], "equipe", "corte", f"Corte #{corte['numero']} encerrada: {truncar(veredito, 300)}", ator=str(interaction.user))
        await banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="corte_encerrada", alvo_tipo="jogador", alvo_id=corte["acusado_user_id"] or corte["acusado_nick"], alvo_nome=corte["acusado_nick"], depois=f"corte #{corte['numero']}", motivo=veredito)
        await interaction.followup.send("🔒 Corte encerrada e transcrição enviada ao log.", ephemeral=True)

    # ------------------------------------------------------------ comandos
    corte = app_commands.Group(name="corte", description="Cortes da equipe (julgamento de casos).", guild_only=True)

    @corte.command(name="abrir", description="Abre uma corte para um jogador.")
    @app_commands.describe(nick="Nick do jogador no Minecraft", infracao="Tipo de infração", resumo="O que aconteceu", incidente="Número do incidente ligado (opcional)")
    @app_commands.choices(infracao=[app_commands.Choice(name=v, value=k) for k, v in INFRACOES.items()])
    @exigir_nivel(config.NIVEL_STAFF)
    async def cmd_abrir(self, interaction: discord.Interaction, nick: app_commands.Range[str, 2, 40], infracao: app_commands.Choice[str], resumo: app_commands.Range[str, 5, 800], incidente: Optional[int] = None) -> None:
        assert interaction.guild is not None and isinstance(interaction.user, discord.Member)
        await interaction.response.defer(ephemeral=True)
        _, msg = await self.abrir_corte(interaction.guild, interaction.user, nick, infracao.value, resumo, incidente or 0)
        await interaction.followup.send(msg, ephemeral=True)

    @corte.command(name="lista", description="Lista as cortes abertas.")
    @exigir_nivel(config.NIVEL_STAFF)
    async def cmd_lista(self, interaction: discord.Interaction) -> None:
        linhas = await self.bot.banco.corte_listar(interaction.guild_id or 0, "aberta", 20)
        texto = "\n".join(f"**#{r['numero']}** · {discord.utils.escape_markdown(r['acusado_nick'])} · {INFRACOES.get(r['infracao'], r['infracao'])} · <#{r['canal_id']}>" for r in linhas)
        await interaction.response.send_message(embed=embed("⚖️ Cortes abertas", texto or "Nenhuma.", config.COR_INFO), ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Corte(bot))
