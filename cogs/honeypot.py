"""Honeypot do Discord: protege o servidor de contas comprometidas que saem postando em massa.

Dois gatilhos, ambos com a MESMA resposta (apagar as mensagens e EXPULSAR, nunca banir):
  1. canal-isca (`/honeypot definir`): quem escreve nele cai na armadilha. O canal avisa, em destaque, que não se deve escrever ali.
  2. spam em vários canais: a mesma mensagem com link ou menção geral em 4 ou mais canais em 60 s.
Expulsar é reversível (a pessoa volta pelo convite depois de recuperar a conta) e só é a resposta imediata; NÃO é punição nem prova de culpa. Fica um
alerta no log de moderação e um registro na auditoria para a equipe avaliar. Equipe (Helper ou acima), Dono e Administradores são imunes.
Sem permissão de expulsar (hierarquia), a pessoa fica em timeout de 24 h.
"""
from __future__ import annotations

import logging
import re
import time
from collections import deque
from datetime import timedelta
from typing import TYPE_CHECKING, Deque, Optional

import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.helpers import embed, enviar_log, responder, truncar
from utils.permissoes import exigir_permissao, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.honeypot")

JANELA_S = 60
CANAIS_MINIMOS = 4
TEXTO_MINIMO = 6
_PERIGOSO = re.compile(r"https?://|discord\.gg/|@everyone|@here", re.I)


def normalizar(texto: str) -> str:
    return " ".join((texto or "").lower().split())


def suspeito(texto: str) -> bool:
    """Só conta para o gatilho de spam quem manda link/convite ou menção geral (texto repetido comum não dispara)."""
    t = normalizar(texto)
    return len(t) >= TEXTO_MINIMO and bool(_PERIGOSO.search(t))


class DetectorSpam:
    """Lembra as últimas mensagens suspeitas de cada pessoa e diz quando a mesma foi postada em canais demais."""

    def __init__(self, janela_s: int = JANELA_S, canais: int = CANAIS_MINIMOS) -> None:
        self.janela, self.canais = janela_s, canais
        self._por_pessoa: dict[int, Deque[tuple[float, int, str, int, int]]] = {}  # (ts, canal, texto, msg_id, canal_id)

    def registrar(self, user_id: int, canal_id: int, texto: str, msg_id: int, agora: Optional[float] = None) -> list[tuple[int, int]]:
        """Anota a mensagem. Devolve [(canal_id, msg_id)] de TODAS as cópias se o limite foi atingido; senão lista vazia."""
        if not suspeito(texto):
            return []
        agora = time.monotonic() if agora is None else agora
        if len(self._por_pessoa) > 2000:
            self.limpar_velhos(agora)
        fila = self._por_pessoa.setdefault(user_id, deque(maxlen=40))
        fila.append((agora, canal_id, normalizar(texto), msg_id, canal_id))
        while fila and agora - fila[0][0] > self.janela:
            fila.popleft()
        chave = normalizar(texto)
        iguais = [(c, m) for (_, c, t, m, _) in fila if t == chave]
        if len({c for c, _ in iguais}) >= self.canais:
            self._por_pessoa.pop(user_id, None)
            return iguais
        return []

    def limpar_velhos(self, agora: Optional[float] = None) -> None:
        agora = time.monotonic() if agora is None else agora
        for uid in [u for u, f in self._por_pessoa.items() if not f or agora - f[-1][0] > self.janela]:
            self._por_pessoa.pop(uid, None)


AVISO_CANAL = (
    "⛔ **NÃO ESCREVA NESTE CANAL.**\n\n"
    "Este é um canal de segurança. Quem enviar qualquer mensagem aqui será **removido do servidor automaticamente**, "
    "porque é assim que contas comprometidas (invadidas) costumam se comportar.\n\n"
    "Se você caiu aqui por engano, não há punição: volte pelo convite. Se a sua conta foi invadida, troque a senha e ative a verificação em duas etapas."
)
DM_REMOVIDO = (
    "Você foi removido(a) do servidor **{servidor}** por atividade que parece de conta comprometida ({motivo}).\n"
    "Isso não é banimento nem punição. Se a conta é sua e você a recuperou (troque a senha e ative a verificação em duas etapas), você pode voltar pelo convite. "
    "Em caso de dúvida, abra um ticket depois de retornar."
)


class Honeypot(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.detector = DetectorSpam()
        self._canais: dict[int, tuple[int, float]] = {}  # guild -> (canal-isca, quando leu): o on_message não consulta o banco a cada mensagem
        self._carregado = False

    async def cog_load(self) -> None:
        self._carregado = False

    async def _canal_isca(self, guild_id: int) -> int:
        """Canal-isca configurado (pelo /setup ou por /honeypot definir). A leitura vale por 60 s, então mudar no /setup passa a valer sozinho."""
        lido = self._canais.get(guild_id)
        if lido is None or time.monotonic() - lido[1] > 60:
            valor = await self.bot.banco.get_config_int(guild_id, "canal_honeypot") or 0
            self._canais[guild_id] = (valor, time.monotonic())
            if valor:
                await self._garantir_aviso(guild_id, valor)
            return valor
        return lido[0]

    async def _garantir_aviso(self, guild_id: int, canal_id: int) -> None:
        """Quem escolheu o canal pelo /setup não postou o aviso: a Kiza posta uma vez por canal (guarda qual já avisou)."""
        try:
            if await self.bot.banco.get_config_int(guild_id, "honeypot_avisado") == canal_id:
                return
            canal = self.bot.get_channel(canal_id)
            if isinstance(canal, discord.TextChannel):
                await canal.send(embed=embed("Canal de segurança", AVISO_CANAL, config.COR_ERRO))
                await self.bot.banco.set_config(guild_id, "honeypot_avisado", str(canal_id))
        except discord.HTTPException:
            log.warning("Não consegui postar o aviso do honeypot em %s", canal_id, exc_info=True)

    async def _imune(self, membro: discord.Member) -> bool:
        if membro.guild.owner_id == membro.id or membro.guild_permissions.administrator:
            return True
        return await nivel_do_membro(self.bot, membro) >= config.NIVEL_HELPER

    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.guild is None or mensagem.author.bot or not isinstance(mensagem.author, discord.Member):
            return
        try:
            isca = await self._canal_isca(mensagem.guild.id)
            if isca and mensagem.channel.id == isca:
                if await self._imune(mensagem.author):
                    return
                await self.agir(mensagem.author, [(mensagem.channel.id, mensagem.id)], "honeypot", "escreveu no canal-isca de segurança")
                return
            copias = self.detector.registrar(mensagem.author.id, mensagem.channel.id, mensagem.content, mensagem.id)
            if copias and not await self._imune(mensagem.author):
                await self.agir(mensagem.author, copias, "spam_multicanal", f"a mesma mensagem com link ou menção geral em {len({c for c, _ in copias})} canais em até {JANELA_S} s")
        except Exception:
            log.exception("Erro no honeypot")

    async def agir(self, membro: discord.Member, mensagens: list[tuple[int, int]], gatilho: str, motivo: str) -> None:
        guild = membro.guild
        apagadas = 0
        for canal_id, msg_id in mensagens:
            canal = guild.get_channel(canal_id)
            if isinstance(canal, discord.abc.Messageable) and hasattr(canal, "get_partial_message"):
                try:
                    await canal.get_partial_message(msg_id).delete()  # type: ignore[union-attr]
                    apagadas += 1
                except discord.HTTPException:
                    pass
        try:
            await membro.send(DM_REMOVIDO.format(servidor=guild.name, motivo=motivo))
        except discord.HTTPException:
            pass
        resposta = "expulso(a)"
        try:
            await membro.kick(reason=f"Honeypot ({gatilho}): {motivo}"[:500])
        except discord.HTTPException:
            try:
                await membro.timeout(timedelta(hours=24), reason=f"Honeypot ({gatilho}): {motivo}"[:500])
                resposta = "colocado(a) em timeout de 24 h (não consegui expulsar: hierarquia ou permissão)"
            except discord.HTTPException:
                resposta = "NENHUMA ação possível (verifique a hierarquia e as permissões da Kiza)"
        await self.bot.banco.auditar(
            guild.id, ator_tipo="sistema", ator_nome="Kiza (honeypot)", acao=f"honeypot_{gatilho}", alvo_tipo="jogador", alvo_id=membro.id, alvo_nome=str(membro),
            depois=resposta, motivo=motivo, resultado="falha" if resposta.startswith("NENHUMA") else "ok",
        )
        e = embed(
            "🛡️ Honeypot: conta removida por precaução",
            f"{membro.mention} (`{membro.id}`) foi {resposta}: {motivo}.\n"
            f"Mensagens apagadas: **{apagadas}**.\n\n"
            "**Detecção automática, não é punição nem prova.** A medida é só a resposta imediata a um padrão de conta comprometida. "
            "A equipe deve avaliar o caso; se a conta for legítima, nada mais precisa ser feito.",
            config.COR_AVISO,
        )
        await enviar_log(self.bot, guild, "logs_mod", embed=e)

    # ------------------------------------------------------------------ configuração
    grupo = app_commands.Group(name="honeypot", description="Canal-isca contra contas comprometidas.", guild_only=True)

    @grupo.command(name="definir", description="Define o canal-isca e posta o aviso nele.")
    @app_commands.describe(canal="Canal que ninguém deve usar (a equipe é imune)")
    @exigir_permissao("security.manage")
    async def definir(self, interaction: discord.Interaction, canal: discord.TextChannel) -> None:
        guild = interaction.guild
        assert guild is not None
        antes = await self._canal_isca(guild.id)
        await interaction.response.defer(ephemeral=True)
        try:
            await canal.send(embed=embed("Canal de segurança", AVISO_CANAL, config.COR_ERRO))
        except discord.HTTPException:
            await interaction.followup.send("⚠️ Não consegui escrever nesse canal. Dê à Kiza permissão de enviar mensagens e tente de novo.", ephemeral=True)
            return
        await self.bot.banco.set_config(guild.id, "canal_honeypot", str(canal.id))
        self._canais[guild.id] = (canal.id, time.monotonic())
        await self.bot.banco.set_config(guild.id, "honeypot_avisado", str(canal.id))
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="honeypot_definir", alvo_tipo="config", antes=str(antes or ""), depois=str(canal.id))
        await interaction.followup.send(f"✅ Canal-isca definido: {canal.mention}. Quem escrever ali (exceto a equipe) será expulso(a). Para não pegar ninguém de surpresa, deixe o canal visível mas sem aparecer no topo da lista.", ephemeral=True)

    @grupo.command(name="desligar", description="Desliga o canal-isca (o detector de spam em vários canais continua).")
    @exigir_permissao("security.manage")
    async def desligar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        antes = await self._canal_isca(guild.id)
        await self.bot.banco.set_config(guild.id, "canal_honeypot", None)
        self._canais[guild.id] = (0, time.monotonic())
        await self.bot.banco.auditar(guild.id, ator_tipo="discord", ator_id=interaction.user.id, ator_nome=str(interaction.user), acao="honeypot_desligar", alvo_tipo="config", antes=str(antes or ""), depois="")
        await responder(interaction, "✅ Canal-isca desligado.")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Honeypot(bot))
