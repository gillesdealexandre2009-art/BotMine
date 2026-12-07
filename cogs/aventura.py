"""Forgotten Depths (Daily Aventura): o jogo roda no site; aqui fica a rotina de limpeza.

- A cada 2 minutos fecha as partidas vencidas (contam como morte: perdem as Caudas temporárias, mas o Daily e a sequência são pagos) e refaz o
  pagamento do Daily tradicional que tenha falhado no meio do caminho.
- O acesso no Discord é o botão "Daily (Aventura)" do painel do /daily (não há comando próprio: o Discord limita a 100 comandos raiz).
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from discord.ext import commands, tasks

from utils import aventura_servico as S

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.aventura")


class Aventura(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.varredura.start()

    async def cog_unload(self) -> None:
        self.varredura.cancel()

    @tasks.loop(minutes=2)
    async def varredura(self) -> None:
        try:
            await S.varrer(self.bot)
        except Exception:
            log.exception("Falha na varredura da Aventura")

    @varredura.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Aventura(bot))
