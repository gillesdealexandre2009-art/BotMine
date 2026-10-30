"""Temas de cor dos Kitsunes: quantidade mínima, nada repetido (nome ou paleta), todo tema numa família e a cópia do chat igual."""
import json
import re
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent / "addon"
LETRAS_OK = set("123456789abcdefg")  # sem o 0 (preto some no fundo do nameTag); h-v ficam de fora por causa dos marcadores da interface


def _temas():
    js = (
        'import { TEMAS_COR, FAMILIAS } from "./vulpus_bp/scripts/cores.js";'
        "console.log(JSON.stringify({ temas: TEMAS_COR, familias: Object.keys(FAMILIAS) }));"
    )
    try:
        saida = subprocess.run(["node", "--input-type=module", "-e", js], cwd=RAIZ, capture_output=True, text=True, timeout=30, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        pytest.skip("node indisponível")
    return json.loads(saida.stdout)


def _visiveis(dados, grupo):
    return {i: t for i, t in dados["temas"].items() if not t.get("oculto") and t.get("grupo", "comum") == grupo}


def test_quantidade_minima_de_estilos():
    d = _temas()
    assert len(_visiveis(d, "comum")) >= 30
    assert len(_visiveis(d, "animado")) >= 15


def test_nada_repetido_e_tudo_organizado():
    d = _temas()
    visiveis = {**_visiveis(d, "comum"), **_visiveis(d, "animado")}
    nomes = [t["nome"].lower() for t in visiveis.values()]
    assert len(nomes) == len(set(nomes)), "nome repetido"
    paletas = {}
    for i, t in visiveis.items():
        chave = (t["modo"], tuple(t["cores"]))
        assert chave not in paletas, f"{i} tem a mesma paleta de {paletas.get(chave)}"
        paletas[chave] = i
        assert t.get("familia") in d["familias"], f"{i} sem família"
        assert set(t["cores"]) <= LETRAS_OK, f"{i} usa código de cor fora do permitido"
    # animado precisa mesmo andar: pelo menos 2 cores diferentes
    for i, t in _visiveis(d, "animado").items():
        assert t["modo"] == "onda" and len(set(t["cores"])) >= 3, f"{i}: animado sem movimento visível"
    for i, t in _visiveis(d, "comum").items():
        assert t["modo"] != "onda", f"{i}: tema normal não pode andar"


def test_copia_do_chat_igual():
    d = _temas()
    texto = (RAIZ / "vulpus_chat_bp/scripts/formato.js").read_text(encoding="utf-8")
    bloco = texto[texto.index("const TEMAS_COR = Object.freeze({"):]
    bloco = bloco[: bloco.index("});")]
    copia = {m.group(1): (m.group(3), re.findall(r'"(.)"', m.group(2))) for m in re.finditer(r'(\w+): \{ cores: \[(.*?)\], modo: "(\w+)" \}', bloco)}
    assert set(copia) == set(d["temas"])
    for i, t in d["temas"].items():
        assert copia[i] == (t["modo"], t["cores"]), f"{i} diferente no pack do chat"
