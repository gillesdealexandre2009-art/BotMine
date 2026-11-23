"""Regras puras das torres personalizadas do End (posições, origem da estrutura, cristais do jogo x cristais nossos)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
MODULO = (RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas" / "end_torres_regras.js").as_uri()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")


def js(corpo: str):
    codigo = f'import * as R from "{MODULO}"; const cfg = {{ sx: 7, sy: 40, sz: 7, baseY: 60 }}; console.log(JSON.stringify((() => {{ {corpo} }})()));'
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(r.stdout)


def test_dez_posicoes_no_circulo_de_42():
    c = js("return R.CENTROS_PADRAO;")
    assert len(c) == 10 and c[0] == {"x": 42, "z": 0} and c[5] == {"x": -42, "z": 0}
    assert all(abs(((p["x"] ** 2 + p["z"] ** 2) ** 0.5) - 42) < 1.5 for p in c)


def test_origem_e_cristal_ficam_no_centro_da_torre():
    o = js("return R.origemDaTorre({x: 42, z: 0}, cfg);")
    assert o == {"x": 39, "y": 60, "z": -3}
    assert js("return R.posicaoDoCristal({x: 42, z: 0}, cfg);") == {"x": 42.5, "y": 100, "z": 0.5}


def test_cristal_do_jogo_na_altura_errada_sai_e_o_nosso_fica():
    assert js("return R.cristalDeForaDeLugar(R.CENTROS_PADRAO, cfg, {x: 42.5, y: 90.5, z: 0.5});") is True
    assert js("return R.cristalDeForaDeLugar(R.CENTROS_PADRAO, cfg, {x: 42.5, y: 100, z: 0.5});") is False
    assert js("return R.cristalDeForaDeLugar(R.CENTROS_PADRAO, cfg, {x: 0.5, y: 90, z: 0.5});") is False  # cristal do portal, longe das torres


def test_tamanho_da_torre():
    assert js("return R.conferirTamanho(7, 40, 7);") == ""
    assert "ímpares" in js("return R.conferirTamanho(6, 40, 7);")
    assert "limite" in js("return R.conferirTamanho(7, 300, 7);")
    assert js("return R.conferirTamanho(0, 40, 7);") == "tamanho inválido"
