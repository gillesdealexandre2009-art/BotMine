"""Variáveis das mensagens e embeds do Painel da Kiza ({@user}, {guild.size}, {user.avatar}...). Valores reais, tirados do servidor e de quem entrou ou saiu.

`DOC` lista tudo o que existe (é o que o painel mostra na tabela "Quais variáveis posso usar?"). As antigas ({user}, {username}, {server}, {count}) continuam valendo.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")

# (variável, descrição, vale só quando há uma pessoa (entrada/saída))
DOC: tuple[tuple[str, str, bool], ...] = (
    ("{@user}", "Menção de quem entrou ou saiu", True),
    ("{user.name}", "Nome de quem entrou ou saiu", True),
    ("{user}", "Mesmo que {user.name}", True),
    ("{user.avatar}", "Link da foto de perfil (use em Miniatura ou Imagem)", True),
    ("{user.id}", "ID da pessoa", True),
    ("{user.discriminator}", "Discriminador (0000 nas contas novas)", True),
    ("{user.tag}", "@usuário da pessoa", True),
    ("{user.created}", "Data em que a conta foi criada", True),
    ("{user.age}", "Há quantos dias a conta existe", True),
    ("{user.joined}", "Data em que entrou no servidor", True),
    ("{user.position}", "Posição de entrada (ex.: 128º membro)", True),
    ("{guild.name}", "Nome do servidor", False),
    ("{guild}", "Mesmo que {guild.name}", False),
    ("{guild.size}", "Total de membros do servidor", False),
    ("{guild.icon}", "Link do ícone do servidor (use em Miniatura ou Imagem)", False),
    ("{guild.id}", "ID do servidor", False),
    ("{guild.owner}", "Nome de quem é dono do servidor", False),
    ("{guild.boosts}", "Quantidade de impulsos (boosts)", False),
    ("{guild.channels}", "Quantidade de canais", False),
    ("{date}", "Data de hoje (horário de Brasília)", False),
    ("{time}", "Hora agora (horário de Brasília)", False),
    # as antigas, para o que já foi salvo
    ("{username}", "Mesmo que {user.name} (antigo)", True),
    ("{server}", "Mesmo que {guild.name} (antigo)", False),
    ("{count}", "Mesmo que {guild.size} (antigo)", False),
)
CHAVES = tuple(c for c, _d, _p in DOC)
SO_LINK = ("{user.avatar}", "{guild.icon}")  # podem ficar sozinhas num campo de link (imagem, miniatura...)


def ordinal(n: int) -> str:
    return f"{n}º"


def _data(dt: Optional[datetime]) -> str:
    return dt.astimezone(TZ).strftime("%d/%m/%Y") if dt else "?"


def valores_servidor(guild: Any, agora: Optional[datetime] = None) -> dict[str, str]:
    agora = agora or datetime.now(timezone.utc)
    dono = getattr(guild, "owner", None)
    icone = getattr(guild, "icon", None)
    nome = str(getattr(guild, "name", "Servidor"))
    tam = str(getattr(guild, "member_count", 0) or 0)
    return {
        "{guild.name}": nome, "{guild}": nome, "{server}": nome,
        "{guild.size}": tam, "{count}": tam,
        "{guild.icon}": str(icone.url) if icone is not None else "",
        "{guild.id}": str(getattr(guild, "id", "")),
        "{guild.owner}": str(getattr(dono, "display_name", "") or getattr(dono, "name", "")) if dono else "",
        "{guild.boosts}": str(getattr(guild, "premium_subscription_count", 0) or 0),
        "{guild.channels}": str(len(getattr(guild, "channels", []) or [])),
        "{date}": agora.astimezone(TZ).strftime("%d/%m/%Y"), "{time}": agora.astimezone(TZ).strftime("%H:%M"),
    }


def valores_membro(guild: Any, membro: Any, agora: Optional[datetime] = None, posicao: Optional[int] = None) -> dict[str, str]:
    """Todas as variáveis, com os dados reais de `membro` (quem entrou, saiu, ou a pessoa usada na prévia)."""
    v = valores_servidor(guild, agora)
    agora = agora or datetime.now(timezone.utc)
    nome = str(getattr(membro, "display_name", None) or getattr(membro, "name", "membro"))
    avatar = getattr(membro, "display_avatar", None)
    criada = getattr(membro, "created_at", None)
    entrou = getattr(membro, "joined_at", None)
    dias = max(0, (agora - criada).days) if criada else 0
    pos = posicao if posicao is not None else int(getattr(guild, "member_count", 0) or 0)
    v.update({
        "{@user}": getattr(membro, "mention", f"@{nome}"), "{user.name}": nome, "{user}": nome, "{username}": nome,
        "{user.avatar}": str(avatar.url) if avatar is not None else "", "{user.id}": str(getattr(membro, "id", "")),
        "{user.discriminator}": str(getattr(membro, "discriminator", "0000") or "0000"), "{user.tag}": "@" + str(getattr(membro, "name", nome)),
        "{user.created}": _data(criada), "{user.age}": f"{dias} dia{'s' if dias != 1 else ''}", "{user.joined}": _data(entrou), "{user.position}": ordinal(pos),
    })
    return v


def exemplo_sem_pessoa(guild: Any) -> dict[str, str]:
    """Valores de exemplo para as variáveis de pessoa (prévia no painel, quando ninguém entrou de verdade)."""
    v = valores_servidor(guild)
    v.update({"{@user}": "@NovaPessoa", "{user.name}": "NovaPessoa", "{user}": "NovaPessoa", "{username}": "NovaPessoa", "{user.avatar}": "", "{user.id}": "123456789012345678",
              "{user.discriminator}": "0000", "{user.tag}": "@novapessoa", "{user.created}": "01/01/2024", "{user.age}": "700 dias", "{user.joined}": v["{date}"], "{user.position}": ordinal(int(v["{guild.size}"] or 0))})
    return v


def trocar(texto: str, valores: dict[str, str]) -> str:
    """Troca só as variáveis conhecidas; o resto do texto fica como está. As mais longas primeiro, para {user.name} nunca ser lido como {user}."""
    if not texto or "{" not in texto:
        return texto
    for chave in sorted(valores, key=len, reverse=True):
        if chave in texto:
            texto = texto.replace(chave, valores[chave])
    return texto
