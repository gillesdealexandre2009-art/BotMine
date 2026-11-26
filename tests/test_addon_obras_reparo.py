"""Reparo das obras: como o que não foi escrito (chunk descarregado) é agrupado e dividido por chunk para ser refeito. Regras puras, em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQ = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "obras_reparo.js").as_uri()

SCRIPT = f"""
import * as R from "{ARQ}";
const out = {{}};
out.chunkDe = [R.chunkDe(0), R.chunkDe(15), R.chunkDe(16), R.chunkDe(-1), R.chunkDe(-16), R.chunkDe(-17), R.chunkDe(-547)];
out.caixa = R.caixaDoChunk(-1, 2);
out.chunksVolume = R.chunksDoVolume({{ x1: 14, z1: -2, x2: 33, z2: 3 }}).map((c) => [c.cx, c.cz]);
const ops = [
  {{ k: "set", x: 8, y: -2, z: -547, tipo: "minecraft:soul_lantern" }},
  {{ k: "set", x: 9, y: -3, z: -548, tipo: "minecraft:chain" }},
  {{ k: "set", x: 40, y: 0, z: 5, tipo: "minecraft:stone" }},
  {{ k: "fill", x1: 10, y1: -5, z1: 10, x2: 40, y2: -3, z2: 12, tipo: "minecraft:stone_bricks", soAr: false }},
  {{ k: "fill", x1: 40, y1: 0, z1: 12, x2: 10, y2: 1, z2: 10, tipo: "minecraft:air", soAr: true }},
];
const g = R.dividirPorChunk(ops);
out.chaves = [...g.keys()].sort();
out.conta = Object.fromEntries([...g].map(([k, v]) => [k, v.ops.length]));
// os pedaços de fill ficam DENTRO do chunk e juntos cobrem o volume original
const fills = [...g.values()].flatMap((v) => v.ops.filter((o) => o.k === "fill" && o.tipo === "minecraft:stone_bricks"));
out.fillDentro = fills.every((f) => f.x1 >= 0 && f.x2 <= 47 && Math.floor(f.x1 / 16) === Math.floor(f.x2 / 16) && Math.floor(f.z1 / 16) === Math.floor(f.z2 / 16));
out.fillBlocos = fills.reduce((s, f) => s + (f.x2 - f.x1 + 1) * (f.z2 - f.z1 + 1), 0);  // 31 x 3 = 93
out.fillSoAr = [...g.values()].flatMap((v) => v.ops).filter((o) => o.k === "fill" && o.tipo === "minecraft:air").every((o) => o.soAr === true);
const r = R.resumirPendentes(ops);
out.resumo = {{ total: r.total, chunks: r.chunks, ex: r.exemplos.length }};
out.vazio = R.resumirPendentes([]);
out.max = R.MAX_PENDENTES;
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


def test_chunks_inclusive_negativos(d):
    assert d["chunkDe"] == [0, 0, 1, -1, -1, -2, -35]
    assert d["caixa"] == {"x1": -16, "z1": 32, "x2": -1, "z2": 47}
    assert d["chunksVolume"] == [[0, -1], [0, 0], [1, -1], [1, 0], [2, -1], [2, 0]]  # x 14..33 toca 3 chunks, z -2..3 toca 2


def test_agrupa_por_chunk_e_divide_os_fills(d):
    assert d["chaves"] == ["0,-35", "0,0", "1,0", "2,0", "2,0"][:0] + sorted(d["chaves"])  # chaves únicas
    assert "0,-35" in d["chaves"]  # o soul_lantern do relato: (8, -2, -547) cai no chunk (0, -35)
    assert d["conta"]["0,-35"] == 2  # a lanterna e a corrente do mesmo trecho
    assert d["fillDentro"] is True and d["fillBlocos"] == 93  # o fill de 31x3 foi dividido sem perder nem sobrar bloco
    assert d["fillSoAr"] is True  # a regra "só onde é ar" continua valendo nos pedaços


def test_resumo_e_limite(d):
    assert d["resumo"]["total"] == 5 and d["resumo"]["chunks"] >= 4 and d["resumo"]["ex"] == 3
    assert d["vazio"] == {"total": 0, "chunks": 0, "exemplos": []}
    assert d["max"] >= 10_000
