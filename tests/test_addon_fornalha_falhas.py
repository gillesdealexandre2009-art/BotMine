"""Fornalha do Nether (sistemas/fornalha_nether.js) com falhas injetadas num MUNDO FALSO (tests/js_stubs_fornalha): bloco que some com o menu aberto,
pedaço de fila corrompido, fila órfã, entrega que falha, XP, dono, interruptor, chunk descarregado. O código testado é o de verdade; só o Minecraft é
simulado: isto NÃO prova o comportamento dentro do jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "tests" / "js_stubs_fornalha"


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run(
        [node, "--import", (PASTA / "register.mjs").as_uri(), str(PASTA / "cenarios.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=str(PASTA)
    )
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_lotes_fundem_em_sequencia_com_a_velocidade_anunciada(d):
    s = d["sequencial"]
    assert s["lotes"] == 2 and s["tiradas"] == 128 and s["erros"] == []
    assert s["intervalo"] == s["esperado"]  # o 2º lote começa quando o 1º termina (64 × 5 s), não junto com ele


def test_fornalha_quebrada_com_menu_aberto_nao_prende_itens_de_ninguem(d):
    q = d["quebradaComMenu"]
    assert q["p1Minerios"] == 20  # nada saiu do jogador que tinha o menu aberto
    assert q["soltosMinerios"] == 10 and q["filaLimpa"] is True  # o lote da outra pessoa voltou ao chão
    assert q["p2Avisada"] is True and q["p1Sumiu"] is True


def test_pedaco_corrompido_e_guardado_antes_de_qualquer_gravacao(d):
    p = d["pedacoIlegivel"]
    assert p["backup3"] == "{oops isto nao e json" and p["erroIlegivel"] is True
    assert p["backup5Existe"] is True and p["erroInvalido"] is True
    assert p["lotesBons"] == 1  # o lote válido do mesmo pedaço continua carregado


def test_fila_orfa_e_devolvida_pela_conferencia(d):
    assert d["filaOrfa"] == {"ingotsNoChao": 10, "filaLimpa": True}


def test_entrega_que_falha_solta_no_ponto_da_fornalha(d):
    e = d["entregaFalha"]
    assert e["ingotsNoChao"] == 10 and e["ondeX"] == 10.5 and e["filaLimpa"] is True


def test_xp_so_para_o_dono_e_so_de_receita_com_valor(d):
    x = d["xpEDono"]
    assert x["outro"] == {"ingots": 0, "xp": 0, "filaIntacta": True}  # quem não é dono não leva nada
    assert x["dono"]["ingots"] == 10 and x["dono"]["xp"] == 7 and x["filaLimpa"] is True  # 10 × 0,7 = 7 XP


def test_interruptor_desligado_e_chunk_descarregado_nao_tiram_nada(d):
    assert d["desligada"] == {"minerios": 5, "fila": 0}
    assert d["chunkDescarregado"] == {"minerios": 5, "fila": 0}
