"""Ateliê da Toca: personalização individual (só visual, nunca permissão).

- **Medalhas:** quem tem várias escolhe quais exibir. Esconder tira o cargo da vista, mas o direito fica guardado no banco.
- **Cargo pessoal:** Apoiador, Kitsune e Booster criam o próprio cargo (nome, cor, e conforme o tipo: degradê, holográfico e ícone).
  O cargo nasce SEM permissões, logo acima do separador ✦ CORES ✦ (a cor aparece, mas a equipe fica sempre por cima) e some quando o benefício acaba.
"""
from __future__ import annotations

import base64
from io import BytesIO
import colorsys
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks
from discord.http import Route

import config
import textos_atelie as T
from utils.previa_cargo import previa_cargo
from utils.helpers import embed, pode_gerenciar_cargo, publicar_ou_editar, responder, sem_acento
from utils.permissoes import eh_kitsune, eh_membro, exigir_nivel
from utils.views import BaseView, DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.atelie")

PASTA_ICONES = Path(__file__).resolve().parent.parent / "assets" / "atelie"
MAX_PESSOAIS = 60
NOME_MIN, NOME_MAX = 2, 20
FUNDO_ESCURO = 0x313338
HOLO = {"primary_color": 11127295, "secondary_color": 16759788, "tertiary_color": 16761760}

# Paleta pronta (a mesma identidade dos cargos de cor do servidor); o resto o membro digita em hexadecimal.
PALETA: list[tuple[str, int, str]] = [
    ("Âmbar", 0xE8893A, "🔶"), ("Brasa", 0xD9672B, "🔥"), ("Ouro", 0xE6B84A, "🌟"), ("Pêssego", 0xEDA06E, "🍑"),
    ("Morango", 0xE37CA6, "🍓"), ("Lavanda", 0xA191E0, "💜"), ("Ameixa", 0xB58BD6, "🔮"), ("Lago", 0x6FA3CC, "🌊"),
    ("Musgo", 0x8DB36B, "🌿"), ("Menta", 0x6CC4A1, "🍃"), ("Lua", 0xA9B6CC, "🌙"), ("Creme", 0xF5E9D3, "🥛"),
]
# Degradês prontos (só Kitsune e Booster): chave -> (rótulo, cor 1, cor 2, emoji do menu). Todos legíveis no tema escuro.
DEGRADES: dict[str, tuple[str, int, int, str]] = {
    "por_do_sol": ("Pôr do sol da Toca", 0xE8893A, 0xE37CA6, "🌅"), "sakura": ("Sakura", 0xE37CA6, 0xF5E9D3, "🌸"),
    "brasa_ouro": ("Brasa e ouro", 0xD9672B, 0xE6B84A, "🔥"), "crepusculo": ("Crepúsculo", 0xE37CA6, 0xA191E0, "🌆"),
    "aurora": ("Aurora", 0x6CC4A1, 0xA191E0, "🌌"), "lago_lua": ("Lago e lua", 0x6FA3CC, 0xA9B6CC, "🌙"),
    "floresta": ("Floresta", 0x8DB36B, 0x6CC4A1, "🌿"), "raposa_neve": ("Raposa na neve", 0xE8893A, 0xF5E9D3, "🦊"),
    "ameixa_ouro": ("Ameixa dourada", 0xB58BD6, 0xE6B84A, "🔮"), "mel_lavanda": ("Mel e lavanda", 0xEDA06E, 0xA191E0, "🍯"),
}
# Galeria de ícones: chave -> (rótulo, emoji do menu). Os arquivos estão em assets/atelie/<chave>.png (128x128).
ICONES: dict[str, tuple[str, str]] = {
    "raposa": ("Raposa", "🦊"), "pata": ("Patinha", "🐾"), "chama": ("Chama", "🔥"), "folha": ("Folha", "🍃"), "lua": ("Lua", "🌙"),
    "sol": ("Sol", "☀️"), "coracao": ("Coração", "💗"), "faisca": ("Brilho", "✨"), "presente": ("Presente", "🎁"), "trofeu": ("Troféu", "🏆"),
    "coroa": ("Coroa", "👑"), "lanterna": ("Lanterna", "🏮"), "cafe": ("Café", "☕"), "bolo": ("Bolo", "🎂"), "presilha": ("Presilha em X", "✖️"),
    "diamante": ("Diamante", "💎"), "espada": ("Espada", "⚔️"), "picareta": ("Picareta", "⛏️"),
}
RECURSOS = {
    "apoiador": {"degrade": False, "holo": False, "icone": False},
    "kitsune": {"degrade": True, "holo": False, "icone": True},
    "booster": {"degrade": True, "holo": True, "icone": True},
}
# nomes que lembram a equipe ou os bots: ninguém cria cargo com isso
_PROIBIDOS = ("staff", "admin", "moder", "helper", "anubis", "kiza", "solaris", "madotsuki", "dono", "owner", "suporte", "equipe", "everyone",
              "here", "vulpus", "oficial", "lider", "header", "sistema", "bot")
_LINK = re.compile(r"(?:https?://|www\.)\S+|\b\S+\.(?:com|net|org|gg|io|br|me|tv|xyz)\b", re.I)
_CONTROLE = re.compile(r"[\x00-\x1f\x7f​-‏‪-‮⁦-⁩@#`*_~|>]")


# ------------------------------------------------------------------ funções puras (testáveis)
def _luminancia(c: int) -> float:
    def f(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = [(c >> s & 255) / 255 for s in (16, 8, 0)]
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contraste_escuro(c: int) -> float:
    return (_luminancia(c) + 0.05) / (_luminancia(FUNDO_ESCURO) + 0.05)


def legivel(c: int, minimo: float = 4.5) -> int:
    """Se a cor some no tema escuro, clareia mantendo o matiz até o nome ficar legível."""
    h, s, v = colorsys.rgb_to_hsv(*[(c >> k & 255) / 255 for k in (16, 8, 0)])
    while contraste_escuro(c) < minimo and v < 1.0:
        v = min(1.0, v + 0.02)
        s = max(0.0, s - 0.004)
        r, g, b = colorsys.hsv_to_rgb(h, s, v)
        c = int(r * 255) << 16 | int(g * 255) << 8 | int(b * 255)
    if contraste_escuro(c) < minimo:  # preto puro e afins: sem matiz para salvar, vira cinza claro
        return 0xA9B6CC
    return c


def ler_cor(txt: Optional[str]) -> Optional[int]:
    """'#E8893A', 'e8893a', '#e83' ou o nome de uma cor da paleta (sem acento/maiúscula). None se não entendeu."""
    t = (txt or "").strip().lstrip("#")
    if not t:
        return None
    for nome, valor, _ in PALETA:
        if sem_acento(nome) == sem_acento(t):
            return valor
    if re.fullmatch(r"[0-9a-fA-F]{3}", t):
        t = "".join(ch * 2 for ch in t)
    if re.fullmatch(r"[0-9a-fA-F]{6}", t):
        return int(t, 16)
    return None


def limpar_nome(txt: Optional[str]) -> str:
    t = _LINK.sub("", txt or "")
    t = _CONTROLE.sub(" ", t)
    return " ".join(t.split())[:NOME_MAX].strip()


def validar_nome(txt: Optional[str], existentes: set[str]) -> tuple[str, Optional[str]]:
    """(nome limpo, erro). `existentes` = nomes (sem acento) de outros cargos do servidor."""
    nome = limpar_nome(txt)
    if not (NOME_MIN <= len(nome) <= NOME_MAX):
        return nome, T.NOME_INVALIDO_TAMANHO
    chave = sem_acento(nome)
    if any(p in chave for p in _PROIBIDOS):
        return nome, T.NOME_INVALIDO_PROIBIDO
    if chave in existentes:
        return nome, T.NOME_INVALIDO_REPETIDO
    return nome, None


def tipo_do_beneficio(booster: bool, kitsune: bool, apoiador: bool) -> Optional[str]:
    return "booster" if booster else "kitsune" if kitsune else "apoiador" if apoiador else None


def cores_payload(cor1: int, cor2: int, holo: bool) -> dict:
    if holo:
        return dict(HOLO)
    return {"primary_color": cor1, "secondary_color": cor2 or None, "tertiary_color": None}


def plano_medalhas(tem: dict[int, bool], escolhidas: set[int]) -> tuple[list[int], list[int]]:
    """tem = {medalha: está exibindo agora}. Devolve (passar a exibir, passar a esconder); só as que realmente mudam."""
    mostrar = [r for r, ex in tem.items() if r in escolhidas and not ex]
    esconder = [r for r, ex in tem.items() if r not in escolhidas and ex]
    return mostrar, esconder


def resumo(nome: str, cor1: int, cor2: int, holo: bool, icone: str) -> str:
    partes = [f"**{nome}**", "holográfico" if holo else (f"#{cor1:06X} → #{cor2:06X}" if cor2 else f"#{cor1:06X}")]
    if icone and icone in ICONES:
        partes.append(f"ícone {ICONES[icone][1]} {ICONES[icone][0]}")
    return " · ".join(partes)


def posicao_acima_da_equipe(posicao_pessoal: int, decorados: list[int]) -> Optional[int]:
    """Onde pôr o cargo pessoal para a decoração da pessoa ficar POR CIMA do cargo de equipe/Kitsune/Apoiador dela.
    `decorados` = posições dos outros cargos dela que têm cor ou ícone e estão acima do pessoal. None = já está por cima, não mexe.
    O Discord põe o cargo movido ABAIXO do que ocupa a posição pedida (confirmado ao vivo em 08/12/2026), então pede-se a posição seguinte."""
    acima = [p for p in decorados if p > posicao_pessoal]
    return max(acima) + 1 if acima else None


def _data_uri(arquivo: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(arquivo.read_bytes()).decode()


# ------------------------------------------------------------------ interface
class AtelieView(BaseView):
    """Painel público (persistente) com os dois botões do Ateliê."""

    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(label=T.BOTAO_MEDALHAS, emoji="🏅", style=discord.ButtonStyle.secondary, custom_id="kiza:atelie:medalhas")
    async def medalhas(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Atelie")
        if cog is not None:
            await cog.abrir_medalhas(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label=T.BOTAO_PERFIL, emoji="🪪", style=discord.ButtonStyle.primary, custom_id="kiza:atelie:perfil")
    async def perfil(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Atelie")
        if cog is not None:
            await cog.abrir_perfil(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label="Tag da Toca", emoji="🏷️", style=discord.ButtonStyle.success, custom_id="kiza:atelie:tag")
    async def tag(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("TagServidor")
        if cog is not None:
            await cog.abrir(interaction)  # type: ignore[attr-defined]

    @discord.ui.button(label=T.BOTAO_CARGO, emoji="🦊", style=discord.ButtonStyle.primary, custom_id="kiza:atelie:cargo")
    async def cargo(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cog = interaction.client.get_cog("Atelie")
        if cog is not None:
            await cog.abrir_cargo(interaction)  # type: ignore[attr-defined]


CENAS: dict[str, tuple[str, str]] = {"toca": ("Toca da Kiza", "🏕️"), "lago": ("Lago", "🌊"), "mercado": ("Mercado", "🏮"), "ponte": ("Ponte", "🌉")}
TONS: dict[str, tuple[str, str]] = {"": ("Madeira original", "🪵"), "noite": ("Noite", "🌌"), "sakura": ("Sakura", "🌸"), "floresta": ("Floresta", "🌲"),
                                    "mar": ("Mar", "🌊"), "ameixa": ("Ameixa", "🔮"), "ouro": ("Ouro", "✨")}


class FraseModal(discord.ui.Modal):
    def __init__(self, view: "PerfilView", atual: str) -> None:
        super().__init__(title=T.PERFIL_MODAL)
        self.view_ = view
        self.frase = discord.ui.TextInput(label=T.PERFIL_CAMPO_FRASE, default=atual, required=False, max_length=100, style=discord.TextStyle.short)
        self.add_item(self.frase)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view_.cog.perfil_mudar(interaction, self.view_, frase=str(self.frase))


class PerfilView(DonoView):
    """Tela "Meu perfil": prévia do cartão do /perfil e tudo que dá para mudar nele. Cada mudança é salva na hora."""

    def __init__(self, dono_id: int, cog: "Atelie") -> None:
        super().__init__(dono_id, timeout=900)
        self.cog = cog
        cores = [discord.SelectOption(label=T.PERFIL_COR_PADRAO, value="-", emoji="🥛")]
        cores += [discord.SelectOption(label=n, value=f"{c:06X}", emoji=e) for n, c, e in PALETA]
        self.cor = discord.ui.Select(placeholder=T.PERFIL_COR_PLACEHOLDER, row=1, options=cores)
        self.cena = discord.ui.Select(placeholder=T.PERFIL_CENA_PLACEHOLDER, row=2, options=[discord.SelectOption(label=n, value=k, emoji=e) for k, (n, e) in CENAS.items()])
        self.tom = discord.ui.Select(placeholder=T.PERFIL_TOM_PLACEHOLDER, row=3, options=[discord.SelectOption(label=n, value=k or "-", emoji=e) for k, (n, e) in TONS.items()])
        self.cor.callback, self.cena.callback, self.tom.callback = self._cor, self._cena, self._tom  # type: ignore[method-assign]
        for item in (self.cor, self.cena, self.tom):
            self.add_item(item)

    async def _cor(self, interaction: discord.Interaction) -> None:
        v = self.cor.values[0]
        await self.cog.perfil_mudar(interaction, self, cor_nome=0 if v == "-" else int(v, 16))

    async def _cena(self, interaction: discord.Interaction) -> None:
        await self.cog.perfil_mudar(interaction, self, cena=self.cena.values[0])

    async def _tom(self, interaction: discord.Interaction) -> None:
        v = self.tom.values[0]
        await self.cog.perfil_mudar(interaction, self, tom="" if v == "-" else v)

    @discord.ui.button(label=T.PERFIL_BOTAO_FRASE, emoji="✏️", style=discord.ButtonStyle.primary, row=0)
    async def frase(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        cfg = await self.cog.bot.banco.perfil_config_obter(interaction.guild.id, interaction.user.id)  # type: ignore[union-attr]
        await interaction.response.send_modal(FraseModal(self, cfg["bio"]))

    @discord.ui.button(label=T.PERFIL_BOTAO_INSTA, emoji="📷", style=discord.ButtonStyle.secondary, row=0)
    async def insta(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.perfil_mudar(interaction, self, alternar="mostrar_instagram")

    @discord.ui.button(label=T.PERFIL_BOTAO_JOGO, emoji="🎮", style=discord.ButtonStyle.secondary, row=0)
    async def jogo(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.perfil_mudar(interaction, self, alternar="mostrar_jogo")

    @discord.ui.button(label=T.PERFIL_BOTAO_PADRAO, emoji="♻️", style=discord.ButtonStyle.danger, row=0)
    async def padrao(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.perfil_mudar(interaction, self, cor_nome=0, cena="", tom="")


class MedalhasSelect(discord.ui.Select):
    def __init__(self, opcoes: list[discord.SelectOption]) -> None:
        super().__init__(placeholder=T.MEDALHAS_PLACEHOLDER, min_values=0, max_values=len(opcoes), options=opcoes)

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MedalhasView = self.view  # type: ignore[assignment]
        await view.cog.aplicar_medalhas(interaction, {int(v) for v in self.values})


class MedalhasView(DonoView):
    def __init__(self, dono_id: int, cog: "Atelie", opcoes: list[discord.SelectOption]) -> None:
        super().__init__(dono_id, timeout=300)
        self.cog = cog
        self.add_item(MedalhasSelect(opcoes))


class NomeCorModal(discord.ui.Modal):
    def __init__(self, view: "MeuCargoView") -> None:
        super().__init__(title=T.MODAL_TITULO)
        self.view_ = view
        atual = view.atual or {}
        self.nome = discord.ui.TextInput(label=T.MODAL_NOME, default=atual.get("nome", ""), min_length=0, max_length=NOME_MAX, required=True)
        self.cor = discord.ui.TextInput(label=T.MODAL_COR, default=f"#{atual['cor1']:06X}" if atual else "", max_length=20, required=False)
        self.add_item(self.nome)
        self.add_item(self.cor)
        self.cor2 = None
        if RECURSOS[view.tipo]["degrade"]:
            self.cor2 = discord.ui.TextInput(label=T.MODAL_COR2, default=f"#{atual['cor2']:06X}" if atual and atual.get("cor2") else "", max_length=20, required=False)
            self.add_item(self.cor2)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view_.cog.rascunhar(
            interaction, self.view_, nome=str(self.nome), cor=str(self.cor) or None, cor2=(str(self.cor2) if self.cor2 is not None else None)
        )


class PaletaSelect(discord.ui.Select):
    def __init__(self) -> None:
        super().__init__(placeholder=T.PALETA_PLACEHOLDER, row=1,
                         options=[discord.SelectOption(label=n, value=f"{c:06X}", emoji=e, description=f"#{c:06X}") for n, c, e in PALETA])

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MeuCargoView = self.view  # type: ignore[assignment]
        await view.cog.rascunhar(interaction, view, cor=f"#{self.values[0]}", cor2="")


class DegradeSelect(discord.ui.Select):
    def __init__(self) -> None:
        super().__init__(placeholder=T.DEGRADE_PLACEHOLDER, row=3, options=[
            discord.SelectOption(label=rot, value=chave, emoji=em, description=f"#{c1:06X} → #{c2:06X}") for chave, (rot, c1, c2, em) in DEGRADES.items()])

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MeuCargoView = self.view  # type: ignore[assignment]
        _rot, c1, c2, _em = DEGRADES[self.values[0]]
        await view.cog.rascunhar(interaction, view, cor=f"#{c1:06X}", cor2=f"#{c2:06X}")


class IconeSelect(discord.ui.Select):
    def __init__(self) -> None:
        opcoes = [discord.SelectOption(label=T.ICONE_NENHUM, value="-", emoji="🚫")]
        opcoes += [discord.SelectOption(label=rot, value=chave, emoji=em) for chave, (rot, em) in ICONES.items()]
        super().__init__(placeholder=T.ICONE_PLACEHOLDER, row=2, options=opcoes)

    async def callback(self, interaction: discord.Interaction) -> None:
        view: MeuCargoView = self.view  # type: ignore[assignment]
        await view.cog.rascunhar(interaction, view, icone="" if self.values[0] == "-" else self.values[0])


class MeuCargoView(DonoView):
    def __init__(self, dono_id: int, cog: "Atelie", tipo: str, atual: Optional[dict]) -> None:
        super().__init__(dono_id, timeout=600)
        self.cog, self.tipo, self.atual = cog, tipo, atual
        self.rascunho = {"nome": atual["nome"] if atual else "", "cor1": atual["cor1"] if atual else config.COR_PRINCIPAL, "cor2": atual["cor2"] if atual else 0,
                         "holo": bool(atual and atual["holo"]), "icone": atual["icone"] if atual else ""}
        self.add_item(PaletaSelect())
        if RECURSOS[tipo]["degrade"]:
            self.add_item(DegradeSelect())
        if RECURSOS[tipo]["icone"]:
            self.add_item(IconeSelect())
        if not RECURSOS[tipo]["holo"]:
            self.remove_item(self.holo)

    @discord.ui.button(label=T.BOTAO_NOME_COR, emoji="✏️", style=discord.ButtonStyle.primary, row=0)
    async def nome_cor(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.send_modal(NomeCorModal(self))

    @discord.ui.button(label=T.BOTAO_HOLO, emoji="🌈", style=discord.ButtonStyle.secondary, row=0)
    async def holo(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.rascunhar(interaction, self, holo=not self.rascunho["holo"])

    @discord.ui.button(label=T.BOTAO_APLICAR, emoji="✅", style=discord.ButtonStyle.success, row=0)
    async def aplicar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        r = self.rascunho
        await self.cog.aplicar_cargo(interaction, self, nome=r["nome"], cor=f"#{r['cor1']:06X}", cor2=f"#{r['cor2']:06X}" if r["cor2"] else "", holo=r["holo"], icone=r["icone"])

    @discord.ui.button(label=T.BOTAO_REMOVER, emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def remover(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self.cog.remover_cargo_pedido(interaction, self)


# ------------------------------------------------------------------ cog
class Atelie(commands.Cog):
    atelie = app_commands.Group(name="atelie", description="Ateliê da Toca (personalização)", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._sincronizado: set[int] = set()

    def views_persistentes(self) -> list[discord.ui.View]:
        return [AtelieView()]

    async def cog_load(self) -> None:
        self.manutencao.start()

    async def cog_unload(self) -> None:
        self.manutencao.cancel()

    # ---------------------------------------------------------------- medalhas
    async def medalha_ids(self, guild: discord.Guild) -> set[int]:
        """Cargos de medalha: os configurados em `atelie_medalhas` (IDs separados por vírgula) ou, se vazio, os que começam com 🎖 ou 🪽."""
        bruto = await self.bot.banco.get_config(guild.id, "atelie_medalhas") or ""
        ids = {int(x) for x in re.findall(r"\d+", bruto)}
        if ids:
            return ids
        return {r.id for r in guild.roles if r.name.startswith(("🎖", "🪽")) and not r.managed}

    async def sincronizar_membro(self, membro: discord.Member, medalhas: Optional[set[int]] = None) -> None:
        """Quem já tem o cargo de medalha passa a ter o direito registrado (sem mexer em quem escondeu)."""
        medalhas = medalhas if medalhas is not None else await self.medalha_ids(membro.guild)
        for r in membro.roles:
            if r.id in medalhas:
                await self.bot.banco.atelie_medalha_garantir(membro.guild.id, membro.id, r.id)

    async def abrir_medalhas(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, T.SO_MEMBROS)
            return
        await interaction.response.defer(ephemeral=True)
        await self.sincronizar_membro(membro)
        medalhas = await self.medalha_ids(guild)
        linhas = [x for x in await self.bot.banco.atelie_medalhas_do_membro(guild.id, membro.id) if int(x["role_id"]) in medalhas and guild.get_role(int(x["role_id"]))]
        if not linhas:
            await responder(interaction, T.MEDALHAS_NENHUMA)
            return
        opcoes = []
        for x in linhas[:25]:
            r = guild.get_role(int(x["role_id"]))
            opcoes.append(discord.SelectOption(label=r.name[:100], value=str(r.id), default=bool(x["exibindo"])))
        e = embed(T.MEDALHAS_TITULO, T.MEDALHAS_EXPLICA)
        await responder(interaction, embed=e, view=MedalhasView(membro.id, self, opcoes))

    async def aplicar_medalhas(self, interaction: discord.Interaction, escolhidas: set[int]) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        await interaction.response.defer(ephemeral=True)
        medalhas = await self.medalha_ids(guild)
        linhas = await self.bot.banco.atelie_medalhas_do_membro(guild.id, membro.id)
        tem = {int(x["role_id"]): bool(x["exibindo"]) for x in linhas if int(x["role_id"]) in medalhas}
        mostrar, esconder = plano_medalhas(tem, escolhidas)
        for rid in mostrar + esconder:
            role = guild.get_role(rid)
            if role is None:
                continue
            if not pode_gerenciar_cargo(guild, role):
                await responder(interaction, T.MEDALHAS_ERRO_PERM.format(cargo=role.name))
                return
            # primeiro o banco, depois o cargo: o evento de cargo que o Discord manda em seguida já encontra o estado certo
            await self.bot.banco.atelie_medalha_exibir(guild.id, membro.id, rid, rid in mostrar)
            try:
                if rid in mostrar:
                    await membro.add_roles(role, reason="Kiza: Ateliê (exibir medalha)")
                else:
                    await membro.remove_roles(role, reason="Kiza: Ateliê (esconder medalha)")
            except discord.Forbidden:
                await self.bot.banco.atelie_medalha_exibir(guild.id, membro.id, rid, rid not in mostrar)
                await responder(interaction, T.MEDALHAS_ERRO_PERM.format(cargo=role.name))
                return
        nomes = [guild.get_role(r).name for r in escolhidas if guild.get_role(r)]
        await responder(interaction, T.MEDALHAS_SALVO.format(lista=", ".join(sorted(nomes))) if nomes else T.MEDALHAS_SALVO_NENHUMA)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        for guild in self.bot.guilds:
            if guild.id in self._sincronizado:
                continue
            self._sincronizado.add(guild.id)
            try:
                canal = await self._canal_painel(guild)
                if canal is not None:
                    await self.publicar_painel(guild, canal)
            except Exception:
                log.exception("Falha ao publicar o painel do Ateliê em %s", guild.id)
            try:
                medalhas = await self.medalha_ids(guild)
                if medalhas:
                    for m in guild.members:
                        if not m.bot:
                            await self.sincronizar_membro(m, medalhas)
            except Exception:
                log.exception("Falha ao sincronizar as medalhas de %s", guild.id)

    @commands.Cog.listener()
    async def on_member_update(self, antes: discord.Member, depois: discord.Member) -> None:
        if depois.bot:
            return
        try:
            mudou_cargos = antes.roles != depois.roles
            if mudou_cargos:
                medalhas = await self.medalha_ids(depois.guild)
                ids_antes, ids_depois = {r.id for r in antes.roles}, {r.id for r in depois.roles}
                for rid in (ids_depois - ids_antes) & medalhas:
                    await self.bot.banco.atelie_medalha_registrar(depois.guild.id, depois.id, rid, True)
                for rid in (ids_antes - ids_depois) & medalhas:
                    linha = await self.bot.banco.atelie_medalha_obter(depois.guild.id, depois.id, rid)
                    if linha is not None and int(linha["exibindo"]) == 1:  # tirada pela equipe (quem esconde já marcou exibindo = 0 antes)
                        await self.bot.banco.atelie_medalha_revogar(depois.guild.id, depois.id, rid)
            if mudou_cargos or antes.premium_since != depois.premium_since:
                await self._conferir_beneficio(depois)
            if mudou_cargos:  # virou equipe/Kitsune depois de criar o cargo: a decoração sobe
                pessoal = await self.bot.banco.atelie_cargo_obter(depois.guild.id, depois.id)
                if pessoal is not None:
                    await self.subir_sobre_a_equipe(depois, int(pessoal["role_id"]))
        except Exception:
            log.exception("Falha no Ateliê ao atualizar %s", depois.id)

    @commands.Cog.listener()
    async def on_member_remove(self, membro: discord.Member) -> None:
        try:
            await self.remover_cargo(membro.guild, membro.id)
        except Exception:
            log.exception("Falha ao limpar o cargo pessoal de quem saiu (%s)", membro.id)

    # ---------------------------------------------------------------- cargo pessoal
    async def tipo_membro(self, membro: discord.Member) -> Optional[str]:
        apoiador_id = await self.bot.banco.get_config_int(membro.guild.id, "cargo_apoiador")
        apoiador = apoiador_id is not None and any(r.id == apoiador_id for r in membro.roles)
        return tipo_do_beneficio(membro.premium_since is not None, await eh_kitsune(self.bot, membro), apoiador)

    async def _ancora(self, guild: discord.Guild) -> Optional[discord.Role]:
        rid = await self.bot.banco.get_config_int(guild.id, "atelie_ancora")
        if rid and (r := guild.get_role(rid)):
            return r
        return next((r for r in guild.roles if sem_acento(r.name) == "cores" and not r.managed), None)

    async def subir_sobre_a_equipe(self, membro: discord.Member, role_id: int) -> bool:
        """Equipe/Kitsune/Apoiador têm cor e ícone próprios; o cargo pessoal fica abaixo e a decoração escolhida nunca aparecia. Aqui ele sobe
        para logo acima do cargo decorado mais alto da pessoa (só a posição muda: o cargo continua sem permissões, e o cargo de equipe segue
        valendo para nível, acesso e agrupamento na lista). Devolve True se moveu."""
        guild = membro.guild
        role = guild.get_role(role_id)
        if role is None or not pode_gerenciar_cargo(guild, role):
            return False
        decorados = [r.position for r in membro.roles
                     if r.id != role_id and not r.managed and not r.is_default() and (r.color.value or r.display_icon)]
        alvo = posicao_acima_da_equipe(role.position, decorados)
        if alvo is None:
            return False
        try:
            await guild.edit_role_positions({discord.Object(id=role_id): alvo}, reason="Kiza: Ateliê (decoração por cima do cargo de equipe)")
        except discord.HTTPException:
            log.warning("Não consegui subir o cargo pessoal %s sobre a equipe", role_id, exc_info=True)
            return False
        return True

    async def remover_cargo(self, guild: discord.Guild, user_id: int) -> bool:
        atual = await self.bot.banco.atelie_cargo_obter(guild.id, user_id)
        if atual is None:
            return False
        role = guild.get_role(atual["role_id"])
        if role is not None and pode_gerenciar_cargo(guild, role):
            try:
                await role.delete(reason="Kiza: Ateliê (cargo pessoal removido)")
            except discord.HTTPException:
                log.warning("Não consegui apagar o cargo pessoal %s", atual["role_id"], exc_info=True)
        await self.bot.banco.atelie_cargo_apagar(guild.id, user_id)
        return True

    async def _conferir_beneficio(self, membro: discord.Member) -> None:
        if await self.bot.banco.atelie_cargo_obter(membro.guild.id, membro.id) is None:
            return
        tipo = await self.tipo_membro(membro)
        if tipo is None:
            await self.remover_cargo(membro.guild, membro.id)
            await self.bot.banco.auditar(membro.guild.id, ator_tipo="bot", acao="atelie:cargo_removido", alvo_tipo="membro", alvo_id=membro.id,
                                         motivo=T.CARGO_PERDIDO_LOG.format(tipo="Apoiador, Kitsune ou Booster"))

    @tasks.loop(minutes=60)
    async def manutencao(self) -> None:
        for guild in self.bot.guilds:
            try:
                for linha in await self.bot.banco.atelie_cargos_todos(guild.id):
                    membro = guild.get_member(int(linha["user_id"]))
                    if membro is None or guild.get_role(int(linha["role_id"])) is None or await self.tipo_membro(membro) is None:
                        await self.remover_cargo(guild, int(linha["user_id"]))
                    else:
                        await self.subir_sobre_a_equipe(membro, int(linha["role_id"]))
            except Exception:
                log.exception("Falha na manutenção do Ateliê em %s", guild.id)

    @manutencao.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()

    def _embed_cargo(self, tipo: str, atual: Optional[dict], rascunho: Optional[dict] = None) -> discord.Embed:
        e = embed(T.CARGO_TITULO, None, cor=(rascunho or atual or {}).get("cor1") or config.COR_PRINCIPAL)
        e.description = (f"Você é **{T.CARGO_TIPOS[tipo]}**. Pode personalizar: {T.CARGO_RECURSOS[tipo]}.\n\n"
                         + (resumo(atual["nome"], atual["cor1"], atual["cor2"], atual["holo"], atual["icone"]) if atual else T.CARGO_SEM_CARGO))
        if rascunho is not None:
            e.description += "\n\n" + T.PREVIA_EXPLICA
            e.set_image(url="attachment://previa.png")
        e.set_footer(text=T.CARGO_REGRAS)
        return e

    @staticmethod
    def _arquivo_previa(r: dict) -> discord.File:
        """Imagem do nome no tema escuro e no claro, já com a cor clareada que o cargo de verdade vai usar."""
        arq = PASTA_ICONES / f"{r['icone']}.png" if r.get("icone") else None
        cor2 = legivel(r["cor2"]) if r.get("cor2") else 0
        png = previa_cargo(r.get("nome") or "Seu nome", legivel(int(r["cor1"])), cor2, bool(r.get("holo")), arq)
        return discord.File(BytesIO(png), filename="previa.png")

    async def rascunhar(self, interaction: discord.Interaction, view: MeuCargoView, *, nome: Optional[str] = None, cor: Optional[str] = None,
                        cor2: Optional[str] = None, holo: Optional[bool] = None, icone: Optional[str] = None) -> None:
        """Muda só o rascunho (nada vai para o Discord) e mostra a prévia. O cargo só muda no botão Aplicar."""
        guild = interaction.guild
        if guild is None:
            return
        r = view.rascunho
        rec = RECURSOS[view.tipo]
        if nome is not None:
            atual = view.atual
            existentes = {sem_acento(x.name) for x in guild.roles if not (atual and x.id == atual["role_id"])}
            limpo, erro = validar_nome(nome, existentes)
            if erro:
                await responder(interaction, erro)
                return
            r["nome"] = limpo
        if cor:
            lida = ler_cor(cor)
            if lida is None:
                await responder(interaction, T.COR_INVALIDA.format(cor=cor[:20]))
                return
            r["cor1"], r["holo"] = lida, False
        if cor2 is not None:
            if cor2.strip():
                lida2 = ler_cor(cor2)
                if lida2 is None:
                    await responder(interaction, T.COR_INVALIDA.format(cor=cor2[:20]))
                    return
                if not rec["degrade"]:
                    await responder(interaction, T.SEM_DEGRADE)
                    return
                r["cor2"], r["holo"] = lida2, False
            else:
                r["cor2"] = 0
        if holo is not None:
            if holo and not rec["holo"]:
                await responder(interaction, T.SEM_HOLO)
                return
            r["holo"] = holo
        if icone is not None:
            if icone and (not rec["icone"] or icone not in ICONES):
                await responder(interaction, T.SEM_ICONE)
                return
            r["icone"] = icone
        await interaction.response.edit_message(embed=self._embed_cargo(view.tipo, view.atual, r), attachments=[self._arquivo_previa(r)], view=view)

    # ---------------------------------------------------------------- meu perfil (cartão do /perfil)
    async def _montar_perfil(self, guild: discord.Guild, membro: discord.Member) -> tuple[discord.Embed, Optional[discord.File]]:
        banco = self.bot.banco
        cfg = await banco.perfil_config_obter(guild.id, membro.id)
        visual = await banco.perfil_visual_obter(guild.id, membro.id)
        e = embed(T.PERFIL_TITULO, T.PERFIL_EXPLICA)
        eco = self.bot.get_cog("Economia")
        if eco is None:
            return e, None
        try:
            png = await eco.cartao_png(guild, membro, membro.id, cfg=cfg, visual=visual)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Falha ao desenhar a prévia do perfil de %s", membro.id)
            e.description = T.PERFIL_ERRO_CARTAO
            return e, None
        e.set_image(url="attachment://perfil.png")
        return e, discord.File(BytesIO(png), filename="perfil.png")

    async def abrir_perfil(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, T.SO_MEMBROS)
            return
        await interaction.response.defer(ephemeral=True)
        e, arquivo = await self._montar_perfil(guild, membro)
        await responder(interaction, embed=e, view=PerfilView(membro.id, self), file=arquivo)

    async def perfil_mudar(self, interaction: discord.Interaction, view: PerfilView, *, frase: Optional[str] = None, cor_nome: Optional[int] = None,
                           cena: Optional[str] = None, tom: Optional[str] = None, alternar: Optional[str] = None) -> None:
        """Salva a mudança e redesenha a prévia. `alternar` = mostrar_instagram ou mostrar_jogo (liga/desliga)."""
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        banco = self.bot.banco
        if frase is not None:
            from cogs.perfil_config import limpar_bio

            limpa, _cortada = limpar_bio(frase)
            if frase.strip() and not limpa:
                await responder(interaction, T.PERFIL_FRASE_VAZIA)
                return
            await banco.perfil_config_definir(guild.id, membro.id, bio=limpa)
        if alternar in ("mostrar_instagram", "mostrar_jogo"):
            if alternar == "mostrar_instagram":
                vinc = await banco.insta_vinculo(guild.id, membro.id)
                if not (vinc and vinc["estado"] == "aprovado"):
                    await responder(interaction, T.PERFIL_INSTA_SEM)
                    return
            cfg = await banco.perfil_config_obter(guild.id, membro.id)
            await banco.perfil_config_definir(guild.id, membro.id, **{alternar: not cfg[alternar]})
        campos: dict = {}
        if cor_nome is not None:
            campos["cor_nome"] = max(0, min(int(cor_nome), 0xFFFFFF))
        if cena is not None:
            campos["cena"] = cena if cena in CENAS or cena == "" else ""
        if tom is not None:
            campos["tom"] = tom if tom in TONS else ""
        if campos:
            await banco.perfil_visual_definir(guild.id, membro.id, **campos)
        await interaction.response.defer()
        e, arquivo = await self._montar_perfil(guild, membro)
        try:
            await interaction.edit_original_response(embed=e, attachments=[arquivo] if arquivo else [], view=view)
        except discord.HTTPException:
            log.warning("Não consegui atualizar a tela Meu perfil", exc_info=True)

    async def abrir_cargo(self, interaction: discord.Interaction) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, T.SO_MEMBROS)
            return
        tipo = await self.tipo_membro(membro)
        if tipo is None:
            await responder(interaction, T.SEM_BENEFICIO)
            return
        atual = await self.bot.banco.atelie_cargo_obter(guild.id, membro.id)
        view = MeuCargoView(membro.id, self, tipo, atual)
        if not view.rascunho["nome"]:
            view.rascunho["nome"] = limpar_nome(getattr(membro, "display_name", "")) or ""
        await responder(interaction, embed=self._embed_cargo(tipo, atual, view.rascunho), view=view, file=self._arquivo_previa(view.rascunho))

    async def aplicar_cargo(self, interaction: discord.Interaction, view: MeuCargoView, *, nome: Optional[str] = None, cor: Optional[str] = None,
                            cor2: Optional[str] = None, holo: Optional[bool] = None, icone: Optional[str] = None) -> None:
        """Cria ou ajusta o cargo pessoal. Cada argumento None = não mexe; cor2 '' = tira o degradê; icone '' = tira o ícone."""
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        await interaction.response.defer(ephemeral=True)
        tipo = await self.tipo_membro(membro)  # confere de novo: o benefício pode ter acabado
        if tipo is None:
            await responder(interaction, T.SEM_BENEFICIO)
            return
        rec = RECURSOS[tipo]
        atual = await self.bot.banco.atelie_cargo_obter(guild.id, membro.id)
        usar_nome = atual["nome"] if atual else ""
        cor1 = atual["cor1"] if atual else config.COR_PRINCIPAL
        cor_2 = atual["cor2"] if atual else 0
        usar_holo = atual["holo"] if atual else False
        usar_icone = atual["icone"] if atual else ""

        if nome is not None:
            existentes = {sem_acento(r.name) for r in guild.roles if not (atual and r.id == atual["role_id"])}
            usar_nome, erro = validar_nome(nome, existentes)
            if erro:
                await responder(interaction, erro)
                return
        if cor:
            lida = ler_cor(cor)
            if lida is None:
                await responder(interaction, T.COR_INVALIDA.format(cor=cor[:20]))
                return
            cor1 = legivel(lida)
            usar_holo = False
        if cor2 is not None:
            if cor2.strip():
                if not rec["degrade"]:
                    await responder(interaction, T.SEM_DEGRADE)
                    return
                lida2 = ler_cor(cor2)
                if lida2 is None:
                    await responder(interaction, T.COR_INVALIDA.format(cor=cor2[:20]))
                    return
                cor_2 = legivel(lida2)
                usar_holo = False
            else:
                cor_2 = 0
        if holo is not None:
            if holo and not rec["holo"]:
                await responder(interaction, T.SEM_HOLO)
                return
            usar_holo = holo
        if icone is not None:
            if icone and not rec["icone"]:
                await responder(interaction, T.SEM_ICONE)
                return
            if icone and icone not in ICONES:
                return
            usar_icone = icone
        if not usar_nome:
            await responder(interaction, T.NOME_INVALIDO_TAMANHO)
            return
        if (usar_holo or cor_2) and "ENHANCED_ROLE_COLORS" not in guild.features:
            await responder(interaction, T.SEM_RECURSO_SERVIDOR)
            return
        if not atual and await self.bot.banco.atelie_cargos_total(guild.id) >= MAX_PESSOAIS:
            await responder(interaction, T.LIMITE_CARGOS)
            return

        payload = {"name": usar_nome, "colors": cores_payload(cor1, cor_2, usar_holo), "permissions": "0", "hoist": False, "mentionable": False}
        arquivo = PASTA_ICONES / f"{usar_icone}.png"
        payload["icon"] = _data_uri(arquivo) if usar_icone and arquivo.exists() else None
        try:
            role_id = await self._gravar_cargo(guild, membro, atual, payload)
        except discord.Forbidden:
            await responder(interaction, T.ERRO_CRIAR)
            return
        except discord.HTTPException:
            log.warning("Falha ao gravar o cargo pessoal de %s", membro.id, exc_info=True)
            await responder(interaction, T.ERRO_CRIAR)
            return
        if role_id is None:
            await responder(interaction, T.SEM_ANCORA)
            return
        await self.bot.banco.atelie_cargo_salvar(guild.id, membro.id, role_id, usar_nome, cor1, cor_2, usar_holo, usar_icone)
        view.atual = {"role_id": role_id, "nome": usar_nome, "cor1": cor1, "cor2": cor_2, "holo": usar_holo, "icone": usar_icone}
        view.rascunho = {"nome": usar_nome, "cor1": cor1, "cor2": cor_2, "holo": usar_holo, "icone": usar_icone}
        try:
            await interaction.edit_original_response(embed=self._embed_cargo(tipo, view.atual, view.rascunho), view=view, attachments=[self._arquivo_previa(view.rascunho)])
        except discord.HTTPException:
            pass
        await responder(interaction, T.CARGO_SALVO.format(resumo=resumo(usar_nome, cor1, cor_2, usar_holo, usar_icone)))

    async def _gravar_cargo(self, guild: discord.Guild, membro: discord.Member, atual: Optional[dict], payload: dict) -> Optional[int]:
        """Edita o cargo existente ou cria um novo (sem permissões, logo acima do separador ✦ CORES ✦). Devolve o ID, ou None sem âncora."""
        if atual is not None and guild.get_role(atual["role_id"]) is not None:
            await self.bot.http.request(Route("PATCH", "/guilds/{guild_id}/roles/{role_id}", guild_id=guild.id, role_id=atual["role_id"]),
                                        json=payload, reason="Kiza: Ateliê (cargo pessoal)")
            await self.subir_sobre_a_equipe(membro, atual["role_id"])
            return atual["role_id"]
        ancora = await self._ancora(guild)
        if ancora is None:
            return None
        dados = await self.bot.http.request(Route("POST", "/guilds/{guild_id}/roles", guild_id=guild.id), json=payload, reason="Kiza: Ateliê (cargo pessoal)")
        role_id = int(dados["id"])
        await membro.add_roles(discord.Object(id=role_id), reason="Kiza: Ateliê (cargo pessoal)")
        try:
            await guild.edit_role_positions({discord.Object(id=role_id): ancora.position + 1}, reason="Kiza: Ateliê (cargo pessoal)")
        except discord.HTTPException:
            log.warning("Não consegui posicionar o cargo pessoal %s", role_id, exc_info=True)
        await self.subir_sobre_a_equipe(membro, role_id)
        return role_id

    async def remover_cargo_pedido(self, interaction: discord.Interaction, view: MeuCargoView) -> None:
        guild, membro = interaction.guild, interaction.user
        if guild is None or not hasattr(membro, "premium_since"):
            return
        await interaction.response.defer(ephemeral=True)
        await self.remover_cargo(guild, membro.id)
        view.atual = None
        try:
            view.rascunho = {"nome": "", "cor1": config.COR_PRINCIPAL, "cor2": 0, "holo": False, "icone": ""}
            await interaction.edit_original_response(embed=self._embed_cargo(view.tipo, None, view.rascunho), view=view, attachments=[self._arquivo_previa(view.rascunho)])
        except discord.HTTPException:
            pass
        await responder(interaction, T.CARGO_REMOVIDO)

    # ---------------------------------------------------------------- admin
    @atelie.command(name="publicar", description="Publica (ou atualiza) o painel do Ateliê no canal 🅾・atelie.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def publicar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            return
        canal = await self._canal_painel(guild)
        if canal is None:
            await responder(interaction, T.SEM_CANAL)
            return
        await interaction.response.defer(ephemeral=True)
        await self.publicar_painel(guild, canal)
        await responder(interaction, T.PUBLICADO.format(canal=canal.mention))

    async def _canal_painel(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        """🅾・atelie (config.CANAL_ATELIE_ID); se ele não existir no servidor, cai no canal de cargos do /setup."""
        canal = guild.get_channel(config.CANAL_ATELIE_ID)
        if not isinstance(canal, discord.TextChannel):
            canal_id = await self.bot.banco.get_config_int(guild.id, "canal_painel_cargos")
            canal = guild.get_channel(canal_id) if canal_id else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def publicar_painel(self, guild: discord.Guild, canal: discord.TextChannel) -> None:
        e = embed(T.PAINEL_TITULO, T.PAINEL_DESCRICAO)
        e.set_footer(text=T.PAINEL_RODAPE)
        await publicar_ou_editar(self.bot, guild, canal, "painel_atelie", embeds=[e], view=AtelieView())


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Atelie(bot))
