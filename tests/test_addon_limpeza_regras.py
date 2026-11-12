"""Regras puras da limpeza (agenda, janela de reinício, próxima que roda de verdade, histórico), rodando o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts"
ARQUIVO = (RAIZ / "core/limpeza_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const BR = (h, m) => Date.UTC(2026, 10, 11, h + 3, m); // 11/11 em Brasília -> UTC
const ANT = 62_500;
const fmt = (ms) => r.formatarHora(ms);
const hist = Array.from({{ length: 60 }}, (_, i) => ({{ t: i + 1, o: "agendada", i: i, m: 0, tp: "" }}));
let h = [];
for (const x of hist) h = r.acrescentarHistorico(h, x);
console.log(JSON.stringify({{
  slot: [fmt(r.proximoSlot(BR(23, 46), 30)), fmt(r.proximoSlot(BR(23, 30), 30)), fmt(r.proximoSlot(BR(23, 59), 30)), fmt(r.proximoSlot(BR(10, 1), 45))],
  janela: [r.emJanelaReinicio(BR(23, 54)), r.emJanelaReinicio(BR(23, 55)), r.emJanelaReinicio(BR(0, 5)), r.emJanelaReinicio(BR(0, 6)), r.emJanelaReinicio(BR(12, 0)), r.emJanelaReinicio(BR(11, 54)), r.emJanelaReinicio(BR(23, 30)), r.emJanelaReinicio(BR(6, 0))],
  // o caso: depois das 23:30 a próxima marcada é 00:00, mas ela é pulada (reinício): a que roda de verdade é 00:30
  real: [fmt(r.proximaQueRoda(BR(23, 59) + 60_000, 30, ANT)), fmt(r.proximaQueRoda(BR(23, 30), 30, ANT)), fmt(r.proximaQueRoda(BR(12, 0) + 0, 30, ANT)), fmt(r.proximaQueRoda(BR(0, 0), 5, ANT))],
  resumo: [r.resumoMobs(new Map([["minecraft:zombie", 3], ["minecraft:creeper", 1], ["minecraft:skeleton", 3], ["minecraft:spider", 2], ["minecraft:husk", 0]])), r.resumoMobs({{}}), r.resumoMobs(new Map([["minecraft:bat", 1], ["minecraft:witch", 2]]), 1)],
  histTam: h.length, histTopo: [h[0].t, h[h.length - 1].t],
  lixo: r.historicoValido([null, 1, {{ t: 5 }}, {{ t: 5, o: "agendada", i: 1, m: 2 }}, {{ t: 6, o: "zzz", i: 1, m: 2 }}, "x"]).length,
  naoLista: r.historicoValido(undefined),
  novo: r.acrescentarHistorico("quebrado", {{ t: 9, o: "manual", i: 3.9, m: -4, tp: "x".repeat(200) }}),
}}));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="Node não instalado")
def test_regras_da_limpeza():
    saida = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, check=True, encoding="utf-8").stdout
    d = json.loads(saida)
    assert d["slot"] == ["00:00", "00:00", "00:00", "10:30"]
    assert d["janela"] == [False, True, True, False, True, False, False, False]
    assert d["real"] == ["00:30", "23:30", "12:30", "00:10"]  # 23:30 roda; 00:00 e 12:00 não (reinício); com intervalo de 5 min pula até 00:10
    assert d["resumo"] == ["skeleton x3, zombie x3, spider x2", "", "witch x2"]
    assert d["histTam"] == 50 and d["histTopo"] == [60, 11]  # só as 50 mais novas, a mais nova primeiro
    assert d["lixo"] == 1 and d["naoLista"] == []
    assert d["novo"] == [{"t": 9, "o": "manual", "i": 3, "m": 0, "tp": "x" * 80}]


def test_limpeza_grava_historico_log_e_avisa_a_morte():
    src = (RAIZ / "sistemas/limpeza.js").read_text(encoding="utf-8")
    assert "acrescentarHistorico(lerMundo(CHAVE_HISTORICO)" in src and "console.warn(`[Vulpus] Limpeza" in src
    assert 'origemAtual = "imediata"' in src and 'origemAtual = cancelavel ? "agendada" : "manual"' in src
    assert "world.gameRules.keepInventory" in src and "world.afterEvents.playerSpawn" in src and "AVISO_MORTE(" in src
    assert "proximaQueRoda(" in src  # o painel e o aviso mostram a próxima limpeza que de fato roda
    painel = (RAIZ / "sistemas/limpeza_staff.js").read_text(encoding="utf-8")
    assert "historicoLimpezas()" in painel and "BOTAO_HISTORICO" in painel
