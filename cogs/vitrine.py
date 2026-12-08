"""Canais fixos da toca: infos, seja-um-kitsune, lore, changelog, comandos e dúvidas (FAQ).

Cada um é um painel publicado pelo /setup → Publicar painéis. Republicar edita a mensagem em vez de duplicar.
Em canais de fórum (infos/dúvidas costumam ser fórum), o painel vira um post fixado.
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import TYPE_CHECKING, Optional, Union

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos
import textos_parcerias
from utils.helpers import arquivo_banner, canal_da_funcao, com_banner, embed, formatar_moeda, formatar_seguro, marcar_ping, publicar_ou_editar, publicar_ou_editar_forum
from utils.permissoes import exigir_nivel
from utils.pix import reais

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.vitrine")

TEXTO_OU_FORUM = (discord.TextChannel, discord.ForumChannel)


PREFIXOS_ASSINATURA = ("INFOS_", "KITSUNE_", "BOOSTER_PAINEL_", "TAG_PAINEL_", "LORE_", "COMANDOS_", "DUVIDAS_", "CHANGELOG", "PINGS_", "NOVATO_")
CHAVE_ASSINATURA = "vitrine_assinatura"


class Vitrine(commands.Cog):
    grupo = app_commands.Group(name="vitrine", description="Painéis fixos do servidor (infos, Kitsune, lore, comandos, dúvidas, changelog, pings).", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.auto_sincronizar.start()

    async def cog_unload(self) -> None:
        self.auto_sincronizar.cancel()

    # ------------------------------------------------------------------ atualização automática
    async def assinatura(self, guild: discord.Guild) -> str:
        """Impressão digital do que os painéis mostram: textos, valores dos ajustes, menções de canais e a lista de pings. Mudou = republica."""
        partes: dict[str, object] = {n: getattr(textos, n) for n in sorted(dir(textos)) if n.startswith(PREFIXOS_ASSINATURA)}
        partes["_mencoes"] = await self._mencoes(guild)
        partes["_versao"] = config.VERSAO
        partes["_pings"] = [list(p) for p in config.PINGS]
        bruto = json.dumps(partes, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha1(bruto.encode("utf-8")).hexdigest()

    async def sincronizar(self, guild: discord.Guild) -> dict[str, str]:
        """Republica (edita) todos os painéis fixos. Devolve {painel: onde saiu ou o motivo de não ter saído}."""
        resultados: dict[str, str] = {}
        passos = (
            ("infos", self.publicar_infos), ("kitsune", self.publicar_kitsune), ("booster", self.publicar_booster), ("tag", self.publicar_tag), ("lore", self.publicar_lore),
            ("comandos", self.publicar_comandos), ("duvidas", self.publicar_duvidas), ("changelog", self.publicar_changelog), ("novato", self.publicar_novato),
        )
        for nome, fn in passos:
            try:
                ok, onde = await fn(guild)
            except Exception:
                log.exception("Erro ao sincronizar o painel %s", nome)
                ok, onde = False, "erro"
            resultados[nome] = onde if ok else f"não saiu: {onde}"
        pings = self.bot.get_cog("Pings")
        if pings is not None:
            try:
                ok, onde = await pings.publicar_painel(guild)  # type: ignore[attr-defined]
                resultados["pings"] = onde if ok else f"não saiu: {onde}"
            except Exception:
                log.exception("Erro ao sincronizar o painel de pings")
                resultados["pings"] = "erro"
        return resultados

    @tasks.loop(minutes=30)
    async def auto_sincronizar(self) -> None:
        """A cada 30 min (e logo depois de ligar): se o conteúdo dos painéis mudou desde a última vez, edita as mensagens do servidor."""
        for guild in list(self.bot.guilds):
            try:
                if not await self.bot.banco.ajuste(guild.id, "vitrine_auto"):
                    continue
                atual = await self.assinatura(guild)
                if await self.bot.banco.get_config(guild.id, CHAVE_ASSINATURA) == atual:
                    continue
                log.info("Conteúdo dos painéis mudou em %s: sincronizando", guild.id)
                await self.sincronizar(guild)
                await self.bot.banco.set_config(guild.id, CHAVE_ASSINATURA, atual)
            except Exception:
                log.exception("Erro na atualização automática dos painéis em %s", guild.id)

    @auto_sincronizar.before_loop
    async def _esperar_bot(self) -> None:
        await self.bot.wait_until_ready()

    @grupo.command(name="atualizar", description="(Admin) Republica agora todos os painéis fixos do servidor (edita as mensagens que já existem).")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def atualizar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        await interaction.response.defer(ephemeral=True)
        resultados = await self.sincronizar(guild)
        await self.bot.banco.set_config(guild.id, CHAVE_ASSINATURA, await self.assinatura(guild))
        linhas = [f"• **{nome}**: {onde}" for nome, onde in resultados.items()]
        await interaction.followup.send("🔄 **Painéis atualizados:**\n" + "\n".join(linhas), ephemeral=True)

    async def _mencoes(self, guild: discord.Guild) -> dict[str, str]:
        """Valores para os {campos} dos textos: menções dos canais (ou um nome genérico) e a moeda."""
        nomes = {
            "regras": ("regras", "regras"),
            "cargos": ("painel_cargos", "canal de cargos"),
            "chat": ("chat", "chat"),
            "tickets": ("tickets", "canal de tíquetes"),
            "duvidas": ("duvidas", "canal de dúvidas"),
        }
        valores = {"moeda": config.MOEDA_NOME, "sugestor": f"<@&{config.CARGO_SUGESTOR_ID}>"}
        # preços do apoio por PIX (os ajustes do servidor, em reais)
        valores["kitsune_preco"] = reais(await self.bot.banco.ajuste(guild.id, "kitsune_preco") * 100)
        valores["doacao_min"] = reais(await self.bot.banco.ajuste(guild.id, "doacao_min") * 100)
        preco = await self.bot.banco.ajuste(guild.id, "kitsune_preco")
        for n in config.KITSUNE_MESES:
            valores[f"kitsune_{n}m"] = reais(n * preco * 100)
        pct = await self.bot.banco.ajuste(guild.id, "kitsune_xp_pct")
        valores["kitsune_xp"] = f"{(100 + pct) / 100:g}x".replace(".", ",")
        for campo, (chave, generico) in nomes.items():
            canal = await canal_da_funcao(self.bot, guild, chave, TEXTO_OU_FORUM)
            valores[campo] = canal.mention if canal else f"**{generico}**"
        # canais da ponte com o Minecraft: o do /setup ou o padrão de config.MC_CANAIS_PADRAO
        for campo, chave in (("login", "mc_login"), ("ip", "mc_ip")):
            canal_id = await self.bot.banco.get_config_int(guild.id, f"canal_{chave}") or config.MC_CANAIS_PADRAO.get(chave)
            valores[campo] = f"<#{canal_id}>" if canal_id else f"**{campo}**"
        canal_pings = await canal_da_funcao(self.bot, guild, "pings")
        valores["pings"] = canal_pings.mention if canal_pings else "**o canal de pings**"
        dias = await self.bot.banco.ajuste(guild.id, "novato_dias")
        valores["novato_prazo"] = f"{dias} dia" if dias == 1 else f"{dias} dias"
        valores["ping_caudas"] = formatar_moeda(await self.bot.banco.ajuste(guild.id, "ping_daily_caudas"))
        valores["ping_xp"] = str(await self.bot.banco.ajuste(guild.id, "ping_daily_xp"))
        canal_doacoes = await canal_da_funcao(self.bot, guild, "doacoes")
        valores["doacoes"] = canal_doacoes.mention if canal_doacoes else "**o canal de doações**"
        return valores

    @staticmethod
    def _montar(titulo: str, desc: str, campos: list[tuple[str, str]], rodape: str, valores: dict[str, str]) -> discord.Embed:
        e = embed(titulo, desc.format(**valores))
        for nome, valor in campos:
            e.add_field(name=nome.format(**valores), value=valor.format(**valores), inline=False)
        if rodape:
            e.set_footer(text=rodape)
        return e

    async def _publicar(
        self,
        guild: discord.Guild,
        chave: str,
        e: discord.Embed,
        *,
        titulo_post: str = "",
        aceita_forum: bool = False,
        view: Optional[discord.ui.View] = None,
        extras: tuple[str, ...] = (),
    ) -> tuple[bool, str]:
        tipos = TEXTO_OU_FORUM if aceita_forum else (discord.TextChannel,)
        canal: Union[discord.TextChannel, discord.ForumChannel, None] = await canal_da_funcao(self.bot, guild, chave, tipos)
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        embeds, arquivos = com_banner(chave, [e])
        for nome in extras:  # imagens extras (embeds só com imagem) depois do texto; sem o arquivo, publica sem elas
            extra = arquivo_banner(nome)
            if extra is not None:
                img = discord.Embed(color=e.color)
                img.set_image(url=f"attachment://{extra.filename}")
                embeds.append(img)
                arquivos.append(extra)
        try:
            if isinstance(canal, discord.ForumChannel):
                post = await publicar_ou_editar_forum(
                    self.bot, guild, canal, chave, titulo_post or e.title or chave, embeds=embeds, arquivos=arquivos
                )
                return True, post.mention
            await publicar_ou_editar(self.bot, guild, canal, chave, embeds=embeds, arquivos=arquivos, view=view)
        except discord.HTTPException:
            log.warning("Falha ao publicar %s", chave, exc_info=True)
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    # ------------------------------------------------------------------ publicadores (usados pelo /setup)
    async def publicar_infos(self, guild: discord.Guild) -> tuple[bool, str]:
        v = await self._mencoes(guild)
        e = self._montar(textos.INFOS_TITULO, textos.INFOS_DESC, textos.INFOS_CAMPOS, textos.INFOS_RODAPE, v)
        return await self._publicar(guild, "infos", e, titulo_post=textos.INFOS_POST, aceita_forum=True)

    async def publicar_kitsune(self, guild: discord.Guild) -> tuple[bool, str]:
        v = await self._mencoes(guild)
        e = self._montar(textos.KITSUNE_TITULO, textos.KITSUNE_DESC, textos.KITSUNE_CAMPOS, textos.KITSUNE_RODAPE, v)
        cargo_id = await self.bot.banco.get_config_int(guild.id, "cargo_kitsune")
        cargo = guild.get_role(cargo_id) if cargo_id else None
        if cargo is not None:
            e.color = cargo.color if cargo.color.value else e.color
        apoio = self.bot.get_cog("Apoio")  # os botões de compra por PIX (cogs/apoio.py), se o cog estiver carregado
        view = apoio.view_painel() if apoio is not None else None  # type: ignore[attr-defined]
        return await self._publicar(guild, "kitsune", e, view=view)

    async def publicar_booster(self, guild: discord.Guild) -> tuple[bool, str]:
        """Painel dos Boosters, no mesmo canal do painel do Kitsune (seja-um-kitsune)."""
        canal = guild.get_channel(config.CANAL_SEJA_KITSUNE_ID)
        if not isinstance(canal, discord.TextChannel):
            canal = await canal_da_funcao(self.bot, guild, "kitsune")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        e = self._montar(textos.BOOSTER_PAINEL_TITULO, textos.BOOSTER_PAINEL_DESC, textos.BOOSTER_PAINEL_CAMPOS, textos.BOOSTER_PAINEL_RODAPE, {})
        e.color = discord.Color(0xFF7EB6)
        try:
            await publicar_ou_editar(self.bot, guild, canal, "booster", embeds=[e])
        except discord.HTTPException:
            log.warning("Falha ao publicar o painel dos boosters", exc_info=True)
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    async def publicar_tag(self, guild: discord.Guild) -> tuple[bool, str]:
        """Aviso da Tag da Toca (cargo Gaturno e presente), no canal seja-um-kitsune, com o botão que abre a conferência."""
        canal = guild.get_channel(config.CANAL_SEJA_KITSUNE_ID)
        if not isinstance(canal, discord.TextChannel):
            canal = await canal_da_funcao(self.bot, guild, "kitsune")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        from cogs.tag_servidor import NOME_CARGO, PainelTagView  # import aqui: o painel e o botão moram no cog da tag

        cog_tag = self.bot.get_cog("TagServidor")
        cargo = await cog_tag._cargo(guild, criar=True) if cog_tag is not None else None  # type: ignore[attr-defined]  # garante o cargo para poder marcá-lo
        mencao = cargo.mention if cargo is not None else f"**{NOME_CARGO}**"  # @cargo no embed aparece como etiqueta colorida (e não notifica ninguém)
        e = self._montar(textos.TAG_PAINEL_TITULO, textos.TAG_PAINEL_DESC, textos.TAG_PAINEL_CAMPOS, textos.TAG_PAINEL_RODAPE, {"cargo": mencao})
        e.color = discord.Color(0xB8BEC8)

        try:
            await publicar_ou_editar(self.bot, guild, canal, "tag_servidor", embeds=[e], view=PainelTagView())
        except discord.HTTPException:
            log.warning("Falha ao publicar o aviso da tag", exc_info=True)
            return False, textos.SETUP_ERRO_PUBLICAR
        return True, canal.mention

    async def publicar_lore(self, guild: discord.Guild) -> tuple[bool, str]:
        e = self._montar(textos.LORE_TITULO, "", textos.LORE_CAPITULOS, textos.LORE_RODAPE, {})
        return await self._publicar(guild, "lore", e)

    async def publicar_novato(self, guild: discord.Guild) -> tuple[bool, str]:
        v = await self._mencoes(guild)
        e = self._montar(textos.NOVATO_TITULO, textos.NOVATO_DESC, textos.NOVATO_CAMPOS, textos.NOVATO_RODAPE, v)
        return await self._publicar(guild, "novato", e)

    async def publicar_comandos(self, guild: discord.Guild) -> tuple[bool, str]:
        v = await self._mencoes(guild)
        e = self._montar(textos.COMANDOS_TITULO, textos.COMANDOS_DESC, textos.COMANDOS_CAMPOS, textos.COMANDOS_RODAPE, v)
        return await self._publicar(guild, "comandos", e)

    # ------------------------------------------------------------------ painéis de parceria (textos em textos_parcerias.py, sem IA)
    async def publicar_parcerias(self, guild: discord.Guild) -> tuple[bool, str]:
        """Painel de abertura do canal: o que é Normal e Mega. Cada parceiro ativo tem o PRÓPRIO post logo abaixo (cogs/parcerias_portal.py,
        com renovação), então aqui não há mais lista. Republicar edita esta mensagem."""
        desc = textos_parcerias.renderizar("PAINEL_PARCERIAS_DESC")
        e = embed(textos_parcerias.renderizar("PAINEL_PARCERIAS_TITULO"), desc[:4000])
        return await self._publicar(guild, "parcerias", e, extras=("parcerias_modalidades",))

    async def publicar_pedir_parceria(self, guild: discord.Guild) -> tuple[bool, str]:
        if await self.bot.banco.ajuste(guild.id, "parceria_via_anubis"):  # parceria é tratada na ANÚBIS: o canal só direciona para lá
            from cogs.atendimento_anubis import aviso_parceria

            canal = await canal_da_funcao(self.bot, guild, "pedir_parceria")
            if canal is None:
                return False, textos.SETUP_SEM_CANAL
            e, v = aviso_parceria()
            try:
                await publicar_ou_editar(self.bot, guild, canal, "pedir_parceria", embeds=[e], view=v)
            except discord.HTTPException:
                log.warning("Falha ao publicar o aviso de parceria", exc_info=True)
                return False, textos.SETUP_ERRO_PUBLICAR
            return True, canal.mention
        cog = self.bot.get_cog("Parcerias")
        view = cog.view_pedir() if cog is not None else None  # type: ignore[attr-defined]
        e = embed(textos_parcerias.renderizar("PAINEL_PEDIR_TITULO"), textos_parcerias.renderizar("PAINEL_PEDIR_DESC"))
        return await self._publicar(guild, "pedir_parceria", e, view=view, extras=("parcerias_passos",))

    async def publicar_requisitos(self, guild: discord.Guild) -> tuple[bool, str]:
        if await self.bot.banco.ajuste(guild.id, "parceria_via_anubis"):
            canal_req = await canal_da_funcao(self.bot, guild, "requisitos")
            canal_pedir = await canal_da_funcao(self.bot, guild, "pedir_parceria")
            if canal_req is not None and canal_pedir is not None and canal_req.id == canal_pedir.id:
                return True, canal_req.mention  # mesmo canal do aviso da ANÚBIS: não repõe os requisitos antigos por cima
        a = {k: await self.bot.banco.ajuste(guild.id, f"parceria_{k}") for k in ("normal_membros", "normal_dias", "mega_membros", "mega_dias", "mega_max")}
        r = textos_parcerias.renderizar
        e = embed(r("PAINEL_REQUISITOS_TITULO"), r("PAINEL_REQUISITOS_INTRO"))
        e.add_field(name="🤝 Parceria: o que você ganha", value=r("PAINEL_REQUISITOS_GANHA_NORMAL"), inline=False)
        e.add_field(name="⭐ Mega Parceria: o que você ganha", value=r("PAINEL_REQUISITOS_GANHA_MEGA"), inline=False)
        e.add_field(name="📋 O que a gente pede", value=r("PAINEL_REQUISITOS_DESC", **a), inline=False)
        e.add_field(name="🚫 O que fica de fora", value=r("PAINEL_REQUISITOS_VETOS"), inline=False)
        e.add_field(name="🔁 O que esperamos de você", value=r("PAINEL_REQUISITOS_ESPERAMOS"), inline=False)
        e.add_field(name="🧭 Como funciona", value=r("PAINEL_REQUISITOS_PASSOS"), inline=False)
        e.add_field(name="❓ Dúvidas rápidas", value=r("PAINEL_REQUISITOS_DUVIDAS"), inline=False)
        return await self._publicar(guild, "requisitos", e, extras=("requisitos_tabela",))

    async def publicar_duvidas(self, guild: discord.Guild) -> tuple[bool, str]:
        v = await self._mencoes(guild)
        e = self._montar(textos.DUVIDAS_TITULO, textos.DUVIDAS_DESC, textos.DUVIDAS_CAMPOS, "", v)
        return await self._publicar(guild, "duvidas", e, titulo_post=textos.DUVIDAS_POST, aceita_forum=True)

    async def publicar_changelog(self, guild: discord.Guild) -> tuple[bool, str]:
        """Uma mensagem por versão, da mais antiga para a mais nova (a mais nova fica embaixo)."""
        canal = await canal_da_funcao(self.bot, guild, "changelog")
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        valores = {"moeda": config.MOEDA_NOME, "sugestor": f"<@&{config.CARGO_SUGESTOR_ID}>"}
        # marca SÓ quem ligou o ping do changelog (nunca o cargo Membro nem @everyone), escondido no spoiler
        cargo, mencoes = await marcar_ping(self.bot, guild, "changelog_discord")
        aviso = f"|| {cargo.mention} ||" if cargo else None
        total = len(textos.CHANGELOG)
        for i, (versao, titulo, itens) in enumerate(reversed(textos.CHANGELOG)):
            try:
                e = embed(
                    textos.CHANGELOG_TITULO.format(versao=versao, titulo=titulo),
                    "\n".join(f"• {formatar_seguro(item, valores)}" for item in itens),
                )
            except Exception:  # uma versão com texto ruim não pode travar as seguintes (foi o que escondeu tudo depois da 1.33.1)
                log.exception("Erro ao montar o changelog %s", versao)
                continue
            # banner só na primeira mensagem do canal, para não repetir a mesma imagem em toda versão
            embeds, arquivos = com_banner("changelog", [e]) if i == 0 else ([e], [])
            try:
                await publicar_ou_editar(
                    self.bot, guild, canal, f"changelog_{versao}", embeds=embeds, arquivos=arquivos, content=aviso,
                    # só a versão mais nova (mensagem nova) notifica; as outras só mostram a marcação
                    mencoes=mencoes if cargo and i == total - 1 else None,
                )
            except discord.HTTPException:
                log.warning("Falha ao publicar changelog %s", versao, exc_info=True)
                return False, textos.SETUP_ERRO_PUBLICAR
            except Exception:  # uma versão com problema não pode travar as seguintes (foi o que escondeu tudo depois da 1.33.1)
                log.exception("Erro ao montar o changelog %s", versao)
        # novidades do Minecraft: vão para o canal de updates do jogo (do /setup, ou o padrão), da mais antiga para a mais nova
        canal_mc = await canal_da_funcao(self.bot, guild, "changelog_mc")
        if canal_mc is None:
            alvo = guild.get_channel(config.CANAL_UPDATES_MC_ID)
            canal_mc = alvo if isinstance(alvo, discord.TextChannel) else canal
        cargo_mc, mencoes_mc = await marcar_ping(self.bot, guild, "changelog_mine")
        aviso_mc = f"|| {cargo_mc.mention} ||" if cargo_mc else None
        total_mc = len(textos.CHANGELOG_MC)
        for j, (chave, titulo, texto) in enumerate(reversed(textos.CHANGELOG_MC)):
            try:
                await publicar_ou_editar(
                    self.bot, guild, canal_mc, f"changelog_{chave}", embeds=[embed(titulo, texto)], content=aviso_mc,
                    mencoes=mencoes_mc if cargo_mc and j == total_mc - 1 else None,  # só a mais nova notifica
                )
            except discord.HTTPException:
                log.warning("Falha ao publicar changelog %s", chave, exc_info=True)
                return False, textos.SETUP_ERRO_PUBLICAR
            except Exception:
                log.exception("Erro ao montar o changelog %s", chave)
        if canal_mc.id != canal.id:
            return True, f"{canal.mention} e {canal_mc.mention}"
        return True, canal.mention


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Vitrine(bot))
