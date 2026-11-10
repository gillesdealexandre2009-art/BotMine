"""Molduras (sistemas/molduras.js) com falhas injetadas num MUNDO FALSO (tests/js_stubs_molduras): gravação que não grava, inventário cheio, remove() que lança,
entidade sumida, exibidor solto. O código testado é o de verdade; só o Minecraft é simulado: isto NÃO prova o comportamento dentro do jogo."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "tests" / "js_stubs_molduras"


def rodar(molduras_js: "Path | None" = None) -> dict:
    """`molduras_js` (opcional) aponta para outra versão do arquivo: serve para provar que os cenários falham no código antigo."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    env = dict(os.environ)
    if molduras_js is not None:
        env["MOLDURAS_JS"] = str(molduras_js)
    saida = subprocess.run(
        [node, "--import", (PASTA / "register.mjs").as_uri(), str(PASTA / "cenarios.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=str(PASTA), env=env
    )
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


@pytest.fixture(scope="module")
def d() -> dict:
    return rodar()


def test_colocar_entra_inteiro_e_sai_da_mao(d):
    c = d["colocar"]
    assert c == {"naMoldura": "Lâmina", "maoVazia": True, "drops": 0, "registro": 1}


def test_troca_por_mesmo_tipo_com_gravacao_silenciosa_nao_perde_nem_duplica(d):
    t = d["trocaSilenciosa"]
    # A estava na moldura, B na mão: a gravação de B não aconteceu. Cada espada existe exatamente uma vez (A voltou ao jogador, B continua com ele).
    assert t["A"]["total"] == 1 and t["B"]["total"] == 1, t


def test_escrita_que_devolve_false_recusa_sem_gastar_a_mao(d):
    e = d["escritaFalse"]
    assert e["espadas"]["total"] == 1 and e["maoTem"] == "C" and e["entidades"] == 0 and e["recusou"] is True


def test_inventario_cheio_na_troca_nao_duplica_o_item_que_cai_no_chao(d):
    t = d["trocaCheio"]
    assert t["totalX"] == 1  # o graveto "X" que estava na moldura existe uma vez só (no chão aos pés), não duas
    assert t["totalComuns"] == 5 and t["drops"] == 1


def test_retirar_com_remove_que_lanca_nao_fica_com_o_item_em_dois_lugares(d):
    assert d["retirarRemoveLanca"]["D"]["total"] == 1


def test_quebrar_sem_entidade_solta_o_item_do_registro_antes_de_apagar_o_registro(d):
    q = d["quebrarSemEntidade"]
    assert q["soltou"] == 1 and q["nome"] == "E" and q["registroLimpo"] is True


def test_exibidor_solto_devolve_o_item_original_uma_vez_e_apaga_o_registro(d):
    s = d["exibidorSolto"]
    assert s["soltos"] == 1 and s["marcas"] == ["original"] and s["registroLimpo"] is True and s["entidadeViva"] == 0
