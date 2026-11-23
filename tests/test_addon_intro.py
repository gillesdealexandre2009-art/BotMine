"""Introdução (dimensão vulpus:intro) e boas-vindas: o fluxo de quem entra pela primeira vez (levar, falas da Kiza por zona, fala do vínculo e só
depois ir ao spawn) e a regra de que a chegada completa (título, kit, aviso ao servidor) só acontece depois que a conta é vinculada. Roda o JS
do addon no Node com um mundo falso (tests/intro_harness). Prova a lógica, NÃO o som nem o visual dentro do jogo."""
import shutil
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")


def test_fluxo_da_introducao():
    saida = subprocess.run(["node", "--import", "./registro.mjs", "teste.mjs"], cwd=AQUI / "intro_harness", capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout, saida.stdout[-2500:] + saida.stderr[-1500:]


def test_chegada_completa_so_depois_do_vinculo():
    saida = subprocess.run(["node", "--import", "./bv_registro.mjs", "bv_teste.mjs"], cwd=AQUI / "intro_harness", capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout, saida.stdout[-2500:] + saida.stderr[-1500:]


def test_toda_fala_da_kiza_tem_som_registrado_e_arquivo():
    """Cada `som` de FALAS (textos/intro.js) precisa existir em sound_definitions.json e apontar para um .ogg que existe no pacote."""
    import json
    import re

    addon = AQUI.parent / "addon"
    textos = (addon / "vulpus_bp/scripts/textos/intro.js").read_text(encoding="utf-8")
    sons = re.findall(r'som: "([^"]+)"', textos)
    assert len(sons) >= 6, sons
    definicoes = json.loads((addon / "vulpus_rp/sounds/sound_definitions.json").read_text(encoding="utf-8"))["sound_definitions"]
    for som in sons:
        assert som in definicoes, f"{som} não está em sound_definitions.json"
        for item in definicoes[som]["sounds"]:
            assert (addon / "vulpus_rp" / f"{item['name']}.ogg").is_file(), f"falta o arquivo de {som}: {item['name']}.ogg"
