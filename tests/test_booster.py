"""Boosters: anúncio uma vez por período de boost no canal dos apoiadores, histórico no banco, painel no canal do Kitsune e a flag para o jogo."""
import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord

import config
import textos
from cogs.booster import Booster, eh_booster
from database import Banco

G = 1


def membro(uid, boost):
    return SimpleNamespace(id=uid, bot=False, mention=f"<@{uid}>", premium_since=boost, display_avatar=SimpleNamespace(url="https://x/a.png"), guild=None)


def test_anuncio_uma_vez_e_historico():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "b.db"))
            await b.conectar()
            enviados = []
            class CanalFalso(discord.TextChannel):  # passa no isinstance do cog
                def __init__(self):
                    pass

                id = config.CANAL_APOIADORES_ID

                async def send(self, **k):
                    enviados.append(k["embed"])

            canal = CanalFalso()
            guild = SimpleNamespace(id=G, get_channel=lambda cid: canal if cid == config.CANAL_APOIADORES_ID else SimpleNamespace(mention="#seja-um-kitsune"))
            cog = Booster(SimpleNamespace(banco=b, guilds=[guild], get_cog=lambda n: None))
            antes, depois = membro(7, None), membro(7, discord.utils.utcnow())
            antes.guild = depois.guild = guild
            await cog.on_member_update(antes, depois)
            await cog.on_member_update(antes, depois)  # evento repetido: não anuncia de novo
            assert len(enviados) == 1 and "<@7>" in enviados[0].description and "Booster" in enviados[0].title
            assert [int(x["user_id"]) for x in await b.boosters_ativos(G)] == [7]
            await cog.on_member_update(depois, antes)  # parou de impulsionar
            assert await b.boosters_ativos(G) == []
            await cog.on_member_update(antes, depois)  # voltou a impulsionar: anuncia de novo
            assert len(enviados) == 2
            await b.fechar()

    asyncio.run(c())
    assert eh_booster(membro(1, discord.utils.utcnow())) and not eh_booster(membro(1, None)) and not eh_booster(None)


def test_painel_e_flag_para_o_jogo():
    assert config.CANAL_SEJA_KITSUNE_ID == 1549277768015937597 and config.CANAL_APOIADORES_ID == 1565726591722463252
    assert "booster" in config.COGS and len(textos.BOOSTER_PAINEL_CAMPOS) == 4
    vitrine = open("cogs/vitrine.py", encoding="utf-8").read()
    assert '("booster", self.publicar_booster)' in vitrine and "BOOSTER_PAINEL_" in vitrine
    ponte = open("cogs_minecraft/ponte.py", encoding="utf-8").read()
    assert 'resposta["booster"] = getattr(membro, "premium_since", None) is not None' in ponte
    vinculo = open("addon/vulpus_bp/scripts/sistemas/vinculo.js", encoding="utf-8").read()
    assert "receberBooster(id, r.corpo.booster)" in vinculo
