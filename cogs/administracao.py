"""Administração da equipe no Discord.

* `/administracao setup` (Admin): cria ou reorganiza a estrutura da equipe em cinco áreas (Central, Operações Helpers, Operações Staff,
  Liderança e Administração; veja `utils/estrutura_equipe.py`), cada uma visível só para os cargos certos. Mostra uma prévia e só mexe depois
  do "Aplicar agora". Pode rodar de novo sem duplicar: guarda o id de tudo no banco e reaproveita o que já existe. Canais antigos que saem
  (manuais, chats e mídias separados) vão para um ARQUIVO só do Admin: nada é apagado.
* `/administracao manuais` (Admin): posta de novo (edita) a documentação, os guias e as mensagens de abertura dos canais.
* `/equipe` (Header ou Admin): quem está na equipe, quem ligou a conta do jogo e o uso do modo Staff nos últimos 7 dias.

O cargo do jogo vem do Discord pelo `/mc/sync` (veja cogs_minecraft/ponte.py e utils/permissoes.py).
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_admin
from cogs_minecraft.embeds import tempo_curto
from utils import estrutura_equipe as estrutura
from utils.estrutura_equipe import NOME_PAPEL as NOME_QUEM
from utils.helpers import embed, publicar_ou_editar
from utils.permissoes import checar_membro, exigir_header, exigir_nivel, ids_header
from utils.views import DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.administracao")

DIAS_RESUMO = 7
LIMITE_CAMPO = 1000  # o Discord aceita 1024 por campo de embed
COR_AREA = {"central": 0x3498DB, "helpers": 0x57F287, "staff": 0x5865F2, "lideranca": 0xF1C40F, "admin": 0xE74C3C}
CHAVE_ARQUIVO = "equipe_cat_arquivo"
LOTE_AUDITORIA = 15  # linhas de auditoria por mensagem do canal 📋・auditoria


# ------------------------------------------------------------------ funções puras (testáveis)
def previa(papeis_nomes: dict[str, list[str]]) -> str:
    """Texto da prévia do setup: o que será criado e quem vê cada área, e o que sai para o arquivo."""
    texto = estrutura.previa(papeis_nomes)
    saem = "\n".join(f"  • {motivo}" for motivo in estrutura.CANAIS_PARA_ARQUIVAR.values())
    return texto + "\n\n**Vão para o 📦 ARQUIVO (só Admin, nada é apagado)**\n" + saem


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


def linha_da_auditoria(r: Any) -> str:
    """Uma linha do canal 📋・auditoria: quando, quem, o quê, em quem e o resultado (texto curto; o detalhe fica no banco)."""
    alvo = f" → **{r['alvo_nome'] or r['alvo_id']}**" if (r["alvo_nome"] or r["alvo_id"]) else ""
    motivo = f"\n   ↳ {str(r['motivo'])[:160]}" if r["motivo"] else ""
    resultado = "" if r["resultado"] == "ok" else f" ⚠️ {r['resultado']}"
    return f"<t:{r['ts']}:t> · **{r['ator_nome'] or r['ator_tipo']}** · `{r['acao']}`{alvo}{resultado}{motivo}"


# ------------------------------------------------------------------ prévia com confirmação
class ConfirmarSetup(DonoView):
    def __init__(self, cog: "Administracao", dono_id: int, guild: discord.Guild, header_staff: Optional[discord.Role], header_helper: Optional[discord.Role]) -> None:
        super().__init__(dono_id, timeout=300)
        self.cog, self.guild = cog, guild
        self.header_staff, self.header_helper = header_staff, header_helper

    @discord.ui.button(label="Aplicar agora", style=discord.ButtonStyle.success, emoji="✅")
    async def criar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content="⏳ Organizando as áreas, movendo os canais e postando a documentação...", embed=None, view=None)
        try:
            resumo = await self.cog.aplicar(self.guild, self.header_staff, self.header_helper, interaction.user)
        except discord.Forbidden:
            await interaction.edit_original_response(
                content="🦊 Não tenho permissão para criar ou mover canais. Preciso de **Gerenciar Canais** e **Gerenciar Cargos** "
                "(e meu cargo precisa estar acima dos cargos da equipe). O que já foi feito fica; rode de novo depois de ajustar."
            )
            return
        except discord.HTTPException:
            log.exception("Falha ao organizar as áreas da equipe")
            await interaction.edit_original_response(content="🦊 O Discord recusou parte do pedido. Veja o log da Kiza e tente de novo (é seguro repetir).")
            return
        await interaction.edit_original_response(content=None, embed=resumo)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content="Tudo bem, não mexi em nada.", embed=None, view=None)


class Administracao(commands.Cog):
    grupo = app_commands.Group(name="administracao", description="Estrutura, documentação e canais da equipe.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.espelhar_auditoria.start()

    async def cog_unload(self) -> None:
        self.espelhar_auditoria.cancel()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ cargos
    async def papeis(self, guild: discord.Guild) -> dict[str, list[discord.Role]]:
        """Cargos de cada nível da equipe (do /setup e dos headers)."""
        mapa = await self.bot.banco.mapa_niveis(guild.id)
        por_nivel = {3: "admin", 2: "staff", 1: "helper"}
        saida: dict[str, list[discord.Role]] = {k: [] for k in estrutura.PAPEIS}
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
    @grupo.command(name="setup", description="(Admin) Cria ou reorganiza as áreas da equipe: canais, permissões, guias e documentação.")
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
        e = embed("🛡️ Estrutura da equipe", previa(nomes)[:4000], config.COR_INFO)
        e.set_footer(text="Nada muda até você tocar em Aplicar agora. Canais existentes são renomeados e movidos (o histórico fica); dá para rodar de novo sem duplicar.")
        await interaction.response.send_message(embed=e, view=ConfirmarSetup(self, interaction.user.id, guild, header_staff, header_helper), ephemeral=True)

    async def aplicar(
        self, guild: discord.Guild, header_staff: Optional[discord.Role], header_helper: Optional[discord.Role], quem: Optional[discord.abc.User] = None
    ) -> discord.Embed:
        """Cria (ou reaproveita) áreas e canais, define as permissões, arquiva o que saiu e posta a documentação."""
        banco = self.bot.banco
        if header_staff is not None:
            await banco.set_config(guild.id, "cargo_header_staff", str(header_staff.id))
        if header_helper is not None:
            await banco.set_config(guild.id, "cargo_header_helper", str(header_helper.id))
        papeis_obj = await self.papeis(guild)
        papeis = {k: [c.id for c in v] for k, v in papeis_obj.items()}
        novos: list[str] = []
        movidos: list[str] = []
        adotadas: set[int] = set()
        linhas: list[str] = []
        for posicao, cat in enumerate(estrutura.CATEGORIAS):
            categoria, nova = await self._garantir_categoria(guild, cat, papeis, posicao)
            adotadas.add(categoria.id)
            linhas.append(f"**{cat.nome}**" + (" (nova)" if nova else ""))
            for canal_def in cat.canais:
                canal, estado = await self._garantir_canal(guild, categoria, cat, canal_def, papeis)
                (novos if estado == "novo" else movidos if estado == "ajustado" else []).append(canal.mention if hasattr(canal, "mention") else canal.name)
                linhas.append(f"  {canal.mention}" + (" (novo)" if estado == "novo" else ""))
        arquivados = await self._arquivar(guild, papeis)
        apagadas = await self._apagar_categorias_antigas(guild, adotadas)
        publicados = await self.publicar_tudo(guild)
        e = embed("✅ Equipe organizada", "\n".join(linhas)[:3500], config.COR_PRINCIPAL)
        e.add_field(name="Novos", value=", ".join(novos) or "nenhum", inline=False)
        e.add_field(name="Arquivados (só Admin)", value=", ".join(arquivados) or "nenhum", inline=False)
        if apagadas:
            e.add_field(name="Categorias antigas vazias removidas", value=", ".join(apagadas), inline=False)
        e.add_field(name="Publicado ou atualizado", value=f"{publicados} mensagens (guias, documentação e aberturas)", inline=False)
        e.add_field(
            name="Falta só",
            value="• Cargos do jogo vêm do Discord sozinhos (conta ligada com `/minecraft vincular`).\n"
            "• Conferiu o arquivo? Apague os canais de lá quando quiser.\n• Mudou um texto? `/administracao manuais` atualiza.",
            inline=False,
        )
        await banco.auditar(
            guild.id, ator_tipo="discord", ator_id=getattr(quem, "id", 0), ator_nome=str(quem or "Kiza"), acao="equipe_reorganizada", alvo_tipo="servidor",
            alvo_id=guild.id, alvo_nome=guild.name, antes="", depois=f"{len(novos)} novos, {len(arquivados)} arquivados", motivo="Estrutura da equipe em cinco áreas",
        )
        return e

    def _overwrites(self, guild: discord.Guild, regras: dict[int, dict[str, bool]], *, dono: bool = False) -> dict[Any, discord.PermissionOverwrite]:
        saida: dict[Any, discord.PermissionOverwrite] = {}
        for rid, flags in regras.items():
            alvo = guild.default_role if rid == 0 else guild.get_role(rid)
            if alvo is not None:
                saida[alvo] = discord.PermissionOverwrite(**flags)
        if dono:
            proprietario = guild.owner or (guild.get_member(guild.owner_id) if guild.owner_id else None)
            if proprietario is not None:
                saida[proprietario] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True, manage_messages=True, attach_files=True, embed_links=True
                )
        if guild.me is not None:
            saida[guild.me] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, embed_links=True, read_message_history=True, manage_messages=True, manage_channels=True,
                create_public_threads=True, send_messages_in_threads=True, manage_threads=True, connect=True, speak=True,
            )
        return saida

    async def _por_config(self, guild: discord.Guild, chave: str) -> Optional[discord.abc.GuildChannel]:
        cid = await self.bot.banco.get_config_int(guild.id, chave)
        return guild.get_channel(cid) if cid else None

    async def _garantir_categoria(self, guild: discord.Guild, cat: estrutura.Categoria, papeis: dict[str, list[int]], posicao: int) -> tuple[discord.CategoryChannel, bool]:
        banco = self.bot.banco
        overwrites = self._overwrites(guild, estrutura.regras_da_categoria(cat, papeis))
        existente = await self._por_config(guild, cat.chave_config)
        for chave_antiga in cat.legado:  # categoria que já existia com outro nome: é a mesma, só muda
            if isinstance(existente, discord.CategoryChannel):
                break
            existente = await self._por_config(guild, chave_antiga)
        if isinstance(existente, discord.CategoryChannel):
            await existente.edit(name=cat.nome, overwrites=overwrites, position=posicao, reason="Kiza: estrutura da equipe")
            await banco.set_config(guild.id, cat.chave_config, str(existente.id))
            return existente, False
        categoria = await guild.create_category(cat.nome, overwrites=overwrites, reason="Kiza: estrutura da equipe")
        try:
            await categoria.edit(position=posicao)
        except discord.HTTPException:
            pass
        await banco.set_config(guild.id, cat.chave_config, str(categoria.id))
        return categoria, True

    async def _garantir_canal(
        self, guild: discord.Guild, categoria: discord.CategoryChannel, cat: estrutura.Categoria, canal_def: estrutura.Canal, papeis: dict[str, list[int]]
    ) -> tuple[Any, str]:
        """Devolve (canal, "novo" | "ajustado"). Canal que já existe (pela chave guardada) é renomeado e movido; o histórico fica."""
        banco = self.bot.banco
        regras = estrutura.regras_do_canal(cat, canal_def, papeis)
        overwrites = self._overwrites(guild, regras, dono=canal_def.escreve == "dono")
        tipos = (discord.VoiceChannel,) if canal_def.tipo == "voz" else (discord.TextChannel,)
        existente = await self._por_config(guild, canal_def.chave_config)
        if isinstance(existente, tipos):
            extra: dict[str, Any] = {} if canal_def.tipo == "voz" else {"topic": canal_def.tema or None}
            await existente.edit(name=canal_def.nome, category=categoria, overwrites=overwrites, reason="Kiza: estrutura da equipe", **extra)
            return existente, "ajustado"
        if canal_def.tipo == "voz":
            canal = await categoria.create_voice_channel(canal_def.nome, overwrites=overwrites, reason="Kiza: estrutura da equipe")
        else:
            canal = await categoria.create_text_channel(canal_def.nome, topic=canal_def.tema or None, overwrites=overwrites, reason="Kiza: estrutura da equipe")
        await banco.set_config(guild.id, canal_def.chave_config, str(canal.id))
        return canal, "novo"

    async def _arquivar(self, guild: discord.Guild, papeis: dict[str, list[int]]) -> list[str]:
        """Move os canais antigos que saíram da estrutura para o ARQUIVO (só Admin). Nada é apagado."""
        banco = self.bot.banco
        achados = [(chave, await self._por_config(guild, chave)) for chave in estrutura.CANAIS_PARA_ARQUIVAR]
        achados = [(chave, c) for chave, c in achados if isinstance(c, discord.TextChannel)]
        if not achados:
            return []
        overwrites = self._overwrites(guild, estrutura.regras_da_categoria(estrutura.ARQUIVO, papeis))
        arquivo = await self._por_config(guild, CHAVE_ARQUIVO)
        if not isinstance(arquivo, discord.CategoryChannel):
            arquivo = await guild.create_category(estrutura.ARQUIVO.nome, overwrites=overwrites, reason="Kiza: arquivo da equipe")
            await banco.set_config(guild.id, CHAVE_ARQUIVO, str(arquivo.id))
        nomes = []
        for chave, canal in achados:
            # sincroniza com o arquivo: só Admin vê, e ninguém escreve (é histórico)
            sobre = {alvo: discord.PermissionOverwrite(**{**{p: v for p, v in ov}, "send_messages": False}) if isinstance(alvo, discord.Role) else ov for alvo, ov in overwrites.items()}
            await canal.edit(category=arquivo, overwrites=sobre, reason=f"Kiza: arquivado ({estrutura.CANAIS_PARA_ARQUIVAR[chave]})")
            await banco.set_config(guild.id, chave, None)  # o bot não posta mais nele
            nomes.append(f"#{canal.name}")
        return nomes

    async def _apagar_categorias_antigas(self, guild: discord.Guild, adotadas: set[int]) -> list[str]:
        """Apaga as categorias antigas que ficaram vazias (e só elas; nunca uma que virou uma das cinco áreas)."""
        banco = self.bot.banco
        chaves = [*(c for cat in estrutura.CATEGORIAS for c in cat.legado), *estrutura.CATEGORIAS_ANTIGAS]
        apagadas = []
        for chave in dict.fromkeys(chaves):
            antiga = await self._por_config(guild, chave)
            if isinstance(antiga, discord.CategoryChannel) and antiga.id not in adotadas and not antiga.channels:
                apagadas.append(antiga.name)
                await antiga.delete(reason="Kiza: categoria antiga vazia depois da reorganização")
                await banco.set_config(guild.id, chave, None)
        return apagadas

    # ------------------------------------------------------------------ documentação, guias e aberturas
    async def _texto(self, guild: discord.Guild, chave: str) -> Optional[discord.TextChannel]:
        canal = await self._por_config(guild, estrutura.canal_por_chave(chave).chave_config)  # type: ignore[union-attr]
        return canal if isinstance(canal, discord.TextChannel) else None

    async def publicar_tudo(self, guild: discord.Guild) -> int:
        """Posta (ou edita, sem duplicar) os painéis e guias, a documentação e a mensagem de abertura de cada canal."""
        total = 0
        painel = self.bot.get_cog("PainelEquipe")
        if painel is not None:
            total += len(await painel.publicar_paineis(guild))  # type: ignore[attr-defined]
        total += await self.postar_documentacao(guild)
        return total

    async def postar_documentacao(self, guild: discord.Guild) -> int:
        """Central de documentação, manual da Staff no guia-staff, guia da liderança e abertura dos canais."""
        total = 0

        async def manual(canal_chave: str, manual_chave: str, area: str, prefixo: str, extra: Optional[tuple[str, str]] = None) -> None:
            nonlocal total
            canal = await self._texto(guild, canal_chave)
            if canal is None:
                return
            mensagens = textos_admin.manual_do(manual_chave)
            cor = COR_AREA[area]
            for i, mensagem in enumerate(mensagens):
                embeds = [embed(titulo, descricao, cor) for titulo, descricao in mensagem]
                if extra is not None and i == len(mensagens) - 1 and len(embeds) < 10:
                    embeds.append(embed(extra[0], extra[1], cor))
                embeds[-1].set_footer(text=f"Kiza • {prefixo} ({i + 1}/{len(mensagens)})")
                await publicar_ou_editar(self.bot, guild, canal, f"doc_{canal_chave}_{i}", embeds=embeds)
                total += 1

        mapa = ("🗺️ Mapa dos canais", estrutura.mapa_para_todos())
        await manual("documentacao", "helper", "central", "Documentação da equipe", extra=mapa)
        await manual("guia_staff", "staff", "staff", "Manual da Staff")
        await manual("guia_lideranca", "headers", "lideranca", "Guia da liderança")
        cores = {cat.chave: COR_AREA[cat.chave] for cat in estrutura.CATEGORIAS}
        for cat, canal_def in estrutura.todos_os_canais():
            abertura = textos_admin.ABERTURAS.get(canal_def.chave)
            canal = await self._texto(guild, canal_def.chave) if abertura else None
            if canal is not None and abertura is not None:
                await publicar_ou_editar(self.bot, guild, canal, f"abertura_{canal_def.chave}", embeds=[embed(abertura[0], abertura[1], cores[cat.chave])])
                total += 1
        return total

    @grupo.command(name="manuais", description="(Admin) Atualiza a documentação, os guias e as aberturas dos canais da equipe.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def manuais(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        try:
            total = await self.publicar_tudo(guild)
        except discord.HTTPException:
            log.exception("Falha ao postar a documentação")
            await interaction.followup.send("🦊 Não consegui postar. Confira se eu vejo e escrevo nos canais da equipe.", ephemeral=True)
            return
        if total == 0:
            await interaction.followup.send("🦊 Ainda não há canais da equipe. Rode `/administracao setup` primeiro.", ephemeral=True)
            return
        await interaction.followup.send(f"✅ Documentação e guias atualizados ({total} mensagens).", ephemeral=True)

    # ------------------------------------------------------------------ auditoria no canal da Administração
    @tasks.loop(minutes=2)
    async def espelhar_auditoria(self) -> None:
        """Copia as ações novas da auditoria para o canal 📋・auditoria (a tabela continua sendo a fonte; o canal é só leitura)."""
        try:
            for guild in self.bot.guilds:
                canal = await self._texto(guild, "auditoria")
                if canal is None:
                    continue
                banco = self.bot.banco
                ultimo = await banco.get_config_int(guild.id, "auditoria_espelhada_ate")
                if ultimo is None:  # primeira vez: começa do que já existe, sem despejar o histórico inteiro no canal
                    topo = await banco.auditoria_listar(guild.id, limite=1)
                    await banco.set_config(guild.id, "auditoria_espelhada_ate", str(topo[0]["id"] if topo else 0))
                    continue
                novos = await banco.auditoria_depois_de(guild.id, ultimo, 60)
                for i in range(0, len(novos), LOTE_AUDITORIA):
                    lote = novos[i : i + LOTE_AUDITORIA]
                    await canal.send(embed=embed("📋 Auditoria", "\n".join(linha_da_auditoria(r) for r in lote)[:4000], config.COR_INFO), allowed_mentions=discord.AllowedMentions.none())
                    await banco.set_config(guild.id, "auditoria_espelhada_ate", str(lote[-1]["id"]))
        except Exception:
            log.exception("Erro ao espelhar a auditoria")

    @espelhar_auditoria.before_loop
    async def _antes_auditoria(self) -> None:
        await self.bot.wait_until_ready()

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
