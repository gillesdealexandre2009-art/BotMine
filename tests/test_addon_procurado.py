"""Procurado (Caçada): faixas pelo valor da cabeça e bônus de XP/Caudas que acumula frações. Roda o JS de verdade em Node (pulado sem Node)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/core/procurado.js").as_uri()

SCRIPT = rf"""
import * as p from "{ARQUIVO}";
const cfg = {{ procuradoLigado: true, procuradoFaixa1: 500, procuradoFaixa2: 2000, procuradoFaixa3: 10000 }};
const jogador = {{ id: "j1" }};
const saida = {{
  faixas: [0, 499, 500, 1999, 2000, 9999, 10000, 99999].map((v) => p.faixaDeProcurado(v, cfg)),
  desligado: p.faixaDeProcurado(50000, {{ ...cfg, procuradoLigado: false }}),
}};
// sem provedor: nenhum bônus
saida.semProvedor = p.bonusProcurado(jogador, 100, "caudas");
// 5% de 3 XP por minuto = 0,15: só vira 1 depois de ~7 minutos (a fração não se perde)
p.registrarBonusProcurado(() => 5);
saida.xpPorMinuto = Array.from({{ length: 14 }}, () => p.bonusProcurado(jogador, 3, "xp"));
saida.xpTotal = saida.xpPorMinuto.reduce((a, b) => a + b, 0);
// tipos separados não misturam as sobras; base zero ou negativa não rende
saida.caudas = p.bonusProcurado(jogador, 40, "caudas");
saida.zero = [p.bonusProcurado(jogador, 0, "xp"), p.bonusProcurado(jogador, -5, "xp")];
// 20% (faixa 3 com 5% por faixa = 15%; aqui 20%) de 100 = 20 exatos
p.registrarBonusProcurado(() => 20);
saida.vinte = p.bonusProcurado({{ id: "j2" }}, 100, "caudas");
p.esquecerProcurado("j1");
// provedor que falha não derruba o ganho
p.registrarBonusProcurado(() => {{ throw new Error("x"); }});
saida.falha = p.bonusProcurado(jogador, 100, "caudas");
console.log(JSON.stringify(saida));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node não instalado")
def test_procurado_faixas_e_bonus():
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    s = json.loads(r.stdout)
    assert s["faixas"] == [0, 0, 1, 1, 2, 2, 3, 3] and s["desligado"] == 0
    assert s["semProvedor"] == 0
    assert s["xpTotal"] == 2 and sum(1 for x in s["xpPorMinuto"] if x) == 2  # 14 min x 0,15 = 2,1: o bônus pequeno não se perde no arredondamento
    assert s["caudas"] == 2  # 5% de 40 = 2 (sobra de XP não entra aqui)
    assert s["zero"] == [0, 0] and s["vinte"] == 20 and s["falha"] == 0
