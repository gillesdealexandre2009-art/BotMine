"""Molduras (invisível + 12 Kitsune nos temas das bandeiras) e o lote da praça: arquivos coerentes e loja ligada com as conquistas certas."""
import json
import re
from pathlib import Path

ADDON = Path(__file__).resolve().parent.parent / "addon"
BP, RP = ADDON / "vulpus_bp", ADDON / "vulpus_rp"


def estilos_da_bandeira():
    js = (BP / "scripts/sistemas/cla_dados.js").read_text(encoding="utf-8")
    return re.search(r"ESTILOS_BANDEIRA = Object\.freeze\(\[([^\]]+)\]", js).group(1).replace('"', "").replace(" ", "").split(",")


def test_um_estilo_por_bandeira_e_arquivos_completos():
    estilos = [e for e in estilos_da_bandeira() if e not in ("mikudayo", "bocchi", "knt")]  # MikuDayo e Bocchi (só Booster) ainda não têm moldura própria
    cat = (BP / "scripts/textos/loja_molduras.js").read_text(encoding="utf-8")
    ids = re.findall(r'id: "vulpus:moldura_([a-z]+)", estilo: (\d+)', cat)
    assert [i for i, _ in ids] == estilos  # um por bandeira (a última, "booster", é a exclusiva de quem impulsiona o servidor)
    for e in ["invisivel", *estilos]:
        bloco = json.loads((BP / f"blocks/moldura_{e}.json").read_text(encoding="utf-8"))["minecraft:block"]
        assert bloco["description"]["identifier"] == f"vulpus:moldura_{e}"
        assert "minecraft:placement_position" in bloco["description"]["traits"]  # prende pela face clicada (parede, chão e teto)
        assert len(bloco["permutations"]) >= 12  # 4 paredes + chão e teto nas 4 direções
        assert not (BP / f"items/moldura_{e}.json").exists()  # o item é o próprio bloco (mesmo identificador)
        assert (RP / f"textures/blocks/moldura_{e}.png").exists() and (RP / f"textures/vulpus/itens/moldura_{e}.png").exists()  # bloco e ícone da loja
    ent = json.loads((BP / "entities/moldura_item.json").read_text(encoding="utf-8"))["minecraft:entity"]["description"]["properties"]
    assert ent["vulpus:giro"]["range"] == [0, 7] and ent["vulpus:lado"]["range"] == [0, 2]
    textos = (RP / "texts/pt_BR.lang").read_text(encoding="utf-8")
    assert "tile.vulpus:moldura_invisivel.name=§fMoldura Invisível" in textos


def test_invisivel_e_receita_e_kitsune_so_na_loja_com_conquista():
    rec = json.loads((BP / "recipes/moldura_invisivel.json").read_text(encoding="utf-8"))["minecraft:recipe_shapeless"]
    assert {i["item"] for i in rec["ingredients"]} == {"minecraft:frame", "minecraft:glass_pane"}
    cat = (BP / "scripts/textos/loja_molduras.js").read_text(encoding="utf-8")
    exig = dict(re.findall(r'id: "vulpus:moldura_([a-z]+)".*?conquista: "([a-z_0-9]*)"', cat))
    assert exig["sombra"] == "procurado_1" and exig["brasa"] == "procurado_2" and exig["estelar"] == "procurado_3" and exig["ditadora"] == "passos"
    conq = (BP / "scripts/textos/conquistas.js").read_text(encoding="utf-8")
    for c in {v for v in exig.values() if v}:
        assert f"{c}:" in conq, c  # a conquista exigida existe
    loja = (BP / "scripts/sistemas/loja_decor.js").read_text(encoding="utf-8")
    assert "MOLDURAS.filter((m) => !m.soBooster).map((m) => m.id)" in loja and "TAG_BOOSTER" in loja and "temConquista(player, String(item.conquista))" in loja
    assert "ID_INVISIVEL" not in loja  # a invisível não entra na regra "só Kitsune"


def test_banco_de_praca_grande_e_sentavel():
    blocos = {p.stem for p in (BP / "blocks").glob("decor_*.json")}
    assert {"decor_banco_praca", "decor_poste_praca", "decor_jardineira", "decor_mesa_piquenique"} <= blocos
    assert '"vulpus:decor_banco_praca"' in (BP / "scripts/sistemas/sentar_decor.js").read_text(encoding="utf-8")
    sel = json.loads((BP / "blocks/decor_banco_praca.json").read_text(encoding="utf-8"))["minecraft:block"]["components"]["minecraft:selection_box"]
    assert sel["size"][0] >= 15  # largura do bloco inteiro (o de jardim tem 14 e é bem mais baixo)
