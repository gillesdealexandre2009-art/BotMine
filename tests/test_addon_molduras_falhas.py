"""Molduras (sistemas/molduras.js + core/moldura_armazem.js) com falhas injetadas num MUNDO FALSO (tests/js_stubs_molduras): o item fica no contêiner
"minecraft:inventory" da entidade (a verdade) e é mostrado por comando na mão dela; falha de gravação, de leitura, de exibição, entidade inválida,
inventário cheio, remove() que lança, entidade sumida. O código testado é o de verdade; só o Minecraft é simulado (as regras do simulador seguem o que
foi medido no BDS 1.26.60.6: entidade custom não tem equippable no script). Isto NÃO prova como a moldura é DESENHADA no jogo."""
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


def test_colocar_guarda_no_conteiner_mostra_na_mao_e_sai_da_mao_do_jogador(d):
    c = d["colocar"]
    assert c == {"naMoldura": "Lâmina", "marca": "m1", "mao": "minecraft:diamond_sword", "maoVazia": True, "drops": 0, "registro": 1, "meiasCheias": 0}


def test_troca_por_mesmo_tipo_com_gravacao_silenciosa_nao_perde_nem_duplica(d):
    t = d["trocaSilenciosa"]
    assert t["A"]["total"] == 1 and t["B"]["total"] == 1 and t["meiasCheias"] == 0, t


@pytest.mark.parametrize("modo", ["containerLanca", "displayRecusa", "displayLanca", "leituraDiferente", "entidadeInvalida", "semContainer"])
def test_falha_no_armazem_de_moldura_nova_mantem_o_item_na_mao_e_nao_deixa_entidade(d, modo):
    f = d["falhaNova"][modo]
    assert f["espadas"] == 1 and f["maoTem"] == "C" and f["recusou"] is True, f  # o item nunca saiu da mão
    assert f["entidades"] == 0 and f["meiasCheias"] == 0 and f["registro"] == 0, f  # nenhuma entidade (nem pela metade) nem registro


@pytest.mark.parametrize("modo", ["containerLanca", "displayRecusa", "leituraDiferente"])
def test_falha_ao_trocar_nao_perde_o_item_de_antes_nem_o_novo(d, modo):
    t = d["falhaTroca"][modo]
    assert t == {"A": 1, "B": 1, "meiasCheias": 0}, t


def test_inventario_cheio_na_troca_nao_duplica_o_item_que_cai_no_chao(d):
    t = d["trocaCheio"]
    assert t["totalX"] == 1  # o graveto "X" que estava na moldura existe uma vez só (no chão aos pés), não duas
    assert t["totalComuns"] == 5 and t["drops"] == 1


def test_retirar_com_remove_que_lanca_nao_fica_com_o_item_em_dois_lugares(d):
    r = d["retirarRemoveLanca"]
    assert r["D"]["total"] == 1 and r["meiasCheias"] == 0 and r["maoDaEntidade"] is None


def test_quebrar_sem_entidade_solta_o_item_do_registro_antes_de_apagar_o_registro(d):
    q = d["quebrarSemEntidade"]
    assert q["soltou"] == 1 and q["nome"] == "E" and q["registroLimpo"] is True


def test_exibidor_solto_devolve_o_item_original_uma_vez_e_apaga_o_registro(d):
    s = d["exibidorSolto"]
    assert s["soltos"] == 1 and s["marcas"] == ["original"] and s["registroLimpo"] is True and s["entidadeViva"] == 0


def test_dados_do_item_atravessam_retirar_e_quebrar_sem_perda(d):
    f = d["fidelidade"]
    assert f["retirar"] is True and f["quebrar"] is True, f
    for pedaco in ("sharpness:5", "unbreaking:3", '"dano":123', "marca=", "Lâmina"):
        assert pedaco in f["assinatura"]  # o original tinha encantos, durabilidade, lore e propriedade dinâmica de verdade


def test_moldura_antiga_com_item_ilegivel_nao_e_removida(d):
    a = d["antigaIlegivel"]
    assert a == {"viva": True, "avisos": 1}  # sem ler o item, remover a entidade o perderia: fica como está e avisa uma vez
