"""Linha de diagnóstico de desempenho no log do servidor (só leitura): formato e fiação. A medição real depende do jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
S = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas").as_uri()

SCRIPT = f"""
import * as F from "{S}/farms_regras.js";
const linha = F.linhaDesempenho({{
  tps: {{ atual: 19.8, media: 19.9, pior: 15.2 }}, jogadores: 4,
  censo: {{ total: 812, itens: 120, porDim: {{ overworld: 700, nether: 100, the_end: 12 }}, top: [["minecraft:zombie", 210], ["minecraft:cow", 80]] }},
  aglomerados: [{{ dim: "minecraft:overworld", x: 120, y: 64, z: -30, total: 140, natureza: "mobs", tipos: [["minecraft:zombie", 120], ["minecraft:skeleton", 20]] }}],
}});
const vazio = F.linhaDesempenho({{ tps: {{ atual: 20, media: 20, pior: 20 }}, jogadores: 1, censo: {{ total: 0, itens: 0, porDim: {{}}, top: [] }}, aglomerados: [] }});
console.log(JSON.stringify({{ linha, vazio }}));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node não instalado")
def test_linha_de_desempenho_traz_tps_entidades_tipos_e_aglomerados():
    saida = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert saida.returncode == 0, saida.stderr
    r = json.loads(saida.stdout)
    assert "TPS 19.8 (média 5min 19.9, pior 15.2)" in r["linha"] and "jogadores 4" in r["linha"] and "entidades 812 (itens 120; overworld 700, nether 100, the_end 12)" in r["linha"]
    assert "top: zombie 210, cow 80" in r["linha"] and "overworld (120, 64, -30) 140 mobs [zombie 120, skeleton 20]" in r["linha"]
    assert "top: nenhum" in r["vazio"] and "aglomerados: nenhum" in r["vazio"]


def test_registro_periodico_so_le_e_so_com_gente_online():
    d = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "desempenho.js").read_text(encoding="utf-8").replace("\r\n", "\n")
    ini = d.index("const INTERVALO_REGISTRO")
    corpo = d[ini:d.index("modo emergência", ini)]
    assert "20 * 60 * 10" in corpo and "if (jogadores === 0) return" in corpo and "console.log(F.linhaDesempenho(" in corpo
    for escrita in ("setDynamicProperty", ".remove(", "kill(", "runCommand", "doMobSpawning"):
        assert escrita not in corpo, escrita  # só leitura
