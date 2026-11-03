"""Painel do líder, dentro da categoria Discord do clã (canal 🛠️・painel-do-líder, só o cargo de Líder e a equipe veem).

O painel é UMA mensagem com botões (persistentes: continuam valendo depois de reiniciar o bot). O que o líder faz aqui é o que o Discord controla:
  * ver o resumo do clã (nível, líder, membros e quem ainda não ligou a conta);
  * publicar um aviso para o clã (no canal de avisos, marcando o cargo do clã);
  * criar, renomear e apagar canais EXTRAS do clã (texto ou voz, até 3), sempre dentro da categoria dele.
Convites, banco, guerras, cargos e expulsões dos membros continuam no menu do clã DENTRO do jogo: o painel diz isso.
Cada clique confere, no servidor, se a pessoa tem o cargo de Líder daquele clã (o canal esconder o painel não é a única proteção) e vai para a auditoria.
"""
from __future__ import annotations

import json
import logging
import re
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands

import config
from database.cla_discord import canais_de
from utils.helpers import embed, responder, truncar

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.clas_painel")

MAX_EXTRAS = 3
COOLDOWN_AVISO_S = 60
_ultimo_aviso: dict[str, float] = {}


def resumo_de(p: dict[str, Any], sem_vinculo: list[str], fora: list[str]) -> str:
    """Foto do clã guardada a cada criar/sync (JSON)."""
    return json.dumps(
        {"nivel": p["nivel"], "dono": p["dono"]["nome"], "membros": [m["nome"] or m["id"] for m in p["membros"]], "sem_vinculo": sem_vinculo, "fora": fora, "ts": int(time.time())},
        ensure_ascii=False,
        separators=(",", ":"),
    )


def ler_resumo(linha: Any) -> dict[str, Any]:
    try:
        d = json.loads(linha["resumo"] or "{}")
        return d if isinstance(d, dict) else {}
    except (ValueError, TypeError, KeyError):
        return {}


def embed_do_painel(linha: Any) -> discord.Embed:
    return embed(
        f"🛠️ Painel do líder · {linha['cla_nome']} [{linha['cla_tag']}]",
        "Aqui você cuida do espaço do clã no Discord.\n\n"
        "• **Resumo:** nível, membros e quem ainda não ligou a conta do jogo.\n"
        "• **Aviso:** publica um aviso para o clã no canal de avisos.\n"
        "• **Canais extras:** crie, renomeie ou apague até 3 canais do clã.\n\n"
        "**No jogo:** convites, banco, guerras, cargos e expulsões de membros ficam no menu do clã. "
        "Os cargos do Discord acompanham quem entra e sai do clã automaticamente (em até 5 minutos).",
        config.COR_PRINCIPAL,
    )


def nome_canal(texto: str, voz: bool) -> str:
    """Nome seguro: sem símbolos, com no máximo 30 caracteres; canal de texto vira minúsculo com hífens."""
    limpo = re.sub(r"[^\w \-]", "", texto or "", flags=re.UNICODE).strip()[:30]
    if not limpo:
        return ""
    return limpo if voz else re.sub(r"\s+", "-", limpo.lower())


def extras_de(linha: Any) -> dict[str, int]:
    return {k: v for k, v in canais_de(linha).items() if k.startswith("extra")}


async def lider_do_clan(bot: "Kiza", interaction: discord.Interaction) -> Optional[Any]:
    """A linha do clã desta categoria SE quem clicou é o líder (cargo de Líder). Senão responde, audita e devolve None."""
    guild = interaction.guild
    canal = interaction.channel
    if guild is None or canal is None or not isinstance(interaction.user, discord.Member):
        return None
    cat_id = getattr(canal, "category_id", 0) or 0
    linha = await bot.banco.cla_dc_da_categoria(guild.id, cat_id) if cat_id else None
    if linha is None:
        await responder(interaction, "Este painel não está ligado a nenhum clã ativo.")
        return None
    if int(linha["cargo_lider"]) not in {r.id for r in interaction.user.roles}:
        await bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="painel_cla_negado", alvo_tipo="cla", alvo_id=linha["cla_id"], alvo_nome=linha["cla_nome"], resultado="negado", motivo="não é o líder")
        await responder(interaction, "⛔ Só o líder do clã usa este painel.")
        return None
    return linha


class FormAviso(discord.ui.Modal, title="Aviso para o clã"):
    texto = discord.ui.TextInput(label="Mensagem", style=discord.TextStyle.paragraph, min_length=3, max_length=1200)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        guild = interaction.guild
        assert guild is not None
        agora = time.monotonic()
        if agora - _ultimo_aviso.get(linha["cla_id"], -1e9) < COOLDOWN_AVISO_S:
            await responder(interaction, "⏳ Aguarde um minuto entre um aviso e outro.")
            return
        canal = guild.get_channel(canais_de(linha).get("avisos", 0))
        cargo = guild.get_role(int(linha["cargo_membro"]))
        if not isinstance(canal, discord.TextChannel) or cargo is None:
            await responder(interaction, "⚠️ O canal de avisos ou o cargo do clã não existe mais. Aguarde a próxima sincronização.")
            return
        _ultimo_aviso[linha["cla_id"]] = agora
        e = embed("📢 Aviso do líder", str(self.texto), config.COR_PRINCIPAL)
        e.set_footer(text=f"Enviado por {interaction.user.display_name}")
        await canal.send(content=cargo.mention, embed=e, allowed_mentions=discord.AllowedMentions(roles=[cargo]))
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="painel_cla_aviso", alvo_tipo="cla", alvo_id=linha["cla_id"], alvo_nome=linha["cla_nome"], depois=truncar(str(self.texto), 200))
        await responder(interaction, f"✅ Aviso publicado em {canal.mention}.")


class FormCanalNovo(discord.ui.Modal, title="Novo canal do clã"):
    nome = discord.ui.TextInput(label="Nome do canal", min_length=2, max_length=30)
    tipo = discord.ui.TextInput(label="Tipo: texto ou voz", default="texto", min_length=4, max_length=5)

    def __init__(self, bot: "Kiza") -> None:
        super().__init__()
        self.bot = bot

    async def on_submit(self, interaction: discord.Interaction) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        guild = interaction.guild
        assert guild is not None
        voz = str(self.tipo).strip().lower() in ("voz", "voice")
        if str(self.tipo).strip().lower() not in ("texto", "voz", "text", "voice"):
            await responder(interaction, "⚠️ Tipo inválido: escreva `texto` ou `voz`.")
            return
        nome = nome_canal(str(self.nome), voz)
        if not nome:
            await responder(interaction, "⚠️ Nome inválido. Use letras, números, espaço ou hífen.")
            return
        extras = extras_de(linha)
        if len(extras) >= MAX_EXTRAS:
            await responder(interaction, f"⚠️ O clã já tem {MAX_EXTRAS} canais extras. Apague um antes de criar outro.")
            return
        cat = guild.get_channel(int(linha["categoria_id"]))
        if not isinstance(cat, discord.CategoryChannel):
            await responder(interaction, "⚠️ A categoria do clã não existe mais. Aguarde a próxima sincronização.")
            return
        try:
            canal = await (guild.create_voice_channel if voz else guild.create_text_channel)(nome, category=cat, reason=f"Canal extra do clã {linha['cla_nome']} (líder)")  # herda as permissões da categoria
        except discord.HTTPException:
            await responder(interaction, "⚠️ Não consegui criar o canal (limite do servidor ou permissão da Kiza).")
            return
        livres = [f"extra{i}" for i in range(1, MAX_EXTRAS + 1) if f"extra{i}" not in extras]
        todos = canais_de(linha)
        todos[livres[0]] = canal.id
        await self.bot.banco.cla_dc_atualizar(guild.id, linha["cla_id"], canais=todos)
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="painel_cla_canal_criar", alvo_tipo="cla", alvo_id=linha["cla_id"], alvo_nome=linha["cla_nome"], depois=nome)
        await responder(interaction, f"✅ Canal {canal.mention} criado.")


class FormRenomear(discord.ui.Modal, title="Renomear canal"):
    nome = discord.ui.TextInput(label="Novo nome", min_length=2, max_length=30)

    def __init__(self, bot: "Kiza", chave: str) -> None:
        super().__init__()
        self.bot, self.chave = bot, chave

    async def on_submit(self, interaction: discord.Interaction) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        guild = interaction.guild
        assert guild is not None
        cid = extras_de(linha).get(self.chave)
        canal = guild.get_channel(cid) if cid else None
        if canal is None:
            await responder(interaction, "⚠️ Esse canal não existe mais.")
            return
        nome = nome_canal(str(self.nome), isinstance(canal, discord.VoiceChannel))
        if not nome:
            await responder(interaction, "⚠️ Nome inválido.")
            return
        antes = canal.name
        await canal.edit(name=nome, reason=f"Renomeado pelo líder do clã {linha['cla_nome']}")
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="painel_cla_canal_renomear", alvo_tipo="cla", alvo_id=linha["cla_id"], alvo_nome=linha["cla_nome"], antes=antes, depois=nome)
        await responder(interaction, f"✅ Canal renomeado para {canal.mention}.")


class SelecionarExtra(discord.ui.View):
    """Escolhe um dos canais extras (só eles; os canais fixos do clã nunca aparecem) para renomear ou apagar."""

    def __init__(self, bot: "Kiza", guild: discord.Guild, linha: Any, acao: str, dono_id: int) -> None:
        super().__init__(timeout=120)
        self.bot, self.acao, self.dono_id = bot, acao, dono_id
        opcoes = []
        for chave, cid in extras_de(linha).items():
            c = guild.get_channel(cid)
            if c is not None:
                opcoes.append(discord.SelectOption(label=truncar(c.name, 90), value=chave))
        self.vazio = not opcoes
        if opcoes:
            sel = discord.ui.Select(placeholder="Escolha o canal", options=opcoes)
            sel.callback = self.escolher  # type: ignore[assignment]
            self.add_item(sel)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.dono_id

    async def escolher(self, interaction: discord.Interaction) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        chave = interaction.data["values"][0]  # type: ignore[index]
        if self.acao == "renomear":
            await interaction.response.send_modal(FormRenomear(self.bot, chave))
            return
        guild = interaction.guild
        assert guild is not None
        cid = extras_de(linha).get(chave)
        canal = guild.get_channel(cid) if cid else None
        todos = canais_de(linha)
        todos.pop(chave, None)
        nome = canal.name if canal is not None else "(já apagado)"
        if canal is not None:
            await canal.delete(reason=f"Apagado pelo líder do clã {linha['cla_nome']}")
        await self.bot.banco.cla_dc_atualizar(guild.id, linha["cla_id"], canais=todos)
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="painel_cla_canal_apagar", alvo_tipo="cla", alvo_id=linha["cla_id"], alvo_nome=linha["cla_nome"], antes=nome)
        await interaction.response.edit_message(content=f"🗑️ Canal **{nome}** apagado.", view=None)


class PainelLider(discord.ui.View):
    def __init__(self, bot: "Kiza") -> None:
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="Resumo do clã", emoji="📋", style=discord.ButtonStyle.primary, custom_id="cladc:resumo")
    async def resumo(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        r = ler_resumo(linha)
        e = embed(f"📋 {linha['cla_nome']} [{linha['cla_tag']}]", None, config.COR_INFO)
        e.add_field(name="Nível", value=str(r.get("nivel", "?")))
        e.add_field(name="Líder", value=str(r.get("dono", "?")))
        membros = r.get("membros", [])
        e.add_field(name=f"Membros ({len(membros)})", value=truncar(", ".join(membros) or "—", 1000), inline=False)
        if r.get("sem_vinculo"):
            e.add_field(name="Sem conta ligada (não têm cargo)", value=truncar(", ".join(r["sem_vinculo"]), 900) + "\nPeça para usarem `/minecraft vincular`.", inline=False)
        if r.get("fora"):
            e.add_field(name="Com conta ligada, mas fora deste servidor", value=truncar(", ".join(r["fora"]), 900), inline=False)
        e.set_footer(text="Atualizado a cada sincronização com o jogo" + (f" · última: " + time.strftime("%d/%m %H:%M", time.localtime(r["ts"])) if r.get("ts") else ""))
        await interaction.response.send_message(embed=e, ephemeral=True)

    @discord.ui.button(label="Publicar aviso", emoji="📢", style=discord.ButtonStyle.secondary, custom_id="cladc:aviso")
    async def aviso(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if await lider_do_clan(self.bot, interaction) is not None:
            await interaction.response.send_modal(FormAviso(self.bot))

    @discord.ui.button(label="Novo canal", emoji="➕", style=discord.ButtonStyle.secondary, custom_id="cladc:novo")
    async def novo(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        if await lider_do_clan(self.bot, interaction) is not None:
            await interaction.response.send_modal(FormCanalNovo(self.bot))

    @discord.ui.button(label="Renomear canal", emoji="✏️", style=discord.ButtonStyle.secondary, custom_id="cladc:renomear")
    async def renomear(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._escolher(interaction, "renomear")

    @discord.ui.button(label="Apagar canal", emoji="🗑️", style=discord.ButtonStyle.danger, custom_id="cladc:apagar")
    async def apagar(self, interaction: discord.Interaction, _b: discord.ui.Button) -> None:
        await self._escolher(interaction, "apagar")

    async def _escolher(self, interaction: discord.Interaction, acao: str) -> None:
        linha = await lider_do_clan(self.bot, interaction)
        if linha is None:
            return
        v = SelecionarExtra(self.bot, interaction.guild, linha, acao, interaction.user.id)  # type: ignore[arg-type]
        if v.vazio:
            await responder(interaction, "O clã ainda não tem canais extras (os fixos, como chat e avisos, não podem ser apagados aqui).")
            return
        await interaction.response.send_message("Escolha o canal:", view=v, ephemeral=True)


async def garantir_painel(bot: "Kiza", guild: discord.Guild, linha: Any, canal: discord.TextChannel) -> None:
    """Posta o painel se ainda não existe (ou se a mensagem foi apagada). Idempotente: edita a mensagem existente."""
    canais = canais_de(linha)
    mid = canais.get("painel_msg", 0)
    embed_ = embed_do_painel(linha)
    if mid:
        try:
            m = await canal.fetch_message(mid)
            await m.edit(embed=embed_, view=PainelLider(bot))
            return
        except discord.HTTPException:
            pass
    m = await canal.send(embed=embed_, view=PainelLider(bot))
    canais["painel_msg"] = m.id
    await bot.banco.cla_dc_atualizar(guild.id, linha["cla_id"], canais=canais)


class ClasPainel(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    def views_persistentes(self) -> list[discord.ui.View]:
        return [PainelLider(self.bot)]


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(ClasPainel(bot))
