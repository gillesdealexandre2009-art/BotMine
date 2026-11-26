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
import re
import secrets
import time
from typing import TYPE_CHECKING, Optional
from urllib.parse import urlparse

import discord
from discord import app_commands
from discord.ext import commands

import config
import textos_instagram as T
from utils.helpers import canal_da_funcao, embed, enviar_log, publicar_ou_editar, responder, truncar
from utils.permissoes import checar_membro, exigir_nivel, nivel_do_membro

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.instagram")
COR = 0xE1306C  # rosa do Instagram
TAMANHO_MAX = 8 * 1024 * 1024
TIPOS_IMAGEM = {"image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg", "image/webp": "webp", "image/gif": "gif"}
LEGENDA_MAX = 300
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


def embed_post(post_id: int, autor: discord.abc.User, usuario: str, legenda: str, link: str, nome_arquivo: str) -> discord.Embed:
    e = discord.Embed(description=legenda or None, color=COR)
    e.set_author(name=T.POST_PERFIL.format(usuario=usuario), url=link_do_perfil(usuario), icon_url=autor.display_avatar.url)
    e.set_image(url=f"attachment://{nome_arquivo}")
    e.add_field(name="Por", value=autor.mention, inline=True)
    if link:
        e.add_field(name="Post no Instagram", value=f"[Abrir]({link})", inline=True)
    e.set_footer(text=T.POST_RODAPE.format(id=post_id))
    return e


# ------------------------------------------------------------------ cog
class Instagram(commands.Cog):
    grupo = app_commands.Group(name="instagram", description="Mostre seus posts do Instagram no canal da toca.", guild_only=True)

    def __init__(self, bot: "Kiza") -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BotaoInsta, BotaoPedido)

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
        canal = await self.canal_equipe(guild)
        if canal is None:
            return await responder(interaction, T.SEM_CANAL_EQUIPE)
        codigo = gerar_codigo()
        await banco.insta_pedir(guild.id, interaction.user.id, limpo, codigo)
        corpo = T.PEDIDO_CORPO.format(pessoa=interaction.user.mention, pessoa_id=interaction.user.id, usuario=limpo, link=link_do_perfil(limpo), codigo=codigo)
        try:
            await canal.send(embed=embed(T.PEDIDO_TITULO, corpo, COR), view=view_pedido(interaction.user.id), allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            log.warning("Não consegui mandar o pedido de vínculo do Instagram para a equipe", exc_info=True)
            await banco.insta_desvincular(guild.id, interaction.user.id)
            return await responder(interaction, T.SEM_CANAL_EQUIPE)
        await responder(interaction, T.PEDIDO_ENVIADO.format(usuario=limpo, link=link_do_perfil(limpo), codigo=codigo))

    async def canal_equipe(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        """Onde a equipe recebe os pedidos: o canal de logs de moderação do /setup."""
        canal_id = await self.bot.banco.get_config_int(guild.id, "canal_logs_mod")
        canal = guild.get_channel(canal_id) if canal_id else None
        if isinstance(canal, discord.TextChannel) and canal.permissions_for(guild.me).send_messages:
            return canal
        return None

    async def decidir(self, interaction: discord.Interaction, acao: str, user_id: int) -> None:
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            return
        if await nivel_do_membro(self.bot, interaction.user) < config.NIVEL_STAFF:
            return await responder(interaction, T.PEDIDO_SEM_PODER)
        banco = self.bot.banco
        vinculo = await banco.insta_vinculo(guild.id, user_id)
        r = await banco.insta_decidir(guild.id, user_id, acao == "aprovar", interaction.user.id)
        if r == "sem_pedido":
            return await responder(interaction, T.PEDIDO_SUMIU)
        if r == "em_uso":
            return await responder(interaction, T.PEDIDO_EM_USO)
        rotulo = (T.PEDIDO_APROVADO if acao == "aprovar" else T.PEDIDO_RECUSADO).format(staff=interaction.user.display_name)
        try:
            e = interaction.message.embeds[0] if interaction.message and interaction.message.embeds else embed(T.PEDIDO_TITULO, "", COR)
            e.add_field(name="Decisão", value=rotulo, inline=False)
            await interaction.response.edit_message(embed=e, view=None)
        except discord.HTTPException:
            await responder(interaction, rotulo)
        usuario = vinculo["usuario"] if vinculo else "?"
        membro = guild.get_member(user_id)
        if membro is not None:
            try:
                await membro.send((T.DM_APROVADO if acao == "aprovar" else T.DM_RECUSADO).format(usuario=usuario))
            except discord.HTTPException:
                pass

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
