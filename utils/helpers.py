"""Funções de apoio: embeds, durações, logs, publicação de painéis, XP."""
from __future__ import annotations

import logging
import random
import re
import unicodedata
import uuid
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Optional

import discord

import config

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("America/Sao_Paulo")
except Exception:  # tzdata ausente
    TZ = timezone(timedelta(hours=-3), "BRT")

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.helpers")


# ---------------------------------------------------------------- tempo
def agora_ts() -> int:
    return int(datetime.now(timezone.utc).timestamp())


def hoje_e_ontem() -> tuple[str, str]:
    """Datas (ISO) de hoje e ontem no fuso de São Paulo, usadas na sequência do /daily."""
    hoje = datetime.now(TZ).date()
    return hoje.isoformat(), (hoje - timedelta(days=1)).isoformat()


_PARTE_DUR = re.compile(r"(\d{1,9})([a-zç]+)")
# Unidades aceitas (sem acento e já em minúsculas). "m" é MINUTO (como sempre foi); mês não existe porque é ambíguo.
_MULT = {
    "s": 1, "seg": 1, "segs": 1, "segundo": 1, "segundos": 1,
    "m": 60, "min": 60, "mins": 60, "minuto": 60, "minutos": 60,
    "h": 3600, "hr": 3600, "hrs": 3600, "hora": 3600, "horas": 3600,
    "d": 86400, "dia": 86400, "dias": 86400,
    "w": 604800, "sem": 604800, "semana": 604800, "semanas": 604800,
}


def parse_duracao(texto: str) -> Optional[int]:
    """'10m' -> 600, '1h30m' -> 5400, '30 minutos' -> 1800, '2 horas e 15 min' -> 8100. None se inválido.
    Toda parte precisa de número E unidade ('60' sozinho é recusado: seria minuto ou segundo?)."""
    texto = re.sub(r"\s+e\s+|,", " ", (texto or "").strip().lower()).replace(" ", "")
    if not texto:
        return None
    total, pos = 0, 0
    for achado in _PARTE_DUR.finditer(texto):
        mult = _MULT.get(achado.group(2))
        if achado.start() != pos or mult is None:
            return None
        total += int(achado.group(1)) * mult
        pos = achado.end()
    if pos != len(texto) or total <= 0:
        return None
    return total


def formatar_duracao(segundos: int) -> str:
    segundos = int(segundos)
    partes = []
    for nome, valor in (("d", 86400), ("h", 3600), ("min", 60), ("s", 1)):
        qtd, segundos = divmod(segundos, valor)
        if qtd:
            partes.append(f"{qtd}{nome}")
    return " ".join(partes) or "0s"


# ---------------------------------------------------------------- texto
def truncar(texto: Optional[str], limite: int = 1000) -> str:
    texto = texto or ""
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def slug(texto: str, maximo: int = 20) -> str:
    base = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")
    return (base or "usuario")[:maximo].strip("-") or "usuario"


def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().strip().lower()


def formatar_numero(valor: int) -> str:
    return f"{valor:,}".replace(",", ".")


def formatar_moeda(valor: int) -> str:
    nome = config.MOEDA_SINGULAR if abs(valor) == 1 else config.MOEDA_NOME
    return f"{formatar_numero(valor)} {config.MOEDA_EMOJI} {nome}"


def barra_progresso(atual: int, total: int, tamanho: int = 12) -> str:
    cheio = 0 if total <= 0 else min(tamanho, int(tamanho * atual / total))
    return "▰" * cheio + "▱" * (tamanho - cheio)


def formatar_seguro(texto: str, valores: dict[str, Any]) -> str:
    """Troca só os `{campo}` que existem em `valores` e deixa o resto como está. O `str.format` quebra (KeyError) com qualquer `{outra coisa}` no
    texto, como as variáveis de mensagem que os changelogs explicam (`{@user}`, `{guild.name}`, `{bump}`); isso travava a publicação do changelog inteiro."""
    return re.sub(r"\{(\w+)\}", lambda m: str(valores[m.group(1)]) if m.group(1) in valores else m.group(0), texto)


def embed(titulo: Optional[str] = None, descricao: Optional[str] = None, cor: Optional[int] = None) -> discord.Embed:
    return discord.Embed(title=titulo, description=descricao, color=config.COR_PRINCIPAL if cor is None else cor)


# ---------------------------------------------------------------- XP
def xp_para_subir(nivel: int) -> int:
    a, b, c = config.XP_BASE_NIVEL
    return a * nivel * nivel + b * nivel + c


def nivel_por_xp(xp: int) -> tuple[int, int, int]:
    """Retorna (nivel, xp_dentro_do_nivel, xp_necessario_para_o_proximo)."""
    nivel, restante = 0, max(0, xp)
    while restante >= xp_para_subir(nivel):
        restante -= xp_para_subir(nivel)
        nivel += 1
    return nivel, restante, xp_para_subir(nivel)


def rank_do_nivel(nivel: int) -> tuple[str, str]:
    """(emoji, nome) do rank de um nível."""
    _, emoji, nome = max((r for r in config.RANKS if r[0] <= nivel), key=lambda r: r[0])
    return emoji, nome


def proximo_rank(nivel: int) -> Optional[tuple[int, str, str]]:
    """(nível, emoji, nome) do próximo rank, ou None se já está no último."""
    return next((r for r in sorted(config.RANKS) if r[0] > nivel), None)


def nivel_da_cor(nome_cargo: str) -> int:
    return config.CORES_NIVEL.get(sem_acento(nome_cargo), 0)


# ---------------------------------------------------------------- erros / respostas
def registrar_erro(erro: BaseException) -> str:
    codigo = uuid.uuid4().hex[:8]
    log.error("Erro %s", codigo, exc_info=erro)
    return codigo


async def responder(interaction: discord.Interaction, conteudo: Optional[str] = None, **kwargs: Any) -> None:
    """Responde uma interação (ou usa followup se já respondeu). Nunca levanta exceção do Discord."""
    kwargs.setdefault("ephemeral", True)
    if conteudo is not None:
        kwargs["content"] = conteudo
    kwargs = {k: v for k, v in kwargs.items() if v is not None}
    try:
        if interaction.response.is_done():
            await interaction.followup.send(**kwargs)
        else:
            await interaction.response.send_message(**kwargs)
    except discord.HTTPException:
        log.warning("Não consegui responder a interação", exc_info=True)


# ---------------------------------------------------------------- cargos e canais
def pode_gerenciar_cargo(guild: discord.Guild, cargo: discord.Role) -> bool:
    return not cargo.is_default() and not cargo.managed and cargo < guild.me.top_role


PERMISSOES_PERIGOSAS = (
    ("administrator", "Administrador"),
    ("manage_guild", "Gerenciar Servidor"),
    ("manage_roles", "Gerenciar Cargos"),
)


def permissoes_perigosas(perms: discord.Permissions) -> list[str]:
    """Permissões que um cargo dado por botão (ex.: Helper) não deveria ter."""
    return [nome for attr, nome in PERMISSOES_PERIGOSAS if getattr(perms, attr)]


def faltas_no_canal(canal: discord.abc.GuildChannel, guild: discord.Guild, extras: tuple[str, ...] = ()) -> list[str]:
    """Permissões que faltam à Kiza num canal (nomes amigáveis)."""
    perms = canal.permissions_for(guild.me)
    nomes = {
        "view_channel": "Ver Canal",
        "send_messages": "Enviar Mensagens",
        "embed_links": "Incorporar Links",
        "attach_files": "Anexar Arquivos",
        "read_message_history": "Ler Histórico",
        "add_reactions": "Adicionar Reações",
        "manage_messages": "Gerenciar Mensagens",
    }
    obrigatorias = ("view_channel", "send_messages", "embed_links") + extras
    return [nomes.get(p, p) for p in obrigatorias if not getattr(perms, p)]


# Para onde cada tipo de log de moderação é copiado (config -> id do canal da equipe).
CANAL_ESPELHO = {"punicoes": "canal_equipe_logs_punicoes", "decisoes": "canal_equipe_registro_decisoes"}


# Categoria de logs: cada tipo tem um canal cujo nome tem "log" e a palavra do tipo (ex.: "📝・log-mensagens", "🎭・log-cargos-apelidos").
# Sem o canal, tudo cai no de logs gerais do /setup, como sempre foi.
TIPOS_DE_LOG = ("mensagens", "entradas", "minecraft", "vinculos", "cargos", "moderacao", "financeiro", "diversos")


async def canal_de_log(bot: "Kiza", guild: discord.Guild, tipo: str) -> Optional[discord.TextChannel]:
    """O canal de log desse tipo (achado pelo nome, sem acento), ou None se a categoria de logs não tem esse canal."""
    for c in getattr(guild, "channels", []):
        if isinstance(c, discord.TextChannel):
            palavras = _PALAVRAS.findall(sem_acento(c.name))
            if "log" in palavras and tipo in palavras:
                return c
    return None


async def enviar_log(
    bot: "Kiza",
    guild: discord.Guild,
    canal_chave: str,
    *,
    embed: Optional[discord.Embed] = None,
    arquivo: Optional[discord.File] = None,
    conteudo: Optional[str] = None,
    espelho: str = "punicoes",
    tipo: Optional[str] = None,
) -> bool:
    """Envia algo para o canal de log configurado ('logs_mod' ou 'logs_gerais'). True se enviou.
    Os logs de moderação também são copiados para a equipe, se o canal existir: `espelho="punicoes"` (padrão) vai para #logs-punicoes
    (só ações punitivas) e `espelho="decisoes"` para #registro-de-decisoes (tíquetes, denúncias, cortes, ranks: atendimento, não punição)."""
    tipo = tipo or ("moderacao" if canal_chave == "logs_mod" else "diversos" if canal_chave == "logs_gerais" else None)
    dedicado = await canal_de_log(bot, guild, tipo) if tipo else None
    if dedicado is not None and dedicado.permissions_for(guild.me).send_messages:
        kw: dict[str, Any] = {"allowed_mentions": discord.AllowedMentions.none()}
        if embed is not None:
            kw["embed"] = embed
        if arquivo is not None:
            kw["file"] = arquivo
        if conteudo is not None:
            kw["content"] = conteudo
        try:
            await dedicado.send(**kw)
            return True
        except discord.HTTPException:
            log.warning("Falha ao enviar log para #%s", dedicado.name, exc_info=True)
    if canal_chave == "logs_mod" and embed is not None:
        chave_espelho = CANAL_ESPELHO.get(espelho, CANAL_ESPELHO["punicoes"])
        destino_id = await bot.banco.get_config_int(guild.id, chave_espelho)
        destino = guild.get_channel(destino_id) if destino_id else None
        if isinstance(destino, discord.TextChannel) and destino.permissions_for(guild.me).send_messages:
            try:
                await destino.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                log.warning("Falha ao copiar o log para o espelho %s", espelho, exc_info=True)
    canal_id = await bot.banco.get_config_int(guild.id, f"canal_{canal_chave}")
    if not canal_id:
        return False
    canal = guild.get_channel(canal_id)
    if canal is None or not isinstance(canal, discord.abc.Messageable):
        return False
    perms = canal.permissions_for(guild.me)  # type: ignore[union-attr]
    if not (perms.view_channel and perms.send_messages):
        return False
    kwargs: dict[str, Any] = {"allowed_mentions": discord.AllowedMentions.none()}
    if embed is not None:
        kwargs["embed"] = embed
    if arquivo is not None:
        kwargs["file"] = arquivo
    if conteudo is not None:
        kwargs["content"] = conteudo
    try:
        await canal.send(**kwargs)
        return True
    except discord.HTTPException:
        log.warning("Falha ao enviar log para #%s", canal_chave, exc_info=True)
        return False


async def marcar_ping(bot: "Kiza", guild: discord.Guild, chave: str) -> tuple[Optional[discord.Role], discord.AllowedMentions]:
    """Cargo do ping `chave` (config.PINGS) para marcar só quem escolheu receber aquele aviso, e o AllowedMentions que deixa passar
    SOMENTE esse cargo (nunca @everyone, @here, outros cargos nem pessoas). Sem cargo criado: (None, nada marcado)."""
    cargo_id = await bot.banco.get_config_int(guild.id, config.chave_cargo_ping(chave))
    cargo = guild.get_role(cargo_id) if cargo_id else None
    if cargo is None or cargo.is_default():
        return None, discord.AllowedMentions.none()
    return cargo, discord.AllowedMentions(roles=[cargo], users=False, everyone=False, replied_user=False)


async def publicar_ou_editar(
    bot: "Kiza",
    guild: discord.Guild,
    canal: discord.TextChannel,
    chave_msg: str,
    *,
    embeds: list[discord.Embed],
    view: Optional[discord.ui.View] = None,
    content: Optional[str] = None,
    arquivos: Optional[list[discord.File]] = None,
    mencoes: Optional[discord.AllowedMentions] = None,
) -> discord.Message:
    """Publica um painel; se já existir uma publicação anterior desse painel, edita em vez de duplicar."""
    msg_id = await bot.banco.get_config_int(guild.id, f"msg_{chave_msg}")
    extra: dict[str, Any] = {}
    if view is not None:
        extra["view"] = view
    if msg_id:
        try:
            msg = await canal.fetch_message(msg_id)
            await msg.edit(content=content, embeds=embeds, attachments=arquivos or [], **extra)
            return msg
        except (discord.NotFound, discord.Forbidden):
            pass
    if arquivos:
        for arquivo in arquivos:
            arquivo.reset()  # a edição que falhou pode ter consumido o arquivo
        extra["files"] = arquivos
    msg = await canal.send(content=content, embeds=embeds, allowed_mentions=mencoes or discord.AllowedMentions.none(), **extra)
    await bot.banco.set_config(guild.id, f"msg_{chave_msg}", str(msg.id))
    return msg


async def publicar_ou_editar_forum(
    bot: "Kiza",
    guild: discord.Guild,
    forum: discord.ForumChannel,
    chave_msg: str,
    titulo: str,
    *,
    embeds: list[discord.Embed],
    arquivos: Optional[list[discord.File]] = None,
) -> discord.Thread:
    """Como publicar_ou_editar, mas num fórum: cria (ou edita) um post fixado. Guarda o ID do post."""
    post_id = await bot.banco.get_config_int(guild.id, f"msg_{chave_msg}")
    if post_id:
        try:
            post = guild.get_thread(post_id) or await guild.fetch_channel(post_id)
            if isinstance(post, discord.Thread):
                inicial = await post.fetch_message(post.id)  # a mensagem inicial tem o mesmo ID do post
                await inicial.edit(embeds=embeds, attachments=arquivos or [])
                if post.name != titulo:
                    await post.edit(name=titulo)
                return post
        except (discord.NotFound, discord.Forbidden):
            pass
    for arquivo in arquivos or []:
        arquivo.reset()
    criado = await forum.create_thread(
        name=titulo, embeds=embeds, files=arquivos or [], allowed_mentions=discord.AllowedMentions.none()
    )
    try:
        await criado.thread.edit(pinned=True)
    except discord.HTTPException:
        log.info("Não consegui fixar o post %s (falta Gerenciar Threads?)", criado.thread.id)
    await bot.banco.set_config(guild.id, f"msg_{chave_msg}", str(criado.thread.id))
    return criado.thread


# ---------------------------------------------------------------- banners e canais por função
_EXTENSOES_BANNER = {".png", ".gif", ".jpg", ".jpeg", ".webp"}


def arquivo_banner(nome: str) -> Optional[discord.File]:
    """assets/banners/<nome>.<ext>, se existir. Com variantes <nome>_1, <nome>_2..., sorteia uma."""
    pasta = config.PASTA_BANNERS
    if not pasta.is_dir():
        return None
    opcoes = [
        c
        for c in pasta.iterdir()
        if c.suffix.lower() in _EXTENSOES_BANNER and (c.stem == nome or re.fullmatch(rf"{re.escape(nome)}_\d+", c.stem))
    ]
    if not opcoes:
        return None
    escolhido = random.choice(opcoes)
    return discord.File(escolhido, filename=f"{nome}{escolhido.suffix.lower()}")


def com_banner(nome: str, embeds: list[discord.Embed]) -> tuple[list[discord.Embed], list[discord.File]]:
    """Põe o banner num embed próprio ANTES dos outros (o Discord desenha a imagem no pé do embed)."""
    arquivo = arquivo_banner(nome)
    if arquivo is None:
        return embeds, []
    topo = discord.Embed(color=embeds[0].color if embeds else config.COR_PRINCIPAL)
    topo.set_image(url=f"attachment://{arquivo.filename}")
    return [topo, *embeds], [arquivo]


_PALAVRAS = re.compile(r"[a-z0-9]+")


def _canal_padrao(guild: discord.Guild, chave: str, tipos: tuple[type, ...]):
    """Último recurso: o ID fixo de config.CANAIS_PADRAO_ID (ex.: o canal da lore), se existir neste servidor."""
    canal_id = config.CANAIS_PADRAO_ID.get(chave)
    canal = guild.get_channel(canal_id) if canal_id else None
    return canal if isinstance(canal, tipos) else None


async def canal_da_funcao(bot: "Kiza", guild: discord.Guild, chave: str, tipos: tuple[type, ...] = (discord.TextChannel,)):
    """Canal configurado no /setup; se não houver, procura pelo nome (config.CANAIS_POR_NOME)."""
    canal_id = await bot.banco.get_config_int(guild.id, f"canal_{chave}")
    canal = guild.get_channel(canal_id) if canal_id else None
    if isinstance(canal, tipos):
        return canal
    palavra = config.CANAIS_POR_NOME.get(chave)
    if not palavra:
        return _canal_padrao(guild, chave, tipos)
    candidatos = [c for c in guild.channels if isinstance(c, tipos)]
    exatos, parciais = [], []
    for c in candidatos:
        palavras = _PALAVRAS.findall(sem_acento(c.name))
        if palavras == [palavra]:
            exatos.append(c)
        elif palavra in palavras:
            parciais.append(c)
    achados = exatos or parciais
    return min(achados, key=lambda c: c.position) if achados else _canal_padrao(guild, chave, tipos)
