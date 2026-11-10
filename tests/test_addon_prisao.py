"""Regras puras da prisão e das sentenças de itens (pena, redução por trabalho, local, bloqueios, confisco), rodando o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/core/prisao_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const T0 = 1_000_000_000_000;
const pena = r.novaPena(T0, 600); // 10 min
const red = r.reduzirPorTrabalho(pena, 10, 50, T0);
// bate no teto: 50% de 600 s = 300 s
let p = pena, soma = 0;
for (let i = 0; i < 100; i++) {{ const x = r.reduzirPorTrabalho(p, 10, 50, T0); p = x.pena; soma += x.tirado; }}
const curta = r.novaPena(T0, 60);
let c = curta, somaC = 0;
for (let i = 0; i < 100; i++) {{ const x = r.reduzirPorTrabalho(c, 30, 100, T0); c = x.pena; somaC += x.tirado; }}
const pilhas = [
  {{ slot: "i:0", id: "minecraft:diamond", qtd: 64 }},
  {{ slot: "i:1", id: "minecraft:diamond", qtd: 30 }},
  {{ slot: "i:2", id: "minecraft:dirt", qtd: 10 }},
  {{ slot: "e:Chest", id: "minecraft:diamond_chestplate", qtd: 1 }},
];
const plano = r.planejarRemocao(pilhas, [{{ id: "minecraft:diamond", qtd: 70 }}, {{ id: "minecraft:gold_ingot", qtd: 5 }}]);
const planoTudo = r.planejarRemocao(pilhas, [{{ id: "minecraft:diamond", qtd: 500 }}]);
const local = r.lerLocalPrisao({{ d: "minecraft:overworld", x: 100, y: 64, z: 100, r: 10 }});
const res = r.montarResultado(7, "aplicada", "ok", Array.from({{ length: 2000 }}, (_, i) => ({{ id: "minecraft:item_" + i, qtd: 1 }})), 2000);
console.log(JSON.stringify({{
  dur: [r.validarDuracao(59), r.validarDuracao(60), r.validarDuracao(365 * 86400), r.validarDuracao(365 * 86400 + 1), r.validarDuracao("60"), r.validarDuracao(NaN), r.validarDuracao(90.7)],
  pena: pena,
  restante: [r.restanteS(pena, T0), r.restanteS(pena, T0 + 599_001), r.restanteS(pena, T0 + 700_000)],
  cumpriu: [r.cumpriu(pena, T0 + 599_999), r.cumpriu(pena, T0 + 600_000)],
  uma: [red.tirado, red.pena.reduzido, r.restanteS(red.pena, T0)],
  teto: [soma, p.reduzido, r.restanteS(p, T0)],
  naoTermina: [somaC, r.restanteS(c, T0)],
  semReducao: [r.reduzirPorTrabalho(pena, 0, 50, T0).tirado, r.reduzirPorTrabalho(pena, 10, 0, T0).tirado, r.reduzirPorTrabalho(pena, -5, 50, T0).tirado, r.reduzirPorTrabalho(pena, 10, NaN, T0).tirado],
  lerPena: [r.lerPena(null), r.lerPena({{ fim: "x", total: 1, reduzido: 0 }}), r.lerPena({{ fim: 5, total: 1, reduzido: 0 }}), r.lerPena({{ fim: 5, total: -1, reduzido: 0 }})],
  local: local,
  localRuim: [r.lerLocalPrisao({{}}), r.lerLocalPrisao({{ d: "", x: 1, y: 1, z: 1, r: 5 }}), r.lerLocalPrisao({{ d: "a", x: 1, y: 1, z: 1, r: 9999 }}).r, r.lerLocalPrisao({{ d: "a", x: 1, y: 1, z: 1, r: 0 }}).r],
  dentro: [
    r.dentroDaPrisao(local, {{ d: "minecraft:overworld", x: 105, y: 64, z: 100 }}),
    r.dentroDaPrisao(local, {{ d: "minecraft:overworld", x: 111, y: 64, z: 100 }}),
    r.dentroDaPrisao(local, {{ d: "minecraft:nether", x: 100, y: 64, z: 100 }}),
    r.dentroDaPrisao(local, {{ d: "minecraft:overworld", x: 100, y: 90, z: 100 }}),
    r.dentroDaPrisao(local, {{ d: "minecraft:overworld", x: 100, y: 55, z: 100 }}),
    r.dentroDaPrisao(local, {{ d: "minecraft:overworld", x: 100, y: 50, z: 100 }}),
  ],
  cmd: [r.comandoBloqueado("rtp", true, false), r.comandoBloqueado("rtp", true, true), r.comandoBloqueado("rtp", false, false), r.comandoBloqueado("menu", true, false), r.comandoBloqueado("tpa", true, false), r.comandoBloqueado("spawn", true, false), r.comandoBloqueado("voltar", true, false)],
  pedido: r.validarPedidoItens([
    {{ id: "Minecraft:Diamond", qtd: 10 }}, {{ id: "minecraft:diamond", qtd: 5 }}, {{ id: "sem_namespace", qtd: 1 }}, {{ id: "minecraft:dirt", qtd: 0 }},
    {{ id: "minecraft:dirt", qtd: -3 }}, {{ id: "minecraft:stick", qtd: 99999 }}, null, "x", {{ id: 5, qtd: 1 }},
  ]),
  pedidoNaoLista: r.validarPedidoItens("diamond"),
  plano: plano,
  planoTudo: planoTudo,
  somar: r.somarPorId([{{ id: "a:x", qtd: 2 }}, {{ id: "a:y", qtd: 9 }}, {{ id: "a:x", qtd: 3 }}, {{ id: "a:z", qtd: 0 }}]),
  resultado: [res.resultado.itens.length < 2000, JSON.stringify(res).length <= 2000, res.id, res.estado],
  limpeza: r.textoLimpezaCompleta([{{ id: "a:x", qtd: 5 }}]),
  fmt: [r.formatarRestante(45), r.formatarRestante(190), r.formatarRestante(9000), r.formatarRestante(90000), r.formatarRestante(-5)],
  lembrar: (() => {{ let l = []; for (let i = 1; i <= 7; i++) l = r.lembrar(l, {{ id: i % 4 }}, 3); return l.map((x) => x.id); }})(),
}}));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(saida.stdout)


def test_pena_e_duracao() -> None:
    d = rodar()
    assert d["dur"] == [None, 60, 365 * 86400, None, None, None, 90]
    assert d["pena"] == {"fim": 1_000_000_600_000, "total": 600, "reduzido": 0}
    assert d["restante"] == [600, 1, 0]
    assert d["cumpriu"] == [False, True]


def test_reducao_por_trabalho_tem_teto_e_nunca_termina_sozinha() -> None:
    d = rodar()
    assert d["uma"] == [10, 10, 590]
    assert d["teto"] == [300, 300, 300]  # 50% de 600 s
    assert d["naoTermina"] == [59, 1]  # pena de 60 s, 100% e 30 s por bloco: sobra 1 s
    assert d["semReducao"] == [0, 0, 0, 0]
    assert d["lerPena"] == [None, None, {"fim": 5, "total": 1, "reduzido": 0}, None]


def test_local_e_confinamento() -> None:
    d = rodar()
    assert d["local"] == {"d": "minecraft:overworld", "x": 100, "y": 64, "z": 100, "r": 10}
    assert d["localRuim"] == [None, None, 200, 2]
    assert d["dentro"] == [True, False, False, False, True, False]  # fora do raio, outra dimensão, 26 acima, 9 abaixo (ainda dentro), 14 abaixo
    # quem está preso não usa tpa/rtp/spawn/voltar; staff (imune) e livres passam; menu não é barrado
    assert d["cmd"] == [True, False, False, False, True, True, True]


def test_confisco_e_resultado() -> None:
    d = rodar()
    assert d["pedido"] == [{"id": "minecraft:diamond", "qtd": 15}, {"id": "minecraft:stick", "qtd": 2304}]
    assert d["pedidoNaoLista"] == []
    assert d["plano"]["remocoes"] == [
        {"slot": "i:0", "id": "minecraft:diamond", "tirar": 64, "restante": 0},
        {"slot": "i:1", "id": "minecraft:diamond", "tirar": 6, "restante": 24},
    ]
    assert d["plano"]["totais"] == [{"id": "minecraft:diamond", "qtd": 70}]  # ouro não existe: não entra nos totais
    assert d["planoTudo"]["totais"] == [{"id": "minecraft:diamond", "qtd": 94}]  # pediu 500, só há 94
    assert d["somar"] == [{"id": "a:y", "qtd": 9}, {"id": "a:x", "qtd": 5}]
    assert d["resultado"] == [True, True, 7, "aplicada"]
    assert "baú do End" in d["limpeza"] and "NÃO" in d["limpeza"]
    assert d["fmt"] == ["45s", "3min 10s", "2h 30min", "1d 1h", "0s"]
    assert d["lembrar"] == [1, 2, 3]  # sem repetir id e só os 3 últimos
