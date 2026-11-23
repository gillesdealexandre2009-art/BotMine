"""Peças de booster em modo relatório: reconhece as peças, conta só quem não é booster e o módulo NÃO tem nenhum caminho que tire ou bloqueie peça."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SIS = RAIZ / "addon" / "vulpus_bp" / "scripts" / "sistemas"
MODULO = (SIS / "peca_booster_regras.js").as_uri()

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="precisa do Node")


def js(corpo: str):
    codigo = f'import * as R from "{MODULO}"; console.log(JSON.stringify((() => {{ {corpo} }})()));'
    r = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return json.loads(r.stdout)


def test_reconhece_so_pecas_de_armadura_de_booster():
    ids = ["vulpus:cristal_helmet", "vulpus:mikudayo_boots", "vulpus:bocchi_chestplate", "vulpus:cavaleiro_leggings", "vulpus:kitsune_helmet", "vulpus:caudas_helmet",
           "minecraft:netherite_helmet", "vulpus:cristal_sword", "vulpus:cristal_"]
    assert js(f"return {json.dumps(ids)}.map(R.ehPecaBooster);") == [True, True, True, True, False, False, False, False, False]
    assert js('return ["cristal", "mikudayo", "bocchi", "cavaleiro"].every((t, i) => R.temaDaPeca(["vulpus:cristal_helmet","vulpus:mikudayo_boots","vulpus:bocchi_helmet","vulpus:cavaleiro_helmet"][i]) === t);') is True


def test_observa_so_quem_veste_sem_a_tag_e_nao_muda_o_estado_antigo():
    r = js("""
      const v = R.vazio(1000);
      const a = R.observar(v, "1", "Ana", ["vulpus:cristal_helmet", "minecraft:iron_boots"], false, 2000);   // veste e NÃO é booster: entra
      const b = R.observar(a, "2", "Bia", ["vulpus:cristal_helmet"], true, 2100);                              // é booster: não entra
      const c = R.observar(b, "3", "Caio", ["vulpus:kitsune_helmet"], false, 2200);                            // peça da coleção Kitsune (livre): não entra
      const d = R.observar(c, "1", "Ana", ["vulpus:bocchi_boots"], false, 3000);                               // Ana de novo, outra peça
      return { v, a: Object.keys(a.jogadores), b: Object.keys(b.jogadores), c: Object.keys(c.jogadores), d: d.jogadores["1"], obs: d.observacoes, resumo: R.resumir(d) };
    """)
    assert r["v"]["jogadores"] == {} and r["v"]["observacoes"] == 0  # o estado antigo não foi mexido
    assert r["a"] == ["1"] and r["b"] == ["1"] and r["c"] == ["1"]
    assert r["d"]["vezes"] == 2 and r["d"]["primeira"] == 2000 and r["d"]["ultima"] == 3000 and sorted(r["d"]["pecas"]) == ["vulpus:bocchi_boots", "vulpus:cristal_helmet"]
    assert r["obs"] == 4 and r["resumo"]["pessoas"] == 1 and r["resumo"]["porTema"] == {"cristal": 1, "bocchi": 1}


def test_modo_relatorio_nao_tem_caminho_que_tire_ou_bloqueie():
    codigo = (SIS / "peca_booster.js").read_text(encoding="utf-8") + (SIS / "peca_booster_regras.js").read_text(encoding="utf-8")
    for proibido in ("setEquipment", "container.setItem", "addItem", "clearItem", "runCommand", "kill(", "setSlot", ".remove("):
        assert proibido not in codigo, proibido
