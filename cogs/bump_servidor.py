"""Bump reminder em servidor PARCEIRO (módulo "bump" do Painel da Kiza, DESLIGADO por padrão).

O admin escolhe no painel o canal do lembrete, o cargo que é chamado, o título e os textos (com variáveis como {guild.name} e {bump}).
A Kiza percebe o /bump do DISBOARD (como no servidor da casa), guarda a hora do próximo (cooldown de 2h) e, quando acaba, chama o cargo no canal.

- Bots não usam o /bump de outro bot: quem bumpa é sempre uma pessoa.
- Só mexe no que o admin escolheu: manda UMA mensagem no canal; nunca cria nem apaga cargo ou canal e nunca dá o cargo a ninguém.
- Sem moeda nem ranking: isso é só da casa (a VULPUS usa o cog `bump`).
- O horário fica no banco: reiniciar não perde o lembrete.
"""
from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Optional

import discord
from discord.ext import commands, tasks

import config
from cogs.bump import COOLDOWN_BUMP, BANNER_BUMP, BANNER_CHAMADA, BANNER_OK, atalho_bump, embed_com_banner, eh_bump_ok, quem_bumpou
from utils import servidores
from utils import variaveis as VAR
from utils.helpers import embed

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.bump_servidor")

PADRAO_TITULO = "Hora do bump! 🚀"
PADRAO_MENSAGEM = "Já dá para bumpar de novo! Use {bump} e ajude o {guild.name} a aparecer."
PADRAO_TITULO_OBRIGADO = "Bump registrado! 💜"
PADRAO_OBRIGADO = "Obrigada, {@user}! Vou avisar quando puder bumpar de novo: <t:{proximo}:R>."


def valores_do_bump(guild: Any, extras: Optional[dict[str, str]] = None) -> dict[str, str]:
    """Variáveis do servidor + {bump} (o atalho clicável do /bump) e as de quem bumpou, quando há."""
    v = VAR.valores_servidor(guild)
    v["{bump}"] = atalho_bump()
    if extras:
        v.update(extras)
    return v


class BumpServidor(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.relogio.start()

    async def cog_unload(self) -> None:
        self.relogio.cancel()

    # ---- estado (banco) e configuração (painel)
    async def _cfg(self, gid: int, chave: str) -> Optional[str]:
        return await self.bot.banco.get_config(gid, f"bumpkiza_{chave}")

    async def _set(self, gid: int, chave: str, valor: str) -> None:
        await self.bot.banco.set_config(gid, f"bumpkiza_{chave}", valor)

    async def _vale(self, guild: discord.Guild) -> Optional[dict[str, Any]]:
        """A configuração do módulo se ele vale neste servidor (parceiro com o módulo ligado), senão None. Nunca vale para a casa."""
        if await self.bot.banco.servidor_tipo(guild.id) == servidores.CASA:
            return None
        if not await self.bot.banco.kiza_modulo_ligado(guild.id, "bump"):
            return None
        return await self.bot.banco.kiza_modulo_config(guild.id, "bump") or {}

    # ---- detectar o bump (chamados por main.Kiza._rotear_modulos_de_parceiro)
    async def on_message(self, mensagem: discord.Message) -> None:
        await self._talvez_registrar(mensagem)

    async def on_message_edit(self, mensagem: discord.Message) -> None:
        await self._talvez_registrar(mensagem)  # o DISBOARD às vezes responde "pensando..." e edita depois

    async def _talvez_registrar(self, mensagem: discord.Message) -> None:
        try:
            guild = mensagem.guild
            if guild is None or not eh_bump_ok(mensagem):
                return
            cfg = await self._vale(guild)
            if cfg is None:
                return
            if await self._cfg(guild.id, "msg") == str(mensagem.id):
                return  # já registrado
            await self._set(guild.id, "msg", str(mensagem.id))
            quando = int(mensagem.created_at.timestamp()) + COOLDOWN_BUMP
            await self._set(guild.id, "proximo", str(quando))
            await self._set(guild.id, "lembrado", "0")
            if cfg.get("agradecer", True):
                await self._agradecer(guild, mensagem, cfg, quando)
        except Exception:
            log.exception("Erro ao registrar bump de servidor")

    async def _agradecer(self, guild: discord.Guild, mensagem: discord.Message, cfg: dict[str, Any], quando: int) -> None:
        autor = quem_bumpou(mensagem)
        extras = {"{proximo}": str(quando)}
        if autor is not None:
            extras.update({"{@user}": f"<@{autor.id}>", "{user.name}": getattr(autor, "display_name", getattr(autor, "name", "alguém"))})
        else:
            extras.update({"{@user}": "valeu", "{user.name}": "valeu"})
        valores = valores_do_bump(guild, extras)
        titulo = VAR.trocar(str(cfg.get("titulo_obrigado") or PADRAO_TITULO_OBRIGADO), valores)[:250]
        texto = VAR.trocar(str(cfg.get("mensagem_obrigado") or PADRAO_OBRIGADO), valores)[:1900]
        e = embed(titulo, texto, config.COR_OK)
        arquivos = embed_com_banner(e, BANNER_OK, BANNER_BUMP)
        try:
            await mensagem.channel.send(embed=e, files=arquivos, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Bump: não consegui agradecer em %s", guild.id, exc_info=True)

    # ---- lembrete
    @tasks.loop(minutes=1)
    async def relogio(self) -> None:
        agora = time.time()
        for guild in list(self.bot.todas_guilds):
            try:
                await self._talvez_lembrar(guild, agora)
            except Exception:
                log.exception("Falha no lembrete de bump em %s", guild.id)

    @relogio.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()

    async def _talvez_lembrar(self, guild: discord.Guild, agora: float) -> None:
        proximo = await self._cfg(guild.id, "proximo")
        if not proximo or not proximo.isdigit() or agora < int(proximo) or await self._cfg(guild.id, "lembrado") == "1":
            return
        cfg = await self._vale(guild)
        if cfg is None:
            return
        await self._set(guild.id, "lembrado", "1")  # marca antes: falhar é melhor que chamar duas vezes
        await self.lembrar(guild, cfg)

    async def lembrar(self, guild: discord.Guild, cfg: dict[str, Any], chamar_cargo: bool = True) -> bool:
        """Manda o lembrete no canal escolhido (chamando o cargo, se o admin escolheu). `chamar_cargo=False` é o teste do painel."""
        canal = guild.get_channel(int(cfg.get("canal_id") or 0))
        if not isinstance(canal, (discord.TextChannel, discord.Thread)):
            return False
        cargo = guild.get_role(int(cfg.get("cargo_id") or 0)) if (chamar_cargo and cfg.get("cargo_id")) else None
        valores = valores_do_bump(guild)
        titulo = VAR.trocar(str(cfg.get("titulo") or PADRAO_TITULO), valores)[:250]
        texto = VAR.trocar(str(cfg.get("mensagem") or PADRAO_MENSAGEM), valores)[:1900]
        e = embed(titulo, texto, config.COR_AVISO)
        arquivos = embed_com_banner(e, BANNER_CHAMADA, BANNER_BUMP)
        try:
            await canal.send(
                content=cargo.mention if cargo else None,  # menção dentro de embed não notifica
                embed=e, files=arquivos,
                allowed_mentions=discord.AllowedMentions(roles=[cargo] if cargo else False, users=False, everyone=False),
            )
            return True
        except discord.HTTPException:
            log.warning("Bump: não consegui lembrar em %s", guild.id, exc_info=True)
            return False


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(BumpServidor(bot))
