"""Rede da Kiza: a casa (VULPUS) + os servidores com Mega Parceria ativa. Funções puras (sem Discord e sem banco), fáceis de testar.

- Memória única: o que a Kiza aprende sobre uma pessoa fica guardado no servidor-casa e vale em todos os servidores da rede.
- "Te vi lá": ela sabe em quais servidores da rede já falou com a pessoa e pode comentar, de leve.
- Resposta em servidor parceiro: sem links, sem menções e sem prometer nada.
"""
from __future__ import annotations

import re
from typing import Iterable, Sequence

RE_LINK = re.compile(r"(https?://\S+|\bwww\.\S+|\b(?:discord\.gg|discord\.com/invite)/\S+)", re.IGNORECASE)
RE_MENCAO = re.compile(r"@(everyone|here)|<@[!&]?\d+>|<#\d+>", re.IGNORECASE)


def guild_de_memoria(guild_id: int, casas: Sequence[int]) -> int:
    """Em qual servidor a memória da pessoa fica guardada: sempre na casa (assim ela vale na rede toda). Sem casa conhecida, no próprio servidor."""
    return int(casas[0]) if casas else int(guild_id)


def linha_vistos(nome: str, vistos: Iterable[str]) -> str:
    """Linha de contexto para o modelo: onde a Kiza já viu a pessoa. Vazia se não há outro servidor."""
    lista = [v for v in vistos if v][:3]
    if not lista:
        return ""
    onde = ", ".join(lista)
    return (
        f"Você já conversou com {nome} também em outros servidores da sua rede de parceiros: {onde}. Isso não é segredo. "
        f"Se combinar com o assunto, comente de leve e UMA vez, no jeito 'nossa, te vi lá no {lista[0]}'. Não invente o que ela fez ou disse lá."
    )


def sanear_parceiro(texto: str) -> str:
    """Tira o que nunca deve sair de uma resposta em servidor parceiro: links, convites e menções."""
    texto = RE_LINK.sub("", texto)
    texto = RE_MENCAO.sub("", texto)
    return re.sub(r"[ \t]{2,}", " ", texto).strip()
