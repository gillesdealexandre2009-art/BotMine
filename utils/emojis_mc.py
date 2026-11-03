"""Emojis entre o Discord e o Minecraft.

* Discord → jogo: emoji personalizado (<:nome:id> ou <a:nome:id>) vira ":nome:" (o jogo mostra o glyph se a folha foi gerada por
  addon/tools/emojis_mc.py; senão fica o texto, que já é legível).
* Jogo → Discord: ":nome:" vira o emoji do servidor de verdade, se existir um com esse nome.
"""
from __future__ import annotations

import re
from typing import Iterable

_PERSONALIZADO = re.compile(r"<a?:([A-Za-z0-9_]{2,32}):\d{5,25}>")
_NOME = re.compile(r":([A-Za-z0-9_]{2,32}):")


def discord_para_jogo(texto: str) -> str:
    return _PERSONALIZADO.sub(lambda m: f":{m.group(1)}:", texto or "")


def mapa_de_emojis(emojis: Iterable[object]) -> dict[str, str]:
    """{nome minúsculo: "<:nome:id>"} dos emojis disponíveis do servidor (o primeiro de cada nome vale)."""
    mapa: dict[str, str] = {}
    for e in emojis:
        if getattr(e, "available", True) is False:
            continue
        nome = str(getattr(e, "name", "")).lower()
        if nome and nome not in mapa:
            mapa[nome] = str(e)
    return mapa


def jogo_para_discord(texto: str, mapa: dict[str, str]) -> str:
    if ":" not in (texto or "") or not mapa:
        return texto or ""
    return _NOME.sub(lambda m: mapa.get(m.group(1).lower(), m.group(0)), texto)
