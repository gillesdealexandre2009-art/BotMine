"""Regras puras do mute, do ver inventário e do detector de farms / modo emergência (rodam em Node, sem o Minecraft).
Só prova a lógica; os menus e os eventos do jogo dependem de teste no jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
S = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas").as_uri()

SCRIPT = f"""
import * as M from "{S}/mute_regras.js";
import * as I from "{S}/inventario_regras.js";
import * as F from "{S}/farms_regras.js";
const out = {{}};
out.dur = ["30m", "2h", "1d2h", "", "abc", "30", "99d", "0m", "2h x"].map(M.lerDuracao);
const agora = 1_000_000;
let l = M.adicionar([], {{ id: "a1", n: "kope", nome: "Kope", ate: agora + 5000, por: "x", motivo: "" }}, agora);
l = M.adicionar(l, {{ id: "", n: "kope", nome: "Kope", ate: agora + 9000, por: "x", motivo: "" }}, agora);
out.unico = l.length;
out.silenciado = !!M.silenciado(l, "zz", "KOPE", agora);
out.vencido = !!M.silenciado(l, "a1", "kope", agora + 20000);
out.remover = M.remover(l, "Kope").removidos;
out.restante = [M.restante(agora + 45000, agora), M.restante(agora + 7800_000, agora)];
out.limparLixo = M.limpar([null, 1, {{ ate: "x" }}, {{ n: "a", ate: 5 }}]).length;
out.inv = I.texto({{ equip: [{{ rotulo: "Cabeça", item: {{ typeId: "minecraft:diamond_helmet", amount: 1, encantos: 2, durabilidadePct: 15 }} }}], hotbar: [null, {{ typeId: "minecraft:apple", amount: 5 }}], mochila: [null, null] }});
const entes = [];
for (let i = 0; i < 30; i++) entes.push({{ tipo: "minecraft:cow", x: 5 + i % 5, y: 64, z: 5, dim: "minecraft:overworld" }});
for (let i = 0; i < 10; i++) entes.push({{ tipo: "minecraft:pig", x: 500, y: 64, z: 500, dim: "minecraft:overworld" }});
for (let i = 0; i < 70; i++) entes.push({{ tipo: "minecraft:item", x: -200, y: 64, z: 0, dim: "minecraft:nether" }});
for (let i = 0; i < 40; i++) entes.push({{ tipo: "minecraft:player", x: 5, y: 64, z: 5, dim: "minecraft:overworld" }});
out.farms = F.agrupar(entes).map((a) => [a.natureza, a.total, a.dim]);
// emergência: TPS 8 por 50 s entra; fora do intervalo mínimo; sai depois de 70 s bom
let e = F.estadoInicial(); const acoes = []; let t = 1_000_000;
for (let s = 0; s < 50; s++) {{ const r = F.passo(e, 8, t += 1000); e = r.estado; if (r.acao) acoes.push(["entrar", s]); }}
for (let s = 0; s < 70; s++) {{ const r = F.passo(e, 20, t += 1000); e = r.estado; if (r.acao) acoes.push(["sair", s]); }}
for (let s = 0; s < 50; s++) {{ const r = F.passo(e, 8, t += 1000); e = r.estado; if (r.acao) acoes.push(["entrar2", s]); }}
out.acoes = acoes;
// TPS que oscila não liga
let o = F.estadoInicial(); let ligou = false; let u = 5_000_000;
for (let s = 0; s < 200; s++) {{ const r = F.passo(o, s % 20 < 10 ? 8 : 19, u += 1000); o = r.estado; if (r.acao === "entrar") ligou = true; }}
out.oscila = ligou;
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


def test_duracao(d):
    assert d["dur"] == [1800, 7200, 93600, 0, 0, 0, 0, 0, 0]


def test_mute_unico_vence_e_remove(d):
    assert d["unico"] == 1
    assert d["silenciado"] is True
    assert d["vencido"] is False
    assert d["remover"] == 1
    assert d["restante"] == ["45s", "2h 10min"]
    assert d["limparLixo"] == 1


def test_inventario_formata_so_leitura(d):
    t = d["inv"]
    assert "Diamond Helmet" in t and "✦2" in t and "15%" in t
    assert "Apple" in t and "x5" in t
    assert "(0 de 2 slots)" in t


def test_farms_acham_mobs_e_itens_e_ignoram_jogadores(d):
    assert d["farms"] == [["itens", 70, "minecraft:nether"], ["mobs", 30, "minecraft:overworld"]]


def test_emergencia_entra_sai_e_respeita_intervalo(d):
    nomes = [a[0] for a in d["acoes"]]
    assert nomes == ["entrar", "sair"]  # a 2ª entrada fica barrada pelo intervalo mínimo de 10 min
    assert d["oscila"] is False
