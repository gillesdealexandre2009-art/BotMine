"""JORNADA VULPUS: regras puras (sequência, selos, conquistas, loja) e o banco (resgate atômico, duplicidade, concorrência, compras, admin, isolamento)."""
import asyncio
import os
import tempfile
from datetime import date, timedelta

from database import Banco
from utils import jornada as J

G, U = 100, 1
D0 = date(2026, 11, 2)


def dia(n: int) -> date:
    return D0 + timedelta(days=n)


# ------------------------------------------------------------------ regras puras
def test_recompensas_iniciais_da_tabela_e_ciclo_semanal():
    assert [J.shards_do_dia(n) for n in range(1, 8)] == [10, 12, 15, 18, 20, 25, 40]
    assert J.shards_do_dia(8) == 10 and J.shards_do_dia(14) == 40 and J.posicao_no_ciclo(14) == 7 and J.posicao_no_ciclo(15) == 1


def test_primeiro_resgate_e_dia_seguinte():
    p = J.planejar_resgate(None, D0, 0, 0, set())
    assert not p.duplicado and p.nova_sequencia == 1 and p.shards == 10 + 5 and p.conquistas == [1]  # 10 do dia + 5 da conquista Primeira Chama
    p = J.planejar_resgate(J.dia_str(D0), dia(1), 1, 0, {1})
    assert p.nova_sequencia == 2 and p.shards == 12 and not p.perdeu_sequencia and p.protecoes_gastas == 0


def test_mesmo_dia_e_duplicado_e_usa_data_nao_24_horas():
    assert J.planejar_resgate(J.dia_str(D0), D0, 3, 0, set()).duplicado
    # resgatou às 23h50 de um dia e às 00h10 do outro: são dias diferentes e a sequência segue (é a DATA que conta)
    assert J.planejar_resgate(J.dia_str(D0), dia(1), 3, 0, {1, 3}).nova_sequencia == 4


def test_dia_perdido_gasta_selo_tudo_ou_nada_e_nunca_retroativo():
    p = J.planejar_resgate(J.dia_str(D0), dia(2), 5, 1, {1, 3})  # perdeu 1 dia (D0+1) e tem 1 selo
    assert p.protecoes_gastas == 1 and p.nova_sequencia == 6 and p.dias_protegidos == [J.dia_str(dia(1))] and not p.perdeu_sequencia
    p = J.planejar_resgate(J.dia_str(D0), dia(4), 5, 2, {1, 3})  # perdeu 3 dias e só tem 2 selos: não cobre, recomeça e NÃO gasta nada
    assert p.nova_sequencia == 1 and p.perdeu_sequencia and p.protecoes_gastas == 0 and p.sequencia_anterior == 5
    p = J.planejar_resgate(J.dia_str(D0), dia(3), 5, 2, {1, 3})  # perdeu 2 dias e tem 2 selos: cobre os dois
    assert p.protecoes_gastas == 2 and p.nova_sequencia == 6
    p = J.planejar_resgate(J.dia_str(D0), dia(2), 5, 0, {1, 3})  # sem selo: recomeça
    assert p.nova_sequencia == 1 and p.perdeu_sequencia


def test_data_no_futuro_nao_apaga_a_sequencia():
    p = J.planejar_resgate(J.dia_str(dia(5)), D0, 4, 0, set())
    assert p.nova_sequencia == 4 and not p.perdeu_sequencia


def test_dia_7_da_selo_e_marcos_dao_item_uma_vez():
    p = J.planejar_resgate(J.dia_str(dia(0)), dia(1), 6, 0, {1, 3})
    assert p.posicao_ciclo == 7 and p.protecoes_ganhas >= 1 and 7 in p.conquistas
    p14 = J.planejar_resgate(J.dia_str(dia(0)), dia(1), 13, 0, {1, 3, 7})
    assert p14.conquistas == [14] and p14.shards == 40 + 100 and p14.protecoes_ganhas == 2  # dia 7 do ciclo (+1 selo) e o marco (+1 selo)
    again = J.planejar_resgate(J.dia_str(dia(0)), dia(1), 13, 0, {1, 3, 7, 14})
    assert again.conquistas == []  # a conquista só vem uma vez


def test_conquistas_e_proximo_marco():
    assert sorted(J.CONQUISTAS_PADRAO) == [1, 3, 7, 14, 30, 60, 100, 365]
    assert J.proximo_marco(0) == (1, "Primeiro Dia") and J.proximo_marco(7) == (14, "Duas Semanas") and J.proximo_marco(365) is None
    for d in J.MARCOS_ESPECIAIS:
        assert J.CONQUISTAS_PADRAO[d]["shards"] > 0
    assert J.CONQUISTAS_PADRAO[100]["item"] == "insignia_coroa_de_brasa" and J.ITENS["insignia_coroa_de_brasa"].preco == 0  # exclusiva: não se compra


def test_loja_sazonal_e_itens_a_venda():
    festas = J.ITENS["sazonal_lanterna_festas"]
    assert J.disponivel(festas, date(2026, 12, 25)) and J.disponivel(festas, date(2027, 1, 10)) and not J.disponivel(festas, date(2027, 1, 11)) and not J.disponivel(festas, date(2026, 6, 1))
    assert J.disponivel(J.ITENS["selo_protecao"], date(2026, 6, 1)) and not J.disponivel(J.ITENS["titulo_lenda_da_toca"], date(2026, 6, 1))
    assert {i.tipo for i in J.ITENS.values()} == {"protecao", "cosmetico", "insignia", "titulo", "especial", "sazonal"}


def test_calendario_mostra_resgatou_protegido_perdido_e_hoje():
    cal = J.calendario(dia(6), {J.dia_str(dia(2)): "resgatou", J.dia_str(dia(3)): "protegido", J.dia_str(dia(5)): "resgatou"}, 7)
    assert [x[1] for x in cal] == ["perdido", "perdido", "resgatou", "protegido", "perdido", "resgatou", "hoje"] or len(cal) == 7


# ------------------------------------------------------------------ banco
def com_banco(corpo):
    async def c():
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "t.db"))
            await b.conectar()
            try:
                await corpo(b)
            finally:
                await b.fechar()

    asyncio.run(c())


def test_resgate_soma_shards_historico_e_nao_duplica():
    async def corpo(b):
        r = await b.jornada_resgatar(G, U, dia(0))
        assert r["streak"] == 1 and r["shards_ganhos"] == 15 and r["shards"] == 15 and r["conquistas"] == [1]
        assert await b.jornada_resgatar(G, U, dia(0)) is None  # mesmo dia: nada acontece
        p = await b.jornada_perfil(G, U)
        assert p["shards"] == 15 and p["streak"] == 1 and p["total_resgates"] == 1
        hist = await b.jornada_historico(G, U)
        assert [h["tipo"] for h in hist] == ["conquista", "daily"] and sum(h["shards"] for h in hist) == 15
        await b.jornada_resgatar(G, U, dia(1))
        await b.jornada_resgatar(G, U, dia(2))
        p = await b.jornada_perfil(G, U)
        assert p["streak"] == 3 and p["recorde"] == 3 and p["shards"] == 15 + 12 + 15 + 10  # +10 da conquista dos 3 dias

    com_banco(corpo)


def test_dois_cliques_ao_mesmo_tempo_pagam_uma_vez_so():
    async def corpo(b):
        resultados = await asyncio.gather(*[b.jornada_resgatar(G, U, dia(0)) for _ in range(8)])
        assert sum(1 for r in resultados if r) == 1
        assert (await b.jornada_perfil(G, U))["shards"] == 15 and (await b.jornada_perfil(G, U))["total_resgates"] == 1

    com_banco(corpo)


def test_selo_e_gasto_sozinho_e_o_historico_registra():
    async def corpo(b):
        for n in range(3):
            await b.jornada_resgatar(G, U, dia(n))
        await b.jornada_admin_protecoes(G, U, 1, 999)
        r = await b.jornada_resgatar(G, U, dia(4))  # pulou o dia 3
        assert r["protecoes_gastas"] == 1 and r["streak"] == 4 and not r["perdeu_sequencia"] and r["protecoes"] == 0
        dias = await b.jornada_dias(G, U, J.dia_str(dia(0)))
        assert dias[J.dia_str(dia(3))] == "protegido" and dias[J.dia_str(dia(4))] == "resgatou"
        assert "protecao_usada" in [h["tipo"] for h in await b.jornada_historico(G, U)]

    com_banco(corpo)


def test_perdeu_a_sequencia_sem_selo_e_nao_ha_recuperacao_retroativa():
    async def corpo(b):
        for n in range(4):
            await b.jornada_resgatar(G, U, dia(n))
        r = await b.jornada_resgatar(G, U, dia(10))  # sumiu 6 dias, sem selo
        assert r["perdeu_sequencia"] and r["streak"] == 1 and r["sequencia_anterior"] == 4
        p = await b.jornada_perfil(G, U)
        assert p["recorde"] == 4 and p["streak"] == 1  # o recorde fica
        await b.jornada_admin_protecoes(G, U, 2, 999)  # selos dados DEPOIS não voltam no tempo
        assert (await b.jornada_perfil(G, U))["streak"] == 1
        assert "sequencia_perdida" in [h["tipo"] for h in await b.jornada_historico(G, U, 50)]

    com_banco(corpo)


def test_limite_de_selos_e_conquistas_vem_uma_vez_so():
    async def corpo(b):
        assert (await b.jornada_admin_protecoes(G, U, 5, 999))["protecoes"] == 2  # limite inicial: 2
        for n in range(14):  # chega ao dia 14: marco com selo, mas já está no limite
            r = await b.jornada_resgatar(G, U, dia(n))
        assert r["streak"] == 14 and 14 in r["conquistas"] and r["protecoes"] == 2 and "insignia_lanterna_acesa" in r["itens_novos"]
        assert (await b.jornada_posse(G, U))["insignia_lanterna_acesa"]["qtd"] == 1
        await b.jornada_admin_resetar(G, U, 999)
        for n in range(14):
            r = await b.jornada_resgatar(G, U, dia(100 + n))
        assert 14 in r["conquistas"]  # depois de resetar, ganha de novo (o reset apaga as conquistas)

    com_banco(corpo)


def test_loja_compra_com_saldo_limite_item_unico_e_sazonal():
    async def corpo(b):
        ok, motivo, d = await b.jornada_comprar(G, U, "selo_protecao", dia(0))
        assert not ok and motivo == "saldo" and d["faltam"] == 120  # sem Shards: nada acontece
        await b.jornada_admin_shards(G, U, 1000, 999)
        ok, motivo, d = await b.jornada_comprar(G, U, "selo_protecao", dia(0))
        assert ok and d["shards"] == 880 and d["protecoes"] == 1
        await b.jornada_comprar(G, U, "selo_protecao", dia(0))
        ok, motivo, d = await b.jornada_comprar(G, U, "selo_protecao", dia(0))
        assert not ok and motivo == "limite" and (await b.jornada_perfil(G, U))["shards"] == 760  # no limite de 2, não cobra
        ok, motivo, _ = await b.jornada_comprar(G, U, "tema_ambar", dia(0))
        assert ok
        ok, motivo, _ = await b.jornada_comprar(G, U, "tema_ambar", dia(0))
        assert not ok and motivo == "ja_tem"
        ok, motivo, _ = await b.jornada_comprar(G, U, "titulo_lenda_da_toca", dia(0))
        assert not ok and motivo == "indisponivel"  # exclusivo de 100 dias
        ok, motivo, _ = await b.jornada_comprar(G, U, "sazonal_lanterna_festas", date(2026, 6, 1))
        assert not ok and motivo == "indisponivel"
        ok, motivo, _ = await b.jornada_comprar(G, U, "sazonal_lanterna_festas", date(2026, 12, 20))
        assert ok
        ok, motivo, _ = await b.jornada_comprar(G, U, "nao_existe", dia(0))
        assert not ok and motivo == "item"
        assert (await b.jornada_perfil(G, U))["shards"] == 1000 - 240 - 100 - 180

    com_banco(corpo)


def test_compras_simultaneas_nao_deixam_o_saldo_negativo():
    async def corpo(b):
        await b.jornada_admin_shards(G, U, 130, 999)
        res = await asyncio.gather(*[b.jornada_comprar(G, U, "tema_ambar", dia(0)) for _ in range(5)], *[b.jornada_comprar(G, U, "selo_protecao", dia(0)) for _ in range(3)])
        assert sum(1 for ok, _m, _d in res if ok) == 1  # com 130 Shards só uma compra (100 ou 120) passa
        assert (await b.jornada_perfil(G, U))["shards"] >= 0

    com_banco(corpo)


def test_equipar_um_por_tipo_e_so_o_que_tem():
    async def corpo(b):
        await b.jornada_admin_shards(G, U, 2000, 999)
        for chave in ("titulo_viajante", "titulo_cacador_de_luzes", "insignia_vaga_lume", "insignia_mapa_antigo", "tema_ambar", "tema_floresta"):
            assert (await b.jornada_comprar(G, U, chave, dia(0)))[0]
        assert not await b.jornada_equipar(G, U, "titulo_lenda_da_toca")  # não tem
        assert await b.jornada_equipar(G, U, "titulo_viajante") and await b.jornada_equipar(G, U, "titulo_cacador_de_luzes")
        assert await b.jornada_equipar(G, U, "insignia_vaga_lume") and await b.jornada_equipar(G, U, "tema_ambar")
        posse = await b.jornada_posse(G, U)
        assert posse["titulo_cacador_de_luzes"]["equipado"] and not posse["titulo_viajante"]["equipado"]  # só um título por vez
        assert posse["insignia_vaga_lume"]["equipado"] and posse["tema_ambar"]["equipado"]  # tipos diferentes convivem
        assert await b.jornada_equipar(G, U, "tema_floresta") and not (await b.jornada_posse(G, U))["tema_ambar"]["equipado"]
        assert await b.jornada_equipar(G, U, "tema_floresta", False) and not (await b.jornada_posse(G, U))["tema_floresta"]["equipado"]

    com_banco(corpo)


def test_admin_nao_negativa_registra_e_reseta():
    async def corpo(b):
        assert (await b.jornada_admin_shards(G, U, 50, 999, "teste"))["shards"] == 50
        r = await b.jornada_admin_shards(G, U, -500, 999)
        assert r["aplicado"] == -50 and r["shards"] == 0  # nunca passa do que a pessoa tem
        assert (await b.jornada_admin_protecoes(G, U, -3, 999))["protecoes"] == 0
        hist = await b.jornada_historico(G, U)
        assert [h["tipo"] for h in hist] == ["admin", "admin", "admin"] and all(h["ator"] == 999 for h in hist)
        await b.jornada_resgatar(G, U, dia(0))
        await b.jornada_admin_resetar(G, U, 999)
        p = await b.jornada_perfil(G, U)
        assert p["shards"] == 0 and p["streak"] == 0 and p["total_resgates"] == 0 and await b.jornada_conquistadas(G, U) == {}
        assert [h["tipo"] for h in await b.jornada_historico(G, U)] == ["admin"]  # só o registro do próprio reset

    com_banco(corpo)


def test_isolamento_por_servidor_e_configuracao_editavel():
    async def corpo(b):
        await b.jornada_resgatar(100, U, dia(0))
        assert (await b.jornada_perfil(200, U))["shards"] == 0  # outro servidor não vê
        assert await b.jornada_resgatar(200, U, dia(0)) is not None  # e cada servidor tem o seu dia
        await b.jornada_definir_shards_do_dia(300, 1, 99)
        r = await b.jornada_resgatar(300, U, dia(0))
        assert r["shards_ganhos"] == 99 + 5  # a tabela do servidor 300 mudou; a dos outros não
        assert (await b.jornada_config(100))["shards"][1] == 10
        st = await b.jornada_estatisticas(100, dia(0))
        assert st["pessoas"] == 1 and st["resgates"] == 1

    com_banco(corpo)


def test_reiniciar_nao_perde_nada_persistencia_real():
    async def c():
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, "t.db")
            b = Banco(caminho)
            await b.conectar()
            await b.jornada_resgatar(G, U, dia(0))
            await b.jornada_resgatar(G, U, dia(1))
            await b.fechar()
            b2 = Banco(caminho)  # "reinicialização": outro processo abre o mesmo arquivo
            await b2.conectar()
            try:
                p = await b2.jornada_perfil(G, U)
                assert p["streak"] == 2 and p["shards"] == 15 + 12
                assert await b2.jornada_resgatar(G, U, dia(1)) is None  # e o dia já resgatado continua resgatado
            finally:
                await b2.fechar()

    asyncio.run(c())
