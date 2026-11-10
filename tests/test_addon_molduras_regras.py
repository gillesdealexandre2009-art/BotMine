"""Regras puras das molduras (core/moldura_regras.js) rodando em Node de verdade: nunca perder o item de ninguém."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = (RAIZ / "addon/vulpus_bp/scripts/core/moldura_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const espada = {{ id: "minecraft:diamond_sword", nome: "Lâmina", lore: ["a", "b"], dano: 12.7, ench: [["sharpness", 5], ["unbreaking", 3], ["x", 0], 5, ["y", 1.5]] }};
const reg = r.montarRegistro(espada, 3);
const simples = r.montarRegistro({{ id: "minecraft:stick" }}, 0);
const grande = {{}};
for (let i = 0; i < 300; i++) grande["overworld|" + i + "|64|0"] = r.montarRegistro({{ ...espada, lore: ["x".repeat(80), "y".repeat(80), "z".repeat(80)] }}, 0);
const encolhido = r.encolherIndice(grande);
const faltas = {{}};
const f1 = r.registrarFalta(faltas, "a", false);
const f2 = r.registrarFalta(faltas, "a", false);
const zerou = r.registrarFalta(faltas, "a", true);
console.log(JSON.stringify({{
  reg, simples,
  loreCortado: r.montarRegistro({{ id: "i", lore: Array.from({{ length: 20 }}, () => "q".repeat(200)) }}, 0).lore.length,
  loreTam: r.montarRegistro({{ id: "i", lore: ["q".repeat(200)] }}, 0).lore[0].length,
  cabePequeno: r.indiceCabe({{ a: reg }}),
  grandeCabe: r.indiceCabe(grande),
  encolhidoCabe: r.indiceCabe(encolhido), mesmasChaves: Object.keys(encolhido).length === 300, perdeuId: Object.values(encolhido).some((v) => !v.id),
  muitos: r.indiceCabe(Object.fromEntries(Array.from({{ length: 401 }}, (_, i) => ["k" + i, {{ id: "a", nome: "", giro: 0 }}]))),
  aceitou: [r.colocouMesmo("minecraft:diamond_sword", "minecraft:diamond_sword"), r.colocouMesmo("minecraft:diamond_sword", undefined), r.colocouMesmo("minecraft:diamond_sword", "minecraft:stick"), r.colocouMesmo("", "")],
  contar: r.contarTipo([{{ id: "a", qtd: 2 }}, {{ id: "b", qtd: 5 }}, {{ id: "a", qtd: 1 }}, null], "a"),
  // espada colocada na moldura: 1 -> 0 na mão e 1 na moldura: sem falta
  okColocar: r.faltaNoBalanco({{ antes: 1, depois: 0, indoParaMoldura: 1, voltandoDaMoldura: 0, criativo: false }}),
  // o jogo recusou mas a mão foi gasta mesmo assim: falta 1 (é o bug da espada perdida)
  perdeu: r.faltaNoBalanco({{ antes: 1, depois: 0, indoParaMoldura: 0, voltandoDaMoldura: 0, criativo: false }}),
  troca: r.faltaNoBalanco({{ antes: 1, depois: 1, indoParaMoldura: 1, voltandoDaMoldura: 1, criativo: false }}),
  trocaPerdeu: r.faltaNoBalanco({{ antes: 1, depois: 0, indoParaMoldura: 1, voltandoDaMoldura: 1, criativo: false }}),
  tirar: r.faltaNoBalanco({{ antes: 0, depois: 1, indoParaMoldura: 0, voltandoDaMoldura: 1, criativo: false }}),
  tirarPerdeu: r.faltaNoBalanco({{ antes: 0, depois: 0, indoParaMoldura: 0, voltandoDaMoldura: 1, criativo: false }}),
  criativo: r.faltaNoBalanco({{ antes: 1, depois: 1, indoParaMoldura: 1, voltandoDaMoldura: 0, criativo: true }}),
  ganhou: r.faltaNoBalanco({{ antes: 1, depois: 5, indoParaMoldura: 0, voltandoDaMoldura: 0, criativo: false }}),
  f1, f2, refaz: [r.deveRefazer(f1), r.deveRefazer(f2)], zerou, faltasVazio: Object.keys(faltas).length,
}}));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(saida.stdout)


def test_registro_guarda_so_o_que_existe_e_limpa_os_dados():
    d = rodar()
    assert d["reg"] == {"id": "minecraft:diamond_sword", "nome": "Lâmina", "giro": 3, "lore": ["a", "b"], "dano": 12, "ench": [["sharpness", 5], ["unbreaking", 3]]}
    assert d["simples"] == {"id": "minecraft:stick", "nome": "", "giro": 0}  # sem lore/dano/encantos não ocupa espaço
    assert d["loreCortado"] == 8 and d["loreTam"] == 80


def test_indice_respeita_o_limite_sem_perder_registros():
    d = rodar()
    assert d["cabePequeno"] and not d["grandeCabe"] and d["muitos"] is False
    assert d["encolhidoCabe"] and d["mesmasChaves"] and not d["perdeuId"]  # tira detalhes, nunca o registro


def test_moldura_so_aceita_se_o_jogo_aceitou_de_fato():
    d = rodar()
    assert d["aceitou"] == [True, False, False, False]


def test_balanco_acusa_item_que_sumiu_e_nao_acusa_o_normal():
    d = rodar()
    assert d["contar"] == 3
    assert d["okColocar"] == 0 and d["troca"] == 0 and d["tirar"] == 0 and d["criativo"] == 0 and d["ganhou"] == 0
    assert d["perdeu"] == 1 and d["trocaPerdeu"] == 1 and d["tirarPerdeu"] == 1


def test_entidade_so_e_refeita_depois_de_faltar_em_conferencias_seguidas():
    d = rodar()
    assert (d["f1"], d["f2"]) == (1, 2) and d["refaz"] == [False, True]
    assert d["zerou"] == 0 and d["faltasVazio"] == 0


SCRIPT2 = rf"""
import * as r from "{ARQUIVO}";
const base = {{ id: "minecraft:diamond_sword", qtd: 1, nome: "A", lore: ["x"], dano: 3, ench: [["sharpness", 5], ["unbreaking", 3]] }};
console.log(JSON.stringify({{
  igual: r.gravouIgual(base, {{ ...base, ench: [["unbreaking", 3], ["sharpness", 5]] }}),  // ordem dos encantos não importa
  outroNome: r.gravouIgual(base, {{ ...base, nome: "B" }}),
  outraLore: r.gravouIgual(base, {{ ...base, lore: ["y"] }}),
  outroDano: r.gravouIgual(base, {{ ...base, dano: 4 }}),
  outroEnc: r.gravouIgual(base, {{ ...base, ench: [["sharpness", 4], ["unbreaking", 3]] }}),
  outraQtd: r.gravouIgual(base, {{ ...base, qtd: 2 }}),
  outroTipo: r.gravouIgual(base, {{ ...base, id: "minecraft:iron_sword" }}),
  propsIguais: r.gravouIgual({{ ...base, props: ["a=1", "b=2"] }}, {{ ...base, props: ["b=2", "a=1"] }}),
  propsPerdidas: r.gravouIgual({{ ...base, props: ["a=1"] }}, base),
  propsOutroValor: r.gravouIgual({{ ...base, props: ["a=1"] }}, {{ ...base, props: ["a=2"] }}),
  vazio: [r.gravouIgual(base, undefined), r.gravouIgual(undefined, base), r.gravouIgual(undefined, undefined)],
  semDetalhes: r.gravouIgual({{ id: "minecraft:stick", qtd: 1 }}, {{ id: "minecraft:stick", qtd: 1, nome: "", lore: [], dano: 0, ench: [] }}),
  // inventário cheio: o item devolvido caiu no chão (noChao) e não pode virar "item sumido"
  chaoNaoFalta: r.faltaNoBalanco({{ antes: 5, depois: 4, indoParaMoldura: 1, voltandoDaMoldura: 1, criativo: false, noChao: 1 }}),
  chaoFaltaSemInformar: r.faltaNoBalanco({{ antes: 5, depois: 4, indoParaMoldura: 1, voltandoDaMoldura: 1, criativo: false }}),
  chaoNaoEncobreOutraPerda: r.faltaNoBalanco({{ antes: 5, depois: 2, indoParaMoldura: 1, voltandoDaMoldura: 1, criativo: false, noChao: 1 }}),
}}));
"""


def rodar2() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT2], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(saida.stdout)


def test_leitura_de_volta_compara_tipo_nome_lore_dano_encantos_e_quantidade():
    d = rodar2()
    assert d["igual"] is True and d["semDetalhes"] is True
    assert d["propsIguais"] is True  # propriedades dinâmicas: a ordem não importa
    for chave in ("outroNome", "outraLore", "outroDano", "outroEnc", "outraQtd", "outroTipo", "propsPerdidas", "propsOutroValor"):
        assert d[chave] is False, chave  # só o tipo igual NÃO basta: uma troca por item do mesmo tipo que falhou em silêncio seria aprovada
    assert d["vazio"] == [False, False, False]


def test_item_devolvido_ao_chao_nao_conta_como_sumido():
    d = rodar2()
    assert d["chaoNaoFalta"] == 0 and d["chaoFaltaSemInformar"] == 1 and d["chaoNaoEncobreOutraPerda"] == 2
