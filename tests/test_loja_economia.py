"""Catálogo da Loja: regras de economia (ninguém lucra revendendo ou farmando) e dados bem formados. Roda o JS de verdade em Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ARQUIVO = (Path(__file__).resolve().parent.parent / "addon/vulpus_bp/scripts/textos/loja_catalogo.js").as_uri()

SCRIPT = f"""
import * as c from "{ARQUIVO}";
console.log(JSON.stringify({{ catalogo: c.CATALOGO, categorias: c.CATEGORIAS, padrao: c.LIMITE_PADRAO }}));
"""

# Receitas simples: o que se fabrica com o quê (id -> ingredientes). A venda do fabricado não pode passar da soma das vendas dos ingredientes.
RECEITAS = {
    "iron_pickaxe": {"iron_ingot": 3},
    "iron_axe": {"iron_ingot": 3},
    "iron_shovel": {"iron_ingot": 1},
    "iron_hoe": {"iron_ingot": 2},
    "shears": {"iron_ingot": 2},
    "bucket": {"iron_ingot": 3},
    "iron_sword": {"iron_ingot": 2},
    "iron_helmet": {"iron_ingot": 5},
    "iron_chestplate": {"iron_ingot": 8},
    "iron_leggings": {"iron_ingot": 7},
    "iron_boots": {"iron_ingot": 4},
    "iron_ingot": {"raw_iron": 1},
    "gold_ingot": {"raw_gold": 1},
    "blaze_powder": {"blaze_rod": 1},  # 1 bastão rende 2 pós (RENDE)
    "golden_apple": {"gold_ingot": 8, "apple": 1},
}
RENDE = {"blaze_powder": 2}  # fabricar 1 vez rende mais de 1 unidade


@pytest.fixture(scope="module")
def loja():
    if shutil.which("node") is None:
        pytest.skip("Node não instalado")
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_ids_unicos_e_dados_validos(loja):
    itens = loja["catalogo"]
    ids = [i["id"] for i in itens]
    assert len(ids) == len(set(ids))
    for i in itens:
        assert i["id"].startswith("minecraft:") and i["nome"] and i["compra"] > 0 and i["venda"] >= 0, i
        assert i["categoria"] in {"blocos", "minerios", "ferramentas", "armas", "armaduras", "comida", "plantacoes", "drops", "pocoes", "outros"}
    assert "minecraft:potion" not in ids  # garrafa d'água do caldeirão dava lucro infinito
    assert {"minerios", "plantacoes", "drops"} <= set(loja["categorias"])


def test_item_infinito_so_vende_e_o_resto_tem_teto(loja):
    for i in loja["catalogo"]:
        if i.get("infinito"):
            assert i["venda"] == 0, f"{i['id']}: a Loja não pode comprar item infinito"
        else:
            assert i["venda"] > 0 and 1 <= i.get("limite", loja["padrao"]) <= 1024, i


def test_revender_sempre_perde(loja):
    for i in loja["catalogo"]:
        assert i["venda"] * 3 <= i["compra"] + 1, f"{i['id']}: venda {i['venda']} alta demais para compra {i['compra']}"


def test_fabricar_nao_da_lucro(loja):
    por_id = {i["id"].removeprefix("minecraft:"): i for i in loja["catalogo"]}
    for feito, ingredientes in RECEITAS.items():
        soma_venda = sum(por_id[n]["venda"] * q for n, q in ingredientes.items())
        rende = RENDE.get(feito, 1)
        assert por_id[feito]["venda"] * rende <= soma_venda, f"{feito}: vende por {por_id[feito]['venda'] * rende}, mas os ingredientes vendem por {soma_venda}"


def test_valores_do_teto_total_ficam_baixos(loja):
    """O que dá para tirar da Loja de uma vez (estoque cheio) tem um teto finito (o freio de verdade é o limite diário por pessoa, lojaVendaMaxDia)."""
    total = sum(i["venda"] * i.get("limite", loja["padrao"]) for i in loja["catalogo"] if not i.get("infinito"))
    assert total <= 60000, total
