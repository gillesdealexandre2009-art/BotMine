"""Regras de moderação do Discord em UM lugar: quem pode agir sobre quem, como explicar o erro do Discord e o diagnóstico de cargos.

São DUAS hierarquias e as duas valem:
  * administrativa (interna): o nível de equipe de quem age precisa ser MAIOR que o do alvo (Dono > Admin > Header Staff/Staff > Header Helper/Helper);
  * técnica (do Discord): o cargo mais alto do alvo precisa estar ABAIXO do cargo da Kiza, senão a API recusa (erro 50013). Isto não dá para contornar.
A posição de CARGO de quem age só é comparada com os cargos de EQUIPE do alvo: cargo cosmético (Kitsune, Booster, LV, cor, clã) acima do Staff
não barra mais a staff, porque a regra de nível já protege a equipe e quem barra os demais é o cargo da Kiza.
O que o Discord não deixa a gente conferir antes (2FA, restrições de integração) vira mensagem clara por código de erro (`explicar_erro`).
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Optional

import aiohttp
import discord

import config
import textos
from utils.permissoes import ids_header, nivel_do_membro, nivel_por_cargos

if TYPE_CHECKING:  # pragma: no cover
    from main import Kiza

log = logging.getLogger("kiza.moderacao")
MOTIVO_MAX = 500  # o motivo vai no registro de auditoria do Discord (limite de 512): o resto do código também corta em 500
ARQUIVO_CARGOS_VISUAL = Path(__file__).resolve().parent.parent / "cargos_visual.json"

# Códigos que a API do Discord devolve (https://discord.com/developers/docs/topics/opcodes-and-status-codes#json). Só estes são traduzidos;
# qualquer outro cai na mensagem genérica com o status e o código REAIS.
CODIGOS_DISCORD = {
    50013: "MOD_ERRO_PERMISSAO",   # Missing Permissions (permissão ou hierarquia)
    60003: "MOD_ERRO_2FA",         # Two factor is required for this operation
    50001: "MOD_ERRO_ACESSO",      # Missing Access
    10007: "MOD_ERRO_NAO_ENCONTRADO",  # Unknown Member
    50035: "MOD_ERRO_CORPO",       # Invalid Form Body
}


# ------------------------------------------------------------------ quem pode agir sobre quem
async def ids_de_equipe(bot: "Kiza", guild_id: int) -> set[int]:
    """Cargos que contam como EQUIPE: os mapeados a Helper/Staff/Admin no /setup e os Headers."""
    ids = {rid for rid, nivel in (await bot.banco.mapa_niveis(guild_id)).items() if nivel >= config.NIVEL_HELPER}
    ids.update(h for h in await ids_header(bot, guild_id) if h)
    return ids


def cargo_de_equipe_mais_alto(membro: discord.Member, ids_equipe: Iterable[int]) -> Optional[discord.Role]:
    """O cargo de equipe de posição mais alta que o membro tem (None = não é equipe)."""
    ids = set(ids_equipe)
    achados = [r for r in membro.roles if r.id in ids]
    return max(achados, key=lambda r: r.position) if achados else None


async def verificar_alvo(bot: "Kiza", guild: discord.Guild, autor: discord.Member, alvo: discord.Member, *, hierarquia_discord: bool) -> Optional[str]:
    """Texto de recusa se `autor` NÃO pode agir sobre `alvo`; None se pode. Usada por /timeout, /mutar, /silenciar, /remover-timeout, /kick, /ban,
    /warn e pelos botões dos painéis (uma regra só, sem cópias)."""
    if alvo.id == autor.id:
        return textos.MOD_SI_MESMO
    if alvo.id == bot.user.id:  # type: ignore[union-attr]
        return textos.MOD_BOT
    if alvo.id == guild.owner_id:
        return textos.MOD_DONO
    autor_e_dono = autor.id == guild.owner_id
    if not autor_e_dono and await nivel_do_membro(bot, alvo) >= await nivel_do_membro(bot, autor):
        return textos.MOD_NIVEL
    if hierarquia_discord:
        if alvo.top_role >= guild.me.top_role:
            return textos.MOD_BOT_HIERARQUIA
        if not autor_e_dono:
            equipe_do_alvo = cargo_de_equipe_mais_alto(alvo, await ids_de_equipe(bot, guild.id))
            if equipe_do_alvo is not None and equipe_do_alvo >= autor.top_role:
                return textos.MOD_HIERARQUIA
    return None


# ------------------------------------------------------------------ erros do Discord
def explicar_erro(exc: BaseException) -> str:
    """Mensagem para a staff a partir do erro REAL (código da API, status HTTP ou falha de rede)."""
    if isinstance(exc, discord.HTTPException):
        nome = CODIGOS_DISCORD.get(int(exc.code or 0))
        if nome:
            return getattr(textos, nome)
        return textos.MOD_ERRO_API.format(status=exc.status, codigo=exc.code or "—")
    if isinstance(exc, (aiohttp.ClientError, asyncio.TimeoutError, OSError)):
        return textos.MOD_ERRO_REDE
    return textos.MOD_ACAO_FALHOU


def contexto_do_erro(exc: BaseException) -> str:
    """Linha técnica para o log do bot (status, código e texto devolvidos pelo Discord)."""
    if isinstance(exc, discord.HTTPException):
        return f"{type(exc).__name__} status={exc.status} codigo={exc.code} texto={str(exc.text)[:200]!r}"
    return f"{type(exc).__name__}: {str(exc)[:200]}"


def motivo_do_discord(autor: Any, motivo: str) -> str:
    """Motivo no formato do registro de auditoria do Discord ('autor: motivo'), cortado no limite."""
    return f"{autor}: {motivo}"[:MOTIVO_MAX]


# ------------------------------------------------------------------ achar o membro (botões dos painéis)
_ID_DISCORD = re.compile(r"\d{15,20}")


async def resolver_membro(guild: discord.Guild, termo: str) -> tuple[Optional[discord.Member], Optional[str]]:
    """Membro a partir de um ID, uma menção (<@id>) ou o nome exato. Devolve (membro, None) ou (None, texto do erro)."""
    termo = (termo or "").strip()
    achado = _ID_DISCORD.search(termo)
    if achado:
        uid = int(achado.group())
        membro = guild.get_member(uid)
        if membro is None:
            try:
                membro = await guild.fetch_member(uid)
            except discord.HTTPException:
                membro = None
        return (membro, None) if membro is not None else (None, textos.MOD_MEMBRO_NAO_ACHADO)
    nome = termo.lstrip("@").strip().lower()
    if not nome:
        return None, textos.MOD_MEMBRO_NAO_ACHADO
    candidatos = [
        m for m in guild.members
        if nome in {m.name.lower(), (m.display_name or "").lower(), (getattr(m, "global_name", None) or "").lower()}
    ]
    if len(candidatos) == 1:
        return candidatos[0], None
    return None, (textos.MOD_MEMBRO_VARIOS if candidatos else textos.MOD_MEMBRO_NAO_ACHADO)


# ------------------------------------------------------------------ diagnóstico (só lê)
@dataclass(frozen=True)
class Problema:
    gravidade: str  # "alta" | "media" | "baixa"
    chave: str
    titulo: str
    explicacao: str
    sugestao: str


def grupos_de_gatilhos(caminho: Path = ARQUIVO_CARGOS_VISUAL) -> list[list[int]]:
    """Os grupos de cargos que ativam cada separador (cargos_visual.json). Arquivo ausente ou torto = nenhum grupo."""
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return [[int(i) for i in g.get("gatilhos", [])] for g in dados.get("separadores", [])]
    except (OSError, ValueError, TypeError, AttributeError):
        return []


def gatilhos_de_equipe_sem_nivel(grupos: list[list[int]], ids_equipe: set[int]) -> list[int]:
    """Cargos que ativam o separador DA EQUIPE (o grupo que tem cargos de equipe mapeados) mas não estão mapeados a nenhum nível nem são Header.
    Quem tem só esse cargo é tratado como membro comum pelo bot: não pode usar /timeout nem nenhum comando da equipe."""
    for grupo in grupos:
        if ids_equipe & set(grupo):
            return [i for i in grupo if i not in ids_equipe]
    return []


def membros_fora_do_alcance(guild: discord.Guild, mapa: dict[int, int], header_staff: Optional[int], header_helper: Optional[int]) -> dict[Any, int]:
    """Membros SEM nível de equipe cujo cargo mais alto é igual ou maior que o da Kiza (o Discord recusa timeout/kick neles). {cargo: quantos}."""
    topo = guild.me.top_role
    contagem: dict[Any, int] = {}
    for m in guild.members:
        if getattr(m, "bot", False) or nivel_por_cargos(m, mapa, header_staff, header_helper) >= config.NIVEL_HELPER:
            continue
        if m.top_role >= topo:
            contagem[m.top_role] = contagem.get(m.top_role, 0) + 1
    return contagem


def problemas_de_moderacao(
    guild: discord.Guild, *, mapa: dict[int, int], header_staff: Optional[int], header_helper: Optional[int], grupos: list[list[int]]
) -> list[Problema]:
    """O que impede /timeout, /kick e afins de funcionar, lido do servidor real. Lista vazia = nada a apontar (não prova que está tudo certo)."""
    problemas: list[Problema] = []
    if not guild.me.guild_permissions.moderate_members:
        problemas.append(Problema(
            "alta", "mod_moderar_membros", "O cargo da Kiza não tem **Moderar Membros**",
            "Sem essa permissão o /timeout (e /mutar, /silenciar) sempre falha.", "Ligue **Moderar Membros** no cargo da Kiza (Configurações > Cargos).",
        ))
    fora = membros_fora_do_alcance(guild, mapa, header_staff, header_helper)
    if fora:
        total = sum(fora.values())
        top = sorted(fora.items(), key=lambda kv: -kv[0].position)[:5]
        lista = ", ".join(f"{r.name} ({n})" for r, n in top)
        problemas.append(Problema(
            "alta", "mod_membros_acima", f"{total} membro(s) têm cargo igual ou acima do da Kiza",
            f"O Discord recusa timeout e expulsão neles: {lista}.", "Arraste o cargo da Kiza para cima desses cargos (ela só precisa ficar abaixo de Admin).",
        ))
    ids_equipe = {rid for rid, nivel in mapa.items() if nivel >= config.NIVEL_HELPER} | {h for h in (header_staff, header_helper) if h}
    sem_nivel = gatilhos_de_equipe_sem_nivel(grupos, ids_equipe)
    if sem_nivel:
        nomes = []
        for rid in sem_nivel:
            cargo = guild.get_role(rid)
            nomes.append(cargo.name if cargo is not None else f"`{rid}` (não existe mais)")
        problemas.append(Problema(
            "media", "mod_cargo_equipe_sem_nivel", "Cargo da equipe sem nível de permissão",
            f"{', '.join(nomes)} aparece junto dos cargos de equipe nos separadores, mas não está em **/setup > Níveis de permissão** nem é Header: "
            "quem tem só ele não consegue usar os comandos da equipe.",
            "Confira o que esse cargo é e mapeie-o ao nível certo (ou tire-o do grupo em cargos_visual.json). A Kiza não escolhe o nível sozinha.",
        ))
    if int(getattr(guild.mfa_level, "value", guild.mfa_level)):
        problemas.append(Problema(
            "baixa", "mod_2fa", "O servidor exige 2FA para moderação",
            "Se a conta dona do aplicativo da Kiza não tiver 2FA, o Discord recusa timeout, expulsão e banimento (erro 60003).",
            "Ative o 2FA na conta que é dona do aplicativo no Developer Portal.",
        ))
    return problemas
