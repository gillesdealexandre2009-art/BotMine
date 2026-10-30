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


def test_geometria_enxuta_sem_inchar():
    geo = json.loads((RP / "models" / "entity" / "kitsune_armor.geo.json").read_text(encoding="utf-8"))
    for peca in PECAS:
        g = geo[f"geometry.vulpus.kitsune_{peca}"]
        assert g["texturewidth"] == 64 and g["textureheight"] == 64
        for osso in g["bones"]:
            for cubo in osso.get("cubes", []):
                inf = cubo.get("inflate", 0)
                assert inf <= 0.95, (peca, osso["name"], inf)       # a armadura padrão do jogo usa 1.0 (e 0.5 nas calças)
                assert all(float(x).is_integer() for x in cubo["size"]), (peca, cubo)  # caixa UV só aceita tamanho inteiro
                u, v = cubo["uv"]
                w, h, d = cubo["size"]
                assert u + 2 * d + 2 * w <= 64 and v + d + h <= 64, (peca, cubo)
    # volume base (o que realmente envolve o corpo): peitoral 0.6, capacete 0.6, botas 0.6, calças 0.35 no máximo
    corpo = {"helmet": ("head", 0.6), "chestplate": ("body", 0.6), "leggings": ("rightLeg", 0.35), "boots": ("rightLeg", 0.6)}
    for peca, (osso_nome, maximo) in corpo.items():
        base = next(o for o in geo[f"geometry.vulpus.kitsune_{peca}"]["bones"] if o["name"] == osso_nome)["cubes"][0]
        assert base["inflate"] <= maximo, peca


def test_camadas_se_afastam_o_bastante_para_nao_piscar_textura():
    """Peitoral, calças e botas não podem ficar a menos de 0,25 unidade entre si (z-fighting a distância)."""
    geo = json.loads((RP / "models" / "entity" / "kitsune_armor.geo.json").read_text(encoding="utf-8"))
    def inf(peca, osso):
        return next(o for o in geo[f"geometry.vulpus.kitsune_{peca}"]["bones"] if o["name"] == osso)["cubes"][0]["inflate"]
    assert inf("chestplate", "body") - inf("leggings", "body") >= 0.25
    assert inf("boots", "rightLeg") - inf("leggings", "rightLeg") >= 0.25


def test_attachables_e_texturas_no_lugar():
    from PIL import Image

    geo = json.loads((RP / "models" / "entity" / "kitsune_armor.geo.json").read_text(encoding="utf-8"))
    for peca in PECAS:
        for sufixo, jogador in (("", False), (".player", True)):
            att = json.loads((RP / "attachables" / f"kitsune_{peca}{sufixo}.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
            assert att["geometry"]["default"] in geo
            assert (RP / (att["textures"]["default"] + ".png")).exists()
            assert ("item" in att) == jogador
            if jogador:
                assert att["animations"]["offset"] == f"animation.armor.{peca}.offset"  # ajuste de Steve/Alex e skins personalizadas, como no jogo
    for camada in (1, 2):
        im = Image.open(RP / "textures" / "models" / "armor" / f"kitsune_{camada}.png")
        assert im.size == (64, 64) and im.mode == "RGBA" and im.getchannel("A").getextrema()[1] == 255
    for n in TODOS:
        assert Image.open(RP / "textures" / "vulpus" / "itens" / f"kitsune_{n}.png").size == (16, 16)
    assert Image.open(RP / "textures" / "entity" / "spear" / "kitsune_spear.png").size == (32, 32)
    att = json.loads((RP / "attachables" / "kitsune_spear.json").read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
    assert att["identifier"] == "vulpus:kitsune_spear" and att["geometry"]["default"] == "geometry.spear"
    tex = json.loads((RP / "textures" / "item_texture.json").read_text(encoding="utf-8-sig"))["texture_data"]
    for n in TODOS:
        assert f"vulpus_kitsune_{n}" in tex


def test_forja_conhece_os_dez_itens():
    js = (BP / "scripts" / "sistemas" / "forja_kitsune.js").read_text(encoding="utf-8")
    textos = (BP / "scripts" / "textos" / "forja_kitsune.js").read_text(encoding="utf-8")
    assert "`minecraft:netherite_${peca}`" in js and "`vulpus:kitsune_${peca}`" in js  # o mapa é montado por peça: Netherite -> Kitsune
    for n in TODOS:
        assert f"  {n}: " in textos, n  # cada um dos dez tipos está na lista de peças da Forja (textos/forja_kitsune.js PECAS)
