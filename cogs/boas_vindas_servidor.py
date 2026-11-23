"""Boas-vindas de servidor parceiro (módulo do Painel da Kiza, DESLIGADO por padrão): mensagem de boas-vindas no canal escolhido e, se o admin quiser, um cargo automático.

- Só mexe no que o admin escolheu: manda UMA mensagem no canal e dá UM cargo que já existe (nunca cria nem apaga cargo ou canal).
- Variáveis: {user} (menção de quem entrou), {server} (nome do servidor) e {count} (número de membros). Sem outras menções.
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

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger(__name__)


def montar_mensagem(modelo: str, membro_mencao: str, servidor: str, contagem: int) -> str:
    """Troca só as três variáveis conhecidas (o resto do texto fica como está) e limita o tamanho."""
    return (modelo or "").replace("{user}", membro_mencao).replace("{server}", servidor).replace("{count}", str(contagem))[:1500]


def valores_da_entrada(guild: Any, membro_mencao: str, membro_nome: str) -> dict[str, str]:
    return {"{user}": membro_mencao, "{username}": membro_nome, "{server}": guild.name, "{count}": str(guild.member_count or 0)}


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

    async def aplicar(self, guild: discord.Guild, membro: Any, cfg: dict[str, Any]) -> bool:
        canal = guild.get_channel(int(cfg.get("canal_id") or 0))
        texto = montar_mensagem(str(cfg.get("mensagem") or ""), membro.mention, guild.name, guild.member_count or 0)
        embed_dados = await self.embed_configurado(guild.id, cfg)
        embed = EK.montar(embed_dados, valores_da_entrada(guild, membro.mention, getattr(membro, "display_name", "membro"))) if embed_dados else None
        enviou = False
        if canal is not None and hasattr(canal, "send") and (texto.strip() or embed is not None):
            try:
                await canal.send(texto or None, embed=embed, allowed_mentions=discord.AllowedMentions(users=[membro], roles=False, everyone=False))
                enviou = True
            except discord.HTTPException:
                log.warning("Boas-vindas: não consegui enviar em %s", guild.id, exc_info=True)
        cargo_id = int(cfg.get("cargo_id") or 0)
        cargo = guild.get_role(cargo_id) if cargo_id else None
        if cargo is not None:
            try:
                await membro.add_roles(cargo, reason="Boas-vindas da Kiza (escolhido no painel)")
            except discord.HTTPException:
                log.warning("Boas-vindas: não consegui dar o cargo em %s", guild.id, exc_info=True)
        return enviou

    # chamado por main.Kiza._rotear_modulos_de_parceiro (só servidores parceiros), não é um listener comum
    async def on_member_join(self, membro: discord.Member) -> None:
        try:
            guild = membro.guild
            if membro.bot or await self.bot.banco.servidor_tipo(guild.id) == servidores.CASA:
                return
            if not await self.bot.banco.kiza_modulo_ligado(guild.id, "boas_vindas"):
                return
            cfg = await self.bot.banco.kiza_modulo_config(guild.id, "boas_vindas") or {}
            await self.aplicar(guild, membro, cfg)
        except Exception:
            log.exception("Erro nas boas-vindas do servidor")


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(BoasVindasServidor(bot))
