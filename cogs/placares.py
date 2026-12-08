"""Placares fixos no canal #placares: mais tempo em call, maior sessão de jogo seguida, mais tempo de jogo no total, ranking de duelos e abates PvP.

Cada placar é uma mensagem que a Kiza edita (nunca posta de novo). O bot CONFERE a cada 30 minutos, um placar de cada vez (com uma pausa
entre eles, para não sobrecarregar o Discord nem o banco) e só edita o que mudou; se nada mudou, renova mesmo assim a cada hora para
a data de "Atualizado em" não ficar velha. Um placar que falha não derruba os outros. O tempo em call vale para qualquer sala de voz
(menos AFK), com gente suficiente e sem estar ensurdecido (mesma regra e MESMO contador do /fidelidade); o tempo de jogo vem do
status que o servidor manda a cada minuto (veja database/placares.py). Nomes e durações: utils/placares_fmt.py (iguais no site).
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import TYPE_CHECKING, Optional

import discord
from discord.ext import commands, tasks

import config
import textos
from cogs.fidelidade import membros_que_contam_na_call
from utils.helpers import embed, publicar_ou_editar
from utils.placares_fmt import formatar_duracao, linha_de_data, linhas_do_placar as _linhas, nome_exibicao

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.placares")
TOP = 10
INTERVALO_MIN = 30  # de quanto em quanto tempo o bot confere os placares
PAUSA_ENTRE_PLACARES_S = 3.0  # espera entre um placar e o próximo (não edita tudo de uma vez)
RENOVAR_APOS_S = 3600  # sem mudança, renova a mensagem depois disto (a data "Atualizado em" nunca fica velha)


def duracao(segundos: int) -> str:
    """'3h20', '45min' ou '2d 5h' (de 24 h para cima). Mesma formatação do site."""
    return formatar_duracao(segundos)


def linhas_do_placar(itens: list[tuple[str, str]]) -> str:
    """[(quem, valor)] em 'medalha quem: valor', uma por linha. Vazio vira o texto de placar sem dados."""
    return _linhas(itens, textos.PLACAR_VAZIO)


class Placares(commands.Cog):
    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._ultimos: dict[tuple[int, str], tuple[str, float]] = {}  # (servidor, placar) -> (conteúdo, quando foi publicado)
        self._travas: dict[int, asyncio.Lock] = {}  # uma publicação por vez em cada servidor (botão do /setup e loop não duplicam a 1ª mensagem)

    def _trava(self, guild_id: int) -> asyncio.Lock:
        return self._travas.setdefault(guild_id, asyncio.Lock())

    async def cog_load(self) -> None:
        self.contar_voz.start()
        self.atualizar.start()

    async def cog_unload(self) -> None:
        self.contar_voz.cancel()
        self.atualizar.cancel()

    async def ligado(self, guild_id: int) -> bool:
        return bool(await self.bot.banco.ajuste(guild_id, "placares_ligado"))

    # ------------------------------------------------------------------ tempo em call
    @tasks.loop(seconds=60)
    async def contar_voz(self) -> None:
        """Conta SEMPRE (mesmo com os placares desligados): este é o contador único do tempo em call, usado também pelo /fidelidade."""
        try:
            for guild in self.bot.guilds:
                contam: list[int] = []
                for canal in [*guild.voice_channels, *guild.stage_channels]:
                    if guild.afk_channel is not None and canal.id == guild.afk_channel.id:
                        continue
                    contam += [m.id for m in membros_que_contam_na_call(canal.members)]
                await self.bot.banco.voz_somar(guild.id, contam)
        except Exception:
            log.exception("Erro ao contar o tempo em call")

    @contar_voz.before_loop
    async def _antes_voz(self) -> None:
        await self.bot.wait_until_ready()
        for guild in self.bot.guilds:  # migração única do tempo em call antigo (a marca no banco impede de rodar de novo)
            try:
                await self.bot.banco.voz_migrar_do_legado(guild.id)
            except Exception:
                log.exception("Não consegui migrar o tempo em call antigo de %s", guild.id)

    # ------------------------------------------------------------------ montagem
    async def _kitsunes(self, guild: discord.Guild) -> set[int]:
        """Quem tem o cargo Kitsune: ganha uma 🦊 do lado do nome nos placares (só enfeite)."""
        cargo_id = await self.bot.banco.get_config_int(guild.id, "cargo_kitsune") or config.CARGO_KITSUNE_PADRAO
        cargo = guild.get_role(cargo_id)
        return {m.id for m in cargo.members} if cargo is not None else set()

    def _nome_do_jogo(self, guild: discord.Guild, nome_mc: str, vinculos: dict, kitsunes: set[int]) -> str:
        """Quem aparece para um nick do Minecraft: o apelido do Discord se a conta está ligada e a pessoa está no servidor; senão o nick."""
        vinculo = vinculos.get(" ".join(str(nome_mc).casefold().split()))
        apelido, kit = None, False
        if vinculo is not None:
            uid = int(vinculo["user_id"])
            membro = guild.get_member(uid)
            if membro is not None:
                apelido, kit = membro.display_name, uid in kitsunes
        return nome_exibicao(apelido, nome_mc, kit)

    async def _linhas_do_jogo(self, guild: discord.Guild, linhas, valor, kitsunes: set[int], privados: frozenset[int] | set[int] = frozenset()) -> list[tuple[str, str]]:
        """Linhas [(nick, ...)] -> [(nome, valor)] com UMA consulta para todos os vínculos (antes era uma por linha).
        Quem tem perfil privado (se o ajuste estiver ligado) é pulado e o TOP é completado com os seguintes."""
        vinculos = await self.bot.banco.mc_vinculos_por_nomes(guild.id, [r["nome"] for r in linhas])
        saida: list[tuple[str, str]] = []
        for r in linhas:
            v = vinculos.get(" ".join(str(r["nome"]).casefold().split()))
            if v is not None and int(v["user_id"]) in privados:
                continue
            saida.append((self._nome_do_jogo(guild, r["nome"], vinculos, kitsunes), valor(r)))
        return saida[:TOP]

    async def _linhas_de_voz(self, guild: discord.Guild, kitsunes: set[int], privados: frozenset[int] | set[int] = frozenset()) -> list[tuple[str, str]]:
        """Quem mais ficou em call. Quem saiu do servidor aparece pelo nick do Minecraft se tinha conta ligada; sem isso é pulado
        (nunca vira @menção solta). Pede mais linhas do que o placar mostra para ainda fechar o TOP depois de pular."""
        banco = self.bot.banco
        linhas = await banco.voz_ranking(guild.id, TOP * 3)
        vinculos = await banco.mc_vinculos_por_usuarios(guild.id, [r["user_id"] for r in linhas])
        saida: list[tuple[str, str]] = []
        for r in linhas:
            uid = int(r["user_id"])
            if uid in privados:
                continue
            membro = guild.get_member(uid)
            vinculo = vinculos.get(uid)
            if membro is not None:
                nome = nome_exibicao(membro.display_name, None, uid in kitsunes)
            elif vinculo is not None:
                nome = nome_exibicao(None, vinculo["mc_nome"])
            else:
                continue
            saida.append((nome, duracao(int(r["minutos"]) * 60)))
            if len(saida) >= TOP:
                break
        return saida

    async def _dados_de_jogo(self, guild: discord.Guild, kitsunes: set[int], chave: str, privados: frozenset[int] | set[int] = frozenset()) -> list[tuple[str, str]]:
        """Linhas de um placar que vem do jogo (tempo, sessão, duelos, kills): poucas consultas, todas aqui."""
        banco = self.bot.banco
        n = TOP * 3 if privados else TOP  # com privados escondidos, pede mais linhas para ainda fechar o TOP
        if chave == "sessao":
            return await self._linhas_do_jogo(guild, await banco.mc_tempo_ranking(guild.id, "maior_s", n), lambda r: duracao(int(r["maior_s"])), kitsunes, privados)
        if chave == "total":
            return await self._linhas_do_jogo(guild, await banco.mc_tempo_ranking(guild.id, "total_s", n), lambda r: duracao(int(r["total_s"])), kitsunes, privados)
        if chave == "duelos":
            return await self._linhas_do_jogo(guild, await banco.duelos_ranking(guild.id, n), lambda r: f"{r['elo']} ELO · {r['divisao']}", kitsunes, privados)
        return await self._linhas_do_jogo(guild, await banco.abates_ranking(guild.id, n), lambda r: f"{r['kills']} kill(s)", kitsunes, privados)

    async def _linhas_dos_reis(self, guild: discord.Guild, kitsunes: set[int], privados: frozenset[int] | set[int] = frozenset()) -> str:
        """O texto do placar dos reis: uma entrada por dimensão (rei + desafiante). O rei é o que está no trono (cogs/reis.py); sem trono ainda,
        o primeiro colocado. Sem dados: trono vazio."""
        banco = self.bot.banco
        estado = await banco.rei_estado(guild.id)
        blocos: list[str] = []
        for dim, emoji, nome_dim, coroa in textos.PLACAR_REIS_DIMENSOES:
            rows = list(await banco.rei_topo(guild.id, dim, 9 if privados else 4))
            rei = estado.get(dim)
            if rei is not None:  # o rei coroado vem primeiro (num empate ele fica no trono); o resto segue a ordem do ranking
                rows = [{"nome": rei["nome"], "segundos": rei["segundos"]}] + [r for r in rows if r["nome_norm"] != rei["nome_norm"]]
            itens = await self._linhas_do_jogo(guild, rows, lambda r: duracao(int(r["segundos"])), kitsunes, privados)
            titulo = f"{emoji} **{nome_dim}** · *{coroa}*"
            if not itens:
                blocos.append(f"{titulo}\n♛ {textos.PLACAR_REIS_VAGO}")
                continue
            rei_nome, tempo_rei = itens[0]
            linha = f"{titulo}\n♛ **{rei_nome}**: {tempo_rei}"
            if len(itens) > 1:
                linha += "\n" + textos.PLACAR_REIS_DESAFIANTE.format(nome=itens[1][0], tempo=itens[1][1])
            blocos.append(linha)
        return "\n\n".join(blocos)

    async def _seguro(self, chave: str, coro) -> Optional[list[tuple[str, str]]]:
        """Monta os dados de UM placar; se falhar, registra e devolve None (os outros placares seguem)."""
        try:
            return await coro
        except Exception:
            log.exception("Não consegui montar o placar %s", chave)
            return None

    async def montar(self, guild: discord.Guild) -> dict[str, discord.Embed]:
        """Os placares que deu para montar (um que falha fica de fora e a mensagem dele continua como estava)."""
        try:
            await self.bot.banco.voz_migrar_do_legado(guild.id)  # só faz algo na primeira vez; garante que o placar leia o contador já unificado
        except Exception:
            log.exception("Migração do tempo em call antigo falhou em %s", guild.id)
        try:  # só enfeite: sem a lista de Kitsunes os placares saem sem a raposa em vez de não sair
            kit = await self._kitsunes(guild)
        except Exception:
            log.exception("Não consegui listar os Kitsunes de %s (os placares saem sem a raposa)", guild.id)
            kit = set()
        privados: set[int] = set()
        if await self.bot.banco.ajuste(guild.id, "placares_respeitar_privacidade"):
            try:
                privados = await self.bot.banco.site_privados(guild.id)
            except Exception:
                log.exception("Não consegui ler os perfis privados de %s: nenhum placar é atualizado agora (para não expor ninguém)", guild.id)
                return {}
        voz = await self._seguro("voz", self._linhas_de_voz(guild, kit, privados))
        sessao = await self._seguro("sessao", self._dados_de_jogo(guild, kit, "sessao", privados))
        total = await self._seguro("total", self._dados_de_jogo(guild, kit, "total", privados))
        duelos = await self._seguro("duelos", self._dados_de_jogo(guild, kit, "duelos", privados))
        abates = await self._seguro("abates", self._dados_de_jogo(guild, kit, "abates", privados))
        reis = await self._seguro("reis", self._linhas_dos_reis(guild, kit, privados))
        embeds = {
            "voz": embed(textos.PLACAR_VOZ_TITULO, textos.PLACAR_VOZ_DESC + "\n\n" + linhas_do_placar(voz or []), config.COR_PRINCIPAL),
            "sessao": embed(textos.PLACAR_SESSAO_TITULO, textos.PLACAR_SESSAO_DESC + "\n\n" + linhas_do_placar(sessao or []), config.COR_INFO),
            "total": embed(textos.PLACAR_TOTAL_TITULO, textos.PLACAR_TOTAL_DESC + "\n\n" + linhas_do_placar(total or []), config.COR_PRINCIPAL),
            "duelos": embed(textos.PLACAR_DUELOS_TITULO, textos.PLACAR_DUELOS_DESC + "\n\n" + linhas_do_placar(duelos or []), config.COR_AVISO),
            "abates": embed(textos.PLACAR_ABATES_TITULO, textos.PLACAR_ABATES_DESC + "\n\n" + linhas_do_placar(abates or []), config.COR_ERRO),
            "reis": embed(textos.PLACAR_REIS_TITULO, textos.PLACAR_REIS_DESC + "\n\n" + (reis or ""), config.COR_AVISO),
        }
        falharam = {chave for chave, dados in (("voz", voz), ("sessao", sessao), ("total", total), ("duelos", duelos), ("abates", abates), ("reis", reis)) if dados is None}
        return {chave: e for chave, e in embeds.items() if chave not in falharam}  # o que falhou fica como estava; lista vazia é placar válido

    async def _canal(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        from utils.helpers import canal_da_funcao

        canal = await canal_da_funcao(self.bot, guild, "placares")
        if canal is None:
            alvo = guild.get_channel(config.CANAL_PLACARES_ID)
            canal = alvo if isinstance(alvo, discord.TextChannel) else None
        return canal

    async def publicar(self, guild: discord.Guild, forcar: bool = False) -> Optional[discord.TextChannel]:
        """Publica (ou edita) os placares, UM DE CADA VEZ (com pausa entre eles). Sem `forcar`, pula o que não mudou (a menos que a mensagem
        já tenha mais de RENOVAR_APOS_S). Um placar que falha no Discord não impede os outros. Devolve o canal, ou None se não há canal."""
        async with self._trava(guild.id):  # botão do /setup e loop não publicam ao mesmo tempo (evita a 1ª mensagem duplicada)
            try:
                canal = await self._canal(guild)
            except Exception:
                log.exception("Não consegui achar o canal dos placares de %s", guild.id)
                return None
            if canal is None:
                return None
            primeiro = True
            for chave, e in (await self.montar(guild)).items():
                assinatura = json.dumps(e.to_dict(), sort_keys=True)  # sem a linha de data, que muda a cada edição
                agora = time.time()
                antes = self._ultimos.get((guild.id, chave))
                if not forcar and antes is not None and antes[0] == assinatura and agora - antes[1] < RENOVAR_APOS_S:
                    continue
                if not primeiro:
                    await asyncio.sleep(PAUSA_ENTRE_PLACARES_S)
                primeiro = False
                e.description = f"{e.description}\n\n{linha_de_data(int(agora))}"
                e.set_footer(text=textos.PLACAR_RODAPE)
                try:
                    await publicar_ou_editar(self.bot, guild, canal, f"placar_{chave}", embeds=[e])
                except Exception:  # qualquer erro (Discord, banco, rede): este placar fica como estava e os outros seguem
                    log.exception("Falha ao publicar o placar %s (os outros seguem)", chave)
                    continue
                self._ultimos[(guild.id, chave)] = (assinatura, agora)
            return canal

    async def publicar_placares(self, guild: discord.Guild) -> tuple[bool, str]:
        """Botão Placares do /setup."""
        try:
            canal = await self.publicar(guild, forcar=True)
        except discord.HTTPException:
            log.warning("Falha ao publicar os placares", exc_info=True)
            return False, textos.SETUP_ERRO_PUBLICAR
        if canal is None:
            return False, textos.SETUP_SEM_CANAL
        return True, canal.mention

    @tasks.loop(minutes=INTERVALO_MIN)
    async def atualizar(self) -> None:
        for guild in self.bot.guilds:  # um servidor com problema não impede os outros
            try:
                if await self.ligado(guild.id):
                    await self.publicar(guild)
            except Exception:
                log.exception("Erro ao atualizar os placares de %s", guild.id)

    @atualizar.before_loop
    async def _antes_atualizar(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Placares(bot))
