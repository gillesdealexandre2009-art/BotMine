"""Itens de teste da empunhadura (machado A-D, lança 1-4): arquivos completos e ligados entre si, e cada variante realmente diferente das outras."""
import json
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"
IDS = ["machado_a", "machado_b", "machado_c", "machado_d", "lanca_1", "lanca_2", "lanca_3", "lanca_4"]


def _json(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def test_cada_variante_tem_item_anexo_geometria_animacao_e_nome():
    geos = {g["description"]["identifier"]: g for g in _json(RP / "models/entity/armas3d_teste.geo.json")["minecraft:geometry"]}
    anims = _json(RP / "animations/arma3d_teste.animation.json")["animations"]
    texturas = _json(RP / "textures/item_texture.json")["texture_data"]
    for vid in IDS:
        item = _json(BP / f"items/teste_{vid}.json")["minecraft:item"]
        assert item["description"]["identifier"] == f"vulpus:teste_{vid}" and "menu_category" not in item["description"]
        assert item["components"]["minecraft:display_name"]["value"] == f"item.vulpus:teste_{vid}.name"
        assert f"vulpus_teste_{vid}" in texturas
        att = _json(RP / f"attachables/teste_{vid}.json")["minecraft:attachable"]["description"]
        assert att["identifier"] == f"vulpus:teste_{vid}" and att["geometry"]["default"] in geos
        for chave in ("empunhar_primeira_pessoa", "empunhar_terceira_pessoa"):
            assert att["animations"][chave] in anims, f"{vid}: falta {att['animations'][chave]}"
        for idioma in ("pt_BR", "en_US"):
            assert f"item.vulpus:teste_{vid}.name=" in (RP / "texts" / f"{idioma}.lang").read_text(encoding="utf-8-sig")


def test_as_variantes_do_machado_e_da_lanca_sao_diferentes_entre_si():
    anims = _json(RP / "animations/arma3d_teste.animation.json")["animations"]
    geos = {g["description"]["identifier"]: json.dumps(g["bones"], sort_keys=True) for g in _json(RP / "models/entity/armas3d_teste.geo.json")["minecraft:geometry"]}
    # espelhar em z muda a geometria; girar 180 graus muda a animação
    assert geos["geometry.vulpus.teste_machado_a"] != geos["geometry.vulpus.teste_machado_b"]
    assert geos["geometry.vulpus.teste_machado_a"] == geos["geometry.vulpus.teste_machado_d"] and geos["geometry.vulpus.teste_machado_b"] == geos["geometry.vulpus.teste_machado_c"]
    giro = lambda v: anims[f"animation.vulpus.teste.machado_{v}.primeira_pessoa"]["bones"]["root_item"]["rotation"][1]  # noqa: E731
    assert giro("c") - giro("b") == 180 and giro("d") - giro("a") == 180
    # a lança: os quatro sinais de apontar formam combinações distintas
    combos = set()
    for n in range(1, 5):
        p1 = anims[f"animation.vulpus.teste.lanca_{n}.primeira_pessoa"]["bones"]["root_item"]["rotation"][2]
        p3 = anims[f"animation.vulpus.teste.lanca_{n}.terceira_pessoa"]["bones"]["item_3p"]["rotation"][2]
        combos.add((p1.split("+")[1].strip().startswith("-1") or "-1 *" in p1, p3.startswith("-(")))
    assert len(combos) == 4


def test_a_lanca_de_teste_continua_sendo_uma_lanca_de_verdade():
    """O comportamento (apontar, carregar, acertar) vem do item igual ao da lança oficial; o teste só muda o desenho na mão."""
    for n in range(1, 5):
        comp = _json(BP / f"items/teste_lanca_{n}.json")["minecraft:item"]["components"]
        assert "minecraft:is_spear" in comp["minecraft:tags"]["tags"] and "minecraft:kinetic_weapon" in comp and "minecraft:piercing_weapon" in comp
        assert comp["minecraft:damage"]["value"] == 5 and comp["minecraft:durability"]["max_durability"] == 2030
