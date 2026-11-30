"""Coleção Kitsune: ZERO PAY-TO-WIN (mesmos números da Netherite), geometria enxuta e arquivos todos no lugar.

Os números das peças de Netherite que o jogo não expõe em JSON (armadura e ferramentas) vêm da Minecraft Wiki (Bedrock) e estão fixos
aqui; a lança é conferida CAMPO A CAMPO contra o JSON oficial do jogo (tools/kitsune_spear_oficial.json). Dentro do jogo, o comando
/vulpus:kitsuneauditoria lê o que a API deixa ler (durabilidade, encantabilidade, tags) das duas peças e compara.
"""
import json
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
PECAS = ("helmet", "chestplate", "leggings", "boots")
FERRAMENTAS = ("sword", "axe", "pickaxe", "shovel", "hoe")
TODOS = PECAS + FERRAMENTAS + ("spear",)

# Wiki (Bedrock): proteção, e durabilidade em usos (JSON = usos - 2, calibrado com a lança: wiki 2032, JSON oficial 2030)
NETHERITE = {
    "helmet": {"protecao": 3, "usos": 408}, "chestplate": {"protecao": 8, "usos": 593}, "leggings": {"protecao": 6, "usos": 556}, "boots": {"protecao": 3, "usos": 482},
    "sword": {"dano_wiki": 9, "usos": 2032}, "axe": {"dano_wiki": 8, "usos": 2032}, "pickaxe": {"dano_wiki": 7, "usos": 2032},
    "shovel": {"dano_wiki": 6, "usos": 2032}, "hoe": {"dano_wiki": 7, "usos": 2032},
}
PERMITIDOS = {
    "minecraft:icon", "minecraft:display_name", "minecraft:max_stack_size", "minecraft:fire_resistant", "minecraft:wearable", "minecraft:durability",
    "minecraft:enchantable", "minecraft:repairable", "minecraft:tags", "minecraft:hand_equipped", "minecraft:damage", "minecraft:digger",
}


def item(nome):
    return json.loads((BP / "items" / f"kitsune_{nome}.json").read_text(encoding="utf-8"))["minecraft:item"]


def test_todos_os_dez_itens_existem_com_nome_em_dois_idiomas():
    for n in TODOS:
        assert item(n)["description"]["identifier"] == f"vulpus:kitsune_{n}"
    for arq in ("pt_BR.lang", "en_US.lang"):
        texto = (RP / "texts" / arq).read_text(encoding="utf-8-sig")
        for n in TODOS:
            assert f"item.vulpus:kitsune_{n}.name=" in texto, (arq, n)


def test_armadura_tem_a_protecao_e_a_durabilidade_da_netherite():
    for n in PECAS:
        c = item(n)["components"]
        assert c["minecraft:wearable"]["protection"] == NETHERITE[n]["protecao"], n
        assert c["minecraft:durability"]["max_durability"] == NETHERITE[n]["usos"] - 2, n
        assert c["minecraft:enchantable"]["value"] == 15, n
        assert c["minecraft:fire_resistant"]["value"] is True, n
        assert c["minecraft:max_stack_size"] == 1


def test_ferramentas_com_o_dano_a_durabilidade_e_a_velocidade_da_netherite():
    for n in FERRAMENTAS:
        c = item(n)["components"]
        assert c["minecraft:damage"]["value"] == NETHERITE[n]["dano_wiki"] - 1, n  # JSON = wiki - 1 (a lança confirma: wiki 6, JSON 5)
        assert c["minecraft:durability"]["max_durability"] == NETHERITE[n]["usos"] - 2, n
        assert c["minecraft:enchantable"]["value"] == 15, n
        assert c["minecraft:fire_resistant"]["value"] is True, n
        if n != "sword":
            assert c["minecraft:digger"]["use_efficiency"] is True
            assert [d["speed"] for d in c["minecraft:digger"]["destroy_speeds"]] == [9], n  # eficiência da Netherite = 9


def test_lanca_e_copia_campo_a_campo_do_json_oficial():
    oficial = json.loads((ADDON / "tools" / "kitsune_spear_oficial.json").read_text(encoding="utf-8"))["minecraft:item"]["components"]
    k = item("spear")["components"]
    diferentes = {chave for chave in set(oficial) | set(k) if oficial.get(chave) != k.get(chave)}
    assert diferentes <= {"minecraft:icon", "minecraft:display_name", "minecraft:repairable"}, diferentes  # só aparência e o nome do item
    # reparo: aceita a lança Kitsune e a Netherite, e o mesmo lingote
    assert k["minecraft:repairable"]["repair_items"][1] == oficial["minecraft:repairable"]["repair_items"][1]
    assert set(k["minecraft:repairable"]["repair_items"][0]["items"]) == {"vulpus:kitsune_spear", "minecraft:netherite_spear"}
    for chave in ("minecraft:damage", "minecraft:durability", "minecraft:kinetic_weapon", "minecraft:piercing_weapon", "minecraft:cooldown", "minecraft:enchantable", "minecraft:tags"):
        assert k[chave] == oficial[chave], chave


def test_nenhum_item_tem_vantagem_escondida():
    for n in TODOS:
        extras = set(item(n)["components"]) - PERMITIDOS - ({"minecraft:use_modifiers", "minecraft:swing_duration", "minecraft:swing_sounds", "minecraft:piercing_weapon", "minecraft:kinetic_weapon", "minecraft:cooldown"} if n == "spear" else set())
        assert not extras, (n, extras)
        texto = json.dumps(item(n)["components"]).lower()
        for proibido in ("speed_boost", "regeneration", "effect", "strength", "resistance", "haste", "particle", "script"):
            assert proibido not in texto, (n, proibido)


def test_attachables_e_texturas_no_lugar():
    from PIL import Image

    # a armadura (geometria, atlas e attachables) é conferida em tests/test_armaduras.py
    for n in TODOS:
        assert Image.open(RP / "textures" / "vulpus" / "itens" / f"kitsune_{n}.png").size == (16, 16)
    # as ferramentas e a lança têm modelo 3D próprio (tools/gerar_armas3d.py; conferido em tests/test_armas3d.py)
    assert Image.open(RP / "textures" / "entity" / "armas" / "kitsune.png").size == (128, 128)
    att = json.loads((RP / "attachables" / "kitsune_spear.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
    assert att["identifier"] == "vulpus:kitsune_spear" and att["geometry"]["default"] == "geometry.vulpus.arma_kitsune_spear"
    tex = json.loads((RP / "textures" / "item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    for n in TODOS:
        assert f"vulpus_kitsune_{n}" in tex


def test_forja_conhece_os_dez_itens():
    js = (BP / "scripts" / "sistemas" / "forja_kitsune.js").read_text(encoding="utf-8")
    textos = (BP / "scripts" / "textos" / "forja_kitsune.js").read_text(encoding="utf-8")
    assert "origemNetherite(peca)" in js and "`vulpus:kitsune_${peca}`" in js  # o mapa é montado por peça: Netherite (ou o tridente do jogo) -> Kitsune
    for n in TODOS:
        assert f"  {n}: " in textos, n  # cada um dos dez tipos está na lista de peças da Forja (textos/forja_kitsune.js PECAS)
