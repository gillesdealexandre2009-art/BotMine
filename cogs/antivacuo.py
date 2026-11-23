"""Antivácuo: a Kiza responde o cumprimento solto que ninguém respondeu. DESLIGADO por padrão: só vale no servidor e no canal que o admin ligou no Painel da Kiza.

- Antes de ler qualquer mensagem o cog confere se o servidor ligou o módulo e se o canal é o escolhido; fora disso a mensagem nem é olhada.
- A mensagem é lida na hora só para saber se é um cumprimento (lista fechada, até 25 caracteres) e descartada: nada é guardado. Sem IA, sem custo.
- Espera 45 a 90 s (configurável). Se alguém respondeu nesse tempo, a Kiza fica quieta. Resposta sempre sem menção, com limite por pessoa e por canal.
"""
from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands

from utils import antivacuo as AV
from utils.parcerias import FUSO

if TYPE_CHECKING:  # pragma: no cover
    from datetime import datetime

    from main import Kiza

log = logging.getLogger(__name__)
CACHE_S = 60  # a configuração de cada servidor é relida no máximo 1x por minuto
MAX_PENDENTES = 25  # esperas ao mesmo tempo (um servidor cheio não vira fila infinita)


class Antivacuo(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.limites = AV.Limites()
        self.rng = random.Random()
        self._cache: dict[int, tuple[float, Optional[dict[str, Any]]]] = {}
        self._pendentes = 0
        self._ultima_resposta: dict[tuple[int, str], str] = {}

    async def _config(self, guild_id: int) -> Optional[dict[str, Any]]:
        """A configuração do módulo se ELE ESTIVER LIGADO neste servidor; senão None. Cache curto para não ir ao banco a cada mensagem."""
        agora = time.monotonic()
        visto = self._cache.get(guild_id)
        if visto and agora - visto[0] < CACHE_S:
            return visto[1]
        banco = self.bot.banco
        cfg = await banco.kiza_modulo_config(guild_id, "antivacuo") if await banco.kiza_modulo_ligado(guild_id, "antivacuo") else None
        self._cache[guild_id] = (agora, cfg)
        return cfg

    def esquecer(self, guild_id: int) -> None:
        """O painel chama quando algo muda: vale já na próxima mensagem."""
        self._cache.pop(guild_id, None)

    # chamado por main.Kiza._rotear_modulos_de_parceiro (só servidores parceiros), não é um listener comum
    async def on_message(self, msg: discord.Message) -> None:
        try:
            if msg.guild is None or msg.author.bot or msg.reference is not None or msg.mentions or msg.attachments:
                return
            cfg = await self._config(msg.guild.id)
            if not cfg or int(cfg.get("canal_id") or 0) != msg.channel.id:
                return  # módulo desligado, ou outro canal: a mensagem nem é lida
            tipo = AV.tipo_cumprimento(msg.content)
            if tipo is None:
                return
            hora = self._hora_brt()
            if not AV.na_faixa(hora, int(cfg.get("hora_ini", 9)), int(cfg.get("hora_fim", 23))):
                return
            agora = int(time.time())
            ok, _motivo = self.limites.pode(msg.channel.id, msg.author.id, agora, int(cfg.get("limite_pessoa_horas", 3)), int(cfg.get("teto_hora", 6)))
            if not ok or self._pendentes >= MAX_PENDENTES:
                return
            self._pendentes += 1
            asyncio.create_task(self._responder_se_ficou_no_vacuo(msg, tipo, cfg))
        except Exception:
            log.exception("Erro no antivácuo")

    async def _dormir(self, segundos: float) -> None:
        await asyncio.sleep(segundos)

    @staticmethod
    def _hora_brt() -> int:
        from datetime import datetime

        return datetime.now(FUSO).hour

    async def _responder_se_ficou_no_vacuo(self, msg: discord.Message, tipo: str, cfg: dict[str, Any]) -> None:
        try:
            espera = self.rng.randint(45, max(45, min(90, int(cfg.get("espera_s", 60)) + 30)))
            await self._dormir(espera)
            if await self._alguem_respondeu(msg):
                return
            agora = int(time.time())
            # confere de novo (outro cumprimento pode ter usado o limite durante a espera)
            ok, _ = self.limites.pode(msg.channel.id, msg.author.id, agora, int(cfg.get("limite_pessoa_horas", 3)), int(cfg.get("teto_hora", 6)))
            if not ok:
                return
            nome = getattr(msg.author, "display_name", None) or msg.author.name
            texto, vid = AV.escolher_resposta(tipo, nome, self._ultima_resposta.get((msg.channel.id, tipo), ""), self.rng)
            await msg.reply(texto, mention_author=False, allowed_mentions=discord.AllowedMentions.none())
            self.limites.registrar(msg.channel.id, msg.author.id, agora)
            self._ultima_resposta[(msg.channel.id, tipo)] = vid
        except discord.HTTPException:
            log.warning("Antivácuo: não consegui responder (permissão ou canal)", exc_info=True)
        except Exception:
            log.exception("Erro ao responder no antivácuo")
        finally:
            self._pendentes = max(0, self._pendentes - 1)

    async def _alguem_respondeu(self, msg: discord.Message) -> bool:
        """Depois da espera: alguma OUTRA pessoa (não bot) falou no canal depois da mensagem? Só olha o autor, nunca o texto."""
        try:
            async for m in msg.channel.history(limit=15, after=msg):
                if m.author.id != msg.author.id and not m.author.bot:
                    return True
        except discord.HTTPException:
            return True  # na dúvida, fica quieta
        return False


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Antivacuo(bot))
