"""Selos (badges) das páginas. Os OFICIAIS vêm do servidor (cargo, tempo de casa, parceria) ou são concedidos pela equipe: a pessoa nunca se dá um.
Ela só escolhe quais mostrar. Selos próprios (texto livre) existem, mas aparecem marcados como "da própria pessoa", sem o visto de verificado."""
from __future__ import annotations

from typing import Any

# id -> (rótulo, emoji, descrição, categoria, automático?)
CATALOGO: dict[str, tuple[str, str, str, str, bool]] = {
    "staff": ("Equipe VULPUS", "🛡️", "Faz parte da equipe da VULPUS.", "equipe", True),
    "kitsune": ("Kitsune", "🦊", "Membro do programa Kitsune.", "oficial", True),
    "parceiro": ("Parceiro", "🤝", "Responde por um servidor parceiro da VULPUS.", "oficial", True),
    "mega-parceiro": ("Mega Parceiro", "⭐", "Responde por uma Mega Parceria ativa.", "oficial", True),
    "veterano": ("Veterano", "🏅", "Está na VULPUS há mais de um ano.", "conquista", True),
    "fundador": ("Fundação", "🌱", "Estava aqui no começo da VULPUS.", "oficial", False),
    "destaque": ("Destaque", "✨", "Página escolhida como destaque pela equipe.", "oficial", False),
    "evento": ("Participou de evento", "🎉", "Participou de um evento da comunidade.", "evento", False),
    "campeao": ("Campeão", "🏆", "Venceu uma competição da comunidade.", "conquista", False),
    "contribuidor": ("Contribuidor", "🛠️", "Ajudou a construir a comunidade.", "conquista", False),
    "construtor": ("Construtor", "🧱", "Construiu algo para o servidor.", "conquista", False),
    "apoiador": ("Apoiador", "💜", "Apoia a VULPUS.", "oficial", False),
}
CONCEDIVEIS = tuple(k for k, v in CATALOGO.items() if not v[4])
ORDEM = tuple(CATALOGO)


def descrever(ident: str) -> dict[str, Any]:
    r, e, d, c, _ = CATALOGO[ident]
    return {"id": ident, "rotulo": r, "emoji": e, "descricao": d, "categoria": c, "verificado": True}


def montar(automaticos: set[str], concedidos: list[str], ocultos: list[str], mostrar: bool = True) -> list[dict[str, Any]]:
    """Selos verificados que aparecem na página (sem os que a pessoa escondeu), na ordem do catálogo."""
    if not mostrar:
        return []
    tem = {b for b in automaticos if b in CATALOGO} | {b for b in concedidos if b in CATALOGO}
    return [descrever(b) for b in ORDEM if b in tem and b not in set(ocultos)]
