"""Categorias fixas da equipe (Administração, Staff, Helpers) com painéis persistentes, guias e o canal do dono.

`/setup-equipe` (Admin) cria o que FALTA (nunca apaga nem mexe no que já existe) e publica/edita os painéis. Os botões usam as mesmas ações dos
comandos de moderação (exilar, suspender, banir, liberar) e a permissão é conferida a cada clique, não só pela visibilidade do canal.
Os painéis sobrevivem a reinícios (views persistentes com custom_id fixo).
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
from cogs.central_adm import ACOES, AcaoModal, embed_auditoria, ficha_do_jogador
from utils.equipe_layout import CATEGORIAS, CanalEquipe, CategoriaEquipe, cargos_que_veem, chave_config
from utils.helpers import embed, publicar_ou_editar, responder, truncar
from utils.permissoes import exigir_nivel, ids_header, nivel_do_membro, tem_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.painel_equipe")

GUIA_STAFF = (
    "**Dupe ou exploração de bug**\n"
    "1. Abra o incidente em `/incidente` e assuma o caso.\n"
    "2. Confira `/incidente blocos` (jogador, região, período) e peça vídeo se faltar.\n"
    "3. Suspeita não é prova: se ainda investiga, use **Suspender** (até 7 dias, não é culpa).\n"
    "4. Com prova, aplique a punição proporcional e registre o motivo e a prova.\n"
    "5. Confisco, limpeza de inventário ou do baú do End: só com evidência documentada e **2º administrador**.\n\n"
    "**Corte**\n"
    "Para caso que precisa de provas e defesa, use **Abrir corte**: o acusado entra no canal, a equipe anexa provas, propõe a sentença e, se for grave, outro Admin aprova.\n\n"
    "**X-ray**\n"
    "O alerta é só indício. Confira o histórico de blocos antes de qualquer medida.\n\n"
    "**Conduta**\n"
    "Advertência primeiro, exílio temporário se repetir, ban só para casos graves.\n\n"
    "**Regras de ouro**\n"
    "• Toda punição leva motivo e prova.\n"
    "• Caso difícil ou briga pessoal vai para o Header Staff e, se grave, para o Admin.\n"
    "• Nunca puna por impulso: reavalie com `/reavaliar`."
)
GUIA_HELPER = (
    "**O que o Helper pode**\n"
    "• Buscar a ficha de um jogador (botão do painel).\n"
    "• Orientar e explicar as regras.\n"
    "• **Escalar** o caso para a staff pelo botão do painel (com o nick e o que aconteceu).\n\n"
    "**O que o Helper não faz**\n"
    "• Não aplica exílio, suspensão nem banimento.\n"
    "• Não mexe em incidentes nem em histórico de blocos (têm coordenadas).\n\n"
    "**Ao escalar**: diga o nick, o que viu, quando e anexe a prova (print ou vídeo) no canal depois."
)


# ---------------------------------------------------------------- conferências de permissão
async def _exigir_nivel(bot: "Kiza", interaction: discord.Interaction, nivel: int) -> bool:
    if isinstance(interaction.user, discord.Member) and await nivel_do_membro(bot, interaction.user) >= nivel:
        return True
    await responder(interaction, f"⛔ Esta ação exige o nível {config.NOMES_NIVEL.get(nivel, nivel)}.")
    return False


async def _exigir_permissao(bot: "Kiza", interaction: discord.Interaction, permissao: str) -> bool:
    if isinstance(interaction.user, discord.Member) and await tem_permissao(bot, interaction.user, permissao):
        return True
    await responder(interaction, f"⛔ Você não tem a permissão `{permissao}`.")
    return False


async def _abrir_acao(bot: "Kiza", interaction: discord.Interaction, chave: str) -> None:
    _, permissao, _, _ = ACOES[chave]
    if await _exigir_permissao(bot, interaction, permissao):
        await interaction.response.send_modal(AcaoModal(bot, chave))  # o modal confere a permissão de novo ao enviar


class FichaModal(discord.ui.Modal, title="Buscar jogador"):
    termo = discord.ui.TextInput(label="Nick do Minecraft ou ID do Discord", min_length=2, max_length=40)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if not await _exigir_permissao(self.bot, interaction, "player.view"):
            return
        e = await ficha_do_jogador(self.bot, interaction.guild_id or 0, str(self.termo.value))
        await interaction.response.send_message(embed=e, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


class AbrirCorteModal(discord.ui.Modal, title="Abrir corte"):
    nick = discord.ui.TextInput(label="Nick do jogador (Minecraft)", min_length=2, max_length=40)
    infracao = discord.ui.TextInput(label="Infração", placeholder="xray, dupe, cheat, conduta, abuso ou outra", min_length=3, max_length=10, default="conduta")
    resumo = discord.ui.TextInput(label="O que aconteceu", style=discord.TextStyle.paragraph, min_length=5, max_length=800)
    incidente = discord.ui.TextInput(label="Nº do incidente ligado (opcional)", required=False, max_length=8)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        cog = self.bot.get_cog("Corte")
        if cog is None or interaction.guild is None or not isinstance(interaction.user, discord.Member):
            await responder(interaction, "⚠️ O módulo de cortes está desligado.")
            return
        if not await _exigir_nivel(self.bot, interaction, config.NIVEL_STAFF):
            return
        inc = str(self.incidente.value).strip()
        await interaction.response.defer(ephemeral=True)
        _, msg = await cog.abrir_corte(interaction.guild, interaction.user, str(self.nick.value), str(self.infracao.value), str(self.resumo.value), int(inc) if inc.isdigit() else 0)  # type: ignore[attr-defined]
        await interaction.followup.send(msg, ephemeral=True)


class EscalarModal(discord.ui.Modal, title="Escalar caso para a staff"):
    nick = discord.ui.TextInput(label="Nick do jogador", min_length=2, max_length=40)
    resumo = discord.ui.TextInput(label="O que aconteceu (e quando)", style=discord.TextStyle.paragraph, min_length=10, max_length=800)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None or not await _exigir_nivel(self.bot, interaction, config.NIVEL_HELPER):
            return
        canal_id = await self.bot.banco.get_config_int(guild.id, "canal_equipe_fila_denuncias")
        canal = guild.get_channel(canal_id) if canal_id else None
        if not isinstance(canal, discord.TextChannel):
            await responder(interaction, "⚠️ A fila da staff ainda não existe. Peça a um Admin para rodar `/setup-equipe`.")
            return
        e = embed("📨 Caso escalado", None, config.COR_AVISO)
        e.add_field(name="Jogador", value=discord.utils.escape_markdown(str(self.nick.value).strip()))
        e.add_field(name="Escalado por", value=interaction.user.mention)
        e.add_field(name="Relato", value=truncar(str(self.resumo.value).strip(), 1000), inline=False)
        e.timestamp = discord.utils.utcnow()
        try:
            await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            await responder(interaction, "⚠️ Não consegui enviar para a fila da staff.")
            return
        await responder(interaction, "✅ Caso enviado para a staff.")


# ---------------------------------------------------------------- views persistentes
class _PainelBase(discord.ui.View):
    def __init__(self, bot: "Kiza") -> None:
        super().__init__(timeout=None)
        self.bot = bot

    async def _buscar(self, interaction: discord.Interaction) -> None:
        if await _exigir_permissao(self.bot, interaction, "player.view"):
            await interaction.response.send_modal(FichaModal(self.bot))

    async def _corte(self, interaction: discord.Interaction) -> None:
        if await _exigir_nivel(self.bot, interaction, config.NIVEL_STAFF):
            await interaction.response.send_modal(AbrirCorteModal(self.bot))

    async def _banidos(self, interaction: discord.Interaction) -> None:
        if not await _exigir_permissao(self.bot, interaction, "player.view"):
            return
        linhas = await self.bot.banco.ban_ativos(interaction.guild_id or 0, 15)
        texto = "\n".join(
            f"**{discord.utils.escape_markdown(r['mc_nome'] or '(sem nick)')}** · {f'<@{r['user_id']}>' if r['user_id'] else 'sem Discord'} · <t:{r['criado_em']}:d> · {truncar(r['motivo'], 70)}"
            for r in linhas
        )
        await interaction.response.send_message(embed=embed("⛔ Banidos", texto or "Ninguém.", config.COR_AVISO), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    async def _incidentes(self, interaction: discord.Interaction) -> None:
        if not await _exigir_nivel(self.bot, interaction, config.NIVEL_STAFF):
            return
        linhas = await self.bot.banco.inc_listar(interaction.guild_id or 0, estados=["pendente", "em_analise"], limite=10)
        texto = "\n".join(f"**#{r['id']}** · {r['categoria']} · estado `{r['estado']}` · alvo {discord.utils.escape_markdown(str(r['alvo_nome'] or '—'))}" for r in linhas)
        await interaction.response.send_message(embed=embed("🚨 Incidentes abertos", texto or "Nenhum aberto.", config.COR_AVISO), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


class PainelAdminView(_PainelBase):
    @discord.ui.button(label="Exilar", emoji="🚫", style=discord.ButtonStyle.secondary, custom_id="equipe:admin:exilar", row=0)
    async def exilar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "exilar")

    @discord.ui.button(label="Suspender", emoji="⏸️", style=discord.ButtonStyle.secondary, custom_id="equipe:admin:suspender", row=0)
    async def suspender(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "suspender")

    @discord.ui.button(label="Banir", emoji="🔨", style=discord.ButtonStyle.danger, custom_id="equipe:admin:banir", row=0)
    async def banir(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "banir")

    @discord.ui.button(label="Liberar", emoji="♻️", style=discord.ButtonStyle.success, custom_id="equipe:admin:liberar", row=0)
    async def liberar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "liberar")

    @discord.ui.button(label="Buscar jogador", emoji="🔎", style=discord.ButtonStyle.primary, custom_id="equipe:admin:buscar", row=1)
    async def buscar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._buscar(interaction)

    @discord.ui.button(label="Banidos", emoji="⛔", style=discord.ButtonStyle.secondary, custom_id="equipe:admin:banidos", row=1)
    async def banidos(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._banidos(interaction)

    @discord.ui.button(label="Incidentes", emoji="🚨", style=discord.ButtonStyle.secondary, custom_id="equipe:admin:incidentes", row=1)
    async def incidentes(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._incidentes(interaction)

    @discord.ui.button(label="Abrir corte", emoji="⚖️", style=discord.ButtonStyle.success, custom_id="equipe:admin:corte", row=2)
    async def corte(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._corte(interaction)

    @discord.ui.button(label="Auditoria", emoji="📜", style=discord.ButtonStyle.secondary, custom_id="equipe:admin:auditoria", row=1)
    async def auditoria(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if not await _exigir_permissao(self.bot, interaction, "logs.view"):
            return
        linhas = await self.bot.banco.auditoria_listar(interaction.guild_id or 0, limite=8)
        await interaction.response.send_message(embed=embed_auditoria(linhas), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


class PainelStaffView(_PainelBase):
    @discord.ui.button(label="Exilar", emoji="🚫", style=discord.ButtonStyle.secondary, custom_id="equipe:staff:exilar", row=0)
    async def exilar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "exilar")

    @discord.ui.button(label="Suspender", emoji="⏸️", style=discord.ButtonStyle.secondary, custom_id="equipe:staff:suspender", row=0)
    async def suspender(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await _abrir_acao(self.bot, interaction, "suspender")

    @discord.ui.button(label="Buscar jogador", emoji="🔎", style=discord.ButtonStyle.primary, custom_id="equipe:staff:buscar", row=1)
    async def buscar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._buscar(interaction)

    @discord.ui.button(label="Banidos", emoji="⛔", style=discord.ButtonStyle.secondary, custom_id="equipe:staff:banidos", row=1)
    async def banidos(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._banidos(interaction)

    @discord.ui.button(label="Incidentes", emoji="🚨", style=discord.ButtonStyle.secondary, custom_id="equipe:staff:incidentes", row=1)
    async def incidentes(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._incidentes(interaction)

    @discord.ui.button(label="Abrir corte", emoji="⚖️", style=discord.ButtonStyle.success, custom_id="equipe:staff:corte", row=2)
    async def corte(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._corte(interaction)

    @discord.ui.button(label="Guia de casos", emoji="📖", style=discord.ButtonStyle.secondary, custom_id="equipe:staff:guia", row=1)
    async def guia(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if await _exigir_nivel(self.bot, interaction, config.NIVEL_STAFF):
            await interaction.response.send_message(embed=embed("📖 Guia de casos", GUIA_STAFF), ephemeral=True)


class PainelHelperView(_PainelBase):
    @discord.ui.button(label="Buscar jogador", emoji="🔎", style=discord.ButtonStyle.primary, custom_id="equipe:helper:buscar")
    async def buscar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._buscar(interaction)

    @discord.ui.button(label="Escalar caso", emoji="📨", style=discord.ButtonStyle.danger, custom_id="equipe:helper:escalar")
    async def escalar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if await _exigir_nivel(self.bot, interaction, config.NIVEL_HELPER):
            await interaction.response.send_modal(EscalarModal(self.bot))

    @discord.ui.button(label="O que posso fazer", emoji="📖", style=discord.ButtonStyle.secondary, custom_id="equipe:helper:guia")
    async def guia(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if await _exigir_nivel(self.bot, interaction, config.NIVEL_HELPER):
            await interaction.response.send_message(embed=embed("📖 Guia do Helper", GUIA_HELPER), ephemeral=True)


# ---------------------------------------------------------------- cog
class PainelEquipe(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelAdminView(self.bot), PainelStaffView(self.bot), PainelHelperView(self.bot)]

    # ------------------------------------------------------------ criação (só o que falta)
    async def _overwrites(self, guild: discord.Guild, cat: CategoriaEquipe, canal: Optional[CanalEquipe]) -> dict:
        """Permissões: ninguém vê; os cargos do nível veem (só o bot escreve nos painéis); o bot sempre vê e escreve."""
        banco = self.bot.banco
        ow: dict = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
        if guild.me is not None:
            ow[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True, manage_channels=True, manage_messages=True)
        if canal is not None and canal.so_dono:
            dono = guild.owner or (guild.get_member(guild.owner_id) if guild.owner_id else None)
            if dono is not None:
                ow[dono] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, manage_messages=True, attach_files=True, embed_links=True)
            return ow
        header_staff, header_helper = await ids_header(self.bot, guild.id)
        por_nivel = await banco.cargos_por_nivel(guild.id)
        for rid in cargos_que_veem(cat.nivel, por_nivel, header_staff, header_helper):
            cargo = guild.get_role(rid)
            if cargo is None:
                continue
            escreve = canal is not None and canal.escrita_livre
            ow[cargo] = discord.PermissionOverwrite(view_channel=True, read_message_history=True, send_messages=escreve, attach_files=escreve, embed_links=escreve)
        return ow

    async def _garantir(self, guild: discord.Guild) -> tuple[list[str], list[str]]:
        """Cria categorias e canais que faltam. Devolve (criados, avisos). Nunca apaga nem sobrescreve o que existe."""
        banco = self.bot.banco
        criados: list[str] = []
        avisos: list[str] = []
        for cat in CATEGORIAS:
            cat_id = await banco.get_config_int(guild.id, f"categoria_equipe_{cat.chave}")
            categoria = guild.get_channel(cat_id) if cat_id else None
            if not isinstance(categoria, discord.CategoryChannel):
                categoria = await guild.create_category(cat.nome, overwrites=await self._overwrites(guild, cat, None), reason="Setup da equipe")
                await banco.set_config(guild.id, f"categoria_equipe_{cat.chave}", str(categoria.id))
                criados.append(f"categoria {cat.nome}")
            if cat.gerencia_canais:
                # quem vê a categoria pode criar canais novos nela (ex.: cortes); o resto das permissões é herdado
                header_staff, header_helper = await ids_header(self.bot, guild.id)
                for rid in cargos_que_veem(cat.nivel, await banco.cargos_por_nivel(guild.id), header_staff, header_helper):
                    cargo = guild.get_role(rid)
                    if cargo is not None and not categoria.overwrites_for(cargo).manage_channels:
                        atual = categoria.overwrites_for(cargo)
                        atual.update(manage_channels=True)
                        try:
                            await categoria.set_permissions(cargo, overwrite=atual, reason="Setup da equipe: pode criar canais na categoria")
                        except discord.HTTPException:
                            avisos.append(f"não consegui dar 'gerenciar canais' a {cargo.name}")
            for canal in cat.canais:
                canal_id = await banco.get_config_int(guild.id, chave_config(canal))
                existente = guild.get_channel(canal_id) if canal_id else None
                if isinstance(existente, discord.TextChannel):
                    continue
                novo = await guild.create_text_channel(canal.nome, category=categoria, topic=canal.descricao, overwrites=await self._overwrites(guild, cat, canal), reason="Setup da equipe")
                await banco.set_config(guild.id, chave_config(canal), str(novo.id))
                criados.append(f"#{novo.name}")
        return criados, avisos

    async def _canal(self, guild: discord.Guild, chave: str) -> Optional[discord.TextChannel]:
        cid = await self.bot.banco.get_config_int(guild.id, f"canal_equipe_{chave}")
        canal = guild.get_channel(cid) if cid else None
        return canal if isinstance(canal, discord.TextChannel) else None

    async def publicar_paineis(self, guild: discord.Guild) -> list[str]:
        """Publica ou edita (sem duplicar) os painéis e guias. Devolve o que foi publicado."""
        feitos: list[str] = []
        itens = [
            ("painel_admin", "equipe_painel_admin", embed("🛡️ Painel da Administração", "Toda ação pede **motivo** e fica na auditoria. A permissão é conferida a cada clique.\n\n🚫 Exilar · ⏸️ Suspender · 🔨 Banir · ♻️ Liberar\n🔎 Buscar jogador · ⛔ Banidos · 🚨 Incidentes · 📜 Auditoria\n⚖️ Abrir corte (julgamento com provas e defesa)", config.COR_PRINCIPAL), PainelAdminView(self.bot)),
            ("painel_staff", "equipe_painel_staff", embed("🛠️ Painel da Staff", "Suspeita não é prova. Use **Suspender** (até 7 dias) enquanto investiga.\n\n🚫 Exilar · ⏸️ Suspender\n🔎 Buscar jogador · ⛔ Banidos · 🚨 Incidentes · 📖 Guia de casos\n⚖️ Abrir corte (julgamento com provas e defesa)", config.COR_PRINCIPAL), PainelStaffView(self.bot)),
            ("painel_helper", "equipe_painel_helper", embed("🌿 Painel dos Helpers", "Você orienta e escala: quem pune é a staff.\n\n🔎 Buscar jogador · 📨 Escalar caso · 📖 O que posso fazer", config.COR_OK), PainelHelperView(self.bot)),
            ("guia_staff", "equipe_guia_staff", embed("📖 Guia da Staff", GUIA_STAFF, config.COR_INFO), None),
            ("guia_helper", "equipe_guia_helper", embed("📖 Guia dos Helpers", GUIA_HELPER, config.COR_INFO), None),
        ]
        for chave_canal, chave_msg, e, view in itens:
            canal = await self._canal(guild, chave_canal)
            if canal is None:
                continue
            try:
                await publicar_ou_editar(self.bot, guild, canal, chave_msg, embeds=[e], view=view)
                feitos.append(f"#{canal.name}")
            except discord.HTTPException:
                log.warning("Falha ao publicar %s", chave_msg, exc_info=True)
        return feitos

    @app_commands.command(name="setup-equipe", description="(Admin) Cria as categorias da equipe e o canal do dono e publica os painéis.")
    @app_commands.guild_only()
    @exigir_nivel(config.NIVEL_ADMIN)
    async def setup_equipe(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        try:
            criados, avisos = await self._garantir(guild)
        except discord.Forbidden:
            await interaction.followup.send("⛔ Faltam permissões ao bot (Gerenciar Canais e Gerenciar Cargos). Nada foi alterado além do que já foi criado.", ephemeral=True)
            return
        feitos = await self.publicar_paineis(guild)
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="setup_equipe",
            alvo_tipo="servidor", alvo_id=guild.id, alvo_nome=guild.name, antes="", depois=", ".join(criados) or "nada novo", motivo="Criação das categorias da equipe",
        )
        linhas = ["**Criado:** " + (", ".join(criados) if criados else "nada (já existia tudo)"), "**Painéis publicados/atualizados:** " + (", ".join(feitos) or "nenhum")]
        linhas += [f"⚠️ {a}" for a in avisos]
        linhas.append("\n_O dono do servidor e quem tem a permissão Administrador do Discord enxergam todos os canais; o Discord não permite esconder canal deles._")
        await interaction.followup.send("\n".join(linhas), ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PainelEquipe(bot))
