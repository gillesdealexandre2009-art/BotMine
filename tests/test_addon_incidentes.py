"""Regras puras dos incidentes do addon (limpeza de texto, validação da denúncia, nível do X-ray, grupos), rodando o JS de verdade em Node.

Sem Node instalado o teste é pulado (o addon roda dentro do Minecraft, não precisa de Node em produção).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = (RAIZ / "addon/vulpus_bp/scripts/core/incidentes_regras.js").as_uri()

SCRIPT = rf"""
import * as r from "{ARQUIVO}";
const lim = {{ minMinerios: 6, pct: 8, minBlocos: 30, minOcultos: 5, pctOcultos: 60 }};
const saida = {{
  limpar: r.limparTexto("§cOlá\u0000  mundo\u202e  ", 50),
  naoTexto: r.limparTexto(12, 5),
  corta: r.limparTexto("a".repeat(500), 300).length,
  aprox: [r.aproximar(1234), r.aproximar(8), r.aproximar(7)],
  ok: r.validarDenuncia({{ categoria: "xray", descricao: "  vi indo direto aos diamantes " }}),
  cat: r.validarDenuncia({{ categoria: "banir", descricao: "x".repeat(20) }}),
  curta: r.validarDenuncia({{ categoria: "xray", descricao: "curto" }}),
  soCodigos: r.validarDenuncia({{ categoria: "xray", descricao: "§c§l§r         " }}),
  xray: [
    r.nivelXray({{ blocos: 100, minerios: 3, ocultos: 0 }}, lim),
    r.nivelXray({{ blocos: 100, minerios: 10, ocultos: 1 }}, lim),
    r.nivelXray({{ blocos: 100, minerios: 5, ocultos: 5 }}, lim),
    r.nivelXray({{ blocos: 100, minerios: 10, ocultos: 8 }}, lim),
    r.nivelXray({{ blocos: 20, minerios: 10, ocultos: 2 }}, lim),
  ],
  grupo: r.grupoDoAlerta("xray", "12345", Date.UTC(2026, 9, 28, 12)),
  grupoDia: r.grupoDoAlerta("xray", "12345", Date.UTC(2026, 9, 28, 1)),
  celula: r.celula("minecraft:overworld", 33, -1),
  chave: r.chaveBloco(1.9, -0.5, 3),
  categorias: r.CATEGORIAS_DENUNCIA.map((c) => c[0]),
}};
console.log(JSON.stringify(saida));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node não instalado")
def test_regras_puras_do_addon():
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    s = json.loads(r.stdout)
    assert s["limpar"] == "Olá mundo" and s["naoTexto"] == "" and s["corta"] == 300
    assert s["aprox"] == [1232, 16, 0]  # local APROXIMADO (múltiplos de 16), nunca a posição exata
    assert s["ok"] == {"ok": True, "descricao": "vi indo direto aos diamantes"}
    assert s["cat"] == {"ok": False, "motivo": "categoria"} and s["curta"]["motivo"] == "curta" and s["soCodigos"]["motivo"] == "curta"
    assert s["xray"] == [None, "indicio", "indicio", "padrao", None]  # duas evidências valem mais que uma; amostra pequena não vale
    assert s["grupo"] == "xray:12345:2026-10-28" and s["grupoDia"] == "xray:12345:2026-10-27"  # o dia vira à meia-noite de Brasília
    assert s["celula"] == "minecraftoverworld|2|-1" and s["chave"] == "1,-1,3"
    assert s["categorias"] == ["xray", "dupe", "cheat", "conduta", "abuso", "outra"]  # as mesmas do bot (utils/incidentes.py)


def test_categorias_do_jogo_e_do_bot_sao_as_mesmas():
    from utils.incidentes import CATEGORIAS

    js = (RAIZ / "addon/vulpus_bp/scripts/core/incidentes_regras.js").read_text(encoding="utf-8")
    for chave, rotulo in CATEGORIAS.items():
        assert f'["{chave}", "{rotulo}"]' in js, chave
