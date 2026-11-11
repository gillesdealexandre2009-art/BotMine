"""Calibração do item das molduras: regras puras (Node de verdade) e consistência entre o JS, a entidade e a animação do cliente."""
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
const e1 = c.lerEstado({ v: 7, lados: [[1, 2, 3, 4, 5, 6, -1], [999, -999, 0, 500, -500, 1.6, 0], "lixo"] });
const ruim = c.lerEstado({ v: "x", lados: [[1]], __proto__: { v: 9 } });
const mudou = c.comLado(e1, 1, [10, 20, 30, 40, 50, 60, 1]);
const volta = c.comLado({ v: c.VERSAO_MAX, lados: e1.lados }, 0, [0, 0, 0, 0, 0, 0, 1]);
console.log(JSON.stringify({
  padrao: e0, e1, ruim,
  mudou, versaoVolta: volta.v,
  rest: c.restaurado(e1),
  props: c.propriedadesDe(c.valoresDoLado(e1, 0)),
  semSentidoZero: c.limparValores([0, 0, 0, 0, 0, 0, 0], 0)[6],
  semMutar: JSON.stringify(e1.lados[1]) === JSON.stringify(c.lerEstado(e1).lados[1]),
  nomes: c.NOMES, lados: c.LADOS,
}));
"""


def rodar() -> dict:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node não instalado")
    s = subprocess.run([node, "--input-type=module", "-e", SCRIPT.replace("__ARQ__", ARQ)], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(s.stdout)


def test_leitura_segura_e_versoes():
    d = rodar()
    assert d["padrao"]["v"] == 1 and d["padrao"]["lados"][0] == [0, 0, 12, 0, 0, 0, 1]
    e1 = d["e1"]
    assert e1["v"] == 7 and e1["lados"][0] == [1, 2, 3, 4, 5, 6, -1]
    assert e1["lados"][1] == [64, -64, 0, 180, -180, 2, 1]  # fora da faixa é puxado ao limite; 1,6 arredonda; sentido 0 vira 1
    assert e1["lados"][2] == [0, 0, 12, 0, 0, 0, 1]  # lixo volta ao padrão
    assert d["ruim"]["v"] == 1 and d["ruim"]["lados"][0] == [1, 0, 12, 0, 0, 0, 1] and d["ruim"]["lados"][1] == [0, 0, 12, 0, 0, 0, 1]  # versão ruim volta a 1; o que dá para aproveitar é aproveitado
    assert d["mudou"]["v"] == 8 and d["mudou"]["lados"][1] == [10, 20, 30, 40, 50, 60, 1] and d["mudou"]["lados"][0] == e1["lados"][0]
    assert d["versaoVolta"] == 1  # depois do máximo recomeça
    assert d["rest"]["v"] == 8 and d["rest"]["lados"] == [[0, 0, 12, 0, 0, 0, 1]] * 3
    assert d["props"] == {"vulpus:cx": 1, "vulpus:cy": 2, "vulpus:cz": 3, "vulpus:rx": 4, "vulpus:ry": 5, "vulpus:rz": 6, "vulpus:sg": -1}
    assert d["semSentidoZero"] == 1 and d["semMutar"]
    assert d["lados"] == ["Parede", "Chão", "Teto"]


def test_entidade_e_animacao_acompanham_o_js():
    d = rodar()
    ent = json.loads((RAIZ / "addon/vulpus_bp/entities/moldura_item.json").read_text(encoding="utf-8-sig"))["minecraft:entity"]["description"]["properties"]
    faixas = {"cx": (-64, 64), "cy": (-64, 64), "cz": (-64, 64), "rx": (-180, 180), "ry": (-180, 180), "rz": (-180, 180), "sg": (-1, 1)}
    for nome in d["nomes"]:
        p = ent[f"vulpus:{nome}"]
        assert p["type"] == "int" and tuple(p["range"]) == faixas[nome] and p["client_sync"] is True
    assert ent["vulpus:cz"]["default"] == 12 and ent["vulpus:sg"]["default"] == 1 and ent["vulpus:cal"]["range"][1] == 30000
    anim = json.loads((RAIZ / "addon/vulpus_rp/animations/moldura_item.animation.json").read_text(encoding="utf-8-sig"))
    ossos = anim["animations"]["animation.vulpus.moldura_item.pose"]["bones"]
    texto = json.dumps(ossos["rightItem"])
    for nome in d["nomes"]:
        assert f"vulpus:{nome}" in texto  # a animação lê as 7 propriedades
    assert "vulpus:giro" in texto and "vulpus:lado" in json.dumps(ossos["root"])
