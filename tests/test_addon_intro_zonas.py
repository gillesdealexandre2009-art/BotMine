"""Zonas da Introdução: círculo (centro + raio) ou caixa de dois cantos (x y z até x2 y2 z2). Regras puras, em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQ = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "intro_zonas.js").as_uri()

SCRIPT = f"""
import * as Z from "{ARQ}";
const out = {{}};
out.lerZona = [
  Z.lerZona({{ x: 1, y: 2, z: 3, r: 4 }}), Z.lerZona({{ x1: 1, y1: 2, z1: 3, x2: 4, y2: 5, z2: 6 }}), Z.lerZona(null), Z.lerZona({{ x: 1 }}), Z.lerZona({{ x1: 1, y1: "a", z1: 3, x2: 4, y2: 5, z2: 6 }}), Z.lerZona("lixo"),
];
out.raio = [Z.raioValido(1), Z.raioValido(8), Z.raioValido(0), Z.raioValido(9), Z.raioValido(2.5), Z.raioValido("3")];
out.normalizar = Z.normalizarCaixa({{ x: 10.7, y: 70, z: -5 }}, {{ x: 3, y: 64.2, z: 8 }});
out.tamanho = Z.tamanhoDaCaixa(out.normalizar);
out.problema = [Z.problemaDaCaixa(out.normalizar), Z.problemaDaCaixa(Z.normalizarCaixa({{ x: 0, y: 0, z: 0 }}, {{ x: 70, y: 3, z: 3 }})), Z.problemaDaCaixa(Z.normalizarCaixa({{ x: 0, y: 0, z: 0 }}, {{ x: 3, y: 40, z: 3 }}))];
const caixa = {{ x1: 10, y1: 64, z1: 10, x2: 12, y2: 66, z2: 12 }};
out.dentroCaixa = [
  Z.dentroDaZona({{ x: 10.5, y: 64, z: 10.5 }}, caixa), Z.dentroDaZona({{ x: 12.9, y: 65, z: 12.9 }}, caixa), Z.dentroDaZona({{ x: 13.2, y: 65, z: 11 }}, caixa),
  Z.dentroDaZona({{ x: 11, y: 70, z: 11 }}, caixa), Z.dentroDaZona({{ x: 11, y: 62.5, z: 11 }}, caixa), Z.dentroDaZona({{ x: 9.9, y: 65, z: 11 }}, caixa),
];
const circ = {{ x: 0, y: 64, z: 0, r: 3 }};
out.dentroCirculo = [Z.dentroDaZona({{ x: 2, y: 64, z: 2 }}, circ), Z.dentroDaZona({{ x: 3, y: 64, z: 1 }}, circ), Z.dentroDaZona({{ x: 0, y: 69, z: 0 }}, circ), Z.dentroDaZona({{ x: 0, y: 59, z: 0 }}, circ)];
const fmt = (p) => `${{p.x}} ${{p.y}} ${{p.z}}`;
out.descrever = [Z.descreverZona(circ, fmt), Z.descreverZona(caixa, fmt), Z.descreverZona(undefined, fmt)];
out.cantos = ["10 64 -20", "10, 64, -20", " 10,64,-20 ", "10 64", "10 64 a", "", "1.9 2.5 -3.2", "1 2 3 4"].map(Z.lerCanto);
out.contornoCirculo = Z.pontosDoContorno(circ).length;
out.contornoCaixa = Z.pontosDoContorno(caixa).length;
out.contornoDentro = Z.pontosDoContorno(caixa).every((p) => p.x >= 10 && p.x <= 13 && p.z >= 10 && p.z <= 13);
out.centro = [Z.centroDaZona(circ), Z.centroDaZona(caixa)];
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_ler_o_que_esta_guardado(d):
    z = d["lerZona"]
    assert z[0] == {"x": 1, "y": 2, "z": 3, "r": 4} and z[1] == {"x1": 1, "y1": 2, "z1": 3, "x2": 4, "y2": 5, "z2": 6}  # círculo antigo continua valendo
    assert z[2:] == [None, None, None, None]
    assert d["raio"] == [True, True, False, False, False, False]


def test_dois_cantos_viram_uma_caixa_ordenada(d):
    assert d["normalizar"] == {"x1": 3, "y1": 64, "z1": -5, "x2": 10, "y2": 70, "z2": 8}  # em qualquer ordem, em blocos inteiros
    assert d["tamanho"] == {"x": 8, "y": 7, "z": 14}
    assert d["problema"][0] == "" and "64" in d["problema"][1] and "32" in d["problema"][2]


def test_estar_dentro_da_zona(d):
    assert d["dentroCaixa"] == [True, True, False, False, False, False]  # o bloco do canto vai até o fim dele; folga de 1 embaixo e 2 em cima
    assert d["dentroCirculo"] == [True, False, False, False]  # até 4 de altura de diferença e o raio na horizontal


def test_texto_coordenadas_e_contorno(d):
    assert d["descrever"][0] == "0 64 0, raio 3" and d["descrever"][1] == "caixa de 10 64 10 até 12 66 12 (3x3x3)" and d["descrever"][2] is None
    assert d["cantos"] == [
        {"x": 10, "y": 64, "z": -20}, {"x": 10, "y": 64, "z": -20}, {"x": 10, "y": 64, "z": -20}, None, None, None, {"x": 1, "y": 2, "z": -4}, None,
    ]
    assert d["contornoCirculo"] == 20 and d["contornoCaixa"] > 10 and d["contornoDentro"] is True
    assert d["centro"][0] == {"x": 0, "y": 64, "z": 0} and d["centro"][1] == {"x": 11.5, "y": 64, "z": 11.5}
