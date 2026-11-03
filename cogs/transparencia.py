"""Transparência administrativa: publicar, editar e retificar explicações de decisões, com histórico completo.

`/transparencia publicar` abre um formulário (contexto, decisão, justificativa, referências) e publica num canal público. Cada edição guarda o texto
anterior (`transparencia_revisoes`) e vai para a auditoria; a situação da publicação é *publicada*, *editada* ou *retificada* (retificar = corrigir
uma informação já divulgada). Privacidade: o texto é recusado se trouxer IDs, e-mails ou telefones; não se publica conversa privada nem dado pessoal.
"""
from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.helpers import embed, responder, truncar
from utils.permissoes import exigir_permissao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.transparencia")

CATEGORIAS = {
    "explicacao": "Explicação administrativa",
    "justificativa": "Justificativa de decisão",
    "revisao": "Revisão de decisão",
    "regras": "Alteração de regras",
    "denuncia": "Esclarecimento de denúncia",
    "correcao": "Correção de informação",
    "comunicado": "Comunicado administrativo",
    "relatorio": "Relatório de acontecimento",
}
SITUACAO = {"publicada": "Publicada", "editada": "Editada", "retificada": "Retificada"}
CAMPOS = {"titulo": "Título", "contexto": "Contexto", "decisao": "Decisão tomada", "justificativa": "Justificativa", "referencias": "Referências"}
# Dados que não podem ir a público: IDs do Discord (17 a 20 dígitos), e-mail e telefone.
_PRIVADO = re.compile(r"(?<!\d)\d{17,20}(?!\d)|[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)(?:\+?55)?\s?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?!\d)")


def dado_privado(texto: str) -> Optional[str]:
    """Trecho que parece dado pessoal ou identificador interno (None = nada encontrado)."""
    achou = _PRIVADO.search(texto or "")
    return achou.group(0) if achou else None


def montar_embed(r: Any, autor: Optional[discord.abc.User] = None) -> discord.Embed:
    e = embed(f"📋 {r['titulo']}", None, config.COR_INFO)
    e.add_field(name="Categoria", value=CATEGORIAS.get(r["categoria"], r["categoria"]), inline=True)
    e.add_field(name="Situação", value=SITUACAO.get(r["situacao"], r["situacao"]), inline=True)
    e.add_field(name="Contexto", value=truncar(r["contexto"], 1000), inline=False)
    e.add_field(name="Decisão tomada", value=truncar(r["decisao"], 1000), inline=False)
    e.add_field(name="Justificativa", value=truncar(r["justificativa"], 1000), inline=False)
    if r["referencias"]:
        e.add_field(name="Referências", value=truncar(r["referencias"], 1000), inline=False)
    quem = f"Publicada pela equipe · transparência nº {r['id']}"
    if r["situacao"] != "publicada":
        quem += f" · {SITUACAO[r['situacao']].lower()} em {discord.utils.format_dt(discord.utils.utcnow(), 'd')}"
    e.set_footer(text=quem)
    e.timestamp = discord.utils.utcnow()
    return e


class FormularioTransparencia(discord.ui.Modal, title="Nova transparência"):
    titulo = discord.ui.TextInput(label="Título", max_length=100)
    contexto = discord.ui.TextInput(label="Contexto (sem dados pessoais)", style=discord.TextStyle.paragraph, max_length=900)
    decisao = discord.ui.TextInput(label="Decisão tomada", style=discord.TextStyle.paragraph, max_length=900)
    justificativa = discord.ui.TextInput(label="Justificativa", style=discord.TextStyle.paragraph, max_length=900)
    referencias = discord.ui.TextInput(label="Referências públicas (opcional)", style=discord.TextStyle.paragraph, required=False, max_length=500)

    def __init__(self, cog: "Transparencia", categoria: str) -> None:
        super().__init__()
        self.cog, self.categoria = cog, categoria

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.publicar(interaction, self.categoria, str(self.titulo), str(self.contexto), str(self.decisao), str(self.justificativa), str(self.referencias))


class Transparencia(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    grupo = app_commands.Group(name="transparencia", description="Transparência administrativa.", guild_only=True)

    async def publicar(self, interaction: discord.Interaction, categoria: str, titulo: str, contexto: str, decisao: str, justificativa: str, referencias: str) -> None:
        guild = interaction.guild
        assert guild is not None
        for rotulo, texto in (("título", titulo), ("contexto", contexto), ("decisão", decisao), ("justificativa", justificativa), ("referências", referencias)):
            achado = dado_privado(texto)
            if achado:
                await responder(interaction, f"⛔ Publicação recusada: o campo **{rotulo}** parece conter dado pessoal ou identificador interno (`{truncar(achado, 20)}`). Remova e tente de novo.")
                return
        canal_id = await self.bot.banco.get_config_int(guild.id, "canal_transparencia")
        canal = guild.get_channel(canal_id) if canal_id else None
        if not isinstance(canal, discord.TextChannel):
            await responder(interaction, "⚠️ O canal de transparência não foi definido. Use `/transparencia canal`.")
            return
        await interaction.response.defer(ephemeral=True)
        pid = await self.bot.banco.transp_criar(guild.id, interaction.user.id, categoria, titulo.strip(), contexto.strip(), decisao.strip(), justificativa.strip(), referencias.strip())
        r = await self.bot.banco.transp_obter(guild.id, pid)
        try:
            msg = await canal.send(embed=montar_embed(r), allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            await interaction.followup.send("⚠️ A transparência foi registrada (nº %d), mas não consegui publicá-la no canal. Verifique as permissões da Kiza." % pid, ephemeral=True)
            return
        await self.bot.banco.transp_publicada(pid, canal.id, msg.id)
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="transparencia_publicar", alvo_tipo="transparencia",
            alvo_id=pid, alvo_nome=titulo[:60], depois=CATEGORIAS.get(categoria, categoria),
        )
        await interaction.followup.send(f"✅ Transparência nº **{pid}** publicada em {canal.mention}.", ephemeral=True)

    @grupo.command(name="publicar", description="Publica uma transparência (formulário).")
    @app_commands.describe(categoria="Tipo da transparência")
    @app_commands.choices(categoria=[app_commands.Choice(name=v, value=k) for k, v in CATEGORIAS.items()])
    @exigir_permissao("transparency.create")
    @exigir_permissao("transparency.publish")
    async def publicar_cmd(self, interaction: discord.Interaction, categoria: app_commands.Choice[str]) -> None:
        await interaction.response.send_modal(FormularioTransparencia(self, categoria.value))

    async def _revisar(self, interaction: discord.Interaction, numero: int, campo: str, novo: str, motivo: str, tipo: str) -> None:
        guild = interaction.guild
        assert guild is not None
        achado = dado_privado(novo)
        if achado:
            await responder(interaction, "⛔ O novo texto parece conter dado pessoal ou identificador interno. Remova e tente de novo.")
            return
        await interaction.response.defer(ephemeral=True)
        res = await self.bot.banco.transp_revisar(guild.id, numero, interaction.user.id, tipo, campo, novo.strip(), motivo.strip())
        if res is None:
            await interaction.followup.send("Transparência não encontrada.", ephemeral=True)
            return
        r = await self.bot.banco.transp_obter(guild.id, numero)
        atualizou = False
        canal = guild.get_channel(int(r["canal_id"])) if r["canal_id"] else None
        if isinstance(canal, discord.TextChannel) and r["mensagem_id"]:
            try:
                m = await canal.fetch_message(int(r["mensagem_id"]))
                await m.edit(embed=montar_embed(r))
                atualizou = True
            except discord.HTTPException:
                log.warning("Não consegui atualizar a mensagem da transparência %s", numero, exc_info=True)
        await self.bot.banco.auditar(
            guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao=f"transparencia_{tipo}", alvo_tipo="transparencia",
            alvo_id=numero, alvo_nome=r["titulo"][:60], antes=truncar(str(res["antes"]), 200), depois=truncar(f"{campo}: {novo}", 200), motivo=motivo,
        )
        await interaction.followup.send(("✅ " if atualizou else "⚠️ Registrada, mas a mensagem pública não foi atualizada. ") + f"Transparência nº {numero} {'retificada' if tipo == 'retificacao' else 'editada'} (o texto anterior fica no histórico).", ephemeral=True)

    @grupo.command(name="editar", description="Edita um campo de uma transparência (o texto anterior fica guardado).")
    @app_commands.describe(numero="Número da transparência", campo="Campo a editar", novo="Novo texto", motivo="Por que está editando")
    @app_commands.choices(campo=[app_commands.Choice(name=v, value=k) for k, v in CAMPOS.items()])
    @exigir_permissao("transparency.publish")
    async def editar(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 1000000], campo: app_commands.Choice[str], novo: app_commands.Range[str, 1, 900], motivo: app_commands.Range[str, 3, 300]) -> None:
        await self._revisar(interaction, numero, campo.value, novo, motivo, "edicao")

    @grupo.command(name="retificar", description="Corrige uma informação já divulgada (marca a transparência como retificada).")
    @app_commands.describe(numero="Número da transparência", campo="Campo a corrigir", novo="Texto correto", motivo="O que estava errado")
    @app_commands.choices(campo=[app_commands.Choice(name=v, value=k) for k, v in CAMPOS.items()])
    @exigir_permissao("transparency.publish")
    async def retificar(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 1000000], campo: app_commands.Choice[str], novo: app_commands.Range[str, 1, 900], motivo: app_commands.Range[str, 3, 300]) -> None:
        await self._revisar(interaction, numero, campo.value, novo, motivo, "retificacao")

    @grupo.command(name="listar", description="Lista as transparências mais recentes.")
    @exigir_permissao("transparency.create")
    async def listar(self, interaction: discord.Interaction) -> None:
        linhas = await self.bot.banco.transp_listar(interaction.guild_id or 0, 0, 15)
        texto = "\n".join(f"**#{r['id']}** · {CATEGORIAS.get(r['categoria'], r['categoria'])} · {SITUACAO[r['situacao']]} · {truncar(r['titulo'], 60)}" for r in linhas)
        await responder(interaction, texto or "Nenhuma transparência publicada.")

    @grupo.command(name="canal", description="Define o canal público das transparências.")
    @app_commands.describe(canal="Canal onde serão publicadas")
    @exigir_permissao("settings.manage")
    async def canal(self, interaction: discord.Interaction, canal: discord.TextChannel) -> None:
        guild = interaction.guild
        assert guild is not None
        antes = await self.bot.banco.get_config_int(guild.id, "canal_transparencia")
        await self.bot.banco.set_config(guild.id, "canal_transparencia", str(canal.id))
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="config_canal_transparencia", alvo_tipo="config", antes=str(antes or ""), depois=str(canal.id))
        await responder(interaction, f"✅ Transparências serão publicadas em {canal.mention}.")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Transparencia(bot))
