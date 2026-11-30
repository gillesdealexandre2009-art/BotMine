"""Inventário criativo: cada coleção da VULPUS é uma pasta expansível ("+") com ícone próprio, definida no catálogo (item_catalog) e coerente com o menu_category de
cada item/bloco, com os textos dos grupos nos dois idiomas. Prova a CONSISTÊNCIA dos arquivos; como o criativo aparece no jogo só se vê no cliente."""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "addon"
BP, RP = RAIZ / "vulpus_bp", RAIZ / "vulpus_rp"
CATALOGO = json.loads((BP / "item_catalog" / "crafting_item_catalog.json").read_text(encoding="utf-8"))["minecraft:crafting_items_catalog"]["categories"]


def definicoes() -> dict[str, dict]:
    """identificador -> description de cada item e bloco do pack."""
    saida = {}
    for pasta in ("items", "blocks"):
        for arq in (BP / pasta).glob("*.json"):
            d = json.loads(arq.read_text(encoding="utf-8-sig"))
            chave = next(k for k in d if k.startswith("minecraft:"))
            saida[d[chave]["description"]["identifier"]] = d[chave]["description"]
    return saida


def test_formato_do_catalogo():
    bruto = json.loads((BP / "item_catalog" / "crafting_item_catalog.json").read_text(encoding="utf-8"))
    assert bruto["format_version"] == "1.21.60" and set(bruto) == {"format_version", "minecraft:crafting_items_catalog"}
    assert [c["category_name"] for c in CATALOGO] == ["construction", "equipment", "items"]
    assert len(CATALOGO) == len({c["category_name"] for c in CATALOGO})


def test_todo_item_do_catalogo_existe_e_esta_em_um_unico_lugar():
    defs = definicoes()
    vistos: list[str] = []
    for cat in CATALOGO:
        for grupo in cat["groups"]:
            assert grupo["items"], "grupo vazio"
            for item in grupo["items"]:
                assert item in defs, f"{item} está no catálogo mas não existe"
                vistos.append(item)
    assert len(vistos) == len(set(vistos)), "item em mais de um grupo: " + str([i for i in vistos if vistos.count(i) > 1][:5])
    assert len(vistos) >= 120


def test_catalogo_e_menu_category_dizem_a_mesma_coisa():
    """O grupo e a aba que o item declara têm de ser os do catálogo (senão o jogo mostra o item em dois lugares ou fora da pasta)."""
    defs = definicoes()
    do_catalogo = {}
    for cat in CATALOGO:
        for grupo in cat["groups"]:
            nome = grupo.get("group_identifier", {}).get("name")
            for item in grupo["items"]:
                do_catalogo[item] = (cat["category_name"], nome)
    for item, (categoria, nome) in do_catalogo.items():
        mc = defs[item].get("menu_category")
        assert mc, f"{item} sem menu_category"
        assert mc["category"] == categoria, item
        assert mc.get("group") == nome, f"{item}: grupo {mc.get('group')} != {nome}"
    # e quem declara um grupo da VULPUS tem de estar no catálogo
    for ident, d in defs.items():
        mc = d.get("menu_category") or {}
        if str(mc.get("group", "")).startswith("vulpus:"):
            assert ident in do_catalogo, f"{ident} declara o grupo {mc['group']} mas não está no catálogo"


def test_cada_pasta_tem_icone_proprio_nome_e_textos_nos_dois_idiomas():
    defs = definicoes()
    textos = {l: (RP / "texts" / f"{l}.lang").read_text(encoding="utf-8") for l in ("pt_BR", "en_US")}
    nomes = []
    for cat in CATALOGO:
        for grupo in cat["groups"]:
            ident = grupo.get("group_identifier")
            if not ident:
                continue
            nomes.append(ident["name"])
            assert ident["icon"].startswith("vulpus:") and ident["icon"] in defs, f"ícone {ident['icon']}: tem de ser item da VULPUS (item do jogo como ícone quebra a pasta)"
            assert ident["icon"] in grupo["items"], "o ícone deve ser um item do próprio grupo"
            assert re.fullmatch(r"vulpus:itemGroup\.name\.vulpus_[a-z]+", ident["name"])
            for lang, t in textos.items():
                assert re.search(rf"^{re.escape(ident['name'])}=VULPUS — ", t, re.MULTILINE), f"{ident['name']} sem texto em {lang}"
    assert len(nomes) == len(set(nomes))
    assert len(nomes) == 15  # 5 de construção, 6 coleções + Dragão de equipamento, 3 de itens


def test_colecoes_de_equipamento_tem_as_onze_pecas_e_a_dragao_tem_pasta_propria():
    equip = next(c for c in CATALOGO if c["category_name"] == "equipment")
    pastas = {g["group_identifier"]["name"].rsplit("_", 1)[1]: g["items"] for g in equip["groups"] if "group_identifier" in g}
    assert set(pastas) == {"kitsune", "caudas", "cristal", "bocchi", "cavaleiro", "mikudayo", "dragao"}
    assert sorted(i.split(":")[1] for i in pastas.pop("dragao")) == ["dragao_boots", "dragao_chestplate", "dragao_helmet", "dragao_leggings", "escama_dragao"]
    for colecao, itens in pastas.items():
        assert sorted(i.split(":")[1] for i in itens) == sorted(f"{colecao}_{p}" for p in ("helmet", "chestplate", "leggings", "boots", "sword", "axe", "pickaxe", "shovel", "hoe", "spear", "trident"))
    todos = {i for c in CATALOGO for g in c["groups"] for i in g["items"]}
    assert not any("teste_" in i or "forja_" in i for i in todos)  # itens de teste e forjas ficam fora do criativo (de propósito)
    assert "vulpus:varinha_lamento" in todos  # sozinha, sem pasta
