"""Regras puras do painel de Administração (nível de acesso e itens visíveis), rodando o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/core/admin_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const n = (dono, cargo, ehStaff) => r.nivelPor({{ dono, cargo, ehStaff }});
const itens = [{{ id: "a", minimo: r.NIVEL.helper }}, {{ id: "b", minimo: r.NIVEL.staff }}, {{ id: "c", minimo: r.NIVEL.admin }}];
let erro = null;
try {{ r.visiveis(Array.from({{ length: 10 }}, () => ({{ minimo: 0 }})), 6); }} catch (e) {{ erro = String(e.message); }}
console.log(JSON.stringify({{
  dono: n(true, null, false),
  donoAcimaDeAdmin: n(true, "admin", true) > n(false, "admin", true),
  cargos: ["helper", "helper_header", "staff", "staff_header", "admin"].map((c) => n(false, c, false)),
  operador: n(false, null, true),
  ninguem: n(false, null, false),
  cargoInvalido: n(false, "__proto__", false),
  helperVe: r.visiveis(itens, r.NIVEL.helper).map((i) => i.id),
  staffVe: r.visiveis(itens, r.NIVEL.staff).map((i) => i.id),
  adminVe: r.visiveis(itens, r.NIVEL.admin).map((i) => i.id),
  nenhumVe: r.visiveis(itens, 0).length,
  excesso: erro,
  nomes: [0, 3, 6, 99].map(r.nomeNivel),
}}));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    saida = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(saida.stdout)


def test_niveis_e_visibilidade() -> None:
    d = rodar()
    assert d["dono"] == 6 and d["donoAcimaDeAdmin"]
    assert d["cargos"] == [1, 2, 3, 4, 5]
    assert d["operador"] == 3 and d["ninguem"] == 0 and d["cargoInvalido"] == 0
    assert d["helperVe"] == ["a"] and d["staffVe"] == ["a", "b"] and d["adminVe"] == ["a", "b", "c"]
    assert d["nenhumVe"] == 0
    assert "máximo 9" in d["excesso"]
    assert d["nomes"] == ["—", "Staff", "Dono", "—"]
