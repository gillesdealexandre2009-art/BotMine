"""Guia do novato (v1.48.5): painel da vitrine, canal achado pelo nome e cargo Novato de 2 dias."""
import asyncio
import string
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import config
import textos
from cogs import vitrine
from utils.helpers import canal_da_funcao

CAMPOS_VALIDOS = {
    "regras", "cargos", "chat", "tickets", "duvidas", "verificacao", "apresentacoes", "comandos", "login", "ip", "pings",
    "moeda", "ping_caudas", "ping_xp", "novato_prazo",
}


def _campos(texto: str) -> set[str]:
    return {nome for _, nome, _, _ in string.Formatter().parse(texto) if nome}


def test_textos_do_guia_so_usam_campos_que_a_vitrine_preenche():
    usados = _campos(textos.NOVATO_DESC)
    for nome, valor in textos.NOVATO_CAMPOS:
        usados |= _campos(nome) | _campos(valor)
    assert usados and usados <= CAMPOS_VALIDOS, usados - CAMPOS_VALIDOS


def test_guia_cabe_no_embed_e_conta_o_prazo():
    valores = {c: "<#1>" for c in CAMPOS_VALIDOS} | {"novato_prazo": "2 dias", "moeda": "Caudas", "ping_caudas": "5", "ping_xp": "10"}
    e = vitrine.Vitrine._montar(textos.NOVATO_TITULO, textos.NOVATO_DESC, textos.NOVATO_CAMPOS, textos.NOVATO_RODAPE, valores)
    assert len(e) <= 6000 and len(e.fields) <= 25 and all(len(f.value) <= 1024 for f in e.fields)
    assert "2 dias" in (e.description or "") and "Li e aceito" in " ".join(f.value for f in e.fields)


def test_novato_dura_um_dia_e_o_canal_e_achado_pelo_nome():
    assert config.AJUSTES["novato_dias"][0] == 2
    assert "novato" in config.CANAIS_CONFIG and config.CANAIS_POR_NOME["novato"] == "novato"
    assert vitrine.PREFIXOS_ASSINATURA.count("NOVATO_") == 1
    canal = MagicMock(spec=discord.TextChannel)
    canal.name = "🌱⧽﹎guia-do-novato"
    canal.position = 3
    guild = SimpleNamespace(id=1, channels=[canal], get_channel=lambda _i: None)
    bot = SimpleNamespace(banco=SimpleNamespace(get_config_int=AsyncMock(return_value=None)))
    assert asyncio.run(canal_da_funcao(bot, guild, "novato")) is canal
