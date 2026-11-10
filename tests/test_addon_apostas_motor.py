"""Motor das apostas em duelos (sistemas/apostas.js) rodando em Node com um MUNDO FALSO (tests/js_stubs_apostas): Caudas, item (armazém) e pet,
travar, pagar, devolver, entrega adiada, queda do servidor e limites. O código testado é o de verdade; só o Minecraft é simulado,
então isto NÃO prova que funciona dentro do jogo (veja os comentários de apostas.js sobre o que a API não garante)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "tests" / "js_stubs_apostas"
SCRIPTS = RAIZ / "addon" / "vulpus_bp" / "scripts"


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run(
        [node, "--import", (PASTA / "register.mjs").as_uri(), str(PASTA / "cenarios.mjs")], capture_output=True, text=True, encoding="utf-8", timeout=120, cwd=str(PASTA)
    )
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_caudas_travam_pagam_e_gravam_na_hora(d):
    c = d["caudasVence"]
    assert c["id"] == "string" and c["saldoTravado"] == [400, 200]
    assert c["persistidoTravado"] == [400, 200]  # o saldo novo foi para o "disco" antes do duelo (descarregarJogadores)
    assert c["estadoTravada"] == "travada" and len(c["indiceTravada"]) == 1 and c["dueloGravado"] == 7
    assert c["saldoPago"] == [600, 200]  # o vencedor leva o pote inteiro: 200
    assert c["registroApagado"] is True and c["hist"] == [["paga", "a"]]
    assert c["idempotente"] == [600, 200]  # decidir de novo (outro vencedor, empate) não muda nada
    assert c["msgGanhou"] is True and c["log"] == ["aposta travada", "aposta paga"]


def test_taxa_so_sai_do_que_o_perdedor_paga_e_as_caudas_conservam(d):
    t = d["taxa"]
    assert t["saldos"] == [400, 580] and t["somaFinal"] == 980  # 10% de 200 = 20 somem; nada é criado


def test_empate_cancelamento_erro_e_preparo_devolvem_tudo(d):
    for nome in ("empate", "cancelado", "preparo", "erro"):
        r = d["reembolsos"][nome]
        assert r["saldos"] == [500, 300] and r["hist"] == [["devolvida", ""]] and r["aberta"] == 0, nome
    assert d["reembolsos"]["cancelarAposta"] == [500, 300, 0]


def test_nada_e_tirado_quando_a_aposta_nao_chega_a_travar(d):
    a = d["antesDeTravar"]
    assert a["semSaldo"]["id"] is None and a["semSaldo"]["saldos"] == [500, 50] and a["semSaldo"]["indice"] == [] and a["semSaldo"]["msg"]
    assert a["semArena"] == {"id": None, "saldos": [500, 500], "indice": []}
    assert a["limites"] == {"abaixo": None, "acima": None, "saldos": [50000, 50000]}
    assert a["semGravar"] == {"id": None, "saldos": [500, 500]}  # se nem a intenção grava, nada sai de ninguém


def test_item_vai_para_o_armazem_e_so_chega_com_o_vencedor_livre_e_com_espaco(d):
    i = d["item"]
    assert i["proposta"][0] == "item" and "sharpness 5" in i["proposta"][1]
    assert i["opcoesDoAlvo"] == 1  # item da Vulpus e item travado nunca aparecem
    assert i["inventariosTravados"][0] == [] and "minecraft:stickx1" in i["inventariosTravados"][1]
    assert i["estruturas"] == 2 and i["pernas"] == ["retida", "retida", "travada"]
    assert i["depoisDeDecidir"]["estado"] == "decidida" and i["depoisDeDecidir"]["estruturas"] == 2  # vencedor ocupado: nada entregue
    assert i["aindaOcupada"] == {"estruturas": 2, "aberta": 1}
    assert i["cheio"]["estruturas"] == 2 and i["cheio"]["aberta"] == 1 and i["cheio"]["aviso"] is True  # sem espaço: espera e avisa
    e = i["entregue"]
    assert e["estruturas"] == 0 and e["aberta"] == 0 and e["hist"] == [["paga", "b"]]
    assert e["temEspada"] and e["temCajado"] and e["anaItens"] == []  # o encantamento chegou inteiro


def test_item_falhas_antes_da_luta_devolvem_o_que_ja_saiu(d):
    i = d["item"]
    f = i["falhaNoSegundo"]
    assert f["id"] is None and f["anaVolta"] == ["minecraft:diamond_swordx1"] and f["biaTem"] == ["minecraft:stickx1"] and f["estruturas"] == 0 and f["aberta"] == 0
    assert i["itemMudou"] == {"id": None, "estruturas": 0, "anaTem": ["minecraft:diamond_swordx1"]}
    assert i["empateItens"] == {"ana": ["minecraft:diamond_swordx1"], "bia": ["minecraft:stickx1"], "estruturas": 0, "hist": ["devolvida"]}
    assert i["recusou"] == {"id": None, "ana": ["minecraft:diamond_swordx1"], "bia": ["minecraft:stickx1"], "estruturas": 0}
    assert i["soProibidos"] == {"prop": None, "aviso": True}


def test_pet_vai_inteiro_para_o_vencedor_e_volta_no_empate(d):
    p = d["pet"]
    assert p["opcoesDoDesafiante"] == 1 and p["travado"]["opcoesDoAlvo"] == 1  # equipado, vitrine e "o outro já tem" ficam de fora
    assert p["travado"]["ana"] == ["coruja", "gato"] and p["travado"]["bia"] == ["gato"]  # saíram das coleções
    assert p["venceuB"]["ana"] == ["coruja", "gato"] and p["venceuB"]["bia"] == ["gato:1/5", "raposa:2/3", "rato:1/0"]  # nível e fragmentos vão juntos
    assert p["venceuB"]["hist"] == [["paga", "b"]]
    assert p["empate"]["ana"] == ["coruja:1/0", "gato:1/0", "raposa:2/3"] and p["empate"]["bia"] == ["gato:1/5", "rato:1/0"]
    assert p["semPets"] == {"prop": None, "aviso": True}


def test_queda_do_servidor_devolve_ou_continua_sem_duplicar(d):
    q = d["queda"]
    assert q["travada"]["saldos"] == [500, 300] and q["travada"]["aberta"] == 0 and q["travada"]["hist"] == ["devolvida"] and q["travada"]["log"]
    assert q["decididaContinua"]["estruturas"] == 0 and q["decididaContinua"]["biaTemEspada"] and q["decididaContinua"]["hist"] == [["paga", "b"]]
    amb = q["caudasAmbigua"]  # Caudas não deixam rastro: não se devolve nem se paga no escuro
    assert amb["pernas"] == ["ambigua", "anulada"] and amb["saldos"] == [400, 300] and amb["aberta"] == ["q1"] and amb["log"]
    assert q["itemRetirando"] == {"anaTem": ["minecraft:diamond_swordx1"], "estruturas": 0, "aberta": 0, "hist": ["devolvida"]}
    assert q["itemNaoSaiu"]["anaTem"] == ["minecraft:diamond_swordx1"] and q["itemNaoSaiu"]["aberta"] == 0  # a estrutura não existe: nada a devolver (e nada duplicado)
    assert q["petRetirando"] == {"ana": ["raposa:2/3"], "bia": ["gato"], "aberta": 0, "hist": ["devolvida"]}


def test_limites_elegibilidade_e_chaves_da_staff(d):
    li = d["limites"]
    assert li["nivelBaixo"] == {"id": None, "saldo": 500, "aviso": True}
    assert li["contaNova"] == {"id": None, "aviso": True} and li["criativo"] == {"id": None}
    assert li["paresPorHora"] == {"feitas": 3, "quartaBarrada": True, "aviso": True}
    assert li["opcoes"] == ["nenhuma", "caudas", "item", "pet"] and li["semArmazem"] == ["nenhuma", "caudas"]
    assert li["itensDesligados"] == ["nenhuma", "caudas"] and li["tudoDesligado"] == ["nenhuma"]
    assert li["propostaDesligada"] is None and li["aceitarDesligada"] is None
    assert li["montarCaudas"] == ["caudas", 200, "200 Caudas"] and li["montarCaudasAlto"] is None and li["montarCancelou"] is None
    assert li["semAposta"] is None and li["emTransacaoDepois"] is False


def test_chaves_de_configuracao_estao_declaradas_nos_tres_lugares():
    chaves = re.findall(r"^\s*(duelosAposta\w+|duelosApostasLigado):", (SCRIPTS / "config.js").read_text(encoding="utf-8"), re.M)
    assert len(chaves) == 15
    padrao = (SCRIPTS / "config.js").read_text(encoding="utf-8")
    # as apostas NASCEM DESLIGADAS (dinheiro e itens de verdade só depois de testar no jogo)
    assert re.search(r"^\s*duelosApostasLigado:\s*false,", padrao, re.M) and re.search(r"^\s*duelosApostaItensLigado:\s*false,", padrao, re.M)
    assert re.search(r"^\s*duelosApostaStaffPode:\s*false,", padrao, re.M) and re.search(r"^\s*duelosApostaGraceSeg:\s*60,", padrao, re.M)
    rotulos = (SCRIPTS / "textos" / "staff.js").read_text(encoding="utf-8")
    staff = (SCRIPTS / "sistemas" / "staff.js").read_text(encoding="utf-8")
    grupo = re.search(r'id: "apostas".*?chaves: \[(.*?)\]', staff, re.S)
    assert grupo is not None
    for k in chaves:
        assert re.search(rf"^\s*{k}:\s*\"", rotulos, re.M), f"{k} sem rótulo em textos/staff.js"
        assert f'"{k}"' in grupo.group(1), f"{k} fora do grupo de configuração"
    # os numéricos têm faixa
    for k in [c for c in chaves if c not in ("duelosApostasLigado", "duelosApostaItensLigado", "duelosApostaStaffPode")]:
        assert re.search(rf"^\s*{k}:\s*\[", staff, re.M), f"{k} sem faixa em sistemas/staff.js"


def test_duelo_so_aposta_no_desafio_direto():
    fonte = (SCRIPTS / "sistemas" / "duelos.js").read_text(encoding="utf-8")
    # a aposta só entra pelo desafio (comecarComAposta -> modo "desafio"); a fila rankeada/casual nunca passa por ela
    assert 'modo: "desafio", kit: dsf.kit, vaga, aposta: id' in fonte
    assert fonte.count("aposta:") >= 1 and "entrarNaFila" in fonte
    trecho_fila = fonte[fonte.index("export function entrarNaFila") : fonte.index("export function sairDaFilaOuDesistir")]
    assert "aposta" not in trecho_fila.lower()
    trecho_pareamento = fonte[fonte.index("function pareamento()") : fonte.index("function vagaLivre")]
    assert "aposta" not in trecho_pareamento.lower()
