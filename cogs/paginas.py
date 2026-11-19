"""Páginas personalizadas (parceiro e Kitsune): comandos da EQUIPE para moderar. O editor e a página pública ficam no site (site_api/paginas.py).

Quem tem `partnerships.manage` aprova as páginas de parceiro, derruba qualquer página que quebre as regras, restaura e vê as denúncias.
Páginas de Kitsune publicam na hora; a moderação delas é a posteriori (denúncia + derrubar).
"""
from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils import badges as B
from utils.helpers import embed, responder, truncar
from utils.permissoes import exigir_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.paginas")
PERMISSAO = "partnerships.manage"


def _dados(linha: Any) -> dict[str, Any]:
    try:
        v = json.loads(linha["dados"] or "{}")
    except (TypeError, ValueError):
        return {}
    return v if isinstance(v, dict) else {}


class PaginasEquipe(commands.Cog):
    pagina = app_commands.Group(name="pagina", description="(Equipe) Páginas personalizadas de parceiros e Kitsunes.", guild_only=True)

    selo = app_commands.Group(name="selo", description="(Equipe) Selos oficiais das páginas pessoais.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    @selo.command(name="conceder", description="Dá um selo oficial (evento, campeão, fundação…) a uma pessoa. Ele aparece na página dela.")
    @app_commands.describe(pessoa="Quem recebe", selo="Qual selo", motivo="Por quê (fica no registro)")
    @app_commands.choices(selo=[app_commands.Choice(name=f"{B.CATALOGO[k][1]} {B.CATALOGO[k][0]}", value=k) for k in B.CONCEDIVEIS])
    @exigir_permissao(PERMISSAO)
    async def selo_conceder(self, interaction: discord.Interaction, pessoa: discord.Member, selo: app_commands.Choice[str], motivo: app_commands.Range[str, 3, 120]) -> None:
        if selo.value not in B.CONCEDIVEIS:
            await responder(interaction, "🦊 Esse selo é automático (vem do cargo ou do tempo de casa).")
            return
        novo = await self.bot.banco.badge_conceder(pessoa.id, selo.value, motivo, interaction.user.id)
        if not novo:
            await responder(interaction, f"🦊 {pessoa.mention} já tem esse selo.")
            return
        await self._log("🏅 Selo concedido", f"**{selo.name}** para <@{pessoa.id}> por <@{interaction.user.id}>: {truncar(motivo, 120)}")
        await responder(interaction, f"🦊 {pessoa.mention} ganhou **{selo.name}**. Aparece na página dela (se ela tiver uma).")

    @selo.command(name="remover", description="Tira um selo oficial concedido antes.")
    @app_commands.describe(pessoa="De quem", selo="Qual selo")
    @app_commands.choices(selo=[app_commands.Choice(name=f"{B.CATALOGO[k][1]} {B.CATALOGO[k][0]}", value=k) for k in B.CONCEDIVEIS])
    @exigir_permissao(PERMISSAO)
    async def selo_remover(self, interaction: discord.Interaction, pessoa: discord.Member, selo: app_commands.Choice[str]) -> None:
        ok = await self.bot.banco.badge_remover(pessoa.id, selo.value)
        if ok:
            await self._log("🏅 Selo removido", f"**{selo.name}** de <@{pessoa.id}> por <@{interaction.user.id}>")
        await responder(interaction, f"🦊 Selo **{selo.name}** removido de {pessoa.mention}." if ok else "🦊 Essa pessoa não tem esse selo.")

    @selo.command(name="ver", description="Mostra os selos concedidos pela equipe a uma pessoa.")
    @app_commands.describe(pessoa="Quem")
    @exigir_permissao(PERMISSAO)
    async def selo_ver(self, interaction: discord.Interaction, pessoa: discord.Member) -> None:
        lista = await self.bot.banco.badges_da_pessoa(pessoa.id)
        texto = ", ".join(f"{B.CATALOGO[b][1]} {B.CATALOGO[b][0]}" for b in lista if b in B.CATALOGO) or "nenhum"
        await responder(interaction, f"🦊 Selos concedidos a {pessoa.mention}: {texto}. (Cargo, tempo de casa e medalhas são automáticos; medalhas novas ficam em /setup.)")

    def _api(self) -> Optional[Any]:
        ponte = self.bot.get_cog("Ponte")  # é a ponte que abre a porta HTTP e guarda o painel do site
        painel = getattr(ponte, "painel", None) or getattr(self.bot, "painel", None)
        return getattr(painel, "paginas", None)

    async def _log(self, titulo: str, desc: str) -> None:
        cog = self.bot.get_cog("Parcerias")
        if cog is not None:
            await cog._log(titulo, desc)

    @staticmethod
    def _resumo(linha: Any) -> discord.Embed:
        d = _dados(linha)
        alvo = d.get("rascunho") if linha["status"] in ("pendente", "rascunho") else d.get("publicado") or d.get("rascunho") or {}
        e = embed(f"Página {linha['slug']}", None, config.COR_INFO)
        e.add_field(name="Tipo", value=linha["tipo"], inline=True)
        e.add_field(name="Status", value=linha["status"], inline=True)
        e.add_field(name="Dono", value=f"<@{linha['user_id']}>", inline=True)
        e.add_field(name="Título", value=truncar(alvo.get("titulo") or "—", 100), inline=False)
        e.add_field(name="Bio", value=truncar(alvo.get("bio") or "—", 300), inline=False)
        links = [i["url"] for b in alvo.get("blocos", []) if b.get("tipo") == "links" for i in b.get("itens", [])]
        e.add_field(name="Links", value=truncar("\n".join(links) or "—", 700), inline=False)
        textos = [b.get("texto", "") for b in alvo.get("blocos", []) if b.get("tipo") in ("texto", "citacao")]
        if textos:
            e.add_field(name="Textos", value=truncar("\n---\n".join(textos), 900), inline=False)
        if linha["motivo"]:
            e.add_field(name="Motivo", value=truncar(linha["motivo"], 200), inline=False)
        return e

    @app_commands.command(name="minhapagina", description="O link para montar a sua página pessoal na Vulpus (Kitsunes e equipe) e o da sua página no ar.")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 10.0)
    async def minhapagina(self, interaction: discord.Interaction) -> None:
        from utils.permissoes import eh_kitsune, nivel_do_membro

        membro = interaction.user
        site = (getattr(config, "MC_SITE_URL", "") or "").rstrip("/")
        pode = hasattr(membro, "roles") and (await eh_kitsune(self.bot, membro) or await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER)
        if not pode:
            await responder(interaction, "🦊 A página pessoal é um benefício do programa **Kitsune** (e da equipe). Quem tem parceria ativa monta a página do servidor pelo **Portal do parceiro**: " + site + "/parceiros/portal/")
            return
        linha = await self.bot.banco.pagina_da_pessoa("kitsune", membro.id, 0)
        texto = f"🦊 Monte a sua página aqui: {site}/pagina/editar/?tipo=kitsune\nLá você escolhe tema, fonte, cores, links e o cartão do Minecraft; salva sozinho e publica quando quiser."
        if linha is not None and linha["status"] == "publicada":
            texto += f"\n\nA sua página está no ar: {site}/p/?u={linha['slug']}"
        elif linha is not None and linha["status"] == "derrubada":
            texto += "\n\nA equipe tirou a sua página do ar. Se foi engano, fale com a equipe."
        elif linha is not None:
            texto += "\n\nVocê tem um rascunho salvo: é só continuar de onde parou."
        await responder(interaction, texto)

    @pagina.command(name="ver", description="Mostra o conteúdo de uma página (rascunho, pendente ou no ar).")
    @app_commands.describe(slug="O endereço da página (ex.: toca-do-lobo)")
    @exigir_permissao(PERMISSAO)
    async def ver(self, interaction: discord.Interaction, slug: str) -> None:
        linha = await self.bot.banco.pagina_obter(slug.strip().lower())
        if linha is None:
            await responder(interaction, "🦊 Não achei essa página.")
            return
        await interaction.response.send_message(embed=self._resumo(linha), ephemeral=True)

    @pagina.command(name="pendentes", description="Páginas de parceiro esperando aprovação.")
    @exigir_permissao(PERMISSAO)
    async def pendentes(self, interaction: discord.Interaction) -> None:
        linhas = await self.bot.banco.paginas_por_status("pendente")
        if not linhas:
            await responder(interaction, "🦊 Nenhuma página esperando aprovação.")
            return
        await responder(interaction, "🦊 Esperando aprovação:\n" + "\n".join(f"• `{r['slug']}` ({r['tipo']}) de <@{r['user_id']}>" for r in linhas))

    @pagina.command(name="aprovar", description="Aprova uma página pendente: o que a pessoa montou vai ao ar.")
    @app_commands.describe(slug="O endereço da página")
    @exigir_permissao(PERMISSAO)
    async def aprovar(self, interaction: discord.Interaction, slug: str) -> None:
        slug = slug.strip().lower()
        api = self._api()
        linha = await self.bot.banco.pagina_obter(slug)
        if linha is None or api is None:
            await responder(interaction, "🦊 Não achei essa página.")
            return
        if linha["status"] != "pendente":
            await responder(interaction, f"🦊 Essa página está como **{linha['status']}**, não pendente.")
            return
        await api.aplicar_rascunho(slug)
        if not await self.bot.banco.pagina_mudar_status(slug, ("pendente",), "publicada", publicar=True):
            await responder(interaction, "🦊 Alguém já decidiu essa página.")
            return
        await self._log("📄 Página aprovada", f"**{slug}** por <@{interaction.user.id}>")
        await responder(interaction, f"🦊 Página **{slug}** no ar.")

    @pagina.command(name="recusar", description="Recusa uma página pendente (a pessoa pode ajustar e enviar de novo).")
    @app_commands.describe(slug="O endereço da página", motivo="Por quê (aparece para a pessoa no editor)")
    @exigir_permissao(PERMISSAO)
    async def recusar(self, interaction: discord.Interaction, slug: str, motivo: app_commands.Range[str, 3, 200]) -> None:
        slug = slug.strip().lower()
        ok = await self.bot.banco.pagina_mudar_status(slug, ("pendente",), "rascunho", motivo)
        if not ok:
            await responder(interaction, "🦊 Não achei essa página pendente.")
            return
        await self._log("📄 Página recusada", f"**{slug}** por <@{interaction.user.id}>: {truncar(motivo, 120)}")
        await responder(interaction, f"🦊 Página **{slug}** devolvida para ajustes.")

    @pagina.command(name="derrubar", description="Tira uma página do ar (denúncia, regra quebrada). A pessoa não consegue republicar.")
    @app_commands.describe(slug="O endereço da página", motivo="Por quê")
    @exigir_permissao(PERMISSAO)
    async def derrubar(self, interaction: discord.Interaction, slug: str, motivo: app_commands.Range[str, 3, 200]) -> None:
        slug = slug.strip().lower()
        ok = await self.bot.banco.pagina_mudar_status(slug, ("publicada", "pendente", "rascunho"), "derrubada", motivo)
        if not ok:
            await responder(interaction, "🦊 Não achei essa página para derrubar.")
            return
        n = await self.bot.banco.denuncias_resolver(slug)
        await self._log("📄 Página derrubada", f"**{slug}** por <@{interaction.user.id}>: {truncar(motivo, 120)} ({n} denúncia(s) resolvidas)")
        await responder(interaction, f"🦊 Página **{slug}** fora do ar. {n} denúncia(s) marcadas como resolvidas.")

    @pagina.command(name="restaurar", description="Devolve ao ar uma página derrubada.")
    @app_commands.describe(slug="O endereço da página")
    @exigir_permissao(PERMISSAO)
    async def restaurar(self, interaction: discord.Interaction, slug: str) -> None:
        slug = slug.strip().lower()
        linha = await self.bot.banco.pagina_obter(slug)
        if linha is None or linha["status"] != "derrubada":
            await responder(interaction, "🦊 Essa página não está derrubada.")
            return
        publicada = _dados(linha).get("publicado") is not None
        await self.bot.banco.pagina_mudar_status(slug, ("derrubada",), "publicada" if publicada else "rascunho", "")
        await self._log("📄 Página restaurada", f"**{slug}** por <@{interaction.user.id}>")
        await responder(interaction, f"🦊 Página **{slug}** restaurada ({'no ar' if publicada else 'como rascunho'}).")

    @pagina.command(name="denuncias", description="Lista as denúncias abertas (de uma página ou de todas).")
    @app_commands.describe(slug="Opcional: só desta página")
    @exigir_permissao(PERMISSAO)
    async def denuncias(self, interaction: discord.Interaction, slug: Optional[str] = None) -> None:
        if slug:
            linhas = await self.bot.banco.denuncias_abertas(slug.strip().lower())
            if not linhas:
                await responder(interaction, "🦊 Sem denúncias abertas para essa página.")
                return
            await responder(interaction, "🦊 Denúncias:\n" + "\n".join(f"• <t:{r['criada_em']}:R>: {truncar(r['motivo'], 160)}" for r in linhas[:15]))
            return
        linhas = await self.bot.banco.denuncias_abertas()
        if not linhas:
            await responder(interaction, "🦊 Nenhuma denúncia aberta.")
            return
        await responder(interaction, "🦊 Páginas denunciadas:\n" + "\n".join(f"• `{r['slug']}`: {r['n']} denúncia(s), a última <t:{r['ultima']}:R>" for r in linhas[:20]))


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PaginasEquipe(bot))
