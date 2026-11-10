"""Central da Administração (`/central-adm`, só Admin): painel único e privado com os números do servidor, a lista de banidos,
a auditoria administrativa (paginada) e a ficha de um jogador. Só LEITURA: nada aqui pune ninguém; punir continua nos comandos de moderação
(que gravam na auditoria). A autorização é conferida a cada clique, não só ao abrir (cargo tirado no meio vale na hora).
Cada atualização faz poucas consultas curtas, uma depois da outra: o painel não pesa o banco.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.helpers import embed, formatar_duracao, parse_duracao, responder, truncar
from utils.permissoes import exigir_permissao, tem_permissao
from utils.views import DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.central_adm")
POR_PAGINA = 8
ICONE_RESULTADO = {"ok": "✅", "falha": "⚠️", "negado": "⛔"}


async def numeros(bot: "Kiza", gid: int) -> dict[str, int]:
    """Contagens do painel (consultas leves, em sequência)."""
    b = bot.banco

    async def n(sql: str, *p: Any) -> int:
        linha = await b._um(sql, p)
        return int(linha["n"]) if linha is not None else 0

    return {
        "vinculados": await n("SELECT COUNT(*) AS n FROM mc_vinculos WHERE guild_id = ?", gid),
        "banidos": await n("SELECT COUNT(*) AS n FROM banimentos WHERE guild_id = ? AND ativo = 1", gid),
        "denuncias": await n("SELECT COUNT(*) AS n FROM incidentes WHERE guild_id = ? AND estado IN ('pendente', 'em_analise')", gid),
        "tickets": await n("SELECT COUNT(*) AS n FROM tickets WHERE guild_id = ? AND status = 'aberto'", gid),
        "cla_canais": await n("SELECT COUNT(*) AS n FROM cla_discord WHERE guild_id = ? AND estado = 'ativo'", gid),
        "auditoria_24h": await n("SELECT COUNT(*) AS n FROM auditoria WHERE guild_id = ? AND ts > strftime('%s','now') - 86400", gid),
    }


def linha_auditoria(r: Any) -> str:
    ator = r["ator_nome"] or r["ator_id"] or r["ator_tipo"]
    alvo = f" → {r['alvo_nome'] or r['alvo_id']}" if (r["alvo_nome"] or r["alvo_id"]) else ""
    mudanca = f"\n　{truncar(r['antes'], 60)} ➜ {truncar(r['depois'], 80)}" if (r["antes"] or r["depois"]) else ""
    motivo = f"\n　_{truncar(r['motivo'], 100)}_" if r["motivo"] else ""
    return f"{ICONE_RESULTADO.get(r['resultado'], '•')} <t:{r['ts']}:R> **{r['acao']}** · {ator}{alvo}{mudanca}{motivo}"


def embed_auditoria(linhas: list[Any], titulo: str = "📜 Auditoria administrativa") -> discord.Embed:
    texto = "\n".join(linha_auditoria(r) for r in linhas) or "Nada registrado."
    return embed(titulo, truncar(texto, 3900), config.COR_INFO)


async def ficha_do_jogador(bot: "Kiza", gid: int, termo: str) -> discord.Embed:
    """Ficha de um jogador (conta ligada, banimento, casos e auditoria recente). Usada pela Central e pelos painéis da equipe."""
    t = termo.strip()
    b = bot.banco
    v = await b.mc_vinculo_de_usuario(gid, int(t)) if t.isdigit() else await b.mc_vinculo_por_nome(gid, t)
    uid = int(v["user_id"]) if v is not None else (int(t) if t.isdigit() else 0)
    ban = await b.ban_ativo_de(gid, user_id=uid, mc_id=str(v["mc_id"]) if v is not None else "", nome="" if t.isdigit() else t)
    casos = await b._todos("SELECT numero, tipo, motivo, ativo, criado_em FROM casos WHERE guild_id = ? AND alvo_id = ? ORDER BY numero DESC LIMIT 6", (gid, uid)) if uid else []
    e = embed(f"🔎 {t}", None, config.COR_INFO)
    e.add_field(name="Conta ligada", value=(f"<@{v['user_id']}> · `{v['mc_nome']}`" if v is not None else "Nenhuma (só pelo nick)"), inline=False)
    e.add_field(
        name="Banimento",
        value=(f"⛔ **Banido** ({ban['origem']}): {truncar(ban['motivo'], 120)}" + (f" · caso #{ban['caso_numero']}" if ban["caso_numero"] else "")) if ban is not None else "Sem banimento ativo.",
        inline=False,
    )
    e.add_field(name="Casos", value="\n".join(f"#{c['numero']} **{c['tipo']}**{'' if c['ativo'] else ' (inativo)'} · <t:{c['criado_em']}:d> · {truncar(c['motivo'], 60)}" for c in casos) or "Nenhum.", inline=False)
    hist = await b.auditoria_listar(gid, alvo_id=str(uid) if uid else "", limite=5) if uid else []
    if hist:
        e.add_field(name="Auditoria recente", value=truncar("\n".join(linha_auditoria(r) for r in hist), 1000), inline=False)
    return e


class BuscaModal(discord.ui.Modal, title="Buscar jogador"):
    termo = discord.ui.TextInput(label="Nick do Minecraft ou ID do Discord", min_length=2, max_length=40)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if not await _e_admin(self.bot, interaction):
            return
        e = await ficha_do_jogador(self.bot, interaction.guild_id or 0, str(self.termo.value))
        await interaction.response.send_message(embed=e, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


async def _e_admin(bot: "Kiza", interaction: discord.Interaction) -> bool:
    if isinstance(interaction.user, discord.Member) and await tem_permissao(bot, interaction.user, "logs.view"):
        return True
    await responder(interaction, "⛔ Você não tem a permissão `logs.view` para usar a Central da Administração.")
    return False


ACOES = {
    "exilar": ("Exilar do Minecraft", "punishment.exile", True, "Exílio temporário só do Minecraft (no Discord a pessoa ganha o cargo Exilado)."),
    "suspender": ("Suspensão preventiva", "punishment.suspend", True, "Restrição de até 7 dias enquanto o caso é analisado. Não é declaração de culpa."),
    "banir": ("Banir (Minecraft + Discord ligado)", "punishment.ban", False, "Banimento permanente. Com prova anexada ao caso, a pessoa perde o Kitsune."),
    "liberar": ("Liberar (desexilar ou desbanir)", "punishment.revoke", False, "Encerra exílio, suspensão ou banimento do Minecraft e do Discord ligado."),
}


class AcaoModal(discord.ui.Modal):
    """Mesmas ações dos comandos /exilar, /suspender, /ban-minecraft e /unban, pelo painel. A permissão é conferida de novo ao enviar."""

    def __init__(self, bot: "Kiza", chave: str) -> None:
        titulo, _, com_duracao, _ = ACOES[chave]
        super().__init__(title=titulo[:45])
        self.bot, self.chave, self.com_duracao = bot, chave, com_duracao
        self.nick = discord.ui.TextInput(label="Nick no Minecraft", min_length=2, max_length=40)
        self.add_item(self.nick)
        if com_duracao:
            self.duracao = discord.ui.TextInput(label="Duração (3d, 12h; suspensão: até 7d)", default="3d", max_length=12, required=chave == "suspender")
            self.add_item(self.duracao)
        self.motivo = discord.ui.TextInput(label="Motivo (fica registrado)", style=discord.TextStyle.paragraph, min_length=5 if chave != "suspender" else 10, max_length=500)
        self.add_item(self.motivo)
        if chave == "banir":
            self.prova = discord.ui.TextInput(label="Prova (link ou descrição; opcional)", required=False, max_length=500)
            self.add_item(self.prova)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        from cogs.moderacao import ban_pelo_jogo, desbanir_unificado, texto_do_ban_do_jogo

        guild = interaction.guild
        _, permissao, _, _ = ACOES[self.chave]
        if guild is None or not isinstance(interaction.user, discord.Member) or not await tem_permissao(self.bot, interaction.user, permissao):
            await responder(interaction, f"⛔ Você não tem a permissão `{permissao}`.")
            return
        nick, motivo = str(self.nick).strip(), str(self.motivo).strip()
        seg = 0
        if self.com_duracao and str(self.duracao).strip():
            seg = parse_duracao(str(self.duracao)) or 0
            if not seg or seg > (7 if self.chave == "suspender" else 365) * 86400:
                await responder(interaction, "⚠️ Duração inválida para esta medida.")
                return
        if self.chave == "suspender" and not seg:
            await responder(interaction, "⚠️ A suspensão preventiva exige prazo (até 7 dias).")
            return
        await interaction.response.defer(ephemeral=True)
        por = str(interaction.user)
        if self.chave == "liberar":
            r = await desbanir_unificado(self.bot, guild, nick=nick, por=por, por_id=interaction.user.id, motivo=motivo, origem="discord")
            texto = "✅ Medida encerrada nos dois lados." if r["estado"] == "desbanido" else "Nenhuma medida ativa para esse nick."
        elif self.chave == "banir":
            r = await ban_pelo_jogo(self.bot, guild, nick=nick, motivo=motivo, prova=str(self.prova).strip(), por_nome=por, origem="discord")
            texto = texto_do_ban_do_jogo(r)
        else:
            r = await ban_pelo_jogo(self.bot, guild, nick=nick, motivo=motivo, por_nome=por, origem="discord", tipo="exilio", duracao_s=seg, preventiva=self.chave == "suspender")
            texto = texto_do_ban_do_jogo(r)
        await interaction.followup.send(texto, ephemeral=True)


class PainelView(DonoView):
    def __init__(self, bot: "Kiza", dono_id: int) -> None:
        super().__init__(dono_id, timeout=900)
        self.bot = bot
        self.antes_de = 0

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await super().interaction_check(interaction) and await _e_admin(self.bot, interaction)

    async def painel(self, gid: int) -> discord.Embed:
        n = await numeros(self.bot, gid)
        e = embed("🦊 Central da Administração", "Privado. As ações (exilar, suspender, banir, liberar) exigem a permissão de cada uma e ficam todas na auditoria.", config.COR_PRINCIPAL)
        e.add_field(name="👥 Contas ligadas", value=str(n["vinculados"]))
        e.add_field(name="⛔ Banidos agora", value=str(n["banidos"]))
        e.add_field(name="🚨 Denúncias abertas", value=str(n["denuncias"]))
        e.add_field(name="🎫 Tíquetes abertos", value=str(n["tickets"]))
        e.add_field(name="🏰 Clãs com canal", value=str(n["cla_canais"]))
        e.add_field(name="📜 Auditoria (24h)", value=str(n["auditoria_24h"]))
        ultimos = await self.bot.banco.auditoria_listar(gid, limite=4)
        e.add_field(name="Últimos acontecimentos", value=truncar("\n".join(linha_auditoria(r) for r in ultimos) or "Nada ainda.", 1000), inline=False)
        ponte = self.bot.get_cog("Ponte")
        tps = getattr(ponte, "tps", None) if ponte is not None else None
        servidor = f" · TPS {tps['atual']} (média {tps['media']}, pior {tps['pior']})" if tps else ""
        e.set_footer(text="Ponte com o jogo: " + ("ativa" if ponte is not None else "desligada") + servidor)
        return e

    @discord.ui.button(label="Atualizar", emoji="🔄", style=discord.ButtonStyle.secondary)
    async def atualizar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.edit_message(embed=await self.painel(interaction.guild_id or 0), view=self)

    @discord.ui.button(label="Banidos", emoji="⛔", style=discord.ButtonStyle.secondary)
    async def banidos(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        linhas = await self.bot.banco.ban_ativos(interaction.guild_id or 0, 15)
        texto = "\n".join(f"**{discord.utils.escape_markdown(r['mc_nome'] or '(sem nick)')}** · {f'<@{r['user_id']}>' if r['user_id'] else 'sem Discord'} · <t:{r['criado_em']}:d> · {truncar(r['motivo'], 70)}" for r in linhas)
        await interaction.response.send_message(embed=embed("⛔ Banidos", texto or "Ninguém.", config.COR_AVISO), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @discord.ui.button(label="Auditoria", emoji="📜", style=discord.ButtonStyle.secondary)
    async def auditoria(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        self.antes_de = 0
        linhas = await self.bot.banco.auditoria_listar(interaction.guild_id or 0, limite=POR_PAGINA)
        if linhas:
            self.antes_de = int(linhas[-1]["id"])
        await interaction.response.send_message(embed=embed_auditoria(linhas), ephemeral=True, view=AuditoriaView(self.bot, interaction.user.id, self.antes_de))

    @discord.ui.button(label="Exilar", emoji="🚫", style=discord.ButtonStyle.secondary, row=1)
    async def b_exilar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._abrir(interaction, "exilar")

    @discord.ui.button(label="Suspender", emoji="⏸️", style=discord.ButtonStyle.secondary, row=1)
    async def b_suspender(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._abrir(interaction, "suspender")

    @discord.ui.button(label="Banir", emoji="🔨", style=discord.ButtonStyle.danger, row=1)
    async def b_banir(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._abrir(interaction, "banir")

    @discord.ui.button(label="Liberar", emoji="♻️", style=discord.ButtonStyle.success, row=1)
    async def b_liberar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._abrir(interaction, "liberar")

    async def _abrir(self, interaction: discord.Interaction, chave: str) -> None:
        _, permissao, _, _ = ACOES[chave]
        if isinstance(interaction.user, discord.Member) and await tem_permissao(self.bot, interaction.user, permissao):
            await interaction.response.send_modal(AcaoModal(self.bot, chave))
        else:
            await responder(interaction, f"⛔ Você não tem a permissão `{permissao}` para esta ação.")

    @discord.ui.button(label="Buscar jogador", emoji="🔎", style=discord.ButtonStyle.primary)
    async def buscar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await interaction.response.send_modal(BuscaModal(self.bot))


class AuditoriaView(DonoView):
    def __init__(self, bot: "Kiza", dono_id: int, antes_de: int) -> None:
        super().__init__(dono_id, timeout=600)
        self.bot, self.antes_de = bot, antes_de

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await super().interaction_check(interaction) and await _e_admin(self.bot, interaction)

    @discord.ui.button(label="Mais antigos", emoji="⬇️", style=discord.ButtonStyle.secondary)
    async def mais(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        linhas = await self.bot.banco.auditoria_listar(interaction.guild_id or 0, antes_de=self.antes_de, limite=POR_PAGINA)
        if not linhas:
            await interaction.response.edit_message(embed=embed_auditoria([], "📜 Fim do histórico"), view=None)
            return
        self.antes_de = int(linhas[-1]["id"])
        await interaction.response.edit_message(embed=embed_auditoria(linhas), view=self)


class CentralAdm(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @app_commands.command(name="central-adm", description="(Admin) Central da Administração: números, banidos, auditoria e busca de jogador.")
    @app_commands.guild_only()
    @exigir_permissao("logs.view")
    async def central(self, interaction: discord.Interaction) -> None:
        view = PainelView(self.bot, interaction.user.id)
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(embed=await view.painel(interaction.guild_id or 0), view=view, ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(CentralAdm(bot))
