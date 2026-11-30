"""Equipamento exclusivo: coleção Kitsune e Nove Caudas só com o selo; armaduras e armas de Booster só com a tag. Sem o direito, a peça volta a ser Netherite
(durabilidade, encantamentos e nome mantidos). Roda o JS do addon no Node com um jogo falso (tests/equip_harness). Prova a lógica, NÃO o jogo de verdade."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
SC = AQUI.parent / "addon" / "vulpus_bp" / "scripts"
BP = AQUI.parent / "addon" / "vulpus_bp"


def ler(rel: str) -> str:
    return (SC / rel).read_text(encoding="utf-8").replace("\r\n", "\n")


@pytest.mark.skipif(not shutil.which("node"), reason="node não instalado")
def test_comportamento_no_node():
    saida = subprocess.run(["node", "--import", "./registro.mjs", "teste.mjs"], cwd=AQUI / "equip_harness", capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert saida.returncode == 0 and "FALHA" not in saida.stdout and saida.stdout.count("OK") >= 25, saida.stdout[-2500:] + saida.stderr[-1500:]


def test_todo_item_exclusivo_existe_de_verdade_e_tem_netherite_de_volta():
    """Cada id coberto pela regra é um item real do addon e a Netherite de volta é uma peça que existe (nada de nome errado)."""
    regras = ler("sistemas/equip_exclusivo_regras.js")
    assert "MAPA.set(`vulpus:kitsune_${peca}`" in regras and "t.destino" in regras
    temas = ler("textos/forja_temas.js")
    destinos = re.findall(r'destino: "(vulpus:[a-z]+_)"', temas)
    assert set(destinos) == {"vulpus:caudas_", "vulpus:cristal_", "vulpus:bocchi_", "vulpus:cavaleiro_", "vulpus:mikudayo_"}
    pecas = ["helmet", "chestplate", "leggings", "boots", "sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident"]
    for prefixo in ["vulpus:kitsune_", *destinos]:
        for peca in pecas:
            arquivo = BP / "items" / f"{prefixo.split(':')[1]}{peca}.json"
            assert arquivo.exists(), arquivo.name
            assert json.loads(arquivo.read_text(encoding="utf-8"))["minecraft:item"]["description"]["identifier"] == f"{prefixo}{peca}"


def test_fiacao_do_sistema():
    s = ler("sistemas/equip_exclusivo.js")
    assert "playerInventoryItemChange" in s and "system.runInterval" in s and "PASSO = 20" in s  # evento + varredura de 1 s
    assert "EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand" in s  # vestido e mão esquerda
    assert "quem.dono" in s and "GRACA_TICKS" in s and "inv.setItem(slot, novo)" in s and "equip.setEquipment(slot, novo)" in s
    assert "sistemas/equip_exclusivo.js" in ler("main.js").replace('"./', '"')
    # a Forja também recusa quem não tem o direito
    f = ler("sistemas/forja_kitsune.js")
    assert 'podeTer("kitsune", quem)' in f and "SO_KITSUNE" in f
