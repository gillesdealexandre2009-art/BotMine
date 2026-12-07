"""Pendência única: limpeza completa na primeira conta que a pessoa indicada ligar (e só uma vez)."""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from types import SimpleNamespace

from cogs import pendencia_clear as P
from database import Banco

G = 1


def test_mesma_conta_ignora_maiuscula():
    assert P.mesma_conta("strongrecord793") and not P.mesma_conta("Outra")


def test_limpeza_so_para_a_pessoa_e_uma_vez():
    async def cenario():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            banco = Banco(str(Path(d) / "t.db"))
            await banco.conectar()
            try:
                bot = SimpleNamespace(banco=banco, get_cog=lambda _n: None, user=None, guilds=[])
                cog = P.PendenciaClear(bot)  # type: ignore[arg-type]
                guild = SimpleNamespace(id=G)
                assert await cog.ao_vincular(guild, 999, "Alguem") is None  # outra pessoa: nada
                assert await banco.acoes_pendentes(G, 10) == []
                aid = await cog.ao_vincular(guild, P.USER_ID, "StrongRecord793")
                assert aid
                fila = await banco.acoes_pendentes(G, 10)
                assert len(fila) == 1 and fila[0]["tipo"] == "limpeza_completa" and fila[0]["alvo_nome"] == "StrongRecord793"
                assert await cog.ao_vincular(guild, P.USER_ID, "OutraConta") is None  # uma vez só
                assert len(await banco.acoes_pendentes(G, 10)) == 1
            finally:
                await banco.fechar()

    asyncio.run(cenario())
