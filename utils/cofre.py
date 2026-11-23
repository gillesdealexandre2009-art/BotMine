"""Cofre das chaves de IA dos servidores: criptografia em repouso (Fernet) com a chave-mestra em `KIZA_COFRE_CHAVE` (variável do Railway, fora do banco e do repositório).

Regras: a chave de um servidor só é decifrada na hora de usar, nunca volta para a tela (só os 4 últimos caracteres), nunca entra em log nem em erro.
Sem `KIZA_COFRE_CHAVE`, o cofre se recusa a guardar qualquer coisa (melhor não guardar do que guardar em claro).
"""
from __future__ import annotations

import os
import re
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

FORMATO_ANTHROPIC = re.compile(r"^sk-ant-[A-Za-z0-9_\-]{20,300}$")


class CofreIndisponivel(RuntimeError):
    """Sem chave-mestra configurada (ou inválida): nada é guardado."""


def _fernet() -> Fernet:
    mestra = os.getenv("KIZA_COFRE_CHAVE", "").strip()
    if not mestra:
        raise CofreIndisponivel("KIZA_COFRE_CHAVE não está configurada")
    try:
        return Fernet(mestra.encode())
    except (ValueError, TypeError) as e:
        raise CofreIndisponivel("KIZA_COFRE_CHAVE inválida (precisa ser uma chave Fernet de 32 bytes em base64)") from e


def disponivel() -> bool:
    try:
        _fernet()
        return True
    except CofreIndisponivel:
        return False


def cifrar(segredo: str) -> str:
    return _fernet().encrypt(segredo.encode()).decode()


def decifrar(cifrado: str) -> Optional[str]:
    """O segredo, ou None se não der para decifrar (chave-mestra trocada, dado corrompido)."""
    try:
        return _fernet().decrypt(cifrado.encode()).decode()
    except (InvalidToken, ValueError):
        return None


def ultimos4(segredo: str) -> str:
    return segredo[-4:]


def formato_valido(provedor: str, segredo: str) -> bool:
    """Só confere o formato (nada de rede aqui). Hoje só a Anthropic."""
    return provedor == "anthropic" and bool(FORMATO_ANTHROPIC.match(segredo.strip()))
