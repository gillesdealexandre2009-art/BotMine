"""Cartão visual de perfil da Kiza: agora desenhado por utils/painel.py (madeira, pergaminho e ícones próprios, no estilo do site).

Mantém a assinatura antiga para o cog de economia e os testes; os dados chegam prontos e nada aqui toca o banco nem o Discord."""
from __future__ import annotations

from typing import Any, Optional


LARGURA = 1672
ALTURA = 941


def renderizar_cartao_perfil(
    *,
    nome: str,
    titulo: str,
    saldo: int,
    nivel: int,
    xp_total: int,
    sequencia: int,
    duelo: Optional[dict[str, Any]] = None,
    dupla: Optional[str] = None,
    pvp: Optional[dict[str, Any]] = None,
    avatar_bytes: Optional[bytes] = None,
    kitsune: bool = False,
    xp_nivel: Optional[tuple[int, int]] = None,
    moeda: str = "Caudas",
    bio: Optional[str] = None,
    instagram: Optional[str] = None,
    jogo: Optional[dict[str, Any]] = None,
    jogo_msg: Optional[str] = None,
    mortes: Optional[str] = None,
    cor_nome: Optional[int] = None,
    cena: Optional[str] = None,
    tinta: Optional[tuple[int, int, int]] = None,
) -> bytes:
    """PNG 1672x941 do perfil a partir dos dados já consultados pelo cog."""
    from utils import painel  # import aqui: sem numpy só o /perfil falha, o cog de economia carrega

    return painel.perfil(
        nome=nome, titulo=titulo, saldo=saldo, nivel=nivel, xp_total=xp_total, sequencia=sequencia, duelo=duelo, dupla=dupla, pvp=pvp,
        avatar_bytes=avatar_bytes, kitsune=kitsune, xp_nivel=xp_nivel, moeda=moeda, bio=bio, instagram=instagram, jogo=jogo, jogo_msg=jogo_msg, mortes=mortes, cor_nome=cor_nome, cena=cena, tinta=tinta,
    )
