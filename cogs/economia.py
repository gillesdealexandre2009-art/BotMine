"""Economia: /daily /saldo /perfil /pagar e o grupo administrativo /economia-admin."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
import logging
from io import BytesIO
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos
import textos_perfil as TP
from cogs.info import coletar as coletar_info
from cogs.info import resumo_para_perfil
from utils.cartao_perfil import renderizar_cartao_perfil
from utils.helpers import formatar_moeda, formatar_numero, hoje_e_ontem, nivel_por_xp, rank_do_nivel, responder
from utils.permissoes import checar_membro, eh_kitsune, eh_membro, exigir_nivel

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

# Tons de madeira do cartão de perfil que a pessoa pode escolher no Ateliê (RGB misturado por cima das tábuas).
TONS_CARTAO = {"noite": (38, 52, 96), "sakura": (150, 70, 96), "floresta": (44, 92, 60), "mar": (30, 96, 110), "ameixa": (96, 56, 116), "ouro": (150, 112, 40)}
log = logging.getLogger("kiza.economia")


class Economia(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ daily
    @app_commands.command(name="daily", description="Resgate sua recompensa diária.")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 5.0)
    async def daily(self, interaction: discord.Interaction) -> None:
        jornada = self.bot.get_cog("Jornada")
        if jornada is not None:  # a Jornada Vulpus é a tela do /daily; o botão Resgatar faz também o daily de Caudas (resgatar_caudas, abaixo)
            await jornada.abrir(interaction)
            return
        guild, membro = interaction.guild, interaction.user
        assert guild is not None and isinstance(membro, discord.Member)
        texto = await self.resgatar_caudas(guild, membro)
        if texto is None:
            await responder(interaction, textos.DAILY_JA)
            return
        await interaction.response.send_message(texto)

    async def resgatar_caudas(self, guild: discord.Guild, membro: discord.Member) -> Optional[str]:
        """O resgate diário de CAUDAS (sequência própria, como sempre foi). Devolve o texto pronto, ou None se já resgatou hoje."""
        r = await self.resgatar_caudas_info(guild, membro)
        return r[1] if r else None

    async def resgatar_caudas_info(self, guild: discord.Guild, membro: discord.Member) -> Optional[tuple[dict[str, int], str]]:
        """Mesmo resgate, devolvendo também os números ({valor, streak, saldo}) para quem precisa deles (a Aventura do site). None se já resgatou hoje."""
        banco = self.bot.banco
        hoje, ontem = hoje_e_ontem()
        bonus = await banco.ajuste(guild.id, "kitsune_daily_pct") if await eh_kitsune(self.bot, membro) else 0
        resultado = await banco.resgatar_daily(
            guild.id,
            membro.id,
            hoje,
            ontem,
            base=await banco.ajuste(guild.id, "daily_base"),
            passo=await banco.ajuste(guild.id, "daily_passo"),
            streak_max=await banco.ajuste(guild.id, "daily_streak_max"),
            bonus_pct=bonus,
        )
        if resultado is None:
            return None
        texto = textos.DAILY_OK.format(
            valor=formatar_moeda(resultado["valor"]),
            streak=resultado["streak"],
            saldo=formatar_moeda(resultado["saldo"]),
        )
        if bonus > 0:
            texto += textos.DAILY_BONUS_KITSUNE
        pings = self.bot.get_cog("Pings")
        if pings is not None:
            try:
                extra = await pings.aplicar_bonus_daily(guild, membro, "dc", hoje)  # type: ignore[attr-defined]
                if extra is not None:
                    texto += textos.DAILY_PINGS.format(n=extra["n"], caudas=formatar_moeda(extra["caudas"]), xp=extra["xp"])
                else:
                    texto += await pings.dica_sem_pings(guild, membro)  # type: ignore[attr-defined]
            except Exception:
                log.exception("Erro no bônus de pings do /daily")
        return resultado, texto

    # ------------------------------------------------------------------ saldo / perfil
    @app_commands.command(name="saldo", description="Mostra seu saldo (ou de outra pessoa).")
    @app_commands.guild_only()
    @app_commands.describe(membro="De quem (padrão: você)")
    @app_commands.checks.cooldown(1, 3.0)
    async def saldo(self, interaction: discord.Interaction, membro: Optional[discord.Member] = None) -> None:
        alvo = membro or interaction.user
        assert interaction.guild_id is not None
        valor = await self.bot.banco.saldo(interaction.guild_id, alvo.id)
        await interaction.response.send_message(
            textos.SALDO_TEXTO.format(emoji=config.MOEDA_EMOJI, nome=alvo.display_name, saldo=formatar_moeda(valor)),
            ephemeral=True,
        )

    @app_commands.command(name="perfil", description="Mostra o perfil de alguém.")
    @app_commands.guild_only()
    @app_commands.describe(membro="De quem (padrão: você)")
    @app_commands.checks.cooldown(1, 5.0)
    async def perfil(self, interaction: discord.Interaction, membro: Optional[discord.Member] = None) -> None:
        alvo = membro or interaction.user
        assert interaction.guild is not None and isinstance(alvo, discord.Member)
        await interaction.response.defer(thinking=True)
        png = await self.cartao_png(interaction.guild, alvo, interaction.user.id)
        arquivo = discord.File(BytesIO(png), filename="perfil-kiza.png")
        cartao = discord.Embed(color=config.COR_PRINCIPAL)
        cartao.set_image(url="attachment://perfil-kiza.png")
        await interaction.followup.send(embed=cartao, file=arquivo)

    async def cartao_png(self, guild: discord.Guild, alvo: discord.Member, solicitante_id: int, *, cfg: Optional[dict] = None, visual: Optional[dict] = None) -> bytes:
        """PNG do cartão de perfil de `alvo`. `cfg` (frase e o que mostrar) e `visual` (cor do nome, cena e tom) opcionais servem para PRÉVIAS do Ateliê."""
        ctx = SimpleNamespace(guild=guild, user=SimpleNamespace(id=solicitante_id))
        perfil = await self.bot.banco.obter_perfil(guild.id, alvo.id)
        nivel, dentro, necessario = nivel_por_xp(perfil["xp"])
        _, rank = rank_do_nivel(nivel)
        kitsune = await eh_kitsune(self.bot, alvo)
        titulo_cartao = f"Kitsune · {rank}" if kitsune else rank

        vinculo = await self.bot.banco.mc_vinculo_de_usuario(guild.id, alvo.id)
        duelo = None
        abates = None
        if vinculo is not None:  # o jogo continua sendo a fonte da verdade dos duelos e dos abates.
            duelo = await self.bot.banco.duelo_de_jogador(
                guild.id, str(vinculo["mc_id"]), str(vinculo["mc_nome"])
            )
            abates = await self.bot.banco.abates_de(guild.id, str(vinculo["mc_nome"]))
            if abates is not None and not abates["kills"] and not abates["mortes"]:
                abates = None

        dupla = None
        if perfil["casado_com"]:
            parceiro = guild.get_member(int(perfil["casado_com"]))
            dupla = parceiro.display_name if parceiro is not None else "Membro da toca"

        # o que a pessoa escolheu mostrar (/perfilconfig), o Instagram aprovado pela equipe e o tempo de jogo (o que o /info mostra)
        cfg = cfg if cfg is not None else await self.bot.banco.perfil_config_obter(guild.id, alvo.id)
        vinc_insta = await self.bot.banco.insta_vinculo(guild.id, alvo.id)
        instagram = vinc_insta["usuario"] if vinc_insta and vinc_insta["estado"] == "aprovado" and cfg["mostrar_instagram"] else None
        jogo, jogo_msg = await self._jogo_do_perfil(ctx, alvo, cfg["mostrar_jogo"])
        mortes = None
        if vinculo is not None:  # mortes em geral (qualquer causa), do jogo
            m = await self.bot.banco.mc_mortes_de(guild.id, str(vinculo["mc_nome"]))
            if m is not None:
                mortes = TP.linha_mortes(m["total"], m["comum"], m["comum_n"])

        try:
            avatar_bytes = await alvo.display_avatar.with_static_format("png").with_size(512).read()
        except (discord.HTTPException, OSError, asyncio.TimeoutError):
            log.warning("Não consegui baixar o avatar de %s para o cartão de perfil", alvo.id)
            avatar_bytes = None

        visual = visual if visual is not None else await self.bot.banco.perfil_visual_obter(guild.id, alvo.id)
        tinta = TONS_CARTAO.get(visual.get("tom", ""))
        return await asyncio.to_thread(
            renderizar_cartao_perfil,
            nome=alvo.display_name,
            titulo=titulo_cartao,
            saldo=int(perfil["saldo"]),
            nivel=nivel,
            xp_total=int(perfil["xp"]),
            sequencia=int(perfil["daily_streak"]),
            duelo=dict(duelo) if duelo is not None else None,
            dupla=dupla,
            pvp=dict(abates) if abates is not None else None,
            avatar_bytes=avatar_bytes,
            kitsune=kitsune,
            xp_nivel=(dentro, necessario),
            moeda=config.MOEDA_NOME,
            bio=cfg["bio"] or None,
            instagram=instagram,
            jogo=jogo,
            jogo_msg=jogo_msg,
            mortes=mortes,
            cor_nome=visual.get("cor_nome") or None,
            cena=visual.get("cena") or None,
            tinta=tinta,
        )

    async def _jogo_do_perfil(self, interaction: discord.Interaction, alvo: discord.Member, mostrar: int) -> tuple[Optional[dict], Optional[str]]:
        """(jogo, mensagem no lugar dele). Respeita a escolha da pessoa e a privacidade do site (quem é privado só se vê por inteiro)."""
        assert interaction.guild is not None
        voce = alvo.id == interaction.user.id
        if not mostrar:
            return None, TP.JOGO_OCULTO.format(nome=alvo.display_name)
        try:
            dados = await coletar_info(self.bot.banco, interaction.guild.id, alvo.id)
        except Exception:  # o cartão nunca deixa de sair por causa disso
            log.exception("Não consegui juntar o tempo de jogo para o /perfil")
            return None, None
        if dados["privado"] and not voce:
            return None, TP.JOGO_PRIVADO.format(nome=alvo.display_name)
        if dados["vinculo"] is None:
            return None, TP.JOGO_SEM_VINCULO_VOCE if voce else TP.JOGO_SEM_VINCULO_ELE.format(nome=alvo.display_name)
        resumo = resumo_para_perfil(dados)
        if resumo is None:
            return None, TP.JOGO_SEM_TEMPO.format(nick=dados["nick"])
        return resumo, None

    # ------------------------------------------------------------------ pagar
    @app_commands.command(name="pagar", description="Envie moedas para outra pessoa.")
    @app_commands.guild_only()
    @app_commands.describe(membro="Quem recebe", valor="Quanto")
    @app_commands.checks.cooldown(1, 10.0)
    async def pagar(
        self, interaction: discord.Interaction, membro: discord.Member, valor: app_commands.Range[int, 1, 1000000]
    ) -> None:
        guild, autor = interaction.guild, interaction.user
        assert guild is not None
        if membro.bot or membro.id == autor.id:
            await responder(interaction, textos.PAGAR_INVALIDO)
            return
        maximo = await self.bot.banco.ajuste(guild.id, "pagar_max")
        if valor > maximo:
            await responder(interaction, textos.PAGAR_LIMITE.format(max=formatar_moeda(maximo)))
            return
        if not await eh_membro(self.bot, membro):
            await responder(interaction, textos.PAGAR_DESTINO_NAO_MEMBRO)
            return
        if await self.bot.banco.transferir(guild.id, autor.id, membro.id, valor) is None:
            await responder(interaction, textos.PAGAR_SEM_SALDO)
            return
        await interaction.response.send_message(
            textos.PAGAR_OK.format(de=autor.mention, para=membro.mention, valor=formatar_moeda(valor)),
            allowed_mentions=discord.AllowedMentions(users=[membro]),
        )

    # ------------------------------------------------------------------ administração
    admin = app_commands.Group(name="economia-admin", description="Ajustes administrativos da economia.", guild_only=True)

    @admin.command(name="dar", description="Dá moedas a alguém.")
    @app_commands.describe(membro="Quem", valor="Quanto")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def admin_dar(
        self, interaction: discord.Interaction, membro: discord.Member, valor: app_commands.Range[int, 1, 10000000]
    ) -> None:
        _, saldo = await self.bot.banco.admin_ajustar(interaction.guild_id, membro.id, valor, interaction.user.id)  # type: ignore[arg-type]
        await responder(
            interaction,
            textos.ECON_ADMIN_DAR.format(valor=formatar_moeda(valor), alvo=membro.mention, saldo=formatar_moeda(saldo)),
        )

    @admin.command(name="tirar", description="Tira moedas de alguém (nunca deixa negativo).")
    @app_commands.describe(membro="De quem", valor="Quanto")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def admin_tirar(
        self, interaction: discord.Interaction, membro: discord.Member, valor: app_commands.Range[int, 1, 10000000]
    ) -> None:
        aplicado, saldo = await self.bot.banco.admin_ajustar(
            interaction.guild_id, membro.id, -valor, interaction.user.id  # type: ignore[arg-type]
        )
        await responder(
            interaction,
            textos.ECON_ADMIN_TIRAR.format(
                valor=formatar_moeda(-aplicado), alvo=membro.mention, saldo=formatar_moeda(saldo)
            ),
        )

    @admin.command(name="xp-definir", description="Define o XP total de alguém.")
    @app_commands.describe(membro="Quem", xp="XP total")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def admin_xp(
        self, interaction: discord.Interaction, membro: discord.Member, xp: app_commands.Range[int, 0, 100000000]
    ) -> None:
        novo = await self.bot.banco.definir_xp(interaction.guild_id, membro.id, xp)  # type: ignore[arg-type]
        nivel = nivel_por_xp(novo)[0]
        cog = self.bot.get_cog("XP")
        if cog is not None:
            await cog.aplicar_cargo_nivel(membro, nivel)  # type: ignore[attr-defined]
        await responder(interaction, textos.XP_ADMIN_OK.format(alvo=membro.mention, xp=formatar_numero(novo), nivel=nivel))


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Economia(bot))
