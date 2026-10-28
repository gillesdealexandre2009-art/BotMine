"""Administração da equipe no Discord.

* `/administracao setup` (Admin): cria as categorias da equipe (Cantinho STAFF, HELPER e HEADERS) com os canais de manual, chat, mídias e call,
  cada uma visível só para os cargos certos, e posta os manuais em embed. Mostra uma prévia e só cria depois do "Criar agora".
  Pode (re)criar sem duplicar: guarda o id de tudo no banco e reaproveita o que já existe.
* `/administracao manuais` (Admin): posta de novo (edita) os manuais depois de uma mudança no texto.
* `/equipe` (Header ou Admin): quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff nos últimos 7 dias.

O cargo do jogo vem do Discord pelo `/mc/sync` (veja cogs_minecraft/ponte.py e utils/permissoes.py).
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos_admin
from cogs_minecraft.embeds import tempo_curto
from utils.helpers import embed, publicar_ou_editar
from utils.permissoes import checar_membro, exigir_header, exigir_nivel, ids_header
from utils.views import DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.administracao")

DIAS_RESUMO = 7
LIMITE_CAMPO = 1000  # o Discord aceita 1024 por campo de embed
COR_CATEGORIA = {"staff": 0x5865F2, "helper": 0x57F287, "headers": 0xF1C40F}
NOME_QUEM = {
    "admin": "Admin",
    "header_staff": "Header Staff",
    "staff": "Staff",
    "header_helper": "Header Helper",
    "helper": "Helper",
}


# ------------------------------------------------------------------ funções puras (testáveis)
def chave_canal(categoria: str, canal: str) -> str:
    """Chave de configuração do canal (guarda o id): canal_adm_<categoria>_<canal>. O log do modo Staff usa canal_adm_modo (a ponte lê esse)."""
    return "canal_adm_modo" if canal == "modo_log" else f"canal_adm_{categoria}_{canal}"


def chave_categoria(categoria: str) -> str:
    return f"adm_categoria_{categoria}"


def regras_do_canal(categoria: dict[str, Any], canal: dict[str, Any], papeis: dict[str, list[int]]) -> dict[int, dict[str, bool]]:
    """Permissões de um canal da equipe: id do cargo -> flags. A chave 0 é o @everyone.

    Quem vê é quem a categoria diz (`quem`). Canal só de leitura (`escreve == "admin"`): só os cargos Admin escrevem. Voz: entrar e falar."""
    regras: dict[int, dict[str, bool]] = {0: {"view_channel": False, "send_messages": False, "connect": False}}
    admins = set(papeis.get("admin", []))
    for chave in categoria["quem"]:
        for rid in papeis.get(chave, []):
            if canal["tipo"] == "voz":
                regras[rid] = {"view_channel": True, "connect": True, "speak": True, "stream": True, "use_voice_activation": True}
                continue
            pode_escrever = canal["escreve"] != "admin" or rid in admins
            regras[rid] = {
                "view_channel": True,
                "read_message_history": True,
                "send_messages": pode_escrever,
                "embed_links": pode_escrever,
                "attach_files": pode_escrever,
                "add_reactions": True,
            }
    return regras


def previa(papeis_nomes: dict[str, list[str]]) -> str:
    """Texto da prévia do setup: o que será criado e quem vê cada categoria."""
    linhas = []
    for cat in textos_admin.CATEGORIAS:
        quem = ", ".join(NOME_QUEM[q] for q in cat["quem"])
        canais = "\n".join(f"  • {c['nome']} ({'voz' if c['tipo'] == 'voz' else 'só leitura' if c['escreve'] == 'admin' else 'texto'})" for c in cat["canais"])
        linhas.append(f"**{cat['nome']}**\n_Quem vê: {quem}_\n{canais}")
    avisos = [f"⚠️ Nenhum cargo definido para **{NOME_QUEM[k]}**." for k in ("header_staff", "header_helper", "staff", "helper", "admin") if not papeis_nomes.get(k)]
    cargos = "\n".join(f"• **{NOME_QUEM[k]}**: {', '.join(v) if v else '_nenhum_'}" for k, v in papeis_nomes.items())
    texto = "\n\n".join(linhas) + "\n\n**Cargos usados**\n" + cargos
    if avisos:
        texto += "\n\n" + "\n".join(avisos) + "\n_Defina em `/setup` (cargos) ou passe `header_staff` e `header_helper` neste comando._"
    return texto


def agrupar_em_campos(linhas: list[str], limite: int = LIMITE_CAMPO) -> list[str]:
    """Junta linhas em blocos de até `limite` caracteres (um campo de embed cada)."""
    blocos: list[str] = []
    atual = ""
    for linha in linhas:
        linha = linha[:limite]
        if atual and len(atual) + 1 + len(linha) > limite:
            blocos.append(atual)
            atual = linha
        else:
            atual = f"{atual}\n{linha}" if atual else linha
    if atual:
        blocos.append(atual)
    return blocos


def linha_da_equipe(nome: str, mc_nome: Optional[str], resumo: Optional[dict[str, Any]]) -> str:
    """Uma linha do /equipe: nome no Discord, conta do jogo e o uso do modo Staff na semana."""
    if mc_nome is None:
        return f"• **{nome}**: ⚠️ sem conta do jogo ligada"
    if not resumo or not resumo["entradas"]:
        return f"• **{nome}** (🎮 {mc_nome}): sem uso do modo Staff"
    tempo = tempo_curto(resumo["segundos"])
    return f"• **{nome}** (🎮 {mc_nome}): 🛡️ {tempo} em {resumo['entradas']}x · {resumo['tps']} visitas · última <t:{resumo['ultima']}:R>"


# ------------------------------------------------------------------ prévia com confirmação
class ConfirmarSetup(DonoView):
    def __init__(self, cog: "Administracao", dono_id: int, guild: discord.Guild, header_staff: Optional[discord.Role], header_helper: Optional[discord.Role]) -> None:
        super().__init__(dono_id, timeout=300)
        self.cog, self.guild = cog, guild
        self.header_staff, self.header_helper = header_staff, header_helper

    @discord.ui.button(label="Criar agora", style=discord.ButtonStyle.success, emoji="✅")
    async def criar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content="⏳ Criando as categorias e postando os manuais...", embed=None, view=None)
        try:
            resumo = await self.cog.aplicar(self.guild, self.header_staff, self.header_helper)
        except discord.Forbidden:
            await interaction.edit_original_response(
                content="🦊 Não tenho permissão para criar canais ou definir permissões. Preciso de **Gerenciar Canais** e **Gerenciar Cargos** "
                "(e meu cargo precisa estar acima dos cargos da equipe)."
            )
            return
        except discord.HTTPException:
            log.exception("Falha ao criar as categorias da equipe")
            await interaction.edit_original_response(content="🦊 O Discord recusou parte do pedido. Veja o log da Kiza e tente de novo.")
            return
        await interaction.edit_original_response(content=None, embed=resumo)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content="Tudo bem, não criei nada.", embed=None, view=None)


class Administracao(commands.Cog):
    grupo = app_commands.Group(name="administracao", description="Categorias e manuais da equipe.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ cargos
    async def papeis(self, guild: discord.Guild) -> dict[str, list[discord.Role]]:
        """Cargos de cada nível da equipe (do /setup e dos headers)."""
        mapa = await self.bot.banco.mapa_niveis(guild.id)
        por_nivel = {3: "admin", 2: "staff", 1: "helper"}
        saida: dict[str, list[discord.Role]] = {k: [] for k in ("admin", "header_staff", "staff", "header_helper", "helper")}
        for rid, nivel in mapa.items():
            cargo = guild.get_role(rid)
            if cargo is not None and nivel in por_nivel:
                saida[por_nivel[nivel]].append(cargo)
        header_staff, header_helper = await ids_header(self.bot, guild.id)
        for chave, rid in (("header_staff", header_staff), ("header_helper", header_helper)):
            cargo = guild.get_role(rid) if rid else None
            if cargo is not None:
                saida[chave].append(cargo)
        return saida

    # ------------------------------------------------------------------ setup
    @grupo.command(name="setup", description="(Admin) Cria as categorias da equipe (Staff, Helper e Headers) com canais, manuais e log do modo Staff.")
    @app_commands.describe(header_staff="Cargo do Header Staff", header_helper="Cargo do Header Helper")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def setup(self, interaction: discord.Interaction, header_staff: Optional[discord.Role] = None, header_helper: Optional[discord.Role] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        for cargo in (header_staff, header_helper):
            if cargo is not None and (cargo.is_default() or cargo.managed):
                await interaction.response.send_message("🦊 Esse cargo não serve (é o @everyone ou de um bot). Escolha um cargo comum.", ephemeral=True)
                return
        if header_staff is not None and header_helper is not None and header_staff.id == header_helper.id:
            await interaction.response.send_message("🦊 O Header Staff e o Header Helper precisam ser cargos diferentes.", ephemeral=True)
            return
        papeis = await self.papeis(guild)
        for chave, cargo in (("header_staff", header_staff), ("header_helper", header_helper)):
            if cargo is not None:
                papeis[chave] = [cargo]
        nomes = {k: [c.mention for c in v] for k, v in papeis.items()}
        e = embed("🛡️ Categorias da equipe", previa(nomes)[:4000], config.COR_INFO)
        e.set_footer(text="Nada é criado até você tocar em Criar agora. Dá para rodar de novo sem duplicar.")
        await interaction.response.send_message(embed=e, view=ConfirmarSetup(self, interaction.user.id, guild, header_staff, header_helper), ephemeral=True)

    async def aplicar(self, guild: discord.Guild, header_staff: Optional[discord.Role], header_helper: Optional[discord.Role]) -> discord.Embed:
        """Cria (ou reaproveita) categorias e canais, define as permissões e posta os manuais."""
        banco = self.bot.banco
        if header_staff is not None:
            await banco.set_config(guild.id, "cargo_header_staff", str(header_staff.id))
        if header_helper is not None:
            await banco.set_config(guild.id, "cargo_header_helper", str(header_helper.id))
        papeis_obj = await self.papeis(guild)
        papeis = {k: [c.id for c in v] for k, v in papeis_obj.items()}
        criados: list[str] = []
        for cat in textos_admin.CATEGORIAS:
            categoria = await self._garantir_categoria(guild, cat, papeis)
            criados.append(f"**{cat['nome']}**")
            for canal_def in cat["canais"]:
                canal, novo = await self._garantir_canal(guild, categoria, cat, canal_def, papeis)
                criados.append(f"  {canal.mention}{' (novo)' if novo else ''}")
            await self.postar_manual(guild, cat["chave"])
        e = embed("✅ Equipe pronta", "\n".join(criados), config.COR_PRINCIPAL)
        e.add_field(
            name="Falta só",
            value="• Cargos do jogo vêm do Discord sozinhos (conta ligada com `/minecraft vincular`).\n"
            "• Use `/equipe` para acompanhar a atividade.\n• Mudou um manual? `/administracao manuais` atualiza.",
            inline=False,
        )
        return e

    def _overwrites(self, guild: discord.Guild, regras: dict[int, dict[str, bool]]) -> dict[Any, discord.PermissionOverwrite]:
        saida: dict[Any, discord.PermissionOverwrite] = {}
        for rid, flags in regras.items():
            alvo = guild.default_role if rid == 0 else guild.get_role(rid)
            if alvo is not None:
                saida[alvo] = discord.PermissionOverwrite(**flags)
        saida[guild.me] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, embed_links=True, read_message_history=True, manage_messages=True, connect=True, speak=True
        )
        return saida

    async def _garantir_categoria(self, guild: discord.Guild, cat: dict[str, Any], papeis: dict[str, list[int]]) -> discord.CategoryChannel:
        banco = self.bot.banco
        base = {0: {"view_channel": False}}
        for chave in cat["quem"]:
            for rid in papeis.get(chave, []):
                base[rid] = {"view_channel": True}
        overwrites = self._overwrites(guild, base)
        existente = guild.get_channel(await banco.get_config_int(guild.id, chave_categoria(cat["chave"])) or 0)
        if isinstance(existente, discord.CategoryChannel):
            await existente.edit(overwrites=overwrites, reason="Kiza: categoria da equipe")
            return existente
        categoria = await guild.create_category(cat["nome"], overwrites=overwrites, reason="Kiza: categoria da equipe")
        await banco.set_config(guild.id, chave_categoria(cat["chave"]), str(categoria.id))
        return categoria

    async def _garantir_canal(
        self, guild: discord.Guild, categoria: discord.CategoryChannel, cat: dict[str, Any], canal_def: dict[str, Any], papeis: dict[str, list[int]]
    ) -> tuple[Any, bool]:
        banco = self.bot.banco
        chave = chave_canal(cat["chave"], canal_def["chave"])
        overwrites = self._overwrites(guild, regras_do_canal(cat, canal_def, papeis))
        tipos = (discord.VoiceChannel,) if canal_def["tipo"] == "voz" else (discord.TextChannel,)
        existente = guild.get_channel(await banco.get_config_int(guild.id, chave) or 0)
        if isinstance(existente, tipos):
            await existente.edit(category=categoria, overwrites=overwrites, reason="Kiza: canal da equipe")
            return existente, False
        if canal_def["tipo"] == "voz":
            canal = await categoria.create_voice_channel(canal_def["nome"], overwrites=overwrites, reason="Kiza: canal da equipe")
        else:
            canal = await categoria.create_text_channel(canal_def["nome"], topic=canal_def["tema"] or None, overwrites=overwrites, reason="Kiza: canal da equipe")
        await banco.set_config(guild.id, chave, str(canal.id))
        return canal, True

    # ------------------------------------------------------------------ manuais
    async def postar_manual(self, guild: discord.Guild, categoria: str) -> int:
        """Posta (ou edita) o manual e as mensagens de abertura dos canais da categoria. Devolve quantas mensagens."""
        banco = self.bot.banco
        cor = COR_CATEGORIA[categoria]
        total = 0

        async def canal_de(chave: str) -> Optional[discord.TextChannel]:
            c = guild.get_channel(await banco.get_config_int(guild.id, chave_canal(categoria, chave)) or 0)
            return c if isinstance(c, discord.TextChannel) else None

        manual = await canal_de("manual")
        if manual is not None:
            for i, mensagem in enumerate(textos_admin.manual_do(categoria)):
                embeds = [embed(titulo, descricao, cor) for titulo, descricao in mensagem]
                embeds[-1].set_footer(text=f"Kiza • Manual da equipe ({i + 1}/{len(textos_admin.manual_do(categoria))})")
                await publicar_ou_editar(self.bot, guild, manual, f"adm_manual_{categoria}_{i}", embeds=embeds)
                total += 1
        for chave, aberturas in (("chat", textos_admin.ABERTURA_CHAT), ("midias", textos_admin.ABERTURA_MIDIAS)):
            canal = await canal_de(chave)
            if canal is not None and categoria in aberturas:
                titulo, descricao = aberturas[categoria]
                await publicar_ou_editar(self.bot, guild, canal, f"adm_abertura_{categoria}_{chave}", embeds=[embed(titulo, descricao, cor)])
                total += 1
        if categoria == "staff":
            canal = await canal_de("modo_log")
            if canal is not None:
                titulo, descricao = textos_admin.ABERTURA_LOG
                await publicar_ou_editar(self.bot, guild, canal, "adm_abertura_staff_modo_log", embeds=[embed(titulo, descricao, cor)])
                total += 1
        return total

    @grupo.command(name="manuais", description="(Admin) Posta de novo os manuais da equipe (atualiza os que já existem).")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def manuais(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        try:
            total = sum([await self.postar_manual(guild, cat["chave"]) for cat in textos_admin.CATEGORIAS])
        except discord.HTTPException:
            log.exception("Falha ao postar os manuais")
            await interaction.followup.send("🦊 Não consegui postar os manuais. Confira se eu vejo e escrevo nos canais da equipe.", ephemeral=True)
            return
        if total == 0:
            await interaction.followup.send("🦊 Ainda não há canais da equipe. Rode `/administracao setup` primeiro.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ Manuais atualizados ({total} mensagens).", ephemeral=True)

    # ------------------------------------------------------------------ /equipe
    @app_commands.command(name="equipe", description="(Header) Quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff na semana.")
    @app_commands.guild_only()
    @exigir_header()
    async def equipe(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        banco = self.bot.banco
        papeis = await self.papeis(guild)
        resumo = await banco.adm_resumo(guild.id, int(time.time()) - DIAS_RESUMO * 86400)
        vistos: set[int] = set()
        e = embed("👥 Equipe", f"Uso do modo Staff nos últimos **{DIAS_RESUMO} dias**.", config.COR_PRINCIPAL)
        sem_conta = 0
        total = 0
        for chave in ("header_staff", "staff", "header_helper", "helper"):
            linhas: list[str] = []
            membros = sorted({m for r in papeis[chave] for m in r.members if not m.bot and m.id not in vistos}, key=lambda m: m.display_name.casefold())
            for membro in membros:
                vistos.add(membro.id)
                total += 1
                vinculo = await banco.mc_vinculo_de_usuario(guild.id, membro.id)
                mc_nome = vinculo["mc_nome"] if vinculo else None
                sem_conta += mc_nome is None
                linhas.append(linha_da_equipe(membro.display_name, mc_nome, resumo.get(banco.norm_mc(mc_nome)) if mc_nome else None))
            if not linhas:
                continue
            for i, bloco in enumerate(agrupar_em_campos(linhas)):
                e.add_field(name=f"{NOME_QUEM[chave]} ({len(membros)})" if i == 0 else "‎", value=bloco, inline=False)
        if total == 0:
            e.description = "Ainda não há ninguém nos cargos da equipe. Defina os cargos em `/setup` ou use `/administracao setup`."
        else:
            e.set_footer(text=f"{total} pessoas • {sem_conta} sem conta do jogo ligada (sem ela o cargo não passa para o jogo)")
        await interaction.followup.send(embed=e, ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Administracao(bot))
