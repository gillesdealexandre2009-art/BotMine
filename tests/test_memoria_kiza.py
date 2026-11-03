"""Memória nova da Kiza: fato parecido substitui o antigo (nada de lista repetida), fato que não traz nada novo é ignorado, e a
conversa com IA é só para Kitsunes (e o dono); o teto de gasto do dia corta a IA."""
import asyncio
import os
import tempfile
from types import SimpleNamespace

from cogs.cerebro import Cerebro, custo_em_dolares
from database import Banco
from utils.memoria import parecido, sobra_do_novo

G, U = 1, 10


def test_parecido():
    a = "kope gosta de vermelho, raposas, sangue, lua e madrugada"
    assert parecido(a, "Kope curte vermelho, raposas, sangue, lua e madrugada.")
    assert parecido("se chama Kope (também C0brs), é o criador da comunidade VULPUS e gosta de vermelho, raposas, sangue, lua e madrugada", a)
    assert not parecido("tem um gato chamado Pipoca", "tem um cachorro chamado Pipoca")
    assert not parecido("joga no celular", "mora em Recife")
    assert not sobra_do_novo(a, "se chama Kope, é o criador da VULPUS e gosta de vermelho, raposas, sangue, lua e madrugada")


def test_banco_nao_repete_e_atualiza():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "m.db"))
            await b.conectar()
            assert await b.lembrar_cerebro(G, U, "kope gosta de vermelho, raposas, sangue, lua e madrugada")
            for frase in ("Kope curte vermelho, raposas, sangue, lua e madrugada", "curte vermelho, raposas, sangue, lua e madrugada."):
                assert not await b.lembrar_cerebro(G, U, frase)  # mesma coisa com outras palavras: ignora
            assert await b.lembrar_cerebro(G, U, "se chama Kope, é o criador da VULPUS e gosta de vermelho, raposas, sangue, lua e madrugada")
            assert await b.lembrar_cerebro(G, U, "tem um gato chamado Pipoca")
            fatos = await b.memorias_cerebro(G, U)
            assert fatos == ["se chama Kope, é o criador da VULPUS e gosta de vermelho, raposas, sangue, lua e madrugada", "tem um gato chamado Pipoca"]
            for i in range(30):
                await b.lembrar_cerebro(G, U, f"fato número {i} sobre assunto{i} diferente{i}")
            assert len(await b.memorias_cerebro(G, U, 50)) == 15  # guarda só os 15 mais recentes
            await b.fechar()

    asyncio.run(c())


def test_so_kitsune_e_dono():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "k.db"))
            await b.conectar()
            await b.set_config(G, "cargo_kitsune", "777")
            kit = SimpleNamespace(id=2, roles=[SimpleNamespace(id=777)])
            comum = SimpleNamespace(id=3, roles=[SimpleNamespace(id=5)])
            dono = SimpleNamespace(id=1, roles=[])
            membros = {2: kit, 3: comum, 1: dono}
            guild = SimpleNamespace(id=G, owner_id=1, get_member=lambda u: membros.get(u))
            cer = Cerebro(SimpleNamespace(banco=b, guilds=[guild]))
            assert await cer.pode_conversar(kit, guild) and await cer.pode_conversar(dono, guild)
            assert not await cer.pode_conversar(comum, guild)
            await b.fechar()

    asyncio.run(c())


def test_teto_de_gasto_do_dia():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "o.db"))
            await b.conectar()
            cer = Cerebro(SimpleNamespace(banco=b, guilds=[]))
            assert await cer._dentro_do_orcamento(G)  # padrão: US$ 0,30 por dia
            await cer._gastar(G, 0.31)
            assert not await cer._dentro_do_orcamento(G)
            cer2 = Cerebro(SimpleNamespace(banco=b, guilds=[]))  # reiniciou: o gasto do dia continua valendo
            assert not await cer2._dentro_do_orcamento(G)
            await b.fechar()

    asyncio.run(c())


def test_custo():
    uso = SimpleNamespace(input_tokens=1000, output_tokens=500, cache_read_input_tokens=3000, cache_creation_input_tokens=0)
    assert abs(custo_em_dolares("claude-opus-5-5", uso) - (1000 * 4 + 500 * 20 + 3000 * 0.2) / 1e6) < 1e-12
    assert custo_em_dolares("claude-haiku-5-5", uso) < custo_em_dolares("claude-opus-5-5", uso) / 30
