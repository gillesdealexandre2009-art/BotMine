"""DM de boas-vindas: passo a passo com IP em texto, sem marcar cargo (em DM vira 'desconhecido'), uma vez por pessoa."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import config
import textos
from cogs.entrada import Entrada


def _cenario(ligado=1, ja_enviou=None):
    banco = SimpleNamespace(
        ajuste=AsyncMock(return_value=ligado),
        get_config=AsyncMock(return_value=ja_enviou),
        set_config=AsyncMock(),
        get_config_int=AsyncMock(return_value=None),
    )
    guild = MagicMock(id=1)
    guild.channels = []
    guild.get_channel = lambda _i: None
    membro = MagicMock(id=10, guild=guild, display_name="Ana")
    membro.send = AsyncMock()
    return SimpleNamespace(bot=SimpleNamespace(banco=banco)), membro, banco


def test_dm_tem_ip_porta_e_o_nome_do_ping_em_texto():
    cog, membro, _ = _cenario()
    asyncio.run(Entrada._dm_boas_vindas(cog, membro))
    membro.send.assert_awaited_once()
    e = membro.send.await_args.kwargs["embed"]
    texto = " ".join(f.value for f in e.fields) + (e.description or "")
    _, ip, porta = config.MC_SERVIDORES[0]
    assert ip in texto and str(porta) in texto
    assert "@Chamar para jogar" in texto and "<@&" not in texto and "<#" not in texto  # nada de marcação em DM


def test_dm_so_uma_vez_e_respeita_o_ajuste():
    cog, membro, banco = _cenario(ja_enviou="1")
    asyncio.run(Entrada._dm_boas_vindas(cog, membro))
    membro.send.assert_not_awaited()
    cog, membro, _ = _cenario(ligado=0)
    asyncio.run(Entrada._dm_boas_vindas(cog, membro))
    membro.send.assert_not_awaited()
    assert "dm_boas_vindas" in config.AJUSTES


def test_dm_fechada_nao_quebra():
    import discord

    cog, membro, _ = _cenario()
    membro.send = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=403), "fechada"))
    asyncio.run(Entrada._dm_boas_vindas(cog, membro))  # não levanta
    assert all(len(v) <= 1024 for _, v in textos.DM_BEM_VINDO_CAMPOS)
