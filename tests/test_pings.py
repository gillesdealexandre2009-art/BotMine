"""Pings: contas do bônus, pagamento uma vez por dia e origem, configuração e as enquetes do servidor."""
import asyncio
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

import config
import textos
from cogs.kitsune_extras import embed_votacao, resultado_da_votacao, texto_da_enquete
from cogs.pings import bonus_do_daily, nome_do_ping, pings_ligados
from database import Banco
from utils.helpers import canal_da_funcao

G, U = 1, 10


def rodar(c):
    return asyncio.run(c())


# ------------------------------------------------------------------ configuração
def test_lista_de_pings_e_configuracao():
    chaves = [p[0] for p in config.PINGS]
    assert len(chaves) == len(set(chaves)) and "bump" in chaves and len(chaves) >= 9
    assert config.chave_cargo_ping("bump") == "cargo_bump"  # o bump segue com o cargo de sempre
    assert config.chave_cargo_ping("eventos") == "cargo_ping_eventos"
    for chave in ("ping_ligado", "ping_daily_caudas", "ping_daily_xp", "vitrine_auto"):
        assert chave in config.AJUSTES
    assert config.AJUSTES["ping_daily_caudas"][0] > 0 and config.AJUSTES["ping_daily_xp"][0] > 0
    assert "pings" in config.COGS and "pings" in config.CANAIS_CONFIG and config.CANAIS_POR_NOME["pings"] == "pings"
    assert "enquetes" in config.CANAIS_CONFIG
    assert all(len(b) <= 25 for b in config.blocos_de_canais()) and len(config.CANAIS_CONFIG) <= 50  # um menu do Discord por bloco


def test_daily_dos_pings_nao_fica_absurdo_perto_do_daily_normal():
    """O valor padrão por ping tem de ser pequeno perto da diária base: todos os pings juntos não podem valer vários dailies."""
    por_ping = config.AJUSTES["ping_daily_caudas"][0]
    total = por_ping * len(config.PINGS)
    assert total <= 4 * config.AJUSTES["daily_base"][0]


# ------------------------------------------------------------------ funções puras
def test_pings_ligados_so_conta_o_que_tem_cargo_criado():
    ids = {"avisos": 100, "eventos": 200, "bump": 300}  # os outros ainda não têm cargo
    assert pings_ligados({100, 300, 999}, ids) == ["avisos", "bump"]
    assert pings_ligados({999}, ids) == []
    assert pings_ligados({100}, {}) == []


def test_bonus_acumula_por_ping_e_nunca_e_negativo():
    assert bonus_do_daily(0, 10, 10) == (0, 0)
    assert bonus_do_daily(1, 10, 5) == (10, 5)
    assert bonus_do_daily(7, 10, 5) == (70, 35)  # soma
    assert bonus_do_daily(3, -5, -5) == (0, 0)
    assert nome_do_ping("bump") == "Bump"


# ------------------------------------------------------------------ banco: paga uma vez por dia e origem
def test_bonus_paga_uma_vez_por_dia_e_por_origem(tmp_path):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            r = await banco.ping_bonus_aplicar(G, U, "dc", "2026-10-30", 3, 30, 30)
            assert r is not None and r["saldo"] == 30 and r["xp_depois"] - r["xp_antes"] == 30
            assert await banco.ping_bonus_aplicar(G, U, "dc", "2026-10-30", 3, 30, 30) is None  # mesmo dia, mesma origem: não paga de novo
            r2 = await banco.ping_bonus_aplicar(G, U, "mc", "2026-10-30", 3, 30, 30)  # a diária do jogo é outra origem
            assert r2 is not None and r2["saldo"] == 60
            r3 = await banco.ping_bonus_aplicar(G, U, "dc", "2026-10-31", 4, 40, 40)  # dia seguinte paga de novo
            assert r3 is not None and r3["saldo"] == 100
            assert await banco.saldo(G, U) == 100
            assert await banco.ping_bonus_total(G, U) == (100, 100)
            # entradas inválidas não pagam nada
            assert await banco.ping_bonus_aplicar(G, U, "xx", "2026-11-01", 1, 10, 10) is None
            assert await banco.ping_bonus_aplicar(G, U, "dc", "2026-11-01", 0, 10, 10) is None
            assert await banco.saldo(G, U) == 100
        finally:
            await banco.fechar()

    rodar(c)


# ------------------------------------------------------------------ ponte: o jogo só ganha bônus de uma diária de HOJE
def test_ponte_ignora_diaria_que_nao_e_de_hoje():
    from cogs_minecraft.ponte import Ponte

    fake = SimpleNamespace(bot=SimpleNamespace(get_cog=lambda _n: pytest_nao_deveria_chamar()))

    def pytest_nao_deveria_chamar():  # se chegasse aqui, o bônus estaria sendo pago por um dia que não é hoje
        raise AssertionError("não devia procurar o cog")

    async def c():
        assert await Ponte._bonus_pings_da_diaria(fake, G, U, "2000-01-01") is None
        assert await Ponte._bonus_pings_da_diaria(fake, G, U, None) is None
        assert await Ponte._bonus_pings_da_diaria(fake, G, U, 123) is None

    rodar(c)


# ------------------------------------------------------------------ textos
def test_textos_dos_pings_deixam_o_bonus_claro():
    assert "+{caudas}" in textos.PINGS_DESC and "XP por ping" in textos.PINGS_DESC and "acumula" in textos.PINGS_DESC
    texto = textos.PINGS_DESC.format(caudas="10 Caudas", xp=10, total=10, total_c="100 Caudas", total_x=100)
    assert "+10 Caudas" in texto and "+100 Caudas" in texto
    assert "{pings}" in textos.INFOS_CAMPOS[0][1] and "ping_caudas" in textos.COMANDOS_CAMPOS[1][1]  # painéis fixos citam o bônus
    assert "pings" in next(c for c in textos.CHANGELOG if c[0] == "1.18.0")[2][0].lower() and textos.CHANGELOG[0][0] == config.VERSAO


# ------------------------------------------------------------------ enquetes do servidor
def test_resultado_da_enquete():
    ops = ["A", "B", "C"]
    assert resultado_da_votacao(ops, {}) == ([], 0, 0)
    assert resultado_da_votacao(ops, {0: 2, 1: 5, 2: 1}) == ([1], 5, 8)
    assert resultado_da_votacao(ops, {0: 3, 2: 3}) == ([0, 2], 3, 6)  # empate
    assert "sem votos" in texto_da_enquete(4, "T", ops, {})
    vence = texto_da_enquete(4, "Qual?", ops, {0: 2, 1: 5})
    assert "**B** venceu" in vence and "sugestão" in vence and "71%" in vence
    assert "Empate" in texto_da_enquete(4, "Qual?", ops, {0: 3, 1: 3})


def test_embed_da_enquete_diz_que_so_kitsune_vota_e_vale_como_sugestao():
    e = embed_votacao("Qual tema?", ["A", "B"], {0: 1}, int(time.time()) + 100, False, enquete=True)
    assert "Enquete do servidor" in e.title and "sugestão" in e.description and "Kitsunes" in e.description
    assert "sugestão" in embed_votacao("x", ["A", "B"], {}, 1, True, enquete=True).description  # encerrada também
    assert "Enquete" not in embed_votacao("Qual?", ["A", "B"], {}, 10, False).title  # votação comum continua igual


# ------------------------------------------------------------------ canal da lore
def test_lore_usa_o_canal_padrao_quando_nada_foi_configurado():
    canal = MagicMock(spec=discord.TextChannel)
    guild = MagicMock()
    guild.channels = []
    guild.get_channel = lambda cid: canal if cid == config.CANAIS_PADRAO_ID["lore"] else None
    bot = SimpleNamespace(banco=SimpleNamespace(get_config_int=AsyncMock(return_value=None)))

    async def c():
        assert await canal_da_funcao(bot, guild, "lore") is canal
        assert await canal_da_funcao(bot, guild, "chat") is None  # só a lore tem canal padrão

    rodar(c)
    assert config.CANAIS_PADRAO_ID["lore"] == 1555290916829401221
    assert "Hanami" in textos.LORE_CAPITULOS[-1][1] and len(textos.LORE_CAPITULOS) == 6


# ------------------------------------------------------------------ marcação só por cargo de ping
def test_marcar_ping_so_deixa_passar_o_cargo_do_ping():
    from utils.helpers import marcar_ping

    cargo = MagicMock(spec=discord.Role)
    cargo.is_default.return_value = False
    guild = MagicMock(id=1)
    guild.get_role = lambda i: cargo if i == 77 else None
    banco = SimpleNamespace(get_config_int=AsyncMock(side_effect=lambda g, k: 77 if k == "cargo_ping_changelog_discord" else None))
    bot = SimpleNamespace(banco=banco)

    async def c():
        r, perm = await marcar_ping(bot, guild, "changelog_discord")
        assert r is cargo and perm.roles == [cargo] and perm.everyone is False and perm.users is False
        r, perm = await marcar_ping(bot, guild, "eventos")  # ping sem cargo criado: não marca ninguém
        assert r is None and perm.roles is False and perm.everyone is False and perm.users is False

    rodar(c)
