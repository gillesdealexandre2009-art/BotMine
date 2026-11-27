"""Conversa da Kiza em servidor parceiro.

- MEGA PARCERIA ATIVA: a Kiza conversa sozinha, sem ligar nada (basta ela estar no servidor e a parceria Mega estar ativa). Usa a mesma voz e a mesma memória
  da casa (a memória das pessoas é única na rede) pelos provedores gratuitos, com limite por pessoa, por hora e por dia (cogs/cerebro.py: responder_na_rede).
- Parceria normal: o módulo "conversa" do Painel, DESLIGADO por padrão (abaixo).

- Só responde quando MENCIONADA (ou, no canal escolhido pelo admin, quando a mensagem chama "kiza"). Fora disso a mensagem nem é lida.
- Modo básico (padrão, grátis): respostas prontas por intenção. Modo IA: só se o admin ligou "Conversa com IA" com a PRÓPRIA chave (utils/ia_servidor.py: limites do mês e por pessoa; se falhar, volta ao básico).
- Limite por pessoa (6 por hora) e por servidor (60 por hora). Resposta sempre sem menção. Nada do texto é guardado.
- Nunca vale para a casa (a VULPUS tem o próprio cérebro em cogs/cerebro.py).
"""
from __future__ import annotations

import logging
import time
from collections import deque
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands

from utils import conversa_basica as CB
from utils import servidores
from utils.ia_servidor import IaServidor

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)
POR_PESSOA_HORA = 6
POR_SERVIDOR_HORA = 60
POR_SERVIDOR_DIA_MEGA = 400  # teto diário por servidor Mega (a cota gratuita é de todos os servidores juntos)
PERSONA = (
    "Você é a Kiza, a raposa assistente da comunidade VULPUS, conversando no servidor {server}. Responda em português do Brasil, com simpatia e no máximo 3 frases curtas. "
    "Não invente fatos sobre o servidor, não cite links, não mencione ninguém e não dê conselhos médicos, jurídicos ou financeiros."
)


class ConversaServidor(commands.Cog):
    def __init__(self, bot: "Kiza", ia: Optional[IaServidor] = None) -> None:
        self.bot = bot
        self.ia = ia or IaServidor(bot)
        self._pessoa: dict[tuple[int, int], deque[float]] = {}
        self._servidor: dict[int, deque[float]] = {}
        self._dia_mega: dict[int, tuple[str, int]] = {}  # servidor -> (dia, respostas)

    @staticmethod
    def _limpar(fila: deque[float], agora: float) -> None:
        while fila and agora - fila[0] >= 3600:
            fila.popleft()

    def pode(self, guild_id: int, user_id: int, agora: float) -> bool:
        p = self._pessoa.setdefault((guild_id, user_id), deque())
        s = self._servidor.setdefault(guild_id, deque())
        self._limpar(p, agora)
        self._limpar(s, agora)
        return len(p) < POR_PESSOA_HORA and len(s) < POR_SERVIDOR_HORA

    def registrar(self, guild_id: int, user_id: int, agora: float) -> None:
        self._pessoa.setdefault((guild_id, user_id), deque()).append(agora)
        self._servidor.setdefault(guild_id, deque()).append(agora)
        if len(self._pessoa) > 5000:
            self._pessoa = {k: v for k, v in self._pessoa.items() if v and agora - v[-1] < 3600}

    def _cabe_no_dia(self, guild_id: int) -> bool:
        dia = time.strftime("%Y-%m-%d")
        d, n = self._dia_mega.get(guild_id, (dia, 0))
        return d != dia or n < POR_SERVIDOR_DIA_MEGA

    def _contar_dia(self, guild_id: int) -> None:
        dia = time.strftime("%Y-%m-%d")
        d, n = self._dia_mega.get(guild_id, (dia, 0))
        self._dia_mega[guild_id] = (dia, (n if d == dia else 0) + 1)

    async def gerar_mega(self, guild: discord.Guild, autor: discord.abc.User, nome: str, texto: str) -> str:
        """Mega parceiro: a Kiza de verdade (voz e memória da rede). Sem provedor ou com falha, a resposta pronta."""
        cerebro = self.bot.get_cog("Cerebro")
        baloes = None
        if cerebro is not None and self._cabe_no_dia(guild.id):
            baloes = await cerebro.responder_na_rede(guild, autor, nome, texto)
            if baloes:
                self._contar_dia(guild.id)
        return "\n".join(baloes) if baloes else CB.responder(texto, nome)

    async def gerar(self, guild: discord.Guild, user_id: int, nome: str, texto: str) -> str:
        """IA do próprio servidor se estiver ligada e dentro dos limites; senão, resposta pronta."""
        resposta = await self.ia.responder(guild.id, user_id, PERSONA.format(server=guild.name), texto)
        return resposta or CB.responder(texto, nome)

    # chamado por main.Kiza._rotear_modulos_de_parceiro (só servidores parceiros), não é um listener comum
    async def on_message(self, msg: discord.Message) -> None:
        try:
            if msg.guild is None or msg.author.bot or self.bot.user is None:
                return
            mencionada = self.bot.user in msg.mentions
            if not mencionada and "kiza" not in msg.content.lower()[:40]:
                return  # nem lê o resto
            guild = msg.guild
            banco = self.bot.banco
            if await banco.servidor_tipo(guild.id) == servidores.CASA:
                return
            mega = await banco.parceria_mega_ativa(guild.id)  # Mega ativa: conversa sozinha, sem precisar ligar o módulo
            if not mega and not await banco.kiza_modulo_ligado(guild.id, "conversa"):
                return
            cfg = await banco.kiza_modulo_config(guild.id, "conversa") or {}
            if not mencionada and int(cfg.get("canal_id") or 0) != msg.channel.id:
                return  # chamar só pelo nome vale apenas no canal escolhido
            agora = time.time()
            if not self.pode(guild.id, msg.author.id, agora):
                return
            self.registrar(guild.id, msg.author.id, agora)
            nome = getattr(msg.author, "display_name", None) or msg.author.name
            async with msg.channel.typing():
                if mega:
                    texto = await self.gerar_mega(guild, msg.author, nome, msg.content)
                else:
                    texto = await self.gerar(guild, msg.author.id, nome, msg.content)
            await msg.reply(texto[:1800], mention_author=False, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Conversa de servidor: não consegui responder", exc_info=True)
        except Exception:
            log.exception("Erro na conversa de servidor")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(ConversaServidor(bot))
