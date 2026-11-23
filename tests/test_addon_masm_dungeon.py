"""Masmorra: planta (tamanhos), arenas de combate, construção dos 5 andares e terreno temporário dos golpes, rodando o JS do addon no Node
com um mundo falso (tests/masm_dungeon e tests/masm_harness). Prova a lógica (tamanhos, portas livres, distâncias dos portais, blocos que
sobem e voltam), NÃO a aparência dentro do jogo."""
import shutil
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
MODULOS = AQUI.parent / "addon" / "node_modules"

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")


def _node(pasta: str, *args: str) -> str:
    saida = subprocess.run(["node", *args], cwd=AQUI / pasta, capture_output=True, text=True, encoding="utf-8", timeout=240)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout, saida.stdout[-2500:] + saida.stderr[-1500:]
    return saida.stdout


def test_planta_respeita_os_tamanhos_minimos_em_todos_os_andares():
    _node("masm_dungeon", "plano.mjs")


def test_arenas_nao_fecham_portas_nem_criam_bolsoes():
    _node("masm_dungeon", "arenas.mjs")


def test_cinco_andares_constroem_e_os_portais_ficam_longe_da_chegada():
    _node("masm_dungeon", "andares.mjs")


def test_terreno_temporario_e_golpes_dos_chefes():
    _node("masm_harness", "--import", "./registro.mjs", "teste.mjs")


def test_armadura_do_dragao_matador_trava_forja_e_poderes():
    """Quem matou o dragão, a peça presa ao dono, a Forja do Dragão (forjar e desfazer, escamas, segurança) e os poderes do conjunto completo."""
    _node("dragao_harness", "--import", "./registro.mjs", "teste.mjs")
