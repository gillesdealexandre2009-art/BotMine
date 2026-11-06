"""Varinha da Administração: só Admin e Dono, sem limites, e só fica de fora bloco que perderia itens ou dados. Os eventos de Finados
(Ecos dos Ausentes) e de Halloween (Hollow) saíram do addon."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
SCRIPTS = ADDON / "vulpus_bp/scripts"


@pytest.fixture(scope="module")
def blocos():
    if not shutil.which("node"):
        pytest.skip("node não instalado")
    uri = (SCRIPTS / "sistemas/varinha_blocos.js").as_uri()
    js = f'import {{ blocoPegavel }} from "{uri}"; console.log(JSON.stringify(Object.fromEntries(["minecraft:stone", "minecraft:bedrock", "minecraft:barrier", "minecraft:chest", "minecraft:oak_sign", "minecraft:command_block", "minecraft:oak_door", "minecraft:red_bed", "minecraft:glass", "minecraft:air"].map((b) => [b, blocoPegavel(b)]))));'
    r = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ADDON, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_blocos_sem_limite_menos_os_que_perdem_dados(blocos):
    assert blocos["minecraft:stone"] and blocos["minecraft:bedrock"] and blocos["minecraft:barrier"] and blocos["minecraft:glass"]
    assert not any(blocos[b] for b in ("minecraft:chest", "minecraft:oak_sign", "minecraft:command_block", "minecraft:oak_door", "minecraft:red_bed", "minecraft:air"))


def test_so_admin_e_sem_limites():
    js = (SCRIPTS / "sistemas/varinha.js").read_text(encoding="utf-8")
    assert 'ehDono(p) || cargoDe(p) === "admin"' in js
    for limite in ("cooldown", "durability", "posProtegida", "emCombate", "config()"):
        assert limite not in js, limite
    item = json.loads((ADDON / "vulpus_bp/items/varinha_lamento.json").read_text(encoding="utf-8"))["minecraft:item"]["components"]
    assert "minecraft:durability" not in item and "minecraft:repairable" not in item
    assert not (ADDON / "vulpus_bp/recipes/varinha_lamento.json").exists()  # não se fabrica: só o painel da staff dá
    staff = (SCRIPTS / "sistemas/staff.js").read_text(encoding="utf-8")
    assert "if (podeUsarVarinha(player)) lista.botao(BOTAO_VARINHA" in staff


def test_eventos_sairam():
    principal = (SCRIPTS / "main.js").read_text(encoding="utf-8")
    assert "hollow" not in principal and "ecos" not in principal and 'import "./sistemas/varinha.js";' in principal
    sobras = [p.name for p in (SCRIPTS / "sistemas").glob("*.js") if p.name.startswith(("ecos", "hollow"))]
    assert sobras == []
    for pasta in ("entities", "items", "recipes"):
        nomes = [p.name for p in (ADDON / "vulpus_bp" / pasta).glob("*.json")]
        assert not [n for n in nomes if n.startswith(("ecos_errante", "ecos_memoria", "ecos_sentinela", "ecos_testemunho", "ausente_", "fragmento_alma"))]
