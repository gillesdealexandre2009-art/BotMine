"""Cargos dos Criadores da VULPUS: quem compartilha um vídeo da VULPUS (aprovado) no canal de publicações ganha o cargo de criador e o cargo da
plataforma de onde veio o link (YouTube, TikTok, Instagram, lives...). Quem posta em 3 ou mais plataformas ganha o Multiplataforma.
Os cargos são degradê (as cores do aro de cada ícone), têm o ícone do cargo e NENHUMA permissão. A Kiza cria tudo sozinha na primeira vez.
Parte pura (nomes, cores, detecção da plataforma, quais cargos a pessoa merece) + a criação no Discord."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Optional
from urllib.parse import parse_qs, urlparse

import discord

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.criadores")
PASTA_ARTE = Path(__file__).resolve().parent.parent / "assets" / "criadores"
CFG_CARGO = "cargo_criador_{}"
MULTI_MINIMO = 3  # plataformas diferentes para o Multiplataforma


# O Discord só aceita 3 cores no estilo "holográfico" (estas três, fixas); os demais degradês têm no máximo 2 cores.
HOLOGRAFICO = (11127295, 16759788, 16761760)


@dataclass(frozen=True)
class CargoCriador:
    chave: str
    nome: str
    cores: tuple[int, ...]  # degradê: principal e secundária (ou as 3 do holográfico)
    emoji: str
    como: str  # como ganhar (vai no painel)


CARGOS: tuple[CargoCriador, ...] = (
    CargoCriador("criador", "🎬 Criador da Toca", (0xE8893A, 0xE37CA6), "🎬", "compartilhe um vídeo da VULPUS em qualquer rede"),
    CargoCriador("youtube", "📺 Criador · YouTube", (0xFF4D4D, 0xFF9A3C), "📺", "o link do vídeo é do YouTube"),
    CargoCriador("tiktok", "🎵 Criador · TikTok", (0x25D9E8, 0xFF3D8B), "🎵", "o link do vídeo é do TikTok"),
    CargoCriador("instagram", "📸 Criador · Instagram", (0x8A5CF6, 0xFF6FA8), "📸", "o link do vídeo é do Instagram"),
    CargoCriador("live", "📡 Criador · Lives", (0x9B6BFF, 0x4FC3FF), "📡", "o link é de Twitch ou Kick"),
    CargoCriador("multi", "🌟 Criador Multiplataforma", HOLOGRAFICO, "🌟", f"vídeos da VULPUS em {MULTI_MINIMO} redes diferentes"),
)
POR_CHAVE = {c.chave: c for c in CARGOS}

# sufixo do domínio -> plataforma ("x", "facebook" e "outros" não têm cargo próprio, mas contam para o Multiplataforma)
PLATAFORMAS = (
    ("youtube.com", "youtube"), ("youtu.be", "youtube"),
    ("tiktok.com", "tiktok"),
    ("instagram.com", "instagram"),
    ("twitch.tv", "live"), ("kick.com", "live"),
    ("x.com", "x"), ("twitter.com", "x"),
    ("facebook.com", "facebook"), ("fb.watch", "facebook"),
)
ROTULOS = {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram", "live": "Lives", "x": "X", "facebook": "Facebook", "outros": "Outras redes"}


def plataforma_do_link(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    for sufixo, plataforma in PLATAFORMAS:
        if host == sufixo or host.endswith("." + sufixo):
            return plataforma
    return "outros"


def chave_do_link(url: str) -> str:
    """Identidade do vídeo para não repetir: sem www/m, sem barra no fim, sem rastreio (?si=, ?utm_...). No YouTube o vídeo é o `v=` (ou o id do youtu.be)."""
    p = urlparse(url)
    host = (p.hostname or "").lower()
    for prefixo in ("www.", "m.", "mobile.", "vm.", "vt."):
        if host.startswith(prefixo):
            host = host[len(prefixo):]
    caminho = p.path.rstrip("/")
    if plataforma_do_link(url) == "youtube":
        if host == "youtu.be":
            return f"youtube.com/watch?v={caminho.lstrip('/')}"
        v = parse_qs(p.query).get("v")
        return f"youtube.com/watch?v={v[0]}" if v else f"youtube.com{caminho}"
    return f"{host}{caminho}"


def cargos_devidos(plataformas: Iterable[str]) -> list[str]:
    """Chaves dos cargos que a pessoa merece, dadas as plataformas dos vídeos aprovados dela (vazio = nenhum cargo)."""
    plats = set(plataformas)
    if not plats:
        return []
    chaves = ["criador"] + [p for p in ("youtube", "tiktok", "instagram", "live") if p in plats]
    if len(plats) >= MULTI_MINIMO:
        chaves.append("multi")
    return chaves


# ------------------------------------------------------------------ Discord
def _icone(chave: str) -> Optional[bytes]:
    arq = PASTA_ARTE / f"{chave}.png"
    return arq.read_bytes() if arq.is_file() else None


async def _ancora_de_posicao(guild: discord.Guild) -> Optional[discord.Role]:
    """O separador "✦ CORES ✦" (os criadores ficam logo acima dele, para o degradê aparecer no nome)."""
    for r in guild.roles:
        if "CORES" in r.name.upper() and not r.permissions.value and r.color.value == 0:
            return r
    return None


async def garantir_cargos(bot: "Kiza", guild: discord.Guild, reposicionar: bool = False) -> dict[str, discord.Role]:
    """Os cargos de criador existentes (cria os que faltam, com degradê e ícone). Nunca dá permissão. Sem hierarquia, devolve só os que já havia."""
    banco = bot.banco
    achados: dict[str, discord.Role] = {}
    novos: list[discord.Role] = []
    for c in CARGOS:
        role = guild.get_role(await banco.get_config_int(guild.id, CFG_CARGO.format(c.chave)) or 0)
        if role is None:
            role = discord.utils.get(guild.roles, name=c.nome)
        if role is None:
            role = await _criar(guild, c)
            if role is not None:
                novos.append(role)
        if role is not None:
            achados[c.chave] = role
            await banco.set_config(guild.id, CFG_CARGO.format(c.chave), str(role.id))
    if novos or (reposicionar and achados):
        await _posicionar(guild, [achados[c.chave] for c in CARGOS if c.chave in achados])
    return achados


async def _criar(guild: discord.Guild, c: CargoCriador) -> Optional[discord.Role]:
    cores = [discord.Colour(x) for x in c.cores]
    base = dict(name=c.nome, permissions=discord.Permissions.none(), hoist=False, mentionable=False, reason="Kiza: cargos de Criador da VULPUS")
    degrade = dict(colour=cores[0], secondary_colour=cores[1])
    if len(cores) > 2:
        degrade["tertiary_colour"] = cores[2]
    icone = _icone(c.chave)
    tentativas: list[dict] = []
    if icone:
        tentativas.append({**degrade, "display_icon": icone})
    tentativas += [degrade, {"colour": cores[0]}]  # sem ícone (servidor sem nível) e, no pior caso, sem degradê
    for extra in tentativas:
        try:
            return await guild.create_role(**base, **extra)
        except (discord.HTTPException, TypeError):
            log.info("Não consegui criar o cargo %s com %s", c.nome, list(extra), exc_info=True)
    return None


async def _posicionar(guild: discord.Guild, roles: list[discord.Role]) -> None:
    ancora = await _ancora_de_posicao(guild)
    if ancora is None:
        return
    try:
        base = ancora.position + 1
        # do mais simples (Criador, embaixo) ao mais raro (Multiplataforma, em cima): quem tem vários mostra o de maior posição
        ordem = roles
        await guild.edit_role_positions({discord.Object(id=r.id): base + i for i, r in enumerate(ordem)}, reason="Kiza: cargos de Criador (logo acima de ✦ CORES ✦)")
    except discord.HTTPException:
        log.warning("Não consegui posicionar os cargos de criador", exc_info=True)


async def conceder(bot: "Kiza", membro: discord.Member, plataformas: Iterable[str]) -> list[discord.Role]:
    """Dá à pessoa os cargos que ela merece e ainda não tem. Devolve os que ganhou agora (lista vazia se nada mudou)."""
    chaves = cargos_devidos(plataformas)
    if not chaves:
        return []
    cargos = await garantir_cargos(bot, membro.guild)
    novos = [cargos[k] for k in chaves if k in cargos and cargos[k] not in membro.roles]
    if novos:
        try:
            await membro.add_roles(*novos, reason="Kiza: criador da VULPUS (vídeo aprovado no canal de publicações)")
        except discord.HTTPException:
            log.warning("Não consegui dar os cargos de criador a %s", membro.id, exc_info=True)
            return []
    return novos
