"""Saudade: passos de 10/20/30 dias, contagem a partir do que a Kiza viu, volta zera, opt-out e frases prontas."""
import asyncio

import config
import textos
from cogs.saudade import DIA, estagio_devido, quer_parar, ultima_atividade
from database import Banco


def test_estagios_por_dias_sem_aparecer():
    assert estagio_devido(9 * DIA, 0, 10) == 0
    assert estagio_devido(10 * DIA, 0, 10) == 1
    assert estagio_devido(20 * DIA, 1, 10) == 2
    assert estagio_devido(30 * DIA, 2, 10) == 3
    assert estagio_devido(35 * DIA, 3, 10) == 0  # despedida já enviada: nunca mais
    assert estagio_devido(25 * DIA, 1, 10) == 2
    assert estagio_devido(40 * DIA, 0, 10) == 3  # se a Kiza ficou fora do ar, manda só o passo mais alto
    assert estagio_devido(12 * DIA, 0, 5) == 2  # os dias são ajustáveis


def test_atividade_conta_discord_ou_jogo():
    assert ultima_atividade(100, None) == 100
    assert ultima_atividade(100, 500) == 500
    assert ultima_atividade(900, 500) == 900


def test_pedido_para_parar():
    assert quer_parar("Por favor, para de me mandar mensagem")
    assert quer_parar("não quero mais receber isso")
    assert quer_parar("me deixa em paz")
    assert not quer_parar("tô bem, só sem tempo, vou voltar semana que vem")


def test_frases_prontas_e_ajustes():
    assert set(textos.SAUDADE_FRASES) == {1, 2, 3}
    for passo, frases in textos.SAUDADE_FRASES.items():
        for f in frases:
            texto = f.format(nome="Ana", dias=12, servidor="Vulpus")
            assert "Ana" in texto or passo > 1
    assert "agradec" in " ".join(textos.SAUDADE_FRASES[3]).lower() or "obrigada" in " ".join(textos.SAUDADE_FRASES[3]).lower()
    assert "saudade" in config.COGS and "saudade_ligada" in config.AJUSTES and "saudade_dias" in config.AJUSTES


def test_banco_semeia_zera_e_respeita_optout(tmp_path):
    async def c():
        b = Banco(str(tmp_path / "t.db"))
        await b.conectar()
        try:
            await b.saudade_semear(1, [10, 11], 1000)
            await b.saudade_semear(1, [10], 5000)  # quem já tem linha não muda
            await b.saudade_msg(1, 11, 3000)
            await b.saudade_msg(1, 11, 2000)  # nunca volta no tempo
            linhas = {r["user_id"]: r["msg_em"] for r in await b.saudade_linhas(1)}
            assert linhas == {10: 1000, 11: 3000}
            await b.saudade_enviada(1, 10, 2, 4000)
            u = await b.saudade_usuario(1, 10)
            assert u["estagio"] == 2 and u["enviado_em"] == 4000
            await b.saudade_zerar(1, 10)
            assert (await b.saudade_usuario(1, 10))["estagio"] == 0
            await b.saudade_parar(1, 10)
            assert [r["user_id"] for r in await b.saudade_linhas(1)] == [11]  # opt-out sai da lista
            await b.saudade_parar(1, 99)  # quem nem tinha linha também pode parar
            assert (await b.saudade_usuario(1, 99))["optout"] == 1
            assert await b.saudade_ultimo_jogo(1) == {}
        finally:
            await b.fechar()

    asyncio.run(c())
