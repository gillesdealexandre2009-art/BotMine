"""Calibração do item das molduras: regras puras (Node de verdade) e consistência entre o JS, a entidade, a animação e a geometria do cliente."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQ = (RAIZ / "addon/vulpus_bp/scripts/core/moldura_calibracao.js").as_uri()

SCRIPT = r"""
import * as c from "__ARQ__";
const e0 = c.lerEstado(undefined);
const e1 = c.lerEstado({ s: 2, v: 7, lados: [[1, 2, 3, 4, 5, 6, -1, 7, 8, 9, 100], [999, -999, 0, 500, -500, 1.6, 0, 99, -99, 0, 5], "lixo"] });
const antigo = c.lerEstado({ v: 3, lados: [[10, 20, 30, 40, 50, 60, -1], [0, 0, -64, 0, 0, 0, 1], null] });
const ruim = c.lerEstado({ s: 2, v: "x", lados: [[1]], __proto__: { v: 9 } });
const mudou = c.comLado(e1, 1, [10, 20, 30, 40, 50, 60, 1, 1, 2, 3, 80]);
const volta = c.comLado({ v: c.VERSAO_MAX, lados: e1.lados }, 0, [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 100]);
console.log(JSON.stringify({
  padrao: e0, e1, ruim, antigo, guardar: c.paraGuardar(e1),
  mudou, versaoVolta: volta.v,
  rest: c.restaurado(e1),
  props: c.propriedadesDe(c.valoresDoLado(e1, 0)),
  semSentidoZero: c.limparValores([0, 0, 0, 0, 0, 0, 0], 0)[6],
  tamanhoMin: c.limparValores([0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1], 0)[10],
  nomes: c.NOMES, lados: c.LADOS,
}));
"""

PADRAO = [0, 0, 6, 0, 0, 0, 1, 0, 0, 0, 45]


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    s = subprocess.run([node, "--input-type=module", "-e", SCRIPT.replace("__ARQ__", ARQ)], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(s.stdout)


def test_leitura_segura_migracao_e_versoes():
    d = rodar()
    assert d["padrao"]["v"] == 1 and d["padrao"]["lados"][0] == PADRAO
    e1 = d["e1"]
    assert e1["v"] == 7 and e1["lados"][0] == [1, 2, 3, 4, 5, 6, -1, 7, 8, 9, 100]
    assert e1["lados"][1] == [64, -64, 0, 180, -180, 2, 1, 64, -64, 0, 10]  # fora da faixa vai ao limite; 1,6 arredonda; sentido 0 vira 1; tamanho mínimo 10
    assert e1["lados"][2] == PADRAO  # lixo volta ao padrão
    assert d["ruim"]["v"] == 1 and d["ruim"]["lados"][0][0] == 1 and d["ruim"]["lados"][1] == PADRAO
    assert d["mudou"]["v"] == 8 and d["mudou"]["lados"][1] == [10, 20, 30, 40, 50, 60, 1, 1, 2, 3, 80] and d["mudou"]["lados"][0] == e1["lados"][0]
    assert d["versaoVolta"] == 1  # depois do máximo recomeça
    assert d["rest"]["v"] == 8 and d["rest"]["lados"] == [PADRAO] * 3
    assert d["props"] == {"vulpus:cx": 1, "vulpus:cy": 2, "vulpus:cz": 3, "vulpus:rx": 4, "vulpus:ry": 5, "vulpus:rz": 6, "vulpus:sg": -1, "vulpus:ox": 7, "vulpus:oy": 8, "vulpus:oz": 9, "vulpus:esc": 100}
    assert d["semSentidoZero"] == 1 and d["tamanhoMin"] == 10
    # formato antigo (7 valores, sem "s"): migra com o mesmo giro, cz 6 px mais perto, tamanho 50%, e sobe a versão
    assert d["antigo"]["v"] == 4 and d["antigo"]["lados"][0] == [10, 20, 24, 40, 50, 60, -1, 0, 0, 0, 50]
    assert d["antigo"]["lados"][1][2] == -64 and d["antigo"]["lados"][2] == PADRAO
    assert d["guardar"]["s"] == 2 and d["guardar"]["v"] == 7


def test_entidade_animacao_e_geometria_acompanham_o_js():
    d = rodar()
    ent = json.loads((RAIZ / "addon/vulpus_bp/entities/moldura_item.json").read_text(encoding="utf-8-sig"))["minecraft:entity"]["description"]["properties"]
    faixas = {"cx": (-64, 64), "cy": (-64, 64), "cz": (-64, 64), "rx": (-180, 180), "ry": (-180, 180), "rz": (-180, 180), "sg": (-1, 1), "ox": (-64, 64), "oy": (-64, 64), "oz": (-64, 64), "esc": (10, 300)}
    for nome in d["nomes"]:
        p = ent[f"vulpus:{nome}"]
        assert p["type"] == "int" and tuple(p["range"]) == faixas[nome] and p["client_sync"] is True
    # os padrões da entidade são os mesmos do JS (a entidade nasce já com eles)
    for i, nome in enumerate(d["nomes"]):
        assert ent[f"vulpus:{nome}"]["default"] == PADRAO[i], nome
    assert ent["vulpus:cal"]["range"][1] == 30000
    anim = json.loads((RAIZ / "addon/vulpus_rp/animations/moldura_item.animation.json").read_text(encoding="utf-8-sig"))
    ossos = anim["animations"]["animation.vulpus.moldura_item.pose"]["bones"]
    texto = json.dumps(ossos["miolo"]) + json.dumps(ossos["rightItem"])
    for nome in d["nomes"]:
        assert f"vulpus:{nome}" in texto  # centro e giro no miolo; deslocamento e tamanho no item
    assert "vulpus:giro" in texto and "vulpus:lado" in json.dumps(ossos["root"])
    geo = json.loads((RAIZ / "addon/vulpus_rp/models/entity/moldura_item.geo.json").read_text(encoding="utf-8-sig"))["minecraft:geometry"][0]["bones"]
    pais = {b["name"]: b.get("parent") for b in geo}
    assert pais["rightItem"] == "miolo" and pais["miolo"] == "root"  # o item gira em volta do centro, não do ponto onde é segurado
    assert [b for b in geo if b["name"] == "miolo"][0]["rotation"] == [0, 90, 0]
