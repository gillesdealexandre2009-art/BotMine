"""Oficina da torre do End (regras puras) e Fôlego do Fim, rodando em Node sem o Minecraft. Só prova a lógica: gerar, salvar, enterrar e o menu
dependem de teste no jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
S = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas").as_uri()

SCRIPT = f"""
import * as R from "{S}/end_oficina_regras.js";
import * as F from "{S}/dragao_folego_regras.js";
import {{ conferirTamanho }} from "{S}/end_torres_regras.js";
const out = {{}};
out.caixa = R.caixaDaOficina(100, -50, 60);
out.entra = [
  R.entraNaTorre("minecraft:obsidian", 0), R.entraNaTorre("minecraft:air", 10), R.entraNaTorre(undefined, 10), R.entraNaTorre("minecraft:white_concrete", 5),
  R.entraNaTorre("minecraft:end_stone", 0), R.entraNaTorre("minecraft:end_stone", 2), R.entraNaTorre("minecraft:end_stone", 3), R.entraNaTorre("minecraft:bedrock", 80),
];
// a oficina padrão, "construída" no papel: o que entra na torre vira os extremos
const proj = R.projetoDaOficina(100, -50, 60);
out.fills = proj.length;
out.piso = proj[0];
const torre = proj.slice(1, 4);
out.largura = Math.max(...torre.map((f) => f.x2 - f.x1 + 1));
out.compr = Math.max(...torre.map((f) => f.z2 - f.z1 + 1));
out.cabe = proj.every((f) => f.x1 >= out.caixa.x1 && f.x2 <= out.caixa.x2 && f.z1 >= out.caixa.z1 && f.z2 <= out.caixa.z2 && f.y1 >= out.caixa.y1 && f.y2 <= out.caixa.y2);
let ext = null;
for (let ry = 0; ry < R.OFICINA.alto; ry++) for (let dx = -20; dx <= 20; dx++) for (let dz = -20; dz <= 20; dz++) {{
  const x = 100 + dx, z = -50 + dz, y = 60 + ry;
  let id = "minecraft:air";
  for (const f of proj) if (x >= f.x1 && x <= f.x2 && z >= f.z1 && z <= f.z2 && y >= f.y1 && y <= f.y2) id = f.bloco;
  if (R.entraNaTorre(id, ry)) ext = R.acumular(ext, dx, ry, dz);
}}
out.ext = ext;
out.medida = R.medir(ext);
out.problema = R.problemaDaMedida(out.medida);
out.tamanhoOk = conferirTamanho(out.medida.sx, out.medida.sy, out.medida.sz);
out.vazia = R.problemaDaMedida(R.medir(null));
out.grande = R.problemaDaMedida({{ sx: 65, sy: 80, sz: 9 }});
out.pontos = R.pontosDaCaixa(R.caixaDaOficina(0, 0, 0), 4).length;
out.folego = [
  F.folegoCobre({{ causa: "magic", dragaoVivo: true }}), F.folegoCobre({{ causa: "magic", dragaoVivo: false }}),
  F.folegoCobre({{ causa: "magic", atacanteTipo: "minecraft:player", dragaoVivo: true }}),
  F.folegoCobre({{ causa: "entityAttack", atacanteTipo: "minecraft:enderman", dragaoVivo: false }}),
  F.folegoCobre({{ causa: "entityAttack", atacanteTipo: "minecraft:zombie", dragaoVivo: true }}),
  F.folegoCobre({{ causa: "fall", dragaoVivo: true }}),
];
out.vida = [F.vidaDepois(10, 20, 4), F.vidaDepois(19, 20, 4), F.vidaDepois(0, 20, -3)];
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def d() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    r = subprocess.run([node, "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_caixa_da_oficina_e_grande(d):
    c = d["caixa"]
    assert (c["x2"] - c["x1"] + 1, c["z2"] - c["z1"] + 1, c["y2"] - c["y1"] + 1) == (41, 41, 110)
    assert (c["x1"] + c["x2"]) / 2 == 100 and (c["z1"] + c["z2"]) / 2 == -50  # centrada no ponto escolhido
    assert d["pontos"] > 100  # contorno com partículas


def test_o_que_entra_na_torre(d):
    # obsidiana, o bedrock do topo e a pedra do End ACIMA do chão entram; ar, chão da oficina e a pedra do End do próprio chão não
    assert d["entra"] == [True, False, False, False, False, False, True, True]


def test_oficina_padrao_cabe_na_caixa_e_enterra(d):
    assert d["fills"] == 5 and d["piso"]["soAr"] is True and d["piso"]["bloco"] == "minecraft:white_concrete"  # o chão só ocupa ar: nunca apaga a pedra do End
    assert d["largura"] == 9 and d["compr"] == 9 and d["cabe"] is True


def test_medir_da_torre_padrao_ao_salvar(d):
    m = d["medida"]
    assert (m["sx"], m["sz"]) == (9, 9) and m["camadaBase"] == 0  # a torre começa na camada mais baixa (enterrada)
    assert m["sy"] == 73  # 72 de obsidiana + 1 de bedrock no topo
    assert d["problema"] == "" and d["tamanhoOk"] == ""  # ímpar e dentro do limite de uma estrutura
    assert "vazia" in d["vazia"] and "64" in d["grande"]


def test_folego_do_fim_cobre_so_o_que_deve(d):
    assert d["folego"] == [True, False, False, True, False, False]  # sopro com dragão vivo e Enderman; nunca queda nem jogador
    assert d["vida"] == [14, 20, 0]
