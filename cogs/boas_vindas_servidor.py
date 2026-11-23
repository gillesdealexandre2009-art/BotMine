"""Entrada e saída em servidor parceiro (módulos "boas_vindas" e "saida" do Painel da Kiza, DESLIGADOS por padrão).

- Só mexe no que o admin escolheu: manda UMA mensagem no canal (texto e/ou embed salvo no painel) e, na entrada, dá UM cargo que já existe. Nunca cria nem apaga cargo ou canal.
- Variáveis reais da pessoa e do servidor (utils/variaveis.py): {@user}, {user.name}, {user.avatar}, {guild.size}, {guild.icon}...
- "Apagar depois de N segundos" (0 = nunca) usa o `delete_after` do Discord: a Kiza só apaga a própria mensagem.
- Nunca vale para a casa (a VULPUS tem o próprio sistema de boas-vindas).
"""
from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands

from utils import embed_kiza as EK
from utils import servidores
from utils import variaveis as VAR

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)


def montar_mensagem(modelo: str, valores: dict[str, str]) -> str:
    """Troca as variáveis conhecidas (o resto do texto fica como está) e limita o tamanho."""
    return VAR.trocar(modelo or "", valores)[:1900]


class BoasVindasServidor(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def embed_configurado(self, guild_id: int, cfg: dict[str, Any]) -> Optional[dict[str, Any]]:
        """O embed salvo no painel que a configuração usa (validado de novo), ou None se não há, se foi apagado ou se ficou inválido."""
        eid = int(cfg.get("embed_id") or 0)
        if not eid:
            return None
        r = await self.bot.banco.kiza_embed_obter(guild_id, eid)
        if r is None:
            return None
        limpo, erros = EK.validar(json.loads(r["dados"] or "{}"))
        return None if erros else limpo

    async def enviar(self, guild: discord.Guild, membro: Any, cfg: dict[str, Any], mencionar: bool) -> bool:
        """Manda a mensagem configurada (texto e/ou embed). `mencionar`: a menção de quem entrou realmente notifica; na saída nunca."""
        canal = guild.get_channel(int(cfg.get("canal_id") or 0))
        valores = VAR.valores_membro(guild, membro)
        texto = montar_mensagem(str(cfg.get("mensagem") or ""), valores)
        dados = await self.embed_configurado(guild.id, cfg)
        embed = EK.montar(dados, valores) if dados else None
        if canal is None or not hasattr(canal, "send") or not (texto.strip() or embed is not None):
            return False
        depois = int(cfg.get("apagar_apos_s") or 0)
        try:
            await canal.send(texto or None, embed=embed, delete_after=depois if depois > 0 else None,
                             allowed_mentions=discord.AllowedMentions(users=[membro] if mencionar else [], roles=False, everyone=False))
            return True
        except discord.HTTPException:
            log.warning("Entrada/saída: não consegui enviar em %s", guild.id, exc_info=True)
            return False

    async def aplicar(self, guild: discord.Guild, membro: Any, cfg: dict[str, Any]) -> bool:
        """Entrada: a mensagem e (se o admin escolheu) o cargo."""
        enviou = await self.enviar(guild, membro, cfg, mencionar=True)
        cargo_id = int(cfg.get("cargo_id") or 0)
        cargo = guild.get_role(cargo_id) if cargo_id else None
        if cargo is not None:
            try:
                await membro.add_roles(cargo, reason="Boas-vindas da Kiza (escolhido no painel)")
            except discord.HTTPException:
                log.warning("Boas-vindas: não consegui dar o cargo em %s", guild.id, exc_info=True)
        return enviou

    async def _vale(self, guild: discord.Guild, chave: str) -> Optional[dict[str, Any]]:
        if await self.bot.banco.servidor_tipo(guild.id) == servidores.CASA:
            return None
        if not await self.bot.banco.kiza_modulo_ligado(guild.id, chave):
            return None
        return await self.bot.banco.kiza_modulo_config(guild.id, chave) or {}

    # chamados por main.Kiza._rotear_modulos_de_parceiro (só servidores parceiros), não são listeners comuns
    async def on_member_join(self, membro: discord.Member) -> None:
        try:
            if membro.bot:
                return
            cfg = await self._vale(membro.guild, "boas_vindas")
            if cfg is not None:
                await self.aplicar(membro.guild, membro, cfg)
        except Exception:
            log.exception("Erro nas boas-vindas do servidor")

    async def on_member_remove(self, membro: discord.Member) -> None:
        try:
            if membro.bot:
                return
            cfg = await self._vale(membro.guild, "saida")
            if cfg is not None:
                await self.enviar(membro.guild, membro, cfg, mencionar=False)
        except Exception:
            log.exception("Erro na mensagem de saída do servidor")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(BoasVindasServidor(bot))
