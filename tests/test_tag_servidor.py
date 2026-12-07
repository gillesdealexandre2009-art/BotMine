"""Tag da Toca: estado da tag, cargo visual e presente único."""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import config
from cogs import tag_servidor as TS
from database import Banco

G = 10


def pg(id_, ligada=True, tag="キツネ"):
    return SimpleNamespace(id=id_, identity_enabled=ligada, tag=tag)


def test_estado_da_tag():
    assert TS.estado_da_tag(SimpleNamespace(primary_guild=pg(G)), G) == "usa"
    assert TS.estado_da_tag(SimpleNamespace(primary_guild=pg(G, ligada=False)), G) == "desligada"
    assert TS.estado_da_tag(SimpleNamespace(primary_guild=pg(99)), G) == "outra"
    assert TS.estado_da_tag(SimpleNamespace(primary_guild=pg(None)), G) == "nao"
    assert TS.estado_da_tag(SimpleNamespace(), G) == "nao"


def test_conferir_da_cargo_e_presente_uma_vez_e_tira_o_cargo_ao_sair():
    async def cenario():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            banco = Banco(str(Path(d) / "t.db"))
            await banco.conectar()
            try:
                cargo = SimpleNamespace(id=500, name=TS.NOME_CARGO, managed=False)
                guild = SimpleNamespace(id=G, roles=[cargo], get_role=lambda rid: cargo if rid == 500 else None, create_role=AsyncMock(return_value=cargo))
                roles: list = []
                membro = SimpleNamespace(id=7, bot=False, guild=guild, primary_guild=pg(G), roles=roles, send=AsyncMock(),
                                         add_roles=AsyncMock(side_effect=lambda r, **k: roles.append(r)), remove_roles=AsyncMock(side_effect=lambda r, **k: roles.remove(r)))
                guild.get_member = lambda uid: membro
                cog = TS.TagServidor(SimpleNamespace(banco=banco, guilds=[guild]))  # type: ignore[arg-type]
                antes = await banco.saldo(G, 7)
                assert await cog.conferir(membro) == "novo"
                assert cargo in roles and await banco.saldo(G, 7) == antes + config.TAG_BONUS_CAUDAS
                membro.send.assert_awaited_once()
                assert await cog.conferir(membro) == "ja"  # presente só uma vez
                assert await banco.saldo(G, 7) == antes + config.TAG_BONUS_CAUDAS
                membro.primary_guild = pg(99)  # trocou a tag
                assert await cog.conferir(membro) == "outra" and cargo not in roles
                membro.primary_guild = pg(G)  # voltou: cargo de volta, sem presente de novo
                assert await cog.conferir(membro) == "ja" and cargo in roles
                assert await banco.saldo(G, 7) == antes + config.TAG_BONUS_CAUDAS
            finally:
                await banco.fechar()

    asyncio.run(cenario())
