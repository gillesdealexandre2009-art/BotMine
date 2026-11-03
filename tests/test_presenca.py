from cogs.presenca import ids_candidatos, minuto_do_dia


def test_minuto_fixo_por_dia_e_dentro_da_janela():
    a = minuto_do_dia(1, "2026-10-07", "midia", 14, 21)
    assert a == minuto_do_dia(1, "2026-10-07", "midia", 14, 21)
    assert 14 * 60 <= a < 21 * 60
    outros = {minuto_do_dia(1, f"2026-10-{d:02d}", "midia", 14, 21) for d in range(1, 20)}
    assert len(outros) > 5  # varia de um dia para o outro


def test_ids_candidatos():
    assert ids_candidatos("123, 456,x") == [123, 456]


def test_agenda_sem_desenho_e_lore_uma_vez_por_mes(tmp_path):
    """A Kiza não gera mais desenhos: a agenda nunca chama a mídia; o convite e a lore seguem."""
    import asyncio
    from datetime import datetime
    from types import SimpleNamespace

    from cogs.presenca import Presenca
    from database import Banco
    from utils.helpers import TZ

    async def cenario():
        banco = Banco(str(tmp_path / "p.db"))
        await banco.conectar()
        cerebro = SimpleNamespace(ativo=lambda g: _sempre())
        bot = SimpleNamespace(banco=banco, get_cog=lambda n: cerebro, user=SimpleNamespace(id=1))
        p = Presenca.__new__(Presenca)
        p.bot = bot
        chamadas = {"pub": 0, "lore": 0}

        async def pub(g):
            chamadas["pub"] += 1
            return True

        async def lore(g):
            chamadas["lore"] += 1
            return True

        p.postar_publicacoes, p.postar_lore = pub, lore
        guild = SimpleNamespace(id=1)

        def dia(d):
            return datetime(2026, 10, d, 20, 59, tzinfo=TZ)

        for d in (7, 7, 16, 17):
            await p._tique(guild, dia(d))
        assert not hasattr(p, "postar_midia")
        assert chamadas["lore"] == 1  # lore só uma vez por mês
        assert chamadas["pub"] >= 1
        await banco.fechar()

    asyncio.run(cenario())


async def _sempre():
    return True
