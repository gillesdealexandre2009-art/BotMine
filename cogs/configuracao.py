"""/setup (assistente), /configuracao (diagnóstico) e /ajustes (valores numéricos)."""
from __future__ import annotations

import asyncio
import logging
import re
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
from utils.helpers import (
    embed,
    faltas_no_canal,
    permissoes_perigosas,
    pode_gerenciar_cargo,
    responder,
    sem_acento,
    truncar,
)
from utils import seguranca as seg
from utils.moderacao_regras import grupos_de_gatilhos, problemas_de_moderacao
from utils.permissoes import exigir_nivel, ids_header
from utils.views import DonoView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.configuracao")

SECOES = {
    "canais": ("📺 Canais", "Onde cada função da Kiza funciona"),
    "cargos_base": ("🎭 Cargos base", "Visitante, Membro, Kitsune, Porteiro e Helper"),
    "niveis": ("🛡️ Níveis de permissão", "Mapeie cargos a Membro/Helper/Staff/Admin"),
    "painel": ("🎨 Painel de cargos", "Cores, gênero, DM e faixa etária"),
    "xp": ("⭐ Cargos de nível de XP", "Cargos dados ao atingir certos níveis"),
    "publicar": ("📤 Publicar painéis", "Regras, verificação, cargos e tickets"),
    "visibilidade": ("🔒 Visibilidade", "Quem enxerga cada categoria/canal"),
    "publicacoes": ("📸 Publicações (fidelidade)", "Canais onde posts contam para virar Helper"),
    "ajustes": ("⚙️ Ajustes de feedback e códigos", "Caudas, validade, espera e limites"),
    "apelidos": (textos.NICK_SETUP_TITULO, textos.NICK_SETUP_SECAO_DESC),
    "seguranca": (textos.SEG_SETUP_TITULO, textos.SEG_SETUP_SECAO_DESC),
    "permissoes": ("🔐 Permissões da administração", "Quem pode exilar, suspender, banir e ver a auditoria (só o Dono)"),
    "medalhas": ("🏅 Configurar nova medalha", "Escolha um cargo: quem tem vira medalha nas páginas pessoais"),
}

# o que publicar: chave -> (nome do cog, método, rótulo)
PUBLICADORES = {
    "regras": ("Entrada", "publicar_regras", "Regras"),
    "verificacao": ("Entrada", "publicar_verificacao", "Verificação"),
    "cargos": ("Cargos", "publicar_painel", "Painel de cargos"),
    "tickets": ("Tickets", "publicar_painel", "Painel de tickets"),
    "aviso_status": ("Entrada", "publicar_aviso_status", "Aviso fixo"),
    "infos": ("Vitrine", "publicar_infos", "Infos"),
    "kitsune": ("Vitrine", "publicar_kitsune", "Seja um Kitsune"),
    "lore": ("Vitrine", "publicar_lore", "Lore"),
    "novato": ("Vitrine", "publicar_novato", "Guia do novato"),
    "changelog": ("Vitrine", "publicar_changelog", "Changelog"),
    "comandos": ("Vitrine", "publicar_comandos", "Comandos"),
    "duvidas": ("Vitrine", "publicar_duvidas", "Dúvidas (FAQ)"),
    "doacoes": ("Apoio", "publicar_apoio", "Doações e metas"),
    "placares": ("Placares", "publicar_placares", "Placares"),
    "mural_kitsune": ("KitsuneExtras", "publicar_mural", "Mural dos Kitsunes"),
    "feedback": ("Feedback", "publicar_painel", "Feedback"),
    "parcerias": ("Vitrine", "publicar_parcerias", "Parcerias (mural)"),
    "pedir_parceria": ("Vitrine", "publicar_pedir_parceria", "Pedir parceria"),
    "requisitos": ("Vitrine", "publicar_requisitos", "Requisitos de parceria"),
}


# ============================================================================ componentes do /setup
class BotaoVoltar(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Voltar", emoji="⬅️", style=discord.ButtonStyle.secondary, row=4)

    async def callback(self, interaction: discord.Interaction) -> None:
        await self.view.cog.mostrar_hub(interaction)  # type: ignore[union-attr]


class SelecaoChave(discord.ui.Select):
    """Menu 'o que você quer configurar dentro desta seção'. Guarda a escolha em view.chave."""

    def __init__(self, opcoes: list[tuple[str, str]], placeholder: str, row: int = 0) -> None:
        super().__init__(
            placeholder=placeholder,
            min_values=1,
            max_values=1,
            options=[discord.SelectOption(label=rotulo[:100], value=valor) for valor, rotulo in opcoes],
            row=row,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        valor = self.values[0]
        # com mais de um menu (canais em blocos de 25), escolher num tira a marca dos outros
        for menu in getattr(self.view, "menus", [self]):
            for opcao in menu.options:
                opcao.default = opcao.value == valor
        self.view.chave = valor  # type: ignore[union-attr]
        await self.view.atualizar(interaction)  # type: ignore[union-attr]


class SecaoBase(DonoView):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(dono_id)
        self.cog = cog
        self.guild = guild
        self.chave: Optional[str] = None

    async def construir_embed(self) -> discord.Embed:  # pragma: no cover - sobrescrito
        raise NotImplementedError

    async def atualizar(self, interaction: discord.Interaction) -> None:
        await interaction.response.edit_message(embed=await self.construir_embed(), view=self)

    async def exigir_chave(self, interaction: discord.Interaction) -> bool:
        if self.chave is None:
            await responder(interaction, textos.SETUP_ESCOLHA_PRIMEIRO)
            return False
        return True


# ---------------------------------------------------------------- canais
class SelecaoCanal(discord.ui.ChannelSelect):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Escolha o canal…",
            channel_types=[discord.ChannelType.text, discord.ChannelType.news, discord.ChannelType.forum],
            min_values=1,
            max_values=1,
            row=1,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoCanais = self.view  # type: ignore[assignment]
        if not await v.exigir_chave(interaction):
            return
        ref = self.values[0]
        await v.cog.bot.banco.set_config(v.guild.id, f"canal_{v.chave}", str(ref.id))
        await v.atualizar(interaction)
        canal = v.guild.get_channel(ref.id)
        if canal is not None:
            faltas = faltas_no_canal(canal, v.guild)
            if faltas:
                await interaction.followup.send(textos.SETUP_AVISO_CANAL.format(faltas=", ".join(faltas)), ephemeral=True)


class BotaoLimpar(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Limpar seleção", emoji="🗑️", style=discord.ButtonStyle.danger, row=2)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoBase = self.view  # type: ignore[assignment]
        if not await v.exigir_chave(interaction):
            return
        await v.limpar()  # type: ignore[attr-defined]
        await v.atualizar(interaction)


def dividir_linhas(linhas: list[str], limite_primeiro: int = 3800, limite_resto: int = 1000) -> list[str]:
    """Junta as linhas em textos que cabem na descrição (primeiro) e em campos (demais) da embed."""
    saida: list[str] = []
    atual: list[str] = []
    tamanho = 0
    for linha in linhas:
        limite = limite_primeiro if not saida else limite_resto
        if atual and tamanho + len(linha) + 1 > limite:
            saida.append("\n".join(atual))
            atual, tamanho = [], 0
        atual.append(linha[:limite_resto])
        tamanho += len(linha) + 1
    saida.append("\n".join(atual))
    return saida


class SecaoCanais(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.menus: list[SelecaoChave] = []
        for i, bloco in enumerate(config.blocos_de_canais()):
            titulo = "1) Qual função?" if i == 0 else f"1{chr(97 + i)}) Mais funções"
            menu = SelecaoChave(bloco, titulo, row=0 if i == 0 else 2 + i)  # 1º na linha 0; os demais na 3 (e 4, que o Voltar divide)
            self.menus.append(menu)
            self.add_item(menu)
        self.add_item(SelecaoCanal())
        self.add_item(BotaoLimpar())
        self.add_item(BotaoVoltar())

    async def limpar(self) -> None:
        await self.cog.bot.banco.set_config(self.guild.id, f"canal_{self.chave}", None)

    async def construir_embed(self) -> discord.Embed:
        cfg = await self.cog.bot.banco.cfg(self.guild.id)
        linhas = []
        for chave, rotulo in config.CANAIS_CONFIG.items():
            valor = cfg.get(f"canal_{chave}")
            marca = "👉 " if chave == self.chave else ""
            alvo = f"<#{valor}>" if valor else "*não configurado*"
            linhas.append(f"{marca}{'✅' if valor else '❌'} **{rotulo}** — {alvo}")
        pedacos = dividir_linhas(linhas)
        e = embed("📺 Canais", pedacos[0])
        for i, resto in enumerate(pedacos[1:], start=2):
            e.add_field(name=f"Continuação ({i})", value=resto, inline=False)
        e.set_footer(text="1) escolha a função  2) escolha o canal")
        return e


# ---------------------------------------------------------------- ajustes (feedback e códigos)
class AjusteModal(discord.ui.Modal):
    def __init__(self, secao: "SecaoAjustes", chave: str, atual: int) -> None:
        padrao, minimo, maximo, desc = config.AJUSTES[chave]
        super().__init__(title=chave[:45], timeout=300)
        self.secao, self.chave, self.minimo, self.maximo = secao, chave, minimo, maximo
        self.valor = discord.ui.TextInput(label=f"{minimo} a {maximo} (padrão {padrao})"[:45], default=str(atual), max_length=8)
        self.add_item(self.valor)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if self.chave in config.AJUSTES_SO_DONO and interaction.user.id != self.secao.guild.owner_id:
            await responder(interaction, textos.SEG_SO_DONO)
            return
        bruto = str(self.valor.value).strip()
        if not bruto.lstrip("-").isdigit() or not self.minimo <= int(bruto) <= self.maximo:
            await responder(interaction, textos.AJUSTE_FORA_FAIXA.format(chave=self.chave, min=self.minimo, max=self.maximo))
            return
        await self.secao.cog.bot.banco.definir_ajuste(self.secao.guild.id, self.chave, int(bruto))
        await self.secao.atualizar(interaction)


class BotaoMudarAjuste(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Mudar valor", emoji="✏️", style=discord.ButtonStyle.primary, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoAjustes = self.view  # type: ignore[assignment]
        if not await v.exigir_chave(interaction):
            return
        atual = await v.cog.bot.banco.ajuste(v.guild.id, v.chave)  # type: ignore[arg-type]
        await interaction.response.send_modal(AjusteModal(v, v.chave, atual))  # type: ignore[arg-type]


class BotaoPadraoAjuste(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Voltar ao padrão", emoji="↩️", style=discord.ButtonStyle.secondary, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoAjustes = self.view  # type: ignore[assignment]
        if not await v.exigir_chave(interaction):
            return
        await v.cog.bot.banco.definir_ajuste(v.guild.id, v.chave, None)  # type: ignore[arg-type]
        await v.atualizar(interaction)


class SecaoAjustes(SecaoBase):
    chaves_do_painel = config.AJUSTES_NO_SETUP
    titulo_do_painel = "⚙️ Ajustes de feedback e códigos"
    rodape_do_painel = "1) escolha o ajuste  2) mude o valor. Os outros ajustes: /ajustes"

    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        opcoes = [(k, f"{k} — {config.AJUSTES[k][3]}") for k in self.chaves_do_painel]
        self.add_item(SelecaoChave(opcoes, "1) Qual ajuste?"))
        self.add_item(BotaoMudarAjuste())
        self.add_item(BotaoPadraoAjuste())
        self.add_item(BotaoVoltar())

    async def construir_embed(self) -> discord.Embed:
        valores = await self.cog.bot.banco.todos_ajustes(self.guild.id)
        linhas = []
        for chave in self.chaves_do_painel:
            padrao, _minimo, _maximo, desc = config.AJUSTES[chave]
            extra = "" if valores[chave] == padrao else f" *(padrão {padrao})*"
            marca = "👉 " if chave == self.chave else ""
            linhas.append(f"{marca}`{chave}` = **{valores[chave]}**{extra}\n{desc}")
        e = embed(self.titulo_do_painel, "\n".join(linhas))
        e.set_footer(text=self.rodape_do_painel)
        return e


class BotaoAplicarApelidos(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label=textos.NICK_APLICAR_TODOS_BOTAO, emoji="🏷️", style=discord.ButtonStyle.success, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoApelidos = self.view  # type: ignore[assignment]
        if interaction.user.id != v.guild.owner_id:  # muda o apelido de todo mundo: só o dono do servidor
            await responder(interaction, textos.NICK_APLICAR_TODOS_SO_DONO)
            return
        nick = v.cog.bot.get_cog("NickSinc")
        if nick is None or not await v.cog.bot.banco.ajuste(v.guild.id, "nick_sinc_ligado"):
            await responder(interaction, textos.NICK_APLICAR_TODOS_DESLIGADO)
            return
        n = await nick.aplicar_todos(v.guild.id)  # type: ignore[attr-defined]
        await responder(interaction, textos.NICK_APLICAR_TODOS_OK.format(n=n))


class SecaoApelidos(SecaoAjustes):
    """Apelido do Discord igual ao do jogo ([CLÃ] apelido): ajustes nick_sinc_* e o botão de aplicar a todos (só o dono)."""

    chaves_do_painel = config.AJUSTES_NICK_NO_SETUP
    titulo_do_painel = textos.NICK_SETUP_TITULO
    rodape_do_painel = textos.NICK_SETUP_RODAPE

    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.add_item(BotaoAplicarApelidos())


class SelecaoCargosIsentos(discord.ui.RoleSelect):
    """Cargos que não levam o limite de contas novas (além da staff, que já é isenta)."""

    def __init__(self) -> None:
        super().__init__(placeholder=textos.SEG_SETUP_ISENTOS, min_values=0, max_values=10, row=2)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoSeguranca = self.view  # type: ignore[assignment]
        ids = [int(r) for r in interaction.data.get("values", []) if int(r) != v.guild.id]  # type: ignore[union-attr]
        await v.cog.bot.banco.set_config(v.guild.id, "seguranca_cargos_isentos", ",".join(map(str, ids)) or None)
        await v.atualizar(interaction)


class BotaoRegrasNativas(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label=textos.SEG_BOTAO_REGRAS, emoji="🛡️", style=discord.ButtonStyle.success, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoSeguranca = self.view  # type: ignore[assignment]
        await interaction.response.defer(ephemeral=True, thinking=True)
        linhas = await seg.aplicar_regras(v.cog.bot, v.guild)
        await interaction.followup.send(embed=embed(textos.SEG_REGRAS_TITULO, "\n".join(linhas)), ephemeral=True)


class BotaoStatusSeguranca(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label=textos.SEG_BOTAO_STATUS, emoji="📋", style=discord.ButtonStyle.secondary, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoSeguranca = self.view  # type: ignore[assignment]
        await interaction.response.defer(ephemeral=True, thinking=True)
        cog = v.cog.bot.get_cog("Seguranca")
        if cog is None:
            await interaction.followup.send(textos.SETUP_MODULO_OFF, ephemeral=True)
            return
        await interaction.followup.send(embed=await cog.embed_status(v.guild), ephemeral=True)  # type: ignore[attr-defined]


class SecaoSeguranca(SecaoAjustes):
    """Detector de raid, anti-nuke, contas novas e links de golpe: ajustes seguranca_*, cargos isentos e regras nativas."""

    chaves_do_painel = config.AJUSTES_SEG_NO_SETUP
    titulo_do_painel = textos.SEG_SETUP_TITULO
    rodape_do_painel = textos.SEG_SETUP_RODAPE

    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.selecao_isentos = SelecaoCargosIsentos()
        self.add_item(BotaoRegrasNativas())
        self.add_item(BotaoStatusSeguranca())
        self.add_item(self.selecao_isentos)

    async def construir_embed(self) -> discord.Embed:
        e = await super().construir_embed()
        ids = seg.ids_da_lista(await self.cog.bot.banco.get_config(self.guild.id, "seguranca_cargos_isentos"))
        self.selecao_isentos.default_values = [discord.Object(id=i) for i in ids if self.guild.get_role(i) is not None]
        extra = "\n\n**Cargos isentos do limite de contas novas:** " + (" ".join(f"<@&{i}>" for i in ids) or "*só a staff*")
        if not await self.cog.bot.banco.get_config_int(self.guild.id, "canal_logs_mod"):
            extra += "\n" + textos.SEG_SETUP_SEM_CANAL
        e.description = truncar((e.description or "") + extra, 4000)
        return e


# ---------------------------------------------------------------- permissões da administração (só o Dono)
class BotaoPermissao(discord.ui.Button):
    def __init__(self, rotulo: str, emoji: str, estilo: discord.ButtonStyle, efeito: Optional[str]) -> None:
        super().__init__(label=rotulo, emoji=emoji, style=estilo, row=2)
        self.efeito = efeito

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoPermissoes = self.view  # type: ignore[assignment]
        if interaction.user.id != v.guild.owner_id:
            await responder(interaction, "⛔ Só o Dono do servidor altera permissões.")
            return
        if v.chave is None or v.cargo_id is None:
            await responder(interaction, "Escolha primeiro a permissão e o cargo.")
            return
        banco = v.cog.bot.banco
        antes = next(iter(await banco.perm_dos_cargos(v.guild.id, [v.cargo_id], v.chave)), "padrão")
        if self.efeito is None:
            await banco.perm_limpar(v.guild.id, v.cargo_id, v.chave)
            depois = "padrão"
        else:
            await banco.perm_definir(v.guild.id, v.cargo_id, v.chave, self.efeito, str(interaction.user))
            depois = self.efeito
        cargo = v.guild.get_role(v.cargo_id)
        await banco.auditar(
            v.guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="permissao_alterada", alvo_tipo="cargo",
            alvo_id=v.cargo_id, alvo_nome=cargo.name if cargo else "", antes=f"{v.chave}: {antes}", depois=f"{v.chave}: {depois}",
        )
        await v.atualizar(interaction)


class SelecaoCargoPermissao(discord.ui.RoleSelect):
    def __init__(self) -> None:
        super().__init__(placeholder="2) Para qual cargo?", min_values=1, max_values=1, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoPermissoes = self.view  # type: ignore[assignment]
        v.cargo_id = self.values[0].id
        await v.atualizar(interaction)


class SecaoPermissoes(SecaoBase):
    """Catálogo de permissões da administração. O padrão de cada uma é o nível de antes; o Dono pode conceder ou negar por cargo."""

    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        from utils.permissoes import PERMISSOES

        self.cargo_id: Optional[int] = None
        self.add_item(SelecaoChave([(k, f"{k} · {v[1]}") for k, v in PERMISSOES.items()], "1) Qual permissão?"))
        self.add_item(SelecaoCargoPermissao())
        self.add_item(BotaoPermissao("Conceder", "✅", discord.ButtonStyle.success, "conceder"))
        self.add_item(BotaoPermissao("Negar", "⛔", discord.ButtonStyle.danger, "negar"))
        self.add_item(BotaoPermissao("Voltar ao padrão", "↩️", discord.ButtonStyle.secondary, None))
        self.add_item(BotaoVoltar())

    async def construir_embed(self) -> discord.Embed:
        from utils.permissoes import PERMISSOES, PERMISSOES_APLICADAS

        nomes = {config.NIVEL_HELPER: "Helper", config.NIVEL_STAFF: "Staff", config.NIVEL_ADMIN: "Admin"}
        linhas = [
            f"{'👉 ' if k == self.chave else ''}`{k}` · padrão **{nomes.get(v[0], v[0])}**" + ("" if k in PERMISSOES_APLICADAS else " _(catálogo)_")
            for k, v in PERMISSOES.items()
        ]
        excecoes = await self.cog.bot.banco.perm_do_servidor(self.guild.id)
        ex = "\n".join(f"<@&{r['role_id']}> · `{r['permissao']}` · **{r['efeito']}**" for r in excecoes) or "Nenhuma."
        e = embed("🔐 Permissões da administração", truncar("\n".join(linhas), 3500))
        e.add_field(name="Exceções por cargo", value=truncar(ex, 1000), inline=False)
        sel = f"{self.chave or '—'} → " + (f"<@&{self.cargo_id}>" if self.cargo_id else "—")
        e.add_field(name="Seleção", value=sel, inline=False)
        e.set_footer(text="Só o Dono altera. Conceder: o cargo passa a poder. Negar: o cargo deixa de poder. (catálogo) = ainda não guarda nenhum comando.")
        return e


# ---------------------------------------------------------------- cargos base
class SelecaoCargosMulti(discord.ui.RoleSelect):
    def __init__(self, maximo: int = 25) -> None:
        super().__init__(placeholder="Escolha os cargos (vazio = limpa)…", min_values=0, max_values=maximo, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoBase = self.view  # type: ignore[assignment]
        if not await v.exigir_chave(interaction):
            return
        ids = [int(r) for r in interaction.data.get("values", [])]  # type: ignore[union-attr]
        ids = [i for i in ids if i != v.guild.id]
        await v.salvar(interaction, ids)  # type: ignore[attr-defined]


class BotaoCriarPorteiro(discord.ui.Button):
    """Cria o cargo Porteiro (mencionável) se ainda não existir, e já o usa nas boas-vindas."""

    def __init__(self) -> None:
        super().__init__(label=textos.SETUP_PORTEIRO_BOTAO, emoji="🚪", style=discord.ButtonStyle.success, row=2)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoCargosBase = self.view  # type: ignore[assignment]
        banco, guild = v.cog.bot.banco, v.guild
        # trava por servidor: dois cliques rápidos não criam dois cargos
        async with v.cog.trava_porteiro.setdefault(guild.id, asyncio.Lock()):
            atual_id = await banco.get_config_int(guild.id, "cargo_porteiro")
            atual = guild.get_role(atual_id) if atual_id else None
            if atual is not None:
                await responder(interaction, textos.SETUP_PORTEIRO_EXISTE.format(cargo=atual.mention))
                return
            cargo = next((r for r in guild.roles if "porteiro" in sem_acento(r.name)), None)
            texto = textos.SETUP_PORTEIRO_REUSADO
            if cargo is None:
                try:
                    cargo = await guild.create_role(
                        name=config.PORTEIRO_NOME,
                        colour=discord.Colour(config.COR_PRINCIPAL),
                        mentionable=True,
                        reason=f"Kiza: /setup por {interaction.user}",
                    )
                except discord.HTTPException:
                    await responder(interaction, textos.SETUP_PORTEIRO_ERRO)
                    return
                texto = textos.SETUP_PORTEIRO_CRIADO
            elif not cargo.mentionable:
                # cargo reaproveitado precisa ser mencionável, senão a marcação nas boas-vindas não avisa ninguém
                mencionavel = pode_gerenciar_cargo(guild, cargo)
                if mencionavel:
                    try:
                        await cargo.edit(mentionable=True, reason=f"Kiza: /setup por {interaction.user}")
                    except discord.HTTPException:
                        mencionavel = False
                if not mencionavel:
                    texto += "\n" + textos.SETUP_PORTEIRO_NAO_MENCIONAVEL
            await banco.set_config(guild.id, "cargo_porteiro", str(cargo.id))
        await v.atualizar(interaction)
        await interaction.followup.send(texto.format(cargo=cargo.mention), ephemeral=True)


class SecaoCargosBase(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.add_item(SelecaoChave(list(config.CARGOS_BASE.items()), "1) Qual cargo?"))
        self.add_item(SelecaoCargosMulti(maximo=1))
        self.add_item(BotaoLimpar())
        self.add_item(BotaoCriarPorteiro())
        self.add_item(BotaoVoltar())

    async def salvar(self, interaction: discord.Interaction, ids: list[int]) -> None:
        await self.cog.bot.banco.set_config(self.guild.id, f"cargo_{self.chave}", str(ids[0]) if ids else None)
        await self.atualizar(interaction)
        role = self.guild.get_role(ids[0]) if ids else None
        dados_pela_kiza = ("visitante", "membro", "helper")
        if role is not None and self.chave in dados_pela_kiza and not pode_gerenciar_cargo(self.guild, role):
            await interaction.followup.send(textos.SETUP_AVISO_CARGO.format(cargos=role.mention), ephemeral=True)

    async def limpar(self) -> None:
        await self.cog.bot.banco.set_config(self.guild.id, f"cargo_{self.chave}", None)

    async def construir_embed(self) -> discord.Embed:
        cfg = await self.cog.bot.banco.cfg(self.guild.id)
        linhas = []
        for chave, rotulo in config.CARGOS_BASE.items():
            valor = cfg.get(f"cargo_{chave}")
            marca = "👉 " if chave == self.chave else ""
            alvo = f"<@&{valor}>" if valor else "*não configurado*"
            linhas.append(f"{marca}{'✅' if valor else '❌'} **{rotulo}** — {alvo}")
        e = embed("🎭 Cargos base", "\n".join(linhas))
        e.set_footer(
            text="Kitsune e Porteiro são dados pela staff à mão (o Porteiro é marcado nas boas-vindas). "
            "Helper a staff dá pelo tíquete Solicitar rank."
        )
        return e


# ---------------------------------------------------------------- níveis de permissão
class SecaoNiveis(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        opcoes = [(str(n), f"Nível {n} — {config.NOMES_NIVEL[n]}") for n in range(4)]
        self.add_item(SelecaoChave(opcoes, "1) Qual nível?"))
        self.add_item(SelecaoCargosMulti())
        self.add_item(BotaoVoltar())

    async def salvar(self, interaction: discord.Interaction, ids: list[int]) -> None:
        await self.cog.bot.banco.definir_cargos_nivel(self.guild.id, int(self.chave), ids)  # type: ignore[arg-type]
        await self.atualizar(interaction)

    async def construir_embed(self) -> discord.Embed:
        por_nivel = await self.cog.bot.banco.cargos_por_nivel(self.guild.id)
        linhas = []
        for n in range(4):
            cargos = " ".join(f"<@&{i}>" for i in por_nivel[n]) or "*nenhum*"
            marca = "👉 " if self.chave == str(n) else ""
            linhas.append(f"{marca}**{n} — {config.NOMES_NIVEL[n]}**: {cargos}")
        e = embed("🛡️ Níveis de permissão", "\n".join(linhas))
        e.add_field(
            name="Como funciona",
            value=(
                "Cargos **Header** (Helper | Header, Staff | Header) entram no mesmo nível do cargo-base.\n"
                "Helper: /warn e histórico • Staff: timeout, kick, limpar, tickets, logs • Admin: ban, /setup, automod, economia.\n"
                "O dono do servidor e quem tem *Administrador* no Discord contam como Admin."
            ),
            inline=False,
        )
        return e


# ---------------------------------------------------------------- painel de cargos
class SecaoPainel(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        opcoes = [(g, dados["titulo"]) for g, dados in config.GRUPOS_CARGOS.items()]
        self.add_item(SelecaoChave(opcoes, "1) Qual grupo?"))
        self.add_item(SelecaoCargosMulti(maximo=24))
        self.add_item(BotaoVoltar())

    async def salvar(self, interaction: discord.Interaction, ids: list[int]) -> None:
        await self.cog.bot.banco.definir_grupo_cargos(self.guild.id, self.chave, ids)  # type: ignore[arg-type]
        await self.atualizar(interaction)
        ruins = [f"<@&{i}>" for i in ids if (r := self.guild.get_role(i)) and not pode_gerenciar_cargo(self.guild, r)]
        if ruins:
            await interaction.followup.send(textos.SETUP_AVISO_CARGO.format(cargos=", ".join(ruins)), ephemeral=True)

    async def construir_embed(self) -> discord.Embed:
        grupos = await self.cog.bot.banco.grupos_cargos(self.guild.id)
        linhas = []
        for g, dados in config.GRUPOS_CARGOS.items():
            cargos = " ".join(f"<@&{i}>" for i in grupos.get(g, [])) or "*nenhum*"
            marca = "👉 " if self.chave == g else ""
            linhas.append(f"{marca}**{dados['titulo']}**: {cargos}")
        e = embed("🎨 Painel de cargos", "\n".join(linhas))
        e.set_footer(text="Até 24 cargos por grupo. Os cargos de faixa etária são só identificação.")
        return e


# ---------------------------------------------------------------- cargos de nível de XP
class SecaoXP(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        opcoes = [(str(n), f"Nível {n}") for n in config.NIVEIS_XP_OPCOES]
        self.add_item(SelecaoChave(opcoes, "1) Qual nível de XP?"))
        self.add_item(SelecaoCargosMulti(maximo=1))
        self.add_item(BotaoVoltar())

    async def salvar(self, interaction: discord.Interaction, ids: list[int]) -> None:
        await self.cog.bot.banco.definir_cargo_xp(self.guild.id, int(self.chave), ids[0] if ids else None)  # type: ignore[arg-type]
        await self.atualizar(interaction)
        if ids:
            role = self.guild.get_role(ids[0])
            if role is not None and not pode_gerenciar_cargo(self.guild, role):
                await interaction.followup.send(textos.SETUP_AVISO_CARGO.format(cargos=role.mention), ephemeral=True)

    async def construir_embed(self) -> discord.Embed:
        atuais = dict(await self.cog.bot.banco.listar_cargos_xp(self.guild.id))
        linhas = []
        for n in config.NIVEIS_XP_OPCOES:
            marca = "👉 " if self.chave == str(n) else ""
            alvo = f"<@&{atuais[n]}>" if n in atuais else "*sem cargo*"
            linhas.append(f"{marca}**Nível {n}** — {alvo}")
        e = embed("⭐ Cargos de nível de XP", "\n".join(linhas))
        e.set_footer(text="Ao subir de nível a pessoa recebe o cargo mais alto que já alcançou (e perde os anteriores).")
        return e


# ---------------------------------------------------------------- visibilidade
async def aplicar_visibilidade(bot: "Kiza", guild: discord.Guild, alvo: discord.abc.GuildChannel, tier: str) -> tuple[bool, str]:
    """Aplica de verdade (view_channel/send_messages) via permission overwrites, sem apagar overwrites de outros alvos."""
    banco = bot.banco
    cfg = await banco.cfg(guild.id)
    por_nivel = await banco.cargos_por_nivel(guild.id)

    def cargos(*niveis: int) -> list[discord.Role]:
        ids: list[int] = []
        for n in niveis:
            ids.extend(por_nivel.get(n, []))
        return [r for r in (guild.get_role(i) for i in ids) if r is not None]

    if tier == "publico":
        everyone_over = discord.PermissionOverwrite(view_channel=True, send_messages=False)
        elegiveis = cargos(2, 3)
    elif tier == "membro":
        everyone_over = discord.PermissionOverwrite(view_channel=False)
        elegiveis = cargos(1, 2, 3)
        for chave in ("cargo_membro", "cargo_kitsune"):
            if cfg.get(chave, "").isdigit():
                role = guild.get_role(int(cfg[chave]))
                if role is not None:
                    elegiveis.append(role)
    elif tier == "helper":
        everyone_over = discord.PermissionOverwrite(view_channel=False)
        elegiveis = cargos(1, 2, 3)
    elif tier == "staff":
        everyone_over = discord.PermissionOverwrite(view_channel=False)
        elegiveis = cargos(2, 3)
    elif tier == "admin":
        everyone_over = discord.PermissionOverwrite(view_channel=False)
        elegiveis = cargos(3)
    else:
        return False, "tier desconhecido"

    try:
        await alvo.set_permissions(guild.default_role, overwrite=everyone_over, reason="Kiza: /setup visibilidade")
        await alvo.set_permissions(
            guild.me,
            overwrite=discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_messages=True),
            reason="Kiza: /setup visibilidade",
        )
        bloqueados = []
        for role in dict.fromkeys(elegiveis):  # sem duplicatas, mantendo ordem
            if not pode_gerenciar_cargo(guild, role):
                bloqueados.append(role.mention)
                continue
            await alvo.set_permissions(
                role,
                overwrite=discord.PermissionOverwrite(view_channel=True, send_messages=True),
                reason="Kiza: /setup visibilidade",
            )
    except discord.Forbidden:
        return False, textos.SETUP_APLICAR_ERRO_PERM.format(alvo=alvo.mention)
    if bloqueados:
        return False, textos.SETUP_APLICAR_ERRO_CARGO.format(alvo=alvo.mention, cargos=", ".join(bloqueados))
    return True, textos.SETUP_APLICAR_OK.format(alvo=alvo.mention, tier=config.TIERS_VISIBILIDADE[tier])


class SelecaoTier(discord.ui.Select):
    def __init__(self) -> None:
        super().__init__(
            placeholder="1) Qual visibilidade?",
            min_values=1,
            max_values=1,
            options=[discord.SelectOption(label=rotulo[:100], value=chave) for chave, rotulo in config.TIERS_VISIBILIDADE.items()],
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoVisibilidade = self.view  # type: ignore[assignment]
        for opcao in self.options:
            opcao.default = opcao.value == self.values[0]
        v.tier = self.values[0]
        await v.atualizar(interaction)


class SelecaoAlvoVisibilidade(discord.ui.ChannelSelect):
    def __init__(self) -> None:
        super().__init__(
            placeholder="2) Qual categoria ou canal?",
            channel_types=[discord.ChannelType.category, discord.ChannelType.text],
            min_values=1,
            max_values=1,
            row=1,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoVisibilidade = self.view  # type: ignore[assignment]
        if v.tier is None:
            await responder(interaction, textos.SETUP_VISIBILIDADE_ESCOLHA_TIER)
            return
        ref = self.values[0]
        await v.cog.bot.banco.definir_visibilidade(v.guild.id, ref.id, v.tier)
        await v.atualizar(interaction)
        await interaction.followup.send(
            textos.SETUP_VISIBILIDADE_SALVO.format(alvo=f"<#{ref.id}>", tier=config.TIERS_VISIBILIDADE[v.tier]),
            ephemeral=True,
        )


class BotaoAplicarVisibilidade(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Aplicar permissões", emoji="🔒", style=discord.ButtonStyle.success, row=3)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoVisibilidade = self.view  # type: ignore[assignment]
        mapa = await v.cog.bot.banco.visibilidades(v.guild.id)
        if not mapa:
            await responder(interaction, textos.SETUP_APLICAR_VAZIO)
            return
        await interaction.response.send_message(textos.SETUP_APLICANDO, ephemeral=True)
        linhas = []
        for canal_id, tier in mapa.items():
            alvo = v.guild.get_channel(canal_id)
            if alvo is None:
                linhas.append(textos.SETUP_APLICAR_SUMICO)
                continue
            _, texto = await aplicar_visibilidade(v.cog.bot, v.guild, alvo, tier)
            linhas.append(texto)
        await interaction.followup.send("\n".join(linhas), ephemeral=True)


class SecaoVisibilidade(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.tier: Optional[str] = None
        self.add_item(SelecaoTier())
        self.add_item(SelecaoAlvoVisibilidade())
        self.add_item(BotaoAplicarVisibilidade())
        self.add_item(BotaoVoltar())

    async def construir_embed(self) -> discord.Embed:
        mapa = await self.cog.bot.banco.visibilidades(self.guild.id)
        if not mapa:
            linhas = ["*nada configurado ainda*"]
        else:
            linhas = [f"<#{canal_id}> — {config.TIERS_VISIBILIDADE.get(tier, tier)}" for canal_id, tier in mapa.items()]
        e = embed("🔒 Visibilidade", "\n".join(linhas))
        e.set_footer(
            text="1) escolha a visibilidade  2) escolha a categoria/canal  3) Aplicar permissões manda pro Discord de verdade"
        )
        return e


# ---------------------------------------------------------------- canais de publicação (fidelidade)
class SelecaoCanaisPublicacao(discord.ui.ChannelSelect):
    def __init__(self) -> None:
        super().__init__(
            placeholder="Escolha os canais de publicação (vazio = nenhum)…",
            channel_types=[
                discord.ChannelType.text,
                discord.ChannelType.news,
                discord.ChannelType.forum,
                discord.ChannelType.media,
            ],
            min_values=0,
            max_values=25,
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoPublicacoes = self.view  # type: ignore[assignment]
        valor = ",".join(str(c.id) for c in self.values) or None
        await v.cog.bot.banco.set_config(v.guild.id, "canais_publicacao", valor)
        await v.atualizar(interaction)


class SecaoPublicacoes(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        self.selecao = SelecaoCanaisPublicacao()
        self.add_item(self.selecao)
        self.add_item(BotaoVoltar())

    async def construir_embed(self) -> discord.Embed:
        valor = await self.cog.bot.banco.get_config(self.guild.id, "canais_publicacao")
        ids = [int(parte) for parte in (valor or "").split(",") if parte.isdigit()]
        # já vem marcado com o que está salvo: escolher um canal novo não apaga os outros
        self.selecao.default_values = [discord.Object(id=i) for i in ids if self.guild.get_channel(i) is not None]
        linhas = [f"📸 <#{i}>" for i in ids] or ["*nenhum canal ainda*"]
        e = embed("📸 Canais de publicação", "\n".join(linhas))
        e.set_footer(text=textos.SETUP_PUBLICACOES_RODAPE)
        return e


# ---------------------------------------------------------------- publicar
class SecaoPublicar(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(cog, dono_id, guild)
        botoes = [
            ("regras", "Regras", "📜"),
            ("verificacao", "Verificação", "🔑"),
            ("cargos", "Painel de cargos", "🎭"),
            ("tickets", "Tickets", "🎫"),
        ]
        for chave, rotulo, emoji in botoes:
            self.add_item(BotaoPublicar([chave], rotulo, emoji, discord.ButtonStyle.primary, row=0))
        vitrine = [
            ("infos", "Infos", "📖"),
            ("kitsune", "Kitsune", "🦊"),
            ("lore", "Lore", "🌙"),
            ("changelog", "Changelog", "🎞️"),
            ("comandos", "Comandos", "🤖"),
            ("duvidas", "Dúvidas", "❓"),
            ("doacoes", "Doações", "💖"),
            ("placares", "Placares", "🏆"),
            ("mural_kitsune", "Mural Kitsune", "🦊"),
            ("feedback", "Feedback", "💬"),
            ("parcerias", "Parcerias", "🤝"),
            ("pedir_parceria", "Pedir parceria", "📨"),
            ("requisitos", "Requisitos", "📋"),
        ]
        for i, (chave, rotulo, emoji) in enumerate(vitrine):
            self.add_item(BotaoPublicar([chave], rotulo, emoji, discord.ButtonStyle.secondary, row=1 + i // 5))
        self.add_item(BotaoPublicar(list(PUBLICADORES), "Publicar tudo", "🚀", discord.ButtonStyle.success, row=3))
        self.add_item(BotaoVoltar())

    async def construir_embed(self) -> discord.Embed:
        return embed(
            "📤 Publicar painéis",
            "Cada botão posta (ou **atualiza**, se já existir) a mensagem no canal configurado.\n\n"
            "📜 **Regras** → canal de regras\n🔑 **Verificação** → canal de verificação\n"
            "🎭 **Painel de cargos** → canal do painel de cargos\n🎫 **Tickets** → canal de tickets\n"
            "🤝 **Parcerias** → mural dos parceiros\n📨 **Pedir parceria** → botão que abre o pedido\n📋 **Requisitos** → requisitos para parceria",
        )


class BotaoPublicar(discord.ui.Button):
    def __init__(self, quais: list[str], rotulo: str, emoji: str, estilo: discord.ButtonStyle, row: int) -> None:
        super().__init__(label=rotulo, emoji=emoji, style=estilo, row=row)
        self.quais = quais

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoPublicar = self.view  # type: ignore[assignment]
        await interaction.response.defer(ephemeral=True, thinking=True)
        resultados = await v.cog.publicar(v.guild, self.quais)
        await interaction.followup.send("\n".join(resultados), ephemeral=True)


# ---------------------------------------------------------------- medalhas (cargo -> selo verificado nas páginas pessoais)
class ModalMedalha(discord.ui.Modal):
    def __init__(self, view: "SecaoMedalhas", cargo: discord.Role, atual: Optional[Any]) -> None:
        super().__init__(title="Nova medalha"[:45])
        self.secao, self.cargo = view, cargo
        limpo = (atual["rotulo"] if atual else re.sub(r"^[^\w]+", "", cargo.name).strip()) or cargo.name
        self.nome = discord.ui.TextInput(label="Nome da medalha", default=limpo[:40], max_length=40)
        self.emoji = discord.ui.TextInput(label="Emoji", default=(atual["emoji"] if atual else "🎖️"), max_length=8, required=False)
        self.desc = discord.ui.TextInput(label="Descrição (aparece ao passar o mouse)", default=(atual["descricao"] if atual else ""), max_length=140, required=False, style=discord.TextStyle.paragraph)
        for c in (self.nome, self.emoji, self.desc):
            self.add_item(c)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.secao.cog.bot.banco.medalha_salvar(self.secao.guild.id, self.cargo.id, self.nome.value.strip(), self.emoji.value.strip(), self.desc.value.strip())
        try:
            await interaction.response.edit_message(embed=await self.secao.construir_embed(), view=self.secao)
        except discord.HTTPException:
            await interaction.response.send_message("Medalha salva.", ephemeral=True)


class SelecaoCargoMedalha(discord.ui.RoleSelect):
    def __init__(self) -> None:
        super().__init__(placeholder="Escolha o cargo que vira medalha", min_values=1, max_values=1, row=1)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoMedalhas = self.view  # type: ignore[assignment]
        cargo = self.values[0]
        if cargo.is_default() or cargo.managed:
            await interaction.response.send_message("Esse cargo não pode ser medalha (@everyone ou cargo de bot/integração).", ephemeral=True)
            return
        atual = next((m for m in await v.cog.bot.banco.medalhas_listar(v.guild.id) if int(m["role_id"]) == cargo.id), None)
        await interaction.response.send_modal(ModalMedalha(v, cargo, atual))


class SelecaoRemoverMedalha(discord.ui.Select):
    def __init__(self, medalhas: list[Any]) -> None:
        super().__init__(placeholder="Remover uma medalha", min_values=1, max_values=1, row=2,
                         options=[discord.SelectOption(label=str(m["rotulo"])[:100], value=str(m["role_id"]), emoji=str(m["emoji"]) or None) for m in medalhas[:25]]
                         or [discord.SelectOption(label="(nenhuma medalha)", value="0")], disabled=not medalhas)

    async def callback(self, interaction: discord.Interaction) -> None:
        v: SecaoMedalhas = self.view  # type: ignore[assignment]
        await v.cog.bot.banco.medalha_remover(v.guild.id, int(self.values[0]))
        await v.recarregar(interaction)


class SecaoMedalhas(SecaoBase):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild, medalhas: Optional[list[Any]] = None) -> None:
        super().__init__(cog, dono_id, guild)
        self._medalhas = medalhas or []
        self.add_item(SelecaoCargoMedalha())
        self.add_item(SelecaoRemoverMedalha(self._medalhas))
        self.add_item(BotaoVoltar())

    async def recarregar(self, interaction: discord.Interaction) -> None:
        nova = SecaoMedalhas(self.cog, self.dono_id, self.guild, list(await self.cog.bot.banco.medalhas_listar(self.guild.id)))
        await interaction.response.edit_message(embed=await nova.construir_embed(), view=nova)

    async def construir_embed(self) -> discord.Embed:
        medalhas = list(await self.cog.bot.banco.medalhas_listar(self.guild.id))
        self._medalhas = medalhas
        linhas = []
        for m in medalhas:
            r = self.guild.get_role(int(m["role_id"]))
            linhas.append(f"{m['emoji']} **{m['rotulo']}** → {r.mention if r else '⚠️ cargo apagado'}")
        e = embed("🏅 Medalhas das páginas", "Quem **tem o cargo** ganha a medalha (verificada) na página pessoal; se perder o cargo, perde a medalha. A própria pessoa só escolhe se quer mostrar.\n\n"
                  + ("\n".join(linhas) or "*nenhuma medalha ainda*"))
        e.set_footer(text="Para criar uma nova: escolha o cargo no primeiro menu. Para mudar nome/emoji: escolha o mesmo cargo de novo.")
        return e

# ---------------------------------------------------------------- hub
class SelecaoSecao(discord.ui.Select):
    def __init__(self) -> None:
        super().__init__(
            placeholder="O que você quer configurar?",
            min_values=1,
            max_values=1,
            options=[
                discord.SelectOption(label=titulo[:100], value=chave, description=desc[:100])
                for chave, (titulo, desc) in SECOES.items()
            ],
            row=0,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        v: HubView = self.view  # type: ignore[assignment]
        await v.cog.abrir_secao(interaction, self.values[0])


class HubView(DonoView):
    def __init__(self, cog: "Configuracao", dono_id: int, guild: discord.Guild) -> None:
        super().__init__(dono_id)
        self.cog = cog
        self.guild = guild
        self.add_item(SelecaoSecao())


SECAO_CLASSES = {
    "canais": SecaoCanais,
    "cargos_base": SecaoCargosBase,
    "niveis": SecaoNiveis,
    "painel": SecaoPainel,
    "xp": SecaoXP,
    "publicar": SecaoPublicar,
    "visibilidade": SecaoVisibilidade,
    "publicacoes": SecaoPublicacoes,
    "ajustes": SecaoAjustes,
    "apelidos": SecaoApelidos,
    "seguranca": SecaoSeguranca,
    "permissoes": SecaoPermissoes,
    "medalhas": SecaoMedalhas,
}


# ============================================================================ cog
class Configuracao(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.trava_porteiro: dict[int, asyncio.Lock] = {}

    # ------------------------------------------------------------ navegação do /setup
    async def embed_hub(self, guild: discord.Guild) -> discord.Embed:
        banco = self.bot.banco
        cfg = await banco.cfg(guild.id)
        canais = sum(1 for k in config.CANAIS_CONFIG if cfg.get(f"canal_{k}"))
        base = sum(1 for k in config.CARGOS_BASE if cfg.get(f"cargo_{k}"))
        niveis = sum(len(v) for v in (await banco.cargos_por_nivel(guild.id)).values())
        grupos = sum(1 for v in (await banco.grupos_cargos(guild.id)).values() if v)
        xp = len(await banco.listar_cargos_xp(guild.id))
        vis = len(await banco.visibilidades(guild.id))
        publicacoes = len([p for p in cfg.get("canais_publicacao", "").split(",") if p.isdigit()])
        e = embed(textos.SETUP_HUB_TITULO, textos.SETUP_HUB_DESC)
        e.add_field(
            name="Situação",
            value=(
                f"📺 Canais: **{canais}/{len(config.CANAIS_CONFIG)}**\n"
                f"🎭 Cargos base: **{base}/{len(config.CARGOS_BASE)}**\n"
                f"🛡️ Cargos com nível de permissão: **{niveis}**\n"
                f"🎨 Grupos do painel de cargos: **{grupos}/{len(config.GRUPOS_CARGOS)}**\n"
                f"⭐ Cargos de nível de XP: **{xp}/{len(config.NIVEIS_XP_OPCOES)}**\n"
                f"🔒 Categorias/canais com visibilidade definida: **{vis}**\n"
                f"📸 Canais de publicação (fidelidade): **{publicacoes}**"
            ),
            inline=False,
        )
        e.set_footer(text="Dica: /configuracao mostra o que falta e as permissões que preciso.")
        return e

    async def mostrar_hub(self, interaction: discord.Interaction) -> None:
        view = HubView(self, interaction.user.id, interaction.guild)  # type: ignore[arg-type]
        await interaction.response.edit_message(embed=await self.embed_hub(interaction.guild), view=view)  # type: ignore[arg-type]

    async def abrir_secao(self, interaction: discord.Interaction, secao: str) -> None:
        view = SECAO_CLASSES[secao](self, interaction.user.id, interaction.guild)  # type: ignore[arg-type]
        await interaction.response.edit_message(embed=await view.construir_embed(), view=view)

    async def publicar(self, guild: discord.Guild, quais: list[str]) -> list[str]:
        resultados = []
        for chave in quais:
            nome_cog, metodo, rotulo = PUBLICADORES[chave]
            cog = self.bot.get_cog(nome_cog)
            if cog is None:
                resultados.append(textos.SETUP_PUBLICAR_FALTA.format(o_que=rotulo, motivo=textos.SETUP_MODULO_OFF))
                continue
            try:
                ok, info = await getattr(cog, metodo)(guild)
            except discord.HTTPException:
                log.exception("Falha ao publicar %s", chave)
                ok, info = False, textos.SETUP_ERRO_PUBLICAR
            if ok:
                resultados.append(textos.SETUP_PUBLICADO.format(o_que=rotulo, canal=info))
            else:
                resultados.append(textos.SETUP_PUBLICAR_FALTA.format(o_que=rotulo, motivo=info))
        return resultados

    # ------------------------------------------------------------ /setup
    @app_commands.command(name="setup", description="Assistente de configuração da Kiza (só admins).")
    @app_commands.guild_only()
    @exigir_nivel(3)
    async def setup(self, interaction: discord.Interaction) -> None:
        view = HubView(self, interaction.user.id, interaction.guild)  # type: ignore[arg-type]
        await interaction.response.send_message(
            embed=await self.embed_hub(interaction.guild), view=view, ephemeral=True  # type: ignore[arg-type]
        )

    # ------------------------------------------------------------ /configuracao
    @app_commands.command(name="configuracao", description="Mostra o que está configurado, o que falta e minhas permissões.")
    @app_commands.guild_only()
    @exigir_nivel(3)
    async def configuracao(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        assert guild is not None
        banco = self.bot.banco
        cfg = await banco.cfg(guild.id)
        por_nivel = await banco.cargos_por_nivel(guild.id)
        grupos = await banco.grupos_cargos(guild.id)
        cargos_xp = await banco.listar_cargos_xp(guild.id)

        def tem(chave: str) -> bool:
            return bool(cfg.get(chave))

        funcoes = [
            ("Boas-vindas e adeus", tem("canal_boas_vindas") or tem("canal_adeus"), "canal de boas-vindas/adeus"),
            ("Autorole (Visitante)", tem("cargo_visitante"), "cargo Visitante"),
            ("Regras", tem("canal_regras"), "canal de regras"),
            ("Verificação", tem("canal_verificacao") and tem("cargo_membro"), "canal de verificação + cargo Membro"),
            (
                "Painel de cargos",
                tem("canal_painel_cargos") and any(grupos.values()),
                "canal do painel + cargos nos grupos",
            ),
            ("Tickets", tem("canal_tickets") and bool(por_nivel[2] or por_nivel[3]), "canal de tickets + cargos Staff/Admin"),
            ("Logs de moderação", tem("canal_logs_mod"), "canal de logs de moderação"),
            ("Logs gerais", tem("canal_logs_gerais"), "canal de logs gerais"),
            ("Sugestões", tem("canal_sugestoes"), "canal de sugestões"),
            ("Negociações", tem("canal_negociacoes"), "fórum de negociações (/negociacoes criar-canal)"),
            ("XP, economia e jogos", tem("cargo_membro"), "cargo Membro"),
            ("Visibilidade de categorias/canais", bool(await banco.visibilidades(guild.id)), "seção Visibilidade do /setup"),
            ("Porteiro nas boas-vindas", tem("cargo_porteiro"), "cargo Porteiro (botão em Cargos base)"),
            ("Pedido de rank (Helper)", tem("cargo_helper"), "cargo Helper em Cargos base"),
            ("Publicações na fidelidade", tem("canais_publicacao"), "seção Publicações do /setup"),
        ]
        linhas = [f"{'✅' if ok else '❌'} **{nome}**" + ("" if ok else f" — falta: {falta}") for nome, ok, falta in funcoes]
        e = embed("🩺 Configuração da Kiza", None)
        e.add_field(name="Funções", value=truncar("\n".join(linhas), 1000), inline=False)

        # permissões do bot no servidor
        perms = guild.me.guild_permissions
        faltam = [nome for attr, nome in config.PERMISSOES_NECESSARIAS if not getattr(perms, attr)]
        e.add_field(
            name="Minhas permissões no servidor",
            value="✅ Todas as necessárias." if not faltam else "❌ Faltam: " + ", ".join(faltam),
            inline=False,
        )

        # permissões nos canais configurados
        problemas = []
        for chave in config.CANAIS_CONFIG:
            valor = cfg.get(f"canal_{chave}")
            if not valor:
                continue
            canal = guild.get_channel(int(valor))
            if canal is None:
                problemas.append(f"❌ {config.CANAIS_CONFIG[chave]}: o canal configurado não existe mais")
                continue
            extras = ("attach_files",) if chave in ("logs_mod", "tickets") else ()
            faltas = faltas_no_canal(canal, guild, extras)
            if faltas:
                problemas.append(f"⚠️ {canal.mention}: falta {', '.join(faltas)}")
        if problemas:
            e.add_field(name="Canais com problema", value=truncar("\n".join(problemas), 1000), inline=False)

        # hierarquia de cargos
        ids_para_gerenciar = set(grupos_id for lista in grupos.values() for grupos_id in lista)
        ids_para_gerenciar.update(role_id for _, role_id in cargos_xp)
        for chave in ("cargo_visitante", "cargo_membro", "cargo_helper"):
            if tem(chave):
                ids_para_gerenciar.add(int(cfg[chave]))
        altos = []
        for role_id in ids_para_gerenciar:
            role = guild.get_role(role_id)
            if role is None:
                altos.append(f"❌ cargo `{role_id}` não existe mais")
            elif not pode_gerenciar_cargo(guild, role):
                altos.append(f"⚠️ {role.mention}: suba o meu cargo (**{guild.me.top_role.name}**) acima dele")
        if altos:
            e.add_field(name="Hierarquia de cargos", value=truncar("\n".join(altos), 1000), inline=False)

        # o que impede /timeout, /mutar e /kick de funcionar (lido do servidor real)
        header_staff, header_helper = await ids_header(self.bot, guild.id)
        moderacao = problemas_de_moderacao(guild, mapa=await banco.mapa_niveis(guild.id), header_staff=header_staff, header_helper=header_helper, grupos=grupos_de_gatilhos())
        if moderacao:
            e.add_field(
                name="Moderação (timeout e expulsão)",
                value=truncar("\n".join(f"{'❌' if p.gravidade == 'alta' else '⚠️'} **{p.titulo}** — {p.explicacao} _{p.sugestao}_" for p in moderacao), 1000),
                inline=False,
            )

        # níveis
        if not (por_nivel[2] or por_nivel[3]):
            e.add_field(
                name="Níveis de permissão",
                value="⚠️ Nenhum cargo Staff/Admin mapeado. Por enquanto só o dono e quem tem *Administrador* mandam em mim.",
                inline=False,
            )

        # cargo Helper (dado pelo botão do tíquete Solicitar rank)
        helper = guild.get_role(int(cfg["cargo_helper"])) if tem("cargo_helper") else None
        if helper is not None:
            avisos = []
            if not any(helper.id in por_nivel[n] for n in range(config.NIVEL_HELPER, 4)):
                avisos.append(textos.SETUP_HELPER_SEM_NIVEL.format(cargo=helper.mention))
            perigosas = permissoes_perigosas(helper.permissions)
            if perigosas:
                avisos.append(textos.SETUP_HELPER_PERIGOSO.format(cargo=helper.mention, permissoes=", ".join(perigosas)))
            if avisos:
                e.add_field(name="Cargo Helper", value="\n".join(avisos), inline=False)

        e.add_field(
            name="Módulos carregados",
            value=", ".join(sorted(c.lower() for c in self.bot.cogs)) or "nenhum",
            inline=False,
        )
        e.add_field(
            name="Lembrete",
            value="As intents **Server Members** e **Message Content** precisam estar ativas no Developer Portal.",
            inline=False,
        )
        await interaction.followup.send(embed=e, ephemeral=True)

    # ------------------------------------------------------------ /ajustes
    ajustes = app_commands.Group(name="ajustes", description="Valores numéricos da Kiza neste servidor.", guild_only=True)

    async def _autocompletar_chave(self, interaction: discord.Interaction, atual: str) -> list[app_commands.Choice[str]]:
        atual = atual.lower()
        return [
            app_commands.Choice(name=f"{chave} — {dados[3]}"[:100], value=chave)
            for chave, dados in config.AJUSTES.items()
            if atual in chave or atual in dados[3].lower()
        ][:25]

    @ajustes.command(name="ver", description="Lista todos os ajustes e seus valores.")
    @exigir_nivel(3)
    async def ajustes_ver(self, interaction: discord.Interaction) -> None:
        valores = await self.bot.banco.todos_ajustes(interaction.guild_id)  # type: ignore[arg-type]
        linhas = []
        for chave, (padrao, minimo, maximo, desc) in config.AJUSTES.items():
            valor = valores[chave]
            extra = "" if valor == padrao else f" *(padrão {padrao})*"
            linhas.append(f"`{chave}` = **{valor}**{extra} — {desc}")
        partes = dividir_linhas(linhas, 3800, 3800)  # a lista passou de 4096 caracteres: manda em mais de uma mensagem
        await interaction.response.send_message(embed=embed("⚙️ Ajustes", partes[0]), ephemeral=True)
        for i, resto in enumerate(partes[1:], start=2):
            await interaction.followup.send(embed=embed(f"⚙️ Ajustes ({i})", resto), ephemeral=True)

    @ajustes.command(name="definir", description="Muda um ajuste numérico.")
    @app_commands.describe(chave="Qual ajuste", valor="Novo valor")
    @exigir_nivel(3)
    async def ajustes_definir(self, interaction: discord.Interaction, chave: str, valor: int) -> None:
        dados = config.AJUSTES.get(chave)
        if dados is None:
            await responder(interaction, textos.AJUSTE_INVALIDO)
            return
        _, minimo, maximo, _ = dados
        if chave in config.AJUSTES_SO_DONO and interaction.user.id != interaction.guild.owner_id:  # type: ignore[union-attr]
            await responder(interaction, textos.SEG_SO_DONO)
            return
        if not minimo <= valor <= maximo:
            await responder(interaction, textos.AJUSTE_FORA_FAIXA.format(chave=chave, min=minimo, max=maximo))
            return
        await self.bot.banco.definir_ajuste(interaction.guild_id, chave, valor)  # type: ignore[arg-type]
        await responder(interaction, textos.AJUSTE_SALVO.format(chave=chave, valor=valor))

    ajustes_definir.autocomplete("chave")(_autocompletar_chave)

    @ajustes.command(name="resetar", description="Volta um ajuste ao valor padrão.")
    @app_commands.describe(chave="Qual ajuste")
    @exigir_nivel(3)
    async def ajustes_resetar(self, interaction: discord.Interaction, chave: str) -> None:
        dados = config.AJUSTES.get(chave)
        if dados is None:
            await responder(interaction, textos.AJUSTE_INVALIDO)
            return
        await self.bot.banco.definir_ajuste(interaction.guild_id, chave, None)  # type: ignore[arg-type]
        await responder(interaction, textos.AJUSTE_REDEFINIDO.format(chave=chave, valor=dados[0]))

    ajustes_resetar.autocomplete("chave")(_autocompletar_chave)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Configuracao(bot))
