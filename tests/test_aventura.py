"""Forgotten Depths: a masmorra do servidor é a mesma do navegador, é sempre conectada e as regras de validação de sala."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from utils import aventura as A

NUCLEO = Path(__file__).resolve().parent.parent.parent / "SiteMine" / "js" / "aventura-nucleo.js"
SEMENTES = [0, 1, 2, 7, 42, 1234, 99999, 4294967295, 3735928559, 123456789] + list(range(1000, 1060))


def test_masmorra_conectada_e_com_tudo_que_precisa():
    for sem in SEMENTES:
        m = A.gerar(sem)
        salas = m["salas"]
        assert 6 <= len(salas) <= A.MAX_SALAS, sem
        ids = {s["id"] for s in salas}
        # toda sala é alcançável a partir da inicial e as portas são de mão dupla
        visto, fila = {0}, [0]
        while fila:
            for v in salas[fila.pop()]["viz"]:
                if v not in visto:
                    visto.add(v)
                    fila.append(v)
        assert visto == ids, sem
        for s in salas:
            assert all(s["id"] in salas[v]["viz"] for v in s["viz"])
        tipos = [s["tipo"] for s in salas]
        assert tipos.count("inicio") == 1 and tipos.count("chefe") == 1 and tipos.count("tesouro") <= 1, sem
        assert salas[0]["tipo"] == "inicio" and salas[m["chefe"]]["tipo"] == "chefe"
        assert m["chefe"] != 0
        assert tipos.count("combate") >= 1, sem
        # o chefe é um dos pontos mais fundos
        assert salas[m["chefe"]]["dist"] == max(s["dist"] for s in salas if len(s["viz"]) == 1 or s["id"] == m["chefe"])
        assert A.gerar(sem) == m  # determinística


def test_valor_total_passa_do_teto_para_o_limite_diario_importar():
    totais = [sum(s["valor"] for s in A.gerar(sem)["salas"]) for sem in SEMENTES]
    assert min(totais) >= 40 and max(totais) <= 90


def test_ofertas_sao_tres_distintas_e_estaveis():
    for sem in SEMENTES[:20]:
        o = A.ofertas(sem, 3)
        assert len(set(o)) == 3 and all(x in A.RELIQUIAS for x in o)
        assert o == A.ofertas(sem, 3)


@pytest.mark.skipif(shutil.which("node") is None or not NUCLEO.exists(), reason="precisa de Node e do SiteMine ao lado")
def test_servidor_e_navegador_geram_a_mesma_masmorra():
    codigo = (
        "const N=require(process.argv[1]);const s=JSON.parse(process.argv[2]);"
        "console.log(JSON.stringify(s.map(x=>({m:N.gerar(x),o:N.ofertas(x,3)}))));"
    )
    saida = subprocess.run(["node", "-e", codigo, str(NUCLEO), json.dumps(SEMENTES)], capture_output=True, text=True, check=True, timeout=60).stdout
    js = json.loads(saida)
    for sem, linha in zip(SEMENTES, js):
        py = json.loads(json.dumps(A.gerar(sem)))
        assert linha["m"] == py, f"semente {sem}"
        assert linha["o"] == A.ofertas(sem, 3), f"ofertas da semente {sem}"


def _sala(m, tipo):
    return next(s for s in m["salas"] if s["tipo"] == tipo)


def test_validar_sala_regras():
    m = A.gerar(42)
    primeira = next(s for s in m["salas"] if 0 in s["viz"] and s["tipo"] in ("combate", "desafio", "tesouro", "recompensa"))
    lento = 10 * 60 * 1000
    assert A.validar_sala(m, [], primeira["id"], lento, None if primeira["tipo"] != "recompensa" else A.ofertas(42, primeira["id"])[0])[0] is None
    assert A.validar_sala(m, [], 99, lento, None)[0] == "sala_invalida"
    assert A.validar_sala(m, [], True, lento, None)[0] == "sala_invalida"
    assert A.validar_sala(m, [], "1", lento, None)[0] == "sala_invalida"
    assert A.validar_sala(m, [], 0, lento, None)[0] == "sala_repetida"
    assert A.validar_sala(m, [primeira["id"]], primeira["id"], lento, None)[0] == "sala_repetida"
    longe = max(m["salas"], key=lambda s: s["dist"])
    assert A.validar_sala(m, [], longe["id"], lento, None)[0] == "sala_inacessivel"  # pulou sala
    comum = next(s for s in m["salas"] if s["tipo"] == "combate" and 0 in s["viz"]) if any(s["tipo"] == "combate" and 0 in s["viz"] for s in m["salas"]) else None
    if comum:
        assert A.validar_sala(m, [], comum["id"], 500, None)[0] == "rapido_demais"
    rec = _sala(m, "recompensa")
    assert A.validar_sala(m, [v for v in rec["viz"]], rec["id"], lento, "nao_existe")[0] == "reliquia_invalida"
    assert A.validar_sala(m, [v for v in rec["viz"]], rec["id"], lento, A.ofertas(42, rec["id"])[0])[0] is None
    assert A.validar_sala(m, [v for v in rec["viz"]], rec["id"], lento, None)[0] == "reliquia_invalida"
    cb = _sala(m, "combate")
    assert A.validar_sala(m, list(cb["viz"]), cb["id"], lento, A.IDS_RELIQUIAS[0])[0] == "reliquia_invalida"  # relíquia só no altar


def test_tempo_minimo_cresce_com_inimigos_e_chefe_demora():
    m = A.gerar(7)
    assert A.tempo_minimo_ms({"tipo": "chefe", "inimigos": 1}) >= 10000
    assert A.tempo_minimo_ms({"tipo": "combate", "inimigos": 6}) > A.tempo_minimo_ms({"tipo": "combate", "inimigos": 3})
    assert all(A.tempo_minimo_ms(s) > 0 for s in m["salas"][1:])


def test_conquistas_so_pelos_numeros():
    base = {"partidas": 0, "extracoes": 0, "vitorias": 0, "inimigos_total": 0, "tesouros_total": 0, "melhor_salas": 0}
    assert A.conquistas_novas(base, set()) == []
    novas = A.conquistas_novas({**base, "partidas": 5, "extracoes": 1, "vitorias": 3, "inimigos_total": 100, "tesouros_total": 10, "melhor_salas": 8}, {"primeira_descida"})
    assert set(novas) == {"volta_segura", "vencedor", "persistente", "cacador", "tesoureiro", "mestre_da_toca", "fundo_do_poco"}
    assert set(A.NOMES_CONQUISTAS) >= set(novas)


@pytest.mark.skipif(shutil.which("node") is None or not NUCLEO.exists(), reason="precisa de Node e do SiteMine ao lado")
def test_motor_joga_partidas_inteiras_no_node():
    sim = NUCLEO.parent.parent / "tools" / "simular-aventura.cjs"
    r = subprocess.run(["node", str(sim)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
