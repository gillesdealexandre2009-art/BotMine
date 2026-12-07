"""Callmaker (📞・callmaker): calls de voz temporárias criadas pelos membros, a partir do nível 5, com tudo controlado por painel.

- Cada pessoa tem **uma** call. Ela nasce numa categoria, com permissões montadas pela Kiza: dono, convidados, clãs liberados e equipe entram;
  em call **aberta** qualquer Membro entra; em **fechada** só quem foi liberado.
- O painel do canal cria a call (tema, modo, clãs), cria a "call do meu clã" com um clique e abre o controle (convidar, remover e bloquear,
  trancar, renomear, limite, tema, clãs, passar a coroa, encerrar). Os mesmos botões ficam no chat da própria call.
- Call vazia por alguns minutos é apagada sozinha. Nada de permissão de administração é dado a ninguém.
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import TYPE_CHECKING, Any, Callable, Optional

import discord
from discord.http import Route
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_callmaker as T
from database.util import agora
from utils.helpers import embed, nivel_por_xp, publicar_ou_editar, rank_do_nivel, responder
from utils.permissoes import exigir_nivel, nivel_do_membro
from utils.views import BaseView, DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.callmaker")

NIVEL_MIN = 5
MAX_CALLS = 20
MAX_LISTA = 20
LIMITE_MAX = 25
TITULO_MIN, TITULO_MAX = 2, 30
STATUS_MAX = 100
VAZIA_S = 180      # call vazia por mais que isso é apagada
GRACA_S = 120      # tempo extra para a pessoa entrar na call recém-criada
BITRATE = 96000
TEMAS: dict[str, tuple[str, str]] = {
    "resenha": ("Resenha", "💬"), "jogando": ("Jogando", "🎮"), "musica": ("Música", "🎧"), "estudo": ("Estudo", "📚"),
    "madrugada": ("Madrugada", "🌙"), "festa": ("Festa", "🎉"), "cla": ("Clã", "🏰"),
}
_LINK = re.compile(r"(?:https?://|www\.)\S+|\b\S+\.(?:com|net|org|gg|io|br|me|tv|xyz)\b", re.I)
_CONTROLE = re.compile(r"[\x00-\x1f\x7f​-‏‪-‮⁦-⁩@#`*_~|>]")
ENTRAR = dict(view_channel=True, connect=True, speak=True, stream=True, use_voice_activation=True)


# ------------------------------------------------------------------ funções puras (testáveis)
def limpar_titulo(txt: Optional[str]) -> str:
    t = _CONTROLE.sub(" ", _LINK.sub("", txt or ""))
    return " ".join(t.split())[:TITULO_MAX].strip()


def limpar_status(txt: Optional[str]) -> str:
    """Status do canal de voz: sem links, menções nem caracteres de controle, até 100 letras."""
    t = _CONTROLE.sub(" ", _LINK.sub("", txt or ""))
    return " ".join(t.split())[:STATUS_MAX].strip()


def titulo_valido(t: str) -> bool:
    return TITULO_MIN <= len(t) <= TITULO_MAX


def ler_limite(txt: Optional[str]) -> Optional[int]:
    t = (txt or "").strip()
    if not t:
        return 0
    return int(t) if t.isdigit() and int(t) <= LIMITE_MAX else None


def nome_canal(tema: str, titulo: str, modo: str) -> str:
    emoji = TEMAS.get(tema, TEMAS["resenha"])[1]
    return f"{emoji}・{titulo}{' 🔒' if modo == 'fechada' else ''}"[:100]


def montar_overwrites(*, padrao: Any, eu: Any, dono: Any, modo: str, membro_role: Any, staff_roles: list, clan_roles: list, convidados: list, bloqueados: list) -> dict:
    """Permissões completas da call. Dono, convidados, clãs liberados e equipe entram; aberta libera o cargo Membro; bloqueados nunca entram."""
    po = discord.PermissionOverwrite
    ow: dict = {padrao: po(view_channel=False, connect=False)}
    if membro_role is not None:
        ow[membro_role] = po(**ENTRAR) if modo == "aberta" else po(view_channel=False, connect=False)
    elif modo == "aberta":
        ow[padrao] = po(**ENTRAR)
    for r in clan_roles:
        ow[r] = po(**ENTRAR)
    for r in staff_roles:
        ow[r] = po(view_channel=True, connect=True, move_members=True, mute_members=True)
    for u in convidados:
        ow[u] = po(**ENTRAR)
    for u in bloqueados:
        ow[u] = po(view_channel=False, connect=False)
    ow[dono] = po(**ENTRAR)
    ow[eu] = po(view_channel=True, connect=True, manage_channels=True, manage_roles=True, move_members=True)
    return ow


def linha_da_call(row: dict, canal: Any) -> str:
    emoji = TEMAS.get(row["tema"], TEMAS["resenha"])[1]
    n = len(getattr(canal, "members", []) or [])
    lim = getattr(canal, "user_limit", 0) or 0
    return f"{emoji} <#{row['canal_id']}> · {n}/{lim or '∞'} · {'🔒' if row['modo'] == 'fechada' else '🔓'} · <@{row['dono_id']}>"


# ------------------------------------------------------------------ interface
class PainelCallView(BaseView):
    """Painel público (persistente) do canal 📞・callmaker."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label=T.BOTAO_CRIAR, emoji="🎙️", style=discord.ButtonStyle.primary, custom_id="kiza:call:criar")
    async def criar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Callmaker")
        if cog is not None:
            await cog.abrir_criar(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label=T.BOTAO_CLA, emoji="🏰", style=discord.ButtonStyle.secondary, custom_id="kiza:call:cla")
    async def cla(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Callmaker")
        if cog is not None:
            await cog.call_do_cla(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label=T.BOTAO_MINHA, emoji="🎛️", style=discord.ButtonStyle.secondary, custom_id="kiza:call:minha")
    async def minha(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Callmaker")
        if cog is not None:
            await cog.abrir_minha(interaction)  # type: ignore[attr-defined]


class ControleCallView(BaseView):
    """Botões de controle. Persistente (no chat da call) lê a call pelo canal; efêmero ("Minha call") já sabe qual é."""

    ESPEC = [  # (ação, rótulo, emoji, estilo, linha)
        ("editar", T.BOTAO_EDITAR, "✏️", discord.ButtonStyle.secondary, 0),
        ("trancar", T.BOTAO_TRANCAR, "🔒", discord.ButtonStyle.secondary, 0),
        ("convidar", T.BOTAO_CONVIDAR, "🎟️", discord.ButtonStyle.primary, 0),
        ("remover", T.BOTAO_REMOVER, "🚪", discord.ButtonStyle.secondary, 0),
        ("clas", T.BOTAO_CLAS, "🏰", discord.ButtonStyle.secondary, 1),
        ("tema", T.BOTAO_TEMA, "🎭", discord.ButtonStyle.secondary, 1),
        ("coroa", T.BOTAO_COROA, "👑", discord.ButtonStyle.secondary, 1),
        ("encerrar", T.BOTAO_ENCERRAR, "🗑️", discord.ButtonStyle.danger, 1),
        ("status", T.BOTAO_STATUS, "📝", discord.ButtonStyle.secondary, 2),
    ]

    def __init__(self, persistente: bool = False, canal_id: Optional[int] = None, dono_id: Optional[int] = None) -> None:
        super().__init__(timeout=None if persistente else 600)
        self.canal_id, self.dono_id, self.persistente = canal_id, dono_id, persistente
        for acao, rotulo, emoji, estilo, linha in self.ESPEC:
            b = discord.ui.Button(label=rotulo, emoji=emoji, style=estilo, row=linha, custom_id=f"kiza:call:ctl:{acao}" if persistente else None)
            b.callback = self._fabricar(acao)  # type: ignore[method-assign]
            self.add_item(b)

    def _fabricar(self, acao: str) -> Callable:
        async def cb(interaction: discord.Interaction) -> None:
            cog = interaction.client.get_cog("Callmaker")
            if cog is not None:
                await cog.controle(interaction, acao, self.canal_id)  # type: ignore[attr-defined]
        return cb

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if self.persistente or self.dono_id is None or interaction.user.id == self.dono_id:
            return True
        await responder(interaction, T.SO_DONO)
        return False


class StatusModal(discord.ui.Modal):
    """Texto que aparece embaixo do nome do canal de voz (o "status" do Discord)."""

    def __init__(self, atual: str, ao_enviar: Callable) -> None:
        super().__init__(title=T.MODAL_STATUS)
        self.ao_enviar = ao_enviar
        self.status = discord.ui.TextInput(label=T.CAMPO_STATUS, placeholder=T.STATUS_PLACEHOLDER, default=atual[:STATUS_MAX], max_length=STATUS_MAX, required=False)
        self.add_item(self.status)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.ao_enviar(interaction, str(self.status))


class Escolha(DonoView):
    """View efêmera com UM seletor; `ao_escolher(interaction, valores)` roda quando a pessoa escolhe."""

    def __init__(self, dono_id: int, seletor: discord.ui.Item, ao_escolher: Callable) -> None:
        super().__init__(dono_id, timeout=300)

        async def cb(interaction: discord.Interaction) -> None:
            await ao_escolher(interaction, list(seletor.values))  # type: ignore[attr-defined]
        seletor.callback = cb  # type: ignore[method-assign]
        self.add_item(seletor)


class TituloLimiteModal(discord.ui.Modal):
    def __init__(self, titulo_janela: str, titulo: str, limite: int, ao_enviar: Callable) -> None:
        super().__init__(title=titulo_janela)
        self.ao_enviar = ao_enviar
        self.titulo = discord.ui.TextInput(label=T.CAMPO_TITULO, default=titulo, max_length=TITULO_MAX, required=True)
        self.limite = discord.ui.TextInput(label=T.CAMPO_LIMITE, default=str(limite) if limite else "", max_length=2, required=False)
        self.add_item(self.titulo)
        self.add_item(self.limite)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.ao_enviar(interaction, str(self.titulo), str(self.limite))


class CriarView(DonoView):
    """Escolhas da nova call (tema, modo, clãs) e o botão que abre o formulário de nome e limite."""

    def __init__(self, dono_id: int, cog: "Callmaker", opcoes_clas: list[tuple[str, str]]) -> None:
        super().__init__(dono_id, timeout=600)
        self.cog, self.tema, self.modo, self.clas = cog, "resenha", "aberta", []  # type: ignore[var-annotated]
        self.t = discord.ui.Select(placeholder=T.TEMA_PLACEHOLDER, row=0, options=[discord.SelectOption(label=n, value=k, emoji=e, default=k == "resenha") for k, (n, e) in TEMAS.items()])
        self.m = discord.ui.Select(placeholder=T.MODO_PLACEHOLDER, row=1, options=[
            discord.SelectOption(label=T.MODO_ABERTA, value="aberta", emoji="🔓", default=True), discord.SelectOption(label=T.MODO_FECHADA, value="fechada", emoji="🔒")])
        self.t.callback, self.m.callback = self._tema, self._modo  # type: ignore[method-assign]
        self.add_item(self.t)
        self.add_item(self.m)
        if opcoes_clas:
            self.c = discord.ui.Select(placeholder=T.CLAS_PLACEHOLDER, row=2, min_values=0, max_values=min(5, len(opcoes_clas)),
                                       options=[discord.SelectOption(label=rot[:100], value=cid) for cid, rot in opcoes_clas[:25]])
            self.c.callback = self._clas  # type: ignore[method-assign]
            self.add_item(self.c)

    @staticmethod
    def _marcar(sel: discord.ui.Select, valores: list[str]) -> None:
        for o in sel.options:
            o.default = o.value in valores

    async def _tema(self, interaction: discord.Interaction) -> None:
        self.tema = self.t.values[0]
        self._marcar(self.t, [self.tema])
        await interaction.response.edit_message(view=self)

    async def _modo(self, interaction: discord.Interaction) -> None:
        self.modo = self.m.values[0]
        self._marcar(self.m, [self.modo])
        await interaction.response.edit_message(view=self)

    async def _clas(self, interaction: discord.Interaction) -> None:
        self.clas = list(self.c.values)
        self._marcar(self.c, self.clas)
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label=T.BOTAO_CONTINUAR, emoji="➡️", style=discord.ButtonStyle.success, row=3)
    async def continuar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        async def enviar(inter: discord.Interaction, titulo: str, limite: str) -> None:
            await self.cog.criar(inter, self.tema, "fechada" if self.clas else self.modo, list(self.clas), titulo, limite)
        padrao = f"Call de {getattr(interaction.user, 'display_name', 'call')}"[:TITULO_MAX]
        await interaction.response.send_modal(TituloLimiteModal(T.MODAL_CRIAR, limpar_titulo(padrao), 0, enviar))


# ------------------------------------------------------------------ cog
class Callmaker(commands.Cog):
    callmaker = app_commands.Group(name="callmaker", description="Calls de voz dos membros", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._trava = asyncio.Lock()
        self._painel_hash: dict[int, str] = {}
        self._pronto: set[int] = set()

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelCallView(), ControleCallView(persistente=True)]

    async def cog_load(self) -> None:
        self.manutencao.start()

    async def cog_unload(self) -> None:
        self.manutencao.cancel()

    # ---------------------------------------------------------------- apoio
    def _canal_painel(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        c = guild.get_channel(config.CANAL_CALLMAKER_ID)
        return c if isinstance(c, discord.TextChannel) else None

    async def _nivel(self, guild_id: int, user_id: int) -> int:
        return nivel_por_xp(int((await self.bot.banco.obter_perfil(guild_id, user_id))["xp"]))[0]

    async def _staff(self, membro: Any) -> bool:
        try:
            return await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER
        except Exception:
            return False

    async def _clas(self, guild: discord.Guild) -> list[tuple[dict, discord.Role]]:
        saida = []
        for r in await self.bot.banco.cla_dc_ativos(guild.id):
            role = guild.get_role(int(r["cargo_membro"] or 0))
            if role is not None:
                saida.append((dict(r), role))
        return saida

    async def _overwrites(self, guild: discord.Guild, row: dict) -> dict:
        def alvo(uid: int) -> Any:
            return guild.get_member(uid) or discord.Object(id=uid, type=discord.Member)
        mapa = await self.bot.banco.mapa_niveis(guild.id)
        staff = [r for rid, n in mapa.items() if n >= config.NIVEL_HELPER and (r := guild.get_role(rid)) is not None]
        membro_id = await self.bot.banco.get_config_int(guild.id, "cargo_membro")
        escolhidos = set(row["clas"])
        clas = [role for cla, role in await self._clas(guild) if str(cla["cla_id"]) in escolhidos]
        return montar_overwrites(
            padrao=guild.default_role, eu=guild.me, dono=alvo(row["dono_id"]), modo=row["modo"], membro_role=guild.get_role(membro_id) if membro_id else None,
            staff_roles=staff, clan_roles=clas, convidados=[alvo(u) for u in row["convidados"] if u != row["dono_id"]],
            bloqueados=[alvo(u) for u in row["bloqueados"] if u != row["dono_id"]],
        )

    async def _aplicar(self, guild: discord.Guild, row: dict, *, limite: Optional[int] = None, **mudancas: Any) -> None:
        """Grava as mudanças e deixa o canal igual ao banco (nome, limite e permissões)."""
        if mudancas:
            await self.bot.banco.call_atualizar(guild.id, row["canal_id"], **mudancas)
            row.update(mudancas)
        canal = guild.get_channel(row["canal_id"])
        if canal is None:
            return
        extra = {"user_limit": limite} if limite is not None else {}
        await canal.edit(name=nome_canal(row["tema"], row["titulo"], row["modo"]), overwrites=await self._overwrites(guild, row), reason="Kiza: callmaker", **extra)
        await self.atualizar_painel(guild)

    # ---------------------------------------------------------------- painel
    async def atualizar_painel(self, guild: discord.Guild, forcar: bool = False) -> None:
        canal = self._canal_painel(guild)
        if canal is None:
            return
        rows = await self.bot.banco.calls_todas(guild.id)
        linhas = [linha_da_call(r, guild.get_channel(r["canal_id"])) for r in rows[:15] if guild.get_channel(r["canal_id"])]
        lista = "\n".join(linhas) if linhas else T.LISTA_VAZIA
        chave = lista
        if not forcar and self._painel_hash.get(guild.id) == chave:
            return
        self._painel_hash[guild.id] = chave
        rank = rank_do_nivel(NIVEL_MIN)
        e = embed(T.PAINEL_TITULO, T.PAINEL_DESCRICAO.format(nivel=NIVEL_MIN, rank=f"{rank[0]} {rank[1]}"))
        e.add_field(name=T.LISTA_TITULO, value=lista[:1000], inline=False)
        e.set_footer(text=T.PAINEL_RODAPE)
        try:
            await publicar_ou_editar(self.bot, guild, canal, "painel_callmaker", embeds=[e], view=PainelCallView())
        except discord.HTTPException:
            log.warning("Não consegui atualizar o painel do callmaker", exc_info=True)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            if guild.id in self._pronto:
                continue
            self._pronto.add(guild.id)
            try:
                await self.atualizar_painel(guild, forcar=True)
            except Exception:
                log.exception("Falha ao publicar o painel do callmaker em %s", guild.id)

    @callmaker.command(name="painel", description="Publica (ou atualiza) o painel das calls no canal 📞・callmaker.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def painel(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None or self._canal_painel(guild) is None:
            await responder(interaction, "Não achei o canal do callmaker neste servidor.")
            return
        await interaction.response.defer(ephemeral=True)
        await self.atualizar_painel(guild, forcar=True)
        await responder(interaction, f"✅ Painel publicado em {self._canal_painel(guild).mention}.")  # type: ignore[union-attr]

    # ---------------------------------------------------------------- criar
    async def _pode_criar(self, interaction: discord.Interaction) -> bool:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "roles"):
            return False
        from utils.permissoes import eh_membro
        if not await eh_membro(self.bot, membro):  # type: ignore[arg-type]
            await responder(interaction, T.SO_MEMBROS)
            return False
        if not await self._staff(membro):
            nivel = await self._nivel(guild.id, membro.id)
            if nivel < NIVEL_MIN:
                await responder(interaction, T.NIVEL_BAIXO.format(nivel=NIVEL_MIN, atual=nivel))
                return False
        existente = await self.bot.banco.call_do_dono(guild.id, membro.id)
        if existente is not None and guild.get_channel(existente["canal_id"]) is not None:
            await responder(interaction, T.JA_TEM_CALL.format(canal=f"<#{existente['canal_id']}>"))
            return False
        return True

    async def abrir_criar(self, interaction: discord.Interaction) -> None:
        if not await self._pode_criar(interaction):
            return
        guild = interaction.guild
        opcoes = [(str(cla["cla_id"]), f"[{cla['cla_tag']}] {cla['cla_nome']}") for cla, _r in await self._clas(guild)]  # type: ignore[arg-type]
        e = embed(T.CRIAR_TITULO, T.CRIAR_EXPLICA)
        await responder(interaction, embed=e, view=CriarView(interaction.user.id, self, opcoes))

    async def call_do_cla(self, interaction: discord.Interaction) -> None:
        if not await self._pode_criar(interaction):
            return
        guild, membro = interaction.guild, interaction.user
        meus = [(cla, r) for cla, r in await self._clas(guild) if r in membro.roles]  # type: ignore[arg-type,union-attr]
        if not meus:
            await responder(interaction, T.SEM_CLA)
            return
        cla = meus[0][0]
        await self.criar(interaction, "cla", "fechada", [str(cla["cla_id"])], f"Call do {cla['cla_tag']}", "0", responder_adiado=False)

    async def criar(self, interaction: discord.Interaction, tema: str, modo: str, cla_ids: list[str], titulo_bruto: str, limite_bruto: str, responder_adiado: bool = True) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "roles"):
            return
        titulo, limite = limpar_titulo(titulo_bruto), ler_limite(limite_bruto)
        if not titulo_valido(titulo):
            await responder(interaction, T.TITULO_INVALIDO)
            return
        if limite is None:
            await responder(interaction, T.LIMITE_INVALIDO)
            return
        if not interaction.response.is_done():
            await interaction.response.defer(ephemeral=True)
        async with self._trava:
            existente = await self.bot.banco.call_do_dono(guild.id, membro.id)
            if existente is not None and guild.get_channel(existente["canal_id"]) is not None:
                await responder(interaction, T.JA_TEM_CALL.format(canal=f"<#{existente['canal_id']}>"))
                return
            if len(await self.bot.banco.calls_todas(guild.id)) >= MAX_CALLS:
                await responder(interaction, T.LIMITE_GERAL.format(n=MAX_CALLS))
                return
            painel = self._canal_painel(guild)
            categoria = painel.category if painel is not None else None
            if categoria is None:
                await responder(interaction, T.SEM_CATEGORIA)
                return
            row = {"canal_id": 0, "dono_id": membro.id, "modo": modo, "tema": tema if tema in TEMAS else "resenha", "titulo": titulo,
                   "clas": [c for c in cla_ids], "convidados": [], "bloqueados": []}
            try:
                canal = await guild.create_voice_channel(
                    nome_canal(row["tema"], titulo, modo), category=categoria, overwrites=await self._overwrites(guild, row), user_limit=limite,
                    bitrate=min(getattr(guild, "bitrate_limit", 64000), BITRATE), reason=f"Kiza: callmaker ({membro})")
            except (discord.Forbidden, discord.HTTPException):
                log.warning("Falha ao criar call de %s", membro.id, exc_info=True)
                await responder(interaction, T.ERRO_CRIAR)
                return
            await self.bot.banco.call_criar(guild.id, canal.id, membro.id, modo, row["tema"], titulo, row["clas"], vazio_desde=agora() + GRACA_S)
        movido = False
        voz = getattr(membro, "voice", None)
        if voz is not None and getattr(voz, "channel", None) is not None:
            try:
                await membro.move_to(canal, reason="Kiza: callmaker")
                movido = True
            except discord.HTTPException:
                pass
        try:
            e = embed(T.CONTROLE_TITULO, "Use os botões abaixo para convidar, remover, trancar, mudar o tema e mais.\nO estado atual aparece em **Minha call** no 📞・callmaker.")
            e.set_footer(text=T.CONTROLE_RODAPE)
            await canal.send(content=f"👑 {membro.mention}", embed=e, view=ControleCallView(persistente=True), allowed_mentions=discord.AllowedMentions(users=[membro]))
        except (discord.Forbidden, discord.HTTPException, AttributeError):
            log.info("Não consegui postar o controle no chat da call %s", canal.id)
        await self.atualizar_painel(guild)
        await responder(interaction, (T.CRIADA_MOVIDO if movido else T.CRIADA).format(canal=canal.mention))

    # ---------------------------------------------------------------- controle
    def _embed_estado(self, guild: discord.Guild, row: dict) -> discord.Embed:
        canal = guild.get_channel(row["canal_id"])
        limite = getattr(canal, "user_limit", 0) or 0
        mapa_clas = {str(c["cla_id"]): f"[{c['cla_tag']}]" for c in []}
        clas = f"🏰 Clãs: {', '.join(row['clas'])}\n" if row["clas"] else ""
        conv = f"🎟️ Convidados: {', '.join(f'<@{u}>' for u in row['convidados'])}\n" if row["convidados"] else ""
        bloq = f"🚫 Bloqueados: {', '.join(f'<@{u}>' for u in row['bloqueados'])}\n" if row["bloqueados"] else ""
        _ = mapa_clas
        e = embed(T.CONTROLE_TITULO, T.CONTROLE_DESCRICAO.format(
            dono=f"<@{row['dono_id']}>", modo="fechada 🔒" if row["modo"] == "fechada" else "aberta 🔓", tema="{1} {0}".format(*TEMAS.get(row["tema"], TEMAS["resenha"])),
            limite=limite or T.SEM_LIMITE, clas=clas, convidados=conv, bloqueados=bloq))
        e.set_footer(text=T.CONTROLE_RODAPE)
        return e

    async def abrir_minha(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "roles"):
            return
        row = await self.bot.banco.call_do_dono(guild.id, membro.id)
        if row is None or guild.get_channel(row["canal_id"]) is None:
            if row is not None:
                await self.bot.banco.call_apagar(guild.id, row["canal_id"])
            await responder(interaction, T.SEM_CALL)
            return
        await responder(interaction, embed=self._embed_estado(guild, row), view=ControleCallView(False, row["canal_id"], membro.id))

    async def controle(self, interaction: discord.Interaction, acao: str, canal_id: Optional[int] = None) -> None:
        guild, user = interaction.guild, interaction.user
        if guild is None or not hasattr(user, "roles"):
            return
        cid = canal_id or interaction.channel_id
        row = await self.bot.banco.call_obter(guild.id, cid) if cid else None
        canal = guild.get_channel(cid) if cid else None
        if row is None or canal is None:
            if row is not None:
                await self.bot.banco.call_apagar(guild.id, row["canal_id"])
            await responder(interaction, T.CALL_SUMIU)
            return
        if user.id != row["dono_id"] and not await self._staff(user):
            await responder(interaction, T.SO_DONO)
            return

        if acao == "editar":
            async def enviar(inter: discord.Interaction, titulo_b: str, limite_b: str) -> None:
                titulo, limite = limpar_titulo(titulo_b), ler_limite(limite_b)
                if not titulo_valido(titulo):
                    await responder(inter, T.TITULO_INVALIDO)
                    return
                if limite is None:
                    await responder(inter, T.LIMITE_INVALIDO)
                    return
                await inter.response.defer(ephemeral=True)
                await self._aplicar(guild, row, limite=limite, titulo=titulo)
                await responder(inter, T.EDITADA)
            await interaction.response.send_modal(TituloLimiteModal(T.MODAL_EDITAR, row["titulo"], getattr(canal, "user_limit", 0) or 0, enviar))
            return
        if acao == "status":
            async def enviar_status(inter: discord.Interaction, bruto: str) -> None:
                texto = limpar_status(bruto)
                await inter.response.defer(ephemeral=True)
                try:
                    await self.bot.http.request(Route("PUT", "/channels/{channel_id}/voice-status", channel_id=canal.id), json={"status": texto or None}, reason="Kiza: status da call")
                except discord.HTTPException:
                    log.warning("Não consegui mudar o status da call %s", canal.id, exc_info=True)
                    await responder(inter, T.STATUS_ERRO)
                    return
                await responder(inter, T.STATUS_OK.format(texto=texto) if texto else T.STATUS_APAGADO)
            await interaction.response.send_modal(StatusModal(getattr(canal, "status", None) or "", enviar_status))
            return
        await interaction.response.defer(ephemeral=True)
        if acao == "trancar":
            novo = "aberta" if row["modo"] == "fechada" else "fechada"
            await self._aplicar(guild, row, modo=novo)
            await responder(interaction, T.TRANCADA if novo == "fechada" else T.ABERTA)
        elif acao == "convidar":
            sel = discord.ui.UserSelect(placeholder=T.CONVIDAR_PLACEHOLDER, min_values=1, max_values=10)
            await responder(interaction, view=Escolha(user.id, sel, lambda i, v: self._convidar(i, guild, row, v)))
        elif acao == "remover":
            presentes = [m for m in getattr(canal, "members", []) if m.id not in (row["dono_id"], guild.me.id)]
            ids = [m.id for m in presentes] + [u for u in row["convidados"] if u not in {m.id for m in presentes}]
            if not ids:
                await responder(interaction, T.REMOVER_VAZIO)
                return
            opcoes = []
            for uid in ids[:25]:
                m = guild.get_member(uid)
                opcoes.append(discord.SelectOption(label=(m.display_name if m else str(uid))[:100], value=str(uid)))
            sel = discord.ui.Select(placeholder=T.REMOVER_PLACEHOLDER, min_values=1, max_values=len(opcoes), options=opcoes)
            await responder(interaction, view=Escolha(user.id, sel, lambda i, v: self._remover(i, guild, row, canal, [int(x) for x in v])))
        elif acao == "clas":
            clas = await self._clas(guild)
            if not clas:
                await responder(interaction, T.SEM_CLAS_NO_SERVIDOR)
                return
            sel = discord.ui.Select(placeholder=T.CLAS_ESCOLHA_PLACEHOLDER, min_values=0, max_values=min(5, len(clas)), options=[
                discord.SelectOption(label=f"[{c['cla_tag']}] {c['cla_nome']}"[:100], value=str(c["cla_id"]), default=str(c["cla_id"]) in row["clas"]) for c, _r in clas[:25]])
            await responder(interaction, view=Escolha(user.id, sel, lambda i, v: self._definir_clas(i, guild, row, v, {str(c["cla_id"]): f"[{c['cla_tag']}]" for c, _r in clas})))
        elif acao == "tema":
            sel = discord.ui.Select(placeholder=T.TEMA_PLACEHOLDER, options=[discord.SelectOption(label=n, value=k, emoji=e, default=k == row["tema"]) for k, (n, e) in TEMAS.items()])
            await responder(interaction, view=Escolha(user.id, sel, lambda i, v: self._definir_tema(i, guild, row, v[0])))
        elif acao == "coroa":
            sel = discord.ui.UserSelect(placeholder=T.COROA_PLACEHOLDER, min_values=1, max_values=1)
            await responder(interaction, view=Escolha(user.id, sel, lambda i, v: self._coroa(i, guild, row, user, v[0])))
        elif acao == "encerrar":
            await self.encerrar(guild, row)
            await responder(interaction, T.ENCERRADA)

    async def _avisar(self, guild: discord.Guild, row: dict, texto: str, usuarios: Optional[list] = None) -> None:
        canal = guild.get_channel(row["canal_id"])
        if canal is None:
            return
        try:
            await canal.send(texto, allowed_mentions=discord.AllowedMentions(users=usuarios or []))
        except (discord.Forbidden, discord.HTTPException, AttributeError):
            pass

    async def _convidar(self, interaction: discord.Interaction, guild: discord.Guild, row: dict, usuarios: list) -> None:
        await interaction.response.defer(ephemeral=True)
        novos = [u for u in usuarios if not getattr(u, "bot", False) and u.id != row["dono_id"]]
        convidados = list(dict.fromkeys(row["convidados"] + [u.id for u in novos]))[:MAX_LISTA]
        bloqueados = [b for b in row["bloqueados"] if b not in {u.id for u in novos}]
        await self._aplicar(guild, row, convidados=convidados, bloqueados=bloqueados)
        if novos:
            for u in novos[:5]:
                await self._avisar(guild, row, T.CONVIDADO_AVISO.format(convidado=u.mention, dono=f"<@{row['dono_id']}>"), [u])
        await responder(interaction, T.CONVIDADOS_OK.format(lista=", ".join(u.mention for u in novos) or T.NINGUEM))

    async def _remover(self, interaction: discord.Interaction, guild: discord.Guild, row: dict, canal: Any, ids: list[int]) -> None:
        await interaction.response.defer(ephemeral=True)
        alvos = []
        for uid in ids:
            m = guild.get_member(uid)
            if m is not None and await self._staff(m):
                continue  # a equipe nunca é bloqueada
            alvos.append(uid)
        convidados = [u for u in row["convidados"] if u not in alvos]
        bloqueados = list(dict.fromkeys(row["bloqueados"] + alvos))[:MAX_LISTA * 2]
        await self._aplicar(guild, row, convidados=convidados, bloqueados=bloqueados)
        for uid in alvos:
            m = guild.get_member(uid)
            if m is not None and getattr(getattr(m, "voice", None), "channel", None) is not None and m.voice.channel.id == row["canal_id"]:
                try:
                    await m.move_to(None, reason="Kiza: callmaker (removido pelo dono da call)")
                except discord.HTTPException:
                    pass
        await responder(interaction, T.REMOVIDOS_OK.format(lista=", ".join(f"<@{u}>" for u in alvos) or T.NINGUEM))

    async def _definir_clas(self, interaction: discord.Interaction, guild: discord.Guild, row: dict, valores: list[str], rotulos: dict[str, str]) -> None:
        await interaction.response.defer(ephemeral=True)
        mudancas: dict[str, Any] = {"clas": valores}
        if valores:
            mudancas["modo"] = "fechada"
        await self._aplicar(guild, row, **mudancas)
        await responder(interaction, T.CLAS_OK.format(lista=", ".join(rotulos.get(v, v) for v in valores)) if valores else T.CLAS_LIMPOS)

    async def _definir_tema(self, interaction: discord.Interaction, guild: discord.Guild, row: dict, tema: str) -> None:
        await interaction.response.defer(ephemeral=True)
        if tema in TEMAS:
            await self._aplicar(guild, row, tema=tema)
        await responder(interaction, T.TEMA_OK.format(tema="{1} {0}".format(*TEMAS.get(tema, TEMAS["resenha"]))))

    async def _coroa(self, interaction: discord.Interaction, guild: discord.Guild, row: dict, antigo: Any, novo: Any) -> None:
        await interaction.response.defer(ephemeral=True)
        if getattr(novo, "bot", False) or novo.id == row["dono_id"] or await self.bot.banco.call_do_dono(guild.id, novo.id) is not None:
            await responder(interaction, T.COROA_INVALIDA)
            return
        convidados = list(dict.fromkeys([u for u in row["convidados"] if u != novo.id] + [row["dono_id"]]))[:MAX_LISTA]
        bloqueados = [b for b in row["bloqueados"] if b != novo.id]
        antes = row["dono_id"]
        await self._aplicar(guild, row, dono_id=novo.id, convidados=convidados, bloqueados=bloqueados)
        await self._avisar(guild, row, T.COROA_AVISO.format(dono=f"<@{antes}>", novo=novo.mention), [novo])
        await responder(interaction, T.COROA_OK.format(novo=novo.mention))

    async def encerrar(self, guild: discord.Guild, row: dict) -> None:
        canal = guild.get_channel(row["canal_id"])
        if canal is not None:
            try:
                await canal.delete(reason="Kiza: callmaker (call encerrada)")
            except discord.HTTPException:
                log.warning("Não consegui apagar a call %s", row["canal_id"], exc_info=True)
        await self.bot.banco.call_apagar(guild.id, row["canal_id"])
        await self.atualizar_painel(guild)

    # ---------------------------------------------------------------- manutenção
    @tasks.loop(seconds=60)
    async def manutencao(self) -> None:
        for guild in self.bot.guilds:
            try:
                for row in await self.bot.banco.calls_todas(guild.id):
                    canal = guild.get_channel(row["canal_id"])
                    if canal is None or guild.get_member(row["dono_id"]) is None:
                        if canal is not None:
                            await self.encerrar(guild, row)
                        else:
                            await self.bot.banco.call_apagar(guild.id, row["canal_id"])
                        continue
                    vazia = not [m for m in getattr(canal, "members", [])]
                    if not vazia:
                        if row["vazio_desde"]:
                            await self.bot.banco.call_atualizar(guild.id, row["canal_id"], vazio_desde=0)
                    elif not row["vazio_desde"]:
                        await self.bot.banco.call_atualizar(guild.id, row["canal_id"], vazio_desde=agora())
                    elif agora() - row["vazio_desde"] > VAZIA_S:
                        await self.encerrar(guild, row)
                await self.atualizar_painel(guild)
            except Exception:
                log.exception("Falha na manutenção do callmaker em %s", guild.id)

    @manutencao.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Callmaker(bot))
