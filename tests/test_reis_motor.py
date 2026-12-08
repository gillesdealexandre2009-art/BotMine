"""THE THREE CROWNS: motor do banco (tempo por dimensão, coroação, desempate, roubo de metade do tempo, limite do par e skins)."""
import asyncio

from database import Banco

G = 1


def rodar(c):
    return asyncio.run(c())


def com_banco(tmp_path, corpo):
    async def c():
        banco = Banco(str(tmp_path / "t.db"))
        await banco.conectar()
        try:
            await corpo(banco)
        finally:
            await banco.fechar()

    rodar(c)


def test_primeiro_vira_rei_e_so_perde_para_quem_passa(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("overworld", "ana", "Ana"), ("nether", "beto", "Beto")], 600, 1000)
        ev = await b.rei_avaliar(G, 1000)
        assert {(e["dimensao"], e["novo"]["nome"]) for e in ev} == {("overworld", "Ana"), ("nether", "Beto")}
        assert await b.rei_avaliar(G, 1001) == []  # nada mudou: não coroa de novo (sem anúncio repetido)
        await b.rei_somar(G, [("overworld", "beto", "Beto")], 600, 1100)  # empata com a Ana (600 x 600): o rei fica
        assert await b.rei_avaliar(G, 1100) == []
        assert (await b.rei_estado(G))["overworld"]["nome"] == "Ana"
        await b.rei_somar(G, [("overworld", "beto", "Beto")], 60, 1200)  # passa
        ev = await b.rei_avaliar(G, 1200)
        assert len(ev) == 1 and ev[0]["novo"]["nome"] == "Beto" and ev[0]["antigo"]["nome"] == "Ana"
        hist = await b.rei_historico(G)
        assert len(hist) == 1 and hist[0]["nome"] == "Ana" and hist[0]["duracao_s"] == 200 and hist[0]["maximo_s"] == 600

    com_banco(tmp_path, corpo)


def test_empate_sem_rei_vence_quem_chegou_primeiro(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("end", "zed", "Zed")], 100, 1000)
        await b.rei_somar(G, [("end", "ana", "Ana")], 100, 2000)  # mesmo tempo, mas depois
        topo = await b.rei_topo(G, "end", 2)
        assert [r["nome"] for r in topo] == ["Zed", "Ana"]

    com_banco(tmp_path, corpo)


def test_roubo_leva_metade_em_qualquer_lugar_e_pode_trocar_o_trono(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("overworld", "rei", "Rei")], 1000, 1000)
        await b.rei_somar(G, [("overworld", "ana", "Ana")], 400, 1000)
        await b.rei_avaliar(G, 1000)
        r = await b.rei_roubar(G, "Ana", "Rei", 2000)
        assert r["ok"] and r["roubos"] == [{"dimensao": "overworld", "segundos": 500, "vitima": "Rei"}]
        assert r["coroacoes"] and r["coroacoes"][0]["novo"]["nome"] == "Ana"  # 900 x 500: a Ana passa o rei
        t = await b.rei_tempo_de(G, "ana")
        assert t["overworld"] == 900 and (await b.rei_tempo_de(G, "rei"))["overworld"] == 500
        assert (await b.rei_estado(G))["overworld"]["nome"] == "Ana"

    com_banco(tmp_path, corpo)


def test_roubo_so_de_rei_nao_de_si_mesmo_e_com_limite_do_par(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("nether", "rei", "Rei")], 1000, 1000)
        await b.rei_somar(G, [("nether", "ana", "Ana")], 900, 1000)
        await b.rei_avaliar(G, 1000)
        assert (await b.rei_roubar(G, "Ana", "Bia", 1500))["motivo"] == "nao_e_rei"  # Bia não é rei
        assert (await b.rei_roubar(G, "Rei", "Rei", 1500))["motivo"] == "invalido"
        r1 = await b.rei_roubar(G, "Ana", "Rei", 1500)
        assert r1["ok"]
        assert (await b.rei_roubar(G, "Ana", "Rei", 1500 + 3600))["motivo"] == "nao_e_rei"  # a Ana virou rei; o Rei já não é
        assert (await b.rei_roubar(G, "Rei", "Ana", 1500 + 3600))["motivo"] == "limite_do_par"  # a vingança do mesmo par também espera 6 h
        r2 = await b.rei_roubar(G, "Rei", "Ana", 1500 + 6 * 3600 + 1)  # passadas 6 h libera
        assert r2["ok"] and r2["roubos"][0]["vitima"] == "Ana"

    com_banco(tmp_path, corpo)


def test_rei_de_varias_dimensoes_perde_metade_em_cada(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("overworld", "rei", "Rei"), ("end", "rei", "Rei")], 800, 1000)
        await b.rei_avaliar(G, 1000)
        r = await b.rei_roubar(G, "Ana", "Rei", 2000)
        assert sorted(x["dimensao"] for x in r["roubos"]) == ["end", "overworld"] and all(x["segundos"] == 400 for x in r["roubos"])
        t = await b.rei_tempo_de(G, "ana")
        assert t["overworld"] == 400 and t["end"] == 400 and t["nether"] == 0

    com_banco(tmp_path, corpo)


def test_dimensao_invalida_e_tempo_zero_nao_contam(tmp_path):
    async def corpo(b):
        await b.rei_somar(G, [("minigame", "ana", "Ana")], 600, 1000)
        await b.rei_somar(G, [("overworld", "ana", "Ana")], 0, 1000)
        assert await b.rei_avaliar(G, 1000) == []

    com_banco(tmp_path, corpo)


def test_skin_enviada_grava_troca_e_remove(tmp_path):
    async def corpo(b):
        assert await b.rei_skin_obter(G, "Ana") is None
        await b.rei_skin_gravar(G, "Ana", b"png1", 7)
        await b.rei_skin_gravar(G, "ana", b"png2", 7)  # mesmo nick (sem caixa): troca
        assert await b.rei_skin_obter(G, "ANA") == b"png2" and await b.rei_skin_tem(G, "Ana")
        assert await b.rei_skin_remover(G, "Ana") and not await b.rei_skin_tem(G, "Ana")

    com_banco(tmp_path, corpo)
