"""Canal do Instagram: cada membro liga o @ do próprio perfil e manda posts (imagem + legenda) para o canal, onde a galera curte e denuncia.

* `/instagram vincular @usuario` liga o perfil (a Kiza NÃO confere se o @ é da pessoa: ele aparece só como link). Um @ por pessoa e cada @ em uma pessoa.
* `/instagram postar` (imagem, legenda e link do post opcionais) republica a imagem no canal, em um post da Kiza com botões ❤️ curtir,
  🚩 denunciar e 🗑️ remover (quem postou ou a equipe). A imagem fica na mensagem da Kiza (o link do anexo de quem postou expira).
* Regras: sem conteúdo adulto/violento/ofensivo. Limites por dia e intervalo (ajustes). Denúncias de N pessoas diferentes tiram o post do ar:
  a Kiza apaga a mensagem e manda a imagem para o log da equipe, que decide a sanção.
* O canal é o da função "instagram" do /setup (ou um canal com "instagram" no nome). Mensagens soltas de quem não é da equipe são apagadas.
"""
from __future__ import annotations

import io
import logging
import os
import asyncio
import re
import secrets
import sqlite3
import time
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import commands, tasks

import config
import textos_instagram as T
from site_api import url_painel
from utils import cofre
from utils import instagram_api as API
from utils.helpers import CANAL_ESPELHO, canal_da_funcao, embed, enviar_log, publicar_ou_editar, responder, truncar
from utils.permissoes import checar_membro, exigir_nivel, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.instagram")
COR = 0xE1306C  # rosa do Instagram
TAMANHO_MAX = 8 * 1024 * 1024
TIPOS_IMAGEM = {"image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg", "image/webp": "webp", "image/gif": "gif"}
LEGENDA_MAX = 300
LEMBRETE_MIN_S = 600  # quem pede de novo o mesmo @ só reenvia o aviso à equipe depois disto
USUARIO_RE = re.compile(r"^[a-z0-9._]{1,30}$")
HOSTS = {"instagram.com", "www.instagram.com", "instagr.am", "www.instagr.am"}
CONVITE_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:discord\.gg|discord(?:app)?\.com/invite)/\S+", re.I)
MENCAO_RE = re.compile(r"<@[!&]?\d+>|@everyone|@here", re.I)


# ------------------------------------------------------------------ funções puras (testáveis)
def normalizar_usuario(texto: str) -> Optional[str]:
    """'@Fulano.Silva', 'instagram.com/fulano.silva/' ou a URL completa -> 'fulano.silva'. None se não parece um usuário do Instagram."""
    t = (texto or "").strip().lower()
    if not t:
        return None
    if "instagram.com" in t or "instagr.am" in t:
        t = t if "//" in t else "https://" + t
        partes = [p for p in urlparse(t).path.split("/") if p]
        if not partes:
            return None
        t = partes[0]
    t = t.lstrip("@")
    if not USUARIO_RE.match(t) or t.startswith(".") or t.endswith(".") or ".." in t:
        return None
    return t


def link_do_perfil(usuario: str) -> str:
    return f"https://instagram.com/{usuario}"


def validar_link(texto: str) -> Optional[str]:
    """'' se não mandou link, o link limpo se for do instagram.com (https), ou None se for inválido."""
    t = (texto or "").strip()
    if not t:
        return ""
    if len(t) > 200 or any(c.isspace() for c in t):
        return None
    try:
        u = urlparse(t)
    except ValueError:
        return None
    if u.scheme != "https" or (u.hostname or "").lower() not in HOSTS:
        return None
    return t


def limpar_legenda(texto: str) -> str:
    """Sem menções (@everyone, @cargo, @pessoa), sem convites de outros servidores, sem linhas em branco demais, até 300 letras."""
    t = MENCAO_RE.sub("", texto or "")
    t = CONVITE_RE.sub("", t)
    t = re.sub(r"\n{3,}", "\n\n", t.replace("\r", "")).strip()
    return t[:LEGENDA_MAX].strip()


def checar_anexo(content_type: Optional[str], tamanho: int) -> Optional[str]:
    """None se a imagem serve; senão 'tipo' ou 'tamanho'."""
    base = (content_type or "").split(";")[0].strip().lower()
    if base not in TIPOS_IMAGEM:
        return "tipo"
    return "tamanho" if tamanho > TAMANHO_MAX else None


def extensao(content_type: Optional[str]) -> str:
    return TIPOS_IMAGEM.get((content_type or "").split(";")[0].strip().lower(), "png")


def checar_limites(agora: int, ultimo: int, posts_24h: int, intervalo_min: int, max_dia: int) -> Optional[tuple[str, int]]:
    """None se pode postar; ('dia', 0) se bateu o limite do dia; ('intervalo', segundos que faltam) se postou há pouco."""
    if posts_24h >= max_dia:
        return ("dia", 0)
    falta = ultimo + intervalo_min * 60 - agora
    if intervalo_min > 0 and ultimo and falta > 0:
        return ("intervalo", falta)
    return None


def texto_falta(segundos: int) -> str:
    m, s = divmod(max(0, int(segundos)), 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"


def deve_retirar(denuncias: int, limite: int) -> bool:
    return denuncias >= max(1, limite)


_ALFABETO_CODIGO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem 0/O, 1/I/L: fácil de copiar para a bio


def gerar_codigo() -> str:
    """Código aleatório para a bio (ex.: VULPUS-7K3QXD). Só quem recebeu sabe qual é."""
    return "VULPUS-" + "".join(secrets.choice(_ALFABETO_CODIGO) for _ in range(6))


# ------------------------------------------------------------------ botões (sobrevivem a reinício)
class BotaoInsta(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:insta:(?P<acao>curtir|denunciar|remover):(?P<id>[0-9]+)"):
    def __init__(self, acao: str, post_id: int, rotulo: str = "", emoji: Optional[str] = None, estilo: discord.ButtonStyle = discord.ButtonStyle.secondary) -> None:
        super().__init__(discord.ui.Button(label=rotulo or None, emoji=emoji, style=estilo, custom_id=f"kiza:insta:{acao}:{post_id}"))
        self.acao = acao
        self.post_id = post_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoInsta":  # type: ignore[override]
        return cls(match["acao"], int(match["id"]), item.label or "", str(item.emoji) if item.emoji else None, item.style)

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Instagram")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.botao(interaction, self.acao, self.post_id)


class BotaoPedido(discord.ui.DynamicItem[discord.ui.Button], template=r"kiza:instv:(?P<acao>aprovar|recusar):(?P<uid>[0-9]+)"):
    """Aprovar ou recusar um pedido de vínculo (só a equipe)."""

    def __init__(self, acao: str, user_id: int) -> None:
        super().__init__(
            discord.ui.Button(
                label="Aprovar" if acao == "aprovar" else "Recusar",
                emoji="✅" if acao == "aprovar" else "❌",
                style=discord.ButtonStyle.success if acao == "aprovar" else discord.ButtonStyle.danger,
                custom_id=f"kiza:instv:{acao}:{user_id}",
            )
        )
        self.acao = acao
        self.user_id = user_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match) -> "BotaoPedido":  # type: ignore[override]
        return cls(match["acao"], int(match["uid"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Instagram")  # type: ignore[attr-defined]
        if cog is not None:
            await cog.decidir(interaction, self.acao, self.user_id)


def view_pedido(user_id: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoPedido("aprovar", user_id))
    view.add_item(BotaoPedido("recusar", user_id))
    return view


def view_post(post_id: int, curtidas: int) -> discord.ui.View:
    view = discord.ui.View(timeout=None)
    view.add_item(BotaoInsta("curtir", post_id, T.BOTAO_CURTIR.format(n=curtidas), "❤️"))
    view.add_item(BotaoInsta("denunciar", post_id, T.BOTAO_DENUNCIAR, "🚩"))
    view.add_item(BotaoInsta("remover", post_id, T.BOTAO_REMOVER, "🗑️"))
    return view


def embed_post(post_id: int, autor: discord.abc.User, usuario: str, legenda: str, link: str, nome_arquivo: str, extra: str = "") -> discord.Embed:
    e = discord.Embed(description=legenda or None, color=COR)
    e.set_author(name=T.POST_PERFIL.format(usuario=usuario), url=link_do_perfil(usuario), icon_url=autor.display_avatar.url)
    if nome_arquivo:
        e.set_image(url=f"attachment://{nome_arquivo}")
    e.add_field(name="Por", value=autor.mention, inline=True)
    if link:
        e.add_field(name="Post no Instagram", value=f"[Abrir]({link})", inline=True)
    if extra:
        e.add_field(name="\u200b", value=extra, inline=False)
    e.set_footer(text=T.POST_RODAPE.format(id=post_id))
    return e


def extra_da_midia(m: dict) -> str:
    """Aviso do tipo da mídia (vídeo e álbum só mostram a capa)."""
    tipo = str(m.get("media_type", "")).upper()
    return T.POST_VIDEO if tipo == "VIDEO" else T.POST_ALBUM if tipo == "CAROUSEL_ALBUM" else ""


# ------------------------------------------------------------------ cog
class Instagram(commands.Cog):
    grupo = app_commands.Group(name="instagram", description="Mostre seus posts do Instagram no canal da toca.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot
        self.http = API.Http()
        self._avisou_parou: set[tuple[int, int]] = set()

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoInsta, BotaoPedido)
        self.olhar.start()
        self.renovar.start()

    async def cog_unload(self) -> None:
        self.olhar.cancel()
        self.renovar.cancel()
        await self.http.fechar()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await checar_membro(interaction)

    # ------------------------------------------------------------------ comandos
    @grupo.command(name="vincular", description="Pede para ligar o @ do seu Instagram (a equipe confere e aprova).")
    @app_commands.describe(usuario="Seu @ ou o link do seu perfil")
    async def vincular(self, interaction: discord.Interaction, usuario: str) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        banco = self.bot.banco
        limpo = normalizar_usuario(usuario)
        if limpo is None:
            return await responder(interaction, T.USUARIO_INVALIDO)
        atual = await banco.insta_vinculo(guild.id, interaction.user.id)
        if atual and atual["estado"] == "aprovado" and atual["usuario"] == limpo:
            return await responder(interaction, T.JA_APROVADO)
        if await banco.insta_arroba_em_uso(guild.id, limpo, interaction.user.id):
            return await responder(interaction, T.ARROBA_EM_USO)
        canal = await self.canal_equipe(guild)
        if canal is None:
            return await responder(interaction, T.SEM_CANAL_EQUIPE)
        agora_s = int(time.time())
        if atual and atual["estado"] == "pendente" and atual["usuario"] == limpo:
            if agora_s - int(atual["criado_em"]) < LEMBRETE_MIN_S:
                return await responder(interaction, T.PEDIDO_JA_ENVIADO.format(usuario=limpo, codigo=atual["codigo"]))
            codigo = atual["codigo"] or gerar_codigo()  # mesmo código: o aviso antigo da equipe continua valendo
        else:
            codigo = gerar_codigo()
        corpo = T.PEDIDO_CORPO.format(pessoa=interaction.user.mention, pessoa_id=interaction.user.id, usuario=limpo, link=link_do_perfil(limpo), codigo=codigo)
        cargos = await self.cargos_da_equipe(guild)
        aviso = T.PEDIDO_AVISO_EQUIPE.format(cargos=" ".join(c.mention for c in cargos)) if cargos else None
        try:  # primeiro avisa a equipe; só depois grava o pedido (se o aviso falhar, o vínculo que a pessoa já tinha não se perde)
            await canal.send(
                aviso, embed=embed(T.PEDIDO_TITULO, corpo, COR), view=view_pedido(interaction.user.id), allowed_mentions=discord.AllowedMentions(roles=cargos, users=False, everyone=False)
            )
        except discord.HTTPException:
            log.warning("Não consegui mandar o pedido de vínculo do Instagram para a equipe", exc_info=True)
            return await responder(interaction, T.SEM_CANAL_EQUIPE)
        await banco.insta_pedir(guild.id, interaction.user.id, limpo, codigo)
        await responder(interaction, T.PEDIDO_ENVIADO.format(usuario=limpo, link=link_do_perfil(limpo), codigo=codigo))

    async def cargos_da_equipe(self, guild: discord.Guild) -> list[discord.Role]:
        """Cargos da equipe (nível Staff para cima) que podem ser mencionados, para avisar que há pedido esperando (no máximo 5)."""
        mapa = await self.bot.banco.mapa_niveis(guild.id)
        cargos = [guild.get_role(i) for i, n in mapa.items() if n >= config.NIVEL_STAFF]
        return [c for c in cargos if c is not None and not c.is_default()][:5]

    async def canal_equipe(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        """Onde a equipe recebe os pedidos: o canal de logs de moderação do /setup (ou, se faltar, o registro de decisões da equipe)."""
        for chave in ("canal_logs_mod", CANAL_ESPELHO["decisoes"]):
            canal_id = await self.bot.banco.get_config_int(guild.id, chave)
            canal = guild.get_channel(canal_id) if canal_id else None
            if isinstance(canal, discord.TextChannel):
                perms = canal.permissions_for(guild.me)
                if perms.view_channel and perms.send_messages and perms.embed_links:
                    return canal
        return None

    async def _encerrar_pedido(self, interaction: discord.Interaction, texto: str) -> None:
        """Pedido que não vale mais: tira os botões da mensagem (não dá para clicar de novo) e explica."""
        try:
            await interaction.response.edit_message(view=None)
        except discord.HTTPException:
            pass
        await responder(interaction, texto)

    async def decidir(self, interaction: discord.Interaction, acao: str, user_id: int) -> None:
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            return
        nivel = await nivel_do_membro(self.bot, interaction.user)
        if nivel < config.NIVEL_STAFF:
            return await responder(interaction, T.PEDIDO_SEM_PODER)
        banco = self.bot.banco
        vinculo = await banco.insta_vinculo(guild.id, user_id)
        if vinculo is None or vinculo["estado"] != "pendente":
            return await self._encerrar_pedido(interaction, T.PEDIDO_SUMIU)  # decidido por outra pessoa, desligado, ou já aprovado pela conexão oficial
        mensagem = interaction.message
        texto_msg = (mensagem.embeds[0].description or "") if mensagem and mensagem.embeds else ""
        if vinculo["codigo"] and texto_msg and vinculo["codigo"] not in texto_msg:
            return await self._encerrar_pedido(interaction, T.PEDIDO_VELHO)  # a pessoa pediu outro @ depois: esta mensagem é de um pedido antigo
        if acao == "aprovar" and user_id == interaction.user.id and nivel < config.NIVEL_ADMIN:
            return await responder(interaction, T.PEDIDO_PROPRIO)
        r = await banco.insta_decidir(guild.id, user_id, acao == "aprovar", interaction.user.id)
        if r == "sem_pedido":
            return await self._encerrar_pedido(interaction, T.PEDIDO_SUMIU)
        if r == "em_uso":
            return await responder(interaction, T.PEDIDO_EM_USO)
        rotulo = (T.PEDIDO_APROVADO if acao == "aprovar" else T.PEDIDO_RECUSADO).format(staff=interaction.user.display_name)
        try:
            e = mensagem.embeds[0] if mensagem and mensagem.embeds else embed(T.PEDIDO_TITULO, "", COR)
            e.add_field(name="Decisão", value=rotulo, inline=False)
            await interaction.response.edit_message(embed=e, view=None)
        except discord.HTTPException:
            await responder(interaction, rotulo)
        usuario = vinculo["usuario"]
        membro = guild.get_member(user_id)
        if membro is not None:
            try:
                await membro.send((T.DM_APROVADO if acao == "aprovar" else T.DM_RECUSADO).format(usuario=usuario))
            except discord.HTTPException:
                pass

    @grupo.command(name="pendentes", description="(Equipe) Lista os pedidos de vínculo do Instagram esperando aprovação.")
    @exigir_nivel(config.NIVEL_STAFF)
    async def pendentes(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        lista = await self.bot.banco.insta_pendentes(guild.id, 10)
        if not lista:
            return await responder(interaction, T.SEM_PENDENTES)
        await interaction.response.defer(ephemeral=True)
        await responder(interaction, T.PENDENTES_CABECALHO.format(n=len(lista)))
        for p in lista:
            corpo = T.PEDIDO_CORPO.format(pessoa=f"<@{p['user_id']}>", pessoa_id=p["user_id"], usuario=p["usuario"], link=link_do_perfil(p["usuario"]), codigo=p["codigo"])
            corpo += "\n" + T.PEDIDO_CRIADO_EM.format(quando=p["criado_em"])
            await responder(interaction, embed=embed(T.PEDIDO_TITULO, corpo, COR), view=view_pedido(p["user_id"]), allowed_mentions=discord.AllowedMentions.none())

    # ------------------------------------------------------------------ conexão oficial (posts automáticos)
    @staticmethod
    def app_configurado() -> bool:
        return bool(os.getenv("INSTAGRAM_APP_ID", "").strip() and os.getenv("INSTAGRAM_APP_SECRET", "").strip() and cofre.disponivel())

    @grupo.command(name="conectar", description="Conecta o seu Instagram (Business ou Creator) para a Kiza repostar os seus posts novos aqui.")
    async def conectar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        if not self.app_configurado():
            return await responder(interaction, T.AUTO_DESLIGADO_SERVIDOR)
        if not await self.bot.banco.ajuste(guild.id, "instagram_ligado"):
            return await responder(interaction, T.DESLIGADO)
        if await canal_da_funcao(self.bot, guild, "instagram") is None:
            return await responder(interaction, T.SEM_CANAL)
        state = secrets.token_urlsafe(24)
        await self.bot.banco.insta_oauth_criar(state, guild.id, interaction.user.id)
        view = discord.ui.View(timeout=None)
        view.add_item(discord.ui.Button(label=T.BOTAO_CONECTAR, style=discord.ButtonStyle.link, url=f"{url_painel()}/instagram/entrar?s={state}"))
        await responder(interaction, embed=embed(T.PERFIL_TITULO.format(nome="Instagram"), T.CONECTAR_CORPO, COR), view=view)

    async def conectar_conta(self, guild_id: int, user_id: int, codigo: str) -> tuple[bool, str]:
        """Termina a conexão depois do login no Instagram. Devolve (deu certo, mensagem para a pessoa). Nunca levanta."""
        banco = self.bot.banco
        id_app, segredo = os.getenv("INSTAGRAM_APP_ID", "").strip(), os.getenv("INSTAGRAM_APP_SECRET", "").strip()
        try:
            curto, _uid = await API.trocar_codigo(self.http, id_app, segredo, f"{url_painel()}/instagram/callback", codigo)
            longo, expira_s = await API.token_longo(self.http, segredo, curto)
            p = await API.perfil(self.http, longo)
            if not API.conta_profissional(p["tipo"]):
                return False, T.CONTA_PESSOAL
            recentes = await API.midias(self.http, longo, p["user_id"], 12)
        except API.ErroInstagram as e:
            if e.expirado or e.status in (400, 401, 403):
                msg = e.motivo
                if "personal" in msg.lower() or "professional" in msg.lower():
                    return False, T.CONTA_PESSOAL
            log.warning("Falha ao conectar o Instagram: %s (status %s)", e.motivo, e.status)
            return False, T.ERRO_CONECTAR.format(motivo=e.motivo[:80])
        except (OSError, asyncio.TimeoutError):
            return False, T.ERRO_CONECTAR.format(motivo="o Instagram não respondeu")
        ultimo = max([API.timestamp_s(m.get("timestamp")) for m in recentes] + [int(time.time())])  # o que já existia não é repostado
        try:
            r = await banco.insta_conta_conectar(guild_id, user_id, p["user_id"], p["usuario"], p["tipo"], cofre.cifrar(longo), int(time.time()) + expira_s, ultimo)
        except cofre.CofreIndisponivel:
            return False, T.AUTO_DESLIGADO_SERVIDOR
        if r == "ig_em_uso":
            return False, T.IG_EM_USO
        if r == "em_uso":
            return False, T.ARROBA_EM_USO
        guild = self.bot.get_guild(guild_id)
        canal = await canal_da_funcao(self.bot, guild, "instagram") if guild else None
        return True, T.CONECTADO_OK.format(usuario=p["usuario"], canal=canal.mention if canal else "#instagram")

    @grupo.command(name="desconectar", description="Desconecta o seu Instagram (a Kiza apaga o acesso e para de repostar).")
    async def desconectar(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        if not await self.bot.banco.insta_conta_desconectar(interaction.guild.id, interaction.user.id):
            return await responder(interaction, T.SEM_CONTA)
        await responder(interaction, T.DESCONECTADO)

    @grupo.command(name="auto", description="Liga ou pausa o repost automático dos seus posts.")
    @app_commands.describe(estado="Ligar ou pausar")
    @app_commands.choices(estado=[app_commands.Choice(name="ligar", value="ligar"), app_commands.Choice(name="pausar", value="pausar")])
    async def auto(self, interaction: discord.Interaction, estado: app_commands.Choice[str]) -> None:
        assert interaction.guild is not None
        if not await self.bot.banco.insta_conta_auto(interaction.guild.id, interaction.user.id, estado.value == "ligar"):
            return await responder(interaction, T.SEM_CONTA)
        await responder(interaction, T.AUTO_LIGADO if estado.value == "ligar" else T.AUTO_PAUSADO)

    @grupo.command(name="conta", description="Mostra se o seu Instagram está conectado e como está o repost automático.")
    async def conta(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        c = await self.bot.banco.insta_conta(interaction.guild.id, interaction.user.id)
        if c is None:
            return await responder(interaction, T.SEM_CONTA)
        erro = T.CONTA_ERRO.format(erro=c["erro"] or "sem acesso") if c["falhas"] >= 3 else ""
        corpo = T.CONTA_CORPO.format(usuario=c["usuario"], tipo=(c["tipo"] or "profissional").title(), auto=T.CONTA_AUTO_SIM if c["auto"] else T.CONTA_AUTO_NAO, expira=c["token_expira"], erro=erro)
        await responder(interaction, embed=embed(T.CONTA_TITULO, corpo, COR))

    # ------------------------------------------------------------------ repost automático
    @tasks.loop(minutes=10)
    async def olhar(self) -> None:
        """Olha as contas conectadas e reposta os posts novos (poucos por vez; erro de uma conta não atrapalha as outras)."""
        try:
            casa = {g.id for g in self.bot.guilds}
            for conta in await self.bot.banco.insta_contas_para_olhar():
                if conta["guild_id"] not in casa:
                    continue
                try:
                    await self.olhar_conta(conta)
                except Exception:
                    log.exception("Falha ao olhar o Instagram de %s", conta["usuario"])
                await asyncio.sleep(2)  # sem rajada de chamadas
        except Exception:
            log.exception("Falha no laço do Instagram")

    @olhar.before_loop
    async def _antes_olhar(self) -> None:
        await self.bot.wait_until_ready()

    async def olhar_conta(self, conta: dict) -> None:
        banco = self.bot.banco
        guild = self.bot.get_guild(conta["guild_id"])
        if guild is None or not await banco.ajuste(guild.id, "instagram_ligado"):
            return
        canal = await canal_da_funcao(self.bot, guild, "instagram")
        membro = guild.get_member(conta["user_id"])
        if canal is None or membro is None:
            return
        token = cofre.decifrar(conta["token"]) if cofre.disponivel() else None
        if token is None:
            return await self.falhou(conta, "o acesso guardado não pôde ser lido", definitiva=True)
        if API.token_vencido(conta["token_expira"], int(time.time())):
            return await self.falhou(conta, "o acesso venceu", definitiva=True)
        try:
            lista = await API.midias(self.http, token, conta["ig_user_id"], 12)
        except API.ErroInstagram as e:
            return await self.falhou(conta, e.motivo, definitiva=e.expirado)
        except (OSError, asyncio.TimeoutError):
            return await self.falhou(conta, "o Instagram não respondeu")
        ja = await banco.insta_midias_ja_postadas(guild.id, [str(m["id"]) for m in lista if m.get("id")])
        novas = API.midias_novas(lista, conta["ultimo_ts"], ja, 3)
        for m in novas:
            await self.repostar(guild, canal, membro, conta, m)
        if not novas:
            await banco.insta_conta_ultimo(guild.id, conta["user_id"], conta["ultimo_ts"])  # zera as falhas: está tudo bem

    async def repostar(self, guild: discord.Guild, canal: discord.TextChannel, membro: discord.Member, conta: dict, m: dict) -> None:
        banco = self.bot.banco
        if not canal.permissions_for(guild.me).send_messages or not canal.permissions_for(guild.me).attach_files:
            return
        link = validar_link(str(m.get("permalink", ""))) or ""
        legenda = limpar_legenda(str(m.get("caption", "")))
        try:
            post_id = await banco.insta_post_criar(guild.id, membro.id, conta["usuario"], legenda, link, str(m["id"]))
        except sqlite3.IntegrityError:
            return  # já repostada (duas rodadas ao mesmo tempo)
        dados = await self.http.baixar(API.imagem_da_midia(m)) if API.imagem_da_midia(m) else None
        nome = f"post_{post_id}.jpg" if dados else ""
        try:
            msg = await canal.send(
                embed=embed_post(post_id, membro, conta["usuario"], legenda, link, nome, extra_da_midia(m)),
                file=discord.File(io.BytesIO(dados), filename=nome) if dados else discord.utils.MISSING,
                view=view_post(post_id, 0),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            log.warning("Não consegui repostar o post #%s do Instagram", post_id, exc_info=True)
            await banco.insta_post_estado(post_id, "removido", 0, "falha no envio")
            return
        await banco.insta_post_mensagem(post_id, canal.id, msg.id)
        await banco.insta_conta_ultimo(guild.id, membro.id, int(m.get("_ts", 0)))

    async def falhou(self, conta: dict, motivo: str, definitiva: bool = False) -> None:
        """Conta a falha; quando a conta pausa (3 seguidas ou token vencido/revogado), avisa a pessoa UMA vez para conectar de novo."""
        total = await self.bot.banco.insta_conta_falhou(conta["guild_id"], conta["user_id"], motivo, definitiva)
        chave = (conta["guild_id"], conta["user_id"])
        if total >= 3 and chave not in self._avisou_parou:
            self._avisou_parou.add(chave)
            guild = self.bot.get_guild(conta["guild_id"])
            membro = guild.get_member(conta["user_id"]) if guild else None
            if membro is not None:
                try:
                    await membro.send(T.DM_PAROU.format(usuario=conta["usuario"], motivo=motivo[:80]))
                except discord.HTTPException:
                    pass

    @tasks.loop(hours=6)
    async def renovar(self) -> None:
        """Renova o acesso (60 dias) das contas que estão perto de vencer."""
        try:
            agora_s = int(time.time())
            for conta in await self.bot.banco.insta_contas_para_renovar(agora_s + API.SEGUNDOS_RENOVAR_ANTES):
                if not API.precisa_renovar(conta["token_expira"], conta["token_renovado"], agora_s):
                    continue
                token = cofre.decifrar(conta["token"]) if cofre.disponivel() else None
                if token is None:
                    continue
                try:
                    novo, expira_s = await API.renovar(self.http, token)
                    await self.bot.banco.insta_conta_token(conta["guild_id"], conta["user_id"], cofre.cifrar(novo), agora_s + expira_s)
                except API.ErroInstagram as e:
                    await self.falhou(conta, e.motivo, definitiva=e.expirado)
                except (OSError, asyncio.TimeoutError, cofre.CofreIndisponivel):
                    pass  # tenta de novo na próxima volta
                await asyncio.sleep(2)
        except Exception:
            log.exception("Falha ao renovar os acessos do Instagram")

    @renovar.before_loop
    async def _antes_renovar(self) -> None:
        await self.bot.wait_until_ready()

    @grupo.command(name="remover_vinculo", description="(Equipe) Remove o vínculo do Instagram de alguém.")
    @exigir_nivel(config.NIVEL_STAFF)
    @app_commands.describe(membro="De quem")
    async def remover_vinculo(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        assert interaction.guild is not None
        if await self.bot.banco.insta_desvincular(interaction.guild.id, membro.id):
            await responder(interaction, T.REMOVIDO_VINCULO.format(pessoa=membro.mention))
        else:
            await responder(interaction, T.SEM_VINCULO_ALVO.format(pessoa=membro.mention))

    @grupo.command(name="desvincular", description="Desliga o seu perfil do Instagram.")
    async def desvincular(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        if not await self.bot.banco.insta_desvincular(interaction.guild.id, interaction.user.id):
            return await responder(interaction, T.NAO_VINCULADO)
        await responder(interaction, T.DESVINCULADO)

    @grupo.command(name="perfil", description="Mostra o perfil do Instagram de alguém e os posts dele no canal.")
    @app_commands.describe(membro="De quem (padrão: você)")
    async def perfil(self, interaction: discord.Interaction, membro: Optional[discord.Member] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        alvo = membro or interaction.user
        usuario = await self.bot.banco.insta_usuario(guild.id, alvo.id)
        if usuario is None:
            return await responder(interaction, T.NAO_VINCULADO if alvo.id == interaction.user.id else T.OUTRA_NAO_VINCULADA.format(pessoa=alvo.mention))
        posts = await self.bot.banco.insta_posts_da_pessoa(guild.id, alvo.id)
        linhas = [T.PERFIL_POST.format(id=p["id"], url=f"https://discord.com/channels/{guild.id}/{p['canal_id']}/{p['mensagem_id']}", quando=p["criado_em"]) for p in posts if p["mensagem_id"]]
        e = embed(T.PERFIL_TITULO.format(nome=alvo.display_name), T.PERFIL_CORPO.format(usuario=usuario, link=link_do_perfil(usuario), posts="\n" + ("\n".join(linhas) or T.PERFIL_SEM_POSTS)), COR)
        e.set_thumbnail(url=alvo.display_avatar.url)
        await responder(interaction, embed=e)

    @grupo.command(name="postar", description="Posta uma imagem no canal do Instagram.")
    @app_commands.describe(imagem="A imagem do post", legenda="Texto do post (opcional, até 300 letras)", link="Link do post no Instagram (opcional)")
    async def postar(self, interaction: discord.Interaction, imagem: discord.Attachment, legenda: Optional[str] = None, link: Optional[str] = None) -> None:
        guild = interaction.guild
        assert guild is not None and isinstance(interaction.user, discord.Member)
        banco = self.bot.banco
        if not await banco.ajuste(guild.id, "instagram_ligado"):
            return await responder(interaction, T.DESLIGADO)
        canal = await canal_da_funcao(self.bot, guild, "instagram")
        if canal is None:
            return await responder(interaction, T.SEM_CANAL)
        if not canal.permissions_for(guild.me).send_messages or not canal.permissions_for(guild.me).attach_files:
            return await responder(interaction, T.SEM_PERMISSAO_CANAL)
        usuario = await banco.insta_usuario(guild.id, interaction.user.id)
        if usuario is None:
            pendente = await banco.insta_vinculo(guild.id, interaction.user.id)
            if pendente:
                return await responder(interaction, T.SEM_APROVACAO.format(usuario=pendente["usuario"], codigo=pendente["codigo"]))
            return await responder(interaction, T.NAO_VINCULADO)
        erro = checar_anexo(imagem.content_type, imagem.size)
        if erro:
            return await responder(interaction, T.IMAGEM_INVALIDA if erro == "tipo" else T.IMAGEM_GRANDE)
        link_ok = validar_link(link or "")
        if link_ok is None:
            return await responder(interaction, T.LINK_INVALIDO)
        agora = int(time.time())
        n24, ultimo = await banco.insta_atividade(guild.id, interaction.user.id, agora - 86400)
        barrou = checar_limites(agora, ultimo, n24, await banco.ajuste(guild.id, "instagram_intervalo_min"), await banco.ajuste(guild.id, "instagram_max_dia"))
        if barrou:
            if barrou[0] == "dia":
                return await responder(interaction, T.LIMITE_DIA.format(max_dia=await banco.ajuste(guild.id, "instagram_max_dia")))
            return await responder(interaction, T.INTERVALO.format(falta=texto_falta(barrou[1])))
        await interaction.response.defer(ephemeral=True)
        legenda_ok = limpar_legenda(legenda or "")
        post_id = await banco.insta_post_criar(guild.id, interaction.user.id, usuario, legenda_ok, link_ok)
        nome = f"post_{post_id}.{extensao(imagem.content_type)}"
        try:
            dados = await imagem.read()
            msg = await canal.send(
                embed=embed_post(post_id, interaction.user, usuario, legenda_ok, link_ok, nome),
                file=discord.File(io.BytesIO(dados), filename=nome),
                view=view_post(post_id, 0),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (discord.HTTPException, OSError):
            log.warning("Não consegui publicar o post do Instagram #%s", post_id, exc_info=True)
            await banco.insta_post_estado(post_id, "removido", 0, "falha no envio")
            return await responder(interaction, T.FALHA_ENVIO)
        await banco.insta_post_mensagem(post_id, canal.id, msg.id)
        await responder(interaction, T.POSTADO.format(url=msg.jump_url))

    @grupo.command(name="configurar", description="(Admin) Publica as regras do canal do Instagram.")
    @exigir_nivel(config.NIVEL_ADMIN)
    async def configurar(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        canal = await canal_da_funcao(self.bot, guild, "instagram")
        if canal is None:
            return await responder(interaction, T.SEM_CANAL)
        banco = self.bot.banco
        texto = T.REGRAS_TEXTO.format(
            denuncias=await banco.ajuste(guild.id, "instagram_denuncias"),
            max_dia=await banco.ajuste(guild.id, "instagram_max_dia"),
            intervalo=await banco.ajuste(guild.id, "instagram_intervalo_min"),
        )
        await interaction.response.defer(ephemeral=True)
        try:
            msg = await publicar_ou_editar(self.bot, guild, canal, "instagram_regras", embeds=[embed(T.REGRAS_TITULO, texto, COR)])
            try:
                await msg.pin()
            except discord.HTTPException:
                pass
        except discord.HTTPException:
            return await responder(interaction, T.SEM_PERMISSAO_CANAL)
        await responder(interaction, T.CONFIGURADO.format(canal=canal.mention))

    # ------------------------------------------------------------------ botões
    async def botao(self, interaction: discord.Interaction, acao: str, post_id: int) -> None:
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            return
        post = await self.bot.banco.insta_post(post_id)
        if post is None or post["estado"] != "ativo":
            return await responder(interaction, T.POST_SUMIU)
        if acao == "curtir":
            _curtido, total = await self.bot.banco.insta_curtir(post_id, interaction.user.id)
            try:
                await interaction.response.edit_message(view=view_post(post_id, total))
            except discord.HTTPException:
                await responder(interaction, T.CURTIU if _curtido else T.DESCURTIU)
            return
        if acao == "denunciar":
            if interaction.user.id == post["user_id"]:
                return await responder(interaction, T.DENUNCIA_PROPRIO)
            total = await self.bot.banco.insta_denunciar(post_id, interaction.user.id)
            if total is None:
                return await responder(interaction, T.DENUNCIA_REPETIDA)
            if deve_retirar(total, await self.bot.banco.ajuste(guild.id, "instagram_denuncias")):
                await self.retirar(guild, post, 0, T.MOTIVO_DENUNCIAS.format(n=total), T.LOG_TITULO_DENUNCIA, avisar_autor=True)
            return await responder(interaction, T.DENUNCIA_OK)
        # remover: quem postou ou a equipe
        eh_autor = interaction.user.id == post["user_id"]
        if not eh_autor and await nivel_do_membro(self.bot, interaction.user) < config.NIVEL_STAFF:
            return await responder(interaction, T.SEM_PODER)
        await self.retirar(guild, post, interaction.user.id, T.MOTIVO_STAFF.format(staff=interaction.user.display_name), T.LOG_TITULO_REMOVIDO)
        await responder(interaction, T.REMOVIDO_AUTOR if eh_autor else T.REMOVIDO_STAFF)

    async def retirar(self, guild: discord.Guild, post: dict, por: int, motivo: str, titulo_log: str, avisar_autor: bool = False) -> None:
        """Tira o post do canal: guarda a imagem no log da equipe (prova para decidir sanção), apaga a mensagem e marca como removido."""
        if not await self.bot.banco.insta_post_estado(post["id"], "removido", por, motivo):
            return
        arquivo: Optional[discord.File] = None
        canal = guild.get_channel(post["canal_id"]) if post["canal_id"] else None
        msg: Optional[discord.Message] = None
        if isinstance(canal, discord.TextChannel) and post["mensagem_id"]:
            try:
                msg = await canal.fetch_message(post["mensagem_id"])
            except discord.HTTPException:
                msg = None
        if msg is not None and msg.embeds and msg.attachments:
            try:
                arquivo = await msg.attachments[0].to_file()
            except discord.HTTPException:
                arquivo = None
        autor = guild.get_member(post["user_id"])
        corpo = T.LOG_CORPO.format(
            id=post["id"], autor=autor.mention if autor else f"<@{post['user_id']}>", autor_id=post["user_id"], usuario=post["usuario"],
            legenda=truncar(post["legenda"] or "(sem legenda)", 300), motivo=motivo,
        )
        try:
            await enviar_log(self.bot, guild, "logs_mod", embed=embed(titulo_log, corpo, COR), arquivo=arquivo, espelho="decisoes")
        except Exception:  # o log nunca impede de tirar o post
            log.warning("Falha ao registrar a retirada do post #%s", post["id"], exc_info=True)
        if msg is not None:
            try:
                await msg.delete()
            except discord.HTTPException:
                log.warning("Não consegui apagar a mensagem do post #%s", post["id"], exc_info=True)
        if avisar_autor and autor is not None:
            try:
                await autor.send(T.AVISO_AUTOR_DENUNCIAS.format(id=post["id"]))
            except discord.HTTPException:
                pass

    # ------------------------------------------------------------------ canal limpo
    @commands.Cog.listener()
    async def on_message(self, mensagem: discord.Message) -> None:
        if mensagem.author.bot or mensagem.guild is None or not isinstance(mensagem.author, discord.Member):
            return
        canal_id = await self.bot.banco.get_config_int(mensagem.guild.id, "canal_instagram")
        if not canal_id or mensagem.channel.id != canal_id:
            return
        if not await self.bot.banco.ajuste(mensagem.guild.id, "instagram_limpar_canal"):
            return
        if await nivel_do_membro(self.bot, mensagem.author) >= config.NIVEL_STAFF:
            return
        try:
            await mensagem.delete()
            await mensagem.channel.send(f"{mensagem.author.mention} {T.SOLTA_NO_CANAL}", delete_after=10, allowed_mentions=discord.AllowedMentions(users=[mensagem.author]))
        except discord.HTTPException:
            pass


async def setup(bot: "Kiza") -> None:
    await bot.add_cog(Instagram(bot))
