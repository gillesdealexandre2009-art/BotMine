"""THE THREE CROWNS (Monarquia Dimensional): o rei de cada dimensão é quem mais acumulou tempo ATIVO nela desde o lançamento.

Este cog é o cérebro. O jogo manda a cada minuto quem está ativo e em qual dimensão (POST /mc/status, campo `dims`; AFK fica de fora, veja
addon/vulpus_bp/scripts/sistemas/reis.js) e cada morte de um rei por um jogador de fora do time dele (POST /mc/reis/abate). Aqui:
  * soma o tempo, coroa quem passa o rei (cogs com a regra de desempate em database/reis.py) e rouba metade do tempo de quem morre;
  * mantém os 3 cargos do Discord (sem nenhuma permissão), os anúncios de coroação e de roubo;
  * entrega ao jogo o estado dos reis (cargos de chat, coroa, avisos) e ao site os dados públicos;
  * recebe a skin que a própria pessoa envia (/reis skin), porque o Bedrock não entrega a skin de ninguém.
Uma única fonte da verdade (o banco): se o Discord falhar, o loop de reconciliação refaz os cargos; se o jogo cair, o banco segue certo.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import quote

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_reis as T
from database.reis import DIMENSOES
from utils.helpers import canal_da_funcao, embed
from utils.permissoes import exigir_permissao
from utils.placares_fmt import formatar_duracao
from utils.skins import normalizar_skin

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.reis")
LACUNA_MAX_S = 240  # entre dois status passou mais que isto (servidor caiu): não soma o intervalo
CACHE_JOGO_S = 15.0
HISTORICO_NO_JOGO = 5
CARGO_CONFIG = "cargo_rei_{}"  # chave de config com o id do cargo de cada dimensão


def tempo(segundos: int) -> str:
    """'184h 32min' para tempos longos (horas, não dias: igual ao exemplo da exposição); curtos usam a formatação dos placares."""
    s = max(0, int(segundos))
    if s >= 3600:
        return f"{s // 3600}h {s % 3600 // 60:02d}min"
    return formatar_duracao(s)


def reinado(desde: int, agora: Optional[int] = None) -> str:
    """'12 dias', '5h' ou '40min' desde o início do reinado."""
    s = max(0, int(agora if agora is not None else time.time()) - int(desde))
    if s >= 86400:
        d = s // 86400
        return f"{d} dia" + ("s" if d != 1 else "")
    return formatar_duracao(s)


class Reis(commands.Cog):
    grupo = app_commands.Group(name="reis", description="THE THREE CROWNS: os reis das três dimensões.", guild_only=True)
    skin_grupo = app_commands.Group(name="skin", description="A sua skin do Minecraft para o site e a exposição dos reis.", parent=grupo)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self._ts: dict[int, float] = {}  # servidor -> quando chegou o último status (para somar só o intervalo real)
        self._avisos: list[str] = []  # mensagens para o chat do jogo (coroação e roubo), esvaziadas quando o jogo busca
        self._trava: dict[int, asyncio.Lock] = {}
        self._cache_jogo: dict[int, tuple[float, dict[str, Any]]] = {}
        self._ultima_sync: dict[int, float] = {}

    async def cog_load(self) -> None:
        self.reconciliar.start()

    async def cog_unload(self) -> None:
        self.reconciliar.cancel()

    # ------------------------------------------------------------------ configuração
    def _lock(self, gid: int) -> asyncio.Lock:
        return self._trava.setdefault(gid, asyncio.Lock())

    async def ligado(self, gid: int) -> bool:
        return bool(await self.bot.banco.ajuste(gid, "reis_ligado"))

    # ------------------------------------------------------------------ entrada do jogo
    async def registrar_status(self, gid: int, ativos: list[tuple[str, str]]) -> None:
        """`ativos`: (nick, dimensão) de quem está ATIVO agora (o jogo já tirou AFK e lugares especiais). Soma o intervalo e coroa."""
        agora = time.time()
        antes, self._ts[gid] = self._ts.get(gid), agora
        if not await self.ligado(gid):
            return
        banco = self.bot.banco
        delta = int(agora - antes) if antes is not None else 0
        if 0 < delta <= LACUNA_MAX_S and ativos:
            await banco.rei_somar(gid, [(dim, banco.norm_mc(n), n) for n, dim in ativos if dim in DIMENSOES], delta)
        eventos = await banco.rei_avaliar(gid)
        if eventos:
            await self._depois_de_coroar(gid, eventos)

    async def abate(self, gid: int, matador: str, vitima: str) -> dict[str, Any]:
        """Um jogador de FORA do time matou outro jogador (o jogo já filtrou minigame e time). Se a vítima é rei, perde metade do tempo."""
        if not await self.ligado(gid):
            return {"ok": False, "motivo": "desligado", "avisos": []}
        r = await self.bot.banco.rei_roubar(gid, matador, vitima)
        if r["ok"]:
            for roubo in r["roubos"]:
                nome_dim = T.DIMENSOES[roubo["dimensao"]]
                self._avisos.append(T.JOGO_ROUBO.format(matador=matador, vitima=roubo["vitima"], dim=nome_dim[5], tempo=tempo(roubo["segundos"])))
            await self._anunciar_roubos(gid, matador, r["roubos"])
            if r["coroacoes"]:
                await self._depois_de_coroar(gid, r["coroacoes"])
            self._cache_jogo.pop(gid, None)
            await self._atualizar_placar(gid)
        return {"ok": r["ok"], "motivo": r["motivo"], "avisos": self.esvaziar_avisos()}

    def esvaziar_avisos(self) -> list[str]:
        avisos, self._avisos = self._avisos[:20], self._avisos[20:]
        return avisos

    # ------------------------------------------------------------------ coroação, cargos e anúncios
    async def _depois_de_coroar(self, gid: int, eventos: list[dict[str, Any]]) -> None:
        self._cache_jogo.pop(gid, None)
        guild = self.bot.get_guild(gid)
        for ev in eventos:
            dim = ev["dimensao"]
            nome = ev["novo"]["nome"]
            nome_dim = T.DIMENSOES[dim]
            if ev["antigo"] is None:
                self._avisos.append(T.JOGO_ANUNCIO_PRIMEIRO.format(dim=nome_dim[5], nome=nome))
            else:
                self._avisos.append(T.JOGO_ANUNCIO.format(dim=nome_dim[5], nome=nome))
            log.info("Coroação: %s agora é rei do %s", nome, dim)
            if guild is not None:
                try:
                    await self._anunciar_coroacao(guild, ev)
                except Exception:
                    log.exception("Não consegui anunciar a coroação (%s)", dim)
        if guild is not None:
            try:
                await self.sincronizar_cargos(guild)
            except Exception:
                log.exception("Não consegui sincronizar os cargos dos reis")
        await self._atualizar_placar(gid)

    async def _canal(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        canal = await canal_da_funcao(self.bot, guild, "reis")
        if canal is None:
            canal = await canal_da_funcao(self.bot, guild, "placares")
        return canal if isinstance(canal, discord.TextChannel) else None

    async def _atualizar_placar(self, gid: int) -> None:
        """O placar "Os Três Reis" muda na hora (não espera a volta de 30 min dos placares). Só edita o que mudou."""
        guild = self.bot.get_guild(gid)
        placares = self.bot.get_cog("Placares")
        if guild is None or placares is None:
            return
        try:
            await placares.publicar(guild)  # type: ignore[attr-defined]
        except Exception:
            log.exception("Não consegui atualizar o placar dos reis")

    async def _anunciar_coroacao(self, guild: discord.Guild, ev: dict[str, Any]) -> None:
        canal = await self._canal(guild)
        if canal is None:
            return
        dim = ev["dimensao"]
        nome_dim, emoji, coroa, cor, *_ = T.DIMENSOES[dim]
        nome = ev["novo"]["nome"]
        texto = (T.ANUNCIO_PRIMEIRO.format(dim=nome_dim, nome=nome) if ev["antigo"] is None else T.ANUNCIO[dim].format(nome=nome))
        if ev["antigo"] is not None:
            texto += "\n\n" + T.ANUNCIO_ANTIGO.format(antigo=ev["antigo"]["nome"])
        e = embed(T.ANUNCIO_TITULO, texto, cor)
        e.set_author(name=f"{emoji} {coroa}")
        e.set_footer(text=T.SUBTITULO)
        await canal.send(embed=e, allowed_mentions=discord.AllowedMentions.none())

    async def _anunciar_roubos(self, gid: int, matador: str, roubos: list[dict[str, Any]]) -> None:
        guild = self.bot.get_guild(gid)
        canal = await self._canal(guild) if guild is not None else None
        if canal is None:
            return
        for r in roubos:
            nome_dim = T.DIMENSOES[r["dimensao"]][0]
            try:
                await canal.send(T.ROUBO_DISCORD.format(matador=matador, vitima=r["vitima"], dim=nome_dim, tempo=tempo(r["segundos"])), allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                log.warning("Não consegui avisar o roubo no canal", exc_info=True)

    async def _cargo(self, guild: discord.Guild, dim: str) -> Optional[discord.Role]:
        """O cargo do rei da dimensão (cria se faltar). Nunca leva permissão nenhuma."""
        banco = self.bot.banco
        cargo = guild.get_role(await banco.get_config_int(guild.id, CARGO_CONFIG.format(dim)) or 0)
        if cargo is not None:
            return cargo
        _n, _e, _c, cor, nome_cargo, _j = T.DIMENSOES[dim]
        try:
            cargo = await guild.create_role(
                name=nome_cargo, colour=discord.Colour(cor), hoist=True, mentionable=False, permissions=discord.Permissions.none(),
                reason="THE THREE CROWNS: cargo do rei da dimensão",
            )
        except discord.HTTPException:
            log.warning("Não consegui criar o cargo %s", nome_cargo, exc_info=True)
            return None
        await banco.set_config(guild.id, CARGO_CONFIG.format(dim), str(cargo.id))
        try:  # ícone do cargo só existe em servidor com nível de boost suficiente
            await cargo.edit(unicode_emoji="👑", reason="THE THREE CROWNS")
        except (discord.HTTPException, TypeError):
            pass
        return cargo

    async def _membro_do_rei(self, guild: discord.Guild, nome: str) -> Optional[discord.Member]:
        vinculo = await self.bot.banco.mc_vinculo_por_nome(guild.id, nome)
        if vinculo is None:
            return None
        return guild.get_member(int(vinculo["user_id"]))

    async def sincronizar_cargos(self, guild: discord.Guild) -> str:
        """Cada cargo só no rei da dimensão (a conta do Minecraft tem que estar ligada ao Discord); tira de quem perdeu o trono."""
        async with self._lock(guild.id):
            estado = await self.bot.banco.rei_estado(guild.id)
            trocas = 0
            for dim in DIMENSOES:
                cargo = await self._cargo(guild, dim)
                if cargo is None:
                    continue
                rei = estado.get(dim)
                dono = await self._membro_do_rei(guild, rei["nome"]) if rei and await self.ligado(guild.id) else None
                for m in list(cargo.members):
                    if dono is None or m.id != dono.id:
                        try:
                            await m.remove_roles(cargo, reason="THE THREE CROWNS: perdeu o trono")
                            trocas += 1
                        except discord.HTTPException:
                            log.warning("Não consegui tirar %s de %s", cargo.name, m, exc_info=True)
                if dono is not None and cargo not in dono.roles:
                    try:
                        await dono.add_roles(cargo, reason="THE THREE CROWNS: coroado")
                        trocas += 1
                    except discord.HTTPException:
                        log.warning("Não consegui dar %s a %s", cargo.name, dono, exc_info=True)
            self._ultima_sync[guild.id] = time.time()
            return f"{trocas} cargo(s) ajustado(s)." if trocas else "Tudo já estava certo."

    @tasks.loop(minutes=5)
    async def reconciliar(self) -> None:
        """Recuperação: de tempos em tempos refaz a coroação e os cargos a partir do banco (uma falha do Discord não deixa reis diferentes)."""
        for guild in self.bot.guilds:
            try:
                if not await self.ligado(guild.id):
                    continue
                cada = int(await self.bot.banco.ajuste(guild.id, "reis_sync_min")) * 60
                if time.time() - self._ultima_sync.get(guild.id, 0) < cada:
                    continue
                eventos = await self.bot.banco.rei_avaliar(guild.id)
                if eventos:
                    await self._depois_de_coroar(guild.id, eventos)
                else:
                    await self.sincronizar_cargos(guild)
            except Exception:
                log.exception("Erro ao reconciliar os reis de %s", guild.id)

    @reconciliar.before_loop
    async def _antes(self) -> None:
        await self.bot.wait_until_ready()

    # ------------------------------------------------------------------ o que o jogo e o site leem
    async def para_o_jogo(self, gid: int) -> dict[str, Any]:
        """Estado enxuto para o addon (vem junto da resposta do /mc/status): configuração, reis, top 3 e últimos reinados."""
        banco = self.bot.banco
        achado = self._cache_jogo.get(gid)
        if achado is None or time.monotonic() - achado[0] > CACHE_JOGO_S:
            estado = await banco.rei_estado(gid)
            reis = {d: ({"n": estado[d]["nome"], "desde": int(estado[d]["coroado_em"]), "s": int(estado[d]["segundos"])} if d in estado else None) for d in DIMENSOES}
            top = {d: [{"n": r["nome"], "s": int(r["segundos"])} for r in await banco.rei_topo(gid, d, 3)] for d in DIMENSOES}
            hist = [{"d": r["dimensao"], "n": r["nome"], "dur": int(r["duracao_s"])} for r in await banco.rei_historico(gid, HISTORICO_NO_JOGO)]
            cfg = {
                "ligado": int(await banco.ajuste(gid, "reis_ligado")),
                "afk_s": int(await banco.ajuste(gid, "reis_afk_s")),
                "coroas": int(await banco.ajuste(gid, "reis_coroas")),
                "particulas": int(await banco.ajuste(gid, "reis_particulas")),
            }
            achado = (time.monotonic(), {"v": 1, "cfg": cfg, "reis": reis, "top": top, "hist": hist})
            self._cache_jogo[gid] = achado
        return {**achado[1], "avisos": self.esvaziar_avisos()}

    async def dados_publicos(self, guild: discord.Guild) -> dict[str, Any]:
        """O que o site mostra (sem dado pessoal além do nick do jogo; quem tem perfil privado vira 'oculto' e sem skin)."""
        banco = self.bot.banco
        gid = guild.id
        estado = await banco.rei_estado(gid)
        privados = await banco.site_privados(gid)

        async def oculto(nome: str) -> bool:
            v = await banco.mc_vinculo_por_nome(gid, nome)
            return v is not None and int(v["user_id"]) in privados

        reis: dict[str, Any] = {}
        for dim in DIMENSOES:
            r = estado.get(dim)
            if r is None:
                reis[dim] = None
                continue
            escondido = await oculto(r["nome"])
            tem_skin = (not escondido) and await banco.rei_skin_tem(gid, r["nome"])
            reis[dim] = {
                "nome": "Soberano oculto" if escondido else r["nome"],
                "segundos": int(r["segundos"]),
                "coroado_em": int(r["coroado_em"]),
                "skin": f"/painel/api/publico/reis/skin?nome={quote(r['nome'])}" if tem_skin else None,
            }
        historico = []
        for h in await banco.rei_historico(gid, 40):
            escondido = await oculto(h["nome"])
            historico.append(
                {"dimensao": h["dimensao"], "nome": "Soberano oculto" if escondido else h["nome"], "coroado_em": int(h["coroado_em"]), "fim": int(h["fim"]),
                 "duracao_s": int(h["duracao_s"]), "maximo_s": int(h["maximo_s"])}
            )
        marcos = [int(r["coroado_em"]) for r in estado.values()] + [int(h["coroado_em"]) for h in historico]
        return {"ativo": await self.ligado(gid), "desde": min(marcos) if marcos else None, "reis": reis, "historico": historico}

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="tronos", description="Quem governa cada dimensão agora.")
    @app_commands.checks.cooldown(1, 10.0)
    async def tronos(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        if not await self.ligado(gid):
            await interaction.response.send_message(T.SISTEMA_DESLIGADO, ephemeral=True)
            return
        estado = await self.bot.banco.rei_estado(gid)
        linhas = []
        for dim, (nome_dim, emoji, coroa, *_r) in T.DIMENSOES.items():
            r = estado.get(dim)
            if r is None:
                linhas.append(f"{emoji} **{nome_dim}** · *{coroa}*\n{T.TRONO_VAZIO}")
            else:
                linhas.append(f"{emoji} **{nome_dim}** · *{coroa}*\n👑 **{r['nome']}**: {tempo(int(r['segundos']))} · reina há {reinado(int(r['coroado_em']))}")
        e = embed(T.TITULO_TRONOS, "\n\n".join(linhas) + "\n\n" + T.REGRA, config.COR_AVISO)
        e.set_footer(text=T.SUBTITULO)
        await interaction.response.send_message(embed=e)

    @grupo.command(name="meu-tempo", description="Seu tempo em cada dimensão e a sua posição.")
    @app_commands.checks.cooldown(1, 10.0)
    async def meu_tempo(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        vinculo = await self.bot.banco.mc_vinculo_de_usuario(gid, interaction.user.id)
        if vinculo is None:
            await interaction.response.send_message(T.SEM_VINCULO, ephemeral=True)
            return
        nick = str(vinculo["mc_nome"])
        tempos = await self.bot.banco.rei_tempo_de(gid, self.bot.banco.norm_mc(nick))
        if not any(tempos.values()):
            await interaction.response.send_message(T.SEM_TEMPO, ephemeral=True)
            return
        linhas = []
        for dim, (nome_dim, emoji, *_r) in T.DIMENSOES.items():
            seg = tempos[dim]
            pos = await self.bot.banco.rei_posicao(gid, dim, seg) if seg else None
            linhas.append(f"{emoji} **{nome_dim}**: {tempo(seg)}" + (f" · {pos}º lugar" if pos else ""))
        await interaction.response.send_message(embed=embed(f"⏳ Seu tempo dimensional ({nick})", "\n".join(linhas), config.COR_INFO), ephemeral=True)

    @grupo.command(name="top", description="Os que mais acumularam tempo em uma dimensão.")
    @app_commands.describe(dimensao="Qual dimensão")
    @app_commands.choices(dimensao=[app_commands.Choice(name=v[0], value=k) for k, v in T.DIMENSOES.items()])
    @app_commands.checks.cooldown(1, 10.0)
    async def top(self, interaction: discord.Interaction, dimensao: app_commands.Choice[str]) -> None:
        gid = interaction.guild_id or 0
        nome_dim, emoji, coroa, cor, *_r = T.DIMENSOES[dimensao.value]
        linhas = [f"{['🥇', '🥈', '🥉', '4.', '5.'][i]} **{r['nome']}**: {tempo(int(r['segundos']))}" for i, r in enumerate(await self.bot.banco.rei_topo(gid, dimensao.value, 5))]
        await interaction.response.send_message(embed=embed(f"{emoji} {nome_dim} · {coroa}", "\n".join(linhas) or T.TRONO_VAZIO, cor))

    @grupo.command(name="historico", description="Os últimos reinados encerrados.")
    @app_commands.checks.cooldown(1, 10.0)
    async def historico(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        linhas = []
        for h in await self.bot.banco.rei_historico(gid, 10):
            nome_dim, emoji, *_r = T.DIMENSOES[h["dimensao"]]
            linhas.append(f"{emoji} **{h['nome']}** ({nome_dim}) · reinou {tempo(int(h['duracao_s']))} · recorde {tempo(int(h['maximo_s']))}")
        await interaction.response.send_message(embed=embed("📜 Legacy of Kings", "\n".join(linhas) or T.HISTORICO_VAZIO, config.COR_INFO))

    @grupo.command(name="sincronizar", description="(Equipe) Confere a coroação e refaz os cargos dos reis.")
    @exigir_permissao("settings.manage")
    @app_commands.checks.cooldown(1, 30.0)
    async def sincronizar(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        gid = interaction.guild_id or 0
        eventos = await self.bot.banco.rei_avaliar(gid)
        if eventos:
            await self._depois_de_coroar(gid, eventos)
        resumo = await self.sincronizar_cargos(interaction.guild)  # type: ignore[arg-type]
        await interaction.followup.send(T.SINCRONIZADO.format(trocas=resumo), ephemeral=True)

    # ---- skin enviada pela própria pessoa
    @skin_grupo.command(name="enviar", description="Envie o PNG da sua skin (64x64) para aparecer no site e na exposição dos reis.")
    @app_commands.describe(arquivo="O arquivo PNG da sua skin do Minecraft")
    @app_commands.checks.cooldown(1, 15.0)
    async def skin_enviar(self, interaction: discord.Interaction, arquivo: discord.Attachment) -> None:
        gid = interaction.guild_id or 0
        vinculo = await self.bot.banco.mc_vinculo_de_usuario(gid, interaction.user.id)
        if vinculo is None:
            await interaction.response.send_message(T.SEM_VINCULO, ephemeral=True)
            return
        if arquivo.size > 200 * 1024:
            await interaction.response.send_message(T.SKIN_ERRO_ARQUIVO + "\n" + T.SKIN_COMO_PEGAR, ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            bruto = await arquivo.read()
        except discord.HTTPException:
            await interaction.followup.send(T.SKIN_ERRO_ARQUIVO, ephemeral=True)
            return
        png = normalizar_skin(bruto)
        if png is None:
            await interaction.followup.send(T.SKIN_ERRO_ARQUIVO + "\n" + T.SKIN_COMO_PEGAR, ephemeral=True)
            return
        nick = str(vinculo["mc_nome"])
        await self.bot.banco.rei_skin_gravar(gid, nick, png, interaction.user.id)
        await interaction.followup.send(T.SKIN_ENVIADA.format(nome=nick), ephemeral=True)

    @skin_grupo.command(name="remover", description="Apaga a skin que você enviou.")
    @app_commands.checks.cooldown(1, 10.0)
    async def skin_remover(self, interaction: discord.Interaction) -> None:
        gid = interaction.guild_id or 0
        vinculo = await self.bot.banco.mc_vinculo_de_usuario(gid, interaction.user.id)
        ok = vinculo is not None and await self.bot.banco.rei_skin_remover(gid, str(vinculo["mc_nome"]))
        await interaction.response.send_message(T.SKIN_REMOVIDA if ok else T.SKIN_NAO_TEM, ephemeral=True)

    @skin_grupo.command(name="ver", description="Mostra a skin que você enviou.")
    @app_commands.checks.cooldown(1, 10.0)
    async def skin_ver(self, interaction: discord.Interaction) -> None:
        import io

        gid = interaction.guild_id or 0
        vinculo = await self.bot.banco.mc_vinculo_de_usuario(gid, interaction.user.id)
        png = await self.bot.banco.rei_skin_obter(gid, str(vinculo["mc_nome"])) if vinculo is not None else None
        if png is None:
            await interaction.response.send_message(T.SKIN_NAO_TEM, ephemeral=True)
            return
        await interaction.response.send_message(file=discord.File(io.BytesIO(png), filename="skin.png"), ephemeral=True)


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Reis(bot))
