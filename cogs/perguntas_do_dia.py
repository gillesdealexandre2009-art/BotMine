"""Perguntas do dia: 1 ou 2 por dia, no canal que o admin escolheu no Painel da Kiza, com botões. DESLIGADO por padrão; sem IA e sem custo.

Só guarda o id de quem votou e a opção (para contar e deixar mudar o voto). Respeita o horário de silêncio. Se a Kiza não puder falar no canal, ela só registra no log e segue (nunca insiste).
"""
from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands, tasks

from utils import perguntas as PG
from utils.parcerias import FUSO
from utils.views import BaseView

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)
EDITAR_A_CADA_S = 15  # a mensagem com os totais é atualizada no máximo 1x a cada 15 s


class ViewVotar(BaseView):
    """4 botões persistentes (kiza:perg:0 a 3); cada mensagem usa só os primeiros N, pelo número de opções da pergunta."""

    def __init__(self, opcoes: Optional[tuple[str, ...]] = None) -> None:
        super().__init__(timeout=None)
        self.clear_items()
        for i in range(PG.MAX_OPCOES):
            rotulo = opcoes[i] if opcoes and i < len(opcoes) else f"Opção {i + 1}"
            if opcoes is not None and i >= len(opcoes):
                break
            b = discord.ui.Button(label=rotulo[:80], style=discord.ButtonStyle.secondary, custom_id=f"kiza:perg:{i}")
            b.callback = self._callback(i)
            self.add_item(b)

    @staticmethod
    def _callback(i: int):
        async def cb(interaction: discord.Interaction) -> None:
            cog = interaction.client.get_cog("PerguntasDoDia")
            if cog is not None:
                await cog.votar(interaction, i)

        return cb


class PerguntasDoDia(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._editado: dict[int, float] = {}

    async def cog_load(self) -> None:
        self.bot.add_view(ViewVotar())
        self.rodada.start()

    async def cog_unload(self) -> None:
        self.rodada.cancel()

    # ------------------------------------------------------------------ envio
    @staticmethod
    def _dia_e_hora() -> tuple[str, int]:
        agora = datetime.now(FUSO)
        return agora.strftime("%Y-%m-%d"), agora.hour

    def _embed(self, indice: int, contagem: Optional[list[int]] = None) -> discord.Embed:
        tema, texto, opcoes = PG.BANCO[indice]
        e = discord.Embed(title="❓ Pergunta do dia", description=f"**{texto}**", color=0xE5731C)
        if contagem is not None and sum(contagem):
            total = sum(contagem)
            e.add_field(name="Como está", value="\n".join(f"{PG.barra(c, total)} {o} · **{c}**" for o, c in zip(opcoes, contagem)), inline=False)
        e.set_footer(text="Vote nos botões (dá para trocar o voto). Só guardo o seu id e a opção.")
        return e

    async def enviar_uma(self, guild: discord.Guild, cfg: dict[str, Any], dia: str) -> Optional[int]:
        canal = guild.get_channel(int(cfg.get("canal_id") or 0))
        if canal is None or not hasattr(canal, "send"):
            return None
        banco = self.bot.banco
        indice = PG.escolher(await banco.perguntas_usadas(guild.id), None)
        _t, _q, opcoes = PG.BANCO[indice]
        try:
            msg = await canal.send(embed=self._embed(indice), view=ViewVotar(opcoes), allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Pergunta do dia: não consegui enviar em %s", guild.id, exc_info=True)
            return None
        await banco.pergunta_registrar_envio(guild.id, dia, indice, msg.id)
        return msg.id

    async def rodar_uma_vez(self, agora_brt: Optional[tuple[str, int]] = None) -> int:
        """Confere cada servidor com o módulo ligado: se chegou a hora de uma pergunta do dia e ainda não saiu, envia. Devolve quantas saíram."""
        dia, hora = agora_brt or self._dia_e_hora()
        banco = self.bot.banco
        enviadas = 0
        for guild in self.bot.todas_guilds:
            if not await banco.kiza_modulo_ligado(guild.id, "perguntas"):
                continue
            cfg = await banco.kiza_modulo_config(guild.id, "perguntas") or {}
            horas = PG.horas_alvo(guild.id, dia, int(cfg.get("silencio_ini", 22)), int(cfg.get("silencio_fim", 8)), int(cfg.get("por_dia", 1)))
            ja = await banco.perguntas_do_dia(guild.id, dia)
            devidas = sum(1 for h in horas if h <= hora)  # quantas já deveriam ter saído até agora
            if ja < devidas and not PG.em_silencio(hora, int(cfg.get("silencio_ini", 22)), int(cfg.get("silencio_fim", 8))):
                if await self.enviar_uma(guild, cfg, dia):
                    enviadas += 1
        return enviadas

    @tasks.loop(minutes=10)
    async def rodada(self) -> None:
        try:
            await self.rodar_uma_vez()
        except Exception:
            log.exception("Erro nas perguntas do dia")

    @rodada.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ votos
    async def votar(self, interaction: discord.Interaction, opcao: int) -> None:
        if interaction.guild is None or interaction.message is None:
            return
        banco = self.bot.banco
        linha = await banco.pergunta_da_mensagem(interaction.guild.id, interaction.message.id)
        if linha is None:
            await interaction.response.send_message("Essa pergunta já não está valendo.", ephemeral=True)
            return
        _t, _q, opcoes = PG.BANCO[int(linha["pergunta"])]
        if not 0 <= opcao < len(opcoes):
            await interaction.response.send_message("Opção inválida.", ephemeral=True)
            return
        await banco.pergunta_votar(interaction.guild.id, interaction.message.id, interaction.user.id, opcao)
        await interaction.response.send_message(f"Voto registrado: {opcoes[opcao]}", ephemeral=True)
        agora = time.monotonic()
        if agora - self._editado.get(interaction.message.id, 0) >= EDITAR_A_CADA_S:
            self._editado[interaction.message.id] = agora
            contagem = PG.contar(await banco.pergunta_votos(interaction.guild.id, interaction.message.id), len(opcoes))
            try:
                await interaction.message.edit(embed=self._embed(int(linha["pergunta"]), contagem))
            except discord.HTTPException:
                pass
            if len(self._editado) > 500:
                self._editado = {k: v for k, v in self._editado.items() if agora - v < 600}


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(PerguntasDoDia(bot))
