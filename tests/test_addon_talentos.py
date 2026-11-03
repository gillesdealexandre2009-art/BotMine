"""Árvore de Talentos no jogo: os ids e níveis máximos batem com o bot (site_api/talentos.py), a conta dos pontos é igual nos dois
lados, e as regras puras (Embalo, bônus do dia, Ritmo) e as tabelas usam ids que existem no jogo."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from site_api import talentos as tal

ADDON = Path(__file__).resolve().parent.parent / "addon"
REGRAS = (ADDON / "vulpus_bp/scripts/sistemas/talentos_regras.js").as_uri()

SCRIPT = rf"""
import * as v from "@minecraft/vanilla-data";
import * as t from "{REGRAS}";
const s = {{}};
s.talentos = t.TALENTOS;
s.pontos = [t.pontosDeTalento({{}}), t.pontosDeTalento({{ min: 3, com: 10 }}), t.pontosDeTalento({{ min: 10, len: 10, faz: 10, com: 10, pvp: 10 }})];
s.limpar = t.limparTalentos({{ min_olho: 9, xx: 1, min_vein: 1, len_olho: 2.5 }});
const e = t.efeitos({{ min_vein: 1, min_olho: 2, toca_sabia: 1, com_couro: 3, len_muda: 1 }});
s.efeitos = [e.veinMiner, e.capitator, Math.round(e.ganho.min * 100), Math.round(e.ganho.len * 100), e.couro, e.muda];
const est = {{ ultimo: 0, combo: 0 }};
let m = 1;
for (let i = 0; i < 25; i++) m = t.embalar(est, 1000 + i * 1000, 0.12);
s.embalo = [Math.round(m * 100), est.combo, Math.round(t.embalar(est, 999999, 0.12) * 100)];
const dia = {{ d: "", s: 0 }};
s.dia = [t.bonusDoDia(dia, "2026-11-03", 100, 150), t.bonusDoDia(dia, "2026-11-03", 100, 150), t.bonusDoDia(dia, "2026-11-04", 10, 150)];
const l = [];
s.ritmo = [];
for (let i = 0; i < 12; i++) s.ritmo.push(t.contarRitmo(l, i * 1000, t.RITMO.min));
s.ritmoLento = t.contarRitmo([0], 60000, t.RITMO.min);
s.resumo = t.resumoTalentos({{ min_vein: 1, faz_colheita: 1 }});
const B = new Set(Object.values(v.MinecraftBlockTypes)), I = new Set(Object.values(v.MinecraftItemTypes)), F = new Set(Object.values(v.MinecraftEffectTypes));
const faltam = [];
for (const [log, muda] of Object.entries(t.MUDA_DE)) {{ if (!B.has("minecraft:" + log)) faltam.push(log); if (!B.has("minecraft:" + muda)) faltam.push(muda); }}
for (const lista of Object.values(t.SOLO_DA_MUDA)) for (const b of lista) if (!B.has("minecraft:" + b)) faltam.push(b);
for (const it of [...Object.values(t.PRODUTO_PLANTA), ...Object.values(t.PRODUTO_MINERIO)]) if (!I.has("minecraft:" + it)) faltam.push(it);
for (const r of Object.values(t.RITMO)) if (!F.has("minecraft:" + r.efeito)) faltam.push(r.efeito);
s.faltam = faltam;
console.log(JSON.stringify(s));
"""


@pytest.fixture(scope="module")
def r():
    if not shutil.which("node"):
        pytest.skip("node não instalado")
    saida = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], cwd=ADDON, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert saida.returncode == 0, saida.stderr
    return json.loads(saida.stdout)


def test_ids_e_maximos_batem_com_o_bot(r):
    assert r["talentos"] == {n["id"]: n["max"] for n in tal.NOS}


def test_pontos_iguais_nos_dois_lados(r):
    assert r["pontos"] == [tal.pontos_de({}), tal.pontos_de({"min": 3, "com": 10}), tal.pontos_de({h: 10 for h in tal.HABILIDADES})]


def test_efeitos_e_regras(r):
    assert r["limpar"] == {"min_vein": 1, "min_olho": 3}  # nível acima do máximo vira o máximo; id desconhecido e fração somem
    assert r["efeitos"] == [True, False, 25, 5, 3, 0.5]
    assert r["embalo"] == [112, 20, 101]  # 20 ações seguidas = cheio; parou muito tempo, esfria (recomeça do 1)
    assert r["dia"] == [100, 50, 10]
    assert r["ritmo"] == [False] * 11 + [True] and r["ritmoLento"] is False
    assert "VeinMiner liberado" in r["resumo"] and "Colheita em área liberada" in r["resumo"]


def test_ids_do_jogo_existem(r):
    assert r["faltam"] == []
